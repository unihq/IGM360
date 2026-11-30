"""Bài kiểm 0.11.0 P21 – T4-08 F2 (QA SOAT-PD0110f-QA F2; PD113; học cách vẽ chữ AI chỉ bằng `textContent` / thoát chữ):
VIẾT TRƯỚC PD113. Thân, `ten`, `mota`, `khinao`, mã, dòng lỗi, mẫu cảnh báo do AI soạn là DỮ LIỆU – thẻ đề xuất kỹ năng hiện đúng dạng
chữ (`<script>`, `<img src=x onerror=…>`, `</div><button>`, `&lt;`), 0 phần tử mới trong thẻ, 0 mã chạy; khối trước / sau thoát chữ
TRƯỚC khi bọc `<ins>` / `<del>`.
"""
import re
import unittest
from html.parser import HTMLParser

from kiemthu.ban0110.khung_p21 import CO_NODE, MA_DX, chay_dxk, dx_a40, js, tin_dxk

DOC = ["<script>alert(1)</script>", "<img src=x onerror=alert(2)>", "</div><button>bam</button>", "&lt;b&gt;"]
BUNG = " ".join(DOC)


class Dem(HTMLParser):
    """Đếm thẻ HTML THẬT (đã phân tích) – chữ đã thoát không thành thẻ."""

    def __init__(self):
        super().__init__()
        self.the, self.thuoc = [], []

    def handle_starttag(self, tag, attrs):
        self.the.append(tag)
        self.thuoc += [k for k, _ in attrs]


def dem(h: str) -> Dem:
    d = Dem()
    d.feed(h)
    return d


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemF2(unittest.TestCase):
    def ve(self, tin, dx=None, la_chu=True) -> str:
        mo = f"D.dxk = {{{js(MA_DX)}: {js(dx)}}}; " if dx else ""
        return chay_dxk(f"D.vaiTro = {js('chu' if la_chu else 'nhanvien')}; {mo}D.dxkMo = {{{js(MA_DX)}: true}};"
                        f" console.log(JSON.stringify(tinHtml({js(tin)})));")

    def kiem_sach(self, h: str):
        d = dem(h)
        self.assertNotIn("script", d.the)
        self.assertNotIn("img", d.the)
        self.assertFalse([k for k in d.thuoc if k.startswith("on")], d.thuoc)          # 0 thuộc tính chạy mã
        # nút trong thẻ chỉ là nút của thẻ (có data-dxk-…) – nút chữ AI không thành phần tử
        self.assertEqual(len(re.findall(r"<button(?![^>]*data-dxk-)", h)), 0, h)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", h)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", h)
        self.assertIn("&lt;/div&gt;&lt;button&gt;bam&lt;/button&gt;", h)
        self.assertIn("&amp;lt;b&amp;gt;", h)                                          # "&lt;" AI soạn hiện đúng dạng chữ

    def test_pd113_thoat_chu_tao_moi(self):
        dx = dx_a40(ten=BUNG, mota=BUNG, khinao=BUNG, than="# T\n\n" + BUNG + "\n", ma="soan-thu")
        h = self.ve(tin_dxk(ten=BUNG), dx)
        self.kiem_sach(h)
        self.assertGreaterEqual(h.count("&lt;script&gt;alert(1)&lt;/script&gt;"), 2)  # tên (dòng K04) + thân

    def test_pd113_thoat_chu_nang_cap_truoc_sau(self):
        so = [{"truong": "Thân", "truoc": [["-", "Bước cũ " + BUNG]], "sau": [["+", "Bước mới " + BUNG]]},
              {"truong": "mota", "truoc": [["=", "Mô tả "], ["-", "cũ"]], "sau": [["=", "Mô tả "], ["+", BUNG]]}]
        dx = dx_a40(kieu_dx="nangcap", phienban_goc=2, so=so, than_giu=False)
        dx.pop("than")
        h = self.ve(tin_dxk(kieu_dx="nangcap", ten=BUNG), dx)
        self.kiem_sach(h)
        ins = re.findall(r"<ins>(.*?)</ins>", h, re.S)
        self.assertTrue(ins)
        self.assertTrue(all("<script" not in x and "<img" not in x for x in ins))
        self.assertTrue(any("&lt;script&gt;" in x for x in ins))                       # thoát TRƯỚC khi bọc <ins>
        self.assertTrue(any("&lt;script&gt;" in x for x in re.findall(r"<del>(.*?)</del>", h, re.S)))

    def test_pd113_thoat_chu_loi_canh_bao(self):
        dx = dx_a40(loi=[{"dong": 3, "ma_loi": "mota_dai", "chu": BUNG, "cach_sua": BUNG}], duyet_duoc=False,
                    canh_bao=[{"loai": "duong_tep", "so": 1, "mau": [BUNG]}, {"loai": "tep_chay", "so": 1, "mau": [".ps1"]},
                              {"loai": "dia_chi_web", "so": 1, "mau": [BUNG]}])
        h = self.ve(tin_dxk(so_loi=1), dx)
        self.kiem_sach(h)

    def test_pd113_thoat_chu_trang_thai_gon(self):
        # thẻ gọn (đã lưu / từ chối / không phải Chủ / khối thứ 02) – tên AI soạn cũng thoát chữ
        for tt in ("da_luu", "tu_choi"):
            with self.subTest(tt):
                h = self.ve(tin_dxk(tt, ten=BUNG, ma="soan-thu"))
                self.assertNotIn("script", dem(h).the)
                self.assertIn("&lt;script&gt;", h)
        h = self.ve(tin_dxk(ten=BUNG, bao="khoi_thu_hai", so_khoi=2), dx_a40(ten=BUNG), la_chu=False)
        self.assertNotIn("script", dem(h).the)
        self.assertEqual(len(re.findall(r"<button(?![^>]*data-dxk-)", h)), 0)
