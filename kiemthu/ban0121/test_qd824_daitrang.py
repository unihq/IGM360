"""Bài kiểm 0.12.1b QĐ824 – danh sách trang ảnh quét gộp trang liền nhau thành dải (anh "C. Gộp dải" ảnh 512, 11/12/2026 08:07).

- "1–40, 42, 45–78": đủ mọi trang, câu QĐ699 giữ nguyên, 0 chữ mới; mỗi dải 01 cụm không ngắt (Quychuan 121): hai bên gạch nối
  có ký tự nối không ngắt U+2060 (trình duyệt được xuống dòng sau "–" nếu không có).
- 02 chỗ: thẻ tệp Trò chuyện / ghi chú bóc (docchu, câu anh_quet) + ngăn kho (app.js câu QĐ821).
- Máy chủ đọc lại ghi chú (kho._trang_quet, CDA QĐ824): đọc cả dạng cũ (danh sách) và dạng dải, bung dải có trần a ≤ b ≤ 300,
  vẫn lấy câu khớp cuối; ghi chú bị cắt 500 ký tự giữa câu → không có trang quét (0 lỗi).
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from maychu.dulieu import kho
from maychu.hethong.mohinh import docchu

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
N = "⁠–⁠"   # gạch nối giữ liền 01 cụm


class KiemGopDai(unittest.TestCase):
    def test_khoi(self):
        self.assertEqual(docchu.gop_dai(list(range(1, 41)) + [42] + list(range(45, 79))), f"1{N}40, 42, 45{N}78")

    def test_xen_ke(self):
        self.assertEqual(docchu.gop_dai([1, 3, 5, 7]), "1, 3, 5, 7")

    def test_mot_trang(self):
        self.assertEqual(docchu.gop_dai([9]), "9")

    def test_hai_trang_lien(self):
        self.assertEqual(docchu.gop_dai([3, 4]), f"3{N}4")

    def test_khong_thu_tu_trung(self):
        self.assertEqual(docchu.gop_dai([5, 2, 3, 3, 1]), f"1{N}3, 5")

    def test_boc_pdf_that(self):   # đường thật: docchu.boc → câu QĐ699 có dải
        d = Path(tempfile.mkdtemp())
        try:
            p = d / "a.pdf"
            p.write_bytes(pdf_mau([None, None, None, "Trang co chu du dai de doc duoc", None]))
            kq = docchu.boc(p, "Hoso.pdf")
            self.assertEqual(kq["bao"], [docchu.CHU_DINHKEM["anh_quet"].format(ten="Hoso.pdf", trang=f"1{N}3, 5")])
            self.assertEqual(kho._trang_quet(kq["bao"][0]), [1, 2, 3, 5])   # ngăn kho đọc lại đúng
        finally:
            shutil.rmtree(d, ignore_errors=True)


class KiemDocLaiGhiChu(unittest.TestCase):   # CDA QĐ824
    def cau(self, trang, ten="x.pdf"):
        return docchu.CHU_DINHKEM["anh_quet"].format(ten=ten, trang=trang)

    def test_dang_cu(self):
        self.assertEqual(kho._trang_quet(self.cau("2, 4")), [2, 4])

    def test_dang_dai(self):
        self.assertEqual(kho._trang_quet(self.cau(f"1{N}40")), list(range(1, 41)))

    def test_tron_dai_trang_le(self):
        self.assertEqual(kho._trang_quet(self.cau(f"1{N}3, 7, 9{N}10")), [1, 2, 3, 7, 9, 10])

    def test_gach_thuong(self):
        self.assertEqual(kho._trang_quet(self.cau("4-6")), [4, 5, 6])

    def test_dai_nguoc_qua_tran_bo(self):
        self.assertEqual(kho._trang_quet(self.cau(f"9{N}3, 12, 250{N}400, 301")), [12])

    def test_lay_cau_cuoi(self):
        gc = self.cau(f"1{N}99", ten=f"gia: trang 1{N}99 là ảnh quét, chưa đọc được chữ..pdf") + "; " + self.cau(f"2{N}3")
        self.assertEqual(kho._trang_quet(gc), [2, 3])

    def test_cat_500(self):   # ghi chú cắt 500 ký tự giữa câu → không có trang quét, 0 lỗi
        gc = kho._gon_ghichu("x" * 480 + "; " + self.cau(", ".join(str(i) for i in range(1, 60))))
        self.assertLessEqual(len(gc), 500)
        self.assertEqual(kho._trang_quet(gc), [])


@unittest.skipUnless(shutil.which("node"), "máy không có node")
class KiemNganKho(unittest.TestCase):   # app.js câu QĐ821 dùng khnDai
    @classmethod
    def setUpClass(cls):
        cls.js = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")

    def chay(self, ds):
        a = self.js.index("const khnDai = ")
        ma = self.js[a:self.js.index("join(', '); };", a) + 14] + "\nprocess.stdout.write(JSON.stringify(khnDai(" + json.dumps(ds) + ")));"
        r = subprocess.run(["node", "-e", ma], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_giong_may_chu(self):
        for ds in (list(range(1, 41)) + [42] + list(range(45, 79)), [1, 3, 5, 7], [9], [3, 4], [5, 2, 3, 3, 1]):
            self.assertEqual(self.chay(ds), docchu.gop_dai(ds))

    def test_cau_dung_khndai(self):
        self.assertIn("trang: esc(khnDai(x.trang_quet))", self.js)


if __name__ == "__main__":
    unittest.main()
