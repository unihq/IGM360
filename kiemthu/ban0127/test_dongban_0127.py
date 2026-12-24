"""Bài kiểm 0.12.7 – đóng bản (QĐ886 "Có gì mới" anh duyệt nguyên văn 02 dòng): VERSION 0.12.7 + mục THAYDOI (Tóm tắt
+ 02 dòng). "Nâng dữ liệu: không" – 0 bảng, 0 cột, lược đồ giữ bản 5. Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0);
mục 0.12.6 đọc được ngay sau; lượt 0.12.6 → 0.12.7 không nâng dữ liệu. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.8 (QĐ902): VERSION lên 0.12.8 – đọc VERSION, THAYDOI ở mốc main 0.12.7 (cùng cách test_dongban_0126); câu kiểm giữ
# nguyên; bản 0.12.8 kiểm ở kiemthu/ban0128/test_dongban_0128.py
MOC_0127 = "b9b60b9"
TOMTAT = 'Bộ mã chung gọn nhóm danh mục'
DONG = ['Màn Bộ mã chung (máy tính và điện thoại): bấm tên nhóm danh mục để mở hoặc thu; mở 01 nhóm thì nhóm khác thu, nhóm chứa danh mục đang chọn tự mở.', 'Bỏ nhóm Tỷ giá khỏi Bộ mã chung (vào Tỷ giá từ thanh trái); các nhóm đánh số lại 01–07.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0127 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0127)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0127(unittest.TestCase):
    def test_version_0127(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.7")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.7", "0.12.6"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Bộ mã chung, tỷ giá Vietcombank")
        self.assertFalse(capnhat.co_nang_dulieu("0.12.6", "0.12.7", ds))   # 0.12.6 → 0.12.7 không nâng dữ liệu
        self.assertTrue(capnhat.co_nang_dulieu("0.12.5", "0.12.7", ds))    # từ 0.12.5 vẫn qua lượt nâng của 0.12.6

    def test_luoc_do_giu_ban_5(self):   # 0 bảng, 0 cột mới
        self.assertEqual(phienban_luocdo(self, MOC_0127), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
