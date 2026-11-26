"""Interface de treino. Controles e replays não consomem o RNG da evolução."""
import colorsys
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from training import StopTraining

ROOT=Path(__file__).resolve().parent
BG=(17,26,28); PANEL=(27,40,42); GOLD=(240,189,83); TEXT=(235,237,225); MUTED=(160,184,173)
SPEEDS=(1,2,4,8,16,32,64,128,256,None)


class ReplayCursor:
    def __init__(self, champion, sources=()):

        if not champion.get('episodes') or any(not e.get('trace') for e in champion['episodes']):
            raise ValueError('Replay sem trajetórias.')
        self.champion=champion;self.sources=list(sources);self.trial=0;self.frame=0;self.paused=False
    @property
    def record(self):return self.champion['episodes'][self.trial]
    @property
    def last(self):return len(self.record['trace'])-1
    def seek(self,frame):self.frame=max(0,min(self.last,int(frame)));self.paused=True
    def select_trial(self,index):
        self.trial=max(0,min(len(self.champion['episodes'])-1,int(index)));self.seek(0)
    def select_generation(self,path):
        champion=json.loads(Path(path).read_text())
        if not champion.get('episodes') or any(not e.get('trace') for e in champion['episodes']):raise ValueError('Replay sem trajetórias.')
        self.champion=champion;self.trial=0;self.seek(0)
    def advance(self):
        if self.frame<self.last:self.frame+=1
        elif self.trial+1<len(self.champion['episodes']):self.trial+=1;self.frame=0
        else:self.paused=True


class TrainingArt:
    """Carrega arte sob demanda; nunca inicializa ou altera o jogo humano."""
    def __init__(self,pg):
        from game import Game
        self.raw={name:pg.image.load(str(ROOT/'assets'/f'{name}.png')).convert_alpha() for name in ('mouse_walk','wall','cheese')}
        self.frames={};sheet=self.raw['mouse_walk'];w,h=sheet.get_size()
        self.frames['mouse_walk']=[sheet.subsurface((i*w//4,0,(i+1)*w//4-i*w//4,h)).copy() for i in range(4)]
        self.cache={};self.art=Game.art.__get__(self)


class TrainingView:
    def __init__(self,settings,base=ROOT):
        import pygame
        self.pg=pygame;pygame.init();self.base=Path(base);self.settings=settings
        self.screen=pygame.display.set_mode((1280,960),pygame.RESIZABLE)
        pygame.display.set_caption('Ratos em evolução · Treinamento NEAT')
        self.clock=pygame.time.Clock();self.fonts={};self.artwork=None;self.sprites={};self.background=None;self.background_key=None
        self.low_cost=bool(settings['display'].get('low_cost',False))
        self.low_fps=settings['display'].get('low_cost_fps',8)
        self.speed_index=min(range(len(SPEEDS)-1),key=lambda i:abs(SPEEDS[i]-settings['display']['steps_per_frame']))
        if settings['display'].get('maximum_speed',False):self.speed_index=len(SPEEDS)-1
        self.paused=False;self.show_ids=settings['display']['show_ids'];self.selected=0;self.teacher_view=False
        self.mode='population';self.closed=False;self.finished=False;self.episodes=[];self.history=[];self.champion=None
        self.generation=0;self.trial=0;self.total=0;self.counter=0;self.single_step=False
        self.pending=None;self.replay_state=None;self.standalone=False;self.run_dir=None;self.trainer=None
        self.buttons=[];self.sliders={};self.dragging=None;self.popup=None;self.click_targets=[]
        self.last_draw=0.;self.notice='';self.analysis_process=None;self.analysis_error=None
        self.busy='';self.show_neural=False;self.validation=None

    @property
    def speed(self):return SPEEDS[self.speed_index]

    def attach(self,trainer):self.trainer=trainer;self.run_dir=trainer.run_dir

    def text(self,text,pos,size=19,color=TEXT):
        if size not in self.fonts:self.fonts[size]=self.pg.font.SysFont('DejaVu Sans',size)
        self.screen.blit(self.fonts[size].render(str(text),True,color),pos)

    def color(self,gid):return tuple(int(v*255) for v in colorsys.hsv_to_rgb((gid*.61803398875)%1,.78,.95))

    def button(self,label,rect,action,enabled=True,active=False):
        pg=self.pg;rect=pg.Rect(rect)
        enabled=enabled and self.analysis_process is None
        if self.busy and action in ('replay','graphs','generation','trial'):enabled=False
        color=GOLD if active else ((49,73,72) if enabled else (35,44,44))
        if enabled and rect.collidepoint(pg.mouse.get_pos()):color=(214,172,86) if active else (64,94,89)
        pg.draw.rect(self.screen,color,rect,border_radius=6)
        fontcolor=BG if active else (TEXT if enabled else (105,119,115))
        self.text(label,(rect.x+10,rect.y+9),17,fontcolor)
        self.buttons.append((rect,action,enabled))

    def slider(self,name,rect,value,maximum):
        pg=self.pg;rect=pg.Rect(rect);self.sliders[name]=(rect,maximum)
        pg.draw.line(self.screen,(66,83,80),(rect.left,rect.centery),(rect.right,rect.centery),6)
        x=rect.left+round(rect.width*value/max(1,maximum))
        pg.draw.line(self.screen,(95,202,168),(rect.left,rect.centery),(x,rect.centery),6)
        pg.draw.circle(self.screen,GOLD,(x,rect.centery),9)

    def set_slider(self,name,x):
        rect,maximum=self.sliders[name];value=round(max(0,min(1,(x-rect.left)/rect.width))*maximum)
        if name=='speed':self.speed_index=value
        elif name=='position' and self.replay_state:self.replay_state.seek(value)

    def toggle_low_cost(self):
        self.low_cost=not self.low_cost
        self.sprites.clear();self.background=None;self.background_key=None
        if self.low_cost:self.artwork=None  # Libera superfícies originais, recortes e versões redimensionadas.

    def ensure_art(self):
        if self.artwork is None:self.artwork=TrainingArt(self.pg)

    def mouse(self,gid,tile,direction,frame,selected):
        self.ensure_art();key=(gid,tile,direction,frame,selected)
        if key not in self.sprites:
            base=self.artwork.art('mouse_walk',tile*1.05,frame).copy();w,h=base.get_size();pg=self.pg
            coat=pg.Rect(int(w*.21),int(h*.29),max(3,int(w*.58)),max(5,int(h*.27)))
            pg.draw.ellipse(base,self.color(gid),coat)
            pg.draw.line(base,(240,235,216),(coat.centerx,coat.top+2),(coat.centerx,coat.bottom-2),1)
            base=pg.transform.rotate(base,{'up':0,'left':90,'down':180,'right':270}[direction])
            if not selected:base.set_alpha(100)
            self.sprites[key]=base
        return self.sprites[key]

    def board(self,right,h):
        pg=self.pg;r=self.replay_state
        if r:
            rows=r.record['rows'];snapshots=[(r.champion['id'],r.record['trace'][r.frame])];selected=0
        elif self.episodes:
            rows=self.episodes[0].maze.rows
            # Estado já registrado: não alocar outra cópia de toda a percepção para desenhar.
            snapshots=[(e.identity,e.trace[-1]) for e in self.episodes];selected=self.selected%len(snapshots)
        else:return None
        gid,state=snapshots[selected];legacy='visible_cells' not in state;full=self.teacher_view or legacy
        self.click_targets=[]
        if self.show_neural:return gid,state
        visible={tuple(p) for p in state.get('visible_cells',[])}
        tile=max(4,min(78,(right-48)//len(rows[0]),(h-250)//len(rows)))
        ox=(right-len(rows[0])*tile)//2;oy=144+(h-250-len(rows)*tile)//2
        if not self.low_cost:
            self.ensure_art();key=(tuple(rows),tile,ox,oy,right,h)
            if key!=self.background_key:
                self.background=pg.Surface((right,h),pg.SRCALPHA);wall=pg.transform.scale(self.artwork.art('wall',tile),(tile,tile))
                for y,row in enumerate(rows):
                    for x,c in enumerate(row):
                        rect=pg.Rect(ox+x*tile,oy+y*tile,tile,tile)
                        if c=='#':self.background.blit(wall,rect)
                        else:pg.draw.rect(self.background,(193,182,155) if (x+y)%2 else (200,189,162),rect)
                self.background_key=key
            self.screen.blit(self.background,(0,0))
        for y,row in enumerate(rows):
            for x,c in enumerate(row):
                rect=pg.Rect(ox+x*tile,oy+y*tile,tile,tile)
                if not full and (x,y) not in visible:pg.draw.rect(self.screen,(3,7,9),rect)
                elif self.low_cost:
                    pg.draw.rect(self.screen,(19,34,36),rect)
                    pg.draw.rect(self.screen,(170,187,184) if c=='#' else (39,58,56),rect,2 if c=='#' else 1)
        cheese=state['cheese'] if full else state.get('perceived_cheese',[])
        for x,y in cheese:
            center=(int(ox+(x+.5)*tile),int(oy+(y+.5)*tile));cx,cy=center
            if self.low_cost:
                rad=max(3,tile//5);pg.draw.polygon(self.screen,GOLD,[(cx,cy-rad),(cx+rad,cy),(cx,cy+rad),(cx-rad,cy)])
            else:
                img=self.artwork.art('cheese',tile*.7);self.screen.blit(img,img.get_rect(center=center))
            if not full and (x,y) not in visible:pg.draw.circle(self.screen,GOLD,center,max(3,int(tile*.38)),1)
        self.click_targets=[]
        for i in [i for i in range(len(snapshots)) if i!=selected]+[selected]:
            identity,entry=snapshots[i];x,y=entry['position']
            if not full and (x,y) not in visible:continue
            center=(int(ox+(x+.5)*tile),int(oy+(y+.5)*tile));cx,cy=center
            if self.low_cost:
                dx,dy={'up':(0,-1),'down':(0,1),'left':(-1,0),'right':(1,0)}[entry['direction']];rad=max(4,tile*.30)
                pg.draw.polygon(self.screen,self.color(identity),[(cx+dx*rad,cy+dy*rad),(cx-dx*rad/2-dy*rad*.7,cy-dy*rad/2+dx*rad*.7),(cx-dx*rad/2+dy*rad*.7,cy-dy*rad/2-dx*rad*.7)])
            else:
                img=self.mouse(identity,tile,entry['direction'],entry['steps']%4,i==selected);self.screen.blit(img,img.get_rect(center=center))
            if i==selected:pg.draw.circle(self.screen,(255,238,151),center,max(5,int(tile*.4)),2)
            if self.show_ids:self.text(identity,(cx+8,cy-15),13,self.color(identity))
            if not r:self.click_targets.append((pg.Rect(cx-tile//2,cy-tile//2,tile,tile),i))
        label='Replay antigo: visão original' if legacy else ('Visão do professor' if full else 'Visão do rato selecionado')
        self.text(label,(24,111),17,GOLD)
        return gid,state

    def open_choices(self,kind):
        r=self.replay_state
        if not r:return
        if kind=='generation':items=[(f'Geração {int(p.stem.split("_")[-1])}',p) for p in r.sources]
        else:items=[(f'Tentativa {i+1} · {e.get("reason", "registro")}',i) for i,e in enumerate(r.champion['episodes'])]
        current=next((i for i,(_,v) in enumerate(items) if (int(v.stem.split('_')[-1])==r.champion['generation'] if kind=='generation' else v==r.trial)),0)
        self.popup={'kind':kind,'items':items,'offset':max(0,current-4)}

    def draw_popup(self):
        if not self.popup:return
        pg=self.pg;p=self.popup;w,h=self.screen.get_size();rect=pg.Rect(w-370,270,340,340)
        p['rect']=rect;pg.draw.rect(self.screen,(37,61,60),rect,border_radius=8)
        self.text('Escolher · rolar para ver mais',(rect.x+10,rect.y+9),17,GOLD)
        p['targets']=[]
        for index in range(p['offset'],min(len(p['items']),p['offset']+8)):
            label,value=p['items'][index];rr=pg.Rect(rect.x+5,rect.y+40+(index-p['offset'])*35,330,34)
            if rr.collidepoint(pg.mouse.get_pos()):pg.draw.rect(self.screen,(64,91,85),rr)
            self.text(label,(rr.x+7,rr.y+7),16);p['targets'].append((rr,value))

    def draw(self,status=''):
        pg=self.pg;self.screen.fill(BG);w,h=self.screen.get_size();right=w-390;x=right+20;bw=350
        self.buttons=[];self.sliders={};pg.draw.rect(self.screen,PANEL,(right,0,390,h))
        self.text('RATOS EM EVOLUÇÃO',(24,20),28,GOLD)
        r=self.replay_state
        if r:subtitle=f'REPLAY · Geração {r.champion["generation"]} · Tentativa {r.trial+1}/{len(r.champion["episodes"])}'
        else:subtitle=f'Geração {self.generation}/{self.settings["generations"]} · Tentativa {self.trial}/{self.total}'
        self.text(subtitle,(24,61),19)
        self.text(self.busy or status or self.notice or ('CONCLUÍDO' if self.finished else ('PAUSADO' if self.paused else 'Treinamento em andamento')),(24,87),16,MUTED)
        result=self.board(right,h)
        if self.show_neural:
            from neural_view import draw_neural
            draw_neural(self,right,h)
        if r:self.button('Fechar replay' if self.standalone else 'Voltar ao treino',(x,20,bw,42),'back',active=True)
        else:self.text('CONTROLES DO TREINO',(x,25),21,GOLD)
        paused=r.paused if r else self.paused
        self.button(('Reproduzir' if r else 'Continuar') if paused else 'Pausar',(x,76,170,40),'pause',not self.finished or bool(r))
        self.button('Avançar 1 ação',(x+180,76,170,40),'step',paused and (bool(r) or not self.finished))
        self.button('Replay',(x,124,170,40),'replay',self.champion is not None and not r)
        self.button('Gráficos',(x+180,124,170,40),'graphs',True)
        self.button('Baixo custo: '+('LIGADO' if self.low_cost else 'desligado'),(x,172,bw,40),'low',active=self.low_cost)
        self.button('Visão: '+('professor' if self.teacher_view else 'rato'),(x,220,170,40),'view')
        self.button('IDs: '+('sim' if self.show_ids else 'não'),(x+180,220,170,40),'ids')
        if r:
            self.button(f'Geração {r.champion["generation"]}  ▼',(x,268,bw,40),'generation',bool(r.sources))
            self.button(f'Tentativa {r.trial+1}  ▼',(x,316,bw,40),'trial')
        else:
            self.button('Replay a cada geração: '+('sim' if self.mode=='champion' else 'não'),(x,268,bw,40),'auto')
            self.button('Rato anterior',(x,316,170,40),'prev_rat',bool(self.episodes))
            self.button('Próximo rato',(x+180,316,170,40),'next_rat',bool(self.episodes))
        label='Máxima' if self.speed is None else f'{self.speed} ações/atualização'
        self.text('Velocidade: '+label,(x,372),17)
        self.slider('speed',(x+12,402,bw-24,24),self.speed_index,len(SPEEDS)-1)
        self.text('Lenta',(x,429),14,MUTED);self.text('Máxima',(x+bw-65,429),14,MUTED)
        if result:
            gid,state=result;self.text(f'Rato #{gid}',(x,465),23,self.color(gid))
            if 'energy' in state:
                self.text(f'Energia: {state["energy"]:.1f}/100',(x,500),18)
                pg.draw.rect(self.screen,(53,67,64),(x,528,bw,12),border_radius=4)
                pg.draw.rect(self.screen,(95,202,168),(x,528,round(bw*state['energy']/100),12),border_radius=4)
            self.text(f'Ações: {state["steps"]}   Colisões: {state["collisions"]}',(x,553),17)
            self.text(f'Pontos: {state["score"]:.2f}   Queijos: {len(state["cheese"])}',(x,581),17)
            message={'starvation':'Morreu de fome','all_cheese':'Todos os queijos coletados!','step_limit':'Limite de ações atingido','stagnation':'Parou por estagnação'}.get(state.get('reason'),f'Fungada: {state.get("sniff_remaining",0)} ações restantes')
            self.text(message,(x,610),17,GOLD)
            self.text('Última decisão da rede',(x,646),17,MUTED)
            for i,prob in enumerate(state['probabilities']):self.text(f'{("Cima","Baixo","Esquerda","Direita","Fungada")[i]}: {prob:.0%}',(x,673+23*i),16)
        if self.validation and not r:
            v=self.validation
            text=f"Teste: {v['successes']}/{v['attempts']} · sequência {v['streak']}/{v['required_streak']}"
            if v['achieved']:text+=f" · marco atingido (geração {v['first_achieved_generation']})"
            self.text(text,(24,h-94),17,GOLD)
        if self.history:
            self.text(f'Melhor média: {self.history[-1]["best"]:.2f}',(24,h-66),17,GOLD)
            self.text(f'Média da população: {self.history[-1]["mean"]:.2f}',(24,h-39),17,MUTED)
        if r:
            pg.draw.rect(self.screen,BG,(0,h-104,right,104))
            self.text(f'Ação {r.record["trace"][r.frame]["steps"]} de {r.record["trace"][-1]["steps"]}',(24,h-92),19,GOLD)
            self.slider('position',(32,h-54,right-64,25),r.frame,r.last)
        self.button('Rede neural: '+('ocultar' if self.show_neural else 'mostrar'),(x,800,bw,36),'neural',active=self.show_neural)
        self.button('Encerrar treino' if not self.finished else 'Fechar',(x,h-60,bw,40),'quit')
        self.draw_popup();pg.display.flip();self.last_draw=time.monotonic()

    def action(self,action):
        r=self.replay_state
        if self.busy and action in ('replay','graphs','generation','trial'):return
        if action=='neural':self.show_neural=not self.show_neural
        elif action=='pause':
            if r:r.paused=not r.paused
            elif not self.finished:self.paused=not self.paused
        elif action=='step':
            if r and r.paused:r.seek(r.frame+1)
            elif self.paused and not self.finished:self.single_step=True
        elif action=='back':self.pending='back'
        elif action=='replay' and self.champion and not r:self.pending='replay'
        elif action=='graphs':self.pending='graphs'
        elif action=='low':self.toggle_low_cost()
        elif action=='view':self.teacher_view=not self.teacher_view
        elif action=='ids':self.show_ids=not self.show_ids
        elif action=='auto':self.mode='champion' if self.mode=='population' else 'population'
        elif action in ('prev_rat','next_rat') and self.episodes:self.selected=(self.selected+(-1 if action=='prev_rat' else 1))%len(self.episodes)
        elif action in ('generation','trial'):self.open_choices(action)
        elif action=='quit':raise StopTraining()

    def controls(self):
        pg=self.pg
        events=pg.event.get()
        for e in events:
            if e.type==pg.QUIT:self.closed=True;raise StopTraining()
            if e.type==pg.VIDEORESIZE:
                self.screen=pg.display.set_mode((max(1150,e.w),max(900,e.h)),pg.RESIZABLE)
                self.background=None;self.background_key=None;self.sprites.clear();self.dragging=None;self.draw()
            if self.popup:
                p=self.popup
                if e.type==pg.MOUSEWHEEL:p['offset']=max(0,min(max(0,len(p['items'])-8),p['offset']-e.y))
                elif e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE:self.popup=None
                elif e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    for rect,value in p.get('targets',[]):
                        if rect.collidepoint(e.pos):
                            try:
                                if p['kind']=='generation':self.replay_state.select_generation(value)
                                else:self.replay_state.select_trial(value)
                            except (OSError,ValueError,KeyError) as exc:self.notice=f'Replay indisponível: {exc}'
                            break
                    self.popup=None
                continue
            if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                for name,(rect,maximum) in self.sliders.items():
                    if rect.inflate(12,14).collidepoint(e.pos):self.dragging=name;self.set_slider(name,e.pos[0]);break
                else:
                    for rect,action,enabled in self.buttons:
                        if rect.collidepoint(e.pos):
                            if enabled:self.action(action)
                            break
                    else:
                        for rect,index in reversed(self.click_targets):
                            if rect.collidepoint(e.pos):self.selected=index;break
            elif e.type==pg.MOUSEMOTION and self.dragging:self.set_slider(self.dragging,e.pos[0])
            elif e.type==pg.MOUSEBUTTONUP and e.button==1:self.dragging=None
            elif e.type==pg.KEYDOWN:
                keys={pg.K_SPACE:'pause',pg.K_RIGHT:'step',pg.K_v:'view',pg.K_i:'ids',pg.K_r:'replay',pg.K_c:'auto',pg.K_TAB:'next_rat',pg.K_g:'graphs',pg.K_b:'low',pg.K_n:'neural',pg.K_q:'quit'}
                if e.key==pg.K_ESCAPE:self.action('back' if self.replay_state else 'quit')
                elif e.key==pg.K_RETURN and self.replay_state:self.action('back')
                elif e.key in keys:self.action(keys[e.key])
                elif e.key in (pg.K_PLUS,pg.K_EQUALS,pg.K_KP_PLUS):self.speed_index=min(len(SPEEDS)-1,self.speed_index+1)
                elif e.key in (pg.K_MINUS,pg.K_KP_MINUS):self.speed_index=max(0,self.speed_index-1)

        if any(e.type in (pg.KEYDOWN,pg.MOUSEBUTTONDOWN,pg.MOUSEBUTTONUP,pg.MOUSEWHEEL) or (e.type==pg.MOUSEMOTION and self.dragging) for e in events):
            self.draw()  # Controles respondem mesmo em lotes grandes de ações.

    def open_analysis(self):
        old_pause=self.paused;old_replay_pause=self.replay_state.paused if self.replay_state else None
        self.paused=True
        if self.replay_state:self.replay_state.paused=True
        folder=self.base/self.settings['output_dir']
        command=[sys.executable,str(ROOT/'training_analysis.py'),'--results',str(folder)]
        if self.run_dir:command+=['--current',str(self.run_dir)]
        process=None
        try:
            self.draw('Treino pausado · análise em outra janela')
            with tempfile.TemporaryFile(mode='w+b') as errors:
                process=subprocess.Popen(command,stderr=errors);self.analysis_process=process
                self.draw('Treino pausado · feche a janela de análise para voltar')
                while process.poll() is None:
                    # A janela principal continua respondendo a fechamento, sem avançar.
                    for e in self.pg.event.get():
                        if e.type==self.pg.QUIT:self.closed=True;raise StopTraining()
                        if e.type==self.pg.KEYDOWN and e.key==self.pg.K_ESCAPE:process.terminate()
                    self.clock.tick(20)
                if process.returncode not in (0,-15):
                    errors.seek(0);self.analysis_error=errors.read().decode(errors='replace')
                    print(self.analysis_error,file=sys.stderr)
                    self.notice='Falha nos gráficos. Veja o terminal e requirements-treino.txt.'
        finally:
            if process and process.poll() is None:
                process.terminate()
                try:process.wait(timeout=2)
                except subprocess.TimeoutExpired:process.kill();process.wait()
            self.analysis_process=None;self.paused=old_pause
            if self.replay_state:self.replay_state.paused=old_replay_pause
            self.dragging=None
            if not self.closed:self.draw()

    def service_pending(self):
        pending=self.pending;self.pending=None
        if pending=='graphs':self.open_analysis()
        elif pending=='replay':self.replay(self.champion)

    def gate(self):
        self.service_pending()
        while self.paused and not self.finished:
            if self.single_step:self.single_step=False;return
            self.clock.tick(30);self.draw();self.controls();self.service_pending()

    def observer(self,event,**data):
        if event=='busy':
            self.busy=f"{data['phase']} · {data['elapsed']:.1f}s"
            self.controls()
            if time.monotonic()-self.last_draw>.08:self.draw()
        elif event=='busy_end':
            self.busy=''
            if not self.closed:self.draw()
        elif event=='trial':
            self.episodes=data['episodes'];self.generation=data['generation'];self.trial=data['trial'];self.total=data['total'];self.sprites.clear()
            self.draw();self.controls();self.gate()
        elif event=='step':
            self.episodes=data['episodes'];self.counter+=1
            self.controls();self.gate()
            batch=self.speed
            if batch is None:
                if time.monotonic()-self.last_draw>=1/(self.low_fps if self.low_cost else 30):self.draw()
            elif self.counter%batch==0:
                self.clock.tick(30)
                if not self.low_cost or time.monotonic()-self.last_draw>=1/self.low_fps:self.draw()
        elif event=='generation_end':
            self.champion=data['champion'];self.history=data['history'];self.validation=data.get('validation');self.draw('Geração concluída e salva')
            if self.mode=='champion':self.replay(self.champion)

    def replay(self,champion,sources=None):
        if not champion:return
        old_pause=self.paused;self.paused=True
        if sources is None:
            sources=sorted((p for p in self.run_dir.glob('campeao_*.json') if p.stem.split('_')[-1].isdigit()),key=lambda p:int(p.stem.split('_')[-1])) if self.run_dir else []
        self.replay_state=ReplayCursor(champion,sources);self.popup=None;self.dragging=None;self.pending=None
        last=time.monotonic()
        try:
            while True:
                self.draw('Treinamento preservado · navegando no replay');self.controls()
                if self.pending=='back':self.pending=None;break
                if self.pending=='graphs':self.pending=None;self.open_analysis();last=time.monotonic()
                r=self.replay_state;now=time.monotonic()
                if not r.paused and not self.popup and now-last>=1/self.settings['display']['replay_fps']:
                    for _ in range(self.speed or max(1,r.last+1)):r.advance()
                    last=now
                self.clock.tick(self.low_fps if self.low_cost and not r.paused else 30)
        finally:
            self.replay_state=None;self.paused=old_pause;self.popup=None;self.dragging=None;self.single_step=False
            if not self.closed:self.draw()

    def menu(self):
        pg=self.pg;modes=('fixed','suite','generated');labels=('Mapa fixo','Conjunto de mapas','Mapa novo por geração')
        while True:
            self.screen.fill(BG);w,h=self.screen.get_size();self.buttons=[]
            self.text('EVOLUÇÃO NO LABIRINTO',(w//2-285,180),34,GOLD)
            self.text(f'{self.settings["population_size"]} ratos · {self.settings["trials_per_map"]} tentativas/mapa · {self.settings["generations"]} gerações',(w//2-300,245),21)
            for i,mode in enumerate(modes):self.button(labels[i],(w//2-240,310+i*52,480,42),'mode:'+mode,active=self.settings['environment']['mode']==mode)
            self.button('Iniciar treinamento',(w//2-240,500,480,48),'start',active=True)
            self.button('Analisar treinos salvos',(w//2-240,562,480,44),'graphs')
            self.text('Opções adicionais em treino_config.json',(w//2-240,640),18,MUTED)
            if self.notice:self.text(self.notice,(24,h-45),17,GOLD)
            pg.display.flip()
            for e in pg.event.get():
                if e.type==pg.QUIT:self.closed=True;return False
                if e.type==pg.KEYDOWN:
                    if e.key==pg.K_ESCAPE:return False
                    if e.key==pg.K_RETURN:return True
                    if e.key in (pg.K_1,pg.K_2,pg.K_3):self.settings['environment']['mode']=modes[e.key-pg.K_1]
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                    for rect,action,enabled in self.buttons:
                        if rect.collidepoint(e.pos):
                            if action=='start':return True
                            if action=='graphs':self.open_analysis()
                            if action.startswith('mode:'):self.settings['environment']['mode']=action.split(':')[1]
                            break
            self.clock.tick(30)

    def finish(self,trainer):
        self.finished=True
        while not self.closed:
            try:
                self.draw('Interrompido · resultados das gerações completas' if trainer.cancelled else 'Treino concluído · explore replays e gráficos')
                self.controls();self.service_pending();self.clock.tick(30)
            except StopTraining:return
