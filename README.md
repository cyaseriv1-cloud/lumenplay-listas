# LumenPlay · Listas actualizables

Listas M3U para **LumenPlay**, la app familiar de IPTV (Perú). Este repositorio
permite actualizar las señales **sin recompilar el APK**: la app descarga las
listas una vez al día y conserva tus canales; solo renueva los enlaces.

## Cómo usarlo en la app

1. Abre **Ajustes** en LumenPlay.
2. En **“URL(s) de mi lista actualizable”** pega esta URL:

   ```
   https://raw.githubusercontent.com/cyaseriv1-cloud/lumenplay-listas/main/listas/lumenplay.m3u
   ```

3. Pulsa **Guardar URL** y luego **Actualizar ahora**.

Esa lista ya trae **Perú + deportes + cine** en un solo archivo. También puedes
pegar **varias URLs, una por línea**: la app las prueba en orden (tu lista
remota manda; después tu lista propia; por último IPTV-ORG). Si una señal cae,
el reproductor pasa sola a la siguiente y **nunca borra canales**.

### Estabilidad y YouTube

- `monitorear-senales.yml` prueba todas las señales **una vez al día** y guarda
  el histórico en `estado/senales.json`. El ranking legible está en
  [`estado/ranking.md`](estado/ranking.md).
- La regeneración semanal reordena cada canal con las señales que mejor
  histórico tienen. Las caídas quedan al final, como último recurso; no se
  borra ninguna.
- `fuentes/youtube-oficial.m3u` añade los directos oficiales de TV Perú,
  TV Perú Noticias, Willax, RPP TV, Exitosa, América TV, Latina Noticias y
  Panamericana Noticias como respaldo. LumenPlay los
  reproduce **dentro de la app** con el reproductor embebido de YouTube y
  mantiene el botón **«Abrir en YouTube oficial»** para cuando YouTube no
  permita el iframe.

### Espejo alternativo (jsDelivr)

Si `raw.githubusercontent.com` no carga en tu red, usa esta:

```
https://cdn.jsdelivr.net/gh/cyaseriv1-cloud/lumenplay-listas@main/listas/lumenplay.m3u
```

### URLs individuales (opcional)

Si quieres activar solo una parte, pega la que necesites:

```
https://raw.githubusercontent.com/cyaseriv1-cloud/lumenplay-listas/main/listas/peru.m3u
https://raw.githubusercontent.com/cyaseriv1-cloud/lumenplay-listas/main/listas/deportes.m3u
https://raw.githubusercontent.com/cyaseriv1-cloud/lumenplay-listas/main/listas/cine.m3u
```

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `listas/lumenplay.m3u` | **La recomendada.** Une Perú + deportes + cine + respaldos de YouTube: 80 canales y 102 señales. Es la que conviene pegar en Ajustes. |
| `listas/peru.m3u` | **TV abierta peruana.** 50 canales y 68 señales, con los metadatos de LumenPlay (`tvg-id`, logo, categoría) y las señales frescas de IPTV-SV. |
| `listas/deportes.m3u` | **Deportes legal y gratis.** 9 canales oficiales en español: FIFA+, beIN SPORTS XTRA, Red Bull TV, DeporTV y Pluto TV. |
| `listas/cine.m3u` | **Cine legal y gratis.** 17 canales oficiales en español: Pluto TV Cine (LatAm y España) y SensaCine TV. |
| `listas/iptvsv-completa.m3u` | Copia de referencia de IPTV-SV (~1.886 canales de Latinoamérica y España). No la usa la app por defecto. |
| `fuentes/peru-base.m3u` | Metadatos base (lista incluida en LumenPlay) que usa el generador de Perú. |
| `fuentes/youtube-oficial.m3u` | Directos oficiales de YouTube que se añaden como respaldo de las señales IPTV. |
| `estado/ranking.md` | Ranking de estabilidad de las señales, generado por el monitor diario. |
| `scripts/generar_peru.py` | Regenera `listas/peru.m3u` a partir de las dos fuentes. |
| `scripts/generar_extras.py` | Regenera `listas/deportes.m3u` y `listas/cine.m3u` desde IPTV-ORG. |
| `scripts/monitor_senales.py` | Prueba las señales y actualiza el histórico de estabilidad. |
| `scripts/ordenar_por_estabilidad.py` | Pone primero las señales con mejor histórico y al final las caídas. |
| `scripts/combinar.py` | Une las tres listas en `listas/lumenplay.m3u`. |
| `scripts/anadir_youtube.py` | Añade los directos de YouTube a la lista única. |

### Deportes (9 canales)

| Canal | Qué ofrece |
|---|---|
| FIFA+ (Latinoamérica) | Partidos, resúmenes y archivo oficial de FIFA. |
| beIN SPORTS XTRA (Español) | Fútbol y deportes de beIN en versión gratuita. |
| Red Bull TV | Deportes extremos, motores y eventos Red Bull. |
| DeporTV | Deporte público argentino, con fútbol y eventos. |
| Pluto TV Deportes | Deportes variados en español. |
| Pluto TV Peleas | Boxeo, artes marciales y combates. |
| Pluto TV Competencias | Programas de competencia y deportes. |
| Pluto TV Velocidad | Automovilismo y motores. |
| Pluto TV E-Sports | Videojuegos y competiciones. |

### Cine (17 canales)

Pluto TV Cine Estelar, Acción, Clásico, Comedia, Drama, Crimen, Suspenso,
Romance, Familia, Inspirador, Nuestro Cine, A La Mexicana, Sci-Fi, Cine de
Autor, Western, Catástrofes y **SensaCine TV**.

> El grupo se llama **“Cartelera”** a propósito. LumenPlay manda a la pestaña
> *Películas* cualquier grupo que contenga la palabra “cine”; con “Cartelera”
> estos canales se quedan como **TV en vivo**, que es lo correcto.

## Por qué no están ESPN, Fox Sports, TNT Sports o DSports

Porque son canales **premium de pago** y emitirlos gratis sería piratería.
Este repositorio solo reúne señales que las propias emisoras publican de forma
abierta: FIFA+, beIN SPORTS XTRA, Red Bull TV, DeporTV, Pluto TV y SensaCine.
No hay DRM, ni bypass de geobloqueo, ni listas de pago.

La app tampoco incluye canales de origen desconocido: se descartaron enlaces
de IPTV-ORG que no pertenecen a un proveedor oficial identificable.

## Actualizar las listas

### Automático (recomendado)

El flujo `.github/workflows/actualizar-listas.yml` se ejecuta todos los lunes a
las 06:00 UTC (01:00 en Perú): descarga la última lista de IPTV-SV, regenera
Perú, deportes, cine y la lista única, y sube los cambios si hay alguno.

También se puede lanzar a mano desde **Actions → Actualizar listas → Run
workflow**. La app no se recompila: descarga `listas/lumenplay.m3u` en su
refresco diario. Para verlo al instante, pulsa **Actualizar ahora** en Ajustes.

Los pasos manuales quedan como respaldo:

### Perú

1. Descarga el `IPTVSV.m3u` actualizado desde
   <https://raw.githubusercontent.com/JMigue85/IPTV-SV/main/IPTVSV.m3u>.
2. Reemplaza `listas/iptvsv-completa.m3u` manteniendo la cabecera de crédito.
3. Ejecuta:

   ```bash
   python scripts/generar_peru.py
   ```

### Deportes y cine

```bash
python scripts/generar_extras.py
```

El script descarga las listas públicas de IPTV-ORG, elige solo los `tvg-id`
oficiales de la selección curada y vuelve a escribir los dos archivos.

### Lista única

Después de actualizar cualquiera de las tres listas, vuelve a unirlas:

```bash
python scripts/combinar.py
```

Sube los cambios. La app los tomará en el siguiente refresco diario (o al
pulsar **Actualizar ahora**).

## Origen, licencia y créditos

- **TV peruana:** datos y recopilación original de
  [IPTV-SV](https://github.com/JMigue85/IPTV-SV), de **JMigue85**, publicado
  bajo **GNU General Public License v3.0**. Este repositorio es una **versión
  modificada**: se filtró a Perú y se unificaron los metadatos para LumenPlay.
- **Deportes y cine:** enlaces de [iptv-org/iptv](https://github.com/iptv-org/iptv),
  publicado bajo **The Unlicense** (dominio público). Solo se seleccionaron
  canales oficiales y gratuitos.
- El repositorio completo se distribuye bajo **GPL-3.0** por la parte derivada
  de IPTV-SV; el texto está en [`LICENSE`](LICENSE).

## Aviso

Este repositorio **no aloja, retransmite ni distribuye** contenido audiovisual:
solo contiene enlaces (URLs) a transmisiones que sus emisoras publican en
internet. Cada emisora decide si su señal está abierta o restringida a su país.
Los autores no se responsabilizan del uso de los enlaces ni de su vigencia.

Si eres titular de una señal y quieres que se retire, abre un *issue*.
