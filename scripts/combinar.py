# -*- coding: utf-8 -*-
"""
Combina las listas de LumenPlay en un solo archivo.

Uso:
    python scripts/combinar.py

Entradas:
    listas/peru.m3u
    listas/deportes.m3u
    listas/cine.m3u

Salida:
    listas/lumenplay.m3u

La app puede usar esta única URL. Las listas individuales siguen disponibles
para quien quiera activar solo una parte.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "listas" / "lumenplay.m3u"

FILES = [
    ("listas/peru.m3u", "Perú"),
    ("listas/deportes.m3u", "Deportes"),
    ("listas/cine.m3u", "Cartelera"),
]


def body_without_header(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    out: list[str] = []
    started = False
    for line in lines:
        if not started:
            if line.strip().upper().startswith("#EXTM3U"):
                started = True
            continue
        out.append(line.rstrip())
    return out


def main() -> int:
    missing = [name for name, _ in FILES if not (ROOT / name).exists()]
    if missing:
        print("Faltan listas: " + ", ".join(missing), file=sys.stderr)
        print("Ejecuta primero scripts/generar_peru.py y scripts/generar_extras.py", file=sys.stderr)
        return 1

    out = [
        "#EXTM3U",
        "# LumenPlay - lista completa (Perú + deportes + cine)",
        "# Una sola URL para la app. Se regenera con scripts/combinar.py",
        f"# Generado: {date.today().isoformat()}",
    ]

    for name, title in FILES:
        path = ROOT / name
        out.append("")
        out.append(f"# ===== {title} =====")
        out.extend(body_without_header(path))

    OUT.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8", newline="\n")

    text = OUT.read_text(encoding="utf-8")
    channels = sum(1 for line in text.splitlines() if line.startswith("#EXTINF"))
    urls = sum(
        1
        for line in text.splitlines()
        if line.strip() and not line.startswith("#")
    )
    print(f"Escrito: {OUT}")
    print(f"  Canales: {channels}")
    print(f"  Señales: {urls}")
    print(f"  Bytes:   {OUT.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
