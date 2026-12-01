
import csv
from pathlib import Path

path = Path("data/export/sampel_validasi_100.csv")

labels = {
    "26967c9a40c842f7e0067b4ef5489082": (1, "Membeli dua barang, tetapi hanya satu diterima."),
    "bc34d5b185152cb88b9f5db391dcd1cb": (0, "Tidak ada keluhan."),
    "88821a1158691d3d5f4e35004aeb2aee": (0, "Pujian terhadap produk."),
    "880d70aaacf9fc6f25e6f4f24debc2eb": (1, "Lokasi pengambilan paket di kantor pos terlalu jauh."),
    "d963d0963eba99c7aeab1e3c03daa7e9": (0, "Barang tiba sebelum tanggal perkiraan."),
    "b4c317bb5f8fb237f37171f190e8d332": (0, "Pujian terhadap pengiriman."),
    "440b07cde0dc78d377c42d29845bcafd": (0, "Produk bagus dan tiba dengan cepat."),
    "338be6220254203898339bb8b6021138": (0, "Barang tiba lebih awal meskipun ada aksi mogok."),
    "20992a1c96a2ba25eda6cecab027cd42": (0, "Pujian terhadap produk."),
    "83c55d64c56ad16ba3c0f7858cd709d0": (0, "Salah ukuran produk dan layanan penjual tidak merespons, bukan masalah pengiriman."),
    "1434f15909999c1562d1c4a24a4409cc": (0, "Pujian terhadap produk."),
    "f37977715eac869c24d6402da2b7a3ac": (1, "Sebagian barang belum diterima."),
    "6de969bc5e6479d498ca1f31da9b347a": (0, "Barang tiba sebelum tenggat."),
    "983878e0dee08c5570f8ec3162ac5927": (0, "Barang lengkap dan tiba sebelum tenggat."),
    "4ba3f21bd638fd2e98fc97de01b63a34": (0, "Spesifikasi produk tidak sesuai ekspektasi."),
    "f904e1484a374e9378ae90b2f10c8639": (0, "Pengiriman lebih cepat dari tenggat."),
    "1ca552f5ea38aeab2f2c52a03fa32942": (0, "Penjual mengirim tepat waktu."),
    "e2df04c1573f061467ee1af3cc6e26bd": (0, "Pujian umum."),
    "2e931584519b7ebc7b1a445a4f7cd8f1": (1, "Pengiriman dinilai agak lambat."),
    "7a26da3fd67188dde4c9fecdbfef740b": (0, "Pujian umum."),
    "cb75cce6a888911baa94b70ed54fd7be": (0, "Barang tiba tepat waktu."),
    "9561fdb9089a36bb1e9c58c334053eda": (1, "Keterlambatan pengiriman terjadi berulang."),
    "b2dd5d5bb33639803c8078b84ee9d539": (1, "Biaya pengiriman dianggap mahal."),
    "105a70f8a707fdd43b003271860132bd": (0, "Barang tiba sebelum perkiraan."),
    "c2cf3ca69af4ed31917198c6ba97107e": (0, "Pujian terhadap keaslian produk."),
}

with path.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

updated = 0

for row in rows:
    if row["order_id"] in labels:
        label, note = labels[row["order_id"]]
        row["label_manual"] = str(label)
        row["catatan_label"] = note
        updated += 1

if updated != 25:
    raise ValueError(f"Seharusnya 25 baris, ditemukan {updated}. File tidak ditulis.")

with path.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("BATCH 3 TERSIMPAN")
print("Baris diperbarui:", updated)
print("Label 1:", sum(r["label_manual"] == "1" for r in rows))
print("Label 0:", sum(r["label_manual"] == "0" for r in rows))
print("Belum dianotasi:", sum(not r["label_manual"] for r in rows))
