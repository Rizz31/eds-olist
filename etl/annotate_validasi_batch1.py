
import csv
from pathlib import Path

path = Path("data/export/sampel_validasi_100.csv")

labels = {
    "0f3827e8b786c3d934c0863c1690603d": (0, "Barang sesuai kesepakatan."),
    "7570e5e9db9baf79a9d7d6df7bfbda19": (0, "Penilaian pelayanan, bukan pengiriman."),
    "3a8d035c2ed963a9abdb531ed8a34086": (0, "Pujian kualitas produk."),
    "be65bdeffac02d6d8d3b667875e6da05": (0, "Pengiriman cepat dan aman."),
    "99021b49ffd0cada43b75ff6410b7220": (1, "Mengeluhkan biaya pengiriman yang dianggap terlalu mahal."),
    "27a9505321037616d2e112a11760adcd": (0, "Menjelaskan kemasan tanpa menyampaikan keluhan."),
    "ba714b832c8a26b8b6ce921e0ecbc886": (0, "Pujian umum."),
    "f6aed65c2ae30760c5c950f95d1c124f": (0, "Ukuran produk tidak sesuai ekspektasi, bukan masalah pengiriman."),
    "ccfc484fcb27730cc6594fdbd1dd1c88": (0, "Mikrofon rusak, termasuk masalah kondisi produk."),
    "fa94c44f1539dcab4c8b936951d319d6": (1, "Barang tidak diterima dan dikembalikan oleh kantor pos."),
    "0771233ce445ab49cb2542af0243618e": (0, "Pengiriman tepat waktu."),
    "d34bf1d98a956e38ca2dd1bd44f395ae": (0, "Puas terhadap pelayanan, harga, produk, dan tenggat."),
    "b24ca23650d6ea6cf647d35ee3e754d3": (0, "Keluhan kualitas hasil ukiran produk."),
    "ed273ac994e955e0c775eccb0a6512c0": (0, "Pujian pembelian."),
    "9a0a3c8bb7bb3ddebdf16f8df87d7e18": (0, "Produk sesuai iklan dan pengiriman cepat."),
    "e0e836a1f8ee9e25d78d68727016e70d": (0, "Barang diterima cepat."),
    "b2e77af6e5d073304e896d1f140da964": (0, "Barang tiba sebelum waktu perkiraan."),
    "a2ea081c06c12c25c068089e4985745a": (0, "Produk benar dan diterima tepat waktu."),
    "47b7b28d79efaecc316b38f60a7a6b77": (0, "Semua barang diterima dengan benar."),
    "1790eea0b567cf50911c057cf20f90f9": (0, "Produk berbeda dan aksesori tidak lengkap; tidak ada bukti masalah transportasi."),
    "2c5e0fb51a8d73bd956b41fe2103f7ec": (0, "Komentar mengenai harga produk."),
    "32e839df202e265a92fc882a73aca02f": (0, "Pujian umum."),
    "9b7b707521ebda86fe2ddfaaf5ed4cd1": (0, "Pengiriman sesuai jadwal dan dapat dilacak."),
    "3ea27e818dd373d6afff3fb13be4910d": (0, "Komentar mengenai ukuran produk."),
    "277427ea3d46a465d7311f4107515ba5": (0, "Pengiriman cepat."),
}

with path.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

updated = 0

for row in rows:
    order_id = row["order_id"]

    if order_id in labels:
        label, note = labels[order_id]
        row["label_manual"] = str(label)
        row["catatan_label"] = note
        updated += 1

if updated != 25:
    raise ValueError(f"Seharusnya memperbarui 25 baris, aktual {updated}. File tidak ditulis.")

with path.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("BATCH 1 TERSIMPAN")
print("Baris diperbarui:", updated)
print("Label 1:", sum(r["label_manual"] == "1" for r in rows))
print("Label 0:", sum(r["label_manual"] == "0" for r in rows))
print("Belum dianotasi:", sum(not r["label_manual"] for r in rows))
