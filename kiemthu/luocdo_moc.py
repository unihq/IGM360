"""Dùng chung cho các bài "bản X giữ lược đồ 5" (QĐ905: bản hiện hành nâng lược đồ lên 6): đọc `PHIENBAN_LUOCDO` trong
`khoitao.py` ở commit mốc của bản đã đóng; câu kiểm của từng bài giữ nguyên. Máy không có git hoặc commit mốc thì bỏ qua bài."""
import re
import shutil
import subprocess
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]


def phienban_luocdo(tc, moc: str) -> int:
    if not shutil.which("git"):
        tc.skipTest("máy không có git")
    r = subprocess.run(["git", "show", moc + ":maychu/dulieu/khoitao.py"], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + moc)
    so = re.findall(r"^PHIENBAN_LUOCDO = (\d+)", r.stdout, re.M)
    tc.assertEqual(len(so), 1, moc)
    return int(so[0])
