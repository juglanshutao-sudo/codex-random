.PHONY: build test demo wheel clean
build:
	python3 -c "from boundary_vault.chunker import build_native; print(build_native())"
test: build
	python3 -m unittest discover -s tests -v
demo: build
	python3 scripts/demo.py --out evidence/demo
wheel:
	python3 setup.py bdist_wheel
clean:
	python3 scripts/clean_build.py
