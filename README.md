# PBL4 — Giám sát và Dự báo Chất lượng Không khí Thông minh

# Trạng thái cuối kỳ (21/11/2026)

> Tóm tắt nhanh cho người đọc lần đầu. Kế hoạch chi tiết theo tuần ở mục 4–13 bên dưới;
> cách chạy hệ thống ở [`docs/LENH_CHAY.md`](docs/LENH_CHAY.md).

**Hệ thống chạy được đầy đủ từ đầu đến cuối:** node ESP32 → MQTT (Mosquitto) → Backend FastAPI
(InfluxDB + PostgreSQL) → AI dự báo LSTM → Web Dashboard React, cảnh báo ở cả node lẫn Dashboard.

| Khối | Đã hoàn thành | Còn hạn chế |
|---|---|---|
| 📡 IoT (Đạt) | Node đo **PM2.5/PM10 (PMS5003), CO2 (cảm biến NDIR, từ 20/11), nhiệt độ/độ ẩm (DHT11)**; gửi 30 s/lần kèm giờ NTP `+07:00`; buffer 50 bản ghi gửi bù khi mất mạng; LCD 2 trang (AQI và CO2), 3 đèn, còi, nút tắt còi, cùng số AQI với Dashboard | DHT11 kém chính xác ở độ ẩm cao; chưa hiệu chuẩn với trạm chuẩn; còi chưa có giờ yên tĩnh ban đêm |
| 🖥️ Backend (Bình) | Nhận MQTT, kiểm tra theo `iot/mqtt_data_contract.md`, lưu InfluxDB; ngưỡng, cảnh báo, dự báo trong PostgreSQL; 8 API REST + WebSocket `/ws/live`; tính AQI US EPA 2024 | Chưa có đăng nhập, broker chưa bật xác thực |
| 🤖 AI (Lợi) | LSTM 5 đặc trưng dự báo PM2.5 24 giờ; tập test mô phỏng: MAE **5,67** (baseline 8,66); `predict.py` chạy tự động 15 phút/lần | Huấn luyện trên dữ liệu mô phỏng; trên dữ liệu thật 20–21/11 MAE **21,0**, kém baseline 11,8 (`ai/MODEL_CARD.md` mục 9) — cần thu dữ liệu thật nhiều ngày rồi huấn luyện lại |
| 🎨 Dashboard (Quyến) | Số đo thời gian thực, vòng AQI kèm lời khuyên, biểu đồ thực tế nối dự báo 24 giờ, cấu hình ngưỡng, danh sách cảnh báo, âm thanh cảnh báo lặp 15 s có nút tắt | Chưa kiểm tra kỹ trên màn hình điện thoại |

**Kết quả chạy thử với dữ liệu thật**

| Lần chạy | Kết quả |
|---|---|
| 31/10 13:57 → 01/11 01:57 (12 giờ, CO2 còn mô phỏng) | 1.438/1.440 bản ghi (99,86%), 0 lần mất dữ liệu > 2 phút, gửi bù đủ 14 bản ghi khi mất broker |
| 20/11 16:01 → 21/11 01:17 (9 giờ 15 phút, **CO2 thật**) | 1.112/1.112 bản ghi (100%), không bản ghi nào thiếu CO2; 26 lượt dự báo tự động |

**Chưa làm trong kế hoạch:** mô hình CNN-LSTM (Task C7.1), kiểm tra độ trôi cảm biến (A7.1), thử tải nhiều node (B8.2),
bug tracker riêng (D8.2), video demo.

Tài liệu chính: báo cáo cuối kỳ (Word/PDF, nộp kèm mã nguồn) · [`iot/README.md`](iot/README.md) ·
[`iot/mqtt_data_contract.md`](iot/mqtt_data_contract.md) · [`ai/MODEL_CARD.md`](ai/MODEL_CARD.md) ·
[`docs/LENH_CHAY.md`](docs/LENH_CHAY.md) · [`docs/PHAN_CONG_CONG_VIEC.md`](docs/PHAN_CONG_CONG_VIEC.md)

---

# 1. Giới thiệu dự án

Hệ thống IoT + AI khép kín: **Cảm biến → ESP32 → MQTT → Backend (InfluxDB/PostgreSQL) →
Mô hình AI dự báo → Web Dashboard**. GVHD: Huỳnh Hữu Hưng. Nhóm 4 người, mỗi người làm
chủ một khối kỹ thuật từ đầu đến cuối (code → test → tích hợp).

| Người | Khối phụ trách |
|---|---|
| 📡 **Đạt** | IoT / Cảm biến & Thu thập dữ liệu |
| 🖥️ **Bình** | Mạng máy tính / Backend & Database |
| 🤖 **Lợi** | AI / Dự báo chất lượng không khí |
| 🎨 **Quyến** | Web Dashboard / Tích hợp hệ thống & QA |

---

# 2. Cấu trúc thư mục dự án

```text
pbl4/
├── README.md                      # file này: trạng thái cuối kỳ + kế hoạch theo tuần
├── docker-compose.yml             # Mosquitto (MQTT) + InfluxDB + PostgreSQL
├── .env.example                   # mẫu biến môi trường, copy thành .env
├── mosquitto/config/mosquitto.conf
├── database/init_postgres.sql     # bảng devices, alert_configs, alert_events, forecast_runs, forecast_points
│
├── iot/                           # 📡 Đạt
│   ├── README.md                  # nối dây, nạp firmware, đọc LCD/đèn/còi, lỗi thường gặp
│   ├── mqtt_data_contract.md      # định dạng dữ liệu dùng chung giữa 4 khối
│   └── esp32_sensor_node/
│       ├── esp32_sensor_node.ino  # firmware ESP32 (PMS5003, CO2 NDIR, DHT11, LCD, đèn, còi)
│       ├── wiring_diagram.md      # bảng nối chân
│       ├── HUONG_DAN_CANH_BAO_VA_DONG_HOP.md
│       ├── bo_tri_hop_node.png    # bố trí linh kiện trong hộp
│       └── A3_TEST_LOG.md         # log kiểm thử Task A3.2
│
├── backend/                       # 🖥️ Bình
│   ├── requirements.txt
│   └── app/
│       ├── main.py                # FastAPI: REST API + WebSocket /ws/live
│       ├── mqtt_subscriber.py     # nhận MQTT, kiểm tra, ghi InfluxDB, phát hiện vượt ngưỡng
│       ├── postgres_db.py         # ngưỡng, cảnh báo, dự báo trong PostgreSQL
│       ├── aqi.py                 # tính AQI theo US EPA 2024
│       └── schemas.py             # Pydantic models
│
├── ai/                            # 🤖 Lợi
│   ├── MODEL_CARD.md              # mô tả, kết quả và giới hạn của mô hình
│   ├── requirements.txt
│   ├── generate_mock_data.py      # sinh dữ liệu mô phỏng 30 ngày để huấn luyện
│   ├── publish_mock_to_mqtt.py    # giả lập node gửi MQTT khi chưa có node thật
│   ├── fetch_data.py              # lấy dữ liệu từ GET /api/readings ra CSV
│   ├── preprocess.py              # làm sạch, gộp theo giờ, chuẩn hoá, cắt cửa sổ
│   ├── model.py, train_model.py   # dựng và huấn luyện LSTM / CNN-LSTM
│   ├── predict.py                 # dự báo 24 giờ tới, gửi POST /api/forecasts
│   ├── evaluate_real.py           # đánh giá trên dữ liệu thật theo cửa sổ 24+24 giờ
│   ├── evaluate_co2_run.py        # số liệu và hình của lần chạy có CO2 thật (20–21/11)
│   ├── check_quality.py, aqi.py
│   ├── model/scaler.pkl           # bản sao scaler (predict.py dùng)
│   ├── data/                      # mock_readings.csv, node-01_real.csv, node-01_co2real.csv, forecasts_co2real.csv
│   └── results/co2_run_2026-11-20/
│
├── model/                         # mô hình đang dùng: lstm_model.keras + scaler.pkl
│
├── frontend/                      # 🎨 Quyến
│   ├── package.json, vite.config.js, index.html
│   └── src/
│       ├── main.jsx, App.jsx, App.css
│       ├── api.js                 # gọi REST API + WebSocket
│       ├── alertSound.js          # âm thanh cảnh báo (Web Audio)
│       └── mockData.js            # dữ liệu mẫu khi Backend chưa chạy
│
├── scripts/install_predict_task.ps1   # cài Windows Scheduled Task chạy predict.py 15 phút/lần
│
└── docs/
    ├── LENH_CHAY.md               # mọi lệnh cài đặt, chạy, kiểm tra, xuất dữ liệu
    ├── PHAN_CONG_CONG_VIEC.md     # phân công và quy trình làm việc nhóm
    └── HUONG_DAN_DOC.md           # thứ tự đọc tài liệu cho người mới
```

---

# 3. Nguyên tắc làm việc nhóm

## Nguyên tắc — Mỗi task phải có kiểm tra (test)

```text
Code
  ↓
Test / chạy thử
  ↓
Đối chiếu kết quả với data contract
  ↓
Review chéo
  ↓
Merge
```

## Nguyên tắc — Data contract là bất biến trong tuần

Không ai được tự ý đổi định dạng JSON/API đã chốt ở Tuần 1 (`iot/mqtt_data_contract.md`)
nếu chưa thông báo và được cả 4 người đồng ý.

## Nguyên tắc — Mock trước, thật sau

Mỗi người có thể phát triển độc lập bằng dữ liệu giả lập đúng theo data contract, không
cần chờ module khác xong hẳn.

---

# 4. TUẦN 1 – KHUNG DỰ ÁN + DATA CONTRACT + MÔI TRƯỜNG

## 🎯 Mục tiêu tuần

- [x] Data contract (JSON MQTT + REST API) được chốt và không đổi nữa
- [x] Repository + khung thư mục được tạo
- [x] Mỗi người dựng xong môi trường phát triển riêng
- [x] Mỗi khối có bản "Hello World" chạy được (chưa cần đúng logic)

---

# 4.1. 🤝 CẢ NHÓM – NGÀY 1–2

## Task 1.1 – Chốt data contract

### Việc cần làm

- [x] Thống nhất field & đơn vị: `pm25`, `pm10` (µg/m³), `co2` (ppm), `temperature` (°C), `humidity` (%)
- [x] Thống nhất định dạng thời gian: ISO-8601, múi giờ thống nhất
- [x] Thống nhất topic MQTT: `sensors/<device_id>/data`
- [x] Thống nhất danh sách endpoint REST: `/api/readings`, `/api/readings/latest`, `/api/forecasts`, `/api/alerts/config`, `/ws/live`
- [x] Ghi lại toàn bộ vào `iot/mqtt_data_contract.md`

```text
size/nồng độ → µg/m³ hoặc ppm (ghi rõ theo từng field)
thời gian     → ISO-8601 (VD: 2026-09-22T09:30:00)
device_id     → dạng "node-XX"
```

### Kiểm tra

- [x] Cả 4 người giải thích giống nhau khi hỏi cùng một field
- [x] Không có module nào tự đặt field mới ngoài contract

---

## Task 1.2 – Tạo repository & khung thư mục

### Việc cần làm

- [x] Tạo Git repository chung
- [ ] Tạo branch `develop`
- [ ] Tạo branch riêng: `feature/iot`, `feature/backend`, `feature/ai`, `feature/web`
- [x] Tạo khung thư mục theo mục 2

### Kiểm tra

- [x] Cả 4 người clone và build/run được project rỗng
- [x] `.gitignore` chặn đúng `.env`, `node_modules/`, `__pycache__/`, `*.h5/.keras`

---

# 4.2. 📡 ĐẠT – TUẦN 1

## Task A1.1 – Khảo sát linh kiện & sơ đồ đấu nối

### File

```text
iot/esp32_sensor_node/wiring_diagram.md   (mới tạo)
```

### Việc cần làm

- [x] Đọc datasheet PMS5003 (PM2.5/PM10), MH-Z19B (CO2), DHT11 (nhiệt độ/độ ẩm)
- [x] Xác định chân UART/I2C nối với ESP32
- [x] Vẽ sơ đồ đấu nối (tay hoặc Fritzing)
- [x] Lập danh sách linh kiện cần mua/mượn

### Kiểm tra

- [x] Sơ đồ không trùng chân giữa các cảm biến
- [x] Bình và Quyến đọc hiểu được sơ đồ mà không cần hỏi lại

> ⚠️ **Cập nhật sau đó:** ban đầu đổi sang dùng dữ liệu mô phỏng cho PM2.5/PM10/CO2
> thay vì mua PMS5003/MH-Z19B. Sau đó (Tuần 2) đã **mua lại PMS5003**, dự kiến về sau
> ~8 ngày — PM2.5/PM10 sẽ quay lại là số đo thật. CO2 (MH-Z19B) vẫn tiếp tục mô phỏng.
> Xem `iot/esp32_sensor_node/wiring_diagram.md` và `iot/mqtt_data_contract.md`.

---

## Task A1.2 – Dựng môi trường lập trình ESP32

### Việc cần làm

- [x] Cài Arduino IDE hoặc PlatformIO
- [x] Cài thư viện `PubSubClient`, `ArduinoJson`, `DHT sensor library`
- [x] Nạp thử chương trình Blink lên board ESP32
- [x] Test kết nối Wi-Fi cơ bản (in IP ra Serial Monitor)

### Kiểm tra

- [x] Board nhận code, không lỗi upload
- [x] Serial Monitor in đúng IP sau khi kết nối Wi-Fi

---

# 4.3. 🖥️ BÌNH – TUẦN 1

## Task B1.1 – Dựng hạ tầng bằng Docker

### File

```text
docker-compose.yml
.env.example
```

### Việc cần làm

- [x] Viết `docker-compose.yml` gồm Mosquitto, InfluxDB, PostgreSQL
- [x] Chạy `docker compose up -d`, kiểm tra 3 service đều "healthy"
- [x] Test publish/subscribe thử bằng `mosquitto_pub`/`mosquitto_sub`

### Kiểm tra

- [x] `docker ps` hiển thị đủ 3 container đang chạy
- [x] Gửi 1 message MQTT test và subscribe nhận lại được

---

## Task B1.2 – Viết schema PostgreSQL nháp

### File

```text
database/init_postgres.sql
```

### Việc cần làm

- [x] Tạo bảng `devices`, `alert_configs`, `forecast_runs`, `forecast_points`
- [x] Insert dữ liệu mẫu cho 1 node test (`node-01`)

### Kiểm tra

- [x] Schema chạy không lỗi khi PostgreSQL khởi tạo (`docker-entrypoint-initdb.d`)
- [x] Query `SELECT * FROM devices;` trả về đúng dữ liệu mẫu

---

# 4.4. 🤖 LỢI – TUẦN 1

## Task C1.1 – Chuẩn bị dữ liệu mẫu (mock)

### File

```text
ai/data/mock_readings.csv   (mới tạo)
```

### Việc cần làm

- [x] Viết script sinh dữ liệu PM2.5/PM10/CO2/nhiệt độ/độ ẩm giả lập theo giờ, trong 30 ngày
- [x] Đảm bảo dữ liệu có dao động ngày/đêm hợp lý (không phẳng)
- [x] Lưu thành CSV đúng cột theo data contract

### Kiểm tra

- [x] File CSV có đủ cột: `timestamp, pm25, pm10, co2, temperature, humidity`
- [x] Không có giá trị âm bất hợp lý

---

## Task C1.2 – Dựng môi trường Python cho AI

### File

```text
ai/requirements.txt
```

### Việc cần làm

- [x] Tạo virtualenv riêng cho `ai/`
- [x] Cài `pandas`, `numpy`, `scikit-learn`, `tensorflow`, `matplotlib`
- [x] Test import toàn bộ thư viện không lỗi

### Kiểm tra

- [x] `python -c "import tensorflow"` chạy không lỗi
- [x] `pip freeze` khớp với `requirements.txt`

---

# 4.5. 🎨 QUYẾN – TUẦN 1

## Task D1.1 – Vẽ wireframe Dashboard

### Việc cần làm

- [x] Phác thảo màn hình chính: AQI hiện tại, PM2.5, trạng thái, biểu đồ xu hướng
- [x] Phác thảo khu vực cấu hình ngưỡng cảnh báo
- [x] Thống nhất bảng màu & font chữ cơ bản

### Kiểm tra

- [x] Cả nhóm xem và đồng ý wireframe trước khi code
- [x] Wireframe thể hiện đủ các phần dữ liệu backend sẽ cung cấp (theo data contract)

---

## Task D1.2 – Dựng project Frontend (Vite + React)

### File

```text
frontend/package.json
frontend/index.html
frontend/src/main.jsx
frontend/src/App.jsx
```

### Việc cần làm

- [x] Khởi tạo project Vite + React
- [x] Cài `recharts`
- [x] Chạy `npm run dev`, hiển thị trang "Hello PBL4" cơ bản

### Kiểm tra

- [x] Trang chạy tại `http://localhost:5173` không lỗi console
- [x] Hot reload hoạt động khi sửa `App.jsx`

---

# 4.6. ✅ CHECKPOINT CUỐI TUẦN 1

## Đạt
- [x] Sơ đồ đấu nối hoàn chỉnh
- [x] Môi trường Arduino/PlatformIO chạy được
- [x] Board kết nối Wi-Fi thành công

## Bình
- [x] Docker compose chạy đủ 3 service
- [x] Schema PostgreSQL khởi tạo thành công
- [x] Test MQTT pub/sub thủ công thành công

## Lợi
- [x] Có dữ liệu mock hợp lệ (30 ngày)
- [x] Môi trường Python AI chạy đủ thư viện

## Quyến
- [x] Wireframe được cả nhóm chốt
- [x] Project frontend chạy "Hello PBL4"

## Cả nhóm
- [x] `iot/mqtt_data_contract.md` hoàn chỉnh, mọi người đọc hiểu như nhau
- [x] Repository có đủ 4 branch `feature/*`

```text
week1-done
```

---

# 5. TUẦN 2 – HẠ TẦNG CƠ BẢN CHẠY ĐƯỢC

## 🎯 Mục tiêu tuần

```text
Đọc cảm biến riêng lẻ
  ↓
Đóng gói JSON đúng contract
  ↓
MQTT broker nhận được message thật
  ↓
Ghi thử vào InfluxDB
  ↓
Dashboard hiển thị dữ liệu tĩnh/mock
```

---

# 5.1. 📡 ĐẠT – TUẦN 2

## Task A2.1 – Đọc thử từng cảm biến qua Serial Monitor

> ⚠️ **Cập nhật (Tuần 2):** PMS5003 đã mua lại, dự kiến về sau ~8 ngày —
> `readPMS5003()` giờ đọc cảm biến thật qua UART, không còn mô phỏng. CO2 (MH-Z19B)
> vẫn chưa mua, `readMHZ19B()` tiếp tục sinh dữ liệu mô phỏng (xem
> `iot/mqtt_data_contract.md`).

### File

```text
iot/esp32_sensor_node/esp32_sensor_node.ino
```

### Hàm

```cpp
readPMS5003()   // đọc thật qua UART (PMS5003)
readMHZ19B()    // mô phỏng CO2
dht.readTemperature() / dht.readHumidity()   // đọc thật (DHT11)
```

### Việc cần làm

- [x] Sau khi PMS5003 về hàng: đấu nối theo `wiring_diagram.md`, gọi thử `readPMS5003()`, in giá trị PM2.5/PM10 thật ra Serial
- [x] Gọi thử `readMHZ19B()`, in giá trị mô phỏng CO2 ra Serial
- [x] Đọc riêng DHT11, in nhiệt độ/độ ẩm thật ra Serial
- [x] Chạy quan sát vài phút: PM2.5/PM10 (thật) và CO2 (mô phỏng) đều biến thiên có quy luật, không đứng yên/không nhảy vô lý

### Kiểm tra

- [x] Giá trị PM2.5/PM10 đọc từ PMS5003 hợp lý so với môi trường thật (đối chiếu bằng mắt/thiết bị đo tham khảo nếu có)
- [x] Giá trị mô phỏng CO2 nằm trong dải đã đặt trong code (380–2000 ppm)
- [x] Không có giá trị `NaN` liên tục ở DHT11 hoặc PMS5003 khi cảm biến hoạt động bình thường

---

## Task A2.2 – Hàm đóng gói JSON theo data contract

### Hàm

```cpp
buildPayload()
```

### Việc cần làm

- [x] Gộp 5 giá trị cảm biến + `device_id` + `timestamp` vào 1 JSON
- [x] Xử lý trường hợp cảm biến lỗi → gửi `null` thay vì crash

### Kiểm tra

- [x] `Serial.println(buildPayload())` in ra đúng format JSON như trong `mqtt_data_contract.md`
- [x] JSON parse ngược lại được (dán vào jsonlint không lỗi)

---

# 5.2. 🖥️ BÌNH – TUẦN 2

## Task B2.1 – Test MQTT broker với dữ liệu thật

### Việc cần làm

- [x] Subscribe topic `sensors/+/data` bằng `mosquitto_sub`
- [x] Nhận thử message publish thủ công đúng format contract

### Kiểm tra

- [x] Message nhận được khớp 100% với data contract
- [x] Topic wildcard `+` hoạt động đúng với nhiều `device_id`

---

## Task B2.2 – Khung `mqtt_subscriber.py`

### File

```text
backend/app/mqtt_subscriber.py
```

### Hàm

```python
on_connect()
on_message()
validate_payload()
write_to_influx()
```

### Việc cần làm

- [x] Kết nối MQTT broker, subscribe đúng topic
- [x] Parse JSON, validate tối thiểu (`device_id` bắt buộc)
- [x] Ghi thử 1 điểm dữ liệu vào InfluxDB

### Kiểm tra

- [x] Ghi thành công 1 record, xem lại được trên InfluxDB UI
- [x] Payload sai định dạng bị log cảnh báo, không làm crash service

---

# 5.3. 🤖 LỢI – TUẦN 2

## Task C2.1 – Hàm tiền xử lý cơ bản

### File

```text
ai/preprocess.py
```

### Hàm

```python
clean_data()
resample_hourly()
```

### Việc cần làm

- [x] `clean_data()`: loại bản ghi thiếu target, nội suy các cột số
- [x] `resample_hourly()`: đưa dữ liệu về tần suất 1 giờ/điểm

### Kiểm tra

- [x] Chạy trên `ai/data/mock_readings.csv` không lỗi
- [x] Số dòng sau `resample_hourly()` đúng bằng số giờ trong khoảng dữ liệu

---

## Task C2.2 – Test pipeline với dữ liệu mock

### Việc cần làm

- [x] Chạy toàn bộ `clean_data → resample_hourly` trên dữ liệu mock
- [x] In thử `head()`/`describe()` để kiểm tra hợp lý

### Kiểm tra

- [x] Không còn giá trị `NaN` sau bước tiền xử lý
- [x] Thống kê mô tả (min/max/mean) hợp lý với dữ liệu mock đã tạo

---

# 5.4. 🎨 QUYẾN – TUẦN 2

## Task D2.1 – Layout trang chính

### File

```text
frontend/src/App.jsx
```

### Việc cần làm

- [x] Dựng `StatCard` (AQI hiện tại, PM2.5, Trạng thái)
- [x] Dựng khung vị trí cho 2 biểu đồ (lịch sử + dự báo)

### Kiểm tra

- [x] Layout không vỡ khi thu nhỏ cửa sổ trình duyệt
- [x] `StatCard` hiển thị đúng khi giá trị là `null`/`—`

---

## Task D2.2 – Gọi thử API mock

### File

```text
frontend/src/api.js
```

### Việc cần làm

- [x] Viết hàm `getLatestReadings()`, `getReadingsHistory()`
- [x] Trỏ tạm tới dữ liệu giả lập (JSON tĩnh) khi backend chưa sẵn sàng

### Kiểm tra

- [x] Dashboard hiển thị được dữ liệu giả lập không lỗi console
- [x] Chuyển sang API thật chỉ cần đổi `API_BASE_URL`, không sửa logic hiển thị

---

# 5.5. ✅ CHECKPOINT CUỐI TUẦN 2

## Đạt
- [x] Đọc riêng từng cảm biến ra số liệu hợp lý
- [x] `buildPayload()` xuất đúng JSON theo contract

## Bình
- [x] MQTT broker nhận đúng message thật
- [x] `mqtt_subscriber.py` ghi được 1 record vào InfluxDB

## Lợi
- [x] `clean_data()` + `resample_hourly()` chạy đúng trên mock data

## Quyến
- [x] Layout trang chính hoàn chỉnh
- [x] Dashboard hiển thị dữ liệu mock qua `api.js`

```text
week2-done
```

---

# 6. TUẦN 3 – MODULE LÕI CỦA TỪNG KHỐI

## 🎯 Mục tiêu tuần

- [x] Node ESP32 publish MQTT hoàn chỉnh, liên tục
- [x] Backend nhận & lưu dữ liệu thật, có `GET /api/readings`
- [x] AI có hàm `fetch_data()` + `sliding window` hoàn chỉnh
- [x] Dashboard vẽ được biểu đồ lịch sử từ API thật (hoặc mock nâng cao)

---

# 6.1. 📡 ĐẠT – TUẦN 3

## Task A3.1 – Firmware publish MQTT hoàn chỉnh

### File

```text
iot/esp32_sensor_node/esp32_sensor_node.ino
```

### Hàm

```cpp
reconnectMQTT()
mqttClient.publish()
```

### Việc cần làm

- [x] Ghép `readAllSensors()` + `buildPayload()` + publish theo chu kỳ `SEND_INTERVAL_MS`
- [x] Xử lý reconnect khi mất kết nối MQTT

### Kiểm tra

- [x] Node tự publish đều đặn mỗi 5 phút không cần can thiệp
- [x] Rút dây mạng rồi cắm lại, node tự reconnect và publish tiếp

---

## Task A3.2 – Test gửi dữ liệu liên tục

### Việc cần làm

- [x] Chạy node liên tục tối thiểu 30 phút, ghi log số message gửi thành công
- [x] Đối chiếu số message với số lần subscribe nhận được ở máy Bình

### Kiểm tra

- [x] Số message gửi = số message Backend nhận (không thất thoát trong điều kiện mạng ổn định)

---

# 6.2. 🖥️ BÌNH – TUẦN 3

## Task B3.1 – Ghi dữ liệu thật vào InfluxDB

### File

```text
backend/app/mqtt_subscriber.py
```

### Việc cần làm

- [x] Nhận dữ liệu thật từ node của Đạt (không còn test thủ công)
- [x] Ghi liên tục, không rò rỉ kết nối (connection leak)

### Kiểm tra

- [x] Chạy 30 phút liên tục không crash, không tăng bộ nhớ bất thường

---

## Task B3.2 – `GET /api/readings` hoạt động

### File

```text
backend/app/main.py
```

### Hàm

```python
get_readings()
```

### Việc cần làm

- [x] Viết Flux/query lấy dữ liệu theo `device_id`, `from`, `to`, `limit`
- [x] Trả JSON đúng `ReadingsResponse` trong `schemas.py`

### Kiểm tra

- [x] Gọi qua `/docs` (Swagger UI) trả đúng dữ liệu đã ghi ở Task B3.1
- [x] `limit` hoạt động đúng, không trả nhiều hơn yêu cầu

---

# 6.3. 🤖 LỢI – TUẦN 3

## Task C3.1 – `fetch_data.py` lấy dữ liệu từ backend

### File

```text
ai/fetch_data.py
```

### Hàm

```python
fetch_readings()
```

### Việc cần làm

- [x] Gọi `GET /api/readings` của Bình, chuyển kết quả thành DataFrame
- [x] Lưu ra CSV để dùng lại khi huấn luyện

### Kiểm tra

- [ ] Dữ liệu tải về khớp số dòng với dữ liệu Bình đang có trong InfluxDB

---

## Task C3.2 – Hoàn chỉnh `make_sliding_windows()`

### File

```text
ai/preprocess.py
```

### Hàm

```python
make_sliding_windows()
```

### Việc cần làm

- [x] Cài đặt đúng công thức cửa sổ trượt (window_size, horizon)
- [ ] Viết test nhỏ với mảng số giả lập để kiểm tra shape đầu ra

### Kiểm tra

- [x] `X.shape == (n, window_size, n_features)`
- [x] `y.shape == (n, horizon)`

---

# 6.4. 🎨 QUYẾN – TUẦN 3

## Task D3.1 – Kết nối dashboard tới `GET /api/readings`

### File

```text
frontend/src/api.js
```

### Việc cần làm

- [x] Đổi `API_BASE_URL` sang backend thật (dev) của Bình
- [x] Xử lý lỗi khi API chưa sẵn sàng (hiển thị thông báo, không crash trắng trang)

### Kiểm tra

- [x] Tắt backend → dashboard vẫn hiển thị, chỉ báo lỗi kết nối, không crash

---

## Task D3.2 – Biểu đồ lịch sử cơ bản

### File

```text
frontend/src/App.jsx
```

### Việc cần làm

- [x] Vẽ `LineChart` (Recharts) cho PM2.5 theo thời gian
- [x] Format trục X gọn (ẩn nếu quá dày, theo code mẫu hiện tại)

### Kiểm tra

- [x] Biểu đồ hiển thị đúng thứ tự thời gian, không bị đảo ngược
- [x] Không lỗi khi dữ liệu rỗng (mới bật hệ thống, chưa có lịch sử)

---

# 6.5. ✅ CHECKPOINT CUỐI TUẦN 3

## Đạt
- [x] Node publish liên tục, tự reconnect khi mất mạng

## Bình
- [x] Ghi dữ liệu thật ổn định 30 phút
- [x] `GET /api/readings` trả đúng dữ liệu

## Lợi
- [x] `fetch_data.py` lấy đúng dữ liệu từ backend
- [x] `make_sliding_windows()` shape đúng

## Quyến
- [x] Dashboard vẽ được biểu đồ lịch sử từ API thật

```text
week3-done
```

---

# 7. TUẦN 4 – KẾT NỐI DỮ LIỆU THẬT LẦN ĐẦU (END-TO-END CƠ BẢN)

## 🎯 Mục tiêu tuần

```text
Node thật → MQTT → Backend → API → Dashboard
```
chạy được xuyên suốt lần đầu tiên, dù còn thô.

---

# 7.1. 📡 ĐẠT – TUẦN 4

## Task A4.1 – Lắp node hoàn chỉnh, chạy độc lập

> ⚠️ **Cập nhật (Tuần 4):** PMS5003 đã đặt mua nhưng dự kiến về trễ ~7-9 ngày nữa,
> chưa kịp có khi bắt đầu Tuần 4. Firmware đã có cơ chế **fallback tự động**: nếu
> PMS5003 chưa cắm, PM2.5/PM10 tạm dùng dữ liệu mô phỏng (không đứt luồng dữ liệu);
> khi nào cắm cảm biến thật vào thì tự chuyển sang đọc thật, không cần sửa code
> (xem `readAllSensors()` trong `esp32_sensor_node.ino`). Nhờ vậy task này **vẫn làm
> được ngay** mà không cần chờ hàng về — chạy độc lập 12 giờ trước bằng dữ liệu tạm,
> rồi lắp lại/kiểm tra thêm 1 lần sau khi PMS5003 về.

### Việc cần làm

- [x] Đóng gói node vào hộp/case tạm, cấp nguồn ổn định
- [x] Đặt node ở vị trí thử nghiệm thực tế (phòng lab hoặc ngoài trời)
- [x] Sau khi PMS5003 về hàng: đấu nối theo `wiring_diagram.md`, xác nhận node tự chuyển từ mô phỏng sang đọc thật (xem log Serial "PM/PM10: that")

### Kiểm tra

- [x] Node hoạt động liên tục 12 giờ không cần cắm lại máy tính
- [x] (Sau khi có PMS5003) dữ liệu PM2.5/PM10 gửi lên là số đo thật, không còn mô phỏng

---

## Task A4.2 – Cơ chế buffer offline

### File

```text
iot/esp32_sensor_node/esp32_sensor_node.ino
```

### Hàm

```cpp
bufferPush()
flushBuffer()
```

### Việc cần làm

- [x] Lưu payload vào mảng vòng khi mất kết nối MQTT
- [x] Gửi bù toàn bộ buffer khi kết nối phục hồi

### Kiểm tra

- [x] Ngắt Wi-Fi 5 phút rồi bật lại → dữ liệu bị đệm được gửi bù đầy đủ, đúng thứ tự

---

# 7.2. 🖥️ BÌNH – TUẦN 4

## Task B4.1 – `GET /api/readings/latest`

### File

```text
backend/app/main.py
```

### Việc cần làm

- [x] Truy vấn bản ghi mới nhất của từng `device_id`
- [x] Trả về mảng `items` theo đúng schema

### Kiểm tra

- [x] Kết quả cập nhật đúng sau mỗi lần node gửi dữ liệu mới

---

## Task B4.2 – Theo dõi luồng dữ liệu thật từ node Đạt

### Việc cần làm

- [ ] Theo dõi log liên tục trong 1 ngày, ghi nhận số lần mất kết nối/lỗi
- [ ] Trao đổi với Đạt nếu phát hiện dữ liệu bất thường (giá trị âm, nhảy vọt)

### Kiểm tra

- [x] Không có bản ghi trùng lặp bất thường trong InfluxDB
- [x] Không có lỗi 500 khi node gửi dữ liệu liên tục

---

# 7.3. 🤖 LỢI – TUẦN 4

## Task C4.1 – Thu thập batch dữ liệu thật đầu tiên

### Việc cần làm

- [x] Dùng `fetch_data.py` tải toàn bộ dữ liệu thật đã có từ Tuần 3–4
- [x] Lưu thành `ai/data/node-01.csv`, backup định kỳ

### Kiểm tra

- [x] File CSV có timestamp liên tục, không có khoảng trống lớn bất thường

---

## Task C4.2 – Đánh giá chất lượng dữ liệu

> ⚠️ **Cập nhật (Tuần 2):** `pm25`/`pm10` (PMS5003) và `temperature`/`humidity` (DHT11)
> là số đo thật. Chỉ còn `co2` là dữ liệu mô phỏng từ firmware (xem
> `iot/mqtt_data_contract.md`) — đánh giá chất lượng cần phân biệt rõ 2 nhóm này.

### Việc cần làm

- [x] Kiểm tra tỉ lệ thiếu (`NaN`) theo từng cột
- [x] Kiểm tra outlier: với `temperature`/`humidity`/`pm25`/`pm10` (số đo thật) xét ngưỡng vật lý hợp lý; với `co2` (mô phỏng) xét xem có khớp thuật toán mô phỏng (không đứng yên, không âm, không vượt ngưỡng đã đặt trong code) hay không
- [x] Ghi nhận vào `ai/MODEL_CARD.md` mục "Dữ liệu"

### Kiểm tra

- [x] Có báo cáo ngắn (vài dòng) mô tả chất lượng dữ liệu thu được, nêu rõ phần nào là số đo thật và phần nào là mô phỏng

---

# 7.4. 🎨 QUYẾN – TUẦN 4

## Task D4.1 – Hiển thị dữ liệu thật (bỏ mock)

### Việc cần làm

- [x] Gỡ toàn bộ dữ liệu giả lập tĩnh, chỉ dùng API thật
- [x] Thêm trạng thái loading khi đang tải dữ liệu

### Kiểm tra

- [x] Refresh trang nhiều lần đều lấy đúng dữ liệu mới nhất từ node thật

---

## Task D4.2 – `StatCard` hiển thị đúng AQI/PM2.5

### Việc cần làm

- [x] Nối `StatCard` với `getLatestReadings()`
- [x] Định dạng số liệu (làm tròn 1 chữ số thập phân)

### Kiểm tra

- [x] Giá trị hiển thị khớp với dữ liệu mới nhất trên InfluxDB UI

---

# 7.5. ✅ CHECKPOINT CUỐI TUẦN 4

## Đạt
- [x] Node hoạt động độc lập 12h+
- [x] Buffer offline hoạt động đúng

## Bình
- [x] `readings/latest` cập nhật đúng thời gian thực
- [ ] Theo dõi ổn định 1 ngày không lỗi nghiêm trọng

## Lợi
- [x] Có bộ dữ liệu thật đầu tiên, đã đánh giá chất lượng

## Quyến
- [x] Dashboard chạy hoàn toàn bằng dữ liệu thật, không còn mock

## Cả nhóm
- [x] Pipeline Node → MQTT → Backend → API → Dashboard chạy xuyên suốt ít nhất 1 lần demo

```text
week4-done
```

---

# 8. TUẦN 5 – HOÀN THIỆN API & MÔ HÌNH AI PHIÊN BẢN 1

## 🎯 Mục tiêu tuần

- [x] WebSocket realtime hoạt động
- [x] Mô hình LSTM v1 huấn luyện xong, có số liệu MAE/RMSE/MAPE
- [x] Dashboard vẽ biểu đồ realtime

---

# 8.1. 📡 ĐẠT – TUẦN 5

## Task A5.1 – Hiệu chuẩn cảm biến

### Việc cần làm

- [ ] So sánh số liệu node với 1 nguồn tham chiếu (app AQI công cộng gần vị trí lắp đặt, hoặc cảm biến thứ 2)
- [ ] Ghi lại độ lệch (offset) nếu có, cân nhắc hiệu chỉnh trong firmware

### Kiểm tra

- [ ] Có bảng ghi log hiệu chuẩn với ít nhất 3 mốc thời gian so sánh

---

## Task A5.2 – Viết `iot/README.md`

### File

```text
iot/README.md   (mới tạo)
```

### Việc cần làm

- [x] Hướng dẫn nạp firmware, cấu hình Wi-Fi/MQTT
- [x] Hướng dẫn thay pin/bảo trì node

### Kiểm tra

- [ ] Quyến làm theo hướng dẫn và nạp thành công mà không cần hỏi thêm Đạt

---

# 8.2. 🖥️ BÌNH – TUẦN 5

## Task B5.1 – `WS /ws/live`

### File

```text
backend/app/main.py
```

### Hàm

```python
websocket_live()
broadcast_reading()
```

### Việc cần làm

- [x] Chấp nhận kết nối WebSocket, giữ danh sách `active_connections`
- [x] Đẩy dữ liệu mới ngay khi `mqtt_subscriber` ghi record mới (qua queue/callback)

### Kiểm tra

- [ ] Mở 2 tab dashboard, cả 2 đều nhận dữ liệu mới cùng lúc

---

## Task B5.2 – Khung `POST/GET /api/forecasts`

### File

```text
backend/app/main.py
```

### Việc cần làm

- [x] `POST /api/forecasts` nhận đúng payload theo contract
- [x] `GET /api/forecasts/latest` trả về bản ghi vừa nhận (tạm lưu in-memory hoặc DB)

### Kiểm tra

- [x] Gửi thử payload mẫu bằng `curl`/Postman, nhận lại đúng qua `GET`

---

# 8.3. 🤖 LỢI – TUẦN 5

## Task C5.1 – Huấn luyện LSTM v1

### File

```text
ai/train_model.py
```

### Hàm

```python
build_lstm_model()
```

### Việc cần làm

- [ ] Chạy `train_model.py --model_type lstm` trên dữ liệu thật Tuần 4
- [x] Ghi lại số epoch, thời gian huấn luyện

### Kiểm tra

- [ ] Loss giảm dần qua các epoch (không tăng bất thường)
- [x] Mô hình lưu được file `.keras` thành công

---

## Task C5.2 – Đánh giá mô hình so với baseline

### Hàm

```python
evaluate()
persistence_baseline()
```

### Việc cần làm

- [x] Tính MAE/RMSE/MAPE trên tập test
- [x] So sánh với baseline Persistence

### Kiểm tra

- [x] LSTM có MAE thấp hơn baseline (nếu không, ghi rõ nguyên nhân nghi ngờ — thường do thiếu dữ liệu)
- [x] Kết quả được ghi vào `ai/MODEL_CARD.md`

---

# 8.4. 🎨 QUYẾN – TUẦN 5

## Task D5.1 – Kết nối WebSocket vào dashboard

### File

```text
frontend/src/api.js
frontend/src/App.jsx
```

### Hàm

```js
connectLiveSocket()
```

### Việc cần làm

- [x] Mở kết nối `/ws/live` khi load trang
- [x] Cập nhật `history`/`latest` khi nhận message mới (bỏ `TODO` hiện tại)

### Kiểm tra

- [x] Khi node gửi dữ liệu mới, dashboard tự cập nhật không cần refresh trang

---

## Task D5.2 – Hiển thị "Trạng thái"

### Việc cần làm

- [x] Tính trạng thái (Ổn định/Trung bình/Cảnh báo) dựa trên AQI/PM2.5 hiện tại
- [x] Gắn màu sắc tương ứng cho từng mức trạng thái

### Kiểm tra

- [x] Trạng thái đổi màu đúng khi thay đổi ngưỡng thử nghiệm

---

# 8.5. ✅ CHECKPOINT CUỐI TUẦN 5

## Đạt
- [ ] Có log hiệu chuẩn cảm biến
- [ ] `iot/README.md` hoàn chỉnh, người khác làm theo được

## Bình
- [x] WebSocket đẩy dữ liệu realtime ổn định
- [x] `POST/GET /api/forecasts` hoạt động cơ bản

## Lợi
- [x] Có mô hình LSTM v1 với MAE/RMSE/MAPE ghi lại rõ ràng

## Quyến
- [x] Dashboard cập nhật realtime qua WebSocket
- [x] Hiển thị đúng trạng thái theo ngưỡng

```text
week5-done
```

---

# 9. TUẦN 6 – TÍCH HỢP AI VÀO HỆ THỐNG

## 🎯 Mục tiêu tuần

```text
Model đã huấn luyện
  ↓
predict.py chạy định kỳ
  ↓
POST /api/forecasts
  ↓
Lưu DB
  ↓
Hiển thị trên Dashboard
```

> **Điều chỉnh sau buổi báo cáo tiến độ:** thầy nhận xét node **chưa có cảnh báo** và trông như
> **linh kiện rời, chưa giống một thiết bị**. Vì vậy phần của Đạt tuần này đổi trọng tâm:
> làm **cảnh báo tại chỗ (đèn + còi)** và **đóng hộp node**. Lắp node thứ 2 dời sang sau khi
> node 1 hoàn chỉnh.

---

# 9.1. 📡 ĐẠT – TUẦN 6

## Task A6.1 – Cảnh báo tại chỗ: đèn + còi + nút tắt còi

### File

```text
iot/esp32_sensor_node/esp32_sensor_node.ino
iot/esp32_sensor_node/wiring_diagram.md
iot/esp32_sensor_node/HUONG_DAN_CANH_BAO_VA_DONG_HOP.md
```

### Linh kiện mua thêm

- 3 LED 5 mm (xanh, vàng, đỏ) + 3 điện trở 220 Ω
- Còi chủ động (active buzzer) 5V + transistor NPN S8050/2N2222 + điện trở 1 kΩ
- 1 nút nhấn (tắt còi)

### Việc cần làm

- [x] Nối mạch: LED xanh/vàng/đỏ → GPIO18/19/23; còi → GPIO27 **qua transistor**; nút → GPIO13 và GND
- [x] Nạp firmware mới có phần cảnh báo (điền lại Wi-Fi, IP broker trước khi nạp)
- [x] Cập nhật `wiring_diagram.md` với các chân mới
- [x] Ngưỡng theo PM2.5 trung bình 2 phút (US EPA 2024, giống Backend): *(sau đó đổi sang cảnh báo theo AQI của bản ghi gửi đi, xem `iot/README.md` mục 7)*

| PM2.5 (µg/m³) | Đèn | Còi |
|---|---|---|
| ≤ 35.4 | Xanh | Im |
| 35.5 – 55.4 | Vàng | 1 tiếng khi vừa chuyển sang |
| 55.5 – 125.4 | Đỏ | 3 tiếng khi vừa chuyển sang |
| > 125.4 | Đỏ nháy | 3 tiếng, lặp lại mỗi 60 giây |
| Cảm biến lỗi | Vàng nháy | Im |

- [x] Nút tắt tiếng: bấm → im 30 phút (LCD hiện `IM`), đèn vẫn chạy; ban đêm 22h–6h không kêu *(sau đó đổi: bấm nút thì còi im tới khi mức xấu thêm, chưa có giờ yên tĩnh)*

### Kiểm tra

- [ ] Cắm điện: sáng cả 3 đèn + kêu 1 tiếng (tự kiểm tra)
- [x] Đưa que nhang gần PMS5003: sau 1–2 phút đèn chuyển vàng → đỏ, còi kêu; Serial in `Mức cảnh báo: ...` *(đã thử bằng que nhang; với firmware hiện tại đèn đổi trong vòng 30 giây, Serial in `Báo cáo: ...`)*
- [ ] Bấm nút: còi im, LCD hiện `IM`, đèn đỏ vẫn sáng
- [ ] Tắt Wi-Fi/broker: đèn và còi vẫn chạy, node không bị treo
- [ ] Quay video demo (đèn đỏ + còi kêu) làm minh chứng

---

## Task A6.2 – Đóng hộp node thành thiết bị hoàn chỉnh

### Việc cần làm

- [x] Mua hộp nhựa điện tử khoảng 150 × 100 × 70 mm, board đục lỗ hoặc breadboard mini, dây ngắn *(dùng hộp carton tự khoét lỗ)*
- [x] Bố trí theo hình `bo_tri_hop_node.png`:
  - Nắp: ô khoét LCD, 3 đèn, còi, nút tắt còi, nhãn "PBL4 · Node 01"
  - Thành hộp: khoét lưới lỗ **đúng cửa hút và cửa xả của PMS5003**, cảm biến áp sát vào
  - DHT11 cạnh lỗ thoáng, **xa ESP32** (tránh nhiệt); cổng USB đưa ra ngoài
- [ ] Bỏ breadboard lớn, hàn/cắm gọn, bó dây bằng dây rút, cố định linh kiện
- [ ] Sau khi đóng hộp: chạy node độc lập bằng sạc 5V **tối thiểu 12 giờ** (thay cho mục giám sát 48h nếu không kịp)

### Kiểm tra

- [ ] Số đo PM2.5 trong hộp không lệch bất thường so với lúc để ngoài (PMS5003 không bị bít)
- [ ] Nhiệt độ DHT11 không cao hơn bất thường so với lúc chưa đóng hộp
- [x] Đếm bản ghi server lưu trong 12 giờ (≈ 1440 bản ghi ở chu kỳ 30 giây), ghi lại khoảng trống lớn nhất — **31/10 13:57 → 01/11 01:57: 1.438 bản ghi, khoảng trống lớn nhất 86 giây, 0 lần mất dữ liệu > 2 phút** (node chưa đóng hộp)
- [ ] Chụp ảnh node đã đóng hộp (mặt nắp + bên trong) cho báo cáo và slide

> Task "Lắp thêm node thứ 2" dời lại, chỉ làm khi node 1 đã đóng hộp và chạy ổn định.

---

# 9.2. 🖥️ BÌNH – TUẦN 6

## Task B6.1 – Lưu forecast vào PostgreSQL

### File

```text
backend/app/main.py
database/init_postgres.sql
```

### Việc cần làm

- [x] Thay lưu in-memory bằng ghi thật vào `forecast_runs` + `forecast_points` (`postgres_db.save_forecast`)
- [x] Đảm bảo 1 lần `POST /api/forecasts` tạo đúng 1 `forecast_run` + N `forecast_points`

### Kiểm tra

- [x] Query PostgreSQL thấy đúng số điểm dự báo tương ứng `horizon_hours`

---

## Task B6.2 – `GET /api/forecasts/latest` đọc từ DB

### Việc cần làm

- [x] Đổi từ in-memory sang query PostgreSQL (lấy `forecast_run` mới nhất theo `device_id`, `postgres_db.get_latest_forecast`)
- [ ] Trả 404 rõ ràng khi node chưa có dự báo (đã có, cần test cùng Quyến ở Task D6.2)

### Kiểm tra

- [x] Kết quả trả về đúng dự báo mới nhất, không lẫn dự báo cũ

---

# 9.3. 🤖 LỢI – TUẦN 6

## Task C6.1 – Hoàn thiện `predict.py`

### File

```text
ai/predict.py
```

### Hàm

```python
run_once()
```

### Việc cần làm

- [x] Lấy dữ liệu gần nhất, chạy mô hình, gửi `POST /api/forecasts` (bản đầu dùng mô hình đơn biến, dự báo lặp 24 bước; nay đã thay bằng LSTM 5 đặc trưng `model/lstm_model.keras`, dự báo thẳng 24 giờ)
- [x] Chuyển sang mô hình **5 đặc trưng** đã đánh giá (`model/lstm_model.keras`, đầu vào 24 × 5, ra thẳng 24 giờ) để số liệu trong báo cáo khớp với mô hình đang chạy
- [x] `train_model.py` lưu `scaler.pkl` cùng mô hình; `predict.py` nạp đúng scaler đó thay vì fit lại

### Kiểm tra

- [x] Chạy `py -3.12 ai/predict.py` với node-01 thành công, Bình xác nhận PostgreSQL có 1 `forecast_run` + 24 `forecast_points`
- [x] Kết quả dự báo trên tập test bằng mô hình mới khớp số đã báo cáo: MAE 5.67 / RMSE 6.58 / MAPE 18.99% (baseline 8.66 / 10.77 / 26.96%), chạy lại kiểm chứng ngày 10/11 — xem `ai/MODEL_CARD.md` mục 4

---

## Task C6.2 – Test chạy dự báo định kỳ

### Việc cần làm

- [x] Thiết lập chạy `predict.py` mỗi giờ (cron job hoặc chạy tay nhiều lần trong ngày để test) *(sau đổi thành 15 phút/lần bằng `scripts/install_predict_task.ps1`)*
- [ ] Theo dõi 24h xem có lỗi phát sinh không

### Kiểm tra

- [x] Chạy 24 lần liên tiếp không crash, không rò rỉ bộ nhớ *(20–21/11: 26 lượt tự động liên tiếp, lượt nào cũng lưu được dự báo)*

---

# 9.4. 🎨 QUYẾN – TUẦN 6

## Task D6.1 – Hiển thị dự báo AI trên dashboard

### File

```text
frontend/src/App.jsx
```

### Việc cần làm

- [x] Nối `getLatestForecast()` với biểu đồ dự báo
- [x] Vẽ 2 đường: PM2.5 thực tế (lịch sử) và PM2.5 dự báo trên cùng biểu đồ hoặc 2 biểu đồ liền kề

### Kiểm tra

- [x] Biểu đồ dự báo cập nhật đúng sau mỗi lần `predict.py` chạy

---

## Task D6.2 – Xử lý trạng thái "chưa có dự báo"

### Việc cần làm

- [x] Hiển thị thông báo rõ ràng khi API trả 404 (chưa có forecast)
- [x] Không để trắng trang hoặc lỗi console khi thiếu dữ liệu dự báo

### Kiểm tra

- [x] Với node mới chưa từng chạy AI, dashboard vẫn hiển thị gọn gàng, không lỗi

---

# 9.5. ✅ CHECKPOINT CUỐI TUẦN 6

## Đạt
- [ ] Node có cảnh báo tại chỗ: 3 đèn + còi + nút tắt còi, có video demo
- [ ] Node đã đóng hộp gọn, chạy độc lập ≥ 12 giờ, có ảnh minh chứng

## Bình
- [x] Forecast được lưu và đọc đúng từ PostgreSQL

## Lợi
- [x] `predict.py` dùng mô hình 5 đặc trưng + `scaler.pkl`, chạy ổn định, tự động gửi dự báo

## Quyến
- [x] Dashboard hiển thị đầy đủ: dữ liệu thật + dự báo AI

```text
week6-done
```

---

# 10. TUẦN 7 – TÍNH NĂNG CẢNH BÁO

## 🎯 Mục tiêu tuần

- [x] Cấu hình được ngưỡng cảnh báo theo node
- [x] Hệ thống tự phát hiện khi vượt ngưỡng
- [ ] Mô hình AI có phiên bản 2 (CNN-LSTM) để so sánh

---

# 10.1. 📡 ĐẠT – TUẦN 7

## Task A7.1 – Kiểm tra độ trôi cảm biến

### Việc cần làm

- [ ] So sánh số liệu hiện tại với log hiệu chuẩn ở Tuần 5
- [ ] Hiệu chỉnh lại nếu độ lệch vượt quá mức chấp nhận được

### Kiểm tra

- [ ] Ghi rõ mức trôi (nếu có) vào tài liệu — phục vụ phần "Thách thức" trong báo cáo

---

## Task A7.2 – Tối ưu chu kỳ gửi dữ liệu

### Việc cần làm

- [x] Đánh giá lại `READ_INTERVAL_MS`/`SEND_INTERVAL_MS` có hợp lý không
- [x] Cân bằng giữa độ mới của dữ liệu và tiêu thụ điện/băng thông

### Kiểm tra

- [x] Có ghi chú lý do chọn chu kỳ cuối cùng (đưa vào báo cáo)

---

# 10.2. 🖥️ BÌNH – TUẦN 7

## Task B7.1 – `GET/POST /api/alerts/config`

### File

```text
backend/app/main.py
database/init_postgres.sql
```

### Việc cần làm

- [x] Đọc/ghi thật vào bảng `alert_configs` (thay vì trả giá trị mặc định cố định)

### Kiểm tra

- [x] Cập nhật ngưỡng qua API, query lại DB thấy đúng giá trị mới

---

## Task B7.2 – Logic phát hiện vượt ngưỡng

### Hàm

```python
# trong mqtt_subscriber.py, sau write_to_influx()
```

### Việc cần làm

- [x] Sau khi ghi dữ liệu mới, so sánh với `alert_configs` của node đó
- [x] Nếu vượt ngưỡng, tạo bản ghi trong `alert_events`

### Kiểm tra

- [x] Hạ ngưỡng test thấp hơn giá trị hiện tại → 1 `alert_event` mới được tạo đúng

---

# 10.3. 🤖 LỢI – TUẦN 7

## Task C7.1 – Huấn luyện CNN-LSTM (v2)

### File

```text
ai/train_model.py
```

### Hàm

```python
build_cnn_lstm_model()
```

### Việc cần làm

- [ ] Chạy `train_model.py --model_type cnn_lstm`
- [ ] So sánh MAE/RMSE/MAPE với LSTM v1

### Kiểm tra

- [ ] Có bảng so sánh rõ ràng 2 mô hình + baseline, chọn ra mô hình dùng chính thức

---

## Task C7.2 – Cập nhật Model Card

### File

```text
ai/MODEL_CARD.md
```

### Việc cần làm

- [x] Điền đầy đủ kiến trúc, số liệu đánh giá thật (không còn "...")
- [x] Ghi rõ giới hạn của mô hình dựa trên dữ liệu thật đã thu thập

### Kiểm tra

- [ ] Người ngoài đọc `MODEL_CARD.md` hiểu được mô hình mà không cần hỏi thêm Lợi

---

# 10.4. 🎨 QUYẾN – TUẦN 7

## Task D7.1 – UI cấu hình ngưỡng cảnh báo

### Việc cần làm

- [x] Form nhập `pm25_threshold`, `aqi_threshold` theo từng node
- [x] Gọi `POST /api/alerts/config` khi lưu

### Kiểm tra

- [x] Đổi ngưỡng trên UI, load lại trang vẫn giữ đúng giá trị đã lưu

---

## Task D7.2 – Thông báo khi vượt ngưỡng

### Việc cần làm

- [x] Hiển thị banner/toast khi AQI/PM2.5 hiện tại vượt ngưỡng đã cấu hình
- [x] Không spam thông báo liên tục (chỉ hiện khi trạng thái thay đổi)

### Kiểm tra

- [x] Hạ ngưỡng test → banner cảnh báo xuất hiện đúng, không lặp lại nhiều lần không cần thiết

---

# 10.5. ✅ CHECKPOINT CUỐI TUẦN 7

## Đạt
- [ ] Đã kiểm tra & xử lý độ trôi cảm biến (nếu có)

## Bình
- [x] Cấu hình ngưỡng đọc/ghi DB thật
- [x] Alert event được tạo đúng khi vượt ngưỡng

## Lợi
- [ ] Có mô hình v2, đã so sánh và chọn mô hình chính thức
- [x] Model Card hoàn chỉnh với số liệu thật

## Quyến
- [x] UI cấu hình ngưỡng hoạt động đầy đủ
- [x] Thông báo cảnh báo hiển thị đúng lúc

```text
week7-done
```

---

# 11. TUẦN 8 – KIỂM THỬ TÍCH HỢP TOÀN HỆ THỐNG (Quyến chủ trì)

## 🎯 Mục tiêu tuần

```text
IoT → Backend → AI → Dashboard
```
chạy thông suốt, không còn lỗi chặn (blocker) trước khi bước vào tuần hoàn thiện.

---

# 11.1. 🎨 QUYẾN – TUẦN 8 (chủ trì tích hợp)

## Task D8.1 – Viết test case end-to-end

### File

```text
tests/e2e_checklist.md   (mới tạo)
```

### Việc cần làm

- [x] Liệt kê kịch bản: node mất mạng → phục hồi → dữ liệu đủ trên dashboard
- [x] Liệt kê kịch bản: AQI vượt ngưỡng → cảnh báo hiển thị đúng
- [x] Liệt kê kịch bản: chưa có dự báo → dashboard không lỗi

### Kiểm tra

- [x] Mỗi kịch bản có bước thực hiện rõ ràng và kết quả mong đợi *(bảng kiểm thử trong báo cáo, mục 4.3.9)*

---

## Task D8.2 – Tổng hợp bug tracker

### Việc cần làm

- [ ] Tạo bảng theo dõi lỗi (GitHub Issues hoặc bảng trong repo)
- [ ] Phân loại mức độ: Blocker / Major / Minor

### Kiểm tra

- [ ] Mọi lỗi phát hiện trong tuần đều được ghi nhận, có người phụ trách

---

# 11.2. 📡 ĐẠT – TUẦN 8

## Task A8.1 – Fix lỗi phần cứng phát sinh

### Việc cần làm

- [ ] Xử lý các lỗi được Quyến ghi nhận liên quan tới node/firmware

### Kiểm tra

- [ ] Lỗi được đánh dấu "Resolved" kèm mô tả cách khắc phục

---

## Task A8.2 – Xác nhận buffer offline khi test mất mạng thật

### Việc cần làm

- [x] Phối hợp với Quyến chạy lại kịch bản mất mạng trong test case D8.1

### Kiểm tra

- [x] Kết quả khớp với "kết quả mong đợi" đã viết ở Task D8.1 *(31/10: giữ 14 bản ghi, gửi bù đủ và đúng thời điểm)*

---

# 11.3. 🖥️ BÌNH – TUẦN 8

## Task B8.1 – Fix lỗi backend phát hiện khi test tích hợp

### Việc cần làm

- [ ] Xử lý các lỗi API/DB được ghi nhận trong bug tracker

### Kiểm tra

- [ ] Lỗi được đánh dấu "Resolved", có ghi chú nguyên nhân

---

## Task B8.2 – Kiểm tra khả năng chịu tải cơ bản

### Việc cần làm

- [ ] Giả lập nhiều node gửi dữ liệu đồng thời (script publish MQTT song song)
- [ ] Theo dõi CPU/RAM của backend khi tải tăng

### Kiểm tra

- [ ] Backend không crash với số node giả lập gấp 3–5 lần thực tế hiện có

---

# 11.4. 🤖 LỢI – TUẦN 8

## Task C8.1 – Fix lỗi pipeline dữ liệu

### Việc cần làm

- [x] Xử lý các trường hợp dữ liệu thiếu/lệch định dạng được phát hiện khi test tích hợp

### Kiểm tra

- [x] Pipeline không crash khi API trả về dữ liệu rỗng hoặc thiếu cột

---

## Task C8.2 – Đảm bảo `predict.py` ổn định

### Việc cần làm

- [x] Thêm xử lý khi dữ liệu không đủ `WINDOW_SIZE` (đã có `TODO`, hoàn thiện thật)
- [x] Thêm log rõ ràng khi bỏ qua một lần chạy dự báo

### Kiểm tra

- [x] Chạy với node vừa mới bật (ít dữ liệu) không làm sập service

---

# 11.5. ✅ CHECKPOINT CUỐI TUẦN 8

## Cả nhóm
- [ ] Toàn bộ test case trong `tests/e2e_checklist.md` đạt kết quả mong đợi
- [ ] Không còn bug mức "Blocker" trong bug tracker
- [ ] Demo thử toàn hệ thống trước nhóm thành công 1 lần trọn vẹn

```text
week8-done
```

---

# 12. TUẦN 9 – HOÀN THIỆN & TỐI ƯU

## 🎯 Mục tiêu tuần

- [ ] Mỗi khối được dọn code, viết tài liệu đầy đủ
- [ ] Regression test toàn bộ tính năng đã làm từ Tuần 1–8

---

# 12.1. 📡 ĐẠT – TUẦN 9

## Task A9.1 – Hoàn thiện tài liệu & minh chứng

### Việc cần làm

- [x] Hoàn thiện `iot/README.md`
- [ ] Chụp ảnh/quay video node hoạt động thực tế

### Kiểm tra

- [ ] Ảnh/video đủ rõ để đưa vào báo cáo và slide

---

## Task A9.2 – Dọn code firmware

### Việc cần làm

- [x] Xoá code test/debug không cần thiết
- [x] Viết comment rõ ràng cho từng hàm chính

### Kiểm tra

- [ ] Người khác đọc code hiểu được luồng chạy mà không cần hỏi thêm

---

# 12.2. 🖥️ BÌNH – TUẦN 9

## Task B9.1 – Tối ưu & logging

### File

```text
backend/app/main.py
backend/app/mqtt_subscriber.py
```

### Việc cần làm

- [ ] Thêm logging đầy đủ cho các luồng chính (nhận MQTT, ghi DB, lỗi API)
- [ ] Kiểm tra và xử lý các điểm có thể tối ưu tốc độ truy vấn

### Kiểm tra

- [ ] Log đủ để debug một sự cố mà không cần thêm print tạm thời

---

## Task B9.2 – Hoàn chỉnh tài liệu API

### Việc cần làm

- [ ] Rà soát toàn bộ docstring/mô tả trong FastAPI để Swagger UI (`/docs`) rõ ràng
- [ ] Xuất tài liệu API (ảnh chụp hoặc export) đưa vào báo cáo

### Kiểm tra

- [ ] Người ngoài nhóm đọc `/docs` hiểu và gọi thử được API mà không cần hỏi Bình

---

# 12.3. 🤖 LỢI – TUẦN 9

## Task C9.1 – Hoàn thiện Model Card & biểu đồ

### File

```text
ai/MODEL_CARD.md
```

### Việc cần làm

- [x] Vẽ biểu đồ so sánh thực tế vs dự báo trên tập test (matplotlib)
- [x] Chèn biểu đồ vào Model Card hoặc thư mục báo cáo *(báo cáo mục 4.3.6 và 4.3.8; `ai/results/co2_run_2026-11-20/`)*

### Kiểm tra

- [x] Biểu đồ thể hiện rõ xu hướng, có chú thích trục và đơn vị

---

## Task C9.2 – Dọn code AI

### Việc cần làm

- [x] Xoá code thử nghiệm không dùng tới trong `ai/*.py` *(đã xoá `ai/src/experiments/` và mô hình đơn biến cũ `ai/data/lstm_model.keras`)*
- [ ] Thống nhất docstring ngắn gọn cho từng hàm

### Kiểm tra

- [ ] Toàn bộ script trong `ai/` chạy lại từ đầu (fetch → preprocess → train → predict) không lỗi

---

# 12.4. 🎨 QUYẾN – TUẦN 9

## Task D9.1 – Responsive & UI polish

### File

```text
frontend/src/App.jsx
```

### Việc cần làm

- [ ] Kiểm tra hiển thị trên kích thước màn hình di động
- [ ] Tinh chỉnh khoảng cách, màu sắc, cỡ chữ cho nhất quán

### Kiểm tra

- [ ] Không có phần tử bị tràn/che khuất trên màn hình nhỏ (< 400px)

---

## Task D9.2 – Regression test toàn bộ tính năng

### Việc cần làm

- [ ] Chạy lại toàn bộ test case trong `tests/e2e_checklist.md`
- [ ] Kiểm tra các tính năng cũ (Tuần 1–7) vẫn hoạt động sau các thay đổi mới

### Kiểm tra

- [ ] Không có tính năng cũ nào bị hỏng do thay đổi ở Tuần 8–9 (không regression)

---

# 12.5. ✅ CHECKPOINT CUỐI TUẦN 9

## Đạt
- [ ] Tài liệu + minh chứng thực tế đầy đủ
- [x] Code firmware sạch, có comment

## Bình
- [ ] Logging đầy đủ, tài liệu API rõ ràng

## Lợi
- [x] Model Card hoàn chỉnh với biểu đồ minh hoạ
- [ ] Code AI sạch, chạy lại toàn pipeline không lỗi

## Quyến
- [ ] Giao diện responsive tốt
- [ ] Regression test không phát hiện lỗi mới

```text
week9-done
```

---

# 13. TUẦN 10 – BÁO CÁO & BẢO VỆ ĐỒ ÁN

## 🎯 Mục tiêu tuần

```text
Báo cáo hoàn chỉnh
  ↓
Slide hoàn chỉnh
  ↓
Demo chạy trơn tru
  ↓
Tập dượt bảo vệ
```

---

# 13.1. 🤝 CẢ NHÓM – TUẦN 10

## Task 10.1 – Hoàn thiện báo cáo & slide

### Việc cần làm

- [ ] Rà soát lại `PHAN_TICH_DU_AN_PBL4.docx` với số liệu thật đã có (thay các mục "minh hoạ" bằng số liệu thực nếu có)
- [ ] Cập nhật `pbl4.pptx` nếu có thay đổi lớn so với thiết kế ban đầu
- [x] Mỗi người viết phần mình phụ trách, 1 người tổng hợp cuối cùng (đề xuất: Quyến)

### Kiểm tra

- [ ] Không còn phần "TODO"/"..." chưa điền trong báo cáo
- [x] Số liệu trong báo cáo khớp với số liệu thật đo được (không copy nguyên số liệu minh hoạ ban đầu)

---

## Task 10.2 – Quay video / chụp ảnh demo

### Việc cần làm

- [ ] Quay video hệ thống chạy thực tế: node đo → dashboard cập nhật → cảnh báo khi vượt ngưỡng
- [ ] Chụp ảnh lắp đặt thực tế của node

### Kiểm tra

- [ ] Video đủ rõ, có thể dùng làm minh chứng khi bảo vệ nếu demo trực tiếp gặp sự cố

---

## Task 10.3 – Tập dượt bảo vệ

### Việc cần làm

- [ ] Phân chia phần trình bày: đặt vấn đề, kiến trúc, demo, kết quả, định hướng
- [ ] Tập dượt hỏi-đáp chéo giữa các thành viên (mỗi người phải trả lời được cả phần không phải của mình ở mức tổng quan)

### Kiểm tra

- [ ] Mỗi thành viên trả lời được câu hỏi tổng quan về khối của người khác
- [ ] Tổng thời gian trình bày đúng với thời lượng cho phép của học phần

---

# 13.2. ✅ CHECKPOINT CUỐI TUẦN 10 — FINAL

- [x] Báo cáo Word hoàn chỉnh
- [ ] Slide hoàn chỉnh
- [ ] Video/ảnh demo hệ thống thật
- [ ] Toàn bộ code đã merge vào `main`, tag `release-candidate`
- [ ] Cả 4 người đã tập dượt ít nhất 1 lần trước ngày bảo vệ

```text
week10-done / release-candidate
```

---

# 14. MA TRẬN KIỂM TRA THEO TUẦN

## Tuần 1

| Test | Người | Pass condition |
|---|---|---|
| Data contract | Cả nhóm | Cả 4 người hiểu giống nhau |
| Docker services | Bình | 3 container "healthy" |
| Board Wi-Fi | Đạt | In đúng IP qua Serial |
| Mock data | Lợi | CSV đủ cột, không âm bất hợp lý |
| Frontend chạy | Quyến | "Hello PBL4" hiển thị đúng |

## Tuần 2

| Test | Người | Pass condition |
|---|---|---|
| Đọc cảm biến | Đạt | Giá trị trong dải hợp lý |
| MQTT pub/sub | Bình | Message khớp contract |
| Preprocess mock | Lợi | Không còn NaN sau xử lý |
| Layout | Quyến | Không vỡ khi resize |

## Tuần 3

| Test | Người | Pass condition |
|---|---|---|
| Publish liên tục | Đạt | Gửi = Nhận trong 30 phút |
| GET /api/readings | Bình | Trả đúng dữ liệu đã ghi |
| Sliding window | Lợi | Shape X/y đúng công thức |
| Biểu đồ lịch sử | Quyến | Thứ tự thời gian đúng |

## Tuần 4

| Test | Người | Pass condition |
|---|---|---|
| Node độc lập 12h | Đạt | Không cần can thiệp |
| Buffer offline | Đạt | Gửi bù đúng thứ tự |
| readings/latest | Bình | Cập nhật đúng thời gian thực |
| Dữ liệu thật | Lợi | CSV liên tục, đã đánh giá chất lượng |
| Dashboard dữ liệu thật | Quyến | Không còn mock |

## Tuần 5

| Test | Người | Pass condition |
|---|---|---|
| Hiệu chuẩn | Đạt | Có log ≥ 3 mốc so sánh |
| WebSocket | Bình | 2 tab nhận đồng thời |
| LSTM v1 | Lợi | Loss giảm dần, có MAE/RMSE/MAPE |
| Realtime UI | Quyến | Tự cập nhật không cần refresh |

## Tuần 6

| Test | Người | Pass condition |
|---|---|---|
| Cảnh báo tại chỗ | Đạt | Thử bằng khói: đèn đổi màu + còi kêu đúng ngưỡng; nút tắt còi hoạt động |
| Đóng hộp + chạy độc lập | Đạt | ≥ 12 giờ, số đo PM2.5 và nhiệt độ không lệch bất thường |
| Forecast → DB | Bình | Số điểm khớp horizon_hours |
| predict.py | Lợi | Dùng mô hình 5 đặc trưng + scaler.pkl, chạy 24 lần không crash |
| Hiển thị dự báo | Quyến | Cập nhật đúng sau mỗi lần predict |

## Tuần 7

| Test | Người | Pass condition |
|---|---|---|
| Kiểm tra trôi cảm biến | Đạt | Có ghi chú mức trôi |
| alerts/config | Bình | Cập nhật DB đúng |
| Alert event | Bình | Tạo đúng khi vượt ngưỡng |
| CNN-LSTM v2 | Lợi | Có bảng so sánh với v1 |
| UI ngưỡng cảnh báo | Quyến | Lưu & load đúng |

## Tuần 8

| Test | Người | Pass condition |
|---|---|---|
| E2E mất mạng | Đạt + Quyến | Khớp kết quả mong đợi |
| Chịu tải | Bình | Không crash khi tải x3–x5 |
| Dữ liệu thiếu/lệch | Lợi | Pipeline không crash |
| Bug tracker | Quyến | Không còn Blocker |

## Tuần 9

| Test | Người | Pass condition |
|---|---|---|
| Regression | Quyến | Tính năng cũ không hỏng |
| Responsive | Quyến | Không tràn ở màn hình nhỏ |
| Pipeline AI đầy đủ | Lợi | fetch→preprocess→train→predict không lỗi |
| API docs | Bình | Gọi thử được không cần hỏi thêm |

## Tuần 10

| Test | Người | Pass condition |
|---|---|---|
| Báo cáo | Cả nhóm | Không còn "..."/TODO |
| Demo thật | Cả nhóm | Video/ảnh rõ ràng |
| Bảo vệ thử | Cả nhóm | Trả lời được câu hỏi chéo |

---

# 15. BỘ TEST CASE CHÍNH

| ID | Test | Pass condition |
|---|---|---|
| T01 | Đọc cảm biến | Giá trị trong dải vật lý hợp lý |
| T02 | Payload JSON | Đúng 100% data contract |
| T03 | MQTT publish/subscribe | Message không thất thoát |
| T04 | Buffer offline | Gửi bù đúng thứ tự, không mất dữ liệu |
| T05 | Ghi InfluxDB | Record ghi đúng, đọc lại khớp |
| T06 | GET /api/readings | Trả đúng theo device_id/from/to/limit |
| T07 | GET /api/readings/latest | Cập nhật đúng theo thời gian thực |
| T08 | WebSocket /ws/live | Nhiều client nhận đồng thời |
| T09 | POST /api/forecasts | Tạo đúng forecast_run + forecast_points |
| T10 | GET /api/forecasts/latest | Trả đúng dự báo mới nhất |
| T11 | Sliding window | Shape X/y đúng công thức |
| T12 | Huấn luyện mô hình | Loss giảm dần, không NaN |
| T13 | Đánh giá mô hình | MAE/RMSE/MAPE tốt hơn baseline |
| T14 | predict.py | Chạy định kỳ không crash |
| T15 | Alert config | Đọc/ghi đúng theo device_id |
| T16 | Alert event | Tạo đúng khi vượt ngưỡng, không tạo khi trong ngưỡng |
| T17 | Dashboard hiển thị dữ liệu thật | Không còn mock, không lỗi khi rỗng |
| T18 | Dashboard hiển thị dự báo | Đồng bộ với dữ liệu backend |
| T19 | Chịu tải nhiều node | Không crash khi tải tăng x3–x5 |
| T20 | Regression toàn hệ thống | Tính năng cũ không bị hỏng bởi thay đổi mới |

---

# 16. CHECKLIST ĐÚNG/SAI TRƯỚC KHI MERGE

## 📡 Đạt

### Phải trả lời được
- [ ] Task này ảnh hưởng đến dữ liệu gửi đi như thế nào?
- [ ] Payload có còn đúng data contract không?
- [ ] Test nào chứng minh cảm biến đọc đúng?

### Không merge nếu
- [ ] Đổi field JSON mà chưa thông báo cả nhóm
- [ ] Chưa test thực tế trên board, chỉ test lý thuyết
- [ ] Không có cơ chế xử lý khi cảm biến trả về lỗi/NaN

## 🖥️ Bình

### Phải trả lời được
- [ ] Endpoint này input/output là gì, có khớp `schemas.py` không?
- [ ] Dữ liệu ghi vào DB nào (InfluxDB hay PostgreSQL), vì sao?
- [ ] Test nào xác nhận endpoint hoạt động đúng?

### Không merge nếu
- [ ] Chưa cập nhật `schemas.py` khi đổi cấu trúc dữ liệu
- [ ] API không xử lý trường hợp dữ liệu rỗng/lỗi
- [ ] Chưa test qua `/docs` hoặc Postman

## 🤖 Lợi

### Phải trả lời được
- [ ] Input/Output của hàm là gì, đơn vị nào?
- [ ] MAE/RMSE/MAPE hiện tại là bao nhiêu, có tốt hơn baseline không?
- [ ] Mô hình có bị overfit không (so sánh loss train/val)?

### Không merge nếu
- [ ] Chưa đánh giá trên tập test độc lập
- [ ] Hard-code đường dẫn dữ liệu cá nhân (không dùng biến môi trường)
- [ ] Không lưu lại được mô hình để dùng cho `predict.py`

## 🎨 Quyến

### Phải trả lời được
- [ ] Component này lấy dữ liệu từ API nào?
- [ ] Xử lý ra sao khi API lỗi/rỗng?
- [ ] Test case nào đã chạy qua cho tính năng này?

### Không merge nếu
- [ ] Chưa test trên màn hình nhỏ (mobile)
- [ ] Còn dữ liệu mock cứng trong code (khi đã có API thật)
- [ ] Gây lỗi console khi API trả về rỗng/lỗi

---

# 17. QUY TRÌNH COMMIT / REVIEW

## Đầu tuần

```text
pull develop
  ↓
checkout feature/<module>
  ↓
đọc lại data contract & API đã chốt
```

## Trong tuần

```text
code
  ↓
test/chạy thử
  ↓
commit nhỏ, rõ ràng
```

## Giữa tuần

```text
Đạt ↔ Bình review chéo (IoT–Backend)
Lợi ↔ Quyến review chéo (AI–Web)
```

## Cuối tuần

```text
chạy lại toàn bộ test liên quan
  ↓
tích hợp thử với module liền kề
  ↓
merge vào develop
  ↓
tag weekN-done
```

### Commit convention

```text
feat(iot): add mqtt publish with local buffer
feat(backend): add /api/readings endpoint
fix(ai): correct sliding window horizon calculation
test(web): add e2e checklist for alert banner
docs(iot): update wiring diagram
refactor(backend): move influx query into helper
```

---

# 18. KHÔNG MERGE KHI

- [ ] Code chưa chạy thử thực tế (chỉ đọc bằng mắt)
- [ ] Đổi data contract nhưng chưa cập nhật tài liệu & thông báo cả nhóm
- [ ] Chưa có test/kiểm tra tương ứng với task
- [ ] Hard-code thông tin cá nhân (Wi-Fi, IP, API key) vào code chung
- [ ] Có file trùng chức năng (duplicate) giữa các module
- [ ] Không giải thích được vì sao kết quả test là đúng

---

# 19. FINAL DEFINITION OF DONE

- [ ] Node cảm biến đo & gửi dữ liệu ổn định theo data contract
- [ ] Có cơ chế đệm/gửi bù khi mất kết nối
- [ ] MQTT broker + Backend nhận, xử lý, ghi DB ổn định
- [ ] REST API đầy đủ: readings, readings/latest, forecasts, alerts/config
- [ ] WebSocket đẩy dữ liệu realtime
- [ ] Mô hình AI huấn luyện xong, có đánh giá MAE/RMSE/MAPE rõ ràng, tốt hơn baseline
- [ ] `predict.py` chạy định kỳ, tự động cập nhật dự báo
- [ ] Dashboard hiển thị đầy đủ: dữ liệu thật, lịch sử, dự báo, cảnh báo
- [ ] Cấu hình ngưỡng cảnh báo hoạt động đúng
- [ ] Đã kiểm thử end-to-end, không còn bug Blocker
- [ ] Tài liệu đầy đủ: `README.md`, `iot/README.md`, `MODEL_CARD.md`, tài liệu API
- [ ] Báo cáo Word + Slide hoàn chỉnh, không còn placeholder
- [ ] Video/ảnh minh chứng hệ thống chạy thực tế
- [ ] Toàn bộ code merge vào `main`, gắn tag `release-candidate`

---

# 20. ROADMAP NGẮN GỌN

```text
TUẦN 1
Cả nhóm → Data contract + khung repo
        ↓
Môi trường mỗi người sẵn sàng

TUẦN 2
Đạt → Đọc cảm biến riêng lẻ
Bình → MQTT/DB chạy được
Lợi → Preprocess trên mock
Quyến → Layout + mock API
        ↓
Hạ tầng cơ bản chạy

TUẦN 3
Đạt → Publish MQTT hoàn chỉnh
Bình → GET /api/readings
Lợi → fetch_data + sliding window
Quyến → Biểu đồ lịch sử
        ↓
Module lõi hoàn chỉnh

TUẦN 4
Đạt → Node độc lập + buffer offline
Bình → readings/latest
Lợi → Dữ liệu thật đầu tiên
Quyến → Dashboard dữ liệu thật
        ↓
End-to-end cơ bản chạy

TUẦN 5
Đạt → Hiệu chuẩn cảm biến
Bình → WebSocket + khung forecasts
Lợi → LSTM v1 + đánh giá
Quyến → Realtime UI
        ↓
API đầy đủ + Model v1

TUẦN 6
Đạt → Cảnh báo đèn + còi, đóng hộp node, chạy độc lập 12h
Bình → Forecast lưu DB
Lợi → predict.py dùng mô hình 5 đặc trưng + scaler, tự động
Quyến → Hiển thị dự báo AI
        ↓
AI tích hợp vào hệ thống

TUẦN 7
Đạt → Kiểm tra trôi cảm biến
Bình → Alert config + alert event
Lợi → CNN-LSTM v2
Quyến → UI cảnh báo
        ↓
Tính năng cảnh báo hoàn chỉnh

TUẦN 8
Quyến chủ trì → Test E2E toàn hệ thống
Cả nhóm → Fix bug Blocker
        ↓
Hệ thống ổn định

TUẦN 9
Cả nhóm → Dọn code, hoàn thiện tài liệu, regression test
        ↓
Sẵn sàng viết báo cáo

TUẦN 10
Cả nhóm → Báo cáo + Slide + Demo + Tập dượt
        ↓
BẢO VỆ ĐỒ ÁN
```

---

# 21. SIGN-OFF HÀNG TUẦN

| Tuần | Đạt | Bình | Lợi | Quyến | Tích hợp | Tag |
|---|---|---|---|---|---|---|
| Tuần 1 | [ ] | [ ] | [ ] | [ ] | [ ] | `week1-done` |
| Tuần 2 | [ ] | [ ] | [ ] | [ ] | [ ] | `week2-done` |
| Tuần 3 | [ ] | [ ] | [ ] | [ ] | [ ] | `week3-done` |
| Tuần 4 | [ ] | [ ] | [ ] | [ ] | [ ] | `week4-done` |
| Tuần 5 | [ ] | [ ] | [ ] | [ ] | [ ] | `week5-done` |
| Tuần 6 | [ ] | [ ] | [ ] | [ ] | [ ] | `week6-done` |
| Tuần 7 | [ ] | [ ] | [ ] | [ ] | [ ] | `week7-done` |
| Tuần 8 | [ ] | [ ] | [ ] | [ ] | [ ] | `week8-done` |
| Tuần 9 | [ ] | [ ] | [ ] | [ ] | [ ] | `week9-done` |
| Tuần 10 | [ ] | [ ] | [ ] | [ ] | [ ] | `release-candidate` |

---

# END
