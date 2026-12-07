"""Bài kiểm 0.11.1 cụm ⑩ T10-12a – gọi giọng ChatGPT Live phía trình duyệt (WebRTC).

Căn cứ:
- QĐ446 ChatGPT Live; QĐ691 bản vẽ 68.Banve_Trochuyen_0110 tc0110.js 107–160 (nút tròn audio-lines sau nút micro; thanh gọi
  chấm · "ChatGPT Live" · trạng thái · giờ · "Tắt mic" / "Bật mic" · "Cúp máy" phone-off màu --canh; điện thoại ẩn tên đường và chữ
  nút, nút 44); chữ T1–T4 đã duyệt; QĐ568 (5) câu báo "Tiếng nói được gửi thẳng tới OpenAI…" trước khi gọi; QĐ569 "Trình duyệt
  chưa cho dùng micro".
- QĐ787 (0.11.1 T10-12b): câu báo trước khi gọi đổi sang câu TẠM "Tiếng nói và các tin gần nhất…" (gửi tin gần nhất khi bắt đầu gọi); QĐ776:
  bắt tay lỗi / đường nối hỏng trước khi thông → tự chuyển Cơ bản (bài T10-12b) – trình duyệt giả ở đây không có nhận dạng giọng nên
  không có đường lùi, hành vi Live giữ nguyên.
- HC-C10-6 (CPO áp như mã gốc, Tasklist 07/12/2026 13:50): lời 02 bên thành tin trò chuyện thường, 0 dấu "từ cuộc gọi".
- DINHCHINH-T1012a + TRA-DINHCHINH-T1012a (CPO 07/12/2026): dòng nguồn theo QĐ189 "Hãng · Công cụ · Mô hình", mô hình theo QĐ186
  (công cụ báo → đã gửi → "Mặc định"): app-server không báo mô hình giọng, IGM360 không gửi → tin AI mohinh, mohinh_bao trống, 0 tên
  ghi cứng, 0 chữ mới.
- Hợp đồng 02 đầu với T10-11b: POST /api/giong/goi {sdp, hoithoai_id} → {cuoc_id, sdp}; POST …/{cuoc_id}/ketthuc {} kèm X-IGM360;
  GET …/{cuoc_id}/sukien: chu {vai, chu, xong, tin_id?, luc?; tin AI đã chốt + nguon_id, mohinh, mohinh_bao} · hoithoai · ket_thuc.
Trình duyệt giả trong node (RTCPeerConnection, micro, EventSource, AudioContext) – 0 mạng, 0 micro thật. Bài máy chủ đi đường thật
qua app-server giả của T10-11b.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0111.test_t1011b_goi_batay import NenLive
from maychu.hethong.giong import goi

KHOI_A, KHOI_B = "// <GOIGIONG>", "// </GOIGIONG>"
CHU_DUYET = {"nut": "Gọi bằng giọng", "goi": "Gọi", "live": "ChatGPT Live", "ketnoi": "Đang kết nối", "nghe": "Đang nghe",
             "noi": "AI đang nói", "tat": "Mic đang tắt", "nolai": "Đang nối lại", "tatMic": "Tắt mic", "batMic": "Bật mic",
             "cup": "Cúp máy",
             "bao": "Tiếng nói và các tin gần nhất của cuộc trò chuyện được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi, kể cả khi "
                    "cuộc trò chuyện đang dùng AI hãng khác; phần mềm không lưu tiếng."}   # QĐ787 (TẠM) thay câu QĐ568 (5)


def khoi(app):
    i = app.index(KHOI_A)
    return app[i:app.index(KHOI_B, i) + len(KHOI_B)]


def khoi_a(app):   # phần T10-12a của khối (trước phần T10-12b)
    k = khoi(app)
    return k[:k.index("// T10-12b –")]


NEN = r"""
globalThis.window = globalThis;
const NGHE = {}, NGHE_W = {};
globalThis.addEventListener = (t, f) => { (NGHE_W[t] = NGHE_W[t] || []).push(f); };
class E { constructor(at) { this.at = at || {}; this.hidden = false; this.innerHTML = ''; this.textContent = ''; this.dataset = {}; this.kids = {}; this.cls = new Set();
    this.classList = {toggle: (c, b) => { if (b) this.cls.add(c); else this.cls.delete(c); }, contains: c => this.cls.has(c)}; }
  setAttribute(k, v) { this.at[k] = String(v); } getAttribute(k) { return k in this.at ? this.at[k] : null; } hasAttribute(k) { return k in this.at; }
  querySelector(q) { return this.kids[q] || null; } remove() { if (DOM.bar === this) DOM.bar = null; } }
const DOM = {mic: new E({'data-mic': ''}), nhapO: new E(), hc: new E(), ds: new E(), goi: null, bar: null, nhap: null, goiPos: null, barHtml: ''};
DOM.mic.insertAdjacentHTML = (pos, h) => { DOM.goiPos = pos; DOM.goi = new E({'data-goi': ''}); DOM.goi.hidden = / hidden>/.test(h); DOM.goi.html = h; };
DOM.nhapO.insertAdjacentHTML = (pos, h) => { DOM.barPos = pos; DOM.barHtml = h; const b = DOM.bar = new E({id: 'goi-thanh'});
  b.kids['.tt'] = new E(); b.kids['.gio'] = new E(); b.kids['[data-goimic]'] = new E({'data-goimic': ''}); };
DOM.hc.insertAdjacentHTML = (pos, h) => { DOM.nhapPos = pos; DOM.nhap = new E({id: 'goi-nhap'}); };
let MB = false;
const AUDIO = [];
const document = {
  querySelector(q) { return {'[data-mic]': DOM.mic, '[data-goi]': DOM.goi, '#p08 .tc-nhap': DOM.nhapO, '#goi-thanh .gio': DOM.bar && DOM.bar.kids['.gio']}[q]
    || (q === '#app.mb' && MB ? {} : null); },
  getElementById(id) { return {'goi-thanh': DOM.bar, 'goi-nhap': DOM.nhap, 'hc-ds': DOM.hc, 'ds-tin': DOM.ds}[id] || null; },
  createElement(t) { const a = {tag: t, at: {}, srcObject: null, setAttribute(k, v) { this.at[k] = v; }, play() { this.choi = (this.choi || 0) + 1; return Promise.resolve(); },
    pause() { this.dung = true; }}; AUDIO.push(a); return a; },
  addEventListener(t, f) { (NGHE[t] = NGHE[t] || []).push(f); }};
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const ICON = {'audio-lines': '<svg audio-lines/>'};
const icoMau = (s, mau, co) => '[' + s + ' ' + mau + ' ' + co + ']';
const CHU_HD = {micChan: 'Trình duyệt chưa cho dùng micro'};
const micCo = w => !!(w && (w.SpeechRecognition || w.webkitSpeechRecognition));   // T10-12b: trình duyệt giả không có nhận dạng giọng
const D = {htId: null, tin: []}; const S = {tc: 'rong'}; let VE = 0; const ve = () => { VE++; };
const CU = {theo: true}; const cuonDay = () => {};
const TIEUDE = {textContent: ''}; const $ = q => (q === '#tc-tieude' ? TIEUDE : null);
const BAO = []; const bao = (m, l) => BAO.push([m, l]);
const XN = []; const xacnhan = (tieu, chu, nut, cb, ico) => { XN.push([tieu, chu, nut, ico]); XN.cb = cb; };
const VT = []; const veTin = (ds, giu) => { D.tin = ds; VT.push(giu); };
const MOHT = []; const moHt = id => { MOHT.push(id); return Promise.resolve(); };
let NDS = 0; const napDsHt = async () => { NDS++; };
let TT = null, LOI_TT = false, LOI_GOI = null, CHO = false, CHO_RES = null, SO = 0;
const API = [];
async function api(duong, than) { API.push([duong, than === undefined ? null : than]);
  if (duong === '/giong/goi/trangthai') { if (LOI_TT) { const e = new Error('loi'); e.status = 500; throw e; } return TT; }
  if (duong === '/giong/goi') { if (LOI_GOI) throw LOI_GOI; if (CHO) return new Promise(r => { CHO_RES = r; });
    SO++; return {cuoc_id: 'c' + SO, sdp: 'v=0 answer ' + SO}; }
  if (duong.startsWith('/trochuyen/')) return {tieude: 'Tỷ giá MYR'};
  return {}; }
const FETCH = []; globalThis.fetch = async (url, o) => { FETCH.push({url, o}); return {ok: true, status: 200}; };
let LEVEL = 0; const ACS = [];
globalThis.AudioContext = class { constructor() { this.dong = false; ACS.push(this); } resume() { return Promise.resolve(); } close() { this.dong = true; return Promise.resolve(); }
  createAnalyser() { return {fftSize: 0, getFloatTimeDomainData(b) { b.fill(LEVEL); }}; } createMediaStreamSource() { return {connect() {}}; } };
const TRACKS = [];
const taoLuong = () => { const t = {enabled: true, stopped: false, stop() { this.stopped = true; }}; TRACKS.push(t); return {getAudioTracks: () => [t], getTracks: () => [t]}; };
let MICLOI = false; const MICGOI = [];
Object.defineProperty(globalThis, 'navigator', {value: {mediaDevices: {getUserMedia: async c => { MICGOI.push(c);
  if (MICLOI) { const e = new Error('chặn'); e.name = 'NotAllowedError'; throw e; } return taoLuong(); }}}, configurable: true, writable: true});
globalThis.MediaStream = class { constructor(t) { this.t = t; } };
const PCS = [];
globalThis.RTCPeerConnection = class { constructor() { this.tr = []; this.kenh = []; this.iceGatheringState = 'complete'; this.connectionState = 'new'; this.dong = false; PCS.push(this); }
  addTransceiver(k, o) { this.tr.push([k, o]); return {sender: {replaceTrack: async t => { this.thay = t; }}}; }
  createDataChannel(n) { this.kenh.push(n); return {}; }
  async createOffer() { return {type: 'offer', sdp: 'v=0 offer'}; }
  async setLocalDescription(d) { this.localDescription = d; }
  async setRemoteDescription(d) { this.remote = d; }
  close() { this.dong = true; } };
const ES = []; globalThis.EventSource = class { constructor(u) { this.url = u; this.readyState = 1; ES.push(this); } close() { this.readyState = 2; } };
const ngu = async (n = 8) => { for (let i = 0; i < n; i++) await new Promise(r => setTimeout(r, 0)); };
const cho = ms => new Promise(r => setTimeout(r, ms));
"""

CA = r"""
(async () => {
const a = {};
const tt = () => DOM.bar ? [DOM.bar.dataset.st, DOM.bar.kids['.tt'].textContent] : null;
// 1. nút gọi: sau nút micro; ẩn khi máy chủ chưa bật / trình duyệt không có WebRTC / đọc trạng thái lỗi
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null}; await goiNapTT();
a.nut = {pos: DOM.goiPos, an: DOM.goi.hidden, nhan: DOM.goi.at['aria-label'], tieu: DOM.goi.title, ico: DOM.goi.innerHTML, html: DOM.goi.html};
TT = {duoc_bat: false, nguon: null, ly_do: 'chu_tat'}; await goiNapTT(); a.nut_tat = DOM.goi.hidden;
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null}; const R = globalThis.RTCPeerConnection; delete globalThis.RTCPeerConnection; goiVeNut();
a.nut_khong_rtc = DOM.goi.hidden; globalThis.RTCPeerConnection = R;
LOI_TT = true; await goiNapTT(); a.nut_loi = DOM.goi.hidden; LOI_TT = false; await goiNapTT();
// 2. bấm nút (bộ nghe click) → câu báo QĐ568 (5) trước, chưa xin micro
NGHE.click[0]({target: {closest: () => DOM.goi}});
a.xn = XN.map(x => x.slice()); a.mic_truoc = MICGOI.length;
// 3. bấm Gọi → micro → RTCPeerConnection → POST → answer → luồng sự kiện
const p = XN.cb(); a.ketnoi = tt(); a.thanh_truoc = DOM.barPos; await p; await ngu();
const pc = PCS[0];
a.bat = {mic: MICGOI[0], tr: pc.tr, thay: pc.thay === TRACKS[0], kenh: pc.kenh, post: API.filter(x => x[0] === '/giong/goi'), remote: pc.remote,
  es: ES.map(e => e.url), nut_an: DOM.goi.hidden, tt: tt(), audio: AUDIO.length, ac: ACS.length, html: DOM.barHtml};
pc.connectionState = 'connected'; pc.onconnectionstatechange(); a.noi1 = tt();
pc.ontrack({streams: [{id: 'xa'}], track: {}}); await ngu(); a.am = [AUDIO[0].srcObject && AUDIO[0].srcObject.id, AUDIO[0].choi, AUDIO[0].at.playsinline];
LEVEL = 0.05; await cho(140); a.noi2 = tt(); LEVEL = 0; await cho(160); a.noi_giu = tt(); await cho(500); a.noi3 = tt();
// 4. Tắt mic / Bật mic: track còn, chỉ tắt; nút đổi chữ, aria-pressed
NGHE.click[0]({target: {closest: () => DOM.bar.kids['[data-goimic]']}});
const m = DOM.bar.kids['[data-goimic]']; a.tat = [TRACKS[0].enabled, TRACKS[0].stopped, tt(), m.at['aria-pressed'], m.at['aria-label'], m.innerHTML];
goiMic(); a.bat_lai = [TRACKS[0].enabled, tt(), m.at['aria-pressed'], m.at['aria-label'], m.innerHTML];
// 5. rớt mạng → Đang nối lại (chấm vàng như Đang kết nối); nối lại → Đang nghe
pc.connectionState = 'disconnected'; pc.onconnectionstatechange(); a.nolai = tt(); pc.connectionState = 'connected'; pc.onconnectionstatechange();
MB = true; goiVe(); a.dt = DOM.bar.cls.has('dt'); MB = false; goiVe();
a.gio = DOM.bar.kids['.gio'].textContent;
// 6. sự kiện: câu đầu ở cuộc mới → cuộc vừa tạo; chữ nháp; câu chốt thành tin thường
const es = ES[0], day = d => es.onmessage({data: JSON.stringify(d)});
day({so: 1, loai: 'hoithoai', hoithoai_id: 'h1'}); await ngu();
a.ht = [D.htId, API.some(x => x[0] === '/trochuyen/h1?gioihan=1'), TIEUDE.textContent, NDS];
day({so: 2, loai: 'chu', vai: 'nguoi', chu: 'Tỷ giá <MYR>', xong: false}); a.nhap1 = [DOM.nhapPos, DOM.nhap.innerHTML, S.tc];
day({so: 3, loai: 'chu', vai: 'nguoi', chu: 'Tỷ giá MYR hôm nay?', xong: true, tin_id: 'n1', luc: '2026-12-07 15:00:00'});
a.chot1 = [D.tin.map(x => [x.id, x.vai, x.noidung, x.luc, x.trangthai]), DOM.nhap.innerHTML];
day({so: 4, loai: 'chu', vai: 'ai', chu: 'Dạ', xong: false}); a.nhap2 = DOM.nhap.innerHTML;
day({so: 5, loai: 'chu', vai: 'ai', chu: 'Dạ 5.876 đồng', xong: true, tin_id: 'a1', luc: '2026-12-07 15:00:02', nguon_id: 'g1', mohinh: null, mohinh_bao: null});
a.chot2 = [D.tin[1], DOM.nhap.innerHTML];
day({so: 6, loai: 'chu', vai: 'ai', chu: 'Tin không lưu được', xong: true}); a.khong_tin = D.tin.length;
// đang xem cuộc khác: không chèn tin, không hiện nháp vào cuộc đó
D.htId = 'h2'; const n0 = D.tin.length; day({so: 7, loai: 'chu', vai: 'ai', chu: 'x', xong: true, tin_id: 'a2'}); day({so: 8, loai: 'chu', vai: 'nguoi', chu: 'y', xong: false});
a.khac = [D.tin.length === n0, DOM.nhap.innerHTML]; D.htId = 'h1'; day({so: 9, loai: 'chu', vai: 'nguoi', chu: '', xong: true});
// 7. Cúp máy (bộ nghe click): báo máy chủ gác, nhả micro, đóng đường nối, luồng; vẽ lại cuộc bằng tin đã lưu
FETCH.length = 0; NGHE.click[0]({target: {closest: () => ({hasAttribute: k => k === 'data-goicup'})}}); await ngu();
a.cup = {fetch: FETCH.map(f => [f.url, f.o.method, f.o.headers['X-IGM360'], f.o.headers['Content-Type'], f.o.body, f.o.credentials, f.o.keepalive]),
  track: TRACKS[0].stopped, pc: pc.dong, es: es.readyState, thanh: DOM.bar, nut_an: DOM.goi.hidden, moht: MOHT.slice(), am: AUDIO[0].srcObject, ac: ACS[0].dong,
  goi: GOI.c, nhap: DOM.nhap.innerHTML};
const nt = D.tin.length; day({so: 10, loai: 'chu', vai: 'ai', chu: 'muộn', xong: true, tin_id: 'a9'}); a.sau_cup = D.tin.length === nt;
// 8. máy chủ kết thúc (ket_thuc) → không gửi gác lại; cuộc có sẵn gửi đúng hoithoai_id
API.length = 0; goiBam(); await XN.cb(); await ngu(); FETCH.length = 0;
ES[1].onmessage({data: JSON.stringify({so: 1, loai: 'ket_thuc', ly_do: 'ngat'})}); await ngu();
a.ket = [API.find(x => x[0] === '/giong/goi')[1].hoithoai_id, FETCH.length, !!DOM.bar, PCS[1].dong, TRACKS[1].stopped];
// luồng sự kiện đóng hẳn (máy chủ khởi động lại) → dọn, báo gác
await goiBatDau(); await ngu(); FETCH.length = 0; ES[2].readyState = 2; ES[2].onerror(); await ngu();
a.es_dong = [FETCH.map(f => f.url), !!DOM.bar, GOI.c];
// 9. trình duyệt chặn micro → câu QĐ569, 0 lời gọi máy chủ, 0 thanh
MICLOI = true; BAO.length = 0; API.length = 0; await goiBatDau(); await ngu();
a.micchan = [BAO.slice(), API.length, !!DOM.bar, GOI.c, ACS[ACS.length - 1].dong]; MICLOI = false;
// 10. lỗi bắt tay (503 dung_co_ban) → dọn sạch, chưa có cuộc nên 0 lời gác; 0 câu báo ở T10-12a (đường lùi: T10-12b)
const e1 = new Error('dung_co_ban'); e1.ma = 'dung_co_ban'; e1.status = 503; LOI_GOI = e1; FETCH.length = 0; BAO.length = 0;
await goiBatDau(); await ngu(); const pl = PCS[PCS.length - 1];
a.loi = [FETCH.length, pl.dong, TRACKS[TRACKS.length - 1].stopped, !!DOM.bar, GOI.c, BAO.length, DOM.goi.hidden];
const e2 = new Error('Mất kết nối máy chủ'); e2.matKetNoi = true; LOI_GOI = e2; await goiBatDau(); await ngu(); a.mat = BAO.slice(); LOI_GOI = null;
// 11. cúp trong lúc bắt tay → máy chủ trả cuộc sau đó vẫn được gác, không mở luồng
CHO = true; const nes = ES.length; const p2 = goiBatDau(); await ngu(); goiCup(); FETCH.length = 0; CHO_RES({cuoc_id: 'c7', sdp: 'v=0 a7'}); await p2; await ngu();
a.cup_som = [FETCH.map(f => f.url), ES.length === nes, PCS[PCS.length - 1].remote === undefined, GOI.c]; CHO = false;
// 12. đóng trang khi đang gọi → gác bằng keepalive; đường nối hỏng hẳn → cúp
await goiBatDau(); await ngu(); FETCH.length = 0; NGHE_W.pagehide[0](); a.pagehide = FETCH.map(f => [f.url, f.o.keepalive, f.o.headers['X-IGM360']]);
FETCH.length = 0; const pf = PCS[PCS.length - 1]; pf.connectionState = 'failed'; pf.onconnectionstatechange(); await ngu();
a.failed = [FETCH.map(f => f.url), !!DOM.bar, GOI.c, pf.dong];
// 13. đang gọi thì bấm lại không mở cuộc thứ 02
await goiBatDau(); await ngu(); const np = PCS.length; XN.length = 0; goiBam(); await goiBatDau(); a.mot = [PCS.length === np, XN.length]; goiCup();
console.log(JSON.stringify(a)); process.exit(0);
})().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""


class KiemTinh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.k = khoi(cls.app)

    def test_chu_da_duyet(self):   # QĐ691 T1–T4 chữ chép nguyên; câu báo QĐ787 TẠM (01 chỗ) – phần T10-12a 0 TẠM khác
        m = re.search(r"const CHU_GOI = \{(.*?)\};", self.k, re.S).group(1)
        chu = dict(re.findall(r"(\w+): '([^']*)'", m))
        self.assertEqual(chu, CHU_DUYET)
        self.assertEqual(khoi_a(self.app).count("TẠM"), 1)
        self.assertIn("// bao TẠM (QĐ787", khoi_a(self.app))

    def test_nhan_nguon_theo_qd189(self):   # DINHCHINH-T1012a: tin AI qua nhanTraLoi; 0 nhãn "ChatGPT Live" / "Cơ bản" ở dòng nguồn
        ka = khoi_a(self.app)
        self.assertEqual(ka.count("'ChatGPT Live'"), 1)                  # chỉ tên đường trên thanh gọi (T2)
        self.assertNotIn("'Cơ bản'", ka)                                  # tên đường Cơ bản ở CHU_GOI_CB (T10-12b)
        self.assertNotIn("x.nguon =", self.k)
        self.assertNotIn("gpt-live", self.k)                                 # 0 tên mô hình ghi cứng (QĐ186)
        self.assertIn("const mhThucDung = x => x.mohinh_bao || x.mohinh || null;", self.app)
        self.assertIn("return n ? tenLoai(n) + ' · ' + (mh ? tenMh(mh, n.id, n, true) : 'Mặc định')", self.app)

    def test_khong_tep_am_ghi_nguon(self):   # giữ CSP: 0 tệp âm / đường dẫn tạm / lưu trình duyệt; QĐ471, QĐ721 ghi nguồn
        for x in ("new Audio(", "blob:", "createObjectURL", "localStorage", "sessionStorage", "WebSocket", "ja" + "vis"):
            self.assertNotIn(x, self.k, x)
        self.assertIn("// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):", self.k)
        self.assertIn("createDataChannel('oai-events')", self.k)
        song = (kn_node.GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        self.assertIn("0.11.1 cụm 10 T10-12a", song)

    def test_gan_vao_man(self):   # trạng thái nạp khi mở Trò chuyện AI; bộ nghe click 01 lần; CSS thanh gọi theo bản vẽ
        self.assertIn("if (typeof goiNapTT === 'function') goiNapTT();", self.app)
        self.assertEqual(self.app.count(KHOI_A), 1)
        for x in (".goi-thanh{display:flex;align-items:center;gap:10px;border:1px solid var(--ke);border-radius:12px;background:var(--khoi);",
                  '.goi-thanh[data-st="noi"] .goi-dot{background:var(--xanh-chu);box-shadow:0 0 0 4px rgba(var(--xanh-rgb),.18)}',
                  ".goi-nut.cup{color:var(--canh);border-color:var(--canh)}",
                  ".goi-thanh.dt .may,.goi-thanh.dt .nhan{display:none}",
                  ".goi-thanh.dt .goi-nut{width:44px;height:44px;padding:0;justify-content:center}",
                  "#goi-nhap .tn-noi.nhap{color:var(--phu)}"):
            self.assertIn(x, self.ix)
        self.assertNotIn("border-left", self.ix[self.ix.index("/* 0.11.1 T10-12a"):self.ix.index("#goi-nhap .tn-noi.nhap")])   # QĐ575


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_goi_giaodien(self):
        app = kn_node.doc("app.js")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(NEN + khoi(app) + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        a = json.loads(r.stdout)
        # 1. nút
        n = a["nut"]
        self.assertEqual((n["pos"], n["an"], n["nhan"], n["tieu"]), ("afterend", False, "Gọi bằng giọng", "Gọi bằng giọng"))
        self.assertEqual(n["ico"], "[<svg audio-lines/> var(--phu) 18]")
        self.assertIn('class="mic-tron nut-goi" data-goi', n["html"])
        self.assertTrue(a["nut_tat"] and a["nut_khong_rtc"] and a["nut_loi"])
        # 2. câu báo trước khi gọi, chưa xin micro
        self.assertEqual(a["xn"], [["Gọi bằng giọng", CHU_DUYET["bao"], "Gọi", "audio-lines"]])
        self.assertEqual(a["mic_truoc"], 0)
        # 3. bắt tay
        self.assertEqual(a["ketnoi"], ["ketnoi", "Đang kết nối"])
        self.assertEqual(a["thanh_truoc"], "beforebegin")
        b = a["bat"]
        self.assertEqual(b["mic"], {"audio": {"echoCancellation": True, "noiseSuppression": True, "autoGainControl": True, "channelCount": 1}})
        self.assertEqual(b["tr"], [["audio", {"direction": "sendrecv"}]])
        self.assertTrue(b["thay"])
        self.assertEqual(b["kenh"], ["oai-events"])
        self.assertEqual(b["post"], [["/giong/goi", {"sdp": "v=0 offer", "hoithoai_id": None}]])
        self.assertEqual(b["remote"], {"type": "answer", "sdp": "v=0 answer 1"})
        self.assertEqual(b["es"], ["/api/giong/goi/c1/sukien"])
        self.assertTrue(b["nut_an"])
        self.assertEqual((b["audio"], b["ac"]), (1, 1))
        for x in ('<b class="may">ChatGPT Live</b>', 'role="status"', 'data-goicup aria-label="Cúp máy"', "[" + "<svg", "var(--canh) 16]",
                  '<span class="nhan">Cúp máy</span>'):
            self.assertIn(x, b["html"])
        self.assertEqual(a["noi1"], ["nghe", "Đang nghe"])
        self.assertEqual(a["am"], ["xa", 1, ""])
        self.assertEqual(a["noi2"], ["noi", "AI đang nói"])
        self.assertEqual(a["noi_giu"], ["noi", "AI đang nói"])   # giữ 400 ms sau lúc im
        self.assertEqual(a["noi3"], ["nghe", "Đang nghe"])
        # 4. tắt / bật mic
        t = a["tat"]
        self.assertEqual(t[:5], [False, False, ["tat", "Mic đang tắt"], "true", "Bật mic"])
        self.assertIn('<span class="nhan">Bật mic</span>', t[5])
        bl = a["bat_lai"]
        self.assertEqual(bl[:4], [True, ["nghe", "Đang nghe"], "false", "Tắt mic"])
        self.assertIn('<span class="nhan">Tắt mic</span>', bl[4])
        # 5. nối lại, điện thoại, giờ
        self.assertEqual(a["nolai"], ["ketnoi", "Đang nối lại"])
        self.assertTrue(a["dt"])
        self.assertRegex(a["gio"], r"^\d\d:\d\d$")
        # 6. sự kiện → tin thường
        self.assertEqual(a["ht"], ["h1", True, "Tỷ giá MYR", 1])
        self.assertEqual(a["nhap1"][0], "afterend")
        self.assertEqual(a["nhap1"][1], '<div class="tn toi"><div class="tn-noi nhap">Tỷ giá &lt;MYR&gt;</div></div>')
        self.assertEqual(a["nhap1"][2], "co")
        self.assertEqual(a["chot1"], [[["n1", "nguoi", "Tỷ giá MYR hôm nay?", "2026-12-07 15:00:00", "xong"]], ""])
        self.assertEqual(a["nhap2"], '<div class="tn ai"><div class="tn-noi"><p>Dạ</p></div></div>')
        ai, nhap = a["chot2"]
        self.assertEqual(ai, {"id": "a1", "vai": "ai", "noidung": "Dạ 5.876 đồng", "luc": "2026-12-07 15:00:02", "trangthai": "xong",
                              "phu": {"nguon_id": "g1"}, "nguon_id": "g1", "mohinh": None, "mohinh_bao": None, "camxuc": None, "ghim": False})
        self.assertEqual(nhap, "")
        self.assertEqual(a["khong_tin"], 2)                     # máy chủ ghi lỗi (không tin_id) → không chèn tin giả
        self.assertEqual(a["khac"], [True, ""])
        # 7. cúp máy
        c = a["cup"]
        self.assertEqual(c["fetch"], [["/api/giong/goi/c1/ketthuc", "POST", "1", "application/json", "{}", "same-origin", False]])
        self.assertTrue(c["track"] and c["pc"] and c["ac"])
        self.assertEqual((c["es"], c["thanh"], c["nut_an"], c["am"], c["goi"], c["nhap"]), (2, None, False, None, None, ""))
        self.assertEqual(c["moht"], ["h1"])
        self.assertTrue(a["sau_cup"])
        # 8. máy chủ kết thúc
        self.assertEqual(a["ket"], ["h1", 0, False, True, True])
        self.assertEqual(a["es_dong"], [["/api/giong/goi/c3/ketthuc"], False, None])
        # 9. micro bị chặn
        self.assertEqual(a["micchan"], [[["Trình duyệt chưa cho dùng micro", "loi"]], 0, False, None, True])
        # 10. lỗi bắt tay
        self.assertEqual(a["loi"], [0, True, True, False, None, 0, False])
        self.assertEqual(a["mat"], [["Mất kết nối máy chủ", "loi"]])
        # 11. cúp sớm
        self.assertEqual(a["cup_som"], [["/api/giong/goi/c7/ketthuc"], True, True, None])
        # 12. đóng trang, hỏng hẳn
        self.assertEqual(a["pagehide"], [["/api/giong/goi/c4/ketthuc", True, "1"]])
        self.assertEqual(a["failed"], [["/api/giong/goi/c4/ketthuc"], False, None, True])
        # 13. 01 cuộc / trang
        self.assertEqual(a["mot"], [True, 0])


class KiemMayChu(NenLive):   # hợp đồng 02 đầu: sự kiện câu AI đã chốt mang nguồn + mô hình trống (QĐ186), câu người không
    def test_su_kien_nguon(self):
        ht = self.cuoc_tc()
        kq = self.goi_(ht)
        c = goi.lay_cuoc(kq["cuoc_id"], self.ng)
        self.phat(self.noi("user", "Tỷ giá MYR"), self.noi("assistant", "Dạ 5.876 đồng"), self.noi("assistant", delta="Còn "))
        self.assertTrue(self.cho(lambda: len([e for e in c.doi(0, 0.1) if e.get("xong")]) == 2
                                 and any(e.get("chu") == "Còn" for e in c.doi(0, 0.1))))
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        xong = [e for e in c.doi(0, 0.1) if e["loai"] == "chu" and e["xong"]]
        nguon = self.sql("SELECT id FROM nguon_ai", tep="Viecnen")[0][0]
        luc = dict(self.sql("SELECT id, luc FROM tinnhan"))
        self.assertEqual(len(xong), 3)                                             # người · AI done · AI bộ đệm khi gác
        self.assertEqual(set(xong[0]), {"so", "loai", "vai", "chu", "xong", "tin_id", "luc"})
        for e in xong[1:]:
            self.assertEqual((e["vai"], e["nguon_id"], e["mohinh"], e["mohinh_bao"]), ("ai", nguon, None, None))
        for e in xong:
            self.assertEqual(e["luc"], luc[e["tin_id"]])
        self.assertEqual(xong[2]["chu"], "Còn")


if __name__ == "__main__":
    unittest.main()
