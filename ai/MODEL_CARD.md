# Model Card — Mô hình dự báo chất lượng không khí

> Người phụ trách: Ngô Trí Lợi. Cập nhật ngày 21/11/2026 cho mô hình đang chạy (`model/lstm_model.keras` + `model/scaler.pkl`):
> thêm kết quả chạy với cảm biến CO2 thật (mục 9).

## 1. Bài toán
- Đầu vào: chuỗi lịch sử **24 giờ** gần nhất (trung bình theo giờ) của 5 đặc trưng:
  `pm25`, `pm10`, `co2`, `temperature`, `humidity` (đúng thứ tự `FEATURE_COLUMNS` trong `ai/preprocess.py`).
- Đầu ra: dự báo **PM2.5 cho 24 giờ tiếp theo** (24 giá trị, ra thẳng một lần, không dự báo cuốn chiếu).
  AQI của từng giờ được tính từ PM2.5 dự báo theo bảng US EPA (mục 5).
- Loại bài toán: hồi quy chuỗi thời gian đa biến, đa bước (multivariate multi-step regression).

## 2. Dữ liệu

### 2.1. Dữ liệu huấn luyện: mô phỏng
- File: `ai/data/mock_readings.csv`, sinh bằng `ai/generate_mock_data.py`.
- Khoảng thời gian (mô phỏng): 24/08/2026 → 22/09/2026, **720 bản ghi** (1 bản ghi/giờ, 30 ngày).
- Lý do dùng mô phỏng: tới lúc huấn luyện, node thật chưa chạy liên tục đủ lâu
  (cần ≥ 48 giờ liên tục chỉ để có 1 cửa sổ 24 giờ vào + 24 giờ ra).
- Thống kê đã làm ở Task C4.2 (xem mục 8): thiếu `pm25` ~1.67%, `co2` ~0.97%, đã nội suy trước khi train.

### 2.2. Dữ liệu thật từ node (đánh giá chất lượng, Task C4.1–C4.2)
- File: `ai/data/node-01_real.csv`, xuất bằng `fetch_data.py` rồi lọc từ **31/10/2026 13:57**
  (cách làm: `docs/LENH_CHAY.md` mục 13). File gốc `node-01.csv` còn chứa dữ liệu mô phỏng cũ, **không dùng** làm dữ liệu thật.
- Khoảng thời gian: **31/10/2026 13:57:50 → 01/11/2026 02:38:16** (12,7 giờ), **1.519 bản ghi**, chu kỳ 30 giây.

| Tiêu chí | Kết quả |
|---|---|
| Khoảng cách giữa 2 bản ghi | trung vị 30 s, 95% ≤ 30 s, lớn nhất 86 s (1 lần duy nhất > 60 s) |
| Khoảng mất dữ liệu > 2 phút | **0** |
| Bản ghi trùng thời gian | 0 |
| Thiếu giá trị | `pm25`, `pm10`, `aqi`: 1 bản ghi (0,07%, một lần PMS5003 không trả frame); các cột khác 0% |
| Ngoài ngưỡng vật lý (PM < 0 hoặc > 1000, nhiệt độ ngoài −10…60 °C, độ ẩm ngoài 0…100%) | 0 |
| PM10 < PM2.5 (vô lý vì PM10 bao gồm PM2.5) | 0 |

| Cột | Nguồn | Min | Trung bình | Max |
|---|---|---|---|---|
| PM2.5 (µg/m³) | **đo thật** (PMS5003) | 19 | 36,1 | 54 |
| PM10 (µg/m³) | **đo thật** (PMS5003) | 21 | 42,3 | 68 |
| Nhiệt độ (°C) | **đo thật** (DHT11) | 28,0 | 30,3 | 35,2 |
| Độ ẩm (%) | **đo thật** (DHT11) | 64 | 75,5 | 80 |
| CO2 (ppm) | **mô phỏng trong firmware** (lần chạy này chưa gắn cảm biến CO2) | 380 | 649 | 1.046 |

Nhận xét:
- Diễn biến hợp lý với thực tế: bụi thấp buổi chiều (TB giờ PM2.5 ≈ 24 lúc 15h), tăng mạnh 17h–19h
  (cao nhất TB giờ ≈ 45 lúc 19h, giờ tan tầm/nấu ăn), giảm dần về khuya; nhiệt độ giảm và độ ẩm tăng về đêm.
- Các điểm bất thường đều giải thích được:
  - 14:06: PM2.5 tăng vọt 13 µg/m³ trong 30 s. Đây là lúc nhóm **đốt thử để test cảnh báo**.
  - 17:46–17:47: nhiệt độ nhảy 3,4 °C, độ ẩm 9% rồi trở lại bình thường. Nhiều khả năng node bị cầm lên, di chuyển
    hoặc ở gần nguồn nhiệt trong chốc lát (chưa xác nhận với Đạt), không phải lỗi cảm biến.
- **Độ ẩm bị kẹt ở 80%** từ khoảng 00:00 trở đi (đúng 80,0 suốt hơn 2 giờ). Nhiều khả năng DHT11 đã bão hoà
  ở độ ẩm cao (cảm biến rẻ, sai số ±5%), không phải độ ẩm thật dừng ở 80%. Cần ghi vào phần hạn chế.
- PM2.5 là số nguyên (PMS5003 trả số nguyên); độ ẩm DHT11 có bước 1%.

## 3. Kiến trúc mô hình và cách huấn luyện
- Loại mô hình: **LSTM** (`build_lstm_model` trong `ai/train_model.py`, chạy với `--model_type lstm`).
  Code CNN-LSTM (`--model_type cnn_lstm`) đã có nhưng **chưa huấn luyện/đánh giá** (Task C7.1).
- Kiến trúc (đọc lại từ file `model/lstm_model.keras`):

| Lớp | Đầu ra | Số tham số |
|---|---|---|
| Input | (24, 5) | – |
| LSTM(64, return_sequences=True) | (24, 64) | 17.920 |
| LSTM(32) | (32) | 12.416 |
| Dense(32, ReLU) | (32) | 1.056 |
| Dense(24) | (24) | 792 |
| **Tổng** | | **32.184** |

- Tiền xử lý (`prepare_dataset` trong `ai/preprocess.py`): làm sạch, nội suy giá trị thiếu, trung bình theo giờ;
  chia theo thời gian **70% train / 15% validation / 15% test** (không xáo trộn); `MinMaxScaler` 0–1
  **chỉ fit trên phần train**, rồi lưu thành `model/scaler.pkl` (+ bản sao `ai/model/scaler.pkl`).
- Số cửa sổ: train 456, validation 62, **test 61**.
- Optimizer / Loss: Adam / MSE; `batch_size=32`; tối đa 50 epoch, **EarlyStopping (patience = 5)**,
  giữ trọng số tốt nhất trên validation.
- `predict.py` nạp **đúng** `scaler.pkl` này (không fit lại), lấy 24 giờ gần nhất từ Backend, dự báo 24 giờ và
  gửi về `POST /api/forecasts`; chạy tự động bằng Windows Scheduled Task `PBL4-AirQuality-Predict`
  (`scripts/install_predict_task.ps1`, mặc định 15 phút/lần).

## 4. Kết quả đánh giá (tập Test mô phỏng, 61 cửa sổ × 24 giờ)

| Mô hình | MAE (µg/m³) | RMSE (µg/m³) | MAPE (%) |
|---|---|---|---|
| Baseline Persistence (lấy giá trị giờ cuối, lặp cho 24 giờ) | 8,66 | 10,77 | 26,96% |
| LSTM v1 cũ (bản trước PR #23, chỉ ghi lại để so sánh) | 8,34 | 9,73 | 29,10% |
| **LSTM 5 đặc trưng (đang dùng)** | **5,67** | **6,58** | **18,99%** |

- So với baseline, mô hình đang dùng giảm MAE **~35%** (8,66 → 5,67), RMSE **~39%** (10,77 → 6,58),
  MAPE **~8 điểm %** (26,96% → 18,99%). Bản v1 cũ chỉ hơn baseline một chút và còn kém hơn về MAPE.
- MAE theo bước dự báo: giờ thứ 1 ≈ **4,83**, giờ 6 ≈ 5,05, giờ 12 ≈ 5,90, giờ 24 ≈ 5,87 µg/m³.
  Dự báo càng xa thì sai số càng tăng, nhưng tăng chậm.
- **Trên dữ liệu thật** chưa có đủ 48 giờ liên tục để đánh giá theo cửa sổ (24 giờ vào + 24 giờ ra) bằng `ai/evaluate_real.py`.
  Đã so trực tiếp các lượt dự báo với số đo thật trong lần chạy có CO2 ngày 20–21/11: **LSTM kém hơn baseline** (mục 9).
- Cách tái lập số trên: nạp `model/lstm_model.keras`, gọi `prepare_dataset(mock_readings.csv, 24, 24)`,
  dự báo `X_test`, dùng `evaluate()` và `persistence_baseline()` trong `train_model.py`.

## 5. Công thức tính AQI từ PM2.5
- Theo bảng breakpoint PM2.5 của **US EPA (cập nhật 2024)**, cài đặt ở `backend/app/aqi.py`
  (bản sao `ai/aqi.py` dùng cho điểm dự báo), nên Backend, AI và Dashboard hiển thị cùng một số.
- Công thức nội suy tuyến tính: AQI = (I_hi − I_lo) / (C_hi − C_lo) × (C − C_lo) + I_lo

| PM2.5 (µg/m³) | AQI | Mức |
|---|---|---|
| 0.0 – 9.0 | 0 – 50 | Tốt |
| 9.1 – 35.4 | 51 – 100 | Trung bình |
| 35.5 – 55.4 | 101 – 150 | Kém (nhóm nhạy cảm) |
| 55.5 – 125.4 | 151 – 200 | Xấu |
| 125.5 – 225.4 | 201 – 300 | Rất xấu |
| 225.5 – 325.4 | 301 – 500 | Nguy hại |

## 6. Giới hạn của mô hình
- **Huấn luyện và đánh giá hoàn toàn trên dữ liệu mô phỏng.** Kết quả mục 4 cho biết mô hình học được quy luật
  của dữ liệu mô phỏng. Trên dữ liệu thật 20–21/11, MAE 21,0 µg/m³, kém baseline persistence (11,8 µg/m³) — mục 9.
- **CO2 lệch miền giữa lúc train và lúc chạy thật.** CO2 trong dữ liệu train nằm trong 441–609 ppm. Lần chạy 31/10 (CO2 còn mô phỏng
  trong firmware) dao động 380–1.046 ppm (600 ± 400 theo chu kỳ 60 phút, cộng nhiễu, chặn dưới ở 380). Trung bình theo giờ
  của dữ liệu thật là **635–737 ppm**, cao hơn mức lớn nhất mô hình từng thấy, nên sau chuẩn hoá ra **1,24–1,78**
  (ngoài khoảng 0–1). Thử trên tập test, chỉ thay CO2 thành 650 ppm: dự báo PM2.5 **cao lên trung bình ~4,3 µg/m³**
  (MAE 5,67 → 9,82); thay thành 740 ppm thì cao lên ~6 µg/m³ (MAE 12,0).
  Đây là một nguyên nhân khiến dự báo trên Dashboard thường **cao hơn số đo thực tế**.
  Từ 20/11 node dùng cảm biến CO2 thật, nhưng CO2 thật vẫn chỉ có 53% bản ghi nằm trong 441–609 ppm (mục 9).
- Cần dữ liệu lịch sử 24 giờ gần nhất. Khi node mới chạy lại, `predict.py` phải dùng cả dữ liệu cũ hoặc có
  khoảng trống, nên dự báo các giờ đầu kém tin cậy.
- PMS5003 đo cao hơn thực tế khi độ ẩm cao (> ~75%) do hạt bụi hút ẩm; DHT11 đứng ở 80% độ ẩm về đêm (mục 2.2).
- Không ngoại suy tốt cho tình huống bất thường (cháy, pháo hoa, đốt rác sát cảm biến…).

## 7. Kế hoạch cải thiện
- **Ưu tiên:** thu thập dữ liệu thật (đã có CO2 thật) ≥ 3–7 ngày liên tục, chạy `evaluate_real.py`,
  rồi huấn luyện lại trên dữ liệu thật. Đây là cách sửa cả lệch CO2 lẫn lệch PM2.5 ở mục 9.
- Trong lúc chưa đủ dữ liệu: chỉ dự báo khi 24 giờ gần nhất có ≥ 18 giờ dữ liệu thật, và giới hạn nội suy tối đa 2 giờ,
  để mô hình không nhận chuỗi nội suy dài qua lúc máy chủ tắt.
- Huấn luyện CNN-LSTM (Task C7.1) và so sánh với LSTM + baseline trong cùng một bảng.
- Bổ sung dữ liệu khí tượng từ nguồn mở; thử Transformer/Attention nếu có thời gian.

## 8. Thống kê và đánh giá chất lượng dữ liệu mô phỏng (Task C4.2)
- **Tổng số mẫu (Records):** 720 dòng dữ liệu liên tục (`RangeIndex: 720 entries`).
- **Các đặc trưng (Features):** `device_id`, `timestamp`, `temperature`, `humidity`, `pm25`, `pm10`, `co2`.
- **Tỷ lệ thiếu dữ liệu (Missing Values):**
  - `device_id`, `pm10`, `temperature`, `humidity`, `timestamp`: 0% (Hoàn chỉnh).
  - `pm25`: Thiếu ~1.67% (12 mẫu).
  - `co2`: Thiếu ~0.97% (7 mẫu).
  - *Đánh giá:* Tỷ lệ thiếu rất thấp, đã được xử lý làm sạch trước khi đưa vào mô hình.
- **Biên độ giá trị thực tế & mô phỏng (Min/Max/Mean):**
  - **Temperature:** Min = 21.60°C, Max = 36.40°C, Mean = 28.49°C
  - **Humidity:** Min = 55.90%, Max = 88.80%, Mean = 71.95%
  - **PM2.5:** Min = 16.80 µg/m³, Max = 64.20 µg/m³, Mean = 38.04 µg/m³
  - **PM10:** Min = 24.10 µg/m³, Max = 102.10 µg/m³, Mean = 59.03 µg/m³
  - **CO2:** Min = 441.00 ppm, Max = 609.00 ppm, Mean = 500.39 ppm

## 9. Chạy thử với cảm biến CO2 thật (20/11/2026 16:01 → 21/11/2026 01:17)

Tính lại bằng `py -3.12 ai\evaluate_co2_run.py` (thư mục gốc `pbl4`). Dữ liệu vào: `ai/data/node-01_co2real.csv`,
`ai/data/forecasts_co2real.csv` (cách xuất: `docs/LENH_CHAY.md` mục 13). Bảng và hình: `ai/results/co2_run_2026-11-20/`.

| Tiêu chí | Kết quả |
|---|---|
| Thời gian | 9 giờ 15 phút, chu kỳ 30 giây |
| Số bản ghi / lý thuyết | **1.112 / 1.112** (100%), khoảng cách lớn nhất 30 s |
| Bản ghi trùng / PM10 < PM2.5 / thiếu CO2 | 0 / 0 / 0 |

| Cột | Min | Trung bình | Trung vị | Max |
|---|---|---|---|---|
| PM2.5 (µg/m³) | 1 | 26,8 | 29 | 57 |
| PM10 (µg/m³) | 1 | 30,1 | 31,5 | 69 |
| CO2 (ppm, **đo thật**, NDIR) | 413 | 485 | 450 | 1.912 |
| Nhiệt độ (°C) | 27,6 | 28,3 | 28,5 | 28,9 |
| Độ ẩm (%) | 80 | 82,5 | 83 | 87 |

Nhận xét về dữ liệu:
- CO2 phần lớn thời gian 420–500 ppm (gần mức nền ngoài trời, phòng thoáng). Hai đỉnh ngắn 22:49 (1.331 ppm) và
  00:20 (1.912 ppm) là lúc nhóm **thở vào cảm biến 1–2 phút để thử**; CO2 trở lại mức cũ sau vài phút.
- Đỉnh bụi 17:30 (PM2.5 57, AQI 152) là lúc **có khói gần node**; Dashboard ghi cảnh báo "AQI 152 vượt ngưỡng 150".
- Từ khoảng 0 giờ 25: CO2 lên 590–780 ppm (TB 698) trong khi PM2.5 xuống ~7 µg/m³, nhiều khả năng do phòng đóng kín về đêm.
- So với miền CO2 của tập huấn luyện (441–609 ppm): **53,3%** bản ghi nằm trong miền, 35,8% thấp hơn, 10,9% cao hơn;
  CO2 trung bình giờ 430–730 ppm, sau chuẩn hoá −0,07 → 1,72.

Đánh giá dự báo: 26 lượt dự báo chạy tự động trong thời gian này; 21 lượt có giờ dự báo đã có đủ số đo,
tổng **74 cặp** (dự báo trước 1–8 giờ) so với PM2.5 trung bình giờ đo được. Baseline persistence = PM2.5 trung bình
60 phút trước lúc chạy dự báo.

| Mô hình | MAE (µg/m³) | RMSE (µg/m³) | Sai lệch TB (µg/m³) |
|---|---|---|---|
| Baseline persistence | 11,77 | 14,11 | +7,01 |
| **LSTM 5 đặc trưng** | **21,04** | **24,08** | **+21,04** |

- LSTM dự báo gần như nằm ngang 41–44 µg/m³ (gần trung bình tập mô phỏng 38) và **luôn cao hơn thực tế**,
  không theo được lúc bụi giảm về đêm. MAE dự báo trước 1 giờ: LSTM 19,72, baseline 12,28.
- Nguyên nhân: (1) cửa sổ 24 giờ đầu vào chỉ có 1–9 giờ dữ liệu mới, phần còn lại là nội suy tuyến tính qua khoảng
  trống từ 15/11 (máy chủ tắt); (2) PM2.5 thật về đêm < 10 µg/m³, dưới mức thấp nhất của tập huấn luyện (16,8);
  (3) CO2 thật có ~47% bản ghi ngoài miền huấn luyện.
- **Kết luận:** mô hình hiện tại chưa dùng được để dự báo trên dữ liệu thật; cần huấn luyện lại trên dữ liệu thật (mục 7).
