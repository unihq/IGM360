"""AI hỏi tiếp tới khi hiểu (0.12.9; QĐ998–QĐ1001): AI đọc cả chuỗi hỏi – đáp, tự viết câu hỏi, tự biết khi nào đủ; máy giữ chuỗi, đối chiếu với tệp, dừng đúng lúc.
Số bịa, tên giả, AI giả, 0 mạng."""
import json
from unittest import mock

from kiemthu.ban0129 import test_t129m4_lechcot as lc
from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129m4_bangy import NGAY
from kiemthu.ban0129.test_t129m4_gopcau import NenGop, la
from kiemthu.ban0129.test_t129tdb_dichcau import HOI, NenDich, ht, js
from kiemthu.ban0129.test_t129tdc_thu import ngay, ngay_la, x
from kiemthu.ban0129.test_t129tdd_caugo import BA_NGAY, NenGo, tt
from maychu.hethong import caugo
from maychu.hethong.mohinh import bannhin, luot, tudo

HOAN = "giatri_hoan"
CAU, NGHIN = ht("Số 30 ở cột “DT2” là bao nhiêu tiền?", "30 MYR", "30 nghìn MYR"), x("cach_doc", {"cot": "D"}, he_so=1000)
HET = {"loi": "không gọi được AI", "bo_qua": [{"lydo": "hết hạn mức"}]}


class KiemChuoi(NenGop):
    def dt2(self, hang=(("Shop A", 30), ("Shop A", 45))):
        lo = self.nap_gop(("T", [[NGAY[i % 2], s, 100000, v] for i, (s, v) in enumerate(hang)]), td=["Ngày", "Shop", "GMV (RM)", "DT2"])
        return lo, next(i for i in self.hoi(self.xem(lo)) if i.startswith("CH2"))

    def test_gan_don_vi_qua_cau_dap(self):
        """Ca 1: bấm gợi ý hay gõ "nghìn" đều ra giá trị hoàn 30.000 và 45.000 MYR; GMV không đổi, không hỏi lại đơn vị."""
        for dap in ("30 nghìn MYR", "nghìn"):
            with self.subTest(dap):
                self.doCleanups()
                self.setUp()
                lo, i = self.dt2()
                truoc = self.xem(lo)
                t = self.go(lo, "tiền khách trả lại", CAU, cau=i)
                self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", {k: v for k, v in CAU["hoi_them"].items() if k != "chua_ro_them"}))
                self.assertEqual({k: v for k, v in self.xem(lo).items() if k != "tudo"}, {k: v for k, v in truoc.items() if k != "tudo"}, "đang hỏi thì chưa đổi số nào")
                t = self.go(lo, dap, tt(la(HOAN), NGHIN), cau=i, tiep=t["id"])
                self.assertEqual(t["trangthai"], "cho_ap", t["loi_ma"])
                m = self.ap(lo, t)
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                self.assertEqual((sorted(self.kho(HOAN).values()), {*self.kho("gmv").values()}), ([30000, 45000], {100000}))
                luu = json.loads(self.g02()[-1][4])["tudo"][t["id"]]
                self.assertEqual(([(y["hoi"], y["goc"]) for y in luu["chuoi"]], bool(luu["nguoi"] and luu["luc"])), ([(None, "tiền khách trả lại"), (CAU["hoi_them"]["cau"], dap)], True))

    def test_go_khac_moi_goi_y(self):
        """Ca 2 (QĐ1001): có gợi ý mà gõ ý khác thì nhận bình thường."""
        lo, i = self.dt2()
        t = self.go(lo, "tiền khách trả lại", CAU, cau=i)
        t = self.go(lo, "không phải tiền, là số đơn trả lại", tt(la("don_hoan")), cau=i, tiep=t["id"])
        self.assertEqual((t["trangthai"], len(t["chuoi"])), ("cho_ap", 2))
        self.assertEqual(self.hoi(self.ap(lo, t)), [])
        self.ghi(lo)
        self.assertEqual((sorted(self.kho("don_hoan").values()), self.kho(HOAN)), ([30, 45], {}))

    def test_dung_pham_vi(self):
        """Ca 7: chuỗi chỉ nói Shop A thì chỉ Shop A đổi đơn vị; Shop B giữ số trong tệp."""
        lo, i = self.dt2((("Shop A", 30), ("Shop A", 45), ("Shop B", 60), ("Shop B", 70)))
        t = self.go(lo, "tiền khách trả lại", CAU, cau=i)
        t = self.go(lo, "Shop A thì 30 nghìn, Shop B ghi đủ", tt(la(HOAN), x("cach_doc", {"cot": "D", "ten": "Shop A"}, he_so=1000), x("cach_doc", {"cot": "D", "ten": "Shop B"}, he_so=1)), cau=i, tiep=t["id"])
        self.assertEqual(t["trangthai"], "cho_ap", t["loi_ma"])
        m = self.ap(lo, t)
        for j in self.hoi(m):
            m = self.tra(lo, j, "dung")
        self.ghi(lo)
        k = self.kho(HOAN)
        self.assertEqual(({s: sorted(v for (y, _), v in k.items() if y == s) for s in ("S1", "S2")}, {*self.kho("gmv").values()}), ({"S1": [30000, 45000], "S2": [60, 70]}, {100000}))


    def test_ghi_giua_chuoi(self):
        """Ca 12: AI đang hỏi mà bấm để chờ thì vẫn ở câu đó, chuỗi còn nguyên, chưa ghi (QĐ1158); bỏ câu gõ thì phần đã rõ ghi được; trả lời xong ghi thêm, không ghi trùng (QĐ955, QĐ956)."""
        lo, i = self.dt2()
        t = self.go(lo, "tiền khách trả lại", CAU, cau=i)
        self.assertEqual(self.xem(lo)["tudo"]["chuoi"], t["chuoi"])
        m = self.tra(lo, i, "de_cho")
        self.assertEqual((m["duoc_ghi"], m["tudo"]["trangthai"], m["tudo"]["chuoi"]), (False, "hoi_lai", t["chuoi"]))
        self.ghi(lo, 409)
        self.assertEqual(self.so_kho(), {})
        self.goi_tudo(lo, f"/{t['id']}/bo", {})
        self.assertTrue(self.tra(lo, i, "de_cho")["duoc_ghi"])
        self.ghi(lo)
        self.assertEqual((len(self.kho("gmv")), self.kho(HOAN)), (2, {}))
        self.tra(lo, i, None)
        t = self.go(lo, "tiền khách trả lại, số theo nghìn", tt(la(HOAN), NGHIN), cau=i)
        self.ap(lo, t)
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((sorted(self.kho(HOAN).values()), [*self.kho("gmv").values()]), ([30000, 45000], [100000, 100000]))


class KiemChoCot(NenGop):
    cu, nap_ngay, lech = lc.KiemLechCot.cu, lc.KiemLechCot.nap_ngay, lc.KiemLechCot.lech

    def test_chi_01_cot_cho(self):
        """Ca 11 (QĐ1010, QĐ956): câu hỏi 02 cột cùng lệch, gõ 01 cột để chờ: cột kia hỏi tiếp, trả lời xong thì vào kho đủ."""
        self.cu(gmv=5000, huy=90, qc=400)
        lo, m = self.nap_ngay(("12-01",), 5000, 3, 10, ten="b.csv")
        i, = self.hoi(m)
        t = self.go(lo, "cột Hủy để chờ", tt(x("de_cho", {"cot": "E"})), cau=i)
        self.assertEqual(t["trangthai"], "cho_ap", t["loi_ma"])
        m = self.ap(lo, t)
        self.assertEqual([y[0] for y in self.lech(m)[1]], ["qc_chung"])
        m = self.tra(lo, i, "dung")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        dem = {f: sum(k[1] == "2026-12-01" for k in self.kho(f)) for f in ("gmv", "so_don", "giatri_huy")}
        self.assertEqual(dem, {"gmv": 1, "so_don": 1, "giatri_huy": 0})

    def test_go_cho_01_cot_roi_bam_de_cho_ca_cau(self):
        """02 cột cùng lệch, gõ Hủy để chờ rồi bấm "Ghi nhận phần đã rõ": dưới nút nêu cột còn hỏi; danh sách nêu đủ 02 cột, đúng số hàng (QĐ956, QĐ1010)."""
        for ngay_, n in ((("12-01",), 1), (("12-01", "12-02", "12-03"), 3)):
            with self.subTest(n):
                self.doCleanups()
                self.setUp()
                self.cu(gmv=5000, huy=90, qc=400)
                lo, m = self.nap_ngay(ngay_, 5000, 3, 10, ten="b.csv")
                i, = self.hoi(m)
                cx = lambda m_: " ".join(man.chu(man.ve(m_, viec="console.log(JSON.stringify(cnaCx(VAO.d, VAO.d.cau.find(q => q.id === VAO.v.i))))", i=i))).replace("\u00a0", " ")
                m = self.ap(lo, self.go(lo, "cột Hủy để chờ", tt(x("de_cho", {"cot": "E"})), cau=i))
                t = cx(m)
                self.assertTrue(f"{n:02d} hàng" in t and "Quảng cáo" in t and "Hủy" not in t, t)
                m = self.tra(lo, i, "de_cho")
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                ds, = next(y for y in self.c.get("/api/congnap/lo").json()["ds"] if y["lonap_id"] == lo)["cho"]
                self.assertEqual((ds["so_dong"], sorted(y["truong"] for y in ds["cot_lech"])), (n, ["giatri_huy", "qc_chung"]))

    def test_cau_khac_neu_cot_thi_hoi(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "cột GMV để chờ", tt(x("de_cho", {"cot": "C"})))
        self.assertEqual((t["loi_ma"], tudo.LY["cot"] in self.goi[1][0]), ("chua_hieu", True))


class KiemNhieuCau(NenGo):
    """Mỗi câu hỏi giữ chuỗi của riêng mình (QĐ998)."""
    HAI = [(1, "Tiệm X", 100, 3), (2, "Tiệm Y", 200, 3), (3, "Tiệm X", 300, 3)]

    def hai_cau(self):
        lo = self.nap_doc(*self.HAI)
        a, b = (q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH8")
        return lo, a, b

    def test_ve_cau_truoc_van_du_chuoi(self):
        lo, a, b = self.hai_cau()
        ta = self.go(lo, "là shop kia", ht("Đó là shop nào?", "Shop A"), cau=a)
        tb = self.go(lo, "Shop B", tt(x("shop", shop="Shop B")), cau=b)
        m = self.xem(lo)
        self.assertEqual((m["tudo"]["id"], m["tudo_cho"]), (tb["id"], [ta]))
        self.assertEqual(self.go(lo, "Shop A", tt(), cau=b, tiep=ta["id"], ma_loi=409), {"loi": "cau_da_doi"}, "chuỗi của câu kia")
        t = self.go(lo, "Shop A", tt(x("shop", shop="Shop A")), cau=a, tiep=ta["id"])
        self.assertEqual((t["trangthai"], [y["goc"] for y in t["chuoi"]]), ("cho_ap", ["là shop kia", "Shop A"]))
        self.assertEqual([y["id"] for y in self.xem(lo)["tudo_cho"]], [tb["id"]])
        # áp câu B đang cất, rồi áp A: bộ số khác lúc xem thì phải xem lại
        m = self.ap(lo, tb)
        self.assertEqual((m["tudo"], [y["id"] for y in m["tudo_cho"]], self.cau(m, "CH8")["id"]), (None, [t["id"]], m["cau"][0]["id"]))
        r = self.goi_tudo(lo, f"/{t['id']}/apdung", {"dau_thu": t["dau_thu"]})
        if r.status_code == 409:
            self.assertEqual(r.json()["detail"]["loi"], "da_doi")
            r = self.goi_tudo(lo, f"/{t['id']}/apdung", {"dau_thu": self.xem(lo)["tudo"]["dau_thu"]})
        self.assertEqual(r.status_code, 200)
        m = self.xem(lo)
        self.assertEqual((m["tudo"], m["tudo_cho"], m["duoc_ghi"]), (None, [], True))
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 1, "gmv"): 10000, ("S2", 2, "gmv"): 20000, ("S1", 3, "gmv"): 30000})

    def test_bo_01_cau(self):
        lo, a, b = self.hai_cau()
        ta = self.go(lo, "là shop kia", ht("Đó là shop nào?"), cau=a)
        tb = self.go(lo, "shop nọ", ht("Là shop nào?"), cau=b)
        m = self.goi_tudo(lo, f"/{ta['id']}/bo", {}).json()
        self.assertEqual((m["tudo"], [y["id"] for y in m["tudo_cho"]]), (None, [tb["id"]]))

    def test_ai_dang_doc_thi_chua_gui_cau_khac(self):
        lo, a, b = self.hai_cau()
        ta = self.go(lo, "là shop kia", ht("Đó là shop nào?"), cau=a)
        with mock.patch.object(caugo, "_chay"):
            self.goi_tudo(lo, "", {"goc": "Shop B", "cau": b})
        self.assertEqual(self.go(lo, "Shop A", tt(), cau=a, tiep=ta["id"], ma_loi=409), {"loi": "dang_hieu"})
        for duoi, than in (("bo", {}), ("apdung", {"dau_thu": "x"})):
            self.assertEqual(self.goi_tudo(lo, f"/{ta['id']}/{duoi}", than).status_code, 409)
        self.assertEqual([y["id"] for y in self.xem(lo)["tudo_cho"]], [ta["id"]])

    def test_cau_khong_con_thi_khong_hien(self):
        lo, a, b = self.hai_cau()
        self.go(lo, "là shop kia", ht("Đó là shop nào?"), cau=a)
        self.go(lo, "shop nọ", ht("Là shop nào?"), cau=b)
        self.tra(lo, a, "S1")
        m = self.xem(lo)
        self.assertEqual((m["tudo"]["cau"], m["tudo_cho"]), (b, []))

    def test_sua_lai_chi_thay_cau_cuoi(self):
        """Ca 10: đang xem cách hiểu, sửa câu trả lời cuối: các câu trước còn nguyên."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "là shop kia", ht("Đó là shop nào?", "Shop A"))
        t = self.go(lo, "Shop A", tt(x("shop", shop="Shop A")), tiep=t["id"])
        t2 = self.go(lo, "Shop B", tt(x("shop", shop="Shop B")), tiep=t["id"])
        self.assertEqual((t2["trangthai"], [(y["hoi"], y["goc"]) for y in t2["chuoi"]]), ("cho_ap", [(None, "là shop kia"), ("Đó là shop nào?", "Shop B")]))
        self.assertNotIn('"Shop A"', self.goi[0][0].partition("CHUỖI HỎI")[2].partition("gợi ý")[0])

    def test_dap_dung_cho_ten_shop_ai_neu(self):
        """AI hỏi kèm tên shop, người nạp gõ "đúng": tên lấy ở câu AI hỏi; tên không ai nêu thì không nhận."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "là kho X", ht("Kho X là Shop B phải không?"))
        t2 = self.go(lo, "đúng", tt(x("shop", shop="Shop B")), tiep=t["id"])
        self.assertEqual((t2["trangthai"], self.nhom(t2)[0][1]), ("cho_ap", "Shop B"))
        self.assertEqual(self.go(lo, "đúng rồi", tt(x("shop", shop="Shop A")), tiep=t2["id"])["loi_ma"], "chua_hieu")

    def test_kho_vua_doi_luc_ap_dung(self):
        """Thao tác không còn khớp: chưa hiểu, đủ chuỗi, không gọi AI."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop B", tt(x("shop", shop="Shop B")))
        self.goi.clear()
        with mock.patch.object(tudo, "kiem", return_value={"hieu": [], "ap": [], "hoi": {"ma": "shop", "ly": ["x"]}}):
            self.assertEqual(self.ap(lo, t, ma=409)["loi"], "da_doi")
        m = self.xem(lo)["tudo"]
        self.assertEqual((m["trangthai"], m["loi_ma"], m["chuoi"], len(self.goi)), ("loi", "chua_hieu", t["chuoi"], 0))


class KiemDung(NenGo):
    def day(self, lo, *co):
        """Gõ lần lượt, AI giả luôn hỏi tiếp với cờ `co` → trạng thái sau mỗi câu."""
        ra, t = [], None
        for n, c in enumerate(co):
            t = self.go(lo, f"câu {n}", ht(f"Câu hỏi {n}?", chua_ro=c), **({"tiep": t["id"]} if t else {}))
            ra.append(t["trangthai"])
        return ra, t

    def test_02_luot_lien_khong_ro_them_thi_dung(self):
        lo = self.nap_doc(*BA_NGAY)
        ra, t = self.day(lo, False, True, True)
        self.assertEqual((ra, t["loi_ma"], t["hoi"], len(t["chuoi"])), (["hoi_lai", "hoi_lai", "loi"], "chua_hieu", None, 3))
        t = self.go(lo, "Shop B", ht("Hỏi nữa?", chua_ro=True), tiep=t["id"])
        self.assertEqual((t["trangthai"], len(t["chuoi"]), t["chuoi"][-1]["hoi"]), ("hoi_lai", 4, None), "gõ tiếp thì nối vào chuỗi, đếm lại từ đầu")
        self.assertEqual(self.go(lo, "Shop B hết", tt(x("shop", shop="Shop B")), tiep=t["id"])["trangthai"], "cho_ap")

    def test_khong_lien_nhau_thi_chua_dung(self):
        self.assertEqual(self.day(self.nap_doc(*BA_NGAY), True, False, True)[0], ["hoi_lai"] * 3)

    def test_ai_loi_giua_chuoi(self):
        """Ca 4: AI lỗi, hết hạn mức, máy chủ khởi động lại ở câu thứ 02: chuỗi, câu đang hỏi còn đủ, chỉ gõ lại 01 câu."""
        for tra, ma in ((HET, "het_hanmuc"), ({"loi": "không gọi được AI"}, "ai_loi"), (None, "ai_loi")):
            with self.subTest(ma, tat=tra is None):
                self.doCleanups()
                self.setUp()
                lo = self.nap_doc(*BA_NGAY)
                t = dau = self.go(lo, "là shop kia", ht("Đó là shop nào?", "Shop B"))
                if tra:
                    t = self.go(lo, "Shop C", tra, tiep=t["id"])
                else:
                    with mock.patch.object(caugo, "_chay"):
                        self.assertEqual(self.goi_tudo(lo, "", {"goc": "Shop C", "cau": t["cau"], "tiep": t["id"]}).status_code, 202)
                    t = self.xem(lo)["tudo"]
                    self.assertEqual((t["trangthai"], t["hoi"], t["chuoi"], t["goc"]), ("dang_hieu", dau["hoi"], dau["chuoi"], "Shop C"))
                with mock.patch.object(luot, "BOOT_ID", "khac") if not tra else mock.patch.object(luot, "BOOT_ID", luot.BOOT_ID):
                    t = self.xem(lo)["tudo"]
                    self.assertEqual((t["trangthai"], t["loi_ma"], t["hoi"], t["chuoi"], t["goc"]), ("loi", ma, dau["hoi"], dau["chuoi"], "Shop C"))
                    t = self.go(lo, "Shop B", tt(x("shop", shop="Shop B")), tiep=t["id"])
                self.assertEqual((t["trangthai"], [y["goc"] for y in t["chuoi"]]), ("cho_ap", ["là shop kia", "Shop B"]), "câu gõ sau thay câu chưa đọc được")

    def test_khong_khop_tep_thi_ai_nhan_ly_do(self):
        """Ca 5: tên khớp 02 shop: AI nhận lý do và đúng 02 tên đó, tự hỏi; 02 lượt AI, chưa đổi số nào."""
        lo = self.nap_doc(*BA_NGAY)
        truoc = self.xem(lo)
        t = self.go(lo, "là shop", tt(x("shop", shop="shop")), ht("Là Shop A hay Shop B?", "Shop A", "Shop B"))
        self.assertEqual((t["trangthai"], len(self.goi)), ("hoi_lai", 2))
        self.assertNotIn("Shop A", self.goi[0][0].partition("CÁC DÒNG ĐANG HỎI")[2])
        self.assertIn("khớp nhiều shop: “Shop A”, “Shop B”", self.goi[1][0])
        self.assertEqual({k: v for k, v in self.xem(lo).items() if k != "tudo"}, {k: v for k, v in truoc.items() if k != "tudo"})

    def test_ca_02_luot_khong_dung_duoc(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "là shop", tt(x("shop", shop="shop")))
        self.assertEqual((t["trangthai"], t["loi_ma"], t["hoi"], [y["goc"] for y in t["chuoi"]], len(self.goi)), ("loi", "chua_hieu", None, ["là shop"], 2))


class KiemCauHoi(NenDich):
    def test_cau_hoi_xau(self):
        """Ca 6: sai khuôn thì AI viết lại, không cắt bớt chữ; có thẻ, có đường dẫn cũng là sai khuôn."""
        self.mo(ngay_la())
        for sai in (ht(""), ht("  \u200b "), ht("a" * 201), ht("Shop nào?", *"abcde"), ht("Shop nào?", "a" * 41), ht("Shop nào?", ""), ht("Là [mã che 9]?"), ht("Shop nào?", "[mã che 9]"),
                    ht("Xem <b>đây</b>?"), ht("Shop nào?", "https://vidu.test"), ht("Xem [đây](x) nhé?"),
                    {"hoi_them": {"cau": 5}}, {"hoi_them": {"cau": "a", "ve": "shop"}}, {"hoi_them": {"cau": "a", "chua_ro_them": "true"}}, {"hoi_them": {"cau": "a"}, "thaotac": []}):
            with self.subTest(str(sai)[:60]):
                ra = self.dich("CH8", "là shop kia", json.dumps(sai, ensure_ascii=False), HOI)
                self.assertEqual((ra["luot"], ra["hoi"]["cau"], ra["loi_ma"]), (2, "Đó là shop nào?", None))
        ra = self.dich("CH8", "là shop kia", json.dumps(ht("Số\n30 < 40\u202e là gì?", "A", "A"), ensure_ascii=False))
        self.assertEqual((ra["hoi"]["cau"], ra["hoi"]["goi_y"]), ("Số 30 < 40 là gì?", ["A"]))
        self.assertEqual(len(self.dich("CH8", "là shop kia", json.dumps(ht("a" * 200, *["b" * 40] * 1), ensure_ascii=False))["hoi"]["cau"]), 200)

    def test_bi_danh_doi_ra_chu_that(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "là tiệm hoa mẫu", json.dumps(ht("Ngày nào của [mã che 91]?", "[mã che 91]"), ensure_ascii=False), bi={"[mã che 91]": "Tiệm Hoa Mẫu"})
        self.assertEqual((ra["hoi"]["cau"], ra["hoi"]["goi_y"]), ("Ngày nào của Tiệm Hoa Mẫu?", ["Tiệm Hoa Mẫu"]))
        self.dich("CH8", "ngày 5", HOI, bi={"[mã che 91]": "Tiệm Hoa Mẫu"}, truoc=[(None, "là tiệm hoa mẫu"), "Ngày nào của Tiệm Hoa Mẫu?"])
        self.assertNotIn("hoa mẫu", self.de[0].lower(), "câu AI đã hỏi gửi lại cũng che")

    def test_cum_so_chi_lay_o_cau_nguoi_go_tung_cau_mot(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "k phải Shop B", HOI, truoc=[(None, "số đơn ngày 5 là 12"), "Số 30 hay 40 nghìn?"])
        self.assertEqual([(c["ma"], c["chu"]) for c in ra["cum"]], [("s1", "5"), ("s2", "12")], "không lấy số ở câu AI hỏi; không nối đơn vị qua 02 câu")

    def test_de_dai(self):
        """Ca 8: chuỗi dài thì lược chữ câu hỏi cũ, giữ đủ câu trả lời và phần tệp; vẫn không vừa thì không gọi AI."""
        self.mo(ngay_la())
        so = " ".join(str(n) for n in range(100, 1000))[:tudo.GOC_TOIDA]
        dai = [(None, so + "0"), *((f"HỎI{n} " + "h" * 190, f"{n}" + so[1:]) for n in range(3)), "HỎI CUỐI?"]
        ra = self.dich("CH8", "9" + so[1:], HOI, truoc=dai)
        self.assertEqual(ra["luot"], 1)
        de = self.de[0]
        self.assertLessEqual(len(de), bannhin.DE_TOIDA)
        for y in (*(c for _, c in dai[:-1]), "9" + so[1:], "HỎI CUỐI?", self.b["sheet"][0]["ten"]):
            self.assertIn(y, de)
        nhieu = [(None, so)] + [(f"HỎI{n} " + "h" * 190, f"{n}" + so[1:]) for n in range(10, 30)]
        ra = self.dich("CH8", "là Shop A", HOI, truoc=[*nhieu, "HỎI CUỐI?"])
        self.assertEqual((ra["luot"], ra["loi_ma"], self.de), (0, "chua_hieu", []))

    def test_phan_tep_khong_vua_thi_rut_gon_hoac_dung(self):
        self.mo(ngay_la())
        that, goi = bannhin.ban_nhin, []

        def to(b, *a):
            r = that(b, *a)
            r["de"] = [{"sheet": y["sheet"], "chu": y["chu"] + "\nDÒNG LỚN " + "z" * 25000} for y in r["de"]]
            return r

        def gon(cho):
            goi.append(cho)
            return that(self.b, cho)
        with mock.patch.object(bannhin, "ban_nhin", side_effect=to):
            ra = self.dich("CH8", "là Shop A", HOI)
            self.assertEqual((ra["luot"], ra["loi_ma"]), (0, "chua_hieu"), "không gửi đề thiếu phần tệp")
            ra = self.dich("CH8", "tới ngày 10 là Shop A", js(x("shop", ngay(1, 10), shop="Shop A")), gon=gon)
        self.assertEqual((ra["loi_ma"], len(goi), "DÒNG LỚN" in self.de[0]), (None, 1, False))
        self.assertGreater(goi[0], 15000)
