"""Bài kiểm 0.12.1a T121a-09 – git của `sources/` (QĐ810 "Chọn A": giữ QĐ505 / QĐ474; CDA phiếu 24 K2, K8).

`sources/` nằm trong git bộ não; mỗi lần nạp 01 commit `kho:` chỉ chứa `sources/<mã H15>/<mã H16>.md`; tệp lạ trong bộ
não không vào commit; commit lỗi → `.md` xóa, H16 `loi`; không `.gitignore` loại `sources/`.
"""
import unittest
from unittest import mock

from kiemthu.ban0121.test_t121a06_kho import NenKho
from maychu.dulieu import bonao


class KiemT121a09(NenKho):
    def test_tep_la_khong_vao_commit_kho(self):
        goc = self.dl / "bonao" / "chung"
        (goc / "la.md").write_text("tệp lạ", encoding="utf-8")
        (goc / "sources" / "la2.md").write_text("tệp lạ 2", encoding="utf-8")
        self.git("-C", "chung", "add", "la.md")                                      # tệp lạ đã nằm trong chỉ mục git
        r = self.nap("BaoCao.pdf", self.pdf())
        h16 = r.json()["tailieu_id"]
        self.assertEqual(self.commit_kho(), [f"kho: nạp {h16}"])
        self.assertEqual(self.git("-C", "chung", "show", "--name-only", "--format=", "HEAD").split(),
                         [f"sources/{self.h15}/{h16}.md"])
        self.assertIn("la.md", self.git("-C", "chung", "diff", "--cached", "--name-only"))   # vẫn chờ, không lọt commit kho:

    def test_khong_gitignore_sources(self):
        self.nap("BaoCao.pdf", self.pdf())
        gi = self.dl / "bonao" / "chung" / ".gitignore"
        self.assertFalse(gi.exists() and "sources" in gi.read_text(encoding="utf-8"))
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(len(self.git("-C", "chung", "ls-files", "sources").split()), 1)

    def test_commit_loi_md_xoa_h16_loi(self):
        that = bonao.chay_git

        def hong(noi, *doi_so, git=None):
            if doi_so[:1] == ("commit",):
                return mock.Mock(returncode=1, stdout="", stderr="")
            return that(noi, *doi_so, git=git)
        with mock.patch.object(bonao, "chay_git", side_effect=hong):
            self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((self.h16()[0][2], self.md(), self.commit_kho()), ("loi", [], []))
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
