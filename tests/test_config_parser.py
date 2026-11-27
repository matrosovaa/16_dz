"""Unit tests for the variant 16 configuration language translator."""
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config_parser import (  # noqa: E402
    ConfigurationError,
    parse_and_convert,
)


def convert(source):
    """Translate source and load the YAML back into Python objects."""
    return yaml.safe_load(parse_and_convert(source))


class NumberTests(unittest.TestCase):
    """Numbers: \\d*\\.\\d+."""

    def test_decimal(self):
        self.assertEqual(convert("3.14"), 3.14)

    def test_leading_dot(self):
        self.assertEqual(convert(".5"), 0.5)

    def test_integer_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("42")

    def test_trailing_dot_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("1.")

    def test_negative_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("-1.5")


class ArrayTests(unittest.TestCase):
    """Arrays: (list value value ...)."""

    def test_empty(self):
        self.assertEqual(convert("(list)"), [])

    def test_flat(self):
        self.assertEqual(convert("(list 1.0 2.5 3.0)"), [1.0, 2.5, 3.0])

    def test_nested_arrays(self):
        self.assertEqual(
            convert("(list (list 1.0 2.0) (list))"), [[1.0, 2.0], []]
        )

    def test_with_dictionary(self):
        self.assertEqual(
            convert("(list { A => 1.0 } { B => 2.0 })"),
            [{"A": 1.0}, {"B": 2.0}],
        )

    def test_with_expressions(self):
        self.assertEqual(
            convert("(list [+ 1.0 2.0] [len (list 1.0 2.0)])"), [3.0, 2]
        )

    def test_comma_is_a_syntax_error(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("(list 1.0, 2.0)")


class DictionaryTests(unittest.TestCase):
    """Dictionaries: { NAME => value, ... }."""

    def test_empty(self):
        self.assertEqual(convert("{}"), {})

    def test_flat(self):
        self.assertEqual(
            convert("{ A => 1.0, BC => 2.0 }"), {"A": 1.0, "BC": 2.0}
        )

    def test_nested_dictionaries(self):
        self.assertEqual(
            convert("{ A => { B => { C => 1.0 } } }"),
            {"A": {"B": {"C": 1.0}}},
        )

    def test_with_array_and_expression(self):
        self.assertEqual(
            convert("{ A => (list 1.0), B => [+ 1.0 1.0] }"),
            {"A": [1.0], "B": 2.0},
        )

    def test_key_order_is_kept(self):
        result = convert("{ ZZ => 1.0, AA => 2.0 }")
        self.assertEqual(list(result), ["ZZ", "AA"])

    def test_trailing_comma_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("{ A => 1.0, }")

    def test_lowercase_key_is_rejected(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("{ a => 1.0 }")

    def test_duplicate_key(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("{ A => 1.0, A => 2.0 }")


class ConstantTests(unittest.TestCase):
    """Constants: var NAME := value; used inside expressions."""

    def test_number_constant(self):
        self.assertEqual(convert("var A := 1.5; [+ A 1.0]"), 2.5)

    def test_array_constant_with_len(self):
        self.assertEqual(
            convert("var A := (list 1.0 2.0 3.0); [len A]"), 3
        )

    def test_dictionary_constant_with_len(self):
        self.assertEqual(convert("var D := { A => 1.0 }; [len D]"), 1)

    def test_constant_defined_by_expression(self):
        self.assertEqual(
            convert("var A := [+ 1.0 2.0]; var B := [+ A A]; [+ B 0.5]"),
            6.5,
        )

    def test_constant_inside_nested_value(self):
        self.assertEqual(
            convert("var A := 1.0; { X => (list [+ A 1.0]) }"),
            {"X": [2.0]},
        )

    def test_unknown_constant(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("[+ A 1.0]")

    def test_use_before_declaration(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("var B := [+ A 1.0]; var A := 1.0; 1.0")

    def test_duplicate_declaration(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("var A := 1.0; var A := 2.0; 1.0")

    def test_bare_name_is_not_a_value(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("var A := 1.0; { X => A }")

    def test_declarations_without_value(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("var A := 1.0;")

    def test_missing_semicolon(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("var A := 1.0 A")


class ExpressionTests(unittest.TestCase):
    """Prefix expressions: [+ a b] and [len x]."""

    def test_add(self):
        self.assertEqual(convert("[+ 1.0 2.0]"), 3.0)

    def test_nested_add(self):
        self.assertEqual(convert("[+ [+ 1.0 2.0] [+ 3.0 4.0]]"), 10.0)

    def test_len_of_array_literal(self):
        self.assertEqual(convert("[len (list 1.0 2.0)]"), 2)

    def test_len_of_dictionary_literal(self):
        self.assertEqual(convert("[len { A => 1.0, B => 2.0 }]"), 2)

    def test_len_inside_add(self):
        self.assertEqual(convert("[+ [len (list 1.0)] 1.0]"), 2.0)

    def test_add_left_operand_not_number(self):
        with self.assertRaisesRegex(ConfigurationError, "Левый"):
            parse_and_convert("[+ (list 1.0) 1.0]")

    def test_add_right_operand_not_number(self):
        with self.assertRaisesRegex(ConfigurationError, "Правый"):
            parse_and_convert("[+ 1.0 (list 1.0)]")

    def test_len_of_number(self):
        with self.assertRaisesRegex(ConfigurationError, "len"):
            parse_and_convert("[len 1.0]")

    def test_len_without_argument(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("[len]")

    def test_unclosed_bracket(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("[+ 1.0 2.0")


class ErrorMessageTests(unittest.TestCase):
    """Syntax errors report where they happened."""

    def test_line_and_column(self):
        source = "var A := 1.0;\n\n{ X => }\n"
        with self.assertRaises(ConfigurationError) as context:
            parse_and_convert(source)
        message = str(context.exception)
        self.assertIn("строке 3", message)
        self.assertIn("позиция 8", message)

    def test_empty_input(self):
        with self.assertRaises(ConfigurationError):
            parse_and_convert("")


if __name__ == "__main__":
    unittest.main()
