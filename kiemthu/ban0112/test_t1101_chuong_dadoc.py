"""Bài kiểm 0.11.2 T11-01 – chuông: bấm 01 tin = đã đọc tin đó (QĐ794; QĐ165 "Đọc hết" giữ; PTD-06 xóa sau 30 ngày; CDA KT-QD794
09 điểm). Mã lấy từ mã nguồn bên thứ ba theo QĐ471, QĐ798 (notifications.js `docThu` / `moThu`, `/inbox/read` 01 tin).

Hợp đồng 02 đầu (QĐ738 (1)):
- POST /api/thongbao/doc {"id": "<mã ULID 26 ký tự của tin chuông>"} → 200 {"ok": true, "so_moi": <số tin mới còn lại>}.
  Lỗi {"detail", "ma"}: 400 sai_than (thân > 1 KB / không phải JSON / `id` không phải chuỗi 26 ký tự) · 404 khong_co (tin người
  đó không thấy: không có, đã đóng, sai định dạng khóa – không lộ tin có tồn tại). Mọi người đã đăng nhập. Ví dụ:
  api('/thongbao/doc', {id: x.id}).
- Ghi D05 `canhbao_doc` (0 bảng, 0 cột, 0 chỉ mục mới): INSERT OR IGNORE – gọi lại không thêm dòng; `nguoi_id` = F01 `nguoi_id`
  của phiên, phải có ở A18; tài khoản chưa nối A18 → 0 dòng ghi, vẫn 200.
- "Mới" = sau mốc "Đọc hết" (P01) VÀ chưa có dòng D05 của người đó; "Đọc hết" giữ nguyên.
- Lịch vòng giờ: xóa dòng D05 có `doc_luc` quá 30 ngày (PTD-06).
Mọi bài dùng thư mục dữ liệu tạm (không ghi /dulieu); giao diện chạy bằng node, 0 máy chủ.
"""
import json
import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso, muigio, phienban, songuoi
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao
from maychu.hethong.taikhoan import nguoidung
from kiemthu.ban0110 import test_p20_thutu_nguon as p20

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}


class NenDoc(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        mk = "Kiem" + "-" + "thu" + "-" + "9x7"   # ghép lúc chạy (luật kiemthu: không để chuỗi giống mật khẩu)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat",
                                                       "IGM360_ADMIN_USER": "chu_kiem", "IGM360_ADMIN_PASSWORD": mk}))
        muigio.xoa_dem()
        self.addCleanup(muigio.xoa_dem)
        khoitao.tao_het(self.dl)
        thongso.khoi_tao(self.dl)
        self.assertTrue(nguoidung.tao_quantri_tu_env(self.dl))
        self.chu = self.mot("SELECT id FROM nguoidung WHERE vaitro = 'chu'", tep="Baomat")[0]
        self.chu_a18 = self.mot("SELECT nguoi_id FROM nguoidung WHERE id = ?", (self.chu,), "Baomat")[0]
        b18 = songuoi.tao("Nhân viên B", "nhanvien", "hethong", self.dl)["id"]
        cn = ketnoi.mo("Baomat", self.dl)
        try:
            self.nv = phienban.them(cn, "nguoidung", {"ma": "nv_b", "ten": "nv_b", "hieuluc_tu": muigio.hom_nay(), "phienban": 1,
                                                      "nguoi_khai": "hethong", "vaitro": "nhanvien", "nguoi_id": b18})
            # tài khoản F01 trỏ tới mã không có ở A18 (máy cũ chưa nối sổ người): khóa ngoại D05 không được hỏng
            self.le = phienban.them(cn, "nguoidung", {"ma": "nv_le", "ten": "nv_le", "hieuluc_tu": muigio.hom_nay(), "phienban": 1,
                                                      "nguoi_khai": "hethong", "vaitro": "nhanvien", "nguoi_id": maso.tao()})
        finally:
            cn.close()
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            self.a = thongbao._mo(cn, "kiem_a:1", None)
            self.b = thongbao._mo(cn, "kiem_b:2", None)
            self.dong = thongbao._mo(cn, "kiem_c:3", None)
            cn.execute("UPDATE canhbao SET trangthai = 'dadong' WHERE id = ?", (self.dong,))
        finally:
            cn.close()

    def mot(self, sql, ts=(), tep="Dulieu_Chinh"):
        cn = ketnoi.mo(tep, self.dl)
        try:
            return cn.execute(sql, ts).fetchone()
        finally:
            cn.close()

    def d05(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return sorted(cn.execute("SELECT canhbao_id, nguoi_id FROM canhbao_doc").fetchall())
        finally:
            cn.close()

    def moi(self, ng):
        return {x["id"]: x["moi"] for x in thongbao.danh_sach(ng, self.dl)["ds"]}


class KiemMayChu(NenDoc):
    def test_doc_1_tin_ghi_d05_goi_lai_khong_them(self):   # CDA (2), (3)
        kq = thongbao.doc_1(self.a, self.chu, self.dl)
        self.assertEqual(kq, {"ok": True, "so_moi": 1})
        self.assertEqual(self.d05(), [(self.a, self.chu_a18)])
        self.assertEqual(thongbao.doc_1(self.a, self.chu, self.dl), {"ok": True, "so_moi": 1})
        self.assertEqual(self.d05(), [(self.a, self.chu_a18)])
        luc = self.mot("SELECT doc_luc, length(id) FROM canhbao_doc")
        self.assertEqual(luc[1], 26)
        self.assertTrue(luc[0].endswith("+07:00"))

    def test_moi_theo_nguoi(self):   # CDA (5): mới = sau mốc VÀ chưa có dòng D05 của người đó
        self.assertEqual(self.moi(self.chu), {self.a: True, self.b: True})
        thongbao.doc_1(self.a, self.chu, self.dl)
        self.assertEqual(self.moi(self.chu), {self.a: False, self.b: True})
        self.assertEqual(thongbao.danh_sach(self.chu, self.dl)["so_moi"], 1)
        self.assertEqual(self.moi(self.nv), {self.a: True, self.b: True})   # người khác vẫn thấy tin đó là mới
        self.assertEqual(self.moi(None), {self.a: True, self.b: True})      # lịch, hệ thống: không theo người

    def test_tin_khong_thay_404(self):   # CDA (4): không có / đã đóng / mã lạ → None (API 404), 0 dòng ghi
        for ma in (self.dong, maso.tao(), "x" * 26):
            with self.subTest(ma=ma):
                self.assertIsNone(thongbao.doc_1(ma, self.chu, self.dl))
        self.assertEqual(self.d05(), [])

    def test_tin_ngoai_loc_quyen_404(self):   # CDA (4): tin `loc_quyen` bỏ khỏi danh sách của người đó → 404
        with mock.patch.object(thongbao, "loc_quyen", lambda ng, ds: [d for d in ds if d["id"] != self.a] if ng == self.nv else ds):
            self.assertIsNone(thongbao.doc_1(self.a, self.nv, self.dl))
            self.assertIsNotNone(thongbao.doc_1(self.a, self.chu, self.dl))
        self.assertEqual(self.d05(), [(self.a, self.chu_a18)])

    def test_chua_noi_a18_khong_loi(self):   # CDA (3): F01 nguoi_id không có ở A18 → 0 dòng, khóa ngoại không hỏng
        self.assertEqual(thongbao.doc_1(self.a, self.le, self.dl), {"ok": True, "so_moi": 2})
        self.assertEqual(self.d05(), [])

    def test_doc_het_giu_moc_p01(self):   # CDA (6): "Đọc hết" giữ mốc P01, không ghi D05
        thongbao.doc_1(self.a, self.chu, self.dl)
        thongso.dat_moc_doc(self.chu, self.dl)
        self.assertEqual(self.moi(self.nv), {self.a: False, self.b: False})
        self.assertEqual(self.d05(), [(self.a, self.chu_a18)])
        self.assertIsNotNone(thongso.doc_moc(self.dl)[0])

    def test_don_doc_30_ngay(self):   # CDA (7), PTD-06
        thongbao.doc_1(self.a, self.chu, self.dl)
        thongbao.doc_1(self.b, self.chu, self.dl)
        bay = muigio.bay()
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            cn.execute("UPDATE canhbao_doc SET doc_luc = ? WHERE canhbao_id = ?", (muigio.gio_luu(bay - timedelta(days=31)), self.a))
            cn.execute("UPDATE canhbao_doc SET doc_luc = ? WHERE canhbao_id = ?", (muigio.gio_luu(bay - timedelta(days=29)), self.b))
        finally:
            cn.close()
        self.assertEqual(thongbao.NGAY_GIU_DOC, 30)
        self.assertEqual(thongbao.don_doc(thumuc=self.dl), 1)
        self.assertEqual(self.d05(), [(self.b, self.chu_a18)])
        self.assertEqual(self.moi(self.chu), {self.a: True, self.b: False})   # quá 30 ngày: tin còn mở thì lại là mới

    def test_lich_goi_don_doc_vong_gio(self):   # CDA (7): lịch vòng giờ, lỗi không dừng lịch (giamsat/AGENTS.md mục 3)
        src = (GOC / "maychu/hethong/giamsat/lich.py").read_text(encoding="utf-8")
        i, j = src.index("if moc != gio_do_cuoi:"), src.index("gio_do_cuoi = moc")
        khoi = src[i:j]
        k = khoi.index("thongbao.don_doc")
        self.assertIn("try:", khoi[khoi.rindex("\n", 0, k) - 200:k])
        self.assertIn('log.exception("xóa dấu đã đọc tin chuông quá 30 ngày lỗi")', khoi[k:])

    def test_khong_doi_luoc_do(self):   # CDA (1): 0 bảng, 0 cột, 0 chỉ mục mới
        sql = (GOC / "maychu/dulieu/luocdo/Dulieu_Chinh.sql").read_text(encoding="utf-8")
        self.assertEqual(sql.count("canhbao_doc"), 1)
        self.assertNotIn("INDEX", sql[sql.index("CREATE TABLE IF NOT EXISTS canhbao_doc"):][:400])


class KiemApi(NenDoc):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.app, self.api = khoidong.app, api
        self.addCleanup(self.app.dependency_overrides.clear)
        self.c = TestClient(self.app)

    def vao(self, ng, vt="chu"):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": ng, "vaitro": vt}

    def test_chua_dang_nhap_401(self):
        r = self.c.post("/api/thongbao/doc", json={"id": self.a}, headers=H)
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.d05(), [])

    def test_200_va_so_chuong(self):   # đường thật: POST → D05 → /demso hạ số
        self.vao(self.chu)
        self.assertEqual(self.c.get("/api/demso").json()["so_moi"], 2)
        r = self.c.post("/api/thongbao/doc", json={"id": self.a}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True, "so_moi": 1}))
        d = self.c.get("/api/demso").json()
        self.assertEqual(d["so_moi"], 1)
        self.assertEqual({x["id"]: x["moi"] for x in d["thongbao"]}, {self.a: False, self.b: True})
        self.vao(self.nv, "nhanvien")   # mọi người đã đăng nhập; người khác vẫn 02 tin mới
        self.assertEqual(self.c.get("/api/demso").json()["so_moi"], 2)
        self.assertEqual(self.c.post("/api/thongbao/doc", json={"id": self.b}, headers=H).json(), {"ok": True, "so_moi": 1})

    def test_than_sai_400(self):
        self.vao(self.chu)
        for than in (b"khong-json", json.dumps({"id": 5}).encode(), json.dumps({"id": "ngan"}).encode(), json.dumps([self.a]).encode(),
                     json.dumps({"id": self.a, "x": "y" * 1100}).encode(), b""):
            with self.subTest(than=than[:20]):
                r = self.c.post("/api/thongbao/doc", content=than, headers={**H, "Content-Type": "application/json"})
                self.assertEqual((r.status_code, r.json()["ma"]), (400, "sai_than"))
        self.assertEqual(self.d05(), [])

    def test_khong_thay_404(self):   # không lộ tin có tồn tại: tin đã đóng và mã không có cùng 01 câu trả
        self.vao(self.chu)
        kq = [self.c.post("/api/thongbao/doc", json={"id": ma}, headers=H) for ma in (self.dong, maso.tao())]
        self.assertEqual([(r.status_code, r.json()) for r in kq], [(404, {"detail": "khong_co", "ma": "khong_co"})] * 2)
        self.assertEqual(self.d05(), [])


def khoi_app():
    js = p20.doc("app.js")
    i = js.index("// T11-01 ")
    return js, js[i:js.index("\n}\n", i) + 3]


@unittest.skipUnless(p20.CO_NODE, "chưa có node")
class KiemGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js, ham = khoi_app()
        cls.js = js
        nen = """
const D = {tbCuoi: {thongbao: [{id: 'A', moi: true, muc: 'do', tat: false}, {id: 'B', moi: true, muc: 'vang', tat: false},
  {id: 'C', moi: false, muc: 'do', tat: false}, {id: 'T', moi: true, muc: 'vang', tat: true}], so_moi: 2}, tbSoMoi: 2, tbCoDo: true};
const VE = [], API = []; let API_LOI = null, API_TRA = {ok: true, so_moi: 1};
const veBa = () => VE.push([D.tbSoMoi, D.tbCoDo]);
const api = (d, t) => { API.push([d, t]); return API_LOI ? Promise.reject(new Error(API_LOI)) : Promise.resolve(API_TRA); };
"""
        kich = """
(async () => {
const a = {};
tbDoc('A'); a.ngay = [D.tbCuoi.thongbao[0].moi, D.tbSoMoi, D.tbCoDo, VE.length, API.slice()];   // trước khi lời hứa trả
await new Promise(r => setTimeout(r, 0)); a.sau = [D.tbSoMoi, VE.length];
tbDoc('A'); tbDoc('C'); tbDoc('X'); tbDoc(undefined); a.lap = API.length;   // đã đọc / không có / không mã: 0 lời gọi
API_LOI = 'mat'; tbDoc('B'); await new Promise(r => setTimeout(r, 0)); a.loi = [D.tbCuoi.thongbao[1].moi, D.tbSoMoi, API.length];
console.log(JSON.stringify(a)); })().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""
        cls.a = p20.chay_tho(nen + ham + kich)

    def test_danh_dau_ngay_roi_moi_goi(self):   # notifications.js 212–214: đánh dấu trước, gửi máy chủ không chờ
        self.assertEqual(self.a["ngay"], [False, 1, False, 1, [["/thongbao/doc", {"id": "A"}]]])
        self.assertEqual(self.a["sau"], [1, 2])   # số máy chủ trả vẽ lại chuông

    def test_khong_goi_lap(self):
        self.assertEqual(self.a["lap"], 1)

    def test_loi_mang_bo_qua(self):   # notifications.js 184–191: lỗi mạng không báo lỗi người dùng
        self.assertEqual(self.a["loi"], [False, 0, 2])

    def test_dong_tin_mang_ma_tin(self):
        js = self.js
        self.assertIn("(x.cuoc_xoa ? ' data-cuocxoa' : '') + ' data-tbid=\"' + esc(x.id) + '\">' + thanTb(x) + '</button>';", js)
        self.assertIn("'<div class=\"tha-muc tb-dong tb718-chidoc'", js)   # dòng chỉ đọc QĐ718 giữ, không phải nút

    def test_bam_tin_danh_dau_truoc_chuyen_man(self):
        js = self.js
        self.assertIn("else if (d.di === '08' && ('cuoc' in d || 'cuocxoa' in d)) { tbDoc(d.tbid); dongTha(); await moCuocTb(d.cuoc); }", js)
        self.assertIn("else if (d.di) { tbDoc(d.tbid); dongTha();", js)
        i = js.index("else if (d.di && D.anToan && d.di !== 'capnhat')")   # chế độ an toàn chặn mở → không đánh dấu
        self.assertLess(i, js.index("tbDoc(d.tbid); dongTha(); await moCuocTb"))

    def test_ghi_nguon(self):   # QĐ471: ghi nguồn, giữ MIT
        so = (GOC / "tailieu/Songuongoc.md").read_text(encoding="utf-8")
        self.assertIn("T11-01", so)
        self.assertIn("notifications.js", so)
        self.assertIn("86e93eb5", so)


if __name__ == "__main__":
    unittest.main()
