"""End-to-end tests of the command line tool and the examples."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src" / "main.py"


def run_cli(source, *args):
    """Run main.py with the given stdin and arguments."""
    return subprocess.run(
        [sys.executable, str(MAIN), *args],
        input=source,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class CliTests(unittest.TestCase):
    """Behaviour of the -o/--output option and exit codes."""

    def setUp(self):
        """Create a temporary directory for output files."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name) / "out.yaml"

    def test_writes_yaml_file(self):
        result = run_cli("{ A => 1.5 }", "-o", str(self.output))
        self.assertEqual(result.returncode, 0)
        loaded = yaml.safe_load(self.output.read_text(encoding="utf-8"))
        self.assertEqual(loaded, {"A": 1.5})

    def test_long_option_name(self):
        result = run_cli("1.0", "--output", str(self.output))
        self.assertEqual(result.returncode, 0)
        self.assertTrue(self.output.exists())

    def test_syntax_error_exit_code_and_no_file(self):
        result = run_cli("{ A => }", "-o", str(self.output))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Синтаксическая ошибка", result.stderr)
        self.assertFalse(self.output.exists())

    def test_missing_output_option(self):
        result = run_cli("1.0")
        self.assertEqual(result.returncode, 2)

    def test_unwritable_output_path(self):
        bad = Path(self.tmp.name) / "no_such_dir" / "out.yaml"
        result = run_cli("1.0", "-o", str(bad))
        self.assertEqual(result.returncode, 1)


class ExampleTests(unittest.TestCase):
    """Both example configurations translate to the expected YAML."""

    def convert_example(self, name):
        """Translate an example file through the CLI."""
        source = (ROOT / "examples" / name).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out.yaml"
            result = run_cli(source, "-o", str(output))
            self.assertEqual(result.returncode, 0, result.stderr)
            return yaml.safe_load(output.read_text(encoding="utf-8"))

    def test_network(self):
        self.assertEqual(
            self.convert_example("network.yaml.src"),
            {
                "SERVICE": {
                    "PORT": 8080.0,
                    "THREADS": 8.0,
                    "REPLICACOUNT": 3,
                },
                "LIMITS": {"CONNECTIONS": 150.0, "TIMEOUT": 30.5},
                "ALLOWED": [192.168, 10.0],
            },
        )

    def test_warehouse(self):
        self.assertEqual(
            self.convert_example("warehouse.yaml.src"),
            {
                "WAREHOUSE": {"CODE": 1001.0, "AISLECOUNT": 4},
                "INVENTORY": {
                    "MAXSTOCK": 750.0,
                    "ZONES": [
                        {"CAPACITY": 100.0, "FREE": 40.5},
                        {"CAPACITY": 200.0, "FREE": 75.0},
                    ],
                },
            },
        )


if __name__ == "__main__":
    unittest.main()
