"""Registro das melhores pontuações, gravado em highscores.json."""
import json
import os
import sys
from datetime import date

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
MAX_ENTRIES = 10


def load(path=DEFAULT_PATH):
    """Carrega os recordes. Retorna lista vazia se o arquivo não existir ou estiver corrompido."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    valid = [e for e in data if isinstance(e, dict) and isinstance(e.get("score"), int)]
    return sorted(valid, key=lambda e: -e["score"])[:MAX_ENTRIES]


def add_records(new_entries, path=DEFAULT_PATH):
    """Adiciona recordes. new_entries: lista de (nome, pontos, jogadores, dificuldade)."""
    today = date.today().isoformat()
    entries = load(path)
    for name, score, players, difficulty in new_entries:
        entries.append({
            "name": name,
            "score": score,
            "players": players,
            "difficulty": difficulty,
            "date": today,
        })
    entries.sort(key=lambda e: -e["score"])
    entries = entries[:MAX_ENTRIES]
    _write(entries, path)
    return entries


def _write(entries, path):
    """Salva os recordes em arquivo temporário e evita gravação incompleta."""
    tmp_path = path + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)  # troca atômica: evita arquivo pela metade
        return True
    except OSError as exc:
        print(f"Aviso: não foi possível gravar os recordes ({exc}).", file=sys.stderr)
        return False
