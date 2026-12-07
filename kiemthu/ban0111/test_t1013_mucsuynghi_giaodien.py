"""Bài kiểm 0.11.1 cụm 10 T10-13 – mức suy nghĩ theo loại việc, phía giao diện (T08; QĐ441, QĐ546 (5), QĐ777 – bản vẽ CDO
125.Ve_Dot3 VD3_02 bố cục A; CPO TRA-HOI-T1013 (1) B, (2)).

- Màn Mô hình AI, bảng "Mô hình mặc định theo loại việc": cột "Mức suy nghĩ" giữa Mô hình và Nguồn; chip + hộp "Mức suy nghĩ"
  dùng lại của ô nhập (mucHop); chân hộp TẠM "Áp cho loại việc này · {nguồn}"; không "Trả lời nhanh"; dòng chưa đặt hiện mức
  mặc định của mô hình; nguồn không có thang / dòng việc nền chạy Codex → chip mờ "Theo hãng" (CPO (1) B).
- Chọn nấc → POST /api/mohinh/mucsuynghi {loai_viec, muc}; hiện ngay, lỗi thì trả lại + hộp báo.
- Chip ô nhập Trò chuyện: chưa chọn mức cuộc → mức loại việc Trò chuyện AI > mặc định của mô hình (CPO (2), CDA D4).
Chạy bằng node, dữ liệu giả (SỐ MẪU), 0 máy chủ.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import test_p20_thutu_nguon as p20

CO_NODE = p20.CO_NODE
TAM_T08 = "Áp cho loại việc này"


def doc(ten):
    return p20.doc(ten)


def cat(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i)]


def khoi_muclv(js):
    i = js.index("// <MUCLV> ")
    return js[i:js.index("// </MUCLV>", i) + len("// </MUCLV>")]


def chu_tc(js):
    i = js.index("const CHU_TC = {")
    return js[i:js.index("\n};\n", i) + 4]


def phan_hd(js):   # MUC_CHU, CHU_HD, mucTen, HD, mucDang, mucChon, hdChon, mucHop (khối <HANGDUOI>)
    return cat(js, "const MUC_CHU = {", "function hmHop(")


def chay_node(ma):
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([p20.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


CL = ["low", "medium", "high", "xhigh", "max"]
# SỐ MẪU: nhóm Claude (chính), ChatGPT; mô hình Opus (05 nấc, mặc định Vừa), gpt-x (Codex: minimal → high, mặc định medium)
NHOM = [{"nhom": "goi_claude", "nguon_id": "n1", "chinh": True,
         "mohinh": [{"khoa": "goi_claude|opus", "ma": "opus", "muc": CL, "muc_macdinh": "medium"}]},
        {"nhom": "goi_chatgpt", "nguon_id": "n3", "chinh": False,
         "mohinh": [{"khoa": "goi_chatgpt|gpt-x", "ma": "gpt-x", "muc": ["minimal", "low", "medium", "high"], "muc_macdinh": "medium"}]},
        {"nhom": "khoa_anthropic", "nguon_id": "k1", "chinh": False, "mohinh": [{"khoa": "khoa_anthropic|m", "ma": "m", "muc": [], "muc_macdinh": None}]}]

DUNG = """
const NB = '\\u00a0'; const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const ICON = new Proxy({}, {get: (o, k) => typeof k === 'string' ? '<svg ' + k + '/>' : undefined}); const icoMau = s => s;
const NHOM = __NHOM__; let MD = {};   // MD[lv] = khóa mô hình đặt cho loại việc (giả macdinh_ct)
const timMh = k => { for (const g of NHOM) { const m = g.mohinh.find(x => x.khoa === k); if (m) return {g, m}; } return null; };
const nhomMh = n => NHOM.find(g => g.nhom === n) || null;
const mdLoai = lv => !MD[lv] ? null : MD[lv].includes('|') && MD[lv].split('|')[1] ? timMh(MD[lv]) : {g: nhomMh(MD[lv].split('|')[0]), m: null};
const nhomChinh = () => NHOM.find(g => g.chinh);
const timNguon = id => ({id, ten: id}); const tenNguon = n => 'Nguồn ' + n.id;
const D = {md: null, mucLv: {}, htId: null, mucMoi: null, tcMuc: {}, dsmh: {nhom: NHOM}}; const S = {};
const BAO = [], API = []; let API_LOI = null, API_TRA = null;
const api = async (d, t) => { API.push([d, t === undefined ? null : t]); if (API_LOI) throw new Error(API_LOI); return API_TRA; };
const bao = (t, l) => BAO.push([t, l]); const cau = s => s;
const EL = {}; const $ = q => EL[q] || null; const veMoHinh = () => { VE.push('13'); }; const VE = [];
let CHON_CHAT = null; const dangChonChat = () => CHON_CHAT || {g: nhomChinh(), m: null};
const hdKeo = () => {};
function oEl() { return {hidden: true, innerHTML: '', insertAdjacentHTML() {}}; }
const document = {getElementById: () => ({}), querySelector: () => null, addEventListener() {}};
"""


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemBang(unittest.TestCase):   # bảng loại việc màn 13 (khung bài p20)
    @classmethod
    def setUpClass(cls):
        js = doc("app.js")
        cls.app = js
        sau = (chu_tc(js) + "\nconst NB = '\\u00a0'; const TT_THU = [];\n" + phan_hd(js) + "\n" + khoi_muclv(js) + "\n"
               "const nhomChinh = () => ({nhom: 'goi_claude', nguon_id: 'n2'}); const timNguon = id => NGUON_GOC.find(n => n.id === id);\n"
               "const a = {}; veMoHinh(); a.bang = $('#ds-mohinh').innerHTML;\n"
               "D.mucLv = {dexuat: 'high', trochuyen: 'none'}; MDLV.mo = 'dexuat'; veMoHinh(); a.mo = $('#ds-mohinh').innerHTML;\n"
               "console.log(JSON.stringify(a));")
        cls.kq = p20.chay(sau, js)

    def hang(self, h):
        return re.findall(r'<div class="hang" style="[^"]*">(.*?)</button></div>(?=<div class="hang"|$)', h)

    def test_cot_giua_mo_hinh_va_nguon(self):   # QĐ777: cột "Mức suy nghĩ" giữa Mô hình và Nguồn
        b = self.kq["bang"]
        self.assertIn('style="grid-template-columns:1.3fr 1fr 0.9fr 1fr 70px"><span>Loại việc</span><span>Mô hình</span><span>Mức suy nghĩ</span>'
                      '<span>Nguồn</span><span></span></div>', b)
        hang = self.hang(b)
        self.assertEqual(len(hang), 3)
        for h in hang:
            self.assertLess(h.index('data-l="Mô hình"'), h.index('data-l="Mức suy nghĩ"'))
            self.assertLess(h.index('data-l="Mức suy nghĩ"'), h.index('data-l="Nguồn"'))
            self.assertEqual(h.count("data-lvmuc="), 1)

    def test_chua_dat_mac_dinh(self):   # dòng chưa đặt: mức mặc định của mô hình (mô hình chưa rõ → "Theo hãng", hộp vẫn mở được)
        tc = [h for h in self.hang(self.kq["bang"]) if "Trò chuyện AI" in h][0]
        self.assertIn('<button type="button" class="mh-nut muc-nut" data-lvmuc="trochuyen" aria-expanded="false" aria-label="Mức suy nghĩ: Theo hãng">', tc)
        self.assertNotIn("muc-noi", self.kq["bang"])

    def test_mo_hop(self):   # chip + hộp đã duyệt; chân hộp TẠM; 0 "Trả lời nhanh"; mức đặt ở dòng hiện, mức lạ bỏ
        m = self.kq["mo"]
        self.assertIn('data-lvmuc="dexuat" aria-expanded="true" aria-label="Mức suy nghĩ: Cao">Cao', m)
        self.assertEqual(m.count('class="tc-noi muc-noi"'), 1)
        hop = m[m.index('class="tc-noi muc-noi"'):]
        self.assertIn('data-lvtruc="dexuat"', hop)
        self.assertEqual(hop.count('data-lv="dexuat" data-lvnac="'), 5)
        self.assertNotIn("data-mucnac", m)
        self.assertNotIn("data-muctruc", m)
        self.assertNotIn("data-nhanh", m)
        self.assertIn('<div class="t12 phu">' + TAM_T08 + " · Claude · Code · Tài khoản 2</div>", hop)
        self.assertIn('class="muc-nac on" style="left:50%" data-lv="dexuat" data-lvnac="high"', hop)
        self.assertIn('aria-label="Mức suy nghĩ: Theo hãng"', [h for h in self.hang(m) if "Trò chuyện AI" in h][0])   # "none" bỏ

    def test_chu_tam_01_cho(self):   # 01 chữ TẠM mới (T08-1), ghi 01 chỗ
        self.assertEqual(self.app.count("TẠM T08-1"), 1)
        self.assertIn("const CHU_MDLV = {ap: '" + TAM_T08 + "'};   // TẠM T08-1", self.app)

    def test_css(self):   # bản vẽ A: hộp mở dưới chip, canh phải; điện thoại rộng theo thẻ dòng
        ix = doc("index.html")
        for x in ("#ds-mohinh{overflow:visible;container-type:inline-size}",   # SUA-T1013: thêm container (khổ 900 / 768 thành thẻ) ".mdlv-o{position:relative;display:inline-flex}",
                  ".mdlv-o .muc-noi{top:calc(100% + 6px);bottom:auto;left:auto;right:0;text-align:left;font-weight:400}",
                  ".mb #ds-mohinh .hang{position:relative;align-items:start}", ".mb .mdlv-o .muc-noi{left:16px;right:16px;width:auto;max-width:none}"):
            self.assertIn(x, ix)


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemHanhVi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = doc("app.js")
        nen = (DUNG.replace("__NOHM__", "").replace("__NHOM__", json.dumps(NHOM, ensure_ascii=False)) + chu_tc(js) + "\nconst TT_THU = [];\n"
               + phan_hd(js) + "\n" + cat(js, "function veHangDuoi() {", "function hdKeo(") + "\n" + khoi_muclv(js) + "\n")
        kich = """
(async () => {
const a = {};
// mdlvMh: thang theo nguồn
MD = {dexuat: 'goi_claude|opus', baocaosang: 'goi_chatgpt|gpt-x', trochuyen: 'goi_chatgpt|gpt-x', viecnen_chung: 'khoa_anthropic|m'};
const t = k => { const x = mdlvMh(k); return [x.nac, x.md]; };
a.claude = t('dexuat'); a.codex_nen = t('baocaosang'); a.codex_tc = t('trochuyen'); a.khoa = t('viecnen_chung');
a.theo_chung = t('trichvanban');   // việc nền chưa đặt riêng → theo Việc nền chung (khóa API, không thang)
MD = {}; a.chinh = t('dexuat');    // chưa đặt gì → nguồn chính, Claude mặc định của nguồn: 05 nấc, mặc định chưa rõ
MD = {dexuat: 'goi_chatgpt|'}; a.codex_md = t('dexuat');
// ô mức: Codex việc nền → mờ "Theo hãng", không mở hộp
MD = {baocaosang: 'goi_chatgpt|gpt-x', dexuat: 'goi_claude|opus'}; a.o_codex = mdlvO('baocaosang');
D.mucLv = {dexuat: 'xhigh'}; a.o_dat = mdlvO('dexuat');
D.mucLv = {dexuat: 'minimal'}; a.o_la = mdlvO('dexuat');   // mức không có trong thang → mặc định mô hình
// chọn nấc: hiện ngay, máy chủ trả bảng
D.md = {}; EL['#ds-mohinh'] = {}; D.mucLv = {}; API_TRA = {muc: {dexuat: 'high', trochuyen: 'low'}}; const p = mdlvChon('dexuat', 'high'); a.ngay = {...D.mucLv}; await p;
a.chon = [API.slice(), D.mucLv, VE.length > 0];
API.length = 0; API_LOI = 'Lỗi máy chủ'; const cu = {...D.mucLv}; await mdlvChon('dexuat', 'max'); a.loi = [D.mucLv, BAO.slice(), JSON.stringify(cu) === JSON.stringify(D.mucLv)]; API_LOI = null;
await mdlvNap(); a.nap = [API[API.length - 1], D.mucLv];
// chip ô nhập (CPO (2)): chưa chọn mức cuộc → mức loại việc Trò chuyện AI > mặc định
EL['#muc-chat'] = oEl(); EL['#hm-chat'] = oEl(); const chip = () => EL['#muc-chat'].innerHTML.match(/aria-label="Mức suy nghĩ: ([^"]*)"/)[1];
CHON_CHAT = timMh('goi_claude|opus'); D.mucLv = {trochuyen: 'high'}; veHangDuoi(); a.chip_lv = chip();
D.mucMoi = 'low'; veHangDuoi(); a.chip_cuoc = chip(); D.mucMoi = null;
D.mucLv = {trochuyen: 'minimal'}; veHangDuoi(); a.chip_la = chip();
D.mucLv = {}; veHangDuoi(); a.chip_md = chip();
D.mucLv = {trochuyen: 'xhigh'}; HD.mo = 'muc'; veHangDuoi(); const h = EL['#muc-chat'].innerHTML; HD.mo = null;
a.hop_chat = [/class="muc-nac on"[^>]*data-mucnac="xhigh"/.test(h), h.includes('Áp cho cuộc trò chuyện này'), h.includes('data-lvnac')];
console.log(JSON.stringify(a)); })().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""
        cls.a = chay_node(nen + kich)

    def test_thang_theo_nguon(self):   # QĐ441; CPO TRA-HOI-T1013 (1) B
        a = self.a
        self.assertEqual(a["claude"], [CL, "medium"])
        self.assertEqual(a["codex_nen"], [[], "medium"])                # việc nền chạy Codex → không thang
        self.assertEqual(a["codex_tc"], [["minimal", "low", "medium", "high"], "medium"])   # Trò chuyện Codex (app-server) có thang
        self.assertEqual(a["khoa"], [[], None])
        self.assertEqual(a["theo_chung"], [[], None])
        self.assertEqual(a["chinh"], [CL, None])
        self.assertEqual(a["codex_md"], [[], None])

    def test_o_muc(self):
        self.assertIn('data-lvmuc="baocaosang" aria-disabled="true" title="Mô hình này chưa báo các mức suy nghĩ. AI chạy theo mức của hãng."'
                      ' aria-label="Mức suy nghĩ: Theo hãng">Theo hãng', self.a["o_codex"])
        self.assertIn('aria-label="Mức suy nghĩ: Rất cao">Rất cao', self.a["o_dat"])
        self.assertIn('aria-label="Mức suy nghĩ: Vừa">Vừa', self.a["o_la"])

    def test_chon_luu(self):
        a = self.a
        self.assertEqual(a["ngay"], {"dexuat": "high"})                              # hiện ngay
        self.assertEqual(a["chon"], [[["/mohinh/mucsuynghi", {"loai_viec": "dexuat", "muc": "high"}]], {"dexuat": "high", "trochuyen": "low"}, True])
        self.assertEqual(a["loi"][1], [["Lỗi máy chủ", "loi"]])
        self.assertTrue(a["loi"][2])                                                 # lỗi → trả lại bảng cũ
        self.assertEqual(a["nap"][0], ["/mohinh/mucsuynghi", None])

    def test_chip_o_nhap_muc_thuc_dung(self):   # CPO TRA-HOI-T1013 (2), CDA D4
        a = self.a
        self.assertEqual(a["chip_lv"], "Cao")
        self.assertEqual(a["chip_cuoc"], "Thấp")
        self.assertEqual(a["chip_la"], "Vừa")
        self.assertEqual(a["chip_md"], "Vừa")
        self.assertEqual(a["hop_chat"], [True, True, False])

    def test_gan(self):
        app = doc("app.js")
        self.assertIn("  if (typeof mdlvNap === 'function') await mdlvNap();   // T10-13", app)
        self.assertIn("if (typeof document !== 'undefined') mdlvGan();", app)
        self.assertIn("'</span>' + (typeof mdlvO === 'function' ? mdlvO(k) : '') + '<span data-l=\"Nguồn\">'", app)
        self.assertEqual(app.count("(typeof mdlvO === 'function' ? mdlvO(k) : '')"), 2)


if __name__ == "__main__":
    unittest.main()
