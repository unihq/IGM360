"""CH1, CH2 (0.12.9; QĐ952, QĐ953, QĐ955, QĐ956): phần chưa rõ là loại số liệu nào, cột chưa rõ là số gì thì hỏi đúng 01 câu; để chờ thì chỉ cột đó chờ, số khác
vẫn ghi. Số bịa, tên giả, AI giả, 0 mạng."""
import re
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129m4_bangy import T, NenBang
from kiemthu.ban0129.test_t129m4_nhanrieng import SOI
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import bocuc
from maychu.hethong.mohinh import apcach, cachtach

NGAY = ("2026-12-14", "2026-12-15", "2026-12-16")
BA = [[n, "Shop A", v] for n, v in zip(NGAY, (100, 200, 300))]
CO_GMV = [[*h, g] for h, g in zip(BA, (1000, 1100, 1200))]
S1 = lambda f, gia, tien="MYR": {("S1", n, f): (tien, v * 100) for n, v in zip(NGAY, gia)}
CH1, CH2 = f"CH1:{T}:1:loai", f"CH2:{T}:1:C"


class KiemLoaiCot(NenBang):
    def nap_la(self, hang_=BA, td=("Số tiền (RM)",), truong=("?",), con_hop=None, ten="a.csv", nho=False):
        cot = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
               *({"cot": "CDEF"[i], "truong": f, "kieu": "tien"} for i, f in enumerate(truong))]
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": cot} | ({"con_hop": con_hop} if con_hop else {})
        lo = self.lo_moi("\n".join([";".join(["Ngày", "Shop", *td]), *(";".join(map(str, h)) for h in hang_)]).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Bảng tiền", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def go_ap(self, lo, goc, *ds, ma="CH2"):
        t = self.go(lo, goc, tt(*ds), ma=ma)
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        return self.ap(lo, t)

    def ghi_so(self, lo, m, mong):
        self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
        self.ghi(lo)
        self.assertEqual(self.so_kho(), mong)

    def bao_cho(self, m):
        return [(b["so"], b["them"]["cau"], b["them"]["cot"], b["them"]["tieu_de"], b["them"]["tong"], b["them"]["tien"]) for b in m["bao"] if b["ma"] == "cot_cho"]

    # ---- CH1
    def test_a_ten_loai_khong_lo_ma(self):
        """KT-0129-189 (QĐ907): nút và câu đã trả lời của mọi loại tệp là tên loại, không phải mã của máy."""
        m = self.xem(self.nap_la(truong=("gmv",), con_hop="rut_tien"))
        self.assertEqual(self.hoi(m), [CH1])
        loai = sorted({*apcach._LOAI_CH1, *cachtach.KHUON, *cachtach.KHUON_KHAC} - set(apcach._LOAI_CH1.values()) | {"giu_goc", "de_cho"})
        ra = man.ve(m, viec=SOI, ma=loai)
        self.assertEqual({x[0] for x in ra} >= set(loai), True)
        for gt, truoc, h in ra:
            self.assertEqual([d for d in man.chu(h) if re.search(r"[a-z]_[a-z]|undefined|\bnull\b", d) or d.strip() == gt], [], (gt, truoc))

    def test_a_loai_la_so_ban(self):
        lo = self.nap_la(truong=("gmv",), con_hop="rut_tien")
        m = self.xem(lo)
        self.assertEqual(self.hoi(m), [CH1], "chỉ hỏi loại số liệu trước")
        q = self.cau(m, "CH1")
        self.assertEqual([c["ma"] for c in q["chon"]], ["chiso_shop", "rut_tien", "giu_goc", "de_cho"])
        self.assertEqual((q["so_dong"], q["dulieu"]["loai"], [c["cot"] for c in q["dulieu"]["cac_cot"]], len(q["dulieu"]["hang_mau"]) > 0, q["con_ro"]), (3, "rut_tien", ["A", "B", "C"], True, False))
        m = self.go_ap(lo, "là số bán", x("phan_la", loai="chiso_shop_ngay"), ma="CH1")
        self.ghi_so(lo, m, S1("gmv", (100, 200, 300)))

    def test_b_loai_khac_thi_giu_goc(self):
        for goc, loai in (("tiền sàn về", "rut_tien"), ("không dùng", "bo_qua")):
            with self.subTest(goc):
                self.doCleanups()
                self.setUp()
                lo = self.nap_la(con_hop="rut_tien")
                m = self.go_ap(lo, goc, x("phan_la", loai=loai), ma="CH1")
                self.assertEqual((self.hoi(m), m["theo_shop"], m["duoc_ghi"]), ([], [], False))
                m = self.tra(lo, CH1, None)
                self.assertEqual(self.hoi(m), [CH1], "Đổi được")

    def test_loai_doi_chieu_va_de_cho(self):
        lo = self.nap_la(truong=("gmv",), con_hop="doi_chieu")
        self.assertEqual([c["ma"] for c in self.cau(self.xem(lo), "CH1")["chon"]], ["chiso_shop", "doichieu", "giu_goc", "de_cho"])
        m = self.tra(lo, CH1, "de_cho")
        self.assertEqual((self.hoi(m), m["theo_shop"]), ([], []))
        self.assertEqual(self.hoi(self.tra(lo, CH1, None)), [CH1])

    def test_ch1_go_ro_nghia_cot(self):
        lo = self.nap_la(con_hop="rut_tien")
        self.ghi_so(lo, self.go_ap(lo, "là doanh số", x("nghia_cot", cot="C", truong="gmv"), ma="CH1"), S1("gmv", (100, 200, 300)))

    # ---- CH2
    def test_cau_chua_tra_loi_du_so_de_nhin(self):
        """Lúc chưa trả lời: có tổng của cột đang hỏi (đúng như tệp), hàng mẫu kèm ngày và GMV cùng hàng; cột đang hỏi không nằm trong "Cột không dùng" (QĐ955, QĐ956)."""
        for hang_, td, truong, cot, o in ((BA, ("Số tiền (RM)",), ("?",), ["A", "C"], [NGAY[0], "100"]),
                                          (CO_GMV, ("Số tiền (RM)", "GMV (RM)"), ("?", "gmv"), ["A", "D", "C"], [NGAY[0], "1000", "100"])):
            m = self.xem(self.nap_la(hang_, td, truong, ten=f"{len(td)}.csv"))
            u = self.cau(m, "CH2")["dulieu"]
            self.assertEqual((u["cot"], u["tong"], u["tien"], u["hang_mau"][0]["o_cot"], u["hang_mau"][0]["o"]), ("C", "600", "MYR", cot, o))
            self.assertEqual([b for b in m["bao"] if b["ma"] == "cot_bo"], [])
        m = self.tra(self.nap_la(CO_GMV, ("Số tiền (RM)", "GMV (RM)"), ("?", "gmv"), ten="b.csv"), CH2, "khong_dung")
        self.assertEqual([b["them"]["cot"] for b in m["bao"] if b["ma"] == "cot_bo"], [["C"]], "trả lời không dùng rồi thì mới nêu")

    def test_c_doanh_so(self):
        lo = self.nap_la()
        m = self.xem(lo)
        self.assertEqual((self.hoi(m), self.cau(m, "CH2")["con_ro"]), ([CH2], False))
        self.ghi_so(lo, self.go_ap(lo, "doanh số", x("nghia_cot", cot="C", truong="gmv")), S1("gmv", (100, 200, 300)))

    def test_d_quang_cao_theo_nghin(self):
        lo = self.nap_la()
        m = self.go_ap(lo, "chi phí quảng cáo, tính theo nghìn", x("nghia_cot", cot="C", truong="qc_chung"), x("cach_doc", he_so=1000))
        self.ghi_so(lo, m, S1("qc_chung", (100_000, 200_000, 300_000)))

    def test_don_vi_chi_cot_dang_hoi(self):
        """QĐ958: đang hỏi 01 cột, "theo nghìn" không nêu shop thì cả cột đó, không lan sang cột GMV; tệp sau không lặng lẽ ghi số chưa nhân."""
        k = dict(td=("Số tiền (RM)", "GMV (RM)"), truong=("?", "gmv"), nho=True)
        lo = self.nap_la(CO_GMV, **k)
        m = self.go_ap(lo, "chi phí quảng cáo, tính theo nghìn", x("nghia_cot", cot="C", truong="qc_chung"), x("cach_doc", he_so=1000))
        self.ghi_so(lo, m, S1("gmv", (1000, 1100, 1200)) | S1("qc_chung", (100_000, 200_000, 300_000)))
        self.sau([["2026-12-17", "Shop A", 41, 990]], "quangcao", 41_000, k)

    def test_don_vi_cua_bang_mot_cot(self):
        lo = self.nap_la(nho=True)
        self.ghi_so(lo, self.go_ap(lo, "doanh số, theo nghìn", x("nghia_cot", cot="C", truong="gmv"), x("cach_doc", he_so=1000)), S1("gmv", (100_000, 200_000, 300_000)))
        self.sau([["2026-12-17", "Shop A", 41]], "gmv", 41_000, {"nho": True})

    def sau(self, hang_, muc, so, k):
        """Tệp sau cùng bố cục: số đã nhân, màn nêu đơn vị đang dùng ở đúng cột đó, đổi được."""
        m = self.xem(self.nap_la(hang_, ten="b.csv", **k))
        self.assertEqual((self.hoi(m), m["theo_shop"][0][muc]["so"]), ([], so * 100))
        self.assertEqual([(q["id"], q["traloi"]["chon"]) for q in m["cau"] if q["ma"] == "CH14"], [(f"CH14:{T}:1:C", 1000)])

    def test_e_khong_dung(self):
        lo = self.nap_la()
        m = self.go_ap(lo, "không dùng", x("nghia_cot", cot="C", truong="khong_dung"))
        self.assertEqual((self.hoi(m), m["duoc_ghi"], m["theo_shop"]), ([], False, []))
        self.assertEqual([(p["ghi_vao"], p["so_dong"]) for p in m["phan"]], [("chiso_shop", 3)], "phần vẫn ở màn để đổi lại")
        self.assertEqual(self.hoi(self.tra(lo, CH2, None)), [CH2])

    def test_f_khoan_chua_co_cho_chua(self):
        for hang_, td, truong, so in ((BA, ("Số tiền (RM)",), ("?",), {}), (CO_GMV, ("Số tiền (RM)", "GMV (RM)"), ("?", "gmv"), S1("gmv", (1000, 1100, 1200)))):
            with self.subTest(td):
                self.doCleanups()
                self.setUp()
                lo = self.nap_la(hang_, td, truong)
                self.assertEqual(self.cau(self.xem(lo), "CH2")["con_ro"], bool(so))
                m = self.go_ap(lo, "phí vận chuyển", x("de_cho"))
                self.assertEqual(self.bao_cho(m), [(3, CH2, "C", "Số tiền (RM)", "600", "MYR")])
                if so:
                    self.ghi_so(lo, m, so)
                    self.assertEqual(self.bao_cho(self.xem(lo)), [(3, CH2, "C", "Số tiền (RM)", "600", "MYR")])
                else:
                    self.assertEqual((self.hoi(m), m["theo_shop"]), ([], []))

    def test_g_het_han_muc(self):
        lo = self.nap_la(CO_GMV, ("Số tiền (RM)", "GMV (RM)"), ("?", "gmv"))
        t = self.go(lo, "phí vận chuyển", {"loi": "không gọi được AI", "bo_qua": [{"lydo": "hết hạn mức"}]}, ma="CH2")
        self.assertEqual((t["trangthai"], t["goc"]), ("loi", "phí vận chuyển"))
        m = self.tra(lo, CH2, "de_cho")          # tệp chỉ có 01 trang: câu gõ còn nguyên, chưa ghi; bỏ câu gõ thì ghi được phần đã rõ (QĐ1158)
        self.assertEqual((m["duoc_ghi"], m["tudo"]["goc"], self.so_kho()), (False, "phí vận chuyển", {}))
        self.goi_tudo(lo, f"/{t['id']}/bo", {})
        self.ghi_so(lo, self.tra(lo, CH2, "de_cho"), S1("gmv", (1000, 1100, 1200)))

    def test_h_co_chu_noi_ro_thi_khong_hoi(self):
        self.assertEqual(self.hoi(self.xem(self.nap_la(td=("GMV (RM)",), truong=("gmv",), ten="doanh thu.csv"))), [])

    def test_i_tep_sau_khong_hoi_lai(self):
        lo = self.nap_la(truong=("gmv",), con_hop="rut_tien", nho=True)
        self.ghi_so(lo, self.go_ap(lo, "là số bán", x("phan_la", loai="chiso_shop_ngay"), ma="CH1"), S1("gmv", (100, 200, 300)))
        sau = [["2026-12-17", "Shop A", 410], ["2026-12-18", "Shop A", 520]]
        self.assertEqual(self.hoi(self.xem(self.nap_la(sau, truong=("gmv",), con_hop="rut_tien", nho=True, ten="b.csv"))), [])

    def test_de_cho_cot_thi_tep_sau_van_hoi(self):
        k = dict(td=("Số tiền (RM)", "GMV (RM)"), truong=("?", "gmv"), nho=True)
        lo = self.nap_la(CO_GMV, **k)
        self.tra(lo, CH2, "de_cho")
        self.ghi(lo)
        self.assertEqual(self.hoi(self.xem(self.nap_la([["2026-12-17", "Shop A", 41, 990]], ten="b.csv", **k))), [CH2])

    def cho(self, lo):
        return next(x for x in self.c.get("/api/congnap/lo").json()["ds"] if x["lonap_id"] == lo).get("cho")

    def test_danh_sach_lan_nap(self):
        """QĐ957: danh sách nêu câu còn chờ của lần đã ghi; trả lời mà chưa bấm Ghi thì vẫn còn, ghi lại thì hết."""
        lo = self.nap_la(CO_GMV, ("Số tiền (RM)", "GMV (RM)"), ("?", "gmv"))
        self.tra(lo, CH2, "de_cho")
        self.assertIsNone(self.cho(lo), "chưa ghi")
        self.ghi(lo)
        mong = [{"cau": CH2, "ma": "CH2", "trang": None, "cot": "C", "tieu_de": "Số tiền (RM)", "so_dong": 3}]
        self.assertEqual(self.cho(lo), mong)
        self.tra(lo, CH2, "qc_chung")
        self.assertEqual(self.cho(lo), mong)
        self.ghi(lo, ghi_lai=True)
        self.assertIsNone(self.cho(lo))
        self.assertEqual(self.so_kho(), S1("gmv", (1000, 1100, 1200)) | S1("qc_chung", (100, 200, 300)))

    def test_hai_cot_la(self):
        """Để chờ 01 cột thì câu của cột kia còn nguyên."""
        lo = self.nap_la(CO_GMV, ("Số 1 (RM)", "Số 2 (RM)"), ("?", "?"))
        m = self.tra(lo, CH2, "de_cho")
        self.assertEqual(self.hoi(m), [f"CH2:{T}:1:D"])
        self.ghi_so(lo, self.tra(lo, f"CH2:{T}:1:D", "gmv"), S1("gmv", (1000, 1100, 1200)))
