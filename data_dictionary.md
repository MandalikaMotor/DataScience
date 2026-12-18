# 📖 Data Dictionary — Mandalika Motor

Dokumen ini menjelaskan struktur data pada `Data_Mandalika_Motor.xlsx` (data mentah) dan folder `data_cleaned/` (hasil pembersihan). Nama sheet dan kolom mengikuti tabel di Supabase (`mandalika_schema.sql`).

- **Periode transaksi:** 1 Januari – 31 Desember 2025
- **Mata uang:** Rupiah (Rp), disimpan sebagai bilangan bulat tanpa pemisah ribuan
- **Sheet `Petunjuk`:** panduan pengisian template, bukan data analisis

---

## 1. Ringkasan Dataset

| Sheet | File di `data_cleaned/` | Baris | Kolom | Keterangan |
|---|---|---:|---:|---|
| `transactions` | `transactions_clean.csv` | 2.399 | 14 | Header nota penjualan |
| `transaction_items` | `transaction_items_clean.csv` | 4.386 | 5 | Rincian item per nota |
| `parts` | `parts_clean.csv` | 312 | 9 | Master produk (sparepart dan jasa) |
| `stock_movements` | `stock_movements_clean.csv` | 382 | 5 | Pergerakan stok |
| `cek_total` | `cek_total_clean.csv` | 2.399 | 5 | Validasi total nota |

## 2. Relasi Antartabel

```
transactions (no_nota) ──< transaction_items (no_nota, kode_part) >── parts (kode)
                                                                         │
transactions (no_nota) ── 1:1 ── cek_total (no_nota)          stock_movements (kode_part) >── parts (kode)
```

| Relasi | Jenis | Kunci |
|---|---|---|
| `transactions` → `transaction_items` | 1 : banyak | `no_nota` |
| `transaction_items` → `parts` | banyak : 1 | `kode_part` → `kode` |
| `transactions` → `cek_total` | 1 : 1 | `no_nota` |
| `stock_movements` → `parts` | banyak : 1 | `kode_part` → `kode` |

Tidak ada nota atau kode part yatim (orphan) pada ketiga relasi di atas.

---

## 3. `transactions`

Satu baris per nota penjualan.

| Kolom | Tipe | Keterangan | Nilai / Contoh |
|---|---|---|---|
| `no_nota` | string | ID nota (unik). Format `MM-YYYYMMDD-NNN` | `MM-20250101-001` |
| `tanggal` | datetime | Tanggal transaksi | 2025-01-01 s.d. 2025-12-31 |
| `jam` | time | Jam transaksi | `08:14:00` (rentang 08.00–16.00) |
| `metode_bayar` | string | Metode pembayaran | `QRIS` (1.217), `Transfer` (699), `Tunai` (483) |
| `total` | integer | Total nominal nota (Rp) | 10.000 – 5.750.000 |
| `expected_amount` | integer | Nominal pembayaran yang seharusnya diterima (Rp) | Sama dengan `total` |
| `received_amount` | integer | Nominal pembayaran yang benar-benar diterima (Rp) | 1.000 – 9.000.000 |
| `payment_status` | string | Status pembayaran | Semua `Berhasil` |
| `gateway_ref` | float | Referensi payment gateway | Kosong di seluruh baris |
| `kasir_id` | float | ID kasir | Kosong di seluruh baris |
| `is_anomaly` | boolean | Label anomali | `True` (840), `False` (1.559) |
| `anomaly_type` | string | Jenis anomali. Kosong untuk transaksi normal | Lihat tabel di bawah |
| `anomaly_score` | float | Skor anomali | Kosong di seluruh baris |
| `is_synthetic` | boolean | Penanda data sintetis | Semua `False` |

**Nilai `anomaly_type`**

| Nilai | Jumlah | Ciri utama |
|---|---:|---|
| `nominal tidak wajar` | 280 | Nominal diterima tidak sama dengan yang seharusnya; satu-satunya jenis dengan selisih pembayaran |
| `jumlah barang tidak biasa` | 280 | Rata-rata 28,18 barang per nota (rentang 25–31) |
| `harga tidak wajar` | 280 | Rata-rata nominal sekitar Rp5,09 juta |
| *(kosong)* | 1.559 | Transaksi normal |

**Kolom turunan** (dibuat di dasbor, tidak ada di file sumber)

| Kolom | Rumus | Keterangan |
|---|---|---|
| `selisih_pembayaran` | `received_amount − expected_amount` | Positif = pembayaran lebih, negatif = pembayaran kurang |
| `total_barang` | jumlah `jumlah` per `no_nota` | Total unit barang dalam satu nota |
| `jenis_barang` | jumlah `kode_part` unik per `no_nota` | Banyak jenis item berbeda dalam satu nota |

---

## 4. `transaction_items`

Satu baris per item dalam nota.

| Kolom | Tipe | Keterangan | Contoh |
|---|---|---|---|
| `no_nota` | string | Merujuk ke `transactions.no_nota` | `MM-20250101-001` |
| `kode_part` | string | Merujuk ke `parts.kode` | `SP-081` |
| `jumlah` | integer | Jumlah unit (1 – 30) | `10` |
| `harga_satuan` | integer | Harga jual per unit (Rp) | `320000` |
| `subtotal` | integer | `jumlah × harga_satuan` (Rp) | `3200000` |

> **Catatan kualitas data:** terdapat **5 baris duplikat** (kombinasi `no_nota` + `kode_part` sama, berupa jasa `JS-009`) pada data mentah.

---

## 5. `parts`

Master produk: 302 sparepart dan 10 jasa servis.

| Kolom | Tipe | Keterangan | Contoh |
|---|---|---|---|
| `kode` | string | Kode produk (unik). Prefix `SP-` = sparepart, `JS-` = jasa servis | `SP-001`, `JS-002` |
| `nama` | string | Nama produk atau jasa | `Aki` |
| `kategori` | string | Kategori produk | `Kelistrikan` |
| `harga_beli` | float | Harga modal per unit (Rp). Kosong untuk jasa (10 baris) | `163000` |
| `harga_jual` | integer | Harga jual standar (Rp) | `215000` |
| `stok_awal` | integer | Stok awal periode | `18` |
| `stok_minimum` | integer | Batas stok minimum | `4` |
| `is_jasa` | boolean | `True` untuk jasa servis (302 `False`, 10 `True`) | `False` |
| `is_active` | boolean | Status produk aktif | Semua `True` |

**Sebaran `kategori`**

| Kategori | Jumlah produk |
|---|---:|
| Kelistrikan | 74 |
| CVT & Transmisi | 44 |
| Aksesoris & Baut | 34 |
| Mesin & Gasket | 32 |
| Bearing & Seal | 28 |
| Sistem Rem | 22 |
| Ban & Roda | 19 |
| Filter & Bahan Bakar | 19 |
| Shockbreaker & Kaki | 14 |
| Oli & Cairan | 10 |
| Jasa Servis | 10 |
| Knalpot & Body | 6 |

---

## 6. `stock_movements`

Satu baris per pergerakan stok.

| Kolom | Tipe | Keterangan | Contoh |
|---|---|---|---|
| `kode_part` | string | Merujuk ke `parts.kode` | `SP-001` |
| `tipe` | string | Jenis pergerakan | `masuk` (362), `penyesuaian` (20) |
| `jumlah` | integer | Jumlah unit. Bernilai negatif untuk penyesuaian pengurangan (min −3, maks 37) | `18` |
| `tanggal` | datetime | Tanggal pergerakan | `2024-12-28` |
| `keterangan` | string | Alasan pergerakan | `Stok awal dari supplier`, `Beli dari supplier`, `Restock bulanan dari supplier`, `Selisih kurang stok opname Q1/Q3` |

---

## 7. `cek_total`

Validasi total nota terhadap jumlah item. Hanya untuk pengecekan, tidak dipakai dalam analisis.

| Kolom | Tipe | Keterangan |
|---|---|---|
| `no_nota` | string | Merujuk ke `transactions.no_nota` |
| `total_nota` | integer | Total pada header nota |
| `total_item` | integer | Jumlah `subtotal` dari seluruh item nota |
| `selisih` | integer | `total_nota − total_item` |
| `status` | string | `OK` bila selisih nol. Seluruh 2.399 nota berstatus `OK` |

---

## 8. Ringkasan Kualitas Data

| Pemeriksaan | Hasil |
|---|---|
| Tanggal tidak valid | 0 |
| Baris duplikat | 5 (`transaction_items`, jasa `JS-009`) |
| Kolom kosong seluruhnya | `gateway_ref`, `kasir_id`, `anomaly_score` |
| Nilai kosong di `parts` | `harga_beli` pada 10 jasa servis (wajar) |
| Nota atau kode part yatim | 0 |
| Nota dengan total tidak cocok | 0 (semua `OK`) |
