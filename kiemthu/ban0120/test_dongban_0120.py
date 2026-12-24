"""Bài kiểm 0.12.0 – đóng bản (QĐ808, anh 10/12/2026 14:42 "Duyệt, gộp" ảnh 496): VERSION 0.12.0 + mục THAYDOI anh duyệt
(Tóm tắt, 03 dòng có gì mới) lưu cùng 01 lần ("Bản 0.12.0"); 0.12.0 không nâng lược đồ (giữ bản 5, 0 cột), "Nâng dữ liệu: không",
dòng Tóm tắt dưới 50 ký tự, cụm từ giữ liền bằng dấu cách không ngắt (U+00A0); mục 0.11.2 vẫn đọc được ngay sau; 02 icon anh giữ
(lock, power) hết TẠM. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.1 (QĐ816): VERSION lên 0.12.1 – đọc VERSION, THAYDOI ở mốc main 0.12.0 (cùng cách test_dongban_0112); câu kiểm giữ
# nguyên; bản 0.12.1 kiểm ở kiemthu/ban0121/test_dongban_0121.py
MOC_0120 = "69f41e7"
TOMTAT = "Tự\u00a0ngắt tài\u00a0khoản\u00a0AI bị\u00a0hãng\u00a0khóa"
DONG = [   # nguyên văn ảnh 496 (QĐ808), bỏ dấu cách không ngắt để so
    "Hãng báo khóa 01 tài khoản AI thì phần mềm tự ngắt riêng tài khoản đó, các tài khoản khác vẫn chạy; chuông báo 01 lần.",
    "Thẻ tài khoản ở Mô hình AI hiện nhãn vàng \"Hãng khóa\" và giờ ngắt; nhờ hãng mở khóa rồi bấm \"Bật lại\" (chỉ Chủ).",
    "Gọi bằng giọng cũng không dùng tài khoản đang bị ngắt.",
]


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0120 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0120)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0120(unittest.TestCase):
    def test_version_0120(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.0")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.0", "0.11.2"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"], TOMTAT)   # chữ anh duyệt QĐ808
        self.assertLess(len(muc["tomtat"]), 50)   # dưới 50 ký tự, cùng luật ngay06 test_suagiaodien_u2
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Đã đọc từng tin chuông, linh vật đổi mép, nhớ chỗ")

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0120), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này

    def test_icon_het_tam(self):   # QĐ808: 02 icon anh giữ
        tb = (GOC / "maychu/hethong/giamsat/thongbao.py").read_text(encoding="utf-8")
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertIn("Lucide `lock` (anh giữ, QĐ808)", tb)
        self.assertIn("icon `power` (anh giữ, QĐ808)", js)
        self.assertNotIn("`lock` (TẠM", tb)
        self.assertNotIn("`power` TẠM", js)


if __name__ == "__main__":
    unittest.main()
