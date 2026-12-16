# Media2GMD

[English](../README.md) · [Русский](ru.md) · **Español**

Media2GMD convierte imágenes, animaciones y videos en niveles locales de Geometry Dash 2.2 que puedes importar con GDShare. Los archivos se procesan en tu equipo. La pista de audio original se omite.

- **Imágenes** — PNG, JPG, JPEG, BMP y WebP.
- **Animaciones** — GIF, APNG y WebP animado.
- **Videos** — MP4, M4V, MOV, AVI, WebM, MKV, TS, MPEG, MPG, FLV, WMV, M2TS y OGV. La decodificación depende de los códecs compatibles con PyAV.

Los niveles contienen rectángulos de colores y un activador Options que oculta a los jugadores. El suelo (G y G2) es negro, la línea del suelo (Line) es blanca y el nivel usa la pista Stereo Madness. Los niveles animados usan los activadores Toggle y Spawn.

## Inicio rápido en Windows

1. Haz doble clic en **Media2GMD.cmd**. Si faltan dependencias, sigue los pasos de instalación de Python que aparecen más abajo.
2. Arrastra una imagen, una animación o un video al selector de archivos, o haz clic en él para elegir un archivo.
3. Usa **RU / EN / ES** en la esquina superior derecha para elegir el idioma de la interfaz. La aplicación recuerda tu elección. Ajusta el límite de objetos si hace falta. Encontrarás las demás opciones en **Ajustes avanzados**.
4. Haz clic en **Crear .gmd**. De forma predeterminada, el nivel se guarda junto al archivo original con el sufijo `_GD`. Para elegir otra ubicación, haz clic en **Examinar…**.
5. Importa el archivo `.gmd` con GDShare y pulsa Play. En el editor, los fotogramas se ven superpuestos. Durante la partida, los activadores cambian el fotograma visible.

Para exportar un GIF junto al nivel, marca **GIF** debajo de la ruta de salida. El GIF redondea la duración de cada fotograma a centésimas de segundo. Marca **Informe JSON** para guardar el número de objetos y la duración de los fotogramas. Si divides el contenido, cada parte tiene sus propios archivos. La ventana muestra la primera parte si está activada la exportación de GIF.

Si el nombre de salida ya está ocupado, el programa añade el primer número disponible antes de la extensión, como en `Art (1).gmd` o `Art (2).gmd`. Si están activados, el GIF y el JSON usan el mismo nombre numerado con su propia extensión. Para reemplazar archivos existentes, marca **Sobrescribir** debajo de la ruta de salida.

## Ajustes

| Ajuste | Efecto |
|---|---|
| Objetos por nivel | Límite estricto de 60 a 500 000 objetos por archivo `.gmd`, incluidos los rectángulos y los activadores. El rendimiento en el juego puede variar. |
| Máximo por fotograma | Límite estricto de rectángulos por fotograma. |
| Reserva de detalle por fotograma | Orienta la selección de fotogramas. Auméntala para conservar más detalle o redúcela para que los fotogramas cambien con más frecuencia. Un fotograma de color uniforme puede necesitar menos objetos. |
| Cuadrícula | Usa entre 16 y 256 muestras en el lado más largo del lienzo. Las zonas de color uniforme se combinan. |
| Colores y simplificación | Usa una paleta compartida de 2 a 256 colores por parte. Un umbral de simplificación más alto elimina diferencias sutiles de color. |
| Frecuencia de fotogramas | El modo automático conserva los intervalos de GIF, APNG y WebP y toma hasta 10 fotogramas por segundo de un video. Usa 0 para mantener la frecuencia original o fija un límite de hasta 60 FPS. |
| Inicio y duración | Se indican en segundos. Usa una duración de 0 para convertir hasta el final del archivo. |
| Duración de cada parte | Usa 0 para exportar un solo `.gmd`. Un valor positivo crea niveles que se pueden jugar por separado, con los sufijos `_001`, `_002` y siguientes. |
| Fotogramas por nivel | De 1 a 500, con 240 de forma predeterminada. Si el límite de objetos es bajo, se reduce el número de fotogramas conservando la duración total. Si queda un solo fotograma, la imagen es estática. |
| Bucle | Desactívalo para que la animación se detenga en el último fotograma. |
| Tamaño y margen inferior | El lienzo predeterminado mide 4 × 4 casillas y tiene un margen inferior de 1,1 casillas. Se conservan las proporciones. La altura y el margen pueden sumar hasta 9 casillas. En pantallas estrechas pueden quedar fuera de la vista los bordes de las imágenes anchas. |
| Fondo | Usa seis dígitos hexadecimales. Las imágenes transparentes se componen sobre ese color. La textura del fondo de Geometry Dash puede verse distinta a la del GIF. |
| Nombre del nivel | Hasta 20 caracteres entre letras ASCII, números, espacios, guiones y guiones bajos. Los nombres de archivo admiten caracteres cirílicos. |

**Para una animación corta**, empieza con 6500 objetos y la frecuencia automática. Si el juego se ralentiza o vuelve al menú, baja el límite de objetos y acorta las partes.

**Para un video largo**, un minuto a 10 FPS da 600 fotogramas. Con un límite de 6500 objetos, prueba con partes de 5 a 10 segundos, aumenta el límite o reduce la frecuencia. El informe indica cuántas muestras se tomaron antes de combinar fotogramas y cuántos quedaron en el nivel. Los fotogramas consecutivos idénticos se combinan. La compresión suele apreciarse más en textos y caras.

En el editor, el grupo 900 contiene la imagen. Los grupos de fotogramas empiezan en 11 y los grupos que controlan los cambios empiezan en 1001. Si copias la imagen a otro proyecto, comprueba si hay conflictos de grupos o colores.

## Ejecutar con Python

Usa Python 3.11 o 3.12 de 64 bits. Para instalar las dependencias en un entorno virtual, ejecuta estos comandos desde la carpeta del proyecto.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Media2GMD.cmd
```

Los siguientes comandos requieren que `python` tenga las dependencias instaladas. En Windows, también puedes pasar los mismos argumentos a `.\Media2GMD.cmd`.

```powershell
python main.py
python main.py "picture.png" -o "Art.gmd" --width 6 --height 4
python main.py "lottie.gif" -o "Lottie.gmd" --objects 6500 --width 4 --height 4
python main.py "video.mp4" -o "Clip.gmd" --start 2 --duration 6 --fps 10 --objects 14000 --width 8 --height 5
python main.py "long.mp4" --split 10 --max-frames 120 --per-frame 600 --objects 16000 --fps 10
python main.py --help
```

Usa `--once` para dejar visible el último fotograma, `--preview` para exportar un GIF, `--report` para guardar un informe JSON y `--overwrite` para reemplazar los archivos existentes. Si cancelas una conversión, las partes ya guardadas quedan en el disco.
