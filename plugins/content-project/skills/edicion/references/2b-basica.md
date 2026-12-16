# Edición básica: cortes, color, subtítulos y stocks

Cuando la persona elige **Edición básica** (pregunta obligatoria al dejar el crudo, `SKILL.md`). Va **en lugar del
paso 3** (animar). El paso 2 (material, guion y gancho, **corte aprobado**) y el paso 4 (controles y máster) son
iguales que en la edición con animaciones.

Qué lleva: **cortes** · **color** si lo necesita (lo hace `preparar.py`: HDR del iPhone, LUT, ajuste automático) ·
**subtítulos normales** · **stocks** de su propia carpeta · **cámara** (zooms) · **música suave** si su marca tiene
pista. No lleva animaciones, emojis ni efectos de sonido.

Tiene dos variantes (las elige la persona al empezar, `proyecto.json → stocks`):
- **Con mis stocks**: todo lo de esta guía.
- **Sin stocks**: solo su cara a cámara. **Sáltate los puntos 2, 3 y 4** (no hay índice, ni bloques, ni parada de
  stocks aprobados) y ve directo del punto 1 al 5. Las dudas de ortografía de los subtítulos se juntan con el máster.

## 1 · Subtítulos normales
Igual que en `3-animar.md`, punto 1 (frases, control de ortografía sin parada, `subtitulos.py`). Sin palabras
destacadas de colores ni emojis: subtítulo limpio bajo el cuello.

## 2 · Carpeta de stocks e índice
- La carpeta de stocks la dijo la persona al empezar (o la de `~/.edicion-reels-cp/config.json → stocks`).
- **Índice** (la primera vez; después solo indexa los nuevos):
  `python3 "{SKILL}/pasos/stocks.py" indexar --carpeta "<carpeta de stocks>"`
  Crea `<carpeta>/.indice-stocks/indice.json` y hojas con miniaturas numeradas (`hoja_1.jpg`…). **Mira cada hoja** y
  escribe en `indice.json` la `"desc"` de cada id: qué se ve, en 5-12 palabras (acción, lugar, objeto, ambiente).
  Ej.: «hombre trabajando en el portátil en una oficina luminosa». Así la próxima vez no hay que volver a mirarlos.

## 3 · Bloques de stocks (reglas)
`python3 "{SKILL}/pasos/stocks.py" bloques --trabajo trabajo --carpeta "<carpeta de stocks>"`
calcula los huecos sobre el reel cortado y dice qué se dice en cada uno:
- **Empieza con la persona** (el gancho, ~2,5-4,5 s) y **termina con la persona**.
- **Bloques de mínimo 3 stocks seguidos**, cada uno de **3 s como máximo** (cambia de stock cada ≤ 3 s).
- Entre bloque y bloque, **la persona a cámara entre 3 y 5 s como máximo**.
- En la persona, la cámara sigue la regla 5 de `3-animar.md`: en cada corte cambia el encuadre por corte (20-25 %
  como mucho, ojos a la misma altura); si un clip dura más de 2-3 s, un zoom in suave dentro; **zoom out solo al
  empezar y al volver de cada bloque de stocks**.
- El stock va a **pantalla completa** (recortado a 9:16), **sin su sonido**: se oye la voz y los subtítulos van encima.

Después, **tú eliges** el stock de cada hueco con el índice: el que tenga sentido con lo que se dice en ese momento
(«estoy trabajando» → alguien en el ordenador; «gané clientes» → apretón de manos…). Escribe su `"archivo"` en
`trabajo/stocks.json` (y `"desde"` si conviene otra parte del stock). **Nunca repitas un stock** en el mismo reel. Si
no hay stocks que encajen con un bloque, bórralo (mejor la persona que un stock sin sentido) y avisa.
`python3 "{SKILL}/pasos/stocks.py" validar --trabajo trabajo` comprueba las reglas.

## 4 · Parada: stocks aprobados
En un solo mensaje: una tabla por bloque con el segundo, lo que se dice y el stock elegido (su descripción), más las
dudas de ortografía de los subtítulos. **No se monta sin su sí.** Apúntalo en `proyecto.json → etapa`.

## 5 · Montaje
1. `trabajo/plan.json` = `{"modo": "basica", "graficos": []}`. Sin stocks, no hay `trabajo/stocks.json` (si quedó uno
   de otra prueba, bórralo) y el montaje sale solo con la persona.
2. `graficos.py` (solo subtítulos) → `componer.py` (con `--musica <pista>` si su marca tiene música; si no, sin
   música) → `controles.py`. Todo con la barra de progreso (`con_progreso.py`), como siempre.
3. Paso 4 (`4-revisar.md`): máster y **máster listo**.
