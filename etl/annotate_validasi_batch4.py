
import csv
from pathlib import Path

path = Path("data/export/sampel_validasi_100.csv")

labels = {
    "ab2f2b70a35105e169d9fba7a65d3ac0": (0, "Barang tiba lebih awal dan kondisi sesuai."),
    "f7e4c800bc4e2657a17f2928328fb74d": (0, "Kemasan baik dan barang tiba lebih awal."),
    "21f1d47d575b225fabd423c4282b73f4": (0, "Kerusakan pada kursi, bukan masalah pengiriman."),
    "93fa3ccf2f8069af481c6634299a29f1": (0, "Produk berjamur."),
    "33e13c48e5883f2a3ae2269bf57650c7": (0, "Keluhan layanan toko, bukan pengiriman."),
    "23152da25fd8a3154b39fea912376a07": (0, "Ketidaksesuaian nilai faktur."),
    "3ee6e5e6102ff07835f4a20e28caf3c7": (0, "Barang tiba tepat waktu dan dalam kondisi baik."),
    "ec02fe36bde29efb02d86ad842b6f512": (0, "Produk tiba dalam kondisi sempurna."),
    "7ec00b7266a2e8826ba86a7509fb7939": (1, "Ongkos kirim dianggap terlalu mahal."),
    "2cee7217cf66ac4e8027f60d3b105524": (0, "Informasi ukuran produk tidak tersedia."),
    "dbf13fbeffe18a8079ff256049421669": (0, "Pujian terhadap produk."),
    "af61c5af747aeb578b7e5a08250ed6f2": (0, "Produk sesuai dan tiba tepat waktu."),
    "b68657d2b49e65f89329eebfa2742203": (1, "Keluhan keterlambatan layanan kurir."),
    "f1c1c3cfd14f75b7475d7df0d341d99c": (0, "Pujian terhadap material produk."),
    "0ef716d86b77c7bf750b25ef9249d193": (0, "Kualitas produk mengecewakan."),
    "3b9de7cf25713aac3ab7e5cc48d83983": (0, "Pujian terhadap pengiriman."),
    "00f9b6769c6648ac08bf43081d1f2b07": (1, "Pelanggan harus mengambil sendiri paket meskipun membayar ongkos kirim."),
    "2bb80d6b50b07a73fb5a18dffecbd3ce": (1, "Pengiriman dirasakan terlalu lama meskipun masih dalam estimasi."),
    "32d56cb1bbbd589167889e0c84057efe": (0, "Pujian umum."),
    "336ef87a9f46bbd3c3f542af792c1644": (0, "Ukuran produk tidak sesuai ekspektasi."),
    "06c31507077733735c9c4593fec6e386": (0, "Pujian produk."),
    "8b4b9c5ca102be3acc343372eac85e12": (0, "Produk diterima sesuai kesepakatan dan tenggat."),
    "30833901a5dd334649ed9090a103fc35": (0, "Barang tiba lebih awal."),
    "dad751910ee8793efe38a28bd04cf1d8": (0, "Pengiriman cepat dan produk benar."),
    "ccec592b58e122dc2bfc2305152d9603": (1, "Salah satu dari dua set seprai tidak diterima."),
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

print("BATCH 4 TERSIMPAN")
print("Baris diperbarui:", updated)
print("Label 1:", sum(r["label_manual"] == "1" for r in rows))
print("Label 0:", sum(r["label_manual"] == "0" for r in rows))
print("Belum dianotasi:", sum(not r["label_manual"] for r in rows))
