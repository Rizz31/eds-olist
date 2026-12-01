# Verifikasi Fase 3 — Ekstraksi dan Integrasi Data Cuaca

## 1. Tujuan

Fase 3 bertujuan mengambil data cuaca historis dari Open-Meteo Archive API, menyimpannya dalam snapshot yang dapat direproduksi, kemudian memuat data tersebut ke tabel staging dan data warehouse.

## 2. Sumber dan Parameter Data

Sumber data: Open-Meteo Archive API.

Lokasi representatif: 27 state tujuan pengiriman di Brasil, berdasarkan data transaksi Olist.

Periode: 4 September 2016 sampai 17 Oktober 2018.

Zona waktu: America/Sao_Paulo.

Variabel cuaca:
- Precipitation sum (mm)
- Mean temperature (°C)
- Maximum wind speed (km/h)

Koordinat representatif setiap state dihitung melalui rata-rata koordinat per ZIP code, kemudian dirata-ratakan kembali pada tingkat state. Pendekatan ini mengurangi dominasi ZIP code yang memiliki jumlah titik geolokasi lebih banyak.

Koordinat tersebut merupakan titik representatif statistik, bukan centroid geografis resmi.

## 3. Hasil Ekstraksi

Total state: 27.

Jumlah tanggal per state: 774.

Total data: 20.898 baris.

HTTP request aktual: 27.

Mode ekstraksi: LIVE.

Snapshot utama: `data/snapshots/open_meteo/weather_daily.csv`.

Manifest: `data/snapshots/open_meteo/weather_manifest.json`.

SHA256:

`7b3df2459f80089741454233cb6ea0e6531db3f5be5174e929c652247e302efd`

Tidak ditemukan nilai NULL pada ketiga variabel cuaca.

## 4. Pengujian Reproducible

Perintah:

`python -m etl.extract_weather --reproducible`

Hasil:
- API request: 0
- Snapshot rows: 20.898
- SHA256 sesuai dengan snapshot
- Status: PASS

Pengujian membuktikan bahwa snapshot dapat dibaca ulang tanpa mengambil data dari API.

## 5. Pemuatan Data

Data dimuat menggunakan `etl/load_weather.py`.

Tabel staging: `staging.weather_raw`.

Tabel warehouse: `dwh.fact_cuaca_harian`.

Hasil pemuatan:
- Snapshot rows: 20.898
- Staging rows: 20.898
- Fact rows: 20.898
- Fact inserted: 20.898

Data fact menggunakan grain satu baris per kombinasi lokasi dan tanggal, dengan sumber `open-meteo`.

## 6. Hasil Audit Database

Hasil pemeriksaan:
- Staging berisi 20.898 baris.
- Fact berisi 20.898 baris.
- Cakupan 27 state.
- Setiap tabel memiliki 20.898 pasangan unik state-tanggal.
- Rentang tanggal sesuai dengan snapshot.
- NULL hujan: 0.
- NULL suhu: 0.
- NULL angin: 0.
- Duplikasi fact: 0.

Status audit integritas: PASS.

## 7. Keterbatasan

Data cuaca menggunakan satu koordinat representatif untuk setiap state. Brasil memiliki wilayah geografis yang luas sehingga kondisi cuaca pada satu titik tidak selalu menggambarkan seluruh wilayah state tersebut.

Data historis Olist juga berasal dari periode 2016–2018. Analisis tidak boleh dianggap sebagai gambaran kondisi cuaca atau performa pengiriman saat ini.

Data cuaca hanya digunakan sebagai variabel pendukung analisis keterlambatan. Hubungan statistik yang ditemukan tidak otomatis membuktikan hubungan sebab-akibat.

## 8. Atribusi Sumber

Weather data by Open-Meteo.com.

Sumber: https://open-meteo.com/

Lisensi data: CC BY 4.0.

Data telah diproses dan disimpan kembali dalam format snapshot CSV untuk kebutuhan proyek.

## 9. Status Fase

Ekstraksi LIVE: PASS.

Snapshot dan checksum: PASS.

Pengujian reproducible: PASS.

Load staging: PASS.

Load fact table: PASS.

Audit integritas: PASS.

Pengujian idempotensi: menunggu verifikasi eksekusi ulang.

Status akhir fase: menunggu pengujian idempotensi.
