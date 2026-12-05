# Informe académico en LaTeX

Esta plantilla es un punto de partida para el proyecto «Apunta y Descubre». La portada, los textos, la tabla y la bibliografía contienen ejemplos que deben reemplazarse y verificarse antes de su presentación.

## Compilar

Desde esta carpeta, ejecutá:

```sh
tectonic informe.tex
```

El resultado es `informe.pdf` en esta carpeta. Tectonic puede necesitar conexión a internet para descargar paquetes la primera vez. Si no está instalado, instalalo siguiendo su [documentación oficial](https://tectonic-typesetting.github.io/). No se incluyen credenciales ni datos privados en el informe de ejemplo.

El texto utiliza Arial de 11 puntos e interlineado 1,5; Arial debe estar instalada en el equipo que compile el informe. Estos ajustes no garantizan por sí solos el cumplimiento completo de las normas APA.

## Personalizar la portada

Editá `\institucion`, `\facultad` y `\titulo` al comienzo de `informe.tex` si corresponde. Completá las filas de integrantes y registros dentro de la portada. El escudo usado es `imagenes/escudo-transparente.png`; si falta se mostrará un marcador. La fecha de la portada está fijada en diciembre de 2026.

## Agregar capítulos

Creá un archivo como `capitulos/metodologia.tex` con `\chapter{Metodología}` y agregá `\input{capitulos/metodologia}` en `informe.tex`, antes de la bibliografía. El índice se genera automáticamente al compilar.

## Agregar imágenes

Guardá las imágenes en `imagenes/`. En `capitulos/desarrollo.tex` hay un ejemplo comentado con `\includegraphics`, `\caption` y `\label`: agregá el archivo correspondiente y quitá los `%` iniciales para usarlo. Citá la fuente y verificá el permiso de uso.

## Agregar tablas y referencias

Copiá la tabla de `capitulos/desarrollo.tex` y adaptá sus columnas, título y etiqueta. Usá una etiqueta distinta para cada tabla o figura y `\ref{etiqueta}` para referenciarla en el texto.

## Bibliografía

Las referencias actuales están escritas en la sección de bibliografía de `informe.tex` y se citan por autor y fecha en el texto. Al agregar una fuente, verificá sus datos y URL, incorporala en orden alfabético y añadí la cita correspondiente. Revisá el formato con las indicaciones APA que exija la institución. El archivo `bibliografia.bib` no se utiliza actualmente.
