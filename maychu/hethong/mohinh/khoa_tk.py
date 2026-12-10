"""0.12.0 (QĐ803, QĐ807; CDA phiếu 24 mục 6.3): tài khoản AI bị hãng KHÓA.

T120-01 – nhận câu khóa. Hãng báo đã khóa 01 tài khoản (vi phạm điều khoản, tài khoản / tổ chức bị vô hiệu) thì câu đó chỉ
được tin khi nằm trong LỖI của công cụ AI: dòng `error` / `turn.failed` của Codex, dòng `result` lỗi và stderr của Claude
Code, thân lỗi HTTP của khóa API, tin `realtime/error` của gọi giọng. KHÔNG BAO GIỜ đọc câu trả lời: câu trả lời có thể mang
chữ khách, thư, trang web viết, nên không ai ngắt được tài khoản bằng cách bắt AI nhắc lại câu khóa (điều kiện CDA). Hết hạn
mức, mất đăng nhập không phải khóa. Dòng nói về máy chủ MCP là tài khoản của máy chủ đó, không phải tài khoản gói.

Nguồn (QĐ802 cách C, MIT – tailieu/Songuongoc.md mục 0.12.0, tailieu/Giayphep_Benthuba.md): mẫu câu khóa, cách quét từng dòng
trong 2.000 ký tự đầu, bỏ dòng MCP – chép gần nguyên. Khác mã gốc: QĐ803 chọn A – chỉ ngắt ĐÚNG 01 tài khoản (mã gốc ngắt cả
thẻ gói), trạng thái nằm ở G06 `nguon_ai.trangthai` (không tệp trạng thái riêng).
"""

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
