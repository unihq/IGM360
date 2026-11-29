"""H14 `phien_cli` – mã phiên CLI của lượt trò chuyện đang chờ duyệt ghi tệp (0.11.0 P19 PD80, PD81; PTD-22 4.1 R9).

Người ghi đầu tiên của H14 (`Viecnen.sql` 316–325). 01 hàm ghi, 01 hàm đọc, 01 hàm đóng:
- `ghi`: 01 dòng khi lượt dừng chờ – `doituong_loai` 'hoithoai', `doituong_id` mã cuộc H07, `nguon_ai_id`, `loai` 'claude',
  `ma_phien` = `session_id`, `gan_luc`; `dong_luc` NULL.
- `dong`: `dong_luc` ghi 01 lần, 01 chiều (`WHERE id = ? AND dong_luc IS NULL`), không sửa cột khác.
- `ma_phien` KHÔNG ra trình duyệt (không vào `phu_json`, không vào đầu ra API).
"""
from maychu.dulieu import ketnoi, maso, muigio

COT = ("id", "doituong_loai", "doituong_id", "nguon_ai_id", "loai", "ma_phien", "gan_luc", "dong_luc")


def ghi(hoithoai_id: str, nguon_ai_id: str | None, ma_phien: str, thumuc=None) -> str:
    ma = maso.tao()
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        cn.execute("INSERT INTO phien_cli (id, doituong_loai, doituong_id, nguon_ai_id, loai, ma_phien, gan_luc, dong_luc)"
                   " VALUES (?, 'hoithoai', ?, ?, 'claude', ?, ?, NULL)",
                   (ma, hoithoai_id, nguon_ai_id, ma_phien, muigio.gio_luu()))
    finally:
        cn.close()
    return ma


def mo_cua(hoithoai_id: str, thumuc=None) -> dict | None:
    """Dòng H14 còn mở (chưa `dong_luc`) mới nhất của 01 cuộc – tin xin duyệt đang chờ của cuộc đó (01 lúc chỉ 01 tin chờ:
    tin mới gửi đóng tin chờ cũ – PD81)."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = cn.execute(f"SELECT {', '.join(COT)} FROM phien_cli WHERE doituong_loai = 'hoithoai' AND doituong_id = ?"
                       " AND dong_luc IS NULL ORDER BY gan_luc DESC, rowid DESC LIMIT 1", (hoithoai_id,)).fetchone()
    finally:
        cn.close()
    return dict(zip(COT, r)) if r else None


def dong(ma: str, thumuc=None) -> bool:
    """R9: `dong_luc` 01 lần, 01 chiều. Trả True khi vừa đóng."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        return cn.execute("UPDATE phien_cli SET dong_luc = ? WHERE id = ? AND dong_luc IS NULL",
                          (muigio.gio_luu(), ma)).rowcount == 1
    finally:
        cn.close()
