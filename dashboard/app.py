"""Dashboard Streamlit Fase 9 - Enterprise Data System.

Membaca dwh.* dan live.* views (read-only) + data/export/hasil_analisis*.json
untuk menampilkan 6 halaman: Ringkasan, Wilayah, Cuaca & Jarak, Ulasan,
Kualitas Data, dan Modul Indonesia (BMKG). Data dan angka bersifat
ASOSIASI (bukan sebab-akibat); dataset Olist Brasil dipakai sebagai proxy.

Menjalankan:  streamlit run dashboard/app.py
"""

import json
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import psycopg
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

# Gaya UI ala Forbes/Medium: bersih, kardi, angka besar sebagai metrik.
st.set_page_config(page_title="EDS Olist Dashboard", page_icon="📦", layout="wide")

# ---------------------------------------------------------------------------
# Koneksi database
# ---------------------------------------------------------------------------
@st.cache_resource
def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def query(sql: str) -> pd.DataFrame:
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(sql)
        cols = [d.name for d in cur.description]
        rows = cur.fetchall()
    return pd.DataFrame(rows, columns=cols)


# ---------------------------------------------------------------------------
# Load hasil analisis & metadata
# ---------------------------------------------------------------------------
@st.cache_data(ttl=600)
def load_hasil() -> dict:
    path = ROOT / "data" / "export" / "hasil_analisis_detail.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


ANALISIS = load_hasil()
BMKG_ATRIBUSI = "Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)"
DATA_PROXY = "Dataset utama adalah Olist (Brasil) sebagai proxy karena data pengiriman Indonesia yang terbuka/asli/bertanggal tidak ditemukan. Hasil bersifat asosiasi, bukan sebab-akibat."

# ---------------------------------------------------------------------------
# Headers / nav
# ---------------------------------------------------------------------------
def render_navbar():
    st.title("📦 EDS — Risiko Keterlambatan Pengiriman")
    st.caption("Enterprise Data System · Olist (proxy) + BMKG · near real-time (micro-batch, **bukan streaming**)")


# ---------------------------------------------------------------------------
# Halaman 1: Ringkasan
# ---------------------------------------------------------------------------
def page_ringkasan():
    st.header("Ringkasan Eksekutif")
    es = query("SELECT * FROM dwh.vw_ringkasan_eksekutif").iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pesanan", f"{int(es['total_orders']):,}")
    c2.metric("Terlambat", f"{int(es['late_orders']):,}")
    c3.metric("Laju Keterlambatan", f"{es['late_pct']:.2f}%")
    c4.metric("Rata-rata Skor Ulasan", f"{es['avg_review_score']:.2f}")
    c5, c6 = st.columns(2)
    c5.metric("Rata-rata Delay (hari)", f"{es['avg_delay_days']:.2f}")
    c6.metric("Keluhan pengiriman (dari terklasifikasi)", f"{es['pct_keluhan_dari_terklasifikasi']:.2f}%")
    st.caption(f"Cakupan: {es['min_tanggal_beli']} s.d. {es['max_tanggal_beli']}")

    # Proporsi keluhan overall dari detail
    q5 = ANALISIS.get("q5", {})
    if q5:
        st.markdown("---")
        st.markdown("**Insight ringkas:**")
        st.markdown(
            f"- Sekitar **{q5.get('pct_keluhan_classified', float('nan')):.1f}%** dari komentar "
            f"terklasifikasi ({q5.get('n_classified'):,}) mengandung keluhan pengiriman "
            f"(state tertinggi ≥100 komentar: **{q5.get('top_state_100', {}).get('state')}** "
            f"{q5.get('top_state_100', {}).get('pct'):.1f}%)."
        )
    st.caption(DATA_PROXY)


# ---------------------------------------------------------------------------
# Halaman 2: Wilayah
# ---------------------------------------------------------------------------
def _fmt_pct(x):
    return f"{x:.2f}%"


def page_wilayah():
    st.header("Wilayah — Q1 & Q5")
    st.caption("Proporsi keterlambatan dan keluhan per wilayah tujuan (state). Hanya baris dengan total order ≥ 100 ditampilkan untuk stabilitas estimasi (aturan T2).")

    # Q1 per wilayah
    qry_wil = query("""
        SELECT state_pelanggan, total_orders, late_orders, late_pct, avg_review_score
        FROM dwh.vw_q1_keterlambatan_wilayah
        WHERE total_orders >= 100
        ORDER BY late_pct DESC
    """)
    qry_wil["label"] = qry_wil["state_pelanggan"] + " (n=" + qry_wil["total_orders"].astype(str) + ")"

    col_a, col_b = st.columns([1, 1])
    with col_a:
        st.subheader("Q1 · Tingkat telat per wilayah")
        if not qry_wil.empty:
            fig = px.bar(
                qry_wil.sort_values("late_pct", ascending=True),
                x="late_pct", y="label",
                orientation="h",
                labels={"late_pct": "% telat", "label": ""},
                text=[_fmt_pct(x) for x in qry_wil["late_pct"]],
            )
            fig.update_layout(height=max(350, 22 * len(qry_wil)))
            st.plotly_chart(fig, width="stretch")
            top = qry_wil.iloc[0]
            st.markdown(f"**Insight:** Wilayah {top['state_pelanggan']} punya laju telat **{top['late_pct']:.2f}%** dari {top['total_orders']:,} pesanan (tertinggi di antara state ≥100 pesanan).")
    with col_b:
        st.subheader("Q5 · Keluhan pengiriman per wilayah")
        qry_kel = query("""
            SELECT state_pelanggan, total_orders, total_terklasifikasi,
                   keluhan_true, pct_keluhan_terklasifikasi
            FROM dwh.vw_q5_keluhan_wilayah
            WHERE total_terklasifikasi >= 100
            ORDER BY pct_keluhan_terklasifikasi DESC
        """)
        if not qry_kel.empty:
            qry_kel["label"] = qry_kel["state_pelanggan"] + " (n=" + qry_kel["total_terklasifikasi"].astype(str) + ")"
            fig2 = px.bar(
                qry_kel.sort_values("pct_keluhan_terklasifikasi", ascending=True),
                x="pct_keluhan_terklasifikasi", y="label",
                orientation="h",
                labels={"pct_keluhan_terklasifikasi": "% komentar keluhan (terklasifikasi)", "label": ""},
                text=[_fmt_pct(x) for x in qry_kel["pct_keluhan_terklasifikasi"]],
                color_discrete_sequence=["#d62728"],
            )
            fig2.update_layout(height=max(350, 22 * len(qry_kel)))
            st.plotly_chart(fig2, width="stretch")
            topk = qry_kel.iloc[0]
            st.markdown(f"**Insight:** {topk['state_pelanggan']} memuncaki proporsi komentar keluhan pengiriman (**{topk['pct_keluhan_terklasifikasi']:.2f}%** dari {topk['total_terklasifikasi']:,} komentar terklasifikasi).")


# ---------------------------------------------------------------------------
# Halaman 3: Cuaca & Jarak
# ---------------------------------------------------------------------------
def page_cuaca_jarak():
    st.header("Cuaca & Jarak — Q2 & Q3")
    st.caption("Asosiasi jarak penjual–pembeli dan curah hujan transit dengan keterlambatan. **Bukan sebab-akibat.**")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Q2 · Korelasi Spearman jarak vs delay")
        q2 = ANALISIS.get("q2", {})
        if q2:
            rho = q2.get("spearman_delay_days")
            ci = q2.get("spearman_delay_days_ci_95", [float("nan"), float("nan")])
            st.metric("ρ jarak vs delay_days", f"{rho:.3f}", f"CI95 [{ci[0]:.3f}, {ci[1]:.3f}]")
            rho_l = q2.get("spearman_is_late")
            st.metric("ρ jarak vs status telat", f"{rho_l:.3f}")
            st.markdown(
                f"**Insight:** Korelasi Spearman jarak vs selisih hari adalah **ρ={rho:.3f}** "
                f"(n={q2.get('n'):,}), berkebalikan dengan intuisi umum — jarak bukan penjelas utama "
                f"waktu tiba; kecepatan/estimasi kurir serta variabel lain lebih berperan."
            )
        st.subheader("Distribusi laju telat menurut bin jarak (view)")
        bins = query("SELECT jarak_bin, total_orders, late_pct FROM dwh.vw_q2_jarak_bins")
        if not bins.empty:
            fig = px.line(
                bins, x="jarak_bin", y="late_pct",
                markers=True,
                labels={"jarak_bin": "", "late_pct": "% telat"},
            )
            st.plotly_chart(fig, width="stretch")
            st.dataframe(bins, width="stretch")

    with c2:
        st.subheader("Q3 · Curah hujan transit (tertile) vs keterlambatan")
        tt = query("SELECT tertile_label, total_orders, late_pct FROM dwh.vw_q3_cuaca_tertile")
        q3 = ANALISIS.get("q3", {})
        if not tt.empty:
            fig = px.bar(
                tt, x="tertile_label", y="late_pct",
                labels={"tertile_label": "", "late_pct": "% telat"},
                text=[_fmt_pct(x) for x in tt["late_pct"]],
            )
            st.plotly_chart(fig, width="stretch")
        if q3:
            st.markdown(
                f"**Insight:** Selisih laju telat **T3 vs T1** curah hujan transit = "
                f"**{q3.get('diff_t3_t1_pp')}** poin persen (CI95 {q3.get('diff_t3_t1_ci_95')}); "
                f"χ² signifikan (p_holm≈{q3.get('p_holm'):.2e}) tetapi **Cramér's V = {q3.get('cramers_v')}** "
                f"(efek lemah) — cuaca berasosiasi dengan keterlambatan, bukan penyebabnya."
            )
            if q3.get("control_sp"):
                sp = q3["control_sp"]
                st.markdown(f"*Kontrol state SP:* Cramér's V = {sp['cramers_v']} (n={sp['n']:,}).")
            strata = q3.get("control_distance_strata", [])
            if strata:
                st.dataframe(pd.DataFrame(strata), width="stretch")

    st.caption(DATA_PROXY)


# ---------------------------------------------------------------------------
# Halaman 4: Ulasan
# ---------------------------------------------------------------------------
def page_ulasan():
    st.header("Ulasan — Q4")
    q4 = ANALISIS.get("q4", {})
    tbl = query("SELECT * FROM dwh.vw_q4_skor_ulasan")
    st.subheader("Perbandingan skor ulasan: terlambat vs tepat waktu")
    st.dataframe(tbl, width="stretch")
    if q4:
        d = q4.get("diff_mean")
        c1, c2, c3 = st.columns(3)
        c1.metric("Rata-rata skor (tepat waktu)", f"{q4.get('mean_ontime'):.2f}")
        c2.metric("Rata-rata skor (terlambat)", f"{q4.get('mean_late'):.2f}")
        c3.metric("Selisih rata-rata", f"{d:.2f}")
        st.markdown(
            f"**Insight:** Pesanan yang tepat waktu mendapat skor rata-rata **{q4.get('mean_ontime'):.2f}**, "
            f"sementara yang terlambat **{q4.get('mean_late'):.2f}** — selisih **{d:.2f}** poin "
            f"(rank-biserial r={q4.get('rank_biserial_r')}, p_holm≈{q4.get('p_holm'):.2e}); "
            f"Mann-Whitney U signifikan, efek besar."
        )
    st.caption(DATA_PROXY)


# ---------------------------------------------------------------------------
# Halaman 5: Kualitas Data
# ---------------------------------------------------------------------------
def page_kualitas():
    st.header("Kualitas Data")
    dq = query("SELECT * FROM dwh.vw_dq_ringkasan")
    if dq.empty:
        st.info("Belum ada hasil DQ tersimpan di dwh.dq_hasil.")
        return
    st.subheader(f"Run terbaru · {dq['checked_at'].iloc[0]}")
    dq_show = dq[["dq_id", "rule_code", "aspect", "schema_name", "table_name",
                  "severity", "status", "before_checked", "before_failed", "before_failure_pct",
                  "after_failed", "after_failure_pct", "threshold_pct", "action"]].copy()
    st.dataframe(dq_show, width="stretch")

    status_count = dq["status"].value_counts().to_dict()
    c1, c2 = st.columns(2)
    c1.metric("Rules LULUS", dq.get("status").eq("PASS").sum())
    c2.metric("Rules GAGAL (sebelum aksi)", dq.get("status").eq("FAIL").sum())

    # Aspek DQ yang dipakai (min. 3)
    aspects = sorted(dq["aspect"].dropna().unique())
    st.markdown("**Aspek data quality yang dipantau:** " + ", ".join(aspects))
    st.caption("Minimum 3 aspek: completeness, accuracy, consistency, uniqueness, validity, timeliness.")


# ---------------------------------------------------------------------------
# Halaman 6: Modul Indonesia (BMKG)
# ---------------------------------------------------------------------------
def page_bmkg():
    st.header("Modul Indonesia — BMKG")
    st.caption(BMKG_ATRIBUSI)
    segar = query("SELECT * FROM live.vw_kesegaran_data").iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Baris cuaca BMKG (raw)", f"{int(segar['bmkg_raw_rows']):,}")
    c2.metric("Fetched terakhir BMKG", str(segar["bmkg_last_fetched_at"])[:19])
    c3.metric("Batch replay live terakhir", int(segar["live_last_batch_id"]))

    st.subheader("Duplikasi adm4 + analysis_date (aturan U4)")
    st.caption("Data BMKG hanya diperbarui 2x sehari (00:00 & 12:00 UTC), sehingga polling berkala menghasilkan duplikat (adm4, analysis_date) — didokumentasikan sebagai demo *uniqueness* U4.")
    u4 = query("SELECT * FROM live.vw_bmkg_u4_summary")
    if not u4.empty:
        st.dataframe(u4, width="stretch")

    st.subheader("Prakiraan cuaca terbaru per wilayah")
    pra = query("SELECT * FROM live.vw_bmkg_prakiraan_terbaru")
    if not pra.empty and pra.shape[0] > 0:
        n_per_city = 16  # 2 hari x 8 slot
        recent = pra.groupby("adm4").head(n_per_city)
        # strip nan rows
        recent = recent.dropna(subset=["local_datetime"]).copy()
        st.dataframe(
            recent[["adm4", "provinsi", "kotkab", "desa", "local_datetime", "suhu_c", "curah_hujan_mm", "kelembapan_pct", "kecepatan_angin_kmh", "kondisi_cuaca", "atribusi_bmkg"]],
            width="stretch", height=400,
        )
    else:
        st.info("Belum ada prakiraan BMKG. Jalankan `python -m etl.bmkg_poller` dahulu.")


# ---------------------------------------------------------------------------
# Pemisahan: dataset dwh (read-only) vs skema live
# ---------------------------------------------------------------------------
def page_kesegaran():
    st.header("Kesegaran Data (near real-time)")
    segar = query("SELECT * FROM live.vw_kesegaran_data").iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("DWH pesanan", f"{int(segar['dwh_total_orders']):,}")
    c2.metric("DWH loaded terakhir", str(segar["dwh_last_loaded_at"])[:19])
    c3.metric("Live simulasi", f"{int(segar['live_sim_orders']):,}")
    c4.metric("Live simulated terakhir", str(segar["live_last_simulated_at"])[:19])
    st.markdown("Skema `dwh` dibaca **read-only**; data near real-time dari replay simulator masuk ke skema `live` — keduanya tidak saling mengubah.")
    st.caption("Near real-time = micro-batch (simulasi replay), bukan streaming.")


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
def main():
    render_navbar()
    with st.sidebar:
        st.markdown("## Navigasi")
        page = st.radio(
            "Pilih halaman",
            [
                "Ringkasan",
                "Wilayah",
                "Cuaca & Jarak",
                "Ulasan",
                "Kualitas Data",
                "Modul Indonesia",
                "Kesegaran Data",
            ],
        )
        st.caption(f"RANDOM_SEED={os.getenv('RANDOM_SEED', '42')} · Bootstrap 1000x · asosiasi bukan kausal")
        if st.button("🔄 Segarkan data"):
            get_connection.clear()
            load_hasil.clear()
            st.rerun()

    if page == "Ringkasan":
        page_ringkasan()
    elif page == "Wilayah":
        page_wilayah()
    elif page == "Cuaca & Jarak":
        page_cuaca_jarak()
    elif page == "Ulasan":
        page_ulasan()
    elif page == "Kualitas Data":
        page_kualitas()
    elif page == "Modul Indonesia":
        page_bmkg()
    elif page == "Kesegaran Data":
        page_kesegaran()

    st.markdown("---")
    st.caption("© Proyek EDS · Data: Olist Brazilian E-Commerce (proxy) · Cuaca: Open-Meteo + BMKG · Tidak untuk produksi.")


if __name__ == "__main__":
    main()