
## Persiapan Lingkungan dan Verifikasi Sumber Data

**Nama Proyek:** Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist)

**Tahap:** Fase 0 — Persiapan Lingkungan dan Verifikasi Sumber Data  
**Tanggal pelaksanaan:** 1 Desember 2026  
**Status:** SELESAI

---

# 1. Tujuan Fase 0

Fase 0 merupakan tahap persiapan sebelum pembangunan sistem Enterprise Data System dimulai. Fokus utamanya adalah memastikan lingkungan teknis siap digunakan, sumber data dapat diakses, format data sesuai dengan kebutuhan proyek, serta hasil pengambilan data dapat disimpan dan diperiksa kembali.

Proyek ini menggabungkan beberapa jenis data, yaitu data transaksi e-commerce, ulasan pelanggan, dan data cuaca historis. Sumber utama transaksi dan ulasan berasal dari Brazilian E-Commerce Public Dataset by Olist, sedangkan data cuaca historis diperoleh melalui Open-Meteo Historical Weather API. BMKG digunakan sebagai sumber tambahan untuk demonstrasi pengambilan prakiraan cuaca dari layanan lokal Indonesia.

Ada tiga aspek utama yang diperiksa dalam fase ini: ketersediaan dan kelengkapan sumber data, kesesuaian struktur data dengan kebutuhan analisis, serta kesiapan lingkungan teknis untuk menyimpan dan mengolah data.

Fase 0 tidak mencakup transformasi data, integrasi ke data warehouse, pembangunan pipeline ELT, maupun analisis risiko keterlambatan pengiriman. Pekerjaan tersebut menjadi bagian dari fase berikutnya.

# 2. Ringkasan Status Verifikasi

|Komponen|Status|Keterangan|
|---|---|---|
|Docker Desktop|TERVERIFIKASI|Docker Engine berhasil dijalankan|
|WSL2|TERVERIFIKASI|Ubuntu menggunakan WSL versi 2|
|PostgreSQL 16|TERVERIFIKASI|Container berjalan dan menerima koneksi|
|Kaggle CLI|TERVERIFIKASI|Instalasi dan autentikasi berhasil|
|Dataset Olist|TERVERIFIKASI|Sembilan file CSV tersedia|
|Lisensi Olist|TERVERIFIKASI|CC BY-NC-SA 4.0|
|SHA-256 Olist|TERVERIFIKASI|9 dari 9 file berstatus MATCH|
|Open-Meteo Historical API|TERVERIFIKASI|Respons berhasil diproses|
|Variabel Open-Meteo|TERVERIFIKASI|Tiga variabel cuaca tersedia|
|Snapshot Open-Meteo|TERVERIFIKASI|31 data harian tersimpan|
|BMKG Forecast API|TERVERIFIKASI|Enam wilayah berhasil diuji|
|Struktur JSON BMKG|TERVERIFIKASI|Respons berhasil diparsing|
|Snapshot BMKG|TERVERIFIKASI|Enam dari enam file valid|
|Git repository|TERVERIFIKASI|Repository berhasil diinisialisasi|
|Proteksi `.env`|TERVERIFIKASI|File diabaikan oleh Git|
|Dokumentasi sumber|SELESAI|Tersimpan pada `docs/verifikasi_sumber.md`|
|Integrasi seluruh sumber|BELUM DILAKUKAN|Masuk fase implementasi berikutnya|

**Catatan:** Status terverifikasi berarti pengujian yang relevan telah dilakukan dan hasilnya diperiksa berdasarkan output yang diperoleh selama pengerjaan.

# 3. Persiapan Lingkungan Teknis

## 3.1 Docker Desktop dan WSL2

Docker digunakan untuk menjalankan PostgreSQL dalam container. Pendekatan ini dipilih agar lingkungan database lebih mudah dikelola dan dapat direproduksi ketika proyek dijalankan kembali.

Docker Desktop telah dipasang dan berhasil dijalankan pada Windows dengan WSL2 sebagai backend.

Informasi teknis yang diperiksa sebelumnya:

|Komponen|Hasil|
|---|---|
|Docker Client|29.10.1|
|Docker Server|29.10.1|
|Docker Context|`desktop-linux`|
|Docker Compose|v5.8.1|
|Backend|Docker Desktop dengan WSL2|
|Kernel|6.18.58.1-microsoft-standard-WSL2|
|Arsitektur|x86_64|
|CPU terdeteksi|12|
|Memori terdeteksi|7.612 GiB|

Distribusi Linux yang terdaftar pada WSL adalah Ubuntu dengan versi WSL 2. Pada saat pemeriksaan, status distribusi Ubuntu menunjukkan `Stopped`.

Kondisi tersebut bukan kesalahan. Distribusi WSL tidak harus selalu berjalan secara manual karena Docker Desktop dapat mengelola backend WSL2-nya sendiri.

### Kendala konfigurasi PATH

Pada awal konfigurasi, terminal Antigravity tidak mengenali perintah `docker`. Pesan yang muncul:

```
docker : The term 'docker' is not recognized
```

Pemeriksaan melalui Windows PowerShell menunjukkan Docker sebenarnya sudah terpasang. Lokasi executable ditemukan pada:

```
C:\Users\USER\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe
```

Masalah berasal dari PATH terminal yang belum memuat direktori tersebut.

Solusi sementara:

```
$env:Path += ";C:\Users\USER\AppData\Local\Programs\DockerDesktop\resources\bin"
```

Setelah direktori ditambahkan, Docker CLI dapat digunakan kembali.

Penambahan PATH menggunakan `$env:Path` hanya berlaku pada sesi terminal tersebut. Jika terminal baru kembali tidak mengenali Docker, direktori perlu ditambahkan secara permanen melalui Environment Variables Windows.

## 3.2 PostgreSQL 16 melalui Docker

PostgreSQL digunakan sebagai database utama proyek.

Rancangan penyimpanan menggunakan dua schema utama, yaitu `staging` untuk data hasil pemuatan awal dan `dwh` untuk data yang telah ditransformasikan menjadi struktur data warehouse.

Konfigurasi container:

|Komponen|Nilai|
|---|---|
|Image|`postgres:16`|
|Container|`eds_olist_postgres`|
|Database|`eds_olist`|
|User|`eds_admin`|
|Port host|`5432`|
|Volume|`postgres_data`|

Konfigurasi Docker disimpan dalam `docker-compose.yml`, sedangkan nilai konfigurasi lokal dan kredensial dibaca dari `.env`.

### Pengujian koneksi PostgreSQL

Pemeriksaan container dilakukan dengan:

```
docker compose ps
```

Pemeriksaan kesiapan database:

```
docker exec eds_olist_postgres pg_isready -U eds_admin -d eds_olist
```

Hasil:

```
/var/run/postgresql:5432 - accepting connections
```

Output tersebut menunjukkan bahwa PostgreSQL di dalam container aktif dan siap menerima koneksi pada saat pengujian.

Perintah `docker exec` menjalankan perintah di dalam container yang sedang berjalan. Program `pg_isready` digunakan untuk memeriksa kesiapan server PostgreSQL. Parameter `-U` menentukan user database, sedangkan `-d` menentukan database yang diperiksa.

**Status: TERVERIFIKASI.**

## 3.3 Git Repository dan Keamanan Konfigurasi

Git digunakan untuk pengelolaan versi kode dan dokumentasi proyek.

Pada awal pemeriksaan, direktori `.git` belum tersedia. Repository kemudian dibuat menggunakan:

```
git init
```

Hasil:

```
Initialized empty Git repository in C:/Users/USER/Desktop/Proyek_Enterprise_Data_System/.git/
```

Perintah `git init` sempat dijalankan kembali dan menghasilkan pesan:

```
Reinitialized existing Git repository
```

Pesan tersebut tidak menunjukkan kegagalan. Git hanya mendeteksi bahwa repository sudah tersedia.

### Pemeriksaan `.env`

File `.env` digunakan untuk menyimpan konfigurasi lokal yang dapat mencakup kredensial database. File tersebut tidak boleh ikut diunggah ke repository publik.

Pemeriksaan dilakukan dengan:

```
git check-ignore .env
```

Hasil pemeriksaan dikonfirmasi aman oleh pengguna. Artinya, `.env` sudah diabaikan berdasarkan aturan `.gitignore`.

File `.env.example` tetap disediakan sebagai template konfigurasi tanpa nilai rahasia.

**Status: TERVERIFIKASI.**

# 4. Verifikasi Dataset Utama Olist

## 4.1 Identitas Sumber

Dataset utama proyek menggunakan Brazilian E-Commerce Public Dataset by Olist.

Sumber resmi pada Kaggle:

[https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Dataset ini berisi informasi aktivitas transaksi e-commerce di Brasil, mencakup pelanggan, penjual, produk, pesanan, pembayaran, item pesanan, ulasan pelanggan, serta informasi geografis.

Dataset dipilih karena hubungan antartabelnya dapat digunakan untuk membangun data warehouse berbentuk star schema dan mendukung analisis keterlambatan pengiriman.

Informasi yang relevan mencakup waktu pembelian, estimasi pengiriman, waktu barang diterima pelanggan, lokasi pelanggan, lokasi penjual, serta skor dan komentar ulasan.

**Batasan geografis:** Dataset Olist berasal dari Brasil, bukan Indonesia. Penggunaan Olist merupakan keputusan metodologis karena dataset tersebut menyediakan struktur transaksi historis yang sesuai dengan kebutuhan proyek. Hasil analisis tidak boleh langsung dianggap mewakili kondisi e-commerce Indonesia.

## 4.2 Autentikasi Kaggle CLI

Pengunduhan dilakukan menggunakan Kaggle CLI agar proses pengambilan dataset dapat dicatat dan diulang.

Instalasi:

```
py -m pip install kaggle
```

Pada proses awal, token API Kaggle yang dibuat bukan format legacy sehingga file `kaggle.json` belum tersedia.

Solusi yang digunakan adalah membuat Legacy API Key melalui pengaturan akun Kaggle pada bagian API.

File kemudian ditemukan di:

```
C:\Users\USER\Downloads\kaggle.json
```

File dipindahkan ke direktori konfigurasi Kaggle:

```
%USERPROFILE%\.kaggle\kaggle.json
```

Perintah yang digunakan:

```
mkdir "%USERPROFILE%\.kaggle"

copy "%USERPROFILE%\Downloads\kaggle.json" "%USERPROFILE%\.kaggle\kaggle.json"

icacls "%USERPROFILE%\.kaggle\kaggle.json" /inheritance:r

icacls "%USERPROFILE%\.kaggle\kaggle.json" /grant:r "%USERNAME%:R"
```

Hak akses file dibatasi agar kredensial tidak mudah dibaca oleh pengguna lain melalui pewarisan izin sebelumnya.

Autentikasi diuji menggunakan:

```
py -m kaggle datasets list -s olist
```

Hasil pencarian menampilkan:

```
olistbr/brazilian-ecommerce
```

Judul dataset:

```
Brazilian E-Commerce Public Dataset by Olist
```

Informasi yang ditampilkan Kaggle pada saat pencarian:

|Informasi|Nilai|
|---|---|
|Identitas dataset|`olistbr/brazilian-ecommerce`|
|Ukuran yang ditampilkan|44,717,580 bytes|
|Tanggal pembaruan yang ditampilkan|2021-10-01|

**Status: TERVERIFIKASI.**

File `kaggle.json` mengandung kredensial API dan tidak boleh dimasukkan ke GitHub, dibagikan, atau dicantumkan dalam dokumentasi publik.

## 4.3 Proses Pengunduhan Dataset

Direktori proyek:

```
C:\Users\USER\Desktop\Proyek_Enterprise_Data_System
```

Pengunduhan dilakukan menggunakan:

```
cd C:\Users\USER\Desktop\Proyek_Enterprise_Data_System

New-Item -ItemType Directory -Force .\data\raw

py -m kaggle datasets download -d olistbr/brazilian-ecommerce -p .\data\raw --unzip
```

Parameter `-d` menunjukkan identitas dataset Kaggle, `-p` menentukan direktori tujuan, dan `--unzip` meminta Kaggle CLI mengekstrak arsip setelah pengunduhan.

Sembilan file CSV berhasil tersedia pada direktori `data/raw/`.

## 4.4 Daftar File Dataset

|No.|Nama File|Fungsi Data|
|---|---|---|
|1|`olist_customers_dataset.csv`|Informasi pelanggan|
|2|`olist_geolocation_dataset.csv`|Koordinat geografis berdasarkan kode pos|
|3|`olist_order_items_dataset.csv`|Rincian item dalam pesanan|
|4|`olist_order_payments_dataset.csv`|Informasi pembayaran|
|5|`olist_order_reviews_dataset.csv`|Skor dan komentar ulasan|
|6|`olist_orders_dataset.csv`|Informasi utama pesanan dan timestamp pengiriman|
|7|`olist_products_dataset.csv`|Informasi produk|
|8|`olist_sellers_dataset.csv`|Informasi penjual|
|9|`product_category_name_translation.csv`|Terjemahan kategori produk|

Daftar tersebut telah dicocokkan dengan isi direktori `data/raw/`.

## 4.5 Struktur Kolom yang Relevan

Beberapa kolom penting yang akan digunakan pada fase implementasi adalah sebagai berikut.

### Tabel `orders`

|Kolom|Keterangan|
|---|---|
|`order_id`|Identitas pesanan|
|`customer_id`|Identitas pelanggan|
|`order_status`|Status pesanan|
|`order_purchase_timestamp`|Waktu pembelian|
|`order_approved_at`|Waktu persetujuan pembayaran|
|`order_delivered_carrier_date`|Waktu barang diserahkan kepada pihak pengiriman|
|`order_delivered_customer_date`|Waktu barang diterima pelanggan|
|`order_estimated_delivery_date`|Estimasi waktu barang diterima|

Kolom tanggal penerimaan aktual dan tanggal estimasi menjadi dasar penentuan keterlambatan.

Rancangan aturan analisis:

```
Terlambat:
order_delivered_customer_date > order_estimated_delivery_date

Tepat waktu:
order_delivered_customer_date <= order_estimated_delivery_date
```

Pesanan yang belum memiliki tanggal penerimaan aktual tidak boleh otomatis diberi label tepat waktu atau terlambat. Kasus tersebut perlu ditangani secara terpisah melalui pemeriksaan kualitas data.

### Tabel `order_reviews`

|Kolom|Keterangan|
|---|---|
|`review_id`|Identitas ulasan|
|`order_id`|Identitas pesanan|
|`review_score`|Skor ulasan 1–5|
|`review_comment_title`|Judul komentar|
|`review_comment_message`|Isi komentar|
|`review_creation_date`|Tanggal pembuatan ulasan|
|`review_answer_timestamp`|Waktu respons ulasan|

Tabel ini digunakan untuk mengukur kepuasan pelanggan dan mengeksplorasi komentar yang berkaitan dengan pengiriman.

Komentar berbahasa Portugis akan diperlakukan sebagai data teks tidak terstruktur. Penyaringan keluhan pengiriman direncanakan menggunakan pendekatan kata kunci yang diperiksa secara manual. Proyek tidak akan mengklaim menggunakan model klasifikasi bahasa apabila model tersebut tidak benar-benar diterapkan.

### Tabel `customers`

|Kolom|Keterangan|
|---|---|
|`customer_id`|Identitas pelanggan dalam pesanan|
|`customer_unique_id`|Identitas unik pelanggan|
|`customer_zip_code_prefix`|Awalan kode pos pelanggan|
|`customer_city`|Kota pelanggan|
|`customer_state`|Negara bagian pelanggan|

### Tabel `sellers`

|Kolom|Keterangan|
|---|---|
|`seller_id`|Identitas penjual|
|`seller_zip_code_prefix`|Awalan kode pos penjual|
|`seller_city`|Kota penjual|
|`seller_state`|Negara bagian penjual|

### Tabel `geolocation`

|Kolom|Keterangan|
|---|---|
|`geolocation_zip_code_prefix`|Awalan kode pos|
|`geolocation_lat`|Koordinat lintang|
|`geolocation_lng`|Koordinat bujur|
|`geolocation_city`|Kota|
|`geolocation_state`|Negara bagian|

Data geografis akan digunakan sebagai dasar estimasi jarak antara lokasi penjual dan pelanggan. Pemetaan kode pos ke koordinat perlu diperiksa lebih lanjut karena satu kode pos dapat memiliki lebih dari satu catatan koordinat.

### Tabel `order_items`

|Kolom|Keterangan|
|---|---|
|`order_id`|Identitas pesanan|
|`product_id`|Identitas produk|
|`seller_id`|Identitas penjual|
|`shipping_limit_date`|Batas waktu penyerahan barang|
|`price`|Harga produk|
|`freight_value`|Biaya pengiriman|

Tabel ini menghubungkan pesanan dengan produk dan penjual. Satu pesanan dapat memiliki beberapa item sehingga proses join harus memperhatikan kemungkinan perubahan jumlah baris.

## 4.6 Lisensi Dataset

Informasi lisensi pada halaman Kaggle telah diperiksa.

Lisensi yang tercantum:

**CC BY-NC-SA 4.0**

Referensi:

[https://creativecommons.org/licenses/by-nc-sa/4.0/](https://creativecommons.org/licenses/by-nc-sa/4.0/)

Makna lisensi:

- **BY (Attribution):** Pengguna wajib memberikan atribusi kepada sumber.
    
- **NC (NonCommercial):** Penggunaan tidak boleh ditujukan untuk tujuan komersial.
    
- **SA (ShareAlike):** Karya turunan yang dibagikan harus mengikuti ketentuan lisensi yang sama atau kompatibel.
    

Implikasinya, sumber Olist dan tautan Kaggle perlu dicantumkan pada dokumentasi serta laporan. Penggunaan dan distribusi hasil adaptasi harus memperhatikan pembatasan lisensi tersebut.

## 4.7 Pembuatan dan Verifikasi SHA-256 Checksum

Checksum dibuat untuk memastikan file CSV yang telah diunduh tidak berubah tanpa diketahui.

SHA-256 menghasilkan nilai hash berdasarkan isi file. Perubahan isi file akan menghasilkan nilai hash yang berbeda.

Perintah pembuatan checksum:

```
$files = Get-ChildItem .\data\raw -Filter *.csv | Sort-Object Name

$files | ForEach-Object {
    $hash = Get-FileHash $_.FullName -Algorithm SHA256
    "$($hash.Hash)  $($_.Name)"
} | Set-Content .\data\raw\CHECKSUMS.txt
```

Hasil disimpan pada:

```
data/raw/CHECKSUMS.txt
```

Setelah checksum dibuat, dilakukan pemeriksaan ulang terhadap seluruh file CSV menggunakan nilai hash yang tersimpan.

Hasil pemeriksaan aktual:

|File|Status|
|---|---|
|`olist_customers_dataset.csv`|MATCH|
|`olist_geolocation_dataset.csv`|MATCH|
|`olist_order_items_dataset.csv`|MATCH|
|`olist_order_payments_dataset.csv`|MATCH|
|`olist_order_reviews_dataset.csv`|MATCH|
|`olist_orders_dataset.csv`|MATCH|
|`olist_products_dataset.csv`|MATCH|
|`olist_sellers_dataset.csv`|MATCH|
|`product_category_name_translation.csv`|MATCH|

**Hasil: 9 dari 9 file berstatus MATCH.**

Tidak ditemukan ketidaksesuaian antara checksum yang tercatat dan hasil perhitungan ulang.

Checksum digunakan untuk menjaga integritas data mentah, membandingkan file antarperangkat atau antarversi, mendukung reproducibility, dan menjadi bukti bahwa file yang akan diproses sesuai dengan versi yang telah diverifikasi.

**Status: TERVERIFIKASI.**

# 5. Verifikasi Open-Meteo Historical Weather API

## 5.1 Identitas Sumber

Open-Meteo Historical Weather API digunakan untuk mengambil data cuaca historis berdasarkan koordinat geografis dan rentang tanggal tertentu.

Dokumentasi resmi:

[https://open-meteo.com/en/docs/historical-weather-api](https://open-meteo.com/en/docs/historical-weather-api)

Endpoint:

```
https://archive-api.open-meteo.com/v1/archive
```

Sumber ini digunakan untuk memperoleh informasi cuaca historis yang dapat dikaitkan dengan lokasi tujuan pengiriman pada dataset Olist.

Penggunaan data cuaca bertujuan menguji apakah kondisi cuaca memiliki hubungan atau asosiasi dengan keterlambatan pengiriman. Hasil analisis tidak boleh ditafsirkan sebagai bukti bahwa cuaca secara langsung menyebabkan keterlambatan.

## 5.2 Alasan Pemilihan Open-Meteo

Open-Meteo menyediakan API historis yang dapat diakses melalui permintaan HTTP menggunakan parameter koordinat, tanggal awal, tanggal akhir, variabel cuaca, dan zona waktu.

Data historis diperlukan karena periode transaksi Olist berada pada rentang tahun 2016–2018. Data cuaca yang digunakan nantinya harus memiliki tanggal yang sesuai dengan transaksi.

Untuk menjaga reproducibility, hasil API disimpan sebagai snapshot JSON. Dengan cara tersebut, pipeline dapat menggunakan data yang sama tanpa harus selalu mengambil ulang data dari internet.

## 5.3 Pengujian Endpoint

Lokasi pengujian:

|Parameter|Nilai|
|---|---|
|Kota|São Paulo|
|Negara|Brasil|
|Latitude|-23.5505|
|Longitude|-46.6333|
|Zona waktu|America/Sao_Paulo|
|Tanggal awal|2018-01-01|
|Tanggal akhir|2018-01-31|

Lokasi São Paulo digunakan sebagai titik uji awal untuk memastikan endpoint dan struktur respons API berfungsi.

### Permintaan pertama

Pengujian awal menggunakan variabel curah hujan harian:

```
curl.exe -G "https://archive-api.open-meteo.com/v1/archive" `
  --data-urlencode "latitude=-23.5505" `
  --data-urlencode "longitude=-46.6333" `
  --data-urlencode "start_date=2018-01-01" `
  --data-urlencode "end_date=2018-01-31" `
  --data-urlencode "daily=precipitation_sum" `
  --data-urlencode "timezone=America/Sao_Paulo"
```

Permintaan berhasil dan respons diterima.

### Permintaan kedua

Pengujian kemudian diperluas untuk mengambil tiga variabel cuaca harian:

```
curl.exe -G "https://archive-api.open-meteo.com/v1/archive" `
  --data-urlencode "latitude=-23.5505" `
  --data-urlencode "longitude=-46.6333" `
  --data-urlencode "start_date=2018-01-01" `
  --data-urlencode "end_date=2018-01-31" `
  --data-urlencode "daily=precipitation_sum,temperature_2m_mean,wind_speed_10m_max" `
  --data-urlencode "timezone=America/Sao_Paulo" `
  -o .\data\snapshots\open_meteo\sao_paulo_2018_01.json
```

File respons disimpan pada:

```
data/snapshots/open_meteo/sao_paulo_2018_01.json
```

Ukuran file yang dilaporkan dari proses pengunduhan terakhir adalah 1.272 bytes.

## 5.4 Variabel Cuaca yang Berhasil Diperoleh

|Variabel|Satuan|Keterangan|
|---|---|---|
|`precipitation_sum`|mm|Total curah hujan harian|
|`temperature_2m_mean`|°C|Rata-rata temperatur pada ketinggian 2 meter|
|`wind_speed_10m_max`|km/h|Kecepatan angin maksimum pada ketinggian 10 meter|

Ketiga variabel berhasil dikembalikan oleh API untuk parameter lokasi dan periode pengujian tersebut.

## 5.5 Pemeriksaan Respons JSON

Respons diperiksa menggunakan PowerShell:

```
$json = Get-Content .\data\snapshots\open_meteo\sao_paulo_2018_01.json -Raw | ConvertFrom-Json

$json.daily_units

$json.daily.time.Count

$json.daily | Format-List
```

Hasil pemeriksaan:

|Pemeriksaan|Hasil|
|---|---|
|Format respons|JSON|
|Jumlah data harian|31|
|Variabel curah hujan|Tersedia|
|Variabel temperatur rata-rata|Tersedia|
|Variabel kecepatan angin maksimum|Tersedia|
|Satuan variabel|Tersedia pada `daily_units`|

Jumlah 31 data harian sesuai dengan rentang 1 Januari sampai 31 Januari 2018.

Contoh nilai yang tampil pada hasil pemeriksaan:

```
precipitation_sum   : {1.60, 1.10, 3.40, 0.00...}
temperature_2m_mean : {22.5, 22.2, 21.2, 20.9...}
wind_speed_10m_max  : {20.2, 28.8, 24.5, 20.6...}
```

Nilai tersebut merupakan contoh bagian awal respons, bukan ringkasan statistik seluruh bulan.

Pada tampilan PowerShell, satuan temperatur sempat muncul sebagai `Â°C`. Hal ini merupakan masalah interpretasi encoding pada tampilan terminal, bukan bukti bahwa isi JSON rusak. Respons tetap berhasil dibaca menggunakan `ConvertFrom-Json`.

## 5.6 Penyimpanan Snapshot

Snapshot disimpan pada:

```
data/
└── snapshots/
    └── open_meteo/
        └── sao_paulo_2018_01.json
```

Penyimpanan snapshot bertujuan mengurangi ketergantungan pada koneksi internet ketika pipeline dijalankan ulang, menjaga input eksperimen tetap sama, mempermudah audit sumber data, serta mendukung mode `REPRODUCIBLE`.

Snapshot ini masih merupakan data pengujian untuk satu titik koordinat dan satu bulan. Data tersebut belum mewakili seluruh lokasi pelanggan atau keseluruhan periode transaksi Olist.

**Status: TERVERIFIKASI untuk endpoint, parameter, tiga variabel, dan snapshot pengujian.**

# 6. Verifikasi BMKG Forecast API

## 6.1 Tujuan Penggunaan BMKG

BMKG digunakan sebagai sumber data tambahan untuk memperlihatkan kemampuan sistem mengambil data prakiraan cuaca dari sumber Indonesia.

Modul BMKG tidak digabungkan langsung dengan analisis utama Olist. Pemisahan dilakukan karena dataset Olist merepresentasikan transaksi e-commerce di Brasil, sedangkan BMKG menyediakan prakiraan cuaca wilayah Indonesia.

BMKG diposisikan sebagai modul demonstrasi dan bukti bahwa sistem dapat beradaptasi dengan sumber data lokal.

## 6.2 Endpoint yang Digunakan

Endpoint prakiraan cuaca BMKG:

```
https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={kode_wilayah_tingkat_IV}
```

Dokumentasi resmi:

[https://data.bmkg.go.id/prakiraan-cuaca/](https://data.bmkg.go.id/prakiraan-cuaca/)

Parameter `adm4` digunakan untuk menentukan kode wilayah administrasi tingkat IV. Kode harus sesuai dengan wilayah yang ingin diambil prakiraannya.

## 6.3 Karakteristik Data BMKG

|Aspek|Keterangan|
|---|---|
|Jenis data|Prakiraan cuaca|
|Cakupan waktu|Sekitar tiga hari|
|Interval prakiraan|Tiga jam|
|Pembaruan|Dua kali sehari|
|Batas permintaan|60 permintaan per menit per IP|
|Format respons|JSON|
|Wilayah|Berdasarkan kode administrasi|

Karena data BMKG diperbarui secara berkala, pengambilan berulang dapat menghasilkan beberapa versi prakiraan untuk wilayah dan waktu target yang sama.

Hal tersebut tidak selalu berarti duplikasi yang salah. Sistem perlu menyimpan waktu pengambilan data (`fetched_at`) agar versi prakiraan dapat dibedakan.

## 6.4 Pengujian Awal: Kemayoran, Jakarta Pusat

Pengujian pertama dilakukan menggunakan kode:

```
31.71.03.1001
```

Kode tersebut mengarah ke Kemayoran, Jakarta Pusat.

Direktori penyimpanan dibuat menggunakan:

```
New-Item -ItemType Directory -Force .\data\snapshots\bmkg
```

Request API:

```
curl.exe -fS "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=31.71.03.1001" -o .\data\snapshots\bmkg\bmkg_kemayoran_test.json
```

Pengunduhan berhasil. File disimpan pada:

```
data/snapshots/bmkg/bmkg_kemayoran_test.json
```

Respons kemudian diperiksa menggunakan:

```
$jsonBmkg = Get-Content .\data\snapshots\bmkg\bmkg_kemayoran_test.json -Raw | ConvertFrom-Json

$jsonBmkg | ConvertTo-Json -Depth 8

$jsonBmkg.data[0] | ConvertTo-Json -Depth 6
```

Pemeriksaan menunjukkan bahwa respons dapat diproses sebagai JSON.

## 6.5 Identitas Wilayah pada Respons

Objek lokasi yang diperiksa memiliki informasi berikut:

|Field|Nilai|
|---|---|
|`adm1`|`31`|
|`adm2`|`31.71`|
|`adm3`|`31.71.03`|
|`adm4`|`31.71.03.1001`|
|`desa`|Kemayoran|
|`kecamatan`|Kemayoran|
|`kotkab`|Kota Adm. Jakarta Pusat|
|`provinsi`|DKI Jakarta|
|`lat`|-6.1647214778|
|`lon`|106.8453837867|
|`timezone`|+0700|
|`type`|adm4|

Informasi tersebut membuktikan bahwa kode yang diuji mengarah ke Kemayoran, Jakarta Pusat.

## 6.6 Struktur Data Prakiraan BMKG

Bagian prakiraan berada pada objek `data`, kemudian di dalamnya terdapat objek `cuaca`.

Struktur akses yang ditemukan:

```
data[].cuaca[][]
```

Struktur tersebut menunjukkan bahwa `cuaca` bukan satu objek prakiraan tunggal. Data disusun dalam kelompok array bertingkat.

Pemeriksaan:

```
$jsonBmkg.data.Count
```

menghasilkan nilai:

```
1
```

Nilai tersebut bukan berarti BMKG hanya mengembalikan satu data prakiraan. Nilai `1` menunjukkan bahwa objek `data` memiliki satu blok lokasi, yaitu wilayah yang diminta melalui kode `adm4`.

Di dalam blok lokasi tersebut terdapat beberapa kelompok pada `cuaca`, dan masing-masing kelompok berisi beberapa waktu prakiraan.

Ketika masuk tahap transformasi, array bertingkat tersebut perlu diratakan agar setiap waktu prakiraan menjadi satu baris data.

## 6.7 Contoh Isi Data Prakiraan

Salah satu record yang diperiksa memiliki informasi berikut:

|Field|Contoh Nilai|Keterangan|
|---|---|---|
|`datetime`|`2026-12-01T03:00:00Z`|Waktu data UTC|
|`local_datetime`|`2026-12-01 10:00:00`|Waktu lokal wilayah|
|`t`|`30`|Temperatur|
|`tp`|`1.4`|Curah hujan|
|`weather_desc`|`Hujan Ringan`|Deskripsi cuaca|
|`ws`|`3.5`|Kecepatan angin|
|`hu`|`73`|Kelembapan|
|`tcc`|Tersedia|Tutupan awan|
|`weather`|Tersedia|Kode kondisi cuaca|
|`weather_desc_en`|Tersedia|Deskripsi cuaca bahasa Inggris|
|`wd_deg`|Tersedia|Arah angin dalam derajat|
|`wd`|Tersedia|Arah angin|
|`wd_to`|Tersedia|Arah tujuan angin|
|`vs`|Tersedia|Jarak pandang|
|`vs_text`|Tersedia|Deskripsi jarak pandang|
|`analysis_date`|Tersedia|Informasi tanggal analisis|
|`image`|Tersedia|Informasi gambar cuaca|

Nilai tersebut merupakan contoh dari satu record yang diperiksa, bukan ringkasan seluruh periode prakiraan.

Field `datetime` menggunakan penanda `Z` yang menunjukkan waktu UTC, sedangkan `local_datetime` menampilkan waktu lokal wilayah. Perbedaan zona waktu harus diperhatikan ketika data disimpan dan digunakan untuk analisis.

## 6.8 Verifikasi Lima Wilayah Tambahan

Setelah pengujian Kemayoran berhasil, pengujian diperluas ke lima wilayah lainnya.

Kode wilayah dipilih berdasarkan referensi wilayah BMKG dan kemudian diuji melalui endpoint API secara langsung.

Hasil pengujian:

|Kota|Wilayah|Kecamatan|Kode ADM4|Hasil|
|---|---|---|---|---|
|Jakarta Pusat|Kemayoran|Kemayoran|`31.71.03.1001`|VALID|
|Semarang|Miroto|Semarang Tengah|`33.74.01.1001`|VALID|
|Surabaya|Pradah Kalikendal|Dukuh Pakis|`35.78.21.1004`|VALID|
|Bandung|Cipaganti|Coblong|`32.73.02.1001`|VALID|
|Medan|Pasar Baru|Medan Kota|`12.71.01.1001`|VALID|
|Makassar|Maricaya|Makassar|`73.71.03.1001`|VALID|

Setiap pengujian berhasil mengunduh respons dari API. File kemudian dibaca menggunakan `ConvertFrom-Json` dan identitas wilayah diperiksa melalui objek:

```
$json.data[0].lokasi
```

Contoh hasil pengujian Semarang:

```
JSON       : VALID
Wilayah    : Miroto
Kecamatan  : Semarang Tengah
Kota       : Kota Semarang
Kode adm4  : 33.74.01.1001
```

Pengujian pada Surabaya, Bandung, Medan, dan Makassar juga berhasil menunjukkan identitas wilayah yang sesuai dengan kode yang diminta.

Dengan demikian, enam wilayah telah berhasil melewati pemeriksaan endpoint, validitas JSON, dan identitas wilayah.

## 6.9 Audit Snapshot BMKG

Enam file hasil pengujian tersimpan pada:

```
data/snapshots/bmkg/
├── bmkg_kemayoran_test.json
├── semarang_miroto.json
├── surabaya_pradah_kalikendal.json
├── bandung_cipaganti.json
├── medan_pasar_baru.json
└── makassar_maricaya.json
```

Audit dilakukan dengan memeriksa keberadaan file, membaca JSON, dan mengambil identitas wilayah dari setiap respons.

Hasil audit:

|Pemeriksaan|Hasil|
|---|---|
|File ditemukan|6/6|
|JSON berhasil dibaca|6/6|
|Identitas wilayah tersedia|6/6|
|Kode ADM4 tersedia|6/6|
|Status file|VALID seluruhnya|

Ukuran file yang terlihat pada hasil audit berada pada rentang sekitar 8,67–9,13 KB.

**Status: 6 dari 6 snapshot BMKG berhasil diverifikasi.**

## 6.10 Rencana Penyimpanan Snapshot Berkala

Untuk pengambilan data berkala, rancangan penyimpanan perlu mempertahankan waktu pengambilan data.

Nama file dapat memuat kode wilayah dan timestamp agar snapshot dari pembaruan yang berbeda tidak saling menimpa.

Contoh pola nama file yang dapat digunakan:

```
bmkg_31.71.03.1001_20261201_100000.json
```

Contoh tersebut merupakan rancangan penamaan, bukan file yang sudah dibuat.

Penyimpanan waktu pengambilan penting karena prakiraan dapat diperbarui. Dengan adanya `fetched_at`, sistem dapat membedakan data prakiraan yang diterima pada waktu pengambilan berbeda, meskipun wilayah dan waktu target prakiraannya sama.

**Kesimpulan verifikasi BMKG:** Endpoint berhasil diuji pada enam wilayah, seluruh respons valid sebagai JSON, identitas wilayah sesuai, dan keenam snapshot berhasil diaudit.

# 7. Kebijakan Pengelolaan dan Integrasi Sumber Data

## 7.1 Pemisahan Data Utama dan Data Demonstrasi

Proyek menggunakan dua kelompok sumber data.

**Kelompok analisis utama:**

Dataset transaksi Olist, ulasan pelanggan Olist, serta data cuaca historis Open-Meteo yang nantinya dipetakan ke lokasi dan tanggal transaksi.

Ketiga komponen ini digunakan untuk menjawab pertanyaan analisis risiko keterlambatan pengiriman.

**Kelompok demonstrasi lokal:**

Data prakiraan cuaca BMKG untuk enam wilayah di Indonesia.

Data BMKG digunakan untuk menunjukkan bahwa sistem dapat mengambil data dari sumber API lokal dan menyimpan snapshot secara berkala. Data tersebut tidak digabungkan dengan analisis statistik transaksi Olist.

Pemisahan dilakukan agar konteks geografis dan metodologi analisis tetap konsisten.

## 7.2 Strategi Integrasi ELT

Pola integrasi yang dipilih adalah ELT (Extract, Load, Transform).

Alur yang direncanakan:

```
Sumber Data
    |
    v
Extract
    |
    v
Raw Data
    |
    v
Load ke PostgreSQL
    |
    v
Schema Staging
    |
    v
Transform dengan SQL
    |
    v
Schema DWH
    |
    v
Analisis dan Dashboard
```

Data sumber dimuat ke staging terlebih dahulu. Transformasi dilakukan setelah data berada di lingkungan PostgreSQL.

Pola ini dipilih agar data mentah tetap dapat dipertahankan dan proses transformasi dapat ditelusuri.

## 7.3 Mode Reproducible dan Live

Sistem dirancang memiliki dua mode.

**REPRODUCIBLE**

Mode ini menggunakan file sumber dan snapshot yang sudah disimpan. Tujuannya menghasilkan eksperimen yang dapat diulang dengan input yang sama.

Pengaturan yang direncanakan meliputi fixed random seed `42`, Docker, checksum, dan snapshot API.

**LIVE**

Mode ini digunakan untuk demonstrasi pengambilan data terbaru dari API. Mode ini bergantung pada koneksi internet dan ketersediaan layanan eksternal.

Untuk BMKG, pengambilan data berkala disebut polling atau micro-batch. Sistem tidak akan mengklaim menggunakan streaming real-time karena data diambil dalam interval tertentu, bukan diterima sebagai aliran kejadian secara terus-menerus.

# 8. Batasan dan Risiko Sumber Data

## 8.1 Perbedaan Geografis

Dataset Olist berasal dari Brasil, sedangkan BMKG menyediakan data cuaca Indonesia.

Kedua sumber memiliki konteks geografis yang berbeda sehingga tidak boleh digabungkan sebagai satu populasi analisis.

Open-Meteo Historical API digunakan untuk mengambil data cuaca yang sesuai dengan lokasi di Brasil. BMKG digunakan sebagai modul demonstrasi lokal yang terpisah.

## 8.2 Keterbatasan Data Historis

Data Olist mencakup periode transaksi historis, bukan transaksi e-commerce yang sedang berlangsung.

Sistem dapat melakukan replay batch transaksi untuk simulasi pemrosesan mendekati real-time. Namun, hal tersebut bukan bukti bahwa data transaksi berasal dari sistem produksi yang sedang berjalan.

## 8.3 Data yang Tidak Lengkap

Sebagian pesanan mungkin tidak memiliki tanggal pengiriman atau penerimaan aktual. Kondisi tersebut harus diperiksa melalui data quality checks sebelum perhitungan keterlambatan dilakukan.

Data kosong tidak boleh secara otomatis dianggap sebagai pengiriman terlambat atau tepat waktu.

## 8.4 Hubungan Cuaca dan Keterlambatan

Hubungan antara cuaca dan keterlambatan akan dianalisis sebagai asosiasi.

Analisis tidak membuktikan hubungan sebab-akibat karena keterlambatan dapat dipengaruhi oleh faktor lain, seperti jarak, kapasitas logistik, proses penjual, hari libur, serta kondisi operasional.

## 8.5 Data Teks Ulasan

Komentar pelanggan menggunakan bahasa Portugis. Penyaringan keluhan pengiriman akan menggunakan kata kunci yang perlu diverifikasi dan diperiksa secara manual.

Hasilnya tidak boleh disebut sebagai klasifikasi sentimen atau klasifikasi bahasa berbasis model apabila model tersebut memang tidak digunakan.

## 8.6 Ketergantungan API

Open-Meteo dan BMKG merupakan layanan eksternal. Ketersediaan endpoint, batas permintaan, format respons, dan kebijakan layanan dapat berubah.

Snapshot lokal diperlukan agar eksperimen utama tidak selalu bergantung pada ketersediaan API.

# 9. Struktur Repository Setelah Fase 0

Struktur aktual repository yang telah diperiksa:

```
Proyek_Enterprise_Data_System/
│
├── .env
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Makefile
│
├── data/
│   ├── raw/
│   │   ├── CHECKSUMS.txt
│   │   ├── olist_customers_dataset.csv
│   │   ├── olist_geolocation_dataset.csv
│   │   ├── olist_orders_dataset.csv
│   │   ├── olist_order_items_dataset.csv
│   │   ├── olist_order_payments_dataset.csv
│   │   ├── olist_order_reviews_dataset.csv
│   │   ├── olist_products_dataset.csv
│   │   ├── olist_sellers_dataset.csv
│   │   └── product_category_name_translation.csv
│   │
│   └── snapshots/
│       ├── bmkg/
│       │   ├── bandung_cipaganti.json
│       │   ├── bmkg_kemayoran_test.json
│       │   ├── makassar_maricaya.json
│       │   ├── medan_pasar_baru.json
│       │   ├── semarang_miroto.json
│       │   └── surabaya_pradah_kalikendal.json
│       │
│       └── open_meteo/
│           └── sao_paulo_2018_01.json
│
└── docs/
    └── verifikasi_sumber.md
```

Struktur di atas merupakan kondisi aktual setelah Fase 0.

Folder `etl/`, `sql/`, `tests/`, dan `dashboard/` belum dibuat karena pembangunan pipeline dan data warehouse belum dimulai.

# 10. Daftar Bukti dan Artefak

Artefak yang telah dibuat dan diperiksa:

|Artefak|Lokasi|Status|
|---|---|---|
|Docker Compose|`docker-compose.yml`|Tersedia|
|Environment template|`.env.example`|Tersedia|
|Environment lokal|`.env`|Digunakan untuk konfigurasi lokal|
|Git ignore|`.gitignore`|Tersedia|
|Git repository|`.git/`|Diinisialisasi|
|Dataset mentah Olist|`data/raw/`|9 CSV tersedia|
|Checksum|`data/raw/CHECKSUMS.txt`|9/9 MATCH|
|Snapshot Open-Meteo|`data/snapshots/open_meteo/sao_paulo_2018_01.json`|Valid|
|Snapshot BMKG|`data/snapshots/bmkg/`|6/6 valid|
|Dokumentasi sumber|`docs/verifikasi_sumber.md`|Tersedia|

Bukti terminal yang mendukung hasil verifikasi:

|Bukti|Perintah atau pemeriksaan|
|---|---|
|Docker aktif|`docker info` dan `docker compose ps`|
|PostgreSQL siap|`docker exec eds_olist_postgres pg_isready -U eds_admin -d eds_olist`|
|File CSV Olist|`Get-ChildItem .\data\raw -Filter *.csv`|
|Jumlah CSV|`(Get-ChildItem .\data\raw -Filter *.csv).Count`|
|Checksum|Hasil perbandingan SHA256 terhadap `CHECKSUMS.txt`|
|Snapshot Open-Meteo|Pemeriksaan file JSON dan `$json.daily.time.Count`|
|Variabel Open-Meteo|Pemeriksaan `$json.daily_units`|
|Snapshot BMKG|Audit enam file JSON|
|Identitas wilayah BMKG|Pemeriksaan `$json.data[0].lokasi`|
|Struktur prakiraan BMKG|Pemeriksaan `$json.data[0].cuaca`|
|Git repository|Output `git init`|
|Proteksi `.env`|Output `git check-ignore .env`|

Isi `.env`, password PostgreSQL, dan token Kaggle tidak boleh dimasukkan ke dalam screenshot maupun laporan.

# 11. Referensi Resmi

**Dataset Olist — Kaggle**

[https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

**Lisensi Creative Commons Attribution-NonCommercial-ShareAlike 4.0**

[https://creativecommons.org/licenses/by-nc-sa/4.0/](https://creativecommons.org/licenses/by-nc-sa/4.0/)

**Open-Meteo Historical Weather API**

[https://open-meteo.com/en/docs/historical-weather-api](https://open-meteo.com/en/docs/historical-weather-api)

**BMKG — Prakiraan Cuaca**

[https://data.bmkg.go.id/prakiraan-cuaca/](https://data.bmkg.go.id/prakiraan-cuaca/)

**Docker Documentation**

[https://docs.docker.com/](https://docs.docker.com/)

**PostgreSQL Documentation**

[https://www.postgresql.org/docs/16/](https://www.postgresql.org/docs/16/)

# 12. Hasil Akhir dan Keputusan Fase 0

Berdasarkan seluruh pemeriksaan, persiapan lingkungan dan verifikasi sumber data telah diselesaikan.

Docker Desktop dengan backend WSL2 telah berjalan. PostgreSQL 16 berhasil menerima koneksi. Dataset Olist berhasil dikumpulkan melalui Kaggle CLI, sembilan file CSV tersedia, lisensi telah diperiksa, dan seluruh checksum SHA-256 menunjukkan hasil MATCH.

Open-Meteo Historical API berhasil diuji menggunakan koordinat São Paulo untuk periode Januari 2018. Respons menyediakan 31 data harian dengan tiga variabel cuaca, yaitu curah hujan, temperatur rata-rata, dan kecepatan angin maksimum. Snapshot JSON berhasil disimpan.

BMKG Forecast API berhasil diuji pada enam wilayah di Indonesia. Seluruh respons berhasil diunduh, diproses sebagai JSON, dan diperiksa identitas wilayahnya. Enam snapshot juga berhasil melewati audit file.

Git repository telah diinisialisasi dan file `.env` telah dipastikan diabaikan oleh Git.

|Komponen|Hasil Akhir|
|---|---|
|Docker Desktop dan WSL2|TERVERIFIKASI|
|PostgreSQL 16|TERVERIFIKASI|
|Kaggle CLI|TERVERIFIKASI|
|Dataset Olist|9 CSV TERSEDIA|
|Lisensi Olist|TERCATAT|
|SHA-256 checksum|9/9 MATCH|
|Open-Meteo API|TERVERIFIKASI|
|Snapshot Open-Meteo|TERSIMPAN|
|BMKG API|6 WILAYAH TERVERIFIKASI|
|Snapshot BMKG|6/6 VALID|
|Git repository|TERVERIFIKASI|
|Proteksi `.env`|TERVERIFIKASI|
|Dokumentasi sumber|TERSEDIA|

**KEPUTUSAN: FASE 0 DINYATAKAN SELESAI.**

Keputusan ini berlaku untuk ruang lingkup persiapan lingkungan, pengumpulan sumber data, pengujian API, pemeriksaan integritas file, dan dokumentasi. Belum ada proses transformasi data, pembangunan tabel warehouse, atau implementasi pipeline ELT.

---

# 13. Ringkasan Status untuk Sesi Berikutnya

**Proyek:** Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist).

**Fase terakhir:** Fase 0 — Persiapan Lingkungan dan Verifikasi Sumber Data.

**Status:** SELESAI pada 1 Desember 2026.

Docker Desktop dan WSL2 aktif, PostgreSQL 16 menerima koneksi, Kaggle CLI berhasil digunakan, sembilan CSV Olist tersedia, lisensi CC BY-NC-SA 4.0 telah dicatat, dan checksum SHA-256 seluruh CSV menunjukkan 9/9 MATCH. Open-Meteo berhasil diuji untuk São Paulo pada Januari 2018 dengan 31 catatan harian dan tiga variabel cuaca. BMKG berhasil diuji pada enam wilayah Indonesia: Kemayoran, Miroto, Pradah Kalikendal, Cipaganti, Pasar Baru, dan Maricaya. Seluruh enam snapshot valid. Git repository sudah diinisialisasi dan `.env` telah dipastikan diabaikan Git.

**File penting:**

- `data/raw/CHECKSUMS.txt`
    
- `data/snapshots/open_meteo/sao_paulo_2018_01.json`
    
- `data/snapshots/bmkg/`
    
- `docs/verifikasi_sumber.md`
    
- `docker-compose.yml`
    
- `.env.example`
    

**Tahap berikutnya: Fase 1 — Perancangan Arsitektur Data Warehouse.**

Pekerjaan Fase 1 dimulai dari penentuan arsitektur sistem, rancangan schema `staging` dan `dwh`, star schema, grain tabel fakta, dimensi, serta data lineage. Pipeline ELT belum boleh dibangun sebelum rancangan tersebut diperiksa dan disepakati.