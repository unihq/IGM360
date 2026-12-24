"""Hàng gõ chuyển sang shop khác được xử lý như tệp ghi thẳng tên shop đó (KT-0129-157, 158, 160; QĐ924, QĐ935, QĐ50, QĐ915): điều máy đã tự chọn theo shop cũ thì chọn
lại, shop mới đã biết thì theo đúng shop mới, chưa biết thì hỏi, chỉ các hàng đó chờ; điều người nạp đã trả lời thì giữ."""
import json
import unittest
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, NenBang, T, bang, hang, x
from maychu.hethong import bocuc, congnap, doctep

TRUOC = ("2026-12-08", "2026-12-09", "2026-12-10")
CAU = "CH3:(tệp CSV):1"
CACH = (("hàng 4 là Shop B", hang(4), (2,)), ("hàng 3 đến 4 là Shop B", hang(3, 4), (1, 2)), ("Shop A là Shop B", {"ten": "Shop A"}, (0, 1, 2)))
tien = lambda ma, ten: x("cach_doc", {"ten": ten}, tien=ma)


class KiemDoiShop(NenBang):
    def tep(self, hang_, ten, nho=True):
        return self.nap_bang(hang_, gmv="GMV", e="Hoàn", ten=ten, nho=nho)

    def dung(self, b, nho_b):
        """Shop A đã trả lời MYR ở tệp trước; Shop B khai `b`, `nho_b` = loại tiền đã trả lời cho Shop B ở tệp trước."""
        self.doCleanups()
        self.setUp()
        self.dc(f"UPDATE shop SET tien_ma = '{b}' WHERE ma = 'S2'")
        a = self.tep([*bang("Shop A", TRUOC), *(bang("Shop B", TRUOC) if nho_b else [])], "a.csv", nho=False)
        q, = self.hoi(self.xem(a))
        if nho_b:
            self.ap(a, self.go_y(a, f"Shop A tiền MYR, Shop B tiền {nho_b}", [tien("MYR", "Shop A"), tien(nho_b, "Shop B")], cau=q))
        else:
            self.tra(a, q, "MYR")
        self.ghi(a)
        lo = self.tep(bang("Shop A", NGAY), "b.csv")
        self.assertEqual(self.hoi(self.xem(lo)), [], "shop A đã nhớ MYR: máy tự chọn")
        return lo

    def go_shop(self, lo, chu, cho):
        r = self.go_y(lo, chu, [x("shop", cho, shop="Shop B")], phan="p1")
        self.assertEqual(r["trangthai"], "cho_ap", r["loi_ma"])
        return self.ap(lo, r)

    def gmv(self):
        return {n: (s, t) for (s, n, f), (t, _) in self.so_kho().items() if f == "gmv" and n in NGAY}

    def mong(self, r, b):
        return {n: ("S2", b) if i in r else ("S1", "MYR") for i, n in enumerate(NGAY) if i not in r or b}

    def ghi_lai(self, lo):
        so = self.so_kho()
        for _ in 1, 2:
            self.ghi(lo, ghi_lai=True)
            self.assertEqual((self.so_kho(), self.hoi(self.xem(lo))), (so, []), "mở lại, ghi lại: sổ nguyên, không hỏi lại")

    def test_shop_moi_da_nho_thi_theo_shop_moi(self):
        """Shop B đã trả lời USD ở tệp trước: hàng gõ sang Shop B là USD, không hỏi, hàng còn lại vẫn MYR."""
        for b in "USD", "MYR":
            for chu, cho, r in CACH:
                with self.subTest(khai=b, go=chu):
                    lo = self.dung(b, "USD")
                    self.assertEqual(self.hoi(self.go_shop(lo, chu, cho)), [])
                    self.ghi(lo)
                    self.assertEqual(self.gmv(), self.mong(r, "USD"))
                    self.ghi_lai(lo)

    def test_go_o_cau_chua_co_cong_ty(self):
        """KT-0129-169: gõ "là Shop A" ở câu CH9 cũng là chuyển hàng sang shop khác: theo loại tiền đã nhớ của Shop A, mở lại, ghi lại không hỏi thêm, tên Shop B không bị nhớ thành Shop A."""
        for nho_b in "MYR", "USD":
            with self.subTest(nho_b=nho_b):
                self.dung("USD" if nho_b == "USD" else "MYR", nho_b)
                self.dc("UPDATE shop SET congty_id = NULL WHERE ma = 'S2'")
                lo = self.tep([*bang("Shop A", NGAY[:2]), *bang("Shop B", NGAY[2:])], "c.csv")
                i, = self.hoi(self.xem(lo))
                self.assertEqual(i, "CH9::S2")
                m = self.ap(lo, self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], cau=i))
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                self.assertEqual(self.gmv(), {n: ("S1", "MYR") for n in NGAY})
                self.ghi_lai(lo)
                m = self.xem(lo)
                self.assertEqual([(q["id"], q["traloi"]["chon"]) for q in m["cau"] if q["ma"] in ("CH8", "CH9")], [("CH9::S2", "tudo")])
                kq = json.loads(self.sql("Viecnen", "SELECT ketqua_json FROM viecnen WHERE json_extract(ketqua_json, '$.ghi') IS NOT NULL ORDER BY rowid DESC LIMIT 1")[0][0])
                self.assertNotIn("Shop B", kq["ghi"][0]["ten_shop"])

    def test_shop_moi_chua_ro_thi_hoi(self):
        for chu, cho, r in CACH:
            for chon in "USD", "MYR":
                with self.subTest(go=chu, chon=chon):
                    lo = self.dung("USD", None)
                    m = self.go_shop(lo, chu, cho)
                    q = next(q for q in m["cau"] if q["id"] == CAU)
                    self.assertEqual((self.hoi(m), q["so_dong"], [x["ten"] for x in q["dulieu"]["shop"] if x["shop"] == "S2"]), ([CAU], len(r), ["Shop B"]))
                    self.assertEqual(self.hoi(self.tra(lo, CAU, chon)), [])
                    self.ghi(lo)
                    self.assertEqual(self.gmv(), self.mong(r, chon))
                    self.ghi_lai(lo)

    def test_de_cho_chi_giu_cac_hang_do(self):
        lo = self.dung("USD", None)
        self.go_shop(lo, *CACH[0][:2])
        self.assertTrue(self.tra(lo, CAU, "de_cho")["duoc_ghi"])
        self.ghi(lo)
        self.assertEqual(self.gmv(), self.mong((2,), None))
        self.tra(lo, CAU, "USD")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.gmv(), self.mong((2,), "USD"))
        self.ghi_lai(lo)

    def test_de_cho_o_tep_ghi_thang_ten_shop(self):
        """Tệp ghi thẳng Shop A đã nhớ MYR, Shop B chưa rõ: để chờ Shop B rồi trả lời sau thì chỉ Shop B theo câu trả lời, Shop A vẫn MYR (QĐ924, QĐ956)."""
        for ghi in (False, True):
            with self.subTest(ghi_truoc=ghi):
                self.dung("USD", None)
                lo = self.tep([*bang("Shop A", NGAY[:2]), *bang("Shop B", NGAY[2:], (1201,))], "c.csv")
                self.assertEqual(self.hoi(self.xem(lo)), [CAU])
                self.tra(lo, CAU, "de_cho")
                if ghi:
                    self.ghi(lo)
                self.assertEqual(self.hoi(self.tra(lo, CAU, "USD")), [])
                self.ghi(lo, ghi_lai=ghi)
                self.assertEqual(self.gmv(), self.mong((2,), "USD"))
                self.ghi_lai(lo)

    def test_theo_phan_khai_chi_can_shop_da_ro(self):
        """Shop A đủ 14 ngày số cũ nên theo loại tiền đã khai, Shop B khai USD chưa có số: chỉ hỏi hàng Shop B, dù tệp ghi thẳng hay gõ đổi; máy không trả lời rồi tự bỏ mãi."""
        cu = [[f"2026-11-{i:02d}", "Shop A", 1000 + i, 5, 5] for i in range(10, 25)]
        that, dem = doctep.tinh_tu_tep, []

        def tinh(*a, **k):
            dem.append(1)
            self.assertLess(len(dem), 12, "tính lại mãi không dừng")
            return that(*a, **k)
        for thang in True, False:
            with self.subTest(ghi_thang=thang), mock.patch.object(doctep, "tinh_tu_tep", tinh):
                self.doCleanups()
                self.setUp()
                dem.clear()
                self.dc("UPDATE shop SET tien_ma = 'USD' WHERE ma = 'S2'")
                a = self.nap_bang(cu, ten="a.csv", nho=False)
                self.assertEqual(self.hoi(self.xem(a)), [])
                self.ghi(a)
                h = bang("Shop A", NGAY)
                if thang:
                    h[2][1] = "Shop B"
                lo = self.tep(h, "b.csv", nho=False)
                m = self.xem(lo) if thang else self.go_shop(lo, *CACH[0][:2])
                self.assertEqual((self.hoi(m), [q["con_lai"] for q in m["cau"] if q["id"] == CAU]), ([CAU], [1]))
                self.tra(lo, CAU, "USD")
                self.ghi(lo)
                self.assertEqual(self.gmv(), self.mong((2,), "USD"))
                self.ghi_lai(lo)

    def test_may_tu_tra_loi_roi_bo_luon_dung(self):
        """Dù điều máy dựa vào bị coi là hết dùng ở mọi lần xét, máy chỉ trả lời lại 01 lần rồi hỏi người nạp."""
        lo, dem, that = self.dung("USD", None), [], doctep.tinh_tu_tep

        def tinh(*a, **k):
            dem.append(1)
            self.assertLess(len(dem), 6, "tính lại mãi không dừng")
            return that(*a, **k)
        het = lambda kq, *_: {i for i, t in kq["traloi"].items() if t.get("boi") == "ai" and i.startswith("CH3")}
        with mock.patch.object(doctep, "_het_dung", het), mock.patch.object(doctep, "tinh_tu_tep", tinh):
            self.assertEqual((self.hoi(self.xem(lo)), len(dem)), ([CAU], 2))

    def test_cung_loai_tien_da_nho_thi_khong_hoi(self):
        lo = self.dung("MYR", "MYR")
        self.assertEqual(self.hoi(self.go_shop(lo, *CACH[0][:2])), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), self.mong((2,), "MYR"))

    def test_nguoi_nap_da_ro_thi_khong_hoi(self):
        """Loại tiền do người nạp trả lời cho cả bảng, hoặc gõ rõ cho hàng đó: không hỏi lại (QĐ931)."""
        lo = self.dung("USD", None)
        self.tra(lo, CAU, None)
        self.tra(lo, CAU, "MYR")
        self.assertEqual(self.hoi(self.go_shop(lo, *CACH[0][:2])), [])
        lo = self.dung("USD", None)
        r = self.go_y(lo, "hàng 4 là Shop B, tiền USD", [x("shop", hang(4), shop="Shop B"), x("cach_doc", hang(4), tien="USD")], phan="p1")
        self.assertEqual(self.hoi(self.ap(lo, r)), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), self.mong((2,), "USD"))

    def test_nguoi_nap_da_tra_loi_shop_moi_da_nho(self):
        """Người nạp trả lời loại tiền khi bảng chỉ có Shop A, rồi gõ hàng sang Shop B đã nhớ MYR: Shop A giữ câu trả lời, Shop B theo MYR, không hỏi (QĐ924, QĐ931)."""
        lo = self.dung("MYR", "MYR")
        self.tra(lo, CAU, None)
        self.tra(lo, CAU, "USD")
        self.assertEqual(self.hoi(self.go_shop(lo, *CACH[0][:2])), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), {NGAY[0]: ("S1", "USD"), NGAY[1]: ("S1", "USD"), NGAY[2]: ("S2", "MYR")})
        self.ghi_lai(lo)

    def test_nguoi_nap_chon_sau_khi_go_thi_giu(self):
        """Đã gõ 01 hàng sang Shop B, người nạp chọn MYR cho cả bảng, rồi gõ thêm 01 hàng sang Shop B: hai hàng đều MYR như người nạp chọn, không về USD đã nhớ (QĐ931)."""
        for dau, sau in (3, 4), (4, 3), (2, 4):
            with self.subTest(dau=dau, sau=sau):
                lo = self.dung("VND", "USD")
                self.go_shop(lo, f"hàng {dau} là Shop B", hang(dau))
                self.tra(lo, CAU, None)
                self.tra(lo, CAU, "MYR")
                self.assertEqual(self.hoi(self.go_shop(lo, f"hàng {sau} là Shop B", hang(sau))), [])
                self.ghi(lo)
                self.assertEqual(self.gmv(), self.mong((dau - 2, sau - 2), "MYR"))
                self.ghi_lai(lo)

    def hai_bang(self, tren, duoi, ten, nho=True):
        """02 bảng cùng bố cục, bảng dưới cách bảng trên 01 hàng trống."""
        cot = [{"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, f, k in zip("ABCD", ("ngay", "shop", "gmv", "so_don"), ("ngay", "chu", "tien", "so"))]
        dau2 = len(tren) + 3
        khoi = [{"ten": t, "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [r], "hang_dau": r + 1, "hang_cuoi": r + len(h), "cot": cot} for t, r, h in (("trên", 1, tren), ("dưới", dau2, duoi))]
        tieu = ["Ngày;Shop;GMV;Số đơn"]
        dong = lambda ds: [";".join(map(str, h[:4])) for h in ds]
        lo = self.lo_moi("\n".join([*tieu, *dong(tren), "", *tieu, *dong(duoi)]).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi})
        return lo

    def test_nguoi_nap_chon_o_bang_nay_go_o_bang_kia(self):
        """02 bảng cùng trang: người nạp chọn MYR cho bảng trên (đã có hàng gõ sang Shop B), rồi gõ 01 hàng bảng dưới sang Shop B: bảng trên giữ MYR, bảng dưới theo USD đã nhớ."""
        self.dc("UPDATE shop SET tien_ma = 'VND' WHERE ma = 'S2'")
        cu = ["2026-12-%02d" % i for i in range(1, 9)]
        moi = ["2026-12-%02d" % i for i in range(14, 20)]
        a = self.hai_bang([*bang("Shop A", cu[:3]), *bang("Shop B", cu[:3])], [*bang("Shop A", cu[4:7]), *bang("Shop B", cu[4:7])], "a.csv", nho=False)
        for q in self.hoi(self.xem(a)):
            if q in self.hoi(self.xem(a)):
                self.ap(a, self.go_y(a, "Shop A tiền MYR, Shop B tiền USD", [tien("MYR", "Shop A"), tien("USD", "Shop B")], cau=q))
        self.assertEqual(self.hoi(self.xem(a)), [])
        self.ghi(a)
        lo = self.hai_bang(bang("Shop A", moi[:3]), bang("Shop A", moi[3:]), "b.csv")
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.go_shop(lo, "hàng 3 là Shop B", hang(3))
        self.tra(lo, CAU, None)
        self.tra(lo, CAU, "MYR")
        self.assertEqual(self.hoi(self.ap(lo, self.go_y(lo, "hàng 8 là Shop B", [x("shop", hang(8), shop="Shop B")], phan="p2"))), [])
        self.ghi(lo)
        ra = {n: (s, t) for (s, n, f), (t, _) in self.so_kho().items() if f == "gmv" and n in moi}
        self.assertEqual(ra, {n: ("S1", "MYR") for n in moi} | {moi[1]: ("S2", "MYR"), moi[4]: ("S2", "USD")})
        self.ghi_lai(lo)

    def test_don_vi_nguoi_nap_chon_sau_khi_go_thi_giu(self):
        """Như trên với đơn vị: đã gõ 01 hàng sang Shop B (đã nhớ số đủ), người nạp chọn theo nghìn cho cả bảng rồi gõ thêm 01 hàng sang Shop B."""
        a = self.nap_bang([*bang("Shop A", TRUOC), *bang("Shop B", TRUOC)], ten="a.csv", nho=False)
        self.ap(a, self.go_y(a, "Shop A tính theo nghìn, Shop B đủ số", [x("cach_doc", {"ten": t}, he_so=n) for t, n in (("Shop A", 1000), ("Shop B", 1))], phan="p1"))
        self.ghi(a)
        lo = self.nap_bang(bang("Shop A", NGAY), ten="b.csv")
        self.go_shop(lo, "hàng 3 là Shop B", hang(3))
        cau = next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH14")
        self.tra(lo, cau, None)
        m = self.tra(lo, cau, 1000)
        truoc = {q["id"]: q["dulieu"].get("giu") for q in m["cau"]}
        self.go_shop(lo, "hàng 4 là Shop B", hang(4))
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        b = {n: v[1] for (s, n, f), v in self.so_kho().items() if f == "gmv" and s == "S2" and n in NGAY}
        self.assertEqual(b[NGAY[2]] // 1200, b[NGAY[1]] // 1100, truoc)          # 02 hàng của Shop B cùng 01 đơn vị
        self.ghi_lai(lo)

    def test_doi_roi_doi_ve(self):
        """Hàng 4 gõ sang Shop B rồi gõ về Shop A: như chưa đổi."""
        for nho_b in (None, "USD"):
            for tay in (False, True):
                with self.subTest(nho_b=nho_b, nguoi_tra_loi=tay):
                    lo = self.dung("USD", nho_b)
                    if tay:
                        self.tra(lo, CAU, None)
                        self.tra(lo, CAU, "MYR")
                    lay = lambda m: ([(q["id"], (q["traloi"]["chon"], q["traloi"]["boi"]) if q["traloi"] else None) for q in m["cau"]], m["theo_shop"], m["duoc_ghi"])
                    truoc = lay(self.xem(lo))
                    self.go_shop(lo, *CACH[0][:2])
                    r = self.go_y(lo, "hàng 4 là Shop A", [x("shop", hang(4), shop="Shop A")], phan="p1")
                    self.assertEqual(r["trangthai"], "cho_ap", r["loi_ma"])
                    self.assertEqual(lay(self.ap(lo, r)), truoc)
                    self.ghi(lo)
                    self.assertEqual(self.gmv(), self.mong((), None) | {NGAY[2]: ("S1", "MYR")})
                    self.ghi_lai(lo)

    def test_lo_luu_truoc_khi_co_dau(self):
        """Lô đã ghi từ lúc câu trả lời chưa lưu kèm dấu các hàng gõ chuyển shop: mở lại, ghi lại thì sổ không đổi, không hỏi lại."""
        lo = self.dung("USD", "USD")
        self.ghi(lo)

        def bo(c):
            for viec, kq in c.execute("SELECT id, ketqua_json FROM viecnen WHERE ketqua_json LIKE '%shop_go%'").fetchall():
                kq = json.loads(kq)
                for t in kq["traloi"].values():
                    t.pop("shop_go", None)
                c.execute("UPDATE viecnen SET ketqua_json = ? WHERE id = ?", (json.dumps(kq, ensure_ascii=False), viec))
                self.bo = True
        self.bo = False
        congnap._giao_dich("Viecnen", None, bo)
        self.assertTrue(self.bo)
        self.ghi_lai(lo)
        self.assertEqual(self.gmv(), self.mong((), None) | {NGAY[2]: ("S1", "MYR")})

    def test_tep_co_ca_hai_shop(self):
        """Máy trả lời theo từng tên shop: hàng của Shop A gõ sang Shop B theo loại tiền của Shop B."""
        self.dung("USD", "USD")
        lo = self.tep([*bang("Shop A", NGAY), *bang("Shop B", ("2026-12-18", "2026-12-19", "2026-12-20"), (1301, 1401, 1501))], "c.csv")
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.assertEqual(self.hoi(self.go_shop(lo, *CACH[0][:2])), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), self.mong((2,), "USD"))
        self.assertEqual(self.so_kho()["S2", "2026-12-18", "gmv"], ("USD", 130100))

    def test_hien_ten_trong_tep(self):
        """Dòng gốc vẫn hiện tên shop ghi trong tệp; gõ tiếp "Shop A …" vẫn hiểu là các hàng tệp ghi Shop A."""
        lo = self.dung("USD", "USD")
        m = self.go_shop(lo, *CACH[0][:2])
        self.assertEqual([y["o"][1] for p in m["phan"] for y in p["mau"]], ["Shop A"] * 3)
        r = self.go_y(lo, "Shop A là Shop B", [x("shop", {"ten": "Shop A"}, shop="Shop B")], phan="p1")
        self.assertEqual((r["trangthai"], r["hieu"][0]["cho"]), ("cho_ap", {"ten": "Shop A"}))
        self.assertEqual(self.hoi(self.ap(lo, r)), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), self.mong((0, 1, 2), "USD"))

    def test_don_vi(self):
        """Shop A đã trả lời số tính theo nghìn, tệp sau không ghi đơn vị: hàng gõ sang Shop B không tự nhân 1.000."""
        for nho_b in (None, 1, 1000):
            with self.subTest(nho_b=nho_b):
                self.doCleanups()
                self.setUp()
                a = self.nap_bang([*bang("Shop A", TRUOC), *(bang("Shop B", TRUOC) if nho_b else [])], ten="a.csv", nho=False)
                go = [x("cach_doc", {"ten": t}, he_so=n) for t, n in (("Shop A", 1000), ("Shop B", nho_b)) if n]
                r = self.go_y(a, "Shop A tính theo nghìn" + (f", Shop B {'đủ số' if nho_b == 1 else 'theo nghìn'}" if nho_b else ""), go, phan="p1")
                self.assertEqual(r["trangthai"], "cho_ap", r["loi_ma"])
                self.assertEqual(self.hoi(self.ap(a, r)), [])
                self.ghi(a)
                lo = self.nap_bang(bang("Shop A", NGAY), ten="b.csv")
                self.assertEqual(self.hoi(self.xem(lo)), [])
                m = self.go_shop(lo, *CACH[0][:2])
                self.assertEqual({i[:4] for i in self.hoi(m)}, set() if nho_b else {"CH14"})
                for i in self.hoi(m):
                    self.assertEqual(next(q["so_dong"] for q in m["cau"] if q["id"] == i), 1)
                    self.tra(lo, i, 1)
                self.ghi(lo)
                n = self.so_kho()["S2", NGAY[2], "gmv"][1]
                self.assertEqual((self.so_kho()["S1", NGAY[0], "gmv"][1], n), (100000000, 120000 * (nho_b or 1)))
                self.ghi_lai(lo)

    def _o_hong(self, ten, tep, gia, so=None):
        """Tệp có ô GMV ngày cuối ghi "abc"; `so` = số người nạp gõ thay rồi ghi."""
        lo = self.nap_bang(bang(ten, NGAY, (*gia, "abc")), ten=tep, nho=False)
        if so:
            self.ap(lo, self.go_y(lo, f"GMV hàng 4 là {so}", [x("so", hang(4), truong="gmv", cum=so)], ma="CH12"))
            self.ghi(lo)
        return lo

    def test_so_go_thay_cua_dung_shop(self):
        """Số người nạp gõ thay ô hỏng ở tệp trước chỉ dùng cho đúng shop đó: hàng gõ sang shop khác thì theo số của shop kia, chưa có thì hỏi (QĐ915)."""
        for so_b in (None, "1888"):
            with self.subTest(so_b=so_b):
                self.doCleanups()
                self.setUp()
                self._o_hong("Shop A", "a.csv", (1000, 1100), "1777")
                if so_b:
                    self._o_hong("Shop B", "b.csv", (1000, 1100), so_b)
                lo = self._o_hong("Shop A", "c.csv", (1005, 1105))
                self.assertEqual(self.hoi(self.xem(lo)), [], "cùng shop, cùng ngày, chữ trong ô như cũ: dùng số đã gõ")
                m = self.go_shop(lo, "Shop A là Shop B", {"ten": "Shop A"})
                self.assertEqual([i[:4] for i in self.hoi(m)], [] if so_b else ["CH12"])
                if so_b:
                    self.ghi(lo)
                    self.assertEqual((self.so_kho()["S2", NGAY[2], "gmv"], self.so_kho()["S1", NGAY[2], "gmv"]), (("MYR", 188800), ("MYR", 177700)))


if __name__ == "__main__":
    unittest.main()
