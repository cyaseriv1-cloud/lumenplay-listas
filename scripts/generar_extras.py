# -*- coding: utf-8 -*-
"""
Genera listas/deportes.m3u y listas/cine.m3u para LumenPlay.

Solo incluye canales **oficiales, gratuitos y legales** (FAST) que emiten en
español. No hay canales premium de pago ni enlaces de origen desconocido.

Fuente de los enlaces: iptv-org/iptv (Unlicense).
  https://github.com/iptv-org/iptv

Uso:
    python scripts/generar_extras.py

Salida:
    listas/deportes.m3u   (grupo "Deportes")
    listas/cine.m3u       (grupo "Cartelera")

Nota sobre el grupo de cine: LumenPlay clasifica como "Películas" cualquier
grupo que contenga la palabra "cine". Para que estos canales se vean como TV
en vivo (y no como películas sueltas), se usa el grupo "Cartelera".
"""

from __future__ import annotations

import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "listas"

SOURCES = [
    "https://iptv-org.github.io/iptv/languages/spa.m3u",
    "https://iptv-org.github.io/iptv/categories/sports.m3u",
    "https://iptv-org.github.io/iptv/categories/movies.m3u",
]

# tvg-id exacto -> nombre visible. Todos son canales oficiales/gratuitos.
DEPORTES = {
    "FIFAPlus.uk@HispanicAmerica": "FIFA+ (Latinoamérica)",
    "beINSPORTSXTRAenEspanol.us@SD": "beIN SPORTS XTRA (Español)",
    "RedBullTV.at@ES": "Red Bull TV",
    "DeporTV.ar@SD": "DeporTV",
    "PlutoTVDeportes.us@LatAm": "Pluto TV Deportes",
    "PlutoTVPeleas.us@LatAm": "Pluto TV Peleas",
    "PlutoTVCompetencias.us@LatAm": "Pluto TV Competencias",
    "PlutoTVVelocidad.us@LatAm": "Pluto TV Velocidad",
    "PlutoTVESports.us@LatAm": "Pluto TV E-Sports",
}

CINE = {
    "PlutoTVCineEstelar.us@LatAm": "Pluto TV Cine Estelar",
    "PlutoTVCineAccion.us@LatAm": "Pluto TV Cine Acción",
    "PlutoTVCineClasico.us@LatAm": "Pluto TV Cine Clásico",
    "PlutoTVCineComedia.us@LatAm": "Pluto TV Cine Comedia",
    "PlutoTVCineDrama.us@LatAm": "Pluto TV Cine Drama",
    "PlutoTVCineCrimen.us@LatAm": "Pluto TV Cine Crimen",
    "PlutoTVCineSuspenso.us@LatAm": "Pluto TV Cine Suspenso",
    "PlutoTVCineRomance.us@LatAm": "Pluto TV Cine Romance",
    "PlutoTVCineFamilia.us@LatAm": "Pluto TV Cine Familia",
    "PlutoTVCineInspirador.us@LatAm": "Pluto TV Cine Inspirador",
    "PlutoTVNuestroCine.us@LatAm": "Pluto TV Nuestro Cine",
    "PlutoTVALaMexicana.us@LatAm": "Pluto TV A La Mexicana",
    "PlutoTVSciFi.us@LatAm": "Pluto TV Sci-Fi",
    "SensaCineTVxPluto.de@ES": "SensaCine TV",
    "PlutoTVCinedeautor.de@ES": "Pluto TV Cine de Autor",
    "PlutoTVWestern.de@ES": "Pluto TV Western",
    "PlutoTVCatastrofes.de@ES": "Pluto TV Catástrofes",
}

HEADERS = {
    "deportes": [
        "# LumenPlay - Deportes en espanol (legal y gratis)",
        "# Canales oficiales FAST: FIFA+, beIN SPORTS XTRA, Red Bull TV, DeporTV,",
        "# Pluto TV Deportes/Peleas/Competencias/Velocidad/E-Sports.",
        "# No incluye canales premium de pago (ESPN, Fox Sports, TNT, DSports...).",
        "# Fuente de enlaces: https://github.com/iptv-org/iptv (Unlicense)",
    ],
    "cine": [
        "# LumenPlay - Canales de cine en espanol (legal y gratis)",
        "# Pluto TV (LatAm y Espana) y SensaCine TV: canales FAST oficiales.",
        "# Grupo \"Cartelera\" para que la app los muestre como TV en vivo.",
        "# Fuente de enlaces: https://github.com/iptv-org/iptv (Unlicense)",
    ],
}

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0 Safari/537.36"
}


def download(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=90) as response:
        return response.read().decode("utf-8-sig", errors="replace")


def parse(text: str):
    """Devuelve [(extinf, url), ...] ignorando directivas intermedias."""
    entries = []
    extinf = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.upper().startswith("#EXTM3U"):
            extinf = None
            continue
        if line.upper().startswith("#EXTINF"):
            extinf = line
            continue
        if line.startswith("#"):
            continue
        if extinf is not None:
            entries.append((extinf, line))
            extinf = None
    return entries


def tvg_id(extinf: str) -> str:
    match = re.search(r'tvg-id\s*=\s*"([^"]*)"', extinf, re.IGNORECASE)
    return match.group(1).strip() if match else ""


def display_name(extinf: str) -> str:
    return extinf.rsplit(",", 1)[-1].strip()


def set_attr(extinf: str, key: str, value: str) -> str:
    pattern = rf'{key}\s*=\s*"[^"]*"'
    if re.search(pattern, extinf, re.IGNORECASE):
        return re.sub(pattern, f'{key}="{value}"', extinf, count=1, flags=re.IGNORECASE)
    head, name = extinf.rsplit(",", 1)
    return f'{head} {key}="{value}",{name}'


def rename(extinf: str, name: str) -> str:
    return extinf.rsplit(",", 1)[0] + "," + name


def pick(entries, wanted: dict[str, str], source_name: str):
    """Primera entrada de cada tvg-id, conservando el orden del diccionario."""
    by_id = {}
    for extinf, url in entries:
        key = tvg_id(extinf)
        if key in wanted and key not in by_id:
            by_id[key] = (extinf, url)

    missing = [key for key in wanted if key not in by_id]
    if missing:
        print(f"AVISO: {len(missing)} canales no aparecen en {source_name}:", file=sys.stderr)
        for key in missing:
            print(f"  - {key}", file=sys.stderr)

    result = []
    for key, name in wanted.items():
        if key not in by_id:
            continue
        extinf, url = by_id[key]
        extinf = set_attr(extinf, "group-title", "Deportes" if wanted is DEPORTES else "Cartelera")
        extinf = rename(extinf, name)
        result.append((extinf, url))
    return result


def write(path: Path, title: str, entries: list[tuple[str, str]]) -> None:
    lines = ["#EXTM3U"]
    lines.extend(HEADERS[title])
    lines.append(
        f"# Generado: {date.today().isoformat()} - "
        f"{len(entries)} canales - no editar a mano; usa scripts/generar_extras.py"
    )
    lines.append("")
    for extinf, url in entries:
        lines.append(extinf)
        lines.append(url)
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(f"Escrito: {path} ({len(entries)} canales, {path.stat().st_size} bytes)")


def main() -> int:
    merged: list[tuple[str, str]] = []
    for url in SOURCES:
        print(f"Descargando {url}")
        try:
            merged.extend(parse(download(url)))
        except Exception as exc:  # noqa: BLE001 - queremos seguir con las demas
            print(f"ERROR al descargar {url}: {exc}", file=sys.stderr)

    if not merged:
        print("No se pudo descargar ninguna fuente.", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    deportes = pick(merged, DEPORTES, "las fuentes de IPTV-ORG")
    cine = pick(merged, CINE, "las fuentes de IPTV-ORG")

    # Una URL solo puede pertenecer a una lista.
    cine_urls = {url for _, url in cine}
    deportes = [(e, u) for e, u in deportes if u not in cine_urls]

    if not deportes or not cine:
        print("Seleccion vacia: revisa los tvg-id o la conexion.", file=sys.stderr)
        return 1

    write(OUT_DIR / "deportes.m3u", "deportes", deportes)
    write(OUT_DIR / "cine.m3u", "cine", cine)

    print("\nResumen:")
    print(f"  Deportes: {len(deportes)} canales")
    print(f"  Cine:     {len(cine)} canales")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
