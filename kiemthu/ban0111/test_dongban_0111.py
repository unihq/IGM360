"""Bài kiểm 0.11.1 – đóng bản (QĐ790, anh 07/12/2026 19:33 "Duyệt cột A" ảnh 474): VERSION 0.11.1 + mục THAYDOI anh duyệt lưu
cùng 01 lần ("Bản 0.11.1"); 0.11.1 không nâng lược đồ (giữ bản 5), "Nâng dữ liệu: không", dòng Tóm tắt dưới 50 chữ cái, 08 dòng có
gì mới; mục 0.11.0 vẫn đọc được ngay sau. 0 CLI thật, 0 mạng.
"""
import unittest
from pathlib import Path

from maychu.dulieu import khoitao
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]


class DongBan0111(unittest.TestCase):
    def test_version_0111(self):
        self.assertEqual((GOC / "VERSION").read_text(encoding="utf-8").strip(), "0.11.1")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi((GOC / "THAYDOI.md").read_text(encoding="utf-8"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.11.1", "0.11.0"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"], "Gọi AI bằng giọng, mức suy nghĩ theo loại việc")   # chữ anh duyệt QĐ790
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual(len(muc["dong"]), 8)

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(khoitao.PHIENBAN_LUOCDO, 5)


if __name__ == "__main__":
    unittest.main()
