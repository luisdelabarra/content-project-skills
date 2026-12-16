# Paso 3 · Animar (subtítulos, gráficos y sonido)

Base: el corte aprobado (`trabajo/cortado.mp4` y `trabajo/palabras.json`, que es el reloj de todo lo que sigue).
Trabaja en `02_reels/<reel>/`. **Antes de nada, lee `../../00_mi-marca/aprendizajes.md`**: ahí están sus
correcciones y su vocabulario, y se aplican siempre.

Orden: **subtítulos (sin parada) → etapa 2: propuesta de animaciones y sonido (parada) → gráficos y montaje → paso 4.**
En un lote, haz cada punto para todos los reels y enseña la propuesta de todos en un solo mensaje.

## Reglas por defecto de la skill (se cumplen siempre, también con animaciones del banco)
1. **Las animaciones tapan los cortes.** Ninguna se va justo antes de un corte ni entra justo después. Una de pantalla
   completa entra opaca ANTES del corte y se va DESPUÉS del siguiente; las de abajo siguen enteras en el primer
   fotograma del plano nuevo y salen después. Pon su palabra (`"en"`) a ≤ 0,5 s de un corte y `graficos.py` la pega
   sola (a las del banco les ajusta la velocidad). `controles.py` para si alguna queda pegada.
2. **Mezcla de formatos en cada reel** (`marca → mezcla`): **3-4 animaciones a pantalla completa** (escena, lienzo o
   del banco «pantalla completa») + animaciones **bajo la persona** + **pantalla dividida**. En reels de menos de
   25 s, una completa menos. `graficos.py` avisa y `controles.py` para si falta algo.
3. **Subtítulos justo debajo del cuello de la camiseta** (~40 px, `subtitulos.bajo_cuello_px`), ni en el cuello ni en
   el pecho, también con el zoom más cerrado (`graficos.py` baja el tope del zoom si no caben).
4. **Sin parpadeos**: `controles.py` para si 1-2 fotogramas cambian de golpe y vuelven. Mira cada animación nueva
   fotograma a fotograma antes de enseñarla.
5. **Cámara: zoom por corte, zoom out solo en dos casos** (`marca → camara.punch`, curva 1,25 → 1 en 24 fotogramas,
   `cubic-bezier(0.12, 1.01, 0.55, 0.97)`):
   - **Zoom out solo al empezar el reel y al volver de una animación a pantalla completa** (arranca debajo de la
     animación, nunca a la vista). En ningún otro momento.
   - **Entre dos tomas seguidas de la persona hablando, en cada corte cambia el encuadre por corte** (sin movimiento):
     un plano entra un 20-25 % más cerrado como mucho, **manteniendo la altura de los ojos**. Compruébalo en los
     fotogramas de cada corte.
   - **Zoom in** (movimiento) antes de entrar a una animación o dentro de una toma larga. El clip siguiente vuelve a su
     posición normal **por corte**, sin zoom out (un zoom out ahí queda raro).
   - Pendiente en el código (`componer.py → curva_punch` aún hace zoom out en cada corte): hasta cambiarlo, revísalo.
6. **Las animaciones nunca se superponen entre sí.** Una termina de salir antes de que entre la siguiente (error
   crítico). En la etapa 2 comprueba que los tramos de la tabla no se pisan.
7. **Colocadas según la cara real, no según la mitad de la pantalla.** Las de «bajo la persona» van justo debajo de la
   barbilla medida en `encuadre.json → cara` (cada persona encuadra distinto: si la cámara está más arriba, suben).
8. **Máximo 2 líneas de texto** en cualquier animación. Si no cabe, acorta la frase.
9. **Nada quieto.** Ninguna animación se queda inmóvil más de ~1 s: entran elementos, cuentan, giran o flotan todo el
   rato. Un texto y un icono solos durante 2-3 s es aburrido: añade elementos que entren en las palabras de la voz.
10. **Emojis en las animaciones** (emojis de Apple): cada animación lleva al menos uno que acompañe la idea.
11. **Nunca el mismo estilo dos veces en un reel** (ni dos escenas iguales con distinto texto).
12. **Pantalla dividida exacta:** la división va a la mitad (50/50), con emojis y **una sola tipografía** en todo el
    panel (sin mezclar serif y sans).
13. **No oscurecer el vídeo:** nada de capas negras semitransparentes encima de la persona (el texto se lee con su
    propia sombra). El vídeo final debe verse con el mismo brillo y color que el original. Los vídeos HDR del iPhone
    (HLG) se pasan a color normal en `preparar.py` con un LUT: el de la skill (`luts/hlg-a-rec709.cube`) o el de la
    persona, si lo pone en su marca (`"color": {"lut_hdr": "<ruta del .cube>"}`).
14. **Centrado de verdad:** los textos y elementos de las escenas a pantalla completa y de las animaciones del banco
    (cerebro con «No confiar en nadie», cifras de partículas) van centrados en el eje del vídeo. Mira el fotograma.
15. **Tamaños contenidos:** en la pantalla dividida, todo un 20 % más pequeño que la base (título, fichas y emojis);
    las fichas («Razón», «Instinto»…) más pequeñas y **el emoji pegado a su texto** (sin hueco grande dentro del
    cuadro). La barra de mensaje final («comenta X») y la banda del lienzo («Vende un servicio») más pequeñas y finas.
16. **Sincronía:** cada elemento entra cuando se dice su palabra. En listas o tarjetas apiladas, cada tarjeta entra en
    su palabra («excelentes», «cambiaron», «negocio»), no todas seguidas al principio. Las tarjetas apiladas, más
    pequeñas y a la altura de los subtítulos normales.
17. **Escenas de varios elementos (esferas, rueda, radar):** cada elemento entra por separado en su momento y hay
    movimiento todo el rato; nunca 2 s con la escena quieta.
18. **Partículas legibles:** las cifras hechas con partículas llevan más partículas (más densas) y van centradas.

`graficos.py` para solo si un gráfico no lleva emoji (regla 10), si dos usan el mismo estilo (regla 11) o si una
animación del banco se solapa con otra (regla 6).

En la etapa 2, antes de enseñar la tabla, repásala contra las reglas 6-18 (superposiciones, estilos repetidos,
emojis, líneas de texto) y corrige tú lo que no cumpla.

Reglas de variedad:
- No repitas el gancho animado del reel anterior (mira `proyecto.json → animaciones` del último reel en `02_reels/`).
- No pongas 3 animaciones seguidas de la misma familia (letras, cuadros, pantalla).
- Como mucho 1-2 marcas a mano (resaltador, círculo, subrayado, tachado) por reel: si todo destaca, nada destaca.
- Un cambio visual (gráfico, corte o golpe de zoom) al menos cada 3 s.

## 1. Subtítulos (sin parada para la persona)
Escribe `trabajo/frases.txt` a partir de `palabras.json` (formato en la cabecera de `pasos/subtitulos.py`):
- cada línea es una frase; ` / ` separa los golpes de lectura (2-4 palabras, `marca.json → subtitulos.palabras_por_golpe`);
- la palabra fuerte de cada línea va **sola en su golpe** y entre [corchetes] (`Para grabar / ¿celular o / [cámara]?`):
  saldrá en el color de marca, más grande;
- respeta lo que suena palabra por palabra; números con cifras.

**Control de ortografía (lo haces tú, línea por línea, antes de seguir):** lee `frases.txt` entero y corrige:
- tildes (qué/que, cómo/como, tú/tu, más/mas, sé/se, está/esta, también, así, después…);
- signos de apertura y cierre: ¿…? y ¡…! donde la entonación lo pida;
- mayúsculas al empezar frase y en nombres propios y marcas (Instagram, TikTok, Claude, ChatGPT…);
- palabras que Whisper suele escribir mal (nombres, marcas, anglicismos, palabras parecidas: «compresamos» por
  «conversamos»), comparándolas con lo que tiene sentido en la frase y con el vocabulario de `aprendizajes.md`.
- palabras que Whisper **repite o se inventa** en `palabras.json` (un «yo, yo» que solo se dice una vez, o una palabra
  del vocabulario pegada al final: «conversa DLB»). Si dudas, transcribe ese trozo solo y sin `--vocab`
  (recórtalo de `cortado16k.wav` con ffmpeg). Si se confirma, arregla `palabras.json` (junta o quita esas palabras
  conservando los tiempos) antes de escribir `frases.txt`: `subtitulos.py` exige que casen palabra por palabra.
- palabras que Whisper parte en dos («2» «-3»): escríbelas juntas con guion («2-3») y `subtitulos.py` las une.

Corrige sin preguntar lo que es claro. **Si tienes una duda real** (cómo se escribe un nombre, una marca o un término
suyo), no pares: elige la forma más probable y apúntala para el mensaje de la etapa 2. Cada nombre que la persona
confirme o corrija va al **Vocabulario** de `aprendizajes.md` (y desde entonces a `--vocab` al transcribir).
```
python3 "{SKILL}/pasos/subtitulos.py" --trabajo trabajo
```
Estilo fijo: San Francisco (si no está, Inter), **blanco con sombra oscura al 40 % y la palabra clave en el color de
marca**. Para si algo no casa con lo que suena.

## 2. Etapa 2 · Proponer animaciones y sonido (parada: espera el sí)
Lee `trabajo/palabras.json` y los cortes (`trabajo/lista-cortes.md`) y propone, **en un solo mensaje** (en un lote,
un apartado por reel), una tabla con **cada animación y cada efecto**:

| Segundo | Palabra que lo dispara | Animación | Tipo | Sonido |
|---|---|---|---|---|
| 0,0 | (inicio) | gancho «Pierdes [10 horas]» | bajo la persona | golpe |
| 6,3 | «semana» | escena 3 iconos | completa (tapa el corte de 6,3 s) | whoosh |
| … | … | … | dividida / bajo la persona / completa | pop, click, riser, ding |

- **Gancho**: el elegido en el paso 2 (un `titular` que entra en el fotograma 0).
- **Animaciones**: tipos propios y del banco, **todas distintas** (`references/banco.md`), con la mezcla de formatos
  de las reglas (3-4 completas + bajo la persona + dividida), cada una pegada a un corte cercano.
- **Cierre**: `cta` o `mensaje` solo si la persona dice una llamada a la acción en la toma; si no, no se inventa.
- **Efectos de sonido** de cada animación (tabla del punto 4) y si lleva música (solo si la pidió).
- Al final, **las dudas de ortografía** del punto 1 («Escribí "Edita Club": ¿es así?»).

**Espera su sí («animaciones aprobadas») antes de escribir `plan.json` y renderizar.** Si pide cambios, ajusta la
tabla y vuelve a enseñarla. Apunta en `aprendizajes.md` lo que valga para los siguientes reels.

## 3. Gráficos (HyperFrames)
Con el sí, escribe `trabajo/plan.json` con lo aprobado (`references/banco.md` tiene un ejemplo de cada tipo).
Pon en cada gráfico `"seg"`: el segundo que aprobó la persona. Con él, una palabra que se repite («y», «a», «si»)
se engancha a la vez que se dice más cerca de ese segundo, y `graficos.py` para si la palabra queda a más de 1,5 s de
lo aprobado (así lo que se monta es lo que se aprobó):
- Cada gráfico nace de **una palabra concreta** de la voz (`"en"`) y explica una sola idea. El gancho arranca en 0.
- Pocas palabras, tomadas de la propia voz; entre corchetes, la que va en color de acento.
- Mientras se ve un gráfico se ocultan los subtítulos; el gráfico puede resumir su frase, pero no tapar una frase
  que no es la suya (el script avisa «se dice sin texto» y el control final lo para).
- `"hasta": "<palabra>"` hace que el gráfico se vaya justo antes de esa palabra.
- Si un gráfico acaba cerca de un corte, el script lo pega al corte para que lo tape.
- Si el control final dice «ritmo: X–Y s sin cambios», añade un golpe de zoom suave en ese tramo:
  `"golpes_extra": [<segundo>]` en `plan.json` (además de los automáticos), y vuelve a lanzar gráficos y montaje.
```
python3 "{SKILL}/pasos/graficos.py" --trabajo trabajo --marca ../../00_mi-marca/marca.json
```
Para revisar antes de renderizar: `--solo-html` y `npx hyperframes snapshot` dentro de `trabajo/graficos`, y mira las
imágenes con Read. Si al montar un tiempo cambia mucho respecto a la tabla aprobada (más de 1 s), díselo al entregar.

### Mi banco: animaciones propias que van evolucionando
Al proponer animaciones, mira primero su banco propio (`python3 "{SKILL}/pasos/mi_banco.py" lista --marca
../../00_mi-marca/marca.json`) y ofrécele esas antes que las del banco general: ya están a su gusto.
Si la persona pide **cambiar una animación del banco** («más lenta», «sin el emoji», «el trazo en verde», «que entre
desde abajo»), no toques el banco de la skill: haz su copia propia y cambia la copia.
1. `python3 "{SKILL}/pasos/mi_banco.py" copiar --marca ../../00_mi-marca/marca.json --de <nombre del banco>
   --nombre <nombre-corto_suyo> --cambio "<lo que pidió, con sus palabras>"` (se copia en `00_mi-marca/banco/`).
2. Cambia su `componente/index.html` (o `ajustes.json`) con lo que pidió, sin tocar la curva `SUAVE` salvo que lo pida.
3. En `plan.json` usa `"anim": "<nombre-corto_suyo>"`: `graficos.py` la busca primero en su banco propio.
4. Si después pide otro cambio en esa misma animación, cámbiala y apúntalo:
   `mi_banco.py cambio --marca ... --nombre <nombre> --cambio "<qué>"`.
Así su banco crece con su estilo y no se pierde al actualizar la skill (vive en su carpeta, no en la skill).
Apúntalo también en `aprendizajes.md` («prefiere el gancho enmascarado lento»).

Si la persona pide algo que el banco no tiene (un lower third, una imagen suya), añádelo a mano en
`trabajo/graficos/index.html` siguiendo las skills `hyperframes` y `hyperframes-registry`, con sus colores y su
tipografía, fondo transparente y la misma curva `SUAVE`. Solo render local.

## 4. Efectos de sonido
Cada animación lleva su efecto (de `{SKILL}/sonidos/`, propios, generados por síntesis):

| Efecto | Archivo | Va en |
|---|---|---|
| whoosh | `whoosh.wav` | entradas de tarjetas, listas, frases, pantallas |
| pop | `pop.wav` | palabra destacada, cifra, pastillas, emojis |
| click | `click.wav` | cada paso de una lista o selección |
| riser | `subida.wav` | antes de un dato o una revelación (`"riser": true`) |
| golpe | `golpe.wav` | el titular del gancho |
| ding | `ding.wav` | llamada a la acción final |

Se cambia con `"sonido": "<efecto>"` o se quita con `"sonido": "no"` en el gráfico. Van 8 dB por debajo de la voz y
como mucho uno cada 2 s (los que caen antes se quitan solos). La voz siempre manda.

## 5. Montar
```
python3 "{SKILL}/pasos/componer.py" --trabajo trabajo --marca ../../00_mi-marca/marca.json --salida "../../03_finales/<reel>.mp4" [--musica ruta]
```
1080×1920 a 30 fps, cámara «punch» anclada en la cara, gráficos encima, efectos, música solo si la persona la pide y
máster a −14 LUFS con picos por debajo de −1 dBTP.

**Siguiente:** paso 4 · Revisar (controles, entrega del máster con la lista de animaciones y correcciones).
