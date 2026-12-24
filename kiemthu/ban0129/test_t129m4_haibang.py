"""02 bảng trong 01 trang tính, bảng ghi tên chỉ số theo hàng, bảng ngang: tệp sau cùng bố cục, cùng shop không hỏi lại đơn vị (0.12.9 M4; QĐ931, QĐ990, QĐ994). Số bịa, tên giả, AI giả, 0 mạng."""
import re
import tempfile
from contextlib import nullcontext
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml
from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang, doc_
from maychu.hethong import bocuc

N2 = ("2026-12-01", "2026-12-02", "2026-12-04")
GIA = (1000, 1100, 1200)


class KiemHaiBang(NenBang):
    def so(self, m, f="gmv"):
        return {s["shop"]: s.get(f) and s[f]["so"] for s in m["theo_shop"] or ()}

    def doc_ct(self, dong, khoi, ten, bo_cuc):
        lo = self.lo_moi("\n".join(dong).encode(), ten)
        self.goi.clear()
        with nullcontext() if bo_cuc else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi})
        return lo, self.xem(lo)

    def hai_bang(self, n, ten, bo_cuc, khac=False, trong=1, don=5, shop=("Shop A", "Shop B")):
        """Bảng Shop A ở trên, `trong` hàng trống, bảng Shop B ở dưới; `khac` = bảng dưới có tiêu đề khác."""
        cot = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "D", "truong": "so_don", "kieu": "so"}]
        ra, khoi = [], []
        for i, s in enumerate(shop):
            td = f"Ngày;Shop;{'Doanh thu' if khac and i else 'GMV'} (RM);Số đơn"
            if ra:
                ra += [";;;"] * trong
            r = len(ra) + 1
            ra += [td, *(f"{d};{s};{g};{don}" for d, g in zip(n, GIA))]
            khoi.append({"ten": s, "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [r], "hang_dau": r + 1, "hang_cuoi": len(ra), "cot": [dict(c) for c in cot]})
        return self.doc_ct(ra, khoi, ten, bo_cuc)

    def nhan(self, n, ten, bo_cuc):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Giá trị hủy (RM)", "truong": "giatri_huy", "kieu": "tien"}]}}
        return self.doc_ct(["Ngày;Shop;Chỉ số;Giá trị", *(f"{d};{s};{t};{v}" for d, g in zip(n, GIA) for s in ("Shop A", "Shop B") for t, v in (("GMV (RM)", g), ("Giá trị hủy (RM)", g // 20)))], [k], ten, bo_cuc)

    def ngang(self, n, ten, bo_cuc):
        lap = {"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        return self.doc_ct([";Shop A;Shop B", "Ngày;GMV (RM);GMV (RM)", *(f"{d};{g};{g}" for d, g in zip(n, GIA))], [k], ten, bo_cuc)

    def het(self, lo, m, chon=1000):
        """Trả lời mọi câu đơn vị bằng nút."""
        for _ in range(8):
            if not (ds := [i for i in self.hoi(m) if i.startswith("CH14")]):
                return m
            m = self.tra(lo, ds[0], chon)
        self.fail("hỏi đơn vị mãi")

    def moi(self):
        self.doCleanups()
        self.setUp()

    # ---- 02 bảng trong 01 trang
    def test_hai_bang_tep_sau(self):
        """Gõ đơn vị, hoặc bấm nút ở câu đơn vị; bảng dưới cùng hay khác tiêu đề; dùng bố cục cũ (0 lượt AI) hay AI đọc lại: tệp sau không hỏi lại."""
        dung = {"S1": 330_000_000, "S2": 330_000_000}
        for khac in (False, True):
            for cach in ("go", "nut"):
                for bo_cuc in (True, False):
                    with self.subTest(khac=khac, cach=cach, bo_cuc=bo_cuc):
                        self.moi()
                        lo, m = self.hai_bang(NGAY, "a.csv", False, khac, don=5 if cach == "go" else 5000)
                        if cach == "go":
                            for p in ("p1", "p2"):
                                m = self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan=p))
                        else:
                            self.assertEqual({i[:4] for i in self.hoi(m)}, {"CH14"})
                            m = self.het(lo, m)
                        self.assertEqual((self.hoi(m), self.so(m)), ([], dung))
                        self.ghi(lo)
                        _, m = self.hai_bang(N2, "b.csv", bo_cuc, khac, trong=2, don=5 if cach == "go" else 5000)
                        self.assertEqual((self.hoi(m), self.so(m), bool(self.goi)), ([], dung, not bo_cuc))

    def test_hai_bang_trung_ngay_nut_neu_hang(self):
        """02 bảng cùng trang tính, trùng ngày: mỗi nút nêu các hàng của bảng, không có 02 nút cùng chữ."""
        lo, m = self.hai_bang(NGAY, "a.csv", False, shop=("Shop A", "Shop A"))
        q, = [q for q in m["cau"] if q["ma"] == "CH16" and q["ly"] == "bang"]
        t = " ".join(man.chu(man.ve(m))).replace("\u00a0", " ").replace("\u2060", "")
        self.assertEqual([t.count(y) for y in ("Lấy bảng hàng 2–4", "Lấy bảng hàng 7–9")], [1, 1], t)

    def test_hai_bang_canh_nhau_nut_neu_cot(self):
        """02 bảng cạnh nhau cùng hàng đầu, hàng cuối: nút và đầu cột nêu cột của đúng bảng đó; lệch hàng thì vẫn nêu hàng (KT-0129-174, QĐ1018, QĐ1030). Trùng ngày (CH16) và
        trùng hết số (CH15)."""
        cot = lambda c: [{"cot": chr(ord(c) + i), "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, (f, k) in enumerate((("ngay", "ngay"), ("shop", "chu"), ("gmv", "tien"), ("so_don", "so")))]
        ngay, gia = [f"2026-12-{d:02}" for d in range(1, 9)], [1000 + 37 * i * i for i in range(8)]
        for lech in 0, 1:
            for khoang in True, False:
                for ma, ngay2, gia2 in ("CH16", ngay, [g + 1 for g in gia]), ("CH15", [n[:-2] + str(int(n[-2:]) + 10) for n in ngay], gia):
                    with self.subTest(lech=lech, khai_khoang=khoang, ma=ma):
                        self.moi()
                        o = [[""] * 9 for _ in range(9 + lech)]
                        for c, r, ng, g2 in (0, 0, ngay, gia), (5, lech, ngay2, gia2):
                            for i, h in enumerate([("Ngày", "Shop", "GMV (RM)", "Số đơn"), *((n, "Shop A", g, 5) for n, g in zip(ng, g2))]):
                                o[r + i][c:c + 4] = map(str, h)
                        khoi = [{"ten": t, "sheet": T, "khuon_dich": "chiso_shop_ngay", **({"cot_dau": c, "cot_cuoi": d} if khoang else {}), "hang_tieu_de": [1 + r], "hang_dau": 2 + r, "hang_cuoi": 9 + r, "cot": cot(c)} for t, c, d, r in (("trái", "A", "D", 0), ("phải", "F", "I", lech))]
                        _, m = self.doc_ct([";".join(h) for h in o], khoi, "a.csv", False)
                        self.assertEqual([p["vung"].get("cot") for p in m["phan"]], [["A", "D"], ["F", "I"]])
                        if not khoang:              # AI không khai khoảng cột của bảng: máy lấy theo các cột đã đọc, còn hỏi cột của bảng kia trước
                            continue
                        self.assertIn((ma, "bang"), {(q["ma"], q.get("ly")) for q in m["cau"]})
                        for gon in False, True:
                            t = " ".join(man.chu(man.ve(m, **({"gon": True} if gon else {})))).replace("\u00a0", " ").replace("\u2060", "")
                            trai, phai = ("hàng 2–9", "hàng 3–10") if lech else ("cột A–D", "cột F–I")
                            self.assertEqual([t.count(y) for y in (f"Lấy bảng {trai}", f"Lấy bảng {phai}", "Lấy bảng cột", "Lấy bảng hàng")], [1, 1, 0, 2] if lech else [1, 1, 2, 0], t)
                            if ma == "CH15":
                                self.assertEqual([t.count(y) for y in ((phai.capitalize().replace("f–i", "F–I"), trai.capitalize().replace("a–d", "A–D")) if gon else (f"Ngày ở bảng {phai}", f"Ngày ở bảng {trai}"))], [1, 1], t)
                                # 02 bảng cạnh nhau: cột ngày, khoảng ngày theo cùng thứ tự với nút, ngày nằm đúng cột của bảng đó (QĐ1031); trên dưới thì như cũ
                                thu_tu = ("Shop A | 01/12 | 11/12 |", "01/12–08/12 và 11/12–18/12") if not lech else ("Shop A | 11/12 | 01/12 |", "11/12–18/12 và 01/12–08/12")
                                self.assertEqual([t.count(y) for y in thu_tu], [1, 1], t)
                                if not lech:
                                    self.assertLess(t.index(trai.capitalize().replace("a–d", "A–D") if gon else f"Ngày ở bảng {trai}"), t.index(phai.capitalize().replace("f–i", "F–I") if gon else f"Ngày ở bảng {phai}"))
                                    self.assertLess(t.index(f"Lấy bảng {trai}"), t.index(f"Lấy bảng {phai}"))

    BAM_NUT = man.BAM.replace("nutCna({}, {[n]: ''})", "nutCna({}, n)")

    def bam_lay(self, lo, m, ten):
        """Bấm nút có chữ "Lấy bảng/trang {ten}" của trang, chuyển nguyên yêu cầu trang gửi tới máy chủ thật."""
        h = man.ve(m)
        nut = [(a, int(b)) for a, b, c in re.findall(r'<button[^>]*data-cna-cau="([^"]*)" data-cna-chon="(\d+)"[^>]*>(.*?)</button>', h, re.S)
               if re.sub(r"[\u00a0\u2060]", lambda x: " " if x[0] == "\u00a0" else "", " ".join(man.chu(c))).startswith(ten)]
        self.assertEqual(len(nut), 1, (ten, man.chu(h)))
        gui = man.ve(m, viec=self.BAM_NUT, nut=[{"cnaCau": nut[0][0], "cnaChon": str(nut[0][1])}], tra=[[200, m]])
        (_, duong, than), = [y for y in gui if y[0] == "POST"]
        self.assertTrue(duong.endswith("/traloi"), duong)
        r = self.goi_api(lo, "traloi", than)
        self.assertEqual(r.status_code, 200, r.text[:300])
        return self.xem(lo)

    def test_bam_nut_nao_giu_dung_bang_do(self):
        """02 bảng trùng hết số khác ngày (CH15), 02 bảng lệch số (CH16); cạnh nhau, trên dưới, 02 trang tính: bấm nút nào thì màn và sổ có đúng số, đúng ngày của bảng đó,
        không có gì của bảng kia (KT-0129-183; QĐ925, QĐ1018, QĐ1030)."""
        cot = lambda c: [{"cot": chr(ord(c) + i), "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, (f, k) in enumerate((("ngay", "ngay"), ("shop", "chu"), ("gmv", "tien"), ("so_don", "so")))]
        ngay, gia = [f"2026-12-{d:02}" for d in range(1, 9)], [1000 + 37 * i * i for i in range(8)]
        bang = lambda ng, g2: [["Ngày", "Shop", "GMV (RM)", "Số đơn"], *([n, "Shop A", g, 5] for n, g in zip(ng, g2))]
        for ma, ngay2, gia2 in ("CH15", [n[:-2] + str(int(n[-2:]) + 10) for n in ngay], gia), ("CH16", ngay, [g + 1 for g in gia]):
            for kieu, nut in ("canh", ("Lấy bảng cột A–D", "Lấy bảng cột F–I")), ("duoi", ("Lấy bảng hàng 2–9", "Lấy bảng hàng 11–18")), ("trang", None):
                for i in 0, 1:
                    with self.subTest(ma=ma, kieu=kieu, bang=i):
                        self.moi()
                        ds = bang(ngay, gia), bang(ngay2, gia2)
                        k = lambda ten, sheet, c, r, **t: {"ten": ten, "sheet": sheet, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [r], "hang_dau": r + 1, "hang_cuoi": r + 8, "cot": cot(c)} | t
                        if kieu == "trang":
                            with tempfile.TemporaryDirectory() as d:
                                than = xlsx(Path(d) / "t.xlsx", [(t, hang_xml({f"{'ABCD'[c]}{r}": o for r, h in enumerate(x, 1) for c, o in enumerate(h)})) for t, x in zip(("Bản một", "Bản hai"), ds)]).read_bytes()
                            lo, khoi = self.lo_moi(than, "a.xlsx"), [k("một", "Bản một", "A", 1), k("hai", "Bản hai", "A", 1)]
                            with mock.patch.object(bocuc, "tim", return_value=None):
                                self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi})
                            m = self.xem(lo)
                        elif kieu == "canh":
                            lo, m = self.doc_ct([";".join(map(str, [*a, "", *b])) for a, b in zip(*ds)], [k("trái", T, "A", 1, cot_dau="A", cot_cuoi="D"), k("phải", T, "F", 1, cot_dau="F", cot_cuoi="I")], "a.csv", False)
                        else:
                            lo, m = self.doc_ct([";".join(map(str, y)) for x in ds for y in x], [k("trên", T, "A", 1), k("dưới", T, "A", 10)], "a.csv", False)
                        self.assertEqual([(q["ma"], q["ly"]) for q in m["cau"]], [(ma, "bang")])
                        mong = dict(zip((ngay, ngay2)[i], (gia, gia2)[i]))
                        m = self.bam_lay(lo, m, nut[i] if nut else (("Lấy bảng ", "Lấy “")[ma == "CH16"] + ("Bản một", "Bản hai")[i]))
                        self.assertEqual(self.hoi(m), [])
                        self.assertEqual((m["theo_shop"][0]["ngay"]["tu"], m["theo_shop"][0]["gmv"]["so"]) if "ngay" in m["theo_shop"][0] else (min(mong), m["theo_shop"][0]["gmv"]["so"]), (min(mong), sum(mong.values()) * 100))
                        self.ghi(lo)
                        self.assertEqual({n: v[1] // 100 for (_, n, f), v in self.so_kho().items() if f == "gmv"}, mong)

    def test_bam_nut_bo_giu_lay_dung_nhu_chu(self):
        """Các câu khác có nút chọn hàng, chọn tệp: nhiều hàng cùng ngày (CH16), số cũ không còn (CH13), trùng số với tệp đã nạp (CH15); sổ đúng như chữ ở nút."""
        gia = [1000 + 37 * i * i for i in range(8)]
        a, b = ({f"2026-12-{d + i:02}": g for i, g in enumerate(gia)} for d in (1, 11))
        ba = {"2026-12-01": 1000, "2026-12-02": 1100, "2026-12-03": 1200}
        ca = [(None, [*list(ba.items())[:2], ("2026-12-02", 1150), ("2026-12-03", 1200)], "CH16", nut, ba | {"2026-12-02": so}) for nut, so in (("Lấy hàng đầu", 1100), ("Lấy hàng cuối", 1150), ("Cộng các hàng", 2250))]
        ca += [(ba, [("2026-12-01", 1001), ("2026-12-03", 1201)], "CH13", nut, {"2026-12-01": 1001, "2026-12-03": 1201} | them) for nut, them in (("Bỏ 01 dòng", {}), ("Giữ 01 dòng", {"2026-12-02": 1100}))]
        ca += [(a, [*b.items()], "CH15", nut, mong) for nut, mong in (("Bỏ tệp này", a), ("Bỏ số lần trước", b), ("Vẫn ghi", a | b))]
        for truoc, nay, ma, nut, mong in ca:
            with self.subTest(ma=ma, nut=nut):
                self.moi()
                if truoc:
                    self.ghi(self.nap_bang([(n, "Shop A", g, 5) for n, g in truoc.items()], ten="a.csv"))
                lo = self.nap_bang([(n, "Shop A", g, 5) for n, g in nay], ten="b.csv")
                m = self.xem(lo)
                self.assertEqual([i.partition(":")[0] for i in self.hoi(m)], [ma])
                m = self.bam_lay(lo, m, nut)
                if m["trangthai"] != "bo":
                    self.assertEqual(self.hoi(m), [])
                    self.ghi(lo)
                self.assertEqual({n: v[1] // 100 for (_, n, f), v in self.so_kho().items() if f == "gmv"}, mong)

    def test_hai_bang_giong_tieu_de_them_bot_bang(self):
        """Tệp sau thêm hoặc bớt 01 bảng cùng tiêu đề: không ghép theo thứ tự nữa, AI đọc lại."""
        lo, _ = self.hai_bang(NGAY, "a.csv", False)
        self.ghi(lo)
        for shop in (("Shop A",), ("Shop A", "Shop B", "Shop A")):
            with self.subTest(shop):
                self.hai_bang(N2, f"{len(shop)}.csv", True, shop=shop)
                self.assertTrue(self.goi)

    # ---- bảng ghi tên chỉ số theo hàng
    def test_nhan_go_khong_neu_ten_thi_moi_chi_so(self):
        for cho in ({}, {"ten": "Shop A"}):
            for bo_cuc in (True, False):
                with self.subTest(cho=cho, bo_cuc=bo_cuc):
                    self.moi()
                    lo, m = self.nhan(NGAY, "a.csv", False)
                    m = self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000) | {"cho": cho}], phan="p1"))
                    b = 330_000 if cho else 330_000_000
                    self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000_000, "S2": b}, {"S1": 16_500_000, "S2": b // 20}))
                    self.ghi(lo)
                    lo, m = self.nhan(N2, "b.csv", bo_cuc)
                    if cho:
                        m = self.het(lo, m, 1)
                    self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000_000, "S2": b}, {"S1": 16_500_000, "S2": b // 20}))

    def test_hang_cho_nam_o_02_cau(self):
        """Bảng ngang, 02 câu dấu số của 02 cột đều để chờ: mỗi cột 01 phần, cùng 03 hàng của tệp; phần của tệp vẫn đếm 03 hàng."""
        lap = {"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        lo, m = self.doc_ct([";Shop A;Shop B", "Ngày;GMV (RM);GMV (RM)", *(f"{d};{g};{g}" for d, g in zip(NGAY, ("1.100", "1.200", "1.300")))], [k], "a.csv", False)
        hai = self.hoi(m)
        self.assertEqual([i[:3] for i in hai], ["CH4"] * 2)
        for i in hai:
            m = self.tra(lo, i, "de_cho")
        self.assertEqual(([(y["cau"], y["so_dong"]) for y in m["cho"]], [(p["tinhtrang"], p["so_dong"]) for p in m["phan"]]), ([(i, 3) for i in hai], [("de_cho", 3)]))

    # ---- bảng ngang
    def test_ngang_go_shop_a_roi_tra_loi_shop_b(self):
        for bo_cuc in (True, False):
            with self.subTest(bo_cuc):
                self.moi()
                lo, m = self.ngang(NGAY, "a.csv", False)
                self.ap(lo, self.go_y(lo, "Shop A theo nghìn", [doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}], phan="p1"))
                self.ghi(lo)
                lo, m = self.ngang(N2, "b.csv", bo_cuc)
                self.assertEqual({i[:4] for i in self.hoi(m)}, {"CH14"})
                m = self.het(lo, m)
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": 330_000_000, "S2": 330_000_000}))

    def test_nhan_go_hai_shop_o_cau_don_vi(self):
        lo, m = self.nhan(NGAY, "a.csv", False)
        self.ap(lo, self.go_y(lo, "Shop A theo nghìn", [doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}], phan="p1"))
        self.ghi(lo)
        lo, m = self.nhan(N2, "b.csv", False)
        for ten, gia, don in (("GMV (RM)", "1000", "1000000"), ("Giá trị hủy (RM)", "50", "50000")):          # ô mẫu: đúng tên, đúng shop đang hỏi (hàng 4, hàng 5), mỗi ô 01 số
            q = next(q for q in m["cau"] if q["id"].endswith(f"nhãn {ten}"))
            o = f"D{4 + (gia == '50')}"
            self.assertEqual((q["so_dong"], q["dulieu"]["tieu_de"], q["dulieu"]["mau"][0]), (3, ten, {"o": o, "chu": gia}))
            self.assertEqual([c["ketqua"]["mau"][0] for c in q["chon"][:2]], [{"o": o, "tien": "MYR", "chu": x} for x in (gia, don)])
        y = [doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}, doc_(he_so=1) | {"cho": {"ten": "Shop B"}}]
        for _ in range(2):
            if self.hoi(m):
                m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn, Shop B số đã đủ", y, cau=self.hoi(m)[0]))          # mỗi cột 01 câu, gõ ở câu nào chỉ là của cột đó (QĐ958)
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000_000, "S2": 330_000}, {"S1": 16_500_000, "S2": 16_500}))
