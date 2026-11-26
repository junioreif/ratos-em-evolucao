import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import copy,json,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from environment import Maze
from training import Trainer,Episode,StopTraining,load_settings
from training_ui import TrainingView,ReplayCursor
from neural_view import recorded_inputs,inspection
ROOT=Path(__file__).resolve().parent

class UTests(unittest.TestCase):
    def test_map_and_population(self):
        s,base=load_settings(ROOT/'treino_config.json');self.assertEqual(s['population_size'],100)
        m=Maze((base/s['environment']['fixed_map']).read_text().splitlines(),s['rules'])
        self.assertEqual(len(m.initial_cheese),1)
        self.assertEqual((len(m.rows),len(m.rows[0])),(12,7))
        self.assertEqual(sum(c!='#' for row in m.rows for c in row),42)
        for a in ['down']*8+['right']*4+['up']*8:m.step(a)
        self.assertTrue(m.won);self.assertEqual(m.steps,20)

    def test_mastery_three_perfect_generations_and_reset(self):
        s,base=load_settings(ROOT/'treino_config.json')
        s.update(population_size=2,generations=1)
        with tempfile.TemporaryDirectory() as d:
            s['output_dir']=d;t=Trainer(s,base);champ=SimpleNamespace(key=9)
            class FakeEpisode:
                outcomes=[]
                def __init__(self,*a):
                    won=self.outcomes.pop(0);self.done=True;self.maze=SimpleNamespace(won=won,steps=6);self.reason='all_cheese' if won else 'step_limit'
            all_seeds=[]
            with patch('training.neat.nn.FeedForwardNetwork.create',return_value=object()),patch('training.Episode',FakeEpisode):
                for generation,passed,expected_streak in [(1,True,1),(2,False,0),(3,True,1),(4,True,2),(5,True,3)]:
                    t.generation=generation;FakeEpisode.outcomes=[True]*9+[passed]
                    r=t.check_mastery(champ,None,[t.fixed]);all_seeds.extend(ep['seed'] for ep in r['episodes'])
                    self.assertEqual(r['streak'],expected_streak);self.assertEqual(r['achieved'],generation==5)
                    t.mastery_streak=r['streak'];t.mastery_achieved=r['achieved'];t.mastery_generation=r['first_achieved_generation']
            self.assertEqual(len(all_seeds),len(set(all_seeds)))
            self.assertEqual(t.mastery_generation,5)

    def test_readonly_neural_inspection_matches_replay(self):
        s,base=load_settings(ROOT/'treino_config.json');s.update(population_size=3,generations=1,trials_per_map=1)
        with tempfile.TemporaryDirectory() as d:
            s['output_dir']=d;t=Trainer(s,base);t.run()
            import neat
            genome=next(iter(t.population.population.values()));net=neat.nn.FeedForwardNetwork.create(genome,t.config)
            e=Episode(t.fixed,net,s,42,genome.key);e.step()
            v=SimpleNamespace(replay_state=None,episodes=[e],selected=0)
            before=dict(net.values);data,msg=inspection(v)
            self.assertFalse(msg);self.assertEqual(net.values,before)
            self.assertEqual(recorded_inputs(t.fixed,e.trace[0],s['rules']),e.inputs)
            champ={'id':e.identity,'generation':1,'rules':s['rules'],'network':t.export_network(net),
                   'episodes':[{'rows':t.fixed,'trace':e.trace}]}
            v.replay_state=ReplayCursor(champ);v.replay_state.frame=1
            replay,msg=inspection(v);self.assertFalse(msg)
            self.assertEqual(data['inputs'],replay['inputs']);self.assertEqual(data['values'],replay['values'])
            self.assertEqual(net.values,before)

    def test_busy_operation_delivers_heartbeat_and_retains_result(self):
        s,base=load_settings(ROOT/'treino_config.json');s.update(population_size=2,generations=1)
        with tempfile.TemporaryDirectory() as d:
            s['output_dir']=d;events=[];t=Trainer(s,base,lambda event,**data:events.append(event))
            try:
                result=t.stage('teste',lambda:(time.sleep(.12),123)[1])
                self.assertEqual(result,123);self.assertIn('busy',events);self.assertEqual(events[-1],'busy_end')
                with self.assertRaises(TimeoutError):t.stage('erro',lambda:(_ for _ in ()).throw(TimeoutError('real')))
            finally:t.worker.shutdown()

    def test_interrupt_finishes_atomic_operation(self):
        s,base=load_settings(ROOT/'treino_config.json');s.update(population_size=2,generations=1)
        with tempfile.TemporaryDirectory() as d:
            s['output_dir']=d;completed=[]
            def observer(event,**data):
                if event=='busy':raise StopTraining()
            t=Trainer(s,base,observer)
            try:
                def operation():time.sleep(.08);completed.append(True)
                with self.assertRaises(StopTraining):t.stage('teste',operation)
                self.assertEqual(completed,[True])
            finally:t.worker.shutdown()

if __name__=='__main__':unittest.main()
