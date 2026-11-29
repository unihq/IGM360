"""Bài kiểm 0.11.0 phần P2 – thư viện (phiếu PD04, PD05; QĐ459 anh duyệt thư viện, QĐ451; CPO PD-0110-CPO (2)).

PD04: `requirements.txt` ghim `pypdf==7.1.1` ngay sau `segno==1.6.6`; mọi dòng ghim `==`; edge-tts và 09 gói kèm KHÔNG thêm ở
đợt 1–2 (thêm ở đợt 3 cùng commit với mã dùng); `import edge_tts` 0 chỗ trong maychu; `pypdf` chỉ được nhập ở tệp bóc chữ.
PD05: mỗi gói ghim thêm từ 0.11.0 (so với main d9a2bc5) có tên trong `tailieu/Giayphep_Benthuba.md`.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
MOC = "d9a2bc5"   # main 0.10.1
TEP_BOC_CHU = {"maychu/hethong/mohinh/docchu.py"}   # PD20 (tên đề xuất ở phiếu dựng): tệp duy nhất được nhập pypdf


def doc(ten):
    return (GOC / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


def dong_thuvien(noi):
    return [d.strip() for d in noi.split("\n") if d.strip() and not d.strip().startswith("#")]


def ten_goi(dong):
    return re.split(r"[\[=<>!~ ;]", dong, maxsplit=1)[0].lower().replace("_", "-")


def nhap_trong_maychu(rx):
    kq = []
    for tep in sorted((GOC / "maychu").rglob("*.py")):
        if "__pycache__" not in tep.parts and rx.search(tep.read_text(encoding="utf-8")):
            kq.append(tep.relative_to(GOC).as_posix())
    return kq


def goi_them(cu, moi):
    """Tên gói ghim `==` có ở `moi` mà không có ở `cu`."""
    co = {ten_goi(d) for d in dong_thuvien(cu)}
    return [ten_goi(d) for d in dong_thuvien(moi) if "==" in d and ten_goi(d) not in co]


def thieu_giayphep(goi, giayphep):
    thap = giayphep.lower()
    return [g for g in goi if g not in thap]


class KiemThuVien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.req = doc("requirements.txt")

    def test_pd04_ghim_thuvien(self):
        ds = dong_thuvien(self.req)
        self.assertIn("pypdf==7.1.1", ds)
        self.assertEqual(ds[ds.index("segno==1.6.6") + 1], "pypdf==7.1.1", "đặt ngay sau dòng segno (phiếu PD04)")
        self.assertEqual([d for d in ds if not re.fullmatch(r"[A-Za-z0-9_.\-]+(?:\[[\w,]+\])?==[\w.]+", d)], [],
                         "mọi dòng ghim đúng bản bằng ==")
        self.assertEqual([d for d in ds if ten_goi(d) == "edge-tts"], [], "edge-tts thêm ở đợt 3 cùng mã dùng")
        self.assertEqual(nhap_trong_maychu(re.compile(r"^\s*(?:import|from)\s+edge_tts\b", re.M)), [])
        co_pypdf = nhap_trong_maychu(re.compile(r"^\s*(?:import|from)\s+pypdf\b", re.M))
        self.assertLessEqual(set(co_pypdf), TEP_BOC_CHU, "pypdf chỉ nhập ở tệp bóc chữ (PD20)")

    @unittest.skipUnless(shutil.which("git"), "máy không có git")
    def test_pd05_giayphep_ghi(self):
        r = subprocess.run(["git", "show", MOC + ":requirements.txt"], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            self.skipTest("máy chạy không có commit mốc d9a2bc5")
        them = goi_them(r.stdout, self.req)
        self.assertIn("pypdf", them)
        self.assertEqual(thieu_giayphep(them, doc("tailieu/Giayphep_Benthuba.md")), [],
                         "gói mới chưa ghi giấy phép ở tailieu/Giayphep_Benthuba.md")

    def test_pd05_bai_bat_duoc_loi(self):
        cu = "# chú thích\nfastapi==0.141.1\nsegno==1.6.6\n"
        moi = cu + "pypdf==7.1.1\nEdge_TTS==7.3.1\n"
        self.assertEqual(goi_them(cu, moi), ["pypdf", "edge-tts"])
        self.assertEqual(thieu_giayphep(["pypdf", "edge-tts"], "| pypdf | 7.1.1 | BSD-3-Clause |"), ["edge-tts"])


if __name__ == "__main__":
    unittest.main()
