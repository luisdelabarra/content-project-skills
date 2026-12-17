# Cambios

Cada versión nueva se anuncia en Content Project. Para actualizar: «Actualiza mi skill edicion» en Claude Code (con
GitHub) o descarga el ZIP nuevo de la lección y dáselo a Claude.
Formato: [versión] · fecha · qué cambia para ti.

## [1.7.2] · 2026-12-17
### Cambiado
- **Edición general del curso:** la skill se abre ahora con **/edicion-reels-alumnos** (antes /edicion-reels-cp) y su
  ZIP es `edicion-reels-alumnos-vX.Y.Z.zip`. Tus ajustes siguen en `~/.edicion-reels-cp/` y el repositorio de GitHub
  no cambia; al actualizar, Claude renombra la carpeta vieja. La edición Content Project no cambia.

## [1.7.1] · 2026-12-17
### Cambiado
- **Edición Content Project sin marca CP ni marcas ajenas; vistas previas sobre silueta.** Los textos de muestra
  del banco son genéricos (Content Project, «Tu nombre», @contentproject, logo «CP»), las fotos de ejemplo son una
  silueta y las 75 vistas previas (`preview.mp4` y `poster.jpg`) se rehicieron sobre ella. Cambia los textos con
  `"textos"` en tu plan. `tarjeta-imagen_collage-revista_01` pasa a llamarse `tarjeta-imagen_collage-revista_01`.

## [1.7.0] · 2026-12-17
### Nuevo
- **75 animaciones en el banco (47 nuevas).** Llegan familias nuevas: dibujado a mano (checklist, círculo, flecha con
  nota, tachado y cambio, pizarra), collage y papel (titular de recortes, foto con cinta, etiquetas pegadas, periódico),
  escenas 3D (cubo de palabras, escalera isométrica, carrusel de tarjetas, barras 3D, teléfono flotante), rótulos
  (nombre y cargo, @ de redes, fuente de un dato) y transiciones (barrido diagonal, iris, persianas, papel rasgado),
  y más ganchos, textos en movimiento, palabras destacadas, datos, listas, tarjetas y escenas. Las ves en
  `references/banco.md` y en `banco/<nombre>/preview.mp4`.

## [1.6.4] · 2026-12-16
### Arreglado
- **Animaciones en equipos con poca memoria:** el render de gráficos metía entera la fuente de emojis de Apple
  (183 MB) y en algunos Mac se quedaba sin memoria («JavaScript heap out of memory»). Los emojis se ven igual.

## [1.6.3] · 2026-12-16
### Arreglado
- Cambiar una animación del banco, usar tus stocks o comparar con tu guion fallaba en algunos equipos con
  «No module named 'numpy'». Ahora esos pasos usan el entorno de la skill, como todos los demás.

## [1.6.2] · 2026-12-16
### Arreglado
- **Windows:** la skill no encontraba Node (`npx`) y decía que faltaba HyperFrames aunque estuviera instalado. Las
  animaciones también se pintan ya en Windows.
- Si la toma empieza o acaba con voz, el corte ya no se para pensando que hay un empalme encima de la voz.

## [1.6.1] · 2026-12-16
### Arreglado
- **Instalación en Windows:** el primer paso («preparar el equipo») se cortaba con un error de caracteres en la
  consola de Windows. Ahora todos los mensajes salen bien.
- **Instalación en Mac con un Python muy nuevo:** si tenías instalado un Python recién salido (3.14 o 3.15), no se
  instalaban las librerías de transcripción. Ahora la skill usa un Python hasta 3.12 si lo tienes.
- Ya no se reparte un archivo interno del editor de animaciones que no hacía falta.

## [1.6.0] · 2026-12-16
### Nuevo
- **Tu banco propio de animaciones.** Si pides un cambio en una animación del banco («más lenta», «en verde», «sin
  el emoji»), Claude hace tu copia y la cambia. Se guarda en tu carpeta de marca (`00_mi-marca/banco/`), no se
  pierde al actualizar y Claude te la vuelve a ofrecer en los siguientes reels.
### Arreglado
- Un aviso de Python en los gráficos que en versiones nuevas de Python podía convertirse en error.

## [1.5.0] · 2026-12-16
### Nuevo
- **Edición básica sin stocks.** Al preguntarte cómo quieres editar tu vídeo ahora hay tres opciones: básica con
  tus stocks, básica sin stocks (solo tu cara a cámara, con cortes, color, subtítulos y música suave) o con
  animaciones. La básica sin stocks no te pide carpeta ni aprobación de stocks: va directo al máster.

## [1.4.0] · 2026-12-15
### Nuevo
- **¿Edición básica o con animaciones?** Al dejar tu vídeo, Claude te pregunta cómo quieres editarlo.
  La **básica** lleva cortes, color si hace falta, subtítulos, música suave y **stocks de tu propia carpeta**:
  Claude mira tus stocks una vez, elige los que encajan con lo que dices y los pone en bloques de 3 o más (cada uno
  de 3 s como máximo), con tu cara a cámara entre bloque y bloque. Antes de montar te enseña qué stock va en cada
  momento para que lo apruebes.
- La barra de progreso se abre en el navegador de Claude, al lado del chat.
### Mejoras
- Cámara: zoom out solo al empezar y al volver de una pantalla completa; en cada corte cambia el encuadre con los
  ojos a la misma altura.
- Los textos que no caben se encogen y quedan centrados de verdad.
- Pantalla dividida, mensajes y bandas más pequeños; tarjetas apiladas que entran en su palabra; esferas que entran
  una a una; partículas el doble de densas.
- El control de la cara revisa también las animaciones del banco.

## [1.3.0] · 2026-12-15
### Nuevo
- **Barra de progreso** en todo lo que hace esperar (preparar, transcribir, cortar, subtítulos, animaciones, montaje
  y controles): ves en qué paso va, el porcentaje y cuánto falta, más o menos. Aprende lo que tarda tu ordenador.
- **El guion antes de cortar:** Claude te enseña el guion que detecta en tu vídeo para que lo aceptes o lo corrijas.
  Si cambias algo, lo busca en el vídeo y te dice qué está, qué dice con otras palabras y qué no se dice. Si traes
  tu propio guion, hace lo mismo con él. Los cortes siguen el guion aprobado.
- **Enlaces que abren la carpeta** en cada archivo que Claude te entrega o menciona.

## [1.2.0] · 2026-12-15
### Nuevo
- **Preparar el material:** al empezar, Claude te pregunta dónde están tus vídeos y en qué carpeta trabajar (recuerda
  la última). Te enseña cómo quedarán las carpetas y el nombre de cada reel y, con tu sí, **copia** los vídeos (nunca
  los mueve ni los borra). Avisa si un vídeo es horizontal, muy corto o no tiene sonido.
- **Varios vídeos a la vez (lote):** cada etapa se hace para todos los reels y las revisiones llegan juntas, en un
  solo mensaje por etapa.
- **Solo te pide revisión cuando hace falta:** material, toma y gancho, corte, animaciones y máster final.
- **Antes de animar te enseña la lista** de animaciones y sonidos de cada reel (segundo, palabra y tipo: pantalla
  completa, bajo la persona o dividida) y espera tu sí. Lo que se monta es lo que apruebas.
- **Control de ortografía de los subtítulos** sin pararte: tildes, ¿? ¡!, mayúsculas, nombres y errores típicos de
  Whisper. Si tiene una duda real (cómo se escribe un nombre), te la pregunta junto con las animaciones. Los nombres
  que confirmes se guardan y se usan en los siguientes reels.

- **Revisión solo de cortes:** antes de subtítulos y animaciones, Claude te enseña solo los cortes y espera tu sí. Antes
  revisa él mismo que ninguna palabra quede cortada ni repetida.
- **Reglas nuevas de animación:** sin superponer animaciones, colocadas según tu cara, máximo 2 líneas, nada quieto,
  emojis en todas, sin repetir estilo, pantalla dividida a la mitad con una sola letra y sin oscurecer el vídeo. Claude
  para solo si una animación no tiene emoji, repite estilo o se solapa con otra.

### Arreglado
- **Vídeos del iPhone grabados en HDR** salían negros o con el color lavado. Ahora se pasan a color normal con un LUT
  (el de la skill o el tuyo, si lo pones en tu marca).
- Las animaciones del banco ya no oscurecen el vídeo con una capa negra.
- La pantalla dividida va exactamente a la mitad, con emojis y una sola tipografía.
- Las animaciones de un reel podían ir **0,1-0,4 s tarde** (y el panel de la pantalla dividida no se iba) cuando una
  animación empezaba en los primeros segundos.
- «este» en «este video» ya no se marca como muletilla.
- Los subtítulos aceptan «2-3» aunque Whisper lo oiga como dos palabras.
- El aviso de «salto de zoom» ya no salta con los zoom in normales.
- Las guías ya no usan nombres personales: son las reglas por defecto de la skill.

## [1.1.2] · 2026-12-15
### Mejorado
- Si instalaste la skill descargando el ZIP desde la web de GitHub (sin actualizaciones) y tienes GitHub conectado,
  Claude te ofrece pasarla a la versión que se actualiza sola.
- La guía de instalación con GitHub explica conectar tu cuenta (`gh auth login`) antes de pedirle nada a Claude.

## [1.1.1] · 2026-12-15
### Nuevo
- **Dos formas de instalar:** con un ZIP de la lección del curso (sin cuenta de GitHub; recibes las versiones grandes)
  o con GitHub (recibes cada mejora al momento). Claude instala y actualiza en las dos.
- El README pide **Google Chrome**, que necesitan las animaciones del banco.

## [1.1.0] · 2026-12-15
### Nuevo
- **28 animaciones del banco** listas para usar en tus reels (nuevo tipo `banco` en `plan.json`): ganchos con
  zoom y píxeles, tarjetas de cristal, barras y gráficos, cuadro de selección con cursor, tarjetas que se apilan,
  esfera con etiquetas, letra a letra con arco, búsqueda, dock, logo de partículas y más. Entran en su palabra, con tus
  textos y tus colores. Lista y ejemplos en `references/banco.md` (apartado 22).
- **Cámara con zoom out y zoom in alternos** con una curva muy marcada (sale rápido y frena largo: 1,25 → 1 en 24
  fotogramas), en cada corte y en las palabras clave.
- **Subtítulos siempre debajo del cuello**, también con el zoom más cerrado.
- `equipo.py --instalar` instala `puppeteer-core` (las animaciones del banco se pintan con Google Chrome).

## [1.0.0] · 2026-12-14
Primera versión para alumnos.

### Incluye
- **Modo guiado en 4 pasos**: 1 · Mi marca, 2 · Cortar, 3 · Animar, 4 · Revisar.
- **Mi marca**: colores, tipografía y estilo de subtítulos guardados en `Mis reels/00_mi-marca/marca.json`; cada
  corrección queda en `aprendizajes.md` y se aplica en los siguientes reels.
- **Cortar con FFmpeg + Whisper** (sin editor de vídeo): transcripción, se queda la última toma de cada frase, quita
  muletillas y silencios, propone el gancho, ajusta cada corte pegado a la voz real (1 fotograma de margen antes y 1
  después), y busca repeticiones escondidas transcribiendo cada trozo por separado.
- **Vista previa y lista de cortes numerada** con sus tiempos, para pedir ajustes en texto («corte 3: 2 fotogramas
  más antes»).
- **Animar**: subtítulos San Francisco blancos con sombra oscura al 40 % y la palabra clave en el color de marca;
  banco inicial de 21 animaciones HyperFrames (también pantallas completas: lienzo, cerebro,
  esferas, rueda, radar y calendario, y gancho con marco rojo); 6 efectos de sonido propios.
- **Revisar**: controles automáticos y checklist; máster vertical 1080×1920, 30 fps, −14 LUFS.
- **Actualizaciones**: al empezar, Claude avisa si hay una versión nueva; «Actualiza mi skill» la instala.
- Mac y Windows.
- **Bono**: `analizar-animacion` (se instala aparte).
