"""Câmera orbital: girar ao redor da mina, aproximar (zoom) e mudar o ângulo de visão."""
import math

from OpenGL.GLU import gluLookAt


class OrbitCamera:
    MIN_PITCH, MAX_PITCH = 12.0, 85.0
    MIN_DIST, MAX_DIST = 6.0, 22.0

    def __init__(self):
        """Inicializa o objeto e seus valores principais."""
        self.target = (0.0, 0.6, 0.0)
        self.reset()

    def reset(self):
        """Restaura o ângulo, a inclinação e a distância padrão da câmera."""
        self.yaw = 35.0
        self.pitch = 50.0
        self.dist = 15.0

    def rotate(self, dyaw, dpitch):
        """Gira a câmera horizontalmente e limita sua inclinação vertical."""
        self.yaw = (self.yaw + dyaw) % 360.0
        self.pitch = min(self.MAX_PITCH, max(self.MIN_PITCH, self.pitch + dpitch))

    def zoom(self, delta):
        """delta negativo aproxima a câmera; positivo afasta."""
        self.dist = min(self.MAX_DIST, max(self.MIN_DIST, self.dist + delta))

    def eye(self):
        """Calcula a posição da câmera a partir do ângulo, da inclinação e do zoom."""
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        tx, ty, tz = self.target
        return (tx + self.dist * math.cos(pitch) * math.sin(yaw),
                ty + self.dist * math.sin(pitch),
                tz + self.dist * math.cos(pitch) * math.cos(yaw))

    def apply(self):
        """Direciona a visão da cena para o centro da mina."""
        ex, ey, ez = self.eye()
        tx, ty, tz = self.target
        gluLookAt(ex, ey, ez, tx, ty, tz, 0.0, 1.0, 0.0)
