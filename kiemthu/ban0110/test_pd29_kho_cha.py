"""Bài kiểm 0.11.0 P7 – PD29: kho git thư mục cha `bonao/` (T28, L03; CDA phiếu 16 mục 9.41 – `.gitignore` danh sách cho
phép, CPO áp A 27/11/2026). Kho `chung/` (0.10.0) không bị ghi thành kho lồng (0 mục gitlink 160000); chạy 02 lần không đổi.
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7, tep_loi
from maychu.dulieu import bonao


class KiemPD29(NenP7):
    def test_pd29_kho_cha(self):
        self.can_git()
        b = self.dl / "bonao"
        self.assertTrue(bonao.la_kho_git(b))                                   # tao_het → khoi_tao đã tạo kho cha
        self.assertTrue(bonao.la_kho_git(b / "chung"))
        self.assertEqual((b / ".gitignore").read_text(encoding="utf-8"),
                         "/*\n!/.gitignore\n!/Quytac_Chung_AI.md\n!/Quytac_Tuhoc_Bonao.md\n!/Quytac_Chung_AI/\n")
        # tệp lạ ở gốc, tệp trong bộ não chung: không vào kho cha; tệp quy tắc: vào
        (b / "chung" / "baihoc.md").write_text("bài học", encoding="utf-8")
        (b / "Chimuc_Bonao.sqlite3").write_bytes(b"x")
        (b / "Quytac_Chung_AI.md").write_text(tep_loi(), encoding="utf-8")
        (b / "Quytac_Chung_AI" / ".ngung").mkdir(parents=True)
        (b / "Quytac_Chung_AI" / ".ngung" / "PL-1.md").write_text("pl", encoding="utf-8")
        self.git("add", "-A")
        dong = self.git("ls-files", "-s").splitlines()
        ten = sorted(x.split("\t", 1)[1] for x in dong)
        self.assertEqual(ten, [".gitignore", "Quytac_Chung_AI.md", "Quytac_Chung_AI/.ngung/PL-1.md"])
        self.assertFalse([x for x in dong if x.startswith("160000")])         # 0 mục gitlink
        # chạy 02 lần không đổi: không init lại, không ghi lại .gitignore
        st = (b / ".gitignore").stat().st_mtime_ns
        head = (b / ".git" / "HEAD").read_bytes()
        for _ in range(2):
            self.assertEqual(bonao.khoi_tao(self.dl), {"chung": "co_san"})
            self.assertEqual(bonao.khoi_tao_cha(self.dl), "co_san")
        self.assertEqual(((b / ".gitignore").stat().st_mtime_ns, (b / ".git" / "HEAD").read_bytes()), (st, head))

    def test_pd29_gitignore_cu_duoc_sua(self):
        """Kho cha có `.gitignore` khác (vd. bản đề xuất cũ `/*/`) → ghi lại đúng danh sách cho phép, đưa vào chỉ mục."""
        self.can_git()
        b = self.dl / "bonao"
        (b / ".gitignore").write_text("/*/\n!/Quytac_Chung_AI/\n", encoding="utf-8")
        self.assertEqual(bonao.khoi_tao_cha(self.dl), "co_san")
        self.assertEqual((b / ".gitignore").read_text(encoding="utf-8"), bonao.GITIGNORE_CHA)
        self.assertIn(".gitignore", self.git("ls-files").splitlines())

    def test_pd29_thieu_git(self):
        with mock.patch.object(bonao.shutil, "which", return_value=None):
            self.assertEqual(bonao.khoi_tao_cha(self.dl), "thieu_git")
            self.assertFalse(bonao.kho_cha_san_sang(self.dl))


if __name__ == "__main__":
    unittest.main()
