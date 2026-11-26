"""Matriz da mina: quadros, paredes entre quadros, ocupação e visitas.

Lógica pura, sem OpenGL. Posições são tuplas (linha, coluna).
As paredes ficam nas arestas entre quadros vizinhos; o perímetro é desenhado à parte.
"""
import random
from collections import deque

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))
MAX_WALL_ATTEMPTS = 100


class Board:
    def __init__(self, size=6, wall_chance=0.2, rng=None):
        """Inicializa o tabuleiro e distribui suas paredes."""
        if size < 2:
            raise ValueError("O tabuleiro precisa ter pelo menos 2x2 quadros.")
        self.size = size
        self.rng = rng if rng is not None else random.Random()
        self.walls = set()      # arestas bloqueadas, cada uma como frozenset({a, b})
        self.items = {}         # posição -> Item (preenchido por items.generate_mine)
        self.visited_by = {}    # posição -> índice do jogador que visitou primeiro
        self.occupant = {}      # posição -> índice do jogador que está nela agora
        self._generate_walls(wall_chance)

    def positions(self):
        """Lista todas as coordenadas da matriz."""
        return [(r, c) for r in range(self.size) for c in range(self.size)]

    def in_bounds(self, pos):
        """Verifica se a coordenada pertence ao tabuleiro."""
        r, c = pos
        return 0 <= r < self.size and 0 <= c < self.size

    def has_wall_between(self, a, b):
        """Verifica se existe uma parede entre dois quadros."""
        return frozenset((a, b)) in self.walls

    def neighbors(self, pos):
        """Lista os vizinhos alcançáveis, dentro do mapa e sem paredes."""
        r, c = pos
        result = []
        for dr, dc in DIRECTIONS:
            nxt = (r + dr, c + dc)
            if self.in_bounds(nxt) and not self.has_wall_between(pos, nxt):
                result.append(nxt)
        return result

    def is_occupied(self, pos):
        """Indica se um jogador ocupa o quadro informado."""
        return pos in self.occupant

    def occupy(self, pos, player_index):
        """Coloca um jogador no quadro, desde que ele esteja vazio."""
        if pos in self.occupant:
            raise ValueError(f"Quadro {pos} já está ocupado.")
        self.occupant[pos] = player_index

    def vacate(self, pos):
        """Remove o jogador que está no quadro informado."""
        self.occupant.pop(pos, None)

    def mark_visit(self, pos, player_index):
        """Marca o primeiro jogador que visitou o quadro."""
        self.visited_by.setdefault(pos, player_index)

    def is_revealed(self, pos):
        """Informa se o conteúdo do quadro já foi revelado."""
        return pos in self.visited_by

    def is_connected(self):
        """Confirma que todos os quadros são alcançáveis a partir de (0, 0)."""
        start = (0, 0)
        seen = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for nxt in self.neighbors(current):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return len(seen) == self.size * self.size

    def _generate_walls(self, wall_chance):
        """Sorteia paredes internas garantindo que o mapa continue conectado."""
        edges = []
        for r in range(self.size):
            for c in range(self.size):
                if c + 1 < self.size:
                    edges.append(frozenset(((r, c), (r, c + 1))))
                if r + 1 < self.size:
                    edges.append(frozenset(((r, c), (r + 1, c))))
        for _ in range(MAX_WALL_ATTEMPTS):
            self.walls = {e for e in edges if self.rng.random() < wall_chance}
            if self.is_connected():
                return
        self.walls = set()  # fallback: mapa sem paredes internas


def start_positions(size, num_players):
    """Cantos iniciais: cada jogador começa em um canto diferente."""
    if num_players not in (2, 3, 4):
        raise ValueError("A partida aceita de 2 a 4 jogadores.")
    corners = [(0, 0), (size - 1, size - 1), (0, size - 1), (size - 1, 0)]
    return corners[:num_players]
