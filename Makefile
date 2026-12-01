.PHONY: up down load transform dq test check-freeze

up:
	docker compose up -d

down:
	docker compose down

load:
	python -m etl.load_staging

transform:
	python -m etl.transform

dq:
	python -m dq.run_dq

test:
	python -m pytest -v

check-freeze:
	python scripts/check_freeze.py
