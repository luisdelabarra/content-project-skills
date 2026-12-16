# Estilos de movimiento

Medido fotograma a fotograma en reels de referencia de motion graphics. **Solo se copia el movimiento**: nunca
imágenes, logos, textos ni música de otros creadores.

## La curva «SUAVE»
Las entradas arrancan rápido y frenan largo, sin rebote: `SUAVE = cubic-bezier(0.22, 1, 0.36, 1)` (tipo ease-out
quint). Las salidas aceleran al final (`power3.in`). Así el elemento parece **posarse**, no «llegar». En
`graficos.py` es la constante JS `SUAVE`; en HTML a mano usa `ease: SUAVE` (copia la función `bz` del `index.html`
generado). Nada de rebotes (`back.out`, `elastic`) en el estilo suave.

## Reglas de tiempo
| Qué | Duración | Curva |
|---|---|---|
| Entrada de un bloque (tarjeta, lista, CTA) | 0,6-0,7 s | SUAVE + desenfoque 10 px → 0 |
| Palabra a palabra (titular, frase) | 0,5-0,55 s cada una, desfase 0,07 s | SUAVE + desenfoque 10-12 px |
| Resaltador (barra detrás de la palabra) | 0,45 s, de izquierda a derecha | SUAVE, tras la última palabra (+0,12 s) |
| Trazo a mano (círculo, subrayado, tachado) | 0,45-0,6 s | SUAVE sobre `stroke-dashoffset` |
| Contador de cifra | 1,2 s | SUAVE |
| Salida | 0,2-0,24 s | `power2.in` + desenfoque 6 px (rápida: no compite con lo siguiente) |
| Deriva (todo el gráfico mientras está) | toda su vida | escala 1 → 1,03, lineal |

La deriva es un acercamiento lento: nada está quieto del todo. Además, cada animación flota y se mueve un poco
(«wiggle») todo el tiempo.

En los reels de cara a cámara: **una idea fuerte por gráfico**, bajo la cara, y como mucho 1-2 marcas a mano por reel.

## Estilo en tu marca (`marca.json → movimiento`)
```json
"movimiento": {"estilo": "suave", "deriva": 0.03}
```
- `"suave"` (por defecto): todo lo de arriba.
- `"rapido"`: entradas cortas (0,26-0,34 s, `power3.out`) con rebote y sin deriva, para un ritmo más nervioso.
- `"deriva": 0` quita el acercamiento lento. `"velocidad": 0.8` hace la flotación un 20 % más lenta.
