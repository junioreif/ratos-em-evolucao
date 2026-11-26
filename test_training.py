"""Execute com: python -m unittest -v test_training"""
import copy
import tempfile
import unittest
from pathlib import Path
from environment import Maze
from training import Episode, Trainer, load_settings, observe, probabilities

ROOT=Path(__file__).resolve().parent

class FixedDirection:
    def __init__(self,index):self.index=index
    def activate(self,inputs):return [100 if i==self.index else -100 for i in range(5)]

class TrainingTests(unittest.TestCase):
    def setUp(self):self.settings,self.base=load_settings(ROOT/'treino_config.json')

    def test_hidden_cheese_does_not_change_inputs(self):
        one=Maze(['########','#R.#Q..#','#......#','########'])
        two=Maze(['########','#R.#..Q#','#......#','########'])
        self.assertEqual(observe(one),observe(two))
        self.assertFalse(one.perceived_cheese())

    def test_visible_cheese_disappears_when_collected(self):
        maze=Maze(['#####','#R.Q#','#####'])
        maze.direction='right'
        self.assertEqual(maze.perceived_cheese(),{(3,1)})
        maze.step('right');maze.step('right')
        self.assertFalse(maze.perceived_cheese())

    def test_collisions_consume_budget_without_exploration(self):
        s=copy.deepcopy(self.settings);s['policy']['action_selection']='argmax'
        episode=Episode(['#####','#R.Q#','#####'],FixedDirection(0),s,42)
        initial=episode.score()
        for _ in range(episode.limit):episode.step()
        self.assertEqual(episode.reason,'step_limit')
        self.assertEqual(episode.maze.collisions,episode.limit)
        self.assertEqual(episode.score(),initial)

    def test_success_receives_efficiency_and_stops(self):
        s=copy.deepcopy(self.settings);s['policy']['action_selection']='argmax'
        episode=Episode(['#####','#R.Q#','#####'],FixedDirection(3),s,42)
        episode.step();episode.step();score=episode.score();episode.step()
        self.assertTrue(episode.maze.won)
        self.assertEqual(episode.maze.steps,2)
        f=s['fitness']
        self.assertAlmostEqual(score,f['cheese']+f['exploration_max']+f['efficiency_max']*(1-2/episode.limit))

    def test_probability_stability(self):
        p=probabilities([10000,-10000,0,1],1)
        self.assertAlmostEqual(sum(p),1)
        self.assertEqual(p[0],1)

    def test_seeded_evolution_and_replay(self):
        s=copy.deepcopy(self.settings);s['population_size']=6;s['generations']=2
        with tempfile.TemporaryDirectory() as folder:
            s['output_dir']=folder
            one=Trainer(s,self.base);one.run()
            two=Trainer(s,self.base);two.run()
            self.assertEqual(one.history,two.history)
            for record in one.champion['episodes']:
                maze=Maze(record['rows'],s['rules'])
                for state in record['trace'][1:]:
                    maze.step(state['action'])
                    self.assertEqual(maze.energy,state['energy'])
                    self.assertEqual(maze.sniff_remaining,state['sniff_remaining'])
                    self.assertEqual(list(maze.pos),state['position'])
                    self.assertEqual(sorted(map(list,maze.cheese)),state['cheese'])

if __name__=='__main__':unittest.main()
