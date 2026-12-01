
import csv
from pathlib import Path

path = Path("data/export/sampel_validasi_100.csv")

labels = {
    "419a5db6d2b2929fde6db58ea884dcb0": (0, "Barang tiba sebelum tenggat."),
    "d2adc517116e216add8b6f5b45c3b84e": (0, "Pengiriman tiba sebelum tenggat."),
    "cbec458163d85abfb23e8838fd9196e6": (0, "Pujian kualitas produk."),
    "34957a1f241c065c4bffb7af05754b6a": (1, "Pengiriman terlambat dan status paket belum sampai unit tujuan."),
    "9fe292254834c701a4b05deafecba7b8": (0, "Pengiriman tepat waktu."),
    "f5f7452f238f50e76a6fc959df850def": (0, "Produk datang dalam kondisi penyok, tetapi penyebab transportasi tidak dijelaskan."),
    "d0592c70bab005f554e0fdb1726eb505": (0, "Barang diterima tepat waktu."),
    "6f4864c33cda993b4b5d83ab68c28ef2": (1, "Barang yang diterima tidak lengkap meskipun status tercatat terkirim."),
    "ec6cefe08111fd7ada75b6c9af232fad": (0, "Pujian terhadap informasi dan kecepatan pengiriman."),
    "49fd347705840c689965d81ae7f2b415": (0, "Pujian umum."),
    "9bd77eb694253d1afc5b7e3ac6db55d1": (0, "Produk sesuai iklan dan tiba tepat waktu."),
    "19e33f0786885dcf62a875bf5fc1b3f3": (1, "Pembeli mengeluarkan biaya tambahan untuk kemasan di kantor pos."),
    "13b7331f53684efbf758aa353c16ba3b": (1, "Nama penerima pada informasi pengiriman tidak sesuai."),
    "ee49aa5583df0eaab10299357d126386": (0, "Pujian produk."),
    "18f39cbc016f34a22c870ef03cba5641": (1, "Kemasan tidak memadai dan produk tidak terlindungi selama pengiriman."),
    "4bd68cb4a5f7a692f05af3eb298c4039": (1, "Kemasan rusak dan segel produk terbuka saat diterima."),
    "1904f9d81f67036679dca4b431f11a46": (0, "Aksesori produk berbeda dari foto."),
    "43a23a9a05a87ff4d46b5b18829fe9ae": (0, "Pujian produk."),
    "79e142ec7dc9b52c689db4d43c06e63b": (0, "Pujian umum."),
    "70d5edd4381ab253c2c35262ca31386d": (0, "Tidak ada keluhan."),
    "1f4fa11d9dacb1139e8e79ea0cefef86": (0, "Masalah kondisi ban, bukan pengiriman."),
    "d6bda96d49a85683ae8632732fb071c6": (0, "Pujian produk."),
    "2a8cb6405aee52f3b246ccae8bd4fe11": (0, "Pujian umum."),
    "f0865a20899e4f5c8c93070b298ed6a3": (0, "Produk diterima sesuai tenggat."),
    "18eb4d832e52cddbe2f64a22e306b8d2": (0, "Isi produk tidak sesuai ekspektasi, bukan masalah pengiriman."),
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
    raise ValueError(
        f"Seharusnya 25 baris, ditemukan {updated}. File tidak ditulis."
    )

with path.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("BATCH 2 TERSIMPAN")
print("Baris diperbarui:", updated)
print("Label 1:", sum(r["label_manual"] == "1" for r in rows))
print("Label 0:", sum(r["label_manual"] == "0" for r in rows))
print("Belum dianotasi:", sum(not r["label_manual"] for r in rows))
