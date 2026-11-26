"""Treino NEAT sem dependência gráfica. A UI observa o mesmo processo."""
import copy
import csv
import json
import math
import random
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from datetime import datetime
from pathlib import Path
from statistics import mean
import neat
from environment import Maze, generate, ACTIONS, load_rules, input_count

ROOT = Path(__file__).resolve().parent
DIRECTIONS = (*ACTIONS, 'sniff')


def load_settings(path):
    path = Path(path).resolve()
    s = json.loads(path.read_text(encoding='utf-8'))
    def positive_int(value, label, minimum=1):
        if type(value) is not int or value < minimum:
            raise ValueError(f'{label}: use um inteiro >= {minimum}.')
    for key in ('population_size', 'generations', 'trials_per_map'):
        positive_int(s[key], key, 2 if key=='population_size' else 1)
    positive_int(s['seed'], 'seed', 0)
    positive_int(s.get('saved_top_individuals',5), 'saved_top_individuals')
    env = s['environment']
    if env['mode'] not in ('fixed','suite','generated'): raise ValueError('Modo de mapa inválido.')
    if not env['maps']: raise ValueError('A lista maps precisa ter mapas.')
    for name in [env['fixed_map']] + env['maps']:
        Maze((path.parent/name).read_text(encoding='utf-8').splitlines())
    generate(**env['generated'], seed=s['seed'])
    policy = s['policy']
    if policy['action_selection'] not in ('probabilistic','argmax'): raise ValueError('Seleção de ação inválida.')
    if not math.isfinite(policy['temperature']) or policy['temperature']<=0: raise ValueError('Temperatura deve ser positiva e finita.')
    term = s['termination']
    if term['mode'] not in ('step_limit','step_limit_and_stagnation'): raise ValueError('Encerramento inválido.')
    positive_int(term['steps_per_walkable_cell'], 'steps_per_walkable_cell')
    positive_int(term['stagnation_steps'], 'stagnation_steps')
    for key,value in s['fitness'].items():
        if not math.isfinite(value) or value<0: raise ValueError(f'Peso {key} inválido.')
    f=s['fitness']
    if f['cheese']<=f['exploration_max']+f['efficiency_max']:
        raise ValueError('Um queijo deve valer mais que a soma dos bônus máximos.')
    for key,value in s['evolution'].items():
        if not math.isfinite(value) or value<0 or (key!='weight_mutate_power' and value>1):
            raise ValueError(f'Parâmetro evolutivo inválido: {key}')
    positive_int(s['display']['steps_per_frame'],'steps_per_frame')
    positive_int(s['display']['replay_fps'],'replay_fps')
    positive_int(s['display'].get('low_cost_fps',8),'low_cost_fps')
    if s['display'].get('low_cost_fps',8)>30:raise ValueError('low_cost_fps deve ser <= 30.')
    for key in ('low_cost','maximum_speed'):
        if type(s['display'].get(key,False)) is not bool:raise ValueError(f'{key}: use true ou false.')
    check=s.get('mastery_check',{})
    if type(check.get('enabled',False)) is not bool:raise ValueError('mastery_check.enabled: use true ou false.')
    for key,default in (('trials_per_map',10),('required_streak',3),('seed',1000000)):
        positive_int(check.get(key,default),'mastery_check.'+key,0 if key=='seed' else 1)
    s['rules'] = load_rules(s, path.parent)
    return s, path.parent


def observe(maze):
    """Grade relativa: frente para trás; esquerda para direita.

    Por célula: chão conhecido, parede conhecida, queijo percebido, terreno
    desconhecido. Queijo sentido não revela o chão. Depois: energia, duração
    restante e orientação absoluta UDLR. Nenhuma coordenada absoluta.
    """
    radius = maze.perception_radius
    visible = maze.visible_cells()
    cheese = maze.perceived_cheese()
    values = []
    for forward in range(radius, -radius-1, -1):
        for right in range(-radius, radius+1):
            pos = maze.relative_position(forward, right)
            known = pos in visible
            floor = known and maze.walkable(pos)
            values.extend((float(floor), float(known and not floor),
                           float(pos in cheese), float(not known)))
    values.extend((maze.energy/100, maze.sniff_remaining/maze.rules['sniff_duration_actions']))
    values.extend(float(maze.direction == d) for d in ACTIONS)
    return values


def probabilities(logits, temperature):
    # Subtrair o máximo evita overflow sem alterar o resultado de softmax.
    peak=max(logits)
    weights=[math.exp((v-peak)/temperature) for v in logits]
    total=sum(weights)
    return [w/total for w in weights]


def choose(network, inputs, policy, rng, can_sniff=True):
    logits = network.activate(inputs)
    if len(logits) != 5 or not all(math.isfinite(v) for v in logits):
        raise ValueError('A nova rede precisa produzir cinco saídas finitas.')
    available = list(range(5 if can_sniff else 4))
    allowed_probs = probabilities([logits[i] for i in available], policy['temperature'])
    probs = allowed_probs + ([] if can_sniff else [0.0])
    if policy['action_selection'] == 'argmax':
        index = max(available, key=logits.__getitem__)
    else:
        index = rng.choices(available, weights=allowed_probs, k=1)[0]
    return DIRECTIONS[index], probs


class Episode:
    def __init__(self, rows, network, settings, seed, identity=0):
        self.maze=Maze(rows, settings.get('rules')); self.net=network; self.settings=settings
        self.rng=random.Random(seed); self.seed=seed; self.identity=identity
        self.visited={self.maze.pos}; self.stale=0; self.done=False; self.reason=''
        self.cells=sum(c!='#' for row in rows for c in row)
        self.limit=settings['termination']['steps_per_walkable_cell']*self.cells
        self.direction=self.maze.direction; self.previous=self.maze.pos
        self.inputs=observe(self.maze); self.probs=[.2]*5
        self.neural_values={}
        self.trace=[self.snapshot()]

    def score(self):
        f=self.settings['fitness']; m=self.maze
        collected=len(m.initial_cheese)-len(m.cheese)
        exploration=f['exploration_max']*len(self.visited)/self.cells
        efficiency=f['efficiency_max']*(1-m.steps/self.limit) if m.won else 0.
        return collected*f['cheese']+exploration+efficiency

    def snapshot(self):
        m=self.maze
        return {'position':list(m.pos), 'cheese':[list(p) for p in sorted(m.cheese)],
                'steps':m.steps,'collisions':m.collisions,'direction':self.direction,
                'score':self.score(),'done':self.done,'won':m.won,
                'probabilities':list(self.probs), 'action':m.last_action,
                'energy':m.energy, 'dead':m.dead, 'simulated_seconds':m.simulated_seconds,
                'sniff_remaining':m.sniff_remaining, 'can_sniff':m.can_sniff,
                'visible_cells':[list(p) for p in sorted(m.visible_cells())],
                'perceived_cheese':[list(p) for p in sorted(m.perceived_cheese())],
                'reason':self.reason, 'neural_values':{str(k):v for k,v in self.neural_values.items()}}

    def step(self):
        if self.done:return
        self.inputs=observe(self.maze)
        action,self.probs=choose(self.net,self.inputs,self.settings['policy'],self.rng,self.maze.can_sniff)
        self.neural_values={node:float(self.net.values[node]) for node,*_ in getattr(self.net,'node_evals',[]) if node in self.net.values}
        self.previous=self.maze.pos
        result=self.maze.step(action)
        self.direction=self.maze.direction
        progress=result['collected'] or self.maze.pos not in self.visited
        self.visited.add(self.maze.pos); self.stale=0 if progress else self.stale+1
        term=self.settings['termination']
        if self.maze.won:self.reason='all_cheese'
        elif self.maze.dead:self.reason='starvation'
        elif self.maze.steps>=self.limit:self.reason='step_limit'
        elif term['mode']=='step_limit_and_stagnation' and self.stale>=term['stagnation_steps']:
            self.reason='stagnation'
        self.done=bool(self.reason)
        self.trace.append(self.snapshot())


class StopTraining(Exception): pass


class Trainer:
    def __init__(self, settings, base, observer=None, progress=None):
        self.settings=copy.deepcopy(settings); self.base=Path(base); self.observer=observer; self.progress=progress
        cfg=neat.Config(neat.DefaultGenome,neat.DefaultReproduction,
                        neat.DefaultSpeciesSet,neat.DefaultStagnation,str(ROOT/'neat_config.ini'))
        cfg.pop_size=settings['population_size']
        cfg.genome_config.num_inputs=input_count(settings['rules'])
        cfg.genome_config.input_keys=list(range(-1,-cfg.genome_config.num_inputs-1,-1))
        for key,value in settings['evolution'].items():setattr(cfg.genome_config,key,value)
        self.config=cfg
        self.population=neat.Population(cfg,seed=settings['seed'])
        # Saídas lineares são logits; novos nós internos continuam usando tanh.
        for genome in self.population.population.values():
            for key in cfg.genome_config.output_keys:genome.nodes[key].activation='identity'
        self.history=[]; self.ranking=[]; self.champion=None; self.generation=0
        self.run_dir=self.base/settings['output_dir']/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.run_dir.mkdir(parents=True)
        (self.run_dir/'treino_config.json').write_text(json.dumps(settings,indent=2,ensure_ascii=False))
        cfg.save(str(self.run_dir/'neat_config.ini'))
        self.fixed=(self.base/settings['environment']['fixed_map']).read_text().splitlines()
        self.suite=[(self.base/p).read_text().splitlines() for p in settings['environment']['maps']]
        self.cancelled=False
        self.mastery_streak=0;self.mastery_achieved=False;self.mastery_generation=None
        self.validation=None;self.timings=[]
        self.worker=ThreadPoolExecutor(max_workers=1,thread_name_prefix='neat-stage') if observer else None
        reproduce=self.population.reproduction.reproduce
        speciate=self.population.species.speciate
        self.population.reproduction.reproduce=lambda *a,**k:self.stage('Reprodução e mutação',lambda:reproduce(*a,**k))
        self.population.species.speciate=lambda *a,**k:self.stage('Agrupando espécies',lambda:speciate(*a,**k))

    @staticmethod
    def write_json(path,data):
        path=Path(path);temporary=path.with_suffix(path.suffix+'.tmp')
        temporary.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
        temporary.replace(path)

    def stage(self,label,operation):
        """NEAT e disco em sequência; a janela principal permanece na thread principal."""
        start=time.perf_counter()
        try:
            if self.worker is None:return operation()
            future=self.worker.submit(operation)
            while True:
                try:return future.result(timeout=.03)
                except FutureTimeout:
                    if future.done():return future.result()
                    try:self.notify('busy',phase=label,elapsed=time.perf_counter()-start)
                    except StopTraining:
                        # Termina a escrita/operação corrente antes de fechar arquivos.
                        future.result();raise
        finally:
            self.timings.append({'generation':self.generation,'phase':label,'seconds':time.perf_counter()-start})
            if self.worker is not None:self.notify('busy_end',phase=label)

    def check_mastery(self,champion,config,maps):
        options=self.settings.get('mastery_check',{})
        if not options.get('enabled',False):return None
        trials=options.get('trials_per_map',10);required=options.get('required_streak',3)
        # Rede independente: a checagem não modifica valores do rato exibido nem fitness.
        network=neat.nn.FeedForwardNetwork.create(champion,config)
        excluded={self.settings['seed']+100003*mi+1009*t for mi in range(len(maps)) for t in range(self.settings['trials_per_map'])}
        episodes=[]
        for mi,rows in enumerate(maps):
            for attempt in range(trials):
                seed=options.get('seed',1000000)+self.generation*1000003+mi*100003+attempt*1009
                while seed in excluded:seed+=1
                e=Episode(rows,network,self.settings,seed,champion.key)
                while not e.done:e.step()
                episodes.append({'map_index':mi,'seed':seed,'won':e.maze.won,'actions':e.maze.steps,'reason':e.reason})
        successes=sum(e['won'] for e in episodes);passed=successes==len(episodes)
        streak=self.mastery_streak+1 if passed else 0
        achieved=self.mastery_achieved or streak>=required
        first=self.mastery_generation if self.mastery_achieved else (self.generation if achieved else None)
        return {'generation':self.generation,'champion_id':champion.key,'successes':successes,
                'attempts':len(episodes),'success_rate':successes/len(episodes),'passed':passed,
                'streak':streak,'required_streak':required,'achieved':achieved,
                'first_achieved_generation':first,'episodes':episodes}

    def notify(self,event,**data):
        if self.observer:self.observer(event,**data)

    def maps_for_generation(self):
        env=self.settings['environment']
        if env['mode']=='fixed':return [self.fixed]
        if env['mode']=='suite':return self.suite
        return [list(generate(**env['generated'],seed=self.settings['seed']+self.generation).rows)]

    def evaluate(self, genomes, config):
        self.generation+=1
        networks=self.stage('Preparando redes',lambda:{gid:neat.nn.FeedForwardNetwork.create(g,config) for gid,g in genomes})
        results={gid:[] for gid,g in genomes}; records={gid:[] for gid,g in genomes}
        maps=self.maps_for_generation(); trials=self.settings['trials_per_map']
        for mi,rows in enumerate(maps):
            for trial in range(trials):
                # As mesmas sementes para todos e entre gerações: avaliação comparável.
                # Evolução usa o RNG global; ações usam Random independente por episódio.
                seed=self.settings['seed']+100003*mi+1009*trial
                episodes=[Episode(rows,networks[gid],self.settings,seed,gid) for gid,_ in genomes]
                self.notify('trial',episodes=episodes,generation=self.generation,
                            trial=mi*trials+trial+1,total=len(maps)*trials)
                while not all(e.done for e in episodes):
                    for episode in episodes:episode.step()
                    self.notify('step',episodes=episodes)
                for episode in episodes:
                    gid=episode.identity; results[gid].append(episode.score())
                    records[gid].append({'rows':list(rows),'seed':seed,'trace':episode.trace,
                                         'reason':episode.reason,'score':episode.score(),
                                         'won':episode.maze.won})
        for gid,g in genomes:g.fitness=mean(results[gid])
        gid,champ=max(genomes,key=lambda item:item[1].fitness)
        self.validation=self.stage('Verificando campeão com novas sementes',lambda:self.check_mastery(champ,config,maps))
        if self.validation:
            self.mastery_streak=self.validation['streak'];self.mastery_achieved=self.validation['achieved']
            self.mastery_generation=self.validation['first_achieved_generation']
        scores=[g.fitness for _,g in genomes]
        row={'generation':self.generation,'best':champ.fitness,'mean':mean(scores),
             'champion_id':gid,'champion_success_rate':mean(r['won'] for r in records[gid]),
             'population_success_rate':mean(r['won'] for rs in records.values() for r in rs),
             'species':len(self.population.species.species),'evaluations':len(genomes)*len(maps)*trials}
        if self.validation:
            row.update(validation_success_rate=self.validation['success_rate'],validation_streak=self.validation['streak'],mastery_achieved=self.mastery_achieved)
        self.history.append(row)
        self.champion={'schema_version':2, 'rules':self.settings['rules'], 'generation':self.generation,'id':gid,'fitness':champ.fitness,
                       'episodes':records[gid], 'network':self.export_network(networks[gid])}
        # Ranking por média das mesmas tentativas; identidade não é posição no ranking.
        leaders=sorted(genomes,key=lambda item:item[1].fitness,reverse=True)[:self.settings.get('saved_top_individuals',5)]
        top={'schema_version':1,'generation':self.generation,'individuals':[
            {'rank':rank,'id':identity,'fitness':genome.fitness,
             'success_rate':mean(ep['won'] for ep in records[identity]),
             'episodes':records[identity]} for rank,(identity,genome) in enumerate(leaders,1)]}
        self.ranking.append({'generation':self.generation,'individuals':[
            {k:v for k,v in individual.items() if k!='episodes'} for individual in top['individuals']]})
        def save_generation():
            self.write_json(self.run_dir/f'melhores_{self.generation:03d}.json',top)
            self.write_json(self.run_dir/'ranking.json',self.ranking)
            self.write_json(self.run_dir/f'campeao_{self.generation:03d}.json',self.champion)
            self.write_json(self.run_dir/'ultimo_campeao.json',self.champion)
            if self.validation:self.write_json(self.run_dir/f'validacao_{self.generation:03d}.json',self.validation)
            self.save_history()
        self.stage('Salvando geração',save_generation)
        self.notify('generation_end',champion=self.champion,history=self.history,validation=self.validation)
        if self.progress:self.progress(row,self.validation)

    @staticmethod
    def export_network(net):
        return {'inputs':net.input_nodes,'outputs':net.output_nodes,
                'nodes':[{'id':node,'activation':act.__name__,'aggregation':agg.__name__,
                          'bias':bias,'response':response,'links':links}
                         for node,act,agg,bias,response,links in net.node_evals]}

    def save_history(self):
        self.write_json(self.run_dir/'historico.json',self.history)
        if self.history:
            with (self.run_dir/'historico.csv').open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(self.history[0]));writer.writeheader();writer.writerows(self.history)

    def run(self):
        try:self.population.run(self.evaluate,self.settings['generations'])
        except (StopTraining,KeyboardInterrupt):self.cancelled=True
        finally:
            if self.worker:self.worker.shutdown(wait=True)
            self.save_history()
            self.write_json(self.run_dir/'desempenho.json',self.timings)
            (self.run_dir/'status.json').write_text(json.dumps({'completed_generations':len(self.history),
                'requested_generations':self.settings['generations'],'interrupted':self.cancelled,
                'mastery_achieved':self.mastery_achieved,'mastery_generation':self.mastery_generation}))
        return self.champion
