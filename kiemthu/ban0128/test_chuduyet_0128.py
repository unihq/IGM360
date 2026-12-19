"""0.12.8 (QĐ901): tên loại tệp ở dòng Loại và câu báo chưa xem được ảnh đúng nguyên văn chữ đã duyệt. 0 mạng, 0 dữ liệu thật."""
import unittest

from maychu.hethong import loaitep
from maychu.hethong.mohinh import docchu, trochuyen

DUYET = """xlsx Excel|xlsm Excel|csv CSV|docx Word|docm Word|pdf PDF|txt Văn bản|md Văn bản MD|html Trang web HTML|json Dữ liệu JSON
xml Dữ liệu XML|png Ảnh PNG|jpg Ảnh JPG|webp Ảnh WebP|gif Ảnh GIF|svg Ảnh SVG|xls Excel .xls|xlsb Excel .xlsb|doc Word .doc
ppt PowerPoint .ppt|pptx PowerPoint|ofkhoa Office có mật khẩu|pdfkhoa PDF có mật khẩu|msg Thư Outlook|odt Văn bản ODT|ods Bảng tính ODS
odp Trình chiếu ODP|rtf Văn bản RTF|epub Sách EPUB|ole Loại khác|heic Ảnh HEIC|avif Ảnh AVIF|bmp Ảnh BMP|tiff Ảnh TIFF|ico Ảnh ICO
psd Ảnh Photoshop|zip Tệp nén ZIP|rar Tệp nén RAR|7z Tệp nén 7-Zip|gz Tệp nén GZ|bz2 Tệp nén BZ2|xz Tệp nén XZ|zst Tệp nén ZST
tar Tệp nén TAR|mp4 Video MP4|mov Video MOV|mkv Video MKV, WebM|avi Video AVI|m4a Âm thanh M4A|mp3 Âm thanh MP3|wav Âm thanh WAV
ogg Âm thanh OGG|flac Âm thanh FLAC|exe Ứng dụng Windows|elf Ứng dụng Linux|apk Ứng dụng Android|jar Ứng dụng Java
sqlite Cơ sở dữ liệu SQLite"""


class KiemChuDuyet(unittest.TestCase):
    def test_56_ten_loai_tep(self):
        duyet = dict(x.split(" ", 1) for dong in DUYET.splitlines() for x in dong.split("|"))
        self.assertEqual(loaitep.TEN, duyet)
        self.assertEqual((len(duyet), len(set(duyet.values()))), (58, 56))
        self.assertEqual([loaitep.ten_loai(x) for x in (None, "la_hoac")], ["Loại khác", "Loại khác"])

    def test_cau_chua_xem_duoc_anh(self):
        duoi = " Chọn mô hình ở nhóm Claude\u00a0·\u00a0Code rồi đính kèm lại tệp."
        self.assertEqual(trochuyen._cau_anh_bo(["a.png"]), "Chưa xem được ảnh a.png." + duoi)
        self.assertEqual(trochuyen._cau_anh_bo(["1.png", "2.png", "3.png"]), "Chưa xem được ảnh 1.png, 2.png, 3.png." + duoi)
        self.assertEqual(trochuyen._cau_anh_bo([f"{i}.png" for i in range(1, 6)]), "Chưa xem được ảnh 1.png, 2.png, 3.png và 02 ảnh khác." + duoi)
        self.assertIn("anh_con", docchu.CHU_DINHKEM)


if __name__ == "__main__":
    unittest.main()
