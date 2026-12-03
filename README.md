<h1 align="center">
  <img src="client/src/assets/piggysense_navbar_logo.png" alt="PiggySense" width="360">
</h1>

Ứng dụng web quản lý tài chính cá nhân bằng tiếng Việt: ghi thu chi, đặt ngân sách, theo dõi hóa
đơn và cho biết **hôm nay bạn có thể chi bao nhiêu** qua tâm trạng của chú heo đất.

## Tính năng

- **Chi an toàn hôm nay:** số tiền bạn có thể tiêu mà vẫn đủ trả hóa đơn và giữ được tiền tiết kiệm.
- **Heo đất 3D:** vui, lo lắng hoặc khóc tùy tình hình chi tiêu.
- **Quản lý ví:** tiền mặt, ngân hàng, ví điện tử, thẻ tín dụng; số dư tự cập nhật.
- **Giao dịch:** ghi thu, chi, chuyển tiền giữa các ví; lọc, sửa, xóa.
- **Nhập nhanh bằng AI:** gõ một câu hoặc chụp hóa đơn.
- **Nhập sao kê:** đọc file CSV hoặc Excel của ngân hàng, ví điện tử.
- **Ngân sách tháng:** đặt hạn mức cho từng danh mục chi.
- **Hóa đơn định kỳ:** nhắc hạn trả hằng tháng.
- **Phát hiện rò rỉ tài chính:** các khoản nhỏ lặp lại và phí đăng ký tốn bao nhiêu mỗi năm.
- **Huấn luyện viên chi tiêu:** nhận xét 7 ngày gần nhất, giọng chuyên nghiệp hoặc "khịa thực tế".
- **Biểu đồ:** chi theo danh mục và dòng tiền theo tháng, theo ngày.

## Công nghệ sử dụng

| Phần | Công nghệ |
|---|---|
| Giao diện (FE) | React 19, Vite 8, Tailwind CSS 4, shadcn/ui (Radix UI), Lucide, Zustand, TanStack Query, Axios, Recharts |
| Heo đất 3D | Three.js, React Three Fiber, Drei |
| Máy chủ (BE) | Python, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, Pydantic 2 |
| Cơ sở dữ liệu | PostgreSQL |
| Đăng nhập | JWT (PyJWT), bcrypt |
| Đọc sao kê | pandas, openpyxl |
| AI | Google Gemini (google-genai) |
| Công cụ | Docker, pytest, ESLint |
| Triển khai | Vercel (FE), Render (BE), Neon (PostgreSQL) |

## Hướng dẫn sử dụng

### Mở ứng dụng

Máy cần có Docker Desktop (đang mở) và Node.js 22 trở lên.

Lần đầu tiên, tạo file `.env` từ `.env.example` trong cả `server/` và `client/` rồi điền giá trị.

```powershell
# Cửa sổ 1: máy chủ
cd server
docker compose up -d --build --wait

# Cửa sổ 2: giao diện
cd client
npm install        # chỉ cần lần đầu
npm run dev
```

Mở <http://localhost:5173>. Khi không dùng nữa, chạy `docker compose down` trong `server/`.

### Đăng nhập

Bấm **Chưa có tài khoản? Đăng ký** để tạo tài khoản (mật khẩu tối thiểu 8 ký tự).

### Bắt đầu với tài khoản mới

1. Vào **Kế hoạch → Ví**, thêm các ví bạn đang dùng kèm số dư hiện có.
2. Đặt **mục tiêu tiết kiệm mỗi tháng** ở đầu trang Kế hoạch.
3. Thêm các khoản phải trả hằng tháng ở tab **Hóa đơn**.
4. Đặt hạn mức ở tab **Ngân sách**.
5. Ghi giao dịch hằng ngày bằng nút **Thêm giao dịch**.

### Tổng quan

- **Hôm nay bạn có thể chi an toàn** = (tiền mặt + ngân hàng + ví điện tử − hóa đơn chưa trả trong
  tháng − mục tiêu tiết kiệm) ÷ số ngày còn lại của tháng.
- **Heo khóc** khi có ngân sách bị vượt hoặc không còn tiền để chi an toàn. **Heo lo lắng** khi có
  ngân sách đã dùng từ 80% hoặc số tiền chi an toàn xuống thấp. Còn lại heo **vui**. Các nút **Xem
  thử** chỉ để xem hình, không đổi dữ liệu.
- **Hóa đơn chưa trả:** bấm **Đã trả** để ghi nhận.
- **Rò rỉ tài chính:** phân tích 90 ngày gần nhất.
- **Huấn luyện viên chi tiêu tuần:** chọn giọng nhận xét rồi bấm **Phân tích 7 ngày qua**.

Màu thông báo: **xanh lá** là ổn, **cam** là cần chú ý, **đỏ** là khẩn cấp hoặc lỗi.

### Giao dịch

- Bấm **Thêm giao dịch**, chọn Chi, Thu hoặc Chuyển ví, điền thông tin rồi **Lưu giao dịch**.
- Trang **Giao dịch** hiện 10 dòng mỗi trang, lọc được theo ngày, loại, ví và danh mục.
- Dùng biểu tượng bút chì để sửa, thùng rác để xóa. Số dư ví được tính lại ngay.

### Nhập nhanh AI

1. Bấm **Nhập nhanh AI**.
2. Gõ một câu như `trưa ăn bún bò 55k ví momo`, hoặc chọn **Ảnh hóa đơn**.
3. Bấm **Phân tích**, kiểm tra lại kết quả rồi **Xác nhận và lưu**.

Tính năng này cần `GEMINI_API_KEY` trong `server/.env`. Câu bạn gõ, ảnh hóa đơn cùng tên ví và danh
mục được gửi tới Google Gemini để đọc. Huấn luyện viên chi tiêu cũng gửi số liệu tổng hợp tới
Gemini; nếu không gọi được, ứng dụng hiện bản tóm tắt tự động.

### Nhập sao kê

1. Vào **Nhập sao kê**, chọn ví của sao kê và file `.csv` hoặc `.xlsx` (tối đa 5 MB, 1000 dòng).
   File cần có cột Ngày, Nội dung và Số tiền (hoặc Ghi nợ, Ghi có).
2. Bấm **Xem trước**. Ở bước này chưa có gì được lưu.
3. Kiểm tra từng dòng: chọn danh mục cho dòng có nhãn **Cần chọn danh mục**; dòng nghi trùng được
   bỏ chọn sẵn.
4. Bấm **Lưu … giao dịch**.

Muốn thử, dùng file [samples/sao-ke-mau.csv](samples/sao-ke-mau.csv) (dữ liệu hư cấu). Trước đó
tạo vài ví, ví dụ Vietcombank, MoMo và Tiền mặt, rồi chọn ví Vietcombank khi nhập.

### Kế hoạch

| Tab | Việc làm được |
|---|---|
| Ví | Thêm ví; bấm vào tên để đổi tên; xóa ví chưa có giao dịch hay hóa đơn |
| Ngân sách | Đặt, đổi hoặc xóa hạn mức của tháng này |
| Hóa đơn | Thêm hóa đơn, bấm **Trả** khi đã thanh toán, **Tắt** khi tạm ngưng. Hóa đơn quá hạn hoặc còn từ 3 ngày trở xuống hiện màu đỏ |
| Danh mục | Thêm danh mục riêng và chọn màu; xóa danh mục chưa được dùng |

### Danh mục

Có sẵn 7 danh mục: Ăn uống, Đi lại, Hóa đơn & Tiện ích, Mua sắm, Chi phí khác (chi) và Lương, Thu
nhập khác (thu). Bạn tự tạo thêm theo nhu cầu.

Mẹo: đặt đúng tên `Cà phê & Trà sữa`, `Đi chợ & Siêu thị`, `Đăng ký dịch vụ`, `Giải trí`, `Sức khỏe`
hoặc `Nhà ở` thì khi nhập sao kê ứng dụng sẽ tự gợi ý danh mục đó.
