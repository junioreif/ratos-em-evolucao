"""Inspeção somente de leitura: nunca chama activate() nem sorteia ações."""
from environment import ACTIONS


def recorded_inputs(rows,state,rules):
    radius=rules['vision_range']*rules['sniff_range_multiplier']
    visible={tuple(p) for p in state['visible_cells']};cheese={tuple(p) for p in state['perceived_cheese']}
    dx,dy=ACTIONS[state['direction']];x,y=state['position'];values=[]
    for forward in range(radius,-radius-1,-1):
        for right in range(-radius,radius+1):
            pos=(x+forward*dx-right*dy,y+forward*dy+right*dx)
            known=pos in visible;floor=known and rows[pos[1]][pos[0]]!='#'
            values.extend((float(floor),float(known and not floor),float(pos in cheese),float(not known)))
    values.extend((state['energy']/100,state['sniff_remaining']/rules['sniff_duration_actions']))
    values.extend(float(state['direction']==d) for d in ACTIONS)
    return values


def inspection(view):
    r=view.replay_state
    if r:
        state=r.record['trace'][r.frame]
        if r.frame==0:return None,'Ainda não houve uma decisão neste replay.'
        if 'neural_values' not in state or 'rules' not in r.champion:
            return None,'Este replay antigo não guardou ativações neurais.'
        rules=r.champion['rules'];net=r.champion['network']
        inputs=recorded_inputs(r.record['rows'],r.record['trace'][r.frame-1],rules)
        return {'id':r.champion['id'],'inputs':inputs,'values':state['neural_values'],
                'nodes':net['nodes'],'outputs':net['outputs'],'probabilities':state['probabilities'],
                'action':state.get('action'),'rules':rules},''
    if not view.episodes:return None,'Selecione um rato durante o treinamento.'
    e=view.episodes[view.selected%len(view.episodes)]
    if e.maze.steps==0:return None,'Aguardando a primeira decisão do rato.'
    nodes=[{'id':node,'activation':act.__name__,'aggregation':agg.__name__,'links':links}
           for node,act,agg,bias,response,links in getattr(e.net,'node_evals',[])]
    return {'id':e.identity,'inputs':e.inputs,'values':{str(k):v for k,v in e.neural_values.items()},
            'nodes':nodes,'outputs':getattr(e.net,'output_nodes',list(range(5))),
            'probabilities':e.probs,'action':e.maze.last_action,'rules':e.maze.rules},''


def draw_neural(view,right,height):
    pg=view.pg;text=view.text;data,message=inspection(view)
    pg.draw.rect(view.screen,(17,26,28),(0,106,right,height-210))
    text('REDE DO RATO SELECIONADO',(24,112),22,(240,189,83))
    if not data:text(message,(24,158),18);return
    text(f'Rato #{data["id"]} · valores da última decisão, antes da ação',(24,148),17)
    text('Entradas: visão relativa ao rato · frente para cima',(24,176),16,(160,184,173))
    radius=data['rules']['vision_range']*data['rules']['sniff_range_multiplier'];side=radius*2+1
    slot=(right-48)//4;tile=max(3,min(15,(slot-18)//side));y0=230
    for channel,label in enumerate(('Chão','Parede','Queijo','Desconhecido')):
        x0=24+channel*slot;text(label,(x0,207),16)
        for row in range(side):
            for col in range(side):
                value=data['inputs'][(row*side+col)*4+channel]
                color=(95,202,168) if value else (32,49,48)
                pg.draw.rect(view.screen,color,(x0+col*tile,y0+row*tile,tile-1,tile-1))
        pg.draw.rect(view.screen,(240,189,83),(x0+radius*tile,y0+radius*tile,tile,tile),1)
    y=y0+side*tile+12
    text(f'Energia de entrada: {100*data["inputs"][-6]:.1f} · efeito: {data["inputs"][-5]:.2f} · direção: '+('cima','baixo','esquerda','direita')[max(range(4),key=lambda i:data['inputs'][-4+i])],(24,y),16)
    y+=35
    values=data['values'];outputs=set(data['outputs']);nodes=data['nodes']
    hidden=sorted([n for n in nodes if n['id'] not in outputs],key=lambda n:abs(values.get(str(n['id']),0)),reverse=True)
    text(f'Neurônios internos: {len(hidden)} (até 8 com maior |ativação|)',(24,y),17,(240,189,83));y+=29
    if not hidden:
        text('Rede com conexões diretas: ainda não há neurônios internos.',(24,y),16);y+=32
    else:
        for i,node in enumerate(hidden[:8]):
            x=24+(i%2)*(right-48)//2;yy=y+(i//2)*23;value=values.get(str(node['id']),0)
            function=node['activation'].removesuffix('_activation')
            text(f'N{node["id"]}: {value:+.3f} · {function}',(x,yy),16,(95,202,168) if value>=0 else (238,153,91))
        y+=min(4,(len(hidden)+1)//2)*23+10
    text('Saídas: valor bruto → probabilidade da ação',(24,y),17,(240,189,83));y+=28
    names=('Cima','Baixo','Esquerda','Direita','Fungada');lookup={n['id']:n for n in nodes}
    for i,node_id in enumerate(data['outputs']):
        value=values.get(str(node_id));node=lookup.get(node_id,{})
        function=node.get('activation','?').removesuffix('_activation')
        aggregation=node.get('aggregation','?').removesuffix('_aggregation')
        probability=data['probabilities'][i]
        label=f'{names[i]}: {value:+.3f}' if value is not None else f'{names[i]}: sem valor registrado'
        text(label,(24,y+i*26),16)
        text(f'{function} / {aggregation}',(260,y+i*26),15,(160,184,173))
        pg.draw.rect(view.screen,(39,58,56),(465,y+i*26+3,110,12))
        pg.draw.rect(view.screen,(95,202,168),(465,y+i*26+3,round(110*probability),12))
        text(f'{probability:.1%}',(590,y+i*26),16)
    text('Ativação não revela, sozinha, o significado aprendido pelo neurônio.',(24,y+142),15,(160,184,173))
