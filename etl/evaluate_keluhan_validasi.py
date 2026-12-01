
import csv
import re
import unicodedata
from pathlib import Path

src = Path("data/export/sampel_validasi_100.csv")
out = Path("data/export/hasil_evaluasi_validasi.csv")

strong = [
    "atraso",
    "atrasou",
    "atrasado",
    "atrasada",
    "demorou",
    "demora da entrega",
    "passou do prazo",
    "prazo muito grande",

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

    "parado no correio",
    "parada no correio",

    "paguei duas e recebi uma",
    "comprei dois e recebi um",
    "comprei duas e recebi uma",
    "so recebi",
    "apenas recebi",
    "so chegou",
    "apenas chegou",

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

if len(rows) != 100:
    raise ValueError(
        f"Jumlah sampel harus 100, ditemukan {len(rows)}."
    )

if any(row["label_manual"] not in ("0", "1") for row in rows):
    raise ValueError("Masih ada label kosong atau tidak valid.")

tp = fp = fn = tn = 0
results = []

for row in rows:
    text = normalize(row["review_comment_message"])
    actual = int(row["label_manual"])

    strong_hits = find_terms(text, strong)
    strong_hits = remove_negated_hits(text, strong_hits)

    weak_hits = find_terms(text, weak)

    predicted = 1 if strong_hits else 0

    if predicted == 1 and actual == 1:
        tp += 1
        comparison = "TP"
    elif predicted == 1 and actual == 0:
        fp += 1
        comparison = "FP"
    elif predicted == 0 and actual == 1:
        fn += 1
        comparison = "FN"
    else:
        tn += 1
        comparison = "TN"

    row["kata_kunci_strong"] = ", ".join(strong_hits)
    row["kata_kunci_weak"] = ", ".join(weak_hits)
    row["prediksi_kamus"] = predicted
    row["hasil_perbandingan"] = comparison

    results.append(row)

precision = tp / (tp + fp) if tp + fp else 0
recall = tp / (tp + fn) if tp + fn else 0

f1 = (
    2 * precision * recall / (precision + recall)
    if precision + recall else 0
)

accuracy = (tp + tn) / len(rows)

with out.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

print("\nEVALUASI INDEPENDEN KAMUS KATA KUNCI")
print("------------------------------------")
print("Total sampel :", len(rows))
print("TP           :", tp)
print("FP           :", fp)
print("FN           :", fn)
print("TN           :", tn)
print("------------------------------------")
print(f"Accuracy     : {accuracy:.4f}")
print(f"Precision    : {precision:.4f}")
print(f"Recall       : {recall:.4f}")
print(f"F1-score     : {f1:.4f}")
print("------------------------------------")
print("Output       :", out)

print("\nFALSE NEGATIVE")
for row in results:
    if row["hasil_perbandingan"] == "FN":
        print("\nOrder:", row["order_id"])
        print("Komentar:", row["review_comment_message"])

print("\nFALSE POSITIVE")
for row in results:
    if row["hasil_perbandingan"] == "FP":
        print("\nOrder:", row["order_id"])
        print("Komentar:", row["review_comment_message"])
        print("Kata kunci:", row["kata_kunci_strong"])
