"""Số lệch cỡ so với số đã có (CH11): câu hỏi chỉ đúng cột lệch, nêu số trong tệp và số thường ngày; chọn lại đơn vị chỉ đổi cột đó (0.12.9 M4; QĐ990, QĐ935, QĐ958).
Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_bangy import NenBang
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt

COT = ("gmv", "huyhoan", "quangcao")


class KiemLechCot(NenBang):
    def nap_ngay(self, ngay, gmv, huy, qc, don=5, ten="a.csv", td="Quảng cáo (RM)"):
        """Mỗi ngày 01 hàng Shop A; giá trị None = tệp không có cột đó."""
        hang = [[f"2026-{n}", "Shop A", gmv, don, huy, *([] if qc is None else [qc])] for n in ngay]
        lo = self.nap_bang(hang, nho=True, e="Hủy (RM)", truong_e="giatri_huy", them=() if qc is None else ((td, "qc_gmvmax"),), ten=ten)
        return lo, self.xem(lo)

    def cu(self, so_ngay=3, **k):
        lo, m = self.nap_ngay([f"11-{n:02d}" for n in range(1, so_ngay + 1)], **({"gmv": 100, "huy": 2, "qc": 10} | k))
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)

    def moi(self):
        self.doCleanups()
        self.setUp()

    def tong(self, m):
        s, = m["theo_shop"]
        return {f: s[f] and s[f]["so"] for f in ("gmv", "huyhoan")}

    def lech(self, m):
        q, = (q for q in m["cau"] if q["id"] == "CH11::S1:co")
        dl = q["dulieu"]
        return q, [(x["truong"], x["cot"], x["tep"]["so"], x["thuong"]["so"], x["lan"], x["cao"]) for x in dl["cot_lech"]]

    def test_chi_dung_cot_lech(self):
        """01 cột lệch thì chỉ nêu cột đó, dù shop có ít hay đủ 14 ngày số cũ; ô mẫu lấy ở cột đó; đủ 30 lần là hỏi."""
        for so_ngay in (3, 15):
            for doi, mong, o in ((dict(huy=60), ("giatri_huy", "E", 6_000, 200, 30, True), "E2"), (dict(qc=400), ("qc_chung", "F", 40_000, 1_000, 40, True), "F2"),
                                 (dict(gmv=4000, huy=2), ("gmv_don", "C", 80_000, 2_000, 40, True), "C2")):
                with self.subTest(so_ngay=so_ngay, doi=doi):
                    self.moi()
                    self.cu(so_ngay)
                    _, m = self.nap_ngay(("12-01", "12-02"), **({"gmv": 100, "huy": 2, "qc": 10} | doi), ten="b.csv")
                    q, co = self.lech(m)
                    self.assertEqual((co, q["dulieu"]["mau"][0]["o"], q["dulieu"]["cot"]), ([mong], o, mong[1]))

    def test_gmv_khong_co_so_don(self):
        self.cu(don=None)
        _, m = self.nap_ngay(("12-01", "12-02"), 4000, 2, 10, None, "b.csv")
        self.assertEqual(self.lech(m)[1], [("gmv", "C", 400_000, 10_000, 40, True)])

    def test_nhieu_cot_lech_01_cau(self):
        self.cu(gmv=5000, huy=90, qc=400)
        _, m = self.nap_ngay(("12-01",), 5000, 3, 10, ten="b.csv")
        self.assertEqual(self.lech(m)[1], [("giatri_huy", "E", 300, 9_000, 30, False), ("qc_chung", "F", 1_000, 40_000, 40, False)])

    def test_cho_khac_cot_theo_ngay(self):
        """Hủy của ngày 01, quảng cáo của ngày 02 để chờ: mỗi ngày chỉ giữ lại đúng cột nói cho ngày đó, nói theo thứ tự nào cũng vậy (QĐ956)."""
        cho = lambda ngay, cot: x("de_cho", {"tu": f"2026-12-{ngay}", "den": f"2026-12-{ngay}", "cot": cot})
        hai = cho("01", "E"), cho("02", "F")
        for y in (hai, hai[::-1]):
            with self.subTest(y=y):
                self.moi()
                self.cu(gmv=5000, huy=90, qc=400)
                lo, _ = self.nap_ngay(("12-01", "12-02"), 5000, 3, 10, ten="b.csv")
                t = self.go(lo, "Hủy ngày 1, quảng cáo ngày 2 để chờ", tt(*y), cau="CH11::S1:co")
                self.assertEqual(t["trangthai"], "cho_ap", t["hoi"])
                self.ap(lo, t)
                self.assertEqual(self.hoi(self.tra(lo, "CH11::S1:co", "dung")), [])
                self.ghi(lo)
                self.assertEqual({k[1:]: v[1] for k, v in self.so_kho().items() if k[1] > "2026-12" and k[2] in ("giatri_huy", "qc_chung")},
                                 {("2026-12-02", "giatri_huy"): 300, ("2026-12-01", "qc_chung"): 1_000})

    def test_chon_lai_chi_doi_cot_do(self):
        """Tệp ghi cột hủy theo nghìn, GMV ghi đủ: chọn lại đơn vị thì GMV giữ nguyên. Các cột cùng lệch thì đổi cả bảng, hỏi cả loại tiền."""
        for so_ngay in (3, 15):
            for cu, doi, hoi, mong in ((dict(gmv=5000, huy=2000), dict(gmv=5000, huy=2), ["CH14::S1:lai"], (1_000_000, 400_000)),
                                       (dict(gmv=5000, huy=2000, qc=None), dict(gmv=5, huy=2, qc=None), ["CH3::S1:lai", "CH14::S1:lai"], (1_000_000, 400_000))):
                with self.subTest(so_ngay=so_ngay, doi=doi):
                    self.moi()
                    self.cu(so_ngay, **cu)
                    lo, _ = self.nap_ngay(("12-01", "12-02"), **({"qc": 10} | doi), ten="b.csv")
                    m = self.tra(lo, "CH11::S1:co", "chon_lai")
                    self.assertEqual(self.hoi(m), hoi)
                    if len(hoi) > 1:
                        self.tra(lo, "CH3::S1:lai", "MYR")
                    m = self.tra(lo, "CH14::S1:lai", 1000)
                    self.assertEqual((self.hoi(m), self.tong(m)), ([], {"gmv": mong[0], "huyhoan": mong[1]}))
                    self.ghi(lo)
                    _, m = self.nap_ngay(("12-08", "12-09"), **({"qc": 10} | doi), ten="c.csv")          # tệp sau nhớ đúng cột đó, không hỏi, không nhân cột khác
                    self.assertEqual((self.hoi(m), self.tong(m)), ([], {"gmv": mong[0], "huyhoan": mong[1]}))
