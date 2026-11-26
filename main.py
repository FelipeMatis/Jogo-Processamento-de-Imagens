import sys
import time
import threading
import os
import atexit
from collections import deque

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

import interface as ui
import records
from camera import OrbitCamera
from game import DIFFICULTIES, Game
from renderer import MOVE_TIME, Renderer

WINDOW_W, WINDOW_H = 1140, 740
DIFF_ORDER = list(DIFFICULTIES.keys())
EVENT_COLORS = {
    "diamond": (1.0, 0.85, 0.35),
    "clue": (0.4, 1.0, 0.5),
    "tunnel": (1.0, 0.45, 0.4),
    "hideout": (0.8, 0.55, 1.0),
    "pass": (0.75, 0.75, 0.75),
    "finish": (1.0, 1.0, 1.0),
}
SOUND_EFFECTS = {
    "diamond": [(800, 70), (1100, 70), (1500, 110)],
    "clue": [(700, 90), (950, 90), (700, 90)],
    "tunnel": [(420, 100), (300, 120), (180, 180)],
    "hideout": [(350, 100), (450, 100), (350, 100)],
    "pass": [(260, 120)],
    "finish": [(700, 90), (880, 90), (1050, 120), (1400, 220)],
}
SOUNDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
_audio_alias_counter = 0
_audio_lock = threading.Lock()
_music_alias = "game_background_music"


def start_background_music():
    """Inicia a música de fundo em repetição contínua."""
    path = os.path.join(SOUNDS_DIR, "background.mp3")
    if not os.path.isfile(path):
        return

    def play():
        try:
            import ctypes
            mci = ctypes.windll.winmm.mciSendStringW
            escaped_path = path.replace('"', '""')
            mci(f"close {_music_alias}", None, 0, None)
            mci(f'open "{escaped_path}" alias {_music_alias}', None, 0, None)
            mci(f"setaudio {_music_alias} volume to 450", None, 0, None)
            mci(f"play {_music_alias} repeat", None, 0, None)
        except Exception:
            pass

    threading.Thread(target=play, daemon=True).start()


def stop_background_music():
    """Para a música de fundo ao encerrar o jogo."""
    try:
        import ctypes
        ctypes.windll.winmm.mciSendStringW(
            f"close {_music_alias}", None, 0, None
        )
    except Exception:
        pass


def quit_game():
    """Encerra a música e fecha o loop principal do GLUT."""
    stop_background_music()
    try:
        glutLeaveMainLoop()
    except Exception:
        sys.exit(0)


def play_audio(filename, volume=700):
    """Toca um arquivo de áudio pelo Windows Media."""
    global _audio_alias_counter
    path = os.path.join(SOUNDS_DIR, filename)
    if not os.path.isfile(path):
        return

    def play():
        global _audio_alias_counter
        try:
            import ctypes
            with _audio_lock:
                _audio_alias_counter += 1
                alias = f"game_audio_{_audio_alias_counter}"
            mci = ctypes.windll.winmm.mciSendStringW
            escaped_path = path.replace('"', '""')
            mci(f'close {alias}', None, 0, None)
            mci(f'open "{escaped_path}" alias {alias}', None, 0, None)
            mci(f"setaudio {alias} volume to {volume}", None, 0, None)
            mci(f'play {alias}', None, 0, None)
        except Exception:
            pass

    threading.Thread(target=play, daemon=True).start()


def play_sound(kind):
    """Efeito sonoro simples (apenas Windows, via winsound). Em outros sistemas é ignorado."""
    effect = SOUND_EFFECTS.get(kind)
    if effect is None:
        return

    def play():
        try:
            import winsound
            for freq, duration in effect:
                winsound.Beep(freq, duration)
        except Exception:
            pass

    threading.Thread(target=play, daemon=True).start()


class App:
    def __init__(self):
        """Inicializa o objeto e seus valores principais."""
        self.screen = "menu"
        self.w, self.h = WINDOW_W, WINDOW_H
        self.num_players = 2
        self.names = ["", "", "", ""]
        self.difficulty = "medio"
        self.focus = 0
        self.game = None
        self.best = []
        self.renderer = Renderer()
        self.camera = OrbitCamera()
        self.cursor = 0
        self.hover_cell = None
        self.hover_action = None
        self.messages = deque(maxlen=4)
        self.toast = None          # [mensagem, cor, tempo restante]
        self.fx_queue = []         # [tempo até o efeito, evento] (espera a animação do avatar)
        self.drag = None           # [x, y, arrastou?]
        self.saved = False
        self.last = time.perf_counter()

    # ----- Telas e botões -----

    def go(self, screen):
        """Troca a tela atual e limpa a seleção visual anterior."""
        self.screen = screen
        self.hover_cell = None
        self.hover_action = None
        if screen == "menu":
            self.new_preview()

    def new_preview(self):
        """Mina de fundo para o menu: é a mesma cena 3D, sem jogadas."""
        self.renderer.bind(Game(2, difficulty="medio"))

    def buttons(self):
        """Retorna os botões disponíveis na tela atual."""
        w, h = self.w, self.h
        if self.screen == "menu":
            return ui.layout_menu(w, h)
        if self.screen == "setup":
            return ui.layout_setup(w, h, self.num_players, self.names, self.focus)
        if self.screen == "instructions":
            return ui.layout_back(w, h)
        if self.screen == "playing":
            return ui.layout_playing(w, h)
        if self.screen == "paused":
            return ui.layout_paused(w, h)
        if self.screen == "finished":
            return ui.layout_finished(w, h)
        return []

    def hit(self, x, y):
        """Verifica se o ponteiro está sobre algum botão."""
        for b in self.buttons():
            if b.x <= x <= b.x + b.w and b.y <= y <= b.y + b.h:
                return b.action
        return None

    def handle_action(self, action):
        """Executa a ação escolhida em menus, pausa ou tela final."""
        if action is None:
            return
        play_audio("button-click.mp3", volume=220)
        if self.screen == "menu":
            if action == "play":
                self.go("setup")
            elif action == "instr":
                self.go("instructions")
            elif action == "quit":
                quit_game()
        elif self.screen == "setup":
            if action.startswith("players:"):
                self.num_players = int(action.split(":")[1])
                self.focus = min(self.focus, self.num_players - 1)
            elif action == "diff":
                self.difficulty = DIFF_ORDER[(DIFF_ORDER.index(self.difficulty) + 1) % len(DIFF_ORDER)]
            elif action.startswith("name:"):
                self.focus = int(action.split(":")[1])
            elif action == "start":
                self.new_game()
            elif action == "back":
                self.go("menu")
        elif self.screen == "instructions":
            if action == "back":
                self.go("menu")
        elif self.screen == "playing":
            if action == "pause":
                self.game.pause()
                self.go("paused")
        elif self.screen == "paused":
            if action == "continue":
                self.game.resume()
                self.go("playing")
            elif action == "restart":
                self.restart_game()
            elif action == "menu":
                self.go("menu")
            elif action == "quit":
                quit_game()
        elif self.screen == "finished":
            if action == "new":
                self.new_game()
            elif action == "menu":
                self.go("menu")
            elif action == "quit":
                quit_game()

    # ----- Partida -----

    def new_game(self):
        """Cria uma partida com os jogadores e opções configurados."""
        names = self.names[:self.num_players]
        self.game = Game(self.num_players, names=names, difficulty=self.difficulty)
        self._start_game()

    def restart_game(self):
        """Reinicia a partida mantendo nome, quantidade e dificuldade."""
        self.game.restart()
        self._start_game()

    def _start_game(self):
        """Conecta a mina à tela e prepara o estado inicial da jogada."""
        self.renderer.bind(self.game)
        self.messages.clear()
        self.toast = None
        self.fx_queue = []
        self.saved = False
        self.cursor = 0
        self.hover_cell = None
        self.camera.reset()
        self.screen = "playing"

    def legal(self):
        """Retorna os movimentos permitidos no estado atual."""
        if self.screen != "playing" or self.game is None:
            return []
        return self.game.legal_moves()

    def cursor_cell(self):
        """Obtém o quadro selecionado pelo teclado."""
        moves = self.legal()
        if not moves:
            return None
        self.cursor %= len(moves)
        return moves[self.cursor]

    def try_move(self, cell):
        """Valida e executa o movimento, iniciando sua animação."""
        if self.screen != "playing" or self.renderer.is_busy():
            return
        if cell not in self.game.legal_moves():
            return
        mover = self.game.current_player
        start = mover.position
        events = self.game.move_to(cell)
        self.renderer.start_move(mover.index, start, cell)
        for ev in events:
            self._on_event(ev)
        self.cursor = 0
        self.hover_cell = None
        if self.game.finished:
            self._finish()

    def _on_event(self, ev):
        """Mostra mensagens e agenda os efeitos visuais do evento."""
        if ev.kind == "finish":
            return
        color = EVENT_COLORS.get(ev.kind, ui.TEXT)
        self.messages.append((ev.message, color))
        if ev.kind in ("diamond", "clue", "tunnel", "hideout"):
            self.toast = [ev.message, color, 2.2]
        if ev.position is not None:
            self.fx_queue.append([MOVE_TIME, ev])  # o efeito aparece quando o avatar chega

    def _spawn_fx(self, ev):
        """Cria partículas conforme o tipo de item encontrado."""
        point = self.renderer.world_point(ev.position)
        if ev.kind == "diamond":
            self.renderer.burst(point, EVENT_COLORS["diamond"], 60, speed=2.6)
        elif ev.kind == "clue":
            self.renderer.burst(point, EVENT_COLORS["clue"], 40)
        elif ev.kind == "tunnel":
            self.renderer.burst(point, EVENT_COLORS["tunnel"], 35, speed=1.5)
        elif ev.kind == "hideout":
            self.renderer.burst(point, EVENT_COLORS["hideout"], 45, speed=1.8)

    def _finish(self):
        """Exibe o resultado final e salva uma vez os recordes."""
        self.screen = "finished"
        self.hover_cell = None
        if not self.saved:
            entries = [(p.name, p.score, self.game.num_players, self.game.difficulty)
                       for p in self.game.players]
            self.best = records.add_records(entries)
            self.saved = True
        play_sound("finish")

    # ----- Entrada: teclado -----

    def on_key(self, key, x, y):
        """Interpreta comandos do teclado em cada tela do jogo."""
        k = key.decode("utf-8", "ignore") if isinstance(key, bytes) else key
        code = ord(k) if k else 0
        low = k.lower()

        if self.screen == "menu":
            if low == "j":
                self.go("setup")
            elif low == "i":
                self.go("instructions")
            elif low == "q" or code == 27:
                quit_game()

        elif self.screen == "setup":
            if code == 27:
                self.go("menu")
            elif code == 9:  # Tab
                self.focus = (self.focus + 1) % self.num_players
            elif code in (10, 13):
                self.new_game()
            elif code == 8:  # Backspace
                self.names[self.focus] = self.names[self.focus][:-1]
            elif code >= 32 and code != 127 and len(self.names[self.focus]) < 14:
                self.names[self.focus] += k

        elif self.screen == "instructions":
            if code in (13, 27) or low == "v":
                self.go("menu")

        elif self.screen == "playing":
            if code == 27 or low == "p":
                self.game.pause()
                self.go("paused")
            elif code in (13, 32):
                cell = self.cursor_cell()
                if cell is not None:
                    self.try_move(cell)
            elif low == "a":
                self.camera.rotate(-6.0, 0.0)
            elif low == "d":
                self.camera.rotate(6.0, 0.0)
            elif low == "w":
                self.camera.rotate(0.0, -3.0)
            elif low == "s":
                self.camera.rotate(0.0, 3.0)
            elif k in ("+", "="):
                self.camera.zoom(-1.0)
            elif k in ("-", "_"):
                self.camera.zoom(1.0)
            elif low == "v":
                self.camera.reset()

        elif self.screen == "paused":
            if code == 27 or low == "c":
                self.game.resume()
                self.go("playing")
            elif low == "r":
                self.restart_game()
            elif low == "m":
                self.go("menu")
            elif low == "q":
                quit_game()

        elif self.screen == "finished":
            if low == "n":
                self.new_game()
            elif low == "m":
                self.go("menu")
            elif low == "q":
                quit_game()

    def on_special(self, key, x, y):
        """Troca o quadro selecionado pelas teclas direcionais."""
        if self.screen != "playing":
            return
        moves = self.legal()
        if not moves:
            return
        if key in (GLUT_KEY_LEFT, GLUT_KEY_UP):
            self.cursor = (self.cursor - 1) % len(moves)
        elif key in (GLUT_KEY_RIGHT, GLUT_KEY_DOWN):
            self.cursor = (self.cursor + 1) % len(moves)

    # ----- Entrada: mouse -----

    def on_mouse(self, button, state, x, y):
        """Processa clique, arrasto e roda do mouse."""
        if button in (3, 4):  # roda do mouse (freeglut)
            if state == GLUT_DOWN:
                self.camera.zoom(-1.0 if button == 3 else 1.0)
            return
        if button != GLUT_LEFT_BUTTON:
            return
        if state == GLUT_DOWN:
            self.drag = [x, y, False]
            return
        moved = bool(self.drag and self.drag[2])
        self.drag = None
        if not moved:
            self.click(x, y)

    def on_motion(self, x, y):
        """Gira a câmera enquanto o jogador arrasta a cena."""
        if self.drag is None:
            return
        dx, dy = x - self.drag[0], y - self.drag[1]
        if abs(dx) + abs(dy) > 3:
            self.drag[2] = True
        if self.drag[2]:
            self.camera.rotate(-dx * 0.4, dy * 0.25)
            self.drag[0], self.drag[1] = x, y

    def on_passive(self, x, y):
        """Atualiza o botão ou quadro abaixo do ponteiro."""
        self.hover_action = self.hit(x, y)
        if self.screen == "playing" and not self.renderer.is_busy():
            cell = self.renderer.pick(x, self.h - y)
            self.hover_cell = cell if cell in self.legal() else None
        else:
            self.hover_cell = None

    def click(self, x, y):
        """Resolve um clique em botão ou em um quadro da mina."""
        action = self.hit(x, y)
        if action is not None:
            self.handle_action(action)
            return
        if self.screen == "playing" and not self.renderer.is_busy():
            cell = self.renderer.pick(x, self.h - y)
            if cell is not None and cell in self.legal():
                self.try_move(cell)

    def on_reshape(self, w, h):
        """Atualiza as dimensões da janela após seu redimensionamento."""
        self.w, self.h = max(w, 1), max(h, 1)

    # ----- Desenho -----

    def display(self):
        """Desenha a cena 3D e a interface da tela atual."""
        glViewport(0, 0, self.w, self.h)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45.0, self.w / float(self.h), 0.1, 300.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        self.camera.apply()

        self.renderer.draw(legal=self.legal(), cursor=self.cursor_cell(), hover=self.hover_cell)

        ui.begin_2d(self.w, self.h)
        w, h, hover = self.w, self.h, self.hover_action
        buttons = self.buttons()
        if self.screen == "menu":
            ui.draw_menu(w, h, buttons, hover)
        elif self.screen == "setup":
            ui.draw_setup(w, h, buttons, hover, self.num_players, self.difficulty, self.focus)
        elif self.screen == "instructions":
            ui.draw_instructions(w, h, buttons, hover)
        elif self.screen == "playing":
            ui.draw_hud(self.game, w, h, list(self.messages), self.toast, hover, buttons)
        elif self.screen == "paused":
            ui.draw_hud(self.game, w, h, list(self.messages), None, None, [])
            ui.draw_pause(w, h, buttons, hover)
        elif self.screen == "finished":
            ui.draw_final(w, h, self.game, self.best, buttons, hover)
        ui.end_2d()

        glutSwapBuffers()

    def tick(self, _value):
        """Atualiza animações e agendas o próximo desenho da cena."""
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now

        self.renderer.update(dt)
        if self.screen in ("menu", "setup", "instructions"):
            self.camera.rotate(dt * 6.0, 0.0)  # a mina gira no fundo dos menus

        for item in list(self.fx_queue):
            item[0] -= dt
            if item[0] <= 0:
                self.fx_queue.remove(item)
                self._spawn_fx(item[1])

        if self.toast:
            self.toast[2] -= dt
            if self.toast[2] <= 0:
                self.toast = None

        glutPostRedisplay()
        glutTimerFunc(16, self.tick, 0)


def main():
    """Inicializa o GLUT, a cena, os eventos e a música de fundo."""
    atexit.register(stop_background_music)
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutCreateWindow(b"Procurando o Tesouro")

    app = App()
    app.renderer.init_gl()
    app.new_preview()
    start_background_music()

    glutDisplayFunc(app.display)
    glutReshapeFunc(app.on_reshape)
    glutKeyboardFunc(app.on_key)
    glutSpecialFunc(app.on_special)
    glutMouseFunc(app.on_mouse)
    glutMotionFunc(app.on_motion)
    glutPassiveMotionFunc(app.on_passive)
    glutTimerFunc(16, app.tick, 0)
    glutMainLoop()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # erro inesperado: mostra a causa sem fechar silenciosamente
        print(f"Erro ao executar o jogo: {exc}", file=sys.stderr)
        raise
