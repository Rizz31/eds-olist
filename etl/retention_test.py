
import os
import argparse
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DB_NAME = "eds_retention_test"

TABLES = [
    "olist_customers",
    "olist_geolocation",
    "olist_order_items",
    "olist_order_payments",
    "olist_order_reviews",
    "olist_orders",
    "olist_products",
    "olist_sellers",
    "product_category_name_translation",
]


def get_connection():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=DB_NAME,
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD")
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    if args.days < 1:
        raise ValueError("Jumlah hari harus minimal 1")

    mode = "APPLY" if args.apply else "DRY-RUN"

    print(f"Database : {DB_NAME}")
    print(f"Retensi  : {args.days} hari")
    print(f"Mode     : {mode}")

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database()")
            db_now = cur.fetchone()[0]

            if db_now != DB_NAME:
                raise RuntimeError("Database tidak sesuai target pengujian")

            total = 0

            for table in TABLES:
                table_id = sql.Identifier("staging", table)

                cur.execute(
                    sql.SQL("""
                        SELECT COUNT(*)
                        FROM {}
                        WHERE loaded_at < NOW() - (%s * INTERVAL '1 day')
                    """).format(table_id),
                    (args.days,)
                )

                jumlah = cur.fetchone()[0]
                total += jumlah

                print(f"{table}: {jumlah} baris memenuhi retensi")

                if args.apply and jumlah > 0:
                    cur.execute(
                        sql.SQL("""
                            DELETE FROM {}
                            WHERE loaded_at < NOW() - (%s * INTERVAL '1 day')
                        """).format(table_id),
                        (args.days,)
                    )

                    print(f"  Terhapus: {cur.rowcount}")

        if args.apply:
            conn.commit()
            print(f"\nTotal baris dihapus: {total}")
        else:
            conn.rollback()
            print(f"\nTotal baris yang akan dihapus: {total}")
            print("Tidak ada data yang diubah.")

    except Exception as err:
        conn.rollback()
        print("Retention error:", err)
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
