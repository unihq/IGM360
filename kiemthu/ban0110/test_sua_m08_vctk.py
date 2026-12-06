"""Bài tự chặn SUA-M08-VCTK (CPO 06/12/2026; QĐ681 (4); QĐ770, QĐ774).

Lỗi đã gặp: (1) ca M08 chỉ đo thẻ chưa có tài khoản – tài khoản đã nối vẽ trong khung .vc-tk (SUA-M13-UT) không được đo;
(2) phép đếm từ trong mã chạy ở trang viết một gạch ngược trong chuỗi mẫu, thành /s+/ (tách theo chữ s) → số từ luôn 01,
"chữ vỡ từng từ" không bao giờ đỏ (đo thật 06/12: mọi ô "tu": 1).
"""
import importlib.util
import re
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
CA = GOC / "kiemthu" / "giaodien" / "ca_giaodien.mjs"


def nap():
    sp = importlib.util.spec_from_file_location("maythu_ci_m08", GOC / "kiemthu" / "giaodien" / "maythu_ci.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def o(dong, tu):
    return {"rong": 80, "dong": dong, "tu": tu, "vo_tung_tu": tu > 1 and dong >= tu}


class KiemM08Vctk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = nap()
        cls.chu = CA.read_text(encoding="utf-8")

    def ca(self, vc):
        return self.m.cham("M08", {"ten": "M08_tk", "kho": "1024x768", "gt": {"vc": vc}})

    def test_ca_m08_tk_co_du_lieu_tai_khoan(self):   # ca M08_tk vào màn 13 với dữ liệu mẫu có tài khoản đã nối, đo bằng DO_M08
        self.assertRegex(self.chu, r"ten: 'M08_tk'[^\n]*truoc: NOI\(MO\('13'\), DAT_TTD\('truoc'\)\)[^\n]*do: DO_M08")
        i = self.chu.index("const DO_M08")
        than = self.chu[i:self.chu.index("})()`;", i)]
        self.assertIn("#ds-nguonai .vc-tk", than)
        self.assertIn(".vc-ten > b", than)
        self.assertIn(".vc-tt > .phu", than)

    def test_dem_tu_khong_mot_gach_nguoc(self):   # mã chạy ở trang: lối tắt \s \d \w phải viết 02 gạch ngược trong chuỗi mẫu
        mot = re.findall(r"(?<!\\)\\[sdwSDW]", self.chu)
        self.assertEqual(mot, [], "lối tắt một gạch ngược trong ca_giaodien.mjs – trong chuỗi mẫu thành chữ thường")

    def test_cham_dat(self):
        vc = [{"tk": t, "ten": o(1, 3), "tt": o(1, 4)} for t in ("claude:1", "claude:2", "chatgpt:1", "chatgpt:2")]
        self.assertEqual(self.ca(vc), [])

    def test_cham_vo_tung_tu(self):
        vc = [{"tk": "claude:1", "ten": o(1, 3), "tt": o(4, 4)}, {"tk": "chatgpt:1", "ten": o(3, 3), "tt": o(1, 4)}]
        kq = self.ca(vc)
        self.assertEqual(len(kq), 2, kq)
        self.assertTrue(all("chữ vỡ từng từ" in x for x in kq), kq)

    def test_cham_thieu_khung_hoac_dong(self):   # ca rỗng (0 khung / thiếu 01 gói / thiếu dòng) phải đỏ, không đạt "vì không có gì để đo"
        self.assertTrue(self.ca([]))
        self.assertTrue(self.ca([{"tk": "claude:1", "ten": o(1, 3), "tt": o(1, 4)}]))
        self.assertTrue(self.ca([{"tk": "claude:1", "ten": None, "tt": o(1, 4)}, {"tk": "chatgpt:1", "ten": o(1, 3), "tt": o(1, 4)}]))


if __name__ == "__main__":
    unittest.main()
