
import csv
from pathlib import Path

src = Path("data/export/sampel_label_100.csv")
dst = Path("data/export/sampel_label_100_annotated.csv")

# Keluhan yang berkaitan dengan pengiriman atau barang yang tidak lengkap
keluhan = {
    "1baafdbda29613148a2517059b996b95":
        "1|Hanya menerima 1 dari 6 kursi dan warna barang juga salah; keluhan jumlah kiriman tidak lengkap.",
    "30bef37a80d21494c619aea50b367550":
        "1|Barang belum diterima, melewati tanggal perkiraan, dan belum dikirim oleh penjual.",
    "466fa6875c92ccd8425b0a91a8d1a771":
        "1|Membayar 2 barang tetapi hanya menerima 1; kiriman tidak lengkap.",
    "468edfd1aeeeef023e6bba4943f2cdfb":
        "1|Masih menunggu pengiriman, batas waktu sudah lewat, dan paket tertahan di kantor pos.",
    "54a33eb07a24da26f790d99fa2adfd7c":
        "1|Sudah lama menunggu; mendapat informasi bahwa pesanan belum dikirim.",
    "61bc37c42c68767e75243b8c2061f5aa":
        "1|Produk tidak kunjung datang hingga pembeli membatalkan pesanan; belum menerima informasi pengembalian dana.",
    "621f567448cbf2281b22381247c491ca":
        "1|Produk belum diterima sejak dibeli pada Februari; pembeli mempertanyakan status pengiriman.",
    "7a415e8280c3ae4d608481124c4f5d62":
        "1|Masih menunggu pengiriman meskipun mengalami beberapa kendala.",
    "8109255ed5f9ea90f254fa8c5d80bde0":
        "1|Hanya sebagian barang yang diterima; barang lainnya belum dikirim.",
    "8125fe0b0c7e59423a24402d9cb3ad85":
        "1|Barang belum diterima dan pengiriman disebut sangat terlambat.",
    "8e5a8b1f6cf7513edaf3bf7c5573ebf4":
        "1|Pembeli menyatakan kualitas layanan pengiriman mengecewakan.",
    "9fcf3a22a927c64dc1d0c8744634bf09":
        "1|Pembeli menyatakan tidak menerima paket.",
    "a0ea6346d58826effd37d95c04e7feaa":
        "1|Barang tiba sesuai batas waktu, tetapi pembeli mengeluhkan waktu pengiriman yang terlalu lama.",
    "b47f53f735ee76b0f07d10b4525d564e":
        "1|Pembeli sudah dua kali mengalami masalah dengan pengiriman.",
    "bc0ce3adf08cf5e5c91ca98d2fa6f27d":
        "1|Pembeli mengalami masalah pengiriman karena wilayah berisiko dan meminta opsi pengambilan di toko.",
    "bcf5665129063675d2d1006d95d3c813":
        "1|Paket dicuri dari kendaraan kantor pos dan barang pengganti masih belum diterima.",
    "d6facb241e387bcff2026c6cc25eaf68":
        "1|Pembeli mengeluhkan barang tidak diterima dan tidak ada pihak yang memberi penjelasan tentang keterlambatan.",
    "d75cb3755738c4ae466303358f97bc55":
        "1|Dari beberapa barang yang dipesan, hanya sebagian yang diterima; barang lain belum lengkap.",
    "d917b61df82dea35fe77a6dd3f6022e3":
        "1|Memesan dua barang tetapi hanya satu yang sampai.",
}

with src.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

if len(rows) != 100:
    raise ValueError(f"Jumlah data bukan 100, ditemukan {len(rows)} baris. File tidak ditulis.")

for row in rows:
    order_id = row["order_id"]

    if order_id in keluhan:
        label, note = keluhan[order_id].split("|", 1)
        row["label_manual"] = label
        row["catatan_label"] = note
    else:
        row["label_manual"] = "0"
        row["catatan_label"] = (
            "Tidak ditemukan keluhan pengiriman yang jelas. "
            "Komentar berisi pujian, kondisi produk, atau masalah non-pengiriman."
        )

with dst.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "order_id",
            "review_id",
            "review_creation_date",
            "review_comment_message",
            "label_manual",
            "catatan_label",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

positif = sum(row["label_manual"] == "1" for row in rows)
negatif = sum(row["label_manual"] == "0" for row in rows)

print("ANOTASI SELESAI")
print("Total data :", len(rows))
print("Keluhan (1):", positif)
print("Bukan (0)  :", negatif)
print("Output     :", dst)
