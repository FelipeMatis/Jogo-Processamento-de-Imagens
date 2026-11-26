"""Texturas procedurais geradas em tempo de execução, sem arquivos de imagem."""
import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import gluBuild2DMipmaps

SIZE = 128


def _blur(a, passes):
    """Suavização com repetição nas bordas, o que mantém a textura ladrilhável."""
    for _ in range(passes):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0)
             + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5.0
    return a


def _noise(rng, passes):
    """Gera uma matriz aleatória suavizada para a textura."""
    n = _blur(rng.random((SIZE, SIZE)), passes)
    return (n - n.min()) / (n.max() - n.min() + 1e-9)


def _rock(rng, base):
    """Cria uma textura de pedra com sombreamento e fissuras."""
    coarse = _noise(rng, 5)
    fine = _noise(rng, 1)
    shade = 0.55 + 0.45 * (0.6 * coarse + 0.4 * fine)
    rgb = np.array(base)[None, None, :] * shade[..., None]
    rgb[np.abs(fine - 0.5) < 0.02] *= 0.6  # fissuras finas
    return rgb


def _floor(rng):
    """Cria a textura lajotada usada no piso da mina."""
    rgb = _rock(rng, (0.52, 0.46, 0.38))
    grout = (np.arange(SIZE) % 32) < 2     # juntas entre lajotas
    rgb[grout, :, :] *= 0.55
    rgb[:, grout, :] *= 0.55
    return rgb


def _wood(rng):
    """Cria as linhas onduladas da textura de madeira."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    stripes = np.sin(x * 2 * np.pi * 6 + 2.0 * _noise(rng, 3))
    shade = 0.75 + 0.25 * stripes
    return np.array((0.45, 0.27, 0.13))[None, None, :] * shade[..., None]


def _crystal(rng):
    """Cria uma textura azul com pequenos pontos brilhantes."""
    n = _noise(rng, 2)
    rgb = np.array((0.55, 0.85, 1.0))[None, None, :] * (0.6 + 0.4 * n)[..., None]
    rgb[rng.random((SIZE, SIZE)) > 0.985] = (1.0, 1.0, 1.0)  # brilhos
    return rgb


def _cavern(rng):
    """Cria a textura escura usada no fundo da caverna."""
    n = _noise(rng, 4)
    rgb = np.array((0.05, 0.06, 0.10))[None, None, :] * (0.6 + 0.8 * n)[..., None]
    rgb[rng.random((SIZE, SIZE)) > 0.996] = (0.6, 0.7, 1.0)  # cristais distantes
    return rgb


def _upload(rgb):
    """Envia a imagem gerada para a memória de textura do OpenGL."""
    img = (np.clip(rgb, 0.0, 1.0) * 255).astype(np.uint8)
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGB, SIZE, SIZE, GL_RGB, GL_UNSIGNED_BYTE, img)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    return tid


def make_textures(seed=7):
    """Cria todas as texturas. Deve ser chamada depois de criada a janela OpenGL."""
    rng = np.random.default_rng(seed)
    return {
        "rock": _upload(_rock(rng, (0.45, 0.41, 0.37))),
        "wall": _upload(_rock(rng, (0.36, 0.32, 0.30))),
        "floor": _upload(_floor(rng)),
        "wood": _upload(_wood(rng)),
        "crystal": _upload(_crystal(rng)),
        "cavern": _upload(_cavern(rng)),
    }
