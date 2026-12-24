"""T129-H6 (QĐ935, QĐ936, QĐ926, QĐ35): các luật rút ra từ lượt đọc tệp đầu tiên bằng AI. AI giả, tệp giả, 0 mạng.

Chốt: câu mới hiện sau khi nhận câu trước thì hỏi AI thêm 01 lượt; bảng để so có đủ kỳ và shop thì cho AI khai lại 01 lần; các bảng giống hết nhau thì nhận, có ngày
lệch thì nêu ngày lệch trước; AI chưa chắc mà máy thấy căn cứ đỡ đúng thì vẫn nhận; hàng tổng nằm lẫn trong các hàng trùng thì không được cộng."""
import copy
import json
from datetime import date, timedelta

from kiemthu.ban0129.test_t129h2_doctep import BANG, CT, NenDoc, khung, sua
from kiemthu.ban0129.test_t129h3_chepso import COT, TD
from kiemthu.ban0129.test_t129h6_traloi import GHI2, KENH, O_KENH, O_TUAN, TONG, TUAN, NenTraLoi, js, y
from maychu.hethong import xemso
from maychu.hethong.mohinh import cachtach, traloi

O_LIVE = {"o": "E3", "chu": "Live"}


def ngay(n, dau="2026-11-20"):
    return [(date.fromisoformat(dau) + timedelta(i)).isoformat() for i in range(n)]


class KiemCauMoi(NenTraLoi):
    """Câu mới hiện sau khi áp câu trả lời của AI."""
    THANG12 = [("T", [["Doanh số tháng 12"], [*TD, "Kênh"], ["07/12/2026", "Shop A", 100, 4, "Video"], ["07/12/2026", "Shop A", 20, 1, "Live"],
                      ["08/12/2026", "Shop A", 7, 1, "Video"], ["09/12/2026", "Shop A", 8, 1, "Video"]], GHI2)]
    O_12 = {"o": "A1", "chu": "Doanh số tháng 12"}

    def test_hoi_ai_them_dung_cau_moi(self):
        """Nhận thứ tự ngày rồi mới hiện câu trùng hàng: AI trả lời luôn ở lượt 2, người nạp không phải bấm câu nào."""
        kq = self.hoi(self.THANG12, js(y("c1", "dm", self.O_12)), js(y("c1", "cong", {"o": "E3", "chu": "Video"})))
        self.assertEqual((kq["hoi"], kq["luot"], sorted(i.split(":")[0] for i in kq["nhan"])), ({}, 2, ["CH16", "CH5"]))
        self.assertEqual(self.tinh(kq["nhan"])["cau"], [])
        self.assertNotIn("Thứ tự nào đúng", self.de[1], "lượt 2 chỉ hỏi câu mới")
        self.assertIn("2026-12-07", self.de[1], "đề lập từ số đã tính lại")

    def test_khong_tra_loi_duoc_thi_chi_hoi_cau_moi(self):
        for ten, tra, ly in (("ai lỗi", None, "ai_loi"), ("chưa chắc", js(y("c1", "dau", {"o": "E3", "chu": "Video"}, chac=False)), "khong_chac"), ("sai khuôn", "x", "ai_loi"), ("bỏ sót", js(), "ai_khong_tra_loi")):
            with self.subTest(ten):
                kq = self.hoi(self.THANG12, js(y("c1", "dm", self.O_12)), tra)
                self.assertEqual(([i.split(":")[0] for i in kq["nhan"]], [(i.split(":")[0], x["ly"]) for i, x in kq["hoi"].items()]), (["CH5"], [("CH16", ly)]))

    def test_tran_02_luot(self):
        """Lượt sửa khuôn cũng tính vào 02 lượt."""
        kq = self.hoi(self.THANG12, "hỏng", js(y("c1", "dm", self.O_12)))
        self.assertEqual((kq["luot"], len(self.de), [i.split(":")[0] for i in kq["nhan"]]), (2, 2, ["CH5"]))
        self.assertEqual([x["ly"] for x in kq["hoi"].values()], ["ai_khong_tra_loi"])

    def test_cau_da_hoi_ma_doi_noi_dung(self):
        """Câu trùng hàng đã trả lời cùng lượt, nhưng đổi cách đọc ngày thì có thêm ngày trùng: câu trả lời cũ không áp được, hỏi lại ở lượt 2."""
        h = [["Doanh số tháng 12"], [*TD, "Kênh"], *[[n, "Shop A", g, 1, k] for n in ("07/12/2026", "15/12/2026") for g, k in ((100, "Video"), (20, "Live"))]]
        t = [("T2", h[:2] + h[4:] + [["16/12/2026", "Shop A", 7, 1, "Video"]], GHI2), ("T1", h[:2] + h[2:4] + [["08/12/2026", "Shop A", 7, 1, "Video"]], GHI2)]
        self.dung(*t)
        cau = [q["id"] for q in self.tinh({})["cau"]]
        self.assertEqual([i.split(":")[0] for i in cau], ["CH5", "CH16"])
        o = {"o": "'T2'!E3", "chu": "Video"}
        kq = self.hoi(t, js(y("c1", "dm", {"o": "'T1'!A1", "chu": "Doanh số tháng 12"}), y("c2", "cong", o)), js(y("c1", "cong", o, {"o": "'T1'!E3", "chu": "Video"})))
        self.assertEqual((len(self.de), kq["hoi"], self.tinh(kq["nhan"])["cau"]), (2, {}, []))
        kq = self.hoi(t, js(y("c1", "dm", {"o": "'T1'!A1", "chu": "Doanh số tháng 12"}), y("c2", "cong", o)), js(y("c1", "cong", o)))
        self.assertEqual([x["ly"] for x in kq["hoi"].values()], ["can_cu_trung_hang"], "ô ở trang này không nói thay cho trang kia")
        kq = self.hoi(t, js(y("c1", "dm", {"o": "'T1'!A1", "chu": "Doanh số tháng 12"}), y("c2", "cong", o)), None)
        self.assertEqual((list(kq["nhan"]), {i: x["ly"] for i, x in kq["hoi"].items()}), (cau[:1], {cau[1]: "ai_loi"}))
        t.reverse()         # trang đứng trước mới là trang vừa đọc được ngày: câu mang mã khác, câu trả lời cũ không áp cho câu nào
        kq = self.hoi(t, js(y("c1", "dm", {"o": "'T1'!A1", "chu": "Doanh số tháng 12"}), y("c2", "cong", o)), None)
        x = self.tinh(kq["nhan"])
        self.assertEqual(([i.split(":")[0] for i in xemso.dang_dung(x["_"]["traloi"])], [q["id"] for q in x["cau"]], {i: v["ly"] for i, v in kq["hoi"].items()}), (["CH5"], ["CH16::hang:1"], {"CH16::hang:1": "ai_loi"}))

    def test_dau_hieu_chon_sai(self):
        """01/10, 01/11: đọc tháng trước thì là 02 ngày liền nhau, đọc ngày trước thì sinh câu hỏi cả tháng: hỏi lại thứ tự ngày, chưa hỏi câu mới."""
        t = [("T", [["Số bán Shop A"], TD, ["01/10/2026", "Shop A", 100, 4], ["01/11/2026", "Shop A", 90, 4]], GHI2)]
        kq = self.hoi(t, js(y("c1", "dm", {"o": "A1", "chu": "Số bán Shop A"})))
        (i, x), = kq["hoi"].items()
        self.assertEqual((kq["nhan"], len(self.de), i.endswith(":dao"), x["trai"]), ({}, 1, True, {"vi": "them_cau", "ai": "dm", "tep": None}))


class KiemBangGiong(NenTraLoi):
    """Trùng giữa các bảng."""
    def hai(self, n=6, lech=(), them=()):
        ds = ngay(n)
        gop = [[x, "Shop A", 100 + i + (5 if i in lech else 0), 4] for i, x in enumerate(ds)] + [[x, "Shop A", 1, 1] for x in them]
        return [("Tháng", [TD, *[[x, "Shop A", 100 + i, 4] for i, x in enumerate(ds)]], {}), ("Tổng hợp", [TD, *gop], {})]

    def test_giong_het_thi_nhan(self):
        o = {"o": "ten_sheet", "chu": "Tổng hợp"}
        for chac, cc in ((True, o), (False, o), (False, {"o": "'Tháng'!A1", "chu": TD[0]})):
            with self.subTest(chac=chac, o=cc["o"]):
                kq = self.hoi(self.hai(), js(y("c1", "p1", cc, chac=chac)))
                self.assertEqual((kq["hoi"], [x["chon"] for x in kq["nhan"].values()]), ({}, ["p1"]))

    def test_gop_them_mot_ngay(self):
        """Trang gộp có thêm 01 ngày trang tháng không có: ngày đó vẫn ghi."""
        kq = self.hoi(self.hai(them=["2026-12-20"]), js(y("c1", "p1", {"o": "ten_sheet", "chu": "Tháng"}, chac=False)))
        self.assertEqual(self.so(self.tinh(kq["nhan"]), "gmv")[-1], ("2026-12-20", 1))

    def test_lech_thi_hoi_va_dua_ngay_lech_len_dau(self):
        t = self.hai(12, lech=(9, 11))
        for chac in (True, False):
            kq = self.hoi(t, js(y("c1", "p1", {"o": "ten_sheet", "chu": "Tháng"}, chac=chac)))
            (x,) = kq["hoi"].values()
            self.assertEqual((kq["nhan"], x["ly"], x["chon_san"], x["ai"]["chon"]), ({}, "bang_lech", True, "p1"))
        (q,) = self.tinh({})["cau"]
        d, ds = q["dulieu"], ngay(12)
        self.assertEqual((d["so_ngay"], d["ngay_lech"]), (12, 2))
        self.assertEqual([m["ngay"] for m in d["dong_mau"]], [ds[9], ds[11], ds[0], ds[1], ds[2]])
        self.assertEqual([m["lech"] for m in d["dong_mau"][1:3]], [[{"truong": "gmv", "hang": [{"ma": "p1", "trang": "Tháng", "tien": "MYR", "so": 11100}, {"ma": "p2", "trang": "Tổng hợp", "tien": "MYR", "so": 11600}]}], []])
        self.assertEqual([(h["trang"], h["gmv"]) for h in d["dong_mau"][0]["hang"]], [("Tháng", 10900), ("Tổng hợp", 11400)])

    def test_dem_ngay_lich(self):
        """02 shop lệch cùng 01 ngày: 02 cặp shop – ngày, 01 ngày lịch; đếm mọi ngày trùng, không chỉ các dòng mẫu."""
        ds = ngay(9)
        self.dung(*[(t, [TD, *[[n, s, 50 + (lech if i == 4 else 0), 2] for i, n in enumerate(ds) for s in ("Shop A", "Shop B")]], {}) for t, lech in (("A", 0), ("B", 7))])
        (q,) = self.tinh({})["cau"]
        d = q["dulieu"]
        self.assertEqual([d[k] for k in ("so_ngay", "ngay_lech", "ngay_lich_lech", "so_shop", "tu", "den")], [18, 2, 1, 2, ds[0], ds[-1]])
        self.assertEqual([m["ngay"] for m in d["dong_mau"][:2]], [ds[4]] * 2)

    def test_lech_so_huy(self):
        """Doanh thu, đơn giống nhau, chỉ số hủy lệch: vẫn nêu ra."""
        k = {"cot": [*COT, {"cot": "E", "truong": "don_huy", "kieu": "so"}]}
        self.dung(*[(t, [[*TD, "Đơn hủy"], *[[n, "Shop A", 50, 2, h if i else 1] for i, n in enumerate(ngay(3))]], k) for t, h in (("A", 1), ("B", 2))])
        (q,) = self.tinh({})["cau"]
        self.assertEqual((q["dulieu"]["ngay_lech"], [(z["truong"], [y["so"] for y in z["hang"]], z["hang"][0]["tien"]) for z in q["dulieu"]["dong_mau"][0]["lech"]]), (2, [("don_huy", [1, 2], None)]))

    def test_du_so_moi_bang(self):
        """Ngày có nhiều hàng ở 01 bảng: màn vẫn phải thấy hàng của bảng kia."""
        n = "2026-12-15"
        t = [("Lẻ", [TD, *[[n, "Shop A", 10, 1]] * 7], {}), ("Gộp", [TD, [n, "Shop A", 75, 7], ["2026-12-16", "Shop A", 1, 1]], {})]
        self.dung(*t)
        q = next(q for q in self.tinh({})["cau"] if q["ly"] == "bang")
        self.assertEqual({h["trang"] for h in q["dulieu"]["dong_mau"][0]["hang"]}, {"Lẻ", "Gộp"})

    def test_khong_giong_het_thi_khong_mac_nhien(self):
        """Khác loại tiền, 01 bảng 02 hàng, 01 bảng có thêm loại số: không phải giống hết."""
        o = {"o": "'A'!B2", "chu": "Shop A"}
        hai_hang = [("A", [TD, *[["2026-12-15", "Shop A", 50, 2]] * 2, ["2026-12-16", "Shop A", 1, 1]], {}), ("B", [TD, ["2026-12-15", "Shop A", 50, 2]], {})]
        huy = {"cot": [*COT, {"cot": "E", "truong": "don_huy", "kieu": "so"}]}
        them_so = [("A", [[*TD, "Đơn hủy"], *[[n, "Shop A", 50, 2, 1] for n in ngay(3)]], huy), ("B", [TD, *[[n, "Shop A", 50, 2] for n in ngay(3)]], {})]
        for ten, t in (("02 hàng", hai_hang), ("thêm loại số", them_so)):
            with self.subTest(ten):
                self.dung(*t)
                i = [k for k, q in enumerate((q for q in self.tinh({})["cau"]), 1) if q["ly"] == "bang"][0]
                kq = self.hoi(t, js(y(f"c{i}", "p1", o, chac=False)))
                self.assertFalse([k for k in kq["nhan"] if ":bang" in k])


class KiemChuaChac(NenTraLoi):
    """AI ghi chưa chắc mà căn cứ đỡ đúng lựa chọn: vẫn nhận, chỉ ở các trường hợp đã chốt."""
    def nhan(self, t, *tra):
        kq = self.hoi(t, js(*tra))
        self.assertEqual(kq["hoi"], {})
        return [x["chon"] for x in kq["nhan"].values()]

    def test_cong_cac_kenh(self):
        self.assertEqual(self.nhan(KENH, y("c1", "cong", O_KENH, O_LIVE, chac=False)), ["cong"])
        for chon in ("dau", "cuoi"):
            self.assertEqual(self.ly(KENH, js(y("c1", chon, O_KENH, chac=False))), "khong_chac")
        self.assertEqual(self.ly(KENH, js(y("c1", "cong", {"o": "B2", "chu": "Shop A"}, chac=False))), "khong_chac")
        self.assertEqual(self.ly(KENH, js(y("c1", "cong", chac=False))), "khong_chac")
        self.assertEqual(self.ly(KENH, js(y("c1", "cong", O_KENH, {"o": "Z99", "chu": "x"}, chac=False))), "khong_chac")

    def test_thu_tu_ngay(self):
        t = lambda dau: [("T", [[dau], TD, ["07/12/2026", "Shop A", 100, 4], ["08/12/2026", "Shop A", 7, 1]], GHI2)]
        o = lambda c: {"o": "A1", "chu": c}
        self.assertEqual(self.nhan(t("Doanh số tháng 12"), y("c1", "dm", o("Doanh số tháng 12"), chac=False)), ["dm"])
        self.assertEqual(self.ly(t("Doanh số"), js(y("c1", "dm", o("Doanh số"), chac=False))), "khong_chac")

    def test_thieu_nam(self):
        t = lambda dau: [("T", [[dau], TD, ["12/11", "Shop A", 100, 4], ["13/11", "Shop A", 200, 4]], GHI2)]
        o = lambda c: {"o": "A1", "chu": c}
        self.assertEqual(self.nhan(t("Báo cáo năm 2026"), y("c1", 2026, o("Báo cáo năm 2026"), chac=False)), [2026])
        self.assertEqual(self.ly(t("Báo cáo"), js(y("c1", 2026, o("Báo cáo"), chac=False))), "khong_chac")

    def test_loai_tien(self):
        t = lambda dau: [("T", [[dau], ["Ngày", "Shop", "GMV", "Số đơn"], ["15/12/2026", "Shop A", 1_000, 4], ["16/12/2026", "Shop A", 2_000, 4]], GHI2)]
        o = lambda c: {"o": "A1", "chu": c}
        self.assertEqual(self.nhan(t("Loại tiền: VND, MYR"), y("c1", "MYR", o("Loại tiền: VND, MYR"), chac=False)), ["MYR"])
        self.assertEqual(self.ly(t("Báo cáo Malaysia"), js(y("c1", "MYR", o("Báo cáo Malaysia"), chac=False))), "khong_chac")

    def test_mot_minh_khop_hang_tong(self):
        t = [("T", [["Ngày", "Shop", "GMV (RM)", "Số đơn"], ["15/12/2026", "Shop A", "1.250", 4], ["16/12/2026", "Shop A", "1.300", 4], ["Tổng", None, 2550, 8]], TONG)]
        self.assertEqual(self.nhan(t, y("c1", "cham", {"o": "C4", "chu": "2550"}, chac=False)), ["cham"])
        h = [[*TD, "Kênh"], *KENH[0][1][1:], ["Tổng", None, 107, 5, None]]
        self.assertEqual(self.nhan([("T", h, TONG)], y("c1", "dau", O_KENH, chac=False)), ["dau"])

    def test_ngay_hay_tuan_van_hoi(self):
        self.assertEqual(self.ly(TUAN, js(y("c1", "tuan_dau", O_TUAN, chac=False))), "khong_chac")


class KiemHangTong(NenTraLoi):
    """Hàng tổng nằm lẫn trong các hàng trùng: cộng nữa là gấp đôi (QĐ35)."""
    def bai(self, *ngay_, chac=True):
        return self.hoi([("T", [[*TD, "Kênh"], *[[n, "Shop A", g, d, k] for n, ds in ngay_ for g, d, k in ds], ["2026-12-20", "Shop A", 3, 1, "Live"]], {})], js(y("c1", "cong", {"o": "E2", "chu": "Video"}, chac=chac)))

    def test_co_hang_tong_thi_hoi(self):
        a = ("2026-12-15", ((100, 4, "Video"), (20, 1, "Live"), (120, 5, "Gộp")))
        b = ("2026-12-16", ((7, 1, "Video"), (3, 1, "Live"), (10, 2, "Gộp")))
        for ten, ds in (("tổng cuối", (a, b)), ("đơn không cộng được", (a, (b[0], (*b[1][:2], (10, 1, "Gộp"))))), ("có ngày bằng 0", (a, b, ("2026-12-17", ((0, 0, "Video"), (0, 0, "Live"))))), ("chỉ còn 01 kênh", (a, ("2026-12-16", ((7, 1, "Video"), (7, 1, "Gộp")))))):
            for chac in (True, False):
                with self.subTest(ten, chac=chac):
                    kq = self.bai(*ds, chac=chac)
                    (x,) = kq["hoi"].values()
                    self.assertEqual((kq["nhan"], x["ly"], x["trai"]["vi"], x["chon_san"]), ({}, "trai_so", "hang_tong", False))

    def test_mot_ngay_khong_khop_van_la_hang_tong(self):
        """Tổng gõ sai 01 ngày, hoặc 01 ngày chưa có hàng Tổng: các ngày kia vẫn cho thấy cộng là gấp đôi."""
        a = ("2026-12-15", ((100, 4, "Video"), (20, 1, "Live"), (120, 5, "Gộp")))
        for ten, b in (("gõ sai", ((7, 1, "Video"), (3, 1, "Live"), (15, 2, "Gộp"))), ("chưa có", ((7, 1, "Video"), (3, 1, "Live")))):
            with self.subTest(ten):
                kq = self.bai(a, ("2026-12-16", b), ("2026-12-17", b))
                (x,) = kq["hoi"].values()
                self.assertEqual((kq["nhan"], x["trai"]["vi"], x["chon_san"]), ({}, "hang_tong", False))
                (q,) = self.tinh({})["cau"]
                self.assertFalse(any(c["goiy"] for c in q["chon"]))

    def test_khong_phai_hang_tong(self):
        """Không ngày nào có hàng bằng tổng số tiền các hàng còn lại; chỉ số đơn bằng nhau: vẫn cộng."""
        self.assertEqual(self.bai(("2026-12-16", ((7, 1, "Video"), (3, 1, "Live"), (11, 2, "Quảng cáo"))))["hoi"], {})
        self.assertEqual(self.bai(("2026-12-15", ((100, 1, "Video"), (20, 1, "Live"))))["hoi"], {})

    def test_tong_ca_cot_khong_phai_can_cu(self):
        """Tổng cuối bảng cộng cả các hàng Gộp từng ngày nên cũng gấp đôi: không phải lý do để nhận, không gợi ý cộng."""
        h = [[*TD, "Kênh"], *[[n, "Shop A", g, d, k] for n in ngay(3) for g, d, k in ((100, 4, "Video"), (20, 1, "Live"), (120, 5, "Gộp"))], ["Tổng", None, 720, 30, None]]
        for chac in (True, False):
            kq = self.hoi([("T", h, TONG)], js(y("c1", "cong", {"o": "E2", "chu": "Video"}, chac=chac)))
            (x,) = kq["hoi"].values()
            self.assertEqual((kq["nhan"], x["ly"], x["trai"]["vi"]), ({}, "trai_so", "hang_tong"))
        (q,) = self.tinh({})["cau"]
        self.assertFalse(any(c["goiy"] for c in q["chon"]))


class KiemHangGhiTong(NenTraLoi):
    """Bảng nhiều hàng 01 ngày có hàng ghi chữ tổng: có căn cứ thì tự hiểu, không hỏi (QĐ935, QĐ35)."""
    KENH3 = [("Video", 100.2, 2), ("Live", 70.1, 2)], [("Video", 110.3, 2), ("Live", 70.1, 2)], [("Video", 140, 2), ("Live", 70.2, 2)]          # 560,9 · 12 đơn

    def bang3(self, tong, nhan="Tổng", don=(4, 4, 4), shop="Shop A", cuoi=None, don_cuoi=12):
        h = [[*TD, "Kênh"]]
        for n, ds, t, sd in zip(ngay(3), self.KENH3, tong, don):
            h += [[n, shop, g, d, k] for k, g, d in ds] + ([[n, shop, t, sd, nhan]] if t is not None else [])
        return [("T", h + ([["Tổng", None, cuoi, don_cuoi, None]] if cuoi else []), TONG if cuoi else {})]

    def xem_(self, trang, *ai):
        kq = self.hoi(trang, *ai)
        return kq, self.tinh(kq["nhan"])

    def so_(self, x):
        self.assertEqual(x["cau"], [])
        return x["theo_shop"][0]["gmv"]["so"], x["theo_shop"][0]["so_don"]

    CONG = js(y("c1", "cong", {"o": "E2", "chu": "Video"}))

    def test_khop_thi_khong_cong_khong_hoi(self):
        """Số ở hàng tổng khớp, kể cả làm tròn: không phải hỏi AI việc hàng tổng, màn nêu 02 số."""
        for ten, tong, cuoi, tep in (("đúng", (170.3, 180.4, 210.2), None, 56090), ("tròn đồng", (170, 180, 210), None, 56000), ("quên 01 ngày", (170.3, None, 210.2), None, 38050),
                                     ("có tổng cuối bảng", (170.3, 180.4, 210.2), 560.9, 56090)):
            with self.subTest(ten):
                kq, x = self.xem_(self.bang3(tong, cuoi=cuoi), self.CONG)
                self.assertEqual((kq["hoi"], self.so_(x)), ({}, (56090, 12)))
                b, = [b for b in x["bao"] if b["ma"] == "tong_ngay"]
                co = sum(t is not None for t in tong)
                self.assertEqual((b["so"], b["them"]["dong"]), (co, [{"shop": "S1", "ten": "Shop A", "cot": "gmv", "so_ngay": co, "tep": {"tien": "MYR", "so": tep},
                                                                      "tinh": {"tien": "MYR", "so": 56090 if co == 3 else 38050}}]))
                self.assertNotIn("lech_tong", [b["ma"] for b in x["bao"]])

    def test_ghi_dung_chu_tong_ma_lech(self):
        """Cộng không gồm hàng ghi đúng chữ tổng; luôn là vàng (`chu`), kèm số ở các hàng đó, kể cả khi tổng cuối bảng khớp."""
        for ten, tong, don, cuoi, ghi in (("sai mọi ngày", (70, 108.4, 310), (4, 4, 4), None, (3, 48840, 56090)), ("sai 01 ngày", (170.3, 108.4, 210.2), (4, 4, 4), None, (1, 10840, 18040)),
                                          ("số đơn sai", (170.3, 180.4, 210.2), (2, 2, 2), None, (3, 56090, 56090)), ("tổng cuối khớp cả hàng tổng", (70, 108.4, 310), (4, 4, 4), 1049.3, (3, 48840, 56090))):
            with self.subTest(ten):
                kq, x = self.xem_(self.bang3(tong, don=don, cuoi=cuoi, don_cuoi=24), self.CONG)
                (i, t), = kq["nhan"].items()
                self.assertEqual((kq["hoi"], t["chon"], t["can"], self.so_(x)), ({}, "cong", "chu", (56090, 12)))
                q = next(q for q in self.tinh({})["cau"] if q["id"] == i)
                self.assertEqual(q["dulieu"]["tong_ghi"], {"so_hang": ghi[0], "gmv": {"tien": "MYR", "so": ghi[1]}, "quangcao": None, "may": {"gmv": {"tien": "MYR", "so": ghi[2]}, "quangcao": None}},
                                 "`may` = các hàng con của đúng những ngày có hàng tổng sai")

    def test_chi_mo_dau_bang_chu_tong_thi_hoi(self):
        """"Tổng kho Mai" có thể là một kho: số không khớp thì hỏi 01 câu."""
        kq, x = self.xem_(self.bang3((33, 44, 55), nhan="Tổng kho Mai"), self.CONG)
        self.assertEqual((kq["nhan"], [q["ma"] for q in x["cau"]]), ({}, ["CH16"]))
        self.assertNotIn("tong_ghi", x["cau"][0]["dulieu"])

    def test_khong_nhan_ma_lam_tron_thi_hoi(self):
        kq, x = self.xem_(self.bang3((170, 180, 210), nhan="Gộp"), self.CONG)
        self.assertEqual((kq["nhan"], [q["ma"] for q in x["cau"]], [b for b in x["bao"] if b["ma"] == "tong_ngay"]), ({}, ["CH16"], []))

    def test_ten_shop_khong_phai_nhan(self):
        """Shop tên "Tổng Kho …" vẫn là số liệu: 02 shop cùng ngày, không hàng nào bị bỏ."""
        h = [TD, *[[n, s, g, d] for n in ngay(3) for s, g, d in (("Shop A", 100, 4), ("Tổng Kho Mai", 100, 4))]]
        self.dung(("T", h, {}))
        k, = self.tinh({})["_"]["goi"]["khoi"]
        self.assertEqual((k["hang_tong"], k["nhan_tong"], k["tong_ngay"]), ([], [], []))

    def test_quang_cao_co_hang_tong(self):
        """Cột quảng cáo cũng phải khớp mới là hàng tổng của ngày; khớp hay lệch thì quảng cáo cũng không cộng đôi."""
        for ten, tong, ghi in (("khớp", 15, None), ("lệch", 99, {"so_hang": 3, "gmv": None, "quangcao": {"tien": "MYR", "so": 29700}, "may": {"gmv": None, "quangcao": {"tien": "MYR", "so": 4500}}})):
            with self.subTest(ten):
                h = [[*TD, "Kênh", "GMV Max"]]
                for n in ngay(3):
                    h += [[n, "Shop A", 100, 4, "Video", 10], [n, "Shop A", 20, 1, "Live", 5], [n, "Shop A", 120, 5, "Tổng", tong]]
                o = {"o": "E2", "chu": "Video"}
                kq, x = self.xem_([("T", h, {"cot": [*COT, {"cot": "F", "truong": "qc_gmvmax", "kieu": "tien"}]})], js(y("c1", "cong", o), y("c2", "cong", o)))
                s = x["theo_shop"][0]
                self.assertEqual((kq["hoi"], x["cau"], s["gmv"]["so"], s["so_don"], s["quangcao"]["so"]), ({}, [], 36000, 15, 4500))
                self.assertEqual(self.tinh({})["cau"][1]["dulieu"].get("tong_ghi"), ghi)


class KiemBangDeSo(NenDoc):
    """Bảng "để so" có cả cột kỳ và cột shop: cho AI khai lại 01 lần, không loại câu trả lời."""
    def so_(self, *truong):
        ct = copy.deepcopy(CT)
        ct["khoi"][0].update(khuon_dich="doi_chieu", cot=[{"cot": c, "truong": t, "kieu": k} for c, t, k in truong])
        return ct
    DU = (("A", "ngay", "ngay"), ("B", "shop", "chu"), ("C", "doanh_thu", "tien"), ("D", "so_don", "so"))

    def test_nhan_dien(self):
        f = lambda *t, **k: len(cachtach.nen_sua(self.so_(*t) | k))
        self.assertEqual((f(*self.DU), f(("A", "thang", "chu"), ("B", "ten_shop", "chu"), ("C", "loi_nhuan", "tien")), f(("A", "tuan_so", "chu"), ("B", "gian_hang", "chu"))), (1, 1, 1))
        self.assertEqual((f(self.DU[0], *self.DU[2:]), f(*self.DU[1:]), len(cachtach.nen_sua(CT))), (0, 0, 0))
        ct = self.so_(*self.DU[2:])
        ct["khoi"][0].update(co_dinh_o=[{"truong": "shop", "o": "ten_sheet"}], hang_ngucanh=[{"cot": "A", "phep": "la_ngay", "truong": "ngay"}])
        self.assertEqual(len(cachtach.nen_sua(ct)), 1)
        self.assertEqual(cachtach.kiem(self.so_(*self.DU), khung())[1:], ([], []), "không phải lỗi, không phải thiếu trường")

    def test_khai_lai_01_lan(self):
        lo = self.lo_moi()
        kq = self.doc(lo, self.so_(*self.DU), CT)
        self.assertEqual((kq["luot"], kq["so_dong"]), (2, 2))
        self.assertIn("JSON.khoi[1]", self.goi[1][0])
        self.assertIn("doi_chieu", self.goi[1][0].rpartition("tránh các lỗi sau")[2])

    def test_van_de_so_thi_nhan_va_bao(self):
        lo = self.lo_moi()
        kq = self.doc(lo, self.so_(*self.DU))
        self.assertEqual((kq["luot"], kq["thieu"], len(self.goi)), (2, [], 2))
        (b,) = [b for b in kq["bao"] if b["ma"] == "tonghop"]
        self.assertEqual((b["so"], b["them"]), (1, {"dong": [{"trang": CT["khoi"][0]["sheet"] and None, "so_dong": 3, "so_mau": {"cot": "GMV (RM)", "chu": ["1250", "990", "2240"]}}]}))

    def test_khai_lai_ma_thieu_cot_thi_giu_ban_truoc(self):
        """Bảng lợi nhuận: không có trường nào hợp. Khai lại thành khuôn thiếu cột số thì giữ câu trả lời trước, không tốn thêm lượt."""
        loi_nhuan = self.so_(*self.DU[:2], ("C", "loi_nhuan", "tien"))
        kq = self.doc(self.lo_moi(), loi_nhuan, sua("khoi", 0, "cot", gt=CT["khoi"][0]["cot"][:2]))
        self.assertEqual((kq["luot"], kq["thieu"]), (2, []))
        self.assertEqual([b["ma"] for b in kq["bao"] if b["ma"] == "tonghop"], ["tonghop"])

    def test_khai_lai_khong_duoc_mat_so_dang_co(self):
        """Nhắc khai lại bảng "để so" mà AI bỏ mất cột, trang, hàng của bảng số khác: giữ câu trả lời trước."""
        so = self.so_(*self.DU)["khoi"][0]
        nhieu = lambda *k: {**copy.deepcopy(CT), "khoi": [copy.deepcopy(x) for x in k]}
        hang = BANG.decode().splitlines(True)
        than = "".join([*hang[:3], *hang[:3]]).encode()
        chinh = CT["khoi"][0] | {"hang_cuoi": 3, "hang_tong": []}
        so |= {"hang_tieu_de": [4], "hang_dau": 5, "hang_tong": []}
        bo = so | {"khuon_dich": "bo_qua", "cot": []}
        dau = nhieu(chinh, so)
        for ten, lai in (("mất cột số đơn", nhieu(chinh | {"cot": [c for c in chinh["cot"] if c["truong"] != "so_don"]}, bo)),
                         ("mất hàng", nhieu(chinh | {"hang_cuoi": 2}, bo))):
            with self.subTest(ten):
                kq = self.doc(self.lo_moi(than), dau, lai)
                khoi = json.loads(self.g02()[-1][4])["cach_tach"]["khoi"]
                self.assertEqual((kq["luot"], [len(k["cot"]) for k in khoi], khoi[0]["hang_cuoi"]), (2, [len(chinh["cot"]), 4], 3))
