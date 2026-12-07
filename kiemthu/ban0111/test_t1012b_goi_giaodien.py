"""Bài kiểm 0.11.1 cụm ⑩ T10-12b – đường Cơ bản + Cài đặt › Giọng nói (phía trình duyệt).

Căn cứ:
- QĐ447, QĐ691 T2 "Cơ bản", T3 "Đang làm: {việc}", T5 câu báo chuyển đường; QĐ776 (Live bật mặc định, tự chuyển Cơ bản, không hộp hỏi,
  01 câu báo); QĐ775 (dòng lý do chỉ khi chưa bật được – bản vẽ 141.Ve_T1012_Lydo); QĐ693 (2); QĐ694 (1) G03, G05–G08 (Micro – Thử mic);
  QĐ186 "Mặc định"; QĐ782 (0.11.1 hiện lại mục "Gọi bằng giọng" ở menu linh vật); QĐ787 (gửi tin gần nhất khi gọi + câu báo TẠM).
- CPO TRA-HOI-T1012b (1) A: "Cách gọi" = công tắc P01 goi_giong_live, chỉ Chủ đổi (máy chủ 403), người khác thấy 02 nút khóa; Chủ chọn
  Cơ bản → không dòng lý do, bấm Gọi vào thẳng Cơ bản, không câu T5. (2) giữ ô chọn giọng. (3) + SUA-TRA-T1012b-3: thanh gọi Cơ bản lúc AI
  làm – có bước công cụ "Đang làm: {việc}", chưa có bước "Đang làm việc" (TẠM).
- CPO TRA-KQ-GIONG-T1012b: nhãn giọng "Tên · Nữ / Nam" theo bảng giới tính mã nguồn bên thứ ba (QĐ471), giọng ngoài bảng chỉ tên; ô trống
  "Mặc định".
Trình duyệt giả trong node (nhận dạng giọng, micro, đọc câu trả lời) – 0 mạng, 0 micro thật.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0111.test_t1012a_goi_giaodien import NEN, khoi

BAO_787 = ("Tiếng nói và các tin gần nhất của cuộc trò chuyện được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi, kể cả khi "
           "cuộc trò chuyện đang dùng AI hãng khác; phần mềm không lưu tiếng.")
T5 = "ChatGPT Live chưa mở được, cuộc gọi chuyển sang đường Cơ bản."
NB = " "

THEM = r"""
const CHU_G1 = {'6': ["Giọng nói", "Đọc câu trả lời", "Giọng đọc", "Thử mic", "Thử loa"]};
const CHU_G3 = {'1': ["Bật mic / Tắt mic", "Gọi bằng giọng"]};
CHU_HD.micChan = 'Trình duyệt chưa cho dùng micro';
ICON.mic = '<svg mic/>'; ICON.square = '<svg square/>'; ICON['circle-alert'] = '<svg alert/>';
const icCg = k => '[ic ' + k + ']';
const cum = s => esc(s);
const cau = s => s;
const laChuTk = () => D.vaiTro === 'chu';
const huTen = t => ({WebSearch: 'Tra web'})[t] || 'Dùng công cụ';
const LUOT = {id: null};
const GD = {tin: null, daTu: null}; const DOC = []; let DOC_RES = null; let DUNG = 0;
const gdDoc = (id, chu) => { DOC.push([id, chu]); GD.tin = id; return new Promise(r => { DOC_RES = () => { GD.tin = null; r(); }; }); };
const gdDung = () => { DUNG++; GD.tin = null; };
const GUI = []; let GUI_LUOT = 'l1', GUI_LOI = false;
const guiTin = async chu => { GUI.push(chu); if (GUI_LOI) throw new Error('loi'); LUOT.id = GUI_LUOT; };
const NGAN = {isConnected: true, offsetParent: {}, innerHTML: '', BARS: [], querySelectorAll() { return this.BARS; }};
let VG = 0; const veGiongNoi = () => { VG++; NGAN.innerHTML = goiCdHtml(); };
const _gid = document.getElementById; document.getElementById = id => (id === 'ngan-giongnoi' ? NGAN : _gid(id));
const RS = [];
globalThis.SpeechRecognition = class { constructor() { this.bd = 0; this.huy = 0; RS.push(this); } start() { this.bd++; }
  abort() { this.huy++; setTimeout(() => this.onend && this.onend(), 0); } };
const kq = (chu, xong) => ({resultIndex: 0, results: [Object.assign([{transcript: chu}], {isFinal: xong})]});
"""

CA = r"""
(async () => {
const a = {};
const tt = () => DOM.bar ? [DOM.bar.dataset.st, DOM.bar.kids['.tt'].textContent] : null;
const _api = api; let CT = {bat: true}, GI = {giong: null, ds: ['marin', 'aube', 'juniper', '<x>']};
api = async (d, t) => { if (d === '/giong/goi/congtac') { API.push([d, t === undefined ? null : t]); if (t) CT = {bat: t.bat}; return CT; }
  if (d === '/giong/goi/giong') { API.push([d, t === undefined ? null : t]); if (t) GI.giong = t.giong || null; return GI; }
  return _api(d, t); };
// 1. Live chưa dùng được (hết hạn mức) nhưng có nhận dạng giọng → nút vẫn hiện; bấm → Cơ bản, 01 câu T5, 0 hộp hỏi, 0 WebRTC
TT = {duoc_bat: false, nguon: null, ly_do: 'het_luot'}; await goiNapTT();
a.nut = DOM.goi.hidden; XN.length = 0; BAO.length = 0;
goiBam(); const r1 = RS[0];
a.vao = {xn: XN.length, bao: BAO.slice(), coban: GOI.c && GOI.c.coban, tt: tt(), may: DOM.barHtml.match(/<b class="may">([^<]*)<\/b>/)[1], pc: PCS.length,
  r: [r1.lang, r1.continuous, r1.interimResults, r1.bd], nut_an: DOM.goi.hidden};
// 2. nói: chữ tạm hiện nhạt; chốt câu → lượt trò chuyện thường; thanh "Đang làm việc"
r1.onresult(kq('Tỷ giá <MYR>', false)); a.nhap = DOM.nhap.innerHTML;
r1.onresult(kq('Tỷ giá MYR', true)); r1.onend(); await ngu();
a.gui = [GUI.slice(), tt(), DOM.nhap.innerHTML, RS.length];
// 3. bước công cụ → "Đang làm: Tra web"; sự kiện khác cuộc gọi không đổi
goiSauLuot({loai: 'buoc', ten: 'WebSearch'}); a.buoc = tt(); goiSauLuot({loai: 'chu', them: 'x'}); a.chu = tt();
// 4. xong → đọc câu trả lời (tự đọc bỏ qua tin này), "AI đang nói"; đọc xong → nghe tiếp
LUOT.id = null; goiSauLuot({loai: 'xong', tra_loi: {id: 'a1', vai: 'ai', noidung: 'Dạ 5.876 đồng'}});
a.doc = [DOC.slice(), GD.daTu, tt(), RS.length]; DOC_RES(); await ngu(); a.nghe_lai = [tt(), RS.length, RS[1].bd];
// 5. im lặng (0 câu) → nghe lại sau 250 ms; lỗi lượt (không có câu trả lời) → nghe tiếp
RS[1].onend(); a.im = RS.length; await cho(300); a.im_sau = RS.length;
RS[2].onresult(kq('Thêm', true)); RS[2].onend(); await ngu(); goiSauLuot({loai: 'loi'}); await ngu(); a.loi_luot = [tt(), RS.length];
// không mở được lượt (guiTin lỗi) → nghe lại
LUOT.id = null; GUI_LOI = true; RS[3].onresult(kq('Lỗi', true)); RS[3].onend(); await ngu(); await ngu(); a.gui_loi = [tt(), RS.length]; GUI_LOI = false;
// 6. Tắt mic: thôi nghe (hủy nhận dạng), "Mic đang tắt"; Bật mic: nghe tiếp
const r4 = RS[4]; goiMic(); await ngu(); a.tat = [tt(), r4.huy, RS.length]; goiMic(); a.bat = [tt(), RS.length];
// 7. Cúp trong lúc đang đọc: dừng đọc, hủy nhận dạng, 0 lời gác máy chủ, 0 vẽ lại cuộc
const r5 = RS[5]; r5.onresult(kq('Cúp', true)); r5.onend(); await ngu(); goiSauLuot({loai: 'xong', tra_loi: {id: 'a2', vai: 'ai', noidung: 'Dạ'}});
FETCH.length = 0; MOHT.length = 0; const d0 = DUNG; goiCup(); await ngu(); DOC_RES(); await ngu();
a.cup = [DUNG - d0, FETCH.length, MOHT.length, !!DOM.bar, GOI.c, DOM.goi.hidden, RS.length];
// 8. trình duyệt chặn micro khi nghe → cúp + câu QĐ569
BAO.length = 0; goiBam(); const r6 = RS[RS.length - 1]; r6.onerror({error: 'not-allowed'}); r6.onend(); a.chan = [BAO.slice(), GOI.c, !!DOM.bar];
// 9. Chủ đã chọn Cơ bản (chu_tat) → vào thẳng, 0 câu báo
TT = {duoc_bat: false, nguon: null, ly_do: 'chu_tat'}; await goiNapTT(); BAO.length = 0; goiBam(); a.chu_tat = [BAO.length, GOI.c && GOI.c.coban, XN.length]; goiCup(); await ngu();
// 10. Live bật được: bắt tay lỗi → tự chuyển Cơ bản + T5, 0 vẽ lại cuộc; mất kết nối máy chủ → chỉ báo lỗi
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null}; await goiNapTT(); XN.length = 0; goiBam(); a.live_xn = XN.length;
const e1 = new Error('dung_co_ban'); e1.ma = 'dung_co_ban'; e1.status = 503; LOI_GOI = e1; BAO.length = 0; MOHT.length = 0;
await XN.cb(); await ngu(); a.lui = [BAO.slice(), GOI.c && GOI.c.coban, MOHT.length, DOM.barHtml.match(/<b class="may">([^<]*)<\/b>/)[1]]; goiCup(); await ngu();
const e2 = new Error('Mất kết nối máy chủ'); e2.matKetNoi = true; LOI_GOI = e2; BAO.length = 0; await goiBatDau(); await ngu(); a.mat = [BAO.slice(), GOI.c]; LOI_GOI = null;
// đường nối hỏng trước khi thông → Cơ bản; hỏng sau khi đã thông → chỉ cúp
BAO.length = 0; await goiBatDau(); await ngu(); let pc = PCS[PCS.length - 1]; pc.connectionState = 'failed'; pc.onconnectionstatechange(); await ngu();
a.hong_dau = [BAO.slice(), GOI.c && GOI.c.coban]; goiCup(); await ngu();
BAO.length = 0; await goiBatDau(); await ngu(); pc = PCS[PCS.length - 1]; pc.connectionState = 'connected'; pc.onconnectionstatechange();
pc.connectionState = 'failed'; pc.onconnectionstatechange(); await ngu(); a.hong_sau = [BAO.length, GOI.c];
// 11. Cài đặt › Giọng nói – Chủ, Live bật được
D.vaiTro = 'chu'; TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null}; API.length = 0; await goiCdNap();
a.cd_chu = NGAN.innerHTML; a.cd_api = API.map(x => x[0]);
TT = {duoc_bat: false, nguon: null, ly_do: 'het_luot'}; await goiNapTT(); veGiongNoi(); a.cd_lydo = NGAN.innerHTML;
GOI_CD.giong = 'onyx'; veGiongNoi(); a.cd_giong_ngoai = NGAN.innerHTML; GOI_CD.giong = null;
// Chủ chọn Cơ bản: ghi công tắc, nạp lại trạng thái; 0 ô giọng, 0 dòng lý do
API.length = 0; TT = {duoc_bat: false, nguon: null, ly_do: 'chu_tat'}; await goiCdLive(false); a.cb = [API.map(x => x.slice()), GOI_CD.bat, NGAN.innerHTML];
await goiCdLive(false); a.cb_lap = API.length;   // bấm lại nút đang chọn: 0 lời gọi
await goiCdLive(true); a.lv = [API[API.length - 2], GOI_CD.bat];
// đổi giọng
API.length = 0; await goiCdGiong('marin'); a.giong = [API.slice(), GOI_CD.giong, /<option value="marin" selected>/.test(NGAN.innerHTML)];
// 12. nhân viên: 02 nút + ô giọng khóa; bấm không gọi máy chủ
D.vaiTro = 'nhanvien'; veGiongNoi(); a.nv = NGAN.innerHTML; API.length = 0; await goiCdLive(false); a.nv_api = API.length;
// 13. Thử mic: Đang nghe… + 08 vạch + Dừng thử; bấm lại → nhả micro; micro bị chặn → khối báo QĐ569 + G08
const t0 = TRACKS.length; await goiThuMic(); a.thu = [NGAN.innerHTML, MICGOI[MICGOI.length - 1]];
await goiThuMic(); a.thu_dung = [TRACKS[t0].stopped, GOI_CD.thu, NGAN.innerHTML.includes('Dừng thử')];
MICLOI = true; await goiThuMic(); a.thu_chan = NGAN.innerHTML; MICLOI = false;
// 14. trình duyệt không có nhận dạng giọng + Live không dùng được → nút ẩn
TT = {duoc_bat: false, nguon: null, ly_do: 'het_luot'}; const SR = globalThis.SpeechRecognition; delete globalThis.SpeechRecognition; await goiNapTT();
a.khong_nhan = DOM.goi.hidden; globalThis.SpeechRecognition = SR;
// 15. QĐ703 (a): đã có dòng F04 bắt đầu cuộc gọi (bao false) → Gọi vào thẳng, 0 câu báo; bao true / thiếu khóa → câu báo;
// bắt tay xong → bao false (lần sau vào thẳng)
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null, bao: false}; await goiNapTT(); XN.length = 0; goiBam(); await ngu();
a.bao_f = [XN.length, !!GOI.c, !!(GOI.c && GOI.c.coban)]; goiCup(); await ngu();
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null, bao: true}; await goiNapTT(); XN.length = 0; goiBam(); a.bao_t = [XN.length, GOI.c];
await XN.cb(); await ngu(); a.bao_sau = GOI.tt.bao; goiCup(); await ngu();
TT = {duoc_bat: true, nguon: 'chatgpt_02', ly_do: null}; await goiNapTT(); XN.length = 0; goiBam(); a.bao_thieu = XN.length;
console.log(JSON.stringify(a)); process.exit(0);
})().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""


class KiemTinh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.k = khoi(cls.app)

    def test_chu(self):   # QĐ691 T2, T3, T5 đã duyệt; lamViec TẠM (SUA-TRA-T1012b-3); QĐ787 câu báo TẠM; CHU_G1['5'] giữ nguyên
        m = dict(re.findall(r"(\w+): '([^']*)'", re.search(r"const CHU_GOI_CB = \{(.*?)\};", self.k, re.S).group(1)))
        self.assertEqual(m, {"may": "Cơ bản", "lam": "Đang làm: {việc}", "bao": T5, "lamViec": "Đang làm việc"})
        self.assertIn("lamViec TẠM", self.k)
        self.assertIn("  bao: '" + BAO_787 + "',", self.k)
        self.assertIn("'5': [\"Tiếng nói được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi; phần mềm không lưu tiếng.\"],", self.app)
        self.assertNotIn("CHU_G1['5']", self.k)

    def test_lydo_theo_ban_ve(self):   # bản vẽ 141 gn_t1012.js LYDO: 05 mã, chữ TẠM, cụm không ngắt dòng
        m = re.search(r"const GOI_LYDO = \{(.*?)\};", self.k, re.S).group(1)
        self.assertEqual(re.findall(r"^\s*(\w+):", m, re.M), ["chua_dang_nhap", "codex_cu", "het_luot", "chu_tat", "nguon_khong_ho_tro"])
        self.assertIn("TẠM L1–L5", self.k)

    def test_gioi_tinh_giong(self):   # TRA-KQ-GIONG-T1012b: bảng giới tính (QĐ471, ghi nguồn), 0 tiêu đề nhóm
        nu = "juniper maple sol vale marin coral sage shimmer nova".split()
        nam = "arbor breeze cove ember spruce cedar ash ballad echo verse fable onyx".split()
        m = dict(re.findall(r"(\w+): '([fm])'", re.search(r"const GOI_GIOI = \{(.*?)\};", self.k, re.S).group(1)))
        self.assertEqual(m, {**{k: "f" for k in nu}, **{k: "m" for k in nam}})
        self.assertIn("dashboard/voice-catalog.js GIOI, tenDep", self.k)
        self.assertNotIn("<optgroup", self.k)
        song = (kn_node.GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        self.assertIn("0.11.1 cụm 10 T10-12b", song)
        for x in ("ja" + "vis", "localStorage", "new Audio("):
            self.assertNotIn(x, self.k, x)

    def test_gan_vao_man(self):   # Cài đặt › Giọng nói nạp + vẽ dòng gọi; theoLuot báo cuộc gọi; menu linh vật hiện lại (QĐ782); CSS
        self.assertIn("+ (typeof goiCdHtml === 'function' ? goiCdHtml() : '');", self.app)
        self.assertIn("if (S.tab === 'giongnoi' && typeof goiCdNap === 'function') await goiCdNap();", self.app)
        self.assertIn("if (typeof goiSauLuot === 'function') goiSauLuot(e);", self.app)
        self.assertIn("const LVM_AN = new Set();", self.app)
        self.assertIn("else if (x.ma === 'goi_giong') { await ve08(); if (!GOI.tt) await goiNapTT(); goiBam(); }", self.app)
        for x in ('.goi-thanh[data-st="ketnoi"] .goi-dot,.goi-thanh[data-st="lam"] .goi-dot{background:var(--xem)}',
                  "#ngan-giongnoi .lv-mic{display:flex;align-items:center;gap:8px;flex:none;justify-content:flex-end}",
                  "#ngan-giongnoi .lv-muc{display:flex;gap:3px;align-items:flex-end;height:20px}",
                  "#ngan-giongnoi .lv-muc b{width:4px;border-radius:2px;background:var(--dat)}",
                  "#ngan-giongnoi .lv-muc b.t{background:var(--ke)}",
                  "#ngan-giongnoi .lv-moi{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--chu)}",
                  "#ngan-giongnoi .lv-bao{display:flex;gap:8px;align-items:flex-start;font-size:13px;line-height:18px;color:var(--chu);"
                  "padding:10px 12px;border:1px solid var(--ke);border-radius:8px;margin-top:8px}",
                  "#ngan-giongnoi .lv-con{padding:0 8px 12px 46px;border-top:0!important}"):
            self.assertIn(x, self.ix)
        i = self.ix.index("/* 0.11.1 T10-12b")
        self.assertNotIn("border-left", self.ix[i:self.ix.index("lv-con{", i)])   # QĐ575


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_coban_caidat(self):
        app = kn_node.doc("app.js")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(NEN + THEM + khoi(app) + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        a = json.loads(r.stdout)
        # 1. vào Cơ bản
        self.assertFalse(a["nut"])
        v = a["vao"]
        self.assertEqual((v["xn"], v["bao"], v["coban"], v["tt"], v["may"], v["pc"], v["nut_an"]),
                         (0, [[T5, "thongtin"]], True, ["nghe", "Đang nghe"], "Cơ bản", 0, True))
        self.assertEqual(v["r"], ["vi-VN", False, True, 1])
        # 2. nói → lượt thường
        self.assertEqual(a["nhap"], '<div class="tn toi"><div class="tn-noi nhap">Tỷ giá &lt;MYR&gt;</div></div>')
        self.assertEqual(a["gui"], [["Tỷ giá MYR"], ["lam", "Đang làm việc"], "", 1])
        # 3. bước công cụ
        self.assertEqual(a["buoc"], ["lam", "Đang làm: Tra web"])
        self.assertEqual(a["chu"], ["lam", "Đang làm: Tra web"])
        # 4. đọc rồi nghe tiếp
        self.assertEqual(a["doc"], [[["a1", "Dạ 5.876 đồng"]], "a1", ["noi", "AI đang nói"], 1])
        self.assertEqual(a["nghe_lai"], [["nghe", "Đang nghe"], 2, 1])
        # 5. im lặng, lỗi lượt, không mở được lượt
        self.assertEqual((a["im"], a["im_sau"]), (2, 3))
        self.assertEqual(a["loi_luot"], [["nghe", "Đang nghe"], 4])
        self.assertEqual(a["gui_loi"], [["nghe", "Đang nghe"], 5])
        # 6. tắt / bật mic
        self.assertEqual(a["tat"], [["tat", "Mic đang tắt"], 1, 5])
        self.assertEqual(a["bat"], [["nghe", "Đang nghe"], 6])
        # 7. cúp khi đang đọc
        self.assertEqual(a["cup"], [1, 0, 0, False, None, False, 6])
        # 8. micro bị chặn
        self.assertEqual(a["chan"], [[[T5, "thongtin"], ["Trình duyệt chưa cho dùng micro", "loi"]], None, False])
        # 9. Chủ đã chọn Cơ bản
        self.assertEqual(a["chu_tat"], [0, True, 0])
        # 10. lùi từ Live
        self.assertEqual(a["live_xn"], 1)
        # 15. QĐ703 (a) – khóa bao
        self.assertEqual(a["bao_f"], [0, True, False])
        self.assertEqual(a["bao_t"], [1, None])
        self.assertIs(a["bao_sau"], False)
        self.assertEqual(a["bao_thieu"], 1)
        self.assertEqual(a["lui"], [[[T5, "thongtin"]], True, 0, "Cơ bản"])
        self.assertEqual(a["mat"], [[["Mất kết nối máy chủ", "loi"]], None])
        self.assertEqual(a["hong_dau"], [[[T5, "thongtin"]], True])
        self.assertEqual(a["hong_sau"], [0, None])
        # 11. Cài đặt – Chủ
        h = a["cd_chu"]
        self.assertEqual(sorted(a["cd_api"]), ["/giong/goi/congtac", "/giong/goi/giong", "/giong/goi/trangthai"])
        for x in ('[ic audio-lines]<span class="cg-tt">Gọi bằng giọng<span class="cg-pt">' + BAO_787 + "</span></span>",
                  '<span class="cg-seg" role="radiogroup" aria-label="Cách gọi">',
                  '<button type="button" class="cg-sg on" role="radio" aria-checked="true" data-goilive="1">ChatGPT Live</button>',
                  '<button type="button" class="cg-sg" role="radio" aria-checked="false" data-goilive="0">Cơ bản</button>',
                  '<div class="cg-d lv-con"><span class="cg-tt">Giọng khi gọi</span>',
                  '<select class="o-nhap gd-o" data-goigiong aria-label="Giọng khi gọi">',
                  '<option value="" selected>Mặc định</option><option value="marin">Marin · Nữ</option><option value="aube">Aube</option>'
                  '<option value="juniper">Juniper · Nữ</option><option value="&lt;x&gt;">&lt;x&gt;</option></select>',
                  '[ic mic]<span class="cg-tt">Micro<span class="cg-pt">Tiếng nói được gửi tới dịch vụ nhận dạng giọng nói của trình duyệt',
                  '<button type="button" class="btn btn-phu" data-goithu aria-pressed="false">[<svg mic/> var(--chu) 16]Thử mic</button>'):
            self.assertIn(x, h)
        self.assertNotIn("data-goilydo", h)                                   # QĐ775: bật được → không dòng lý do
        self.assertNotIn("disabled", h)
        self.assertIn('<span class="cg-pt" data-goilydo="het_luot">Đang dùng đường' + NB + "Cơ" + NB + "bản. Gói" + NB + "ChatGPT đang hết hạn"
                      + NB + "mức; ChatGPT" + NB + "Live dùng lại khi gói mở lại.</span>", a["cd_lydo"])
        self.assertIn('<option value="onyx" selected>Onyx · Nam</option><option value="marin">', a["cd_giong_ngoai"])   # giọng đã lưu ngoài danh sách
        api_cb, bat, hcb = a["cb"]
        self.assertEqual((api_cb[0], bat), (["/giong/goi/congtac", {"bat": False}], False))
        self.assertIn("/giong/goi/trangthai", [x[0] for x in api_cb])
        self.assertIn('class="cg-sg on" role="radio" aria-checked="true" data-goilive="0">Cơ bản', hcb)
        self.assertIn('<span class="cg-pt">Nói vào micro, AI trả lời bằng giọng đọc ở trên.</span>', hcb)
        self.assertNotIn("data-goigiong", hcb)
        self.assertNotIn("data-goilydo", hcb)                                 # TRA-HOI-T1012b (1) A
        self.assertEqual(a["cb_lap"], len(api_cb))
        self.assertEqual(a["lv"], [["/giong/goi/congtac", {"bat": True}], True])
        self.assertEqual(a["giong"], [[["/giong/goi/giong", {"giong": "marin"}]], "marin", True])
        # 12. nhân viên
        self.assertEqual(a["nv"].count(" disabled"), 3)
        self.assertEqual(a["nv_api"], 0)
        # 13. Thử mic
        th, mic = a["thu"]
        self.assertEqual(mic, {"audio": True})
        self.assertIn('<span class="lv-moi" role="status">[<svg mic/> var(--dat) 16]Đang nghe…<span class="lv-muc" aria-hidden="true">', th)
        self.assertEqual(th.count('<b class="t" style="height:'), 8)
        self.assertIn('aria-pressed="true">[<svg square/> var(--chu) 16]Dừng thử</button>', th)
        self.assertEqual(a["thu_dung"], [True, None, False])
        self.assertIn('<div class="lv-bao" role="alert">[<svg alert/> var(--canh) 16]<span>Trình duyệt chưa cho dùng micro. Bấm biểu tượng ổ khóa'
                      " cạnh địa chỉ trang, chọn Cho phép micro, rồi bấm Thử mic.</span></div>", a["thu_chan"])
        # 14. không có đường nào
        self.assertTrue(a["khong_nhan"])


if __name__ == "__main__":
    unittest.main()
