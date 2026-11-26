"""Jogador: nome, cor, posição e pontuação. Sem OpenGL."""

PLAYER_COLORS = [
    ("Vermelho", (0.90, 0.20, 0.20)),
    ("Azul", (0.20, 0.45, 0.95)),
    ("Verde", (0.20, 0.80, 0.30)),
    ("Amarelo", (0.95, 0.85, 0.20)),
]


class Player:
    def __init__(self, index, name=None, position=None):
        """Cria o jogador com nome, cor, posição e pontuação iniciais."""
        color_name, rgb = PLAYER_COLORS[index]
        self.index = index
        self.name = name or f"Jogador {index + 1}"
        self.color_name = color_name
        self.color = rgb
        self.position = position
        self.score = 0
        self.invisible = False
        self.turns_played = 0  # jogadas próprias, incluindo passes de vez

    def change_score(self, delta):
        """Aplica uma variação sem deixar a pontuação abaixo de zero.

        Retorna a variação efetivamente aplicada.
        """
        before = self.score
        self.score = max(0, self.score + delta)
        return self.score - before
