"""Số gõ thay chỉ mang loại tiền khi người nạp gõ loại tiền (QĐ915, QĐ50): đổi loại tiền của cột sau đó thì số gõ trần, số gõ kèm chữ nghìn đi theo cột, gõ trước hay chọn trước đều ra như nhau;
số gõ kèm loại tiền thì giữ loại tiền đã gõ, dòng còn số tiền khác của tệp thì hỏi lại. Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129tdc_thu import hang, x


class KiemGoTien(NenGop):
    def chay(self, goc, cum, truoc, hoan):
        """Tệp không ghi loại tiền; gõ GMV hàng 2, chọn MYR (trước hoặc sau khi gõ) rồi đổi sang USD → các câu còn hỏi, tiền theo từng loại."""
        self.doCleanups(); self.setUp()
        cot, f = ("Hoàn", "giatri_hoan") if hoan else ("Số đơn", "so_don")
        lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 7] for n in (14, 15, 16)]), td=["Ngày", "Shop", "GMV", cot], truong=("ngay", "shop", "gmv", f), nho=True)
        c3, = (q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH3")
        if truoc:
            self.tra(lo, c3, "MYR")
        self.ap(lo, self.go_y(lo, goc, [x("so", hang(2), truong="gmv", cum=cum)], phan="p1"))
        m = self.tra(lo, c3, "USD")
        return [q["ly"] for q in m["cau"] if q["con_lai"]], {(y["gmv"] or {}).get("tien"): (y["gmv"] or {}).get("so") for y in m["theo_shop"] or ()}

    def test_doi_loai_tien_sau(self):
        for goc, cum in (("GMV hàng 2 là 90000", "90000"), ("GMV hàng 2 là 90 nghìn", "90")):
            for truoc in (True, False):
                for hoan in (False, True):
                    with self.subTest(goc=goc, chon_truoc=truoc, co_hoan=hoan):
                        self.assertEqual(self.chay(goc, cum, truoc, hoan), ([], {"USD": 9020000}))

    def test_go_kem_loai_tien(self):
        for truoc in (True, False):
            with self.subTest(chon_truoc=truoc):
                self.assertEqual(self.chay("GMV hàng 2 là 90000 MYR", "90000", truoc, False), ([], {"MYR": 9000000, "USD": 20000}))
                self.assertEqual(self.chay("GMV hàng 2 là 90000 MYR", "90000", truoc, True)[0], ["tien_khac"])
