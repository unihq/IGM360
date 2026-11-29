"""Bài kiểm 0.11.0 P7 – PD22 (QĐ637): 01 hàm quyền `duoc_phep(p, 'man', '27', thaotac)` cho mọi đường màn 27 (A10–A15);
GĐ 1 đúng khi `vaitro == 'chu'`. Kèm khuôn đầu ra A10–A15 (bảng ĐƯỜNG API phiếu dựng PD-0110). A16–A18 thuộc P12.
"""
import ast
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p7 import CO_GIT, NenP7, tep_kynang
from maychu.hethong.mohinh import quytac
from maychu.hethong.taikhoan import quyen

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}
# A10–A15: (phương thức, đường, thân)
DUONG = (("get", "/api/kynang", None), ("get", "/api/kynang/phan-tich-thu", None),
         ("get", "/api/kynang/phan-tich-thu/tep", None), ("post", "/api/kynang/tai_len", "tep"),
         ("post", "/api/kynang/phan-tich-thu/ngung", None), ("post", "/api/kynang/phan-tich-thu/tra_ve", {"ban": 1}))


class KiemPD22(NenP7):
    def goi(self, c, phuong, duong, than):
        if than == "tep":
            return c.post(duong, content=tep_kynang().encode("utf-8"), headers=H)
        if phuong == "post":
            return c.post(duong, json=than, headers=H)
        return c.get(duong)

    def test_pd22_ham_quyen(self):
        chu, nv = {"vaitro": "chu"}, {"vaitro": "nhanvien"}
        for tt in ("xem", "xuat", "sua"):
            self.assertTrue(quyen.duoc_phep(chu, "man", "27", tt))
            self.assertFalse(quyen.duoc_phep(nv, "man", "27", tt))
        self.assertFalse(quyen.duoc_phep(chu, "man", "27", "xoa"))      # thao tác lạ
        self.assertFalse(quyen.duoc_phep(None, "man", "27", "xem"))

    def test_pd22_quyen(self):
        c = self.khach("nhanvien")
        for phuong, duong, than in DUONG:
            r = self.goi(c, phuong, duong, than)
            self.assertEqual(r.status_code, 403, duong)
        self.assertEqual(self.goi(c, *DUONG[3]).json()["detail"], "Chỉ tài khoản Chủ tải tệp lên, đổi bản")   # QĐ641 (19)
        self.assertEqual(self.g13("phan-tich-thu"), [])                                          # không ghi gì
        c = self.khach("chu")
        r = self.goi(c, *DUONG[3])
        self.assertEqual((r.status_code, r.json()["ban"]), (200, 1))
        self.assertEqual(c.get("/api/kynang").status_code, 200)
        self.assertEqual(c.get("/api/kynang/phan-tich-thu").status_code, 200)
        r = c.get("/api/kynang/phan-tich-thu/tep")
        self.assertEqual((r.status_code, r.headers["content-disposition"]), (200, 'attachment; filename="phan-tich-thu.md"'))
        self.assertEqual(r.content.decode("utf-8"), tep_kynang())

    def test_pd22_ma_nguon_chi_mot_ham(self):
        """Dò mã: mọi đường `/kynang…` gọi `_kn_quyen` (→ `quyen.duoc_phep`); 0 chỗ so `vaitro` trong các đường này."""
        nguon = (GOC / "maychu/web/api.py").read_text(encoding="utf-8")
        cay = ast.parse(nguon)
        dem = 0
        for n in cay.body:
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            duong = [d.args[0].value for d in n.decorator_list if isinstance(d, ast.Call) and d.args
                     and isinstance(d.args[0], ast.Constant) and str(d.args[0].value).startswith("/kynang")]
            if not duong:
                continue
            dem += 1
            than = ast.get_source_segment(nguon, n)
            self.assertNotIn("vaitro", than, duong)
            self.assertIn("_kn_quyen(p, ", than, duong)
        self.assertEqual(dem, 11)   # A10–A15 + 0.11.0 P12 A43–A47 (đường đề xuất sửa – PD39–PD41, cũng gọi `_kn_quyen`)
        ham = next(n for n in cay.body if isinstance(n, ast.FunctionDef) and n.name == "_kn_quyen")
        self.assertIn('quyen.duoc_phep(p, "man", "27", thaotac)', ast.get_source_segment(nguon, ham))


class KiemDuongA10A15(NenP7):
    def test_a13_422_khuon_loi(self):
        c = self.khach("chu")
        r = c.post("/api/kynang/tai_len", content="---\nkieu: skill\nma: a\n---\nthân".encode(), headers=H)
        self.assertEqual(r.status_code, 422)
        # 0.11.0 P12 PD39 (QĐ644 (1) "mỗi dòng lỗi kèm gợi ý cách sửa"): `cach_sua` hết để trống (P7 ghi None) – chữ TẠM P12-CHU
        self.assertEqual(r.json()["detail"]["loi"], [{"dong": 2, "ma_loi": "kieu_la", "cach_sua": quytac.CHU_SUA_TAM["kieu_la"],
                                            "chu": 'Dòng 2 · Loại tệp (kieu) "skill" không nhận – chỉ nhận kynang, quytac_chung, phuluc, quytac_hoc'}])
        r = c.post("/api/kynang/tai_len", content=b"\xff\xfe", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["loi"][0]["ma_loi"]), (422, "khong_doc_duoc"))

    def test_a10_a15_khuon_dau_ra(self):
        c = self.khach("chu")
        self.assertEqual(c.post("/api/kynang/tai_len", content=tep_kynang().encode(), headers=H).json()["ban"], 1)
        r = c.post("/api/kynang/tai_len", content=tep_kynang().encode(), headers=H).json()   # QĐ641 (17)
        self.assertEqual((r["khong_doi"], r["ban"]), (True, 1))
        c.post("/api/kynang/tai_len", content=tep_kynang(than="# B2\n").encode(), headers=H)
        ds = c.get("/api/kynang").json()
        self.assertEqual(set(ds), {"quytac", "kynang", "muc_canhbao"})
        self.assertEqual((ds["kynang"][0]["ma"], ds["kynang"][0]["ban"], ds["muc_canhbao"]), ("phan-tich-thu", 2, 8000))
        ct = c.get("/api/kynang/phan-tich-thu").json()
        for k in ("ten", "mota", "khinao", "so_lan_dung", "lan_gannhat", "cac_ban", "trangthai", "ngung_luc"):
            self.assertIn(k, ct)
        self.assertEqual([(x["ban"], x["dang_dung"]) for x in ct["cac_ban"]], [(1, False), (2, True)])
        self.assertEqual(set(ct["cac_ban"][0]), {"ban", "luc", "dang_dung"})                   # khớp giao diện (app.js)
        self.assertEqual(c.post("/api/kynang/phan-tich-thu/tra_ve", json={"ban": 1}, headers=H).json(), {"ban_moi": 3})
        self.assertEqual(c.post("/api/kynang/phan-tich-thu/tra_ve", json={"ban": 3}, headers=H).status_code, 409)
        self.assertEqual(c.post("/api/kynang/phan-tich-thu/tra_ve", json={"ban": 7}, headers=H).status_code, 404)
        self.assertEqual(c.post("/api/kynang/phan-tich-thu/ngung", json={"ngung": True}, headers=H).json(),
                         {"trangthai": "ngung"})
        self.assertEqual(c.post("/api/kynang/phan-tich-thu/ngung", json={"ngung": False}, headers=H).json(),
                         {"trangthai": "dung"})
        self.assertEqual(c.get("/api/kynang/khong-co").status_code, 404)
        self.assertEqual(c.get("/api/kynang/khong-co/tep").status_code, 404)
        self.assertEqual(c.post("/api/kynang/khong-co/ngung", headers=H).status_code, 404)
        if CO_GIT:   # lõi không có Ngừng → 409
            from kiemthu.ban0110.khung_p7 import tep_loi
            c.post("/api/kynang/tai_len", content=tep_loi().encode(), headers=H)
            self.assertEqual(c.post("/api/kynang/QT-THU-01/ngung", headers=H).status_code, 409)


if __name__ == "__main__":
    unittest.main()
