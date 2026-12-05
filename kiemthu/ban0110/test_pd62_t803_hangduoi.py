"""Bài kiểm 0.11.0 P17 T8-03 – hàng dưới ô nhập (PD62 BV #26 TC_muc, #27 TC_hanmuc, #28 TC_mic / TC_khongmic, #30b;
QĐ441 thang theo nguồn, QĐ455 dòng 16 màu nét vòng, QĐ751; CPO T803-HOI-KQ (1), T803-HOI-2-KQ – Tasklist_0110 CỤM ⑧ T8-03).

Hợp đồng 02 đầu (tên khóa, mã lỗi):
- GET /api/mohinh/danhsach: mỗi mô hình thêm "muc": [mã nấc, thấp → cao]. Gói Claude = congai.MUC_CLAUDE (05 nấc
  `--effort`); gói ChatGPT = `supported_reasoning_levels` của mô hình trong `models_cache.json`, chỉ nấc trong
  congai.MUC_CODEX (bỏ "none", "persistent", chuỗi lạ); nguồn khác = []. Chỉ đọc, 0 bảng 0 cột.
- POST /api/trochuyen thêm "muc" (tùy chọn): CHỈ cuộc mới – ghi H07 `tuychon_ghim_json` {"muc_suynghi": muc} lúc INSERT
  (cùng chỗ `mohinh_ghim`); cuộc đã có bỏ qua (đổi mức qua A27). Sai → 400 {"ma": "muc_khong_hop_le", "detail":
  CHU_MUC_SAI}, 0 cuộc, 0 tin.
- Trang: chip mức gửi A27 {muc} (cuộc đã có) / giữ D.mucMoi rồi api() thêm `muc` vào tin đầu (cuộc mới); vòng hạn mức =
  số lớn hơn của 05 giờ / tuần (dưới 50 xanh lá, 50–79 vàng, từ 80 đỏ); micro Web Speech vi-VN: không tự gửi, tự dừng
  05 phút, Enter khi đang ghi → dừng + gửi, Hủy → trả chữ cũ.
CLI giả, 0 lượt AI thật, 0 ghi /dulieu thật; trang chạy bằng node với DOM / SpeechRecognition / đồng hồ giả.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_pd62_a27_tuychon import NenA27, H, GD, OPUS, SONNET
from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, NODE
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm


class NenT803(NenA27):
    def codex(self, muc_ds, slug="gpt-mau", md=None):
        if not getattr(self, "co_codex", False):
            self.nguon("goi_chatgpt_01", "goi", 2, "openai")
            self.co_codex = True
        (self.g / "codex").mkdir(parents=True, exist_ok=True)
        m = {"slug": slug, "visibility": "list", "priority": 1}
        if muc_ds is not None:
            m["supported_reasoning_levels"] = muc_ds
        if md is not None:
            m["default_reasoning_level"] = md
        (self.g / "codex" / "models_cache.json").write_text(json.dumps({"models": [m]}), encoding="utf-8")
        dm._NHO.clear()

    def ds(self) -> dict:
        return {m["khoa"]: (m["muc"], m["muc_macdinh"]) for g in dm.danh_sach(self.dl)["nhom"] for m in g["mohinh"]}

    def so_cuoc(self) -> int:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT count(*) FROM hoithoai").fetchone()[0]
        finally:
            cn.close()


NAC5 = ["low", "medium", "high", "xhigh", "max"]


class KiemDsMuc(NenT803):
    """HC-P17-4 C: nấc + mức mặc định theo tài liệu Anthropic model-config (bảng effort, thứ tự mức bước 5, Version history)."""

    def ban(self, so):
        return mock.patch.object(dm, "_ban_claude", return_value=so)

    def test_claude_bi_danh_theo_ban(self):
        for so, opus, sonnet in (("2.1.321", "medium", "medium"),        # Opus 5.5 / Sonnet 5.5
                                 ("2.1.280", "medium", "high"),          # Opus 5.5 / Sonnet 5
                                 ("2.1.250", "high", "high"),            # Opus 5 / Sonnet 5
                                 ("2.1.100", None, None)):               # tài liệu không ghi → chip "Theo hãng"
            with self.subTest(ban=so), self.ban(so):
                self.assertEqual(self.ds()[OPUS], (NAC5, opus))
                self.assertEqual(self.ds()[SONNET], (NAC5, sonnet))
        with self.ban(None):
            self.assertEqual(self.ds()[OPUS], (NAC5, None))                                 # không đọc được bản

    def test_claude_ma_day_du(self):
        ca = {"claude-opus-5-5": (NAC5, "medium"), "claude-fable-5-2": (NAC5, "medium"), "claude-haiku-5-5": (NAC5, "medium"),
              "claude-opus-4-7": (NAC5, "xhigh"), "claude-opus-4-8": (NAC5, "high"), "claude-sonnet-5": (NAC5, "high"),
              "claude-opus-4-6": (["low", "medium", "high", "max"], "high"),
              "claude-sonnet-4-6[1m]": (["low", "medium", "high", "max"], "high"),
              "claude-haiku-4-5": ([], None),                                              # ngoài bảng effort: không gửi mức
              "haiku": ([], None)}                                                         # bản cũ: Haiku 4.5
        with self.ban("2.1.200"):
            for ma, mong in ca.items():
                with self.subTest(ma=ma):
                    self.assertEqual(dm.muc_claude_mh(ma, "2.1.200"), mong)

    def test_codex_theo_models_cache_bo_nac_la(self):
        self.codex([{"effort": "high"}, {"effort": "none"}, "minimal", {"effort": "persistent"}, {"effort": "medium"},
                    {"effort": "la"}, {"effort": "ultra"}], md="medium")
        self.assertEqual(self.ds()["goi_chatgpt|gpt-mau"], (["minimal", "medium", "high", "ultra"], "medium"))   # thứ tự MUC_CODEX

    def test_codex_mac_dinh_ngoai_nac_hoac_khong_khai(self):
        self.codex([{"effort": "low"}, {"effort": "high"}], md="none")
        self.assertEqual(self.ds()["goi_chatgpt|gpt-mau"], (["low", "high"], None))
        self.codex([{"effort": "low"}])
        self.assertEqual(self.ds()["goi_chatgpt|gpt-mau"], (["low"], None))

    def test_codex_khong_bao_muc(self):
        self.codex(None)
        self.assertEqual(self.ds()["goi_chatgpt|gpt-mau"], ([], None))

    def test_doc_models_cache_01_lan(self):
        self.codex([{"effort": "low"}], slug="a")
        with mock.patch.object(dm, "_codex_muc", wraps=dm._codex_muc) as doc:
            self.ds()
        self.assertEqual(doc.call_count, 1)

    def test_api_danhsach_co_muc(self):
        with self.ban("2.1.321"):
            r = self.khach().get("/api/mohinh/danhsach", headers=H)
        self.assertEqual(r.status_code, 200)
        mh = {m["khoa"]: m for g in r.json()["nhom"] for m in g["mohinh"]}
        self.assertEqual((mh[OPUS]["muc"], mh[OPUS]["muc_macdinh"]), (NAC5, "medium"))


class KiemMucChay(NenT803):
    """Lượt chạy: chọn > câu đơn giản (PD44) > mặc định mô hình gửi rõ (HC-P17-4 C) > không gắn."""

    def chay(self, muc, ham):
        tok = congai._MUC.set(muc)
        try:
            return ham()
        finally:
            congai._MUC.reset(tok)

    def test_claude(self):
        with mock.patch.object(dm, "_ban_claude", return_value="2.1.321"):
            self.assertEqual(self.chay({"chon": None, "thap": False}, lambda: congai.muc_claude("opus")), "medium")
            self.assertEqual(self.chay({"chon": None, "thap": False}, lambda: congai.muc_claude("claude-opus-4-7")), "xhigh")
            self.assertEqual(self.chay({"chon": "max", "thap": True}, lambda: congai.muc_claude("opus")), "max")
            self.assertEqual(self.chay({"chon": None, "thap": True}, lambda: congai.muc_claude("opus")), "low")
            self.assertIsNone(self.chay({"chon": None, "thap": False}, lambda: congai.muc_claude("claude-haiku-4-5")))
            self.assertIsNone(self.chay({"chon": None, "thap": False}, lambda: congai.muc_claude(None)))
            self.assertIsNone(self.chay(None, lambda: congai.muc_claude("opus")))         # việc nền: không đổi

    def test_codex(self):
        self.codex([{"effort": "low"}, {"effort": "medium"}, {"effort": "high"}], md="high")
        self.assertEqual(self.chay({"chon": None, "thap": False}, lambda: congai.muc_codex(1, "gpt-mau")), "high")
        self.assertEqual(self.chay({"chon": None, "thap": True}, lambda: congai.muc_codex(1, "gpt-mau")), "low")
        self.codex([{"effort": "low"}])
        self.assertIsNone(self.chay({"chon": None, "thap": False}, lambda: congai.muc_codex(1, "gpt-mau")))


class KiemGuiMucCuocMoi(NenT803):
    def setUp(self):   # CLI giả suốt bài, chờ lượt nền xong rồi mới gỡ (G14: 0 lần gọi CLI thật)
        super().setUp()
        cm = self.cli_gia()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.addCleanup(self.cho_nen)

    def gui(self, than):
        return self.khach().post("/api/trochuyen", json={"noidung": "Doanh thu tuần này", **than}, headers=H)

    def test_cuoc_moi_ghi_muc_luc_insert(self):
        r = self.gui({"mohinh_id": OPUS, "muc": "high"})
        self.assertEqual(r.status_code, 200, r.text)
        ht = r.json()["hoithoai_id"]
        self.cho_nen()
        self.assertEqual(self.h07(ht), (OPUS, {"muc_suynghi": "high"}))
        self.assertEqual(trochuyen._muc_cuoc(ht, self.dl), "high")                       # lượt đầu đọc đúng mức (PD44)

    def test_cuoc_moi_khong_muc_giu_null(self):
        ht = self.gui({}).json()["hoithoai_id"]
        self.cho_nen()
        self.assertEqual(self.h07(ht)[1], None)

    def test_cuoc_da_co_bo_qua_muc(self):
        ht, _ = self.cuoc(1, tuychon={"nen": False})
        r = self.gui({"hoithoai_id": ht, "muc": "max"})
        self.assertEqual(r.status_code, 200, r.text)
        self.cho_nen()
        self.assertEqual(self.h07(ht)[1], {"nen": False})
        r = self.gui({"hoithoai_id": ht, "muc": "sieu"})                                  # cuộc đã có: không xét trường này
        self.assertNotEqual(r.status_code, 400)
        self.cho_nen()

    def test_muc_sai_400_khong_ghi(self):
        truoc = self.so_cuoc()
        for muc in ("sieu", "none", "persistent", 5, ["high"]):
            with self.subTest(muc=muc):
                r = self.gui({"muc": muc})
                if isinstance(muc, str):
                    self.assertEqual((r.status_code, r.json()), (400, {"detail": trochuyen.CHU_MUC_SAI, "ma": "muc_khong_hop_le"}))
                else:
                    self.assertIn(r.status_code, (400, 422))                                # sai kiểu: chặn từ khuôn thân
        self.assertEqual(self.so_cuoc(), truoc)


# ---------------- Trang: khối <HANGDUOI> (node, DOM giả) ----------------
def doc_js() -> str:
    return (GD / "app.js").read_text(encoding="utf-8")


def khoi(js: str, mo: str, dong: str) -> str:
    return js[js.index(mo):js.index(dong)]


NEN_TRANG = r"""
const NHAT = [];
class El { constructor(id) { this.id = id; this.value = ''; this.hidden = false; this.style = {}; this.innerHTML = ''; this.cls = new Set();
  this.classList = {add: k => this.cls.add(k), remove: k => this.cls.delete(k), toggle: (k, b) => (b ?? !this.cls.has(k)) ? this.cls.add(k) : this.cls.delete(k), contains: k => this.cls.has(k)}; }
  setAttribute(k, v) { this[k] = v; } focus() {} }
const EL = {};
const $ = q => EL[q] || (EL[q] = new El(q));
const D = __D__, S = {tc: 'co'}, BAO = [], GUI = [], GOI = [];
const bao = (t, k) => BAO.push([t, k]); const cau = s => s; const esc = s => String(s); const nbsp = s => s;
const icoMau = () => '<svg></svg>'; const ICON = new Proxy({}, {get: () => '<svg></svg>'});
function onCao() {} function veNutMh() {}
async function guiTin() { GUI.push($('#tc-o').value); }
async function api(u, b) { GOI.push([u, b]); __API__ }
let GIO = 0; const HEN = [];
function setTimeout(f, ms) { HEN.push({f, luc: GIO + ms, id: HEN.length + 1}); return HEN.length; }
function clearTimeout(i) { const h = HEN.find(x => x.id === i); if (h) h.xong = true; }
function setInterval() { return 0; } function clearInterval() {}
function troi(ms) { GIO += ms; for (const h of HEN) if (!h.xong && h.luc <= GIO) { h.xong = true; h.f(); } }
class NhanGiong { constructor() { NHAN.push(this); this.bat = 0; this.dung = 0; this.huy = 0; }
  start() { this.bat++; } stop() { this.dung++; } abort() { this.huy++; }
  noi(chu, chot = true) { this.onresult({resultIndex: 0, results: [Object.assign([{transcript: chu}], {isFinal: chot})]}); }
  het() { this.onend(); } }
const NHAN = [];
const window = {SpeechRecognition: __SR__};
"""


def chay_trang(kich: str, d: dict | None = None, tra=None, sr: bool = True) -> dict:
    js = doc_js()
    ma = (NEN_TRANG.replace("__D__", json.dumps(d or {"htId": "h1"}))
          .replace("__API__", "return " + json.dumps(tra) + ";")
          .replace("__SR__", "NhanGiong" if sr else "undefined")
          + khoi(js, "// <HANGDUOI>", "// </HANGDUOI>") + "\n"
          "(async () => { const kq = await (" + kich + ");"
          " console.log(JSON.stringify({kq, bao: BAO, gui: GUI, goi: GOI, o: $('#tc-o').value,"
          " nhan: NHAN.map(r => ({bat: r.bat, dung: r.dung, huy: r.huy, lang: r.lang})), dang: !!MIC.r})); })()"
          ".catch(e => { console.error(e.stack); process.exit(3); });\n")
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemVongHanMuc(unittest.TestCase):
    def vong(self, a, b):
        return chay_trang(f"vongHm({json.dumps({'tyle_5gio': a, 'tyle_tuan': b})})")["kq"]

    def test_pd62_vong_hanmuc_so_lon_hon(self):
        self.assertEqual(self.vong(30, 72), {"pt": 72, "mau": "var(--xem)"})          # tiêu chí Tasklist
        self.assertEqual(self.vong(90, 15), {"pt": 90, "mau": "var(--canh)"})

    def test_nguong_mau(self):
        for (a, b), mau in (((49, 0), "var(--dat)"), ((50, None), "var(--xem)"), ((None, 79), "var(--xem)"),
                            ((80, 1), "var(--canh)"), ((0, 0), "var(--dat)")):
            with self.subTest(a=a, b=b):
                self.assertEqual(self.vong(a, b)["mau"], mau)

    def test_khong_so_an_vong(self):
        self.assertIsNone(self.vong(None, None))
        self.assertIsNone(chay_trang("vongHm(null)")["kq"])


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemMucTrang(unittest.TestCase):
    def test_nhan_nac(self):
        o = chay_trang("['minimal','low','medium','high','xhigh','max','ultra'].map(mucTen)")
        self.assertEqual(o["kq"], ["Rất thấp", "Thấp", "Vừa", "Cao", "Rất cao", "Tối đa", "Cực cao"])

    def test_chon_muc_cuoc_da_co_goi_a27(self):
        o = chay_trang("mucChon('high')", d={"htId": "h1", "tcMuc": {}},
                       tra={"tuychon": {"mohinh_id": None, "muc": "high", "nhanh": False}})
        self.assertEqual((o["kq"], o["goi"]), (True, [["/trochuyen/h1/tuychon", {"muc": "high"}]]))

    def test_chon_muc_cuoc_moi_giu_trang(self):
        o = chay_trang("mucChon('max').then(k => [k, D.mucMoi, mucThem({noidung: 'a'}), mucThem({hoithoai_id: 'h1', noidung: 'a'})])",
                       d={"htId": None})
        self.assertEqual(o["kq"], [True, "max", {"noidung": "a", "muc": "max"}, {"hoithoai_id": "h1", "noidung": "a"}])
        self.assertEqual(o["goi"], [])

    def test_muc_dang_theo_cuoc(self):
        o = chay_trang("[mucDang(), (D.htId = 'h2', mucDang()), (D.htId = null, mucDang())]",
                       d={"htId": "h1", "tcMuc": {"h1": "xhigh"}, "mucMoi": "low"})
        self.assertEqual(o["kq"], ["xhigh", None, "low"])

    def test_noi_vao_trang(self):
        js = doc_js()
        a = khoi(js, "async function api(duong, than) {", "  try {")
        self.assertIn("mucThem(than)", a)                                                  # api() thêm muc vào tin đầu
        self.assertIn("api('/trochuyen', {hoithoai_id: D.htId, noidung: nd, mohinh_id: gh})", js)   # bài Y31 giữ
        g = khoi(js, "// <GHIMMAY>", "// </GHIMMAY>")
        self.assertIn("D.tcMuc", g)                                                         # mở cuộc: mức từ máy chủ


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemMicro(unittest.TestCase):
    def test_pd62_micro_khong_tu_gui_05_phut_dung(self):
        o = chay_trang("(async () => { $('#tc-o').value = 'Hỏi'; micBat(window); const r = NHAN[0]; r.noi(' doanh thu');"
                       " troi(299999); const d1 = r.dung; troi(1); return [d1, r.dung]; })()")
        self.assertEqual(o["kq"], [0, 1])                                                   # 05 phút → stop() 01 lần
        self.assertEqual((o["gui"], o["o"], o["nhan"][0]["lang"]), ([], "Hỏi doanh thu", "vi-VN"))   # 0 lần tự gửi

    def test_pd62_micro_enter_dung_va_gui(self):
        o = chay_trang("(async () => { micBat(window); const r = NHAN[0]; r.noi('lãi tuần này'); micPhim(true);"
                       " const g = GUI.length; r.het(); await 0; return [g, r.dung]; })()")
        self.assertEqual(o["kq"], [0, 1])
        self.assertEqual((o["gui"], o["dang"]), (["lãi tuần này"], False))                # gửi sau khi dừng xong

    def test_dung_ghi_khong_gui(self):
        o = chay_trang("(async () => { micBat(window); const r = NHAN[0]; r.noi('a'); micDung(); r.het(); return r.dung; })()")
        self.assertEqual((o["kq"], o["gui"], o["o"], o["dang"]), (1, [], "a", False))

    def test_huy_tra_chu_cu(self):
        o = chay_trang("(async () => { $('#tc-o').value = 'cũ'; micBat(window); const r = NHAN[0]; r.noi(' mới'); micHuy(); r.het();"
                       " return r.huy; })()")
        self.assertEqual((o["kq"], o["o"], o["gui"], o["bao"]), (1, "cũ", [], []))

    def test_trinh_duyet_tu_dung_thi_chay_lai(self):
        o = chay_trang("(async () => { micBat(window); NHAN[0].noi('a'); NHAN[0].het(); return NHAN.length; })()")
        self.assertEqual((o["kq"], o["dang"]), (2, True))                                   # mã gốc dictate.js: nối lượt nghe

    def test_khong_cho_micro_bao(self):
        o = chay_trang("(async () => { micBat(window); NHAN[0].onerror({error: 'not-allowed'}); NHAN[0].het(); })()")
        self.assertEqual((o["bao"], o["dang"]), ([["Trình duyệt chưa cho dùng micro", "loi"]], False))

    def test_khong_nghe_ra_chu(self):
        o = chay_trang("(async () => { micBat(window); micDung(); NHAN[0].het(); })()")
        self.assertEqual(o["bao"], [["Chưa nghe ra chữ nào. Nói gần micro hơn rồi thử lại.", "loi"]])

    def test_khong_co_web_speech(self):
        o = chay_trang("[micCo(window), micBat(window)]", sr=False)
        self.assertEqual(o["kq"], [False, False])

    def test_enter_noi_vao_phim(self):
        js = doc_js()
        self.assertIn("if (e.id === 'tc-o' && onEnterGui(ev, ON.go, window)) { ev.preventDefault(); guiTin(); }", js)   # bài T8-01 giữ
        g = js[js.index("async function guiTin(chu) {"):]
        self.assertTrue(g.split(chr(10))[2].startswith("  if (!chu && typeof micPhim === 'function' && micPhim(true)) return;"))   # đang ghi: dừng trước


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemDuongThatMuc(NenT803):
    """QĐ738 (1): hàm trang thật → máy chủ thật. Cuộc mới: mucChon + mucThem của app.js dựng thân tin đầu → POST /trochuyen
    thật → H07 ghi mức lúc INSERT → GET trả tuychon.muc. Cuộc đã có: mucChon gửi A27 → POST thân đó lên A27 thật → 200 →
    đưa câu trả lời thật về trang → D.tcMuc = H07."""

    def setUp(self):   # CLI giả suốt bài, chờ lượt nền xong rồi mới gỡ (G14: 0 lần gọi CLI thật)
        super().setUp()
        cm = self.cli_gia()
        cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        self.addCleanup(self.cho_nen)

    def test_muc_cuoc_moi_va_cuoc_da_co_duong_that(self):
        c = self.khach()
        o = chay_trang("(async () => { await mucChon('high');"
                       " return mucThem({hoithoai_id: null, noidung: 'Doanh thu tuần này', mohinh_id: %s}); })()" % json.dumps(OPUS),
                       d={"htId": None})
        self.assertEqual((o["kq"]["muc"], o["goi"]), ("high", []))                         # cuộc mới: chưa gọi máy chủ
        r = c.post("/api/trochuyen", json=o["kq"], headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        ht = r.json()["hoithoai_id"]
        self.cho_nen()
        self.assertEqual(self.h07(ht), (OPUS, {"muc_suynghi": "high"}))
        self.assertEqual(c.get(f"/api/trochuyen/{ht}", headers=H).json()["tuychon"]["muc"], "high")
        o = chay_trang("(async () => { await mucChon('xhigh'); return D.tcMuc; })()", d={"htId": ht})
        (u, than), = o["goi"]
        r = c.post("/api" + u, json=than, headers=H)                                      # A27 thật
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.h07(ht)[1], {"muc_suynghi": "xhigh"})
        o = chay_trang("(async () => { await mucChon('xhigh'); return D.tcMuc; })()", d={"htId": ht}, tra=r.json())
        self.assertEqual((o["kq"], o["bao"]), ({ht: "xhigh"}, []))


class KiemCanhPhai(unittest.TestCase):
    """CDO SOAT-T803-GD L1: hàng dưới ô nhập canh phải (VE-0110 tc0110.js 272, ảnh 417 B QĐ751, Quychuan 445);
    máy tính hộp nổi neo mép phải chip; điện thoại giữ neo trái (hộp 12–352). Luật trần .tc-duoi giữ nguyên (QĐ744, G01)."""
    def test_hang_canh_phai_hop_neo_phai(self):
        html = (GD / "index.html").read_text(encoding="utf-8")
        self.assertIn(chr(10) + "#p08 .tc-duoi{justify-content:flex-end}", html)
        self.assertIn(chr(10) + "#app:not(.mb) .tc-noi{left:auto;right:0}", html)
        self.assertIn(chr(10) + ".mb .tc-noi{left:0;width:340px;max-width:100%}", html)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemSuaT803Gd(unittest.TestCase):
    """CPO SUA-T803-GD N1–N5 (CDO 97.Soatcheo_T803 mục C)."""
    def setUp(self):
        self.html = (GD / "index.html").read_text(encoding="utf-8")

    def test_n1_chip_muc_net_thuong(self):   # TC_muc tc0110.js 410: chỉ tên mô hình đậm; .mh-nut dùng chung giữ 600
        self.assertIn(chr(10) + ".tc-duoi .muc-nut{font-weight:400}", self.html)
        self.assertIn("font-size:13px;font-weight:600;display:inline-flex", self.html)

    def test_n2_dang_ghi_vien_xanh(self):    # TC_mic tc0110.js 260 .tcm-o.chon
        self.assertIn(chr(10) + ".tc-nhap.ghi{border-color:var(--xanh-chu);box-shadow:0 0 0 3px rgba(var(--xanh-rgb),.2)}", self.html)

    def test_n3_nhan_khoa_khung_noi(self):   # Quychuan 442 khung nổi
        d = self.html.split(chr(10) + ".tc-nhan-noi{", 1)[1].split("}", 1)[0]
        for k in ("border-radius:12px", "padding:8px 12px", "box-shadow:0 8px 24px rgba(var(--bong),.15)", "border:1px solid var(--ke)",
                  "background:var(--khoi)"):
            self.assertIn(k, d)

    def test_n4_gio_lam_moi_theo_ban_ve(self):   # TC_hanmuc: "07:00 thứ Hai 01/12", hôm nay "22:00 hôm nay"; dòng canh đầu thanh
        thu = re.search(r"const TT_THU = (\[[^\]]*\])", doc_js()).group(1)
        moc = ("globalThis.TT_THU = " + thu + "; globalThis.hien = s => s.slice(0, 19); globalThis.ngay = s => s.slice(8, 10) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4); globalThis.homNay = () => '2026-12-05';"
               " globalThis.gio = s => s.slice(11, 16); globalThis.luc = s => gio(s) + '\u00a0hôm\u00a0nay';")
        o = chay_trang("(() => { " + moc + " return [lucHm('2026-12-07T07:00:00+07:00'), lucHm('2026-12-06T22:00:00+07:00'),"
                       " lucHm('2026-12-05T22:00:00+07:00'), lucHm(null)]; })()")
        nb = chr(160)
        self.assertEqual(o["kq"], ["07:00" + nb + "thứ" + nb + "Hai" + nb + "07/12", "22:00" + nb + "Chủ" + nb + "Nhật" + nb + "06/12",
                                   "22:00" + nb + "hôm" + nb + "nay", ""])
        h = khoi(doc_js(), "function hmHop(x) {", "function veHangDuoi() {")
        self.assertIn("lucHm(dl)", h)
        self.assertIn("lienCum(d[4]", h)   # hộp 300: "Làm mới lúc" liền 01 cụm, giờ liền 01 cụm – ngắt (nếu có) giữa 02 cụm
        self.assertNotIn("luc(dl)", h.replace("lucHm(dl)", ""))
        self.assertIn(chr(10) + ".hm-moi{margin:2px 0 0 98px}", self.html)   # nhãn 88 + khe 10 = đầu thanh

    def test_n5_nhan_khoa_lien_cum(self):    # CPO SUA-T803-GD N5: không ngắt dòng giữa 01 cụm từ
        o = chay_trang("(() => lienCum(CHU_HD.khoa))()")
        nb = chr(160)
        self.assertEqual(o["kq"], "Mô" + nb + "hình này chưa báo các mức" + nb + "suy" + nb + "nghĩ. AI chạy theo mức" + nb + "của" + nb + "hãng.")
        self.assertIn("lienCum(CHU_HD.khoa)", khoi(doc_js(), "function veHangDuoi() {", "function hdKeo(e) {"))


if __name__ == "__main__":
    unittest.main()
