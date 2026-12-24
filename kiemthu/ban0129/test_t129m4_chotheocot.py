"""Số nằm lại theo câu gõ (KT-0129-204, 205): bỏ câu gõ cũ thì chỉ số chưa rõ chờ, số đã rõ của hàng vẫn ghi (QĐ956); trả lời cột kèm "hàng … để chờ" ở bảng có tên đặt riêng, bảng đứng cạnh thì
áp được; tên chỉ số ghi theo hàng cũng vậy.

AI giả, tệp giả dựng trong bài, 0 mạng, 0 CLI."""
from kiemthu.ban0129 import test_t129sn_c as sn
from kiemthu.ban0129.test_t129sn_c import NGAY, T, hang, x

N = NGAY[:3]
GMV, DON, LA = (1000, 1100, 1200), (5, 6, 7), (11, 12, 13)
TEN = (("GMV (RM)", GMV), ("Số đơn", DON), ("Khoản lạ (RM)", LA))
NHAN = [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Số đơn", "truong": "so_don", "kieu": "so"}]
KIEU = {"ngay": {"kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, "shop": {"kieu": "chu"}, "gmv": {"kieu": "tien"}, "so_don": {"kieu": "so"}}


def cot(dau, *ds):
    return [{"cot": chr(ord(dau) + i), "truong": f} | KIEU[f] for i, f in enumerate(ds)]


def khoi(ds, **k):
    return {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": ds} | k


class KiemChoTheoCot(sn.Nen):
    def so_(self):
        return sorted((k[1][-2:], k[2], v[1]) for k, v in self.so_kho().items())

    def test_cot_moi_ro_kem_hang_de_cho(self):
        BA = ("ngay", "shop", "gmv", "so_don")
        trai = ["Ngày;Shop;GMV (RM);Số đơn", *(f"{n};Shop A;100;5" for n in N)]
        phai = ["Ngày;Shop;GMV (RM);Số đơn;Khoản lạ (RM)", *(f"{n};Shop B;200;6;{g}" for n, g in zip(N, (11, 12, 13)))]
        for ca, dong, kh, c in (
                ("01 bảng", phai, [khoi(cot("A", *BA), ten="phải", cot_dau="A", cot_cuoi="E", hang_cuoi=4)], "E"),
                ("02 bảng cạnh nhau", [f"{a};;{b}" for a, b in zip(trai, phai)], [khoi(cot("A", *BA), ten="trái", cot_dau="A", cot_cuoi="D", hang_cuoi=4),
                                                                                   khoi(cot("F", *BA), ten="phải", cot_dau="F", cot_cuoi="J", hang_cuoi=4)], "J")):
            for y in (x("nghia_cot", {}, cot=c, truong="giatri_hoan"), {"ma": "chon", "chon": "giatri_hoan"}):
                with self.subTest(ca=ca, y=y["ma"]):
                    self.doCleanups()
                    self.setUp()
                    lo, m = self.doc_ct(dong, kh, "a.csv", False)
                    i, = self.hoi(m)
                    t = self.go_y(lo, f"cột {c} là giá trị hoàn, hàng 3 để chờ", [y, x("de_cho", hang(3))], cau=i)
                    self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None))
                    self.ap(lo, t)
                    self.ghi(lo)
                    self.assertEqual([(n, g) for n, f, g in self.so_() if f == "giatri_hoan"], [("14", 1100), ("16", 1300)])

    BANG = {
        "bảng theo cột": (["Ngày;Shop;GMV (RM);Số đơn;Khoản lạ (RM)", *(f"{n};Shop A;{g};{d};{k}" for n, g, d, k in zip(N, GMV, DON, LA))], [khoi(cot("A", "ngay", "shop", "gmv", "so_don"))]),
        "tên chỉ số theo hàng": (["Ngày;Shop;Chỉ số;Giá trị", *(f"{n};Shop A;{t};{v[i]}" for i, n in enumerate(N) for t, v in TEN)],
                                 [khoi(cot("A", "ngay", "shop"), truong_theo_nhan={"cot_nhan": "C", "cot_gia_tri": "D", "nhan": NHAN})]),
        "mỗi ngày 01 cột": ([f"Chỉ số;Shop;{';'.join(N)}", *(f"{t};Shop A;{';'.join(map(str, v))}" for t, v in TEN)],
                            [khoi(cot("B", "shop"), nhom_lap={"cot_dau": "C", "cot_cuoi": "E", "buoc": 1, "tieu_de": [{"hang": 1, "truong": "ngay"} | KIEU["ngay"]], "cot": []},
                                  truong_theo_nhan={"cot_nhan": "A", "nhan": NHAN})]),
        "02 bảng cạnh nhau": (["Ngày;Shop;GMV (RM);Số đơn;;Ngày;Shop;GMV (RM);Số đơn;Khoản lạ (RM)", *(f"{n};Shop B;1;1;;{n};Shop A;{g};{d};{k}" for n, g, d, k in zip(N, GMV, DON, LA))],
                              [khoi(cot("A", "ngay", "shop", "gmv", "so_don"), ten="trái", cot_dau="A", cot_cuoi="D", hang_cuoi=4),
                               khoi(cot("F", "ngay", "shop", "gmv", "so_don"), ten="phải", cot_dau="F", cot_cuoi="J", hang_cuoi=4)])}

    def test_cho_mot_ngay_cua_khoan_chua_ro(self):
        """Để 01 ngày của khoản lạ chờ rồi trả lời phần còn lại, bằng nút hay bằng chữ, trước hay sau: 04 kiểu bảng cho sổ như nhau. Số đã rõ của ngày đó vẫn ghi, đè số
        cũ 900; khoản lạ ngày đó nằm lại và có báo; ghi lại y nguyên thì sổ không đổi."""
        cho, bo = ("ngày 14 để chờ", x("de_cho", {"tu": N[0], "den": N[0]})), ("bỏ 15, 16", x("hang", {"tu": N[1], "den": N[2]}, lay=False))
        duong = {"nút": ((cho, "giatri_hoan"), LA[1:], 3), "nút để chờ": ((cho, "de_cho"), (), 3), "chữ": ((cho, ("là hoàn", {"ma": "chon", "chon": "giatri_hoan"})), LA[1:], 3),
                 "bỏ sau": ((cho, bo), (), 1), "bỏ trước": ((bo, cho), (), 1)}
        for ten, (dong, kh) in self.BANG.items():
            for buoc, (y, hoan, so_ngay) in duong.items():
                with self.subTest(ten, buoc=buoc):
                    self.doCleanups()
                    self.setUp()
                    cu, _ = self.doc_ct(["Ngày;Shop;GMV (RM)", f"{N[0]};Shop A;900"], [khoi(cot("A", "ngay", "shop", "gmv"))], "cu.csv", False)
                    self.ghi(cu)
                    lo, m = self.doc_ct(dong, kh, "a.csv", False)
                    i, = self.hoi(m)
                    for v in y:
                        m = self.tra(lo, i, v) if isinstance(v, str) else self.ap(lo, self.go_y(lo, v[0], [v[1]], cau=i))
                    self.assertTrue([b for b in m["bao"] if b["ma"] == "cot_cho"], "khoản để chờ phải có dòng báo")
                    self.assertTrue(m["duoc_ghi"])
                    self.ghi(lo)
                    so = {k[1:]: v[1] for k, v in self.so_kho().items() if k[0] == "S1"}
                    self.assertEqual({(n, f): v for (n, f), v in so.items() if f != "giatri_hoan"}, {(n, f): v * 100 for n, g, d in list(zip(N, GMV, DON))[:so_ngay] for f, v in (("gmv", g), ("so_don", d))})
                    self.assertEqual([so[n, "giatri_hoan"] for n in N if (n, "giatri_hoan") in so], [v * 100 for v in hoan])
                    self.ghi(lo, ghi_lai=True)
                    self.assertEqual({k[1:]: v[1] for k, v in self.so_kho().items() if k[0] == "S1"}, so)


class KiemBoCauGoCu(sn.Nen):
    def test_so_da_ro_van_ghi(self):
        """Gõ số GMV cho 02 hàng, rồi "cột C là đơn hủy", "hàng 3 để chờ", rồi bỏ câu gõ số: hàng 3 chỉ số chưa rõ nằm lại, số đơn và cột khác của hàng vẫn ghi."""
        a = self.nap_bang([(n, "Shop A", 100, 100, 7) for n in N], gmv="Tiền bán (RM)")
        cu = self.go_y(a, "GMV hàng 2 là 90, hàng 3 là 80", [x("so", hang(2), truong="gmv", cum="90"), x("so", hang(3), truong="gmv", cum="80")], phan="p1")
        self.ap(a, cu)
        i, = self.hoi(self.ap(a, self.go_y(a, "cột C là đơn hủy", [x("nghia_cot", {}, cot="C", truong="don_huy")], phan="p1")))
        self.ap(a, self.go_y(a, "hàng 2 là 90 đơn hủy, hàng 3 để chờ", [x("so", hang(2), truong="don_huy", cum="90"), x("de_cho", hang(3))], cau=i))
        sn.KiemBoCauGiuSo.bo(self, a, cu)
        self.ghi(a)
        ngay = {f for n, f, _ in ((k[1][-2:], k[2], v) for k, v in self.so_kho().items()) if n == N[1][-2:]}
        self.assertEqual(ngay & {"so_don", "giatri_hoan", "don_huy"}, {"so_don", "giatri_hoan"})

    DOI = [x("nghia_cot", {}, cot="C", truong="giatri_hoan"), x("nghia_cot", {}, cot="E", truong="gmv")]          # cột C và cột E đổi nghĩa cho nhau

    def test_de_cho_theo_nghia_cot_luc_tra_loi(self):
        """Nghĩa cột đổi 02 lần: số đang nghi lúc để chờ là của cột E (GMV khi đó), nên cột E nằm lại, cột C vẫn ghi."""
        cu = self.nap_bang([(f"2026-12-{n:02d}", "Shop A", 5000, 10, 0) for n in range(1, 14)] + [(f"2026-11-{n}", "Shop A", 5000, 10, 0) for n in (29, 30)], ten="cu.csv")
        self.ghi(cu)
        a = self.nap_bang([(n, "Shop A", 50, 10, 200) for n in N], gmv="Tiền bán (RM)")
        i, = self.hoi(self.ap(a, self.go_y(a, "C là giá trị hoàn, E là GMV", self.DOI, phan="p1")))
        self.assertTrue(i.startswith("CH11"), i)
        self.ap(a, self.go_y(a, "hàng 3 để chờ", [x("de_cho", hang(3))], cau=i))
        self.ap(a, self.go_y(a, "cột E là giá trị hủy", [x("nghia_cot", {}, cot="E", truong="giatri_huy")], cau=i))
        self.ghi(a)
        so = {k[2]: v[1] for k, v in self.so_kho().items() if k[1] == N[1]}
        self.assertNotIn("giatri_huy", so, "số 200 ở cột E đã để chờ")
        self.assertEqual(so.get("giatri_hoan"), 5000)

    def test_go_lai_cung_chi_so_roi_bo_cau_cu(self):
        """Trả lời câu hỏi bằng đúng chỉ số đã gõ trước, kèm để chờ 01 hàng, rồi bỏ câu gõ trước: số vừa gõ còn nguyên; hàng để chờ thì cột của số từng gõ (cột C) nằm
        lại, có báo; cột đã rõ vẫn ghi."""
        a = self.nap_bang([(n, "Shop A", 1000 + i, 10 + i, 1000 + i) for i, n in enumerate(N)], gmv="Tiền bán (RM)")
        cu = self.go_y(a, "GMV hàng 2 là 90, hàng 3 là 80", [x("so", hang(2), truong="gmv", cum="90"), x("so", hang(3), truong="gmv", cum="80")], phan="p1")
        self.ap(a, cu)
        i, = self.hoi(self.ap(a, self.go_y(a, "C là giá trị hoàn, E là GMV", self.DOI, phan="p1")))
        self.ap(a, self.go_y(a, "hàng 2 là 90 GMV, hàng 3 để chờ", [x("so", hang(2), truong="gmv", cum="90"), x("de_cho", hang(3))], cau=i))
        sn.KiemBoCauGiuSo.bo(self, a, cu)
        m = self.xem(a)
        while ds := self.hoi(m):
            m = self.tra(a, ds[0], "go_giu")          # giữ số vừa gõ
        self.assertTrue([b for b in m["bao"] if "cho" in b["ma"]], "hàng để chờ phải có dòng báo")
        self.ghi(a)
        so = {(k[1], k[2]): v[1] for k, v in self.so_kho().items()}
        self.assertEqual((so.get((N[0], "gmv")), so.get((N[1], "gmv")), so.get((N[1], "giatri_hoan")), so.get((N[1], "so_don"))), (9000, 100100, None, 1100))

    def test_cho_mot_hang_o_cau_hoi_lai_so_da_go(self):
        """KT-0129-207: số gõ cho 02 hàng, rồi nghĩa cột, đơn vị hoặc loại tiền đổi nên máy hỏi lại số đó. Gõ "hàng 3 để chờ" thì số đó của hàng 3 nằm lại, có báo, không
        hỏi lại; hàng 2 trả lời bằng nút nào cũng không kéo số đó của hàng 3 vào sổ; số khác đã rõ của hàng 3 vẫn ghi, y như bấm nút "Để chờ"."""
        kieu = {"cột": ("cột C là đơn hủy", x("nghia_cot", {}, cot="C", truong="don_huy"), "GMV hàng 2 là 100, hàng 3 là 100", {"gmv"}, {"so_don", "giatri_hoan", "don_huy"}),
                "đơn vị": ("GMV là nghìn", x("cach_doc", {}, he_so=1000), "GMV hàng 2 là 100, hàng 3 là 100", {"gmv"}, {"so_don"}),
                "loại tiền": ("tệp ghi USD", x("cach_doc", {}, tien="USD"), "GMV hàng 2 là 100 RM, hàng 3 là 100 RM", {"gmv"}, {"so_don"})}
        da = 0
        for ten, (go, y, dau, cho, ghi) in kieu.items():
            for nut in ("go_giu", "go_doi", "go_du", "go_theo", "de_cho"):
                with self.subTest(ten, nut=nut):
                    self.doCleanups()
                    self.setUp()
                    a = self.nap_bang([(n, "Shop A", 100, 100, 0) for n in N], gmv="Tiền bán (RM)")
                    self.ap(a, self.go_y(a, dau, [x("so", hang(r), truong="gmv", cum="100") for r in (2, 3)], phan="p1"))
                    m = self.ap(a, self.go_y(a, go, [y], phan="p1"))
                    i = next(z for z in self.hoi(m) if z.startswith("CH12"))
                    if nut not in [c["ma"] for c in next(q for q in m["cau"] if q["id"] == i)["chon"]]:
                        continue
                    da += 1
                    m = self.ap(a, self.go_y(a, "hàng 3 để chờ", [x("de_cho", hang(3))], cau=i))
                    self.assertEqual([q["con_lai"] for q in m["cau"] if q["id"] == i], [1], "chỉ còn hỏi hàng 2")
                    m = self.tra(a, i, nut)
                    self.assertEqual((self.hoi(m), m["duoc_ghi"], [c["ma"] for c in m["cho"]]), ([], True, ["CH12"]))
                    self.ghi(a)
                    co = {k[2] for k in self.so_kho() if k[1] == N[1]}
                    self.assertEqual((co & cho, co & ghi), (set(), ghi))
        self.assertEqual(da, 7, "03 nút khi cột đổi nghĩa, 03 khi đơn vị đổi, 01 khi loại tiền đổi")
