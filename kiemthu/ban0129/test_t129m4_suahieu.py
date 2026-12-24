"""T129-M4 (QĐ915 điểm 5, QĐ907, QĐ921): "Sửa cách hiểu" ở từng phần của tệp, nút Đổi ở thẻ "AI hiểu là". Số bịa, tên giả, 0 mạng.

Chốt: phần nào của tệp cũng sửa được bằng câu gõ; nhiều trang tính gộp 01 hàng thì sửa 01 lần cho đủ trang; câu đã gõ luôn thấy và bỏ được ở đúng phần;
đang sửa dở thì chưa ghi được."""
import tempfile
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml
from kiemthu.ban0129.test_t129h3_chepso import COT, o_ref
from kiemthu.ban0129.test_t129m4_man04 import ve
from kiemthu.ban0129.test_t129m4_nhieuy import A, NGHIN, USD
from kiemthu.ban0129.test_t129m4_traloikhac import NenMan
from kiemthu.ban0129.test_t129tdc_thu import hang, ngay, x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import bocuc, doctep
from maychu.hethong.mohinh import tudo

TD = ["Ngày", "Shop", "GMV (RM)", "Số đơn"]
HUY = x("nghia_cot", cot="D", truong="don_huy")


class NenSua(NenMan):
    def nap_trang(self, *trang, cot=None):
        """`trang` = (tên, các hàng kể cả tiêu đề[, phần thêm của cách tách]) → tệp Excel nhiều trang tính."""
        with tempfile.TemporaryDirectory() as d:
            than = xlsx(Path(d) / "t.xlsx", [(t[0], hang_xml(o_ref(t[1]))) for t in trang]).read_bytes()
        kh = [{"ten": t[0], "sheet": t[0], "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [dict(c) for c in COT]} | (t[2] if len(t) > 2 else {}) for t in trang]
        for k in kh:
            for c in k.get("cot") or ():
                if c["truong"] == "ngay":
                    c["kieu_ngay"] = ["yyyy-mm-dd"]
        lo = self.lo_moi(than, "so.xlsx")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": kh})
        return lo

    def hai_trang(self, td2=TD, doi=False):
        a = [[f"2026-12-{n:02d}", "Shop A", n * 10, n] for n in (1, 2)]
        b = [[f"2026-12-{n:02d}", "Shop B", n * 100, n + 4] for n in (1, 2)]
        if not doi:
            return self.nap_trang(("Shop A", [TD, *a]), ("Shop B", [td2, *b]))
        cot = [dict(c, cot={"C": "D", "D": "C"}.get(c["cot"], c["cot"])) for c in COT]
        return self.nap_trang(("Shop A", [TD, *a]), ("Shop B", [[*td2[:2], td2[3], td2[2]], *([n, t, d, g] for n, t, g, d in b)], {"cot": cot}))


class KiemMaPhan(NenSua):
    def test_doc_ma(self):
        for ma, mong in (("p1", [1]), ("p3,p1", [1, 3]), ("p1d,p1", [1]), ("p1,x", []), ("", []), (None, []), ("p1," * 3000, []), (["p1"], [])):
            with self.subTest(str(ma)[:20]):
                self.assertEqual(doctep.cac_phan(ma), mong)

    def test_ma_la(self):
        lo = self.hai_trang()
        for ma in ("p9", "p1,p9", "p1;p2"):
            with self.subTest(ma):
                self.assertIn(self.goi_tudo(lo, "", {"goc": "theo nghìn", "phan": ma}).status_code, (404, 409, 422))


class KiemNhieuTrang(NenSua):
    def test_nghia_cot_ca_hai_trang(self):
        for doi in (False, True):
            with self.subTest(khac_cho=doi):
                lo = self.hai_trang(doi=doi)
                t = self.go(lo, "cột D là đơn hủy", tt(HUY), phan="p1,p2")
                self.assertEqual((t["trangthai"], t["phan"]), ("cho_ap", "p1,p2"), t)
                m = self.ap(lo, t)
                self.assertEqual([p["sua"] for p in m["phan"]], [[t["id"]]] * 2)
                self.ghi(lo)
                self.assertEqual((self.so("so_don"), self.so("don_huy")), ({}, {("S1", 1, "don_huy"): 1, ("S1", 2, "don_huy"): 2, ("S2", 1, "don_huy"): 5, ("S2", 2, "don_huy"): 6}))
                self.doCleanups()
                self.setUp()

    def test_mot_trang(self):
        """Chỉ gửi mã 01 phần thì trang kia giữ nguyên."""
        lo = self.hai_trang()
        self.ap(lo, self.go(lo, "cột D là đơn hủy", tt(HUY), phan="p2"))
        self.ghi(lo)
        self.assertEqual((self.so("so_don"), self.so("don_huy")), ({("S1", 1, "so_don"): 1, ("S1", 2, "so_don"): 2}, {("S2", 1, "don_huy"): 5, ("S2", 2, "don_huy"): 6}))

    def test_khong_co_cot_cung_ten_thi_hoi(self):
        lo = self.hai_trang(td2=["Ngày", "Shop", "GMV (RM)", "Số lượng"])
        t = self.go(lo, "cột D là đơn hủy", tt(HUY), phan="p1,p2")
        self.assertEqual((t["trangthai"], t["loi_ma"], tudo.LY["cot"] in self.goi[1][0]), ("loi", "chua_hieu", True))

    def test_nghin_ca_hai_trang_roi_bo(self):
        lo = self.hai_trang()
        t = self.go(lo, "theo nghìn", tt(NGHIN), phan="p1,p2")
        m = self.ap(lo, t)
        self.assertEqual({y["ten"]: y["gmv"]["so"] for y in m["theo_shop"]}, {"Shop A": 3000000, "Shop B": 30000000})
        m = self.goi_tudo(lo, f"/{t['id']}/bo").json()
        self.assertEqual({y["ten"]: y["gmv"]["so"] for y in m["theo_shop"]}, {"Shop A": 3000, "Shop B": 30000})
        self.assertEqual([p["sua"] for p in m["phan"]], [None, None])


class KiemConSot(NenSua):
    def test_doi_cau_hoi_con_loai_tien(self):
        """Gõ "Shop A, tiền USD" rồi bấm nút Shop B: loại tiền còn dùng, hiện ở phần, bỏ riêng được."""
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1))
        t = self.go(lo, "Shop A, tiền USD", tt(A, USD))
        m = self.ap(lo, t)
        self.assertEqual([p["sua"] for p in m["phan"]], [None], "câu hỏi đang dùng thì chỉ hiện ở câu hỏi")
        m = self.tra(lo, "CH8::Tiệm X", "S2")
        self.assertEqual(([p["sua"] for p in m["phan"]], [h["ma"] for h in m["da_go"][t["id"]]["hieu"]]), ([[t["id"]]], ["cach_doc"]))
        self.assertEqual([(y["ten"], y["gmv"]["tien"]) for y in m["theo_shop"]], [("Shop B", "USD")])
        m = self.goi_tudo(lo, f"/{t['id']}/bo").json()
        self.assertEqual(([p["sua"] for p in m["phan"]], [y["ten"] for y in m["theo_shop"]], [y["gmv"]["tien"] for y in m["theo_shop"]]), ([None], ["Shop B"], ["MYR"]))

    def test_doi_shop_con_theo_nghin(self):
        """KT-0129-90: đổi shop mà số vẫn nhân nghìn thì màn phải nói, và bỏ riêng được."""
        lo = self.nap_doc((1, "Tiệm X", 41, 1), (2, "Tiệm X", 42, 1), (3, "Tiệm X", 43, 1))
        t = self.go(lo, "đều là Shop A, số ghi theo nghìn", tt(A, NGHIN))
        self.ap(lo, t)
        m = self.tra(lo, "CH8::Tiệm X", "S2")
        self.assertEqual([(y["ten"], y["gmv"]["so"]) for y in m["theo_shop"]], [("Shop B", 12600000)])
        s = self.man_(m, co=("Đã nhận câu trả lời: “đều là Shop A, số ghi theo nghìn”",))
        d = s.split("\n")
        i = next(i for i, y in enumerate(d) if "Đã nhận câu trả lời: “đều là" in y)
        hieu = " ".join(d[max(0, i - 1):i + 1]).split("Đã nhận")[0].lower()
        self.assertIn("nghìn", hieu, d)
        self.assertNotIn("shop a", hieu, "shop đã đổi thì không nêu là đang dùng")
        m = self.goi_tudo(lo, f"/{t['id']}/bo").json()
        self.assertEqual([(y["ten"], y["gmv"]["so"]) for y in m["theo_shop"]], [("Shop B", 12600)])


class KiemMan(NenSua):
    def test_nut_moi_phan(self):
        lo = self.hai_trang()
        m = self.xem(lo)
        h = ve(m)
        self.assertEqual((h.count("data-cna-sua="), h.count('data-cna-sua="p:p1,p2"')), (1, 1), "02 trang gộp 01 hàng thì 01 nút, đủ mã")
        self.assertIn('aria-expanded="false"', h[h.index("data-cna-sua="):][:80])
        self.man_(m, co=("Sửa cách hiểu",), khong=("Còn 01 chỗ sửa",))

    def test_mo_o(self):
        m = self.xem(self.hai_trang())
        nhap = {"p:p1,p2": ""}
        t = self.man_(m, co=("Phần này cần hiểu thế nào?", "Còn 01 chỗ sửa chưa áp dụng"), nhap=nhap)
        self.assertNotIn("Ghi vào báo cáo\n", t)
        h = ve(m, nhap=nhap)
        self.assertEqual(h.count("<textarea"), 1)
        self.assertRegex(h, r"data-cna-ghi[^>]* disabled")
        self.assertRegex(h, r'class="the cna-c[^"]* sua"')

    def test_go_ap_bo(self):
        lo = self.hai_trang()
        t = self.go(lo, "cột D là đơn hủy", tt(HUY), phan="p1,p2")
        m = self.xem(lo)
        s = self.man_(m, co=("Còn 01 chỗ sửa chưa áp dụng", "Đúng, áp dụng"))
        self.assertIn("Đơn hủy", s)
        m = self.ap(lo, t)
        self.man_(m, co=("Đã nhận câu trả lời: “cột D là đơn hủy”",), khong=("Còn 01 chỗ sửa",))
        r = self.nhan_nut(m, {"cnaSuabo": t["id"], "k": "p:p1,p2"}, tra=[[200, m]])
        self.assertEqual((r["goi"][0][:2], r["nhap"]), (["POST", f"/congnap/lo/L1/tudo/{t['id']}/bo"], {"p:p1,p2": "cột D là đơn hủy"}))

    def test_da_ghi_van_sua_duoc(self):
        lo = self.hai_trang()
        self.ghi(lo)
        m = self.xem(lo)
        self.assertIn('data-cna-sua="p:p1,p2"', ve(m))
        self.man_(m, co=("Còn 01 chỗ sửa chưa áp dụng",), nhap={"p:p1,p2": ""})

    def test_trang_khong_ghi(self):
        """Trang AI cho là không dùng: nút nằm ở dòng báo, ô gõ mở ngay dưới dòng đó."""
        lo = self.nap_trang(("Bán", [TD, ["2026-12-01", "Shop A", 10, 1]]), ("Ghi chú", [["Việc", "Người"], ["Gọi khách", "An"]], {"khuon_dich": "bo_qua", "cot": []}))
        m = self.xem(lo)
        self.assertEqual([p["loai"] for p in m["phan"]][1], "bo_qua")
        h = ve(m)
        k = f'p:{m["phan"][1]["ma"]}'
        self.assertIn(f'data-cna-sua="{k}"', h)
        h = ve(m, nhap={k: "x"})
        self.assertLess(h.index(f'data-cna-sua="{k}"'), h.index("<textarea"))

    def test_dong_bao_loai_tien_chua_ghi(self):
        """Dòng báo loại tiền chưa ghi được có nút, trỏ đúng phần có dòng đó; bấm từ 02 nút thì vẫn 01 ô."""
        thb = [["Ngày", "Shop", "GMV (THB)", "Số đơn"], ["2026-12-01", "Shop B", 50, 1]]
        m = self.xem(self.nap_trang(("Bán", [TD, ["2026-12-01", "Shop A", 10, 1]]), ("Thái", thb)))
        b, = [y for y in m["bao"] if y["ma"] == "tien_chua_ghi"]
        self.assertEqual(b["them"]["cac_trang"], ["Thái"])
        h = ve(m)
        gc = h[h.index("cna-gc co"):]
        ma = gc[gc.index('data-cna-sua="p:') + 16:].split('"')[0]
        self.assertIn("p2", ma.split(","))
        self.assertEqual(ve(m, nhap={"p:" + ma: ""}).count("<textarea"), 1)

    def test_phan_doi_khac_o_van_con(self):
        """Đọc lại tệp mà phần tách khác đi: ô đang gõ không mất."""
        self.assertEqual(ve(self.xem(self.hai_trang()), nhap={"p:p7": "đang gõ dở"}).count("<textarea"), 1)


class KiemNutDoi(NenSua):
    def test_dong_tung_ngay(self):
        m = self.xem(self.hai_trang())
        h = ve(m)
        self.assertIn('data-cna-suaden="p:p1,p2"', h)
        self.assertNotIn("Sắp có", h)
        r = self.nhan_nut(m, {"cnaSuaden": "p:p1,p2"})
        self.assertEqual((r["nhap"], r["goi"]), ({"p:p1,p2": ""}, []))
