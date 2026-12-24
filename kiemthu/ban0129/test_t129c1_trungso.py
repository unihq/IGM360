"""T129-C1: số giống hết số đã có, chỉ khác ngày thì hỏi trước khi ghi (QĐ925, QĐ926, QĐ35).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: chưa trả lời thì 0 số được ghi; chọn "bỏ số lần trước" thì mỗi số chỉ còn 01 lần."""
import json
from unittest import mock

from kiemthu.ban0129.test_t129c1_ghiso import BA, NenGhi
from kiemthu.ban0129.test_t129h2_doctep import NenDoc
from maychu.dulieu import ketnoi
from maychu.hethong import bocuc, congnap, doctep, ghiso
from maychu.hethong.giamsat import thongbao

SO = [(100 + 7 * i, 4 + i % 3) for i in range(10)]           # 10 ngày, tổng GMV 1.315


def so_ngay(tu, n=10, shop="Shop A", thang=12, dau=0):
    return [(f"{thang:02d}-{tu + i:02d}", shop, *SO[dau + i]) for i in range(n)]


class KiemTrungSo(NenGhi):
    def tong(self, f="gmv"):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return sum(c.so for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con and c.truong == f), sorted(c.ngay[5:] for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con and c.truong == f)
        finally:
            cn.close()

    def ch15(self, lo):
        return [q for q in self.xem(lo)["cau"] if q["ma"] == "CH15" and q["traloi"] is None]

    def chuong(self):
        return [(x["chu"], x["phu"], x["di"]) for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "nap_trung"]

    def test_lech_01_ngay_bo_so_lan_truoc(self):
        self.nap_ghi(*so_ngay(2))
        lo = self.nap_doc(*so_ngay(1), ten="b.csv")
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual((q["ma"], q["ly"], q["so_dong"], [c["ma"] for c in q["chon"]], x["trangthai"], x["duoc_ghi"], x["dau_xem"], x["sosanh"]), ("CH15", "kho", 10, ["bo", "thay", "ghi"], "hoi", False, None, None))
        d = q["dulieu"]
        self.assertEqual((d["ca_tep"], d["tep_cu"], d["so_o_sua_tay"], d["doan"]), (True, ["so.csv"], 0, [
            {"shop": "S1", "ten": "Shop A", "tu": "2026-12-01", "den": "2026-12-10", "tu_cu": "2026-12-02", "den_cu": "2026-12-11", "so_dong": 10}]))
        self.assertEqual(d["dong"][0], {"shop": "S1", "ten": "Shop A", "ngay": "2026-12-01", "ngay_cu": "2026-12-02", "gmv": {"tien": "MYR", "so": 10000}, "so_don": {"tien": None, "so": 4}})
        self.assertEqual(self.ghi(lo, 409, dau="x")["loi"], "con_cau_hoi")
        x = self.tra(lo, "CH15::kho", "thay")
        self.assertEqual((self.hoi(x), x["duoc_ghi"], x["sosanh"]["khong_con"], [(t["truoc"], t["sau"]) for t in x["sosanh"]["tong"] if t["cot"] == "gmv"]), ([], True, 1, [(131500, 131500)]))
        self.ghi(lo)
        self.assertEqual(self.tong(), (131500, [f"12-{i:02d}" for i in range(1, 11)]))
        self.assertEqual(self.hoi(self.xem(lo)), [], "đã ghi thì không hỏi lại")

    def test_hai_thang_va_loai_bo_lo_moi(self):
        a = self.nap_ghi(*so_ngay(3, thang=11), *so_ngay(20, 2, thang=11))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.tra(lo, "CH15::kho", "thay")
        self.ghi(lo)
        self.assertEqual(self.tong(), (131500 + 20700, ["11-20", "11-21", *(f"12-{i:02d}" for i in range(3, 13))]))
        self.assertEqual(self.goi_api(lo, "loaibo", {}).json(), {"trangthai": "bo"})
        self.assertEqual(self.tong(), (131500 + 20700, [*(f"11-{i:02d}" for i in range(3, 13)), "11-20", "11-21"]))
        self.assertEqual(self.hoi(self.xem(a)), [])

    def test_doi_y_sau_khi_ghi(self):
        """Đã chọn bỏ số lần trước rồi ghi; mở lại chọn "vẫn ghi" thì số cũ về."""
        self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.tra(lo, "CH15::kho", "thay")
        self.ghi(lo)
        x = self.tra(lo, "CH15::kho", "ghi")
        self.assertEqual((x["nhap"], self.tong()[0]), ("xem", 131500))
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.tong()[0], len(self.tong()[1])), (263000, 20))

    def test_bo_ca_tep(self):
        self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.assertEqual(self.chuong(), [("Số liệu trùng hết với tệp đã nạp, chỉ khác ngày", "b.csv", "04")])
        self.assertEqual([(d["doc"]["trangthai"], d["doc"].get("trung_so")) for d in self.lo()["ds"]][0], ("hoi", True))
        self.xem(lo)
        self.assertEqual(len(self.chuong()), 1, "01 tin mỗi lô")
        self.assertEqual(self.tra(lo, "CH15::kho", "bo")["trangthai"], "bo")
        self.assertEqual((self.tt(lo), self.tong()[0], self.chuong(), len(self.sql("Hotho", "SELECT id FROM filegoc"))), ("loaibo", 131500, [], 2))

    def test_bo_mot_doan(self):
        self.nap_ghi(*so_ngay(3, 6, thang=11))
        lo = self.nap_doc(*so_ngay(3, 6), (15, "Shop A", 999, 9), (16, "Shop B", 5, 1), ten="b.csv")
        q, = self.ch15(lo)
        self.assertEqual((q["dulieu"]["ca_tep"], q["so_dong"]), (False, 6))
        x = self.tra(lo, "CH15::kho", "bo")
        self.assertEqual((x["trangthai"], x["duoc_ghi"], [y["so"] for y in x["bao"] if y["ma"] == "hang_bo"], x["so_dong"], self.chuong()), ("xem", True, [6], 2, []))
        self.assertEqual(self.ghi(lo)["da_ghi"]["so_dong"], 2)
        self.assertEqual(self.tong()[1], [*(f"11-{i:02d}" for i in range(3, 9)), "12-15", "12-16"])

    def test_bo_ca_ngay_da_bi_tep_khac_thay(self):
        """KT-0129-206: tệp A ghi rồi, tệp B ghi số mới vào vài ngày của A; tệp C giống hết A, chỉ khác tháng. Câu nêu đủ mọi hàng, bấm "Bỏ" là bỏ hết: không
        ngày nào của tháng sai lọt vào báo cáo. "Bỏ số lần trước", "Vẫn ghi" ra sổ như trước."""
        n9, n11 = (lambda ds: [f"09-{i:02d}" for i in ds]), (lambda ds: [f"11-{i:02d}" for i in ds])
        for ten, n, de in (("01 ngày", 7, [4]), ("03 ngày", 7, [2, 3, 4]), ("ngày đầu", 7, [1]), ("02 ngày cuối", 7, [6, 7]), ("giữa tệp dài", 10, [6])):
            for chon, con in (("bo", n11(range(1, n + 1))), ("thay", [*n9(range(1, n + 1)), *n11(de)]), ("ghi", [*n9(range(1, n + 1)), *n11(range(1, n + 1))])):
                with self.subTest(ten, chon=chon):
                    self.doCleanups()
                    self.setUp()
                    self.nap_ghi(*so_ngay(1, n, thang=11))
                    self.nap_ghi(*((f"11-{i:02d}", "Shop A", 900 + i, 50) for i in de), ten="b.csv")
                    c = self.nap_doc(*so_ngay(1, n, thang=9), ten="c.csv")
                    q, = self.ch15(c)
                    self.assertEqual((q["so_dong"], sum(d["so_dong"] for d in q["dulieu"]["doan"]), q["dulieu"]["ca_tep"]), (n, n, True))
                    self.assertEqual([d["tu"] for d in q["dulieu"]["doan"]], sorted(d["tu"] for d in q["dulieu"]["doan"]))
                    x = self.tra(c, "CH15::kho", chon)
                    if chon == "bo":
                        self.assertEqual((x["trangthai"], self.tt(c)), ("bo", "loaibo"))
                    else:
                        self.ghi(c)
                        self.assertEqual(self.ch15(c), [], "đã ghi thì không hỏi lại")
                    self.assertEqual(self.tong()[1], con)

    def test_bo_ca_ngay_da_bi_thay_con_ngay_moi_van_ghi(self):
        """Như trên, tệp C có thêm 02 ngày số mới: bấm "Bỏ" thì chỉ 02 ngày đó vào sổ, mở lại, ghi lại không hỏi nữa. Loại bỏ tệp A
        thì các ngày đã bỏ vì trùng tự về đủ (QĐ937)."""
        a = self.nap_ghi(*so_ngay(1, 7, thang=11))
        self.nap_ghi(("11-04", "Shop A", 900, 50), ten="b.csv")
        c = self.nap_doc(*so_ngay(1, 7, thang=9), ("09-20", "Shop A", 555, 9), ("09-21", "Shop A", 666, 8), ten="c.csv")
        q, = self.ch15(c)
        self.assertEqual((q["so_dong"], q["dulieu"]["ca_tep"]), (7, False))
        self.tra(c, "CH15::kho", "bo")
        self.ghi(c)
        dung = ["09-20", "09-21", *(f"11-{i:02d}" for i in range(1, 8))]
        self.assertEqual((self.tong()[1], self.ch15(c)), (dung, []))
        self.ghi(c, ghi_lai=True)
        self.assertEqual((self.tong()[1], self.ch15(c)), (dung, []))
        self.goi_api(a, "loaibo", {})
        self.assertEqual((self.tong()[1], self.ch15(c)), ([*(f"09-{i:02d}" for i in (*range(1, 8), 20, 21)), "11-04"], []))

    def test_nguong_05_hang(self):
        self.nap_ghi(*so_ngay(3, 5, thang=11), *((f"10-{i:02d}", "Shop B", 50, 1) for i in range(1, 8)))
        self.assertEqual(self.ch15(self.nap_doc(*so_ngay(3, 4), ten="b.csv")), [], "04 hàng: không")
        self.assertEqual(len(self.ch15(self.nap_doc(*so_ngay(3, 5), ten="c.csv"))), 1, "05 hàng: hỏi")
        self.assertEqual(self.ch15(self.nap_doc(*((f"12-{i:02d}", "Shop B", 50, 1) for i in range(1, 8)), ten="d.csv")), [], "các hàng y hệt nhau: không")
        self.assertEqual(self.ch15(self.nap_doc(*so_ngay(3, 5, "Shop B"), ten="e.csv")), [], "shop khác: không")
        self.assertEqual(self.ch15(self.nap_doc(*so_ngay(3, 5, thang=11), (15, "Shop A", 7, 1), ten="f.csv")), [], "cùng ngày: là nạp lại")

    def test_sai_mot_o_o_giua(self):
        self.nap_ghi(*so_ngay(3, thang=11))
        ds = so_ngay(3)
        ds[4] = (*ds[4][:3], 99)
        q, = self.ch15(self.nap_doc(*ds, ten="b.csv"))
        self.assertEqual(([(d["tu"], d["so_dong"]) for d in q["dulieu"]["doan"]], q["dulieu"]["ca_tep"]), ([("2026-12-08", 5)], False))
        self.assertEqual(len(self.ch15(self.nap_doc(*(h if i % 5 else (*h[:3], None) for i, h in enumerate(so_ngay(3))), ten="c.csv"))), 0, "ô trống khác số 0, khác số có")

    def test_thay_noi_tiep_03_lo_roi_loai_bo_lo_giua(self):
        """Lô C bỏ số ghi nhầm ngày của lô A, lô B lại bỏ số của C: loại bỏ C thì số của A không được về, vì chính là số đang có ở B."""
        a = self.nap_ghi(*so_ngay(5, 8))
        lo = {}
        for ten, tu in (("c", 7), ("b", 6)):
            lo[ten] = self.nap_doc(*so_ngay(tu, 8), ten=ten + ".csv")
            self.tra(lo[ten], "CH15::kho", "thay")
            self.ghi(lo[ten])
        tong = sum(g for g, _ in SO[:8]) * 100
        self.assertEqual(self.tong(), (tong, [f"12-{i:02d}" for i in range(6, 14)]))
        self.assertEqual(self.goi_api(lo["c"], "loaibo", {}).status_code, 200)
        self.assertEqual(self.tong(), (tong, [f"12-{i:02d}" for i in range(6, 14)]))
        self.tra(a, "CH15::kho", "thay")
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.goi_api(lo["b"], "loaibo", {}).status_code, 200)
        self.assertEqual(self.tong(), (tong, [f"12-{i:02d}" for i in range(5, 13)]))

    def test_bo_lo_dau_khi_lo_khac_da_giu_dung_so_do(self):
        """Lô C bỏ số ghi nhầm ngày của A; lô D cùng số, cùng ngày với C nên giữ các dòng đó: loại bỏ C thì số của A vẫn không về."""
        self.nap_ghi(*so_ngay(3, thang=11))
        c = self.nap_doc(*so_ngay(3), ten="c.csv")
        self.tra(c, "CH15::kho", "thay")
        self.ghi(c)
        d = self.nap_ghi(*so_ngay(3), (20, "Shop B", 5, 1), ten="d.csv")
        self.assertEqual(self.goi_api(c, "loaibo", {}).status_code, 200)
        self.assertEqual(self.tong(), (132000, [f"12-{i:02d}" for i in (*range(3, 13), 20)]))
        self.assertEqual(self.goi_api(d, "loaibo", {}).status_code, 200)
        self.assertEqual(self.tong(), (131500, [f"11-{i:02d}" for i in range(3, 13)]))

    def test_so_cu_sang_lo_khac_thi_hoi_lai(self):
        """Lô B đã chọn bỏ số của C; nay đúng số đó do lô D giữ: ghi lại B phải hỏi lại, không coi là đã trả lời."""
        self.nap_ghi(*so_ngay(8, 8), ten="c.csv")
        b = self.nap_doc(*so_ngay(9, 8), ten="b.csv")
        self.tra(b, "CH15::kho", "thay")
        self.ghi(b)
        d = self.nap_doc(*so_ngay(8, 8), (20, "Shop B", 5, 1), ten="d.csv")
        self.tra(d, "CH15::kho", "thay")
        self.ghi(d)
        q, = self.ch15(b)
        self.tra(b, q["id"], "thay")
        for q in self.xem(b)["cau"]:
            if q["traloi"] is None:
                self.tra(b, q["id"], "bo")
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.tong()[1], [f"12-{i:02d}" for i in range(9, 17)] + ["12-20"])

    def ba_tep(self, dau, hai):
        """Tệp số tháng 10, tệp mới số tháng 12 thêm 01 ngày riêng (trả lời `dau`), tệp số tháng 11 (trả lời `hai`): cùng dãy số → (tệp tháng 10, tệp mới, tệp tháng 11)."""
        a = self.nap_ghi(*so_ngay(3, thang=10), ten="a.csv")
        moi = self.nap_doc(*so_ngay(3), (20, "Shop A", 999, 9), ten="moi.csv")
        self.tra(moi, "CH15::kho", dau)
        self.ghi(moi)
        b = self.nap_doc(*so_ngay(3, thang=11), ten="b.csv")
        self.tra(b, "CH15::kho", hai)
        self.ghi(b)
        return a, moi, b

    def thang(self):
        """Số ngày của dãy số đang tính ở tháng 10, 11, 12."""
        return tuple(sum(n.startswith(t) and n != "12-20" for n in self.tong()[1]) for t in ("10", "11", "12"))

    def test_bo_so_tep_nay_thi_khong_bo_so_tep_khac_da_van_ghi(self):
        """Tệp mới bỏ số tháng 10; tệp tháng 11 nạp sau, người nạp chọn "Vẫn ghi": ghi lại tệp mới thì số tháng 11 còn nguyên (QĐ925)."""
        _, moi, b = self.ba_tep("thay", "ghi")
        self.assertEqual((self.thang(), self.hoi(self.xem(moi))), ((0, 10, 10), []))
        self.ghi(moi, ghi_lai=True)
        self.assertEqual(self.thang(), (0, 10, 10))
        self.assertEqual(self.goi_api(b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.thang(), (0, 0, 10))
        self.assertEqual(self.goi_api(moi, "loaibo", {}).status_code, 200)
        self.assertEqual(self.thang(), (10, 0, 0), "không còn tệp nào bỏ số tháng 10")

    def test_hai_cau_tra_loi_nguoc_nhau(self):
        """02 tệp cũ hỏi ở 02 câu: mỗi câu trả lời chỉ tính cho tệp của câu đó."""
        for dau, hai, mot, kho2, con in (("thay", "thay", "thay", "ghi", (0, 10, 10)), ("thay", "thay", "thay", "bo", (0, 10, 0)), ("bo", "ghi", "ghi", "thay", (10, 0, 10)), ("bo", "ghi", "thay", "ghi", (0, 10, 10)), ("bo", "ghi", "ghi", "bo", (10, 10, 0))):
            with self.subTest((dau, hai, mot, kho2)):
                self.doCleanups()
                self.setUp()
                _, moi, _ = self.ba_tep(dau, hai)
                if mot != dau:
                    self.tra(moi, "CH15::kho", mot)
                self.assertEqual(self.hoi(self.xem(moi)), ["CH15::kho:2"])
                self.tra(moi, "CH15::kho:2", kho2)
                self.ghi(moi, ghi_lai=True)
                self.assertEqual(self.thang(), con)

    def test_hang_ngoai_bang_la_so_lieu_van_ghi(self):
        """Bảng AI khai dừng sớm, các hàng sau người nạp chọn "Là số liệu": ghi được, và vẫn so số giống nhau khác ngày."""
        from maychu.hethong.mohinh import apcach
        ap = apcach.ap
        sua = lambda bang, ct, *a, **k: ap(bang, ct | {"khoi": [ct["khoi"][0] | {"hang_cuoi": 4}]}, *a, **k)
        self.nap_ghi(*so_ngay(3, thang=11))
        with mock.patch.object(apcach, "ap", side_effect=sua), mock.patch.object(bocuc, "lap", side_effect=lambda *a, **k: {"tieu_de": [], "anhxa": {"dung_lai": False, "ly_do": ""}}):
            lo = self.nap_doc(*so_ngay(3), (20, "Shop B", 5, 1), ten="b.csv")
            q, = self.xem(lo)["cau"]
            self.assertEqual((q["ma"], q["ly"]), ("CH7", "ngoai"))
            self.tra(lo, q["id"], "ghi")
            self.tra(lo, "CH15::kho", "bo")
            for q in self.xem(lo)["cau"]:
                if q["traloi"] is None:
                    self.tra(lo, q["id"], "bo")
            self.ghi(lo)
        self.assertEqual(self.tong()[1], [*(f"11-{i:02d}" for i in range(3, 13)), "12-20"])

    def test_giu_so_cu_thi_khong_hoi_bo_ngay_da_khop(self):
        """Chọn giữ số ở ngày cũ (bỏ số tệp này, hoặc ghi cả hai): các ngày cũ đã khớp với số trong tệp, không hỏi "tệp không có ngày này" rồi bỏ mất."""
        self.nap_ghi(*so_ngay(6, 8))
        for chon in ("bo", "ghi"):
            with self.subTest(chon):
                lo = self.nap_doc(*so_ngay(4, 8), (20, "Shop B", 5, 1), ten=f"{chon}.csv")
                x = self.tra(lo, "CH15::kho", chon)
                self.assertEqual([q["id"] for q in x["cau"] if q["traloi"] is None and q["ma"] == "CH13" and q["ly"] == "dong_mat"], [])
        self.nap_ghi((13, "Shop A", 1, 1), ten="c.csv")
        self.assertEqual(len(self.tong()[1]), 8)

    def test_doi_y_khong_thay_nua_thi_so_da_bo_truoc_do_van_bo(self):
        """Lô B thôi bỏ số của C: số của A mà C đã bỏ vẫn do C bỏ, không về."""
        self.nap_ghi(*so_ngay(5, 8))
        for ten, tu in (("c", 7), ("b", 6)):
            lo = self.nap_doc(*so_ngay(tu, 8), ten=ten + ".csv")
            self.tra(lo, "CH15::kho", "thay")
            self.ghi(lo)
        self.tra(lo, "CH15::kho", "ghi")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.tong()[1], [f"12-{i:02d}" for i in range(6, 15)])

    def test_dao_ngay_thang(self):
        self.nap_ghi(*((f"12-{i + 1:02d}", "Shop A", *SO[i]) for i in range(10)))
        q, = self.ch15(self.nap_doc(*((f"{i + 1:02d}-12", "Shop A", *SO[i]) for i in range(10)), ten="b.csv"))
        self.assertEqual(q["so_dong"], 10)

    def test_cot_them_khong_can_tro(self):
        """Tệp sau thêm cột hủy, quảng cáo: chỉ so các cột cả 02 bên cùng có."""
        self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*((*h, 3, 9) for h in so_ngay(3)), cot=(*BA, "giatri_huy", "qc_gmvmax"), ten="b.csv")
        self.tra(lo, "CH15::kho", "thay")
        self.ghi(lo)
        self.assertEqual((self.tong(), self.tong("qc_gmvmax")[0]), ((131500, [f"12-{i:02d}" for i in range(3, 13)]), 9000))

    def test_quang_cao_nap_rieng_khong_mat(self):
        """Bỏ số bán hàng ghi nhầm ngày: quảng cáo của các ngày đó nạp từ tệp khác thì giữ."""
        self.nap_ghi(*so_ngay(3, thang=11))
        self.nap_ghi(*((f"11-{i:02d}", "Shop A", 9) for i in range(3, 13)), cot=("ngay", "shop", "qc_gmvmax"), ten="qc.csv")
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.tra(lo, "CH15::kho", "thay")
        self.ghi(lo)
        self.assertEqual((self.tong()[0], self.tong("qc_gmvmax")[0]), (131500, 9000))

    def test_ghi_moi_thay_trung(self):
        """Lúc xem chưa trùng, tới lúc ghi thì Kho sạch vừa có số giống hết: 0 số được ghi, hỏi lại."""
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        dau = self.xem(lo)["dau_xem"]
        self.nap_ghi(*so_ngay(3, thang=11))
        man = doctep.ket_qua
        with mock.patch.object(doctep, "ket_qua", side_effect=lambda *a, **k: man(*a, **k) | ({"dau_xem": dau, "cau": [], "duoc_ghi": True, "trangthai": "xem"} if not getattr(self, "xong", None) else {})):
            r = self.ghi(lo, 409, dau=dau)
        self.assertEqual((r["loi"], self.tong()[1][0]), ("so_da_doi", "11-03"))
        self.assertEqual((self.ghi(lo, 409, dau=dau)["loi"], len(self.ch15(lo)), len(self.chuong())), ("con_cau_hoi", 1, 1))

    def test_o_sua_tay(self):
        """So theo số trong tệp, không theo số người nạp đã gõ; nêu số ô sửa tay sẽ mất."""
        self.nap_ghi(*so_ngay(3, thang=11))
        (i,), = self.dc("SELECT id FROM chiso_shop WHERE ngay = '2026-11-05' AND ma_chiso = 'gmv'")
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute("UPDATE chiso_shop SET sotien_nguyente = 5 WHERE id = ?", (i,)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES ('d1', 'chiso_shop', ?, 'sotien_nguyente', ?, '{}', 'anh', 1)",
            (i, json.dumps({"nguon": 11400, "truoc": 11400})))))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        q, = self.ch15(lo)
        self.assertEqual((q["so_dong"], q["dulieu"]["so_o_sua_tay"]), (10, 1))

    def test_van_ghi_thi_khong_hoi_nua(self):
        a = self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.tra(lo, "CH15::kho", "ghi")
        self.ghi(lo)
        self.assertEqual((self.tong()[0], [self.hoi(self.xem(x)) for x in (a, lo)], self.chuong()), (263000, [[], []], []))
        self.assertEqual(self.ch15(self.nap_doc(*so_ngay(3), (15, "Shop A", 1, 1), ten="c.csv")), [], "nạp lại đúng ngày: không hỏi")

    def test_thay_thi_chi_so_cu_roi_moi_ngay_da_khop(self):
        """Tệp cũ có cột hủy, quảng cáo; tệp mới lệch 01 ngày và không có 02 cột đó: số cũ nằm sai ngày nên rời hết, không chỉ ở ngày tệp mới không có."""
        a = self.nap_ghi(*((*h, 7, 9) for h in so_ngay(2)), cot=(*BA, "giatri_huy", "qc_gmvmax"))
        lo = self.nap_doc(*so_ngay(1), ten="b.csv")
        x = self.tra(lo, "CH15::kho", "thay")
        self.assertEqual({t["cot"]: (t["truoc"], t["sau"]) for t in x["sosanh"]["tong"] if t["cot"] != "so_don"}, {"gmv": (131500, 131500), "giatri_huy": (7000, 0), "qc_gmvmax": (9000, 0)})
        self.assertEqual(x["sosanh"]["khong_con"], 1)
        self.ghi(lo)
        self.assertEqual((self.tong()[0], self.tong("giatri_huy")[0], self.tong("qc_gmvmax")[0]), (131500, 0, 0))
        x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["con_ghi"], [q["traloi"]["chon"] for q in x["cau"]]), ("da_ghi", False, ["thay"]), "ghi lại không trả số cũ về")
        self.assertEqual(self.goi_api(lo, "loaibo", {}).json()["detail"], {"loi": "con_lo_khac", "tep_chung": ["so.csv"]}, "02 tệp có ngày chung: ghi lại tệp cũ trước")
        self.tra(a, "CH15::kho", "thay")
        self.ghi(a, ghi_lai=True)
        self.assertEqual((self.tong(), self.tong("giatri_huy")[0], self.tong("qc_gmvmax")[0]), ((131500, [f"12-{i:02d}" for i in range(2, 12)]), 7000, 9000))

    def test_con_hang_de_cho_thi_khong_bo_ca_tep(self):
        self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*so_ngay(3), *((f"12-{i}", "Lạ", 5 + i, 1) for i in range(15, 21)), ten="b.csv")
        self.tra(lo, next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH8"), "de_cho")
        q, = self.ch15(lo)
        self.assertFalse(q["dulieu"]["ca_tep"])
        x = self.tra(lo, q["id"], "bo")
        self.assertEqual((self.tt(lo), x["duoc_ghi"], [y["so"] for y in x["bao"] if y["ma"] == "hang_bo"]), ("cho_xuly", False, [10]))

    def test_lo_da_ghi_chon_bo_ca_tep(self):
        """Lô đã ghi: chưa rời báo cáo ở bước trả lời, màn mở hộp loại bỏ lô để người nạp xác nhận."""
        self.nap_ghi(*so_ngay(3, thang=11))
        lo = self.nap_doc(*so_ngay(3), ten="b.csv")
        self.tra(lo, "CH15::kho", "ghi")
        self.ghi(lo)
        x = self.tra(lo, "CH15::kho", "bo")
        self.assertEqual((x["trangthai"], x["nhap"], x.get("mo_loaibo"), self.tt(lo), self.tong()[0]), ("da_ghi", None, True, "xong", 263000))
        self.assertEqual(self.goi_api(lo, "loaibo", {}).json(), {"trangthai": "bo"})
        self.assertEqual(self.tong()[0], 131500)

    def test_ghi_lai_lo_cu_thi_hoi(self):
        """Tệp mới đã thay tệp cũ; ghi lại tệp cũ mà không hỏi thì có ngày bị tính 02 lần."""
        for tu in ((2, 12), (3, 11)):
            with self.subTest(tu):
                self.doCleanups()
                self.setUp()
                a = self.nap_ghi(*so_ngay(tu[0], thang=tu[1]))
                lo = self.nap_doc(*so_ngay(1), ten="b.csv")
                self.tra(lo, "CH15::kho", "thay")
                self.ghi(lo)
                x = self.xem(a)
                self.assertEqual((x["trangthai"], [q["ma"] for q in x["cau"] if q["traloi"] is None], x["duoc_ghi"]), ("da_ghi", ["CH15"], False))
                self.assertEqual((self.ghi(a, 409, dau="x", ghi_lai=True)["loi"], self.tong()[0]), ("con_cau_hoi", 131500))
                self.tra(a, "CH15::kho", "thay")
                self.ghi(a, ghi_lai=True)
                self.assertEqual(self.tong(), (131500, [f"{tu[1]}-{tu[0] + i:02d}" for i in range(10)]))
                self.assertEqual((self.hoi(self.xem(a)), self.xem(a)["con_ghi"]), ([], False))
                q, = self.ch15(lo)
                self.assertEqual(q["dulieu"]["tep_cu"], ["so.csv"])
                truoc = self.sql("Dulieu_Chinh", "SELECT * FROM chiso_shop ORDER BY id"), self.sql("Dulieu_Chinh", "SELECT * FROM dieuchinh ORDER BY id")
                self.assertEqual(self.ghi(lo, 409, dau="x", ghi_lai=True)["loi"], "con_cau_hoi", "lần trả lời sau ở tệp kia trái câu cũ của tệp này: phải hỏi lại (QĐ925, QĐ926)")
                self.assertEqual((self.sql("Dulieu_Chinh", "SELECT * FROM chiso_shop ORDER BY id"), self.sql("Dulieu_Chinh", "SELECT * FROM dieuchinh ORDER BY id")), truoc)
                self.tra(lo, q["id"], "thay")
                self.ghi(lo, ghi_lai=True)
                self.assertEqual(self.tong(), (131500, [f"12-{i:02d}" for i in range(1, 11)]))
                self.assertEqual((self.hoi(self.xem(lo)), self.xem(lo)["con_ghi"]), ([], False), "trả lời 01 lần là xong")

    def test_bo_mot_doan_roi_loai_bo_lo_cu(self):
        """Loại bỏ tệp cũ thì các ngày tệp mới đã bỏ vì trùng tự về; tệp mới hiện đủ ngày, không còn dòng nào mất số (QĐ937)."""
        a = self.nap_ghi(*so_ngay(3, 6, thang=11))
        lo = self.nap_doc(*so_ngay(3, 6), (15, "Shop A", 999, 9), ten="b.csv")
        self.tra(lo, "CH15::kho", "bo")
        self.ghi(lo)
        nay = lambda: (lambda x: (x["trangthai"], x["nhap"], x["so_dong"], x["theo_shop"][0]["gmv"]["so"], x["con_ghi"], [y["so"] for y in x["bao"] if y["ma"] == "bo_khong_con"]))(self.xem(lo))
        self.assertEqual(nay(), ("da_ghi", None, 1, 99900, False, []))
        self.goi_api(a, "loaibo", {})
        self.assertEqual(nay(), ("da_ghi", None, 7, 170400, False, []))
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(len(self.tong()[1]), 7)

    def test_cau_sau_chi_hoi_phan_con_lai(self):
        """Câu về số bất thường hỏi sau: ngày đã bỏ vì trùng thì không hỏi nữa; đổi ý thì hỏi lại đủ."""
        a = self.nap_doc(*so_ngay(3, 5, thang=11), ("11-12", "Shop A", 5, 0))
        self.assertEqual(self.hoi(self.xem(a)), [], "01 trong 04 hàng: máy tự nhận đúng số trong tệp")
        self.ghi(a)
        lo = self.nap_doc(*so_ngay(3, 5), (12, "Shop A", 5, 0), *((n, "Shop A", n, 0) for n in range(15, 22)), ten="b.csv")
        x = self.xem(lo)
        self.assertEqual([(q["ma"], q["so_dong"], q["traloi"]) for q in x["cau"]], [("CH15", 6, None), ("CH11", 8, None)])
        x = self.tra(lo, "CH15::kho", "bo")
        self.assertEqual([(q["ma"], q["so_dong"], q["traloi"] is None) for q in x["cau"]], [("CH15", 6, False), ("CH11", 7, True)])
        x = self.tra(lo, x["cau"][1]["id"], "dung")
        self.assertEqual((self.hoi(x), x["so_dong"]), ([], 7))
        x = self.tra(lo, "CH15::kho", "ghi")
        self.assertEqual([(q["ma"], q["so_dong"]) for q in x["cau"] if q["traloi"] is None], [("CH11", 8)])
        self.tra(lo, "CH15::kho", "bo")
        self.assertEqual(len(self.hoi(self.xem(lo))), 1, "câu đã bỏ thì hỏi lại")
        self.tra(lo, self.hoi(self.xem(lo))[0], "dung")
        self.ghi(lo)
        self.assertEqual(self.tong()[1][-1], "12-21")


class KiemHaiBang(NenGhi):
    def nap_hai_bang(self, a, b):
        """01 trang tính 02 bảng xếp dọc, cùng cột."""
        cot = [{"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, f, k in zip("ABCD", BA, ("ngay", "chu", "tien", "so"))]
        from maychu.hethong.mohinh import bannhin
        n = len(a) + 2
        khoi = lambda ten, dau, **k: {"ten": ten, "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [dau], "hang_dau": dau + 1, "cot": cot, **k}
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [khoi("một", 1, hang_cuoi=n - 1), khoi("hai", n)]}
        dau = "Ngày;Shop;GMV (RM);Số đơn"
        dong = [dau, *(";".join(map(str, (f"2026-{h[0]}", *h[1:]))) for h in a), dau, *(";".join(map(str, (f"2026-{h[0]}", *h[1:]))) for h in b)]
        lo = self.lo_moi("\n".join(dong).encode(), "hai.csv")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, ct)
        return lo

    def test_hai_bang_giong_nhau(self):
        lo = self.nap_hai_bang(so_ngay(3, thang=11), [*so_ngay(3), ("12-20", "Shop A", 8, 1)])
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual((q["ma"], q["ly"], q["so_dong"], len(q["dulieu"]["bang"]), [c["ma"] for c in q["chon"]][-1]), ("CH15", "bang", 10, 2, "ghi"), x)
        x = self.tra(lo, q["id"], q["dulieu"]["bang"][1]["ma"])
        self.assertEqual((self.hoi(x), x["so_dong"]), ([], 11))
        self.ghi(lo)
        self.assertEqual(sorted({k[1] for k in self.so("gmv")}), [*range(3, 13), 20])
        self.assertEqual(sorted({n[5:7] for (n,) in self.dc("SELECT ngay FROM chiso_shop")}), ["12"])          # chọn bảng dưới (tháng 12) thì chỉ có số bảng đó (KT-0129-183)


del NenDoc
