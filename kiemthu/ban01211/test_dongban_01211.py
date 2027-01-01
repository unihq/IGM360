"""Bài kiểm 0.12.11 – đóng bản (QĐ1214, QĐ1222: "Có gì mới" anh duyệt nguyên văn): VERSION 0.12.11 + mục THAYDOI (Tóm tắt + 02 dòng).
"Nâng dữ liệu: không" – lược đồ giữ bản 6. 0 CLI thật, 0 mạng.
"""
import unittest
from pathlib import Path

from maychu.dulieu import khoitao
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
TOMTAT = 'Sửa lỗi ghi số khi bấm “Ghi nhận phần đã rõ”'
DONG = [
    'Sửa lỗi bấm “Ghi nhận phần đã rõ” khi câu trả lời còn trong ô hoặc chưa áp dụng thì số vẫn được ghi theo cách hiểu cũ, ví dụ số ghi theo nghìn chưa nhân nghìn.',
    'Sửa lỗi câu trả lời đã gõ bị mất khi bấm nút này.',
]


class DongBan01211(unittest.TestCase):
    def test_version_01211(self):
        self.assertEqual((GOC / "VERSION").read_text(encoding="utf-8").strip(), "0.12.11")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi((GOC / "THAYDOI.md").read_text(encoding="utf-8"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.11", "0.12.10"])          # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"], TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual(muc["dong"], DONG)
        self.assertFalse(capnhat.co_nang_dulieu("0.12.10", "0.12.11", ds))
        self.assertTrue(capnhat.co_nang_dulieu("0.12.8", "0.12.11", ds), "đi từ bản cũ hơn thì vẫn có nâng dữ liệu của 0.12.9")

    def test_luoc_do_giu_ban_6(self):
        self.assertEqual(khoitao.PHIENBAN_LUOCDO, 6)


if __name__ == "__main__":
    unittest.main()
