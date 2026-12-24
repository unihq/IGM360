"""Phần đang hỏi, đang chờ có 02 loại tiền: tổng ghi riêng từng loại, không cộng chung. Số bịa, tên giả, AI giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, T
from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import bocuc, doctep

HANG = [[NGAY[0], "Shop A", 1000, 30, "MYR"], [NGAY[1], "Shop A", 1000, 20, "MYR"], [NGAY[0], "Shop B", 9000000, 100000, "VND"], [NGAY[1], "Shop B", 9000000, 150000, "VND"]]
HAI = [{"tien": "MYR", "tong": "50"}, {"tien": "VND", "tong": "250000"}]


class KiemHaiTien(NenGop):
    def khai(self, tien):
        cu = doctep._shop
        return mock.patch.object(doctep, "_shop", side_effect=lambda t: [s | ({"tien": tien} if s["ma"] == "S2" else {}) for s in cu(t)])

    def nap_hai(self, hang=HANG, td=("Ngày", "Shop", "GMV", "Số tiền", "Loại tiền"), truong=("ngay", "shop", "gmv", "?", "tien_ma"), **k):
        return self.nap_gop(("T", hang), td=[*td], truong=truong, **k)

    def cau_cot(self, m):
        return next(q for q in m["cau"] if q["ma"] == "CH2")

    def dong_cho(self, m):
        return [(b["so"], b["them"]["tong"], b["them"]["tien"], b["them"].get("tong_ds")) for b in m["bao"] if b["ma"] == "cot_cho"]

    def test_cau_hoi_va_dong_cho_ghi_rieng_tung_loai(self):
        for tien in ("MYR", "VND"):
            with self.subTest(shop_b_khai=tien), self.khai(tien):
                lo = self.nap_hai(ten=f"{tien}.xlsx")
                q = self.cau_cot(self.xem(lo))
                self.assertEqual((q["dulieu"]["tong"], q["dulieu"]["tien"], q["dulieu"]["tong_ds"]), (None, None, HAI))
                self.assertEqual(self.dong_cho(self.tra(lo, q["id"], "de_cho")), [(4, None, None, HAI)])

    def test_go_shop_a_roi_bam_nut(self):
        for tien in ("MYR", "VND"):
            with self.subTest(shop_b_khai=tien), self.khai(tien):
                lo = self.nap_hai([[*y[:2], y[2] + (tien == "VND"), *y[3:]] for y in HANG], ten=f"{tien}.xlsx")          # số khác nhau: 02 tệp giống hết nhau là 01 lô
                i = self.cau_cot(self.xem(lo))["id"]
                t = self.go(lo, "Shop A để chờ", tt(x("de_cho", {"ten": "Shop A"})), cau=i)
                self.assertEqual(t["trangthai"], "cho_ap", t["hoi"])
                self.ap(lo, t)
                self.assertEqual(self.dong_cho(self.tra(lo, i, "de_cho")), [(4, None, None, HAI)])

    def test_mot_loai_tien_nhu_cu(self):
        lo = self.nap_hai([[*y[:4], "MYR"] for y in HANG])
        q = self.cau_cot(self.xem(lo))
        self.assertEqual((q["dulieu"]["tong"], "tong_ds" in q["dulieu"]), ("250050", False))
        self.assertEqual(self.dong_cho(self.tra(lo, q["id"], "de_cho")), [(4, "250050", "MYR", None)])

    def test_tep_khong_ghi_loai_tien_thi_theo_shop(self):
        with self.khai("VND"):
            lo = self.nap_hai([y[:4] for y in HANG], td=("Ngày", "Shop", "GMV", "Số tiền"), truong=("ngay", "shop", "gmv", "?"))
            q = self.cau_cot(self.xem(lo))
            self.assertEqual(q["dulieu"]["tong_ds"], HAI)

    def test_o_shop_chi_ghi_hang_dau(self):
        """Hàng trống tên shop theo shop của hàng trên: tổng chờ theo loại tiền của đúng shop đó."""
        with self.khai("VND"):
            lo = self.nap_hai([[y[0], None if n % 2 else y[1], *y[2:4]] for n, y in enumerate(HANG)], td=("Ngày", "Shop", "GMV", "Số tiền"), truong=("ngay", "shop", "gmv", "?"))
            m = self.tra(lo, self.cau_cot(self.xem(lo))["id"], "de_cho")
            for _ in range(4):
                q = next((q for q in m["cau"] if q["ma"] in ("CH3", "CH6") and not q["traloi"]), None)
                if q:
                    c = next(c for c in q["chon"] if c["ma"] in ("nhu_hang_tren", "theo_shop", "MYR"))
                    r = self.goi_api(lo, "traloi", {"cau": q["id"], "chon": c["ma"], "them": c["ketqua"] if c["ma"] == "theo_shop" else None})
                    self.assertEqual(r.status_code, 200, r.text[:300])
                    m = r.json()
            self.assertEqual(self.dong_cho(m), [(4, None, None, HAI)])

    def test_cot_khong_phai_tien(self):
        """Cột số đơn để chờ: 01 tổng, không loại tiền, dù bảng có 02 loại tiền."""
        lo = self.nap_hai([[*y[:3], 5, y[4]] for y in HANG], td=("Ngày", "Shop", "GMV", "Số", "Loại tiền"), truong=("ngay", "shop", "gmv", "so_don", "tien_ma"))
        self.assertNotIn("cot_cho", [b["ma"] for b in self.xem(lo)["bao"]])

    def test_mot_loai_tien_khac_loai_shop_khai(self):
        """Cột loại tiền ghi MYR, shop khai VND: tổng là MYR."""
        with self.khai("VND"):
            q = self.cau_cot(self.xem(self.nap_hai([[*y[:4], "MYR"] for y in HANG[2:]])))
            self.assertEqual((q["dulieu"]["tong"], q["dulieu"]["tien"] or q["dulieu"]["tien_shop"]), ("250000", "MYR"))

    def test_bang_ngang(self):
        """Mỗi shop 01 nhóm cột, loại tiền ghi ở ô: tổng của mỗi nhóm theo loại tiền của nhóm đó."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}],
             "nhom_lap": {"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "?", "kieu": "tien"}]}}
        dong = ["Ngày;Shop A;;Shop B;", ";GMV;Số tiền;GMV;Số tiền", *(f"{n};RM 1000;RM {a};9000000 ₫;{b} ₫" for n, a, b in zip(NGAY, (30, 20), (100000, 150000)))]
        with self.khai("VND"), mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi("\n".join(dong).encode(), "a.csv")
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
            q = self.cau_cot(self.xem(lo))
            self.assertEqual(q["dulieu"]["tong_ds"], HAI)
            self.assertEqual(self.dong_cho(self.tra(lo, q["id"], "de_cho")), [(4, None, None, HAI)])

    def test_bang_ten_chi_so(self):
        """Tên chỉ số ghi theo hàng, loại tiền ghi ở ô."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": "GMV", "truong": "gmv", "kieu": "tien"}]}}
        dong = [z for n, s, g, v, t in HANG for u in ((lambda y: f"RM {y}") if t == "MYR" else (lambda y: f"{y} ₫"),) for z in (f"{n};{s};GMV;{u(g)}", f"{n};{s};Số tiền;{u(v)}")]
        with self.khai("VND"), mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi("\n".join(["Ngày;Shop;Chỉ số;Giá trị", *dong]).encode(), "a.csv")
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
            q = self.cau_cot(self.xem(lo))
            self.assertEqual(q["dulieu"]["tong_ds"], HAI)
            self.assertEqual(self.dong_cho(self.tra(lo, q["id"], "de_cho")), [(4, None, None, HAI)])
