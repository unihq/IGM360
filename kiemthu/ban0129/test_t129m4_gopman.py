"""T129-M4: màn 04 với các trường máy chủ thêm sau: câu dấu số có nút "Ghi nhận phần đã rõ" (QĐ955, QĐ998), so tổng theo từng loại tiền (QĐ995), câu "Nghĩa của cột" gộp nhiều trang tính (QĐ921).

Số bịa, tên giả, 0 máy chủ, 0 AI, 0 mạng.
"""
from unittest import mock

from kiemthu.ban0129.test_t129m4_gopcau import BA, KiemGopCau as _Gop
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_ogo import NenOgo, cau, cot2
from maychu.hethong import doctep, xemso

VND, MYR = (lambda so: {"tien": "VND", "so": so}), (lambda so: {"tien": "MYR", "so": so})
NEN = {"cau": [], "phan": [], "bao": [], "tien_le": {"MYR": 2, "VND": 0}, "so_shop": 1, "khop": [], "theo_shop": [], "theo_shop_tong": []}


def mot_dong(*h):
    return [" ".join("\n".join(chu(x.replace("<br>", " | ").replace("<em>", " | "))).replace("\u2060", "").split()) for x in h]


class KiemGop(NenOgo):
    def nut_(self, *ds):
        return mot_dong(*(ve({}, viec="console.log(JSON.stringify(VAO.v.ds.map(q => cnaCx({...VAO.v.nen, cau: VAO.v.ds}, q))))", ds=list(ds), nen=NEN)))

    def khop(self, *khop, bao=()):
        for gon in (False, True):
            t, = mot_dong(ve(NEN | {"khop": list(khop), "bao": list(bao)}, gon, viec="console.log(JSON.stringify(cnaKhop(VAO.d)))"))
        return t

    # ---- câu dấu số
    def test_dau_so_co_nut_cho(self):
        """Nút hiện theo `chon`, `con_ro`, không theo mã câu; phần chờ nêu số hàng, cột, trang tính."""
        q = cau("CH4", 12, ("my", "chau_au"), cot="C", tieu_de="GMV", trang="Bán hàng", mau=[{"o": "C2", "chu": "1.250"}]) | {"con_ro": True}
        khong = q | {"chon": q["chon"][:-1]}
        a, b, c, d, e = self.nut_(q, khong, q | {"con_ro": False}, {k: v for k, v in q.items() if k != "con_ro"}, q | {"dulieu": q["dulieu"] | {"trang": "(tệp CSV)", "tieu_de": None}})
        self.assertEqual(a, "Ghi nhận phần đã rõ Chờ xác nhận: 12 hàng ở cột “GMV” | Trang tính “Bán hàng”")
        self.assertEqual((b, c, d), ("", "", ""))
        self.assertEqual(e, "Ghi nhận phần đã rõ Chờ xác nhận: 12 hàng ở cột C")

    def test_dau_so_bang_khong_thua_cot(self):
        """Thêm nút ghi nhận thì bảng ô mẫu vẫn chỉ có 01 cột cho mỗi cách đọc."""
        q = cau("CH4", 12, ("cham", "phay"), cot="C", tieu_de="GMV", trang="Bán hàng", mau=[{"o": "C2", "chu": "1.250"}]) | {"con_ro": True}
        co, khong = ve({}, viec="console.log(JSON.stringify(VAO.v.ds.map(q => cnaTra({...VAO.v.nen, cau: VAO.v.ds}, q).bang)))", ds=[q, q | {"chon": q["chon"][:-1]}], nen=NEN)
        self.assertEqual(co.count("</th>"), 3)
        self.assertEqual(co, khong)

    def test_ngay_chua_ro_co_nut_cho(self):
        """Ngày không ghi năm; ngày, tháng viết lẫn: có nút chờ, phần chờ nêu cột và vài ngày trong tệp (QĐ956, QĐ998)."""
        mau = [{"o": f"A{r}", "chu": c} for r, c in ((2, "10/12"), (3, "11/12"), (4, "11/12"))]
        for kieu, them in (("thieu_nam", ["2026", "nam_khac"]), ("dao", ["dm", "md"])):
            q = {"id": f"CH5:T:{kieu}", "ma": "CH5", "ly": None, "so_dong": 12, "con_lai": 12, "con_ro": True, "traloi": None, "dulieu": {"kieu": kieu, "trang": "T", "cot": "A", "tieu_de": "Ngày", "mau": mau},
                 "chon": [{"ma": m, "ketqua": None, "goiy": False} for m in (*them, "de_cho")]}
            self.assertEqual(self.nut_(q)[0], "Ghi nhận phần đã rõ Chờ xác nhận: 12 hàng ở cột “Ngày” | 10/12, 11/12…")
            self.assertEqual(self.nut_(q | {"chon": q["chon"][:-1]})[0], "")
            self.assertEqual(self.nut_(q | {"con_ro": False})[0], "")

    def test_dau_so_da_de_cho(self):
        """Bấm nút rồi thì phần chờ ở chân trang nêu đúng cột."""
        q = cau("CH4", 12, ("my", "chau_au"), cot="C", tieu_de="GMV", trang="Bán hàng") | {"con_ro": True, "con_lai": 0, "traloi": {"chon": "de_cho", "them": None}}
        self.assertEqual(self.cum({q["id"]: (2, 13)}, q)[0], ["12 hàng ở cột “GMV”"])

    def cum(self, hang, *cau, bao=()):
        """Máy chủ đếm, gộp → (chữ từng phần, chữ ở chân trang). `hang` = {mã câu: (hàng đầu, hàng cuối)}."""
        cho = xemso.gop_cho({i: [["T", None, [[a, b]]]] for i, (a, b) in hang.items()}, [*cau], [*bao])
        return ve({}, viec="console.log(JSON.stringify([VAO.v.cho.map(cnaChoChu), cnaChoGop(VAO.v.cho, 2)]))", cho=cho)

    def test_cho_cung_cot(self):
        """02 câu chờ cùng 01 cột gộp 01 cụm; số là số hàng khác nhau: hàng nằm ở cả 02 câu đếm 01 lần, không cộng thẳng (QĐ955). Cột khác nhau giữ như cũ."""
        q = lambda i, so, cot="GMV": cau("CH4", so, ("my", "chau_au"), cot="C", tieu_de=cot, trang="T") | {"id": i, "con_ro": True, "con_lai": 0, "traloi": {"chon": "de_cho", "them": None}}
        a, b, c = q("a", 4), q("b", 2), q("c", 3, "Hủy")
        for ten, ds, hang, mong in (("không chung hàng", [a, b], {"a": (2, 5), "b": (6, 7)}, ["06 hàng ở cột “GMV”"]), ("chung 01 hàng", [a, b], {"a": (2, 5), "b": (5, 6)}, ["05 hàng ở cột “GMV”"]),
                                    ("câu này nằm gọn trong câu kia", [a, b], {"a": (2, 5), "b": (4, 5)}, ["04 hàng ở cột “GMV”"]),
                                    ("cột khác, chung hàng", [a, c], {"a": (2, 5), "c": (3, 5)}, ["04 hàng ở cột “GMV”", "03 hàng ở cột “Hủy”"])):
            with self.subTest(ten):
                self.assertEqual(self.cum(hang, *ds), [mong, " · ".join(mong)])
        d = q("d", 1, "Hoàn")
        self.assertEqual(self.cum({"a": (2, 5), "b": (6, 7), "c": (2, 4), "d": (2, 2)}, a, b, c, d)[1], "04 câu", "quá 02 cụm thì nêu số câu")

    # ---- so tổng
    def test_khop_tung_loai_tien(self):
        self.assertEqual(self.khop({"cot": "gmv", "tinh": MYR(560090), "tep": MYR(560090), "lech": False}, {"cot": "gmv", "tinh": VND(12500000), "tep": VND(12500000), "lech": False}),
                         "Khớp tổng GMV trong tệp | 5.600,90 MYR | 12.500.000 VND")

    def test_lech_01_trong_02_loai(self):
        """01 loại lệch, 01 loại khớp: loại nào ra loại đó, không cộng chung."""
        khop = {"cot": "gmv", "tinh": MYR(560090), "tep": MYR(560090), "lech": False}, {"cot": "gmv", "tinh": VND(12500000), "tep": VND(12600000), "lech": True}
        self.assertEqual(self.khop(*khop), "Lệch tổng GMV trong tệp | Tính lại 12.500.000 VND · trong tệp 12.600.000 VND · lệch 100.000 VND | Khớp tổng GMV trong tệp: 5.600,90 MYR")

    def test_lech_ca_02_loai(self):
        t = self.khop({"cot": "gmv", "tinh": MYR(100), "tep": MYR(300), "lech": True}, {"cot": "gmv", "tinh": VND(5), "tep": VND(9), "lech": True})
        self.assertEqual(t, "Lệch tổng GMV trong tệp | Tính lại 1,00 MYR · trong tệp 3,00 MYR · lệch 2,00 MYR | Tính lại 5 VND · trong tệp 9 VND · lệch 4 VND")

    def test_01_loai_tien_nhu_cu(self):
        a = {"cot": "gmv", "tinh": MYR(100), "tep": MYR(100), "lech": False}
        self.assertEqual(self.khop(a), "Khớp tổng GMV trong tệp | 1,00 MYR")
        self.assertEqual(self.khop(a | {"tep": MYR(300), "lech": True}), "Lệch tổng GMV trong tệp | Tính lại 1,00 · trong tệp 3,00 · lệch 2,00 MYR")

    def test_dong_bao_lech_kem_loai_tien(self):
        """Dòng báo hàng tổng lệch ghi loại tiền khi máy chủ nêu; cột đã nói ở đầu trang thì không nhắc lại."""
        viec = "console.log(JSON.stringify(cnaPhan(VAO.d, cnaV())))"
        bao = lambda tien, tep, tinh: {"ma": "lech_tong", "so": 1, "them": {"trang": "T1", "hang": 19, "cot": "E", "tieu_de": "Quảng cáo", "tep": tep, "tinh": tinh, "truong": "qc_chung"} | ({"tien": tien} if tien else {})}
        for b, mong in ((bao(None, "1240", "1260"), "trong tệp 1.240,00, cộng các hàng được 1.260,00"), (bao("MYR", "1240", "1260"), "trong tệp 1.240,00 MYR, cộng các hàng được 1.260,00 MYR"), (bao("VND", "1240000", "1260000"), "trong tệp 1.240.000 VND, cộng các hàng được 1.260.000 VND")):
            with self.subTest(mong):
                t, = mot_dong(ve(self.xem(self.hai_cot()) | {"bao": [b], "khop": []}, viec=viec))
                self.assertIn("Hàng tổng (hàng 19), cột Quảng cáo: " + mong, t)

    # ---- câu gộp nhiều trang tính
    def cot_(self, *ds):
        r = ve({}, viec="console.log(JSON.stringify(VAO.v.ds.map(q => { const d = {...VAO.v.nen, cau: VAO.v.ds}; return cnaTra(d, q).phu + '<em>' + cnaXn(d, q).join('<em>'); })))", ds=list(ds), nen=NEN)
        return mot_dong(*r)

    def test_gop_nhieu_trang(self):
        q = cot2("Hủy (RM)", so=58, trang=None, cot="F", tong="574.2", tien="MYR") | {"trang_ds": ["Shop A", "Shop B", "Shop C"], "cung": ["T1!F", "T2!F", "T3!F"]}
        khac = q | {"dulieu": q["dulieu"] | {"tong": None, "tien": None, "tong_ds": [{"tien": "MYR", "tong": "574.2"}, {"tien": "VND", "tong": "1250000"}]}}
        mot = q | {"trang_ds": None, "cung": None, "dulieu": q["dulieu"] | {"trang": "Chi QC"}}
        a, b, c, d = self.cot_(q, khac, mot, q | {"dulieu": q["dulieu"] | {"trang": "Shop A"}})
        self.assertEqual(a, "03 trang tính · 58 hàng | 58 hàng ở cột “Hủy (RM)” | 03 trang tính · tổng 574,20 MYR")
        self.assertEqual(b, "03 trang tính · 58 hàng | 58 hàng ở cột “Hủy (RM)” | 03 trang tính · tổng 574,20 MYR · 1.250.000 VND")
        self.assertEqual(c, "Trang tính “Chi QC” · 58 hàng | 58 hàng ở cột “Hủy (RM)” | Trang tính “Chi QC” · tổng 574,20 MYR")
        self.assertEqual(d, a, "câu gộp còn ghi trang đầu thì vẫn nêu đủ số trang")

    def test_gop_co_trang_chua_ro_tien(self):
        """01 trang chưa rõ loại tiền: tổng của trang đó hiện số, không hiện mã tiền."""
        q = cot2("Số tiền", so=8, trang=None, cot="F", tong=None, tien=None, tong_ds=[{"tien": "MYR", "tong": "3"}, {"tien": None, "tong": "12"}]) | {"trang_ds": ["Shop A", "Shop B"], "cung": []}
        t, = self.cot_(q)
        self.assertTrue(t.endswith("02 trang tính · tổng 3,00 MYR · 12,00"), t)

    def test_gop_lech(self):
        """Cột không khớp gộp nhiều trang: dòng phụ giữ câu tính lại, phần chờ nêu số trang."""
        q = cot2("Hủy (RM)", ly="lech", so=58, trang=None, cot="F", tong="574.2", tien="MYR", lech={"so_dong": 58, "mau": [{"hang": 2, "tep": "0", "tinh": "50.8"}]}) | {"trang_ds": ["Shop A", "Shop B", "Shop C"], "cung": []}
        t, = self.cot_(q)
        self.assertTrue(t.startswith("58 hàng · tính lại từ"), t)
        self.assertTrue(t.endswith("58 hàng ở cột “Hủy (RM)” | 03 trang tính · tổng 574,20 MYR"), t)

    def test_gop_de_cho_khong_dem_02_lan(self):
        """Để chờ câu gộp: các hàng của những trang trong câu chỉ đếm 01 lần ở phần chờ."""
        q = cot2("Hủy (RM)", so=58, trang=None, cot="F") | {"trang_ds": ["Shop A", "Shop B"], "cung": ["CH2:T1:F", "CH2:T2:F"], "con_lai": 0, "traloi": {"chon": "de_cho", "them": None}}
        hang = {"CH2:T1:F": [["Shop A", None, [[2, 30]]]], "CH2:T2:F": [["Shop B", None, [[2, 30]]]]}
        cho = xemso.gop_cho(hang, [q], [{"ma": "cot_cho", "so": 29, "them": {"trang": t, "cot": "F", "tieu_de": "Hủy (RM)", "cau": i}} for t, i in (("Shop A", "CH2:T1:F"), ("Shop B", "CH2:T2:F"))])
        self.assertEqual(ve({}, viec="console.log(JSON.stringify(VAO.v.cho.map(cnaChoChu)))", cho=cho), ["58 hàng ở cột “Hủy (RM)”"])


class KiemGopThat(_Gop):
    """Tệp 03 trang tính đi qua máy chủ thật rồi vẽ màn."""
    def test_that(self):
        lo = self.nap_gop(*BA)
        m = self.xem(lo)
        i = next(q["id"] for q in m["cau"] if not q["traloi"])
        for gon in (False, True):
            t = "\n".join(chu(ve(m, gon)))
            for y in ("Cần trả lời 01 câu", "Cột “Số tiền (RM)” thuộc khoản tiền gì?", "03 trang tính · 05 hàng", "Chờ xác nhận: 05 hàng ở cột “Số tiền (RM)”", "03 trang tính · tổng 15,00 MYR"):
                self.assertIn(y, t)
        m = self.tra(lo, i, "de_cho")
        t = "\n".join(chu(ve(m)))
        self.assertEqual(t.count("Chờ xác nhận"), 1)
        self.assertIn("Chờ xác nhận: 05 hàng ở cột “Số tiền (RM)”", t)

    def test_that_02_loai_tien(self):
        cu = doctep._shop
        with mock.patch.object(doctep, "_shop", side_effect=lambda t: [s | ({"tien": "VND"} if s["ma"] == "S2" else {}) for s in cu(t)]):
            m = self.xem(self.nap_gop(*BA, td=["Ngày", "Shop", "GMV", "Số tiền"]))
        q = next(q for q in m["cau"] if q["ma"] == "CH2")
        self.assertIn("03 trang tính · tổng 3,00 MYR · 12 VND", mot_dong(ve(m, viec="console.log(JSON.stringify(cnaXn(VAO.d, VAO.v.q)[1]))", q=q)))


for _t in [x for x in dir(KiemGopThat) if x.startswith("test_") and x not in vars(KiemGopThat)]:          # chỉ chạy bài viết ở đây
    setattr(KiemGopThat, _t, None)
del _t, _Gop
