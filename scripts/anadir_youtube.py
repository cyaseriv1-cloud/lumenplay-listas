# -*- coding: utf-8 -*-
"""
Añade los canales oficiales de YouTube como respaldo de la lista única.

Si el tvg-id ya existe, el enlace de YouTube se agrega como una señal más del
mismo canal (después de las IPTV). Si no existe, se añade como canal nuevo.
La app reconoce el enlace, usa el reproductor embebido de YouTube y conserva
el botón "Abrir en YouTube oficial".

Uso:
    python scripts/anadir_youtube.py [lista.m3u] [youtube.m3u]

Por defecto:
    listas/lumenplay.m3u + fuentes/youtube-oficial.m3u
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIST = ROOT / "listas" / "lumenplay.m3u"
DEFAULT_YOUTUBE = ROOT / "fuentes" / "youtube-oficial.m3u"
TVG_ID = re.compile(r'tvg-id\s*=\s*"([^"]+)"', re.IGNORECASE)


def parse_entries(lines: list[str]) -> list[dict]:
    starts = [index for index, line in enumerate(lines) if line.startswith("#EXTINF")]
    entries = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        header = lines[start]
        match = TVG_ID.search(header)
        urls = [
            line.strip()
            for line in lines[start + 1 : end]
            if line.strip().startswith("http")
        ]
        entries.append(
            {
                "start": start,
                "end": end,
                "header": header,
                "tvg_id": match.group(1) if match else None,
                "urls": urls,
            }
        )
    return entries


def main() -> int:
    list_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LIST
    youtube_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_YOUTUBE
    if not list_path.exists():
        print(f"No existe {list_path}", file=sys.stderr)
        return 1
    if not youtube_path.exists():
        print(f"No existe {youtube_path}", file=sys.stderr)
        return 1

    lines = list_path.read_text(encoding="utf-8-sig").splitlines()
    overlay_lines = youtube_path.read_text(encoding="utf-8-sig").splitlines()
    entries = parse_entries(lines)
    overlay = parse_entries(overlay_lines)

    existing_urls = {line.strip() for line in lines if line.strip().startswith("http")}
    by_tvg: dict[str, dict] = {}
    for entry in entries:
        if entry["tvg_id"] and entry["tvg_id"] not in by_tvg:
            by_tvg[entry["tvg_id"]] = entry

    additions: dict[int, list[str]] = {}
    new_entries: list[dict] = []
    added = 0

    for entry in overlay:
        urls = [url for url in entry["urls"] if url not in existing_urls]
        if not urls:
            continue
        target = by_tvg.get(entry["tvg_id"] or "")
        if target is not None:
            additions.setdefault(target["start"], []).extend(urls)
        else:
            new_entries.append({"header": entry["header"], "urls": urls})
        existing_urls.update(urls)
        added += len(urls)

    if not added:
        print("Sin cambios: YouTube ya estaba añadido.")
        return 0

    output: list[str] = []
    cursor = 0
    for entry in entries:
        output.extend(lines[cursor : entry["start"]])
        block = lines[entry["start"] : entry["end"]]
        insert_at = 1
        for index, line in enumerate(block):
            if line.strip().startswith("http"):
                insert_at = index + 1
        extra = additions.get(entry["start"], [])
        block[insert_at:insert_at] = extra
        output.extend(block)
        cursor = entry["end"]
    output.extend(lines[cursor:])

    if new_entries:
        output.append("")
        output.append("# ===== YouTube oficial (respaldo) =====")
        for entry in new_entries:
            output.append(entry["header"])
            output.extend(entry["urls"])
            output.append("")

    list_path.write_text(
        "\n".join(output).rstrip() + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Añadidas {added} señales de YouTube a {list_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
