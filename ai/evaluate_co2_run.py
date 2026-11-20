"""
Đánh giá lần chạy thử có cảm biến CO2 thật (20/11/2026 16:01 → 21/11/2026 01:17).

Tính lại toàn bộ số liệu và vẽ 2 hình dùng trong báo cáo (mục 4.3.8) và ai/MODEL_CARD.md (mục 9):
  - độ đầy đủ của dữ liệu, thống kê từng cột, tỉ lệ CO2 nằm trong miền của tập huấn luyện;
  - sai số các lượt dự báo LSTM so với PM2.5 trung bình giờ đo được, so với baseline persistence.

Chạy ở thư mục gốc pbl4:
  py -3.12 ai\\evaluate_co2_run.py
Dữ liệu vào (xuất bằng lệnh ở docs/LENH_CHAY.md mục 13):
  ai/data/node-01_co2real.csv   số đo của node (fetch_data.py)
  ai/data/forecasts_co2real.csv các lượt dự báo (xuất từ PostgreSQL bảng forecast_runs + forecast_points)
Kết quả ghi vào ai/results/co2_run_2026-11-20/.
"""
import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

AI_DIR = os.path.dirname(os.path.abspath(__file__))
TZ = "Asia/Ho_Chi_Minh"
CO2_TRAIN_MIN, CO2_TRAIN_MAX = 441, 609   # miền CO2 của ai/data/mock_readings.csv (MODEL_CARD mục 8)
WARMUP = pd.Timedelta("5min")              # bỏ 5 phút đầu khi cảm biến CO2 còn làm nóng
SEND_S = 30                                # chu kỳ gửi của node (giây)


def load_readings(path):
    d = pd.read_csv(path)
    d["t"] = pd.to_datetime(d["timestamp"], utc=True)
    return d.sort_values("t").reset_index(drop=True)


def load_forecasts(path):
    f = pd.read_csv(path, encoding="utf-8-sig")
    # PostgreSQL lưu giờ UTC không kèm múi giờ
    f["g"] = pd.to_datetime(f["generated_at"]).dt.tz_localize("UTC")
    f["T"] = pd.to_datetime(f["timestamp"]).dt.tz_localize("UTC")
    f["h"] = ((f["T"] - f["g"].dt.floor("h")) / pd.Timedelta("1h")).astype(int)
    return f


def summary(d):
    t0, t1 = d["t"].min(), d["t"].max()
    gaps = d["t"].diff().dt.total_seconds()
    expected = int(round((t1 - t0).total_seconds() / SEND_S)) + 1
    rows = [
        ("Bắt đầu", t0.tz_convert(TZ).strftime("%d/%m/%Y %H:%M:%S")),
        ("Kết thúc", t1.tz_convert(TZ).strftime("%d/%m/%Y %H:%M:%S")),
        ("Số bản ghi / lý thuyết", f"{len(d)} / {expected}"),
        ("Khoảng cách lớn nhất (s)", f"{gaps.max():.0f}"),
        ("Khoảng mất dữ liệu > 2 phút", int((gaps > 120).sum())),
        ("Bản ghi trùng thời điểm", int(d["t"].duplicated().sum())),
        ("Bản ghi PM10 < PM2.5", int((d["pm10"] < d["pm25"]).sum())),
        ("Bản ghi thiếu CO2", int(d["co2"].isna().sum())),
    ]
    return pd.DataFrame(rows, columns=["chi_tieu", "ket_qua"])


def column_stats(d):
    cols = ["pm25", "pm10", "co2", "temperature", "humidity"]
    s = d[cols].agg(["mean", "min", "median", "max", "std"]).T.round(1)
    s["missing"] = d[cols].isna().sum()
    return s


def co2_domain(d):
    x = d[d["t"] >= d["t"].min() + WARMUP]["co2"].dropna()
    inside = ((x >= CO2_TRAIN_MIN) & (x <= CO2_TRAIN_MAX)).mean()
    below, above = (x < CO2_TRAIN_MIN).mean(), (x > CO2_TRAIN_MAX).mean()
    hourly = d.set_index("t")["co2"].resample("1h").mean()
    norm = (hourly - CO2_TRAIN_MIN) / (CO2_TRAIN_MAX - CO2_TRAIN_MIN)
    return pd.DataFrame([
        ("Trong miền 441–609 ppm (%)", round(inside * 100, 1)),
        ("Thấp hơn 441 ppm (%)", round(below * 100, 1)),
        ("Cao hơn 609 ppm (%)", round(above * 100, 1)),
        ("CO2 TB giờ nhỏ nhất / lớn nhất (ppm)", f"{hourly.min():.0f} / {hourly.max():.0f}"),
        ("Sau chuẩn hóa nhỏ nhất / lớn nhất", f"{norm.min():.2f} / {norm.max():.2f}"),
    ], columns=["chi_tieu", "ket_qua"])


def forecast_errors(d, f):
    hourly = d.set_index("t")["pm25"].resample("1h").mean()
    last_full = d["t"].max().floor("h")              # giờ cuối chưa đủ 60 phút -> bỏ
    hourly = hourly[hourly.index < last_full]
    f = f[f["T"].isin(hourly.index)].copy()
    f["actual"] = f["T"].map(hourly)
    s = d.set_index("t")["pm25"]
    # baseline persistence: PM2.5 trung bình 60 phút trước lúc chạy dự báo, giữ nguyên cho mọi giờ tới
    pers = {g: s.loc[g - pd.Timedelta("60min"):g].mean() for g in f["g"].unique()}
    f["persistence"] = f["g"].map(pers)
    f["err_lstm"] = f["pm25"] - f["actual"]
    f["err_pers"] = f["persistence"] - f["actual"]

    def metr(e, a):
        return [round(e.abs().mean(), 2), round(float(np.sqrt((e ** 2).mean())), 2), round(e.mean(), 2),
                round((e.abs() / a).mean() * 100, 1)]

    tab = pd.DataFrame([["Baseline persistence"] + metr(f["err_pers"], f["actual"]),
                        ["LSTM 5 đặc trưng"] + metr(f["err_lstm"], f["actual"])],
                       columns=["mo_hinh", "MAE", "RMSE", "sai_lech_TB", "MAPE_%"])
    by_h = f.groupby("h").agg(so_cap=("err_lstm", "size"),
                              mae_lstm=("err_lstm", lambda e: e.abs().mean()),
                              mae_persistence=("err_pers", lambda e: e.abs().mean())).round(2)
    return f, hourly, tab, by_h


def _style(ax):
    ax.set_facecolor("#fcfcfb")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#cccccc")
    ax.grid(True, color="#e6e6e6")
    ax.tick_params(colors="#555555")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))


def plot_readings(d, path):
    t = d["t"].dt.tz_convert(TZ).dt.tz_localize(None)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, facecolor="#fcfcfb")
    a1.plot(t, d["pm10"], color="#f07030", lw=1.2, label="PM10")
    a1.plot(t, d["pm25"], color="#2a7ad6", lw=1.2, label="PM2.5")
    a1.set_ylabel("µg/m³"); a1.set_ylim(0, 75); a1.legend(frameon=False, loc="upper right"); _style(a1)
    a1.set_title(f"Dữ liệu thật node-01 có cảm biến CO2: {t.min():%d/%m %H:%M} → {t.max():%d/%m %H:%M}, "
                 "30 giây/bản ghi", loc="left", fontsize=11.5)
    a2.plot(t, d["co2"], color="#2e9e5b", lw=1.2, label="CO2 (cảm biến NDIR)")
    a2.axhspan(CO2_TRAIN_MIN, CO2_TRAIN_MAX, color="#f5c542", alpha=.18, lw=0,
               label=f"Miền CO2 của tập huấn luyện ({CO2_TRAIN_MIN}–{CO2_TRAIN_MAX} ppm)")
    a2.set_ylabel("ppm"); a2.set_ylim(350, max(2000, d["co2"].max() + 50)); a2.legend(frameon=False, loc="upper left")
    _style(a2)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def plot_forecast(f, hourly, path):
    one = f[f["h"] == 1].groupby("T")["pm25"].mean()
    x = (hourly.index + pd.Timedelta("30min")).tz_convert(TZ).tz_localize(None)
    xf = (one.index + pd.Timedelta("30min")).tz_convert(TZ).tz_localize(None)
    fig, ax = plt.subplots(figsize=(10, 4), facecolor="#fcfcfb")
    ax.plot(x, hourly.values, "-o", color="#2a7ad6", lw=1.8, label="PM2.5 thực tế (trung bình giờ)")
    ax.plot(xf, one.values, "--s", color="#d08a10", lw=1.8, label="LSTM dự báo trước 1 giờ (trung bình các lượt)")
    ax.set_ylabel("µg/m³"); ax.set_ylim(0, 55); ax.legend(frameon=False, loc="lower left"); _style(ax)
    ax.set_title("Dự báo giờ kế tiếp so với thực tế", loc="left", fontsize=11.5)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(AI_DIR, "data", "node-01_co2real.csv"))
    ap.add_argument("--forecasts", default=os.path.join(AI_DIR, "data", "forecasts_co2real.csv"))
    ap.add_argument("--out_dir", default=os.path.join(AI_DIR, "results", "co2_run_2026-11-20"))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    d = load_readings(a.data)
    f = load_forecasts(a.forecasts)
    pd.set_option("display.width", 120)

    print("=== 1. Độ đầy đủ ===");          s1 = summary(d); print(s1.to_string(index=False))
    print("\n=== 2. Thống kê từng cột ===");  s2 = column_stats(d); print(s2.to_string())
    print("\n=== 3. CO2 so với miền huấn luyện ==="); s3 = co2_domain(d); print(s3.to_string(index=False))
    fe, hourly, s4, by_h = forecast_errors(d, f)
    print(f"\n=== 4. Sai số dự báo ({fe['g'].nunique()} lượt, {len(fe)} cặp giờ dự báo / giờ thực tế) ===")
    print(s4.to_string(index=False)); print("\nMAE theo số giờ dự báo trước:"); print(by_h.to_string())

    s1.to_csv(os.path.join(a.out_dir, "tom_tat.csv"), index=False, encoding="utf-8-sig")
    s2.to_csv(os.path.join(a.out_dir, "thong_ke_cot.csv"), encoding="utf-8-sig")
    s3.to_csv(os.path.join(a.out_dir, "co2_mien_huan_luyen.csv"), index=False, encoding="utf-8-sig")
    s4.to_csv(os.path.join(a.out_dir, "sai_so_du_bao.csv"), index=False, encoding="utf-8-sig")
    by_h.to_csv(os.path.join(a.out_dir, "mae_theo_gio_du_bao.csv"), encoding="utf-8-sig")
    plot_readings(d, os.path.join(a.out_dir, "hinh_pm_co2.png"))
    plot_forecast(fe, hourly, os.path.join(a.out_dir, "hinh_du_bao_vs_thuc_te.png"))
    print(f"\nĐã ghi kết quả vào {a.out_dir}")


if __name__ == "__main__":
    main()
