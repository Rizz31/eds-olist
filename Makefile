.PHONY: up down load transform dq test check-freeze replay-sim bmkg-poll scheduler-fase8 \
	init-db extract seed-dims weather views live roles analytics dashboard pipeline \
	fingerprint dataset

up:
	docker compose up -d

down:
	docker compose down

# --- Fase 1-7 (jalur lama, dipertahankan) ---
load:
	python -m etl.load_staging

transform:
	python -m etl.transform

dq:
	python -m dq.run_dq

dq-safe:
	python -m dq.run_dq_safe

# Fase 5: klasifikasi keluhan pengiriman dari teks ulasan Portugis.
# Wajib dijalankan setelah transform dan sebelum analitik, karena mengisi
# dwh.fact_pengiriman.ada_keluhan_pengiriman (awalnya NULL oleh desain).
keluhan:
	python scripts/apply_sql.py sql/60_apply_keluhan_fase5.sql

test:
	python -m pytest -v

check-freeze:
	python scripts/check_freeze.py

# --- Fase 8 ---
replay-sim:
	python -m etl.replay_simulator --batch-size 100 --interval 5 --cycles 3

bmkg-poll:
	python -m etl.bmkg_poller --mode live --cycles 1 --report-u4

scheduler-fase8:
	python scripts/scheduler_fase8.py --replay-interval 15 --replay-batch 100 --bmkg-interval 3600 --duration 45

# --- Deployment dari nol (Fase 10) ---
init-db:
	python scripts/apply_sql.py sql/01_extensions.sql sql/00_schema.sql sql/10_staging.sql sql/11_indexes_staging.sql sql/30_dwh.sql sql/70_live_schema.sql

extract:
	python -m etl.extract_csv

seed-dims:
	python -m etl.seed_dims

weather:
	python -m etl.weather_snapshot

views:
	python scripts/apply_sql.py sql/60_views.sql

live:
	python scripts/apply_sql.py sql/70_live_schema.sql sql/55_grants_live.sql

roles:
	python scripts/apply_sql.py sql/50_roles.sql sql/55_grants_live.sql

analytics:
	python -m etl.analyze_q1_q5

dashboard:
	python -m streamlit run dashboard/app.py

# Urutan lengkap dari database kosong. DQ dijaga idempoten oleh run_dq_safe.
pipeline: init-db roles extract load seed-dims weather transform keluhan dq-safe views analytics

fingerprint:
	python scripts/export_fingerprint.py

dataset:
	@echo "Unduh 9 CSV Olist dari https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
	@echo "Letakkan di data/raw/ lalu bandingkan dengan data/raw/CHECKSUMS.txt"
