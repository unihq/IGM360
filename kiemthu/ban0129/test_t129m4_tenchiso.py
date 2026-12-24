"""Bảng ghi tên chỉ số ở 01 cột, số ở cột bên: tên có số mà chưa biết là số gì thì hỏi hoặc nêu tên, không bỏ lặng lẽ (0.12.9 M4; QĐ924, QĐ935, QĐ953, QĐ956).
Số bịa, tên giả, AI giả, 0 mạng."""
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang
from maychu.hethong import bocuc

N2 = ("2026-12-01", "2026-12-02", "2026-12-04")
GMV, HUY, LA = ("GMV (RM)", "gmv"), ("Giá trị hủy (RM)", "giatri_huy"), "Tiền đơn hủy (RM)"
KIEU = {"gmv": "tien", "giatri_huy": "tien", "so_don": "so", "khong_dung": "so"}
SO = {GMV[0]: 1000, HUY[0]: 50, LA: 50, "Doanh số (RM)": 1000, "Lượt xem": 7, "Số đơn": 5}


class KiemTenChiSo(NenBang):
    def nap_ten(self, n, ten, khai, tep="a.csv", bo_cuc=False, duoi=()):
        """`ten` = tên chỉ số có trong tệp, mỗi ngày đủ các tên; `khai` = [(tên, trường)] AI khai."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": t, "truong": f, "kieu": KIEU[f]} for t, f in khai]}}
        dong = [f"{d};Shop A;{t};{SO[t]}" for d in n for t in ten]
        lo = self.lo_moi("\n".join(["Ngày;Shop;Chỉ số;Giá trị", *dong, *duoi]).encode(), tep)
        with nullcontext() if bo_cuc else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo, self.xem(lo)

    def so(self, m):
        s = next(iter(m["theo_shop"] or ()), {})
        return {f: s[x]["so"] if s.get(x) else None for f, x in (("gmv", "gmv"), ("giatri_huy", "huyhoan"))} if s else {}

    def tep1(self):
        lo, m = self.nap_ten(NGAY, (GMV[0], HUY[0]), (GMV, HUY))
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)

    def test_tep_dau_ai_khong_khai_thi_hoi(self):
        i = f"CH2:{T}:1:nhãn {LA}"
        for chon, kho in (("giatri_huy", 5_000), ("khong_dung", None), ("de_cho", None)):
            with self.subTest(chon):
                self.doCleanups()
                self.setUp()
                lo, m = self.nap_ten(NGAY, (GMV[0], LA), (GMV,))
                q, = (q for q in m["cau"] if not q["traloi"])
                self.assertEqual((q["id"], m["duoc_ghi"], q["so_dong"]), (i, False, 3))
                dl = q["dulieu"]
                self.assertEqual((dl["cot"], dl["tieu_de"], dl["tong"], [x["o"] for x in dl["mau"]], [x["chu"] for x in dl["mau"]]), ("D", LA, "150", ["D3", "D5", "D7"], ["50"] * 3))
                self.assertIn("de_cho", [c["ma"] for c in q["chon"]])
                self.assertTrue(q["con_ro"])
                m = self.tra(lo, i, chon)
                self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
                nhac = str([b for b in m["bao"] if b["ma"] in ("cot_bo", "cot_cho")])
                self.assertEqual(LA in nhac, chon != "giatri_huy")
                self.ghi(lo)
                k = self.so_kho()
                self.assertEqual({(f, x[1]) for (_, _, f), x in k.items()}, {("gmv", 100_000)} | ({("giatri_huy", kho)} if kho else set()))

    def test_go_de_cho_mot_ngay(self):
        """Gõ để chờ 01 ngày: tổng của câu là của 02 ngày còn hỏi, không phải cả 03 ngày (QĐ956)."""
        lo, m = self.nap_ten(NGAY, (GMV[0], LA), (GMV,))
        i, = self.hoi(m)
        m = self.ap(lo, self.go_y(lo, "ngày đầu để chờ", [{"ma": "de_cho", "cho": {"tu": NGAY[0], "den": NGAY[0]}}], cau=i))
        q, = (q for q in m["cau"] if q["id"] == i)
        self.assertEqual((q["so_dong"], q["con_lai"], q["dulieu"]["tong"]), (3, 2, "100"))

    def test_tep_dau_khong_biet_ten_nao(self):
        """Mọi tên đều lạ: có câu hỏi, không phải 0 dòng mà không lý do."""
        lo, m = self.nap_ten(NGAY, ("Doanh số (RM)", LA), (GMV,))
        self.assertEqual({i.rpartition("nhãn ")[2] for i in self.hoi(m)}, {"Doanh số (RM)", LA})
        for i, chon in ((f"CH2:{T}:1:nhãn Doanh số (RM)", "gmv"), (f"CH2:{T}:1:nhãn {LA}", "giatri_huy")):
            m = self.tra(lo, i, chon)
        self.assertEqual((self.hoi(m), m["so_dong_ghi"]), ([], 3))

    def test_nhieu_ten_khong_dung_khong_tach_dong(self):
        """02 tên AI khai không dùng: nêu tên ở "Cột không dùng", không làm 01 ngày thành 02 dòng."""
        _, m = self.nap_ten(NGAY, (GMV[0], "Lượt xem", LA), (GMV, ("Lượt xem", "khong_dung"), (LA, "khong_dung")))
        self.assertEqual((self.hoi(m), m["so_dong_ghi"]), ([], 3))
        self.assertEqual({t for b in m["bao"] if b["ma"] == "cot_bo" for t in b["them"]["tieu_de"]}, {"Lượt xem", LA})

    def test_tep_sau_ten_moi_thi_ai_doc_lai(self):
        """Tệp sau đổi hoặc thêm tên: không dùng bố cục cũ, AI đọc lại; AI vẫn không khai thì hỏi."""
        for ten, khai, hoi in (((GMV[0], LA), (GMV, (LA, "giatri_huy")), []), ((GMV[0], LA), (GMV,), [LA]), ((GMV[0], HUY[0], "Lượt xem"), (GMV, HUY), ["Lượt xem"])):
            with self.subTest(ten=ten, khai=khai):
                self.doCleanups()
                self.setUp()
                self.tep1()
                _, m = self.nap_ten(N2, ten, khai, "b.csv", True)
                self.assertEqual(([i.rpartition("nhãn ")[2] for i in self.hoi(m)], len(self.goi) > 0), (hoi, True))

    def test_cung_ten_thi_dung_bo_cuc_cu(self):
        """Cùng các tên đã biết, hoặc bớt tên: không gọi AI, không hỏi lại; tên đã trả lời "không dùng" cũng không hỏi lại (QĐ931)."""
        lo, _ = self.nap_ten(NGAY, (GMV[0], HUY[0], "Lượt xem"), (GMV, HUY))
        self.tra(lo, f"CH2:{T}:1:nhãn Lượt xem", "khong_dung")
        self.ghi(lo)
        for tep, ten in (("b.csv", (GMV[0], HUY[0], "Lượt xem")), ("c.csv", (GMV[0], HUY[0]))):
            with self.subTest(tep):
                _, m = self.nap_ten(N2, ten, (GMV,), tep, True)
                self.assertEqual((self.hoi(m), self.goi, self.so(m)["gmv"]), ([], [], 300_000))

    def test_ai_doc_lai_van_theo_dieu_da_tra_loi(self):
        lo, _ = self.nap_ten(NGAY, (GMV[0], LA), (GMV,))
        self.tra(lo, f"CH2:{T}:1:nhãn {LA}", "giatri_huy")
        self.ghi(lo)
        for khai in ((GMV,), (GMV, (LA, "khong_dung"))):
            with self.subTest(khai):
                _, m = self.nap_ten(N2, (GMV[0], LA), khai, f"{len(khai)}.csv", False)
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"gmv": 300_000, "giatri_huy": 15_000}))

    def test_o_ten_trong_ma_co_so(self):
        _, m = self.nap_ten(NGAY, (GMV[0],), (GMV,), duoi=["2026-12-20;Shop A;;77"])
        self.assertTrue(self.hoi(m))
