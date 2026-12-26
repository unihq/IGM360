"""Bài kiểm 0.12.8 T128-02 – nhận diện loại tệp theo nội dung (QĐ887, QĐ889, QĐ897; phiếu tác động 15d.2 (2)).

Tệp giả dựng trong bài. Chốt: theo byte, không theo tên; chỉ đọc phần đầu + mục lục tệp nén; không loại nào bị từ chối."""
import gzip
import io
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from maychu.hethong import loaitep


def nen(**phan) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for ten, noi in phan.items():
            z.writestr(ten, noi)
    return b.getvalue()


def ole(*ten_luong) -> bytes:
    """Vỏ OLE tối thiểu: 01 cung bảng cấp phát, thư mục nối nhiều cung (04 mục / cung)."""
    ds = ["Root Entry", *ten_luong]
    cung = [ds[i:i + 4] for i in range(0, len(ds), 4)]
    dau = bytearray(512)
    dau[:8] = bytes.fromhex("d0cf11e0a1b11ae1")
    struct.pack_into("<H", dau, 30, 9)
    struct.pack_into("<I", dau, 48, 1)                          # thư mục bắt đầu ở cung 1
    struct.pack_into("<109I", dau, 76, 0, *([0xFFFFFFFF] * 108))   # bảng cấp phát ở cung 0
    fat = [0xFFFFFFFD] + [i + 2 for i in range(len(cung) - 1)] + [0xFFFFFFFE]
    fat += [0xFFFFFFFF] * (128 - len(fat))
    tm = b""
    for c in cung:
        for t in c:
            n = t.encode("utf-16-le") + b"\0\0"
            tm += n.ljust(64, b"\0") + struct.pack("<H", len(n)) + b"\0" * 62
        tm = tm.ljust(-(-len(tm) // 512) * 512, b"\0")
    return bytes(dau) + struct.pack("<128I", *fat) + tm


def pdf_khoa(mk: str) -> bytes:
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(100, 100)
    w.encrypt(mk, "chu-tep", algorithm="RC4-128")
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


class KiemLoaiTep(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def loai(self, noi: bytes, ten="x"):
        p = self.d / "t"
        p.write_bytes(noi)
        return loaitep.nhan_dien(p, ten)

    def test_theo_noi_dung_khong_theo_ten(self):
        pdf = b"%PDF-1.4\n%%EOF"
        ca = [
            (nen(**{"xl/workbook.xml": ""}), "bao.pdf", "xlsx", "a"), (nen(**{"xl/workbook.xml": "", "xl/vbaProject.bin": ""}), "a.xlsx", "xlsm", "a"),
            (nen(**{"word/document.xml": ""}), "a.docx", "docx", "b"), (nen(**{"ppt/presentation.xml": ""}), "a", "pptx", "c"),
            (nen(mimetype="application/vnd.oasis.opendocument.spreadsheet"), "a", "ods", "c"),
            (nen(**{"../x": "1"}), "gia.xlsx", "zip", "c"), (b"PK\x03\x04hong", "a.xlsx", "zip", "c"),
            (pdf, "a.xlsx", "pdf", "b"), (b"MZ\x90\0" + b"\0" * 60, "x.pdf", "exe", "c"),
            (b"\x89PNG\r\n\x1a\n" + b"\0" * 9, "a", "png", "b"), (b"\xff\xd8\xff\xe0", "a", "jpg", "b"), (b"GIF89a", "a", "gif", "b"),
            (b"RIFF\0\0\0\0WEBPVP8 ", "a", "webp", "b"), (b"RIFF\0\0\0\0WAVEfmt ", "a", "wav", "c"),
            (b"\0\0\0\x18ftypheic\0\0\0\0", "a.jpg", "heic", "c"), (b"\0\0\0\x18ftypisom\0\0\0\0", "a", "mp4", "c"),
            (b"7z\xbc\xaf\x27\x1c", "a", "7z", "c"), (b"Rar!\x1a\x07\x01\x00", "a", "rar", "c"), (gzip.compress(b"a"), "a", "gz", "c"),
            (b"\0" * 257 + b"ustar\x0000", "a", "tar", "c"), (b"{\\rtf1 a}", "a.doc", "rtf", "c"),
            ("Mã,Tên\n1,Áo".encode(), "a.csv", "csv", "a"), ("Mã,Tên\n".encode("utf-16"), "a.CSV", "csv", "a"),
            ("Giá,5\n".encode("cp1258"), "a.csv", "csv", "a"), ("chữ".encode(), "a.csv.txt", "txt", "b"), (b"# a", "a.md", "md", "b"),
            (b"<svg xmlns='x'><script/></svg>", "a.svg", "svg", "b"), (b"<html></html>", "bao_cao.xls", "html", "b"),
            (b"print(1)", "a.py", "txt", "b"), (b"abc", "khong_duoi", "txt", "b"),
            (b"a,b\0\x01", "a.csv", None, "c"), (b"", "a.csv", None, "c"), (b"\x07\x01\x02\x03la", "a", None, "c"),
        ]
        for noi, ten, loai, nhom in ca:
            with self.subTest(ten=ten, loai=loai):
                self.assertEqual(self.loai(noi, ten), loai)
                self.assertEqual(loaitep.nhom(loai), nhom)
                if loai:
                    self.assertRegex(loai, r"^[a-z0-9]{1,10}$")
                self.assertTrue(loaitep.ten_loai(loai))

    def test_ole(self):
        for luong, loai in ((("Workbook",), "xls"), (("Book",), "xls"), (("WordDocument",), "doc"), (("PowerPoint Document",), "ppt"),
                            (("\x06DataSpaces", "Version", "DataSpaceMap", "DataSpaceInfo", "StrongEncryptionDataSpace", "TransformInfo",
                              "EncryptionInfo", "EncryptedPackage"), "ofkhoa"), (("La",), "ole")):
            with self.subTest(loai):
                self.assertEqual((self.loai(ole(*luong), "a.xlsx"), loaitep.nhom(loai)), (loai, "a" if loai == "xls" else "c"))   # .xls: đọc như .xlsx từ 0.12.10 (QĐ892, QĐ1088)
        self.assertEqual(self.loai(ole("Workbook")[:300]), "ole", "vỏ OLE bị cắt cụt")
        vong = bytearray(ole("A", "B", "C", "D", "E"))
        struct.pack_into("<I", vong, 512 + 8, 1)                # chuỗi cung quay vòng
        self.assertEqual(self.loai(bytes(vong)), "ole")

    def test_pdf_mat_khau(self):
        self.assertEqual((self.loai(pdf_khoa("mo-tep")), loaitep.nhom("pdfkhoa")), ("pdfkhoa", "c"))
        self.assertEqual(self.loai(pdf_khoa("")), "pdf", "mở được không cần mật khẩu")
        self.assertEqual(self.loai(b"%PDF-1.7\ntrailer << /Encrypt 9 0 R >> hong"), "pdf", "mở lỗi vì lý do khác: giữ nhóm b")

    def test_khong_mo_pdf_khi_khong_co_co_ma_hoa(self):
        with mock.patch("pypdf.PdfReader", side_effect=AssertionError("không được mở")):
            self.assertEqual(self.loai(b"%PDF-1.7\n" + b"a" * 3_000_000 + b"%%EOF"), "pdf")

    def test_muc_luc_nen_qua_lon_khong_mo(self):
        b = nen(**{f"{i}": "" for i in range(50)}, **{"xl/workbook.xml": ""})
        with mock.patch.object(loaitep, "MUCLUC_TOIDA", 500), mock.patch("zipfile.ZipFile", side_effect=AssertionError("không được mở")):
            self.assertEqual(self.loai(b), "zip")
        k = b.rindex(b"PK\x05\x06")
        with mock.patch("zipfile.ZipFile", side_effect=AssertionError("không được mở")):
            self.assertEqual(self.loai(b[:k] + b"PK\x06\x07" + b"\0" * 16 + b[k:]), "zip", "mục lục zip64 (trên 65.535 mục)")


if __name__ == "__main__":
    unittest.main()
