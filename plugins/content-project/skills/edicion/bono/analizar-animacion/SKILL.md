---
name: analizar-animacion
description: Mide una animación de referencia (clip corto de un reel) fotograma por fotograma y saca su curva de velocidad exacta (ease de GSAP y cubic-bezier), duración y rebote, para replicarla en HyperFrames y comparar la réplica. Úsala cuando haya que copiar el estilo de movimiento de una animación de referencia o agregarla a tu banco personal de animaciones (bono del curso edicion).
---

# Analizar animación de referencia

Convierte el movimiento de una animación en números, para replicarla con precisión en HyperFrames en lugar de copiarla a ojo. El script es ligero: un clip de 2 a 5 segundos se analiza en segundos.

## Requisitos (una sola vez por equipo)

Mac:
```bash
brew install ffmpeg python@3.12
python3 -m venv ~/.venvs/anim
~/.venvs/anim/bin/pip install opencv-python numpy matplotlib scipy
```
Windows (PowerShell):
```powershell
winget install Gyan.FFmpeg Python.Python.3.12
py -m venv "$env:USERPROFILE\.venvs\anim"
& "$env:USERPROFILE\.venvs\anim\Scripts\pip.exe" install opencv-python numpy matplotlib scipy
```

El script está en `scripts/analizar_animacion.py`, dentro de la carpeta de esta skill.

En los comandos de abajo, `python3` significa el Python de ese entorno: `~/.venvs/anim/bin/python` en Mac y
`%USERPROFILE%\.venvs\anim\Scripts\python.exe` en Windows. Si no existe, instálalo primero con los comandos de arriba.

## Flujo guiado

Sigue estos pasos en orden y avisa a la persona en qué paso vas.

### 1. Pedir la referencia

- Pide el recorte **solo de la animación**, de 2 a 5 segundos y en la mejor calidad posible (60 fps si existe).
- Pide una línea que describa qué pasa. Ejemplo: "el texto entra desde abajo con rebote y la palabra clave cambia de color".
- Pide en qué categoría va: gancho, texto cinético, palabra destacada, lista o pasos, número o dato, tarjeta o imagen, transición, lower third o CTA.
- Nombra el archivo como `categoria_descripcion_NN.mp4`.

### 2. Generar las imágenes para ubicar el elemento

```bash
python3 scripts/analizar_animacion.py REF.mp4 --out analisis/NOMBRE --solo-imagenes
```

Mira `rejilla.png` (el último fotograma con coordenadas), `hoja.png` y `estela.png`. Con eso identifica el elemento que se anima y su caja `x,y,ancho,alto` en el último fotograma. Si el elemento no se ve en el último fotograma, usa `--roi-fotograma N` con un fotograma donde sí se vea completo.

### 3. Medir

```bash
python3 scripts/analizar_animacion.py REF.mp4 --roi X,Y,ANCHO,ALTO --out analisis/NOMBRE
```

Si hay varios elementos animados (por ejemplo, una tarjeta y un texto), mide cada uno por separado con su propio `--roi`.

**Modo automático:** se usa solo si el elemento aparece sobre un fondo quieto y no está al inicio. Se corre sin `--roi` y con `--fondo first`.

Lee `analisis.json` y `curvas.png`. Para cada propiedad (x, y, escala, opacidad) tienes:

- Cuándo empieza y cuánto dura.
- El valor inicial y el final.
- El **mejor ease de GSAP**, con alternativas.
- El **cubic-bezier** equivalente.
- El **rebote (overshoot)** en porcentaje.

Si el ease ganador y la primera alternativa están muy cerca, mira la gráfica antes de elegir.

### 4. Replicar en HyperFrames

Crea el componente con variables para el color principal, el color de acento, la tipografía, el texto y la duración, de modo que sirva para cualquier cliente.

Usa los tiempos y eases medidos tal cual:

- Inicio relativo entre elementos (los desfases o stagger).
- Duración de cada propiedad.
- Ease de cada propiedad.

**Nunca** copies gráficos, logos, música ni textos del creador original: solo el movimiento.

### 5. Comparar la réplica

Renderiza la réplica sobre un fondo parecido y con el mismo encuadre, y mídela comparándola con la referencia:

```bash
python3 scripts/analizar_animacion.py REPLICA.mp4 --roi X,Y,ANCHO,ALTO --out analisis/NOMBRE_rep \
  --comparar analisis/NOMBRE/analisis.json
```

La meta es una **diferencia menor a 3%** por propiedad y la misma duración (±1 fotograma). Si no se cumple, ajusta y repite. Muestra a la persona el `curvas.png` de la réplica, que superpone la curva de la referencia.

### 6. Guardar en el banco

- Guárdalo en el banco personal de la persona: `Mis reels/00_mi-marca/animaciones/<categoria_descripcion_NN>/`
  con `referencia.mp4`, `analisis/`, `componente/index.html` y `preview.mp4`.
- Añade una entrada a `Mis reels/00_mi-marca/animaciones/catalogo.json`: nombre, categoría, descripción, ease,
  duración, referencia, preview y estado (**Replicada**; pasa a **Aprobada** cuando la persona lo apruebe).
- Para usarlo en un reel con edicion, se añade a mano en `trabajo/graficos/index.html` (paso 3 · Animar).

## Límites

- La opacidad es aproximada (se estima por contraste). Confírmala viendo `hoja.png`.
- En animaciones con desenfoque de movimiento fuerte o elementos que cambian de forma, mide el contenedor o una parte estable del elemento.
- La escala se mide en pasos de aproximadamente 2%. Para rebotes pequeños, confírmalos en la gráfica.
