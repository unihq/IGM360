"""T129-S06, S08 (QĐ1034): khung giữa trang của tệp đã ghi, tệp đang đọc lại; mở, đóng thanh bên thì màn đang mở xếp lại. Số giả, tên giả, 0 mạng, 0 trình duyệt."""
import json
import re
import shutil
import subprocess
import threading
import unittest
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NenBang
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129r3_man03 import APP
from maychu.hethong import bocuc, doctep
from maychu.hethong.mohinh import bannhin

DA = {"trangthai": "da_ghi", "nhap": None, "doc_lai": True, "da_ghi": {"so_dong": 21, "luc": "2026-12-22T08:30:00+07:00"}}


def doc_man(d):
    return " ".join(chu(ve(d))).replace("\u00a0", " ").replace("\u2060", "")


class KiemGiuaTrang(unittest.TestCase):
    def test_tep_da_ghi_khong_bao_chua_ghi(self):
        """Đã ghi 21 dòng thì giữa trang không nói "chưa ghi số liệu nào", dù kết quả đọc theo bản cũ, AI lỗi hay hết hạn mức; chưa ghi thì vẫn nói."""
        for them in ({}, {"ly_do": "ai_loi"}, {"ly_do": "het_hanmuc"}, {"ly_do": "het_hanmuc", "dung_lai_luc": "2026-12-22T14:30:00+07:00"}):
            with self.subTest(them):
                c = doc_man(DA | them)
                self.assertNotIn("chưa ghi số liệu nào", c)
                for x in ("Bản gốc đã lưu.", "Đã ghi 21 dòng", "Đọc lại"):
                    self.assertIn(x, c)
                self.assertEqual("Chưa đọc xong tệp" in c, them.get("ly_do") == "ai_loi", c)
                self.assertEqual("Gói AI dùng lại được lúc 14:30" in c, "dung_lai_luc" in them)
                if them:
                    self.assertIn("Bản gốc đã lưu, chưa ghi số liệu nào.", doc_man({"trangthai": "giu", "doc_lai": True} | them))


class KiemDocLai(NenBang):
    def test_dang_doc_lai_khong_bao_cho_toi_luot(self):
        """Tệp đã ghi, đang đọc lại: máy chủ nêu đủ số giây và bước như lần đọc đầu, màn hiện 03 bước; chưa bắt đầu đọc thì vẫn báo chờ tới lượt."""
        lo, cho, vao = self.nap_bang([("2026-12-14", "Shop A", 100, 5)]), threading.Event(), threading.Event()
        self.addCleanup(cho.set)
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        self.goi.clear()

        def cham():
            vao.set()
            cho.wait(20)
            return "hỏng"
        with mock.patch.object(bannhin, "BAN_CHE", bannhin.BAN_CHE + 1), mock.patch.object(bocuc, "tim", return_value=None), mock.patch.object(doctep, "_chep_lai", return_value=False), self.ai(cham, "hỏng", "hỏng"):
            c = doc_man(self.xem(lo))
            self.assertIn("Đã ghi Bản gốc đã lưu. Đọc lại Đã ghi 01 dòng", c)
            self.assertEqual(self.bam(lo).status_code, 200)
            self.assertTrue(vao.wait(20))
            m = self.xem(lo)
            self.assertEqual((m["trangthai"], m["nhap"], m["buoc"], m.get("da_chay") in range(20)), ("da_ghi", "dangdoc", "ai_doc", True))
            c = doc_man(m)
            self.assertNotIn("Đang chờ tới lượt đọc", c)
            self.assertRegex(c, r"AI đang đọc tệp Đã lưu bản gốc AI đọc tệp ·\s*\d\d:\d\d Kiểm số")
            cho.set()
            doctep.cho_nen(30)
        self.assertIn("Đang chờ tới lượt đọc", doc_man({"trangthai": "dangdoc", "doc_lai": False}))


class KiemThanhBen(unittest.TestCase):
    def test_bam_thanh_ben_thi_man_dang_mo_xep_lai(self):
        """Bấm thu, mở thanh bên: vẽ khung xong thì báo đổi cỡ, để mọi màn xếp lại theo đúng đường của lúc đổi cỡ cửa sổ."""
        nd = shutil.which("node")
        if not nd:
            self.skipTest("máy không có node")
        nhanh = re.search(r"\n  else if \('thu' in d\) (.*)", APP)[1]
        ma = ("const S = {thu: 0}, NHAT = [], ve = () => NHAT.push('ve' + S.thu), dispatchEvent = e => NHAT.push(e.type);\n"
              "const bam = () => { " + nhanh + "\n ve(); }; bam(); bam(); console.log(JSON.stringify(NHAT));")
        r = subprocess.run([nd, "-"], input=ma, capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        self.assertEqual(json.loads(r.stdout), ["ve1", "resize", "ve0", "resize"])


if __name__ == "__main__":
    unittest.main()
