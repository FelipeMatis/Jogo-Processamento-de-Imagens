import random
from enum import Enum

from board import Board, start_positions
from items import Event, apply_item, generate_mine
from player import Player

BOARD_SIZE = 6

DIFFICULTIES = {
    "facil": {"label": "Fácil", "wall_chance": 0.12, "diamond_chance": 0.90},
    "medio": {"label": "Médio", "wall_chance": 0.20, "diamond_chance": 0.80},
    "dificil": {"label": "Difícil", "wall_chance": 0.28, "diamond_chance": 0.65},
}


class GameState(Enum):
    PLAYING = "jogando"
    PAUSED = "pausado"
    FINISHED = "finalizado"


class Game:
    def __init__(self, num_players=2, names=None, difficulty="medio", seed=None, size=BOARD_SIZE):
        """Inicializa o objeto e seus valores principais."""
        if num_players not in (2, 3, 4):
            raise ValueError("A partida aceita de 2 a 4 jogadores.")
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Dificuldade desconhecida: {difficulty}")
        self.num_players = num_players
        self.names = list(names or [])
        self.difficulty = difficulty
        self.size = size
        self.seed = seed
        total = size * size
        # Jogadas totais: múltiplo do número de jogadores (36 em 6x6 para 2, 3 ou 4).
        self.total_moves = total - total % num_players
        self.rng = random.Random(seed)
        self.board = None
        self.players = []
        self.current = 0
        self.moves_played = 0
        self.state = GameState.PLAYING
        self.events = []    # eventos da última jogada
        self.history = []   # todos os eventos da partida
        self._setup()

    # ----- Estado e consultas -----

    @property
    def current_player(self):
        """Retorna o jogador quandoestá em andamento."""
        return self.players[self.current]

    @property
    def remaining_moves(self):
        """Calcula quantas jogadas faltam para terminar a partida."""
        return self.total_moves - self.moves_played

    @property
    def finished(self):
        """Indica se todas as jogadas foram realizadas."""
        return self.state is GameState.FINISHED

    def legal_moves(self):
        """Quadros adjacentes livres para o jogador da vez."""
        player = self.current_player
        return [n for n in self.board.neighbors(player.position)
                if not self.board.is_occupied(n)]

    def ranking(self):
        """Lista de (posição, jogador). Empates dividem a mesma posição."""
        ordered = sorted(self.players, key=lambda p: (-p.score, p.index))
        return [(1 + sum(1 for q in self.players if q.score > p.score), p)
                for p in ordered]

    def winners(self):
        """Retorna os jogadores que têm a maior pontuação final."""
        best = max(p.score for p in self.players)
        return [p for p in self.players if p.score == best]


    def move_to(self, target):
        """Executa a jogada do jogador da vez. Retorna os eventos gerados."""
        if self.state is not GameState.PLAYING:
            raise RuntimeError("A partida não está em andamento.")
        if target not in self.legal_moves():
            raise ValueError(f"Movimento inválido para {target}.")

        self.events = []
        player = self.current_player
        self.board.vacate(player.position)
        self.board.occupy(target, player.index)
        player.position = target
        self.board.mark_visit(target, player.index)
        player.turns_played += 1

        item = self.board.items.get(target)
        if item is not None and not item.consumed:
            opponents = [p for p in self.players if p is not player]
            for event in apply_item(item, player, opponents, target):
                self._emit(event)

        self._end_turn()
        return list(self.events)

    def pause(self):
        """Suspende a partida enquanto ela estiver em andamento."""
        if self.state is GameState.PLAYING:
            self.state = GameState.PAUSED

    def resume(self):
        """Retoma a partida que está pausada."""
        if self.state is GameState.PAUSED:
            self.state = GameState.PLAYING

    def restart(self):
        """Gera uma nova mina e reinicia a partida com os mesmos jogadores."""
        self._setup()

    # ----- Internos -----

    def _setup(self):
        """Cria uma nova mina e posiciona novamente todos os jogadores."""
        cfg = DIFFICULTIES[self.difficulty]
        self.board = Board(self.size, cfg["wall_chance"], self.rng)
        starts = start_positions(self.size, self.num_players)
        self.players = []
        for index, pos in enumerate(starts):
            name = self.names[index].strip() if index < len(self.names) else ""
            self.players.append(Player(index, name or None, pos))
            self.board.occupy(pos, index)
            self.board.mark_visit(pos, index)
        generate_mine(self.board, diamond_chance=cfg["diamond_chance"], reserved=starts)
        self.current = 0
        self.moves_played = 0
        self.state = GameState.PLAYING
        self.events = []
        self.history = []
        self._begin_turn()

    def _emit(self, event):
        """Adiciona o evento à jogada atual e ao histórico da partida."""
        self.events.append(event)
        self.history.append(event)

    def _end_turn(self):
        """Conta a jogada, encerra a partida se necessário ou passa a vez."""
        self.moves_played += 1
        if self.moves_played >= self.total_moves:
            self._finish()
            return
        self.current = (self.current + 1) % self.num_players
        self._begin_turn()

    def _begin_turn(self):
        """Prepara a vez do jogador atual. Se ele não tiver movimento, passa a vez."""
        while True:
            player = self.current_player
            player.invisible = False  # o esconderijo dura até a próxima vez do jogador
            if self.legal_moves():
                return
            self._emit(Event("pass", player.index,
                             f"{player.name} não tem para onde ir e passa a vez."))
            player.turns_played += 1
            self.moves_played += 1
            if self.moves_played >= self.total_moves:
                self._finish()
                return
            self.current = (self.current + 1) % self.num_players

    def _finish(self):
        """Marca o fim da partida e registra o evento de encerramento."""
        self.state = GameState.FINISHED
        self._emit(Event("finish", -1, "Fim da partida!"))
