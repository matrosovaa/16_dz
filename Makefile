PYTHON ?= python3
INPUT ?= examples/network.yaml.src
OUTPUT ?= result.yaml

.PHONY: install test run

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m unittest discover -s tests -v

run:
	$(PYTHON) src/main.py --output $(OUTPUT) < $(INPUT)
