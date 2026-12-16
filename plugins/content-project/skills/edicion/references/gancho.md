# Gancho · cómo elegir los primeros 2 segundos

El reel ya está grabado: el gancho se construye **con lo que ya se dijo** y con lo que se pone en pantalla.
Nunca se inventa una frase que no está en la toma ni un dato que la persona no dijo.

## 1. Busca candidatas en la transcripción
Lee `trabajo/palabras.json` (o las frases de `cortes.json` que se quedan) y marca las frases que:
- **nombran un dolor o un error** de quien mira («y ahora tienes otro trabajo: supervisarlo»);
- **hablan de tú** a quien mira;
- **prometen un resultado concreto** que el vídeo cumple después;
- **son una pregunta** o **un contraste** («el problema no lo tiene el editor»);
- **se entienden solas**, sin la frase de antes.

## 2. Elige una de estas tres salidas
| Salida | Cuándo | Qué haces |
|---|---|---|
| A · Se queda como está | La primera frase ya cumple 2+ puntos de arriba | Nada en los cortes; solo el texto de pantalla |
| B · Frase al principio | Hay una frase mucho más fuerte más adelante, completa y que se entiende sola | En `cortes.json`, mueve ese bloque al principio (los bloques se montan en el orden del archivo) y quítalo de su sitio: **nunca se dice dos veces**. Vuelve a cortar; tiene que pasar `revisar_cortes.py` |
| C · Pregunta en pantalla | La primera frase es floja pero el tema es claro | Un `titular` en el segundo 0 que plantea la pregunta del vídeo, con palabras de la propia toma |

Si la persona no ha dicho «no me preguntes», enséñale las 2-3 opciones en un solo mensaje, con la recomendada primero.

## 3. Texto de pantalla del gancho
- Máximo 6 palabras. Una palabra en `[acento]`.
- Tiene que poder leerse en el tiempo que está (mínimo 1,5 s; si no da tiempo, más corto).
- Va en un `titular` con `"en"` = la primera palabra del reel: entra en el fotograma 0.
- Opcional: `"etiqueta"` (2-3 palabras, para quién es: «Agencias y marcas»).
- Movimiento desde el fotograma 0: el titular entra palabra a palabra, la cámara empieza un poco más cerca y se asienta.

## 4. Apúntalo
En `proyecto.json → decisiones`: qué salida elegiste y por qué, y el título del post (va a `textos.txt`).
