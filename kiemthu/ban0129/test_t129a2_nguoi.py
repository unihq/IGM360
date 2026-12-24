"""Bài kiểm 0.12.9 T129-A2 – lệnh của Cổng nạp gửi từ trang đang mở cho người khác thì máy chủ từ chối (QĐ905; điều kiện N1–N6).
Phiên đăng nhập thật, Drive giả, 0 mạng, 0 CLI; tên giả."""
import re
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from kiemthu.ban0128.test_t12803_giaodien import node
from kiemthu.ban0128.test_t12802_congnap import NenNap
from maychu.dulieu import ketnoi, maso, muigio, phienban, songuoi
from maychu.hethong import congnap
from maychu.hethong.taikhoan import phien

GOC = Path(__file__).resolve().parents[2]
APP = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
DAU = "X-IGM360-Nguoi"


class KiemKhacNguoi(NenNap):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        khoidong.app.dependency_overrides.clear()   # đi đường đăng nhập thật
        cn = ketnoi.mo("Baomat", self.dl)
        try:
            self.tk = phienban.them(cn, "nguoidung", {"ma": "chị_a", "ten": "Chị A", "hieuluc_tu": muigio.hom_nay(), "phienban": 1,
                                                      "nguoi_khai": "hethong", "vaitro": "chu", "nguoi_id": songuoi.tao("Chị A", "nhanvien", "hethong", self.dl)["id"]})
        finally:
            cn.close()
        self.c = TestClient(khoidong.app)
        self.c.cookies.set("igm360_phien", phien.tao(self.tk, "x", self.dl))

    def dau(self, nguoi="chị_a", **k):
        return {"X-IGM360": "1", **({} if nguoi is None else {DAU: quote(nguoi)}), **k}

    def f04(self):
        return self.sql("Nhatky", "SELECT congcu, thamso_tomtat, ketqua FROM nhatky_thaotac WHERE lenhcon = 'khac_nguoi'")

    def test_moi_lenh_ghi_cong_nap(self):
        """N2: lặp qua mọi đường ghi dưới tiền tố; thêm đường mới thì tự vào bài."""
        from maychu.web import api
        duong = sorted((m, r.path) for r in api.router.routes if (r.path + "/").startswith("/api/congnap/")
                       for m in r.methods if m not in ("GET", "HEAD"))
        self.assertGreaterEqual(len(duong), 2, duong)
        n = 0
        for m, d in duong:
            for ten in ("người_b", None, ""):
                with self.subTest(m + " " + d, ten=ten):
                    r = self.c.request(m, re.sub(r"\{[^}]+\}", maso.tao(), d), headers=self.dau(ten))
                    n += 1
                    self.assertEqual((r.status_code, r.json()), (409, {"detail": {"loi": "khac_nguoi"}}), r.text)
        self.assertEqual(len(self.f04()), n, "N6: mỗi lần chặn 01 dòng")
        self.assertEqual({x[2] for x in self.f04()}, {"bichan"})

    def test_duong_dung_ten_tien_to(self):
        """Đường mới tên đúng bằng tiền tố (không có gạch cuối) cũng bị chặn; so theo đường thật của máy chủ, không theo địa chỉ dựng từ Host."""
        from fastapi import HTTPException, Request
        from maychu.web import api
        def goi(duong):
            r = Request({"type": "http", "method": "POST", "path": duong, "query_string": b"", "headers": [(b"host", b"la/x?")], "scheme": "http", "server": ("a", 80)})
            try:
                api._dung_nguoi(r, {"ten_dangnhap": "chị_a", "nguoidung_id": self.tk})
            except HTTPException as e:
                return e.status_code
        self.assertEqual([goi(d) for d in ("/api/congnap", "/api/congnap/tep", "/api/congnapkhac", "/api/demso")], [409, 409, None, None])

    def test_tep_sai_nguoi_khong_doc_than(self):
        """N3: từ chối trước khi đọc thân: 0 tệp tạm, 0 dòng lô, 0 lần gọi Drive; nhật ký không ghi tên tệp, tên người."""
        with mock.patch.object(congnap, "tep_nhan", side_effect=AssertionError("đã mở tệp nhận")) as mo:
            r = self.c.post("/api/congnap/tep", content=b"so lieu gia", headers=self.dau("người_b", **{"x-ten-tep": quote("Bí mật.csv")}))
        self.assertEqual((r.status_code, mo.call_count, len(self.gia.goi)), (409, 0, 0))
        self.assertEqual(self.sql("Dulieu_Chinh", "SELECT count(*) FROM lonap")[0][0], 0)
        self.assertEqual([p for p in self.dl.rglob("*") if p.is_file() and b"so lieu gia" in p.read_bytes()], [])
        cc, tt, kq = self.f04()[0]
        self.assertEqual((len(self.f04()), kq), (1, "bichan"))
        for chu in ("Bí mật", "người_b", "ng%C6%B0"):
            self.assertNotIn(chu, f"{cc} {tt}")

    def test_dung_nguoi_va_vao_lai(self):
        """Đúng người thì nạp được; cùng người đăng nhập lại (phiên mới) thì trang cũ vẫn gửi được."""
        def nap(than):
            return self.c.post("/api/congnap/tep", content=than, headers=self.dau(**{"x-ten-tep": "a.csv"}))
        self.assertEqual(nap(b"a,b\n1,2").status_code, 200)
        self.c.cookies.clear()
        self.c.cookies.set("igm360_phien", phien.tao(self.tk, "y", self.dl))
        self.assertEqual(nap(b"a,b\n3,4").status_code, 200)
        congnap.cho_nen(30)
        self.assertEqual(self.f04(), [])

    def test_doc_va_cac_lenh_khac(self):
        """GET lệch → 409; GET thiếu đầu báo vẫn đọc được. Lệnh ngoài Cổng nạp giữ như bản trước (phần còn lại ở 0.12.10)."""
        self.assertEqual(self.c.get("/api/congnap/lo", headers=self.dau("người_b")).status_code, 409)
        self.assertEqual([self.c.get("/api/congnap/lo", headers=h).status_code for h in ({}, self.dau(None), self.dau())], [200] * 3)
        self.assertEqual([self.c.post("/api/phien/giahan", headers=self.dau(t)).status_code for t in (None, "người_b", "chị_a")], [200] * 3)

    def test_dau_bao_chi_de_so(self):
        """N1: người thực hiện lấy từ phiên, không lấy từ đầu báo; thiếu phiên vẫn 401, thiếu dấu trang vẫn 403."""
        r = self.c.get("/api/toi", headers=self.dau("người_b"))
        self.assertEqual((r.status_code, r.json()["ten_dangnhap"]), (200, "chị_a"))
        self.assertEqual(self.c.post("/api/congnap/tep", content=b"x", headers={DAU: quote("chị_a")}).status_code, 403)
        self.c.cookies.clear()
        self.assertEqual(self.c.post("/api/congnap/tep", content=b"x", headers=self.dau()).status_code, 401)
        self.assertEqual(self.f04(), [])


class KiemGiaoDien(unittest.TestCase):
    def test_moi_cho_gui_deu_kem(self):
        """N4: mọi chỗ gửi dấu của trang đều kèm người đang hiện (trừ 01 lần hỏi "đang là ai")."""
        dong = [d for d in APP.splitlines() if "'X-IGM360'" in d]
        self.assertGreaterEqual(len(dong), 12)
        thieu = [d.strip()[:90] for d in dong if f"'{DAU}'" not in d]
        self.assertEqual(len(thieu), 1, thieu)
        self.assertIn("fetch('/api/toi'", thieu[0])

    def chay(self, than):
        nguoi = re.search(r"const NGUOI = \{.*?\n(?=async function api\()", APP, re.S).group(0)
        api = "async function api(" + APP.split("async function api(", 1)[1].split("\n}", 1)[0] + "\n}\n"
        return node("""let lai = 0, tra = {}; const G = [], D = {nguoi: 'chị_a'}, S = {g: '02', dn: '', k: 'binhthuong'}, location = {reload: () => { lai++; }}, ve = () => {},
            cho = ms => new Promise(r => setTimeout(r, ms)), vaoPhanMem = async () => {};
            const fetch = async (u, o) => { G.push([u, o.headers['X-IGM360-Nguoi']]); return {ok: tra.status < 400, status: tra.status, json: async () => tra.than}; };\n"""
                    + nguoi + api + "(async () => { " + than + " })();")

    def test_gui_kem_nguoi_dang_hien(self):
        kq = self.chay("tra = {status: 200, than: {}}; await api('/congnap/lo'); D.nguoi = undefined; await api('/dangnhap', {}); console.log(JSON.stringify(G));")
        self.assertEqual(kq, [["/api/congnap/lo", quote("chị_a")], ["/api/dangnhap", ""]])

    def test_lech_nguoi_thi_tai_lai_khong_gui_lai(self):
        """N5: tải lại trang 01 lần, không tự gửi lại, không hiện câu lỗi; 409 khác vẫn báo lỗi như cũ."""
        kq = self.chay("""tra = {status: 409, than: {detail: {loi: 'khac_nguoi'}}}; let ra = 'chờ'; api('/congnap/lo/x/hoi_ai', {}).then(() => { ra = 'xong'; }, () => { ra = 'lỗi'; });
            await cho(30); console.log(JSON.stringify({ra, lai, khac: NGUOI.khac, gui: G.length}));""")
        self.assertEqual(kq, {"ra": "chờ", "lai": 1, "khac": True, "gui": 1})
        kq = self.chay("""tra = {status: 409, than: {detail: {loi: 'chua_noi_drive'}}}; let ra = ''; await api('/congnap/tep', {}).catch(e => { ra = e.ct.loi; });
            console.log(JSON.stringify({ra, lai}));""")
        self.assertEqual(kq, {"ra": "chua_noi_drive", "lai": 0})

    def test_hai_cho_gui_rieng_cua_cong_nap(self):
        """Tải tệp lên và tải bản gốc không đi qua api(): cũng nhận 409 khác người."""
        for dau in ("function cgnTaiLen(t) {", "async function cgnGoc(r, nut) {"):
            with self.subTest(dau):
                self.assertIn("nguoiLech(", APP.split(dau, 1)[1].split("\n}", 1)[0].split("\nfunction ", 1)[0])


if __name__ == "__main__":
    unittest.main()
