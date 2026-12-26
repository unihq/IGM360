"""T1210-12 (QĐ1100): 14 tệp AGENTS.md khớp mã. Mỗi tệp mã nằm ngay trong thư mục phải được nhắc tên; tên tệp đã nhắc phải còn trong kho."""
import re
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
DUOI = {".py", ".js", ".html", ".sql", ".yml", ".mjs"}
TEN = re.compile(r"(?<![\w.*-])[\w.-]+\.(?:py|js|html|sql|yml|mjs)\b")
BO = {".git", ".venv", "venv", "node_modules", "__pycache__"}


def ds_tep():
    ra = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if ra.returncode == 0 and ra.stdout:
        return [Path(t) for t in ra.stdout.split("\n") if t and (GOC / t).is_file()]
    return [p.relative_to(GOC) for p in GOC.rglob("*") if p.is_file() and not BO & set(p.relative_to(GOC).parts)]   # vùng chứa không có git


class KiemTepHuongDanKhopMa(unittest.TestCase):
    def setUp(self):
        self.tep = ds_tep()
        self.huongdan = {p.parent: (GOC / p).read_text(encoding="utf-8") for p in self.tep if p.name == "AGENTS.md"}

    def test_du_tep_ma(self):
        self.assertEqual(len(self.huongdan), 14)
        for tm, chu in self.huongdan.items():
            with self.subTest(tm=tm.as_posix()):
                co = {p.name for p in self.tep if p.parent == tm and p.suffix in DUOI and p.name != "__init__.py"}
                self.assertEqual(sorted(co - set(TEN.findall(chu))), [])

    def test_khong_nhac_tep_khong_con(self):
        ten = {p.name for p in self.tep}
        for tm, chu in self.huongdan.items():
            with self.subTest(tm=tm.as_posix()):
                self.assertEqual(sorted(set(TEN.findall(chu)) - ten), [])


if __name__ == "__main__":
    unittest.main()
