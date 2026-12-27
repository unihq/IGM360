"""Thông số P01 (thiết kế Phần 2; nhãn theo bản vẽ đợt 1, QĐ88).

Sửa = thêm 01 dòng mới có ngày áp dụng, đóng `hieuluc_den` của dòng đang dùng; không xóa dòng cũ.
Thông số trống: không chặn lưu, phần mềm làm cách an toàn nhất (nhật ký mục 5.57 D câu 05).
"""
import json
import re
from decimal import Decimal
from datetime import date, datetime
from pathlib import Path

from maychu.dulieu import muigio
from maychu.dulieu import aibam, ketnoi, maso

NHOM = ("Tài chính", "Máy chủ, sao lưu", "AI", "Báo cáo, dữ liệu")   # QĐ139; QĐ586: "Máy chủ, sao lưu" (nhóm Bộ não ẩn ở 0.10.0 – L16)

# ten, nhóm, nhãn, kiểu, đơn vị, mặc định, lựa chọn {giá trị: chữ}, câu khi trống
DANHMUC = [
    ("phuongphap_giaxuat", 0, "Cách tính giá xuất kho", "chu", "", "binhquan_giaquyen",
     {"binhquan_giaquyen": "Bình quân gia quyền"}, ""),
    ("thue_quangcao_khautru", 0, "Khấu trừ thuế trên tiền nạp quảng cáo", "codong", "", "0", {"1": "Có", "0": "Không"}, ""),
    ("loai_gia_tygia", 0, "Loại tỷ giá dùng để quy đổi", "chu", "", "mua_chuyenkhoan",
     {"mua_chuyenkhoan": "Mua chuyển khoản", "ban": "Bán"}, ""),
    # 0.12.6 SOLA-TYGIA (QĐ877 M7-12; phiếu tác động 25 mục 14.4 dòng 3): giá lệch quá ngưỡng so với giá gần nhất cùng
    # (cặp, loại) → Vietcombank không ghi, nhập tay hỏi lại; máy chủ đọc ngưỡng ở đây (tygia._nguong), không viết cứng
    ("nguong_lech_tygia", 0, "Ngưỡng lệch tỷ giá", "so", "%", "20", None, ""),
    ("cach_phanbo_chiphimua", 0, "Tiêu thức phân bổ", "chu", "", "theo_sochiec",
     {"theo_sochiec": "Theo số lượng", "theo_giatri": "Theo giá trị"}, ""),
    ("nguong_ocung", 1, "Báo khi ổ cứng máy chủ dùng quá", "so", "%", "70", None, ""),
    ("saoluu_drive", 1, "Sao lưu Google Drive", "codong", "", "0", {"0": "Tắt", "1": "Bật"}, ""),   # QĐ277, QĐ278 (Z21)
    ("nguong_cho_day_drive", 1, "Dữ liệu chờ đẩy lên Drive tối đa", "so", "GB", "5", None, ""),
    ("songay_giu_banghigoc_vps", 1, "Số ngày giữ bản ghi gốc trên máy chủ", "so", "ngày", None, None,
     "Đang giữ mãi, không tự xóa"),
    ("songay_baotruoc_khoa_hethan", 3, "Báo trước khi khóa kết nối hết hạn", "so", "ngày", "5", None, ""),
    # QĐ263, QĐ271 (Z20 dòng 1): công tắc "Tự nâng mỗi ngày" của khối Công cụ AI, mặc định bật; hiện ở màn Cập nhật,
    # không hiện ở ngăn Thông số (AN_O_THONGSO)
    ("tunang_congcu_ai", 2, "Tự nâng mỗi ngày", "codong", "", "1", {"0": "Tắt", "1": "Bật"}, ""),
    ("so_viec_ai_songsong", 2, "Số việc AI chạy cùng lúc", "so", "việc", "3", None, ""),
    ("phut_ket_viec_ai", 2, "Việc AI chạy quá bao lâu thì báo kẹt", "so", "phút", "30", None, ""),
    # QĐ627 (3), QĐ649: công tắc "Giữ dấu ảnh AI" ở ngăn Chung, mặc định bật; không hiện ở ngăn Thông số (AN_O_THONGSO)
    ("anh_ai_giu_dau_c2pa", 2, "Giữ dấu ảnh AI", "codong", "", "1", {"0": "Tắt", "1": "Bật"}, ""),
    # QĐ551, QĐ553 (4); CDA phiếu 06 mục 12: Tạm tắt thông báo tới khi tự mở lại – im mọi loại trừ mức "do"; ở bảng chuông
    ("chuong_tamtat", 2, "Tạm tắt thông báo", "codong", "", "0", {"0": "Tắt", "1": "Bật"}, ""),
    ("tyle_bao_hanmuc_tuan", 2, "Báo khi gói AI dùng quá hạn mức tuần", "so", "%", "80", None, ""),   # QĐ165, PTD-06 mục 10
    # 0.11.0 T8-07 PD63 (QĐ443 B, QĐ754; Bando 16s bảng 6 A): công tắc "Gợi ý câu tiếp theo" ở menu nút + của Trò chuyện;
    # CHƯA CÓ DÒNG = TẮT; chỉ đổi qua `dat_goiy` (CHI_DUONG_RIENG); không hiện ở ngăn Thông số (AN_O_THONGSO)
    ("goiy_cautiep", 2, "Gợi ý câu tiếp theo", "codong", "", "0", {"0": "Tắt", "1": "Bật"}, ""),
    # QĐ695 (anh "8000 (A)"): mức cảnh báo lõi bộ quy tắc chung "đặt ở Cài đặt › Thông số (đổi được)"; đọc ở
    # `quytac.muc_canh_bao()` → A10 `muc_canhbao`, bộ đếm màn 27, chuông (08). QĐ717 (anh "B. Chặn 50.000"): mức chặn phần
    # gửi AI của lõi, ngay dưới; trần cả tệp = 02 × mức chặn (CPO QD717-KC-CHOT, 0 dòng thêm). Nhãn: CHU_QUYTAC_TAM Q22, Q23
    # 0.11.0 T10-05 (QĐ429, QĐ432; Bando 16q; CDA PTD-23 mục 81): tên tệp ảnh riêng thay linh vật, rỗng = linh vật gốc;
    # nhãn nội bộ (AN_O_THONGSO); chỉ đổi qua `dat_linhvat_anh` (CHI_DUONG_RIENG); không khởi tạo dòng mặc định
    ("linhvat_anh", 2, "Ảnh linh vật", "chu", "", None, None, ""),
    # 0.11.0 T10-07 (QĐ428, QĐ454, QĐ546 (9), QĐ692; CDA PTD-23 mục 90.1 M1): menu linh vật JSON {phienban, rev, muc};
    # nhãn nội bộ (AN_O_THONGSO); chỉ đổi qua `menu_linhvat.luu` → `ghi_doc_sua` (CHI_DUONG_RIENG); không khởi tạo dòng
    ("menu_linhvat", 2, "Menu linh vật", "chu", "", None, None, ""),
    # 0.11.0 T10-10a (QĐ447, QĐ694 G01; CPO 06/12/2026 07:25 (1)): mã giọng đọc câu trả lời (`giong.doc.GIONG`), chưa có
    # dòng = Hoài My; nhãn nội bộ (AN_O_THONGSO); chỉ Chủ đổi qua `dat_giong_doc` (CHI_DUONG_RIENG); không khởi tạo dòng
    ("giong_doc", 2, "Giọng đọc", "chu", "", None, None, ""),
    # 0.11.0 T10-11a (QĐ693 (2), QĐ776; CPO 07/12/2026 T1011a-CHUTAT, T1011a-CHUTAT-2): Chủ bật / tắt "Gọi bằng giọng"
    # cho cả nguồn dùng chung (tắt → mọi người, kể cả Chủ), giá trị bat / tat, chưa có dòng = bat; nhãn nội bộ
    # (AN_O_THONGSO); đường đổi làm ở T10-12 (CHI_DUONG_RIENG); không khởi tạo dòng
    ("goi_giong_live", 2, "Gọi bằng giọng", "chu", "", None, None, ""),
    # 0.11.1 T10-12b (QĐ694 (1) G03; CPO TRA-KQ-GIONG-T1012b): mã giọng ChatGPT Live khi gọi (danh sách lấy từ app-server
    # `thread/realtime/listVoices`), chưa có dòng / trống = Mặc định của app-server (QĐ186); nhãn nội bộ (AN_O_THONGSO); chỉ Chủ
    # đổi qua `dat_giong_goi` (CHI_DUONG_RIENG); không khởi tạo dòng
    ("giong_goi", 2, "Giọng khi gọi", "chu", "", None, None, ""),
    # 0.11.1 T10-13 (QĐ546 (5), QĐ777; CDA phiếu 23 mục 133.3 D1): mức suy nghĩ theo loại việc, JSON {loại việc: mức}, loại việc
    # chưa đặt = mức mặc định của mô hình; nhãn nội bộ (AN_O_THONGSO); chỉ đổi qua `danhmuc_mohinh.dat_muc_lv` (CHI_DUONG_RIENG);
    # không khởi tạo dòng
    ("mucsuynghi_loaiviec", 2, "Mức suy nghĩ theo loại việc", "chu", "", None, None, ""),
    ("quytac_chung_muc_canhbao", 2, "Báo khi bộ quy tắc chung dài quá", "so", "ký tự", "8000", None, ""),
    ("quytac_chung_muc_chan", 2, "Không nhận bộ quy tắc chung dài quá", "so", "ký tự", "50000", None, ""),
    ("nguong_tien_ai_tuapdung", 2, "Ngưỡng tự duyệt", "so", "đ", None, None,
     "GĐ 1: AI chỉ đề xuất, mọi việc chờ {gọi} bấm."),
    ("tran_tien_thang_khoa_api", 2, "Hạn mức chi tháng", "so", "USD", None, None,
     "Không gọi AI bằng khóa API, chỉ dùng gói"),
    ("nhip_gui_baocao", 3, "Nhịp gửi báo cáo định kỳ", "chu", "", None, {"hangngay": "Mỗi ngày", "hangtuan": "Mỗi tuần"},
     "Không gửi báo cáo định kỳ, tin báo sự kiện vẫn gửi"),
    ("nhip_lay_dulieu", 3, "Nhịp lấy dữ liệu", "danhsach", "", None, None,
     "Không tự lấy, chỉ Lấy ngay ở mục Nguồn dữ liệu"),
    # QĐ636 (D-a, CDA PTD-20 mục 5): 01 múi giờ chung cho cả phần mềm (② ngày số liệu, ③ giờ hiện, lịch) + múi đối
    # soát với sàn. Đổi ở thẻ Chung qua đường riêng (chỉ Chủ, mật khẩu + mã 02 lớp) – không hiện ở ngăn Thông số.
    ("muigio", 1, "Múi giờ", "chu", "", "Asia/Ho_Chi_Minh", None, ""),   # nhãn nội bộ, không hiện ở màn nào (AN_O_THONGSO)
    ("muigio_doisoat", 1, "Múi giờ đối soát với sàn", "chu", "", "Asia/Ho_Chi_Minh", None, ""),
    # QĐ634 (B): tên miền riêng, trống = chỉ tên gốc (.env). Đổi ở thẻ Chung qua đường riêng `doi_tenmien` (chỉ Chủ,
    # mật khẩu + mã 02 lớp) – không hiện ở ngăn Thông số. Không có giá trị khởi tạo.
    ("tenmien_rieng", 1, "Tên miền riêng", "chu", "", None, None, ""),   # nhãn nội bộ (AN_O_THONGSO)
    # QĐ553 (5), QĐ665; CDA phiếu 06 mục 12.2, 13.3: khóa các loại thông báo đang tắt (phẩy ngăn), trống = bật hết; loại mới
    # thêm sau mặc định bật. Chỉ đổi qua `dat_loai_tat` – máy chủ từ chối 08 loại đỏ (luôn báo). Ở ngăn Thông báo.
    ("chuong_loai_tat", 2, "Loại thông báo đang tắt", "danhsach", "", None, None, ""),   # nhãn nội bộ (AN_O_THONGSO)
    # QĐ564; CDA phiếu 16 mục 9.33, phiếu 06 mục 13.3 (1): mức trần cửa sổ 05 giờ (token) – trống = so với đỉnh 60 ngày.
    # Ở ngăn Mức dùng, đổi qua `dat_tran_5gio`; không đếm vào "{n} thông số chưa đặt" (mục 13.3 (4)).
    ("mucdung_tran_5gio", 2, "Mức trần 05 giờ", "so", "token", None, None, ""),   # nhãn nội bộ (AN_O_THONGSO)
    # 0.11.0 P13 T3-01 (QĐ725; CPO C3a-TL (3)): Thông số N – ngân sách lịch sử chưa tóm gửi AI mỗi lượt, N = min(dòng này;
    # 15% × cửa sổ mô hình × 0,79). Ẩn khỏi màn (không chữ mới) – đọc ở `lichsu.n_thongso`.
    ("trochuyen_ngansach_lichsu", 2, "Ngân sách lịch sử trò chuyện", "so", "ký tự", "50000", None, ""),   # nhãn nội bộ (AN_O_THONGSO)
]
# Không sửa ở ngăn Thông số: giá xuất kho chưa cho đổi ở GĐ 1 (bản vẽ đợt 1); nhịp lấy đặt từng loại ở màn 11.
KHONG_SUA = {"phuongphap_giaxuat": "Chưa cho đổi ở GĐ 1", "nhip_lay_dulieu": "Đặt ở mục Nguồn dữ liệu",
             "nguong_tien_ai_tuapdung": "Từ GĐ 2"}
# Thông số của phần làm ở giai đoạn sau: hiện mờ, không tính vào số đã đặt / tổng (GĐ 1 AI chỉ đề xuất, thẻ duyệt
# gửi cho mọi việc chờ; luồng Giám đốc sản phẩm quyết 20:55 ngày 21/11/2026).
GIAIDOAN_SAU = {"nguong_tien_ai_tuapdung"}
THEO_TEN = {d[0]: d for d in DANHMUC}
# TẠM, trừ dòng ghi số QĐ – Q22…Q26 cột A, chờ anh (QĐ648) – CDO Danhsach_Chu_Tam_0110.md mục 1h (CPO QD717-CHU-NHAN); chép nguyên văn.
# Q22, Q23 = nhãn 02 dòng DANHMUC trên (đơn vị "ký tự"); Q24, Q25 dòng lỗi + cách sửa (`quytac.kiem_khuon`,
# `quytac.DocTaiLen`); Q26 dòng nhắc ở Thông số khi mức báo > mức không nhận (icon `triangle-alert`, không chặn lưu).
CHU_QUYTAC_TAM = {
    "Q22": "Báo khi bộ quy tắc chung dài quá",
    "Q23": "Không nhận bộ quy tắc chung dài quá",
    "Q24": "Thân · Phần gửi AI dài {so} ký tự, tối đa {toida}",          # QĐ1133
    "Q24_sua": "Tách mục dài sang phụ lục rồi tải lại. AI đọc phụ lục khi cần.",          # QĐ1091
    "Q25": "Cả tệp · Dài {so} ký tự, tối đa {toida}",
    "Q25_sua": "Rút {n} ký tự ở mục dài nhất: {mục} {số} ký tự.",
    # dừng đọc sớm (K-b, K-c2, K-c3 – chưa có số ký tự thật): CDO mục 1h Q24-SOM, Q25-SOM cột A (CPO CHU-DUNGSOM-NHAN)
    "Q24_som": "Thân · Phần gửi AI dài quá {toida} ký tự",          # QĐ1133
    "Q25_som": "Cả tệp · Dài quá {toida} ký tự",          # QĐ1133
    "Q25_som_sua": "Rút gọn mục Cách dùng, Lịch sử rồi tải lại. 02 mục này không gửi AI.",          # QĐ1091
    "Q26": "Mức báo ({canh} ký tự) đang lớn hơn mức không nhận ({chan} ký tự) nên sẽ không có cảnh báo trước khi tệp bị"
           " chặn. Nên đặt mức báo nhỏ hơn.",
}
# QĐ278 (Z21 dòng 1): thông số gạt công tắc, đổi có hiệu lực ngay trong ngày (không qua hộp "Sửa" chọn ngày áp dụng)
CONG_TAC = {"saoluu_drive", "tunang_congcu_ai", "anh_ai_giu_dau_c2pa", "chuong_tamtat"}   # + QĐ627 (3), QĐ551
AN_O_THONGSO = {"tunang_congcu_ai",   # công tắc đặt ở chỗ khác theo bản vẽ (Z20: khối Công cụ AI màn Cập nhật)
                "muigio", "muigio_doisoat",   # QĐ636: đặt ở thẻ Chung
                "tenmien_rieng",              # QĐ634: đặt ở thẻ Chung
                "anh_ai_giu_dau_c2pa",        # QĐ627 (3): đặt ở thẻ Chung
                "chuong_tamtat",              # QĐ551: nút ở đầu bảng chuông
                "chuong_loai_tat",            # QĐ553 (5): ngăn Thông báo
                "mucdung_tran_5gio",          # QĐ564: ngăn Mức dùng
                "trochuyen_ngansach_lichsu",  # P13 T3-01 (CPO C3a-TL (3)): ẩn khỏi màn
                "goiy_cautiep",               # T8-07 PD63: công tắc ở menu nút + (QĐ754), CDA 46.5
                "linhvat_anh",                # T10-05: Cài đặt › Linh vật (T10-06)
                "menu_linhvat",               # T10-07: Cài đặt › Linh vật, khối Menu linh vật (T10-09)
                "giong_doc",                  # T10-10a: Cài đặt › Giọng nói (T10-10b)
                "goi_giong_live",             # T10-11a: công tắc "Gọi bằng giọng" (T10-12)
                "giong_goi",                  # T10-12b: Cài đặt › Giọng nói, dòng Giọng khi gọi
                "mucsuynghi_loaiviec"}        # T10-13: màn Mô hình AI, cột Mức suy nghĩ (CDA 23 dòng 2496, D1)
GIAI_THICH = {"saoluu_drive": "Tắt khi đang phát triển. Khi dùng thật, bật và nối Drive."}   # QĐ278 Z21 dòng 1
# Chữ nút (i) cạnh tên thông số (QĐ877 M7-12)
NUT_I = {"nguong_lech_tygia": "Giá nhập tay lệch quá mức này so với giá gần nhất thì phần mềm hỏi lại trước khi lưu."}
# QĐ390 (phương án A, CDA 16g), SOAT-KH090 (a): cờ "Đăng nhập 02 lớp" là thông số hệ thống P01, không nằm trong DANHMUC
# (không hiện ở ngăn Thông số, không đếm vào số đã đặt). Chỉ đổi qua 02 đường riêng /api/2lop/tat, /api/2lop/bat và lệnh
# datlai, ghi bằng 01 hàm `ghi_co_2lop`; `dat()`, `gat()` (đường sửa chung, đường gạt chung) từ chối mọi tên trong tập này.
CO_2LOP = "dangnhap_2lop"
CHI_DUONG_RIENG = {CO_2LOP, "muigio", "muigio_doisoat",   # QĐ636: múi giờ chỉ đổi qua `doi_muigio`
                   "tenmien_rieng",                         # QĐ634: tên miền chỉ đổi qua `doi_tenmien`
                   "chuong_loai_tat", "mucdung_tran_5gio",  # 0.10.0: chỉ đổi qua `dat_loai_tat`, `dat_tran_5gio`
                   "goiy_cautiep",                          # T8-07 PD63: chỉ đổi qua `dat_goiy` (CDA 46.5)
                   "linhvat_anh",                           # T10-05: chỉ đổi qua `dat_linhvat_anh` (`linhvat.dat_anh`)
                   "menu_linhvat",                          # T10-07: chỉ đổi qua `ghi_doc_sua` (`menu_linhvat.luu`)
                   "giong_doc",                             # T10-10a: chỉ đổi qua `dat_giong_doc` (`giong.doc.dat`)                         # QĐ634: tên miền chỉ đổi qua `doi_tenmien`
                   "goi_giong_live",                        # T10-12b: chỉ đổi qua `dat_goi_live` (`giong.goi.dat_congtac`)
                   "giong_goi",                             # T10-12b: chỉ đổi qua `dat_giong_goi` (`giong.goi.dat_giong`)
                   "mucsuynghi_loaiviec"}                   # T10-13: chỉ đổi qua `ghi_doc_sua` (`danhmuc_mohinh.dat_muc_lv`)


def _hom_nay() -> str:
    return muigio.hom_nay()   # ② QĐ636


def khoi_tao(thumuc: Path | None = None) -> int:
    """Ghi giá trị mặc định cho thông số chưa có dòng nào (chạy lại không sao). Trả về số dòng thêm."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    them = 0
    try:
        cn.execute("BEGIN IMMEDIATE")
        for ten, _n, _nh, kieu, donvi, macdinh, _l, _t in DANHMUC:
            if macdinh is None or cn.execute("SELECT 1 FROM thongso WHERE ten = ? AND congty_id IS NULL", (ten,)).fetchone():
                continue
            cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                       " VALUES (?, ?, ?, ?, ?, ?, 'hethong', 'Giá trị khởi tạo theo thiết kế', ?)",
                       (maso.tao(), ten, macdinh, kieu, donvi, _hom_nay(), muigio.gio_luu()))
            them += 1
        cn.execute("COMMIT")
    except Exception:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return them


# Thông số hệ thống, không hiện ở màn Cài đặt (PTD-06 mục 10): mốc đọc chuông (QĐ165). 01 mốc cho cả hệ thống,
# chỉ đúng khi có 01 người dùng; có nhân viên thì thay bằng bảng "Đã đọc" (bước 2, GĐ 2).
MOC_DOC = "moc_doc_chuong"


def doc_moc_doc(thumuc: Path | None = None) -> str | None:
    """Thời điểm bấm "Đọc hết" gần nhất (giờ Việt Nam), chưa bấm lần nào thì None."""
    return doc_moc(thumuc)[0]


def doc_moc(thumuc: Path | None = None) -> tuple[str | None, str | None]:
    """(lúc bấm "Đọc hết", mã dòng P01 của lần bấm). Mã dòng là ULID – 10 ký tự đầu là mili giây lúc ghi: dùng phân xử tin
    tạo cùng giây với lúc bấm (QA lượt 04 (b); 0 lược đồ)."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        d = cn.execute("SELECT giatri, id FROM thongso WHERE ten = ? AND congty_id IS NULL AND hieuluc_den IS NULL"
                       " ORDER BY tao_luc DESC, rowid DESC LIMIT 1", (MOC_DOC,)).fetchone()
    finally:
        cn.close()
    return (d[0], d[1]) if d and d[0] else (None, None)


def dat_moc_doc(nguoi: str = "hethong", thumuc: Path | None = None, luc: datetime | None = None) -> str:
    """Bấm "Đọc hết": thêm 01 dòng P01 giá trị = lúc bấm, đóng `hieuluc_den` dòng đang dùng (thiết kế P01: không sửa
    dòng cũ). Không đổi trạng thái cảnh báo D03 (QĐ165)."""
    aibam.kiem(nguoi)
    bay = muigio.gio_luu(luc)
    ngay = muigio.ngay_cua(bay, thumuc)   # ② QĐ636 (CDA 5.5)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        cn.execute("UPDATE thongso SET hieuluc_den = ? WHERE ten = ? AND congty_id IS NULL AND hieuluc_den IS NULL",
                   (ngay, MOC_DOC))
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, 'chu', '', ?, ?, 'Bấm Đọc hết ở chuông', ?)",
                   (maso.tao(), MOC_DOC, bay, ngay, nguoi, bay))
        cn.execute("COMMIT")
    except Exception:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return bay


def _dong_dang_dung(cn, ten: str, ngay: str):
    return cn.execute("SELECT id, giatri, hieuluc_tu, nguoi_dat FROM thongso WHERE ten = ? AND congty_id IS NULL"
                      " AND hieuluc_tu <= ? AND (hieuluc_den IS NULL OR hieuluc_den > ?) ORDER BY hieuluc_tu DESC, tao_luc DESC, rowid DESC LIMIT 1",
                      (ten, ngay, ngay)).fetchone()


def doc_mot(ten: str, macdinh: str | None = None, thumuc: Path | None = None) -> str | None:
    """Giá trị đang áp dụng hôm nay của 01 thông số (trống thì trả `macdinh`)."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        d = _dong_dang_dung(cn, ten, _hom_nay())
    finally:
        cn.close()
    return d[1] if d and d[1] not in (None, "") else macdinh


def doc_sap(ten: str, macdinh: str | None = None, thumuc: Path | None = None) -> str | None:
    """Giá trị SẮP áp dụng (dòng hiệu lực xa nhất đã đặt, kể cả ngày mai trở đi; bỏ dòng đã hủy hieuluc_tu = hieuluc_den);
    chưa đặt ngày sau hôm nay thì = giá trị hôm nay. L-P8-2 (CPO SUALOI-P8-HOI-TL chọn A): Q26 báo ngay lúc đặt mức."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        d = cn.execute("SELECT giatri FROM thongso WHERE ten = ? AND congty_id IS NULL AND hieuluc_tu > ?"
                       " AND (hieuluc_den IS NULL OR hieuluc_den > hieuluc_tu) ORDER BY hieuluc_tu DESC, tao_luc DESC, rowid DESC"
                       " LIMIT 1", (ten, _hom_nay())).fetchone()
    finally:
        cn.close()
    return d[0] if d and d[0] not in (None, "") else doc_mot(ten, macdinh, thumuc)


def doc_het(thumuc: Path | None = None, xungho: dict | None = None) -> dict:
    from maychu.dulieu import hoso   # QĐ598: "khi_trong" là chữ cố định có mẫu; mặc định "bạn"
    ngay = _hom_nay()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        ds = []
        for ten, nhom, nhan, kieu, donvi, _m, lua, trong in (x for x in DANHMUC if x[0] not in AN_O_THONGSO):
            d = _dong_dang_dung(cn, ten, ngay)
            sap = cn.execute("SELECT giatri, hieuluc_tu FROM thongso WHERE ten = ? AND congty_id IS NULL AND hieuluc_tu > ?"
                             " ORDER BY hieuluc_tu LIMIT 1", (ten, ngay)).fetchone()
            gt = d[1] if d else None
            ds.append({"ten": ten, "nhom": NHOM[nhom], "nhan": nhan, "kieu": kieu, "donvi": donvi,
                       "giatri": gt, "giatri_chu": (lua or {}).get(gt, gt) if gt is not None else None,
                       "hieuluc_tu": d[2] if d else None, "nguoi_dat": d[3] if d else None,
                       "luachon": [{"giatri": k, "chu": v} for k, v in (lua or {}).items()],
                       "khi_trong": hoso.ghep_xungho(trong, xungho), "khong_sua": KHONG_SUA.get(ten),
                       "cong_tac": ten in CONG_TAC, "giai_thich": GIAI_THICH.get(ten), "nut_i": NUT_I.get(ten), "sap_ap_dung": {"giatri": sap[0], "tu": sap[1]} if sap else None})
    finally:
        cn.close()
    tinh = [x for x in ds if x["ten"] not in GIAIDOAN_SAU]
    return {"thongso": ds, "da_dat": sum(1 for x in tinh if x["giatri"] not in (None, "")), "tong": len(tinh)}


def lich_su(ten: str, thumuc: Path | None = None) -> list[dict]:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        dong = cn.execute("SELECT giatri, hieuluc_tu, hieuluc_den, nguoi_dat, ghichu FROM thongso WHERE ten = ?"
                          " AND congty_id IS NULL ORDER BY hieuluc_tu DESC, tao_luc DESC, rowid DESC", (ten,)).fetchall()
    finally:
        cn.close()
    return [dict(zip(("giatri", "hieuluc_tu", "hieuluc_den", "nguoi_dat", "ghichu"), d)) for d in dong]


# Thông số số có khoảng nhận riêng (số nguyên): ngoài khoảng thì không ghi, giữ giá trị cũ.
# nguong_lech_tygia 0,01–100, tối đa 02 chữ số lẻ, dấu chấm hoặc phẩy (QĐ878 thay số nguyên 1–100; > 0 vì ngưỡng 0 làm Vietcombank
# hằng ngày không ghi được giá mới – QĐ93, QĐ66 dòng 14; QĐ877 M7-12; phiếu tác động 25 mục 14.5)
KHOANG_SO = {"nguong_lech_tygia": (Decimal("0.01"), Decimal("100"))}
DANG_SO_LE = re.compile(r"[0-9]{1,3}([.,][0-9]{1,2})?")   # chỉ chữ số 0–9; phẩy / chấm là dấu thập phân, không ngăn nghìn
LOI_KHOANG = "Giá trị phải từ 0,01 đến 100, tối đa 02 chữ số lẻ"   # QĐ879 (anh duyệt)


def so_khoang(ten: str, giatri) -> Decimal | None:
    """Giá trị của thông số trong KHOANG_SO: đúng dạng + trong khoảng → Decimal; sai → None (phiếu 25 mục 14.5 điểm 1, 2)."""
    chu = str(giatri or "").strip()
    if not DANG_SO_LE.fullmatch(chu):
        return None
    n = Decimal(chu.replace(",", "."))
    a, b = KHOANG_SO[ten]
    return n if a <= n <= b else None


def kiem_giatri(ten: str, giatri: str) -> str | None:
    d = THEO_TEN.get(ten)
    if not d:
        return "Không có thông số này"
    kieu, lua = d[3], d[6]
    if lua and giatri not in lua:
        return "Giá trị không nằm trong danh sách chọn"
    if ten in KHOANG_SO:   # kiểm riêng: nhận dấu phẩy thập phân (float() không nhận) – QĐ878
        return None if so_khoang(ten, giatri) is not None else LOI_KHOANG
    if kieu == "so":
        try:
            if float(giatri) < 0:
                return "Giá trị phải từ 0 trở lên"
        except ValueError:
            return "Giá trị phải là số"
    return None


def cong_tac_bat(ten: str, thumuc: Path | None = None) -> bool:
    """Công tắc đang bật? Chưa có dòng nào thì theo mặc định trong DANHMUC."""
    return doc_mot(ten, THEO_TEN[ten][5], thumuc) == "1"


def co_2lop_bat(thumuc: Path | None = None) -> bool:
    """QĐ390 (CDA 16g điều 5): "Đăng nhập 02 lớp" đang bật? Chỉ giá trị "0" là tắt; chưa có dòng, trống, đọc lỗi → bật."""
    try:
        return doc_mot(CO_2LOP, "1", thumuc) != "0"
    except Exception:   # noqa: BLE001 - đọc cờ lỗi thì coi là bật (an toàn hơn)
        return True


def ghi_co_2lop(bat: bool, nguoi: str, ghichu: str, thumuc: Path | None = None) -> dict:
    """01 hàm nội bộ duy nhất ghi cờ 02 lớp (SOAT-KH090 (a)); gọi từ `nguoidung` (tắt, bật lại, bật lần đầu) và `datlai`."""
    aibam.kiem(nguoi)
    return _ghi_gat(CO_2LOP, "1" if bat else "0", nguoi, ghichu, thumuc)


def doi_muigio(ten: str, giatri: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """QĐ636: 01 hàm duy nhất đổi múi giờ (`muigio` hoặc `muigio_doisoat`). Người gọi đã xác minh Chủ + mật khẩu + mã
    02 lớp (`nguoidung.xac_minh_lai`) và kiểm không đang nạp / chốt kỳ. Tên múi lạ thì từ chối. Ghi 01
    dòng P01 mới (dòng cũ đóng, giữ lịch sử – tra được múi lúc chốt kỳ), 01 dòng F04 múi cũ → múi mới. 0 dòng dữ liệu
    viết lại (giờ lưu +07:00 không đổi)."""
    aibam.kiem(nguoi)
    giatri = (giatri or "").strip()
    if ten not in (muigio.TEN, muigio.TEN_DOISOAT):
        return {"loi": "Không có thông số này"}
    if not muigio.kiem_ten(giatri):
        return {"loi": CHU_MUIGIO["ten_la"]}
    cu = doc_mot(ten, muigio.MAC_DINH, thumuc)
    kq = _ghi_gat(ten, giatri, nguoi, "Đổi múi giờ", thumuc)
    muigio.xoa_dem()
    if kq.get("doi"):
        from maychu.hethong import nhatky
        nhatky.ghi("caidat", "doi_muigio", f"{ten}: {cu} → {giatri}", nguoi_id=nguoi if nguoi != "hethong" else None,
                   thumuc=thumuc)
        from maychu.hethong.giamsat import thongbao
        thongbao.bao_su_kien("muigio_doi", giatri, thumuc, nhom=ten, truoc=cu)   # QĐ636: F04 + chuông; khóa riêng từng thông số (CDA); QĐ662 cũ → mới
    return kq


CHU_LUON_BAO = "Tin nghiêm trọng luôn báo, không tắt được"   # TẠM (QĐ648): câu từ chối – giao diện không có nút tắt loại đỏ
CHU_TRAN_SAI = "Mức trần là số token lớn hơn 0, hoặc để trống"   # QĐ670 (anh duyệt); giao diện tự thêm dấu chấm (QA B08)


def doc_loai_tat(thumuc: Path | None = None) -> set[str]:
    """Các loại thông báo đang tắt (QĐ553 (5)); trống = bật hết. Kiểu `danhsach`: giá trị là mảng JSON (thiết kế P01;
    CDA phiếu 16 mục 9.43). Giá trị chuỗi phẩy (máy thử trước da04d2e) vẫn đọc được."""
    gt = (doc_mot("chuong_loai_tat", "", thumuc) or "").strip()
    try:
        ds = json.loads(gt) if gt else []
    except ValueError:
        ds = gt.split(",")
    return {str(x) for x in ds if x} if isinstance(ds, list) else set()


def dat_loai_tat(loai: str, bat: bool, nguoi: str, thumuc: Path | None = None) -> dict:
    """Bật / tắt 01 loại thông báo (QĐ553 (5), QĐ665). Từ chối loại mức đỏ (08 loại luôn báo). Có hiệu lực ngay."""
    from maychu.hethong.giamsat import thongbao
    aibam.kiem(nguoi)
    if loai not in thongbao.LOAI:
        return {"loi": "Không có loại thông báo này"}
    if thongbao.LOAI[loai][0] == "do":
        return {"loi": CHU_LUON_BAO}
    ds = doc_loai_tat(thumuc)
    ds = ds - {loai} if bat else ds | {loai}
    kq = _ghi_gat("chuong_loai_tat", json.dumps(sorted(ds)), nguoi, "Bật / tắt loại thông báo", thumuc)   # mảng JSON, rỗng = []
    return {**kq, "tat": sorted(ds)}


def dat_goiy(bat: bool, nguoi: str, thumuc: Path | None = None) -> dict:
    """0.11.0 T8-07 PD63 (CDA PTD-23 mục 46.5): 01 đường riêng bật / tắt "Gợi ý câu tiếp theo" – có hiệu lực ngay. Đường gọi
    (API) ghi 01 dòng F04 khi giá trị đổi (`doi`)."""
    aibam.kiem(nguoi)
    if not isinstance(bat, bool):
        return {"loi": "Công tắc chỉ nhận bật hoặc tắt"}
    kq = _ghi_gat("goiy_cautiep", "1" if bat else "0", nguoi, "Bật / tắt gợi ý câu tiếp theo", thumuc)
    return {**kq, "bat": bat}


def dat_linhvat_anh(ten: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """0.11.0 T10-05: ghi tên tệp ảnh riêng thay linh vật (rỗng = linh vật gốc) – có hiệu lực ngay. Chỉ gọi từ
    `linhvat.dat_anh` (đã kiểm tên đúng mẫu, xóa tệp cũ sau khi ghi); đường gọi ghi 01 dòng F04 khi giá trị đổi."""
    aibam.kiem(nguoi)
    return _ghi_gat("linhvat_anh", ten, nguoi, "Đổi ảnh linh vật" if ten else "Về linh vật gốc", thumuc)


def dat_giong_doc(ma: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """0.11.0 T10-10a: ghi mã giọng đọc – có hiệu lực ngay. Chỉ gọi từ `giong.doc.dat` (đã kiểm mã trong GIONG); đường gọi
    kiểm Chủ và ghi 01 dòng F04 khi giá trị đổi."""
    aibam.kiem(nguoi)
    return _ghi_gat("giong_doc", ma, nguoi, "Đổi giọng đọc", thumuc)


def dat_goi_live(bat: bool, nguoi: str, thumuc: Path | None = None) -> dict:
    """0.11.1 T10-12b (QĐ693 (2), QĐ776 "Chủ vẫn tắt được cho AI dùng chung"): ghi công tắc "Cách gọi" bat / tat – có hiệu lực ở
    cuộc gọi kế tiếp. Chỉ gọi từ `giong.goi.dat_congtac` (đã kiểm kiểu); đường gọi kiểm Chủ và ghi 01 dòng F04 khi giá trị đổi."""
    aibam.kiem(nguoi)
    return _ghi_gat("goi_giong_live", "bat" if bat else "tat", nguoi, "Bật / tắt ChatGPT Live khi gọi", thumuc)


def dat_giong_goi(ma: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """0.11.1 T10-12b: ghi mã giọng khi gọi ("" = Mặc định). Chỉ gọi từ `giong.goi.dat_giong` (đã kiểm mã theo danh sách của
    app-server); đường gọi kiểm Chủ và ghi 01 dòng F04 khi giá trị đổi."""
    aibam.kiem(nguoi)
    return _ghi_gat("giong_goi", ma, nguoi, "Đổi giọng khi gọi" if ma else "Về giọng mặc định khi gọi", thumuc)


def ghi_doc_sua(ten: str, ham, nguoi: str, ghichu: str, thumuc: Path | None = None) -> dict:
    """0.11.0 T10-07 (CDA PTD-23 mục 90.1 M3): đọc giá trị đang dùng và ghi giá trị mới trong CÙNG 01 giao dịch
    BEGIN IMMEDIATE, 01 kết nối – lần lưu thứ 02 chen vào phải chờ (busy_timeout) rồi thấy giá trị mới. `ham(gt_cu)` trả
    chuỗi mới, None = không đổi (0 dòng), hoặc ném lỗi (hủy giao dịch, ném tiếp). Chỉ cho tên trong CHI_DUONG_RIENG; ghi
    giữ luật P01 như `_ghi_gat` (đóng dòng đang dùng, thêm 01 dòng từ hôm nay, không xóa dòng cũ)."""
    aibam.kiem(nguoi)
    if ten not in CHI_DUONG_RIENG:
        raise ValueError("ghi_doc_sua chỉ dùng cho thông số có đường riêng")
    ngay = _hom_nay()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        cu = _dong_dang_dung(cn, ten, ngay)
        gt = ham(cu[1] if cu else None)
        if gt is None:
            cn.execute("ROLLBACK")
            return {"ok": True, "doi": False}
        cn.execute("UPDATE thongso SET hieuluc_den = ? WHERE ten = ? AND congty_id IS NULL AND hieuluc_den IS NULL",
                   (ngay, ten))
        d = THEO_TEN.get(ten) or (ten, 1, "", "chu", "")
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (maso.tao(), ten, gt, d[3], d[4], ngay, nguoi, ghichu, muigio.gio_luu()))
        cn.execute("COMMIT")
    except BaseException:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return {"ok": True, "doi": True}


def doc_tran_5gio(thumuc: Path | None = None) -> int | None:
    gt = doc_mot("mucdung_tran_5gio", "", thumuc) or ""
    return int(gt) if gt.isdigit() and int(gt) > 0 else None


def dat_tran_5gio(giatri: str | None, nguoi: str, thumuc: Path | None = None) -> dict:
    """Mức trần cửa sổ 05 giờ (token, QĐ564); trống = bỏ trần (so với đỉnh 60 ngày). Có hiệu lực ngay."""
    aibam.kiem(nguoi)
    gt = str(giatri or "").strip().replace(".", "").replace(",", "").replace(" ", "")
    if gt and (not gt.isdigit() or int(gt) <= 0):
        return {"loi": CHU_TRAN_SAI}
    gt = str(int(gt)) if gt else ""
    kq = _ghi_gat("mucdung_tran_5gio", gt, nguoi, "Đặt mức trần 05 giờ", thumuc)
    return {**kq, "tran": int(gt) if gt else None}


def doi_tenmien(giatri: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """QĐ634: 01 hàm duy nhất đổi tên miền riêng. Người gọi đã xác minh Chủ + mật khẩu + mã 02 lớp
    (`nguoidung.xac_minh_lai`). Trống = bỏ tên riêng. Kiểm: máy chủ đã nâng cấu hình, đúng dạng, khác tên gốc
    (`tenmien.kiem_luu`). Ghi 01 dòng P01 mới (dòng cũ đóng, giữ lịch sử) + 01 dòng F04 tên cũ → tên mới."""
    from maychu.hethong.caidat import tenmien
    aibam.kiem(nguoi)
    ten = tenmien.chuan(giatri)
    loi = tenmien.kiem_luu(ten)
    if loi:
        return {"loi": loi}
    cu = tenmien.ten_rieng(thumuc)
    if ten == cu:
        return {"ok": True, "doi": False, "ten": ten}
    kq = _ghi_gat(tenmien.TEN, ten, nguoi, "Bỏ tên miền riêng" if not ten else "Đổi tên miền", thumuc)
    if kq.get("doi"):
        from maychu.hethong import nhatky
        nhatky.ghi("caidat", "doi_tenmien", f"{tenmien.TEN}: {cu or '(trống)'} → {ten or '(trống)'}",
                   nguoi_id=nguoi if nguoi != "hethong" else None, thumuc=thumuc)
        from maychu.hethong.giamsat import thongbao
        thongbao.bao_su_kien("tenmien_doi", ten, thumuc, truoc=cu or "")   # QĐ634: F04 + chuông; QĐ662: cũ trống = lần đầu đặt
    return {**kq, "ten": ten}


# Chữ đổi múi giờ – Bổ sung QĐ652 (CDO soạn, CPO áp): hiện bằng dòng báo lỗi chung (Quychuan 5.2, role="alert")
CHU_MUIGIO = {"ten_la": "Chưa đổi được múi giờ: múi vừa chọn không có trên máy chủ. Tải lại trang rồi chọn lại."}


def drive_bat(thumuc: Path | None = None) -> bool:
    """QĐ277: công tắc "Sao lưu Google Drive". Chưa có dòng nào thì coi là TẮT (mặc định thiết kế)."""
    return doc_mot("saoluu_drive", "0", thumuc) == "1"


def gat(ten: str, bat: bool, nguoi: str = "hethong", thumuc: Path | None = None) -> dict:
    """QĐ278: gạt công tắc, có hiệu lực ngay hôm nay. Giữ đúng luật bảng P01 (không xóa dòng cũ): đóng dòng đang dùng
    (`hieuluc_den` = hôm nay) rồi thêm 01 dòng từ hôm nay; gạt nhiều lần trong 01 ngày thì các dòng cũ cùng ngày có
    hieuluc_tu = hieuluc_den (không còn hiệu lực), lịch sử vẫn đủ."""
    aibam.kiem(nguoi)
    if ten in CHI_DUONG_RIENG or ten not in CONG_TAC:   # SOAT-KH090 (a): cờ 02 lớp chỉ đổi qua đường riêng
        return {"loi": "Thông số này không phải công tắc"}
    return _ghi_gat(ten, "1" if bat else "0", nguoi, "Gạt công tắc", thumuc)


def _ghi_gat(ten: str, gt: str, nguoi: str, ghichu: str, thumuc: Path | None) -> dict:
    """Ghi 01 lần gạt (dùng chung cho `gat` và `ghi_co_2lop`): đóng dòng đang dùng, thêm 01 dòng từ hôm nay."""
    ngay = _hom_nay()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        cu = _dong_dang_dung(cn, ten, ngay)
        if cu and cu[1] == gt:
            cn.execute("ROLLBACK")
            return {"ok": True, "doi": False}
        cn.execute("UPDATE thongso SET hieuluc_den = ? WHERE ten = ? AND congty_id IS NULL AND hieuluc_den IS NULL",
                   (ngay, ten))
        d = THEO_TEN.get(ten) or (ten, 1, "", "codong", "")
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (maso.tao(), ten, gt, d[3], d[4], ngay, nguoi, ghichu, muigio.gio_luu()))
        cn.execute("COMMIT")
    except Exception:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return {"ok": True, "doi": True}


def dat(ten: str, giatri: str, hieuluc_tu: str, ghichu: str = "", nguoi: str = "hethong", thumuc: Path | None = None) -> dict:
    """Thêm 01 phiên bản thông số. Ngày áp dụng phải sau ngày bắt đầu của dòng mới nhất (không chồng lấn).
    `nguoi`: "ai bấm" (mã tài khoản F01 hoặc mã máy, QĐ108)."""
    aibam.kiem(nguoi)
    giatri = (giatri or "").strip()
    if ten in CHI_DUONG_RIENG:   # SOAT-KH090 (a): đường sửa chung không đổi được cờ 02 lớp
        return {"loi": "Không có thông số này", "o": "giatri"}
    if ten in KHONG_SUA:
        return {"loi": KHONG_SUA[ten], "o": "giatri"}
    if ten in CONG_TAC:   # CDA Y49b N3: công tắc chỉ đổi bằng gat() (POST /thongso/{ten}/gat), giữ 01 đường ghi
        return {"loi": "Thông số này đổi bằng công tắc", "o": "giatri"}
    loi = kiem_giatri(ten, giatri) if giatri else ("Thông số này không để trống được" if THEO_TEN.get(ten, [0] * 8)[5] else None)
    if loi:
        return {"loi": loi, "o": "giatri"}
    if ten in KHOANG_SO and giatri:   # lưu chuẩn: dấu chấm, bỏ số 0 thừa – "2,20" → "2.2", "007" → "7", "100,00" → "100" (phiếu 25 mục 14.5 điểm 3)
        giatri = format(so_khoang(ten, giatri).normalize(), "f")
    try:
        tu = date.fromisoformat(hieuluc_tu).isoformat()
    except (TypeError, ValueError):
        return {"loi": "Ngày áp dụng chưa đúng", "o": "tu"}
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        moi_nhat = cn.execute("SELECT id, hieuluc_tu FROM thongso WHERE ten = ? AND congty_id IS NULL"
                              " ORDER BY hieuluc_tu DESC LIMIT 1", (ten,)).fetchone()
        if moi_nhat and tu <= moi_nhat[1]:
            cn.execute("ROLLBACK")
            return {"loi": f"Ngày áp dụng phải sau {date.fromisoformat(moi_nhat[1]).strftime('%d/%m/%Y')} (ngày bắt đầu của giá trị đang có)", "o": "tu"}
        if moi_nhat:
            cn.execute("UPDATE thongso SET hieuluc_den = ? WHERE id = ?", (tu, moi_nhat[0]))
        d = THEO_TEN[ten]
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (maso.tao(), ten, giatri or None, d[3], d[4], tu, nguoi, ghichu or None,
                    muigio.gio_luu()))
        cn.execute("COMMIT")
    except Exception:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return {"ok": True}
