"""Bài kiểm 0.12.1a T121a-02 – 01 hàm ghi + commit chỉ máy chủ trong bộ não (QĐ474, QĐ814; CDA phiếu 24 mục 6.7.4 K1, K2).

K1: đường do máy chủ dựng từ mã; `resolve()` phải nằm trong `bonao/<bộ não>/`; từ chối liên kết tượng trưng ở mọi cấp,
phần tên `.git` / `HEAD` (không phân biệt hoa thường), `..`, đường tuyệt đối.
K2: 01 hàm ghi; giữ `KHOA_GIT` suốt ghi + commit; `git add -- <đường>` đúng tệp (không `-A`); chạy qua `chay_git`;
tệp lạ trong bộ não không vào commit; 02 lần ghi cùng lúc → 02 commit không lẫn tệp.
"""
import os
import threading
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao


class KiemT121a02(NenP7):
    def gitc(self, *doi_so):
        return bonao.chay_git(self.dl / "bonao" / "chung", *doi_so)

    def tep_commit(self, ref="HEAD"):
        return sorted(self.gitc("show", "--name-only", "--format=", ref).stdout.split())

    def test_phan_ten_bi_tu_choi(self):
        for phan in (("sources", ".git", "x.md"), ("HEAD",), ("sources", "head"), ("a", ".GIT", "x"), ("..", "x"),
                     ("sources", ".."), ("/etc", "x"), ("a/b",), ("a\\b",), ("",), (".an",), ("sources", "a b.md"),
                     ("sources", "x\x00.md")):
            with self.assertRaises(bonao.LoiDuong, msg=repr(phan)):
                bonao.duong_trong("chung", *phan, thumuc_dl=self.dl)
        p = bonao.duong_trong("chung", "sources", "01ABC", "01DEF.md", thumuc_dl=self.dl)
        self.assertEqual(p, self.dl / "bonao" / "chung" / "sources" / "01ABC" / "01DEF.md")
        with self.assertRaises(ValueError):
            bonao.duong_trong("../x", "sources", thumuc_dl=self.dl)

    @unittest.skipUnless(os.name == "posix", "liên kết tượng trưng: máy GitHub (Linux) kiểm")
    def test_lien_ket_tuong_trung_bi_tu_choi(self):
        self.can_git()
        ngoai = self.dl / "ngoai"
        ngoai.mkdir()
        nguon = self.dl / "bonao" / "chung" / "sources"
        (nguon / "lk").symlink_to(ngoai, target_is_directory=True)
        with self.assertRaises(bonao.LoiDuong):
            bonao.ghi_va_commit("chung", ("sources", "lk", "x.md"), "chữ", "kho: thử", thumuc_dl=self.dl)
        self.assertEqual(list(ngoai.iterdir()), [])
        # cả `sources/` là liên kết tượng trưng
        os.rename(nguon, self.dl / "bonao" / "chung" / "sources_cu")
        nguon.symlink_to(ngoai, target_is_directory=True)
        with self.assertRaises(bonao.LoiDuong):
            bonao.ghi_va_commit("chung", ("sources", "x.md"), "chữ", "kho: thử", thumuc_dl=self.dl)
        self.assertEqual(list(ngoai.iterdir()), [])

    def test_commit_loi_hoan_tac_sach(self):   # CDA SOAT-0121a N1: commit lỗi → git status sạch, tệp mới xóa, tệp cũ về HEAD
        self.can_git()
        from unittest import mock
        chung = self.dl / "bonao" / "chung"
        goc_chay = bonao.chay_git

        def hong(goc, *doi_so, **kw):
            if doi_so and doi_so[0] == "commit":
                import subprocess
                return subprocess.CompletedProcess(doi_so, 1, "", "hỏng")
            return goc_chay(goc, *doi_so, **kw)
        with mock.patch.object(bonao, "chay_git", hong):
            with self.assertRaises(bonao.LoiGhi):
                bonao.ghi_va_commit("chung", ("sources", "01H15", "moi.md"), "mới", "kho: nạp moi", thumuc_dl=self.dl)
        self.assertFalse((chung / "sources" / "01H15" / "moi.md").exists())
        self.assertEqual(self.gitc("status", "--porcelain").stdout.strip(), "")
        bonao.ghi_va_commit("chung", ("sources", "01H15", "cu.md"), "bản 1", "kho: nạp cu", thumuc_dl=self.dl)
        with mock.patch.object(bonao, "chay_git", hong):
            with self.assertRaises(bonao.LoiGhi):
                bonao.ghi_va_commit("chung", ("sources", "01H15", "cu.md"), "bản 2", "kho: sửa cu", thumuc_dl=self.dl)
        self.assertEqual((chung / "sources" / "01H15" / "cu.md").read_text(encoding="utf-8"), "bản 1")
        self.assertEqual(self.gitc("status", "--porcelain").stdout.strip(), "")

    def test_ghi_va_commit_dung_tep(self):
        self.can_git()
        chung = self.dl / "bonao" / "chung"
        (chung / "la.md").write_text("tệp lạ", encoding="utf-8")                   # tệp lạ không vào commit
        self.gitc("add", "--", "la.md")                                              # kể cả khi đã nằm trong chỉ mục
        p = bonao.ghi_va_commit("chung", ("sources", "01H15", "01H16.md"), "# Tài liệu\n", "kho: nạp 01H16",
                                thumuc_dl=self.dl)
        self.assertEqual(p["duong"], chung / "sources" / "01H15" / "01H16.md")
        self.assertTrue(p["commit"])
        self.assertEqual(self.tep_commit(), ["sources/01H15/01H16.md"])
        self.assertEqual(self.gitc("log", "-1", "--format=%s").stdout.strip(), "kho: nạp 01H16")
        self.assertEqual(p["duong"].read_text(encoding="utf-8"), "# Tài liệu\n")
        if os.name == "posix":
            self.assertEqual(p["duong"].stat().st_mode & 0o777, 0o600)
            self.assertEqual(p["duong"].parent.stat().st_mode & 0o777, 0o700)
        # cùng chữ lần 2 → không commit thêm
        p2 = bonao.ghi_va_commit("chung", ("sources", "01H15", "01H16.md"), "# Tài liệu\n", "kho: nạp lại",
                                 thumuc_dl=self.dl)
        self.assertIsNone(p2["commit"])
        self.assertEqual(self.gitc("rev-list", "--count", "HEAD").stdout.strip(), "2")

    def test_tien_to_commit(self):
        self.can_git()
        with self.assertRaises(ValueError):
            bonao.ghi_va_commit("chung", ("sources", "x.md"), "chữ", "tự do", thumuc_dl=self.dl)
        self.assertFalse((self.dl / "bonao" / "chung" / "sources" / "x.md").exists())

    def test_02_lan_ghi_cung_luc(self):
        self.can_git()
        loi = []

        def chay(i):
            try:
                bonao.ghi_va_commit("chung", ("sources", "01H15", f"0{i}.md"), f"chữ {i}\n", f"kho: nạp 0{i}",
                                    thumuc_dl=self.dl)
            except Exception as e:  # noqa: BLE001
                loi.append(e)

        ds = [threading.Thread(target=chay, args=(i,)) for i in (1, 2)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(60)
        self.assertEqual(loi, [])
        for ref in ("HEAD", "HEAD~1"):
            self.assertEqual(len(self.tep_commit(ref)), 1, ref)                       # mỗi commit đúng 01 tệp
        self.assertEqual(sorted(self.tep_commit("HEAD") + self.tep_commit("HEAD~1")),
                         ["sources/01H15/01.md", "sources/01H15/02.md"])

    def test_commit_loi_bao_loi(self):
        self.can_git()
        from unittest import mock
        that = bonao.chay_git

        def gia(noi, *doi_so, **kw):
            if doi_so and doi_so[0] == "commit":
                class R:
                    returncode = 1
                    stdout = ""
                    stderr = "lỗi giả"
                return R()
            return that(noi, *doi_so, **kw)

        with mock.patch.object(bonao, "chay_git", side_effect=gia):
            with self.assertRaises(bonao.LoiGhi):
                bonao.ghi_va_commit("chung", ("sources", "01H15", "loi.md"), "chữ", "kho: lỗi", thumuc_dl=self.dl)


if __name__ == "__main__":
    unittest.main()
