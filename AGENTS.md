# Quy ước làm việc (mọi agent đều phải tuân theo)

Dự án: **PiggySense**. Quy tắc kiến trúc và nghiệp vụ nằm trong [CLAUDE.md](CLAUDE.md).

## Bảo mật và cấu hình

- Mọi URL bảo mật, key, mật khẩu đều để trong file `.env`; không viết cứng vào mã nguồn.
- Mỗi `.env` có một `.env.example` đi kèm, **chỉ khai báo key, không điền value**.
  Thêm biến mới thì cập nhật `.env.example` và chú thích ý nghĩa biến ngay trong file đó.
- Không commit `.env`; không in giá trị bí mật ra log hay khung chat.

## Tài liệu

- `README.md` **chỉ gồm tính năng, công nghệ sử dụng (cả FE và BE) và hướng dẫn sử dụng**, đầu file
  là logo của web. Không đưa cấu trúc code, bảng biến môi trường, danh sách API, kiểm thử hay ghi
  chú kỹ thuật khác vào README.
- Tính năng, công nghệ hoặc cách dùng thay đổi thì cập nhật README.
- Dự án không có tài khoản demo hay dữ liệu mẫu; không tự thêm lại. Người dùng tự đăng ký.

## Docker

- Nếu dùng Docker, đặt tên theo dự án: project `piggysense`, container/volume/network có tiền tố
  `piggysense-`.
- Docker **chỉ chạy backend** (API và PostgreSQL). Frontend chạy và deploy riêng, không đóng
  container.

## Cấu trúc

- Backend nằm ở `server/`, frontend nằm ở `client/` (đã chốt, thay cho `backend/` và
  `frontend/` trong đề bài).
- Code frontend (`client/src/`) chia theo `app / features / shared / utils`. Phụ thuộc một chiều
  `app → features → shared → utils`; feature không import feature khác.
- Ảnh được code sử dụng chỉ để trong **một** thư mục `client/src/assets/` (`client/public/` chỉ
  chứa favicon và icon của tab).
- Mascot heo đất dùng sprite pixel-art cắt từ `piggy-ref.png` đặt trong cảnh 3D, không dựng lại
  bằng khối voxel.

## Giao diện

- **Popup, không dùng hộp thoại của trình duyệt:** xác nhận (xóa, trả hóa đơn) và báo lỗi nhập form
  hiện popup giữa màn hình (`confirmPopup` / `alertPopup` trong
  `client/src/shared/stores/popupStore.js`). Không dùng `window.confirm`, `alert`, `prompt` hay
  bong bóng kiểm tra form mặc định.
- **Màu thông báo:** xanh lá là ổn, cam là thông báo cần chú ý, đỏ là khẩn cấp hoặc lỗi; khai báo
  tại `client/src/shared/constants/levels.js`, luôn kèm biểu tượng hoặc chữ. Hóa đơn chưa trả
  chuyển đỏ khi quá hạn hoặc còn từ 3 ngày trở xuống.
- **Chọn màu:** chỉ cho chọn 12 màu cơ bản (đỏ, cam, vàng, xanh dương, xanh lá, tím, hồng, nâu,
  trắng, đen, xám, be); không dùng bảng chọn màu của hệ thống.
- **Bảng giao dịch:** tối đa 10 giao dịch mỗi trang.
- **Menu trên điện thoại:** hiện đủ mọi mục, không bắt người dùng vuốt ngang mới thấy.

## Danh mục mẫu

- Chỉ giữ 7 danh mục có sẵn: Ăn uống, Đi lại, Hóa đơn & Tiện ích, Mua sắm, Chi phí khác (chi) và
  Lương, Thu nhập khác (thu). Còn lại người dùng tự tạo; không tự thêm danh mục mặc định mới.

## Trao đổi

- Nếu trong lúc trò chuyện có thay đổi (yêu cầu, quy ước, quyết định mới), hãy **hỏi người dùng
  có cần cập nhật `AGENTS.md` không**.
- Hỏi trước khi thêm dependency trả phí ngoài PostgreSQL và Gemini API.

## Trước khi báo hoàn thành

- Backend: chạy `pytest` trong `server/`.
- Frontend: chạy `npm run lint` và `npm run build` trong `client/`.
