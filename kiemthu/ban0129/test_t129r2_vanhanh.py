"""T129-R2: dải vận hành của màn Báo cáo điều hành, `GET /api/dieuhanh/vanhanh` (QĐ35, QĐ133). Số giả, 0 mạng."""
import unittest
from unittest import mock

from kiemthu.ban0129.khung_t129r import NenBaoCao
from maychu.dulieu import ketnoi


class KiemVanHanh(NenBaoCao):
    def setUp(self):
        super().setUp()
        self.c = self.khach("chu")

    def ghi(self, tep, cau, *ts):
        cn = ketnoi.mo(tep, self.dl)
        try:
            cn.execute(cau, ts)
        finally:
            cn.close()

    def tra(self):
        r = self.c.get("/api/dieuhanh/vanhanh")
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def do(self, i, luc, tyle):
        self.ghi("Nhatky", "INSERT INTO theodoi_maychu (id, luc, tyle_ocung) VALUES (?, ?, ?)", i, luc, tyle)

    def sao(self, i, luc, kq, loai="hangngay"):
        self.ghi("Nhatky", "INSERT INTO saoluu (id, loai, chup_luc, ketqua) VALUES (?, ?, ?, ?)", i, loai, luc, kq)

    def gia(self, i, ngay, cu=0, goc=None, tygia=5850000000):
        self.ghi("Dulieu_Chinh", "INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu, ngay_giagoc) VALUES (?, 'MYR/VND', 'mua_chuyenkhoan', ?, ?, 'VCB', ?, ?)", i, ngay, tygia, cu, goc)

    def test_chua_co_gi(self):
        self.assertEqual(self.tra(), {"ocung": None, "saoluu": None, "cuacho": 0, "tygia": None, "ai": 0})

    def test_quyen(self):
        r = self.khach("nhanvien").get("/api/dieuhanh/vanhanh")
        self.assertEqual((r.status_code, r.json()), (403, {"detail": {"loi": "khong_quyen"}}))

    def test_o_cung(self):
        self.do("a", "2026-12-22T07:00:00+07:00", 9000)
        self.do("b", "2026-12-22T08:00:00+07:00", 4249)
        self.assertEqual(self.tra()["ocung"], {"tyle": 42, "luc": "2026-12-22T08:00:00+07:00", "muc": "tot"})
        self.do("c", "2026-12-22T09:00:00+07:00", 7000)
        self.assertEqual(self.tra()["ocung"]["muc"], "tot", "bằng ngưỡng thì chưa báo")
        self.do("d", "2026-12-22T10:00:00+07:00", 7100)
        self.assertEqual(self.tra()["ocung"], {"tyle": 71, "luc": "2026-12-22T10:00:00+07:00", "muc": "canhbao"})
        with mock.patch("maychu.hethong.caidat.thongso.doc_mot", return_value="80"):
            self.assertEqual(self.tra()["ocung"]["muc"], "tot")
        self.do("e", "2026-12-22T11:00:00+07:00", None)
        self.assertIsNone(self.tra()["ocung"], "lần đo mới nhất không có số thì không lấy số cũ thay")

    def test_sao_luu(self):
        self.sao("a", "2026-12-21T02:00:00+07:00", "loi")
        self.sao("b", "2026-12-22T02:00:00+07:00", "xong_tren_may")
        self.sao("c", "2026-12-22T09:00:00+07:00", "loi", "truoc_capnhat")
        self.assertEqual(self.tra()["saoluu"], {"ketqua": "dat", "luc": "2026-12-22T02:00:00+07:00"})
        self.sao("d", "2026-12-22T02:00:00+07:00", "loi")
        self.sao("e", "2026-12-22T02:00:00+07:00", "xong_tren_may")
        self.assertEqual(self.tra()["saoluu"], {"ketqua": "loi", "luc": "2026-12-22T02:00:00+07:00"}, "01 tệp lỗi là cả lượt lỗi")

    def test_cua_cho_cung_so_voi_menu(self):
        for i, t in enumerate(("moi", "choduyet", "daxuly", "hoantac")):
            self.ghi("Dulieu_Chinh", "INSERT INTO cuacho (id, trangthai) VALUES (?, ?)", str(i), t)
        self.assertEqual(self.tra()["cuacho"], 2)
        self.assertEqual(self.c.get("/api/demso").json()["cuacho"], 2)

    def test_ty_gia(self):
        self.gia("a", "2026-12-20")
        self.assertEqual(self.tra()["tygia"], {"ngay": "2026-12-20", "la_giacu": False})
        self.gia("b", "2026-12-22", 1, "2026-12-20")
        self.assertEqual(self.tra()["tygia"], {"ngay": "2026-12-20", "la_giacu": True}, "giá chép lại: ghi ngày của giá gốc")
        self.gia("c", "2026-12-23")
        self.assertEqual(self.tra()["tygia"], {"ngay": "2026-12-23", "la_giacu": False})

    def test_viec_ai(self):
        for i, (t, ai) in enumerate((("dangchay", 1), ("dangchay", 0), ("xong", 1), ("tao", 1))):
            self.ghi("Viecnen", "INSERT INTO viecnen (id, trangthai, goi_ai) VALUES (?, ?, ?)", str(i), t, ai)
        self.assertEqual(self.tra()["ai"], 1)


if __name__ == "__main__":
    unittest.main()
