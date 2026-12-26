"""Bài kiểm 0.12.9 T129-B2 – kết quả đọc cho màn Cổng nạp, trả lời câu hỏi, bỏ bố cục đã nhớ (QĐ903, QĐ905, QĐ921, QĐ50, QĐ887).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: tiền là số nguyên theo đơn vị nhỏ nhất kèm loại tiền; còn câu hỏi thì không cho ghi; mỗi câu
trả lời làm số tính lại ngay; đổi lại 01 câu thì câu phụ thuộc không giữ im lặng; 02 người trả lời cùng lúc thì chỉ 01 người được nhận."""
import copy
import json
from decimal import Decimal as D
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129.test_t129h2_doctep import BANG, CT, NenDoc
from kiemthu.ban0129.test_t129h3_chepso import COT, NenChep, SHOP, TD, khoi
from kiemthu.ban0129.test_t129h5_bocuc import KiemDuongDoc
from maychu.hethong import congnap, doctep, xemso
from maychu.hethong.mohinh import apcach

HOM_NAY = "2026-12-22"
SHOP_DU = [s | {"tu": None, "ngung": None, "san": "tiktok"} for s in SHOP]
KHONG_TIEN = BANG.replace(b"GMV (RM)", b"GMV")
TEN_LA = BANG.replace(b"16/12/2026,Shop A", b"16/12/2026,Shop La")


class KiemKhuon(NenChep):
    """Phần dựng kết quả, không qua máy chủ."""

    def xem_bang(self, hang, *ds_khoi, tl=None, shop=SHOP_DU, **ct):
        bang = self.bang(("T", hang))
        self.chep(bang, *(ds_khoi or (khoi(),)), **ct)
        r = xemso.tinh(bang, self.ct, self.bi, shop, HOM_NAY, None, tl)
        return xemso.xem(r["goi"], shop, xemso.tra_loi_may(None, r["traloi"]), HOM_NAY, "so.xlsx", "xlsx", thu=r["goi_thu"]) | {"_": r}

    def cau_ma(self, x, ma):
        return next(q for q in x["cau"] if q["ma"] == ma)

    def chon(self, x, q, ma, them=None):
        """Trả lời `q` rồi tính lại."""
        y = xemso.kiem_chon(q, ma, them)
        self.assertIsNotNone(y, f"{q['id']} không nhận {ma}")
        return {q["id"]: y} | x["_"]["traloi"]

    def test_tien_dem_theo_don_vi_nho_nhat(self):
        for ma, v, so in (("MYR", "55212.2", 5521220), ("VND", "1250000", 1250000), ("USD", "0.125", 12), (None, "1.5", 150)):
            with self.subTest(ma):
                self.assertEqual(xemso.tien(D(v), ma), {"tien": ma, "so": so})
        self.assertIsNone(xemso.tien(None, "MYR"), "chưa có số khác 0")

    def test_theo_shop_va_tong(self):
        x = self.xem_bang([[*TD, "GMV Max", "Hủy (RM)"], ["15/12/2026", "Shop A", 100.5, 2, 10, 0], ["16/12/2026", "Shop A", 50, 1, None, 5], ["15/12/2026", "Shop B", 30, 3, 0, None],
                           ["Tổng", None, 180.5, 6, 10, 5]],
                          khoi(cot=[*COT, {"cot": "E", "truong": "qc_gmvmax", "kieu": "tien"}, {"cot": "F", "truong": "giatri_huy", "kieu": "tien"}],
                               hang_tong=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]))
        t = lambda so: {"tien": "MYR", "so": so}
        self.assertEqual(x["cau"], [])
        n = lambda so, tu, den: {"ngay": {"so": so, "tu": tu, "den": den}, "tuan": None, "thang": None}
        self.assertEqual(x["theo_shop"], [
            {"shop": "S1", "ten": "Shop A", **n(2, "2026-12-15", "2026-12-16"), "so_dong": 2, "gmv": t(15050), "so_don": 3, "quangcao": t(1000), "huyhoan": t(500), "gmv_don": t(5017)},
            {"shop": "S2", "ten": "Shop B", **n(1, "2026-12-15", "2026-12-15"), "so_dong": 1, "gmv": t(3000), "so_don": 3, "quangcao": t(0), "huyhoan": None, "gmv_don": t(1000)}])
        self.assertEqual(x["theo_shop_tong"], [{"tien": "MYR", "so_dong": 3, "gmv": t(18050), "so_don": 6, "quangcao": t(1000), "huyhoan": t(500), "gmv_don": t(3008)}],
                         "GMV trên 01 đơn = tổng GMV chia tổng đơn, không phải trung bình các shop")
        self.assertEqual((x["so_dong"], x["so_shop"], x["tu"], x["den"], x["duoc_ghi"], x["tien_le"]), (3, 2, "2026-12-15", "2026-12-16", True, {"MYR": 2}))
        self.assertEqual([(k["cot"], k["tinh"]["so"], k["tep"]["so"], k["lech"]) for k in x["khop"]],
                         [("gmv", 18050, 18050, False), ("so_don", 6, 6, False), ("giatri_huy", 500, 500, False), ("qc_gmvmax", 1000, 1000, False)])
        self.assertEqual([(p["ma"], p["ghi_vao"], p["tinhtrang"], p["so_dong"], [c["truong"] for c in p["cot"]]) for p in x["phan"]],
                         [("p1", "chiso_shop", "se_ghi", 3, ["ngay", "shop", "gmv", "so_don", "giatri_huy"]),
                          ("p1q", "quangcao_tieu", "se_ghi", 2, ["ngay", "shop", "qc_gmvmax"]), ("p1t", "doichieu", "khong_ghi", 1, [])], "ô trống không đếm, ô ghi 0 có đếm")
        self.assertEqual(x["phan"][0]["mau"][0], {"hang": 2, "cot": None, "o": ["15/12/2026", "Shop A", "100.5", "2", "0"]})

    def test_tong_lech_thi_bao_khong_chan(self):
        x = self.xem_bang([TD, ["15/12/2026", "Shop A", 100, 2], ["16/12/2026", "Shop A", 50, 1], ["Tổng", None, 170, 3]],
                          khoi(hang_tong=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]))
        self.assertEqual([(k["cot"], k["tinh"]["so"], k["tep"]["so"], k["lech"]) for k in x["khop"]], [("gmv", 15000, 17000, True), ("so_don", 3, 3, False)])
        b, = [b for b in x["bao"] if b["ma"] == "lech_tong"]
        self.assertEqual((b["so"], b["them"]["hang"], b["them"]["tieu_de"], x["duoc_ghi"]), (1, 4, "GMV (RM)", True))

    def test_con_cau_quang_cao_van_so_tong_ban_hang(self):
        """QĐ921, QĐ936: câu còn lại chỉ hỏi về cột quảng cáo thì vẫn hiện tổng bán hàng trong tệp; lệch thì hiện cả 02 số. Còn câu khác thì chưa so."""
        cot = [*COT, {"cot": "E", "truong": "qc_gmvmax", "kieu": "tien"}, {"cot": "F", "truong": "qc_cads", "kieu": "tien"}]
        tong = [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]
        for so, lech in ((200, False), (230, True)):
            with self.subTest(so):
                x = self.xem_bang([[*TD, "Quảng cáo 1", "Quảng cáo 2"], ["15/12/2026", "Shop A", 100, 2, 5, 7], ["16/12/2026", "Shop A", 100, 1, 6, 9], ["Tổng", None, so, 3, 11, 16]],
                                  khoi(cot=cot, hang_tong=tong))
                self.assertEqual([(q["ma"], q["ly"]) for q in x["cau"]], [("CH2", "quangcao")])
                self.assertEqual([(k["cot"], k["tinh"]["so"], k["tep"]["so"], k["lech"]) for k in x["khop"]], [("gmv", 20000, so * 100, lech), ("so_don", 3, 3, False)])
                self.assertIsNone(x["theo_shop"])
        x = self.xem_bang([[*TD, "Quảng cáo 1", "Quảng cáo 2"], ["15/12/2026", "Shop A", 100, 2, 5, 7], ["16/12/2026", "Shop lạ", 100, 1, 6, 9], ["Tổng", None, 200, 3, 11, 16]], khoi(cot=cot, hang_tong=tong))
        self.assertIsNone(x["khop"])

    def test_luu_roi_mo_ra_khong_doi(self):
        bang = self.bang(("T", [TD, ["15/12/2026", "Shop A", 1250.37, 2], ["16/12/2026", "Shop B", None, 0]]))
        self.chep(bang, khoi())
        kq = apcach.ap(bang, self.ct, self.bi, None, ["Shop A", "Shop B"])
        goc = [{"hang": d["hang"], "nhom": d["nhom"], "so": d["so"], "gt": {f: (v[0], v[1], tuple(v[2]) if v[2] else None) for f, v in d["gt"].items()}} for d in kq["khoi"][0]["dong"]]
        mo = xemso.mo_goi(json.loads(json.dumps(xemso.dong_goi(kq))))["khoi"][0]["dong"]
        self.assertEqual([{k: d[k] for k in ("hang", "nhom", "so", "gt")} for d in mo], goc)

    def test_dong_trung(self):
        x = self.xem_bang([TD, ["15/12/2026", "Shop A", 100, 2], ["15/12/2026", "Shop A", 90, 2], ["16/12/2026", "Shop A", 50, 1]])
        self.assertEqual(([(q["ma"], q["so_dong"]) for q in x["cau"]], "trung" in x, x["duoc_ghi"]), ([("CH16", 2)], False, False), "QĐ926: hỏi, không tự bỏ")

    def test_thieu_nam_tinh_thu(self):
        """Tệp chỉ ghi ngày, tháng: gợi ý năm gần nhất đã qua, cho thấy số trước khi chọn."""
        x = self.xem_bang([TD, ["1/12", "Shop A", 100, 2], ["25/12", "Shop A", 50, 1]])
        q, = x["cau"]
        self.assertEqual((q["ma"], q["dulieu"]["kieu"], x["duoc_ghi"], x["dau_xem"]), ("CH5", "thieu_nam", False, None))
        self.assertEqual([(c["ma"], c["goiy"], c["ketqua"]) for c in q["chon"]],
                         [(2025, True, {"tu": "2025-12-01", "den": "2025-12-25"}), (2024, False, {"tu": "2024-12-01", "den": "2024-12-25"}), ("nam_khac", False, None), ("de_cho", False, None)], "năm làm ngày rơi vào tương lai thì không gợi ý")
        qua = self.xem_bang([TD, ["28/12", "Shop A", 100, 2], ["02/01", "Shop A", 50, 1]])["cau"][0]["chon"]
        self.assertEqual([(c["ma"], c["ketqua"]) for c in qua[:2]], [(2025, {"tu": "2025-12-28", "den": "2026-01-02"}), (2024, {"tu": "2024-12-28", "den": "2025-01-02"})])
        self.assertEqual(x["theo_shop"][0]["gmv"], {"tien": "MYR", "so": 15000})
        for them in (None, {}, {"nam": "2024"}, {"nam": 1999}, {"nam": True}):
            self.assertIsNone(xemso.kiem_chon(q, "nam_khac", them), them)
        y = self.xem_bang([TD, ["1/12", "Shop A", 100, 2], ["25/12", "Shop A", 50, 1]], tl=self.chon(x, q, "nam_khac", {"nam": 2024}))
        self.assertEqual((y["cau"], y["tu"], y["duoc_ghi"]), ([], "2024-12-01", True))

    def test_tien_theo_tung_shop(self):
        """Tệp không ghi loại tiền, các shop khai khác loại tiền: 01 câu, trả lời theo từng tên shop trong tệp."""
        shop = [SHOP_DU[0], SHOP_DU[1] | {"tien": "VND"}]
        hang = [["Ngày", "Shop", "GMV", "Số đơn"], ["15/12/2026", "Shop A", 100, 2], ["15/12/2026", "Shop B", 900000, 3]]
        x = self.xem_bang(hang, shop=shop)
        q = self.cau_ma(x, "CH3")
        self.assertEqual(q["chon"][0], {"ma": "theo_shop", "goiy": False, "ketqua": {"Shop A": "MYR", "Shop B": "VND"}})
        self.assertIsNone(xemso.kiem_chon(q, "theo_shop", {"Shop A": "MYR"}), "thiếu shop")
        self.assertIsNone(xemso.kiem_chon(q, "theo_shop", {"Shop A": "MYR", "Shop B": "XYZ"}), "loại tiền lạ")
        y = self.xem_bang(hang, shop=shop, tl=self.chon(x, q, "theo_shop", {"Shop A": "MYR", "Shop B": "VND"}))
        self.assertEqual([(t["tien"], t["gmv"]["so"]) for t in y["theo_shop_tong"]], [("MYR", 10000), ("VND", 900000)], "không cộng 02 loại tiền")
        self.assertEqual((y["cau"], y["khop"], y["tien_le"]), ([], [], {"MYR": 2, "VND": 0}))

    def test_lua_chon_la_thi_khong_nhan(self):
        q = self.cau_ma(self.xem_bang([["Ngày", "Shop", "GMV", "Số đơn"], ["1/12/2026", "Shop A", 100, 2]]), "CH3")
        for la in ("", "myr", 1, True, None, "theo_shop"):
            self.assertIsNone(xemso.kiem_chon(q, la, None), la)

    # ---- bảng ngang: mỗi shop 01 nhóm cột
    NGANG = [[None, "Shop A", None, None, "Shop B", None, None], ["Ngày", "GMV (RM)", "Giá trị hủy (RM)", "Còn lại (RM)"] + ["GMV (RM)", "Giá trị hủy (RM)", "Còn lại (RM)"]]

    @staticmethod
    def khoi_ngang(**them) -> dict:
        return khoi(dau=3, td=2, cot=[COT[0]], nhom_lap={"cot_dau": "B", "cot_cuoi": "G", "buoc": 3, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}],
                                                         "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "giatri_huy", "kieu": "tien"}]}, **them)

    def test_bang_ngang_doi_nghia_cot_o_moi_shop(self):
        """Quan hệ cột sai ở mọi hàng, người nạp chọn không dùng cột: áp cho cột cùng vị trí của mọi shop, không chỉ shop đầu."""
        hang = [*self.NGANG, ["15/12/2026", 100, 5, 1, 600, 7, 2], ["16/12/2026", 110, 6, 1, 610, 8, 2]]
        for ket, sai in (("B", {"ket": "B", "cong": ["C", "D"]}), ("C", {"ket": "C", "cong": ["B", "D"]})):
            x = self.xem_bang(hang, self.khoi_ngang(quan_he=[sai]))
            q, = x["cau"]
            self.assertEqual((q["ma"], q["dulieu"]["cot"], q["dulieu"]["lech"]["so_dong"], q["so_dong"]), ("CH2", ket, 4, 4), "kiểm cả 02 shop")
            y = self.xem_bang(hang, self.khoi_ngang(quan_he=[sai]), tl=self.chon(x, q, "khong_dung"))
            con = "giatri_huy" if ket == "B" else "gmv"
            self.assertEqual({f for _, d in xemso._Xem(y["_"]["goi"], SHOP_DU, {}, HOM_NAY, "", "").nhan for f in d["gt"]}, {"ngay", "shop", con})

    def test_bang_ngang_quan_he_lech_o_shop_sau(self):
        x = self.xem_bang([*self.NGANG, *([f"{n}/12/2026", 100, 5, 95, 600, 5, 595 if n > 12 else 600] for n in range(10, 17))], self.khoi_ngang(quan_he=[{"ket": "D", "phep": "hieu", "tu": ["B", "C"]}]))
        self.assertEqual([(q["ma"], q["so_dong"], q["dulieu"]["shop"]) for q in x["cau"]], [("CH11", 3, None)])

    def test_bang_ngang_hai_cot_cung_nghia(self):
        """02 cột cùng khai là GMV ở mỗi shop: hỏi cột sau là số gì, trả lời 01 lần cho mọi shop; cột sau đúng là GMV thì hỏi lại cột đầu."""
        k = self.khoi_ngang()
        k["nhom_lap"]["cot"][1]["truong"] = "gmv"
        k["nhom_lap"]["cot"].append({"lech": 2, "truong": "khong_dung", "kieu": "so"})
        hang = [*self.NGANG, ["15/12/2026", 100, 5, 1, 600, 7, 2]]
        x = self.xem_bang(hang, copy.deepcopy(k))
        q, = x["cau"]
        self.assertEqual((q["ly"], q["dulieu"]["cot"], q["dulieu"]["truong"], q["dulieu"]["hang_mau"][0]["o"]), ("trung_ten", "C", "gmv", ["15/12/2026", "100", "5"]))
        self.assertEqual({"giatri_huy", "giatri_hoan", "gmv", "khong_dung"} - {c["ma"] for c in q["chon"]}, set())
        for chon, gmv, huy in (("giatri_huy", [10000, 60000], [500, 700]), ("khong_dung", [10000, 60000], [None, None])):
            y = self.xem_bang(hang, copy.deepcopy(k), tl=self.chon(x, q, chon))
            self.assertEqual(([s["gmv"]["so"] for s in y["theo_shop"]], [s["huyhoan"] and s["huyhoan"]["so"] for s in y["theo_shop"]]), (gmv, huy))
        tl = self.chon(x, q, "gmv")
        y = self.xem_bang(hang, copy.deepcopy(k), tl=tl)
        q, = y["cau"]
        self.assertEqual((q["dulieu"]["cot"], "gmv" in {c["ma"] for c in q["chon"]}), ("B", False))
        y = self.xem_bang(hang, copy.deepcopy(k), tl=tl | self.chon(y, q, "khong_dung"))
        self.assertEqual([s["gmv"]["so"] for s in y["theo_shop"]], [500, 700])

    def test_bang_ngang_mot_shop_de_cho(self):
        """Shop lạ để chờ: số của shop kia ở cùng hàng vẫn ghi được."""
        hang = [[None, "Shop A", None, None, "Shop La", None, None], self.NGANG[1], ["15/12/2026", 10, 1, None, 600, 7, None], ["16/12/2026", 11, 1, None, 610, 8, None]]
        x = self.xem_bang(hang, self.khoi_ngang())
        y = self.xem_bang(hang, self.khoi_ngang(), tl=self.chon(x, self.cau_ma(x, "CH8"), "de_cho"))
        self.assertEqual((y["duoc_ghi"], y["so_dong"], y["so_shop"], y["phan"][0]["tinhtrang"], [(s["shop"], s["gmv"]["so"]) for s in y["theo_shop"]]), (True, 2, 1, "se_ghi", [("S1", 2100)]))

    def test_khop_bang_ngang(self):
        """Hàng tổng của bảng ngang có số ở từng shop: cộng đủ các shop, shop nào lệch cũng thấy."""
        tong = [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]
        x = self.xem_bang([*self.NGANG, ["15/12/2026", 10, 1, None, 20, 1, None], ["16/12/2026", 11, 1, None, 21, 1, None], ["Tổng", 21, 2, None, 99, 2, None]], self.khoi_ngang(hang_tong=tong))
        self.assertEqual([(k["cot"], k["tinh"]["so"], k["tep"]["so"], k["lech"]) for k in x["khop"]], [("gmv", 6200, 12000, True), ("giatri_huy", 400, 400, False)])
        x = self.xem_bang([*self.NGANG, ["15/12/2026", 10, 1, None, 20, 1, None], ["16/12/2026", 11, 1, None, 21, 1, None], ["Tổng", 22, 2, None, 40, 2, None]], self.khoi_ngang(hang_tong=tong))
        self.assertEqual([k["lech"] for k in x["khop"]], [True, False], "02 chỗ lệch bù nhau vẫn là lệch")

    def test_khop_bo_bang_co_dong_trung(self):
        """Bảng có dòng trùng không ghi: tổng của bảng khác số sẽ ghi nên không đưa ra so."""
        tong = [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]
        hang = [TD, ["15/12/2026", "Shop A", 10, 2], ["15/12/2026", "Shop A", 12, 2], ["16/12/2026", "Shop A", 9, 1], ["Tổng", None, 31, 5]]
        x = self.xem_bang(hang, khoi(hang_tong=tong))
        y = self.xem_bang(hang, khoi(hang_tong=tong), tl=self.chon(x, self.cau_ma(x, "CH16"), "de_cho"))
        self.assertEqual((y["theo_shop"][0]["gmv"]["so"], y["khop"]), (900, []))

    # ---- câu trả lời chỉ có giá trị với đúng hàng, đúng số lúc trả lời
    def test_so_khac_luc_tra_loi_thi_hoi_lai(self):
        hang = [[*TD, "Giá trị hủy (RM)"], ["15/12/2026", "Shop A", 100, 2, 300], ["16/12/2026", "Shop La", 100, 2, 300]]
        cot = [*COT, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}]
        dung = lambda tl: xemso.tinh(self.bang(("T", hang)), self.ct, self.bi, SHOP_DU, HOM_NAY, None, tl)
        self.chep(self.bang(("T", hang)), khoi(cot=cot))
        tl = {}
        cau = lambda r: {q["ma"]: q for q in xemso.xem(r["goi"], SHOP_DU, xemso.tra_loi_may(None, r["traloi"]), HOM_NAY, "", "xlsx")["cau"]}
        r = dung(tl)
        q = cau(r)["CH8"]
        r = dung({q["id"]: {"chon": "S2", "them": None, "dau": q["dau"]}})
        while "CH11" in (c := cau(r)):
            r = dung(r["traloi"] | {c["CH11"]["id"]: {"chon": "dung", "them": None, "dau": c["CH11"]["dau"]}})
        self.assertEqual((sorted(r["traloi"]), cau(r)), (["CH11::S1:huy_qua_gmv", "CH11::S2:huy_qua_gmv", "CH8::Shop La"], {}))
        self.assertEqual(cau(dung(r["traloi"])), {}, "tính lại y nguyên thì không hỏi lại")
        r = dung(r["traloi"] | {q["id"]: {"chon": "S1", "them": None, "dau": q["dau"]}})
        c = cau(r)["CH11"]
        self.assertEqual((c["so_dong"], sorted(xemso.dang_dung(r["traloi"]))), (2, ["CH8::Shop La"]), "nay là 02 dòng, câu trả lời cho 01 dòng không phủ sang")
        self.assertEqual(sorted(r["traloi"]), ["CH11::S2:huy_qua_gmv", "CH8::Shop La"], "câu tạm chưa hiện vì còn câu phải trả lời: giữ ở dạng treo")
        r = dung(r["traloi"] | {q["id"]: {"chon": "S2", "them": None, "dau": q["dau"]}})
        self.assertEqual([y for y in cau(r).values() if y["id"] == "CH11::S2:huy_qua_gmv"], [], "đổi lại đúng shop, đúng số cũ thì tự áp, không hỏi lại")
        self.assertIn("CH11::S2:huy_qua_gmv", xemso.dang_dung(r["traloi"]))

    def test_doi_don_vi_thi_hoi_lai_so_bat_thuong(self):
        """GMV từng nhân 1.000 rồi đổi lại: lời "số này đúng" lúc trước không áp cho số mới."""
        hang = [["Ngày", "Shop", "GMV (nghìn)", "Số đơn", "Giá trị hủy (RM)"], ["15/12/2026", "Shop A", 4, 1, 4500]]
        cot = [*COT, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}]
        ma, dau = "CH14:T:1:C", {}

        def tinh(tl):
            r = xemso.tinh(self.bang(("T", hang)), self.ct, self.bi, SHOP_DU, HOM_NAY, None, tl)
            return r, {q["ma"]: q for q in xemso.xem(r["goi"], SHOP_DU, xemso.tra_loi_may(None, r["traloi"]), HOM_NAY, "", "xlsx")["cau"]}
        self.chep(self.bang(("T", hang)), khoi(cot=cot, tien_ma={"o": "E1"}))
        r, c = tinh({ma: {"chon": 1000, "them": None}})
        r, c = tinh(r["traloi"] | {c["CH11"]["id"]: {"chon": "dung", "them": None, "dau": c["CH11"]["dau"]}})
        self.assertEqual(c, {})
        r, c = tinh(r["traloi"] | {ma: {"chon": 1, "them": None}})
        self.assertEqual((sorted(c), sorted(r["traloi"])), (["CH11"], [ma]))

    def test_tien_theo_shop_o_shop_trong(self):
        shop = [SHOP_DU[0], SHOP_DU[1] | {"tien": "VND"}]
        hang = [["Ngày", "Shop", "GMV", "Số đơn"], ["15/12/2026", "Shop A", 100, 2], ["15/12/2026", "Shop B", 900000, 3], ["16/12/2026", None, 5, 1]]
        x = self.xem_bang(hang, shop=shop)
        y = self.xem_bang(hang, shop=shop, tl=self.chon(x, self.cau_ma(x, "CH3"), "theo_shop", {"Shop A": "MYR", "Shop B": "VND"}))
        self.assertEqual([q["ma"] for q in y["cau"]], ["CH6"], "dòng trống tên shop chỉ hỏi ở câu ô trống")

    # ---- hàng ngoài bảng, hàng giống hàng tổng: người nạp bảo là số liệu
    def ngoai(self, *hang, them=(), chon="ghi", **k):
        """Bảng 02 hàng rồi các hàng `hang` nằm ngoài; trả lời câu CH7 → (câu, kết quả sau khi trả lời)."""
        ds = [TD, ["15/12/2026", "Shop A", 100, 2], ["15/12/2026", "Shop B", 50, 1], *hang]
        x = self.xem_bang(ds, khoi(hang_cuoi=3, **k), *them)
        q = self.cau_ma(x, "CH7")
        return ds, q, self.xem_bang(ds, khoi(hang_cuoi=3, **k), *them, tl=self.chon(x, q, chon))

    def test_hang_ngoai_bang_la_so_lieu(self):
        """Hàng liền dưới bảng, đủ kiểu ở đúng cột: lấy theo vị trí cột của bảng phía trên; bấm bỏ thì không lấy."""
        _, q, y = self.ngoai(["16/12/2026", "Shop A", 40, 3], ["16/12/2026", "Shop B", 30, 1])
        self.assertEqual((q["ly"], q["so_dong"], q["dulieu"]["tong"], [c["ma"] for c in q["chon"]]), ("ngoai", 2, {"tien": "MYR", "so": 7000}, ["ghi", "bo", "de_cho"]))
        self.assertEqual((y["cau"], [(s["gmv"]["so"], s["so_don"]) for s in y["theo_shop"]], y["so_dong"]), ([], [(14000, 5), (8000, 2)], 4))
        for chon in ("bo", "de_cho"):
            y = self.ngoai(["16/12/2026", "Shop A", 40, 3], chon=chon)[2]
            self.assertEqual((y["cau"], [s["gmv"]["so"] for s in y["theo_shop"]]), ([], [10000, 5000]))

    def test_hang_ngoai_bang_tieu_de_rieng(self):
        """Cụm có tiêu đề riêng: lấy theo tên cột, dù đổi thứ tự; tên lạ thì hỏi từng cột, không đoán."""
        dao = [["Ngày", "Shop", "Số đơn", "GMV (RM)"], ["16/12/2026", "Shop A", 3, 40]]
        y = self.ngoai(*dao)[2]
        self.assertEqual((y["cau"], [(s["gmv"]["so"], s["so_don"]) for s in y["theo_shop"]]), ([], [(14000, 5), (5000, 1)]))
        ds, _, y = self.ngoai(["Ngày", "Shop", "Chi phí", "Số lượng"], ["16/12/2026", "Shop A", 40, 3])
        self.assertEqual([(q["ma"], q["ly"], q["dulieu"]["cot"], q["dulieu"]["tieu_de"]) for q in y["cau"]], [("CH2", "chua_biet", "C", "Chi phí"), ("CH2", "chua_biet", "D", "Số lượng")])

    def test_hai_cot_khong_cung_la_mot_so(self):
        """Cột kia đã được chỉ là GMV thì cột này không còn lựa chọn GMV; gửi cả 02 cùng là GMV thì chỉ nhận 01, hỏi lại cột kia."""
        ds, _, y = self.ngoai(["Ngày", "Shop", "Chi phí", "Số lượng"], ["16/12/2026", "Shop A", 40, 3])
        q = self.cau_ma(y, "CH2")
        c = q["id"]
        d = c[:-1] + "D"
        k = {"CH7:T:ngoai:5": {"chon": "ghi"}}
        z = self.xem_bang(ds, khoi(hang_cuoi=3), tl=k | {c: {"chon": "gmv"}})
        self.assertEqual([(q["id"], "gmv" in {x["ma"] for x in q["chon"]}) for q in z["cau"] if q["ma"] == "CH2"], [(d, False)])
        self.chep(self.bang(("T", ds)), khoi(hang_cuoi=3))
        r = xemso.tinh(self.bang(("T", ds)), self.ct, self.bi, SHOP_DU, HOM_NAY, None, {i: x | {"them": None} for i, x in (k | {c: {"chon": "gmv"}, d: {"chon": "gmv"}}).items()})
        self.assertEqual((sorted(r["traloi"]), [q["id"] for q in r["goi"]["cau"] if q["ma"] == "CH2"]), ([c, "CH7:T:ngoai:5"], [d]))

    def test_hang_ngoai_bang_khong_ro_cot_thi_hoi(self):
        """Lệch kiểu, có hàng chữ xen giữa, có phần khác xen giữa, thừa cột: không lấy theo vị trí của bảng phía trên."""
        cot = lambda y: [q["dulieu"]["cot"] for q in y["cau"] if q["ma"] == "CH2"]
        self.assertEqual(cot(self.ngoai(["Shop A", "16/12/2026", 40, 3])[2]), ["C", "D"], "shop đứng ở cột ngày")
        self.assertEqual(cot(self.ngoai([None, None, "Số khác", None], ["16/12/2026", "Shop A", 40, 3])[2]), ["C", "D"], "chữ xen giữa ở cột số")
        self.assertEqual(cot(self.ngoai(["16/12/2026", "Shop A", 40, 3, 9])[2]), ["E"], "thừa 01 cột: chỉ hỏi cột đó")

    def test_hang_ngoai_bang_thieu_shop_thi_hoi(self):
        y = self.ngoai(["16/12/2026", None, 40, 3])[2]
        self.assertEqual([(q["ma"], q["dulieu"]["thieu"]) for q in y["cau"]], [("CH6", "shop")])

    def test_nhieu_cum_ngoai_bang(self):
        """Mỗi cụm hàng 01 câu; quá nhiều cụm thì phần sau chung 01 câu, không mất hàng nào."""
        xen = [x for n in range(30) for x in ([None, None, "ghi chú", None], [None, None, n + 1, None])]
        x = self.xem_bang([TD, ["15/12/2026", "Shop A", 100, 2], *xen], khoi(hang_cuoi=2))
        q = [q for q in x["cau"] if q["ma"] == "CH7"]
        self.assertEqual((len(q), sum(c["so_dong"] for c in q), [c["ma"] for c in q[-1]["chon"]]), (21, 30, ["bo", "de_cho"]))

    def test_hang_giong_tong_la_so_lieu(self):
        """Hàng không nhãn cộng không khớp: nêu tệp ghi bao nhiêu, máy cộng bao nhiêu; bảo là số liệu thì đọc như hàng thường (thiếu ngày, shop thì hỏi)."""
        k = khoi(hang_tong=[{"cot": "A", "phep": "trong", "pham_vi": "toan_khoi"}])
        hang = [TD, ["15/12/2026", "Shop A", 100, 2], ["16/12/2026", "Shop A", 40, 1], [None, None, 170, 3]]
        x = self.xem_bang(hang, k)
        q = self.cau_ma(x, "CH7")
        c, = q["dulieu"]["cong"]
        self.assertEqual((q["ly"], c["hang"], c["so_dong"], [(y["truong"], y["tep"]["so"], y["tinh"]["so"]) for y in c["cot"]]), ("tong", 4, 2, [("gmv", 17000, 14000), ("so_don", 3, 3)]))
        y = self.xem_bang(hang, k, tl=self.chon(x, q, "ghi"))
        self.assertEqual([(q["ma"], q["dulieu"]["thieu"]) for q in y["cau"]], [("CH6", "ngay")])
        y = self.xem_bang(hang, k, tl=self.chon(x, q, "bo"))
        self.assertEqual((y["cau"], y["theo_shop"][0]["gmv"]["so"]), ([], 14000))

    def test_nhom_cot_ben_phai_la_so_lieu(self):
        """Bảng ngang AI khai thiếu shop bên phải: bảo là số liệu thì lấy thêm mọi nhóm cột cùng tên."""
        k = self.khoi_ngang()
        k["nhom_lap"]["cot_cuoi"] = "D"
        k["nhom_lap"]["cot"].append({"lech": 2, "truong": "khong_dung", "kieu": "so"})
        hang = [*self.NGANG, ["15/12/2026", 100, 5, 1, 600, 7, 2]]
        x = self.xem_bang(hang, k)
        q = self.cau_ma(x, "CH7")
        self.assertEqual((q["ly"], [c["ma"] for c in q["chon"]]), ("cot", ["ghi", "bo", "de_cho"]))
        y = self.xem_bang(hang, k, tl=self.chon(x, q, "ghi"))
        self.assertEqual((y["cau"], [s["gmv"]["so"] for s in y["theo_shop"]]), ([], [10000, 60000]))

    # ---- cột có số mà cách tách không khai: không bỏ im lặng (QĐ935)
    def test_cot_co_so_chua_khai_thi_hoi(self):
        """02 cột quảng cáo AI quên khai: hỏi từng cột, chưa trả lời thì chưa ghi; trả lời xong tiền vào đủ; khai `khong_dung` thì thôi."""
        hang = [[*TD, "Chi phí 1", "Chi phí 2"], ["15/12/2026", "Shop A", 100, 2, 30, 7], ["16/12/2026", "Shop A", 50, 1, 20, 3]]
        x = self.xem_bang(hang)
        self.assertEqual(([(q["ma"], q["ly"], q["dulieu"]["cot"], q["dulieu"]["tieu_de"]) for q in x["cau"]], x["duoc_ghi"]),
                         ([("CH2", "chua_biet", "E", "Chi phí 1"), ("CH2", "chua_biet", "F", "Chi phí 2")], False))
        tl = {}
        for q, chon in zip(x["cau"], ("qc_gmvmax", "qc_cads")):
            tl |= self.chon(x, q, chon)
        y = self.xem_bang(hang, tl=tl)
        self.assertEqual((y["cau"], [s["quangcao"]["so"] for s in y["theo_shop"]], y["duoc_ghi"]), ([], [6000], True))
        k = khoi(cot=[*COT, *({"cot": c, "truong": "khong_dung", "kieu": "so"} for c in "EF")])
        z = self.xem_bang(hang, k)
        self.assertEqual((z["cau"], z["duoc_ghi"]), ([], True))

    def test_cot_da_nhac_toi_thi_khong_hoi(self):
        """Cột nằm trong quan hệ cột, cột lọc hàng, cột chữ, cột trống: không phải số bị quên."""
        hang = [[*TD, "AOV", "Mã", "Ghi chú", None], ["15/12/2026", "Shop A", 100, 2, 50, 1, "đủ", None], ["16/12/2026", "Shop A", 50, 1, 50, 1, 5, None], ["17/12/2026", "Shop A", 60, 1, 60, 1, "thiếu", None]]
        x = self.xem_bang(hang, khoi(quan_he=[{"ket": "E", "phep": "chia", "tu": ["C", "D"]}], giu_hang=[{"cot": "F", "phep": "co_gia_tri"}]))
        self.assertEqual((x["cau"], x["duoc_ghi"]), ([], True))

    def test_bang_ngang_cot_chua_khai_hoi_mot_lan(self):
        """Bảng ngang quên khai 01 cột: hỏi 01 lần ở nhóm cột đầu, trả lời áp cho mọi shop."""
        hang = [*self.NGANG, ["15/12/2026", 100, 5, 1, 600, 7, 2]]
        x = self.xem_bang(hang, self.khoi_ngang())
        q, = x["cau"]
        self.assertEqual((q["ma"], q["ly"], q["dulieu"]["cot"], x["duoc_ghi"]), ("CH2", "chua_biet", "D", False))
        y = self.xem_bang(hang, self.khoi_ngang(), tl=self.chon(x, q, "giatri_hoan"))
        self.assertEqual((y["cau"], [s["huyhoan"]["so"] for s in y["theo_shop"]]), ([], [600, 900]))

    def test_ban_ghi_duoc(self):
        for loai, duoi, ban in (("luong", "xlsx", "0.12.10"), ("luong", "pdf", "0.12.12"), ("don_hang", "csv", "0.12.12"), ("chiso_shop_ngay", "xlsx", None), ("rut_tien", "xlsx", None),
                                ("luong", "xls", "0.12.10"), ("chiso_shop_ngay", "xls", None), (   # .xls như .xlsx (QĐ892, QĐ1088)
                                "chiso_shop_ngay", "docx", "0.12.12")):
            with self.subTest(loai, duoi=duoi):
                self.assertEqual(xemso.ban_ghi(loai, duoi), ban)

    def test_phan_chua_ghi_duoc(self):
        x = self.xem_bang([["Người", "Tiền"], ["Sao Biển", 100]], khoi(khuon_dich="luong", cot=[{"cot": "A", "truong": "nhan_vien", "kieu": "chu"}, {"cot": "B", "truong": "so_tien", "kieu": "tien"}]))
        p, = x["phan"]
        self.assertEqual((p["ghi_vao"], p["tinhtrang"], p["so_dong"], p["tu_ban"], x["duoc_ghi"], x["so_dong"]), ("giu_goc", "khong_ghi", 1, "0.12.10", False, 0))


class KiemTraLoi(NenDoc):
    """Đi đúng đường của phần mềm: nạp, đọc, trả lời qua API."""
    AI_TRA_LOI = False

    def tra(self, lo, cau, chon=None, them=None, ma=200):
        r = self.c.post(f"/api/congnap/lo/{lo}/traloi", json={"cau": cau, "chon": chon, "them": them}, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        return r.json() if ma == 200 else r.json().get("detail", {}).get("loi") if isinstance(r.json().get("detail"), dict) else None

    def test_tra_loi_tung_cau_toi_khi_du(self):
        lo = self.lo_moi(KHONG_TIEN.replace(b"16/12/2026,Shop A", b"16/12/2026,Shop La"))
        x = self.doc(lo, CT)
        self.assertEqual([q["ma"] for q in x["cau"]], ["CH3"])
        x = self.tra(lo, x["cau"][0]["id"], "MYR")
        self.assertEqual([(q["ma"], q["traloi"]) for q in x["cau"]], [("CH3", {"chon": "MYR", "them": None, "boi": "nguoi"}), ("CH8", None)])
        self.assertEqual((x["trangthai"], x["so_cau"], x["duoc_ghi"], x["dau_xem"]), ("hoi", 1, False, None))
        self.assertEqual(self.lo()["ds"][0]["doc"], {"trangthai": "hoi", "ly_do": "cho_chu", "so_cau": 1})
        x = self.tra(lo, x["cau"][1]["id"], "S2")
        self.assertEqual((x["trangthai"], x["so_cau"], x["duoc_ghi"], [q["traloi"]["chon"] for q in x["cau"]]), ("xem", 0, True, ["MYR", "S2"]))
        self.assertEqual([(s["shop"], s["gmv"]["so"]) for s in x["theo_shop"]], [("S1", 125000), ("S2", 99000)])
        self.assertEqual(self.xem(lo), x, "xem lại ra đúng như vừa trả lời")
        self.assertEqual(self.lo()["ds"][0]["doc"], {"trangthai": "xem", "ly_do": "da_hieu", "so_cau": 0})
        self.assertEqual((len(self.goi), self.tep_tam()), (1, []), "trả lời không gọi AI, không sót tệp tạm")
        dau = x["dau_xem"]
        x = self.tra(lo, x["cau"][1]["id"], "S1")
        self.assertNotEqual(x["dau_xem"], dau)
        self.assertEqual([(s["shop"], s["gmv"]["so"]) for s in x["theo_shop"]], [("S1", 224000)])

    def test_doi_lai(self):
        lo = self.lo_moi(KHONG_TIEN)
        cau = self.doc(lo, CT)["cau"][0]["id"]
        self.assertEqual(self.tra(lo, cau, "MYR")["theo_shop"][0]["gmv"], {"tien": "MYR", "so": 224000})
        x = self.tra(lo, cau, None)
        self.assertEqual((x["trangthai"], x["cau"][0]["traloi"], x["theo_shop"]), ("hoi", None, None))

    def test_de_cho(self):
        """Để chờ 01 tên shop: dòng khác vẫn ghi được, dòng đang chờ không nằm trong số sẽ ghi."""
        lo = self.lo_moi(TEN_LA)
        x = self.tra(lo, self.doc(lo, CT)["cau"][0]["id"], "de_cho")
        self.assertEqual((x["trangthai"], x["so_dong"], x["duoc_ghi"], [s["shop"] for s in x["theo_shop"]]), ("xem", 1, True, ["S1"]))

    def test_loi(self):
        lo = self.lo_moi(TEN_LA)
        cau = "CH8::Shop La"
        self.assertEqual(self.tra(lo, cau, "S1", ma=409), "cau_da_doi", "chưa đọc")
        self.doc(lo, CT)
        self.assertEqual(self.tra(lo, "CH8::khác", "S1", ma=409), "cau_da_doi")
        self.assertEqual(self.tra(lo, cau, "S9", ma=422), "chon_la")
        self.assertEqual(self.tra(lo, cau, {"$ne": 1}, ma=422), None)
        self.assertEqual(self.tra("khong-co", cau, "S1", ma=404), "khong_co")
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE lonap SET trangthai = 'loaibo'"))
        self.assertEqual(self.tra(lo, cau, "S1", ma=409), "da_xong")

    def test_khong_sua_duoc_bo_ma_chung(self):
        lo = self.lo_moi(TEN_LA)
        self.doc(lo, CT)
        that = doctep.quyen.duoc_phep
        with mock.patch.object(doctep.quyen, "duoc_phep", side_effect=lambda p, loai, ma, tt: ma != "06" and that(p, loai, ma, tt)):
            self.assertEqual(self.tra(lo, "CH8::Shop La", "S1", ma=403), "khong_quyen")
            self.assertEqual((self.xem(lo)["trangthai"], self.lo()["ds"][0]["doc"]["trangthai"]), ("cho_xacnhan", "cho_xacnhan"))
        self.assertEqual(self.xem(lo)["trangthai"], "hoi")

    def test_bo_cuc_moi_chi_chu_xac_nhan(self):
        lo = self.lo_moi()
        self.doc(lo, CT)
        with mock.patch.object(doctep.quyen, "la_chu", return_value=False), mock.patch.object(doctep.quyen, "duoc_phep", return_value=True), \
                mock.patch.object(congnap, "_loc", return_value=("l.nguon = 'file'", [])):
            x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["duoc_ghi"]), ("cho_xacnhan", False))

    def test_hai_nguoi_tra_loi_cung_luc(self):
        """Người thứ hai trả lời trên bản cũ: không ghi đè im lặng."""
        lo = self.lo_moi(TEN_LA)
        self.doc(lo, CT)
        that, da = xemso.tinh_lai, []

        def chen(*a, **k):
            if not da:
                da.append(1)
                self.tra(lo, "CH8::Shop La", "S2")
            return that(*a, **k)
        with mock.patch.object(xemso, "tinh_lai", side_effect=chen):
            self.assertEqual(self.tra(lo, "CH8::Shop La", "S1", ma=409), "cau_da_doi")
        self.assertEqual(self.xem(lo)["cau"][0]["traloi"]["chon"], "S2")

    def test_khai_them_shop_thi_het_hoi(self):
        lo = self.lo_moi(TEN_LA)
        self.assertEqual(self.doc(lo, CT)["so_cau"], 1)
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute(
            "INSERT INTO shop (id, ma, ten, tien_ma, congty_id, hieuluc_tu) VALUES ('s3', 'S3', 'Shop La', 'MYR', 'ct1', '2026-01-01')"))
        self.assertEqual(self.lo()["ds"][0]["doc"], {"trangthai": "xem", "ly_do": "da_hieu", "so_cau": 0}, "danh sách đúng ngay, chưa cần mở lô")
        with mock.patch.object(doctep, "_xem", side_effect=AssertionError):
            self.assertEqual(self.lo()["ds"][0]["doc"]["so_cau"], 0, "shop không đổi nữa thì không tính lại")
        x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["ly_do"], x["cau"], x["duoc_ghi"]), ("xem", "da_hieu", [], True))

    def test_shop_da_chon_bi_go(self):
        """Shop đã chọn không còn ở Bộ mã chung: hỏi lại đúng 01 câu, câu trả lời cũ không còn hiện."""
        lo = self.lo_moi(TEN_LA)
        self.doc(lo, CT)
        self.assertEqual(self.tra(lo, "CH8::Shop La", "S2")["trangthai"], "xem")
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE shop SET hieuluc_den = '2026-12-01' WHERE ma = 'S2'"))
        x = self.xem(lo)
        self.assertEqual(([(q["id"], q["traloi"]) for q in x["cau"]], x["so_cau"], x["trangthai"]), ([("CH8::Shop La", None)], 1, "hoi"))
        self.assertNotIn("S2", [c["ma"] for c in x["cau"][0]["chon"]])
        self.assertEqual(self.tra(lo, "CH8::Shop La", "S2", ma=422), "chon_la")
        x = self.tra(lo, "CH8::Shop La", "S1")
        self.assertEqual(([(q["id"], q["traloi"]["chon"]) for q in x["cau"]], x["trangthai"]), ([("CH8::Shop La", "S1")], "xem"))

    def test_shop_chua_co_cong_ty_de_cho(self):
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE shop SET congty_id = NULL WHERE ma = 'S2'"))
        lo = self.lo_moi(TEN_LA.replace(b"Shop La", b"Shop B"))
        x = self.doc(lo, CT)
        self.assertEqual([(q["id"], [c["ma"] for c in q["chon"]]) for q in x["cau"]], [("CH9::S2", ["de_cho"])])
        x = self.tra(lo, "CH9::S2", "de_cho")
        self.assertEqual((x["trangthai"], x["duoc_ghi"], [s["shop"] for s in x["theo_shop"]]), ("xem", True, ["S1"]))

    def test_doi_cau_truoc_thi_cau_sau_khong_giu_im_lang(self):
        """Đổi câu loại tiền: câu tên shop đã trả lời không áp lặng lẽ, có phần để ghi thì hiện lại trên màn kèm câu trả lời."""
        lo = self.lo_moi(TEN_LA.replace(b"GMV (RM)", b"GMV"))
        ch3 = self.doc(lo, CT)["cau"][0]["id"]
        self.tra(lo, ch3, "MYR")
        self.assertEqual(self.tra(lo, "CH8::Shop La", "S2")["trangthai"], "xem")
        x = self.tra(lo, ch3, None)
        self.assertEqual([(q["ma"], q["traloi"]) for q in x["cau"]], [("CH3", None)])
        x = self.tra(lo, ch3, "de_cho")
        self.assertEqual([(q["ma"], q["traloi"] and q["traloi"]["chon"]) for q in x["cau"]], [("CH3", "de_cho"), ("CH8", "S2")], "số đơn vẫn ghi nên câu tên shop hiện lại, kèm câu đã trả lời")
        self.assertTrue(x["duoc_ghi"], "số đơn vẫn ghi, chỉ GMV nằm lại (QĐ956)")

    def test_mat_tep_tren_drive(self):
        lo = self.lo_moi(KHONG_TIEN)
        cau = self.doc(lo, CT)["cau"][0]["id"]
        self.gia.tep.clear()
        self.assertEqual(self.tra(lo, cau, "MYR", ma=409), "mat_tep_drive")
        self.assertIsNone(self.xem(lo)["cau"][0]["traloi"], "chưa nhận câu trả lời")

    def test_ban_luu_cu_thi_doc_lai(self):
        lo = self.lo_moi()
        self.doc(lo, CT)
        with mock.patch.object(xemso, "BAN_GOI", 99):
            self.assertEqual((self.xem(lo), self.lo()["ds"][0]["doc"]["trangthai"]), ({"trangthai": "chua_doc", "doc_lai": True}, "chua_doc"))

    def test_nhat_ky_khong_co_chu_trong_tep(self):
        lo = self.lo_moi(TEN_LA)
        self.doc(lo, CT)
        self.tra(lo, "CH8::Shop La", "S1")
        so = self.sql("Nhatky", "SELECT thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'traloi'")
        self.assertEqual(so, [(f"lô {lo}: CH8",)])


class KiemBoBocuc(NenDoc):
    xac_nhan, THANG12 = KiemDuongDoc.xac_nhan, KiemDuongDoc.THANG12

    def bo(self, lo):
        r = self.c.post(f"/api/congnap/lo/{lo}/bo_bocuc", headers=H)
        return r.status_code, r.json().get("trangthai") or r.json()["detail"]["loi"]

    def test_bo_roi_ai_doc_lai(self):
        lo = self.lo_moi()
        self.assertEqual(self.doc(lo, CT)["bocuc"], {"kieu": "moi", "lo": 0, "dong": 0, "dung_cuoi": None})
        self.assertEqual(self.bo(lo), (409, "bocuc_moi"))
        self.xac_nhan("k1")
        self.xac_nhan("k2")
        lo = self.lo_moi(self.THANG12, "t12.csv")
        self.assertEqual((self.doc(lo, CT)["bocuc"]["kieu"], self.goi), ("da_nho", []))
        ct = copy.deepcopy(CT)
        with self.ai(ct):
            self.assertEqual(self.bo(lo), (200, "dangdoc"))
            doctep.cho_nen(30)
        x = self.xem(lo)
        self.assertEqual((len(self.goi), x["bocuc"]["kieu"], x["trangthai"]), (1, "moi", "xem"), "còn bố cục khác khớp cũng không dùng")
        self.assertEqual(sorted(t for t, in self.sql("Hotho", "SELECT trangthai FROM khuon")), ["daduyet", "ngung"])

    def test_chi_chu(self):
        lo = self.lo_moi()
        self.doc(lo, CT)
        with mock.patch.object(doctep.quyen, "la_chu", return_value=False):
            self.assertEqual(self.bo(lo), (403, "khong_quyen"))


del KiemDuongDoc
