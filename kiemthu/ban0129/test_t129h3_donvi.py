"""KT-0129-79, KT-0129-80 (QĐ919, QĐ931, QĐ935): chữ chỉ đơn vị nghìn, triệu, tỷ trong tiêu đề là đúng tập chữ viết đúng dấu; chữ trùng khi bỏ dấu (ngắn, ngân,
triều) không phải đơn vị. Chữ không dấu (ngan, nghin, trieu): AI đã khai, kể cả khai không có đơn vị, thì theo AI; AI không khai thì hỏi. Chữ giả, 0 mạng."""
import unicodedata
import unittest

from kiemthu.ban0129.test_t129h3_chepso import COT, TD
from kiemthu.ban0129.test_t129h6_traloi import NenTraLoi
from maychu.hethong.mohinh.docgia import don_vi_khong_dau, don_vi_trong


class KiemDonVi(unittest.TestCase):
    def dung(self, dv, *ds, ham=don_vi_trong, **k):
        for s in ds:
            for t in (s, s.upper(), unicodedata.normalize("NFD", s)):
                with self.subTest(t):
                    self.assertEqual(ham(t, **k), dv)

    def test_nghin(self):
        self.dung(1000, "Doanh thu (nghìn đồng)", "Quảng cáo (ngàn RM)", "GMV ngàn đồng", "Doanh thu nghìn", "Doanh thu (RM nghìn)", "GMV (1.000đ)", "GMV (ngđ)", "GMV (k)", "GMV video ngan (nghìn RM)")

    def test_trieu_ty(self):
        self.dung(1_000_000, "Doanh thu (triệu đồng)", "GMV triệu VND", "GMV (trđ)")
        self.dung(1_000_000_000, "Doanh thu (tỷ đồng)", "Doanh thu (tỉ)", "Doanh thu tỷ đồng")

    def test_chu_trung_khi_bo_dau(self):
        for ham in (don_vi_trong, don_vi_khong_dau):
            self.dung(1, "GMV Max video ngắn (RM)", "Ngân sách GMV Max (RM)", "GMV Max trừ qua ngân hàng (RM)", "Ngăn 2 (RM)", "Chi phí kỳ thủy triều (RM)", "GMV Công ty Đồng Tâm", "Tỷ giá đồng", "Tỷ lệ hủy",
                      "Ngân (RM)", "GMV cong ty dong tam", "Ngang (RM)", ham=ham)

    def test_khong_dau_la_chua_chac(self):
        ds = {1000: ("GMV Max (RM ngan)", "GMV Max (ngan)", "GMV Max (ngan RM)", "GMV Max (don vi: ngan)", "GMV Max (DVT: ngan RM)", "GMV RM ngan", "GMV video ngan (RM)", "Doanh thu (nghin dong)", "GMV ngan dong"),
              1_000_000: ("Doanh thu (trieu)", "Doanh thu trieu dong"), 1_000_000_000: ("Doanh thu (ty dong)", "Doanh thu (ty)")}
        for dv, x in ds.items():
            self.dung(dv, *x, ham=don_vi_khong_dau)
            self.dung(1, *x)

    def test_o_ghi_don_vi(self):
        self.dung(1000, "ĐVT: ngan", "(ngan)", "DVT: RM ngan", "Don vi: ngan dong", "ĐVT: ngàn đồng", "DVT: nghin", khong_dau=True)
        self.dung(1_000_000_000, "ĐVT: ty dong", "(ty)", khong_dau=True)
        self.dung(1, "ĐVT: đồng", "Đơn vị: Công ty A", "Đơn vị: ngân hàng", "GMV video ngắn", khong_dau=True)


class KiemHoi(NenTraLoi):
    """Cột tiền có chữ đơn vị ở tiêu đề → câu CH14 hay không, và số sau khi trả lời."""
    def cau(self, tieu, **khai):
        c = [dict(x) for x in COT]
        i = next(i for i, x in enumerate(c) if x["truong"] == "gmv")
        c[i] |= khai
        td = [*TD]
        td[i] = tieu
        self.dung(("T", [td, ["15/12/2026", "Shop A", 7, 4], ["16/12/2026", "Shop A", 6, 1]], {"cot": c}))
        return [(q["id"], [x["ma"] for x in q["chon"] if x["ma"] != "de_cho"]) for q in self.tinh({})["cau"] if q["ma"] == "CH14"]

    def test_ai_khong_khai_thi_hoi(self):
        for tieu, dv in (("GMV (RM ngan)", 1000), ("GMV (ngan)", 1000), ("GMV (DVT: ngan RM)", 1000), ("GMV ngan RM", 1000), ("GMV video ngan (RM)", 1000), ("GMV (trieu RM)", 1_000_000), ("GMV (nghìn RM)", 1000)):
            with self.subTest(tieu):
                (i, chon), = self.cau(tieu)
                self.assertEqual(chon, [1, dv])
                if "RM" in tieu:        # tiêu đề không ghi loại tiền thì còn câu khác
                    self.assertEqual([self.so(self.tinh({i: {"chon": x}}), "gmv")[0][1] for x in chon], [7, 7 * dv])
                self.assertFalse(self.tinh({})["duoc_ghi"])

    def test_ai_khai_khong_co_don_vi_thi_khong_hoi(self):
        for tieu in ("GMV video ngan (RM)", "GMV theo ngan sach (RM)", "GMV qua ngan hang (RM)", "GMV (ngan RM)", "GMV hang trieu phu (RM)"):
            with self.subTest(tieu):
                self.assertEqual(self.cau(tieu, he_so=1), [])
                self.assertEqual(self.so(self.tinh({}), "gmv"), [("2026-12-15", 7), ("2026-12-16", 6)])

    def test_ai_khai_don_vi_thi_theo_don_vi_do(self):
        for tieu, dv in (("GMV (RM ngan)", 1000), ("GMV video ngan (trieu RM)", 1_000_000)):
            (_, chon), = self.cau(tieu, he_so=dv, he_so_o="C1")
            self.assertEqual(chon, [1, dv])

    def test_co_dau_thi_van_hoi_du_ai_khai_khac(self):
        """Chữ viết đúng dấu là chắc: AI khai không có đơn vị vẫn hỏi."""
        self.assertEqual([x for _, x in self.cau("GMV video ngan (nghìn RM)", he_so=1)], [[1, 1000]])


if __name__ == "__main__":
    unittest.main()
