
import csv
import hashlib
import json
import logging
import os
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST_PATH = ROOT / "log" / "extract_manifest.json"
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "load_staging.log"

EXPECTED_TABLES = {
    "olist_customers_dataset.csv": "olist_customers",
    "olist_geolocation_dataset.csv": "olist_geolocation",
    "olist_orders_dataset.csv": "olist_orders",
    "olist_order_items_dataset.csv": "olist_order_items",
    "olist_order_payments_dataset.csv": "olist_order_payments",
    "olist_order_reviews_dataset.csv": "olist_order_reviews",
    "olist_products_dataset.csv": "olist_products",
    "olist_sellers_dataset.csv": "olist_sellers",
    "product_category_name_translation.csv": "product_category_name_translation",
}

CHUNK_SIZE = 1024 * 1024


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler()
        ],
        force=True
    )


def load_manifest():
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest tidak ditemukan: {MANIFEST_PATH}")

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    if manifest.get("total_files") != len(EXPECTED_TABLES):
        raise ValueError("Jumlah file pada manifest tidak sesuai")

    if len(manifest.get("files", [])) != len(EXPECTED_TABLES):
        raise ValueError("Daftar file pada manifest tidak lengkap")

    return manifest


def get_file_info(file_path):
    sha = hashlib.sha256()

    with open(file_path, "rb") as f:
        while chunk := f.read(CHUNK_SIZE):
            sha.update(chunk)

    return {
        "sha256": sha.hexdigest(),
        "file_size_bytes": file_path.stat().st_size
    }


def inspect_csv(file_path):
    row_count = 0

    with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)

        header = next(reader, None)

        if not header:
            raise ValueError(f"Header kosong: {file_path.name}")

        if len(header) != len(set(header)):
            raise ValueError(f"Header memiliki nama kolom duplikat: {file_path.name}")

        for row in reader:
            if len(row) != len(header):
                raise ValueError(
                    f"Jumlah field tidak sesuai di {file_path.name}, "
                    f"baris data sekitar {row_count + 2}"
                )
            row_count += 1

    return header, row_count


def validate_sources(manifest):
    validated = []

    for item in manifest["files"]:
        filename = item["source_file"]
        table_name = item["table_name"]

        if filename not in EXPECTED_TABLES:
            raise ValueError(f"File tidak dikenal dalam manifest: {filename}")

        if EXPECTED_TABLES[filename] != table_name:
            raise ValueError(f"Mapping tabel tidak sesuai untuk {filename}")

        file_path = RAW_DIR / filename

        if not file_path.is_file():
            raise FileNotFoundError(f"File CSV tidak ditemukan: {file_path}")

        file_info = get_file_info(file_path)
        header, row_count = inspect_csv(file_path)

        if file_info["sha256"] != item["sha256"]:
            raise ValueError(f"SHA-256 tidak cocok: {filename}")

        if file_info["file_size_bytes"] != item["file_size_bytes"]:
            raise ValueError(f"Ukuran file tidak cocok: {filename}")

        if row_count != item["row_count"]:
            raise ValueError(f"Jumlah baris tidak cocok: {filename}")

        if len(header) != item["column_count"]:
            raise ValueError(f"Jumlah kolom tidak cocok: {filename}")

        validated.append({
            "source_file": filename,
            "table_name": table_name,
            "file_path": file_path,
            "header": header,
            "row_count": row_count,
            "metadata": item
        })

        logging.info(
            "VALID | %s | %s | %s baris | SHA256 cocok",
            filename, table_name, row_count
        )

    if {x["source_file"] for x in validated} != set(EXPECTED_TABLES):
        raise ValueError("Manifest tidak memuat seluruh sembilan file yang diwajibkan")

    return validated


def get_db_columns(cur, table_name):
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'staging'
          AND table_name = %s
          AND column_name NOT IN ('loaded_at', 'source_file')
        ORDER BY ordinal_position
        """,
        (table_name,)
    )

    return [row[0] for row in cur.fetchall()]


def check_db_structure(cur, files):
    for item in files:
        db_columns = get_db_columns(cur, item["table_name"])

        if not db_columns:
            raise ValueError(
                f"Tabel staging tidak ditemukan atau tidak memiliki kolom: "
                f"{item['table_name']}"
            )

        if db_columns != item["header"]:
            raise ValueError(
                f"Header CSV tidak cocok dengan tabel staging "
                f"{item['table_name']}\n"
                f"CSV : {item['header']}\n"
                f"DB  : {db_columns}"
            )

        cur.execute(
            """
            SELECT data_type
            FROM information_schema.columns
            WHERE table_schema = 'staging'
              AND table_name = %s
              AND column_name NOT IN ('loaded_at', 'source_file')
              AND data_type <> 'text'
            """,
            (item["table_name"],)
        )

        non_text = cur.fetchall()

        if non_text:
            raise ValueError(
                f"Ada kolom sumber yang bukan TEXT: {item['table_name']}"
            )


def truncate_staging(cur, files):
    tables = [
        sql.SQL("{}.{}").format(
            sql.Identifier("staging"),
            sql.Identifier(item["table_name"])
        )
        for item in files
    ]

    query = sql.SQL("TRUNCATE TABLE {}").format(
        sql.SQL(", ").join(tables)
    )

    cur.execute(query)
    logging.info("Seluruh tabel staging CSV berhasil di-TRUNCATE")


def copy_csv(cur, item):
    table = sql.Identifier("staging", item["table_name"])

    columns = sql.SQL(", ").join(
        sql.Identifier(col) for col in item["header"]
    )

    # \N dipakai sebagai penanda NULL agar field kosong tetap menjadi string kosong
    copy_query = sql.SQL(
        "COPY {} ({}) FROM STDIN "
        "WITH (FORMAT CSV, HEADER TRUE, NULL E'\\\\N')"
    ).format(table, columns)

    with open(item["file_path"], "rb") as f:
        with cur.copy(copy_query) as copy:
            while chunk := f.read(CHUNK_SIZE):
                copy.write(chunk)

    cur.execute(
        sql.SQL("UPDATE {} SET source_file = %s").format(table),
        (item["source_file"],)
    )

    cur.execute(
        sql.SQL("SELECT COUNT(*) FROM {}").format(table)
    )

    loaded_count = cur.fetchone()[0]

    if loaded_count != item["row_count"]:
        raise ValueError(
            f"Jumlah baris hasil COPY tidak cocok untuk {item['table_name']}: "
            f"expected={item['row_count']}, actual={loaded_count}"
        )

    logging.info(
        "LOADED | %s | %s baris",
        item["table_name"], loaded_count
    )

    return loaded_count


def save_catalog(cur, manifest, item):
    source_file = item["source_file"]
    table_name = item["table_name"]
    metadata = item["metadata"]

    details = (
        f"Dataset: {manifest['source']}; "
        f"URL: {manifest['source_url']}; "
        f"Versi: {manifest['source_version']}; "
        f"Lisensi: {manifest['license']}; "
        f"Waktu ekstraksi UTC: {manifest['extracted_at_utc']}; "
        f"Jumlah baris: {metadata['row_count']}; "
        f"Ukuran byte: {metadata['file_size_bytes']}; "
        f"SHA256: {metadata['sha256']}"
    )

    for column_name in item["header"]:
        cur.execute(
            """
            INSERT INTO dwh.meta_katalog (
                schema_name,
                table_name,
                column_name,
                data_type,
                description,
                source_name,
                transformation_rule
            )
            VALUES (
                'staging',
                %s,
                %s,
                'TEXT',
                %s,
                %s,
                %s
            )
            ON CONFLICT (schema_name, table_name, column_name)
            DO UPDATE SET
                data_type = EXCLUDED.data_type,
                description = EXCLUDED.description,
                source_name = EXCLUDED.source_name,
                transformation_rule = EXCLUDED.transformation_rule,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                table_name,
                column_name,
                details,
                source_file,
                "Raw CSV COPY tanpa transformasi; nilai sumber dipertahankan sebagai TEXT."
            )
        )


def main():
    setup_logging()
    load_dotenv(ROOT / ".env")

    logging.info("Memulai proses load staging")

    manifest = load_manifest()
    files = validate_sources(manifest)

    db_name = os.getenv("POSTGRES_DB")
    db_user = os.getenv("POSTGRES_USER")
    db_password = os.getenv("POSTGRES_PASSWORD")

    if db_name != "eds_olist":
        raise ValueError(
            f"Database target harus eds_olist, bukan {db_name!r}"
        )

    if not db_user or not db_password:
        raise ValueError("POSTGRES_USER atau POSTGRES_PASSWORD belum tersedia di .env")

    conn_args = {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "dbname": db_name,
        "user": db_user,
        "password": db_password,
    }

    total_loaded = 0

    with psycopg.connect(**conn_args) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                check_db_structure(cur, files)
                logging.info("Struktur sembilan tabel staging cocok")

                truncate_staging(cur, files)

                for item in files:
                    total_loaded += copy_csv(cur, item)
                    save_catalog(cur, manifest, item)

                if total_loaded != manifest["total_rows"]:
                    raise ValueError(
                        f"Total baris tidak cocok: "
                        f"manifest={manifest['total_rows']}, "
                        f"loaded={total_loaded}"
                    )

    logging.info("TRANSAKSI BERHASIL")
    logging.info("Total file : %s", len(files))
    logging.info("Total baris: %s", total_loaded)
    logging.info("Metadata   : %s kolom katalog diperbarui", sum(
        len(item["header"]) for item in files
    ))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Load staging gagal; transaksi dibatalkan jika sudah dimulai")
        raise
