"""Analisis statistik Q1-Q5 untuk Fase 9 (reproducible, RANDOM_SEED=42).

Membaca dwh.fact_pengiriman (read-only), menjalankan uji statistik non-parametrik,
bootstrap interval kepercayaan 95%, kontrol jarak/wilayah untuk Q3, serta koreksi
uji berganda (Holm-Bonferroni). Hasil bersifat ASOSIASI, bukan sebab-akibat.
"""

import json
import logging
import os
import sys
from pathlib import Path

# Windows: batasi thread BLAS agar tidak gagal alokasi memori pada dataset ~96 ribu baris.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv
from scipy import stats


ROOT = Path(__file__).resolve().parents[1]
EXPORT_DIR = ROOT / "data" / "export"
OUTPUT_CSV = EXPORT_DIR / "hasil_analisis.csv"
OUTPUT_DETAIL_JSON = EXPORT_DIR / "hasil_analisis_detail.json"
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "analyze_q1_q5.log"

SEED = 42
N_BOOT = 1000


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def bootstrap_mean_ci(values: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT) -> tuple[float, float]:
    n = len(values)
    if n == 0:
        return (float("nan"), float("nan"))
    means = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        means[i] = values[idx].mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return (float(lo), float(hi))


def bootstrap_diff_ci(a: np.ndarray, b: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT) -> tuple[float, float]:
    na, nb = len(a), len(b)
    diffs = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        ia = rng.integers(0, na, size=na)
        ib = rng.integers(0, nb, size=nb)
        diffs[i] = a[ia].mean() - b[ib].mean()
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return (float(lo), float(hi))


def bootstrap_spearman_ci(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT) -> tuple[float, float]:
    n = len(x)
    rhos = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        rho, _ = stats.spearmanr(x[idx], y[idx])
        rhos[i] = rho
    lo, hi = np.percentile(rhos, [2.5, 97.5])
    return (float(lo), float(hi))


def holm_bonferroni(pvals: list[float]) -> list[float]:
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda t: t[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = min(1.0, (m - rank) * p)
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted


def load_fact_dataframe(conn) -> pd.DataFrame:
    sql = """
    SELECT
        f.order_id,
        dt.tahun,
        dt.bulan,
        TO_CHAR(dt.tanggal, 'YYYY-MM') AS periode_ym,
        f.tanggal_beli,
        f.tanggal_serah_kurir,
        f.tanggal_tiba,
        f.tanggal_estimasi,
        f.delay_days,
        f.is_late,
        f.jarak_km::float8 AS jarak_km,
        f.review_score::float8 AS review_score,
        f.ada_keluhan_pengiriman,
        f.state_pelanggan,
        f.state_penjual,
        f.seller_id,
        f.precip_transit_mm::float8 AS precip_transit_mm,
        f.hari_hujan_transit,
        f.angin_maks_transit::float8 AS angin_maks_transit
    FROM dwh.fact_pengiriman f
    JOIN dwh.dim_tanggal dt ON dt.date_key = f.tanggal_beli_key
    ORDER BY f.order_id;
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        cols = [d.name for d in cur.description]
        rows = cur.fetchall()
    return pd.DataFrame(rows, columns=cols)


def main() -> int:
    setup_logging()
    seed = int(os.getenv("RANDOM_SEED", SEED))
    rng = np.random.default_rng(seed)

    with get_connection() as conn:
        df = load_fact_dataframe(conn)

    logging.info("Memuat dwh.fact_pengiriman: %s baris (seed=%s, n_boot=%s)", len(df), seed, N_BOOT)

    summary_rows: list[dict] = []
    detail: dict = {
        "seed": seed,
        "n_bootstrap": N_BOOT,
        "total_orders": int(len(df)),
        "caveats": (
            "Seluruh uji bersifat ASOSIASI (bukan sebab-akibat); dataset Olist Brasil dipakai sebagai proxy; "
            "variabel pengganggu (jarak, wilayah, musim, kapasitas kurir) memengaruhi hasil; "
            "p-value dikoreksi dengan Holm-Bonferroni untuk uji berganda."
        ),
    }

    # --- Q1: Overall, Bulanan, Wilayah, Penjual ---
    late_arr = df["is_late"].astype(float).to_numpy()
    overall_late = float(late_arr.mean() * 100.0)
    ci_lo, ci_hi = bootstrap_mean_ci(late_arr * 100.0, rng)
    summary_rows.append({
        "kode_q": "Q1_OVERALL",
        "metrik": "Proporsi pesanan terlambat keseluruhan (%)",
        "n_sampel": int(len(df)),
        "nilai_estimasi": round(overall_late, 4),
        "ci_95_bawah": round(ci_lo, 4),
        "ci_95_atas": round(ci_hi, 4),
        "uji_statistik": "Bootstrap proporsi",
        "statistik_uji": None,
        "p_value_raw": None,
        "p_value_holm": None,
        "effect_size": None,
        "catatan": f"{int(df['is_late'].sum())} terlambat dari {len(df)} pesanan",
    })

    monthly = (
        df.groupby("periode_ym", as_index=False)
        .agg(total_orders=("order_id", "count"), late_orders=("is_late", "sum"))
        .sort_values("periode_ym")
    )
    monthly["late_pct"] = 100.0 * monthly["late_orders"] / monthly["total_orders"]
    monthly_valid = monthly[monthly["total_orders"] >= 100]
    peak_m = monthly_valid.loc[monthly_valid["late_pct"].idxmax()]
    low_m = monthly_valid.loc[monthly_valid["late_pct"].idxmin()]
    summary_rows.append({
        "kode_q": "Q1_BULAN_PUNCAK",
        "metrik": f"Bulan keterlambatan tertinggi (>=100 order): {peak_m['periode_ym']} (%)",
        "n_sampel": int(peak_m["total_orders"]),
        "nilai_estimasi": round(float(peak_m["late_pct"]), 4),
        "ci_95_bawah": None,
        "ci_95_atas": None,
        "uji_statistik": "Agregasi bulanan (filter T2 >= 100 order)",
        "statistik_uji": None,
        "p_value_raw": None,
        "p_value_holm": None,
        "effect_size": None,
        "catatan": f"{int(peak_m['late_orders'])}/{int(peak_m['total_orders'])} terlambat; terendah {low_m['periode_ym']} ({low_m['late_pct']:.2f}%)",
    })

    states = (
        df.groupby("state_pelanggan", as_index=False)
        .agg(total_orders=("order_id", "count"), late_orders=("is_late", "sum"))
    )
    states["late_pct"] = 100.0 * states["late_orders"] / states["total_orders"]
    states_100 = states[states["total_orders"] >= 100].sort_values("late_pct", ascending=False)
    top_state = states_100.iloc[0]
    top_state_arr = df.loc[df["state_pelanggan"] == top_state["state_pelanggan"], "is_late"].astype(float).to_numpy() * 100.0
    ts_lo, ts_hi = bootstrap_mean_ci(top_state_arr, rng)
    summary_rows.append({
        "kode_q": "Q1_WILAYAH_TERTINGGI",
        "metrik": f"State tujuan keterlambatan tertinggi (>=100 order): {top_state['state_pelanggan']} (%)",
        "n_sampel": int(top_state["total_orders"]),
        "nilai_estimasi": round(float(top_state["late_pct"]), 4),
        "ci_95_bawah": round(ts_lo, 4),
        "ci_95_atas": round(ts_hi, 4),
        "uji_statistik": "Bootstrap proporsi state",
        "statistik_uji": None,
        "p_value_raw": None,
        "p_value_holm": None,
        "effect_size": None,
        "catatan": f"{int(top_state['late_orders'])}/{int(top_state['total_orders'])} terlambat; SP={states.loc[states['state_pelanggan']=='SP','late_pct'].iloc[0]:.2f}%",
    })

    sellers = (
        df.dropna(subset=["seller_id"])
        .groupby(["seller_id", "state_penjual"], as_index=False)
        .agg(total_orders=("order_id", "count"), late_orders=("is_late", "sum"))
    )
    sellers["late_pct"] = 100.0 * sellers["late_orders"] / sellers["total_orders"]
    sellers_30 = sellers[sellers["total_orders"] >= 30].sort_values(["late_pct", "total_orders"], ascending=[False, False])
    top_seller = sellers_30.iloc[0]
    summary_rows.append({
        "kode_q": "Q1_PENJUAL_TERTINGGI",
        "metrik": f"Penjual utama keterlambatan tertinggi (>=30 order): {top_seller['seller_id'][:8]}... ({top_seller['state_penjual']}) (%)",
        "n_sampel": int(top_seller["total_orders"]),
        "nilai_estimasi": round(float(top_seller["late_pct"]), 4),
        "ci_95_bawah": None,
        "ci_95_atas": None,
        "uji_statistik": "Agregasi penjual utama (>=30 order)",
        "statistik_uji": None,
        "p_value_raw": None,
        "p_value_holm": None,
        "effect_size": None,
        "catatan": f"seller_id={top_seller['seller_id']}, {int(top_seller['late_orders'])}/{int(top_seller['total_orders'])} terlambat",
    })

    # --- Q2: Jarak vs Delay (Spearman) ---
    df_dist = df.dropna(subset=["jarak_km", "delay_days"]).copy()
    x_dist = df_dist["jarak_km"].to_numpy()
    y_delay = df_dist["delay_days"].to_numpy(dtype=float)
    y_late = df_dist["is_late"].to_numpy(dtype=float)

    rho_delay, p_q2_delay = stats.spearmanr(x_dist, y_delay)
    rho_delay_lo, rho_delay_hi = bootstrap_spearman_ci(x_dist, y_delay, rng)
    rho_late, p_q2_late = stats.spearmanr(x_dist, y_late)
    rho_late_lo, rho_late_hi = bootstrap_spearman_ci(x_dist, y_late, rng)

    # --- Q3: Cuaca Transit Tertile vs Delay (Chi-Square + Kontrol Jarak & State) ---
    df_w = df[
        df["precip_transit_mm"].notna()
        & df["tanggal_serah_kurir"].notna()
        & df["tanggal_beli"].notna()
        & (df["tanggal_serah_kurir"] >= df["tanggal_beli"])
    ].sort_values(["precip_transit_mm", "order_id"]).copy()

    # Exact NTILE(3) split matching PostgreSQL sql/60_views.sql
    n_w = len(df_w)
    tertile_idx = np.empty(n_w, dtype=int)
    splits = np.array_split(np.arange(n_w), 3)
    for t_num, idx_arr in enumerate(splits, start=1):
        tertile_idx[idx_arr] = t_num
    df_w["tertile_num"] = tertile_idx

    ct_q3 = pd.crosstab(df_w["tertile_num"], df_w["is_late"])
    chi2_q3, p_q3_chi2, dof_q3, _ = stats.chi2_contingency(ct_q3)
    cramers_v_q3 = float(np.sqrt(chi2_q3 / (n_w * (min(ct_q3.shape) - 1))))

    t1_late = df_w.loc[df_w["tertile_num"] == 1, "is_late"].astype(float).to_numpy() * 100.0
    t3_late = df_w.loc[df_w["tertile_num"] == 3, "is_late"].astype(float).to_numpy() * 100.0
    diff_t3_t1 = float(t3_late.mean() - t1_late.mean())
    diff_t3_t1_lo, diff_t3_t1_hi = bootstrap_diff_ci(t3_late, t1_late, rng)

    # Kontrol sederhana 1: khusus state SP (pasar terbesar)
    df_w_sp = df_w[df_w["state_pelanggan"] == "SP"]
    ct_sp = pd.crosstab(df_w_sp["tertile_num"], df_w_sp["is_late"])
    chi2_sp, p_q3_sp, _, _ = stats.chi2_contingency(ct_sp)
    v_sp = float(np.sqrt(chi2_sp / (len(df_w_sp) * (min(ct_sp.shape) - 1))))

    # Kontrol sederhana 2: stratifikasi jarak (<200 km, 200-500 km, >=500 km)
    df_w_dist = df_w.dropna(subset=["jarak_km"]).copy()
    df_w_dist["dist_stratum"] = pd.cut(
        df_w_dist["jarak_km"],
        bins=[-0.01, 200.0, 500.0, 1e9],
        labels=["<200 km", "200-500 km", ">=500 km"],
    )
    strata_results = []
    for s_label, grp in df_w_dist.groupby("dist_stratum", observed=True):
        ct_s = pd.crosstab(grp["tertile_num"], grp["is_late"])
        c2_s, p_s, _, _ = stats.chi2_contingency(ct_s)
        v_s = float(np.sqrt(c2_s / (len(grp) * (min(ct_s.shape) - 1))))
        r_t1 = float(grp.loc[grp["tertile_num"] == 1, "is_late"].mean() * 100.0)
        r_t3 = float(grp.loc[grp["tertile_num"] == 3, "is_late"].mean() * 100.0)
        strata_results.append({
            "stratum": str(s_label),
            "n": int(len(grp)),
            "late_t1_pct": round(r_t1, 2),
            "late_t3_pct": round(r_t3, 2),
            "diff_t3_t1_pp": round(r_t3 - r_t1, 2),
            "chi2": round(float(c2_s), 3),
            "p_value": float(p_s),
            "cramers_v": round(v_s, 4),
        })

    # --- Q4: Review Score Terlambat vs Tepat Waktu (Mann-Whitney U + Effect Size) ---
    df_rev = df.dropna(subset=["review_score"]).copy()
    late_scores = df_rev.loc[df_rev["is_late"] == True, "review_score"].to_numpy(dtype=float)
    ontime_scores = df_rev.loc[df_rev["is_late"] == False, "review_score"].to_numpy(dtype=float)
    u_stat, p_q4 = stats.mannwhitneyu(late_scores, ontime_scores, alternative="two-sided")
    n1, n2 = len(late_scores), len(ontime_scores)
    # Rank-biserial correlation: negative means late_scores tend to be lower than ontime_scores
    rank_biserial = float((2.0 * u_stat) / (n1 * n2) - 1.0)
    score_diff = float(late_scores.mean() - ontime_scores.mean())
    score_diff_lo, score_diff_hi = bootstrap_diff_ci(late_scores, ontime_scores, rng)

    # --- Q5: Keluhan per Wilayah ---
    df_kel_valid = df.dropna(subset=["ada_keluhan_pengiriman"]).copy()
    kel_arr = df_kel_valid["ada_keluhan_pengiriman"].astype(float).to_numpy() * 100.0
    overall_kel = float(kel_arr.mean())
    kel_lo, kel_hi = bootstrap_mean_ci(kel_arr, rng)
    kel_states = (
        df_kel_valid.groupby("state_pelanggan", as_index=False)
        .agg(total_classified=("order_id", "count"), keluhan_true=("ada_keluhan_pengiriman", "sum"))
    )
    kel_states["pct_keluhan"] = 100.0 * kel_states["keluhan_true"] / kel_states["total_classified"]
    kel_states_100 = kel_states[kel_states["total_classified"] >= 100].sort_values("pct_keluhan", ascending=False)
    top_kel_state = kel_states_100.iloc[0]

    # --- Koreksi Holm-Bonferroni untuk uji hipotesis utama ---
    raw_pvals = [
        float(p_q2_delay),
        float(p_q2_late),
        float(p_q3_chi2),
        float(p_q3_sp),
        float(p_q4),
    ] + [float(s["p_value"]) for s in strata_results]
    holm_pvals = holm_bonferroni(raw_pvals)

    summary_rows.extend([
        {
            "kode_q": "Q2_JARAK_DELAY_DAYS",
            "metrik": "Korelasi Spearman jarak_km vs delay_days",
            "n_sampel": int(len(df_dist)),
            "nilai_estimasi": round(float(rho_delay), 4),
            "ci_95_bawah": round(rho_delay_lo, 4),
            "ci_95_atas": round(rho_delay_hi, 4),
            "uji_statistik": "Spearman rank correlation",
            "statistik_uji": round(float(rho_delay), 4),
            "p_value_raw": float(p_q2_delay),
            "p_value_holm": float(holm_pvals[0]),
            "effect_size": round(float(rho_delay), 4),
            "catatan": "Arah positif berarti jarak lebih jauh berasosiasi dengan selisih hari lebih besar (lebih lambat/kurang cepat)",
        },
        {
            "kode_q": "Q2_JARAK_IS_LATE",
            "metrik": "Korelasi Spearman jarak_km vs is_late (0/1)",
            "n_sampel": int(len(df_dist)),
            "nilai_estimasi": round(float(rho_late), 4),
            "ci_95_bawah": round(rho_late_lo, 4),
            "ci_95_atas": round(rho_late_hi, 4),
            "uji_statistik": "Spearman rank correlation",
            "statistik_uji": round(float(rho_late), 4),
            "p_value_raw": float(p_q2_late),
            "p_value_holm": float(holm_pvals[1]),
            "effect_size": round(float(rho_late), 4),
            "catatan": "Korelasi positif lemah; jarak bukan satu-satunya faktor penentu estimasi tiba",
        },
        {
            "kode_q": "Q3_CUACA_TERTILE",
            "metrik": "Selisih tingkat telat Tertile 3 vs Tertile 1 curah hujan transit (persentase poin)",
            "n_sampel": int(n_w),
            "nilai_estimasi": round(diff_t3_t1, 4),
            "ci_95_bawah": round(diff_t3_t1_lo, 4),
            "ci_95_atas": round(diff_t3_t1_hi, 4),
            "uji_statistik": "Chi-square independensi (3 tertile x is_late)",
            "statistik_uji": round(float(chi2_q3), 4),
            "p_value_raw": float(p_q3_chi2),
            "p_value_holm": float(holm_pvals[2]),
            "effect_size": round(cramers_v_q3, 4),
            "catatan": f"Cramer's V={cramers_v_q3:.4f} (efek sangat lemah/kecil); T1={t1_late.mean():.2f}% vs T3={t3_late.mean():.2f}% (mengecualikan V2)",
        },
        {
            "kode_q": "Q3_KONTROL_STATE_SP",
            "metrik": "Kontrol state SP: Chi-square tertile curah hujan vs is_late",
            "n_sampel": int(len(df_w_sp)),
            "nilai_estimasi": round(float(df_w_sp.loc[df_w_sp["tertile_num"] == 3, "is_late"].mean() * 100 - df_w_sp.loc[df_w_sp["tertile_num"] == 1, "is_late"].mean() * 100), 4),
            "ci_95_bawah": None,
            "ci_95_atas": None,
            "uji_statistik": "Chi-square dalam stratum state=SP",
            "statistik_uji": round(float(chi2_sp), 4),
            "p_value_raw": float(p_q3_sp),
            "p_value_holm": float(holm_pvals[3]),
            "effect_size": round(v_sp, 4),
            "catatan": f"Kontrol negara bagian SP (n={len(df_w_sp)}); Cramer's V={v_sp:.4f}",
        },
        {
            "kode_q": "Q4_SKOR_ULASAN",
            "metrik": "Selisih rata-rata skor ulasan (Terlambat - Tepat Waktu)",
            "n_sampel": int(len(df_rev)),
            "nilai_estimasi": round(score_diff, 4),
            "ci_95_bawah": round(score_diff_lo, 4),
            "ci_95_atas": round(score_diff_hi, 4),
            "uji_statistik": "Mann-Whitney U (two-sided)",
            "statistik_uji": round(float(u_stat), 1),
            "p_value_raw": float(p_q4),
            "p_value_holm": float(holm_pvals[4]),
            "effect_size": round(rank_biserial, 4),
            "catatan": f"Mean tepat waktu={ontime_scores.mean():.3f} (n={n2}) vs terlambat={late_scores.mean():.3f} (n={n1}); rank-biserial r={rank_biserial:.4f}",
        },
        {
            "kode_q": "Q5_KELUHAN_OVERALL",
            "metrik": "Proporsi ulasan terdeteksi keluhan pengiriman dari komentar terklasifikasi (%)",
            "n_sampel": int(len(df_kel_valid)),
            "nilai_estimasi": round(overall_kel, 4),
            "ci_95_bawah": round(kel_lo, 4),
            "ci_95_atas": round(kel_hi, 4),
            "uji_statistik": "Bootstrap proporsi (rule-based kata kunci Fase 5)",
            "statistik_uji": None,
            "p_value_raw": None,
            "p_value_holm": None,
            "effect_size": None,
            "catatan": (
                f"{int(df_kel_valid['ada_keluhan_pengiriman'].sum())}/{len(df_kel_valid)} komentar terklasifikasi; "
                f"state tertinggi (>=100 komentar): {top_kel_state['state_pelanggan']} ({top_kel_state['pct_keluhan']:.2f}%); "
                "catatan Fase 5: recall 26.32%, precision 100%"
            ),
        },
    ])

    for idx, sr in enumerate(strata_results):
        summary_rows.append({
            "kode_q": f"Q3_KONTROL_JARAK_{idx+1}",
            "metrik": f"Kontrol jarak {sr['stratum']}: selisih T3-T1 curah hujan (pp)",
            "n_sampel": sr["n"],
            "nilai_estimasi": sr["diff_t3_t1_pp"],
            "ci_95_bawah": None,
            "ci_95_atas": None,
            "uji_statistik": f"Chi-square stratum jarak {sr['stratum']}",
            "statistik_uji": sr["chi2"],
            "p_value_raw": sr["p_value"],
            "p_value_holm": float(holm_pvals[5 + idx]),
            "effect_size": sr["cramers_v"],
            "catatan": f"T1={sr['late_t1_pct']}% vs T3={sr['late_t3_pct']}%; Cramer's V={sr['cramers_v']}",
        })

    out_df = pd.DataFrame(summary_rows)
    out_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

    detail.update({
        "q1": {
            "overall_late_pct": round(overall_late, 4),
            "overall_ci_95": [round(ci_lo, 4), round(ci_hi, 4)],
            "peak_month": {"periode": str(peak_m["periode_ym"]), "late_pct": round(float(peak_m["late_pct"]), 2), "n": int(peak_m["total_orders"])},
            "low_month": {"periode": str(low_m["periode_ym"]), "late_pct": round(float(low_m["late_pct"]), 2), "n": int(low_m["total_orders"])},
            "top_state_100": {"state": str(top_state["state_pelanggan"]), "late_pct": round(float(top_state["late_pct"]), 2), "n": int(top_state["total_orders"]), "ci_95": [round(ts_lo, 2), round(ts_hi, 2)]},
        },
        "q2": {
            "n": int(len(df_dist)),
            "spearman_delay_days": round(float(rho_delay), 4),
            "spearman_delay_days_ci_95": [round(rho_delay_lo, 4), round(rho_delay_hi, 4)],
            "spearman_delay_days_p_holm": float(holm_pvals[0]),
            "spearman_is_late": round(float(rho_late), 4),
            "spearman_is_late_ci_95": [round(rho_late_lo, 4), round(rho_late_hi, 4)],
            "spearman_is_late_p_holm": float(holm_pvals[1]),
        },
        "q3": {
            "n_valid_transit": int(n_w),
            "t1_late_pct": round(float(t1_late.mean()), 2),
            "t2_late_pct": round(float(df_w.loc[df_w["tertile_num"] == 2, "is_late"].mean() * 100.0), 2),
            "t3_late_pct": round(float(t3_late.mean()), 2),
            "diff_t3_t1_pp": round(diff_t3_t1, 2),
            "diff_t3_t1_ci_95": [round(diff_t3_t1_lo, 2), round(diff_t3_t1_hi, 2)],
            "chi2": round(float(chi2_q3), 4),
            "cramers_v": round(cramers_v_q3, 4),
            "p_holm": float(holm_pvals[2]),
            "control_sp": {"n": int(len(df_w_sp)), "chi2": round(float(chi2_sp), 4), "cramers_v": round(v_sp, 4), "p_holm": float(holm_pvals[3])},
            "control_distance_strata": strata_results,
        },
        "q4": {
            "n_reviews": int(len(df_rev)),
            "n_late": int(n1),
            "n_ontime": int(n2),
            "mean_late": round(float(late_scores.mean()), 3),
            "mean_ontime": round(float(ontime_scores.mean()), 3),
            "median_late": float(np.median(late_scores)),
            "median_ontime": float(np.median(ontime_scores)),
            "diff_mean": round(score_diff, 3),
            "diff_ci_95": [round(score_diff_lo, 3), round(score_diff_hi, 3)],
            "mann_whitney_u": float(u_stat),
            "p_holm": float(holm_pvals[4]),
            "rank_biserial_r": round(rank_biserial, 4),
        },
        "q5": {
            "n_classified": int(len(df_kel_valid)),
            "n_keluhan_true": int(df_kel_valid["ada_keluhan_pengiriman"].sum()),
            "pct_keluhan_classified": round(overall_kel, 2),
            "ci_95": [round(kel_lo, 2), round(kel_hi, 2)],
            "top_state_100": {"state": str(top_kel_state["state_pelanggan"]), "pct": round(float(top_kel_state["pct_keluhan"]), 2), "n": int(top_kel_state["total_classified"])},
        },
    })
    OUTPUT_DETAIL_JSON.write_text(json.dumps(detail, indent=2, ensure_ascii=False), encoding="utf-8")

    logging.info("Analisis selesai. Disimpan ke %s dan %s", OUTPUT_CSV, OUTPUT_DETAIL_JSON)
    print(out_df[["kode_q", "n_sampel", "nilai_estimasi", "ci_95_bawah", "ci_95_atas", "p_value_holm", "effect_size"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
