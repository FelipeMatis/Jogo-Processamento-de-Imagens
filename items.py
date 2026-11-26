
from dataclasses import dataclass
from enum import Enum

DIAMOND_MIN = 1
DIAMOND_MAX = 10
CLUE_BONUS = 3
TUNNEL_PENALTY = 10
HIDEOUT_PENALTY = 5
CLUE_RATIO = 0.05
TRAP_RATIO = 0.10


class ItemKind(Enum):
    DIAMOND = "diamante"
    CLUE = "pista"
    TUNNEL = "tunel"
    HIDEOUT = "esconderijo"


@dataclass
class Item:
    kind: ItemKind
    value: int = 0          # quilates (apenas diamantes)
    consumed: bool = False  # True depois que o efeito já foi aplicado


@dataclass
class Event:
    """Acontecimento gerado por uma jogada. Usado pela interface e pelos efeitos visuais."""
    kind: str               # "diamond", "clue", "tunnel", "hideout", "pass", "finish"
    player: int             # índice do jogador envolvido (-1 se nenhum)
    message: str
    amount: int = 0         # variação de quilates provocada pelo evento
    position: tuple = None  # quadro onde ocorreu


def generate_mine(board, diamond_chance=0.8, reserved=(), clue_ratio=CLUE_RATIO, trap_ratio=TRAP_RATIO):
    """Distribui pistas, armadilhas e diamantes nos quadros não reservados.

    Pistas e armadilhas ocupam uma porcentagem fixa dos quadros (5% e 10%), arredondada.
    As armadilhas são divididas igualmente entre túneis e esconderijos.
    """
    rng = board.rng
    total = board.size * board.size
    candidates = [p for p in board.positions() if p not in reserved]
    rng.shuffle(candidates)

    n_clues = round(total * clue_ratio)
    n_traps = round(total * trap_ratio)
    n_tunnels = n_traps // 2
    n_hideouts = n_traps - n_tunnels
    plan = ([ItemKind.CLUE] * n_clues
            + [ItemKind.TUNNEL] * n_tunnels
            + [ItemKind.HIDEOUT] * n_hideouts)
    if len(plan) > len(candidates):
        raise ValueError("Quadros insuficientes para pistas e armadilhas.")

    board.items = {}
    for pos, kind in zip(candidates, plan):
        board.items[pos] = Item(kind)
    for pos in candidates[len(plan):]:
        if rng.random() < diamond_chance:
            board.items[pos] = Item(ItemKind.DIAMOND, rng.randint(DIAMOND_MIN, DIAMOND_MAX))
    return board.items


def apply_item(item, player, opponents=(), position=None):
    """Aplica o efeito do item ao jogador que entrou no quadro. Retorna os eventos."""
    if item.consumed:
        return []
    item.consumed = True

    if item.kind is ItemKind.DIAMOND:
        player.change_score(item.value)
        return [Event("diamond", player.index,
                      f"{player.name} encontrou um diamante de {item.value} quilates!",
                      item.value, position)]

    if item.kind is ItemKind.CLUE:
        player.change_score(CLUE_BONUS)
        return [Event("clue", player.index,
                      f"Pista PROSSIGA! {player.name} ganha {CLUE_BONUS} quilates.",
                      CLUE_BONUS, position)]

    if item.kind is ItemKind.TUNNEL:
        change = player.change_score(-TUNNEL_PENALTY)
        return [Event("tunnel", player.index,
                      f"Túnel sem saída! {player.name} perde {-change} quilates.",
                      change, position)]

    # ESCONDERIJO: o jogador fica invisível e cada oponente perde quilates.
    player.invisible = True
    total = sum(op.change_score(-HIDEOUT_PENALTY) for op in opponents)
    return [Event("hideout", player.index,
                  f"Esconderijo secreto! {player.name} fica invisível; "
                  f"os oponentes perdem {-total} quilates no total.",
                  total, position)]
