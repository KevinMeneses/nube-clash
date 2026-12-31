<!-- en -->
# Nube Clash

A free frequency-clash analyzer for [REAPER](https://www.reaper.fm), written as a JSFX (macOS / Windows / Linux), part
of the [Nube plugins](https://github.com/KevinMeneses/nube-plugins).

![Nube Clash](docs/captura.png)

On the master it shows **where** the mix is crowded: spectrum against a reference song (the same curves and tolerances
as Nube Meter), marked zones (mud, boxiness, harshness 2–5 kHz, low end that eats everything), narrow sustained
resonances and wide low end (side vs mid). On the master everything arrives summed, so it can't tell **who** causes it:
the included action **Nube Clash: Quien** takes the selected tracks (up to 16), builds a hidden analysis track with one
post-fader send per track on its own channel pair, and Nube Clash then shows each track's curve in its color, who
makes each zone, which pairs of tracks clash (where, how often, by how many dB) and what to try (Nube EQ, Nube Duck,
Nube Resonance), and which pairs **cancel each other** when summed (phase), to be fixed with Nube Fase. Running the action again removes it. It never touches the audio. ~1 % CPU on the master, ~5 % with 16
tracks.

**Install** — with [ReaPack](https://reapack.com): *Extensions → ReaPack → Import repositories*, paste
`https://github.com/KevinMeneses/nube-plugins/raw/main/index.xml`, then install **Nube Clash** (the action is
registered too). Or copy `nube_clash.jsfx` into `REAPER/Effects/Nube Clash/` and load `Nube Clash - Quien.lua` as a
ReaScript (on macOS `./install.sh` links both). It shows up as **JS: Nube Clash**. The interface is in Spanish.

**How it was made** — designed and built with [Claude Code](https://claude.com/claude-code). Since an AI can't
listen, every reading is checked against a numpy model of the same algorithm (`tests/model.py`) by rendering test
cases inside REAPER (`tests/run.sh`), and against Nube Meter on the same mix.

**License** — GPL-3.0-or-later (see `LICENSE`).

---

## Español

Analizador de choques de frecuencias para REAPER (JSFX), hermano de [Nube Meter](https://github.com/KevinMeneses/nube-meter)
y los demás Nube. Dice **dónde** se pisa la mezcla y, con la acción **Quien**, **qué pistas** son.

![Nube Clash](docs/captura.png)

- **Espectro contra la referencia** (dB por sexto de octava, relativo al LUFS integrado): acumulado desde que diste play
  y lo de los últimos 1.5 s. La referencia son las mismas curvas de Nube Meter (Eladio + Myke, Eladio, Myke, Sean Paul,
  el master X20 de Nube baja, una **capturada** o ninguna) con sus tolerancias: los dos dicen lo mismo (medido: las 9
  bandas a menos de 0.15 dB de Meter con la misma mezcla, y 2–5 kHz idéntico).
- **Zonas marcadas** donde sobra o falta: sub, grave que se come todo (60–120 Hz), barro (120–500 Hz), encajonado,
  nasal, **dureza 2–5 kHz** (la zona que cansa), brillo, aire.
- **Resonancias**: picos angostos que se quedan sonando (+6 dB sobre la octava de alrededor; +9 dB bajo 150 Hz, donde
  viven las notas del 808), con la nota.
- **Lados contra centro** por tercio de octava: avisa si el grave (30–120 Hz) está abierto (se pierde en mono, en el
  celular o en el club) y si la mezcla está muy abierta o casi mono.

### ¿Quién? (la acción "Nube Clash: Quien")

En el master todo llega sumado en 2 canales: desde ahí se ve dónde sobra energía, nunca quién la pone. Para eso cada
pista tiene que llegar por separado:

1. Selecciona las pistas a revisar (hasta 16).
2. Corre la acción **Nube Clash: Quien** (lista de acciones; con ReaPack ya está registrada). Arma una pista oculta
   *Nube Clash (analisis)* que no suena (sin envío al master), con un envío **post-fader** de cada pista a su par de
   canales (1/2, 3/4, …: el nivel con que suena en la mezcla) y abre Nube Clash con los nombres y colores de tus pistas.
3. Da play. Además de todo lo de arriba (sobre la suma de esas pistas):
   - **una curva por pista** en su color (clic en una pista de la leyenda = ver solo esa y sus choques),
   - en cada zona marcada y cada resonancia, **quién la pone** ("Lo ponen: Rhodes 46 %, Pad 31 %"),
   - **choques**: pares de pistas que suenan fuerte en la misma zona al mismo tiempo (en la prueba: "Rhodes + Pad, alrededor de 718 Hz,
     77 % del tiempo, Rhodes 1.5 dB debajo") con una sugerencia: Nube Duck si una es la voz o si chocan en el grave, una
     banda de Nube EQ en la más baja si no,
   - **pares que se cancelan** (en rojo, arriba de los choques): dos pistas que juntas suenan más bajo de lo que deberían,
     con el rango y cuántos dB pierden, y cómo arreglarlo con [Nube Fase](https://github.com/KevinMeneses/nube-fase),
   - al pasar el mouse por el espectro: cada pista en esa frecuencia, qué pares chocan y cuáles se cancelan ahí.

![Un kick y un 808 que se cancelan](docs/cancelan.png)

4. La misma acción otra vez **lo desarma** (borra la pista de análisis y sus envíos; tus pistas no cambian).

Cómo se mide un choque: cada 85 ms (FFT de 8192), por tercio de octava. Una pista **pesa** en un tercio si está a menos
de 10 dB del total de ese tercio; dos pistas **chocan** si las dos pesan y están a menos de 6 dB entre sí. Se cuenta qué
parte del tiempo (en que ese tercio suena) pasa eso, y se ordena dándole más peso a las zonas fuertes de la mezcla.

Cómo se mide una cancelación: en las mismas tramas, hasta 5 kHz y solo cuando las dos pistas pesan, se compara lo que
suenan juntas con la suma de sus energías. 0 dB es lo normal, +3 dB es que se refuerzan del todo y negativo es que se
restan. Avisa si pierden 1.5 dB o más, en al menos la mitad de las tramas en que coinciden (mínimo 40 tramas, unos 3.5 s
sonando juntas). Dos sonidos sin relación a veces suman y a veces restan: en una canción real (16 pistas) todos los pares
quedaron entre −0.9 y +1.0 dB, sin avisos. Se mide con cada pista en mono (L+R).

## Instalar

```sh
./install.sh
```

Enlaza `nube_clash.jsfx` en `Effects/Nube Clash/` y la acción en `Scripts/Nube Clash/`. La acción hay que cargarla una
vez: *Acciones → Mostrar lista → Nueva acción → Cargar ReaScript*. Con ReaPack se instala y registra todo solo.

| Control | Qué hace |
|---|---|
| Curva | Contra qué canción se comparan las zonas (las de Nube Meter) |
| Exigencia | Calibrado (tolerancias de Meter), Estricto (×0.75), Permisivo (×1.3) |
| Capturar | Guarda la mezcla que suena como curva *Capturada* (pon una canción de referencia y dale play) |
| Reiniciar | Vuelve a medir (también se reinicia al dar play) |

## Pruebas

`tests/run.sh` (REAPER + Python con numpy, scipy y soundfile: `NUBE_PY=/ruta/a/python tests/run.sh`). Abre un REAPER
**propio** (`-newinst`), no toca el que está abierto; desde un worktree prueba un enlace aparte (`Effects/Nube Clash Dev`).
`tests/run.sh perf` mide el CPU; `tests/captura.py [quien|mezcla]` saca la captura de la ventana; `tests/lint.py`
revisa lo que no se ve en los renders (EEL2 no distingue mayúsculas; la gráfica corre en otro hilo).

Señales (`tests/make_signals.py`): una mezcla sintética de seis pistas con choques conocidos (808 + Kick en el grave,
Rhodes + Pad en 200–700 Hz, una voz con una resonancia de +12 dB en 3 kHz, hats a la derecha) y la misma con el 808
abierto en estéreo, más cuatro pares con fase conocida. 498 comprobaciones, 0 fallas:

- **Contra un modelo en numpy** del mismo algoritmo (`tests/model.py`), en modo mezcla y modo Quien: LUFS integrado,
  9 bandas, 2–5 kHz, correlación, graves lados/centro (±0.01 dB), resonancias (±0.5 Hz), la lista entera de choques
  (pares, tercio, % del tiempo, dB), quién pone cada zona y cada resonancia.
- **La acción de verdad**: arma la pista (12 canales, oculta, sin envío al master, 6 envíos post-fader a 1/2…11/12),
  la pista oculta se procesa al renderizar, y al correrla otra vez no queda nada.
- **Lo que se espera**: aparecen Rhodes + Pad (718 Hz, 77 % del tiempo), 808 + Kick (57 Hz) y la resonancia de la Voz
  (2994 Hz, +8.8 dB, la pone la Voz al 100 %); 250–500 Hz lo pone el Rhodes; el grave abierto solo sale con el 808
  abierto (−43.5 → −3 dB).
- **Cancelaciones**: una señal contra sí misma invertida al 80 % da −16.1 dB (lo que dice la cuenta), la misma señal en dos
  pistas da +3 dB, dos ruidos sin relación ~0 dB, y un kick contra un bajo que arranca al revés −8 dB. Solo salen el
  primero y el último; en las demás mezclas de prueba, ninguno.
- **Mezcla = Quien**: lo que llega por los envíos mide igual que la mezcla en el master (±0.005 dB).
- **Igual que Nube Meter** con la misma mezcla: bandas a menos de 0.15 dB, 2–5 kHz idéntico.
- El audio pasa **sin cambios**; silencio sin avisos.

**Con el mouse** (`tests/ui_test.py`, REAPER propio, mezcla de prueba sonando con el master en −inf): 25 comprobaciones,
0 fallas: leyenda (cada pista y volver a todas), marcar y soltar choques y cancelaciones, con una pista elegida las filas son las de
esa pista, menús de curva y exigencia, Capturar, Reiniciar, y capturas del tooltip. REAPER pierde algunos clics
inyectados: se repiten volviendo al estado de antes. No mover el mouse mientras corre.

CPU (renders de 60 s): 1.0 % de un núcleo en el master; modo Quien 2.2 % con 6 pistas y 5.0 % con 16.

Límites: el análisis es de lo que suena mientras das play (se reinicia al dar play); el modo Quien usa los niveles
post-fader (si cambias faders, vuelve a dar play) y mide la suma de las pistas elegidas, no los efectos del master.
