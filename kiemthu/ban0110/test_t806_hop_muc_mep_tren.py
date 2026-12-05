"""Bài kiểm 0.11.0 P17 T8-06 – lỗi L1 (CDO SOAT-T806-GD-KQ 05/12/2026 @2788269): ở 390, cuộc ngắn, hộp mức (cao 300 sau khi thêm
hàng Trả lời nhanh + P17-23) mở lên trên bị thanh đầu cuộc `#p08 .tc-dau` (dính trên) che tiêu đề "Mức suy nghĩ".
Cách sửa (CDO đã đo trước): `hdKeo` – đỉnh hộp < đáy thanh đầu + 08 và dưới nút đủ chỗ (đáy nút + 06 + cao hộp ≤ cao cửa sổ − 08)
→ mở xuống: bottom auto, top calc(100% + 6px). Không đủ chỗ dưới → giữ mở lên. 1440 (không bị che) → không đổi.
Chạy `hdKeo` thật của app.js bằng node với phần tử giả (0 trình duyệt, 0 máy chủ).
"""
import json
import subprocess
import unittest
from pathlib import Path

from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, NODE

APP = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js"


def ham_hdkeo() -> str:
    js = APP.read_text(encoding="utf-8")
    i = js.index("function hdKeo(e) {")
    return js[i:js.index("\nfunction hdDong()", i)]


def chay(cao_cua_so: int, hop: tuple, nut_day: float, dau_day: float, rong: int = 390) -> dict:
    """hop = (top, right, cao) của hộp lúc đang mở lên; trả style hộp sau hdKeo."""
    js = ("const innerWidth = %d, innerHeight = %d;\n" % (rong, cao_cua_so)
          + "const dau = {getBoundingClientRect: () => ({bottom: %s})};\n" % dau_day
          + "const $ = s => s === '#p08 .tc-dau' ? dau : null;\n"
          + "const n = {style: {}, getBoundingClientRect: () => ({top: %s, right: %s, height: %s})};\n" % hop
          + "const nut = {getBoundingClientRect: () => ({bottom: %s})};\n" % nut_day
          + "const e = {querySelector: s => s === '.tc-noi' ? n : s === 'button' ? nut : null};\n"
          + ham_hdkeo() + "\nhdKeo(e); console.log(JSON.stringify(n.style));\n")
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(CO_NODE, "cần node")
class KiemHopMucMepTren(unittest.TestCase):
    def test_390_bi_che_thi_mo_xuong(self):
        s = chay(844, (14.5, 300, 300), nut_day=365, dau_day=109)                     # số đo CDO: đỉnh 14,5 < đáy thanh 109
        self.assertEqual((s.get("bottom"), s.get("top")), ("auto", "calc(100% + 6px)"))

    def test_khong_du_cho_duoi_giu_mo_len(self):
        s = chay(844, (14.5, 300, 300), nut_day=600, dau_day=109)                     # 600 + 6 + 300 > 844 − 8
        self.assertNotIn("top", s)
        self.assertNotIn("bottom", s)

    def test_1440_khong_bi_che_khong_doi(self):
        s = chay(900, (584.5, 900, 266.5), nut_day=851, dau_day=60, rong=1440)
        self.assertEqual(s, {})

    def test_tran_phai_van_keo_trai(self):
        s = chay(844, (200, 420, 300), nut_day=600, dau_day=109)
        self.assertEqual(s, {"left": "-38px"})


if __name__ == "__main__":
    unittest.main()
