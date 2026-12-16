# Banco · 21 animaciones + 28 del banco

Todas salen de `pasos/graficos.py` con los colores, la tipografía y el movimiento de `marca.json`. Se escriben en
`trabajo/plan.json` → `"graficos": [ … ]`. Campos comunes:
- `"id"`: nombre corto y único · `"tipo"`: uno de abajo · `"en"`: palabra de la voz que la dispara (como suena en
  `palabras.json`; `"n": 2` = la 2.ª vez que se dice).
- `"dura"` (segundos) o `"hasta"` (palabra antes de la que se va). Si no, la duración del tipo.
- `[corchetes]` = color de acento · `"sonido"`: cambia o quita (`"no"`) el efecto · `"riser": true` antes de un dato.
- `"emojis": [{"e": "🚀", "x": 760, "y": 1150, "tam": 120, "en": "<palabra>"}]` (opcional en cualquiera).
Iconos: check, cruz, flecha, reloj, ojo, mensaje, engranaje, usuario, play, estrella, rayo, alerta, equipo.

## Letras, sobre la persona

**1 · Titular de gancho** — frase grande palabra a palabra desde el fotograma 0. Efecto: golpe.
```json
{"id": "gancho", "tipo": "titular", "en": "<primera palabra>", "texto": "¿Ahora [supervisas] a tu equipo?", "etiqueta": "Para coaches", "dura": 2.0}
```
**2 · Frase con resaltador** — barra de color que barre detrás de la palabra clave.
```json
{"id": "g1", "tipo": "frase", "en": "gastan", "texto": "Lo gastan en [lo que importa]", "marca": "resaltador"}
```
**3 · Frase con círculo** — óvalo dibujado a mano alrededor de la palabra.
```json
{"id": "g2", "tipo": "frase", "en": "clientes", "texto": "Más [clientes] sin anuncios", "marca": "circulo"}
```
**4 · Frase con tachado o corrección** — tacha lo que NO hay que hacer; con `"correccion"` escribe debajo la buena.
```json
{"id": "g3", "tipo": "frase", "en": "trabajo", "texto": "[Más trabajo]", "marca": "correccion", "sub": "menos trabajo"}
```
(`"marca": "subrayado"` y `"tachar"` también existen; `"entrada": "juntar"` cambia la entrada.)

**5 · Gancho con impacto (marco rojo)** — `frase` con `"titulo"` (1 línea encima de la cabeza) e `"impacto"`: en esa
palabra la marca se pone roja, los bordes laten en rojo, golpe de zoom y temblor; `"elementos": "monedas"` opcional.
Para ganchos con mucho estímulo: 1 por reel, en el primer tramo.
```json
{"id": "gancho", "tipo": "frase", "en": "No", "titulo": "¿Editas con [IA]?", "texto": "Si no estás dispuesto a [supervisar]", "marca": "circulo", "hasta": "Yo", "impacto": {"en": "supervisar", "rojo": true, "temblor": true, "zoom": 0.08}}
```

**6 · Palabra destacada** — una pastilla con icono y la palabra. Efecto: pop.
```json
{"id": "g4", "tipo": "palabra", "en": "proceso", "texto": "Proceso", "icono": "engranaje"}
```
**7 · Cifra** — número grande que cuenta. Efecto: pop (con `"riser": true`, subida antes).
```json
{"id": "g5", "tipo": "cifra", "en": "horas", "valor": 10, "prefijo": "+", "sufijo": " h", "texto": "a la semana"}
```

## Cuadros e iconos, en la mitad de abajo

**8 · Lista o pasos** — cada paso se marca cuando se dice. Efecto: whoosh + click.
```json
{"id": "g6", "tipo": "lista", "en": "tres", "texto": "Tu día", "items": [{"texto": "Grabar", "en": "grabo"}, {"texto": "Editar", "en": "edito"}, {"texto": "Publicar", "en": "publico"}]}
```
**9 · Pastillas** — etiquetas que se apilan al decirlas.
```json
{"id": "g7", "tipo": "pastillas", "en": "necesitas", "etiqueta": "Necesitas", "items": [{"texto": "Constancia", "en": "constancia"}, {"texto": "Un método", "en": "método"}]}
```
**10 · Tarjeta con icono** — título y subtítulo en un cristal de color. `"lado"`: `izq` o `der`.
```json
{"id": "g8", "tipo": "tarjeta", "en": "supervisarlo", "texto": "Supervisar", "sub": "otro trabajo más", "icono": "ojo", "lado": "izq"}
```
**11 · Tarjeta que crece** — nace de una línea fina y se posa.
```json
{"id": "g9", "tipo": "crece", "en": "secreto", "etiqueta": "El secreto", "texto": "Hablar de [tu cliente]"}
```
**12 · Selección con cursor** — caja punteada que dibuja un cursor y escribe el texto. Efecto: click.
```json
{"id": "g10", "tipo": "seleccion", "en": "palabra", "etiqueta": "La clave", "texto": "Constancia"}
```

**13 · Calendario que gira** — un disco entra girando y se posa bajo la cara; dentro, un número que cuenta y días
que se encienden. Para cifras de volumen o de tiempo.
```json
{"id": "volumen", "tipo": "calendario", "en": "necesita", "arriba": "necesita editar", "texto": "reels al mes", "cuenta": [{"valor": 60, "en": "60"}, {"valor": 100, "en": "100"}, {"valor": "100+", "en": "más"}], "abajo": "la cosa [cambia]", "abajo_en": "la", "hasta": "Ahí"}
```

## Pantalla dividida y pantalla completa

**14 · Pantalla dividida «checks»** — la persona baja a la mitad de abajo y arriba se marcan casillas.
(`"estilo": "fichas"` = etiquetas unidas por «+»; `"estilo": "prompt"` = caja de mensaje que se escribe sola desde
`"texto_en"` y se envía en `"enviar_en"`.) Varias `dividida` seguidas comparten panel.
```json
{"id": "g11", "tipo": "dividida", "estilo": "checks", "en": "necesitas", "arriba": "Lo que necesitas", "items": [{"texto": "Un guion", "en": "guion"}, {"texto": "Luz", "en": "luz"}]}
```
**15 · Escena a pantalla completa** — tapa a la persona en un corte. `"fondo"`: `papel` (claro, cuadriculado) o
`noche` (oscuro con brillo). Con `"icono"` o con `"items"` (barras que crecen al decir cada una).
**`texto` muy corto: 1-2 palabras de 10 letras como mucho** (va enorme y en mayúsculas; una palabra larga se sale
de la pantalla). Mira el `snapshot` antes de renderizar.
```json
{"id": "g12", "tipo": "escena", "fondo": "papel", "en": "error", "arriba": "El error número 1", "texto": "No tener [método]", "abajo": "y se nota", "abajo_en": "nota", "icono": "alerta"}
```

**16 · Lienzo** — pantalla completa en papel oscuro: un cursor dibuja una caja y escribe, aparece un objeto (emoji)
con su título y una banda de color barre en diagonal.
```json
{"id": "flujo", "tipo": "lienzo", "en": "Yo", "etiqueta": "Yo uso", "texto": "Claude", "texto_en": "Claude", "objeto": "🎬", "objeto_titulo": "para editar", "objeto_en": "editar", "banda": "Mis [videos]", "banda_en": "videos", "hasta": "Y"}
```
**17 · Cerebro** — disco con un emoji del que salen otros emojis en órbita y textos que salen de máscaras.
```json
{"id": "criterio", "tipo": "escena", "fondo": "noche", "cerebro": "🧠", "orbitan": ["✂️", "🎬", "🎚️", "👀"], "en": "Porque", "arriba": "Aunque la [IA] sea buena", "texto": "El [criterio]", "texto_en": "criterio", "abajo": "es [tu] responsabilidad", "abajo_en": "responsabilidad", "hasta": "Tienes"}
```
**18 · Esfera destacada** — la cámara avanza entre esferas y se ilumina la tuya, con el texto dentro.
```json
{"id": "interno", "tipo": "escena", "esferas": true, "en": "Un", "texto": "Un editor interno", "texto_en": "interno", "arriba": "puede ser", "abajo": "suficiente", "abajo_en": "suficiente", "hasta": "Pero"}
```
**19 · Rueda de esferas** — una rueda que gira y enciende cada esfera al decirla, sobre una base.
```json
{"id": "costes", "tipo": "escena", "rueda": true, "en": "También", "arriba": "También tienes que considerar", "base": "Su sueldo", "items": [{"texto": "El equipo", "en": "equipo"}, {"texto": "Las vacaciones", "en": "vacaciones"}], "hasta": "Ahora"}
```
**20 · Radar** — ondas que salen de un icono y pastillas que aparecen alrededor al decir cada una.
```json
{"id": "tiene", "tipo": "escena", "radar": true, "en": "que", "arriba": "que ya tenga", "items": [{"texto": "Editores", "en": "editores"}, {"texto": "Procesos", "en": "procesos"}], "hasta": "Si"}
```
Las pantallas completas entran y salen tapando un corte, y pueden durar 3-5 s si cubren toda la idea. Como mucho 1-2
por reel.

## Cierre

**21 · Llamada a la acción** — botón con cursor (`cta`) o barra de mensaje que se escribe sola (`mensaje`), hasta el
final. Efecto: ding. Solo si la persona la dice en la toma.
```json
{"id": "cierre", "tipo": "cta", "en": "escríbeme", "texto": "Escríbeme", "sub": "la palabra GUÍA"}
{"id": "cierre", "tipo": "mensaje", "en": "escríbeme", "texto": "GUÍA", "sub": "y te la mando"}
```

## 22 · Animaciones del banco (tipo `banco`) · 28 animaciones más

Animaciones ya hechas que están en la carpeta `banco/` de la skill. Entran en su palabra, con tus textos y los colores
de tu marca; se pintan aparte con Chrome (fondo transparente) y van encima del vídeo. Mientras se ven, se ocultan los
subtítulos. Ves cada una en `banco/<nombre>/preview.mp4` (o su `poster.jpg`).
```json
{"id": "gancho", "tipo": "banco", "anim": "gancho_titulo-pixeles-zoom_01", "en": "<palabra>", "textos": {"CRITERIO": "CONSTANCIA", "IA": "método"}}
```
- `"textos"`: cada texto de la animación (tal como se ve en su vista previa) → el tuyo. Lo que no cambies, se queda.
- Opcionales: `"n"` (la 2.ª vez que se dice…), `"dura"` (segundos), `"velocidad"` (1 = normal), `"sonido"` (`"no"` lo
  quita), `"colores_marca": false` (deja los colores originales), `"subs": true` (no oculta los subtítulos).
- Igual que las demás: ninguna puede tapar la cara. Las de pantalla completa cuentan en la mezcla de formatos del reel (3-4 completas, ver `references/3-animar.md`).
- Necesita Google Chrome y `puppeteer-core` (lo instala `python3 pasos/equipo.py --instalar`).

**Ganchos**
- `gancho_texto-enmascarado_01` — Texto enmascarado (3.02 s). Una barra cruza y descubre cada línea del gancho («PERDIENDO», «10 HORAS»).
- `gancho_titulo-pixeles-zoom_01` — Título con zoom y revelado de píxeles (3.0 s). Entrada con golpe de zoom y desenfoque; palabras pequeñas a los lados, una línea cae y la palabra clave aparece entre bloques de píxeles; debajo entran miniaturas y una frase palabra a palabra.

**Texto en movimiento**
- `texto-cinetico_letras-elasticas_01` — Letras elásticas (1.4 s). Letras que se estiran y se asientan con un rebote elástico.
- `texto-cinetico_texto-a-diseno_01` — Texto → diseño (2.43 s). Una frase grande se encoge y se convierte en el título de una tarjeta de semana.
- `texto-cinetico_letra-a-letra-arco_01` — Palabra letra a letra con arco (3.0 s). Palabras pequeñas entran una a una y la palabra grande se escribe letra a letra con desenfoque; sale deshaciéndose y entra la siguiente con un arco dibujado a mano y un subrayado.

**Palabra destacada**
- `palabra-destacada_disco-y-trazo_01` — Disco y trazo a lápiz (5.0 s · pantalla completa). Fondo claro con luz de ventana que se mueve; un disco nace de un punto, se pasa un 13 % y se asienta despacio con un emoji dentro; etiqueta arriba, dos palabras (sans + serif) y un trazo a lápiz que rodea la segunda; ondas que se dibujan abajo.
- `palabra-destacada_cuadro-seleccion-cursor_01` — Cuadro de selección con cursor (3.2 s). Réplica DLB del movimiento de Grace Studio57 (cuadro punteado que arrastra un cursor). Medido: arrastre 0,50 s y 0,60 s (cubic-bezier ajustado, <1 % de diferencia); el cursor se acerca 0,27 s; segunda palabra 0,77 s después.

**Números y datos**
- `numero-dato_milestone-particulas_01` — Milestone de partículas (3.02 s). Miles de partículas forman una cifra grande («10 h») con una línea y etiqueta que aparecen debajo.
- `numero-dato_grafico-barras-morph_01` — Gráfico de barras que se funde (4.48 s). 15 barras crecen una a una y se funden en un solo bloque con el total.
- `numero-dato_panel-zoom_01` — Panel con zoom (4.48 s). Panel de 4 datos que cuentan y la cámara hace zoom al importante mientras el resto se desenfoca.
- `numero-dato_barras-comparadas_01` — Dos barras que se comparan (2.6 s). Réplica DLB del movimiento de Motiondesigners2D 02 (dos barras que crecen a la vez). Medido: las dos crecen 1,64 s con cubic-bezier(0.42,0.23,0.63,0.87), la segunda a la mitad de altura.
- `numero-dato_barras-tendencia_01` — Barras con tendencia y etiquetas (3.4 s). Réplica DLB del movimiento de fahiskalikavu (4 barras escalonadas, línea de tendencia y etiquetas en cuadro punteado). Medido: cada barra 0,50 s ≈ sine.inOut, desfase 0,04–0,07 s; etiquetas cada 0,75 s.

**Listas y pasos**
- `lista-pasos_caminos-que-fluyen_01` — Caminos que fluyen (2.6 s). Un círculo de origen alimenta varios destinos con líneas que fluyen con puntos.
- `lista-pasos_tarjetas-apiladas_01` — Tarjetas apiladas (2.6 s). Cada palabra entra como una tarjeta que empuja a la anterior hacia atrás.
- `lista-pasos_tarjeta-colgada-lista_01` — Tarjeta colgada con lista (3.0 s). Réplica DLB del movimiento de Motiondesigners2D 01 (tarjeta clavada que crece y lista que aparece). Referencia: la tarjeta entra pequeña (0,16 s), salta con un corte y se acerca despacio; cada fila 0,20 s, una cada 0,60 s.

**Tarjetas e imagen**
- `tarjeta-imagen_vidrio-enfoque_01` — Enfoque de vidrio (2.43 s). Tarjeta de vidrio esmerilado y una lente que enfoca un dato mientras el resto se oscurece.
- `tarjeta-imagen_collage-vox_01` — Collage estilo Vox (2.9 s). Papel rasgado con trama de puntos, recorte en blanco y negro, hora y sello rojo, animado «a dos».
- `tarjeta-imagen_revelado-foto_01` — Revelado de foto (1.87 s). Un bloque amarillo y luego la foto entra con un barrido, con la marca debajo.
- `tarjeta-imagen_miniaturas-emojis_01` — Miniaturas con emojis que se apilan (2.4 s). Tres tarjetas con un emoji o elemento dentro se apilan a la izquierda: la primera crece desde pequeña y las otras caen desde muy cerca, desenfocadas, encima de la anterior.
- `tarjeta-imagen_cristal-precio-valor_01` — Tarjeta de cristal: de precio a valor (4.2 s). Una tarjeta de cristal cae con desenfoque; un trazo la rodea, unos bloques «escriben» y sale la idea con una ✕; luego se encoge en un botón con cursor y la idea cambia a la buena con un anillo.

**Interfaz y apps**
- `interfaz_pestanas-a-paneles_01` — Pestañas → paneles (2.95 s). Comparación con pestañas que se convierten en paneles («Editando tú» vs «Con DLB»).
- `interfaz_busqueda-resultados_01` — Búsqueda → resultados (2.9 s). Se escribe una búsqueda, salen resultados y aparece un aviso rojo.
- `interfaz_cambio-perspectiva-3d_01` — Cambio de perspectiva 3D (2.95 s). Una tarjeta plana se abre en 3D en capas (Corte, Subtítulos, Gráficos, Sonido y color).
- `interfaz_dock-magnetico_01` — Dock magnético (1.4 s). Barra de iconos tipo Mac donde cada icono crece al pasar.

**Llamada a la acción**
- `cta_boton-a-chat_01` — Botón → chat (2.85 s). Un cursor pulsa «Escríbeme» y el botón se abre en una conversación.
- `cta_tarjeta-a-app_01` — Tarjeta → app de mensajes (2.85 s). Una tarjeta pequeña «Escríbeme» se abre en una app de mensajes completa.

**Logo y cierre**
- `logo_logo-de-particulas_01` — Logo de partículas (1.87 s). Partículas que se juntan y forman el logo «DLB».

**Pantalla completa**
- `escena_esfera-etiquetas-orbita_01` — Esfera con etiquetas alrededor (3.6 s · pantalla completa). Escena completa: frase arriba con palabra en cursiva, una esfera con textura dentro de un anillo que brilla, y etiquetas que saltan alrededor una tras otra; destello en negativo y salida con barrido.

## Más animaciones
El banco crece con las actualizaciones de la skill (mira `CHANGELOG.md`). Para replicar el movimiento de una animación
de referencia está el bono `analizar-animacion`.

**Ajustes de cualquier animación del banco en `plan.json`** (desde 2026-12-15):
- `"escala": 0.8` → más pequeña (se escala desde el centro del vídeo); `"y": -160` → sube 160 px (positivo, baja).
  Úsalo para dejarla a la altura de los subtítulos normales y lejos de la cara.
- `"pasos_en": ["excelentes", "cambiaron", "negocio"]` → cada elemento (p. ej. cada tarjeta apilada) entra en su palabra
  (regla 16). Lo entienden las animaciones que leen `window.BANCO_PASOS` (por ahora, `lista-pasos_tarjetas-apiladas_01`).
- `"textos"` cambia también los textos escritos dentro del código (p. ej. la cifra que forman las partículas).
- **Cara libre también con el banco:** `controles.py` ya revisa las capas del banco (con su `escala` y su `y`) contra la cara,
  con el zoom de cada momento. Ojo con las tarjetas apiladas: las anteriores asoman ~110 px **por encima** de la actual,
  así que deja ese hueco bajo la barbilla (con el zoom más cerrado) al elegir `y`.
