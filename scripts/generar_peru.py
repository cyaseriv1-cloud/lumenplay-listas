# -*- coding: utf-8 -*-
"""
Genera listas/peru.m3u para LumenPlay.

Toma los metadatos (tvg-id, logo, nombre, grupo) de la lista base de la app y
las señales frescas de la lista de Perú de IPTV-SV. El resultado se puede
consumir directamente como lista remota de LumenPlay: la app reconoce cada
canal por tvg-id y prueba primero estas señales.

Uso:
    python scripts/generar_peru.py

Entradas:
    fuentes/peru-base.m3u          (metadatos de la app)
    listas/iptvsv-completa.m3u     (instantánea de IPTV-SV, GPL-3.0)

Salida:
    listas/peru.m3u
"""

from __future__ import annotations

import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_FILE = ROOT / "fuentes" / "peru-base.m3u"
IPTV_FILE = ROOT / "listas" / "iptvsv-completa.m3u"
OUT_FILE = ROOT / "listas" / "peru.m3u"

MAX_SOURCES = 12

# Nombres de IPTV-SV que no coinciden literalmente con la lista base.
# Clave: nombre normalizado de IPTV-SV. Valor: tvg-id de la lista base.
ALIASES = {
    "panamericanatelevision": "PanamericanaTV.pe",
    "cosmos": "TVCosmos.pe",
    "crtv": "CRTelevision.pe",
    "impactotvdigital": "ImpactoTelevision.pe",
    "visionsurtv": "VisionSur.pe",
    # Onda Digital 2 y 3 son señales secundarias de la misma emisora.
    "ondadigital": "ONDADIGITAL.pe",
    "ondadigital2": "ONDADIGITAL.pe",
    "ondadigital3": "ONDADIGITAL.pe",
}

QUALITY = re.compile(
    r"\b(fhd|uhd|hd|sd|4k|1080p|720p|576p|480p|404p|360p|240p)\b",
    re.IGNORECASE,
)


def normalize(name: str) -> str:
    """Nombre comparable: sin acentos, calidades, etiquetas ni signos."""
    s = re.sub(r"\[[^\]]*\]", " ", name)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = s.replace("+", " plus ")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower()
    s = QUALITY.sub(" ", s)
    s = re.sub(r"[^a-z0-9]", "", s)
    return s


def clean_display(name: str) -> str:
    """Nombre presentable para canales nuevos (sin [Opc.2] ni [No 24/7])."""
    s = re.sub(r"\s*\[[^\]]*\]", "", name)
    s = re.sub(r"\((?:Nacional|Lima / Nacional)\)", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip(" -")
    return s


def parse(path: Path):
    """Devuelve [(extinf, [(directivas, url), ...]), ...] respetando bloques."""
    entries = []
    extinf = None
    directives: list[str] = []
    sources: list[tuple[tuple[str, ...], str]] = []

    def flush():
        nonlocal extinf, directives, sources
        if extinf is not None and sources:
            # Una entrada por bloque #EXTINF, aunque traiga varias URLs.
            entries.append((extinf, list(sources)))
        extinf = None
        directives = []
        sources = []

    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        upper = line.upper()
        if upper.startswith("#EXTM3U"):
            flush()
            continue
        if upper.startswith("#EXTINF"):
            flush()
            extinf = line
            continue
        if line.startswith("#"):
            if extinf is not None:
                directives.append(line)
            continue
        if extinf is not None:
            sources.append((tuple(directives), line))
            directives = []
    flush()
    return entries


def extinf_name(extinf: str) -> str:
    return extinf.rsplit(",", 1)[-1].strip()


def extinf_group(extinf: str) -> str:
    m = re.search(r'group-title\s*=\s*"([^"]*)"', extinf, re.IGNORECASE)
    return m.group(1) if m else ""


def set_group(extinf: str, group: str) -> str:
    if re.search(r'group-title\s*=\s*"[^"]*"', extinf, re.IGNORECASE):
        return re.sub(
            r'group-title\s*=\s*"[^"]*"',
            f'group-title="{group}"',
            extinf,
            count=1,
            flags=re.IGNORECASE,
        )
    return extinf.replace("#EXTINF:", f'#EXTINF: tvg-group="{group}" ', 1)


def set_name(extinf: str, name: str) -> str:
    return extinf.rsplit(",", 1)[0] + "," + name


def main() -> int:
    if not BASE_FILE.exists():
        print(f"Falta {BASE_FILE}", file=sys.stderr)
        return 1
    if not IPTV_FILE.exists():
        print(f"Falta {IPTV_FILE}", file=sys.stderr)
        return 1

    base_entries = parse(BASE_FILE)
    iptv_entries = parse(IPTV_FILE)

    # Metadatos base por tvg-id (primer EXTINF de cada canal).
    base_meta: dict[str, str] = {}
    base_names: dict[str, str] = {}
    for extinf, _ in base_entries:
        m = re.search(r'tvg-id\s*=\s*"([^"]*)"', extinf, re.IGNORECASE)
        key = m.group(1).strip() if m else ""
        if not key:
            continue
        key = key.split("@")[0]
        base_meta.setdefault(key, extinf)
        base_names.setdefault(normalize(extinf_name(extinf)), key)

    fresh: dict[str, list[tuple[tuple[str, ...], str]]] = {}
    unmatched: dict[str, dict] = {}
    total_sources = 0

    for extinf, sources in iptv_entries:
        if normalize(extinf_group(extinf)) != "peru":
            continue

        name = extinf_name(extinf)
        key = ALIASES.get(normalize(name)) or base_names.get(normalize(name))

        if key and key in base_meta:
            bucket = fresh.setdefault(key, [])
            for directives, url in sources:
                if all(url != existing for _, existing in bucket):
                    bucket.append((directives, url))
                    total_sources += 1
        else:
            nkey = normalize(name)
            item = unmatched.setdefault(
                nkey,
                {"name": clean_display(name), "logo": "", "sources": []},
            )
            # Primer logo disponible.
            if not item["logo"]:
                m = re.search(r'tvg-logo\s*=\s*"([^"]*)"', extinf, re.IGNORECASE)
                if m:
                    item["logo"] = m.group(1)
            for directives, url in sources:
                if all(url != existing for _, existing in item["sources"]):
                    item["sources"].append((directives, url))

    out: list[str] = [
        "#EXTM3U",
        "# LumenPlay - Lista de Peru (actualizable)",
        "# Senales de TV abierta peruana recopiladas por IPTV-SV",
        "#   https://github.com/JMigue85/IPTV-SV  (GPL-3.0)",
        "# Version filtrada para LumenPlay: solo Peru, metadatos unificados.",
        f"# Generado: {date.today().isoformat()} - no editar a mano; usa scripts/generar_peru.py",
        "",
    ]

    matched_channels = 0
    for key, extinf in base_meta.items():
        sources = fresh.get(key)
        if not sources:
            continue
        matched_channels += 1
        out.append(extinf)
        for directives, url in sources[:MAX_SOURCES]:
            out.extend(directives)
            out.append(url)
            out.append("")

    new_channels = 0
    for item in sorted(unmatched.values(), key=lambda x: x["name"].lower()):
        sources = item["sources"][:MAX_SOURCES]
        if not sources:
            continue
        new_channels += 1
        attrs = [f'tvg-logo="{item["logo"]}"'] if item["logo"] else []
        attrs.append('tvg-country="PE"')
        attrs.append('group-title="Perú"')
        out.append(f'#EXTINF:-1 {" ".join(attrs)},{item["name"]}')
        for directives, url in sources:
            out.extend(directives)
            out.append(url)
            out.append("")

    OUT_FILE.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8", newline="\n")

    print(f"Canales base reconocidos: {matched_channels}")
    print(f"Senales frescas anadidas: {total_sources}")
    print(f"Canales nuevos (sin base): {new_channels}")
    print(f"Escrito: {OUT_FILE} ({OUT_FILE.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
