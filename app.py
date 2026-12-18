"""
Dasbor Analisis Transaksi Mandalika Motor 2025
Jalankan:  streamlit run app.py
Data    :  Data_Mandalika_Motor.xlsx (sheet: transactions, transaction_items,
           parts, stock_movements, cek_total) di folder yang sama dengan app.py,
           atau unggah lewat sidebar.
"""
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Mandalika Motor - Dasbor Analisis",
    page_icon="🏍️",
    layout="wide",
)

DEFAULT_XLSX = Path(__file__).parent / "Data_Mandalika_Motor.xlsx"
CLEAN_DIR = Path(__file__).parent / "data_cleaned"
SHEETS = ["transactions", "transaction_items", "parts", "stock_movements", "cek_total"]


def rupiah(x: float) -> str:
    return "Rp{:,.0f}".format(x).replace(",", ".")


# ----------------------------------------------------------------------------
# LOAD DATA
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Memuat data...")
def load_from_excel(source) -> dict:
    return {s: pd.read_excel(source, sheet_name=s) for s in SHEETS}


@st.cache_data(show_spinner="Memuat data...")
def load_from_csv(folder: str) -> dict:
    return {s: pd.read_csv(Path(folder) / f"{s}_clean.csv") for s in SHEETS}


def get_data():
    st.sidebar.header("📂 Sumber Data")
    uploaded = st.sidebar.file_uploader("Unggah Data_Mandalika_Motor.xlsx", type=["xlsx"])
    if uploaded is not None:
        return load_from_excel(uploaded)
    if DEFAULT_XLSX.exists():
        return load_from_excel(str(DEFAULT_XLSX))
    if CLEAN_DIR.exists():
        return load_from_csv(str(CLEAN_DIR))
    return None


@st.cache_data(show_spinner=False)
def prepare(raw: dict):
    tx = raw["transactions"].copy()
    items = raw["transaction_items"].copy()
    parts = raw["parts"].copy()
    stock = raw["stock_movements"].copy()
    cek = raw["cek_total"].copy()

    tx["tanggal"] = pd.to_datetime(tx["tanggal"], errors="coerce")
    stock["tanggal"] = pd.to_datetime(stock["tanggal"], errors="coerce")
    tx["is_anomaly"] = tx["is_anomaly"].astype(bool)
    tx["anomaly_type"] = tx["anomaly_type"].fillna("Normal")
    tx["jam_transaksi"] = pd.to_datetime(
        tx["jam"].astype(str), format="%H:%M:%S", errors="coerce"
    ).dt.hour
    tx["bulan"] = tx["tanggal"].dt.to_period("M").astype(str)
    tx["selisih_pembayaran"] = tx["received_amount"] - tx["expected_amount"]
    tx["kategori_selisih"] = np.select(
        [tx["selisih_pembayaran"] > 0, tx["selisih_pembayaran"] < 0],
        ["Pembayaran lebih", "Pembayaran kurang"],
        default="Sesuai",
    )
    tx["status"] = np.where(tx["is_anomaly"], "Anomali", "Normal")

    ringkas = items.groupby("no_nota").agg(
        total_barang=("jumlah", "sum"), jenis_barang=("kode_part", "nunique")
    )
    tx = tx.merge(ringkas, on="no_nota", how="left")

    parts["is_jasa"] = parts["is_jasa"].astype(bool)
    items_detail = items.merge(
        parts[["kode", "nama", "kategori", "harga_beli", "is_jasa"]],
        left_on="kode_part", right_on="kode", how="left",
    )
    return tx, items_detail, parts, stock, cek


raw = get_data()
if raw is None:
    st.title("🏍️ Dasbor Mandalika Motor")
    st.info(
        "Data belum ditemukan. Letakkan **Data_Mandalika_Motor.xlsx** di folder yang "
        "sama dengan `app.py`, atau unggah lewat sidebar."
    )
    st.stop()

tx_all, items_all, parts, stock, cek = prepare(raw)

# ----------------------------------------------------------------------------
# SIDEBAR FILTER
# ----------------------------------------------------------------------------
st.sidebar.header("🔎 Filter")
dmin, dmax = tx_all["tanggal"].min().date(), tx_all["tanggal"].max().date()
rentang = st.sidebar.date_input("Rentang tanggal", (dmin, dmax), min_value=dmin, max_value=dmax)
if isinstance(rentang, tuple) and len(rentang) == 2:
    d0, d1 = rentang
else:
    d0, d1 = dmin, dmax

metode = st.sidebar.multiselect(
    "Metode pembayaran",
    sorted(tx_all["metode_bayar"].unique()),
    default=sorted(tx_all["metode_bayar"].unique()),
)
status_pilihan = st.sidebar.multiselect(
    "Status transaksi", ["Normal", "Anomali"], default=["Normal", "Anomali"]
)

tx = tx_all[
    (tx_all["tanggal"].dt.date >= d0)
    & (tx_all["tanggal"].dt.date <= d1)
    & (tx_all["metode_bayar"].isin(metode))
    & (tx_all["status"].isin(status_pilihan))
]
items = items_all[items_all["no_nota"].isin(tx["no_nota"])]

st.title("🏍️ Dasbor Analisis Transaksi Mandalika Motor")
st.caption(
    f"Periode {d0:%d %b %Y} - {d1:%d %b %Y} · {len(tx):,} transaksi terpilih dari {len(tx_all):,}"
)

if tx.empty:
    st.warning("Tidak ada data untuk filter yang dipilih.")
    st.stop()

tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Ringkasan", "🚨 Deteksi Anomali", "🛒 Market Basket", "🧹 Kualitas Data"]
)

# ----------------------------------------------------------------------------
# TAB 1 - RINGKASAN
# ----------------------------------------------------------------------------
with tab1:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transaksi", f"{len(tx):,}")
    c2.metric("Total Nilai Transaksi", rupiah(tx["total"].sum()))
    c3.metric("Rata-rata per Transaksi", rupiah(tx["total"].mean()))
    c4.metric("Persentase Anomali", f"{tx['is_anomaly'].mean() * 100:.1f}%")

    col_a, col_b = st.columns([2, 1])
    with col_a:
        bulanan = tx.groupby("bulan").agg(
            nilai=("total", "sum"), transaksi=("no_nota", "count")
        ).reset_index()
        fig = px.bar(bulanan, x="bulan", y="nilai", title="Nilai Transaksi per Bulan",
                     labels={"bulan": "Bulan", "nilai": "Total (Rp)"})
        st.plotly_chart(fig, width="stretch")
    with col_b:
        mb = tx["metode_bayar"].value_counts().reset_index()
        mb.columns = ["metode_bayar", "jumlah"]
        fig = px.pie(mb, names="metode_bayar", values="jumlah", hole=0.45,
                     title="Metode Pembayaran")
        st.plotly_chart(fig, width="stretch")

    col_c, col_d = st.columns(2)
    with col_c:
        jam = tx.groupby("jam_transaksi").size().reset_index(name="jumlah")
        fig = px.bar(jam, x="jam_transaksi", y="jumlah", title="Transaksi per Jam",
                     labels={"jam_transaksi": "Jam", "jumlah": "Jumlah Transaksi"})
        fig.update_xaxes(dtick=1)
        st.plotly_chart(fig, width="stretch")
    with col_d:
        top = (
            items.groupby("nama").agg(transaksi=("no_nota", "nunique"))
            .nlargest(10, "transaksi").reset_index().sort_values("transaksi")
        )
        fig = px.bar(top, x="transaksi", y="nama", orientation="h",
                     title="10 Produk/Jasa Paling Sering Dibeli",
                     labels={"transaksi": "Jumlah Transaksi", "nama": ""})
        st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# TAB 2 - ANOMALI
# ----------------------------------------------------------------------------
with tab2:
    anom = tx[tx["is_anomaly"]]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Transaksi Anomali", f"{len(anom):,}")
    k2.metric("Transaksi Normal", f"{(~tx['is_anomaly']).sum():,}")
    k3.metric("Rata-rata Barang (Normal)",
              f"{tx.loc[~tx['is_anomaly'], 'total_barang'].mean():.2f}")
    k4.metric("Rata-rata Barang (Anomali)",
              f"{anom['total_barang'].mean():.2f}" if len(anom) else "-")

    a1, a2 = st.columns(2)
    with a1:
        jenis = anom["anomaly_type"].value_counts().reset_index()
        jenis.columns = ["jenis", "jumlah"]
        fig = px.bar(jenis, x="jumlah", y="jenis", orientation="h",
                     title="Distribusi Jenis Anomali",
                     labels={"jenis": "", "jumlah": "Jumlah Transaksi"})
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig, width="stretch")
    with a2:
        fig = px.box(tx, x="status", y="total", color="status", log_y=True,
                     category_orders={"status": ["Normal", "Anomali"]},
                     title="Nominal Transaksi: Normal vs Anomali (skala log)",
                     labels={"status": "", "total": "Total (Rp)"})
        st.plotly_chart(fig, width="stretch")

    a3, a4 = st.columns(2)
    with a3:
        pa = pd.crosstab(tx["metode_bayar"], tx["status"], normalize="index") * 100
        pa = pa.reset_index().melt(id_vars="metode_bayar", var_name="status", value_name="persen")
        fig = px.bar(pa, x="metode_bayar", y="persen", color="status", barmode="stack",
                     title="Persentase Anomali per Metode Pembayaran",
                     labels={"metode_bayar": "Metode", "persen": "Persentase (%)"})
        st.plotly_chart(fig, width="stretch")
    with a4:
        ks = tx.groupby(["kategori_selisih", "status"]).size().reset_index(name="jumlah")
        fig = px.bar(ks, x="kategori_selisih", y="jumlah", color="status", barmode="group",
                     title="Selisih Pembayaran (received - expected)",
                     labels={"kategori_selisih": "Kategori", "jumlah": "Jumlah Transaksi"})
        st.plotly_chart(fig, width="stretch")

    a5, a6 = st.columns(2)
    with a5:
        fig = px.box(anom, x="anomaly_type", y="total_barang", color="anomaly_type",
                     title="Jumlah Barang per Jenis Anomali",
                     labels={"anomaly_type": "", "total_barang": "Total Barang"})
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch")
    with a6:
        ring = anom.groupby("anomaly_type")["total"].agg(
            ["count", "mean", "median", "min", "max"]
        ).round(0).reset_index()
        ring.columns = ["Jenis Anomali", "Jumlah", "Rata-rata", "Median", "Min", "Maks"]
        st.markdown("**Statistik nominal per jenis anomali (Rp)**")
        st.dataframe(ring, width="stretch", hide_index=True)

    st.subheader("Penjualan di Bawah Harga Modal")
    di_bawah = items[
        (~items["is_jasa"].fillna(False))
        & items["harga_beli"].notna()
        & (items["harga_satuan"] < items["harga_beli"])
    ].copy()
    di_bawah["selisih_harga"] = di_bawah["harga_beli"] - di_bawah["harga_satuan"]
    di_bawah["potensi_kerugian"] = di_bawah["selisih_harga"] * di_bawah["jumlah"]

    m1, m2 = st.columns(2)
    m1.metric("Kasus Jual di Bawah Modal", f"{len(di_bawah):,}")
    m2.metric("Estimasi Potensi Kerugian", rupiah(di_bawah["potensi_kerugian"].sum()))

    if len(di_bawah):
        top_rugi = di_bawah.nlargest(10, "potensi_kerugian").copy()
        top_rugi["label"] = top_rugi["kode_part"] + " - " + top_rugi["nama"]
        fig = px.bar(top_rugi.sort_values("potensi_kerugian"), x="potensi_kerugian", y="label",
                     orientation="h", title="10 Kasus dengan Potensi Kerugian Terbesar",
                     labels={"potensi_kerugian": "Potensi Kerugian (Rp)", "label": ""})
        st.plotly_chart(fig, width="stretch")

    st.subheader("Daftar Transaksi Anomali")
    cols = ["no_nota", "tanggal", "jam", "metode_bayar", "total", "expected_amount",
            "received_amount", "selisih_pembayaran", "anomaly_type", "total_barang", "jenis_barang"]
    tabel = anom[cols].sort_values("tanggal")
    st.dataframe(tabel, width="stretch", hide_index=True)
    st.download_button("⬇️ Unduh CSV anomali", tabel.to_csv(index=False).encode("utf-8"),
                       "transaksi_anomali.csv", "text/csv")

# ----------------------------------------------------------------------------
# TAB 3 - MARKET BASKET
# ----------------------------------------------------------------------------
with tab3:
    basket = items.drop_duplicates(subset=["no_nota", "kode_part"])
    spare = basket[~basket["is_jasa"].fillna(False)]

    b1, b2, b3 = st.columns(3)
    b1.metric("Item Sparepart", f"{len(spare):,}")
    b2.metric("Item Jasa", f"{int(basket['is_jasa'].fillna(False).sum()):,}")
    b3.metric("Transaksi dengan Sparepart", f"{spare['no_nota'].nunique():,}")

    c1, c2 = st.columns(2)
    with c1:
        pj = basket.assign(jenis=np.where(basket["is_jasa"], "Jasa", "Sparepart"))
        pj = pj.groupby("jenis").agg(jumlah_item=("kode_part", "count")).reset_index()
        fig = px.bar(pj, x="jenis", y="jumlah_item", title="Jasa vs Sparepart",
                     labels={"jenis": "", "jumlah_item": "Jumlah Item"})
        st.plotly_chart(fig, width="stretch")
    with c2:
        kat = spare.groupby("kategori").agg(jumlah_item=("kode_part", "count")).reset_index()
        fig = px.bar(kat.sort_values("jumlah_item"), x="jumlah_item", y="kategori",
                     orientation="h", title="Pembelian Sparepart per Kategori",
                     labels={"jumlah_item": "Jumlah Item", "kategori": ""})
        st.plotly_chart(fig, width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        ukuran = spare.groupby("no_nota")["kode_part"].nunique().value_counts().sort_index()
        ukuran = ukuran.reset_index()
        ukuran.columns = ["jenis_sparepart", "jumlah_transaksi"]
        fig = px.bar(ukuran, x="jenis_sparepart", y="jumlah_transaksi",
                     title="Jumlah Jenis Sparepart per Transaksi",
                     labels={"jenis_sparepart": "Jenis Sparepart Berbeda",
                             "jumlah_transaksi": "Jumlah Transaksi"})
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, width="stretch")
    with c4:
        n_top = st.slider("Jumlah kombinasi teratas", 5, 20, 10)
        grup = spare.groupby("no_nota")["nama"].apply(lambda x: sorted(set(x)))
        pasangan = Counter()
        for lst in grup:
            if len(lst) >= 2:
                pasangan.update(combinations(lst, 2))
        if pasangan:
            ps = pd.DataFrame(pasangan.items(), columns=["kombinasi", "jumlah_transaksi"])
            ps["kombinasi"] = ps["kombinasi"].apply(" + ".join)
            ps = ps.nlargest(n_top, "jumlah_transaksi").sort_values("jumlah_transaksi")
            fig = px.bar(ps, x="jumlah_transaksi", y="kombinasi", orientation="h",
                         title=f"{n_top} Kombinasi Sparepart Sering Dibeli Bersamaan",
                         labels={"jumlah_transaksi": "Jumlah Transaksi", "kombinasi": ""})
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Belum ada transaksi dengan ≥ 2 sparepart pada filter ini.")

    st.subheader("Tren Pembelian Kategori Sparepart")
    tren = spare.merge(tx[["no_nota", "bulan"]], on="no_nota")
    top_kat = st.multiselect(
        "Kategori", sorted(tren["kategori"].dropna().unique()),
        default=tren["kategori"].value_counts().head(5).index.tolist(),
    )
    tren = tren[tren["kategori"].isin(top_kat)]
    tren = tren.groupby(["bulan", "kategori"]).size().reset_index(name="jumlah_pembelian")
    fig = px.line(tren, x="bulan", y="jumlah_pembelian", color="kategori", markers=True,
                  labels={"bulan": "Bulan", "jumlah_pembelian": "Jumlah Pembelian"})
    st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# TAB 4 - KUALITAS DATA
# ----------------------------------------------------------------------------
with tab4:
    st.markdown("Ringkasan pemeriksaan data (menggunakan seluruh data, tidak terpengaruh filter).")
    ringkasan = pd.DataFrame({
        "Dataset": ["transactions", "transaction_items", "parts", "stock_movements", "cek_total"],
        "Baris": [len(raw[s]) for s in SHEETS],
        "Kolom": [raw[s].shape[1] for s in SHEETS],
        "Missing values": [int(raw[s].isnull().sum().sum()) for s in SHEETS],
        "Baris duplikat": [int(raw[s].duplicated().sum()) for s in SHEETS],
    })
    st.dataframe(ringkasan, width="stretch", hide_index=True)

    q1, q2, q3 = st.columns(3)
    orphan_nota = (~raw["transaction_items"]["no_nota"].isin(raw["transactions"]["no_nota"])).sum()
    orphan_part = (~raw["transaction_items"]["kode_part"].isin(raw["parts"]["kode"])).sum()
    orphan_stok = (~raw["stock_movements"]["kode_part"].isin(raw["parts"]["kode"])).sum()
    q1.metric("Nota item tanpa transaksi", int(orphan_nota))
    q2.metric("Kode part item tidak ada di parts", int(orphan_part))
    q3.metric("Kode part stok tidak ada di parts", int(orphan_stok))

    d1_, d2_ = st.columns(2)
    with d1_:
        st.markdown("**Status cek total nota**")
        st.dataframe(cek["status"].value_counts().rename_axis("status").reset_index(name="jumlah"),
                     hide_index=True, width="stretch")
    with d2_:
        dup = raw["transaction_items"][
            raw["transaction_items"].duplicated(subset=["no_nota", "kode_part"], keep=False)
        ].sort_values(["no_nota", "kode_part"])
        st.markdown(f"**Item duplikat (nota + kode part): {len(dup)} baris**")
        st.dataframe(dup, hide_index=True, width="stretch")

    st.markdown("**Pergerakan stok per bulan**")
    sm = stock.assign(bulan=stock["tanggal"].dt.to_period("M").astype(str))
    sm = sm.groupby(["bulan", "tipe"])["jumlah"].sum().reset_index()
    fig = px.bar(sm, x="bulan", y="jumlah", color="tipe", barmode="group",
                 labels={"bulan": "Bulan", "jumlah": "Jumlah"})
    st.plotly_chart(fig, width="stretch")
