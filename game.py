"""Execute: python3 game.py. A lógica do ambiente fica em environment.py."""
import argparse
import json
import math
from pathlib import Path
import pygame
from environment import Maze, generate, load_rules

ROOT=Path(__file__).resolve().parent
BG=(17,26,28); PANEL=(27,40,42); WHITE=(238,234,219); MUTED=(159,177,171); GOLD=(240,189,83)
KEYS={pygame.K_UP:'up',pygame.K_DOWN:'down',pygame.K_LEFT:'left',pygame.K_RIGHT:'right'}

class Game:
    def __init__(self,config):
        pygame.init()
        self.config_path=Path(config).resolve()
        self.screen=pygame.display.set_mode((1100,800),pygame.RESIZABLE)
        self.clock=pygame.time.Clock(); self.fonts={}; self.running=True
        self.mode='menu'; self.error=''; self.maze=None; self.buttons=[]; self.cache={}
        self.raw={name:pygame.image.load(str(ROOT/'assets'/f'{name}.png')).convert_alpha()
                  for name in ['mouse_walk','mouse_win','cheese','wall']}
        self.frames={}
        # Sprite sheets têm quatro quadros horizontais. O recorte é feito em memória.
        for name in ['mouse_walk','mouse_win']:
            sheet=self.raw[name]; w,h=sheet.get_size()
            self.frames[name]=[sheet.subsurface((i*w//4,0,(i+1)*w//4-i*w//4,h)).copy() for i in range(4)]
        self.read_config()
        self.start_rect=pygame.Rect(0,0,0,0)

    def read_config(self):
        self.config=json.loads(self.config_path.read_text(encoding='utf-8'))
        self.single=bool(self.config.get('single_step',True)); self.grid=bool(self.config.get('show_grid',False))
        self.duration=float(self.config.get('step_seconds',.16))
        if not .05<=self.duration<=1: raise ValueError('step_seconds deve ficar entre 0.05 e 1.')
        self.countdown_seconds=float(self.config.get('countdown_seconds',3))
        if not math.isfinite(self.countdown_seconds) or self.countdown_seconds<0:
            raise ValueError('countdown_seconds deve ser um número finito maior ou igual a zero.')
        self.rules=load_rules(self.config, self.config_path.parent)
        pygame.display.set_caption(self.config.get('title','Ratos em evolução'))

    def start(self,random_map=False):
        try:
            self.read_config() # Voltar ao menu e iniciar recarrega os arquivos; R só reinicia o estado.
            if random_map:
                self.seed=getattr(self,'seed',int(self.config.get('seed',42)))+1
                self.maze=generate(self.config.get('width',19),self.config.get('height',13),
                                   self.config.get('cheeses',4),self.seed,self.config.get('loops',.12))
                self.source=f'Gerado · semente {self.seed}'
            else:
                filename=self.config.get('map_file')
                if filename:
                    self.maze=Maze((self.config_path.parent/filename).read_text(encoding='utf-8').splitlines())
                    self.source=Path(filename).name
                else:
                    self.seed=int(self.config.get('seed',42))
                    self.maze=generate(self.config.get('width',19),self.config.get('height',13),
                                      self.config.get('cheeses',4),self.seed,self.config.get('loops',.12))
                    self.source=f'Gerado · semente {self.seed}'
            self.maze=Maze(self.maze.rows, self.rules)
            self.reset()
        except (ValueError,OSError,TypeError) as exc:
            self.error=str(exc); self.mode='menu'

    def reset(self):
        self.maze.reset(); self.error=''; self.elapsed=0
        self.countdown_remaining=self.countdown_seconds
        self.mode='countdown' if self.countdown_remaining>0 else 'playing'
        self.old=self.maze.pos; self.progress=1.; self.direction=self.maze.direction; self.flash=0.; self.win_time=0.

    def move(self,direction):
        if self.mode!='playing' or self.progress<1: return
        self.old=self.maze.pos
        result=self.maze.step(direction)
        self.direction=self.maze.direction
        if not result['accepted']: return
        self.progress=0 if result['moved'] else 1
        if result['collected']: self.flash=.5
        # Finalização visual espera a chegada ao centro da célula.
        if result['done'] and self.progress==1: self.mode='won' if self.maze.won else 'dead'

    def text(self,string,pos,size=24,color=WHITE,center=False):
        if size not in self.fonts: self.fonts[size]=pygame.font.SysFont('DejaVu Sans',size)
        surf=self.fonts[size].render(string,True,color)
        self.screen.blit(surf,surf.get_rect(center=pos) if center else pos)

    def energy_bar(self, energy, x, y, width=250):
        pygame.draw.rect(self.screen, (54,65,66), (x,y,width,14), border_radius=5)
        color = (94,204,150) if energy > 30 else (239,114,82)
        pygame.draw.rect(self.screen, color, (x,y,round(width*max(0,min(100,energy))/100),14), border_radius=5)

    def art(self,name,size,frame=None,angle=0):
        key=(name,int(size),frame,angle)
        if key not in self.cache:
            raw=self.raw[name] if frame is None else self.frames[name][frame]
            if name!='wall':
                rect=raw.get_bounding_rect(min_alpha=30)
                if rect.width: raw=raw.subsurface(rect)
            if angle: raw=pygame.transform.rotate(raw,angle)
            w,h=raw.get_size(); factor=size/max(w,h)
            self.cache[key]=pygame.transform.smoothscale(raw,(max(1,int(w*factor)),max(1,int(h*factor))))
        return self.cache[key]

    def button(self,label,rect,action):
        hover=rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen,(252,209,116) if hover else GOLD,rect,border_radius=12)
        self.text(label,rect.center,23,BG,True); self.buttons.append((rect,action))

    def draw(self):
        self.buttons=[]; self.screen.fill(BG); w,h=self.screen.get_size()
        if self.mode=='menu':
            self.text(self.config.get('title','Ratos em evolução').upper(),(w//2,110),42,GOLD,True)
            self.text('Um labirinto. Uma descoberta a cada passo.',(w//2,165),23,MUTED,True)
            img=self.art('mouse_win',235,0); self.screen.blit(img,img.get_rect(center=(w//2,330)))
            self.button('Iniciar jogo',pygame.Rect(w//2-145,480,290,52),'start')
            self.button('Novo labirinto',pygame.Rect(w//2-145,546,290,52),'generate')
            self.text('Setas para andar · Enter para iniciar',(w//2,635),21,MUTED,True)
            self.text('Mapas e regras podem ser alterados em config.json',(w//2,670),18,MUTED,True)
            if self.error:self.text(self.error[:95],(25,h-50),18,(255,140,130))
            return
        m=self.maze
        self.text(self.config.get('title','Ratos em evolução').upper(),(24,18),26,GOLD)
        collected=len(m.initial_cheese)-len(m.cheese)
        self.text(f'Queijos {collected}/{len(m.initial_cheese)}   Ações {m.steps}   Tempo sim. {m.simulated_seconds:.1f}s',(24,57),21)
        self.text(f'Energia {m.energy:.0f}/100',(w-280,18),21,GOLD)
        self.energy_bar(m.energy,w-280,48)
        sniff=f'Fungada: {m.sniff_remaining} ações' if m.sniff_remaining else 'F: fungada'
        if not m.can_sniff: sniff+=' · indisponível'
        self.text(sniff,(w-280,71),16,MUTED)
        self.text(f'{self.source}   •   '+('Passo a passo' if self.single else 'Movimento contínuo'),(24,89),17,MUTED)
        tile=max(6,min(66,(w-64)//m.width,(h-260)//m.height))
        ox=(w-m.width*tile)//2; oy=160+(h-260-m.height*tile)//2
        visible=m.visible_cells(); cheese=m.perceived_cheese()
        for y,row in enumerate(m.rows):
            for x,c in enumerate(row):
                rect=pygame.Rect(ox+x*tile,oy+y*tile,tile,tile)
                if (x,y) not in visible:
                    pygame.draw.rect(self.screen,(3,7,9),rect)
                elif c=='#':
                    wall=pygame.transform.scale(self.art('wall',tile),(tile,tile)); self.screen.blit(wall,rect)
                else:
                    pygame.draw.rect(self.screen,(193,182,155) if (x+y)%2 else (200,189,162),rect)
                    if self.grid: pygame.draw.rect(self.screen,(167,157,135),rect,1)
                if (x,y) in cheese:
                    if (x,y) not in visible: pygame.draw.circle(self.screen,GOLD,rect.center,max(3,int(tile*.38)),1)
                    img=self.art('cheese',tile*.76); self.screen.blit(img,img.get_rect(center=rect.center))
        t=self.progress; ease=t*t*(3-2*t)
        px=self.old[0]+(m.pos[0]-self.old[0])*ease; py=self.old[1]+(m.pos[1]-self.old[1])*ease
        frame=min(3,int(t*4)) if t<1 else 0
        angle={'up':0,'left':90,'down':180,'right':270}[self.direction]
        img=self.art('mouse_walk',tile*.97,frame,angle)
        self.screen.blit(img,img.get_rect(center=(ox+(px+.5)*tile,oy+(py+.5)*tile)))
        self.text('Setas: andar   F: fungada   Espaço: pausar   M: modo   G: grade',(24,h-61),18,MUTED)
        self.text('R: reiniciar   N: gerar mapa   Esc: menu',(24,h-34),18,MUTED)
        if self.mode=='countdown':
            # A mensagem fica no cabeçalho, sem cobrir o mapa a memorizar.
            self.text(f'Observe a visão inicial · Começa em {math.ceil(self.countdown_remaining)} s',(24,118),21,GOLD)
        if self.flash>0 and self.mode=='playing': self.text('Queijo coletado · energia restaurada!',(24,118),19,GOLD)
        if self.mode in ('paused','won','dead'):
            veil=pygame.Surface((w,h),pygame.SRCALPHA); veil.fill((8,16,18,220)); self.screen.blit(veil,(0,0))
            if self.mode=='paused':
                self.text('PAUSA',(w//2,h//2-30),44,GOLD,True)
                self.text('Espaço para continuar',(w//2,h//2+35),24,WHITE,True)
            else:
                self.text('TODOS OS QUEIJOS!' if m.won else 'ENERGIA ESGOTADA',(w//2,100),38,GOLD,True)
                self.text(f'{m.steps} ações · {m.simulated_seconds:.1f}s simulados · {self.elapsed:.1f}s reais',(w//2,155),24,WHITE,True)
                if m.dead: self.text('O rato morreu de fome. Tente outro caminho.',(w//2,205),22,WHITE,True)
                frame=[0,1,2,2,1,3][int(self.win_time*5)%6]
                img=self.art('mouse_win' if m.won else 'mouse_walk',240,frame if m.won else 0); self.screen.blit(img,img.get_rect(center=(w//2,350)))
                self.button('Jogar novamente',pygame.Rect(w//2-150,530,300,52),'reset')
                self.button('Novo labirinto',pygame.Rect(w//2-150,596,300,52),'generate')

    def event(self,event):
        if event.type==pygame.QUIT:self.running=False
        elif event.type==pygame.VIDEORESIZE:
            self.screen=pygame.display.set_mode((max(900,event.w),max(760,event.h)),pygame.RESIZABLE)
        elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            for rect,action in self.buttons:
                if rect.collidepoint(event.pos):
                    if action=='start':self.start()
                    elif action=='generate':self.start(True)
                    elif action=='reset':self.reset()
                    break
        elif event.type==pygame.KEYDOWN:
            key=event.key
            if key==pygame.K_ESCAPE:self.mode='menu'
            elif key==pygame.K_RETURN and self.mode=='menu':self.start()
            elif key==pygame.K_n:self.start(True)
            elif key==pygame.K_r and self.maze:self.reset()
            elif key==pygame.K_m:self.single=not self.single
            elif key==pygame.K_g:self.grid=not self.grid
            elif key==pygame.K_SPACE:
                if self.mode=='playing':self.mode='paused'
                elif self.mode=='paused':self.mode='playing'
            elif key==pygame.K_f:self.move('sniff')
            elif key in KEYS:self.move(KEYS[key])

    def update(self,dt):
        if self.mode=='countdown':
            self.countdown_remaining=max(0.,self.countdown_remaining-dt)
            if self.countdown_remaining<=1e-9:
                self.countdown_remaining=0.
                self.mode='playing'
            return  # Tempo de memorização nunca entra no cronômetro da partida.
        if self.mode=='playing':
            self.elapsed+=dt; self.flash=max(0,self.flash-dt)
            self.progress=min(1.,self.progress+dt/self.duration)
            if self.maze.done and self.progress>=1:
                self.mode='won' if self.maze.won else 'dead';return
            if not self.single and self.progress>=1:
                keys=pygame.key.get_pressed()
                for key,direction in KEYS.items():
                    if keys[key]:self.move(direction);break
        elif self.mode=='won': self.win_time+=dt

    def run(self):
        while self.running:
            dt=self.clock.tick(60)/1000
            for event in pygame.event.get():self.event(event)
            self.update(dt);self.draw();pygame.display.flip()
        pygame.quit()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Jogo manual de coleta de queijos.')
    parser.add_argument('--config',default=str(ROOT/'config.json'))
    args=parser.parse_args()
    try: Game(args.config).run()
    except (ValueError,OSError,TypeError) as exc:
        pygame.quit(); raise SystemExit(f'Não foi possível abrir o jogo: {exc}')
