"""Avalia uma rede congelada em novas partidas, sem evoluir ou editar o treino."""
import argparse
import copy
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean
import neat
from neat.activations import ActivationFunctionSet
from neat.aggregations import AggregationFunctionSet
from environment import validate_rules, input_count, Maze
from training import Episode


def load_frozen(run,champion_name='ultimo_campeao.json'):
    run=Path(run)
    champion=json.loads((run/champion_name).read_text())
    settings=json.loads((run/'treino_config.json').read_text())
    rules=champion.get('rules',settings.get('rules'))
    if rules is None:raise ValueError('Esta rede antiga não possui as regras de energia/visão. Use um campeão da versão atual.')
    settings=copy.deepcopy(settings);settings['rules']=validate_rules(rules)
    data=champion['network']
    if len(data['inputs'])!=input_count(settings['rules']) or len(data['outputs'])!=5:
        raise ValueError('A rede não é compatível com as entradas e ações desta versão.')
    activations={fn.__name__:fn for fn in ActivationFunctionSet().functions.values()}
    aggregations={fn.__name__:fn for fn in AggregationFunctionSet().functions.values()}
    nodes=[(n['id'],activations[n['activation']],aggregations[n['aggregation']],n['bias'],n['response'],[tuple(link) for link in n['links']]) for n in data['nodes']]
    return neat.nn.FeedForwardNetwork(data['inputs'],data['outputs'],nodes),settings,champion


def wilson(successes,total):
    if not total:return [0.,1.]
    z=1.959963984540054;p=successes/total;den=1+z*z/total
    center=(p+z*z/(2*total))/den
    radius=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/den
    return [max(0.,center-radius),min(1.,center+radius)]


def evaluate_frozen(run,maps=None,trials=50,seed=100000,champion_name='ultimo_campeao.json'):
    if trials<1 or seed<0:raise ValueError('Use trials >= 1 e seed >= 0.')
    net,settings,champion=load_frozen(run,champion_name)
    training_maps={tuple(ep['rows']) for ep in champion['episodes']}
    if maps:
        scenarios=[(str(path),Path(path).read_text().splitlines()) for path in maps]
    else:
        scenarios=[(f'Mapa salvo {i+1}',list(rows)) for i,rows in enumerate(dict.fromkeys(tuple(e['rows']) for e in champion['episodes']))]
    used={e['seed'] for e in champion['episodes']};results=[]
    for mi,(name,rows) in enumerate(scenarios):
        Maze(rows,settings['rules']);attempts=[]
        for i in range(trials):
            action_seed=seed+mi*100003+i*1009
            while action_seed in used:action_seed+=1
            episode=Episode(rows,net,settings,action_seed,champion['id'])
            while not episode.done:episode.step()
            m=episode.maze
            attempts.append({'seed':action_seed,'won':m.won,'actions':m.steps,'reason':episode.reason,
                             'cheese_collected':len(m.initial_cheese)-len(m.cheese),'cheese_total':len(m.initial_cheese),
                             'energy':m.energy,'sniffs':sum(t.get('action')=='sniff' for t in episode.trace)})
        victories=[a['actions'] for a in attempts if a['won']];successes=len(victories)
        results.append({'map':name,'same_as_champion_training_map':tuple(rows) in training_maps,
                        'successes':successes,'attempts_count':trials,'success_rate':successes/trials,
                        'success_wilson_95':wilson(successes,trials),'mean_actions_on_success':mean(victories) if victories else None,
                        'mean_cheese_collected':mean(a['cheese_collected'] for a in attempts),
                        'end_reasons':dict(Counter(a['reason'] for a in attempts)),'attempts':attempts})
    return {'champion_id':champion['id'],'generation':champion['generation'],'run':str(Path(run).resolve()),
            'network_frozen':True,'rules':settings['rules'],'policy':settings['policy'],
            'note':'Novas sementes de ações. As regras e a rede são mantidas. Os mapas externos só são inéditos se não foram usados em treinos anteriores.',
            'results':results}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True)
    p.add_argument('--map',type=Path,action='append',dest='maps',help='Repetível. Sem esta opção, testa os mapas salvos do campeão.')
    p.add_argument('--trials',type=int,default=50);p.add_argument('--seed',type=int,default=100000)
    p.add_argument('--champion',default='ultimo_campeao.json');p.add_argument('--output',type=Path)
    args=p.parse_args();report=evaluate_frozen(args.run,args.maps,args.trials,args.seed,args.champion)
    for result in report['results']:
        print(f"{result['map']}: {result['successes']}/{result['attempts_count']} vitórias ({100*result['success_rate']:.1f}%)")
        print('Término:',result['end_reasons'],'· média de ações nas vitórias:',result['mean_actions_on_success'])
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2));print('Relatório:',args.output)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError) as exc:raise SystemExit(f'Não foi possível avaliar: {exc}')
