"""Bài kiểm 0.11.0 T10-05 – ảnh riêng thay linh vật, phần máy chủ (QĐ429; QĐ432 ngoài sao lưu; Bando 16q; CDA PTD-23 mục 81,
84 (4); hợp đồng 02 đầu Dauvao_Cum10_CTO mục 2.1).

Đường: POST /api/linhvat/anh_rieng (thân = byte thô) · GET /api/linhvat/anh_rieng · GET /api/linhvat/anh_rieng/{ten} · POST /api/linhvat/anh_rieng/goc.
Lỗi 400 {"detail": {"loi": <chữ G3 mục 7>, "ma": anh_trong | anh_qua_lon | anh_sai_loai | anh_qua_co}}.
0 bảng, 0 cột; P01 `linhvat_anh` chỉ đổi qua đường riêng; thư mục `linhvat` không vào sao lưu; F04 01 dòng / lần đổi.
"""
import hashlib
import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso, saoluu
from maychu.hethong import capnhat
from maychu.hethong.caidat import linhvat, thongso

H = {"X-IGM360": "1"}
CHU_G3_7 = "Chỉ nhận ảnh PNG, JPEG, WEBP, GIF, tối đa 2 MB."


def png(w=64, h=64, them=b""):
    return (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h)
            + b"\x08\x06\x00\x00\x00" + b"\x00" * 4 + them)


def gif(w=64, h=64, them=b""):
    return b"GIF89a" + struct.pack("<HH", w, h) + b"\x00" * 6 + them


def jpg(w=64, h=64, them=b""):
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof = b"\xff\xc0" + struct.pack(">H", 17) + b"\x08" + struct.pack(">HH", h, w) + b"\x03" + b"\x00" * 9
    return b"\xff\xd8" + app0 + sof + b"\xff\xda" + them


def webp(kieu="VP8X", w=64, h=64):
    if kieu == "VP8X":
        than = b"\x00" * 4 + (w - 1).to_bytes(3, "little") + (h - 1).to_bytes(3, "little")
    elif kieu == "VP8L":
        than = b"\x2f" + ((w - 1) | ((h - 1) << 14)).to_bytes(4, "little") + b"\x00" * 5
    else:
        than = b"\x00\x00\x00" + b"\x9d\x01\x2a" + struct.pack("<HH", w, h) + b"\x00" * 4
    chunk = kieu.encode() + struct.pack("<I", len(than)) + than
    return b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WEBP" + chunk


class KiemDocAnh(unittest.TestCase):
    """Đọc loại theo byte đầu và cỡ ảnh ở phần đầu tệp – 0 thư viện."""

    def test_loai_theo_byte_dau(self):
        self.assertEqual(linhvat.loai_anh(png()), "png")
        self.assertEqual(linhvat.loai_anh(jpg()), "jpg")
        self.assertEqual(linhvat.loai_anh(gif()), "gif")
        self.assertEqual(linhvat.loai_anh(b"GIF87a" + gif()[6:]), "gif")
        for k in ("VP8X", "VP8L", "VP8 "):
            self.assertEqual(linhvat.loai_anh(webp(k)), "webp", k)
        for x in (b'<svg xmlns="http://www.w3.org/2000/svg"/>', b'<?xml version="1.0"?><svg/>', b"<html><script>",
                  b"", b"RIFF\x00\x00\x00\x00WAVE", b"\x89PNX", b"%PDF-1.7"):
            self.assertIsNone(linhvat.loai_anh(x), x)

    def test_co_anh(self):
        self.assertEqual(linhvat.co_anh(png(300, 200)), (300, 200))
        self.assertEqual(linhvat.co_anh(gif(17, 9)), (17, 9))
        self.assertEqual(linhvat.co_anh(jpg(640, 480)), (640, 480))
        self.assertEqual(linhvat.co_anh(webp("VP8X", 4096, 1)), (4096, 1))
        self.assertEqual(linhvat.co_anh(webp("VP8L", 1000, 4096)), (1000, 4096))
        self.assertEqual(linhvat.co_anh(webp("VP8 ", 120, 90)), (120, 90))
        self.assertIsNone(linhvat.co_anh(png()[:20]))              # cắt cụt → không đọc được cỡ
        self.assertIsNone(linhvat.co_anh(b"\xff\xd8\xff\xe0\x00"))
        self.assertIsNone(linhvat.co_anh(png(0, 10)))

    def test_kiem(self):
        self.assertEqual(linhvat.kiem(png(4096, 4096)), "png")
        for b, ma in ((b"", "anh_trong"), (b"<svg/>", "anh_sai_loai"), (png(4097, 10), "anh_qua_co"),
                      (png(10, 4097), "anh_qua_co"), (png()[:20], "anh_qua_co"),
                      (png(them=b"\x00" * linhvat.TOIDA_BYTE), "anh_qua_lon")):
            with self.assertRaises(linhvat.LoiAnh) as k:
                linhvat.kiem(b)
            self.assertEqual(k.exception.ma, ma)
        self.assertEqual(linhvat.TOIDA_BYTE, 2 * 1024 * 1024)
        self.assertEqual(linhvat.TOIDA_CANH, 4096)

    def test_ten_hop_le(self):
        self.assertTrue(linhvat.hop_le("0123456789abcdef0123.png"))
        for t in ("../x", "..\\x", "ABCDEF0123456789abcd.png", "0123456789abcdef012.png", "0123456789abcdef0123.svg",
                  "0123456789abcdef0123.png/..", "/0123456789abcdef0123.png", "", None, 5):
            self.assertFalse(linhvat.hop_le(t), t)


class NenAnh(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        self.ng = maso.tao()
        self.tm = self.dl / "linhvat"

    def api(self, dang_nhap=True, vaitro="chu"):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        if dang_nhap:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
                "nguoidung_id": self.ng, "phien_id": "p1", "het_luc": "2026-12-29T10:00:00+07:00", "vaitro": vaitro}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def tai(self, b):
        return self.api().post("/api/linhvat/anh_rieng", content=b, headers={**H, "Content-Type": "application/octet-stream"})

    def f04(self):
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'linhvat' ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def p01(self):
        return thongso.doc_mot("linhvat_anh", "", self.dl) or ""

    def anh_trong_thumuc(self):
        return sorted(p.name for p in self.tm.iterdir() if not p.name.startswith(".")) if self.tm.exists() else []


class KiemTaiAnh(NenAnh):
    def test_04_loai_dat(self):
        for i, b in enumerate((png(), jpg(), gif(), webp("VP8X"))):
            r = self.tai(b)
            self.assertEqual(r.status_code, 200, r.text)
            ten = r.json()["anh"]
            duoi = {0: "png", 1: "jpg", 2: "gif", 3: "webp"}[i]
            self.assertEqual(ten, hashlib.sha256(b).hexdigest()[:20] + "." + duoi)
            self.assertEqual(r.json()["url"], "/api/linhvat/anh_rieng/" + ten)
            self.assertEqual((self.tm / ten).read_bytes(), b)
            self.assertEqual(self.p01(), ten)
            self.assertEqual(self.api().get("/api/linhvat/anh_rieng").json(), {"anh": ten})
        self.assertEqual(len(self.f04()), 4)
        self.assertEqual(self.f04()[0], ("anh_rieng", "tải ảnh linh vật riêng"))

    def test_tu_choi(self):
        html_doi_duoi = b"<html><body onload=alert(1)>"
        for b, ma in ((b"", "anh_trong"), (b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>', "anh_sai_loai"),
                      (html_doi_duoi, "anh_sai_loai"), (png(them=b"\x00" * (2 * 1024 * 1024)), "anh_qua_lon"),
                      (png(4097, 10), "anh_qua_co")):
            r = self.api().post("/api/linhvat/anh_rieng", content=b, headers={**H, "Content-Type": "image/png"})
            self.assertEqual(r.status_code, 400, (ma, r.text))
            self.assertEqual(r.json()["detail"], {"loi": CHU_G3_7, "ma": ma})
        self.assertEqual(self.anh_trong_thumuc(), [])
        self.assertEqual(self.p01(), "")
        self.assertEqual(self.f04(), [])

    def test_dung_2mb_dat(self):
        b = png(them=b"\x00" * (2 * 1024 * 1024 - len(png())))
        self.assertEqual(len(b), 2 * 1024 * 1024)
        self.assertEqual(self.tai(b).status_code, 200)

    def test_lay_anh(self):
        b = png()
        ten = self.tai(b).json()["anh"]
        r = self.api().get("/api/linhvat/anh_rieng/" + ten)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, b)
        self.assertEqual(r.headers["content-type"], "image/png")
        self.assertEqual(r.headers["x-content-type-options"], "nosniff")
        self.assertEqual(r.headers["cache-control"], "private, max-age=31536000, immutable")
        (self.tm / "khac.txt").write_text("x")
        for t in ("..%2FData_Chinh.sqlite3", "khac.txt", ten.upper(), "0123456789abcdef0123.png", ten[:-4] + ".svg"):
            self.assertEqual(self.api().get("/api/linhvat/anh_rieng/" + t).status_code, 404, t)

    def test_doi_anh_xoa_dung_tep_cu(self):
        a = self.tai(png(10, 10)).json()["anh"]
        (self.tm / "fedcba9876543210fedc.png").write_bytes(png(1, 1))   # tệp khác trong thư mục: không bị quét xóa
        b = self.tai(gif()).json()["anh"]
        self.assertFalse((self.tm / a).exists())
        self.assertTrue((self.tm / b).exists())
        self.assertTrue((self.tm / "fedcba9876543210fedc.png").exists())
        r = self.api().post("/api/linhvat/anh_rieng/goc", json={}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"anh": None})
        self.assertFalse((self.tm / b).exists())
        self.assertTrue((self.tm / "fedcba9876543210fedc.png").exists())
        self.assertEqual(self.api().get("/api/linhvat/anh_rieng").json(), {"anh": None})
        self.assertEqual(self.p01(), "")
        self.assertEqual([x[0] for x in self.f04()], ["anh_rieng"] * 3)
        self.assertEqual(self.f04()[-1][1], "về linh vật gốc")

    def test_khong_doi_khong_ghi(self):
        b = png()
        self.tai(b)
        self.tai(b)                                                           # cùng ảnh → 0 dòng F04 thêm, tệp còn
        self.assertTrue((self.tm / self.p01()).exists())
        self.api().post("/api/linhvat/anh_rieng/goc", json={}, headers=H)
        self.api().post("/api/linhvat/anh_rieng/goc", json={}, headers=H)           # đã ở gốc → 0 dòng F04 thêm
        self.assertEqual(len(self.f04()), 2)

    def test_mat_tep_ve_goc(self):
        ten = self.tai(png()).json()["anh"]
        (self.tm / ten).unlink()
        self.assertEqual(self.api().get("/api/linhvat/anh_rieng").json(), {"anh": None})
        self.assertEqual(self.api().get("/api/linhvat/anh_rieng/" + ten).status_code, 404)

    def test_don_tep_tam(self):
        self.tm.mkdir(parents=True)
        cu, moi = self.tm / ".tai-cu", self.tm / ".tai-moi"
        cu.write_bytes(b"x")
        moi.write_bytes(b"x")
        t = time.time() - 2 * 3600
        os.utime(cu, (t, t))
        self.tai(png())
        self.assertFalse(cu.exists())
        self.assertTrue(moi.exists())
        self.assertEqual([p.name for p in self.tm.iterdir() if p.name.startswith(".tai-") and p != moi], [])

    def test_khong_vao_saoluu_va_p01_rieng(self):
        self.assertNotIn("linhvat", saoluu.CAC_THUMUC)
        self.assertIn("linhvat_anh", thongso.AN_O_THONGSO)
        self.assertIn("linhvat_anh", thongso.CHI_DUONG_RIENG)
        self.assertIsNone(thongso.THEO_TEN["linhvat_anh"][5])                 # không khởi tạo dòng mặc định
        self.assertIn("loi", thongso.dat("linhvat_anh", "0123456789abcdef0123.png", "2030-01-01", nguoi=self.ng, thumuc=self.dl))
        ds = self.api().get("/api/thongso").json()
        self.assertNotIn("linhvat_anh", str(ds))

    def test_ten_sai_khong_ghi_p01(self):
        with self.assertRaises(ValueError):
            linhvat.dat_anh("../x.png", self.ng, self.dl)
        self.assertEqual(self.p01(), "")

    def test_can_dang_nhap_va_dau(self):
        c = self.api(dang_nhap=False)
        self.assertEqual(c.get("/api/linhvat/anh_rieng").status_code, 401)
        self.assertEqual(c.get("/api/linhvat/anh_rieng/0123456789abcdef0123.png").status_code, 401)
        self.assertEqual(c.post("/api/linhvat/anh_rieng", content=png()).status_code, 403)
        self.assertEqual(c.post("/api/linhvat/anh_rieng/goc", json={}).status_code, 403)
        self.assertEqual(self.anh_trong_thumuc(), [])

    def test_hai_lan_tai_dan_nhau(self):   # CDA phiếu 23 mục 87, QA GN-T1005-1, CPO SUA-T1005-KHOA: 16q điều 7 chỉ xóa tệp không còn ai dùng
        import threading
        x, y = png(10, 10), gif()
        tx = linhvat.luu(x, self.ng, self.dl)["anh"]                          # đang dùng X
        a_ghi, b_xong = threading.Event(), threading.Event()
        that = thongso.dat_linhvat_anh

        def cham(ten, nguoi, goc=None):                                        # A: ghi P01 = Y rồi dừng trước bước xóa X
            kq = that(ten, nguoi, goc)
            if ten.endswith(".gif"):
                a_ghi.set()
                b_xong.wait(1.0)                                               # có khóa: B chờ ngoài → hết 1 giây A đi tiếp
            return kq
        loi = []

        def chay(b):
            try:
                linhvat.luu(b, self.ng, self.dl)
            except Exception as e:   # noqa: BLE001
                loi.append(repr(e))

        with mock.patch.object(linhvat.thongso, "dat_linhvat_anh", side_effect=cham):
            ta = threading.Thread(target=chay, args=(y,))
            ta.start()
            self.assertTrue(a_ghi.wait(10))
            tb = threading.Thread(target=lambda: (chay(x), b_xong.set()))      # B: tải lại X đúng lúc A chưa xóa X
            tb.start()
            ta.join(10)
            tb.join(10)
        self.assertEqual(loi, [])
        dung = self.p01()
        self.assertEqual(dung, tx)                                             # B xong sau cùng → X đang dùng
        self.assertTrue((self.tm / dung).is_file(), "P01 trỏ tệp đã xóa")
        self.assertEqual(self.anh_trong_thumuc(), [tx])                        # Y (tệp cũ của B) xóa đúng 01 tệp, X còn
        self.assertEqual(linhvat.dang_dung(self.dl), tx)

    def test_chi_chu_doi_anh(self):   # CPO SUA-T1005-QUYEN: Bando 16q điều 8 "Chỉ Chủ đổi được ảnh của mình"; mẫu api.py /mohinh/thutu
        ten = self.tai(png()).json()["anh"]                                       # Chủ đặt 01 ảnh
        so_f04 = len(self.f04())
        for vt in ("nhanvien", "quanly", "", None):
            c = self.api(vaitro=vt)
            r = c.post("/api/linhvat/anh_rieng", content=gif(), headers={**H, "Content-Type": "image/gif"})
            self.assertEqual(r.status_code, 403, (vt, r.text))
            self.assertEqual(r.json()["detail"], {"ma": "chi_chu"})
            r = c.post("/api/linhvat/anh_rieng/goc", json={}, headers=H)
            self.assertEqual(r.status_code, 403, (vt, r.text))
            self.assertEqual(r.json()["detail"], {"ma": "chi_chu"})
            self.assertEqual(c.get("/api/linhvat/anh_rieng").json(), {"anh": ten})   # xem giữ cần phiên
            self.assertEqual(c.get("/api/linhvat/anh_rieng/" + ten).status_code, 200)
        self.assertEqual(self.anh_trong_thumuc(), [ten])                          # 0 tệp ghi, ảnh của Chủ còn
        self.assertEqual(self.p01(), ten)
        self.assertEqual(len(self.f04()), so_f04)                                 # 0 dòng F04


if __name__ == "__main__":
    unittest.main()
