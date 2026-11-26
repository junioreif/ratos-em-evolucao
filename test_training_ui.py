"""Verificações do painel: python -m unittest -v test_training_ui."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
os.environ.setdefault('MPLBACKEND','Agg')
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from training import load_settings, Episode, Trainer
from training_ui import TrainingView, ReplayCursor, SPEEDS
from training_analysis import load_run, discover_runs, comparison_warning, plot_metric

ROOT=Path(__file__).resolve().parent
class Right:
    def activate(self, inputs):return [-100,-100,-100,100,-100]

def champion(settings):
    e=Episode(['######','#R..Q#','######'],Right(),settings,42,7)
    for _ in range(3):e.step()
    return {'generation':1,'id':7,'episodes':[{'rows':list(e.maze.rows),'trace':e.trace,'reason':e.reason},{'rows':list(e.maze.rows),'trace':copy.deepcopy(e.trace),'reason':e.reason}]}

class PanelTests(unittest.TestCase):
    def setUp(self):
        self.s,self.base=load_settings(ROOT/'treino_config.json');self.s['policy']['action_selection']='argmax'
        self.v=TrainingView(self.s,self.base);self.pg=self.v.pg
        e=Episode(['######','#R..Q#','######'],Right(),self.s,42,7)
        self.v.episodes=[e];self.v.champion=champion(self.s);self.v.draw()
    def tearDown(self):self.pg.quit()
    def click(self,action):
        rect=next(rect for rect,name,enabled in self.v.buttons if name==action and enabled)
        self.pg.event.post(self.pg.event.Event(self.pg.MOUSEBUTTONDOWN,button=1,pos=rect.center));self.v.controls()
    def test_buttons_and_speed_slider(self):
        self.click('pause');self.assertTrue(self.v.paused)
        self.v.draw();self.click('step');self.assertTrue(self.v.single_step)
        self.click('view');self.assertTrue(self.v.teacher_view)
        rect,_=self.v.sliders['speed'];self.v.set_slider('speed',rect.right)
        self.assertIsNone(self.v.speed)
        self.v.set_slider('speed',rect.left);self.assertEqual(self.v.speed,1)
    def test_low_cost_releases_images_and_does_not_reload(self):
        self.assertIsNotNone(self.v.artwork)
        self.click('low');self.assertIsNone(self.v.artwork);self.assertFalse(self.v.sprites);self.assertIsNone(self.v.background)
        with patch.object(self.v,'ensure_art',side_effect=AssertionError('low cost loaded sprites')):self.v.draw()
        self.click('low');self.v.draw();self.assertIsNotNone(self.v.artwork)
    def test_replay_returns_same_state_for_paused_and_running(self):
        for paused in (False,True):
            self.v.paused=paused;ep=self.v.episodes[0];original=copy.deepcopy(ep.trace);rng=random.getstate()
            latest=self.v.champion;calls=[]
            def control():
                calls.append(1);r=self.v.replay_state
                if len(calls)==1:r.seek(r.last);r.select_trial(1)
                else:self.v.action('back')
            with patch.object(self.v,'controls',control):self.v.replay(latest)
            self.assertEqual(self.v.paused,paused);self.assertEqual(ep.trace,original)
            self.assertIs(self.v.champion,latest);self.assertEqual(random.getstate(),rng)
            self.assertIsNone(self.v.replay_state)
    def test_analysis_restores_state_even_if_child_fails(self):
        class Process:
            returncode=1
            def poll(self):return 1
        for paused in (False,True):
            self.v.paused=paused;self.v.replay_state=ReplayCursor(self.v.champion);self.v.replay_state.paused=paused
            with patch('training_ui.subprocess.Popen',return_value=Process()):self.v.open_analysis()
            self.assertEqual(self.v.paused,paused);self.assertEqual(self.v.replay_state.paused,paused)
        self.v.replay_state=None
    def test_pause_gate_allows_exactly_one_round(self):
        self.v.paused=True;calls=[]
        def controls():calls.append(1);self.v.action('step')
        with patch.object(self.v,'controls',controls):self.v.gate()
        self.assertEqual(len(calls),1);self.assertFalse(self.v.single_step);self.assertTrue(self.v.paused)
    def test_no_replay_before_first_generation(self):
        self.v.champion=None;self.v.draw()
        self.assertFalse(next(enabled for _,name,enabled in self.v.buttons if name=='replay'))
        self.v.action('replay');self.assertIsNone(self.v.pending)
    def test_trainer_matches_headless_at_maximum_low_cost(self):
        with tempfile.TemporaryDirectory() as d:
            s=copy.deepcopy(self.s);s.update(population_size=4,generations=2,trials_per_map=1,output_dir=d)
            baseline=Trainer(s,self.base);baseline.run()
            self.v.settings=s;self.v.toggle_low_cost();self.v.speed_index=len(SPEEDS)-1
            visual=Trainer(s,self.base,self.v.observer);self.v.attach(visual);visual.run()
            self.assertEqual(baseline.history,visual.history)
            self.assertEqual(baseline.champion,visual.champion)
    def test_resize_and_wireframe(self):
        self.v.toggle_low_cost();self.pg.event.post(self.pg.event.Event(self.pg.VIDEORESIZE,w=1150,h=900));self.v.controls();self.v.draw()
        self.assertEqual(self.v.screen.get_size(),(1150,900))

class ReplayTests(unittest.TestCase):
    def test_seek_generation_and_trial(self):
        s,_=load_settings(ROOT/'treino_config.json');c=champion(s);r=ReplayCursor(c)
        r.seek(999);self.assertEqual(r.frame,r.last);self.assertTrue(r.paused)
        r.select_trial(1);self.assertEqual(r.frame,0);self.assertEqual(r.trial,1)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'campeao_002.json';c2=copy.deepcopy(c);c2['generation']=2;p.write_text(json.dumps(c2));r.select_generation(p)
            self.assertEqual(r.champion['generation'],2);self.assertEqual(c['generation'],1)
    def test_playback_attempts_and_end(self):
        s,_=load_settings(ROOT/'treino_config.json');r=ReplayCursor(champion(s))
        for _ in range(20):r.advance()
        self.assertEqual(r.trial,1);self.assertEqual(r.frame,r.last);self.assertTrue(r.paused)

class AnalysisTests(unittest.TestCase):
    def test_comparison_missing_metrics_and_energy(self):
        from matplotlib.figure import Figure
        s,_=load_settings(ROOT/'treino_config.json')
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for i in range(3):
                p=Path(d)/str(i);p.mkdir();cfg=copy.deepcopy(s);cfg['rules']['vision_range']+=i
                (p/'treino_config.json').write_text(json.dumps(cfg))
                (p/'historico.json').write_text(json.dumps([{'generation':1,'mean':i+1,'best':i+3,'population_success_rate':.5}]))
                paths.append(p)
            runs=[load_run(p) for p in paths];self.assertEqual(len(discover_runs(d)),3)
            self.assertIn('rules',comparison_warning(runs))
            fig=Figure();plot_metric(fig,runs,'Sucesso (%)');self.assertEqual(len(fig.axes[0].lines),3)
            self.assertEqual(list(fig.axes[0].lines[0].get_ydata()),[50])
            self.assertTrue(plot_metric(fig,runs,'Energia do campeão'))
            c=champion(s);(paths[0]/'ultimo_campeao.json').write_text(json.dumps(c))
            plot_metric(fig,runs,'Energia do campeão',runs[0]);self.assertEqual(len(fig.axes[0].lines),2)
            fig.savefig(Path(d)/'export.png');self.assertGreater((Path(d)/'export.png').stat().st_size,1000)
            for e in c['episodes']:
                for state in e['trace']:del state['energy']
            (paths[0]/'ultimo_campeao.json').write_text(json.dumps(c))
            messages=plot_metric(fig,runs,'Energia do campeão',runs[0]);self.assertEqual(len(messages),2)
    def test_empty_current_run(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'current';p.mkdir();(p/'treino_config.json').write_text('{}')
            self.assertEqual(load_run(p)['history'],[])
            self.assertEqual(discover_runs(Path(d)/'missing',p),[p])

if __name__=='__main__':unittest.main()
