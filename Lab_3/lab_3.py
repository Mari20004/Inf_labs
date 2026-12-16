"""Лабораторная работа №3, вариант 89: стиральная машина и алгоритм Маркова.

Требуется Python 3.8 или новее. Сторонние библиотеки не нужны.
Запуск: python lab_3.py
Проверки: python lab_3.py --test
Свое число: python lab_3.py --binary 110
"""

# Фудин Георгий, группа 6372

import argparse
import platform
import statistics
import sys
import time
import unittest


# Для каждого состояния перечислены ВСЕ допустимые события.
# Повторный старт во время работы игнорируется.
# Ошибка блокирует машину до внешнего ремонта (создания нового объекта).
TRANSITIONS = {
    "Ожидание": {"старт": "Замачивание", "таймер": "Ожидание", "ошибка": "Ошибка"},
    "Замачивание": {"старт": "Замачивание", "таймер": "Стирка", "ошибка": "Ошибка"},
    "Стирка": {"старт": "Стирка", "таймер": "Полоскание", "ошибка": "Ошибка"},
    "Полоскание": {"старт": "Полоскание", "таймер": "Отжим", "ошибка": "Ошибка"},
    "Отжим": {"старт": "Отжим", "таймер": "Завершено", "ошибка": "Ошибка"},
    "Завершено": {"старт": "Замачивание", "таймер": "Завершено", "ошибка": "Ошибка"},
    "Ошибка": {"старт": "Ошибка", "таймер": "Ошибка", "ошибка": "Ошибка"},
}

# Выходы описывают команды для режима, а не физическое исполнение стирки.
OUTPUTS = {
    "Ожидание": "Ожидать запуска",
    "Замачивание": "Выполнять замачивание",
    "Стирка": "Выполнять стирку",
    "Полоскание": "Выполнять полоскание",
    "Отжим": "Выполнять отжим",
    "Завершено": "Остановить механизмы; показать завершение",
    "Ошибка": "Остановить механизмы; показать ошибку",
}

# Таблица Мили содержит пары (следующее состояние, выход на переходе).
# Для выбранной модели выход перехода совпадает с режимом назначения.
MEALY_TABLE = {}
for state, row in TRANSITIONS.items():
    MEALY_TABLE[state] = {}
    for event, next_state in row.items():
        MEALY_TABLE[state][event] = (next_state, OUTPUTS[next_state])


class MooreMachine:
    """Автомат Мура: выход определяется только текущим состоянием."""

    def __init__(self):
        self.state = "Ожидание"

    def process(self, event):
        # При неизвестном событии словарь вызывает KeyError до смены состояния.
        self.state = TRANSITIONS[self.state][event]

    def get_output(self):
        return OUTPUTS[self.state]


class MealyMachine:
    """Автомат Мили: выход выбирается по старому состоянию и событию."""

    def __init__(self):
        self.state = "Ожидание"

    def process(self, event):
        next_state, action = MEALY_TABLE[self.state][event]
        self.state = next_state
        return action


# Порядок правил существенен. После ОДНОЙ замены поиск начинается с правила 1.
# Пустая правая часть означает удаление символа.
MARKOV_RULES = (("|0", "0||"), ("1", "0|"), ("0", ""))


def binary_to_unary(binary, trace=False):
    """Нормальный алгоритм Маркова: двоичная запись -> строка палочек.

    Выбирается первое применимое правило и самое левое его вхождение.
    Остановка: ни одно правило не применимо. Точка результата не нужна.
    Ограничение входа защищает демонстрацию от чрезмерно длинного вывода.
    """
    if not binary or any(symbol not in "01" for symbol in binary):
        raise ValueError("Нужна непустая строка только из символов 0 и 1.")
    if len(binary) > 10:
        raise ValueError("Для демонстрации допускается не более 10 двоичных цифр.")

    word = binary
    steps = 0
    while True:
        for number, (left, right) in enumerate(MARKOV_RULES, 1):
            if left in word:
                new_word = word.replace(left, right, 1)
                steps += 1
                if trace:
                    print("  {}: правило {}: {} -> {}".format(
                        steps, number, word or "ε", new_word or "ε"))
                word = new_word
                break
        else:
            # else относится к for: ни одно правило не сработало.
            return word, steps


def run_demo():
    """Одинаковые события для двух автоматов; вывод после каждого события."""
    events = ["таймер", "старт", "старт", "таймер", "таймер", "таймер",
              "таймер", "таймер", "старт", "ошибка", "старт"]
    moore = MooreMachine()
    mealy = MealyMachine()
    print("\nДЕМОНСТРАЦИЯ СТИРАЛЬНОЙ МАШИНЫ")
    print("Начальное состояние:", moore.state)
    print("Начальный выход Мура:", moore.get_output())
    for event in events:
        old_state = moore.state
        moore.process(event)
        moore_output = moore.get_output()
        mealy_output = mealy.process(event)
        if moore.state != mealy.state or moore_output != mealy_output:
            raise RuntimeError("Результаты автоматов разошлись.")
        print("  {} + {} -> {} | {}".format(
            old_state, event, moore.state, moore_output))
    print("После каждого события состояния и выходы совпали.")


def benchmark(repeats=10000, rounds=9, batches=20):
    """Сравниваем переход И получение выхода; печать в замер не входит."""
    # Полный цикл заканчивается в 'Завершено'; следующий старт запускает его снова.
    # Ошибка не включена, чтобы вся нагрузка не состояла из петель в 'Ошибке'.
    cycle = ("старт", "таймер", "таймер", "таймер", "таймер")
    events = cycle * repeats  # 10 000 циклов = 50 000 одинаковых для обеих моделей событий.
    samples = {"moore": [], "mealy": []}

    def measure_moore():
        machine = MooreMachine()  # Создание не включаем в замер.
        start = time.perf_counter()
        for _ in range(batches):
            for event in events:
                machine.process(event)
                machine.get_output()
        return (time.perf_counter() - start) / batches

    def measure_mealy():
        machine = MealyMachine()
        start = time.perf_counter()
        for _ in range(batches):
            for event in events:
                machine.process(event)
        return (time.perf_counter() - start) / batches

    # Прогреваем обе функции и чередуем порядок замеров.
    measure_moore()
    measure_mealy()
    for round_number in range(rounds):
        order = ("moore", "mealy") if round_number % 2 == 0 else ("mealy", "moore")
        for name in order:
            duration = measure_moore() if name == "moore" else measure_mealy()
            samples[name].append(duration)
    return {
        "events": len(events),
        "rounds": rounds,
        "batches": batches,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "moore_ms": statistics.median(samples["moore"]) * 1000,
        "mealy_ms": statistics.median(samples["mealy"]) * 1000,
        "moore_samples_ms": [value * 1000 for value in samples["moore"]],
        "mealy_samples_ms": [value * 1000 for value in samples["mealy"]],
    }


class LabTests(unittest.TestCase):
    """Проверки модели, реакции на события и правил Маркова."""

    def test_complete_table(self):
        self.assertEqual(len(TRANSITIONS), 7)
        for row in TRANSITIONS.values():
            self.assertEqual(set(row), {"старт", "таймер", "ошибка"})
            self.assertTrue(set(row.values()) <= set(TRANSITIONS))

    def test_full_cycle_and_restart(self):
        for cls in (MooreMachine, MealyMachine):
            machine = cls()
            self.assertEqual(machine.state, "Ожидание")
            for event, expected in zip(
                ["старт", "таймер", "таймер", "таймер", "таймер", "старт"],
                ["Замачивание", "Стирка", "Полоскание", "Отжим", "Завершено", "Замачивание"],
            ):
                machine.process(event)
                self.assertEqual(machine.state, expected)

    def test_ignored_inputs(self):
        for cls in (MooreMachine, MealyMachine):
            machine = cls()
            machine.process("таймер")
            self.assertEqual(machine.state, "Ожидание")
            machine.process("старт")
            for expected in ["Замачивание", "Стирка", "Полоскание", "Отжим"]:
                machine.process("старт")
                self.assertEqual(machine.state, expected)
                machine.process("таймер")
            machine.process("таймер")
            self.assertEqual(machine.state, "Завершено")

    def test_fault_from_every_state(self):
        for cls in (MooreMachine, MealyMachine):
            for state in TRANSITIONS:
                machine = cls()
                machine.state = state
                machine.process("ошибка")
                self.assertEqual(machine.state, "Ошибка")
                for event in ("старт", "таймер", "ошибка"):
                    machine.process(event)
                    self.assertEqual(machine.state, "Ошибка")

    def test_same_outputs_for_every_transition(self):
        for state, row in TRANSITIONS.items():
            for event in row:
                moore = MooreMachine()
                mealy = MealyMachine()
                moore.state = mealy.state = state
                moore.process(event)
                action = mealy.process(event)
                self.assertEqual(moore.state, mealy.state)
                self.assertEqual(moore.get_output(), action)

    def test_unknown_event(self):
        for cls in (MooreMachine, MealyMachine):
            machine = cls()
            with self.assertRaises(KeyError):
                machine.process("пауза")
            self.assertEqual(machine.state, "Ожидание")

    def test_markov_values_including_leading_zeros(self):
        # Независимый эталон нужен только в тестах, алгоритм не вызывает int().
        for value in range(128):
            for binary in (format(value, "b"), "00" + format(value, "b")):
                unary, _ = binary_to_unary(binary)
                self.assertEqual(unary, "|" * value)
        # Границы разрешенной длины: 10 цифр, значения 0 и 1023.
        for binary, expected in (("0" * 10, 0), ("1" * 10, 1023)):
            unary, _ = binary_to_unary(binary)
            self.assertEqual(unary, "|" * expected)

    def test_markov_leftmost_and_rule_priority(self):
        result, steps = binary_to_unary("101")
        self.assertEqual(result, "|||||")
        self.assertEqual(steps, 8)

    def test_markov_invalid_input(self):
        for binary in ("", "102", "abc", " 10", "1" * 11):
            with self.assertRaises(ValueError):
                binary_to_unary(binary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Запустить проверки")
    parser.add_argument("--binary", default="101", help="Число для алгоритма Маркова")
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
        return

    try:
        # Проверяем аргумент до запуска демонстрации и замеров.
        binary_to_unary(args.binary)
    except ValueError as error:
        parser.error(str(error))

    run_demo()
    result = benchmark()
    print("\nСРАВНЕНИЕ ВРЕМЕНИ")
    print("Python:", result["python"])
    print("Система:", result["platform"])
    print("Событий:", result["events"], "Повторов замера:", result["rounds"])
    print("В каждом замере проходов:", result["batches"], "; время приведено к одному проходу.")
    print("Мура: {:.3f} мс (медиана)".format(result["moore_ms"]))
    print("Мили: {:.3f} мс (медиана)".format(result["mealy_ms"]))
    if result["moore_ms"] < result["mealy_ms"]:
        print("В этом запуске быстрее реализация Мура.")
    elif result["mealy_ms"] < result["moore_ms"]:
        print("В этом запуске быстрее реализация Мили.")
    else:
        print("В этом запуске времена совпали.")
    print("Разница зависит от кода и компьютера. Обе модели работают за O(n).")
    print("В этой модели по 7 состояний; Мура не обязан иметь больше состояний.")

    print("\nНОРМАЛЬНЫЙ АЛГОРИТМ МАРКОВА:", args.binary)
    unary, steps = binary_to_unary(args.binary, trace=True)
    print("Результат:", unary or "ε (пустая строка)")
    print("Число палочек:", len(unary), "Число подстановок:", steps)


if __name__ == "__main__":
    main()
