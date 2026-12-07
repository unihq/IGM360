"""Bài kiểm 0.11.1 cụm ⑩ T10-11c – cuộc gọi giọng trong tua lại / xóa hẳn (QĐ201, QĐ450 bảng 9; CDA phiếu 23 mục 84 (1), (2),
84.2; CPO RA-C10-AP 06/12/2026; QĐ786).
- Tua lại GIỮ H12 (chỉ số đo, không có chữ); cuộc đang có cuộc gọi `trangthai = 'dang_goi'` → BiChan('dang_chay') (409, câu
  409 đang có – 0 chữ mới).
- Xóa hẳn: lấy `giongnoi_id` + mã tin của cuộc TRƯỚC khi xóa H08, xóa H08 xong mới xóa H11 (`id IN … OR tin_id IN …`); không
  đụng H11 của cuộc khác / không gắn tin; bật `secure_delete` như tua lại; khóa ngoại còn đúng.
Bài mới (không sửa câu kiểm `test_pd50_xoa_han_30` – kiemthu/AGENTS.md). 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import inspect
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso
from maychu.hethong.mohinh import trochuyen

H = {"X-IGM360": "1"}
CHU_DANG_CHAY = "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi tua lại."   # QĐ750 – câu 409 đang có


class NenC(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat",
                                                        "IGM360_CODEX_CLI": "cli-khong-co", "IGM360_CLAUDE_CLI": "cli-khong-co"}))
        khoitao.tao_het(self.dl)
        self.ng = maso.tao()

    def bot(self, sql, *ts, ghi=False):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            r = cn.execute(sql, ts).fetchall()
            if ghi:
                cn.commit()
            return r
        finally:
            cn.close()

    def cuoc(self, trangthai="dung"):
        ht = maso.tao()
        self.bot("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc, xoa_luc)"
                 " VALUES (?, 'troly', ?, 'Cuộc', ?, '2026-12-01 08:00:00', '2026-12-01 08:00:00', ?)",
                 ht, self.ng, trangthai, "2026-10-01 08:00:00" if trangthai == "daxoa" else None, ghi=True)
        return ht

    def tin(self, ht, vai, chu, giong=None, luc="2026-12-01 08:00:01"):
        ma = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            trochuyen._ghi_tin(cn, ht, vai, chu)
            ma = cn.execute("SELECT id FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid DESC LIMIT 1", (ht,)).fetchone()[0]
            if giong:
                cn.execute("UPDATE tinnhan SET giongnoi_id = ? WHERE id = ?", (giong, ma))
            cn.execute("UPDATE tinnhan SET luc = ? WHERE id = ?", (luc, ma))
            cn.commit()
        finally:
            cn.close()
        return ma

    def h11(self, tin_id=None):
        ma = maso.tao()
        self.bot("INSERT INTO giongnoi_luot (id, chieu, tin_id, chu_nghe, luc) VALUES (?, 'nghe', ?, 'chữ đã nói', '2026-12-01')",
                 ma, tin_id, ghi=True)
        return ma

    def h12(self, ht, trangthai):
        ma = maso.tao()
        self.bot("INSERT INTO cuoc_goi (id, nguoidung_id, nhacungcap, hoithoai_id, batdau_luc, trangthai)"
                 " VALUES (?, ?, 'chatgpt_02', ?, '2026-12-01 08:00:00', ?)", ma, self.ng, ht, trangthai, ghi=True)
        return ma


class KiemTua(NenC):
    def test_tua_giu_h12(self):   # CDA 84 (2a): H12 là số đo, không xóa khi tua lại
        ht = self.cuoc()
        t1 = self.tin(ht, "nguoi", "Câu 1", luc="2026-12-01 08:00:01")
        self.tin(ht, "ai", "Đáp 1", luc="2026-12-01 08:00:02")
        g = self.h12(ht, "xong")
        trochuyen.tua_lai(t1, self.ng, self.dl)
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan WHERE hoithoai_id = ?", ht)[0][0], 0)
        self.assertEqual(self.bot("SELECT id, trangthai FROM cuoc_goi"), [(g, "xong")])

    def test_tua_chan_khi_dang_goi(self):   # CDA 84 (2b): đang gọi → 409 dang_chay, 0 tin mất
        ht = self.cuoc()
        t1 = self.tin(ht, "nguoi", "Câu 1")
        self.h12(ht, "dang_goi")
        with self.assertRaises(trochuyen.BiChan) as e:
            trochuyen.tua_lai(t1, self.ng, self.dl)
        self.assertEqual(e.exception.ma, "dang_chay")
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan")[0][0], 1)
        ht2 = self.cuoc()                                                       # cuộc gọi ở cuộc khác không chặn
        t2 = self.tin(ht2, "nguoi", "Câu 2")
        trochuyen.tua_lai(t2, self.ng, self.dl)

    def test_api_409(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        ht = self.cuoc()
        t1 = self.tin(ht, "nguoi", "Câu 1")
        self.h12(ht, "dang_goi")
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        r = TestClient(khoidong.app).post(f"/api/trochuyen/tin/{t1}/tualai", headers=H)
        self.assertEqual(r.status_code, 409)
        self.assertIn(CHU_DANG_CHAY, r.text)


class KiemXoaHan(NenC):
    def test_xoa_han_xoa_h11(self):   # CDA 84 (1): H11 của cuộc mất theo giongnoi_id + tin_id; H11 khác giữ; khóa ngoại đúng
        ht, khac = self.cuoc("daxoa"), self.cuoc()
        g1 = self.h11()                                                         # tin trỏ H11 (giongnoi_id)
        t1 = self.tin(ht, "nguoi", "Câu nói", giong=g1)
        t2 = self.tin(ht, "ai", "Đáp")
        g2 = self.h11(t2)                                                       # H11 trỏ tin (tin_id)
        tk = self.tin(khac, "nguoi", "Cuộc khác")
        g3 = self.h11(tk)                                                       # H11 của cuộc khác
        g4 = self.h11()                                                         # H11 không gắn tin (lượt nhóm H03)
        self.h12(ht, "xong")
        trochuyen.xoa_han(ht, self.dl)
        self.assertEqual(sorted(r[0] for r in self.bot("SELECT id FROM giongnoi_luot")), sorted([g3, g4]))
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan WHERE id IN (?, ?)", t1, t2)[0][0], 0)
        self.assertEqual(self.bot("SELECT COUNT(*) FROM cuoc_goi")[0][0], 0)    # H12 đã có ở _BANG_THEO_CUOC
        self.assertEqual(self.bot("PRAGMA foreign_key_check"), [])

    def test_xoa_han_loi_khong_mat_h11(self):   # lỗi giữa giao dịch → ROLLBACK, H11 còn
        ht = self.cuoc("daxoa")
        g1 = self.h11()
        self.tin(ht, "nguoi", "Câu nói", giong=g1)
        with mock.patch.object(trochuyen, "_BANG_THEO_CUOC", ("bang_khong_co",)):
            with self.assertRaises(Exception):
                trochuyen.xoa_han(ht, self.dl)
        self.assertEqual([r[0] for r in self.bot("SELECT id FROM giongnoi_luot")], [g1])

    def test_xoa_han_secure_delete(self):   # CDA 84.2 NÊN: như tua lại, chữ đã xóa không nằm lại trong trang trống
        m = inspect.getsource(trochuyen.xoa_han)
        self.assertLess(m.index('PRAGMA secure_delete = ON'), m.index('BEGIN IMMEDIATE'))


if __name__ == "__main__":
    unittest.main()
