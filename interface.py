"""Interface 2D sobreposta à cena 3D: botões, menus, HUD, pausa e tela final.
"""
from collections import namedtuple

from OpenGL.GL import * #renderizacao
from OpenGL.GLU import gluOrtho2D
from OpenGL.GLUT import * # Gerenciamento de janela, eventos de teclado/mouse e loop principal

from game import DIFFICULTIES

Button = namedtuple("Button", "action label x y w h")

GOLD = (1.0, 0.82, 0.35)
TEXT = (0.95, 0.92, 0.85)
DIM = (0.72, 0.67, 0.58)
PANEL = (0.07, 0.055, 0.045)
FONT_TITLE = GLUT_BITMAP_TIMES_ROMAN_24
FONT = GLUT_BITMAP_HELVETICA_18
FONT_SMALL = GLUT_BITMAP_HELVETICA_12

def begin_2d(w, h):
    """Ativa a projeção ortográfica usada para desenhar os menus e o HUD."""
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, w, h, 0)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_FOG)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def end_2d():
    """Restaurar a projeção 3D depois de desenhar a interface."""
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_FOG)
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()


def rect(x, y, w, h, color, alpha=0.85):
    """Desenha um painel ou fundo retangular em duas dimensões."""
    glColor4f(color[0], color[1], color[2], alpha)
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()


def frame(x, y, w, h, color=GOLD):
    """Desenha o contorno retangular de uma área da interface."""
    glColor3f(*color)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()
    glLineWidth(1.0)


def text(x, y, s, color=TEXT, font=FONT):
    """Escreve um texto bitmap na posição informada."""
    glColor3f(*color)
    glRasterPos2f(x, y)
    for ch in s:
        if ord(ch) < 256:  # as fontes GLUT cobrem o latim-1 (acentos incluídos)
            glutBitmapCharacter(font, ord(ch))


def text_width(s, font=FONT):
    """Calcula a largura ocupada por um texto na fonte selecionada."""
    return sum(glutBitmapWidth(font, ord(ch)) for ch in s if ord(ch) < 256)


def text_center(cx, y, s, color=TEXT, font=FONT):
    """Escreve um texto centralizado na coordenada horizontal informada."""
    text(cx - text_width(s, font) / 2, y, s, color, font)


def draw_button(b, hover=False, selected=False):
    """Desenha um botão com destaque para seleção ou passagem do mouse."""
    base = (0.45, 0.3, 0.1) if selected else (0.2, 0.16, 0.12)
    if hover:
        base = tuple(min(1.0, c + 0.15) for c in base)
    rect(b.x, b.y, b.w, b.h, base, 0.92)
    frame(b.x, b.y, b.w, b.h, GOLD if hover else (0.6, 0.45, 0.2))
    text_center(b.x + b.w / 2, b.y + b.h / 2 + 6, b.label, GOLD if hover else TEXT)


# ----- Layouts (usados tanto para desenhar quanto para detectar cliques) -----

def layout_menu(w, h):
    """Posiciona os botões da tela inicial."""
    bw, bh, x = 280, 52, w / 2 - 140
    y0 = h * 0.52
    return [Button("play", "JOGAR", x, y0, bw, bh),
            Button("instr", "INSTRUÇÕES", x, y0 + 70, bw, bh),
            Button("quit", "SAIR", x, y0 + 140, bw, bh)]


def layout_setup(w, h, num_players, names, focus):
    """Posiciona jogadores, dificuldade, nomes e ações da configuração."""
    cx = w / 2
    buttons = []
    for k, n in enumerate((2, 3, 4)):
        buttons.append(Button(f"players:{n}", f"{n} JOGADORES", cx - 220 + k * 150, 150, 140, 40))
    buttons.append(Button("diff", "", cx - 200, 215, 400, 40))
    for i in range(num_players):
        shown = names[i].strip() or f"Jogador {i + 1}"
        cursor = "|" if i == focus else ""
        buttons.append(Button(f"name:{i}", f"{i + 1}. {shown}{cursor}",
                              cx - 200, 285 + i * 56, 400, 44))
    buttons.append(Button("start", "INICIAR PARTIDA", cx - 150, h - 160, 300, 52))
    buttons.append(Button("back", "VOLTAR", cx - 150, h - 90, 300, 44))
    return buttons


def layout_back(w, h):
    """Posiciona o botão usado pelas telas informativas."""
    return [Button("back", "VOLTAR", w / 2 - 150, h - 90, 300, 44)]


def layout_playing(w, h):
    """Posiciona o botão de pausa durante a partida."""
    return [Button("pause", "PAUSA (P)", w - 150, 58, 136, 36)]


def layout_paused(w, h):
    """Posiciona continuar, reiniciar, menu e sair no painel de pausa."""
    px, py = (w - 360) / 2, (h - 320) / 2
    return [Button("continue", "CONTINUAR", w / 2 - 150, py + 80, 300, 44),
            Button("restart", "REINICIAR", w / 2 - 150, py + 136, 300, 44),
            Button("menu", "MENU PRINCIPAL", w / 2 - 150, py + 192, 300, 44),
            Button("quit", "SAIR", w / 2 - 150, py + 248, 300, 44)]


FINAL_PANEL = (640, 470)


def layout_finished(w, h):
    """Posiciona os botões exibidos ao finalizar a partida."""
    top = 70
    bw, gap = 190, 16
    x0 = w / 2 - (3 * bw + 2 * gap) / 2
    y = top + FINAL_PANEL[1] + 14
    return [Button("new", "NOVA PARTIDA", x0, y, bw, 44),
            Button("menu", "MENU", x0 + bw + gap, y, bw, 44),
            Button("quit", "SAIR", x0 + 2 * (bw + gap), y, bw, 44)]


# ----- Telas -----

def draw_menu(w, h, buttons, hover):
    """Desenha o título e os botões da tela inicial."""
    rect(0, 0, w, h, (0, 0, 0), 0.25)
    text_center(w / 2, h * 0.25, "PROCURANDO O TESOURO", GOLD, FONT_TITLE)
    text_center(w / 2, h * 0.25 + 34, "Uma mina escura. Diamantes escondidos. Armadilhas e pistas.", DIM, FONT)
    for b in buttons:
        draw_button(b, hover == b.action)


def draw_instructions(w, h, buttons, hover):
    """Desenha as regras, os controles e o botão de voltar."""
    px, py, pw, ph = (w - 800) / 2, 50, 800, h - 170
    rect(px, py, pw, ph, PANEL, 0.92)
    frame(px, py, pw, ph)
    text_center(w / 2, py + 40, "INSTRUÇÕES", GOLD, FONT_TITLE)
    lines = [
        "OBJETIVO: encontrar os diamantes de mais quilates (de 1 a 10). Vence quem somar mais.",
        "JOGADAS: são 36 no total, divididas igualmente: 18 (2 jogadores), 12 (3) ou 9 (4).",
        "MOVIMENTO: clique em um quadro destacado em amarelo, ou use as setas e Enter.",
        "ITENS: ficam ocultos até alguém entrar no quadro. Cada quadro visitado recebe a cor do jogador.",
        "DIAMANTE: de 1 a 10 quilates, somados à sua pontuação.",
        "PISTA PROSSIGA (5% dos quadros): +3 quilates.",
        "TÚNEL SEM SAÍDA (armadilha): -10 quilates. A pontuação nunca fica abaixo de zero.",
        "ESCONDERIJO SECRETO (armadilha): você fica invisível até sua próxima vez,",
        "      e cada oponente perde 5 quilates.",
        "CÂMERA: arraste o mouse para girar, use a roda ou +/- para zoom, A/D/W/S e V para resetar.",
        "PAUSA: tecla P ou ESC. Ao final, a partida registra as melhores pontuações.",
    ]
    for i, line in enumerate(lines):
        text(px + 26, py + 92 + i * 34, line, TEXT, FONT_SMALL)
    for b in buttons:
        draw_button(b, hover == b.action)


def draw_setup(w, h, buttons, hover, num_players, difficulty, focus):
    """Desenha a escolha de jogadores, nomes e dificuldade da partida."""
    rect(0, 0, w, h, (0, 0, 0), 0.35)
    text_center(w / 2, 60, "CONFIGURAR PARTIDA", GOLD, FONT_TITLE)
    text_center(w / 2, 128, "Número de jogadores", DIM)
    text_center(w / 2, 270, "Nomes (clique para editar; Tab alterna; Enter inicia)", DIM, FONT_SMALL)
    for b in buttons:
        if b.action == "diff":
            label = f"DIFICULDADE: {DIFFICULTIES[difficulty]['label'].upper()}"
            draw_button(b._replace(label=label), hover == b.action)
        elif b.action.startswith("players:"):
            n = int(b.action.split(":")[1])
            draw_button(b, hover == b.action, selected=(n == num_players))
        else:
            draw_button(b, hover == b.action)


def draw_hud(game, w, h, messages, toast, hover, buttons):
    """Desenha turno, ranking, pontuação, mensagens e controles durante o jogo."""
    cur = game.current_player
    rect(0, 0, w, 46, PANEL, 0.82)
    text(16, 30, "Vez de:", DIM)
    text(96, 30, cur.name + (" (invisível)" if cur.invisible else ""), cur.color, FONT)
    text(360, 30, f"Jogadas: {game.moves_played}/{game.total_moves}", TEXT)
    text(580, 30, f"Restantes: {game.remaining_moves}", TEXT)

    ranking = game.ranking()
    panel_h = 44 + 30 * len(ranking)
    rect(12, 58, 280, panel_h, PANEL, 0.8)
    frame(12, 58, 280, panel_h, (0.6, 0.45, 0.2))
    text(24, 82, "RANKING", GOLD)
    for i, (pos, p) in enumerate(ranking):
        y = 112 + i * 30
        if p is cur:
            rect(18, y - 18, 268, 26, p.color, 0.3)
        rect(24, y - 13, 14, 14, p.color, 1.0)
        text(46, y, f"{pos}º {p.name}", TEXT)
        text(200, y, f"{p.score} qt", GOLD)

    rect(12, h - 132, 640, 96, PANEL, 0.78)
    for i, (msg, color) in enumerate(messages):
        text(24, h - 108 + i * 19, msg, color, FONT_SMALL)

    if toast:
        msg, color, _life = toast
        tw = text_width(msg, FONT) + 40
        rect(w / 2 - tw / 2, h * 0.3 - 24, tw, 44, PANEL, 0.85)
        frame(w / 2 - tw / 2, h * 0.3 - 24, tw, 44, color)
        text_center(w / 2, h * 0.3 + 6, msg, color, FONT)

    help_line = ("Setas: escolher quadro | Enter ou clique: mover | Arrastar: girar | "
                 "Roda ou +/-: zoom | V: resetar câmera | P: pausa")
    text(12, h - 12, help_line, DIM, FONT_SMALL)
    for b in buttons:
        draw_button(b, hover == b.action)


def draw_pause(w, h, buttons, hover):
    """Desenha o painel escurecido e os comandos da pausa."""
    rect(0, 0, w, h, (0, 0, 0), 0.55)
    px, py = (w - 360) / 2, (h - 320) / 2
    rect(px, py, 360, 320, PANEL, 0.95)
    frame(px, py, 360, 320)
    text_center(w / 2, py + 50, "PAUSA", GOLD, FONT_TITLE)
    for b in buttons:
        draw_button(b, hover == b.action)


def draw_final(w, h, game, best, buttons, hover):
    """Desenha vencedor, placar final, recordes e ações da tela final."""
    rect(0, 0, w, h, (0, 0, 0), 0.5)
    pw, ph = FINAL_PANEL
    px, py = (w - pw) / 2, 70
    rect(px, py, pw, ph, PANEL, 0.95)
    frame(px, py, pw, ph)
    text_center(w / 2, py + 46, "FIM DE PARTIDA", GOLD, FONT_TITLE)

    winners = game.winners()
    if len(winners) == 1:
        headline = f"Vencedor: {winners[0].name} com {winners[0].score} quilates"
    else:
        headline = "Empate entre: " + ", ".join(p.name for p in winners)
    text_center(w / 2, py + 84, headline, GOLD)

    y = py + 124
    for pos, p in game.ranking():
        rect(px + 40, y - 13, 14, 14, p.color, 1.0)
        text(px + 64, y, f"{pos}º {p.name}", TEXT)
        text(px + 380, y, f"{p.score} quilates", GOLD)
        y += 26

    text(px + 40, py + 268, "MELHORES PONTUAÇÕES", GOLD)
    if not best:
        text(px + 40, py + 292, "Ainda não há registros.", DIM)
    for i, entry in enumerate(best[:5]):
        level = DIFFICULTIES.get(entry.get("difficulty"), {}).get("label", "")
        line = (f"{i + 1}. {entry['name']}  {entry['score']} qt  "
                f"({entry.get('players', '?')} jog., {level}, {entry.get('date', '')})")
        text(px + 40, py + 292 + i * 22, line, TEXT, FONT_SMALL)

    for b in buttons:
        draw_button(b, hover == b.action)
