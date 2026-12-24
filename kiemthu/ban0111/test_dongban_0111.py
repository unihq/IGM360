"""Bài kiểm 0.11.1 – đóng bản (QĐ790, anh 07/12/2026 19:33 "Duyệt cột A" ảnh 474): VERSION 0.11.1 + mục THAYDOI anh duyệt lưu
cùng 01 lần ("Bản 0.11.1"); 0.11.1 không nâng lược đồ (giữ bản 5), "Nâng dữ liệu: không", dòng Tóm tắt dưới 50 ký tự, 08 dòng có
gì mới; mục 0.11.0 vẫn đọc được ngay sau. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.11.2 (đóng bản): VERSION lên 0.11.2 – đọc VERSION, THAYDOI ở mốc main 0.11.1 (cùng cách test_dongban_0110); câu kiểm giữ
# nguyên; bản 0.11.2 kiểm ở kiemthu/ban0112/test_dongban_0112.py
MOC_0111 = "213e1fc"


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0111 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0111)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0111(unittest.TestCase):
    def test_version_0111(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.11.1")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.11.1", "0.11.0"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"], "Gọi AI bằng giọng, mức suy nghĩ theo loại việc")   # chữ anh duyệt QĐ790
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual(len(muc["dong"]), 8)

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0111), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
