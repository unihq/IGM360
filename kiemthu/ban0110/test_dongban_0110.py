"""Bài kiểm 0.11.0 – đóng bản (QĐ780): VERSION 0.11.0 + mục THAYDOI anh duyệt lưu cùng 01 lần ("Bản 0.11.0"); 0.11.0 không
nâng lược đồ (giữ bản 5), "Nâng dữ liệu: không", dòng Tóm tắt dưới 50 chữ cái, có dòng có gì mới. 0 CLI thật, 0 mạng.
"""
import unittest
from pathlib import Path

from maychu.dulieu import khoitao
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]


class DongBan0110(unittest.TestCase):
    def test_version_0110(self):
        self.assertEqual((GOC / "VERSION").read_text(encoding="utf-8").strip(), "0.11.0")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi((GOC / "THAYDOI.md").read_text(encoding="utf-8"))
        self.assertEqual(ds[0]["ban"], "0.11.0")   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertTrue(muc["tomtat"] and len(muc["tomtat"]) < 50)
        self.assertTrue(muc["dong"])   # có dòng có gì mới

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(khoitao.PHIENBAN_LUOCDO, 5)


if __name__ == "__main__":
    unittest.main()
