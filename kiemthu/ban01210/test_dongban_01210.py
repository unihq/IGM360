"""Bài kiểm 0.12.10 – đóng bản (QĐ1104, QĐ1108, QĐ1112, QĐ1139, QĐ1140: "Có gì mới" anh duyệt nguyên văn): VERSION 0.12.10 + mục THAYDOI (Tóm tắt + 25 dòng).
"Nâng dữ liệu: không" – lược đồ giữ bản 6. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from maychu.dulieu import khoitao
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
MOC_01210 = "4466bb5"   # main 0.12.10; bản 0.12.11 kiểm ở kiemthu/ban01211/test_dongban_01211.py
TOMTAT = 'Đọc tệp .xls, tìm mã viết kiểu nào cũng ra'
DONG = [
    'Đọc được tệp Excel cũ (.xls) như .xlsx: ghi số, hỏi AI.',
    'Số trong Word, PDF, ảnh, bản quét: ghi được ở bản sau. Các tệp này vẫn lưu và hỏi AI được. Hỏi về ảnh thì chọn mô hình ở nhóm Claude · Code; PDF quét thì AI chưa đọc đủ nội dung.',
    'Bộ mã chung: gõ mã viết kiểu nào cũng ra, ví dụ AO99 ra cả AO-99 và AO.99; tên gõ không dấu cũng ra. Không có mã nào khớp thì màn báo rõ.',
    'Thêm mã ngoài: có thêm ô Loại mã, Ghép với. Mã chỉ khác cách viết với mã cùng shop đang ghép hàng khác thì hỏi trước khi lưu. Thêm mã mới ở Bộ mã chung mà tên gần giống mã đã có cũng hỏi trước.',
    'Shop, SKU đã "Thay đổi từ ngày": thêm lại mã ngoài, thành phần combo không còn bị ghi trùng; nhập giá vốn tạm tính mới thì giá cũ tự kết thúc.',
    'Bảng điều hành: bấm %Ads ở từng shop để xem chi phí quảng cáo, doanh thu và tệp gốc của shop đó.',
    'Khung "Dòng gốc": số cộng từ nhiều hàng trong tệp thì hiện đủ từng hàng và dòng Tổng. Số đã sửa tay ghi cả số trong tệp.',
    'Khi phần mềm hỏi về tệp ghi nhiều hàng cho 01 ngày: bảng ví dụ hiện đủ các hàng của từng ngày; ngày nào chưa hiện thì nêu rõ.',
    'Câu báo ngày sẽ hết số nêu rõ 03 ngày đầu và còn bao nhiêu ngày khác. Ngày đã có số thì không báo nữa.',
    'Danh sách tệp và trang đọc tệp ghi cùng 01 tên: "Chờ xác nhận" là còn chờ trả lời, "Chưa ghi" là phần mềm chưa có chỗ ghi.',
    'Kết nối Google Drive chưa được: lý do nằm lại trên thẻ tới khi kết nối được. Đang mở bằng địa chỉ dạng số hoặc chưa có https thì báo trước khi bấm Kết nối.',
    'Trò chuyện AI: chưa gõ chữ và chưa có tệp kèm thì nút Gửi mờ, chưa bấm được.',
    'Trò chuyện AI: gửi được tệp mà không cần gõ chữ. AI nói ngắn tệp có gì, rồi hỏi muốn làm gì. Cuộc mới lấy tên tệp đầu tiên làm tên.',
    'Bấm "Cập nhật ngay" mà lệnh chưa gửi được hoặc bị từ chối: dùng tiếp được ngay, không phải khởi động lại. Chưa rõ kết quả thì "Tua lại", "Xóa vĩnh viễn" chờ tối đa 75 phút.',
    'Cổng nạp, trang đọc tệp, Bảng điều hành: số dài, giờ, trạng thái Google Drive, nhãn biểu đồ hiện đủ chữ; ngày tháng không bị tách làm 02 dòng. Bấm nút ở trang đọc tệp thì nội dung giữ nguyên vị trí.',
    'Viết lại 22 câu cho dễ hiểu: màn Kỹ năng, tệp kèm ở Trò chuyện AI, giọng đọc. Sửa chữ câu hỏi lại tên shop ở Cổng nạp.',
    'Nâng thư viện đọc tệp PDF lên bản mới.',
    'Trò chuyện AI: tệp gửi vào cuộc và tệp AI tạo được giữ tới khi cuộc bị xóa hẳn. Tệp đã bị dọn trước đó thì đính kèm lại.',
    'Cổng nạp: hàng đang "Chờ xác nhận" không tự ghi vào báo cáo khi đổi loại tiền hoặc trả lời câu khác. Gõ "hàng … để chờ" thì số đã rõ vẫn ghi, chỉ phần chưa rõ chờ.',
    'Thông báo: tệp trong cuộc trò chuyện không mở được thì chuông báo, nêu rõ tệp nào, cuộc nào và cách xử lý.',
    'Bộ mã chung: thêm nhân viên có chọn Tình trạng, Ngày nghỉ việc thì lưu được, đúng như đã nhập.',
    'Cổng nạp trên máy tính xếp lại: khung Nạp tệp nằm cùng hàng với 04 ô số, danh sách rộng trọn khung, tên tệp hiện đủ.',
    'Trò chuyện AI: tìm cuộc cũ theo tên cuộc cũng ra. Bấm Gửi khi tệp chưa tải xong thì đoạn trích dẫn vẫn còn. Trên điện thoại, câu trả lời của AI luôn nằm sát trái.',
    'Trang đọc tệp: bảng "AI hiểu là", "Đối chiếu tổng tháng" không đủ chỗ thì xếp thành từng khối, không phải kéo ngang. Bảng điều hành: tên trang tính dài hiện đủ.',
    'Cập nhật mà bản mới không lên: sau 75 phút bấm lại được nút "Quay về bản trước".',
]


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_01210 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_01210)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan01210(unittest.TestCase):
    def test_version_01210(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.10")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.10", "0.12.9"])          # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertFalse(capnhat.co_nang_dulieu("0.12.9", "0.12.10", ds))
        self.assertTrue(capnhat.co_nang_dulieu("0.12.8", "0.12.10", ds), "đi từ bản cũ hơn thì vẫn có nâng dữ liệu của 0.12.9")

    def test_luoc_do_giu_ban_6(self):
        self.assertEqual(khoitao.PHIENBAN_LUOCDO, 6)


if __name__ == "__main__":
    unittest.main()
