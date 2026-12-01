"""Penjadwal ringan Fase 8 untuk replay_simulator dan bmkg_poller dengan retry & log.

Alternatif portabel di Windows ketika cron/Airflow daemon tidak aktif:
menjalankan replay_simulator per interval T1 dan bmkg_poller per interval T2 selama durasi uji.
"""

import argparse
import logging
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "scheduler_fase8.log"


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )


def run_with_retry(cmd: list[str], label: str, max_retries: int = 3) -> bool:
    for attempt in range(1, max_retries + 1):
        logging.info("Menjalankan %s (percobaan %s/%s): %s", label, attempt, max_retries, " ".join(cmd))
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if proc.returncode == 0:
            if proc.stdout.strip():
                for line in proc.stdout.strip().splitlines():
                    logging.info("[%s] %s", label, line)
            return True
        logging.warning(
            "[%s] gagal (rc=%s): %s",
            label,
            proc.returncode,
            (proc.stderr or proc.stdout).strip(),
        )
        if attempt < max_retries:
            time.sleep(2 ** attempt)
    logging.error("[%s] gagal permanen setelah %s percobaan.", label, max_retries)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Penjadwal micro-batch replay_simulator (SIMULASI) dan bmkg_poller."
    )
    parser.add_argument("--replay-interval", type=float, default=15.0, help="Interval replay (detik).")
    parser.add_argument("--replay-batch", type=int, default=100, help="Ukuran batch replay.")
    parser.add_argument("--bmkg-interval", type=float, default=3600.0, help="Interval poller BMKG (detik).")
    parser.add_argument("--bmkg-mode", choices=["live", "reproducible"], default="live")
    parser.add_argument("--duration", type=float, default=45.0, help="Total durasi penjadwal berjalan (detik).")
    parser.add_argument("--max-retries", type=int, default=3)
    args = parser.parse_args()

    setup_logging()
    py = sys.executable
    start = time.monotonic()
    next_replay = start
    next_bmkg = start

    logging.info(
        "Scheduler Fase 8 mulai | replay_interval=%.1fs (batch=%s) | bmkg_interval=%.1fs (mode=%s) | duration=%.1fs",
        args.replay_interval,
        args.replay_batch,
        args.bmkg_interval,
        args.bmkg_mode,
        args.duration,
    )

    while True:
        now = time.monotonic()
        if now - start >= args.duration:
            break

        if now >= next_replay:
            run_with_retry(
                [py, "-m", "etl.replay_simulator", "--batch-size", str(args.replay_batch), "--cycles", "1"],
                "REPLAY_SIMULASI",
                max_retries=args.max_retries,
            )
            next_replay = time.monotonic() + args.replay_interval

        if now >= next_bmkg:
            run_with_retry(
                [py, "-m", "etl.bmkg_poller", "--mode", args.bmkg_mode, "--cycles", "1", "--report-u4"],
                "BMKG_POLLER",
                max_retries=args.max_retries,
            )
            next_bmkg = time.monotonic() + args.bmkg_interval

        time.sleep(1.0)

    logging.info("Scheduler Fase 8 selesai sesuai durasi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
