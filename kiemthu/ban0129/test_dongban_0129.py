"""Bài kiểm 0.12.9 – đóng bản (QĐ994, QĐ1011: "Có gì mới" anh duyệt nguyên văn): VERSION 0.12.9 + mục THAYDOI (Tóm tắt + 11 dòng).
"Nâng dữ liệu: có" – lược đồ lên bản 6. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from maychu.dulieu import khoitao
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
MOC_0129 = "b5dd689"   # main 0.12.9; bản 0.12.10 kiểm ở kiemthu/ban01210/test_dongban_01210.py
TOMTAT = 'AI đọc sổ bán hàng, ra báo cáo'
DONG = [
    'Nạp sổ bán hàng Excel, CSV ở Cổng nạp: AI tách doanh số, số đơn, quảng cáo, hủy, hoàn theo từng shop, từng ngày. Xem lại rồi bấm "Ghi và xem báo cáo".',
    'Chỗ chưa rõ thì phần mềm hỏi, kèm số lấy từ tệp: bấm nút có sẵn, hoặc gõ bằng lời. Gõ chưa đủ rõ thì AI hỏi tiếp; rõ rồi AI nhắc lại cách hiểu, đúng thì bấm "Đúng, áp dụng".',
    '"AI hiểu là" nêu cách hiểu kèm căn cứ: trong tệp, ở lần nạp trước, hoặc theo thông tin shop đã khai. Chưa đúng thì bấm "Đổi", hoặc bấm "Sửa cách hiểu" để gõ lại bằng lời. Câu đã trả lời cũng bấm "Đổi" để trả lời lại.',
    'Còn chỗ chưa trả lời được: bấm "Ghi nhận phần đã rõ", rồi "Ghi và xem báo cáo" để số đã rõ vào báo cáo trước. Phần còn lại ghi "Chờ xác nhận" để trả lời sau. Khoản phần mềm chưa có chỗ ghi thì mở tệp sẽ thấy "Chưa ghi", các số khác vẫn ghi.',
    'Tệp cùng bố cục từ lần sau: phần mềm nhớ câu đã trả lời, chỉ dùng lượt AI khi còn chỗ chưa rõ. Số lệch bất thường so với số thường ngày của shop thì hỏi lại.',
    'Nạp lại tệp đã sửa: xem số cũ, số mới, chênh lệch trước khi ghi. Tệp sau đã thay số của tệp cũ mà cần dùng lại số cũ thì mở tệp cũ, bấm "Ghi lại số này". Loại bỏ 01 lần nạp thì số của lần đó ra khỏi báo cáo, bản gốc vẫn giữ; có lần nạp khác ghi cùng dòng thì phần mềm chỉ cách loại bỏ.',
    'Tệp chỉ có tổng tuần, tổng tháng vẫn ghi được, xem ở kỳ Tuần, kỳ Tháng.',
    'Số trong Word, PDF, ảnh, bản quét, tệp .xls: ghi được ở bản sau. Các tệp này vẫn lưu và hỏi AI được. Hỏi về ảnh thì chọn mô hình ở nhóm Claude · Code; PDF quét và tệp .xls thì AI chưa đọc đủ nội dung.',   # TẠM (QĐ959): câu về ảnh chờ duyệt
    'Màn Bảng điều hành mới (máy tính và điện thoại): doanh thu, quảng cáo, hủy, hoàn theo kỳ, sàn, shop; so cùng kỳ; biểu đồ doanh thu ngày; xếp hạng shop. Bấm vào số để xem số đó lấy từ đâu trong tệp.',
    'Thiếu tỷ giá quản trị của tháng thì dùng tỷ giá tháng gần nhất trước đó và ghi rõ trên màn. Trước đó chưa tháng nào có tỷ giá thì hiện riêng từng loại tiền.',
    'Bộ mã chung trên điện thoại: xem được hết danh sách trên 100 dòng. Không khai được 02 shop trùng cả tên, kênh, tiền tệ.',
]


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0129 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0129)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0129(unittest.TestCase):
    def test_version_0129(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.9")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.9", "0.12.8"])          # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], True)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(capnhat.co_nang_dulieu("0.12.8", "0.12.9", ds))

    def test_luoc_do_ban_6(self):
        self.assertEqual(khoitao.PHIENBAN_LUOCDO, 6)


if __name__ == "__main__":
    unittest.main()
