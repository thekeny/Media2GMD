LANGUAGES = ("ru", "en", "es")

_TRANSLATIONS = {
    "Язык": ("Language", "Idioma"),
    "Создать .gmd": ("Create .gmd", "Crear .gmd"),
    "Все поддерживаемые форматы": (
        "All supported formats", "Todos los formatos compatibles",
    ),
    "Изображения и анимации": (
        "Images and animations", "Imágenes y animaciones",
    ),
    "Видео": ("Videos", "Videos"),
    "Файл .gmd": (".gmd file", "Archivo .gmd"),
    "Рядом с исходным файлом": (
        "Next to the source file", "Junto al archivo de origen",
    ),
    "Обзор…": ("Browse…", "Examinar…"),
    "Лимит объектов": ("Object limit", "Límite de objetos"),
    "Ход конвертации": ("Conversion progress", "Progreso de la conversión"),
    "Расширенные настройки": ("Advanced settings", "Ajustes avanzados"),
    "Открыть папку": ("Open folder", "Abrir carpeta"),
    "Выбрать медиафайл": ("Select a media file", "Elegir archivo multimedia"),
    "Формат файла не поддерживается.": (
        "Unsupported file format.", "Formato de archivo incompatible.",
    ),
    "Файл не найден.": ("File not found.", "No se encontró el archivo."),
    "Сохранить уровень": ("Save level", "Guardar nivel"),
    "Остановить": ("Stop", "Detener"),
    "Остановка…": ("Stopping…", "Deteniendo…"),
    "Уровень сохранён": ("Level saved", "Nivel guardado"),
    "Создано файлов .gmd: {count}": (
        ".gmd files created: {count}", "Archivos .gmd creados: {count}",
    ),
    "Не удалось создать .gmd": (
        "Could not create .gmd", "No se pudo crear el archivo .gmd",
    ),
    "Остановлено. Записанные файлы сохранены.": (
        "Stopped. Completed files were kept.",
        "Conversión detenida. Se conservaron los archivos guardados.",
    ),
    "Перетащите файл сюда\nили нажмите, чтобы выбрать": (
        "Drop a file here\nor click to select one",
        "Arrastra un archivo aquí\no haz clic para elegirlo",
    ),
    "Готово": ("Done", "Listo"),
    "Качество": ("Quality", "Calidad"),
    "Объектов на кадр": ("Objects per frame", "Objetos por fotograma"),
    "Резерв объектов на кадр": (
        "Object reserve per frame", "Reserva de objetos por fotograma",
    ),
    "Больший резерв даёт меньше кадров и больше деталей.": (
        "A larger reserve means fewer frames with more detail.",
        "Una reserva mayor produce menos fotogramas con más detalle.",
    ),
    "Сетка по длинной стороне": (
        "Grid size on the long side", "Cuadrícula en el lado largo",
    ),
    "Цветов в палитре": ("Palette colors", "Colores de la paleta"),
    "Упрощение цветов": ("Color simplification", "Simplificación de colores"),
    "Чем выше порог, тем больше близких оттенков объединяется.": (
        "A higher threshold merges more similar shades.",
        "Un umbral mayor combina más tonos parecidos.",
    ),
    "Время": ("Timing", "Tiempo"),
    "Частота, кадр/с": ("Frame rate (fps)", "Frecuencia (FPS)"),
    "Авто": ("Auto", "Auto"),
    "0 — исходная частота. Авто для видео — до 10 кадр/с.": (
        "0 uses the source rate. Auto samples video at up to 10 fps.",
        "0 usa la frecuencia original. Auto toma hasta 10 FPS de un video.",
    ),
    "Начало, с": ("Start (s)", "Inicio (s)"),
    "Длительность, с": ("Duration (s)", "Duración (s)"),
    "До конца": ("Until the end", "Hasta el final"),
    "Длина части, с": ("Part length (s)", "Duración por parte (s)"),
    "Один уровень": ("One level", "Un solo nivel"),
    "Каждая часть станет отдельным уровнем.": (
        "Each part becomes a separate level.",
        "Cada parte se convierte en un nivel independiente.",
    ),
    "Кадров на уровень": ("Frames per level", "Fotogramas por nivel"),
    "Зациклить воспроизведение": ("Loop playback", "Repetir en bucle"),
    "Сцена": ("Scene", "Escena"),
    "Ширина, клеток": ("Width (blocks)", "Ancho (bloques)"),
    "Высота, клеток": ("Height (blocks)", "Alto (bloques)"),
    "Отступ снизу, клеток": (
        "Bottom margin (blocks)", "Margen inferior (bloques)",
    ),
    "Цвет фона (HEX)": ("Background color (HEX)", "Color de fondo (HEX)"),
    "Название уровня": ("Level name", "Nombre del nivel"),
    "Из имени файла": ("Use the file name", "Usar el nombre del archivo"),
    "Сохранить GIF": ("Save GIF", "Guardar GIF"),
    "Отчёт JSON": ("JSON report", "Informe JSON"),
    "Заменять файлы": ("Overwrite", "Sobrescribir"),
    "Чтение файла…": ("Reading file…", "Leyendo archivo…"),
    "Чтение · {seconds:.1f} с": (
        "Reading · {seconds:.1f} s", "Lectura · {seconds:.1f} s",
    ),
    "Часть {part} · кадр {frame} из {total}": (
        "Part {part} · frame {frame} of {total}",
        "Parte {part} · fotograma {frame} de {total}",
    ),
    "Сохранение результата…": ("Saving output…", "Guardando resultado…"),
    "Не найден исходный файл — {path}": (
        "Source file not found: {path}",
        "No se encontró el archivo de origen: {path}",
    ),
    "Выберите изображение, анимацию (GIF, WebP, APNG) или видео.": (
        "Select an image, animation (GIF, WebP, APNG), or video.",
        "Elige una imagen, una animación (GIF, WebP, APNG) o un video.",
    ),
    "Увеличьте лимит объектов или уменьшите число кадров.": (
        "Increase the object limit or reduce the number of frames.",
        "Aumenta el límite de objetos o reduce el número de fotogramas.",
    ),
    (
        "Размер кадра меняется внутри фрагмента. "
        "Разделите его по смене разрешения."
    ): (
        "Frame size changes within a part. Split it at the size change.",
        "Cambia el tamaño del fotograma dentro de una parte. "
        "Divide el archivo donde cambia la resolución.",
    ),
    "Нет кадров в выбранном диапазоне. Проверьте начало фрагмента.": (
        "No frames in the selected range. Check the start time.",
        "El intervalo no contiene fotogramas. Revisa el inicio.",
    ),
    "В файле нет видеодорожки.": (
        "The file has no video track.", "El archivo no tiene pista de video.",
    ),
    "{key} — допустимо от {minimum} до {maximum}.": (
        "{key} must be between {minimum} and {maximum}.",
        "{key} debe estar entre {minimum} y {maximum}.",
    ),
    "Длина части должна быть не меньше 0,1 с.": (
        "Each part must be at least 0.1 s long.",
        "Cada parte debe durar al menos 0,1 s.",
    ),
    "Цвет фона задаётся как #000000.": (
        "Enter the background color in #000000 format.",
        "Introduce el color de fondo con el formato #000000.",
    ),
    "Высота и нижний отступ вместе не должны превышать 9 клеток.": (
        "Height and bottom margin must add up to at most 9 blocks.",
        "La altura y el margen inferior deben sumar como máximo 9 bloques.",
    ),
    (
        "Результат совпадает с исходником — {name}. "
        "Укажите другое имя результата."
    ): (
        "The output would replace the source file {name}. "
        "Choose a different output name.",
        "El resultado reemplazaría el archivo de origen {name}. "
        "Elige otro nombre de salida.",
    ),
    "Лимит объектов превышен — {count} / {limit}.": (
        "Object limit exceeded: {count} / {limit}.",
        "Se superó el límite de objetos: {count} / {limit}.",
    ),
    "Непарные поля в строке GD.": (
        "Unpaired fields in the GD data.",
        "Campos sin pareja en los datos GD.",
    ),
    "Ошибка проверки количества объектов или режима GD.": (
        "Could not verify the object count or GD mode.",
        "No se pudo verificar el número de objetos o el modo de GD.",
    ),
}

_LANGUAGE_INDEX = {"en": 0, "es": 1}


def translate(message, *, language="ru", **values):
    if language in _LANGUAGE_INDEX and message in _TRANSLATIONS:
        message = _TRANSLATIONS[message][_LANGUAGE_INDEX[language]]
    return message.format(**values)
