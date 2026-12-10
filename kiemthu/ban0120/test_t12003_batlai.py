"""Bài kiểm 0.12.0 T120-03 (QĐ803, QĐ807; chữ CDO Chu_0120 dòng 3–6 cột A): thẻ tài khoản "Hãng khóa" + nút "Bật lại".

Phân biệt "Hãng khóa" / "Đã gỡ" bằng 0 cột mới: cả 02 có G06 `trangthai = 'ngung'`; "Hãng khóa" còn tin chuông D03
`tk_khoa:<mã nguồn>` đang mở (`khoa_tk.dang_khoa`), "Đã gỡ" thì không (Gỡ tài khoản đóng tin đó).

Hợp đồng 02 đầu (QĐ738 (1)):
- `GET /api/mohinh`: thẻ gói `goi.<claude|chatgpt>[]` và `nguon[]` thêm khóa `hang_khoa` = giờ ngắt (chuỗi giờ lưu) | null.
  Tài khoản đang "Hãng khóa" vẫn có trong `goi.*` (đã gỡ thì không, như cũ).
- `POST /api/mohinh/batlai` thân {"ma": "<mã nguồn G06>"} → 200 {"ok": true, "ma", "taikhoan": <số | null>};
  403 {"ma": "chi_chu"} khi không phải Chủ; 409 {"ma": "khong_khoa"} khi tài khoản không đang "Hãng khóa".
  F04 `mohinh` / `batlai` kèm người bấm. Bật lại giữ `uutien` (đứng nguyên chỗ trong thứ tự dùng), đóng tin chuông.
CLI giả, 0 lượt AI thật.
"""
import re
import unittest
from unittest import mock
from pathlib import Path

from kiemthu.ban0120.test_t12002_ngat_tk import CAU_KHOA, NenKhoa
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import dangnhap_goi as dg
from maychu.hethong.mohinh import khoa_tk

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}


class KiemMayChu(NenKhoa):
    def the(self, goi="claude"):
        return {x["ma"]: x for x in dg.tinh_hinh_goi()[goi]}

    def test_the_hang_khoa_va_da_go(self):
        khoa_tk.ngat("goi_claude_02", CAU_KHOA)
        t = self.the()
        self.assertIn("goi_claude_02", t)                                    # bị khóa: thẻ vẫn hiện
        self.assertTrue(t["goi_claude_02"]["hang_khoa"])
        self.assertIsNone(t["goi_claude_01"]["hang_khoa"])
        ng = {n["ma"]: n for n in dg.danh_sach()}
        self.assertTrue(ng["goi_claude_02"]["hang_khoa"])
        self.assertIsNone(ng["goi_claude_01"]["hang_khoa"])
        with mock.patch.object(dg, "_dang_xuat", return_value=True), \
                mock.patch.object(dg, "trang_thai", return_value={"da_noi": False}):
            self.assertTrue(dg.go("claude", 2)["ok"])                         # gỡ → đóng tin, thành "Đã gỡ"
        self.assertEqual(khoa_tk.dang_khoa(), {})
        self.assertEqual(self.chuong(), [])
        self.assertNotIn("goi_claude_02", self.the())

    def test_bat_lai_giu_uutien(self):
        khoa_tk.ngat("goi_claude_01", CAU_KHOA)
        kq = khoa_tk.bat_lai("goi_claude_01", "nguoi-chu")
        self.assertEqual(kq, {"ok": True, "ma": "goi_claude_01", "taikhoan": 1})
        self.assertEqual(self.tt("goi_claude_01"), ("dung", 1))
        self.assertEqual((khoa_tk.dang_khoa(), self.chuong()), ({}, []))
        self.assertEqual(khoa_tk.bat_lai("goi_claude_01", "nguoi-chu"), {"loi": "khong_khoa"})
        self.assertEqual(khoa_tk.bat_lai("goi_claude_02", "nguoi-chu"), {"loi": "khong_khoa"})   # đang dùng
        cn = ketnoi.mo("Nhatky")
        try:
            f = cn.execute("SELECT thamso_tomtat, nguoi_id FROM nhatky_thaotac WHERE congcu = 'mohinh' AND lenhcon = 'batlai'").fetchall()
        finally:
            cn.close()
        self.assertEqual(f, [("goi_claude_01", "nguoi-chu")])

    def test_da_go_khong_bat_lai_duoc(self):
        cn = ketnoi.mo("Viecnen")
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE ma = 'goi_claude_02'")
        finally:
            cn.close()
        self.assertEqual(khoa_tk.bat_lai("goi_claude_02", "nguoi-chu"), {"loi": "khong_khoa"})
        self.assertEqual(self.tt("goi_claude_02")[0], "ngung")

    def test_dang_nhap_lai_dong_tin(self):
        khoa_tk.ngat("goi_claude_02", CAU_KHOA)
        dg.ghi_nguon("claude", 2)
        self.assertEqual(self.tt("goi_claude_02")[0], "dung")
        self.assertEqual((khoa_tk.dang_khoa(), self.chuong()), ({}, []))

    def test_bat_lai_roi_khoa_lai(self):   # "Hãng còn khóa thì phần mềm ngắt lại" (Chu_0120 dòng 6)
        khoa_tk.ngat("goi_claude_01", CAU_KHOA)
        khoa_tk.bat_lai("goi_claude_01", "nguoi-chu")
        self.assertTrue(khoa_tk.ngat("goi_claude_01", CAU_KHOA))
        self.assertEqual((len(self.f04()), len(self.chuong())), (2, 1))


class KiemApi(NenKhoa):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.app, self.api = khoidong.app, api
        self.addCleanup(self.app.dependency_overrides.clear)
        self.c = TestClient(self.app)

    def vao(self, vt="chu"):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": "nguoi-" + vt, "vaitro": vt}

    def test_duong_that(self):   # giao diện → máy chủ thật: GET thấy hang_khoa → POST bật lại → GET hết
        khoa_tk.ngat("goi_claude_02", CAU_KHOA)
        self.vao()
        d = self.c.get("/api/mohinh").json()
        self.assertTrue(next(x for x in d["goi"]["claude"] if x["ma"] == "goi_claude_02")["hang_khoa"])
        self.assertTrue(next(n for n in d["nguon"] if n["ma"] == "goi_claude_02")["hang_khoa"])
        self.vao("nhanvien")
        r = self.c.post("/api/mohinh/batlai", json={"ma": "goi_claude_02"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}))
        self.vao()
        r = self.c.post("/api/mohinh/batlai", json={"ma": "goi_claude_02"}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True, "ma": "goi_claude_02", "taikhoan": 2}))
        r = self.c.post("/api/mohinh/batlai", json={"ma": "goi_claude_02"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "khong_khoa"}))
        d = self.c.get("/api/mohinh").json()
        self.assertIsNone(next(n for n in d["nguon"] if n["ma"] == "goi_claude_02")["hang_khoa"])


class KiemGiaoDien(unittest.TestCase):
    """Chữ CDO Chu_0120 cột A (QĐ807) nằm ở 01 khối CHU_0120 của app.js; nút gọi đúng đường API."""

    def setUp(self):
        self.js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")

    def test_chu_cot_a(self):
        m = re.search(r"const CHU_0120 = \{(.*?)\};", self.js, re.S)
        self.assertIsNotNone(m)
        k = m.group(1)
        for chu in ("'Hãng khóa'", "'Ngắt lúc '", "' · nhờ hãng mở khóa rồi bật lại'", "'Bật lại'",
                    "'Đã bật lại tài khoản '", "'. Hãng còn khóa thì phần mềm ngắt lại.'"):
            self.assertIn(chu, k)
        self.assertNotIn("Bị khóa", self.js)
        self.assertIn("api('/mohinh/batlai', {ma:", self.js)
        self.assertIn("data-tk-batlai", self.js)

    def test_giu_lien_cum_va_mau_vang(self):
        """CDO SOAT-0120 (1)–(4), CPO BDK-0120, QA LOI-0120-QA-1: cụm ngắn giữ liền (Quychuan 121), nhãn vàng --xem (QĐ807)."""
        dong = lambda ten: re.search(r"^const " + ten + r" = .*$", self.js, re.M).group(0)
        self.assertIn("nbsp(esc(CHU_0120.nut))", dong("hkNut"))          # nút "Bật lại" không tách 02 dòng ở .vc-nut (#p13 white-space:normal)
        self.assertIn("'mở khóa', 'bật lại'", self.js)                   # dòng phụ
        for cum in ("'phần mềm'", "'ngắt lại'", "'còn khóa'"):           # hộp báo
            self.assertIn(cum, dong("hkBao"))
        self.assertIn("bao(hkBao(", self.js)
        self.assertIn('class="nhan n-xem"', dong("hkNhan"))
        self.assertNotIn("n-canh", dong("hkNhan"))
        self.assertNotIn("md-han canh", self.js[self.js.index("const hkPhu"):self.js.index("const hkBao")])


if __name__ == "__main__":
    unittest.main()
