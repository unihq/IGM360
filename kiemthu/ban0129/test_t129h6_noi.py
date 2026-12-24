"""T129-H6 (QĐ935, QĐ933): bước AI trả lời trước, chạy trong luồng nạp thật từ lúc bấm Đọc tới lúc ghi. AI giả, Drive giả, số giả, 0 mạng.

Chốt: có căn cứ thì 0 câu hỏi nhưng màn vẫn hiện AI hiểu là gì; không có căn cứ thì hỏi; câu người nạp đã trả lời hoặc đã bấm Đổi thì AI không đụng tới."""
import unicodedata
import unittest
from datetime import datetime
from unittest import mock

from kiemthu.ban0129 import test_t129h6_nhotien as nt
from kiemthu.ban0129.test_t129h2_doctep import LOI
from maychu.hethong import bocuc, congnap, doctep
from maychu.hethong.mohinh import bannhin, docgia, traloi

S = bannhin.TEN_CSV
ONHIN = "CÁC CÂU PHẢI TRẢ LỜI"


def y(chon, *cc, cau="c1", chac=True):
    return {"tra": [{"cau": cau, "chon": chon, "chac": chac, "can_cu": [{"o": o, "chu": c} for o, c in cc]}]}


def ct(*cot, dau=2):
    return {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
        "ten": "chính", "sheet": S, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [dau - 1], "hang_dau": dau,
        "cot": [{"cot": "ABCDEF"[i], "truong": f, "kieu": nt.KIEU.get(f, "tien")} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, f in enumerate(cot) if f]}]}


class Nen(nt.NenTien):
    def tep(self, dong, *tra, ten="a.csv", cu=False):
        """`cu` = cho dùng bố cục đã nhớ."""
        self.lo = self.lo_moi("\n".join(dong).encode(), ten)
        if cu:
            self.doc(self.lo, *tra)
        else:
            with mock.patch.object(bocuc, "tim", return_value=None):
                self.doc(self.lo, *tra)
        return self.xem(self.lo)

    def bai(self, tieu, *tra, gia=100, **k):
        """Tệp có 01 hàng chữ ở trên, không ghi loại tiền ở cột."""
        return self.tep([f"{tieu};;;", "Ngày;Shop;GMV;Số đơn", f"2026-12-01;Shop A;{gia};2", f"2026-12-02;Shop A;{gia + 5};2"], *tra, **k)

    def luot_tra_loi(self):
        return sum(ONHIN in g[0] for g in self.goi)


BA = ct(*nt.BA, dau=3)


class KiemTien(Nen):
    def test_ai_hieu_tien_ghi_o_tieu_de(self):
        x = self.bai("Số Malaysia", BA, y("MYR", ("A1", "Số Malaysia")))
        q = self.ch3(x)
        self.assertEqual((self.hoi(x), x["duoc_ghi"], len(self.goi)), ([], True, 2))
        self.assertEqual(q["ai"], {"chon": "MYR", "them": None, "can": "chu", "can_cu": [{"o": "A1", "chu": "Số Malaysia"}]})
        self.assertEqual(q["traloi"]["boi"], "ai")
        self.assertEqual(self.so("gmv"), {}, "chưa bấm Ghi thì chưa có số")
        self.ghi(self.lo)
        self.assertEqual(self.so("gmv")["S1", 1, "gmv"], 10_000)

    def test_khong_tinh_lai_thua(self):
        """Tệp to chép số lâu: đọc 01 lần, áp câu AI trả lời 01 lần, không chép thêm lần nào."""
        that = doctep.xemso.tinh
        with mock.patch.object(doctep.xemso, "tinh", side_effect=that) as m:
            x = self.bai("Số Malaysia", BA, y("MYR", ("A1", "Số Malaysia")))
        self.assertEqual((m.call_count, self.hoi(x), self.ch3(x)["ai"]["can"]), (2, [], "chu"))

    def test_tep_sau_ai_doc_lai_loai_tien(self):
        """Loại tiền AI đọc ở chữ của tệp này không nhớ thay cho tệp sau: tệp sau cùng bố cục, 0 lượt đọc, 01 lượt trả lời theo chữ của chính nó."""
        self.bai("Số Malaysia", BA, y("MYR", ("A1", "Số Malaysia")))
        self.ghi(self.lo)
        with mock.patch.object(bocuc, "tim", side_effect=self.cung_bo_cuc()):
            x = self.tep(["Số chưa rõ;;;", "Ngày;Shop;GMV;Số đơn", "2026-12-05;Shop A;100;2", "2026-12-06;Shop A;100;2"], {"tra": []}, ten="b.csv", cu=True)
        self.assertEqual((len(self.goi), self.luot_tra_loi(), [i[:4] for i in self.hoi(x)]), (1, 1, ["CH3:"]))

    def cung_bo_cuc(self):
        """Bố cục của tệp trước, bỏ qua chữ lạ ngoài bảng."""
        that, chu_la = bocuc.tim, bocuc._chu_la

        def tim(*a):
            with mock.patch.object(bocuc, "_chu_la", side_effect=lambda *b, **k: set()):
                return that(*a)
        self.addCleanup(setattr, bocuc, "_chu_la", chu_la)
        return tim

    def test_loai_tien_chua_ghi_duoc(self):
        """AI đọc ra THB: các hàng nằm chờ như tệp ghi rõ, 0 câu hỏi, 0 số được ghi; người nạp đổi lại được."""
        x = self.bai("Số Thái Lan", BA, y("THB", ("A1", "Số Thái Lan")))
        q = self.ch3(x)
        self.assertEqual((self.hoi(x), x["duoc_ghi"], q["ai"]["chon"], q["traloi"]["chon"]), ([], False, "THB", "THB"))
        b = next(b for b in x["bao"] if b["ma"] == "tien_chua_ghi")
        self.assertEqual((b["so"], b["them"]["dong"][0]["tien"]), (2, "THB"))
        self.assertNotIn("THB", [c["ma"] for c in q["chon"]])
        x = self.tl(x, "MYR", q["id"])
        self.assertEqual((self.hoi(x), x["duoc_ghi"]), ([], True))

    def test_nguoi_khong_gui_duoc_loai_tien_la(self):
        x = self.bai("Số", BA, {"tra": []})
        r = self.goi_api(self.lo, "traloi", {"cau": self.hoi(x)[0], "chon": "THB", "them": None})
        self.assertGreaterEqual(r.status_code, 400)

    def test_khac_loai_shop_khai_thi_hoi(self):
        """Ý của AI hiện kèm câu hỏi: chưa áp, `can` để trống, có lý do."""
        x = self.bai("Số Việt Nam", BA, y("VND", ("A1", "Số Việt Nam")))
        q = self.ch3(x)
        self.assertEqual((q["traloi"], q["ai"]["chon"], q["ai"]["can"], q["ai"]["ly"], q["ai"]["trai"]["vi"]), (None, "VND", None, "trai_so", "khac_khai"))

    def test_khong_chac_thi_chon_san(self):
        x = self.bai("Số Malaysia", BA, y("MYR", ("A1", "Số Malaysia"), chac=False))
        q = self.ch3(x)
        self.assertEqual((q["traloi"], q["ai"]["chon"], q["ai"]["chon_san"], q["ai"]["ly"]), (None, "MYR", True, "khong_chac"))


class KiemNguoi(Nen):
    def test_bam_doi_roi_doc_lai(self):
        """Người nạp bấm Đổi mà chưa chọn: câu mở lại; đọc lại tệp thì AI cũng không trả lời câu đó."""
        t = BA, y("MYR", ("A1", "Số Malaysia"))
        x = self.bai("Số Malaysia", *t)
        i = self.ch3(x)["id"]
        x = self.tl(x, None, i)
        self.assertEqual(self.hoi(x), [i])
        with mock.patch.object(bocuc, "tim", return_value=None):
            x = self.doc(self.lo, *t)
        self.assertEqual((self.hoi(x), self.luot_tra_loi()), ([i], 0))

    def test_doc_lai_giu_cau_nguoi(self):
        """Người nạp đã chọn để chờ: đọc lại tệp vẫn theo người, không gọi AI trả lời câu đó."""
        t = BA, y("MYR", ("A1", "Số Malaysia"))
        x = self.bai("Số Malaysia", *t)
        i = self.ch3(x)["id"]
        self.tl(x, "de_cho", i)
        with mock.patch.object(bocuc, "tim", return_value=None):
            x = self.doc(self.lo, *t)
        q = self.ch3(x)
        self.assertEqual((q["traloi"]["chon"], q["traloi"]["boi"], self.luot_tra_loi()), ("de_cho", "nguoi", 0))

    def doc_lai(self, *t):
        with mock.patch.object(bocuc, "tim", return_value=None):
            return self.doc(self.lo, *t)

    def test_doc_lai_loi_van_giu_cau_nguoi(self):
        """Đọc lại mà AI lỗi, rồi đọc lại lần nữa: câu người nạp đã chọn, đã bấm Đổi vẫn còn, AI không trả lời thay. Đã để loại tiền chờ thì số đơn, đơn hủy vẫn ghi được, 0 số tiền (QĐ956)."""
        t = BA, y("MYR", ("A1", "Số Malaysia"))
        for chon in ("de_cho", None):
            with self.subTest(chon):
                x = self.bai("Số Malaysia" + str(chon), *t, gia=300 if chon else 400)
                i = self.ch3(x)["id"]
                self.tl(x, chon, i)
                for _ in range(2):
                    self.assertEqual(self.doc_lai(LOI)["ly_do"], "ai_loi")
                x = self.doc_lai(*t)
                q = self.ch3(x)
                self.assertEqual(((q["traloi"] or {}).get("boi"), self.luot_tra_loi(), x["duoc_ghi"]), ("nguoi" if chon else None, 0, bool(chon)))
                self.assertEqual((q["traloi"] or {}).get("chon"), chon)
                if chon:
                    self.ghi(self.lo)
                    so = self.sql("Dulieu_Chinh", "SELECT ma_chiso, tien_ma, sotien_nguyente FROM chiso_shop WHERE lonap_id = ?", self.lo)
                    self.assertTrue(so)
                    self.assertEqual(({t for _, t, _ in so}, {s for *_, s in so}, {m for m, *_ in so} & {"gmv", "giatri_huy", "giatri_hoan"}), ({None}, {None}, set()))
                    self.assertIn("so_don", {m for m, *_ in so})
                    self.assertEqual(self.sql("Dulieu_Chinh", "SELECT count(*) FROM quangcao_tieu"), [(0,)])

    def test_doc_bi_cat_van_giu_cau_nguoi(self):
        """Máy chủ khởi động lại giữa lúc đọc lại: lô về chưa đọc, lần đọc sau vẫn theo câu người nạp."""
        t = BA, y("MYR", ("A1", "Số Malaysia"))
        x = self.bai("Số Malaysia", *t)
        i = self.ch3(x)["id"]
        self.tl(x, "de_cho", i)
        self.doc_lai(lambda: (congnap.don_khoi_dong(), LOI)[1])
        self.assertEqual(self.sql("Dulieu_Chinh", "SELECT trangthai FROM lonap WHERE id = ?", self.lo), [("moi",)])
        q = self.ch3(self.doc_lai(*t))
        self.assertEqual((q["traloi"]["chon"], q["traloi"]["boi"], self.luot_tra_loi()), ("de_cho", "nguoi", 0))

    def test_buoc_tra_loi_hong_thi_hoi_nguoi(self):
        with mock.patch.object(traloi, "tra_loi_truoc", side_effect=RuntimeError("x")):
            x = self.bai("Số Malaysia", BA)
        self.assertEqual((x["trangthai"], [i[:4] for i in self.hoi(x)], self.ch3(x)["ai"]), ("hoi", ["CH3:"], None))

    def test_thieu_truong_khong_goi_ai(self):
        """Tệp còn thiếu trường bắt buộc: chưa trả lời câu nào, không tốn thêm lượt."""
        self.bai("Số Malaysia", ct("ngay", None, "gmv", "so_don", dau=3))
        self.assertEqual(self.luot_tra_loi(), 0)

    def test_khong_cau_nao_giao_ai(self):
        """Chỉ có câu về tên shop: không tốn lượt AI."""
        x = self.tep(["Ngày;Shop;GMV (RM);Số đơn", "2026-12-01;Shop La;100;2"], ct(*nt.BA))
        self.assertEqual((len(self.goi), [i[:3] for i in self.hoi(x)]), (1, ["CH8"]))


class KiemTuan(Nen):
    HOI_MOT_NGAY = True

    def test_ten_tep_kem_o_ngay(self):
        """Căn cứ là 01 phần tên tệp, kèm chính ô ngày đang hỏi: tên tệp đủ làm căn cứ."""
        x = self.tep(["Ngày;Shop;GMV (RM);Số đơn", "2026-11-23;Shop A;7000;70"], ct(*nt.BA), y("tuan_dau", ("ten_tep", "Tuần 48"), ("A2", "2026-11-23")), ten="Bán hàng Tuần 48.csv")
        q, = x["cau"]
        self.assertEqual((self.hoi(x), q["ai"]["chon"], q["ai"]["can_cu"][0]), ([], "tuan_dau", {"o": "ten_tep", "chu": "Bán hàng Tuần 48.csv"}))

    def test_nua_tu_trong_ten_tep_khong_tinh(self):
        x = self.tep(["Ngày;Shop;GMV (RM);Số đơn", "2026-11-23;Shop A;7000;70"], ct(*nt.BA), y("tuan_dau", ("ten_tep", "Tuần 4")), ten="Bán hàng Tuần 48.csv")
        self.assertEqual(len(self.hoi(x)), 1)

    def test_o_ngay_mot_minh_thi_hoi(self):
        x = self.tep(["Ngày;Shop;GMV (RM);Số đơn", "2026-11-23;Shop A;7000;70"], ct(*nt.BA), y("tuan_dau", ("A2", "2026-11-23")))
        self.assertEqual(x["cau"][0]["ai"]["ly"], "can_cu_nguoc")


class KiemThangNguoc(Nen):
    def test_can_cu_ghi_thang(self):
        """Ô ghi tháng 12 mà chỉ cách đọc "ngày trước, tháng sau" đưa mọi ngày vào tháng 12: chọn ngược lại thì hỏi người, chọn đúng thì nhận."""
        k = ct(*nt.BA, dau=3)
        k["khoi"][0]["cot"][0].pop("kieu_ngay")
        for tieu, chon, ly in (("Số liệu tháng 12", "md", "can_cu_nguoc"), ("Số liệu tháng 12", "dm", None), ("Số liệu tháng 3", "dm", None), ("Bản in quý này", "md", None)):
            with self.subTest(tieu=tieu, chon=chon):
                x = self.tep([f"{tieu};;;", "Ngày;Shop;GMV (RM);Số đơn", "05/12/2026;Shop A;100;2", "06/12/2026;Shop A;105;2"], k, y(chon, ("A1", tieu)))
                q = next(q for q in x["cau"] if q["ma"] == "CH5")
                self.assertEqual((q["ai"]["chon"], q["ai"].get("ly"), bool(q["traloi"])), (chon, ly, ly is None))


class KiemBatThuong(Nen):
    def test_chi_dem_hang_se_ghi(self):
        """05/05 hàng sẽ ghi đều 0 đơn mà có tiền; các hàng trùng đã bỏ không làm mẫu số to lên: phải hỏi."""
        k = ["Ngày;Shop;GMV (RM);Số đơn"]
        k += [f"2026-12-0{n};Shop A;100;{d}" for n in range(1, 6) for d in (0, 2)]
        x = self.tep(k, ct(*nt.BA), {"tra": []})
        i = next(q["id"] for q in x["cau"] if q["ma"] == "CH16")
        self.assertEqual([j for j in self.hoi(self.tl(x, "dau", i)) if j.startswith("CH11")], ["CH11::S1:don_0"])
        self.assertEqual(self.hoi(self.tl(x, "cuoi", i)), [])


class KiemChu(unittest.TestCase):
    def test_chu_dong_la_don_vi(self):
        for s in ("GMV (đồng)", "GMV (nghìn đồng)", "Triệu đồng", "Đơn vị: đồng", "Đơn vị tính : Đồng", "ĐVT: đồng", "100 đồng", "đồng", "GMV\n(triệu\nđồng)", "đồng/đơn", "Đơn vị tính đồng Việt Nam", "VNĐ", "5₫", "5đ", "ngđ",
                  "GMV (Việt Nam đồng)", "Việt Nam đồng", "VN đồng", "đồng VN", "Loại tiền: đồng", "Loại tiền = đồng", "Đơn vị tiền tệ: đồng", "GMV - đồng", "1.200 đồng", "-1.200 đồng", "1,200 đồng", "Doanh thu triệu đồng",
                  "Tr. đồng", "Đơn vị: nghìn đồng.", "5,5 tỷ đồng", unicodedata.normalize("NFD", "GMV (Việt Nam đồng)")):
            with self.subTest(s):
                self.assertEqual(docgia.tien_trong(s), {"VND"})
        for s in ("Hợp đồng", "GMV đồng bộ", "Cộng đồng", "Đồng Nai", "Tháng 12 đồng bộ", "(hợp đồng)", "(đồng bộ)", "Shop Đồng Tháp",
                  "Hợp\nđồng", "Số hợp đồng: 5", "Đồng Nai - Đồng Tháp", "(Đồng phục)", "5 đồng hồ", "5 triệu đồng hồ", "Tháng 12 đồng", "Việt Nam đồng hành", "Đồng Việt Nam Shop", "GMV đồng", "ĐVT đồng"):
            with self.subTest(s):
                self.assertEqual(docgia.tien_trong(s), set())
        self.assertEqual(docgia.tien_trong("Giá trị hợp đồng (RM)"), {"MYR"})


class KiemGiu(Nen):
    def test_cot_ghi_dong_khong_thanh_tien_cua_shop(self):
        """QĐ50: shop khai MYR, đã có số cũ cùng cỡ, cột ghi "Việt Nam đồng": hỏi như cột ghi "VND", không tự điền MYR."""
        self.tep(["Ngày;Shop;GMV (RM);Số đơn", *(f"2026-11-{n:02d};Shop A;{100 + n};2" for n in range(1, 21))], ct(*nt.BA))
        self.ghi(self.lo)
        for so, ma in (("105", "CH14"), ("614250", "CH3")):
            for cot in ("GMV (VND)", "GMV (Việt Nam đồng)", "GMV (đồng)"):
                with self.subTest(cot, so=so):
                    x = self.tep([f"Ngày;Shop;{cot};Số đơn", f"2026-12-01;Shop A;{so};2", f"2026-12-02;Shop A;{so}1;2"], ct(*nt.BA))
                    self.assertEqual(([i.split(":")[0] for i in self.hoi(x)], x["duoc_ghi"], [q["ma"] for q in x["cau"] if (q["traloi"] or {}).get("chon") == "MYR"]), ([ma], False, []))

    def test_giu_viec_du_gio(self):
        """Việc đang đọc được giữ đủ lâu cho cả lượt đọc lẫn lượt trả lời."""
        self.bai("Số", BA, {"tra": []})
        (dau, den), = self.sql("Viecnen", "SELECT batdau_luc, giu_den FROM viecnen WHERE loai = 'doctep'")
        self.assertGreaterEqual((datetime.fromisoformat(den) - datetime.fromisoformat(dau)).total_seconds(), doctep.GIAY_AI * (doctep.LUOT_TOIDA + traloi.LUOT_TOIDA))


if __name__ == "__main__":
    unittest.main()
