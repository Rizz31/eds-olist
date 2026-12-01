from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import json
import logging
import sys


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LOG_DIR = ROOT / "log"

MANIFEST_FILE = LOG_DIR / "extract_manifest.json"
LOG_FILE = LOG_DIR / "extract_csv.log"

# Nama file sumber -> nama tabel staging -> kolom CSV
FILES = {
    "olist_customers_dataset.csv": (
        "olist_customers",
        [
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state",
        ],
    ),
    "olist_geolocation_dataset.csv": (
        "olist_geolocation",
        [
            "geolocation_zip_code_prefix",
            "geolocation_lat",
            "geolocation_lng",
            "geolocation_city",
            "geolocation_state",
        ],
    ),
    "olist_orders_dataset.csv": (
        "olist_orders",
        [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    ),
    "olist_order_items_dataset.csv": (
        "olist_order_items",
        [
            "order_id",
            "order_item_id",
            "product_id",
            "seller_id",
            "shipping_limit_date",
            "price",
            "freight_value",
        ],
    ),
    "olist_order_payments_dataset.csv": (
        "olist_order_payments",
        [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_installments",
            "payment_value",
        ],
    ),
    "olist_order_reviews_dataset.csv": (
        "olist_order_reviews",
        [
            "review_id",
            "order_id",
            "review_score",
            "review_comment_title",
            "review_comment_message",
            "review_creation_date",
            "review_answer_timestamp",
        ],
    ),
    "olist_products_dataset.csv": (
        "olist_products",
        [
            "product_id",
            "product_category_name",
            "product_name_lenght",
            "product_description_lenght",
            "product_photos_qty",
            "product_weight_g",
            "product_length_cm",
            "product_height_cm",
            "product_width_cm",
        ],
    ),
    "olist_sellers_dataset.csv": (
        "olist_sellers",
        [
            "seller_id",
            "seller_zip_code_prefix",
            "seller_city",
            "seller_state",
        ],
    ),
    "product_category_name_translation.csv": (
        "product_category_name_translation",
        [
            "product_category_name",
            "product_category_name_english",
        ],
    ),
}


def setup_logging():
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


def calculate_sha256(file_path):
    sha = hashlib.sha256()

    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)

    return sha.hexdigest()


def inspect_csv(filename, table_name, expected_columns):
    file_path = RAW_DIR / filename

    if not file_path.is_file():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    row_count = 0

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as f:

        reader = csv.reader(f, strict=True)

        try:
            header = next(reader)
        except StopIteration:
            raise ValueError(f"File kosong: {filename}")

        if header != expected_columns:
            raise ValueError(
                f"Header tidak cocok: {filename}\n"
                f"Expected: {expected_columns}\n"
                f"Actual  : {header}"
            )

        for line_number, row in enumerate(reader, start=2):
            if len(row) != len(expected_columns):
                raise ValueError(
                    f"Jumlah kolom tidak sesuai pada "
                    f"{filename}, baris {line_number}. "
                    f"Expected {len(expected_columns)}, "
                    f"actual {len(row)}"
                )

            row_count += 1

    checksum = calculate_sha256(file_path)

    result = {
        "source_file": filename,
        "table_name": table_name,
        "column_count": len(expected_columns),
        "row_count": row_count,
        "file_size_bytes": file_path.stat().st_size,
        "sha256": checksum,
    }

    logging.info(
        "VALID | %s | table=%s | rows=%s | columns=%s | sha256=%s",
        filename,
        table_name,
        row_count,
        len(expected_columns),
        checksum,
    )

    return result


def main():
    setup_logging()

    logging.info("=== MULAI EKSTRAKSI CSV OLIST ===")
    logging.info("Raw directory: %s", RAW_DIR)

    results = []
    errors = []

    for filename, (table_name, columns) in FILES.items():
        try:
            result = inspect_csv(filename, table_name, columns)
            results.append(result)

        except Exception as err:
            errors.append(f"{filename}: {err}")
            logging.error("%s", errors[-1])

    if errors:
        logging.error(
            "Ekstraksi gagal. %s dari %s file bermasalah.",
            len(errors),
            len(FILES),
        )
        raise SystemExit(1)

    total_rows = sum(item["row_count"] for item in results)

    manifest = {
        "source": "Olist Brazilian E-Commerce Public Dataset",
        "source_url": "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
        "source_version": "Kaggle dataset slug; version belum dipastikan",
        "license": "CC BY-NC-SA 4.0",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_files": len(results),
        "total_rows": total_rows,
        "files": results,
    }

    MANIFEST_FILE.write_text(
        json.dumps(manifest, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    logging.info("Total file valid: %s", len(results))
    logging.info("Total baris sumber: %s", total_rows)
    logging.info("Manifest tersimpan: %s", MANIFEST_FILE)
    logging.info("=== EKSTRAKSI SELESAI ===")


if __name__ == "__main__":
    main()
