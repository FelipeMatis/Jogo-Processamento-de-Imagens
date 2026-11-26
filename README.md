# Procurando o Tesouro

Jogo 3D em Python com PyOpenGL e GLUT. De 2 a 4 jogadores exploram uma mina 6x6 em busca de diamantes de 1 a 10 quilates, evitando armadilhas e seguindo pistas.

## Instalação

```
pip install -r requirements.txt
```

GLUT (freeglut) também precisa estar disponível:

- **Windows:** o PyOpenGL normalmente basta.
- **Linux (Debian/Ubuntu):** `sudo apt install freeglut3-dev`
- **macOS:** já vem com o sistema.

## Execução

```
python main.py
```

Testes da lógica (não precisam de OpenGL):

```
python test_logica.py
```

## Controles

| Ação | Controle |
|---|---|
| Escolher quadro | Mouse (clique em quadro destacado em amarelo) ou setas + Enter |
| Girar a câmera | Arrastar com o botão esquerdo, ou teclas A / D (horizontal) e W / S (vertical) |
| Zoom | Roda do mouse, ou + / - |
| Resetar câmera | V |
| Pausa | P ou ESC |
| Menu de pausa | C continuar, R reiniciar, M menu, Q sair |

## Estrutura

```
main.py        ponto de entrada, eventos GLUT e máquina de telas
game.py        regras, turnos, pontuação, ranking e estados
board.py       matriz 6x6, paredes, vizinhança e ocupação
items.py       diamantes, pistas, armadilhas e seus efeitos
player.py      jogador: cor, posição, pontuação e invisibilidade
renderer.py    cena 3D: luzes, skybox, chão, paredes, itens e animações
models.py      modelos 3D compostos por primitivas
textures.py    texturas procedurais (rocha, piso, madeira, cristal, caverna)
camera.py      câmera orbital (girar, zoom, ângulo)
interface.py   menus, configuração, HUD, pausa e tela final
records.py     registro das melhores pontuações (highscores.json)
test_logica.py testes da lógica pura
```

A lógica (`board`, `items`, `player`, `game`) não importa OpenGL. A renderização apenas lê o estado do `Game`.

## Regras implementadas

- Mina 6x6 (36 quadros). Itens ficam ocultos até um jogador entrar no quadro.
- Jogadas alternadas. 2 jogadores: 18 cada. 3: 12 cada. 4: 9 cada. A partida termina em 36 jogadas.
- Diamantes de 1 a 10 quilates, em cerca de 80% dos quadros (depende da dificuldade).
- Pistas PROSSIGA em 5% dos quadros (+3 quilates).
- Armadilhas em 10% dos quadros, metade túneis e metade esconderijos.
  - Túnel sem saída: -10 quilates, sem ficar abaixo de zero.
  - Esconderijo secreto: o jogador fica invisível até sua próxima vez, e cada oponente perde 5 quilates.
- Quadros visitados recebem a cor do jogador. Dois jogadores nunca ocupam o mesmo quadro.
- Se um jogador não tiver movimento, passa a vez, e a jogada conta.
- Empates no ranking dividem a mesma posição.
- Dificuldades: fácil, médio e difícil (mais ou menos paredes e diamantes).
- Recordes salvos em `highscores.json` ao final de cada partida.

## Observações

- Texturas e modelos são gerados em código. Não há arquivos de imagem externos.
- O som é opcional e funciona apenas no Windows (via `winsound`).
