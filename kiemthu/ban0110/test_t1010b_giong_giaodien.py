"""Bài kiểm 0.11.0 cụm ⑩ T10-10b – nghe đọc câu trả lời, phần giao diện.

Căn cứ:
- QĐ430: nút Nghe đọc dưới câu trả lời luôn có; công tắc "Đọc câu trả lời" = tự đọc khi lượt xong.
- QĐ447: giọng Hoài My, Nam Minh. QĐ694 bản vẽ Cài đặt › Giọng nói lv_cd.js 84–87 (ngăn sau Mức dùng, icon mic-vocal; dòng
  "Đọc câu trả lời" icon speech + câu G1 dòng 7 + công tắc bật; dòng "Giọng đọc" ô chọn "Hoài My · Nữ" + nút "Thử loa" icon play).
- Bản vẽ tc0110.js 376: hàng nút tin AI giờ · Trích dẫn · Sao chép · Ghim · Nghe đọc ··· mô hình · cảm xúc; dòng 134: đang đọc →
  nút "Dừng đọc" icon square màu --xanh-chu, có chữ.
- CPO HOI-T1010b-PHAMVI 07/12/2026 01:46: (1) chỉ 02 dòng "Đọc câu trả lời", "Giọng đọc · Thử loa"; (2) lưu theo máy bằng
  localStorage, mặc định bật, không lưu P01; (3) "Dừng đọc" TẠM 01 chỗ; người không phải Chủ: Giọng đọc chỉ xem + 01 dòng TẠM,
  Thử loa vẫn dùng. Bài bắt buộc: công tắc tắt thì không tự đọc; lùi sang speechSynthesis khi máy chủ trả 502.
- Hợp đồng 02 đầu với T10-10a: POST /api/giong/doc thân JSON {"chu": ≤ 600 ký tự, "giong"?} kèm X-IGM360 → audio/mpeg;
  GET /api/giong → {"giong", "ds"}; POST /api/giong {"giong"} → {"giong", "doi"} (chỉ Chủ). Bài gọi máy chủ thật: ca cuối.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1010a_giong_maychu import H, NenGiong

KHOI_A, KHOI_B = "// <GIONG>", "// </GIONG>"


def khoi(app):
    i = app.index(KHOI_A)
    return app[i:app.index(KHOI_B, i) + len(KHOI_B)]


def chu_that(app):
    """Chữ đã duyệt lấy thẳng từ app.js (CHU_G1 dòng 6, 7; CHU_TC dòng 11) – không chép tay vào bài."""
    g6 = re.search(r"^  '6': (\[\"Giọng nói\".*?\]),$", app, re.M).group(1)
    g7 = re.search(r"^  '7': (\[\"Chữ.*?Microsoft.*?\]),$", app, re.M).group(1)   # 0.11.2: chữ có \u00a0 giữ liền cụm
    t11 = re.search(r"^  '11': (\[\"\{giờ\}\".*?\]),$", app, re.M).group(1)
    return json.loads(g6), json.loads(g7), json.loads(t11)


NEN = r"""
globalThis.window = globalThis;
const KHO = {}; const lvnDoc = k => (k in KHO ? KHO[k] : null);
const lvnGhi = (k, v) => { if (v === null) delete KHO[k]; else KHO[k] = v; };
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const cum = s => s; const cau = s => s;
const ICON = {speech: '<svg speech/>', square: '<svg square/>', play: '<svg play/>'};
const icoMau = (s, mau, co) => '[' + s + ' ' + mau + ' ' + co + ']';
const icCg = k => '<span class="cg-ic">' + (k || '') + '</span>';
let VAI = 'chu'; const laChuTk = () => VAI === 'chu';
const D = {tin: []}; const BAO = []; const bao = (m, l) => BAO.push([m, l]);
const API = [];
async function api(duong, than) { API.push([duong, than === undefined ? null : than]);
  if (duong === '/giong' && than) { if (VAI !== 'chu') throw new Error('chi_chu'); return {giong: than.giong, doi: true}; }
  return {giong: 'namminh', ds: ['hoaimy', 'namminh']}; }
const EL = {}; const $ = q => EL[q] || null;
const NGHE = {}; const document = {activeElement: null, querySelectorAll: () => [], querySelector: q => EL[q] || null,
  addEventListener(t, f) { (NGHE[t] = NGHE[t] || []).push(f); }};
globalThis.CSS = {escape: s => s};
const S = {g: '08', dn: null}; let VE = 0; const ve = () => { VE++; };
const GOI = []; let LOI = new Set(), MA = 502, MANG = new Set(), GIAI = new Set();
globalThis.fetch = async (url, o) => { const i = GOI.length; GOI.push({url, method: o.method, h: o.headers, than: JSON.parse(o.body)}); await null;
  if (MANG.has(i)) throw new TypeError('Failed to fetch');
  if (LOI.has(i)) return {ok: false, status: MA, arrayBuffer: async () => new ArrayBuffer(0)};
  return {ok: true, status: 200, arrayBuffer: async () => new TextEncoder().encode((GIAI.has(i) ? 'hong-' : 'mp3-') + i).buffer}; };
const PHAT = []; const NGUON = [];
globalThis.AudioContext = class { constructor() { this.state = 'running'; this.destination = {}; }
  async decodeAudioData(b) { const ten = new TextDecoder().decode(b); if (ten.startsWith('hong')) throw new Error('EncodingError'); return {ten}; }
  createBufferSource() { const n = {connect() {}, start() { PHAT.push(n.buffer.ten); NGUON.push(n); }, stop() { n.dung = true; if (n.onended) n.onended(); }}; return n; } };
const NOI = []; let HUY = 0;
globalThis.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
globalThis.speechSynthesis = {getVoices: () => [{lang: 'vi-VN'}], speak(u) { NOI.push([u.text, u.lang]); setTimeout(() => u.onend && u.onend(), 0); }, cancel() { HUY++; }};
const ngu = async (n = 6) => { for (let i = 0; i < n; i++) await new Promise(r => setTimeout(r, 0)); };
const het = async () => { const n = NGUON[NGUON.length - 1]; if (n && n.onended) n.onended(); await ngu(); };
const lam = () => { GOI.length = 0; PHAT.length = 0; NGUON.length = 0; NOI.length = 0; LOI = new Set(); MA = 502; MANG = new Set(); GIAI = new Set(); GD.daTu = null; };
"""

CA = r"""
(async () => {
const a = {};
// cắt khúc: khối mã bỏ, câu đầu ≤ 160, khúc sau ≤ 600, "0.11.0" / "1,5" không cắt, câu dài không dấu chấm cắt ở khoảng trắng
const DAI = 'Câu đầu tiên rất ngắn. ' + 'Phiên bản 0.11.0 có 1,5 điểm mới cho cửa hàng. '.repeat(30) + 'chữ '.repeat(260) + 'kết thúc.';
const ds = gdCat('```py\nprint(1)\n```\n' + DAI);
a.cat = {dai: ds.map(s => s.length), dau: ds[0], noi: ds.join(' ') === gdSach(DAI), ma: ds.some(s => s.includes('print(1)')),
  ban: ds.some(s => s.includes('0.11.0')), bon: ds.some(s => s.includes('1,5 điểm'))};
const P = 'Phần mở đầu của câu trả lời khá dài ' + 'và còn nhiều chữ nữa '.repeat(4) + ', sau dấu phẩy là phần tiếp theo ' + 'rất dài '.repeat(20) + '.';
a.phay = gdCat(P).map(s => s.length); a.phay0 = gdCat(P)[0].slice(-1);
a.lien = gdCat('a'.repeat(1300)).map(s => s.length);
a.rong = [gdCat('```\nx\n```').length, gdCat('').length, gdCat('![a](https://example.com/a.png) https://example.com').length];
// phát: tải trước khúc kế, thứ tự đúng, hợp đồng lời gọi
const NOIDUNG = 'Một. ' + 'Hai ba bốn năm sáu bảy tám chín mười. '.repeat(30);
const TIN = {id: 't1', vai: 'ai', noidung: NOIDUNG}; D.tin = [TIN];
lam(); const p = gdDoc('t1', NOIDUNG); await ngu();
a.b1 = [GOI.length, PHAT.slice(), GD.tin];
await het(); a.b2 = [GOI.length, PHAT.slice()];
for (let i = 0; i < 6; i++) await het(); await p;
a.b3 = {goi: GOI.map(g => [g.url, g.method, g.h['X-IGM360'], g.h['Content-Type'], Object.keys(g.than), g.than.chu.length]), phat: PHAT.slice(),
  khuc: gdCat(NOIDUNG).length, chu: GOI.map(g => g.than.chu).join(' ') === gdCat(NOIDUNG).join(' '), tin: GD.tin, noi: NOI.length};
// 0.11.2 T11-03 (QĐ793, CPO tự áp 09/12/2026 09:18 – thay lùi giọng trình duyệt của QĐ447): 502 ở khúc 02 cả 02 lần → dừng + báo,
// không đọc bằng giọng trình duyệt
lam(); BAO.length = 0; LOI = new Set([1, 2]); const p2 = gdDoc('t1', NOIDUNG); await ngu(); await het(); await ngu(20); await p2;
const k = gdCat(NOIDUNG);
a.c502 = {goi: GOI.length, phat: PHAT.slice(), noi: NOI.length, bao: BAO.length, tin: GD.tin};
// 502 ngay khúc đầu cả 02 lần → dừng + báo
lam(); BAO.length = 0; LOI = new Set([0, 1]); await gdDoc('t1', NOIDUNG);
a.c502dau = {goi: GOI.length, phat: PHAT.length, noi: NOI.length, bao: BAO.length};
// công tắc: tắt ('0') → lượt xong không tự đọc; vắng (mặc định) / '1' → tự đọc; tin người dùng không đọc
lam(); KHO.igm360_doc_tu = '0'; gdTuDoc(TIN); await ngu(); a.tat = [GOI.length, NOI.length, PHAT.length, GD.tin];
delete KHO.igm360_doc_tu; gdTuDoc({id: 'n1', vai: 'nguoi', noidung: 'Câu hỏi của tôi.'}); await ngu(); a.nguoi = GOI.length;
lam(); gdTuDoc(TIN); await ngu(); a.bat = [GOI.length > 0, GD.tin]; gdDung();
lam(); KHO.igm360_doc_tu = '1'; gdTuDoc(TIN); await ngu(); a.bat1 = GOI.length > 0; gdDung(); delete KHO.igm360_doc_tu;
// 01 lần / lượt: sự kiện xong lặp lại cho cùng tin (nối lại luồng, vẽ lại) không đọc lại; tin mới thì đọc
lam(); gdTuDoc(TIN); await ngu(); const g1 = GOI.length; gdDung(); gdTuDoc(TIN); gdTuDoc({...TIN}); await ngu();
a.lap = [g1 > 0, GOI.length === g1, GD.tin]; gdTuDoc({id: 't9', vai: 'ai', noidung: 'Tin mới.'}); await ngu(); a.lap_moi = GD.tin; gdDung();
// 429, mất mạng, giải mã lỗi ở khúc 02 cả 02 lần → dừng + báo (T11-03), không giọng trình duyệt
a.loi_khac = {};
for (const [ten, dat] of [['429', () => { LOI = new Set([1, 2]); MA = 429; }], ['mang', () => { MANG = new Set([1, 2]); }], ['giai', () => { GIAI = new Set([1, 2]); }]]) {
  lam(); BAO.length = 0; dat(); const pp = gdDoc('t1', NOIDUNG); await ngu(); await het(); await ngu(20); await pp;
  a.loi_khac[ten] = [GOI.length, PHAT.slice(), NOI.length, BAO.length, GD.tin]; }
// 401 → về màn đăng nhập như api(), không đọc bằng giọng trình duyệt
lam(); LOI = new Set([0]); MA = 401; S.g = '08'; await gdDoc('t1', NOIDUNG); a.l401 = [S.g, S.dn, NOI.length, PHAT.length, GD.tin];
// dừng giữa chừng: nguồn đang phát dừng, giọng trình duyệt hủy, không phát thêm
lam(); const p3 = gdDoc('t1', NOIDUNG); await ngu(); const h0 = HUY, n0 = NGUON[0]; gdDung(); await ngu(); await p3;
a.dung = {stop: !!(n0 && n0.dung), huy: HUY - h0, phat: PHAT.length, tin: GD.tin};
// bấm Nghe đọc tin khác khi đang đọc → dừng tin cũ, đọc tin mới; bấm lại tin đang đọc → dừng
D.tin = [TIN, {id: 't2', vai: 'ai', noidung: 'Tin thứ hai.'}]; lam(); gdBam('t1'); await ngu(); gdBam('t2'); await ngu();
a.bam = [NGUON[0] && NGUON[0].dung, GD.tin]; gdBam('t2'); await ngu(); a.bam2 = GD.tin;
// nút
GD.tin = null; a.nut = gdNut(TIN); GD.tin = 't1'; a.nut_dang = gdNut(TIN); GD.tin = null;
a.nut_rong = [gdNut({id: 'n', vai: 'nguoi', noidung: 'x'}), gdNut({id: 'm', vai: 'ai', noidung: '```\nx\n```'}), gdNut({id: 'z', vai: 'ai'})];
// ngăn Giọng nói
EL['#ngan-giongnoi'] = {innerHTML: ''}; VAI = 'chu'; API.length = 0; await gdNap(); a.nap = API.slice(); a.ngan_chu = EL['#ngan-giongnoi'].innerHTML;
VAI = 'nhanvien'; veGiongNoi(); a.ngan_nv = EL['#ngan-giongnoi'].innerHTML;
KHO.igm360_doc_tu = '0'; veGiongNoi(); a.ngan_tat = EL['#ngan-giongnoi'].innerHTML; delete KHO.igm360_doc_tu;
VAI = 'chu'; API.length = 0; await gdDoiGiong('hoaimy'); a.doi = [API.slice(), GD.giong];
VAI = 'nhanvien'; API.length = 0; await gdDoiGiong('namminh'); a.doi_nv = [API.length, BAO.length > 0];
// CDA E24 (CPO 00:55 "chỉ Chủ đổi giọng"): đổi ô chọn giọng – vai không phải Chủ 0 lời gọi; Chủ 01 lời gọi POST /giong
const doiO = async v => { for (const f of NGHE.change || []) f({target: {matches: q => q === '[data-gdgiong]', value: v}}); await ngu(); };
VAI = 'nhanvien'; API.length = 0; await doiO('hoaimy'); a.ev_nv = API.slice();
VAI = 'chu'; API.length = 0; await doiO('hoaimy'); a.ev_chu = API.slice(); a.so_nghe = (NGHE.change || []).length;
// CPO E23 (luật CPO 00:53 phần an toàn): tên giọng từ máy chủ có < > " hiện nguyên chữ, không thành thẻ
GD.ds = ['<b>x"y']; veGiongNoi(); a.ngan_doc = EL['#ngan-giongnoi'].innerHTML; GD.ds = null;
// Thử loa: mọi vai trò, gửi kèm giọng đang chọn ở ô
// CDA E17 (CPO 00:55 "Thử loa vẫn dùng"): chạy bằng vai không phải Chủ, rồi bằng Chủ
VAI = 'nhanvien'; EL['[data-gdgiong]'] = {value: 'namminh'}; lam(); gdThu(); await ngu(); a.thu = [GOI.length ? GOI[0].than : null, GD.tin]; gdThu(); a.thu2 = GD.tin;
VAI = 'chu'; lam(); gdThu(); await ngu(); a.thu_chu = [GOI.length ? GOI[0].than : null, GD.tin]; gdThu();
a.kho = Object.keys(KHO);
console.log(JSON.stringify(a));
})().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""


class KiemTinh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.k = khoi(cls.app)

    def test_khong_tep_am_va_ghi_nguon(self):   # bảng 8 điều 8: 0 tệp / đường dẫn tạm; QĐ471, QĐ721 ghi nguồn
        for x in ("new Audio(", "blob:", "createObjectURL", "localStorage.", "sessionStorage"):
            self.assertNotIn(x, self.k, x)
        self.assertIn("// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/voice.js", self.k)
        self.assertEqual(self.k.count("TẠM"), 1)   # CPO (3): chữ chưa duyệt đánh dấu 01 chỗ
        self.assertIn("fetch('/api/giong/doc', {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json', 'X-IGM360': '1'", self.k)   # QĐ905: sau đó còn đầu báo người đang hiện (bài ban0129/test_t129a2_nguoi)
        self.assertNotIn("u.lang = 'vi-VN'", self.k)   # 0.11.2 T11-03 (QĐ793, CPO tự áp 09/12/2026 09:18): bỏ lùi giọng trình duyệt

    def test_gan_vao_man(self):   # QĐ430 tự đọc khi lượt xong; nút bấm; ngăn sau Mức dùng (QĐ694); hàng nút tc0110.js 376
        self.assertIn("boLuot(); if (e.loai === 'xong' && typeof gdTuDoc === 'function') gdTuDoc(e.tra_loi);   /* T10-10b QĐ430: công tắc bật → tự đọc */ "
                      "const pX = xongLuot(ds, e.tra_loi, gh);", self.app)
        self.assertIn("  else if (d.docTin) gdBam(d.docTin);", self.app)
        self.assertIn("else if (S.trang === '09' && S.tab === 'giongnoi' && 'gdgat' in d) { lvnGhi(GD.ky, gdBat() ? '0' : '1'); veGiongNoi(); }", self.app)
        self.assertIn("else if (S.trang === '09' && S.tab === 'giongnoi' && 'gdthu' in d) gdThu();", self.app)
        self.assertIn("else if (S.tab === 'giongnoi') { veGiongNoi(); await gdNap(); }", self.app)
        ngan = re.findall(r"\['(\w+)', '([\w-]+)', '([^']*)'\]", re.search(r"const NGAN_CD = \[(.*?)\];", self.app, re.S).group(1))
        self.assertEqual([x[0] for x in ngan], ["chung", "thongso", "thongbao", "mucdung", "giongnoi", "linhvat", "taikhoan", "capnhat", "ketkhoa"])
        self.assertEqual(ngan[4], ("giongnoi", "mic-vocal", "Giọng nói"))
        self.assertIn('<div data-s="tab:giongnoi" class="cot-doc" id="ngan-giongnoi"></div>', self.ix)
        ai = re.search(r"function ttAi\(x\) \{.*?\n\}", self.app, re.S).group(0)
        self.assertLess(ai.index("gtNut(x)"), ai.index("gdNut(x)"))
        self.assertLess(ai.index("gdNut(x)"), ai.index("tt-gian"))
        for k in ("mic-vocal", "play"):
            self.assertRegex(self.app, r"ICON(\['" + k + r"'\]|\." + k + r") = ICON(\['" + k + r"'\]|\." + k + r") \|\| svgLucide\('" + k + "'")

    def test_css_hang_nut(self):   # tc0110.js 376: Ghim, Nghe đọc sau Sao chép; điện thoại thêm 01 cột (SUA-C907 L3: không nút rơi hàng)
        self.assertIn(".tn.ai.mo .tn-meta .tt-nut.gd-nut{order:-2}", self.ix)
        self.assertIn(".tn.ai.mo .tn-meta .tt-nut.gt-nut,", self.ix)
        self.assertIn("{display:grid;grid-template-columns:auto auto auto auto minmax(0,1fr) auto;column-gap:4px;text-align:right}", self.ix)
        self.assertIn(":not(:has(.gd-nut)){grid-template-columns:auto auto auto minmax(0,1fr) auto}", self.ix)
        self.assertIn(":not(:has(.gt-nut)):not(:has(.gd-nut)){grid-template-columns:auto auto minmax(0,1fr) auto}", self.ix)
        self.assertIn(".tn-meta .gd-nut.dang{width:auto;", self.ix)
        self.assertIn("#app.mb #ngan-giongnoi .gd-o{flex:1;min-width:0;width:auto;height:44px}", self.ix)
        # CDO SOAT-T1010b: (1) điện thoại Dừng đọc chỉ icon (QĐ694 tc0110.js 24); (3) công tắc cùng hàng; (4) khe 08 cho ô chọn 360
        self.assertIn("#app.mb .tn-meta .gd-nut.dang .gd-chu{display:none}#app.mb .tn-meta .gd-nut.dang{padding:0}", self.ix)
        self.assertIn("#app.mb #ngan-giongnoi .cg-d>.cg-tt{flex:1 1 0}", self.ix)
        self.assertIn("#app.mb #ngan-giongnoi .gd-o{min-width:156px}", self.ix)   # QĐ779 + QĐ772 (đo trình duyệt: M33)
        # QĐ779 (anh 07/12/2026 "Chọn A"): bỏ thụt 42 – câu kiểm cũ ghi "margin-left:42px" đổi theo QĐ (kiemthu/AGENTS.md mục 3)
        self.assertIn("#app.mb #ngan-giongnoi .gd-tr{flex-basis:100%;gap:8px}", self.ix)
        self.assertNotIn("#ngan-giongnoi .gd-tr{flex-basis:100%;margin-left", self.ix)
        self.assertNotIn("TẠM (CPO 07/12/2026 cách B", self.ix)

    def test_nhan_du_phong_khong_ngat(self):   # CDO SOAT-T1010b (2), QĐ772: "Trợ lý AI" giữ 01 cụm
        self.assertIn("(x.nguon || 'Trợ\\u00a0lý\\u00a0AI'); };", self.app)


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_doc_cat_phat_lui_cong_tac_ngan(self):
        app = kn_node.doc("app.js")
        g6, g7, t11 = chu_that(app)
        chu = "const CHU_G1 = {'6': " + json.dumps(g6, ensure_ascii=False) + ", '7': " + json.dumps(g7, ensure_ascii=False) + "};\n" \
              + "const CHU_TC = {'11': " + json.dumps(t11, ensure_ascii=False) + "};\n"
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(NEN + chu + khoi(app) + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        a = json.loads(r.stdout)
        # cắt khúc (mã gốc _splitForLatency / _splitIntoChunks + cắt cứng)
        c = a["cat"]
        self.assertLessEqual(c["dai"][0], 160)
        self.assertTrue(all(0 < n <= 600 for n in c["dai"]), c["dai"])
        self.assertGreaterEqual(len(c["dai"]), 4)
        self.assertEqual(c["dau"], "Câu đầu tiên rất ngắn.")
        self.assertTrue(c["noi"])
        self.assertFalse(c["ma"])
        self.assertTrue(c["ban"] and c["bon"])
        self.assertLessEqual(a["phay"][0], 160)
        self.assertEqual(a["phay0"], ",")   # câu đầu dài → cắt ở dấu phẩy 20–160
        self.assertEqual(a["lien"], [160, 600, 540])   # chuỗi liền không khoảng trắng → cắt cứng ở trần
        self.assertEqual(a["rong"], [0, 0, 0])
        # phát: tải trước khúc kế; hợp đồng lời gọi T10-10a
        self.assertEqual(a["b1"], [2, ["mp3-0"], "t1"])
        self.assertEqual(a["b2"], [3, ["mp3-0", "mp3-1"]])
        b = a["b3"]
        self.assertEqual(len(b["goi"]), b["khuc"])
        for g in b["goi"]:
            self.assertEqual(g[:5], ["/api/giong/doc", "POST", "1", "application/json", ["chu"]])
            self.assertLessEqual(g[5], 600)
        self.assertTrue(b["chu"])
        self.assertEqual(b["phat"], ["mp3-%d" % i for i in range(b["khuc"])])
        self.assertEqual((b["tin"], b["noi"]), (None, 0))
        # 0.11.2 T11-03 (QĐ793, CPO tự áp 09/12/2026 09:18 – thay CPO bài bắt buộc 2 "lùi giọng trình duyệt"): khúc lỗi thử lại 01 lần
        # cùng giọng; vẫn lỗi → dừng + báo, 0 lần đọc bằng giọng trình duyệt
        self.assertEqual(a["c502"], {"goi": 3, "phat": ["mp3-0"], "noi": 0, "bao": 1, "tin": None})
        self.assertEqual(a["c502dau"], {"goi": 2, "phat": 0, "noi": 0, "bao": 1})
        # công tắc (CPO bài bắt buộc 1; mặc định bật; lưu theo máy)
        self.assertEqual(a["tat"], [0, 0, 0, None])
        self.assertEqual(a["nguoi"], 0)
        self.assertEqual(a["bat"], [True, "t1"])
        self.assertTrue(a["bat1"])
        self.assertEqual(a["lap"], [True, True, None])   # CDA 119: bật = 01 lần / lượt, vẽ lại / nối lại luồng không đọc lại
        self.assertEqual(a["lap_moi"], "t9")
        for ten in ("429", "mang", "giai"):   # CDA 119 + T11-03: 429 / mất mạng / giải mã lỗi 02 lần → dừng + báo, không giọng trình duyệt
            self.assertEqual(a["loi_khac"][ten], [3, ["mp3-0"], 0, 1, None], ten)
        self.assertEqual(a["l401"], ["01", "hethan", 0, 0, None])
        self.assertEqual(a["dung"], {"stop": True, "huy": 1, "phat": 1, "tin": None})
        self.assertEqual(a["bam"], [True, "t2"])
        self.assertIsNone(a["bam2"])
        # nút Nghe đọc / Dừng đọc (tc0110.js 376, 134)
        self.assertEqual(t11[6], "Nghe đọc")
        self.assertIn('aria-label="Nghe đọc"', a["nut"])
        self.assertIn('data-doc-tin="t1"', a["nut"])
        self.assertIn("[<svg speech/> var(--phu) 15]", a["nut"])
        self.assertNotIn(" dang", a["nut"])
        self.assertIn('aria-pressed="false"', a["nut"])
        self.assertIn('class="nut-ico nho tt-nut gd-nut dang"', a["nut_dang"])
        self.assertIn("[<svg square/> var(--xanh-chu) 15]", a["nut_dang"])
        self.assertIn('<span class="gd-chu">Dừng đọc</span>', a["nut_dang"])
        self.assertIn('aria-pressed="true"', a["nut_dang"])
        self.assertEqual(a["nut_rong"], ["", "", ""])
        # ngăn Cài đặt › Giọng nói (QĐ694 lv_cd.js 85–87; CPO (1), (3))
        self.assertEqual(a["nap"], [["/giong", None]])
        h = a["ngan_chu"]
        self.assertIn(g6[1], h)
        self.assertIn(g7[0], h)
        self.assertIn('data-gdgat role="switch" aria-checked="true"', h)
        self.assertIn('<option value="namminh" selected>Nam Minh · Nam</option>', h)
        self.assertIn('<option value="hoaimy">Hoài My · Nữ</option>', h)
        self.assertNotIn("disabled", h)
        self.assertIn("[<svg play/> var(--chu) 16]" + g6[4] + "</button>", h)
        self.assertNotIn("Chỉ tài khoản Chủ", h)
        self.assertNotIn(g6[3], h)   # Thử mic ở T10-12
        nv = a["ngan_nv"]
        self.assertIn('aria-label="' + g6[2] + '" disabled>', nv)
        self.assertIn("Chỉ tài khoản Chủ đổi giọng đọc<", nv)          # QĐ1091
        self.assertIn("data-gdthu", nv)
        self.assertIn('aria-checked="false"', a["ngan_tat"])
        self.assertEqual(a["doi"], [[["/giong", {"giong": "hoaimy"}]], "hoaimy"])
        self.assertEqual(a["doi_nv"], [1, True])   # máy chủ chặn 403 → báo lỗi
        self.assertEqual(a["so_nghe"], 1)   # CDA E24: 01 bộ nghe đổi ô chọn giọng
        self.assertEqual(a["ev_nv"], [])   # vai không phải Chủ đổi ô: 0 lời gọi
        self.assertEqual(a["ev_chu"], [["/giong", {"giong": "hoaimy"}]])
        d = a["ngan_doc"]   # CPO E23: tên giọng từ máy chủ đã thoát, không thành thẻ
        self.assertNotIn("<b>", d)
        self.assertIn('<option value="&lt;b>x&quot;y">&lt;b>x&quot;y</option>', d)
        self.assertEqual(a["thu"], [{"chu": "Xin chào, đây là giọng đọc câu trả lời.", "giong": "namminh"}, "#thu"])
        self.assertIsNone(a["thu2"])
        self.assertEqual(a["thu_chu"], a["thu"])
        self.assertEqual(a["kho"], [])



@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemMayChuThat(NenGiong):
    """Hợp đồng 02 đầu (QĐ738 (1)): khúc do giao diện cắt → máy chủ T10-10a thật (thư viện giọng giả, 0 lần gọi mạng)."""

    def test_moi_khuc_may_chu_nhan(self):
        chu = ("Tóm tắt doanh thu tuần. " + "Shopee tăng 12,5%, TikTok giảm 3% so với tuần trước do phí sàn 0.11.0 đổi. " * 25
               + "```python\nprint('bo qua')\n```\n" + "[xem báo cáo](https://example.com/bc) " + "chữ " * 400 + "Hết.")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "cat.js"
            p.write_text(khoi(kn_node.doc("app.js")) + "\nconsole.log(JSON.stringify(gdCat(" + json.dumps(chu, ensure_ascii=False) + ")));",
                         encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        ds = json.loads(r.stdout)
        self.assertGreaterEqual(len(ds), 5)
        for k in ds:
            rr = self.doc({"chu": k})
            self.assertEqual((rr.status_code, rr.headers["content-type"]), (200, "audio/mpeg"), (k[:40], rr.text[:200]))
        self.assertEqual(len(self.goi), len(ds))
        self.assertFalse(any("bo qua" in g["chu"] or "example.com" in g["chu"] for g in self.goi))
        g = self.api("nhanvien").get("/api/giong", headers=H)
        self.assertEqual(sorted(g.json()), ["ds", "giong"])   # đầu giao diện gdNap đọc đúng 02 khóa


if __name__ == "__main__":
    unittest.main()
