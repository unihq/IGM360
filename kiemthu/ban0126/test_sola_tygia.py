"""0.12.6 SOLA-TYGIA – "số lạ" ở giá tỷ giá (phiếu tác động 25 mục 14.4; QĐ877 M7-11, M7-12; QĐ876 chữ màn 06, 07).

- Chỉ nhận 02 dạng chữ giá, kiểm trên chữ gốc: kiểu Vietcombank "6,326.47" hoặc không ngăn nhóm "6326.47"; dạng khác → `gia_sai`.
- Lệch quá "Ngưỡng lệch tỷ giá" (thông số Cài đặt, mặc định 20%, QĐ877 M7-12) so với giá gần nhất cùng (cặp, loại):
  Vietcombank → không ghi ô đó, lần lấy "lỗi"; nhập tay → 422 `gia_lech`; gửi lại kèm `xacnhan_lech` + lý do thì ghi + C20.
- Hộp hỏi lại M7-11 và chữ QĐ876 ở giao diện.
"""
import json
import re
import unittest
from datetime import date, timedelta
from pathlib import Path

from kiemthu.ban0126.test_t12603_tygia import H, NenTG, xml_vcb
from maychu.dulieu import muigio
from maychu.hethong import tygia
from maychu.hethong.caidat import thongso

GOC = Path(__file__).resolve().parents[2]
APP = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
HTML = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
TG = APP[APP.index("const CHU_TG = {"):APP.index("// </TG>")]
BMC = APP[APP.index("const CHU_BMC = {"):APP.index("const CHU_TG = {")]


def _lui(iso: str, n: int) -> str:
    return (date.fromisoformat(iso) - timedelta(days=n)).isoformat()


class NenSoLa(NenTG):
    def nhap(self, body, ma=200):
        r = self.c.post("/api/tygia/ngay", json=body, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        return r.json()

    def gieo(self, gia="6326.47", n=1, cap="MYR/VND", loai="mua_chuyenkhoan"):
        """Giá gần nhất cùng (cặp, loại): nhập tay ngày hôm qua (hoặc lùi n ngày)."""
        ng = _lui(muigio.hom_nay(), n)
        self.nhap({"ngay": ng, "cap": cap, "loai": loai, "gia": gia})
        return ng

    def dat_nguong(self, gt: str):
        self.ghi("UPDATE thongso SET giatri = ? WHERE ten = 'nguong_lech_tygia'", gt)
        self.assertEqual(self.sql("SELECT giatri FROM thongso WHERE ten = 'nguong_lech_tygia'"), [(gt,)])

    def so_c20(self):
        return self.sql("SELECT count(*) FROM dieuchinh WHERE bang LIKE 'tygia%'")[0][0]


class KiemDangChu(NenSoLa):
    """KP10 – dòng 1, 2 phiếu 25 mục 14.4."""

    def test_doi_so_chi_nhan_02_dang(self):
        for chu in ("6.326,47", "6,32,647", "1,23", "6.326.47", "6 326.47", "6,326,47", ",326.47", "6326,47"):
            self.assertIsNone(tygia.doi_so(chu), chu)
        self.assertEqual(tygia.doi_so("6,326.47"), 6326470000)
        self.assertEqual(tygia.doi_so("6326.47"), 6326470000)
        self.assertEqual(tygia.doi_so("25,880.00"), 25880000000)
        self.assertEqual(tygia.doi_so("1,000,000.5"), 1000000500000)
        for chu in ("0", "0.00", "10000000.01", "10,000,000.01"):   # dòng 2: ≤ 0 hoặc > 10 triệu
            self.assertIsNone(tygia.doi_so(chu), chu)
        self.assertEqual(tygia.doi_so("10,000,000"), 10_000_000_000_000)

    def test_nhap_tay_dang_la_thi_gia_sai_khong_ghi(self):
        hn = muigio.hom_nay()
        for chu in ("6.326,47", "6,32,647", "1,23", "6.326.47", "6 326.47"):
            with self.subTest(chu=chu):
                self.loi("/api/tygia/ngay", {"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": chu}, 422, "gia_sai")
                self.loi("/api/tygia/quantri/" + hn[:7], {"cap": "MYR/VND", "gia": chu}, 422, "gia_sai")
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 0)
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_quantri")[0][0], 0)
        self.assertEqual(self.so_c20(), 0)
        self.nhap({"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "6,326.47"})
        self.assertEqual(self.sql("SELECT tygia FROM tygia_ngay"), [(6326470000,)])

    def test_vcb_co_so_la_thi_bo_o_do_va_bao_loi(self):
        self.phan_hoi = xml_vcb(myr=("-", "6,191.69", "6.326,47"))
        kq = tygia.lay_tygia_vcb(self.dl)
        self.assertEqual(kq["kq"], "loi")
        self.assertEqual(kq["ghi"], 3)
        self.assertEqual(kq["so_la"], [{"cap": "MYR/VND", "loai": "ban", "chu": "6.326,47", "ly_do": "dang_so"}])
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay WHERE cap_tien = 'MYR/VND' AND loai_gia = 'ban'")[0][0], 0)
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 3)

    def test_vcb_moi_gia_so_la_thi_khong_ghi_gi(self):
        self.phan_hoi = xml_vcb(myr=("-", "6.191,69", "6.326,47"), usd=("-", "25.880,00", "26.220,00"))
        kq = tygia.lay_tygia_vcb(self.dl)
        self.assertEqual((kq["kq"], kq.get("ghi", 0), len(kq["so_la"])), ("loi", 0, 4))
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 0)


class KiemLech(NenSoLa):
    """KP11, KP12, KP13 – dòng 3 phiếu 25 mục 14.4; ngưỡng đọc từ thông số (QĐ877 M7-12)."""

    def test_thong_so_nguong_mac_dinh_20(self):
        d = thongso.THEO_TEN["nguong_lech_tygia"]
        self.assertEqual(d[1:7], (0, "Ngưỡng lệch tỷ giá", "so", "%", "20", None))
        ts = next(x for x in self.c.get("/api/thongso").json()["thongso"] if x["ten"] == "nguong_lech_tygia")
        self.assertEqual((ts["giatri"], ts["nhom"]), ("20", "Tài chính"))
        self.assertEqual(ts["nut_i"], "Giá nhập tay lệch quá mức này so với giá gần nhất thì phần mềm hỏi lại trước khi lưu.")

    def test_khong_viet_cung_nguong_trong_tygia(self):
        nguon = (GOC / "maychu/hethong/tygia.py").read_text(encoding="utf-8")
        self.assertIn("nguong_lech_tygia", nguon)
        self.assertNotRegex(nguon, r"Decimal\(\s*[\"']?(20|0\.2)[\"']?\s*\)|\b0\.2\b|[*/]\s*20\b|>\s*20\b")

    def test_nhap_tay_lech_qua_nguong_thi_hoi_lai(self):
        ng = self.gieo("6326.47")
        hn = muigio.hom_nay()
        b = {"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "632647"}
        r = self.c.post("/api/tygia/ngay", json=b, headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual(r.json()["detail"], {"loi": "gia_lech", "gia_gan_nhat": "6326.47", "ngay_gan_nhat": ng,
                                              "gia_moi": "632647", "lech": 9900})
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 1)
        c20 = self.so_c20()
        self.loi("/api/tygia/ngay", {**b, "xacnhan_lech": True}, 422, "thieu_lydo")   # xác nhận không lý do → không ghi
        self.loi("/api/tygia/ngay", {**b, "xacnhan_lech": True, "lydo": "  "}, 422, "thieu_lydo")
        self.assertEqual(self.so_c20(), c20)
        self.nhap({**b, "xacnhan_lech": True, "lydo": "Giá thật, ngân hàng đổi đơn vị"})
        self.assertEqual(self.sql("SELECT tygia FROM tygia_ngay WHERE ngay = ?", hn), [(632647000000,)])
        self.assertEqual(self.sql("SELECT lydo FROM dieuchinh WHERE bang = 'tygia_ngay' ORDER BY rowid DESC LIMIT 1"),
                         [("Giá thật, ngân hàng đổi đơn vị",)])

    def test_trong_nguong_ghi_ngay(self):
        self.gieo("6326.47")
        hn = muigio.hom_nay()
        self.nhap({"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "7500"})   # ≈ 18,5%
        self.nhap({"ngay": hn, "cap": "MYR/VND", "loai": "ban", "gia": "632647"})   # loại khác chưa có giá → bỏ bước so
        self.nhap({"ngay": hn, "cap": "USD/VND", "loai": "mua_chuyenkhoan", "gia": "632647"})   # cặp khác chưa có giá → bỏ bước so

    def test_sua_gia_da_co_lech_thi_hoi_truoc(self):
        hq = self.gieo("6326.47", 2)
        hn = muigio.hom_nay()
        q = _lui(hn, 1)
        self.nhap({"ngay": q, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "6330"})
        b = {"ngay": q, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "63300"}
        r = self.c.post("/api/tygia/ngay", json={**b, "lydo": "gõ"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["loi"], r.json()["detail"]["ngay_gan_nhat"]), (422, "gia_lech", hq))
        self.nhap({**b, "lydo": "gõ", "xacnhan_lech": True})
        self.assertEqual(self.sql("SELECT tygia FROM tygia_ngay WHERE ngay = ?", q), [(63300000000,)])

    def test_quantri_thang_lech_hoi_lai(self):
        ng = self.gieo("6326.47")
        th = muigio.hom_nay()[:7]
        r = self.c.post("/api/tygia/quantri/" + th, json={"cap": "MYR/VND", "gia": "632647"}, headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual(r.json()["detail"], {"loi": "gia_lech", "gia_gan_nhat": "6326.47", "ngay_gan_nhat": ng,
                                              "gia_moi": "632647", "lech": 9900})
        self.loi("/api/tygia/quantri/" + th, {"cap": "MYR/VND", "gia": "632647", "xacnhan_lech": True}, 422, "thieu_lydo")
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_quantri")[0][0], 0)
        r = self.c.post("/api/tygia/quantri/" + th, json={"cap": "MYR/VND", "gia": "632647", "xacnhan_lech": True,
                                                          "lydo": "Đúng giá"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.sql("SELECT lydo FROM dieuchinh WHERE bang = 'tygia_quantri'"), [("Đúng giá",)])

    def test_quantri_trong_nguong_ghi_duoc(self):
        self.gieo("6326.47")
        th = muigio.hom_nay()[:7]
        r = self.c.post("/api/tygia/quantri/" + th, json={"cap": "MYR/VND", "gia": "6400"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)

    def test_vcb_lech_qua_nguong_khong_ghi(self):
        self.gieo("6326.47")
        self.phan_hoi = xml_vcb(myr=("-", "632,647.00", "6,330.00"))
        kq = tygia.lay_tygia_vcb(self.dl)
        self.assertEqual(kq["kq"], "loi")
        self.assertEqual(kq["so_la"], [{"cap": "MYR/VND", "loai": "mua_chuyenkhoan", "chu": "632647", "ly_do": "lech"}])
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay WHERE nguon = 'VCB' AND cap_tien = 'MYR/VND'"
                                  " AND loai_gia = 'mua_chuyenkhoan'")[0][0], 0)
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay WHERE nguon = 'VCB'")[0][0], 3)

    def test_vcb_trong_nguong_ghi(self):
        self.gieo("6326.47")
        self.phan_hoi = xml_vcb(myr=("-", "7,500.00", "6,330.00"))   # ≈ 18,5%
        kq = tygia.lay_tygia_vcb(self.dl)
        self.assertEqual((kq["kq"], kq["ghi"]), ("dat", 4))

    def test_nguong_doi_o_thong_so(self):
        self.gieo("6326.47")
        hn = muigio.hom_nay()
        b = {"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "7275.44"}   # ≈ 15%
        self.dat_nguong("10")
        self.loi("/api/tygia/ngay", b, 422, "gia_lech")
        self.dat_nguong("50")
        self.nhap({**b, "gia": "8224.41"})   # ≈ 30%
        self.dat_nguong("")   # trống → cách an toàn nhất: mặc định 20%
        self.loi("/api/tygia/ngay", {**b, "loai": "mua_chuyenkhoan", "ngay": _lui(hn, 3), "gia": "9000"}, 422, "gia_lech")


class KiemGiaoDien(unittest.TestCase):
    """Hộp M7-11 (QĐ877), thông số M7-12 nút (i), chữ QĐ876, gỡ dấu TẠM màn 06, 07."""

    def test_chu_hop_m7_11_nguyen_van(self):
        for chu in ("'Giá lệch {p}% so với ngày {d}'",
                    "'Giá {cap} ngày {d}: {cu}. Giá vừa nhập: {moi}. Kiểm lại dấu chấm, dấu phẩy. Đúng giá thì ghi lý do rồi lưu.'",
                    "'Lý do giá lệch'", "'Sửa lại'", "'Vẫn lưu'", "'Ghi lý do giá lệch.'"):
            self.assertIn(chu, TG.replace(" ", " "), chu)

    def test_hop_lech_gui_xacnhan_va_khoa_nut(self):
        self.assertIn("'gia_lech'", TG)
        self.assertIn("xacnhan_lech: true", TG)
        self.assertRegex(TG, r"data-tg-vanluu disabled")
        self.assertIn("data-tg-sualai", TG)
        self.assertIn("if ('tgVanluu' in d)", TG)
        self.assertIn("if ('tgSualai' in d)", TG)

    def test_thong_so_co_nut_i(self):
        self.assertIn("data-ts-i=", APP)
        self.assertIn("else if (d.tsI)", APP)

    def test_qd876_04_chu(self):
        self.assertIn("tim: 'Tìm mã, tên'", BMC)
        self.assertIn("['sotk_4socuoi', '04 số cuối', 'chu']", BMC)
        self.assertIn("khong_quyen: 'Tài khoản không có quyền sửa Tỷ giá.'", TG)
        self.assertIn("Danh mục dùng chung: shop, SKU, barcode, combo, mã ngoài, tài&nbsp;khoản, nhân viên…", HTML)
        self.assertNotIn("mã sàn, tài", HTML)

    def test_go_dau_tam_man_06_07(self):
        self.assertEqual(BMC.count("TẠM"), 0)
        self.assertEqual(TG.count("TẠM"), 0)
        self.assertIn("QĐ876", BMC)
        self.assertIn("QĐ876", TG)
        self.assertIn("QĐ877", TG)


if __name__ == "__main__":
    unittest.main()
