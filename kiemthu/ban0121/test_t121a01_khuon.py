"""Bài kiểm 0.12.1a T121a-01 – khuôn thư mục nhiều bộ não (QĐ578, QĐ584, QĐ814; Kehoach 3b.10; CDA phiếu 24 mục 6.7.3).

- Mã bộ não do máy chủ cấp: chỉ chữ thường ASCII, số, `_`, `-` (bài học mã gốc: tên có dấu làm hỏng đường dẫn).
- Mỗi bộ não: thư mục 700 + `sources/` 700 + 01 kho git riêng có đúng 01 commit `khoitao:`; chạy lại không thêm commit.
- `chung/` (có từ 0.10.0, chưa commit nào – phiếu 16 mục 9.43 điểm 6) được thêm commit đầu `khoitao:`; giá trị trả về
  của `khoi_tao` giữ như 0.10.0.
- Bộ não của 01 project = cột H15 `bonao`; rỗng → `chung`.
"""
import os
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao


class KiemT121a01(NenP7):
    def gitb(self, ma, *doi_so):
        return bonao.chay_git(self.dl / "bonao" / ma, *doi_so)

    def so_commit(self, ma):
        r = self.gitb(ma, "rev-list", "--count", "HEAD")
        return int(r.stdout.strip()) if r.returncode == 0 else 0

    def test_ma_hop_le(self):
        for ma in ("chung", "kho-2", "ban_hang", "a1"):
            self.assertTrue(bonao.ma_hop_le(ma), ma)
        for ma in ("", None, 5, ".", "..", ".git", "Chung", "bán-hàng", "a/b", "a\\b", "../x", " chung", "chung ",
                   "-dau", "_dau", "a" * 41, "a:b", "a\x00b"):
            self.assertFalse(bonao.ma_hop_le(ma), repr(ma))
            with self.assertRaises(ValueError):
                bonao.thumuc(ma, self.dl)
        self.assertEqual(bonao.thumuc("chung", self.dl), self.dl / "bonao" / "chung")

    def test_ma_cua_project(self):
        self.assertEqual(bonao.ma_cua_project(None), "chung")
        self.assertEqual(bonao.ma_cua_project(""), "chung")
        self.assertEqual(bonao.ma_cua_project("  "), "chung")
        self.assertEqual(bonao.ma_cua_project("kho-2"), "kho-2")
        with self.assertRaises(ValueError):
            bonao.ma_cua_project("../chung")

    def test_chung_co_01_commit_khoitao(self):
        self.can_git()
        chung = self.dl / "bonao" / "chung"
        self.assertTrue((chung / bonao.THUMUC_NGUON).is_dir())
        self.assertEqual(self.so_commit("chung"), 1)
        self.assertTrue(self.gitb("chung", "log", "-1", "--format=%s").stdout.startswith("khoitao:"))
        for _ in range(2):   # chạy lại 02 lần: vẫn 01 commit, giá trị trả về như 0.10.0
            self.assertEqual(bonao.khoi_tao(self.dl), {"chung": "co_san"})
        self.assertEqual(self.so_commit("chung"), 1)
        self.assertTrue(bonao.hop_le(self.dl))
        if os.name == "posix":
            for p in (chung, chung / bonao.THUMUC_NGUON):
                self.assertEqual(p.stat().st_mode & 0o777, 0o700)

    def test_chung_cu_chua_commit_duoc_them(self):
        """Máy chủ đang chạy 0.12.0: `chung/` là kho git chưa commit nào, chưa có `sources/` → khởi động bản mới thêm đủ."""
        self.can_git()
        import shutil
        chung = self.dl / "bonao" / "chung"
        shutil.rmtree(chung)
        chung.mkdir()
        bonao.chay_git(chung, "init", "-q")
        self.assertEqual(self.so_commit("chung"), 0)
        self.assertEqual(bonao.khoi_tao(self.dl), {"chung": "co_san"})
        self.assertEqual(self.so_commit("chung"), 1)
        self.assertTrue((chung / bonao.THUMUC_NGUON).is_dir())

    def test_tao_bonao_moi(self):
        self.can_git()
        self.assertEqual(bonao.tao_bonao("kho-2", self.dl), "moi")
        self.assertEqual(self.so_commit("kho-2"), 1)
        self.assertTrue((self.dl / "bonao" / "kho-2" / bonao.THUMUC_NGUON).is_dir())
        self.assertEqual(bonao.tao_bonao("kho-2", self.dl), "co_san")
        self.assertEqual(self.so_commit("kho-2"), 1)
        # bộ não mới không lọt vào kho cha (danh sách cho phép PD29)
        r = bonao.chay_git(self.dl / "bonao", "status", "--porcelain")
        self.assertNotIn("kho-2", r.stdout)
        with self.assertRaises(ValueError):
            bonao.tao_bonao("Kho 2", self.dl)

    def test_thieu_git(self):
        from unittest import mock
        with mock.patch.object(bonao.shutil, "which", return_value=None):
            self.assertEqual(bonao.tao_bonao("kho-3", self.dl), "thieu_git")


if __name__ == "__main__":
    unittest.main()
