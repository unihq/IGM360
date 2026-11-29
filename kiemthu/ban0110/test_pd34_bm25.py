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
        # L-P8-1 (QA lượt A P8): chỉ mục 01 dạng ĐÃ BỎ DẤU – có dấu / không dấu ra đúng cùng từ khóa (bản đầu giữ 02 dạng → cộng đôi)
        self.assertEqual(t, ["loi", "nhuan", "shop", "loi nhuan", "nhuan shop"])
        self.assertEqual(kynang.tu_khoa("loi nhuan shop"), t)

    def test_l_p8_1_co_dau_khong_dau_cung_diem(self):
        """L-P8-1: cặp câu có dấu / không dấu của QA (kichban/thu_p8_bm25.py) chênh ≤ 1%; câu ngắn không dấu chọn được kỹ năng."""
        self.nap_mau()
        ds = kynang.ds_dung(self.dl)
        cap = (("dòng tiền quý 3 giảm vì sao", "dong tien quy 3 giam vi sao"), ("dòng tiền", "dong tien"),
               ("đơn hàng hoàn hủy viết quy trình", "don hang hoan huy viet quy trinh"), ("lợi nhuận", "loi nhuan"),
               ("phân tích doanh thu", "phan tich doanh thu"))
        for a, b in cap:
            da = kynang.cham_bm25(kynang.tach_thamso(a, self.dl)[1], ds)
            db = kynang.cham_bm25(kynang.tach_thamso(b, self.dl)[1], ds)
            self.assertTrue(da and db, (a, b))
            self.assertEqual(da[0][1]["ma"], db[0][1]["ma"], (a, b))
            self.assertEqual(da[0][0], db[0][0], (a, b))                              # CDA K1: bằng nhau tuyệt đối
        # CDA L-P8-1-CDA: cham_bm25(câu) == cham_bm25(bo_dau(câu)) ĐÚNG TUYỆT ĐỐI ở mọi câu mẫu (khớp + không khớp)
        for cau in [x for x, _ in CAU] + list(KHONG_KHOP) + [a for a, _ in cap] + ["lỗi đăng nhập", "kho"]:
            self.assertEqual(kynang.cham_bm25(cau, ds), kynang.cham_bm25(kynang.bo_dau(cau), ds), cau)
        self.assertIsNone(kynang.chon_cho_codex("lỗi đăng nhập", self.dl))   # đồng âm "loi" (lợi / lỗi) không chọn nhầm
        # CDA K2 + CPO NGUONG-CHON (02 phía ngưỡng): câu không khớp (ngắn + dài) → None
        dai = ("giúp tôi viết một email chúc mừng sinh nhật đồng nghiệp thật vui và ý nghĩa nhé",
               "kể một câu chuyện cười về con mèo và con chó", "lỗi đăng nhập tài khoản ngân hàng thì làm sao",
               "thời tiết Hà Nội hôm nay thế nào, có mưa không, tôi có nên mang áo khoác khi ra ngoài buổi chiều")
        for cau in ("chào bạn", "tỷ giá MYR tuần này", "giúp tôi một việc", "thời tiết hôm nay thế nào", "kho") + dai:
            self.assertIsNone(kynang.chon_cho_codex(cau, self.dl), cau)
        diem_khong = [x[0][0] for x in (kynang.cham_bm25(kynang.tach_thamso(c, self.dl)[1], ds)
                                         for c in ("chào bạn", "tỷ giá MYR tuần này", "giúp tôi một việc", "kho")) if x]
        self.assertLess(max(diem_khong), kynang.NGUONG_CHON)                    # phía dưới ngưỡng (câu ngắn không khớp)
        diem_khop = [kynang.cham_bm25(kynang.tach_thamso(c, self.dl)[1], ds)[0][0] for c in ("dong tien", "loi nhuan", "don hang", "quang cao")]
        self.assertGreaterEqual(min(diem_khop), kynang.NGUONG_CHON)             # phía trên ngưỡng (câu ngắn khớp)
        # CDA NGUONG-CAU-DAI-KQ (a): điểm ≥ ngưỡng nhưng 0 cặp tiếng khớp → None (câu email 2,77)
        email = dai[0]
        de = kynang.cham_bm25(kynang.tach_thamso(email, self.dl)[1], ds)
        self.assertGreaterEqual(de[0][0], kynang.NGUONG_CHON)
        self.assertFalse(kynang._co_cap_tieng(kynang.tach_thamso(email, self.dl)[1], de[0][1]))
        self.assertIsNone(kynang.chon_cho_codex(email, self.dl))
        for cau in ("dong tien", "loi nhuan", "don hang", "quang cao"):
            self.assertEqual((kynang.chon_cho_codex(cau, self.dl) or {}).get("ma") is not None, True, cau)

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
        self.assertIn("Tham số lấy từ câu hỏi: kỳ = T10, T9; so sánh = có; shop = Bếp Nhà Mây.", kq["chen"])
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
