# Node cảm biến: cảnh báo đèn + còi và đóng hộp

## 1. Linh kiện cần mua thêm

| Linh kiện | Số lượng | Ghi chú |
|---|---|---|
| LED 5 mm xanh, vàng, đỏ | 1 mỗi màu | Nên mua loại có đế gắn vỏ (đế LED 5 mm) cho đẹp |
| Điện trở 220 Ω | 3 | Cho 3 LED |
| Còi chủ động (active buzzer) 5V | 1 | Loại có 2 chân, cấp điện là kêu |
| Transistor NPN S8050 hoặc 2N2222 | 1 | Để ESP32 bật/tắt còi |
| Điện trở 1 kΩ | 1 | Nối vào chân B của transistor |
| Nút nhấn | 1 | Nút tắt còi, loại gắn vỏ (12 mm) |
| Hộp nhựa điện tử ABS khoảng 150×100×70 mm | 1 | Hoặc hộp lớn hơn nếu đế ESP32 dài |
| Board đục lỗ (PCB lỗ) hoặc breadboard mini 170 lỗ | 1 | Thay breadboard lớn |
| Dây đực–cái ngắn 10 cm, dây rút, keo nến, băng dính 2 mặt | | Gọn dây, cố định linh kiện |

## 2. Sơ đồ nối phần cảnh báo

| Linh kiện | Nối | Vào ESP32 |
|---|---|---|
| LED xanh | Chân dài (+) → điện trở 220 Ω | GPIO18; chân ngắn (−) vào GND |
| LED vàng | Chân dài (+) → điện trở 220 Ω | GPIO19; chân ngắn vào GND |
| LED đỏ | Chân dài (+) → điện trở 220 Ω | GPIO23; chân ngắn vào GND |
| Transistor S8050 (mặt phẳng hướng về mình: E – B – C) | B → điện trở 1 kΩ | GPIO27 |
| | E | GND |
| | C | Chân (−) của còi |
| Còi | Chân (+) (chân dài, có dấu +) | 5V / VIN |
| Nút nhấn | Một chân | GPIO13 |
| | Chân còn lại | GND |

Không nối còi thẳng vào GPIO: còi ăn dòng lớn hơn mức chân ESP32 chịu được.
Thứ tự chân của 2N2222 có thể khác S8050, xem lại sơ đồ in trên bao bì hoặc tra datasheet.

Các chân đang dùng, **không** dùng lại: GPIO16/17 (PMS5003), 4 (DHT11), 21/22 (LCD), 25/26 (cảm biến CO2).

## 3. Cách hoạt động (firmware hiện tại)

Đèn, còi và LCD dùng **cùng một số AQI** với Dashboard: AQI của bản ghi vừa gửi lên server (30 giây/lần),
tính giống hệt `backend/app/aqi.py` (US EPA 2024).

| AQI bản ghi gửi đi | Đèn | Còi (kêu / nghỉ) | LCD dòng 1 |
|---|---|---|---|
| ≤ 100 (Tốt, Trung bình) | Xanh | Im | `AQI:42 TOT`, `AQI:92 TB` |
| 101 – 150 (Kém) | Vàng | 0,6 s / 0,6 s, liên tục | `AQI:117 KEM` |
| 151 – 200 (Xấu) | Đỏ | 0,2 s / 0,2 s, liên tục | `AQI:161 XAU` |
| > 200 (Rất xấu trở lên) | Đỏ nháy | 0,1 s / 0,1 s, liên tục | `AQI:230 RAT XAU` |
| Cảm biến lỗi / đang khởi động | Vàng nháy | Im | `AQI:-- LOI` |

- AQI 100 / 150 / 200 ứng với PM2.5 35,4 / 55,4 / 125,4 µg/m³.
- Trễ 5 điểm AQI khi hạ mức (đang vàng thì AQI ≤ 95 mới về xanh), nên đèn không chớp qua lại quanh ngưỡng.
- **Nút tắt còi:** bấm 1 lần thì còi im (LCD hiện `IM`), đèn vẫn chạy. Còi tự kêu lại khi mức xấu thêm
  (vàng → đỏ) hoặc khi không khí đã về xanh rồi xấu trở lại.
- Chưa có giờ yên tĩnh ban đêm: còi kêu cả ban đêm nếu không khí xấu.
- LCD luân phiên 2 trang, mỗi trang 5 giây: trang AQI/PM2.5/nhiệt độ/độ ẩm và trang CO2/PM2.5/PM10.
- **Khi khởi động:** sáng cả 3 đèn và kêu 1 tiếng để tự kiểm tra.
- Cảnh báo chạy ngay trên node nên **vẫn hoạt động khi mất Wi-Fi hoặc server tắt**.

## 4. Đóng hộp cho giống một thiết bị

**Bố trí trong hộp**
- **Mặt nắp:** khoét ô chữ nhật cho LCD; khoan 3 lỗ 5 mm cho 3 đèn, 1 lỗ cho còi, 1 lỗ cho nút tắt còi.
- **Thành hộp:** khoét đúng chỗ **cửa hút và cửa xả của PMS5003**, áp sát cảm biến vào thành hộp, không để bị che. Đây là lỗi hay gặp nhất khi đóng hộp: PMS5003 bị bít thì đo sai.
- **Cảm biến CO2:** đặt sát lỗ thông gió, không bịt kín, để không khí trong phòng vào được buồng đo.
- **DHT11:** đặt sát lỗ thông gió ở thành hộp, xa ESP32 (ESP32 toả nhiệt làm nhiệt độ đo cao hơn thật). Tốt nhất khoan thêm vài lỗ thoáng quanh DHT11.
- **ESP32:** cố định đáy hộp bằng băng dính 2 mặt hoặc ốc; khoét lỗ cho cáp USB cấp nguồn.

**Đi dây**
- Bỏ breadboard lớn. Hàn lên board đục lỗ, hoặc dùng breadboard mini 170 lỗ dán đáy hộp.
- Dùng dây ngắn 10 cm, bó gọn bằng dây rút; GND và 5V đi chung một đường.
- Dán nhãn ngoài hộp, ví dụ "PBL4 · Node 01 · Giám sát không khí", và chú thích màu đèn cạnh 3 LED.

**Thứ tự làm**
1. Nối thử đèn, còi, nút trên breadboard; nạp firmware mới và kiểm tra (xem mục 5).
2. Đo, đánh dấu và khoét hộp.
3. Chuyển mạch vào hộp, đi dây gọn, cố định linh kiện.
4. Chạy lại toàn bộ: Serial báo publish thành công, Dashboard nhận số, đèn đúng màu.

## 5. Kiểm tra trước khi demo

1. **Khi cắm điện:** sáng cả 3 đèn và kêu 1 tiếng, sau đó đèn vàng nháy khoảng 30 giây trong lúc chờ cảm biến.
2. **Không khí bình thường:** đèn xanh, LCD hiện `TOT` hoặc `TB`; trang 2 hiện CO2 khoảng 400–600 ppm.
3. **Thử cảnh báo:** đưa que nhang (hoặc thổi khói) lại gần cửa hút PMS5003. Khi AQI vượt 100 (trong vòng 30 giây, ở lần gửi kế tiếp) đèn chuyển vàng, còi kêu; vượt 150 thì đỏ; Serial in `Báo cáo: AQI ... đèn VANG/DO`; Dashboard đổi màu AQI cùng lúc.
4. **Bấm nút:** LCD hiện `IM`, còi không kêu nữa; thổi khói thêm cho mức xấu hơn thì còi kêu lại.
5. **Thở nhẹ vào cảm biến CO2:** trang CO2 trên LCD tăng lên hơn 1.000 ppm rồi giảm dần.
6. **Tắt Wi-Fi:** đèn và còi vẫn chạy bình thường; bật lại Wi-Fi thì node tự kết nối lại và gửi bù dữ liệu.
7. **Chụp ảnh và quay video** node trong hộp lúc đèn đỏ và còi kêu, để đưa vào báo cáo.
