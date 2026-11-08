# LumenPlay · Listas actualizables

Listas M3U para **LumenPlay**, la app familiar de IPTV (Perú). Este repositorio
permite actualizar las señales **sin recompilar el APK**: la app descarga la
lista una vez al día y conserva tus canales; solo renueva los enlaces.

## Cómo usarlo en la app

1. Abre **Ajustes** en LumenPlay.
2. En **“URL(s) de mi lista actualizable”** pega:

   ```
   https://raw.githubusercontent.com/cyaseriv1-cloud/lumenplay-listas/main/listas/peru.m3u
   ```

3. Pulsa **Guardar URL** y luego **Actualizar ahora**.

Puedes pegar **varias URLs, una por línea**: la app las prueba en orden (tu
lista remota manda; después tu lista propia; por último IPTV-ORG). Si una señal
cae, el reproductor pasa sola a la siguiente y **nunca borra canales**.

## Contenido

| Archivo | Para qué sirve |
|---|---|
| `listas/peru.m3u` | **La que usa la app.** Canales de TV abierta peruana con los metadatos de LumenPlay (`tvg-id`, logo, categoría) y las señales frescas de IPTV-SV. |
| `listas/iptvsv-completa.m3u` | Copia de referencia de IPTV-SV (~1.886 canales de Latinoamérica y España). No la usa la app por defecto. |
| `fuentes/peru-base.m3u` | Metadatos base (lista incluida en LumenPlay) que usa el generador. |
| `scripts/generar_peru.py` | Regenera `listas/peru.m3u` a partir de las dos fuentes. |

### Por qué no uso la lista completa directamente

IPTV-SV trae ~1.886 canales y casi ninguno tiene `tvg-id`. Si se copiara tal
cual, LumenPlay crearía cientos de canales duplicados y el catálogo pasaría de
~1.000 a ~2.900 elementos. `listas/peru.m3u` resuelve eso: empareja los canales
de Perú con los metadatos que ya tiene la app (37 canales) y añade solo los
que faltan (10). Resultado: **47 canales, 67 señales**, sin duplicados.

## Actualizar la lista

1. Descarga el `IPTVSV.m3u` actualizado desde
   <https://raw.githubusercontent.com/JMigue85/IPTV-SV/main/IPTVSV.m3u>.
2. Reemplaza `listas/iptvsv-completa.m3u` manteniendo la cabecera de crédito.
3. Ejecuta:

   ```bash
   python scripts/generar_peru.py
   ```

4. Sube los cambios. La app los tomará en el siguiente refresco diario (o al
   pulsar **Actualizar ahora**).

## Origen, licencia y créditos

- **Datos y recopilación original:** [IPTV-SV](https://github.com/JMigue85/IPTV-SV),
  de **JMigue85**, publicado bajo **GNU General Public License v3.0**.
- Este repositorio es una **versión modificada** de esa obra: se filtró a
  Perú y se unificaron los metadatos para LumenPlay. Se distribuye bajo la
  **misma licencia GPL-3.0**; el texto completo está en [`LICENSE`](LICENSE).
- La lista de metadatos base (`fuentes/peru-base.m3u`) es la que ya incluye
  la app LumenPlay.

## Aviso

Este repositorio **no aloja, retransmite ni distribuye** contenido audiovisual:
solo contiene enlaces (URLs) a transmisiones que sus emisoras publican en
internet. Cada emisora decide si su señal está abierta o restringida a su país.
Los autores no se responsabilizan del uso de los enlaces ni de su vigencia.

Si eres titular de una señal y quieres que se retire, abre un *issue*.
