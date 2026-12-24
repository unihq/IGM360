"""Cột trùng ở nhiều trang tính (0.12.9; QĐ921, QĐ924, QĐ953, QĐ956): hỏi đúng 01 câu, mỗi trang vẫn nhận riêng; trang khác nghĩa thì không gộp. Số bịa, tên giả, AI giả, 0 mạng."""
import tempfile
from contextlib import nullcontext
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml
from kiemthu.ban0129.test_t129h3_chepso import o_ref
from kiemthu.ban0129.test_t129m4_bangy import NGAY, NenBang
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import bocuc, congnap, doctep
from maychu.hethong.mohinh import tudo

TD = ["Ngày", "Shop", "GMV (RM)", "Số tiền (RM)"]
KIEU = {"ngay": "ngay", "shop": "chu", "gmv": "tien", "giatri_hoan": "tien", "?": "tien", "so_don": "so", "qc_cads": "tien", "qc_gmvmax": "tien", "tien_ma": "chu"}
QC = "qc_chung"
la = lambda f, trang=None: x("nghia_cot", cot="D", truong=f) | ({"cho": {"trang": trang}} if trang else {})


def trang(ten, shop, ngay, *so):
    return ten, [[n, shop, g, t] for n, (g, t) in zip(ngay, so)]


BA = (trang("Shop A", "Shop A", NGAY, (100, 1), (200, 2)), trang("Shop B", "Shop B", NGAY, (300, 3), (400, 4)), trang("Shop B 2", "Shop B", NGAY[2:], (500, 5)))


class NenGop(NenBang):
    def nap_gop(self, *ds, td=TD, truong=("ngay", "shop", "gmv", "?"), nho=False, ten="a.xlsx", **them):
        """Mỗi trang 01 bảng; phần tử thứ 03 của `ds` = (tiêu đề, trường) riêng của trang đó."""
        khoi, tep = [], []
        for t, hang, *rieng in ds:
            d, f = rieng[0] if rieng else (td, truong)
            tep.append((t, hang_xml(o_ref([d, *hang]))))
            khoi.append({"ten": t, "sheet": t, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
                         "cot": [{"cot": "ABCDEF"[i], "truong": y, "kieu": KIEU[y]} | ({"kieu_ngay": ["yyyy-mm-dd"]} if y == "ngay" else {}) for i, y in enumerate(f)]} | them)
        with tempfile.TemporaryDirectory() as d:
            than = xlsx(Path(d) / "t.xlsx", tep).read_bytes()
        lo = self.lo_moi(than, ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi})
        return lo

    def cho_hoi(self, m):
        """[(số trang, số dòng, tổng)] của các câu CH2 còn hỏi."""
        return [(len(q.get("trang_ds") or [0]), q["so_dong"], q["dulieu"]["tong"]) for q in m["cau"] if q["ma"] == "CH2" and not q["traloi"]]

    def go_ap(self, lo, goc, *ds):
        i = next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH2" and not q["traloi"])
        t = self.go(lo, goc, tt(*ds), cau=i)
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        return self.ap(lo, t)

    def kho(self, f):
        return {(s, n): so // 100 for (s, n, y), (_, so) in self.so_kho().items() if y == f}


class KiemGopCau(NenGop):
    def test_hai_cot_chua_ro_tung_cau(self):
        """Tệp có 02 cột chưa biết là số gì: trả lời xong cột nào thì câu cột đó hết, câu cột kia còn nguyên (QĐ915, QĐ931)."""
        for dau, sau in (("D", "E"), ("E", "D")):
            with self.subTest(dau=dau):
                self.doCleanups()
                self.setUp()
                lo = self.nap_gop(("T", [[f"2026-12-{n}", "Shop A", 100, 3, 7] for n in (14, 15, 16)]), td=["Ngày", "Shop", "GMV (RM)", "DT2", "DT3"], truong=("ngay", "shop", "gmv", "?", "?"))
                cau = lambda m: {q["dulieu"]["cot"]: (bool(q["traloi"]), q["con_lai"]) for q in m["cau"] if q["ma"] == "CH2"}
                self.assertEqual(cau(self.xem(lo)), {"D": (False, 3), "E": (False, 3)})
                for cot, f, mong in ((dau, "giatri_hoan", {dau: (True, 0), sau: (False, 3)}), (sau, "giatri_huy", {dau: (True, 0), sau: (True, 0)})):
                    i, = [q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH2" and q["dulieu"]["cot"] == cot]
                    t = self.go(lo, "tiền khách trả lại", tt(x("nghia_cot", {}, cot=cot, truong=f)), cau=i)
                    self.assertEqual((t["trangthai"], t["con_lai"]), ("cho_ap", 0))
                    self.assertEqual(cau(self.ap(lo, t)), mong)

    # ---- 01 câu
    def test_mot_cau_bam_nut(self):
        lo = self.nap_gop(*BA)
        m = self.xem(lo)
        q, = [q for q in m["cau"] if not q["traloi"]]
        self.assertEqual((q["trang_ds"], q["so_dong"], q["dulieu"]["tong"], q["dulieu"]["tien"], m["so_cau"], q["con_ro"]), (["Shop A", "Shop B", "Shop B 2"], 5, "15", "MYR", 1, True))
        m = self.tra(lo, q["id"], QC)
        self.assertEqual(self.hoi(m), [])
        da, = [q for q in m["cau"] if q["ma"] == "CH2"]
        self.assertEqual((da["traloi"]["chon"], da["trang_ds"], da["so_dong"]), (QC, ["Shop A", "Shop B", "Shop B 2"], 5))
        m = self.tra(lo, q["id"], None)
        self.assertEqual(self.cho_hoi(m), [(3, 5, "15")], "Đổi thì hỏi lại cả 03 trang")
        self.tra(lo, q["id"], QC)
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("gmv").values())), (15, 1500))

    def test_de_cho_gmv_van_ghi(self):
        lo = self.nap_gop(*BA)
        i = self.hoi(self.xem(lo))[0]
        m = self.tra(lo, i, "de_cho")
        self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
        self.ghi(lo)
        self.assertEqual((sum(self.kho("gmv").values()), self.kho(QC)), (1500, {}))

    def test_the_tinh_thu_neu_so_van_ghi(self):
        """Gõ để chờ ở câu 02 cột quảng cáo, câu cột tổng quảng cáo lệch: thẻ tính thử nêu GMV vẫn ghi, đúng như sổ sau khi ghi (QĐ956, QĐ935)."""
        dau = ["Ngày", "Shop", "GMV (RM)"]
        for ten, them, truong, so in (("CH2", ["Quảng cáo (RM)", "Quảng cáo CADS (RM)"], ("qc_cads", "qc_cads"), ((10, 20), (11, 21))),
                                      ("CH11", ["Tổng quảng cáo (RM)", "GMV Max (RM)", "C Ads (RM)"], ("qc_cads", "qc_gmvmax", "qc_cads"), ((20, 10, 5), (21, 10, 6)))):
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                lo = self.nap_gop(("T", [[NGAY[0], "Shop A", 100, *so[0]], [NGAY[1], "Shop A", 40, *so[1]]]), td=[*dau, *them], truong=("ngay", "shop", "gmv", *truong))
                i, = self.hoi(self.xem(lo))
                self.assertEqual(i.partition(":")[0], ten)
                t = self.go(lo, "kế toán xem lại", tt(x("de_cho")), cau=i)
                self.assertEqual([(y["ghi_vao"], y["so_dong"], [(z["truong"], z["so"]) for z in y["tien"]]) for y in t["thu"]], [("chiso_shop", 2, [("gmv", 14000)])])
                self.ap(lo, t)
                self.ghi(lo)
                self.assertEqual({y: so for (_, _, y), (_, so) in self.so_kho().items()}.keys(), {"gmv"})

    # ---- câu gõ
    def test_go_01_lan_cho_moi_trang(self):
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "chi phí quảng cáo", la(QC))
        self.assertEqual(self.hoi(m), [])
        da, = [q for q in m["cau"] if q["ma"] == "CH2"]
        self.assertEqual((len(da["trang_ds"]), da["traloi"]["chon"]), (3, "tudo"))
        self.ghi(lo)
        self.assertEqual(sum(self.kho(QC).values()), 15)

    def test_go_chi_01_trang(self):
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "chỉ trang Shop B là chi phí quảng cáo", la(QC, "Shop B"))
        self.assertEqual((self.cho_hoi(m), len(self.hoi(m))), ([(2, 3, "8")], 1))
        self.tra(lo, self.hoi(m)[0], "de_cho")
        self.ghi(lo)
        self.assertEqual((self.kho(QC), sum(self.kho("gmv").values())), ({("S2", NGAY[0]): 3, ("S2", NGAY[1]): 4}, 1500))

    def test_go_02_y_cho_02_trang(self):
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "trang Shop A là quảng cáo, trang Shop B là hoàn", la(QC, "Shop A"), la("giatri_hoan", "Shop B"))
        self.assertEqual(self.cho_hoi(m), [(1, 1, "5")])
        self.tra(lo, self.hoi(m)[0], "khong_dung")
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("giatri_hoan").values())), (3, 7))

    def test_go_01_trang_con_lai_de_cho(self):
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "trang Shop B là quảng cáo, còn lại để chờ", la(QC, "Shop B"), x("de_cho", {"con_lai": True}))
        self.assertEqual((self.hoi(m), [y["so_dong"] for y in m["cho"]]), ([], [3]))          # 02 hàng của Shop A, 01 hàng của Shop B 2
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("gmv").values())), (7, 1500))

    def test_go_kem_don_vi(self):
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "chi phí quảng cáo, theo nghìn", la(QC), x("cach_doc", he_so=1000))
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("gmv").values())), (15_000, 1500))

    def test_go_roi_doi(self):
        """Đổi câu đã gõ kèm đơn vị: hỏi lại cả 03 trang; ý về đơn vị là ý khác nên còn đó, máy hỏi lại từng trang, không lặng lẽ nhân nghìn (như khi tệp có 01 trang)."""
        lo = self.nap_gop(*BA)
        m = self.go_ap(lo, "chi phí quảng cáo, theo nghìn", la(QC), x("cach_doc", he_so=1000))
        da, = [q for q in m["cau"] if q["ma"] == "CH2"]
        m = self.tra(lo, da["id"], None)
        self.assertEqual(self.cho_hoi(m), [(3, 5, "15")])
        dv = self.hoi(self.tra(lo, da["id"], QC))
        self.assertEqual({i.partition(":")[0] for i in dv}, {"CH14"})
        for i in dv:
            self.tra(lo, i, 1)
        self.ghi(lo)
        self.assertEqual(sum(self.kho(QC).values()), 15)

    def test_khac_loai_tien_thi_tong_rieng(self):
        """Tệp không ghi loại tiền, 02 shop khai 02 loại tiền: câu gộp nêu tổng theo từng loại, không cộng chung."""
        cu = doctep._shop
        with mock.patch.object(doctep, "_shop", side_effect=lambda t: [s | ({"tien": "VND"} if s["ma"] == "S2" else {}) for s in cu(t)]):
            m = self.xem(self.nap_gop(*BA, td=["Ngày", "Shop", "GMV", "Số tiền"]))
        q = next(q for q in m["cau"] if q["ma"] == "CH2")
        self.assertEqual((len(q["trang_ds"]), q["dulieu"]["tong"], q["dulieu"]["tong_ds"]), (3, None, [{"tien": "MYR", "tong": "3"}, {"tien": "VND", "tong": "12"}]))

    def test_moi_trang_01_cach_doc_lai(self):
        """01 trang lấy số cột đang hỏi, trang kia để chờ, kèm "theo nghìn" mà không nói của cột nào: hỏi lại, không đoán."""
        lo = self.nap_gop(*BA)
        i = self.hoi(self.xem(lo))[0]
        t = self.go(lo, "trang Shop A là quảng cáo, còn lại để chờ, theo nghìn", tt(la(QC, "Shop A"), x("de_cho", {"con_lai": True}), x("cach_doc", he_so=1000)), cau=i)
        self.assertEqual((t["trangthai"], t["loi_ma"], tudo.LY["cot"] in self.goi[1][0]), ("loi", "chua_hieu", True))

    def test_go_cot_khac_cung_cau(self):
        """Câu gõ nói thêm cột GMV: cột đó đổi nghĩa ở đủ các trang."""
        lo = self.nap_gop(*BA)
        self.go_ap(lo, "cột D là quảng cáo, cột C là giá trị hoàn", la(QC), x("nghia_cot", cot="C", truong="giatri_hoan"))
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("giatri_hoan").values()), self.kho("gmv")), (15, 1500, {}))

    def test_cot_khong_khop(self):
        """Câu "cột không khớp" trùng ở 03 trang: 01 câu, số dòng lệch cộng đủ các trang; bấm nút hay gõ đều nhận cho cả 03 trang."""
        hoan, qh = ("ngay", "shop", "gmv", "giatri_hoan"), [{"ket": "C", "phep": "tong", "tu": ["D"]}]
        for cach in ("nut", "go"):
            with self.subTest(cach):
                self.doCleanups()
                self.setUp()
                lo = self.nap_gop(*BA, truong=hoan, quan_he=qh)
                m = self.xem(lo)
                q = next(q for q in m["cau"] if q["ma"] == "CH2")
                self.assertEqual((q["dulieu"]["cot"], len(q["trang_ds"]), q["dulieu"]["lech"]["so_dong"], m["so_cau"]), ("C", 3, 5, 1))
                m = self.tra(lo, q["id"], "dung") if cach == "nut" else self.go_ap(lo, "cột này là quảng cáo", x("nghia_cot", cot="C", truong=QC))
                self.assertEqual([i for i in self.hoi(m) if i.startswith("CH2")], [])
                for i in self.hoi(m):
                    self.tra(lo, i, "dung")
                self.ghi(lo)
                self.assertEqual((sum(self.kho("gmv" if cach == "nut" else QC).values()), sum(self.kho("giatri_hoan").values())), (1500, 15))

    # ---- không gộp
    def test_ten_trang_khac_nghia_thi_02_cau(self):
        for a, b in (("Doanh thu", "Quảng cáo"), ("GMV Shop A", "Ads Shop A"), ("KL", "PJ")):
            with self.subTest(a):
                self.doCleanups()
                self.setUp()
                m = self.xem(self.nap_gop(trang(a, "Shop A", NGAY, (100, 1)), trang(b, "Shop A", NGAY[1:], (200, 2))))
                self.assertEqual((self.cho_hoi(m), m["so_cau"]), ([(1, 1, "1"), (1, 1, "2")], 2))

    def test_ten_trang_cung_nghia_thi_01_cau(self):
        for a, b in (("Tháng 10", "Tháng 11"), ("Sheet1", "Sheet2"), ("Doanh thu Shop A", "Doanh thu Shop B")):
            with self.subTest(a):
                self.doCleanups()
                self.setUp()
                m = self.xem(self.nap_gop(trang(a, "Shop A", NGAY, (100, 1)), trang(b, "Shop B", NGAY[1:], (200, 2))))
                self.assertEqual(self.cho_hoi(m), [(2, 2, "3")])

    def test_trang_them_cot_hoi_rieng(self):
        a, h = trang("Shop B", "Shop B", NGAY, (300, 3))
        m = self.xem(self.nap_gop(BA[0], (a, [[*y, 7] for y in h], ([*TD, "Số đơn"], ("ngay", "shop", "gmv", "?", "so_don")))))
        self.assertEqual(self.cho_hoi(m), [(1, 2, "3"), (1, 1, "3")])

    # ---- để chờ vì shop chưa khai công ty, khai xong
    def test_khai_cong_ty_xong_bam_ghi_01_lan(self):
        """Shop B chưa khai công ty: để chờ, ghi phần Shop A; khai xong mở lại thì bấm Ghi 01 lần là ghi. Số cũ đổi giữa chừng thì vẫn báo."""
        dat = lambda v: congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE shop SET congty_id = ? WHERE ma = 'S2'", (v,)))
        ct = congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("SELECT congty_id FROM shop WHERE ma = 'S2'").fetchone()[0])
        dat(None)
        lo = self.nap_gop(*((t, [y[:3] for y in h]) for t, h in BA), td=TD[:3], truong=("ngay", "shop", "gmv"))
        self.tra(lo, "CH9::S2", "de_cho")
        self.ghi(lo)
        self.assertEqual(sum(self.kho("gmv").values()), 300)
        dat(ct)
        m = self.xem(lo)
        self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
        self.assertEqual(self.goi_api(lo, "ghi", {"dau_xem": "0" * 32, "ghi_lai": True}).status_code, 409, "dấu khác thì vẫn báo")
        r = self.goi_api(lo, "ghi", {"dau_xem": m["dau_xem"], "ghi_lai": True})
        self.assertEqual(r.status_code, 200, r.text[:200])
        self.assertEqual(sum(self.kho("gmv").values()), 1500)

    # ---- tệp sau
    def test_tep_sau_khong_hoi_lai(self):
        lo = self.nap_gop(*BA)
        self.go_ap(lo, "trang Shop A là quảng cáo, trang Shop B và Shop B 2 là hoàn", la(QC, "Shop A"), la("giatri_hoan", "Shop B"), la("giatri_hoan", "Shop B 2"))
        self.ghi(lo)
        lo = self.nap_gop(*((t, [[n.replace("-12-", "-11-"), *y] for n, *y in h]) for t, h in BA), nho=True, ten="b.xlsx")
        m = self.xem(lo)
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual((sum(self.kho(QC).values()), sum(self.kho("giatri_hoan").values())), (6, 24))
