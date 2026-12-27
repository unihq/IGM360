"""T1210-04 (QĐ1030, QĐ1092, ảnh 668): bấm %Ads ở hàng shop mở cách tính %Ads của đúng shop, đúng kỳ; chỗ khác trong hàng vẫn mở doanh thu.
Tên giả, số giả, 0 mạng, 0 trình duyệt."""
import re

from kiemthu.ban0129.test_t129r3_man03 import CSS, NenMan, chu
from kiemthu.ban0129.test_t129r4_man import _Ngan


class KiemAdsShop(_Ngan, NenMan):
    def hang(self, d, **v):
        """{shop: HTML của hàng} trong Doanh thu shop."""
        h = self.ve(d, **v)[0]
        ds = re.split(r'(?=<div class="bdh-xh )', h[h.index('<div class="bdh-xh d">'):h.index('class="the bdh-vh"')])[2:]
        return {m[1]: x for x in ds if (m := re.search(r"<b title=\"([^\"]+)", x))}

    def ads(self, h):
        return [(m[1], chu(m[2])) for m in re.finditer(r'data-bdh-so="ads" data-bdh-shop="(\w+)" aria-haspopup="dialog" class="bdh-ab">(.*?)</button>', h)]

    def hai_shop(self):
        """Shop A tiền MYR, Shop B tiền VND, Shop C chưa có quảng cáo."""
        self.ba_shop()
        self.tygia("2026-12", 5850)
        self.them("S1", "2026-12-05", gmv=100000, so_don=20, qc_gmvmax=11600)
        self.them("S1", "2026-12-06", gmv=100000, so_don=20, qc_cads=5000)
        self.them("S2", "2026-12-05", tien="VND", gmv=9_000_000, so_don=30, qc_gmvmax=1_278_000)
        self.them("S3", "2026-12-05", gmv=50000, so_don=5)

    def test_hang_co_hai_cho_bam(self):
        self.hai_shop()
        for v in ({}, {"mb": True, "chat": True}):
            with self.subTest(v=v):
                h = self.hang(self.solieu(), **v)
                truoc = "%Ads " if v else ""
                bam = {k: self.ads(x) for k, x in h.items()}
                self.assertEqual({k: {c for _, c in x} for k, x in bam.items()}, {"Shop A": {truoc + "8,3%", "8,3%"}, "Shop B": {truoc + "14,2%", "14,2%"}, "Shop C": set()})
                self.assertEqual({s for x in bam.values() for s, _ in x}, {"S1", "S2"})
                self.assertIn("%Ads chưa có số" if v else "Chưa có số", chu(h["Shop C"]))
                for k, x in h.items():
                    self.assertEqual(x.count('data-bdh-so="doanhthu"'), 1, k)
                    self.assertNotRegex(x, r"<button(?:(?!</button>).)*<button", "nút lồng nút")

    def test_so_trong_khung_bang_so_vua_bam(self):
        self.hai_shop()
        d = self.solieu()
        for s, ten, y in (("S1", "Shop A", ("Chi phí quảng cáo 166,00 MYR", "Doanh thu 2.000,00 MYR", "%Ads trước thuế 8,3%", "Cách tính 166,00 ÷ 2.000,00", "02 dòng quảng cáo", "02 dòng doanh thu")),
                          ("S2", "Shop B", ("Chi phí quảng cáo 1.278.000 VND", "Doanh thu 9.000.000 VND", "%Ads trước thuế 14,2%", "Cách tính 1.278.000 ÷ 9.000.000", "01 dòng quảng cáo"))):
            with self.subTest(shop=ten):
                _, c, x = self.ngan("ads", s, d)
                self.assertIn(f"{ten} ", c)
                for z in (*y, "Khớp số trên màn"):
                    self.assertIn(z, c)
                self.assertEqual({o["shop"] for o in x["ds"]}, {s})

    def test_shop_hai_loai_tien(self):
        """01 shop bán MYR, quảng cáo VND: %Ads quy đổi, vẫn đúng của shop đó."""
        self.hai_shop()
        self.them("S3", "2026-12-06", tien="VND", qc_gmvmax=292500)
        d = self.solieu()
        x = next(x for x in d["xephang"] if x["shop"] == "S3")
        _, c, _ = self.ngan("ads", "S3", d)
        self.assertEqual(x["ads"], 1000)
        for z in ("Chi phí quảng cáo 292.500 VND", "Doanh thu 500,00 MYR", "%Ads trước thuế 10%", "292.500 ÷ 2.925.000", "Khớp số trên màn"):
            self.assertIn(z, c)

    def test_chu_khi_chua_tinh_duoc_theo_tung_shop(self):
        """KT-01210-14 (QĐ981, QĐ1092): bảng thiếu tỷ giá, shop chưa có quảng cáo vẫn ghi "Chưa có số"; chỉ shop thiếu tỷ giá mới ghi "Thiếu tỷ giá"."""
        self.ba_shop()
        self.them("S1", "2026-12-05", gmv=100000)
        self.them("S1", "2026-12-06", tien="VND", qc_gmvmax=292500)
        self.them("S2", "2026-12-05", gmv=90000)
        self.them("S3", "2026-12-05", tien="VND", gmv=9_000_000, qc_gmvmax=900_000)
        d = self.solieu()
        self.assertEqual(d["tygia"]["trangthai"], "thieu")
        for v, thieu, chua, co in (({}, "Thiếu tỷ giá", "Chưa có số", "10%"), ({"mb": True, "chat": True}, "%Ads thiếu tỷ giá", "%Ads chưa có số", "%Ads 10%")):
            with self.subTest(v=v):
                g = self.hang(d, **v)
                h = {k: chu(x) for k, x in g.items()}
                self.assertIn(thieu, h["Shop A"])
                self.assertNotIn("hiếu tỷ giá", h["Shop B"])
                self.assertIn(chua, h["Shop B"])
                if v:
                    self.assertIn("%Ads\u00a0thiếu\u00a0tỷ\u00a0giá", g["Shop A"].replace("&nbsp;", "\u00a0"))          # cụm từ không ngắt dòng
                self.assertIn(co, h["Shop C"])
                self.assertEqual([bool(self.ads(g[k])) for k in ("Shop A", "Shop B", "Shop C")], [False, False, True])

    def test_dien_thoai_vung_bam_cao_44(self):
        """KT-01210-13, KT-01210-15 (QĐ1092, QĐ1131): vùng bấm %Ads ở điện thoại cao từ 44 (chữ 18), không lùi lên số doanh thu, không lấn hàng dưới; màn hẹp trên máy tính giữ như cũ."""
        m = re.search(r"\.mb \.bdh-ab\{padding:(\d+)px 8px;margin:0 -8px\}", CSS)
        self.assertGreaterEqual(2 * int(m[1]) + 18, 44)
        self.assertIn(".chat .bdh-ab{padding:0 8px 10px;margin:0 -8px -10px}", CSS)
        self.assertIn(".mb .bdh-xh.b em:has(.bdh-ab)+.tam{margin-top:-" + m[1] + "px}", CSS)          # "Tạm tính" vẫn ngay dưới dòng %Ads

    def test_thieu_ty_gia_thi_khong_bam_ads(self):
        self.ba_shop()
        self.them("S1", "2026-12-05", gmv=100000)
        self.them("S1", "2026-12-06", tien="VND", qc_gmvmax=292500)
        self.assertEqual(self.ads(self.hang(self.solieu())["Shop A"]), [])


class KiemSoDoiSauKhiMoMan(_Ngan, NenMan):
    """KT-01210-04 (CDA): màn đang có số, rồi số bị bỏ ở nơi khác; bấm số cũ thì màn lấy số mới, khung vẫn phải vẽ được."""
    SO = ("doanhthu", "gmv", "so_don", "quangcao", "huyhoan", "ads", "chiphi_don")

    def dung(self, qc=True, dt=True, gia=True, shop=True):
        self.ba_shop()
        if gia:
            self.tygia("2026-12", 5850)
        self.them("S2", "2026-12-05", tien="VND", gmv=9_000_000, so_don=30, qc_gmvmax=1_278_000)
        if shop and dt:
            self.them("S1", "2026-12-05", gmv=100000, so_don=20)
        if shop and qc:
            self.them("S1", "2026-12-06", tien="VND", qc_gmvmax=292500)
        return self.solieu()

    def kiem(self, d, cau):
        for so, s in [(x, "") for x in self.SO] + [("doanhthu", "S1"), ("ads", "S1")]:
            with self.subTest(so=so, shop=s):
                _, c, _ = self.ngan(so, s, d)
                self.assertIn("Tháng 12/2026", c)
                if so == "ads" and s:
                    self.assertIn("%Ads trước thuế " + cau, c)

    def test_het_quang_cao(self):
        self.kiem(self.dung(qc=False), "Chưa có số")

    def test_mat_ty_gia(self):
        self.kiem(self.dung(gia=False), "Thiếu tỷ giá")

    def test_het_doanh_thu(self):
        self.kiem(self.dung(dt=False), "Chưa có số")

    def test_shop_khong_con_o_doanh_thu_shop(self):
        d = self.dung(shop=False)
        d["xephang"] = [x for x in d["xephang"] if x["shop"] != "S1"]
        self.kiem(d, "Chưa có số")

    def test_ca_man_het_so(self):
        self.ba_shop()
        self.kiem(self.solieu(), "Chưa có số")
