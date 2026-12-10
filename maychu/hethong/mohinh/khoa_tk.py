"""0.12.0 (QĐ803, QĐ807; CDA phiếu 24 mục 6.3): tài khoản AI bị hãng KHÓA.

T120-01 – nhận câu khóa. Hãng báo đã khóa 01 tài khoản (vi phạm điều khoản, tài khoản / tổ chức bị vô hiệu) thì câu đó chỉ
được tin khi nằm trong LỖI của công cụ AI: dòng `error` / `turn.failed` của Codex, dòng `result` lỗi và stderr của Claude
Code, thân lỗi HTTP của khóa API, tin `realtime/error` của gọi giọng. KHÔNG BAO GIỜ đọc câu trả lời: câu trả lời có thể mang
chữ khách, thư, trang web viết, nên không ai ngắt được tài khoản bằng cách bắt AI nhắc lại câu khóa (điều kiện CDA). Hết hạn
mức, mất đăng nhập không phải khóa. Dòng nói về máy chủ MCP là tài khoản của máy chủ đó, không phải tài khoản gói.

Nguồn (QĐ802 cách C, MIT – tailieu/Songuongoc.md mục 0.12.0, tailieu/Giayphep_Benthuba.md): mẫu câu khóa, cách quét từng dòng
trong 2.000 ký tự đầu, bỏ dòng MCP – chép gần nguyên. Khác mã gốc: QĐ803 chọn A – chỉ ngắt ĐÚNG 01 tài khoản (mã gốc ngắt cả
thẻ gói), trạng thái nằm ở G06 `nguon_ai.trangthai` (không tệp trạng thái riêng).

T120-02 – ngắt. Nơi bắt `TaiKhoanBiKhoa` biết tài khoản nào thì gọi `ngat`: G06 `nguon_ai.trangthai` = `ngung` cho ĐÚNG
dòng đó (cột có sẵn, 0 cột mới; giữ `uutien` để bật lại đứng nguyên chỗ; không đăng xuất, không xóa phiên – khác "Gỡ tài
khoản"), 01 dòng F04, 01 tin chuông `tk_khoa:<mã nguồn>` (D03). Câu lệnh đổi trạng thái có điều kiện `trangthai = 'dung'`
nên 02 lượt cùng gặp khóa chỉ 01 lượt ghi F04 + mở chuông. Ghi `ngung` TRƯỚC, mở chuông SAU (02 tệp dữ liệu khác nhau, không
chung 01 giao dịch): mở chuông lỗi thì tài khoản vẫn không chạy (an toàn), F04 vẫn có dòng. Lượt sau chọn nguồn theo
`trangthai = 'dung'` (`congai._nguon`, `nangcli.tk_da_noi`) nên tự bỏ qua, nhớ qua khởi động lại. Bật lại: Chủ bấm ở màn Mô
hình AI (T120-03).
"""
import logging
import re

log = logging.getLogger("igm360.khoa_tk")
TIEN_TO = "tk_khoa:"   # khóa chống trùng tin chuông D03 – KHÔNG bắt đầu bằng "khoa_" (tiền tố đó là tin Khóa hết hạn)

# Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/plan_ban.py
# `_PATTERNS`, `_NOT_THE_PLAN`, `ERROR_SCAN_CHARS`, `is_ban_error` – chép gần nguyên theo QĐ802 cách C, đổi tên tiếng Việt không dấu.
# Câu hãng in khi khóa tài khoản, chữ thường, khớp trong 01 dòng. 02 câu đầu: câu Google người dùng chép lên diễn đàn của
# Google (12/2026); OpenAI gọi tài khoản bị vô hiệu là `account_deactivated`; API Anthropic báo "This organization has been
# disabled." (theo mã gốc; câu báo khóa gói Claude Code, gói ChatGPT thật chưa đối chiếu được – chưa có tài khoản bị khóa).
MAU_KHOA = (
    "disabled in this account for violation of terms of service",
    "submit an appeal to continue using this product",
    "account_deactivated", "account has been deactivated",
    "organization has been disabled",
)
KHONG_PHAI_GOI = ("mcp",)
SO_KY_TU_QUET = 2000


def la_loi_khoa(chu) -> bool:
    """Lỗi CỦA CÔNG CỤ AI có báo hãng đã khóa tài khoản không. Không bao giờ đưa câu trả lời vào đây."""
    tho = str(chu or "").strip()
    if not tho:
        return False
    for dong in tho[:SO_KY_TU_QUET].lower().splitlines():
        if any(x in dong for x in KHONG_PHAI_GOI):
            continue
        if any(m in dong for m in MAU_KHOA):
            return True
    return False


class TaiKhoanBiKhoa(Exception):
    """Hãng đã khóa tài khoản đang gọi. Nơi bắt biết tài khoản nào thì ngắt riêng tài khoản đó (T120-02)."""
    def __init__(self, loi):
        super().__init__(str(loi or "")[:300])
        self.loi = str(loi or "")


def kiem(*loi) -> None:
    """Gặp câu khóa trong 01 chuỗi lỗi → TaiKhoanBiKhoa. Gọi TRƯỚC khi xét hết hạn mức (câu khóa có thể chứa số 429)."""
    for x in loi:
        if la_loi_khoa(x):
            raise TaiKhoanBiKhoa(x)


def ngat(ma_nguon: str, loi, thumuc=None) -> bool:
    """Ngắt riêng 01 tài khoản bị hãng khóa. True khi lần này mới ngắt (đã ghi F04, mở chuông); đã ngắt rồi / mã nguồn lạ → False.
    Tài khoản gói chưa có dòng G06 (tài khoản 01 đăng nhập lúc cài máy) thì tạo dòng trước. Lỗi ghi F04 / chuông không làm
    hỏng lượt đang chạy (lượt vẫn chuyển sang tài khoản kế)."""
    from maychu.dulieu import ketnoi
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        d = cn.execute("SELECT id FROM nguon_ai WHERE ma = ?", (ma_nguon,)).fetchone()
    finally:
        cn.close()
    if d:
        nid = d[0]
    else:
        m = re.fullmatch(r"goi_(claude|chatgpt)_(\d\d)", ma_nguon or "")
        if not m:
            return False
        from maychu.hethong.mohinh import dangnhap_goi
        nid = dangnhap_goi.ghi_nguon(m.group(1), int(m.group(2)), thumuc)
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        so = cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ? AND trangthai = 'dung'", (nid,)).rowcount
    finally:
        cn.close()
    if not so:
        return False
    log.warning("Hãng khóa tài khoản %s: đã ngắt riêng tài khoản này", ma_nguon)
    try:   # chữ lỗi qua `che_loi` (che mã dài hạn, khóa, Bearer, JWT; bỏ ký tự điều khiển; ≤ 300 ký tự – CDA KT-QD799)
        from maychu.hethong import nhatky
        from maychu.hethong.kekhoa.che import che_loi
        nhatky.ghi("congai", "khoa_tk", ma_nguon, ketqua="bichan", lydo=che_loi(loi), thumuc=thumuc)
    except Exception:  # noqa: BLE001
        log.exception("Ghi F04 tài khoản bị khóa lỗi")
    try:
        from maychu.hethong.giamsat import thongbao
        thongbao.bao_tk_khoa(ma_nguon, nid, thumuc)
    except Exception:  # noqa: BLE001
        log.exception("Mở chuông tài khoản bị khóa lỗi")
    return True


def dang_khoa(thumuc=None) -> dict:
    """{mã nguồn: giờ ngắt} của tài khoản đang có tin chuông `tk_khoa:` còn mở – dấu hiệu "Hãng khóa" (khác "Đã gỡ")."""
    from maychu.hethong.giamsat import thongbao
    return thongbao.ds_tk_khoa(thumuc)


def bat_lai(ma_nguon: str, nguoi: str, thumuc=None) -> dict:
    """T120-03: Chủ bấm "Bật lại" ở màn Mô hình AI. Chỉ tài khoản đang "Hãng khóa" (tin `tk_khoa` còn mở; "Đã gỡ" thì không –
    gỡ rồi phải kết nối lại). G06 `ngung` → `dung`, GIỮ `uutien` (đứng nguyên chỗ trong thứ tự dùng), đóng tin chuông, F04
    kèm người bấm. Hãng còn khóa thì lượt AI kế tiếp gặp lại câu khóa và `ngat` lần nữa (01 F04 + 01 chuông mới).
    → {"ok", "ma", "taikhoan"} | {"loi": "khong_khoa"}."""
    from maychu.dulieu import ketnoi
    from maychu.hethong.giamsat import thongbao
    if ma_nguon not in dang_khoa(thumuc):
        return {"loi": "khong_khoa"}
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        cn.execute("UPDATE nguon_ai SET trangthai = 'dung' WHERE ma = ? AND trangthai = 'ngung'", (ma_nguon,))
    finally:
        cn.close()
    thongbao.dong_tk_khoa(ma_nguon, "batlai", thumuc)
    from maychu.hethong import nhatky
    nhatky.ghi("mohinh", "batlai", ma_nguon, nguoi_id=nguoi, thumuc=thumuc)
    m = re.fullmatch(r"goi_(claude|chatgpt)_(\d\d)", ma_nguon)
    return {"ok": True, "ma": ma_nguon, "taikhoan": int(m.group(2)) if m else None}


def dong(ma_nguon: str, lydo: str, thumuc=None) -> None:
    """T120-03: Gỡ tài khoản / đăng nhập lại → đóng tin `tk_khoa` (tài khoản thành "Đã gỡ" / dùng lại). Lỗi không chặn việc chính."""
    try:
        from maychu.hethong.giamsat import thongbao
        thongbao.dong_tk_khoa(ma_nguon, lydo, thumuc)
    except Exception:  # noqa: BLE001
        log.exception("Đóng tin chuông tài khoản bị khóa lỗi")
