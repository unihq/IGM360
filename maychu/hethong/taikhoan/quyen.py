"""Quyền theo màn (0.11.0 PD22; QĐ637, QĐ141, QĐ144).

01 hàm duy nhất `duoc_phep(p, loai, ma, thaotac)` cho mọi đường của màn 27 "Kỹ năng, quy tắc" (A10–A15): danh sách,
chi tiết (`xem`), tải thân tệp (`xuat`), tải lên / Ngừng / Trả về (`sua`). Đường gọi không tự so `vaitro`.

GĐ 1 chỉ có tài khoản Chủ (`taikhoan/nguoidung.py` 55 – `"vaitro": "chu"`) nên đúng khi `vaitro == 'chu'`.
GĐ 2 đọc F08 `quyen_vaitro` (`maychu/dulieu/luocdo/Baomat.sql`) TẠI ĐÚNG HÀM NÀY: Chủ cấp `xem`, `xuat` cho vai trò khác;
`sua` của màn 27 chỉ Chủ, không cấp được (QĐ637).
"""

THAO_TAC = ("xem", "xuat", "sua")
CHI_CHU = {("man", "27", "sua")}   # QĐ637: tải lên, Ngừng, Trả về bản trước – chỉ Chủ, không cấp cho vai trò khác


def la_chu(p: dict | None) -> bool:
    return bool(p) and p.get("vaitro") == "chu"


def duoc_phep(p: dict | None, loai: str, ma: str, thaotac: str) -> bool:
    """`p` = phiên đăng nhập (`phien.tim`); `loai` = 'man'; `ma` = số màn ('27'); `thaotac` ∈ xem / xuat / sua.
    Thao tác lạ → không được. GĐ 1: chỉ Chủ được mọi thao tác."""
    if thaotac not in THAO_TAC or not p:
        return False
    if (loai, str(ma), thaotac) in CHI_CHU:
        return la_chu(p)
    return la_chu(p)   # GĐ 2: đọc F08 `quyen_vaitro` theo vai trò của `p` tại đây
