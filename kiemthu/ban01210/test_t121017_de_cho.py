"""T1210-17 (QĐ1124): hàng người nạp bảo để chờ vẫn chờ khi máy tính lại – đổi loại tiền, trả lời câu khác, tệp có ngày trùng số. Máy không tự chọn thay."""
import json
import unittest
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NenBang, T, bocuc, chon, hang, x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import doctep, xemso

GOC = [1203, 1450, 1697, 1311, 1522, 1788, 1933]
HOAN, TRUNG = "CH11::S1:huy_qua_gmv", "CH15::kho"


class KiemDeCho(NenBang):
    def nap_tep(self, ds, cot, ten, kieu="tien"):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": c, "truong": f, "kieu": z} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, (f, z) in zip(
                 "ABCDEF", (("ngay", "ngay"), ("shop", "chu"), ("tien_ma", "chu"), ("gmv", "tien"), ("so_don", "so"), (cot, kieu)))]}
        lo = self.lo_moi("\n".join([f"Ngày;Shop;Loại tiền;GMV;Số đơn;{ten}", *(";".join(map(str, h)) for h in ds)]).encode(), "a.csv")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def lam_moi(self):
        self.doCleanups()
        self.setUp()

    def tim_cau(self, m, i):
        return next(q for q in m["cau"] if q["id"] == i)

    def ngay_co(self, truong, tu="2026-12-01"):
        return sorted(y[1][-2:] for y in self.so_kho() if y[2] == truong and y[1] >= tu)

    def test_bam_de_cho_roi_doi_loai_tien(self):
        """Bấm "Để chờ" ở câu hủy, hoàn bất thường, rồi rõ loại tiền: câu có thêm hàng thì hỏi lại, máy không tự chọn "Đúng"."""
        for i, cot, ten, kieu, xau, truong in (("CH11::S1:huy_qua_don", "don_hoan", "Đơn hoàn", "so", 9, "don_hoan"), (HOAN, "giatri_hoan", "Hoàn", "tien", 5000, "gmv")):
            with self.subTest(i):
                self.lam_moi()
                ds = [["2026-12-10", "Shop A", "MYR", 1000, 5, xau], ["2026-12-11", "Shop A", "USD", 1100, 5, xau], *([f"2026-12-{n}", "Shop A", "MYR", 1200, 5, 1] for n in range(12, 19)),
                      ["2026-12-16", "Shop B", "USD", 1300, 5, 1], ["2026-12-17", "Shop B", "MYR", 1300, 5, 1]]
                lo = self.nap_tep(ds, cot, ten, kieu)
                self.xem(lo)
                m = self.tra(lo, i, "de_cho")
                for q in [q for q in m["cau"] if q["ma"] == "CH3" and not q["traloi"]]:
                    m = self.tra(lo, q["id"], "USD")
                self.assertEqual((self.tim_cau(m, i)["so_dong"], self.tim_cau(m, i)["traloi"], m["duoc_ghi"]), (2, None, False))
                m = self.tra(lo, i, "de_cho")
                self.assertEqual((self.tim_cau(m, i)["traloi"]["chon"], self.tim_cau(m, i)["traloi"]["boi"], m["duoc_ghi"]), ("de_cho", "nguoi", True))
                self.ghi(lo)
                self.assertFalse({"10", "11"} & set(self.ngay_co(truong)))
                self.assertIn("12", self.ngay_co(truong))

    def test_go_de_cho_mot_hang_roi_doi_loai_tien(self):
        """Gõ "hàng 4 để chờ, còn lại đúng", rồi rõ loại tiền: hàng 4 còn chờ, chỉ hỏi 02 hàng kia; sổ ra 2.653, không phải 4.350."""
        i = "CH11::S1:huy_qua_gmv"
        for cach in ("bam", "go"):
            with self.subTest(cach):
                self.lam_moi()
                lo = self.nap_tep([["2026-12-13", "Shop A", "MYR", 1203, 5, 1603], ["2026-12-14", "Shop A", "USD", 1450, 6, 1851], ["2026-12-15", "Shop A", "MYR", 1697, 7, 2099]], "giatri_huy", "Giá trị hủy")
                self.xem(lo)
                self.ap(lo, self.go(lo, "hàng 4 để chờ, còn lại đúng", tt(x("de_cho", hang(4)), chon("dung")), cau=i))
                m = self.tra(lo, "CH3::S1:USD", "USD")
                self.assertEqual((self.tim_cau(m, i)["so_dong"], self.tim_cau(m, i)["traloi"], m["duoc_ghi"]), (2, None, False))
                m = self.tra(lo, i, "dung") if cach == "bam" else self.ap(lo, self.go(lo, "đúng", tt(chon("dung")), cau=i))
                self.ghi(lo)
                self.assertEqual((self.ngay_co("gmv"), self.ngay_co("giatri_huy"), self.ngay_co("so_don")), (["13", "14"], ["13", "14"], ["13", "14", "15"]))
                self.assertEqual(sum(v[1] for y, v in self.so_kho().items() if y[2] == "gmv"), 265300)

    def ngay_trung(self):
        a = self.nap_tep([[f"2026-12-{3 + n:02}", "Shop A", "MYR", g, 5, 1] for n, g in enumerate(GOC)], "giatri_hoan", "Hoàn")
        self.xem(a)
        self.ghi(a)
        ds = [[f"2026-12-{12 + n:02}", "Shop A", "MYR", g, 5, 5000 if n == 1 else 1] for n, g in enumerate(GOC)]
        lo = self.nap_tep([*ds, ["2026-12-19", "Shop A", "MYR", 1400, 5, 6000], ["2026-12-20", "Shop A", "MYR", 1477, 5, 1]], "giatri_hoan", "Hoàn")
        return lo, self.xem(lo)

    def test_de_cho_khi_tep_co_ngay_trung_so(self):
        """Vừa bấm "Để chờ" mà ngay lượt đó câu có thêm hàng: đổi câu ngày trùng số thì máy không tự chọn "Đúng" (KT-01210-18)."""
        for dau in (("ghi",), ()):                       # có và không có bước chọn câu ngày trùng đầu tiên
            for cuoi in ("ghi", "bo", "thay"):
                with self.subTest(dau=dau, cuoi=cuoi):
                    self.lam_moi()
                    lo, m = self.ngay_trung()
                    for i, c in (*((TRUNG, c) for c in dau), ("CH11::S1:co", "de_cho"), (TRUNG, "bo"), (HOAN, "de_cho"), (TRUNG, cuoi)):
                        m = self.tra(lo, i, c)
                        if i == HOAN:
                            self.assertEqual((self.tim_cau(m, HOAN)["so_dong"], self.tim_cau(m, HOAN)["traloi"]), (2, None))
                    self.assertEqual((self.tim_cau(m, HOAN)["traloi"], m["duoc_ghi"]), (None, False))
                    kq = json.loads(doctep._doc_viec(lo, self.dl)[1])
                    self.assertEqual((kq["tra_loi"][xemso.MO_LAI]["ds"], "vua_bam" in kq), ([HOAN], False))      # chỉ câu bị rơi, không lưu câu ngày trùng
                    m = self.tra(lo, HOAN, "de_cho")
                    if any(q["id"] == "CH13::dong_mat" and not q["traloi"] for q in m["cau"]):
                        m = self.tra(lo, "CH13::dong_mat", "giu")
                    self.assertEqual((self.tim_cau(m, HOAN)["traloi"]["chon"], m["duoc_ghi"]), ("de_cho", True))
                    self.ghi(lo)
                    gmv = self.ngay_co("gmv", "2026-12-12")
                    self.assertFalse({"13", "19"} & set(gmv))
                    self.assertTrue({"12", "20"} <= set(gmv))

    def test_go_ten_shop_sau_khi_da_tra_loi_loai_tien(self):
        """Gõ tên shop làm câu loại tiền của mã lạ hết hàng: câu đó thôi hiện, câu vừa gõ vẫn được nhận."""
        g = doctep._shop
        p = mock.patch.object(doctep, "_shop", side_effect=lambda t: [s | ({"congty": None} if s["ma"] == "S2" else {}) for s in g(t)])
        p.start()
        self.addCleanup(p.stop)
        lo = self.nap_bang([["2026-12-13", "Shop A", 1203, 5, 1], ["2026-12-14", "Shop A", 1450, 6, 1], ["2026-12-15", "Shop B", 1697, 7, 1]], gmv="GMV", e="Hoàn")
        m = self.xem(lo)
        m = self.tra(lo, next(q["id"] for q in m["cau"] if q["ma"] == "CH3"), "MYR")
        t = self.go(lo, "là Shop A", tt(x("shop", shop="Shop A")), cau=next(q["id"] for q in m["cau"] if q["ma"] == "CH9"))
        self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None))
        self.assertTrue(self.ap(lo, t)["duoc_ghi"])


if __name__ == "__main__":
    unittest.main()
