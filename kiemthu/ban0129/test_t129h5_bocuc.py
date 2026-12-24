"""Bài kiểm 0.12.9 T129-H5 – nhớ bố cục đã xác nhận, tệp sau máy tự tách, 0 lượt AI (QĐ903, QĐ905, QĐ35, QĐ50, QĐ55).

Tệp giả, AI giả, Drive giả, 0 mạng. Chốt: chỉ hỏi lại đúng chỗ đổi (loại tiền, đơn vị, dấu số, thứ tự ngày tháng); khác tiêu đề, kiểu ô, có chữ lạ, số lạ
thì AI đọc lại; bố cục mới không đè bố cục cũ; dòng nhớ hỏng thì coi như chưa nhớ."""
import copy
import json
from unittest import mock

from kiemthu.ban0129.test_t129h1_bannhin import kieu
from kiemthu.ban0129.test_t129h2_doctep import BANG, CT, NenDoc
from kiemthu.ban0129.test_t129h3_chepso import COT, SHOP, TD, NenChep, khoi
from maychu.hethong import bocuc, doctep
from maychu.hethong.mohinh import apcach, bannhin, docchu, tukiem

TEN = [s["ten"] for s in SHOP]


def dung_nho(tl: dict) -> dict:
    """Cách đọc đã nhớ (dấu số, thứ tự ngày) do `xemso._Xem.tu_biet` trả lời để hiện trên màn (QĐ935); bài này gọi thẳng lớp dưới nên trả lời thay."""
    return {i[4:] if i.startswith("nho:") and apcach.doc_o(i[4:]) else i: x for i, x in tl.items()}


class KiemBoCuc(NenChep):
    """Bảng B04 thay bằng danh sách trong bộ nhớ."""

    def setUp(self):
        super().setUp()
        self.kho = []
        self.enterContext(mock.patch.object(bocuc, "_doc", side_effect=lambda _: [(i, b["tieu_de"], b["anhxa"]) for i, b in reversed(self.kho)]))

    def ghi(self, i, bang, ct, bi=None, tl=None, phai=None):
        """Người nạp xác nhận tệp: lập bản ghi, thêm vào kho nếu chưa có dòng y hệt."""
        cu = next(({"anhxa": b["anhxa"]} for k, b in self.kho if k == i), None)
        ban = json.loads(json.dumps(bocuc.lap(bang, ct, bi, tl, TEN, None, phai, cu), ensure_ascii=False))
        self.assertTrue(ban["anhxa"]["dung_lai"], ban["anhxa"])
        if ban not in [b for _, b in self.kho]:
            self.kho.append((f"K{len(self.kho) + 1}", ban))
        return ban

    def dau(self, *trang, tl=None, cot=None, k=None, kieu_=None):
        """Tệp đầu tiên: AI đọc, người nạp trả lời `tl` (theo mã câu), xác nhận."""
        bang = self.bang(*trang, **({"kieu": kieu_} if kieu_ else {}))
        them = k or khoi()
        self.chep(bang, them | ({"cot": cot} if cot else {}))
        tra = self.tra_het(bang, self.ct, self.bi, {}, tl or {})
        self.ghi(None, bang, self.ct, self.bi, tra)

    def tra_het(self, bang, ct, bi, san, tl, phai=None):
        tra = dict(san)
        for _ in range(6):
            kq = tukiem.kiem_so(apcach.ap(bang, ct, bi, tra, TEN, None, phai), SHOP, (), tra, "2026-12-22")
            moi = {q["id"]: {"chon": tl[q["ma"]]} for q in kq["cau"] if q["ma"] in tl and q["id"] not in tra}
            if not moi:
                break
            tra |= moi
        self.kq = kq
        return tra

    def sau(self, *trang, tl=None, **k):
        """Tệp sau: tìm bố cục; None = AI đọc lại. Có `tl` thì trả lời rồi xác nhận. → [(mã câu, lựa chọn)]"""
        bang = self.bang(*trang, **k)
        x = bocuc.tim(bang, TEN, None)
        if x is None:
            return None
        self.x = x = x | {"tra_loi": dung_nho(x["tra_loi"])}
        kq = tukiem.kiem_so(apcach.ap(bang, x["ct"], None, x["tra_loi"], TEN, None, x["phai_hoi"]), SHOP, (), x["tra_loi"], "2026-12-22")
        self.kq = kq
        ra = [(q["ma"], q["chon"]) for q in kq["cau"]]
        if tl is not None:
            tra = self.tra_het(bang, x["ct"], None, x["tra_loi"], tl, x["phai_hoi"])
            self.assertEqual(self.kq["cau"], [])
            self.ghi(x["khuon_id"], bang, x["ct"], None, tra, x["phai_hoi"])
        return ra

    def gt(self, f="gmv"):
        return [str(d["gt"][f][0]) for k in self.kq["khoi"] for d in k["dong"]]

    @staticmethod
    def t(*hang, td=TD, tren=()):
        return ("T", [*tren, td, *hang])

    A = ["15/11/2026", "Shop A", 500, 4]

    def test_cung_bo_cuc(self):
        self.dau(self.t(self.A))
        ds = [[f"{13 + i}/12/2026", "Shop B", 100 + i, 2] for i in range(8)]
        self.assertEqual(self.sau(self.t(*ds), tl={}), [])
        self.assertEqual((self.gt(), len(self.kho), self.x["khac"]), ([str(100 + i) for i in range(8)], 1, 0), "không thêm dòng trùng")

    def test_doi_loai_tien_roi_doi_lai(self):
        """Tiêu đề đổi RM sang ₫: chỉ hỏi loại tiền; quay về RM: không hỏi gì, dùng đúng bố cục đầu."""
        self.dau(self.t(self.A))
        dong = self.t(["15/12/2026", "Shop A", 500_000, 4], td=["Ngày", "Shop", "GMV (₫)", "Số đơn"])
        self.assertEqual(self.sau(dong, tl={"CH3": "VND"}), [("CH3", ["MYR", "VND", "USD"])])
        self.assertEqual(len(self.kho), 2)
        self.assertEqual((self.sau(self.t(self.A), tl={}), self.x["khuon_id"], len(self.kho)), ([], "K1", 2))
        self.assertEqual((self.sau(dong), self.x["khuon_id"], self.x["khac"]), ([("CH3", ["MYR", "VND", "USD"])], "K2", 0), "khác loại tiền của shop thì lần nào cũng hỏi (QĐ50)")

    def test_loai_tien_trong_o_trong_dinh_dang(self):
        td = ["Ngày", "Shop", "GMV", "Số đơn"]
        self.dau(self.t(["15/11/2026", "Shop A", "RM 500", 4], td=td))
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", "RM 50", 4], td=td)), [])
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", "500000 ₫", 4], td=td)), [("CH3", ["MYR", "VND", "USD"])])
        self.kho.clear()
        k = kieu("[$RM]#,##0", "#,##0 [$₫]")
        self.dau(self.t(["15/11/2026", "Shop A", (500, 1), 4], td=td), kieu_=k)
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", (50, 1), 4], td=td), kieu=k), [])
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", (500000, 2), 4], td=td), kieu=k), [("CH3", ["MYR", "VND", "USD"])])
        self.assertEqual([q[0] for q in self.sau(self.t(["15/12/2026", "Shop A", 500, 4], td=td))], ["CH3"], "không còn ghi loại tiền ở đâu thì hỏi")

    def test_khong_ghi_loai_tien_thi_lan_nao_cung_hoi(self):
        td = ["Ngày", "Shop", "GMV", "Số đơn"]
        self.dau(self.t(self.A, td=td), tl={"CH3": "MYR"})
        self.assertEqual([q[0] for q in self.sau(self.t(self.A, td=td))], ["CH3"])

    def test_doi_thu_tu_ngay_thang(self):
        self.dau(self.t(self.A))
        self.assertEqual(self.sau(self.t(["12/15/2026", "Shop A", 7, 1], ["12/03/2026", "Shop A", 8, 1]), tl={"CH5": "md"}), [("CH5", ["md"])])
        self.assertEqual(self.gt("ngay"), ["2026-12-15", "2026-12-03"])
        self.assertEqual((self.sau(self.t(["12/16/2026", "Shop A", 7, 1]), tl={}), self.x["khuon_id"], len(self.kho)), ([], "K2", 2))
        self.assertEqual([q[0] for q in self.sau(self.t(["05/12/2026", "Shop A", 7, 1]))], ["CH5"], "tệp mơ hồ, trước nay chưa ai trả lời thì hỏi")

    def test_nho_thu_tu_ngay_da_tra_loi(self):
        self.dau(self.t(["05/11/2026", "Shop A", 7, 1]), tl={"CH5": "dm"})
        self.assertEqual((self.sau(self.t(["05/12/2026", "Shop A", 7, 1]), tl={}), self.gt("ngay")), ([], ["2026-12-05"]))
        self.assertEqual(self.sau(self.t(["20/12/2026", "Shop A", 7, 1]), tl={}), [])
        self.assertEqual((self.sau(self.t(["05/12/2026", "Shop A", 7, 1])), len(self.kho)), ([], 1), "tệp rõ nghĩa ở giữa không làm mất câu đã trả lời")
        self.assertEqual(self.sau(self.t(["12/20/2026", "Shop A", 7, 1])), [("CH5", ["md"])])

    def test_doi_dau_so(self):
        self.dau(self.t(["15/11/2026", "Shop A", "1.250,5", 4]))
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", "1.250,75", 4])), [])
        self.assertEqual(self.sau(self.t(["15/12/2026", "Shop A", "1,250.75", 4]), tl={"CH4": "phay"}), [("CH4", ["phay"])])
        self.assertEqual((self.gt(), len(self.kho)), (["1250.75"], 2))
        self.kho.clear()
        self.dau(self.t(["15/11/2026", "Shop A", "1.250", 4]), tl={"CH4": "cham"})
        self.assertEqual((self.sau(self.t(["15/12/2026", "Shop A", "3.500", 4])), self.gt()), ([], ["3500"]))

    def test_nam_khong_nho(self):
        """Câu trả lời riêng của tệp (năm) không lưu."""
        td = ["Ngày", "Shop", "GMV (RM)", "Số đơn"]
        self.dau(self.t(["15/11", "Shop A", 7, 1], td=td), tl={"CH5": 2026})
        self.assertNotIn("2026", json.dumps(self.kho))
        self.assertEqual([q[0] for q in self.sau(self.t(["15/01", "Shop A", 7, 1], td=td))], ["CH5"])

    def test_don_vi_co_ghi(self):
        """Tệp ghi "nghìn": trả lời 01 lần; mất chữ đó, đổi thành triệu thì hỏi lại (CX-439)."""
        tren = [["ĐVT: nghìn đồng"], [None]]
        td = ["Ngày", "Shop", "GMV (₫)", "Số đơn"]
        h = ["15/11/2026", "Shop A", 500, 4]
        k = khoi(dau=4, td=3)
        self.dau(self.t(h, td=td, tren=tren), tl={"CH14": 1000, "CH3": "VND"}, k=k)
        self.assertEqual((self.sau(self.t(h, td=td, tren=tren), tl={"CH3": "VND"}), self.gt(), len(self.kho)), ([("CH3", ["MYR", "VND", "USD"])], ["500000"], 1))
        self.assertIn(("CH14", [1, 1000]), self.sau(self.t(h, td=td, tren=[[None], [None]]), tl={"CH14": 1000, "CH3": "VND"}))
        self.assertEqual((self.gt(), len(self.kho)), (["500000"], 2))
        self.assertIn(("CH14", [1, 1_000_000]), self.sau(self.t(h, td=td, tren=[["ĐVT: triệu đồng"], [None]])))
        self.assertIn(("CH14", [1, 1000]), self.sau(self.t(h, td=td, tren=[[None], [None]])), "tệp không ghi đơn vị thì tệp nào cũng hỏi (QĐ35)")
        self.assertEqual((self.x["khuon_id"], self.gt()), ("K2", []))

    def test_don_vi_khong_ghi(self):
        """Tiền trên 01 đơn quá nhỏ, trả lời "theo nghìn": tệp sau cùng bố cục luôn phải hỏi, dù số nhỏ hay không; không tự nhân, không tự bỏ nhân."""
        self.dau(self.t(["15/11/2026", "Shop A", 1.5, 40]), tl={"CH14": 1000})
        for h in (["15/12/2026", "Shop A", 2.5, 40], ["15/12/2026", "Shop A", 0.0025, 40], ["15/12/2026", "Shop A", 2500, 40], ["15/12/2026", "Shop A", 2500, 0], ["15/12/2026", "Shop A", 2500, None]):
            with self.subTest(h):
                self.assertIn(("CH14", [1, 1000, 1_000_000]), self.sau(self.t(h)))

    def test_khac_tieu_de_kieu_o_thi_doc_lai(self):
        self.dau(self.t(self.A))
        ca = {"đổi chỗ cột": self.t(["15/12/2026", "Shop A", 4, 50], td=["Ngày", "Shop", "Số đơn", "GMV (RM)"]), "thêm cột": self.t([*self.A, 9], td=[*TD, "Hủy"]),
              "bớt cột": self.t(self.A[:3], td=TD[:3]), "đổi tên": self.t(self.A, td=["Ngày", "Shop", "Thực nhận (RM)", "Số đơn"]),
              "số đơn ghi theo nghìn": self.t(self.A, td=["Ngày", "Shop", "GMV (RM)", "Số đơn (nghìn)"]), "thành phần trăm": self.t(self.A, td=["Ngày", "Shop", "GMV (%)", "Số đơn"]),
              "số thành chữ": self.t(["15/12/2026", "Shop A", "500", 4])}
        for ten, b in ca.items():
            with self.subTest(ten):
                self.assertIsNone(self.sau(b))
        self.assertIsNone(self.sau(self.t(self.A), ("Trang mới", [["Ngày", "Chi"], ["15/12/2026", 9]])), "trang mới có số")
        self.assertIsNone(self.sau(self.t(self.A, ["Ghi chú: số này đã trừ thuế"])), "chữ lạ")
        self.assertIsNotNone(self.sau(self.t(["15/12/2026", "Shop A", None, 4])), "cột trống không phải là khác kiểu ô")

    def test_hai_cot_chi_khac_loai_tien_doi_cho(self):
        td = ["Ngày", "Shop", "GMV (RM)", "GMV (₫)"]
        cot = [*COT[:3], {"cot": "D", "truong": "giatri_huy", "kieu": "tien"}]
        self.dau(self.t(["15/11/2026", "Shop A", 50, 0], td=td), cot=cot, tl={"CH3": "MYR"})
        self.assertIsNone(self.sau(self.t(["15/12/2026", "Shop A", 0, 50], td=["Ngày", "Shop", "GMV (₫)", "GMV (RM)"])))

    def test_hai_cot_chi_khac_con_so_doi_cho(self):
        """"GMV 2025" không dùng, "GMV 2026" là doanh thu: đổi chỗ 02 cột thì AI đọc lại; sang năm mới, vẫn đúng thứ tự, thì dùng lại."""
        td = ["Ngày", "Shop", "GMV 2025 (RM)", "GMV 2026 (RM)"]
        cot = [*COT[:2], {"cot": "C", "truong": "khong_dung", "kieu": "so"}, COT[2] | {"cot": "D"}]
        self.dau(self.t(["15/11/2026", "Shop A", 90, 200], td=td), cot=cot)
        self.assertEqual((self.sau(self.t(["15/12/2026", "Shop A", 91, 201], td=td)), self.gt()), ([], ["201"]))
        self.assertEqual((self.sau(self.t(["15/11/2026", "Shop A", 92, 202], td=[*td[:2], "GMV 2026 (RM)", "GMV 2027 (RM)"])), self.gt()), ([], ["202"]))
        self.assertIsNone(self.sau(self.t(["15/12/2026", "Shop A", 200, 90], td=[*td[:2], td[3], td[2]])))
        self.assertIsNone(self.sau(self.t(["15/12/2026", "Shop A", 200, 90], td=[*td[:2], "GMV 2026 (₫)", "GMV 2025 (RM)"])))

    def test_bang_ngang_vat_qua_thang(self):
        """Mỗi ngày 01 cột: tệp sau vắt từ tháng 11 sang tháng 12 vẫn là bố cục cũ."""
        k = khoi(cot=[COT[1] | {"cot": "A"}], nhom_lap={"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay"}],
                                                         "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}, tien_ma={"ma": "MYR", "o": "A1"})
        self.dau(self.t(["Shop A", 50, 60], td=["Shop (RM)", "28/11/2026", "29/11/2026"]), k=k)
        self.assertEqual((self.sau(self.t(["Shop A", 70, 80], td=["Shop (RM)", "30/11/2026", "01/12/2026"])), self.gt(), self.gt("ngay")),
                         ([], ["70", "80"], ["2026-11-30", "2026-12-01"]))

    # ---- số ngày không phải là bố cục (QĐ931)
    @staticmethod
    def ngang(ngay, sau=("Tổng",), truoc=()):
        """Bảng ngang: mỗi ngày 02 cột GMV, Đơn; `sau` = các cột đứng sau, cột đầu là tổng GMV. Số ngày thứ i: 10 + i, đơn i + 1."""
        td1 = ["Shop (RM)", *[x for n in ngay for x in (n, None)], *sau]
        td2 = [None, *["GMV", "Đơn"] * len(ngay), *[None] * len(sau)]
        so = [x for i in range(len(ngay)) for x in (10 + i, i + 1)]
        return ("T", [*truoc, td1, td2, ["Shop A", *so, *([sum(so[::2])] if sau else []), *[7] * (len(sau) - 1)]])

    def kngang(self, n, sau=("khong_dung",), h=1):
        c = docchu.chu_cot
        return khoi(dau=h + 2) | {"hang_tieu_de": [h, h + 1], "cot": [COT[1] | {"cot": "A"}, *[{"cot": c(2 * n + 1 + i), "truong": f, "kieu": "tien"} for i, f in enumerate(sau)]],
                                  "nhom_lap": {"cot_dau": "B", "cot_cuoi": c(2 * n), "buoc": 2, "tieu_de": [{"truong": "ngay", "hang": h, "kieu": "ngay"}],
                                               "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]},
                                  "quan_he": [{"ket": c(2 * n + 1), "phep": "tong", "tu": [c(1 + 2 * i) for i in range(n)]}] if sau else [], "tien_ma": {"ma": "MYR", "o": f"A{h}"}}

    NGAY = staticmethod(lambda n, thang=11, mau="{0:02d}/{1}/2026": [mau.format(i + (1 if n > 12 else 13), thang) for i in range(n)])          # có ngày sau 12 thì thứ tự ngày, tháng đã rõ

    def dung(self, tep, n, thang="12"):
        self.assertEqual((self.sau(tep, tl={}), self.gt(), self.gt("so_don"), self.gt("ngay")),
                         ([], [str(10 + i) for i in range(n)], [str(i + 1) for i in range(n)], [f"2026-{thang}-{i + (1 if n > 12 else 13):02d}" for i in range(n)]))

    def test_ngang_khac_so_ngay(self):
        """Tháng 30, 31, 28 ngày: 0 lượt AI, không hỏi lại loại tiền, đúng số, cột tổng đứng sau vẫn không lấy; không thêm dòng nhớ mới."""
        self.dau(self.ngang(self.NGAY(30)), k=self.kngang(30))
        for n in (31, 28, 30, 2):
            with self.subTest(n):
                self.dung(self.ngang(self.NGAY(n, 10)), n, "10")
                self.assertEqual({d["tien_ma"] for k in self.kq["khoi"] for d in k["dong"]}, {"MYR"})
        self.assertEqual(len(self.kho), 1, "cùng bố cục thì không thêm dòng")

    def test_ngang_cot_tong_van_duoc_so(self):
        """Quan hệ "cột tổng = cộng các ngày" theo đúng số ngày của tệp sau: tổng sai thì vẫn báo."""
        self.dau(self.ngang(self.NGAY(4)), k=self.kngang(4))
        ten, h = self.ngang(self.NGAY(5, 12))
        self.assertEqual(self.sau((ten, h)), [])
        h[-1][-1] += 1
        self.assertNotEqual(self.sau((ten, h)), [])

    def test_ngang_nho_nghia_cot_dung_sau(self):
        """Câu đã trả lời cho cột đứng sau các ngày: theo đúng cột đó ở tệp dài ngắn khác; AI phải đọc lại cũng không hỏi lại."""
        sau, tl = ("Tổng", "Tiền khác"), {"CH2": "khong_dung"}
        k2 = lambda n: self.kngang(n, ("khong_dung", "?"))
        self.dau(self.ngang(self.NGAY(4), sau), k=k2(4), tl=tl)
        self.assertEqual([m["khoa"] for m in self.kho[0][1]["anhxa"]["nho"] if m["ma"] == "CH2"], ["E"])
        for n in (6, 3):
            with self.subTest(n):
                self.dung(self.ngang(self.NGAY(n, 12), sau), n)
        bang = self.bang(self.ngang(self.NGAY(5, 12), sau))
        self.chep(bang, k2(5))
        tra, phai = bocuc.nho_lai(bang, self.ct, self.bi, TEN, None, None)
        self.assertEqual({q["ma"] for q in apcach.ap(bang, self.ct, self.bi, tra, TEN, None, phai)["cau"]}, set())

    def test_ngang_don_vi(self):
        """Tệp ngang không ghi đơn vị, đã trả lời "Nghìn": tệp dài ngắn khác vẫn hỏi 01 câu như bảng dọc, có sẵn lựa chọn đó (QĐ35)."""
        def tep(n, thang=11):
            ten, h = self.ngang(self.NGAY(n, thang), ())
            h[-1][1:] = [x for i in range(n) for x in (1.5 + i, 40 * (i + 1))]
            return ten, h
        self.dau(tep(4), k=self.kngang(4, ()), tl={"CH14": 1000})
        for n in (6, 3):
            with self.subTest(n):
                (ma, chon), = self.sau(tep(n, 12))
                self.assertEqual(ma, "CH14")
                self.assertIn(1000, chon)

    def test_ngang_gop_don_vi_tung_ngay(self):
        """Đơn vị trả lời ở từng cột ngày: mọi ngày có số như nhau thì nhớ 01 đơn vị; khác nhau, hoặc có ngày chưa trả lời, thì không nhớ mà tệp sau phải hỏi (QĐ990)."""
        g = bocuc.neo.Ngang(1, 2, 3)          # B..G: 03 ngày, mỗi ngày GMV, Đơn
        kq = {"dau": {"1": {"cot": {c: {"kieu": "so"} for c in "BDF"}}}}
        for ds, nho, hoi in (({"B": 1000, "D": 1000, "F": 1000}, {"B": 1000}, {}), ({"B": 1000, "D": 1, "F": 1000}, {}, {(1, "B"): 1000}), ({"B": 1000}, {}, {(1, "B"): 1000}),
                             ({"B": 1, "D": 1, "F": 1, "H": 1000}, {"B": 1, "D": 1000}, {})):
            with self.subTest(ds):
                x = bocuc._GopNgay(kq, {1: g})
                self.assertEqual((x.gop(1, ds), x.hoi), (nho, hoi))

    def test_ngang_dang_ngay(self):
        """Ô ngày kèm thứ: tháng sau lệch thứ vẫn là bố cục cũ."""
        thu = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
        ng = lambda n, lech, thang: [f"{thu[(i + lech) % 7]} {i + 13:02d}/{thang}/2026" for i in range(n)]
        self.dau(self.ngang(ng(5, 0, 11)), k=self.kngang(5))
        self.dung(self.ngang(ng(8, 3, 12)), 8)

    def test_ngang_khac_that_thi_doc_lai(self):
        """Thêm cột, đổi tên cột, đổi thứ tự, cột tháng, ngày lặp lại, đơn vị đổi: không áp cách đọc cũ."""
        self.dau(self.ngang(self.NGAY(4)), k=self.kngang(4))
        n5 = self.NGAY(5, 12)

        def sua(f, **k):
            ten, h = self.ngang(n5, **k)
            f(h)
            return ten, h
        doi = lambda h: h[1].__setitem__(slice(1, 11), ["Đơn", "GMV"] * 5)
        ca = {"thêm cột sau": self.ngang(n5, ("Tổng", "Quảng cáo")), "bỏ cột tổng": self.ngang(n5, ()), "đổi tên cột sau": self.ngang(n5, ("Giá trị hoàn",)),
              "đổi chỗ GMV, đơn": sua(doi), "01 nhóm đổi tên": sua(lambda h: h[1].__setitem__(5, "Hoàn")), "nhóm cuối thiếu tên cột": sua(lambda h: h[1].__setitem__(9, None)),
              "cột sau là tháng": self.ngang(n5, ("Tháng 12/2026",)), "ngày lặp lại": self.ngang([*n5, *n5]), "đổi tên cột đầu": sua(lambda h: h[0].__setitem__(0, "Kênh")),
              "đổi loại ô ngày": self.ngang([f"Tuần {i}" for i in range(1, 6)])}
        for ten, tep in ca.items():
            with self.subTest(ten):
                self.assertIsNone(self.sau(tep))
        with self.subTest("tiêu đề ghi thêm đơn vị nghìn"):
            x = self.sau(sua(lambda h: h[1].__setitem__(slice(1, 11), ["GMV (nghìn)", "Đơn"] * 5)))
            self.assertTrue(x is None or "CH14" in [m for m, _ in x], x)

    def test_ngang_shop_la_cot_thi_van_doc_lai(self):
        """Cột lặp là shop: thêm shop là thêm cột có nghĩa mới, AI đọc lại."""
        k = lambda n: khoi(cot=[COT[0]], tien_ma={"ma": "MYR", "o": "A1"}, nhom_lap={"cot_dau": "B", "cot_cuoi": docchu.chu_cot(n), "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}],
                                                                                      "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]})
        self.dau(self.t(["15/11/2026", 50], td=["Ngày (RM)", "Shop A"]), k=k(1))
        self.assertIsNone(self.sau(self.t(["15/12/2026", 50, 60], td=["Ngày (RM)", "Shop A", "Shop B"])))

    # ---- 02 bảng xếp chồng
    def chong(self, a, b, giua=(), dau=(["Báo cáo", "RM"],), thang=12):
        """Bảng Shop A `a` ngày, bảng Shop B `b` ngày; `giua` = hàng chen thêm trên tên Shop B."""
        ra = [*dau, [None], ["Shop: Shop A"], ["Ngày", "GMV"], *[[f"{i + 13:02d}/{thang}/2026", 10 + i] for i in range(a)], [None], *giua, ["Shop: Shop B"], ["Ngày", "GMV"],
              *[[f"{i + 13:02d}/{thang}/2026", 50 + i] for i in range(b)]]
        return ("T", ra)

    def dau_chong(self, a, b):
        bang = self.bang(self.chong(a, b, thang=11))
        k = lambda h, n: khoi(cot=[COT[0], {"cot": "B", "truong": "gmv", "kieu": "tien"}], dau=h + 1) | {
            "hang_tieu_de": [h], "hang_cuoi": h + n, "co_dinh_o": [{"truong": "shop", "o": f"A{h - 1}", "kieu": "chu", "bo_dau_chu": "Shop"}], "tien_ma": {"ma": "MYR", "o": "B1"}}
        self.chep(bang, k(4, a), k(4 + a + 3, b))
        self.ghi(None, bang, self.ct, self.bi, self.tra_het(bang, self.ct, self.bi, {}, {}))

    def test_chong_khac_so_hang(self):
        """Bảng trên dài ngắn khác nhau: bảng dưới vẫn đúng tên shop, loại tiền lấy ở đầu trang."""
        self.dau_chong(4, 4)
        for a, b in ((3, 3), (7, 5), (4, 2), (2, 9)):
            with self.subTest((a, b)):
                self.assertEqual((self.sau(self.chong(a, b)), self.gt()), ([], [str(10 + i) for i in range(a)] + [str(50 + i) for i in range(b)]))
                self.assertEqual([(d["tien_ma"]) for k in self.kq["khoi"] for d in k["dong"]], ["MYR"] * (a + b))
                self.assertEqual([len(k["dong"]) for k in self.kq["khoi"]], [a, b])

    def test_chong_khac_that_thi_doc_lai(self):
        """Chen thêm chữ giữa 02 bảng, đổi chỗ ô ở đầu trang, thêm bảng thứ ba: không áp cách đọc cũ."""
        self.dau_chong(4, 4)
        ten, ba = self.chong(3, 3)
        ca = {"chữ lạ giữa 02 bảng": self.chong(3, 3, giua=(["Đơn vị: nghìn đồng"],)), "loại tiền đứng ô khác": self.chong(3, 3, dau=(["Báo cáo", None, "RM"],)),
              "thêm bảng thứ ba": (ten, [*ba, [None], ["Shop: Shop A"], ["Ngày", "GMV"], ["09/12/2026", 5]]), "thiếu dòng tên shop": (ten, [h for h in ba if h != ["Shop: Shop B"]])}
        for x, tep in ca.items():
            with self.subTest(x):
                self.assertIsNone(self.sau(tep))

    def test_cot_trung_ten_khong_ten_hai_tang(self):
        """CX-433: 02 cột cùng tên, cột không tên, tiêu đề 02 hàng: đúng thứ tự thì dùng lại, đổi thứ tự thì AI đọc lại."""
        cot = [*COT[:3], {"cot": "D", "truong": "giatri_huy", "kieu": "tien"}]
        self.dau(self.t(["15/11/2026", "Shop A", 50, 3], td=["Ngày", "Shop", "Tiền (RM)", "Tiền (RM)"]), cot=cot)
        self.assertEqual((self.sau(self.t(["15/12/2026", "Shop A", 60, 4], td=["Ngày", "Shop", "Tiền (RM)", "Tiền (RM)"])), self.gt(), self.gt("giatri_huy")), ([], ["60"], ["4"]))
        self.kho.clear()
        self.dau(self.t(self.A, td=["Ngày", "Shop", "GMV (RM)", None]))
        self.assertEqual((self.sau(self.t(["15/12/2026", "Shop A", 60, 4], td=["Ngày", "Shop", "GMV (RM)", None])), self.gt("so_don")), ([], ["4"]))
        self.assertIsNone(self.sau(self.t(["15/12/2026", "Shop A", 4, 60], td=["Ngày", "Shop", None, "GMV (RM)"])))
        self.kho.clear()
        k = khoi(dau=3) | {"hang_tieu_de": [1, 2]}
        td = lambda *x: [[None, None, *x], ["Ngày", "Shop", "Số", "Số"]]
        bang = lambda tren, h: ("T", [*td(*tren), h])
        self.dau(bang(("GMV (RM)", "Đơn"), self.A), k=k)
        self.assertEqual((self.sau(bang(("GMV (RM)", "Đơn"), ["15/12/2026", "Shop A", 60, 4])), self.gt()), ([], ["60"]))
        self.assertIsNone(self.sau(bang(("Đơn", "GMV (RM)"), ["15/12/2026", "Shop A", 4, 60])))

    def test_nho_nghia_cua_cot_trung_ten(self):
        """02 cột cùng khai là GMV: đã trả lời cột sau là số gì thì tệp sau không hỏi; dùng cột sau, bỏ cột đầu cũng nhớ."""
        cot = [*COT[:3], {"cot": "D", "truong": "gmv", "kieu": "tien"}]
        td = ["Ngày", "Shop", "Hủy (RM)", "Hủy (RM)"]
        for lua, gmv, huy in ((["giatri_huy"], "60", ["4"]), (["gmv", "khong_dung"], "4", None)):
            with self.subTest(lua):
                self.kho.clear()
                bang = self.bang(self.t(["15/11/2026", "Shop A", 50, 3], td=td))
                self.chep(bang, khoi() | {"cot": cot})
                tra = {}
                for x in lua:
                    self.tra_het(bang, self.ct, self.bi, tra, {})
                    q, = [q for q in self.kq["cau"] if q["ma"] == "CH2"]
                    tra[q["id"]] = {"chon": x}
                self.ghi(None, bang, self.ct, self.bi, tra)
                self.assertEqual((self.sau(self.t(["15/12/2026", "Shop A", 60, 4], td=td)), self.gt()), ([], [gmv]))
                self.assertEqual("giatri_huy" in self.kq["khoi"][0]["dong"][0]["gt"] and self.gt("giatri_huy") or None, huy)

    def test_tep_lon(self):
        """20.000 hàng: tìm bố cục và chép số trong vài giây."""
        import time
        self.dau(self.t(self.A))
        ds = [[f"{13 + i % 15}/12/2026", f"Shop {'AB'[i % 2]}", 100 + i, 2] for i in range(20_000)]
        bang = self.bang(self.t(*ds))
        t0 = time.perf_counter()
        self.assertEqual(bocuc.tim(bang, TEN, None)["khac"], 0)
        self.assertLess(time.perf_counter() - t0, 20)

    def test_cot_ghi_chu_canh_bang(self):
        """Cột ghi chú bị bỏ: chữ mỗi tệp mỗi khác vẫn dùng lại được, không lưu chữ đó; cột đó thành cột số thì đọc lại."""
        k = khoi(cot_dau="A", cot_cuoi="D")
        td = [*TD, "Ghi chú"]
        bang = self.bang(self.t([*self.A, "Lan gọi khách"], [*self.A[:1], "Shop B", 9, 1, "Hoa nghỉ"], td=td))
        self.chep(bang, k, vung_bo=[{"sheet": "T", "vung": "E1:E3", "ly_do": "ghi chú"}])
        self.ghi(None, bang, self.ct, self.bi)
        s = json.dumps(self.kho, ensure_ascii=False).casefold()
        for chu in ("lan gọi", "hoa nghỉ", "shop a", "15/11"):
            self.assertNotIn(chu, s)
        self.assertEqual(self.sau(self.t(*[[f"{d}/12/2026", "Shop A", 5, 1, f"việc {d}"] for d in range(1, 20)], td=td)), [])
        self.assertEqual(len(self.gt()), 19)
        self.assertIsNone(self.sau(self.t([*self.A, 77], td=[*TD, "Quảng cáo"])))

    def test_khong_luu_chu_vung_bo(self):
        ds = [["Người lập: Trần Thị Mẫu"], ["Mật khẩu: Hoa88"], TD, self.A]
        bang = self.bang(("T", ds))
        self.chep(bang, khoi(dau=4, td=3), vung_bo=[{"sheet": "T", "vung": "A1:D2", "ly_do": "ghi chú"}])
        self.ghi(None, bang, self.ct, self.bi)
        s = json.dumps(self.kho, ensure_ascii=False)
        self.assertFalse([x for x in ("Mẫu", "Hoa88", "mẫu", "hoa88", "[mã che") if x in s])
        self.assertEqual(self.sau(("T", ds)), [])

    def test_ai_doc_lai_thi_phan_cu_khong_hoi_lai(self):
        """CX-434: tệp có thêm bảng mới nên AI đọc lại; bảng cũ không hỏi lại câu đã trả lời, bảng mới vẫn hỏi."""
        cu, moi = self.t(["05/11/2026", "Shop A", 7, 1]), ("M", [["Ngày", "Shop", "Hủy (RM)"], ["05/11/2026", "Shop B", 3]])
        self.dau(cu, tl={"CH5": "dm"})
        self.assertIsNone(self.sau(cu, moi))
        bang = self.bang(cu, moi)
        self.chep(bang, khoi("M") | {"cot": [*COT[:2], {"cot": "C", "truong": "giatri_huy", "kieu": "tien"}]}, khoi())
        tl, _ = bocuc.nho_lai(bang, self.ct, self.bi, TEN, None, None)
        kq = apcach.ap(bang, self.ct, self.bi, dung_nho(tl), TEN)
        self.assertEqual([(q["ma"], q["trang"]) for q in kq["cau"]], [("CH5", "M")])

    def test_tep_dai_ai_chi_xem_phan_dau(self):
        """AI ghi hàng cuối là hàng cuối nó thấy: bản lưu vẫn lấy tới hết bảng."""
        bang = self.bang(self.t(*[[f"{d}/11/2026", "Shop A", d, 1] for d in range(1, 21)]))
        self.chep(bang, khoi(hang_cuoi=6))
        ban = bocuc.lap(bang, self.ct, self.bi, {}, TEN, {"T": 6})
        self.assertTrue(ban["anhxa"]["dung_lai"], ban["anhxa"])
        self.kho.append(("K1", json.loads(json.dumps(ban))))
        self.assertEqual((self.sau(self.t(*[[f"{d}/12/2026", "Shop A", d, 1] for d in range(10, 20)])), len(self.gt())), ([], 10))


class KiemDuongDoc(NenDoc):
    """Đi đúng đường của phần mềm: nạp, bấm Đọc, xác nhận, B04 thật."""

    def xac_nhan(self, khuon_id, than=BANG):
        kq = json.loads(self.g02()[-1][4])
        p = self.dl / "xn.csv"
        p.write_bytes(than)
        bang = docchu.doc_bang(p, day_du=True, moi_hang=True)
        cu = bocuc.lay(kq["khuon_id"], self.dl) if kq.get("khuon_id") else None
        ban = bocuc.lap(bang, kq["cach_tach"], bannhin.ban_nhin(bang)["bi_danh"], kq.get("tra_loi"), TEN, None, kq.get("phai_hoi"), cu)
        bocuc.luu(ban, khuon_id, "chiso_shop_ngay", "so_quanly", "ng1", self.dl)
        return ban

    THANG12 = "Ngày,Gian hàng,GMV (RM),Đơn\n17/12/2026,Shop B,70,2\n18/12/2026,Shop A,30,1\n19/12/2026,Shop A,20,1\nTổng,,120,4\n".encode()

    def test_tep_sau_khong_goi_ai(self):
        self.doc(self.lo_moi(), CT)
        self.xac_nhan("k1")
        kq = self.doc(self.lo_moi(self.THANG12, "t12.csv"), CT)
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["luot"], kq["so_dong"], kq["duoc_ghi"], len(self.goi)), ("xem", "da_hieu", 0, 3, True, 0))
        luu = json.loads(self.g02()[-1][4])
        self.assertEqual((luu["khuon_id"], luu["bocuc_doi"], luu["cach_tach"]["khoi"][0]["hang_dau"]), ("k1", 0, 2))
        r, = self.sql("Hotho", "SELECT ma, phienban, loai_dulieu, nguon, trangthai, nguoi_duyet, duyet_luc IS NOT NULL, hieuluc_tu IS NOT NULL, hieuluc_den FROM khuon")
        self.assertEqual(r, ("k1", 1, "chiso_shop_ngay", "so_quanly", "daduyet", "ng1", 1, 1, None))
        self.assertEqual(self.tep_tam(), [])

    def test_khac_bo_cuc_thi_goi_ai(self):
        self.doc(self.lo_moi(), CT)
        self.xac_nhan("k1")
        kq = self.doc(self.lo_moi(self.THANG12.replace("Đơn".encode(), "Lượt".encode()), "t12.csv"), CT)
        self.assertEqual((kq["luot"], len(self.goi), "khuon_id" in json.loads(self.g02()[-1][4])), (1, 1, False))

    def test_hai_nguoi_cung_xac_nhan(self):
        """CX-431: 02 dòng giống hệt nhau, hoặc 01 dòng; lần sau không hỏi lại."""
        self.doc(self.lo_moi(), CT)
        ban = self.xac_nhan("k1")
        self.assertEqual(bocuc.giong(ban, self.dl), "k1")
        self.xac_nhan("k2")
        self.xac_nhan("k2")
        self.assertEqual(self.sql("Hotho", "SELECT count(*) FROM khuon"), [(2,)])
        self.assertEqual(self.doc(self.lo_moi(self.THANG12, "t12.csv"), CT)["trangthai"], "xem")
        self.assertEqual(self.goi, [])

    def test_tat_bo_cuc(self):
        """CX-432: tắt rồi thì tệp mới do AI đọc; bản ghi cũ vẫn lấy ra được để đọc lại lô cũ."""
        self.doc(self.lo_moi(), CT)
        self.xac_nhan("k1")
        self.assertEqual((bocuc.bo("k1", self.dl), bocuc.bo("k1", self.dl), bocuc.bo("la", self.dl)), (True, False, False))
        self.doc(self.lo_moi(self.THANG12, "t12.csv"), CT)
        self.assertEqual((len(self.goi), bocuc.lay("k1", self.dl)["dang_dung"]), (1, False))

    def test_dong_nho_hong(self):
        """CX-436: JSON hỏng, khóa lạ, kiểu lạ, thiếu mục: coi như chưa nhớ, AI đọc, không lỗi."""
        self.doc(self.lo_moi(), CT)
        ax = json.loads(json.dumps(self.xac_nhan("k1")["anhxa"]))
        hong = ['{"dung_lai":', "", None, "[]", "7", "[" * 100_000, json.dumps(ax | {"moi": 1}), json.dumps(ax | {"mau": {}}), json.dumps(ax | {"dau_hieu": 5}), json.dumps(ax | {"nho": [{}]}),
                json.dumps(ax | {"mau": ax["mau"] | {"ban": 99}}), json.dumps(ax | {"dau_hieu": {}, "mau": ax["mau"] | {"khoi": [{}]}})]
        lech = copy.deepcopy(ax)
        lech["mau"]["khoi"][0]["ct"]["khuon_dich"] = "la"
        for i, s in enumerate([*hong, json.dumps(lech)]):
            with self.subTest((s or "")[:40]):
                self.sql_ghi("UPDATE khuon SET anhxa_json = ?", s)
                kq = self.doc(self.lo_moi(self.THANG12 + b"\n" * (i + 1), f"t{i}.csv"), CT)
                self.assertEqual((kq["trangthai"], len(self.goi), kq["so_dong"]), ("xem", 1, 3))

    def sql_ghi(self, lenh, *ts):
        from maychu.hethong import congnap
        congnap._giao_dich("Hotho", self.dl, lambda c: c.execute(lenh, ts))
