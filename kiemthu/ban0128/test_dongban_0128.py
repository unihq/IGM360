"""Bài kiểm 0.12.8 – đóng bản (QĐ902 "Có gì mới" anh duyệt nguyên văn 08 dòng): VERSION 0.12.8 + mục THAYDOI (Tóm tắt
+ 08 dòng). "Nâng dữ liệu: có" – máy chủ bản cũ thêm 18 dòng loại dữ liệu lúc khởi động; 0 bảng, 0 cột, lược đồ giữ bản 5.
Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục 0.12.7 đọc được ngay sau. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
MOC_0128 = "ffd19af"   # main 0.12.8
TOMTAT = 'Cổng nạp mọi loại tệp, hỏi AI về tệp'
DONG = [
    'Màn Cổng nạp (máy tính và điện thoại): kéo thả hoặc chọn mọi loại tệp, mỗi tệp tối đa 300 MB. Bản gốc lưu trên Google Drive; tệp đã nạp rồi thì báo, không nạp lại. Cần kết nối Google Drive trước khi nạp.',
    'Danh sách lô nạp chia 03 nhóm Bảng số liệu · Văn bản, ảnh · Tệp khác. Xem trước 20 hàng đầu mỗi trang tính của Excel (.xlsx, .xlsm), CSV kèm danh sách ô lỗi. Tệp đã lưu trên Drive thì tải được bản gốc.',
    'Nút "Hỏi AI về tệp này" mở cuộc trò chuyện mới có sẵn tệp; gõ câu hỏi rồi gửi.',
    'Khi hỏi, AI đọc thêm PowerPoint (.pptx), tệp .odt, .ods và tệp nén .zip, .tar, .gz, .bz2, .xz. Với .xls, .rar và loại khác, bản này AI nhận thông tin tệp và các đoạn chữ dò được, có thể thiếu; các bản sau đọc đủ dần.',
    'Tệp .zip có mật khẩu: bấm "Tệp có mật khẩu" ở ô nhập Trò chuyện AI rồi gõ mật khẩu. Mật khẩu chỉ dùng trong lượt đó, không lưu, không gửi cho AI. Tệp .zip mã hóa kiểu AES chưa mở được nên không hiện nút này.',
    'Ô ngày trong Excel hiện đúng ngày khi hỏi AI, trước đây hiện thành số.',
    'Nguồn AI chưa xem được ảnh thì cuối câu trả lời ghi rõ tên ảnh chưa xem.',
    'Khi đăng xuất hoặc đăng nhập tài khoản khác, tin nhắn, nội dung đang soạn và tệp đính kèm của người trước không còn trên màn.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0128 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0128)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0128(unittest.TestCase):
    def test_version_0128(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.8")   # bản 0.12.9 kiểm ở kiemthu/ban0129/test_dongban_0129.py

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))   # 0.12.9 thêm mục mới (QĐ994): đọc ở mốc main 0.12.8, cùng cách test_dongban_0127
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.8", "0.12.7"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], True)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Bộ mã chung gọn nhóm danh mục")
        self.assertTrue(capnhat.co_nang_dulieu("0.12.7", "0.12.8", ds))

    def test_luoc_do_giu_ban_5(self):   # 0 bảng, 0 cột mới
        self.assertEqual(phienban_luocdo(self, MOC_0128), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này


if __name__ == "__main__":
    unittest.main()
