"""Bài kiểm 0.11.0 P13 T3-07 – PD43 (QĐ560 (2), QĐ563 phương án A′; QA Q2-33): câu không cần tra web KHÔNG gửi 02 công cụ
web (WebSearch, WebFetch). Quy tắc máy chủ, 0 lượt AI (`loc_cau.can_tra_web`): gõ "tra web" → gửi; khớp mẫu CHẶN (đường
dẫn, dữ liệu sống, nguồn ngoài, tệp, việc làm hộ, câu nối…) → gửi; khớp mẫu CHO (chào, giải thích, viết, dịch / tóm tắt,
tính toán) → không gửi; không chắc → GỬI (chỉ sai theo hướng tốn thêm token). Lượt trò chuyện xét CÂU HỎI MỚI
(`cau_kn`), không xét lịch sử ghép trong câu. CLI giả (`_chay`), 0 gọi thật.
"""
import unittest
from unittest import mock

from maychu.dulieu import maso
from maychu.hethong.mohinh import congai, loc_cau
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap, co

CAN = ("tỷ giá MYR tuần này", "Giá vàng hôm nay bao nhiêu?", "tin tức mới nhất về thuế TMĐT", "xem giúp https://abc.vn/a",
       "tìm giúp mình nhà cung cấp bao bì", "ok làm đi", "tra web giúp định nghĩa lợi nhuận gộp", "Tra Web: chào bạn",
       "doanh thu tháng này của shop", "", "lên kế hoạch tuần sau cho đội")
KHONG = ("chào bạn", "Xin chào", "cảm ơn em nhé", "giải thích lợi nhuận gộp là gì", "viết lại đoạn này cho gọn: hàng về chậm",
         "dịch sang tiếng Anh: cảm ơn quý khách", "tính 15% của 2.400.000", "vì sao phải kiểm kê kho định kỳ")
WEB = "Read,Grep,Glob,WebSearch,WebFetch"
KHONG_WEB = "Read,Grep,Glob"


class KiemLocCau(unittest.TestCase):
    def test_cau_can_tra_web(self):
        for c in CAN:
            self.assertTrue(loc_cau.can_tra_web(c), c)

    def test_cau_khong_can(self):
        for c in KHONG:
            self.assertFalse(loc_cau.can_tra_web(c), c)

    def test_bo_dau_chu_d(self):
        self.assertEqual(loc_cau.bo_dau("Đặt Lịch  HỌP"), "dat lich hop")    # "đ" không tự rã khi bỏ dấu
        self.assertTrue(loc_cau.can_tra_web("đặt lịch họp với nhà cung cấp"))   # việc làm hộ → gửi


class KiemPD43(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def goi(self, cau, cau_kn=None, **k):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi(cau, loai_viec="trochuyen", ma_luot=maso.tao(), cau_kn=cau_kn, **k)
        return self.lenh[-1]

    def test_pd43_chao_khong_web(self):
        l = self.goi("chào bạn")
        self.assertEqual(co(l, "--tools"), KHONG_WEB)
        self.assertEqual(co(l, "--allowedTools"), KHONG_WEB)
        self.assertNotIn("WebSearch", " ".join(l))
        self.assertNotIn("WebFetch", " ".join(l))
        self.assertNotIn("--max-turns", l)                                   # vẫn là lượt trò chuyện (Read trong thư mục lượt)

    def test_pd43_ty_gia_co_web(self):
        l = self.goi("tỷ giá MYR tuần này")                                  # câu của ban077/test_y36.py
        self.assertEqual(co(l, "--tools"), WEB)
        self.assertEqual(co(l, "--allowedTools"), WEB)

    def test_pd43_xet_cau_hoi_moi_khong_xet_lich_su(self):
        ls = "Các lượt trước của cuộc trò chuyện:\nNgười dùng: tỷ giá MYR tuần này\n\nTrợ lý: 5.600\n\nCâu hỏi tiếp:\n"
        self.assertEqual(co(self.goi(ls + "chào bạn", cau_kn="chào bạn"), "--tools"), KHONG_WEB)
        self.assertEqual(co(self.goi(ls + "giá vàng hôm nay", cau_kn="giá vàng hôm nay"), "--tools"), WEB)

    def test_pd43_lenh_tra_web(self):
        self.assertEqual(co(self.goi("tra web: chào bạn"), "--tools"), WEB)   # gõ "tra web" luôn gửi (QĐ563, QĐ568)

    def test_pd43_khong_chac_thi_gui(self):
        self.assertEqual(co(self.goi("lên kế hoạch tuần sau cho đội"), "--tools"), WEB)

    def test_pd43_viec_khac_giu_nhu_cu(self):
        """Lượt không phải trò chuyện: không công cụ (QĐ374 (c)) – bộ lọc không mở thêm công cụ."""
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("tỷ giá MYR tuần này", loai_viec="dexuat")
        l = self.lenh[-1]
        self.assertEqual(co(l, "--tools"), "")
        self.assertEqual(co(l, "--max-turns"), "1")


if __name__ == "__main__":
    unittest.main()
