"""Bài kiểm 0.11.0 cụm ⑩ T10-10a – giọng đọc câu trả lời, phần máy chủ (QĐ447, QĐ451, QĐ694 G01; Bando 16s bảng 8 điều 1–8;
CPO 06/12/2026 07:25 (1), (2); CPO 07/12/2026 POST theo bảng 8 điều 2, HOI-T1010a-QUYEN (b) chỉ Chủ đổi giọng).

Hợp đồng 02 đầu (QĐ738 (1)):
- POST /api/giong/doc thân JSON {"chu": chuỗi, "giong"?: "hoaimy" | "namminh"} → 200 `audio/mpeg`, `Cache-Control: no-store`;
  lỗi {"detail": {"ma"}}: 400 thieu_chu | qua_dai | sai_giong | qua_lon · 429 qua_nhieu · 502 edge_loi · 401 chưa đăng nhập.
- GET /api/giong → {"giong", "ds"} · POST /api/giong {"giong"} → {"giong", "doi"}; 403 {"ma": "chi_chu"} (kiểm trước khi đọc thân) · 400 sai_giong | qua_lon.
Thư viện edge_tts thay bằng gói giả trong sys.modules – 0 lần gọi mạng.
"""
import asyncio
import contextlib
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso
from maychu.hethong import capnhat
from maychu.hethong.caidat import thongso
from maychu.hethong.giong import doc as gd

H = {"X-IGM360": "1"}
GOC = Path(__file__).resolve().parents[2]
MP3 = b"ID3\x04gia-mp3-" + bytes(range(40))


def edge_gia(goi, khuc=(MP3[:10], MP3[10:]), loi=None, treo=False):
    """Gói edge_tts giả: ghi lại (chữ, giọng, tốc độ, hạn), phát các khúc âm thanh xen khúc chữ mốc như thư viện thật."""
    m = types.ModuleType("edge_tts")

    class Communicate:
        def __init__(self, text, voice="x", *, rate="+0%", connect_timeout=10, receive_timeout=60, **_k):
            goi.append({"chu": text, "giong": voice, "toc": rate, "noi": connect_timeout, "nhan": receive_timeout})

        async def stream(self):
            if loi:
                raise loi
            if treo:
                await asyncio.sleep(30)
            yield {"type": "SentenceBoundary", "offset": 0, "text": "mốc"}
            for k in khuc:
                yield {"type": "audio", "data": k}

    m.Communicate = Communicate
    return m


@contextlib.contextmanager
def thay_edge(m):
    """Chỉ thay khóa sys.modules["edge_tts"] (None = thiếu thư viện) rồi trả lại đúng khóa đó. Không dùng mock.patch.dict cho
    sys.modules: khi trả lại nó dựng lại cả bảng, xóa các mô-đun nạp trong ca (khoidong, api) → ca sau lẫn 02 bản api."""
    co, cu = "edge_tts" in sys.modules, sys.modules.get("edge_tts")
    sys.modules["edge_tts"] = m
    try:
        yield m
    finally:
        if co:
            sys.modules["edge_tts"] = cu
        else:
            sys.modules.pop("edge_tts", None)


class NenGiong(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        self.ng = maso.tao()
        gd._DEM.clear()
        self.addCleanup(gd._DEM.clear)
        self.goi = []
        self.gia(edge_gia(self.goi))

    def gia(self, m):
        self.enterContext(thay_edge(m))

    def api(self, vaitro="chu", dang_nhap=True):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides.pop(api.can_dang_nhap, None)   # bảng giả dùng chung cả ứng dụng: mỗi lần gọi đặt lại
        if dang_nhap:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
                "nguoidung_id": self.ng, "phien_id": "p1", "het_luc": "2026-12-29T10:00:00+07:00", "vaitro": vaitro}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def doc(self, than, vaitro="chu"):
        b = than if isinstance(than, bytes) else json.dumps(than, ensure_ascii=False).encode("utf-8")
        return self.api(vaitro).post("/api/giong/doc", content=b, headers={**H, "Content-Type": "application/json"})

    def loi(self, r, ma, ma_http=400):
        self.assertEqual(r.status_code, ma_http, r.text)
        self.assertEqual(r.json()["detail"], {"ma": ma})

    def goi_theo_khuc(self, duong, so_khuc=1024, co=1024):
        """Gọi thẳng ứng dụng ASGI, thân gửi từng khúc (TestClient đọc hết thân rồi mới gửi 01 lần) → (mã, thân trả,
        số khúc máy chủ đã đọc). Thân mặc định 1 MB = 1.024 khúc × 1 KB."""
        from maychu import khoidong
        self.api()   # đặt giả đăng nhập Chủ
        da, ra = [0], {"than": b""}

        async def nhan():
            if da[0] >= so_khuc:
                return {"type": "http.disconnect"}
            da[0] += 1
            return {"type": "http.request", "body": b"a" * co, "more_body": da[0] < so_khuc}

        async def gui(m):
            if m["type"] == "http.response.start":
                ra["ma"] = m["status"]
            elif m["type"] == "http.response.body":
                ra["than"] += m.get("body", b"")

        pham_vi = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
                   "path": duong, "raw_path": duong.encode(), "query_string": b"", "root_path": "",
                   "headers": [(b"host", b"testserver"), (b"content-type", b"application/json"), (b"x-igm360", b"1")],
                   "client": ("testclient", 50000), "server": ("testserver", 80)}
        asyncio.run(khoidong.app(pham_vi, nhan, gui))
        return ra.get("ma"), json.loads(ra["than"] or b"null"), da[0]

    def f04(self):
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, lenhcon, thamso_tomtat FROM nhatky_thaotac ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def dong_p01(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return [r[0] for r in cn.execute("SELECT giatri FROM thongso WHERE ten = 'giong_doc' ORDER BY rowid")]
        finally:
            cn.close()


class KiemDoc(NenGiong):
    def test_doc_tra_mp3(self):   # bảng 8 điều 1, 8; CPO 07:25 (2): trả đủ mp3 01 lần, không lưu, không để trình duyệt giữ
        r = self.doc({"chu": "Doanh thu **hôm nay** tăng `12%`."})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.content, MP3)
        self.assertEqual(r.headers["content-type"], "audio/mpeg")
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(r.headers["x-content-type-options"], "nosniff")
        self.assertEqual(self.goi, [{"chu": "Doanh thu hôm nay tăng 12%.", "giong": "vi-VN-HoaiMyNeural", "toc": "+5%", "noi": 10, "nhan": 20}])
        self.assertIn("default-src 'self'; script-src 'self';", r.headers["content-security-policy"])   # CSP giữ nguyên (điều 1)
        self.assertNotIn("media-src", r.headers["content-security-policy"])
        self.assertNotIn("blob:", r.headers["content-security-policy"])

    def test_chon_giong(self):   # QĐ447 Hoài My, Nam Minh; giọng gửi kèm > giọng đang dùng P01 > mặc định
        self.assertEqual(self.doc({"chu": "a b", "giong": "namminh"}).status_code, 200)
        self.assertEqual(self.api().post("/api/giong", json={"giong": "namminh"}, headers=H).status_code, 200)
        self.assertEqual(self.doc({"chu": "a b"}).status_code, 200)
        self.assertEqual(self.doc({"chu": "a b", "giong": "hoaimy"}).status_code, 200)
        self.assertEqual([g["giong"] for g in self.goi], ["vi-VN-NamMinhNeural", "vi-VN-NamMinhNeural", "vi-VN-HoaiMyNeural"])

    def test_moi_nguoi_dang_nhap_nghe_duoc(self):   # CPO HOI-T1010a-QUYEN: nghe đọc mở cho mọi vai trò; chưa đăng nhập 401
        for vt in ("chu", "nhanvien", "quanly"):
            self.assertEqual(self.doc({"chu": "Xin chào"}, vaitro=vt).status_code, 200, vt)
        c = self.api(dang_nhap=False)
        self.assertEqual(c.post("/api/giong/doc", json={"chu": "x"}, headers=H).status_code, 401)
        self.assertEqual(c.post("/api/giong/doc", json={"chu": "x"}).status_code, 403)   # thiếu dấu trang IGM360
        self.assertEqual(c.get("/api/giong/doc").status_code, 405)                        # không có đường GET nhận chữ (điều 2)
        self.assertEqual(len(self.goi), 3)

    def test_loi_dau_vao(self):   # điều 3, 4: trần sau làm sạch; mã lỗi ở "ma"; 0 lần gọi Edge
        self.loi(self.doc({"chu": ""}), "thieu_chu")
        self.loi(self.doc({"chu": "```\nprint(1)\n```"}), "thieu_chu")
        self.loi(self.doc({"chu": "https://example.com/x **  ** ---"}), "thieu_chu")
        self.loi(self.doc({"chu": 5}), "thieu_chu")
        self.loi(self.doc({"text": "x"}), "thieu_chu")
        self.loi(self.doc(["x"]), "thieu_chu")
        self.loi(self.doc(b"khong phai json"), "thieu_chu")
        self.loi(self.doc(b"\xff\xfe"), "thieu_chu")
        self.loi(self.doc(b""), "thieu_chu")
        self.loi(self.doc({"chu": "a" * 601}), "qua_dai")
        self.loi(self.doc({"chu": "😀" * 600 + "a"}), "qua_dai")   # đếm ký tự, không đếm đơn vị UTF-16
        self.loi(self.doc({"chu": "x", "giong": "en-US-EmmaMultilingualNeural"}), "sai_giong")
        self.loi(self.doc({"chu": "x", "giong": ["hoaimy"]}), "sai_giong")
        self.loi(self.doc(b'{"chu": "' + b"a" * (gd.TOIDA_THAN + 10) + b'"}'), "qua_lon")
        self.assertEqual(self.goi, [])
        self.assertEqual(self.doc({"chu": "a" * 600}).status_code, 200)
        self.assertEqual(self.doc({"chu": "```\n" + "x" * 3000 + "\n```\nCâu đọc " + "b" * 590}).status_code, 200)   # trần tính sau làm sạch
        self.assertEqual(len(self.goi), 2)

    def test_than_lon_dung_doc_som(self):   # CDA 117 D14, CPO 07/12 01:4x: thân 1 MB gửi theo khúc → 400 khi chưa đọc hết
        ma, than, da = self.goi_theo_khuc("/api/giong/doc")
        self.assertEqual((ma, than), (400, {"detail": {"ma": "qua_lon"}}))
        self.assertLessEqual(da, gd.TOIDA_THAN // 1024 + 1)   # dừng ngay khi vượt 8 KB, không giữ cả 1 MB trong bộ nhớ
        self.assertEqual(self.goi, [])
        ma, than, da = self.goi_theo_khuc("/api/giong")   # đổi giọng: trần 1 KB
        self.assertEqual((ma, than), (400, {"detail": {"ma": "qua_lon"}}))
        self.assertLessEqual(da, 2)
        self.assertEqual(self.dong_p01(), [])

    def test_qua_nhieu(self):   # điều 3: 60 lần / phút / người; người khác không bị chặn
        for _ in range(gd.TOIDA_LAN_PHUT):
            self.assertEqual(self.doc({"chu": "x"}).status_code, 200)
        self.loi(self.doc({"chu": "x"}), "qua_nhieu", 429)
        self.assertEqual(len(self.goi), gd.TOIDA_LAN_PHUT)
        self.ng = maso.tao()
        self.assertEqual(self.doc({"chu": "x"}).status_code, 200)

    def test_cho_doc_cua_so_60_giay(self):
        for i in range(60):
            self.assertTrue(gd.cho_doc("a", 1000 + i * 0.5))
        self.assertFalse(gd.cho_doc("a", 1059.9))
        self.assertFalse(gd.cho_doc("a", 1059.99))   # lần bị từ chối không tính thêm
        self.assertTrue(gd.cho_doc("a", 1060.0))     # lần đầu (1000) đã ra khỏi cửa sổ 60 giây
        self.assertFalse(gd.cho_doc("a", 1060.2))
        self.assertTrue(gd.cho_doc("b", 1060.2))

    def test_edge_loi_lui_giong(self):   # điều 5: mọi lỗi → 502 edge_loi (giao diện lùi giọng trình duyệt)
        ca = [("loi mang", edge_gia([], loi=OSError("mạng"))), ("khong am", edge_gia([], khuc=())), ("khuc rong", edge_gia([], khuc=(b"",))),
              ("qua tran", edge_gia([], khuc=(b"x" * (gd.TOIDA_AM + 1),))), ("thieu thu vien", None)]
        for ten, m in ca:
            with self.subTest(ten), thay_edge(m):
                self.loi(self.doc({"chu": "Xin chào"}), "edge_loi", 502)
        with thay_edge(edge_gia([], treo=True)), mock.patch.object(gd, "GIAY_CHO", 0.2):
            self.loi(self.doc({"chu": "Xin chào"}), "edge_loi", 502)

    def test_khong_ghi_chu_khong_luu(self):   # điều 6, 8: nhật ký chỉ số đo; 0 dòng F04; 0 tệp mới
        bimat = "Doanh thu SKU bí mật của Khách A"
        truoc = sorted(p.relative_to(self.dl).as_posix() for p in self.dl.rglob("*") if p.is_file())
        f04 = self.f04()
        with self.assertLogs(gd.__name__, "INFO") as nk:
            self.assertEqual(self.doc({"chu": bimat}).status_code, 200)
            with thay_edge(edge_gia([], loi=RuntimeError(bimat))):
                self.loi(self.doc({"chu": bimat}), "edge_loi", 502)
        chu_nk = "\n".join(nk.output)
        self.assertNotIn("SKU", chu_nk)
        self.assertNotIn("Khách", chu_nk)
        self.assertRegex(chu_nk, r"giong_doc ky_tu=\d+ giay=[\d.]+ byte=\d+")
        self.assertIn("loai=RuntimeError", chu_nk)
        self.assertEqual(self.f04(), f04)
        sau = sorted(p.relative_to(self.dl).as_posix() for p in self.dl.rglob("*") if p.is_file())
        self.assertEqual([x for x in sau if x not in truoc and not re.search(r"\.db-(wal|shm|journal)$", x)], [])

    def test_lam_sach(self):   # điều 4: bỏ khối mã, ảnh, thẻ, đường dẫn web, dấu định dạng; giữ chữ (cách đọc của mã gốc)
        ca = {
            "## Kết quả\n\n- **Đơn** mới: 12\n- *Hoàn*: 2": "Kết quả. Đơn mới: 12, Hoàn: 2",
            "Xem [báo cáo](https://example.com/a?b=1) và ![ảnh](a.png) nhé": "Xem báo cáo và nhé",
            "Mở https://example.org/don/123?t=abc hoặc www.example.net/x ngay": "Mở hoặc ngay",
            "Lệnh `git pull` rồi:\n```bash\nrm -rf /\n```\nxong": "Lệnh git pull rồi:, xong",
            "| Cột A | Cột B |\n|---|---|\n| 1 | 2 |": "Cột A, Cột B, 1, 2",
            "Giá 10 – 20 — 30": "Giá 10, 20, 30",
            "<script>alert(1)</script>Chào": "alert(1) Chào",
            "a\x00b\x07c": "a b c",
            "> Trích dẫn\n1. Một\n2) Hai": "Trích dẫn, Một, Hai",
            "2 * 3 = 6": "2 * 3 = 6",
        }
        for vao, ra in ca.items():
            with self.subTest(vao=vao):
                self.assertEqual(gd.lam_sach(vao), ra)
        self.assertEqual(gd.lam_sach("```\nchỉ mã\n```"), "")
        self.assertEqual(gd.lam_sach("**  ** ,."), "")


class KiemCaiDat(NenGiong):
    def test_p01_rieng(self):   # giọng là P01 riêng: không hiện ở ngăn Thông số, đường sửa chung không đổi được
        self.assertIn("giong_doc", thongso.AN_O_THONGSO)
        self.assertIn("giong_doc", thongso.CHI_DUONG_RIENG)
        self.assertIsNone(thongso.THEO_TEN["giong_doc"][5])
        self.assertIn("loi", thongso.dat("giong_doc", "namminh", "2030-01-01", nguoi=self.ng, thumuc=self.dl))
        self.assertNotIn("giong_doc", str(self.api().get("/api/thongso").json()))
        self.assertEqual(self.dong_p01(), [])
        self.assertEqual(gd.GIONG, {"hoaimy": "vi-VN-HoaiMyNeural", "namminh": "vi-VN-NamMinhNeural"})

    def test_doc_mac_dinh_va_gia_tri_la(self):   # chưa có dòng / giá trị lạ → Hoài My (bản vẽ G01)
        self.assertEqual(self.api("nhanvien").get("/api/giong").json(), {"giong": "hoaimy", "ds": ["hoaimy", "namminh"]})
        thongso.dat_giong_doc("en-US-Emma", self.ng, self.dl)
        self.assertEqual(gd.dang_dung(self.dl), "hoaimy")
        self.assertEqual(self.api(dang_nhap=False).get("/api/giong").status_code, 401)

    def test_doi_giong_chi_chu(self):   # CPO HOI-T1010a-QUYEN (b): 403 cho mọi vai trò khác Chủ, P01 không đổi
        c = self.api   # gọi lại mỗi lần: vai trò giả đặt chung cho cả ứng dụng
        for vt in ("nhanvien", "quanly", "", None):
            r = self.api(vt).post("/api/giong", json={"giong": "namminh"}, headers=H)
            self.assertEqual(r.status_code, 403, (vt, r.text))
            self.assertEqual(r.json()["detail"], {"ma": "chi_chu"})
        self.assertEqual(self.dong_p01(), [])
        self.assertEqual(self.api(dang_nhap=False).post("/api/giong", json={"giong": "namminh"}).status_code, 403)   # thiếu dấu trang IGM360
        self.loi(c().post("/api/giong", json={"giong": "vi-VN-HoaiMyNeural"}, headers=H), "sai_giong")
        for than in ({"giong": 1}, [], {"khac": "namminh"}):
            self.loi(c().post("/api/giong", json=than, headers=H), "sai_giong")
        self.loi(c().post("/api/giong", content=b"{khong", headers=H), "sai_giong")
        self.loi(c().post("/api/giong", content=b"{" + b" " * 1100 + b"}", headers=H), "qua_lon")
        for than in (b"{khong", b"x" * 5000):   # CDA T10-10a: kiểm Chủ trước khi đọc thân → 403, không 400 / 422
            r = self.api("nhanvien").post("/api/giong", content=than, headers=H)
            self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}))
        self.assertEqual(self.dong_p01(), [])
        self.assertEqual(c().post("/api/giong", json={"giong": "namminh"}, headers=H).json(), {"giong": "namminh", "doi": True})
        self.assertEqual(c().post("/api/giong", json={"giong": "namminh"}, headers=H).json(), {"giong": "namminh", "doi": False})
        self.assertEqual(c().get("/api/giong").json()["giong"], "namminh")
        self.assertEqual(self.dong_p01(), ["namminh"])
        self.assertEqual([x for x in self.f04() if x[0] == "giong"], [("giong", "doi_giong_doc", "đổi giọng đọc: namminh")])
        with self.assertRaises(ValueError):
            gd.dat("hoaimy", "khong-phai-ma", self.dl)   # aibam.kiem


class KiemNguon(unittest.TestCase):
    def test_thu_vien_trong_01_ham_va_ghi_nguon(self):   # QĐ451 điều kiện CDA; QĐ721 ghi nguồn; chữ cấm (AGENTS.md gốc kho)
        m = (GOC / "maychu/hethong/giong/doc.py").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^( *)import edge_tts\b", m, re.M), ["    "])
        i = m.index("import edge_tts")
        self.assertEqual(m.rfind("\nasync def ", 0, i), m.index("\nasync def _goi_edge("))
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792 server/main.py `_tts_edge_stream`", m)
        self.assertIn("MIT –\ntailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md", m)
        self.assertNotRegex(m.lower(), "ja" + "vis|uni" + "mate")
        self.assertNotIn("open(", m)
        self.assertNotIn("write", m)
        so = (GOC / "tailieu/Songuongoc.md").read_text(encoding="utf-8")
        d = [x for x in so.splitlines() if "T10-10a" in x]
        self.assertEqual(len(d), 1)
        self.assertEqual(len(d[0].strip().strip("|").split("|")), 8)
        self.assertIn("maychu/hethong/giong/doc.py", d[0])
        gp = (GOC / "tailieu/Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertIn("| edge-tts (thư viện Python, `requirements.txt`) | 7.4.2 (PyPI) | LGPLv3", gp)   # QĐ796: 7.3.1 → 7.4.2
        self.assertNotIn("riseup", gp)   # kho công khai không ghi email
        k = (GOC / "maychu/khoidong.py").read_text(encoding="utf-8")
        self.assertIn("\"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; \"\n"
                      "                                                  \"img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'\")",
                      k.replace("\r\n", "\n"))


if __name__ == "__main__":
    unittest.main()
