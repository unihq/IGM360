"""Bài kiểm 0.12.4 T124-05 – tìm tệp bộ não theo Tên / Nội dung (bản vẽ QĐ842 chip Tên · Nội dung; Kehoach T124-05 "tìm trang
Files"; CPO 11/12 điểm 2): `GET /api/bonao/{ma}/tep/tim?q=&kieu=ten|noidung`. Chỉ Chủ (QĐ483); 0 bảng; không đọc tên bắt đầu
"." / "_" (`.git`, `_nhatky-hoc`, `_caytep.json`); liên kết tượng trưng không theo; tệp > 1 MB bỏ qua (0 mạng, dữ liệu tạm).
"""
import os
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import caytep


class KiemT12405c(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.c = self.khach("chu")
        self.goc = self.dl / "bonao" / "chung"
        (self.goc / "Quy_trinh").mkdir(exist_ok=True)
        (self.goc / "Quy_trinh" / "Kiem_kho.md").write_text("# Kiểm kho\nĐếm hàng tồn mỗi thứ Hai\n", encoding="utf-8")
        (self.goc / "Ghi_chu.md").write_text("Giá vốn tăng tháng 12\nPhí sàn mới\n", encoding="utf-8")
        (self.goc / "_nhatky-hoc").mkdir(exist_ok=True)
        (self.goc / "_nhatky-hoc" / "a.md").write_text("Phí sàn mới", encoding="utf-8")

    def tim(self, q, kieu, c=None):
        return (c or self.c).get("/api/bonao/chung/tep/tim", params={"q": q, "kieu": kieu})

    def test_theo_ten(self):
        r = self.tim("kiem kho", "ten")          # không dấu, nhiều từ
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([(x["duong"], x["khop"]) for x in r.json()["muc"]], [("Quy_trinh/Kiem_kho.md", "ten")])
        self.assertEqual(self.tim("zzz", "ten").json()["muc"], [])

    def test_theo_noi_dung(self):
        ds = self.tim("phí sàn", "noidung").json()["muc"]
        self.assertEqual([(x["duong"], x["dong"], x["khop"]) for x in ds], [("Ghi_chu.md", 2, "noidung")])   # 0 tệp "_"
        self.assertIn("Phí sàn mới", ds[0]["trich"])
        self.assertEqual(self.tim("Kiem_kho", "noidung").json()["muc"], [])    # Nội dung không khớp tên

    def test_bo_qua(self):
        (self.goc / "Lon.md").write_bytes(b"phi san " * 200_000)                # > 1 MB
        try:
            os.symlink(self.goc / "Ghi_chu.md", self.goc / "Lienket.md")
        except OSError:
            pass
        self.assertEqual([x["duong"] for x in self.tim("phi san", "noidung").json()["muc"]], [])
        self.assertEqual([x["duong"] for x in self.tim("Phí sàn", "noidung").json()["muc"]], ["Ghi_chu.md"])

    def test_sai_va_quyen(self):
        self.assertEqual(self.tim("", "ten").json()["muc"], [])
        self.assertEqual(self.tim("a", "khac").status_code, 400)
        self.assertEqual(self.tim("a" * 201, "ten").status_code, 400)
        self.assertEqual(self.c.get("/api/bonao/khongco/tep/tim", params={"q": "a", "kieu": "ten"}).status_code, 404)
        self.assertEqual(self.tim("a", "ten", self.khach("nhanvien")).status_code, 403)

    def test_tran(self):
        for i in range(caytep.TIM_TOIDA + 5):
            (self.goc / f"Phi_{i:03d}.md").write_text("x", encoding="utf-8")
        d = self.tim("phi", "ten").json()
        self.assertEqual((len(d["muc"]), d["con"]), (caytep.TIM_TOIDA, True))


    # Trần tổng (CPO 12/12, CDA 6.37.37): quá số tệp / số byte / thời gian → dừng, trả kết quả đã có + con = True
    def test_tran_tong(self):
        from unittest import mock
        for i in range(6):
            (self.goc / f"Phi_san_{i}.md").write_text("phí sàn " * 50, encoding="utf-8")
        with mock.patch.object(caytep, "TIM_SO_TEP", 3):
            d = self.tim("phí sàn", "noidung").json()
            self.assertEqual((len(d["muc"]) <= 3, d["con"]), (True, True))
        with mock.patch.object(caytep, "TIM_BYTE", 10):
            d = self.tim("phí sàn", "noidung").json()
            self.assertEqual((len(d["muc"]), d["con"]), (1, True))
        with mock.patch.object(caytep, "TIM_GIAY", -1.0):
            d = self.tim("phi", "ten").json()
            self.assertEqual((d["muc"], d["con"]), ([], True))
        self.assertEqual(self.tim("phí sàn", "noidung").json()["con"], False)


    def test_tran_byte_that(self):
        """QA, CDA 6.37.38: trần TIM_BYTE đếm byte trên đĩa, không đếm ký tự; dòng CRLF vẫn đếm như read_text."""
        import pathlib
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            g = pathlib.Path(d)
            for i in range(3):
                (g / f"a{i}.md").write_bytes(("x\r\n" + "phí sàn " * 50).encode("utf-8"))   # 403 ký tự, 504 byte
            with mock.patch.object(caytep, "_goc", lambda ma, t: g), mock.patch.object(caytep, "TIM_BYTE", 450):
                kq = caytep.tim("chung", "phí sàn", "noidung")
        self.assertEqual((len(kq["muc"]), kq["con"]), (1, True))   # đếm ký tự (403 ≤ 450) sẽ đọc thêm tệp thứ 02
        self.assertEqual(kq["muc"][0]["dong"], 2)

    def test_tep_so_chi_chu_muc(self):
        """CDO S6: tìm Nội dung trong tệp sổ – trích từ chữ của mục, không lộ ^tt-…, dotin / coich / cohai, [loai], @…, #…;
        dòng = dòng đầu của mục; khớp chỉ ở ký hiệu thì không ra kết quả; tệp sổ ở thư mục con tìm như tệp thường."""
        from maychu.dulieu import trithuc
        m1 = trithuc.Muc(loai="quyetdinh", noidung="Dừng nhập hàng A", ma="qd-00001", nhan=["mang/kd"], nguon="anh", tu="2026-12-01")
        m2 = trithuc.Muc(loai="quyetdinh", noidung="Đối chiếu tồn kho mỗi thứ Hai trước khi chốt đơn", ma="qd-00002", nhan=["mang/kv"],
                         nguon="anh", tu="2026-12-01", khoa=True, luongui=True)
        (self.goc / "quyetdinh.md").write_text("# Quyết định\n" + trithuc.viet_muc(m1) + "\n" + trithuc.viet_muc(m2) + "\n", encoding="utf-8")
        ds = [x for x in self.tim("đối chiếu", "noidung").json()["muc"] if x["duong"] == "quyetdinh.md"]
        self.assertEqual(len(ds), 1)
        self.assertEqual((ds[0]["dong"], ds[0]["trich"]), (4, "Đối chiếu tồn kho mỗi thứ Hai trước khi chốt đơn"))
        for x in ("^qd-", "dotin", "cohai", "[quyetdinh]", "@", "#mang"):
            self.assertNotIn(x, ds[0]["trich"])
        self.assertFalse([x for x in self.tim("qd-00002", "noidung").json()["muc"] if x["duong"] == "quyetdinh.md"])
        self.assertFalse([x for x in self.tim("mang/kv", "noidung").json()["muc"] if x["duong"] == "quyetdinh.md"])
        self.assertTrue([x for x in self.tim("Quyết định", "noidung").json()["muc"] if x["duong"] == "quyetdinh.md"])   # dòng chữ thường
        (self.goc / "Quy_trinh" / "quyetdinh.md").write_text("cohai: 0 ^tt-1 đối chiếu", encoding="utf-8")
        d2 = [x for x in self.tim("đối chiếu", "noidung").json()["muc"] if x["duong"] == "Quy_trinh/quyetdinh.md"]
        self.assertEqual(d2[0]["dong"], 1)

if __name__ == "__main__":
    unittest.main()
