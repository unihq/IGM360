"""Bài kiểm 0.10.1 phần P6 – đóng bản (phiếu dựng PD22, PD24; CDA SOAT-PD0101-CDA, SOAT-PD0101b; QA S10, S11; QĐ673).

PD22: 0 đổi dữ liệu – lược đồ giữ bản 5 và mọi tệp đổi so với 0.10.0 (bd069da) chỉ nằm trong 05 chỗ cho phép: giao diện
`maychu/web/giaodien/`, bài kiểm `kiemthu/`, `VERSION`, `THAYDOI.md`, đúng 01 tệp luồng `.github/workflows/dongimage.yml` (P7).
Tệp khác trong `maychu/` (thông số P01, API, khởi động) hay `tugop.yml`, `.github/cua/` là ĐỎ. PD24: không có nút "‹ Thu nhỏ" (QĐ673).
"""
import shutil
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
MOC = "bd069dae0a94c8be92d0464373b82b865cc3eea1"   # main 0.10.0 (QĐ670)
# 0.11.0 (QĐ689 0.10.1 đã gộp main = d9a2bc5; QĐ690 mở bản 0.11.0): khóa khoảng so đúng phạm vi 0.10.1 (bd069da..d9a2bc5) –
# câu kiểm giữ nguyên; không khóa thì mọi tệp 0.11.0 đổi (requirements.txt, maychu/…) đều bị tính là đổi của 0.10.1
MOC_HET = "d9a2bc50d8406a095076a9bc0190e24ec5c3f34a"   # main 0.10.1
CHO_PHEP = ("maychu/web/giaodien/", "kiemthu/")
CHO_PHEP_TEP = {"VERSION", "THAYDOI.md", ".github/workflows/dongimage.yml"}


class KiemDongBan(unittest.TestCase):
    def test_pd22_luoc_do_giu_ban_5(self):
        from kiemthu.luocdo_moc import phienban_luocdo
        self.assertEqual(phienban_luocdo(self, MOC_HET), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này

    @unittest.skipUnless(shutil.which("git"), "máy không có git")
    def test_pd22_chi_doi_tep_cho_phep(self):
        r = subprocess.run(["git", "diff", "--name-only", MOC, MOC_HET], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            self.skipTest("máy chạy không có commit mốc bd069da")
        doi = [x for x in r.stdout.splitlines() if x.strip()]
        ngoai = [x for x in doi if not x.startswith(CHO_PHEP) and x not in CHO_PHEP_TEP]
        self.assertEqual(ngoai, [], "tệp đổi ngoài 05 chỗ cho phép")

    @unittest.skipUnless(shutil.which("git"), "máy không có git")
    def test_pd23_thaydoi_khop_version(self):   # CPO chốt A: VERSION + mục THAYDOI anh duyệt lưu cùng 01 lần ("Bản 0.10.1")
        from maychu.hethong import capnhat
        # 0.11.0 (QĐ780 đóng bản): VERSION lên 0.11.0 – đọc VERSION, THAYDOI ở mốc main 0.10.1 (MOC_HET, cùng cách khóa trên);
        # câu kiểm giữ nguyên; bản 0.11.0 kiểm ở kiemthu/ban0110/test_dongban_0110.py
        doc = lambda tep: subprocess.run(["git", "show", MOC_HET + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
        rv, rt = doc("VERSION"), doc("THAYDOI.md")
        if rv.returncode or rt.returncode:
            self.skipTest("máy chạy không có commit mốc d9a2bc5")
        ban = rv.stdout.strip()
        muc = next((m for m in capnhat.phan_tich_thaydoi(rt.stdout) if m["ban"] == ban), None)
        self.assertIsNotNone(muc, f"THAYDOI thiếu mục {ban}")
        self.assertIn(ban, ("0.10.0", "0.10.1"))
        if ban == "0.10.1":   # 0.10.1 không nâng lược đồ (PD22)
            self.assertIs(muc["nang_dulieu"], False)
            self.assertTrue(muc["tomtat"] and len(muc["tomtat"]) < 50)

    def test_pd24_khong_nut_thu_nho(self):
        for tep in ("index.html", "app.js"):
            self.assertNotIn("Thu nhỏ", (GOC / "maychu" / "web" / "giaodien" / tep).read_text(encoding="utf-8"), tep)


if __name__ == "__main__":
    unittest.main()
