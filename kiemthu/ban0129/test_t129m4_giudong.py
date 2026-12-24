"""Câu gõ không nêu đích danh ngày, hàng thì chỉ áp cho phần còn hỏi: ngày đã để chờ, đã bỏ, số đã gõ ở câu trước giữ nguyên; nêu đích danh thì vẫn lấy lại được
(KT-0129-199; QĐ956, QĐ915). 03 kiểu bảng: thường, bảng ngang, bảng ghi tên chỉ số theo hàng. Số bịa, tên giả, AI giả, 0 mạng."""
import re
from unittest import mock

import kiemthu.ban0129.test_t129m4_haibang as hb
from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang, doc_, mau
from kiemthu.ban0129.test_t129m4_chosocu import bang as bang_ban
from kiemthu.ban0129 import test_t129m4_ogo as ogo
from kiemthu.ban0129.test_t129tdc_thu import x
from maychu.hethong.mohinh import dichcau

D1, CA = {"tu": NGAY[0], "den": NGAY[0]}, {"tu": NGAY[0], "den": NGAY[2]}
CHO, BO = ("ngày 14/12 để chờ", x("de_cho", D1)), ("bỏ ngày 14/12", x("hang", D1, lay=False))
KIEU = ("thường", "ngang", "theo hàng")


class KiemGiuDong(NenBang):
    doc_ct = hb.KiemHaiBang.doc_ct

    def tep(self, kieu, ma):
        """GMV 1.000 mỗi ngày 14, 15, 16 của Shop A; CH8: tên shop lạ, CH3: không ghi loại tiền. Bảng ngang có thêm Shop B, GMV 2.000."""
        ten, gmv = "Tiệm X" if ma == "CH8" else "Shop A", "GMV" if ma == "CH3" else "GMV (RM)"
        if kieu == "thường":
            h, k, *_ = mau(ma, NGAY)
            return self.nap_bang(h, **k)
        ngay = {"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay"}
        if kieu == "ngang":
            lap = {"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
            k |= {"hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [ngay], "nhom_lap": lap}
            return self.doc_ct([f";{ten};Shop B", f"Ngày;{gmv};{gmv}", *(f"{n};1000;2000" for n in NGAY)], [k], "a.csv", False)[0]
        k |= {"hang_tieu_de": [1], "hang_dau": 2, "cot": [ngay, {"cot": "B", "truong": "shop", "kieu": "chu"}],
              "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": gmv, "truong": "gmv", "kieu": "tien"}]}}
        return self.doc_ct(["Ngày;Shop;Chỉ số;Giá trị", *(f"{n};{ten};{gmv};1000" for n in NGAY)], [k], "a.csv", False)[0]

    def cau_ma(self, lo, ma):
        return next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == ma)

    def go_ap(self, lo, cau, goc, y):
        t = self.go_y(lo, goc, [y], **({"cau": cau} if cau else {"phan": "p1"}))
        self.assertEqual(t["trangthai"], "cho_ap", (goc, t["hoi"], t["loi_ma"]))
        return self.ap(lo, t)

    def gmv(self, lo):
        self.ghi(lo)
        return {n: v[1] // 100 for (s, n, f), v in self.so_kho().items() if s == "S1" and f == "gmv"}

    def moi(self):
        self.doCleanups()
        self.setUp()

    def test_con_lai(self):
        """Để chờ, bỏ ngày 14 rồi "các ngày còn lại là Shop A": ngày 14 không vào sổ."""
        for kieu in KIEU:
            for goc, y in (CHO, BO):
                for cho in ({"con_lai": True}, {"ten": "Tiệm X"}, {}):
                    with self.subTest(kieu=kieu, goc=goc, cho=cho):
                        self.moi()
                        lo = self.tep(kieu, "CH8")
                        i = self.cau_ma(lo, "CH8")
                        self.go_ap(lo, i, goc, y)
                        self.go_ap(lo, i, "các ngày còn lại là Shop A", x("shop", cho, shop="Shop A"))
                        self.assertEqual({*self.gmv(lo)}, {*NGAY[1:]})

    def test_so_da_go(self):
        """Gõ GMV ngày 14 là 9.999 rồi nói loại tiền cho cả shop: 9.999 vẫn vào sổ, không quay về số trong tệp."""
        for kieu in KIEU:
            for cho in ({"ten": "Shop A"}, CA):
                with self.subTest(kieu=kieu, cho=cho):
                    self.moi()
                    lo = self.tep(kieu, "CH3")
                    i = self.cau_ma(lo, "CH3")
                    self.go_ap(lo, i, "GMV ngày 14/12 của Shop A là 9999", x("so", D1 | {"ten": "Shop A"}, truong="gmv", cum="9999"))
                    self.go_ap(lo, i, "các ngày còn lại là tiền MYR", x("cach_doc", cho, tien="MYR"))
                    if con := [q["id"] for q in self.xem(lo)["cau"] if q["con_lai"]]:          # bảng ngang: Shop B còn hỏi
                        self.go_ap(lo, con[0], "là tiền MYR", x("cach_doc", tien="MYR"))
                    so = self.gmv(lo)
                    self.assertEqual((so[NGAY[0]], so[NGAY[1]]), (9999, 1100 if kieu == "thường" else 1000))

    def test_sua_cach_hieu(self):
        """Đã để chờ, đã bỏ ngày 14, trả lời xong; "Sửa cách hiểu" gõ "là Shop B" cho cả phần: ngày 14 không trở lại; nêu đúng ngày 14 thì trở lại."""
        for goc, y in (CHO, BO):
            with self.subTest(goc=goc):
                self.moi()
                lo = self.tep("thường", "CH8")
                i = self.cau_ma(lo, "CH8")
                self.go_ap(lo, i, goc, y)
                self.go_ap(lo, i, "các ngày còn lại là Shop A", x("shop", {"con_lai": True}, shop="Shop A"))
                m = self.go_ap(lo, None, "là Shop B", x("shop", shop="Shop B"))
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                self.assertEqual({n for s, n, f in self.so_kho() if f == "gmv"}, {*NGAY[1:]})
        self.moi()
        lo = self.tep("thường", "CH8")
        i = self.cau_ma(lo, "CH8")
        self.go_ap(lo, i, *BO)
        self.go_ap(lo, i, "các ngày còn lại là Shop A", x("shop", {"con_lai": True}, shop="Shop A"))
        self.go_ap(lo, None, "ngày 14/12 là Shop A", x("shop", D1, shop="Shop A"))
        self.assertEqual({*self.gmv(lo)}, {*NGAY})

    def test_sua_cach_hieu_lay_lai_ngay_da_cho(self):
        """Để chờ, bỏ ngày 14, 02 ngày kia là Shop A; "Sửa cách hiểu" nêu đúng ngày 14: lấy lại được. Bảng có 02 shop mà không nêu shop nào thì hỏi, không lấy số của Shop B ghi vào Shop A."""
        for kieu in KIEU:
            for goc, y in (CHO, BO):
                for neu in (False, True):
                    with self.subTest(kieu=kieu, goc=goc, neu=neu):
                        self.moi()
                        lo = self.tep(kieu, "CH8")
                        i = self.cau_ma(lo, "CH8")
                        self.go_ap(lo, i, goc, y)
                        self.go_ap(lo, i, "các ngày còn lại là Shop A", x("shop", {"con_lai": True}, shop="Shop A"))
                        if kieu == "ngang" and not neu:          # KT-0129-200: hỏi ngay là shop nào, không nhận rồi mới hỏi trùng
                            t = self.go_y(lo, "ngày 14/12 là Shop A", [x("shop", D1, shop="Shop A")], phan="p1")
                            self.assertEqual((t["trangthai"], t["hoi"]["goi_y"]), ("hoi_lai", ["Tiệm X", "Shop B"]))
                            continue
                        self.go_ap(lo, None, "ngày 14/12 của Tiệm X là Shop A" if neu else "ngày 14/12 là Shop A", x("shop", D1 | ({"ten": "Tiệm X"} if neu else {}), shop="Shop A"))
                        so = self.gmv(lo)
                        self.assertEqual(({*so}, so[NGAY[0]]), ({*NGAY}, 1000))
                        if kieu == "ngang":
                            self.assertEqual({n: v[1] // 100 for (s, n, f), v in self.so_kho().items() if s == "S2"}, dict.fromkeys(NGAY, 2000))

    def test_lay_lai_hang_da_bo(self):
        """Gõ "lấy lại các hàng đã bỏ", không nêu ngày: ngày 14 trở lại, vì chính câu đó nói về hàng đã bỏ."""
        self.moi()
        lo = self.tep("thường", "CH4")
        i = self.cau_ma(lo, "CH4")
        self.go_ap(lo, i, *BO)
        self.tra(lo, i, "cham")
        self.go_ap(lo, None, "lấy lại các hàng đã bỏ", x("hang", lay=True))
        for q in self.xem(lo)["cau"]:
            if q["con_lai"]:
                self.tra(lo, q["id"], "cham")
        self.assertEqual({*self.gmv(lo)}, {*NGAY})

    def test_de_ai_khop_man(self):
        """Đã để chờ, đã bỏ ngày 14: đề gửi AI nêu đúng số dòng, khoảng ngày còn hỏi như màn; ngày 14 ở phần đã nói tới."""
        goc_ham = dichcau._dang_hoi
        for kieu in KIEU:
            for goc, y in (CHO, BO):
                with self.subTest(kieu=kieu, goc=goc):
                    self.moi()
                    lo, de = self.tep(kieu, "CH8"), []
                    i = self.cau_ma(lo, "CH8")
                    self.go_ap(lo, i, goc, y)
                    con = next(q["con_lai"] for q in self.xem(lo)["cau"] if q["id"] == i)
                    with mock.patch.object(dichcau, "_dang_hoi", lambda *a: de.append(goc_ham(*a)) or de[-1]):
                        self.go_y(lo, "các ngày còn lại là Shop A", [x("shop", {"con_lai": True}, shop="Shop A")], cau=i)
                    self.assertEqual((con, int(re.search(r"ĐANG HỎI: (\d+) dòng", de[0])[1])), (2, 2))
                    self.assertIn(f"kỳ từ {NGAY[1]} tới {NGAY[2]}", de[0])
                    self.assertIn("ĐÃ NÓI TỚI", de[0])

    def test_bo_o_sua_cach_hieu(self):
        """Bỏ ngày 14 ở "Sửa cách hiểu" rồi mới trả lời câu tên shop cho cả tệp: ngày 14 vẫn ở ngoài."""
        for goc, y in (CHO, BO):
            with self.subTest(goc=goc):
                self.moi()
                lo = self.tep("thường", "CH8")
                self.go_ap(lo, None, goc, y)
                self.go_ap(lo, self.cau_ma(lo, "CH8"), "đều là Shop A", x("shop", shop="Shop A"))
                self.assertEqual({*self.gmv(lo)}, {*NGAY[1:]})

    def test_neu_dich_danh_thi_lay_lai(self):
        """Nêu đúng ngày đã để chờ, đã bỏ: lấy lại ngày đó."""
        for kieu in KIEU:
            for goc, y in (CHO, BO):
                with self.subTest(kieu=kieu, goc=goc):
                    self.moi()
                    lo = self.tep(kieu, "CH8")
                    i = self.cau_ma(lo, "CH8")
                    self.go_ap(lo, i, goc, y)
                    self.go_ap(lo, i, "ngày 14/12 tới 16/12 là Shop A", x("shop", CA, shop="Shop A"))
                    self.assertEqual({*self.gmv(lo)}, {*NGAY})


class KiemHaiCau(ogo.NenOgo):
    so_kho = KiemGiuDong.so_kho

    def buoc(self, lo, ma, goc, *y):
        t = self.go(lo, goc, ogo.tt(*y), ma=ma)
        self.assertEqual(t["trangthai"], "cho_ap", (goc, t["hoi"], t["loi_ma"]))
        return self.ap(lo, self.xem(lo)["tudo"])

    def ngay(self, lo):
        self.ghi(lo)
        return {n[-2:] for _, n, f in self.so_kho() if f == "gmv"}

    def test_cau_khac(self):
        """Để chờ ngày 16 ở câu tên shop rồi trả lời câu đó và câu 02 bảng lệch: ngày 16 vẫn chờ."""
        lo = self.nap_trang(("T1", bang_ban((14, 15, 16), "Tiệm X", 1)), ("T2", bang_ban((15, 16, 17), "Tiệm X", 2)))
        ma = [q["ma"] for q in self.xem(lo)["cau"]]
        self.assertIn("CH8", ma)
        k = {"tu": "2026-12-16", "den": "2026-12-16"}
        self.buoc(lo, "CH8", "ngày 16/12 để chờ", x("de_cho", k))
        self.buoc(lo, "CH8", "các ngày còn lại là Shop A", x("shop", {"con_lai": True}, shop="Shop A"))
        self.buoc(lo, "CH16", "bỏ ngày 15/12 ở trang T2", x("hang", {"trang": "T2", "tu": "2026-12-15", "den": "2026-12-15"}, lay=False))
        self.assertEqual(self.ngay(lo), {"14", "15", "17"})


del NenBang
