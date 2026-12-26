"""T1210-01 (QĐ1058): nâng thư viện đọc PDF. Tệp PDF thường, có bảng ký tự, mã hóa kiểu cũ đọc ra đúng chữ ở 03 nơi (Trò chuyện,
kho bộ não, Cổng nạp); thư viện đang chạy đúng bản đã ghim. Chữ giả, 0 mạng."""
import io
import re
import tempfile
import unittest
from importlib.metadata import version
from pathlib import Path

from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from maychu.hethong.mohinh import docchu

GOC = Path(__file__).resolve().parents[2]
CHU = "Doanh thu tháng mười: 1.250.000 đồng"


def pdf_bangkytu(chu: str, dai: bool) -> bytes:
    """PDF 01 trang, chữ viết bằng mã 02 byte, nghĩa của mã nằm ở bảng ký tự. `dai`: bảng khai theo khoảng, không thì khai từng mã."""
    ky = sorted(set(chu))
    ma = {c: i + 1 for i, c in enumerate(ky)}
    if dai:
        than = f"{len(ky)} beginbfrange\n" + "".join(f"<{ma[c]:04X}> <{ma[c]:04X}> <{ord(c):04X}>\n" for c in ky) + "endbfrange\n"
    else:
        than = f"{len(ky)} beginbfchar\n" + "".join(f"<{ma[c]:04X}> <{ord(c):04X}>\n" for c in ky) + "endbfchar\n"
    bang = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\n"
            "endcodespacerange\n" + than + "endcmap end end").encode()
    noi = ("BT /F1 12 Tf 72 720 Td <" + "".join(f"{ma[c]:04X}" for c in chu) + "> Tj ET").encode()
    dt = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
          b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 7 0 R >>",
          b"<< /Type /Font /Subtype /Type0 /BaseFont /ChuGia /Encoding /Identity-H /DescendantFonts [5 0 R] /ToUnicode 6 0 R >>",
          b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /ChuGia /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity)"
          b" /Supplement 0 >> /DW 600 >>",
          b"<< /Length %d >>\nstream\n" % len(bang) + bang + b"\nendstream",
          b"<< /Length %d >>\nstream\n" % len(noi) + noi + b"\nendstream"]
    ra, vt = bytearray(b"%PDF-1.4\n"), []
    for k, b in enumerate(dt, 1):
        vt.append(len(ra))
        ra += b"%d 0 obj\n" % k + b + b"\nendobj\n"
    x = len(ra)
    ra += b"xref\n0 %d\n0000000000 65535 f \n" % (len(dt) + 1) + b"".join(b"%010d 00000 n \n" % v for v in vt)
    ra += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(dt) + 1, x)
    return bytes(ra)


def khoa(tep: bytes, mo: str, kieu: str) -> bytes:
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(tep)))
    w.encrypt(mo, owner_password="chu-gia", algorithm=kieu)
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


class KiemDocPdf(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name) / "a.pdf"

    def ba_noi(self, tep: bytes) -> tuple:
        """(chữ Trò chuyện, chữ kho bộ não, xem trước ở Cổng nạp)."""
        self.p.write_bytes(tep)
        return docchu.boc(self.p, "A.pdf"), docchu.boc(self.p, "A.pdf", tran_kytu=2_000_000), docchu.trong_tep_co(self.p, "pdf")

    def test_ban_dang_chay_dung_ban_ghim(self):
        ghim = re.search(r"^pypdf==([\d.]+)$", (GOC / "requirements.txt").read_text(encoding="utf-8"), re.M).group(1)
        self.assertGreaterEqual(tuple(map(int, ghim.split("."))), (7, 2, 0))
        self.assertEqual(version("pypdf"), ghim)

    def test_bang_ky_tu_ra_dung_chu(self):
        for dai in (False, True):
            with self.subTest(dai=dai):
                tc, kho, cn = self.ba_noi(pdf_bangkytu(CHU, dai))
                self.assertEqual(tc, {"chu": "[Trang 1]\n" + CHU, "bao": []})
                self.assertEqual((kho["chu"], kho["bao"]), (tc["chu"], []))
                self.assertEqual(cn, {"chi_hinh": False, "co_so": True})

    def test_ma_hoa_kieu_cu_khong_can_mat_khau_van_doc(self):
        for kieu in ("RC4-40", "RC4-128"):
            for ten, tep in (("bang ky tu", pdf_bangkytu(CHU, False)), ("thuong", pdf_mau(["Doanh thu thang muoi 1250000"]))):
                with self.subTest(kieu=kieu, ten=ten):
                    goc = self.ba_noi(tep)
                    self.assertTrue(goc[0]["chu"])
                    self.assertEqual(self.ba_noi(khoa(tep, "", kieu)), goc)
                    self.assertFalse(docchu.pdf_co_khoa(self.p))

    def test_ma_hoa_kieu_cu_co_mat_khau_thi_bao(self):
        for kieu in ("RC4-40", "RC4-128"):
            with self.subTest(kieu=kieu):
                tc, kho, cn = self.ba_noi(khoa(pdf_bangkytu(CHU, False), "mk-thu", kieu))
                cau = docchu.CHU_DINHKEM["mat_khau"].format(ten="A.pdf")
                self.assertEqual((tc["chu"], tc["bao"], kho["chu"], kho["bao"]), (None, [cau], None, [cau]))
                self.assertEqual(cn, {"chi_hinh": None, "co_so": None})
                self.assertTrue(docchu.pdf_co_khoa(self.p))

    def test_tep_cut_duoi_khong_nem_loi(self):
        tep = pdf_bangkytu(CHU, False)
        for con in (0, 9, 200, len(tep) // 2, len(tep) - 30):
            with self.subTest(con=con):
                tc, kho, cn = self.ba_noi(tep[:con])
                self.assertEqual((set(tc), set(cn)), ({"chu", "bao"}, {"chi_hinh", "co_so"}))
                self.assertTrue(tc["chu"] or tc["bao"])


if __name__ == "__main__":
    unittest.main()
