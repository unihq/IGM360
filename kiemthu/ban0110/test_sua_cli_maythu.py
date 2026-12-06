"""Bài tự chặn SUA-CLI-MAYTHU (CPO SU-CO-CLI-QA 06/12/2026; QĐ681 (4); quy tắc 24/11/2026 "bài kiểm không gọi CLI AI thật").

Sự cố: máy thử Windows (uvicorn, maythu_ci.py) mở màn 13 → dangnhap_goi.trang_thai() gọi `claude auth status --json` THẬT trên máy
anh, vì môi trường máy thử không đặt IGM360_CLAUDE_CLI / IGM360_CODEX_CLI và PATH còn claude. Sửa ở bộ dựng máy thử dùng chung
(maythu_ci.moi_truong_khong_cli + kiem_khong_cli), không đổi mã sản phẩm (VPS cần lệnh này).
Bài: máy thử bật mà _cli() hoặc PATH tìm được tệp CLI thật → đỏ.
"""
import importlib.util
import inspect
import os
import stat
import tempfile
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]


def nap():
    sp = importlib.util.spec_from_file_location("maythu_ci_cli", GOC / "kiemthu" / "giaodien" / "maythu_ci.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class KiemMayThuKhongCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = nap()

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tam = Path(t.name)
        self.bin = self.tam / "bin_gia"
        self.bin.mkdir()
        for ten in ("claude", "claude.cmd", "codex", "codex.cmd"):   # tệp giả mang tên CLI (không chạy) – chỉ để PATH "tìm thấy"
            p = self.bin / ten
            p.write_text("", encoding="utf-8")
            p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.env0 = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ.get("PATH", ""),
                         IGM360_CLAUDE_CLI=str(self.bin / "claude"), IGM360_CODEX_CLI=str(self.bin / "codex"),
                         IGM360_THUMUC_DULIEU=str(self.tam / "dulieu"), IGM360_LICH="tat")

    def test_chua_lam_sach_thi_bat_duoc(self):   # chiều đỏ: môi trường cũ (CLI có trên PATH / biến trỏ tệp có thật) → kiểm phải báo
        thay = self.m.kiem_khong_cli(self.env0)
        self.assertTrue(thay, "kiểm không bắt được CLI có thật")
        self.assertTrue(any(str(self.bin) in x for x in thay), thay)

    def test_lam_sach_thi_khong_con_cli(self):   # chiều xanh: sau moi_truong_khong_cli, _cli() trỏ tệp không có, PATH không còn claude / codex
        env = self.m.moi_truong_khong_cli(self.env0, self.tam)
        self.assertEqual(self.m.kiem_khong_cli(env), [])
        self.assertNotIn(str(self.bin), env["PATH"].split(os.pathsep))
        for bien in ("IGM360_CLAUDE_CLI", "IGM360_CODEX_CLI"):
            self.assertFalse(Path(env[bien]).exists(), bien)
            self.assertTrue(Path(env[bien]).is_relative_to(self.tam), bien)   # trỏ vào thư mục tạm của lượt
        self.assertEqual(env["IGM360_THUMUC_DULIEU"], self.env0["IGM360_THUMUC_DULIEU"])   # giữ các biến khác

    def test_kiem_loi_thi_chua_dat(self):   # CDA 109 O1: phép kiểm không chạy được / không in gì → tính CHƯA ĐẠT (không trả rỗng)
        from unittest import mock
        for rc, ra in ((1, ""), (0, ""), (0, "  \n")):
            with self.subTest(rc=rc, ra=ra), mock.patch.object(self.m.subprocess, "run",
                                                               return_value=mock.Mock(returncode=rc, stdout=ra, stderr="lỗi")):
                self.assertTrue(self.m.kiem_khong_cli({}), "kiểm lỗi mà vẫn trả rỗng")

    def test_bien_cli_tro_tep_that_ngoai_path(self):   # CDA 109 O2: biến CLI trỏ tệp có thật NGOÀI PATH – chỉ _cli() mới thấy
        ngoai = self.tam / "ngoai_path"
        ngoai.mkdir()
        for bien, ten in (("IGM360_CLAUDE_CLI", "cli_rieng_1"), ("IGM360_CODEX_CLI", "cli_rieng_2")):
            with self.subTest(bien=bien):
                tep = ngoai / ten
                tep.write_text("", encoding="utf-8")
                env = self.m.moi_truong_khong_cli(self.env0, self.tam)   # PATH sạch, 02 biến trỏ tệp không có
                env[bien] = str(tep)
                self.assertEqual([str(tep)], self.m.kiem_khong_cli(env))

    def test_may_thu_khong_cham_npm(self):   # CPO 06/12 "dò npm": npm chỉ chạy trong nangcli.nang() – vào bằng nút "Nâng công cụ AI"
        # (POST /capnhat/congcu_ai/nang) hoặc lịch nền. Máy thử: 0 ca gọi đường nâng + lịch tắt → không chạm npm.
        for ten in ("ca_giaodien.mjs", "chay_do.mjs", "maythu_ci.py"):
            self.assertNotIn("congcu_ai/nang", (GOC / "kiemthu" / "giaodien" / ten).read_text(encoding="utf-8"), ten)
        self.assertIn('IGM360_LICH="tat"', inspect.getsource(self.m.main))

    def test_loc_path_du_ca_claude_va_codex(self):   # CDA 109 O3: thư mục chỉ có claude hoặc chỉ có codex đều bị bỏ khỏi PATH
        self.assertEqual(set(self.m.CLI_THAT), {"claude", "codex"})
        for ten in ("claude", "codex"):
            with self.subTest(ten=ten):
                rieng = self.tam / ("chi_" + ten)
                rieng.mkdir()
                for duoi in ("", ".cmd"):
                    p = rieng / (ten + duoi)
                    p.write_text("", encoding="utf-8")
                    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                env = self.m.moi_truong_khong_cli(dict(self.env0, PATH=str(rieng) + os.pathsep + os.environ.get("PATH", "")), self.tam)
                self.assertNotIn(str(rieng), env["PATH"].split(os.pathsep))

    def test_main_dung_truoc_khi_bat_may_chu(self):   # nối đúng chỗ: môi trường máy chủ thử đi qua 02 hàm, kiểm TRƯỚC khi chạy uvicorn
        nguon = inspect.getsource(self.m.main)
        i_moi, i_kiem, i_bat = nguon.index("moi_truong_khong_cli("), nguon.index("kiem_khong_cli("), nguon.index('"uvicorn"')
        self.assertLess(i_moi, i_kiem)
        self.assertLess(i_kiem, i_bat)
        self.assertIn("SystemExit", nguon[i_kiem:i_bat])

    def test_main_dung_khi_con_cli(self):   # chạy thật main(): kiểm báo còn CLI → SystemExit, KHÔNG bật máy chủ thử (0 lần Popen)
        from unittest import mock
        (self.tam / "luot").mkdir()
        # Popen nổ AssertionError (không phải SystemExit) → bỏ chặn trong main() thì bài đỏ ngay, không treo vòng chờ máy chủ
        with mock.patch.object(self.m, "kiem_khong_cli", return_value=["gia/claude"]) as kiem, \
                mock.patch.object(self.m.subprocess, "Popen", side_effect=AssertionError("đã bật máy chủ thử")) as bat, \
                mock.patch.object(self.m.tempfile, "mkdtemp", return_value=str(self.tam / "luot")), \
                mock.patch.object(self.m, "che"):
            with self.assertRaises(SystemExit) as kq:
                self.m.main()
        self.assertIn("gia/claude", str(kq.exception))
        kiem.assert_called_once()
        self.assertTrue(Path(kiem.call_args[0][0]["IGM360_CLAUDE_CLI"]).is_relative_to(self.tam / "luot"))
        bat.assert_not_called()


if __name__ == "__main__":
    unittest.main()
