"""T129-C1 (QĐ926): cùng shop, cùng ngày có số ở nhiều hàng của tệp thì hỏi. Máy không tự cộng, không tự bỏ."""
from kiemthu.ban0129 import test_t129b2_xemso as b2
from kiemthu.ban0129.test_t129h3_chepso import COT, TD, NenChep, khoi
from maychu.hethong.mohinh import docchu

TONG = {"hang_tong": [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}]}
GMAX = {"cot": "E", "truong": "qc_gmvmax", "kieu": "tien"}


class KiemTrungDong(NenChep):
    chon = b2.KiemKhuon.chon

    def xem(self, *trang, tl=None):
        """`trang` = (tên, hàng, phần thêm của cách tách)."""
        bang = self.bang(*((t, h) for t, h, _ in trang))
        self.chep(bang, *(khoi(t) | k for t, _, k in trang))
        r = b2.xemso.tinh(bang, self.ct, self.bi, b2.SHOP_DU, b2.HOM_NAY, None, tl)
        return b2.xemso.xem(r["goi"], b2.SHOP_DU, b2.xemso.tra_loi_may(None, r["traloi"]), b2.HOM_NAY, "so.xlsx", "xlsx", thu=r["goi_thu"]) | {"_": r}

    def tra(self, trang, *chon):
        """Trả lời lần lượt từng câu đầu tiên."""
        x = self.xem(*trang)
        tl = {}
        for c in chon:
            tl |= self.chon(x, x["cau"][0], c)
            x = self.xem(*trang, tl=tl)
        return x

    def so(self, x, *f):
        return sorted((d["gt"]["ngay"][0], *(d["gt"][g][0] is not None and float(d["gt"][g][0]) if g in d["gt"] else None for g in f)) for k in x["_"]["so"]["khoi"] for d in k["dong"])

    @staticmethod
    def bao(x):
        return {b["ma"]: b["so"] for b in x["bao"]}

    def test_trang_thang_va_trang_gop(self):
        """Trang gộp chép lại các trang tháng: 01 câu cho mọi ngày, mỗi bên 01 nút, không có nút cộng; lấy 01 bên thì đúng 01 lần."""
        a, b = ["15/11/2026", "Shop A", 100, 4], ["15/12/2026", "Shop A", 200, 5]
        ds = (("T11", [TD, a], {}), ("T12", [TD, b], {}), ("Gộp", [TD, a, b], {}))
        x = self.xem(*ds)
        q, = x["cau"]
        self.assertEqual((q["ma"], q["ly"], [c["ma"] for c in q["chon"]], q["so_dong"], x["duoc_ghi"]), ("CH16", "bang", ["p1", "p3", "de_cho"], 4, False))
        self.assertEqual([c["ketqua"] for c in q["chon"]][:2], [{"gmv": [{"tien": "MYR", "so": 30000}], "quangcao": [], "so_don": 9}] * 2)
        d = q["dulieu"]
        self.assertEqual((d["nhom"], d["so_ngay"], [(y["ma"], y["trang"], y["so_dong"]) for y in d["bang"]]), ("banhang", 2, [("p1", ["T11", "T12"], 2), ("p3", ["Gộp"], 2)]))
        self.assertEqual([(y["trang"], y["hang"], y["gmv"], y["so_don"]) for y in d["dong_mau"][0]["hang"]], [("T11", 2, 10000, 4), ("Gộp", 2, 10000, 4)])
        for c in ("p1", "p3"):
            y = self.tra(ds, c)
            self.assertEqual((y["cau"], y["theo_shop"][0]["gmv"]["so"], y["so_dong"], self.bao(y).get("hang_bo"), y["duoc_ghi"]), ([], 30000, 2, 2, True))
        y = self.tra(ds, "de_cho")
        self.assertEqual((y["cau"], y["theo_shop"][0]["gmv"]["so"], y["so_dong"], y["duoc_ghi"]), ([], 30000, 2, True), "02 bên ghi giống nhau: để chờ vẫn ghi đủ, 01 lần")

    def test_de_cho_thi_ngay_giong_nhau_van_ghi(self):
        """02 trang trùng 03 ngày, 01 ngày lệch: để chờ thì ghi 02 ngày giống nhau, ngày lệch chờ cả GMV lẫn số đơn; không cộng đôi (QĐ956)."""
        a = [["15/12/2026", "Shop A", 100, 4], ["16/12/2026", "Shop A", 200, 5], ["17/12/2026", "Shop A", 300, 6]]
        ds = (("A", [TD, *a], {}), ("B", [TD, *a[:2], ["17/12/2026", "Shop A", 333, 6]], {}))
        q, = self.xem(*ds)["cau"]
        self.assertEqual((q["dulieu"]["ngay_lech"], q["con_ro"]), (1, True))
        y = self.tra(ds, "de_cho")
        self.assertEqual((y["cau"], self.so(y, "gmv", "so_don"), self.bao(y).get("cho"), self.bao(y).get("hang_bo"), y["duoc_ghi"]), ([], [("2026-12-15", 100, 4), ("2026-12-16", 200, 5)], 2, 2, True))
        for b in (["15/12/2026", "Shop A", 101, 4], ["15/12/2026", "Shop A", None, 5]):          # lệch hết: không còn gì để ghi
            x = self.xem(("A", [TD, a[0]], {}), ("B", [TD, b], {}))
            self.assertEqual([(q["ma"], q["con_ro"]) for q in x["cau"]], [("CH16", False)])
        thieu = (("A", [TD, ["15/12/2026", "Shop A", 100, None]], {}), ("B", [TD, a[0]], {}))
        self.assertEqual(self.so(self.tra(thieu, "de_cho"), "gmv", "so_don"), [("2026-12-15", 100, 4)], "bảng có đủ số hơn được giữ")

    def test_nhieu_hang_mot_ngay(self):
        """Mỗi ngày 03 hàng (video, live, thẻ): cộng ra đúng; điểm shop khác nhau để trống, bằng nhau thì lấy."""
        cot = {"cot": [*COT, {"cot": "E", "truong": "diem_shop", "kieu": "so"}]}
        td = [*TD, "Điểm shop"]
        hang = [td, *(["15/12/2026", "Shop A", v, n, 4.8] for v, n in ((100, 4), (20, 1), (100, 4))), ["16/12/2026", "Shop A", 7, 1, 4], ["16/12/2026", "Shop A", 8, 1, 5], ["17/12/2026", "Shop A", 9, 1, 5]]
        ds = (("T", hang, cot),)
        x = self.xem(*ds)
        q, = x["cau"]
        self.assertEqual((q["ly"], [c["ma"] for c in q["chon"]], q["so_dong"], q["dulieu"]["so_ngay"], q["dulieu"]["dong_mau"][0]["so_hang"]), ("hang", ["dau", "cuoi", "cong", "de_cho"], 5, 2, 3))
        self.assertEqual([c["ketqua"] and (c["ketqua"]["gmv"][0]["so"], c["ketqua"]["so_don"]) for c in q["chon"]], [(10700, 5), (10800, 5), (23500, 11), None])
        self.assertEqual(self.so(self.tra(ds, "cong"), "gmv", "so_don", "diem_shop"), [("2026-12-15", 220, 9, 4.8), ("2026-12-16", 15, 2, False), ("2026-12-17", 9, 1, 5)])
        self.assertEqual(self.bao(self.tra(ds, "cong")).get("khong_cong"), 1)
        self.assertEqual(self.so(self.tra(ds, "cuoi"), "gmv", "diem_shop"), [("2026-12-15", 100, 4.8), ("2026-12-16", 8, 5), ("2026-12-17", 9, 5)])
        y = self.tra(ds, "dau")
        self.assertEqual((self.so(y, "gmv"), self.bao(y).get("hang_bo")), ([("2026-12-15", 100), ("2026-12-16", 7), ("2026-12-17", 9)], 3))

    def test_giu_vi_tri_moi_hang_da_cong(self):
        y = self.tra((("T", [TD, *[["15/12/2026", "Shop A", 5, 1]] * 3], {}),), "cong")
        d, = y["_"]["so"]["khoi"][0]["dong"]
        self.assertEqual(sorted(h for h, _ in d["nguon"]), [2, 3, 4])

    def test_goi_y_theo_hang_tong(self):
        """Hàng tổng của tệp khớp đúng 01 cách thì gợi ý cách đó, vẫn phải bấm."""
        hang = lambda tong: [TD, ["15/12/2026", "Shop A", 100, 4], ["15/12/2026", "Shop A", 20, 1], ["16/12/2026", "Shop A", 7, 1], ["Tổng", None, *tong]]
        goiy = lambda tong: [c["ma"] for c in self.xem(("T", hang(tong), TONG))["cau"][0]["chon"] if c["goiy"]]
        self.assertEqual([goiy(t) for t in ((127, 6), (27, 2), (999, 6))], [["cong"], ["cuoi"], []])

    def test_goi_y_khi_hang_tong_nam_duoi_bang(self):
        """AI khai bảng dừng trước hàng tổng: tổng khớp cách lấy hàng đầu thì vẫn là hàng tổng, không hỏi thêm (QA, KT-0129-43)."""
        h = [TD, *(["15/12/2026", "Shop A", v, n] for v, n in ((100, 2), (30, 1), (20, 1)))]
        for tong, goiy, hoi in (((100, 2), ["dau"], ["CH16"]), ((20, 1), ["cuoi"], ["CH16"]), ((150, 4), ["cong"], ["CH16"]), ((77, 9), [], ["CH7", "CH16"])):
            with self.subTest(tong):
                x = self.xem(("T", [*h, ["Tổng", None, *tong]], TONG | {"hang_cuoi": 4}))
                self.assertEqual(([q["ma"] for q in x["cau"]], [c["ma"] for q in x["cau"] if q["ma"] == "CH16" for c in q["chon"] if c["goiy"]]), (hoi, goiy))

    def test_tuan_khuyet_van_hoi(self):
        """Cột tuần khuyết 01 tuần: vẫn hỏi, không dồn số cả tuần vào 01 ngày (CPO, C1)."""
        x = self.xem(("T", [TD, *([n, "Shop A", 100, 2] for n in ("16/11/2026", "23/11/2026", "14/12/2026"))], {}))
        self.assertEqual([(q["ma"], q["ly"]) for q in x["cau"]], [("CH5", "tuan")])

    def test_hang_tong_chi_so_khi_ghi_du(self):
        """Cộng thì số sẽ ghi vẫn bằng tổng của bảng: có so. Bỏ hàng thì tổng của bảng không phải của số sẽ ghi: không so."""
        ds = (("T", [TD, ["15/12/2026", "Shop A", 100, 4], ["15/12/2026", "Shop A", 20, 1], ["Tổng", None, 120, 5]], TONG),)
        self.assertEqual([[(k["cot"], k["lech"]) for k in self.tra(ds, c)["khop"]] for c in ("cong", "dau")], [[("gmv", False), ("so_don", False)], []])

    def test_quang_cao_xet_rieng(self):
        """Quảng cáo trùng ở 02 bảng, doanh số chỉ có ở 01 bảng: doanh số vẫn nhận; quảng cáo 02 bên giống nhau thì để chờ vẫn ghi 01 lần."""
        ds = (("Bán", [[*TD, "GMV Max"], ["15/12/2026", "Shop A", 100, 4, 9]], {"cot": [*COT, GMAX]}),
              ("Ads", [["Ngày", "Shop", "GMV Max (RM)"], ["15/12/2026", "Shop A", 9]], {"cot": [*COT[:2], GMAX | {"cot": "C"}]}))
        x = self.xem(*ds)
        q, = x["cau"]
        self.assertEqual((q["id"], q["dulieu"]["nhom"], q["chon"][0]["ketqua"]), ("CH16::bang:qc:1", "quangcao", {"gmv": [], "quangcao": [{"tien": "MYR", "so": 900}], "so_don": None}))
        for c, qc in (("p1", 900), ("p2", 900), ("de_cho", 900)):
            y = self.tra(ds, c)
            s, = y["theo_shop"]
            self.assertEqual((y["cau"], s["gmv"]["so"], s["quangcao"] and s["quangcao"]["so"]), ([], 10000, qc), c)

    def test_ca_hai_loai_trung_cung_bang(self):
        """Doanh số và quảng cáo cùng trùng ở đúng 02 bảng: 01 câu cho cả hai. Ngày bảng được chọn không có quảng cáo thì giữ quảng cáo của bảng kia."""
        k, td = {"cot": [*COT, GMAX]}, [*TD, "GMV Max"]
        ds = (("A", [td, ["15/12/2026", "Shop A", 100, 4, 9], ["16/12/2026", "Shop A", 200, 5, None]], k), ("B", [td, ["15/12/2026", "Shop A", 110, 4, 8], ["16/12/2026", "Shop A", 210, 5, 7]], k))
        x = self.xem(*ds)
        q, = x["cau"]
        d = q["dulieu"]
        self.assertEqual((q["id"], d["nhom"], q["so_dong"], [y["so_dong"] for y in d["bang"]]), ("CH16::bang:ca:1", "ca_hai", 4, [2, 2]))
        self.assertEqual(q["chon"][0]["ketqua"], {"gmv": [{"tien": "MYR", "so": 30000}], "quangcao": [{"tien": "MYR", "so": 900}], "so_don": 9})
        self.assertEqual([(y["gmv"], y["so_don"], y["quangcao"]) for y in d["dong_mau"][1]["hang"]], [(20000, 5, None), (21000, 5, 700)])
        for c, gmv, qc in (("p1", 30000, 1600), ("p2", 32000, 1500)):
            y = self.tra(ds, c)
            s, = y["theo_shop"]
            self.assertEqual((y["cau"], s["gmv"]["so"], s["so_don"], s["quangcao"]["so"]), ([], gmv, 9, qc), c)
        y = self.tra(ds, "de_cho")
        s, = y["theo_shop"]
        self.assertEqual((y["cau"], s["gmv"], s["quangcao"]["so"]), ([], None, 700), "quảng cáo ngày 16 chỉ có ở 01 bảng, không trùng")

    def test_hai_trang_trung_quang_cao_chua_ro_loai(self):
        """02 trang ghi cùng số bán, cột "Quảng cáo" chưa rõ loại lệch 01 ngày: 01 câu chọn trang, không có nút cộng; để chờ thì chỉ quảng cáo ngày lệch chờ (QĐ926, QĐ930, QĐ956)."""
        k, td = {"cot": [*COT, GMAX]}, lambda ten: [*TD, ten]
        ds = lambda cuoi, ten="Quảng cáo (RM)", gmv=0: [td(ten), *([f"{15 + n}/12/2026", "Shop A", 100 * n + 100 + gmv, 4, q] for n, q in enumerate((5, 6, cuoi)))]
        for ten in ("Quảng cáo (RM)", "Quảng cáo"):
            tep = (("A", ds(9), k), ("B", ds(11, ten), k))
            q, = self.xem(*tep)["cau"]
            self.assertEqual((q["id"], q["dulieu"]["nhom"], [c["ma"] for c in q["chon"]], q["dulieu"]["ngay_lech"]), ("CH16::bang:ca:1", "ca_hai", ["p1", "p2", "de_cho"], 1))
            for c, qc in (("p1", 2000), ("p2", 2200), ("de_cho", 1100)):
                y = self.tra(tep, c)
                s, = y["theo_shop"]
                self.assertEqual((y["cau"], s["gmv"]["so"], s["so_don"], s["quangcao"]["so"], y["duoc_ghi"]), ([], 60000, 12, qc, True), c)
        ma = lambda *t: [q["id"] for q in self.xem(*t)["cau"]]
        chi = lambda cuoi, ten="Quảng cáo (RM)": ([["Ngày", "Shop", ten], *([f"{15 + n}/12/2026", "Shop A", q] for n, q in enumerate((5, 6, cuoi)))], {"cot": [*COT[:2], GMAX | {"cot": "C"}]})
        self.assertEqual(ma(("A", *chi(9)), ("B", *chi(11))), ["CH2::quangcao"], "02 trang chỉ có quảng cáo: như cũ")
        self.assertEqual(ma(("A", ds(9, "Quảng cáo trong sàn"), k), ("B", ds(11, "Quảng cáo ngoài sàn"), k)), ["CH2::quangcao", "CH16::bang:1"], "khác tên cột thì chưa chắc là 01 khoản")
        hai = [[*TD, "Quảng cáo trong sàn", "Quảng cáo ngoài sàn"], *([f"{15 + n}/12/2026", "Shop A", 100, 4, 5, 7] for n in range(3))]
        self.assertEqual(ma(("A", hai, {"cot": [*COT, GMAX, GMAX | {"cot": "F", "truong": "qc_cads"}]})), ["CH2::quangcao"], "02 cột quảng cáo trong 01 bảng: như cũ")

    def test_hai_loai_trung_khac_bang_thi_hai_cau(self):
        k, td = {"cot": [*COT, GMAX]}, [*TD, "GMV Max"]
        ads = ("Ads", [["Ngày", "Shop", "GMV Max (RM)"], ["15/12/2026", "Shop A", 6]], {"cot": [*COT[:2], GMAX | {"cot": "C"}]})
        x = self.xem(("A", [td, ["15/12/2026", "Shop A", 100, 4, 9]], k), ("B", [td, ["15/12/2026", "Shop A", 110, 4, 8]], k), ads)
        self.assertEqual([(q["id"], q["dulieu"]["nhom"], len(q["dulieu"]["bang"])) for q in x["cau"]], [("CH16::bang:1", "banhang", 2), ("CH16::bang:qc:1", "quangcao", 3)])

    def test_ca_hai_loai_trung_trong_mot_bang(self):
        """QĐ930: 02 câu riêng, để doanh số cộng mà quảng cáo chép ở cả 02 hàng chỉ lấy 01 lần. Quảng cáo 02 hàng bằng nhau thì không gợi ý cộng, dù khớp tổng cuối bảng."""
        k, td = {"cot": [*COT, GMAX]}, [*TD, "GMV Max"]
        ds = (("T", [td, ["15/12/2026", "Shop A", 10, 1, 5], ["15/12/2026", "Shop A", 20, 2, 5], ["Tổng", None, 30, 3, 10]], k | TONG),)
        self.assertEqual([(q["id"], q["dulieu"]["nhom"], [c["ma"] for c in q["chon"] if c["goiy"]]) for q in self.xem(*ds)["cau"]],
                         [("CH16::hang:1", "banhang", ["cong"]), ("CH16::hang:qc:1", "quangcao", [])])
        for chon, so in ((("cong", "cong"), (3000, 3, 1000)), (("dau", "dau"), (1000, 1, 500)), (("cong", "dau"), (3000, 3, 500))):
            with self.subTest(chon):
                y = self.tra(ds, *chon)
                s, = y["theo_shop"]
                self.assertEqual((y["cau"], s["gmv"]["so"], s["so_don"], s["quangcao"]["so"]), ([], *so))

    def test_trung_ma_khong_co_o_tien(self):
        """02 hàng cùng ngày chỉ có số đơn: hỏi như thường, không vỡ (CDA soát 5fd9c9a)."""
        ds = (("T", [TD, ["15/12/2026", "Shop A", None, 3], ["15/12/2026", "Shop A", None, 4]], {}),)
        for c, n in (("dau", 3), ("cuoi", 4), ("cong", 7)):
            y = self.tra(ds, c)
            self.assertEqual((y["cau"], y["theo_shop"][0]["so_don"]), ([], n))

    def test_ngay_cuoi_thang_la_ten_cua_thang(self):
        """Tổng tháng ghi bằng ngày cuối tháng: hỏi như ngày 01, không dồn vào 01 ngày (CDA, QĐ35)."""
        x = self.xem(("T", [TD, ["2026-10-31", "Shop A", 100, 4], ["2026-11-30", "Shop A", 100, 4]], {}))
        self.assertEqual([(q["ma"], q["ly"]) for q in x["cau"]], [("CH5", "thang")])
        self.assertEqual(self.xem(("T", [TD, ["2026-11-30", "Shop A", 100, 4], ["2026-12-01", "Shop A", 100, 4]], {}))["cau"], [])
        for v, kq in ((46356, "2026-11"), (46327, "2026-11"), (46355, "2026-11-29"), (46081.5, "2026-02-28 12:00:00")):
            self.assertEqual(docchu._so_ra_ngay(str(v), False, True), kq)

    def test_khac_loai_so_khong_phai_trung(self):
        ds = (("Bán", [TD, ["15/12/2026", "Shop A", 100, 4]], {}),
              ("Hủy", [["Ngày", "Shop", "Giá trị hủy (RM)"], ["15/12/2026", "Shop A", 3]], {"cot": [*COT[:2], {"cot": "C", "truong": "giatri_huy", "kieu": "tien"}]}))
        self.assertEqual(self.xem(*ds)["cau"], [])

    def test_bon_bang_hoi_tiep_khong_lap(self):
        """Bảng đã chọn không có số của một ngày: hỏi tiếp giữa các bảng còn lại, không hỏi lại ngày đã xong."""
        h = lambda n, v: [f"{n}/12/2026", "Shop A", v, 1]
        ds = (("A", [TD, h(15, 1)], {}), ("B", [TD, h(15, 2), h(16, 3)], {}), ("C", [TD, h(15, 4), h(16, 5)], {}))
        x = self.tra(ds, "p1")
        q, = x["cau"]
        self.assertEqual((q["id"], [c["ma"] for c in q["chon"]], q["dulieu"]["so_ngay"]), ("CH16::bang:2", ["p2", "p3", "de_cho"], 1))
        self.assertEqual(self.so(self.tra(ds, "p1", "p3"), "gmv"), [("2026-12-15", 1), ("2026-12-16", 5)])

    def test_hai_cach_gop_thi_hoi_rieng(self):
        """Bảng 1, 3 cùng ngày; bảng 2, 4 cùng ngày khác: không đoán bảng nào đi với bảng nào, mỗi nhóm ngày 01 câu (CDA soát 5fd9c9a)."""
        a, b = ["15/11/2026", "Shop A", 100, 4], ["15/12/2026", "Shop A", 200, 5]
        ds = tuple((t, [TD, h], {}) for t, h in (("Nháp 1", a), ("Nháp 2", b), ("Chốt 1", a), ("Chốt 2", b)))
        x = self.xem(*ds)
        self.assertEqual([[(y["ma"], y["trang"]) for y in q["dulieu"]["bang"]] for q in x["cau"]], [[("p1", ["Nháp 1"]), ("p3", ["Chốt 1"])], [("p2", ["Nháp 2"]), ("p4", ["Chốt 2"])]])
        y = self.tra(ds, "p1", "p4")
        self.assertEqual((y["cau"], self.so(y, "gmv"), y["duoc_ghi"]), ([], [("2026-11-15", 100.0), ("2026-12-15", 200.0)], True))
        x = self.xem(*ds, ("Gộp", [TD, a, b], {}))
        self.assertEqual([y["trang"] for y in x["cau"][0]["dulieu"]["bang"]], [["Nháp 1"], ["Nháp 2"], ["Chốt 1"], ["Chốt 2"], ["Gộp"]], "có trang gộp cũng không tự ghép")

    def test_trung_giua_bang_truoc_trong_bang_sau(self):
        """Mỗi bảng 01 câu riêng: bảng ghi nhiều hàng một ngày thì cộng, bảng dán lặp thì lấy 01."""
        h = lambda n, v: [f"{n}/12/2026", "Shop A", v, 1]
        ds = (("A", [TD, h(15, 1), h(15, 2)], {}), ("Gộp", [TD, h(15, 3)], {}), ("Hủy", [["Ngày", "Shop", "Giá trị hủy (RM)"], *[["16/12/2026", "Shop A", 5]] * 2], {"cot": [*COT[:2], {"cot": "C", "truong": "giatri_huy", "kieu": "tien"}]}))
        x = self.xem(*ds)
        self.assertEqual([q["id"] for q in x["cau"]], ["CH16::bang:1", "CH16::hang:3"])
        y = self.tra(ds, "p1")
        self.assertEqual(sorted(q["id"] for q in y["cau"]), ["CH16::hang:1", "CH16::hang:3"])
        z = self.tra(ds, "p1", "cong", "dau")
        self.assertEqual((z["cau"], self.so(z, "gmv", "giatri_huy")), ([], [("2026-12-15", 3, None), ("2026-12-16", None, 5)]))

    def test_hai_loai_tien(self):
        """02 bảng cùng ngày ghi 02 loại tiền: hỏi, số ở mỗi nút theo loại tiền của bảng đó."""
        k = {"tien_ma": {"ma": "MYR", "o": "C1"}}, {"tien_ma": {"ma": "VND", "o": "C1"}}
        ds = (("MY", [TD, ["15/12/2026", "Shop A", 100, 4]], k[0]), ("VN", [["Ngày", "Shop", "GMV (VND)", "Số đơn"], ["15/12/2026", "Shop A", 550000, 4]], k[1]))
        q = self.xem(*ds)["cau"][0]
        self.assertEqual((q["ma"], [c["ketqua"] and c["ketqua"]["gmv"] for c in q["chon"]]), ("CH16", [[{"tien": "MYR", "so": 10000}], [{"tien": "VND", "so": 550000}], None]))

    def test_doi_so_thi_hoi_lai(self):
        ds = lambda v: (("T", [TD, ["15/12/2026", "Shop A", 100, 4], ["15/12/2026", "Shop A", v, 1]], {}),)
        x = self.xem(*ds(20))
        q, = x["cau"]
        tl = {q["id"]: {"chon": "cong", "them": None, "dau": q["dau"]}}
        self.assertEqual((self.xem(*ds(20), tl=tl)["cau"], [q["ma"] for q in self.xem(*ds(21), tl=tl)["cau"]]), ([], ["CH16"]))

    def test_cong_khi_hang_dau_trong_tien(self):
        """Hàng đầu chỉ có số đơn, hàng sau có GMV: cộng lại vẫn còn loại tiền để ghi."""
        ds = (("T", [TD, ["2026-12-10", "Shop A", None, 3], ["2026-12-10", "Shop A", 40, 4]], {}),)
        y = self.tra(ds, "cong")
        s, = y["theo_shop"]
        self.assertEqual((s["gmv"], s["so_don"], y["duoc_ghi"]), ({"tien": "MYR", "so": 4000}, 7, True))

    def test_ngay_la_ten_cua_thang_hay_tuan(self):
        """QĐ35: cột toàn ngày 01 của nhiều tháng, hoặc cách nhau đúng 07 ngày, có thể là số cả kỳ: hỏi, không dồn vào 01 ngày."""
        h = lambda *ngay, shop="Shop A": [[n, shop, 100, 4] for n in ngay]
        for ngay, ly in ((("2026-10-01", "2026-11-01", "2026-12-01"), "thang"), (("2026-11-23", "2026-11-30", "2026-12-07"), "tuan")):
            ds = (("T", [TD, *h(*ngay)], {}),)
            q, = self.xem(*ds)["cau"]
            self.assertEqual((q["id"], q["ly"], [c["ma"] for c in q["chon"]], q["so_dong"], q["dulieu"]["kieu"], q["dulieu"]["so_ngay"], bool(q["dau"])), (f"CH5::1:{ly}", ly, ["dung", {"thang": "thang", "tuan": "tuan_dau"}[ly], "de_cho"], 3, ly, 3, True))
            y = self.tra(ds, "dung")
            self.assertEqual((y["cau"], y["so_dong"], y["duoc_ghi"]), ([], 3, True))
            y = self.tra(ds, "de_cho")
            self.assertEqual((y["cau"], y["theo_shop"], y["duoc_ghi"]), ([], [], False))
        for ngay in (("2026-11-23", "2026-11-30"), ("2026-11-01", "2026-11-08", "2026-11-22"), ("2026-10-01", "2026-10-08", "2026-10-29", "2026-11-15")):
            with self.subTest(ngay):
                self.assertEqual([q["ly"] for q in self.xem(("T", [TD, *h(*ngay)], {}))["cau"]], ["tuan"])
        for ngay in (("2026-12-01",), ("2026-12-01", "2026-12-02"), ("2026-11-23", "2026-12-07"), ("2026-11-23", "2026-11-30", "2026-12-08"), ("2026-10-01", "2026-11-08", "2026-12-15")):
            with self.subTest(ngay):
                self.assertEqual(self.xem(("T", [TD, *h(*ngay)], {}))["cau"], [])
        x = self.xem(("T", [TD, *h("2026-11-23", "2026-11-30", "2026-12-07"), *h("2026-12-07", "2026-12-08", shop="Shop B")], {}))
        self.assertEqual([(q["ly"], q["so_dong"]) for q in x["cau"]], [("tuan_shop", 3)], "xét cả cột ngày của bảng: có shop ghi theo ngày thì chỉ hỏi riêng Shop A")
        x = self.xem(("T", [TD, *h("2026-11-23", "2026-11-30"), *h("2026-12-07", shop="Shop B")], {}))
        self.assertEqual([(q["ly"], q["so_dong"]) for q in x["cau"]], [("tuan", 3)], "mỗi shop thiếu vài tuần vẫn nhận ra")
