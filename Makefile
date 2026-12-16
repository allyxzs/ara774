.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara774 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara774 demo

grafico:
	./bin/ara774 grafico assets/grafico.svg

serve:
	./bin/ara774 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara774 grafico /tmp/ara774-grafico-check.svg
	diff assets/grafico.svg /tmp/ara774-grafico-check.svg
	./bin/ara774 demo > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
