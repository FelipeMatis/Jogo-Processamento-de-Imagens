"""Modelos 3D compostos por primitivas: diamantes, cristais, baús, tochas, avatares etc."""
import math
import random

import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *


def set_material(rgb, alpha=1.0, shine=40.0, spec=0.5, emit=(0.0, 0.0, 0.0)):
    """Define a cor, a transparência e as propriedades de luz do material."""
    glColor4f(rgb[0], rgb[1], rgb[2], alpha)
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (spec, spec, spec, 1.0))
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, shine)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (emit[0], emit[1], emit[2], 1.0))


def mix(a, b, t):
    """Mistura duas cores usando um valor entre zero e um."""
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def tri(a, b, c):
    """Triângulo com normal calculada pelo produto vetorial, e UVs para texturas."""
    pa, pb, pc = (np.asarray(p, dtype=float) for p in (a, b, c))
    n = np.cross(pb - pa, pc - pa)
    length = np.linalg.norm(n)
    if length > 1e-9:
        n = n / length
    glNormal3f(n[0], n[1], n[2])
    for uv, p in zip(((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)), (pa, pb, pc)):
        glTexCoord2f(uv[0], uv[1])
        glVertex3f(p[0], p[1], p[2])


def box(sx, sy, sz, uv=1.0):
    """Paralelepípedo centrado na origem."""
    x, y, z = sx / 2, sy / 2, sz / 2
    faces = (
        ((0, 0, 1), [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]),
        ((0, 0, -1), [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)]),
        ((1, 0, 0), [(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)]),
        ((-1, 0, 0), [(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)]),
        ((0, 1, 0), [(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)]),
        ((0, -1, 0), [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)]),
    )
    glBegin(GL_QUADS)
    for normal, verts in faces:
        glNormal3f(*normal)
        for (u, v), p in zip(((0, 0), (1, 0), (1, 1), (0, 1)), verts):
            glTexCoord2f(u * uv, v * uv)
            glVertex3f(*p)
    glEnd()


def plane(sx, sz, y=0.0, uv=1.0):
    """Quadrado horizontal centrado na origem, voltado para cima."""
    x, z = sx / 2, sz / 2
    glBegin(GL_QUADS)
    glNormal3f(0, 1, 0)
    for (u, v), (px, pz) in zip(((0, 0), (1, 0), (1, 1), (0, 1)),
                                ((-x, -z), (x, -z), (x, z), (-x, z))):
        glTexCoord2f(u * uv, v * uv)
        glVertex3f(px, y, pz)
    glEnd()


class Models:
    def __init__(self, textures):
        """Inicializa o objeto e seus valores principais."""
        self.tex = textures
        self.q = gluNewQuadric()
        gluQuadricNormals(self.q, GLU_SMOOTH)
        gluQuadricTexture(self.q, GL_TRUE)

    def use(self, name):
        """Liga a textura pelo nome, ou desliga as texturas se name for None."""
        if name is None:
            glDisable(GL_TEXTURE_2D)
        else:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self.tex[name])

    # ----- Itens -----

    def diamond(self, value, t):
        """Octaedro facetado com brilho intenso; a cor muda de azul-branco para dourado conforme o valor."""
        tint = mix((0.6, 0.88, 1.0), (1.0, 0.86, 0.45), (value - 1) / 9.0)
        self.use(None)
        set_material(tint, shine=120, spec=1.0)
        ring = [(0.42 * math.cos(k * math.pi / 4), 0.0, 0.42 * math.sin(k * math.pi / 4))
                for k in range(8)]
        top, bottom = (0.0, 0.55, 0.0), (0.0, -0.4, 0.0)
        glPushMatrix()
        glTranslatef(0.0, 0.95 + 0.12 * math.sin(t * 2.0), 0.0)
        glRotatef(t * 50.0, 0, 1, 0)
        glBegin(GL_TRIANGLES)
        for k in range(8):
            a, b = ring[k], ring[(k + 1) % 8]
            tri(top, a, b)
            tri(bottom, b, a)
        glEnd()
        glPopMatrix()

    def clue(self, t):
        """Placa de pedra com seta verde luminosa (pista PROSSIGA)."""
        self.use("wall")
        set_material((0.6, 0.56, 0.5), shine=5, spec=0.05)
        glPushMatrix()
        glTranslatef(0, 0.45, 0)
        box(0.1, 0.9, 0.1)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 0.95, 0)
        box(0.8, 0.55, 0.14)
        glPopMatrix()
        self.use(None)
        glow = 0.4 + 0.3 * math.sin(t * 4.0)
        set_material((0.2, 1.0, 0.45), shine=30, spec=0.3, emit=(0.05, glow * 0.6, 0.1))
        glPushMatrix()
        glTranslatef(0, 0.95, 0.08)
        glBegin(GL_TRIANGLES)
        tri((-0.22, 0.02, 0.0), (0.22, 0.02, 0.0), (0.0, 0.3, 0.0))
        tri((-0.07, -0.25, 0.0), (0.07, -0.25, 0.0), (0.07, 0.04, 0.0))
        tri((-0.07, -0.25, 0.0), (0.07, 0.04, 0.0), (-0.07, 0.04, 0.0))
        glEnd()
        glPopMatrix()

    def tunnel(self, t):
        """Buraco escuro no piso, arco de pedra e sinal de perigo (túnel sem saída)."""
        self.use(None)
        set_material((0.03, 0.02, 0.02), shine=2, spec=0.0)
        glPushMatrix()
        glTranslatef(0, 0.02, 0)
        glRotatef(-90, 1, 0, 0)
        gluDisk(self.q, 0.0, 0.72, 24, 1)
        glPopMatrix()
        self.use("wall")
        set_material((0.45, 0.4, 0.36), shine=5, spec=0.05)
        for x in (-0.7, 0.7):
            glPushMatrix()
            glTranslatef(x, 0.7, 0)
            box(0.24, 1.4, 0.24)
            glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 1.45, 0)
        box(1.64, 0.26, 0.26)
        glPopMatrix()
        self.use(None)
        set_material((1.0, 0.15, 0.1), shine=30, spec=0.3,
                     emit=(0.5 + 0.3 * math.sin(t * 6.0), 0.05, 0.05))
        glPushMatrix()
        glTranslatef(0, 1.95, 0)
        gluSphere(self.q, 0.12, 10, 8)
        glPopMatrix()

    def hideout(self, t):
        """Pedestal de pedra com um orbe roxo translúcido (esconderijo secreto)."""
        self.use("wall")
        set_material((0.3, 0.28, 0.26), shine=5, spec=0.05)
        glPushMatrix()
        glTranslatef(0, 0.12, 0)
        box(0.9, 0.24, 0.9)
        glPopMatrix()
        self.use(None)
        glPushMatrix()
        glTranslatef(0, 0.85 + 0.08 * math.sin(t * 2.0), 0)
        set_material((0.65, 0.3, 0.95), alpha=0.35, shine=60, spec=0.8, emit=(0.25, 0.08, 0.4))
        gluSphere(self.q, 0.42, 20, 14)
        glPopMatrix()

    # ----- Decoração -----

    def chest(self):
        """Baú de madeira com tampa, faixas douradas e fecho."""
        self.use("wood")
        set_material((0.85, 0.7, 0.55), shine=12, spec=0.15)
        glPushMatrix()
        glTranslatef(0, 0.25, 0)
        box(0.9, 0.5, 0.6)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 0.61, 0)
        box(0.92, 0.22, 0.62)
        glPopMatrix()
        self.use(None)
        set_material((0.95, 0.75, 0.25), shine=90, spec=1.0)
        for x in (-0.3, 0.3):
            glPushMatrix()
            glTranslatef(x, 0.36, 0)
            box(0.07, 0.72, 0.64)
            glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 0.4, 0.33)
        box(0.14, 0.16, 0.05)
        glPopMatrix()

    def torch(self, t, phase):
        """Tocha de pé com chama emissiva e núcleo mais claro, que tremula."""
        self.use(None)
        set_material((0.35, 0.22, 0.12), shine=5, spec=0.0)
        glPushMatrix()
        glRotatef(-90, 1, 0, 0)
        gluCylinder(self.q, 0.05, 0.035, 0.85, 10, 1)
        glPopMatrix()
        flick = 0.02 * math.sin(t * 17.0 + phase) + 0.01 * math.sin(t * 31.0 + phase * 2)
        glPushMatrix()
        glTranslatef(0, 0.9, 0)
        set_material((1.0, 0.55, 0.15), alpha=0.9, shine=1, spec=0.0, emit=(1.0, 0.5, 0.1))
        gluSphere(self.q, 0.13 + flick, 10, 8)
        set_material((1.0, 0.95, 0.6), shine=1, spec=0.0, emit=(1.0, 0.9, 0.5))
        gluSphere(self.q, 0.06 + flick * 0.5, 8, 6)
        glPopMatrix()

    def rocks(self, seed):
        """Conjunto de pedras esferoides de tamanhos variados."""
        rng = random.Random(seed)
        self.use(None)
        for _ in range(rng.randint(2, 4)):
            r = rng.uniform(0.12, 0.3)
            shade = rng.uniform(0.35, 0.5)
            glPushMatrix()
            glTranslatef(rng.uniform(-0.5, 0.5), r * 0.6, rng.uniform(-0.5, 0.5))
            glScalef(1.0, rng.uniform(0.6, 0.9), 1.0)
            set_material((shade, shade * 0.92, shade * 0.85), shine=5, spec=0.05)
            gluSphere(self.q, r, 9, 7)
            glPopMatrix()

    def crystals(self, seed):
        """Aglomerado de cristais hexagonais pontiagudos, com textura e brilho."""
        rng = random.Random(seed)
        self.use("crystal")
        set_material((0.7, 0.92, 1.0), shine=110, spec=1.0, emit=(0.05, 0.1, 0.15))
        for _ in range(rng.randint(3, 5)):
            glPushMatrix()
            glTranslatef(rng.uniform(-0.45, 0.45), 0.0, rng.uniform(-0.45, 0.45))
            glRotatef(rng.uniform(-20, 20), 1, 0, 0)
            glRotatef(rng.uniform(-20, 20), 0, 0, 1)
            self._spike(rng.uniform(0.09, 0.16), rng.uniform(0.5, 1.0))
            glPopMatrix()
        self.use(None)

    def _spike(self, radius, height):
        """Desenha uma ponta de cristal a partir do tamanho indicado."""
        ring = [(radius * math.cos(k * math.pi / 3), 0.0, radius * math.sin(k * math.pi / 3))
                for k in range(6)]
        tip = (0.0, height, 0.0)
        glBegin(GL_TRIANGLES)
        for k in range(6):
            tri(ring[k], ring[(k + 1) % 6], tip)
        glEnd()

    # ----- Jogadores -----

    def avatar(self, index, color, t, alpha=1.0, walking=0.0):
        """Avatar humanoide. O acessório muda conforme o índice, para que cada jogador seja distinto."""
        skin = (0.93, 0.78, 0.62)
        dark = (0.16, 0.13, 0.11)
        self.use(None)
        phase = t * 9.0

        set_material(dark, alpha, shine=4, spec=0.0)
        for side in (-1, 1):
            glPushMatrix()
            glTranslatef(0.11 * side, 0.46, 0)
            glRotatef(math.sin(phase + (math.pi if side > 0 else 0.0)) * 28.0 * walking, 1, 0, 0)
            glTranslatef(0, -0.23, 0)
            box(0.13, 0.46, 0.15)
            glPopMatrix()

        set_material(color, alpha, shine=35, spec=0.4)
        glPushMatrix()
        glTranslatef(0, 0.72, 0)
        box(0.44, 0.5, 0.28)
        glPopMatrix()
        for side in (-1, 1):
            glPushMatrix()
            glTranslatef(0.3 * side, 0.72, 0)
            glRotatef(math.sin(phase + (math.pi if side < 0 else 0.0)) * 30.0 * walking, 1, 0, 0)
            glTranslatef(0, -0.2, 0)
            box(0.12, 0.42, 0.13)
            glPopMatrix()

        set_material(mix(color, (0, 0, 0), 0.35), alpha, shine=10, spec=0.1)
        glPushMatrix()
        glTranslatef(0, 0.74, -0.21)
        box(0.3, 0.36, 0.12)
        glPopMatrix()

        set_material(skin, alpha, shine=10, spec=0.1)
        glPushMatrix()
        glTranslatef(0, 1.12, 0)
        gluSphere(self.q, 0.2, 16, 12)
        glPopMatrix()

        style = index % 4
        if style == 0:  # explorador: chapéu com aba
            set_material(mix(color, (0, 0, 0), 0.2), alpha, shine=20, spec=0.2)
            glPushMatrix()
            glTranslatef(0, 1.28, 0)
            glRotatef(-90, 1, 0, 0)
            gluDisk(self.q, 0.0, 0.34, 20, 1)
            glPopMatrix()
            set_material(color, alpha, shine=20, spec=0.2)
            glPushMatrix()
            glTranslatef(0, 1.28, 0)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(self.q, 0.2, 0.2, 0.26, 16, 1)
            glPopMatrix()
        elif style == 1:  # mineiro: capacete com lanterna
            set_material(color, alpha, shine=80, spec=0.9)
            glPushMatrix()
            glTranslatef(0, 1.16, 0)
            gluSphere(self.q, 0.225, 16, 12)
            glPopMatrix()
            set_material((1.0, 0.95, 0.7), alpha, shine=5, spec=0.0, emit=(1.0, 0.95, 0.6))
            glPushMatrix()
            glTranslatef(0, 1.2, 0.22)
            gluSphere(self.q, 0.06, 8, 8)
            glPopMatrix()
        elif style == 2:  # aventureira: lenço colorido
            set_material(color, alpha, shine=15, spec=0.2)
            glPushMatrix()
            glTranslatef(0, 1.06, 0)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(self.q, 0.205, 0.205, 0.08, 16, 1)
            glPopMatrix()
            glPushMatrix()
            glTranslatef(0, 1.1, -0.2)
            box(0.12, 0.08, 0.14)
            glPopMatrix()
        else:  # guia: capuz
            set_material(color, alpha, shine=15, spec=0.2)
            glPushMatrix()
            glTranslatef(0, 1.13, 0)
            gluSphere(self.q, 0.24, 16, 12)
            glPopMatrix()

        # marcador flutuante na cor do jogador (pirâmide invertida)
        set_material(color, alpha, shine=60, spec=1.0, emit=mix((0, 0, 0), color, 0.35))
        glPushMatrix()
        glTranslatef(0, 1.62 + 0.08 * math.sin(t * 3.0), 0)
        glRotatef(t * 90.0, 0, 1, 0)
        base = [(0.12 * math.cos(k * math.pi / 2), 0.22, 0.12 * math.sin(k * math.pi / 2))
                for k in range(4)]
        glBegin(GL_TRIANGLES)
        for k in range(4):
            tri(base[k], base[(k + 1) % 4], (0.0, 0.0, 0.0))
        glEnd()
        glPopMatrix()
