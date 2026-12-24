"""Bài kiểm 0.12.1 – phần 0.12.1a (QĐ816, anh 10/12/2026 20:25 ảnh 504 "…Còn lại duyệt cột xanh"): VERSION 0.12.1 (CPO TL
HOI-QĐ816-4: QĐ806 mỗi phần 01 số bản, capnhat.py chỉ nhận 03 số) + mục THAYDOI anh duyệt (Tóm tắt, 05 dòng có gì mới);
"Nâng dữ liệu: có" (CPO tự quyết QĐ723: lần chạy đầu ghi bonao/chung, dựng chỉ mục → sao lưu trước khi cập nhật), lược đồ giữ
bản 5; Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục 0.12.0 đọc được ngay sau. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.2 (QĐ823): VERSION lên 0.12.2 – đọc VERSION, THAYDOI ở mốc main 0.12.1 (cùng cách test_dongban_0120); câu kiểm giữ
# nguyên; bản 0.12.2 kiểm ở kiemthu/ban0122/test_dongban_0122.py
MOC_0121 = "8b12baa"
TOMTAT = "Kết nối Google Drive, nền kho tài liệu"
DONG = [   # nguyên văn ảnh 504 mục 1 (QĐ816), bỏ dấu cách không ngắt để so
    "Nguồn dữ liệu: thẻ Google Drive mới. Tài khoản Chủ dán Mã ứng dụng Google và Mã bí mật ứng dụng, sao chép Địa chỉ chuyển về "
    "dán vào trang Google rồi bấm Kết nối; bấm Ngừng để thôi nối. Tài khoản khác chỉ xem trạng thái.",
    "Kho tài liệu chỉ nhận tệp khi đã kết nối Google Drive; chưa nối thì máy chủ không giữ gì.",
    "Tệp gốc lưu trên Google Drive của bạn; máy chủ chỉ giữ bản chữ để AI tìm.",
    "Mỗi tệp tối đa 300 MB; tài liệu dài hơn 2.000.000 ký tự thì kho chỉ đọc phần đầu và báo.",
    "Màn nạp tài liệu có ở bản sau (0.12.1b).",
]


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0121 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0121)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0121(unittest.TestCase):
    def test_version_0121(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.1")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.1", "0.12.0"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], True)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Tự ngắt tài khoản AI bị hãng khóa")
        self.assertTrue(capnhat.co_nang_dulieu("0.12.0", "0.12.1", ds))    # cập nhật từ 0.12.0 → sao lưu trước

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0121), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
