# Конфигурационное управление, домашняя работа, вариант 16

Инструмент командной строки, который переводит текст на учебном
конфигурационном языке в YAML. Текст читается из стандартного ввода,
результат записывается в файл, путь к которому задаётся ключом `-o`.
Разбор сделан на [Lark](https://github.com/lark-parser/lark) (LALR),
синтаксические ошибки выводятся с номером строки и позицией.

## Язык

| Конструкция | Синтаксис |
|---|---|
| Число | `\d*\.\d+`, например `3.14`, `.5` |
| Имя | `[A-Z]+`, например `PORT` |
| Массив | `(list значение значение ...)`, элементы через пробел |
| Словарь | `{ ИМЯ => значение, ИМЯ => значение, ... }` |
| Константа | `var ИМЯ := значение;` |
| Сложение | `[+ a b]` |
| Длина | `[len x]`, `x` это массив или словарь |

Значения: числа, массивы, словари и константные выражения. Файл состоит
из нуля или более объявлений констант и ровно одного итогового значения,
оно и попадает в YAML.

Константное выражение вычисляется при трансляции. Имя константы можно
писать только внутри `[+ ...]` и `[len ...]`, отдельной записи вида `[имя]`
в варианте нет. Константа должна быть объявлена раньше, чем используется.
Целых и отрицательных чисел, строк и комментариев в варианте нет, поэтому
их тоже нет в языке.

Ошибками считаются: повторное объявление константы, неизвестная константа,
повторяющийся ключ словаря, сложение не чисел, `len` от числа и любое
нарушение синтаксиса. При ошибке код возврата 1, сообщение идёт в stderr,
выходной файл не создаётся.

## Установка и запуск

Нужен Python 3.10 или новее.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Запуск:

```bash
python3 src/main.py -o result.yaml < examples/network.yaml.src
```

То же через скрипты и Makefile:

```bash
./run.sh examples/warehouse.yaml.src result.yaml   # Linux/macOS
run.bat examples\warehouse.yaml.src result.yaml    # Windows
make run INPUT=examples/warehouse.yaml.src OUTPUT=result.yaml
```

Без аргументов скрипты берут `examples/network.yaml.src` и пишут в
`result.yaml`.

## Тесты

```bash
python3 -m unittest discover -s tests -v
# или
make test
```

Тесты в `tests/test_config_parser.py` покрывают числа, массивы, словари,
константы, выражения, вложенность и ошибки. В `tests/test_cli.py` проверены
ключ `-o`, коды возврата и оба примера из `examples/`.

## Структура проекта

```
src/config_parser.py   грамматика, вычисление констант, вывод YAML
src/main.py            командная строка
tests/                 тесты
examples/              примеры конфигураций
```

Основные функции и классы `config_parser.py`:

- `parse_and_convert(source)` разбирает текст, вычисляет константы и
  возвращает строку YAML;
- `Evaluator` обходит дерево разбора, хранит таблицу констант и считает
  `[+ a b]` и `[len x]`;
- `ConfigurationError` исключение для всех ошибок входного текста.

В `main.py` функция `main()` читает stdin, вызывает `parse_and_convert`
и пишет файл, `build_parser()` описывает ключ `-o/--output`.

## Примеры

Конфигурация сервиса (`examples/network.yaml.src`):

```
var BASEPORT := 8000.0;
var WORKERS := 4.0;
var REPLICAS := (list 10.1 10.2 10.3);

{
    SERVICE => {
        PORT => [+ BASEPORT 80.0],
        THREADS => [+ WORKERS WORKERS],
        REPLICACOUNT => [len REPLICAS]
    },
    LIMITS => {
        CONNECTIONS => [+ 100.0 50.0],
        TIMEOUT => 30.5
    },
    ALLOWED => (list 192.168 10.0)
}
```

Результат:

```yaml
SERVICE:
  PORT: 8080.0
  THREADS: 8.0
  REPLICACOUNT: 3
LIMITS:
  CONNECTIONS: 150.0
  TIMEOUT: 30.5
ALLOWED:
- 192.168
- 10.0
```

Описание склада (`examples/warehouse.yaml.src`):

```
var AISLES := (list 1.0 2.0 3.0 4.0);
var PALLETCAPACITY := 500.0;

{
    WAREHOUSE => {
        CODE => 1001.0,
        AISLECOUNT => [len AISLES]
    },
    INVENTORY => {
        MAXSTOCK => [+ PALLETCAPACITY 250.0],
        ZONES => (list
            { CAPACITY => 100.0, FREE => 40.5 }
            { CAPACITY => 200.0, FREE => 75.0 }
        )
    }
}
```

Результат:

```yaml
WAREHOUSE:
  CODE: 1001.0
  AISLECOUNT: 4
INVENTORY:
  MAXSTOCK: 750.0
  ZONES:
  - CAPACITY: 100.0
    FREE: 40.5
  - CAPACITY: 200.0
    FREE: 75.0
```

Пример ошибки:

```
$ echo '{ X => }' | python3 src/main.py -o out.yaml
Ошибка: Синтаксическая ошибка в строке 1, позиция 8.
{ X => }
       ^
```
