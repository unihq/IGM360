"""Bài kiểm 0.12.8 T128-08 – hỏi AI về .pptx, .odt, .ods, Office lưu kiểu Strict, tệp chữ UTF-16 / bảng mã Windows (QĐ460, QĐ889).
Tệp dựng trong bài theo đúng khuôn chuẩn, số giả, tên giả; đường nạp kho giữ loại cũ."""
import unittest
import zipfile
from unittest import mock

from kiemthu.ban0110.test_p6_thumuc_luot import docx_mau
from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0128.test_t12807_thongtin import DOCX, NenTep
from maychu.hethong import loaitep
from maychu.hethong.mohinh import docchu

OX = "http://schemas." + "openxmlformats" + ".org/"
NGHIEM = "http://purl." + "oclc" + ".org/ooxml/"
OD = "urn:oasis:names:tc:opendocument:xmlns:"
KHAI = " ".join(f'xmlns:{t}="{OD}{x}:1.0"' for t, x in (("office", "office"), ("text", "text"), ("table", "table"), ("draw", "drawing")))
MIME = {"odt": "text", "ods": "spreadsheet"}


def odf(loai: str, than: str, khoa=False, dau="") -> bytes:
    import io
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument." + MIME[loai], zipfile.ZIP_STORED)
        z.writestr("META-INF/manifest.xml", "<m>" + ("<manifest:encryption-data/>" if khoa else "") + "</m>")
        z.writestr("content.xml", "\x00khoa" if khoa else f'<?xml version="1.0"?>{dau}<office:document-content {KHAI}><office:body>{than}'
                   "</office:body></office:document-content>")
    return b.getvalue()


def pptx(trang: list[str], thu_tu=None, dau="") -> bytes:
    import io
    b = io.BytesIO()
    thu_tu = thu_tu or range(1, len(trang) + 1)
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("ppt/presentation.xml", f'<p:presentation xmlns:p="{OX}presentationml/2006/main" xmlns:r="{OX}officeDocument/2006/relationships">'
                   "<p:sldIdLst>" + "".join(f'<p:sldId id="{300 + i}" r:id="rId{i}"/>' for i in thu_tu) + "</p:sldIdLst></p:presentation>")
        z.writestr("ppt/_rels/presentation.xml.rels", f'<Relationships xmlns="{OX}package/2006/relationships">' + "".join(
            f'<Relationship Id="rId{i}" Target="slides/slide{i}.xml"/>' for i in range(1, len(trang) + 1)) + "</Relationships>")
        for i, t in enumerate(trang, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", f'{dau}<p:sld xmlns:p="{OX}presentationml/2006/main" xmlns:a="{OX}drawingml/2006/main">{t}</p:sld>')
    return b.getvalue()


def doan(*x) -> str:
    return "".join(f"<a:p><a:r><a:t>{c}</a:t></a:r></a:p>" for c in x)


class KiemPptx(NenTep):
    def test_tran_giai_nen_rieng(self):
        """CDA 13:36: nhiều trang trỏ cùng 01 phần lớn – dừng theo trần riêng của PowerPoint."""
        with mock.patch.object(docchu, "PPT_TONG_TOIDA", 300_000):
            t = self.tep("a.pptx", pptx([" " * 200_000 + doan("có chữ")], thu_tu=(1, 1, 1, 1, 1)))
            kq = docchu.boc(self.d / t["tep"], "a.pptx", duoi=".pptx")
        self.assertEqual(kq["chu"].count("có chữ"), 1)
        self.assertEqual(len(kq["bao"]), 1)

    def test_dung_thu_tu_du_dau(self):
        o = lambda x: f"<a:tc><a:txBody>{doan(x)}</a:txBody></a:tc>"   # noqa: E731
        bang = f"<a:tbl><a:tr>{o('Kênh')}{o('Doanh thu')}</a:tr><a:tr>{o('Shopee')}{o('')}{o('5')}</a:tr></a:tbl>"
        kq = self.chuan(self.tep("ke hoach.pptx", pptx([doan("Kế hoạch quý", "Mục tiêu"), "<a:p><a:r><a:t>Dòng một</a:t></a:r><a:br/><a:r><a:t>dòng hai</a:t></a:r></a:p>",
                                                        bang], thu_tu=(3, 1, 2))))
        self.assertIn("[Trang 1]\nKênh\tDoanh thu\nShopee\t\t5\n\n[Trang 2]\nKế hoạch quý\nMục tiêu\n\n[Trang 3]\nDòng một\ndòng hai", kq["chen"])
        self.assertIn(".chu.txt", kq["ds"])
        self.assertNotIn(docchu.CHU_DINHKEM["chuoi_dau"], kq["chen"])

    def test_tran(self):
        kq = self.chuan(self.tep("a.pptx", pptx([doan("x" * 1_000)] * 500)))
        self.assertIn(docchu.CHU_DINHKEM["cat_kytu"].format(ten="a.pptx"), kq["ds"])
        with mock.patch.object(docchu, "PPT_TONG_TOIDA", 100_000):
            kq = self.chuan(self.tep("b.pptx", pptx([doan("y" * 1_000)] * 300)))
        self.assertIn("b.pptx: tệp quá lớn, chỉ đọc", kq["ds"])          # QĐ1091
        self.assertIn("[Trang 1]", kq["chen"])
        kq = self.chuan(self.tep("d.pptx", pptx([doan("z")], dau="<!DOCTYPE x>")))
        self.assertIn(docchu.CHU_DINHKEM["khong_an_toan"].format(ten="d.pptx"), kq["chen"])


class KiemOdf(NenTep):
    def test_odt(self):
        than = ('<office:text><text:tracked-changes><text:changed-region><text:deletion><text:p>đã xóa</text:p></text:deletion></text:changed-region>'
                "</text:tracked-changes><text:h>Hợp  đồng\n mẫu</text:h><text:p>Giá<text:s text:c=\"3\"/>5<text:tab/><text:span>đồng"
                "<text:line-break/></text:span>hết<office:annotation><dc xmlns=\"x\">Người soát</dc><text:p>ghi chú riêng</text:p></office:annotation> câu</text:p>"
                "<table:table><table:table-row><table:table-cell><text:p>A</text:p></table:table-cell><table:table-cell><text:p>B</text:p>"
                "</table:table-cell></table:table-row></table:table></office:text>")
        kq = self.chuan(self.tep("a.odt", odf("odt", than)))
        self.assertIn("Hợp đồng mẫu\nGiá   5\tđồng\nhết câu\nA\tB", kq["chen"])
        for x in ("đã xóa", "ghi chú riêng", "Người soát"):
            self.assertNotIn(x, kq["chen"])

    def test_ods(self):
        o = lambda x, **k: "<table:table-cell" + "".join(f' {a.replace("__", ":").replace("_", "-")}="{b}"' for a, b in k.items()) + f"><text:p>{x}</text:p></table:table-cell>"   # noqa: E731
        trong = '<table:table-cell table:number-columns-repeated="2"/>'
        than = ('<office:spreadsheet><table:table table:name="Bán hàng"><table:table-row>' + o("Mã") + trong + o("Số") + "</table:table-row>"
                '<table:table-row table:number-rows-repeated="2">' + o("1.234,5", office__value_type="float", office__value="1234.5")
                + o("05/01/2026", office__value_type="date", office__date_value="2026-01-05")
                + o("x", table__number_columns_repeated="3") + "</table:table-row>"
                '<table:table-row table:number-rows-repeated="1048000"><table:table-cell table:number-columns-repeated="16384"/></table:table-row>'
                "<table:table-row>" + o("cuối") + '</table:table-row></table:table><table:table table:name="Trống"/></office:spreadsheet>')
        kq = self.chuan(self.tep("a.ods", odf("ods", than)))
        self.assertIn("[Bán hàng]\nMã\t\t\tSố\n1234.5\t2026-01-05\tx\tx\tx\n1234.5\t2026-01-05\tx\tx\tx\ncuối\n\n[Trống]", kq["chen"])

    def test_ods_lap_khai_lon(self):
        hang = '<table:table-row table:number-rows-repeated="9999999"><table:table-cell table:number-columns-repeated="9999999"><text:p>%s</text:p></table:table-cell></table:table-row>'
        ma = [docchu.CHU_DINHKEM[k] for k in ("cat_kytu", "cat_hang", "o_sai")]
        kq = docchu.boc(self.d / self.tep("a.ods", odf("ods", f"<office:spreadsheet><table:table table:name='T'>{hang % 'dài'}</table:table></office:spreadsheet>"))["tep"], "a.ods", duoi=".ods")
        self.assertLessEqual(len(kq["chu"]), docchu.EXCEL_KYTU_TOIDA)
        self.assertEqual(set(kq["bao"]), {ma[0].format(ten="a.ods"), ma[2].format(ten="a.ods")})
        mot = '<table:table-row table:number-rows-repeated="6000"><table:table-cell><text:p>a</text:p></table:table-cell></table:table-row>'
        kq = docchu.boc(self.d / self.tep("b.ods", odf("ods", f"<office:spreadsheet><table:table table:name='T'>{mot}</table:table></office:spreadsheet>"))["tep"], "b.ods", duoi=".ods")
        self.assertEqual((kq["chu"].count("\na"), kq["bao"]), (docchu.EXCEL_HANG_TOIDA, [ma[1].format(ten="b.ods")]))

    def test_ods_nhieu_trang_tinh_trong(self):
        """CDA 13:36: trang tính trống, tên dài cũng tính vào trần ký tự."""
        trang = "".join(f'<table:table table:name="{i:06d}{"t" * 290}"/>' for i in range(3_000))
        kq = docchu.boc(self.d / self.tep("a.ods", odf("ods", trang))["tep"], "a.ods", duoi=".ods")
        self.assertLessEqual(len(kq["chu"]), docchu.EXCEL_KYTU_TOIDA)
        self.assertEqual(kq["bao"], [docchu.CHU_DINHKEM["cat_kytu"].format(ten="a.ods")])

    def test_odt_long_rat_sau(self):
        kq = self.chuan(self.tep("a.odt", odf("odt", "<text:p>Đoạn đầu</text:p><text:p>" + "<text:span>" * 3_000 + "Chữ sâu" + "</text:span>" * 3_000 + "</text:p>")))
        self.assertIn("Đoạn đầu\nChữ sâu", kq["chen"])

    def test_phan_nen_kieu_khac(self):
        """CDA 13:44: thư viện chuẩn giải BZIP2 / LZMA trong .zip không có trần mỗi lần đọc – không mở các phần này."""
        import io
        import tracemalloc
        for kieu in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            for ten, phan, goc in (("a.docx", "word/document.xml", docx_mau(self.d / "goc.docx", DOCX).read_bytes()), ("a.odt", "META-INF/manifest.xml", odf("odt", "<text:p>chữ</text:p>")),
                                   ("b.odt", "mimetype", odf("odt", "<text:p>chữ</text:p>"))):
                b = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(goc)) as cu, zipfile.ZipFile(b, "w") as z:
                    for x in cu.namelist():
                        z.writestr(x, b" " * 15 * docchu.MB if x == phan else cu.read(x), kieu if x == phan else zipfile.ZIP_DEFLATED)
                with self.subTest((kieu, ten)):
                    t = self.tep(ten, b.getvalue())
                    tracemalloc.start()
                    loaitep.nhan_dien(self.d / t["tep"], ten)
                    kq = docchu.boc(self.d / t["tep"], ten, duoi="." + ten[2:])
                    dinh = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    self.assertLess(dinh, 8 * docchu.MB)
                    if ten != "b.odt":
                        self.assertEqual(kq, {"chu": None, "bao": [docchu.CHU_DINHKEM["loi_doc"].format(ten=ten)]})

    def test_khoa_va_khong_an_toan(self):
        for loai in ("odt", "ods"):
            with self.subTest(loai):
                kq = self.chuan(self.tep("k." + loai, odf(loai, "", khoa=True)))
                self.assertIn(docchu.CHU_DINHKEM["mat_khau"].format(ten="k." + loai), kq["ds"])
                kq = self.chuan(self.tep("d." + loai, odf(loai, "", dau='<!DOCTYPE a [<!ENTITY b "c">]>')))
                self.assertIn(docchu.CHU_DINHKEM["khong_an_toan"].format(ten="d." + loai), kq["ds"])
        kq = self.chuan(self.tep("s.odt", odf("odt", '<office:text><text:p><text:s text:c="999999999"/>a<text:s text:c="-5"/></text:p></office:text>')))
        self.assertLess(len(kq["chen"]), 3_000)

    def test_xml_utf16_van_chan_dtd(self):
        import io
        b = io.BytesIO()
        xml = f'<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE a [<!ENTITY b "lặp">]><office:document-content {KHAI}><office:body>&b;</office:body></office:document-content>'
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
            z.writestr("content.xml", xml.encode("utf-16"))
        self.assertIn(docchu.CHU_DINHKEM["khong_an_toan"].format(ten="u.odt"), self.chuan(self.tep("u.odt", b.getvalue()))["ds"])

    def test_kho_giu_loai_cu(self):
        """Nạp kho vẫn chỉ nhận Word / Excel / PDF (QĐ815 chỉ áp đường nạp kho)."""
        self.assertEqual(set(docchu.LOAI), {".docx", ".docm", ".xlsx", ".xlsm", ".pdf"})
        self.assertIsNone(docchu.boc(self.d / self.tep("a.odt", odf("odt", "<office:text/>"))["tep"], "a.odt"))


class KiemStrict(NenTep):
    """Office "Strict Open XML": cùng nội dung, tên khai XML khác."""

    def doi(self, than: bytes) -> bytes:
        import io
        b = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(than)) as z, zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as r:
            for x in z.namelist():
                s = z.read(x).decode()
                for a, m in (("spreadsheetml/2006/main", "spreadsheetml/main"), ("wordprocessingml/2006/main", "wordprocessingml/main"),
                             ("presentationml/2006/main", "presentationml/main"), ("drawingml/2006/main", "drawingml/main"),
                             ("officeDocument/2006/relationships", "officeDocument/relationships")):
                    s = s.replace(OX + a, NGHIEM + m)
                r.writestr(x, s)
        return b.getvalue()

    def test_excel(self):
        hang = '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>5</v></c><c r="C1" t="d"><v>2026-01-05</v></c></row>'
        than = self.doi(xlsx(self.d / "g.xlsx", [("Đơn hàng", hang)], ["<t>Áo thun</t>"]).read_bytes())
        self.assertIn(NGHIEM.encode(), zipfile.ZipFile(self.d / self.tep("s.xlsx", than)["tep"]).read("xl/workbook.xml"))
        t = self.tep("s.xlsx", than)
        self.assertIn("[Đơn hàng]\nÁo thun\t5\t2026-01-05", self.chuan(t)["chen"])
        kq = docchu.doc_bang(self.d / t["tep"])
        self.assertEqual((kq["sheet"][0]["ten"], [[o[c][0] for c in sorted(o)] for _, o in kq["sheet"][0]["hang"]]), ("Đơn hàng", [["Áo thun", "5", "2026-01-05"]]))

    def test_word_powerpoint(self):
        self.assertIn("Điều khoản giao hàng", self.chuan(self.tep("s.docx", self.doi(docx_mau(self.d / "x.docx", DOCX).read_bytes())))["chen"])
        self.assertIn("[Trang 1]\nKế hoạch", self.chuan(self.tep("s.pptx", self.doi(pptx([doan("Kế hoạch")]))))["chen"])


class KiemBangMa(NenTep):
    CHU = "Mã,Tên\r\nA1,Áo thun cỡ lớn\r\n"

    def test_cac_bang_ma(self):
        import unicodedata
        for ten, than in (("a.csv", self.CHU.encode("utf-16")), ("b.txt", b"\xfe\xff" + self.CHU.encode("utf-16-be")),
                          ("c.md", b"\xef\xbb\xbf" + self.CHU.encode()), ("d.csv", unicodedata.normalize("NFD", self.CHU).replace("e\u0302", "ê").replace("o\u031b", "ơ").encode("cp1258"))):
            with self.subTest(ten):
                t = self.tep(ten, than)
                kq = self.chuan(t)
                for x in ("Mã,Tên", "Áo thun cỡ lớn"):
                    self.assertIn(x, kq["chen"])
                self.assertNotIn("\ufeff", kq["chen"])
                ban = self.d / (t["ma_tep"] + ".chu.txt")
                self.assertEqual(ban.exists(), ten != "c.md", "không phải UTF-8 thì có bản chữ UTF-8 cho Claude mở")
                if ban.exists():
                    self.assertIn(ban.name, kq["ds"])
                    self.assertIn("Áo thun", ban.read_text(encoding="utf-8"))

    def test_ban_chu_du_ca_tep_dai(self):
        """Tệp dài: bản chữ UTF-8 đủ cả tệp, không chỉ phần đầu; công cụ đọc theo đoạn đọc được bản chữ."""
        chu = "".join(f"{i:06d},Áo thun\n" for i in range(20_000))
        t = self.tep("dai.csv", chu.encode("utf-16"))
        kq = self.chuan(t)
        self.assertEqual((self.d / (t["ma_tep"] + ".chu.txt")).read_text(encoding="utf-8"), chu)
        self.assertEqual(docchu.doc_tep(kq["cc"], self.d, {"tep": t["tep"], "doan": 1})["ok"], True)
        self.assertIn(docchu.CHU_DINHKEM["cat_codex"].format(ten="dai.csv"), kq["chen"])

    def test_toan_dau_roi_khong_don_bo_nho(self):
        """Tệp toàn dấu rời: mỗi khối vẫn ghi ra đĩa, không giữ lại cả tệp."""
        dai = []
        goc = docchu.unicodedata.normalize
        p = self.d / "dau.txt"
        p.write_bytes(b"a" + b"\xec" * (docchu.KHOI_DOC * 6))
        with mock.patch.object(docchu.unicodedata, "normalize", side_effect=lambda k, s: dai.append(len(s)) or goc(k, s)):
            docchu.chep_utf8(p, "cp1258", self.d / "ra.txt")
        self.assertLessEqual(max(dai), docchu.KHOI_DOC * 2)
        self.assertEqual(len((self.d / "ra.txt").read_text(encoding="utf-8").lstrip("\u00e0a")), docchu.KHOI_DOC * 6 - ((self.d / "ra.txt").read_text(encoding="utf-8")[0] == "\u00e0"))

    def test_utf8_co_byte_hong(self):
        """CDA 13:36: UTF-8 tiếng Việt có 01 byte hỏng vẫn đọc UTF-8 (ở đầu hay ở xa), không đọc nhầm bảng mã Windows."""
        than = "Giá bán,Ghi chú\nSố 5,ờ được\n".encode()
        for ten, b in (("dau", than + b"\xff" + than), ("xa", than * 3_000 + b"\xff" + than)):
            with self.subTest(ten):
                kq = self.chuan(self.tep(ten + ".csv", b))
                self.assertIn("Giá bán,Ghi chú\nSố 5,ờ được", kq["chen"])
                self.assertNotIn("GiĂ", kq["chen"])
                t = self.tep(ten + "b.csv", b)
                bang = docchu.doc_bang(self.d / t["tep"], ".csv")
                self.assertEqual((bang["mahoa"], bang["sheet"][0]["hang"][0][1][0][0]), ("utf-8", "Giá bán"))

    def test_mat_tep(self):
        """01 tệp kèm không còn trên đĩa: câu báo, tệp khác vẫn đọc."""
        from maychu.hethong.mohinh import trochuyen
        con = self.tep("con.txt", "còn đây".encode())
        for ten in ("a.csv", "a.bin", "a.docx", "a.png", "a.zip", "a.pdf"):
            with self.subTest(ten):
                mat = self.tep(ten, b"se mat " + ten.encode())
                (self.d / mat["tep"]).unlink()
                kq = trochuyen._chuan_bi_tep([mat, con], self.d)
                self.assertIn(docchu.CHU_DINHKEM["loi_doc"].format(ten=ten), kq["ds"])
                self.assertIn("còn đây", kq["chen"])

    def test_svg_html_chi_la_chu(self):
        svg = '<svg xmlns="x"><script>alert(1)</script><text>Doanh thu</text></svg>'
        kq = self.chuan(self.tep("a.svg", svg.encode("utf-16")), self.tep("b.html", f"<html>{svg}</html>".encode()))
        self.assertEqual(kq["chen"].count("<script>alert(1)</script>"), 2)

    def test_doan_sau_khac_bang_ma(self):
        """Đầu tệp là chữ thường, phần sau có byte Windows cũ → đọc lại cả tệp theo bảng mã Windows, không bỏ tệp."""
        kq = self.chuan(self.tep("a.txt", b"a" * 70_000 + " cà phê".encode("cp1258", "ignore")))
        self.assertIn("c\u00e0 ph\u00ea", kq["chen"])


class KiemNhanDien(unittest.TestCase):
    def test_bang_ma(self):
        self.assertEqual([loaitep.bang_ma(x) for x in (b"abc", "é".encode(), b"\xff\xfea\0", b"\xe0 b", b"\0\1", b"")],
                         ["utf-8-sig", "utf-8-sig", "utf-16", "cp1258", None, None])


class KiemNgayExcel(NenTep):
    def test_hoi_ai_o_ngay_hien_dung_ngay(self):
        """QĐ888: hỏi AI về .xlsx, ô ngày hiện đúng ngày như xem trước, không hiện số thứ tự ngày của Excel."""
        h = ('<row r="1"><c r="A1" s="1"><v>46027</v></c><c r="B1" s="2"><v>45000.520833333336</v></c><c r="C1"><v>46027</v></c>'
             '<c r="D1" s="3"><v>12</v></c><c r="E1" s="1"><v>-5</v></c><c r="F1" s="1" t="str"><v>46027</v></c></row>')
        self.assertEqual(docchu.boc(xlsx(self.d / "a.xlsx", [("T", h)]), "a.xlsx")["chu"],
                         "[T]\n2026-01-05\t2023-03-15 12:30:00\t46027\t12\t-5\t46027")
        h4 = '<row r="1"><c r="A1" s="1"><v>43538</v></c></row>'
        self.assertEqual(docchu.boc(xlsx(self.d / "b.xlsx", [("T", h4)], dau='<workbookPr date1904="1"/>'), "b.xlsx")["chu"], "[T]\n2023-03-15")

    def test_phan_kieu_hong_van_doc_du_chu(self):
        h = '<row r="1"><c r="A1" s="1"><v>46027</v></c><c r="B1" t="inlineStr"><is><t>kho Huế</t></is></c></row>'
        for kieu in ("<styleSheet", "", "<!DOCTYPE x [<!ENTITY a 'b'>]><x>&a;</x>"):
            kq = docchu.boc(xlsx(self.d / "c.xlsx", [("T", h)], kieu=kieu), "c.xlsx")
            self.assertEqual(kq["chu"], "[T]\n46027\tkho Huế", kieu)


if __name__ == "__main__":
    unittest.main()
