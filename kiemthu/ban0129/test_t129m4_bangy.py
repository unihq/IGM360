"""Bảng ý gõ kèm × loại câu hỏi × thời điểm (0.12.9 M4; QĐ915, QĐ931, QĐ935, QĐ958): mọi loại ý, gõ ở câu nào cũng đi cùng 01 đường: áp như nhau, còn nguyên khi
Đổi câu trả lời, và nhớ sang tệp sau giống bấm nút."""
import unittest
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129.test_t129tdc_thu import hang, x
from kiemthu.ban0129.test_t129tdd_caugo import NenGo, tt
from maychu.dulieu import ketnoi
from maychu.hethong import bocuc, doctep, ghiso, napghi
from maychu.hethong.mohinh import bannhin, tudo

KIEU = {"?": "tien", "ngay": "ngay", "shop": "chu", "gmv": "tien", "so_don": "so", "giatri_hoan": "tien", "giatri_huy": "tien", "qc_gmvmax": "tien"}
NGAY, THU2 = ("2026-12-14", "2026-12-15", "2026-12-16"), ("2026-11-23", "2026-11-30", "2026-12-07")
TUAN = {"2026-11-23": "2026-W48", "2026-11-30": "2026-W49", "2026-12-07": "2026-W50"}
T = bannhin.TEN_CSV
doc_ = lambda **k: x("cach_doc", **k)
khoang = lambda n: {"tu": n, "den": n}
dm = lambda n: f"{n[8:]}/{n[5:7]}"
chon = lambda ma: {"ma": "chon", "chon": ma}


def bang(ten, ngay, gia=(1000, 1100, 1200), e=5):
    return [[n, ten, g, 5, e] for n, g in zip(ngay, gia)]


# loại câu → (hàng, tham số tệp, chữ trả lời, thao tác, nút chọn lại sau khi Đổi)
def mau(ma, ngay):
    A = bang("Shop A", ngay)
    return {
        "CH2": ([[*h, 7] for h in A], {"them": [("Hoàn (RM)", "giatri_hoan")]}, "cột F không dùng", x("nghia_cot", cot="F", truong="khong_dung"), "khong_dung"),
        "CH3": (A, {"gmv": "GMV", "e": "Hoàn"}, "tiền MYR", doc_(tien="MYR"), "MYR"),
        "CH4": (bang("Shop A", ngay, ("1.000", "1.100", "1.200")), {}, "dấu chấm là hàng nghìn", doc_(kieu_so="chau_au"), "cham"),
        "CH5": (bang("Shop A", THU2), {}, "là số từng ngày", doc_(ky_dai="ngay"), "dung"),
        "CH6": ([*A[:2], [ngay[2], None, 1200, 5, 5]], {}, "hàng 4 như hàng trên", x("dien_trong", hang(4), truong="shop", theo_tren=True), "nhu_hang_tren"),
        "CH7": (A, {"cuoi": 3}, "hàng 4 là số liệu", x("hang", hang(4), lay=True), "ghi"),
        "CH8": (bang("Tiệm X", ngay), {}, "Shop A", x("shop", shop="Shop A"), "S1"),
        "CH9": (A, {}, "là Shop B", x("shop", shop="Shop B"), None),
        "CH10": (A, {}, "số đúng", chon("dung"), "dung"),
        "CH11": (bang("Shop A", ngay, e=5000), {"e": "Giá trị hủy (RM)", "truong_e": "giatri_huy"}, "số đúng", chon("dung"), "dung"),
        "CH12": ([*A[:2], [ngay[2], "Shop A", "abc", 5, 5]], {}, "GMV hàng 4 là 1200", x("so", hang(4), truong="gmv", cum="1200"), "de_cho"),
        "CH14": (A, {"gmv": "GMV (RM, nghìn)"}, "theo nghìn", doc_(he_so=1000), 1000),
        "CH16": ([*A, [ngay[0], "Shop A", 300, 3, 1]], {}, "cộng lại", chon("cong"), "cong"),
    }[ma]


def y_kem(y, ma, ngay):
    i = 2 if ma in ("CH6", "CH7", "CH12") else 0
    cho = hang(4) if i else khoang(ngay[0])
    return {"T": ("tiền USD", doc_(tien="USD")), "V": ("số ghi theo nghìn", doc_(he_so=1000)), "C": ("cột E không dùng", x("nghia_cot", cot="E", truong="khong_dung")),
            "K": ("là số cả tuần", doc_(ky_dai="tuan_dau")), "N": (f"số đơn {'hàng 4' if i else dm(ngay[0])} là 9", x("so", cho, truong="so_don", cum="9")),
            "B": (f"bỏ ngày {dm(ngay[0])}", x("hang", khoang(ngay[0]), lay=False)), "P": (f"ngày {dm(ngay[1])} để chờ", x("de_cho", khoang(ngay[1]))),
            "S": ("là Shop B", x("shop", shop="Shop B"))}[y]


# gõ "ngày … để chờ" ở câu chỉ nghi vài số thì chỉ các số đó nằm lại (QĐ956); câu khác thì cả dòng
CHO = {"CH2": ("giatri_hoan",), "CH3": ("gmv", "giatri_hoan"), "CH4": ("gmv",), "CH14": ("gmv",)}


class NenBang(NenGo):
    def nap_bang(self, hang_, gmv="GMV (RM)", e="Hoàn (RM)", truong_e="giatri_hoan", them=(), cuoi=None, ten="a.csv", nho=False, tren=()):
        cot = ["ngay", "shop", "gmv", "so_don", truong_e, *(f for _, f in them)]
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1 + len(tren)], "hang_dau": 2 + len(tren), **({"hang_cuoi": cuoi} if cuoi else {}),
             "cot": [{"cot": "ABCDEFG"[i], "truong": f, "kieu": KIEU[f]} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, f in enumerate(cot)]}
        dau = ";".join(["Ngày", "Shop", gmv, "Số đơn", e, *(t for t, _ in them)])
        lo = self.lo_moi("\n".join([*tren, dau, *(";".join("" if v is None else str(v) for v in h) for h in hang_)]).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def go_y(self, lo, goc, ds, **k):
        cum = tudo.tach_cum(goc, ["Shop A", "Shop B"])
        ds = [d | ({"cum": [q["ma"] for q in cum if q["so"] == d["cum"]][-1]} if d["ma"] == "so" else {}) for d in ds]
        return self.go(lo, goc, tt(*ds), **k)

    def so_kho(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return {(c.shop, c.ngay, c.truong): (c.tien_ma if hasattr(c, "tien_ma") else getattr(c, "tien", None), c.so) for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con}
        finally:
            cn.close()


class KiemBangY(NenBang):
    def _shop(self, ma):
        """Câu CH9, CH10 chỉ có khi shop chưa khai công ty, khai sau ngày của số."""
        them = {"CH9": {"congty": None}, "CH10": {"tu": "2026-12-20"}}.get(ma)
        return mock.patch.object(doctep, "_shop", side_effect=lambda t, g=doctep._shop: [s | (them if s["ma"] == "S1" else {}) for s in g(t)]) if them else nullcontext()

    def mong(self, ma, y, doi):
        """Số phải có trong sổ, tính thẳng từ bảng mẫu."""
        ngay, ra = THU2 if "K" in y or ma == "CH5" else NGAY, {}
        i_n, e_ten = 2 if ma in ("CH6", "CH7", "CH12") else 0, "giatri_huy" if ma == "CH11" else "giatri_hoan"
        for i, n in enumerate(ngay):
            gmv, don, e = (1000, 1100, 1200)[i], 5, 5000 if ma == "CH11" else 5
            if ma == "CH16" and i == 0:
                gmv, don, e = 1300, 8, 6
            if "B" in y and i == 0:
                continue
            cho = CHO.get(ma, ("gmv", "so_don", e_ten)) if "P" in y and i == 1 else ()
            gmv, e = gmv * (1000 if "V" in y or ma == "CH14" else 1), e * (1000 if "V" in y else 1)
            don = 9 if "N" in y and i == i_n else don
            tien, shop = "USD" if "T" in y else "MYR", "S2" if ma == "CH9" or "S" in y and (ma not in ("CH7", "CH12") or i == 2) else "S1"
            n = TUAN[n] if "K" in y else n
            dong = ({} if ma == "CH12" and doi and i == 2 else {(shop, n, "gmv"): (tien, gmv * 100)}) | {(shop, n, "so_don"): (None, don * 100)} | ({} if "C" in y else {(shop, n, e_ten): (tien, e * 100)})
            ra |= {k: v for k, v in dong.items() if k[2] not in cho}
        return ra

    def o(self, ma, y, doi, chi_y=False):
        """01 ô của bảng: gõ câu trả lời kèm các ý `y`, áp dụng, (Đổi rồi chọn lại nút,) ghi → sổ phải đúng `mong`. `chi_y`: gõ riêng ý, câu trả lời thì bấm nút."""
        ngay = THU2 if "K" in y or ma == "CH5" else NGAY
        hang_, tep, chu, tra, nut = mau(ma, ngay)
        lo = self.nap_bang(hang_, **tep)
        m = self.xem(lo)
        if "K" in y and ma in ("CH9", "CH10", "CH11"):
            m = self.tra(lo, next(q["id"] for q in m["cau"] if q["ma"] == "CH5"), "dung")
        if ma == "CH10":                    # máy đã tự trả lời: mở lại câu rồi mới gõ
            m = self.tra(lo, next(q["id"] for q in m["cau"] if q["ma"] == ma), None)
        cau = lambda m: next((q["id"] for q in m["cau"] if q["ma"] == ma), None)
        self.assertTrue(cau(m), [q["id"] for q in m["cau"]])
        kem = [y_kem(z, ma, ngay) for z in y]
        r = self.go_y(lo, ", ".join([*([] if chi_y else [chu]), *(a for a, _ in kem)]), [*([] if chi_y else [tra]), *(b for _, b in kem)], ma=ma)
        self.assertEqual(r["trangthai"], "cho_ap", r["hoi"] or r["loi_ma"])
        m = self.ap(lo, r)
        if chi_y:
            m = self.tra(lo, cau(m), nut)
        if doi:
            m = self.tra(lo, cau(m), None)
            self.assertIn(cau(m), self.hoi(m), "Đổi thì câu hiện lại")
            m = self.tra(lo, cau(m), nut)
        self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
        self.ghi(lo)
        self.assertEqual(self.so_kho(), self.mong(ma, y, doi))

    def cac_o(self, ds, doi, **k):
        for ma, y in ds:
            with self.subTest(cau=ma, y=y, doi=doi):
                self.doCleanups()
                self.setUp()
                with self._shop(ma):
                    self.o(ma, y, doi, **k)

    # tiền, đơn vị, cột, số gõ thay; bỏ ý trùng với chính câu đó, ý có 02 cách hiểu
    KEM = (("CH2", "TVCN"), ("CH3", "VCN"), ("CH4", "TVCN"), ("CH5", "TVCN"), ("CH6", "TVCN"), ("CH7", "TVC"), ("CH8", "TVCN"), ("CH10", "TVCN"), ("CH11", "TVCN"), ("CH12", "TCN"),
           ("CH14", "TCN"), ("CH16", "TVC"))
    TUAN_, SHOP = tuple((c, "K") for c in ("CH2", "CH3", "CH4", "CH8", "CH10", "CH11", "CH14")), tuple((c, "S") for c in ("CH3", "CH7", "CH10", "CH11", "CH12"))

    def test_ap_dung(self):
        self.cac_o([*self.KEM, *self.SHOP, ("CH9", "TVCN"), ("CH9", "TBP")], False)

    def test_doi_cau_van_con_y_kem(self):
        # hết câu thì không có gì để Đổi: CH10 là câu của đúng shop cũ; CH2, CH11 hỏi về cột mà ý kèm vừa bỏ
        kem = [(c, y.replace("C", "") if c in ("CH2", "CH11") else y) for c, y in self.KEM]
        self.cac_o([*kem, *self.TUAN_, *(y for y in self.SHOP if y[0] != "CH10")], True)

    def test_doi_cau_van_bo_van_cho(self):
        self.cac_o([(c, "BP") for c in ("CH2", "CH3", "CH4", "CH5", "CH8", "CH14")], True)

    def test_chi_go_y_kem_roi_bam_nut(self):
        self.cac_o([("CH2", "K"), ("CH3", "KV"), ("CH4", "TVK"), ("CH8", "KT"), ("CH14", "KT")], False, chi_y=True)


class KiemPhamVi(NenBang):
    """Loại tiền, đơn vị gõ ở 01 câu áp cho những dòng nào."""
    HAI = [*bang("Shop A", NGAY), *bang("Shop B", NGAY)]

    def gmv(self, m):
        return {s["shop"]: (s["gmv"]["tien"], s["gmv"]["so"]) for s in m["theo_shop"]}

    def test_cau_som_hon_ngay_hieu_luc_co_ca_khoang(self):
        self.dc("UPDATE shop SET hieuluc_tu = '2026-12-20'")
        lo = self.nap_bang(bang("Shop A", NGAY))
        q, = (q for q in self.xem(lo)["cau"] if q["ma"] == "CH10")
        self.assertEqual([q["dulieu"][k] for k in ("tu", "den", "som_nhat", "hieuluc_tu")], [NGAY[0], NGAY[-1], NGAY[0], "2026-12-20"])

    def test_tien_go_kem_giong_hang_tren(self):
        """Ô shop trống gõ "giống hàng trên, tiền USD": loại tiền của cả shop đó, không chỉ của hàng trống (QA 96)."""
        A = bang("Shop A", NGAY)
        for y in (x("dien_trong", hang(3), truong="shop", theo_tren=True), chon("nhu_hang_tren")):         # AI trả từng ô, hoặc trả đúng nút của câu: cùng số
            with self.subTest(y["ma"]):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang([A[0], [NGAY[1], None, 1100, 5, 5], A[2], *bang("Shop B", NGAY[:1])])
                r = self.go_y(lo, "giống hàng trên, tiền USD", [y, doc_(tien="USD")], ma="CH6")
                self.assertEqual(self.gmv(self.ap(lo, r)), {"S1": ("USD", 330_000), "S2": ("MYR", 100_000)})

    def test_doi_cau_shop_chua_khai_van_bo_hang(self):
        """CH9 gõ "là Shop B, bỏ hàng 4" rồi Đổi: câu hiện lại, hàng 4 vẫn bỏ (QA 98)."""
        for chu, y in (("bỏ hàng 4", x("hang", hang(4), lay=False)), ("hàng 4 để chờ", x("de_cho", hang(4)))):
            with self.subTest(chu):
                self.doCleanups()
                self.setUp()
                khai = lambda t, g=doctep._shop: [s | ({"congty": None} if s["ma"] == "S1" else {}) for s in g(t)]
                with mock.patch.object(doctep, "_shop", side_effect=khai):
                    lo = self.nap_bang(bang("Shop A", NGAY))
                    i = next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH9")
                    m = self.ap(lo, self.go_y(lo, f"là Shop B, {chu}", [x("shop", shop="Shop B"), y], ma="CH9"))
                    self.assertEqual(self.gmv(m), {"S2": ("MYR", 210_000)})
                    m = self.tra(lo, i, None)
                    self.assertEqual((self.hoi(m), m["duoc_ghi"], next(q["so_dong"] for q in m["cau"] if q["id"] == i)), ([i], False, 2))

    def test_hang_duoi_bang_van_nho_don_vi(self):
        """Tệp có hàng nằm dưới bảng: đơn vị gõ kèm vẫn nhớ, tệp sau không lặng lẽ ghi số chưa nhân; hàng dưới bảng vẫn hỏi lại (QA 106)."""
        tong, sau = ["Tổng", None, 9999, 99, 99], [["2026-12-21", "Shop A", 41, 5, 5], ["2026-12-22", "Shop A", 42, 5, 5]]
        for ten, dau, cuoi, goc, y, tep_sau, cuoi_sau, so in (
                ("hàng tổng", [*bang("Shop A", NGAY), tong], 4, "bỏ hàng tổng, số ghi theo nghìn", x("hang", hang(5), lay=False), [*sau, tong], 3, 83_000),
                ("hàng số liệu", bang("Shop A", NGAY), 3, "hàng 4 là số liệu, số ghi theo nghìn", x("hang", hang(4), lay=True), sau, 2, 83_000),
                ("hàng số liệu, shop chưa nhớ", bang("Shop A", NGAY), 3, "hàng 4 là số liệu, số ghi theo nghìn", x("hang", hang(4), lay=True), [sau[0], [sau[1][0], "Shop B", *sau[1][2:]]], 2, None)):
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(dau, cuoi=cuoi, nho=True)
                m = self.ap(lo, self.go_y(lo, goc, [y, doc_(he_so=1000)], ma="CH7"))
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                lo = self.nap_bang(tep_sau, cuoi=cuoi_sau, nho=True, ten="b.csv")
                hoi = self.hoi(self.xem(lo))
                self.assertEqual([i.partition(":")[0] for i in hoi], ["CH7"])
                m = self.tra(lo, hoi[0], "bo" if ten == "hàng tổng" else "ghi")
                if so is None:                    # shop chưa có đơn vị đã nhớ: hỏi, không theo Shop A
                    self.assertEqual(({i.partition(":")[0] for i in self.hoi(m)}, m["duoc_ghi"]), ({"CH14"}, False))
                    continue
                self.assertEqual((self.hoi(m), self.gmv(m)), ([], {"S1": ("MYR", so * 100)}))
                self.assertEqual({q["traloi"]["chon"] for q in m["cau"] if q["ma"] == "CH14"}, {1000})

    def test_don_vi_khong_neu_shop_thi_ca_cot(self):
        """QĐ958: "theo nghìn" không nêu shop thì áp cho mọi shop, bảng xem trước đủ mọi shop; nêu shop, ngày, hàng thì chỉ chỗ đó."""
        hang_ = [*bang("Shop A", NGAY)[:2], [NGAY[2], None, 1200, 5, 5], *bang("Shop B", NGAY)]
        go = "hàng 4 như hàng trên"
        tren, kem = x("dien_trong", hang(4), truong="shop", theo_tren=True), lambda cho=None: doc_(he_so=1000) | {"cho": cho or {}}
        for chu, y, mong in (("số ghi theo nghìn", kem(), {"S1": ("MYR", 330_000_000), "S2": ("MYR", 330_000_000)}),
                             ("Shop B theo nghìn", kem({"ten": "Shop B"}), {"S1": ("MYR", 330_000), "S2": ("MYR", 330_000_000)}),
                             ("hàng 4 theo nghìn", kem(hang(4)), {"S1": ("MYR", 120_210_000), "S2": ("MYR", 330_000)})):
            with self.subTest(chu):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(hang_)
                if "Shop B" in chu:             # câu chỉ hỏi hàng 4: hàng của Shop B phải nói ở "Sửa cách hiểu"
                    self.assertEqual(self.go_y(lo, f"{go}, {chu}", [tren, y], ma="CH6")["loi_ma"], "chua_hieu")
                    self.ap(lo, self.go_y(lo, chu, [y], phan="p1"))
                    m = self.tra(lo, f"CH6:{T}:1:shop", "nhu_hang_tren")
                else:
                    r = self.go_y(lo, f"{go}, {chu}", [tren, y], ma="CH6")
                    if "hàng 4" not in chu:
                        self.assertEqual({z["shop"] for z in r["thu"]}, {"S1", "S2"})
                    m = self.ap(lo, r)
                self.assertEqual(self.gmv(m), mong)

    def test_tien_ngoai_bang(self):
        """Hàng nằm ngoài bảng: loại tiền là của mọi dòng cùng shop ở bảng ngay trên; Đổi thì câu hiện lại, loại tiền còn nguyên."""
        lo = self.nap_bang([*self.HAI, *bang("Shop A", ("2026-12-17",))], cuoi=7)
        m = self.ap(lo, self.go_y(lo, "hàng 8 là số liệu, tiền USD", [x("hang", hang(8), lay=True), doc_(tien="USD")], ma="CH7"))
        self.assertEqual(self.gmv(m), {"S1": ("USD", 430_000), "S2": ("MYR", 330_000)})
        i = next(q["id"] for q in m["cau"] if q["ma"] == "CH7")
        m = self.tra(lo, i, None)
        self.assertEqual(self.hoi(m), [i])
        self.assertEqual(self.gmv(self.tra(lo, i, "bo")), {"S1": ("USD", 330_000), "S2": ("MYR", 330_000)})

    def test_bo_hang_tong_kem_tien_don_vi(self):
        """Câu hỏi hàng tổng: đơn vị là của cả cột, loại tiền là của các dòng hàng tổng đó cộng; nêu đúng số dòng được áp; Đổi thì còn nguyên."""
        for chu, y, mong in (("theo nghìn", doc_(he_so=1000), ("MYR", 330_000_000)), ("tiền USD", doc_(tien="USD"), ("USD", 330_000))):
            with self.subTest(chu):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang([*bang("Shop A", NGAY), ["Tổng", None, 9999, 15, 15]])
                i, = self.hoi(self.xem(lo))
                r = self.go_y(lo, f"bỏ hàng 5, {chu}", [x("hang", hang(5), lay=False), y], ma=i[:3])
                self.assertEqual([h["so_dong"] for h in r["hieu"]], [1, 3])
                m = self.ap(lo, r)
                self.assertEqual(self.gmv(m), {"S1": mong})
                self.assertIn([y["so"] for y in m["bao"] if y["ma"] in ("don_vi_go", "tien_khac_tep")], ([3], []))
                self.assertEqual(self.hoi(self.tra(lo, i, None)), [i])
                self.assertEqual(self.gmv(self.tra(lo, i, "bo")), {"S1": mong})

    def test_khong_gan_duoc_thi_hoi_lai(self):
        """Loại tiền gõ kèm mà không dòng nào sẽ ghi nhận được thì hỏi lại, không báo đã hiểu."""
        lo = self.nap_bang([[NGAY[0], "Shop A", 1000, 5, 5], [NGAY[1], "Shop A", 1100, 5, 5]], cuoi=2)
        r = self.go_y(lo, "bỏ hàng 3, hàng 3 tiền USD", [x("hang", hang(3), lay=False), doc_(tien="USD") | {"cho": hang(3)}], ma="CH7")
        self.assertEqual((r["trangthai"], r["loi_ma"], tudo.LY["dong"] in self.goi[1][0]), ("loi", "chua_hieu", True))

    def test_doi_chi_mo_cot_dang_hoi(self):
        """Hỏi cột G, gõ kèm "cột E không dùng": Đổi chỉ mở lại cột G."""
        lo = self.nap_bang([[*h, 7, 9] for h in bang("Shop A", NGAY)], e="Hủy (RM)", truong_e="giatri_huy", them=[("Hoàn (RM)", "giatri_hoan"), ("Hoàn 2 (RM)", "giatri_hoan")])
        i, = self.hoi(self.xem(lo))
        cot = lambda c: x("nghia_cot", cot=c, truong="khong_dung")
        self.ap(lo, self.go_y(lo, "cột G không dùng, cột E không dùng", [cot("G"), cot("E")], ma="CH2"))
        m = self.tra(lo, i, None)
        self.assertEqual(self.hoi(m), [i])
        self.tra(lo, i, "khong_dung")
        self.ghi(lo)
        self.assertEqual({f for _, _, f in self.so_kho()}, {"gmv", "so_don", "giatri_hoan"})


class KiemTepSau(NenBang):
    """Gõ thì nhớ sang tệp sau giống bấm nút, theo shop khi chỉ nói 01 shop."""
    HOI_MOT_NGAY = True
    T1, T2, KHAC = ("2026-10-05", "2026-10-12", "2026-10-19"), ("2026-10-26", "2026-11-02", "2026-11-09"), ("2026-11-17", "2026-11-24", "2026-12-01")
    N2 = ("2026-12-01", "2026-12-02", "2026-12-04")

    def sau(self, hang_, **k):
        m = self.xem(self.nap_bang(hang_, ten=f"{hang_[0][0]}.csv", nho=True, **k))
        return self.hoi(m), {s["shop"]: s["gmv"] and s["gmv"]["so"] for s in m["theo_shop"] or ()}, m

    def test_ky(self):
        """"Cả tuần", "từng ngày" gõ thì tệp sau tự áp và màn nêu rõ; các ngày rơi vào thứ khác thì hỏi lại đúng shop đó."""
        A, B = (lambda n: bang("Shop A", n)), (lambda n: bang("Shop B", n))
        lo = self.nap_bang([*A(self.T1), *B(self.T1)])
        m = self.ap(lo, self.go_y(lo, "Shop A là số cả tuần", [doc_(ky_dai="tuan_dau") | {"cho": {"ten": "Shop A"}}], ma="CH5"))
        self.tra(lo, next(q["id"] for q in m["cau"] if q["ma"] == "CH5"), "dung")
        self.ghi(lo)
        hoi, _, m = self.sau([*A(self.T2), *B(self.T2)])
        self.assertEqual((hoi, [(y["ky"], y["ten"], y["so_dong"]) for y in m["ky_nho"]]), ([], [("tuan", ["Shop A"], 3), ("ngay", ["Shop B"], 3)]))
        hoi, _, m = self.sau([*A(self.KHAC), *B(self.KHAC)])
        self.assertEqual((hoi, [y["ten"] for y in m["ky_nho"]]), (["CH5::1:tuan@S1"], [["Shop B"]]))

    def test_ky_lan_ngay_voi_tuan(self):
        """01 dòng của shop gõ "cả tuần", các dòng còn lại trả lời "từng ngày": tệp sau theo câu đã trả lời cho cả shop, không theo dòng gõ riêng."""
        lo = self.nap_bang([*bang("Shop A", self.T1)[:2], [self.T1[2], "Shop A", "abc", 5, 5]])
        self.ap(lo, self.go_y(lo, "GMV hàng 4 là 1200, hàng 4 là số cả tuần", [x("so", hang(4), truong="gmv", cum="1200"), doc_(ky_dai="tuan_dau") | {"cho": hang(4)}], ma="CH12"))
        self.tra(lo, next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH5"), "dung")
        self.ghi(lo)
        self.assertEqual({n for _, n, _ in self.so_kho()}, {*self.T1[:2], "2026-W43"})
        hoi, _, m = self.sau(bang("Shop A", self.T2))
        self.assertEqual((hoi, {y["ky"] for y in m["ky_nho"]}), ([], {"ngay"}))

    def test_mot_ngay(self):
        lo = self.nap_bang(bang("Shop A", ("2026-11-23",)))
        self.ap(lo, self.go_y(lo, "là số cả tuần", [doc_(ky_dai="tuan_dau")], ma="CH5"))
        self.ghi(lo)
        hoi, _, m = self.sau(bang("Shop A", ("2026-11-30",)))
        self.assertEqual((hoi, [(y["ky"], y["ten"]) for y in m["ky_nho"]], m["phan"][0]["ky"]), ([], [("tuan", None)], "tuan"))

    def test_don_vi(self):
        hai = lambda n: [*bang("Shop A", n), *bang("Shop B", n)]
        lo = self.nap_bang(hai(NGAY))
        self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
        self.ghi(lo)
        self.assertEqual(self.sau(hai(self.N2))[:2], ([], {"S1": 330_000_000, "S2": 330_000_000}))

    def test_tep_them_ghi_chu_la_van_nho_don_vi(self):
        """Tệp sau thêm 01 dòng ghi chú lạ dưới bảng nên AI đọc lại từ đầu: đơn vị đã biết ở tệp trước vẫn áp hoặc hỏi, không lặng lẽ ghi số chưa nhân (QĐ931, QĐ924)."""
        la = lambda n: [*bang("Shop A", n), ["Chị Hoa xem lại với kho", None, None, None, None]]
        nghin = {"gmv": "GMV (RM, nghìn)"}
        for ten, k1, go, k2, mong in (
                ("gõ theo nghìn", {}, "số ghi theo nghìn", {}, ([], {"S1": 330_000_000}, [1000, 1000])),
                ("tiêu đề ghi sẵn nghìn, chỉ nhân 01 lần", nghin, None, nghin, ([], {"S1": 330_000_000}, [])),
                ("chưa bao giờ phải nhân", {}, None, {}, ([], {"S1": 330_000}, []))):
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(bang("Shop A", NGAY), **k1)
                if go:
                    self.ap(lo, self.go_y(lo, go, [doc_(he_so=1000)], phan="p1"))
                for i in self.hoi(self.xem(lo)):
                    self.tra(lo, i, 1000)
                self.ghi(lo)
                hoi, so, m = self.sau(la(self.N2), cuoi=4, **k2)
                self.assertEqual((hoi, so, [q["traloi"]["chon"] for q in m["cau"] if q["ma"] == "CH14"]), mong)

    def test_tep_truoc_ghi_don_vi_o_dong_dau_tep_sau_khong(self):
        """Tệp trước có dòng "Đơn vị: nghìn đồng" phía trên bảng, tệp sau cùng tiêu đề mà không có dòng đó, AI đọc lại: hỏi đơn vị, như khi máy tự nhận bố cục."""
        def tra_het(lo):           # 02 cột tiền, mỗi cột 01 câu
            m, n = self.xem(lo), 0
            while hoi := self.hoi(m):
                self.assertEqual((hoi[0].partition(":")[0], m["duoc_ghi"]), ("CH14", False))
                m, n = self.tra(lo, hoi[0], 1000), n + 1
            return n, {s["shop"]: s["gmv"]["so"] for s in m["theo_shop"]}
        lo = self.nap_bang(bang("Shop A", NGAY), tren=("Đơn vị: nghìn RM;;;;",))
        self.assertEqual(tra_het(lo), (2, {"S1": 330_000_000}))
        self.ghi(lo)
        lo = self.nap_bang([*bang("Shop A", self.N2), ["Chị Hoa xem lại với kho", None, None, None, None]], cuoi=5, ten="b.csv", nho=True, tren=("Số bán tháng 12;;;;",))
        self.assertEqual(tra_het(lo), (2, {"S1": 330_000_000}))

    def test_don_vi_mot_shop(self):
        hai = lambda n: [*bang("Shop A", n), *bang("Shop B", n)]
        lo = self.nap_bang(hai(NGAY))
        self.ap(lo, self.go_y(lo, "Shop A theo nghìn", [doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}], phan="p1"))
        self.ghi(lo)
        self.assertEqual(self.sau(bang("Shop A", self.N2))[:2], ([], {"S1": 330_000_000}))
        self.assertEqual({i[:4] for i in self.sau(hai(self.N2))[0]}, {"CH14"}, "02 shop khác đơn vị: hỏi, không tự nhân cả cột")

    def test_don_vi_vai_hang_thi_khong_nho(self):
        lo = self.nap_bang(bang("Shop A", NGAY, (1000, 1100, 1.2)))
        self.ap(lo, self.go_y(lo, "hàng 4 theo nghìn", [doc_(he_so=1000) | {"cho": hang(4)}], phan="p1"))
        self.ghi(lo)
        self.assertEqual(self.sau(bang("Shop A", self.N2))[:2], ([], {"S1": 330_000}))

    def test_dong_duoi_bang_la_shop_nam_giua_bang_tep_sau(self):
        """Tệp trước có 01 dòng Shop B nằm dưới bảng; tệp sau Shop B ở giữa bảng: không cắt bảng ở dòng đó, chỉ hỏi dòng cuối (QA 106)."""
        lo = self.nap_bang([*bang("Shop A", NGAY[:2]), *bang("Shop B", NGAY[2:])], cuoi=3, nho=True)
        self.tra(lo, self.hoi(self.xem(lo))[0], "ghi")
        self.ghi(lo)
        a, b = bang("Shop A", self.N2), bang("Shop B", self.N2)
        lo = self.nap_bang([a[0], b[0], *a[1:]], cuoi=4, nho=True, ten="b.csv")
        q, = (q for q in self.xem(lo)["cau"] if not q["traloi"])
        self.assertEqual((q["ma"], q["so_dong"]), ("CH7", 1))
        m = self.tra(lo, q["id"], "ghi")
        self.assertEqual((self.hoi(m), {s["shop"]: s["gmv"]["so"] for s in m["theo_shop"]}), ([], {"S1": 330_000, "S2": 100_000}))

    def test_nhu_hang_tren_kem_don_vi(self):
        """107: "như hàng trên" và "theo nghìn" cùng nhớ: câu đơn vị đứng trước không làm quên câu điền ô trống."""
        trong = lambda n: [*bang("Shop A", n)[:2], [n[2], None, 1200, 5, 5]]
        lo = self.nap_bang(trong(NGAY))
        self.ap(lo, self.go_y(lo, "hàng 4 như hàng trên, số ghi theo nghìn", [x("dien_trong", hang(4), truong="shop", theo_tren=True), doc_(he_so=1000)], ma="CH6"))
        self.ghi(lo)
        self.assertEqual(self.sau(trong(self.N2))[:2], ([], {"S1": 330_000_000}))

    def test_cot_khong_dung_ai_doc_lai(self):
        """110: cột đã nói không dùng, tệp sau AI đọc lại từ đầu vẫn khai là số: vẫn không dùng, màn nêu tên cột."""
        la = lambda n: [*bang("Shop A", n), ["Chị Hoa xem lại với kho", None, None, None, None]]
        for goc, k in (("gõ", {}), ("bấm nút", {"e": "Tiền X (RM)", "truong_e": "?"})):
            with self.subTest(goc):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(bang("Shop A", NGAY), **k)
                if k:
                    self.tra(lo, self.hoi(self.xem(lo))[0], "khong_dung")
                else:
                    self.ap(lo, self.go_y(lo, "cột E không dùng", [x("nghia_cot", cot="E", truong="khong_dung")], phan="p1"))
                self.ghi(lo)
                hoi, so, m = self.sau(la(self.N2), cuoi=4, **k | {"truong_e": "giatri_hoan"})
                self.assertEqual((hoi, so, m["theo_shop"][0]["huyhoan"], [b["them"]["cot"] for b in m["bao"] if b["ma"] == "cot_bo"]), ([], {"S1": 330_000}, None, [["E"]]))

    def test_tep_them_cot_thi_hoi_don_vi(self):
        """110: tệp sau thêm 01 cột nên khác bố cục: cột tiền cùng tên từng phải nhân thì hỏi đơn vị, không lặng lẽ ghi; lần trước không nhân thì không hỏi."""
        for go, mong in (("số ghi theo nghìn", ({"CH14"}, False)), (None, (set(), True))):
            with self.subTest(go):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(bang("Shop A", NGAY))
                if go:
                    self.ap(lo, self.go_y(lo, go, [doc_(he_so=1000)], phan="p1"))
                self.ghi(lo)
                hoi, _, m = self.sau([[*h, 1] for h in bang("Shop A", self.N2)], them=[("Hủy (RM)", "giatri_huy")])
                self.assertEqual(({i.partition(":")[0] for i in hoi}, m["duoc_ghi"]), mong)
                self.assertEqual({q["dulieu"]["ten_shop"] for q in m["cau"] if q["ma"] == "CH14"}, {"Shop A"} if go else set())

    def test_nhu_hang_tren(self):
        trong = lambda n: [*bang("Shop A", n)[:2], [n[2], None, 1200, 5, 5]]
        lo = self.nap_bang(trong(NGAY))
        self.ap(lo, self.go_y(lo, "hàng 4 như hàng trên", [x("dien_trong", hang(4), truong="shop", theo_tren=True)], ma="CH6"))
        self.ghi(lo)
        self.assertEqual(self.sau(trong(self.N2))[:2], ([], {"S1": 330_000}))

    def test_ten_shop_kem_de_cho(self):
        lo = self.nap_bang(bang("Tiệm X", NGAY))
        m = self.ap(lo, self.go_y(lo, "là Shop A, ngày 16/12 để chờ", [x("shop", shop="Shop A"), x("de_cho", khoang(NGAY[2]))], ma="CH8"))
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual(self.sau(bang("Tiệm X", self.N2))[:2], ([], {"S1": 330_000}))


if __name__ == "__main__":
    unittest.main()
