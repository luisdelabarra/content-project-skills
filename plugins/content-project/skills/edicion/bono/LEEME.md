# Bono · analizar-animacion

Skill aparte del curso: mide una animación de referencia (un clip de 2-5 s de un reel que te guste) fotograma a
fotograma, saca su curva de movimiento y la replica en HyperFrames con tus colores y tu tipografía. Solo se copia el
movimiento: nunca gráficos, logos, música ni textos de otros creadores.

## Instalar
Copia la carpeta `analizar-animacion` (la de aquí dentro) a tu carpeta de skills, o pídeselo a Claude Code:
> Copia la carpeta bono/analizar-animacion de mi skill edicion a mi carpeta de skills y prepara lo que necesita.

- Mac: `cp -R ~/.claude/skills/edicion-reels-alumnos/bono/analizar-animacion ~/.claude/skills/`
- Windows (PowerShell): `Copy-Item -Recurse "$env:USERPROFILE\.claude\skills\edicion\bono\analizar-animacion" "$env:USERPROFILE\.claude\skills\"`

Tiene que quedar `.claude/skills/analizar-animacion/SKILL.md`. Cuando actualices la skill principal, vuelve a copiarla
para tener la última versión del bono.

## Usar
«Replica esta animación de referencia: <archivo>. Descripción: <qué pasa>.» Claude mide, replica, compara hasta que
coincida y la guarda en tu banco personal (`Mis reels/00_mi-marca/animaciones/`).

Misma licencia que la skill principal (ver `LICENSE`).
