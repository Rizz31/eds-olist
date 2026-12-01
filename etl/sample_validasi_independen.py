
import csv
import random
from pathlib import Path

candidates_file = Path("data/export/kandidat_validasi.csv")
development_file = Path("data/export/sampel_label_100_annotated.csv")
output_file = Path("data/export/sampel_validasi_100.csv")

with candidates_file.open("r", encoding="utf-8-sig", newline="") as f:
    candidates = list(csv.DictReader(f))

with development_file.open("r", encoding="utf-8-sig", newline="") as f:
    development = list(csv.DictReader(f))

used_ids = {row["order_id"] for row in development}

available = [
    row for row in candidates
    if row["order_id"] not in used_ids
]

if len(available) < 100:
    raise ValueError(
        f"Kandidat independen hanya {len(available)}, kurang dari 100."
    )

sample = random.Random(43).sample(available, 100)

for row in sample:
    row["label_manual"] = ""
    row["catatan_label"] = ""

fields = [
    "order_id",
    "review_id",
    "review_creation_date",
    "review_comment_message",
    "label_manual",
    "catatan_label",
]

with output_file.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(sample)

print("SAMPEL VALIDASI INDEPENDEN BERHASIL")
print("Total kandidat       :", len(candidates))
print("Order pengembangan   :", len(used_ids))
print("Kandidat independen  :", len(available))
print("Sampel validasi      :", len(sample))
print("Seed                 : 43")
print("Output               :", output_file)
