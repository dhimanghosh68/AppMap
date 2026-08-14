.PHONY: test install smoke build clean

test:
	python3 -m unittest discover -s tests -v

install:
	python3 -m pip install .

smoke:
	python3 -m appmap.cli --help

build:
	python3 -m pip install build
	python3 -m build

clean:
	rm -rf build dist *.egg-info .pytest_cache
