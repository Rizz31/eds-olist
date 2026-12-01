.PHONY: up down load transform dq test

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
