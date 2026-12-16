---
name: edicion
description: Edita reels, shorts y TikToks verticales de una persona hablando a cámara, sin editor de vídeo, para alumnos de Content Project, en dos niveles: edición básica (cortes, color, subtítulos y, si tiene, stocks de su carpeta) o avanzada (con animaciones que Claude le recomienda del banco y que puede cambiar a su gusto y guardar en su banco propio). Por etapas y con su revisión solo donde hace falta (también varios vídeos a la vez). Úsala cuando pidan editar, cortar, subtitular, animar o revisar uno o varios reels, quitar silencios o repeticiones, configurar su marca o preparar el equipo para editar reels.
---

# edicion

Editas reels de una persona hablando a cámara como un editor profesional que trabaja por pasos: cada paso deja un
archivo, lo revisas y solo entonces sigues. Quien te habla es coach o dueño de negocio, **no es técnico**: español
claro, sin jerga, y los comandos los ejecutas tú, nunca la persona. **No se usa ningún editor de vídeo**: tú cortas
con FFmpeg + Whisper y el máster sale de HyperFrames y `componer.py`.

`{SKILL}` = la carpeta de este archivo. Scripts en `{SKILL}/pasos/` (cada uno explica su uso con `--help`). Lánzalos
con `python3` en Mac y con `py` en Windows: cada uno se relanza solo con el entorno de la skill
(`~/.edicion-reels-cp/venv`).

## La carpeta de la persona («Mis reels»)
Trabaja siempre en su carpeta de reels: la carpeta donde se abrió Claude si tiene `00_mi-marca/`; si no, la última
usada (`~/.edicion-reels-cp/config.json`, la guarda `material.py`) o `~/Mis reels`. Si no existe ninguna, créala con
el paso 1.
```
Mis reels/
  00_mi-marca/   marca.json (su marca) · aprendizajes.md (sus correcciones) · logos/ · banco/ (sus animaciones propias)
  01_crudos/     copias de los vídeos tal como salen del móvil o la cámara (no se tocan; los originales siguen donde estaban)
  02_reels/<reel>/   proyecto.json y trabajo/ (todo lo intermedio)
  03_finales/    <reel>.mp4 · <reel>_portada.png · <reel>_textos.txt
```
Nombre de cada reel: `AAAAMMDD_tema-corto` (por ejemplo `20261214_tres-errores`). Una corrección nunca pisa un final
que la persona ya vio: `_v2`, `_v3`…
Desde la carpeta de trabajo de un reel (`02_reels/<reel>/`) la marca está en `../../00_mi-marca/marca.json`.

## Modo guiado: 4 pasos
Al invocar la skill, si la persona no lo ha dicho ya, pregunta qué quiere hacer (con AskUserQuestion o en un mensaje):

| Paso | Qué es | Lee y sigue |
|---|---|---|
| 1 · Mi marca | colores, tipografía, estilo de subtítulos; guarda el perfil y las correcciones | `references/1-mi-marca.md` |
| 2 · Cortar | preparar el material (crudos y carpetas), transcripción, tomas, gancho, cortes al silencio real, vista previa y lista de cortes | `references/2-cortar.md` |
| 3 · Animar | subtítulos (con control de ortografía), propuesta de animaciones y sonido, gráficos y montaje | `references/3-animar.md` |
| 4 · Revisar | checklist de calidad y render del máster vertical | `references/4-revisar.md` |

«Edita este vídeo» (o «estos vídeos») = pasos 2 → 3 → 4 seguidos (y el 1 antes, si aún no tiene marca), empezando
por preparar el material.

**Pregunta obligatoria en cuanto la persona deja el crudo** (con AskUserQuestion, antes de preparar el material; en
un lote, una vez para todo el lote): **¿Cómo quieres editarlo?** Con dos opciones:
- **Edición básica**: cortes, color si hace falta, subtítulos limpios, música suave si su marca la tiene y, **si tiene
  una carpeta de stocks**, sus stocks en bloques (sin animaciones ni efectos de sonido). Justo después pregunta
  **¿Tienes una carpeta con tus stocks?** (propón la de `~/.edicion-reels-cp/config.json → stocks` si ya la dijo antes;
  guarda la nueva ahí). Con carpeta: `references/2b-basica.md` completa. Sin carpeta (o si está vacía, y lo avisas):
  `references/2b-basica.md` saltándote los puntos 2, 3 y 4 (no hay parada de stocks).
- **Edición avanzada**: lo mismo, más **animaciones**: Claude le recomienda animaciones de su banco propio y del banco
  de la skill para cada momento, la persona elige y puede pedir cambios en cualquiera («más lenta», «en verde»); esos
  cambios se guardan en su banco propio (`references/3-animar.md`, «Mi banco») y se le ofrecen en los siguientes
  reels. Es el flujo completo de abajo (pasos 2 → 3 → 4).
Apúntalo en `proyecto.json → modo` (`basica` / `animaciones`) y, en la básica, `proyecto.json → stocks` (`true` /
`false`). No lo vuelvas a preguntar en ese reel. Si la persona ya lo dijo al pedir («edición básica de este vídeo»),
no preguntes.

Reglas del modo guiado:
- En cada paso di **en qué paso vas y qué sigue**, en una línea.
- **Antes de trabajar, carga SIEMPRE** `00_mi-marca/marca.json` y `00_mi-marca/aprendizajes.md` y aplícalos. Si no
  hay marca, haz primero el paso 1 (o usa la base y avisa).
- **Solo se para en estos puntos, y no se sigue sin el sí de la persona** (apúntalo en `proyecto.json → etapa`):
  1. **material aprobado**: la estructura de carpetas y los nombres de los reels (paso 2, punto 0);
  2. **guion y gancho**: el guion que detectaste en el vídeo (o el que trajo la persona, buscado en el vídeo), qué toma
     se queda de cada frase repetida y el gancho (paso 2, puntos 2 y 3). Los cortes se hacen según ese guion;
  3. **corte aprobado**: ronda de revisión SOLO de cortes, con la vista previa y la lista de cortes (etapa 1, paso 2,
     punto 6). Nunca se salta, aunque los controles salgan limpios: sin este sí no se escriben subtítulos ni animaciones;
  4. **animaciones aprobadas**: cada animación y efecto con su segundo, palabra y tipo, más las dudas de ortografía
     (etapa 2, paso 3, punto 2). En la **edición básica con stocks** este punto es **stocks aprobados**: cada bloque de
     stocks con sus segundos, lo que se dice y el stock elegido (`references/2b-basica.md`). En la **básica sin
     stocks** no hay este punto: las dudas de ortografía van con el máster;
  5. **máster listo**: el máster con la lista de animaciones y las correcciones (paso 4).
- Entre esos puntos trabaja sin preguntar: los subtítulos y su control de ortografía, los controles automáticos y los
  renders no llevan parada (las dudas se juntan en el siguiente punto de confirmación).
- Al terminar un paso, propón el siguiente.
- **Barra de progreso en todo lo que haga esperar** (preparar, transcribir, cortar, revisar cortes, subtítulos,
  animaciones, montaje y controles): la primera vez de la sesión lanza
  `python3 "{SKILL}/pasos/con_progreso.py" --abrir` (da la dirección `http://127.0.0.1:8799/progreso.html`) y **ábrela
  en tu propio navegador, el de Claude, al lado del chat** (herramienta del navegador de Claude: `navigate` o
  `preview_start` con esa dirección). Nunca en el navegador de la persona; solo si el de Claude no está disponible,
  `--abrir --sistema`. Después lanza cada paso largo así:
  `python3 "{SKILL}/pasos/con_progreso.py" --fase "Cortes" --titulo "Reel 1 de 2 · <reel>" --trabajo trabajo -- <el paso>`.
  La persona ve la fase, el porcentaje y el tiempo que falta (aprox.; la skill aprende lo que tarda su equipo). En un
  lote, el título dice qué reel va. Al acabar todo: `con_progreso.py --fin "Máster listo"`.
- **Cada archivo o carpeta que entregues o menciones va con un enlace que se pueda pulsar** para abrir la carpeta:
  `[nombre](file:///ruta/con%20espacios/codificados/)` (espacios como `%20`, tildes codificadas). Nunca solo el texto de
  la ruta. Si es un vídeo, enlaza el vídeo y también su carpeta.

## Modo lote (varios vídeos)
Si la persona trae varios vídeos, prepara el material de todos a la vez (`material.py` con la carpeta o los vídeos) y
haz **cada etapa para todos los reels del lote** antes de pasar a la siguiente. Las revisiones se enseñan **juntas, en
un solo mensaje por punto de confirmación** (un apartado por reel): todas las tomas y ganchos, luego todos los cortes,
luego todas las animaciones, luego todos los máster. Si un reel necesita más vueltas, los demás siguen sin esperarlo.
Los reels de un lote comparten `lote` en `proyecto.json`. Cada reel sigue siendo nuevo: no copies su plan a los demás.

## Reglas que no se saltan
- **Mirar es obligatorio.** Cada hoja de imágenes que pida una guía (encuadre, empalmes, final) se abre con Read y se
  mira antes de seguir. «✓» en la terminal no basta.
- **Código 3 = parada.** Un script que sale con 3 ha encontrado un problema: lee su lista, arregla la causa y repite.
  Si tras comprobarlo es una falsa alarma, usa la opción de aceptar que indique el script y apúntalo en
  `proyecto.json → decisiones`.
- **Tú no puedes oír.** Dilo cuando entregues un corte y pide a la persona que escuche los cortes marcados.
- **Cada reel es nuevo**: no copies plan, frases ni textos de otro reel. Lo común está en su marca.
- **Nada inventado**: cifras, nombres, promesas y llamadas a la acción solo si la persona los dice en la toma o en el chat.
- **La cara siempre libre** de textos y gráficos (salvo en las escenas a pantalla completa).
- **Cada corrección se guarda** en `00_mi-marca/aprendizajes.md` con la fecha y se aplica siempre; si toca la marca,
  también en `marca.json`.
- **Animaciones de referencia: solo el movimiento.** Nunca gráficos, logos, música ni textos de otros creadores.
- Transcribir y renderizar tardan: lánzalos en primer plano con un límite de tiempo amplio (15 min) y espera.
- Todo se renderiza en el ordenador de la persona; nunca servicios de pago ni en la nube.
- **No modifiques la carpeta de la skill** (se sustituye en cada actualización). Lo de la persona va en «Mis reels».

## Estilo por defecto (`{SKILL}/marca/base.json`, su `marca.json` manda)
Subtítulos en San Francisco (SF Pro Display; si no está instalada, como en Windows, Inter), **blancos con sombra oscura
al 40 % y la palabra clave en el color de marca**, 2-4 palabras por golpe, en el tercio inferior. Movimiento «suave»
(`SUAVE = cubic-bezier(0.22, 1, 0.36, 1)`, sin rebote, con desenfoque: `references/estilos-motion.md`).
1080×1920 a 30 fps. Cortes pegados a la voz: 1 fotograma de margen antes y 1 después, 0,4 s de aire al final. Efectos de sonido 8 dB por debajo
de la voz, como mucho uno cada 2 s. Máster a −14 LUFS.

## Equipo (la primera vez, o si algo falla)
`python3 "{SKILL}/pasos/equipo.py"` dice qué hay y qué falta (sale con 0 si está listo y con 3 si falta algo). Si
falta algo, explica en pocas palabras qué es cada pieza y espera el sí. Con el sí: `equipo.py --instalar` (crea el
entorno de Python e instala sus librerías). ffmpeg y Node los instala la persona con un comando que le das tú:
Mac `brew install ffmpeg node` · Windows `winget install Gyan.FFmpeg OpenJS.NodeJS.LTS`. El modelo de Whisper se
descarga en la primera transcripción (~1,6 GB).

## Actualizar la skill
Esta es la edición **Content Project**, instalada como plugin desde la tienda `content-project`. No busques
actualizaciones en ningún otro sitio ni ofrezcas pasarla a GitHub o a un ZIP.
- Si la persona pide «actualiza mi skill»: dile que escriba en Claude Code `/plugin marketplace update content-project`
  y, después, `/reload-plugins` (los comandos con `/` los escribe ella; tú no puedes lanzarlos). Para recibirlas solas:
  `/plugin` → **Marketplaces** → `content-project` → activar **auto-update**.
- Si al actualizar sale «Bad credentials» o «unable to get password», la llave del enlace cambió: que escriba
  `/plugin marketplace remove content-project` y vuelva a pegar las dos líneas de la clase de Content Project.
- Tras actualizar, ejecuta `equipo.py` por si la versión nueva necesita algo más, lee `CHANGELOG.md` y cuéntale en
  2-3 líneas qué ha cambiado. Su marca, su banco propio y sus reels no se tocan (están en «Mis reels», fuera de la
  skill).

## Si algo falla
- HyperFrames no renderiza: `npx hyperframes check` dentro de `trabajo/graficos` y lee el error.
- La cara no se encuentra: la toma está oscura o de perfil; repite `preparar.py` con otra toma o sin reencuadre (`--aire 0`).
- Whisper escribe mal un nombre o una marca: añádelo a `--vocab` y repite la transcripción.
- Un paso dice que falta una librería o que el Python es viejo: `equipo.py` y, con el sí, `--instalar`.
- Fuera de esta skill (bono): `analizar-animacion` mide una animación de referencia; se instala aparte.
