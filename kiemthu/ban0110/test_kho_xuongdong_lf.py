"""Bài tự chặn (QĐ681 (4); CPO 06/12/2026 sau lỗi a51fdd8): tệp chữ trong kho lưu xuống dòng LF, không lọt CRLF.

Lỗi đã gặp: commit kèm `-c core.autocrlf=false` trên Windows ghi cả app.js, test_m13_ut.py thành CRLF (diff cả tệp, đè dòng).
Đọc chỉ mục git (`git ls-files --eol`, cột "i/…" = bản trong kho), nên đúng trên Windows (cây làm việc CRLF do autocrlf),
trong hộp Docker và máy GitHub. Tệp nhị phân (i/-text) và *.svg (.gitattributes -text, QĐ170) không xét.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]


def dong_eol() -> list[tuple[str, str]]:
    """[(cột i/…, đường tệp)] của mọi tệp trong chỉ mục."""
    r = subprocess.run(["git", "-c", "safe.directory=*", "ls-files", "--eol", "-z"], cwd=GOC, capture_output=True, timeout=60)
    if r.returncode != 0:
        raise unittest.SkipTest("không đọc được chỉ mục git: " + r.stderr.decode("utf-8", "replace")[:200])
    kq = []
    for muc in r.stdout.split(b"\0"):
        if not muc:
            continue
        dau, _, ten = muc.decode("utf-8", "replace").partition("\t")
        kq.append((dau.split()[0], ten))
    return kq


def tep_crlf(ds) -> list[str]:
    return [ten for i, ten in ds if i in ("i/crlf", "i/mixed") and not ten.lower().endswith(".svg")]


@unittest.skipIf(shutil.which("git") is None, "máy không có git")
class KiemXuongDongLF(unittest.TestCase):
    def test_kho_khong_crlf(self):
        ds = dong_eol()
        self.assertGreater(len(ds), 100)                       # đọc được thật cả kho, không phải danh sách rỗng
        self.assertIn("maychu/web/giaodien/app.js", {t for _, t in ds})
        self.assertEqual(tep_crlf(ds), [], "tệp lưu CRLF trong kho – commit lại bằng cấu hình kho (core.autocrlf)")

    def test_ham_loc_bat_dung(self):                           # bài tự kiểm hàm lọc: CRLF / lẫn bị bắt, LF / nhị phân / svg bỏ qua
        ds = [("i/crlf", "maychu/a.py"), ("i/mixed", "b.js"), ("i/lf", "c.css"), ("i/-text", "d.png"), ("i/crlf", "e.SVG"),
              ("i/none", "f")]
        self.assertEqual(tep_crlf(ds), ["maychu/a.py", "b.js"])


if __name__ == "__main__":
    unittest.main()
