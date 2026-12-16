# Paso 1 · Mi marca (una sola vez, y cada vez que algo cambie)

## 1. Preguntar (en un solo mensaje) y guardar
Lo que ya esté dicho no se pregunta. Crea `Mis reels/00_mi-marca/marca.json` copiando `{SKILL}/marca/base.json` y
cambiando solo lo que la persona responda:

| Pregunta | Dónde va en marca.json | Por defecto |
|---|---|---|
| Nombre de la marca o del negocio | `nombre` | — |
| Color de marca (HEX, o «el azul de mi logo»: pide el logo y saca el color) | `colores.principal` y `colores.acento` | amarillo `#F5C53A` |
| Fondo de las tarjetas (oscuro o claro) | `colores.cristal` | casi negro `#0D0B08` |
| Tipografía | `fuente.principal` | San Francisco (SF Pro Display); si no está, Inter |
| Subtítulos: posición y palabras por golpe | `subtitulos.posicion` (`tercio_inferior` o `bajo_cara`), `subtitulos.palabras_por_golpe` | tercio inferior, 2-4 palabras |
| Palabra clave en mayúsculas | `subtitulos.mayusculas_clave` | sí |
| Muletillas que SÍ son su estilo («¿vale?», «mira») | `muletillas_que_quedan` | ninguna |
| Ritmo de la cámara | `camara.perfil`: `tranquilo` o `dinamico` | `dinamico` |
| Movimiento de las animaciones | `movimiento.estilo`: `suave` o `rapido` | `suave` |
| Música de fondo | `musica`: `no` o la ruta de su pista | `no` |
| Algo que nunca o siempre quiera | `reglas_propias` (lista de frases) | ninguna |

Fijo en todos los alumnos: subtítulos **blancos con sombra oscura al 40 % y la palabra clave en el color de acento**.
Si quiere otro color de texto, se cambia `colores.texto`, pero recomiéndale el blanco.

Si la persona da un color de su logo, pídele el archivo, guárdalo en `00_mi-marca/logos/` y saca el color dominante
(mira la imagen con Read y confírmalo con ella).

## 2. Crear las carpetas
```
Mis reels/00_mi-marca/logos/   Mis reels/01_crudos/   Mis reels/02_reels/   Mis reels/03_finales/
```

## 3. Archivo de correcciones
Crea `00_mi-marca/aprendizajes.md`:
```
# Mis correcciones
Cada cosa que pedí cambiar, con fecha. Claude la lee antes de cada reel y la aplica siempre.

## Vocabulario
Nombres y palabras que se escriben así (van siempre en --vocab al transcribir y en el control de ortografía):
<su nombre>, <su marca>
```
Pregunta en el punto 1 cómo se escriben su nombre, su marca y los términos que usa a menudo, y ponlos en
**Vocabulario**. Cada nombre que confirme o corrija más adelante se añade ahí.
**Cada vez** que la persona pida un cambio que valga para los siguientes reels («la palabra clave más grande», «no
quites los "mira"», «más margen en los cortes»), añade una línea con la fecha y, si es de marca, cámbialo también en
`marca.json`. Ejemplo:
```
- 2026-12-14 · Cortes: me comía el inicio de las frases → cortes.antes_fotogramas = 3.
```

## 4. Muestra
Si ya tiene un vídeo, ofrece editar uno de prueba (pasos 2 → 3 → 4) para ver la marca en acción. Lo que comente va a
`aprendizajes.md`.

**Siguiente:** paso 2 · Cortar.
