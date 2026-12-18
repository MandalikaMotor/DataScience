# 🏍️ Mandalika Motor — Data Science

## 📌 Deskripsi Proyek

Analisis data transaksi **Bengkel Mandalika Motor** (jasa servis dan penjualan sparepart motor) sepanjang tahun 2025. Proyek ini mencakup pemahaman dan pembersihan data, dua eksplorasi utama (**deteksi anomali transaksi** dan **pola pembelian / market basket**), serta dasbor interaktif berbasis Streamlit.

### 🎯 Tujuan

1. Memahami struktur dan kualitas data transaksi, produk, dan stok bengkel.
2. Membersihkan data agar siap dianalisis.
3. Mengidentifikasi karakteristik transaksi anomali (jumlah barang, nominal, harga di bawah modal, selisih pembayaran).
4. Menemukan pola pembelian sparepart, termasuk produk dan kombinasi yang sering dibeli bersamaan.

---

## 📊 Dataset

Sumber: `Data_Mandalika_Motor.xlsx`. Nama sheet dan kolom mengikuti tabel di Supabase (`mandalika_schema.sql`). Penjelasan lengkap tiap kolom ada di [`data_dictionary.md`](data_dictionary.md).

| Sheet | Baris | Kolom | Keterangan |
|---|---:|---:|---|
| `transactions` | 2.399 | 14 | Header nota: tanggal, jam, metode bayar, total, pembayaran, label anomali |
| `transaction_items` | 4.386 | 5 | Rincian item per nota |
| `parts` | 312 | 9 | Master produk: 302 sparepart dan 10 jasa servis |
| `stock_movements` | 382 | 5 | Pergerakan stok: 362 `masuk` dan 20 `penyesuaian` |
| `cek_total` | 2.399 | 5 | Validasi total nota terhadap jumlah item |

**Gambaran umum**

- Periode transaksi: **1 Januari – 31 Desember 2025**
- Metode pembayaran: QRIS (1.217), Transfer (699), Tunai (483)
- Label anomali: **840 anomali** dan 1.559 normal, dengan tiga jenis anomali masing-masing 280 transaksi (`nominal tidak wajar`, `jumlah barang tidak biasa`, `harga tidak wajar`)

---

## 📁 Struktur Repository

```
DataScience/
├── app.py                          # Dasbor Streamlit
├── requirements.txt                # Dependensi
├── data_dictionary.md              # Kamus data
├── Data_Mandalika_Motor.xlsx       # Data mentah
├── DataScience_Mandalika_Motor.ipynb   # Notebook analisis
└── data_cleaned/                   # Data hasil pembersihan
    ├── transactions_clean.csv
    ├── transaction_items_clean.csv
    ├── parts_clean.csv
    ├── stock_movements_clean.csv
    └── cek_total_clean.csv
```

---

## 📈 Dashboard Streamlit

Dashboard menyediakan empat halaman (tab) dengan filter rentang tanggal, metode pembayaran, dan status transaksi di sidebar.

| Halaman | Deskripsi |
|---|---|
| 📊 Ringkasan | KPI transaksi, nilai transaksi per bulan, metode pembayaran, transaksi per jam, produk terlaris |
| 🚨 Deteksi Anomali | Distribusi jenis anomali, perbandingan nominal, selisih pembayaran, penjualan di bawah harga modal, tabel anomali (bisa diunduh CSV) |
| 🛒 Market Basket | Jasa vs sparepart, kategori terlaris, kombinasi sparepart yang sering dibeli bersamaan, tren kategori per bulan |
| 🧹 Kualitas Data | Missing values, duplikat, validasi relasi, status cek total, pergerakan stok |

---

## 🚀 Cara Menjalankan

**Prasyarat:** Python 3.10+

### 1. Clone Repository

```bash
git clone https://github.com/MandalikaMotor/DataScience.git
```

### 2. Masuk ke Folder Project

```bash
cd DataScience
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Jalankan Streamlit

```bash
streamlit run app.py
```

Jika perintah `streamlit` tidak dikenali di Windows, gunakan:

```bash
python -m streamlit run app.py
```

### 5. Buka di Browser

```
http://localhost:8501
```

Dasbor membaca `Data_Mandalika_Motor.xlsx` di folder yang sama dengan `app.py`. Jika file itu tidak ada, dasbor memakai folder `data_cleaned/`, atau kamu bisa mengunggah xlsx lewat sidebar.

### Menjalankan Notebook (opsional)

```bash
pip install jupyter
jupyter notebook DataScience_Mandalika_Motor.ipynb
```

---

## 🔬 Alur Analisis

### 1. Data Understanding
Melihat ukuran, tipe data, statistik deskriptif, missing values, duplikasi, serta distribusi label anomali.

### 2. Data Cleaning
- Konversi kolom `tanggal` ke tipe datetime (0 tanggal tidak valid).
- Pengecekan duplikasi: ditemukan **5 baris duplikat** di `transaction_items` (jasa `JS-009` pada nota yang sama).
- Validasi relasi antartabel: tidak ada nota atau kode part yatim.
- Validasi total nota: seluruh 2.399 nota berstatus `OK` pada `cek_total`.
- Penyimpanan hasil ke folder `data_cleaned/`.

### 3. EDA Anomaly Detection

| Aspek | Normal | Anomali |
|---|---|---|
| Rata-rata nominal transaksi | Rp234.330 | Rp2.053.678 |
| Median nominal transaksi | Rp178.900 | Rp730.350 |
| Rata-rata jumlah barang per transaksi | 1,86 | 10,64 |
| Transaksi dengan selisih pembayaran | 0 | 280 (33,33%) |

Temuan utama:
- **Jumlah barang tidak biasa:** rata-rata 28,18 barang per transaksi (rentang 25–31).
- **Nominal tidak wajar:** satu-satunya jenis yang memiliki selisih pembayaran, yaitu 149 pembayaran kurang dan 131 pembayaran lebih.
- **Harga tidak wajar:** rata-rata nominal sekitar Rp5,09 juta.
- Jam transaksi anomali dan normal hampir sama (08.00–16.00), jadi jam bukan pembeda yang kuat.
- Terdeteksi **428 kasus penjualan di bawah harga modal** dengan estimasi potensi kerugian **Rp417.188.200**.

### 4. EDA Market Basket
- Produk paling sering dibeli didominasi **jasa**. Untuk sparepart, **CDI NMAX** dan **Vanbelt Beat FI** termasuk yang teratas.
- Kategori sparepart terlaris: **Kelistrikan**, lalu CVT & Transmisi, Oli & Cairan, Ban & Roda, dan Mesin & Gasket.
- Dari 2.301 transaksi yang berisi sparepart, 2.058 hanya berisi 1 jenis, 238 berisi 2 jenis, dan 5 berisi 3 jenis.
- Kombinasi sparepart tersering: **Blok Seker + CDI Rextor** (37 transaksi), lalu Kampas Rem Belakang + Kampas Rem Cakram Depan (16 transaksi).
- Pembelian beberapa kategori meningkat pada **Agustus 2025**.

---

## 💡 Implikasi dan Saran Bisnis

Saran berikut turunan dari temuan EDA, bukan hasil pengujian model.

- **Audit harga jual.** Validasi otomatis `harga_satuan >= harga_beli` saat input nota bisa mencegah penjualan di bawah modal.
- **Rekonsiliasi pembayaran.** Pencocokan harian antara nota dan mutasi QRIS/transfer/kas akan mempercepat deteksi selisih pembayaran.
- **Peringatan kuantitas ekstrem.** Transaksi normal berisi paling banyak 5 barang, sedangkan anomali "jumlah barang tidak biasa" berisi 25–31. Ambang batas sederhana sudah cukup.
- **Bundling dan penataan stok.** Pasangan seperti Blok Seker + CDI Rextor layak dijadikan paket atau ditempatkan berdekatan.
- **Prioritas stok.** Jaga stok minimum kategori Kelistrikan dan CVT & Transmisi, terutama menjelang Agustus.

---

## ⚠️ Keterbatasan

- Label anomali sudah tersedia di data, jadi analisis bersifat eksploratif dan belum berupa model prediktif.
- Dataset mencakup satu bengkel selama satu tahun, sehingga pola musiman multi-tahun belum bisa dinilai.
- Sebagian besar transaksi hanya berisi satu jenis sparepart (2.058 dari 2.301), sehingga aturan asosiasi berpotensi punya support rendah.
- Kolom `gateway_ref`, `kasir_id`, dan `anomaly_score` kosong seluruhnya.

## 🛠️ Tech Stack

Python · pandas · NumPy · Plotly · Streamlit · Matplotlib · Seaborn · openpyxl · Jupyter Notebook

## 🔜 Langkah Lanjutan

- Membangun model deteksi anomali (misalnya Isolation Forest) dari fitur yang ditemukan pada EDA.
- Menerapkan algoritma asosiasi (Apriori / FP-Growth) untuk menghitung support, confidence, dan lift.
- Menangani 5 baris duplikat di `transaction_items` pada tahap cleaning.
