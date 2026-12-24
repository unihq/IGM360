"""Bài kiểm 0.12.6 – đóng bản (QĐ880 "Có gì mới" anh duyệt nguyên văn 08 dòng): VERSION 0.12.6 + mục THAYDOI (Tóm tắt
+ 08 dòng). "Nâng dữ liệu: có" – 0 bảng, 0 cột, lược đồ giữ bản 5; lúc khởi động máy chủ bản cũ thêm 03 dòng thông số
(ngưỡng lệch tỷ giá, 02 danh sách mở rộng). Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục 0.12.5 đọc được ngay sau;
lượt 0.12.5 → 0.12.6 tính là có nâng dữ liệu. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.7 (QĐ886): VERSION lên 0.12.7 – đọc VERSION, THAYDOI ở mốc main 0.12.6 (cùng cách test_dongban_0125); câu kiểm giữ
# nguyên; bản 0.12.7 kiểm ở kiemthu/ban0127/test_dongban_0127.py
MOC_0126 = "80df5c8"
TOMTAT = 'Bộ mã chung, tỷ giá Vietcombank'
DONG = [
    'Màn Bộ mã chung (máy tính và điện thoại): danh mục Kho, SKU, Barcode, Combo, Ghép mã ngoài, Tài khoản, Nhà cung cấp, Khoản chi, Giá vốn tạm tính… Thêm, sửa (Sửa lỗi gõ hoặc Thay đổi từ ngày), ngừng, dùng lại, xóa, bỏ ghép, xem lịch sử 01 mã; mọi thao tác hoàn tác được. Mã hiện bằng số tăng dần, không cấp lại số đã xóa.',
    'Màn Tỷ giá (máy tính và điện thoại): biểu đồ 14 ngày, bảng tỷ giá ngày, tỷ giá quản trị tháng nhập tay, khóa tháng. Tài khoản chỉ xem không thấy nút ghi. Sửa giá đã có phải ghi lý do.',
    'Tự lấy tỷ giá Vietcombank lúc 09:00 (giờ đặt ở lịch chạy), cặp MYR/VND và USD/VND. Tới 09:30 chưa lấy được thì dùng giá gần nhất, ghi nhãn tỷ giá cũ. Có nút Lấy lại từ Vietcombank.',
    'Giá nhập lệch nhiều so với giá gần nhất: hộp "Giá lệch …% so với ngày …" hỏi lại – Sửa lại, hoặc ghi lý do rồi Vẫn lưu. Giá Vietcombank lệch hoặc lạ thì không ghi ô đó.',
    'Cài đặt › Thông số có "Ngưỡng lệch tỷ giá", mặc định 20%, nhận số lẻ từ 0,01 đến 100.',
    'Tiền AI ở màn Giám sát AI và Mô hình AI có thêm số đồng Việt tham khảo, quy đổi theo giá USD/VND gần nhất.',
    'Thanh trái: nhóm TRÒ CHUYỆN có icon, khối logo có đường kẻ chân.',
    'Số phần trăm viết liền ký hiệu: "70 %" thành "70%", "80 %" thành "80%".']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0126 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0126)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0126(unittest.TestCase):
    def test_version_0126(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.6")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.6", "0.12.5"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], True)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertIn('"70 %"', muc["dong"][7])   # chữ ví dụ sai giữ dấu cách thường, không thay U+00A0
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Lệnh /memory, lưu tài liệu vào bộ não")
        self.assertTrue(capnhat.co_nang_dulieu("0.12.5", "0.12.6", ds))   # 0.12.5 → 0.12.6 có nâng dữ liệu

    def test_luoc_do_giu_ban_5(self):   # 0 bảng, 0 cột mới
        self.assertEqual(phienban_luocdo(self, MOC_0126), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
