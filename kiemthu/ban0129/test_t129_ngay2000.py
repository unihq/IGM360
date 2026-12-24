"""KT-0129-211: số của ngày 01/01/2000, 02/01/2000 (tuần 52 của năm 1999) vào sổ thì Bảng điều hành vẫn mở được, xem được ở tháng và tuần chứa ngày đó. Tên giả, số giả."""
from datetime import date, timedelta

from kiemthu.ban0129.test_t129c1_ghiso import BA, NenGhi
from maychu.hethong.mohinh import docgia, tukiem


class KiemDauNam2000(NenGhi):
    AI_TRA_LOI = False

    def bang(self, **q):
        r = self.c.get("/api/dieuhanh/solieu", params=q)
        self.assertEqual(r.status_code, 200, r.text[:300])
        return r.json()

    def nap_o(self, *hang, kieu="yyyy-mm-dd"):
        """Nạp tệp có ô ngày ghi nguyên chữ `hang[i][0]` → mã lô, đã đọc xong."""
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{"ten": "chính", "sheet": "(tệp CSV)", "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [
            {"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": [kieu]} if f == "ngay" else {}) for c, f, k in zip("ABCD", BA, ("ngay", "chu", "tien", "so"))]}]}
        lo = self.lo_moi("\n".join(["Ngày;Shop;GMV (RM);Số đơn", *(";".join(map(str, h)) for h in hang)]).encode(), "so.csv")
        self.doc(lo, ct)
        return lo

    def tra_het(self, lo, *chon):
        """Trả lời từng câu tới khi hết: câu có nút trong `chon` thì bấm nút đó, câu khác lấy nút đầu."""
        for _ in range(6):
            x = self.xem(lo)
            if not (q := next((q for q in x["cau"] if q["traloi"] is None), None)):
                return x
            ma = [c["ma"] for c in q["chon"]]
            self.tra(lo, q["id"], next((k for k in ma if k in chon), ma[0]))
        self.fail("hỏi mãi không hết")

    def mo_het(self, thang):
        """Mở màn mặc định, rồi mở mọi tháng, mọi tuần trong danh sách; tháng `thang` phải có số."""
        ky = self.bang()["loc"]["ky"]
        for k in (*ky["thang"], *ky["tuan"]):
            with self.subTest(ky=k["ma"]):
                self.assertTrue(self.bang(ky=k["ma"])["co_dulieu"])
        self.assertIn(thang, [k["ma"] for k in ky["thang"]])
        return ky

    def test_ngay_dau_nam_2000(self):
        for ngay in ("2000-01-01", "2000-01-02", "2000-01-03"):
            with self.subTest(ngay):
                self.doCleanups()
                self.setUp()
                lo = self.nap_o(("2026-12-10", "Shop A", 50, 1), (ngay, "Shop A", 100, 2))
                self.tra_het(lo)
                self.ghi(lo)
                self.assertEqual(self.dc("SELECT count(*) FROM chiso_shop WHERE ngay = ?", ngay)[0][0], 2, "số của ngày đó vẫn vào sổ")
                ky = self.mo_het("2000-01")
                self.assertEqual([k["ma"] for k in ky["tuan"]], ["2026-W50", "2000-W01" if ngay == "2000-01-03" else "1999-W52"], "tuần 52 năm 1999 chỉ có khi sổ có số của ngày trong tuần đó")
                self.assertEqual([x["so"] for x in self.bang(ky="2000-01")["the"]["doanhthu"]["gmv"]], [10000])

    def test_nam_ghi_hai_so(self):
        lo = self.nap_o(("10/12/2026", "Shop A", 50, 1), ("01/01/00", "Shop A", 100, 2), kieu="dd/mm/yyyy")
        self.tra_het(lo, "dm")
        self.ghi(lo)
        self.assertEqual(self.dc("SELECT count(*) FROM chiso_shop WHERE ngay = '2000-01-01'")[0][0], 2)
        self.mo_het("2000-01")

    def test_o_ghi_khoang_ngay(self):
        """Ô ghi khoảng ngày bắt đầu 01/01/2000: đọc được tệp, hỏi như mọi tuần lệch, ghi xong mở được Bảng điều hành."""
        for den in range(2, 8):
            with self.subTest(den=den):
                self.doCleanups()
                self.setUp()
                lo = self.nap_o(("10/12/2026", "Shop A", 50, 1), (f"01/01/2000 - {den:02d}/01/2000", "Shop A", 100, 2), kieu="dd/mm/yyyy")
                x = self.tra_het(lo, "dm", "ghi_tuan")
                self.assertTrue(x["duoc_ghi"])
                self.ghi(lo)
                self.assertEqual(self.dc("SELECT DISTINCT ky FROM chiso_shop WHERE ngay IS NULL"), [("1999-W52" if den < 5 else "2000-W01",)])
                self.assertTrue(self.bang()["loc"]["ky"]["tuan"])

    def test_ngay_dung_ten_ca_tuan(self):
        """Ngày đầu, ngày cuối của tuần: mọi ngày trong 08 ngày đầu năm 2000 đều đổi ra kỳ, không ném lỗi."""
        for n in range(1, 9):
            for chon in ("tuan_dau", "tuan_cuoi"):
                with self.subTest(n=n, chon=chon):
                    self.assertTrue(docgia.dau_cuoi(tukiem._Kiem._doi_ngay(f"2000-01-{n:02d}", chon, False)))

    def test_moi_ngay_nam_trong_tuan_cua_no(self):
        """Mọi ngày 2000–2099: tuần chứa ngày đó đổi ngược ra khoảng ngày, và khoảng đó có ngày đó."""
        n = date(2000, 1, 1)
        while n.year < 2100:
            ngay = n.isoformat()
            tu, den = docgia.khoang(docgia.tuan_cua(ngay))
            self.assertTrue(tu <= ngay <= den, ngay)
            n += timedelta(1)
        self.assertEqual([docgia.tuan_cua(x) for x in ("2000-01-01", "2000-01-03", "2021-01-01", "2027-01-03")], ["1999-W52", "2000-W01", "2020-W53", "2026-W53"])
        for la in ("1999-W51", "1999-12", "1999-12-31", "1999-W53", "2100-01", "2000-W53"):
            self.assertFalse(docgia.la_ky(la), la)


del NenGhi
