.PHONY: up down load transform dq test check-freeze replay-sim bmkg-poll scheduler-fase8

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

replay-sim:
	python -m etl.replay_simulator --batch-size 100 --interval 5 --cycles 3

bmkg-poll:
	python -m etl.bmkg_poller --mode live --cycles 1 --report-u4

scheduler-fase8:
	python scripts/scheduler_fase8.py --replay-interval 15 --replay-batch 100 --bmkg-interval 3600 --duration 45
