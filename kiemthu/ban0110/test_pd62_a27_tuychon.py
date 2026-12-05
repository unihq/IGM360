"""Bài kiểm 0.11.0 P17 T8-02 – A27 tùy chọn theo cuộc (PD62; QĐ449, QĐ453, QĐ457; CDA PTD-23 mục 46.2 + M1 A – CPO áp
Lịch sử 07:53; Tasklist_0110 CỤM ⑧ T8-02).

Hợp đồng 02 đầu (tên khóa, mã lỗi):
- POST /api/trochuyen/{ma}/tuychon vào {mohinh_id?: str|null, muc?: str|null, nhanh?: bool}; khóa vắng = giữ nguyên;
  null = bỏ chọn. Ra 200 {tuychon: {mohinh_id, muc, nhanh}} (đọc lại sau ghi).
- Lỗi: 400 {"ma": "mohinh_khong_hop_le"} (không phải mô hình đang bật) · 400 {"ma": "muc_khong_hop_le"} (ngoài mức Claude ∪
  Codex) · 400 {"ma": "khoa_khong_hop_le"} (khóa lạ, sai kiểu, thân không phải đối tượng) · 404 cuộc không có / người khác.
- Ghi H07: `mohinh_ghim` + `tuychon_ghim_json` khóa `muc_suynghi`, `nhanh` trong 01 giao dịch BEGIN IMMEDIATE, giữ khóa
  khác (`nen`). F04 `trochuyen` / `tra_loi_nhanh` 01 dòng khi `nhanh` đổi giá trị; đổi mô hình / mức: 0 dòng.
- GET /api/trochuyen/{ma} thêm `tuychon` (cùng dạng).
- M1 A: H07 là nguồn mô hình duy nhất – cuộc mới ghi `mohinh_ghim` lúc INSERT; cuộc đã có chạy theo H07, bỏ `mohinh_id` tin
  gửi (02 thẻ cùng cuộc → cùng mô hình).
- Trang: ghim theo cuộc lấy từ máy chủ (`D.tcGhim`); khóa cũ ở trình duyệt `KHO_GHIM` chuyển lên A27 khi mở cuộc, CHỈ xóa
  khi A27 trả 200; lỗi → giữ khóa, thử lại lần mở sau.
0 bảng / cột mới. CLI giả, 0 lượt AI thật, 0 ghi /dulieu thật.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13
from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, NODE
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

H = {"X-IGM360": "1"}
GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
OPUS, SONNET = "goi_claude|opus", "goi_claude|sonnet"


class NenA27(NenP13):
    def setUp(self):
        super().setUp()
        self.nid = self.nguon_claude(1)
        dm.danh_sach()
        co = set(self.g08(self.nid))
        for ma in ("opus", "sonnet"):
            if ma not in co:
                self.mh(self.nid, ma)
        self.mh_goi = []

    def khach(self, ng: str | None = "_"):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides.clear()
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
            "nguoidung_id": self.ng if ng == "_" else ng, "phien_id": "p1", "vaitro": "chu", "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def dat(self, ht: str, than, ng: str | None = "_"):
        return self.khach(ng).post(f"/api/trochuyen/{ht}/tuychon", json=than, headers=H)

    def h07(self, ht: str) -> tuple:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            mh, tc = cn.execute("SELECT mohinh_ghim, tuychon_ghim_json FROM hoithoai WHERE id = ?", (ht,)).fetchone()
        finally:
            cn.close()
        return mh, (json.loads(tc) if tc else None)

    def ghim_h07(self, ht: str, khoa: str | None) -> None:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE hoithoai SET mohinh_ghim = ? WHERE id = ?", (khoa, ht))
        finally:
            cn.close()

    def f04(self) -> list[tuple]:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'tra_loi_nhanh'"
                              " ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def goi_claude(self, taikhoan, cau, mohinh, cli=None):
        self.mh_goi.append(mohinh)
        return super().goi_claude(taikhoan, cau, mohinh, cli)


class KiemA27(NenA27):
    def test_ghi_ca_03_khoa_giu_nen(self):
        ht, _ = self.cuoc(2, tuychon={"nen": False, "khac": 1})
        r = self.dat(ht, {"mohinh_id": OPUS, "muc": "high", "nhanh": True})
        self.assertEqual((r.status_code, r.json()), (200, {"tuychon": {"mohinh_id": OPUS, "muc": "high", "nhanh": True}}))
        self.assertEqual(self.h07(ht), (OPUS, {"nen": False, "khac": 1, "muc_suynghi": "high", "nhanh": True}))
        self.assertEqual(trochuyen._muc_cuoc(ht, self.dl), "high")          # PD44 đọc đúng khóa đã hết TẠM

    def test_khoa_vang_giu_nguyen_null_bo_chon(self):
        ht, _ = self.cuoc(2)
        self.dat(ht, {"mohinh_id": OPUS, "muc": "max", "nhanh": True})
        r = self.dat(ht, {"nhanh": False})
        self.assertEqual(r.json(), {"tuychon": {"mohinh_id": OPUS, "muc": "max", "nhanh": False}})
        r = self.dat(ht, {"mohinh_id": None, "muc": None})
        self.assertEqual(r.json(), {"tuychon": {"mohinh_id": None, "muc": None, "nhanh": False}})
        self.assertEqual(self.h07(ht), (None, {"nhanh": False}))
        self.assertEqual(self.dat(ht, {}).json(), {"tuychon": {"mohinh_id": None, "muc": None, "nhanh": False}})

    def test_muc_codex_hop_le(self):
        ht, _ = self.cuoc(1)
        for m in congai.MUC_CODEX:
            with self.subTest(muc=m):
                self.assertEqual(self.dat(ht, {"muc": m}).json()["tuychon"]["muc"], m)

    def test_ghim_dang_cu_doi_sang_khoa(self):
        ht, _ = self.cuoc(1)
        cn = ketnoi.mo("Viecnen")
        try:
            mid = cn.execute("SELECT id FROM mohinh_ai WHERE nguon_ai_id = ? AND ma_mohinh = 'opus'", (self.nid,)).fetchone()[0]
        finally:
            cn.close()
        self.assertEqual(self.dat(ht, {"mohinh_id": mid}).json()["tuychon"]["mohinh_id"], OPUS)   # id G08 cũ (0.7.5)

    def test_loi_400_ma(self):
        ht, _ = self.cuoc(1, tuychon={"nen": False})
        ca = [({"mohinh_id": "goi_claude|khong_co"}, "mohinh_khong_hop_le"),
              ({"mohinh_id": "goi_chatgpt|gpt-mau"}, "mohinh_khong_hop_le"),      # nguồn chưa nối
              ({"mohinh_id": "goi_claude|"}, "mohinh_khong_hop_le"),
              ({"mohinh_id": 5}, "mohinh_khong_hop_le"),
              ({"muc": "sieu"}, "muc_khong_hop_le"),
              ({"muc": "none"}, "muc_khong_hop_le"),                             # QĐ441: "none" không dùng
              ({"muc": ["high"]}, "muc_khong_hop_le"),
              ({"nhanh": "co"}, "khoa_khong_hop_le"),
              ({"nhanh": 1}, "khoa_khong_hop_le"),
              ({"khac": 1}, "khoa_khong_hop_le"),
              ({"nen": True}, "khoa_khong_hop_le"),                              # công tắc tự tóm đi đường riêng
              ([], "khoa_khong_hop_le")]
        for than, ma in ca:
            with self.subTest(than=than):
                r = self.dat(ht, than)
                self.assertEqual((r.status_code, r.json().get("ma")), (400, ma))
                self.assertTrue(r.json().get("detail"))
        self.assertEqual(self.h07(ht), (None, {"nen": False}))                  # lỗi → 0 ghi
        r = self.khach().post(f"/api/trochuyen/{ht}/tuychon", content=b"khong-phai-json", headers=H)
        self.assertEqual((r.status_code, r.json().get("ma")), (400, "khoa_khong_hop_le"))

    def test_loi_mo_hinh_khong_ghi_khoa_khac(self):
        ht, _ = self.cuoc(1)
        r = self.dat(ht, {"mohinh_id": "goi_claude|khong_co", "nhanh": True})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.h07(ht), (None, None))                            # cả thân bị từ chối, không ghi nửa chừng

    def test_404_nguoi_khac_va_khong_co(self):
        ht, _ = self.cuoc(1)
        self.assertEqual(self.dat(ht, {"nhanh": True}, ng=maso.tao()).status_code, 404)
        self.assertEqual(self.dat(maso.tao(), {"nhanh": True}).status_code, 404)
        self.assertEqual(self.dat(ht, {"khac": 1}, ng=maso.tao()).status_code, 404)   # người ngoài: 404 trước khi xét thân
        self.assertEqual(self.h07(ht), (None, None))

    def test_f04_chi_khi_nhanh_doi(self):
        ht, _ = self.cuoc(1)
        self.dat(ht, {"mohinh_id": OPUS, "muc": "low"})
        self.assertEqual(self.f04(), [])
        self.dat(ht, {"nhanh": True})
        self.dat(ht, {"nhanh": True})
        self.dat(ht, {"nhanh": False})
        self.dat(ht, {"nhanh": False})
        f = self.f04()
        self.assertEqual([x[:2] for x in f], [("trochuyen", "tra_loi_nhanh")] * 2)
        self.assertTrue(f[0][2].startswith("bật") and f[1][2].startswith("tắt") and all(ht in x[2] for x in f))

    def test_xem_tra_tuychon(self):
        ht, _ = self.cuoc(1, tuychon={"nen": True, "muc_suynghi": "medium", "nhanh": True})
        self.ghim_h07(ht, SONNET)
        d = self.khach().get(f"/api/trochuyen/{ht}").json()
        self.assertEqual(d["tuychon"], {"mohinh_id": SONNET, "muc": "medium", "nhanh": True})
        ht2, _ = self.cuoc(1, tuychon={"nhanh": "co", "muc_suynghi": 3})        # giá trị hỏng → mặc định
        self.assertEqual(self.khach().get(f"/api/trochuyen/{ht2}").json()["tuychon"],
                         {"mohinh_id": None, "muc": None, "nhanh": False})

    def test_khoa_muc_het_tam(self):
        src = Path(trochuyen.__file__).read_text(encoding="utf-8")
        dong = next(x for x in src.splitlines() if x.startswith("KHOA_MUC = "))
        self.assertNotIn("TẠM", dong)
        self.assertEqual((trochuyen.KHOA_MUC, trochuyen.KHOA_NHANH), ("muc_suynghi", "nhanh"))


class KiemM1A(NenA27):
    """M1 A: H07 là nguồn mô hình duy nhất."""

    def test_cuoc_moi_ghi_ghim_luc_insert(self):
        with self.cli_gia():
            kq = trochuyen.gui(None, self.ng, "Câu hỏi đầu", mohinh_id=OPUS)
        self.assertEqual(self.h07(kq["hoithoai_id"])[0], OPUS)
        self.assertEqual(self.mh_goi, ["opus"])

    def test_cuoc_moi_khong_ghim(self):
        with self.cli_gia():
            kq = trochuyen.gui(None, self.ng, "Câu hỏi đầu")
        self.assertEqual(self.h07(kq["hoithoai_id"]), (None, None))              # cuộc mới: trả lời nhanh vắng = tắt

    def test_cuoc_cu_chay_theo_h07_bo_mohinh_tin(self):
        ht, _ = self.cuoc(1)
        self.ghim_h07(ht, OPUS)
        with self.cli_gia():
            trochuyen.gui(ht, self.ng, "Thẻ thứ nhất", mohinh_id=SONNET)       # thẻ cũ còn gửi ghim khác
            trochuyen.gui(ht, self.ng, "Thẻ thứ hai", mohinh_id=OPUS)
            trochuyen.gui(ht, self.ng, "Thẻ thứ ba")
        self.assertEqual(self.mh_goi, ["opus"] * 3)                              # 02 thẻ cùng cuộc → cùng mô hình
        self.assertEqual(self.h07(ht)[0], OPUS)                                  # tin gửi không ghi đè H07

    def test_cuoc_cu_chua_ghim_khong_theo_tin(self):
        ht, _ = self.cuoc(1)
        with self.cli_gia():
            trochuyen.gui(ht, self.ng, "Câu hỏi", mohinh_id=SONNET)
            ht_mh = self.mh_goi[:]
            self.dat(ht, {"mohinh_id": SONNET})
            trochuyen.gui(ht, self.ng, "Câu hỏi sau khi ghim")
        self.assertNotEqual(ht_mh, ["sonnet"])                                  # H07 trống → mặc định, không theo tin
        self.assertEqual(self.mh_goi[-1], "sonnet")                             # A27 ghi → lượt sau theo H07

    def test_api_gui_tin_cuoc_moi(self):
        with self.cli_gia():
            r = self.khach().post("/api/trochuyen", json={"noidung": "Câu đầu", "mohinh_id": SONNET}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.h07(r.json()["hoithoai_id"])[0], SONNET)


# ---------------- Trang: khối <GHIMMAY> (node, DOM giả) ----------------
def doc_js() -> str:
    return (GD / "app.js").read_text(encoding="utf-8")


def khoi_ghim(js: str) -> str:
    def lay(ten):
        i = js.index("const " + ten + " ")
        return js[i:js.index("\nconst ", i + 5)]
    a, b = js.index("// <GHIMMAY>"), js.index("// </GHIMMAY>")
    return "\n".join(lay(t) for t in ("KHO_GHIM", "docGhim", "luuGhim", "ghimId", "datGhim")) + "\n" + js[a:b]


def chay_trang(kich: str, tra=None, loi=None, kho: dict | None = None, d: dict | None = None) -> dict:
    """Chạy khối thật của app.js; `api` giả ghi lời gọi, trả `tra` (hoặc ném `loi`). In kết quả `kich` (biểu thức async)."""
    ma = ("const localStorage = {d: {'igm360.ghim_mohinh': " + json.dumps(json.dumps(kho or {})) + "},"
          " getItem(k) { return this.d[k] || null; }, setItem(k, v) { this.d[k] = v; }};\n"
          "const D = " + json.dumps(d or {"htId": "h1", "ghimMoi": None, "hong": {}}) + ";\n"
          "const GOI = [], BAO = []; let VE = 0;\n"
          "async function api(u, b) { GOI.push([u, b]); " + ("throw new Error(" + json.dumps(loi) + ");" if loi else
                                                              "return " + json.dumps(tra) + ";") + " }\n"
          "const bao = (t, k) => BAO.push([t, k]); const cau = s => s; function veNutMh() { VE++; }\n"
          + khoi_ghim(doc_js()) + "\n"
          "(async () => { const kq = await (" + kich + ");"
          " console.log(JSON.stringify({kq, goi: GOI, bao: BAO, kho: JSON.parse(localStorage.d['igm360.ghim_mohinh'] || '{}'),"
          " tc: D.tcGhim || null, moi: D.ghimMoi, id: ghimId()})); })().catch(e => { console.error(e.stack); process.exit(3); });\n")
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


TRA_OPUS = {"tuychon": {"mohinh_id": OPUS, "muc": None, "nhanh": False}}


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemTrangGhim(unittest.TestCase):
    def test_mo_cuoc_chuyen_khoa_cu_200_thi_xoa(self):
        o = chay_trang("ghimChuyen('h1', {mohinh_id: null, muc: null, nhanh: false})", tra=TRA_OPUS,
                       kho={"h1": OPUS, "h2": SONNET})
        self.assertEqual(o["goi"], [["/trochuyen/h1/tuychon", {"mohinh_id": OPUS}]])
        self.assertEqual((o["kho"], o["tc"], o["id"]), ({"h2": SONNET}, {"h1": OPUS}, OPUS))   # chỉ xóa khóa của cuộc này
        self.assertEqual(o["bao"], [])

    def test_mo_cuoc_a27_loi_giu_khoa(self):
        o = chay_trang("ghimChuyen('h1', {mohinh_id: null, muc: null, nhanh: false})", loi="Mất kết nối", kho={"h1": OPUS})
        self.assertEqual(len(o["goi"]), 1)
        self.assertEqual((o["kho"], o["tc"], o["id"]), ({"h1": OPUS}, {"h1": None}, None))   # trang theo máy chủ, khóa chờ lần sau
        self.assertEqual(o["bao"], [])                                                        # chuyển ngầm: không báo

    def test_mo_cuoc_khoa_trung_may_chu_xoa_khong_goi(self):
        o = chay_trang("ghimChuyen('h1', {mohinh_id: '" + OPUS + "'})", kho={"h1": OPUS})
        self.assertEqual((o["goi"], o["kho"], o["tc"]), ([], {}, {"h1": OPUS}))

    def test_n_t802_1_may_chu_da_ghim_khoa_cu_khac(self):
        """CDA N-T802-1: 02 trình duyệt – máy chủ đã ghim X (trình duyệt 1 vừa chọn), trình duyệt 2 còn khóa cũ Y →
        0 lần gọi A27, khóa cũ bị xóa, ghim vẫn là X (H07 là nguồn duy nhất, M1 A)."""
        o = chay_trang("ghimChuyen('h1', {mohinh_id: '" + SONNET + "'})", tra=TRA_OPUS, kho={"h1": OPUS, "h2": SONNET})
        self.assertEqual((o["goi"], o["kho"], o["tc"], o["id"]), ([], {"h2": SONNET}, {"h1": SONNET}, SONNET))

    def test_gui_cho_chuyen_khoa_xong(self):
        """CDA NÊN: đang chuyển khóa cũ → D.ghimCho[cuộc] giữ lời hứa (guiTin chờ), xong thì bỏ; ghim lúc đó = khóa đã chuyển."""
        o = chay_trang("(async () => { const p = ghimChuyen('h1', {mohinh_id: null}); const dang = !!(D.ghimCho && D.ghimCho.h1);"
                       " await D.ghimCho.h1; const id = ghimId(); await p; return [dang, id, 'h1' in D.ghimCho]; })()",
                       tra=TRA_OPUS, kho={"h1": OPUS})
        self.assertEqual(o["kq"], [True, OPUS, False])
        o = chay_trang("ghimChuyen('h1', {mohinh_id: null}).then(() => Object.keys(D.ghimCho))", loi="Mất kết nối",
                       kho={"h1": OPUS})
        self.assertEqual((o["kq"], o["kho"]), ([], {"h1": OPUS}))                       # lỗi cũng bỏ lời hứa (không kẹt gửi)
        gui = doc_js()
        gui = gui[gui.index("async function guiTin(chu) {"):]
        cho = gui.index("if (D.htId && D.ghimCho && D.ghimCho[D.htId]) await D.ghimCho[D.htId];")
        self.assertLess(cho, gui.index("gh = ghimKhoa()"))                                # chờ trước khi đọc khóa ghim

    def test_mo_cuoc_khong_khoa_cu(self):
        o = chay_trang("ghimChuyen('h1', {mohinh_id: '" + SONNET + "'})", kho={})
        self.assertEqual((o["goi"], o["tc"], o["id"]), ([], {"h1": SONNET}, SONNET))

    def test_chon_mo_hinh_200(self):
        o = chay_trang("datGhim('" + OPUS + "')", tra=TRA_OPUS, d={"htId": "h1", "ghimMoi": None, "hong": {}, "tcGhim": {"h1": None}})
        self.assertEqual((o["kq"], o["goi"]), (True, [["/trochuyen/h1/tuychon", {"mohinh_id": OPUS}]]))
        self.assertEqual((o["tc"], o["kho"], o["bao"]), ({"h1": OPUS}, {}, []))             # không ghi trình duyệt

    def test_chon_mo_hinh_loi_tra_lai(self):
        o = chay_trang("datGhim('" + OPUS + "')", loi="Mô hình không còn dùng được",
                       d={"htId": "h1", "ghimMoi": None, "hong": {}, "tcGhim": {"h1": SONNET}})
        self.assertEqual((o["kq"], o["tc"], o["id"]), (False, {"h1": SONNET}, SONNET))
        self.assertEqual(o["bao"], [["Mô hình không còn dùng được", "loi"]])

    def test_bo_ghim_gui_null(self):
        o = chay_trang("datGhim(null)", tra={"tuychon": {"mohinh_id": None, "muc": None, "nhanh": False}},
                       d={"htId": "h1", "ghimMoi": None, "hong": {}, "tcGhim": {"h1": OPUS}})
        self.assertEqual((o["kq"], o["goi"][0][1], o["tc"]), (True, {"mohinh_id": None}, {"h1": None}))

    def test_cuoc_moi_chua_goi_may_chu(self):
        o = chay_trang("datGhim('" + OPUS + "')", d={"htId": None, "ghimMoi": None, "hong": {}})
        self.assertEqual((o["kq"], o["goi"], o["moi"], o["id"]), (True, [], OPUS, OPUS))

    def test_chua_doc_may_chu_theo_khoa_cu(self):
        o = chay_trang("Promise.resolve(0)", kho={"h1": SONNET})                         # trang chưa có D.tcGhim (bài Y33)
        self.assertEqual(o["id"], SONNET)

    def test_noi_goi(self):
        js = doc_js()
        mo = js[js.index("async function moHt(id) {"):js.index("// <ONHAP>")]
        self.assertIn("if (typeof ghimChuyen === 'function') ghimChuyen(id, d.tuychon);", mo)
        k1 = js[js.index("  if (d.mhchon) {"):js.index("  if (d.mhmd) {")]
        k2 = js[js.index("  if (d.mhmd) {"):js.index("  if (d.doimd) {")]
        self.assertIn("const ok = await datGhim(x.m.khoa); if (!ok) return;", k1)
        self.assertIn("const ok = await datGhim(null); if (!ok) return;", k2)
        gui = js[js.index("async function guiTin(chu) {"):]
        self.assertIn("if (!ht0) { (D.tcGhim = D.tcGhim || {})[D.htId] = D.ghimMoi || null; D.ghimMoi = null; }", gui)
        self.assertNotIn("luuGhim(D.htId, D.ghimMoi)", gui)                              # cuộc mới: máy chủ ghi lúc INSERT
        self.assertIn("api('/trochuyen', {hoithoai_id: D.htId, noidung: nd, mohinh_id: gh})", gui)   # bài Y31 giữ


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemDuongThat(NenA27):
    """QĐ738 (1): hàm giao diện thật → máy chủ thật. (1) GET cuộc thật lấy `tuychon`; (2) chạy `ghimChuyen` của app.js với khóa
    cũ ở trình duyệt, ghi thân A27 trang gửi; (3) POST nguyên thân lên A27 thật → 200, H07 đổi; (4) đưa câu trả lời thật về
    trang → khóa cũ bị xóa, ghim trang = H07."""

    def test_chuyen_khoa_cu_duong_that(self):
        ht, _ = self.cuoc(1, tuychon={"nen": False})
        c = self.khach()
        tc = c.get(f"/api/trochuyen/{ht}", headers=H).json()["tuychon"]               # (1)
        self.assertEqual(tc, {"mohinh_id": None, "muc": None, "nhanh": False})
        o = chay_trang(f"ghimChuyen({json.dumps(ht)}, {json.dumps(tc)})", loi="chặn – chỉ ghi thân",
                       kho={ht: OPUS}, d={"htId": ht, "ghimMoi": None, "hong": {}})     # (2)
        (u, than), = o["goi"]
        self.assertEqual(o["kho"], {ht: OPUS})                                          # chưa có 200 → còn khóa
        r = c.post("/api" + u, json=than, headers=H)                                    # (3)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.h07(ht), (OPUS, {"nen": False}))
        o = chay_trang(f"ghimChuyen({json.dumps(ht)}, {json.dumps(tc)})", tra=r.json(),
                       kho={ht: OPUS}, d={"htId": ht, "ghimMoi": None, "hong": {}})     # (4)
        self.assertEqual((o["kho"], o["id"]), ({}, OPUS))
        self.assertEqual(c.get(f"/api/trochuyen/{ht}", headers=H).json()["tuychon"]["mohinh_id"], OPUS)


if __name__ == "__main__":
    unittest.main()
