"""Bài kiểm 0.12.2 – phần kho của 0.12.1b đổi số thành 0.12.2 (QĐ823, anh "Chọn A" 11/12/2026 07:01): VERSION 0.12.2 + mục
THAYDOI (Tóm tắt, 05 dòng theo bảng soát chữ CDO mục 3 + 01 dòng Nguồn QĐ820 + 01 dòng ảnh quét QĐ821 – QĐ822; bản nháp chờ anh
duyệt ở bước duyệt gộp, đổi chữ thì sửa DONG cùng lần). Không nâng lược đồ (QĐ817 0 bảng / 0 cột): "Nâng dữ liệu: không", giữ bản 5;
Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục 0.12.1 đọc được ngay sau. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.3 (QĐ828): VERSION lên 0.12.3 – đọc VERSION, THAYDOI ở mốc main 0.12.2 (cùng cách test_dongban_0121); câu kiểm giữ
# nguyên; bản 0.12.3 kiểm ở kiemthu/ban0123/test_dongban_0123.py
MOC_0122 = "4777cad"
TOMTAT = 'Ngăn Tài liệu, AI đọc kho khi trả lời'
DONG = ['Cuộc trò chuyện trong thư mục có nút "Tài liệu · số" ở đầu cuộc hoặc mục "Tài liệu" trong menu ⋯ của thư mục: mở ngăn để xem, tìm và nạp tài liệu của thư mục.', 'Nạp PDF, Word, Excel (mỗi tệp tối đa 300 MB); mỗi dòng hiện đang đẩy lên Drive, đang đọc, đã đọc bao nhiêu trang hoặc đọc lỗi.', 'Khi trả lời, AI tự tìm trong kho của thư mục và dùng đoạn phù hợp; cả ChatGPT và Claude đều đọc được kho.', 'Menu ⋯ của mỗi tài liệu: Xem bản chữ AI đọc, Thay bằng bản mới (AI dùng bản cũ tới khi đọc xong bản mới), Gỡ khỏi kho.', 'Bản cũ: khôi phục bản đã gỡ hoặc đã bị thay – phần mềm tải lại tệp gốc từ Google Drive rồi đọc lại (cần Google Drive đang nối).', 'Khối Nguồn dưới câu trả lời liệt kê tài liệu AI đã đọc trong kho (tên · trang) trước các trang web; bấm vào để xem bản chữ AI đọc.', 'PDF có trang là ảnh quét hiện biểu tượng vàng, số trang đọc được trên tổng số trang và câu báo trang nào là ảnh quét, chưa đọc được chữ.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0122 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0122)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0122(unittest.TestCase):
    def test_version_0122(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.2")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.2", "0.12.1"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Kết nối Google Drive, nền kho tài liệu")
        self.assertFalse(capnhat.co_nang_dulieu("0.12.1", "0.12.2", ds))   # 0.12.1 → 0.12.2 không nâng dữ liệu

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0122), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
