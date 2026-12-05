"""Bài cuối của bộ (tên `zz` để chạy sau cùng theo thứ tự tên): 0 lần ghi vào thư mục dữ liệu mặc định `/dulieu`.

CDA KT-Y46-4a (việc 10 Y46): móc ở `kiemthu/__init__.py` ghi lại mọi lần ghi; bài này hỏng nếu có lần nào, kèm tên bài
và đường tệp để sửa bài đó (đặt IGM360_THUMUC_DULIEU về thư mục tạm, hoặc giả lập phần ghi).
Chạy riêng 01 tệp này thì chỉ kiểm được móc, không kiểm được các bài khác.
"""
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import kiemthu


class KiemKhongGhiDulieuThat(unittest.TestCase):
    def test_moc_bat_duoc_lan_ghi_that(self):
        """Móc đã cài và bắt được sự kiện thật: tạm coi 01 thư mục tạm là "thư mục mặc định" rồi ghi thật vào đó."""
        truoc = len(kiemthu.GHI_DULIEU_THAT)
        with tempfile.TemporaryDirectory() as tam, tempfile.TemporaryDirectory() as khac:
            goc = os.path.join(tam, "dulieu")
            with mock.patch.object(kiemthu, "DULIEU_MACDINH", os.path.normcase(os.path.abspath(goc))):
                os.mkdir(goc)                                                    # os.mkdir
                with open(os.path.join(goc, "a.json"), "w", encoding="utf-8") as f:   # open ghi
                    f.write("{}")
                with open(os.path.join(goc, "a.json"), encoding="utf-8") as f:   # chỉ đọc: không tính
                    f.read()
                sqlite3.connect(os.path.join(goc, "Nhatky.sqlite3")).close()     # sqlite3.connect
                os.replace(os.path.join(goc, "a.json"), os.path.join(goc, "b.json"))   # os.rename
                with open(os.path.join(khac, "c.json"), "w", encoding="utf-8") as f:   # thư mục khác: không tính
                    f.write("{}")
                shutil.rmtree(goc)                                               # shutil.rmtree, os.remove…
        moi = kiemthu.GHI_DULIEU_THAT[truoc:]
        del kiemthu.GHI_DULIEU_THAT[truoc:]                                     # lượt thử móc, không phải bài ghi thật
        su_kien = [x[1] for x in moi]
        for s in ("os.mkdir", "open", "sqlite3.connect", "os.rename", "shutil.rmtree"):
            self.assertIn(s, su_kien)
        self.assertFalse(any(x[2].endswith("c.json") for x in moi))
        self.assertEqual(sum(1 for x in moi if x[1] == "open" and x[2].endswith("a.json")), 1)   # lần đọc không tính
        self.assertTrue(all(x[0].endswith("test_moc_bat_duoc_lan_ghi_that") for x in moi))

    def test_moc_bat_duoc_lan_chay_npm(self):
        """Móc bắt lần chạy npm (ghi lại trước khi chạy): thử bằng tên không có trên máy nên không chạy gì."""
        import subprocess
        truoc = len(kiemthu.GOI_NPM_THAT)
        with tempfile.TemporaryDirectory() as tam:
            gia = os.path.join(tam, "khongco", "npm")
            with self.assertRaises(OSError):
                subprocess.run([gia, "--version"], capture_output=True)
        moi = kiemthu.GOI_NPM_THAT[truoc:]
        del kiemthu.GOI_NPM_THAT[truoc:]
        self.assertEqual([x[1] for x in moi], ["npm"])
        self.assertTrue(moi[0][0].endswith("test_moc_bat_duoc_lan_chay_npm"))

    def test_moc_bat_duoc_lan_goi_ai_that(self):
        """SUA-MOC-AI: móc bắt lần chạy CLI AI thật gọi tên trần, kể cả máy không cài; CLI giả trong thư mục tạm và
        đường không có trên máy thì không tính. Phần 01 gọi thẳng sự kiện kiểm (không tạo tiến trình); phần 02 chạy
        thật qua subprocess với tệp chạy không có (args[0] là tên trần) nên không chạy gì."""
        import subprocess
        import sys
        truoc = len(kiemthu.GOI_AI_THAT)
        with tempfile.TemporaryDirectory() as tam:
            gia = os.path.join(tam, "claude")                                    # CLI giả của bài kiểm: không tính
            open(gia, "w", encoding="utf-8").close()
            khongco = os.path.join(os.path.abspath(os.sep), "khong_co_igm360", "codex")   # ngoài thư mục tạm, không có
            for exe, args in (("claude", ["claude", "-p", "x"]), ("codex", ["codex", "exec", "x"]),
                              (None, '"claude.exe" -p x'), (None, "codex.cmd exec x"),
                              (gia, [gia, "-p"]), (khongco, [khongco, "exec"]), ("node", ["node", "a.js"])):
                sys.audit("subprocess.Popen", exe, args, None, None)
            with self.assertRaises(OSError):
                subprocess.run(["claude", "--version"], executable=os.path.join(tam, "khongco", "x"), capture_output=True)
        moi = kiemthu.GOI_AI_THAT[truoc:]
        del kiemthu.GOI_AI_THAT[truoc:]                                          # lượt thử móc, không phải bài gọi thật
        self.assertEqual([x[1] for x in moi], ["claude", "codex", "claude.exe", "codex.cmd", "claude"])
        self.assertTrue(all(x[0].endswith("test_moc_bat_duoc_lan_goi_ai_that") for x in moi))

    def test_dau_lenh_duong_co_dau_cach(self):
        """CDA SOAT-MOC-AI N-MOC-1: phần tử đầu danh sách giữ nguyên đường có dấu cách; chuỗi đã ghép vẫn lấy chữ đầu."""
        BS = chr(92)
        duong = "C:" + BS + "a b" + BS + "claude.cmd"
        self.assertEqual(kiemthu._dau_lenh([duong]), duong)
        self.assertEqual(kiemthu._dau_lenh((duong, "-p", "x")), duong)
        self.assertEqual(kiemthu._dau_lenh(["D:/x y/codex", "exec"]), "D:/x y/codex")
        self.assertEqual(kiemthu._dau_lenh('"' + duong + '" -p x'), duong)
        self.assertEqual(kiemthu._dau_lenh("codex.cmd exec x"), "codex.cmd")
        self.assertIsNone(kiemthu._dau_lenh([]))

    def test_zz_khong_bai_nao_goi_ai_that(self):
        ds = sorted(set(kiemthu.GOI_AI_THAT))
        self.assertEqual(ds, [], "Bài kiểm chạy CLI AI thật (claude, codex):\n" + "\n".join(f"  {b} · {t}" for b, t in ds))

    def test_zz_khong_bai_nao_chay_npm_that(self):
        ds = sorted(set(kiemthu.GOI_NPM_THAT))
        self.assertEqual(ds, [], "Bài kiểm chạy npm thật:\n" + "\n".join(f"  {b} · {t}" for b, t in ds))

    def test_zz_khong_bai_nao_ghi_dulieu_that(self):
        ds = sorted(set(kiemthu.GHI_DULIEU_THAT))
        self.assertEqual(ds, [], "Bài kiểm ghi vào thư mục dữ liệu mặc định /dulieu:\n"
                         + "\n".join(f"  {b} · {s} · {p}" for b, s, p in ds))


class G14KhongGhiThumucCanh(unittest.TestCase):
    """G14 dò chung (L01-0110, L02-0110): sau toàn bộ bài, thư mục CLAUDE_CONFIG_DIR / CODEX_HOME có lúc nạp bộ bài"""
    """không có tệp mới (CLI giả của bài nào đó đã ghi vào thư mục đăng nhập – sửa setUp bài đó bỏ biến)."""
    def test_g14_khong_ghi_thumuc_canh(self):
        moi = {b: sorted(kiemthu._chup_tep(d) - truoc) for b, (d, truoc) in kiemthu.THUMUC_CANH.items()}
        self.assertEqual({b: v for b, v in moi.items() if v}, {}, "tệp mới trong thư mục đăng nhập (tên biến: tệp)")

    def test_g14_bat_duoc_tep_moi(self):   # bài tự chứng minh: tạo 01 tệp trong thư mục canh → so ra 01 tệp mới
        d = kiemthu.THUMUC_CANH["CLAUDE_CONFIG_DIR"][0]
        truoc = kiemthu._chup_tep(d)   # so với lúc này, không với lúc nạp (bài khác rò thì bài trên đã báo)
        tep = os.path.join(d, "g14_thu.txt")
        open(tep, "w", encoding="utf-8").close()
        try:
            self.assertEqual(sorted(kiemthu._chup_tep(d) - truoc), ["g14_thu.txt"])
        finally:
            os.remove(tep)


class RacTamKhongSot(unittest.TestCase):
    """RAC-TAM (CPO 29/11): bộ bài không để lại thư mục igm360_* mới trong thư mục tạm (ổ C của anh đầy nhanh)."""

    def test_rac_tam_thumuc_canh_tu_don(self):
        """01 tiến trình con nạp `kiemthu` (không đặt CLAUDE_CONFIG_DIR) → tạo thư mục canh; thoát xong thư mục đó phải mất."""
        import subprocess
        import sys
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        r = subprocess.run([sys.executable, "-c", "import kiemthu, os; print(os.environ['CLAUDE_CONFIG_DIR'])"],
                           cwd=goc, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        d = r.stdout.strip().splitlines()[-1]
        self.assertTrue(os.path.basename(d).startswith("igm360_canh_claude_"), d)
        self.assertFalse(os.path.exists(d), f"thư mục canh còn sót: {d}")

    def test_rac_tam_khong_thumuc_igm360_moi(self):
        con = {t for t in os.listdir(tempfile.gettempdir()) if t.startswith("igm360_")}
        canh = os.path.basename(kiemthu.THUMUC_CANH_TU_TAO or "")
        moi = sorted(con - kiemthu.TAM_IGM_LUC_NAP - {canh})
        self.assertEqual(moi, [], f"bài kiểm để lại thư mục tạm: {moi[:5]}")


if __name__ == "__main__":
    unittest.main()
