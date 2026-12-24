"""Bài kiểm 0.12.9 T129-H3, H4 – máy chép số từ ô thật theo cách tách, tự kiểm, nhớ bố cục (QĐ903, QĐ905, QĐ35, QĐ50).

Tệp giả dựng ngay trong bài (tên giả, số giả), 0 mạng, 0 AI. Chốt: không sót hàng, không lệch ô, không đoán khi 01 ô có 02 cách đọc; phép không đủ dữ
liệu để chạy thì ghi là chưa so; bản nhớ bố cục không có số hàng, không có chữ của hàng dữ liệu."""
import copy
import json
import time
import unittest
from decimal import Decimal as D
from unittest import mock

from kiemthu.ban0129.test_t129h1_bannhin import Nen, kieu
from maychu.hethong.mohinh import apcach, bannhin, cachtach, docchu, neo, tukiem

COT = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
       {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "D", "truong": "so_don", "kieu": "so"}]
TD = ["Ngày", "Shop", "GMV (RM)", "Số đơn"]
SHOP = [{"ma": "S1", "ten": "Shop A", "tien": "MYR", "congty": "ct"}, {"ma": "S2", "ten": "Shop B", "tien": "MYR", "congty": "ct"}]


def khoi(trang="T", dau=2, td=1, **them) -> dict:
    return {"ten": "chính", "sheet": trang, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [td], "hang_dau": dau, "cot": copy.deepcopy(COT), **them}


def o_ref(ds: list, tu=1) -> dict:
    return {f"{docchu.chu_cot(c)}{r}": x for r, h in enumerate(ds, tu) for c, x in enumerate(h) if x is not None}


class NenChep(Nen):
    HOI_MOT_NGAY = False        # tệp thử phần lớn chỉ có 01 ngày; câu "ngày này là ngày, tuần hay tháng" có bài riêng ở test_t129c1_ky

    def setUp(self):
        super().setUp()
        if not self.HOI_MOT_NGAY:
            p = mock.patch.object(tukiem._Kiem, "_ky_le", return_value=False)
            p.start()
            self.addCleanup(p.stop)

    def bang(self, *trang, **k):
        p = self.tep(*[(t, o_ref(ds)) for t, ds in trang], **k)
        kq = docchu.doc_bang(p, day_du=True, moi_hang=True)
        self.assertIsNone(kq["loi"])
        return kq

    def chep(self, bang, *ds_khoi, tl=None, shop=SHOP, so_cu=(), **ct):
        nh = bannhin.ban_nhin(bang)
        ra, loi, _ = cachtach.kiem({"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "khoi": list(ds_khoi), **ct}, bang, nh["bi_danh"])
        self.assertEqual(loi, [])
        self.ct, self.bi = ra, nh["bi_danh"]
        return tukiem.kiem_so(apcach.ap(bang, ra, self.bi, tl, [s["ten"] for s in shop]), shop, so_cu, tl, "2026-12-22")

    @staticmethod
    def dong(kq, *f):
        return [(d["hang"], *(str(d["gt"][x][0]) if x in d["gt"] else None for x in f)) for k in kq["khoi"] for d in k["dong"]]

    @staticmethod
    def cau(kq):
        return [(q["ma"], q["hang"]) for q in kq["cau"]]


class KiemChepDung(NenChep):
    def test_o_chi_hien_thang_khong_thanh_ngay_01(self):
        """QĐ35: gõ "11/2026" thì Excel lưu 01/11/2026 và chỉ hiện tháng: là số cả tháng, không được dồn vào ngày 01. Ô có hiện ngày thì đọc như cũ."""
        k = kieu("mmm-yy", "mm/yyyy", 17, "dd/mm/yyyy", "yyyy-mm-dd hh:mm", "d-mmm")
        for i, gt in enumerate(("2026-11", "2026-11", "2026-11", "2026-11-01", "2026-11-01", "2026-11-01"), 1):
            with self.subTest(i):
                p = self.tep(("T", {"A1": "Ngày", "B1": "Shop", "C1": "GMV (RM)", "D1": "Số đơn", "A2": (46327, i), "B2": "Shop A", "C2": 55000, "D2": 300}), kieu=k)
                bang = docchu.doc_bang(p, day_du=True, moi_hang=True)
                self.assertEqual(dict(bang["sheet"][0]["hang"])[2][0][:2], (gt, "ngay"))
                kq = self.chep(bang, khoi())
                self.assertEqual((self.dong(kq, "ngay"), bool(kq["cau"])), ([(2, gt)], False))
        p = self.tep(("T", {"A1": "Ngày", "A2": (46341, 1)}), kieu=k)
        self.assertEqual(dict(docchu.doc_bang(p, day_du=True, moi_hang=True)["sheet"][0]["hang"])[2][0][0], "2026-11-15", "ô lưu ngày 15 thì vẫn là ngày")

    def test_lay_tu_o_that_theo_so_hang_that(self):
        """Hàng trống ở giữa không làm lệch số hàng, không làm dừng bảng; số lấy đủ chữ số, không theo số hiện đã làm tròn."""
        b = {"A1": "Ngày", "B1": "Shop", "C1": "GMV (RM)", "D1": "Số đơn", "A2": "15/12/2026", "B2": "Shop A", "C2": (1250.37, 1), "D2": 3,
             "A6": "16/12/2026", "B6": "Shop B", "C6": (99.99, 1), "D6": 2}
        bang = docchu.doc_bang(self.tep(("T", b), kieu=kieu("#,##0")), day_du=True, moi_hang=True)
        kq = self.chep(bang, khoi())
        self.assertEqual(self.dong(kq, "ngay", "shop", "gmv", "so_don"), [(2, "2026-12-15", "Shop A", "1250.37", "3"), (6, "2026-12-16", "Shop B", "99.99", "2")])
        self.assertTrue(kq["ghi_duoc"], kq["cau"])

    def test_dau_so_xet_ca_cot(self):
        ca = {("4,7", "12,35"): ["4.7", "12.35"], ("1.250", "1.250.000"): ["1250", "1250000"], ("1,250.5", "300"): ["1250.5", "300"], ("1.250", "300"): None}
        for chu, ra in ca.items():
            with self.subTest(chu):
                kq = self.chep(self.bang(("T", [TD, ["15/12/2026", "Shop A", chu[0], 1], ["16/12/2026", "Shop A", chu[1], 1]])), khoi())
                if ra is None:
                    self.assertEqual((self.cau(kq)[0][0], kq["ghi_duoc"]), ("CH4", False), "01 ô có 02 cách đọc thì hỏi")
                else:
                    self.assertEqual([x[1] for x in self.dong(kq, "gmv")], ra)

    def test_ngay_dao_duoc_thi_hoi(self):
        """AI khai dạng ngày cũng không đủ khi cả cột đảo ngày, tháng được."""
        b = self.bang(("T", [TD, ["05/11/2026", "Shop A", 5, 1], ["06/11/2026", "Shop A", 6, 1]]))
        kq = self.chep(b, khoi())
        self.assertEqual(self.cau(kq), [("CH5", [2, 3])])
        kq = self.chep(b, khoi(), tl={kq["cau"][0]["id"]: {"chon": "dm"}})
        self.assertEqual([x[1] for x in self.dong(kq, "ngay")], ["2026-11-05", "2026-11-06"])

    def test_thieu_nam_thi_hoi(self):
        kq = self.chep(self.bang(("T", [TD, ["15/12", "Shop A", 5, 1]])), khoi())
        self.assertEqual((self.cau(kq), kq["ghi_duoc"]), ([("CH5", [2])], False))

    def test_don_vi_chi_nhan_tien(self):
        td = ["Ngày", "Shop", "GMV (nghìn RM)", "Số đơn"]
        b = self.bang(("T", [td, ["15/12/2026", "Shop A", 1.25, 3]]))
        k = khoi()
        k["cot"][2] |= {"he_so": 1000, "he_so_o": "C1"}
        kq = self.chep(b, k)
        if kq["cau"]:
            self.assertEqual([q["ma"] for q in kq["cau"]], ["CH14"])
            kq = self.chep(b, k, tl={kq["cau"][0]["id"]: {"chon": 1000}})
        (_, gmv, don), = self.dong(kq, "gmv", "so_don")
        self.assertEqual((D(gmv), don), (D(1250), "3"))

    def test_hang_tong_nam_ngay_duoi_bang(self):
        """AI cho bảng dừng ngay trên hàng tổng mà vẫn khai hàng đó là hàng tổng: số khớp thì nhận, dù bị khai bỏ ở chỗ khác; không khớp thì hỏi."""
        h = [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", "Shop A", 6, 2]]
        dk = {"cot": "A", "phep": "bang", "gia_tri": ["Tổng"]}
        for tong, them, cau in ((["Tổng", None, 11, 3], {}, []), (["Tổng", None, 12, 3], {}, [("CH7", [4])]), (["Tổng", "Shop A", 11, 3], {}, [("CH7", [4])]),
                                (["Tổng", None, 11, 3], {"vung_bo": [{"sheet": "T", "vung": "A4:D4", "ly_do": "tổng"}]}, [])):
            for bo in ([], [dk]):
                with self.subTest(tong=tong, them=them, bo=bo):
                    kq = self.chep(self.bang(("T", [*h, tong])), khoi(hang_cuoi=3, hang_tong=[dk | {"pham_vi": "toan_khoi"}], **({"bo_hang": bo} if bo else {})), **them)
                    self.assertEqual((self.cau(kq), [x[0] for x in self.dong(kq)]), (cau, [2, 3]))
                    if not cau:
                        self.assertFalse(tukiem.ly_do_sua(kq), "không gọi AI thêm lượt")

    def test_bang_ngang_nhom_cuoi_thieu_cot(self):
        """02 shop nằm ngang, mỗi shop 02 cột; nhóm sau thiếu số đơn thì không lấy số của nhóm khác."""
        b = self.bang(("T", [[None, "Shop A", None, "Shop B", None], ["Ngày", "GMV (RM)", "Số đơn", "GMV (RM)", "Số đơn"],
                             ["15/12/2026", 10, 1, 20, 2], ["16/12/2026", 11, 3, 21, None]]), sau=['<mergeCells count="2"><mergeCell ref="B1:C1"/><mergeCell ref="D1:E1"/></mergeCells>'])
        k = khoi(dau=3, td=2, cot=[COT[0]], nhom_lap={"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}],
                                                    "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]})
        kq = self.chep(b, k)
        self.assertEqual(sorted(self.dong(kq, "shop", "gmv", "so_don"))[:3], [(3, "Shop A", "10", "1"), (3, "Shop B", "20", "2"), (4, "Shop A", "11", "3")])
        x = [d for d in kq["khoi"][0]["dong"] if d["hang"] == 4 and d["gt"]["shop"][0] == "Shop B"]
        self.assertTrue(not x or x[0]["gt"].get("so_don", (None,))[0] is None)


class KiemKhongSot(NenChep):
    def test_so_ngoai_khoi_thi_hoi(self):
        """AI dừng sớm, hoặc bỏ hàng có số bằng điều kiện, vùng bỏ: hàng đó vào câu hỏi, không mất im lặng."""
        ds = [TD, ["15/12/2026", "Shop A", 5, 1], [None], ["16/12/2026", "Khách lẻ", 6, 1]]
        ca = {"dừng ở hàng trống": (khoi(hang_cuoi=2), {}), "vùng bỏ": (khoi(hang_cuoi=2), {"vung_bo": [{"sheet": "T", "vung": "A4:D4", "ly_do": "ghi chú"}]}),
              "điều kiện bỏ": (khoi(bo_hang=[{"cot": "B", "phep": "bang", "gia_tri": ["Khách lẻ"]}]), {})}
        for ten, (k, ct) in ca.items():
            with self.subTest(ten):
                kq = self.chep(self.bang(("T", ds)), k, **ct)
                self.assertEqual((self.cau(kq), kq["ghi_duoc"]), ([("CH7", [4])], False))
                self.assertTrue(any("hàng 4" in x for _, x in tukiem.ly_do_sua(kq)))

    def test_dieu_kien_bo_trung_ten_shop_thi_van_giu(self):
        """AI ghi điều kiện bỏ hàng trúng đúng tên 01 shop đang khai: hàng của shop đó vẫn là số liệu."""
        b = self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", "Shop B", 6, 1]]))
        kq = self.chep(b, khoi(bo_hang=[{"cot": "B", "phep": "bang", "gia_tri": ["Shop B"]}]))
        self.assertEqual((self.dong(kq, "gmv"), kq["cau"]), ([(2, "5"), (3, "6")], []))

    def test_shop_ten_co_chu_tong(self):
        shop = [*SHOP, {"ma": "S3", "ten": "Tổng Kho Sen", "tien": "MYR", "congty": "ct"}]
        b = self.bang(("T", [TD, ["15/12/2026", "Tổng Kho Sen", 5, 1], ["16/12/2026", "Shop A", 6, 1], ["Tổng", None, 11, 2]]))
        kq = self.chep(b, khoi(hang_tong=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]), shop=shop)
        self.assertEqual([x[1] for x in self.dong(kq, "shop")], ["Tổng Kho Sen", "Shop A"])
        self.assertEqual((kq["cau"], [q["ma"] for q in kq["bao"] if q["ma"].startswith("K5")]), ([], []))

    def test_bang_co_ngay_bi_bo_thi_hoi(self):
        """Bảng có ngày, có số mà AI xếp vào vùng bỏ, dù tiêu đề khác hẳn bảng đang lấy: hỏi, mỗi trang 01 câu."""
        a = [TD, ["15/12/2026", "Shop A", 5, 1]]
        k = [["Date", "Store", "Revenue RM", "Orders"], ["12/16/2026", "Shop B", 8, 2], ["12/17/2026", "Shop B", 9, 2], ["Ghi chú", "liên hệ kho số 5"]]
        b = self.bang(("T", a), ("Khác", k))
        for ten, ds, ct in (("vùng bỏ", (khoi(),), {"vung_bo": [{"sheet": "Khác", "vung": "A1:D4", "ly_do": "bảng phụ"}]}),
                            ("khối bỏ qua", (khoi(), {"ten": "phụ", "sheet": "Khác", "khuon_dich": "bo_qua", "hang_dau": 1}), {})):
            with self.subTest(ten):
                kq = self.chep(b, *ds, **ct)
                self.assertEqual([(q["ma"], q["trang"], q["hang"]) for q in kq["cau"]], [("CH7", "Khác", [2, 3])])
                self.assertFalse(kq["ghi_duoc"])
                self.assertTrue(self.chep(b, *ds, tl={kq["cau"][0]["id"]: {"chon": "bo"}}, **ct)["ghi_duoc"])

    def test_so_bi_bo_luon_co_bao(self):
        """Bảng ngang (ngày và số chung cột) bị bỏ thì hỏi; số khác bị bỏ thì chỉ báo trang nào, bao nhiêu ô, vẫn ghi được."""
        a = [TD, ["15/12/2026", "Shop A", 5, 1]]
        for ten, k, hoi, so in (("bảng ngang", [["GMV", "15/12/2026", "16/12/2026"], ["Shop B", 900, 800]], [("CH7", "Khác", [2])], 2),
                                ("số rời", [["Kho", "Sức chứa"], ["Kho 1", 40], ["Kho 2", 60]], [], 2), ("không có số", [["Ghi chú"], ["Gọi lại"]], [], 0)):
            with self.subTest(ten):
                kq = self.chep(self.bang(("T", a), ("Khác", k)), khoi(), vung_bo=[{"sheet": "Khác", "vung": f"A1:{docchu.chu_cot(len(k[0]) - 1)}{len(k)}", "ly_do": "phụ"}])
                self.assertEqual([(q["ma"], q["trang"], q["hang"]) for q in kq["cau"]], hoi)
                self.assertEqual([(q["trang"], q["so"]) for q in kq["bao"] if q["ma"] == "so-khong-dung"], [("Khác", [str(so)])] if so else [])
                self.assertEqual(kq["ghi_duoc"], not hoi)

    def test_hang_bi_bo_trung_so_hang_tren(self):
        """Hàng có ngày, hoặc có shop, mà số chỉ bằng đúng 01 hàng khác: không đủ để coi là hàng tổng."""
        for ten, h in (("trống shop", ["16/12/2026", None, 6, 1]), ("trống ngày", [None, "Shop A", 6, 1])):
            with self.subTest(ten):
                b = self.bang(("T", [TD, ["16/12/2026", "Shop A", 6, 1], h, ["17/12/2026", "Shop A", 7, 3]]))
                kq = self.chep(b, khoi(bo_hang=[{"cot": "B" if h[0] else "A", "phep": "trong"}]))
                self.assertEqual((self.cau(kq), kq["ghi_duoc"]), ([("CH7", [3])], False))

    def test_nhieu_hang_bi_bo_van_nhanh(self):
        ds = [TD, *([f"{1 + i % 28:02d}/12/2026", "Shop A" if i % 2 else f"Kho {i}", i + 1, 1] for i in range(4_000))]
        b = self.bang(("T", ds))
        t0 = time.perf_counter()
        kq = self.chep(b, khoi(bo_hang=[{"cot": "B", "phep": "bat_dau", "gia_tri": ["Kho"]}]))
        self.assertLess(time.perf_counter() - t0, 12)
        self.assertEqual(sum(q["so_dong"] for q in kq["cau"] if q["ma"] == "CH7"), 2_000)

    def test_hang_tong_lech_thi_bao(self):
        b = self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", "Shop A", 6, 1], ["Tổng", None, 12, 2]]))
        kq = self.chep(b, khoi(hang_tong=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]))
        q, = [q for q in kq["bao"] if q["ma"] == "K5"]
        self.assertEqual((q["cot"], q["so"], q["hang"]), (["C"], ["12", "11"], [4]))
        self.assertEqual(tukiem.cham_loi(kq), 1)

    def test_bang_chi_tiet_va_bang_gop(self):
        """QĐ926: cùng shop, cùng ngày ở 02 trang: hỏi lấy theo bảng nào, chưa trả lời thì không ghi dòng nào của cặp đó."""
        a = [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", "Shop A", 6, 1]]
        kq = self.chep(self.bang(("T", a), ("Gộp", [TD, ["15/12/2026", "Shop A", 7, 1]])), khoi(), khoi("Gộp"))
        self.assertEqual(self.dong(kq, "gmv"), [(3, "6")])
        q, = kq["cau"]
        self.assertEqual((q["ma"], q["chon"][:2], [b["trang"] for b in q["bang"]], kq["ghi_duoc"]), ("CH16", ["p1", "p2"], [["T"], ["Gộp"]], False))

    def test_tep_tren_5000_hang(self):
        ds = [TD, *([f"{1 + i % 28:02d}/{1 + i // 28 % 12:02d}/{2000 + i // 336}", "Shop A", 1, 1] for i in range(5_001))]
        kq = self.chep(self.bang(("T", ds)), khoi())
        self.assertEqual((sum(len(k["dong"]) for k in kq["khoi"]), kq["chua_doc"], kq["ghi_duoc"]), (5_001, [], True))


    def test_ten_giong_hang_tong_thi_khong_mat_dong(self):
        """Hàng đủ ngày, đủ tên shop mà bị điều kiện bỏ hàng hoặc điều kiện hàng tổng loại: chỉ là hàng tổng khi số bằng đúng tổng máy cộng; còn lại phải hỏi."""
        ds = [TD, ["15/12/2026", "Shop A", 5, 1], ["15/12/2026", "Công ty Lan", 7, 2], ["16/12/2026", "Tổng kho Mai", 9, 3], ["16/12/2026", "Shop A", 6, 1]]
        dk = {"cot": "B", "phep": "bat_dau", "gia_tri": ["Tổng", "Cộng"]}
        for ten, k in (("bỏ hàng", {"bo_hang": [dk]}), ("hàng tổng", {"hang_tong": [dk | {"pham_vi": "toan_khoi"}]})):
            for cuoi in ([], [["Tổng", None, 27, 7]]):
                with self.subTest(ten, cuoi=bool(cuoi)):
                    b = self.bang(("T", ds + cuoi))
                    kq = self.chep(b, khoi(**k))
                    q = next((q for q in kq["cau"] if q["ma"] == "CH7"), {"hang": []})
                    self.assertLessEqual({3, 4}, set(q["hang"]), "dòng có số bị bỏ mà không hỏi")
                    self.assertFalse(kq["ghi_duoc"])
                    kq = self.chep(b, khoi(**k), tl={q["id"]: {"chon": "ghi"}})
                    self.assertEqual([(q["ma"], q["hang"]) for q in kq["cau"] if q["hang"] != [6]], [("CH8", [3]), ("CH8", [4])])
        b = self.bang(("T", [*ds[:2], ["16/12/2026", "Shop A", 6, 1], ["Tổng", None, 11, 2]]))
        kq = self.chep(b, khoi(bo_hang=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"]}]))
        self.assertEqual((kq["cau"], len(self.dong(kq, "gmv"))), ([], 2), "số bằng đúng tổng máy cộng thì là hàng tổng, không hỏi")


class KiemDonVi(NenChep):
    """AI không khai hệ số mà số trong tệp có thể là nghìn: phải hỏi, trả lời xong mới nhân (QĐ35)."""
    VND = [s | {"tien": "VND"} for s in SHOP]

    def mot(self, td, so, tl=None, truoc=(), shop=VND, don=5, n=3):
        ds = [*truoc, [*TD[:2], td, TD[3]], *([f"{15 + i}/12/2026", "Shop A", so, don] for i in range(n))]
        k = khoi(dau=len(truoc) + 2, td=len(truoc) + 1)
        k["tien_ma"] = {"ma": shop[0]["tien"], "o": f"C{len(truoc) + 1}"}
        b = self.bang(("T", ds))
        kq = self.chep(b, k, shop=shop)
        ch = [q for q in kq["cau"] if q["ma"] == "CH14"]
        return kq, ch, lambda x: self.chep(b, k, shop=shop, tl={ch[0]["id"]: {"chon": x}})

    def test_tieu_de_ghi_nghin(self):
        for td in ("GMV (000 VND)", "GMV (000đ)", "GMV (ng.đ)", "GMV (ngđ)", "GMV '000 VND", "GMV (nghìn đồng)", "GMV (1.000đ)"):
            with self.subTest(td):
                kq, ch, lai = self.mot(td, 1250)
                self.assertEqual((len(ch), kq["ghi_duoc"], ch and ch[0]["chon"]), (1, False, [1, 1000]))
                self.assertEqual([x[1] for x in self.dong(lai(1000), "gmv")], ["1250000"] * 3)
                kq = lai(1)
                self.assertEqual(([x[1] for x in self.dong(kq, "gmv")], kq["cau"]), (["1250"] * 3, []), "đã trả lời thì không hỏi lại bằng phép khác")

    def test_gmv_chia_so_don_qua_nho(self):
        kq, ch, lai = self.mot("GMV (VND)", 1250)
        self.assertEqual((len(ch), kq["ghi_duoc"]), (1, False), "250 đ một đơn: phải hỏi đơn vị")
        self.assertEqual([x[1] for x in self.dong(lai(1000), "gmv")], ["1250000"] * 3)
        self.assertEqual(lai(1)["cau"], [])
        for td, so, shop, hoi in (("GMV (VND)", 5000, self.VND, 0), ("GMV (RM)", 4, SHOP, 1), ("GMV (RM)", 5, SHOP, 0), ("GMV (VND)", 0, self.VND, 0)):
            with self.subTest(td=td, so=so):
                self.assertEqual(len(self.mot(td, so, shop=shop)[1]), hoi)

    def test_vai_hang_nho_bat_thuong(self):
        b = self.bang(("T", [[*TD[:2], "GMV (VND)", TD[3]], *([f"{10 + i}/12/2026", "Shop A", 900 if i == 2 else 900_000, 5] for i in range(5))]))
        q, = self.chep(b, khoi(), shop=self.VND)["cau"]
        self.assertEqual((q["ma"], q["hang"]), ("CH11", [4]))

    def test_o_don_vi_tren_bang(self):
        for truoc in ([["Đơn vị: nghìn đồng"]], [["ĐVT", "nghìn đồng"]], [["ĐVT:", None, "1.000đ"]], [["Đơn vị tính: xem ghi chú"]]):
            with self.subTest(str(truoc)):
                kq, ch, lai = self.mot("GMV (VND)", 125_000, truoc=truoc)
                self.assertEqual((len(ch), kq["ghi_duoc"]), (1, False))
                self.assertEqual(lai(1)["cau"], [])
                self.assertEqual([x[1] for x in self.dong(lai(1000), "gmv")], ["125000000"] * 3)


class KiemShop(NenChep):
    def test_ten_shop_phai_dung_tung_chu(self):
        for ten, ma in (("Shop A", None), ("  Shop   A ", None), ("shop a", "CH8"), ("Shop A1", "CH8"), ("Shop", "CH8")):
            with self.subTest(ten):
                kq = self.chep(self.bang(("T", [TD, ["15/12/2026", ten, 5, 1]])), khoi())
                self.assertEqual([q["ma"] for q in kq["cau"]], [ma] if ma else [])
        kq = self.chep(self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1]])), khoi(), shop=[SHOP[0], SHOP[1] | {"ten": "Shop A"}])
        self.assertEqual([(q["ma"], q["ly"]) for q in kq["cau"]], [("CH8", "trung_ten")])

    def test_o_shop_trong_thi_hoi(self):
        b = self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", None, 6, 1]]))
        kq = self.chep(b, khoi())
        self.assertEqual((self.cau(kq), self.dong(kq, "shop")), ([("CH6", [3])], [(2, "Shop A")]))

    def test_chu_da_doi_ten_van_khop_o_that(self):
        """AI chỉ thấy bí danh của chữ kèm số; máy so với chữ thật trong ô."""
        b = self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1], ["MaLa77", None, None, None], ["16/12/2026", "Shop A", 6, 1]]))
        bi = {that: ten for ten, that in bannhin.ban_nhin(b)["bi_danh"].items()}
        self.assertIn("MaLa77", bi)
        kq = self.chep(b, khoi(bo_hang=[{"cot": "A", "phep": "bang", "gia_tri": [bi["MaLa77"]]}]))
        self.assertEqual((self.dong(kq, "gmv"), kq["cau"]), ([(2, "5"), (4, "6")], []))


class KiemTuKiem(NenChep):
    def test_loai_tien(self):
        for td, tien, ma in (("GMV (RM)", "MYR", []), ("GMV", "MYR", ["CH3"]), ("GMV (RM)", "USD", ["CH3"])):
            with self.subTest(td=td, tien=tien):
                kq = self.chep(self.bang(("T", [[*TD[:2], td, TD[3]], ["15/12/2026", "Shop A", 5, 1]])), khoi(), shop=[SHOP[0] | {"tien": tien}])
                self.assertEqual([q["ma"] for q in kq["cau"]], ma)

    def test_gia_tri_khong_the_co(self):
        for dong, ly in ((["15/12/2026", "Shop A", -5, 1], "am"), (["23/12/2026", "Shop A", 5, 1], "sau_homnay"), (["15/12/2026", "Shop A", 5, 1.5], "so_le")):
            with self.subTest(ly):
                q, = self.chep(self.bang(("T", [TD, dong])), khoi())["cau"]
                self.assertEqual((q["ma"], q["ly"], "dung" in q["chon"]), ("CH12", ly, False))

    def test_khong_don_ma_co_tien(self):
        q, = self.chep(self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 0]])), khoi())["cau"]
        self.assertEqual((q["ma"], q["ly"]), ("CH11", "don_0"))

    def test_so_voi_so_cu(self):
        """Lệch từ 03 lần khi từ 10 đơn, 10 lần khi ít đơn; chưa đủ 14 ngày số cũ thì ghi là chưa so, không coi là khớp."""
        for gmv, don, ngay, ma, bao in ((500, 10, 14, [], False), (5_100, 10, 14, ["CH11"], False), (5_100, 10, 13, [], True), (450, 1, 14, [], False), (550, 1, 14, ["CH11"], False)):
            with self.subTest(gmv=gmv, don=don, ngay=ngay):
                kq = self.chep(self.bang(("T", [TD, ["15/12/2026", "Shop A", gmv, don]])), khoi(), so_cu=[{"ma": "S1", "so_ngay": ngay, "aov": 50, "tb": {}}])
                self.assertEqual(([q["ma"] for q in kq["cau"]], any(q["ma"] == "K4-chua-so" for q in kq["bao"])), (ma, bao))

    def test_ly_do_sua_chi_neu_vi_tri(self):
        b = self.bang(("T", [TD, ["15/12/2026", "Shop A", 5, 1], ["16/12/2026", "ChuLa XYZ", 6, 1]]))
        ly = json.dumps(tukiem.ly_do_sua(self.chep(b, khoi(hang_cuoi=2))), ensure_ascii=False)
        self.assertIn("hàng 3", ly)
        self.assertNotIn("ChuLa", ly)


class KiemLoaiQuangCao(NenChep):
    """KT-0129-30 (QĐ35): loại quảng cáo chỉ theo chữ trong tệp; tên cột không nêu loại thì là chưa rõ loại, không theo AI, không hỏi."""

    def qc(self, *td, trang="T", gt=(9, 5)):
        ten = ["qc_gmvmax", "qc_cads"]
        cot = [*COT, *({"cot": "EF"[i], "truong": ten[i], "kieu": "tien"} for i in range(len(td)))]
        return self.chep(self.bang((trang, [[*TD, *td], ["15/12/2026", "Shop A", 100, 4, *gt[:len(td)]]])), khoi(trang) | {"cot": cot})

    def test_theo_ten_cot(self):
        for ten in ("Chi phí QC", "Quảng cáo (RM)", "Ads (RM)", "Chi phí quảng cáo"):
            with self.subTest(ten):
                kq = self.qc(ten)
                self.assertEqual((self.dong(kq, "qc_chung", "qc_gmvmax"), kq["cau"]), ([(2, "9", None)], []))
        for ten, f in (("GMV Max (RM)", "qc_gmvmax"), ("QC GMVMax (RM)", "qc_gmvmax"), ("C Ads (RM)", "qc_cads"), ("Consideration Ads", "qc_cads"), ("QC chính (RM)", "qc_gmvmax"), ("Chi phí quảng cáo phụ", "qc_cads"), ("QC GMV-Max", "qc_gmvmax"), ("QC PHỤ", "qc_cads"), ("Quảng cáo (GMV Max)", "qc_gmvmax"),
                       ("Chi phí C_Ads (RM)", "qc_cads"), ("GMV Max ads spend", "qc_gmvmax"), ("GMV Max cost", "qc_gmvmax"), ("Chi tiêu CAds", "qc_cads"), ("C Ads chi phí", "qc_cads")):
            with self.subTest(ten):
                self.assertEqual(self.dong(self.qc(ten), f), [(2, "9")])
        for ten, trang in (("Tổng QC (RM)", "Shop Max"), ("Quảng cáo (RM)", "GMV Max T12"), ("Tổng quảng cáo (gồm GMV Max)", "T"), ("Total ads (GMV Max)", "T"), ("GMV Max + C Ads", "T"), ("GMV Max / C Ads", "T"), ("Quảng cáo Thiên Phú", "T"), ("Phụ phí quảng cáo", "T"),
                           ("Quảng cáo (đã điều chỉnh)", "T"), ("Quảng cáo chỉnh sửa", "T"), ("Quảng cáo Chính Hãng Store", "T"), ("QC Max Store", "T"), ("Quảng cáo chính (hãng)", "T"), ("Click Ads", "T"),
                           ("Chi phí quảng cáo (gồm GMV Max)", "T"), ("QC cả GMV Max", "T"), ("Chi phí QC (GMV Max + khác)", "T"), ("Quảng cáo ngoài GMV Max", "T"), ("GMV Max và khác", "T")):
            with self.subTest(ten):     # tên trang tính hay mang tên shop; cột tổng không bao giờ là 01 loại
                self.assertEqual(self.dong(self.qc(ten, trang=trang), "qc_chung", "qc_gmvmax"), [(2, "9", None)])

    def test_hai_hang_tieu_de(self):
        """QĐ924: loại chỉ theo ô tên cột sát dữ liệu; hàng tiêu đề phía trên có thể là tên shop, tên nhóm nên không xét."""
        for tren, duoi, f in (("GMV Max", "Chi phí", "qc_chung"), ("Shop Max", "Quảng cáo", "qc_chung"), ("Phụ kiện Hoa", "Quảng cáo", "qc_chung"), ("Quảng cáo gồm GMV Max", "Tổng", "qc_chung"),
                              ("Tổng hợp quảng cáo", "GMV Max", "qc_gmvmax"), ("Tổng hợp quảng cáo", "C Ads", "qc_cads"), ("Tổng hợp quảng cáo", "Chi phí", "qc_chung"), ("GMV Max", "Tổng", "qc_chung"),
                              ("GMV Max", "C Ads", "qc_cads")):
            with self.subTest((tren, duoi)):
                b = self.bang(("T", [[None] * 4 + [tren], [*TD, duoi], ["15/12/2026", "Shop A", 100, 4, 9]]))
                kq = self.chep(b, khoi(dau=3) | {"hang_tieu_de": [1, 2], "cot": [*COT, {"cot": "E", "truong": "qc_gmvmax", "kieu": "tien"}]})
                self.assertEqual((self.dong(kq, f), kq["cau"]), ([(3, "9")], []))

    def test_ca_cot_tong_va_tung_loai(self):
        """Cột tổng khác tổng các loại thì hỏi; bằng thì không."""
        cot = [*COT, *({"cot": c, "truong": f, "kieu": "tien"} for c, f in (("E", "qc_gmvmax"), ("F", "qc_cads"), ("G", "qc_gmvmax")))]
        for tong, hoi in ((14, []), (20, [("CH11", [2])])):
            with self.subTest(tong):
                b = self.bang(("T", [[*TD, "GMV Max", "C Ads", "Tổng quảng cáo"], ["15/12/2026", "Shop A", 100, 4, 9, 5, tong]]))
                kq = self.chep(b, khoi() | {"cot": cot})
                self.assertEqual(self.cau(kq), hoi)
        q, = kq["cau"]
        self.assertEqual((q["ly"], q["chon"]), ("qc_tong", ["lay_cot_tong", "lay_tong_loai"]))
        td = [*TD, "GMV Max", "C Ads", "Tổng quảng cáo (gồm GMV Max)"]      # ngày không có số từng loại thì giữ số chung
        gop = self.chep(self.bang(("T", [td, ["15/12/2026", "Shop A", 100, 4, 9, 5, 14], ["16/12/2026", "Shop A", 100, 4, None, None, 20]])), khoi() | {"cot": cot})
        self.assertEqual((gop["cau"], self.dong(gop, "qc_gmvmax", "qc_cads", "qc_chung")), ([], [(2, "9", "5", None), (3, None, None, "20")]))
        kq = self.chep(b, khoi() | {"cot": cot}, tl={q["id"]: {"chon": "lay_tong_loai"}})
        self.assertEqual((kq["cau"], self.dong(kq, "qc_gmvmax", "qc_cads")), ([], [(2, "9", "5")]))


class KiemNhoBoCuc(NenChep):
    TONG = [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]

    def tep_thang(self, n, dau=0, td=TD):
        ds = [["Báo cáo bán hàng"]] + [[None]] * dau + [td] + [[f"{13 + i}/11/2026", "Shop A" if i % 2 else "Shop B", 5 + i, 1] for i in range(n)]
        return self.bang(("T", [*ds, ["Tổng", None, sum(5 + i for i in range(n)), n]]))

    def nho(self, n=3):
        b = self.tep_thang(n)
        self.chep(b, khoi(dau=3, td=2, hang_cuoi=2 + n + 1, hang_tong=self.TONG))
        mau, ly = neo.luu(b, self.ct, self.bi, [s["ten"] for s in SHOP])
        self.assertIsNotNone(mau, ly)
        self.assertEqual(mau["khoi"][0]["hang_dau"], 1, "tính từ hàng tiêu đề, không phải số hàng trong tệp")
        return mau

    def test_tep_sau_dai_hon_lech_hang_van_du(self):
        mau = json.loads(json.dumps(self.nho()))
        for n, dau in ((3, 0), (15, 0), (9, 2), (1, 1)):
            with self.subTest(n=n, dau=dau):
                b = self.tep_thang(n, dau)
                ct, ly = neo.dung(mau, b)
                self.assertIsNotNone(ct, ly)
                kq = tukiem.kiem_so(apcach.ap(b, ct, {}, None, [s["ten"] for s in SHOP]), SHOP, (), None, "2026-12-22")
                self.assertEqual((sum(len(k["dong"]) for k in kq["khoi"]), kq["cau"]), (n, []))

    def test_ban_nho_khong_co_so_hang_khong_co_chu_du_lieu(self):
        s = json.dumps(self.nho(), ensure_ascii=False).casefold()
        for chu in ("shop a", "shop b", "13/11", "hang_tieu_de", "hang_cuoi", "[mã che"):
            self.assertNotIn(chu, s)

    def test_bo_cuc_khac_thi_khong_dung(self):
        mau = self.nho()
        self.assertIsNotNone(neo.dung(mau, self.tep_thang(3, td=["Ngày", "Shop", "GMV (₫)", "Số đơn"]))[0], "chỉ đổi loại tiền: giữ cách ghép cột, loại tiền hỏi lại sau (H5)")
        for ten, td in (("đổi đơn vị của cột số đơn", ["Ngày", "Shop", "GMV (RM)", "Số đơn (nghìn)"]), ("đổi chỗ cột", ["Ngày", "Shop", "Số đơn", "GMV (RM)"]), ("thiếu cột", ["Ngày", "Shop", "GMV (RM)"])):
            with self.subTest(ten):
                ct, ly = neo.dung(mau, self.tep_thang(3, td=td))
                self.assertIsNone(ct)
                self.assertTrue(ly)
        self.assertIsNone(neo.dung(mau | {"ban": neo.BAN + 1}, self.tep_thang(3))[0], "bản lưu kiểu khác thì không dùng")


if __name__ == "__main__":
    unittest.main()
