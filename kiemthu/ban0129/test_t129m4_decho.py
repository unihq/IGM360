"""Để chờ ở mọi loại câu (0.12.9; QĐ955, QĐ956, QĐ998): chỉ các số câu đang nghi nằm lại, số khác cùng dòng vẫn ghi; trả lời sau thì ghi đủ. Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129 import test_t129m4_bangy as bangy
from kiemthu.ban0129.test_t129m4_bangy import NGAY
from unittest import mock

from kiemthu.ban0129.test_t129m4_chuduyet import chu, ve
from kiemthu.ban0129.test_t129m4_gopcau import KIEU, QC, TD, NenGop, la, trang
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt

HAI = [[NGAY[0], "Shop A", 100, 4], [NGAY[1], "Shop A", 200, 5], [NGAY[0], "Shop B", 300, 6], [NGAY[1], "Shop B", 400, 7]]
SO = ("ngay", "shop", "gmv", "so_don")
CHO = x("de_cho")
ngay1 = x("de_cho", {"tu": NGAY[0], "den": NGAY[0]})
shop_a = x("de_cho", {"ten": "Shop A"})


class KiemDeCho(NenGop):
    def bang(self, hang=HAI, td=("Ngày", "Shop", "GMV", "Số đơn"), truong=SO, **k):
        return self.nap_gop(("T", hang), td=[*td], truong=truong, **k)

    def ds_cho(self, lo):
        """Phần chờ ở danh sách lần nạp: [(mã câu, số dòng)]."""
        return [(q["ma"], q["so_dong"]) for q in next(y for y in self.c.get("/api/congnap/lo").json()["ds"] if y["lonap_id"] == lo).get("cho") or ()]

    def test_bang_khong_ghi_loai_tien(self):
        """Để chờ câu loại tiền: số đơn ghi, GMV chờ; chọn MYR sau thì GMV vào đúng dòng cũ."""
        lo = self.bang()
        i, = self.hoi(self.xem(lo))
        m = self.tra(lo, i, "de_cho")
        self.assertEqual((self.hoi(m), m["duoc_ghi"], [b["so"] for b in m["bao"] if b["ma"] == "cot_cho"]), ([], True, [4]))
        self.ghi(lo)
        self.assertEqual((sum(self.kho("so_don").values()), self.kho("gmv"), self.ds_cho(lo)), (22, {}, [("CH3", 4)]))
        m = self.tra(lo, i, "MYR")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((sum(self.kho("so_don").values()), sum(self.kho("gmv").values()), self.ds_cho(lo)), (22, 1000, []))

    def test_tinh_trang_phan_khong_bi_hoi(self):
        """Còn câu dấu số ở phần quảng cáo: phần bán hàng đã rõ "Sẽ ghi"; phần đang hỏi nêu đủ số hàng, dù mọi số của nó đang bị giữ lại (QĐ921, QĐ924, QĐ955)."""
        lo = self.bang([[*h, f"1.{100 + i}"] for i, h in enumerate(HAI)], ("Ngày", "Shop", "GMV (RM)", "Số đơn", "GMV Max (RM)"), (*SO, "qc_gmvmax"))
        m = self.xem(lo)
        self.assertEqual({q["ma"] for q in m["cau"] if q["traloi"] is None}, {"CH4"})
        self.assertEqual([(p["ghi_vao"], p["tinhtrang"], p["so_dong"]) for p in m["phan"]], [("chiso_shop", "se_ghi", 4), ("quangcao_tieu", "cho_traloi", 4)])
        self.assertIn("Sẽ ghi", "\n".join(chu(ve(m))))
        m = self.tra(lo, self.hoi(m)[0], "de_cho")
        self.assertEqual([(p["ghi_vao"], p["tinhtrang"], p["so_dong"]) for p in m["phan"]], [("chiso_shop", "se_ghi", 4), ("quangcao_tieu", "de_cho", 4)])

    def test_tinh_trang_phan_dang_cho(self):
        """Phần chưa hàng nào ghi được vì người nạp để chờ: "Chờ xác nhận", số hàng đang chờ; phần đã rõ vẫn "Sẽ ghi"; chỉ phần bị bỏ mới "Không ghi"."""
        ban, qc = ("chiso_shop", "cho_traloi", 4), ("quangcao_tieu", "cho_traloi", 4)
        cho = lambda p: (p[0], "de_cho", p[2])
        phan = lambda m: [(p["ghi_vao"], p["tinhtrang"], p["so_dong"]) for p in m["phan"]]
        chu_ = lambda m: "\n".join(chu(ve(m)))
        ba = [[*h[:3], 9 + i] for i, h in enumerate(HAI)]
        qc4 = [[*h, f"1.{100 + i}"] for i, h in enumerate(HAI)]
        ca = (("cả phần", {"hang": [h[:3] for h in HAI], "td": ("Ngày", "Shop", "GMV"), "truong": SO[:3]}, [cho(ban)]),
              ("bán hàng và quảng cáo", {"hang": ba, "td": ("Ngày", "Shop", "GMV", "GMV Max"), "truong": (*SO[:3], "qc_gmvmax")}, [cho(ban), cho(qc)]),
              ("cột chưa rõ", {"hang": [h[:3] for h in HAI], "td": ("Ngày", "Shop", "DT2 (RM)"), "truong": ("ngay", "shop", "?")}, [cho(ban)]),
              ("chỉ quảng cáo", {"hang": qc4, "td": ("Ngày", "Shop", "GMV (RM)", "Số đơn", "GMV Max (RM)"), "truong": (*SO, "qc_gmvmax")}, [("chiso_shop", "se_ghi", 4), cho(qc)]),
              ("ghi được một phần", {}, [("chiso_shop", "se_ghi", 4)]),
              ("hàng thiếu shop", {"hang": [[h[0], h[1] if i < 2 else None, *h[2:]] for i, h in enumerate(HAI)], "td": ("Ngày", "Shop", "GMV (RM)", "Số đơn")}, [("chiso_shop", "se_ghi", 2)]))
        for ten, k, mong in ca:
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                lo = self.bang(**k)
                m = self.xem(lo)
                for i in self.hoi(m):
                    m = self.tra(lo, i, "de_cho")
                self.assertEqual((self.hoi(m), phan(m), m["duoc_ghi"]), ([], mong, any(p[1] == "se_ghi" for p in mong)))
                t = chu_(m)
                self.assertNotIn("Không ghi", t)
                self.assertEqual(t.count("Chờ xác nhận Sửa cách hiểu"), sum(p[1] == "de_cho" for p in mong), t)

    def test_phan_bi_bo_van_khong_ghi(self):
        """Bỏ hết các hàng của câu: không còn gì chờ thì phần vẫn "Không ghi"; 02 hàng bỏ, 02 hàng chờ thì "Chờ xác nhận" 02 hàng."""
        la_ = [[h[0], "Shop Lạ" if i < 2 else "Shop Khác", *h[2:]] for i, h in enumerate(HAI)]
        bo = ("bỏ hết", x("hang", lay=False))
        for sau, mong in ((bo, ("khong_ghi", 0)), (("để chờ", CHO), ("de_cho", 2))):
            with self.subTest(mong):
                self.doCleanups()
                self.setUp()
                lo = self.bang(la_, td=("Ngày", "Shop", "GMV (RM)", "Số đơn"))
                m = self.xem(lo)
                for i, (goc, y) in zip(self.hoi(m), (bo, sau)):
                    t = self.go(lo, goc, tt(y), cau=i)
                    self.assertEqual(t["trangthai"], "cho_ap", t["hoi"])
                    m = self.ap(lo, t)
                self.assertEqual(self.hoi(m), [])
                self.assertEqual([(p["tinhtrang"], p["so_dong"]) for p in m["phan"]], [mong])

    def test_ai_khai_sai_kieu_cot(self):
        """AI khai cột tiền là số đếm, cột số đơn là tiền: chỉ số quyết định kiểu, nên màn báo ghi được thì ghi được, đúng loại tiền; tệp không ghi loại tiền vẫn hỏi."""
        ba = [[NGAY[0], "Shop A", 100, 4, 10], [NGAY[1], "Shop A", 200, 5, None], [NGAY[0], "Shop B", 300, 6, 30], [NGAY[1], "Shop B", 400, 7, 40]]
        for sai in ({"gmv": "so"}, {"qc_gmvmax": "so"}, {"gmv": "so", "qc_gmvmax": "so", "so_don": "tien"}, {"gmv": "phantram"}):
            for don_vi in (" (RM)", ""):
                with self.subTest(sai=sai, don_vi=don_vi), mock.patch.dict(KIEU, sai):
                    self.doCleanups()
                    self.setUp()
                    lo = self.bang(ba, td=("Ngày", "Shop", "GMV" + don_vi, "Số đơn", "GMV Max" + don_vi), truong=(*SO, "qc_gmvmax"))
                    m = self.xem(lo)
                    if not don_vi:
                        q, = [q for q in m["cau"] if q["ma"] == "CH3"]
                        self.assertFalse(m["duoc_ghi"])
                        m = self.tra(lo, q["id"], "MYR")
                    self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
                    self.ghi(lo)
                    self.assertEqual((sum(self.kho("gmv").values()), {t for (_, _, f), (t, _) in self.so_kho().items() if f == "gmv"}, sum(self.kho("so_don").values())), (1000, {"MYR"}, 22))

    def test_go_shop_a_cho_roi_nut_cho_phan_con_lai(self):
        """01 câu: Shop A gõ để chờ, phần còn lại bấm để chờ: 01 dòng báo, đếm đủ 04 dòng (không chỉ lần sau)."""
        lo = self.bang()
        i, = self.hoi(self.xem(lo))
        t = self.go(lo, "Shop A để chờ", tt(shop_a), cau=i)
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"])
        m = self.ap(lo, t)
        self.assertEqual([(q["ma"], q["con_lai"]) for q in m["cau"]], [("CH3", 2)])
        m = self.tra(lo, i, "de_cho")
        self.assertEqual((self.hoi(m), [b["so"] for b in m["bao"] if b["ma"] == "cot_cho"]), ([], [4]))
        self.ghi(lo)
        self.assertEqual((sum(self.kho("so_don").values()), self.kho("gmv"), self.ds_cho(lo)), (22, {}, [("CH3", 4)]))

    def test_go_shop_a_cho_roi_chon_nut_cho_shop_b(self):
        lo = self.bang()
        i, = self.hoi(self.xem(lo))
        self.ap(lo, self.go(lo, "Shop A để chờ", tt(shop_a), cau=i))
        m = self.tra(lo, i, "MYR")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual((sum(self.kho("so_don").values()), sum(self.kho("gmv").values()), self.ds_cho(lo)), (22, 700, [("CH3", 2)]))

    def test_dau_so_co_nut_de_cho(self):
        """Câu dấu số (QĐ998): để chờ thì chỉ cột đó nằm lại."""
        lo = self.bang([[*y[:2], f"1.{y[2]}", y[3]] for y in HAI], td=("Ngày", "Shop", "GMV (RM)", "Số đơn"))
        q, = [q for q in self.xem(lo)["cau"] if q["ma"] == "CH4"]
        self.assertEqual(([c["ma"] for c in q["chon"]][-1], q["con_ro"]), ("de_cho", True))
        m = self.tra(lo, q["id"], "de_cho")
        self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
        self.ghi(lo)
        self.assertEqual((sum(self.kho("so_don").values()), self.kho("gmv")), (22, {}))

    def test_go_01_ngay_cho_o_cau_quang_cao(self):
        """02 cột quảng cáo, gõ "ngày 14 để chờ, còn lại cộng": quảng cáo ngày 14 chờ, GMV ngày 14 vẫn ghi; thẻ tính thử nêu đủ 02 dòng GMV."""
        lo = self.nap_gop(("T", [[NGAY[0], "Shop A", 100, 10, 20], [NGAY[1], "Shop A", 40, 11, 21]]), td=[*TD[:3], "Quảng cáo (RM)", "Quảng cáo CADS (RM)"], truong=("ngay", "shop", "gmv", "qc_cads", "qc_cads"))
        i, = self.hoi(self.xem(lo))
        t = self.go(lo, "ngày 14 để chờ", tt(ngay1), cau=i)
        self.assertEqual((t["trangthai"], [(y["ghi_vao"], y["so_dong"], [(z["truong"], z["so"]) for z in y["tien"]]) for y in t["thu"]], t["con_lai"]), ("cho_ap", [("chiso_shop", 1, [("gmv", 10000)])], 1))
        self.ap(lo, t)
        m = self.tra(lo, i, "cong")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual((sum(self.kho("gmv").values()), {(n, so) for (_, n, y), (_, so) in self.so_kho().items() if y != "gmv"}, self.ds_cho(lo)), (140, {(NGAY[1], 3200)}, [("CH2", 1)]))

    def test_go_cho_01_phan_roi_bam_de_cho_ca_cau(self):
        """Gõ 01 phần để chờ rồi bấm "Ghi nhận phần đã rõ": danh sách đếm đúng số dòng đang chờ, không đếm 02 lần dòng đã gõ, không chỉ đếm dòng đã gõ (QĐ956, QĐ957, QĐ1010)."""
        for ma in ("CH2", "CH3", "CH4", "CH14"):
            with self.subTest(ma):
                self.doCleanups()
                self.setUp()
                h, k, *_ = bangy.mau(ma, bangy.NGAY)
                lo = bangy.NenBang.nap_bang(self, h, **k)
                i = next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == ma)
                self.ap(lo, self.go(lo, "ngày 14 để chờ", tt(ngay1), cau=i))
                self.tra(lo, i, "de_cho")
                self.ghi(lo)
                self.assertEqual(self.ds_cho(lo), [(ma, 3)])

    def test_doi_cau_van_cho(self):
        """Gõ "MYR, ngày 14 để chờ", bấm Đổi rồi chọn nút: ngày 14 vẫn chờ GMV."""
        lo = self.bang()
        i, = self.hoi(self.xem(lo))
        self.ap(lo, self.go(lo, "MYR, ngày 14 để chờ", tt(x("cach_doc", tien="MYR"), ngay1), cau=i))
        m = self.tra(lo, i, None)
        for j in self.hoi(m):
            m = self.tra(lo, j, "MYR")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual((sum(self.kho("so_don").values()), sum(self.kho("gmv").values())), (22, 600))

    def test_cau_gop_dem_du_cac_trang(self):
        """Câu gộp 03 trang để chờ: danh sách lần nạp đếm đủ 05 dòng; gõ để chờ 01 trang thì đếm dòng của trang đó."""
        ba = (trang("Shop A", "Shop A", NGAY, (100, 1), (200, 2)), trang("Shop B", "Shop B", NGAY, (300, 3), (400, 4)), trang("Shop B 2", "Shop B", NGAY[2:], (500, 5)))
        lo = self.nap_gop(*ba)
        self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        self.ghi(lo)
        self.assertEqual(self.ds_cho(lo), [("CH2", 5)])
        self.doCleanups()
        self.setUp()
        lo = self.nap_gop(*ba)
        self.go_ap(lo, "trang Shop B để chờ, còn lại là quảng cáo", x("de_cho", {"trang": "Shop B"}), la(QC, "Shop A"), la(QC, "Shop B 2"))
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("gmv").values()), sum(n for _, n in self.ds_cho(lo))), (8, 1500, 2))
