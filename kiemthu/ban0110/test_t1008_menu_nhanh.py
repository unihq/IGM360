"""Bài kiểm 0.11.0 cụm ⑩ T10-08 – menu nhanh khi bấm linh vật (giao diện).

Căn cứ:
- QĐ424 (bấm linh vật mở menu nhanh, không che nút), QĐ428 (05 mục mặc định: Trò chuyện AI · Thông báo · Mô hình AI · Cài đặt linh vật ·
  Tắt linh vật), QĐ454 (như mã gốc), QĐ692 (menu = đúng danh sách + thứ tự đã lưu; bản vẽ DM lv_noi.js menuHtml / MUC / LYDO).
- Chữ QĐ569 (1) hành động, (2) lý do mục mờ; CPO HOI-T1008 (1)–(3): "Gọi bằng giọng" mờ TẠM, lối tắt chỉ mở màn TẠM, nhãn theo MUC,
  "Tắt mic" TẠM; bấm hộ nút thật như mã gốc (pet.js 991).
- Tasklist_0110 T10-08: mục chạy được (màn / hành động có sẵn, câu hỏi mẫu esc khi vẽ); bước ra ở 1024 đè thanh cuộn Cài đặt → đóng
  menu / nép khi cuộn (QĐ442 đk 2; CPO 09:26 giữ K3). Không chạy chữ người dùng như mã.
- Dauvao_Cum10_CTO T10-08: dựng từ GET /api/linhvat/menu (T10-07); câu hỏi mẫu điền ô nhập không innerHTML; lối tắt chỉ mã màn nội bộ;
  `<img onerror>` trong câu hỏi mẫu không chạy; mục lạ không chạy. CPO HC-C10-14 (mã đã biết).
- Phần lấy từ mã nguồn bên thứ ba (dashboard/pet.js, pet-menu.js, commit 40774792; MIT).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

IMG = '<img src=x onerror="globalThis.LOT=1">'


def khoi(js, dau, cuoi):
    return js[js.index(dau):js.index(cuoi)]


def dong(js, dau):
    i = js.index(dau)
    return js[i:js.index("\n", i)]


def chu_g3(js):
    i = js.index("const CHU_G3 = {")
    return js[i:js.index("]};", i) + 3]


DOM = r"""
let FOCUS = null, LOT = 0; const BAM = [], GOI = [], DOCNGHE = {};
const KHO = {}; const localStorage = {getItem: k => (k in KHO ? KHO[k] : null), setItem: (k, v) => { KHO[k] = String(v); }, removeItem: k => { delete KHO[k]; }};
let innerWidth = 1440, innerHeight = 900;
const addEventListener = () => {};
const lvTinh = () => false;
const khop = (e, q) => (q[0] === '.' ? e.className.split(' ').includes(q.slice(1)) : e.tag === q);
function El(tag) {
  const e = {tag, id: '', className: '', type: '', dataset: {}, attrs: {}, con: [], cha: null, nghe: {}, hidden: false, _h: '', textContent: '', rect: null,
    style: {p: {}, setProperty(k, v) { this.p[k] = v; }},
    classList: {toggle(c, on) { const s = new Set(e.className.split(' ').filter(Boolean)); if (on === undefined ? !s.has(c) : on) s.add(c); else s.delete(c); e.className = [...s].join(' '); },
      contains: c => e.className.split(' ').includes(c)},
    get innerHTML() { return this._h; }, set innerHTML(v) { this._h = String(v); this.con = []; if (/<img|onerror/i.test(this._h)) LOT = 1; },
    setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    appendChild(c) { if (c.cha) c.remove(); c.cha = this; this.con.push(c); return c; },
    insertBefore(c, r) { if (c.cha) c.remove(); c.cha = this; const i = this.con.indexOf(r); this.con.splice(i < 0 ? this.con.length : i, 0, c); return c; },
    replaceChildren() { this.con.forEach(x => { x.cha = null; }); this.con = []; this._h = ''; },
    remove() { if (this.cha) { this.cha.con = this.cha.con.filter(x => x !== this); this.cha = null; } },
    get firstChild() { return this.con[0] || null; },
    contains(x) { for (let y = x; y; y = y.cha) if (y === this) return true; return false; },
    closest(q) { for (let y = this; y; y = y.cha) if (khop(y, q)) return y; return null; },
    querySelectorAll(q) { const r = []; (function di(g) { for (const c of g.con) { if (khop(c, q)) r.push(c); di(c); } })(this); return r; },
    querySelector(q) { return this.querySelectorAll(q)[0] || null; },
    addEventListener(t, f) { (this.nghe[t] = this.nghe[t] || []).push(f); },
    phat(t, ev) { const o = Object.assign({type: t, target: this, preventDefault() { o.chan = 1; }, stopPropagation() { o.dung = 1; }}, ev || {});
      for (let y = this; y; y = y.cha) { (y.nghe[t] || []).forEach(f => f(o)); if (o.dung) return o; }
      (DOCNGHE[t] || []).forEach(f => f(o)); return o; },
    click() { BAM.push(this.ten || this.tag); this.phat('click', {detail: 1}); },
    focus() { FOCUS = this; }, getBoundingClientRect() { return this.rect || {top: 0, bottom: 0, height: 0}; }, setPointerCapture() {}};
  return e;
}
function tim(g, f) { for (const c of g.con) { if (f(c)) return c; const r = tim(c, f); if (r) return r; } return null; }
const body = El('body');
const NUT = {};   // phần tử ngoài linh vật, theo bộ chọn đầy đủ
const nut = (q, ten) => { const e = El('button'); e.ten = ten; NUT[q] = e; body.appendChild(e); return e; };
const document = {body, createElement: t => El(t), getElementById: id => tim(body, x => x.id === id), querySelector: q => NUT[q] || null,
  get activeElement() { return FOCUS; }, addEventListener: (t, f) => { (DOCNGHE[t] = DOCNGHE[t] || []).push(f); }, documentElement: El('html')};
const window = {};
const S = {g: '02', trang: '03', tab: null, xem: null}; const D = {anToan: false, htId: null};
const TEN = {"03": "Bảng điều hành", "08": "Trò chuyện AI", "09": "Cài đặt", "13": "Mô hình AI", "27": "Kỹ năng, quy tắc"};
const ICO = {"03": '<svg style="color:var(--x)" stroke="x" width="22" height="22"></svg>', "08": '<svg style="color:var(--x)" stroke="x" width="22" height="22" data-i="08"></svg>',
  "13": '<svg style="color:var(--x)" stroke="x" width="22" height="22" data-i="13"></svg>'};
const ICON = new Proxy({}, {get: (o, k) => (typeof k === 'string' ? '<svg style="color:var(--x)" stroke="x" width="24" height="24" data-i="' + k + '"></svg>' : undefined)});
const MIC_SVG = {mic: '<svg aria-hidden="true" width="18" height="18" stroke="var(--phu)" data-i="mic"></svg>'};
const icoChedo = () => 'sun';
const MIC = {R: null}; let MICCO = true; const micCo = () => MICCO;
let NHANH = false, NH_DANG = false; const hdChon = () => ({nhanh: NHANH}); const nhanhCo = x => !!x.nhanh;
const nhanhDang = () => NH_DANG; const nhanhChon = v => { GOI.push('nhanhChon:' + v); return Promise.resolve(true); }; const veHangDuoi = () => GOI.push('veHangDuoi');
let API = {menu: {trangthai: 'macdinh', rev: 0, muc: []}}, API_LOI = false;
const api = d => { GOI.push('api:' + d); return API_LOI ? Promise.reject(new Error('x')) : Promise.resolve(JSON.parse(JSON.stringify(API))); };
const bao = (t, l) => GOI.push('bao:' + l + ':' + t);
const dongTha = () => GOI.push('dongTha'), dongHop = () => GOI.push('dongHop'), ve = () => GOI.push('ve'), napTab = () => GOI.push('napTab:' + S.tab);
const napTroChuyen = async () => { GOI.push('napTroChuyen'); };
const guiTin = async c => { GOI.push('guiTin:' + c); };
const onCao = () => GOI.push('onCao'); const p14MbDs = b => GOI.push('p14MbDs:' + b);
const $ = q => document.querySelector(q);
"""

CA = r"""
LVM_AN.clear();   // QĐ780 (đóng 0.11.0) ẩn "Gọi bằng giọng" theo tập LVM_AN; bài này kiểm hành vi khi mục còn hiện – tập rỗng
const cho = () => new Promise(r => setTimeout(r, 0));
const g = () => document.getElementById('lvn'), than = () => g().querySelector('.lvn-than'), menu = () => g().querySelector('.lvn-menu');
const mi = () => menu().querySelectorAll('.lvn-mi');
const doc = () => mi().map(b => [b.querySelector('span').textContent, b.querySelector('small') ? b.querySelector('small').textContent : '', b.getAttribute('aria-disabled')]);
const mo = async (ds, ev) => { if (ds !== undefined) API = {menu: {trangthai: 'rieng', rev: 3, muc: ds}}; if (g().dataset.ra === '1') than().phat('click');
  than().phat('click', ev || {detail: 1}); await cho(); await cho(); };
const chon = async i => { mi()[i].phat('click', {detail: 1}); await cho(); await cho(); };
// thanh trái: 03 08 13 (09 ở Cài đặt); 27 ẩn; chuông, chế độ màu, nút Trò chuyện
for (const m of ['03', '08', '13', '27']) nut('nav.menu .muc[data-trang="' + m + '"]', 'man' + m);
NUT['nav.menu .muc[data-trang="27"]'].hidden = true;
nut('[data-chuong]', 'chuong'); nut('.vi-tri > [data-chedonut]', 'chedo'); nut('[data-tc-moi]', 'tcmoi'); nut('[data-mic]', 'mic');
nut('[data-micdung]', 'micdung'); nut('[data-tc-timdai]', 'timdai'); const O = El('textarea'); O.value = ''; O.focus = () => { FOCUS = O; GOI.push('focus:o'); }; NUT['#tc-o'] = O;
const k = {};
lvnVe();
k.nut = [than().getAttribute('aria-haspopup'), than().getAttribute('aria-expanded'), than().getAttribute('aria-label')];
// 1. chưa tải được menu (lỗi mạng) → 05 mục mặc định QĐ428; bấm → bước ra + menu
API_LOI = true; await mo(); API_LOI = false;
k.mac = doc(); k.mo = [g().dataset.ra, menu().hidden, than().getAttribute('aria-expanded'), than().getAttribute('aria-label'), menu().getAttribute('role'),
  menu().getAttribute('aria-label'), mi()[0].getAttribute('role'), mi()[0].getAttribute('tabindex'), g().con[0] === menu()];
k.ic = mi().map(b => (b.innerHTML.match(/data-i="([^"]+)"/) || [])[1]);
// bấm lại → nép + đóng
than().phat('click', {detail: 1}); k.dong = [g().dataset.ra, menu().hidden, than().getAttribute('aria-expanded'), than().getAttribute('aria-label')];
// 2. đúng danh sách + thứ tự đã lưu; mục mã lạ / sai khuôn không vẽ; chữ người dùng không thành mã
const DS = [{loai: 'cauhoi', nhan: '""" + IMG + r"""', chu: '""" + IMG + r"""', cach: 'dien'}, {loai: 'hanhdong', ma: 'tc_moi'},
  {loai: 'hanhdong', ma: 'xoa_het'}, {loai: 'la', ma: '08'}, {loai: 'man', ma: 'javascript:alert(1)'}, {loai: 'loitat', nhan: 'Chờ lâu', man: 'https://x'},
  {loai: 'man', ma: '03'}, {loai: 'loitat', nhan: 'Lô lỗi', man: '13', boloc: {tt: 'loi'}}, {loai: 'hanhdong', ma: 'constructor'}, null, 'x',
  {loai: 'cauhoi', nhan: 'Gửi báo cáo', chu: 'Tóm tắt hôm nay', cach: 'gui'}, {loai: 'man', ma: '27'}, {loai: 'man', ma: '99'}];
LOT = 0; await mo(DS);
k.rieng = doc(); k.lot = LOT; k.img = mi()[0].innerHTML.includes('img') || mi()[0].innerHTML.includes('onerror');
k.api = GOI.filter(x => x.startsWith('api:')).length;
// 3. chạy: câu hỏi mẫu điền ô nhập (value, không innerHTML), đang ở màn 03 → mở 08 rồi điền
GOI.length = 0; await chon(0); k.cauhoi = [O.value, S.trang, GOI.join('|'), g().dataset.ra, LOT];
GOI.length = 0; BAM.length = 0; await mo(); await chon(4); k.gui = [GOI.filter(x => x.startsWith('guiTin') || x === 'napTroChuyen').join('|'), O.value === '""" + IMG + r"""'];
BAM.length = 0; await mo(); await chon(2); await mo(); await chon(3); k.man = BAM.slice();   // màn 03; lối tắt → màn 13 (TẠM: chưa áp boloc)
await mo(); const evb = mi()[0].phat('click', {detail: 1}); await cho(); await cho(); k.chanlan = evb.dung || 0;   // bấm mục: chặn lan tới bộ bấm chung (bộ đó đóng hộp thả vừa mở hộ)
BAM.length = 0; await mo(); await chon(5); k.mo_mo = [BAM.length, g().dataset.ra, menu().hidden];   // màn 27 ẩn → mờ, bấm không chạy, menu giữ
than().phat('click', {detail: 1});
// 4. hành động: bấm hộ nút thật / hàm có sẵn
const HD = ['thong_bao', 'che_do_mau', 'caidat_linhvat', 'mo_capnhat', 'tc_moi', 'bat_mic', 'tim_hoithoai', 'tra_loi_nhanh', 'goi_giong', 'tat_linhvat'];
MICCO = true; NHANH = true; D.htId = 'h1'; S.trang = '03';
k.chay = {};
for (const [i, ma] of HD.entries()) {
  if (!g()) lvnVe();
  BAM.length = 0; GOI.length = 0; await mo(HD.map(x => ({loai: 'hanhdong', ma: x})));
  if (i === 0) k.hd = doc();
  const s0 = S.trang; S.cdMan = 1; await chon(i);
  k.chay[ma] = [BAM.join(','), GOI.filter(x => !['dongTha', 've', 'api:/linhvat/menu', 'veHangDuoi'].includes(x)).join(','), S.trang + '/' + S.tab, g() ? g().dataset.ra : 'go', String(S.cdMan)];
  S.trang = s0;
}
k.kho1 = Object.keys(KHO).sort();   // ngay sau khi chạy 10 hành động
// mic đang ghi → "Tắt mic", bấm hộ nút dừng
lvnGhi(LVN.tat, null); lvnVe(); MIC.R = 1; BAM.length = 0; await mo([{loai: 'hanhdong', ma: 'bat_mic'}]); k.tatmic = doc()[0][0]; await chon(0); k.tatmic2 = BAM.join(','); MIC.R = null;
// 5. lý do mờ (QĐ569 (2), bản vẽ LYDO)
MICCO = false; NHANH = false; D.htId = null; await mo(HD.map(x => ({loai: 'hanhdong', ma: x})).concat([{loai: 'man', ma: '08'}, {loai: 'cauhoi', nhan: 'a', chu: 'b'}]));
k.ly = doc(); than().phat('click', {detail: 1});
D.anToan = true; await mo(LVM_MAC); k.antoan = doc(); D.anToan = false; than().phat('click', {detail: 1});
// 6. đóng: bấm ra ngoài / lăn / vuốt ngoài linh vật; trong menu không đóng
const ngoai = El('div'); body.appendChild(ngoai);
const phatDoc = (t, target) => (DOCNGHE[t] || []).forEach(f => f({type: t, target}));
k.dong_ngoai = [];
for (const t of ['pointerdown', 'wheel', 'touchmove']) {
  await mo([{loai: 'man', ma: '03'}, {loai: 'man', ma: '13'}]);
  phatDoc(t, mi()[1]); const trong = g().dataset.ra; phatDoc(t, than()); const than_ = g().dataset.ra; phatDoc(t, ngoai);
  k.dong_ngoai.push([t, trong, than_, g().dataset.ra, menu().hidden]);
}
// 7. bàn phím: mở bằng phím → tiêu điểm mục đầu; ↓ ↑ Home End; Esc → đóng, về linh vật; Tab đóng
await mo([{loai: 'man', ma: '03'}, {loai: 'man', ma: '13'}, {loai: 'man', ma: '08'}], {detail: 0});
const vt = () => mi().indexOf(FOCUS); k.phim = [vt()];
for (const p of ['ArrowDown', 'ArrowDown', 'ArrowDown', 'ArrowUp', 'End', 'Home']) { const e = FOCUS.phat('keydown', {key: p}); k.phim.push(vt(), e.chan || 0); }
const e = FOCUS.phat('keydown', {key: 'Escape'}); k.esc = [g().dataset.ra, menu().hidden, FOCUS === than(), e.dung || 0, e.chan || 0];
await mo(undefined, {detail: 0}); FOCUS.phat('keydown', {key: 'Tab'}); k.tab = [g().dataset.ra, menu().hidden];
// 8. kéo khi đang mở → đóng; menu rỗng → bước ra, không mở hộp
await mo(); than().phat('pointerdown', {button: 0, pointerId: 1, clientX: 1430, clientY: 450}); than().phat('pointermove', {pointerId: 1, clientX: 1430, clientY: 300});
k.keo = [g().dataset.ra, menu().hidden, than().getAttribute('aria-expanded')]; than().phat('pointerup', {pointerId: 1, clientX: 1430, clientY: 300}); await cho();
API = {menu: {trangthai: 'rieng', rev: 9, muc: []}}; LVM.ds = []; than().phat('click', {detail: 1}); await cho(); await cho();
k.rong = [g().dataset.ra, menu().hidden, than().getAttribute('aria-expanded')]; than().phat('click', {detail: 1});
// 9. tải mới: mở với bản cũ, máy chủ trả bản khác → vẽ lại khi còn mở; 01 lời gọi cùng lúc
LVM.ds = [{loai: 'man', ma: '03'}]; API = {menu: {trangthai: 'rieng', rev: 10, muc: [{loai: 'man', ma: '13'}, {loai: 'man', ma: '08'}]}};
GOI.length = 0; than().phat('click', {detail: 1}); k.truoc = doc().map(x => x[0]); than().phat('click', {detail: 1}); than().phat('click', {detail: 1});
await cho(); await cho(); k.sau = doc().map(x => x[0]); k.goi = GOI.filter(x => x.startsWith('api:')).length;
than().phat('click', {detail: 1});
// 10. menu không tràn mép / không đè cụm nút đầu màn máy tính, thanh điện thoại; cao quá → cuộn
const rmenu = (t, h) => { const M = menu(); M.rect = null; M.getBoundingClientRect = () => (M.style.marginTop ? {top: t + parseFloat(M.style.marginTop), bottom: t + h + parseFloat(M.style.marginTop), height: h} : {top: t, bottom: t + h, height: h}); };
NUT['.vi-tri'] = El('div'); NUT['.vi-tri'].rect = {top: 12, bottom: 48, height: 36};
const ghim = (t, h) => { rmenu(t, h); lvmGhim(menu()); return [menu().style.marginTop, menu().style.maxHeight]; };
await mo([{loai: 'man', ma: '03'}]);
k.ghim = [ghim(20, 200), ghim(300, 200), ghim(800, 200), ghim(-40, 200)];
NUT['.vi-tri'].rect = {top: 500, bottom: 540, height: 40}; k.ghim.push(ghim(20, 200));
innerWidth = 390; innerHeight = 844; NUT['header.thanh-tren'] = El('div'); NUT['header.thanh-tren'].rect = {top: 0, bottom: 56, height: 56};
NUT['nav.tab-duoi'] = El('div'); NUT['nav.tab-duoi'].rect = {top: 784, bottom: 844, height: 60};
k.ghim_dt = [ghim(30, 200), ghim(700, 200), ghim(100, 200)];
k.kho = Object.keys(KHO).sort();   // CDA O2 (phiếu 23 mục 111): mở menu, chạy mọi loại mục → không thêm khóa lưu mới
console.log(JSON.stringify(k));
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = kn_node.doc("app.js")
        ma = (DOM + chu_g3(js) + "\n" + dong(js, "const icoMau = ") + "\n" + khoi(js, "// <LVNOI> ", "// </LVNOI>") + "\n"
              + khoi(js, "// <LVMENU> ", "// </LVMENU>") + "\n(async () => {\n" + CA + "\n})().catch(e => { console.error(e.stack); process.exit(1); });\n")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if r.returncode != 0:
            raise AssertionError(r.stderr[-3000:])
        cls.k = json.loads(r.stdout.strip().split("\n")[-1])

    def test_nut_va_mac_dinh_qd428(self):   # K10 bản vẽ lv_noi.js 124; QĐ428 05 mục, chưa tải được → mặc định
        k = self.k
        self.assertEqual(k["nut"], ["menu", "false", "Mở menu linh vật"])
        self.assertEqual(k["mac"], [["Trò chuyện AI", "", None], ["Thông báo", "", None], ["Mô hình AI", "", None],
                                    ["Cài đặt linh vật", "", None], ["Tắt linh vật", "", None]])
        self.assertEqual(k["mo"], ["1", False, "true", "Đóng menu linh vật", "menu", "Menu linh vật", "menuitem", "-1", True])
        self.assertEqual(k["ic"], ["08", "bell", "13", "settings", "power"])   # icon màn theo bộ icon đã duyệt; hành động theo MUC
        self.assertEqual(k["dong"], ["0", True, "false", "Mở menu linh vật"])

    def test_dung_danh_sach_thu_tu_va_chu_nguoi_dung(self):   # QĐ692; Dauvao: <img onerror> không chạy, mục lạ không vẽ
        k = self.k
        # 14 mục gửi về: giữ 06 đúng thứ tự; bỏ 08 mục lạ / sai khuôn (hành động lạ, loại lạ, mã màn không phải 02 số, lối tắt trỏ
        # đường ngoài, tên thuộc tính đối tượng "constructor", null, chuỗi, màn không có tên); màn 27 đang ẩn → mờ "Màn này chưa có"
        self.assertEqual(k["rieng"], [[IMG, "", None], ["Trò chuyện mới", "", None], ["Bảng điều hành", "", None],
                                      ["Lô lỗi", "", None], ["Gửi báo cáo", "", None], ["Kỹ năng, quy tắc", "Màn này chưa có", "true"]])
        self.assertEqual((k["lot"], k["img"]), (0, False))
        self.assertEqual(k["api"], 2)

    def test_chay_cau_hoi_man_loi_tat(self):
        k = self.k
        self.assertEqual(k["cauhoi"][0], IMG)   # điền đúng chữ (value), không chạy
        self.assertEqual(k["cauhoi"][1], "08")
        self.assertIn("napTroChuyen", k["cauhoi"][2])
        self.assertTrue(k["cauhoi"][2].endswith("onCao|focus:o"), k["cauhoi"][2])
        self.assertEqual((k["cauhoi"][3], k["cauhoi"][4]), ("0", 0))
        self.assertEqual(k["gui"], ["guiTin:Tóm tắt hôm nay", True])   # "Gửi ngay": guiTin đúng chữ (đã ở 08: không nạp lại), ô nhập giữ nguyên
        self.assertEqual(k["man"], ["man03", "man13"])   # bấm hộ mục thanh trái; lối tắt chỉ mã màn (TẠM: chưa áp boloc)
        self.assertEqual(k["chanlan"], 1)   # app.js bộ bấm chung gọi dongTha() với mọi nút khác chuông → chuông / chế độ màu mở hộ bị đóng ngay
        self.assertEqual(k["mo_mo"], [0, "1", False])   # mục mờ bấm không chạy, menu giữ

    def test_khong_them_khoa_luu(self):   # CDA O2, CPO 23:37 (b): chỉ 02 khóa linh vật đã có (chỗ nhớ, tắt)
        for kho in (self.k["kho1"], self.k["kho"]):
            self.assertTrue(set(kho) <= {"igm360_lv_y", "igm360_lv_tat", "igm360_lv_ben"}, kho)   # 0.11.2 T11-04 (QĐ795): + khóa mép igm360_lv_ben (ghi khi thả)
        self.assertIn("igm360_lv_tat", self.k["kho1"])   # đã chạy Tắt linh vật thật

    def test_hanh_dong_bam_ho(self):   # QĐ569 (1); bản vẽ MUC; CPO HOI-T1008: bấm hộ nút thật
        k, c = self.k, self.k["chay"]
        self.assertEqual([x[0] for x in k["hd"]], ["Thông báo", "Chế độ màu", "Cài đặt linh vật", "Cập nhật", "Trò chuyện mới", "Bật mic",
                                                   "Tìm cuộc trò chuyện", "Trả lời nhanh", "Gọi bằng giọng", "Tắt linh vật"])
        self.assertEqual(c["thong_bao"][0], "chuong")
        self.assertEqual(c["che_do_mau"][0], "chedo")
        self.assertEqual(c["caidat_linhvat"][1:3], ["dongHop,napTab:linhvat", "09/linhvat"])
        self.assertEqual(c["mo_capnhat"][1:3], ["dongHop,napTab:capnhat", "09/capnhat"])
        self.assertEqual([c[m][4] for m in ("caidat_linhvat", "mo_capnhat", "thong_bao", "tc_moi")], ["2", "2", "1", "1"])   # khổ 390: vào thẳng ngăn (S.cdMan = 2 – CPO 00:17; QĐ428; tiền lệ QĐ583)
        self.assertEqual(c["tc_moi"][0:2], ["tcmoi", "dongHop,napTroChuyen"])
        self.assertEqual(c["bat_mic"][0], "mic")
        self.assertEqual(c["tim_hoithoai"][0], "timdai")
        self.assertEqual(c["tra_loi_nhanh"][1], "dongHop,napTroChuyen,nhanhChon:true")
        self.assertEqual(c["goi_giong"][0:2], ["", ""])   # QĐ782: bài này không có gọi giọng (goiDuoc) → mờ, không chạy
        self.assertEqual(c["tat_linhvat"][3], "go")   # tắt linh vật → gỡ khỏi trang
        self.assertEqual(c["tat_linhvat"][1], "bao:thongtin:Đã tắt linh vật. Bật lại ở Cài đặt › Linh vật.")   # QĐ692 L12, QĐ667 (CDO SOAT-T1008 điểm 1)
        self.assertEqual((k["tatmic"], k["tatmic2"]), ("Tắt mic", "micdung"))
        for ma in ("thong_bao", "che_do_mau", "caidat_linhvat", "tc_moi"):
            self.assertEqual(c[ma][3], "0", ma)   # chọn mục → nép + đóng

    def test_ly_do_mo(self):   # QĐ569 (2); bản vẽ LYDO; chế độ an toàn chỉ Cài đặt › Cập nhật + mục không đổi màn
        L = {x[0]: x[1] for x in self.k["ly"]}
        self.assertEqual(L["Bật mic"], "Trình duyệt chưa cho dùng micro")
        self.assertEqual(L["Trả lời nhanh"], "Mô hình đang chọn không có Trả lời nhanh")   # CDO SOAT-T1008 điểm 2: không ngắt giữa cụm
        self.assertEqual(L["Tìm cuộc trò chuyện"], "Mở 01 cuộc trò chuyện trước")
        self.assertEqual(L["Gọi bằng giọng"], "Trình duyệt chưa cho dùng micro")   # QĐ782 (0.11.1 T10-12b): thay "Màn này chưa có"
        self.assertEqual([L[x] for x in ("Thông báo", "Chế độ màu", "Cài đặt linh vật", "Cập nhật", "Trò chuyện mới", "Tắt linh vật", "Trò chuyện AI", "a")],
                         [""] * 8)
        an = "Chế độ an toàn: chỉ mở được Cài đặt"
        self.assertEqual(self.k["antoan"], [["Trò chuyện AI", an, "true"], ["Thông báo", "", None], ["Mô hình AI", an, "true"],
                                            ["Cài đặt linh vật", an, "true"], ["Tắt linh vật", "", None]])

    def test_dong_khi_bam_ngoai_lan_vuot(self):   # Tasklist T10-08: đóng menu / nép khi cuộn (QĐ442 đk 2, K3)
        for t, trong, than_, sau, an in self.k["dong_ngoai"]:
            self.assertEqual((trong, than_, sau, an), ("1", "1", "0", True), t)

    def test_ban_phim(self):   # menu WAI-ARIA: ↓ ↑ Home End, Esc về nút, Tab đóng
        self.assertEqual(self.k["phim"], [0, 1, 1, 2, 1, 0, 1, 2, 1, 2, 1, 0, 1])
        self.assertEqual(self.k["esc"], ["0", True, True, 1, 1])
        self.assertEqual(self.k["tab"], ["0", True])

    def test_keo_rong_tai_moi(self):
        self.assertEqual(self.k["keo"], ["0", True, "false"])   # bắt đầu kéo → đóng menu
        self.assertEqual(self.k["rong"], ["1", True, "false"])   # menu rỗng: bước ra, không mở hộp (mã gốc moMenu)
        self.assertEqual((self.k["truoc"], self.k["sau"], self.k["goi"]), (["Bảng điều hành"], ["Mô hình AI", "Trò chuyện AI"], 1))

    def test_ghim_trong_vung(self):   # QĐ424 "không che nút": cách mép / cụm nút đầu màn / thanh điện thoại 08; cao quá → cuộn
        self.assertEqual(self.k["ghim"], [["36px", "836px"], ["", "836px"], ["-108px", "836px"], ["96px", "836px"], ["", "884px"]])   # ca cuối: cụm nút ở dưới 1/3 đầu màn → chỉ cách mép 8
        self.assertEqual(self.k["ghim_dt"], [["34px", "712px"], ["-124px", "712px"], ["", "712px"]])


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.k = khoi(cls.app, "// <LVMENU> ", "// </LVMENU>")
        ix = kn_node.doc("index.html")
        cls.css = ix[ix.index("/* <LVNOI> "):ix.index("/* </LVNOI> */")]

    def test_nguon_va_tam(self):
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md,", self.k)
        self.assertEqual(self.k.count("TẠM (CPO HOI-T1008"), 1)   # (3) Tắt mic; (1) Gọi bằng giọng bỏ ở 0.11.1 (QĐ782); (2) lối tắt boloc đã bỏ ở T10-09b (CPO HOI-T1009b A)
        self.assertIn("const LVM_MAC = [{loai: 'man', ma: '08'}, {loai: 'hanhdong', ma: 'thong_bao'}, {loai: 'man', ma: '13'},", self.k)

    def test_khong_innerhtml_chu_nguoi_dung(self):   # chỉ 01 innerHTML: chuỗi icon cố định
        self.assertEqual(re.findall(r"\.innerHTML\s*=\s*([^;]+);", self.k), ["lvmIc(v.ic, !!v.ly)"])
        self.assertIn("t.textContent = v.nhan", self.k)
        self.assertIn("s.textContent = v.ly", self.k)
        self.assertIn("o.value = x.chu", self.k)

    def test_css_ban_ve(self):   # bản vẽ lv_noi.js 18–27; CDA 85 G9 0 !important
        for s in (".lvn-menu{position:absolute;right:calc(100% + 10px);top:50%;transform:translateY(-50%);", "width:max-content;min-width:224px;max-width:min(300px,70vw);padding:6px;", "overflow-x:hidden;overflow-y:auto;",
                  "border-radius:12px;box-shadow:0 8px 24px rgba(var(--bong),.15);pointer-events:auto}", "html.toi .lvn-menu{box-shadow:0 8px 24px rgba(var(--bong),.45)}",
                  "min-height:40px;", ".lvn.dt .lvn-mi{min-height:44px}", '.lvn-mi[aria-disabled="true"] svg{grid-row:span 2}',
                  ".lvn-mi small{grid-column:2;font-size:12px;line-height:16px;color:var(--phu);white-space:normal}", ".lvn-menu[hidden]{display:none}"):
            self.assertIn(s, self.css)
        self.assertNotIn("!important", self.css)


if __name__ == "__main__":
    unittest.main()
