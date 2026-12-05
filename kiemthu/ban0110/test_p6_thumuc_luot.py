"""Bài kiểm 0.11.0 phần P6 – thư mục lượt + đính kèm phương án Lai + PDF (T04; phiếu dựng PD16–PD21, PD71).

PD16 thư mục lượt riêng, lượt khác giữ thư mục trống · PD17 tải tệp lên (gửi thẳng thân, tên lưu = băm) · PD18 cờ Claude
(Read, Grep, Glob + 01 JSON `--settings`) · PD19 Codex nhận chữ tệp cắt 100.000 ký tự · PD20 bóc chữ Word / Excel / PDF ·
PD21 dọn sau 03 ngày · PD71 thư mục tạm của `_chay_as` vẫn bị xóa (B01-HOI-CHOT). Dữ liệu tạm, CLI giả (giả `_chay`,
`subprocess`), 0 mạng, 0 ghi `/dulieu` thật; biến `CLAUDE_CONFIG_DIR` bỏ trong lúc chạy bài (G14).
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, docchu, loidan, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenDl, NenGoi

DAY087 = Path(__file__).resolve().parents[1] / "ban087"
PY = [sys.executable, "-X", "utf8"]
_OOXML = "http://schemas." + "openxmlformats" + ".org/"   # không gian tên Word / Excel chuẩn – ghép từ mảnh (máy quét)
W = _OOXML + "wordprocessingml/2006/main"
S = _OOXML + "spreadsheetml/2006/main"
R = _OOXML + "officeDocument/2006/relationships"
REL = _OOXML + "package/2006/relationships"
C = docchu.CHU_DINHKEM


def bo_bien_dangnhap(tc: unittest.TestCase) -> None:
    tc.enterContext(mock.patch.dict(os.environ))
    os.environ.pop("CLAUDE_CONFIG_DIR", None)


def ket_qua(lenh, ok="ok"):
    if "exec" in lenh:
        dong = [{"type": "item.completed", "item": {"type": "agent_message", "text": ok}},
                {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}]
    else:
        dong = [{"type": "result", "subtype": "success", "result": ok, "usage": {"input_tokens": 1, "output_tokens": 1}}]
    return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x) for x in dong), "")


def co(lenh, ten):
    return lenh[lenh.index(ten) + 1]


# ---------------- tệp mẫu dựng bằng chương trình ----------------
def docx_mau(p: Path, than: str) -> Path:
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", than)
    return p


DOCX = (f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}"><w:body>'
        '<w:p><w:r><w:t>Đoạn một</w:t></w:r><w:r><w:tab/><w:t>tiếp</w:t></w:r></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Ô A1</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Ô B1</w:t></w:r></w:p></w:tc>'
        '</w:tr></w:tbl><w:p><w:r><w:t>Đoạn cuối</w:t></w:r></w:p></w:body></w:document>')


def xlsx_mau(p: Path, so_hang: int) -> Path:
    hang = ['<row r="1"><c r="A1" t="inlineStr"><is><t>H1</t></is></c><c r="B1" t="s"><v>0</v></c><c r="C1"><v>1</v></c></row>']
    hang += [f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>H{i}</t></is></c><c r="C{i}"><v>{i}</v></c></row>'
             for i in range(2, so_hang + 1)]
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets>'
                                      '<sheet name="Doanh thu" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{REL}">'
                                                 '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{S}"><si><t>Chữ chung</t></si></sst>')
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{S}"><sheetData>{"".join(hang)}</sheetData></worksheet>')
    return p


def pdf_mau(trang: list) -> bytes:
    """PDF tối thiểu: mỗi phần tử 01 trang – chữ (Helvetica) hoặc None (trang không có chữ, như ảnh quét)."""
    n = len(trang)
    dt = [b"<< /Type /Catalog /Pages 2 0 R >>",
          ("<< /Type /Pages /Kids [" + " ".join(f"{4 + 2 * i} 0 R" for i in range(n)) + f"] /Count {n} >>").encode(),
          b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, t in enumerate(trang):
        noi = (f"BT /F1 12 Tf 72 720 Td ({t}) Tj ET" if t else "").encode("latin-1")
        dt.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >>"
                   f" /Contents {5 + 2 * i} 0 R >>").encode())
        dt.append(b"<< /Length %d >>\nstream\n" % len(noi) + noi + b"\nendstream")
    ra, vt = bytearray(b"%PDF-1.4\n"), []
    for k, b in enumerate(dt, 1):
        vt.append(len(ra))
        ra += b"%d 0 obj\n" % k + b + b"\nendobj\n"
    x = len(ra)
    ra += b"xref\n0 %d\n0000000000 65535 f \n" % (len(dt) + 1)
    for v in vt:
        ra += b"%010d 00000 n \n" % v
    ra += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(dt) + 1, x)
    return bytes(ra)


# ---------------- PD16 ----------------
class KiemPD16(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        self.cwd = []

    def run_gia(self, lenh, **k):
        self.cwd.append((k.get("cwd"), sorted(os.listdir(k["cwd"]))))
        return ket_qua(lenh)

    def test_pd16_thu_muc_luot(self):
        ma = maso.tao()
        luot_dir = self.dl / "tam_luot" / ma
        tam = self.dl / "tam_luot"
        with mock.patch.object(congai.subprocess, "run", side_effect=self.run_gia):
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma)            # lượt trò chuyện
            congai.goi("x", chi_nguon_id=self.c1)                                 # Gọi thử
            congai.goi("x", loai_viec="dexuat")                                   # việc nền
            tok = congai._THUMUC_LUOT.set(luot_dir)
            try:
                congai._goi_claude(1, "x", None, cli="claude-ban-moi")            # kiểm bản CLI mới
            finally:
                congai._THUMUC_LUOT.reset(tok)
        self.assertEqual(Path(self.cwd[0][0]), luot_dir)
        self.assertTrue(luot_dir.is_dir())
        for cwd, ds in self.cwd[1:]:
            self.assertNotIn(tam, Path(cwd).parents, cwd)
            self.assertNotEqual(Path(cwd), luot_dir)
            self.assertEqual(ds, [])                                               # thư mục trống
            self.assertFalse(Path(cwd).exists())                                   # thư mục tạm đã dọn
        self.assertIsNone(congai._THUMUC_LUOT.get())

    def test_pd16_chay_dan_va_app_server(self):
        luot_dir = self.dl / "tam_luot" / maso.tao()
        lenh = [*PY, "-c", "import os; print(os.getcwd())"]
        tok = congai._THUMUC_LUOT.set(luot_dir)
        try:
            r = congai._chay_dan(lenh, dict(os.environ), None, 60, congai.Nghe(), lambda d: None)
        finally:
            congai._THUMUC_LUOT.reset(tok)
        self.assertEqual(Path(r.stdout.strip()).resolve(), luot_dir.resolve())
        r = congai._chay_dan(lenh, dict(os.environ), None, 60, congai.Nghe(), lambda d: None)
        self.assertNotIn((self.dl / "tam_luot").resolve(), Path(r.stdout.strip()).resolve().parents)
        cwd = []

        def popen(*a, **k):
            cwd.append(k.get("cwd"))
            raise OSError("không chạy CLI thật")
        with mock.patch.object(congai.subprocess, "Popen", side_effect=popen):
            tok = congai._THUMUC_LUOT.set(luot_dir)
            try:
                with self.assertRaises(congai._CanExec):
                    congai._chay_as(["as-gia"], {}, "c", None, congai.Nghe())
            finally:
                congai._THUMUC_LUOT.reset(tok)
            with self.assertRaises(RuntimeError):
                congai.kiem_app_server(1, "x", "codex-ban-moi")
        self.assertEqual(Path(cwd[0]), luot_dir)
        self.assertNotIn(self.dl / "tam_luot", Path(cwd[1]).parents)

    def test_pd16_mot_cho_quyet_dinh(self):
        ma = (Path(congai.__file__)).read_text(encoding="utf-8")
        self.assertEqual(ma.count("tempfile.TemporaryDirectory("), 1)              # chỉ trong `_cho_lam`
        self.assertEqual(ma.count("with _cho_lam("), 3)                            # `_chay`, `_chay_dan`, `_chay_as`


# ---------------- PD17 ----------------
class KiemPD17(NenDl):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.hethong.taikhoan import phien
        self.sql("Baomat", "UPDATE nguoidung SET trangthai = 'dung' WHERE id = ?", (self.ng,))
        self.c = TestClient(khoidong.app)
        self.c.cookies.set("igm360_phien", phien.tao(self.ng, "x", self.dl))
        self.la = TestClient(khoidong.app)

    def tai(self, than: bytes, ten: str | None, c=None, dau=True):
        h = {"X-IGM360": "1"} if dau else {}
        if ten is not None:
            h["x-ten-tep"] = quote(ten)
        return (c or self.c).post("/api/trochuyen/tep", content=than, headers=h)

    def test_pd17_tai_len(self):
        r = self.tai(b"", "../../Báo cáo tháng 11.txt")
        self.assertEqual(r.status_code, 200, r.text)
        kq = r.json()
        self.assertEqual(kq, {"ma_tep": hashlib.sha256(b"").hexdigest(), "ten": "Báo cáo tháng 11.txt", "co": 0})
        lon = os.urandom(5 * 1024 * 1024)
        r2 = self.tai(lon, "..\\anh ..\\x.bin")
        self.assertEqual(r2.status_code, 200, r2.text)
        self.assertEqual((r2.json()["ma_tep"], r2.json()["co"], r2.json()["ten"]), (hashlib.sha256(lon).hexdigest(), len(lon), "x.bin"))
        cho = self.dl / "tam_luot" / "_cho" / self.a18
        self.assertTrue((cho / kq["ma_tep"]).is_file())
        self.assertEqual((cho / r2.json()["ma_tep"]).read_bytes(), lon)
        for d, _c, ds in os.walk(self.dl / "tam_luot"):                            # 0 thoát khỏi thư mục chờ
            for t in ds:
                self.assertEqual(Path(d), cho, t)
        self.assertEqual(self.tai(b"x", "a.txt", dau=False).status_code, 403)       # thiếu đầu báo
        self.assertEqual(self.tai(b"x", "a.txt", c=self.la).status_code, 401)      # chưa đăng nhập
        self.assertEqual(self.tai(b"x", None).status_code, 400)                    # thiếu tên tệp
        f04 = self.sql("Nhatky", "SELECT congcu, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'tai_tep'")
        self.assertEqual(len(f04), 2)
        for cc, tt in f04:
            self.assertEqual(cc, "trochuyen")
            self.assertNotIn("Báo cáo", tt)
            self.assertNotIn("x.bin", tt)

    def test_pd17_gan_vao_luot(self):
        ma = self.tai("Nội dung tệp".encode("utf-8"), "Ghi chú.TXT").json()["ma_tep"]
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"noidung": "Xem tệp", "tep": [ma]}, headers={"X-IGM360": "1"})
            self.assertEqual(r.status_code, 200, r.text)
            r404 = self.c.post("/api/trochuyen", json={"noidung": "Lại", "tep": [ma]}, headers={"X-IGM360": "1"})
            self.assertEqual(r404.status_code, 400)                                # tệp đã chuyển vào lượt trước
            self.assertEqual(self.c.post("/api/trochuyen", json={"noidung": "x", "tep": ["../x"]},
                                         headers={"X-IGM360": "1"}).status_code, 400)
        k = goi.call_args.kwargs
        luot_dir = self.dl / "tam_luot" / k["ma_luot"]
        self.assertEqual((luot_dir / (ma + ".txt")).read_text(encoding="utf-8"), "Nội dung tệp")
        self.assertFalse((self.dl / "tam_luot" / "_cho" / self.a18 / ma).exists())
        self.assertIn("Ghi chú.TXT", k["tep"]["ds"])
        self.assertIn("Nội dung tệp", k["tep"]["chen"])
        tep = self.sql("Bot", "SELECT tep_json FROM tinnhan WHERE vai = 'nguoi' AND noidung = 'Xem tệp'")
        self.assertEqual(json.loads(tep[0][0]), [{"ma_tep": ma, "ten": "Ghi chú.TXT", "co": len("Nội dung tệp".encode("utf-8"))}])
        self.assertEqual(len(self.sql("Bot", "SELECT 1 FROM tinnhan WHERE noidung = 'Lại'")), 0)   # 0 tin khi thiếu tệp


# ---------------- PD18 ----------------
class KiemPD18(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def kiem_caidat(self, l, luot_dir):
        self.assertEqual(l.count("--settings"), 1)                                 # F10: 01 JSON
        tep = Path(co(l, "--settings"))                                            # PD75: đường tệp, không phải chữ JSON
        self.assertEqual(tep.parent, self.dl / "tam_luot" / "_loidan")
        cd = json.loads(tep.read_text(encoding="utf-8"))
        self.assertIs(cd["permissions"]["blockReadsOutsideWorkingDirectories"], True)
        cam = cd["permissions"]["deny"]
        for x in cam:
            self.assertFalse(x.rstrip("*").rstrip("/").endswith("tam_luot/" + Path(luot_dir).name), x)   # chính lượt
            self.assertFalse(x.rstrip("*").rstrip("/").endswith("tam_luot"), x)                         # cả tam_luot
        self.assertEqual(sum(1 for x in cam if x.endswith("tam_luot/_loidan/**)")), 1, cam)          # PD75
        self.assertEqual(sum(1 for x in cam if x.endswith("tam_luot/_cho/**)")), 1, cam)
        for p in self.dl.iterdir():
            if p.name != "tam_luot":
                self.assertEqual(sum(1 for x in cam if Path(p).name in x and x.startswith("Read(//")), 1, p.name)
        self.assertTrue(any(x.endswith("claude/**)") for x in cam), cam)          # thư mục đăng nhập
        self.assertIn("--strict-mcp-config", l)
        self.assertIn("Bash", co(l, "--disallowedTools").split(","))

    def test_pd18_co_claude(self):
        ma = maso.tao()
        luot_dir = self.dl / "tam_luot" / ma
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("tỷ giá MYR tuần này", loai_viec="trochuyen", ma_luot=ma)    # (a) câu cần tra web
            l = self.lenh[-1]
            self.assertEqual(co(l, "--tools"), "Read,Grep,Glob,WebSearch,WebFetch")
            self.assertEqual(co(l, "--allowedTools"), "Read,Grep,Glob,WebSearch,WebFetch")
            self.kiem_caidat(l, luot_dir)
            # (b) lượt trò chuyện không tra web (bộ lọc câu cần tra web là PD43 – P13): đúng "Read,Grep,Glob"
            a, b = congai._THUMUC_LUOT.set(luot_dir), congai._TRA_WEB.set(False)
            try:
                congai._goi_claude(1, "chào bạn", None)
            finally:
                congai._TRA_WEB.reset(b)
                congai._THUMUC_LUOT.reset(a)
            l = self.lenh[-1]
            self.assertEqual(co(l, "--tools"), "Read,Grep,Glob")
            self.assertNotIn("--max-turns", l)
            self.kiem_caidat(l, luot_dir)
            congai.goi("x", loai_viec="dexuat")                                    # lượt khác: không công cụ
            l = self.lenh[-1]
            self.assertEqual(co(l, "--tools"), "")
            # 0.11.0 T8-06 (M2 A, phiếu 23 R6-2, QĐ453 việc nền không chạy nhanh; kiemthu/AGENTS.md dòng 24 – đổi theo QĐ, CPO
            # T806-1-DUYET): lượt nền chỉ có đúng 01 cờ --settings tắt nhanh – không tệp cài đặt, không quyền công cụ nào khác
            self.assertEqual(co(l, "--settings"), '{"fastMode":false}')
            self.assertEqual(l.count("--settings"), 1)
            # câu gửi kèm danh sách tệp; Claude không nhận chữ chèn của Codex
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma, tep={"ds": "DS-TEP", "chen": "CHEN-CODEX"})
            self.assertTrue(self.vao[-1].endswith("Câu hỏi\n\nDS-TEP"), self.vao[-1])
            self.assertNotIn("CHEN-CODEX", self.vao[-1])
        self.assertIsNone(congai._TEP.get())

    def test_pd18_deny_tamluot(self):
        """PD75 (CDA phiếu 18 mục 11): lớp chặn thứ 02 – `_loidan/`, `_cho/`, mọi thư mục lượt khác (trừ chính lượt);
        JSON ghi ra tệp `_loidan/<mã lượt>.settings.json` 600, `--settings` nhận đường tệp (không vướng 131.072 byte)."""
        tl = self.dl / "tam_luot"
        ma = maso.tao()
        khac = [tl / "LUOTKHAC1", tl / "LUOTKHAC2"]
        for d in (*khac, tl / "_cho" / "0000001"):
            d.mkdir(parents=True)
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("chào bạn", loai_viec="trochuyen", ma_luot=ma)
        l = self.lenh[-1]
        self.kiem_caidat(l, tl / ma)
        tep = Path(co(l, "--settings"))
        self.assertEqual(tep.name, ma + ".settings.json")
        cam = json.loads(tep.read_text(encoding="utf-8"))["permissions"]["deny"]
        for d in khac:
            self.assertEqual(sum(1 for x in cam if x.endswith("tam_luot/" + d.name + "/**)")), 1, (d.name, cam))
        if os.name != "nt":
            self.assertEqual(tep.stat().st_mode & 0o777, 0o600)
            self.assertEqual(tep.parent.stat().st_mode & 0o777, 0o700)
        for i in range(3000):                                                      # nhiều lượt: JSON lớn, tham số nhỏ
            (tl / f"L{i:05d}{'x' * 40}").mkdir()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("chào bạn", loai_viec="trochuyen", ma_luot=ma)
        l = self.lenh[-1]
        self.assertLess(len(co(l, "--settings").encode("utf-8")), 300)
        tep = Path(co(l, "--settings"))
        self.assertGreater(tep.stat().st_size, 131072)
        self.assertEqual(len(json.loads(tep.read_text(encoding="utf-8"))["permissions"]["deny"]) >= 3002, True)


# ---------------- PD19 ----------------
class KiemPD19(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()

    def test_pd19_codex_chen(self):
        ma = maso.tao()
        luot_dir = loidan.tao_thumuc(self.dl / "tam_luot" / ma)
        bam = "a" * 64
        (luot_dir / (bam + ".txt")).write_text("b" * 100_001, encoding="utf-8")
        tep = trochuyen._chuan_bi_tep([{"ma_tep": bam, "ten": "Dài.txt", "co": 100_001, "tep": bam + ".txt"}], luot_dir)
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma, tep=tep)
        vao, l = self.vao[-1], self.lenh[-1]
        # QĐ725 (5) cách (6) (P13 T3-05): lượt không người nghe = Codex exec → GIỮ chèn 100.000 + F05-5 (QĐ460); app-server
        # đạt `congcu_as` không chèn tệp > 20.000 (câu N26 + igm360_doc_tep) – kiểm ở `test_p13_doc_tep`
        self.assertIn("b" * 100_000, vao)
        self.assertNotIn(docchu.CHU_DOCTEP["N23"], vao)                            # QĐ725: exec không có câu N26
        self.assertNotIn("b" * 100_001, vao)                                       # cắt đúng 100.000 ký tự
        self.assertIn(C["cat_codex"].format(ten="Dài.txt"), vao)                   # + câu báo cắt
        self.assertNotIn(C["ds_dau"], vao)                                         # Codex không nhận danh sách tự mở
        self.assertEqual(l[l.index("exec") + 1:l.index("exec") + 5], ["--disable", "shell_tool", "--disable", "view_image"])
        # tệp ngắn: không câu báo cắt
        (luot_dir / (bam + ".txt")).write_text("ngắn", encoding="utf-8")
        tep = trochuyen._chuan_bi_tep([{"ma_tep": bam, "ten": "Ngắn.txt", "co": 6, "tep": bam + ".txt"}], luot_dir)
        self.assertNotIn("100.000", tep["chen"])
        self.assertIn("ngắn", tep["chen"])


# ---------------- PD20 ----------------
class KiemPD20(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.d = Path(self.tam.name)

    def test_pd20_word(self):
        kq = docchu.boc(docx_mau(self.d / "a.docx", DOCX), "Hợp đồng.docx")
        self.assertEqual(kq["bao"], [])
        for x in ("Đoạn một\ttiếp", "Ô A1", "Ô B1", "Đoạn cuối"):
            self.assertIn(x, kq["chu"])
        xau = DOCX.replace("<w:document", '<!DOCTYPE x [<!ENTITY a "b">]><w:document', 1)
        self.assertEqual(docchu.boc(docx_mau(self.d / "b.docx", xau), "B.docx"),
                         {"chu": None, "bao": [C["khong_an_toan"].format(ten="B.docx")]})
        xa = DOCX.replace("<w:body>", "<w:body>" + "<!-- dệm -->" * 600 + '<!ENTITY x "y">', 1)   # ENTITY sau 4.096 byte
        self.assertEqual(docchu.boc(docx_mau(self.d / "c.docx", xa), "C.docx")["bao"], [C["khong_an_toan"].format(ten="C.docx")])
        with mock.patch.object(docchu, "WORD_XML_TOIDA", 100):                    # phần document.xml quá mức
            kq = docchu.boc(self.d / "a.docx", "A.docx")
        self.assertIsNone(kq["chu"])
        self.assertTrue(kq["bao"][0].startswith("A.docx quá lớn để đọc ("), kq)

    def test_pd20_excel(self):
        kq = docchu.boc(xlsx_mau(self.d / "a.xlsx", 3), "Sổ.xlsx")
        self.assertEqual(kq["bao"], [])
        self.assertIn("[Doanh thu]\nH1\tChữ chung\t1\nH2\t\t2\nH3\t\t3", kq["chu"])
        kq = docchu.boc(xlsx_mau(self.d / "b.xlsx", 5_001), "Lớn.xlsx")             # 5.001 hàng → cắt + báo
        self.assertEqual(kq["bao"], [C["cat_hang"].format(ten="Lớn.xlsx")])
        self.assertIn("\nH5000\t", kq["chu"])
        self.assertNotIn("H5001", kq["chu"])
        with mock.patch.object(docchu, "EXCEL_KYTU_TOIDA", 20):
            kq = docchu.boc(self.d / "a.xlsx", "Sổ.xlsx")
        self.assertLessEqual(len(kq["chu"]), 20)
        self.assertEqual(kq["bao"], [C["cat_kytu"].format(ten="Sổ.xlsx")])

    def test_pd20_pdf(self):
        p = self.d / "a.pdf"
        p.write_bytes(pdf_mau(["Trang co chu du dai de doc duoc", None]))
        kq = docchu.boc(p, "Báo giá.pdf")
        self.assertIn("Trang co chu du dai de doc duoc", kq["chu"])
        self.assertEqual(kq["bao"], [C["anh_quet"].format(ten="Báo giá.pdf", trang="2")])
        p.write_bytes(pdf_mau([f"Noi dung trang so {i} du dai" for i in range(1, 302)]))
        kq = docchu.boc(p, "Dày.pdf")                                              # 301 trang → 300 + báo
        self.assertEqual(kq["chu"].count("[Trang "), 300)
        self.assertNotIn("[Trang 301]", kq["chu"])
        self.assertEqual(kq["bao"], [C["cat_trang"].format(ten="Dày.pdf")])
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf_mau(["Bi mat du dai de doc duoc nhe"]))))
        w.encrypt("mk-thu", algorithm="RC4-128")
        b = io.BytesIO()
        w.write(b)
        p.write_bytes(b.getvalue())
        self.assertEqual(docchu.boc(p, "Khóa.pdf"), {"chu": None, "bao": [C["mat_khau"].format(ten="Khóa.pdf")]})
        p.write_bytes(b"khong phai pdf")
        self.assertEqual(docchu.boc(p, "Hỏng.pdf"), {"chu": None, "bao": [C["loi_doc"].format(ten="Hỏng.pdf")]})
        (self.d / "anh.png").write_bytes(b"\x89PNG")
        self.assertIsNone(docchu.boc(self.d / "anh.png"))
        self.assertIsNone(docchu.doc_chu_thuong(self.d / "anh.png", 10))

    def test_pd20_ban_chu_canh_tep_goc(self):
        bam = "c" * 64
        docx_mau(self.d / (bam + ".docx"), DOCX)
        tep = trochuyen._chuan_bi_tep([{"ma_tep": bam, "ten": "Hợp đồng.docx", "co": 1, "tep": bam + ".docx"}], self.d)
        self.assertIn("Đoạn cuối", (self.d / (bam + ".chu.txt")).read_text(encoding="utf-8"))
        self.assertIn(f"- Hợp đồng.docx: {bam}.docx (bản chữ: {bam}.chu.txt)", tep["ds"])
        self.assertIn("Đoạn cuối", tep["chen"])


# ---------------- PD21 ----------------
class KiemPD21(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.bay = time.time()

    def cu(self, p: Path, gio: float) -> Path:
        os.utime(p, (self.bay - gio * 3600, self.bay - gio * 3600))
        return p

    def test_pd21_don(self):
        tl = self.dl / "tam_luot"
        a, b = tl / "LUOTCU", tl / "LUOTMOI"
        for d in (a, b):
            (d / "_kynang").mkdir(parents=True)
            (d / "x.txt").write_text("x", encoding="utf-8")
            (d / "_kynang" / "k.md").write_text("k", encoding="utf-8")
        self.cu(a, 72 + 1 / 60)
        self.cu(b, 71)
        cho = tl / "_cho" / "0000001"
        cho.mkdir(parents=True)
        tep_cu, tep_moi = cho / ("d" * 64), cho / ("e" * 64)
        for t in (tep_cu, tep_moi):
            t.write_bytes(b"1")
        self.cu(tep_cu, 73)
        with mock.patch.object(Path, "unlink", side_effect=PermissionError(13, "đang bị giữ")):
            loidan.don_tam_luot(self.dl, self.bay)                                  # không ném lỗi (G03)
        self.assertTrue(a.exists())
        self.assertTrue(tep_cu.exists())
        self.cu(a, 72 + 1 / 60)
        self.assertEqual(loidan.don_tam_luot(self.dl, self.bay), 2)
        self.assertEqual((a.exists(), b.exists(), tep_cu.exists(), tep_moi.exists()), (False, True, False, True))
        self.assertTrue((tl / "_cho").is_dir())
        lich = (Path(congai.__file__).parents[1] / "giamsat" / "lich.py").read_text(encoding="utf-8")
        self.assertIn("await asyncio.to_thread(loidan.don_tam_luot)", lich)         # gọi từ lịch, không chặn vòng lịch

    def test_l03_giu_01_tep_lan_sau_xoa_not(self):
        """L03-0110 (QA lượt A P6): 01 tệp bị giữ, tệp khác xóa được → giờ sửa thư mục KHÔNG được đổi thành lúc dọn;
        lần dọn sau (không đặt lại giờ bằng tay) xóa nốt khi hết giữ. Cùng ca cho thư mục chờ gắn `_cho/<người>/`."""
        tl = self.dl / "tam_luot"
        luot = tl / "LUOTGIU"
        (luot / "_kynang").mkdir(parents=True)
        giu, khac, sau = luot / "giu.pdf", luot / "khac.txt", luot / "_kynang" / "k.md"
        for t in (giu, khac, sau):
            t.write_bytes(b"x")
        cho = tl / "_cho" / "0000002"
        cho.mkdir(parents=True)
        cho_giu, cho_khac = cho / ("f" * 64), cho / ("a" * 64)
        for t in (cho_giu, cho_khac):
            t.write_bytes(b"1")
        for p in (sau, luot / "_kynang", giu, khac, luot, cho_giu, cho_khac, cho):
            self.cu(p, 73)
        goc_unlink = Path.unlink

        def unlink_giu(p, *a, **kw):
            if p.name in (giu.name, cho_giu.name):
                raise PermissionError(13, "đang bị giữ")
            return goc_unlink(p, *a, **kw)

        with mock.patch.object(Path, "unlink", autospec=True, side_effect=unlink_giu):
            loidan.don_tam_luot(self.dl, self.bay)
        self.assertEqual((giu.exists(), khac.exists(), sau.exists()), (True, False, False))   # tệp khác đã xóa
        self.assertEqual((cho_giu.exists(), cho_khac.exists()), (True, False))
        self.assertLess(luot.lstat().st_mtime, self.bay - 72 * 3600)                    # giờ thư mục giữ như cũ
        self.assertLess(cho.lstat().st_mtime, self.bay - 72 * 3600)
        loidan.don_tam_luot(self.dl, self.bay + 60)                                     # lần sau, hết bị giữ
        self.assertEqual((luot.exists(), cho_giu.exists(), cho.exists()), (False, False, False))


# ---------------- PD71 (B01-HOI-CHOT) ----------------
@unittest.skipIf(os.name == "nt", "Windows là chỗ có thể sót thư mục (WinError 32) – chuẩn là máy GitHub Linux")
class KiemPD71(unittest.TestCase):
    def test_pd71_as_don_thumuc_tam(self):
        goc, ghi = tempfile.TemporaryDirectory, []

        class Boc(goc):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                ghi.append((self.name, k.get("ignore_cleanup_errors")))
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(congai.tempfile, "TemporaryDirectory", Boc):
                kq = congai._chay_as([*PY, str(DAY087 / "as_gia.py"), "thuong", str(Path(d) / "ghi.json")],
                                     dict(os.environ), "câu hỏi", "gpt-5", congai.Nghe())
        self.assertEqual(kq["chu"], ["Xin chào bạn", "Đoạn sau"])
        self.assertEqual(len(ghi), 1)
        self.assertIs(ghi[0][1], True)                                             # ignore_cleanup_errors=True
        self.assertFalse(os.path.exists(ghi[0][0]))                                # vẫn bị XÓA sau 01 lượt bình thường


if __name__ == "__main__":
    unittest.main()
