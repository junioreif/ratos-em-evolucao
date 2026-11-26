import copy,json,tempfile,unittest,os
os.environ.setdefault('MPLBACKEND','Agg')
from pathlib import Path
from matplotlib.figure import Figure
from training import Trainer,Episode,load_settings
from training_analysis import load_run,load_leaders,rename_run,plot_individuals,RAT_METRICS
from avaliar_campeao import load_frozen,evaluate_frozen,wilson
ROOT=Path(__file__).resolve().parent

class LeadersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.settings,cls.base=load_settings(ROOT/'treino_config.json')
        cls.settings.update(population_size=6,generations=2,trials_per_map=2,output_dir=cls.temp.name)
        cls.trainer=Trainer(cls.settings,cls.base);cls.trainer.run();cls.path=cls.trainer.run_dir
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_saved_top_five_and_champion(self):
        run=load_run(self.path);top,legacy=load_leaders(run,2)
        self.assertFalse(legacy);self.assertEqual(len(top),5)
        self.assertEqual([t['rank'] for t in top],[1,2,3,4,5])
        self.assertEqual([t['fitness'] for t in top],sorted([t['fitness'] for t in top],reverse=True))
        self.assertEqual(top[0]['id'],self.trainer.champion['id'])
        for r in top:self.assertAlmostEqual(r['fitness'],sum(e['score'] for e in r['episodes'])/2)
    def test_plot_top_three_and_five(self):
        run=load_run(self.path)
        for count in (3,5):
            for metric in RAT_METRICS:
                fig=Figure(figsize=(10,4));messages=plot_individuals(fig,run,metric,count,2)
                self.assertFalse(messages)
                self.assertEqual(len(fig.axes[0].lines) if metric in ('Energia dos ratos','Evolução do ranking') else len(fig.axes[0].patches),count)
    def test_old_run_reports_only_available_champion(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);(p/'treino_config.json').write_text('{}')
            (p/'campeao_002.json').write_text(json.dumps(self.trainer.champion))
            run=load_run(p);top,legacy=load_leaders(run,2)
            self.assertTrue(legacy);self.assertEqual(len(top),1)
            self.assertTrue(plot_individuals(Figure(),run,'Pontuação dos ratos',5,2))
    def test_frozen_network_reproduces_training_traces(self):
        net,settings,champ=load_frozen(self.path)
        for original in champ['episodes']:
            e=Episode(original['rows'],net,settings,original['seed'],champ['id'])
            while not e.done:e.step()
            self.assertEqual(e.trace,original['trace'])
    def test_evaluation_new_seeds_repeatable_and_readonly(self):
        before={p.name:p.read_bytes() for p in self.path.iterdir() if p.is_file()}
        a=evaluate_frozen(self.path,trials=3);b=evaluate_frozen(self.path,trials=3)
        self.assertEqual(a,b)
        seeds={e['seed'] for e in self.trainer.champion['episodes']}
        self.assertFalse(seeds & {a['seed'] for a in a['results'][0]['attempts']})
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.path.iterdir() if p.is_file()})
    def test_name_readable_and_rename_no_folder_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'20261126-143633-391769';p.mkdir();cfg=copy.deepcopy(self.settings);cfg['environment']['fixed_map']='maps/treino_intro.txt';(p/'treino_config.json').write_text(json.dumps(cfg))
            self.assertEqual(load_run(p)['name'],'Introdutório · 26/11/2026 14:36:33')
            rename_run(p,'Exploração baixa');self.assertEqual(load_run(p)['name'],'Exploração baixa')
            self.assertTrue(p.exists())
    def test_success_interval_for_zero(self):
        low,high=wilson(0,50);self.assertAlmostEqual(low,0);self.assertLess(high,.08)

if __name__=='__main__':unittest.main()
