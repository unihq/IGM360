"""Bài kiểm 0.11.2 T11-05 – nhớ chỗ linh vật nổi theo người khi đổi máy (QĐ799 "A. Làm cả 02 việc"; CDA KT-LV-MAYCHU phương án D,
KT-QD799). Mã lấy cách làm từ mã nguồn bên thứ ba theo QĐ471, QĐ798 (pet.js ghiServer, nạp sau khi vẽ).

Hợp đồng 02 đầu (QĐ738 (1)):
- GET /api/linhvat/vitri → 200 {"vitri": {"ben": "trai" | "phai", "y": <số 0,06–0,94>} | null}. Ví dụ: api('/linhvat/vitri').
- POST /api/linhvat/vitri {"ben": "trai" | "phai", "y": <số 0,06–0,94>} → 200 {"ok": true, "vitri": {"ben", "y"}}.
  Lỗi {"detail", "ma"}: 400 sai_than (thân > 1 KB / không phải JSON / ben lạ / y không phải số, NaN, ngoài khoảng – 0 ghi)
  · 404 khong_co (tài khoản chưa nối sổ người A18). Ví dụ: api('/linhvat/vitri', {ben, y}) – gọi khi thả, không gọi lúc kéo.
- Người lấy theo phiên (F01 → A18), không theo thân. Ghi đầu tệp hoso/<mã A18>.md: lv_ben, lv_y (0 bảng, 0 cột); mọi lần ghi
  hồ sơ (xưng hô, chỗ linh vật) giữ khóa khác + phần tự do; khóa riêng từng người, tệp tạm tên riêng; `hoso.doc` không trả 02
  khóa này (lời dặn AI chỉ đọc `hoso.doc`).
Mọi bài dùng thư mục dữ liệu tạm (không ghi /dulieu); giao diện chạy bằng node, 0 máy chủ.
"""
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from maychu.dulieu import hoso
from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import DOM, KHOI_A, KHOI_B, khoi
from kiemthu.ban0112.test_t1101_chuong_dadoc import NenDoc

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}


class KiemHoSo(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.ma = "01KIEMTHUNGUOI0000000000AA"
        self.p = hoso.duong_hoso(self.ma, self.dl)

    def test_kiem_khuon(self):
        self.assertEqual(hoso.kiem_vitri_lv("trai", 0.25), {"ben": "trai", "y": 0.25})
        self.assertEqual(hoso.kiem_vitri_lv("phai", 0.123456), {"ben": "phai", "y": 0.1235})
        self.assertEqual(hoso.kiem_vitri_lv("phai", 0.06), {"ben": "phai", "y": 0.06})
        for ben, y in (("giua", .5), ("TRAI", .5), (None, .5), (["trai"], .5), ("trai", "0.5"), ("trai", True), ("trai", None),
                       ("trai", float("nan")), ("trai", float("inf")), ("trai", 0.05), ("trai", 0.95), ("phai", -1)):
            with self.subTest(ben=ben, y=y):
                self.assertIsNone(hoso.kiem_vitri_lv(ben, y))
                with self.assertRaises(ValueError):
                    hoso.ghi_vitri_lv(self.ma, ben, y, self.dl)
        self.assertFalse(self.p.exists())   # sai khuôn: 0 ghi

    def test_giu_khoa_nhau_ca_02_chieu(self):
        hoso.ghi_xungho(self.ma, "anh", "em", self.dl)
        self.p.write_text(self.p.read_text(encoding="utf-8") + "Ghi chú tự do của người dùng.\n", encoding="utf-8")
        hoso.ghi_vitri_lv(self.ma, "trai", 0.3, self.dl)   # chiều 1: ghi chỗ giữ xưng hô + tự do
        d = hoso.doc(self.ma, self.dl)
        self.assertEqual((d["goi"], d["xung"], d["tudo"]), ("anh", "em", "Ghi chú tự do của người dùng.\n"))
        self.assertEqual(hoso.vitri_lv(self.ma, self.dl), {"ben": "trai", "y": 0.3})
        hoso.ghi_xungho(self.ma, "chị", "tôi", self.dl)    # chiều 2: ghi xưng hô giữ chỗ + tự do
        self.assertEqual(hoso.vitri_lv(self.ma, self.dl), {"ben": "trai", "y": 0.3})
        d = hoso.doc(self.ma, self.dl)
        self.assertEqual((d["goi"], d["xung"], d["tudo"]), ("chị", "tôi", "Ghi chú tự do của người dùng.\n"))
        chu = self.p.read_text(encoding="utf-8")
        self.assertTrue(chu.startswith("---\ngoi: chị\nxung: tôi\nluc: "), chu)   # goi, xung, luc đứng đầu như cũ
        self.assertIn("\nlv_ben: trai\nlv_y: 0.3\n---\n", chu)
        self.assertEqual(sorted(d), ["goi", "luc", "tudo", "xung"])   # không gửi AI: doc không trả lv_*
        self.assertNotIn("lv_", d["tudo"])

    def test_chua_co_va_tep_hong(self):
        self.assertIsNone(hoso.vitri_lv(self.ma, self.dl))
        self.p.parent.mkdir(parents=True, exist_ok=True)
        for chu in ("---\nlv_ben: giua\nlv_y: 0.3\n---\n", "---\nlv_ben: trai\nlv_y: abc\n---\n", "---\nlv_ben: trai\n---\n",
                    "---\nlv_ben: trai\nlv_y: 0.99\n---\n", "không có đầu tệp"):
            with self.subTest(chu=chu):
                self.p.write_text(chu, encoding="utf-8")
                self.assertIsNone(hoso.vitri_lv(self.ma, self.dl))

    def test_ghi_dong_thoi_khong_mat_khoa(self):   # CDA KT-QD799: khóa theo người + tệp tạm riêng
        hoso.ghi_xungho(self.ma, "anh", "em", self.dl)
        loi = []

        def xh():
            try:
                for i in range(40):
                    hoso.ghi_xungho(self.ma, ("anh", "chị")[i % 2], "em", self.dl)
            except Exception as e:  # noqa: BLE001
                loi.append(e)

        def vt():
            try:
                for i in range(40):
                    hoso.ghi_vitri_lv(self.ma, ("trai", "phai")[i % 2], 0.1 + i / 100, self.dl)
            except Exception as e:  # noqa: BLE001
                loi.append(e)

        ds = [threading.Thread(target=f) for f in (xh, vt, xh, vt)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(60)
        self.assertEqual(loi, [])
        self.assertEqual(hoso.vitri_lv(self.ma, self.dl), {"ben": "phai", "y": 0.49})
        self.assertEqual(hoso.doc(self.ma, self.dl)["goi"], "chị")
        self.assertEqual([x.name for x in self.p.parent.iterdir()], [self.p.name])   # 0 tệp tạm còn sót

    def test_tep_tam_ten_rieng(self):
        nguon = (GOC / "maychu/dulieu/hoso.py").read_text(encoding="utf-8")
        self.assertIn('tam = goc / f".{duong.name}.{os.getpid()}.{secrets.token_hex(6)}.tam"', nguon)
        self.assertEqual(nguon.count("_ghi_nguyen_tu(duong,"), 1)   # chỉ _sua_dau ghi – đều trong khóa
        self.assertEqual(nguon.count("with _khoa(duong):"), 2)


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

    def tep(self, ma):
        return hoso.duong_hoso(ma, self.dl)

    def test_chua_dang_nhap_401(self):
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).status_code, 401)
        self.assertEqual(self.c.post("/api/linhvat/vitri", json={"ben": "trai", "y": .3}, headers=H).status_code, 401)
        self.assertFalse(self.tep(self.chu_a18).exists())

    def test_ghi_doc_theo_nguoi(self):   # đường thật: POST → hồ sơ → GET; người theo phiên, không theo thân
        self.vao(self.chu)
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).json(), {"vitri": None})
        r = self.c.post("/api/linhvat/vitri", json={"ben": "trai", "y": 0.31234, "nguoi_id": "khac"}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True, "vitri": {"ben": "trai", "y": 0.3123}}))
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).json(), {"vitri": {"ben": "trai", "y": 0.3123}})
        self.vao(self.nv, "nhanvien")   # người khác: chưa có chỗ riêng; ghi không đụng hồ sơ Chủ
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).json(), {"vitri": None})
        self.assertEqual(self.c.post("/api/linhvat/vitri", json={"ben": "phai", "y": 0.7}, headers=H).status_code, 200)
        self.vao(self.chu)
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).json(), {"vitri": {"ben": "trai", "y": 0.3123}})
        self.assertEqual(sorted(x.name for x in self.tep(self.chu_a18).parent.iterdir()),
                         sorted([self.chu_a18 + ".md", self.mot("SELECT nguoi_id FROM nguoidung WHERE id = ?", (self.nv,), "Baomat")[0] + ".md"]))

    def test_than_sai_400(self):
        self.vao(self.chu)
        for than in (b"khong-json", b"", json.dumps([1]).encode(), json.dumps({"ben": "giua", "y": .3}).encode(),
                     json.dumps({"ben": "trai", "y": "0.3"}).encode(), json.dumps({"ben": "trai"}).encode(), b'{"ben": "trai", "y": NaN}',
                     json.dumps({"ben": "trai", "y": 0.99}).encode(), json.dumps({"ben": "trai", "y": .3, "x": "y" * 1100}).encode()):
            with self.subTest(than=than[:30]):
                r = self.c.post("/api/linhvat/vitri", content=than, headers={**H, "Content-Type": "application/json"})
                self.assertEqual((r.status_code, r.json()["ma"]), (400, "sai_than"))
        self.assertFalse(self.tep(self.chu_a18).exists())

    def test_chua_noi_a18_404(self):
        self.vao("khong-co-tai-khoan")
        self.assertEqual(self.c.get("/api/linhvat/vitri", headers=H).json(), {"vitri": None})
        r = self.c.post("/api/linhvat/vitri", json={"ben": "trai", "y": .3}, headers=H)
        self.assertEqual((r.status_code, r.json()), (404, {"detail": "khong_co", "ma": "khong_co"}))

    def test_giu_xungho_qua_duong_that(self):
        hoso.ghi_xungho(self.chu_a18, "anh", "em", self.dl)
        self.vao(self.chu)
        self.c.post("/api/linhvat/vitri", json={"ben": "phai", "y": .5}, headers=H)
        d = hoso.doc(self.chu_a18, self.dl)
        self.assertEqual((d["goi"], d["xung"]), ("anh", "em"))


GIA = r"""
const GOI = [];
let TRA = null, LOI = false;
const api = (d, t) => { GOI.push([d, t === undefined ? null : t]); return LOI ? Promise.reject(new Error('x')) : Promise.resolve(TRA); };
let VE = 0;
const LVN = {ky: 'igm360_lv_y'}, LVN_BEN = 'igm360_lv_ben', KHO = {};
const lvnGhi = (k, v) => { KHO[k] = v; }, lvnVe = () => { VE++; };
"""

CA_VT = r"""
(async () => {
  const a = {};
  TRA = {vitri: {ben: 'trai', y: 0.3}}; await lvVtNap(); a.nap = [GOI.slice(), KHO, VE];
  for (const v of [null, {ben: 'giua', y: .3}, {ben: 'trai', y: '0.3'}, {ben: 'trai', y: 0.99}]) { TRA = {vitri: v}; await lvVtNap(); }
  a.sai = VE;
  LOI = true; await lvVtNap(); a.loi = VE;
  LOI = false; GOI.length = 0; lvVtGui('phai', 0.45); await null; a.gui = GOI.slice();
  TRA = {vitri: {ben: 'trai', y: 0.2}}; await lvVtNap(); a.sau_tha = [KHO.igm360_lv_ben, VE];   // đã thả: giữ chỗ vừa thả
  LOI = true; lvVtGui('trai', 0.5); await new Promise(r => setImmediate(r)); a.gui_loi = 'ok';
  console.log(JSON.stringify(a));
})();
"""

CA_THA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const nut = () => g().con[0];
const GUI = []; function lvVtGui(ben, y) { GUI.push([ben, y]); }
S.g = '02'; lvnVe();
nut().phat('pointerdown', {pointerId: 1, button: 0, clientX: 1430, clientY: 450});
nut().phat('pointermove', {pointerId: 1, clientX: 300, clientY: 270}); a.keo = GUI.length;
nut().phat('pointerup', {pointerId: 1, clientX: 300, clientY: 270}); a.tha = GUI.slice();
nut().phat('pointerdown', {pointerId: 2, button: 0, clientX: 300, clientY: 270});
nut().phat('pointermove', {pointerId: 2, clientX: 1300, clientY: 600}); nut().phat('pointercancel', {pointerId: 2}); a.huy = GUI.length;
a.api = A.api;
console.log(JSON.stringify(a));
"""


def chay(js):
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(js, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


class KiemGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.vt = khoi(cls.app, "// <LVVT> ", "// </LVVT>")

    def test_hop_dong(self):
        self.assertIn("api('/linhvat/vitri')", self.vt)
        self.assertIn("api('/linhvat/vitri', {ben, y})", self.vt)
        self.assertIn("  ve(); demSo(); lvAnhNap(); lvVtNap();", self.app)
        lv = khoi(self.app, KHOI_A, KHOI_B)
        self.assertEqual(lv.count("lvVtGui("), 1)   # chỉ trong tha (thả), không trong pointermove
        self.assertNotIn("api(", lv)
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5;", self.vt)

    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_nap_va_gui(self):
        a = chay(GIA + self.vt + "\n" + CA_VT)
        self.assertEqual(a["nap"], [[["/linhvat/vitri", None]], {"igm360_lv_y": "0.3", "igm360_lv_ben": "trai"}, 1])
        self.assertEqual(a["sai"], 1)        # bản sai khuôn / null: không đè, không vẽ lại
        self.assertEqual(a["loi"], 1)        # lỗi mạng: giữ chỗ trình duyệt
        self.assertEqual(a["gui"], [["/linhvat/vitri", {"ben": "phai", "y": 0.45}]])
        self.assertEqual(a["sau_tha"], ["trai", 1])
        self.assertEqual(a["gui_loi"], "ok")

    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_chi_gui_khi_tha(self):
        a = chay(DOM + khoi(self.app, KHOI_A, KHOI_B) + "\n" + CA_THA)
        self.assertEqual(a["keo"], 0)
        self.assertEqual(a["tha"], [["trai", 0.3]])
        self.assertEqual(a["huy"], 1)        # hủy kéo: không gửi
        self.assertEqual(a["api"], 0)


class KiemNguon(unittest.TestCase):
    def test_so_nguon_va_loidan(self):
        sn = (GOC / "tailieu/Songuongoc.md").read_text(encoding="utf-8")
        dong = [d for d in sn.splitlines() if "0.11.2 T11-05" in d]
        self.assertEqual(len(dong), 1)
        self.assertIn("86e93eb5", dong[0])
        ld = (GOC / "maychu/hethong/mohinh/loidan.py").read_text(encoding="utf-8")
        self.assertNotIn("vitri_lv", ld)
        self.assertNotIn("lv_ben", ld)


if __name__ == "__main__":
    unittest.main()
