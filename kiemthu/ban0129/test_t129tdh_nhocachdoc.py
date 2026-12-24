"""Cách đọc đã nhớ (dấu số, thứ tự ngày tháng) phải hiện trên màn và đổi được; trái căn cứ có sẵn thì hỏi lại đúng câu đó, không ghi im lặng, không thay bằng câu số lệch cỡ
(KT-0129-162; QĐ935, QĐ990, QĐ931). Số bịa, tên giả, AI giả, 0 mạng."""
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NenBang, T, hang, x
from maychu.hethong import bocuc

I = lambda *n: [f"2026-12-{x}" for x in n]
DM, MD = ("05/12/2026", "06/12/2026", "07/12/2026"), ("12/05/2026", "12/06/2026", "12/07/2026")
SO = (93000, 95500, 97000)


class KiemNhoCachDoc(NenBang):
    def nap_hai(self, ds, g, ten, nho):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [
            {"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy", "mm/dd/yyyy"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
            {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "D", "truong": "so_don", "kieu": "so"}]}
        lo = self.lo_moi("\n".join(["Ngày;Shop;GMV (RM);Số đơn", *(f"{d};Shop A;{x};5" for d, x in zip(ds, g))]).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def hai_tep(self, d1, g1, ma, chon, d2, g2):
        self.doCleanups(); self.setUp()
        a = self.nap_hai(d1, g1, "a.csv", False)
        for _ in range(4):
            if h := self.hoi(self.xem(a)):
                self.tra(a, h[0], chon if h[0].startswith(ma) else "dung")
        self.ghi(a)
        return self.nap_hai(d2, g2, "b.csv", True)

    def test_trai_can_cu_thi_hoi(self):
        """Tệp sau ghi kiểu khác: hỏi đúng câu cách đọc; chọn cách kia thì ra đúng số, đúng ngày, hết câu hỏi."""
        for ma, chon, kia, d1, g1, d2, g2, so, ngay in (
                ("CH4", "cham", "phay", I(13, 14, 15), (94000, "95.000", 96000), I(17, 18, 19), ("93,000", "95,000", "97,000"), 285000, I(17, 18, 19)),
                ("CH4", "phay", "cham", I(13, 14, 15), (94, "95.125", 96), I(17, 18, 19), ("93,500", "95,250", "97,750"), 286.5, I(17, 18, 19)),
                ("CH5", "dm", "md", DM, SO, ("12/08/2026", "12/09/2026", "12/10/2026"), SO, 285500, I("08", "09", 10)),
                ("CH5", "md", "dm", MD, SO, ("08/12/2026", "09/12/2026", "10/12/2026"), SO, 285500, I("08", "09", 10))):
            with self.subTest(ma=ma, nho=chon):
                b = self.hai_tep(d1, g1, ma, chon, d2, g2)
                h = self.hoi(self.xem(b))
                self.assertEqual([i[:3] for i in h], [ma])
                self.assertEqual(self.hoi(self.tra(b, h[0], kia)), [])
                self.ghi(b)
                gmv = {n: v[1] / 100 for (_, n, f), v in self.so_kho().items() if f == "gmv" and n in ngay}
                self.assertEqual((sorted(gmv), sum(gmv.values())), (ngay, so))

    def test_dung_thi_hien_va_doi_duoc(self):
        """Tệp sau đúng kiểu đã nhớ, hoặc không có căn cứ trái (01 ngày): 0 câu, màn nêu cách đang đọc, bấm Đổi thì ra đúng câu đó."""
        for ma, chon, d1, g1, d2, g2 in (
                ("CH4", "cham", I(13, 14, 15), (94000, "95.000", 96000), I(17, 18, 19), ("93.000", "95.000", "97.000")),
                ("CH5", "dm", DM, SO, ("08/12/2026", "09/12/2026", "10/12/2026"), SO),
                ("CH5", "dm", DM, SO, ("08/12/2026",), SO[:1])):
            with self.subTest(ma=ma, ngay=len(d2)):
                b = self.hai_tep(d1, g1, ma, chon, d2, g2)
                m = self.xem(b)
                (i, t), = ((q["id"], q["traloi"]) for q in m["cau"] if q["ma"] == ma)
                self.assertEqual((self.hoi(m), t["chon"], t["boi"]), ([], chon, "ai"))
                self.assertEqual(self.hoi(self.tra(b, i, None)), [i])

    def test_chon_lai_don_vi_thay_don_vi_da_nho(self):
        """KT-0129-170: "Chọn lại đơn vị" thay cho đơn vị đã nhớ, tính từ số trong ô, không nhân chồng; mẫu nêu số trong ô; ô tự ghi đơn vị giữ nguyên; tệp sau nhớ đơn vị vừa chọn."""
        def bang_(ngay, gmv, ten, nho):
            return self.nap_bang([(n, "Shop A", g, 5) for n, g in zip(ngay, gmv)], ten=ten, nho=nho, gmv="GMV (RM, nghìn)")
        N1, N2, N3 = I(13, 14, 15), I(17, 18, 19), I(20, 21, 22)
        for g1, g2, dv, mau, thu, so, g3, so3 in (((94, 95, 96), ("94000", "95000", "96000"), 1, "94000", {1: "94000", 1000: "94000000"}, 285000, ("94500", "95500", "96500"), 286500),
                                                  ((94, 95, 96), ("94000", "95k", "96000"), 1, "94000", {1: "94000", 1000: "94000000"}, 285000, ("94500", "95500", "96500"), 286500),
                                                  ((1, 2, 3), ("315", "316", "317"), 1000, "315", {1: "315", 1000: "315000"}, 948000, ("318", "319", "320"), 957000)):
            with self.subTest(g2=g2, dv=dv):
                self.doCleanups(); self.setUp()
                a = bang_(N1, g1, "a.csv", False)
                self.tra(a, "CH14:(tệp CSV):1:C", 1000)
                self.ghi(a)
                b = bang_(N2, g2, "b.csv", True)
                if "95k" in g2:
                    self.tra(b, "CH14:(tệp CSV):1:o:C", "theo_o")
                self.assertEqual(self.hoi(self.xem(b)), ["CH11::S1:co"])
                m = self.tra(b, "CH11::S1:co", "chon_lai")
                q = next(q for q in m["cau"] if q["id"] == "CH14::S1:lai")
                self.assertEqual(q["dulieu"]["mau"][0]["chu"], mau)
                self.assertEqual({c["ma"]: c["ketqua"]["mau"][0]["chu"] for c in q["chon"] if c["ma"] in thu}, thu)
                self.tra(b, "CH3::S1:lai", "MYR")
                m = self.tra(b, "CH14::S1:lai", dv)
                if dv == 1000:          # đơn vị không đổi thì số vẫn lệch cỡ: người nạp xác nhận
                    self.assertEqual(self.hoi(m), ["CH11::S1:co2"])
                    m = self.tra(b, "CH11::S1:co2", "dung")
                self.assertEqual(self.hoi(m), [])
                self.ghi(b)
                self.assertEqual(sum(v[1] for (_, n, f), v in self.so_kho().items() if f == "gmv" and n in N2), so * 100)
                m = self.xem(bang_(N3, g3, "c.csv", True))
                self.assertEqual(self.hoi(m), [])
                self.assertEqual(m["theo_shop"][0]["gmv"]["so"], so3 * 100)

    def test_chon_lai_don_vi_ngay_cong_nhieu_hang(self):
        """KT-0129-184: ngày có nhiều hàng cộng lại, hàng thì gõ số thay, hàng thì tự ghi "95k": chọn lại đơn vị chỉ đổi các ô trần, số gõ và ô tự ghi đơn vị giữ nguyên ở mọi thứ tự hàng.
        T = ô trần gõ thay, K = ô "95k", N = ô trần, G = ô "96k" gõ thay."""
        chu, gia = {"T": "93000", "K": "95k", "N": "94000", "G": "96k"}, {"T": 90000, "K": 95000, "N": 94000, "G": 90000}
        for bo in ("TK", "KT", "GN", "NG", "GK", "KG", "TN", "KN", "TKN", "KTN", "NGK", "TG", "T", "G", "TT"):
            with self.subTest(bo):
                self.doCleanups(); self.setUp()
                nap = lambda ds, ten, nho: self.nap_bang([(n, "Shop A", g, 5) for n, g in ds], ten=ten, nho=nho, gmv="GMV (RM, nghìn)")
                a = nap(zip(I(13, 14, 15), (94, 95, 96)), "a.csv", False)
                self.tra(a, "CH14:(tệp CSV):1:C", 1000)
                self.ghi(a)
                b = nap([*((I(17)[0], chu[c]) for c in bo), *zip(I(18, 19), ("96000", "97000"))], "b.csv", True)
                for i, c in enumerate(bo):
                    if c in "TG":
                        self.ap(b, self.go_y(b, f"GMV hàng {i + 2} là 90000 MYR", [x("so", hang(i + 2), truong="gmv", cum="90000")], phan="p1"))
                hoi = []
                while h := self.hoi(m := self.xem(b)):
                    self.assertLess(len(hoi), 9, hoi)
                    hoi.append(h[0])
                    self.tra(b, h[0], "chon_lai" if h[0].endswith(":co") else 1 if h[0].startswith("CH14") and ":lai" in h[0] else "theo_o" if ":o:" in h[0] else {"CH16": "cong", "CH3": "MYR"}[h[0][:4].rstrip(":")])
                self.assertIn("CH14::S1:lai", hoi)
                self.ghi(b)
                self.assertEqual({int(n[-2:]): v[1] // 100 for (_, n, f), v in self.so_kho().items() if f == "gmv" and n > "2026-12-16"}, {17: sum(gia[c] for c in bo), 18: 96000, 19: 97000})

    def test_go_so_tien_roi_cot_doi_thanh_so_dem(self):
        """KT-0129-186 (QĐ1014, QĐ915): gõ GMV 90 rồi cột đó thành "đơn hủy": vẫn hỏi lại số đã gõ, đủ 02 nút; giữ GMV thì theo loại tiền màn đã nêu lúc áp. Gõ "90 đơn hủy" cho chính ô đó
        tại câu thì thay số cũ, hết câu và ghi được; gõ ở "Sửa cách hiểu" thì câu vẫn hỏi về số cũ, trả lời tại câu là xong."""
        for tien, ma in ((t, m) for t in ("", " MYR") for m in ("go_giu", "go_doi", "de_cho", "tại câu", "sửa")):
            if tien and ma == "go_doi":          # số gõ kèm loại tiền không đổi thành số đếm được: không có nút này
                continue
            with self.subTest(tien=tien, ma=ma):
                self.doCleanups(); self.setUp()
                a = self.nap_bang([(n, "Shop A", 100, 100) for n in I(14, 15, 16)], gmv="Tiền bán (RM)")
                self.ap(a, self.go_y(a, "GMV hàng 2 là 90" + tien, [x("so", hang(2), truong="gmv", cum="90")], phan="p1"))
                m = self.ap(a, self.go_y(a, "cột C là đơn hủy", [x("nghia_cot", {}, cot="C", truong="don_huy")], phan="p1"))
                q, = [q for q in m["cau"] if q["id"] in self.hoi(m)]
                self.assertEqual((q["ma"], q["ly"], [c["ma"] for c in q["chon"]]), ("CH12", "cot_khac", ["go_giu", *(() if tien else ("go_doi",)), "de_cho"]))
                if ma in ("tại câu", "sửa"):
                    if ma == "sửa":
                        self.assertEqual(self.hoi(self.ap(a, self.go_y(a, "hàng 2 là 90 đơn hủy", [x("so", hang(2), truong="don_huy", cum="90")], phan="p1"))), [q["id"]])
                    m = self.ap(a, self.go_y(a, "hàng 2 là 90 đơn hủy", [x("so", hang(2), truong="don_huy", cum="90")], cau=q["id"]))
                else:
                    m = self.tra(a, q["id"], ma)
                self.assertEqual(self.hoi(m), [])
                self.ghi(a)
                self.assertEqual({(n[-2:], f): v for (_, n, f), v in self.so_kho().items() if f in ("gmv", "don_huy") and v[1] is not None},
                                 {("14", "don_huy"): (None, 10000 if ma in ("go_giu", "de_cho") else 9000), ("15", "don_huy"): (None, 10000), ("16", "don_huy"): (None, 10000)} | ({("14", "gmv"): ("MYR", 9000)} if ma == "go_giu" else {}))

    def test_tra_loi_so_go_tung_hang(self):
        """KT-0129-186 (QĐ1014, QĐ915): 02 số đã gõ cùng bị hỏi lại, trả lời tại câu cho 01 hàng thì câu còn đúng hàng kia; bấm nút hay gõ tiếp cho hàng kia thì cả 02 câu trả lời cùng còn."""
        for h, ma in ((h, m) for h in (2, 3) for m in ("go_doi", "go_giu", "de_cho", "gõ tiếp")):
            with self.subTest(hang=h, ma=ma):
                self.doCleanups(); self.setUp()
                a = self.nap_bang([(n, "Shop A", 100, 100) for n in I(14, 15, 16)], gmv="Tiền bán (RM)")
                self.ap(a, self.go_y(a, "GMV hàng 2 là 90, hàng 3 là 80", [x("so", hang(2), truong="gmv", cum="90"), x("so", hang(3), truong="gmv", cum="80")], phan="p1"))
                i, = self.hoi(self.ap(a, self.go_y(a, "cột C là đơn hủy", [x("nghia_cot", {}, cot="C", truong="don_huy")], phan="p1")))
                go = lambda r, so: self.ap(a, self.go_y(a, f"hàng {r} là {so} đơn hủy", [x("so", hang(r), truong="don_huy", cum=str(so))], cau=i))
                q, = [q for q in go(h, 70)["cau"] if q["id"] == i]
                self.assertEqual((q["con_lai"], [c["ma"] for c in q["chon"]]), (1, ["go_giu", "go_doi", "de_cho"]))
                m = go(5 - h, 60) if ma == "gõ tiếp" else self.tra(a, i, ma)
                self.assertEqual(([q["id"] for q in m["cau"] if q["con_lai"]], m["duoc_ghi"]), ([], True))
                self.ghi(a)
                kia, cu = str(17 - h), {2: 90, 3: 80}[5 - h]
                ra = {(str(12 + h), "don_huy"): (None, 7000), (kia, "don_huy"): (None, {"go_doi": cu, "gõ tiếp": 60}.get(ma, 100) * 100), ("16", "don_huy"): (None, 10000)}
                self.assertEqual({(n[-2:], f): v for (_, n, f), v in self.so_kho().items() if f in ("gmv", "don_huy") and v[1] is not None}, ra | ({(kia, "gmv"): ("MYR", cu * 100)} if ma == "go_giu" else {}))

    def test_nho_tiep_qua_tep_may_tu_doc(self):
        """Tệp thứ hai máy tự đọc theo điều nhớ và đã ghi, có hàng rõ nghĩa hay không: tệp thứ ba vẫn 0 câu, vẫn nêu cách đọc."""
        for ma, chon, d1, g1, d2, g2, d3, g3 in (
                ("CH4", "cham", I(13, 14, 15), (94000, "95.000", 96000), I(16, 17, 18), ("93.000", "95.000", "97.000"), I(19, 20, 21), ("94.500", "95.500", "96.500")),
                ("CH5", "dm", DM, SO, ("08/12/2026", "09/12/2026", "10/12/2026"), SO, ("11/12/2026", "12/12/2026"), SO[:2])):
            with self.subTest(ma=ma):
                self.ghi(self.hai_tep(d1, g1, ma, chon, d2, g2))
                m = self.xem(self.nap_hai(d3, g3, "c.csv", True))
                self.assertEqual((self.hoi(m), [(q["traloi"]["chon"], q["traloi"]["boi"]) for q in m["cau"] if q["ma"] == ma]), ([], [(chon, "ai")]))
