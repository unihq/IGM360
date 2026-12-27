"""Chuông thông báo bước 1 (QĐ165; PTD-06 mục 1, mục 10; bản vẽ Z7b). 0 đổi cấu trúc dữ liệu.

- Mỗi thông báo là 01 dòng D03 `canhbao`, `loai` = `sukien`, `khoa_chongtrung` = "<loại>[:<dòng nguồn>]". 01 việc
  chỉ 01 dòng còn mở; việc đã xử lý (nguồn hết lỗi, bản mới đã cài) thì đóng dòng (`dadong`, `lydo_dong`).
- Lịch nền (`giamsat/lich.py`) gọi `quet()` mỗi 10 phút; đo máy, sao lưu xong thì quét ngay phần của mình.
- Mức, icon, màn đích của từng loại để ở bảng `LOAI` trong mã, không ghi vào từng dòng D03.
- Chữ sinh lúc đọc từ loại + `nguong`, `giatri` + dòng nguồn (không lưu sẵn chữ) để lọc quyền được ngay lúc đọc.
- Đọc hay chưa do 01 thông số mốc đọc (`moc_doc_chuong`, QĐ165): bấm "Đọc hết" không đổi trạng thái D03.
- Lọc quyền: 01 hàm duy nhất `loc_quyen`, dùng chung cho số trên chuông và danh sách; GĐ 1 trả hết cho Chủ (QĐ141).
"""
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

from maychu.dulieu import muigio
from maychu.dulieu import hoso, ketnoi, maso
from maychu.hethong.caidat import thongso

log = logging.getLogger("igm360.thongbao")
NB = " "   # dấu cách không ngắt (bản vẽ Z7b: "Tài khoản 1", "hết hạn", "05 ngày"… không tách khi xuống dòng)
CON_MO = ("moi", "dabao", "dagiao_task")
MAYCHU = ("03", "o-maychu", "Bảng điều hành › Máy chủ")
# TAM P22-CHU / P19-CHU – R21 cột A, chờ anh chốt (QĐ648): tin chuông `cli_defer_loi`, tên tính năng
CHU_DEFER = "{cong_cu} {ban} chưa đạt bộ thử {tinh_nang}: AI tạm không {tinh_nang}, vẫn trả lời bình thường. Tự bật lại khi có bản đạt."
TINH_NANG_DEFER = {"doc_kynang": "đọc kỹ năng", "ghi_tep": "ghi tệp"}
# tiền tố khóa: (mức, icon, màn đích, chỗ cuộn tới, nơi mở). Mức: do = Cần xử lý ngay, xem = Sắp tới hạn, tin = Tin mới
LOAI = {
    "goi_hetphien": ("do", "brain-circuit", "13", None, "Mô hình AI"),
    "hanmuc_tuan": ("xem", "hourglass", "13", None, "Mô hình AI"),
    "khoa_hethan": ("do", "key-round", "ketkhoa", None, "Cài đặt › Két khóa"),
    "khoa_saphethan": ("xem", "key-round", "ketkhoa", None, "Cài đặt › Két khóa"),
    "madaihan_hethan": ("do", "key-round", "13", None, "Mô hình AI"),
    "madaihan_saphethan": ("xem", "key-round", "13", None, "Mô hình AI"),
    "saoluu_loi": ("do", "database-backup", *MAYCHU),
    "ocung_vuot": ("do", "hard-drive", *MAYCHU),
    "swap_vuot_nguong": ("do", "memory-stick", *MAYCHU),
    "banmoi": ("tin", "cloud-download", "capnhat", None, "Cài đặt › Cập nhật"),
    "capnhat_xong": ("tin", "package-check", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ664: kiểm sau cập nhật đạt
    "capnhat_kiem": ("do", "shield-alert", "capnhat", None, "Cài đặt › Cập nhật"),   # 0.7.9 lớp 4
    "quayve_loi": ("do", "rotate-ccw", "capnhat", None, "Cài đặt › Cập nhật"),   # Y38d: quay về hỏng
    "drive_nen": ("xem", "cloud-alert", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ261, QĐ262: Bản sao Drive lỗi
    "cli_nang": ("tin", "wrench", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ271 Z20 dòng 14: Nâng công cụ AI
    "cli_loi": ("xem", "circle-alert", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ271 Z20 dòng 15: Công cụ AI lỗi (vàng)
    "cli_o": ("xem", "hard-drive", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ307 Z20 dòng 18: thiếu ổ trống (vàng)
    "cli_mang": ("xem", "wifi-off", "capnhat", None, "Cài đặt › Cập nhật"),   # QĐ307 Z20 dòng 19: không kết nối được hãng
    # TAM P22-CHU / P19-CHU R21 cột A (CDO, CPO P22-HOI-TL 29/11): bản CLI mới vẫn dùng, tạm tắt 01 tính năng AI (đọc kỹ năng P22,
    # ghi tệp P19); khóa "cli_defer_loi:<gói>:<tính năng>:<bản>" – mỗi tính năng 01 tin; tự đóng khi có bản đạt
    "cli_defer_loi": ("xem", "circle-alert", "capnhat", None, "Cài đặt › Cập nhật"),
    # QĐ390, QĐ397 (bảng chữ màn 09 dòng 12, BV04): mức Xem, icon shield-alert, mở suốt lúc 02 lớp tắt
    "dangnhap_2lop_tat": ("xem", "shield-alert", "taikhoan", None, "Tài khoản"),
    # QĐ634, QĐ636 "F04 + chuông": tin sự kiện (đã xảy ra, không cần xử lý) – mức tin, mở Cài đặt › Chung; "Đọc hết" chỉ đặt mốc đọc, không đóng tin (CPO TIN-TM-MG-SUA)
    "tenmien_doi": ("tin", "globe", "chung", None, "Cài đặt › Chung"),
    "muigio_doi": ("tin", "watch", "chung", None, "Cài đặt › Chung"),   # QĐ663: icon Lucide watch
    # PD13 (Bổ sung QĐ614 (4)): hồ sơ người dùng vượt mức gửi AI. Mức xem, icon user-round (có sẵn), màn đích 27 – QĐ700 (anh
    # "Duyệt cột A"; CDO chữ P4 mục 1c (2) F05-9…F05-11); nơi mở "Kỹ năng, quy tắc" = tên màn 27 đã duyệt (QĐ638)
    "hoso_vuot": ("xem", "user-round", "27", None, "Kỹ năng, quy tắc"),
    # 0.11.0 PD30 (T29b; QĐ641 (07), (08) chữ đã duyệt; QĐ695 không chặn lưu, không chặn lượt): mức xem, màn đích 27.
    # Icon TẠM – chưa có ở QĐ (dùng `scroll-text` = icon dòng bộ quy tắc chung đã duyệt QĐ643)
    "quytac_chung_thieu": ("xem", "scroll-text", "27", None, "Kỹ năng, quy tắc"),
    "quytac_chung_vuot": ("xem", "scroll-text", "27", None, "Kỹ năng, quy tắc"),
    # 0.11.0 P9 PD35 (QĐ700 câu tin; QĐ708). QĐ718 (anh "Duyệt cột A"): F05-13 mức `do` "Cần xử lý ngay" (luôn báo, không
    # tắt được), F05-14 icon `ban`, F05-15 màn đích theo nguồn (`_dich_congcu_la`): lượt trong cuộc → màn 08 mở đúng cuộc;
    # lượt việc nền → tin chỉ đọc, 0 nút mở (0.13.0 có màn 10 thì chuyển). Tên loại F05-12 ở `app.js` CHU_TBL.ten.
    # Khóa `congcu_la:<tên>:<mã G04>:` (CDA HOI-PD35-KQ cách C – `bao_su_kien`)
    "congcu_la": ("do", "ban", "08", None, "Trò chuyện AI"),
    # 0.11.1 T10-14 (QĐ785 C; bản vẽ CDO 125.Ve_Dot3 VD3_03): đủ 07 ngày sau mốc 0.11.0 → 01 tin mức tin, icon Lucide
    # chart-no-axes-column (bản vẽ), mở Cài đặt › Mức dùng cuộn tới khối bảng trước / sau. Khóa theo `truocsau.khoa_tin`
    "token_truocsau": ("tin", "chart-no-axes-column", "mucdung", "md-truocsau", "Cài đặt › Mức dùng"),
    # 0.12.0 T120-02 (QĐ803, QĐ807; chữ CDO Chu_0120 dòng 1, 2 cột A): hãng khóa 01 tài khoản AI – mức Cần xử lý ngay, icon
    # Lucide `lock` (anh giữ, QĐ808), mở màn 13 Mô hình AI. Khóa `tk_khoa:<mã nguồn>`, 01 dòng mở / tài
    # khoản; đóng khi Chủ bật lại hoặc gỡ tài khoản (T120-03)
    "tk_khoa": ("do", "lock", "13", None, "Mô hình AI"),
    # 0.12.4 T124-13 (QĐ845; CDO T8-27, QĐ846 bản vẽ 155): nhóm sự việc bị bỏ qua sau 03 lần học hỏng – loại Cần xem, icon
    # Lucide `brain`, mở trang Bộ não › thẻ Tự học, cuộn tới khối báo đầu trang (màn đích TẠM tới khi có trang Bộ não, T124-05).
    # Khóa `hoc_boqua:<bộ não>` – 01 tin / bộ não (CDA 6.37.29 (2)); nguong = số nhóm, giatri = số mục
    "hoc_boqua": ("xem", "brain", "bonao", "bn-boqua", "Bộ não"),
    # 0.12.9 T129-C1 (QĐ925, QĐ926): tệp nạp có số giống hết số đã có, chỉ khác ngày – lô chờ người nạp xác nhận. Khóa
    # `nap_trung:<mã lô>` – 01 tin mỗi lô, tự đóng khi đã trả lời hoặc loại bỏ lô; dòng 2 = tên tệp, đọc lúc hiện
    "nap_trung": ("xem", "files", "04", None, "Cổng nạp"),
    # 0.12.10 T1210-16 (QĐ1119, QĐ1120, QĐ1126): tệp trong cuộc trò chuyện có nhãn hỏng. Khóa `tep_hong:<mã tin>:<thứ tự tệp | ca>` –
    # mỗi tệp báo 01 lần (đã đóng không mở lại); nguồn 'hoithoai' + mã cuộc; chữ đọc lúc mở chuông, chỉ chủ cuộc thấy
    "tep_hong": ("xem", "file-x", "08", None, "Trò chuyện AI"),
}
CHU_TEP_HONG = {"nguoi": "Không mở được tệp “{ten}”", "ai": "Không mở được tệp AI tạo “{ten}”",
                "khong_ten": "Không mở được tệp trong tin gửi {luc}",
                "phu": "Cuộc “{cuoc}”. Gửi lại tệp vào cuộc này. Không cần nữa thì xóa cuộc.",
                "phu_ai": "Cuộc “{cuoc}”. Nhờ AI tạo lại trong cuộc này. Không cần nữa thì xóa cuộc."}
CHU_NAP_TRUNG = "Số liệu trùng hết với tệp đã nạp, chỉ khác ngày"   # cùng câu với câu hỏi trên màn (QĐ985)
# T8-27 (QĐ846, chữ duyệt QĐ854): 02 dòng tin chuông bỏ qua; "03 lần", "học hỏng" không ngắt dòng
CHU_HOC_BOQUA = {"tin1": "{n} nhóm sự việc bị bỏ qua sau 03 lần học hỏng", "tin2": "{ten} · AI chưa học được {m} sự việc",
                 "chung": "Bộ não chung"}
# TẠM T10-14 (bản vẽ VD3_03 cột A, CPO gom duyệt chữ cuối bản – QĐ723): dòng 1, dòng 2 tin chuông so token trước / sau.
# Không chữ "tiết kiệm", không màu xanh lá / đỏ (QĐ564); "giảm / tăng" dính số bằng dấu cách không ngắt (CDO 125 mục 5)
CHU_TS = {"tin1": "Đã đủ 07 ngày so token sau bản {ban}",
          "tin2": "Trò chuyện AI {a} → {b} token mỗi lượt{pa} · Việc nền {c} → {d}{pb}",
          "giam": "giảm {p}%", "tang": "tăng {p}%", "trong": "–"}
# QĐ641 cột A (anh "Duyệt cột A"): (07) chưa có bộ quy tắc chung, (08) vượt mức – {n}, {mức} hiện số chấm ngăn nghìn
CHU_QUYTAC = {
    "quytac_chung_thieu": "Chưa có bộ quy tắc chung. AI đang trả lời theo phần cố định.",
    "quytac_chung_vuot": "Bộ quy tắc chung dài {n} ký tự, vượt mức {muc} đã đặt.",
}
# QĐ700 (anh "Duyệt cột A"): tin chuông hồ sơ vượt mức (cột A F05-2); tên loại F05-8 ở app.js CHU_TBL.ten
CHU_HOSO_VUOT = "Hồ sơ {ten} dài {n} ký tự, vượt mức gửi AI {muc}; phần vượt chưa gửi."
SU_KIEN = ("tenmien_doi", "muigio_doi")
KHOA_2LOP_TAT = "dangnhap_2lop_tat"
THU_TU_MUC = {"do": 0, "xem": 1, "tin": 2}


def _bay_gio() -> str:
    return muigio.gio_luu()


def _so(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


# ---------------- Ghi D03 ----------------
def _mo(cn, khoa: str, bang: str | None, dong_id: str | None = None, nguong=None, giatri=None) -> str:
    """Mở 01 dòng còn mở theo khóa; đã có thì chỉ cập nhật số (giữ giờ tạo, giữ dòng nguồn đầu tiên)."""
    d = cn.execute(f"SELECT id FROM canhbao WHERE khoa_chongtrung = ? AND trangthai IN {CON_MO} LIMIT 1", (khoa,)).fetchone()
    if d:
        if nguong is not None or giatri is not None:
            cn.execute("UPDATE canhbao SET nguong = coalesce(?, nguong), giatri = coalesce(?, giatri) WHERE id = ?",
                       (nguong, giatri, d[0]))
        return d[0]
    ma = maso.tao()
    cn.execute("INSERT INTO canhbao (id, loai, nguong, giatri, chieu, bang_nguon, dong_nguon_id, khoa_chongtrung, trangthai,"
               " tao_luc) VALUES (?, 'sukien', ?, ?, ?, ?, ?, ?, 'moi', ?)",
               (ma, nguong, giatri, "tren" if nguong is not None else None, bang, dong_id, khoa, _bay_gio()))
    return ma


def _dong(cn, khoa: str, lydo: str) -> int:
    return cn.execute(f"UPDATE canhbao SET trangthai = 'dadong', dong_luc = ?, lydo_dong = ? WHERE khoa_chongtrung = ?"
                      f" AND trangthai IN {CON_MO}", (_bay_gio(), lydo, khoa)).rowcount


def _khoa_mo(cn, tien_to: str) -> list[str]:
    return [r[0] for r in cn.execute(f"SELECT khoa_chongtrung FROM canhbao WHERE substr(khoa_chongtrung, 1, ?) = ?"
                                     f" AND trangthai IN {CON_MO}", (len(tien_to), tien_to))]


class _Ghi:
    """01 giao dịch ghi D03 (BEGIN IMMEDIATE) cho 01 nguồn."""
    def __init__(self, thumuc):
        self.thumuc = thumuc

    def __enter__(self):
        self.cn = ketnoi.mo("Dulieu_Chinh", self.thumuc)
        self.cn.execute("BEGIN IMMEDIATE")
        return self.cn

    def __exit__(self, loai, *_):
        try:
            self.cn.execute("ROLLBACK" if loai else "COMMIT")
        finally:
            self.cn.close()


# ---------------- 05 nguồn (+ đóng tệp hoán đổi) ----------------
def quet_goi(thumuc: Path | None = None) -> None:
    """Gói AI hết phiên đăng nhập (đỏ); gói AI dùng ≥ `tyle_bao_hanmuc_tuan` hạn mức tuần (vàng)."""
    from maychu.hethong.mohinh import dangnhap_goi
    nguong = _so(thongso.doc_mot("tyle_bao_hanmuc_tuan", "80", thumuc)) or 80
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        goi = cn.execute("SELECT ma, trangthai, tyle_tuan, datlai_tuan_luc FROM nguon_ai WHERE substr(ma, 1, 4) = 'goi_'").fetchall()
    finally:
        cn.close()
    bay = muigio.bay()
    tt = {}
    for ma, trangthai, _t, _d in goi:   # hỏi CLI trước, ngoài giao dịch ghi
        m = re.fullmatch(r"goi_(claude|chatgpt)_(\d\d)", ma or "")
        if m and trangthai == "dung":
            tt[ma] = dangnhap_goi.trang_thai(m.group(1), int(m.group(2)))
    with _Ghi(thumuc) as w:
        for ma, trangthai, tyle, datlai in goi:
            if trangthai != "dung":
                _dong(w, f"goi_hetphien:{ma}", "Đã gỡ tài khoản")
                _dong(w, f"hanmuc_tuan:{ma}", "Đã gỡ tài khoản")
                continue
            t = tt.get(ma) or {}
            if not t.get("khong_ro") and "da_noi" in t:   # chưa kiểm được thì giữ nguyên
                if t["da_noi"]:
                    _dong(w, f"goi_hetphien:{ma}", "Đã đăng nhập lại")
                else:
                    _mo(w, f"goi_hetphien:{ma}", "nguon_ai", ma)
            try:
                da_datlai = bool(datlai) and datetime.fromisoformat(datlai) <= bay
            except ValueError:
                da_datlai = False
            if tyle is not None and not da_datlai and tyle >= nguong:
                _mo(w, f"hanmuc_tuan:{ma}", "nguon_ai", ma, nguong=nguong, giatri=int(tyle))
            else:
                _dong(w, f"hanmuc_tuan:{ma}", "Hạn mức tuần đã đặt lại" if da_datlai else "Đã dưới ngưỡng báo")


def quet_khoa(thumuc: Path | None = None) -> None:
    """Khóa kết nối đã hết hạn (đỏ); còn ≤ `songay_baotruoc_khoa_hethan` ngày (vàng)."""
    from maychu.hethong.kekhoa import kho
    n = _so(thongso.doc_mot("songay_baotruoc_khoa_hethan", "5", thumuc))
    ds = [k for k in kho.danh_sach(thumuc, n) if not (k["dichvu"] or "").startswith("goi_claude_")]   # mã dài hạn: quet_madaihan
    with _Ghi(thumuc) as w:
        con = set()
        for k in ds:
            con.add(k["id"])
            het, sap = f"khoa_hethan:{k['id']}", f"khoa_saphethan:{k['id']}"
            if k["tinhtrang"] == "hethan":
                _mo(w, het, "kekhoa", k["id"])
                _dong(w, sap, "Khóa đã hết hạn")
            elif k["tinhtrang"] == "saphet":
                _mo(w, sap, "kekhoa", k["id"], nguong=n, giatri=k["con_ngay"])
                _dong(w, het, "Đã gia hạn khóa")
            else:
                _dong(w, het, "Đã gia hạn khóa")
                _dong(w, sap, "Đã gia hạn khóa")
        for khoa in _khoa_mo(w, "khoa_hethan:") + _khoa_mo(w, "khoa_saphethan:"):
            if khoa.split(":", 1)[1] not in con:
                _dong(w, khoa, "Khóa đã xóa")


def quet_madaihan(thumuc: Path | None = None) -> None:
    """0.7.8 (QĐ198, QĐ200, PTD-09 mục 3): mã dài hạn gói Claude hết hạn (đỏ, 01 dòng mở tới khi lấy mã mới hoặc gỡ);
    còn ≤ `madaihan.SO_NGAY_NHAC` ngày (vàng) thì MỖI NGÀY 01 dòng: khóa chống trùng gắn ngày, dòng ngày cũ đóng."""
    from maychu.hethong.mohinh import madaihan
    bay = muigio.bay()
    hom_nay = muigio.hom_nay(thumuc)   # ③ "mỗi ngày 01 dòng" theo múi đã chọn
    cn = ketnoi.mo("Baomat", thumuc)
    try:
        dv = [r[0] for r in cn.execute("SELECT DISTINCT dichvu FROM kekhoa WHERE trangthai = 'dung'"
                                       " AND substr(dichvu, 1, 11) = 'goi_claude_'")]
    finally:
        cn.close()
    tt = {d: madaihan.thong_tin(int(d[11:]), thumuc, bay) for d in dv if d[11:].isdigit()}
    with _Ghi(thumuc) as w:
        for d, t in tt.items():
            het, sap = f"madaihan_hethan:{d}", f"madaihan_saphethan:{d}:{hom_nay}"
            for khoa in _khoa_mo(w, f"madaihan_saphethan:{d}:"):
                if khoa != sap:
                    _dong(w, khoa, "Đã sang ngày mới")
            if t and t["het"]:
                _mo(w, het, "kekhoa", d)
                _dong(w, sap, "Mã đã hết hạn")
            elif t and t["con_ngay"] is not None and t["con_ngay"] <= madaihan.SO_NGAY_NHAC:
                _mo(w, sap, "kekhoa", d, nguong=madaihan.SO_NGAY_NHAC, giatri=t["con_ngay"])
                _dong(w, het, "Đã lấy mã mới")
            else:
                _dong(w, het, "Đã lấy mã mới")
                _dong(w, sap, "Đã lấy mã mới")
        for khoa in _khoa_mo(w, "madaihan_hethan:") + _khoa_mo(w, "madaihan_saphethan:"):
            if khoa.split(":")[1] not in tt:
                _dong(w, khoa, "Đã ngắt mã dài hạn")


def quet_kiem_capnhat(ban: str, loi: list[str], thumuc: Path | None = None) -> None:
    """0.7.9 lớp 4: kiểm sau cập nhật có điểm chưa đạt thì mở 01 tin đỏ; bản sau kiểm đạt thì đóng tin của bản cũ."""
    khoa = f"capnhat_kiem:{ban}"
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, "capnhat_kiem:"):
            if k != khoa or not loi:
                _dong(w, k, f"Kiểm sau cập nhật bản {ban} đạt" if not loi else f"Đã lên bản {ban}")
        if loi:
            _mo(w, khoa, None, None, None, len(loi))
        # QĐ664: kiểm đạt → 01 tin "Đã lên bản {bản}"; tin của bản cũ đóng (có bản mới thì quet_banmoi đóng)
        for k in _khoa_mo(w, "capnhat_xong:"):
            if loi or k != f"capnhat_xong:{ban}":
                _dong(w, k, f"Đã lên bản {ban}" if not loi else f"Kiểm sau cập nhật bản {ban} chưa đạt")
        if not loi:
            _mo(w, f"capnhat_xong:{ban}", None)


def quet_quayve_loi(thumuc: Path | None = None) -> None:
    """Y38d: lượt quay về hỏng gần nhất (07 ngày) mở 01 tin đỏ; quay về đạt sau đó thì đóng."""
    from maychu.hethong import antoan
    q = antoan.quay_ve_loi_gan(thumuc)
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, "quayve_loi:"):
            if not q or k != f"quayve_loi:{q['luc']}":
                _dong(w, k, "Đã có lượt quay về mới")
        if q:
            _mo(w, f"quayve_loi:{q['luc']}", None)


SO_LAN_BAO_DRIVE = 3   # QĐ261: đẩy nền lỗi 03 lần liên tiếp (thử lại 05, 10 phút → khoảng 15 phút) thì báo chuông


def quet_drive_nen(thumuc: Path | None = None) -> None:
    """QĐ261, QĐ262: bản chụp trước cập nhật đẩy Drive nền (bản không nâng dữ liệu) lỗi SO_LAN_BAO_DRIVE lần liên tiếp thì
    mở 01 tin vàng "Bản sao Drive lỗi"; đẩy đủ tệp thì tự đóng. Lần mở đầu ghi 01 dòng F04."""
    from maychu.hethong import capnhat, tiendo
    from maychu.hethong.caidat import thongso
    td = tiendo.doc(thumuc)
    dn = tiendo.drive_nen(td, thumuc) if thongso.drive_bat(thumuc) else None   # QĐ277: tắt thì chuông Drive không mở
    khoa = f"drive_nen:{td.get('den')}" if td else None
    moi = False
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, "drive_nen:"):
            if k != khoa or not dn or dn["da"] >= dn["tong"]:
                _dong(w, k, "Bản sao Drive đã lên đủ tệp" if dn and k == khoa else "Đã có lượt cập nhật mới")
        if dn and dn["da"] < dn["tong"] and dn["lan"] >= SO_LAN_BAO_DRIVE:
            moi = khoa not in _khoa_mo(w, "drive_nen:")
            _mo(w, khoa, None, None, dn["tong"], dn["da"])
    if moi:
        capnhat._ghi_f04("drive_nen_loi", f"{td.get('den')}: {dn['da']:02d}/{dn['tong']:02d} tệp, đã thử {dn['lan']:02d} lần",
                         "loi", "đẩy Drive nền lỗi", thumuc=thumuc)


def bao_cli(goi: str, loai: str, sau: str, thumuc: Path | None = None) -> None:
    """Y46: mở chuông công cụ AI. Khóa "<loại>:<gói>:<bản>[:<bản giữ>]"; 01 gói chỉ 01 chuông còn mở mỗi loại; nâng
    xong thì đóng chuông lỗi cũ của gói đó."""
    khoa = f"{loai}:{goi}:{sau}"
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, f"{loai}:{goi}:") + (_khoa_mo(w, f"cli_loi:{goi}:") if loai == "cli_nang" else []):
            if k != khoa:
                _dong(w, k, "Đã có lượt nâng công cụ AI mới")
        _mo(w, khoa, None, None)


def bao_cli_defer(goi: str, tinh_nang: str, ban: str, thumuc: Path | None = None) -> None:
    """R21 (TẠM): bản CLI `ban` của `goi` chưa đạt bộ thử `tinh_nang` → 01 tin / (gói, tính năng); bản mới hơn thay tin cũ."""
    khoa = f"cli_defer_loi:{goi}:{tinh_nang}:{ban}"
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, f"cli_defer_loi:{goi}:{tinh_nang}:"):
            if k != khoa:
                _dong(w, k, "Đã có bản công cụ AI mới")
        _mo(w, khoa, None, None)


def dong_cli_defer(goi: str, tinh_nang: str, thumuc: Path | None = None) -> None:
    """R21 "Tự bật lại khi có bản đạt": đóng tin tạm tắt của (gói, tính năng)."""
    dong_cli(f"cli_defer_loi:{goi}:{tinh_nang}:", "Đã có bản đạt bộ thử", thumuc)


def bao_cli_o(goi: str, ban: str, trong: int, can: int, thumuc: Path | None = None) -> None:
    """QĐ307 Z20 dòng 18: mở 01 chuông cho 01 gói (bản mới hơn thay chuông cũ); số đo cập nhật mỗi lượt."""
    khoa = f"cli_o:{goi}:{ban}"
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, f"cli_o:{goi}:"):
            if k != khoa:
                _dong(w, k, "Đã có lượt nâng công cụ AI mới")
        _mo(w, khoa, None, None, nguong=int(can), giatri=int(trong))


def bao_cli_mang(thumuc: Path | None = None) -> None:
    """QĐ307 Z20 dòng 19: 01 chuông chung cho cả 02 gói."""
    with _Ghi(thumuc) as w:
        _mo(w, "cli_mang", None, None)


def bao_2lop_tat(thumuc: Path | None = None) -> None:
    """QĐ390 (CDA 16g, 16h dòng 4): 01 dòng chuông "Đăng nhập 02 lớp đang tắt", mở suốt lúc tắt."""
    with _Ghi(thumuc) as w:
        _mo(w, KHOA_2LOP_TAT, None, None)


def dong_2lop_tat(lydo: str, thumuc: Path | None = None) -> None:
    """Đóng chuông "đang tắt" khi bật lại, bật lần đầu, lệnh datlai (QĐ393 (2))."""
    with _Ghi(thumuc) as w:
        _dong(w, KHOA_2LOP_TAT, lydo)


def bao_su_kien(loai: str, sau: str, thumuc: Path | None = None, nhom: str | None = None, truoc: str = "",
                bang: str | None = None, dong_id: str | None = None, lydo_dong: str = "đổi lại") -> None:
    """QĐ634, QĐ636: 01 tin chuông khi đổi tên miền / múi giờ. Khóa `loai:giá trị mới:giá trị cũ`, hoặc
    `loai:nhom:giá trị mới:giá trị cũ` khi có `nhom` (múi giờ: tên thông số – `muigio`, `muigio_doisoat` giữ tin riêng);
    giá trị cũ để dòng 2 của tin ghi "cũ → mới" (QĐ662) – 0 bảng, 0 cột mới. Trùng thì không mở thêm.
    0.11.0 PD35 (CDA HOI-PD35-KQ (2) cách C): `congcu_la` – `sau` = mã G04, `nhom` = tên công cụ, `bang` / `dong_id` =
    nguồn ('hoithoai' + mã cuộc / 'viecnen' + mã G02), `lydo_dong` "lần chặn mới"."""
    tien_to = f"{loai}:{nhom}:" if nhom else f"{loai}:"
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, tien_to):   # tin cũ cùng loại, cùng nhóm (giá trị trước) đóng, chỉ giữ lần đổi gần nhất
            _dong(w, k, lydo_dong)
        _mo(w, f"{tien_to}{sau}:{truoc or ''}", bang, dong_id)


def bao_tk_khoa(ma_nguon: str, nguon_id: str | None, thumuc: Path | None = None) -> None:
    """0.12.0 T120-02 (QĐ803): 01 tin `tk_khoa:<mã nguồn>` cho tài khoản AI bị hãng khóa (đã mở thì không mở thêm)."""
    with _Ghi(thumuc) as w:
        _mo(w, f"tk_khoa:{ma_nguon}", "nguon_ai", nguon_id)


def dong_tk_khoa(ma_nguon: str, lydo: str, thumuc: Path | None = None) -> int:
    """T120-03: Chủ bật lại / gỡ tài khoản → đóng tin `tk_khoa` của tài khoản đó. Trả số dòng đã đóng."""
    with _Ghi(thumuc) as w:
        return _dong(w, f"tk_khoa:{ma_nguon}", lydo)


def bao_hoc_boqua(ma_bonao: str, nhom: int, so: int, thumuc: Path | None = None) -> None:
    """T124-13: 01 tin `hoc_boqua:<bộ não>`. Số nhóm tăng → đóng tin cũ (`nhom_moi`) + mở tin mới (chưa đọc, kể cả khi người
    dùng đã đọc tin cũ – QĐ845 báo chuông khi có nhóm bị bỏ qua); không tăng (học lại bớt nhóm) → chỉ cập nhật số;
    hết nhóm → đóng tin."""
    khoa = f"hoc_boqua:{ma_bonao}"
    with _Ghi(thumuc) as w:
        if nhom <= 0:
            _dong(w, khoa, "hoc_lai")
            return
        d = w.execute(f"SELECT nguong FROM canhbao WHERE khoa_chongtrung = ? AND trangthai IN {CON_MO} LIMIT 1",
                      (khoa,)).fetchone()
        if d and _so(d[0]) < nhom:
            _dong(w, khoa, "nhom_moi")
        _mo(w, khoa, None, None, nguong=nhom, giatri=so)


def bao_nap_trung(lo: str, trung: bool, thumuc: Path | None = None) -> None:
    """T129-C1 (QĐ925, QĐ926): 01 tin `nap_trung:<mã lô>`, mở khi lô còn chờ xác nhận số trùng, đóng khi hết. Đúng tình trạng rồi thì không ghi gì."""
    khoa = f"nap_trung:{lo}"
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        co = bool(_khoa_mo(cn, khoa))
    finally:
        cn.close()
    if co != trung:
        with _Ghi(thumuc) as w:
            _mo(w, khoa, "lonap", lo) if trung else _dong(w, khoa, "da_xacnhan")


def lo_trung(thumuc: Path | None = None) -> set[str]:
    """Các lô đang có tin `nap_trung`."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return {k.partition(":")[2] for k in _khoa_mo(cn, "nap_trung:")}
    finally:
        cn.close()


def _ten_tep_lo(lo: str, thumuc) -> str:
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT ten_file FROM filegoc WHERE lonap_id = ? LIMIT 1", (lo,)).fetchone()
    finally:
        cn.close()
    return (r and r[0]) or ""


def _ten_bonao(ma: str, thumuc) -> str:
    """Tên hiện của bộ não: chung → "Bộ não chung" (TẠM); bộ não project → tên thư mục (H15) còn dùng; không thấy → mã."""
    from maychu.dulieu import bonao
    if ma == bonao.CHUNG:
        return CHU_HOC_BOQUA["chung"]
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT ten FROM nhom_trochuyen WHERE bonao = ? AND (trangthai IS NULL OR trangthai != 'daxoa')"
                       " ORDER BY tao_luc LIMIT 1",
                       (ma,)).fetchone()
    finally:
        cn.close()
    return r[0] if r and r[0] else ma


def ds_tk_khoa(thumuc: Path | None = None) -> dict:
    """T120-03: {mã nguồn: giờ ngắt} của mọi tin `tk_khoa` còn mở – dấu hiệu "Hãng khóa" trên thẻ tài khoản (0 cột mới)."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return {k[len("tk_khoa:"):]: luc for k, luc in cn.execute(
            f"SELECT khoa_chongtrung, tao_luc FROM canhbao WHERE substr(khoa_chongtrung, 1, 8) = 'tk_khoa:'"
            f" AND trangthai IN {CON_MO}")}
    finally:
        cn.close()


def quet_2lop(thumuc: Path | None = None) -> None:
    """Giữ chuông khớp cờ: cờ tắt mà chưa có chuông thì mở, cờ bật mà còn chuông thì đóng (mỗi lượt quét 10 phút)."""
    if thongso.co_2lop_bat(thumuc):
        dong_2lop_tat("Đăng nhập 02 lớp đang bật", thumuc)
    else:
        bao_2lop_tat(thumuc)


def bao_hoso(nguoi_id: str, tong: int, muc: int, thumuc: Path | None = None) -> None:
    """PD13 (Bổ sung QĐ614 (4)): phần tự do hồ sơ (mã A18) dài hơn mức gửi AI → mở 01 dòng khóa `hoso_vuot:<người>`
    (đã mở thì chỉ cập nhật số dài / mức); hết vượt → đóng dòng. Không vượt mà không có dòng mở → chỉ đọc, không ghi."""
    khoa = f"hoso_vuot:{nguoi_id}"
    if tong <= muc:
        cn = ketnoi.mo("Dulieu_Chinh", thumuc)
        try:
            mo = cn.execute(f"SELECT 1 FROM canhbao WHERE khoa_chongtrung = ? AND trangthai IN {CON_MO} LIMIT 1", (khoa,)).fetchone()
        finally:
            cn.close()
        if not mo:
            return
    with _Ghi(thumuc) as w:
        if tong > muc:
            _mo(w, khoa, "nguoi", nguoi_id, nguong=int(muc), giatri=int(tong))
        else:
            _dong(w, khoa, "Hồ sơ đã dưới mức gửi AI")


def quet_quytac(thumuc: Path | None = None) -> None:
    """PD30: (07) chưa có bộ quy tắc chung → 01 dòng `quytac_chung_thieu`; có lõi thì đóng. (08) lõi gửi AI dài hơn mức
    (QĐ695, thông số) → 01 dòng `quytac_chung_vuot:{bản}` (đã mở thì chỉ cập nhật số dài / mức); bản mới vẫn vượt → đóng
    tin bản cũ, mở tin bản mới; hết vượt → đóng. Số dài = `quytac.do_dai_gui` (G09). Gọi sau tải lên lõi + lịch 10 phút
    (`lich.py`, ngoài `NGUON` để `quet()` giữ đúng các nguồn cũ). Lượt AI không tạo tin này."""
    from maychu.hethong.mohinh import quytac
    tt = quytac.trang_thai_loi(thumuc)
    khoa_vuot = f"quytac_chung_vuot:{tt['ban']}" if tt["co"] and tt["vuot"] else None
    with _Ghi(thumuc) as w:
        if tt["co"]:
            _dong(w, "quytac_chung_thieu", "Đã có bộ quy tắc chung")
        else:
            _mo(w, "quytac_chung_thieu", None)
        for k in _khoa_mo(w, "quytac_chung_vuot:"):
            if k != khoa_vuot:
                _dong(w, k, "Bộ quy tắc chung đã đổi bản" if tt["co"] and tt["vuot"] else "Bộ quy tắc chung đã dưới mức")
        if khoa_vuot:
            _mo(w, khoa_vuot, None, None, nguong=int(tt["muc"]), giatri=int(tt["do_dai"]))


def dong_cli(tien_to: str, lydo: str, thumuc: Path | None = None) -> None:
    with _Ghi(thumuc) as w:
        for k in _khoa_mo(w, tien_to):
            _dong(w, k, lydo)


def quet_saoluu(thumuc: Path | None = None) -> None:
    """Lượt sao lưu hằng ngày gần nhất có file lỗi (đỏ). 01 dòng còn mở cho mọi lượt lỗi liên tiếp (lịch thử lại mỗi phút).
    0.8.0 (QĐ227): chỉ đọc `loai` = 'hangngay'; lượt trước cập nhật (`truoc_capnhat`) không che lần sao lưu hằng ngày hỏng."""
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        gan = cn.execute("SELECT chup_luc FROM saoluu WHERE loai = 'hangngay' ORDER BY chup_luc DESC, rowid DESC LIMIT 1").fetchone()
        loi = cn.execute("SELECT id FROM saoluu WHERE chup_luc = ? AND loai = 'hangngay' AND ketqua = 'loi' LIMIT 1",
                         gan).fetchone() if gan else None
    finally:
        cn.close()
    if not gan:
        return
    with _Ghi(thumuc) as w:
        if loi:
            _mo(w, "saoluu_loi", "saoluu", loi[0])
        else:
            _dong(w, "saoluu_loi", f"Sao lưu đã xong lúc {gan[0][11:16]}")


def quet_maychu(thumuc: Path | None = None) -> None:
    """Ổ cứng dùng quá `nguong_ocung` (đỏ); đóng cảnh báo tệp hoán đổi khi đã xuống dưới ngưỡng (domay mở)."""
    from maychu.hethong.giamsat.domay import NGUONG_SWAP_MB
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        d = cn.execute("SELECT id, tyle_ocung, swap_dung FROM theodoi_maychu ORDER BY luc DESC, rowid DESC LIMIT 1").fetchone()
    finally:
        cn.close()
    if not d:
        return
    nguong = _so(thongso.doc_mot("nguong_ocung", "70", thumuc)) or 70
    pct = (d[1] or 0) / 100   # N02 lưu tỷ lệ × 100
    with _Ghi(thumuc) as w:
        if pct > nguong:
            _mo(w, "ocung_vuot", "theodoi_maychu", d[0], nguong=nguong, giatri=round(pct))
        else:
            _dong(w, "ocung_vuot", "Ổ cứng đã dưới ngưỡng")
        if (d[2] or 0) <= NGUONG_SWAP_MB:
            _dong(w, "swap_vuot_nguong", "Tệp hoán đổi đã dưới ngưỡng")


def quet_banmoi(thumuc: Path | None = None, hoi_kho: bool = False) -> None:
    """Có bản phần mềm mới (xanh); bản đó đã cài hoặc có bản mới hơn thì đóng.
    `hoi_kho` (lịch nền, mỗi 05 phút, QĐ174): hỏi kho ngay, tránh lệch mốc với bộ nhớ 05 phút (lệch thì thực tế
    thành 10 phút); mở chuông thì dùng kết quả nhớ, đã quá 05 phút mới hỏi."""
    from maychu.hethong import capnhat
    kq = capnhat.kiem_tra(bat_buoc=hoi_kho)   # không kết nối được thì giữ nguyên
    if kq.get("loi") and not kq.get("ban_moi"):
        return
    dang, moi = kq["ban_dang"], kq.get("ban_moi")
    with _Ghi(thumuc) as w:
        for khoa in _khoa_mo(w, "banmoi:"):
            ban = khoa.split(":", 1)[1]
            if capnhat._khoa_so(ban) <= capnhat._khoa_so(dang):
                _dong(w, khoa, f"Đã cài bản {dang}")
            elif kq["co_ban_moi"] and ban != moi:
                _dong(w, khoa, f"Có bản mới hơn {moi}")
        if kq["co_ban_moi"]:
            _mo(w, f"banmoi:{moi}", None)
            for khoa in _khoa_mo(w, "capnhat_xong:"):   # QĐ664: tin "Cập nhật xong" đóng khi có bản mới
                _dong(w, khoa, f"Có bản mới {moi}")


def quet_token_truocsau(thumuc: Path | None = None, bay=None) -> None:
    """0.11.1 T10-14 (QĐ785; CDA E8): đủ 07 ngày sau mốc 0.11.0 → mở đúng 01 tin / bản mốc. Đã có dòng khóa cùng bản (mọi
    trạng thái, kể cả đã đóng) thì không mở lại – khởi động lại, quét lại không báo lần 02. Chưa đủ ngày: chỉ đọc F04."""
    from maychu.hethong.mohinh import truocsau
    m = truocsau.moc(thumuc, bay)
    if not m["du"]:
        return
    tien = f"{truocsau.TIEN_TO}:{m['ban']}:"
    cau = "SELECT 1 FROM canhbao WHERE substr(khoa_chongtrung, 1, ?) = ? LIMIT 1"
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        if cn.execute(cau, (len(tien), tien)).fetchone():
            return
    finally:
        cn.close()
    kq = truocsau.tinh(thumuc, bay)
    if not kq["du"] or kq["ban"] != m["ban"]:
        return
    with _Ghi(thumuc) as w:
        if not w.execute(cau, (len(tien), tien)).fetchone():   # 02 lượt quét cùng lúc: kiểm lại trong giao dịch ghi
            _mo(w, truocsau.khoa_tin(kq), None, None)


def _khoa_tep_hong(khoa: str) -> tuple[str, str] | None:
    """(mã tin, thứ tự tệp); khóa sai dạng: None, nơi gọi bỏ qua dòng đó."""
    p = khoa.split(":")
    return (p[1], p[2]) if len(p) == 3 else None


def quet_tep_hong(tim, thumuc: Path | None = None) -> None:
    """T1210-16: vòng mỗi giờ của `tepcuoc.dong_bo`. `tim(mốc các dòng đang mở)` trả các tệp còn phải báo: tệp mới thì mở 01 dòng, dòng
    không còn trong đó thì đóng. Đã có dòng cùng khóa, kể cả đã đóng, thì không mở nữa (QĐ1120)."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        co = {_khoa_tep_hong(k): (luc, ma, tt in CON_MO) for ma, k, luc, tt in cn.execute(
            "SELECT id, khoa_chongtrung, tao_luc, trangthai FROM canhbao WHERE substr(khoa_chongtrung, 1, 9) = 'tep_hong:'")}
        co.pop(None, None)
    finally:
        cn.close()
    dang = {k: v[:2] for k, v in co.items() if v[2]}
    con = tim(dang)
    moi, het = [k for k in con if k not in co], [k for k in dang if k not in con]
    if not moi and not het:
        return
    with _Ghi(thumuc) as w:
        for k in moi:
            _mo(w, "tep_hong:" + ":".join(k), "hoithoai", con[k]["cuoc"])
        for k in het:
            _dong(w, "tep_hong:" + ":".join(k), "Đã xử lý")


def _doc_tep_hong(dong: list[dict], thumuc) -> list[dict]:
    """Lúc mở chuông: gắn tên tệp, tên cuộc, chủ cuộc cho dòng `tep_hong`; dòng đã xử lý xong, không đọc được thì bỏ khỏi danh sách."""
    cua = [d for d in dong if (d["khoa_chongtrung"] or "").startswith("tep_hong:") and d["dong_nguon_id"]]
    if not cua:
        return dong
    from maychu.hethong.mohinh import tepcuoc
    try:
        moc = {_khoa_tep_hong(d["khoa_chongtrung"]): (d["tao_luc"], d["id"]) for d in cua}
        moc.pop(None, None)
        con, cuoc = tepcuoc.hong_dang_bao(moc, sorted({d["dong_nguon_id"] for d in cua}), thumuc)
    except Exception:  # noqa: BLE001 - 01 loại tin không làm hỏng cả chuông
        log.warning("Không đọc được tệp của cuộc trò chuyện cho tin chuông", exc_info=True)
        con, cuoc = {}, {}
    ra = []
    for d in dong:
        if (d["khoa_chongtrung"] or "").startswith("tep_hong:"):
            x = con.get(_khoa_tep_hong(d["khoa_chongtrung"]))
            if not x:
                continue
            d = {**d, "tep": x, "cuoc_chu": cuoc[x["cuoc"]][0], "cuoc_ten": cuoc[x["cuoc"]][1] or ""}
        ra.append(d)
    return ra


NGUON = (quet_goi, quet_khoa, quet_madaihan, quet_saoluu, quet_maychu, quet_banmoi, quet_drive_nen, quet_2lop,
         quet_token_truocsau)


def quet(thumuc: Path | None = None) -> dict:
    """Quét đủ nguồn; lỗi 01 nguồn không dừng nguồn khác. Trả {tên nguồn: 'dat' | lỗi}."""
    ra = {}
    for f in NGUON:
        try:
            f(thumuc)
            ra[f.__name__] = "dat"
        except Exception as e:   # noqa: BLE001 - lịch nền không được dừng vì 01 nguồn
            log.exception("quét thông báo %s lỗi", f.__name__)
            ra[f.__name__] = type(e).__name__
    return ra


# ---------------- Đọc ----------------
def loc_quyen(nguoi_id: str | None, ds: list[dict]) -> list[dict]:
    """01 hàm lọc quyền duy nhất của chuông (dùng cho cả số và danh sách). GĐ 1 chỉ có Chủ: trả hết (QĐ141).
    Khi làm phân quyền: áp PTD-04 lối 03 tại đây (`bang_nguon` → nhóm Dữ liệu mật, `congty_id`, `shop_id` → F08).
    QĐ718 (CDA L-P8-1-CDA): dòng nguồn 'hoithoai' của cuộc người khác (`cuoc_chu` – chủ cuộc H07 do `danh_sach` đọc sẵn)
    → bỏ nguồn (không lộ mã cuộc, không nút mở); tin vẫn hiện. `nguoi_id` None (lịch, hệ thống) → trả hết.
    T1210-16: tin `tep_hong` có tên cuộc, tên tệp nên bỏ cả dòng với người không phải chủ cuộc."""
    if nguoi_id is not None and any("tep" in d for d in ds):
        ds = [d for d in ds if "tep" not in d or d.get("cuoc_chu") == nguoi_id]
    def la(d):
        return d.get("bang_nguon") == "hoithoai" and d.get("cuoc_chu") not in (None, nguoi_id)
    if nguoi_id is None or not any(la(d) for d in ds):
        return ds
    return [{**d, "bang_nguon": None, "dong_nguon_id": None, "cuoc_chu": None} if la(d) else d for d in ds]


def _cuoc(ids: list[str], thumuc) -> dict:
    """QĐ718: chủ + trạng thái cuộc (H07 `hoithoai`) cho tin `congcu_la` nguồn hội thoại – đọc lúc vẽ chuông, 0 cột mới.
    Đọc lỗi thì coi như không còn cuộc (bấm báo nhẹ, không lộ mã) – không làm hỏng cả chuông."""
    if not ids:
        return {}
    try:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            return {i: (ng, tt) for i, ng, tt in cn.execute(
                f"SELECT id, nguoidung_id, trangthai FROM hoithoai WHERE id IN ({','.join('?' * len(ids))})", ids)}
        finally:
            cn.close()
    except Exception:  # noqa: BLE001
        log.warning("Không đọc được cuộc trò chuyện cho tin chuông", exc_info=True)
        return {}


def _dich_congcu_la(d: dict) -> tuple[str | None, str | None, dict]:
    """QĐ718 cột A F05-15: (màn đích, nơi mở, khóa thêm). Nguồn 'hoithoai' còn cuộc → màn 08 + `cuoc` (mã cuộc);
    cuộc đã xóa (`daxoa`) hoặc không còn dòng H07 → màn 08 + `cuoc_xoa` (giao diện báo nhẹ, không mã); nguồn khác (việc
    nền, đã bỏ nguồn ở `loc_quyen`) → chỉ đọc (None, None)."""
    if d.get("bang_nguon") != "hoithoai":
        return None, None, {}
    _, _, _, _, noi = LOAI["congcu_la"]
    if not d.get("cuoc_co") or d.get("cuoc_tt") == "daxoa" or not d.get("dong_nguon_id"):
        return "08", noi, {"cuoc_xoa": True}
    return "08", noi, {"cuoc": d["dong_nguon_id"]}


def _nb(s: str) -> str:
    return s.replace(" ", NB)


def _ten_goi(ma: str) -> str:
    from maychu.hethong.mohinh import dangnhap_goi
    m = re.fullmatch(r"goi_(claude|chatgpt)_(\d\d)", ma or "")
    if not m:
        return "Gói AI"
    return f"{dangnhap_goi.GOI[m.group(1)]['ten']} · {_nb('Tài khoản ' + str(int(m.group(2))))}"


def _ten_nguon_ai(nguon_id: str | None, thumuc: Path | None = None) -> str | None:
    """T120-02: tên đã lưu của 01 nguồn G06 (Khóa API bị khóa); không thấy dòng → None."""
    if not nguon_id:
        return None
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = cn.execute("SELECT ten FROM nguon_ai WHERE id = ?", (nguon_id,)).fetchone()
    finally:
        cn.close()
    return r[0] if r and r[0] else None


def _ten_khoa(thumuc) -> dict:
    from maychu.hethong.kekhoa import kho
    cn = ketnoi.mo("Baomat", thumuc)
    try:
        return {i: kho.ten_dichvu(dv) for i, dv in cn.execute("SELECT id, dichvu FROM kekhoa")}
    finally:
        cn.close()


def _ten_nguoi(ids: list[str], thumuc) -> dict:
    """Tên người (A18 `nguoi.ten`) cho tin hồ sơ vượt mức – đọc lúc vẽ chuông, không lưu sẵn chữ."""
    if not ids:
        return {}
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return dict(cn.execute(f"SELECT id, ten FROM nguoi WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall())
    finally:
        cn.close()


def _so_cham(v) -> str:
    return f"{_so(v):,}".replace(",", ".")


def _dem(v) -> str:
    """Số đếm trước danh từ: 1–9 ghi 02 chữ số (quy chuẩn số đếm), từ 1.000 có dấu chấm."""
    n = _so(v)
    return f"{n:02d}" if 0 <= n < 10 else _so_cham(n)


def _gio_saoluu(ids: list[str], thumuc) -> dict:
    if not ids:
        return {}
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        return dict(cn.execute(f"SELECT id, chup_luc FROM saoluu WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall())
    finally:
        cn.close()


def _chu(loai: str, khoa: str, d: dict, ten_khoa: dict, gio_sl: dict, ten_nguoi: dict | None = None) -> str:
    sau = khoa.split(":", 1)[1] if ":" in khoa else ""
    gt, ng = d["giatri"], d["nguong"]
    if loai == "hoso_vuot":   # PD13: tên người đọc lúc vẽ; không thấy dòng A18 thì ghi mã người
        return CHU_HOSO_VUOT.format(ten=(ten_nguoi or {}).get(sau) or sau, n=_so_cham(gt), muc=_so_cham(ng))
    if loai == "congcu_la":   # PD35 – QĐ700 nguyên văn; khóa `congcu_la:<tên>:<mã G04>:` – tên là phần đầu
        from maychu.hethong.mohinh import congai
        return congai.CHU_CHAN_CONGCU.format(ten=sau.split(":", 1)[0])
    if loai == "quytac_chung_thieu":   # PD30 – QĐ641 (07)
        return CHU_QUYTAC[loai]
    if loai == "quytac_chung_vuot":    # PD30 – QĐ641 (08); số lưu lúc quét = len(cat_phan_gui(lõi)) (G09)
        return CHU_QUYTAC[loai].format(n=_so_cham(gt), muc=_so_cham(ng))
    if loai == "hoc_boqua":   # T124-13 – T8-27 dòng 1 (QĐ854)
        return CHU_HOC_BOQUA["tin1"].format(n=_dem(ng)).replace("03 lần", _nb("03 lần")).replace("học hỏng", _nb("học hỏng"))
    if loai == "nap_trung":
        return CHU_NAP_TRUNG
    if loai == "tep_hong":   # T1210-16 – 03 câu đã duyệt (QĐ1126)
        x = d["tep"]
        if x["ten"] is None:
            luc = x["luc"] or ""
            return CHU_TEP_HONG["khong_ten"].format(luc=_nb(f"{luc[11:16]} ngày {luc[8:10]}/{luc[5:7]}/{luc[:4]}"))
        return CHU_TEP_HONG[x["vai"]].format(ten=x["ten"])
    if loai == "tk_khoa":   # T120-02 – CDO Chu_0120 dòng 2 cột A (QĐ807)
        ten = _ten_goi(sau) if sau.startswith("goi_") else (_ten_nguon_ai(d.get("dong_nguon_id")) or "Khóa API")
        return f"{ten} {_nb('bị hãng khóa')}: đã ngắt, {_nb('bật lại')} ở {_nb('Mô hình AI')}"
    if loai == "goi_hetphien":
        return f"{_ten_goi(sau)} hết phiên {_nb('đăng nhập')}"
    if loai == "hanmuc_tuan":
        return f"{_ten_goi(sau)} đã dùng {gt}% {_nb('hạn mức tuần')}"
    if loai in ("khoa_hethan", "khoa_saphethan"):
        ten = f"Khóa {ten_khoa.get(sau, 'kết nối')}"
        if loai == "khoa_hethan":
            return f"{ten} đã {_nb('hết hạn')}"
        return f"{ten} {_nb('hết hạn')} hôm nay" if not gt else f"{ten} còn {_nb(f'{gt:02d} ngày')} {_nb('hết hạn')}"
    if loai in ("madaihan_hethan", "madaihan_saphethan"):
        ten = f"Mã dài hạn {_ten_goi(sau.split(':')[0])}"
        if loai == "madaihan_hethan":
            return f"{ten} đã {_nb('hết hạn')}: lấy mã mới ở {_nb('Mô hình AI')}"
        return f"{ten} {_nb('hết hạn')} hôm nay" if not gt else f"{ten} còn {_nb(f'{gt:02d} ngày')} {_nb('hết hạn')}"
    if loai == "saoluu_loi":
        luc = gio_sl.get(d["dong_nguon_id"]) or d["tao_luc"] or ""
        if muigio.ngay_cua(luc) == muigio.hom_nay():   # ③ QĐ636
            return f"Sao lưu lúc {luc[11:16]} không xong"
        return f"Sao lưu không xong từ {luc[11:16]} {_nb(f'ngày {luc[8:10]}/{luc[5:7]}')}"   # S3 (K-TB3): lỗi từ hôm trước
    if loai == "ocung_vuot":
        return f"Ổ cứng máy chủ dùng {gt}%, quá {_nb(f'ngưỡng {ng}%')}"
    if loai == "swap_vuot_nguong":
        return f"Máy chủ dùng tệp hoán đổi {_nb(f'{gt} MB')}, quá {_nb(f'{ng} MB')}"
    if loai == "capnhat_xong":   # QĐ666 dòng 16
        return f"Đã lên bản {sau}"
    if loai == "banmoi":
        return f"Có bản mới {sau}"
    if loai == "quayve_loi":   # QĐ219 A4, A5
        from maychu.hethong import antoan
        q = antoan.quay_ve_loi_gan(luc=sau)
        return q["chu_chuong"] if q else "Quay về bản trước chưa được"
    if loai in ("cli_nang", "cli_loi"):   # QĐ271 Z20 dòng 14, 15 (chữ đã duyệt)
        from maychu.hethong.mohinh import nangcli
        goi, ban, *giu = sau.split(":")
        ten = nangcli.TEN_GOI.get(goi, goi)
        if loai == "cli_nang":
            return f"Đã nâng {ten} lên {ban}"
        if giu and giu[0] == "goi":   # QĐ307 dòng 15b: về bản trong gói; không đọc được số thì câu không số
            ve = f"{giu[1]} trong gói" if len(giu) > 1 and giu[1] else "trong gói"
        else:
            ve = giu[0] if giu and giu[0] not in ("", "None") else "trong gói"
        return f"{ten} {ban} chưa đạt kiểm thử, đã về bản {ve}"
    if loai == "cli_defer_loi":   # R21 cột A (TẠM P22-CHU / P19-CHU)
        from maychu.hethong.mohinh import nangcli
        goi, tn, ban = (sau.split(":") + ["", ""])[:3]
        return CHU_DEFER.format(cong_cu=nangcli.TEN_GOI.get(goi, goi), ban=ban, tinh_nang=TINH_NANG_DEFER.get(tn, tn))
    if loai == "cli_o":   # QĐ307 dòng 18 (số đo lúc kiểm, cách ghi như lớp 1 ổ trống)
        from maychu.hethong import antoan
        from maychu.hethong.mohinh import nangcli
        goi, ban = (sau.split(":") + [""])[:2]
        return (f"Chưa nâng {nangcli.TEN_GOI.get(goi, goi)} lên {ban}: ổ trống còn {antoan.chu_dungluong(_so(gt))},"
                f" cần {antoan.chu_dungluong(_so(ng))}. Dọn ổ máy chủ; phần mềm tự thử lại lúc {nangcli.GIO_KIEM:02d}:00.")
    if loai == "cli_mang":   # QĐ307 dòng 19
        from maychu.hethong.mohinh import nangcli
        return ("Chưa kiểm được bản mới của công cụ AI: không kết nối được máy chủ của hãng. Công cụ AI vẫn chạy bản"
                f" đang dùng; phần mềm tự thử lại lúc {nangcli.GIO_KIEM:02d}:00.")
    if loai == "drive_nen":   # QĐ262 nguyên văn: "Bản sao Drive sau cập nhật {bản} chưa lên: {k}/07 tệp, đã thử 03 lần"
        return (f"Bản sao Drive sau cập nhật {sau} chưa lên: {_so(gt):02d}/{_so(ng):02d} tệp,"
                f" đã thử {_nb(f'{SO_LAN_BAO_DRIVE:02d} lần')}")
    if loai == "dangnhap_2lop_tat":   # QĐ397 bảng chữ màn 09 dòng 12
        from maychu.hethong.taikhoan import nguoidung
        return nguoidung.CHU_2LOP["chuong"]
    if loai == "capnhat_kiem":   # QĐ218 dòng 47: "Kiểm sau cập nhật bản 0.3.0: lịch chạy nền chưa bật"
        from maychu.hethong import capnhat
        ly = next((x["kiem"]["chu"].split(" · ", 1)[-1] for x in capnhat.lich_su() if x["ban"] == sau and x.get("kiem")), "")
        return f"Kiểm sau cập nhật bản {sau}: {ly}" if ly else f"Kiểm sau cập nhật bản {sau} chưa đạt"
    if loai == "token_truocsau":   # T10-14 dòng 1 (TẠM CHU_TS)
        return CHU_TS["tin1"].format(ban=sau.split(":", 1)[0])
    if loai == "tenmien_doi":   # QĐ662 dòng 1; khóa tenmien_doi:<mới>:<cũ>
        moi, _, cu = sau.partition(":")
        return "Đã bỏ tên miền riêng" if not moi else "Đã đổi tên miền riêng" if cu else "Đã đặt tên miền riêng"
    if loai == "muigio_doi":   # khóa muigio_doi:<tên thông số>:<mới>:<cũ>
        ten, _, gt_mg = sau.partition(":")
        if ten == "muigio_doisoat":   # TẠM tới 0.12.0 (0.10.0 chưa có nút đổi – CPO)
            return f"Đã đổi múi giờ đối soát sang {gt_mg.partition(':')[0]}"
        return "Đã đổi múi giờ"   # QĐ662 (1)
    return "Có cảnh báo mới"


_ULID_MS = 10   # 10 ký tự đầu mã ULID = mili giây lúc tạo (maso.tao) – không phải ngày
_DA_GHI_HONG: set[str] = set()   # khóa hỏng đã ghi nhật ký máy (01 lần / khóa, chuông hỏi lại mỗi 60 giây)


def _moi(d: dict, moc: str | None, moc_ma: str | None) -> bool:
    """Tin mới = tạo sau lần bấm "Đọc hết". Giờ lưu tới giây; cùng giây thì so mili giây trong mã ULID (10 ký tự đầu) –
    tin tạo cùng mili giây tính là mới (thà báo lại còn hơn mất tin) – QA lượt 04 (b)."""
    if not moc:
        return True
    luc = d["tao_luc"] or ""
    if luc[:19] != moc[:19] or not moc_ma or len(moc_ma) != 26 or len(d["id"] or "") != 26:
        return luc > moc
    return d["id"][:_ULID_MS] >= moc_ma[:_ULID_MS]


def _ts_so(v) -> str:
    return CHU_TS["trong"] if v is None else _so_cham(v)


def _ts_doi(a, b) -> str:
    """" (giảm 27%)" – trống khi 01 kỳ chưa chia được hoặc kỳ trước = 0; số dính chữ bằng dấu cách không ngắt."""
    if a is None or b is None or not a:
        return ""
    p = round(abs(b - a) / a * 100)
    return " (" + _nb(CHU_TS["giam" if b < a else "tang"].format(p=p)) + ")"


def _dong2(loai: str, khoa: str, d: dict | None = None, thumuc: Path | None = None) -> dict:
    """QĐ662 dòng 2 của tin sự kiện. Tên miền: chữ đủ ở máy chủ. Múi giờ: trả `mg` = [cũ, mới] + mã nước để giao diện ghi
    tên múi theo QĐ652 ("Việt Nam – Hồ Chí Minh (UTC+7)" – tên nước tiếng Việt do trình duyệt dịch, như ngăn Chung)."""
    if loai == "hoc_boqua":   # T124-13 – T8-27 dòng 2 (QĐ854): tên bộ não · số mục
        return {"phu": CHU_HOC_BOQUA["tin2"].format(ten=_ten_bonao(khoa.split(":", 1)[1], thumuc), m=_dem((d or {}).get("giatri")))}
    if loai == "tep_hong":
        x = d["tep"]
        return {"phu": CHU_TEP_HONG["phu_ai" if x["vai"] == "ai" and x["ten"] else "phu"].format(cuoc=d["cuoc_ten"]), "cuoc": x["cuoc"]}
    if loai == "nap_trung":
        return {"phu": _ten_tep_lo(khoa.split(":", 1)[1], thumuc)}
    if loai == "token_truocsau":   # T10-14 dòng 2 (TẠM CHU_TS): Trò chuyện AI a → b token mỗi lượt (giảm x%) · Việc nền c → d (tăng y%)
        from maychu.hethong.mohinh import truocsau
        k = truocsau.doc_khoa(khoa)
        (a, b), (c, d) = k["tc"], k["vn"]
        return {"phu": CHU_TS["tin2"].format(a=_ts_so(a), b=_ts_so(b), pa=_ts_doi(a, b), c=_ts_so(c), d=_ts_so(d), pb=_ts_doi(c, d)).replace(" token mỗi lượt", _nb(" token mỗi lượt")).replace(" → ", _nb(" → "))}
    if loai == "tenmien_doi":
        from maychu.hethong.caidat import tenmien
        moi, _, cu = khoa.split(":", 1)[1].partition(":")
        goc = tenmien.ten_goc() or ""
        if not moi:
            return {"phu": f"{cu} → chỉ còn tên gốc {goc}" if cu else ""}
        return {"phu": f"{cu} → {moi}" if cu else f"{moi} · tên gốc {goc} vẫn dùng được"}
    if loai == "muigio_doi":
        ten, _, gt = khoa.split(":", 1)[1].partition(":")
        moi, _, cu = gt.partition(":")
        if ten != "muigio_doisoat" and cu:
            from maychu.dulieu import muigio
            qg = muigio.quoc_gia()
            return {"mg": [cu, moi], "qg": {k: qg[k] for k in (cu, moi) if k in qg}}
    return {}


def danh_sach(nguoi_id: str | None = None, thumuc: Path | None = None) -> dict:
    """Ngăn Thông báo (Z7b): dòng D03 còn mở qua `loc_quyen`; nhóm Mới (sau mốc đọc) rồi Đã xem, còn mở; trong nhóm
    đỏ → vàng → xanh rồi mới trước. Số trên chuông = số dòng Mới."""
    moc, moc_ma = thongso.doc_moc(thumuc)
    tat = thongso.doc_loai_tat(thumuc)   # QĐ553 (5): loại đã tắt vẫn có trong bảng, không cộng số, không kêu
    cot = ("id", "khoa_chongtrung", "nguong", "giatri", "bang_nguon", "dong_nguon_id", "tao_luc")
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        dong = [dict(zip(cot, r)) for r in cn.execute(
            f"SELECT {', '.join(cot)} FROM canhbao WHERE loai = 'sukien' AND trangthai IN {CON_MO}")]
    finally:
        cn.close()
    # QĐ718: chủ, trạng thái cuộc của tin công cụ lạ đọc TRƯỚC `loc_quyen` để mã cuộc chỉ ra danh sách qua lọc quyền
    cuoc = _cuoc([d["dong_nguon_id"] for d in dong if (d["khoa_chongtrung"] or "").startswith("congcu_la:")
                  and d["bang_nguon"] == "hoithoai" and d["dong_nguon_id"]], thumuc)
    for d in dong:
        if d["bang_nguon"] == "hoithoai" and d["dong_nguon_id"] in cuoc:
            d["cuoc_chu"], d["cuoc_tt"] = cuoc[d["dong_nguon_id"]]
            d["cuoc_co"] = True
    dong = loc_quyen(nguoi_id, _doc_tep_hong(dong, thumuc))
    da_doc = _da_doc(_nguoi_a18(nguoi_id, thumuc), thumuc) if nguoi_id else set()   # T11-01 (QĐ794): D05 theo người
    ten_khoa = _ten_khoa(thumuc) if any((d["khoa_chongtrung"] or "").startswith("khoa_") for d in dong) else {}
    gio_sl = _gio_saoluu([d["dong_nguon_id"] for d in dong if d["khoa_chongtrung"] == "saoluu_loi" and d["dong_nguon_id"]], thumuc)
    ten_ng = _ten_nguoi([d["dong_nguon_id"] for d in dong if (d["khoa_chongtrung"] or "").startswith("hoso_vuot:")
                         and d["dong_nguon_id"]], thumuc)
    ds = []
    for d in dong:
        khoa = d["khoa_chongtrung"] or ""
        loai = khoa.split(":", 1)[0]
        muc, icon, di, cuon, noi = LOAI.get(loai, ("do", "circle-alert", "03", None, "Bảng điều hành"))
        try:   # QA lượt 04 (a): 01 dòng sai định dạng khóa không làm hỏng cả chuông – bỏ qua dòng đó, ghi nhật ký máy
            chu, d2 = _chu(loai, khoa, d, ten_khoa, gio_sl, ten_ng), _dong2(loai, khoa, d, thumuc)
        except Exception:
            if khoa not in _DA_GHI_HONG:
                _DA_GHI_HONG.add(khoa)
                log.warning("Bỏ qua tin chuông sai định dạng khóa: %s", khoa, exc_info=True)
            continue
        if loai == "congcu_la":   # QĐ718 F05-15: màn đích theo nguồn
            di, noi, them = _dich_congcu_la(d)
            d2 = {**d2, **them}
        ds.append({"id": d["id"], "loai": loai, "muc": muc, "icon": icon, "di": di, "cuon": cuon, "noi": noi,
                   "chu": chu, **d2, "luc": d["tao_luc"], "moi": _moi(d, moc, moc_ma) and d["id"] not in da_doc,
                   "tat": loai in tat and muc != "do"})
    ds.sort(key=lambda x: x["luc"] or "", reverse=True)
    ds.sort(key=lambda x: (not x["moi"], THU_TU_MUC[x["muc"]]))
    return {"ds": ds, "so_moi": sum(1 for x in ds if x["moi"] and not x["tat"]), "moc_doc": moc}


# ---------------- T11-01 – bấm 01 tin = đã đọc tin đó (QĐ794; CDA KT-QD794) ----------------
# Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/main.py
# 20873–20886 `/inbox/read` 01 tin, server/inbox.py 228–238 `danh_dau_doc` – theo QĐ471, QĐ798 viết lại theo bảng D05
# `canhbao_doc` có sẵn (0 bảng, 0 cột, 0 chỉ mục mới). "Mới" = sau mốc "Đọc hết" (P01, QĐ165) VÀ chưa có dòng D05 của người đó.
NGAY_GIU_DOC = 30   # PTD-06: dòng "ai đọc tin nào lúc nào" là dữ liệu cá nhân, xóa sau 30 ngày


def _nguoi_a18(nguoidung_id: str | None, thumuc: Path | None = None) -> str | None:
    """Mã A18 của tài khoản (F01 `nguoi_id`) khi dòng A18 còn có – khóa ngoại D05 (CDA KT-QD794 (3)); chưa nối → None."""
    ma = hoso.ma_a18(nguoidung_id, thumuc)
    if not ma:
        return None
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return ma if cn.execute("SELECT 1 FROM nguoi WHERE id = ?", (ma,)).fetchone() else None
    finally:
        cn.close()


def _da_doc(nguoi_a18: str | None, thumuc: Path | None = None) -> set[str]:
    if not nguoi_a18:
        return set()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return {r[0] for r in cn.execute("SELECT canhbao_id FROM canhbao_doc WHERE nguoi_id = ?", (nguoi_a18,))}
    finally:
        cn.close()


def doc_1(canhbao_id: str, nguoidung_id: str, thumuc: Path | None = None) -> dict | None:
    """Bấm 01 tin ở chuông → ghi đã đọc tin đó cho người bấm; trả {ok, so_moi} như `/inbox/read` trả {ok, unread}.
    Tin người đó không thấy (không có, đã đóng, `loc_quyen` bỏ, khóa sai định dạng) → None: API 404, không lộ tin có tồn tại
    (CDA (4)). Tài khoản chưa nối A18 → 0 dòng ghi, vẫn trả số. Gọi lại không thêm dòng (UNIQUE, như `danh_dau_doc`)."""
    tb = danh_sach(nguoidung_id, thumuc)
    if not any(x["id"] == canhbao_id for x in tb["ds"]):
        return None
    a18 = _nguoi_a18(nguoidung_id, thumuc)
    if a18:
        cn = ketnoi.mo("Dulieu_Chinh", thumuc)
        try:
            cn.execute("INSERT OR IGNORE INTO canhbao_doc (id, canhbao_id, nguoi_id, doc_luc) VALUES (?, ?, ?, ?)",
                       (maso.tao(), canhbao_id, a18, _bay_gio()))
        finally:
            cn.close()
        tb = danh_sach(nguoidung_id, thumuc)
    return {"ok": True, "so_moi": tb["so_moi"]}


def don_doc(ngay: int = NGAY_GIU_DOC, thumuc: Path | None = None) -> int:
    """Lịch vòng giờ: xóa dòng D05 có `doc_luc` quá `ngay` ngày (PTD-06; CDA (7)). Giờ lưu cùng độ lệch +07:00 nên so chuỗi."""
    moc = muigio.gio_luu(muigio.bay() - timedelta(days=ngay))
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return cn.execute("DELETE FROM canhbao_doc WHERE doc_luc < ?", (moc,)).rowcount
    finally:
        cn.close()
