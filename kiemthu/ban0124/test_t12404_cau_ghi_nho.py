"""0.12.4 T124-04 – danh sách câu lệnh nhớ (cách B, QĐ804; QĐ471, QĐ841). Số đo thật trên bộ câu dưới đây:
câu lệnh bắt 08/08; câu thường bắt nhầm 0/11; 02 cụm thử thêm "ghi lại giúp", "ghi vào bộ nhớ" mỗi cụm nhầm 01 câu → không thêm.
Giới hạn đã biết (giữ theo cách B): "lưu giúp … vào Drive", "khó ghi nhớ" vẫn tính là lệnh nhớ."""
import re
import unittest

from maychu.hethong.mohinh import hoc

LENH = ["Ghi nhớ giúp tôi: giá sỉ áo thun là 85.000 đ", "Nhớ giúp em là kho Bình Dương nghỉ chủ nhật",
        "Nhớ giùm mã giảm giá tháng 12 là SALE12", "Lưu lại giúp số điện thoại nhà cung cấp mới",
        "Lưu giúp em hạn hợp đồng thuê kho là 30/12", "Remember this: shop chỉ giao trong ngày ở nội thành",
        "Ghi lại vào bộ nhớ: phí sàn tháng này 8%", "ghi nhớ: khách sỉ được giảm 5%"]
THUONG = ["Tôi nhớ là tuần trước đơn hàng tăng mạnh", "Lưu lại bảng tính trước khi đóng nhé",
          "Nhớ là gửi báo cáo trước 17 giờ", "Không nhớ mật khẩu Shopee thì làm sao?", "Bộ nhớ máy chủ còn bao nhiêu?",
          "Cách lưu đơn hàng nháp trên TikTok Shop?", "Tôi không nhớ giá vốn lô hàng tháng trước",
          "Lưu ý phí vận chuyển tăng từ tháng sau", "Nhớ lại xem tháng 11 bán được bao nhiêu",
          "Em lưu lại file này rồi gửi nhé", "Ghi chú đơn này là hàng dễ vỡ"]
THU_THEM = {"ghi lại giúp": "Ghi lại giúp doanh thu hôm nay vào bảng Excel",
            "ghi vào bộ nhớ": "Dữ liệu ghi vào bộ nhớ đệm có mất khi khởi động lại không?"}
BIET = ["Lưu giúp tệp này vào Google Drive", "Mật khẩu dài quá khó ghi nhớ"]


class KiemCauGhiNho(unittest.TestCase):
    def test_lenh_bat_du(self):
        self.assertEqual([c for c in LENH if not hoc.la_ghi_nho(c)], [])
        self.assertEqual(len(LENH), 8)

    def test_cau_thuong_khong_nham(self):
        self.assertEqual([c for c in THUONG if hoc.la_ghi_nho(c)], [])
        self.assertGreaterEqual(len(THUONG), 11)

    def test_cum_thu_them_co_nham(self):   # căn cứ không thêm 02 cụm: mỗi cụm bắt nhầm 01 câu thường
        for cum, cau in THU_THEM.items():
            self.assertTrue(re.search(cum, cau, re.I), cum)
            self.assertFalse(hoc.la_ghi_nho(cau), cum)

    def test_gioi_han_da_biet(self):   # ghi lại giới hạn của cách B – đổi danh sách thì bài này báo
        self.assertEqual([hoc.la_ghi_nho(c) for c in BIET], [True, True])

    def test_bo_cum_cu(self):
        for cum in ("lưu lại", "nhớ là"):
            self.assertNotIn(cum, hoc.GHI_NHO_RE.pattern.split("|"))
