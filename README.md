# PiggySense 🐷

Web app quản lý tài chính cá nhân và phân tích chi tiêu (giao diện tiếng Việt): theo dõi ví,
giao dịch, ngân sách, hóa đơn định kỳ, tính số tiền **an toàn để chi hôm nay** và phản ánh qua
tâm trạng của chú heo đất 3D.

- Backend: FastAPI (monolith dạng module) + PostgreSQL, trong [server/](server/)
- Frontend: React + Vite + Tailwind CSS, trong [client/](client/)
- Quy tắc kiến trúc: [CLAUDE.md](CLAUDE.md) · Quy ước làm việc: [AGENTS.md](AGENTS.md)

## Tính năng

| Trang | Nội dung |
|---|---|
| Tổng quan | Lời chào theo tên gọi, Safe-to-Spend, heo đất pixel-art trong cảnh 3D với 3 tâm trạng (có nút xem thử), KPI, biểu đồ danh mục và dòng tiền, rò rỉ chi tiêu và hóa đơn chưa trả đặt cạnh nhau, AI coach (giọng chuyên nghiệp hoặc "cà khịa") |
| Giao dịch | Xem (10 giao dịch mỗi trang), lọc, thêm, sửa, xóa thu / chi / chuyển ví |
| Nhập sao kê | Đọc file CSV/XLSX, làm sạch nội dung, gợi ý danh mục, đánh dấu chuyển nội bộ và dòng trùng, xem trước rồi mới lưu |
| Kế hoạch | Mục tiêu tiết kiệm ở trên; bên dưới là 4 tab Ví, Ngân sách tháng, Hóa đơn định kỳ, Danh mục (chọn màu từ 12 màu cơ bản). Địa chỉ nhớ tab đang mở, ví dụ `#/ke-hoach/hoa-don` |
| Nhập nhanh AI | Gõ câu như "trưa ăn bún bò 55k ví momo" hoặc chụp hóa đơn, xem trước và lưu bằng 1 chạm |

**Danh mục mẫu** chỉ có 7: Ăn uống, Đi lại, Hóa đơn & Tiện ích, Mua sắm, Chi phí khác (chi) và
Lương, Thu nhập khác (thu); còn lại người dùng tự tạo. Một số tự động hóa nhận diện theo tên: nếu
tạo danh mục đúng tên như `Cà phê & Trà sữa`, `Đi chợ & Siêu thị`, `Đăng ký dịch vụ`, `Giải trí`,
`Sức khỏe` hay `Nhà ở` thì nhập sao kê sẽ tự gợi ý, và phân tích rò rỉ hiểu đó là loại chi nào.

**Popup:** xác nhận (xóa, trả hóa đơn) và báo lỗi nhập form đều là popup giữa màn hình, không dùng
hộp thoại của trình duyệt. Trong code gọi `confirmPopup` / `alertPopup` từ
`client/src/shared/stores/popupStore.js`; không dùng `window.confirm` / `alert`.

**Điện thoại:** dưới 1024px, menu nằm ở hàng riêng và chia đều nên luôn thấy đủ 4 mục.

**Màu thông báo** (khai báo một chỗ tại `client/src/shared/constants/levels.js`): xanh lá là ổn,
cam là cần chú ý, đỏ là khẩn cấp hoặc lỗi. Hóa đơn chưa trả chuyển sang đỏ khi quá hạn hoặc còn
từ 3 ngày trở xuống.

## Chạy ứng dụng

Backend chạy trong Docker, frontend chạy riêng bằng Vite (hai phần sẽ được deploy tách nhau).
Cần Docker Desktop, Node.js 22+, và đã điền `server/.env` (xem [Biến môi trường](#biến-môi-trường)).

### 1. Backend (trong `server/`)

```powershell
cd server
docker compose up -d --build --wait
```

| Địa chỉ | Nội dung | Container |
|---|---|---|
| <http://127.0.0.1:8000/docs> | API, Swagger UI (bấm **Authorize**, `username` là email) | `piggysense-api` |
| `127.0.0.1:5433` | PostgreSQL | `piggysense-postgres` |

- Khi khởi động, API tự chạy migration và seed (danh mục tiếng Việt, tài khoản demo).
- Sửa code backend thì chạy lại lệnh trên để build lại image.
- Dừng: `docker compose down` (dữ liệu giữ trong volume `piggysense-pgdata`; thêm `-v` sẽ **xóa
  dữ liệu**).
- Các lệnh `docker compose` đều chạy trong `server/`.
- Làm mới dữ liệu demo theo ngày hiện tại (xóa và tạo lại dữ liệu của tài khoản demo):
  `docker compose exec api python -m scripts.seed --reset`.

### 2. Frontend

```powershell
cd client
copy .env.example .env                 # chỉ lần đầu, đặt VITE_API_URL=http://127.0.0.1:8000
npm install                            # lần đầu hoặc khi đổi package.json
npm run dev                            # http://localhost:5173
```

Đăng nhập bằng `DEMO_USER_EMAIL` / `DEMO_USER_PASSWORD` trong `server/.env`, hoặc đăng ký mới.

### Phát triển backend (tự nạp lại khi sửa code)

Cần thêm Python 3.11+. Chỉ chạy database trong Docker; container API phải dừng vì cùng dùng cổng
8000.

```powershell
cd server
docker compose stop api
docker compose up -d postgres

copy .env.example .env                 # chỉ lần đầu, rồi điền giá trị
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m scripts.seed
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

## Cấu trúc frontend (`client/src/`)

| Thư mục | Chứa gì |
|---|---|
| `app/` | Khởi động (`main.jsx`), `App.jsx`, `layout/`, `routes.js`, `pages/` (chỉ ghép các feature), `styles/` |
| `features/<tên>/` | Mỗi nghiệp vụ một thư mục: `components/`, `api.js`, và `store.js` / `constants.js` nếu cần |
| `shared/` | Dùng chung giữa các feature: `api/`, `components/` (kèm `ui/` của shadcn), `hooks/`, `stores/`, `constants/` |
| `utils/` | Hàm thuần: định dạng tiền, ngày, `cn` |
| `assets/` | Ảnh được import trong code |

Các feature: `auth`, `dashboard`, `mascot`, `insights`, `transactions`, `statement-import`,
`wallets`, `categories`, `budgets`, `recurring-bills`.

Phụ thuộc đi một chiều `app → features → shared → utils`. Feature không import feature khác (ghép
chúng ở `app/`); trong cùng một feature dùng đường dẫn tương đối. `npm run lint` báo lỗi nếu vi
phạm.

## Deploy tách backend và frontend

- Backend: build image từ [server/Dockerfile](server/Dockerfile), cấp biến môi trường như bảng dưới
  và một PostgreSQL. `CORS_ORIGINS` phải chứa đúng domain của frontend. Trên môi trường thật nên bỏ
  trống `DEMO_USER_EMAIL` / `DEMO_USER_PASSWORD` để không tạo tài khoản demo.
- Frontend: đặt `VITE_API_URL` là URL backend rồi `npm run build`, đưa thư mục `client/dist` lên
  hosting tĩnh. Đổi URL thì phải build lại.

## Biến môi trường

`server/.env` (sao chép từ `server/.env.example`)

| Biến | Ý nghĩa | Gợi ý khi chạy local |
|---|---|---|
| `GEMINI_API_KEY` | Key Gemini cho nhập nhanh AI và AI coach | lấy ở Google AI Studio |
| `GEMINI_MODELS` | Tùy chọn: danh sách model dự phòng, cách nhau bằng dấu phẩy | bỏ trống để dùng mặc định |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Dùng chung cho Docker Compose và backend | tự đặt |
| `POSTGRES_HOST` | Địa chỉ database khi chạy backend ngoài Docker | `127.0.0.1` (đừng dùng `localhost` trên Windows, dễ bị treo vì IPv6) |
| `POSTGRES_PORT` | Cổng database mở ra máy | `5433` (tránh đụng PostgreSQL khác) |
| `JWT_SECRET` | Khóa ký token, tối thiểu 32 ký tự | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JWT_EXPIRE_MINUTES` | Thời hạn đăng nhập | `1440` |
| `CORS_ORIGINS` | Origin của frontend, cách nhau bằng dấu phẩy | `http://localhost:5173,http://127.0.0.1:5173` |
| `APP_TIMEZONE` | Múi giờ để xác định "hôm nay" | `Asia/Ho_Chi_Minh` |
| `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD` | Tài khoản do seed tạo (mật khẩu tối thiểu 8 ký tự) | tự đặt |

`client/.env`

| Biến | Ý nghĩa | Gợi ý |
|---|---|---|
| `VITE_API_URL` | URL backend, không kèm `/api/v1` | `http://127.0.0.1:8000` |

## AI và quyền riêng tư

- Nhập nhanh gửi câu bạn gõ hoặc ảnh hóa đơn, kèm tên ví và danh mục, đến Google Gemini.
- AI coach gửi số liệu đã tổng hợp theo tuần để viết lời khuyên. Nếu Gemini lỗi, app hiện nhận xét
  dựng sẵn từ số liệu.
- Nhập sao kê và phát hiện rò rỉ chạy hoàn toàn trên máy chủ của bạn, không gọi AI.
- AI không tự lưu và không tự tính tiền: mọi kết quả phải được xem trước và xác nhận.

## API (tiền tố `/api/v1`)

| Endpoint | Chức năng |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `GET/PATCH /auth/me` | Tài khoản, mục tiêu tiết kiệm |
| `GET /dashboard/summary` | KPI, `safe_to_spend_today`, ngân sách, `mascot_mood` và lý do |
| `GET/POST /wallets`, `PATCH/DELETE /wallets/{id}` | Ví |
| `GET/POST /categories`, `PATCH/DELETE /categories/{id}` | Danh mục |
| `GET/POST /transactions`, `GET/PATCH/DELETE /transactions/{id}` | Thu, chi, chuyển ví |
| `POST /transactions/batch` | Lưu nhiều giao dịch trong một transaction (tách hóa đơn) |
| `POST /transactions/import-csv` | Xem trước sao kê CSV/XLSX (`file`, `wallet_id`), chưa ghi dữ liệu |
| `POST /transactions/import-csv/commit` | Lưu các dòng đã xác nhận, chống nhập trùng |
| `GET/POST /budgets`, `PATCH/DELETE /budgets/{id}` | Ngân sách tháng |
| `GET/POST /recurring-bills`, `PATCH/DELETE /recurring-bills/{id}`, `POST /recurring-bills/{id}/pay` | Hóa đơn định kỳ |
| `GET /analytics/category-breakdown`, `GET /analytics/cashflow` | Dữ liệu biểu đồ |
| `GET /analytics/leaks` | Khoản nhỏ lặp lại, thuê bao, `projected_yearly_cost` |
| `POST /ai/quick-log` | Trích xuất giao dịch từ câu tiếng Việt (`text`) hoặc ảnh (`image`) |
| `GET /ai/weekly-coach?tone=professional\|roast` | Nhận xét chi tiêu 7 ngày |

`GET /health` (không tiền tố) kiểm tra server và database.

File sao kê để thử: [samples/sao-ke-mau.csv](samples/sao-ke-mau.csv) (dữ liệu hư cấu, chọn ví
Vietcombank khi nhập).

## Kiểm thử

```powershell
cd server
docker compose up -d postgres
.\.venv\Scripts\python -m pytest
cd ..\client
npm run lint
npm run build
```

Test backend tự tạo database `<POSTGRES_DB>_test`, chỉ xóa dữ liệu trong đó và không gọi Gemini
thật.

## Cách tính Safe-to-Spend

`(tiền mặt + ngân hàng + ví điện tử - hóa đơn chưa trả tháng này - mục tiêu tiết kiệm) / số ngày
còn lại`. Chi tiết `daily_baseline` và luật tâm trạng heo: xem mục 5 trong [CLAUDE.md](CLAUDE.md).

## Mascot heo đất

- Ba sprite nền trong suốt `piggy-happy.png`, `piggy-worried.png`, `piggy-crying.png` trong
  `client/src/assets/`, cắt từ ảnh gốc `piggy-ref.png` (xóa nền trắng bằng loang từ mép ảnh,
  dọn viền JPEG và khoảng trống giữa mạng nhện).
- [PiggyMascot3D.jsx](client/src/features/mascot/components/PiggyMascot3D.jsx) đặt sprite trên mặt
  phẳng nổi, nghiêng theo con trỏ; hiệu ứng 3D (xu, tia sáng, mồ hôi, nước mắt) nằm trong
  `particles.jsx`. Người bật "giảm chuyển động" sẽ thấy cảnh đứng yên.
- Đổi ảnh sprite thì phải đo lại tâm thân heo (`ANCHORS`) trong
  [sprites.js](client/src/features/mascot/sprites.js).

## Logo

Ảnh gốc nằm trong `client/src/assets/`: `piggysense_navbar_logo.png` (thanh điều hướng, trang đăng
nhập) và `piggy_bank_app_icon.png` (nguồn để tạo `client/public/favicon.png` và
`apple-touch-icon.png`). Đổi icon thì cần tạo lại hai file trong `public/`.

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| "Chưa kết nối được máy chủ" | Mở Docker Desktop, chạy `docker compose up -d --wait` trong `server/`, kiểm tra <http://127.0.0.1:8000/health> |
| Docker Desktop chỉ có `postgres` | Chạy lệnh trong `server/` kèm `--build` |
| Trang `localhost:5173` không mở được | Chạy `npm run dev` trong `client/` (frontend không nằm trong Docker) |
| Cổng 8000 đã bị chiếm khi chạy uvicorn | `docker compose stop api` (trong `server/`) |
| Tính năng AI báo lỗi | Kiểm tra `GEMINI_API_KEY`, rồi `docker compose up -d` trong `server/` để nạp lại |
