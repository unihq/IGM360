"""Bài kiểm 0.11.1 cụm 10 T10-14 – T33 (4) token vào 07 ngày trước / sau cập nhật 0.11.0, phía máy chủ.

Căn cứ: QĐ560, QĐ564, QĐ785 (C: tin chuông + khối bảng); anh "ok em" 05/12/2026 17:10 (phần mềm tự tính); CDA phiếu 23
mục 56, 82 (cách B, 08 bài 82.5), 133.4 E1–E9; CPO E5 (07/12/2026 13:58: mốc = dòng khởi động ĐẦU TIÊN có bản ≥ 0.11.0 sau dòng
gần nhất < 0.11.0; so bản theo số).

Hợp đồng 02 đầu (QĐ738 (1)):
- GET /api/mucdung/truoc_sau → 200. Chỉ Chủ: vai trò khác 403 {"ma": "chi_chu"}; chưa đăng nhập 401.
  Chưa có mốc: {"moc": null, "ban": null, "ngay_co": 0, "so_ngay": 7, "du": false}.
  Chưa đủ 07 ngày: {"moc": "<giờ lưu>", "ban": "0.11.0", "ngay_co": 3, "so_ngay": 7, "du": false} (không số so).
  Đủ: thêm "truoc" / "sau": {"tc": {"luot", "vao"}, "vn": {"luot", "vao"}, "moi_luot": {"tc", "vn", "cong"}} (moi_luot = tổng
  ÷ số lượt trò chuyện của kỳ, null khi 0 lượt) + "theo_nguon": [{"ky", "nhom", "nguon_ai_id", "luot", "vao"}].
  Ví dụ: api('/mucdung/truoc_sau').
- Tin chuông `token_truocsau:<bản>:<tc trước>:<tc sau>:<vn trước>:<vn sau>` – 01 tin / bản mốc, mức tin, mở Cài đặt › Mức dùng.
Dữ liệu G04 / H08 / F04 là SỐ MẪU trong thư mục tạm; 0 gọi AI, 0 ghi /dulieu.
"""
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso, muigio
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import truocsau

MOC = datetime(2026, 12, 1, 8, 30, tzinfo=muigio.MUIGIO_LUU)


def gl(t):
    return muigio.gio_luu(t)


class NenTs(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)

    def chay(self, ten, cau, ts=()):
        cn = ketnoi.mo(ten, self.dl)
        try:
            cn.execute(cau, ts)
        finally:
            cn.close()

    def khoidong(self, ban, luc):
        self.chay("Nhatky", "INSERT INTO nhatky_thaotac (id, luc, congcu, lenhcon, thamso_tomtat, ketqua)"
                  " VALUES (?, ?, 'capnhat', 'khoidong', ?, 'dat')", (maso.tao(), gl(luc), ban))

    def g04(self, luc, vao, tc=True, ketqua="xong", nguon="claude_01"):
        i = maso.tao()
        self.chay("Nhatky", "INSERT INTO nhatky_ai (id, luc, nguon_ai_id, luong_vao, ketqua) VALUES (?, ?, ?, ?, ?)",
                  (i, gl(luc), nguon, vao, ketqua))
        if tc:
            self.chay("Bot", "INSERT INTO tinnhan (id, vai, noidung, nhatky_ai_id, luc) VALUES (?, 'ai', 'x', ?, ?)",
                      (maso.tao(), i, gl(luc)))
        return i

    def du_lieu_mau(self):
        """SỐ MẪU: trước 02 lượt trò chuyện (1.000 + 3.000) + 01 việc nền 400; sau 02 lượt (1.000 + 1.400) + 02 việc nền (300 + 500)."""
        self.khoidong("0.10.1", MOC - timedelta(days=20))
        self.khoidong("0.11.0", MOC)
        for d, v in ((-6, 1000), (-1, 3000)):
            self.g04(MOC + timedelta(days=d), v)
        self.g04(MOC - timedelta(days=2), 400, tc=False)
        for d, v in ((1, 1000), (6, 1400)):
            self.g04(MOC + timedelta(days=d), v)
        self.g04(MOC + timedelta(days=2), 300, tc=False)
        self.g04(MOC + timedelta(days=3), 500, tc=False, nguon="chatgpt_01")


class KiemMoc(NenTs):   # E5 (a)–(d)
    def moc(self):
        return truocsau.moc(self.dl, MOC + timedelta(days=30))

    def test_chua_co_moc(self):
        self.khoidong("0.10.1", MOC)
        self.assertEqual(self.moc(), {"moc": None, "ban": None, "ngay_co": 0, "so_ngay": 7, "du": False})

    def test_a_len_thang_0111(self):
        self.khoidong("0.10.1", MOC - timedelta(days=9))
        self.khoidong("0.11.1", MOC)
        self.assertEqual((self.moc()["moc"], self.moc()["ban"]), (gl(MOC), "0.11.1"))

    def test_b_0110_roi_0111_khong_nhay(self):
        self.khoidong("0.10.1", MOC - timedelta(days=9))
        self.khoidong("0.11.0", MOC)
        self.khoidong("0.11.1", MOC + timedelta(days=3))
        self.assertEqual((self.moc()["moc"], self.moc()["ban"]), (gl(MOC), "0.11.0"))

    def test_c_quay_ve_roi_len_lai(self):
        self.khoidong("0.11.0", MOC - timedelta(days=9))
        self.khoidong("0.10.1", MOC - timedelta(days=5))
        self.khoidong("0.11.0", MOC)
        self.assertEqual(self.moc()["moc"], gl(MOC))

    def test_d_so_ban_theo_so(self):   # chuỗi "0.9.9" > "0.11.0" nhưng số thì nhỏ hơn
        self.khoidong("0.11.0", MOC - timedelta(days=9))
        self.khoidong("0.9.9", MOC - timedelta(days=5))
        self.khoidong("ban-la", MOC - timedelta(days=4))
        self.khoidong("0.12.0", MOC)
        self.assertEqual((self.moc()["moc"], self.moc()["ban"]), (gl(MOC), "0.12.0"))
        self.assertLess(truocsau._so_ban("0.9.9"), truocsau.BAN_MOC)
        self.assertLess(truocsau._so_ban("0.10.1"), truocsau.BAN_MOC)
        self.assertIsNone(truocsau._so_ban("ban-la"))


class KiemSo(NenTs):
    def test_6_7_8_ngay(self):   # E6 / 82.5 (3): chưa đủ → N/07, không số so; đủ đúng mốc + 07 ngày
        self.du_lieu_mau()
        for d, ngay, du in ((0, 0, False), (3.5, 3, False), (6.99, 6, False), (7, 7, True), (8, 7, True)):
            with self.subTest(d=d):
                kq = truocsau.tinh(self.dl, MOC + timedelta(days=d))
                self.assertEqual((kq["ngay_co"], kq["du"]), (ngay, du))
                self.assertEqual("truoc" in kq, du)

    def test_cach_b_va_loc(self):   # E3, E4 / 82.5 (1), (2), (7)
        self.du_lieu_mau()
        self.g04(MOC + timedelta(days=4), 9999, ketqua="loi")              # (1) lượt hỏng không vào
        self.g04(MOC + timedelta(days=4), None)                             # (1) vao NULL không vào
        self.g04(MOC - timedelta(days=8), 9999)                             # ngoài kỳ trước
        self.g04(MOC + timedelta(days=7), 9999)                             # ngoài kỳ sau (nửa mở)
        kq = truocsau.tinh(self.dl, MOC + timedelta(days=8))
        self.assertEqual(kq["truoc"]["tc"], {"luot": 2, "vao": 4000})
        self.assertEqual(kq["truoc"]["vn"], {"luot": 1, "vao": 400})
        self.assertEqual(kq["sau"]["tc"], {"luot": 2, "vao": 2400})
        self.assertEqual(kq["sau"]["vn"], {"luot": 2, "vao": 800})
        self.assertEqual(kq["truoc"]["moi_luot"], {"tc": 2000, "vn": 200, "cong": 2200})   # cả 02 dòng ÷ 02 lượt trò chuyện
        self.assertEqual(kq["sau"]["moi_luot"], {"tc": 1200, "vn": 400, "cong": 1600})
        self.assertIn({"ky": "sau", "nhom": "vn", "nguon_ai_id": "chatgpt_01", "luot": 1, "vao": 500}, kq["theo_nguon"])

    def test_0_luot_khong_chia(self):   # E4: 0 lượt trò chuyện → null, không lỗi chia 0
        self.khoidong("0.11.0", MOC)
        self.g04(MOC + timedelta(days=1), 500, tc=False)
        kq = truocsau.tinh(self.dl, MOC + timedelta(days=8))
        self.assertEqual(kq["truoc"]["moi_luot"], {"tc": None, "vn": None, "cong": None})
        self.assertEqual(kq["sau"]["moi_luot"], {"tc": None, "vn": None, "cong": None})

    def test_chi_doc(self):   # E1 / 82.5 (5): kết nối ?mode=ro – ghi thử phải lỗi
        cn = truocsau._mo_ro("Nhatky", self.dl)
        try:
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                cn.execute("INSERT INTO nhatky_ai (id) VALUES ('x')")
        finally:
            cn.close()

    def test_cau_chi_cot_can(self):   # E2 / 82.5 (6): 0 cột noidung, chỉ SELECT
        cau = truocsau.CAU_DOC.lower()
        self.assertNotIn("noidung", cau)
        self.assertTrue(cau.startswith("select "))
        self.assertNotIn("exists", cau)
        for x in ("insert", "update", "delete", "drop", "create"):
            self.assertNotIn(x, cau)
        nguon = Path(truocsau.__file__).read_text(encoding="utf-8")
        self.assertNotIn("ketnoi.mo(", nguon)                               # không mở đường ghi

    def test_khong_doi_luoc_do(self):   # E9
        self.assertEqual(ketnoi.SO_BANG["Nhatky"], 5)
        self.assertEqual(ketnoi.SO_BANG["Bot"], 25)


class KiemTinChuong(NenTs):   # E8
    def ds(self):
        return [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "token_truocsau"]

    def test_chua_du_khong_tin(self):
        self.du_lieu_mau()
        thongbao.quet_token_truocsau(self.dl, MOC + timedelta(days=6))
        self.assertEqual(self.ds(), [])

    def test_du_01_tin_khoi_dong_lai_khong_bao_lai(self):
        self.du_lieu_mau()
        for d in (7, 7.5, 9):   # quét lại, khởi động lại
            thongbao.quet_token_truocsau(self.dl, MOC + timedelta(days=d))
        ds = self.ds()
        self.assertEqual(len(ds), 1)
        x = ds[0]
        nb = thongbao.NB
        self.assertEqual((x["muc"], x["icon"], x["di"], x["cuon"], x["noi"]),
                         ("tin", "chart-no-axes-column", "mucdung", "md-truocsau", "Cài đặt › Mức dùng"))
        self.assertEqual(x["chu"], "Đã đủ 07 ngày so token sau bản 0.11.0")
        # QĐ791 (7): tin 360 không ngắt "token mỗi lượt", "a → b" (CDO VA-0111-07LOI) – chữ giữ, dấu cách thành không ngắt
        # CPO SUA-0111-SODONVI (QĐ791 (7)): số {b} dính đơn vị "token mỗi lượt" (QA 360 ngắt "9.080 | token mỗi lượt")
        self.assertEqual(x["phu"], f"Trò chuyện AI 2.000{nb}→{nb}1.200{nb}token{nb}mỗi{nb}lượt (giảm{nb}40%) · Việc nền 200{nb}→{nb}400 (tăng{nb}100%)")
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            cn.execute("UPDATE canhbao SET trangthai = 'dadong' WHERE khoa_chongtrung LIKE 'token%'")   # đã đóng vẫn không mở lại
        finally:
            cn.close()
        self.g04(MOC + timedelta(days=2), 9000, tc=False)   # số so đổi (lượt xong muộn) – khóa theo bản, vẫn không mở tin 02
        thongbao.quet_token_truocsau(self.dl, MOC + timedelta(days=10))
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            self.assertEqual(cn.execute("SELECT count(*) FROM canhbao WHERE khoa_chongtrung LIKE 'token%'").fetchone()[0], 1)
        finally:
            cn.close()

    def test_0_luot_dong_2_gach(self):
        self.khoidong("0.11.0", MOC)
        self.g04(MOC + timedelta(days=1), 500, tc=False)
        thongbao.quet_token_truocsau(self.dl, MOC + timedelta(days=8))
        nb = thongbao.NB   # QĐ791 (7)
        self.assertEqual(self.ds()[0]["phu"], f"Trò chuyện AI –{nb}→{nb}–{nb}token{nb}mỗi{nb}lượt · Việc nền –{nb}→{nb}–")

    def test_trong_lich_quet(self):
        self.assertIn(thongbao.quet_token_truocsau, thongbao.NGUON)

    def test_khong_chu_tiet_kiem(self):   # QĐ564
        for chu in list(thongbao.CHU_TS.values()):
            self.assertNotIn("tiết kiệm", chu.lower())


class KiemApi(NenTs):   # E7
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.app, self.api = khoidong.app, api
        self.addCleanup(self.app.dependency_overrides.clear)
        self.c = TestClient(self.app)

    def vao(self, vt):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": maso.tao(), "vaitro": vt}

    def test_chua_dang_nhap_401(self):
        self.assertEqual(self.c.get("/api/mucdung/truoc_sau").status_code, 401)

    def test_nhan_vien_403(self):
        self.vao("nhanvien")
        r = self.c.get("/api/mucdung/truoc_sau")
        self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}))

    def test_chu_doc(self):
        self.vao("chu")
        self.assertEqual(self.c.get("/api/mucdung/truoc_sau").json(),
                         {"moc": None, "ban": None, "ngay_co": 0, "so_ngay": 7, "du": False})
        self.khoidong("0.11.0", muigio.bay() - timedelta(days=2, hours=1))
        kq = self.c.get("/api/mucdung/truoc_sau").json()
        self.assertEqual((kq["ban"], kq["ngay_co"], kq["du"]), ("0.11.0", 2, False))


if __name__ == "__main__":
    unittest.main()
