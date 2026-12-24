"""Bài kiểm 0.11.2 – đóng bản (QĐ800, anh 09/12/2026 15:16 "Duyệt cột A"): VERSION 0.11.2 + mục THAYDOI anh duyệt
(Tóm tắt R4, 06 dòng có gì mới) lưu cùng 01 lần ("Bản 0.11.2"); 0.11.2 không nâng lược đồ (giữ bản 5), "Nâng dữ liệu: không", dòng
Tóm tắt dưới 50 ký tự, 06 dòng có gì mới, cụm từ giữ liền bằng dấu cách không ngắt (U+00A0); mục 0.11.1 vẫn đọc được ngay sau.
0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.0 (đóng bản): VERSION lên 0.12.0 – đọc VERSION, THAYDOI ở mốc main 0.11.2 (cùng cách test_dongban_0111); câu kiểm giữ
# nguyên; bản 0.12.0 kiểm ở kiemthu/ban0120/test_dongban_0120.py
MOC_0112 = "5eca070"
TOMTAT = "Đã\u00a0đọc từng\u00a0tin\u00a0chuông, linh\u00a0vật đổi\u00a0mép, nhớ\u00a0chỗ"


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0112 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0112)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0112(unittest.TestCase):
    def test_version_0112(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.11.2")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.11.2", "0.11.1"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"], TOMTAT)   # chữ anh duyệt QĐ800 R4
        self.assertLess(len(muc["tomtat"]), 50)   # dưới 50 ký tự, cùng luật ngay06 test_suagiaodien_u2
        self.assertEqual(len(muc["dong"]), 6)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền (CDO 106/106 khổ)
        self.assertEqual(ds[1]["tomtat"], "Gọi AI bằng giọng, mức suy nghĩ theo loại việc")

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0112), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
