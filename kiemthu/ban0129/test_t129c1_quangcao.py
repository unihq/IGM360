"""T129-C1 (QĐ923, QĐ924, QĐ35): nhiều cột quảng cáo trong 01 tệp mà có cột chưa rõ loại. Máy không tự cộng, không tự bỏ cột nào."""
import copy
from unittest import mock

from kiemthu.ban0129 import test_t129b2_xemso as b2
from kiemthu.ban0129 import test_t129h5_bocuc as h5
from kiemthu.ban0129.test_t129h3_chepso import COT, TD, NenChep, khoi
from maychu.hethong import xemso


def cot_qc(n):
    return [*copy.deepcopy(COT), *({"cot": "EFGH"[i], "truong": "qc_gmvmax", "kieu": "tien"} for i in range(n))]


class KiemCotQuangCao(NenChep):
    """Đi qua phần dựng kết quả của màn: câu hỏi, số ở từng nút, số sẽ ghi."""
    xem_bang, chon = b2.KiemKhuon.xem_bang, b2.KiemKhuon.chon

    def xem_qc(self, td, ds, tl=None, **k):
        """`ds` = [(ngày, các số quảng cáo)], 01 shop."""
        hang = [[*TD, *td], *([f"{n}/12/2026", "Shop A", 100, 4, *v] for n, v in ds)]
        return self.xem_bang(hang, khoi() | {"cot": cot_qc(len(td))} | k, tl=tl)

    def ghi(self, x):
        """Số quảng cáo sẽ ghi: {ngày: {trường: số}}."""
        ra = {}
        for k in x["_"]["so"]["khoi"]:
            for d in k["dong"]:
                for f, v in d["gt"].items():
                    if f.startswith("qc_") and v[0]:
                        o = ra.setdefault(int(d["gt"]["ngay"][0][8:]), {})
                        o[f] = o.get(f, 0) + int(v[0])
        return ra

    def nut(self, q):
        return {c["ma"]: c["ketqua"] and [(y["tien"], y["so"]) for y in c["ketqua"]] for c in q["chon"]}

    def test_hai_cot(self):
        td, ds = ("Quảng cáo (RM)", "C Ads (RM)"), [(15, (14, 5)), (16, (15, 6))]
        x = self.xem_qc(td, ds)
        q, = x["cau"]
        self.assertEqual((q["id"], q["ly"], q["so_dong"], x["duoc_ghi"]), ("CH2::quangcao", "quangcao", 2, False))
        self.assertEqual(self.nut(q), {"cot:T!E": [("MYR", 2900)], "cot:T!F": [("MYR", 1100)], "cong": [("MYR", 4000)], "de_cho": None})
        self.assertEqual(q["dulieu"]["qc"], [{"trang": "T", "cot": "E", "tieu_de": "Quảng cáo (RM)", "loai": None, "tien": "MYR", "so": 2900},
                                             {"trang": "T", "cot": "F", "tieu_de": "C Ads (RM)", "loai": "qc_cads", "tien": "MYR", "so": 1100}])
        self.assertEqual(q["dulieu"]["dong_mau"], [{"ngay": "2026-12-15", "shop": "S1", "ten": "Shop A", "tien": "MYR", "so": [1400, 500]},
                                                   {"ngay": "2026-12-16", "shop": "S1", "ten": "Shop A", "tien": "MYR", "so": [1500, 600]}])
        for ma, so, tong in (("cot:T!E", {15: {"qc_chung": 14}, 16: {"qc_chung": 15}}, 2900), ("cot:T!F", {15: {"qc_cads": 5}, 16: {"qc_cads": 6}}, 1100),
                             ("cong", {15: {"qc_chung": 19}, 16: {"qc_chung": 21}}, 4000)):
            with self.subTest(ma):
                y = self.xem_qc(td, ds, tl=self.chon(x, q, ma))
                self.assertEqual((y["cau"], self.ghi(y), y["theo_shop"][0]["quangcao"]["so"], y["duoc_ghi"]), ([], so, tong, True))
        y = self.xem_qc(td, ds, tl=self.chon(x, q, "de_cho"))
        s, = y["theo_shop"]
        self.assertEqual((y["cau"], s["gmv"]["so"], s["quangcao"], self.ghi(y), y["duoc_ghi"]), ([], 20000, None, {}, True), "chỉ quảng cáo chờ, số bán vẫn ghi")

    def test_khong_can_hoi(self):
        for td, ds, so in ((("Quảng cáo", "GMV Max", "C Ads"), [(15, (14, 9, 5)), (16, (15, 9, 6))], {15: {"qc_gmvmax": 9, "qc_cads": 5}, 16: {"qc_gmvmax": 9, "qc_cads": 6}}),
                           (("Quảng cáo", "QC khác", "C Ads"), [(15, (14, 9, 5))], {15: {"qc_chung": 14}}),
                           (("Quảng cáo", "C Ads"), [(15, (14, 0)), (16, (None, 5))], {15: {"qc_chung": 14}, 16: {"qc_cads": 5}}),
                           (("GMV Max", "C Ads"), [(15, (9, 5))], {15: {"qc_gmvmax": 9, "qc_cads": 5}})):
            with self.subTest(td):
                x = self.xem_qc(td, ds)
                self.assertEqual((x["cau"], self.ghi(x)), ([], so))

    def test_ba_cot(self):
        """Từ 03 cột: cột chưa rõ loại lớn nhất, các cột đã rõ loại, cộng tất cả; ngày không có cột được chọn thì hỏi tiếp."""
        td, ds = ("QC khác", "GMV Max", "C Ads"), [(15, (2, 9, 5))]
        x = self.xem_qc(td, ds)
        self.assertEqual({m: y and y[0][1] for m, y in self.nut(x["cau"][0]).items()}, {"cot:T!E": 200, "ro_loai": 1400, "cong": 1600, "de_cho": None})
        self.assertEqual(self.ghi(self.xem_qc(td, ds, tl=self.chon(x, x["cau"][0], "ro_loai"))), {15: {"qc_gmvmax": 9, "qc_cads": 5}})
        td, ds = ("QC một", "QC hai", "QC ba"), [(15, (90, 2, 3)), (16, (None, 4, 9))]
        x = self.xem_qc(td, ds)
        tl = self.chon(x, x["cau"][0], "cot:T!E")
        y = self.xem_qc(td, ds, tl=tl)
        self.assertEqual(([q["id"] for q in y["cau"]], self.nut(y["cau"][0])["cot:T!G"]), (["CH2::quangcao:2"], [("MYR", 900)]))
        z = self.xem_qc(td, ds, tl=tl | self.chon(y, y["cau"][0], "cong"))
        self.assertEqual((z["cau"], self.ghi(z)), ([], {15: {"qc_chung": 90}, 16: {"qc_chung": 13}}))

    def test_cot_tong_lech(self):
        """QĐ923: thêm lựa chọn lấy cột tổng; 01 câu cho cả tệp, chỉ áp cho ngày lệch."""
        td, ds = ("Tổng quảng cáo", "GMV Max", "C Ads"), [(15, (14, 7, 5)), (16, (15, 9, 6))]
        x = self.xem_qc(td, ds)
        q, = x["cau"]
        self.assertEqual((q["id"], q["so_dong"], [c["ma"] for c in q["chon"]]), ("CH11::qc_tong", 1, ["lay_cot_tong", "lay_tong_loai", "de_cho"]))
        d = q["dulieu"]
        self.assertEqual((d["shop"], d["ten"], [y["so"] for y in d["hai_so"]], d["chenh"], d["dong_mau"][0]["so"]), (None, None, [1400, 1200], [{"tien": "MYR", "so": 200}], [1400, 1200]))
        for ma, so in (("lay_cot_tong", {"qc_chung": 14}), ("lay_tong_loai", {"qc_gmvmax": 7, "qc_cads": 5})):
            y = self.xem_qc(td, ds, tl=self.chon(x, q, ma))
            self.assertEqual((y["cau"], self.ghi(y)), ([], {15: so, 16: {"qc_gmvmax": 9, "qc_cads": 6}}))

    def test_so_am_khong_ghi(self):
        x = self.xem_qc(("Quảng cáo", "C Ads"), [(15, (-14, 5))])
        self.assertEqual([(q["ma"], q["ly"]) for q in x["cau"]], [("CH12", "am")])

    def trang(self, *ds, tl=None):
        """Mỗi trang 01 bảng: (tên, [(ngày, các số)], tên cột). """
        bang = self.bang(*((t, [["Ngày", "Shop", *td], *([f"{n}/{m}/2026", "Shop A", *v] for n, m, v in hang)]) for t, hang, td in ds))
        k = [khoi(t) | {"cot": [*copy.deepcopy(COT[:2]), *({"cot": "CDE"[i], "truong": "gmv" if x.startswith("GMV (") else "qc_gmvmax", "kieu": "tien"} for i, x in enumerate(td))],
                        "tien_ma": {"ma": "MYR", "o": "C1"}} for t, _, td in ds]
        self.chep(bang, *k)
        r = xemso.tinh(bang, self.ct, self.bi, b2.SHOP_DU, b2.HOM_NAY, None, tl)
        return xemso.xem(r["goi"], b2.SHOP_DU, xemso.tra_loi_may(None, r["traloi"]), b2.HOM_NAY, "so.xlsx", "xlsx", thu=r["goi_thu"]) | {"_": r}

    def test_moi_thang_mot_trang_la_mot_cot(self):
        """Trang T11, T12 cùng tên cột, khác ngày: hỏi chung 01 lần, không hỏi từng trang."""
        td = ("GMV (RM)", "Quảng cáo (RM)", "C Ads (RM)")
        ds = (("T11", [(15, 11, (100, 14, 5))], td), ("T12", [(15, 12, (100, 20, 6))], td))
        x = self.trang(*ds)
        q, = [q for q in x["cau"] if q["ma"] == "CH2"]
        self.assertEqual({m: y and y[0][1] for m, y in self.nut(q).items()}, {"cot:T11!D": 3400, "cot:T11!E": 1100, "cong": 4500, "de_cho": None})
        self.assertEqual([(y["trang"], y["cot"]) for y in q["dulieu"]["qc"]], [(None, "D"), (None, "E")])
        y = self.trang(*ds, tl=self.chon(x, q, "cot:T11!D"))
        self.assertEqual((y["cau"], y["theo_shop"][0]["quangcao"]["so"]), ([], 3400))

    def test_hai_trang_cung_ngay_la_hai_cot(self):
        """02 trang cùng tên cột "Chi phí", cùng ngày: 02 số khác nhau, hỏi; doanh số vẫn đủ."""
        ds = (("Bán", [(15, 12, (100,)), (16, 12, (200,))], ("GMV (RM)",)), ("Max", [(15, 12, (9,))], ("Chi phí (RM)",)), ("Ads", [(15, 12, (5,))], ("Chi phí (RM)",)))
        x = self.trang(*ds)
        q, = x["cau"]
        self.assertEqual({m: y and y[0][1] for m, y in self.nut(q).items()}, {"cot:Max!C": 900, "cot:Ads!C": 500, "cong": 1400, "de_cho": None})
        y = self.trang(*ds, tl=self.chon(x, q, "cong"))
        self.assertEqual((y["cau"], y["theo_shop"][0]["gmv"]["so"], y["theo_shop"][0]["quangcao"]["so"]), ([], 30000, 1400))


class KiemNho(NenChep):
    """Nhớ theo bố cục, chỉ dùng lại khi số không trái với cách đã chọn."""
    ghi, dau, tra_het, sau, t = h5.KiemBoCuc.ghi, h5.KiemBoCuc.dau, h5.KiemBoCuc.tra_het, h5.KiemBoCuc.sau, staticmethod(h5.KiemBoCuc.t)

    def setUp(self):
        super().setUp()
        self.kho = []
        self.enterContext(mock.patch.object(h5.bocuc, "_doc", side_effect=lambda _: [(i, b["tieu_de"], b["anhxa"]) for i, b in reversed(self.kho)]))

    def qc(self, *ds, td=("Quảng cáo", "C Ads")):
        return self.t(*([f"{n}/12/2026", "Shop A", 100, 4, *v] for n, v in ds), td=[*TD, *td])

    def dau_qc(self, chon, *ds, td=("Quảng cáo", "C Ads")):
        self.dau(self.qc(*ds, td=td), cot=cot_qc(len(td)), tl={"CH2": chon})

    def test_nho_cot(self):
        self.dau_qc("cot:T!E", (13, (14, 5)))
        nho = [m for m in self.kho[0][1]["anhxa"]["nho"] if m["phan"] == 0]
        self.assertEqual([(m["khoa"], m["chon"], m["lua"]) for m in nho], [("quangcao", "cot:1:E", ["1:E", "1:F"])], "không lưu tên trang, không lưu số")
        self.assertEqual((self.sau(self.qc((15, (20, 5)), (16, (None, 7)))), self.kq["khoi"][0]["dong"][0]["gt"]["qc_chung"][0], self.kq["khoi"][0]["dong"][1]["gt"]["qc_cads"][0]), ([], 20, 7))
        self.assertEqual([m for m, _ in self.sau(self.qc((15, (4, 5))))], ["CH2"], "cột đã chọn làm tổng mà nhỏ hơn cột kia: hỏi lại")
        self.assertEqual(self.sau(self.qc((15, (4, 5))), tl={"CH2": "cong"})[0][0], "CH2")
        self.assertEqual((self.sau(self.qc((15, (20, 5)))), self.kq["khoi"][0]["dong"][0]["gt"]["qc_chung"][0]), ([], 25), "câu trả lời mới thay câu cũ")

    def test_co_them_cot_thi_hoi_lai(self):
        td = ("Quảng cáo", "C Ads", "QC khác")
        self.dau_qc("cong", (13, (14, 5, None)), td=td)
        self.assertEqual(self.sau(self.qc((15, (20, 5, None)), td=td)), [])
        self.assertEqual([m for m, _ in self.sau(self.qc((15, (20, 5, 3)), td=td))], ["CH2"], "cột chưa từng có số: người nạp chưa biết là có cộng")
