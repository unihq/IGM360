"""TD-e (0.12.9; QĐ915, QĐ931, QĐ956, QĐ998): số gõ thay được xét lại theo đơn vị, loại tiền, nghĩa cột đang dùng, nên gõ số trước hay trả lời câu kia trước đều ra như nhau; câu đã trả lời
không bị hỏi lại vì 01 số khác được gõ thay. Số bịa, tên giả, AI giả, 0 mạng."""
import json

from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129m4_haitien import KiemHaiTien
from kiemthu.ban0129.test_t129m4_lechcot import KiemLechCot
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129tdc_thu import hang, ngay, x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from kiemthu.ban0129.test_t129tde_nhan import KiemNhan
from kiemthu.ban0129.test_t129tde_sotay import KiemSoTay
from maychu.hethong import doctep

NGHIN, DU = x("cach_doc", he_so=1000), x("cach_doc", he_so=1)
SO90 = x("so", hang(2), truong="gmv", cum="s2")


class NenXet(KiemLechCot, KiemHaiTien, NenGop, KiemSoTay, KiemNhan):
    def nap3(self, ten="GMV (nghìn RM)", so=100, shop="Shop A", **k):
        return self.nap_gop(("T", [[f"2026-12-{n}", shop, so, 5] for n in (14, 15, 16)]), td=["Ngày", "Shop", ten, "Số đơn"], truong=("ngay", "shop", "gmv", "so_don"), nho=True, **k)

    def cau(self, m, ma, ly=None):
        return [q for q in m["cau"] if q["ma"] == ma and (ly is None or q["ly"] == ly)]

    def sua(self, lo, goc, *ds, ra="cho_ap", **k):
        t = self.go(lo, goc, tt(*ds), **(k or {"phan": "p1"}))
        self.assertEqual(t["trangthai"], ra, (goc, t["hoi"], t["loi_ma"]))
        return self.ap(lo, t) if ra == "cho_ap" else t

    def xong(self, lo, m=None):
        """Trả lời "đúng" các câu số lệch cỡ còn lại rồi ghi → GMV từng ngày."""
        for q in self.cau(m or self.xem(lo), "CH11"):
            if not q["traloi"] or q["con_lai"]:
                self.tra(lo, q["id"], "dung")
        self.ghi(lo)
        return {n: v for (_, n, _), v in self.so("gmv").items()}


class KiemXetLai(NenXet):
    def test_don_vi_hai_thu_tu(self):
        for goc, muc in (("GMV hàng 2 là 90 nghìn", 9000000), ("GMV hàng 2 là 90 MYR", 9000)):
            for truoc in (True, False):
                with self.subTest(goc=goc, go_truoc=truoc):
                    self.doCleanups(); self.setUp()
                    lo = self.nap3()
                    dv = lambda: self.tra(lo, self.cau(self.xem(lo), "CH14")[0]["id"], 1000)
                    None if truoc else dv()
                    m = self.sua(lo, goc, SO90)
                    m = dv() if truoc else m
                    self.assertEqual(self.xong(lo, m), {14: muc, 15: 10000000, 16: 10000000})

    def test_so_tran_hai_thu_tu(self):
        """ "90" khi cột theo nghìn, chưa rõ hoặc đang để chờ đơn vị: AI hỏi lại, không nhận."""
        for chon in (None, 1000, "de_cho"):
            with self.subTest(chon=chon):
                self.doCleanups(); self.setUp()
                lo = self.nap3()
                if chon:
                    self.tra(lo, self.cau(self.xem(lo), "CH14")[0]["id"], chon)
                self.assertEqual(self.sua(lo, "GMV hàng 2 là 90", SO90, ra="loi")["loi_ma"], "chua_hieu")
        self.doCleanups(); self.setUp()
        lo = self.nap3()
        self.tra(lo, self.cau(self.xem(lo), "CH14")[0]["id"], 1)
        self.assertEqual(self.xong(lo, self.sua(lo, "GMV hàng 2 là 90", SO90)), {14: 9000, 15: 10000, 16: 10000})

    def test_doi_don_vi_sau_khi_go(self):
        """Đã nhận "90", sau đó đổi đơn vị sang nghìn: chỉ ô đó hỏi lại; gõ rõ thì hết; để chờ thì số đơn và ngày khác vẫn ghi."""
        for cach in ("go", "cho"):
            with self.subTest(cach=cach):
                self.doCleanups(); self.setUp()
                lo = self.nap3("GMV (RM)")
                self.sua(lo, "GMV hàng 2 là 90", SO90)
                m = self.sua(lo, "số ghi theo nghìn", NGHIN)
                q, = self.cau(m, "CH12")
                self.assertEqual((q["ly"], q["so_dong"]), ("don_vi_khac", 1))
                if cach == "go":
                    m = self.sua(lo, "GMV hàng 2 là 90 nghìn", SO90, cau=q["id"])
                    self.assertEqual(self.xong(lo, m), {14: 9000000, 15: 10000000, 16: 10000000})
                else:
                    self.assertEqual(self.xong(lo, self.tra(lo, q["id"], "de_cho")), {15: 10000000, 16: 10000000})
                    self.assertEqual(self.so("so_don")["S1", 14, "so_don"], 5)

    def test_nut_doi_don_vi(self):
        """Đổi đơn vị sau khi gõ "90": câu hỏi lại nêu số đã gõ, đơn vị mới và 02 nút; bấm nút là xong, sổ sửa tay ghi đúng số đó, "Đổi" thì hỏi lại."""
        for ma, muc, chu in (("go_du", 9000, "90 MYR"), ("go_theo", 9000000, "90 nghìn MYR")):
            with self.subTest(ma=ma):
                self.doCleanups(); self.setUp()
                lo = self.nap3("GMV (RM)")
                self.sua(lo, "GMV hàng 2 là 90", SO90)
                q, = self.cau(self.sua(lo, "số ghi theo nghìn", NGHIN), "CH12")
                dl = q["dulieu"]
                self.assertEqual(([y["ma"] for y in q["chon"]], dl["lai"], dl["so_o"], dl["cot_go"]), (["go_du", "go_theo", "de_cho"], {"he_so": 1000}, 1, ["C"]))
                self.assertEqual([(y["hang"], y["ten"], y["cu"]["so"], y["moi"]["so"]) for y in dl["so_go"]], [(2, "Shop A", 10000, 9000)])
                khac = {"go_du": "go_theo", "go_theo": "go_du"}[ma]
                for bam in (ma, None, khac, ma):
                    m = self.tra(lo, q["id"], bam)
                    self.assertEqual([(y["con_lai"], (y["traloi"] or {}).get("chon")) for y in self.cau(m, "CH12")], [(1, None) if bam is None else (0, "tudo")])
                i, = self.cau(m, "CH12")[0]["traloi"]["them"]["tudo"]
                self.assertEqual(sum(len(y.get("so") or ()) for y in m["da_go"].values()), 1)          # 01 ô, 01 dòng: số gõ trước đã thay thì không nêu
                self.assertNotIn("GMV hàng 2 là 90", [m["da_go"][j]["goc"] for p in m["phan"] for j in p["sua"] or ()])
                self.assertEqual((m["da_go"][i]["goc"], [(y["cu"]["so"], y["moi"]["so"]) for y in m["da_go"][i]["so"]]), (chu, [(10000000, muc)]), "số trong tệp theo đơn vị đang dùng, như Kho sạch")
                self.assertEqual(self.xong(lo, m), {14: muc, 15: 10000000, 16: 10000000})
                self.assertEqual([y[:3] for y in self.dau()], [(10000000, None, muc)])

    def test_so_trong_tep_theo_don_vi_dang_dung(self):
        """Đơn vị đổi sau khi gõ số: "Trong tệp" ở dòng câu đã gõ và ở phần lưu câu gõ theo đơn vị cột đang dùng, giống sổ sửa tay của Kho sạch (QĐ1005). Số đã rõ đơn vị nên không phải hỏi lại."""
        for doi, cu in ((None, 10000), (NGHIN, 10000000), (x("cach_doc", he_so=1000000), 10000000000)):
            with self.subTest(cu=cu):
                self.doCleanups(); self.setUp()
                lo = self.nap3("GMV (RM)")
                m = self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                i = next(iter(m["da_go"]))
                m = self.sua(lo, "số ghi theo đơn vị khác", doi) if doi else m
                self.assertEqual([(y["cu"], y["moi"]) for y in m["da_go"][i]["so"]], [({"tien": "MYR", "so": cu}, {"tien": "MYR", "so": 9000})])
                self.xong(lo, m)
                self.assertEqual([y[:3] for y in self.dau()], [(cu, None, 9000)])
                luu = self.sql("Dulieu_Chinh", "SELECT giatri_moi FROM dieuchinh WHERE bang = 'lonap' AND truong = 'traloi_tudo' AND con_hieuluc = 1 AND dong_id = ?", lo)
                self.assertEqual([y["cu"] for t, in luu for y in json.loads(t).get("so") or ()], [{"tien": "MYR", "so": cu}])

    def test_so_go_truoc_khi_ro_loai_tien(self):
        """Gõ "90" khi tệp chưa rõ loại tiền: màn nêu 100.000 → 90, không nhân 100; trả lời loại tiền rồi thì nêu theo loại tiền đó, đúng số ghi vào Kho sạch."""
        for tien, le in (("MYR", 100), ("VND", 1)):
            with self.subTest(tien):
                self.doCleanups(); self.setUp()
                lo = self.nap3("GMV", so=100000)
                t = self.go(lo, "GMV hàng 2 là 90", tt(SO90), phan="p1")
                the, = [" ".join(chu(ve(self.xem(lo), gon, viec="const t = VAO.v.t; console.log(JSON.stringify(cnaBgGo(VAO.d, t.so_doi) + cnaTdThu(VAO.d, {}, t)))", t=t))) for gon in (False,)]
                self.assertIn("100.000,00", the)
                self.assertNotRegex(the, r"10\.000\.000|9\.000")
                m = self.ap(lo, t)
                self.assertRegex(" ".join(chu(ve(m))), r"100\.000,00 → 90,00")
                for _ in range(4):
                    if q := next((q for q in m["cau"] if q["con_lai"]), None):
                        m = self.tra(lo, q["id"], tien if q["ma"] == "CH3" else q["chon"][0]["ma"])
                cap = {"tien": tien, "so": 100000 * le}, {"tien": tien, "so": 90 * le}
                self.assertEqual([(y["cu"], y["moi"]) for z in m["da_go"].values() for y in z.get("so") or ()], [cap])
                self.ghi(lo)
                self.assertEqual([y[:3] for y in self.dau()], [(cap[0]["so"], None, cap[1]["so"])])

    def test_so_trong_tep_cau_go_ca_don_vi(self):
        """01 câu gõ vừa đổi đơn vị vừa thay số: bảng tính thử, dòng câu đã gõ và sổ sửa tay cùng nêu số trong tệp theo đơn vị mới."""
        lo = self.nap3("GMV (RM)")
        t = self.go(lo, "số ghi theo nghìn, GMV hàng 2 là 90 MYR", tt(NGHIN, SO90), phan="p1")
        self.assertEqual([(y["cu"]["so"], y["moi"]["so"]) for y in t["so_doi"]], [(10000000, 9000)])
        m = self.ap(lo, t)
        self.assertEqual([(y["cu"]["so"], y["moi"]["so"]) for z in m["da_go"].values() for y in z.get("so") or ()], [(10000000, 9000)])
        self.xong(lo, m)
        self.assertEqual([y[:3] for y in self.dau()], [(10000000, None, 9000)])

    def test_nut_doi_nghia_cot(self):
        """Đổi nghĩa cột sau khi gõ "90" cho GMV: nút giữ GMV, hoặc chuyển số đó sang nghĩa mới của cột."""
        for ma, gmv, huy in (("go_giu", {14: 9000}, {14: 10000, 15: 10000, 16: 10000}), ("go_doi", {}, {14: 9000, 15: 10000, 16: 10000})):
            with self.subTest(ma=ma):
                self.doCleanups(); self.setUp()
                lo = self.nap3("Tiền bán (RM)")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                q, = self.cau(self.sua(lo, "cột C là giá trị hủy", x("nghia_cot", {}, cot="C", truong="giatri_huy")), "CH12")
                self.assertEqual(([y["ma"] for y in q["chon"]], q["dulieu"]["lai"], q["dulieu"]["cot_go"]), (["go_giu", "go_doi", "de_cho"], {"truong": "giatri_huy"}, ["C"]))
                m = self.tra(lo, q["id"], ma)
                self.assertEqual([y["con_lai"] for y in self.cau(m, "CH12")], [0])
                self.assertEqual(self.xong(lo, m), gmv)
                self.assertEqual({n: v for (_, n, _), v in self.so("giatri_huy").items()}, huy)

    def test_nut_doi_nghia_khi_cot_khac_la_gmv(self):
        """Cột C nay là giá trị hủy, cột E nay là GMV: chuyển số đã gõ sang giá trị hủy thì GMV sửa tay ở tệp trước vẫn giữ (QĐ1003), giữ GMV thì "Trong tệp" là số ở cột E;
        đổi đơn vị thì số gõ trần vẫn phải hỏi (QĐ915)."""
        nap = lambda ten, e: self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 5, e] for n in (14, 15, 16)]), td=["Ngày", "Shop", "Tiền bán (RM)", "Số đơn", "Tiền khác (RM)"], truong=("ngay", "shop", "gmv", "so_don", "?"), nho=True, ten=ten)
        for ma, gmv, huy, cu in (("go_doi", 5000, 9000, 10000), ("go_giu", 9000, 10000, 20000)):
            with self.subTest(ma=ma):
                self.doCleanups(); self.setUp()
                lo = self.nap3("Tiền bán (RM)")
                self.xong(lo, self.sua(lo, "GMV hàng 2 là 50 MYR", x("so", hang(2), truong="gmv", cum="s2")))
                lo = nap("b.xlsx", 200)
                for q in self.cau(self.xem(lo), "CH2"):
                    self.tra(lo, q["id"], "de_cho")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                nghia = lambda c, f: x("nghia_cot", {}, cot=c, truong=f)
                q, = self.cau(self.sua(lo, "cột C là giá trị hủy, cột E là GMV", nghia("C", "giatri_huy"), nghia("E", "gmv")), "CH12", "cot_khac")
                self.assertEqual([y["ma"] for y in q["chon"]], ["go_giu", "go_doi", "de_cho"])
                m = self.tra(lo, q["id"], ma)
                i, = self.cau(m, "CH12")[0]["traloi"]["them"]["tudo"]
                self.assertEqual([(y["truong"], y["cu"]["so"], y["moi"]["so"]) for y in m["da_go"][i]["so"]], [("gmv" if ma == "go_giu" else "giatri_huy", cu, 9000)])
                self.assertEqual((self.xong(lo, m)[14], {n: v for (_, n, _), v in self.so("giatri_huy").items()}[14]), (gmv, huy))

    def test_nut_doi_nghia_thi_cot_kia_ve_so_trong_tep(self):
        """Tệp đầu, chưa có số nào ở Kho sạch: số gõ chuyển sang giá trị hủy thì GMV của dòng đó về đúng số ở cột nay là GMV (QĐ1005). Ô đó là chữ thì hỏi, không bỏ trống lặng lẽ."""
        for o, ds, gmv, huy in ((200, ("go_doi",), 20000, 9000), (200, ("go_giu",), 9000, 10000), (200, ("go_giu", "go_doi"), 20000, 9000), (200, ("go_doi", None, "go_giu"), 9000, 10000), (200, ("go_doi", "de_cho", "go_doi"), 20000, 9000), ("20O", ("go_doi",), None, 9000)):
            with self.subTest(o=o, ds=ds):
                self.doCleanups(); self.setUp()
                lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 5, o if n == 14 else 200] for n in (14, 15, 16)]), td=["Ngày", "Shop", "Tiền bán (RM)", "Số đơn", "Tiền khác (RM)"], truong=("ngay", "shop", "gmv", "so_don", "?"))
                for q in self.cau(self.xem(lo), "CH2"):
                    self.tra(lo, q["id"], "de_cho")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                nghia = lambda c, f: x("nghia_cot", {}, cot=c, truong=f)
                q, = self.cau(self.sua(lo, "cột C là giá trị hủy, cột E là GMV", nghia("C", "giatri_huy"), nghia("E", "gmv")), "CH12", "cot_khac")
                for ma in ds:
                    m = self.tra(lo, q["id"], ma)
                    kq = json.loads(doctep._doc_viec(lo, self.dl)[1])
                    self.assertEqual(doctep.tinh_tu_tep(lo, kq, kq["traloi"], doctep._shop(self.dl), {"vaitro": "chu"}, self.dl)["goi"], kq["goi"], "phần đã lưu phải đúng với tệp sau mỗi lần bấm")
                if gmv is None:
                    self.assertEqual([(y["ma"], y["so_dong"]) for y in m["cau"] if not y["traloi"]], [("CH12", 1)])
                    continue
                self.assertEqual([(y["truong"], y["moi"]["so"]) for z in m["da_go"].values() for y in z.get("so", ())], [("gmv" if ds[-1] == "go_giu" else "giatri_huy", 9000)])
                self.assertEqual((self.xong(lo, m), {n: v for (_, n, _), v in self.so("giatri_huy").items()}), ({14: gmv, 15: 20000, 16: 20000}, {14: huy, 15: 10000, 16: 10000}))

    def test_ghi_lai_giu_cau_o_loi_lo_ra_khi_chuyen_so(self):
        """KT-0129-154: chuyển số đã gõ sang giá trị hủy, ô GMV lộ ra là chữ nên hỏi thêm và gõ 250. Mở lại, ghi lại mà không đổi gì: đủ 02 câu trả lời, không hỏi lại, số giữ nguyên (QĐ931)."""
        nghia = lambda c, f: x("nghia_cot", {}, cot=c, truong=f)
        for cuoi in ("250", "de_cho"):
            with self.subTest(cuoi):
                self.doCleanups(); self.setUp()
                lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 5, "20O" if n == 14 else 200] for n in (14, 15, 16)]), td=["Ngày", "Shop", "Tiền bán (RM)", "Số đơn", "Tiền khác (RM)"], truong=("ngay", "shop", "gmv", "so_don", "?"))
                for q in self.cau(self.xem(lo), "CH2"):
                    self.tra(lo, q["id"], "de_cho")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                q, = self.cau(self.sua(lo, "cột C là giá trị hủy, cột E là GMV", nghia("C", "giatri_huy"), nghia("E", "gmv")), "CH12", "cot_khac")
                loi, = [y for y in self.tra(lo, q["id"], "go_doi")["cau"] if not y["traloi"]]
                if cuoi == "de_cho":
                    self.tra(lo, loi["id"], cuoi)
                else:
                    self.sua(lo, "GMV hàng 2 là 250 MYR", x("so", hang(2), truong="gmv", cum="s2"), cau=loi["id"])
                so = lambda: (self.so("gmv"), self.so("giatri_huy"))
                tl = lambda: sorted((y["id"], (y["traloi"] or {}).get("chon"), y["con_lai"]) for y in self.xem(lo)["cau"])
                self.xong(lo)
                truoc = so(), tl()
                self.assertEqual({n: v for (_, n, _), v in truoc[0][0].items()}, {14: 25000, 15: 20000, 16: 20000} if cuoi == "250" else {15: 20000, 16: 20000})
                for _ in range(2):
                    self.ghi(lo, ghi_lai=True)
                    self.assertEqual((so(), tl()), truoc)

    def test_nut_doi_y_nhieu_lan(self):
        """Đổi qua lại giữa chuyển số, giữ GMV, để chờ: kết quả chỉ theo lần bấm cuối, số đã gõ không nằm ở cả 02 chỉ số (QĐ1005)."""
        for ds, gmv, huy in ((("go_doi", "go_giu"), 9000, 10000), (("go_giu", "go_doi"), 5000, 9000), (("go_doi", None, "go_giu"), 9000, 10000), (("go_doi", "de_cho"), 5000, 10000),
                             (("go_doi", "go_giu", "go_doi"), 5000, 9000)):
            with self.subTest(ds):
                self.doCleanups(); self.setUp()
                lo = self.nap3("Tiền bán (RM)")
                self.xong(lo, self.sua(lo, "GMV hàng 2 là 50 MYR", x("so", hang(2), truong="gmv", cum="s2")))
                lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 5, 200] for n in (14, 15, 16)]), td=["Ngày", "Shop", "Tiền bán (RM)", "Số đơn", "Tiền khác (RM)"], truong=("ngay", "shop", "gmv", "so_don", "?"), nho=True, ten="b.xlsx")
                for q in self.cau(self.xem(lo), "CH2"):
                    self.tra(lo, q["id"], "de_cho")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                nghia = lambda c, f: x("nghia_cot", {}, cot=c, truong=f)
                q, = self.cau(self.sua(lo, "cột C là giá trị hủy, cột E là GMV", nghia("C", "giatri_huy"), nghia("E", "gmv")), "CH12", "cot_khac")
                for ma in ds:
                    m = self.tra(lo, q["id"], ma)
                    self.assertEqual([y["ma"] for y in self.cau(m, "CH12")[0]["chon"]], ["go_giu", "go_doi", "de_cho"])
                self.assertEqual((self.xong(lo, m)[14], {n: v for (_, n, _), v in self.so("giatri_huy").items()}[14]), (gmv, huy))

    def test_nut_doi_nghia_khong_dung_chung(self):
        """Dòng đã có số gõ cho nghĩa mới, hoặc cột nay là số đếm mà số gõ kèm loại tiền: không có nút chuyển nghĩa, chỉ giữ chỉ số đã nói hoặc gõ câu khác."""
        for truoc, moi in ((x("so", hang(2), truong="giatri_huy", cum="s2"), "giatri_huy"), (None, "don_huy")):
            with self.subTest(moi=moi):
                self.doCleanups(); self.setUp()
                lo = self.nap3("Tiền bán (RM)")
                self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
                m = self.sua(lo, "cột C là nghĩa khác", x("nghia_cot", {}, cot="C", truong=moi))
                if truoc:
                    m = self.sua(lo, "Giá trị hủy hàng 2 là 12 MYR", truoc)
                q, = self.cau(m, "CH12", "cot_khac")
                self.assertEqual(([y["ma"] for y in q["chon"]], q["dulieu"]["lai"]), (["go_giu", "de_cho"], None))

    def test_nut_hai_so(self):
        """Gõ 02 số rồi đổi đơn vị: 01 câu nêu đủ 02 số, 01 lần bấm áp cho cả 02; đổi đơn vị lần nữa thì hỏi lại."""
        lo = self.nap3("GMV (RM)")
        self.sua(lo, "GMV hàng 2 là 90", SO90)
        self.sua(lo, "GMV hàng 3 là 85", x("so", hang(3), truong="gmv", cum="s2"))
        q, = self.cau(self.sua(lo, "số ghi theo nghìn", NGHIN), "CH12")
        self.assertEqual((q["so_dong"], [y["moi"]["so"] for y in q["dulieu"]["so_go"]]), (2, [9000, 8500]))
        m = self.tra(lo, q["id"], "go_theo")
        m = self.sua(lo, "GMV hàng 3 là 70 MYR", x("so", hang(3), truong="gmv", cum="s2"))          # gõ lại 01 trong 02 số
        self.assertEqual(sorted((y["hang"], y["moi"]["so"]) for z in m["da_go"].values() for y in z.get("so") or ()), [(2, 9000000), (3, 7000)])
        self.assertEqual(self.xong(lo, m), {14: 9000000, 15: 7000, 16: 10000000})

    def test_bang_moi_chi_so_mot_hang(self):
        """Bảng ghi tên chỉ số theo hàng: chỉ chỉ số theo nghìn mới hỏi lại số trần, chỉ số ghi đủ ở cùng dòng vẫn nhận."""
        nhan = ({"nhan": "GMV (nghìn RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Hủy (RM)", "truong": "giatri_huy", "kieu": "tien"})
        lo = self.nap_nhan(*(y for n in (14, 15) for y in ((n, "Shop A", nhan[0]["nhan"], 100), (n, "Shop A", nhan[1]["nhan"], 3))), nhan=nhan)
        self.sua(lo, "GMV hàng 2 là 90", SO90, ra="loi")
        self.sua(lo, "Hủy hàng 2 là 7", x("so", hang(2), truong="giatri_huy", cum="s2"))
        self.sua(lo, "GMV hàng 2 là 90 nghìn", SO90)
        self.assertEqual(self.xong(lo, self.tra(lo, self.cau(self.xem(lo), "CH14")[0]["id"], 1000)), {14: 9000000, 15: 10000000})
        self.assertEqual(self.so("giatri_huy")["S1", 14, "giatri_huy"], 700)

    def test_doi_nghia_cot_sau_khi_go(self):
        lo = self.nap3("Tiền bán (RM)")
        self.sua(lo, "GMV hàng 2 là 90 MYR", SO90)
        m = self.sua(lo, "cột C là giá trị hủy", x("nghia_cot", {}, cot="C", truong="giatri_huy"))
        self.assertEqual([(q["ly"], q["so_dong"]) for q in self.cau(m, "CH12")], [("cot_khac", 1)])

    def test_loai_tien_da_tra_loi_khong_hoi_lai(self):
        """Tệp ghi VND, shop khai MYR, đã chọn VND: gõ số đơn, gõ GMV, để chờ 01 ngày đều không hỏi lại câu loại tiền."""
        for goc, d, muc in (("số đơn hàng 2 là 7", x("so", hang(2), truong="so_don", cum="s2"), 2000000), ("GMV hàng 2 là 1.500.000", SO90, 1500000), ("hàng 2 để chờ", x("de_cho", hang(2)), None)):
            with self.subTest(goc=goc):
                self.doCleanups(); self.setUp()
                lo = self.nap3("GMV (VND)", 2000000, "Shop B")
                q, = self.cau(self.xem(lo), "CH3")
                self.tra(lo, q["id"], "VND")
                m = self.sua(lo, goc, d)
                self.assertEqual([q["id"] for q in self.cau(m, "CH3") if not q["traloi"]], [])
                self.assertEqual(self.xong(lo, m), {k: v for k, v in {14: muc, 15: 2000000, 16: 2000000}.items() if v})

    def test_so_lech_da_xac_nhan_khong_hoi_lai(self):
        """Đã bấm "đúng" ở câu số lệch cỡ, rồi gõ thay 01 ngày hoặc để chờ 01 ngày: các ngày còn lại không hỏi lại."""
        for goc, d in (("quảng cáo ngày 01 là 50 RM", x("so", ngay(1), truong="qc_chung", cum="s2")), ("ngày 01 để chờ", x("de_cho", ngay(1))), ("Hủy ngày 01 là 3 RM", x("so", ngay(1), truong="giatri_huy", cum="s2"))):
            with self.subTest(goc=goc):
                self.moi()
                self.cu(gmv=5000, huy=90, qc=400)
                lo, m = self.nap_ngay(("12-01", "12-02", "12-03"), 5000, 90, 10, ten="b.csv")
                self.tra(lo, self.cau(m, "CH11")[0]["id"], "dung")
                m = self.sua(lo, goc, d)
                self.assertEqual(len([q for q in self.cau(m, "CH11") if not q["traloi"] or q["con_lai"]]), 0)

    def test_go_mot_ngay_ngay_khac_van_hoi(self):
        """04 ngày lệch 40 lần, gõ thay 01 ngày: 03 ngày còn lại vẫn hỏi (QĐ990)."""
        self.cu(gmv=5000, huy=90, qc=400)
        lo, m = self.nap_ngay([f"12-0{n}" for n in range(1, 5)], 5000, 90, 10, ten="b.csv")
        q, = self.cau(m, "CH11")
        m = self.sua(lo, "quảng cáo ngày 01 là 400 RM", x("so", ngay(1), truong="qc_chung", cum="s2"), cau=q["id"])
        self.assertEqual([y["con_lai"] for y in self.cau(m, "CH11")], [3])

    def test_tep_sau_nho_don_vi(self):
        """Tệp sau tự theo đơn vị đã nhớ: "90" vẫn hỏi lại, "90 nghìn" thì nhận."""
        lo = self.nap3()
        self.xong(lo, self.tra(lo, self.cau(self.xem(lo), "CH14")[0]["id"], 1000))
        lo = self.nap3(so=101)
        self.assertEqual(self.sua(lo, "GMV hàng 2 là 90", SO90, ra="loi")["loi_ma"], "chua_hieu")
        self.assertEqual(self.xong(lo, self.sua(lo, "GMV hàng 2 là 90 nghìn", SO90)), {14: 9000000, 15: 10100000, 16: 10100000})

    def test_lay_lai_so_trong_tep(self):
        """QĐ1003: tệp sau khác số sửa tay thì giữ số sửa tay; gõ "lấy số trong tệp" ở "Sửa cách hiểu" thì về số của tệp, hết dấu; ghi lại vẫn vậy."""
        a = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        self.ghi(self.go_so(a, "GMV hàng 2 là 90 RM", 2) and a)
        b = self.nap_doc((15, "Shop A", 120, 4), (16, "Shop A", 200, 5), ten="b.csv")
        self.sua(b, "lấy lại số trong tệp", x("lay_so_tep", hang(2), truong="gmv"))
        for lai in ({}, {"ghi_lai": True}):
            self.ghi(b, **lai)
            self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau()), (12000, []))

    def test_de_cho_mot_cot_kem_so_go_cung_dong(self):
        """QĐ1005, QĐ956: "Hủy để chờ, quảng cáo ngày 01 là 400": 02 ý khác cột ở cùng dòng đều nhận; cùng 01 cột thì trái nhau, hỏi lại."""
        cho = x("de_cho", {"cot": "E"})
        for f, ra in (("qc_chung", "cho_ap"), ("giatri_huy", "loi")):
            with self.subTest(truong=f):
                self.moi()
                self.cu(gmv=5000, huy=90, qc=400)
                lo, m = self.nap_ngay(("12-01", "12-02"), 5000, 3, 10, ten="b.csv")
                self.sua(lo, "Hủy để chờ, ngày 01 là 400 RM", cho, x("so", ngay(1), truong=f, cum="s2"), ra=ra, cau=self.cau(m, "CH11")[0]["id"])

    def con(self, m, ma):
        return {q["id"].rpartition(":")[2]: q["con_lai"] for q in self.cau(m, ma)}

    def test_hai_cot_chua_ro_tra_loi_tung_cau(self):
        """QĐ931: 02 cột chưa rõ ở cùng các hàng là 02 câu: trả lời câu nào thì câu đó hết hỏi, câu kia còn nguyên; đủ 02 câu thì ghi đúng cả 02 cột."""
        hoan = (x("nghia_cot", cot="D", truong="giatri_hoan"), NGHIN)
        huy = (x("nghia_cot", cot="E", truong="giatri_huy"), DU)
        for thu_tu in (("D", "E"), ("E", "D")):
            with self.subTest(thu_tu=thu_tu):
                self.doCleanups(); self.setUp()
                lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100000, 30, 7] for n in (14, 15, 16)]), td=["Ngày", "Shop", "GMV (RM)", "DT2", "DT3"], truong=("ngay", "shop", "gmv", "?", "?"))
                self.assertEqual(self.con(self.xem(lo), "CH2"), {"D": 3, "E": 3})
                for n, c in enumerate(thu_tu):
                    i = next(q["id"] for q in self.cau(self.xem(lo), "CH2") if q["id"].endswith(c))
                    m = self.sua(lo, *(("tiền khách trả lại, theo nghìn", *hoan) if c == "D" else ("tiền hủy, ghi đủ", *huy)), cau=i)
                    self.assertEqual(self.con(m, "CH2"), {y: 3 * (y not in thu_tu[:n + 1]) for y in "DE"})
                self.xong(lo, m)
                self.assertEqual([self.so(f)["S1", 14, f] for f in ("gmv", "giatri_hoan", "giatri_huy")], [10000000, 3000000, 700])

    def test_hai_cot_don_vi_hai_o_loi(self):
        """Cùng luật ở câu đơn vị và câu ô lỗi: GMV đã trả lời thì hết, cột kia ở cùng hàng vẫn là câu riêng."""
        lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 3] for n in (14, 15)]), td=["Ngày", "Shop", "GMV (nghìn RM)", "Hoàn (nghìn RM)"], truong=("ngay", "shop", "gmv", "giatri_hoan"), nho=True)
        i, k = (q["id"] for q in self.cau(self.xem(lo), "CH14"))
        m = self.sua(lo, "GMV theo nghìn", x("cach_doc", {"cot": "C"}, he_so=1000), cau=i)
        self.assertEqual([(q["id"], q["con_lai"]) for q in self.cau(m, "CH14") if q["con_lai"]], [(k, 2)])
        self.doCleanups(); self.setUp()
        lo = self.nap_doc((15, "Shop A", -100, 4.5), (16, "Shop A", 200, 5))
        i = next(q["id"] for q in self.cau(self.xem(lo), "CH12") if q["ly"] == "am")
        m = self.sua(lo, "GMV hàng 2 là 90", SO90, cau=i)
        self.assertEqual({q["ly"]: q["con_lai"] for q in self.cau(m, "CH12")}, {"am": 0, "so_le": 1})

    def test_go_lai_o_da_go(self):
        """QĐ1005: gõ lại ô đã gõ thay (tệp này, hoặc tệp trước máy tự dùng lại) thì "Trong tệp" vẫn là chữ, là số của tệp; dấu sửa tay cũng ghi số của tệp."""
        for o, cu, nguon in (("abc", None, None), (-100, {"tien": "MYR", "so": -10000}, -10000), (100, {"tien": "MYR", "so": 10000}, 10000)):
            with self.subTest(o=o):
                self.doCleanups(); self.setUp()
                truoc = None
                for ten, ds, w in (("a.csv", (50, 55), 200), ("b.csv", (60, 65), 210)):
                    lo = self.nap_doc((15, "Shop A", o, 4), (16, "Shop A", w, 5), ten=ten)
                    for n in ds:
                        t = self.go(lo, f"GMV hàng 2 là {n}", tt(SO90), phan="p1")
                        y, = t["so_doi"]
                        self.assertEqual((y["cu"], y.get("chu"), y["moi"]["so"]), (cu, o if o == "abc" else None, n * 100))
                        self.ap(lo, t)
                    self.xong(lo)
                    self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau()), (ds[1] * 100, [(nguon, truoc, ds[1] * 100, lo)]))
                    truoc = ds[1] * 100


for _n in dir(KiemXetLai):
    if _n.startswith("test_") and _n not in KiemXetLai.__dict__:
        setattr(KiemXetLai, _n, None)
del NenXet, KiemLechCot, KiemHaiTien, KiemNhan, KiemSoTay, NenGop
