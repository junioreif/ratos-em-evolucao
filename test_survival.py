"""Casos de fronteira das regras compartilhadas; python -m unittest -v."""
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from environment import Maze, DEFAULT_RULES, validate_rules, input_count
from training import Episode, choose, observe, load_settings, Trainer

ROOT=Path(__file__).resolve().parent
CORRIDOR=['#######','#R..QQ#','#######']

class SniffNetwork:
    def activate(self, inputs):return [0,0,0,1,1000]

class SurvivalTests(unittest.TestCase):
    def maze(self, **changes):return Maze(CORRIDOR, changes)

    def test_default_energy_ticks_and_collision(self):
        m=self.maze()
        for _ in range(9):m.step('up')
        self.assertEqual(m.energy,91)
        m.step('up')
        self.assertEqual(m.energy,91)
        self.assertEqual(m.simulated_seconds,5)
        self.assertEqual(m.collisions,10)
        self.assertEqual(m.direction,'up')

    def test_custom_regeneration_and_cap(self):
        m=self.maze(action_seconds=.7,regen_interval_seconds=1,regen_points=5)
        m.step('up');self.assertEqual(m.energy,99)
        m.step('up');self.assertEqual(m.energy,100)
        self.assertAlmostEqual(m.regen_elapsed,.4)

    def test_hunger_ends_and_freezes_state(self):
        m=self.maze();m.energy=1
        result=m.step('left')
        self.assertTrue(result['done']);self.assertTrue(m.dead)
        self.assertEqual(m.energy,0)
        self.assertFalse(m.step('right')['accepted']);self.assertEqual(m.steps,1)

    def test_regen_can_save_last_point(self):
        m=self.maze();m.energy=1;m.regen_elapsed=4.5
        m.step('up')
        self.assertFalse(m.dead);self.assertEqual(m.energy,1)

    def test_food_saves_and_last_cheese_wins(self):
        m=Maze(['######','#RQQ.#','######'])
        m.energy=1;m.step('right')
        self.assertFalse(m.done);self.assertEqual(m.energy,100)
        m.energy=1;m.step('right')
        self.assertTrue(m.won);self.assertFalse(m.dead);self.assertEqual(m.energy,100)
        self.assertFalse(m.step('sniff')['accepted'])

    def test_sniff_strict_threshold_no_time_on_rejection(self):
        m=self.maze();m.energy=20
        self.assertFalse(m.can_sniff)
        self.assertFalse(m.step('sniff')['accepted'])
        self.assertEqual((m.steps,m.simulated_seconds,m.energy),(0,0,20))
        m.energy=21;m.step('sniff')
        self.assertEqual((m.energy,m.sniff_remaining,m.steps),(1,3,1))

    def test_sniff_mask_applies_to_both_policies(self):
        for mode in ('argmax','probabilistic'):
            action,probs=choose(SniffNetwork(),[],{'action_selection':mode,'temperature':1},random.Random(42),False)
            self.assertNotEqual(action,'sniff');self.assertEqual(probs[-1],0)
            self.assertAlmostEqual(sum(probs),1)

    def test_normal_sight_does_not_reveal_cheese_behind_wall(self):
        rows=['#########','#R.#Q...#','#.......#','#########']
        m=Maze(rows,{'initial_direction':'right'})
        self.assertIn((3,1),m.visible_cells())
        self.assertNotIn((4,1),m.visible_cells());self.assertFalse(m.perceived_cheese())
        m.step('sniff')
        self.assertIn((4,1),m.perceived_cheese())
        self.assertNotIn((4,1),m.visible_cells())

    def test_no_diagonal_corner_leak(self):
        m=Maze(['#######','#R#...#','#..Q..#','#.....#','#######'],{'initial_direction':'right'})
        self.assertNotIn((3,2),m.visible_cells())

    def test_cone_width_and_range(self):
        m=Maze(['.........','.........','.........','....R....','.........','........Q','.........'],{'initial_direction':'up'})
        cone=m.cone(3)
        self.assertEqual(len(cone),9)
        self.assertEqual(sum(y==2 for x,y in cone),1)
        self.assertEqual(sum(y==1 for x,y in cone),3)
        self.assertEqual(sum(y==0 for x,y in cone),5)
        self.assertNotIn((5,4),m.visible_cells())

    def test_expanded_normal_vision_returns_after_three_actions(self):
        m=Maze(['############','#R.......Q.#','############'],{'initial_direction':'right'})
        self.assertNotIn((6,1),m.visible_cells())
        m.step('sniff');self.assertIn((6,1),m.visible_cells())
        for remaining in (2,1,0):
            m.step('right');self.assertEqual(m.sniff_remaining,remaining)
        self.assertNotIn((8,1),m.visible_cells());self.assertFalse(m.sniff_memory)

    def test_new_detections_memory_renewal_and_expiration(self):
        m=Maze(['###########','#....Q....#','#....R....#','#....#....#','#....Q....#','###########'])
        m.step('sniff');self.assertIn((5,1),m.sniff_memory)
        # Esbarrar muda orientação sem avançar: visão nova durante o efeito.
        m.step('down')
        self.assertIn((5,1),m.sniff_memory);self.assertIn((5,4),m.sniff_memory)
        m.step('sniff');self.assertEqual(m.sniff_remaining,3)
        self.assertEqual(m.sniff_memory,{(5,1),(5,4)})
        for action in ('down','down','down'):m.step(action)
        self.assertFalse(m.sniff_memory)

    def test_remembered_cheese_clipped_to_grid_and_returns(self):
        m=Maze(['#####################','#.......R....Q......#','#####################'],
               {'initial_direction':'right','sniff_duration_actions':30})
        m.step('sniff');self.assertIn((13,1),m.perceived_cheese())
        m.step('left');m.step('left')
        self.assertIn((13,1),m.sniff_memory);self.assertNotIn((13,1),m.perceived_cheese())
        m.step('right');self.assertIn((13,1),m.perceived_cheese())

    def test_collected_mark_disappears_immediately(self):
        m=Maze(['######','#RQQ.#','######'],{'initial_direction':'right'})
        m.step('sniff');self.assertIn((2,1),m.sniff_memory)
        m.step('right');self.assertNotIn((2,1),m.sniff_memory)
        self.assertNotIn((2,1),m.perceived_cheese());self.assertEqual(m.energy,100)

    def test_unknown_terrain_stays_unknown_under_scent_marker(self):
        m=Maze(['#########','#R.#Q...#','#.......#','#########'],{'initial_direction':'right'})
        m.step('sniff');values=observe(m);r=m.perception_radius
        offset=((r-3)*(2*r+1)+r)*4
        self.assertEqual(values[offset:offset+4],[0,0,1,1])
        self.assertEqual(len(values),682)
        self.assertEqual(values[-4:],[0,0,0,1])

    def test_no_absolute_coordinate_in_observation(self):
        one=Maze(['..........','..R.......','..........','.........Q','..........'])
        two=Maze(['...........','...R.......','...........','..........Q','...........'])
        self.assertEqual(observe(one),observe(two))

    def test_initial_direction_and_rules_validation(self):
        m=self.maze(initial_direction='left');self.assertEqual(m.direction,'left')
        for change in ({'action_seconds':0},{'regen_points':-1},{'sniff_energy_cost':100},
                       {'vision_range':2.5},{'sniff_range_multiplier':100},{'initial_direction':'sniff'}):
            with self.assertRaises(ValueError):validate_rules(change)

    def test_starvation_keeps_earned_score(self):
        s,base=load_settings(ROOT/'treino_config.json')
        ep=Episode(CORRIDOR,SniffNetwork(),s,42)
        ep.maze.energy=1;start=ep.score();ep.step()
        self.assertEqual(ep.reason,'starvation')
        self.assertEqual(ep.score(),start+s['fitness']['exploration_max']/ep.cells)

    def test_dynamic_network_input_size(self):
        s,base=load_settings(ROOT/'treino_config.json');s['rules']['vision_range']=2
        s['population_size']=2;s['generations']=1;s['trials_per_map']=1
        with tempfile.TemporaryDirectory() as folder:
            s['output_dir']=folder;t=Trainer(s,base);t.run()
            self.assertEqual(t.config.genome_config.num_inputs,input_count(s['rules']))
            self.assertEqual(t.config.genome_config.num_inputs,330)
            self.assertEqual(t.champion['schema_version'],2)
            self.assertEqual(t.champion['rules'],s['rules'])
            self.assertNotIn('inputs',t.champion['episodes'][0]['trace'][0])

if __name__=='__main__':unittest.main()
