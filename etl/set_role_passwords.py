
import os
import getpass
import psycopg
from psycopg import sql
from dotenv import load_dotenv

load_dotenv()

conn = psycopg.connect(
    host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
    port=os.getenv("POSTGRES_PORT", "5433"),
    dbname=os.getenv("POSTGRES_DB", "eds_olist"),
    user=os.getenv("POSTGRES_USER", "eds_admin"),
    password=os.getenv("POSTGRES_PASSWORD")
)

roles = ["analyst_ro", "etl_rw"]

try:
    with conn.cursor() as cur:
        for role in roles:
            print(f"\nPassword untuk {role}")

            password = getpass.getpass("Masukkan password: ")
            confirm = getpass.getpass("Ulangi password: ")

            if not password:
                raise ValueError("Password tidak boleh kosong")

            if password != confirm:
                raise ValueError("Password tidak cocok")

            query = sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(role),
                sql.Literal(password)
            )

            cur.execute(query)
            print(f"Password {role} berhasil diatur")

    conn.commit()
    print("\nSemua password berhasil disimpan")

except Exception as err:
    conn.rollback()
    print("Gagal mengatur password:", err)
    raise

finally:
    conn.close()
