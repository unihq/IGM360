"""Bài kiểm 0.12.8 T128-01 – đọc Excel / CSV thành bảng có kiểu ô (QĐ460, QĐ471, QĐ802, QĐ887, QĐ897).

Tệp giả dựng ngay trong bài (S10: tên giả, số giả), 0 mạng, 0 CLI. Chốt: kiểu ô chữ / số / ngày / lỗi; gốc ngày 1900 và 1904;
ô công thức lấy giá trị đã tính; mã 19 chữ số dạng chữ giữ đủ; ô số từ 16 chữ số đánh dấu; trần 5.000 hàng mỗi trang tính;
S2 (tệp nén nở lớn), S3 (DTD, thực thể) và tệp hỏng → mã lỗi, không ném lỗi ra ngoài."""
import tempfile
import tracemalloc
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from maychu.hethong.mohinh import docchu

_O = "http://schemas." + "openxmlformats" + ".org/"
S, R, REL = _O + "spreadsheetml/2006/main", _O + "officeDocument/2006/relationships", _O + "package/2006/relationships"
KIEU = (f'<styleSheet xmlns="{S}"><numFmts count="4"><numFmt numFmtId="164" formatCode="dd/mm/yyyy\\ hh:mm"/>'
        '<numFmt numFmtId="165" formatCode="#,##0\\ &quot;đ/ngày&quot;"/><numFmt numFmtId="166" formatCode="[h]:mm"/>'
        '<numFmt numFmtId="167" formatCode="#,##0 \\USD"/></numFmts>'
        '<cellStyleXfs count="1"><xf numFmtId="14"/></cellStyleXfs>'   # kiểu nền, không được tính nhầm vào thứ tự cellXfs
        '<cellXfs count="6"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/><xf numFmtId="165"/>'
        '<xf numFmtId="166"/><xf numFmtId="167"/></cellXfs></styleSheet>')


def xlsx(p: Path, trang: list, chung=(), dau="", kieu=KIEU, **phan) -> Path:
    """trang: [(tên, các hàng XML, thuộc tính thêm của <sheet>)]."""
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{S}" xmlns:r="{R}">{dau}<sheets>' + "".join(
            f'<sheet name="{t[0]}" sheetId="{i}" r:id="rId{i}"{t[2] if len(t) > 2 else ""}/>' for i, t in enumerate(trang, 1))
            + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{REL}">' + "".join(
            f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(trang) + 1)) + "</Relationships>")
        if chung:
            z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{S}">' + "".join(f"<si>{x}</si>" for x in chung) + "</sst>")
        if kieu:
            z.writestr("xl/styles.xml", kieu)
        for i, t in enumerate(trang, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{S}"><sheetData>{t[1]}</sheetData></worksheet>')
        for ten, noi in phan.items():
            z.writestr(ten, noi)
    return p


class NenTep(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def o(self, kq, trang=0):
        """{"A1": (chữ, kiểu)} của 01 trang tính."""
        self.assertIsNone(kq["loi"], kq)
        return {docchu.chu_cot(c) + str(so): o[:2] for so, hang in kq["sheet"][trang]["hang"] for c, o in hang.items()}


class KiemExcel(NenTep):
    def test_kieu_o(self):
        hang = ('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Doanh thu</t></is></c></row>'
                '<row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3"><v>1250000.5</v></c><c r="C3" s="1"><v>45000</v></c>'
                '<c r="D3" s="2"><v>45000.520833333336</v></c><c r="E3" s="3"><v>12</v></c><c r="F3"><f>B3*2</f><v>2500001</v></c>'
                '<c r="G3" t="e"><f>1/0</f><v>#DIV/0!</v></c><c r="H3"><f>B3+1</f></c><c r="I3" t="b"><v>1</v></c>'
                '<c r="J3" s="4"><v>1.5</v></c><c r="K3" s="5"><v>7</v></c><c r="L3" t="str"><f>A3</f><v>chữ</v></c></row>')
        kq = docchu.doc_bang(xlsx(self.d / "a.xlsx", [("Tháng 12", hang)], chung=[
            "<t>Mã đơn</t>", "<r><t>5764</t></r><r><t>607523034234880</t></r><rPh sb='0' eb='1'><t>phiên âm</t></rPh>"]))
        o = self.o(kq)
        self.assertEqual(o["A1"], ("Mã đơn", "chu"))
        self.assertEqual(o["B1"], ("Doanh thu", "chu"))
        self.assertEqual(o["A3"], ("5764607523034234880", "chu"), "mã 19 chữ số dạng chữ phải giữ đủ, bỏ phiên âm")
        self.assertEqual(o["B3"], ("1250000.5", "so"), "giữ chữ gốc của số")
        self.assertEqual(o["C3"], ("2023-03-15", "ngay"))
        self.assertEqual(o["D3"], ("2023-03-15 12:30:00", "ngay"), "làm tròn tới giây, không lệch 12:29:59")
        self.assertEqual(o["E3"], ("12", "so"), "chữ 'ngày' trong ngoặc kép của khuôn số không biến số thành ngày")
        self.assertEqual(o["F3"], ("2500001", "so"), "ô công thức lấy giá trị đã tính")
        self.assertEqual(o["G3"], ("#DIV/0!", "loi"))
        self.assertEqual(o["H3"], ("", "loi"), "công thức chưa có giá trị tính sẵn")
        self.assertEqual(o["I3"], ("TRUE", "chu"))
        self.assertEqual(o["J3"], ("1.5", "so"), "khuôn khoảng giờ [h]:mm không phải ngày")
        self.assertEqual(o["K3"], ("7", "so"), "khuôn tiền USD không phải ngày")
        self.assertEqual(o["L3"], ("chữ", "chu"))
        t = kq["sheet"][0]
        self.assertEqual([so for so, _ in t["hang"]], [1, 3], "bỏ hàng rỗng, giữ số hàng thật")
        self.assertEqual((t["ten"], t["an"], t["cat"], t["so_cot"]), ("Tháng 12", False, None, 12))
        self.assertEqual(t["o_loi"], [{"hang": 3, "cot": "G", "lydo": "loi_congthuc"}, {"hang": 3, "cot": "H", "lydo": "chua_tinh"}])
        self.assertEqual(t["hang"][1][1][2], ("2023-03-15", "ngay", "45000"), "giữ số gốc của ô ngày")

    def test_goc_ngay_1904_va_dau_1900(self):
        h = '<row r="1"><c r="A1" s="1"><v>43538</v></c><c r="B1" s="1"><v>1</v></c><c r="C1" s="2"><v>0.75</v></c></row>'
        k1904 = docchu.doc_bang(xlsx(self.d / "b.xlsx", [("T", h)], dau='<workbookPr date1904="1"/>'))
        self.assertEqual(self.o(k1904)["A1"], ("2023-03-15", "ngay"))
        k1900 = docchu.doc_bang(xlsx(self.d / "c.xlsx", [("T", h)]))
        self.assertEqual(self.o(k1900)["B1"], ("1900-01-01", "ngay"), "Excel coi 1900 là năm nhuận: số 1 = 01/01/1900")
        self.assertEqual(self.o(k1900)["C1"], ("18:00:00", "ngay"))

    def test_so_dai_danh_dau(self):
        h = ('<row r="1"><c r="A1"><v>5.7646075230342349E+18</v></c><c r="B1"><v>999999999999999</v></c>'
             '<c r="C1"><v>1000000000000000</v></c><c r="D1"><v>0.30000000000000004</v></c></row>')
        t = docchu.doc_bang(xlsx(self.d / "d.xlsx", [("T", h)]))["sheet"][0]
        self.assertEqual([(x["cot"], x["lydo"]) for x in t["o_loi"]], [("A", "so_dai"), ("C", "so_dai")])
        self.assertEqual(t["hang"][0][1][0][:2], ("5.7646075230342349E+18", "so"), "không đổi số thực")

    def test_nhieu_trang_an_va_tran_hang(self):
        def n(k):
            return "".join(f'<row r="{i}"><c r="A{i}"><v>{i}</v></c></row>' for i in range(1, k + 1))
        p = xlsx(self.d / "e.xlsx", [("Một", n(3_004)), ("Hai", n(5_001), ' state="hidden"'), ("Ba", "")])
        kq = docchu.doc_bang(p)
        self.assertEqual([(t["ten"], t["an"], len(t["hang"]), t["cat"]) for t in kq["sheet"]],
                         [("Một", False, 3_004, None), ("Hai", True, 5_000, "hang"), ("Ba", False, 0, None)])
        kq = docchu.doc_bang(p, hang_toida=20)
        self.assertEqual([len(t["hang"]) for t in kq["sheet"]], [20, 20, 0])

    def test_tran_so_o(self):
        h = "".join(f'<row r="{i}">' + "".join(f'<c r="{c}{i}"><v>1</v></c>' for c in "ABCDE") + "</row>" for i in range(1, 11))
        with mock.patch.object(docchu, "BANG_O_TOIDA", 22):
            kq = docchu.doc_bang(xlsx(self.d / "f.xlsx", [("Một", h), ("Hai", h)]))
        self.assertEqual([(len(t["hang"]), t["cat"]) for t in kq["sheet"]], [(4, "o"), (0, "o")])

    def test_s2_bom_nen(self):
        lon = "<row><c><v>1</v></c></row>" * 400
        with mock.patch.object(docchu, "EXCEL_PHAN_TOIDA", 5_000):
            kq = docchu.doc_bang(xlsx(self.d / "g.xlsx", [("Lớn", lon), ("Nhỏ", '<row><c><v>5</v></c></row>')], kieu=""))
            self.assertIsNone(kq["loi"])
            self.assertEqual([t["loi"] for t in kq["sheet"]], ["qua_lon", None], "01 trang quá lớn không làm mất trang khác")
            self.assertEqual(kq["sheet"][1]["hang"], [(1, {0: ("5", "so", "5")})])
            kq = docchu.doc_bang(xlsx(self.d / "h.xlsx", [("T", "")], kieu="", chung=["<t>" + "a" * 6_000 + "</t>"]))
            self.assertEqual((kq["loi"], kq["sheet"]), ("qua_lon", []))

    def test_s3_dtd_thuc_the(self):
        for i, dau in enumerate(('<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>', "<!DOCTYPE x>")):
            p = self.d / f"i{i}.xlsx"
            xlsx(p, [("T", "")], kieu=dau + KIEU)
            self.assertEqual(docchu.doc_bang(p)["loi"], "khong_an_toan", dau)
        p = xlsx(self.d / "k.xlsx", [("T", '<row><c><v>1</v></c></row>')])
        with zipfile.ZipFile(p) as z:
            phan = {n: z.read(n) for n in z.namelist()}
        phan["xl/worksheets/sheet1.xml"] = b'<!DOCTYPE x [<!ENTITY a "b">]>' + phan["xl/worksheets/sheet1.xml"]
        with zipfile.ZipFile(p, "w") as z:
            for n, v in phan.items():
                z.writestr(n, v)
        self.assertEqual(docchu.doc_bang(p)["loi"], "khong_an_toan")

    def test_o_khai_cot_sai(self):
        """CDA 15d: `ZZZZZ1` (cột ngoài XFD) – bỏ ô, đánh dấu, không dựng hàng triệu cột trống; số `nan` không làm hỏng tệp."""
        h = '<row r="1"><c r="A1"><v>1</v></c><c r="ZZZZZ1"><v>2</v></c><c r="XFD1"><v>3</v></c><c r="B1" s="1"><v>nan</v></c></row>'
        p = xlsx(self.d / "l.xlsx", [("T", h)])
        t = docchu.doc_bang(p)["sheet"][0]
        self.assertEqual((sorted(t["hang"][0][1]), t["so_cot"]), ([0, 1, 16_383], 16_384))
        self.assertEqual(t["o_loi"], [{"hang": 1, "cot": "B", "lydo": "so_sai"}, {"hang": 1, "cot": "", "lydo": "cot_sai"}])
        self.assertEqual(t["hang"][0][1][1], ("nan", "loi", "nan"))
        kq, dinh = self.do_bo_nho(p)
        self.assertLess(dinh, 5 * docchu.MB, "bóc chữ cho AI: đỉnh bộ nhớ")
        self.assertIn("1\tnan", kq["chu"])
        self.assertEqual(kq["bao"], [docchu.CHU_DINHKEM["o_sai"].format(ten="l.xlsx")])

    def test_chuoi_chung_lap(self):
        """CDA 15d: 01 chuỗi dùng chung lặp nhiều ô, hoặc nhiều hàng chỉ có ô cột cuối – đếm ký tự trong lúc đọc."""
        lap = "".join(f'<row r="{i}">' + '<c t="s"><v>0</v></c>' * 100 + "</row>" for i in range(1, 21))
        xa = "".join(f'<row r="{i}"><c r="XFD{i}"><v>1</v></c></row>' for i in range(1, 3_001))
        for ten, h in (("lap.xlsx", lap), ("xa.xlsx", xa)):
            p = xlsx(self.d / ten, [("T", h), ("Sau", '<row><c><v>9</v></c></row>')], chung=["<t>" + "a" * 100_000 + "</t>"])
            with self.subTest(ten):
                kq, dinh = self.do_bo_nho(p)
                self.assertLess(dinh, 12 * docchu.MB)
                self.assertEqual(kq["bao"], [docchu.CHU_DINHKEM["cat_kytu"].format(ten=ten)])
                self.assertLessEqual(len(kq["chu"]), docchu.EXCEL_KYTU_TOIDA)

    def test_so_ngoai_tam(self):
        """CDA: số mũ rất lớn chỉ làm lỗi đúng ô đó, không làm hỏng cả tệp."""
        h = ('<row r="1"><c r="A1"><v>1E+1000000</v></c><c r="B1"><v>-1E+400</v></c><c r="C1" s="1"><v>1E+1000000</v></c>'
             '<c r="D1"><v>0E+99</v></c><c r="E1"><v>7</v></c></row>')
        kq = docchu.doc_bang(xlsx(self.d / "m.xlsx", [("T", h)]))
        self.assertEqual({k: v[1] for k, v in self.o(kq).items()}, {"A1": "loi", "B1": "loi", "C1": "loi", "D1": "so", "E1": "so"})
        self.assertEqual([(x["cot"], x["lydo"]) for x in kq["sheet"][0]["o_loi"]], [("A", "so_sai"), ("B", "so_sai"), ("C", "so_sai")])

    def chung_phan(self, ten, hang, so_trang):
        """Nhiều trang tính cùng trỏ 01 phần XML (tệp vài KB, đọc ra rất lớn)."""
        p = xlsx(self.d / ten, [(f"T{i}", hang if i == 0 else "") for i in range(so_trang)])
        with zipfile.ZipFile(p) as z:
            phan = {n: z.read(n) for n in z.namelist()}
        for i in range(2, so_trang + 1):
            phan["xl/_rels/workbook.xml.rels"] = phan["xl/_rels/workbook.xml.rels"].replace(f"sheet{i}.xml".encode(), b"sheet1.xml")
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            for n, v in phan.items():
                z.writestr(n, v)
        return p

    def test_tran_ky_tu_ca_tep(self):
        """CDA: 01 ô 5 triệu ký tự, 60 trang trỏ chung 01 phần – trần tổng ký tự mỗi lần đọc, đếm cả khi chỉ xem 20 hàng."""
        p = self.chung_phan("n.xlsx", '<row r="1"><c r="A1" t="inlineStr"><is><t>' + "a" * 5_000_000 + "</t></is></c></row>", 60)
        self.assertLess(p.stat().st_size, 20_000)
        for hang in (5_000, 20):
            tracemalloc.start()
            try:
                kq, dinh = docchu.doc_bang(p, hang_toida=hang), tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertLess(dinh, 60 * docchu.MB)
            self.assertEqual([t["cat"] for t in kq["sheet"]], [None] * 4 + ["o"] * 56)
        with mock.patch.object(docchu, "BANG_KYTU_TOIDA", 10):   # chuỗi dùng chung không tính: nhiều ô trỏ 01 bản
            h = '<row r="1">' + '<c t="s"><v>0</v></c>' * 20 + "</row>"
            self.assertIsNone(docchu.doc_bang(xlsx(self.d / "o.xlsx", [("T", h)], chung=["<t>abcdef</t>"]))["sheet"][0]["cat"])

    def test_khuon_so_dai(self):
        """QA LOI-0128-QA-1: khuôn số rất dài không làm đứng phần mềm (biểu thức tìm chậm theo bình phương)."""
        import time
        for x in ("[", "[h", '"', "\\", "[a"):
            kieu = KIEU.replace('formatCode="[h]:mm"', 'formatCode="' + (x * (1_000_000 // len(x))).replace('"', "&quot;") + '"')
            p = xlsx(self.d / "s.xlsx", [("T", '<row r="1"><c r="A1" s="4"><v>45000</v></c><c r="B1" s="1"><v>45000</v></c></row>')], kieu=kieu)
            t = time.perf_counter()
            o = self.o(docchu.doc_bang(p))
            self.assertLess(time.perf_counter() - t, 2, x)
            self.assertEqual((o["A1"], o["B1"]), (("45000", "so"), ("2023-03-15", "ngay")))
        nhieu = "".join(f'<numFmt numFmtId="{i}" formatCode="{"[" * 1_000}"/>' for i in range(200, 5_200))
        t = time.perf_counter()
        docchu.doc_bang(xlsx(self.d / "t.xlsx", [("T", "")], kieu=KIEU.replace("</numFmts>", nhieu + "</numFmts>")))
        self.assertLess(time.perf_counter() - t, 2, "nhiều khuôn vừa")
        self.assertTrue(docchu._la_khuon_ngay("[$-42A]dd/mm/yyyy;@"), "mã vùng ngày tiếng Việt của Excel")

    def test_tran_byte_giai_nen_ca_tep(self):
        """T128-02 kèm (CPO 19/12): tổng giải nén 300 MB / tệp Excel, đếm mọi lần mở phần; giữ phần đã đọc, báo cắt."""
        self.assertEqual(docchu.EXCEL_TONG_TOIDA, 300 * docchu.MB)
        h = '<row r="1"><c r="A1"><v>7</v></c></row>' + " " * 200_000
        p = self.chung_phan("r.xlsx", h, 10)
        with mock.patch.object(docchu, "EXCEL_TONG_TOIDA", 670_000):
            kq, chu = docchu.doc_bang(p), docchu.boc(p)
        self.assertEqual([(len(t["hang"]), t["cat"], t["loi"]) for t in kq["sheet"]], [(1, None, None)] * 3 + [(1, "o", None)] + [(0, "o", None)] * 6)
        self.assertEqual(chu["bao"], [docchu.CHU_DINHKEM["cat_giainen"].format(ten="r.xlsx", n="0,6")])
        self.assertEqual(chu["chu"], "\n\n".join(f"[T{i}]\n7" for i in range(4)))
        self.assertEqual((docchu.boc(p)["bao"], {t["cat"] for t in docchu.doc_bang(p)["sheet"]}), ([], {None}))

    def test_tran_the_xml_ca_tep(self):
        """CDA: hàng rỗng, ô rỗng cũng tính công đọc. Trang thật kẻ khung hết 1.048.576 hàng vẫn đọc trọn."""
        with mock.patch.object(docchu, "BANG_THE_TOIDA", 1_000):
            for ten, h in (("p.xlsx", "<row/>" * 600), ("q.xlsx", "<row>" + "<c/>" * 599 + "</row>")):
                with self.subTest(ten):
                    kq = docchu.doc_bang(self.chung_phan(ten, h, 5))
                    self.assertEqual([t["cat"] for t in kq["sheet"]], [None] + ["o"] * 4)
        self.assertGreaterEqual(docchu.BANG_THE_TOIDA, 3 * 1_048_576)

    def do_bo_nho(self, p):
        tracemalloc.start()
        try:
            return docchu.boc(p), tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()

    def test_tep_hong(self):
        ca = {"rong.xlsx": (b"", "loi_doc"), "chu.xlsx": ("không phải zip".encode(), "loi_doc"),
              "khoa.xlsx": (docchu.DAU_OLE + b"\0" * 600 + "EncryptedPackage".encode("utf-16-le"), "mat_khau"),
              "doi_cu.xlsx": (docchu.DAU_OLE + b"\0" * 600, "loi_doc")}
        for ten, (noi, ma) in ca.items():
            (self.d / ten).write_bytes(noi)
            with self.subTest(ten):
                self.assertEqual(docchu.doc_bang(self.d / ten), {"loi": ma, "mahoa": None, "sheet": []})
        with zipfile.ZipFile(self.d / "word.xlsx", "w") as z:
            z.writestr("word/document.xml", "<a/>")
        self.assertEqual(docchu.doc_bang(self.d / "word.xlsx")["loi"], "loi_doc")
        self.assertEqual(docchu.doc_bang(self.d / "khong_co.xlsx")["loi"], "loi_doc")
        (self.d / "x.docx").write_bytes(b"")
        self.assertIsNone(docchu.doc_bang(self.d / "x.docx"), "loại khác: nơi gọi tự xử lý")


class KiemCsv(NenTep):
    def csv(self, noi, ten="a.csv"):
        (self.d / ten).write_bytes(noi if isinstance(noi, bytes) else noi.encode("utf-8"))
        return docchu.doc_bang(self.d / ten)

    def test_dau_ngan_va_dau_nhay(self):
        for d in (",", ";", "\t", "|"):
            with self.subTest(d):
                kq = self.csv(f'Mã{d}Tên hàng{d}Giá\r\n\r\n5764607523034234880{d}"Áo, quần; \n size | M"{d}12.000\r\n')
                o = self.o(kq)
                self.assertEqual(o["A1"], ("Mã", "chu"))
                self.assertEqual(o["A3"], ("5764607523034234880", "chu"))
                self.assertEqual(o["B3"][0], "Áo, quần; \n size | M")
                self.assertEqual(o["C3"], ("12.000", "chu"), "CSV không có kiểu ô: giữ nguyên chữ")
                self.assertEqual(kq["sheet"][0]["so_cot"], 3)
        o = self.o(self.csv("sep=;\r\na;b,c\r\n"))
        self.assertEqual((o["A1"][0], o["B1"][0]), ("a", "b,c"), "dòng khai sep= của Excel")

    def test_bang_ma(self):
        chu = "Tên,Số\nÁo thun,5\n"
        for ten, b, ma in (("bom", b"\xef\xbb\xbf" + chu.encode(), "utf-8"), ("u16le", chu.encode("utf-16"), "utf-16"),
                           ("u8", chu.encode(), "utf-8"), ("1258", "Tên,Số\nGiá,5\n".replace("ố", "ô").encode("cp1258"), "cp1258")):
            with self.subTest(ten):
                kq = self.csv(b)
                self.assertEqual((self.o(kq)["A1"][0], kq["mahoa"]), ("Tên", ma))
        self.assertEqual(self.csv(b"a,b\x00\x01\x02\n")["loi"], "loi_doc", "tệp nhị phân đổi đuôi .csv")

    def test_loi_so_dai_va_tran(self):
        t = self.csv("a,b\n#N/A,5.76461E+18\n")["sheet"][0]
        self.assertEqual(t["hang"][1][1][0][1], "loi")
        self.assertEqual([(x["hang"], x["cot"], x["lydo"]) for x in t["o_loi"]], [(2, "A", "loi_congthuc"), (2, "B", "so_dai")])
        t = self.csv("".join(f"{i},x\n" for i in range(5_001)))["sheet"][0]
        self.assertEqual((len(t["hang"]), t["cat"]), (5_000, "hang"))
        with mock.patch.object(docchu, "CSV_DONG_TOIDA", 1_000):
            self.assertEqual(self.csv("a" * 2_000)["loi"], "loi_doc", "01 dòng dài bất thường không nạp hết vào bộ nhớ")
        self.assertEqual(self.csv("")["sheet"][0]["hang"], [])

    def test_csv_rong_ngang(self):
        """CDA: dòng dài hơn 131.072 ký tự nhưng nhiều cột vẫn đọc; cột ngoài XFD bỏ và báo."""
        dong = ",".join(["x" * 70] * 2_000) + "\n"
        t = self.csv(dong * 3)["sheet"][0]
        self.assertEqual((len(t["hang"]), t["so_cot"], t["o_loi"]), (3, 2_000, []))
        t = self.csv(",".join(["1"] * 20_000) + "\n")["sheet"][0]
        self.assertEqual((t["so_cot"], t["o_loi"]), (16_384, [{"hang": 1, "cot": "", "lydo": "cot_sai"}]))


if __name__ == "__main__":
    unittest.main()
