# Paso 4 · Revisar y entregar el máster

## 1. Controles automáticos
```
python3 "{SKILL}/pasos/controles.py" --trabajo trabajo --final "../../03_finales/<reel>.mp4"
```
Comprueba: 1080×1920 y 30 fps, todos los fotogramas, sin negros, volumen −14 LUFS ±1 y pico ≤ −1 dBTP, ningún
gráfico sobre la cara, un cambio visual al menos cada 3 s y que todo lo que se dice tiene texto en pantalla.
Si dice **NO ESTÁ LISTO**, arregla y vuelve a montar (paso 3.5). «Se dice sin texto» solo se acepta
(`--aceptar-sin-texto`) si lo has comprobado y lo apuntas en `proyecto.json → decisiones`.

## 2. Mirar
**Abre `trabajo/hojas/final.jpg` con Read** y repasa el checklist. Lo que encuentres se arregla antes de enseñarlo.

## Checklist
- **Técnico:** vertical 1080×1920 · 30 fps · sin fotogramas negros ni saltos · audio parejo, sin saturar.
- **Corte:** el gancho en el primer segundo y sin saludo · ninguna palabra cortada · sin repeticiones ni silencios
  largos · termina en la llamada a la acción (si la hay).
- **Subtítulos:** sin faltas ni tildes olvidadas · sincronizados con la voz · blancos con sombra y la palabra clave en
  el color de marca · dentro de la zona segura (libres el lado derecho y la franja de abajo, donde están los botones de
  Instagram y TikTok) · nunca encima de la cara.
- **Animaciones y sonido:** con los colores y la tipografía de la marca · ningún texto encima de otro · 2-4
  animaciones distintas · los efectos por debajo de la voz.
- **Marca:** las correcciones de `aprendizajes.md` aplicadas · llamada a la acción correcta y sin inventar nada.

Gravedad:
- **Grave** (no se entrega): palabra cortada, falta de ortografía visible, audio saturado, toma equivocada, dato o
  llamada a la acción inventados.
- **Leve:** una animación un poco tarde, un efecto un poco alto. Se arregla si es rápido; si no, se avisa.

## 3. Entregar
- Portada: `ffmpeg -ss <segundo del gancho> -i "../../03_finales/<reel>.mp4" -frames:v 1 "../../03_finales/<reel>_portada.png"`.
- `../../03_finales/<reel>_textos.txt` (UTF-8): título, texto del post (con pocos hashtags) y la llamada a la acción.
- En `proyecto.json → animaciones`, la lista de animaciones usadas (en orden), para no repetirlas en el siguiente reel.
- Dile a la persona, en un solo mensaje (en un lote, un apartado por reel): la ruta del máster, su duración, **la
  tabla de animaciones y efectos tal como quedaron** (segundo, palabra, animación, tipo, sonido; marca lo que se movió
  más de 1 s respecto a lo aprobado), los cortes que conviene escuchar y cómo pedir correcciones («0:12, la palabra
  clave debería ser "tiempo"»).

## Correcciones después de verlo
La persona dice el segundo y qué cambiar («0:12, la palabra clave debería ser "tiempo"»). El segundo es del máster, que
dura lo mismo que el corte. Nunca pises un final que ya vio: el corregido es `<reel>_v2.mp4`.
- Corte: paso 2 (punto 6) → subtítulos → gráficos → montaje (cambia el reloj, todo se rehace).
- Texto o gráfico: `frases.txt` / `plan.json` → subtítulos, gráficos y montaje.
- Solo cámara o sonido: `componer.py` (no hace falta volver a renderizar los gráficos).
- **Siempre:** si vale para los siguientes reels, apúntalo en `00_mi-marca/aprendizajes.md` con la fecha.

**Confirma con la persona: «máster listo»** (en un lote, de cada reel) y apúntalo en
`proyecto.json → etapa: "máster listo"`.
