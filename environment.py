"""Regras independentes do Pygame, compartilhadas pelo humano e pelo NEAT."""
import random
import math
import json
from pathlib import Path
from collections import deque

ACTIONS = {'up': (0,-1), 'down': (0,1), 'left': (-1,0), 'right': (1,0)}

DEFAULT_RULES = {
    'action_seconds': 0.5,
    'move_energy_cost': 1.0,
    'regen_points': 1.0,
    'regen_interval_seconds': 5.0,
    'vision_range': 3,
    'sniff_range_multiplier': 2,
    'sniff_energy_cost': 20.0,
    'sniff_duration_actions': 3,
    'initial_direction': 'up',
}


def validate_rules(values=None):
    rules = {**DEFAULT_RULES, **(values or {})}
    unknown = set(rules) - set(DEFAULT_RULES)
    if unknown:
        raise ValueError(f'Regras desconhecidas: {sorted(unknown)}')
    for key in ('action_seconds', 'move_energy_cost', 'regen_interval_seconds', 'sniff_energy_cost'):
        v = rules[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise ValueError(f'{key}: use um número positivo e finito.')
    v = rules['regen_points']
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
        raise ValueError('regen_points: use um número não negativo e finito.')
    for key in ('vision_range', 'sniff_range_multiplier', 'sniff_duration_actions'):
        if type(rules[key]) is not int or rules[key] < 1:
            raise ValueError(f'{key}: use um inteiro positivo.')
    if rules['vision_range'] * rules['sniff_range_multiplier'] > 12:
        raise ValueError('O alcance ampliado máximo é 12 células.')
    if rules['move_energy_cost'] > 100 or rules['sniff_energy_cost'] >= 100:
        raise ValueError('Custo de movimento <= 100; custo da fungada < 100.')
    if rules['initial_direction'] not in ACTIONS:
        raise ValueError('initial_direction: up, down, left ou right.')
    return rules


def load_rules(config, base):
    # Configurações salvas de um treino contêm a cópia efetiva das regras.
    if 'rules' in config:
        return validate_rules(config['rules'])
    path = Path(base) / config.get('rules_file', 'regras.json')
    return validate_rules(json.loads(path.read_text(encoding='utf-8')))


def input_count(rules):
    radius = rules['vision_range'] * rules['sniff_range_multiplier']
    return (2 * radius + 1) ** 2 * 4 + 6

class Maze:
    def __init__(self, lines, rules=None):
        self.rules = validate_rules(rules)
        self.rows = tuple(lines)
        if not self.rows or not self.rows[0] or len({len(r) for r in self.rows}) != 1:
            raise ValueError('O mapa precisa ser retangular e não vazio.')
        self.width, self.height = len(self.rows[0]), len(self.rows)
        starts=[]; self.initial_cheese=set()
        for y,row in enumerate(self.rows):
            for x,c in enumerate(row):
                if c not in '#.RQ ': raise ValueError(f'Símbolo inválido: {c}')
                if c=='R': starts.append((x,y))
                if c=='Q': self.initial_cheese.add((x,y))
        if len(starts)!=1 or not self.initial_cheese:
            raise ValueError('Use exatamente um R e pelo menos um Q.')
        self.start=starts[0]
        visited={self.start}; queue=deque(visited)
        while queue:
            x,y=queue.popleft()
            for dx,dy in ACTIONS.values():
                pos=(x+dx,y+dy)
                if self.walkable(pos) and pos not in visited:
                    visited.add(pos); queue.append(pos)
        if not self.initial_cheese <= visited: raise ValueError('Há queijo sem caminho acessível.')
        self.reset()

    def walkable(self,pos):
        x,y=pos
        return 0<=x<self.width and 0<=y<self.height and self.rows[y][x]!='#'

    @property
    def done(self):
        return self.won or self.dead

    @property
    def perception_radius(self):
        return self.rules['vision_range'] * self.rules['sniff_range_multiplier']

    @property
    def can_sniff(self):
        return not self.done and self.energy > self.rules['sniff_energy_cost']

    def reset(self):
        self.pos = self.start
        self.cheese = set(self.initial_cheese)
        self.steps = 0
        self.collisions = 0
        self.won = False
        self.dead = False
        self.energy = 100.0
        self.simulated_seconds = 0.0
        self.regen_elapsed = 0.0
        self.direction = self.rules['initial_direction']
        self.sniff_remaining = 0
        self.sniff_memory = set()
        self.last_action = None
        self._visibility_cache = {}

    def relative_position(self, forward, right):
        dx, dy = ACTIONS[self.direction]
        return (self.pos[0] + forward*dx - right*dy,
                self.pos[1] + forward*dy + right*dx)

    def in_perception_grid(self, pos):
        return max(abs(pos[0]-self.pos[0]), abs(pos[1]-self.pos[1])) <= self.perception_radius

    def cone(self, radius):
        return {self.relative_position(f, r)
                for f in range(1, radius+1) for r in range(1-f, f)
                if self.in_bounds(self.relative_position(f, r))}

    def in_bounds(self, pos):
        return 0 <= pos[0] < self.width and 0 <= pos[1] < self.height

    def clear_line(self, target):
        """Raio entre centros; paredes de esquina também bloqueiam a visão."""
        x, y = self.pos
        tx, ty = target
        dx, dy = tx-x, ty-y
        sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
        ax, ay = abs(dx), abs(dy)
        tdx = 1/ax if ax else math.inf
        tdy = 1/ay if ay else math.inf
        nx, ny = tdx/2, tdy/2
        while (x, y) != target:
            if abs(nx-ny) < 1e-12:
                # Um raio não atravessa o encontro de duas células de parede.
                if not self.walkable((x+sx, y)) or not self.walkable((x, y+sy)):
                    return False
                x += sx; y += sy; nx += tdx; ny += tdy
            elif nx < ny:
                x += sx; nx += tdx
            else:
                y += sy; ny += tdy
            if (x, y) == target:
                return True  # A primeira parede é visível, o que há atrás não.
            if not self.walkable((x, y)):
                return False
        return True

    def visible_cells(self):
        radius = self.perception_radius if self.sniff_remaining else self.rules['vision_range']
        key = (self.pos, self.direction, radius)
        if key not in self._visibility_cache:
            self._visibility_cache[key] = frozenset({self.pos} | {
                p for p in self.cone(radius) if self.clear_line(p)})
        return self._visibility_cache[key]

    def perceived_cheese(self):
        remembered = self.sniff_memory if self.sniff_remaining else set()
        return {p for p in self.cheese & (set(self.visible_cells()) | remembered)
                if self.in_perception_grid(p)}

    def step(self, action):
        """Relógio de ações compartilhado pelo humano e pelo NEAT."""
        if action not in (*ACTIONS, 'sniff'):
            raise ValueError('Ação desconhecida.')
        result = {'moved': False, 'collected': False, 'done': self.done, 'accepted': False}
        if self.done or (action == 'sniff' and not self.can_sniff):
            return result  # Tecla desabilitada não gasta tempo, nem energia.
        self.last_action = action
        self.steps += 1
        self.energy = max(0.0, self.energy - self.rules[
            'sniff_energy_cost' if action == 'sniff' else 'move_energy_cost'])
        if action == 'sniff':
            self.sniff_remaining = self.rules['sniff_duration_actions']
        else:
            self.direction = action
            dx, dy = ACTIONS[action]
            dest = (self.pos[0]+dx, self.pos[1]+dy)
            result['moved'] = self.walkable(dest)
            if result['moved']:
                self.pos = dest
            else:
                self.collisions += 1
        result['collected'] = self.pos in self.cheese
        if result['collected']:
            self.cheese.remove(self.pos)
            self.energy = 100.0
        self.won = not self.cheese
        self.simulated_seconds = self.steps * self.rules['action_seconds']
        self.regen_elapsed += self.rules['action_seconds']
        ticks = math.floor((self.regen_elapsed+1e-10)/self.rules['regen_interval_seconds'])
        self.regen_elapsed = max(0.0, self.regen_elapsed - ticks*self.rules['regen_interval_seconds'])
        self.energy = min(100.0, self.energy + ticks*self.rules['regen_points'])
        self.dead = not self.won and self.energy <= 0
        if self.sniff_remaining:
            self.sniff_memory.update(self.cheese & self.cone(self.perception_radius))
            if action != 'sniff':
                self.sniff_remaining -= 1
        self.sniff_memory.intersection_update(self.cheese)
        if not self.sniff_remaining:
            self.sniff_memory.clear()
        result.update(done=self.done, accepted=True)
        return result


def generate(width=19,height=13,cheeses=4,seed=42,loops=0.12):
    """DFS abre corredores conectados; loops remove algumas paredes internas."""
    if type(width)!=int or type(height)!=int or not (5<=width<=51 and 5<=height<=51):
        raise ValueError('Largura e altura devem ser inteiros entre 5 e 51.')
    if width%2==0 or height%2==0: raise ValueError('Use dimensões ímpares.')
    if not 0<=loops<=1: raise ValueError('loops deve estar entre 0 e 1.')
    rng=random.Random(seed); grid=[['#']*width for _ in range(height)]
    grid[1][1]='.'; stack=[(1,1)]
    while stack:
        x,y=stack[-1]; options=[]
        for dx,dy in [(2,0),(-2,0),(0,2),(0,-2)]:
            nx,ny=x+dx,y+dy
            if 0<nx<width-1 and 0<ny<height-1 and grid[ny][nx]=='#': options.append((nx,ny))
        if not options: stack.pop(); continue
        nx,ny=rng.choice(options)
        grid[(y+ny)//2][(x+nx)//2]='.'; grid[ny][nx]='.'; stack.append((nx,ny))
    for y in range(1,height-1):
        for x in range(1,width-1):
            if grid[y][x]=='#' and rng.random()<loops:
                horizontal=grid[y][x-1]==grid[y][x+1]=='.'
                vertical=grid[y-1][x]==grid[y+1][x]=='.'
                if horizontal or vertical: grid[y][x]='.'
    floor=[(x,y) for y in range(height) for x in range(width) if grid[y][x]=='.' and (x,y)!=(1,1)]
    if type(cheeses)!=int or not 1<=cheeses<=len(floor): raise ValueError('Quantidade de queijos inválida.')
    for x,y in rng.sample(floor,cheeses): grid[y][x]='Q'
    grid[1][1]='R'
    return Maze([''.join(row) for row in grid])
