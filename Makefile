PYTHON ?= python
PYTHONPATH := src

.PHONY: build test

build:
	$(PYTHON) -m compileall -q src

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests -v
