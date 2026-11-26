"""Renderização 3D da mina: iluminação, texturas, skybox, itens, jogadores e partículas.
"""
import math
import random

from OpenGL.GL import *
from OpenGL.GLU import *

from items import ItemKind
from models import Models, box, mix, plane, set_material
from textures import make_textures

CELL = 2.0
WALL_H = 1.8
OUTER_H = 2.4
WALL_T = 0.25
FOG_COLOR = (0.16, 0.14, 0.12, 1.0)
FLOOR_BASE = (0.68, 0.63, 0.54)
MOVE_TIME = 0.45
LIGHT_SLOTS = [GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4]


class Renderer:
    def __init__(self):
        """Inicializa o objeto e seus valores principais."""
        self.tex = {}
        self.models = None
        self.game = None
        self.size = 6
        self.half = 3 * CELL
        self.decor = []
        self.anims = {}
        self.headings = {}
        self.particles = []
        self.clock = 0.0
        self.mv = self.proj = self.vp = None

    # ----- Inicialização e vínculo com o jogo -----

    def init_gl(self):
        """Ativa texturas, profundidade, iluminação, transparência e neblina."""
        self.tex = make_textures()
        self.models = Models(self.tex)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_NORMALIZE)
        glShadeModel(GL_SMOOTH)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.30, 0.27, 0.24, 1.0))
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogf(GL_FOG_DENSITY, 0.018)
        glFogfv(GL_FOG_COLOR, FOG_COLOR)
        glClearColor(*FOG_COLOR)

    def bind(self, game):
        """Prepara a cena para uma nova partida (ou para o cenário de fundo do menu)."""
        self.game = game
        self.size = game.size
        self.half = game.size * CELL / 2
        self.anims.clear()
        self.headings.clear()
        self.particles.clear()
        self.decor = self._build_decor(game)

    def _build_decor(self, game):
        """Decoração em quadros sem itens e sem jogadores iniciais: pedras, cristais e baús."""
        rng = random.Random()
        reserved = {p.position for p in game.players}
        decor = []
        for pos in game.board.positions():
            if pos in game.board.items or pos in reserved:
                continue
            if rng.random() < 0.3:
                kind = rng.choice(("rocks", "crystals", "chest"))
                decor.append((pos, kind, rng.randrange(1 << 30)))
        return decor

    # ----- Coordenadas -----

    def _world_xz(self, pos):
        """Converte uma posição da matriz em coordenadas horizontal e vertical 3D."""
        r, c = pos
        off = (self.size - 1) / 2
        return (c - off) * CELL, (r - off) * CELL

    def world_point(self, pos):
        """Retorna o ponto central usado para efeitos visuais em um quadro."""
        x, z = self._world_xz(pos)
        return [x, 0.9, z]

    def _torch_points(self):
        """Calcula as posições das tochas ao redor da mina."""
        e = self.half - 0.35
        return [(-e, -e), (e, -e), (-e, e), (e, e), (0, -e), (0, e), (-e, 0), (e, 0)]

    # ----- Animação -----

    def start_move(self, index, start_cell, end_cell):
        """Inicia a animação de deslocamento de um jogador entre dois quadros."""
        ax, az = self._world_xz(start_cell)
        bx, bz = self._world_xz(end_cell)
        self.anims[index] = {"a": (ax, az), "b": (bx, bz), "t": 0.0}
        self.headings[index] = math.degrees(math.atan2(bx - ax, bz - az))

    def is_busy(self):
        """Indica se algum jogador ainda está realizando um movimento animado."""
        return bool(self.anims)

    def update(self, dt):
        """Avança animações de movimento e remove partículas já concluídas."""
        self.clock += dt
        for index in list(self.anims):
            self.anims[index]["t"] += dt
            if self.anims[index]["t"] >= MOVE_TIME:
                del self.anims[index]
        alive = []
        for pos, vel, left, total, color in self.particles:
            left -= dt
            if left <= 0:
                continue
            vel[1] -= 4.0 * dt
            for i in range(3):
                pos[i] += vel[i] * dt
            alive.append([pos, vel, left, total, color])
        self.particles = alive

    def burst(self, point, color, count=40, speed=2.2, life=1.2):
        """Partículas que explodem a partir de um ponto (diamante, pista, armadilha)."""
        for _ in range(count):
            ang = random.uniform(0, 2 * math.pi)
            spd = random.uniform(0.3, 1.0) * speed
            vel = [math.cos(ang) * spd, random.uniform(0.5, 1.5) * speed, math.sin(ang) * spd]
            self.particles.append([list(point), vel, life * random.uniform(0.6, 1.0), life, color])

    def _player_pose(self, player):
        """Calcula a posição, o giro e o salto do jogador durante o movimento."""
        heading = self.headings.get(player.index, 0.0)
        anim = self.anims.get(player.index)
        if anim is None:
            x, z = self._world_xz(player.position)
            return x, 0.0, z, heading, 0.0
        s = min(1.0, anim["t"] / MOVE_TIME)
        ease = s * s * (3 - 2 * s)
        (ax, az), (bx, bz) = anim["a"], anim["b"]
        x = ax + (bx - ax) * ease
        z = az + (bz - az) * ease
        y = 0.25 * math.sin(math.pi * s)  # pequeno salto ao andar
        return x, y, z, heading, 1.0

    # ----- Seleção por mouse -----

    def store_matrices(self):
        """Guarda as matrizes necessárias para converter mouse em quadro."""
        self.mv = glGetDoublev(GL_MODELVIEW_MATRIX)
        self.proj = glGetDoublev(GL_PROJECTION_MATRIX)
        self.vp = glGetIntegerv(GL_VIEWPORT)

    def pick(self, x, y_gl):
        """Quadro sob o ponteiro: intersecta o raio com o plano do piso (y = 0)."""
        if self.mv is None or self.game is None:
            return None
        try:
            near = gluUnProject(x, y_gl, 0.0, self.mv, self.proj, self.vp)
            far = gluUnProject(x, y_gl, 1.0, self.mv, self.proj, self.vp)
        except Exception:
            return None
        dy = far[1] - near[1]
        if abs(dy) < 1e-9:
            return None
        t = -near[1] / dy
        if t < 0:
            return None
        wx = near[0] + t * (far[0] - near[0])
        wz = near[2] + t * (far[2] - near[2])
        off = (self.size - 1) / 2
        c = round(wx / CELL + off)
        r = round(wz / CELL + off)
        if 0 <= r < self.size and 0 <= c < self.size:
            return (r, c)
        return None

    # ----- Desenho -----

    def draw(self, legal=(), cursor=None, hover=None):
        """Desenha todos os elementos da cena da partida em ordem."""
        if self.game is None:
            return
        self.store_matrices()
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_FOG)
        self._setup_lights()
        self._draw_skybox()
        self._draw_ground()
        self._draw_outer_walls()
        self._draw_floor(legal, cursor, hover)
        self._draw_inner_walls()
        self._draw_decor()
        self._draw_torches()
        self._draw_items()
        self._draw_players()
        self._draw_particles()

    def _setup_lights(self):
        """Configura a luz principal e a iluminação animada das tochas."""
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glLightfv(GL_LIGHT0, GL_POSITION, (0.3, 1.0, 0.4, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.68, 0.60, 0.52, 1.0))
        glLightfv(GL_LIGHT0, GL_SPECULAR, (0.32, 0.28, 0.24, 1.0))
        flicker = 0.9 + 0.1 * math.sin(self.clock * 9.0)
        for slot, (x, z) in zip(LIGHT_SLOTS, self._torch_points()[:4]):
            glEnable(slot)
            glLightfv(slot, GL_POSITION, (x, 0.95, z, 1.0))
            glLightfv(slot, GL_DIFFUSE, (1.0 * flicker, 0.6 * flicker, 0.25 * flicker, 1.0))
            glLightfv(slot, GL_SPECULAR, (0.3, 0.2, 0.1, 1.0))
            glLightf(slot, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(slot, GL_LINEAR_ATTENUATION, 0.0)
            glLightf(slot, GL_QUADRATIC_ATTENUATION, 0.06)

    def _draw_skybox(self):
        """Caverna ao redor da mina: cubo grande com textura de rocha escura e cristais distantes."""
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        self.models.use("cavern")
        glColor4f(0.9, 0.85, 0.8, 1.0)
        box(90, 90, 90, uv=6)
        self.models.use(None)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)

    def _draw_ground(self):
        """Desenha o chão exterior texturizado ao redor da mina."""
        self.models.use("rock")
        set_material((0.5, 0.46, 0.42), shine=2, spec=0.0)
        glPushMatrix()
        glTranslatef(0, -0.03, 0)
        plane(60, 60, 0.0, uv=12)
        glPopMatrix()

    def _draw_outer_walls(self):
        """Constrói as quatro paredes externas que cercam o tabuleiro."""
        self.models.use("wall")
        set_material((0.5, 0.46, 0.42), shine=5, spec=0.05)
        h, t, height = self.half, WALL_T, OUTER_H
        spans = (
            (0, -(h + t / 2), 2 * h + 2 * t, t),
            (0, h + t / 2, 2 * h + 2 * t, t),
            (-(h + t / 2), 0, t, 2 * h + 2 * t),
            (h + t / 2, 0, t, 2 * h + 2 * t),
        )
        for x, z, sx, sz in spans:
            glPushMatrix()
            glTranslatef(x, height / 2, z)
            box(sx, height, sz, uv=2)
            glPopMatrix()
        self.models.use(None)

    def _draw_floor(self, legal, cursor, hover):
        """Desenha os 36 quadros, marca visitas e destaca movimentos disponíveis."""
        self.models.use("floor")
        inner = CELL - 0.04
        for pos in self.game.board.positions():
            x, z = self._world_xz(pos)
            visitor = self.game.board.visited_by.get(pos)
            color = FLOOR_BASE
            if visitor is not None:
                color = mix(FLOOR_BASE, self.game.players[visitor].color, 0.5)
            set_material(color, shine=2, spec=0.0)
            glPushMatrix()
            glTranslatef(x, 0.01, z)
            plane(inner, inner, 0.0)
            glPopMatrix()
        self.models.use(None)

        for pos in self.game.board.positions():
            visitor = self.game.board.visited_by.get(pos)
            if visitor is None:
                continue
            x, z = self._world_xz(pos)
            glPushMatrix()
            glTranslatef(x, 0.03, z)
            glRotatef(-90, 1, 0, 0)
            set_material(self.game.players[visitor].color, alpha=0.8, shine=2, spec=0.0)
            gluDisk(self.models.q, 0.0, 0.3, 20, 1)
            glPopMatrix()

        # destaques: quadros que o jogador da vez pode alcançar, cursor e ponteiro
        glDisable(GL_LIGHTING)
        for pos in legal:
            alpha = 0.6 if pos in (cursor, hover) else 0.3
            x, z = self._world_xz(pos)
            glPushMatrix()
            glTranslatef(x, 0.05, z)
            glColor4f(1.0, 0.95, 0.3, alpha)
            glBegin(GL_QUADS)
            glVertex3f(-inner / 2, 0, -inner / 2)
            glVertex3f(inner / 2, 0, -inner / 2)
            glVertex3f(inner / 2, 0, inner / 2)
            glVertex3f(-inner / 2, 0, inner / 2)
            glEnd()
            glPopMatrix()
        glEnable(GL_LIGHTING)

    def _draw_inner_walls(self):
        """Constrói as paredes internas sorteadas entre os quadros da mina."""
        self.models.use("wall")
        set_material((0.42, 0.38, 0.34), shine=5, spec=0.05)
        for edge in self.game.board.walls:
            a, b = tuple(edge)
            ax, az = self._world_xz(a)
            bx, bz = self._world_xz(b)
            cx, cz = (ax + bx) / 2, (az + bz) / 2
            if a[0] == b[0]:  # mesma linha: parede ao longo do eixo z
                sx, sz = WALL_T, CELL + WALL_T
            else:
                sx, sz = CELL + WALL_T, WALL_T
            glPushMatrix()
            glTranslatef(cx, WALL_H / 2, cz)
            box(sx, WALL_H, sz, uv=1)
            glPopMatrix()
        self.models.use(None)

    def _draw_decor(self):
        """Distribui pedras, cristais e baús nos quadros decorativos."""
        for pos, kind, seed in self.decor:
            x, z = self._world_xz(pos)
            rng = random.Random(seed)
            glPushMatrix()
            glTranslatef(x + rng.uniform(-0.5, 0.5), 0.0, z + rng.uniform(-0.5, 0.5))
            glRotatef(rng.uniform(0, 360), 0, 1, 0)
            if kind == "rocks":
                self.models.rocks(seed)
            elif kind == "crystals":
                self.models.crystals(seed)
            else:
                self.models.chest()
            glPopMatrix()

    def _draw_torches(self):
        """Posiciona as tochas e anima sua chama ao longo da cena."""
        for i, (x, z) in enumerate(self._torch_points()):
            glPushMatrix()
            glTranslatef(x, 0.0, z)
            self.models.torch(self.clock, i)
            glPopMatrix()

    def _draw_items(self):
        """Desenha apenas diamantes, pistas e armadilhas já revelados pelo jogador."""
        board = self.game.board
        for pos, item in board.items.items():
            if not board.is_revealed(pos):
                continue  # itens ficam ocultos até alguém entrar no quadro
            if item.kind is ItemKind.DIAMOND and item.consumed:
                continue  # diamante já coletado
            x, z = self._world_xz(pos)
            glPushMatrix()
            glTranslatef(x, 0.0, z)
            if item.kind is ItemKind.DIAMOND:
                self.models.diamond(item.value, self.clock)
            elif item.kind is ItemKind.CLUE:
                self.models.clue(self.clock)
            elif item.kind is ItemKind.TUNNEL:
                self.models.tunnel(self.clock)
            else:
                glDepthMask(GL_FALSE)
                self.models.hideout(self.clock)
                glDepthMask(GL_TRUE)
            glPopMatrix()

    def _draw_players(self):
        """Desenha os avatares, seus movimentos e o efeito de invisibilidade."""
        for player in self.game.players:
            x, y, z, heading, walking = self._player_pose(player)
            alpha = 0.25 if player.invisible else 1.0
            glPushMatrix()
            glTranslatef(x, y, z)
            glRotatef(heading, 0, 1, 0)
            if alpha < 1.0:
                glDepthMask(GL_FALSE)
            self.models.avatar(player.index, player.color, self.clock, alpha=alpha, walking=walking)
            if alpha < 1.0:
                glDepthMask(GL_TRUE)
            glPopMatrix()

    def _draw_particles(self):
        """Desenha e atualiza os brilhos e partículas dos itens encontrados."""
        if not self.particles:
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glDepthMask(GL_FALSE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glPointSize(5.0)
        glBegin(GL_POINTS)
        for pos, _vel, left, total, color in self.particles:
            glColor4f(color[0], color[1], color[2], max(0.0, left / total))
            glVertex3f(pos[0], pos[1], pos[2])
        glEnd()
        glPointSize(1.0)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_TRUE)
        glEnable(GL_LIGHTING)
