"""Bài kiểm 0.11.0 P15 – QĐ741 (anh "Chọn B" HC-14): thư mục tệp giữ cùng link `chiase_tep/` vào sao lưu hằng ngày (CDA phiếu 23
mục 34; CPO QD741): 0 bảng, 0 cột.

- N-Q741-1: tệp chép dở `.<tin>_<số>.<hex>.tam` (bắt đầu bằng ".") → bộ lọc `_ds_muc` bỏ, không vào bản nén.
- N-Q741-2: nén `chiase_tep` KHÔNG lấy `bonao.KHOA_GIT` (chỉ `bonao/` cần dò dấu git) – khóa đang bị giữ ở luồng khác vẫn nén xong.
- N-Q741-3: tên thư mục ở lớp dữ liệu (`saoluu.CAC_THUMUC`) = `chiase.THU_MUC_TEP` (01 bài khóa 02 chỗ).
- Thư mục chưa có → bản nén rỗng, lượt không lỗi; lượt trước cập nhật không nén; khôi phục `.zip.mahoa` → đúng tệp, 700 / 600,
  F04 01 dòng; khôi phục xong `/s/…/tep/1` tải được (bản giữ cùng link).
"""
import os
import threading
import time
import zipfile
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p15_chiase import UA
from kiemthu.ban0110.test_p6b_saoluu_thumuc import LA_WIN, NenSaoLuu, _ngay
from kiemthu.ban0110.test_t604_tep_congkhai import HTML, NenT604
from maychu.dulieu import bonao, saoluu

TEN = "chiase_tep"


class KiemQD741(NenSaoLuu):
    def tep_link(self):
        d = self.dl / TEN / "01LINK"
        d.mkdir(parents=True, exist_ok=True)
        (d / "01TIN_0").write_bytes(b"<p>bao cao</p>")
        (d / ".01TIN_1.abcd1234.tam").write_bytes(b"chep do")                                 # tệp chép dở
        return d

    def test_qd741_ten_mot_cho(self):
        from maychu.hethong.mohinh import chiase
        self.assertIn(TEN, saoluu.CAC_THUMUC)
        self.assertEqual(chiase.THU_MUC_TEP, TEN)

    def test_qd741_ten_tam_bat_dau_cham(self):   # N-Q741-1: _chep_mot đặt tên tạm bắt đầu bằng "."
        from maychu.hethong.mohinh import chiase
        nguon = self.dl / "nguon.bin"
        nguon.write_bytes(b"x")
        dich = self.dl / TEN / "L" / "TIN_0"
        dich.parent.mkdir(parents=True)
        thay = []
        goc = os.replace
        with mock.patch.object(chiase.os, "replace", side_effect=lambda a, b: (thay.append(Path(a).name), goc(a, b))):
            chiase._chep_mot(nguon, dich)
        self.assertTrue(thay[0].startswith(".TIN_0.") and thay[0].endswith(".tam"), thay)
        self.assertEqual(dich.read_bytes(), b"x")

    def test_qd741_nen_va_khoi_phuc(self):
        d = self.tep_link()
        try:
            os.symlink(self.dl / "hoso" / "0000001.md", d / "lienket")
        except (OSError, NotImplementedError):
            pass
        kq = saoluu.chay(self.dl, _ngay(0))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        noi = self.noi(0)
        self.assertEqual(sorted(self.ten_trong(noi / f"{TEN}.zip")), ["01LINK/", "01LINK/01TIN_0"])   # bỏ .tam + liên kết
        with zipfile.ZipFile(noi / f"{TEN}.zip") as z:
            self.assertIsNone(z.testzip())
        self.assertEqual(self.giai(noi / f"{TEN}.zip.mahoa"), (noi / f"{TEN}.zip").read_bytes())
        self.assertEqual(self.n01(TEN)[-1]["ketqua"], "xong_tren_may")
        import shutil
        shutil.rmtree(self.dl / TEN)
        chu = {"vaitro": "chu", "nguoidung_id": "ND-thu"}
        kq = saoluu.khoi_phuc_thumuc(noi / f"{TEN}.zip.mahoa", TEN, chu, self.dl)
        self.assertEqual(kq["so_tep"], 1)
        self.assertEqual((self.dl / TEN / "01LINK" / "01TIN_0").read_bytes(), b"<p>bao cao</p>")
        if not LA_WIN:
            for p in [self.dl / TEN, *(self.dl / TEN).rglob("*")]:
                self.assertEqual(self.quyen(p), 0o700 if p.is_dir() else 0o600, str(p))
        f04 = self.sql("Nhatky", "SELECT ketqua, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'khoi_phuc_thumuc' ORDER BY rowid")
        self.assertEqual(len(f04), 1)
        self.assertEqual(f04[0][0], "dat")
        self.assertIn(TEN, f04[0][1])

    def test_qd741_chua_co_thu_muc(self):
        self.assertFalse((self.dl / TEN).exists())
        kq = saoluu.chay(self.dl, _ngay(0))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertEqual(self.ten_trong(self.noi(0) / f"{TEN}.zip"), [])

    def test_qd741_truoc_capnhat_khong_nen(self):
        self.tep_link()
        kq = saoluu.chay(self.dl, _ngay(0), truoc_ban="0.11.0")
        self.assertFalse((kq["noi"] / f"{TEN}.zip").exists())

    def test_qd741_khong_lay_khoa_git(self):   # N-Q741-2: khóa git Bộ não bị giữ ở luồng khác → nén chiase_tep vẫn xong
        self.tep_link()
        noi = self.noi(0)
        noi.mkdir(parents=True, exist_ok=True)
        xong = {}
        bonao.KHOA_GIT.acquire()
        try:
            t = threading.Thread(target=lambda: xong.update(kq=saoluu._nen_thumuc(self.dl, TEN, noi, "hangngay", _ngay(0), False)))
            t.start()
            t.join(10)
            self.assertFalse(t.is_alive(), "nén chiase_tep chờ khóa git Bộ não")
        finally:
            bonao.KHOA_GIT.release()
            t.join(30)
        self.assertEqual(xong["kq"]["ketqua"], "xong_tren_may")
        self.assertNotIn("cho_khoa", xong["kq"]["ketqua_tungbuoc_json"])


class KiemQD741Link(NenT604):
    def test_qd741_khoi_phuc_roi_tai(self):   # CPO QD741: bản sao lưu có thư mục link; khôi phục → /s/…/tep/1 tải được
        import shutil
        from maychu.hethong.mohinh import chiase, loidan
        from datetime import datetime
        c, ht, ma, t1, d1 = self.lam_link()
        kq = saoluu.chay(self.dl, datetime.now(saoluu.MUIGIO_VN))
        tep = kq["noi"] / "chiase_tep.zip.mahoa"
        self.assertTrue(tep.is_file())
        shutil.rmtree(self.dl / chiase.THU_MUC_TEP)                                          # mất thư mục link + thư mục lượt đã dọn
        loidan.don_tam_luot(self.dl, bay=time.time() + 4 * 86400)
        self.assertEqual(self.cong().get(f"/s/{ma}/tep/1", headers=UA).status_code, 404)
        saoluu.khoi_phuc_thumuc(tep, "chiase_tep", {"vaitro": "chu", "nguoidung_id": self.ng}, self.dl)
        r = self.cong().get(f"/s/{ma}/tep/1", headers=UA)
        self.assertEqual((r.status_code, r.content), (200, HTML))


if __name__ == "__main__":
    import unittest
    unittest.main()
