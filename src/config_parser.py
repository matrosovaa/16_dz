"""Parser and evaluator for the variant 16 configuration language.

The text is parsed with Lark (LALR). Constants are evaluated while the parse
tree is transformed, and the final value is dumped as YAML text.
"""
from __future__ import annotations

from typing import Any

import yaml
from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError

ERROR_CONTEXT_SPAN = 35

GRAMMAR = r"""
    start: declaration* value

    declaration: "var" NAME ":=" value ";"

    ?value: NUMBER                 -> number
          | array
          | dictionary
          | expression

    array: "(" "list" value* ")"

    dictionary: "{" [pair ("," pair)*] "}"
    pair: NAME "=>" value

    ?expression: "[" "+" expr expr "]"  -> add
               | "[" "len" expr "]"     -> length

    ?expr: NUMBER       -> number
         | NAME         -> reference
         | array
         | dictionary
         | expression

    NAME: /[A-Z]+/
    NUMBER: /\d*\.\d+/

    %import common.WS
    %ignore WS
"""

_PARSER = Lark(GRAMMAR, parser="lalr", start="start")


class ConfigurationError(Exception):
    """Raised for invalid source text or invalid constant expressions."""


def _require_number(value: Any, side: str) -> None:
    """Raise ConfigurationError if an addition operand is not a number."""
    if not isinstance(value, (int, float)):
        raise ConfigurationError(
            f"{side} аргумент сложения должен быть числом."
        )


class Evaluator(Transformer):
    """Evaluate parsed values and compile-time expressions."""

    def __init__(self):
        """Create an evaluator with an empty table of constants."""
        super().__init__()
        self.constants: dict[str, Any] = {}

    def start(self, items):
        """Return the last item: the value of the whole configuration."""
        return items[-1]

    def declaration(self, items):
        """Store a constant; a repeated name is an error."""
        name_token, value = items
        name = str(name_token)
        if name in self.constants:
            raise ConfigurationError(f"Константа {name} объявлена повторно.")
        self.constants[name] = value
        return ("declaration", name)

    def number(self, items):
        """Convert a number token to float."""
        return float(str(items[0]))

    def array(self, items):
        """Build a list from array elements."""
        return list(items)

    def pair(self, items):
        """Return a (key, value) pair of a dictionary."""
        return str(items[0]), items[1]

    def dictionary(self, items):
        """Build a dict from pairs; a repeated key is an error."""
        result = {}
        for item in items:
            if item is None:
                continue
            key, value = item
            if key in result:
                raise ConfigurationError(f"Ключ {key} повторяется в словаре.")
            result[key] = value
        return result

    def reference(self, items):
        """Return the value of a previously declared constant."""
        name = str(items[0])
        if name not in self.constants:
            raise ConfigurationError(f"Неизвестная константа: {name}.")
        return self.constants[name]

    def add(self, items):
        """Evaluate the prefix addition [+ a b]."""
        left, right = items
        _require_number(left, "Левый")
        _require_number(right, "Правый")
        return left + right

    def length(self, items):
        """Evaluate [len x] for an array or a dictionary."""
        value = items[0]
        if not isinstance(value, (list, dict)):
            raise ConfigurationError(
                "Функция len() принимает массив или словарь."
            )
        return len(value)


def parse_and_convert(source: str) -> str:
    """Parse source, evaluate constants and return YAML text."""
    try:
        tree = _PARSER.parse(source)
        result = Evaluator().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(source, span=ERROR_CONTEXT_SPAN).strip()
        raise ConfigurationError(
            f"Синтаксическая ошибка в строке {error.line}, "
            f"позиция {error.column}.\n{context}"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigurationError):
            raise error.orig_exc from None
        raise ConfigurationError(str(error.orig_exc)) from error

    return yaml.safe_dump(
        result,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )
