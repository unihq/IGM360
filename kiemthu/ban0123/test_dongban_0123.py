"""Bài kiểm 0.12.3 – đóng phần bộ não chung (QĐ828): VERSION 0.12.3 + mục THAYDOI (Tóm tắt + 03 dòng có gì mới, chữ CPO KIEMCHEO-0123 – bản nháp
chờ anh duyệt "Có gì mới" ở bước duyệt gộp, đổi chữ thì sửa DONG cùng lần). Không nâng lược đồ (0 bảng / 0 cột mới; chỉ mục tri
thức nằm ở tệp chỉ mục dựng lại được): "Nâng dữ liệu: không", giữ bản 5; Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục
0.12.2 đọc được ngay sau; dòng nguồn mã bên thứ ba có ở giấy phép. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.4 (QĐ854): VERSION lên 0.12.4 – đọc VERSION, THAYDOI ở mốc main 0.12.3 (cùng cách test_dongban_0122); câu kiểm giữ
# nguyên; bản 0.12.4 kiểm ở kiemthu/ban0124/test_dongban_0124.py
MOC_0123 = "3c748a7"
TOMTAT = 'Nền bộ não: sổ tri thức, sổ sự việc'
DONG = ['Khi trò chuyện, AI nhận kèm tối đa 06 mục tri thức khớp câu hỏi, khung riêng với 06 đoạn tài liệu kho, có 02 chỗ cho rủi ro và cơ hội. Sổ tri thức còn trống – AI bắt đầu tự học từ bản 0.12.4.', 'Cảm xúc anh thả và câu trả lời anh ghim được ghi lại làm nguyên liệu cho bộ não tự học.', 'Gỡ 01 tài liệu khỏi kho thì mục tri thức chỉ dựa vào tài liệu đó tự hết hiệu lực.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0123 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0123)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0123(unittest.TestCase):
    def test_version_0123(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.3")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.3", "0.12.2"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Ngăn Tài liệu, AI đọc kho khi trả lời")
        self.assertFalse(capnhat.co_nang_dulieu("0.12.2", "0.12.3", ds))   # 0.12.2 → 0.12.3 không nâng dữ liệu

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0123), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này

    def test_nguon_ben_thu_ba(self):   # QĐ471: tệp lấy mã có dòng nguồn, giấy phép + sổ nguồn gốc ghi phần 0.12.3
        for tep in ("maychu/dulieu/trithuc.py", "maychu/dulieu/chimuc.py", "maychu/hethong/mohinh/bonao_chen.py"):
            self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa", (GOC / tep).read_text(encoding="utf-8"), tep)
        gp = (GOC / "tailieu" / "Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertIn("0.12.3 T123-01, 02, 04", gp)
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        for t in ("0.12.3 T123-01", "0.12.3 T123-02", "0.12.3 T123-04"):
            self.assertIn(t, sn)


if __name__ == "__main__":
    unittest.main()
