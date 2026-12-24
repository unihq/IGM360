"""TD-d (QĐ915, QĐ917, QĐ35): câu gõ tự do đi hết đường API: gửi → AI giả dịch ở nền → tính thử → áp dụng → ghi. Số bịa, tên giả, 0 mạng.

Chốt: chưa bấm áp dụng thì số, câu trả lời, nút ghi chưa đổi gì; bộ số đổi sau lúc xem thì phải xem lại; AI lỗi thì câu gõ còn nguyên; nhật ký không có chữ người gõ."""
import json
import logging
import unittest
from unittest import mock

from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from kiemthu.ban0129 import test_t129h6_nhotien as t6n
from kiemthu.ban0129.test_t129c1_trungso import so_ngay
from kiemthu.ban0129.test_t129h2_doctep import H
from kiemthu.ban0129.test_t129tdb_dichcau import ht
from kiemthu.ban0129.test_t129tdc_thu import hang, ngay, x
from maychu.hethong import bocuc, caugo, doctep
from maychu.hethong.mohinh import dichcau, luot
from maychu.hethong.taikhoan import quyen

BA_NGAY = [(d, "Tiệm X", d * 10, 1) for d in (1, 2, 3)]


def tt(*ds):
    return {"thaotac": list(ds)}


class NenGo(c1g.NenGhi):
    def goi_tudo(self, lo, duoi, than=None, c=None):
        return (c or self.c).post(f"/api/congnap/lo/{lo}/tudo{duoi}", json=than, headers=H)

    def go(self, lo, goc, *tra, ma="CH8", ma_loi=202, **k):
        """Gõ 01 câu cho câu hỏi `ma` (hoặc `phan`), chờ AI giả trả lời → phần `tudo` màn đọc."""
        self.goi.clear()
        if not {"phan", "cau"} & set(k):
            k["cau"] = self.cau(self.xem(lo), ma)["id"]
        with self.ai(*tra):
            r = self.goi_tudo(lo, "", {"goc": goc, **k})
            self.assertEqual(r.status_code, ma_loi, r.text[:300])
            doctep.cho_nen(30)
        return self.xem(lo)["tudo"] if ma_loi == 202 else r.json()["detail"]

    def ap(self, lo, t, ma=200):
        r = self.goi_tudo(lo, f"/{t['id']}/apdung", {"dau_thu": t["dau_thu"] or "x"})
        self.assertEqual(r.status_code, ma, r.text[:300])
        return r.json() if ma == 200 else r.json()["detail"]

    def cau(self, m, ma):
        return next(q for q in m["cau"] if q["ma"] == ma)

    def nhom(self, t):
        return [(y["ghi_vao"], y["ten"], y["tu"], y["den"], y["so_dong"]) for y in t["thu"]]


class KiemDuong(NenGo):
    def test_gui_thu_ap_ghi(self):
        lo = self.nap_doc(*BA_NGAY)
        truoc = self.xem(lo)
        t = self.go(lo, "ngày 1 là Shop A, ngày 2 là Shop B", tt(x("shop", ngay(1), shop="Shop A"), x("shop", ngay(2), shop="Shop B")))
        self.assertEqual((t["trangthai"], self.nhom(t), t["con_lai"], t["tong"]["so_dong"], t["hoi"], t["loi_ma"]),
                         ("cho_ap", [("chiso_shop", "Shop A", "2026-12-01", "2026-12-01", 1), ("chiso_shop", "Shop B", "2026-12-02", "2026-12-02", 1)], 1, 2, None, None))
        self.assertEqual([(h["ma"], h["shop"], h["ten_shop"]) for h in t["hieu"]], [("shop", "S1", "Shop A"), ("shop", "S2", "Shop B")])
        self.assertNotIn("traloi", t)
        nay = self.xem(lo)
        self.assertEqual({k: v for k, v in nay.items() if k != "tudo"}, {k: v for k, v in truoc.items() if k != "tudo"}, "chưa áp dụng thì màn không đổi gì khác")
        m = self.ap(lo, t)
        q = self.cau(m, "CH8")
        self.assertEqual((q["con_lai"], q["traloi"], m["duoc_ghi"], m["tudo"]), (1, {"chon": "tudo", "them": {"tudo": [t["id"]]}, "boi": "nguoi"}, False, None))
        self.assertEqual(self.ap(lo, t)["tudo"], None, "bấm 02 lần thì lần sau trả như lần đầu")
        t2 = self.go(lo, "còn lại là Shop B", tt(x("shop", {"con_lai": True}, shop="Shop B")))
        self.assertEqual((t2["con_lai"], t2["tong"]["so_dong"]), (0, 3), "bảng thử tính cả câu gõ trước")
        self.assertEqual(self.cau(self.ap(lo, t2), "CH8")["traloi"]["them"], {"tudo": [t["id"], t2["id"]]})
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 1, "gmv"): 1000, ("S2", 2, "gmv"): 2000, ("S2", 3, "gmv"): 3000})

    def test_cau_sau_sua_dong_cau_truoc(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "ngày 1 tới ngày 2 là Shop A", tt(x("shop", ngay(1, 2), shop="Shop A"))))
        t = self.go(lo, "ngày 2 tới ngày 3 là Shop B", tt(x("shop", ngay(2, 3), shop="Shop B")))
        self.assertEqual(self.nhom(t), [("chiso_shop", "Shop A", "2026-12-01", "2026-12-01", 1), ("chiso_shop", "Shop B", "2026-12-02", "2026-12-03", 2)])
        self.assertIn("CÂU GÕ TRƯỚC ĐÃ NÓI TỚI", self.goi[0][0])

    def test_cau_sau_khong_neu_ngay_thi_giu_dong_cau_truoc(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A"))))
        t = self.go(lo, "là Shop B", tt(x("shop", shop="Shop B")))
        self.assertEqual([y[1:] for y in self.nhom(t)], [("Shop A", "2026-12-01", "2026-12-01", 1), ("Shop B", "2026-12-02", "2026-12-03", 2)])

    def test_td12_doi_sau_luc_xem(self):
        lo = self.nap_doc(*BA_NGAY, (1, "Tiệm Y", 7, 1))
        a, b = (q["id"] for q in self.xem(lo)["cau"])
        self.assertEqual((a, b), ("CH8::Tiệm X", "CH8::Tiệm Y"))
        t = self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")), cau=a)
        self.tra(lo, b, "S2")
        d = self.ap(lo, t, 409)
        self.assertEqual(d["loi"], "da_doi")
        moi = d["xem"]["tudo"]
        self.assertEqual((moi["id"], moi["trangthai"], moi["dau_thu"] != t["dau_thu"], len(self.goi)), (t["id"], "cho_ap", True, 1), "tính lại không hỏi AI thêm")
        self.assertTrue(self.ap(lo, moi)["duoc_ghi"])

    def test_bo_cau_dang_thu(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))
        r = self.goi_tudo(lo, f"/{t['id']}/bo")
        self.assertEqual((r.status_code, r.json()["tudo"], self.hoi(r.json())), (200, None, ["CH8::Tiệm X"]))
        self.assertEqual(self.ap(lo, t, 404), {"loi": "khong_co"})
        self.assertEqual(self.goi_tudo(lo, "/la/bo").json()["detail"], {"loi": "khong_co"})

    def test_doc_lai_tep_van_con_cau_da_ap(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A"))))
        kq = json.loads(self.g02()[-1][4])
        self.assertEqual([(y["goc"], y["cau"][:3]) for y in kq["tudo"].values()], [("đều là Shop A", "CH8")])
        with mock.patch.object(doctep.bocuc, "tim", return_value=None):
            self.doc(lo, kq["cach_tach"])
        self.assertEqual((json.loads(self.g02()[-1][4])["tudo"], self.hoi(self.xem(lo))), (kq["tudo"], []))


CO_HUY = ("ngay", "shop", "gmv", "so_don", "don_huy")
DOI_COT = x("nghia_cot", cot="E", truong="don_hoan")


class KiemNho(NenGo):
    """Tệp sau dùng lại đúng điều người nạp đã sửa, đã chọn; điều chỉ đúng cho vài dòng thì không nhớ."""
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(c1g.COT, {"don_huy": ("Đơn trả", "so"), "don_hoan": ("Đơn trả", "so")})
        p.start()
        self.addCleanup(p.stop)

    def ten_nho(self):
        return self.dc("SELECT ma_ngoai, doituong_id FROM ghep_mangoai WHERE doituong_loai = 'shop' AND hieuluc_den IS NULL")

    def test_nho_cach_doc_cot_da_sua(self):
        for ten, co_san in (("bố cục mới", False), ("bố cục đã nhớ từ trước", True)):
            with self.subTest(ten):
                if co_san:
                    self.doCleanups()
                    self.setUp()
                    self.nap_ghi((1, "Shop A", 10, 5, 2), (2, "Shop A", 20, 6, 3), cot=CO_HUY)
                lo = self.nap_doc((3, "Tiệm X", 10, 5, 2), (4, "Tiệm X", 20, 6, 3), cot=CO_HUY, ten="b.csv", bocuc_cu=co_san)
                self.ap(lo, self.go(lo, "là Shop A, cột E là đơn hoàn", tt(x("shop", shop="Shop A"), DOI_COT)))
                self.ghi(lo)
                lo = self.nap_doc((5, "Shop A", 10, 5, 1), (6, "Shop A", 20, 6, 4), cot=CO_HUY, ten="c.csv", bocuc_cu=True)
                self.assertEqual(self.hoi(self.xem(lo)), [])
                self.ghi(lo)
                self.assertEqual({k: v for k, v in self.so("don_hoan").items() if k[1] > 2}, {("S1", 3, "don_hoan"): 2, ("S1", 4, "don_hoan"): 3, ("S1", 5, "don_hoan"): 1, ("S1", 6, "don_hoan"): 4})
                self.assertEqual([k for k in self.so("don_huy") if k[1] > 2], [])

    def test_go_khong_dung_cot_thi_khong_hoi_lai(self):
        """Người nạp gõ "cột E không dùng": bỏ cột đó, không quay lại hỏi cột đó là số gì."""
        lo = self.nap_doc((3, "Tiệm X", 10, 5, 2), (4, "Tiệm X", 20, 6, 3), cot=CO_HUY)
        self.ap(lo, self.go(lo, "là Shop A, cột E không dùng", tt(x("shop", shop="Shop A"), x("nghia_cot", cot="E", truong="khong_dung"))))
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        self.assertEqual(self.so("don_huy"), {})

    def test_ten_shop_chia_theo_ngay_thi_khong_nho(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A"))))
        self.tra(lo, self.cau(self.xem(lo), "CH8")["id"], "S2")
        self.ghi(lo)
        self.assertEqual(self.ten_nho(), [])
        lo2 = self.nap_doc((4, "Tiệm X", 40, 1), ten="b.csv", bocuc_cu=True)
        self.assertEqual(self.hoi(self.xem(lo2)), ["CH8::Tiệm X"])
        m = self.xem(lo)
        self.assertEqual((self.hoi(m), [(y["shop"], y["so_dong"]) for y in m["theo_shop"]]), ([], [("S1", 1), ("S2", 2)]), "mở lại lô đã ghi vẫn đúng 02 shop")

    def test_go_shop_cho_mot_hang_thi_mo_lai_khong_doi(self):
        """Gõ "hàng 4 là Shop B" chỉ nói hàng đó: mở lại, ghi lại thì không hỏi tên shop, các hàng khác vẫn của Shop A; tệp ghi đúng tên shop hay tên đã nhớ đều vậy (QĐ931, QĐ935)."""
        for ten in ("Shop A", "Tiệm X"):
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                if ten != "Shop A":
                    a = self.nap_doc((9, ten, 10, 1), ten="a.csv")
                    self.tra(a, f"CH8::{ten}", "S1")
                    self.ghi(a)
                nho = self.ten_nho()
                lo = self.nap_doc(*((d, ten, d * 10, 1) for d in (1, 2, 3)), ten="b.csv", bocuc_cu=True)
                self.ap(lo, self.go(lo, "hàng 4 là Shop B", tt(x("shop", hang(4), shop="Shop B")), phan="p1"))
                self.ghi(lo)
                truoc = self.so()
                self.assertEqual({k[:2] for k in truoc if k[1] < 9}, {("S1", 1), ("S1", 2), ("S2", 3)})
                for _ in range(2):
                    m = self.xem(lo)
                    self.assertEqual((self.hoi(m), [(y["shop"], y["so_dong"]) for y in m["theo_shop"] or ()]), ([], [("S1", 2), ("S2", 1)]))
                    self.ghi(lo, ghi_lai=True)
                    self.assertEqual((self.so(), self.ten_nho()), (truoc, nho))

    def test_go_ca_ten_thi_nho(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A"))))
        self.ghi(lo)
        self.assertEqual(self.ten_nho(), [("Tiệm X", "S1")])

    def test_doc_lai_tach_them_phan(self):
        lo = self.nap_doc((1, "Tiệm X", 10, 5, 2), (2, "Tiệm X", 20, 6, 3), cot=CO_HUY)
        t = self.go(lo, "ngày 1 là Shop A, cột E là đơn hoàn", tt(x("shop", ngay(1), shop="Shop A"), DOI_COT))
        self.ap(lo, t)
        ct = json.loads(self.g02()[-1][4])["cach_tach"]
        them = {"ten": "ghi chú", "sheet": ct["khoi"][0]["sheet"], "khuon_dich": "bo_qua", "hang_tieu_de": [], "hang_dau": 1, "hang_cuoi": 1, "cot": []}

        def doc(khoi):
            with mock.patch.object(bocuc, "tim", return_value=None):
                self.doc(lo, ct | {"khoi": khoi})
            kq = json.loads(self.g02()[-1][4])
            return self.cau(self.xem(lo), "CH8"), [c["truong"] for c in kq["goi"]["khoi"][-1]["cot"]][-1], kq["traloi"]
        q, truong, tl = doc([them, *ct["khoi"]])
        self.assertEqual((q["con_lai"], q["traloi"]["them"], truong, tl["TD:sua"]["td"][0]["ct"][0]["phan"]), (1, {"tudo": [t["id"]]}, "don_hoan", 2), "sửa đi theo đúng phần")
        q, truong, tl = doc([ct["khoi"][0] | {"cot": ct["khoi"][0]["cot"][:4], "giu_hang": [{"cot": "E", "phep": "co_gia_tri"}]}])
        self.assertEqual((q["con_lai"], q["traloi"], truong, tl), (2, None, "so_don", {}), "phần đã khác thì bỏ cả câu gõ, hỏi lại")
        self.assertNotIn("cau_go_bo", [b["ma"] for b in self.xem(lo)["bao"]])
        self.ap(lo, self.go(lo, "bỏ hàng 3", tt(x("hang", hang(3), lay=False)), phan="p1"))
        doc([ct["khoi"][0]])
        m = self.xem(lo)
        self.assertEqual([(b["ma"], b["so"]) for b in m["bao"] if b["ma"] == "cau_go_bo"], [("cau_go_bo", 1)], "sửa cách hiểu không áp lại được thì báo")
        self.assertEqual((m["phan"][0].get("sua"), self.cau(m, "CH8")["so_dong"]), (None, 2))


class KiemHoiLai(NenGo):
    def test_ai_hoi_tiep(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "là shop kia", ht("Đó là shop nào?", "Shop A", "Shop B"))
        dau = {"hoi": None, "goi_y": [], "goc": "là shop kia"}
        self.assertEqual((t["trangthai"], t["hoi"], t["chuoi"], t["goc"]), ("hoi_lai", {"cau": "Đó là shop nào?", "goi_y": ["Shop A", "Shop B"]}, [dau], "là shop kia"))
        t2 = self.go(lo, "Shop B", tt(x("shop", shop="Shop B")), tiep=t["id"])
        self.assertEqual((t2["trangthai"], t2["goc"], t2["hoi"], self.nhom(t2)[0][1]), ("cho_ap", "Shop B", None, "Shop B"))
        self.assertEqual(t2["chuoi"], [dau, {"hoi": "Đó là shop nào?", "goi_y": ["Shop A", "Shop B"], "goc": "Shop B"}])
        self.assertIn("Đó là shop nào?", self.goi[0][0])

    def test_dung_hoi_thi_nut_co_san_van_bam_duoc(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "là shop kia", ht("Đó là shop nào?"))
        t = self.go(lo, "cái kia", ht("Shop A hay Shop B?", chua_ro=True), tiep=t["id"])
        t = self.go(lo, "cái đó đó", ht("Tên shop là gì?", chua_ro=True), tiep=t["id"])
        self.assertEqual((t["trangthai"], t["loi_ma"], t["hoi"], [y["goc"] for y in t["chuoi"]]), ("loi", "chua_hieu", None, ["là shop kia", "cái kia", "cái đó đó"]))
        self.assertEqual(self.go(lo, "Shop B", tt(), tiep="la", ma_loi=409), {"loi": "cau_da_doi"})
        self.assertTrue(self.tra(lo, self.cau(self.xem(lo), "CH8")["id"], "S1")["duoc_ghi"], "nút có sẵn vẫn bấm được")
        self.assertIsNone(self.xem(lo)["tudo"], "câu hỏi đã trả lời bằng nút thì không hiện câu gõ dở")


class KiemLoi(NenGo):
    def test_td13_het_han_muc(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop A", {"loi": "không gọi được AI", "bo_qua": [{"lydo": "hết hạn mức"}]})
        self.assertEqual((t["trangthai"], t["loi_ma"], t["goc"], len(self.goi)), ("loi", "het_hanmuc", "đều là Shop A", 1))
        self.assertEqual(self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))["trangthai"], "cho_ap")

    def test_ai_loi_khong_lo_cau_go(self):
        lo, goc = self.nap_doc(*BA_NGAY), "câu gõ rất riêng"
        with self.assertLogs(level=logging.WARNING) as ghi, mock.patch.object(caugo.dichcau, "dich", side_effect=RuntimeError(goc)):
            t = self.go(lo, goc)
        self.assertEqual((t["trangthai"], t["loi_ma"], t["goc"]), ("loi", "ai_loi", goc))
        self.assertNotIn(goc, "\n".join(ghi.output))
        self.go(lo, goc, {"chu": "không phải JSON"})
        self.assertEqual(len(self.goi), 2, "sai khuôn: thêm đúng 01 lượt")
        for tep, cau in (("Nhatky", "SELECT * FROM nhatky_hoatdong"), ("Nhatky", "SELECT * FROM nhatky_ai")):
            try:
                hang_ = self.sql(tep, cau)
            except Exception:  # noqa: BLE001 - bảng không có trong bộ thử
                continue
            self.assertNotIn(goc, str(hang_))

    def test_tu_choi(self):
        lo = self.nap_doc(*BA_NGAY)
        i = self.cau(self.xem(lo), "CH8")["id"]
        for than, ma, loi in (({"goc": "  ", "cau": i}, 422, "goc_sai"), ({"goc": "a" * 501, "cau": i}, 422, "goc_sai"), ({"goc": "a"}, 422, "goc_sai"), ({"goc": "a", "cau": i, "phan": "p1"}, 422, "goc_sai"),
                              ({"goc": "a", "cau": "CH8::la"}, 409, "cau_da_doi"), ({"goc": "a", "phan": "p9"}, 409, "cau_da_doi"), ({"goc": "a", "phan": "la"}, 409, "cau_da_doi")):
            r = self.goi_tudo(lo, "", than)
            self.assertEqual((r.status_code, r.json()["detail"]), (ma, {"loi": loi}), than)
        self.assertEqual(self.goi_tudo("la", "", {"goc": "a", "cau": i}).status_code, 404)
        self.assertEqual(self.goi_tudo(lo, "", {"goc": "a", "cau": i}, self.khach("nhanvien")).status_code, 403)

    def test_dang_hieu_roi_khoi_dong_lai(self):
        lo = self.nap_doc(*BA_NGAY)
        i = self.cau(self.xem(lo), "CH8")["id"]
        with mock.patch.object(caugo, "_chay"):
            self.assertEqual(self.goi_tudo(lo, "", {"goc": "a", "cau": i}).status_code, 202)
        self.assertEqual(self.xem(lo)["tudo"]["trangthai"], "dang_hieu")
        r = self.goi_tudo(lo, "", {"goc": "b", "cau": i})
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": "dang_hieu"}))
        with mock.patch.object(luot, "BOOT_ID", "khac"):
            t = self.xem(lo)["tudo"]
            self.assertEqual((t["trangthai"], t["loi_ma"], t["goc"]), ("loi", "ai_loi", "a"))
            self.assertEqual(self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))["trangthai"], "cho_ap")

    def test_bo_luc_ai_dang_dich(self):
        lo = self.nap_doc(*BA_NGAY)

        def tra():
            self.assertEqual(self.goi_tudo(lo, f"/{self.xem(lo)['tudo']['id']}/bo").status_code, 200)
            return tt(x("shop", shop="Shop A"))
        self.assertIsNone(self.go(lo, "đều là Shop A", tra), "đã bỏ thì kết quả về muộn không hiện lại")

    def test_tra_loi_bang_nut_luc_ai_dang_dich(self):
        lo = self.nap_doc(*BA_NGAY)
        i = self.cau(self.xem(lo), "CH8")["id"]

        def tra():
            self.tra(lo, i, "S2")
            return tt(x("shop", shop="Shop A"))
        self.assertIsNone(self.go(lo, "đều là Shop A", tra))
        self.assertEqual(self.cau(self.xem(lo), "CH8")["traloi"]["chon"], "S2")

    def test_td11_khong_duoc_sua_bo_ma(self):
        lo, that = self.nap_doc(*BA_NGAY), quyen.duoc_phep
        with mock.patch.object(quyen, "duoc_phep", side_effect=lambda p, loai, ma, viec: (loai, ma) != ("man", "06") and that(p, loai, ma, viec)):
            i = self.xem(lo)["cau"][0]["id"]
            r = self.goi_tudo(lo, "", {"goc": "là Shop A", "cau": i})
            self.assertEqual((r.status_code, r.json()["detail"], self.xem(lo)["trangthai"]), (403, {"loi": "khong_quyen"}, "cho_xacnhan"))
            t = self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A")), phan="p1")
            self.assertEqual(self.ap(lo, t, 403), {"loi": "khong_quyen"}, "sửa cách hiểu cũng không phải đường vòng")


class KiemPhan(NenGo):
    def test_sua_cach_hieu(self):
        lo = self.nap_doc((1, "Shop A", 10, 1), (2, "Shop A", 20, 1), (3, "Shop A", 30, 1))
        t = self.go(lo, "bỏ hàng 3", tt(x("hang", hang(3), lay=False)), phan="p1")
        self.assertEqual((t["trangthai"], t["cau"], t["phan"], [(y[0], y[4]) for y in self.nhom(t)], t["con_lai"]), ("cho_ap", None, "p1", [("bo", 1)], 2))
        m = self.ap(lo, t)
        self.assertEqual((m["phan"][0]["sua"], m["duoc_ghi"], [y["so_dong"] for y in m["theo_shop"]]), ([t["id"]], True, [2]))
        t2 = self.go(lo, "đơn ngày 3 là 12", tt(x("so", ngay(3), truong="so_don", cum="s2")), phan="p1")
        self.assertEqual([(y["hang"], y["truong"], y["cu"]["so"], y["moi"]["so"]) for y in t2["so_doi"]], [(4, "so_don", 1, 12)])
        self.ap(lo, t2)
        r = self.goi_tudo(lo, f"/{t['id']}/bo")
        self.assertEqual((r.status_code, [y["so_dong"] for y in r.json()["theo_shop"]], r.json()["phan"][0]["sua"]), (200, [3], [t2["id"]]), "bỏ 01 câu sửa, câu khác còn")
        self.ghi(lo)
        self.assertEqual(self.so("so_don"), {("S1", 1, "so_don"): 1, ("S1", 2, "so_don"): 1, ("S1", 3, "so_don"): 12})

    def test_lay_lai_hang_da_bo(self):
        lo = self.nap_doc((1, "Shop A", 10, 1), (2, "Shop A", 20, 1))
        self.ap(lo, self.go(lo, "bỏ hàng 3", tt(x("hang", hang(3), lay=False)), phan="p1"))
        t = self.go(lo, "lấy lại hàng 3", tt(x("hang", hang(3), lay=True)), phan="p1")
        self.assertEqual(self.nhom(t), [("chiso_shop", "Shop A", "2026-12-02", "2026-12-02", 1)])

    def test_phan_chi_de_so(self):
        lo = self.nap_doc((1, "Shop A", 10, 1), (2, "Shop A", 20, 1))
        t = self.go(lo, "phần này chỉ để so", tt({"ma": "phan_la", "cho": {}, "loai": "doi_chieu"}), phan="p1")
        self.assertEqual([y[0] for y in self.nhom(t)], ["doichieu"])
        self.assertEqual([y["ghi_vao"] for y in self.ap(lo, t)["phan"]], ["doichieu"])
        t = self.go(lo, "phần này là số bán", tt({"ma": "phan_la", "cho": {}, "loai": "chiso_shop_ngay"}), phan="p1")
        self.assertEqual([y[:2] for y in self.nhom(t)], [("chiso_shop", "Shop A")], "đổi lại được")
        self.assertTrue(self.ap(lo, t)["duoc_ghi"])

    def test_chua_doi_cau_hoi(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "bỏ hàng 3", tt(x("hang", hang(3), lay=False)), phan="p1")
        m = self.ap(lo, t)
        self.assertEqual((self.hoi(m), self.cau(m, "CH8")["so_dong"]), (["CH8::Tiệm X"], 2))


class KiemSoDaCo(NenGo):
    """Câu về số đã có ở báo cáo: câu gõ chỉ chọn được 01 cách trả lời có sẵn."""
    def test_trung_so(self):
        self.nap_ghi(*so_ngay(2))
        lo = self.nap_doc(*so_ngay(1), ten="b.csv")
        t = self.go(lo, "chia cho 02 shop", tt(x("shop", shop="Shop B")), ma="CH15")
        self.assertEqual((t["trangthai"], t["loi_ma"], len(self.goi)), ("loi", "chua_hieu", 2), "không có dòng nào để gán shop: AI nhận lý do ở lượt 02")
        self.assertIn("chỉ nhận đúng 01 thao tác", self.goi[1][0])
        t = self.go(lo, "bỏ số lần trước", tt({"ma": "chon", "chon": "thay"}), ma="CH15")
        de = json.dumps(self.goi, ensure_ascii=False, default=str).replace(chr(92) + chr(34), chr(34))
        q = self.cau(self.xem(lo), "CH15")["dulieu"]["doan"][0]
        for chu in ("Giữ tệp nào, tức giữ số ở ngày của tệp nào?", '"bo": bỏ tệp này: giữ số ở ngày của tệp đã nạp', '"thay": bỏ số lần trước: giữ số ở ngày của tệp đang nạp', '"ghi": vẫn ghi: giữ cả hai',
                    f'tệp đang nạp {q["tu"]} tới {q["den"]}, tệp đã nạp {q["tu_cu"]} tới {q["den_cu"]}', "không cho biết giữ số ở ngày của tệp nào thì dùng hoi_them"):
            self.assertIn(chu, de)
        self.assertEqual((t["trangthai"], [(y["ghi_vao"], y["so_dong"]) for y in t["thu"]], t["con_lai"]), ("cho_ap", [("chiso_shop", 10)], 0))
        self.assertIsNone(self.cau(self.xem(lo), "CH15")["traloi"])
        m = self.ap(lo, t)
        self.assertEqual((self.cau(m, "CH15")["traloi"]["chon"], m["duoc_ghi"], m["tudo"]), ("thay", True, None))
        self.assertEqual(self.ap(lo, t)["tudo"], None)


class KiemChuDe(unittest.TestCase):
    def hoi(self, ly, **dl):
        chon = {m: m for m in ("bo", "thay", "ghi")}
        return dichcau._dang_hoi({"ma": "CH15", "ly": ly, "dulieu": dl}, None, {"dong": []}, chon, str, str)

    def test_hai_bang_giu_cau_cu(self):
        """Câu trùng 02 bảng trong cùng tệp không nói tới tệp đã nạp; hơn 05 khoảng ngày thì nêu còn mấy khoảng."""
        s = self.hoi("bang", bang=[])
        self.assertIn("Có đúng là số mới không?", s)
        self.assertNotIn("tệp đã nạp", s)
        doan = [{"tu": f"2026-12-0{n}", "den": f"2026-12-0{n}", "tu_cu": f"2026-11-0{n}", "den_cu": f"2026-11-0{n}"} for n in range(1, 6)]
        self.assertIn("; và 2 khoảng khác.", self.hoi("kho", doan=doan, so_doan=7))
        self.assertNotIn("khoảng khác", self.hoi("kho", doan=doan, so_doan=5))


class KiemTienDaBiet(t6n.NenTien, NenGo):
    """AI đã biết loại tiền của Shop A theo lần trước: câu gõ, nút chỉ đổi các shop còn hỏi."""
    def lo_con_hoi(self, ten):
        ng = lambda a, b, v, shop="Shop A": [(d, shop, v + d, 2) for d in range(a, b + 1)]
        if not self.so("gmv"):
            m = self.nap_tep(*ng(1, 3, 100))
            self.tl(m, "MYR")
            self.ghi(self.lo)
        self.nap_tep(*ng(4, 5, 110), *ng(4, 5, 585_000, "Shop B"), ten=ten)
        return self.lo

    def tien(self, lo):
        return {y["shop"]: y["gmv"]["tien"] for y in self.xem(lo)["theo_shop"]}

    def test_cau_go(self):
        lo = self.lo_con_hoi("b.csv")
        t = self.go(lo, "là tiền Việt", tt({"ma": "cach_doc", "cho": {}, "tien": "VND"}), ma="CH3")
        self.assertEqual((t["trangthai"], t["con_lai"]), ("cho_ap", 0))
        m = self.ap(lo, t)
        self.assertEqual((self.hoi(m), self.tien(lo)), ([], {"S1": "MYR", "S2": "VND"}))
        self.ghi(lo)
        self.assertEqual({k[0] for k, v in self.so("gmv").items() if v > 1_000_000 or k[0] == "S2"}, {"S2"})
