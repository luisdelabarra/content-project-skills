# Paso 2 · Cortar

Objetivo: de la toma cruda a un corte limpio, con la última toma de cada frase, sin silencios ni muletillas, y cada
corte ajustado al silencio real del audio con unos fotogramas de margen. La persona ve una vista previa y una lista de
cortes numerada, y pide los ajustes en texto.

`{SKILL}` = la carpeta de la skill. Comandos con `python3` (Windows: `py`).

## 0. Preparar el material (antes de todo, también para un lote)
1. **Pregunta, en un solo mensaje**, dónde están los vídeos crudos y en qué carpeta quiere trabajar. Por defecto,
   `~/Mis reels`. Si ya trabajó antes, propón la última carpeta usada: `python3 "{SKILL}/pasos/material.py" --config`
   (se guarda fuera de la skill, en `~/.edicion-reels-cp/config.json`). Acepta una carpeta o varios vídeos a la vez.
2. **Revisa los vídeos y propón la estructura** (no copia nada):
```
python3 "{SKILL}/pasos/material.py" --origen "<carpeta o vídeos>" --destino "<Mis reels>"
```
   Enséñale en un solo mensaje el árbol que imprime, con el nombre de cada reel (`AAAAMMDD_tema-corto`; si aún no se
   sabe el tema, el provisional `AAAAMMDD_<nombre del vídeo>`, que se renombra después de transcribir) y los avisos:
   vídeos horizontales, muy cortos o sin sonido (sale con 3 si hay alguno). Si sabe el tema de algún vídeo, ponlo
   ya con `--nombres "IMG_4479.MOV=20261214_tres-errores"`.
3. **Espera su sí («material aprobado»).** Con el sí, repite con `--copiar`: COPIA los crudos a `01_crudos/` (nunca
   mueve ni borra los originales), crea `02_reels/<reel>/proyecto.json` para cada vídeo con el mismo `lote` y guarda
   la carpeta para la próxima vez. Si falta la marca (`00_mi-marca/`), haz antes el paso 1 o usa la base y avisa.

Con varios vídeos, cada etapa se hace para **todos los reels del lote** y la revisión se enseña junta (ver «Modo lote»
en SKILL.md).

## 1. Preparar la toma
1. Trabaja situado en `02_reels/<reel>/`. Lee `../../00_mi-marca/aprendizajes.md` (sus correcciones y su
   **vocabulario**: nombres y palabras que Whisper escribe mal, que van siempre en `--vocab`).
2. Prepara la toma (si hay varias tomas del mismo reel, pásalas todas en orden):
```
python3 "{SKILL}/pasos/preparar.py" --tomas "../../01_crudos/<vídeo>" --trabajo trabajo --marca ../../00_mi-marca/marca.json
```
**Mira `trabajo/hojas/encuadre.jpg`**: si la cara se corta o sobra techo, repite con `--aire` (0,12-0,22); si la toma
ya viene con buen color, `--color no`.

## 2. Transcribir y proponer
```
python3 "{SKILL}/pasos/transcribir.py" --audio trabajo/audio16k.wav --salida trabajo/palabras-literal.json --literal --vocab "<su nombre, su marca y su vocabulario de aprendizajes.md>"
python3 "{SKILL}/pasos/proponer_cortes.py" --trabajo trabajo --marca ../../00_mi-marca/marca.json
```
**Si el reel tiene nombre provisional**, ahora que sabes de qué habla, renómbralo (antes de que tenga un final):
`python3 "{SKILL}/pasos/material.py" --destino "<Mis reels>" --renombrar <provisional> AAAAMMDD_tema-corto`, y sigue
dentro de la carpeta nueva. Díselo en el mensaje de guion y gancho.
Si la persona **trajo su guion**, guárdalo en `trabajo/guion-aprobado.txt` (una frase por línea) y salta al punto
«El guion» de abajo con `--comparar`.

Revisa la lista que propone (`✕` = se quita y por qué) con estas reglas y corrige `"quedar"` en `trabajo/cortes.json`:
- **Frases repetidas: se queda la ÚLTIMA toma completa.** Los arranques fallidos desaparecen del todo.
- **Nunca pegues una palabra de un intento anterior a la última toma**, aunque complete la frase. Si la última toma
  empieza a mitad de frase, se queda así.
- **Repetición reformulada** (las mismas palabras clave dos veces seguidas, primero como afirmación y luego como
  pregunta, o en otro orden): se queda solo la última versión.
- Muletillas («eh», «este», «o sea», «mmm»): fuera, salvo las de `muletillas_que_quedan`. «o sea» (dos palabras) no
  lo marca el script: quítalo con `quitar_inicio` / `quitar_final` (número de palabras que sobran) o partiendo el bloque.
- Errores, tartamudeos y lo que no es del vídeo (hablar con quien graba, ruidos): fuera.
- **No** quites repeticiones a propósito («tu primer vídeo… tu segundo vídeo…»).
- Inicio: nunca un saludo. Final: cerrar en la llamada a la acción, sin despedidas largas.

**El guion (antes de cortar):** con la propuesta revisada, saca el guion que detectas:
```
python3 "{SKILL}/pasos/guion.py" --trabajo trabajo --mostrar
```
Enséñaselo a la persona (frase por frase, numerado) en el mensaje de guion y gancho, y pídele que lo acepte o lo
corrija. Si corrige algo, guarda su versión en `trabajo/guion-aprobado.txt` y búscala en el vídeo:
```
python3 "{SKILL}/pasos/guion.py" --trabajo trabajo --comparar trabajo/guion-aprobado.txt --aplicar
```
- `✓` está en el vídeo · `~` está, pero dice otras palabras (dile cuáles: el vídeo no se puede cambiar, o se queda lo
  que dice o se quita esa frase) · `✕` **no se dice en el vídeo**: díselo claramente (no se puede inventar).
- `--aplicar` deja en `cortes.json` solo los bloques de las frases del guion (la toma que dice justo el guion, y entre
  tomas iguales la última). Después sigue con el corte.

## 3. El gancho
Sigue `references/gancho.md` (salida A, B o C, texto de pantalla de máx. 6 palabras y título del post).
**Enséñale a la persona, en un solo mensaje, el guion detectado, qué toma se queda de cada frase repetida y las 2-3
opciones de gancho, con la recomendada primero (en un lote, todos los reels en ese mismo mensaje). Espera su sí
(«guion y gancho»).** Apunta lo elegido en `proyecto.json → decisiones`.

## 4. Cortar (vista previa)
```
python3 "{SKILL}/pasos/cortar.py" --trabajo trabajo --marca ../../00_mi-marca/marca.json
```
Cada frase se ajusta a la **voz real** (energía del audio, no los tiempos de Whisper): las respiraciones y los
silencios se van, las pausas entre frases quedan en 0,30 s como mucho, y cada corte va **pegado a la voz, con 1 fotograma
de margen antes y 1 después** (`marca.json → cortes`). Las «s» finales se dejan sonar enteras. Cada empalme lleva un
fundido de audio de milisegundos para que no haya chasquidos. El último plano deja 0,4 s de aire.

Deja `trabajo/cortado.mp4` (la vista previa) y `trabajo/lista-cortes.md` (cada corte numerado: segundo en la vista
previa, segundo en la toma original, cuánto se quita y qué se quitó).

## 5. Controles (antes de enseñar nada)
```
python3 "{SKILL}/pasos/transcribir.py" --audio trabajo/cortado16k.wav --salida trabajo/palabras.json --vocab "<…>"
python3 "{SKILL}/pasos/transcribir.py" --audio trabajo/cortado16k.wav --salida trabajo/palabras-cortado-literal.json --literal --vocab "<…>"
python3 "{SKILL}/pasos/revisar_cortes.py" --trabajo trabajo
python3 "{SKILL}/pasos/espectros.py" --trabajo trabajo
python3 "{SKILL}/pasos/islas.py" --trabajo trabajo --preparar
python3 "{SKILL}/pasos/transcribir.py" --audio trabajo/islas.wav --salida trabajo/palabras-islas.json --literal --vocab "<…>"
python3 "{SKILL}/pasos/islas.py" --trabajo trabajo --revisar
```
- **No puedes oír: mira los empalmes.** Abre `trabajo/hojas/empalmes.jpg` con Read: dibuja cada corte y marca en rojo
  los sospechosos (voz en el corte, chasquido o «s» recortada, frases pegadas sin respiro, pausa larga). Una palabra
  partida se ve como una mancha de voz cortada en seco por la línea. Si está bien, `--aceptar <segundos>`.
- **Repeticiones escondidas (obligatorio):** Whisper mezcla dos intentos seguidos en una frase que parece normal.
  `islas.py` transcribe cada trozo por separado y para si un trozo empieza igual que otro posterior, es una palabra
  suelta que se repite o repite 4 palabras de un trozo cercano. Si dudas entre quitar y dejar un fragmento entre
  intentos, **quítalo**.
- `revisar_cortes.py` para si hay una palabra cortada, una repetición, una muletilla o una pausa larga. Un error de
  Whisper («compresamos» por «conversamos») se comprueba y se acepta con `--aceptar <segundo>`.
- Tras cada arreglo en `cortes.json`, vuelve al punto 4.

## 6. Ronda de revisión SOLO de cortes (parada obligatoria)
Es una ronda aparte: aquí no se habla de subtítulos, animaciones ni sonido. **No escribas `frases.txt` ni `plan.json`
hasta que la persona diga «corte aprobado».** Aunque los controles salgan limpios, esta parada no se salta nunca: los
controles no oyen todo.

Antes de enseñarlo, revisa tú cada empalme escuchando lo que queda a cada lado (transcribe ese trozo solo si dudas):
- **ninguna palabra cortada**: la última palabra antes de cada corte termina entera («artificial», no «artifi-»);
- **ninguna palabra o frase doble** a los dos lados de un corte («yo, yo uso», «así que, así que sígueme»): suele ser
  una toma repetida escondida dentro de un bloque; quédate con la última y entera;
- **ninguna frase a medias** que se quedó de un intento anterior.
Lo que no puedas resolver tú va como duda en el mensaje, con su segundo.

Da a la persona, en un solo mensaje:
1. La ruta de `trabajo/cortado.mp4` para que lo vea (y que lo escuche con cascos en los cortes marcados).
2. La tabla de `trabajo/lista-cortes.md`.
3. Las dudas: frases ambiguas, tomas parecidas, audio con problemas.
4. Cómo pedir cambios, con ejemplos: «En el corte 3 se come la primera sílaba», «En el corte 5 sobra aire», «Vuelve a
   poner la frase del corte 7», «Todos los cortes van muy pegados».

Cómo aplicas lo que pide:

| Pide | Haces |
|---|---|
| «Corte N: se come el inicio» / «sobra aire al final» | `trabajo/ajustes.json` → `{"N": {"antes": 2}}` o `{"N": {"despues": -2}}` (fotogramas: + añade, − quita) |
| «Todos van muy pegados / sueltos» | `marca.json → cortes.antes_fotogramas` / `despues_fotogramas` (y apúntalo en `aprendizajes.md`) |
| «Vuelve a poner / quita esta frase» | `"quedar"` en `cortes.json` |
| «Las pausas son muy largas» | `marca.json → cortes.pausa` (0,2-0,4 s) |
| «Otra toma de esa frase» | `"quedar"` de los bloques de esa frase en `cortes.json` |

Después repite desde el punto 4 (cortar) y los controles. La numeración de los cortes puede cambiar: vuelve a dar la
lista. Lo que valga para los siguientes reels va a `aprendizajes.md`.

En un lote, enseña los cortes de todos los reels en un solo mensaje (un apartado por reel) y aplica los ajustes de
cada uno.

Si pide cambios, aplícalos y vuelve a enseñar **solo los cortes** (otra ronda), hasta el sí.

**Etapa 1 cerrada cuando la persona dice «corte aprobado»** (en un lote, de cada reel). Apúntalo en
`proyecto.json → etapa: "corte aprobado"`. Después, paso 3 · Animar (empieza por los subtítulos, sin parada).

## Si el vídeo ya viene cortado
Si la persona trae un vídeo que ya cortó en otro programa y solo quiere animarlo: `preparar.py` con `--aire 0` si ya
está en vertical, `cortar.py --entero` (no corta nada), las dos transcripciones y `revisar_cortes.py`. Después, paso 3.
