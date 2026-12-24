"""TD-c (QĐ915, QĐ917, QĐ35): tính thử câu gõ tự do. AI giả, số bịa, tên giả, 0 mạng.

Chốt: tính thử không đổi câu trả lời đang có; dòng câu gõ chưa nói tới thì câu còn hỏi đúng các dòng đó; câu gõ sau thắng câu gõ trước ở cùng 01 dòng;
nút bấm sau câu gõ chỉ áp cho phần còn lại; số người nạp gõ đứng trên số của tệp."""
import json
from unittest import mock

from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from kiemthu.ban0129.test_t129b2_xemso import HOM_NAY, SHOP_DU
from kiemthu.ban0129.test_t129h3_chepso import COT, NenChep, TD, khoi
from maychu.dulieu import muigio
from maychu.hethong import doctep, tinhthu, xemso
from maychu.hethong.mohinh import tudo, tudogop


def x(ma, _cho=None, **k):
    return {"ma": ma, "cho": _cho or {}, **k}


def ngay(a, b=None):
    return {"tu": f"2026-12-{a:02d}", "den": f"2026-12-{b or a:02d}"}


def hang(a, b=None):
    return {"hang": [[a, b or a]]}


class NenThu(NenChep):
    """`mo` = mở tệp giả; `go` = gõ 01 câu, trả kết quả tính thử; `nhan` = bấm "Đúng, áp dụng"."""

    def mo(self, hang_, *ds_khoi, shop=SHOP_DU, **ct):
        self.shop, self.tl = shop, {}
        self.b = self.bang(("T", hang_))
        self.chep(self.b, *(ds_khoi or (khoi(),)), **ct)
        self.r = self.tinh({})
        return self.man()

    def tinh(self, tl):
        r = xemso.tinh(self.b, self.ct, self.bi, self.shop, HOM_NAY, None, json.loads(json.dumps(tl)))
        return json.loads(json.dumps({k: r[k] for k in ("goi", "goi_thu", "traloi", "xong")})) | {"so": r["so"]}

    def xem(self, r):
        return xemso._Xem(r["goi"], self.shop, xemso.tra_loi_may(None, r["traloi"]), HOM_NAY, "so.xlsx", "xlsx")

    def man(self, r=None):
        r = r or self.r
        return xemso.xem(r["goi"], self.shop, xemso.tra_loi_may(None, r["traloi"]), HOM_NAY, "so.xlsx", "xlsx", thu=r["goi_thu"])

    def cau_mo(self, ma):
        return next(q for q in self.xem(self.r).kq["cau"] if q["ma"] == ma)

    def go(self, ma, goc, *tt):
        truoc = self.xem(self.r)
        q = next(q for q in truoc.kq["cau"] if q["ma"] == ma)
        pv = tinhthu.pham_vi(truoc, q, {})
        cum = tudo.tach_cum(goc, [s["ten"] for s in self.shop] + pv["phan"])
        ds, loi = tudo.doc(json.dumps({"thaotac": list(tt)}, ensure_ascii=False), cum, pv)
        self.assertEqual(loi, [])
        giu = json.dumps(self.r["traloi"], sort_keys=True)
        ra = tinhthu.thu(self.tinh, self.xem, q, truoc, self.r["traloi"], {}, goc, ds, cum, f"g{len(giu)}")
        self.assertEqual(json.dumps(self.r["traloi"], sort_keys=True), giu, "tính thử không được đổi câu trả lời đang có")
        return ra

    def nhan(self, ra):
        self.assertIsNone(ra["hoi"])
        self.r = ra["kq"]
        return self.man()

    def bam(self, ma, chon, them=None):
        q = next(q for q in self.man()["cau"] if q["ma"] == ma)
        y = xemso.kiem_chon(q, chon, them)
        self.assertIsNotNone(y)
        cu = self.r["traloi"].get(q["id"]) or {}
        self.r = self.tinh(self.r["traloi"] | {q["id"]: {k: cu[k] for k in ("td", "dau0") if k in cu} | y | {"dau": q["dau"]}})
        return self.man()

    def nhom(self, ra):
        return [(y["ghi_vao"], y["ten"], y["tu"], y["den"], y["so_dong"]) for y in ra["thu"]]

    def so(self, man, f="gmv"):
        return {y["ten"]: (y["so_dong"], y[f]["so"]) for y in man["theo_shop"]}


def ngay_la(n=19, ten="Tiệm X"):
    """`n` ngày của 01 tên shop chưa khai; ngày d ở hàng d + 1, GMV = d."""
    return [TD, *([f"2026-12-{d:02d}", ten, d, 1] for d in range(1, n + 1))]


class KiemTenShop(NenThu):
    def test_td01_chia_theo_ngay(self):
        self.mo(ngay_la())
        ra = self.go("CH8", "tới ngày 10 là Shop A, từ ngày 11 là Shop B", x("shop", ngay(1, 10), shop="Shop A"), x("shop", ngay(11, 19), shop="Shop B"))
        self.assertEqual(self.nhom(ra), [("chiso_shop", "Shop A", "2026-12-01", "2026-12-10", 10), ("chiso_shop", "Shop B", "2026-12-11", "2026-12-19", 9)])
        self.assertEqual((ra["tong"]["so_dong"], ra["con_lai"]), (19, 0))
        self.assertEqual(next(y["so"] for y in ra["tong"]["tien"] if y["truong"] == "gmv"), 19000)
        m = self.nhan(ra)
        self.assertEqual((m["cau"], self.so(m)), ([], {"Shop A": (10, 5500), "Shop B": (9, 13500)}))

    def test_td02_con_lai_roi_go_tiep(self):
        self.mo(ngay_la())
        ra = self.go("CH8", "tới ngày 10 là Shop A", x("shop", ngay(1, 10), shop="Shop A"))
        self.assertEqual((ra["con_lai"], ra["tong"]["so_dong"], self.nhom(ra)), (9, 10, [("chiso_shop", "Shop A", "2026-12-01", "2026-12-10", 10)]))
        m = self.nhan(ra)
        self.assertEqual([(q["ma"], q["so_dong"]) for q in m["cau"]], [("CH8", 9)])
        self.assertFalse(m["duoc_ghi"])
        ra = self.go("CH8", "còn lại là Shop B", x("shop", {"con_lai": True}, shop="Shop B"))
        self.assertEqual((ra["con_lai"], ra["tong"]["so_dong"]), (0, 19), "thu, tong tính cho mọi câu đã nhận")
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (10, 5500), "Shop B": (9, 13500)})

    def test_td03_ngay_thuoc_hai_shop_thi_hoi(self):
        self.mo(ngay_la())
        ra = self.go("CH8", "ngày 1 tới 10 là Shop A, 10 tới 19 là Shop B", x("shop", ngay(1, 10), shop="Shop A"), x("shop", ngay(10, 19), shop="Shop B"))
        self.assertEqual(ra["hoi"]["ma"], "ngay")
        self.assertNotIn("traloi", ra)

    def test_bam_nut_cho_phan_con_lai_khong_de_phan_da_go(self):
        self.mo(ngay_la())
        self.nhan(self.go("CH8", "tới ngày 10 là Shop A", x("shop", ngay(1, 10), shop="Shop A")))
        m = self.bam("CH8", "S2")
        self.assertEqual((m["cau"], self.so(m)), ([], {"Shop A": (10, 5500), "Shop B": (9, 13500)}))

    def test_chon_nut_trong_cau_go(self):
        self.mo(ngay_la())
        ra = self.go("CH8", "tới ngày 10 là Shop A, còn lại để chờ", x("shop", ngay(1, 10), shop="Shop A"), {"ma": "chon", "chon": "de_cho"})
        self.assertEqual(self.nhom(ra), [("chiso_shop", "Shop A", "2026-12-01", "2026-12-10", 10), ("de_cho", None, "2026-12-11", "2026-12-19", 9)])
        m = self.nhan(ra)
        self.assertEqual((m["cau"], self.so(m)), ([], {"Shop A": (10, 5500)}))

    def test_cau_sau_thang(self):
        self.mo(ngay_la())
        self.nhan(self.go("CH8", "tới ngày 10 là Shop A", x("shop", ngay(1, 10), shop="Shop A")))
        i, t = next(iter(self.r["traloi"].items()))
        td = [*t["td"], {"id": "g9", "stt": 9, "ap": [{"dong": tudogop.gon([("T", 11, None)]), "viec": {"shop": ["S2", "Shop B"]}}], "tl": {}}]
        self.r = self.tinh({i: t | {"td": td}})
        x_ = self.xem(self.r)
        self.assertEqual({d["hang"]: d["shop_ma"] for _, d in x_.nhan}[11], "S2")

    def test_de_cho_dong_khac_ghi_duoc(self):
        self.mo(ngay_la(3))
        ra = self.go("CH8", "ngày 1 là Shop A, còn lại chưa rõ, để chờ", x("shop", ngay(1), shop="Shop A"), x("de_cho", {"con_lai": True}))
        m = self.nhan(ra)
        self.assertEqual((m["cau"], m["duoc_ghi"], self.so(m)), ([], True, {"Shop A": (1, 100)}))
        self.assertEqual(next(b["so"] for b in m["bao"] if b["ma"] == "cho"), 2)

    def test_bo_hang(self):
        self.mo(ngay_la(3))
        ra = self.go("CH8", "ngày 3 bỏ, còn lại Shop A", x("hang", ngay(3), lay=False), x("shop", ngay(1, 2), shop="Shop A"))
        self.assertEqual(self.nhom(ra), [("chiso_shop", "Shop A", "2026-12-01", "2026-12-02", 2), ("bo", None, "2026-12-03", "2026-12-03", 1)])
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (2, 300)})

    def test_dau_thu_doi_theo_so(self):
        self.mo(ngay_la(3))
        a, b, c = (self.go("CH8", "là Shop A", x("shop", shop="Shop A")), self.go("CH8", "là Shop A", x("shop", shop="Shop A")), self.go("CH8", "là Shop B", x("shop", shop="Shop B")))
        self.assertEqual(a["dau_thu"], b["dau_thu"])
        self.assertNotEqual(a["dau_thu"], c["dau_thu"])

    def test_dong_khac_khong_doi(self):
        self.mo([*ngay_la(3), ["2026-12-01", "Shop B", 7, 1]])
        self.assertEqual(self.so(self.nhan(self.go("CH8", "là Shop A", x("shop", shop="Shop A")))), {"Shop A": (3, 600), "Shop B": (1, 700)})


class KiemO(NenThu):
    def test_dien_o_trong(self):
        self.mo([TD, ["2026-12-01", "Shop A", 5, 1], ["2026-12-02", None, 6, 1], ["2026-12-03", None, 7, 1]])
        ra = self.go("CH6", "hàng 3 là Shop B, hàng 4 như hàng trên", x("dien_trong", hang(3), truong="shop", shop="Shop B"), x("dien_trong", hang(4), truong="shop", theo_tren=True))
        self.assertEqual(ra["con_lai"], 0)
        self.assertEqual(ra["tong"]["so_dong"], 2)
        self.assertEqual(sum(n for n, _ in self.so(self.nhan(ra)).values()), 3)

    def test_dien_ngay(self):
        self.mo([TD, ["2026-12-01", "Shop A", 5, 1], [None, "Shop A", 6, 1]])
        ra = self.go("CH6", "ô trống là ngày 05/12", x("dien_trong", truong="ngay", ngay="2026-12-05"))
        self.assertEqual(self.nhom(ra), [("chiso_shop", "Shop A", "2026-12-05", "2026-12-05", 1)])
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (2, 1100)})

    def test_go_so_vao_o_loi(self):
        self.mo([TD, ["2026-12-01", "Shop A", 5, 1], ["2026-12-02", "Shop A", "x12?", 2]])
        ra = self.go("CH12", "GMV hàng 3 là 900 RM", x("so", hang(3), truong="gmv", cum="s2"))
        self.assertEqual(ra["so_doi"], [{"trang": "T", "hang": 3, "cot": "C", "shop": "S1", "ten": "Shop A", "ngay": "2026-12-02", "truong": "gmv", "cu": None, "moi": {"tien": "MYR", "so": 90000}, "chu": "x12?"}])
        self.assertEqual((ra["con_lai"], self.so(self.nhan(ra))), (0, {"Shop A": (2, 90500)}))

    def test_so_khac_loai_tien_thi_hoi(self):
        """Dòng chưa rõ loại tiền, câu gõ ghi VND; dòng đó còn ô tiền khác, ra MYR thì không áp, hỏi lại số."""
        self.mo([["Ngày", "Shop", "GMV", "Số đơn", "Hủy"], ["2026-12-01", "Shop A", 9, 1, 3], ["2026-12-02", "Shop A", 5, 2, 3]], khoi(cot=[*COT, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}]))
        ra = self.go("CH3", "GMV hàng 2 là 614.250 VND, còn lại MYR", x("so", hang(2), truong="gmv", cum="s2"), {"ma": "chon", "chon": "MYR"})
        self.assertEqual((ra["hoi"]["ma"], "traloi" in ra), ("so", False))
        ra = self.go("CH3", "GMV hàng 2 là 900 RM, còn lại MYR", x("so", hang(2), truong="gmv", cum="s2"), {"ma": "chon", "chon": "MYR"})
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (2, 90500)})

    def test_so_khac_loai_tien_bam_nut_sau(self):
        """Câu gõ chỉ có số; loại tiền chọn sau bằng nút: số đã gõ khác loại tiền thì dòng bị giữ lại, không ghi."""
        self.mo([["Ngày", "Shop", "GMV", "Số đơn", "Hủy"], ["2026-12-01", "Shop A", 9, 1, 3], ["2026-12-02", "Shop A", 5, 2, 3]], khoi(cot=[*COT, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}]))
        self.nhan(self.go("CH3", "GMV hàng 2 là 614.250 VND", x("so", hang(2), truong="gmv", cum="s2")))
        m = self.bam("CH3", "MYR")
        self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"]], [("CH12::tien_khac", 1)])
        self.assertFalse(m["duoc_ghi"])

    def test_lay_hang_bi_bo(self):
        self.mo([TD, ["2026-12-01", "Shop A", 5, 1], ["x", "Shop A", 6, 1], ["2026-12-03", "Shop A", 7, 1]], khoi(bo_hang=[{"cot": "A", "phep": "bang", "gia_tri": ["x"]}]))
        q = self.cau_mo("CH7")
        ra = self.go("CH7", "hàng 3 bỏ", x("hang", hang(3), lay=False))
        self.assertEqual((q["so_dong"], ra["con_lai"], self.nhom(ra)), (1, 0, [("bo", None, None, None, 1)]))
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (2, 1200)})


class KiemQuangCao(NenThu):
    def tep_qc(self):
        cot = [*COT, *({"cot": c, "truong": f, "kieu": "tien"} for c, f in zip("EFG", ("qc_gmvmax", "qc_gmvmax", "qc_cads")))]
        self.mo([[*TD, "Tổng quảng cáo", "GMV Max", "C Ads"], ["2026-12-15", "Shop A", 100, 1, 10, 6, 4], ["2026-12-16", "Shop A", 100, 1, 14, 7, 5], ["2026-12-17", "Shop A", 100, 1, 9, 5, 4]], khoi(cot=cot))
        return next(q["ma"] for q in self.man()["cau"])

    def test_td17_lay_tong_cac_loai(self):
        ma = self.tep_qc()
        ra = self.go(ma, "lấy tổng các loại", x("lay_tong_loai"))
        self.assertEqual(ra["con_lai"], 0)
        self.assertEqual(self.so(self.nhan(ra), "quangcao"), {"Shop A": (3, 3100)}, "10 + 12 + 9, không cộng cột tổng")

    def test_td16_lay_cot_tong(self):
        ma = self.tep_qc()
        ra = self.go(ma, "lấy cột tổng", x("lay_cot_tong"))
        self.assertEqual(ra["con_lai"], 0)
        self.assertEqual(self.so(self.nhan(ra), "quangcao"), {"Shop A": (3, 3300)})


class KiemTrung(NenThu):
    def tep_trung(self):
        return self.mo([TD, ["2026-12-01", "Shop A", 60, 1], ["2026-12-01", "Shop A", 40, 1], ["2026-12-02", "Shop A", 5, 1], ["2026-12-02", "Shop A", 6, 1]])

    def test_bo_dung_hang(self):
        self.tep_trung()
        self.assertEqual(self.cau_mo("CH16")["so_dong"], 4)
        ra = self.go("CH16", "bỏ hàng 3", x("hang", hang(3), lay=False))
        self.assertEqual((ra["con_lai"], ra["tong"]["so_dong"]), (2, 2))
        self.nhan(ra)
        ra = self.go("CH16", "bỏ hàng 5", x("hang", hang(5), lay=False))
        self.assertEqual((ra["con_lai"], ra["tong"]["so_dong"]), (0, 4))
        self.assertEqual(self.so(self.nhan(ra)), {"Shop A": (2, 6500)})

    def test_go_so_thay_trong_nhom_cong(self):
        self.tep_trung()
        ra = self.go("CH16", "số GMV hàng 3 là 50 RM, còn lại cộng lại", x("so", hang(3), truong="gmv", cum="s2"), {"ma": "chon", "chon": "cong"})
        m = self.nhan(ra)
        self.assertEqual((m["cau"], self.so(m)), ([], {"Shop A": (4, 12100)}), "60 + 50, 5 + 6")


class KiemCachDoc(NenThu):
    def test_loai_tien(self):
        self.mo([["Ngày", "Shop", "GMV", "Số đơn"], ["2026-12-01", "Shop A", 5, 1], ["2026-12-02", "Shop A", 6, 1]])
        ra = self.go("CH3", "tiền MYR", x("cach_doc", tien="MYR"))
        self.assertEqual((ra["con_lai"], self.so(self.nhan(ra))), (0, {"Shop A": (2, 1100)}))

    def test_phan_khong_phai_so_lieu(self):
        self.mo(ngay_la(3))
        ra = self.go("CH8", "trang này chỉ là bảng tổng hợp, để đối chiếu", x("phan_la", loai="doi_chieu"))
        self.assertEqual(self.nhom(ra), [("doichieu", None, None, None, 3)])
        self.assertEqual(self.nhan(ra)["cau"], [])

    def test_khong_doi_gi_thi_hoi(self):
        self.mo(ngay_la(3))
        self.assertEqual(self.go("CH8", "đọc kiểu Mỹ", x("cach_doc", kieu_so="my"))["hoi"]["ma"], "cot")


class KiemGop(NenThu):
    def test_gon_mo(self):
        ds = [("T", 2, None), ("T", 3, None), ("T", 5, None), ("U", 3, 1), ("U", 4, 1)]
        self.assertEqual(tudogop.gon(ds), [["T", None, [[2, 3], [5, 5]]], ["U", 1, [[3, 4]]]])
        self.assertEqual(sorted(tudogop.mo(tudogop.gon(ds)), key=str), sorted(ds, key=str))

    def test_gop(self):
        y = lambda stt, r, **v: {"stt": stt, "ap": [{"dong": [["T", None, [[r, r]]]], "viec": {k.replace("__", ":"): w for k, w in v.items()}}]}
        k = ("T", 2, None)
        self.assertEqual(tudogop.gop([y(2, 2, shop=["S2", "B"]), y(1, 2, shop=["S1", "A"], ngay="2026-12-01")]), {k: {"shop": ["S2", "B"], "ngay": "2026-12-01"}})
        self.assertEqual(tudogop.gop([y(1, 2, shop=["S1", "A"]), y(2, 2, cho="CH8")]), {k: {"shop": ["S1", "A"], "cho": "CH8"}}, "để chờ là dấu thêm, shop đã nói còn nguyên")
        self.assertEqual(tudogop.gop([y(1, 2, lay=False), y(2, 2, shop=["S1", "A"])]), {k: {"shop": ["S1", "A"]}})
        self.assertEqual(tudogop.gop([y(1, 2, so__gmv=["5", None, None, None]), y(2, 2, so__gmv=None)]), {("T", 2, None): {"tep": ["gmv"]}})          # nhớ là đã gõ "lấy số trong tệp" (QĐ1003)


class KiemKyDai(NenThu):
    HOI_MOT_NGAY = True

    def test_ngay_la_ca_thang(self):
        """Ngày 01 đầu mỗi tháng: câu gõ nói rõ là số cả tháng."""
        self.mo([TD, ["2026-10-01", "Shop A", 500, 10], ["2026-11-01", "Shop A", 600, 12]])
        self.assertEqual([q["ma"] for q in self.man()["cau"]], ["CH5"])
        ra = self.go("CH5", "đây là số cả tháng", x("cach_doc", ky_dai="thang"))
        self.assertEqual((ra["con_lai"], self.nhom(ra)), (0, [("chiso_shop", "Shop A", "2026-10-01", "2026-11-30", 2)]))
        self.assertEqual({d["gt"]["ngay"][0] for _, d in self.xem(ra["kq"]).nhan}, {"2026-10", "2026-11"})


class KiemHangNgoai(NenThu):
    def test_chi_lay_mot_phan_hang_bi_bo(self):
        """Câu hàng bị bỏ có nhiều hàng, câu gõ chỉ nói 01 hàng là số liệu: hàng kia vẫn hỏi."""
        self.mo([TD, ["2026-12-15", "Shop A", 5, 1], ["2026-12-16", "Shop A", 6, 1], ["2026-12-17", "Shop A", 7, 1]], khoi(bo_hang=[{"cot": "C", "phep": "bang", "gia_tri": ["6", "7"]}]))
        self.assertEqual(self.cau_mo("CH7")["so_dong"], 2)
        ra = self.go("CH7", "hàng 3 là số liệu", x("hang", hang(3), lay=True))
        self.assertEqual((ra["con_lai"], self.nhom(ra)), (1, [("chiso_shop", "Shop A", "2026-12-16", "2026-12-16", 1)]))
        m = self.nhan(ra)
        self.assertEqual([(q["ma"], q["dulieu"]["hang"]) for q in m["cau"]], [("CH7", [4])])
        m = self.bam("CH7", "bo")
        self.assertEqual((m["cau"], self.so(m)), ([], {"Shop A": (2, 1100)}))


class KiemBangNgang(NenThu):
    def test_mot_hang_hai_shop(self):
        """02 shop nằm ngang, 01 hàng là 02 dòng số: câu gõ về 01 tên shop không đụng dòng của shop bên cạnh."""
        k = khoi(dau=3, td=2, cot=[COT[0]], nhom_lap={"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}],
                                                      "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]})
        self.mo([[None, "Tiệm X", None, "Tiệm Y", None], ["Ngày", "GMV (RM)", "Đơn", "GMV (RM)", "Đơn"], ["2026-12-15", 10, 1, 40, 4], ["2026-12-16", 20, 2, 50, 5]], k)
        q = next(q for q in self.man()["cau"] if "Tiệm X" in json.dumps(q, ensure_ascii=False))
        self.assertEqual((q["ma"], q["so_dong"]), ("CH8", 2))
        ra = self.go("CH8", "ngày 15 là Shop A, ngày 16 là Shop B", x("shop", ngay(15), shop="Shop A"), x("shop", ngay(16), shop="Shop B"))
        self.assertEqual((ra["con_lai"], ra["tong"]["so_dong"]), (0, 2))
        m = self.nhan(ra)
        self.assertEqual([(q["ma"], q["so_dong"]) for q in m["cau"]], [("CH8", 2)], "Tiệm Y vẫn hỏi riêng")
        self.nhan(self.go("CH8", "ngày 15 là Shop B, ngày 16 là Shop A", x("shop", ngay(15), shop="Shop B"), x("shop", ngay(16), shop="Shop A")))
        d = {(d["gt"]["ngay"][0], d["shop_ma"], d["gt"]["gmv"][0]) for _, d in self.xem(self.r).nhan}
        self.assertEqual({(a, b, int(c)) for a, b, c in d}, {("2026-12-15", "S1", 10), ("2026-12-16", "S2", 20), ("2026-12-15", "S2", 40), ("2026-12-16", "S1", 50)})


class KiemDuongThat(c1g.NenGhi):
    """Tệp giả đi đúng đường đọc, lưu, ghi của phần mềm; câu gõ lưu như khi người nạp bấm "Đúng, áp dụng"."""

    def go(self, lo, ma, goc, *tt, id_="g1"):
        """Tính thử 01 câu gõ rồi lưu câu trả lời → số dòng còn phải hỏi."""
        with mock.patch.object(doctep, "_lo", wraps=doctep._lo) as m:
            self.xem(lo)
        p = m.call_args.args[1]            # người đang đăng nhập
        shop, viec = doctep._shop(self.dl), doctep._doc_viec(lo, self.dl)
        kq = json.loads(viec[1])
        ds, nay = doctep._shop_lo(shop, kq), muigio.hom_nay(self.dl)
        xem = lambda r: xemso._Xem(r["goi"], ds, xemso.tra_loi_may(kq.get("tra_loi"), r["traloi"]), nay, "so.csv", "csv")
        truoc = xem(kq)
        q = next(q for q in truoc.kq["cau"] if q["ma"] == ma)
        pv = tinhthu.pham_vi(truoc, q, {})
        cum = tudo.tach_cum(goc, [s["ten"] for s in shop] + pv["phan"])
        thaotac, loi = tudo.doc(json.dumps({"thaotac": list(tt)}, ensure_ascii=False), cum, pv)
        self.assertEqual(loi, [])
        ra = tinhthu.thu(lambda tl: doctep.tinh_tu_tep(lo, kq, tl, shop, p, self.dl), xem, q, truoc, kq["traloi"], {}, goc, thaotac, cum, id_)
        self.assertIsNone(ra["hoi"])
        r = ra["kq"]
        self.assertTrue(doctep._luu_lai(viec[2], {"goi": r["goi"], "goi_thu": r["goi_thu"]} | doctep._phan_luu(r, kq, shop), kq.get("lan", 0), self.dl))
        return ra["con_lai"]

    def cau(self, x, ma):
        return next(q for q in x["cau"] if q["ma"] == ma)

    def test_chia_theo_ngay_roi_ghi(self):
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1), (3, "Tiệm X", 30, 1))
        self.assertEqual(self.go(lo, "CH8", "ngày 1 là Shop A, ngày 2 là Shop B", x("shop", ngay(1), shop="Shop A"), x("shop", ngay(2), shop="Shop B")), 1)
        m = self.xem(lo)
        q = self.cau(m, "CH8")
        self.assertEqual((q["so_dong"], q["con_lai"], q["traloi"], m["duoc_ghi"]), (3, 1, {"chon": "tudo", "them": {"tudo": ["g1"]}, "boi": "nguoi"}, False))
        self.assertEqual(self.go(lo, "CH8", "ngày 3 là Shop B", x("shop", ngay(3), shop="Shop B"), id_="g2"), 0)
        m = self.xem(lo)
        q = self.cau(m, "CH8")
        self.assertEqual((q["so_dong"], q["con_lai"], q["traloi"]["them"], m["duoc_ghi"]), (3, 0, {"tudo": ["g1", "g2"]}, True))
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 1, "gmv"): 1000, ("S2", 2, "gmv"): 2000, ("S2", 3, "gmv"): 3000})

    def test_bam_nut_cho_phan_con_lai(self):
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1), (3, "Tiệm X", 30, 1))
        self.go(lo, "CH8", "ngày 1 là Shop A", x("shop", ngay(1), shop="Shop A"))
        m = self.tra(lo, self.cau(self.xem(lo), "CH8")["id"], "S2")
        q = self.cau(m, "CH8")
        self.assertEqual((q["con_lai"], q["traloi"]["chon"], q["traloi"]["them"], m["duoc_ghi"]), (0, "S2", {"tudo": ["g1"]}, True))
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 1, "gmv"): 1000, ("S2", 2, "gmv"): 2000, ("S2", 3, "gmv"): 3000})

    def test_doi_xoa_het_cau_go(self):
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1))
        self.go(lo, "CH8", "đều là Shop A", x("shop", ngay(1, 2), shop="Shop A"))
        ma = self.cau(self.xem(lo), "CH8")["id"]
        q = self.cau(self.tra(lo, ma, None), "CH8")
        self.assertEqual((q["traloi"], q["con_lai"], q["so_dong"]), (None, 2, 2))
        self.go(lo, "CH8", "đều là Shop A", x("shop", ngay(1, 2), shop="Shop A"))
        q = self.cau(self.tra(lo, ma, "S2"), "CH8")
        self.assertEqual(q["traloi"], {"chon": "S2", "them": None, "boi": "nguoi"}, "câu đã trả lời đủ mà bấm nút khác thì nút thay cả câu")
