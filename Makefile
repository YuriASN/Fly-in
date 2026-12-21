EXCLUDES = --exclude '.venv/'

install:
	uv sync

run:
	uv run python main.py

debug:
	uv run python -m pdb main.py

benchmark:
	uv run python bench.py

clean:
	@find . -type d \( -name '.mypy_cache' -o -name '__pycache__' \) \
	-print -exec rm -rf {} +
	uv cache clean

lint:
	-uv run flake8 $(EXCLUDES) .
	-uv run mypy --warn-return-any --warn-unused-ignores \
	--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs \
	$(EXCLUDES) .

lint-strict:
	-uv run flake8 $(EXCLUDES) .
	-uv run mypy --strict $(EXCLUDES) .
