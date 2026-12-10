"""Bài kiểm 0.12.0 T120-05 (QĐ803, QĐ807; CPO KH-0120 bổ sung 2 theo QA BDK-0120 (1)): gọi giọng ChatGPT Live gặp tài
khoản bị hãng khóa.

- Lúc bắt tay: `realtime/error` mang câu khóa → ngắt RIÊNG tài khoản đó (G06 `ngung`, 01 F04, 01 chuông `tk_khoa`), trả
  503 dung_co_ban như lỗi Live cũ (0 mã lỗi mới, hợp đồng 02 đầu không đổi); KHÔNG mở lại app-server dù câu có 401.
- Giữa cuộc: `realtime/error` mang câu khóa → kết thúc cuộc như lỗi cũ + ngắt tài khoản.
- Lần gọi sau: chọn nguồn bỏ tài khoản `ngung` (`nangcli.tk_da_noi` lọc `trangthai`) → không mở app-server cho tài khoản bị khóa.
- Lỗi thường (webrtc failed) không ngắt.
app-server giả `kiemthu/ban0111/as_live_gia.py` (kịch bản `khoa`) – 0 CLI thật, 0 mạng; dữ liệu thư mục tạm.
"""
import unittest

from kiemthu.ban0111.test_t1011b_goi_batay import NenLive
from kiemthu.ban0112.test_t1106_goi_loi401 import chay_han
from maychu.dulieu import ketnoi
from maychu.hethong.giamsat import thongbao
from maychu.hethong.giong import goi

CAU_KHOA = "Realtime error: This organization has been disabled."


class KiemGiongKhoa(NenLive):
    def tien_trinh(self) -> int:
        return len([f for f in self.ghi.glob("*.jsonl") if f.name != "phat.jsonl"])

    def tt(self, ma="goi_chatgpt_02"):
        r = self.sql("SELECT trangthai FROM nguon_ai WHERE ma = ?", (ma,), "Viecnen")
        return r[0][0] if r else None

    def f04(self):
        return self.sql("SELECT thamso_tomtat, ketqua FROM nhatky_thaotac WHERE congcu = 'congai' AND lenhcon = 'khoa_tk'",
                        tep="Nhatky")

    def chuong(self):
        return [x["chu"] for x in thongbao.danh_sach(thumuc=self.dl)["ds"] if x["loai"] == "tk_khoa"]

    def test_bat_tay_gap_khoa_ngat_khong_thu_lai_401(self):
        self.kb = "khoa"
        self.assertEqual(self.loi("dung_co_ban", chay_han, self, self.goi_).http, 503)
        self.assertEqual(self.tien_trinh(), 1)                            # câu có 401 nhưng là khóa → không mở lại
        self.assertEqual(sum(1 for x in self.nhan() if x.get("method") == "thread/realtime/start"), 1)
        self.assertEqual(self.tt(), "ngung")
        self.assertEqual(self.f04(), [("goi_chatgpt_02", "bichan")])
        self.assertEqual(len(self.chuong()), 1)
        self.assertIn("Tài khoản 2", self.chuong()[0])
        self.assertEqual([r[0] for r in self.sql("SELECT trangthai FROM cuoc_goi")], ["loi"])
        self.assertNotIn(self.ng, goi._THEO_NGUOI)
        # lần gọi sau: không còn tài khoản nào dùng được → chưa bật, không mở app-server
        self.assertEqual(self.loi("chua_duoc_bat", self.goi_).http, 503)
        self.assertEqual(self.tien_trinh(), 1)

    def test_giua_cuoc_gap_khoa(self):
        kq = chay_han(self, self.goi_)
        self.phat({"method": "thread/realtime/error", "params": {"threadId": "$T", "message": CAU_KHOA}})
        self.assertTrue(self.cho(lambda: self.h12(kq["cuoc_id"])["tt"] == "loi"))
        self.assertTrue(self.cho(lambda: self.tt() == "ngung"))
        self.assertEqual(len(self.f04()), 1)
        self.assertEqual(len(self.chuong()), 1)

    def test_loi_thuong_khong_ngat(self):
        self.kb = "loi_sdp"
        self.loi("dung_co_ban", chay_han, self, self.goi_)
        self.assertEqual(self.tt(), "dung")
        self.assertEqual((self.f04(), self.chuong()), ([], []))


if __name__ == "__main__":
    unittest.main()
