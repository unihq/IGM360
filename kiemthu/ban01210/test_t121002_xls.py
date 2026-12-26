"""T1210-02: đọc tệp Excel đời cũ .xls như .xlsx ở cả 03 chỗ: Cổng nạp, "Hỏi AI về tệp này", tệp kèm Trò chuyện (QĐ892, QĐ1015, QĐ1088).

Cặp tệp cùng nội dung lưu bằng Excel, số giả, tên giả; AI giả, Drive giả, 0 mạng. Chốt: 02 kiểu tệp ra cùng ô, cùng chữ, cùng câu hỏi, cùng số trong sổ;
tệp hỏng, có mật khẩu thì báo đúng câu; bộ đọc là chương trình riêng, không nhận khóa nào của máy chủ."""
import io
import os
import re
import struct
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban01210.tep_xls import BAN_XLS, BAN_XLSX, CAP_XLS, CAP_XLSX
from maychu.hethong import bocuc, loaitep
from maychu.hethong.mohinh import docchu, trochuyen

GOC = Path(__file__).resolve().parents[2]


def goc1904(xls: bytes, xlsx: bytes) -> tuple[bytes, bytes]:
    """Cùng cặp tệp, đổi sang gốc ngày 1904."""
    dau = struct.pack("<HHH", 0x22, 2, 0)
    assert xls.count(dau) == 1
    ra = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(xlsx)) as z, zipfile.ZipFile(ra, "w") as w:
        for n in z.namelist():
            x = z.read(n)
            w.writestr(n, x.replace(b"<workbookPr", b'<workbookPr date1904="1"') if n == "xl/workbook.xml" else x)
    return xls.replace(dau, struct.pack("<HHH", 0x22, 2, 1)), ra.getvalue()


def co_matkhau() -> bytes:
    """Bản ghi thứ hai của sổ thành bản ghi báo có mật khẩu."""
    dau = struct.pack("<HHH", 0xE1, 2, 0x04B0)
    assert BAN_XLS.count(dau) == 1
    return BAN_XLS.replace(dau, struct.pack("<HHH", 0x2F, 2, 0x04B0))


class KiemDocBang(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def tep(self, ten, b):
        (self.d / ten).write_bytes(b)
        return self.d / ten

    def test_khuon_co_dieu_kien_khong_doi_o(self):
        """.xlsx: khuôn số của định dạng có điều kiện trùng mã với khuôn của ô thì không đổi cách hiểu ngày, số, số chia 1.000."""
        with zipfile.ZipFile(io.BytesIO(CAP_XLSX)) as z:
            tep = {n: z.read(n) for n in z.namelist()}
        khuon = re.findall(rb'<numFmt numFmtId="(\d+)" formatCode="([^"]*)"', tep["xl/styles.xml"])
        ngay = [n for n, k in khuon if b"yy" in k]
        self.assertTrue(ngay and len(ngay) < len(khuon) and any(b"0," in k for _, k in khuon))
        dxf = b"".join(b'<dxf><numFmt numFmtId="%s" formatCode="%s"/></dxf>' % (n, b"0" if n in ngay else b"dd/mm/yyyy") for n, _ in khuon)
        tep["xl/styles.xml"], so = re.subn(rb"<dxfs[^>]*/>|<dxfs[^>]*>.*?</dxfs>", b'<dxfs count="%d">' % len(khuon) + dxf + b"</dxfs>", tep["xl/styles.xml"])
        self.assertEqual(so, 1)
        ra = io.BytesIO()
        with zipfile.ZipFile(ra, "w") as w:
            for n, x in tep.items():
                w.writestr(n, x)
        a, b = self.tep("a.xlsx", CAP_XLSX), self.tep("b.xlsx", ra.getvalue())
        self.assertEqual(docchu.doc_bang(a, ".xlsx", day_du=True), docchu.doc_bang(b, ".xlsx", day_du=True))
        self.assertEqual(docchu.boc(a, "x", duoi=".xlsx")["chu"], docchu.boc(b, "x", duoi=".xlsx")["chu"])

    def test_ra_cung_bang_voi_xlsx(self):
        """Ngày, tháng, giờ, khoảng giờ, loại tiền, số chia 1.000, số âm, ô lỗi, ô công thức, ô gộp, hàng ẩn, cột ẩn, trang ẩn, gốc ngày 1904."""
        for goc, (cu, moi) in {"1900": (CAP_XLS, CAP_XLSX), "1904": goc1904(CAP_XLS, CAP_XLSX), "ban": (BAN_XLS, BAN_XLSX)}.items():
            a, b = self.tep("a.xls", cu), self.tep("a.xlsx", moi)
            for k in ({}, {"day_du": True}, {"day_du": True, "moi_hang": True}, {"hang_toida": 3}, {"hang_toida": 3, "day_du": True}):
                with self.subTest(goc=goc, **k):
                    x, y = docchu.doc_bang(a, ".xls", **k), docchu.doc_bang(b, ".xlsx", **k)
                    self.assertIsNone(y["loi"])
                    self.assertEqual(x, y)
            with self.subTest(goc=goc, chu=True):
                self.assertEqual(docchu.boc(a, "a", duoi=".xls"), docchu.boc(b, "a", duoi=".xlsx"))

    def test_o_dung(self):
        s = docchu.doc_bang(self.tep("a.xls", CAP_XLS), ".xls", day_du=True)["sheet"]
        self.assertEqual([(t["ten"], t["an"]) for t in s], [("Ban_Hang", False), ("Quang_Cao", False), ("An", True)])
        h = dict(s[0]["hang"])
        self.assertEqual([h[2][c][:2] for c in (0, 1, 2, 4, 8)], [("2026-12-03", "ngay"), ("Shop gia 0", "chu"), ("2469134.5", "so"), ("-2001", "so"), ("12:28:48", "ngay")])
        self.assertEqual([h[10][2][0], h[12][0][:2], h[12][3][0]], ["54320959", ("#DIV/0!", "loi"), "chu 20"])

    def test_cham_tran_thi_neu_ro(self):
        """Quá trần số ô: dừng đọc, không báo là đã đọc đủ, vẫn nêu tên các trang sau."""
        with mock.patch.object(docchu, "BANG_O_TOIDA", 20):
            kq = docchu.doc_bang(self.tep("a.xls", CAP_XLS), ".xls")
        self.assertEqual([(t["ten"], t["cat"]) for t in kq["sheet"]], [("Ban_Hang", "o"), ("Quang_Cao", "o"), ("An", "o")])

    def test_tep_hong_va_mat_khau(self):
        cau = docchu.CHU_DINHKEM
        for ten, b, loi, chu in (("mk.xls", co_matkhau(), "mat_khau", cau["mat_khau"]), ("cut.xls", BAN_XLS[:9_000], "loi_doc", None), ("rac.xls", BAN_XLS[:512] + bytes(9_000), "loi_doc", None)):
            with self.subTest(ten):
                p = self.tep(ten, b)
                self.assertEqual((docchu.doc_bang(p, ".xls")["loi"], docchu.doc_bang(p, ".xls")["sheet"]), (loi, []))
                kq = docchu.boc(p, ten, duoi=".xls")
                self.assertIsNone(kq["chu"])
                self.assertEqual(len(kq["bao"]), 1)
                if chu:
                    self.assertEqual(kq["bao"], [chu.format(ten=ten)])

    def test_dung_giua_chung_khong_coi_la_du(self):
        """Chương trình đọc tắt khi chưa báo đọc đủ: tệp chưa đọc được, không nhận phần đã có."""
        gia = self.d / "gia.py"
        gia.write_text('print(\'{"goc1904":false,"khuon":{},"xf":[],"trang":[["A",false]]}\')\n', encoding="utf-8")
        with mock.patch.object(docchu, "DOC_XLS", gia):
            self.assertEqual(docchu.doc_bang(self.tep("a.xls", BAN_XLS), ".xls")["loi"], "loi_doc")

    def test_chuong_trinh_rieng_khong_nhan_khoa(self):
        that, da = subprocess.Popen, []

        def mo(*a, **k):
            da.append((that(*a, **k), a[0], k))
            return da[-1][0]
        with mock.patch.dict(os.environ, {"KHOA_GIA": "bi mat"}), mock.patch.object(docchu.subprocess, "Popen", side_effect=mo):
            docchu.doc_bang(self.tep("a.xls", BAN_XLS), ".xls")
            docchu.doc_bang(self.tep("b.xls", CAP_XLS), ".xls", hang_toida=1)
        self.assertEqual(len(da), 2)
        for pr, lenh, k in da:
            self.assertIsNotNone(pr.returncode, "đọc xong thì chương trình đã tắt")
            self.assertIn("-I", lenh)
            self.assertLessEqual(set(k["env"]), {"PATH", "SYSTEMROOT", "LANG"})

    def test_mot_bo_doc_chung(self):
        """Chỉ `docxls.py` dùng thư viện đọc .xls; Kho tài liệu không đổi loại tệp nhận."""
        dung = [p.name for p in (GOC / "maychu").rglob("*.py") if re.search(r"^\s*(?:import|from)\s+xlrd\b", p.read_text(encoding="utf-8"), re.M)]
        self.assertEqual(dung, ["docxls.py"])
        self.assertNotIn(".xls", docchu.LOAI)
        self.assertEqual([loaitep.nhom(x) for x in ("xls", "xlsx", "doc")], ["a", "a", "c"])


class KiemBaCho(NenGhi):
    CT = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
        "ten": "chính", "sheet": "Ban", "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
        "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay"}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"},
                {"cot": "D", "truong": "so_don", "kieu": "so"}, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}]}]}

    def di(self, than, ten):
        """Nạp → xem trước → AI đọc → trả lời ô lỗi → ghi sổ; trả những gì người dùng thấy và số trong sổ."""
        lo = self.lo_moi(than, ten)
        xem = self.c.get(f"/api/congnap/lo/{lo}/xemtruoc").json()
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, self.CT)
        cau_ai, x = self.goi[0][0], self.xem(lo)
        cau = [(q["ma"], q.get("so_dong")) for q in x["cau"]]
        for q in self.hoi(x):
            x = self.tra(lo, q, "de_cho")
        self.ghi(lo)
        return xem, re.sub("du_lieu_[0-9a-f]+", "du_lieu", cau_ai).replace(ten, "TEP"), cau, x["so_dong"], self.so()

    def test_cong_nap_toi_so(self):
        cu = self.di(BAN_XLS, "ban.xls")
        self.assertEqual(cu[0]["nhom"], "a")
        self.assertEqual(cu[2][0][0], "CH12", "ô lỗi thì hỏi")
        self.assertEqual(cu[4][("S1", 14, "gmv")], 200070)
        lo = self.b01()[0][0]
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(), {})
        moi = self.di(BAN_XLSX, "ban.xlsx")
        for a, b in zip(cu, moi):
            self.assertEqual(a, b)

    def khoi_chen(self, than, ten, qua_congnap):
        if qua_congnap:
            ma = self.c.post(f"/api/congnap/lo/{self.lo_moi(than, ten)}/hoi_ai", headers=H).json()["ma_tep"]
        else:
            ma = self.c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": ten}).json()["ma_tep"]
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"noidung": "Tổng là bao nhiêu?", "tep": [ma]}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        return goi.call_args.kwargs["tep"]["chen"]

    def test_hoi_ai_va_tep_kem(self):
        chu = docchu.boc(self.tep_mau(BAN_XLSX), "x", duoi=".xlsx")["chu"]
        self.assertIn("2026-12-14\tShop A\t2000.7\t6\t-20.2", chu)
        for qua in (True, False):
            for ten, than in (("ban.xls", BAN_XLS), ("ban.xlsx", BAN_XLSX)):
                with self.subTest(ten, qua_congnap=qua):
                    self.assertIn(chu, self.khoi_chen(than, ten, qua))

    def test_tep_trong_tep_nen(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("so/ban.xls", BAN_XLS)
        self.assertIn("Shop A\t2000.7\t6\t-20.2", self.khoi_chen(b.getvalue(), "goi.zip", False))

    def tep_mau(self, b):
        p = self.dl / "mau.xlsx"
        p.write_bytes(b)
        return p


if __name__ == "__main__":
    unittest.main()
