# -*- coding: utf-8 -*-
"""
Mide la estabilidad de las señales de LumenPlay.

Prueba cada URL de la lista y acumula cuántas veces respondió, cuántas falló
y cuántas quedaron en duda. El resultado se guarda en estado/senales.json y
se publica un ranking legible en estado/ranking.md.

No descarga el vídeo: solo pide los primeros bytes del manifiesto. Las URLs
de YouTube se omiten porque su página responde 200 aunque el directo no esté
emitiendo; para esas se usa el reproductor embebido de la app.

Uso:
    python scripts/monitor_senales.py [lista.m3u]

Códigos:
    2xx/3xx  -> ok       (la señal respondió)
    404/410  -> fallo    (enlace retirado)
    otros    -> duda     (403, timeout, TLS, etc.; puede ser geobloqueo)
"""

from __future__ import annotations

import concurrent.futures
import json
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIST = ROOT / "listas" / "lumenplay.m3u"
STATE_FILE = ROOT / "estado" / "senales.json"
REPORT_FILE = ROOT / "estado" / "ranking.md"
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 "
    "(KHTML, like Gecko) LumenPlay/1.15.2"
)
TIMEOUT = 8
WORKERS = 12
MAX_BYTES = 2048


def is_youtube(url: str) -> bool:
    return "youtube.com/" in url or "youtu.be/" in url


def parse_channels(path: Path) -> list[dict]:
    channels: list[dict] = []
    current: dict | None = None
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line.startswith("#EXTINF"):
            name = line.rsplit(",", 1)[-1].strip() or "Sin nombre"
            current = {"name": name, "urls": []}
            channels.append(current)
        elif line.startswith("http") and current is not None:
            current["urls"].append(line)
    return channels


def probe(url: str) -> int:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Range": f"bytes=0-{MAX_BYTES - 1}",
            "Accept": "*/*",
        },
    )
    # Muchos servidores de IPTV usan certificados vencidos o autofirmados.
    # Para medir disponibilidad no conviene convertir eso en un fallo.
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT, context=context) as response:
            response.read(MAX_BYTES)
            return int(response.status)
    except urllib.error.HTTPError as error:
        return int(error.code)
    except Exception:
        return 0


def classify(status: int) -> str:
    if 200 <= status < 400:
        return "ok"
    if status in (404, 410):
        return "fallo"
    return "duda"


def load_state() -> dict:
    if not STATE_FILE.exists():
        return {"updated": "", "urls": {}}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("urls"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"updated": "", "urls": {}}


def score(entry: dict) -> tuple:
    ok = int(entry.get("ok", 0))
    fallo = int(entry.get("fallo", 0))
    duda = int(entry.get("duda", 0))
    total = ok + fallo + duda
    ratio = (ok / total) if total else 0.0
    # Primero las que han respondido; entre las que nunca respondieron,
    # las dudosas (403/timeout) van antes que las retiradas (404/410).
    grupo = 0 if ok > 0 else (2 if fallo > 0 else 1)
    return (grupo, -ratio, fallo, duda, total)


def write_report(channels: list[dict], state: dict, now: str) -> None:
    rows = []
    for channel in channels:
        for url in channel["urls"]:
            if is_youtube(url):
                continue
            entry = state["urls"].get(url, {})
            ok = int(entry.get("ok", 0))
            fallo = int(entry.get("fallo", 0))
            duda = int(entry.get("duda", 0))
            total = ok + fallo + duda
            uptime = (100.0 * ok / total) if total else 0.0
            rows.append((score(entry), channel["name"], url, ok, fallo, duda, uptime))
    rows.sort(key=lambda row: (row[0], row[1].lower(), row[2]))

    lines = [
        "# Ranking de estabilidad",
        "",
        f"Actualizado: {now}",
        "",
        "Prueba HTTP de los primeros bytes del manifiesto. No descarga vídeo.",
        "Con una sola medición, 100% solo significa «respondió esa vez»; el",
        "ranking gana valor a medida que pasan los días.",
        "",
        "| # | Canal | Señal | OK | Fallos | Dudas | Disponibilidad |",
        "|---:|---|---|---:|---:|---:|---:|",
    ]
    for index, (_, name, url, ok, fallo, duda, uptime) in enumerate(rows, 1):
        safe_name = name.replace("|", "\\|")
        safe_url = url.replace("|", "%7C")
        lines.append(
            f"| {index} | {safe_name} | `{safe_url}` | {ok} | {fallo} | {duda} | {uptime:.1f}% |"
        )
    lines.extend(
        [
            "",
            "## Cómo leerlo",
            "",
            "- **OK**: respondió con 2xx/3xx.",
            "- **Fallos**: 404/410; el enlace ya no existe.",
            "- **Dudas**: 403, timeout o TLS; puede ser geobloqueo o un corte puntual.",
            "- Las URLs de YouTube no se miden aquí: su página responde 200 aunque",
            "  el directo no esté emitiendo. La app las prueba dentro del reproductor.",
            "",
        ]
    )
    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LIST
    if not path.exists():
        print(f"No existe {path}", file=sys.stderr)
        return 1

    channels = parse_channels(path)
    urls = sorted({url for channel in channels for url in channel["urls"] if not is_youtube(url)})
    if not urls:
        print("No hay señales que medir.", file=sys.stderr)
        return 1

    state = load_state()
    entries: dict = state.setdefault("urls", {})
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as executor:
        results = dict(executor.map(lambda url: (url, probe(url)), urls))

    for url, status in results.items():
        entry = entries.setdefault(url, {"ok": 0, "fallo": 0, "duda": 0})
        kind = classify(status)
        entry[kind] = int(entry.get(kind, 0)) + 1
        entry["ultimo"] = status
        entry["revisado"] = now
        if kind == "ok":
            entry["ultimo_ok"] = now

    # Se conserva solo lo que sigue en la lista; así el archivo no crece sin fin.
    state["urls"] = {url: entries[url] for url in urls if url in entries}
    state["updated"] = now

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_report(channels, state, now)

    counts = {"ok": 0, "fallo": 0, "duda": 0}
    for status in results.values():
        counts[classify(status)] += 1
    print(f"Señales medidas: {len(urls)}")
    print(f"  OK: {counts['ok']}  Fallos: {counts['fallo']}  Dudas: {counts['duda']}")
    print(f"Estado: {STATE_FILE}")
    print(f"Ranking: {REPORT_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
