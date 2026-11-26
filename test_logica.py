"""Testes da lógica pura do jogo (sem OpenGL).

Execute:  python test_logica.py
"""
import os
import random
import tempfile
import unittest

import records
from board import Board, start_positions
from game import Game, GameState
from items import Item, ItemKind, apply_item
from player import Player


def play_full(num_players, seed):
    """Joga uma partida inteira com escolhas aleatórias, checando invariantes a cada jogada."""
    game = Game(num_players, difficulty="medio", seed=seed)
    chooser = random.Random(seed)
    while not game.finished:
        moves = game.legal_moves()
        assert moves, "jogador da vez sem movimento com a partida em andamento"
        assert len({p.position for p in game.players}) == num_players, "dois jogadores no mesmo quadro"
        assert all(p.score >= 0 for p in game.players), "pontuação negativa"
        game.move_to(chooser.choice(moves))
    return game


class BoardTests(unittest.TestCase):
    def test_36_cells_and_connected_maps(self):
        """Confirma 36 quadros e uma mina conectada em vários mapas."""
        for seed in range(30):
            board = Board(6, 0.3, random.Random(seed))
            self.assertEqual(len(board.positions()), 36)
            self.assertTrue(board.is_connected())

    def test_start_positions_are_distinct(self):
        """Confirma que cada jogador começa em um canto diferente."""
        for n in (2, 3, 4):
            self.assertEqual(len(set(start_positions(6, n))), n)


class ItemTests(unittest.TestCase):
    def test_clue_adds_three(self):
        """Confirma que a pista PROSSIGA soma 3 quilates."""
        p = Player(0)
        apply_item(Item(ItemKind.CLUE), p)
        self.assertEqual(p.score, 3)

    def test_tunnel_never_below_zero(self):
        """Confirma que o túnel penaliza sem deixar pontuação negativa."""
        p = Player(0)
        p.score = 4
        events = apply_item(Item(ItemKind.TUNNEL), p)
        self.assertEqual(p.score, 0)
        self.assertEqual(events[0].amount, -4)

    def test_hideout_makes_invisible_and_penalizes_opponents(self):
        """Confirma invisibilidade e perda de 5 quilates dos oponentes."""
        p, a, b = Player(0), Player(1), Player(2)
        a.score, b.score = 2, 20
        apply_item(Item(ItemKind.HIDEOUT), p, [a, b])
        self.assertTrue(p.invisible)
        self.assertEqual((a.score, b.score), (0, 15))

    def test_item_applies_only_once(self):
        """Confirma que um item coletado não pode ser aplicado novamente."""
        p = Player(0)
        item = Item(ItemKind.DIAMOND, 6)
        apply_item(item, p)
        apply_item(item, p)
        self.assertEqual(p.score, 6)


class GameRulesTests(unittest.TestCase):
    def test_moves_per_player_for_2_3_and_4(self):
        """Confirma 18, 12 ou 9 jogadas para partidas de 2, 3 ou 4 jogadores."""
        for n, per_player in {2: 18, 3: 12, 4: 9}.items():
            game = play_full(n, seed=n * 7)
            self.assertEqual(game.moves_played, 36)
            self.assertEqual([p.turns_played for p in game.players], [per_player] * n)
            self.assertEqual(game.state, GameState.FINISHED)

    def test_mine_composition(self):
        """Confirma a distribuição de pistas, armadilhas e diamantes da mina."""
        game = Game(2, seed=3)
        kinds = [i.kind for i in game.board.items.values()]
        self.assertEqual(kinds.count(ItemKind.CLUE), 2)     # 5% de 36
        self.assertEqual(kinds.count(ItemKind.TUNNEL), 2)   # metade das armadilhas (10%)
        self.assertEqual(kinds.count(ItemKind.HIDEOUT), 2)
        for item in game.board.items.values():
            if item.kind is ItemKind.DIAMOND:
                self.assertTrue(1 <= item.value <= 10)

    def test_no_items_on_starting_cells(self):
        """Confirma que nenhum item começa sobre os cantos dos jogadores."""
        game = Game(4, seed=5)
        for p in game.players:
            self.assertNotIn(p.position, game.board.items)

    def test_pause_blocks_moves_and_restart_resets(self):
        """Confirma pausa bloqueada, reinício limpo e estado de partida restaurado."""
        game = play_full(3, seed=21)
        game.restart()
        self.assertEqual(game.moves_played, 0)
        self.assertEqual(game.state, GameState.PLAYING)
        self.assertTrue(all(p.score == 0 for p in game.players))
        game.pause()
        with self.assertRaises(RuntimeError):
            game.move_to(game.legal_moves()[0])

    def test_ranking_shares_position_on_ties(self):
        """Confirma posições iguais no ranking quando há empate."""
        game = Game(3, seed=2)
        for p, s in zip(game.players, [10, 10, 4]):
            p.score = s
        self.assertEqual([(r, p.index) for r, p in game.ranking()], [(1, 0), (1, 1), (3, 2)])


class RecordsTests(unittest.TestCase):
    def test_keeps_top_10_sorted(self):
        """Confirma que o ranking de recordes conserva os 10 maiores."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.json")
            records.add_records([("A", s, 2, "medio") for s in range(12)], path)
            entries = records.load(path)
            self.assertEqual(len(entries), 10)
            self.assertEqual(entries[0]["score"], 11)

    def test_corrupt_file_is_ignored(self):
        """Confirma que um arquivo JSON inválido é tratado como sem registros."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("isto não é json")
            self.assertEqual(records.load(path), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
