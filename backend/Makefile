.PHONY: dev test seed seed-reset

dev:
	uvicorn app.main:app --reload

test:
	pytest tests/ -v --tb=short

seed:
	python -m scripts.seed_demo

seed-reset:
	python -m scripts.seed_demo --reset