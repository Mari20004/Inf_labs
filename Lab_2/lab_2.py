# Лабораторная работа №2. Обработка изображений в иерархической файловой системе
# Студент: Фудин Георгий, группа 6372, вариант 89
# Задание №1 (вариант 6): Пространственная фильтрация: Свёртка
# Задание №2 (вариант 5): Баланс белого: Метод «Серого мира»

import os                          # модуль для работы с путями к файлам и папкам
from datetime import datetime      # чтобы узнать текущие дату и время для журнала
from PIL import Image, ImageFilter, ImageStat   # библиотека Pillow для работы с картинками


# ---------- 1. Пути к папкам ----------
# Папка, в которой лежит эта программа
base = os.path.dirname(os.path.abspath(__file__))

input_folder = os.path.join(base, "Lab2_Media", "data", "input")
output_folder = os.path.join(base, "Lab2_Media", "data", "output")
log_file = os.path.join(base, "Lab2_Media", "logs", "history.txt")

filter_name = "Серый мир + Свёртка"


# ---------- 2. Функция для баланса белого ----------
# Делает таблицу из 256 чисел: для каждой яркости 0..255 - новая яркость.
# k - во сколько раз усилить (или ослабить) канал.
def make_table(k):
    table = []
    for i in range(256):
        new_value = int(i * k)
        if new_value > 255:        # яркость не может быть больше 255
            new_value = 255
        table.append(new_value)
    return table


# ---------- 3. Ввод имени файла ----------
try:
    file_name = input("Введите имя файла (например, image1.jpg или image2.png): ")
except EOFError:
    # Пользователь нажал Ctrl+Z (Windows) или Ctrl+D (Linux) - "конец файла", имени нет
    file_name = ""

file_name = file_name.strip()      # убираем случайные пробелы по краям

path = os.path.join(input_folder, file_name)   # Lab2_Media/data/input/<имя_файла>


# ---------- 4. Открытие и обработка файла ----------
status = ""

try:
    # Если имя не ввели, путь указывал бы на саму папку input, а не на файл.
    # raise - сами "выбрасываем" ошибку, и программа сразу переходит в except FileNotFoundError
    if file_name == "":
        raise FileNotFoundError

    # Открываем файл в режиме "r+b" (чтение и запись, двоичный режим).
    # Если у файла стоит "Только чтение", ОС не даст так его открыть
    # и появится ошибка PermissionError.
    with open(path, "r+b") as f:
        img = Image.open(f)
        img = img.convert("RGB")   # приводим к обычному цветному виду (3 канала: R, G, B)

        # Задание 2: баланс белого методом "Серого мира".
        # Считаем среднюю яркость каждого канала (красного, зелёного, синего).
        stat = ImageStat.Stat(img)
        mean_r = stat.mean[0]
        mean_g = stat.mean[1]
        mean_b = stat.mean[2]

        # "Серый мир": в среднем картинка должна быть серой,
        # то есть средние трёх каналов должны быть равны.
        gray = (mean_r + mean_g + mean_b) / 3

        # Если какой-то канал совсем пустой (среднее = 0), делить на него нельзя,
        # поэтому в этом случае баланс белого пропускаем
        if mean_r > 0 and mean_g > 0 and mean_b > 0:
            # Делим картинку на три канала и подгоняем каждый к среднему серому
            r, g, b = img.split()
            r = r.point(make_table(gray / mean_r))
            g = g.point(make_table(gray / mean_g))
            b = b.point(make_table(gray / mean_b))
            img = Image.merge("RGB", (r, g, b))

        # Задание 1: свёртка с ядром 3x3.
        # Каждый пиксель заменяется суммой: он сам и 8 его соседей, умноженные на числа из ядра.
        # Это ядро повышает резкость: центр берём с весом 5, четырёх соседей - с весом -1.
        kernel = [0, -1, 0,
                  -1, 5, -1,
                  0, -1, 0]
        img = img.filter(ImageFilter.Kernel((3, 3), kernel))

        # Сохраняем результат в папку output
        result_path = os.path.join(output_folder, "result.jpg")
        img.save(result_path)

    print("Готово! Результат сохранён в Lab2_Media/data/output/result.jpg")
    status = "Успешно"

except PermissionError:
    print("Ошибка: Нет прав на чтение файла " + file_name + ". Обратитесь к администратору")
    status = "Ошибка доступа"

except FileNotFoundError:
    print("Ошибка: Файл не найден")
    status = "Файл не найден"

except Exception:
    # Любая другая ошибка (например, файл - не картинка). Программа не падает.
    print("Ошибка: Не удалось обработать файл " + file_name)
    status = "Ошибка обработки"


# ---------- 5. Запись в журнал ----------
now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")

line = "[" + now + "] Файл: " + file_name + " | Фильтр: " + filter_name + " | Статус: " + status + "\n"

# Режим "a" - дописываем в конец файла, старые записи не стираются
with open(log_file, "a", encoding="UTF-8") as log:
    log.write(line)

print("Запись добавлена в журнал logs/history.txt")
