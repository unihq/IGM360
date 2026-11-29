"""Bài kiểm 0.11.0 P8 – PD34 (QĐ616 (A), QĐ615 hậu tố): Codex + việc nền – máy chủ chấm BM25 / IDF trên tên + bí danh +
mô tả + "Khi nào dùng"; chỉ mục tiếng đơn + cặp tiếng, có dấu / không dấu (đ → d như `timchu`); tách kỳ / so sánh / tên
shop bằng quy tắc thành tham số; chèn thân kỹ năng đúng 01 lần. TAM P11: `PHEP_TINH_KN1` rỗng (dời 0.12.0)."""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p8 import MAU, NGUNG, NenP8, than
from kiemthu.ban0110.test_pd33_dem_dung import NenP8Goi
from maychu.dulieu import ketnoi, maso, phienban
from maychu.hethong.mohinh import congai, kynang
from maychu.hethong.mohinh import danhmuc_mohinh as dm

PT, QT, BC = (m[0] for m in MAU)
CAU = (("Phân tích lợi nhuận shop A tháng 10 so với tháng 9", PT),
       ("phan tich loi nhuan T10 so voi T9", PT),
       ("Viết quy trình hoàn hủy đơn hàng", QT),
       ("viet quy trinh nhap hang vao kho", QT),
       ("Lập báo cáo tình hình kinh doanh tuần này cho giám đốc", BC),
       ("bao cao ket qua tuan cho giam doc", BC))
KHONG_KHOP = ("Thời tiết Hà Nội hôm nay thế nào?", "chào bạn", "tỷ giá MYR tuần này", "giúp tôi một việc")


class KiemPD34(NenP8):
    def test_pd34_bm25(self):
        self.nap_mau()
        for cau, dung in CAU:
            kq = kynang.chon_cho_codex(cau, self.dl)
            self.assertEqual(kq and kq["ma"], dung, cau)                           # đúng kỹ năng xếp đầu
        for cau in KHONG_KHOP:
            self.assertIsNone(kynang.chon_cho_codex(cau, self.dl), cau)              # không khớp → 0 kỹ năng
        # kỹ năng đã ngừng không bao giờ được chọn, kể cả câu trùng đúng tên của nó
        self.assertNotEqual((kynang.chon_cho_codex("Lập kế hoạch quảng cáo ngân sách theo tuần", self.dl) or {}).get("ma"),
                            NGUNG[0])

    def test_pd34_chi_muc_va_bo_dau(self):
        self.assertEqual(kynang.bo_dau("Đơn hàng hoàn hủy"), "Don hang hoan huy")    # đ → d trước (BV #10)
        t = kynang.tu_khoa("Lợi nhuận shop")
        for x in ("lợi", "nhuận", "lợi nhuận", "loi", "loi nhuan", "nhuận shop", "nhuan shop"):
            self.assertIn(x, t)

    def test_pd34_tach_thamso(self):
        """Hậu tố thành tham số: kỳ, so sánh, tên shop (bảng `shop` đang dùng, có / không dấu)."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            phienban.them(cn, "shop", {"ma": "SHOP01", "ten": "Bếp Nhà Mây", "hieuluc_tu": "2026-01-01", "nguoi_khai": "hethong"})
        finally:
            cn.close()
        ts, con = kynang.tach_thamso("Phân tích lợi nhuận bep nha may tháng 10 so với tháng 9", self.dl)
        self.assertEqual(ts, {"ky": ["tháng 10", "tháng 9"], "so_sanh": True, "shop": ["Bếp Nhà Mây"]})
        for bo in ("tháng", "so với", "bep"):
            self.assertNotIn(bo, con)
        self.assertEqual(kynang.tach_thamso("T10/2026 quý 3 năm 2025", self.dl)[0]["ky"], ["T10/2026", "quý 3", "năm 2025"])
        self.nap_mau()
        kq = kynang.chon_cho_codex("Phân tích lợi nhuận bếp nhà mây T10 so với T9", self.dl)
        self.assertEqual(kq["ma"], PT)
        self.assertIn("Tham số tách từ câu hỏi: kỳ = T10, T9; so sánh = có; shop = Bếp Nhà Mây.", kq["chen"])
        self.assertTrue(kq["chen"].endswith(than(PT)))
        self.assertEqual(kynang.PHEP_TINH_KN1, ())                                  # TAM P11 – dời 0.12.0

    def test_pd34_thu_tu_on_dinh(self):
        self.nap_mau()
        ds = kynang.ds_dung(self.dl)
        a = kynang.cham_bm25("phân tích chi phí", ds)
        self.assertEqual(a, kynang.cham_bm25("phân tích chi phí", list(reversed(ds))))
        self.assertEqual(a[0][1]["ma"], PT)


class KiemPD34Chen(NenP8Goi):
    def test_pd34_than_chen_dung_01_lan(self):
        """Codex (exec + app-server dùng chung câu): thân chèn đúng 01 lần; Claude lượt trò chuyện (cách D) không chèn;
        Claude việc nền (không thư mục lượt) chèn (cách A)."""
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Viết quy trình hoàn hủy đơn hàng", loai_viec="dexuat")
        self.assertEqual(self.vao[-1].count(than(QT)), 1)
        self.assertEqual(self.vao[-1].count("Thân kỹ năng:"), 1)
        for m in MAU:
            if m[0] != QT:
                self.assertNotIn(than(m[0]), self.vao[-1])

    def test_pd34_claude_tro_chuyen_khong_chen(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Viết quy trình hoàn hủy đơn hàng", loai_viec="trochuyen", ma_luot=maso.tao())
            self.assertNotIn("Thân kỹ năng:", self.vao[-1])                         # D: Claude tự mở `_kynang/`
            congai.goi("Viết quy trình hoàn hủy đơn hàng", loai_viec="dexuat")
            self.assertEqual(self.vao[-1].count(than(QT)), 1)                       # A: việc nền
            congai.goi("Lượt trước: báo cáo.\n\nViết quy trình hoàn hủy đơn hàng", loai_viec="dexuat",
                       cau_kn="chào bạn")
            self.assertNotIn("Thân kỹ năng:", self.vao[-1])                         # chọn theo `cau_kn` (câu mới)


if __name__ == "__main__":
    unittest.main()
