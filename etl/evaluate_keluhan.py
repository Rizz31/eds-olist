
import csv
import re
import unicodedata
from pathlib import Path

src = Path("data/export/sampel_label_100_annotated.csv")
out = Path("data/export/hasil_evaluasi_keluhan.csv")

strong = [
    # Keterlambatan
    "atraso",
    "atrasou",
    "atrasado",
    "atrasada",
    "demorou",
    "demora da entrega",
    "passou do prazo",
    "prazo muito grande",

    # Barang belum diterima
    "nao chegou",
    "nao recebi",
    "ainda nao chegou",
    "aguardando a entrega",
    "aguardando entrega",
    "aguardo a entrega",
    "ainda aguardo a entrega",
    "nao foi enviado",
    "nao foi enviada",
    "nao foram enviados",
    "nao foram entregues",
    "nao foi entregue",
    "nao entrega",

    # Paket tertahan
    "parado no correio",
    "parada no correio",

    # Kiriman tidak lengkap
    "paguei duas e recebi uma",
    "comprei dois e recebi um",
    "comprei duas e recebi uma",
    "so recebi",
    "apenas recebi",
    "so chegou",
    "apenas chegou",

    # Ketidakpuasan pengiriman
    "entrega deixou a desejar",
    "problemas com a entrega",
    "problemas com entregas",
    "problema com a entrega",
]

weak = [
    "entrega",
    "prazo",
]

def normalize(text):
    text = (text or "").lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def find_terms(text, terms):
    found = []

    for term in terms:
        pattern = (
            r"(?<!\w)"
            + re.escape(term).replace(r"\ ", r"\s+")
            + r"(?!\w)"
        )

        if re.search(pattern, text):
            found.append(term)

    return found

def remove_negated_hits(text, hits):
    negated_patterns = {
        "problemas com a entrega": [
            r"\bsem problemas? com a entrega\b",
            r"\bnao tenho problemas? com a entrega\b",
        ],
        "problemas com entregas": [
            r"\bsem problemas? com entregas\b",
            r"\bnao tenho problemas? com entregas\b",
        ],
        "problema com a entrega": [
            r"\bsem problemas? com a entrega\b",
            r"\bnao tenho problemas? com a entrega\b",
        ],
    }

    filtered = []

    for hit in hits:
        patterns = negated_patterns.get(hit, [])

        is_negated = any(
            re.search(pattern, text)
            for pattern in patterns
        )

        if not is_negated:
            filtered.append(hit)

    return filtered

with src.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

if not rows:
    raise ValueError("File sampel anotasi kosong.")

if len(rows) != 100:
    raise ValueError(
        f"Jumlah sampel harus 100, ditemukan {len(rows)}."
    )

tp = fp = fn = tn = 0
results = []

for row in rows:
    text = normalize(row["review_comment_message"])
    actual = int(row["label_manual"])

    if actual not in (0, 1):
        raise ValueError(
            f"Label tidak valid pada order {row['order_id']}"
        )

    strong_hits = find_terms(text, strong)
    strong_hits = remove_negated_hits(text, strong_hits)

    weak_hits = find_terms(text, weak)

    # Kata lemah tidak cukup untuk menetapkan keluhan
    predicted = 1 if strong_hits else 0

    if predicted == 1 and actual == 1:
        tp += 1
        result = "TP"
    elif predicted == 1 and actual == 0:
        fp += 1
        result = "FP"
    elif predicted == 0 and actual == 1:
        fn += 1
        result = "FN"
    else:
        tn += 1
        result = "TN"

    row["kata_kunci_strong"] = ", ".join(strong_hits)
    row["kata_kunci_weak"] = ", ".join(weak_hits)
    row["prediksi_kamus"] = predicted
    row["hasil_perbandingan"] = result

    results.append(row)

precision = tp / (tp + fp) if tp + fp else 0
recall = tp / (tp + fn) if tp + fn else 0
f1 = (
    2 * precision * recall / (precision + recall)
    if precision + recall else 0
)
accuracy = (tp + tn) / len(rows)

fieldnames = list(results[0].keys())

with out.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print("\nHASIL EVALUASI KAMUS KATA KUNCI")
print("--------------------------------")
print("Total sampel :", len(rows))
print("TP           :", tp)
print("FP           :", fp)
print("FN           :", fn)
print("TN           :", tn)
print("--------------------------------")
print(f"Accuracy     : {accuracy:.4f}")
print(f"Precision    : {precision:.4f}")
print(f"Recall       : {recall:.4f}")
print(f"F1-score     : {f1:.4f}")
print("--------------------------------")
print("Output       :", out)

print("\nKOMENTAR KELUHAN YANG TIDAK TERDETEKSI (FN)")
for row in results:
    if row["hasil_perbandingan"] == "FN":
        print("\nOrder:", row["order_id"])
        print("Komentar:", row["review_comment_message"])

print("\nKOMENTAR SALAH TERDETEKSI (FP)")
for row in results:
    if row["hasil_perbandingan"] == "FP":
        print("\nOrder:", row["order_id"])
        print("Komentar:", row["review_comment_message"])
        print("Kata kunci:", row["kata_kunci_strong"])
