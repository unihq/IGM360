"""Bài kiểm 0.12.6 T126-03 (phần máy chủ) – tỷ giá (QĐ50, QĐ66 dòng 14, QĐ93, QĐ122, QĐ868 C; phiếu tác động 25 D5, D6,
S4, S6; H11).

Phản hồi Vietcombank giả (thay `tygia._tai`), 0 mạng. Đường gọi thật qua TestClient.
"""
import json
import unittest
from datetime import datetime
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import ketnoi, maso, muigio, phienban
from maychu.hethong import tygia

H = {"X-IGM360": "1"}


def xml_vcb(ngay="12/13/2026 2:10:43 PM", myr=("-", "6,191.69", "6,326.47"), usd=("25,850.00", "25,880.00", "26,220.00"),
            truoc=b"<?xml version=\"1.0\" encoding=\"utf-8\"?>\r\n<!--For reference only. Only one request every 5 minutes!-->\r\n"):
    dong = []
    for ma, g in (("USD", usd), ("MYR", myr)):
        if g:
            dong.append(f'<Exrate CurrencyCode="{ma}" CurrencyName="X" Buy="{g[0]}" Transfer="{g[1]}" Sell="{g[2]}" />')
    than = f"<ExrateList><DateTime>{ngay}</DateTime>{''.join(dong)}<Source>VCB</Source></ExrateList>"
    return truoc + than.encode("utf-8")


class NenTG(NenP7):
    def setUp(self):
        super().setUp()
        tygia._LAN_GOI["luc"] = None
        self.addCleanup(tygia._LAN_GOI.update, {"luc": None})
        self.phan_hoi = xml_vcb()
        self.goi = 0
        self.enterContext(mock.patch.object(tygia, "_tai", side_effect=self._tai_gia))
        self.c = self.khach("chu")

    def _tai_gia(self):
        self.goi += 1
        if isinstance(self.phan_hoi, Exception):
            raise self.phan_hoi
        return self.phan_hoi

    def sql(self, cau, *ts, ten="Dulieu_Chinh"):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def ghi(self, cau, *ts, ten="Dulieu_Chinh"):
        cn = ketnoi.mo(ten, self.dl)
        try:
            cn.execute(cau, ts)
        finally:
            cn.close()

    def loi(self, duong, body, ma, khoa):
        r = self.c.post(duong, json=body, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        self.assertEqual(r.json()["detail"]["loi"], khoa)


class KiemDocVCB(NenTG):
    def test_doc_phan_hoi_du_02_cap(self):
        """D5: Transfer → mua_chuyenkhoan, Sell → ban; "-" bỏ; Decimal × 1.000.000; ngày trên bảng."""
        ngay, ds = tygia.doc_xml(xml_vcb())
        self.assertEqual(ngay, "2026-12-13")
        self.assertEqual(sorted(ds), [("MYR/VND", "ban", 6326470000), ("MYR/VND", "mua_chuyenkhoan", 6191690000),
                                      ("USD/VND", "ban", 26220000000), ("USD/VND", "mua_chuyenkhoan", 25880000000)])

    def test_doi_so_lam_tron_va_so_la(self):
        self.assertIsNone(tygia.doi_so("1.0000005"))   # quá 06 số lẻ (lưu × 1.000.000) → từ chối, không làm tròn (CDA SOAT-T126-03 (a))
        self.assertEqual(tygia.doi_so("1.000001"), 1000001)
        for chu in ("-", "", "1e5", "abc", "-5", "0", "12,34,5x", "99999999"):
            self.assertIsNone(tygia.doi_so(chu), chu)

    def test_s4_phan_hoi_xau_khong_ghi(self):
        """S4: thiếu MYR chỉ ghi USD; quá cỡ, DOCTYPE, hỏng, lỗi mạng → không ghi, không lỗi 500."""
        for ph in (b"x" * (tygia.CO_TOIDA + 1), b'<!DOCTYPE a [<!ENTITY x "y">]><ExrateList/>', b"<ExrateList><DateTime>",
                   xml_vcb(ngay="hôm nay"), OSError("mạng")):
            with self.subTest(ph=str(ph)[:40]):
                tygia._LAN_GOI["luc"] = None
                self.phan_hoi = ph
                self.assertEqual(tygia.lay_tygia_vcb()["kq"], "loi")
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 0)
        tygia._LAN_GOI["luc"] = None
        self.phan_hoi = xml_vcb(myr=None)
        self.assertEqual(tygia.lay_tygia_vcb()["ghi"], 2)
        self.assertEqual({r[0] for r in self.sql("SELECT cap_tien FROM tygia_ngay")}, {"USD/VND"})

    def test_s6_goi_02_lan_khong_them_dong_va_cach_05_phut(self):
        self.assertEqual(tygia.lay_tygia_vcb()["ghi"], 4)
        self.assertEqual(tygia.lay_tygia_vcb()["kq"], "cho")   # chưa đủ 05 phút: không gọi nguồn
        self.assertEqual(self.goi, 1)
        tygia._LAN_GOI["luc"] = None
        self.assertEqual(tygia.lay_tygia_vcb()["ghi"], 0)
        self.assertEqual(self.sql("SELECT count(*) FROM tygia_ngay")[0][0], 4)
        self.assertEqual(self.sql("SELECT DISTINCT nguon, la_giacu FROM tygia_ngay"), [("VCB", 0)])

    def test_dia_chi_co_dinh(self):
        self.assertTrue(tygia.URL_VCB.startswith("https://portal.vietcombank.com.vn/"))


class KiemLich(NenTG):
    def luc(self, gio):
        return datetime.fromisoformat(f"2026-12-13T{gio}:00+07:00")

    def test_truoc_gio_khong_lay_va_tu_gio_lay(self):
        self.assertIsNone(tygia.chay_lich(self.luc("08:59")))
        self.assertEqual(self.goi, 0)
        self.assertEqual(tygia.chay_lich(self.luc("09:00"))["kq"], "dat")
        self.assertIsNone(tygia.chay_lich(self.luc("09:10")))   # đã có giá hôm nay
        self.assertEqual(self.goi, 1)

    def test_0930_chua_co_thi_ghi_gia_cu(self):
        self.ghi("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu) VALUES (?, 'MYR/VND',"
                 " 'mua_chuyenkhoan', '2026-12-12', 6000000000, 'VCB', 0)", maso.tao())
        self.phan_hoi = OSError("mạng")
        self.assertEqual(tygia.chay_lich(self.luc("09:00"))["kq"], "loi")
        kq = tygia.chay_lich(self.luc("09:30"))
        self.assertEqual((kq["kq"], kq["ghi"]), ("giacu", 1))
        self.assertEqual(self.sql("SELECT tygia, la_giacu, ngay_giagoc FROM tygia_ngay WHERE ngay = '2026-12-13'"),
                         [(6000000000, 1, "2026-12-12")])
        self.assertIsNone(tygia.chay_lich(self.luc("09:40")))   # đã có dòng hôm nay → không gọi nữa
        # nút "Lấy lại" sau đó lấy được → thay giá cũ bằng giá thật + 01 dòng C20
        self.phan_hoi = xml_vcb()
        tygia._LAN_GOI["luc"] = None
        tygia.lay_tygia_vcb()
        self.assertEqual(self.sql("SELECT tygia, la_giacu FROM tygia_ngay WHERE ngay = '2026-12-13' AND cap_tien = 'MYR/VND'"
                                  " AND loai_gia = 'mua_chuyenkhoan'"), [(6191690000, 0)])
        self.assertEqual(self.sql("SELECT count(*) FROM dieuchinh WHERE bang = 'tygia_ngay'")[0][0], 1)

    def test_gio_doc_tu_lich_va_lich_ngung(self):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            with phienban.giao_dich(cn):
                i = cn.execute("SELECT id FROM lich_baocao WHERE ma = 'lay_tygia_vcb'").fetchone()[0]
                phienban.sua(cn, "lich_baocao", i, {"gio_gui": "10:15"})
        finally:
            cn.close()
        self.assertIsNone(tygia.chay_lich(self.luc("10:00")))
        self.assertEqual(self.c.get("/api/tygia", params={"thang": "2026-12"}).json()["gio_lay"], "10:15")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            with phienban.giao_dich(cn):
                phienban.sua(cn, "lich_baocao", i, {"trangthai": "ngung"})
        finally:
            cn.close()
        self.assertIsNone(tygia.chay_lich(self.luc("11:00")))
        self.assertEqual(self.goi, 0)


class KiemNhapTay(NenTG):
    def test_nhap_ngay_va_sua_qua_c20(self):
        hn = muigio.hom_nay()
        r = self.c.post("/api/tygia/ngay", json={"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "5480.25"},
                        headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        r2 = self.c.post("/api/tygia/ngay", json={"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "5481",
                                                  "lydo": "gõ nhầm"}, headers=H)
        self.assertEqual(r2.json()["id"], r.json()["id"])
        self.assertEqual(self.sql("SELECT tygia, nguon FROM tygia_ngay"), [(5481000000, "nhaptay")])
        c = self.sql("SELECT truong, giatri_cu, giatri_moi, lydo FROM dieuchinh WHERE bang = 'tygia_ngay' ORDER BY rowid")
        self.assertEqual([x[0] for x in c], ["them", "tygia"])
        self.assertEqual((json.loads(c[1][1])["tygia"], c[1][3]), (5480250000, "gõ nhầm"))
        ds = self.c.get("/api/tygia", params={"thang": hn[:7]}).json()["ngay"]
        self.assertEqual(ds[0]["gia"], "5481")
        self.assertEqual(len(self.f04("tygia")), 2)

    def test_loi_nhap(self):
        hn = muigio.hom_nay()
        self.loi("/api/tygia/ngay", {"ngay": "2999-01-01", "cap": "MYR/VND", "loai": "ban", "gia": "1"}, 422, "ngay_sai")
        self.loi("/api/tygia/ngay", {"ngay": hn, "cap": "EUR/VND", "loai": "ban", "gia": "1"}, 422, "cap_la")
        self.loi("/api/tygia/ngay", {"ngay": hn, "cap": "MYR/VND", "loai": "ban", "gia": "-1"}, 422, "gia_sai")
        self.loi("/api/tygia/ngay", {"ngay": hn, "cap": "MYR/VND", "loai": "ban", "gia": 5480.25}, 422, "gia_sai")
        self.loi("/api/tygia/ngay", {"ngay": hn, "cap": "MYR/VND", "loai": "la", "gia": "1"}, 422, "sai_truong")

    def _dung_o_ky(self, tygia_id, congty, ky, bang="donhang"):
        if not self.sql("SELECT 1 FROM congty WHERE id = ?", congty):
            self.ghi("INSERT INTO congty (id, ma) VALUES (?, ?)", congty, congty)
        self.ghi(f"INSERT INTO {bang} (id, congty_id, ky, tygia_id) VALUES (?, ?, ?, ?)", maso.tao(), congty, ky, tygia_id)

    def _chot(self, congty, ky):
        if not self.sql("SELECT 1 FROM congty WHERE id = ?", congty):
            self.ghi("INSERT INTO congty (id, ma) VALUES (?, ?)", congty, congty)
        self.ghi("INSERT INTO ky_chotso (id, congty_id, ky, trangthai) VALUES (?, ?, ?, 'dachot')", maso.tao(), congty, ky)

    def test_ky_da_khoa_so_thi_chan(self):
        """QĐ868 C (CDA SOAT-T126-03): chặn theo dòng đang trỏ tới tỷ giá – (congty_id, ky) của dòng đã khóa sổ → 409 + so_dong."""
        b = {"ngay": "2026-10-31", "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "5480.25"}
        tg = self.c.post("/api/tygia/ngay", json=b, headers=H).json()
        self.assertEqual(tg["kq"], "them")
        self._dung_o_ky(tg["id"], "ct1", "2026-11")
        self._dung_o_ky(tg["id"], "ct1", "2026-11", "chiphi_chung")
        self._chot("ct2", "2026-11")   # công ty khác chốt kỳ 11 → chưa chặn
        r = self.c.post("/api/tygia/ngay", json={**b, "gia": "5485", "lydo": "gõ nhầm"}, headers=H)
        self.assertEqual((r.status_code, r.json()["kq"]), (200, "sua"), r.text)
        self._chot("ct1", "2026-11")
        r = self.c.post("/api/tygia/ngay", json={**b, "gia": "5490", "lydo": "gõ nhầm"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": "da_khoaso", "so_dong": 2}))
        self.assertEqual(self.sql("SELECT tygia FROM tygia_ngay WHERE id = ?", tg["id"]), [(5485000000,)])   # giữ nguyên
        # thêm tỷ giá mới (chưa dòng nào trỏ) ở tháng đã khóa sổ → không chặn
        self._chot("ct1", "2026-12")
        r = self.c.post("/api/tygia/ngay", json={**b, "ngay": "2026-12-01"}, headers=H)
        self.assertEqual((r.status_code, r.json()["kq"]), (200, "them"), r.text)

    def test_vcb_khong_thay_gia_cu_da_dung_o_ky_khoa(self):
        """QĐ868 C: dòng giá cũ (la_giacu) đã được dòng ở kỳ khóa sổ dùng → Vietcombank không ghi đè, giữ giá cũ."""
        hn = muigio.hom_nay()
        self.c.post("/api/tygia/ngay", json={"ngay": "2026-11-01", "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "5400"},
                    headers=H)
        tygia.ghi_giacu(hn, self.dl)
        cu = self.sql("SELECT id, tygia FROM tygia_ngay WHERE ngay = ? AND cap_tien = 'MYR/VND' AND la_giacu = 1", hn)
        self.assertEqual(len(cu), 1)
        self._dung_o_ky(cu[0][0], "ct1", hn[:7], "quangcao_tieu")
        self._chot("ct1", hn[:7])
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                so = tygia.ghi_vcb(cn, hn, [("MYR/VND", "mua_chuyenkhoan", 6000000000)])
        finally:
            cn.close()
        self.assertEqual(so, 0)
        self.assertEqual(self.sql("SELECT tygia, la_giacu FROM tygia_ngay WHERE id = ?", cu[0][0]), [(cu[0][1], 1)])

    def test_danh_sach_bang_dung_tygia_du_13(self):
        import re
        from pathlib import Path
        sql = (Path(tygia.__file__).resolve().parents[1] / "dulieu" / "luocdo" / "Dulieu_Chinh.sql").read_text(encoding="utf-8")
        bang = [m.group(1) for m in re.finditer(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", sql, re.S)
                if "REFERENCES tygia_ngay" in m.group(2)]
        self.assertEqual(sql.count("REFERENCES tygia_ngay"), 14)   # QĐ905: 13 → 14 (+chiso_shop)
        self.assertEqual(sorted(bang), sorted(tygia.BANG_DUNG_TYGIA))

    def test_gia_qua_06_so_le_tu_choi(self):
        self.loi("/api/tygia/ngay", {"ngay": muigio.hom_nay(), "cap": "USD/VND", "loai": "ban", "gia": "25000.1234567"}, 422, "gia_sai")
        r = self.c.post("/api/tygia/ngay", json={"ngay": muigio.hom_nay(), "cap": "USD/VND", "loai": "ban", "gia": "25000.123456"},
                        headers=H)
        self.assertEqual(r.status_code, 200, r.text)

    def test_quantri_thang_va_khoa(self):
        """QĐ50: anh nhập tay; khóa tháng rồi sửa → 409 da_khoa."""
        self.loi("/api/tygia/quantri/2026-12/khoa", {}, 422, "chua_co_gia")
        r = self.c.post("/api/tygia/quantri/2026-12", json={"cap": "MYR/VND", "gia": "5500"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.c.post("/api/tygia/quantri/2026-12", json={"cap": "MYR/VND", "gia": "5510"}, headers=H)
        self.assertEqual(self.sql("SELECT tygia, da_khoa FROM tygia_quantri"), [(5510000000, 0)])
        self.assertEqual(self.c.post("/api/tygia/quantri/2026-12/khoa", headers=H).status_code, 200)
        self.loi("/api/tygia/quantri/2026-12/khoa", {}, 409, "da_khoa")
        self.loi("/api/tygia/quantri/2026-12", {"cap": "MYR/VND", "gia": "5600"}, 409, "da_khoa")
        self.loi("/api/tygia/quantri/2026-13", {"cap": "MYR/VND", "gia": "5600"}, 422, "thang_sai")
        t = self.c.get("/api/tygia/thang").json()["ds"]
        self.assertEqual((t[0]["thang"], t[0]["khoa"], t[0]["quantri"][0]["gia"]), ("2026-12", True, "5510"))

    def test_bieu_do_va_cuon_trang(self):
        for d in range(1, 26):
            self.ghi("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu) VALUES (?, 'MYR/VND', 'ban',"
                     " ?, ?, 'VCB', 0)", maso.tao(), f"2026-11-{d:02d}", 6000000000 + d)
        r = self.c.get("/api/tygia/ngay", params={"tu": "2026-11-10", "den": "2026-11-23"}).json()["ds"]
        self.assertEqual(len(r), 14)
        p1 = self.c.get("/api/tygia/ngay").json()
        self.assertEqual((len(p1["ds"]), p1["con"], p1["ds"][0]["ngay"]), (20, True, "2026-11-25"))
        p2 = self.c.get("/api/tygia/ngay", params={"truoc": p1["ds"][-1]["ngay"]}).json()
        self.assertEqual((len(p2["ds"]), p2["con"], p2["ds"][-1]["ngay"]), (5, False, "2026-11-01"))
        self.assertEqual(self.c.get("/api/tygia/ngay", params={"tu": "x", "den": "y"}).status_code, 422)

    def test_lay_lai_va_dang_lay(self):
        self.assertEqual(self.c.post("/api/tygia/laylai", headers=H).json()["kq"], "dat")
        tygia._KHOA_LAY.acquire()
        try:
            r = self.c.post("/api/tygia/laylai", headers=H)
            self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "dang_lay"))
        finally:
            tygia._KHOA_LAY.release()

    def test_quyen(self):
        c2 = self.khach("nhanvien")
        self.assertEqual(c2.get("/api/tygia", params={"thang": "2026-12"}).status_code, 403)
        self.assertEqual(c2.post("/api/tygia/laylai", headers=H).status_code, 403)

    def test_moi_nhat_cho_tien_ai(self):
        tygia.lay_tygia_vcb()
        m = self.c.get("/api/tygia/moinhat").json()
        self.assertEqual(m["USD/VND"]["mua_chuyenkhoan"]["gia"], "25880")


class KiemManBay(NenTG):
    """Phần màn 07 + H11 (0.12.6 T126-03): lý do bắt buộc khi sửa giá thật (QĐ868 C), giá USD cho tiền AI (QĐ122), quyền sửa."""

    def test_sua_gia_that_bat_buoc_lydo_thay_gia_cu_thi_khong(self):
        hn = muigio.hom_nay()
        hq = (datetime.fromisoformat(hn) - __import__("datetime").timedelta(days=1)).date().isoformat()
        b = {"ngay": hq, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "5480"}
        self.assertEqual(self.c.post("/api/tygia/ngay", json=b, headers=H).status_code, 200)
        self.loi("/api/tygia/ngay", {**b, "gia": "5481"}, 422, "thieu_lydo")
        self.assertEqual(self.sql("SELECT tygia FROM tygia_ngay"), [(5480000000,)])   # không đổi
        tygia.ghi_giacu(hn, self.dl)   # hôm nay: dòng giá cũ
        r = self.c.post("/api/tygia/ngay", json={**b, "ngay": hn, "gia": "5490"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)   # thay giá cũ: không cần lý do
        self.assertEqual(self.sql("SELECT la_giacu, nguon FROM tygia_ngay WHERE ngay = ?", hn), [(0, "nhaptay")])

    def test_gia_usd_cho_tien_ai(self):
        self.assertIsNone(self.c.get("/api/mucdung", headers=H).json()["ty_gia_usd"])
        self.c.post("/api/tygia/ngay", json={"ngay": muigio.hom_nay(), "cap": "USD/VND", "loai": "ban", "gia": "26000"}, headers=H)
        self.assertIsNone(tygia.gia_usd_chinh(self.dl))   # loại giá P01 mặc định mua chuyển khoản – "ban" không dùng
        self.c.post("/api/tygia/ngay", json={"ngay": muigio.hom_nay(), "cap": "USD/VND", "loai": "mua_chuyenkhoan", "gia": "25380.5"},
                    headers=H)
        self.assertEqual(self.c.get("/api/mucdung", headers=H).json()["ty_gia_usd"], "25380.5")
        # /api/mohinh: thẻ gói dò CLI AI ở luồng nền – giả lập (0 lần gọi CLI thật, bài test_zz G14)
        with mock.patch("maychu.web.api.dangnhap_goi.tinh_hinh_goi", return_value={"claude": [], "chatgpt": []}):
            self.assertEqual(self.c.get("/api/mohinh", headers=H).json()["ty_gia_usd"], "25380.5")

    def test_doc_thang_tra_quyen_va_hom_nay(self):
        kq = self.c.get("/api/tygia", headers=H).json()
        self.assertEqual((kq["duoc_sua"], kq["hom_nay"]), (True, muigio.hom_nay()))
        with mock.patch("maychu.web.api.quyen.duoc_phep", side_effect=lambda p, k, m, t: t == "xem"):
            kq = self.c.get("/api/tygia", headers=H).json()
            self.assertFalse(kq["duoc_sua"])
            self.loi("/api/tygia/ngay", {"ngay": muigio.hom_nay(), "cap": "MYR/VND", "loai": "ban", "gia": "1"}, 403, "khong_quyen")


if __name__ == "__main__":
    unittest.main()
