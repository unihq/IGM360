"""Bài kiểm 0.11.0 – G14 (L01-0110, QA lượt A P0–P2; QĐ681 (4)): bài ngay06/test_congai không ghi vào thư mục đăng nhập thật.

Ảnh sản phẩm đặt CLAUDE_CONFIG_DIR=/home/igm/.claude (Dockerfile 92, QĐ173). Trước khi sửa, setUp của NenCongAI không bỏ biến
này → CLI giả (CLAUDE_GIA, dòng 24) ghi cau_cuoi.txt vào thư mục thật. Bài này chạy lại 02 bài đã đỏ trong ảnh với biến đặt
sẵn trỏ tới 01 thư mục "ngoài" → bài vẫn xanh, thư mục ngoài 0 tệp, biến được trả lại sau bài.
"""
import os
import tempfile
import unittest
from pathlib import Path

from kiemthu.ngay06 import test_congai as tc


# 02 bài gốc nằm trong 20 lỗi Windows đã biết (CLI giả là kịch bản shell – WinError 193); chuẩn là máy GitHub Linux + ảnh sản phẩm
@unittest.skipIf(os.name == "nt", "CLI giả kịch bản shell chỉ chạy trên Linux (bài gốc thuộc 20 lỗi Windows đã biết)")
class G14BienDangNhap(unittest.TestCase):
    def test_g14_khong_ghi_thumuc_dangnhap_that(self):
        cu = os.environ.get("CLAUDE_CONFIG_DIR")
        with tempfile.TemporaryDirectory() as ngoai:
            os.environ["CLAUDE_CONFIG_DIR"] = ngoai
            try:
                bo = unittest.TestSuite()
                for ten in ("test_goi_claude_ghi_g04_va_han_muc", "test_tro_chuyen_luu_hoi_thoai"):
                    lop = next(v for v in vars(tc).values() if isinstance(v, type) and issubclass(v, unittest.TestCase) and hasattr(v, ten))
                    bo.addTest(lop(ten))
                kq = unittest.TestResult()
                bo.run(kq)
                self.assertEqual(kq.testsRun, 2)
                self.assertTrue(kq.wasSuccessful(), [str(x[1])[-300:] for x in kq.failures + kq.errors])
                self.assertEqual(sorted(p.name for p in Path(ngoai).rglob("*")), [], "CLI giả ghi vào thư mục đăng nhập thật")
                self.assertEqual(os.environ.get("CLAUDE_CONFIG_DIR"), ngoai)   # tearDown trả lại biến
            finally:
                os.environ.pop("CLAUDE_CONFIG_DIR", None) if cu is None else os.environ.__setitem__("CLAUDE_CONFIG_DIR", cu)


if __name__ == "__main__":
    unittest.main()
