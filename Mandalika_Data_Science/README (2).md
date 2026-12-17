# Mandalika Motor – Data Science Project


Analisis data transaksi **Bengkel Mandalika Motor** (jasa servis dan penjualan sparepart motor) sepanjang tahun 2025. Proyek ini mencakup pemahaman data, pembersihan data, serta dua eksplorasi utama: **deteksi anomali transaksi** dan **pola pembelian (market basket)**.

## Tujuan

1. Memahami struktur dan kualitas data transaksi, produk, dan stok bengkel.
2. Membersihkan data agar siap dianalisis.
3. Mengidentifikasi karakteristik transaksi anomali (jumlah barang, nominal, harga di bawah modal, selisih pembayaran).
4. Menemukan pola pembelian sparepart, termasuk produk dan kombinasi yang sering dibeli bersamaan.

## Dataset

Sumber: `Data_Mandalika_Motor.xlsx`. Nama sheet dan kolom mengikuti tabel di Supabase (`mandalika_schema.sql`). Sheet `Petunjuk` berisi panduan pengisian template.

| Sheet | Baris | Kolom | Keterangan |
|---|---:|---:|---|
| `transactions` | 2.399 | 14 | Header nota: tanggal, jam, metode bayar, total, jumlah yang diharapkan dan diterima, status bayar, kasir, label anomali |
| `transaction_items` | 4.386 | 5 | Rincian item per nota: kode part, jumlah, harga satuan, subtotal |
| `parts` | 312 | 9 | Master produk: 302 sparepart dan 10 jasa servis, harga beli dan jual, stok awal dan minimum |
| `stock_movements` | 382 | 5 | Pergerakan stok: 362 `masuk` dan 20 `penyesuaian` |
| `cek_total` | 2.399 | 5 | Validasi total nota terhadap jumlah item (hanya untuk pengecekan) |

**Gambaran umum**

- Periode transaksi: **1 Januari – 31 Desember 2025**
- Metode pembayaran: QRIS (1.217), Transfer (699), Tunai (483)
- Seluruh transaksi berstatus `Berhasil`
- Label anomali: 840 transaksi anomali dan 1.559 normal, dengan tiga jenis anomali masing-masing 280 transaksi (`nominal tidak wajar`, `jumlah barang tidak biasa`, `harga tidak wajar`)

### Relasi Antartabel

```
transactions (no_nota) ──< transaction_items (no_nota, kode_part) >── parts (kode)
                                                                         │
transactions (no_nota) ── 1:1 ── cek_total (no_nota)          stock_movements (kode_part) >── parts (kode)
```

- Satu nota di `transactions` memiliki satu atau lebih baris di `transaction_items`.
- `transaction_items.kode_part` merujuk ke `parts.kode`. Prefix `SP-` untuk sparepart dan `JS-` untuk jasa servis.
- Format nomor nota: `MM-YYYYMMDD-NNN` (contoh: `MM-20250101-001`).

### Kamus Data

**`transactions`**

| Kolom | Keterangan |
|---|---|
| `no_nota` | ID nota (unik) |
| `tanggal`, `jam` | Waktu transaksi |
| `metode_bayar` | QRIS / Transfer / Tunai |
| `total` | Total nominal nota |
| `expected_amount` | Nominal pembayaran yang seharusnya diterima |
| `received_amount` | Nominal pembayaran yang benar-benar diterima |
| `payment_status` | Status pembayaran (semua `Berhasil`) |
| `gateway_ref` | Referensi payment gateway |
| `kasir_id` | ID kasir |
| `is_anomaly` | Label anomali (True/False) |
| `anomaly_type` | Jenis anomali: `nominal tidak wajar`, `jumlah barang tidak biasa`, `harga tidak wajar` |
| `anomaly_score` | Skor anomali |
| `is_synthetic` | Penanda data sintetis (semua False) |

**`transaction_items`**: `no_nota`, `kode_part`, `jumlah`, `harga_satuan`, `subtotal`

**`parts`**: `kode`, `nama`, `kategori`, `harga_beli`, `harga_jual`, `stok_awal`, `stok_minimum`, `is_jasa`, `is_active`

**`stock_movements`**: `kode_part`, `tipe` (`masuk` / `penyesuaian`), `jumlah`, `tanggal`, `keterangan`

**`cek_total`**: `no_nota`, `total_nota`, `total_item`, `selisih`, `status`

### Kategori Produk (sparepart)

Kelistrikan (74 produk), CVT & Transmisi (44), Aksesoris & Baut (34), Mesin & Gasket (32), Bearing & Seal (28), Sistem Rem (22), Ban & Roda (19), Filter & Bahan Bakar (19), Shockbreaker & Kaki (14), Oli & Cairan (10), serta kategori lain seperti Knalpot & Body dan Jasa Servis.

## Alur Analisis

### 1. Data Understanding (`Data_Understanding.ipynb`)
Melihat ukuran, tipe data, statistik deskriptif, missing values, duplikasi, serta distribusi label anomali.

### 2. Data Cleaning (`Data_Cleaning.ipynb`)
- Konversi kolom `tanggal` ke tipe datetime (0 tanggal tidak valid).
- Pengecekan duplikasi: ditemukan **5 baris duplikat** di `transaction_items` (jasa `JS-009` pada nota yang sama).
- Pengecekan missing values.
- Validasi relasi antartabel: tidak ada nota atau kode part yang yatim (orphan).
- Validasi total nota: seluruh 2.399 nota berstatus `OK` pada `cek_total`.
- Penyimpanan hasil ke folder `data_cleaned/`.

### 3a. EDA Anomaly Detection (`EDA_Anomaly_Detection.ipynb`)

| Aspek | Normal | Anomali |
|---|---|---|
| Rata-rata nominal transaksi | Rp234.330 | Rp2.053.678 |
| Median nominal transaksi | Rp178.900 | Rp730.350 |
| Rata-rata jumlah barang per transaksi | 1,86 | 10,64 |
| Transaksi dengan selisih pembayaran | 0 | 280 (33,33%) |

Temuan utama:
- **Jumlah barang tidak biasa**: rata-rata 28,18 barang per transaksi (rentang 25–31).
- **Nominal tidak wajar**: rata-rata nominal Rp266.898, maksimum Rp3.200.000. Anomali jenis inilah yang memiliki selisih pembayaran, yaitu 149 pembayaran kurang dan 131 pembayaran lebih.
- **Harga tidak wajar**: rata-rata nominal sekitar Rp5,09 juta.
- Jam transaksi anomali dan normal hampir sama (08.00–16.00), jadi jam bukan pembeda yang kuat.
- Terdeteksi **428 kasus penjualan di bawah harga modal** dengan estimasi potensi kerugian **Rp417.188.200**.

### 3b. EDA Market Basket (`EDA_Market_Basket.ipynb`)
- Produk paling sering dibeli didominasi **jasa** (Jasa Servis Ringan / Tune Up, Jasa Pasang Kampas Rem / Busi / Lampu). Untuk sparepart, **CDI NMAX** dan **Vanbelt Beat FI** termasuk yang teratas.
- Kategori sparepart terlaris: **Kelistrikan**, lalu CVT & Transmisi, Oli & Cairan, Ban & Roda, dan Mesin & Gasket.
- Dari 2.301 transaksi yang berisi sparepart, 2.058 hanya berisi 1 jenis, 238 berisi 2 jenis, dan 5 berisi 3 jenis.
- Kombinasi sparepart tersering: **Blok Seker + CDI Rextor** (37 transaksi), lalu Kampas Rem Belakang + Kampas Rem Cakram Depan (16 transaksi).
- Pembelian beberapa kategori meningkat pada **Agustus 2025**.

## Implikasi dan Saran Bisnis

Saran berikut turunan dari temuan EDA di atas, bukan hasil pengujian model.

- **Audit harga jual.** Ada 428 kasus item terjual di bawah harga modal. Validasi otomatis `harga_satuan >= harga_beli` saat input nota bisa mencegah kerugian seperti ini.
- **Rekonsiliasi pembayaran.** Semua selisih `received_amount` dan `expected_amount` terjadi pada transaksi anomali (280 nota). Pencocokan harian antara nota dan mutasi QRIS/transfer/kas akan mempercepat deteksinya.
- **Peringatan kuantitas ekstrem.** Transaksi normal berisi paling banyak 5 barang, sedangkan anomali "jumlah barang tidak biasa" berisi 25–31. Ambang batas sederhana sudah cukup untuk menandai kasus ini.
- **Bundling dan penataan stok.** Pasangan seperti Blok Seker + CDI Rextor dan Kampas Rem Belakang + Kampas Rem Cakram Depan layak dijadikan paket atau ditempatkan berdekatan.
- **Prioritas stok.** Kategori Kelistrikan dan CVT & Transmisi paling sering dibeli, jadi stok minimumnya perlu dijaga, terutama menjelang Agustus saat pembelian meningkat.

## Keterbatasan

- Label anomali sudah tersedia di data (`is_anomaly`, `anomaly_type`), jadi analisis saat ini bersifat eksploratif dan belum berupa model prediktif.
- Dataset mencakup satu bengkel selama satu tahun, sehingga pola musiman multi-tahun belum bisa dinilai.
- Sebagian besar transaksi hanya berisi satu jenis sparepart (2.058 dari 2.301), sehingga aturan asosiasi berpotensi punya support rendah.
- Kolom jam hanya berkisar 08.00–16.00 dan hampir sama antara transaksi normal dan anomali, jadi tidak membantu membedakan keduanya.

## Cara Menjalankan

**Prasyarat:** Python 3.10+ dan Jupyter.

```bash
pip install numpy pandas matplotlib seaborn openpyxl scikit-learn mlxtend jupyter
```

Jalankan notebook **berurutan** dari dalam folder `Mandalika_Data_Science/`:

1. `Data_Understanding.ipynb`
2. `Data_Cleaning.ipynb` (menghasilkan folder `data_cleaned/`)
3. `EDA_Anomaly_Detection.ipynb`
4. `EDA_Market_Basket.ipynb`

```bash
jupyter notebook
```

Pastikan `Data_Mandalika_Motor.xlsx` berada di folder yang sama dengan notebook, karena dibaca lewat path relatif.

## Tech Stack

Python · pandas · NumPy · Matplotlib · Seaborn · openpyxl · Jupyter Notebook

## Langkah Lanjutan

- Membangun model deteksi anomali (misalnya Isolation Forest) dari fitur yang ditemukan pada EDA.
- Menerapkan algoritma asosiasi (Apriori / FP-Growth lewat `mlxtend`) untuk menghitung support, confidence, dan lift.
- Menangani 5 baris duplikat di `transaction_items` pada tahap cleaning.
