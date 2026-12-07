"""Bài kiểm 0.11.0 cụm ⑩ T10-09b – Cài đặt › Linh vật › Menu linh vật: "Thêm mục" (bộ chọn màn · hành động · tự tạo), hộp câu hỏi mẫu,
hộp lối tắt (màn 08 kèm thư mục đang chọn), trần 30 mục (giao diện).

Căn cứ:
- QĐ428 (tự thêm, xóa, kéo sắp; Thêm mục / Hủy thay đổi / Lưu), QĐ454 (danh mục: màn có sẵn · hành động · tự tạo), QĐ569 (4)–(6),
  QĐ692 (bản vẽ DM lv_cd.js veLinhVat 53–55, chonMuc 60–67, hopCau 69–75, hopLoi 76–82; CSS lv_noi.js 62–79; ảnh LV_*_Themmuc,
  LV_*_Hop_Cauhoi, LV_S_1440_Hop_Loitat).
- Tasklist_0110 T10-09 (tách 09b theo DAUVAO-C10 mục 3); CPO HOI-T1009b-TIM 00:11 (0 ô tìm, đúng bản vẽ); CPO HOI-T1009b A (ô "Kèm bộ lọc
  đang chọn" chỉ ở màn 08 khi đang chọn 01 thư mục, boloc {nhom}; thư mục còn → mở 08 lọc, đã xóa → mở 08 không lọc).
- Máy chủ T10-07 menu_linhvat: trần 30 mục, nhãn ≤ 40, nội dung ≤ 2.000 ký tự (len Python), trùng chỉ trong cùng loại (CDA 107 N3).
- Phần lấy từ mã nguồn bên thứ ba (dashboard/pet-menu.js openPicker / addItem, commit 40774792; MIT).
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
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


def dong(js, dau):
    i = js.index(dau)
    return js[i:js.index("\n", i)]


# DOM giả tối thiểu: EL[bộ chọn] = phần tử giả; bộ chọn trong #ngan-linhvat lấy trạng thái từ lần vẽ gần nhất (VE)
GIA = r"""
const LVM_AN = new Set();   // QĐ780 (đóng 0.11.0) ẩn "Gọi bằng giọng" theo tập LVM_AN; bài này kiểm hành vi khi mục còn hiện – tập rỗng
const NGHE = {}; let FOCUS = null; const VE = []; const GOI = []; const MO = []; let DONG = 0; let HOP = null; const EL = {};
const CSS = {escape: s => s}; ICON['badge-info'] = ICON['badge-info'] || '<svg data-i="badge-info"></svg>';   // app.js nạp sau khối (svgLucide)
const nutVe = q => {   // nút trong lần vẽ gần nhất khớp bộ chọn [data-x="y"] → thuộc tính đọc từ chuỗi HTML
  const m = /\[([a-z-]+)="([^"]*)"\]/.exec(q), h = VE[VE.length - 1] || '';
  if (!m) return null; const r = new RegExp('<button[^>]*' + m[1] + '="' + m[2].replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '"[^>]*>').exec(h);
  return r ? r[0] : null; };
const document = {addEventListener: (t, f) => { (NGHE[t] = NGHE[t] || []).push(f); }, activeElement: null,
  createElement: () => ({textContent: ''}), querySelectorAll: q => (q === 'nav.menu .muc[data-trang]' ? NAV.map(ma => ({dataset: {trang: ma}})) : []),
  querySelector: q => {
    if (Object.prototype.hasOwnProperty.call(EL, q)) return EL[q];
    if (q.startsWith('#ngan-linhvat ')) { const s = q.slice(14), the = nutVe(s);
      if (/^\[data-/.test(s) && the === null && !/data-lvs-them/.test(s)) return null;
      return {q, focus() { FOCUS = s; }, disabled: !!(the && / disabled[ >]/.test(the)), getAttribute: a => (the && the.includes(' ' + a + '="true"') ? 'true' : null),
        setAttribute() {}, remove() { GOI.push('remove:' + s); }}; }
    return null; }};
const $ = q => document.querySelector(q);
const mo = id => { MO.push(id); if (EL['#' + id]) EL['#' + id].hidden = false; };
const dongHop = () => { DONG++; if (EL['#h-lvt']) EL['#h-lvt'].hidden = true; };
EL['#lvt-nhan'] = {focus() { FOCUS = '#lvt-nhan'; }};
EL['#khung'] = {insertAdjacentHTML: (p, h) => { HOP = h; EL['#h-lvt'] = {hidden: true, set innerHTML(v) { HOP = v; }}; }};
const S = {trang: '09', tab: 'linhvat'}; const D = {}; let CHU = true; const laChuTk = () => CHU;
const icCg = k => '<span class="cg-ic">[' + k + ']</span>';
let MAN_CO_TT = ma => ma !== '15';   // "IGM360 Store" không có ở thanh trái máy này → "Màn này chưa có"
let MIC = true;
const lvmCanh = () => ({anToan: false, ten: ma => TEN[ma] || '', man: ma => MAN_CO_TT(ma), mic: MIC, micBat: false, nhanh: true, ht: true});
const lvmIc = (ic, mo) => '<i data-ic="' + ic + '"' + (mo ? ' data-mo="1"' : '') + '></i>';
function veLinhVat() { VE.push(lvsHtml()); }
let TRA = null; async function api(duong, than) { GOI.push(duong); return TRA(duong, than); }
const LVM = {ds: null};
const CHU_P14B = {huy: 'Hủy'};
let NHOM_MAY = [{id: 'n1', ten: 'Đơn hàng'}, {id: 'n2', ten: 'Kho'}];
const P14 = {nhom: null, so: 40}; const P14_TRANG = 20;
async function p14NapNhom() { GOI.push('p14NapNhom'); D.nhom = NHOM_MAY.slice(); }
// hộp: phần tử giả theo id của lvtHopHtml
const hopGia = (v = {}) => {
  const r = {replaceChildren() { this.con = []; this.innerHTML = ''; }, appendChild(c) { (this.con = this.con || []).push(c.textContent); }, innerHTML: '', con: []};
  const g = {'#h-lvt #lvt-nhan': {value: v.nhan ?? ''}, '#h-lvt [data-lvt-dem="nhan"]': {textContent: ''}, '#h-lvt [data-lvt-bao]': r,
    '#h-lvt [data-lvt-luu]': {disabled: false}, '#lvt-nhan': {focus() { FOCUS = '#lvt-nhan'; }}};
  if ('chu' in v) { g['#h-lvt #lvt-chu'] = {value: v.chu}; g['#h-lvt [data-lvt-dem="chu"]'] = {textContent: ''};
    g['#h-lvt input[name="lvt-cach"]:checked'] = {value: v.cach || 'dien'}; }
  if ('man' in v) { g['#h-lvt #lvt-man'] = {value: v.man}; g['#h-lvt [data-lvt-loc]'] = {hidden: false};
    if ('kem' in v) g['#h-lvt #lvt-kem'] = {checked: v.kem}; }
  for (const k of Object.keys(EL)) if (k.startsWith('#h-lvt ') || k === '#lvt-nhan') delete EL[k];
  Object.assign(EL, g); return g; };
const doc = () => { const q = s => EL['#h-lvt ' + s]; return {nhan: q('#lvt-nhan').value, dn: q('[data-lvt-dem="nhan"]').textContent,
  dc: q('[data-lvt-dem="chu"]') ? q('[data-lvt-dem="chu"]').textContent : null, an: q('[data-lvt-loc]') ? q('[data-lvt-loc]').hidden : null,
  bao: (q('[data-lvt-bao]').con || []).join(''), tat: q('[data-lvt-luu]').disabled, chu: q('#lvt-chu') ? q('#lvt-chu').value : null}; };
const phim = (key, closest, them = {}) => { const ev = Object.assign({key, target: {closest, id: ''}, preventDefault() { ev.chan = 1; }, stopImmediatePropagation() { ev.dung = 1; }}, them);
  (NGHE.keydown || []).forEach(f => { if (!ev.dung) f(ev); }); return ev; };
"""

CHAY = r"""
const MAC = JSON.parse(JSON.stringify(LVM_MAC));
const CH = {loai: 'cauhoi', nhan: IMG, chu: 'Hôm qua có lô nạp nào lỗi?', cach: 'dien'};
const LT = {loai: 'loitat', nhan: 'Chờ duyệt quá hạn', man: '14', boloc: {tt: 'qua_han'}};
const KQ = {};
const dat = ds => { LVS.luu = {trangthai: 'rieng', rev: 4, muc: ds}; LVS.nhap = lvsSao(ds); LVS.bao = null; LVT.chon = false; LVT.hop = null; };
(async () => {
  // 1. nút Thêm mục (bản vẽ veLinhVat 53–55): Chủ thấy, khách không
  dat(MAC); KQ.nut = lvsHtml(); CHU = false; KQ.khach = lvsHtml(); CHU = true;
  // 2. bộ chọn: mở → tiêu điểm mục đầu chọn được
  lvtMo(true); KQ.chon = VE[VE.length - 1]; KQ.tdMo = FOCUS; KQ.chonMo = LVT.chon;
  // lý do theo lúc mở (micro) không chặn thêm
  MIC = false; lvsVe(); KQ.micTat = VE[VE.length - 1]; MIC = true;
  // 3. chọn màn 03 → thêm vào cuối, đóng bộ chọn, tiêu điểm tay nắm dòng mới
  lvtChon('man:03'); KQ.them03 = [LVS.nhap.length, LVS.nhap[LVS.nhap.length - 1], LVT.chon, FOCUS, lvsDoi()];
  // màn đã có / màn chưa có / mã lạ: không thêm
  lvtMo(true); lvtChon('man:08'); lvtChon('man:15'); lvtChon('man:99'); lvtChon('hanhdong:khong_co'); KQ.khongThem = [LVS.nhap.length, LVT.chon];
  lvtChon('hanhdong:che_do_mau'); KQ.themHd = [LVS.nhap.length, LVS.nhap[LVS.nhap.length - 1], FOCUS];
  // lvtThem: không thêm 02 lần
  KQ.hai = [lvtThem({loai: 'man', ma: '03'}), lvtThem({loai: 'hanhdong', ma: 'che_do_mau'}), LVS.nhap.length];
  // 4. Esc trong bộ chọn → đóng, tiêu điểm về Thêm mục, chặn bộ Esc chung
  lvtMo(true); const e1 = phim('Escape', q => (q === '#ngan-linhvat' ? {} : null)); KQ.esc = [LVT.chon, FOCUS, e1.dung || 0, e1.chan || 0];
  // phím ↓ ↑ Home End trong bộ chọn
  lvtMo(true); const nut = [0, 1, 2].map(i => ({i, focus() { FOCUS = 'mi' + i; }}));
  const p = {querySelectorAll: () => nut}; const tr = q => (q === '#ngan-linhvat .lv-chon' ? p : q === '#ngan-linhvat' ? {} : null);
  document.activeElement = nut[0]; phim('ArrowDown', tr); const f1 = FOCUS;
  document.activeElement = nut[0]; phim('ArrowUp', tr); const f2 = FOCUS; phim('End', tr); const f3 = FOCUS;
  phim('Tab', tr); KQ.phim = [f1, f2, f3, LVT.chon, GOI.includes('remove:.lv-chon')];
  // bấm ra ngoài bộ chọn → đóng; bấm nút Thêm mục → không đóng ở đây (bộ bấm chung đảo)
  lvtMo(true); (NGHE.click || []).forEach(f => f({target: {id: '', closest: q => (q === '[data-lvs-them]' ? {} : null)}})); const conMo = LVT.chon;
  (NGHE.click || []).forEach(f => f({target: {id: '', closest: () => null}})); KQ.ngoai = [conMo, LVT.chon];
  // 5. trần 30 mục: nút tắt + dòng báo; bộ chọn / hộp không mở; lvtThem không thêm
  const d30 = Array.from({length: 30}, (_, i) => ({loai: 'cauhoi', nhan: 'c' + i, chu: 'n' + i, cach: 'dien'}));
  dat(d30); KQ.du = lvsHtml(); lvtMo(true); KQ.du2 = [LVT.chon, lvtThem({loai: 'man', ma: '03'}), LVS.nhap.length];
  await lvtHop('cauhoi', -1); KQ.du3 = [LVT.hop, MO.length];
  dat(d30.slice(0, 29)); KQ.du29 = lvsHtml();
  // 6. hộp câu hỏi mẫu
  dat(MAC.concat([CH])); await lvtHop('cauhoi', -1); KQ.hopCh = [HOP, MO[MO.length - 1], FOCUS, LVT.hop.ve];
  hopGia({nhan: 'Lô lỗi hôm qua', chu: 'Hôm qua có lô nạp nào bị lỗi? Lỗi gì, cách sửa?', cach: 'gui'}); lvtDoc(); KQ.ch1 = doc();
  hopGia({nhan: '  ', chu: 'x'}); lvtDoc(); KQ.chTrong = doc();
  hopGia({nhan: 'a', chu: '   '}); lvtDoc(); KQ.chTrong2 = doc();
  hopGia({nhan: '😀'.repeat(41) + 'z', chu: 'a\tb\nc\u0007d' + 'x'.repeat(2100)}); lvtDoc(); const d1 = doc(); KQ.chCat = [[...d1.nhan].length, d1.nhan.length, d1.dn, d1.chu.slice(0, 7), [...d1.chu].length, d1.dc];
  hopGia({nhan: 'a\tb\u0001c', chu: 'x'}); lvtDoc(); KQ.chCC = doc().nhan;
  hopGia({nhan: ' ' + IMG.toUpperCase() + ' ', chu: 'khác'}); lvtDoc(); KQ.trungNhan = doc();
  hopGia({nhan: 'Mới', chu: ' Hôm qua có lô nạp nào lỗi? '}); lvtDoc(); KQ.trungChu = doc();
  hopGia({nhan: 'Lô lỗi hôm qua', chu: 'Hôm qua có lô nạp nào bị lỗi?', cach: 'gui'}); const n0 = LVS.nhap.length, dg = DONG; lvtLuu();
  KQ.luuCh = [LVS.nhap.length - n0, LVS.nhap[LVS.nhap.length - 1], LVT.hop, DONG - dg, FOCUS, GOI.filter(x => x === '/linhvat/menu').length];
  // 7. hộp lối tắt: màn 08 + đang chọn 01 thư mục → ô "Kèm bộ lọc đang chọn"
  P14.nhom = 'n1'; dat(MAC); await lvtHop('loitat', -1); KQ.hopLt = [HOP, LVT.hop.man, LVT.hop.nhom, LVT.hop.kem, GOI.includes('p14NapNhom')];
  hopGia({nhan: 'Đơn hàng', man: '08', kem: true}); lvtDoc(); KQ.lt08 = [doc(), lvtMuc()];
  hopGia({nhan: 'Đơn hàng', man: '08', kem: false}); lvtDoc(); KQ.lt08b = lvtMuc();
  hopGia({nhan: 'Đơn hàng', man: '13', kem: true}); lvtDoc(); KQ.lt13 = [doc().an, lvtMuc()];
  hopGia({nhan: 'Đơn hàng', man: '08', kem: true}); lvtDoc(); lvtLuu(); KQ.luuLt = [LVS.nhap[LVS.nhap.length - 1], FOCUS];
  // trùng lối tắt: cùng màn + cùng bộ lọc
  await lvtHop('loitat', -1); hopGia({nhan: 'Khác', man: '08', kem: true}); lvtDoc(); KQ.trungLoi = doc();
  hopGia({nhan: 'Khác', man: '08', kem: false}); lvtDoc(); KQ.khacLoc = doc();
  // không đang chọn thư mục → không có ô
  LVT.hop = null; P14.nhom = null; await lvtHop('loitat', -1); KQ.khongNhom = [LVT.hop.nhom, HOP.includes('data-lvt-loc')];
  hopGia({nhan: 'X', man: '08'}); lvtDoc(); KQ.khongNhom2 = [doc().an, lvtMuc()];
  // thư mục đang chọn đã bị xóa → không có ô
  P14.nhom = 'xoa'; LVT.hop = null; await lvtHop('loitat', -1); KQ.nhomXoa = LVT.hop.nhom;
  // 8. Esc / bấm nền trong hộp → đóng, tiêu điểm về nút đã mở hộp
  const e2 = phim('Escape', () => null); KQ.escHop = [LVT.hop, FOCUS, e2.dung || 0];
  await lvtHop('loitat', -1); (NGHE.click || []).forEach(f => f({target: {id: 'h-lvt', closest: () => null}, stopImmediatePropagation() {}})); KQ.nenHop = [LVT.hop, FOCUS];
  // 9. sửa mục tự tạo (nút bút chì ở dòng câu hỏi mẫu / lối tắt)
  P14.nhom = null; dat([MAC[0], CH, LT, Object.assign({}, LT, {nhan: 'Đơn N1', man: '08', boloc: {nhom: 'n1'}})]); KQ.sua = lvsHtml();
  await lvtHop('cauhoi', 1); KQ.suaCh = [HOP, LVT.hop.ve];
  hopGia({nhan: 'Lô lỗi', chu: CH.chu, cach: 'gui'}); lvtDoc(); lvtLuu(); KQ.suaCh2 = [LVS.nhap.length, LVS.nhap[1], FOCUS];
  await lvtHop('loitat', 3); KQ.suaLt = [LVT.hop.nhom, LVT.hop.kem, HOP.includes('Đang chọn: Đơn hàng'), HOP.includes('<h3 id="lvt-t">Sửa lối tắt</h3>')];
  NHOM_MAY = [{id: 'n2', ten: 'Kho'}]; LVT.hop = null; await lvtHop('loitat', 3); hopGia({nhan: 'Đơn N1', man: '08'}); lvtDoc(); lvtLuu();
  KQ.suaXoa = LVS.nhap[3]; NHOM_MAY = [{id: 'n1', ten: 'Đơn hàng'}, {id: 'n2', ten: 'Kho'}];
  KQ.saiLoai = [await lvtHop('loitat', 1), LVT.hop];
  // 10. lối tắt màn 08 chạy (lvmLoc): thư mục còn → lọc; đã xóa → bỏ lọc; không boloc → giữ
  P14.nhom = 'n2'; P14.so = 60; await lvmLoc({nhom: 'n1'}); const a1 = [P14.nhom, P14.so];
  P14.so = 60; await lvmLoc({nhom: 'xoa'}); const a2 = [P14.nhom, P14.so];
  P14.nhom = 'n2'; P14.so = 60; await lvmLoc(undefined); await lvmLoc({tt: 'qua_han'}); const a3 = [P14.nhom, P14.so];
  KQ.loc = [a1, a2, a3];
  // 11. CDA mục 115 (CPO 00:53): chữ người dùng không chạy như mã; quyền Chủ; Enter không vượt kiểm lỗi
  NHOM_MAY = [{id: 'n9', ten: IMG}]; P14.nhom = 'n9'; dat(MAC); await lvtHop('loitat', -1); KQ.dcEsc = HOP;   // B13 tên thư mục "Đang chọn"
  NHOM_MAY = [{id: 'n1', ten: 'Đơn hàng'}, {id: 'n2', ten: 'Kho'}]; P14.nhom = null;
  dat([MAC[0], Object.assign({}, CH, {nhan: 'Lô', chu: IMG + ' sau'})]); await lvtHop('cauhoi', 1); KQ.chuEsc = HOP;   // B20 nội dung ô soạn
  dat(MAC); CHU = false; const m0 = MO.length; await lvtHop('cauhoi', -1); await lvtHop('loitat', -1);   // B16 khách không mở được hộp
  KQ.khachHop = [LVT.hop, MO.length - m0]; CHU = true;
  dat([MAC[0], CH]); await lvtHop('cauhoi', -1); const n1 = LVS.nhap.length, tEnter = {id: 'lvt-nhan', closest: () => null};   // B10 Enter ở ô Nhãn
  hopGia({nhan: '', chu: 'x'}); const e3 = phim('Enter', null, {target: tEnter}); const k1 = [LVS.nhap.length - n1, LVT.hop !== null, e3.chan || 0];
  hopGia({nhan: ' ' + IMG + ' ', chu: 'khác'}); phim('Enter', null, {target: tEnter}); const k2 = [LVS.nhap.length - n1, LVT.hop !== null];
  hopGia({nhan: 'Mới', chu: CH.chu}); phim('Enter', null, {target: tEnter}); const k3 = [LVS.nhap.length - n1, LVT.hop !== null];
  hopGia({nhan: 'Mới', chu: 'khác'}); phim('Enter', null, {target: tEnter}); KQ.enter = [k1, k2, k3, [LVS.nhap.length - n1, LVT.hop]];
  dat([MAC[0], LT]); await lvtHop('cauhoi', -1); hopGia({nhan: LT.nhan, chu: 'mới'}); lvtDoc(); KQ.khacLoai = doc();   // B3 khác loại cùng nhãn
  P14.nhom = 'n1'; dat([MAC[0], Object.assign({}, LT, {man: '08'})]); await lvtHop('loitat', 1);   // B22 sửa lối tắt chưa có bộ lọc
  KQ.suaKhongLoc = [LVT.hop.nhom, LVT.hop.kem, HOP.includes('id="lvt-kem" checked')]; LVT.hop = null; P14.nhom = null;
  // 12. CDO SOAT-T1009b (1), (3): lvtVua – khung cuộn đưa đáy hàng nút xuống đáy vùng thấy (cách 8), trần = khoảng thấy trên bộ chọn
  // (≤ 440, ≥ 120); khối < 560 → lớp "mot" (01 cột); điện thoại không đổi. Vị trí giả: cuộn xuống d px → mọi phần tử lên d px.
  const vua = (rong, khTop, khDay, chanDay, mb) => {
    const kh = {top0: 200, _s: 200, get scrollTop() { return this._s; }, set scrollTop(v) { this._s = Math.max(0, v); },
      getBoundingClientRect: () => ({top: khTop, bottom: khDay})};
    const lop = new Set(), d = () => kh.scrollTop - 200;
    const ch = {closest: q => (q === '.cd-than' ? kh : null), getBoundingClientRect: () => ({width: rong, bottom: chanDay - d()})};
    const p = {parentElement: ch, style: {}, classList: {toggle: (c, b) => { if (b) lop.add(c); else lop.delete(c); }},
      getBoundingClientRect: () => ({bottom: chanDay - 52 - d()})};
    EL['#ngan-linhvat .lv-chon'] = p; EL['#app.mb'] = mb ? {} : null; lvtVua(); delete EL['#ngan-linhvat .lv-chon']; delete EL['#app.mb'];
    return [p.style.maxHeight || null, [...lop], kh.scrollTop]; };
  KQ.vua = [vua(600, 300, 846, 700), vua(346, 354, 768, 1033), vua(346, 354, 768, 1033, true), vua(600, 700, 800, 790), vua(600, -50, 846, 846)];
  KQ.LOT = typeof LOT === 'undefined' ? 0 : LOT;
  console.log(JSON.stringify(KQ));
})().catch(e => { console.log(JSON.stringify({LOI: String(e && e.stack || e)})); });
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemT1009b(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = kn_node.doc("app.js")
        cls.js = js
        cls.ix = kn_node.doc("index.html")
        cls.nav = re.findall(r'<button class="muc" data-trang="(\d\d)"', cls.ix)
        cls.khoi = khoi(js, "// <LVSUA>", "// </LVSUA>")
        icon = kn_node.doc("icon.js")
        phan = [icon, kn_node.dau_app(js), "const IMG = " + json.dumps(IMG) + ";", "const NAV = " + json.dumps(cls.nav) + ";", GIA,
                khoi(js, "const CHU_G3 = {", "]};"), khoi(js, "const LVM_HD = {", "};"),
                khoi(js, "const LVM_MAC = [", "];"), dong(js, "const lvmTen = "),
                khoi(js, "function lvmMuc(m, c) {", "\n}\n"), khoi(js, "const CHU_LVM = {", "};"), dong(js, "const p14TenNhom = "),
                khoi(js, "async function lvmLoc(b) {", "\n}\n"), cls.khoi, CHAY]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "t1009b.js"
            p.write_text("\n".join(phan), encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        dong_cuoi = (r.stdout.strip().splitlines() or [""])[-1]
        cls.kq = json.loads(dong_cuoi) if dong_cuoi.startswith("{") else {"LOI": r.stderr[-1500:]}

    def setUp(self):
        self.assertNotIn("LOI", self.kq, self.kq.get("LOI"))

    def test_nut_them_muc(self):   # QĐ428 "Thêm mục"; bản vẽ veLinhVat 55: nút phụ icon plus, trước khoảng giãn, Hủy thay đổi / Lưu bên phải
        h = self.kq["nut"]
        self.assertRegex(h.replace(chr(10), ' '), r'<div class="lv-chan"><button type="button" class="btn btn-phu" data-lvs-them aria-haspopup="menu" aria-expanded="false">'
                            r'<svg[^>]*>.*?</svg>Thêm mục</button><span class="f1"></span>')
        self.assertNotIn("data-lvs-them", self.kq["khach"])   # chỉ Chủ sửa (HC-C10-12 A)
        self.assertNotIn("lv-chon", h)

    def test_bo_chon_ban_ve(self):   # QĐ454; bản vẽ chonMuc 60–67: 02 cột Màn | Hành động + Tự tạo; mục đã có mờ + ✓; 0 ô tìm (CPO 00:11)
        h, kq = self.kq["chon"], self.kq
        self.assertTrue(kq["chonMo"])
        self.assertEqual(kq["tdMo"], ".lv-chon .lvn-mi:not([aria-disabled])")
        self.assertIn('aria-expanded="true"', h)
        c = h[h.index('<div class="lv-chon"'):]
        self.assertTrue(c.startswith('<div class="lv-chon" role="menu" aria-label="Thêm mục"><div><div role="group" aria-label="Màn">'))
        self.assertNotIn('type="search"', c)
        self.assertNotIn("<input", c)
        cot2 = c.index('aria-label="Hành động"')
        self.assertLess(c.index('aria-label="Tự tạo"'), len(c))
        self.assertLess(cot2, c.index('aria-label="Tự tạo"'))   # Tự tạo dưới Hành động (cột 2)
        man = re.findall(r'data-lvt-chon="man:(\d\d)"', c)
        self.assertEqual(man, self.nav)
        self.assertEqual(sorted(man), ["03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "27"])   # 14 màn = MAN_CO máy chủ
        self.assertEqual(man[0], "08")   # thứ tự thanh trái thật (index.html), không theo khóa số của TEN
        hd = re.findall(r'data-lvt-chon="hanhdong:([a-z_]+)"', c)
        self.assertEqual(hd, ["thong_bao", "caidat_linhvat", "tat_linhvat", "bat_mic", "goi_giong", "tc_moi", "tim_hoithoai", "tra_loi_nhanh",
                              "che_do_mau", "mo_capnhat"])
        self.assertEqual(re.findall(r'data-lvt-tao="(\w+)"', c), ["cauhoi", "loitat"])
        self.assertIn(">Tạo câu hỏi mẫu</span>", c)
        self.assertIn(">Tạo lối tắt</span>", c)
        da = re.findall(r'<button type="button" class="lvn-mi da" role="menuitem" tabindex="-1" data-lvt-chon="([^"]+)" aria-disabled="true" aria-label="([^"]+)">', c)
        self.assertEqual(sorted(x[0] for x in da), ["hanhdong:caidat_linhvat", "hanhdong:tat_linhvat", "hanhdong:thong_bao", "man:08", "man:13"])
        self.assertIn(("man:08", "Trò chuyện AI, Đã thêm"), da)
        self.assertEqual(c.count('class="lvt-da"'), 5)
        m15 = re.search(r'<button[^>]*data-lvt-chon="man:15"[^>]*>.*?</button>', c).group(0)
        self.assertIn('aria-disabled="true"', m15)
        self.assertIn("<small>Màn này chưa có</small>", m15)   # QĐ569 (2) lý do; mã gốc openPicker: mục không có mờ kèm lý do
        self.assertIn('data-mo="1"', m15)
        gg = re.search(r'<button[^>]*data-lvt-chon="hanhdong:goi_giong"[^>]*>.*?</button>', c).group(0)   # QĐ782: 0.11.1 hiện lại, thêm được
        self.assertNotIn("Màn này chưa có", gg)
        self.assertNotIn("aria-disabled", gg)

    def test_ly_do_luc_mo_khong_chan(self):   # micro chưa cho dùng: vẫn thêm được (lý do chỉ hiện ở menu nổi lúc chạy)
        c = self.kq["micTat"]
        b = re.search(r'<button[^>]*data-lvt-chon="hanhdong:bat_mic"[^>]*>', c).group(0)
        self.assertNotIn("aria-disabled", b)

    def test_chon_them_cuoi(self):   # mã gốc addItem: thêm cuối, không 02 lần; đóng bộ chọn, tiêu điểm vào dòng mới
        kq = self.kq
        self.assertEqual(kq["them03"], [6, {"loai": "man", "ma": "03"}, False, '[data-lvs-keo="5"]', True])
        self.assertEqual(kq["khongThem"], [6, True])
        self.assertEqual(kq["themHd"], [7, {"loai": "hanhdong", "ma": "che_do_mau"}, '[data-lvs-keo="6"]'])
        self.assertEqual(kq["hai"], [False, False, 7])

    def test_ban_phim_dong(self):   # Esc về nút Thêm mục, chặn bộ Esc chung (bộ đó vẽ lại cả trang); ↓ ↑ End vòng; Tab đóng; bấm ngoài đóng
        self.assertEqual(self.kq["esc"], [False, "[data-lvs-them]", 1, 1])
        self.assertEqual(self.kq["phim"], ["mi1", "mi2", "mi2", False, True])
        self.assertEqual(self.kq["ngoai"], [True, False])

    def test_tran_30(self):   # CDA 81 T20; QĐ569 (5) chữ CHU_G3['5'][2]; bản vẽ veLinhVat 53–55 (nút mờ + dòng báo)
        h = self.kq["du"]
        self.assertIn('data-lvs-them aria-haspopup="menu" aria-expanded="false" disabled>', h)
        self.assertIn('<div class="lv-bao" role="status">', h)
        self.assertIn("Menu đã đủ 30&nbsp;mục. Bỏ bớt 01&nbsp;mục để thêm mục mới.", h)
        self.assertIn("30 / 30&nbsp;mục", h)
        self.assertIn("ICON['badge-info'] = ICON['badge-info'] || svgLucide('badge-info'", self.js)
        self.assertEqual(self.kq["du2"], [False, False, 30])
        self.assertEqual(self.kq["du3"][0], None)
        self.assertNotIn("Menu đã đủ 30", self.kq["du29"])
        self.assertNotIn("data-lvs-them aria-haspopup=\"menu\" aria-expanded=\"false\" disabled", self.kq["du29"])

    def test_hop_cau_hoi_ban_ve(self):   # QĐ569 (4), (5); QĐ692 "Khi bấm trong menu"; bản vẽ hopCau 69–75
        h, id_mo, td, ve = self.kq["hopCh"]
        self.assertEqual((id_mo, td, ve), ("h-lvt", "#lvt-nhan", "[data-lvs-them]"))
        self.assertIn('<div class="hop lvt-hop" role="dialog" aria-modal="true" aria-labelledby="lvt-t"><h3 id="lvt-t">Tạo câu hỏi mẫu</h3>', h)
        self.assertIn('<label for="lvt-nhan">Nhãn (tối đa 40 ký tự)</label><input id="lvt-nhan" class="lvt-o" type="text"', h)
        self.assertIn('<label for="lvt-chu">Nội dung câu hỏi (tối đa 2.000 ký tự)</label><textarea id="lvt-chu"', h)
        self.assertIn("<legend>Khi bấm trong menu</legend>", h)
        self.assertIn('<input type="radio" name="lvt-cach" value="dien" checked><span>Điền vào ô nhập (mặc định)</span>', h)
        self.assertIn('<input type="radio" name="lvt-cach" value="gui"><span>Gửi ngay</span>', h)
        self.assertTrue(h.endswith('</div></div></div>'))
        self.assertTrue(('<div class="lvt-hn"><button type="button" class="btn btn-phu" data-lvt-huy>Hủy</button>'
                                   '<button type="button" class="btn btn-chinh" data-lvt-luu>Lưu</button></div></div>') in h)
        self.assertLess(h.index("data-lvt-huy"), h.index("data-lvt-luu"))

    def test_dem_cat_ky_tu(self):   # đếm theo ký tự như len Python (menu_linhvat._chuoi); bỏ ký tự điều khiển; chữ nội dung giữ \t \n
        self.assertEqual(self.kq["ch1"]["dn"], "14 / 40")
        self.assertEqual(self.kq["ch1"]["dc"], str(len("Hôm qua có lô nạp nào bị lỗi? Lỗi gì, cách sửa?")) + " / 2.000")
        self.assertFalse(self.kq["ch1"]["tat"])
        self.assertEqual(self.kq["ch1"]["bao"], "")
        self.assertTrue(self.kq["chTrong"]["tat"])
        self.assertTrue(self.kq["chTrong2"]["tat"])
        self.assertEqual(self.kq["chTrong"]["bao"], "")   # còn trống: chỉ tắt Lưu, không báo
        self.assertEqual(self.kq["chCat"], [40, 80, "40 / 40", "a\tb\ncdx", 2000, "2.000 / 2.000"])
        self.assertEqual(self.kq["chCC"], "abc")

    def test_trung_cung_loai(self):   # máy chủ kiem_menu "trung" (CDA 107 N3): nhãn không phân biệt hoa thường / khoảng trắng 02 đầu; nội dung
        self.assertEqual(self.kq["trungNhan"]["bao"], "Đã có mục cùng loại với nhãn này.")
        self.assertTrue(self.kq["trungNhan"]["tat"])
        self.assertEqual(self.kq["trungChu"]["bao"], "Đã có câu hỏi mẫu cùng nội dung.")
        self.assertEqual(self.kq["trungLoi"]["bao"], "Đã có lối tắt tới màn này với cùng bộ lọc.")
        self.assertEqual(self.kq["khacLoc"]["bao"], "")   # cùng màn, khác bộ lọc → khác mục

    def test_luu_vao_ban_nhap(self):   # QĐ428: mục mới vào bản nháp, ghi máy chủ khi bấm Lưu của khối
        n, m, hop, dong_, td, goi = self.kq["luuCh"]
        self.assertEqual((n, hop, dong_, td, goi), (1, None, 1, '[data-lvs-keo="6"]', 0))
        self.assertEqual(m, {"loai": "cauhoi", "nhan": "Lô lỗi hôm qua", "chu": "Hôm qua có lô nạp nào bị lỗi?", "cach": "gui"})

    def test_hop_loi_tat(self):   # bản vẽ hopLoi 76–82; QĐ569 (6); CPO HOI-T1009b A; chỉ chọn màn nội bộ (0 ô gõ đường dẫn)
        h, man, nhom, kem, nap = self.kq["hopLt"]
        self.assertEqual((man, nhom, kem, nap), ("08", "n1", True, True))
        self.assertIn('<h3 id="lvt-t">Tạo lối tắt</h3>', h)
        self.assertIn('<label for="lvt-man">Mở màn</label><select id="lvt-man" class="lvt-o">', h)
        self.assertEqual(re.findall(r'<option value="(\d\d)"', h), [x for x in self.nav if x != "15"])   # màn có ở thanh trái, đúng thứ tự
        self.assertIn('<option value="08" selected>Trò chuyện AI</option>', h)
        self.assertEqual(len(re.findall(r"<input ", h)), 2)   # nhãn + ô kèm bộ lọc: không có ô gõ địa chỉ
        self.assertNotIn("<textarea", h)
        self.assertIn('<label class="lvt-ok"><input type="checkbox" id="lvt-kem" checked><span>Kèm bộ lọc đang chọn</span></label>', h)
        self.assertIn('<div class="lvt-dc">Đang chọn: Đơn hàng</div>', h)
        d, m = self.kq["lt08"]
        self.assertFalse(d["an"])
        self.assertEqual(m, {"loai": "loitat", "nhan": "Đơn hàng", "man": "08", "boloc": {"nhom": "n1"}})
        self.assertEqual(self.kq["lt08b"], {"loai": "loitat", "nhan": "Đơn hàng", "man": "08"})
        self.assertEqual(self.kq["lt13"], [True, {"loai": "loitat", "nhan": "Đơn hàng", "man": "13"}])   # màn khác 08: ẩn ô, không boloc
        self.assertEqual(self.kq["luuLt"], [{"loai": "loitat", "nhan": "Đơn hàng", "man": "08", "boloc": {"nhom": "n1"}}, '[data-lvs-keo="5"]'])
        self.assertEqual(self.kq["khongNhom"], [None, True])
        self.assertEqual(self.kq["khongNhom2"], [True, {"loai": "loitat", "nhan": "X", "man": "08"}])
        self.assertIsNone(self.kq["nhomXoa"])

    def test_esc_nen_hop(self):   # Esc / bấm nền → như Hủy: tiêu điểm về nút đã mở hộp (WCAG 2.4.3, tiền lệ p14HopXoa)
        self.assertEqual(self.kq["escHop"], [None, "[data-lvs-them]", 1])
        self.assertEqual(self.kq["nenHop"], [None, "[data-lvs-them]"])

    def test_sua_muc_tu_tao(self):   # bản vẽ hangMenu: nút bút chì "Sửa" chỉ ở câu hỏi mẫu / lối tắt
        h = self.kq["sua"]
        self.assertEqual(re.findall(r'data-lvs-sua="(\d)"', h), ["1", "2", "3"])
        self.assertIn('data-lvs-sua="2" aria-label="Sửa: Chờ duyệt quá hạn" title="Sửa">', h)
        self.assertIn("&lt;img", h)
        self.assertNotIn("<img", h)
        hop, ve = self.kq["suaCh"]
        self.assertEqual(ve, '[data-lvs-sua="1"]')
        self.assertIn('<h3 id="lvt-t">Sửa câu hỏi mẫu</h3>', hop)
        self.assertIn('value="&lt;img src=x onerror=&quot;globalThis.LOT=1&quot;&gt;"', hop)   # nhãn người dùng qua esc
        self.assertEqual(self.kq["suaCh2"], [4, {"loai": "cauhoi", "nhan": "Lô lỗi", "chu": "Hôm qua có lô nạp nào lỗi?", "cach": "gui"},
                                             '[data-lvs-sua="1"]'])
        self.assertEqual(self.kq["suaLt"], ["n1", True, True, True])
        self.assertEqual(self.kq["suaXoa"], {"loai": "loitat", "nhan": "Đơn N1", "man": "08"})   # thư mục đã xóa → lưu lại bỏ bộ lọc
        self.assertEqual(self.kq["saiLoai"], [None, None])
        self.assertEqual(self.kq["LOT"], 0)

    def test_loi_tat_chay_loc_thu_muc(self):   # CPO HOI-T1009b A: thư mục còn → lọc, về trang đầu; đã xóa → không lọc; không boloc → giữ
        self.assertEqual(self.kq["loc"], [["n1", 20], [None, 20], ["n2", 60]])
        self.assertIn("  if (x.loai === 'loitat') { if (x.man === '08') await lvmLoc(x.boloc); moMan(x.man); return; }", self.js)
        self.assertNotIn("TẠM HOI-T1008 (2)", self.js)
        self.assertNotIn("TẠM (CPO HOI-T1008 (2))", self.js)

    def test_chu_nguoi_dung_qua_esc(self):   # tiêu chí T10-08/09 "Không chạy chữ người dùng như mã" (CDA mục 115 B13, B20; CPO 00:53)
        dc = self.kq["dcEsc"]
        self.assertIn('<div class="lvt-dc">Đang chọn: &lt;img src=x onerror=&quot;globalThis.LOT=1&quot;&gt;</div>', dc)
        self.assertNotIn("<img", dc)
        ch = self.kq["chuEsc"]
        self.assertIn('aria-describedby="lvt-dc">&lt;img src=x onerror=&quot;globalThis.LOT=1&quot;&gt; sau</textarea>', ch)
        self.assertNotIn("<img", ch)

    def test_khach_khong_mo_hop(self):   # HC-C10-12 A chỉ Chủ đổi menu (CDA mục 115 B16): lvtHop tự kiểm Chủ, không dựa vào nút bị ẩn
        self.assertEqual(self.kq["khachHop"], [None, 0])

    def test_enter_o_nhan_qua_kiem_loi(self):   # CDA mục 115 B10: Enter ở ô Nhãn = bấm Lưu – trống / trùng nhãn / trùng nội dung không thêm
        self.assertEqual(self.kq["enter"], [[0, True, 1], [0, True], [0, True], [1, None]])

    def test_khac_loai_cung_nhan(self):   # CDA 107 N3 (trùng chỉ trong cùng loại) – CDA mục 115 B3
        self.assertEqual(self.kq["khacLoai"]["bao"], "")
        self.assertFalse(self.kq["khacLoai"]["tat"])

    def test_sua_loi_tat_chua_loc(self):   # CPO HOI-T1009b A: sửa lối tắt chưa có bộ lọc → ô Kèm bộ lọc không tự tích (CDA mục 115 B22)
        self.assertEqual(self.kq["suaKhongLoc"], ["n1", False, False])

    def test_bo_bam_chung(self):   # nút trong ngăn qua bộ bấm chung (cùng chỗ T10-09a)
        for x in ("'lvsThem' in d) lvtMo(!LVT.chon);", "'lvtChon' in d) lvtChon(d.lvtChon);", "'lvtTao' in d) await lvtHop(d.lvtTao, -1);",
                  "'lvsSua' in d) { const k = Number(d.lvsSua)", "else if (LVT.hop && 'lvtLuu' in d) lvtLuu();", "else if (LVT.hop && 'lvtHuy' in d) lvtDong();"):
            self.assertIn(x, self.js)

    def test_nguon_va_tam(self):   # QĐ721 ghi nguồn; chữ TẠM (QĐ648) đánh dấu từng dòng; chữ đã duyệt lấy từ CHU_G3
        k = self.khoi[self.khoi.index("// ---- T10-09b"):]
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md,", k)
        for x in ("daThem: 'Đã thêm',   // TẠM", "suaCh: 'Sửa câu hỏi mẫu', suaLt: 'Sửa lối tắt',   // TẠM", "trungNhan: 'Đã có mục cùng loại với nhãn này.',   // TẠM",
                  "trungChu: 'Đã có câu hỏi mẫu cùng nội dung.',   // TẠM", "trungLoi: 'Đã có lối tắt tới màn này với cùng bộ lọc.'};   // TẠM"):
            self.assertIn(x, k)
        self.assertIn("const LVT_TOIDA = 30, LVT_NHAN = 40, LVT_CHU = 2000;", k)
        self.assertRegex(self.js, r'huy: "Hủy",   // QĐ208 #19')
        self.assertNotRegex(k.lower(), "ja" + "vis|uni" + "mate")
        so = (kn_node.GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        d = [x for x in so.splitlines() if "T10-09b" in x]
        self.assertEqual(len(d), 1)
        self.assertEqual(len(d[0].strip().strip("|").split("|")), 8)
        self.assertIn("openPicker", d[0])
        self.assertTrue(d[0].startswith("| Thêm mục menu linh vật – bộ chọn, hộp câu hỏi mẫu, lối tắt (0.11.0 cụm 10 T10-09b"), d[0][:80])
        self.assertIn("maychu/web/giaodien/app.js", d[0])

    def test_may_chu_cung_tran(self):   # trần trùng máy chủ T10-07
        m = (kn_node.GOC / "maychu" / "hethong" / "caidat" / "menu_linhvat.py").read_text(encoding="utf-8")
        self.assertIn("TOIDA_MUC = 30", m)
        self.assertIn("TOIDA_NHAN = 40", m)
        self.assertIn("TOIDA_CHU = 2_000", m)

    def test_css_ban_ve(self):   # bản vẽ lv_noi.js 62–79 (chonMuc 560 · 02 cột; hộp 520 · 20 24); 0 z-index (bài T10-01 L5), 0 !important, màu qua biến
        i = self.ix.index("/* 0.11.0 T10-09b")
        css = self.ix[i:self.ix.index("/* T10-08 menu nhanh", i)]
        self.assertNotIn("!important", css)
        self.assertNotIn("z-index", css)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b|rgba\(\d", css))
        self.assertIn("#ngan-linhvat .lv-chon{position:absolute;left:0;bottom:52px;width:560px;", css)
        self.assertIn("grid-template-columns:1fr 1fr;column-gap:6px", css)
        self.assertIn(".lvt-hop{width:520px;padding:20px 24px}", css)
        self.assertIn(".lvt-hop h3{font-size:18px;line-height:24px;", css)
        self.assertRegex(css, r"\.lvt-hop label,\.lvt-hop legend\{[^}]*font-size:13px;[^}]*font-weight:600")
        self.assertIn(".mb #ngan-linhvat .lv-chon{position:static;width:100%;flex-basis:100%;grid-template-columns:1fr;order:9;max-height:none;overflow:visible}", css)
        self.assertIn(".mb #ngan-linhvat .lv-chon .lvn-mi{min-height:44px}", css)
        self.assertIn(".mb .lvt-hop .lvt-o{min-height:44px}", css)

    def css_t1009b(self):
        i = self.ix.index("/* 0.11.0 T10-09b")
        return self.ix[i:self.ix.index("/* T10-08 menu nhanh", i)]

    def test_bo_chon_vua_vung_thay(self):   # CDO SOAT-T1009b (1) QĐ692 chonMuc "thấy đủ … không phải cuộn" + lv_noi.js 62 trần 440; (3) không ngắt cụm từ (CDO SOAT (3))
        self.assertEqual(self.kq["vua"], [["440px", [], 62], ["346px", ["mot"], 473], [None, [], 200], ["120px", [], 198], ["440px", [], 208]])
        self.assertIn("\n  lvtVua();", khoi(self.js, "function veLinhVat() {", "\n}\n"), "vẽ lại ngăn thì đo lại bộ chọn")
        self.assertRegex(self.js, r"addEventListener\('resize', \(\) => \{ if \(typeof LVT === 'object' && LVT\.chon\) lvtVua\(\); \}\)")
        css = self.css_t1009b()
        self.assertRegex(css, r"#ngan-linhvat \.lv-chon\{[^}]*;max-height:440px;overflow-y:auto[;}]")
        self.assertIn("#ngan-linhvat .lv-chon.mot{grid-template-columns:1fr;width:320px}", css)

    def test_dong_da_them_cao_bang_dong_thuong(self):   # CDO SOAT-T1009b (2): ảnh LV_S_1440_Themmuc dòng đều 40, ✓ cùng dòng; QĐ678 02 cột thẳng hàng
        css = self.css_t1009b()
        self.assertRegex(css, r"#ngan-linhvat \.lv-chon \.lvn-mi\.da\{[^}]*white-space:nowrap")
        self.assertIn("#ngan-linhvat .lv-chon .lvn-mi.da svg{grid-row:auto}", css)
        self.assertRegex(css, r"#ngan-linhvat \.lv-chon \.lvt-da\{[^}]*vertical-align:middle;line-height:0")
        self.assertIn('class="lvn-mi\' + (da ? \' da\' : \'\')', self.js)   # lớp "da" gắn đúng dòng đã thêm

    def test_hop_dien_thoai_the_giua(self):   # CPO lệch (c) 07/12 01:08: ảnh LV_S_390_Hop_Cauhoi thẻ giữa màn; tiền lệ #h-p14xoa, #h-tua
        css = self.css_t1009b()
        self.assertIn(".mb #h-lvt{align-items:center;padding:16px}", css)
        self.assertIn(".mb #h-lvt .hop{height:auto;max-height:90%;border-radius:14px}", css)
        self.assertIn("'<div class=\"lop\" id=\"h-lvt\" hidden>'", self.js)
        self.assertIn("'<div class=\"hop lvt-hop\" role=\"dialog\"", self.js)
        for v in set(re.findall(r"var\((--[a-z-]+)", css)):
            self.assertRegex(self.ix, r":root[^{]*\{[^}]*" + re.escape(v) + ":", v)


if __name__ == "__main__":
    unittest.main()
