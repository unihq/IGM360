"""TD-a (QĐ915, QĐ917, QĐ35): câu gõ tự do ra thao tác trong danh sách đóng, máy kiểm rồi mới nhận. Số bịa, tên giả, không gọi AI.

Chốt: AI không trả chữ số; điều chưa chắc thì hỏi lại đúng 01 mã, không đoán; câu gõ chưa rõ thì chưa thao tác nào được áp."""
import json
import random
import unittest
from decimal import Decimal

from maychu.hethong.mohinh import docchu, docgia, tudo

SHOP = [{"ma": "s1", "ten": "Shop A"}, {"ma": "s2", "ten": "Shop B"}, {"ma": "s3", "ten": "Shop 2"}, {"ma": "s4", "ten": "HoaMai"}, {"ma": "s5", "ten": "HoaMai88"}]
COT = {"A": "Ngày", "B": "Shop", "C": "GMV", "D": "Số đơn", "E": "Hủy", "F": "Tổng QC", "G": "GMV Max"}
TRUONG = {"A": "ngay", "B": "shop", "C": "gmv", "D": "so_don", "E": "don_huy", "F": "qc_chung", "G": "qc_gmvmax"}


def dong(r, ngay, ten="Tiệm X", trang="T", hoi=True, **k):
    return {"trang": trang, "hang": r, "nhom": None, "ten": ten, "ngay": ngay, "tien": "MYR", "hoi": hoi, "sua_tay": []} | k


def pv(ds=None, chon=("s1", "s2", "de_cho", "nam_khac"), trang=("T",), **k):
    ds = [dong(r, f"2026-12-{r - 1:02d}") for r in range(2, 21)] if ds is None else ds
    t = {x: {"khuon": "chiso_shop_ngay", "hang": list(range(1, 31)), "cot": COT, "truong": TRUONG, "he_so": {}} for x in {*trang, *(d["trang"] for d in ds)}}
    return {"chon": chon and list(chon), "phan": list(trang), "dong": ds, "trang": t, "shop": SHOP, "bi_danh": {"[mã che 1]": "Tiệm X"}} | k


def chay(goc, *tt, p=None):
    p = p or pv()
    cum = tudo.tach_cum(goc, [s["ten"] for s in SHOP] + list(p["trang"]))
    ds, loi = tudo.doc(json.dumps({"thaotac": list(tt)}, ensure_ascii=False), cum, p)
    if loi:
        return loi
    return tudo.kiem(ds, goc, cum, p)


def x(ma, _cho=None, **k):
    return {"ma": ma, "cho": _cho or {}, **k}


def ngay(d):
    return {"tu": f"2026-12-{d:02d}", "den": f"2026-12-{d:02d}"}


class KiemCum(unittest.TestCase):
    def cum(self, goc, ten=("Shop 2", "Tháng 12", "HoaMai88")):
        return [(c["chu"], c["vai"]) for c in tudo.tach_cum(goc, ten)]

    def test_tron_cum_khong_cat(self):
        for goc, ra in (("gmv là 1.250", ["1.250"]), ("gmv 12tr", ["12tr"]), ("gmv 1,5 triệu", ["1,5 triệu"]), ("gmv 1 250 000", ["1 250 000"]), ("gmv RM 1.250,50", ["1.250,50"]),
                        ("gmv 900 RM", ["900 RM"]), ("hoàn -12", ["-12"]), ("gmv 12 nghin", ["12 nghin"])):
            self.assertEqual([c for c, v in self.cum(goc)], ra, goc)
            self.assertIsNone(self.cum(goc)[0][1], goc)

    def test_vai(self):
        for goc, ra in (("đơn ngày 05 của Shop A là 12", ["ngay", None]), ("hàng 12 đơn là 12", ["hang", None]), ("05/12 đơn là 3", ["ngay", None]), ("2026-12-05: 3 đơn", ["ngay", None]),
                        ("tháng 11 năm 2026 tuần 49", ["ky"] * 3), ("dòng số 5, cột 3", ["hang", "cot"]), ("hàng 20 tới 25", ["hang", "hang"]), ("ngày 5 đến hết ngày 9", ["ngay", "ngay"]),
                        ("1.250 đồng 12", [None, None]), ("ngày mùng 5", ["ngay"])):
            self.assertEqual([v for _, v in self.cum(goc)], ra, goc)

    def test_doc_duoc_hai_cach_thi_khong_la_gia_tri(self):
        for goc in ("gmv 1tr2", "gmv 1 triệu 2", "gmv 1 triệu rưỡi", "gmv 2 trăm", "đơn 20-25", "đơn 20 đến 25", "đơn 12 x 5", "đơn 12*5", "tăng 10%", "đơn 12h", "SP12", "gmv 12 M", "gmv 3 vạn"):
            self.assertEqual({v for _, v in self.cum(goc)}, {"la"}, goc)

    def test_so_trong_ten_khong_thanh_cum(self):
        self.assertEqual(self.cum("Shop 2 là 5"), [("5", None)])
        self.assertEqual(self.cum("shop  2 ở Tháng 12 là 5"), [("5", None)])
        self.assertEqual(self.cum("Shop 25 là 5")[-1], ("5", None))
        self.assertEqual(len(self.cum("Shop 25 là 5")), 2)

    def test_doc_gia(self):
        for chu, truong, tien, ra in (("1.250", "gmv", "MYR", None), ("1.250", "so_don", "MYR", 1250), ("1.250,50", "gmv", "MYR", "1250.50"), ("12tr", "gmv", "MYR", 12000000), ("1,5 triệu", "gmv", "VND", 1500000),
                                      ("1.250 triệu", "gmv", "VND", None), ("614.250", "gmv", "VND", 614250), ("12,5", "so_don", "MYR", None), ("12,5", "gmv", "VND", None), ("900 RM", "gmv", "MYR", 900),
                                      ("900 RM", "gmv", "VND", None), ("900 RM", "so_don", "MYR", None), ("-12", "gmv", "MYR", -12), ("4,8", "diem_shop", "MYR", "4.8"), ("12k", "so_don", "MYR", 12000)):
            c = tudo.tach_cum(chu)[0]
            self.assertEqual(tudo.doc_gia(c, truong, tien), None if ra is None else Decimal(ra), (chu, truong, tien))
        self.assertIsNone(tudo.doc_gia(tudo.tach_cum("900")[0], "gmv", "MYR", 1000))
        self.assertEqual(tudo.doc_gia(tudo.tach_cum("614.250 VND")[0], "gmv", None), Decimal(614250), "dòng chưa rõ loại tiền: đọc theo loại tiền đã gõ")
        self.assertIsNone(tudo.doc_gia(tudo.tach_cum("614.250")[0], "gmv", None))
        self.assertEqual(tudo.doc_gia(tudo.tach_cum("900 nghìn")[0], "gmv", "MYR", 1000), 900000)
        self.assertEqual(tudo.doc_gia(tudo.tach_cum("900")[0], "so_don", "MYR", 1), 900)


    def test_ten_tien_va_ky_hieu_dung_chung(self):
        for goc, ra in (("gmv 200$", "?"), ("gmv $200", "?"), ("gmv ¥200", "?"), ("gmv 200 đô", "USD"), ("gmv 200 đô la Mỹ", "USD"), ("gmv 200 đô Sing", "?"), ("gmv US$200", "USD"), ("gmv S$200", "SGD"),
                        ("gmv 200 ringgit", "MYR"), ("gmv 200 baht", "THB"), ("gmv 200 rupiah", "IDR"), ("gmv 200 peso", "PHP"), ("gmv 200 tệ", "CNY"), ("gmv 200 yên", "JPY"), ("gmv 200 won", "KRW"),
                        ("gmv 200 euro", "EUR"), ("gmv 200 nghìn đồng", "VND"), ("tệp 200", None), ("gmv 200 đơn", None), ("gmv 200 Wonder", None)):
            self.assertEqual([c["tien"] for c in tudo.tach_cum(goc)], [ra], goc)
        for goc, tien, ra in (("200$", "MYR", None), ("200$", None, None), ("200 đô", "MYR", None), ("200 ringgit", "MYR", 200), ("200 ringgit", "VND", None), ("200 USD", None, 200), ("200,55 USD", None, "200.55"), ("200 yên", "MYR", None)):
            self.assertEqual(tudo.doc_gia(tudo.tach_cum("gmv " + goc)[0], "gmv", tien), None if ra is None else Decimal(ra), (goc, tien))

    def test_do_la_my_khong_thanh_do_la_singapore(self):
        for khuon, ra in (("[$US$-409]#,##0", "USD"), ('"US$"#,##0', "USD"), ("[$S$-1004]#,##0", "SGD"), ('#,##0 "S$"', "SGD")):
            self.assertEqual(docchu._tien_cua_khuon(khuon), ra, khuon)
        self.assertEqual((docgia.tien_trong("GMV (US$)"), docgia.tien_trong("GMV (S$)")), ({"USD"}, {"SGD"}))

    def test_don_hang_khong_phai_so_hang(self):
        for goc, vai in (("đơn hàng 12", None), ("Đơn  hàng là 12", None), ("số đơn hàng: 12", None), ("hàng 12", "hang"), ("đơn, hàng 12", "hang"), ("đơn của hàng 12", "hang")):
            self.assertEqual([c["vai"] for c in tudo.tach_cum(goc)], [vai], goc)


class KiemKhuon(unittest.TestCase):
    def test_sai_khuon_thi_tu_choi_ca_cau(self):
        cum = tudo.tach_cum("đơn ngày 5 là 12")
        dung = x("so", ngay(5), truong="so_don", cum="s2")
        self.assertEqual(tudo.doc(json.dumps({"thaotac": [dung]}), cum, pv())[1], [])
        for sai in (dung | {"cum": "s9"}, dung | {"cum": 12}, dung | {"cum": "12"}, dung | {"gia": 12}, dung | {"truong": "doanhthu"}, {k: v for k, v in dung.items() if k != "cho"}, dung | {"ma": "cong"},
                    x("so", {"cot": "A"}, truong="so_don", cum="s2"), x("shop", {"tu": "5/12"}, shop="Shop A"), x("shop", {"ten": "Tiệm lạ"}, shop="Shop A"), x("shop", {"trang": "Lạ"}, shop="Shop A"),
                    x("shop", {"con_lai": True, "ten": "Tiệm X"}, shop="Shop A"), x("shop", {"con_lai": False}, shop="Shop A"), x("hang", {"hang": [20, 25]}, lay=False), x("hang", {"hang": [[0, 2]]}, lay=False),
                    x("hang", {}, lay="bo"), x("hang", {}), {"ma": "chon", "chon": "s9"}, {"ma": "chon", "chon": "nam_khac"}, {"ma": "chon", "chon": "s1", "cho": {}}, x("phan_la", loai="kho"),
                    x("phan_la", {"ten": "Tiệm X"}, loai="bo_qua"), x("nghia_cot", cot="E", truong="tien_thua"), x("nghia_cot", cot="e5", truong="gmv"), x("cach_doc"), x("cach_doc", he_so=10),
                    x("cach_doc", {"ten": "Tiệm X"}, kieu_so="my"), x("cach_doc", nam=26), x("dien_trong", truong="shop"), x("dien_trong", truong="shop", ngay="2026-12-05"),
                    x("dien_trong", truong="shop", shop="Shop A", theo_tren=True), x("dien_trong", truong="shop", theo_tren=False), {"ma": "hoi_lai", "hoi": "shop"}, "Shop A", x("shop", shop="[mã che 9]")):
            ds, loi = tudo.doc(json.dumps({"thaotac": [dung, sai]}, ensure_ascii=False), cum, pv())
            self.assertIsNone(ds, sai)
            self.assertEqual(len(loi), 1, sai)
            self.assertTrue(loi[0].startswith("thaotac[2]"), loi)
        for sai in ("", "không rõ", "[]", '{"thaotac": []}', '{"thaotac": [], "ghi": 1}', json.dumps({"thaotac": [dung] * 41})):
            self.assertIsNone(tudo.doc(sai, cum, pv())[0], sai[:30])

    def test_cot_ghi_canh_cho_nhu_ghi_trong_cho(self):
        """KT-0129-202: "cách đọc", "để chờ" mà AI ghi `cot` cạnh `cho` thì hiểu y như ghi trong `cho`. 02 nơi nêu 02 cột, cột lạ, thao tác không nhận cột: vẫn từ chối."""
        go = "cột E ghi đủ số, để chờ"
        for y in (x("cach_doc", he_so=1), x("de_cho"), x("de_cho", {"tu": "2026-12-05"}), x("de_cho", {"hang": [[3, 4]]}, ly="chua_co_cho")):
            trong = tudo.doc(json.dumps({"thaotac": [y | {"cho": y["cho"] | {"cot": "E"}}]}), [], pv())
            self.assertEqual(trong[1], [], y)
            self.assertEqual(trong[0][0]["cho"]["cot"], "E")
            for canh in (y | {"cot": "E"}, y | {"cot": "E", "cho": y["cho"] | {"cot": "E"}}):
                self.assertEqual(tudo.doc(json.dumps({"thaotac": [canh]}), [], pv()), trong, canh)
                self.assertEqual(chay(go, canh), chay(go, y | {"cho": y["cho"] | {"cot": "E"}}))
        for y in (x("cach_doc", {"cot": "D"}, cot="E", he_so=1), x("de_cho", {"cot": "D"}, cot="E"), x("de_cho", cot="cột cuối"), x("de_cho", cot=5), x("de_cho", cot=None), x("de_cho", {"con_lai": True}, cot="E"),
                  x("cach_doc", cot="E", tien="MYR"), {"ma": "de_cho", "cot": "E"}, {"ma": "de_cho", "cho": "E", "cot": "E"}, x("shop", cot="E", shop="Shop A"), x("hang", cot="E", lay=False)):
            self.assertIsNone(tudo.doc(json.dumps({"thaotac": [y]}), [], pv())[0], y)

    def test_cau_tra_loi_ngau_nhien_khong_lam_may_loi(self):
        r = random.Random(129)
        gt = [None, True, 0, 5, 1000, 1.5, "", "Shop A", "T", "Tiệm X", "gmv", "shop", "ngay", "2026-12-05", "2026-13-05", "s1", "s2", "E", [], {}, [[2, 5]], [[5, 2]], [2, 5], [["a", 2]], {"tu": "2026-12-05"},
              {"hang": [[3, 3]]}, {"con_lai": True}, {"ten": "Tiệm X"}, {"trang": []}, "dong", "doi_chieu", "MYR", "dm"]
        dem = 0
        for _ in range(6000):
            tt = [{"ma": r.choice([*tudo.THAOTAC, *tudo.THAOTAC, None, [], "la"])} for _ in range(r.randint(1, 3))]
            for t in tt:
                can, khac, cho = tudo.THAOTAC.get(t["ma"] if isinstance(t["ma"], str) else "", ((), ("cho",), None))
                t |= {k: r.choice(gt) for k in (*can, *(k for k in khac if r.random() < .4), *(("cho",) if cho else ()))}
            kq = chay("Shop A ngày 05/12 hàng 3 đơn là 7, gmv 1.250", *tt)
            if isinstance(kq, dict):
                dem += 1
                self.assertEqual(kq["hoi"] is None, bool(kq["hieu"]))
                json.dumps(kq["hieu"])
        self.assertGreater(dem, 50)

    def test_loi_khong_chep_chu_cua_ai(self):
        loi = tudo.doc(json.dumps({"thaotac": [x("shop", {"ten": "BIMAT"}, shop="Shop A")]}), [], pv())[1]
        self.assertNotIn("BIMAT", str(loi))

    def test_sua_cach_hieu_khong_co_chon(self):
        self.assertTrue(chay("là Shop A", {"ma": "chon", "chon": "s1"}, p=pv(chon=None))[0].startswith("thaotac[1].chon"))


class KiemThaoTac(unittest.TestCase):
    def dung(self, kq, *so_dong):
        self.assertIsInstance(kq, dict, kq)
        self.assertIsNone(kq["hoi"], kq)
        self.assertEqual([h["so_dong"] for h in kq["hieu"]], list(so_dong))
        return kq["hieu"]

    def hoi(self, kq, ma):
        self.assertIsInstance(kq, dict, kq)
        self.assertEqual((kq["hoi"] or {}).get("ma"), ma, kq)
        self.assertEqual((kq["hieu"], kq["ap"]), ([], []))
        self.assertTrue(kq["hoi"]["ly"] and all(isinstance(y, str) and y for y in kq["hoi"]["ly"]), kq)
        return " | ".join(kq["hoi"]["ly"])

    def test_chia_shop_theo_ngay(self):
        h = self.dung(chay("tới hết ngày 10 là Shop A, từ 11 là Shop B", x("shop", {"den": "2026-12-10"}, shop="Shop A"), x("shop", {"tu": "2026-12-11"}, shop="Shop B")), 10, 9)
        self.assertEqual(h[0], {"ma": "shop", "cho": {"den": "2026-12-10"}, "shop": "s1", "ten_shop": "Shop A", "so_dong": 10, "khoang": {"tu": "2026-12-01", "den": "2026-12-10"}})
        self.hoi(chay("tới 10 là Shop A, từ 10 là Shop B", x("shop", {"den": "2026-12-10"}, shop="Shop A"), x("shop", {"tu": "2026-12-10"}, shop="Shop B")), "ngay")

    def test_ngay_sai(self):
        for cho in ({"tu": "2026-12-32"}, {"tu": "2026-02-30"}, {"tu": "2026-12-09", "den": "2026-12-05"}, {"tu": "2027-01-01"}):
            self.hoi(chay("Shop A", x("shop", cho, shop="Shop A")), "ngay")

    def test_ky_chi_lay_khi_tron_trong_khoang(self):
        p = pv([dong(2, "2026-W49"), dong(3, "2026-12"), dong(4, None), dong(5, "2026-12-05")])
        self.dung(chay("Shop A", x("shop", {"tu": "2026-11-30", "den": "2026-12-06"}, shop="Shop A"), p=p), 2)

    def test_shop_phai_co_trong_cau_go_va_khop_dung_mot(self):
        ly = self.hoi(chay("là tiệm kia", x("shop", shop="Shop A")), "shop")
        self.assertFalse([s["ten"] for s in SHOP if s["ten"] != "Shop A" and s["ten"] in ly], "không khớp thì không nêu danh sách shop đang khai")
        ly = self.hoi(chay("là shop", x("shop", shop="shop")), "shop")
        self.assertEqual([s["ma"] for s in SHOP if f"“{s['ten']}”" in ly], ["s1", "s2", "s3"], "chỉ nêu các shop khớp")
        self.assertEqual(self.dung(chay("là hoamai", x("shop", shop="hoamai")), 19)[0]["shop"], "s4")
        self.hoi(chay("là HoaMai88", x("shop", shop="HoaMai")), "shop")
        self.assertEqual(self.dung(chay("của B hết", x("shop", shop="B")), 19)[0]["shop"], "s2")
        p = pv() | {"shop": [{"ma": "a", "ten": "Gió"}, {"ma": "b", "ten": "Giỏ"}]}
        self.assertEqual(self.dung(chay("là Giỏ", x("shop", shop="Giỏ"), p=p), 19)[0]["shop"], "b")
        self.assertIn("“Gió”, “Giỏ”", self.hoi(chay("là gio", x("shop", shop="gio"), p=p), "shop"))

    def test_bi_danh_doi_ra_chu_that(self):
        self.assertEqual(self.dung(chay("Tiệm X là Shop A", x("shop", {"ten": "[mã che 1]"}, shop="Shop A")), 19)[0]["cho"], {"ten": "Tiệm X"})

    def test_so_go_tay(self):
        h = self.dung(chay("đơn ngày 05 của Shop A là 12", x("so", ngay(5), truong="so_don", cum="s2")), 1)
        self.assertEqual(h[0], {"ma": "so", "cho": ngay(5), "truong": "so_don", "gia": {"tien": None, "so": 12}, "so_dong": 1, "khoang": ngay(5)})
        kq = chay("GMV ngày 5 là 1.250,50", x("so", ngay(5), truong="gmv", cum="s2"))
        self.assertEqual(self.dung(kq, 1)[0]["gia"], {"tien": "MYR", "so": 125050})
        self.assertEqual((kq["ap"][0]["gia"], kq["ap"][0]["dong"]), (Decimal("1250.50"), [("T", 6, None)]))

    def test_so_chua_chac_thi_hoi(self):
        self.hoi(chay("GMV ngày 5 là 1.250", x("so", ngay(5), truong="gmv", cum="s2")), "so")
        self.hoi(chay("đơn ngày 5 là 12", x("so", ngay(5), truong="so_don", cum="s1")), "so")
        self.hoi(chay("đơn là 12", x("so", truong="so_don", cum="s1")), "dong")
        p = pv()
        p["trang"]["T"]["he_so"] = {"gmv": 1000}
        self.hoi(chay("GMV ngày 5 là 900", x("so", ngay(5), truong="gmv", cum="s2"), p=p), "so")
        self.hoi(chay("GMV Max ngày 5 là 9", x("so", ngay(5), truong="qc_cads", cum="s2")), "cot")

    def test_cum_da_la_so_hang_so_ngay_thi_khong_la_gia_tri(self):
        self.dung(chay("hàng 12 đơn là 12", x("so", {"hang": [[12, 12]]}, truong="so_don", cum="s2")), 1)
        self.hoi(chay("12 đơn là 13", x("so", {"hang": [[12, 12]]}, truong="so_don", cum="s1")), "so")
        self.hoi(chay("5 thì đơn 7", x("so", ngay(5), truong="so_don", cum="s1")), "so")
        self.dung(chay("5 thì đơn 5", x("so", ngay(5), truong="so_don", cum="s2")), 1)
        self.dung(chay("ngày 5 đơn 5, GMV 5", x("so", ngay(5), truong="so_don", cum="s2"), x("so", ngay(5), truong="gmv", cum="s3")), 1, 1)

    def test_bo_hang_va_con_lai(self):
        h = self.dung(chay("bỏ hàng 18 tới 20, còn lại là Shop B", x("shop", {"con_lai": True}, shop="Shop B"), x("hang", {"hang": [[18, 20]]}, lay=False)), 16, 3)
        self.assertEqual(h[0]["cho"], {"con_lai": True})
        self.hoi(chay("bỏ hàng 40", x("hang", {"hang": [[40, 40]]}, lay=False)), "dong")
        self.hoi(chay("bỏ hàng 19 tới 40", x("hang", {"hang": [[19, 40]]}, lay=False)), "dong")
        self.hoi(chay("bỏ hàng 5, hàng 5 là Shop A", x("hang", {"hang": [[5, 5]]}, lay=False), x("shop", {"hang": [[5, 5]]}, shop="Shop A")), "dong")
        self.hoi(chay("bỏ hết, còn lại Shop A", x("hang", lay=False), x("shop", {"con_lai": True}, shop="Shop A")), "dong")

    def test_khong_doi_dong_ngoai_cau_hoi(self):
        ds = [dong(2, "2026-12-01"), dong(3, "2026-12-02"), dong(4, "2026-12-03", "Tiệm Y", hoi=False), dong(2, "2026-12-01", trang="U", hoi=False)]
        self.dung(chay("Shop A", x("shop", shop="Shop A"), p=pv(ds)), 2)
        for cho in ({"hang": [[3, 4]]}, {"hang": [[4, 4]]}, {"ten": "Tiệm Y"}, {"trang": "U"}):
            self.hoi(chay("Shop A", x("shop", cho, shop="Shop A"), p=pv(ds)), "dong")
        self.hoi(chay("bỏ", x("phan_la", {"trang": "U"}, loai="bo_qua"), p=pv(ds)), "dong")
        hai = pv([dong(5, "2026-12-01"), dong(5, "2026-12-01", trang="U")], trang=("T", "U"))
        self.hoi(chay("bỏ hàng 5", x("hang", {"hang": [[5, 5]]}, lay=False), p=hai), "dong")
        self.dung(chay("bỏ hàng 5", x("hang", {"hang": [[5, 5]], "trang": "U"}, lay=False), p=hai), 1)

    def test_dong_chua_ro_loai_tien_giu_loai_da_go(self):
        p = pv([dong(2, "2026-12-01", tien=None), dong(3, "2026-12-02")])
        kq = chay("GMV ngày 1 là 200 USD", x("so", ngay(1), truong="gmv", cum="s2"), p=p)
        self.assertEqual((self.dung(kq, 1)[0]["gia"], kq["ap"][0]["tien"]), ({"tien": "USD", "so": 20000}, "USD"))
        kq = chay("GMV ngày 1 là 200", x("so", ngay(1), truong="gmv", cum="s2"), p=p)
        self.assertEqual((kq["hieu"][0]["gia"]["tien"], kq["ap"][0].get("tien")), (None, None))
        self.hoi(chay("GMV ngày 2 là 200 USD", x("so", ngay(2), truong="gmv", cum="s2"), p=p), "so")
        self.hoi(chay("GMV ngày 1 là 200$", x("so", ngay(1), truong="gmv", cum="s2"), p=p), "so")

    def test_nghia_cot(self):
        self.dung(chay("cột E là hoàn", x("nghia_cot", cot="E", truong="don_hoan")), 19)
        self.hoi(chay("cột H là hoàn", x("nghia_cot", cot="H", truong="don_hoan")), "cot")
        self.hoi(chay("cột E là số đơn", x("nghia_cot", cot="E", truong="so_don")), "cot")
        self.dung(chay("E là số đơn, D không dùng", x("nghia_cot", cot="E", truong="so_don"), x("nghia_cot", cot="D", truong="khong_dung")), 19, 19)
        self.hoi(chay("E là đơn, E là hoàn", x("nghia_cot", cot="E", truong="don_huy"), x("nghia_cot", cot="E", truong="don_hoan")), "cot")

    def test_cach_doc_phan_la(self):
        self.dung(chay("tiền là RM, tính theo nghìn", x("cach_doc", tien="MYR", he_so=1000)), 19)
        self.hoi(chay("RM hay VND", x("cach_doc", tien="MYR"), x("cach_doc", tien="VND")), "dong")
        self.dung(chay("bảng này chỉ để so", x("phan_la", loai="doi_chieu")), 19)
        self.dung(chay("Tiệm X là cả tuần", x("cach_doc", {"ten": "Tiệm X"}, ky_dai="tuan_dau")), 19)

    def test_dien_trong_chi_o_trong(self):
        p = pv([dong(2, "2026-12-01"), dong(3, None), dong(4, "2026-12-02", None)])
        self.dung(chay("ô trống là ngày 05/12", x("dien_trong", truong="ngay", ngay="2026-12-05"), p=p), 1)
        self.dung(chay("ô trống như trên", x("dien_trong", truong="shop", theo_tren=True), p=p), 1)
        self.dung(chay("ô trống là Shop A", x("dien_trong", truong="shop", shop="Shop A"), p=p), 1)
        self.hoi(chay("ô trống như trên", x("dien_trong", truong="shop", theo_tren=True)), "dong")

    def test_quang_cao(self):
        self.dung(chay("lấy cột tổng", x("lay_cot_tong")), 19)
        self.dung(chay("lấy tổng các loại", x("lay_tong_loai")), 19)
        self.hoi(chay("lấy cả hai", x("lay_cot_tong"), x("lay_tong_loai")), "dong")
        p = pv()
        p["trang"]["T"]["truong"] = {k: v for k, v in TRUONG.items() if k != "F"}
        self.hoi(chay("lấy cột tổng", x("lay_cot_tong"), p=p), "cot")

    def test_lay_so_tep(self):
        self.dung(chay("lấy theo tệp", x("lay_so_tep")), 19)          # tệp này chưa gõ số nào: số sửa tay của tệp trước nhường số trong tệp (QĐ1003)
        p = pv([dong(2, "2026-12-01", sua_tay=["so_don"]), dong(3, "2026-12-02")])
        self.dung(chay("lấy theo tệp", x("lay_so_tep"), p=p), 1)
        self.dung(chay("GMV ngày 1 là 50, đơn theo tệp", x("so", ngay(1), truong="gmv", cum="s2"), x("lay_so_tep", truong="so_don"), p=p), 1, 1)
        self.hoi(chay("đơn ngày 1 là 50, đơn theo tệp", x("so", ngay(1), truong="so_don", cum="s2"), x("lay_so_tep", truong="so_don"), p=p), "dong")

    def test_de_cho_va_chon(self):
        self.dung(chay("cộng thêm 10%", x("de_cho")), 19)
        self.hoi(chay("để chờ, là Shop A", x("de_cho"), x("shop", shop="Shop A")), "dong")
        self.dung(chay("hàng 2 là Shop B, còn lại chọn A", x("shop", {"hang": [[2, 2]]}, shop="Shop B"), {"ma": "chon", "chon": "s1"}), 1, 18)
        self.hoi(chay("A hay B", {"ma": "chon", "chon": "s1"}, {"ma": "chon", "chon": "s2"}), "dong")

    def test_hoi_lai_thi_ca_cau_chua_ap(self):
        ly = self.hoi(chay("Shop A ngày 40, bỏ hàng 99", x("hang", {"hang": [[99, 99]]}, lay=False), x("shop", {"tu": "2026-12-40"}, shop="Shop A"), x("shop", shop="lạ")), "shop")
        for c in ("thaotac[1] (hang)", "thaotac[2] (shop)", "thaotac[3] (shop)"):
            self.assertIn(c, ly, "nêu đủ mọi lý do để AI sửa trong 01 lượt")

    def test_bang_ngang_mot_hang_nhieu_nhom_thi_hoi(self):
        p = pv([dong(5, "2026-12-01", nhom=2), dong(5, "2026-12-01", "Tiệm Y", nhom=5)])
        self.hoi(chay("đơn hàng số 5 là 12", x("so", {"hang": [[5, 5]]}, truong="so_don", cum="s2"), p=p), "dong")
        self.dung(chay("đơn của Tiệm Y là 12", x("so", {"ten": "Tiệm Y"}, truong="so_don", cum="s1"), p=p), 1)


if __name__ == "__main__":
    unittest.main()
