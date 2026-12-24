"""Bài kiểm 0.11.0 – đóng bản (QĐ780): VERSION 0.11.0 + mục THAYDOI anh duyệt lưu cùng 01 lần ("Bản 0.11.0"); 0.11.0 không
nâng lược đồ (giữ bản 5), "Nâng dữ liệu: không", dòng Tóm tắt dưới 50 ký tự, có dòng có gì mới. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.11.1 (QĐ790 đóng bản): VERSION lên 0.11.1 – đọc VERSION, THAYDOI ở mốc main 0.11.0 (cùng cách test_p6_dongban pd23);
# câu kiểm giữ nguyên; bản 0.11.1 kiểm ở kiemthu/ban0111/test_dongban_0111.py
MOC_0110 = "7c87300"


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0110 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0110)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0110(unittest.TestCase):
    def test_version_0110(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.11.0")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual(ds[0]["ban"], "0.11.0")   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertTrue(muc["tomtat"] and len(muc["tomtat"]) < 50)
        self.assertTrue(muc["dong"])   # có dòng có gì mới

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0110), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
