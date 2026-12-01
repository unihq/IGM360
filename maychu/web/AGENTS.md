# AGENTS.md – maychu/web

## 1. Vai thư mục

Đường gọi HTTP của máy chủ (`api.py`, tiền tố `/api`) và giao diện tĩnh (`giaodien`, có tệp AGENTS.md riêng).

## 2. Đọc gì trước

- `api.py`: phần bảo vệ ở đầu tệp (lệnh không phải GET phải có đầu báo `X-IGM360`), `can_dang_nhap`, các mô hình đầu vào, cách trả lỗi `HTTPException`.
- `maychu/khoidong.py`: lớp chặn ở chế độ an toàn, đầu báo bảo mật gắn vào câu trả lời (`dau_bao_ve`).

## 3. Luật bắt buộc

- Mọi đường gọi cần đăng nhập dùng `Depends(can_dang_nhap)`; chỉ vài đường công khai đã chốt (sức khỏe, trang về của đăng nhập Drive, trang link chia sẻ `/s/{mã}` – F09; tải / xem tệp AI tạo của trang đó `/s/{mã}/tep/{k}`, `/s/{mã}/xem/{k}` – QĐ731 T6-04).
- Trang link chia sẻ `/s/{mã}` (0.11.0 P15, QĐ439, F09): đặt ở `maychu/khoidong.py` ngoài `/api`, miễn đăng nhập, chỉ đọc; máy chủ dựng HTML 0 script; CSP `sandbox allow-downloads` riêng (T6-04: chỉ thêm cờ tải xuống, KHÔNG allow-scripts / allow-popups – "Xem" mở thẻ hiện tại; tệp xem dùng CSP_XEM_TRANG / CSP_XEM_SVG như A37; `k` chỉ là số thứ tự tệp, không nhận đường / mã tin) (đường nằm trong `DUONG_DAU_RIENG`, lớp `dau_bao_ve` không đè), `X-Robots-Tag: noindex`, máy tìm kiếm / máy AI → 403; chế độ an toàn vẫn chặn (không thêm `/s` vào đường mở).
- Mã phiên ở cookie HttpOnly, SameSite=Strict, Secure.
- Đường ghi (POST) yêu cầu đầu báo của giao diện; không thêm đường ghi bằng GET. Ngoại lệ duy nhất: `GET /s/{mã}` ghi bằng GET đúng 01 việc – đếm lượt xem vào H18 `luotxem_json` (`{tong, khach, cuoi, ngay, gan_day}`, băm HMAC muối HKDF, 0 IP gốc; CDA N-C6-4 + đính chính mục 21); đếm SAU khi dựng trang, lỗi bộ đếm chỉ ghi nhật ký – trang không bao giờ 500 vì đếm (CDA mục 22).
- Luồng sự kiện (N0): `GET /api/trochuyen/luot/{id}/sukien` chỉ đọc, `text/event-stream`, `Cache-Control: no-cache`; không thêm lớp nén cho đường này.
- Thao tác thay đổi ghi F04 (ai, lúc, việc gì) qua `ghi_f04`.
- Câu lỗi trả về là chữ người dùng thấy: tiếng Việt có dấu, xưng hô viết mẫu `{Gọi}` / `{gọi}` / `{Xưng}` / `{xưng}` thay theo hồ sơ người đăng nhập – mặc định "bạn / tôi", chỉ đổi khi người dùng đổi cách xưng hô (QĐ598 + Bổ sung, thay QĐ219, QĐ220): ghép bằng `hoso.ghep_xungho` ĐÚNG tại chỗ sinh câu cố định, hồ sơ của người đang gọi; nội dung tin, tên cuộc, thân tệp quy tắc / kỹ năng không qua hàm này, đúng từ điển thuật ngữ (tài liệu nội bộ, hỏi người giữ; QĐ135, QĐ136); không lộ khóa, đường dẫn, chi tiết kỹ thuật.
- Số trong câu trả về theo cách hiện số của giao diện (chấm ngăn nghìn, phẩy thập phân, bỏ số 0 thừa, đơn vị sau số).
- Không trả bản mã khóa, mật khẩu, mã dài hạn trong câu trả lời.

## 4. Được chứa / không được chứa

- Được: đường gọi, mô hình đầu vào.
- Không: logic nghiệp vụ dài (đặt ở `hethong`, `dulieu`), khóa, địa chỉ máy chủ.

## 5. Quyết định đã chốt – không tự đảo

- QĐ88 (màn Đăng nhập), QĐ90 (bảo mật đăng nhập).
- QĐ218 dòng 37: chế độ an toàn chỉ mở được Cập nhật.
- QĐ266: `api.py` không nằm trong danh sách chặn tự gộp; giữ bộ bài kiểm đăng nhập, tài khoản, két khóa.

## 6. Kiểm trước bàn giao

- Bài kiểm đường gọi (đăng nhập, két khóa, cập nhật, thông số) đạt.

## 7. Người giữ

CTO viết; CDA soát đường ghi dữ liệu.
