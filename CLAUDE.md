# PiggySense - Quy tắc kiến trúc

Web app quản lý tài chính cá nhân và phân tích chi tiêu, giao diện **tiếng Việt**.
Quy ước làm việc chung cho mọi agent:

@AGENTS.md

## 1. Cấu trúc repo

| Thư mục | Vai trò (tên trong đề bài) |
|---|---|
| `server/` | Backend (`backend/`) - FastAPI **monolith dạng module** |
| `client/` | Frontend (`frontend/`) - React + Vite (JavaScript/JSX) |

```
server/
  app/core/       config, database session, security/JWT, clock, errors
  app/models/     SQLAlchemy 2.0 models
  app/schemas/    Pydantic v2 request/response
  app/services/   nghiệp vụ: accounting, safe_to_spend, budgets, recurring_bills, analytics,
                  leak_detector, statement_parser, statement_import, gemini, quick_log,
                  ai_coach, ...
  app/api/v1/     REST endpoints (mỏng, chỉ gọi service)
  alembic/        migrations
  scripts/seed.py danh mục mặc định + dữ liệu demo
  tests/          pytest trên PostgreSQL thật
client/
  src/app/          main.jsx, App.jsx, layout/, routes.js, pages/, styles/
  src/features/     auth, dashboard, mascot, insights, transactions, statement-import,
                    wallets, categories, budgets, recurring-bills
  src/shared/       api/, components/ (ui/ = shadcn), hooks/, stores/, constants/
  src/utils/        hàm thuần (format.js, cn.js)
  src/assets/       thư mục ảnh duy nhất: logo, ảnh gốc icon, piggy-ref.png (ảnh gốc mascot)
                    và 3 sprite piggy-{happy,worried,crying}.png; code import qua `@/assets/...`
  public/           chỉ có favicon.png, apple-touch-icon.png (index.html trỏ thẳng tới)
server/docker-compose.yml   postgres, api (chỉ backend)
samples/            sao kê mẫu (dữ liệu hư cấu)
```

**Tuyệt đối không tách microservice.** Một ứng dụng FastAPI, chia module theo thư mục.
Điều hướng frontend dùng hash router tự viết (`src/shared/hooks/useRoute.js`). Đoạn đầu của địa
chỉ chọn trang; trang có thể dùng đoạn sau cho trạng thái của riêng nó (tab của trang Kế hoạch:
`/ke-hoach/hoa-don`).

**Quy tắc frontend** (ESLint kiểm tra phần import):

- Phụ thuộc một chiều `app → features → shared → utils`.
- Feature không import `app/` hay feature khác; cần ghép nhiều feature thì làm ở `app/pages/`
  hoặc `app/layout/`. Trong cùng feature dùng đường dẫn tương đối (`../api`, `./TransactionForm`).
- Mỗi feature: `components/`, `api.js` (hook đọc dữ liệu và hàm gọi API; component không gọi
  `http` trực tiếp), thêm `store.js` / `constants.js` khi cần. Không tạo file barrel `index.js`
  (làm hỏng lazy load của Recharts và Three.js).
- Thứ từ 2 feature trở lên cùng dùng mới đưa vào `shared/`.
- `pages/` giữ mỏng: chỉ ghép component của feature.

## 2. Tech stack

- Backend: Python 3.11+, FastAPI, Uvicorn, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic v2,
  `pandas` + `openpyxl` (sao kê CSV/Excel), `google-genai` (Gemini).
- Frontend: React, Vite, Tailwind CSS v4, shadcn/ui (`components.json`, `tsx: false`),
  Lucide, Zustand, TanStack Query, Axios, Recharts, Three.js qua `@react-three/fiber` + `drei`.
- **Hỏi trước** khi thêm bất kỳ dependency trả phí nào ngoài PostgreSQL và Gemini API.

## 3. Quy tắc tiền và kế toán (bắt buộc)

1. **Không bao giờ dùng `Float` cho tiền.** PostgreSQL `NUMERIC(15,2)`, Python `Decimal`.
   JSON trả tiền dạng chuỗi.
2. **ACID:** mọi tạo/sửa/xóa giao dịch và chuyển ví chạy trong một transaction
   (`with db.begin():`). Bất biến:
   `current_balance = initial_balance + tổng tác động của các giao dịch`.
3. Chỉ `services/accounting.py` được ghi giao dịch. `current_balance` không bao giờ nhận từ client.
4. Khóa dòng theo thứ tự cố định: dòng giao dịch/hóa đơn trước, rồi ví theo `id` tăng dần
   (`SELECT ... FOR UPDATE`).
5. Session dùng `autobegin=False`: mọi truy vấn phải nằm trong `with db.begin():`.
   Hàm public của service tự mở transaction; hàm ghi chú "Caller holds the transaction" thì không.
6. **Rào chắn AI:** LLM chỉ dùng để trích xuất văn bản/ảnh phi cấu trúc, phân loại và viết lời
   khuyên. Mọi phép cộng, trung bình, cập nhật số dư tính tất định bằng Python/PostgreSQL.
   Kết quả AI/CSV phải qua bước xem trước, người dùng xác nhận rồi mới lưu.

## 4. Mô hình dữ liệu

`users`, `wallets`, `categories`, `transactions`, `budgets`, `recurring_bills`.

- `categories.user_id = NULL` là danh mục mặc định của hệ thống (chỉ đọc). Chỉ giữ 7 mục (5 chi:
  Ăn uống, Đi lại, Hóa đơn & Tiện ích, Mua sắm, Chi phí khác; 2 thu: Lương, Thu nhập khác);
  còn lại người dùng tự tạo.
- `transactions.type`: `income | expense | transfer`. Transfer có `to_wallet_id`, không có
  `category_id`; thu/chi thì ngược lại. Ràng buộc này nằm cả ở Pydantic lẫn CHECK constraint.
- `transactions.recurring_bill_id` (bổ sung so với đề bài): hóa đơn được coi là **đã trả trong
  tháng** khi có khoản chi trong tháng đó trỏ tới nó.
- `transactions.raw_metadata` (JSONB): nguồn gốc từ AI/CSV, chỉ ghi lúc tạo.
- Đổi schema thì tạo migration Alembic mới, không sửa migration đã áp dụng.

## 5. Safe-to-Spend và tâm trạng mascot

```
safe_to_spend_today = (số dư thanh khoản - hóa đơn định kỳ chưa trả tháng này
                       - mục tiêu tiết kiệm tháng) / số ngày còn lại (tính cả hôm nay)
```

- Số dư thanh khoản = ví `cash`, `bank`, `e_wallet` (không gồm `credit`).
- `daily_baseline = max(thu nhập TB tháng - tổng hóa đơn đang bật - mục tiêu tiết kiệm, 0)
  / số ngày trong tháng`. Thu nhập TB lấy từ các tháng có thu nhập trong 3 tháng trọn gần nhất,
  nếu chưa có thì lấy tháng hiện tại. Baseline = 0 thì bỏ qua luật 30%.
- `mascot_mood`, xét theo thứ tự:
  - `crying`: có ngân sách > 100% **hoặc** safe-to-spend ≤ 0.
  - `worried`: có ngân sách từ 80% đến 100% **hoặc** safe-to-spend < 30% baseline.
  - `happy`: còn lại.
- "Hôm nay" luôn lấy qua `clock.today()` (múi giờ `APP_TIMEZONE`).

Mascot (`features/mascot/`): sprite pixel-art trên mặt phẳng 3D (`NearestFilter`, không làm mờ),
hiệu ứng là vật thể 3D thật. Không vẽ lại heo bằng khối voxel.

## 6. Lệnh thường dùng

Docker **chỉ chạy backend**; frontend không đóng container vì sẽ deploy riêng.
Backend (trong `server/`): `docker compose up -d --build --wait` chạy API (`127.0.0.1:8000`) và
PostgreSQL (`127.0.0.1:5433`). Phát triển: chỉ `docker compose up -d postgres` rồi chạy uvicorn.

```powershell
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m alembic revision --autogenerate -m "mo ta"
.\.venv\Scripts\python -m scripts.seed --reset
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Frontend (trong `client/`): `npm run dev`, `npm run lint`, `npm run build`.

## 7. Tiến độ

- [x] Step 1: quy tắc, scaffold, Docker Compose PostgreSQL
- [x] Step 2: Backend Phase 1 (models, migration, seed, ví, giao dịch ACID, ngân sách,
      hóa đơn định kỳ, Safe-to-Spend, auth JWT)
- [x] Step 3: Dashboard, KPI, biểu đồ Recharts, modal nhập nhanh, `PiggyMascot3D.jsx`
      (có nút xem thử 3 tâm trạng)
- [x] Step 4: `POST /api/v1/ai/quick-log`, `POST /api/v1/transactions/import-csv`,
      `GET /api/v1/analytics/leaks`, `GET /api/v1/ai/weekly-coach?tone=professional|roast`
