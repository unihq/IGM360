"""T129-S09, S10, S11 (QĐ1034, QĐ1036): câu nêu tệp ghi khác lần trước, 02 shop trùng tên có sẵn nút, câu báo nêu đúng số Excel hiện. Đọc tới chữ trên màn. Số giả, tên giả, 0 mạng."""
import unittest

from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_nhanrieng import KiemNhanRieng as _N
from kiemthu.ban0129.test_t129m4_bangy import NenBang
from maychu.dulieu import ketnoi
from maychu.hethong import congnap, ghiso


def man(m):
    return " ".join(chu(ve(m))).replace("\u00a0", " ").replace("\u2060", "")


class KiemKhacLanTruoc(NenBang):
    def hai_tep(self, hang1, hang2, tl=None, td1="Tiền bán (RM)", td2="Tiền bán (RM)"):
        """Ghi tệp 1, nạp tệp 2 cùng bố cục → (câu đang hỏi của tệp 2 | None, chữ trên màn, mã tệp 2). Tệp đầu tiên không được có câu "Lần trước"."""
        a = self.nap_bang(hang1, gmv=td1, ten="a.csv", nho=True)
        m = self.xem(a)
        self.assertNotIn("Lần trước", man(m))
        for i in self.hoi(m):
            m = self.tra(a, i, tl)
        self.ghi(a)
        b = self.nap_bang(hang2, gmv=td2, ten="b.csv", nho=True)
        m = self.xem(b)
        h = self.hoi(m)
        return next((q for q in m["cau"] if h and q["id"] == h[0]), None), man(m), b

    def gmv(self):
        return {(s, n): v[1] / 100 for (s, n, f), v in self.so_kho().items() if f == "gmv"}

    def test_loai_tien(self):
        cu = [("2026-12-14", "Shop A", 100, 5), ("2026-12-15", "Shop A", 110, 5)]
        moi = lambda shop: [("2026-12-16", shop, 120000, 5), ("2026-12-17", shop, 130000, 5)]
        q, t, b = self.hai_tep(cu, moi("Shop A"), td2="Tiền bán (₫)")
        self.assertIn("Lần trước các cột tiền ghi RM, tệp này ghi ₫. Dùng tiền gì?", t)
        self.assertEqual((q["dulieu"]["truoc"], q["dulieu"]["nay"]), ("MYR", "VND"))
        self.tra(b, q["id"], "VND")
        self.ghi(b)
        self.assertEqual(self.so_kho()["S1", "2026-12-16", "gmv"][1], 120000)          # tiền đồng không có số lẻ

    def test_loai_tien_ghi_bang_ma(self):
        t = self.hai_tep([("2026-12-14", "Shop A", 100, 5)], [("2026-12-16", "Shop A", 120000, 5)], td1="Tiền bán (MYR)", td2="Tiền bán (VND)")[1]
        self.assertIn("Lần trước các cột tiền ghi MYR, tệp này ghi VND. Dùng tiền gì?", t)

    def test_dau_so(self):
        q, t, b = self.hai_tep([("2026-12-14", "Shop A", "1.250", 5), ("2026-12-15", "Shop A", "1.300", 5)],
                               [("2026-12-16", "Shop A", "1,300", 5), ("2026-12-17", "Shop A", "1,250.50", 5), ("2026-12-18", "Shop A", "300", 5)], "cham")
        self.assertIn("Lần trước dấu chấm là ngăn nghìn, tệp này ghi “1,250.50”. Dấu chấm là gì?", t)
        self.assertEqual([x["chu"] for x in q["dulieu"]["mau"]], ["1,250.50", "1,300"])
        self.assertEqual([c["ma"] for c in q["chon"]], ["phay", "de_cho"])
        self.tra(b, q["id"], "phay")
        self.ghi(b)
        so = self.gmv()
        self.assertEqual([so["S1", f"2026-12-{n}"] for n in (14, 15, 16, 17, 18)], [1250, 1300, 1300, 1250.5, 300])

    def test_dau_so_chieu_nguoc(self):
        q, t, _ = self.hai_tep([("2026-12-14", "Shop A", "1,250", 5), ("2026-12-15", "Shop A", "1,300", 5)], [("2026-12-16", "Shop A", "1.300", 5), ("2026-12-17", "Shop A", "1.250,50", 5)], "phay")
        self.assertIn("Lần trước dấu phẩy là ngăn nghìn, tệp này ghi “1.250,50”. Dấu phẩy là gì?", t.replace("Lần trước dấu chấm là dấu thập phân", "Lần trước dấu phẩy là ngăn nghìn").replace("Dấu chấm là gì", "Dấu phẩy là gì"))
        self.assertEqual([c["ma"] for c in q["chon"]], ["cham", "de_cho"])

    def test_thu_tu_ngay(self):
        q, t, b = self.hai_tep([("05/10/2026", "Shop A", 100, 5), ("06/10/2026", "Shop A", 110, 5)], [("11/05/2026", "Shop A", 100, 5), ("11/25/2026", "Shop A", 110, 5)], "dm")
        self.assertIn("Lần trước ghi ngày/tháng, tệp này ghi “11/25/2026”. Đọc là tháng/ngày?", t)
        self.assertNotIn("ngày 11 tháng 25", t)
        self.assertNotIn("Ngày/tháng", t)          # bảng chỉ có cột cách đọc có thật
        self.tra(b, q["id"], "md")
        self.ghi(b)
        self.assertEqual({n for _, n in self.gmv()}, {"2026-10-05", "2026-10-06", "2026-11-05", "2026-11-25"})

    def test_ngay_co_chu_dung_truoc(self):
        """Ô ngày có chữ đứng trước ("Thứ Tư, 11/25/2026", "T4 11/25/2026"): câu nêu đúng chữ của ô, màn không vỡ."""
        for ngay in ("Thứ Tư, 11/25/2026", "T4 11/25/2026"):
            with self.subTest(ngay):
                self.doCleanups()
                self.setUp()
                _, t, _ = self.hai_tep([("05/10/2026", "Shop A", 100, 5), ("06/10/2026", "Shop A", 110, 5)], [(ngay, "Shop A", 110, 5)], "dm")
                self.assertIn(f"Lần trước ghi ngày/tháng, tệp này ghi “{ngay}”. Đọc là tháng/ngày?", t)

    def test_thu_ghi_bang_so(self):
        """"Thứ 2 11/05/2026": số 2 là thứ trong tuần, câu hỏi nêu ngày 11 tháng 5 hay ngày 05 tháng 11."""
        m = self.xem(self.nap_bang([("Thứ 2 11/05/2026", "Shop A", 100, 5), ("Thứ 3 11/06/2026", "Shop A", 110, 5)], ten="a.csv"))
        self.assertTrue(self.hoi(m)[0].startswith("CH5"))
        t = man(m)
        self.assertIn("ngày 11 tháng 5", t)
        self.assertNotIn("ngày 11 tháng 2", t)

    def test_giong_lan_truoc_thi_khong_hoi(self):
        """03 tệp ghi như lần trước: không hỏi, không có chữ "Lần trước"."""
        for hang1, hang2, tl in (([("2026-12-14", "Shop A", 100, 5)], [("2026-12-16", "Shop A", 120, 5)], None),
                                 ([("2026-12-14", "Shop A", "1.250", 5)], [("2026-12-16", "Shop A", "1.300", 5)], "cham"),
                                 ([("05/10/2026", "Shop A", 100, 5), ("06/10/2026", "Shop A", 110, 5)], [("07/10/2026", "Shop A", 100, 5), ("08/10/2026", "Shop A", 110, 5)], "dm")):
            with self.subTest(hang2):
                self.doCleanups()
                self.setUp()
                q, t, _ = self.hai_tep(hang1, hang2, tl)
                self.assertIsNone(q)
                self.assertNotIn("Lần trước", t)

    def test_tep_dau_tien_cua_shop_khac(self):
        """Shop A đã có số; tệp đầu tiên của Shop B cùng bố cục mà ghi khác: vẫn hỏi, nhưng không nói "Lần trước"."""
        for td2, hang1, hang2, tl, ma in (("Tiền bán (₫)", [("2026-12-14", "Shop A", 100, 5)], [("2026-12-16", "Shop B", 120000, 5)], None, "CH3"),
                                          ("Tiền bán (RM)", [("2026-12-14", "Shop A", "1.250", 5)], [("2026-12-16", "Shop B", "1,300", 5), ("2026-12-17", "Shop B", "1,250.50", 5)], "cham", "CH4"),
                                          ("Tiền bán (RM)", [("05/10/2026", "Shop A", 100, 5), ("06/10/2026", "Shop A", 110, 5)], [("11/05/2026", "Shop B", 100, 5), ("11/25/2026", "Shop B", 110, 5)], "dm", "CH5")):
            with self.subTest(ma):
                self.doCleanups()
                self.setUp()
                q, t, _ = self.hai_tep(hang1, hang2, tl, td2=td2)
                self.assertEqual(q["ma"], ma)
                self.assertNotIn("Lần trước", t)
                self.assertNotIn("tháng 25", t)


class KiemShopTrungTen(NenBang):
    def them_shop(self, kenh, tien="MYR"):
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (
            c.executemany("INSERT OR IGNORE INTO kenh (id, ma, ten, loai) VALUES (?, ?, ?, ?)", [("k1", "K1", "TikTok Shop", "tiktokshop"), ("k2", "K2", "Shopee", "shopee")]),
            c.execute("UPDATE shop SET kenh_id = 'k1' WHERE ma = 'S1'"),
            c.execute("INSERT INTO shop (id, ma, ten, tien_ma, congty_id, kenh_id, hieuluc_tu) VALUES ('s9', 'S9', 'Shop A', ?, 'ct1', ?, '2026-01-01')", (tien, kenh))))

    def test_co_san_nut_va_ghi_dung_shop(self):
        for kenh, nut in (("k2", ("TikTok Shop · MYR", "Shopee · MYR")), ("k1", ("TikTok Shop · MYR · S1", "TikTok Shop · MYR · S9"))):
            with self.subTest(kenh):
                self.doCleanups()
                self.setUp()
                self.them_shop(kenh)
                lo = self.nap_bang([("2026-12-14", "Shop A", 100, 5), ("2026-12-15", "Shop A", 110, 5)])
                m = self.xem(lo)
                t = man(m)
                self.assertIn("“Shop A” trùng tên với 02 shop. Là shop nào?", t)
                for x in (*nut, "Shop khác", "Trả lời khác"):
                    self.assertIn(x, t)
                m = self.tra(lo, self.hoi(m)[0], "S9")
                self.assertIn(f"“Shop A” là: Shop A · {nut[1]}", man(m))
                self.ghi(lo)
                cn = ketnoi.mo("Dulieu_Chinh", self.dl)
                self.addCleanup(cn.close)
                self.assertEqual({c.shop for c in ghiso.doc_kho(cn, ["S1", "S2", "S9"]) if c.con}, {"S9"})


class KiemSoExcelHien(_N):
    def test_cau_bao_neu_dung_so_dang_hien(self):
        o = {"A1": "Ngày", "B1": "Shop", "C1": "GMV (RM)", "D1": "Giá trị hoàn (RM)"}
        for i, n in enumerate(("2026-12-14", "2026-12-15"), 2):
            o |= {f"A{i}": n, f"B{i}": "Shop A", f"C{i}": (1250400, 1), f"D{i}": (12440, 2)}
        cot = [{"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, f, k in (("A", "ngay", "ngay"), ("B", "shop", "chu"), ("C", "gmv", "tien"), ("D", "giatri_hoan", "tien"))]
        t = man(self.xem(self.nap_excel(o, {"hang_tieu_de": [1], "hang_dau": 2, "cot": cot}, "#,##0,", "#,##0.0,")))
        self.assertIn("Cột GMV (RM) hiện 1.250, số trong ô là 1.250.400.", t)
        self.assertIn("Cột Giá trị hoàn (RM) hiện 12,4, số trong ô là 12.440.", t)


del _N

if __name__ == "__main__":
    unittest.main()
