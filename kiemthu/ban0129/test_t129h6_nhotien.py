"""T129-H6 (phần 0 lượt AI): loại tiền, đơn vị tệp không ghi thì hỏi 01 lần rồi nhớ theo mã shop + bố cục (QĐ935, QĐ924); số trước ngày khai shop, vài hàng
bất thường thì máy tự nhận đúng số trong tệp, màn vẫn hiện, người nạp đổi được.

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from maychu.hethong import bocuc
from maychu.hethong.mohinh import bannhin

TEN = {"ngay": "Ngày", "shop": "Shop", "gmv": "GMV", "so_don": "Số đơn", "giatri_huy": "Giá trị hủy", "qc_gmvmax": "GMV Max"}
KIEU = {"ngay": "ngay", "shop": "chu", "so_don": "so"}
BA = ("ngay", "shop", "gmv", "so_don")


def ng(tu, den, so, don=2, shop="Shop A"):
    return [(n, shop, so, don) for n in range(tu, den + 1)]


class NenTien(c1g.NenGhi):
    """Tệp không ghi loại tiền; `td` đổi tiêu đề cột GMV."""

    def nap_tep(self, *hang, cot=BA, ten="a.csv", td="GMV", nho=True):
        dong = [";".join(td if f == "gmv" else TEN[f] for f in cot), *(";".join("" if v is None else str(v) for v in (f"2026-12-{h[0]:02d}", *h[1:])) for h in hang)]
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
            "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
            "cot": [{"cot": "ABCDEF"[i], "truong": f, "kieu": KIEU.get(f, "tien")} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, f in enumerate(cot)]}]}
        self.lo = self.lo_moi("\n".join(dong).encode(), ten)
        if nho:
            self.doc(self.lo, ct)
        else:
            with mock.patch.object(bocuc, "tim", return_value=None):
                self.doc(self.lo, ct)
        return self.xem(self.lo)

    def nap_thang(self, *hang, ten="a.csv"):
        dong = ["Tháng;Shop;GMV;Số đơn", *(f"{t:02d}/2026;Shop A;{g};{n}" for t, g, n in hang)]
        ct = {"tep_la": "Số tháng", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
            "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
            "cot": [{"cot": c, "truong": f, "kieu": k} for c, f, k in (("A", "thang", "ngay"), ("B", "shop", "chu"), ("C", "gmv", "tien"), ("D", "so_don", "so"))]}]}
        self.lo = self.lo_moi("\n".join(dong).encode(), ten)
        self.doc(self.lo, ct)
        return self.xem(self.lo)

    def tl(self, x, chon, i=None):
        i = i or self.hoi(x)[0]
        return self.tra(self.lo, i, chon)

    def ch3(self, x):
        return next(q for q in x["cau"] if q["ma"] == "CH3")

    def lan_dau(self, *hang, tien="MYR", **k):
        """Tệp đầu: hỏi loại tiền, trả lời, ghi → mã lô."""
        x = self.nap_tep(*hang, **k)
        self.assertEqual([i[:4] for i in self.hoi(x)], ["CH3:"])
        self.assertEqual(self.hoi(self.tl(x, tien)), [])
        self.ghi(self.lo)
        return self.lo


class KiemNhoTien(NenTien):
    def test_tep_sau_khong_hoi(self):
        """Trả lời MYR rồi nạp tệp thứ 2: 0 câu, màn vẫn hiện câu máy đã tự trả lời theo lần trước."""
        self.lan_dau(*ng(1, 3, 100))
        for nho in (True, False):         # máy tự tách, hoặc AI đọc lại
            with self.subTest(nho):
                x = self.nap_tep(*ng(4, 5, 110), ten=f"b{nho}.csv", nho=nho)
                q = self.ch3(x)
                self.assertEqual((self.hoi(x), q["traloi"], q["ai"], x["theo_shop"][0]["gmv"]), ([], {"chon": "MYR", "them": None, "boi": "ai"}, {"chon": "MYR", "them": None, "can": "nho", "can_cu": []}, {"tien": "MYR", "so": 22_000}))
        self.ghi(self.lo)
        self.assertEqual(self.so("gmv")["S1", 5, "gmv"], 11_000)

    def test_lech_100_lan_thi_hoi(self):
        """Tệp thứ 2 là VND, shop mới có 03 ngày số cũ: hỏi số có đúng không; chọn lại thì trả lời mới thay câu đã nhớ."""
        self.lan_dau(*ng(1, 3, 100))
        x = self.nap_tep(*ng(4, 5, 585_000), ten="b.csv")
        self.assertEqual(self.hoi(x), ["CH11::S1:co"])
        x = self.tl(x, "chon_lai")
        self.assertEqual(self.hoi(x), ["CH3::S1:lai", "CH14::S1:lai"])
        self.tl(x, "VND", "CH3::S1:lai")
        self.assertEqual(self.hoi(self.tl(x, 1, "CH14::S1:lai")), [])
        self.ghi(self.lo)
        x = self.nap_tep(*ng(6, 7, 590_000), ten="c.csv")
        self.assertEqual((self.hoi(x), self.ch3(x)["traloi"]["chon"]), ([], "VND"))

    def test_ngay_sale_gap_30_lan_khong_hoi(self):
        self.lan_dau(*ng(1, 3, 100))
        x = self.nap_tep((4, "Shop A", 3000, 60), (5, "Shop A", 700, 1), ten="b.csv")
        self.assertEqual(self.hoi(x), [])

    def test_khong_co_so_don_thi_so_binh_quan_ngay(self):
        self.lan_dau(*((n, "Shop A", 100) for n in (1, 2, 3)), cot=BA[:3])
        self.assertEqual(self.hoi(self.nap_tep((4, "Shop A", 3000), (5, "Shop A", 100), cot=BA[:3], ten="b.csv")), [])
        self.assertEqual(self.hoi(self.nap_tep((4, "Shop A", 585_000), cot=BA[:3], ten="c.csv")), ["CH11::S1:co"])

    def test_loai_bo_lo_thi_hoi_lai(self):
        lo = self.lan_dau(*ng(1, 3, 100))
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        self.assertEqual([i[:4] for i in self.hoi(self.nap_tep(*ng(4, 5, 110), ten="b.csv"))], ["CH3:"])

    def test_loai_bo_lo_khi_lo_sau_dang_cho_ghi(self):
        """Lô sau đã tự điền theo lô đầu mà chưa ghi; loại bỏ lô đầu thì shop còn 0 ngày số: hỏi lại, không ghi được bằng câu đã điền."""
        lo = self.lan_dau(*ng(1, 3, 100))
        x = self.nap_tep(*ng(4, 5, 110), ten="b.csv")
        self.assertEqual(self.hoi(x), [])
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        r = self.goi_api(self.lo, "ghi", {"dau_xem": x["dau_xem"]})
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "con_cau_hoi"))
        x = self.xem(self.lo)
        self.assertEqual(([i[:4] for i in self.hoi(x)], x["trangthai"], x["duoc_ghi"], self.so()), (["CH3:"], "hoi", False, {}))
        self.assertEqual(self.hoi(self.tl(x, "MYR")), [])
        self.ghi(self.lo)

    def test_loai_bo_lo_khong_dung_lo_da_ghi(self):
        """Lô đã ghi thì giữ nguyên câu máy đã trả lời, dù lô đầu bị loại bỏ sau đó."""
        lo = self.lan_dau(*ng(1, 3, 100))
        self.nap_tep(*ng(4, 5, 110), ten="b.csv")
        self.ghi(self.lo)
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        x = self.xem(self.lo)
        self.assertEqual((x["trangthai"], self.hoi(x), x["nhap"]), ("da_ghi", [], None))

    def test_shop_chi_nap_tong_thang(self):
        """Shop chỉ có số tổng tháng cũng là đã có số: tệp thứ hai không hỏi lại; số lệch hơn 100 lần thì hỏi."""
        self.nap_thang((9, 100_000, 1000))
        self.assertEqual([i[:4] for i in self.hoi(self.xem(self.lo))], ["CH3:"])
        self.tl(self.xem(self.lo), "MYR")
        self.ghi(self.lo)
        self.assertEqual(self.hoi(self.nap_thang((10, 120_000, 1100), ten="b.csv")), [])
        self.ghi(self.lo)
        self.assertEqual(self.hoi(self.nap_thang((11, 90_000_000, 1000), ten="c.csv")), ["CH11::S1:co"])

    def test_shop_moi_chi_hoi_shop_do(self):
        self.lan_dau(*ng(1, 3, 100))
        x = self.nap_tep(*ng(4, 5, 110), *ng(4, 5, 585_000, shop="Shop B"), ten="b.csv")
        q = self.ch3(x)
        self.assertEqual((len(self.hoi(x)), [y["ten"] for y in q["dulieu"]["shop"]], q["traloi"], q["ai"]["them"]), (1, ["Shop B"], None, {"Shop A": "MYR"}))
        x = self.tl(x, "VND")
        self.assertEqual((self.hoi(x), {y["shop"]: y["gmv"]["tien"] for y in x["theo_shop"]}), ([], {"S1": "MYR", "S2": "VND"}))
        self.ghi(self.lo)
        x = self.nap_tep(*ng(6, 7, 110), *ng(6, 7, 585_000, shop="Shop B"), ten="c.csv")
        self.assertEqual((self.hoi(x), {y["shop"]: y["gmv"]["tien"] for y in x["theo_shop"]}), ([], {"S1": "MYR", "S2": "VND"}))

    def test_tra_loi_khac_loai_tien_shop_khai(self):
        """Shop khai MYR, tệp không ghi, trả lời VND: không hỏi thêm câu loại tiền khác phần khai."""
        x = self.nap_tep(*ng(1, 3, 585_000))
        self.assertEqual(self.hoi(self.tl(x, "VND")), [])

    def test_shop_du_so_cu_thi_theo_phan_khai(self):
        """Bố cục mới, shop đã đủ 14 ngày số cũ: lấy loại tiền shop khai, lệch cỡ thì vẫn hỏi."""
        self.nap_ghi(*((n, "Shop A", 100, 2) for n in range(1, 15)))
        x = self.nap_tep(*ng(15, 16, 110), ten="b.csv", td="Doanh số", nho=False)
        self.assertEqual((self.hoi(x), self.ch3(x)["ai"]["can"]), ([], "khai"))
        self.assertEqual(self.hoi(self.nap_tep(*ng(15, 16, 585_000), ten="c.csv", td="Doanh số", nho=False)), ["CH11::S1:co"])
        self.assertEqual([i[:4] for i in self.hoi(self.nap_tep(*ng(15, 16, 110, shop="Shop B"), ten="d.csv", td="Doanh số", nho=False))], ["CH3:"], "shop chưa có số cũ")

    def test_nguoi_nap_doi_va_mo_lai(self):
        self.lan_dau(*ng(1, 3, 100))
        x = self.nap_tep(*ng(4, 5, 110), ten="b.csv")
        i = self.ch3(x)["id"]
        x = self.tl(x, None, i)
        self.assertEqual(self.hoi(x), [i], "mở lại thì máy không tự trả lời nữa")
        x = self.tl(x, "USD", i)
        self.assertEqual((self.hoi(x), self.ch3(x)["traloi"], self.ch3(x)["ai"]), ([], {"chon": "USD", "them": None, "boi": "nguoi"}, None))
        self.ghi(self.lo)
        x = self.nap_tep(*ng(6, 7, 110), ten="c.csv")
        self.assertEqual(self.ch3(x)["traloi"]["chon"], "USD", "câu mới thay câu cũ")

    def test_mo_lai_lo_da_ghi(self):
        """Mở lại lô đã ghi mà máy đã tự trả lời: không thành bản nháp, ghi lại được."""
        self.lan_dau(*ng(1, 3, 100))
        self.nap_tep(*ng(4, 5, 110), ten="b.csv")
        dau = self.xem(self.lo)["dau_xem"]
        self.ghi(self.lo, dau=dau)
        x = self.xem(self.lo)
        self.assertEqual((x["trangthai"], x["nhap"], self.hoi(x)), ("da_ghi", None, []))
        self.assertTrue(self.ghi(self.lo, dau=dau)["trung"])


class KiemNhoDonVi(NenTien):
    def dau(self):
        """Tệp ghi 0,058 cho 58 đồng … một đơn quá nhỏ: hỏi đơn vị, trả lời nghìn."""
        x = self.nap_tep(*ng(1, 3, 0.2))
        self.tl(x, "MYR")
        x = self.xem(self.lo)
        self.assertEqual([i[:5] for i in self.hoi(x)], ["CH14:"])
        self.assertEqual(self.hoi(self.tl(x, 1000)), [])
        self.ghi(self.lo)

    def test_nho_don_vi(self):
        self.dau()
        x = self.nap_tep(*ng(4, 5, 0.21), ten="b.csv")
        q = next(q for q in x["cau"] if q["ma"] == "CH14")
        self.assertEqual((self.hoi(x), q["traloi"]["chon"], q["ai"]["can"], x["theo_shop"][0]["gmv"]["so"]), ([], 1000, "nho", 42_000))
        self.assertEqual(self.hoi(self.nap_tep(*ng(4, 5, 210), ten="c.csv")), ["CH11::S1:co"], "tệp này đã ghi đủ số: nhân nữa thì lệch 1.000 lần")

    def test_don_vi_khi_lo_dau_bi_loai_bo(self):
        self.dau()
        lo, x = self.lo, self.nap_tep(*ng(4, 5, 0.21), ten="b.csv")
        self.assertEqual(self.hoi(x), [])
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        self.assertEqual({i[:4] for i in self.hoi(self.xem(self.lo))}, {"CH3:"})
        self.assertEqual([i[:5] for i in self.hoi(self.tl(self.xem(self.lo), "MYR"))], ["CH14:"])

    def test_shop_moi_thi_hoi_don_vi(self):
        self.dau()
        x = self.nap_tep(*ng(4, 5, 0.21), *ng(4, 5, 0.3, shop="Shop B"), ten="b.csv")
        x = self.tl(x, "MYR")
        self.assertEqual([i[:5] for i in self.hoi(x)], ["CH14:"])


class KiemTuNhan(NenTien):
    HUY = (*BA, "giatri_huy")

    def test_truoc_ngay_khai_shop(self):
        with mock.patch.object(c1g.doctep, "_shop", side_effect=lambda t, g=c1g.doctep._shop: [s | {"tu": "2026-12-03"} for s in g(t)]):
            lo = self.nap_doc((1, "Shop A", 100, 2), (4, "Shop A", 100, 2))
            x = self.xem(lo)
            q, = x["cau"]
            self.assertEqual((q["ma"], q["traloi"]["boi"], q["ai"]["can"], x["duoc_ghi"], q["dulieu"]["shop"] and q["so_dong"]), ("CH10", "ai", "khai", True, 1))
            x = self.tra(lo, q["id"], "de_cho")
            self.assertEqual((self.hoi(x), x["theo_shop"][0]["so_dong"]), ([], 1))

    def test_vai_hang_bat_thuong(self):
        """01 trong 03 hàng 0 đơn mà có tiền: ghi đúng số trong tệp; quá nửa số hàng thì vẫn hỏi."""
        lo = self.nap_doc((1, "Shop A", 100, 0), (2, "Shop A", 100, 2), (3, "Shop A", 100, 2))
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual((q["id"], q["traloi"]["chon"], q["ai"]["can"]), ("CH11::S1:don_0", "dung", "tep"))
        lo = self.nap_doc((1, "Shop A", 100, 0), (2, "Shop A", 100, 0), (3, "Shop A", 100, 2), ten="b.csv")
        self.assertEqual(self.hoi(self.xem(lo)), ["CH11::S1:don_0"])
