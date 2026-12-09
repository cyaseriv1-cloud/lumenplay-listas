# -*- coding: utf-8 -*-
"""
Reordena las señales de cada canal según su estabilidad medida.

Las que más veces respondieron quedan primero; las dudosas en medio y las
retiradas (404/410) al final, como último recurso. No elimina ninguna señal.
Las URLs de YouTube se dejan al final para que el reproductor embebido se use
solo cuando las señales IPTV no funcionen.

Uso:
    python scripts/ordenar_por_estabilidad.py [archivo.m3u ...]

Sin argumentos ordena listas/peru.m3u, listas/deportes.m3u y listas/cine.m3u.
Requiere estado/senales.json, generado por scripts/monitor_senales.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_FILE = ROOT / "estado" / "senales.json"
DEFAULT_FILES = [
    ROOT / "listas" / "peru.m3u",
    ROOT / "listas" / "deportes.m3u",
    ROOT / "listas" / "cine.m3u",
]


def is_youtube(url: str) -> bool:
    return "youtube.com/" in url or "youtu.be/" in url


def load_scores() -> dict[str, tuple]:
    if not STATE_FILE.exists():
        return {}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    scores: dict[str, tuple] = {}
    for url, entry in (data.get("urls") or {}).items():
        ok = int(entry.get("ok", 0))
        fallo = int(entry.get("fallo", 0))
        duda = int(entry.get("duda", 0))
        total = ok + fallo + duda
        ratio = (ok / total) if total else 0.0
        grupo = 0 if ok > 0 else (2 if fallo > 0 else 1)
        scores[url] = (grupo, -ratio, fallo, duda, total)
    return scores


def block_url(block: list[str]) -> str | None:
    for line in block:
        if line.strip().startswith("http"):
            return line.strip()
    return None


def block_key(block: list[str], scores: dict[str, tuple]) -> tuple:
    url = block_url(block)
    if url is None:
        return (1, 0.0, 0, 0, 0)
    if is_youtube(url):
        return (3, 0.0, 0, 0, 0)
    known = scores.get(url)
    if known is None:
        return (1, 0.0, 0, 0, 0)
    return known


def clean_block(block: list[str]) -> list[str]:
    while block and not block[0].strip():
        block.pop(0)
    while block and not block[-1].strip():
        block.pop()
    return block


def sort_entry(lines: list[str], scores: dict[str, tuple]) -> tuple[list[str], int]:
    header = lines[0]
    blocks: list[list[str]] = []
    pending: list[str] = []

    for line in lines[1:]:
        if line.strip().startswith("http"):
            pending.append(line)
            blocks.append(clean_block(pending))
            pending = []
        else:
            pending.append(line)

    trailer = pending
    if len(blocks) < 2:
        return lines, 0

    original = [block_url(block) for block in blocks]
    ordered = sorted(blocks, key=lambda block: block_key(block, scores))
    changed = original != [block_url(block) for block in ordered]

    result = [header]
    for index, block in enumerate(ordered):
        if index:
            result.append("")
        result.extend(block)
    result.extend(trailer)
    return result, 1 if changed else 0


def process(path: Path, scores: dict[str, tuple]) -> int:
    if not path.exists():
        print(f"No existe {path}", file=sys.stderr)
        return 0

    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith("#EXTINF")]
    if not starts:
        print(f"Sin canales en {path}", file=sys.stderr)
        return 0

    before_urls = sum(1 for line in lines if line.strip().startswith("http"))

    prefix = lines[: starts[0]]
    entries: list[list[str]] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        entries.append(lines[start:end])

    changed_entries = 0
    ordered_entries: list[list[str]] = []
    for entry in entries:
        ordered, changed = sort_entry(entry, scores)
        ordered_entries.append(ordered)
        changed_entries += changed

    output: list[str] = list(prefix)
    for entry in ordered_entries:
        output.extend(entry)

    after_urls = sum(1 for line in output if line.strip().startswith("http"))
    if before_urls != after_urls:
        print(
            f"ERROR: {path} tenía {before_urls} señales y quedarían {after_urls}; no se escribe.",
            file=sys.stderr,
        )
        return 1

    if changed_entries:
        path.write_text(
            "\n".join(output).rstrip() + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"Ordenado: {path} ({changed_entries} canales con cambios)")
    else:
        print(f"Sin cambios: {path}")
    return 0


def main() -> int:
    scores = load_scores()
    if not scores:
        print(
            "No hay estado/senales.json todavía. Ejecuta scripts/monitor_senales.py primero.",
            file=sys.stderr,
        )
        return 0

    paths = [Path(arg) for arg in sys.argv[1:]] or DEFAULT_FILES
    result = 0
    for path in paths:
        result |= process(path, scores)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
