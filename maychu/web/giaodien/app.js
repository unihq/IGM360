// IGM360 giao diện: màn 01 Đăng nhập, 02 Khung và menu, 09 Cài đặt, 13 Mô hình AI, 08 Trò chuyện AI (bản vẽ đã duyệt
// QĐ88, QĐ94; icon theo từ điển QĐ91; chặn đoán mật khẩu, phiên 30 ngày QĐ90).
// Cách bật tắt khối theo trạng thái (data-s) giữ như bản vẽ; số liệu lấy từ máy chủ.
'use strict';
const S = {g: '01', dn: 'matkhau', k: 'binhthuong', trang: '03', tab: 'chung', nhom: 'Tài chính', cdMan: 1, cn: 'moinhat', xem: 'dt', thu: 0, tc: 'rong', lv: null};
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)];
const D = {thongso: null, maTam: '', maTamDoiMay: '', xnCb: null, suaK: '', capnhat: null, hetLuc: null, khoaDen: 0,
  md: null, dn: {}, trung: {}, ht: [], htId: null, soLuc: ''};
if (window.innerWidth < 700) { S.xem = 'mb'; document.body.classList.add('dien-thoai'); }

// ---- Định dạng: số 1-9 đứng trước danh từ đếm ghi 02 chữ số; ngày dd/mm/yyyy; nghìn ngăn bằng dấu chấm
const hai = n => (Number.isInteger(n) && n >= 0 && n < 10) ? '0' + n : String(n);
const soVN = v => { const n = Number(v); if (!Number.isFinite(n)) return v;
  if (Number.isInteger(n) && n < 10) return hai(n);
  const [a, b] = String(n).split('.'); return a.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (b ? ',' + b : ''); };
// QĐ636 (D-a): giờ hiện theo múi đã chọn (③). Máy chủ lưu giờ +07:00; chuỗi chỉ có ngày (② ngày số liệu) hiện nguyên.
let MUI = 'Asia/Ho_Chi_Minh', _MUI_F = null;   // múi lấy ở /api/toi
const theoMui = t => { const ms = typeof t === 'number' ? t : Date.parse(t); if (Number.isNaN(ms)) return String(t ?? ''); if (!_MUI_F || _MUI_F.tz !== MUI) _MUI_F = {tz: MUI, f: new Intl.DateTimeFormat('en-CA', {timeZone: MUI, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit'})}; const p = Object.fromEntries(_MUI_F.f.formatToParts(ms).map(x => [x.type, x.value])); return p.year + '-' + p.month + '-' + p.day + 'T' + p.hour + ':' + p.minute + ':' + p.second; };
const hien = iso => !iso || !/(Z|[+-]\d\d:\d\d)$/.test(String(iso)) ? String(iso ?? '') : theoMui(iso);   // chuỗi giờ lưu (có độ lệch) → "YYYY-MM-DDTHH:MM:SS" theo múi đã chọn; chuỗi ngày, chuỗi đã đổi: giữ nguyên
const ngay = iso => { if (!iso) return ''; const [y, m, d] = hien(iso).slice(0, 10).split('-'); return d + '/' + m + '/' + y; };
const gio = iso => iso ? hien(iso).slice(11, 16) : '';
const homNay = () => theoMui(Date.now()).slice(0, 10);
const luc = iso => !iso ? '' : (hien(iso).slice(0, 10) === homNay() ? gio(iso) + '\u00a0hôm\u00a0nay' : ngay(iso) + ' · ' + gio(iso));
// ---- Xưng hô (QĐ598 + Bổ sung (3), PD09): chữ cố định viết mẫu {Gọi} / {gọi} (người dùng), {Xưng} / {xưng} (phần mềm);
// xh() thay theo hồ sơ người đăng nhập (`/api/toi` goi, xung; mặc định bạn / tôi) ĐÚNG tại từng chỗ chữ cố định, TRƯỚC
// esc() / cum(). Không thay trong nội dung tin, tên cuộc, thân tệp (esc, cum không gọi xh). xh khai cùng dòng esc để đoạn
// mã bài cũ cắt ra chạy riêng vẫn có; chỗ gọi viết dạng an toàn (typeof xh). Chữ sẵn trong index.html: chỉ phần tử có
// `data-xh` (giữ mẫu gốc ở thuộc tính); datXh() chỉ thay các phần tử đó. Trang đăng nhập, phiên hết hạn giữ 'bạn'.
const esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c])), XH = {goi: 'bạn', xung: 'tôi'}, xh = t => { const s = String(t ?? ''); return s.indexOf('{') < 0 ? s : s.replace(/\{(Gọi|gọi|Xưng|xưng)\}/g, (_, m) => { const v = m.toLowerCase() === 'gọi' ? XH.goi : XH.xung; return m[0] === m[0].toLowerCase() ? v : v.charAt(0).toUpperCase() + v.slice(1); }); };
function datXh(o) { if (o && o.goi) XH.goi = String(o.goi); if (o && o.xung) XH.xung = String(o.xung);
  document.querySelectorAll('[data-xh]').forEach(e => { e.textContent = xh(e.getAttribute('data-xh')); }); }
// Không tách cụm từ khi xuống dòng (chữ do máy chủ gửi): nối các cụm thường gặp bằng dấu cách không ngắt
// U4 (S1, S3): cụm "mục + tên màn" dài hơn đặt trước để nối trước khi cụm ngắn hơn được nối.
const CUM = ['Việc nền', 'mục Chờ duyệt', 'mục Két khóa', 'mục Bộ mã chung', 'mục Nguồn dữ liệu', 'mục Mô hình AI', 'giai đoạn', 'giá trị', 'ứng dụng', 'gấp đôi', 'tài khoản', 'mật khẩu', 'phần mềm', 'sao lưu', 'trò chuyện',
  'đăng nhập', 'cập nhật', 'khóa API', 'Google Drive', 'tỷ giá', 'hạn mức', 'nguồn AI', 'việc AI', 'thông số', 'mỗi ngày',
  'bản mới', 'máy chủ', 'Chờ duyệt', 'Két khóa', 'đề xuất', 'chờ {gọi}', 'tự áp dụng', 'thao tác', 'hằng ngày', 'quy đổi',
  'tham khảo', 'ưu tiên', 'gì mới', 'Cài đặt', 'Thông số', 'dự phòng', 'cài máy',
  'Mở trang', 'TikTok Shop', 'mã sàn'];   // N12, T1
CUM.push('trả về', 'giữ được', 'an toàn', 'bản sao Drive');   // Y38d N35: câu 25, 30, 40 không ngắt giữa cụm
CUM.push('Khóa API', 'khởi động', 'chưa được', 'Dữ liệu', 'dữ liệu');   // Y38f U14 L1 (A1), L2 (A6, A7)
CUM.push('Kết nối lại');   // CDO K3 (không ngắt dòng giữa một cụm từ): câu lỗi Drive màn 11 "bấm Kết nối lại"
CUM.push('đường D', 'Thứ tự dùng');   // SUA-T1013 (CDO t1013_suathu; QĐ678, không ngắt dòng giữa cụm từ): cột Loại việc, Mô hình khổ 1024 không ngắt giữa cụm
CUM.push('lưu vào bộ não', 'Đính kèm', 'đính kèm');   // CDO T125-02 mục 5 (Quychuan 121): câu báo "lưu vào bộ não" khổ 390 không tách cụm
// Số luôn đi liền chữ đứng sau (04 dòng, 1.240 dòng); "tài khoản 01", "ưu tiên 2", "bản 0.5.0", "02 lớp" không tách.
const cum = s => { let r = esc(s).replace(/(?<![\p{L}\d])(\d+(?:[.,]\d+)*) (?=\p{L})/gu, '$1&nbsp;');
  CUM.forEach(c => { c = (typeof xh === 'function' ? xh : String)(c); r = r.split(c).join(c.replace(/ /g, '&nbsp;')); });   // (d) 'chờ {gọi}'
  return r.replace(/(khoản|tiên|[Bb]ản|lớp) (\d)/g, '$1&nbsp;$2').replace(/ (›|·) /g, '&nbsp;$1 '); };
const cau = s => /[.!?…]$/.test(String(s).trim()) ? s : s + '.';   // câu báo lỗi luôn có dấu chấm cuối (N12)

// ---- Gọi máy chủ
// 0.12.8 (QĐ888): thẻ / cửa sổ khác của cùng trình duyệt đổi tài khoản → quay lại thì hỏi máy chủ đang là ai: khác người thì tải lại trang; cùng người,
// mất mạng, máy chủ lỗi thì giữ nguyên phần đang soạn. Đang hỏi thì lệnh gửi chờ (tối đa 05 giây), khác người thì câu không đi.
const NGUOI = {hoi: null, khac: false, lai: false, kenh: null};
function nguoiHoi(lai) {
  if (!D.nguoi || NGUOI.khac) return null;
  if (NGUOI.hoi) { NGUOI.lai = NGUOI.lai || !!lai; return NGUOI.hoi; }
  const c = new AbortController(), h = setTimeout(() => c.abort(), 5000), g = S.g;
  NGUOI.hoi = fetch('/api/toi', {credentials: 'same-origin', cache: 'no-store', headers: {'X-IGM360': '1'}, signal: c.signal}).then(async r => {
    if (r.status === 401) { if (g !== '01' && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); } return; }
    const t = r.ok ? await r.json() : {};
    if (t.ten_dangnhap && t.ten_dangnhap !== D.nguoi) { NGUOI.khac = true; location.reload(); }
    else if (t.ten_dangnhap && g === '01' && S.g === '01') await vaoPhanMem();   // chính người đó đã vào lại ở thẻ khác → vào luôn, phần đang soạn còn nguyên
  }).catch(() => {}).then(() => { clearTimeout(h); NGUOI.hoi = null; if (NGUOI.lai) { NGUOI.lai = false; return nguoiHoi(); } });
  return NGUOI.hoi; }
async function nguoiCho() { while (NGUOI.hoi) await NGUOI.hoi; if (NGUOI.khac) await new Promise(() => {}); }   // khác người: trang đang tải lại, không gửi nữa
function nguoiBao() { if (NGUOI.kenh) try { NGUOI.kenh.postMessage(1); } catch (e) { /* thẻ khác tự hỏi khi được mở lại */ } }   // báo thẻ khác tự hỏi máy chủ, không gửi tên
async function api(duong, than) {
  let r;
  const tho = typeof Blob === 'function' && than instanceof Blob;   // 0.11.0 T10-06 (CDA 90.2 A3): thân byte thô (ảnh linh vật) – cùng lớp lỗi chung
  if (duong === '/trochuyen' && than && typeof mucThem === 'function') than = mucThem(than);   // T8-03: tin đầu cuộc mới kèm mức suy nghĩ đã chọn (khối <HANGDUOI>)
  if (duong === '/trochuyen' && than && typeof nhanhThem === 'function') than = nhanhThem(than);   // T8-06: tin đầu cuộc mới kèm Trả lời nhanh (khối <NHANH>)
  if (typeof tkThan === 'function' && than && !tho) than = tkThan(duong, than);   // T8-05 PD61: mã tệp kèm tin A31 / câu chờ A26 (khối <TEPDK>)
  if (duong === '/trochuyen' && than && typeof D === 'object' && D.nhoAi) { if (!than.hoithoai_id) than = {...than, hoc_boqua: D.nhoAi}; D.nhoAi = null; }   // T124-13: nút Nhờ AI xử lý – tin đầu cuộc mới
  if (duong === '/trochuyen' && than) than = {...than, nen: true};   // N0 (QĐ344, QĐ355): gửi tin trò chuyện luôn mở lượt chạy nền
  if (than !== undefined && typeof NGUOI === 'object' && (NGUOI.hoi || NGUOI.khac)) await nguoiCho();
  try {
    r = await fetch('/api' + duong, {method: than === undefined ? 'GET' : 'POST', credentials: 'same-origin',
      headers: {'Content-Type': tho ? (than.type || 'application/octet-stream') : 'application/json', 'X-IGM360': '1'},
      body: than === undefined ? undefined : tho ? than : JSON.stringify(than)});
  } catch (e) { S.k = 'matketnoi'; ve();   // QĐ361: thay chữ "Failed to fetch" của trình duyệt (dải đỏ giữ như cũ)
    const m = new Error((typeof xh === 'function' ? xh : String)('Mất kết nối máy chủ, thao tác này chưa lưu được. {Gọi} thử lại khi đã nối\u00a0lại')); m.matKetNoi = true; throw m; }   // SUA-NBSP: "nối lại" không tách 02 dòng
  if (S.k === 'matketnoi') { S.k = 'binhthuong'; if (typeof nguoiHoi === 'function') nguoiHoi(); }
  const d = await r.json().catch(() => ({}));
  if (r.status === 401 && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); }
  if (!r.ok) { const ct = d.detail; const e = new Error(typeof ct === 'string' ? ct : (ct && ct.loi) || 'Có lỗi');
    e.o = ct && ct.o; e.status = r.status; e.ct = ct; e.ma = d.ma; e.d = d; throw e; }   // N0: mã lỗi riêng (cho_capnhat); 0.11.0 PD85: e.d – A35 409 cho_hanmuc + giờ
  return d;
}

// ---- Vẽ theo trạng thái (như bản vẽ)
function khop(el) { return el.dataset.s.split(';').every(c => { const i = c.indexOf(':');
  return c.slice(i + 1).split(' ').includes(String(S[c.slice(0, i)])); }); }
function ve() {
  const app = $('#app'); app.className = S.xem + (S.thu ? ' thu' : '');
  const mk = $('#mk-gio'); if (mk) mk.textContent = D.soLuc || '';
  $('#s01').hidden = S.g !== '01'; $('#khung').hidden = S.g === '01';
  $('#s01').classList.toggle('sai', S.dn === 'sai');
  $$('[data-s]').forEach(e => e.hidden = !khop(e));
  $$('.bao, .cham').forEach(e => { if (!e.textContent) e.hidden = true; });
  $$('.trang').forEach(e => e.hidden = e.id !== 'p' + S.trang);
  $$('[data-trang]').forEach(e => e.classList.toggle('on', e.dataset.trang === S.trang));
  $$('.tab:not([data-bn-the])').forEach(e => e.classList.toggle('on', e.dataset.tab === S.tab));   // T124-11: thẻ Bộ não tự giữ trạng thái
  $$('.tabs[data-tg-chon] > [data-tg-tab]').forEach(e => e.classList.toggle('on', e.dataset.tgTab === e.parentElement.dataset.tgChon));   // 0.12.6 T126-03: thẻ màn 07 giữ thẻ đang chọn (CDO SOAT-T126-03)
  danhDauMenuCd(); const p9 = $('#p09'); if (p9) p9.classList.toggle('man2', S.cdMan === 2);   // điện thoại: màn 2 = khối chi tiết
  $('#tieude-tren').innerHTML = (ICO[S.trang] || '') + '<b class="t16 nw">' + (TEN[S.trang] || '') + '</b>';
  const nutDn = $('[data-dangnhap]');   // 0.8.9 (CDA SOAT-KH-088 điểm 3): "Đang xử lý…" theo S.lv riêng; S.dn giữ 07 giá trị
  nutDn.disabled = S.dn === 'khoa' || S.dn === 'khoatk' || S.lv === 'dang';
  if ((S.lv === 'dang') !== nutDn.classList.contains('dang')) {
    if (S.lv === 'dang') { D.nutDn = nutDn.innerHTML; nutDn.innerHTML = icoMau(ICON.loader, 'var(--chu-tren-nut)', 18).replace('<svg', '<svg aria-hidden="true"') + CHU_DN.dang; }
    else nutDn.innerHTML = D.nutDn;
    nutDn.classList.toggle('dang', S.lv === 'dang'); }
  if (S.g === '01') dongTacLv();   // 0.8.9: linh vật màn 01
  datDauMan();   // 0.10.1 (QĐ671 (4)): đầu màn ngoài vùng cuộn
  $$('#tg-vach').forEach(e => e.hidden = S.trang !== '07');   // 0.12.6 T126-03: thanh báo tỷ giá chỉ ở màn 07
  datKeLogo();   // 0.12.6 T126-05: đo lại sau khi đầu màn, thu gọn menu đổi
  if (S.xem === 'mb') { const t = $('nav.tab-duoi'); if (t) document.documentElement.style.setProperty('--cao-tab', t.getBoundingClientRect().height + 'px'); }   // 0.10.1 PD08 (QĐ677): ô nhập bám trên thanh tab; cao thật, không làm tròn (SOAT-GD-0101 (02))
  doiViTri();   // 0.10.1: cụm chuông · âm thanh · chế độ màu cuối hàng đầu màn
  if (S.trang === '08') { veCot(); if (XT) veXem(XT.muon); onCaoLai(); }   // 0.10.1 PD10, PD11: độ rộng / thu gọn cột hội thoại đã nhớ; 0.11.0 PD117 khung xem
  const nt = $('.chan-menu [data-thu]'); if (nt) { const c = S.thu ? 'Mở rộng menu' : 'Thu gọn menu'; nt.setAttribute('aria-label', c); nt.title = c; }   // QĐ676, chữ đã duyệt
  datChanCd();   // 0.10.1 PD27: dải chân màn Cài đặt
  if (S.g === '01' && typeof cgnQuen === 'function') { tkQuenMk(); cgnQuen(); }   // 0.12.8: về màn đăng nhập (đăng xuất, hết phiên) thì bỏ mật khẩu tệp nén, lô của người trước
  if (typeof cgnVao === 'function') cgnVao();   // 0.12.8 T128-03: mở màn 04 → tải danh sách lô; rời màn → thôi hỏi lại
  lvnVe();   // 0.11.0 T10-01: linh vật nổi (màn 01, đang tắt → 0); đặt trước veNhom – bài ban086 test_y52 giữ veNhom cuối ve()
  veNhom();   // Y52: thu gọn nhóm thanh trái
}
// 0.9.0 (QĐ387, khung ii-c2): khổ máy tính bỏ thanh trên, khối chuông + tài khoản (.vi-tri) đặt ngay dưới logo; điện thoại giữ ở thanh trên.
function doiViTri() {
  const vt = $('.vi-tri'), lg = $('nav.menu .logo'), tt = $('.thanh-tren'); if (!vt || !lg || !tt) return;
  // 0.10.1 (QĐ671 (4), PD03): máy tính – cuối hàng đầu màn (#dau-man); màn 08 – cuối hàng tên cuộc (.tc-dau). Hết nổi góc phải (L14 a)
  const dich = S.xem === 'mb' ? tt : S.trang === '08' ? $('#p08 .tc-dau') : $('#dau-man');
  if (dich && (vt.parentElement !== dich || dich.children[dich.children.length - 1] !== vt)) dich.append(vt);
}
// 0.10.1 P1 (QĐ671 (4), QĐ682, QĐ677; PD01): máy tính – đầu màn của trang đang mở ở ô #dau-man ngoài vùng cuộn, chỉ thân trang cuộn;
// màn 08 dùng hàng tên cuộc của khung chat (ô ẩn); điện thoại – mọi đầu màn về đầu trang của mình (cuộn theo nội dung).
function datDauMan() {
  const o = $('#dau-man'); if (!o) return;
  const dang = S.xem !== 'mb' && S.trang !== '08' ? $('#p' + S.trang) : null;
  [...o.children].forEach(d => { if (d.classList.contains('dau-trang') && (!dang || d.dataset.cua !== dang.id)) { const p = $('#' + d.dataset.cua); if (p) p.prepend(d); } });
  const d = dang && dang.querySelector(':scope > .dau-trang');
  if (d) { d.dataset.cua = dang.id; o.prepend(d); }
  o.hidden = !o.querySelector('.dau-trang');
}
// 0.12.6 T126-05 (QĐ869, QĐ870 "A. Thon trơn"; bản vẽ CDO T126-05): đường kẻ chân khối logo – dài 160 (thu gọn 40) giữa thanh trái,
// dày 3 ở giữa nhọn về 0 ở 02 đầu, màu chữ chính; tâm trùng tâm đường kẻ khối đầu màn (#dau-man, màn 08 .tc-dau). Điện thoại không có.
function datKeLogo() {
  const lg = $('nav.menu .logo'); if (!lg) return;
  let k = lg.querySelector('.logo-ke');
  if (!k) { lg.insertAdjacentHTML('beforeend', '<div class="logo-ke" aria-hidden="true"></div>'); k = lg.querySelector('.logo-ke'); }
  if (S.xem === 'mb') { k.hidden = true; return; }
  const dm = [...document.querySelectorAll('#dau-man, #p08 .tc-dau')].find(e => e.offsetParent && e.getBoundingClientRect().height > 0);
  if (!dm) { k.hidden = !k.style['top']; return; }   // màn không có khối đầu: giữ vị trí lần đo trước
  const r = dm.getBoundingClientRect(), vien = parseFloat(getComputedStyle(dm).borderBottomWidth) || 0;
  k.style['top'] = (r.bottom - vien / 2 - lg.getBoundingClientRect().top - 1.5).toFixed(1) + 'px'; k.hidden = false;
}
// KH-090 2.2 (c), CDO P1: 02 bảng thả xuống mở từ cột menu nổi trên cùng (position: fixed), mép trái 08 px, ngay dưới chuông.
function datTha(e, nut) {   // bảng nổi: canh mép phải nút góc phải khung; menu tài khoản mở sang phải mục "Tài khoản" ở thanh trái
  if (S.xem === 'mb' || e.hidden) { e.style['top'] = e.style['left'] = ''; return; }
  const n = (nut || $('[data-chuong]')).getBoundingClientRect();
  if (nut && nut.closest('nav.menu')) { e.style['left'] = Math.round(n.right + 6) + 'px'; e.style['top'] = Math.round(Math.max(8, Math.min(n['top'] - 60, innerHeight - e.offsetHeight - 8))) + 'px'; }
  else { e.style['left'] = Math.round(Math.max(8, n.right - e.offsetWidth)) + 'px'; e.style['top'] = Math.round(n.bottom + 6) + 'px'; }
}
function dongTha() { $$('.tha').forEach(e => e.hidden = true); $$('.ht-hang.mo').forEach(e => e.classList.remove('mo')); }   // P14: bỏ tô hàng đang mở menu ⋯
function dongHop() { $$('.lop').forEach(e => e.hidden = true); }
function mo(id) { dongTha(); $('#' + id).hidden = false; }
// <NHOM> Y52 (QĐ321–QĐ331, QĐ332; bản vẽ Z27 · U40): thu gọn 05 nhóm thanh trái, chỉ khổ máy tính (QĐ329).
// L1 A: 01 nhóm mở 1 lúc, bấm lại thì gập · L2 A: mở trang thì nhóm chứa trang tự mở; anh tự gập thì tiêu đề tô xanh ·
// L3 A: nhóm gập hiện số báo ở tiêu đề, giữ màu, rê chuột "<tên mục>: <số>" · L4 A: thu cả thanh giữ như nay ·
// L5 B: nhóm 01 mục ("Trò chuyện AI") đứng riêng, bỏ tiêu đề · không lưu (QĐ327) · không câu rê chuột ở tiêu đề (QĐ330).
// L6 (cuộn riêng) KHÔNG làm ở bản này: đi cùng QĐ317 B1.
const NHOM = {ds: [], mo: new Set(), trangCu: null};
const NHOM_GIU = 'TRÒ CHUYỆN';   // T124-05 S8 (QĐ842 bản vẽ VB_menu_tm, VB_teptin): nhóm Trò chuyện AI + Bộ não có tiêu đề, không tự gập khi mở trang nhóm khác; bấm ˅ vẫn gập tay
// Hàm thuần (bài kiểm chạy bằng node): ds = [{ten, so: số mục, bao: [{ten, so, do}]}], mo = tên nhóm đang mở, cur = nhóm
// chứa trang đang mở → [{ten, rieng, mo, coTrang, bao}].
const tinhNhom = (ds, mo, cur) => ds.map(g => { const rieng = g.so === 1, m = rieng || mo.has(g.ten);
  return {ten: g.ten, rieng, mo: m, coTrang: !m && g.ten === cur, bao: m ? [] : g.bao}; });
const nhomCua = tr => NHOM.ds.find(g => g.ds.querySelector('[data-trang="' + tr + '"]'));
// 0.10.1 PD13 (QĐ674 bộ A): icon 16 px trước tên 04 nhóm, nét theo màu chữ tên nhóm (currentColor); nhóm ghim TRÒ CHUYỆN có icon từ 0.12.6 (QĐ869 thay phần "không icon" – NHOM_IC_GHIM bên dưới)
const NHOM_IC = {'QUẢN TRỊ TMĐT': 'shopping-bag', 'NĂNG LỰC': 'cpu', 'KẾT NỐI': 'link', 'HỆ THỐNG': 'settings-2'};
const icoNhom = ten => NHOM_IC[ten] && ICON[NHOM_IC[ten]] ? ICON[NHOM_IC[ten]].replace(/color:[^;"]*/, 'color:currentColor').replace(/width="\d+"/, 'width="16"')
  .replace(/height="\d+"/, 'height="16"').replace('class="lucide', 'class="nhom-ic lucide') : '';
// 0.12.6 T126-05 (QĐ869, QĐ870): nhóm ghim TRÒ CHUYỆN có icon message-square 16 px, cùng màu chữ tên nhóm như 04 nhóm (Từ điển icon dòng 268)
const NHOM_IC_GHIM = {'TRÒ CHUYỆN': 'message-square'};
const icoNhomGhim = ten => NHOM_IC_GHIM[ten] && ICON[NHOM_IC_GHIM[ten]] ? ICON[NHOM_IC_GHIM[ten]].replace(/color:[^;"]*/, 'color:currentColor')
  .replace(/width="\d+"/, 'width="16"').replace(/height="\d+"/, 'height="16"').replace('class="lucide', 'class="nhom-ic lucide') : '';
function dungNhom() {   // gom mục của mỗi tiêu đề vào 01 khối, tiêu đề thành nút (01 lần)
  const nav = $('nav.menu'); if (!nav || NHOM.ds.length) return;
  [...nav.querySelectorAll('.nhom')].forEach(h => {   // 0.10.1 PD26: 03 nhóm nằm trong khối giữa .menu-giua
    const ten = h.textContent.trim(), ds = document.createElement('div'); ds.className = 'nhom-ds'; ds.dataset.nhom = ten;
    let n = h.nextElementSibling;
    while (n && n.classList.contains('muc')) { const x = n.nextElementSibling; ds.appendChild(n); n = x; }
    const b = document.createElement('button'); b.type = 'button'; b.className = 'nhom nhom-nut'; b.dataset.nhomNut = ten;
    b.innerHTML = icoNhom(ten) + '<span class="nhom-ten">' + esc(ten) + '</span><span class="nhom-bao"></span><span class="nhom-mt"></span>';
    if (!b.querySelector('.nhom-ic')) b.insertAdjacentHTML('afterbegin', icoNhomGhim(ten));   // 0.12.6 T126-05
    h.replaceWith(b); b.after(ds); NHOM.ds.push({ten, b, ds});
  });
  const c = nhomCua(S.trang); NHOM.mo = new Set([NHOM_GIU, ...(c ? [c.ten] : [])]); NHOM.trangCu = S.trang;
}
const muiTen = mo => ICON[mo ? 'chevron-down' : 'chevron-right'].replace(/color:[^;"]*/, 'color:var(--phu)')
  .replace(/width="\d+"/, 'width="14"').replace(/height="\d+"/, 'height="14"');   // QĐ331
function veNhom() {
  if (!NHOM.ds.length) dungNhom();
  if (!NHOM.ds.length) return;
  const cur = nhomCua(S.trang);
  const giu = NHOM.mo.has(NHOM_GIU);   // S8: nhóm TRÒ CHUYỆN đang mở thì giữ khi đổi trang
  if (S.trang !== NHOM.trangCu) { NHOM.trangCu = S.trang; if (cur) NHOM.mo = new Set([cur.ten]); }   // L2 A
  if (giu) NHOM.mo.add(NHOM_GIU);
  const kq = tinhNhom(NHOM.ds.map(g => ({ten: g.ten, so: g.ds.querySelectorAll(':scope > .muc').length,   // T124-05 S8: nhóm TRÒ CHUYỆN 02 mục (Trò chuyện AI, Bộ não) → hiện tiêu đề như bản vẽ QĐ842
    bao: [...g.ds.querySelectorAll('.bao')].filter(x => !x.hidden && x.textContent.trim())
      .map(x => ({ten: x.closest('.muc').title, so: x.textContent.trim(), do: x.classList.contains('do')}))})),
  NHOM.mo, cur && cur.ten);
  NHOM.ds.forEach((g, i) => { const k = kq[i];
    g.b.hidden = k.rieng; g.ds.classList.toggle('rieng', k.rieng); g.ds.classList.toggle('gap', !k.mo);
    g.ds.classList.toggle('giu', g.ten === NHOM_GIU); g.b.classList.toggle('giu', g.ten === NHOM_GIU);   // S8: khổ thu gọn giữ khoảng cách + vạch ngăn như nhóm ghim cũ; khổ mở rộng cách C (CDO, CPO chọn)
    g.b.classList.toggle('co-trang', k.coTrang); g.b.setAttribute('aria-expanded', String(k.mo));
    g.b.querySelector('.nhom-mt').innerHTML = muiTen(k.mo);
    g.b.querySelector('.nhom-bao').innerHTML = k.bao.map(x => '<span class="bao' + (x.do ? ' do' : '') + '" title="'
      + esc(x.ten + ': ' + x.so) + '">' + esc(x.so) + '</span>').join(''); });   // L3 A
  cuonMucChon();   // 0.11.0 PD23: mục đang chọn ngoài vùng nhìn khối giữa thanh trái → cuộn vào giữa (chỉ khi đổi trang)
}
// T124-05 (CPO chốt 12/12, phương án CDO): mở "Hiện thêm" mà danh sách ở thanh trái còn < 120 px → cả thanh trái cuộn, danh sách hiện đủ
const GD_CUON = 120;
function gdCuon() {
  const nav = typeof document === 'object' && document.querySelector ? document.querySelector('nav.menu') : null, g = nav && nav.querySelector('.gd-sau .gd-ds');
  if (!g) return;
  if (nav.classList.contains('gd-cuon')) { nav.classList.remove('gd-cuon'); nav.scrollTop = 0; }   // bỏ cuộn thì về đầu, không che logo
  if (!g.hidden && g.clientHeight < GD_CUON && g.clientHeight < g.scrollHeight) { nav.classList.add('gd-cuon'); g.scrollIntoView({block: 'nearest'}); }
}
if (typeof addEventListener === 'function') addEventListener('resize', () => gdCuon());
if (typeof addEventListener === 'function') addEventListener('resize', () => datKeLogo());   // 0.12.6 T126-05
function batNhom(ten) { if (NHOM.mo.has(ten)) NHOM.mo.delete(ten); else { const giu = NHOM.mo.has(NHOM_GIU); NHOM.mo.clear(); if (giu) NHOM.mo.add(NHOM_GIU); NHOM.mo.add(ten); } veNhom(); }   // L1 A; S8: mở nhóm khác không gập TRÒ CHUYỆN
// 0.11.0 PD23 (QĐ635; 1024 × 768): đổi trang mà mục đang chọn của khối giữa thanh trái nằm ngoài vùng nhìn → cuộn mục vào giữa
// khối; chỉ chạy khi đổi trang (không giành lại cuộn khi anh tự cuộn thanh trái), chỉ khổ máy tính.
function cuonMucChon() {
  if (S.xem === 'mb' || cuonMucChon.cu === S.trang) return;
  const g = $('nav.menu .menu-giua'), m = g && g.querySelector('[data-trang="' + S.trang + '"]'); if (!m || !m.offsetParent) return;
  cuonMucChon.cu = S.trang; const a = g.getBoundingClientRect(), b = m.getBoundingClientRect();
  if (b['top'] >= a['top'] && b.bottom <= a.bottom) return;
  g.scrollTop += (b['top'] + b.height / 2) - (a['top'] + a.height / 2);
}
// </NHOM>
// Hộp báo nhanh – QĐ413, QĐ417 A, QĐ419 (Quychuan dòng 208), 0 vạch trái (QĐ575). Mọi chỗ gọi ghi rõ loại (HOPBAO-TAM):
// 'loi' icon tròn circle-alert đỏ, giữ tới khi bấm ✕ "Đóng", role alert; 'xong' circle-check xanh lá, tự tắt 3,2 giây, role status;
// 'thongtin' (QĐ667, anh "Chọn B"): icon badge-info màu Thông tin --tin (QĐ562), giữ tới ✕, role status. Máy tính: giữa vùng nội dung.
const MAU_BAO = {loi: ['circle-alert', 'var(--canh)'], xong: ['circle-check', 'var(--dat)'], thongtin: ['badge-info', 'var(--tin)']};
// Quychuan dòng 208 (CDO SC-TOI-0100): máy tính – mép dưới hộp cách đáy khối đang mở 08 px (khối chi tiết Cài đặt, hoặc mép
// dưới vùng nội dung trang), không vượt đáy khối, không che dải chân; điện thoại – trên thanh nút đáy, cách 08 px (không có thì
// cách đáy 16 px + vùng an toàn – CSS). Thay số 28 / 76 px của 0.9.x.
function viTriBao() {
  if (typeof caoNhap === 'function' && caoNhap() > 0) return '';   // 0.11.0 T8-01 PD70: màn 08 – luật CSS #tb-msg.tren-nhap (--cao-nhap + 08 px)
  if (S.xem === 'mb') { const n = $('nav.tab-duoi'), r = n && n.getBoundingClientRect();
    return r && r.height && r['top'] < innerHeight ? (innerHeight - r['top'] + 8) + 'px' : ''; }
  const tr = $('#p' + S.trang), cd = S.trang === '09' && tr && [...tr.querySelectorAll('.cd-ct')].find(x => x.offsetParent);
  if (cd) return (innerHeight - cd.getBoundingClientRect().bottom + 8) + 'px';
  if (!tr || !tr.offsetParent) return '';
  const r = tr.getBoundingClientRect();   // 0.11.0 M23: trang dài hơn cửa sổ (màn 13) – đáy khối dưới mép màn thì hộp vẫn trọn trong cửa sổ (≥ 08 px)
  return Math.max(8, innerHeight - (r.bottom - parseFloat(getComputedStyle(tr).paddingBottom || 0)) + 8) + 'px';
}
// QĐ855 + CDO SOAT-QD855 (2)–(4): cụm "cuộc trò chuyện" không ngắt giữa dòng (khoảng trắng không ngắt) – áp ở hộp báo cho mọi câu,
// công tắc N07, chú thích mã QR; chữ không đổi
function giuCumTC(s) { return String(s).replace(/[Cc]uộc trò chuyện/g, m => m.replace(/ /g, '\u00a0')); }
function bao(t, loai) {
  const e = $('#tb-msg'), loi = loai === 'loi', giu = loai !== 'xong', [ic, mau] = MAU_BAO[loai] || MAU_BAO.loi;
  e.innerHTML = icoMau(ICON[ic], mau, 18)
    + '<span class="f1"></span>' + (giu ? '<button class="nut-ico hb-dong" aria-label="Đóng">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button>' : '');
  e.querySelector('span').textContent = (typeof giuCumTC === 'function' ? giuCumTC : String)(t);
  const d = e.querySelector('.hb-dong'); if (d) d.onclick = () => { e.hidden = true; };
  e.setAttribute('role', loi ? 'alert' : 'status');
  const v = S.xem !== 'mb' && $('#app .vung'), r = v && v.getBoundingClientRect();
  e.style['left'] = r && r.width ? Math.round(r.left + r.width / 2) + 'px' : '';
  const cn = typeof datCaoNhap === 'function' ? datCaoNhap() : 0; e.classList.toggle('tren-nhap', cn > 0);   // 0.11.0 T8-01 PD70: màn 08 – trên ô nhập
  e.style['bottom'] = viTriBao();
  e.hidden = false; clearTimeout(bao.h); if (!giu) bao.h = setTimeout(() => { e.hidden = true; }, 3200);
  bao.loai = loai; if (typeof baoCho === 'function') baoCho();   // 0.11.0 P18 T9-07 QĐ763: hộp thông tin trên ô nhập → vùng tin chừa chỗ
}
function baoBoCuoc() {   // 0.11.0 P18 T9-06 T906-1 (HC-P18-1, CDO 121): đổi cuộc / Trò chuyện mới → hộp báo đang hiện của cuộc cũ ẩn
  const e = typeof document !== 'undefined' && document.querySelector && document.querySelector('#tb-msg'); if (!e) return;
  clearTimeout(bao.h); e.hidden = true;
}
function baoCho() {   // 0.11.0 P18 T9-07 QĐ763 (HC-P18-6 B, CDO 123 T907-1…10): hộp báo thông tin (9) hiện trên ô nhập màn 08 → vùng tin
  // chừa chỗ: đệm dưới .tc-than thêm (đáy vùng tin nhìn thấy − đỉnh hộp) + 08, rồi về đáy nếu đang theo đáy → 0 che hàng nút tin cuối, kể cả
  // tin mới đến (đệm ở .tc-than, veTin chỉ vẽ lại #ds-tin). Hộp ẩn (✕, đổi cuộc, Trò chuyện mới, tự tắt, câu chờ xong) → bộ theo dõi thuộc tính
  // hidden bỏ phần chừa ngay, tin cuối dịch xuống 01 lần. Đo getBoundingClientRect (số thô – G02); 0 chữ mới, 0 màu mới; 0 khóa lưu.
  const d = typeof document !== 'undefined' && document.querySelector ? document : null; if (!d) return;
  const t = d.querySelector('#p08 .tc-than'), e = d.querySelector('#tb-msg'); if (!t || !t.style || !e) return;
  if (!baoCho.mo && typeof MutationObserver === 'function') {
    baoCho.mo = new MutationObserver(() => { if (e.hidden) baoCho(); }); baoCho.mo.observe(e, {attributes: true, attributeFilter: ['hidden']}); }
  if (t.dataset && t.dataset.choBao !== undefined) { t.style['paddingBottom'] = ''; delete t.dataset.choBao; }
  if (e.hidden || bao.loai !== 'thongtin' || !e.classList || !e.classList.contains('tren-nhap') || !t.getBoundingClientRect) return;
  const n = d.querySelector('#p08 .tc-day'), rt = t.getBoundingClientRect(), rb = e.getBoundingClientRect(); if (!rt.height || !rb.height) return;
  const day = Math.min(rt.bottom, n && n.getBoundingClientRect ? n.getBoundingClientRect()['top'] : rt.bottom);   // vùng cuộn là cả trang: đáy = mép trên ô nhập
  const cho = Math.ceil(day - rb['top']) + 8; if (cho <= 0 || !t.dataset) return;
  t.dataset.choBao = cho; t.style['paddingBottom'] = ((parseFloat(getComputedStyle(t).paddingBottom) || 0) + cho) + 'px';
  if (typeof CU === 'object' && CU.theo && typeof vungCuon === 'function') { const c = vungCuon(); if (c) c.scrollTop = c.scrollHeight; } }
function xacnhan(tieu, chu, nut, cb, ico) { const dau = $('#h-xacnhan .hop-dau svg');
  if (dau) { if (!xacnhan.goc) xacnhan.goc = dau.outerHTML; dau.outerHTML = ico ? icoMau(ICON[ico], 'var(--xanh-chu)', 20) : xacnhan.goc; }
  $('#h-xacnhan [data-tieu]').textContent = tieu; $('#xn-chu').innerHTML = chu;
  $('#xn-nut').textContent = nut; D.xnCb = cb; mo('h-xacnhan'); }
const ma6 = goc => $$('.o6', goc).map(i => i.value).join('');
const xoa6 = goc => $$('.o6', goc).forEach(i => i.value = '');

// ---- Màn 01
function hienLoiDn(t, con) { $('#dn-loi').textContent = t; $('#dn-con').textContent = con == null ? '' : hai(con);
  $('#dn-con-cau').hidden = con == null; S.dn = 'sai'; ve(); }
const gioPhut = sec => { const d = theoMui(sec * 1000); return d.slice(11, 16) + (d.slice(0, 10) === homNay() ? '' : ' ngày ' + ngay(d)); };
function hienKhoa(k) {
  S.dn = k.loai === 'taikhoan' ? 'khoatk' : 'khoa'; D.khoaDen = k.den;
  $('#k-thoigian').textContent = k.phut < 60 ? hai(k.phut) + ' phút' : hai(k.phut / 60) + ' giờ';
  $$('.k-luc').forEach(e => e.textContent = gioPhut(k.den)); ve();
}
function loiDangNhap(e, oMa) {
  if (e.status === 429) { hienKhoa(e.ct); return; }
  const con = e.ct && e.ct.con_lai;
  if (oMa) { bao(e.message + (con != null ? ' Còn ' + hai(con) + ' lần thử.' : ''), 'loi'); return; }
  hienLoiDn(e.message, con);
}
async function dangNhap() {
  const ten = $('#dn-ten').value.trim(), mk = $('#mk').value;
  if (!ten || !mk) { hienLoiDn('Bạn nhập tên đăng nhập và mật khẩu.', null); return; }
  if (S.lv === 'dang') return;
  S.lv = 'dang'; ve();   // 0.8.9: nút "Đang xử lý…", linh vật đang làm; mọi nhánh (cả mất kết nối) trả lại ở finally
  try {
    const kq = await api('/dangnhap', {ten, matkhau: mk});
    D.maTam = kq.ma_tam; $('#mk').value = '';
    if (kq.buoc === 'vao') { S.lv = 'xong'; ve(); await vaoPhanMem(); return; }   // QĐ390: 02 lớp đang tắt, máy chủ đã đặt cookie
    if (kq.buoc === 'bat2lop') { $('#qr-2lop').innerHTML = kq.qr_svg; S.dn = 'batdau2lop'; } else S.dn = 'ma2lop';
    ve(); const o = $('[data-s="dn:' + S.dn + '"] .o6'); if (o) o.focus();
  } catch (e) { if (e.status) loiDangNhap(e, false); }
  finally { S.lv = null; ve(); }
}
async function xacNhanMa(nut) {
  const goc = nut.closest('[data-s]'), ma = ma6(goc);
  if (ma.length !== 6) { bao('Bạn nhập đủ 06 số.', 'thongtin'); return; }
  try {
    await api('/dangnhap/ma2lop', {ma_tam: D.maTam, ma});
    S.lv = 'xong'; ve();   // 0.8.9: linh vật xong việc, không thêm thời gian chờ
    if (nut.dataset.xacnhan === 'bat') bao('Đã bật đăng nhập 02 lớp.', 'xong');
    xoa6(goc); $('#qr-2lop').innerHTML = ''; await vaoPhanMem();
  } catch (e) { xoa6(goc); if (e.status === 429) { hienKhoa(e.ct); return; }
    if (/hết hạn/.test(e.message)) { S.dn = 'hethan'; ve(); bao(e.message, 'loi'); return; } loiDangNhap(e, true); }
  finally { S.lv = null; ve(); }
}

// <LINHVAT> 0.8.9 (QĐ364, QĐ368, QĐ371): linh vật màn 01 đổi động tác theo S.lv || S.dn; chào mừng 01 lần khi màn 01 hiện.
// Giảm chuyển động hoặc máy yếu (CDA SOAT-KH-088 2a) → lớp .tinh trên #s01, bỏ chào mừng. Lỗi ở đây không chặn ve() (L3 d).
const CHU_DN = {hien: 'Hiện mật khẩu', an: 'Ẩn mật khẩu', dang: 'Đang xử lý…'};   // bảng chữ QĐ369 (6); quy chuẩn 5.1
const LV = {matkhau: 'cho', dang: 'danglam', sai: 'loi', khoa: 'loi', khoatk: 'loi', hethan: 'loi', ma2lop: 'chay', batdau2lop: 'chay', xong: 'xong'};
const lvTinh = () => matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.hardwareConcurrency <= 2
  || (navigator.deviceMemory > 0 && navigator.deviceMemory <= 2);
const LVC = {pha: '', da: false};   // chào mừng: 'vao' (0–1,8 giây) → 'chao' (1,8–3,6 giây) → đứng chờ
function dongTacLv() {
  try {
    const s01 = $('#s01'), tinh = lvTinh(); s01.classList.toggle('tinh', tinh);
    if (!LVC.da) { LVC.da = true;
      if (!tinh) { LVC.pha = 'vao'; setTimeout(() => { LVC.pha = 'chao'; dongTacLv(); }, 1800); setTimeout(() => { LVC.pha = ''; dongTacLv(); }, 3600); } }
    const dt = LVC.pha && !S.lv && S.dn === 'matkhau' ? LVC.pha : (LV[S.lv || S.dn] || 'cho');
    $$('.lv-o', s01).forEach(o => { o.className = 'lv-o lv-xanh dt-' + dt; });
  } catch (e) { /* linh vật lỗi: bỏ qua, ô đăng nhập vẫn dùng được */ }
}
addEventListener('pointermove', e => { const s01 = $('#s01');   // phông nền: lớp xa – gần lệch theo con trỏ (chỉ màn 01, không tĩnh)
  if (S.g !== '01' || !s01 || s01.classList.contains('tinh')) return;
  s01.style.setProperty('--mx', (e.clientX / innerWidth - .5).toFixed(3)); s01.style.setProperty('--my', (e.clientY / innerHeight - .5).toFixed(3)); });
// </LINHVAT>

// <LVNOI> 0.11.0 T10-01 – linh vật nổi mọi trang sau đăng nhập (QĐ424, QĐ425, QĐ456; bản vẽ DM QĐ692 lv_noi.js; CDA 81, phiếu 23
// mục 85; CPO L1–L6 06/12/2026, TRA-HOI-T1001; hợp đồng HD-T1001: gốc #lvn.lvn ngoài #s01, nút .lvn-than, data-ra="1" khi bước ra,
// data-keo khi kéo; khóa igm360_lv_y số 0–1 kẹp 0,06–0,94, igm360_lv_tat = "1" là tắt; giá trị hỏng / trình duyệt chặn lưu → mặc định).
// Điện thoại (CPO T1001-KEP-DT; QĐ442 đk 1, QĐ424; CDO 126 mục 8): kẹp theo thanh trên / dưới đo thật – tâm ≥ đáy thanh trên
// + nửa cỡ + 08, tâm ≤ đỉnh thanh dưới − nửa cỡ − 08; đo 01 lần mỗi lần vẽ / đổi khổ (lvnBien), không đo lúc kéo, không ghi khóa mới.
// Thân = bản sao hình linh vật 3D màn 01 (dangnhap3d.css :is(#s01,.lvn)), bỏ bệ xanh + dấu xong / lỗi; T10-03: giữ bóng đất, vẻ
// mặt theo lượt (LVL); cỡ theo khóa igm360_lv_co (T10-04, mặc định máy tính 72, điện thoại < 700 điểm ảnh 52); bấm bước ra kèm menu nhanh / nép (T10-08, khối <LVMENU>);
// 0 phím mũi tên (L4: mã gốc linh vật không có); z 15 dưới mọi thanh, menu, lớp hộp (L5); máy yếu / giảm chuyển động → .tinh (L6).
const CHU_LVN = {mo: 'Mở menu linh vật', ten: 'Linh vật',   // QĐ692 L13 nhãn đọc; tên dòng, ngăn theo ảnh LV_S_*_Macdinh
  // dòng phụ: 0.11.2 T11-04 (QĐ795 02 mép, thay L01 "mép phải") – chữ anh duyệt R1 cột A (QĐ800)
  phu: 'Nổi ở\u00a0mép\u00a0màn\u00a0hình mọi\u00a0trang, đổi\u00a0vẻ\u00a0mặt theo\u00a0việc\u00a0AI đang\u00a0làm. Bấm\u00a0để\u00a0mở menu\u00a0nhanh; kéo\u00a0để\u00a0đổi\u00a0chỗ, thả\u00a0sát\u00a0mép thì\u00a0nép\u00a0vào.'};   // \u00a0: giữ liền cụm từ khi xuống dòng (CDO đo 08 khổ, 0.11.2)
const LVN = {ky: 'igm360_lv_y', tat: 'igm360_lv_tat', keo: null, boBam: false, bien: [.06, .94]};
// 0.11.2 T11-04 (QĐ795, QĐ798) – mép trái / phải như mã gốc linh vật.
// Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/pet.js – viết lại:
// kéo qua nửa màn thì đổi mép (pet.js 933–945); thả cách mép > nửa cỡ thì đứng ngoài hiện đủ thân, ném sát mép thì nép (pet.js 951–963);
// data-ngoai (đứng ngoài) tách khỏi data-ra (bước ra kèm menu T10-08) như data-out / data-menu (pet.js 895–902): đóng menu khi đang đứng
// ngoài thì vẫn đứng ngoài; mở lại trang thì nép (pet.js 450). Khóa igm360_lv_ben = trai / phai; vắng, lạ, chặn lưu → phai (chuanHoa
// pet.js 425–431); chiều cao vẫn igm360_lv_y. Không chừa lề trái, không kẹp theo thanh trái (CPO 09/12/2026 09:27 theo QĐ778, QĐ795).
const LVN_BEN = 'igm360_lv_ben';
const lvnBen = () => (lvnDoc(LVN_BEN) === 'trai' ? 'trai' : 'phai');
const lvnDt = () => innerWidth < 700;
function lvnY(v, dt) {   // giá trị khóa → tâm theo phần chiều cao; vắng, rỗng, không phải số, ngoài 0–1 → 0,5 / điện thoại 0,45
  const s = typeof v === 'string' && v.trim() !== '' ? Number(v) : NaN;
  return lvnKep(Number.isFinite(s) && s >= 0 && s <= 1 ? s : (dt ? .45 : .5));
}
const lvnKep = y => Math.min(LVN.bien[1], Math.max(LVN.bien[0], y));
function lvnBien(dt, co) {   // [tâm thấp nhất, cao nhất] theo phần chiều cao; khổ không có thanh cố định: 0,06–0,94
  let a = .06, z = .94;
  if (!(innerHeight > 0)) return [a, z];
  const H = innerHeight, khung = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect(); return r.height > 0 ? r : null; };
  if (dt) {
    const tr = khung('header.thanh-tren'), du = khung('nav.tab-duoi');
    if (tr && tr['top'] <= 1) a = Math.max(a, (tr.bottom + co / 2 + 8) / H);
    if (du && du.bottom >= H - 1) z = Math.min(z, (du['top'] - co / 2 - 8) / H);
    if (a > z) a = z = (a + z) / 2;   // màn quá thấp: đứng giữa 02 thanh
  } else {   // KEP-MT (CPO 06/12/2026; QĐ424 "không che nút", QĐ442 đk 1; CDO 126 mục 10): máy tính – cụm nút đầu màn .vi-tri (chuông,
    // âm thanh, Chế độ màu; hàng đầu màn / hàng tên cuộc màn 08) → tâm ≥ đáy cụm + nửa cỡ + 08; cụm không nằm 1/3 trên thì bỏ qua; dưới giữ 0,94
    const vt = khung('.vi-tri');
    if (vt && vt['top'] < H / 3) a = Math.min(z, Math.max(a, (vt.bottom + co / 2 + 8) / H));
  }
  return [a, z];
}
const lvnDoc = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const lvnGhi = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* chặn lưu: chỉ mất phần nhớ */ } };
const lvnTat = () => lvnDoc(LVN.tat) === '1';
const lvnDatY = (g, y) => { g.style['top'] = (lvnKep(y) * 100).toFixed(2) + '%'; };
// 0.11.0 T10-03 – vẻ mặt theo lượt AI (QĐ424; CDO 128 V1–V10; CPO 10:00 + 10:08). Trạng thái lấy từ sự kiện lượt trong theoLuot, không đọc
// dòng trạng thái bong bóng (CDO 128 mục 2). Như mã gốc linh vật (QĐ721, tailieu/Songuongoc.md): Xong giữ 1.700 ms rồi về Nghỉ (pet.js 259); Dừng về Nghỉ, không diễn Xong
// (pet.js 1080); luồng đóng → Nghỉ (app.js 1596 turnDone); không chào ngoài màn 01 (pet.js 257–262 không có chào – T3-4).
const LV_LUOT = {buoc: 'chay', lam_lai: 'chay', chu: 'danglam', xong: 'xong', loi: 'loi', dung: 'cho'};
const LVL = {tt: 'cho', id: null, hen: 0, giu: 1700};   // TẠM HC-C10-10 (dung gồm cả chờ duyệt → Nghỉ), HC-C10-11 (Lỗi giữ 1.700 ms như Xong) – chờ anh duyệt
function lvTheoLuot(tt) {   // đặt lớp dt-* cho linh vật nổi đang có; Xong / Lỗi tự về Nghỉ sau LVL.giu ms; lượt mới hủy hẹn cũ
  clearTimeout(LVL.hen); LVL.hen = 0; LVL.tt = tt;
  if (tt === 'xong' || tt === 'loi') LVL.hen = setTimeout(() => { LVL.hen = 0; lvTheoLuot('cho'); }, LVL.giu);
  try { const g = document.getElementById('lvn'), o = g && g.querySelector('.lv-o'); if (o) o.className = 'lv-o lv-xanh dt-' + tt;
    const ar = g && g.querySelector('.ar'); if (ar) ar.dataset.tt = tt; }   // T10-06 (QĐ445): vành ảnh riêng theo cùng trạng thái
  catch (e) { /* linh vật lỗi: bỏ qua, trang vẫn dùng được */ }
}
function lvLuotMoi(id) { if (LVL.id !== id) { LVL.id = id; lvTheoLuot('chay'); } }   // nối lại cùng lượt (moHt luot_dang): giữ, sự kiện phát lại đặt tiếp
function lvSuKien(e) { const tt = e && LV_LUOT[e.loai]; if (tt && (tt !== LVL.tt || LVL.hen)) lvTheoLuot(tt); }
// Tối (CPO TRA-HOI-T1003-TOI: A; QĐ692 (1) bộ vẻ mặt Sáng / Tối, QĐ558): lớp .lv-toi trên .lvn theo html.toi – màu ở dangnhap3d.css
const lvnToi = () => !!(document.documentElement && document.documentElement.classList.contains('toi'));
function lvnMau() { const g = document.getElementById('lvn'); if (g) g.classList.toggle('lv-toi', lvnToi()); }   // đổi chế độ lúc đang mở
if (typeof MutationObserver === 'function' && typeof document === 'object' && document.documentElement)
  new MutationObserver(lvnMau).observe(document.documentElement, {attributes: true, attributeFilter: ['class']});
// 0.11.0 T10-04 – cỡ linh vật 44–150 ở Cài đặt › Linh vật (QĐ431 + đính chính 25/11/2026 22:08; bản vẽ DM QĐ692 lv_cd.js 48,
// lv_noi.js 117–119; CDO 129 C1–C12; CPO CHỐT R1–R5). Khóa trình duyệt igm360_lv_co (chuỗi số, 01 khóa chung máy tính / điện thoại);
// vắng, không phải số, ≤ 0 → 72 máy tính / 52 điện thoại; số → kẹp 44–150 → làm tròn về bước 02 tính từ 44, cách đều lấy số lớn như
// thanh trượt gốc (R4); điện thoại hiện tối đa 100, thanh + nhãn giữ số đã chọn (R3); 04 mức chỉ là tên trên nhãn, 0 nút. Màn Trò
// chuyện (08) lúc nép hiện min(cỡ, 72), bước ra đúng cỡ (QĐ701); màn khác nép 48% đúng cỡ. Không lưu máy chủ (Tasklist T10-04).
const CHU_LVCO = {ten: 'Kích cỡ', phu: 'Linh vật ở mép màn đổi cỡ ngay khi kéo.', doc: 'Kích cỡ linh vật'};   // QĐ692 L03, L04, L14
const LV_CO = {ky: 'igm360_lv_co', min: 44, max: 150, buoc: 2, tranDt: 100, nep08: 72, hien: 72,
  muc: [[52, 'Nhỏ'], [72, 'Vừa'], [96, 'Lớn'], [124, 'Rất lớn']]};
function lvCoChon(v, dt) {   // giá trị khóa → cỡ đã chọn (R4)
  const n = typeof v === 'string' && v.trim() !== '' ? Number(v) : NaN;
  if (!Number.isFinite(n) || n <= 0) return dt ? 52 : 72;
  const k = Math.min(LV_CO.max, Math.max(LV_CO.min, n));
  return LV_CO.min + Math.round((k - LV_CO.min) / LV_CO.buoc) * LV_CO.buoc;
}
function lvCoNhan(px) {   // "tên mức gần nhất · số px"; cách đều 02 mức thì lấy mức nhỏ (62 → Nhỏ, 84 → Vừa, 110 → Lớn)
  let b = LV_CO.muc[0]; for (const m of LV_CO.muc) if (Math.abs(m[0] - px) < Math.abs(b[0] - px)) b = m;
  return b[1] + ' · ' + px + ' px';
}
function lvnCo(g) {   // cỡ hiện lúc nép tối đa 72: máy tính màn Trò chuyện (QĐ701), điện thoại MỌI màn (QĐ767); bước ra, kéo đúng cỡ hiện
  const c = (S.trang === '08' || lvnDt()) && g.dataset.ra !== '1' && g.dataset.ngoai !== '1' ? Math.min(LV_CO.hien, LV_CO.nep08) : LV_CO.hien;   // T11-04: đứng ngoài = đủ cỡ
  LVN.co = c; g.style.setProperty('--co', c + 'px'); g.style.setProperty('--k', (c / 206).toFixed(4));
}
function lvnLe(co) {   // SUA-T1006-H13 (CPO áp A; QĐ424 "không che nút", QĐ767 dòng 6139 máy tính CPO tự quyết theo QĐ424; CDO 130 mục 7):
  // máy tính, linh vật đang hiện, trừ trang 08 (QĐ701 nép 72): lề phải trang = max(28, lộ − 30), lộ = round(cỡ × 0,52) – phần linh vật nép
  // lộ ra (.lvn-than translateX 48%); cỡ ≤ 111 giữ 28. co = 0: linh vật tắt / điện thoại (CSS lvn-bat 38) → bỏ lề riêng
  const le = co ? Math.max(28, Math.round(co * 0.52) - 30) : 28;
  document.querySelectorAll('.trang:not(#p08)').forEach(t => { t.style.paddingInlineEnd = le > 28 ? le + 'px' : ''; });
}
function lvCoKeo(r) {   // kéo / bàn phím trên thanh: lưu khóa, nhãn, linh vật đổi cỡ ngay (L04); đang bước ra giữ thế ra (R5)
  const v = lvCoChon(String(r.value), lvnDt()); LV_CO.tam = v; lvnGhi(LV_CO.ky, String(v));
  r.setAttribute('aria-valuetext', lvCoNhan(v)); const so = document.getElementById('lv-co-so'); if (so) so.textContent = lvCoNhan(v);
  lvnVe(); return v;
}
// 0.11.0 T10-06 – ảnh riêng thay linh vật + vành theo lượt (QĐ429, QĐ445, QĐ431; bản vẽ DM QĐ692 lv_tn.js ar / ar_css; CDO 130 H2, H5, H8–H12;
// CDA 90.2 A4, A5, A8). Tên ảnh máy chủ trả (T10-05) kiểm mẫu trước khi ghép đường, đặt bằng setAttribute, 0 innerHTML có tên (A4); ảnh
// hỏng / mất tệp → về linh vật gốc ngay, 0 lời gọi (A5); vành chỉ CSS theo data-tt = trạng thái lượt LVL (A8). Lời gọi máy chủ ở <LVANH>.
const LV_ANH = {ten: null, mau: /^[0-9a-f]{20}\.(png|jpg|webp|gif)$/};
const lvAnhUrl = t => typeof t === 'string' && LV_ANH.mau.test(t) ? '/api/linhvat/anh_rieng/' + t : null;
function lvnAr(ten, tt) {   // khung ảnh riêng như bản vẽ DM (lv_tn.js ar): bóng đất · ảnh tròn · vành · dấu "!"; cỡ theo --co
  const u = lvAnhUrl(ten); if (!u) return null;
  const d = document.createElement('div'); d.className = 'ar cach-a'; d.dataset.tt = tt; d.setAttribute('aria-hidden', 'true');
  d.innerHTML = '<div class="ar-dat"></div><div class="ar-hinh"><img alt=""></div><svg class="ar-vanh" viewBox="0 0 100 100" aria-hidden="true">'
    + '<circle cx="50" cy="50" r="50" pathLength="360"/></svg><span class="ar-huy" aria-hidden="true"><svg viewBox="2 2 30 30">'
    + '<rect x="15" y="8" width="4" height="12.5" rx="2"/><circle cx="17" cy="25" r="2.5"/></svg></span>';
  const im = d.querySelector('img'); im.addEventListener('error', () => lvAnhHong(ten)); im.setAttribute('src', u); return d;
}
function lvnHinh(sk) {   // đổ hình vào .sk: ảnh riêng (tên hợp lệ) hoặc bản sao linh vật gốc
  if (sk.replaceChildren) sk.replaceChildren();
  const ar = LV_ANH.ten ? lvnAr(LV_ANH.ten, LVL.tt) : null; if (ar) { sk.appendChild(ar); return; }
  const mau = document.querySelector('#s01 .sk-dt .lv-o');   // chép hình, không chép id (defs SVG ở màn 01 dùng chung – CDA 85 G7)
  if (mau) { const v = mau.cloneNode(true); v.className = 'lv-o lv-xanh dt-' + LVL.tt;   // T10-03: dựng lại (đổi khổ, tắt / bật) mang trạng thái lượt
    const be = v.querySelector('.be'); if (be) be.remove();   // CDA 85 G5: không chép bệ; T10-03 (QĐ442 d, CDO 128 V6): giữ bóng đất .lv-dat
    v.querySelectorAll('.huy').forEach(x => x.remove());
    sk.appendChild(v); }
}
function lvAnhDoi(ten) {   // đặt ảnh đang dùng (tên hợp lệ hoặc null) rồi đổ lại thân linh vật nổi đang có
  LV_ANH.ten = lvAnhUrl(ten) ? ten : null;
  const sk = document.querySelector('#lvn .sk'); if (sk) lvnHinh(sk);
}
function lvAnhHong(ten) {   // A5: ảnh không tải được (tệp mất, tên cũ) → linh vật gốc; ngăn Cài đặt đang mở thì vẽ lại dòng Hình
  if (LV_ANH.ten !== ten) return; lvAnhDoi(null);
  if (S.trang === '09' && S.tab === 'linhvat' && typeof veLinhVat === 'function') veLinhVat();
}
function lvnRa(g, ra, phim) {   // bước ra / nép – T10-08: bước ra kèm menu nhanh (bản vẽ DM QĐ692; khối <LVMENU>), nép thì đóng menu
  g.dataset.ra = ra ? '1' : '0'; lvnCo(g);
  if (typeof lvmBat === 'function') lvmBat(g, ra, phim);
}
function lvnDung() {
  const g = document.createElement('div'); g.id = 'lvn'; g.className = 'lvn'; g.dataset.ra = '0';
  const b = document.createElement('button'); b.type = 'button'; b.className = 'lvn-than'; b.setAttribute('aria-label', CHU_LVN.mo);
  b.setAttribute('aria-haspopup', 'menu'); b.setAttribute('aria-expanded', 'false');   // T10-08: nút mở menu nhanh (bản vẽ DM QĐ692 lv_noi.js 124)
  const sk = document.createElement('span'); sk.className = 'sk'; sk.setAttribute('aria-hidden', 'true');
  lvnHinh(sk);   // T10-06: ảnh riêng hoặc linh vật gốc
  b.appendChild(sk); g.appendChild(b);
  b.addEventListener('pointerdown', ev => { if (ev.button !== 0) return; LVN.keo = {id: ev.pointerId, x: ev.clientX, y: ev.clientY, dang: false, ngoai: g.dataset.ngoai};
    try { b.setPointerCapture(ev.pointerId); } catch (e) { /* trình duyệt cũ: kéo trong nút */ } });
  b.addEventListener('pointermove', ev => { const k = LVN.keo; if (!k || k.id !== ev.pointerId) return;
    if (!k.dang && Math.abs(ev.clientX - k.x) + Math.abs(ev.clientY - k.y) < 5) return;
    if (!k.dang && g.dataset.ra === '1') lvnRa(g, false);   // T10-08: bắt đầu kéo thì đóng menu
    k.dang = true; g.dataset.keo = '1'; g.dataset.ben = ev.clientX < innerWidth / 2 ? 'trai' : 'phai';   // T11-04: qua nửa màn đổi mép (pet.js 943)
    lvnDatY(g, ev.clientY / innerHeight); });
  const tha = (ev, huy) => { const k = LVN.keo; if (!k || k.id !== ev.pointerId) return; LVN.keo = null; if (!k.dang) return;
    delete g.dataset.keo;   // T11-04: hủy → trả mép, chỗ, thế đứng đã có; thả → cách mép > nửa cỡ thì đứng ngoài, sát mép thì nép (pet.js 961–962)
    if (huy) { g.dataset.ben = lvnBen(); if (k.ngoai) g.dataset.ngoai = k.ngoai; else delete g.dataset.ngoai; }
    else g.dataset.ngoai = Math.min(ev.clientX, innerWidth - ev.clientX) > (LVN.co || 0) * 0.5 ? '1' : '0';
    lvnRa(g, false);   // thả: hút về mép gần nhất (QĐ424, QĐ456, QĐ795); Trò chuyện nép tối đa 72 (QĐ701)
    lvnLeBen(g, lvnDt());
    if (huy) { lvnDatY(g, lvnY(lvnDoc(LVN.ky), lvnDt())); return; }
    const y = lvnKep(ev.clientY / innerHeight); lvnDatY(g, y); lvnGhi(LVN.ky, String(+y.toFixed(4))); lvnGhi(LVN_BEN, g.dataset.ben);
    if (typeof lvVtGui === 'function') lvVtGui(g.dataset.ben, +y.toFixed(4));   // T11-05: lưu theo người (khối <LVVT>)
    LVN.boBam = true; setTimeout(() => { LVN.boBam = false; }, 0); };
  b.addEventListener('pointerup', ev => tha(ev, false)); b.addEventListener('pointercancel', ev => tha(ev, true));
  b.addEventListener('click', ev => { if (LVN.boBam) { LVN.boBam = false; return; } lvnRa(g, g.dataset.ra !== '1', !!ev && ev.detail === 0); });
  b.addEventListener('keydown', ev => { if (ev.key === 'Escape' && g.dataset.ra === '1') { ev.preventDefault(); ev.stopPropagation(); lvnRa(g, false); } });
  document.body.appendChild(g); return g;
}
function lvnVe() {   // cuối ve() và khi đổi khổ: màn 01 / đang tắt → gỡ hẳn; còn lại đúng 01, đúng cỡ, chỗ đã nhớ
  try {
    let g = document.getElementById('lvn');
    // QĐ767 (HC-C10-13 A, anh 06/12/2026): lớp lvn-bat trên body khi linh vật nổi đang hiện – điện thoại chừa lề phải 38 (CSS <LVNOI>)
    if (S.g === '01' || lvnTat()) { if (g) g.remove(); LVN.keo = null; document.body.classList.toggle('lvn-bat', false); lvnLe(0); return; }
    document.body.classList.toggle('lvn-bat', true);
    if (!g) g = lvnDung();
    const dt = lvnDt(), k = lvnDoc(LV_CO.ky), chon = lvCoChon(k === null && LV_CO.tam ? String(LV_CO.tam) : k, dt);   // T10-04; chặn lưu: giữ cỡ vừa kéo trong phiên
    const co = LV_CO.hien = dt ? Math.min(chon, LV_CO.tranDt) : chon;   // điện thoại hiện tối đa 100 (R3)
    g.classList.toggle('dt', dt); g.classList.toggle('tinh', lvTinh()); g.classList.toggle('lv-toi', lvnToi());
    if (!LVN.keo) g.dataset.ben = lvnBen();   // T11-04: mép đã nhớ
    lvnCo(g);
    LVN.bien = lvnBien(dt, co);   // đo thanh sau khi đặt cỡ, ngoài setProperty (G02)
    if (!LVN.keo) lvnDatY(g, lvnY(lvnDoc(LVN.ky), dt));
    lvnLeBen(g, dt);   // H13: sau cùng – lỗi ở đây không chặn đặt cỡ, chỗ
  } catch (e) { /* linh vật lỗi: bỏ qua, trang vẫn dùng được */ }
}
function lvnLeBen(g, dt) { try { lvnLe(dt || g.dataset.ben === 'trai' ? 0 : LV_CO.hien); } catch (e) { /* lề lỗi: không chặn thả, vẽ */ } }   // T11-04: lề phải máy tính chỉ khi ở mép phải (QĐ795)
function lvnGat(bat) { lvnGhi(LVN.tat, bat ? null : '1'); lvnVe(); }   // Cài đặt › Linh vật: bật = xóa khóa tắt, chỗ nhớ giữ riêng
if (typeof addEventListener === 'function') addEventListener('resize', () => lvnVe());
// </LVNOI>

// <LVANH> 0.11.0 T10-06 – tải ảnh riêng / về linh vật gốc ở Cài đặt › Linh vật (QĐ429; chữ QĐ569 (7) CHU_G3['7'], QĐ692 L02, L11; bản vẽ
// DM lv_cd.js 45–47; CDO 130 H1–H7; CDA 90.2 A1–A3, A6, A7, A10). Lời gọi máy chủ để ngoài <LVNOI> (lvnVe 0 lời gọi – K12, A6): đúng 01 GET khi
// vào phần mềm; tải / về gốc dùng ngay tên máy chủ trả về. 0 khóa trình duyệt mới (A7). 403 chi_chu: chưa có chữ duyệt → không báo chữ mới (A10).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): phần thu nhỏ ảnh –
// dashboard/agent-avatar.js thuNho 201–217 → lvThuNho, uploadImage 218–226 → lvAnhTai; viết lại, sửa: giải mã bằng createImageBitmap thay Image + blob: (CSP img-src 'self' data: – A2),
// gửi byte thô qua api() (máy chủ T10-05 không multipart – A3), loại SVG / loại không nhận trước khi giải mã (QĐ429), 0 chặn cỡ ở trình duyệt như mã gốc.
const CHU_LVANH = {ten: 'Hình', loi: 'Không tải được ảnh này.',   // QĐ692 L02, L11
  khoa: 'Chỉ tài khoản Chủ đổi hình linh vật'};   // TẠM (QĐ648) – CPO HC-C10-12 A (QĐ723; mẫu QĐ651 / QĐ652 "Chỉ tài khoản Chủ đổi …"; máy chủ 403 chi_chu)
const LVA = {loi: false, dang: false, nhan: ['image/png', 'image/jpeg', 'image/webp', 'image/gif']};
async function lvThuNho(f) {   // → Blob WEBP vuông ≤ 256 (bỏ EXIF, GIF lấy khung đầu); không phải ảnh nhận / không giải mã được → lỗi, 0 lời gọi
  if (!f || (f.type && !LVA.nhan.includes(f.type)) || /\.svg$/i.test(f.name || '')) throw new Error('loai');
  const bm = await createImageBitmap(f), w = bm.width, h = bm.height, s = Math.min(w, h);
  if (!s) { if (bm.close) bm.close(); throw new Error('decode'); }
  const n = Math.min(256, s), c = document.createElement('canvas'); c.width = c.height = n;
  c.getContext('2d').drawImage(bm, (w - s) / 2, (h - s) / 2, s, s, 0, 0, n, n); if (bm.close) bm.close();
  return await new Promise((ok, fail) => c.toBlob(b => b ? ok(b) : fail(new Error('encode')), 'image/webp', 0.9));
}
async function lvAnhNap() {   // 01 GET khi vào phần mềm: tên ảnh đang dùng → linh vật nổi; lỗi đọc → giữ linh vật gốc
  try { const d = await api('/linhvat/anh_rieng'); lvAnhDoi(d && d.anh); } catch (e) { /* giữ linh vật gốc */ }
  if (S.trang === '09' && S.tab === 'linhvat') veLinhVat();
}
async function lvAnhTai(f) {   // thu nhỏ → POST byte thô; 400 / tệp lỗi → hộp báo L11 + quy cách, ảnh đang dùng giữ nguyên
  if (LVA.dang) return; LVA.dang = true; LVA.loi = false; veLinhVat();
  try {
    let b; try { b = await lvThuNho(f); } catch (e) { LVA.loi = true; return; }
    const d = await api('/linhvat/anh_rieng', b); lvAnhDoi(d && d.anh);
  } catch (e) { if (e.matKetNoi) bao(cau(e.message), 'loi'); else if (e.status === 400) LVA.loi = true; }
  finally { LVA.dang = false; veLinhVat(); }
}
async function lvAnhGoc() {   // "Về linh vật gốc": POST /goc → linh vật gốc
  LVA.loi = false;
  try { await api('/linhvat/anh_rieng/goc', {}); lvAnhDoi(null); } catch (e) { if (e.matKetNoi) bao(cau(e.message), 'loi'); }
  veLinhVat();
}
if (typeof document === 'object' && document.addEventListener)   // bài cắt khối Màn 01 chạy ngoài trình duyệt (test_dangnhap3d)
  document.addEventListener('change', ev => { const i = ev.target; if (!i || !i.matches || !i.matches('[data-lvanh-tep]')) return;
    const f = i.files && i.files[0]; i.value = ''; if (f) lvAnhTai(f); });
// </LVANH>

// <LVVT> 0.11.2 T11-05 – nhớ chỗ linh vật nổi theo người khi đổi máy (QĐ799 "A. Làm cả 02 việc"; CDA KT-LV-MAYCHU phương án D,
// KT-QD799). Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/pet.js
// ghiServer 391–402 (gửi khi thả, lỗi mạng bỏ qua – trình duyệt đã giữ), 1133–1140 (vẽ theo trình duyệt trước, hỏi máy chủ, có
// bản thì đè) – viết lại: đường riêng /linhvat/vitri theo người (đầu tệp hồ sơ), không phải tệp cài đặt chung. Lời gọi máy chủ để
// ngoài <LVNOI> (lvnVe 0 lời gọi): đúng 01 GET khi vào phần mềm; đã thả trong lúc chờ GET thì giữ chỗ vừa thả.
const LVV = {tha: false};
async function lvVtNap() {
  try {
    const d = await api('/linhvat/vitri'), v = d && d.vitri;
    if (LVV.tha || !v || (v.ben !== 'trai' && v.ben !== 'phai') || typeof v.y !== 'number' || !(v.y >= .06 && v.y <= .94)) return;
    lvnGhi(LVN.ky, String(v.y)); lvnGhi(LVN_BEN, v.ben); lvnVe();
  } catch (e) { /* lỗi mạng / máy chủ: giữ chỗ trình duyệt */ }
}
function lvVtGui(ben, y) {   // gọi từ lvnDung khi thả (không gọi lúc kéo); gửi không chờ
  LVV.tha = true;
  try { api('/linhvat/vitri', {ben, y}).catch(() => { /* giữ chỗ trình duyệt */ }); } catch (e) { /* như trên */ }
}
// </LVVT>

// <LVMENU> 0.11.0 T10-08 – menu nhanh khi bấm linh vật (QĐ424, QĐ428 05 mục mặc định, QĐ454 "như mã gốc", QĐ692 bản vẽ DM lv_noi.js
// menuHtml / MUC / LYDO; chữ QĐ569 (1), (2); CPO HOI-T1008 (1)–(3); Tasklist_0110 T10-08; Dauvao_Cum10_CTO T10-08; máy chủ T10-07
// GET /linhvat/menu → {menu: {trangthai, rev, muc}}). Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md,
// tailieu/Songuongoc.md): dashboard/pet.js veMenu, moMenu, ghimMenuTrongMan, bấm mục (991–1012: bấm hộ nút thật); pet-menu.js why
// (138–152: mục chưa chạy được giữ chỗ, mờ + lý do) – viết lại cho 04 loại mục của IGM360.
// - Bấm linh vật: bước ra + menu đúng danh sách, đúng thứ tự đã lưu; vẽ lại mỗi lần mở (nhãn mic, lý do theo trạng thái lúc mở – pet.js 903).
// - Nhãn, lý do gán bằng textContent (câu hỏi mẫu, lối tắt do người dùng đặt – không innerHTML); mục mã lạ không vẽ, không chạy.
// - Chạy: màn, lối tắt → bấm hộ mục thanh trái (giữ chặn chế độ an toàn, nạp màn của bộ bấm chung); hành động → bấm hộ nút thật / hàm có
//   sẵn; câu hỏi mẫu → điền ô nhập (gán value) hoặc gửi bằng guiTin.
// - Đóng: chọn mục, bấm lại linh vật, Esc, bấm ra ngoài, lăn / vuốt ngoài menu (Tasklist T10-08: bước ra ở 1024 đè thanh cuộn Cài đặt
//   .cd-than → đóng menu / nép khi cuộn; QĐ442 đk 2, CPO 09:26 giữ K3).
// - Menu không tràn mép (pet.js ghimMenuTrongMan; bản vẽ dat() cách mép 08), không đè thanh trên / dưới điện thoại, cụm nút đầu màn máy
//   tính (QĐ424 "không che nút"; cùng cách đo lvnBien); cao hơn chỗ trống thì cuộn trong menu.
const CHU_LVM = {dong: 'Đóng menu linh vật', menu: 'Menu linh vật',   // bản vẽ DM QĐ692 lv_noi.js 97, 125
  tat: 'Đã tắt linh vật. Bật lại ở Cài đặt › Linh vật.',   // QĐ692 L12 (hộp báo thông tin, giữ tới ✕ – QĐ667; CDO SOAT-T1008 điểm 1)
  tatMic: 'Tắt mic'};   // TẠM (CPO HOI-T1008 (3)): bản vẽ MUC chỉ có "Bật mic"; QĐ569 (1) "Bật mic / Tắt mic"
// QĐ782 (0.11.1 T10-12b): "Gọi bằng giọng" chạy như nút gọi ở ô nhập; mờ kèm lý do CHU_G3['2'][2] khi trình duyệt không gọi được
// (Live không dùng được và không có nhận dạng giọng) – thay mục mờ "Màn này chưa có" (CPO HOI-T1008 (1)) của 0.11.0
// QĐ780 (đóng 0.11.0, chưa có cuộc gọi giọng – T10-12 dời 0.11.1): mục trong LVM_AN ẩn hẳn ở menu nhanh và bộ chọn Thêm mục
// (lvmMuc trả null) nên bản này không còn đường thêm mục; máy chủ vẫn nhận mã (menu_linhvat.HANHDONG_CO) để 0.11.1 bật lại chỉ cần bỏ khỏi tập
const LVM_AN = new Set();   // QĐ782: 0.11.1 có gọi giọng (T10-12a, T10-12b) – "Gọi bằng giọng" hiện lại; tập để trống cho bản sau
// Hành động: [icon, tên] – tên là số thì lấy CHU_G3['1'][số] (QĐ569 (1)), chữ thì theo bản vẽ MUC 88–93 (QĐ692); 'chedo' = icon nút Chế độ màu
const LVM_HD = {thong_bao: ['bell', 'Thông báo'], caidat_linhvat: ['settings', 'Cài đặt linh vật'], tat_linhvat: ['power', 6],
  bat_mic: ['mic', 'Bật mic'], goi_giong: ['audio-lines', 1], tc_moi: ['message-square-plus', 2], tim_hoithoai: ['search', 3],
  tra_loi_nhanh: ['zap', 4], che_do_mau: ['chedo', 5], mo_capnhat: ['cloud-download', 'Cập nhật']};
const LVM_ANTOAN = new Set(['thong_bao', 'tat_linhvat', 'che_do_mau', 'mo_capnhat']);   // chế độ an toàn: chỉ Cài đặt › Cập nhật + mục không đổi màn
const LVM_MAC = [{loai: 'man', ma: '08'}, {loai: 'hanhdong', ma: 'thong_bao'}, {loai: 'man', ma: '13'},   // QĐ428 = MAC_DINH máy chủ (T10-07);
  {loai: 'hanhdong', ma: 'caidat_linhvat'}, {loai: 'hanhdong', ma: 'tat_linhvat'}];                       // dùng khi chưa tải được menu
const LVM = {ds: null, hien: [], dang: null};
const lvmTen = v => (typeof v === 'number' ? CHU_G3['1'][v] : v);
function lvmMuc(m, c) {   // 01 mục đã lưu + trạng thái lúc mở → {ic, nhan, ly} (ly = lý do mờ QĐ569 (2), '' = chạy được); mã lạ / sai khuôn → null
  if (!m || typeof m !== 'object') return null;
  const L = CHU_G3['2'], an = c.anToan ? L[1] : '';
  if (m.loai === 'man' || m.loai === 'loitat') {
    const ma = m.loai === 'man' ? m.ma : m.man;
    if (typeof ma !== 'string' || !/^[0-9]{2}$/.test(ma)) return null;
    const ten = m.loai === 'man' ? c.ten(ma) : m.nhan;
    if (typeof ten !== 'string' || !ten) return null;
    return {ic: m.loai === 'man' ? 'man:' + ma : 'corner-down-right', nhan: ten, ly: c.man(ma) ? an : L[0]};
  }
  if (m.loai === 'cauhoi') return typeof m.nhan === 'string' && m.nhan && typeof m.chu === 'string' ? {ic: 'message-square-text', nhan: m.nhan, ly: an} : null;
  const h = m.loai === 'hanhdong' && typeof m.ma === 'string' && Object.prototype.hasOwnProperty.call(LVM_HD, m.ma) ? LVM_HD[m.ma] : null;
  if (!h || LVM_AN.has(m.ma)) return null;   // QĐ780: mục ẩn ở bản này
  const ly = c.anToan && !LVM_ANTOAN.has(m.ma) ? L[1] : m.ma === 'goi_giong' && !c.goi ? L[2] : m.ma === 'bat_mic' && !c.mic ? L[2]
    : m.ma === 'tra_loi_nhanh' && !c.nhanh ? L[3] : m.ma === 'tim_hoithoai' && !c.ht ? L[4] : '';
  return {ic: h[0], nhan: m.ma === 'bat_mic' && c.micBat ? CHU_LVM.tatMic : lvmTen(h[1]), ly};
}
function lvmCanh() {   // trạng thái lúc mở menu cho lvmMuc
  let nhanh = false;
  try { nhanh = typeof hdChon === 'function' && typeof nhanhCo === 'function' && nhanhCo(hdChon()); } catch (e) { /* chưa nạp mô hình: không có */ }
  return {anToan: !!D.anToan, ten: ma => (typeof TEN === 'object' && TEN && TEN[ma]) || '',   // tên màn theo bộ tên đã duyệt (icon.js, QĐ88)
    man: ma => { const e = document.querySelector('nav.menu .muc[data-trang="' + ma + '"]'); return !!e && !e.hidden; },   // mục thanh trái có, không ẩn
    mic: typeof micCo === 'function' && micCo(window), micBat: !!MIC.R, nhanh, ht: !!D.htId,
    goi: typeof goiDuoc === 'function' && goiDuoc()};   // T10-12b: Live hoặc Cơ bản dùng được
}
function lvmIc(ic, mo) {   // icon 18 màu --phu như bản vẽ, mục mờ --vien (bản vẽ: ic(i, ly ? '' : …) + CSS --vien); màn: icon đã duyệt (icon.js ICO, QĐ88)
  const s = ic.startsWith('man:') ? typeof ICO === 'object' && ICO[ic.slice(4)] : ic === 'mic' ? MIC_SVG.mic.replace('<svg', '<svg style="flex:none;color:var(--phu)"')
    : ic === 'chedo' ? ICON[icoChedo()] : ICON[ic];
  return s ? icoMau(s, mo ? 'var(--vien)' : 'var(--phu)', 18) : '<i class="lvm-ic0" aria-hidden="true"></i>';
}
function lvmVe(g) {   // vẽ lại menu (mỗi lần mở) → số mục; 01 khối .lvn-menu trước nút linh vật như bản vẽ
  let m = g.querySelector('.lvn-menu');
  if (!m) { m = document.createElement('div'); m.className = 'lvn-menu'; m.hidden = true; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', CHU_LVM.menu);
    m.addEventListener('click', ev => lvmBam(g, ev)); m.addEventListener('keydown', ev => lvmPhim(g, ev)); g.insertBefore(m, g.firstChild); }
  const c = lvmCanh(), ds = (Array.isArray(LVM.ds) ? LVM.ds : LVM_MAC).map(x => [x, lvmMuc(x, c)]).filter(x => x[1]);
  m.replaceChildren();
  for (const [, v] of ds) {   // innerHTML chỉ nhận chuỗi icon cố định; nhãn, lý do gán textContent
    const b = document.createElement('button'); b.type = 'button'; b.className = 'lvn-mi'; b.setAttribute('role', 'menuitem'); b.setAttribute('tabindex', '-1');
    if (v.ly) b.setAttribute('aria-disabled', 'true');
    b.innerHTML = lvmIc(v.ic, !!v.ly);
    const t = document.createElement('span'); t.textContent = v.nhan; b.appendChild(t);
    if (v.ly) { const s = document.createElement('small'); s.textContent = v.ly.replace('Trả lời nhanh', 'Trả lời nhanh'); b.appendChild(s); }   // CDO SOAT-T1008 điểm 2: không ngắt dòng giữa cụm (QĐ569 (2))
    m.appendChild(b);
  }
  LVM.hien = ds.map(x => x[0]); return ds.length;
}
function lvmGhim(m) {   // menu trong vùng cho phép (cách mép / thanh 08); đẩy bằng marginTop như pet.js ghimMenuTrongMan (không đụng transform)
  const khung = q => { const e = document.querySelector(q), k = e && e.getBoundingClientRect(); return k && k.height > 0 ? k : null; };
  let tren = 8, duoi = innerHeight - 8;
  if (lvnDt()) { const tr = khung('header.thanh-tren'), du = khung('nav.tab-duoi');
    if (tr && tr['top'] <= 1) tren = Math.max(tren, tr.bottom + 8); if (du && du.bottom >= innerHeight - 1) duoi = Math.min(duoi, du['top'] - 8); }
  else { const vt = khung('.vi-tri'); if (vt && vt['top'] < innerHeight / 3) tren = Math.max(tren, vt.bottom + 8); }
  m.style.marginTop = ''; m.style.maxHeight = Math.max(88, Math.floor(duoi - tren)) + 'px';
  const r = m.getBoundingClientRect(); if (!r.height) return;
  const d = r['top'] < tren ? tren - r['top'] : r.bottom > duoi ? duoi - r.bottom : 0;
  if (d) m.style.marginTop = Math.round(d) + 'px';
}
function lvmBat(g, mo, phim) {   // gọi từ lvnRa: mở = vẽ + hiện + giữ trong màn + tải menu mới; đóng = ẩn
  if (mo && !lvmVe(g)) mo = false;   // menu rỗng (đã bỏ hết mục): linh vật vẫn bước ra, không mở hộp (pet.js moMenu)
  const m = g.querySelector('.lvn-menu'), b = g.querySelector('.lvn-than');
  if (m) m.hidden = !mo;
  if (b) { b.setAttribute('aria-expanded', String(!!mo)); b.setAttribute('aria-label', mo ? CHU_LVM.dong : CHU_LVN.mo); }
  if (!mo) return;
  lvmGhim(m);
  if (phim) { const d = m.querySelector('.lvn-mi'); if (d) d.focus(); }   // mở bằng bàn phím → tiêu điểm vào mục đầu
  lvmNap(g);
}
function lvmNap(g) {   // GET /linhvat/menu mỗi lần mở, 01 lời gọi cùng lúc; khác bản đang có mà menu còn mở → vẽ lại, giữ tiêu điểm
  if (LVM.dang) return LVM.dang;
  LVM.dang = api('/linhvat/menu').then(r => {
    const ds = r && r.menu && Array.isArray(r.menu.muc) ? r.menu.muc : null; if (!ds) return;
    const doi = JSON.stringify(ds) !== JSON.stringify(LVM.ds); LVM.ds = ds;
    if (!doi || g.dataset.ra !== '1' || document.getElementById('lvn') !== g) return;
    const m = g.querySelector('.lvn-menu'), i = m ? [...m.querySelectorAll('.lvn-mi')].indexOf(document.activeElement) : -1;
    lvmBat(g, true, false);
    const ds2 = [...g.querySelectorAll('.lvn-mi')]; if (i >= 0 && ds2.length) ds2[Math.min(i, ds2.length - 1)].focus();
  }).catch(() => { /* lỗi mạng / máy chủ: giữ menu đang có (mặc định QĐ428 khi chưa tải được) */ }).finally(() => { LVM.dang = null; });
  return LVM.dang;
}
function lvmBam(g, ev) {   // bấm 01 mục
  const b = ev.target && ev.target.closest ? ev.target.closest('.lvn-mi') : null; if (!b) return;
  ev.stopPropagation();   // không lan tới bộ bấm chung (đóng hộp thả vừa mở hộ: chuông, chế độ màu)
  if (b.getAttribute('aria-disabled') === 'true') return;   // mục mờ: giữ menu, không chạy
  const x = LVM.hien[[...g.querySelectorAll('.lvn-mi')].indexOf(b)];
  lvnRa(g, false); if (x) lvmChay(x);
}
function lvmPhim(g, ev) {   // phím trong menu: ↑ ↓ Home End đổi mục; Esc đóng, tiêu điểm về linh vật; Tab đóng
  const ds = [...g.querySelectorAll('.lvn-mi')], i = ds.indexOf(document.activeElement), k = ev.key;
  if (k === 'Escape') { ev.preventDefault(); ev.stopPropagation(); lvnRa(g, false); const b = g.querySelector('.lvn-than'); if (b) b.focus(); return; }
  if (k === 'Tab') { lvnRa(g, false); return; }
  const j = !ds.length ? -1 : k === 'ArrowDown' ? (i + 1) % ds.length : k === 'ArrowUp' ? (i - 1 + ds.length) % ds.length : k === 'Home' ? 0 : k === 'End' ? ds.length - 1 : -1;
  if (j < 0) return; ev.preventDefault(); ds[j].focus();
}
async function lvmLoc(b) {   // CPO HOI-T1009b A: boloc {nhom} – thư mục còn → mở 08 lọc thư mục đó; đã xóa → mở 08 không lọc; không boloc → giữ lọc đang có
  const id = b && typeof b.nhom === 'string' ? b.nhom : null;
  if (!id || typeof P14 !== 'object' || typeof p14NapNhom !== 'function') return;
  await p14NapNhom(); P14.nhom = (D.nhom || []).some(n => n.id === id) ? id : null; P14.so = P14_TRANG;   // bộ bấm thanh trái (màn 08) nạp lại danh sách theo P14.nhom
}
async function lvmChay(x) {   // chạy 01 mục đã chọn (đã qua lvmMuc: mã đã biết, không mờ)
  const bam = q => { const e = document.querySelector(q); if (e && e.click) e.click(); return !!e; };
  const moMan = ma => (/^[0-9]{2}$/.test(ma) ? bam('nav.menu .muc[data-trang="' + ma + '"]') : false);   // chỉ mã màn nội bộ (CPO HC-C10-14)
  const ve08 = async () => {   // việc cần Trò chuyện: mở màn 08 (như bộ bấm chung) rồi chờ nạp; điện thoại vào khung cuộc
    if (S.trang !== '08') { S.trang = '08'; dongHop(); ve(); await napTroChuyen(); }
    if (S.xem === 'mb' && typeof p14MbDs === 'function') p14MbDs(false); };
  dongTha();
  if (x.loai === 'man') { moMan(x.ma); return; }
  if (x.loai === 'loitat') { if (x.man === '08') await lvmLoc(x.boloc); moMan(x.man); return; }   // CPO HOI-T1009b A: lối tắt màn 08 kèm thư mục
  if (x.loai === 'cauhoi') { await ve08(); const o = $('#tc-o'); if (!o) return;
    if (x.cach === 'gui') { await guiTin(x.chu); return; }   // "Gửi ngay" (QĐ569 (4))
    o.value = x.chu; if (typeof onCao === 'function') onCao(o); o.focus(); return; }   // "Điền vào ô nhập (mặc định)"
  if (x.loai !== 'hanhdong') return;
  if (x.ma === 'thong_bao') bam('[data-chuong]');
  else if (x.ma === 'che_do_mau') bam('.vi-tri > [data-chedonut]');
  else if (x.ma === 'caidat_linhvat' || x.ma === 'mo_capnhat') { dongHop(); S.trang = '09'; S.tab = x.ma === 'mo_capnhat' ? 'capnhat' : 'linhvat'; S.cdMan = 2; ve(); napTab(); }   // S.cdMan = 2: điện thoại vào thẳng ngăn (bản vẽ lv_cd.js mo(); CDO SOAT-T1009a (4))
  else if (x.ma === 'tat_linhvat') { lvnGat(false); if (S.trang === '09' && S.tab === 'linhvat' && typeof veLinhVat === 'function') veLinhVat();
    bao(CHU_LVM.tat, 'thongtin'); }   // QĐ692 L12: báo nơi bật lại
  else if (x.ma === 'tc_moi') { await ve08(); bam('[data-tc-moi]'); }
  else if (x.ma === 'bat_mic') { await ve08(); bam(MIC.R ? '[data-micdung]' : '[data-mic]'); }
  else if (x.ma === 'goi_giong') { await ve08(); if (!GOI.tt) await goiNapTT(); goiBam(); }   // QĐ782: như bấm nút gọi ở ô nhập
  else if (x.ma === 'tim_hoithoai') { await ve08();
    if (S.xem === 'mb') { if (typeof p14MbDs === 'function') p14MbDs(true); const i = $('#tc-tim input'); if (i) i.focus(); } else bam('[data-tc-timdai]'); }
  else if (x.ma === 'tra_loi_nhanh') { await ve08(); const p = nhanhChon(!nhanhDang()); veHangDuoi(); p.then(() => veHangDuoi()); }
}
if (typeof document === 'object' && document.addEventListener) {   // bấm ra ngoài / lăn / vuốt ngoài menu → đóng menu, nép
  const ngoai = ev => { const g = document.getElementById('lvn'); return g && g.dataset.ra === '1' && !g.contains(ev.target) ? g : null; };   // trong linh vật / menu: không đóng
  for (const t of ['pointerdown', 'wheel', 'touchmove']) document.addEventListener(t, ev => { const g = ngoai(ev); if (g) lvnRa(g, false); }, {capture: true, passive: true});
}
// </LVMENU>

// ---- Màn 02
const DAU_SAU_CN = '#sau-capnhat';   // dấu trên địa chỉ trang khi tự tải lại sau cập nhật (CDO U21 G1)
async function vaoPhanMem() {
  const toi = await api('/toi');
  if (D.nguoi && D.nguoi !== toi.ten_dangnhap) { location.reload(); return; }   // 0.12.8: tài khoản khác đăng nhập trên cùng trang → tải lại, không để lại gì của người trước
  D.nguoi = toi.ten_dangnhap;
  const chu = (toi.ten || toi.ten_dangnhap || '').trim();
  $('#tk-chu').textContent = chu.slice(0, 1).toUpperCase(); $('#tk-ten').textContent = chu; if (typeof nguoiBao === 'function') nguoiBao();
  D.hetLuc = toi.het_luc; S.g = '02'; S.dn = 'matkhau'; if (toi.muigio) MUI = toi.muigio;   // QĐ636
  D.vaiTro = toi.vaitro;   // 0.11.0 P21 PD113: thẻ đề xuất kỹ năng – 02 nút chỉ Chủ (K17 cho người khác; máy chủ vẫn chặn 403)
  if (typeof datXh === 'function') datXh(toi);   // PD09 (QĐ598): xưng hô theo hồ sơ người đăng nhập
  if (typeof bnLoiVao === 'function') bnLoiVao();   // 0.12.4 T124-05: lối vào Bộ não chỉ Chủ (QĐ483); gọi sau datXh (dòng phụ có mẫu xưng hô)
  try { D.anToan = !!(await (await fetch('/suckhoe', {cache: 'no-store'})).json()).an_toan; } catch (e) { D.anToan = false; }
  if (D.anToan) { S.trang = '09'; S.tab = 'capnhat'; ve(); napTab(); return; }   // 0.7.9 lớp 2: chỉ mở Cài đặt › Cập nhật
  if (/^#nguon(-loi)?$/.test(location.hash)) {   // 0.12.1a T121a-05: Google chuyển về `/#nguon` → mở màn 11
    S.trang = '11'; history.replaceState(null, '', location.pathname + location.search); }
  if (location.hash === DAU_SAU_CN) {   // CDO U21 G1: vừa tải lại sau cập nhật → mở đúng Cài đặt › Cập nhật để thấy thẻ kết quả
    S.trang = '09'; S.tab = 'capnhat'; history.replaceState(null, '', location.pathname + location.search); }
  ve(); demSo(); lvAnhNap(); lvVtNap();   // T10-06 (A6): 01 GET ảnh linh vật riêng khi vào phần mềm
  if (S.trang === '09') napTab();
  if (S.trang === '11') napNguon();
  if (S.trang === '06') napBmc();   // 0.12.6 T126-02
  if (S.trang === '07') napTg();   // 0.12.6 T126-03
}
// ---- Chuông thông báo bước 1 (QĐ165, bản vẽ Z7b): số = dòng Mới (sau mốc đọc); nhóm Mới rồi Đã xem, còn mở
const MAU_TB = {do: ['do-n', 'var(--canh)'], xem: ['xem-n', 'var(--xem)'], tin: ['tin-n', 'var(--xanh-chu)']};
const lucTb = iso => { if (!iso) return ''; const h = homNay(), q = new Date(Date.parse(h) - 86400e3).toISOString().slice(0, 10), d = hien(iso).slice(0, 10);
  return d === h ? gio(iso) : d === q ? 'Hôm qua ' + gio(iso) : d.slice(8, 10) + '/' + d.slice(5, 7); };
const icoTb = x => (ICON[x.icon] || ICON['circle-alert']).replace(/width="\d+"/, 'width="16"').replace(/height="\d+"/, 'height="16"')
  .replace(/color:[^;"]*/, 'color:' + MAU_TB[x.muc][1]);
const thanTb = x => '<span class="tl-cham" aria-hidden="true"></span><span class="ico-tron nho '
  + MAU_TB[x.muc][0] + '">' + icoTb(x) + '</span><span class="f1 trai"><span class="b6 t13 khoi">' + cum(x.chu) + '</span>' + (dong2Tb(x) ? '<span class="t13 khoi">' + esc(dong2Tb(x)) + '</span>' : '') + '<span class="t12 phu">'
  + (x.noi ? esc(lucTb(x.luc)) + ' · ' + esc(x.noi) : esc(lucTb(x.luc))) + '</span></span>';
// QĐ718 (F05-15): tin không có màn đích (lượt việc nền bị chặn công cụ lạ) là dòng chỉ đọc – không phải nút, 0 nút mở;
// tin của 01 cuộc mang mã cuộc (`data-cuoc`, máy chủ đã lọc quyền) hoặc cờ cuộc đã xóa (`data-cuocxoa`)
const dongTb = x => !x.di ? '<div class="tha-muc tb-dong tb718-chidoc' + (x.moi ? ' moi' : '') + '">' + thanTb(x) + '</div>'
  : '<button class="tha-muc tb-dong' + (x.moi ? ' moi' : '') + '" data-di="' + esc(x.di) + '"' + (x.cuon ? ' data-cuon="' + esc(x.cuon) + '"' : '')
  + (x.cuoc ? ' data-cuoc="' + esc(x.cuoc) + '"' : '') + (x.cuoc_xoa ? ' data-cuocxoa' : '') + ' data-tbid="' + esc(x.id) + '">' + thanTb(x) + '</button>';   // T11-01: mã tin
// T11-01 (QĐ794; Phần lấy từ mã nguồn bên thứ ba – dashboard/notifications.js 184–191 `docThu`, 212–214 `moThu`, commit 86e93eb5; MIT –
// tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): bấm 01 tin = đã đọc tin đó. Đánh dấu ở trình duyệt NGAY (chấm "mới", số
// chuông) rồi mới chuyển màn; máy chủ ghi D05 không chờ, trả số mới thì vẽ lại chuông; lỗi mạng bỏ qua (như docThu)
function tbDoc(id) {
  const ds = (D.tbCuoi && D.tbCuoi.thongbao) || [], x = id ? ds.find(y => y.id === id) : null;
  if (!x || !x.moi) return;
  x.moi = false; D.tbSoMoi = D.tbCuoi.so_moi = ds.filter(y => y.moi && !y.tat).length; D.tbCoDo = ds.some(y => y.moi && y.muc === 'do'); veBa();
  api('/thongbao/doc', {id}).then(r => { if (r && typeof r.so_moi === 'number') { D.tbSoMoi = r.so_moi; veBa(); } }).catch(() => {});
}
// QĐ718 (CDA L-P8-1-CDA): bấm tin chuông của 01 cuộc → hỏi cuộc trước (không đụng lượt đang chạy của cuộc đang mở), có thì
// sang màn 08 mở đúng cuộc; cuộc đã xóa / không còn → hộp báo thông tin, giữ màn đang xem, không lỗi trang
const CHU_718 = {cuocMat: 'Không có cuộc trò chuyện này.'};   // TẠM (QĐ648): dùng lại câu 404 có sẵn của đường mở cuộc, chờ CDO
async function moCuocTb(ma) {
  try { if (!ma) throw Object.assign(new Error(CHU_718.cuocMat), {status: 404}); await api('/trochuyen/' + encodeURIComponent(ma)); }
  catch (e) { if (e.status === 404) bao(CHU_718.cuocMat, 'thongtin'); else if (e.status) bao(cau(e.message), 'loi'); return; }
  S.trang = '08'; await napTroChuyen(); await moHt(ma);
}
// QĐ662 dòng 2 tin đổi tên miền / múi giờ: "cũ → mới"; tên múi theo QĐ652 (tên nước tiếng Việt do trình duyệt dịch từ mã nước)
const nuocVi = cc => { try { return cc ? new Intl.DisplayNames(['vi'], {type: 'region'}).of(cc) : ''; } catch (e) { return ''; } };
const tenMuiTb = (tz, qg) => tz === 'Asia/Ho_Chi_Minh' ? CHU_MG.vn : (nuocVi((qg || {})[tz]) ? nuocVi(qg[tz]) + ' – ' : '') + thanhPho(tz) + ' (' + lechMui(tz) + ')';
const dong2Tb = x => x.mg ? tenMuiTb(x.mg[0], x.qg) + ' → ' + tenMuiTb(x.mg[1], x.qg) : x.phu || '';
// QĐ551, QĐ553 (4) – CDA phiếu 06 mục 14.1: kêu khi có tin MỚI XUẤT HIỆN (mã chưa thấy ở lần tải trước), không theo "số tăng";
// đang Tạm tắt chỉ kêu khi tin mới xuất hiện là tin đỏ (nghiêm trọng). Lần tải đầu: chưa có tập mã → không kêu.
const canKeu = (daThay, ds, tat) => !!daThay && ds.some(x => x.moi && !x.tat && !daThay.has(x.id) && (!tat || x.muc === 'do'));   // x.tat: loại đã tắt (QĐ553 (5))
function veChuong(d) {   // QĐ553 (3): 02 thẻ Thông báo · Cần xử lý, chấm chưa đọc, "Hiện N tin đã đọc", chân bảng số bản + Có gì mới
  D.tbCuoi = d; const ds = d.thongbao || [], tat = !!d.tamtat, so = d.so_moi || 0;
  if (canKeu(D.tbDaThay, ds, tat) && amBat()) keuChuong();   // QĐ551: tạm tắt vẫn kêu tin nghiêm trọng mới
  D.tbDaThay = new Set(ds.map(x => x.id)); D.tbSoMoi = so; D.tbTamTat = tat; D.tbCoDo = ds.some(x => x.moi && x.muc === 'do'); if (d.ban) D.tbBan = d.ban; veBa();
  if (D.tbBan && $('#nav-ban-so')) { $('#nav-ban-so').textContent = 'IGM360 ' + D.tbBan; $('#nav-ban-thu').textContent = D.tbBan; }   // QĐ566 (1), QĐ671 (1): 02 dòng; thu gọn chỉ số bản (QĐ676)
  const e = $('#tha-chuong'); if (!e) return;
  const the = D.tbThe || 'tb', loc = the === 'cxl' ? ds.filter(x => x.muc === 'do') : ds, moi = loc.filter(x => x.moi), cu = loc.filter(x => !x.moi);
  // Quan sát QA T124-06 (M8 390): mở chuông → demSo(true) vẽ lại cả danh sách đang mở; vẽ lại chen giữa nhấn / nhả thì cú bấm tin mất.
  // Chữ không đổi → giữ nguyên nút cũ (không vẽ lại); chữ đổi hoặc hộp đã bị xóa ruột → vẽ như cũ.
  const h = '<div class="tha-dau tl-dau"><b>' + CHU_BA.thongBao + '</b><button class="tl-nutchu" data-tamtat>' + icoMau(ICON[tat ? 'bell' : 'bell-off'], 'currentColor', 16)
      + (tat ? CHU_BA.moLai : CHU_BA.tamTat) + '</button>' + (ds.some(x => x.moi) ? '<button class="tl-nutchu x" id="tb-dochet" data-dochet>' + icoMau(ICON.check, 'currentColor', 16)
      + CHU_BA.docHet + '</button>' : '') + '</div>'
    + (tat ? '<div class="tl-dai" role="status">' + icoMau(ICON['bell-off'], 'var(--xem)', 18) + '<span class="nd3">' + cum(CHU_BA.daiTat) + '</span><button class="tl-nutchu x" data-tamtat>'
      + CHU_BA.moLai + '</button></div>' : '')
    + '<div class="tl-the" role="tablist">' + [['tb', CHU_BA.thongBao, ds.filter(x => x.moi && !x.tat).length], ['cxl', CHU_BA.canXl, ds.filter(x => x.moi && x.muc === 'do').length]]
      .map(([k, t, n]) => '<button role="tab" aria-selected="' + (k === the) + '"' + (k === the ? ' class="on"' : '') + ' data-tbthe="' + k + '">' + t + (n ? ' <i>' + hai(n) + '</i>' : '') + '</button>').join('') + '</div>'
    + '<div class="tb-ds" id="chuong-ds">' + (!loc.length ? '<div class="tb-rong"><span class="ico-tron">' + icoMau(ICON.bell, 'var(--phu)', 20) + '</span><span class="t13 phu">' + CHU_BA.rong + '</span></div>'
      : moi.map(dongTb).join('') + (cu.length ? (D.tbHienDoc ? cu.map(dongTb).join('') : '<button class="tl-hien" data-tbhien>' + CHU_BA.hienDoc(hai(cu.length)) + '</button>') : '')) + '</div>'
    + '<div class="tl-chan">IGM360 ' + esc(D.tbBan || '') + '<button data-di="capnhat">' + CHU_BA.coGiMoi + '</button></div>';
  if (h === D.tbVe && e.firstChild) return;
  e.innerHTML = h; D.tbVe = h;
}
// Tự cập nhật số mỗi 60 giây khi phần mềm đang mở (hỏi lại máy chủ, 0 thư viện)
setInterval(() => { if (S.g !== '01' && document.visibilityState === 'visible') lamMoi13(), demSo(); }, 60e3);   // 01 vòng 60 giây
// QĐ192 (0.7.7): màn Mô hình AI tự làm mới số hạn mức mỗi 60 giây; không làm mới khi anh đang đăng nhập dở, đang mở hộp,
// hoặc đang gõ trong màn (để không mất chữ đang gõ)
function lamMoi13() {
  if (S.trang !== '13' || !D.md) return;
  if (Object.values(D.dn || {}).some(x => x && x.url)) return;
  if (Object.values(D.mdh || {}).some(x => x) || D.mdDan) return;   // 0.7.8: đang lấy mã, dán mã dài hạn
  if ($$('.lop').some(e => !e.hidden)) return;
  const a = document.activeElement; if (a && a.closest && a.closest('#p13') && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return;
  napMoHinh();
}
async function demSo(mo) {
  try {
    const d = await api('/demso' + (mo ? '?mo=1' : ''));   // QĐ174: mở chuông thì dò bản mới nếu kết quả đã cũ
    $$('[data-trang="05"] .bao').forEach(b => { b.textContent = d.cuacho ? soVN(d.cuacho) : ''; b.hidden = !d.cuacho; });
    $$('[data-trang="10"] .bao, [data-them] .bao').forEach(g => { g.textContent = d.ket_ai ? soVN(d.ket_ai) : ''; g.hidden = !d.ket_ai; });
    veNhom();   // Y52 L3: số báo ở tiêu đề nhóm gập theo số mới
    D.soLuc = theoMui(Date.now()).slice(11, 16);
    veChuong(d);
  } catch (e) { /* mất kết nối đã hiện dải báo */ }
}

// ---- Màn 09 ngăn Thông số
// ---- Màn 09 khung Cài đặt B (QĐ573; menu 05 ngăn đã có nội dung – Thông báo, Mức dùng thêm ở bước của chúng; icon QĐ653)
const NGAN_CD = [['chung', 'monitor-cog', 'Chung'], ['thongso', 'sliders-horizontal', 'Thông số'], ['thongbao', 'bell', 'Thông báo'], ['mucdung', 'chart-no-axes-column', 'Mức dùng'],   // QĐ573 L05, QĐ653
  ['giongnoi', 'mic-vocal', 'Giọng nói'],   // T10-10b: bản vẽ QĐ694 lv_cd.js 85 – ngăn sau Mức dùng, CHU_G1 dòng 6
  ['linhvat', 'smile', 'Linh vật'], ['taikhoan', 'user-round', 'Tài khoản và 02\u00a0lớp'], ['capnhat', 'cloud-download', 'Cập nhật'], ['ketkhoa', 'vault', 'Két khóa']];
const NHOM_CD = ['Tài chính', 'Máy chủ, sao lưu', 'AI', 'Báo cáo, dữ liệu'];   // QĐ586 (nhóm Bộ não ẩn ở 0.10.0 – L16)
const demChua = n => D.thongso ? D.thongso.thongso.filter(t => t.nhom === n && !giaiDoanSau(t) && !hienGt(t)).length : 0;
function veMenuCd() {
  const m = $('#cd-menu'); if (!m) return;
  m.innerHTML = '<div class="cd-mtc">' + NGAN_CD.map(([k, ic, ten]) => '<button class="cd-mm" data-tab="' + k + '">' + icoMau(ICON[ic], 'var(--phu)', 16)
    + '<span>' + ten + '</span>' + (k === 'capnhat' && D.coBanMoi ? '<span class="cham-xanh"></span>' : '') + '</button>'
    + (k === 'thongso' ? NHOM_CD.map(n => '<button class="cd-mm cd-con" data-tab="thongso" data-nhom="' + n + '"><span>' + n + '</span>'
      + (demChua(n) ? '<span class="cd-sv">' + hai(demChua(n)) + '</span>' : '') + '</button>').join('') : '')).join('') + '</div>';
  danhDauMenuCd();
}
function danhDauMenuCd() {   // ngăn đang mở: nền --xam + chữ, icon --xanh-chu (QĐ575: không vạch trái); trang gom tô "Thông số" (QĐ583)
  $$('#cd-menu [data-tab]').forEach(e => e.classList.toggle('on', e.dataset.tab === S.tab
    && (S.tab !== 'thongso' || (S.nhom === 'gom' ? !e.dataset.nhom : e.dataset.nhom === S.nhom))));
  const loc = $('[data-loc-chua]'); if (loc) loc.classList.toggle('on', S.tab === 'thongso' && S.nhom === 'gom');
  const kd = $('#cd-ten'); if (!kd) return;
  const ngan = NGAN_CD.find(x => x[0] === S.tab) || NGAN_CD[0], ts = S.tab === 'thongso';
  const ten = ts ? (S.nhom === 'gom' ? 'Thông số chưa đặt' : S.nhom) : ngan[2];
  const ic = ts ? (S.nhom === 'gom' ? 'filter' : NHOM_ICO[S.nhom]) : ngan[1];
  $('#cd-ic').innerHTML = ICON[ic] ? icoMau(ICON[ic], 'var(--xanh-chu)', 18) : '';
  const lui = $('[data-cd-lui]'); if (lui && !lui.firstChild) lui.innerHTML = icoMau(ICON['chevron-left'], 'var(--xanh-chu)', 20);
  kd.innerHTML = ten;
  const n = !ts || !D.thongso ? 0 : S.nhom === 'gom' ? NHOM_CD.reduce((a, x) => a + demChua(x), 0)
    : D.thongso.thongso.filter(t => t.nhom === S.nhom && !giaiDoanSau(t)).length;
  $('#cd-dem').textContent = S.tab === 'thongbao' && D.tbl ? CHU_TBL.dem(D.tbl.ds.length, D.tbl.ds.filter(x => x.tat).length) : n ? hai(n) + ' thông số' : '';
}
// QĐ877 M7-12: nút (i) cạnh tên thông số – máy tính rê chuột hiện chữ, điện thoại bấm hiện hộp báo (như nút (i) Z12)
const nutTsI = t => '<button class="nut-i" data-ts-i="' + esc(t.ten) + '" title="' + esc(t.nut_i) + '" aria-label="' + esc(t.nut_i) + '">' + icoMau(ICON['info'], 'var(--phu)', 14) + '</button>';
const NHOM_ICO = {'Tài chính': 'nhom0', 'Máy chủ, sao lưu': 'nhom1', 'AI': 'nhom2', 'Báo cáo, dữ liệu': 'nhom3'};
const giaiDoanSau = t => /^Từ GĐ \d/.test(t.khong_sua || '');
const hienGt = t => t.giatri_chu === null || t.giatri_chu === '' ? null
  : ((t.kieu === 'so' ? (t.donvi === '%' ? Number(t.giatri_chu).toLocaleString('vi-VN') : soVN(t.giatri_chu)) : t.giatri_chu) + (t.donvi && t.kieu === 'so' ? (t.donvi === '%' ? '' : ' ') + t.donvi : ''));   // % không thêm số 0, liền số: 2,2%, 7% (QĐ312, QĐ878; CPO); đơn vị chữ giữ cách
function veThongSo() {
  const d = D.thongso, nhom = {};
  d.thongso.forEach(t => (nhom[t.nhom] = nhom[t.nhom] || []).push(t));
  $('#ts-dem').innerHTML = '<b>' + hai(d.da_dat) + '/' + hai(d.tong) + '</b> đã đặt';   // QĐ580 hàng 2
  $('#ts-thanh').style.width = (100 * d.da_dat / (d.tong || 1)).toFixed(1) + '%';
  const chua = d.tong - d.da_dat; $('#ts-chua').textContent = chua ? hai(chua) + (typeof xh === 'function' ? xh : String)(' thông số {gọi} chưa đặt') : (typeof xh === 'function' ? xh : String)('{Gọi} đã đặt đủ thông số');
  const dong = t => { const gt = hienGt(t);
      if (t.cong_tac) return veCongTac(t, d);
      return '<div class="ts' + (gt ? '' : ' chua') + '"><div class="ts-ten">' + esc(t.nhan) + (t.nut_i ? nutTsI(t) : '')
        + (gt || !t.khi_trong ? '' : '<div class="t12 xem-chu">' + cum(t.khi_trong) + '</div>') + '</div><div class="ts-phai"><div class="ts-gt">'
        + (gt ? '<span class="b7 so">' + esc(gt) + '</span><span class="t12 phu">Từ\u00a0' + ngay(t.hieuluc_tu) + ' · ' + (t.nguoi_dat === 'hethong' ? 'Mặc\u00a0định' : 'Chủ') + '</span>'
             : '<span class="ttag xem">' + (t.ten === 'nhip_lay_dulieu' ? 'Chưa đặt loại nào' : 'Chưa đặt') + '</span>' + (t.ten === 'nhip_lay_dulieu' ? '' : '<span class="t12 phu">\u00a0</span>'))
        + '</div>' + (t.ten === 'nhip_lay_dulieu' ? '<button class="btn-chu" data-trang="11">Đặt ở Nguồn dữ liệu' + ICON.sangtrang + '</button>'   // QĐ583, QĐ585: icon sau chữ
          : t.khong_sua ? '<span class="t12 phu nw khoa-ts">' + ICON.khoats + esc(t.khong_sua) + '</span>'
          : '<button class="btn-chu" data-sua="' + t.ten + '">' + ICON.pencil + 'Sửa</button>') + '</div></div>'; };
  const sau = tat => tat.filter(giaiDoanSau).map(t => '<div class="dong t12 phu">' + ICON.khoats + '<span>' + cum(t.khong_sua + ': ' + t.nhan + '. ' + (t.khi_trong || '').replace(/^GĐ 1: /, 'GĐ 1 ')) + '</span></div>').join('');
  // L-P8-2 (QĐ717 – Q26): mức báo > mức không nhận → dòng nhắc chữ 12 + icon triangle-alert ngay dưới 02 dòng mức (sau dòng
  // đứng sau trong 02 dòng đang hiện); chữ nguyên văn máy chủ trả (`nhac_quytac`), không nút, không chặn lưu
  const cuoiQ26 = ds => d.nhac_quytac ? ds.map(t => t.ten).filter(k => Q26_SAU.includes(k)).pop() : null;
  const veDs = ds => { const c = cuoiQ26(ds); return ds.map(t => dong(t) + (t.ten === c ? veQ26(d.nhac_quytac) : '')).join(''); };
  if (S.nhom === 'gom') {   // QĐ583: trang gom "Thông số chưa đặt" – đủ mục chưa đặt của mọi nhóm, tên nhóm làm tiêu đề
    const co = NHOM_CD.map(ten => [ten, (nhom[ten] || []).filter(t => !giaiDoanSau(t) && !hienGt(t))]).filter(x => x[1].length);   // thứ tự như menu
    $('#ds-thongso').innerHTML = co.map(([ten, ds]) => '<div class="cd-nhom">' + esc(ten) + '</div>' + veDs(ds)).join('');
  } else { const tat = nhom[S.nhom] || [];
    $('#ds-thongso').innerHTML = veDs(tat.filter(t => !giaiDoanSau(t))) + sau(tat); }
  veMenuCd();
}
const Q26_SAU = ['quytac_chung_muc_canhbao', 'quytac_chung_muc_chan'];   // Q22, Q23: 02 dòng mức bộ quy tắc chung
const veQ26 = chu => '<div class="q26-nhac t12" role="status">' + icoMau(ICON['triangle-alert'], 'var(--xem)', 14) + '<span>' + cum(chu) + '</span></div>';
// QĐ278 (Z21 dòng 1–3): công tắc "Sao lưu Google Drive" gạt ngay (không qua hộp "Sửa"), chữ đúng bảng chữ màn 09.
const CHU_Z21 = {tat: 'Tắt', bat: 'Bật', tu: n => 'Từ ' + n, macDinh: ' · Mặc định', get banDoi() { return (typeof xh === 'function' ? xh : String)(' · {Gọi} đổi'); },
  chuaNoi: 'Drive chưa nối: bản sao chỉ nằm trên máy chủ.', ketNoi: 'Kết nối Drive',   // ketNoi: 0.12.1a T121a-05 – chữ nút có sẵn CHU_CN.nutKetNoi
  hopTieu: 'Tắt sao lưu Google Drive?', hopChu: 'Bản sao chỉ nằm trên máy chủ. Máy chủ hỏng thì không lấy lại được.', hopNut: 'Tắt'};
function veCongTac(t, d) {
  const bat = t.giatri === '1';
  return '<div class="ts"><div class="ts-ten">' + esc(t.nhan) + (t.giai_thich ? '<div class="t12 phu">' + cum(t.giai_thich) + '</div>' : '')
    + (bat && !d.drive_noi ? '<div class="t12 xem-chu" style="display:flex;align-items:center;gap:4px;margin-top:2px">'   // Z21_02 (QĐ278)
      + icoMau(ICON['cloud-alert'], 'var(--xem)', 13) + '<span>' + cum(CHU_Z21.chuaNoi) + '</span></div>'
      + '<div style="margin-top:2px"><button class="btn-chu" data-cn-ketnoi>' + cum(CHU_Z21.ketNoi) + '</button></div>' : '') + '</div><div class="ts-phai"><div class="ts-gt">'   // CDO SOAT-0121a-05 C3: nút dòng riêng
    + '<span class="b7 so">' + (bat ? CHU_Z21.bat : CHU_Z21.tat) + '</span><span class="t12 phu">'
    + (t.hieuluc_tu ? CHU_Z21.tu(ngay(t.hieuluc_tu)).replace('Từ ', 'Từ\u00a0') + (t.nguoi_dat === 'hethong' ? CHU_Z21.macDinh.replace('Mặc định', 'Mặc\u00a0định') : CHU_Z21.banDoi) : ' ') + '</span></div>'   // không tách cụm (Quychuan dòng 121; CPO rà Cài đặt)
    + '<button class="gat-o nut-gat" data-gat="' + esc(t.ten) + '" role="switch" aria-checked="' + bat + '" aria-label="' + esc(t.nhan) + '">'
    + '<input type="checkbox" tabindex="-1"' + (bat ? ' checked' : '') + '><span class="gat"></span></button></div></div>';
}
async function gatCongTac(ten) {
  const t = D.thongso.thongso.find(x => x.ten === ten), bat = t.giatri !== '1';
  const lam = async () => { try { await api('/thongso/' + encodeURIComponent(ten) + '/gat', {bat}); } catch (e) { if (e.status) bao(cau(e.message), 'loi'); } await napThongSo(); };
  if (bat) await lam(); else xacnhan(CHU_Z21.hopTieu, cum(CHU_Z21.hopChu), CHU_Z21.hopNut, lam);   // gạt bật thì không hỏi
}
// <NGUON11> 0.12.1a T121a-05: thẻ Google Drive màn 11 – bản vẽ QĐ809 hướng A (CDO 150.Ve_The_Drive, giữ bố cục QĐ94 Banve_Bamthu_GD1);
// QĐ811: chỉ Chủ thấy ô mã, nút (máy chủ chặn 403 chi_chu); người khác chỉ thấy trạng thái. QĐ288: công tắc sao lưu Drive tắt.
// Mã bí mật không hiện lại sau khi lưu (CDA K7-0121a): máy chủ không trả, ô để trống. Chữ: bản vẽ QĐ94 + bảng CDO 151.Chu_0121a.
// Chữ anh duyệt QĐ816 (ảnh 504 cột xanh, CDO 151 mục 4 dòng 01–04, 10): CHU_NG.maBm, CHU_NG.maBmO, CHU_NG.veLai, CHU_NG.batTs, chữ "tệp" 02 chỗ.
const CHU_NG = {tieu: 'Nơi cất bản sao lưu', ten: 'Google Drive · nơi cất bản\u00a0sao\u00a0lưu', get phu() { return (typeof xh === 'function' ? xh : String)('Đẩy bản sao lưu và tệp đã nạp lên Drive của {gọi}'); },
  chua: 'Chưa kết nối', co: 'Đã kết nối', loi: 'Lỗi quyền', tat: 'Sao lưu Google Drive đang tắt: bản sao chỉ lưu trên máy chủ.', batTs: 'Bật ở Thông số',
  maUd: 'Mã ứng dụng Google', maUdO: 'Dán mã ứng dụng Google vào đây', maBm: 'Mã bí mật ứng dụng', maBmO: 'Dán mã bí mật vào đây',
  ghi: 'Lưu xong chỉ hiện 04 ký tự cuối.', veLai: 'Địa chỉ chuyển về (dán vào trang Google):', chep: 'Sao chép', ketNoi: 'Kết nối',
  get moGg() { return (typeof xh === 'function' ? xh : String)('Mở trang Google để {gọi} bấm đồng ý'); }, chan: 'IGM360 chỉ được thấy các tệp do nó tạo ra trên Drive.', dayCuoi: 'Lần đẩy gần nhất',
  choDay: 'Bản đang chờ đẩy', ngung: 'Ngừng', ketNoiLai: 'Kết nối lại', thuLai: 'Thử lại', loiDay: 'Đẩy lên Drive lỗi', tep: n => so2(n) + ' tệp'};
const so2 = n => (n >= 0 && n < 10 ? '0' : '') + n;
const ngCo = b => { const g = b / 1073741824, m = b / 1048576, f = x => (Math.round(x * 10) / 10).toString().replace('.', ',');
  return b >= 1073741824 ? f(g) + ' GB' : b >= 1048576 ? f(m) + ' MB' : b ? f(b / 1024) + ' KB' : '0 GB'; };
const ngGio = x => x ? ngay(x) + ' ' + gio(x) : '—';
const ngLoi = e => { if (e.status) bao(cau(e.message), 'loi'); };
async function napNguon() { try { D.nguon = await api('/nguon'); } catch (e) { ngLoi(e); return; } veNguon(); }
function veNguon() {
  const o = $('#nguon-drive'), n = D.nguon; if (!o || !n) return;
  const d = n.drive || {}, chu = !!n.la_chu, noi = d.trangthai === 'dung', loi = noi && (d.phien === 'mat_quyen' || !!d.loi);
  const gi = (k, m) => icoMau(ICON[k] || '', m || 'var(--phu)', 16);
  const nhan = !noi ? '<span class="nhan n-xem"><i style="background:var(--xem)"></i>' + nbsp(CHU_NG.chua) + '</span>'
    : loi ? '<span class="nhan n-canh"><i></i>' + nbsp(CHU_NG.loi) + '</span>' : '<span class="nhan n-dat"><i></i>' + nbsp(CHU_NG.co) + '</span>';
  const logo = '<span class="logo-o" style="width:40px;height:40px">' + (ICON.logo_drive || '') + '</span>';   // QĐ92: logo gốc Google Drive (icon.js)
  let h = '<div class="dong" style="gap:14px;align-items:flex-start">' + logo + '<div class="f1" style="min-width:0"><div class="t16 b7">' + cum(CHU_NG.ten)
    + '</div><div class="t13 phu">' + cum(CHU_NG.phu) + '</div></div>' + nhan + '</div>';
  if (!n.drive_bat) h += '<div class="dong t13 phu" style="gap:8px;flex-wrap:wrap">' + gi('cloud-off') + '<span class="f1">' + cum(CHU_NG.tat) + '</span>'
    + (chu ? '<button class="btn-chu" data-ng-ts>' + nbsp(CHU_NG.batTs) + '</button>' : '') + '</div>';
  if (noi) {
    const hc = d.hang_cho || {}, so = (hc.cho || 0) + (hc.loi || 0);
    h += '<div style="display:grid;gap:8px">'
      + (chu && d.ma_ud_cuoi ? '<div class="kv"><span class="dong" style="gap:6px">' + gi('key-round') + esc(CHU_NG.maUd) + '</span><b class="so">•••• ' + esc(d.ma_ud_cuoi) + '</b></div>' : '')
      + '<div class="kv"><span class="dong" style="gap:6px">' + gi('clock') + esc(CHU_NG.dayCuoi) + '</span><b class="so">' + esc(ngGio(d.day_cuoi)) + '</b></div>'
      + '<div class="kv"><span class="dong" style="gap:6px">' + gi('cloud-upload') + esc(CHU_NG.choDay) + '</span><b class="so">' + cum(CHU_NG.tep(so) + ' · ' + ngCo(d.cho_byte || 0)) + '</b></div></div>';
    if (loi) h += '<div class="the bao-loi" style="border:1px solid var(--canh)"><div class="dong" style="gap:12px;flex-wrap:wrap;align-items:center">'   // CDO C1
      + '<div style="flex:1 1 260px;min-width:0"><div class="b7" style="color:var(--canh)">' + cum(CHU_NG.loiDay) + '</div>'
      + (chu && d.loi ? '<div class="t13 phu">' + cum(xh(d.loi)) + '</div>' : '') + '</div>'   // CDO K2: câu có "bấm Kết nối lại" chỉ Chủ thấy
      + (chu ? '<div class="dong" style="gap:8px;margin-left:auto"><button class="btn btn-phu" data-ng-noi>' + nbsp(CHU_NG.ketNoiLai) + '</button>' : '')
      + (chu ? '<button class="btn btn-chinh" data-ng-thu>' + ICON['rotate-ccw'] + nbsp(CHU_NG.thuLai) + '</button></div>' : '') + '</div></div>';
    else if (chu) h += '<div class="dong" style="justify-content:flex-end"><button class="btn btn-phu" data-ng-ngung>' + nbsp(CHU_NG.ngung) + '</button></div>';
  } else if (chu) {
    h += '<label class="nhan-o t13 b6" style="display:grid;gap:6px">' + esc(CHU_NG.maUd) + '<div class="o-nhap">' + gi('key-round') + '<input id="ng-ma-ud" autocomplete="off" placeholder="'
      + esc(CHU_NG.maUdO) + '"></div></label>'
      + '<label class="nhan-o t13 b6" style="display:grid;gap:6px">' + esc(CHU_NG.maBm) + '<div class="o-nhap">' + gi('lock') + '<input id="ng-ma-bm" type="password" autocomplete="off" placeholder="'
      + esc(CHU_NG.maBmO) + '"></div></label>'
      + '<div class="t12 phu">' + cum(CHU_NG.ghi) + '</div>'
      + '<div class="dong t13" style="gap:8px;flex-wrap:wrap"><span class="phu">' + cum(CHU_NG.veLai) + '</span><b class="so" style="word-break:break-all">'
      + esc(n.duong_ve || '') + '</b><button class="btn-chu" data-ng-chep>' + ICON.copy + nbsp(CHU_NG.chep) + '</button></div>'
      + '<div class="dong" style="gap:12px;flex-wrap:wrap"><button class="btn btn-chinh" data-ng-noi>' + ICON['external-link'] + nbsp(CHU_NG.ketNoi)
      + '</button><span class="t13 phu">' + cum(CHU_NG.moGg) + '</span></div>';
  }
  h += '<div class="dong t12 phu" style="gap:8px">' + gi('shield-check') + '<span>' + cum(CHU_NG.chan) + '</span></div>';
  o.innerHTML = '<div class="dau-muc" style="margin-top:20px"><span class="t16 b7">' + cum(CHU_NG.tieu) + '</span></div>'
    + '<div class="the o" id="the-drive" style="padding:20px 24px;gap:14px;margin-top:10px">' + h + '</div>';
}
async function nutNguon(t, d) {
  if ('ngTs' in d) { S.trang = '09'; S.tab = 'thongso'; S.nhom = NHOM_CD.find(x => x.includes('sao lưu')) || NHOM_CD[0]; S.cdMan = 2; ve(); napTab(); return true; }   // CDO C2: nhóm Máy chủ, sao lưu (QĐ288)
  if ('ngChep' in d) { if (await chep((D.nguon || {}).duong_ve || '')) bao(CHU_Z15.daChep, 'xong'); return true; }
  if ('ngNoi' in d) {
    const id = $('#ng-ma-ud'), bm = $('#ng-ma-bm');
    try {
      if (id && bm && (id.value.trim() || bm.value.trim())) { await api('/ketnoi/drive/ungdung', {client_id: id.value, client_secret: bm.value}); bm.value = ''; }
      const k = await api('/ketnoi/drive/batdau', {}); if (k && k.url) location.href = k.url;
    } catch (e) { ngLoi(e); }
    return true; }
  if ('ngThu' in d) { try { await api('/ketnoi/drive/daythu', {}); } catch (e) { ngLoi(e); } await napNguon(); return true; }
  if ('ngNgung' in d) { try { await api('/ketnoi/drive/ngung', {}); } catch (e) { ngLoi(e); } await napNguon(); return true; }
  return false;
}
// </NGUON11>
async function napThongSo() { D.thongso = await api('/thongso'); veThongSo(); }
async function moSua(ten) {
  const t = D.thongso.thongso.find(x => x.ten === ten); D.suaK = ten;
  $('#h-sua [data-tieu]').textContent = 'Sửa · ' + t.nhan;
  $('#sua-cu').textContent = hienGt(t) || 'Chưa đặt';
  const chon = t.luachon.length > 0;
  $('#sua-o').hidden = chon; $('#sua-chon').hidden = !chon;
  if (chon) $('#sua-chon').innerHTML = t.luachon.map(l => '<option value="' + esc(l.giatri) + '"' + (l.giatri === t.giatri ? ' selected' : '') + '>' + esc(l.chu) + '</option>').join('');
  else { $('#sua-gt').value = t.giatri == null ? '' : (t.kieu === 'so' && t.donvi === '%' ? String(t.giatri).replace('.', ',') : t.giatri); $('#sua-dv').textContent = t.donvi || ''; $('#sua-gt').placeholder = t.ten === 'gio_baocao_sang' ? '07:30' : ''; }
  const mai = theoMui(Date.now() + 864e5).slice(0, 10);   // ② ngày mai theo múi đã chọn
  $('#sua-tu').value = ngay(mai); $('#sua-loi').hidden = true; $('#sua-moc').textContent = ngay(t.hieuluc_tu);
  $('#h-sua input[placeholder^="Vì sao"]').value = '';
  $('#sua-ls').innerHTML = '<span class="phu">Đang tải</span>'; mo('h-sua');
  const ls = await api('/thongso/' + ten + '/lichsu');
  $('#sua-ls').innerHTML = ls.length ? ls.map((x, i) => '<div class="dong"><span class="nhan ' + (i === 0 ? 'n-dat' : 'n-xam') + '"><i></i>'
    + (x.hieuluc_den ? 'Đã thay' : 'Đang dùng') + '</span><span><b>' + esc(hienGt({...t, giatri_chu: (t.luachon.find(l => l.giatri === x.giatri) || {}).chu || x.giatri}) || 'Trống')
    + '</b> · từ ' + ngay(x.hieuluc_tu) + (x.hieuluc_den ? ' đến ' + ngay(x.hieuluc_den) : '') + ' · ' + (x.nguoi_dat === 'hethong' ? 'Mặc\u00a0định' : 'Chủ') + '</span></div>').join('')   // không tách "Mặc định" (Quychuan dòng 121; CPO TOM-SOAT-QD878)
    : '<span class="phu">Chưa đặt lần nào</span>';
}
async function luuSua() {
  const t = D.thongso.thongso.find(x => x.ten === D.suaK);
  const giatri = t.luachon.length ? $('#sua-chon').value : $('#sua-gt').value.trim();
  const m = $('#sua-tu').value.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (!m) { bao((typeof xh === 'function' ? xh : String)('{Gọi} gõ ngày áp dụng theo dạng ngày/tháng/năm, ví dụ 22/11/2026.'), 'thongtin'); return; }
  const tu = m[3] + '-' + m[2].padStart(2, '0') + '-' + m[1].padStart(2, '0');
  try {
    const kq = await api('/thongso/' + D.suaK, {giatri, hieuluc_tu: tu, ghichu: $('#h-sua input[placeholder^="Vì sao"]').value.trim()});
    dongHop(); bao((t.giatri ? 'Đã lưu. Giá trị mới chạy từ ' : 'Đã đặt. Chạy từ ') + ngay(tu) + (t.giatri ? ', giá trị cũ giữ trong lịch sử.' : '.'), 'xong');
    await napThongSo();
    if (kq && kq.nhac_quytac && D.thongso && !D.thongso.nhac_quytac) { D.thongso.nhac_quytac = kq.nhac_quytac; veThongSo(); }   // L-P8-2: Q26 theo đầu ra lưu
  } catch (e) { if (e.o === 'tu') { $('#sua-loi span').textContent = cau(e.message); $('#sua-loi').hidden = false; } else { e.message = String(e.message).replace('02 chữ số', '02\u00a0chữ\u00a0số'); bao(cau(e.message), 'loi'); } }   // câu QĐ879 không tách cụm (Quychuan dòng 121)
}

// ---- Màn 09 ngăn Tài khoản và 02 lớp
async function napTaiKhoan() {
  const d = await api('/taikhoan'), chu = (d.ten || d.ten_dangnhap || '').trim();
  $('#tk-ten-lon').textContent = chu; $('#tk-chu-lon').textContent = chu.slice(0, 1).toUpperCase();
  $('#phien-dem').textContent = hai(d.phien.length) + ' phiên · thu hồi là máy đó phải đăng nhập lại';
  $('#mk-luc').textContent = ngay(d.lan_doi_matkhau); $('[data-dxkhac]').hidden = d.phien.length < 2;
  ve2Lop(d);   // 0.9.0 (QĐ390): công tắc 02 lớp
  const cot = 'grid-template-columns:2.2fr 1.4fr 1fr 110px';
  $$('#ds-phien .hang:not(.tieu-de)').forEach(e => e.remove());
  $('#ds-phien').insertAdjacentHTML('beforeend', d.phien.map(p => { const nay = p.id === d.phien_id;
    return '<div class="hang" style="' + cot + '"><div class="rong-mb dong">' + (p.loai === 'ma_truycap' ? ICON['key-round'] : /Điện thoại|Máy tính bảng|iPhone|Android|iPad/.test(p.thietbi || '') ? ICON.smartphone : ICON.laptop)
      + '<div><div class="b6">' + esc(p.thietbi || 'Không rõ thiết bị') + '</div><div class="t12 phu">' + (p.loai === 'ma_truycap' ? 'Mã truy cập' : 'Phiên web') + '</div></div></div>'
      + '<div data-l="Lần dùng cuối" class="so">' + (nay ? 'Đang dùng' : esc(luc(p.lan_dung_cuoi))) + '</div>'
      + '<div data-l="Hết hạn" class="so">' + ngay(p.het_luc) + '</div>'
      + '<div class="rong-mb phai">' + (nay ? '<span class="ttag dat">Phiên này</span>' : '<button class="btn btn-phu nho" data-thuhoi="' + esc(p.id) + '">Thu hồi</button>') + '</div></div>'; }).join(''));
}
async function doiMatKhau() {
  const [cu, moi, lai] = $$('#h-matkhau input').map(i => i.value);
  try { const kq = await api('/matkhau', {cu, moi, nhap_lai: lai}); $$('#h-matkhau input').forEach(i => i.value = ''); dongHop();
    $('#bao-doimk-chu').textContent = 'Đã đổi mật khẩu. Đã đăng xuất ' + hai(kq.thu_hoi) + ' phiên trên các máy khác.';
    $('#bao-doimk').hidden = false; napTaiKhoan(); }
  catch (e) { bao(cau(e.message), 'loi'); }
}
async function doiMay() {
  const hop = $('#h-2lop'), ma = ma6(hop);
  if (ma.length !== 6) { bao((typeof xh === 'function' ? xh : String)('{Gọi} nhập đủ 06 số.'), 'thongtin'); return; }
  try {
    if (!D.maTamDoiMay) {
      const kq = await api('/2lop/doimay/batdau', {ma}); D.maTamDoiMay = kq.ma_tam; xoa6(hop);
      $('.hop-than .t13', hop).innerHTML = '<div class="qr-hang"><div class="qr">' + kq.qr_svg + '</div><div class="t13 phu">Mở ứng dụng xác thực trên máy mới, quét mã này, rồi nhập 06 số máy mới đang hiện.</div></div>';
      $('[data-luu2lop]', hop).textContent = 'Xác nhận máy mới';
    } else {
      await api('/2lop/doimay/xacnhan', {ma_tam: D.maTamDoiMay, ma}); dongHop(); datLaiDoiMay(); bao('Đã đổi máy nhận mã 02 lớp.', 'xong');
    }
  } catch (e) { xoa6(hop); if (e.status === 429) { loi2Lop(hop, e); return; }   // QĐ393 (4): khóa như đăng nhập
    if (/[.!?]$/.test(e.message)) bao(e.message, 'loi'); else bao(cau(e.message), 'loi'); }   // QĐ398: câu từ chối có dấu chấm sẵn
}
function datLaiDoiMay() { D.maTamDoiMay = ''; const hop = $('#h-2lop'); xoa6(hop);
  $('.hop-than .t13', hop).textContent = 'Nhập mã 06 số trên máy cũ để xác nhận, rồi quét mã QR mới bằng máy mới.';
  $('[data-luu2lop]', hop).textContent = 'Tiếp tục'; }
// <TAT2LOP> 0.9.0 (QĐ390–QĐ393, QĐ397, QĐ398): công tắc đăng nhập 02 lớp ở ngăn Tài khoản và 02 lớp (bản vẽ BV01–BV08).
// Chữ bản A bảng chữ màn 09 khối "Công tắc đăng nhập 02 lớp" (anh duyệt QĐ397), chép bằng chương trình; số dòng ghi cuối.
const CHU_2LOP = {
  dangBat: "Đang bật",   // dòng 1
  dangTat: "Đang tắt",   // dòng 1
  gat: "Bật đăng nhập 02 lớp",   // dòng 2
  giaiBat: "Đăng nhập trên máy mới cần thêm mã 06 số trên điện thoại.",   // dòng 3
  giaiTat: "Chỉ cần mật khẩu là vào được phần mềm.",   // dòng 4
  baoTat: "Đăng nhập 02 lớp đang tắt: ai có mật khẩu của {gọi} là vào được phần mềm, gồm cả khóa kết nối và số liệu tài chính.",   // dòng 5
  nutBatLai: "Bật lại",   // dòng 5
  hopTatTieu: "Tắt đăng nhập 02 lớp?",   // dòng 6
  hopTatThan: "Khi tắt, ai có mật khẩu của {gọi} là vào được phần mềm. {Gọi} nhập mật khẩu và mã 06 số đang hiện trên điện thoại để xác nhận.",   // dòng 7
  oMk: "Mật khẩu đang dùng",   // dòng 8
  oMa: "Mã 06 số",   // dòng 8
  huy: "Hủy",   // dòng 8
  nutTat: "Tắt 02 lớp",   // dòng 8
  saiTat: "Mật khẩu hoặc mã 06 số chưa đúng.",   // dòng 9
  hopBatTieu: "Bật lại đăng nhập 02 lớp",   // dòng 10
  hopBatThan: "Nhập mã 06 số đang hiện trên ứng dụng xác thực của điện thoại (máy đã cài lần trước, không cần quét lại mã QR).",   // dòng 10
  nutBat: "Bật lại",   // dòng 10
  antoan: "Đang ở chế độ an toàn: chưa tắt được đăng nhập 02 lớp.",   // dòng 11
  daTat: "Đã tắt đăng nhập 02 lớp.",   // dòng 13
  daBat: "Đã bật lại đăng nhập 02 lớp.",   // dòng 13
  hopBatDx: "Bật lại xong, mọi máy khác tự đăng xuất.",   // dòng 15
};
function ve2Lop(d) {
  const C = CHU_2LOP, tat = !d.da_bat_2lop && !!d.co_khoa_2lop, khoa = !!D.anToan && !tat;   // chế độ an toàn: không cho tắt, bật vẫn được
  D.tat2lop = tat;
  $('#vong-2lop').hidden = tat; $('#ico-2lop-tat').hidden = !tat;   // đang tắt: vòng xanh lá đổi thành ô icon cảnh báo (BV03)
  if (tat) $('#ico-2lop-tat').innerHTML = icoMau(ICON['shield-alert'], 'var(--xem)', 26);
  $('#f1-2lop').innerHTML = '<div class="dong" style="gap:8px;align-items:center;justify-content:space-between"><div class="b7 nw">Đăng nhập 02&nbsp;lớp</div>'
    + '<button class="gat-o nut-gat" data-gat2lop role="switch" aria-checked="' + !tat + '" aria-label="' + esc(C.gat) + '"'
    + (khoa ? ' disabled style="margin-left:0;opacity:.4;cursor:not-allowed"' : ' style="margin-left:0"') + '>'
    + '<input type="checkbox" tabindex="-1"' + (tat ? '' : ' checked') + '><span class="gat"></span></button></div>'
    + '<div class="nhan ' + (tat ? 'n-canh' : 'n-dat') + '"><i></i>' + esc(tat ? C.dangTat : C.dangBat) + '</div>'
    + '<div class="phu t13" style="margin-top:2px">' + cum(tat ? C.giaiTat : C.giaiBat) + '</div>'
    + (khoa ? '<div class="dong t13 phu" style="gap:6px;margin-top:6px">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + cum(C.antoan) + '</span></div>' : '');
  D.nutDoiMay = D.nutDoiMay || $('#the-2lop [data-mo="h-2lop"]');   // giữ tham chiếu: vẽ lại innerHTML không làm mất nút
  $('#f1-2lop').append(D.nutDoiMay); D.nutDoiMay.hidden = tat;   // QĐ398: đang tắt thì ẩn "Đổi máy nhận mã"
  const b = $('#bao-2lop'); b.hidden = !tat;   // dòng cảnh báo đầu ngăn khi tắt (BV03), nút "Bật lại" mở hộp bật lại
  if (tat) b.innerHTML = icoMau(ICON['shield-alert'], 'var(--xem)', 18) + '<span class="f1 xem-chu t13">' + cum((typeof xh === 'function' ? xh : String)(C.baoTat)) + '</span>'
    + '<button class="btn btn-chinh" data-bat2lopmo>' + icoMau(ICON['shield-check'], 'var(--chu-tren-nut)', 16) + esc(C.nutBatLai) + '</button>';
}
function hop2Lop(id) {   // hộp tắt, hộp bật lại (bản vẽ BV02, BV05, BV07, BV08); dựng 01 lần
  const C = CHU_2LOP, o6 = '<div class="o6-hang">' + '<input class="o6" maxlength="1" inputmode="numeric">'.repeat(6) + '</div>';
  if (!$('#' + id)) {
    const tat = id === 'h-tat2lop', l = document.createElement('div'); l.className = 'lop'; l.id = id; l.hidden = true;
    l.innerHTML = '<div class="hop" style="width:440px;max-width:100%"><div class="hop-dau">' + icoMau(ICON[tat ? 'shield-alert' : 'shield-check'], 'var(--chu)', 20)
      + '<b class="f1 t16">' + cum(tat ? C.hopTatTieu : C.hopBatTieu) + '</b><button class="nut-ico" data-dong>' + icoMau(ICON.x, 'var(--phu)', 18) + '</button></div>'
      + '<div class="hop-than">' + (tat ? '<div class="t13">' + cum((typeof xh === 'function' ? xh : String)(C.hopTatThan)) + '</div><label class="nhan-o">' + esc(C.oMk) + '<div class="o-nhap"><input type="password" autocomplete="current-password"></div></label>'
          + '<div class="nhan-o">' + cum(C.oMa) + o6 + '</div>'
        : '<div class="t13">' + cum(C.hopBatThan) + '</div>' + o6 + '<div class="dong t13 phu" style="gap:6px">' + icoMau(ICON['info'], 'var(--phu)', 16) + '<span>' + cum(C.hopBatDx) + '</span></div>')
      + '<div class="dong t13" data-loi2lop style="gap:6px;color:var(--canh);align-items:flex-start" hidden>' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span></span></div></div>'
      + '<div class="hop-chan"><button class="btn btn-phu" data-dong>' + esc(C.huy) + '</button><button class="btn btn-chinh" ' + (tat ? 'data-tat2lop>' + cum(C.nutTat) : 'data-bat2lop>' + esc(C.nutBat)) + '</button></div></div>';
    $('#h-2lop').before(l);
  }
  const l = $('#' + id); xoa6(l); $$('input', l).forEach(i => { i.value = ''; i.disabled = false; }); $$('.o6', l).forEach(i => i.style.borderColor = '');
  $$('.o-nhap', l).forEach(e => e.classList.remove('loi')); $('[data-loi2lop]', l).hidden = true;
  mo(id); const o = $(id === 'h-tat2lop' ? 'input[type="password"]' : '.o6', l); if (o) o.focus();
}
function loi2Lop(l, e) {   // bản vẽ BV07: câu báo sai + câu có sẵn số lần thử (đếm chung chặn đăng nhập)
  const con = e.status === 429 ? 0 : e.ct && e.ct.con_lai, b = $('[data-loi2lop]', l);
  const chu = cum(l.id === 'h-tat2lop' ? CHU_2LOP.saiTat : e.status === 429 ? 'Mã 02 lớp chưa đúng.' : cau(e.message))   // 429: chi tiết máy chủ là mã "khoa"
    + (con != null ? ' Còn <b>' + hai(con) + '</b>&nbsp;lần thử: sai <b>05</b>&nbsp;lần trong 15&nbsp;phút sẽ tạm khóa <b>15</b>&nbsp;phút.' : '');   // L4: số đi liền chữ sau
  if (!b) { bao(chu.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, NB), 'loi'); return; }   // SUA-090-L6: hộp Đổi máy nhận mã không có dòng báo → báo nhanh
  $('span', b).innerHTML = chu;
  b.hidden = false; $$('.o-nhap', l).forEach(x => x.classList.add('loi')); $$('.o6', l).forEach(x => x.style.borderColor = 'var(--canh)');
}
async function gui2Lop(tat) {   // bản vẽ BV08: đang xử lý – nút giữ màu, không mờ (quy chuẩn 5.1)
  const l = $(tat ? '#h-tat2lop' : '#h-bat2lop'), ma = ma6(l), nut = $('.hop-chan .btn-chinh', l), goc = nut.innerHTML;
  if (ma.length !== 6) { bao((typeof xh === 'function' ? xh : String)('{Gọi} nhập đủ 06 số.'), 'thongtin'); return; }
  const mk = tat ? $('input[type="password"]', l).value : '';
  $('[data-loi2lop]', l).hidden = true; $$('.o-nhap', l).forEach(x => x.classList.remove('loi')); $$('.o6', l).forEach(x => x.style.borderColor = '');   // L3: bỏ báo sai lần trước
  nut.disabled = true; nut.classList.add('dang'); nut.innerHTML = icoMau(ICON.loader, 'var(--chu-tren-nut)', 16) + CHU_DN.dang;   // L2: .lop .btn.dang không mờ
  $$('input, .btn-phu', l).forEach(e => e.disabled = true);
  try {
    const kq = await api(tat ? '/2lop/tat' : '/2lop/bat', tat ? {matkhau: mk, ma} : {ma});
    dongHop(); bao((tat ? CHU_2LOP.daTat : CHU_2LOP.daBat).replace(/(\d) /g, '$1' + NB), 'xong'); if (kq.doi !== false) demSo(); napTaiKhoan();
  } catch (e) { if (e.matKetNoi) { bao(cau(e.message), 'loi'); } else if (e.status === 403) { dongHop(); bao(cau(e.message), 'loi'); } else { xoa6(l); loi2Lop(l, e); } }
  finally { nut.disabled = false; nut.classList.remove('dang'); nut.innerHTML = goc; $$('input, .btn-phu', l).forEach(e => e.disabled = false); }
}
// </TAT2LOP>

// ---- Màn 09 ngăn Cập nhật
// 0.7.9: chữ 05 lớp an toàn anh đã duyệt nguyên văn (QĐ218, bảng Z16 dòng 24–47), viết ở 01 chỗ này; số dòng ghi cuối câu.
// Chữ máy chủ gửi (ổ trống, chế độ an toàn, quay về) viết ở maychu/hethong/antoan.py CHU.
const CHU_CN = {sao: {chup: 'Bước 1/2 · Đang tạo bản sao Drive (tối đa 10 phút)', day: 'Bước 1/2 · Đang tạo bản sao Drive (tối đa 10 phút)',   // 27
    get qua_gio() { return (typeof xh === 'function' ? xh : String)('Bước 1/2 · Bản sao Drive quá 10 phút, chờ {gọi} chọn'); }, gui: 'Bước 2/2 · Đang tải bản ', tai: 'Bước 2/2 · Đang tải bản ',   // 28, 29
    cho_viec: 'Đã hẹn: chờ việc AI đang chạy xong (tối đa 30 phút) rồi tự cập nhật.'},   // Y38c R4: dùng lại câu đã có từ bản 0.6
  khoaRe: 'Chưa đủ ổ trống',                                                                                                         // 26
  hopTieu: 'Cập nhật khi chưa có bản sao Drive?', hopPhu: 'Máy chủ hỏng thì không lấy lại được bản sao này.',                      // 30, 33
  nutKetNoi: 'Kết nối Drive', nutHuy: 'Hủy', nutVan: 'Vẫn cập nhật',                                                                // 34
  theTieu: 'Chế độ an toàn', theDong1: 'Việc nền, AI tạm dừng.', theDong2: 'Chỉ mở Cập nhật và nhật ký; việc ghi khác bị chặn.',    // 36
  chan: 'Chế độ an toàn: chỉ mở được Cập nhật. Việc ghi khác bị chặn.',                                                               // 37
  quayve: 'Quay về bản trước', qvRe: b => 'Chạy lại bản ' + b + ' đi kèm gói cài, không cần mạng', qvTieu: b => 'Quay về bản ' + b + '?',   // 38, 39
  qvChung: 'Phần mềm tạm ngừng rồi tự mở lại. Thao tác ghi vào nhật ký.',   // 43: bỏ "khoảng 30 giây" vì chưa đo được trên máy thử (QĐ218)
  qvBao: 'Đang quay về bản trước. Trang tự tải lại khi xong.', kiem: 'Kiểm sau cập nhật: ',                                          // 44, 45, 46
  // Y38d: CHỮ MỚI CHỜ ANH DUYỆT (CPO trình): N32 thẻ lúc đang quay về; câu quay về hỏng (CDO soạn ở U13b, null = chưa hiện)
  qvDang: 'Đang quay về bản ',
  qvDam: 'việc nhập sau lúc đó không giữ được',   // N36 (f): in đậm trong câu 40
  get cho() { return (typeof xh === 'function' ? xh : String)('Trang tự tải lại khi xong. {Gọi} không cần bấm gì thêm.'); }};
function veAnToan(d) {   // lớp 2 theo bản vẽ Z16: dải trên (35, nút ở dải), thẻ viền đỏ có vòng icon, 02 dòng (36) và nút
  let o = $('#dai-antoan'); const the = $('#cn-the-antoan'), qv = (d.quay_ve || {}).co;
  const nut = c => qv ? '<button class="btn btn-chinh' + c + '" data-quayve>' + ICON['rotate-ccw'] + nbsp(CHU_CN.quayve) + '</button>' : '';
  if (the) { the.hidden = !d.an_toan; if (d.an_toan) the.innerHTML = '<div class="giua" style="width:96px;height:96px">'
    + icoMau(ICON['shield-alert'], 'var(--canh)', 40) + '</div><div class="f1"><div class="t20 b7">' + CHU_CN.theTieu + '</div>'
    + '<ul class="at-ds"><li>' + cum(CHU_CN.theDong1) + '</li><li>' + cum(CHU_CN.theDong2) + '</li></ul></div>' + nut(''); }
  if (!d.an_toan) { if (o) o.hidden = true; return; }
  if (!o) { const m = $('.vach[data-s="k:matketnoi"]');
    if (m) m.insertAdjacentHTML('afterend', '<div class="vach do-v" id="dai-antoan"></div>'); else $('#app').insertAdjacentHTML('afterbegin', '<div class="vach do-v" id="dai-antoan"></div>');
    o = $('#dai-antoan'); }
  o.hidden = false;
  const c = String(d.an_toan), i = c.indexOf(':');   // "Chế độ an toàn:" in đậm như bản vẽ
  o.innerHTML = icoMau(ICON['shield-alert'], 'var(--canh)', 18) + '<span class="f1"><b>' + cum(c.slice(0, i + 1)) + '</b>' + cum(c.slice(i + 1)) + '</span>' + nut(' nho');
}
function veQuayVe(d) {   // lớp 3 theo bản vẽ Z16: nút chữ dưới "Kiểm tra lại", câu 38 ở rê; khóa khi đang cập nhật (N33)
  const q = d.quay_ve || {}, dang = S.cn === 'dangcn' || ['chup', 'day', 'qua_gio', 'cho_viec', 'gui', 'tai'].includes(d.dang_sao);
  $$('[data-qv-nut]').forEach(b => { b.hidden = !q.co || !!d.an_toan; b.title = q.co ? CHU_CN.qvRe(q.ban) : '';
    b.innerHTML = ICON['rotate-ccw'] + nbsp(CHU_CN.quayve); });
  $$('[data-quayve]').forEach(b => { b.disabled = dang || !!q.khoa; });   // QĐ287: khóa thì bấm không được
}
function moQuayVe() {   // 39–44
  const q = (D.capnhat || {}).quay_ve || {}; if (!q.co || q.khoa || S.cn === 'dangcn') return;   // N33; QĐ287: khóa không mở hộp
  const dam = cum(CHU_CN.qvDam), chu = cum(q.chu).replace(dam, '<b>' + dam + '</b>');
  xacnhan(CHU_CN.qvTieu(q.ban), chu + '<div class="t12 phu" style="margin-top:8px">' + cum(CHU_CN.qvChung) + '</div>', CHU_CN.quayve, async () => {
    try { await api('/capnhat/quayve', {dong_y_mat: !!q.mat_tu}); }
    catch (e) { if (e.status) bao(e.message, 'loi'); return; }
    bao(CHU_CN.qvBao, 'thongtin'); S.cn = 'dangcn'; tieuDangCn(CHU_CN.qvDang + q.ban); ve(); veQuayVe(D.capnhat); const het = Date.now() + 3 * 60e3;   // N32
    let roi = false;   // đã thấy máy chủ dừng
    const cho = async () => { try { const r = await fetch('/suckhoe', {cache: 'no-store'}); if (r.status === 421) { const e = new Error((await r.text()).replace(/<[^>]*>/g, '')); e.s421 = true; throw e; } const k = await r.json();   // QĐ656: 421 = tên không hợp lệ
      if (k.phienban === q.ban) { location.reload(); return; }
      if (roi && k.phienban) { const s = await api('/capnhat').catch(() => ({}));   // Y38d: lên lại bằng bản mới = quay về hỏng
        if (s.quayve_loi) { tieuDangCn(cau(s.quayve_loi.chu_hien)); $('[data-s="cn:dangcn"] .phu').textContent = ''; setTimeout(() => location.reload(), 5000); return; } }
    } catch (e) { if (e.s421) { tieuDangCn(e.message); return; } roi = true; }   // QĐ656: tên không hợp lệ → dừng chờ
      if (Date.now() < het) setTimeout(cho, 3000); };
    setTimeout(cho, 3000); }, 'rotate-ccw');
}
function tieuDangCn(chu) {   // tiêu đề thẻ đang cập nhật: mặc định "Đang cập nhật lên <bản>", lúc quay về "Đang quay về bản …"
  const e = $('[data-s="cn:dangcn"] .t20'); if (!e) return; if (!tieuDangCn.goc) tieuDangCn.goc = e.innerHTML;
  if (chu) e.textContent = chu; else e.innerHTML = tieuDangCn.goc; }
function moHopDrive(loai, cheDo) {   // lớp 5: hộp "Cập nhật khi chưa có bản sao Drive?" (30–34)
  if (!$('#h-cndrive')) $('#h-them').insertAdjacentHTML('afterend', '<div class="lop" id="h-cndrive" hidden><div class="hop"><div class="hop-dau">'
    + ICON['cloud-upload'] + '<b class="f1 t16">' + cum(CHU_CN.hopTieu) + '</b><button class="nut-ico" data-dong>' + icoMau(ICON.x, 'var(--phu)', 20) + '</button></div>'
    + '<div class="hop-than" id="cndrive-than"></div><div class="hop-chan" id="cndrive-chan"></div></div></div>');
  D.cnDrive = {loai, cheDo};
  $('#cndrive-than').innerHTML = '<div class="dong t13 xem-chu">' + ICON['circle-alert'] + '<span>' + cum(loai === 'qua_gio' ? D.capnhat.chu_qua_gio : D.capnhat.chu_drive) + '</span></div>'
    + '<div class="t12 phu">' + cum(CHU_CN.hopPhu) + '</div>';
  $('#cndrive-chan').innerHTML = (loai === 'qua_gio' ? '' : '<button class="btn btn-phu" data-cn-ketnoi>' + nbsp(CHU_CN.nutKetNoi) + '</button>')
    + '<button class="btn btn-phu" data-cn-huy>' + CHU_CN.nutHuy + '</button><button class="btn btn-chinh" data-cn-van>' + nbsp(CHU_CN.nutVan) + '</button>';
  mo('h-cndrive');
}
function veCapNhat(d) {
  D.capnhat = d;
  if (S.cn !== 'hong' && S.cn !== 'dangcn') S.cn = d.an_toan ? 'antoan' : d.co_ban_moi ? 'coban' : 'moinhat';   // N31
  $('#ban-hien').textContent = d.ban_dang; $$('.cn-dang').forEach(e => e.textContent = d.ban_dang);
  $$('.cn-moi').forEach(e => e.textContent = d.ban_moi || '');
  $('#cn-luc').textContent = d.luc_kiem ? luc(d.luc_kiem) : 'chưa kiểm';
  if (d.nhip_phut) $('#cn-nhip').innerHTML = hai(d.nhip_phut) + '&nbsp;phút';   // QĐ174: nhịp lấy từ máy chủ (01 chỗ)
  $('#cn-loi').textContent = d.loi ? ' · ' + d.loi + '.' : '';   // Y17 (d): lỗi kiểm bản mới hiện cố định cạnh giờ kiểm
  const moi = d.thaydoi.find(m => m.ban === d.ban_moi) || d.thaydoi[0] || {dong: []};
  $('#cn-thaydoi').innerHTML = moi.dong.map(x => '<div class="dong t13">' + ICON.check + '<span>' + cum(x) + '</span></div>').join('');   // Y41e (CDO U18b L3): hiện đủ mọi dòng của bản, bỏ trần 05 dòng
  const tomTat = ban => (d.tomtat || {})[ban] || (ban === d.ban_dang ? 'Bản đang dùng' : 'Bản đã dùng');   // dòng "Tóm tắt:" ở THAYDOI.md (N07)
  const cot = 'grid-template-columns:120px 1fr 160px';
  const tdk = d.tien_do, dangKiemDong = tdk && tdk.den === d.ban_dang && !tdk.loi && !tdk.treo && ['nang', 'kiem'].includes(tdk.buoc);
  const kiem = x => !x.kiem ? (dangKiemDong && x.ban === d.ban_dang   // QĐ261 dòng 9: kiểm đang chạy nền
      ? '<span class="ks">' + icoMau(ICON.loader, 'var(--xanh-chu)', 13) + '<span>' + cum(SL.dangKiem(tdk.buoc === 'kiem' ? +(tdk.chi_tiet || {}).da || 0 : 0,
        tdk.buoc === 'kiem' ? (tdk.chi_tiet || {}).tong || 6 : 6)) + '</span></span>' : '')
    : '<span class="ks ' + (x.kiem.dat ? 'dat' : 'canh') + '">' + icoMau(ICON[x.kiem.dat ? 'circle-check' : 'circle-alert'],
    x.kiem.dat ? 'var(--dat)' : 'var(--canh)', 13) + '<span>' + CHU_CN.kiem + cum(x.kiem.chu) + '</span></span>';   // lớp 4, N36 (b)
  $('#ls-capnhat').innerHTML = d.lichsu.map(x => '<div class="hang" style="' + cot + '"><b class="so" data-l="Bản">' + esc(x.ban)
    + '</b><span data-l="Nội dung">' + cum(tomTat(x.ban)) + kiem(x) + '</span><span data-l="Ngày cài" class="so">' + ngay(x.luc) + '</span></div>').join('');
  veAnToan(d); veQuayVe(d);
  const o = d.o_trong || {du: true}, oc = $('#cn-otrong');
  if (oc) oc.innerHTML = !o.chu ? '' : '<div class="ot-dong ' + (o.du ? 'dat' : 'canh') + '">' + icoMau(ICON[o.du ? 'circle-check' : 'hard-drive'], o.du ? 'var(--dat)' : 'var(--canh)', 14)
    + '<span>' + cum(o.chu) + '</span></div>' + (o.lam ? '<div class="t12 phu" style="margin-top:2px">' + cum(o.lam) + '</div>' : '');   // N36 (b)
  if (oc && d.co_ban_moi && d.drive_bat === false) {   // QĐ278 Z21 dòng 4 (thay 02 dòng nâng dữ liệu), QĐ280, QĐ282 dòng 7
    oc.insertAdjacentHTML('beforeend', '<div class="ot-dong">' + icoMau(ICON['cloud-off'], 'var(--phu)', 14) + '<span class="phu">' + cum(SL.tat) + '</span></div>'
      + (d.nang_dulieu === true ? '<div class="ot-dong xem-chu">' + icoMau(ICON.database, 'var(--xem)', 14) + '<span>' + cum(SL.tatNd) + '</span></div>' : ''));
  } else if (oc && d.co_ban_moi && typeof d.nang_dulieu === 'boolean') {   // QĐ261 dòng 1: thẻ Có bản mới biết trước có nâng dữ liệu không
    const mau = d.nang_dulieu ? 'var(--xem)' : 'var(--phu)';
    oc.insertAdjacentHTML('beforeend', '<div class="ot-dong">' + icoMau(ICON.database, mau, 14) + '<span>' + cum(d.nang_dulieu ? SL.ndCo : SL.ndKhong) + '</span></div>');
  }
  const sl = veSauLen(d);   // QĐ261 dòng 4–8: thẻ bản đang dùng sau khi tải lại
  const kl = $('#cn-kiemloi'), k = d.kiem_hien;   // N36 (e): lỗi kiểm sau cập nhật hiện cả ở thẻ đầu
  if (kl) { kl.hidden = !k || k.dat || sl.co; if (k && !k.dat) kl.innerHTML = icoMau(ICON['circle-alert'], 'var(--canh)', 13) + '<span>' + CHU_CN.kiem + cum(k.chu) + '</span>'; }
  const qk = (d.quay_ve || {}).khoa;   // QĐ287 (Z24): bản sao trước khi nâng đã xóa → nút hiện, khóa; dòng báo dưới dòng bản
  $$('[data-qv-nut]').forEach(b => {   // QĐ261 dòng 7: kiểm chưa đạt thì "Quay về bản trước" thành nút viền (mở hộp quay về Z16)
    b.className = sl.loiKiem ? 'btn btn-phu' : 'btn-chu';
    b.innerHTML = icoMau(ICON['rotate-ccw'], sl.loiKiem ? 'var(--chu)' : 'var(--xanh-chu)', sl.loiKiem ? 16 : 14) + nbsp(CHU_CN.quayve);
    if (qk) { b.className = 'btn-chu qv-khoa'; b.innerHTML = icoMau(ICON.lock, 'var(--phu)', 14) + nbsp(CHU_CN.quayve);   // Z24 dòng 2
      b.disabled = true; b.title = d.quay_ve.chu; } });
  const qkd = $('#cn-qvkhoa');
  if (qkd) { qkd.hidden = !qk; qkd.innerHTML = qk ? icoMau(ICON['archive-x'], 'var(--phu)', 14) + '<span>' + cum(d.quay_ve.chu) + '</span>' : ''; }
  if (d.quayve_loi) $('#ls-capnhat').insertAdjacentHTML('afterbegin', '<div class="hang" style="' + cot + '"><b class="so">' + esc(d.ban_dang)   // Y38d
    + '</b><span data-l="Nội dung"><span class="ks canh">' + icoMau(ICON['rotate-ccw'], 'var(--canh)', 13) + '<span>' + cum(cau(d.quayve_loi.chu_hien))
    + '</span></span></span><span data-l="Ngày cài" class="so">' + ngay(d.quayve_loi.luc) + '</span></div>');
  $$('[data-s="cn:coban"] [data-capnhat]').forEach(b => { b.disabled = !o.du; b.title = o.du ? '' : CHU_CN.khoaRe; });
  if (D.coBanMoi !== !!d.co_ban_moi) { D.coBanMoi = !!d.co_ban_moi; veMenuCd(); }   // chấm xanh "có bản mới" ở menu Cài đặt
  ve();
  const t = d.tien_do;   // QĐ253: mở trang (hoặc vừa tải lại sang bản mới) giữa lúc đang cập nhật thì hiện tiếp tiến độ 08 bước
  const dangLuot = t && !t.loi && !t.treo && t.buoc !== 'xong' && t.tu && t.den;   // QĐ255 điểm 2: cờ treo do máy chủ tính
  if (dangLuot && !daLen(d.ban_dang, t.den) && S.cn !== 'dangcn') choCapNhat(t.tu, t.den, d);   // bản cũ còn chạy: hiện tiếp tiến độ
  else if ((dangLuot && t.den === d.ban_dang) || sl.keoDrive) theoKiem();   // QĐ258, QĐ261: kiểm 06 điểm, Drive đang chạy nền
}
// QĐ261 (bản vẽ Z19, chữ U19 anh duyệt dòng 1–9): chữ thẻ Có bản mới và thẻ bản đang dùng sau khi tải lại, viết ở 01 chỗ này.
const SL = {ndKhong: 'Không nâng dữ liệu: bản sao Drive đẩy sau khi lên bản mới.', ndCo: 'Có nâng dữ liệu: đẩy bản sao Drive xong mới cập nhật.',
  // QĐ278 Z21 dòng 4, 6 (QĐ288 "lưu"), QĐ282 dòng 7: công tắc Sao lưu Google Drive đang tắt
  tat: 'Sao lưu Google Drive đang tắt: bản sao chỉ lưu trên máy chủ.', tatNd: 'Bản này có nâng dữ liệu.', tatSau: 'Bản sao Drive: tắt',
  vuaLen: (b, l, g) => 'Vừa lên bản ' + b + ' lúc ' + l + ' · tổng thời gian ' + g,
  dangKiem: (k, n) => 'Kiểm sau cập nhật: đang kiểm ' + hai(k) + '/' + hai(n),
  vanChay: b => 'Bản ' + b + ' vẫn chạy. Lỗi đã ghi nhật ký và báo chuông.',
  dangDay: (k, n) => 'Bản sao Drive: đang đẩy ' + hai(k) + '/' + hai(n) + ' tệp', daLen: n => 'Bản sao Drive: đã lên ' + hai(n) + '/' + hai(n) + ' tệp',
  // QĐ273 (anh "Chọn A"): giờ hẹn đẩy lại sớm nhất trong hàng chờ, giờ Việt Nam
  chuaLenHet: (k, n, hen) => 'Bản sao Drive: chưa lên hết ' + hai(k) + '/' + hai(n) + ' tệp' + (hen ? ' · tự đẩy lại từ ' + hen : '')};
function veSauLen(d) {   // trả {co, loiKiem, keoDrive}; không có lượt vừa lên bản này thì xóa trống
  const e = $('#cn-saulen'), the = $('[data-s="cn:moinhat"]'), t = d.tien_do, k = d.kiem_hien;
  const co = !!(e && t && t.den === d.ban_dang && !t.loi && !t.treo && ['nang', 'kiem', 'xong'].includes(t.buoc));
  if (the) the.classList.remove('vien-loi');
  if (!co) { if (e) e.innerHTML = ''; return {}; }
  const moc = t.moc || {}, luc = moc.kiem || t.xong || moc.nang || '';
  const dong = (lop, ico, mau, chu) => '<div class="ks ' + lop + '">' + icoMau(ICON[ico], mau, 14) + '<span>' + cum(chu) + '</span></div>';
  let h = dong('dat', 'circle-check', 'var(--dat)', SL.vuaLen(t.den, gio(luc), mmss((Date.parse(luc) - Date.parse(t.bat_dau)) / 1000)));
  const dangKiem = t.buoc !== 'xong', loiKiem = !dangKiem && !!k && !k.dat;
  if (dangKiem) { const c = t.buoc === 'kiem' ? t.chi_tiet || {} : {}; h += dong('', 'loader', 'var(--xanh-chu)', SL.dangKiem(+c.da || 0, c.tong || 6)); }
  else if (k) h += dong(k.dat ? 'dat' : 'canh', k.dat ? 'circle-check' : 'circle-alert', k.dat ? 'var(--dat)' : 'var(--canh)', CHU_CN.kiem + k.chu)
    + (k.dat ? '' : '<div class="t12 phu">' + cum(SL.vanChay(d.ban_dang)) + '</div>');
  const dn = t.drive_nen;
  if (t.drive_tat) h += '<div class="ks phu">' + icoMau(ICON['cloud-off'], 'var(--phu)', 14) + '<span>' + cum(SL.tatSau) + '</span></div>';   // QĐ278 Z21 dòng 6
  if (dn && dn.tong) h += dn.da >= dn.tong ? dong('dat', 'cloud-check', 'var(--dat)', SL.daLen(dn.tong))
    : dn.loi ? dong('xem', 'cloud-alert', 'var(--xem)', SL.chuaLenHet(dn.da, dn.tong, gio(dn.hen || ''))) : dong('', 'cloud-upload', 'var(--xanh-chu)', SL.dangDay(dn.da, dn.tong));
  e.innerHTML = h;
  if (the) the.classList.toggle('vien-loi', loiKiem);
  return {co, loiKiem, keoDrive: !!(dn && dn.tong && dn.da < dn.tong)};   // CDO U21 G2: Drive lỗi vẫn theo dõi (tự đẩy lại)
}
function moCapNhat() {
  const viec = D.capnhat.so_viec_ai, o = D.capnhat.o_trong || {du: true};
  if (!o.du) { bao(o.chu + ' ' + (o.lam || ''), 'loi'); return; }   // lớp 1: nút đã khóa; phòng khi bấm qua phím
  $('#cn-viec').innerHTML = viec ? 'Đang có <b>' + hai(viec) + '</b> việc AI chạy.' : 'Không có việc AI nào đang chạy.';
  mo('h-capnhat');
}
async function capNhat(cheDo, van) {
  dongHop(); const cu = D.capnhat.ban_dang, moi = D.capnhat.ban_moi;
  try { const kq = await api('/capnhat', {che_do: cheDo, van_capnhat: !!van});
    if (kq.can_chon) { moHopDrive(kq.can_chon, cheDo); return; }   // lớp 5: Drive chưa kết nối → anh chọn
    if (kq.cho) { bao('Đã hẹn: chờ việc AI đang chạy xong (tối đa 30 phút) rồi tự cập nhật.', 'xong'); return; } }
  catch (e) { if (e.status) { S.cn = 'hong'; $('#cn-lydo').textContent = 'Lý do: ' + cau(e.message); ve(); } return; }
  choCapNhat(cu, moi);
}
// <TD8> 0.8.1 (QĐ249, QĐ251, QĐ253): thẻ "Đang cập nhật" hiện % theo 08 bước, đúng bản vẽ Z18 (CDO U17). Chữ anh duyệt
// nguyên văn ở bảng màn 09 (Bangdulieu_Manhinh_GD1), viết ở 01 chỗ này. Bước có số đo (tệp i/07, điểm k/06, tệp lên Drive)
// tính theo số đo; bước 5–7 ước tính theo thời gian các lần trước (máy chủ tính từ F04, trả ở tien_do.du_kien).
const TD8 = {ma: ['o_trong', 'chup', 'drive', 'gui', 'tai', 'khoidong', 'nang', 'kiem'], uoc: ['tai', 'khoidong', 'nang'],
  ten: ['Kiểm ổ trống', 'Sao lưu dữ liệu', 'Bản sao Drive', 'Gửi lệnh cập nhật', 'Tải gói cài', 'Thay bản chạy', 'Nâng dữ liệu', 'Kiểm sau cập nhật'],
  cot: {o_trong: 'đang kiểm', drive: 'đang đẩy lên', gui: 'đang gửi'}, uocTinh: 'ước tính', xong: 'xong', cham: 'lâu hơn ước tính',
  quaGio: 'quá 10 phút', chuaDuoc: 'chưa được', tep: ' tệp', diem: ' điểm', sauUoc: ' (ước tính)', thuongLe: ' lâu hơn thường lệ',
  chuaNoi: 'chưa nối Drive', chuaLenHet: 'chưa lên hết',   // QĐ255 điểm 3: bước 3 bỏ qua
  tat: 'tắt',   // QĐ278 Z21 dòng 5: công tắc Sao lưu Google Drive tắt
  sauLen: 'sau khi lên bản', sauTaiLai: 'sau khi tải lại',   // QĐ261 dòng 2, 3: Drive đẩy nền, kiểm chạy nền sau khi tải lại
  dang: b => 'Đang cập nhật lên ' + b, daLen: b => 'Đã lên bản ' + b, chuaLen: b => 'Chưa cập nhật được lên ' + b,
  buoc: k => 'Bước ' + k + '/8:', dung: k => 'Dừng ở bước ' + k + '/8:', xongBuoc: 'Xong 08/08 bước', get quaChu() { return (typeof xh === 'function' ? xh : String)('Bản sao Drive quá 10 phút, chờ {gọi} chọn'); },
  daChay: 'Đã chạy ', tong: 'Tổng thời gian ', conKhoang: p => ' · còn khoảng ' + hai(p) + ' phút (ước tính)',
  conDuoi: ' · còn dưới 01 phút (ước tính)', chuaUoc: ' · chưa ước tính được thời gian còn lại',
  get phuDang() { return (typeof xh === 'function' ? xh : String)('Trang tự tải lại khi xong. {Gọi} không cần bấm gì thêm.'); }, get phuCham() { return (typeof xh === 'function' ? xh : String)('Phần mềm vẫn đang chờ. {Gọi} không cần bấm gì thêm.'); },
  get phuQua() { return (typeof xh === 'function' ? xh : String)('{Gọi} chọn ở hộp đang mở.'); }, phuLoi: b => 'Chưa gửi lệnh cập nhật nên bản ' + b + ' và dữ liệu giữ nguyên. Lỗi ghi vào nhật ký.',
  phuXong: 'Trang tự tải lại sau 03 giây.', thuLai: 'Thử lại',
  NGUONG_CHAM: 2,   // điểm (a): bước ước tính chạy quá 02 lần thời gian dự kiến thì chuyển "lâu hơn ước tính"
  mau: {dang: 'var(--xanh-chu)', cham: 'var(--xem)', loi: 'var(--canh)', xong: 'var(--dat)', cho: 'var(--phu)', chu: 'var(--chu)'}};
ICON.circle = ICON.circle || ICON['circle-check'].replace(/\s*<path[^>]*\/>/, '');   // `circle` xám: bước chưa tới (bỏ dấu tích)
ICON['circle-minus'] = ICON['circle-minus'] || ICON['circle-check'].replace('lucide-circle-check', 'lucide-circle-minus')
  .replace(/<path d="[^"]*"/, '<path d="M8 12h8"');   // QĐ255 điểm 3: bước 3 bỏ qua (Lucide circle-minus)
// QĐ261, QĐ262 (bản vẽ Z19): 02 icon Lucide (giấy phép ISC) lấy đúng nét trong bản vẽ: Drive đã lên đủ, Drive lỗi / chuông.
const svgLucide = (ten, net) => '<svg\n  style="flex:none;vertical-align:middle;color:var(--chu)" class="lucide lucide-' + ten + '"\n  xmlns="http://www.w3.org/2000/svg"\n'
  + '  width="16"\n  height="16"\n  viewBox="0 0 24 24"\n  fill="none"\n  stroke="currentColor"\n  stroke-width="2"\n  stroke-linecap="round"\n'
  + '  stroke-linejoin="round"\n>\n' + net.map(d => d.startsWith('<') ? '  ' + d + '\n' : '  <path d="' + d + '" />\n').join('') + '</svg>';
ICON['cloud-check'] = ICON['cloud-check'] || svgLucide('cloud-check', ['m17 15-5.5 5.5L9 18', 'M5 17.743A7 7 0 1 1 15.71 10h1.79a4.5 4.5 0 0 1 1.5 8.742']);
// QĐ278, QĐ287 (bản vẽ Z21, Z24): Drive tắt, không còn bản sao để quay về, nút khóa
ICON['cloud-off'] = ICON['cloud-off'] || svgLucide('cloud-off', ['m2 2 20 20', 'M5.782 5.782A7 7 0 0 0 9 19h8.5a4.5 4.5 0 0 0 1.307-.193',
  'M21.532 16.5A4.5 4.5 0 0 0 17.5 10h-1.79A7.008 7.008 0 0 0 10 5.07']);
ICON['archive-x'] = ICON['archive-x'] || svgLucide('archive-x', ['<rect width="20" height="5" x="2" y="3" rx="1" />',
  'M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8', 'm9.5 17 5-5', 'm9.5 12 5 5']);
ICON.lock = ICON.lock || svgLucide('lock', ['<rect width="18" height="11" x="3" y="11" rx="2" ry="2" />', 'M7 11V7a5 5 0 0 1 10 0v4']);
ICON['cloud-alert'] = ICON['cloud-alert'] || svgLucide('cloud-alert', ['M12 12v4', 'M12 20h.01', 'M17 18h.5a1 1 0 0 0 0-9h-1.79A7 7 0 1 0 7 17.708']);
ICON['triangle-alert'] = ICON['triangle-alert'] || svgLucide('triangle-alert', ['m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3', 'M12 9v4', 'M12 17h.01']);   // Lucide 0.468.0 (ISC): dòng nhắc Q26 màn Thông số (L-P8-2)
// <CA> Y46 (QĐ263, QĐ264, QĐ271, QĐ306, QĐ307; bản vẽ Z20): khối "Công cụ AI" ở màn Cập nhật. Chữ anh duyệt nguyên văn
// ở bảng màn 09 (Bangdulieu_Manhinh_GD1, Z20 dòng 1–13, 15b, 20), viết ở 01 chỗ này. Số bản, giờ lấy từ máy chủ.
const CA = {tieu: 'Công cụ AI', gat: 'Tự nâng mỗi ngày',
  moTa: 'Công cụ chạy gói Claude, gói ChatGPT trên máy chủ. Chỉ nhận bản hãng đã ra từ 24 giờ, kiểm thử đạt mới dùng; chưa đạt thì tự về bản trước.',
  cot: ['Công cụ', 'Bản đang dùng', 'Bản mới của hãng', 'Nâng gần nhất'],
  truoc: b => 'bản trước ' + b, oGoi: b => b + ' · trong gói', moiNhat: 'Đã mới nhất', raLuc: r => 'ra lúc ' + r,
  chuaDat: 'chưa đạt, không dùng', khongLai: 'không tự nâng lại',
  thuong: k => 'Đang dùng bản mới nhất. Lần kiểm tới: ' + k + '.',
  cho: (t, b, ra, sau) => t + ' có bản ' + b + ' (ra lúc ' + ra + '). Tự nâng khi bản ra đủ 24 giờ, sau ' + sau + '.',
  choPhu: 'Muốn có ngay thì bấm Nâng công cụ AI.',
  choDu: (t, b, ra, k) => t + ' có bản ' + b + ' (ra lúc ' + ra + '). Tự nâng lúc ' + k + '.',   // QĐ311 L4: bản đã đủ 24 giờ
  nut: 'Nâng công cụ AI', nutKhoa: 'Đang dùng bản mới nhất', dangNut: 'Đang nâng…',
  hopTieu: (t, b) => 'Nâng ' + t + ' lên ' + b + '?',
  hopChu: (chua24, co, y) => (chua24 ? 'Bản này ra chưa đủ 24 giờ. ' : '') + 'Phần mềm tải khoảng ' + co
    + ', kiểm thử rồi mới dùng; chưa đạt thì tự về bản ' + y + '. AI vẫn chạy trong lúc nâng.',
  dang: (t, b) => 'Đang nâng ' + t + ' lên ' + b + ': tải và kiểm thử.', dangPhu: y => 'Trong lúc nâng, AI vẫn chạy bằng bản ' + y + '.',   // QĐ309 (Z20 dòng 8b, A)
  dat: (t, b, l) => 'Đã nâng ' + t + ' lên ' + b + ' lúc ' + l + ' · kiểm thử đạt.',
  lui: (t, b, y) => t + ' ' + b + ' kiểm thử chưa đạt, đã tự về bản ' + y + '.',
  luiPhu: b => 'AI vẫn chạy bình thường. Bản ' + b + ' không thử lại. Lỗi đã ghi nhật ký và báo chuông.',
  ve: 'Về bản trước', veTieu: (t, y) => 'Về ' + t + ' bản ' + y + '?', veChu: (x, y) => 'Bản ' + x + ' không tự nâng lại. Lượt AI mới dùng bản ' + y + ' ngay.',
  daVe: (t, y, l, x) => 'Đã về ' + t + ' bản ' + y + ' lúc ' + l + '. Bản ' + x + ' không tự nâng lại.',
  get tat() { return (typeof xh === 'function' ? xh : String)('Tự nâng đang tắt. Hãng có bản mới thì hiện ở đây; {gọi} bấm Nâng công cụ AI để nâng.'); },
  tamDung: b => (typeof xh === 'function' ? xh : String)('Tự nâng tạm dừng: {gọi} đã quay về bản ' + b + ', công cụ AI dùng bản trong gói của bản này.'),
  tamDungPhu: 'Bật lại: gạt công tắc Tự nâng mỗi ngày, hoặc cập nhật lên bản mới.',
  hoan: (t, b, g, y, n) => 'Hoãn nâng ' + t + ' ' + b + ': gói ' + g + ' đang hết hạn mức nên chưa kiểm thử được. Vẫn dùng bản ' + y
    + '; lượt kiểm 03:00 ' + n + ' thử lại.',   // QĐ307 dòng 20 (QĐ306): dòng xám, không chuông; n theo QĐ308 điểm 11
  goiTen: {claude: 'Claude', chatgpt: 'ChatGPT'}, homNay: 'hôm nay', ngayMai: 'ngày mai',
  chuaNang: 'Chưa nâng',   // QĐ308 điểm 4: cột "Nâng gần nhất" khi chưa nâng lần nào
  mau: {dat: 'var(--dat)', xem: 'var(--xem)', xam: 'var(--phu)', xanh: 'var(--xanh-chu)'}};
ICON['monitor-cog'] = svgLucide('monitor-cog', ['M12 17v4', 'm14.305 7.53.923-.382', 'm15.228 4.852-.923-.383', 'm16.852 3.228-.383-.924',
  'm16.852 8.772-.383.923', 'm19.148 3.228.383-.924', 'm19.53 9.696-.382-.924', 'm20.772 4.852.924-.383', 'm20.772 7.148.924.383',
  'M22 13v2a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7', 'M8 21h8', '<circle cx="18" cy="6" r="3" />']);   // QĐ653
ICON.stamp = svgLucide('stamp', ['M14 13V8.5C14 7 15 7 15 5a3 3 0 0 0-6 0c0 2 1 2 1 3.5V13',
  'M20 15.5a2.5 2.5 0 0 0-2.5-2.5h-11A2.5 2.5 0 0 0 4 15.5V17a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1z', 'M5 22h14']);   // QĐ653
ICON.sun = svgLucide('sun', ['<circle cx="12" cy="12" r="4" />', 'M12 2v2', 'M12 20v2', 'm4.93 4.93 1.41 1.41', 'm17.66 17.66 1.41 1.41', 'M2 12h2',
  'M20 12h2', 'm6.34 17.66-1.41 1.41', 'm19.07 4.93-1.41 1.41']);
ICON.moon = svgLucide('moon', ['M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401']);
ICON.monitor = svgLucide('monitor', ['<rect width="20" height="14" x="2" y="3" rx="2" />', '<line x1="8" x2="16" y1="21" y2="21" />',
  '<line x1="12" x2="12" y1="17" y2="21" />']);
ICON['mic-vocal'] = ICON['mic-vocal'] || svgLucide('mic-vocal', ['m11 7.601-5.994 8.19a1 1 0 0 0 .1 1.298l.817.818a1 1 0 0 0 1.314.087L15.09 12',
  'M16.5 21.174C15.5 20.5 14.372 20 13 20c-2.058 0-3.928 2.356-6 2-2.072-.356-2.775-3.369-1.5-4.5', '<circle cx="16" cy="7" r="5" />']);   // T10-10b ngăn Giọng nói (QĐ694 lv_cd.js 85; Lucide ISC)
ICON.play = ICON.play || svgLucide('play', ['<polygon points="6 3 20 12 6 21 6 3" />']);   // T10-10b nút Thử loa (QĐ694 lv_cd.js 87; Lucide ISC)
ICON.mic = ICON.mic || svgLucide('mic', ['M12 19v3', 'M19 10v2a7 7 0 0 1-14 0v-2', '<rect x="9" y="2" width="6" height="13" rx="3" />']);   // T10-12b dòng Micro, nút Thử mic (QĐ694 lv_cd.js 92–93; Lucide ISC)
ICON.scaling = ICON.scaling || svgLucide('scaling', ['M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7', 'M14 15H9v-5', 'M16 3h5v5', 'M21 3 9 15']);   // QĐ692 I03 dòng Kích cỡ (Lucide ISC)
ICON.smile = ICON.smile || svgLucide('smile', ['<circle cx="12" cy="12" r="10" />', 'M8 14s1.5 2 4 2 4-2 4-2', '<line x1="9" x2="9.01" y1="9" y2="9" />', '<line x1="15" x2="15.01" y1="9" y2="9" />']);   // QĐ692 I02 ngăn Linh vật (Lucide ISC)
ICON['circle-chevron-right'] = svgLucide('circle-chevron-right', ['<circle cx="12" cy="12" r="10" />', 'm10 8 4 4-4 4']);   // QĐ585
ICON['circle-pause'] = ICON['circle-pause'] || svgLucide('circle-pause', ['<circle cx="12" cy="12" r="10" />',
  '<line x1="10" x2="10" y1="15" y2="9" />', '<line x1="14" x2="14" y1="15" y2="9" />']);
ICON['circle-arrow-up'] = ICON['circle-arrow-up'] || svgLucide('circle-arrow-up', ['<circle cx="12" cy="12" r="10" />', 'm16 12-4-4-4 4', 'M12 16V8']);
ICON['panel-left-open'] = ICON['panel-left-open'] || svgLucide('panel-left-open', ['<rect width="18" height="18" x="3" y="3" rx="2" />', 'M9 3v18', 'm14 9 3 3-3 3']);   // Lucide 0.468.0 (ISC): mở cột hội thoại (QĐ427, QĐ678)
// 0.10.1 P4 (QĐ674 bộ A, QĐ678 (1)): icon 04 nhóm thanh trái + nút thu gọn thanh trái – Lucide 0.468.0 (ISC), cùng bản icon đang dùng (CDO F1)
ICON['shopping-bag'] = ICON['shopping-bag'] || svgLucide('shopping-bag', ['M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z', 'M3 6h18', 'M16 10a4 4 0 0 1-8 0']);
ICON['cpu'] = ICON['cpu'] || svgLucide('cpu', ['<rect width="16" height="16" x="4" y="4" rx="2" />', '<rect width="6" height="6" x="9" y="9" rx="1" />',
  'M15 2v2', 'M15 20v2', 'M2 15h2', 'M2 9h2', 'M20 15h2', 'M20 9h2', 'M9 2v2', 'M9 20v2']);
ICON['link'] = ICON['link'] || svgLucide('link', ['M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71', 'M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71']);
ICON['settings-2'] = ICON['settings-2'] || svgLucide('settings-2', ['M20 7h-9', 'M14 17H5', '<circle cx="17" cy="17" r="3" />', '<circle cx="7" cy="7" r="3" />']);
ICON['panel-left'] = ICON['panel-left'] || svgLucide('panel-left', ['<rect width="18" height="18" x="3" y="3" rx="2" />', 'M9 3v18']);
const caVn = t => theoMui(t);   // QĐ636: giờ theo múi đã chọn (tên cũ giữ, dùng trong khối Công cụ AI)
const caSo = b => String(b || '0.0.0').split('.').map(x => parseInt(x, 10) || 0);
const caCao = (a, b) => { const x = caSo(a), y = caSo(b); for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i]; return false; };
// QĐ386 (LOI-CN-089): bản đang chạy ≥ bản yêu cầu là đã lên (watchtower kéo bản mới nhất, có thể mới hơn bản ghi lúc bấm).
// Chỉ dùng để quyết định "bản cũ còn chạy" (gọi choCapNhat); khi nhận lượt, máy chủ ghi den = bản thật (tiendo.vao_ban_moi).
const daLen = (dang, den) => !!den && !caCao(den, dang);
const caBan = (so, goi) => goi ? (so ? so + ' trong gói' : 'trong gói') : so;   // QĐ307 dòng 10, 11, 15b: bản trong gói
function caLuc(t, bay) {   // "10:00 hôm nay" · "10:00 ngày mai" · ngày khác: "10:00 ngày 23/11/2026"
  const v = caVn(t), n = v.slice(0, 10);
  const ngayChu = n === caVn(bay).slice(0, 10) ? CA.homNay : n === caVn(bay + 864e5).slice(0, 10) ? CA.ngayMai
    : 'ngày ' + ngay(v).slice(0, n.slice(0, 4) === caVn(bay).slice(0, 4) ? 5 : 10);   // cùng năm thì bỏ năm
  return (v.slice(11, 16) + ' ' + ngayChu).replace(/ /g, '\u00a0');   // giờ và ngày không tách khi xuống dòng
}
const caCum = s => cum(s).replace(/(ngày|hôm) (mai|nay)|kiểm thử( đạt)?|trong gói/g, x => x.replace(/ /g, '&nbsp;'));   // U36 L1, L3; U37a L5
const caKiemToi = (t, gk) => {   // lượt kiểm 03:00 kế tiếp sau lúc t (ms)
  const v = caVn(t), lech = Date.parse(v + 'Z') - Math.floor(Date.parse(t) / 1000) * 1000, moc = Date.parse(v.slice(0, 10) + 'T' + hai(gk) + ':00:00Z') - lech;   // giờ kiểm theo múi đã chọn
  return Date.parse(t) < moc ? moc : moc + 864e5; };
const caKiemTiep = (c, bay) => { const gk = c.gio_kiem ?? 3, v = caVn(bay); return hai(gk) + ':00 ' + (c.kiem_ngay === v.slice(0, 10) || +v.slice(11, 13) >= gk ? CA.ngayMai : CA.homNay); };   // dòng 5; đã qua giờ kiểm hôm nay thì lượt tới là ngày mai (SOAT-CAIDAT P3-3)
const caHomNay = (t, bay) => !!t && caVn(t).slice(0, 10) === caVn(bay).slice(0, 10);
function caMoi(x) {   // bản mới của hãng còn nâng được (chưa hỏng, chưa về tay)
  const h = x.hang; return !!(h && h.ban && caCao(h.ban, x.ban) && !(x.hong || []).includes(h.ban)) ? h : null;
}
function caDich(c) {   // gói nút "Nâng công cụ AI" nâng (gói đầu tiên có bản mới nâng được)
  if (c.dang_nang || c.tam_dung || c.chan) return null;
  return c.goi.find(x => { const h = caMoi(x); return h && h.uoc_chu; }) || null;
}
function htmlCongCu(c, bay) {
  const dong = (mau, ico, chu, phu) => '<span class="ks"' + (mau ? ' style="color:' + mau + '"' : '') + '>' + icoMau(ICON[ico], mau || 'var(--chu)', 14)
    + '<span>' + caCum(chu) + '</span></span>' + (phu ? '<div class="t12 phu" style="margin-top:4px">' + caCum(phu) + '</div>' : '');
  const bat = c.bat && !c.tam_dung, dn = c.dang_nang;
  let h = '<div class="dong" style="gap:8px;align-items:center">' + ICON.wrench + '<span class="t16 b7 f1">' + CA.tieu + '</span><span class="t13">'
    + CA.gat + '</span><button class="gat-o nut-gat" data-cagat role="switch" aria-checked="' + bat + '" aria-label="' + CA.gat + '">'
    + '<input type="checkbox" tabindex="-1"' + (bat ? ' checked' : '') + '><span class="gat"></span></button></div>'
    + '<div class="phu t12" style="margin:4px 0 8px">' + cum(CA.moTa) + '</div>'
    + '<div class="cl-hang cl5 tieu-de">' + CA.cot.map(x => '<span>' + x + '</span>').join('') + '<span></span></div>';
  c.goi.forEach(x => {
    const hg = x.hang, gan = [x.nang_luc, (x.su_kien || {}).luc].filter(Boolean).sort().pop();
    let o3 = '';
    if (hg && hg.ban) {
      if (!caCao(hg.ban, x.ban)) o3 = '<span class="so" style="color:' + CA.mau.dat + '">' + CA.moiNhat + '</span>';
      else if ((x.ve_tay || []).includes(hg.ban)) o3 = '<span class="so" style="color:' + CA.mau.xam + '">' + esc(hg.ban) + '</span><div class="t12 phu">' + CA.khongLai + '</div>';
      else if ((x.hong || []).includes(hg.ban)) o3 = '<span class="so" style="color:' + CA.mau.xem + '">' + esc(hg.ban) + '</span><div class="t12" style="color:' + CA.mau.xem + '">' + CA.chuaDat + '</div>';
      else o3 = '<span class="so" style="color:' + CA.mau.xanh + '">' + esc(hg.ban) + '</span>' + (hg.ra_luc && caHomNay(hg.ra_luc, bay) ? '<div class="t12 phu">' + cum(CA.raLuc(caLuc(hg.ra_luc, bay))) + '</div>' : '');
    }
    const coVe = !x.trong_goi && !dn && !c.tam_dung;   // QĐ308 điểm 10: bị chặn thì khóa + câu rê chuột (không ẩn)
    h += '<div class="cl-hang cl5"><b>' + esc(x.ten) + '</b><span data-l="' + CA.cot[1] + '"><span class="so">' + caCum(x.trong_goi ? (x.ban ? CA.oGoi(x.ban) : '–') : x.ban) + '</span>'
      + (x.truoc || x.truoc_goi ? '<div class="t12 phu">' + caCum(CA.truoc(x.truoc || caBan(x.ban_goi, true))) + '</div>' : '')
      + '</span><span data-l="' + CA.cot[2] + '">' + o3 + '</span>'
      + '<span data-l="' + CA.cot[3] + '">' + (gan ? ngay(caVn(gan)) + ' ' + caVn(gan).slice(11, 16) : CA.chuaNang) + '</span><span class="phai">'
      + (!coVe ? '' : c.chan ? '<button class="btn-chu nho qv-khoa" disabled' + (c.chan_chu ? ' title="' + esc(c.chan_chu) + '"' : '') + '>'
        + icoMau(ICON['rotate-ccw'], 'var(--phu)', 14) + CA.ve + '</button>'
        : '<button class="btn-chu nho" data-cave="' + esc(x.goi) + '">' + icoMau(ICON['rotate-ccw'], 'var(--xanh-chu)', 14) + CA.ve + '</button>') + '</span></div>';
  });
  // dòng trạng thái (01 dòng): đang nâng > tạm dừng > việc vừa xảy ra hôm nay > tắt > hãng có bản mới > mới nhất
  let tt;
  const sk = c.goi.map(x => ({x, s: x.su_kien})).filter(o => o.s && bay < caKiemToi(o.s.luc, c.gio_kiem ?? 3))
    .sort((a, b) => a.s.luc < b.s.luc ? 1 : -1)[0];
  const cho = c.goi.map(x => ({x, m: caMoi(x)})).find(o => o.m);
  if (dn) { const x = c.goi.find(g => g.goi === dn.goi) || c.goi[0];
    tt = dong('', 'loader', CA.dang(x.ten, dn.ban || (x.hang || {}).ban), CA.dangPhu(dn.cu ? caBan(dn.cu, dn.cu_goi) : caBan(x.ban, x.trong_goi)))
      + '<div class="td" style="height:8px;margin-top:6px"><div class="tdf chay"></div></div>'; }
  else if (c.tam_dung) tt = dong(CA.mau.xem, 'circle-pause', CA.tamDung(c.tam_dung_ban || ''), CA.tamDungPhu);
  else if (!c.bat) tt = dong('', 'circle-pause', CA.tat);
  else if (sk) { const {x, s} = sk, y = caBan(s.giu, s.giu_goi), l = caVn(s.luc).slice(11, 16);
    tt = s.loai === 'dat' ? dong(CA.mau.dat, 'circle-check', CA.dat(x.ten, s.ban, l))
      : s.loai === 'hong' ? dong(CA.mau.xem, 'circle-alert', CA.lui(x.ten, s.ban, y), CA.luiPhu(s.ban))
      : s.loai === 've' ? dong('', 'rotate-ccw', CA.daVe(x.ten, y, l, s.ban))
      : dong(CA.mau.xam, 'clock', CA.hoan(x.ten, s.ban, CA.goiTen[x.goi] || x.ten, y,
        +caVn(s.luc).slice(11, 13) < (c.gio_kiem ?? 3) ? CA.homNay : CA.ngayMai)); }
  else if (cho) { const r = Date.parse(cho.m.ra_luc), du = r + (c.cho_gio || 24) * 3600e3;
    tt = !Number.isFinite(r) ? '' : du <= bay   // QĐ311 L4: mốc "sau …" đã qua thì ghi lượt kiểm kế tiếp như dòng 5
      ? dong('', 'circle-arrow-up', CA.choDu(cho.x.ten, cho.m.ban, caLuc(r, bay), caKiemTiep(c, bay)), CA.choPhu)
      : dong('', 'circle-arrow-up', CA.cho(cho.x.ten, cho.m.ban, caLuc(r, bay), caLuc(du, bay)), CA.choPhu); }
  else tt = dong(CA.mau.dat, 'circle-check', CA.thuong(caKiemTiep(c, bay)));
  const dich = caDich(c);
  const nut = dn ? '<button class="btn khoa" disabled>' + ICON.loader + CA.dangNut + '</button>'
    : dich ? '<button class="btn btn-chinh" data-canang="' + esc(dich.goi) + '">' + icoMau(ICON['circle-arrow-up'], 'var(--chu-tren-nut)', 16) + CA.nut + '</button>'
    : '<button class="btn khoa" disabled' + (c.chan_chu ? ' title="' + esc(c.chan_chu) + '"' : c.tam_dung || c.chan ? '' : ' title="' + CA.nutKhoa + '"') + '>' + icoMau(ICON['circle-arrow-up'], 'var(--phu)', 16) + CA.nut + '</button>';
  return h + '<div class="cl-chan"><div class="f1">' + tt + '</div>' + nut + '</div>';
}
// </CA>
async function napCongCu() {
  const e = $('#khoi-cl'); if (!e) return;
  try { D.ca = await api('/capnhat/congcu_ai'); } catch (er) { return; }
  D.ca.chan_chu = D.ca.chan === 'che_do_an_toan' ? CHU_CN.chan   // QĐ308 điểm 10: 0 chữ mới
    : D.ca.chan === 'dang_cap_nhat' ? TD8.dang(D.ca.cap_nhat_len || (D.capnhat || {}).ban_moi || '') : '';
  e.innerHTML = htmlCongCu(D.ca, Date.now());
  clearTimeout(napCongCu.h);
  if (D.ca.dang_nang && S.tab === 'capnhat' && S.trang === '09') napCongCu.h = setTimeout(napCongCu, 3000);   // đang nâng: xem tiếp
}
function moNangCongCu(goi) {
  const c = D.ca, x = c && c.goi.find(g => g.goi === goi), h = x && caMoi(x); if (!h) return;
  const chua24 = !(Date.now() - Date.parse(h.ra_luc) >= (c.cho_gio || 24) * 3600e3);
  xacnhan(CA.hopTieu(x.ten, h.ban), cum(CA.hopChu(chua24, h.uoc_chu, caBan(x.ban, x.trong_goi))), CA.nut, async () => {
    try { await api('/capnhat/congcu_ai/nang', {goi}); } catch (er) { /* bị chặn: vẽ lại theo trạng thái máy chủ */ }
    await napCongCu(); if (!D.ca.dang_nang) setTimeout(napCongCu, 1500); }, 'circle-arrow-up');
}
function moVeCongCu(goi) {
  const x = D.ca && D.ca.goi.find(g => g.goi === goi); if (!x || x.trong_goi) return;
  const y = x.truoc || caBan(x.ban_goi, true);
  xacnhan(CA.veTieu(x.ten, y), cum(CA.veChu(x.ban, y)), CA.ve, async () => {
    try { await api('/capnhat/congcu_ai/ve', {goi}); } catch (er) { /* bị chặn: vẽ lại */ }
    await napCongCu(); }, 'rotate-ccw');
}
async function gatCongCu() {
  const c = D.ca; if (!c) return;
  try { await api('/thongso/tunang_congcu_ai/gat', {bat: !(c.bat && !c.tam_dung)}); } catch (er) { if (er.status) bao(er.message + '.', 'loi'); }
  await napCongCu();
}
const mmss = g => { g = Math.max(0, Math.floor(g || 0)); return hai(Math.floor(g / 60)) + ':' + hai(g % 60); };
function tinhTienDo(td, bay) {   // bay: giờ máy chủ (ms). Cùng cách tính với maychu/hethong/tiendo.hien
  const t = s => s ? Date.parse(s) : NaN, moc = td.moc || {}, ct = td.chi_tiet || {}, xong = td.buoc === 'xong';
  const du = TD8.ma.map(b => Math.max(0, +(td.du_kien || {})[b] || 0)), cong = a => a.reduce((x, y) => x + y, 0), tong = cong(du) || 1;
  const vi = xong ? 8 : Math.max(0, TD8.ma.indexOf(td.buoc)), b = td.buoc;
  const troi = xong ? 0 : Math.max(0, (bay - t(moc[b])) / 1000) || 0;
  const cham = !xong && !td.loi && TD8.uoc.includes(b) && du[vi] > 0 && troi > TD8.NGUONG_CHAM * du[vi];
  const phan = xong ? 0 : ct.tong ? Math.min(1, (+ct.da || 0) / ct.tong) : td.loi ? 0 : du[vi] ? Math.min(0.95, troi / du[vi]) : 0.95;
  const pt = xong ? 100 : Math.max(0, Math.min(99, Math.floor(100 * (cong(du.slice(0, vi)) + phan * (du[vi] || 0)) / tong)));
  const con = xong || cham ? null : (1 - phan) * (du[vi] || 0) + cong(du.slice(vi + 1));
  const cuoi = xong ? t(td.xong) : td.loi_luc ? t(td.loi_luc) : bay, daChay = Math.max(0, (cuoi - t(td.bat_dau || moc.o_trong)) / 1000) || 0;
  const so = (x, n) => hai(+x || 0) + '/' + hai(n);
  const thu = TD8.ma.map((m, i) => {   // từng bước: trạng thái và chữ cột phải
    if (xong || i < vi) { const sau = TD8.ma.slice(i + 1).map(x => moc[x]).find(Boolean) || td.xong, dr = td.drive || {};
      if (m === 'drive' && td.drive_tat) return {tt: 'bo', cot: TD8.tat};   // QĐ278 Z21 dòng 5
      if (m === 'drive' && dr.nen) return {tt: 'nen', cot: TD8.sauLen};   // QĐ258, QĐ261 dòng 2: Drive đẩy nền sau khi bản mới lên
      if (m === 'drive' && !moc.drive) return {tt: 'bo', cot: TD8.chuaNoi};   // QĐ255 điểm 3: Drive chưa nối
      if (m === 'drive' && dr.tong && (+dr.da || 0) < dr.tong) return {tt: 'bo', cot: TD8.chuaLenHet};   // "Vẫn cập nhật" khi quá giờ
      return {tt: 'xong', cot: TD8.uoc.includes(m) ? TD8.xong : moc[m] && sau ? mmss((t(sau) - t(moc[m])) / 1000) : ''}; }
    if (i > vi) return {tt: 'cho', cot: TD8.uoc.includes(m) ? TD8.uocTinh : m === 'kiem' ? TD8.sauTaiLai : ''};   // QĐ261 dòng 3
    if (td.loi) return {tt: 'loi', cot: TD8.chuaDuoc};
    if (cham) return {tt: 'cham', cot: TD8.cham};
    return {tt: 'dang', cot: m === 'chup' && ct.tong ? so(ct.da, ct.tong) + TD8.tep : m === 'kiem' && ct.tong ? so(ct.da, ct.tong)
      : TD8.cot[m] || (TD8.uoc.includes(m) ? TD8.uocTinh : '')};
  });
  return {vi, pt, cham, con, daChay, thu, xong};
}
function htmlTienDo(td, o) {   // o: {bay, cu (bản đang chạy), kiem (kiểm sau cập nhật), quaGio, choViec}
  const r = tinhTienDo(td, o.bay), M = TD8.mau, b = td.buoc, ct = td.chi_tiet || {}, ten = TD8.ten[r.vi] || '';
  const tt = r.xong ? 'xong' : td.loi ? 'loi' : r.cham || o.quaGio ? 'cham' : 'dang', mau = M[tt];
  const so = (x, n) => hai(+x || 0) + '/' + hai(n);
  const kiem = o.kiem && o.kiem.chu ? cum(CHU_CN.kiem + o.kiem.chu) : '';   // QĐ255 điểm 5: kiểm chưa đạt thì phần này đỏ + circle-alert
  const dong = r.xong ? '<b>' + TD8.xongBuoc + '</b>' + (!kiem ? '' : o.kiem.dat === false ? ' · <span style="color:' + M.loi + '">'
      + icoMau(ICON['circle-alert'], M.loi, 14).replace('vertical-align:middle', 'vertical-align:middle;margin-right:4px') + kiem + '</span>' : ' · ' + kiem)   // Y41e: khoảng hở bằng lề icon, không thêm dấu cách
    : td.loi ? '<b>' + TD8.dung(r.vi + 1) + '</b> ' + cum(ten + ' ' + TD8.chuaDuoc + (td.loi_ct ? ' (' + td.loi_ct + ')' : ''))
    : o.quaGio ? '<b>' + TD8.buoc(3) + '</b> ' + cum(TD8.quaChu)
    : '<b>' + TD8.buoc(r.vi + 1) + '</b> ' + cum(ten + (b === 'chup' && ct.tong ? ' · ' + so(ct.da, ct.tong) + TD8.tep : b === 'kiem' && ct.tong
      ? ' · ' + so(ct.da, ct.tong) + TD8.diem : '') + (TD8.uoc.includes(b) ? TD8.sauUoc : '') + (r.cham ? TD8.thuongLe : ''));
  const gio = r.xong ? TD8.tong + mmss(r.daChay) : TD8.daChay + mmss(r.daChay)
    + (td.loi || o.quaGio ? '' : r.cham ? TD8.chuaUoc : r.con < 60 ? TD8.conDuoi : TD8.conKhoang(Math.ceil(r.con / 60)));
  const phu = r.xong ? TD8.phuXong : td.loi ? TD8.phuLoi(o.cu || td.tu) : o.quaGio ? TD8.phuQua : o.choViec || (r.cham ? TD8.phuCham : TD8.phuDang);
  const ico = {xong: ['circle-check', M.xong], dang: ['loader', M.dang], cho: ['circle', M.cho], cham: ['clock', M.cham], loi: ['circle-alert', M.loi],
    bo: ['circle-minus', M.cho], nen: ['cloud-upload', M.cho]};
  const hang = r.thu.map((x, i) => { const y = o.quaGio && i === 2 ? {tt: 'cham', cot: TD8.quaGio} : x;
    return '<div class="td8-dong ' + (y.tt === 'xong' || y.tt === 'cho' ? y.tt : y.tt === 'bo' || y.tt === 'nen' ? 'cho' : 'dang') + '">' + icoMau(ICON[ico[y.tt][0]], ico[y.tt][1], 15)
      + '<span class="f1">' + (i + 1) + '. ' + TD8.ten[i] + '</span><span class="td8-m">' + y.cot + '</span></div>'; }).join('');
  const vong = c => '<circle cx="48.0" cy="48.0" r="42.0" fill="none" style="stroke:' + c + '" stroke-width="10"';
  return '<div class="giua" style="width:96px;height:96px"><svg width="96" height="96" viewBox="0 0 96 96">' + vong('var(--xam)') + '/>' + vong(mau)
    + ' stroke-linecap="round" stroke-dasharray="' + (r.pt / 100 * 263.9).toFixed(1) + ' 263.9" transform="rotate(-90 48.0 48.0)"/></svg>'
    + '<b class="td-so" style="color:' + mau + '">' + r.pt + '%</b></div><div class="f1"><div class="t20 b7">'
    + esc(r.xong ? TD8.daLen(td.den) : td.loi ? TD8.chuaLen(td.den) : TD8.dang(td.den)) + '</div>'
    + '<div class="td-buoc" style="color:' + (tt === 'dang' ? M.chu : mau) + '">' + dong + '</div>'
    + '<div class="td" style="height:10px;margin-top:8px"><div class="tdf" style="width:' + r.pt + '%;background:' + mau + '"></div></div>'
    + '<div class="td-gio phu">' + gio + '</div><div class="phu" style="margin-top:4px">' + cum(phu) + '</div>'
    + (td.loi ? '<div class="dong" style="margin-top:10px"><button class="btn btn-chinh nho" data-cnngay>' + icoMau(ICON['refresh-cw'], 'var(--chu-tren-nut)', 16)
      + TD8.thuLai + '</button></div>' : '') + '<div class="td8">' + hang + '</div></div>';
}
function veTienDo(td, o) {   // td = null: thẻ cũ (quay về bản trước, máy chủ chưa có tiến độ)
  const e = $('[data-s="cn:dangcn"]'); if (!e) return;
  if (veTienDo.goc == null) veTienDo.goc = e.innerHTML;
  if (!td) { if (e.dataset.td) { e.innerHTML = veTienDo.goc; delete e.dataset.td; e.classList.remove('vien-do'); } return; }
  e.innerHTML = htmlTienDo(td, o); e.dataset.td = '1'; e.classList.toggle('vien-do', !!td.loi);
}
// </TD8>
function theoKiem() {   // QĐ258, QĐ261: trang đã chạy bản mới; kiểm 06 điểm, đẩy Drive chạy nền → hỏi lại máy chủ, vẽ lại mỗi lượt
  const NHIP_GIAY = 10, PHUT_THEO = 15;   // tối đa 15 phút cho 01 lần mở trang; Drive lỗi vẫn hỏi theo nhịp này để lần đẩy lại thành công tự hiện (CDO U21 G2)
  if (D.theoKiem || (D.theoKiemTu && Date.now() - D.theoKiemTu > PHUT_THEO * 60e3)) return;
  D.theoKiem = true; D.theoKiemTu = D.theoKiemTu || Date.now();
  const hoi = async () => {
    let tiep = true;
    try { const s = await api('/capnhat'), t = s.tien_do, dn = t && t.drive_nen;
      tiep = !!t && !t.loi && !t.treo && (t.buoc !== 'xong' || !!(dn && dn.tong && dn.da < dn.tong));   // G2: Drive lỗi vẫn hỏi
      veCapNhat(s); }
    catch (e) { /* mạng chập chờn: hỏi lại lượt sau */ }
    if (tiep && Date.now() - D.theoKiemTu < PHUT_THEO * 60e3) setTimeout(hoi, NHIP_GIAY * 1000); else D.theoKiem = false;
  };
  setTimeout(hoi, NHIP_GIAY * 1000);
}
function choCapNhat(cu, moi, s0) {   // s0: kết quả /api/capnhat đã có (mở trang giữa lúc đang cập nhật)
  S.cn = 'dangcn'; tieuDangCn(); ve(); veQuayVe(D.capnhat || {});   // N33: khóa quay về
  const PHUT_CHO = 35;   // QĐ255 điểm 1: watchtower chờ tối đa 30 phút (QĐ252) + dư. 0.8.1 GAP-080: `het` ở dòng riêng
  const DU_PHUT = PHUT_CHO - 30;   // phần dư 05 phút của QĐ255, dùng chung cho giới hạn riêng bước 3, 4
  const GIOI_HAN_PHUT = {day: 10, cho_viec: 30};   // giới hạn chờ của máy chủ: đẩy Drive (CHO_DRIVE_GIAY), chờ việc AI (CHO_TOIDA_GIAY)
  let het = Date.now() + PHUT_CHO * 60e3;   // cách cũ: tính từ lúc bấm, khi máy chủ chưa có tiến độ
  const datHet = (t, dang) => {   // Y41d (CDA N6): mốc hết giờ theo bước, không báo hỏng oan lúc chờ việc AI, chờ Drive
    const moc = t.moc || {}, may = x => Date.parse(x) - ((Date.parse(t.luc) - Date.now()) || 0);   // giờ máy chủ → giờ trang
    const h = moc.tai ? may(moc.tai) + PHUT_CHO * 60e3                                             // bước 5–8: 35 phút từ bước 5
      : dang === 'qua_gio' ? Infinity                                                                // chờ bạn chọn ở hộp Drive
      : GIOI_HAN_PHUT[dang] ? may(moc[dang === 'day' ? 'drive' : 'gui']) + (GIOI_HAN_PHUT[dang] + DU_PHUT) * 60e3
      : moc[t.buoc] ? may(moc[t.buoc]) + PHUT_CHO * 60e3   // bước khác (chụp, gửi lệnh): 35 phút từ đầu bước, như cách cũ
      : NaN;
    if (!Number.isNaN(h)) het = h; };   // không tính được thì giữ mốc đang có
  const hien = (s, them) => { const t = s.tien_do; if (!t) return false;
    D.td = {t, lech: (Date.parse(t.luc) - Date.now()) || 0, o: {cu, kiem: s.kiem_hien, ...them}};
    datHet(t, s.dang_sao); veTienDo(t, {...D.td.o, bay: Date.now() + D.td.lech}); return true; };
  if (s0) hien(s0, {});
  const cho = async () => {
    try { const r = await fetch('/suckhoe', {cache: 'no-store'}); if (r.status === 421) { const e = new Error((await r.text()).replace(/<[^>]*>/g, '')); e.s421 = true; throw e; } const k = await r.json();   // QĐ656: 421 = tên không hợp lệ
      // QĐ258 (đổi QĐ253): bản mới chạy là tải lại ngay; kiểm 06 điểm chạy nền, kết quả hiện sau (theoKiem)
      if (k.phienban && k.phienban !== cu) { location.hash = DAU_SAU_CN; location.reload(); return; } else {   // G1: về Cập nhật
        const s = await api('/capnhat');   // lớp 5: bước bản sao đang chạy; lỗi bản sao thì dừng, không gửi lệnh
        if (s.sao_loi && !s.dang_sao) { if (s.tien_do && s.tien_do.loi) { hien(s, {}); return; }   // QĐ253: lỗi bước 1–4 có nút Thử lại
          S.cn = 'hong'; $('#cn-lydo').textContent = 'Lý do: ' + s.sao_loi + '.'; ve(); return; }
        if (!hien(s, {quaGio: s.dang_sao === 'qua_gio', choViec: s.dang_sao === 'cho_viec' ? CHU_CN.sao.cho_viec : null})) {
          const b = CHU_CN.sao[s.dang_sao];
          $('[data-s="cn:dangcn"] .phu').textContent = b ? b + (s.dang_sao === 'gui' || s.dang_sao === 'tai' ? (s.sao_den || moi) : '') : CHU_CN.cho; }
        if (s.dang_sao === 'qua_gio') { D.capnhat = {...D.capnhat, ...s}; if ($('#h-cndrive') ? $('#h-cndrive').hidden : true) moHopDrive('qua_gio'); }
      }
    } catch (e) { if (e.s421) { S.cn = 'hong'; $('#cn-lydo').textContent = e.message; ve(); return; }   // QĐ656: dừng chờ
      if (D.td) veTienDo(D.td.t, {...D.td.o, bay: Date.now() + D.td.lech}); }   // máy chủ đang thay bản: % đi theo giờ
    if (Date.now() < het) setTimeout(cho, 5000);
    else { S.cn = 'hong'; $('#cn-lydo').textContent = 'Lý do: sau ' + hai(PHUT_CHO) + ' phút máy chủ vẫn chạy bản ' + cu
      + '. Phần mềm vẫn chạy bình thường bằng bản này.'; ve(); }   // QĐ255 điểm 1
  };
  setTimeout(cho, 5000);
}
async function chonDrive(van) {   // nút Hủy, Vẫn cập nhật trong hộp bản sao Drive
  const k = D.cnDrive || {}; dongHop();
  if (k.loai === 'qua_gio') { try { await api('/capnhat/tieptuc', {van}); } catch (e) { if (e.status) bao(e.message, 'loi'); return; }
    if (!van) { S.cn = 'coban'; ve(); } return; }
  if (van) await capNhat(k.cheDo || 'ngay', true);
}

// ---- Màn 13 Mô hình AI: thẻ gói Claude, gói ChatGPT, khóa API; bảng mô hình mặc định
// QĐ172, QĐ176, QĐ177 (Z9, Z9b, Z9c; từ điển dòng 60, 61): tên nguồn đứng riêng "Hãng · Công cụ", viết ở 01 chỗ này.
// Chỉ đổi chữ trên giao diện: tên lưu trong bảng nguồn AI giữ nguyên (F04, câu chuông "Gói Claude …" vẫn dùng tên gói).
const NB = '\u00a0';   // dấu "·" nối không ngắt 02 bên
const TEN_NGUON_GOI = {claude: 'Claude' + NB + '·' + NB + 'Code', chatgpt: 'ChatGPT' + NB + '·' + NB + 'Codex'};
const TEN_NGUON_HANG = {anthropic: 'Claude · API', openai: 'OpenAI · API', google: 'Gemini · API', openrouter: 'OpenRouter · API',
  groq: 'Groq · API', deepseek: 'DeepSeek · API', ollama: 'Ollama · Cloud'};
// Y31c S3 (QĐ186): tài khoản 02 trở đi ghi thêm "· Tài khoản N"; tài khoản 01 giữ "Claude · Code"
const tenNguon = n => !n ? '' : n.goi ? TEN_NGUON_GOI[n.goi] + (n.taikhoan > 1 ? NB + '·' + NB + 'Tài' + NB + 'khoản' + NB + n.taikhoan : '')
  : (n.loai === 'khoa_api' && TEN_NGUON_HANG[n.hang] ? TEN_NGUON_HANG[n.hang].replace(' · ', NB + '·' + NB) : n.ten);
const GOI_TEN = TEN_NGUON_GOI;   // tiêu đề thẻ gói
const GOI_NGAN = {claude: 'Gói Claude', chatgpt: 'Gói ChatGPT'};   // chỉ còn lấy tên hãng ("Thêm tài khoản Claude khác")
// N15: tên mô hình đọc được từ mã mô hình (claude-sonnet-4-6 → Claude Sonnet 4.6); chưa có lần gọi nào ghi mô hình
// thì ghi "mô hình mặc định" (gói chạy mô hình mặc định của gói).
const tenMoHinh = ma => { if (!ma) return 'mô hình mặc định'; const p = String(ma).split(/[-_\s]+/);
  const chu = p.filter(x => !/^\d+(\.\d+)*$/.test(x)).map(x => /^gpt$/i.test(x) ? 'GPT' : x.charAt(0).toUpperCase() + x.slice(1));
  const so = p.filter(x => /^\d+(\.\d+)*$/.test(x) && x.length < 6).join('.');
  return chu.join(' ') + (so ? ' ' + so : ''); };
// QĐ178, QĐ179, QĐ181 (Z10b): tên mô hình ngắn, viết hoa, bỏ tên hãng khi chỗ đó đã ghi nguồn ("Claude · Code · Sonnet");
// số bản chỉ thêm khi 01 nguồn có 02 bản cùng tên ("Opus 4.1", "Opus 4"); tên có "/" (hãng trung gian đặt, ví dụ
// "Claude 3.5 Haiku") giữ nguyên thứ tự. 01 hàm `tenMh` dùng chung mọi chỗ ghi tên mô hình.
const chuHoa = x => /^gpt$/i.test(x) ? 'GPT' : x.charAt(0).toUpperCase() + x.slice(1);
const laSo = x => /^\d+(\.\d+)*$/.test(x);
const phanMh = ma => { const p = String(ma).split(/[-_\s]+/).filter(Boolean);
  return {chu: p.filter(x => !laSo(x)).map(chuHoa), so: p.filter(x => laSo(x) && x.length < 6).join('.')}; };
const hangCua = n => (tenNguon(n) || '').split(NB + '·')[0].split(' · ')[0].trim().toLowerCase();
const gocMh = (ma, hang) => { const {chu} = phanMh(ma); return (chu.length > 1 && hang && chu[0].toLowerCase() === hang ? chu.slice(1) : chu).join(' '); };
// 0.7.6 (QĐ187): nhóm theo loại nguồn; tìm được bằng mã nhóm hoặc mã 01 tài khoản trong nhóm
const nhomMh = id => D.dsmh && id ? D.dsmh.nhom.find(g => g.nhom === id || (g.nguon_ids || []).includes(id)) : null;
// Tên hãng khác Claude: giữ nguyên thứ tự và số ("gpt-5-codex" → "GPT-5 Codex", "gpt-4.1" → "GPT-4.1", "o3" → "o3").
const tenHang = s => { const p = String(s).split(/[-_\s]+/).filter(Boolean), gpt = /^gpt$/i.test(p[0]) && p.length > 1;
  const chu = x => laSo(x) || /^o\d/i.test(x) || /^\d/.test(x) ? x : chuHoa(x);
  return [...(gpt ? ['GPT-' + p[1]] : [chu(p[0])]), ...p.slice(gpt ? 2 : 1).map(chu)].join(' '); };
const tenMh = (ma, nguonId, n, ngan) => { if (!ma) return 'mô hình mặc định';   // ngan: N3, không thêm số bản
  if (String(ma).includes('/')) return String(ma).split('/').pop().split(/[-_\s]+/).filter(Boolean).map(chuHoa).join(' ');
  const g = nhomMh(nguonId), hang = hangCua(n || g || timNguon(nguonId));
  if (hang !== 'claude') return tenHang(ma);   // Y31b S2: quy tắc bỏ hãng, bỏ số chỉ áp cho Claude (QĐ179, QĐ181)
  const goc = gocMh(ma, hang), {so} = phanMh(ma);
  const trung = !ngan && g && g.mohinh.some(m => m.ma !== ma && gocMh(m.ma, hang) === goc);
  return goc + (trung && so ? ' ' + so : ''); };
const moHinhDong = (ma, n) => tenMh(ma, n && (n.id || n.nguon_id), n);
const dongNguon = n => tenNguon(n) + ' · ' + moHinhDong(n.mohinh_gannhat, n);
// Dòng dưới câu trả lời màn 08 (Z10a): "Claude · Code · Sonnet 4.5" theo mã nguồn; không tìm được nguồn thì giữ chữ máy chủ trả
const timNguon = id => id && D.md ? D.md.nguon.find(n => n.id === id) : null;
// Y31c S4 (QĐ186): mô hình công cụ báo về; không có thì mô hình đã gửi; không có nữa thì "Mặc định" (như nút), không lấy mô hình cũ
const mhThucDung = x => x.mohinh_bao || x.mohinh || null;
// QĐ189 (Z11): dòng nguồn ghi "Hãng · Công cụ · Mô hình", không ghi tài khoản; tài khoản thực chạy chỉ hiện khi rê chuột
// Z11b (QĐ189): cảnh báo khi thêm tài khoản thứ 02 cho cùng 01 gói; chữ IGM360 tự viết
const canhTk = ten => '<div class="canh-tk">' + icoMau(ICON['circle-alert'], 'var(--xem)', 14) + '<span>Lưu ý: dùng nhiều tài khoản ' + ten
  + ' trên cùng phần mềm, hãng có thể khóa tài&nbsp;khoản.</span></div>';
const tenLoai = n => n && n.goi ? TEN_NGUON_GOI[n.goi] : tenNguon(n);
const nhanTraLoi = x => { const n = timNguon(x.nguon_id), mh = mhThucDung(x);
  return n ? tenLoai(n) + ' · ' + (mh ? tenMh(mh, n.id, n, true) : 'Mặc định') : (x.nguon || 'Trợ\u00a0lý\u00a0AI'); };   // N3: tên ngắn; T10-10b (CDO SOAT-T1010b (2), QĐ772): nhãn dự phòng không ngắt giữa cụm
// SUA-C907-NHAN (Quychuan dòng 121; QĐ772 ảnh 450): nhãn bọc .tt-nhan; tên mô hình / "Mặc định" (sau " · " cuối) bọc .tt-mh không ngắt – giữ cụm,
// không ngắt sau gạch nối; "·" đi theo cụm trước (cum). Chữ nhãn không đổi (nhanTraLoi, QĐ178)
const nhanHtmlTu = (t, co) => { const i = co ? t.lastIndexOf(' · ') : -1;
  return '<span class="tt-nhan">' + (i < 0 ? cum(t) : cum(t.slice(0, i + 3)) + '<span class="tt-mh">' + esc(t.slice(i + 3)) + '</span>') + '</span>'; };
const nhanHtml = x => nhanHtmlTu(nhanTraLoi(x), !!timNguon(x.nguon_id));
// QĐ772: điện thoại, tin đang hiện hàng nút (.mo) – nhãn không vừa ô (tràn ngang hoặc cao hơn 44 px) → .rieng: hàng riêng dưới hàng nút, canh
// phải, đủ chữ; vừa ô thì giữ chỗ cũ cạnh nút cảm xúc. Gọi khi chạm tin và khi đổi khổ
function nhanVua(tn) {
  const sp = tn && tn.querySelector('.tn-meta > .tt-nhan'); if (!sp) return;
  sp.classList.remove('rieng');
  const app = document.querySelector('#app'); if (!app || !app.classList.contains('mb') || !tn.classList.contains('mo')) return;
  if (sp.scrollWidth > sp.clientWidth + 0.5 || sp.getBoundingClientRect().height > 44.5) sp.classList.add('rieng');
}
const tieuTraLoi = x => { const p = [], mh = mhThucDung(x), dp = x.du_phong;
  if (mh) p.push('Bản cụ thể: ' + mh);
  if (x.chay_tk) p.push('chạy bằng tài khoản ' + x.chay_tk + (dp && dp.tk ? ' (dự phòng, ' + (dp.rieng ? chuHetMh(dp, timNguon(x.nguon_id), dp.tk)
    : 'tài khoản ' + dp.tk + ' đang tạm nghỉ' + (dp.den ? ' đến ' + denLuc(dp.den) : '')) + ')' : ''));   // Y36f N8
  return p.join(' · '); };
const logoGoi = g => g === 'claude'
  ? '<span class="logo-o" data-hang="Claude" title="Claude" style="width:40px;height:40px">' + ICON.logo_claude + '</span>'
  : '<span class="logo-o" data-hang="ChatGPT" title="ChatGPT" style="width:40px;height:40px">' + ICON.logo_chatgpt + '</span>';   // QĐ92: logo gốc OpenAI – Sáng đen, Tối trắng bằng CSS (QĐ688, PD29)
const usd = v => Number(v || 0).toFixed(2).replace('.', ',') + '&nbsp;USD';
// Tiền đủ 02 cột (QĐ50, QĐ122): USD kèm đồng Việt tham khảo; chưa có tỷ giá (trước ngày 18) thì ghi rõ.
const vnd = (v, tg) => tg ? '≈&nbsp;' + String(Math.round(Number(v || 0) * Number(tg) / 1000) * 1000).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + '&nbsp;đ tham&nbsp;khảo' : 'chưa có tỷ&nbsp;giá';   // 0.12.6 H11: số tiền không đệm 0 ("≈ 0 đ", không "00 đ")
// N09: dòng dưới "Tài khoản 1": lúc đăng nhập gói (F04); chưa có dòng nào là đăng nhập lúc cài máy.
const dnLuc = x => !x.dangnhap_luc ? 'Đăng nhập lúc cài&nbsp;máy'
  : Date.now() - Date.parse(x.dangnhap_luc) < 10 * 60e3 ? 'Vừa đăng nhập' : 'Đăng nhập lúc&nbsp;' + esc(luc(x.dangnhap_luc));
const pct = v => v == null ? null : Math.max(0, Math.min(100, Number(v)));
// Z12: thanh giữ số cũ khi vẽ lại rồi trượt tới số mới (0,4 giây), không nháy
D.hmCu = {};
function thanhHm(ten, v, k) { const p = pct(v), cu = k && k in D.hmCu ? D.hmCu[k] : (p ?? 0); if (k) D.hmCu[k] = p ?? 0;
  return '<div class="hm"><span class="t12 phu nw">' + ten + '</span><div class="td" style="height:8px"><div class="tdf" data-w="' + (p ?? 0) + '" style="width:'
  + cu + '%;background:' + (p >= 90 ? 'var(--h-canh)' : 'var(--h-chinh)') + '"></div></div><b class="t12 so">' + (p == null ? 'chưa&nbsp;đo' : Math.round(p) + '%') + '</b></div>'; }
// Y36b, Y36c N4: "Opus của tài khoản 1 hết hạn mức đến 20:45" (khác ngày: "đến 20:45 ngày 26/11"); dùng chung màn 13 và khung chat
const denLuc = iso => !iso ? '' : gio(iso) + (hien(iso).slice(0, 10) !== homNay() ? ' ngày ' + hien(iso).slice(8, 10) + '/' + hien(iso).slice(5, 7) : '');
const tenHet = (m, n) => m.ma ? tenMh(m.ma, n && n.id, n, true) : m.ten_khung || (m.bao ? tenMh(m.bao, n && n.id, n, true) : '');
const chuHetMh = (m, n, tk) => chuHoa(tenHet(m, n) || 'mô hình mặc định') + ' của tài khoản ' + tk + ' hết hạn mức' + (m.den ? ' đến ' + denLuc(m.den) : '');
// N5: cả tài khoản đang tạm nghỉ thì ghi lý do tài khoản (như dòng vàng P3b); chỉ 01 mô hình hết riêng thì ghi tên mô hình
const tieuHetMh = (n, tk) => n.tk_nghi_den ? ' title="' + esc('Tài khoản ' + tk + ' đang tạm nghỉ đến ' + denLuc(n.tk_nghi_den)) + '"'
  : !(n.het_mh || []).length ? '' : ' title="' + esc(n.het_mh.map(m => chuHetMh(m, n, tk)).join('; ')) + '"';
// 0.7.8 (QĐ198, QĐ200): mã dài hạn gói Claude. Tên chỉ ở 01 chỗ (CPO trình anh chốt tên); không bao giờ hiện mã,
// chỉ 04 ký tự cuối. Màu Cảnh báo trong 14 ngày cuối do máy chủ tính lúc hỏi (`vang`), không lưu.
const CHU_MDH = 'Mã dài hạn';   // QĐ208: tên đã chốt (từ điển dòng 74)
D.mdh = {};   // {tk: {url, loi, ct}}: hộp "Đang kết nối" đang mở của tài khoản tk (Z13 trạng thái 2)
// Dòng mã trong ô tài khoản (Z13 trạng thái 3, 4, 5): nhãn mã chiếm hết bề ngang, nút xếp hàng riêng (N11);
// 14 ngày cuối màu Cảnh báo (N12, QĐ200); hết hạn: nhãn đỏ, câu "ngừng chạy" (N13)
// QĐ214, QĐ216, QĐ217: 23 câu chữ anh đã duyệt (bảng Z15 dòng 1–15, Z15b dòng 16–23), viết ở 01 chỗ này
const CHU_Z15 = {
  iRe: 'Mã dài hạn là gì?', iTieu: 'Mã dài hạn',                                                                   // 01, 02
  iDong: [['brain-circuit', 'Đăng nhập kiểu cũ có thể hết phiên giữa chừng: bot và việc nền dừng theo. Mã dài hạn giữ kết nối ổn định.'],   // 03
    ['calendar', 'Mỗi mã dùng 365 ngày. Mã mới chỉ cấp khi {gọi} đăng nhập trang claude.ai.'],                              // 04
    ['bell', 'Trước hạn 07 ngày, chuông nhắc mỗi ngày; {gọi} bấm "Lấy mã mới" là xong.'],                                   // 05
    ['log-in', 'Cách 1 (nên dùng): bấm "Kết nối Claude", máy chủ tự chạy lệnh; {gọi} chỉ đăng nhập claude.ai và dán mã xác nhận.'],   // 06
    ['key-round', 'Cách 2: khi máy chủ không tự lấy được, chạy lệnh claude setup-token ở máy khác rồi bấm "Dán mã".'],      // 07
    ['wallet', 'Mã vẫn tính vào gói Claude của {gọi}: việc chạy nền tính như khi đăng nhập gói.']],                        // 08
  iNhac: 'Mã dài hạn chỉ dán vào ô "Dán mã". Không chụp ảnh, không gửi qua tin nhắn.', iNut: 'Đã hiểu',                 // 09, 10
  danLenh: 'Tạo mã ở máy có Claude Code, chạy lệnh:', lenh: 'claude setup-token', chep: 'Chép', daChep: 'Đã chép.',      // 11
  thuHoi: 'Thu hồi mã cũ ở trang ', thuHoiTrang: 'claude.ai/settings/claude-code',                                      // 12
  b2: 'Trang hiện 01 mã xác nhận. Chép mã đó, dán vào ô dưới.',                                                         // 13
  get b2Phu() { return (typeof xh === 'function' ? xh : String)('Máy chủ tự đổi thành mã dài hạn, cất ở Két khóa; {gọi} không cần chép mã dài hạn.'); }, b2O: 'Mã xác nhận',         // 14, 15
  kiemDat: 'Kiểm mã · đạt ', kiemLoi: 'Kiểm mã · chưa được ', kiemLoiRe: 'Claude chưa nhận mã này. Bấm Lấy mã mới hoặc Dán mã lại.',   // 16, 17
  chuaKiem: 'Chưa kiểm được trùng tài khoản',                                                                           // 18
  chuaKiemRe: 'Phần mềm chưa có tên, gói của tài khoản này nên chưa so được với tài khoản khác. Mã vẫn dùng bình thường.',
  hdTieu: 'Làm 01 lần để hiện tên, gói', hdNut: 'Lấy tên, gói',                                                         // 19
  hdChu: 'Bấm "Lấy tên, gói", đăng nhập đúng tài khoản Claude này; phần mềm tự ghi tên, gói và giữ nguyên mã dài hạn.',
  layMoi: 'Lấy mã mới · tài khoản ', dungTk: 'Đăng nhập đúng tài khoản ',                                               // 20, 21
  get danTrong() { return (typeof xh === 'function' ? xh : String)('{Gọi} dán mã dài hạn vào ô'); }, chuaTron: n => 'Mã vừa dán có ' + n + ' ký tự, chưa trọn. Chép lại cả mã rồi dán lại.',   // 23 (22 ở máy chủ)
  // Y38c CPO-1: CHỮ MỚI, CHƯA DUYỆT (CPO trình anh) — chuỗi dán vào không có sk-ant-oat01-
  // Y38d: CHỮ MỚI CHỜ ANH DUYỆT (CPO trình): N30 khóa API, sai tiền tố (CDO đề xuất); N34 trình duyệt chặn chép; N37 gọi thử hết hạn mức
  khoaApi: 'Đây là khóa API, không phải mã dài hạn. Khóa API thêm ở thẻ Khóa API.',
  saiTienTo: 'Đây không phải mã dài hạn (mã bắt đầu bằng sk-ant-oat01-).',   // QĐ219 A2
  get chepLoi() { return (typeof xh === 'function' ? xh : String)('Trình duyệt chặn chép. {Gọi} bôi đen lệnh rồi chép tay.'); },   // QĐ219 A14
  kiemHanMucRe: 'Mã đã lưu; lần gọi thử gặp hết hạn mức của gói nên chưa kiểm được mã.'};
// Y38f L3 (Z17): A8 "Lấy tên, gói" đăng nhập nhầm, mã giữ nguyên: ô báo lỗi chữ đỏ + nút làm lại "Lấy tên, gói"
const coBaoLayLai = (g, tk) => !!(D.trung[g] && (D.trungTk || {})[g] === tk && (D.trungChu || {})[g]);   // Y38f L3, Y38h L4
const baoLayLai = (chu, tk) => '<div class="bao-lai t13"><div class="loi-o">' + ICON['circle-alert'] + '<span>'
  + cum(cau(chu)).split(CHU_Z15.hdNut).join('<b>' + nbsp(CHU_Z15.hdNut) + '</b>') + '</span></div>'
  + '<button class="btn btn-phu nho" data-dn-goi="claude" data-dn-tk="' + tk + '">' + icoMau(ICON['log-in'], 'var(--chu)', 16) + nbsp(CHU_Z15.hdNut) + '</button></div>';
const giuTienTo = h => String(h).split('sk-ant-oat01-').join('<span class="nw">sk-ant-oat01-</span>');   // Y38d N42
// N28 (a): làm sạch mã dán vào như máy chủ (bỏ khoảng trắng, xuống dòng, ký tự ẩn; nhận dạng TÊN=mã, dấu nháy)
function lamSachMa(s) { let m = String(s || '').replace(/[\s\u200b\u200c\u200d\u2060\ufeff]+/g, '');
  const i = m.indexOf('sk-ant-oat01-'); if (i > 0) m = m.slice(i);   // Y38c R9: chữ đứng trước mã bỏ đi
  return m.replace(/^['"`]+|['"`]+$/g, ''); }
const nutMdGt = () => '<button class="nut-i" data-md-gt title="' + CHU_Z15.iRe + '">' + icoMau(ICON['info'], 'var(--phu)', 14) + '</button>';   // 01
const gioKiem = iso => hien(iso).slice(0, 10) === homNay() ? gio(iso) : hien(iso).slice(8, 10) + '/' + hien(iso).slice(5, 7) + ' ' + gio(iso);   // hôm khác ghi ngày
function theMd(x, go) {
  const md = x.ma_daihan, tk = x.taikhoan, canh = md && (md.het || md.vang), k = x.kiem_md;
  let h = '';
  if (md) h += '<div class="md-chip' + (canh ? ' canh' : '') + '">' + icoMau(ICON['key-round'], canh ? 'var(--canh)' : 'var(--dat)', 13)
    + (md.het ? CHU_MDH + ' hết hạn ' + esc(ngay(md.han)) : CHU_MDH + ' ••••' + esc(md.kytu_cuoi || '')) + '</div>' + nutMdGt()
    + (md.het ? '<div class="md-han canh">tài khoản ' + tk + ' ngừng&nbsp;chạy</div>'
      : '<div class="md-han' + (canh ? ' canh' : '') + '">hết hạn ' + esc(ngay(md.han)) + '</div><div class="md-han' + (canh ? ' canh' : '') + '">còn ' + hai(md.con_ngay) + '&nbsp;ngày</div>');
  else if (x.da_noi) h += '<div class="md-chip xem">Đăng nhập kiểu&nbsp;cũ</div>' + nutMdGt() + '<div class="md-han xem">có thể hết phiên giữa&nbsp;chừng</div>';
  if (md && k) h += k.dat ? '<div class="md-han dat-chu dong-i">' + icoMau(ICON['circle-check'], 'var(--dat)', 13) + nbsp(CHU_Z15.kiemDat + gioKiem(k.luc)) + '</div>'   // 16
    : '<div class="md-han canh dong-i" title="' + (k.het_hanmuc ? CHU_Z15.kiemHanMucRe : CHU_Z15.kiemLoiRe) + '">' + icoMau(ICON['circle-alert'], 'var(--canh)', 13) + nbsp(CHU_Z15.kiemLoi + gioKiem(k.luc)) + '</div>';   // 17
  const chuaKiem = md && !md.het && x.chua_kiem_trung;   // QĐ216 N6
  if (chuaKiem) h += '<div class="md-han xem" title="' + CHU_Z15.chuaKiemRe + '">' + nbsp(CHU_Z15.chuaKiem) + '</div>';   // 18
  h += '<div class="md-nut">';
  if (md) h += '<button class="btn-chu" data-md-lay="' + tk + '">' + ICON['refresh-cw'] + 'Lấy mã&nbsp;mới</button><button class="btn-chu" data-md-dan="' + tk + '">' + ICON['key-round'] + 'Dán mã</button>';
  else if (x.da_noi) h += '<button class="btn btn-phu nho" data-md-lay="' + tk + '">' + ICON['key-round'] + 'Chuyển sang ' + CHU_MDH.toLowerCase().replace(/ /g, '&nbsp;') + '</button>';
  h += go + '</div>';
  if (chuaKiem && !coBaoLayLai('claude', tk)) h += '<div class="md-hd"><div class="b6 t13">' + CHU_Z15.hdTieu + '</div><div class="t13">' + cum(CHU_Z15.hdChu) + '</div>'   // 19
    + '<button class="btn btn-phu nho" data-dn-goi="claude" data-dn-tk="' + tk + '">' + ICON['user-check'] + nbsp(CHU_Z15.hdNut) + '</button></div>';
  return h;
}
function moMdGt() {   // hộp (i) "Mã dài hạn" (QĐ214, Z15 dòng 02–10)
  if (!$('#h-mdgt')) $('#h-them').insertAdjacentHTML('afterend', '<div class="lop" id="h-mdgt" hidden><div class="hop" style="max-width:500px"><div class="hop-dau">'
    + ICON['key-round'] + '<b class="f1 t16">' + CHU_Z15.iTieu + '</b><button class="nut-ico" data-dong>' + icoMau(ICON.x, 'var(--phu)', 20) + '</button></div><div class="hop-than">'
    + CHU_Z15.iDong.map(([i, c]) => '<div class="dong t13 md-gt">' + icoMau(ICON[i], 'var(--xanh-chu)', 16) + '<span>'
      + cum((typeof xh === 'function' ? xh : String)(c)).replace(CHU_Z15.lenh, '<span class="nw">' + CHU_Z15.lenh + '</span>') + '</span></div>').join('')   // lệnh không ngắt dòng
    + '<div class="bao-vang t13">' + ICON['circle-alert'] + '<span>' + cum(CHU_Z15.iNhac) + '</span></div></div>'
    + '<div class="hop-chan"><button class="btn btn-chinh" data-dong>' + CHU_Z15.iNut + '</button></div></div></div>');
  mo('h-mdgt'); }
// Z13 trạng thái 4c: ô báo viền đỏ dưới ô tài khoản có mã hết hạn
const theMdHet = (x, ds) => { const con = (ds || []).find(y => y.taikhoan !== x.taikhoan && y.da_noi && !(y.ma_daihan && y.ma_daihan.het));
  return '<div class="md-het"><div class="dong t13 b6">' + icoMau(ICON['clock'], 'var(--canh)', 16) + '<span>' + CHU_MDH + ' tài khoản ' + x.taikhoan + ' hết hạn '
  + esc(ngay(x.ma_daihan.han)) + '</span></div><div class="t12 phu">' + (con ? 'Tài&nbsp;khoản&nbsp;' + x.taikhoan + ' ngừng chạy; phần mềm dùng tài&nbsp;khoản&nbsp;' + con.taikhoan
    + ' rồi tới nguồn kế&nbsp;tiếp.' : 'Claude ngừng chạy; phần mềm dùng nguồn kế&nbsp;tiếp.') + '</div>'
  + '<button class="btn btn-chinh nho" data-md-lay="' + x.taikhoan + '">' + ICON['refresh-cw'] + 'Lấy mã&nbsp;mới</button></div>'; };
// Z13 trạng thái 2: hộp "Đang kết nối" (N15, N16); câu lỗi chỉ tiếng Việt, câu gốc của Claude ở rê chuột (N17)
const tkClaude = tk => ((D.md && D.md.goi.claude) || []).find(x => x.taikhoan === tk) || {};
const tenTkClaude = tk => tkClaude(tk).ten_hien;
const theMdKetNoi = (tk, k) => '<div class="md-hop"><div class="b6 t13">' + (tkClaude(tk).ma_daihan ? nbsp(CHU_Z15.layMoi + tk)   // 20
  : 'Kết nối tài khoản ' + tk + ' bằng ' + CHU_MDH.toLowerCase()) + '</div>'
  + (typeof xh === 'function' ? xh : String)('<div class="t12 phu">Dùng 365&nbsp;ngày, không tự hết phiên giữa&nbsp;chừng; vẫn tính vào gói Claude của&nbsp;{gọi}.</div>')
  + (tenTkClaude(tk) ? '<div class="t12 xem-chu">' + CHU_Z15.dungTk + '<b>' + esc(tenTkClaude(tk)) + '</b></div>' : '')   // 21 (QĐ216 N7)
  + (typeof xh === 'function' ? xh : String)('<div class="buoc-dn"><span class="so-b">1</span><span class="f1">Mở trang claude.ai, đăng nhập tài&nbsp;khoản&nbsp;Claude của {gọi} để tạo ') + CHU_MDH.toLowerCase() + '.</span></div>'
  + '<div class="dong lk"><span class="t12 phu f1 cat">' + esc((k.url || '').replace(/^https?:\/\//, '')) + '</span><a class="btn btn-phu nho" href="' + esc(k.url || '') + '" target="_blank" rel="noopener noreferrer">' + ICON['external-link'] + 'Mở trang</a></div>'
  + '<div class="buoc-dn"><span class="so-b">2</span><span class="f1">' + cum(CHU_Z15.b2) + '<span class="t12 phu khoi">' + cum(CHU_Z15.b2Phu) + '</span></span></div>'   // 13, 14
  + '<div class="dong"><div class="o-nhap f1' + (k.loi ? ' loi' : '') + '">' + ICON.hash + '<input id="md-ma-web" placeholder="' + CHU_Z15.b2O + '" autocomplete="off"></div><button class="btn btn-chinh" data-md-gui="' + tk + '">Xác nhận mã</button></div>'
  + (k.loi ? '<div class="loi-o"' + (k.ct ? ' title="' + esc(k.ct) + '"' : '') + '>' + ICON['circle-alert'] + '<span>' + cum(cau(k.loi)) + '</span></div>' : '')
  + '<div class="dong"><button class="btn-chu" data-md-lay="' + tk + '">' + ICON['refresh-cw'] + 'Lấy link mới</button><button class="btn-chu" data-md-huy="' + tk + '">Hủy</button></div></div>';
// Z13 trạng thái 6: hộp "Dán mã" riêng (N15); máy không lấy mã tự động được thì báo màu Thông tin (N18)
D.mdDan = null;   // {tk, loi, tin}
function moMdDan(tk, tin) {
  if (!$('#h-mdh')) $('#h-them').insertAdjacentHTML('afterend', '<div class="lop" id="h-mdh" hidden><div class="hop"><div class="hop-dau">' + ICON['key-round']
    + '<b class="f1 t16" id="mdh-tieu"></b><button class="nut-ico" data-dong>' + icoMau(ICON.x, 'var(--phu)', 20) + '</button></div><div class="hop-than" id="mdh-than"></div>'
    + '<div class="hop-chan"><button class="btn btn-phu" data-dong>Hủy</button><button class="btn btn-chinh" id="mdh-luu" data-md-luu="1">Lưu mã</button></div></div></div>');
  D.mdDan = {tk, loi: '', tin: tin || ''}; veMdDan(); mo('h-mdh'); const o = $('#md-ma-dan'); if (o) o.focus(); }
function veMdDan() { const k = D.mdDan; if (!k) return;
  $('#mdh-tieu').textContent = nbsp('Dán ' + CHU_MDH.toLowerCase()) + ' · ' + nbsp('Claude tài khoản ' + k.tk);   // N25
  $('#mdh-luu').dataset.mdLuu = k.tk;   // N27: nút Lưu mã mang đúng tài khoản đang dán
  $('#mdh-than').innerHTML = (k.tin ? '<div class="bao-xanh t13">' + ICON['info'] + '<span>' + cum(cau(k.tin)) + '</span></div>' : '')
    + (typeof xh === 'function' ? xh : String)('<div class="t13 phu">Dùng khi {gọi} đã tạo ') + CHU_MDH.toLowerCase() + ' ở máy khác. Mã bắt đầu bằng <b class="nw">sk-ant-oat01-</b>, dùng 365&nbsp;ngày.</div>'
    + '<div class="b6 t13">' + CHU_MDH + '</div><div class="o-nhap' + (k.loi ? ' loi' : '') + '">' + ICON['key-round'] + '<input id="md-ma-dan" type="password" placeholder="sk-ant-oat01-…" autocomplete="off"></div>'
    + (k.loi ? '<div class="loi-o">' + ICON['circle-alert'] + '<span>' + giuTienTo(cum(cau(k.loi))) + '</span></div>' : '')
    + '<div class="t13">' + CHU_Z15.danLenh + '</div><div class="dong ma-lenh"><code class="f1">' + CHU_Z15.lenh + '</code>'   // 11
    + '<button class="btn btn-phu nho" data-md-chep>' + ICON.copy + CHU_Z15.chep + '</button></div>'
    + '<div class="t12 phu">' + CHU_Z15.thuHoi + '<a class="nw" href="https://' + CHU_Z15.thuHoiTrang + '" target="_blank" rel="noopener noreferrer">' + CHU_Z15.thuHoiTrang + '</a></div>'   // 12
    + '<div class="t12 phu">Phần mềm cất mã đã mã hóa ở Két&nbsp;khóa, trên màn chỉ hiện 04 ký tự&nbsp;cuối.</div>'; }
async function mdLay(tk) {   // 0.7.8: máy chủ chạy lệnh lấy mã của Claude; "Lấy link mới" chạy lại từ đầu
  try { const kq = await api('/mohinh/goi/claude/madaihan/batdau', {taikhoan: tk});
    if (kq.han) { await mdXong(tk, kq); return; }
    if (kq.khong_ho_tro) { D.mdh[tk] = null; veMoHinh(); moMdDan(tk, kq.loi); return; }
    D.mdh[tk] = {url: kq.url, loi: '', ct: ''}; veMoHinh(); const o = $('#md-ma-web'); if (o) o.focus(); }
  catch (e) { if (D.mdh[tk]) { D.mdh[tk] = {...D.mdh[tk], loi: e.message, ct: (e.ct || {}).chi_tiet || ''}; veMoHinh(); } else bao(cau(e.message), 'loi'); }
}
async function mdXong(tk, kq) { D.mdh[tk] = null;
  if (kq.lay_lai && kq.trung_voi) { D.trung.claude = kq.trung_voi; D.trungTk = {...(D.trungTk || {}), claude: tk};   // QĐ223: ô A8
    D.trungChu = {...(D.trungChu || {}), claude: kq.trung_chu}; }
  if (kq.giu_ma_cu) { bao(CHU_Z15.kiemLoiRe, 'loi'); await napMoHinh(); return; }   // Y38d N29: giữ mã cũ
  bao(kq.goi_thu ? 'Đã lưu ' + CHU_MDH.toLowerCase() + ' cho tài khoản ' + tk + ', hết hạn ' + ngay(kq.han) + '.'
    : kq.het_hanmuc ? CHU_Z15.kiemHanMucRe   // QĐ222 (N43): hết hạn mức → câu A15, không hiện lời gốc của Claude
    : 'Đã lưu ' + CHU_MDH.toLowerCase() + ' nhưng gọi thử chưa được: ' + (kq.loi_goi_thu || 'chưa rõ lý do') + '.', 'xong');
  await napMoHinh(); }
function theGoi(g, ds, nguon, uu) {
  const dn = D.dn[g] || {}, ten = GOI_NGAN[g].replace('Gói ', '');
  const tt = (typeof TTD_VE === 'object' && TTD_VE && TTD_VE[g]) || null;   // 0.11.0 PD94: tay nắm, nhãn "Ưu tiên n", nút lên / xuống (khối THUTU)
  const coDong = x => nguon.some(y => y.ma === x.ma && y.trangthai === 'dung'), maDung = vcMaDung(nguon);   // SUA-M13-UT: nhãn "Đang dùng" (C-a)
  // QĐ164 (Z6-TK): mới cài hoặc đã gỡ hết thì thẻ hiện 01 dòng "Chưa có tài khoản" (N10)
  const rong = !ds.length || (ds.length === 1 && !ds[0].da_noi && !ds[0].khong_ro && !coDong(ds[0]));
  let h = '<div class="the o-goi"><div class="dong">' + (tt ? tt.nam : '') + logoGoi(g) + '<div class="f1"><div class="t16 b7">' + esc(GOI_TEN[g]) + '</div><div class="t12 phu">Phí cố định tháng'
    + (uu && !tt ? ' · <span class="nw">ưu&nbsp;tiên&nbsp;' + uu + '</span>' : '') + '</div></div>' + (tt ? tt.uu : '') + '</div>' + '<div class="than-goi">';   // 0.10.1 PD21: lưới con – 03 con
  const mdMo = g === 'claude' ? Object.keys(D.mdh).filter(k => D.mdh[k]).map(Number) : [];   // hộp Đang kết nối đang mở
  if (rong && !dn.url && !mdMo.length) h += '<div class="tk-dong"><span class="anh-dd mini xam">1</span><div class="f1"><b>Chưa có tài&nbsp;khoản</b><div class="t12 phu">'
    + (g === 'claude' ? 'Kết nối bằng ' + CHU_MDH.toLowerCase() + ' 365&nbsp;ngày để dùng làm nguồn ưu&nbsp;tiên&nbsp;' + uu : 'Kết nối bằng tài khoản gói ChatGPT để dùng làm nguồn dự&nbsp;phòng') + '</div></div>'
    + '<span class="nhan n-xem"><i></i>Chưa kết nối</span>' + '</div>';   // N21
  else ds.forEach(x => { const n = nguon.find(y => y.ma === x.ma) || {};
    if (g === 'claude' && mdMo.includes(x.taikhoan) && !x.da_noi && !x.ma_daihan) return;   // hộp Đang kết nối thay ô (Z13)
    const go = (x.da_noi || coDong(x) || x.ma_daihan) && !(dn.url && dn.tk === x.taikhoan);
    if (x.da_noi) { h += vcTk(g, x, n, tt, maDung); return; }   // SUA-M13-UT (QĐ770 C3): tài khoản đã kết nối = 01 khung; chưa kết nối giữ .tk-dong
    const nutGo = go ? '<button class="btn-chu go-tk" data-go-goi="' + g + '" data-go-tk="' + x.taikhoan + '">' + ICON['user-minus'] + 'Gỡ tài&nbsp;khoản</button>' : '';
    const mdHet = g === 'claude' && x.ma_daihan && x.ma_daihan.het, cl = g === 'claude';
    h += '<div class="tk-dong"' + tieuHetMh(n, x.taikhoan) + '>' + ((tt && tt.trai[x.taikhoan]) || '') + '<span class="anh-dd mini' + (x.da_noi || mdHet ? '' : ' xam') + '">' + x.taikhoan + '</span><div class="f1"><b>' + tenTk(x) + '</b>'
      + (x.da_noi && x.mota_goi ? '<div class="t12 phu">' + esc(x.mota_goi) + '</div>' : '')
      + (cl && x.ma_daihan ? '' : '<div class="t12 phu">' + (x.da_noi ? dnLuc(x) : x.khong_ro ? 'Chưa kiểm được trạng thái' : 'Chưa kết nối') + '</div>')
      + (x.hang_khoa ? '<div>' + hkPhu(x.hang_khoa) + '</div>' + (laChuTk() ? '<div class="vc-nut">' + hkNut(x.ma) + '</div>' : '') : '')   // 0.12.0 T120-03
      + (cl ? '' : nutGo) + '</div>'
      + (x.hang_khoa ? hkNhan() : mdHet ? '<span class="nhan n-canh"><i></i>Mã hết hạn</span>' : (tt && tt.nhan[x.taikhoan]) || (x.da_noi ? '<span class="nhan n-dat"><i></i>Đã kết nối</span>'
        : '<span class="nhan n-xem"><i></i>Chưa kết nối</span>')) + ((tt && tt.phai[x.taikhoan]) || '') + '</div>'   // R24: nhãn vàng khi nguồn không chạy (khối THUTU)
      + (cl ? '<div class="md-khoi">' + theMd(x, nutGo) + '</div>' : '')   // 0.7.8 (Z13, N11b): hàng riêng rộng hết thẻ; "Gỡ tài khoản" xóa cả mã
      + (cl && coBaoLayLai(g, x.taikhoan) ? baoLayLai(D.trungChu[g], x.taikhoan) : '');   // Y38f L3: A8
    if (x.da_noi) h += '<div class="cot-doc g8">' + thanhHm('Cửa sổ 05 giờ', n.tyle_5gio, n.ma + '|5') + thanhHm('Tuần này', n.tyle_tuan, n.ma + '|t')
      + (n.da_datlai_luc   // Z12 (3): qua giờ đặt lại
        ? '<div class="t12 phu" title="Qua giờ đặt lại: khung 05 giờ mới bắt đầu, số dùng về 0%">Đã đặt lại lúc ' + esc(gio(n.da_datlai_luc)) + '&nbsp;· số mới có sau lượt gọi AI kế&nbsp;tiếp</div>'
        : '<div class="t12 phu" title="Số đo sau mỗi lượt gọi AI; màn này tự làm mới 01 phút/lần">' + (n.do_luc ? 'Đo lúc ' + esc(luc(n.do_luc))
          + (n.datlai_5gio_luc ? '&nbsp;· đặt lại 05&nbsp;giờ lúc ' + esc(gio(n.datlai_5gio_luc)) : '') : 'Chưa đo: số hiện sau lần gọi AI đầu tiên') + '</div>') + '</div>'; });
  if (g === 'claude') { ds.filter(x => x.ma_daihan && x.ma_daihan.het).forEach(x => { h += theMdHet(x, ds); });   // N13, N23
    mdMo.forEach(tk => { h += theMdKetNoi(tk, D.mdh[tk]); }); }
  // QĐ164 ý 1 (Z6-TK): đăng nhập trùng thì không tạo ô, dải xanh dưới ô đang có; số là số của ô đang giữ tài khoản đó
  if (D.trung[g] && !((D.trungTk || {})[g] && ds.some(x => x.taikhoan === D.trungTk[g]))) h += '<div class="bao-xanh t13">' + ICON['user-round'] + '<span>' + ((D.trungChu || {})[g] ? giuTienTo(cum(cau(D.trungChu[g])))   // Y38d N41: câu 22
    : 'Tài khoản ' + ten + ' này đã kết&nbsp;nối ở Tài&nbsp;khoản&nbsp;' + D.trung[g] + '. Phần mềm không tạo ô&nbsp;mới.') + '</span></div>';
  if (dn.url) {
    h += '<div class="dangnhap"><div class="b6 t13">Đăng nhập tài khoản ' + dn.tk + '</div>' + (dn.tk >= 2 ? canhTk(ten) : '')
      + '<div class="buoc-dn"><span class="so-b">1</span><span class="f1">' + (g === 'claude' ? (typeof xh === 'function' ? xh : String)('Mở trang đăng nhập, đăng nhập bằng tài&nbsp;khoản&nbsp;Claude của {gọi}.') : 'Mở trang xác nhận, đăng nhập ChatGPT.') + '</span></div>'
      + '<div class="dong lk"><span class="t12 phu f1 cat">' + esc(dn.url.replace(/^https?:\/\//, '')) + '</span><a class="btn btn-phu nho" href="' + esc(dn.url) + '" target="_blank" rel="noopener noreferrer">' + ICON['external-link'] + 'Mở trang</a></div>';
    if (g === 'claude') h += '<div class="buoc-dn"><span class="so-b">2</span><span class="f1">Trang sẽ hiện 01 mã. Chép mã, dán vào ô dưới.</span></div>'
      + '<div class="dong"><div class="o-nhap f1' + (dn.loi ? ' loi' : '') + '">' + ICON.hash + '<input id="ma-claude" placeholder="Dán mã ở đây" autocomplete="off"></div><button class="btn btn-chinh" data-mc-xacnhan>Xác nhận</button></div>'
      + (dn.loi ? '<div class="loi-o">' + ICON['circle-alert'] + '<span>' + cum(cau(dn.loi)) + '</span></div>' : '');
    else h += '<div class="buoc-dn"><span class="so-b">2</span><span class="f1">Gõ mã thiết bị này vào trang:</span></div><div class="ma-tb"><b>' + esc(dn.ma) + '</b><button class="btn-chu" data-chep="' + esc(dn.ma) + '">' + ICON.copy + 'Chép</button></div>'
      + '<div class="dong t13 phu">' + ICON.loader + (typeof xh === 'function' ? xh : String)('Đang chờ {gọi} xác nhận trên web. Xong là thẻ tự chuyển, không cần dán mã.</div>') + (dn.loi ? '<div class="loi-o">' + ICON['circle-alert'] + '<span>' + cum(cau(dn.loi)) + '</span></div>' : '');
    h += '<button class="btn-chu" data-dn-huy="' + g + '">Hủy đăng nhập</button></div>';
  }
  const chua = rong ? {taikhoan: ds.length ? ds[0].taikhoan : oTrong(ds)} : ds.find(x => !x.da_noi && !x.ma_daihan);
  const them = !rong && ds.length < 2 && ds.filter(x => x.da_noi).length === 1;   // Z6-TK: có 01 tài khoản thì hiện, đủ 02 thì ẩn
  h += '</div><div class="dong chan-goi">' + (chua && !dn.url && g === 'claude' && !mdMo.includes(chua.taikhoan)   // N21 (Z13 trạng thái 1)
      ? '<button class="btn btn-chinh" data-md-lay="' + chua.taikhoan + '">' + ICON['log-in'] + 'Kết nối Claude</button><button class="btn btn-phu" data-md-dan="' + chua.taikhoan + '">' + ICON['key-round'] + 'Dán mã</button>'
      : chua && !dn.url && g !== 'claude' ? '<button class="btn btn-chinh" data-dn-goi="' + g + '" data-dn-tk="' + chua.taikhoan + '">' + ICON['log-in'] + 'Kết nối ChatGPT</button>' : '')
    + (them && !dn.url ? '<button class="btn btn-phu" data-them-goi="' + g + '">' + ICON['user-plus'] + 'Thêm tài khoản ' + ten + ' khác</button>' : '')
    // SUA-M13-UT (QĐ770 C3): "Gọi thử" chuyển vào nút "…" của từng tài khoản (cùng lời gọi /mohinh/{id}/goithu)
    + '</div></div>';
  return h;
}
// QĐ169 đợt 1 (Z8): "Tên · gói" đọc sống; thiếu tên thì "Tài khoản N"; thiếu cả 02 thì "Tài khoản N" như cũ
const tenTk = x => { const tk = 'Tài&nbsp;khoản&nbsp;' + x.taikhoan;
  if (!x.da_noi || (!x.ten_hien && !x.goi_ten)) return tk;
  return (x.ten_hien ? esc(x.ten_hien) : tk) + (x.goi_ten ? '&nbsp;·&nbsp;<span class="nw">' + esc(x.goi_ten) + '</span>' : ''); };
// Số ô tài khoản còn trống đầu tiên (giữ số theo tài khoản: gỡ Tài khoản 1 thì Tài khoản 2 giữ tên)
const oTrong = ds => [1, 2].find(n => !ds.some(x => x.taikhoan === n));
// <M13_TK> SUA-M13-UT – khung tài khoản thẻ gói màn 13 (QĐ770 C3 + đính chính, QĐ771 C-b, QĐ773 A; CDA phiếu 23 mục 101.1–101.3;
// bản vẽ chuẩn CDO 132.Ve_HC1015C_Thetaikhoan/0.Bandung/ve_hc1015c.mjs). Tài khoản đã kết nối = 01 khung: đầu khung (tay nắm, số, tên,
// ▲ ▼, nút "…"); thân thẳng cột chữ tên: nhãn + "Dùng gần nhất lúc …" · dòng gói · Cửa sổ 05 giờ | Tuần này · giờ đo · "Chuyển sang
// mã dài hạn" hiện thẳng. Gọi thử, Gỡ tài khoản (+ Lấy mã mới, Dán mã khi đã có mã dài hạn) vào nút "…". Tên không vừa ô 01 dòng cạnh
// ▲ ▼ → ▲ ▼ ẩn, "Lên" / "Xuống" đứng đầu menu "…" (QĐ773; xét từng tài khoản – CPO 17:26).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/console.js 3844–3880 (planAccts: hàng tài khoản – tên, trạng thái, nhãn tài khoản đang dùng = tài khoản đầu
// tiên còn chạy được, nút "…" canh phải) và 4771–4800 (menu "…": "Lên" khi không đứng đầu, "Xuống" khi không đứng cuối, mục gỡ tách
// vạch cuối menu) – viết lại theo khuôn IGM360: hộp nổi role=menu #tha-ht
// (QĐ448, không tấm trượt), lời gọi giữ nguyên (data-goithu, data-go-goi, data-md-lay, data-md-dan, data-ttd-len / data-ttd-xuong).
const CHU_M13 = {dung: 'Đang dùng', ganNhat: 'Dùng gần nhất lúc ', chuaChay: 'Chưa dùng lần nào'};   // QĐ771 (Tudien 87, 88, 89); chuaChay CPO UT-5 (QĐ723; căn cứ QĐ771 + mã gốc cs.tk_never_used) thay TẠM M13-01
// C-a (QĐ771, như dashboard/console.js 3839 của mã nguồn bên thứ ba): tài khoản gói đứng đầu thứ tự còn chạy được (không tạm nghỉ, không mô hình hết hạn mức)
const vcMaDung = nguon => ((nguon || []).find(n => n.trangthai === 'dung' && n.loai === 'goi' && !n.tk_nghi_den && !(n.het_mh || []).length) || {}).ma || null;
const vcHm = n => { const o = (ten, v, k) => { const p = pct(v), cu = k in D.hmCu ? D.hmCu[k] : (p ?? 0); D.hmCu[k] = p ?? 0;
    return '<div><span class="h phu">' + ten + '</span><div class="s"><div class="td" style="height:4px"><div class="tdf" data-w="' + (p ?? 0) + '" style="width:' + cu
      + '%;background:' + (p >= 90 ? 'var(--h-canh)' : 'var(--h-chinh)') + '"></div></div><b class="so">' + (p == null ? 'chưa&nbsp;đo' : Math.round(p) + '%') + '</b></div></div>'; };
  return '<div class="vc-hm2">' + o('Cửa sổ 05 giờ', n.tyle_5gio, (n.ma || '') + '|5') + o('Tuần này', n.tyle_tuan, (n.ma || '') + '|t') + '</div>'
    + (n.da_datlai_luc   // Z12 (3): qua giờ đặt lại
      ? '<div class="vc-phu" title="Qua giờ đặt lại: khung 05 giờ mới bắt đầu, số dùng về 0%">Đã đặt lại lúc ' + esc(gio(n.da_datlai_luc)) + '&nbsp;· số mới có sau lượt gọi AI kế&nbsp;tiếp</div>'
      : '<div class="vc-phu" title="Số đo sau mỗi lượt gọi AI; màn này tự làm mới 01 phút/lần">' + (n.do_luc ? 'Đo lúc ' + esc(luc(n.do_luc))
        + (n.datlai_5gio_luc ? '&nbsp;· đặt lại 05&nbsp;giờ lúc ' + esc(gio(n.datlai_5gio_luc)) : '') : 'Chưa đo: số hiện sau lần gọi AI đầu tiên') + '</div>'); };
// Dòng gói (bản vẽ 132 goiDong) + dòng kiểm mã / hướng dẫn của theMd (QĐ216 – giữ, không bỏ thông tin)
function vcGoi(g, x) {
  const md = x.ma_daihan, tk = x.taikhoan, k = x.kiem_md, canh = md && (md.het || md.vang);
  let h = '<span>' + esc(x.mota_goi || '') + '</span>';
  if (g === 'claude' && md) h += '<span class="md-chip' + (canh ? ' canh' : '') + '">' + icoMau(ICON['key-round'], canh ? 'var(--canh)' : 'var(--dat)', 13)
    + (md.het ? CHU_MDH + ' hết hạn ' + esc(ngay(md.han)) : CHU_MDH + ' ••••' + esc(md.kytu_cuoi || '')) + '</span>'
    + (md.het ? '<span class="md-han canh">tài khoản ' + tk + ' ngừng&nbsp;chạy</span>' : '<span' + (canh ? ' class="md-han canh"' : '') + '>hết hạn ' + esc(ngay(md.han)) + ' · còn ' + hai(md.con_ngay) + '&nbsp;ngày</span>');
  else if (g === 'claude') h += '<span class="md-chip xem">Đăng nhập kiểu&nbsp;cũ</span>' + nutMdGt();
  let p = '<div class="vc-goi">' + h + '</div>';
  if (g === 'claude' && md && k) p += k.dat ? '<div class="md-han dat-chu dong-i">' + icoMau(ICON['circle-check'], 'var(--dat)', 13) + nbsp(CHU_Z15.kiemDat + gioKiem(k.luc)) + '</div>'   // 16
    : '<div class="md-han canh dong-i" title="' + (k.het_hanmuc ? CHU_Z15.kiemHanMucRe : CHU_Z15.kiemLoiRe) + '">' + icoMau(ICON['circle-alert'], 'var(--canh)', 13) + nbsp(CHU_Z15.kiemLoi + gioKiem(k.luc)) + '</div>';   // 17
  const chuaKiem = g === 'claude' && md && !md.het && x.chua_kiem_trung;   // QĐ216 N6
  if (chuaKiem) p += '<div class="md-han xem" title="' + CHU_Z15.chuaKiemRe + '">' + nbsp(CHU_Z15.chuaKiem) + '</div>';   // 18
  if (chuaKiem && !coBaoLayLai('claude', tk)) p += '<div class="md-hd"><div class="b6 t13">' + CHU_Z15.hdTieu + '</div><div class="t13">' + cum(CHU_Z15.hdChu) + '</div>'   // 19
    + '<button class="btn btn-phu nho" data-dn-goi="claude" data-dn-tk="' + tk + '">' + ICON['user-check'] + nbsp(CHU_Z15.hdNut) + '</button></div>';
  return p; }
// 0.12.0 T120-03 (QĐ803, QĐ807): tài khoản AI bị hãng khóa – chữ CDO Chu_0120 dòng 3–6 cột A (anh duyệt QĐ807). Dấu hiệu
// "Hãng khóa" = `hang_khoa` (giờ ngắt) của máy chủ; dùng lại khuôn trạng thái "Mã hết hạn": nhãn vàng · dòng phụ vàng · nút chính
const CHU_0120 = {nhan: 'Hãng khóa', phu1: 'Ngắt lúc ', phu2: ' · nhờ hãng mở khóa rồi bật lại', nut: 'Bật lại',
  bao1: 'Đã bật lại tài khoản ', bao2: '. Hãng còn khóa thì phần mềm ngắt lại.'};
// CPO BDK-0120 màu nhãn (QĐ723; QĐ807 "nhãn vàng"): nhãn, chấm, dòng phụ màu vàng --xem (biến màu sáng / tối ở index.html), không đỏ n-canh
const hkNhan = () => '<span class="nhan n-xem"><i style="background:var(--xem)"></i>' + esc(CHU_0120.nhan) + '</span>';
// CDO SOAT-0120 (1), (2), (3): chỉ giữ liền từng cụm ngắn ("Ngắt lúc hh:mm", "ngày dd/mm", "mở khóa", "bật lại"…), không giữ liền cả câu
const hkLien = (s, ds) => ds.reduce((r, c) => r.split(c).join(c.replace(/ /g, NB)), s);
const hkPhu = iso => { const g = gio(iso), ngay = denLuc(iso).slice(g.length).trim();
  return '<span class="md-han xem">' + nbsp(esc(CHU_0120.phu1 + g)) + (ngay ? ' ' + nbsp(esc(ngay)) : '')
    + esc(hkLien(CHU_0120.phu2, ['mở khóa', 'bật lại'])).replace(' · ', NB + '· ') + '</span>'; };
const hkBao = n => hkLien(CHU_0120.bao1 + n + CHU_0120.bao2, ['tài khoản ' + n, 'phần mềm', 'ngắt lại', 'còn khóa', 'bật lại']);
const hkNut = ma => laChuTk() ? '<button class="btn btn-phu nho" data-tk-batlai="' + esc(ma) + '">' + ICON.power + nbsp(esc(CHU_0120.nut)) + '</button>' : '';   // icon `power` (anh giữ, QĐ808); QA LOI-0120-QA-1: giữ liền "Bật lại" (.vc-nut>.btn ở #p13 white-space:normal)
function vcTk(g, x, n, tt, maDung) {
  const tk = x.taikhoan, cl = g === 'claude', md = x.ma_daihan, dung = !!maDung && x.ma === maDung, khoa = g + ':' + tk, hk = x.hang_khoa;
  const nhan = hk ? hkNhan() : dung ? '<span class="vc-dung"><i></i>' + esc(CHU_M13.dung) + '</span>'
    : cl && md && md.het ? '<span class="nhan n-canh"><i></i>Mã hết hạn</span>' : (tt && tt.nhan[tk]) || '<span class="nhan n-dat"><i></i>Đã kết nối</span>';   // R24: nhãn vàng khi không chạy (khối THUTU)
  const gan = hk ? hkPhu(hk) : '<span class="phu">' + esc(n.dung_gannhat_luc ? CHU_M13.ganNhat + luc(n.dung_gannhat_luc) : CHU_M13.chuaChay) + '</span>';   // QĐ771 C-b, QĐ636 (luc theo múi đã chọn)
  const ba = '<button type="button" class="vc-ib" data-vc-ba="' + khoa + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">' + icoMau(ICON.ellipsis, 'var(--chu)', 16) + '</button>';
  const chinh = hk ? (laChuTk() ? '<div class="vc-nut">' + hkNut(x.ma) + '</div>' : '') : cl && !md ? '<div class="vc-nut"><button class="btn btn-phu nho" data-md-lay="' + tk + '">' + ICON['key-round'] + 'Chuyển sang ' + CHU_MDH.toLowerCase().replace(/ /g, '&nbsp;') + '</button></div>' : '';   // QĐ770: hiện thẳng, 01 cú bấm
  return '<div class="vc-tk' + (dung ? ' dung' : '') + '" data-vc-tk="' + khoa + '"' + tieuHetMh(n, tk) + '><div class="vc-dau">' + ((tt && tt.trai[tk]) || '')
    + '<span class="anh-dd mini">' + tk + '</span><div class="vc-ten"><b>' + tenTk(x) + '</b></div>' + ((tt && tt.phai[tk]) || '') + ba + '</div>'
    + '<div class="vc-than"><div class="vc-tt">' + nhan + gan + '</div>' + vcGoi(g, x) + vcHm(n) + chinh + '</div></div>'
    + (cl && coBaoLayLai(g, tk) ? baoLayLai(D.trungChu[g], tk) : '');   // Y38f L3: A8
}
// Mục menu "…" của 01 tài khoản – dựng lúc mở từ D.md (không giữ HTML cũ)
function vcMuc(g, tk) {
  const d = D.md || {}, x = ((d.goi || {})[g] || []).find(y => y.taikhoan === tk); if (!x) return '';
  const n = (d.nguon || []).find(y => y.ma === x.ma) || {}, md = x.ma_daihan, dn = D.dn[g] || {}, ds = ttdDs(d.nguon), i = ds.indexOf(x.ma);
  const hep = !!document.querySelector('#ds-nguonai .vc-tk.vc-hep[data-vc-tk="' + g + ':' + tk + '"]');
  const muc = (ic, chu, them, lop) => '<button type="button" class="tha-muc' + (lop ? ' ' + lop : '') + '" role="menuitem" tabindex="-1" data-vc-muc ' + them + '>'
    + icoMau(ICON[ic], lop ? 'var(--xanh-chu)' : 'var(--chu)', 16) + '<span>' + chu + '</span></button>';
  const o = [];
  if (hep && i >= 0) {   // QĐ773: "Lên" / "Xuống" đầu menu; tài khoản đầu không có "Lên", cuối không có "Xuống" (cùng luật nút ▲ ▼ ttdLn)
    if (i > 0 && ttdLoai(ds[i - 1]) === ttdLoai(x.ma)) o.push(muc('arrow-up', esc(CHU_TTD.T04[1]), 'data-ttd-len="' + esc(x.ma) + '"'));
    if (i < ds.length - 1 && ttdLoai(ds[i + 1]) === ttdLoai(x.ma)) o.push(muc('arrow-down', esc(CHU_TTD.T04[2]), 'data-ttd-xuong="' + esc(x.ma) + '"')); }
  if (g === 'claude' && md) o.push(muc('refresh-cw', 'Lấy mã&nbsp;mới', 'data-md-lay="' + tk + '"'), muc('key-round', 'Dán mã', 'data-md-dan="' + tk + '"'));
  if (n.id) o.push(muc('plug-zap', 'Gọi thử', 'data-goithu="' + esc(n.id) + '"'));
  if ((x.da_noi || n.trangthai === 'dung' || md) && !(dn.url && dn.tk === tk)) o.push('<div class="ht-vach" role="separator"></div>',
    muc('user-minus', 'Gỡ tài&nbsp;khoản', 'data-go-goi="' + g + '" data-go-tk="' + tk + '"', 'vc-go'));
  return o.length ? '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_P14B.them) + '">' + o.join('') + '</div>' : ''; }
const VC = {mo: null, dangMo: false};
function vcMoMenu(nut, khoa) {   // cùng hộp nổi, cách đặt (p14ViTri), bộ phím (↑ ↓ Home End Esc Tab) với menu ⋯ màn 08
  const e = $('#tha-ht') || (() => { $('#khung').insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-ht" hidden></div>'); return $('#tha-ht'); })();
  const dang = VC.dangMo && VC.mo === khoa; dongTha(); VC.mo = null; if (dang) return;
  const [g, tk] = khoa.split(':'), h = vcMuc(g, Number(tk)); if (!h) return;
  e.innerHTML = h; e.hidden = false; delete e.dataset.con; VC.mo = khoa; P14.nut = nut; P14.menu = '';   // Esc (bộ phím menu ⋯) trả con trỏ về đúng nút "…" này
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  e.style.position = 'fixed'; e.style.right = 'auto'; e.style['left'] = v['left'] + 'px'; e.style['top'] = v['top'] + 'px';
  const dau = e.querySelector('[role^="menuitem"]'); if (dau) dau.focus(); }
// QĐ773: đo lúc ▲ ▼ đang hiện – tên đặt tạm 01 dòng (nowrap) rộng hơn ô tên + 0,5 px → tài khoản đó ẩn ▲ ▼ (bản vẽ 132 mục 9);
// thân khung lùi đúng tới cột chữ tên (QĐ678, lệch 0 px). Gọi sau mỗi lần vẽ màn 13 và khi đổi khổ màn.
function vcHep() {
  $$('#ds-nguonai .vc-tk').forEach(b => { const tn = b.querySelector('.vc-ten'), bb = tn && tn.querySelector('b'), th = b.querySelector('.vc-than');
    if (!bb || !b.getClientRects().length) return;   // màn 13 đang ẩn: chưa đo (ô tên bị ép về 0 px ở thẻ hẹp – 1024 – vẫn phải đo: tên 01 dòng > 0 → hẹp)
    b.classList.remove('vc-hep', 'vc-hang');
    if (b.querySelector('.vc-dau>.ttd-ln')) { const ws = bb.style.whiteSpace; bb.style.whiteSpace = 'nowrap'; const r = bb.scrollWidth > tn.clientWidth + 0.5; bb.style.whiteSpace = ws; b.classList.toggle('vc-hep', r); }
    // QĐ774 (anh "Chọn P1" 06/12/2026, ảnh 452; bản vẽ CDO 132 mục 10–11): đã vào "…" mà ô tên vẫn < 100 px (đo thật: chỉ thẻ 1024, ô 60;
    // 1280 ô 145, 1440 ô 203) → tên xuống hàng riêng dưới [tay nắm · ô số · "…"], trải hết khung; thân không lùi (cùng cột tên)
    if (b.classList.contains('vc-hep') && tn.clientWidth < 100) b.classList.add('vc-hang');
    if (th) { th.style.marginLeft = '0px'; th.style.marginLeft = Math.max(0, Math.round(tn.getBoundingClientRect().left - th.getBoundingClientRect().left)) + 'px'; } }); }
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('click', ev => { const b = ev.target.closest && ev.target.closest('[data-vc-ba]'), m = $('#tha-ht');   // pha bắt: trạng thái menu TRƯỚC khi bộ bấm chung đóng .tha
    VC.dangMo = !!b && !!m && !m.hidden && VC.mo === b.dataset.vcBa; }, true);
  document.addEventListener('click', ev => { if (ev.target.closest && ev.target.closest('#tha-ht [data-vc-muc]')) { VC.mo = null; setTimeout(dongTha, 0); } });   // bấm 01 mục → đóng menu
  if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('resize', () => vcHep()); }
// </M13_TK>
// QĐ164 (Z6-TK): thêm tài khoản khác luôn qua 01 hộp hỏi lại; gói chưa có tài khoản thì vào đăng nhập luôn
async function themTk(g) {
  const ds = (D.md && D.md.goi[g]) || [], ten = GOI_NGAN[g].replace('Gói ', ''), so = ds.filter(x => x.da_noi).length;
  const vao = (gg, tk) => gg === 'claude' ? mdLay(tk) : batDauDn(gg, tk);   // 0.7.8: Claude kết nối bằng mã dài hạn (Z13)
  if (!so) { const c = ds.find(x => !x.da_noi); await vao(g, c ? c.taikhoan : oTrong(ds)); return; }
  const o = oTrong(ds);
  if (so >= 2 || !o) { const c = ds.find(x => !x.da_noi); if (c && so < 2) { await vao(g, c.taikhoan); return; }
    bao(tenNguon({goi: g}) + ' đã đủ 02 tài khoản. Gỡ 01 tài khoản rồi mới thêm.', 'loi'); return; }
  xacnhan('Thêm tài khoản ' + ten + ' khác?', (typeof xh === 'function' ? xh : String)('Dùng khi {gọi} có 02 gói riêng, mỗi gói 01 tài khoản ') + ten + ' khác&nbsp;nhau.<br><br>Đăng nhập lại tài khoản đang kết nối thì phần mềm báo trùng, không tạo ô mới.' + canhTk(ten),
    'Tiếp tục', () => vao(g, o));
}
function veMoHinh() {
  const d = D.md; $('#md-songsong').textContent = hai(Number(d.so_viec_ai_songsong || 3));
  const t1 = $('#ttd-dong1'); if (t1) t1.innerHTML = cum(CHU_TTD.T01) + ' ';   // 0.11.0 PD94: dòng đầu T01
  const khoa = d.nguon.filter(n => n.loai === 'khoa_api');
  // N10 b, QĐ160: số ưu tiên = thứ tự dùng thật (máy chủ đã xếp gói trước Khóa API). Gói chưa đăng nhập (chưa có dòng
  // G06) hiện số sẽ nhận: ngay sau các gói đã có, vẫn trước mọi Khóa API.
  let k = 0; const uu = {};
  d.nguon.filter(n => n.loai !== 'khoa_api' && n.trangthai === 'dung').forEach(n => { ++k; if (n.goi && !(n.goi in uu)) uu[n.goi] = k; });
  ['claude', 'chatgpt'].forEach(g => { if (!(g in uu)) uu[g] = ++k; });
  // 0.11.0 PD94 (QĐ706): thẻ gói theo thứ tự máy chủ đã xếp (thu_tu), tài khoản theo uutien; Khóa API luôn sau (QĐ160)
  const thu = ttdThe(d.nguon), dsMa = ttdDs(d.nguon), xep = {}; TTD_VE = {};
  thu.forEach(g => { xep[g] = ttdTkXep(d.goi[g], d.nguon); TTD_VE[g] = ttdPhanGoi(g, xep[g], d, uu[g]); });
  const coDoi = thu.filter(g => (d.goi[g] || []).some(x => dsMa.includes(x.ma))).length >= 2;
  $('#ds-nguonai').innerHTML = thu.map(g => theGoi(g, xep[g], d.nguon, uu[g])).join('')
    + '<div class="the o-goi"><div class="dong"><div class="ico-tron">' + ICON['key-round'] + '</div><span class="ttd-khoa">' + ttdIc('lock', 'var(--phu)', 14) + esc(CHU_TTD.T03)
    + '</span><div class="f1"><div class="t16 b7">Khóa API</div><div class="t12 phu">Phí theo lượt</div></div></div><div class="than-goi">'
    + (khoa.length ? khoa.map((n, i) => '<div class="tk-dong">' + (dsMa.includes(n.ma) ? ttdNam('tk', n.ma) : '') + '<span class="anh-dd mini">K</span><div class="f1"><b>' + esc(tenNguon(n)) + '</b><div class="t12 phu">Cất ở mục&nbsp;Két&nbsp;khóa</div><div class="t12 phu">Ưu&nbsp;tiên&nbsp;' + (k + i + 1) + '</div>'
        + (n.hang_khoa ? '<div>' + hkNhan() + '</div><div>' + hkPhu(n.hang_khoa) + '</div>' + (laChuTk() ? '<div class="vc-nut">' + hkNut(n.ma) + '</div>' : '') + '</div>'   // 0.12.0 T120-03: Khóa API bị hãng khóa – CDO SOAT-0120 (4): nhãn trước dòng phụ, nút tự co
          : '</div>'
          + (n.tran_tien_thang ? '<span class="nhan n-dat"><i></i>Đang dùng</span>' : '<span class="ttag xem">Chưa đặt hạn mức</span>')) + ttdLn(dsMa, n.ma) + '</div>').join('')
      : '<div class="t13 phu">Chưa có khóa API. Chưa có khóa thì phần mềm chỉ dùng gói.</div><div class="t12 xem-chu">Thêm khóa ở mục Két khóa (có ở bản sau).</div>')
    + '</div><div class="kv"><span>Chi phí AI tháng&nbsp;' + d.thang.thang + '</span><span class="trai-so"><b class="so">' + usd(d.thang.tien_that_usd)
      + '</b><span class="so-tk">' + vnd(d.thang.tien_that_usd, d.ty_gia_usd) + '</span></span></div>'
    + '</div>' + (coDoi ? ttdNutDoi() : '');
  TTD_VE = null; requestAnimationFrame(() => { vcHep(); ttdDatDoi(); });   // SUA-M13-UT QĐ773 (đo tên) rồi ⇅ đặt theo vị trí thẻ thật
  requestAnimationFrame(() => document.querySelectorAll('#ds-nguonai .tdf[data-w]').forEach(e => { e.style.width = e.dataset.w + '%'; }));   // Z12: trượt tới số mới
  const dau = d.nguon.find(n => n.trangthai === 'dung');
  // QĐ178 (Z10): nút "Đổi" mở hộp chọn dùng chung danh sách với màn 08; mặc định lưu ở G08 theo loại việc
  const LV = (D.dsmh && D.dsmh.loai_viec) || {trochuyen: 'Trò chuyện AI', trichvanban: 'Trích văn bản (đường D)', dexuat: 'Đề xuất ở mục Chờ duyệt', baocaosang: 'Viết báo cáo sáng'};
  const cot = 'grid-template-columns:1.3fr 1fr 0.9fr 1fr 70px';   // 0.11.1 T10-13 (QĐ777): thêm cột Mức suy nghĩ (bản vẽ A)
  $('#md-ghichu').textContent = CHU_TTD.M04.replace('{viecnen_chung}', nbsp(LV.viecnen_chung || ''));   // 0.11.0 PD94 (QĐ705 (1), (2)): M04 thay câu cũ
  $('#ds-mohinh').innerHTML = '<div class="hang tieu-de" style="' + cot + '"><span>Loại việc</span><span>Mô hình</span><span>Mức suy nghĩ</span><span>Nguồn</span><span></span></div>'
    + Object.entries(LV).map(([k, v]) => { const x = mdLoai(k);   // Z10c: x.m trống = "Mặc định của nguồn" x.g
      if (k === 'trochuyen') return '<div class="hang" style="' + cot + '"><b class="rong-mb">' + cum(v) + '</b><span data-l="Mô hình" class="ttd-md">'   // M01–M03 (QĐ705 (1))
        + ttdIc('arrow-down-wide-narrow', 'var(--xanh-chu)', 16) + cum(CHU_TTD.M01) + '</span>' + (typeof mdlvO === 'function' ? mdlvO(k) : '') + '<span data-l="Nguồn">'
        + (dau ? cum(CHU_TTD.M02.replace('{nguồn thẻ đầu}', tenNguon(dau.goi ? {goi: dau.goi} : dau).replace(/\u00a0/g, ' '))) : 'Chưa có nguồn')
        + '</span><button class="btn-chu" data-ttd-cuon>' + ICON.pencil + 'Đổi</button></div>';
      const mat = ((D.dsmh && D.dsmh.macdinh_ct) || {})[k] && D.dsmh.macdinh_ct[k].mat;   // Đ6: nhóm đã đặt không còn tài khoản
      const iVn = k === 'viecnen_chung' ? ' <button class="nut-ico nho" data-ivn title="' + CHU_VN + '">' + icoMau(ICON['info'], 'var(--phu)', 14) + '</button>' : '';
      return '<div class="hang" style="' + cot + '"><b class="rong-mb' + (iVn ? ' ten-i' : '') + '">' + (iVn ? '<span>' + cum(v) + '</span>' : cum(v)) + iVn + '</b><span data-l="Mô hình"' + (x && x.m ? ' title="Bản cụ thể: ' + esc(x.m.ma) + '"'
        : mat ? ' title="Nguồn đã đặt không còn tài khoản nào: dùng nguồn ưu tiên 1"' : '') + '>'
        + (x && x.m ? esc(tenMh(x.m.ma, x.g.nhom, x.g)) : 'Mặc định của nguồn') + '</span>' + (typeof mdlvO === 'function' ? mdlvO(k) : '') + '<span data-l="Nguồn">'
        + (x ? cum(tenNguon(x.g)) : (dau ? cum(tenNguon(dau)) : 'Chưa có nguồn')) + '</span><button class="btn-chu" data-doimd="' + k + '">' + ICON.pencil + 'Đổi</button></div>'; }).join('')
    + (typeof mdlvChiXem === 'function' && mdlvChiXem() ? '<div class="tm-k2 mdlv-khoa">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + esc(CHU_MDLV_KHOA) + '</span></div>' : '');   // QĐ789: dòng khóa dưới bảng
  if (typeof mdlvSau === 'function') mdlvSau();   // T10-13: hộp Mức suy nghĩ đang mở (điện thoại)
}
async function napMoHinh() { const o = $('#ds-nguonai');   // N26: máy chủ hỏi CLI từng tài khoản, có thể mất vài giây
  if (!D.md && o && !o.innerHTML.trim()) o.innerHTML = '<div class="the t13 phu dong">' + ICON.loader + 'Đang tải nguồn AI…</div>';
  try { D.md = await api('/mohinh'); await napDsMh(); veMoHinh(); } catch (e) { if (e.status && e.status !== 401) bao(cau(e.message), 'loi'); } }
async function batDauDn(g, tk) {
  D.trung[g] = 0;
  try { const kq = await api('/mohinh/goi/' + g + '/batdau', {taikhoan: tk}); D.dn[g] = {tk, url: kq.url, ma: kq.ma_thietbi, loi: ''}; veMoHinh();
    if (g === 'chatgpt') hoiChatGPT(tk); else { const o = $('#ma-claude'); if (o) o.focus(); } }
  catch (e) { bao(cau(e.message), 'loi'); }
}
async function hoiChatGPT(tk) {
  const dn = D.dn.chatgpt; if (!dn || dn.tk !== tk || !dn.url) return;
  try { const kq = await api('/mohinh/goi/chatgpt/hoi', {taikhoan: tk});
    if (kq.xong) { D.dn.chatgpt = {}; bao('Đã kết nối ' + tenNguon({goi: 'chatgpt'}) + ', tài khoản ' + tk + '.', 'xong'); await napMoHinh(); return; } }
  catch (e) { if (e.status) { D.dn.chatgpt = {}; if (e.status === 409) D.trung.chatgpt = (e.ct || {}).trung_voi; else bao(cau(e.message), 'loi'); await napMoHinh(); return; } }
  setTimeout(() => hoiChatGPT(tk), 4000);
}
async function danMaClaude() {
  const dn = D.dn.claude, ma = ($('#ma-claude') || {}).value || '';
  if (!ma.trim()) { bao((typeof xh === 'function' ? xh : String)('{Gọi} dán mã trang Claude hiện ra.'), 'thongtin'); return; }
  try { await api('/mohinh/goi/claude/ma', {taikhoan: dn.tk, ma}); D.dn.claude = {}; bao('Đã kết nối ' + tenNguon({goi: 'claude'}) + ', tài khoản ' + dn.tk + '.', 'xong'); await napMoHinh(); }
  catch (e) { if (e.status === 409) { D.dn.claude = {}; D.trung.claude = (e.ct || {}).trung_voi;
      D.trungChu = {...(D.trungChu || {}), claude: (e.ct || {}).chu_rieng ? (e.ct || {}).loi : ''};
      D.trungTk = {...(D.trungTk || {}), claude: (e.ct || {}).lay_lai ? dn.tk : 0}; await napMoHinh(); return; } dn.loi = e.message; veMoHinh(); }
}

// ---- Ô chọn mô hình màn 08 + hộp "Đổi" màn 13 (QĐ178–QĐ183, PTD-08, bản vẽ Z10, Z10b): 01 danh sách G08 dùng chung
const MH = {noi: null, tim: '', mo: null, dich: null, cu: false};   // cu: dòng "Bản cũ (n)" đang mở (QĐ311 G2)   // noi: 'chat' (bảng xổ màn 08) | 'md' (hộp màn 13); dich: loại việc
D.hong = {};   // {mã cuộc: {het, dung, nguon_id}}: mô hình ghim không dùng được ở lượt gần nhất (nút vàng tới khi dùng lại được)
// Y31b S5; QĐ562: icon vẽ bằng currentColor, màu đặt ở `color` trong style của thẻ svg (biến màu theo vai trò)
const icoMau = (svg, mau, co) => svg.replace(/stroke="[^"]*"/, 'stroke="currentColor"').replace(/(<svg\b[^>]*?style="[^"]*?)color:[^;"]*/, '$1color:' + mau).replace(/width="\d+"/, 'width="' + co + '"').replace(/height="\d+"/, 'height="' + co + '"');
// Y34: chỉ lượt tải mới nhất được ghi (lượt mạng về muộn thì bỏ); trả true khi danh sách đổi. Bảng đang mở chỉ vẽ lại khi
// danh sách đổi thật, để lượt bấm của anh không rơi vào lúc bảng đang được vẽ lại (nguồn học: tailieu/Songuongoc.md).
let luotDs = 0;
// 0.11.0 T9-01 PD66 (QĐ557 J10): `molai` = mở bộ chọn mô hình → `?moi=1` (gói ChatGPT đọc lại tệp danh mục trên đĩa, 0 lượt mạng)
async function napDsMh(molai) { const luot = ++luotDs; let moi; try { moi = await api('/mohinh/danhsach' + (molai ? '?moi=1' : '')); } catch (e) { return false; }
  if (typeof mdlvNap === 'function') await mdlvNap();   // T10-13: mức suy nghĩ theo loại việc (bảng màn 13 + chip ô nhập)
  if (luot !== luotDs) return false;
  const doi = JSON.stringify(moi) !== JSON.stringify(D.dsmh); D.dsmh = moi;
  if (moi.nhom.some(g => g.dang_tai)) setTimeout(async () => { if (await napDsMh()) veLaiMh(); }, 2500);
  return doi; }
// Ghim tạm ở trình duyệt theo mã cuộc trò chuyện (QĐ180; lược đồ bản 4 chuyển về cột H07 `mohinh_ghim_id`)
const KHO_GHIM = 'igm360.ghim_mohinh';
const docGhim = () => { try { return JSON.parse(localStorage.getItem(KHO_GHIM) || '{}') || {}; } catch (e) { return {}; } };
const luuGhim = (ht, id) => { try { const g = docGhim(); if (id) g[ht] = id; else delete g[ht]; localStorage.setItem(KHO_GHIM, JSON.stringify(g)); }
  catch (e) { /* trình duyệt chặn lưu: ghim chỉ còn tới khi tải lại trang */ } };
const ghimId = () => (D.htId ? (D.tcGhim && D.htId in D.tcGhim ? D.tcGhim[D.htId] : docGhim()[D.htId]) : D.ghimMoi) || null;   // T8-02: máy chủ (H07) trước
// 0.7.6 (QĐ187, PTD-08): mô hình nhận diện bằng khóa "loại nguồn|mã mô hình" máy chủ cấp (`m.khoa`); giao diện không tự
// ghép. Ghim dạng cũ (id G08 của 0.7.5, nằm trong `m.ids`) tra ra khóa rồi lưu lại.
const timMh = k => { for (const g of (D.dsmh ? D.dsmh.nhom : [])) { const m = g.mohinh.find(x => x.khoa === k || (x.ids || []).includes(k)); if (m) return {g, m}; } return null; };
const datGhim = k => { if (!D.htId) { D.ghimMoi = k; return Promise.resolve(true); }   // T8-02: cuộc đã có → A27 (khối <GHIMMAY>)
  return typeof ghimGui === 'function' ? ghimGui(D.htId, k, true) : (luuGhim(D.htId, k), Promise.resolve(true)); };
const ghimKhoa = () => { const v = ghimId(); if (!v || v.includes('|')) return v; const x = timMh(v); if (x) { datGhim(x.m.khoa); return x.m.khoa; } return v; };
// <GHIMMAY> 0.11.0 P17 T8-02 – A27 (PD62; CDA PTD-23 mục 46.2, M1 A): ghim mô hình theo cuộc lưu ở máy chủ (H07 `mohinh_ghim`) –
// nguồn duy nhất. D.tcGhim[cuộc] = khóa máy chủ trả (null = chưa ghim). KHO_GHIM chỉ còn là khóa chờ chuyển của bản trước: mở
// cuộc có khóa cũ mà máy chủ CHƯA ghim → gửi A27, CHỈ xóa khi A27 trả 200 (máy chủ đã ghim → bỏ khóa cũ); lỗi → giữ khóa, thử lại lần mở sau (phiếu dựng dòng 499).
function ghimMay(ht, tc) { if (!ht) return; (D.tcGhim = D.tcGhim || {})[ht] = tc && tc.mohinh_id ? tc.mohinh_id : null;
  (D.tcMuc = D.tcMuc || {})[ht] = tc && tc.muc ? tc.muc : null;   // T8-03: mức suy nghĩ của cuộc (H07 tuychon_ghim_json – khối <HANGDUOI>)
  if (tc && 'nhanh' in tc) (D.tcNhanh = D.tcNhanh || {})[ht] = tc.nhanh === true; }   // T8-06: Trả lời nhanh của cuộc (khối <NHANH>)
async function ghimGui(ht, k, baoLoi) {   // true = máy chủ đã ghi; chọn ở khung chat (baoLoi): hiện ngay, lỗi thì trả lại ghim cũ
  const cu = D.tcGhim && ht in D.tcGhim ? D.tcGhim[ht] : undefined; if (baoLoi) ghimMay(ht, {mohinh_id: k});
  try { const kq = await api('/trochuyen/' + encodeURIComponent(ht) + '/tuychon', {mohinh_id: k || null});
    ghimMay(ht, kq && kq.tuychon); luuGhim(ht, null); return true; }
  catch (e) { if (baoLoi) { if (cu === undefined) delete D.tcGhim[ht]; else D.tcGhim[ht] = cu;
      bao(cau(e.message), 'loi'); }
    return false; } }
async function ghimChuyen(ht, tc) {   // mở cuộc: nhận ghim máy chủ; còn khóa cũ ở trình duyệt thì chuyển lên (chạy ngầm)
  ghimMay(ht, tc); const cu = docGhim()[ht]; if (!cu) return;
  if (D.tcGhim[ht]) { luuGhim(ht, null); return; }   // CDA N-T802-1: máy chủ đã có ghim → khóa cũ lỗi thời, bỏ, không gửi
  const cho = (D.ghimCho = D.ghimCho || {})[ht] = ghimGui(ht, cu, false);   // CDA NÊN (phiếu 23 mục 47): guiTin chờ lời hứa này
  const ok = await cho; if (D.ghimCho[ht] === cho) delete D.ghimCho[ht];
  if (ok && D.htId === ht && typeof veNutMh === 'function') veNutMh(); }
// </GHIMMAY>
const nhomChinh = () => D.dsmh ? D.dsmh.nhom.find(n => n.chinh) || null : null;
// Mặc định của 01 loại việc (Đ6): {g, m}; m trống = "mặc định của nguồn" g; chưa đặt hoặc cả nhóm đã mất = nguồn chính, m trống
const mdLoai = lv => { const c = D.dsmh && (D.dsmh.macdinh_ct || {})[lv]; if (!c || c.mat) return null;
  return c.ma ? timMh(c.khoa) : (nhomMh(c.nhom) ? {g: nhomMh(c.nhom), m: null} : null); };
const mdChat = () => mdLoai('trochuyen') || {g: nhomChinh(), m: null};
function dangChonChat() { const x = ghimKhoa() && timMh(ghimKhoa());
  return x ? {...x, ghim: true} : {...mdChat(), ghim: false}; }
function ghiHong(tl, gh) { const k = D.htId; if (!tl || !gh) return;
  if (tl.ghim_khoa && tl.ghim_khoa !== gh) luuGhim(k, tl.ghim_khoa);   // máy chủ đổi ghim dạng cũ sang khóa
  if (tl.ghim_hong) D.hong[k] = {het: tl.ghim_hong.het_hanmuc, dung: mhThucDung(tl), nguon_id: tl.nguon_id,
    nghi: tl.ghim_hong.tk_nghi ? {den: tl.ghim_hong.den, nguon_id: tl.ghim_hong.nguon_id} : null};   // Y36d P3b
  else if (tl.ghim_khoa) delete D.hong[k]; }
const nbsp = s => String(s).replace(/ /g, NB);
// Y36d P3b: cả tài khoản đang tạm nghỉ (mô hình được chọn chưa bị từ chối riêng)
const chuNghi = (g, n0) => 'Tài khoản ' + (n0 && n0.goi ? GOI_NGAN[n0.goi].replace('Gói ', '') : n0 ? tenNguon(n0) : '') + ' đang tạm nghỉ' + (g.den ? ' đến ' + denLuc(g.den) : '');
function chuGhimHong(x) { const g = x.ghim_hong || x.md_hong, a = x.ghim_hong && g.khoa && timMh(g.khoa), n = timNguon(x.nguon_id);
  const n0 = (x.md_hong || g.tk_nghi) && timNguon(g.nguon_id);   // Y36c: lượt thường, nguồn đứng trước đang hết hạn mức
  if (g.tk_nghi) return esc(chuNghi(g, n0)) + ', đã dùng ' + esc(nbsp(n ? tenLoai(n).replace(/ /g, ' ') : 'mô hình'));   // Y36d P3b
  if (x.md_hong && !g.het_hanmuc)   // Y36f N6: lượt thường, nguồn đứng trước lỗi (không phải hạn mức) rồi sang hãng khác
    return esc(n0 && n0.goi ? GOI_NGAN[n0.goi].replace('Gói ', '') : n0 ? tenLoai(n0) : 'Nguồn ưu tiên 1') + ' chưa dùng được'
      + (g.loi ? ' (' + esc(nbsp(g.loi)) + ')' : '') + ', đã dùng ' + esc(nbsp(n ? tenLoai(n).replace(/ /g, ' ') : 'mô hình'));
  const ten = x.md_hong ? chuHoa(tenHet(g, n0) || (n0 ? tenLoai(n0).replace(/ /g, ' ') : 'Mô hình mặc định'))
    : a ? tenMh(a.m.ma, a.g.nhom, a.g, true) : g.ma ? tenMh(g.ma, null, null, true) : 'Mô hình đã chọn';   // N3
  const dung = mhThucDung(x) ? tenMh(mhThucDung(x), x.nguon_id, n, true) : (n ? tenLoai(n).replace(/ /g, ' ') : 'mô hình');   // U10b F2
  return esc(ten) + ' ' + (g.het_hanmuc ? nbsp('đang hết hạn mức') : 'chưa dùng được' + (g.loi ? ' (' + esc(nbsp(g.loi)) + ')' : '')) + ', đã dùng ' + esc(nbsp(dung + ' (mặc định)')); }
// QĐ319 (Y46-7): tệp logo ChatGPT (chép nguyên của OpenAI, QĐ169, QĐ170) có hình chỉ chiếm 49,5% khung, ép về 18 px thì
// hình còn ≈ 09 px. Giữ nguyên tệp, chỉ vẽ cỡ 32 px với lề âm 07 px trong ô 18 px: hình ≈ 16 px, cân logo Claude.
const logoNhom = g => { const cl = g.goi === 'claude' || g.hang === 'anthropic', gpt = !cl && (g.goi === 'chatgpt' || g.hang === 'openai');
  const l = cl ? ICON.logo_claude : gpt ? ICON.logo_chatgpt : icoMau(ICON['key-round'], 'var(--phu)', 16), co = gpt ? 32 : 18;   // QĐ319: 32 px
  const s = l.replace(/width="\d+"/, 'width="' + co + '"').replace(/height="\d+"/, 'height="' + co + '"');
  return '<span class="logo-n"' + (gpt ? ' data-hang="ChatGPT"' : '') + '>' + (gpt ? s.replace('<svg ', '<svg style="flex:none;margin:-7px" ') : s) + '</span>'; };   // lề âm 07 px; PD29: data-hang để Tối tô trắng
function nutMh() { const c = dangChonChat(); if (!c.g) return '<span class="t12 phu">Chưa có nguồn AI đã kết nối</span>';
  const ten = c.m ? tenMh(c.m.ma, c.g.nhom, c.g) : 'Mặc định', hong = c.ghim && D.hong[D.htId];
  const tieu = hong && hong.nghi ? chuNghi(hong.nghi, timNguon(hong.nghi.nguon_id)) + ' · tạm dùng ' + (timNguon(hong.nguon_id) ? tenLoai(timNguon(hong.nguon_id)).replace(/ /g, ' ') : 'mô hình')
    : hong ? ten + (hong.het ? ' đang hết hạn mức' : ' chưa dùng được') + ' · tạm dùng ' + (hong.dung ? tenMh(hong.dung, hong.nguon_id, null, true) : timNguon(hong.nguon_id) ? tenLoai(timNguon(hong.nguon_id)).replace(/ /g, ' ') : 'mô hình') + ' (mặc định)' + (hong.het ? ' cho tới khi đặt lại' : '')
    : tenNguon(c.g).replace(/\u00a0/g, ' ') + ' · ' + ten + (c.m ? ' · Bản cụ thể: ' + c.m.ma : '') + (c.ghim ? ' · đã ghim cho cuộc trò chuyện này' : ' · theo mặc định chung');
  return '<button type="button" class="mh-nut' + (MH.noi === 'chat' ? ' mo' : '') + '" data-mhnut aria-haspopup="dialog" aria-expanded="' + (MH.noi === 'chat') + '" title="' + esc(tieu) + '"><span class="mh-cham"' + (hong ? ' style="background:var(--xem)"' : '') + '></span>' + esc(ten)
    + (c.ghim ? '<span aria-label="' + (hong ? 'ghim chưa dùng được' : 'đã ghim') + '">' + icoMau(ICON.pin, hong ? 'var(--xem)' : 'var(--phu)', 13) + '</span>' : '')
    + icoMau(ICON['chevron-down'], 'var(--phu)', 14) + '</button>'; }
// N1: loại việc chưa đặt thì hộp "Đổi" ✓ ở "Mặc định của nguồn" của nguồn chính
const chonDang = noi => noi === 'chat' ? dangChonChat() : (MH.dich && mdLoai(MH.dich)) || {g: nhomChinh(), m: null};
const CHU_MD = 'Mặc định của nguồn';
const CHU_VN = 'Việc nền chưa đặt riêng và bot nền sau này dùng dòng này. Trò chuyện AI không theo.';   // Z12 nút (i)
// Y46 phần D (QĐ265; bản vẽ Z20 dòng 16, 17, chữ anh duyệt QĐ271): mô hình mới theo tài khoản cần công cụ AI cao hơn
const CHU_D = {can: 'Cần nâng công cụ AI', moi: 'mới', banCu: n => 'Bản cũ (' + hai(n) + ')',   // QĐ311 G2
  re: (can, dang) => 'Mô hình mới theo tài khoản. Cần Claude · Code từ ' + can + ', bản đang dùng ' + dang + '. Tự dùng được khi công cụ AI nâng xong.'};
// <G2> QĐ311 (CDO U37-G2): gói Claude hiện 04 bí danh + bản mới nhất mỗi họ ("claude-<họ>-<số>"); bản cũ gom 01 dòng.
const hoMh = ma => { const p = String(ma).split('-'); return p[0] === 'claude' && p.length > 2 ? p[1] : null; };
const soMh = ma => String(ma).split('-').slice(2).filter(x => /^\d{1,4}$/.test(x)).map(Number);   // bỏ đuôi ngày (20251001)
const soCao = (a, b) => { for (let i = 0; i < Math.max(a.length, b.length); i++) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) > (b[i] || 0); return false; };
function tachBanCu(ds, khoaDang) {   // {chinh, cu}; mô hình đang chọn (ghim) luôn ở chinh
  const moi = {};
  ds.forEach(m => { const h = hoMh(m.ma); if (h && (!moi[h] || soCao(soMh(m.ma), soMh(moi[h].ma)))) moi[h] = m; });
  const chinh = [], cu = [];
  ds.forEach(m => { const h = hoMh(m.ma); (!h || moi[h] === m || m.khoa === khoaDang ? chinh : cu).push(m); });
  return {chinh, cu};
}
// </G2>
const nhomDangMo = noi => { const c = chonDang(noi); return MH.mo !== null ? MH.mo : c.g ? c.g.nhom : (nhomChinh() || {}).nhom; };
function dsMhHtml(noi) { const q = MH.tim.trim().toLowerCase(), nh = D.dsmh ? D.dsmh.nhom : [], dang = chonDang(noi), moId = nhomDangMo(noi);
  let h = '', co = 0;
  for (const g of nh) { const tg = tenNguon(g), tenKhop = q && tg.toLowerCase().replace(/\u00a0/g, ' ').includes(q), ten = m => tenMh(m.ma, g.nhom, g);
    const hien = q && !tenKhop ? g.mohinh.filter(m => ten(m).toLowerCase().includes(q) || m.ma.toLowerCase().includes(q)) : g.mohinh;
    const coMd = !q || tenKhop || CHU_MD.toLowerCase().includes(q);   // Z10c: tìm "mặc" cũng ra dòng mặc định
    if (q && !tenKhop && !hien.length && !coMd) continue;
    co++; const mo = q ? true : moId === g.nhom;
    h += '<button type="button" class="mh-nhom" data-mhnhom="' + esc(g.nhom) + '">' + logoNhom(g) + '<span>' + esc(tg) + '</span>'
      + (g.chinh ? '<span title="Nguồn chính · ưu tiên 1">' + icoMau(ICON.check, 'var(--dat)', 14) + '</span>' : '') + '<span class="f1"></span>'
      + icoMau(ICON[mo ? 'chevron-down' : 'chevron-right'], 'var(--phu)', 16) + '</button>';
    if (!mo) continue;
    if (coMd) {   // N2: khung chat chưa ghim thì ✓ ở đây (kể cả khi loại việc đặt 01 mô hình); hộp "Đổi": khi đặt về mặc định của nguồn
      const onMd = !dang.m && dang.g && dang.g.nhom === g.nhom;   // U10b F1 (QĐ190)
      h += '<button type="button" class="mh-dong' + (onMd ? ' on' : '') + '" data-mhmd="' + esc(g.nhom) + '"'
        + (noi === 'chat' ? ' title="' + esc(CHU_TTD.R16_re) + '"' : '') + '><span class="f1">' + CHU_MD + '</span>'
        + (onMd ? icoMau(ICON.check, 'var(--xanh-chu)', 16) : '') + '</button>'; }
    if (g.dang_tai) { h += '<div class="mh-tai">' + icoMau(ICON.loader, 'var(--xanh-chu)', 14) + 'Đang tải danh sách mô hình…</div>'; continue; }
    if (!hien.length) { h += '<div class="mh-tai">Chưa có danh sách: dùng mô hình mặc định của nguồn</div>'; continue; }
    const veMh = m => { const on = !!dang.m && dang.m.khoa === m.khoa;   // U10b F1: ✓ đúng mô hình nút đang ghi (cả khi chưa ghim)
      if (m.can_nang) return '<div class="mh-dong mh-xam" title="' + esc(CHU_D.re(m.can_nang, m.ban_dang)) + '"><span class="f1">' + esc(ten(m))   // Z20 dòng 16
        + '<span class="mh-phu">' + CHU_D.can + '</span></span></div>';
      return '<button type="button" class="mh-dong' + (on ? ' on' : '') + '" data-mhchon="' + esc(m.khoa) + '" title="Bản cụ thể: ' + esc(m.ma) + '"><span class="f1">' + esc(ten(m))
        + (m.moi ? ' <span class="mh-moi">' + CHU_D.moi + '</span>' : '') + '</span>'   // Z20 dòng 17
        + (on ? icoMau(ICON.check, 'var(--xanh-chu)', 16) : '') + '</button>'; };
    const {chinh, cu} = !q && g.nhom === 'goi_claude' ? tachBanCu(hien, dang.m && dang.m.khoa) : {chinh: hien, cu: []};   // QĐ311 G2; đang tìm thì hiện hết
    chinh.forEach(m => { h += veMh(m); });
    if (cu.length) { h += '<button type="button" class="mh-dong mh-cu" data-mhcu>' + icoMau(ICON[MH.cu ? 'chevron-down' : 'chevron-right'], 'var(--phu)', 14)
      + '<span class="f1">' + CHU_D.banCu(cu.length) + '</span></button>'; if (MH.cu) cu.forEach(m => { h += veMh(m); }); } }
  if (!co) h += q ? '<div class="mh-rong">Không có nguồn hoặc mô hình khớp "' + esc(MH.tim) + '"</div>' : '<div class="mh-rong">Chưa có nguồn AI nào đã kết nối</div>';
  return h; }
const bangMhHtml = noi => '<div class="mh-bang" data-mhbang="' + noi + '"><label class="mh-tim">' + icoMau(ICON.search, 'var(--phu)', 15)
  + '<input data-mhtim placeholder="Tìm nguồn, mô hình…" value="' + esc(MH.tim) + '"></label><div class="mh-ghi" title="'
  + 'Nhiều tài khoản cùng loại: dùng tài khoản đang chạy, hết hạn mức mới sang tài khoản dự phòng">'
  + (noi === 'chat' ? CHU_TTD.R16 : 'Mô hình mặc định cho loại việc này · chỉ hiện nguồn đã kết nối') + '</div>'
  + '<div class="mh-ds">' + dsMhHtml(noi) + '</div><div class="mh-chan"><button type="button" class="mh-nhom" data-trang="13" data-mhdong>'
  + icoMau(ICON.plus, 'var(--xanh-chu)', 16) + '<span style="color:var(--xanh-chu)">Thêm nguồn AI ở mục Mô hình AI</span></button></div></div>';
function veNutMh() { const e = $('#mh-chat'); if (e) e.innerHTML = nutMh() + (MH.noi === 'chat' ? bangMhHtml('chat') : '');
  if (typeof veHangDuoi === 'function') veHangDuoi(); }   // T8-03: chip mức suy nghĩ + vòng hạn mức theo mô hình đang chọn
function veLaiMh() { const b = MH.noi === 'md' ? $('#h-chonmh .mh-ds') : MH.noi === 'chat' ? $('#mh-chat .mh-ds') : null;
  if (b) b.innerHTML = dsMhHtml(MH.noi); if (MH.noi !== 'md') { const n = $('#mh-chat .mh-nut'); if (n) n.outerHTML = nutMh(); else veNutMh(); } }
function dongMh() { MH.noi = null; MH.tim = ''; MH.mo = null; veNutMh(); }
// L-T807-ESCMH (QA LUOTA-C9-T901-E; Quychuan dòng 447 – Esc đóng hộp / bảng đang mở trước, không dừng lượt; như tkDong menu nút +):
// bộ chọn mô hình dưới ô nhập đang mở → Esc đóng, con trỏ về nút mở (bấm 01 lần là mở lại); pha bắt, chặn lan.
if (document.addEventListener) document.addEventListener('keydown', ev => {
  if (!(ev.key === 'Escape' && MH.noi === 'chat')) return;
  ev.preventDefault(); ev.stopImmediatePropagation(); dongMh(); const n = $('#mh-chat .mh-nut'); if (n && n.focus) n.focus(); }, true);
$('#h-them').insertAdjacentHTML('afterend', '<div class="lop" id="h-chonmh" hidden><div class="hop mh-hop"><div class="hop-dau">' + icoMau(ICON['brain-circuit'], 'var(--xanh-chu)', 20)
  + '<b class="f1 t16" id="mh-tieu">Chọn mô hình</b><button class="nut-ico" data-dong>' + icoMau(ICON.x, 'var(--phu)', 20) + '</button></div><div class="hop-than" id="mh-than13"></div></div></div>');
document.addEventListener('click', async ev => {
  const b = ev.target.closest('[data-mhnut],[data-mhnhom],[data-mhchon],[data-mhmd],[data-doimd],[data-mhdong],[data-ivn],[data-mhcu]');
  if (!b) { if (MH.noi === 'chat' && !ev.target.closest('#mh-chat')) dongMh(); return; }
  const d = b.dataset;
  if ('mhdong' in d) { dongMh(); return; }   // không chặn: nút còn mở mục Mô hình AI
  if ('ivn' in d) { ev.stopImmediatePropagation(); bao(CHU_VN, 'thongtin'); return; }   // Z12: điện thoại bấm (i) hiện ô báo
  ev.stopImmediatePropagation();
  if ('mhnut' in d) { MH.noi = MH.noi === 'chat' ? null : 'chat'; MH.tim = ''; MH.mo = null; veNutMh();
    if (MH.noi && ev.detail === 0) { const t = $('#mh-chat [data-mhtim]'); if (t && t.focus) t.focus(); }   // 0.11.0 P18 T9-05 (HC-P17-11, Quychuan 441): Enter / Space → ô tìm; chuột / chạm (detail ≥ 1) không – tránh bật bàn phím ảo
    if (MH.noi && await napDsMh(true)) veLaiMh(); return; }
  if ('mhcu' in d) { MH.cu = !MH.cu; veLaiMh(); return; }   // QĐ311 G2: mở / gập dòng "Bản cũ (n)"
  if (d.mhnhom) { MH.mo = nhomDangMo(MH.noi) === d.mhnhom ? '' : d.mhnhom; veLaiMh(); return; }
  if (d.mhchon) { const x = timMh(d.mhchon); if (!x) return; const ten = tenMh(x.m.ma, x.g.nhom, x.g), tn = tenNguon(x.g).replace(/\u00a0/g, ' ');
    if (MH.noi === 'md') { const lv = MH.dich;
      try { await api('/mohinh/macdinh', {loai_viec: lv, khoa: x.m.khoa}); } catch (e) { bao(cau(e.message), 'loi'); return; }
      MH.noi = null; MH.dich = null; MH.tim = ''; MH.mo = null; dongHop(); await napDsMh(); if (D.md) veMoHinh(); veNutMh();
      bao('Đã đổi mô hình cho "' + D.dsmh.loai_viec[lv] + '": ' + ten + ' · ' + tn + '.', 'xong'); return; }
    // QĐ705 (2) (sửa 01 ý QĐ190; PD90): chọn ở khung chat = CHỈ ghim cuộc đang mở; Trò chuyện AI chạy theo Thứ tự dùng
    const ok = await datGhim(x.m.khoa); if (!ok) return; delete D.hong[D.htId]; dongMh(); veNutMh();   // T8-02: A27 lỗi → giữ hộp chọn
    bao(CHU_TTD.R14.replace('{mô hình}', ten).replace('{nguồn}', tn), 'xong'); return; }
  if (d.mhmd) { const g = nhomMh(d.mhmd); if (!g) return; const tn = tenNguon(g).replace(/\u00a0/g, ' ');
    if (MH.noi === 'md') { const lv = MH.dich;   // S6: loại việc về "mặc định của nguồn" này
      try { await api('/mohinh/macdinh', {loai_viec: lv, khoa: g.khoa_md}); } catch (e) { bao(cau(e.message), 'loi'); return; }
      MH.noi = null; MH.dich = null; MH.tim = ''; MH.mo = null; dongHop(); await napDsMh(); if (D.md) veMoHinh(); veNutMh();
      bao('Đã đặt "' + D.dsmh.loai_viec[lv] + '" về mặc định của nguồn ' + tn + '.', 'xong'); return; }
    // QĐ705 (2) (PD90): khung chat chọn dòng này = bỏ ghim cuộc này – cuộc chạy theo Thứ tự dùng
    const ok = await datGhim(null); if (!ok) return; delete D.hong[D.htId]; dongMh(); veNutMh();
    bao(CHU_TTD.R15, 'xong'); return; }
  if (d.doimd) { await napDsMh(true); if (!D.dsmh) { bao((typeof xh === 'function' ? xh : String)('Chưa tải được danh sách mô hình, {gọi} thử lại.'), 'loi'); return; }
    MH.dich = d.doimd; MH.noi = 'md'; MH.tim = ''; MH.mo = null;
    $('#mh-tieu').textContent = 'Chọn mô hình · ' + nbsp(D.dsmh.loai_viec[d.doimd]); $('#mh-than13').innerHTML = bangMhHtml('md'); mo('h-chonmh'); }
}, true);
document.addEventListener('input', ev => { if (!ev.target.matches || !ev.target.matches('[data-mhtim]')) return; MH.tim = ev.target.value; veLaiMh(); });

// <TROCHUYEN> 0.11.0 P5 (phiếu PD14, PD15; T12, T35): bảng chữ màn Trò chuyện AI. SINH BẰNG CÔNG CỤ CHÉP CHỮ từ bảng chữ
// đã duyệt – không sửa tay; đổi chữ thì sửa bảng chữ theo QĐ rồi chạy lại công cụ. Khóa = số dòng bảng chữ; mỗi mục = 01
// chữ, tách theo " · " của ô (ngoài cặp {}). Chữ của tính năng phần sau / đợt 3 có sẵn ở đây, chưa dùng.
// CHU_TC: TK-CHAT cột A (QĐ455) 26 dòng; theo QĐ mới hơn: dòng 1 thêm "CŨ HƠN" (QĐ546 (14), viết hoa như dòng 1);
// dòng 2 "Tìm cuộc trò chuyện cũ" (QĐ687); dòng 11 "Ghim tin" (QĐ568 (8)), "Nghe đọc" (QĐ566 (11), icon speech);
// dòng 18 không có mức tối đa (QĐ458); dòng 2 ô lọc "Tất cả" (QĐ857).
const CHU_TC = {
  '1': ["ĐÃ GHIM", "HÔM NAY", "HÔM QUA", "07 NGÀY QUA", "CŨ HƠN"],
  '2': ["Tất cả", "Tìm cuộc trò chuyện cũ", "Tạo thư mục"],
  '3': ["Ghim lên đầu", "Chuyển vào thư mục ▸", "Đổi tên", "Chia sẻ link", "Xuất ra tệp .md", "Đánh dấu chưa đọc", "Lưu trữ", "Xóa"],
  '3b': ["Link chia sẻ cuộc trò chuyện", "Ai có link đều đọc được, không cần đăng nhập. Link chỉ chứa các tin tới lúc chia sẻ; tin gõ sau không tự hiện ra.", "Chép link", "Mở xem", "Cập nhật tới tin mới nhất", "Thu hồi link", "Quản lý ở danh sách link chia sẻ →"],
  '3c': ["Thu hồi link?", "Thu hồi link \"{tên}\"? Ai đang giữ link sẽ không mở được nữa.", "Link đang chia sẻ", "{nn} link đang sống", "Ai có link đều xem được, không cần đăng nhập và không có hạn dùng. Thu hồi là link chết ngay với tất cả mọi người.", "Tạo {giờ}", "{nn} lượt xem", "7 ngày: {nn}", "Chưa ai xem", "Thu hồi", "Cuộc trò chuyện được chia sẻ", "chỉ đọc", "Các tin tới lúc chia sẻ: {giờ · ngày}"],
  '4': ["Xóa cuộc trò chuyện?", "\"{tên}\" chuyển vào mục Đã xóa, lấy lại được trong 30 ngày. Muốn giữ mà cho gọn thì chọn Lưu trữ."],
  '4b': ["Đã lưu trữ", "Đã xóa", "30 ngày"],
  '4c': ["Tua lại từ câu này?", "Xóa câu này và mọi thứ bên dưới? Không lấy lại được. Câu hỏi sẽ quay về ô nhập để sửa rồi gửi lại.", "Hủy", "Tua lại"],
  '4d': ["Thêm tệp", "Gợi ý câu tiếp theo (công tắc)", "chữ gợi ý xám + dấu \">\" ngay sau chữ, gõ theo thì phần còn lại vẫn xám", "nhãn đọc: Gợi ý câu tiếp theo, bấm Tab để nhận"],
  '5': ["Đang suy nghĩ…", "{nn} giây"],
  '6': ["Đang chạy công cụ ({nn} bước)", "{bước mới nhất}", "Đã chạy {nn} bước", "{nn} giây"],
  '7': ["Dừng", "Esc"],
  '8': ["Đã dừng trả lời.", "Thử lại"],
  '9': ["tròn, nhãn đọc \"Tin mới nhất\"; có tin mới: \"Tin mới\""],
  '10': ["{NHÃN} {câu hỏi}", "{lựa chọn}", "Ý khác…"],
  '11': ["{giờ}", "{thứ}", "Tua lại từ câu này", "Trích dẫn để hỏi tiếp", "Sao chép", "Ghim tin", "Nghe đọc", "Bày tỏ cảm xúc (06 cảm xúc)"],
  '12': ["Đã ghim", "{câu trả lời mới ghim nhất}", "+{nn}"],
  '13': ["Câu hỏi trong cuộc trò chuyện", "nút \"{nn}/{nn}\""],
  '14': ["Nguồn", "{nn}"],
  '15': ["Mức suy nghĩ", "Nghĩ kỹ hơn thì trả lời chậm hơn, dùng nhiều hạn mức hơn.", "Nhanh hơn ↔ Kỹ hơn", "Vừa", "Khuyên dùng", "Áp cho cuộc trò chuyện này", "{nguồn}"],
  '15b': ["Gửi sau lượt này", "Esc vẫn dừng lượt đang chạy", "Đang chờ", "sẽ gửi sau lượt này", "Hủy (nhãn đọc: Hủy câu chờ)"],
  '16': ["Hạn mức gói", "{nguồn}", "Phiên 05 giờ", "Tuần", "Làm mới lúc {giờ}", "Vòng tròn theo số cao hơn: dưới 50% xanh lá, 50–79% vàng, từ 80% đỏ."],
  '17': ["Đang nghe…", "Tiếng nói được gửi tới dịch vụ nhận dạng giọng nói của trình duyệt (máy chủ của hãng) để chuyển thành chữ; phần mềm không lưu tiếng."],
  '18': ["Nội dung tệp được gửi tới hãng AI của mô hình đang chọn để đọc.", "Đang tải lên… {nn}%", "Tải lên chưa được.", "Tải lại", "Thả tệp vào đây để thêm vào câu hỏi", "Mọi loại tệp", "có thể dán ảnh bằng Ctrl+V", "{tên ảnh} không còn xem lại được", "File tạm đã được dọn sau vài ngày. Lúc gửi thì AI vẫn đọc được ảnh, chỉ là ảnh không lưu lại lâu dài."],
  '19': ["Thu gọn danh sách", "Mở danh sách", "Kéo đổi độ rộng danh sách"],
  '20': ["Thêm tệp", "Ghi âm thành chữ", "Gửi", "Hạn mức gói: {nn}%", "Thao tác", "Danh sách cuộc trò chuyện", "Đóng", "Gỡ tệp"],
  chua_doc: "Chưa đọc",   // QĐ546 (14): ô lọc "Chưa đọc"
  chua_xep: "Chưa xếp thư mục"};   // QĐ698 (anh "Duyệt cột A", 29/11): chữ chính thức (hết TẠM P04)
// CHU_G1: gói G1 cột A (QĐ568) 14 dòng. CHU_G3: gói G3 cột A (QĐ569) dòng 1–8; dòng 9 (05 icon mới) ở icon.js,
// dòng 10 (icon dùng lại) không có chữ.
const CHU_G1 = {
  '1': ["Trả lời nhanh"],
  '2': ["Tính thêm tín dụng ngoài gói"],
  '3': ["Tốn hạn mức gói nhiều hơn"],
  '4': ["Hãng chưa nhận Trả lời nhanh, đã chạy ở tốc độ thường."],
  '5': ["Tiếng nói được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi; phần mềm không lưu tiếng."],
  '6': ["Giọng nói", "Đọc câu trả lời", "Giọng đọc", "Thử mic", "Thử loa"],
  // '7': R3 cột A (0.11.2 T11-03, QĐ793: bỏ lùi giọng trình duyệt) – anh duyệt QĐ800, thay câu QĐ568 dòng 7
  '7': ["Chữ\u00a0câu\u00a0trả\u00a0lời được\u00a0gửi\u00a0tới Microsoft để\u00a0đọc thành\u00a0tiếng."],
  '8': ["Ghim tin"],
  '9': ["Tin nhắn", "+{n} ghim", "Danh sách ghim ({n})", "Thu gọn", "Tùy chọn ghim", "Đưa lên đầu", "Bỏ ghim", "Đi tới tin đã ghim: {chữ}", "Tin này không còn trong lịch sử đã lưu"],
  '10': ["Cuộc này đã có 100 ghim. Bỏ bớt 01 ghim để ghim tin mới."],
  '11': ["{Hãng} ({mô hình}) kết thúc lượt mà không viết chữ nào, kể cả khi được hỏi lại. Thử gửi lại, hoặc chọn mô hình khác: mô hình này có thể chưa dùng được với gói đang đăng nhập."],
  '12': ["Chưa làm tin này: lượt đã bị dừng"],
  '13': ["tra web"],
  '14': ["Có: \"Đã tra web\""]};
const CHU_G3 = {
  '1': ["Bật mic / Tắt mic", "Gọi bằng giọng", "Trò chuyện mới", "Tìm cuộc trò chuyện", "Trả lời nhanh", "Chế độ màu", "Tắt linh vật"],
  '2': ["Màn này chưa có", "Chế độ an toàn: chỉ mở được Cài đặt", "Trình duyệt chưa cho dùng micro", "Mô hình đang chọn không có Trả lời nhanh", "Mở 01 cuộc trò chuyện trước"],
  '3': ["Tạo câu hỏi mẫu", "Tạo lối tắt"],
  '4': ["Điền vào ô nhập (mặc định)", "Gửi ngay"],
  '5': ["Nhãn (tối đa 40 ký tự)", "Nội dung câu hỏi (tối đa 2.000 ký tự)", "Menu đã đủ 30 mục. Bỏ bớt 01 mục để thêm mục mới."],
  '6': ["Mở màn", "Kèm bộ lọc đang chọn"],
  '7': ["Tải ảnh lên", "Về linh vật gốc", "Chỉ nhận ảnh PNG, JPEG, WEBP, GIF, tối đa 2 MB."],
  '8': ["Tên miền đang dùng", "Múi giờ: Việt Nam (UTC+7), cố định"]};
// </TROCHUYEN>
// <XD> 0.11.0 P19 – tin xin duyệt công cụ + tệp AI tạo (PD85; QĐ707 (2), QĐ709 (2), (3), QĐ710; PTD-22 1.5, 1.7, 4.1 R8; bản phác CDO
// VE-QD704 ảnh Q704_xd_*, chip tệp Q704_xd_ghi_xong_1440 / Q704_xd_ghi_cho_phep_1440). Máy chủ ghi tin hệ thống phu.loai 'xin_duyet'
// {dau, ten_congcu, tomtat (chỉ tên tệp), luot_goc, canh_bao_tep, canh_bao_nguon} và khi kết thúc ghi tin MỚI 'ket_duyet' {dau, kq}
// (H08 chỉ ghi thêm – R8): vẽ 01 khối / dấu ở chỗ tin đầu tiên của dấu, theo tin SAU CÙNG cùng dấu. Tin AI có `tep` [{ten, co, da_don?}]
// (PD83) → chip tệp: mọi tệp Tải về (A36), trang web .html .htm .svg thêm Xem đứng trước (A37, khung <XT>).
// Chữ: cột A của CDO (Danhsach_Chu_Tam_0110 mục 1e, 1f) chép nguyên văn – mỗi chữ 01 dòng; **…** = chữ đậm theo ảnh bản phác. Chữ có
// mẫu xưng hô là hàm (thay TẠI CHỖ lúc vẽ – QĐ598, PD09: hồ sơ đổi "anh" thì chữ đổi theo).
const CHU_XD = {
  tieude: 'AI xin dùng công cụ',   // D01 – TAM P19-CHU – chờ anh chốt (QĐ648)
  nhan_congcu: 'Công cụ',   // D02 – TAM P19-CHU – chờ anh chốt (QĐ648)
  nhan_viec: 'Việc định làm',   // D02 – TAM P19-CHU – chờ anh chốt (QĐ648)
  ten_ghi: 'Ghi tệp',   // D03 (chữ có sẵn 5.17, QĐ571) – TAM P19-CHU – chờ anh chốt (QĐ648)
  ten_sua: 'Sửa tệp',   // D03 (chữ có sẵn 5.17, QĐ571) – TAM P19-CHU – chờ anh chốt (QĐ648)
  viec_ghi: 'Tạo tệp {tên tệp} trong thư mục của cuộc này',   // D04 – TAM P19-CHU – chờ anh chốt (QĐ648)
  viec_sua: 'Sửa tệp {tên tệp} trong thư mục của cuộc này',   // D04 – TAM P19-CHU – chờ anh chốt (QĐ648)
  canh_nguon: () => (typeof xh === 'function' ? xh : String)('Yêu cầu này có thể đến từ nội dung tệp hoặc trang web AI vừa đọc. Chỉ cho phép khi đúng việc {gọi} cần.'),   // D05 – TAM P19-CHU – chờ anh chốt (QĐ648)
  cho_phep: 'Cho phép 01 lần',   // D06 – TAM P19-CHU – chờ anh chốt (QĐ648)
  tu_choi: 'Từ chối',   // D06 – TAM P19-CHU – chờ anh chốt (QĐ648)
  cho: () => (typeof xh === 'function' ? xh : String)('Chờ {gọi} duyệt'),   // D07 – TAM P19-CHU – chờ anh chốt (QĐ648)
  cho_dong: () => (typeof xh === 'function' ? xh : String)('Lượt trả lời đang dừng chờ {gọi}'),   // D07 – TAM P19-CHU – chờ anh chốt (QĐ648)
  da_cho_phep: '**Đã cho phép 01 lần** lúc {giờ} · {công cụ}: {việc}',   // D08 – TAM P19-CHU – chờ anh chốt (QĐ648)
  da_tu_choi: '**Đã từ chối** lúc {giờ} · {công cụ}: {việc}',   // D09 – TAM P19-CHU – chờ anh chốt (QĐ648)
  bo_qua: () => (typeof xh === 'function' ? xh : String)('**Đã bỏ qua**: {gọi} đã gửi tin mới · {công cụ}: {việc}'),   // D10 – TAM P19-CHU – chờ anh chốt (QĐ648)
  trang_web: '**Trang web có thể chạy mã khi mở.** IGM360 mở trong khung cách ly, mã không đọc được phiên đăng nhập.',   // D11a = R03 – TAM P19-CHU – chờ anh chốt (QĐ648)
  tep_lenh: '**Tệp {.đuôi} có thể chạy lệnh khi mở.** IGM360 chỉ cho tải về.',   // D11b = R03 – TAM P19-CHU – chờ anh chốt (QĐ648)
  het_han: () => (typeof xh === 'function' ? xh : String)('**Đã hết hạn** · {công cụ}: {việc} – tệp của lượt đã được dọn, {gọi} gửi lại yêu cầu nếu vẫn cần.'),   // R01 – TAM P19-CHU – chờ anh chốt (QĐ648)
  cho_hm: '**Đã cho phép 01 lần** · chờ hạn mức, chạy tiếp lúc {giờ}',   // R02 – TAM P19-CHU – chờ anh chốt (QĐ648)
  duoi_viec: ' · {công cụ}: {việc}',   // đuôi dòng R02 theo ảnh Q704_xd_ghi_cho_hm_1440 (cùng khuôn D08) – TAM P19-CHU – chờ anh chốt (QĐ648)
  loai_web: 'Trang web',   // R09 / X02 – TAM P19-CHU – chờ anh chốt (QĐ648)
  tep_phu: '{loại} · {dung lượng}',   // R09 dòng phụ thẻ tệp – TAM P19-CHU – chờ anh chốt (QĐ648)
  xem: 'Xem',   // X01 (icon eye) – TAM P19-CHU – chờ anh chốt (QĐ648)
  tai: 'Tải về',   // X01 / X04 (icon download) – TAM P19-CHU – chờ anh chốt (QĐ648)
  da_don: 'Tệp đã được dọn sau 03 ngày',   // R10 – TAM P19-CHU – chờ anh chốt (QĐ648)
  lon: 'Trang web · {n} MB · lớn hơn 5 MB, chỉ tải về',   // R12 – TAM P19-CHU – chờ anh chốt (QĐ648)
  loi_409: 'Yêu cầu này đã được xử lý hoặc cuộc đang trả lời. Tải lại cuộc để xem trạng thái mới.',   // R13 – TAM P19-CHU – chờ anh chốt (QĐ648)
  ghi_xem: 'Xem trong khung cách ly: mã trong trang không đọc được phiên đăng nhập.',   // X03 – TAM P19-CHU – chờ anh chốt (QĐ648)
  dong: 'Đóng',   // X04 (✕) – TAM P19-CHU – chờ anh chốt (QĐ648)
  quay_lai: 'Quay lại',   // X04 điện thoại (chevron-left) – TAM P19-CHU – chờ anh chốt (QĐ648)
  go_tieude: 'Đã đóng trang này',   // X06 = R11 – TAM P19-CHU – chờ anh chốt (QĐ648)
  go_dong: () => (typeof xh === 'function' ? xh : String)('Trang tự chuyển sang trang ngoài nên IGM360 đã gỡ khung xem. {Gọi} bấm Tải về để xem tệp bằng trình duyệt.'),   // X06 = R11 – TAM P19-CHU – chờ anh chốt (QĐ648)
  keo: 'Kéo đổi độ rộng khung xem',   // X07 nhãn đọc đường ngăn – TAM P19-CHU – chờ anh chốt (QĐ648)
  keo_re: 'Kéo để đổi độ rộng · nhấp đúp để về mặc định',   // X08 chữ khi rê – TAM P19-CHU – chờ anh chốt (QĐ648)
  ve_cuoc: 'Quay lại cuộc trò chuyện',   // X09 – TAM P19-CHU – chờ anh chốt (QĐ648)
  tha_dong: 'Thả để đóng khung xem'};   // X10 – TAM P19-CHU – chờ anh chốt (QĐ648)
// Icon Lucide 0.468.0 (ISC): shield-question (I3 TẠM), circle-slash (I4 TẠM); file-plus, file-pen (Ghi tệp, Sửa tệp – 5.17 dòng 320, QĐ571)
ICON['shield-question'] = ICON['shield-question'] || svgLucide('shield-question', ['M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z',
  'M9.1 9a3 3 0 0 1 5.82 1c0 2-3 3-3 3', 'M12 17h.01']);
ICON['circle-slash'] = ICON['circle-slash'] || svgLucide('circle-slash', ['<circle cx="12" cy="12" r="10" />', '<line x1="9" x2="15" y1="15" y2="9" />']);
ICON['file-plus'] = ICON['file-plus'] || svgLucide('file-plus', ['M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z', 'M14 2v4a2 2 0 0 0 2 2h4', 'M9 15h6', 'M12 18v-6']);
ICON['file-pen'] = ICON['file-pen'] || svgLucide('file-pen', ['M12.5 22H18a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v9.5', 'M14 2v4a2 2 0 0 0 2 2h4',
  'M13.378 15.626a1 1 0 1 0-3.004-3.004l-5.01 5.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z']);
// Điền chữ cố định: xh() trước (xưng hô), **…** → <b>, phần chữ qua cum() (thoát chữ + cụm không ngắt); `o` = {'{khóa}': HTML đã thoát}
const xdDien = (t, o) => { let i = 0; const s = xh(typeof t === 'function' ? t() : t).replace(/\*\*/g, () => (i++ % 2 ? '\u0003' : '\u0002'));
  return s.split(/(\{[^{}]+\})/).map(p => (o && p in o) ? o[p] : cum(p)).join('').replace(/\u0002/g, '<b>').replace(/\u0003/g, '</b>'); };
const xdGon = (ic, mau, h) => '<div class="xd-tin"><div class="xd-gon" role="status">' + icoMau(ICON[ic], mau, 16) + '<span>' + h + '</span></div></div>';
const xdCo = b => { const n = Number(b) || 0, so = v => String(v).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return n < 1048576 ? so(Math.max(1, Math.round(n / 1024))) + ' KB' : so(Math.round(n / 104857.6) / 10) + ' MB'; };   // đơn vị sau số, bỏ số 0 thừa
const xdGio = v => /^\d\d:\d\d$/.test(String(v || '')) ? String(v) : (typeof denLuc === 'function' ? denLuc(v) : gio(v));
function xdHtml(x, ds) {   // R8: x là tin xin_duyet / ket_duyet; ds = danh sách tin của cuộc (tinHtml nhận từ map)
  const C = CHU_XD, dau = x.phu.dau, l = ds || [x], cung = y => !!(y && y.phu && y.phu.dau === dau && (y.phu.loai === 'xin_duyet' || y.phu.loai === 'ket_duyet'));
  if (l.find(cung) !== x && l.includes(x)) return '';   // 01 khối / dấu: vẽ ở tin đầu tiên của dấu
  const g = (l.find(y => cung(y) && y.phu.loai === 'xin_duyet') || x).phu, cuoi = [...l].reverse().find(cung) || x;
  const ten = g.ten_congcu === 'Edit' ? C.ten_sua : g.ten_congcu === 'Write' ? C.ten_ghi : String(g.ten_congcu || ''), tep = String(g.tomtat || '');
  const o = {'{giờ}': esc(xdGio(cuoi.luc)), '{công cụ}': esc(ten), '{việc}': esc(tep)}, bo = t => ten ? t : t.replace(/ · \{công cụ\}: \{việc\}/, '');
  if (cuoi.phu.loai === 'ket_duyet') { const kq = cuoi.phu.kq;
    const [ic, mau, chu] = kq === 'cho_phep' ? ['circle-check', 'var(--dat)', C.da_cho_phep] : kq === 'tu_choi' ? ['circle-x', 'var(--phu)', C.da_tu_choi]
      : kq === 'bo_qua' ? ['circle-slash', 'var(--phu)', C.bo_qua] : ['clock-alert', 'var(--phu)', C.het_han];
    return xdGon(ic, mau, xdDien(bo(typeof chu === 'function' ? chu() : chu), o)); }
  const hm = D.xdHm && dau in D.xdHm ? D.xdHm[dau] : undefined;   // R3: 409 'cho_hanmuc' – chỉ trong bộ nhớ trang, tin vẫn "chờ" ở máy chủ
  if (hm !== undefined) return xdGon('hourglass', 'var(--xem)', xdDien(C.cho_hm, {'{giờ}': esc(xdGio(hm))}) + (ten ? xdDien(C.duoi_viec, o) : ''));
  const duoi = (/\.[^./\\]+$/.exec(tep) || [''])[0].toLowerCase(), vb = (t, ic) => '<span class="xd-canh-dong">' + icoMau(ICON[ic], 'var(--xem)', 16) + '<span>' + t + '</span></span>';
  const canh = (g.canh_bao_tep === 'trang_web' ? vb(xdDien(C.trang_web), 'triangle-alert') : g.canh_bao_tep === 'tep_lenh' ? vb(xdDien(C.tep_lenh, {'{.đuôi}': esc(duoi)}), 'triangle-alert') : '')
    + (g.canh_bao_nguon ? vb(xdDien(C.canh_nguon), 'triangle-alert') : '');
  return '<div class="xd-tin"><div class="xd-the" role="group" aria-label="' + esc(xh(C.tieude)) + '">'
    + '<div class="xd-dau">' + icoMau(ICON['shield-question'], 'var(--xem)', 20) + '<span>' + xdDien(C.tieude) + '</span><span class="xd-pill">' + xdDien(C.cho) + '</span></div>'
    + '<dl class="xd-bang"><dt>' + xdDien(C.nhan_congcu) + '</dt><dd>' + icoMau(ICON[g.ten_congcu === 'Edit' ? 'file-pen' : 'file-plus'], 'var(--phu)', 16) + esc(ten) + '</dd>'
    + '<dt>' + xdDien(C.nhan_viec) + '</dt><dd><span>' + xdDien(g.ten_congcu === 'Edit' ? C.viec_sua : C.viec_ghi, {'{tên tệp}': '<b>' + esc(tep) + '</b>'}) + '</span></dd></dl>'
    + (canh ? '<div class="xd-canh">' + canh + '</div>' : '')
    + '<div class="xd-nut"><button class="btn btn-chinh" data-xd-duyet="' + esc(x.id) + '" data-xd-cho="1">' + xdDien(C.cho_phep) + '</button>'
    + '<button class="btn btn-phu" data-xd-duyet="' + esc(x.id) + '" data-xd-cho="0">' + xdDien(C.tu_choi) + '</button>'
    + '<span class="xd-dong">' + xdDien(C.cho_dong) + '</span></div></div></div>';
}
function xdChip(x) {   // chip tệp AI tạo trong tin AI (PD85, PD83, PD84): `so` = số thứ tự trong danh sách tệp của tin (không gửi đường dẫn)
  const ds = Array.isArray(x.tep) ? x.tep : []; if (!ds.length || x.vai === 'nguoi') return ''; const C = CHU_XD;
  return '<div class="xd-tep">' + ds.map((t, i) => { const so = t.so ?? i, ten = String(t.ten || ''), web = typeof t.xem === 'boolean' ? t.xem : laTrangWeb(ten), don = t.da_don === true || t.con === false;
    const lon = web && (typeof t.qua_lon === 'boolean' ? t.qua_lon : Number(t.co) > XT_TRAN), duoi = duoiTep(ten), bang = /^\.(csv|tsv|xlsx?)$/.test(duoi);
    const loai = web ? C.loai_web : duoi.slice(1).toUpperCase();
    const phu = don ? xdDien(C.da_don) : lon ? xdDien(C.lon, {'{n}': esc(xdCo(t.co).replace(' MB', ''))})
      : loai ? xdDien(C.tep_phu, {'{loại}': esc(loai), '{dung lượng}': esc(xdCo(t.co))}) : esc(xdCo(t.co));
    return '<div class="xd-chip">' + icoMau(ICON[web ? 'globe' : bang ? 'file-spreadsheet' : 'file-text'], web ? 'var(--xanh-chu)' : bang ? 'var(--dat)' : 'var(--phu)', 18)
      + '<span class="xd-chip-ten"><b>' + esc(ten) + '</b><span class="xd-chip-phu">' + phu + '</span></span>'
      + (don ? '' : (web && !lon ? '<button class="btn btn-phu nho" data-xt-xem="' + esc(x.id) + '" data-xt-so="' + esc(so) + '" data-xt-ten="' + esc(ten) + '">'
          + icoMau(ICON.eye, 'var(--chu)', 16) + xdDien(C.xem) + '</button>' : '')
        + '<a class="btn btn-phu nho" href="' + esc(duongXt('tep', x.id, so)) + '" download>' + icoMau(ICON.download, 'var(--chu)', 16) + xdDien(C.tai) + '</a>')
      + '</div>'; }).join('') + '</div>';
}
const xdCho = ds => (ds || []).some(y => y.phu && y.phu.loai === 'xin_duyet' && ![...ds].reverse().find(z => z.phu && z.phu.dau === y.phu.dau && z.phu.loai === 'ket_duyet'));
async function duyetTin(id, cho, nut) {   // A35 POST /api/trochuyen/tin/{id}/duyet {cho_phep} → {luot_id, hoithoai_id}; lượt chạy tiếp nghe như <LUOT>
  if (S.tc === 'dang') return; const x = (D.tin || []).find(y => y.id === id); if (!x || !x.phu) return;
  if (nut) nut.disabled = true;
  try { const kq = await api('/trochuyen/tin/' + encodeURIComponent(id) + '/duyet', {cho_phep: !!cho});
    if (D.xdHm) delete D.xdHm[x.phu.dau];
    if (!kq.luot_id) { const ht = D.htId; if (ht) { await moHt(ht);   // T125-02 (CDA 6.40.1): het_han cũng có thể mở câu chờ (luot_tiep)
        if (kq.luot_tiep && typeof lbSauCho === 'function') lbSauCho(ht, kq.luot_tiep.cho_id); } return; }   // 'het_han' (R2, R3): máy chủ đã ghi tin kết quả, không chạy tiếp → vẽ lại cuộc đã lưu
    const ket = kq.tin && kq.tin.phu ? kq.tin : {id: 'xd-' + x.phu.dau, vai: 'hethong', noidung: '', trangthai: 'dung', luc: new Date().toISOString(),
      phu: {loai: 'ket_duyet', dau: x.phu.dau, kq: kq.kq || (cho ? 'cho_phep' : 'tu_choi')}};   // máy chủ đã ghi tin kết quả trước khi chạy tiếp (K1)
    const ds = [...D.tin, ket];
    veTin(ds); const b = $('#ds-tin'); if (b && typeof htmlChay === 'function') b.insertAdjacentHTML('beforeend', htmlChay()); S.tc = 'dang'; ve();
    theoLuot(kq.luot_id, ds, ghimKhoa()); }
  catch (e) { if (nut) nut.disabled = false;
    const ct = e.ct && typeof e.ct === 'object' ? e.ct : {};
    if (e.ma === 'cho_hanmuc' || ct.ma === 'cho_hanmuc') { D.xdHm = {...(D.xdHm || {}), [x.phu.dau]: ct.den || ct.den_luc || (e.d && (e.d.den || e.d.den_luc)) || ''}; veTin(D.tin, true); return; }
    bao(e.status === 409 ? xh(CHU_XD.loi_409) : cau(e.message), 'loi'); } }
// </XD>
// <P13> 0.11.0 P13 T3-06 – dòng báo đã tóm, hộp bản tóm, công tắc tự tóm ở menu ⋯ của cuộc, dòng báo bỏ lượt cũ (QĐ725 (3); CDA
// PTD-23 mục 3 (5); bản vẽ VE-P13 CDO; CPO CUM3-BOSUNG: cờ toàn hệ thống TẮT → không nút ⋯ / công tắc, không dòng "Đã tóm"; dòng báo
// bỏ lượt cũ vẫn hiện). Dữ liệu máy chủ: GET /api/trochuyen/{ma} → `nen` (công tắc cuộc), `nen_bat` (cờ); tin hệ thống
// `phu.loai = 'da_tom'` {den_luot, giu_luot}; tin AI `phu.bo_luot` {den_luot, ly_do 'tat_nen' | 'tran', loai}; GET …/bantom →
// {tom_den_luot, luc, muc (06), chi_tiet}; POST …/nen {bat} → {nen}. Chữ ở 01 chỗ (CHU_P13); nút ⋯ nhãn "Thao tác" (CHU_TC 20).
// Menu ⋯ của cuộc (QĐ439, 08 mục) chưa có trong mã: P13 chỉ dựng nút ⋯ + 01 dòng công tắc (08 mục còn lại làm ở việc riêng).
const CHU_P13 = {   // chữ TẠM VE-P13 – bảng chữ tạm mục 1i cột A; "**…**" = vế đậm (tách vế), " · " của ô tách thành mục
  N01: ['Đã tóm lượt 1–{n}', 'AI đọc bản tóm và {k} lượt gần nhất; nguyên văn vẫn lưu đủ trong cuộc.'],   // N01 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N02: 'Xem bản tóm',   // N02 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N03: 'Bản tóm lượt 1–{n}',   // N03 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N04: 'Tóm lúc {giờ} · AI dùng bản này thay cho lượt 1–{n}. Cần chi tiết thì AI mở lại nguyên văn, không đoán.',   // N04 – TAM P13-CHU – chờ anh chốt (QĐ648)
  get N05() { return ['Chủ đề, mục tiêu', 'Quyết định đã chốt', 'Số liệu', 'Tệp, mã, tên riêng', 'Việc dở, câu hỏi mở', (typeof xh === 'function' ? xh : String)('Yêu cầu của {gọi}')]; },   // N05 (mỗi lần đọc thay {gọi} theo hồ sơ – PD09) – TAM P13-CHU – chờ anh chốt (QĐ648)
  N06: ['Chưa có', '· lượt {số}', 'Đóng'],   // N06 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N07: 'Tự tóm cuộc trò chuyện dài',   // N07 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N08: ['Đang bật: tóm khi cuộc dài', 'Đang tắt: AI đọc toàn bộ'],   // N08 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N09: ['Đã tắt tự tóm cho cuộc này.', 'Đã bật lại tự tóm cho cuộc này.'],   // N09 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N10: ['AI không đọc lượt 1–{n}', ': cuộc đã vượt mức đọc tối đa khi tắt tự tóm. Nguyên văn vẫn lưu đủ trong cuộc.', 'Bật lại tự tóm'],   // N10 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N11: ['AI không đọc lượt 1–{n}', ': cuộc đã vượt mức đọc tối đa của {Công cụ}. Nguyên văn vẫn lưu đủ trong cuộc.'],   // N11 – TAM P13-CHU – chờ anh chốt (QĐ648)
  N38: 'Chi tiết giữ nguyên văn',   // N38 (tiêu đề mục máy chủ nối vào bản tóm, hiện làm mục 07 khi có) – TAM P13-CHU – chờ anh chốt (QĐ648)
};
ICON['list-collapse'] = ICON['list-collapse'] || svgLucide('list-collapse', ['m3 10 2.5-2.5L3 5', 'm3 19 2.5-2.5L3 14', 'M10 6h11', 'M10 12h11', 'M10 18h11']);   // Lucide (ISC): I3 TẠM VE-P13
ICON['triangle-alert'] = ICON['triangle-alert'] || svgLucide('triangle-alert', ['m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3', 'M12 9v4', 'M12 17h.01']);
ICON.ellipsis = ICON.ellipsis || svgLucide('ellipsis', ['<circle cx="12" cy="12" r="1" />', '<circle cx="19" cy="12" r="1" />', '<circle cx="5" cy="12" r="1" />']);
const p13Thay = (t, o) => Object.keys(o).reduce((s, k) => s.split('{' + k + '}').join(o[k]), t);
const p13HienNut = () => !!(D.nenBat && D.htId);
function p13CongCu(loai) {   // {Công cụ} N11 như R21: gói theo tên nguồn đang dùng ("Claude · Code", "ChatGPT · Codex"); khóa API theo hãng
  const l = String(loai || ''); if (l.startsWith('goi_')) return TEN_NGUON_GOI[l.slice(4)] || l;
  return (l.startsWith('khoa_') && TEN_NGUON_HANG[l.slice(5)]) || l; }
const P13_NW = /([Nn]guyên văn vẫn lưu đủ trong cuộc\.)/;   // ghi chú CDO N01: cụm này không ngắt dòng
function p13Gon(ico, mau, dam, sau, nut) {   // 01 dòng báo trong cuộc (khuôn .xd-gon P19): icon · chữ (vế đầu đậm) · nút
  const s = esc(sau).split(P13_NW).map((x, k) => k % 2 ? '<span class="nw">' + x + '</span>' : x).join('');
  return '<div class="tg-dong"><div class="tg-gon" role="status">' + icoMau(ICON[ico], mau, 16) + '<span class="tg-chu"><b>' + esc(dam) + '</b>' + s + '</span>' + (nut || '') + '</div></div>'; }
function p13DongTom(x) {   // tin hệ thống `da_tom` → N01 + nút N02; cờ TẮT → không vẽ
  if (!D.nenBat) return ''; const p = x.phu || {}, C = CHU_P13;
  return p13Gon('list-collapse', 'var(--phu)', p13Thay(C.N01[0], {n: p.den_luot}), ' · ' + p13Thay(C.N01[1], {k: hai(+p.giu_luot || 6)}),
    '<button class="btn btn-phu nho" data-p13-xem>' + icoMau(ICON.eye, 'var(--chu)', 16) + esc(C.N02) + '</button>'); }
function p13DongBo(b) {   // tin AI có `bo_luot` → N10 (có nút Bật lại tự tóm khi cuộc còn tắt) hoặc N11 (không nút)
  const C = CHU_P13, tat = b.ly_do === 'tat_nen', m = tat ? C.N10 : C.N11;
  const nut = tat && D.nenBat && !D.htNen ? '<button class="btn btn-phu nho" data-p13-batlai>' + icoMau(ICON['list-collapse'], 'var(--chu)', 16) + esc(C.N10[2]) + '</button>' : '';
  return p13Gon('triangle-alert', 'var(--xem)', p13Thay(m[0], {n: b.den_luot}), p13Thay(m[1], {'Công cụ': p13CongCu(b.loai)}), nut); }
function p13TruocHoi(ds, i) {   // dòng báo bỏ lượt cũ đặt TRƯỚC câu hỏi của lượt cuối (bản vẽ p13_tran) – chỉ 01 dòng / cuộc
  if (!Array.isArray(ds) || !(i >= 0)) return ''; let a = -1; for (let j = ds.length - 1; j >= 0; j--) if (ds[j].vai === 'ai') { a = j; break; }
  const b = a > i && ds[a].phu && ds[a].phu.bo_luot; if (!b) return '';
  for (let j = i + 1; j < a; j++) if (ds[j].vai === 'nguoi') return '';   // i phải là câu hỏi gần nhất trước tin AI cuối
  return p13DongBo(b); }
function p13HtmlHop(d) {   // hộp "Xem bản tóm": N03 · N04 · 06 mục N05 (+ N38 khi có) · mỗi ý "· lượt …" · Đóng (chỉ xem)
  const C = CHU_P13, n = d.tom_den_luot, tieu = p13Thay(C.N03, {n});
  const muc = (t, ds) => '<section class="tg-muc"><h4>' + esc(t) + '</h4>' + (ds && ds.length ? '<ul>' + ds.map(y => '<li>' + esc(y.chu)
    + (y.luot ? ' <span class="tg-l">' + esc(p13Thay(C.N06[1], {'số': y.luot})) + '</span>' : '') + '</li>').join('') + '</ul>' : '<div class="tg-rong">' + esc(C.N06[0]) + '</div>') + '</section>';
  return '<div class="hop tg-hop" role="dialog" aria-modal="true" aria-label="' + esc(tieu) + '"><div class="hop-dau">' + icoMau(ICON['list-collapse'], 'var(--chu)', 20)
    + '<b class="f1 t16 nw">' + esc(tieu) + '</b><button class="nut-ico" data-dong aria-label="' + esc(C.N06[2]) + '">' + icoMau(ICON.x, 'var(--phu)', 18) + '</button></div>'
    + '<div class="tg-ghi">' + esc(p13Thay(C.N04, {'giờ': gio(d.luc), n})) + '</div><div class="hop-than tg-than">'
    + C.N05.map((t, k) => muc(t, (d.muc || [])[k])).join('') + (d.chi_tiet && d.chi_tiet.length ? muc(C.N38, d.chi_tiet) : '')
    + '</div><div class="hop-chan"><button class="btn btn-phu" data-dong>' + esc(C.N06[2]) + '</button></div></div>'; }
function p13HtmlMenu(bat) {   // 01 dòng công tắc N07 + dòng phụ N08 theo trạng thái (mặc định bật)
  const C = CHU_P13;
  return '<button class="tg-bat" role="menuitemcheckbox" aria-checked="' + !!bat + '" data-p13-gat>' + icoMau(ICON['list-collapse'], 'var(--chu)', 16)
    + '<span class="tg-t"><span>' + esc((typeof giuCumTC === 'function' ? giuCumTC : String)(C.N07)) + '</span><span class="tg-p">' + esc(C.N08[bat ? 0 : 1]) + '</span></span>'
    + '<span class="gat-o"><input type="checkbox" tabindex="-1"' + (bat ? ' checked' : '') + '><span class="gat"></span></span></button>'; }
function p13NutTc() {   // nút ⋯ cuối hàng tên cuộc (trước cụm chuông): chỉ hiện khi cờ BẬT + đang mở 01 cuộc
  let b = $('#tc-ba'); const td = $('#tc-tieude');
  if (!b && td) { td.insertAdjacentHTML('afterend', '<button class="nut-ico tg-ba" id="tc-ba" data-p13-ba hidden aria-haspopup="menu" aria-label="' + esc(CHU_TC['20'][4])
    + '" title="' + esc(CHU_TC['20'][4]) + '">' + icoMau(ICON.ellipsis, 'var(--phu)', 18) + '</button>'); b = $('#tc-ba'); }
  if (b) b.hidden = !p13HienNut();
  if (!p13HienNut()) { const m = $('#tha-p13'); if (m) m.hidden = true; } }
function p13Menu(nut) {   // bảng thả .tha của app (khuôn menu ⋯ màn Két khóa), mép phải canh nút ⋯
  const e = $('#tha-p13') || (() => { $('#khung').insertAdjacentHTML('beforeend', '<div class="tha tg-menu" id="tha-p13" hidden role="menu"></div>'); return $('#tha-p13'); })();
  const dang = !e.hidden; dongTha(); if (dang && nut) return;
  e.innerHTML = p13HtmlMenu(D.htNen !== false); e.hidden = false;
  if (nut) { const r = nut.getBoundingClientRect(); e.style.position = 'fixed'; e.style['top'] = Math.round(r.bottom + 4) + 'px';
    e.style['left'] = S.xem === 'mb' ? '' : Math.round(Math.max(8, r.right - e.offsetWidth)) + 'px'; } }
async function p13DatNen(bat) {   // POST /api/trochuyen/{ma}/nen {bat} → {nen}; hộp báo N09; lỗi → giữ trạng thái cũ
  if (!D.htId) return;
  try { const kq = await api('/trochuyen/' + encodeURIComponent(D.htId) + '/nen', {bat: !!bat}); D.htNen = kq.nen !== false;
    bao(CHU_P13.N09[D.htNen ? 1 : 0], 'xong'); }
  catch (e) { bao(typeof cau === 'function' ? cau(e.message) : e.message, 'loi'); return; }
  const m = $('#tha-p13'); if (m && !m.hidden) m.innerHTML = p13HtmlMenu(D.htNen);
  if (D.tin) veTin(D.tin, true); }
async function p13XemTom() {   // GET /api/trochuyen/{ma}/bantom → hộp bản tóm
  if (!D.htId) return; let d;
  try { d = await api('/trochuyen/' + encodeURIComponent(D.htId) + '/bantom'); } catch (e) { bao(typeof cau === 'function' ? cau(e.message) : e.message, 'loi'); return; }
  if (d && d.tom_den_luot) p13MoHop(d); }
function p13MoHop(d) {   // vẽ + mở hộp bản tóm (lớp .lop có sẵn: bấm nền / ✕ / Đóng → dongHop)
  const h = $('#h-bantom'); if (h) h.innerHTML = p13HtmlHop(d); else if ($('#khung')) $('#khung').insertAdjacentHTML('beforeend', '<div class="lop" id="h-bantom" hidden>' + p13HtmlHop(d) + '</div>');
  mo('h-bantom'); }
async function nutP13(t, d) {   // bộ bấm của khối (màn 08)
  if ('p13Ba' in d) { p13Menu(t); return true; }
  if ('p13Gat' in d) { await p13DatNen(!(D.htNen !== false)); return true; }
  if ('p13Batlai' in d) { await p13DatNen(true); return true; }
  if ('p13Xem' in d) { await p13XemTom(); return true; }
  return false; }
// </P13>
// <DXK> 0.11.0 P21 T4-08 – thẻ đề xuất kỹ năng trong cuộc (PD112–PD114; QĐ711 (1), QĐ712, QĐ575, QĐ678; bản vẽ CDO VE704_04, Q704_kn_*;
// CDO 5.428, CDO-C4-DOICHIEU (1), (2); CPO K32-GIAO). Máy chủ ghi tin 'hethong' phu.loai 'de_xuat_kynang' {ma_dx, ma, kieu_dx, ten,
// so_loi, canh_bao, bao, so_khoi}; `xem` thêm `dxk` {trangthai, het_han, phienban} (tính khi đọc – D7); thân / trước – sau / lỗi /
// mẫu cảnh báo lấy ở A40 khi thẻ chờ lưu (D.dxk[ma_dx]). Lớp riêng tiền tố dxk- (dùng chung có chủ ý: .so-truoc-sau, .chu-an của PD40).
// F2: mọi chữ AI soạn (tên, mã, thân, mô tả, dòng lỗi, mẫu cảnh báo) qua esc() / cum() / knSeg() – không ghép thẳng vào HTML.
// Chữ: CDO Danhsach_Chu_Tam_0110 mục 1g cột A chép nguyên văn; **…** = chữ đậm; {gọi} thay tại chỗ (xdDien → xh).
const CHU_DXK = {
  K01: "Đang soạn kỹ năng…",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K02: "AI đề xuất kỹ năng mới",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K03: "AI đề xuất nâng cấp kỹ năng",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K04: "**{tên}** · mã {ma} · bản {n} → bản {n+1}",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K04b: "**{tên}** · mã {ma} · bản 1",   // TAM P21-CHU – chờ anh chốt (QĐ648) – K04 tạo mới
  K05: () => (typeof xh === 'function' ? xh : String)("Chờ {gọi} lưu"),   // TAM P21-CHU – chờ anh chốt (QĐ648) – mẫu xưng hô thay tại chỗ (QĐ598)
  K06: ["Lưu kỹ năng", "Từ chối"],   // TAM P21-CHU – chờ anh chốt (QĐ648) – nguyên văn QĐ711 (1)
  K07: ["Xem toàn văn", "Thu gọn"],   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K08: "Các phần khác giữ nguyên từng ký tự (máy đã so).",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K09: "Bản đề xuất giữ đến {giờ} ngày {ngày} (03 ngày).",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K10: "**Đã lưu kỹ năng {tên} – bản {n}.** AI dùng từ lượt sau.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K11: "**Đã từ chối đề xuất** · kỹ năng {tên} giữ bản {n}.",   // TAM P21-CHU – chờ anh chốt (QĐ648) – chỉ nâng cấp
  K11b: "**Đã từ chối đề xuất** · chưa tạo kỹ năng {tên}.",   // TAM P21-CHU – chờ anh chốt (QĐ648) – CDO K11-TAOMOI-KQ: từ chối tạo mới
  K12: "**Đề xuất đã hết hạn** (quá 03 ngày) và đã xóa · nhờ AI soạn lại nếu vẫn cần.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K13: "**Chưa lưu:** kỹ năng {tên} đã có bản {n} mới hơn từ lúc AI soạn · nhờ AI soạn lại trên bản đang dùng.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K14: "**Chưa lưu được: bản AI soạn chưa đúng khuôn ({n} lỗi).** Nhờ AI sửa theo các lỗi dưới đây.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K15: "**AI chưa soạn xong kỹ năng** (khối bị cắt) · nhờ AI soạn lại.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K16: ["Thân có đường dẫn tệp: {đường}", "Thân nhắc tệp chạy được ({đuôi})", "Thân có địa chỉ web: {tên miền}", "Đọc kỹ trước khi lưu."],   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K17: "Chỉ tài khoản Chủ lưu kỹ năng.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K18: "Đề xuất này không còn (đã lưu, đã từ chối hoặc đã xóa) · tải lại cuộc trò chuyện để xem trạng thái mới.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K20: "AI soạn {n} kỹ năng trong 01 lượt · mỗi lần nhận 01 kỹ năng: đã giữ kỹ năng đầu ({tên}), nhờ AI soạn kỹ năng còn lại ở lượt sau.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K21: "Máy đã sửa {n} lỗi khuôn: {việc} (xem ở Trước · Sau).",   // TAM P21-CHU – chờ anh chốt (QĐ648)
  K21_viec: {thieu_kieu: "thêm dòng kieu: kynang", kieu_la: "đổi dòng kieu thành kynang", thieu_ma: "thêm dòng ma: {mã}", thieu_ten: "lấy tên \"{tên}\" từ dòng # đầu thân"},   // TAM P21-CHU – chờ anh chốt (QĐ648) – CDO T408-SOAT-KQ, mục 1g dòng K21-việc: 04 mã xảy ra ở Trò chuyện
  K32: "**Chưa tạo đề xuất:** AI soạn nội dung không phải kỹ năng (vd. phụ lục, quy tắc) · nhờ AI soạn lại thành kỹ năng, hoặc tải tệp ở màn Kỹ năng, quy tắc.",   // TAM P21-CHU – chờ anh chốt (QĐ648)
};
const dxkSo = n => String(n).padStart(2, '0');   // số 1–9 trước danh từ đếm ghi 02 chữ số
const dxkNgay = iso => ngay(iso).slice(0, 5);   // "dd/mm" theo múi đã chọn (dùng ngay() có sẵn – CDA 5.5)
const dxkGon = (ic, mau, h) => '<div class="dxk-gon" role="status">' + icoMau(ICON[ic], mau, 16) + '<span>' + dxkBan(h) + '</span></div>';
const dxkBan = h => String(h).replace(/bản (\d)/g, 'bản&nbsp;$1');   // CDO T408 (3): "bản {n}" không ngắt giữa cụm (Quychuan 121, 582)
const dxkDong = (ic, mau, h) => '<div class="dxk-bao">' + icoMau(ICON[ic], mau, 16) + '<span>' + h + '</span></div>';
const laChuTk = () => D.vaiTro === 'chu';   // A41, A42 chỉ Chủ (PD22) – máy chủ vẫn chặn 403
function dxkTepChu(d) {   // toàn văn tạo mới: khối đầu tệp 05 trường (QĐ630) + thân – dựng từ A40 (chữ thô, thoát lúc vẽ)
  return ['---', 'kieu: kynang', 'ma: ' + (d.ma || ''), 'ten: ' + (d.ten || ''), 'mota: ' + (d.mota || ''), 'khinao: ' + (d.khinao || ''), '---'].join('\n')
    + '\n' + (d.than || '');
}
function dxkCanh(ds) {   // K16 – 03 câu thân + nguồn (tệp đính kèm / tra web: dùng lại D05 của P19) + câu "Đọc kỹ"
  const C = CHU_DXK.K16, mau = x => (x.mau || []).map(esc).join(', '), dong = [];
  for (const x of ds || []) {
    if (x.loai === 'duong_tep') dong.push(xdDien(C[0], {'{đường}': mau(x)}));
    else if (x.loai === 'tep_chay') dong.push(xdDien(C[1], {'{đuôi}': mau(x)}));
    else if (x.loai === 'dia_chi_web') dong.push(xdDien(C[2], {'{tên miền}': mau(x)}));
  }
  if ((ds || []).some(x => x.loai === 'tep_dinh_kem' || x.loai === 'tra_web')) dong.push(xdDien(CHU_XD.canh_nguon));
  if (!dong.length) return '';
  return '<div class="dxk-canh">' + dong.map(t => '<span class="dxk-canh-dong">' + icoMau(ICON['triangle-alert'], 'var(--xem)', 16) + '<span>' + t + '</span></span>').join('')
    + '<span class="dxk-canh-dong dxk-canh-cuoi">' + cum(C[3]) + '</span></div>';
}
function dxkSoTS(d) {   // nâng cấp: bảng Trước · Sau dùng chung PD40 (.so-truoc-sau, knSeg thoát chữ trước khi bọc ins / del); 390 xếp dọc (dxk-)
  return '<div class="so-truoc-sau dxk-so" role="table"><div class="dxk-so-dau" role="row"><span role="columnheader"></span><span role="columnheader">'
    + esc(CHU_SUA['d12b']) + '</span><span role="columnheader">' + esc(CHU_SUA['d12c']) + '</span></div>'
    + (d.so || []).map(r => '<div class="dxk-so-hang" role="row"><span class="dxk-so-ten" role="rowheader">' + esc(r.truong) + '</span>'
      + '<span class="dxk-so-o" role="cell"><span class="dxk-so-nhan">' + esc(CHU_SUA['d12b']) + '</span>' + knSeg(r.truoc) + '</span>'
      + '<span class="dxk-so-o" role="cell"><span class="dxk-so-nhan">' + esc(CHU_SUA['d12c']) + '</span>' + knSeg(r.sau) + '</span></div>').join('') + '</div>'
    + '<span class="dxk-ghi">' + cum(CHU_DXK.K08) + '</span>';
}
function dxkThe(x, d) {   // thẻ chờ lưu (bản vẽ Q704_kn_moi / nangcap / loi / nangcap_kochu)
  const C = CHU_DXK, p = x.phu, ma = p.ma_dx, moi = (d ? d.kieu_dx : p.kieu_dx) !== 'nangcap', ten = (d && d.ten) || p.ten || p.ma || '';
  const n = d && d.phienban_goc, han = (d && d.het_han) || (x.dxk && x.dxk.het_han);
  let h = '<div class="dxk-the" role="group" aria-label="' + esc(moi ? C.K02 : C.K03) + '"><div class="dxk-dau">' + icoMau(ICON['graduation-cap'], 'var(--xanh-chu)', 20)
    + '<span>' + cum(moi ? C.K02 : C.K03) + '</span><span class="dxk-pill">' + xdDien(C.K05) + '</span></div>'
    + '<div class="dxk-ten">' + dxkBan(xdDien(moi || !n ? C.K04b : C.K04, {'{tên}': esc(ten), '{ma}': esc((d && d.ma) || p.ma || ''), '{n}': esc(String(n || 1)), '{n+1}': esc(String((n || 0) + 1))})) + '</div>';
  if (!d) return h + '<div class="dxk-ghi">' + icoMau(ICON.loader, 'var(--phu)', 16) + '</div></div>';   // chờ A40
  // K21 {việc}: {mã}, {tên} lấy từ đầu tệp sau khi máy sửa (A40), thoát chữ như K04 (F2)
  const viec = (d.da_sua || []).filter(k => C.K21_viec[k]).map(k => xdDien(C.K21_viec[k], {'{mã}': esc(d.ma || ''), '{tên}': esc(d.ten || '')}));
  if ((d.da_sua || []).length && viec.length) h += '<div class="dxk-ghi">' + xdDien(C.K21, {'{n}': esc(dxkSo(d.da_sua.length)), '{việc}': viec.join(' · ')}) + '</div>';
  if (moi) { const mo = !!(D.dxkMo && D.dxkMo[ma]);
    h += '<pre class="dxk-than' + (mo ? '' : ' dxk-thu') + '">' + esc(dxkTepChu(d)) + '</pre>'
      + '<button type="button" class="dxk-mo" data-dxk-mo="' + esc(ma) + '" aria-expanded="' + mo + '">' + icoMau(ICON['chevron-down'], 'var(--xanh-chu)', 16) + esc(C.K07[mo ? 1 : 0]) + '</button>'; }   // icon có sẵn; mở → xoay 180° (CSS)
  else h += dxkSoTS(d);
  if ((d.loi || []).length) h += '<div class="dxk-loi" role="alert"><span>' + xdDien(C.K14, {'{n}': esc(dxkSo(d.loi.length))}) + '</span><ul>'
    + d.loi.map(y => '<li><span>' + esc(y.chu || '') + '</span>' + (y.cach_sua ? '<span class="dxk-ghi">' + esc(CHU_SUA['d01'] + ' ' + y.cach_sua) + '</span>' : '') + '</li>').join('') + '</ul></div>';
  h += dxkCanh(d.canh_bao);
  if (laChuTk()) h += '<div class="dxk-nut"><button type="button" class="btn btn-chinh" data-dxk-luu="' + esc(ma) + '"' + (d.duyet_duoc && !(d.loi || []).length ? '' : ' disabled') + '>' + esc(C.K06[0]) + '</button>'
    + '<button type="button" class="btn btn-phu" data-dxk-tuchoi="' + esc(ma) + '">' + esc(C.K06[1]) + '</button>'
    + (han ? '<span class="dxk-han">' + xdDien(C.K09, {'{giờ}': esc(gio(han)), '{ngày}': esc(dxkNgay(han))}) + '</span>' : '') + '</div>';
  else h += dxkDong('lock', 'var(--phu)', cum(C.K17));
  return h + '</div>';
}
function dxkHtml(x) {   // PD113: 01 thẻ / tin đề xuất; tin kết quả 'ket_dexuat_kynang' không vẽ riêng (trạng thái tính ở máy chủ – D7)
  const C = CHU_DXK, p = x.phu || {};
  if (p.loai !== 'de_xuat_kynang') return '';
  const ma = p.ma_dx || '', t = (x.dxk && x.dxk.trangthai) || (ma ? 'cho' : p.bao === 'thieu_dong' ? 'khoi_hong' : 'khong_tep'), ten = esc(p.ten || p.ma || '');
  let h;
  if (t === 'khoi_hong') h = dxkDong('triangle-alert', 'var(--xem)', xdDien(C.K15));
  else if (t === 'khong_tep') h = dxkDong('triangle-alert', 'var(--xem)', xdDien(C.K32));
  else if (t === 'da_luu') h = dxkGon('circle-check', 'var(--dat)', xdDien(C.K10, {'{tên}': ten, '{n}': esc(String(x.dxk.phienban || 1))}))
      // CDO T408 (1) – Q704_kn_daluu_1440: khối nhắc tải RIÊNG dưới K10 – icon info + QĐ645 (14) + nút "Tải bản đang dùng" cùng hàng (390 xuống dòng)
      + (p.ma ? '<div class="dxk-nhac" role="note">' + icoMau(ICON['info'], 'var(--xanh-chu)', 16) + '<span>' + cum(CHU_SUA['d14']) + '</span>'
        + '<button type="button" class="btn btn-phu nho" data-dxk-tep="' + esc(p.ma) + '">' + icoMau(ICON.download, 'var(--chu)', 16) + esc(CHU_KN_NUT.tai_ban) + '</button></div>' : '');
  // CPO KT-C4C-01 (D7): số bản giữ lấy từ máy chủ (`dxk.phienban` – tin kết quả), đọc lại cuộc vẫn đúng; tạo mới → K11b (CDO K11-TAOMOI-KQ)
  else if (t === 'tu_choi') h = dxkGon('circle-x', 'var(--phu)', p.kieu_dx === 'nangcap'
      ? xdDien(C.K11, {'{tên}': ten, '{n}': esc(String((x.dxk && x.dxk.phienban) || (D.dxk && D.dxk[ma] && D.dxk[ma].phienban_goc) || 1))})
      : xdDien(C.K11b, {'{tên}': ten}));
  else if (t === 'het_han') h = dxkGon('clock-alert', 'var(--phu)', xdDien(C.K12));
  else if (D.dxkXd && D.dxkXd[ma]) h = dxkGon('triangle-alert', 'var(--xem)', xdDien(C.K13, {'{tên}': ten, '{n}': esc(String(D.dxkXd[ma]))}));   // 409 – C6
  else { h = dxkThe(x, D.dxk && D.dxk[ma]); if (ma && !(D.dxk && D.dxk[ma])) queueMicrotask(() => dxkNap(ma)); }
  if (p.bao === 'khoi_thu_hai') h += dxkDong('info', 'var(--xanh-chu)', xdDien(C.K20, {'{n}': esc(dxkSo(p.so_khoi || 2)), '{tên}': ten}));
  if (D.dxkBao && D.dxkBao[ma] === 'K18') h += dxkDong('info', 'var(--xanh-chu)', cum(C.K18));   // CDO-C4-DOICHIEU (2)
  return '<div class="dxk-tin" data-dxk="' + esc(ma || x.id) + '">' + h + '</div>';
}
async function dxkNap(ma) {   // A40: thân / trước – sau / lỗi / cảnh báo của thẻ chờ lưu; 404 → K18, 410 → đọc lại cuộc (trạng thái hết hạn K12)
  D.dxk = D.dxk || {}; D.dxkDang = D.dxkDang || {};
  if (D.dxkDang[ma]) return; D.dxkDang[ma] = 1;
  try { D.dxk[ma] = await api('/trochuyen/de_xuat/' + encodeURIComponent(ma)); dxkVeLai(ma); }
  catch (e) { if (e.status === 404 || e.status === 410) { D.dxkBao = D.dxkBao || {}; if (e.status === 404) D.dxkBao[ma] = 'K18'; if (D.htId) await moHt(D.htId); } }
  finally { delete D.dxkDang[ma]; }
}
function dxkVeLai(ma) { const x = (D.tin || []).find(y => y.phu && y.phu.loai === 'de_xuat_kynang' && y.phu.ma_dx === ma);
  const el = document.querySelector('[data-dxk="' + ma + '"]'); if (x && el) el.outerHTML = dxkHtml(x); }
async function dxkBam(ma, viec, nut) {   // A41 Lưu / A42 Từ chối → đọc lại cuộc (trạng thái mới tính ở máy chủ); 404 K18 · 409 K13 · 410 K12 · 422 đọc lại A40
  if (nut) nut.disabled = true; D.dxkBao = D.dxkBao || {}; D.dxkXd = D.dxkXd || {};
  try { await api('/trochuyen/de_xuat/' + encodeURIComponent(ma) + '/' + viec, {}); delete D.dxkBao[ma]; if (D.htId) await moHt(D.htId); return; }
  catch (e) {
    if (e.status === 404) { D.dxkBao[ma] = 'K18'; if (D.htId) await moHt(D.htId); return; }
    if (e.status === 410) { if (D.htId) await moHt(D.htId); return; }
    if (e.status === 409) { const m = /bản (\d+)/.exec(String(e.message || '')); D.dxkXd[ma] = m ? Number(m[1]) : 1; dxkVeLai(ma); return; }
    if (e.status === 422) { if (D.dxk) delete D.dxk[ma]; dxkVeLai(ma); return; }
    bao(cau(e.message), 'loi');
  }
  if (nut) nut.disabled = false;
}
// PD112: lúc chữ chạy dần ẩn khối `igm360-kynang` (cả khi chưa có dấu đóng, cả dòng mở đang gõ dở) – thay bằng 01 dòng K01 (dấu \u0004)
const DXK_NHAN = 'igm360-kynang';
function dxkAnChay(s) {
  let r = String(s).replace(/(^|\n)[ ]{0,3}(`{3,})[ \t]*igm360-kynang[ \t]*(?:\r?\n[\s\S]*?(?:\r?\n[ ]{0,3}\2`*[ \t]*(?=\r?\n|$)|$)|$)/g, '$1\n\n\u0004\n\n');
  const m = /(^|\n)[ ]{0,3}`{3,}[ \t]*([a-z0-9-]*)$/.exec(r);   // dòng mở đang gõ dở ở cuối: nhãn là đầu của igm360-kynang → ẩn
  if (m && DXK_NHAN.startsWith(m[2])) r = r.slice(0, m.index) + m[1];
  return r;
}
const dxkDongChay = () => '<p class="dxk-dang">' + icoMau(ICON.loader, 'var(--phu)', 16) + '<span>' + cum(CHU_DXK.K01) + '</span></p>';
// </DXK>
// <P14> 0.11.0 P14 cụm ⑤b T5-05 (PD47, PD48; QĐ685 + Bổ sung QĐ685: 20 / lần, `limit = số đang hiện + 1`, lề 120 px; chữ
// "Tải thêm" QĐ698 S32 F05-7 – CDO T505-CHU-KQ). Danh sách cuộc: máy chủ trả `gioihan − 1` cuộc + `con_nua` (dòng dò); dòng canh
// cuối + IntersectionObserver tự tải 20 cuộc kế; trình duyệt không có IntersectionObserver → dòng cuối là nút "Tải thêm".
// Tin trong cuộc: cuộn lên đầu vùng tin → 30 tin cũ hơn theo con trỏ mã tin đầu (`truoc`), bù `scrollTop` giữ tin đang xem.
const CHU_P14 = {taiThem: "Tải thêm"};   // QĐ698 (Bangdulieu GD1 S32 F05-7)
const P14 = {so: 20, con: false, dang: false, quanSat: null, tinCu: false, dangTin: false};
const P14_TRANG = 20, P14_TIN = 30, P14_LE = '120px';
async function napDsHt() {   // gioihan = số đang hiện + 1; tải lại (sau lượt, sau thao tác) giữ số đang hiện + chỗ cuộn cột
  const ds = await api('/trochuyen?gioihan=' + (P14.so + 1) + (P14.nhom ? '&nhom=' + encodeURIComponent(P14.nhom) : ''));   // 2b: lọc thư mục ở máy chủ
  D.ht = ds.hoithoai || []; D.htDem = {luu: ds.so_luutru || 0, xoa: ds.so_daxoa || 0};
  P14.con = !!ds.con_nua && D.ht.length >= P14.so;   // KT-0110-C5B-01 (CDA mục 20 K2): máy chủ trả ít hơn số xin → thôi gọi
  if ('nen_bat' in ds) D.nenBat = !!ds.nen_bat;
  const c = $('#ds-ht'), y = c ? c.scrollTop : 0; veDsHt(); if (c) c.scrollTop = y; p14Canh(); return ds; }
const p14HtmlCanh = (con = P14.con) => !con ? '' : typeof IntersectionObserver === 'function'
  ? '<div class="ht-canh" data-ht-them aria-hidden="true"></div>'
  : '<button type="button" class="ht-them" data-ht-them>' + esc(CHU_P14.taiThem) + '</button>';
function p14Canh() {   // gắn IntersectionObserver cho dòng canh (vùng cuộn của cột nếu cột cuộn riêng, không thì màn hình)
  if (P14.quanSat) { P14.quanSat.disconnect(); P14.quanSat = null; }
  const el = document.querySelector('#ds-ht [data-ht-them]'); if (!el || typeof IntersectionObserver !== 'function') return;
  const c = $('#ds-ht'), goc = c && c.scrollHeight > c.clientHeight ? c : null;
  P14.quanSat = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) p14Them(); }, {root: goc, rootMargin: P14_LE});
  P14.quanSat.observe(el); }
async function p14Them() {   // 20 cuộc kế; lỗi → giữ số cũ (lần sau thử lại)
  if (P14.xem) {   // K3 (CPO KT-C5B-01-TL): mục Đã lưu trữ / Đã xóa cũng "số đang hiện + 1" (Bổ sung QĐ685)
    if (P14.dang || !P14.conXem) return; P14.dang = true; P14.soXem += P14_TRANG;
    try { await p14NapXem(); veDsHt(); } catch (e) { P14.soXem -= P14_TRANG; if (e.status !== 401) bao(cau(e.message), 'loi'); } finally { P14.dang = false; }
    return; }
  if (P14.dang || !P14.con) return; P14.dang = true; P14.so += P14_TRANG;
  try { await napDsHt(); } catch (e) { P14.so -= P14_TRANG; if (e.status !== 401) bao(cau(e.message), 'loi'); } finally { P14.dang = false; } }
async function p14TinCu(gioihan) {   // PD48: 30 tin cũ hơn tin đầu đang hiện; cuộc đổi giữa chừng → bỏ kết quả; T9-03a nhảy tới ghim: 200 / lần
  const id = D.htId; if (P14.dangTin || !P14.tinCu || !id || !(D.tin || []).length) return; P14.dangTin = true;
  try { const d = await api('/trochuyen/' + encodeURIComponent(id) + '?truoc=' + encodeURIComponent(D.tin[0].id) + '&gioihan=' + (gioihan || P14_TIN));
    if (D.htId !== id) return;
    const c = vungCuon(), k = $('#ds-tin'), neo = k && k.firstElementChild, moi = d.tinnhan || [], ds = [...moi, ...D.tin];
    P14.tinCu = !!d.con_cu;
    if (neo) {   // M17: chèn tin cũ lên đầu, GIỮ nút cũ; bù theo vị trí thật của tin đang đứng đầu (lệch ≤ 1 px)
      const t0 = neo.getBoundingClientRect().top; D.tin = ds; k.insertAdjacentHTML('afterbegin', moi.map((x, i) => tinHtml(x, i, ds)).join(''));
      if (c) c.scrollTop += neo.getBoundingClientRect().top - t0; }
    else { const h0 = c ? c.scrollHeight : 0, y0 = c ? c.scrollTop : 0; veTin(ds, true); if (c) c.scrollTop = y0 + (c.scrollHeight - h0); } }
  catch (e) { if (e.status !== 401) bao(cau(e.message), 'loi'); } finally { P14.dangTin = false; } }
document.addEventListener('click', ev => { if (ev.target.closest && ev.target.closest('button[data-ht-them]')) p14Them(); });
function p14CuonTin(ev) {   // cuộn lên đầu vùng tin (cách đầu < 120 px) → tải tin cũ
  if (!P14.tinCu || P14.dangTin) return; const c = vungCuon();
  if (c && (ev.target === c || (c === document.scrollingElement && ev.target === document)) && c.scrollTop < 120) p14TinCu(); }
document.addEventListener('scroll', p14CuonTin, true);
// ---- T5-06 phần 2a (PD50; QĐ433, QĐ438, QĐ448 bản vẽ TC_menu / TC_xoa / TC_doiten). Chữ: QĐ455 (CHU_TC '3', '4') + QĐ208 (số # ở
// chú thích) + TẠM P14-01…P14-03 (Danhsach_Chu_Tam_0110 mục 1k – QĐ648). Menu ⋯ = 01 hộp nổi role=menu ở mọi khổ (390 cũng nổi –
// QĐ448, 0 tấm trượt), neo theo nút ⋯ / điểm bấm, trọn trong cửa sổ. "Chia sẻ link" ẩn tới P15 (CDO-C5-DOICHIEU (3)). N07 / N08
// (công tắc tự tóm của cuộc) chỉ khi cờ NEN_BAT bật, đặt sau "Lưu trữ", trước "Xóa" (CDO 5.4xx).
const CHU_P14B = {
  boGhim: "Bỏ ghim",   // QĐ208 #11
  lenTren: "Lên trên", xuongDuoi: "Xuống dưới",   // QĐ208 #13, #14 (sắp thứ tự ghim)
  daDoc: "Đánh dấu đã đọc",   // QĐ208 #34
  chamChua: "Trả lời chưa đọc",   // QĐ208 #33 – nhãn rê chấm xanh trên dòng chưa đọc (bản vẽ TC_chuadoc)
  them: "Thêm thao tác",   // QĐ208 #37 – nhãn nút ⋯
  tenDai: "Tên quá dài",   // QĐ208 #18
  huy: "Hủy",   // QĐ208 #19 (dấu kiểu mới QĐ297)
  daXoa: "Đã chuyển vào mục Đã xóa.", layLaiXong: "Đã lấy lại cuộc trò chuyện.",   // QĐ208 #27 (dấu kiểu mới QĐ297)
  duaLai: "Đưa trở lại", layLai: "Lấy lại",   // QĐ208 #31, #26
  daLuu: "Đã lưu trữ cuộc trò chuyện.",   // TAM P14-01 – chờ anh chốt (QĐ648)
  duaLaiXong: "Đã đưa cuộc trò chuyện trở lại danh sách.",   // TAM P14-02 – chờ anh chốt (QĐ648)
  loi: "Chưa làm được: {việc}. Thử lại sau ít phút.",   // TAM P14-03 – chờ anh chốt (QĐ648)
};
const P14_VAI = {nguoi: 'Người dùng', ai: 'Trợ lý'};   // QĐ702 (S35): nhãn vai khi xuất .md
ICON['pin-off'] = ICON['pin-off'] || svgLucide('pin-off', ['M12 17v5', 'M15 9.34V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H7.89', 'm2 2 20 20',
  'M9 9v1.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h11']);   // Lucide (ISC) – từ điển 5.17 (QĐ571)
ICON.mail = ICON.mail || svgLucide('mail', ['<rect width="20" height="16" x="2" y="4" rx="2" />', 'm22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7']);
ICON['mail-open'] = ICON['mail-open'] || svgLucide('mail-open', ['M21.2 8.4c.5.38.8.97.8 1.6v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V10a2 2 0 0 1 .8-1.6l8-6a2 2 0 0 1 2.4 0l8 6Z',
  'm22 10-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 10']);
ICON['archive-restore'] = ICON['archive-restore'] || svgLucide('archive-restore', ['<rect width="20" height="5" x="2" y="3" rx="1" />',
  'M4 8v11a2 2 0 0 0 2 2h2', 'M20 8v11a2 2 0 0 1-2 2h-2', 'm9 15 3-3 3 3', 'M12 12v9']);
ICON['arrow-down'] = ICON['arrow-down'] || svgLucide('arrow-down', ['M12 5v14', 'm19 12-7 7-7-7']);
ICON.folder = ICON.folder || svgLucide('folder', ['M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z']);   // QĐ448 (CDO T506-ICON-KQ)
const p14Dong = ma => (D.ht || []).find(x => x.id === ma) || (P14.dsXem || []).find(x => x.id === ma) || null;
function p14Muc(x) {   // [khóa, icon, chữ] theo trạng thái dòng; null = vạch ngăn
  const C = CHU_TC['3'], P = CHU_P14B;
  if (P14.xem === 'luutru') return [['duaLai', 'archive-restore', P.duaLai], null, ['xoa', 'trash-2', C[7]]];
  if (P14.xem === 'daxoa') return [['layLai', 'archive-restore', P.layLai], null, ['xoaVinhVien', 'trash-2', CHU_P14F.xvv]];   // QĐ727 T5-07
  return [...(x.ghim_luc ? [['boGhim', 'pin-off', P.boGhim], ['lenTren', 'arrow-up', P.lenTren], ['xuongDuoi', 'arrow-down', P.xuongDuoi]] : [['ghim', 'pin', C[0]]]),
    ['thuMuc', 'folder', C[1]], ['doiTen', 'pencil', C[2]], ['chiaSe', 'link', C[3]], ['xuat', 'file-down', C[4]],   // P15 T6-03: bỏ ẩn "Chia sẻ link"
    x.chua_doc ? ['daDoc', 'mail-open', P.daDoc] : ['chuaDoc', 'mail', C[5]], ['luuTru', 'archive', C[6]], null, ['xoa', 'trash-2', C[7]]]; }
const p14HtmlNen = x => { const bat = x.nen !== false;   // N07 + N08 (khuôn công tắc T3-06), áp cho cuộc của dòng
  return '<button type="button" class="tg-bat" role="menuitemcheckbox" aria-checked="' + bat + '" tabindex="-1" data-p14="nen" data-p14-ma="' + esc(x.id) + '">'
    + icoMau(ICON['list-collapse'], 'var(--chu)', 16) + '<span class="tg-t"><span>' + esc((typeof giuCumTC === 'function' ? giuCumTC : String)(CHU_P13.N07)) + '</span><span class="tg-p">' + esc(CHU_P13.N08[bat ? 0 : 1])
    + '</span></span><span class="gat-o"><input type="checkbox" tabindex="-1"' + (bat ? ' checked' : '') + '><span class="gat"></span></span></button>'; };
function p14HtmlMenu(x) {
  const muc = m => m ? '<button type="button" class="tha-muc' + (m[0] === 'xoa' || m[0] === 'xoaVinhVien' ? ' ht-xoa' : '') + '" role="menuitem" tabindex="-1" data-p14="' + m[0]
      + '" data-p14-ma="' + esc(x.id) + '"' + (m[0] === 'thuMuc' ? ' aria-haspopup="menu"' : '') + '>'
      + icoMau(ICON[m[1]], m[0] === 'xoa' || m[0] === 'xoaVinhVien' ? 'var(--canh)' : 'var(--chu)', 16) + '<span>' + esc(m[2].replace(' ▸', '')) + '</span>'   // bản vẽ TC_menu: mũi tên menu con canh phải
      + (m[0] === 'thuMuc' ? '<i class="ht-con">' + icoMau(ICON['chevron-right'], 'var(--phu)', 14) + '</i>' : '') + '</button>' : '<div class="ht-vach" role="separator"></div>';
  const ds = p14Muc(x).map(muc);
  if (D.nenBat && !P14.xem) ds.splice(ds.lastIndexOf('<div class="ht-vach" role="separator"></div>'), 0, p14HtmlNen(x));
  return '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_P14B.them) + '">' + ds.join('') + '</div>'; }
function p14ViTri(r, w, h, mw, mh) {   // mép phải menu canh mép phải nút; thiếu chỗ dưới → mở lên trên; luôn cách mép cửa sổ ≥ 8
  let top = r.bottom + 4; if (top + mh > h - 8) top = r['top'] - 4 - mh;
  return {left: Math.round(Math.min(Math.max(8, r.right - mw), w - 8 - mw)), top: Math.round(Math.min(Math.max(8, top), h - 8 - mh))}; }
const p14Nut = () => (P14.nut && P14.nut.isConnected) ? P14.nut   // KT-0110-C5B-03: danh sách vẽ lại lúc menu mở → tìm lại nút ⋯ theo mã
  : document.querySelector('#ds-ht [data-ht-ba="' + CSS.escape(P14.menu || '') + '"]');
function p14MoMenu(nut, ma, diem, ve) {   // ve: quay lại menu chính từ menu con (KT-04, PD50) – không đóng như bấm lại nút ⋯
  const x = p14Dong(ma); if (!x) return;
  const e = $('#tha-ht') || (() => { $('#khung').insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-ht" hidden></div>'); return $('#tha-ht'); })();
  const dang = !e.hidden && P14.menu === ma; dongTha(); if (dang && !diem && !ve) return;
  e.innerHTML = p14HtmlMenu(x); e.hidden = false; P14.menu = ma; P14.nut = nut; delete e.dataset.con;
  const hang = document.querySelector('#ds-ht [data-ht-hang="' + CSS.escape(ma) + '"]'); if (hang) hang.classList.add('mo');   // TC_menu: hàng đang mở menu tô nền, ⋯ viền
  const r = diem ? {left: diem.x, right: diem.x, top: diem.y, bottom: diem.y} : nut.getBoundingClientRect(), v = p14ViTri(r, innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  e.style.position = 'fixed'; e.style.right = 'auto'; e.style['left'] = v['left'] + 'px'; e.style['top'] = v['top'] + 'px';
  const dau = e.querySelector('[role^="menuitem"]'); if (dau) dau.focus(); }
const p14Viec = khoa => { const m = p14Muc({}).concat([['boGhim', '', CHU_P14B.boGhim], ['daDoc', '', CHU_P14B.daDoc], ['nen', '', CHU_P13.N07],
    ['vaoNhom', '', CHU_TC['3'][1]], ['taoNhom', '', CHU_TC['2'][2]], ['xoaVinhVien', '', CHU_P14F.xvv], ['doiIcon', '', CHU_M6IC.doiIcon]]).find(y => y && y[0] === khoa);
  return m ? m[2].replace(' ▸', '').toLowerCase() : khoa; };
async function p14Lam(khoa, f) {   // lỗi → P14-03 (role=alert qua bao 'loi'); 401 → trang đăng nhập tự xử lý
  try { await f(); return true; } catch (e) { if (e.status !== 401) bao(CHU_P14B.loi.replace('{việc}', p14Viec(khoa)), 'loi'); return false; } }
const p14Duong = (ma, duoi) => '/trochuyen/' + encodeURIComponent(ma) + '/' + duoi;
async function p14Ghim(ma, buoc) {   // ↑ / ↓ trong nhóm ĐÃ GHIM → A06 thứ tự mới
  const ds = (D.ht || []).filter(x => x.ghim_luc).map(x => x.id), i = ds.indexOf(ma), j = i + buoc;
  if (i < 0 || j < 0 || j >= ds.length) return; [ds[i], ds[j]] = [ds[j], ds[i]]; await api('/trochuyen/ghim_thutu', {ma: ds}); }
function p14Md(td, ds, luc) {   // T10 QA: # tiêu đề · 01 dòng giờ xuất · ## nhãn vai + nội dung (0 tin hệ thống, 0 khối ẩn)
  return '# ' + td + '\n\n' + gio(luc) + ' ' + ngay(luc) + '\n\n' + ds.filter(x => P14_VAI[x.vai] && !(x.phu && /de_xuat|ket_dexuat|da_tom/.test(x.phu.loai || '')))
    .map(x => [x, boKhoiAn(x.noidung || '').trim()]).filter(([, c]) => c).map(([x, c]) => '## ' + P14_VAI[x.vai] + '\n\n' + c + '\n').join('\n'); }
async function p14XuatMd(ma) {   // tải đủ mọi trang tin rồi lưu tệp .md ở trình duyệt
  let d = await api('/trochuyen/' + encodeURIComponent(ma) + '?gioihan=200'); const td = d.tieude || '', ds = d.tinnhan || [];
  while (d.con_cu && ds.length) { d = await api('/trochuyen/' + encodeURIComponent(ma) + '?truoc=' + encodeURIComponent(ds[0].id) + '&gioihan=200'); ds.unshift(...(d.tinnhan || [])); }
  const a = document.createElement('a'), u = URL.createObjectURL(new Blob([p14Md(td, ds, new Date().toISOString())], {type: 'text/markdown;charset=utf-8'}));
  const ten = (td.replace(/[\\/:*?"<>|\u0000-\u001f]+/g, ' ').trim().slice(0, 80) || 'hoi-thoai') + '.md'; a.href = u; a.download = ten; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(u), 1000); return ten; }   // T8-07 /export: trả tên tệp cho câu F17b
function p14HenDoc(ma) {   // PD50: mở cuộc chưa đọc → sau 400 ms (vẫn đang mở cuộc đó) đánh dấu đã đọc
  clearTimeout(P14.henDoc); const x = p14Dong(ma); if (!x || !x.chua_doc) return;
  P14.henDoc = setTimeout(async () => { if (D.htId !== ma) return;
    try { await api(p14Duong(ma, 'doc'), {doc: true}); x.chua_doc = false; veDsHt(); } catch (e) { /* lần mở sau đánh dấu lại */ } }, 400); }
function p14DoiTen(ma) {   // TC_doiten: ô nhập tại hàng (≤ 120), Enter lưu · Esc bỏ · rời ô lưu
  const h = document.querySelector('#ds-ht [data-ht-hang="' + CSS.escape(ma) + '"]'), x = p14Dong(ma); if (!h || !x) return;
  h.classList.add('sua'); h.innerHTML = icoMau(ICON['message-square'], 'var(--phu)', 16) + '<input class="ht-ten" maxlength="120" aria-label="' + esc(CHU_TC['3'][2]) + '">';
  const o = h.querySelector('input'); o.value = x.tieude || ''; o.focus(); o.select(); let xong = false;
  const luu = async huy => { if (xong) return; xong = true; const v = o.value.trim();
    if (huy || !v || v === x.tieude) { veDsHt(); return; }
    if (v.length > 120) { bao(CHU_P14B.tenDai, 'loi'); veDsHt(); return; }
    if (await p14Lam('doiTen', () => api(p14Duong(ma, 'ten'), {tieude: v}))) { if (D.htId === ma) $('#tc-tieude').textContent = v; await napDsHt(); } else veDsHt(); };
  o.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); luu(false); } else if (ev.key === 'Escape') { ev.preventDefault(); luu(true); } });
  o.addEventListener('blur', () => luu(false)); }
function p14HopXoa(x) {   // TC_xoa: Hủy · Lưu trữ · Xóa (hộp trong trang, 0 confirm())
  const C = CHU_TC['4'], h = '<div class="hop" role="dialog" aria-modal="true" aria-labelledby="p14x-t"><div class="hop-dau">' + icoMau(ICON['trash-2'], 'var(--chu)', 18)
    + '<b id="p14x-t" class="f1">' + esc(C[0]) + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_TC['20'][6]) + '">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>'
    + '<div class="hop-than t13">' + esc(C[1].replace('{tên}', x.tieude || '')) + '</div><div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_P14B.huy) + '</button>'
    + '<button type="button" class="btn btn-phu" data-p14="luuTru" data-p14-ma="' + esc(x.id) + '">' + icoMau(ICON.archive, 'var(--chu)', 16) + esc(CHU_TC['3'][6]) + '</button>'
    + '<button type="button" class="btn btn-chinh" data-p14="xoaThat" data-p14-ma="' + esc(x.id) + '">' + icoMau(ICON['trash-2'], 'currentColor', 16) + esc(CHU_TC['3'][7]) + '</button></div></div>';
  const e = $('#h-p14xoa'); if (e) e.innerHTML = h; else $('#khung').insertAdjacentHTML('beforeend', '<div class="lop" id="h-p14xoa" hidden>' + h + '</div>');
  mo('h-p14xoa'); const n = $('#h-p14xoa .hop-chan [data-dong]'); if (n) n.focus(); }   // CDO T507-SOAT (4): tiêu điểm vào "Hủy" (WCAG 2.4.3)
function p14VeNutHop() {   // CDO T507-SOAT (5): Esc đóng hộp xóa → tiêu điểm về nút đã mở hộp (mục menu đã đóng → nút ⋯ của dòng)
  const n = (P14.veNut && P14.veNut.isConnected && P14.veNut.offsetParent !== null) ? P14.veNut   // mục menu ⋯ đã đóng (ẩn) → nút ⋯ của dòng
    : document.querySelector('#ds-ht [data-ht-ba="' + CSS.escape(P14.veMa || '') + '"]'); if (!n) return;
  if (n.offsetParent === null) { const d = n.closest('[data-ht-hang]'), b = d && d.querySelector('.ht'); if (b) b.focus(); }   // CDO 40a70ef (5): ⋯ mục Đã xóa ẩn tới khi dòng :focus-within (QĐ726)
  n.focus(); }
document.addEventListener('keydown', ev => {   // đăng ký TRƯỚC bộ Esc chung (cuối tệp) – như P15 (CDO T603 (5))
  const h = $('#h-p14xoa'); if (ev.key !== 'Escape' || !h || h.hidden) return; ev.preventDefault(); dongHop(); p14VeNutHop(); });
document.addEventListener('click', ev => {   // CPO SUA-C56 (3): "Hủy" / ✕ hộp xóa → tiêu điểm về nút đã mở hộp như Esc (WCAG 2.4.3)
  if (ev.target.closest && ev.target.closest('#h-p14xoa [data-dong]')) setTimeout(p14VeNutHop, 0); });
async function nutP14(t, d) {   // bộ bấm của khối (màn 08)
  if ('htBa' in d) { p14MoMenu(t, d.htBa); return true; }
  if ('p14Vds' in d) { p14MbDs(true); veDsHt(); return true; }   // điện thoại: về màn danh sách
  if ('p14Loc' in d) { p14MoLoc(t); return true; }
  if ('p14Taonhom' in d) { p14TaoNhom(null); return true; }
  if ('p14Xem' in d) { if (await p14Lam(d.p14Xem === 'luutru' ? 'luuTru' : 'xoa', async () => { P14.xem = d.p14Xem; P14.soXem = P14_TRANG; await p14NapXem(); })) veDsHt(); else P14.xem = ''; return true; }
  if ('p14Ve' in d) { P14.xem = ''; P14.dsXem = null; veDsHt(); await napDsHt(); return true; }
  if ('p14Nhom' in d) { P14.nhom = P14.nhom === d.p14Nhom ? null : d.p14Nhom; P14.so = P14_TRANG; await napDsHt(); return true; }   // bấm lại thư mục đang chọn → bỏ lọc
  if (!('p14' in d)) return false;
  const k = d.p14, ma = d.p14Ma, x = p14Dong(ma) || {id: ma, tieude: ''};
  if (k === 'thuMuc') { p14MenuCon(); return true; }
  dongTha();
  const tai = async () => { if (P14.xem && typeof p14NapXem === 'function') await p14NapXem(); await napDsHt(); };
  if (k === 'ghim' || k === 'boGhim') { if (await p14Lam(k, () => api(p14Duong(ma, 'ghim'), {ghim: k === 'ghim'}))) await napDsHt(); }
  else if (k === 'lenTren' || k === 'xuongDuoi') { if (await p14Lam(k, () => p14Ghim(ma, k === 'lenTren' ? -1 : 1))) await napDsHt(); }
  else if (k === 'doiTen') p14DoiTen(ma);
  else if (k === 'chiaSe' && typeof p15Mo === 'function') await p15Mo(ma);   // P15 T6-03: hộp chia sẻ
  else if (k === 'xuat') await p14Lam(k, () => p14XuatMd(ma));
  else if (k === 'chuaDoc' || k === 'daDoc') { if (await p14Lam(k, () => api(p14Duong(ma, 'doc'), {doc: k === 'daDoc'}))) await napDsHt(); }
  else if (k === 'nen') { let kq; if (await p14Lam(k, async () => { kq = await api(p14Duong(ma, 'nen'), {bat: x.nen === false}); })) {
      x.nen = kq.nen !== false; if (ma === D.htId) { D.htNen = x.nen; if (D.tin) veTin(D.tin, true); } bao(CHU_P13.N09[x.nen ? 1 : 0], 'xong'); await napDsHt(); } }
  else if (k === 'xoa') { P14.veNut = t; P14.veMa = ma; p14HopXoa(x); }
  else if (k === 'xoaVinhVien') { P14.veNut = t; P14.veMa = ma; p14HopXvv(x); }   // QĐ727 T5-07: hộp hỏi trước, 0 confirm()
  else if (k === 'xoaVinhVienThat') {   // 409 đang chạy AI → câu máy chủ; lỗi khác → P14-03
    let loi409 = null;
    const ok = await p14Lam('xoaVinhVien', async () => { try { await api(p14Duong(ma, 'trangthai'), {viec: 'xoa_vinh_vien'}); } catch (e) { if (e.status === 409) { loi409 = e; return; } throw e; } });
    dongHop(); if (loi409) { bao(cau(loi409.message), 'loi'); return true; }
    if (ok) { bao(CHU_P14F.xong, 'xong'); await tai(); if (ma === D.htId) { const m = document.querySelector('[data-tc-moi]'); if (m) m.click(); } } }
  else if (k === 'veMenu') p14MoMenu(p14Nut(), ma, null, true);
  else if (k === 'vaoNhom') { if (await p14Lam(k, () => api(p14Duong(ma, 'nhom'), {nhom_id: d.p14NhomMoi || null}))) { await p14NapNhom(); await napDsHt();
    if (ma === D.htId && typeof khnChip === 'function') khnChip(d.p14NhomMoi || null); } }   // T121b-06: chip theo thư mục mới
  else if (k === 'taoNhom') p14TaoNhom(ma);
  else if (k === 'loc') { P14.nhom = d.p14NhomMoi || null; P14.so = P14_TRANG; await napDsHt(); }
  else if (k === 'luuTru' || k === 'xoaThat' || k === 'duaLai' || k === 'layLai') {
    const viec = {luuTru: 'luutru', xoaThat: 'xoa', duaLai: 'dua_lai', layLai: 'khoi_phuc'}[k];
    let loi410 = null;
    const ok = await p14Lam(k === 'xoaThat' ? 'xoa' : k, async () => { try { await api(p14Duong(ma, 'trangthai'), {viec}); } catch (e) { if (e.status === 410) { loi410 = e; return; } throw e; } });
    dongHop(); if (loi410) { bao(cau(loi410.message), 'loi'); await tai(); return true; }
    if (ok) { bao({luuTru: CHU_P14B.daLuu, xoaThat: CHU_P14B.daXoa, duaLai: CHU_P14B.duaLaiXong, layLai: CHU_P14B.layLaiXong}[k], 'xong');
      await tai(); if (ma === D.htId) await moHt(ma); } }
  else return false;
  return true; }
document.addEventListener('keydown', ev => {   // menu ⋯: ↑ ↓ Home End, → mở menu con, ← quay lại, Esc trả con trỏ về nút ⋯, Tab đóng
  const m = $('#tha-ht'); if (!m || m.hidden || !m.contains(document.activeElement)) return;
  const ds = [...m.querySelectorAll('[role^="menuitem"]')], i = ds.indexOf(document.activeElement), den = k => { ev.preventDefault(); ds[(k + ds.length) % ds.length].focus(); };
  if (ev.key === 'ArrowDown') den(i + 1); else if (ev.key === 'ArrowUp') den(i - 1); else if (ev.key === 'Home') den(0); else if (ev.key === 'End') den(ds.length - 1);
  else if (ev.key === 'Escape') { ev.preventDefault(); dongTha(); const n = p14Nut(); if (n && n.focus) n.focus(); }
  else if (ev.key === 'Tab') dongTha();
  else if (ev.key === 'ArrowRight' && document.activeElement.dataset.p14 === 'thuMuc' && typeof p14MenuCon === 'function') { ev.preventDefault(); p14MenuCon(document.activeElement); }
  else if (ev.key === 'ArrowLeft' && m.dataset.con) { ev.preventDefault(); p14MoMenu(p14Nut(), P14.menu, null, true); } });
document.addEventListener('contextmenu', ev => {   // chuột phải trên dòng → menu ⋯ tại điểm bấm
  const h = ev.target.closest && ev.target.closest('#ds-ht [data-ht-hang]'); if (!h || h.classList.contains('sua')) return;
  ev.preventDefault(); p14MoMenu(h.querySelector('[data-ht-ba]'), h.dataset.htHang, {x: ev.clientX, y: ev.clientY}); });
document.addEventListener('pointerdown', ev => {   // nhấn giữ 550 ms (cảm ứng) → menu ⋯
  P14.giuXong = false; const h = ev.target.closest && ev.target.closest('#ds-ht [data-ht-hang]'); clearTimeout(P14.giu); if (!h || ev.pointerType === 'mouse' || h.classList.contains('sua')) return;
  P14.giu = setTimeout(() => { P14.giuXong = true; p14MoMenu(h.querySelector('[data-ht-ba]'), h.dataset.htHang, {x: ev.clientX, y: ev.clientY}); }, 550); });
['pointerup', 'pointercancel'].forEach(k => document.addEventListener(k, () => clearTimeout(P14.giu)));
document.addEventListener('click', ev => {   // KT-05 (PD50): giữ 550 ms đã mở menu → cú bấm sinh ra khi thả tay không mở cuộc
  if (!P14.giuXong) return; P14.giuXong = false; ev.preventDefault(); ev.stopImmediatePropagation(); }, true);
// ---- T5-06 phần 2b thư mục (QĐ448 bản vẽ TC_thumuc; QA BDK-C5 (c) lọc ở MÁY CHỦ `nhom=`; A09; chữ QĐ455 CHU_TC '2', QĐ698 chua_xep,
// "THƯ MỤC" theo bản vẽ đã duyệt QĐ448). Bấm thư mục / chọn ở ô lọc → chỉ cuộc của thư mục đó; "Tất cả" bỏ lọc (QĐ857).
const CHU_P14C = {nhomTieu: "THƯ MỤC"};   // bản vẽ TC_thumuc_1440 / 390 (QĐ448)
async function p14NapNhom() { try { D.nhom = (await api('/nhomtc')).nhom || []; } catch (e) { D.nhom = D.nhom || []; } }
const p14TenNhom = id => ((D.nhom || []).find(n => n.id === id) || {}).ten;
const p14HtmlLoc = () => '<button type="button" class="tc-loc-nut" data-p14-loc aria-haspopup="menu"><span>' + esc((P14.nhom && p14TenNhom(P14.nhom)) || CHU_TC['2'][0]) + '</span>'
  + icoMau(ICON['chevron-down'], 'var(--phu)', 16) + '</button><button type="button" class="nut-ico tc-loc-tm" data-p14-taonhom aria-label="' + esc(CHU_TC['2'][2])
  + '" title="' + esc(CHU_TC['2'][2]) + '">' + icoMau(ICON.folder, 'var(--phu)', 18) + '</button>';
// QĐ851: 28 icon thư mục (bảng chọn "Đổi icon" ở khối KHO); hàng thư mục vẽ icon đã chọn
const M6_ICON = [['store', 'Shop'], ['package', 'Hàng hóa'], ['boxes', 'Combo'], ['barcode', 'Mã vạch'], ['warehouse', 'Kho'], ['truck', 'Nhà cung cấp'],
  ['network', 'Kênh bán'], ['building-2', 'Công ty'], ['users', 'Nhân viên'], ['map-pin', 'Khu vực'], ['graduation-cap', 'Kỹ năng'], ['workflow', 'Quy trình'],
  ['goal', 'Kế hoạch'], ['target', 'Mục tiêu'], ['circle-dollar-sign', 'Dòng tiền'], ['banknote', 'Sổ quỹ'], ['wallet', 'Lương'], ['landmark', 'Ngân hàng'],
  ['receipt', 'Hóa đơn'], ['calendar', 'Kỳ'], ['file-spreadsheet', 'Bảng tính'], ['file-text', 'Văn bản'], ['database', 'Dữ liệu'], ['server', 'Máy chủ'],
  ['brain-circuit', 'AI'], ['globe', 'Trang web'], ['messages-square', 'Kênh nhắn'], ['wrench', 'Công cụ']];   // T6-11 (QĐ854) (tên = nghĩa ở từ điển icon 5.17; graduation-cap = Kỹ năng theo QĐ643 – CPO 12/12)
const m6IcNhom = ic => ICON[M6_ICON.some(x => x[0] === ic) ? ic : 'folder'];   // icon hàng thư mục: chỉ 28 icon của bảng, còn lại folder
const p14HtmlNhom = () => !(D.nhom || []).length || P14.xem ? '' : '<div class="nhom-ht">' + esc(CHU_P14C.nhomTieu) + '</div>' + D.nhom.map(n =>
  '<div class="ht-hang xem khn-tm"><button type="button" class="ht ht-nhom' + (P14.nhom === n.id ? ' on' : '') + '" data-p14-nhom="' + esc(n.id) + '">' + icoMau(m6IcNhom(n.icon), 'var(--phu)', 16)   // QĐ851: icon đã chọn
  + '<span>' + esc(n.ten) + '</span>' + (n.ghim_luc ? '<span class="ht-ghim" role="img" aria-label="' + esc(CHU_TC['12'][0]) + '" title="' + esc(CHU_TC['12'][0]) + '">'
    + icoMau(ICON.pin, 'var(--xanh-chu)', 14) + '</span>' : '')   // QĐ834 (như mã gốc): dấu ghim sau tên, luôn hiện – giải thích thứ tự danh sách
  + '<span class="ht-so">' + esc(String(n.so || 0).padStart(2, '0')) + '</span></button>'
  + '<button type="button" class="nut-ico ht-ba" data-khn-tm="' + esc(n.id) + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">'   // T121b-06 T2: menu ⋯ thư mục → "Tài liệu"
  + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button></div>').join('');
function p14HtmlCon(x) {   // menu con "Chuyển vào thư mục ▸": ← về menu chính · các thư mục (thư mục đang ở được đánh dấu) · ra khỏi thư mục (CHU_TC.chua_xep) · Tạo thư mục
  const ten = CHU_TC['3'][1].replace(' ▸', ''), muc = (k, ic, chu, them = '') => '<button type="button" class="tha-muc" data-p14="' + k + '" data-p14-ma="' + esc(x.id) + '"'
    + them + ' tabindex="-1">' + icoMau(ICON[ic], 'var(--chu)', 16) + '<span>' + esc(chu) + '</span></button>';
  return '<div class="ht-menu-ds" role="menu" aria-label="' + esc(ten) + '">' + muc('veMenu', 'chevron-left', ten, ' role="menuitem"') + '<div class="ht-vach" role="separator"></div>'
    + (D.nhom || []).map(n => muc('vaoNhom', 'folder', n.ten, ' data-p14-nhom-moi="' + esc(n.id) + '" role="menuitemradio" aria-checked="' + (x.nhom_id === n.id) + '"'
      + ' title="' + esc(n.ten) + '" aria-label="' + esc(n.ten) + '"')).join('')   // T125-00: tên dài cắt "…", tên đủ ở title + aria-label
    + muc('vaoNhom', 'folder', CHU_TC.chua_xep, ' data-p14-nhom-moi="" role="menuitemradio" aria-checked="' + !x.nhom_id + '"')
    + '<div class="ht-vach" role="separator"></div>' + muc('taoNhom', 'plus', CHU_TC['2'][2], ' role="menuitem"') + '</div>'; }
function p14MenuCon() { const e = $('#tha-ht'), x = p14Dong(P14.menu); if (!e || !x) return;
  e.innerHTML = p14HtmlCon(x); e.dataset.con = '1';
  const n = p14Nut(), v = p14ViTri(n ? n.getBoundingClientRect() : {left: 8, right: 8, top: 8, bottom: 8}, innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  e.style['left'] = v['left'] + 'px'; e.style['top'] = v['top'] + 'px'; const dau = e.querySelector('[role^="menuitem"]'); if (dau) dau.focus(); }
function p14MoLoc(nut) {   // ô "Tất cả ▾" (QĐ857): Tất cả · từng thư mục (đang chọn được đánh dấu)
  const e = $('#tha-ht') || (() => { $('#khung').insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-ht" hidden></div>'); return $('#tha-ht'); })();
  const dang = !e.hidden && P14.menu === '#loc'; dongTha(); if (dang) return;
  const muc = (id, ic, chu) => '<button type="button" class="tha-muc" role="menuitemradio" aria-checked="' + ((P14.nhom || '') === id) + '" tabindex="-1" data-p14="loc" data-p14-nhom-moi="'
    + esc(id) + '" title="' + esc(chu) + '" aria-label="' + esc(chu) + '">' + icoMau(ICON[ic], 'var(--chu)', 16)   // T125-00: tên dài cắt "…", tên đủ ở title + aria-label
    + '<span>' + esc(chu) + '</span></button>';
  e.innerHTML = '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_TC['2'][0]) + '">' + muc('', 'messages-square', CHU_TC['2'][0])
    + (D.nhom || []).map(n => muc(n.id, 'folder', n.ten)).join('') + '</div>';
  e.hidden = false; P14.menu = '#loc'; P14.nut = nut; delete e.dataset.con;
  const r = nut.getBoundingClientRect(), v = p14ViTri({left: r.left, right: r.left + e.offsetWidth, top: r['top'], bottom: r.bottom}, innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  e.style.position = 'fixed'; e.style.right = 'auto'; e.style['left'] = v['left'] + 'px'; e.style['top'] = v['top'] + 'px'; const dau = e.querySelector('[role^="menuitem"]'); if (dau) dau.focus(); }
function p14VeLoc() { let e = $('#tc-loc'); if (!e) { const t = $('#tc-tim'); if (!t) return; t.insertAdjacentHTML('beforebegin', '<div class="tc-loc" id="tc-loc"></div>'); e = $('#tc-loc'); }
  e.innerHTML = p14HtmlLoc(); e.hidden = !!P14.xem; }
function p14TaoNhom(ma) {   // nút thư mục / "Tạo thư mục": ô nhập tên ở đầu danh sách (≤ 80); Enter tạo (rồi chuyển cuộc `ma` vào nếu có) · Esc bỏ
  const c = $('#ds-ht'); if (!c) return; dongTha(); c.insertAdjacentHTML('afterbegin', '<div class="ht-hang sua" id="p14-taonhom">' + icoMau(ICON.folder, 'var(--phu)', 16)
    + '<input class="ht-ten" maxlength="80" aria-label="' + esc(CHU_TC['2'][2]) + '"></div>');
  const o = $('#p14-taonhom input'); o.focus(); let xong = false;
  const luu = async huy => { if (xong) return; xong = true; const v = o.value.trim();
    if (huy || !v) { veDsHt(); return; }
    let nh; if (await p14Lam('taoNhom', async () => { nh = (await api('/nhomtc', {ten: v})).nhom; if (ma && nh) await api(p14Duong(ma, 'nhom'), {nhom_id: nh.id}); })) { await p14NapNhom(); await napDsHt(); if (ma && nh && ma === D.htId && typeof khnChip === 'function') khnChip(nh.id); } else veDsHt(); };
  o.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); luu(false); } else if (ev.key === 'Escape') { ev.preventDefault(); luu(true); } });
  o.addEventListener('blur', () => luu(false)); }
// ---- T5-06 phần 2c (QA BDK-C5 (d), (e); bản vẽ TC_xoa – hàng chân; TẠM `74.Banve_Luutru_Daxoa` – HC-01, HC-02): hàng chân "Đã lưu trữ NN" /
// "Đã xóa · 30 ngày NN", màn Đã lưu trữ / Đã xóa (danh sách đủ ở máy chủ `trangthai=`), cuộc đã xóa chỉ đọc (khối HC02-1 thay ô nhập).
const CHU_P14D = {
  quayLai: "Quay lại danh sách",   // TAM HC01-1 – chờ anh chốt (QĐ648)
  tuXoa: "Quá 30 ngày phần mềm tự xóa hẳn",   // QĐ208 #25 (dấu kiểu mới QĐ297)
  conNgay: "Còn {nn} ngày",   // QĐ208 #24
  rongXoa: "Chưa có cuộc trò chuyện đã xóa", rongLuu: "Chưa có cuộc trò chuyện lưu trữ",   // QĐ208 #28, #32
  khoaXoa: "**Cuộc trò chuyện đã xóa** · còn {nn} ngày. Lấy lại để hỏi tiếp.",   // TAM HC02-1 – chờ anh chốt (QĐ648)
};
const CHU_P14F = {   // QĐ727 T5-07 "Xóa vĩnh viễn" (CDO T507-CHU-TL; bản vẽ 74.Banve_Luutru_Daxoa/2.Anh_T507); bố cục 02 chỗ ĐÃ DUYỆT QĐ735, chữ còn TẠM
  xvv: "Xóa vĩnh viễn",   // TAM T507-1 – chờ anh chốt (QĐ648)
  hoiTieu: "Xóa vĩnh viễn?",   // TAM T507-2 – chờ anh chốt (QĐ648)
  hoiCau: "\"{tên}\" bị xóa hẳn khỏi máy chủ ngay, không chờ đủ 30 ngày. Không lấy lại được.",   // TAM T507-3 – chờ anh chốt (QĐ648)
  xong: "Đã xóa vĩnh viễn cuộc trò chuyện.",   // TAM T507-5 – chờ anh chốt (QĐ648); 02 nút hộp: Hủy · Xóa vĩnh viễn (TAM T507-4)
};
function p14HopXvv(x) {   // hộp hỏi kiểu TC_xoa (0 confirm()): icon trash-2 · Xóa vĩnh viễn? · câu T507-3 · Hủy · Xóa vĩnh viễn (nút chính)
  const F = CHU_P14F, h = '<div class="hop" role="dialog" aria-modal="true" aria-labelledby="p14v-t"><div class="hop-dau">' + icoMau(ICON['trash-2'], 'var(--chu)', 18)
    + '<b id="p14v-t" class="f1">' + esc(F.hoiTieu) + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_TC['20'][6]) + '">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>'
    + '<div class="hop-than t13">' + esc(F.hoiCau.replace('{tên}', x.tieude || '')) + '</div><div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_P14B.huy) + '</button>'
    + '<button type="button" class="btn btn-chinh" data-p14="xoaVinhVienThat" data-p14-ma="' + esc(x.id) + '">' + icoMau(ICON['trash-2'], 'currentColor', 16) + esc(F.xvv) + '</button></div></div>';
  const e = $('#h-p14xoa'); if (e) e.innerHTML = h; else { const k = $('#khung'); if (!k) return; k.insertAdjacentHTML('beforeend', '<div class="lop" id="h-p14xoa" hidden>' + h + '</div>'); }
  mo('h-p14xoa'); const n = $('#h-p14xoa .hop-chan [data-dong]'); if (n) n.focus(); }   // CDO T507-SOAT (4): không lấy lại được → tiêu điểm vào "Hủy"
const p14Hai = n => String(n).padStart(2, '0');
const p14ConNgay = (iso, bay) => Math.max(0, Math.ceil((30 * 86400e3 - ((bay ?? Date.now()) - Date.parse(iso || ''))) / 86400e3));
const p14HtmlChan = () => { const C = CHU_TC['4b'], dm = D.htDem || {luu: 0, xoa: 0};
  const dong = (k, ic, chu, n) => '<button type="button" class="ht ht-chan" data-p14-xem="' + k + '">' + icoMau(ICON[ic], 'var(--phu)', 16) + '<span>' + esc(chu) + '</span><span class="ht-so">' + p14Hai(n || 0) + '</span></button>';
  return dong('luutru', 'archive', C[0], dm.luu) + dong('daxoa', 'trash-2', C[1] + ' · ' + C[2], dm.xoa); };
function p14HtmlXem(bay) {
  const C = CHU_TC['4b'], P = CHU_P14D, luu = P14.xem === 'luutru', ds = P14.dsXem || [];
  let h = '<div class="ht-xem-dau"><button type="button" class="nut-ico" data-p14-ve aria-label="' + esc(P.quayLai) + '" title="' + esc(P.quayLai) + '">' + icoMau(ICON['chevron-left'], 'var(--chu)', 16)
    + '</button><b>' + esc(luu ? C[0] : C[1] + ' · ' + C[2]) + '</b><span class="ht-so">'
    + p14Hai(Math.max(ds.length, ((D.htDem || {})[luu ? 'luu' : 'xoa']) || 0)) + '</span></div>';   // K3: số = tổng máy chủ (danh sách tải theo trang)
  if (!luu) h += '<div class="ht-xem-ghi">' + icoMau(ICON['info'], 'var(--phu)', 14) + '<span>' + esc(P.tuXoa) + '</span></div>';
  if (!ds.length) return h + '<div class="t12 phu ht-rong">' + esc(luu ? P.rongLuu : P.rongXoa) + '</div>';
  return h + ds.map(x => '<div class="ht-hang xem' + (x.id === D.htId ? ' on' : '') + '" data-ht-hang="' + esc(x.id) + '"><button type="button" class="ht' + (x.id === D.htId ? ' on' : '') + '" data-ht="' + esc(x.id) + '">'   // HC-01-DO-2: ngày đứng chỗ ⋯
    + icoMau(ICON[luu ? 'archive' : 'trash-2'], 'var(--phu)', 16) + '<span>' + esc(x.tieude) + '</span><span class="ht-so">'
    + esc(luu ? ngay(x.luutru_luc || '').slice(0, 5) : P.conNgay.replace('{nn}', p14Hai(p14ConNgay(x.xoa_luc, bay)))) + '</span></button>'
    + '<button type="button" class="nut-ico ht-ba" data-ht-ba="' + esc(x.id) + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">'
    + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button></div>').join('') + p14HtmlCanh(P14.conXem); }
const p14HtmlKhoaXoa = (x, bay) => '<div class="tc-daxoa" id="tc-daxoa">' + icoMau(ICON['trash-2'], 'var(--phu)', 16) + '<span>'
  + CHU_P14D.khoaXoa.replace('{nn}', p14Hai(p14ConNgay(x.xoa_luc, bay))).split('**').map((t, i) => i % 2 ? '<b>' + esc(t) + '</b>' : esc(t)).join('') + '</span>'
  + '<button type="button" class="btn btn-phu p14-xvv" data-p14="xoaVinhVien" data-p14-ma="' + esc(x.id) + '">' + icoMau(ICON['trash-2'], 'var(--canh)', 16) + esc(CHU_P14F.xvv) + '</button>'   // QĐ727 T5-07: nút phụ đứng trước "Lấy lại"
  + '<button type="button" class="btn btn-chinh" data-p14="layLai" data-p14-ma="' + esc(x.id) + '">' + icoMau(ICON['archive-restore'], 'currentColor', 16) + esc(CHU_P14B.layLai) + '</button></div>';
async function p14NapXem() {   // K3 (CPO KT-C5B-01-TL, Bổ sung QĐ685 "mọi trang cùng cấu trúc"): `số đang hiện + 1`, thôi gọi khi trả ít hơn số xin
  if (!P14.xem) return; P14.soXem = P14.soXem || P14_TRANG; const ds = await api('/trochuyen?gioihan=' + (P14.soXem + 1) + '&trangthai=' + P14.xem);
  P14.dsXem = ds.hoithoai || []; D.htDem = {luu: ds.so_luutru || 0, xoa: ds.so_daxoa || 0}; P14.conXem = !!ds.con_nua && P14.dsXem.length >= P14.soXem; }
function p14VeDs() {   // màn Đã lưu trữ / Đã xóa thay danh sách chính (ô lọc, ô tìm, hàng chân ẩn)
  const t = $('#tc-tim'), l = $('#tc-loc'), c = $('#tc-chan'); if (t) t.hidden = !!P14.xem; if (l) l.hidden = !!P14.xem; if (c) c.hidden = !!P14.xem;
  if (!P14.xem) return false; $('#ds-ht').innerHTML = p14HtmlXem(); p14Canh(); p14VeChan(); return true; }   // CDO T507-SOAT (3): hàng chân ẩn cũng vẽ lại số mới
function p14VeChan() { let e = $('#tc-chan'); if (!e) { const d = $('#ds-ht'); if (!d) return; d.insertAdjacentHTML('afterend', '<div class="tc-chan" id="tc-chan"></div>'); e = $('#tc-chan'); }
  e.innerHTML = p14HtmlChan(); e.hidden = !!P14.xem; }
function p14KhoaNhap(d) {   // cuộc đã xóa: khối HC02-1 + nút Lấy lại thay ô nhập (chỉ đọc – TẠM HC-02)
  const day = $('.tc-day'); if (!day) return; const k = $('#tc-daxoa'); if (k) k.remove();
  day.classList.toggle('daxoa', !!(d && d.trangthai === 'daxoa')); if (d && d.trangthai === 'daxoa') day.insertAdjacentHTML('afterbegin', p14HtmlKhoaXoa(d)); }
// ---- T5-06 phần 2d – ô tìm (PD49; A03; QĐ687; chữ QĐ208 #06, #07): tìm ở MÁY CHỦ trong mọi cuộc của mình (kể cả lưu trữ – nhãn),
// chờ 280 ms sau phím cuối (T10 QA); ô rỗng → danh sách thường. Bấm kết quả → mở cuộc.
const CHU_P14E = {dangTim: "Đang tìm", khongThay: "Không tìm thấy"};   // QĐ208 #06, #07
const P14_CHO_TIM = 280;
P14.oTim = () => $('#tc-tim input');
function p14GoTim() { clearTimeout(P14.henTim); const o = P14.oTim(), q = ((o && o.value) || '').trim(); P14.tim = q; P14.ketTim = null;
  if (!q) { veDsHt(); return; }
  $('#ds-ht').innerHTML = '<div class="t12 phu ht-rong" role="status">' + esc(CHU_P14E.dangTim) + '</div>';
  P14.henTim = setTimeout(async () => { try { const kq = await api('/trochuyen/tim?q=' + encodeURIComponent(q)); if (P14.tim !== q) return;
    P14.ketTim = kq; $('#ds-ht').innerHTML = p14HtmlTim(kq); } catch (e) { if (e.status !== 401) bao(cau(e.message), 'loi'); } }, P14_CHO_TIM); }
const p14HtmlTim = kq => !(kq.ketqua || []).length ? '<div class="t12 phu ht-rong" role="status">' + esc(CHU_P14E.khongThay) + '</div>'
  : kq.ketqua.map(r => '<button type="button" class="ht ht-tim" data-ht="' + esc(r.hoithoai_id) + '">' + ICON['message-square'] + '<span class="ht-tim-chu"><span class="ht-tim-dau"><b>'
    + esc(r.tieude) + '</b>' + (r.luutru ? '<span class="ht-nhan">' + esc(CHU_TC['4b'][0]) + '</span>' : '') + '</span><span class="ht-doan">' + esc(r.doan) + '</span></span></button>').join('');
// ---- T5-06 điện thoại (CPO C5B-390-TL; bản vẽ QĐ448 TC_menu_390, TC_thaotac_390; lớp vẽ dòng 253 – CDO C5B-390-CDO-KQ): vào Trò chuyện
// AI = màn danh sách (ô lọc, ô tìm, thư mục, nhóm ngày, hàng chân); bấm 01 cuộc / Trò chuyện mới → màn cuộc; nút `message-square` trái tên
// cuộc (nhãn đọc "Danh sách cuộc trò chuyện" – CHU_TC '20'[5], QĐ455) → về danh sách; vùng bấm ≥ 44 (Quychuan 5.19). Máy tính không đổi.
function p14MbDs(bat) { P14.mbDs = !!bat; const p = $('#p08'); if (p) p.classList.toggle('ds-mb', P14.mbDs);
  if (!P14.mbDs && typeof onCaoLai === 'function') onCaoLai();
  if (P14.mbDs && $('#app.mb')) window.scrollTo({top: 0, behavior: 'instant'});   // 0.11.0 sửa 390 (CPO QD747-T707 b): từ màn cuộc đã cuộn về danh sách → trang về đầu ngay (cuộn mượt bị ngắt khi vẽ lại danh sách, kẹt 60), nút Trò chuyện mới không nằm dưới thanh trên
  const td = $('#tc-tieude'); if (!$('#tc-vds') && td) td.insertAdjacentHTML('beforebegin', '<button type="button" class="nut-ico tc-vds" id="tc-vds" data-p14-vds aria-label="'
    + esc(CHU_TC['20'][5]) + '" title="' + esc(CHU_TC['20'][5]) + '">' + icoMau(ICON['message-square'], 'var(--chu)', 20) + '</button>'); }
const p14HtmlDong = x => '<div class="ht-hang' + (x.id === D.htId ? ' on' : '') + (P14.menu === x.id && $('#tha-ht') && !$('#tha-ht').hidden ? ' mo' : '')
  + '" data-ht-hang="' + esc(x.id) + '"><button type="button" class="ht' + (x.id === D.htId ? ' on' : '')
  + (x.chua_doc ? ' chua' : '') + '" data-ht="' + esc(x.id) + '">' + (x.ghim_luc ? icoMau(ICON.pin, 'var(--phu)', 16) : ICON['message-square']) + '<span>' + esc(x.tieude) + '</span>'
  + (x.chua_doc ? '<i class="ht-cham" role="img" aria-label="' + esc(CHU_P14B.chamChua) + '" title="' + esc(CHU_P14B.chamChua) + '"></i>' : '') + '</button>'   // TC_chuadoc: chấm xanh 08 px cuối hàng
  + '<button type="button" class="nut-ico ht-ba" data-ht-ba="' + esc(x.id) + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">'
  + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button></div>';
// </P14>
// <P15> 0.11.0 P15 cụm ⑥b T6-03 (PD53; QĐ439; QĐ448 bản vẽ TC_chiase / TC_dslink / TC_thuhoi; chữ QĐ455 dòng 3, 3b, 3c + TẠM
// P15-04…14 – Danhsach_Chu_Tam_0110 mục 1l). Mã QR: QĐ730 (anh "Chọn B" 01/12 08:12) – bản vẽ TẠM CDO 77.Banve_QR_Chiase, chữ TẠM
// P15-01…03, mã lấy từ GET /api/chiase/{mã}/qr lúc bấm (CPO QD730-HOI-TL). 0 nhãn trạng thái cuộc (HC-07). Đường A19–A22 (⑥a).
// Mở hộp từ menu ⋯ "Chia sẻ link": cuộc đã có link đang sống → hiện link đó (KHÔNG dời mốc); chưa có → A19 tạo. "Cập nhật tới tin
// mới nhất" = A19 (dời mốc, giữ mã). Thu hồi luôn qua hộp hỏi lại trong trang (0 hộp xác nhận của trình duyệt).
const CHU_P15 = {
  sua: "Sửa tên, địa chỉ",   // TAM P15-04 – chờ anh chốt (QĐ648)
  tenLink: "Tên link", diaChi: "Địa chỉ link", goiY: "Từ 03 đến 64 ký tự.",   // TAM P15-05 – chờ anh chốt (QĐ648)
  daChep: "Đã chép link.",   // TAM P15-08 – chờ anh chốt (QĐ648)
  daCapNhat: "Đã cập nhật link tới tin mới nhất.",   // TAM P15-09 – chờ anh chốt (QĐ648)
  daThuHoi: "Đã thu hồi link.",   // TAM P15-10 – chờ anh chốt (QĐ648)
  daLuu: "Đã lưu tên, địa chỉ link.",   // TAM P15-11 – chờ anh chốt (QĐ648)
  dangTao: "Đang tạo link…",   // TAM P15-12 – chờ anh chốt (QĐ648)
  rong: "Chưa có link nào đang chia sẻ.",   // TAM P15-13 – chờ anh chốt (QĐ648)
  luu: "Lưu",   // chữ có sẵn (nút Lưu ở Thông số, Múi giờ)
  qr: "Mã QR",   // TAM P15-01 – chờ anh chốt (QĐ648, HC-10)
  qrTieu: "Mã QR của link", qrGiai: "Quét bằng camera điện thoại để mở cuộc trò chuyện.",   // TAM P15-02 – chờ anh chốt (QĐ648, HC-10)
  taiQr: "Tải ảnh QR",   // TAM P15-03 – chờ anh chốt (QĐ648, HC-10)
  nhanXoa: "Đã xóa · link tạm ẩn",   // TAM P15-16 – chờ anh chốt (QĐ648); QĐ732, bản vẽ 79.Banve_Nhan_Link
  nhanLuu: "Đã lưu trữ",   // TAM P15-17 – chờ anh chốt (QĐ648); QĐ732
};
ICON['qr-code'] = ICON['qr-code'] || svgLucide('qr-code', ['<rect width="5" height="5" x="3" y="3" rx="1" />', '<rect width="5" height="5" x="16" y="3" rx="1" />', '<rect width="5" height="5" x="3" y="16" rx="1" />', 'M21 16h-3a2 2 0 0 0-2 2v3', 'M21 21v.01', 'M12 7v3a2 2 0 0 1-2 2H7', 'M3 12h.01', 'M12 3h.01', 'M12 16v.01', 'M16 12h1', 'M21 12v.01', 'M12 21v-1']);   // Lucide 0.460.0 (ISC) – I4 TẠM (CDO 77.Banve_QR_Chiase/0.Bandung/qr-code_lucide.svg)
const P15 = {ds: null};
const p15Url = x => location.origin + x.duongdan;
const p15Tim = ma => (P15.ds || []).find(x => x.ma_lienket === ma);
const p15Nut = (cls, k, ma, ic, chu, nhan) => '<button type="button" class="' + cls + '" data-p15="' + k + '"' + (ma ? ' data-p15-ma="' + esc(ma) + '"' : '')
  + (nhan ? ' aria-label="' + esc(nhan) + '" title="' + esc(nhan) + '"' : '') + '>' + (ic ? icoMau(ICON[ic], cls.includes('btn-chinh') ? 'currentColor' : 'var(--chu)', 16) : '')
  + (chu ? esc(chu) : '') + '</button>';
const p15NutQr = (cls, ma, chu) => p15Nut(cls, 'qr', ma, 'qr-code', chu, chu ? '' : CHU_P15.qr).replace('<button ', '<button aria-expanded="false" ');   // bấm → mở / đóng khối mã
const p15HtmlQr = (ma, svg) => '<div class="p15-qr" role="group" aria-label="' + esc(CHU_P15.qrTieu) + '"><div class="p15-qr-ma">' + svg + '</div>'   // ô mã nền trắng 148 (390: 124)
  + '<div class="p15-qr-chu"><b>' + esc(CHU_P15.qrTieu) + '</b><span>' + esc((typeof giuCumTC === 'function' ? giuCumTC : String)(CHU_P15.qrGiai)) + '</span>' + p15Nut('btn btn-phu', 'taiQr', ma, 'download', CHU_P15.taiQr) + '</div></div>';
const p15Mo1 = (u, cls, nhan, chu) => '<a class="' + cls + '" href="' + esc(u) + '" target="_blank" rel="noopener noreferrer"' + (nhan ? ' aria-label="' + esc(nhan)
  + '" title="' + esc(nhan) + '"' : '') + '>' + icoMau(ICON['external-link'], 'var(--chu)', 16) + (chu ? esc(chu) : '') + '</a>';
const p15Dau = (ic, tieu, them = '') => '<div class="hop p15-hop" role="dialog" aria-modal="true" aria-labelledby="p15-t"><div class="hop-dau">'
  + icoMau(ICON[ic], 'var(--chu)', 18) + '<div class="p15-tieu"><b id="p15-t">' + esc(tieu) + '</b>' + them + '</div><button type="button" class="nut-ico" data-dong aria-label="'
  + esc(CHU_TC['20'][6]) + '">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>';
function p15HtmlHop(x) {   // TC_chiase: câu giải thích · ô link · Chép link · Mở xem · Cập nhật tới tin mới nhất · Thu hồi link · Quản lý →
  const C = CHU_TC['3b'];
  const h = p15Dau('link', C[0]) + '<div class="hop-than t13"><p class="p15-giai">' + esc(C[1]) + '</p>';
  if (!x) return h + '<p class="phu">' + esc(CHU_P15.dangTao) + '</p></div></div>';
  const u = p15Url(x);
  return h + '<input class="p15-o" type="text" readonly value="' + esc(u) + '" aria-label="' + esc(C[0]) + '">'
    + '<div class="p15-nhom"><div class="p15-hang">' + p15Nut('btn btn-chinh', 'chep', x.ma_lienket, 'copy', C[2]) + p15Mo1(u, 'btn btn-phu', '', C[3]) + p15NutQr('btn btn-phu p15-qr-nut', x.ma_lienket, CHU_P15.qr) + '</div>'
    + '<div class="p15-hang">' + p15Nut('btn btn-phu', 'capNhat', x.hoithoai_id, 'refresh-cw', C[4]) + p15Nut('btn btn-phu p15-thu', 'thuHoi', x.ma_lienket, '', C[5]) + '</div></div>'   // .p15-nhom: 390 lưới 02 cột (CDO QR390-VE)
    + '<button type="button" class="p15-ds" data-p15="ds">' + esc(C[6]) + '</button></div></div>'; }
const p15NhanTt = x => x.trangthai_cuoc === 'daxoa' ? '<span class="p15-tt xoa">' + esc(CHU_P15.nhanXoa) + '</span>'   // QĐ732: nhãn trạng thái cuộc
  : x.trangthai_cuoc === 'luutru' ? '<span class="p15-tt">' + esc(CHU_P15.nhanLuu) + '</span>' : '';
function p15HtmlDs(ds) {   // TC_dslink: tiêu đề + số link (cụm số không tách) · câu cảnh báo · mỗi dòng tên, giờ tạo, lượt xem + 04 nút
  const C = CHU_TC['3c'], B = CHU_TC['3b'];
  let h = p15Dau('link', C[2], '<span class="p15-so">· ' + esc(C[3].replace('{nn}', p14Hai(ds.length))) + '</span>')
    + '<div class="hop-than t13"><div class="p15-canh">' + icoMau(ICON['circle-alert'], 'var(--xem)', 16) + '<span>' + esc(C[4]) + '</span></div>';
  if (!ds.length) return h + '<p class="phu p15-rong">' + esc(CHU_P15.rong) + '</p></div></div>';
  h += ds.map(x => { const xem = x.luotxem ? C[6].replace('{nn}', p14Hai(x.luotxem)) + ' · ' + C[7].replace('{nn}', p14Hai(x.luotxem_7ngay || 0)) : C[8];
    return '<div class="p15-dong">' + icoMau(ICON['message-square'], 'var(--phu)', 16) + '<div class="p15-chu">'
      + '<span class="p15-ten-hang"><b>' + esc(x.nhan || '') + '</b>' + p15NhanTt(x) + '</span><span>'
      + esc(C[5].replace('{giờ}', luc(x.tao_luc)) + ' · ' + xem) + '</span></div><div class="p15-nut">' + p15Nut('nut-ico p15-ico', 'chep', x.ma_lienket, 'copy', '', B[2])
      + p15Mo1(p15Url(x), 'nut-ico p15-ico', B[3], '') + p15NutQr('nut-ico p15-ico p15-qr-nut', x.ma_lienket, '') + p15Nut('nut-ico p15-ico', 'sua', x.ma_lienket, 'pencil', '', CHU_P15.sua)
      + p15Nut('btn btn-phu p15-thu', 'thuHoi', x.ma_lienket, '', C[9]) + '</div></div>'; }).join('');
  return h + '</div></div>'; }
const p15HtmlThuHoi = x => p15Dau('link', CHU_TC['3c'][0]) + '<div class="hop-than t13">' + esc(CHU_TC['3c'][1].replace('{tên}', x.nhan || '')) + '</div>'   // TC_thuhoi
  + '<div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_P14B.huy) + '</button>'
  + p15Nut('btn btn-chinh', 'thuHoiThat', x.ma_lienket, '', CHU_TC['3b'][5]) + '</div></div>';
const p15HtmlSua = x => p15Dau('pencil', CHU_P15.sua) + '<div class="hop-than t13">'   // TẠM P15-04, P15-05 (bản vẽ chưa vẽ – CDO mục 1l)
  + '<label class="p15-nhan">' + esc(CHU_P15.tenLink) + '<input class="p15-o" id="p15-nhan" maxlength="120" value="' + esc(x.nhan || '') + '"></label>'
  + '<label class="p15-nhan">' + esc(CHU_P15.diaChi) + '<input class="p15-o" id="p15-dc" maxlength="64" value="'
  + esc(x.duongdan === '/s/' + x.ma_lienket ? '' : String(x.duongdan || '').slice(3)) + '"><span class="phu t12">' + esc(CHU_P15.goiY) + '</span></label></div>'
  + '<div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_P14B.huy) + '</button>' + p15Nut('btn btn-chinh', 'luu', x.ma_lienket, '', CHU_P15.luu) + '</div></div>';
function p15Hop(html, tieuDiem) {   // 01 lớp hộp `#h-p15` dùng chung cho hộp chia sẻ / Quản lý link / thu hồi / sửa
  const e = $('#h-p15'), k = $('#khung'); if (!e && !k) return;
  if (e) e.innerHTML = html; else k.insertAdjacentHTML('beforeend', '<div class="lop" id="h-p15" hidden>' + html + '</div>');
  mo('h-p15'); const n = tieuDiem && $('#h-p15 ' + tieuDiem); if (n) n.focus(); }
async function p15NapDs() { P15.ds = (await api('/chiase')).ds || []; }
async function p15MoDs() { await p15NapDs(); p15Hop(p15HtmlDs(P15.ds), P15.ds.length ? '[data-p15="chep"]' : '[data-dong]'); }   // CDO T603 (4)
const p15VeNut = () => { const n = P15.ht && document.querySelector('#ds-ht [data-ht-ba="' + CSS.escape(P15.ht) + '"]'); if (n) n.focus(); };
document.addEventListener('keydown', ev => {   // CDO T603 (5): Esc đóng hộp chia sẻ → tiêu điểm về nút ⋯ của dòng đã mở (như P14 KT-03)
  const h = $('#h-p15'); if (ev.key !== 'Escape' || !h || h.hidden) return; ev.preventDefault(); dongHop(); p15VeNut(); });
async function p15Mo(ht) {   // menu ⋯ "Chia sẻ link"
  P15.ht = ht; p15Hop(p15HtmlHop(null));
  try { await p15NapDs(); let x = P15.ds.find(y => y.hoithoai_id === ht);
    if (!x) { x = await api('/trochuyen/' + encodeURIComponent(ht) + '/chiase', {}); P15.ds.unshift(x); }
    p15Hop(p15HtmlHop(x), '[data-p15="chep"]');
  } catch (e) { dongHop(); if (e.status !== 401) bao(cau(e.message), 'loi'); } }
async function p15Qr(ma) {   // hộp chia sẻ: khối chen dưới hàng nút 1; Quản lý link: khối ngay dưới dòng. Bấm lại → đóng
  const n = document.querySelector('#h-p15 [data-p15="qr"][data-p15-ma="' + CSS.escape(ma) + '"]'), vo = n && (n.closest('.p15-dong') || n.closest('.p15-hang'));
  if (!vo) return; const dong = vo.classList.contains('p15-dong'), cu = dong ? vo.querySelector('.p15-qr') : vo.nextElementSibling;
  if (n.getAttribute('aria-expanded') === 'true') { if (cu && cu.classList.contains('p15-qr')) cu.remove(); n.setAttribute('aria-expanded', 'false'); return; }
  const svg = (await api('/chiase/' + encodeURIComponent(ma) + '/qr')).qr_svg;   // máy chủ dựng mã (A43), chỉ chủ link đang sống
  if (!n.isConnected) return; vo.insertAdjacentHTML(dong ? 'beforeend' : 'afterend', p15HtmlQr(ma, svg)); n.setAttribute('aria-expanded', 'true'); }
function p15TaiQr(ma, x) {   // QĐ739: "Tải ảnh QR" = tệp .png nền trắng máy chủ dựng (đủ nét khi in); tên ma-qr-<địa chỉ hoặc mã>.png (TẠM P15-18)
  const a = document.createElement('a'); a.href = '/api/chiase/' + encodeURIComponent(ma) + '/qr?kieu=png';
  a.download = 'ma-qr-' + String((x && x.duongdan) || ma).replace(/^\/s\//, '') + '.png'; document.body.appendChild(a); a.click(); a.remove(); }
async function p15Bam(d) {
  const k = d.p15, ma = d.p15Ma, x = p15Tim(ma);
  try {
    if (k === 'chep') { if (x && await chep(p15Url(x))) bao(CHU_P15.daChep, 'xong'); }   // T7-04 PD55: hàm chép chung (dự phòng execCommand)
    else if (k === 'capNhat') { const y = await api('/trochuyen/' + encodeURIComponent(ma) + '/chiase', {});
      P15.ds = (P15.ds || []).filter(z => z.ma_lienket !== y.ma_lienket).concat([y]); p15Hop(p15HtmlHop(y)); bao(CHU_P15.daCapNhat, 'xong'); }
    else if (k === 'thuHoi') { if (x) p15Hop(p15HtmlThuHoi(x), '[data-p15="thuHoiThat"]'); }
    else if (k === 'thuHoiThat') { await api('/chiase/' + encodeURIComponent(ma) + '/thuhoi', {}); bao(CHU_P15.daThuHoi, 'xong'); await p15MoDs(); }
    else if (k === 'ds') await p15MoDs();
    else if (k === 'qr') await p15Qr(ma);
    else if (k === 'taiQr') p15TaiQr(ma, x);
    else if (k === 'sua') { if (x) p15Hop(p15HtmlSua(x), '#p15-nhan'); }
    else if (k === 'luu') { const n = $('#p15-nhan'), dc = $('#p15-dc'), cu = x ? (x.duongdan === '/s/' + x.ma_lienket ? '' : String(x.duongdan || '').slice(3)) : null;
      const bn = n ? n.value : null, bd = dc ? dc.value : null;   // QA KT-0110-C6A-01: không đổi gì → không gọi, không báo "đã lưu"
      if (x && (bn === null || bn.trim() === (x.nhan || '')) && (bd === null || bd.trim() === cu)) { await p15MoDs(); return true; }
      const gui = {};   // QA KT-0110-C6B-01 (CDA mục 24): chỉ gửi trường đã đổi – tên không đổi giữ trống (theo tên cuộc)
      if (bn !== null && (!x || bn.trim() !== (x.nhan || ''))) gui.nhan = bn;
      if (bd !== null && (!x || bd.trim() !== cu)) gui.duongdan = bd;
      await api('/chiase/' + encodeURIComponent(ma) + '/doi', gui); bao(CHU_P15.daLuu, 'xong'); await p15MoDs(); }
    else return false;
  } catch (e) { if (e.status !== 401) bao(cau(e.message), 'loi'); }
  return true; }
async function nutP15(t, d) { return 'p15' in d ? p15Bam(d) : false; }
// </P15>
// <MD> 0.11.0 P16 T7-04 – PD54 bộ vẽ markdown trong tin AI, PD55 nút sao chép từng khối (QĐ433, QĐ465, QĐ467, QĐ468, QĐ575; BV số 11,
// 11b; bản vẽ TẠM CDO 85.Banve_P16 P16_md_*). 0 thư viện. Học và viết lại từ mã gốc (tailieu/Songuongoc.md – `dashboard/chat-render.js`
// 61–69 thoát chữ, lọc link; 601–640 bảng; 694–791 chữ trong dòng, khối, danh sách; 834–871 điểm cắt khi chữ đang chảy;
// `dashboard/chat-acts.js` 104–130 hàm chép chung). Mọi chữ AI qua esc() / cum() TRƯỚC khi gắn thẻ; chỉ có thẻ do khối này sinh;
// link chỉ http(s): / mailto:, mở thẻ mới rel=noopener. Không công thức, sơ đồ (trái CSP script-src 'self' – khoidong.py).
// Ký tự mốc riêng U+E000 / U+E001 trong chữ AI bị bỏ trước khi vẽ (không giả được chỗ chèn). Lồng trích dẫn / danh sách tối đa 08 tầng.
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/chat-render.js, dashboard/chat-acts.js – viết lại, không chép nguyên văn.
const CHU_KHOI = {lenh: 'Lệnh', chepLenh: 'Sao chép lệnh', chepBang: 'Sao chép bảng', daChep: '✓ Đã chép',   // QĐ468 (ghim – test_pd55_chep)
  ma: 'Mã', chepMa: 'Sao chép mã'};   // + câu chép lỗi QĐ468 viết tại chỗ dùng (mdChepKhoi – mẫu xưng hô PD09)   // QĐ748 (anh duyệt P16-01, 04/12 23:11)
const MD_LENH = /^(bash|sh|shell|zsh|fish|console|terminal|powershell|pwsh|ps1?|cmd|bat|batch)$/;   // QĐ468: khối lệnh → nhãn "Lệnh"
const MD_TEN = {py: 'Python', python: 'Python', js: 'JavaScript', javascript: 'JavaScript', mjs: 'JavaScript', ts: 'TypeScript',
  typescript: 'TypeScript', json: 'JSON', sql: 'SQL', html: 'HTML', css: 'CSS', xml: 'XML', yaml: 'YAML', yml: 'YAML', csv: 'CSV',
  md: 'Markdown', markdown: 'Markdown', vba: 'VBA', vb: 'VBA', java: 'Java', go: 'Go', php: 'PHP', c: 'C', cpp: 'C++', cs: 'C#',
  csharp: 'C#', rust: 'Rust', rs: 'Rust', r: 'R', dax: 'DAX'};
const MD_SAU = 8, MD_DS = /^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$/;
const MD_TICH = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"'
  + ' stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>';   // Lucide check (ISC – tailieu/Giayphep_Icon_Lucide.txt)
const mdNut = (k, nhan) => '<button type="button" class="mk-nc" data-chep-khoi="' + k + '" title="' + esc(nhan) + '" aria-label="'
  + esc(nhan) + '">' + ICON.copy + '</button>';
const mdLink = (u, nhan) => /^(https?:\/\/|mailto:)/i.test(u) ? '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">' + nhan + '</a>' : nhan;
// chữ nhấn trên chữ ĐÃ thoát (cum: thoát + số liền chữ): **đậm** / __đậm__, *nghiêng*, ~~gạch~~ (không nhận _nghiêng_: tên_tệp)
const mdNhan = t => cum(t).replace(/\*\*(?=\S)([^*]*?\S)\*\*/g, '<strong>$1</strong>').replace(/__(?=\S)([^_]*?\S)__/g, '<strong>$1</strong>')
  .replace(/(^|[^*\w])\*(?=[^\s*])([^*\n]*?[^\s*])\*(?![*\w])/g, '$1<em>$2</em>').replace(/~~(?=\S)([^~]*?\S)~~/g, '<del>$1</del>');
function mdUrl(u) {   // link trần: bỏ dấu câu cuối; ")" cuối chỉ bỏ khi thừa (CDA N-T704-1: đếm ngoặc 01 lần, bỏ ")" thì trừ đếm)
  let i = u.length, mo = 0, dong = 0;
  for (const c of u) { if (c === '(') mo++; else if (c === ')') dong++; }
  while (i > 0) { const c = u[i - 1];
    if (c === ')' && mo >= dong) break;
    if (!'.,;:!?\'")]'.includes(c)) break;
    if (c === ')') dong--; i--; }
  return [u.slice(0, i), u.slice(i)];
}
function mdDong(s) {   // chữ trong dòng (01 khối): mã `…`, dấu \ thoát, link [chữ](url), link trần, chữ nhấn; xuống dòng → <br>
  const ph = [], dat = h => '' + (ph.push(h) - 1) + '';
  let h = String(s).replace(/`([^`\n]+)`/g, (_, c) => dat('<code>' + esc(c) + '</code>'))
    .replace(/\\([\\`*_{}[\]()#+\-.!>~|])/g, (_, c) => dat(esc(c)))
    .replace(/\[([^[\]\n]+)\]\(\s*<?([^\s()<>]*(?:\([^\s()]*\)[^\s()<>]*)*)>?(?:\s+"[^"\n]*")?\s*\)/g, (_, t, u) => dat(mdLink(u, mdNhan(t))))
    .replace(/\bhttps?:\/\/[^\s<>[\]"'`]+/g, x => { const [u, sau] = mdUrl(x); return u.length > 8 ? dat(mdLink(u, esc(u))) + sau : x; });
  h = mdNhan(h).replace(/\n/g, '<br>');
  for (let k = 0; k < 4 && h.indexOf('') >= 0; k++) h = h.replace(/(\d+)/g, (_, i) => ph[+i] ?? '');
  return h;
}
function mdKhoiMa(info, ma) {   // khối mã: nhãn ngôn ngữ (lệnh → "Lệnh", không ghi → "Mã") + nút chép (SC_* QĐ467)
  const l = String(info || '').toLowerCase(), lenh = MD_LENH.test(l);
  const ten = lenh ? CHU_KHOI.lenh : /^(text|txt|plain|plaintext)?$/.test(l) ? CHU_KHOI.ma : MD_TEN[l] || (l.charAt(0).toUpperCase() + l.slice(1)).slice(0, 24);
  return '<div class="mk-km"><div class="mk-km-dau"><span class="mk-km-ten">' + esc(ten) + '</span>' + mdNut('km', lenh ? CHU_KHOI.chepLenh : CHU_KHOI.chepMa)
    + '</div><pre>' + esc(ma) + '</pre></div>';
}
function mdO(l) {   // ô của 01 hàng bảng; "\|" là dấu | trong ô
  let t = l.trim(); if (t[0] === '|') t = t.slice(1); if (t.endsWith('|') && !t.endsWith('\\|')) t = t.slice(0, -1);
  return t.split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|'));
}
const mdKe = l => l.indexOf('-') >= 0 && mdO(l).every(c => /^:?-+:?$/.test(c));
function mdBang(dau, can, than) {   // bảng: cột ":--:" giữa, "--:" phải (số); nút chép ở góc phải hàng tiêu đề (QĐ467); bảng rộng cuộn ngang trong khối
  const lop = k => can[k] ? ' class="' + can[k] + '"' : '';
  return '<div class="mk-bg">' + mdNut('bg', CHU_KHOI.chepBang) + '<div class="mk-bg-cuon"><table><thead><tr>'
    + dau.map((c, k) => '<th' + lop(k) + '>' + mdDong(c) + '</th>').join('') + '</tr></thead><tbody>'
    + than.map(r => '<tr>' + dau.map((_, k) => { const o = String(r[k] ?? ''), l = [can[k], o.length > 40 ? 'dai' : ''].filter(Boolean).join(' ');   // CDO: ô > 40 ký tự được xuống dòng
      return '<td' + (l ? ' class="' + l + '"' : '') + '>' + mdDong(o) + '</td>'; }).join('') + '</tr>').join('')
    + '</tbody></table></div></div>';
}
function mdDsCay(dong) {   // dòng danh sách → cây theo thụt lề (tối đa MD_SAU tầng)
  const it = [];
  dong.forEach(l => { const m = MD_DS.exec(l);
    if (m) { let nd = m[3], tich = null; const c = /^\[([ xX])\]\s+(.*)$/.exec(nd); if (c) { tich = c[1] !== ' '; nd = c[2]; }
      it.push({lui: m[1].replace(/\t/g, '    ').length, so: /\d/.test(m[2]) ? parseInt(m[2], 10) : 0, tich, dong: [nd], con: []}); }
    else if (it.length) it[it.length - 1].dong.push(l.trim()); });
  const goc = {con: [], lui: -1}, ngan = [goc];
  it.forEach(x => { while (ngan.length > 1 && x.lui <= ngan[ngan.length - 1].lui) ngan.pop();
    if (ngan.length > MD_SAU) ngan.length = MD_SAU;
    ngan[ngan.length - 1].con.push(x); ngan.push(x); });
  return goc.con;
}
function mdDsHtml(ds) {   // ô tích 16 px: đã xong = ô --xanh + ✓ trắng, chữ --phu; chưa xong = ô viền (bản vẽ TẠM CDO P16_md)
  if (!ds.length) return '';
  const ol = ds[0].so > 0, the = ol ? 'ol' : 'ul';
  return '<' + the + (ol && ds[0].so !== 1 ? ' start="' + ds[0].so + '"' : '') + (ds.some(x => x.tich !== null) ? ' class="mk-tich-ds"' : '') + '>'
    + ds.map(x => { const nd = mdDong(x.dong.join(' ')), con = mdDsHtml(x.con);
      return x.tich === null ? '<li>' + nd + con + '</li>' : '<li class="mk-tich' + (x.tich ? ' xong' : '') + '"><span class="mk-o' + (x.tich ? ' co' : '')
        + '">' + (x.tich ? MD_TICH : '') + '</span><span>' + nd + '</span>' + con + '</li>'; }).join('') + '</' + the + '>';
}
function mdRaoDong(l, rao) { const t = l.trim(); return /^ {0,3}\S/.test(l) && t.length >= rao.length && t === rao[0].repeat(t.length); }
function mdTieuDe(t) {   // bỏ dấu # đóng cuối tiêu đề ("## Tên ##") – vòng lặp, không biểu thức chính quy (tránh chậm với chữ xấu)
  let i = t.length; while (i > 0 && t[i - 1] === '#') i--;
  return i < t.length && (i === 0 || /\s/.test(t[i - 1])) ? t.slice(0, i).trimEnd() : t;
}
function mdKhoi(dong, sau) {   // khối: rào mã, tiêu đề, đường kẻ, trích dẫn, bảng, danh sách, đoạn
  const ra = [], n = dong.length; let i = 0, doan = [];
  const xa = () => { if (doan.length) { ra.push('<p>' + mdDong(doan.join('\n')) + '</p>'); doan = []; } };
  while (i < n) { const l = dong[i]; let m;
    if (!l.trim()) { xa(); i++; continue; }
    if (l.trim() === '\u0004') { xa(); ra.push(typeof dxkDongChay === 'function' ? dxkDongChay() : ''); i++; continue; }   // P21 PD112: khối kỹ năng đang chảy → K01
    if ((m = /^ {0,3}(`{3,}|~{3,})\s*([^\s`]*)/.exec(l))) { xa(); const ma = []; i++;
      while (i < n && !mdRaoDong(dong[i], m[1])) ma.push(dong[i++]);
      i++; ra.push(mdKhoiMa(m[2], ma.join('\n'))); continue; }   // chưa có rào đóng (đang chảy) → phần còn lại là mã
    if ((m = /^ {0,3}(#{1,6})\s+(.*)$/.exec(l))) { xa(); const c = m[1].length; ra.push('<h' + c + '>' + mdDong(mdTieuDe(m[2].trim())) + '</h' + c + '>'); i++; continue; }
    if (/^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/.test(l)) { xa(); ra.push('<hr>'); i++; continue; }
    if (/^ {0,3}>/.test(l)) { xa(); const q = [];
      while (i < n && /^ {0,3}>/.test(dong[i])) q.push(dong[i++].replace(/^ {0,3}> ?/, ''));
      ra.push('<blockquote>' + (sau < MD_SAU ? mdKhoi(q, sau + 1) : '<p>' + mdDong(q.join('\n')) + '</p>') + '</blockquote>'); continue; }
    if (l.indexOf('|') >= 0 && i + 1 < n && mdKe(dong[i + 1])) { xa();
      const dau = mdO(l), can = mdO(dong[i + 1]).map(c => /^:-+:$/.test(c) ? 'giua' : /-:$/.test(c) ? 'so' : ''), than = []; i += 2;
      while (i < n && dong[i].indexOf('|') >= 0 && dong[i].trim()) than.push(mdO(dong[i++]));
      ra.push(mdBang(dau, can, than)); continue; }
    if (MD_DS.test(l)) { xa(); const b = [];
      while (i < n) { const d = dong[i];
        if (MD_DS.test(d) || /^\s+\S/.test(d)) { b.push(d); i++; continue; }
        if (!d.trim() && i + 1 < n && (MD_DS.test(dong[i + 1]) || /^\s+\S/.test(dong[i + 1]))) { i++; continue; }
        break; }
      ra.push(mdDsHtml(mdDsCay(b))); continue; }
    doan.push(l); i++; }
  xa();
  return ra.join('');
}
const veMd = chu => mdKhoi(String(chu ?? '').replace(/[]/g, '').replace(/\r\n?/g, '\n').split('\n'), 0);
function mdCat(chu) {   // vẽ dần: vị trí cắt – đầu 01 dòng sau dòng trống, ngoài rào mã, không phải dòng danh sách / thụt lề (đoạn trước đã xong)
  const n = chu.length; let i = 0, cat = 0, rao = '', trong = false;
  while (i < n) { const e = chu.indexOf('\n', i), l = chu.slice(i, e < 0 ? n : e), dau = i;
    if (rao) { if (e >= 0 && mdRaoDong(l, rao)) rao = ''; }
    else if (!l.trim()) { if (e >= 0) trong = true; }
    else { if (trong && !/^(\s|[-*+](\s|$)|\d{1,9}([.)](\s|$)|$))/.test(l)) cat = dau;
      const m = e >= 0 && /^ {0,3}(`{3,}|~{3,})/.exec(l); if (m) rao = m[1];
      trong = false; }
    if (e < 0) break; i = e + 1; }
  return cat;
}
function mdChay(tt, chu) {   // phần đã chốt vẽ 01 lần (them), phần đuôi vẽ lại mỗi khung hình (duoi); chữ không nối tiếp phần đã chốt → vẽ lại
  chu = String(chu ?? ''); const lai = !chu.startsWith(tt.chu); if (lai) tt.chu = '';
  const k = mdCat(chu); let them = '';
  if (k > tt.chu.length) { them = veMd(chu.slice(tt.chu.length, k)); tt.chu = chu.slice(0, k); }
  return {them, duoi: veMd(chu.slice(tt.chu.length)), lai};
}
function mdVeChay(noi, chu) {   // bong bóng đang chảy: .mk-xong chỉ nối thêm khối đã xong; .mk-duoi vẽ lại; 0 con trỏ (QĐ462, T7-05)
  let x = noi.querySelector('.mk-xong'), d = noi.querySelector('.mk-duoi');
  if (!x || !d || !noi._md) { noi.innerHTML = '<div class="md mk-xong"></div><div class="md mk-duoi"></div>'; x = noi.querySelector('.mk-xong'); d = noi.querySelector('.mk-duoi'); noi._md = {chu: ''}; }
  const r = mdChay(noi._md, chu);
  if (r.lai) x.innerHTML = '';
  if (r.them) x.insertAdjacentHTML('beforeend', r.them);
  d.innerHTML = r.duoi;
}
const mdTsv = hang => hang.map(r => r.map(c => String(c ?? '').replace(/[\t\r\n]+/g, ' ').trim()).join('\t')).join('\n');   // QĐ467: Tab giữa ô, mỗi hàng 01 dòng
function chep(chu, mt) {   // PD55: 01 hàm chép chung – clipboard khi isSecureContext; dự phòng ô chữ ẩn + execCommand; trả Promise<true|false>, không ném
  mt = mt || {}; const s = String(chu ?? ''), doc = mt.doc || (typeof document !== 'undefined' ? document : null);
  const nav = mt.nav || (typeof navigator !== 'undefined' ? navigator : null), win = mt.win || (typeof window !== 'undefined' ? window : {});
  const duPhong = () => { try { if (!doc || !doc.body || !doc.createElement) return false; const o = doc.createElement('textarea'); let ok = false;
      o.value = s; o.setAttribute('readonly', ''); o.style.cssText = 'position:fixed;top:0;left:0;opacity:0'; doc.body.appendChild(o); o.select();
      try { ok = doc.execCommand('copy') !== false; } catch (e) { ok = false; }
      o.remove(); return ok; } catch (e) { return false; } };
  try { if (nav && nav.clipboard && nav.clipboard.writeText && win.isSecureContext) return Promise.resolve(nav.clipboard.writeText(s)).then(() => true, duPhong); }
  catch (e) { /* trình duyệt chặn → ô chữ ẩn */ }
  return Promise.resolve().then(duPhong);
}
async function mdChepKhoi(nut) {   // nút chép khối mã / lệnh / bảng: xong → "✓ Đã chép" 1,5 giây; lỗi → 01 dòng hướng dẫn dưới khối (QĐ467, QĐ468)
  const k = nut.closest('.mk-km, .mk-bg'); if (!k) return;
  const chu = k.classList.contains('mk-bg') ? mdTsv([...k.querySelectorAll('tr')].map(r => [...r.children].map(o => o.textContent)))
    : ((k.querySelector('pre') || {}).textContent || '');
  const loi = k.nextElementSibling; if (loi && loi.classList && loi.classList.contains('mk-loi')) loi.remove();
  if (await chep(chu)) { nut.classList.add('da'); nut.innerHTML = esc(CHU_KHOI.daChep); clearTimeout(nut._hen);
    nut._hen = setTimeout(() => { nut.classList.remove('da'); nut.innerHTML = ICON.copy; }, 1500); }
  else k.insertAdjacentHTML('afterend', '<div class="mk-loi" role="status">'
    + esc((typeof xh === 'function' ? xh : String)('Chưa chép được. {Gọi} bôi đen rồi nhấn Ctrl+C.')) + '</div>');   // QĐ468; "Bạn" theo hồ sơ (QĐ598)
}
// </MD>
// ---- Màn 08 Trò chuyện AI
function nhomNgay(iso) { const d = hien(iso || '').slice(0, 10), h = homNay(), q = new Date(Date.parse(h) - 86400e3).toISOString().slice(0, 10), t = new Date(Date.parse(h) - 6 * 86400e3).toISOString().slice(0, 10);
  const N = CHU_TC['1']; return d === h ? N[1] : d === q ? N[2] : d >= t ? N[3] : N[4]; }   // PD14: nhãn QĐ455 dòng 1 + "CŨ HƠN" QĐ546 (14); 07 ngày = hôm nay lùi 06 ngày
function veDsHt() {
  if (typeof p14VeDs === 'function' && p14VeDs()) return;   // P14 2c: màn Đã lưu trữ / Đã xóa
  if (typeof P14 !== 'undefined' && P14.tim) { if (P14.ketTim) $('#ds-ht').innerHTML = p14HtmlTim(P14.ketTim); return; }   // P14 2d: đang tìm ở máy chủ
  let nhom = '', h = typeof p14HtmlNhom === 'function' ? p14HtmlNhom() : '';   // P14 2b: nhóm THƯ MỤC đầu cột
  if (typeof p14VeLoc === 'function') p14VeLoc();
  D.ht.forEach(x => { const n = x.ghim_luc ? CHU_TC['1'][0] : nhomNgay(x.cap_nhat_luc);   // P14: nhóm ĐÃ GHIM đầu (máy chủ xếp); 2d: tìm ở máy chủ (A03) thay lọc tiêu đề ở trình duyệt (PD49)
    if (n !== nhom) { h += '<div class="nhom-ht' + (x.ghim_luc ? ' nhom-ghim' : '') + '">' + (x.ghim_luc ? icoMau(ICON.pin, 'var(--phu)', 12) : '') + n + '</div>'; nhom = n; }
    h += typeof p14HtmlDong === 'function' ? p14HtmlDong(x) : '<button class="ht' + (x.id === D.htId ? ' on' : '') + '" data-ht="' + esc(x.id) + '">' + ICON['message-square'] + '<span>' + esc(x.tieude) + '</span></button>'; });
  $('#ds-ht').innerHTML = (h || '<div class="t12 phu">Chưa có cuộc trò chuyện nào.</div>') + (typeof p14HtmlCanh === 'function' ? p14HtmlCanh() : '');   // P14 T5-05: dòng canh / nút Tải thêm
  if (typeof p14Canh === 'function') p14Canh();   // vẽ lại cột (mở cuộc, tìm) → gắn lại dòng canh mới
  if (typeof p14VeChan === 'function') p14VeChan();   // P14 2c: hàng chân Đã lưu trữ / Đã xóa · 30 ngày
}
// <THAOTAC> 0.11.0 P16 T7-07 PD58 cụm a (BV #14, #15; bản vẽ đã duyệt TC_thaotac – giờ "21:04 · Thứ Tư" hiện sẵn, CPO 18:32;
// QĐ434 hàng nút dưới tin ẩn, hiện khi rê chuột / chạm; chữ ĐÃ DUYỆT CHU_TC '11'; 06 cảm xúc QĐ748; A25 của T7-03).
// Học chat-acts.js 52–58, 72–98, chat-reactions.js 40–50 (QĐ434 – chỉ đọc). Icon Lucide 0.468.0 (ISC) lấy đúng nét bản vẽ (chat.js).
ICON.quote = ICON.quote || svgLucide('quote', ['M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z',
  'M5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z']);
ICON['thumbs-up'] = ICON['thumbs-up'] || svgLucide('thumbs-up', ['M7 10v12',
  'M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z']);
ICON.list = ICON.list || svgLucide('list', ['M3 12h.01', 'M3 18h.01', 'M3 6h.01', 'M8 12h13', 'M8 18h13', 'M8 6h13']);
const TT_THU = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];   // theo getUTCDay(); cùng chữ THU máy chủ (T7-03)
const ttGio = iso => { const h = hien(iso || ''); if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(h)) return '';
  return gio(h) + ' · ' + TT_THU[new Date(ngay(h).split('/').reverse().join('-') + 'T00:00:00Z').getUTCDay()]; };   // "21:04 · Thứ Tư" theo múi đã chọn (QĐ636); dùng gio / ngay có sẵn – không tự cắt chuỗi (bài ban0100 test_muigio CDA 5.5)
const TT_CX = [['like', '👍'], ['love', '❤️'], ['haha', '😂'], ['wow', '😮'], ['sad', '😢'], ['angry', '😡']];   // A25: 06 giá trị máy chủ nhận
const TT_CX_TEN = 'Thích · Yêu thích · Haha · Ngạc nhiên · Buồn · Phẫn nộ'.split(' · ');   // QĐ748 (anh duyệt P16-05, 04/12 23:11)
const ttNut = (ico, nhan, data) => '<button class="nut-ico nho tt-nut" aria-label="' + nhan + '" title="' + nhan + '" ' + data + '>' + icoMau(ICON[ico], 'var(--phu)', 15) + '</button>';
const ttO = x => x.luc && ttGio(x.luc) ? '<span class="tt-gio">' + ttGio(x.luc) + '</span>' : '';
function ttHang(x) {   // tin người dùng: giờ · Tua lại (T7-08, bản vẽ tc0110.js dòng 374) · Trích dẫn · Sao chép
  const C = CHU_TC['11'], id = esc(x.id);
  return '<div class="tn-hang">' + ttO(x) + ttNut('rotate-ccw', C[2], 'data-tua-tin="' + id + '"') + ttNut('quote', C[3], 'data-trich-tin="' + id + '"') + ttNut('copy', C[4], 'data-chep-tin="' + id + '"') + '</div>';
}
function ttCxHtml(x) {   // nút Bày tỏ cảm xúc (đã chọn → hiện đúng cảm xúc) + 06 cảm xúc ẩn tới khi bấm
  const C = CHU_TC['11'], id = esc(x.id), co = TT_CX.find(c => c[0] === x.camxuc), nhan = C[7].replace(/ \(.*\)$/, '');
  return '<span class="tt-cx"><button class="nut-ico tt-cx-nut" aria-label="' + nhan + '" title="' + nhan + '" aria-expanded="false" data-cx-mo="' + id + '">'
    + (co ? '<span class="tt-cx-chon">' + co[1] + '</span>' : icoMau(ICON['thumbs-up'], 'var(--phu)', 15)) + '</button>'
    + '<span class="tt-cx-ds" hidden>' + TT_CX.map((c, i) => '<button data-cx="' + c[0] + '" data-cx-tin="' + id + '" aria-label="' + TT_CX_TEN[i] + '" aria-pressed="'
      + (c[0] === x.camxuc) + '">' + c[1] + '</button>').join('') + '</span></span>';
}
// <GIONG> 0.11.0 T10-10b – nghe đọc câu trả lời (QĐ430 nút Nghe đọc + tự đọc theo công tắc; QĐ447 Hoài My, Nam Minh; QĐ694 bản vẽ
// Cài đặt › Giọng nói lv_cd.js 84–87, hàng nút tc0110.js 376, nút Dừng đọc tc0110.js 134; CPO HOI-T1010b-PHAMVI 07/12/2026).
// Máy chủ T10-10a: POST /api/giong/doc {chu ≤ 600 ký tự, giong?} → mp3. 0.11.2 T11-03 (QĐ793, CPO tự áp 09/12/2026 09:18 – thay phần
// lùi giọng trình duyệt của QĐ447): khúc lỗi (502 edge_loi, 429, mất mạng, giải mã) → thử lại 01 lần cùng giọng; vẫn lỗi → dừng + báo
// (CHU_GD.loi), không đổi giọng giữa chừng; 401 → màn đăng nhập như api(). Âm thanh giải mã trong bộ nhớ (AudioContext)
// – 0 tệp, 0 đường dẫn tạm (bảng 8 điều 8); khúc kế tải trước trong lúc khúc đang phát. Công tắc "Đọc câu trả lời" = tự đọc khi lượt
// xong; lưu theo máy (khóa igm360_doc_tu: vắng / '1' bật, '0' tắt), không lưu máy chủ. Đổi giọng: chỉ Chủ (T10-10a 403 chi_chu).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/voice.js
// `_splitForLatency` 1263–1276 (câu đầu riêng ≤ 160, dài thì cắt ở dấu phẩy 20–160), `_splitIntoChunks` 1477–1491 (gộp câu thành
// khúc ≤ 600), `stopSpeaking` (mã phiên đọc); commit 86e93eb5 `_chunkFailed` 1408–1414, 1318–1321 (T11-03) – viết lại: thêm cắt cứng
// ở khoảng trắng cho câu dài hơn trần, bỏ khối mã trước khi cắt, phát qua AudioContext thay phần tử âm thanh.
const GD = {ky: 'igm360_doc_tu', phien: 0, tin: null, nguon: null, ac: null, giong: null, ds: null, daTu: null, phat: false, hen: null};   // T11-02: phat = đã có tiếng, hen = canh nút Thử loa
// TẠM (chữ chưa duyệt – CPO gom vào gói chữ cuối bản 0.11.0): nút đang đọc, dòng người không phải Chủ, câu Thử loa;
// loi = hộp báo khi khúc đọc vẫn lỗi sau lần thử lại (bản 0.11.2 T11-03; chữ anh duyệt R2 cột A, QĐ800)
const CHU_GD = {dung: 'Dừng đọc', khoa: 'Chỉ tài khoản Chủ đổi được giọng đọc.', thu: 'Xin chào, đây là giọng đọc câu trả lời.',
  loi: 'Giọng\u00a0đọc đã\u00a0chọn chưa\u00a0phát\u00a0được. Bấm\u00a0thử\u00a0lại sau\u00a0ít\u00a0phút.'};   // dấu cách không ngắt (U+00A0): hộp báo đặt textContent – không ngắt dòng giữa cụm từ
const GD_TEN = {hoaimy: 'Hoài My · Nữ', namminh: 'Nam Minh · Nam'};   // QĐ447; bản vẽ lv_cd.js 86 "Hoài My · Nữ" (G01 giới tính sau tên)
const gdBat = () => lvnDoc(GD.ky) !== '0';
function gdSach(t) {   // bỏ phần không đọc được (cùng cách làm sạch của máy chủ T10-10a): khối mã, ảnh, thẻ, đường dẫn web, dấu định dạng
  return String(t || '').replace(/```[\s\S]*?(```|$)/g, ' ').replace(/!\[[^\]]*\]\([^)]*\)/g, ' ').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/<[^>]+>/g, ' ').replace(/https?:\/\/\S+/g, ' ')
    .replace(/\s*[—–]\s*/g, ', ').replace(/\s*\|\s*/g, ', ')   // T11-03 (CDA G1): gạch ngang dài, gạch đứng → ", " như doc.py 107–108
    .replace(/[*_#>|~`]+/g, ' ').replace(/^\s*[-+]\s+/gm, '').replace(/\s+/g, ' ').trim();
}
const gdCau = t => t ? t.split(/(?<=[.!?…]["'”)\]]*)\s+/).filter(Boolean).map(s => s + ' ') : [];   // "0.11.0", "1,5" không phải hết câu
function gdKhuc(cau, max) {   // gộp câu thành khúc ≤ max; câu dài hơn max cắt ở khoảng trắng gần nhất (không có thì cắt cứng ở max)
  const ra = []; let cur = '';
  for (let s of cau) {
    if (cur && (cur + s).trim().length > max) { ra.push(cur.trim()); cur = ''; }
    while (s.trim().length > max) { let i = s.lastIndexOf(' ', max); if (i < max / 2) i = max; ra.push(s.slice(0, i).trim()); s = s.slice(i); }
    cur += s;
  }
  if (cur.trim()) ra.push(cur.trim());
  return ra.filter(Boolean);
}
function gdCat(t) {   // khúc đầu ≤ 160 cho tiếng ra sớm, các khúc sau ≤ 600 (trần máy chủ)
  const cau = gdCau(gdSach(t)); let dau = (cau.shift() || '').trim();
  if (dau.length > 160) { const c = dau.indexOf(',');
    if (c > 20 && c < 160) { cau.unshift(dau.slice(c + 1).trim() + ' '); dau = dau.slice(0, c + 1); }
    else { let i = dau.lastIndexOf(' ', 160); if (i < 80) i = 160; cau.unshift(dau.slice(i).trim() + ' '); dau = dau.slice(0, i).trim(); } }
  return (dau ? [dau] : []).concat(gdKhuc(cau, 600));
}
const gdAc = () => GD.ac || (GD.ac = new (window.AudioContext || window.webkitAudioContext)());
async function gdLay(chu, giong, ph) {   // 01 khúc → AudioBuffer; mọi lỗi ném ra; 401 → màn đăng nhập như api()
  const r = await fetch('/api/giong/doc', {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json', 'X-IGM360': '1'},
    body: JSON.stringify(giong ? {chu, giong} : {chu})});
  if (r.status === 401 && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); }
  if (!r.ok) { const e = new Error('giong ' + r.status); e.status = r.status; throw e; }
  const b = await r.arrayBuffer(); if (ph !== GD.phien) throw new Error('giong dung');
  return await gdAc().decodeAudioData(b);
}
function gdPhat(bf) {   // phát 01 khúc; dừng (gdDung) cũng kết thúc lời hứa
  return new Promise(xong => { const ac = gdAc(), n = ac.createBufferSource(); n.buffer = bf; n.connect(ac.destination);
    n.onended = () => { if (GD.nguon === n) GD.nguon = null; xong(); }; GD.nguon = n; n.start(); });
}
// 0.11.2 T11-03 (QĐ793, QĐ798). Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/voice.js `_chunkFailed` 1408–1414 – viết lại.
function gdLay2(chu, giong, ph) {   // T11-03 (_chunkFailed): khúc lỗi → thử lại 01 lần cùng giọng, yêu cầu mới; 401 / đã dừng thì thôi
  return gdLay(chu, giong, ph).catch(e => { if (e.status === 401 || ph !== GD.phien) throw e; return gdLay(chu, giong, ph); });
}
async function gdDoc(id, chu, giong) {   // đọc 01 câu trả lời (hoặc câu Thử loa); bấm đọc tin khác thì dừng tin đang đọc
  gdDung(); const ph = ++GD.phien, ds = gdCat(chu); if (!ds.length) return;
  GD.tin = id; GD.phat = false; gdVeNut();
  try { const ac = gdAc(); if (ac.state === 'suspended' && ac.resume) await ac.resume(); } catch (e) { /* lùi ở dưới */ }
  let i = 0;
  try {
    let sau = gdLay2(ds[0], giong, ph);
    for (; i < ds.length; i++) {
      const bf = await sau; if (ph !== GD.phien) return;
      sau = i + 1 < ds.length ? gdLay2(ds[i + 1], giong, ph) : null; if (sau) sau.catch(() => {});   // tải trước khúc kế
      if (!GD.phat) { GD.phat = true; gdVeNut(); }   // T11-02: có tiếng → nút Thử loa từ loader sang icon vuông
      await gdPhat(bf); if (ph !== GD.phien) return;
    }
  } catch (e) { if (ph === GD.phien) { gdDung(); if (e.status !== 401) bao(CHU_GD.loi, 'loi'); } }   // T11-03: đã thử lại vẫn lỗi → dừng + báo; hết phiên đăng nhập thì thôi
  if (ph === GD.phien) { GD.tin = null; GD.phat = false; gdVeNut(); }
}
function gdDung() {   // dừng mọi tiếng đang đọc (máy chủ + trình duyệt), nút về Nghe đọc
  GD.phien++; const n = GD.nguon; GD.nguon = null;
  if (n) try { n.stop(); } catch (e) { /* đã dừng */ }
  try { if (typeof speechSynthesis === 'object' && speechSynthesis) speechSynthesis.cancel(); } catch (e) { /* trình duyệt không có */ }
  if (GD.hen) { clearInterval(GD.hen); GD.hen = null; }
  GD.phat = false; if (GD.tin !== null) { GD.tin = null; gdVeNut(); }
}
function gdNut(x) {   // nút Nghe đọc (CHU_TC 11[6], icon speech) – tin đang đọc: Dừng đọc (icon square --xanh-chu, có chữ – tc0110.js 134)
  if (!x || x.vai === 'nguoi' || typeof x.noidung !== 'string' || !gdSach(x.noidung)) return '';
  const dang = GD.tin === x.id, nhan = dang ? CHU_GD.dung : CHU_TC['11'][6];
  return '<button class="nut-ico nho tt-nut gd-nut' + (dang ? ' dang' : '') + '" aria-label="' + esc(nhan) + '" title="' + esc(nhan) + '" aria-pressed="' + dang
    + '" data-doc-tin="' + esc(x.id) + '">' + icoMau(ICON[dang ? 'square' : 'speech'], dang ? 'var(--xanh-chu)' : 'var(--phu)', 15)
    + (dang ? '<span class="gd-chu">' + esc(nhan) + '</span>' : '') + '</button>';
}
function gdVeNut() {   // vẽ lại các nút đọc đang hiện, giữ tiêu điểm bàn phím; nút Thử loa ở ngăn Giọng nói
  document.querySelectorAll('[data-doc-tin]').forEach(o => { const x = (D.tin || []).find(y => y.id === o.dataset.docTin), tieu = document.activeElement === o;
    if (!x) return; o.outerHTML = gdNut(x);
    if (tieu) { const n = document.querySelector('[data-doc-tin="' + CSS.escape(x.id) + '"]'); if (n) n.focus(); } });
  const t = document.querySelector('[data-gdthu]'); if (t) { const tieu = document.activeElement === t; t.outerHTML = gdThuNut();   // T11-02
    if (tieu) { const n = document.querySelector('[data-gdthu]'); if (n) n.focus(); } }
}
// T11-02 (lời anh 09/12/2026 08:57 điểm 3; CPO tự áp 09:21 – A của CDO): nút Thử loa theo mẫu nút Thử mic (GN_S_1440_Thumic): nghỉ play +
// "Thử loa"; ngay lúc bấm loader đứng yên + "Dừng thử" (bấm được để hủy; Quychuan 339, QĐ369); có tiếng: icon vuông + "Dừng thử" (QĐ691 T6,
// QĐ694 G07) – cùng chữ nên nút không đổi bề rộng giữa tải và phát; xong / dừng / lỗi về "Thử loa". 0 chữ mới
function gdThuNut() {
  const dang = GD.tin === '#thu', ico = !dang ? 'play' : GD.phat ? 'square' : 'loader';
  return '<button type="button" class="btn btn-phu" data-gdthu aria-pressed="' + dang + '"' + (ico === 'loader' ? ' aria-busy="true"' : '') + '>'
    + icoMau(ICON[ico], 'var(--chu)', 16) + (dang ? esc(CHU_GOI_CD.dungThu) : esc(CHU_G1['6'][4])) + '</button>';
}
function gdBam(id) {   // bấm Nghe đọc / Dừng đọc
  if (GD.tin === id) { gdDung(); return; }
  const x = (D.tin || []).find(y => y.id === id); if (x) gdDoc(x.id, x.noidung);
}
function gdTuDoc(tl) {   // lượt xong: công tắc bật thì tự đọc câu trả lời (QĐ430) – 01 lần / tin (sự kiện xong lặp khi nối lại luồng: không đọc lại)
  if (!tl || !tl.id || tl.id === GD.daTu) return; GD.daTu = tl.id;
  if (gdBat() && tl.vai !== 'nguoi' && typeof tl.noidung === 'string') gdDoc(tl.id, tl.noidung);
}
function veGiongNoi() {   // ngăn Cài đặt › Giọng nói – 02 dòng ở 0.11.0 (CPO HOI-T1010b-PHAMVI (1)); Gọi bằng giọng, Micro ở T10-12
  const g = $('#ngan-giongnoi'); if (!g) return; const C = CHU_G1['6'], bat = gdBat(), chu = laChuTk(), gi = GD.giong || 'hoaimy';
  g.innerHTML = '<div class="cg-d">' + icCg('speech') + '<span class="cg-tt">' + C[1] + '<span class="cg-pt">' + cum(CHU_G1['7'][0]) + '</span></span>'
    + '<button class="gat-o nut-gat" data-gdgat role="switch" aria-checked="' + bat + '" aria-label="' + C[1] + '"><input type="checkbox" tabindex="-1"'
    + (bat ? ' checked' : '') + '><span class="gat"></span></button></div>'
    + '<div class="cg-d">' + icCg('') + '<span class="cg-tt">' + C[2] + (chu ? '' : '<span class="cg-pt">' + esc(CHU_GD.khoa) + '</span>') + '</span><span class="gd-tr">'
    + '<select class="o-nhap gd-o" data-gdgiong aria-label="' + C[2] + '"' + (chu ? '' : ' disabled') + '>'
    + (GD.ds || Object.keys(GD_TEN)).map(k => '<option value="' + esc(k) + '"' + (k === gi ? ' selected' : '') + '>' + esc(GD_TEN[k] || k) + '</option>').join('') + '</select>'
    + gdThuNut() + '</span></div>'
    + (typeof goiCdHtml === 'function' ? goiCdHtml() : '');   // T10-12b: Gọi bằng giọng (Cách gọi, Giọng khi gọi), Micro – Thử mic
}
async function gdNap() { const k = await api('/giong'); GD.giong = k.giong; GD.ds = Array.isArray(k.ds) ? k.ds : null; veGiongNoi(); }
async function gdDoiGiong(v) {   // chỉ Chủ; máy chủ chặn 403 với vai trò khác
  try { const k = await api('/giong', {giong: v}); GD.giong = k.giong; } catch (e) { bao(cau(e.message), 'loi'); }
  veGiongNoi();
}
function gdThu() {   // Thử loa: đọc câu mẫu bằng giọng đang chọn ở ô (mọi vai trò); bấm lần nữa thì dừng
  if (GD.tin === '#thu') { gdDung(); return; }
  const o = document.querySelector('[data-gdgiong]'); gdDoc('#thu', CHU_GD.thu, o ? o.value : null);
  // T11-02: rời ngăn Giọng nói (nút không còn hiện) thì tự dừng – như Thử mic (goiThuMic)
  GD.hen = setInterval(() => { const n = document.querySelector('[data-gdthu]');
    if (GD.tin !== '#thu') { clearInterval(GD.hen); GD.hen = null; } else if (!n || !n.isConnected || n.offsetParent === null) gdDung(); }, 250);
}
if (typeof document === 'object' && document.addEventListener) document.addEventListener('change', ev => {
  if (ev.target && ev.target.matches && ev.target.matches('[data-gdgiong]') && laChuTk()) gdDoiGiong(ev.target.value); });
// </GIONG>
function ttAi(x) {   // tin AI: thêm sau nút Sao chép của dòng mô hình – lúc nghỉ ẩn (CSS), rê / chạm: giờ · Trích dẫn · Sao chép · Ghim · Nghe đọc ··· mô hình · cảm xúc (bản vẽ tc0110.js 376)
  return ttO(x) + ttNut('quote', CHU_TC['11'][3], 'data-trich-tin="' + esc(x.id) + '"') + (typeof gtNut === 'function' ? gtNut(x) : '')   // T9-03a: Ghim tin
    + (typeof gdNut === 'function' ? gdNut(x) : '')   // T10-10b: Nghe đọc (QĐ430)
    + '<i class="tt-gian"></i>' + ttCxHtml(x);
}
const ttMa = () => { const a = crypto.getRandomValues(new Uint8Array(20)), b = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_-';
  return Array.from(a, n => b[n & 63]).join(''); };   // mã chống gửi trùng A25 – mỗi lần bấm 01 mã mới (20 ký tự)
async function ttCx(id, bt) {   // A25: bấm cảm xúc đang chọn → bỏ (null)
  const x = (D.tin || []).find(y => y.id === id); if (!x) return;
  const moi = x.camxuc === bt ? null : bt;
  try { const r = await api('/trochuyen/tin/' + encodeURIComponent(id) + '/camxuc', {bieutuong: moi, ma_gui: ttMa()}); x.camxuc = r && r.bieutuong != null ? r.bieutuong : null; }
  catch (e) { bao(cau(e.message), 'loi'); return; }
  if (typeof document !== 'undefined' && document.querySelector) { const o = document.querySelector('.tn[data-tin="' + CSS.escape(id) + '"] .tt-cx'); if (o) o.outerHTML = ttCxHtml(x); }
}
function ttMoCx(nut) {   // mở / đóng 06 cảm xúc của 01 tin; đóng các bảng khác
  const ds = nut.parentNode.querySelector('.tt-cx-ds'), mo = ds.hidden;
  document.querySelectorAll('.tt-cx-ds').forEach(o => { o.hidden = true; o.parentNode.querySelector('.tt-cx-nut').setAttribute('aria-expanded', 'false'); });
  ds.hidden = !mo; nut.setAttribute('aria-expanded', String(mo));
}
if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('click', ev => {   // điện thoại: chạm tin → hiện hàng nút (.mo); bấm ngoài → đóng bảng cảm xúc
  const e = ev.target; if (!e || !e.closest) return;
  if (!e.closest('.tt-cx')) document.querySelectorAll('.tt-cx-ds:not([hidden])').forEach(o => { o.hidden = true; o.parentNode.querySelector('.tt-cx-nut').setAttribute('aria-expanded', 'false'); });
  const app = document.querySelector('#app'); if (!app || !app.classList.contains('mb') || e.closest('button,a,input,textarea,summary')) return;
  const tn = e.closest('#ds-tin .tn'); document.querySelectorAll('#ds-tin .tn.mo').forEach(o => { if (o !== tn) { o.classList.remove('mo'); o.querySelectorAll('.tt-nhan.rieng').forEach(r => r.classList.remove('rieng')); } });   // SUA-C907-NHAN O1 (CPO QĐ723, căn cứ QĐ772 "nhãn vừa ô giữ chỗ cũ"): tin đóng thì nhãn về chỗ cũ
  if (tn) tn.classList.toggle('mo');
  if (tn && typeof nhanVua === 'function') nhanVua(tn);   // SUA-C907-NHAN (QĐ772): nhãn không vừa ô → hàng riêng (trước baoCho: tin cao thêm)
  if (tn && typeof baoCho === 'function') baoCho();   // SUA-C907 (QĐ763): hàng nút điện thoại xuống dòng làm tin cao thêm – hộp báo đang hiện thì chừa chỗ lại
});
// Cụm b – khối trích trên ô nhập (QĐ747 bản vẽ P16_trich_*: ngay trên ô nhập, cách 8 px, cùng mép trái / phải; nền --xam, bo 8, 0 vạch trái;
// icon ngoặc kép + chữ cắt 02 dòng + nút ✕ "Bỏ trích dẫn"; chữ QĐ748 P16-02, P16-03). Gửi: chữ trích thành dòng "> " trước câu hỏi
// (cách lưu trích dẫn trong nội dung tin – không thêm cột; học chat-quote.js 18–31). Bấm chữ trích → nhảy về tin gốc, nháy 1,2 giây (PD58).
const TT = {trich: null}, TT_TRICH_MAX = 1200, CHU_TRICH = {bo: 'Bỏ trích dẫn', dai: 'Trích dẫn quá dài, chỉ giữ 1.200 ký tự đầu.'};   // QĐ748
// L3 (CPO L3-CHOT, QĐ747 ảnh P16_trich): khối trích chỉ VẼ chữ thường – bỏ ký hiệu markdown (rào mã, kẻ ngang, dòng kẻ bảng, tiêu đề,
// trích, gạch đầu dòng, ô bảng → " · ", liên kết / ảnh → chữ, mã, đậm, gạch, nghiêng); TT.trich.chu và chữ gửi AI (ttGhep) giữ nguyên gốc.
// Nghiêng chỉ bỏ khi dấu * / _ không dính chữ số, chữ cái hai bên (giữ ten_tep_moi, 3*4).
// L3b (CPO L3B-CHOT, ảnh P16_trich – bản vẽ nối bằng dấu cách): khi vẽ, mọi xuống dòng / khoảng trắng liền nhau → 01 dấu cách (như thanh mốc).
const ttMdChu = s => String(s ?? '')
  .replace(/^[ \t]*(?:`{3,}|~{3,}).*$/gm, '')
  .replace(/^[ \t|:-]*-{3,}[ \t|:-]*$/gm, '')
  .replace(/^[ \t]*([*_])(?:[ \t]*\1){2,}[ \t]*$/gm, '')
  .replace(/^[ \t]{0,3}#{1,6}[ \t]+/gm, '')
  .replace(/^[ \t]*(?:>[ \t]?)+/gm, '')
  .replace(/^[ \t]*(?:[-*+]|\d+[.)])[ \t]+/gm, '')
  .replace(/^[ \t]*\|(.*)\|[ \t]*$/gm, (m, g) => g.split('|').map(x => x.trim()).join(' · '))
  .replace(/!?\[([^\]\n]*)\]\([^)\n]*\)/g, '$1')
  .replace(/`+([^`\n]+?)`+/g, '$1')
  .replace(/(\*\*|__)(?=\S)([^\n]*?\S)\1/g, '$2')
  .replace(/~~(?=\S)([^\n]*?\S)~~/g, '$1')
  .replace(/(?<![\p{L}\p{N}*])\*(?=\S)([^*\n]*?\S)\*(?![\p{L}\p{N}*])/gu, '$1')
  .replace(/(?<![\p{L}\p{N}_])_(?=\S)([^_\n]*?\S)_(?![\p{L}\p{N}_])/gu, '$1')
  .replace(/\n{3,}/g, '\n\n').trim();
function ttTrichHtml(q) {
  return '<div class="tt-trich" id="tc-trich"><span class="tt-trich-ico">' + icoMau(ICON.quote, 'var(--phu)', 16) + '</span>'
    + '<button type="button" class="tt-trich-chu" data-trich-nhay="' + esc(q.id) + '"><span>' + esc(ttMdChu(q.chu).replace(/\s+/g, ' ')) + '</span></button>'
    + '<button type="button" class="nut-ico nho tt-trich-bo" aria-label="' + CHU_TRICH.bo + '" title="' + CHU_TRICH.bo + '" data-trich-bo>' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>';
}
function ttVeTrich() {   // vẽ / gỡ khối ngay trước ô nhập (#p08 .tc-nhap) – chỉ khi có trang
  if (typeof document === 'undefined' || !document.querySelector) return;
  const cu = document.querySelector('#tc-trich'); if (cu) cu.remove();
  const n = document.querySelector('#p08 .tc-nhap'); if (TT.trich && n) n.insertAdjacentHTML('beforebegin', ttTrichHtml(TT.trich));
}
function ttTrich(id) {   // bấm "Trích dẫn để hỏi tiếp": giữ ≤ 1.200 ký tự (đếm theo ký tự thật, không cắt đôi emoji)
  const x = (D.tin || []).find(y => y.id === id); if (!x) return;
  const k = Array.from(String(x.noidung || '')); if (k.length > TT_TRICH_MAX) bao(CHU_TRICH.dai, 'thongtin');
  TT.trich = {id: x.id, chu: k.slice(0, TT_TRICH_MAX).join('')}; ttVeTrich();
  if (typeof document !== 'undefined' && document.querySelector) { const o = document.querySelector('#tc-o'); if (o) o.focus(); }
}
function ttBoTrich() { TT.trich = null; ttVeTrich(); }
function ttGhep(nd) {   // gửi tin: "> dòng trích" + dòng trống + câu hỏi; câu rỗng → không gửi, giữ khối
  if (!nd || !TT.trich) return nd;
  const q = TT.trich.chu.split('\n').map(l => '> ' + l).join('\n'); ttBoTrich(); return q + '\n\n' + nd;
}
function ttNhay(id) { const e = document.querySelector('#ds-tin .tn[data-tin="' + CSS.escape(id) + '"]'); if (e) ttNhayE(e); }
function ttNhayE(e) {   // cuộn tin vào giữa vùng tin + nháy 1,2 giây (Phieudung PD58); thôi theo đáy (PD57)
  if (typeof CU === 'object') CU.theo = false;
  e.scrollIntoView({block: 'center', behavior: 'smooth'}); e.classList.remove('nhay'); void e.offsetWidth; e.classList.add('nhay');
  setTimeout(() => e.classList.remove('nhay'), 1200);
}
// Cụm c – thanh mốc câu hỏi (BV #14; TC_moc đã duyệt; Quychuan "Thanh mốc câu hỏi"; chữ ĐÃ DUYỆT CHU_TC '13'). Mốc = câu hỏi người dùng
// đang có trong khung (mốc câu trả lời đã ghim – P18 PD67); ≥ 02 mốc mới hiện. Máy tính: vạch ở lề phải 28 px của vùng tin, rê giữ 260 ms
// hiện danh sách 340; điện thoại / khổ < 860: nút "≡ nn/nn" ở đầu màn mở tấm trượt đáy. Bấm mốc → cuộn tới câu + nháy 1,2 giây.
// Học chat-marks.js 85–100, 173–187 (chỉ đọc).
const TT_MOC_GIU = 260;
const ttMocChu = nd => { const d = String(nd || '').split('\n'); let i = 0; while (i < d.length && /^> ?/.test(d[i])) i++;
  const con = d.slice(i).join(' ').replace(/\s+/g, ' ').trim(); return con || d.map(l => l.replace(/^> ?/, '')).join(' ').replace(/\s+/g, ' ').trim(); };
const ttMocDs = (ds, dang, lop, gh) => '<div class="' + lop + '">' + ds.map((c, i) => '<button type="button" class="tt-moc-muc' + (i === dang ? ' on' : '') + '" data-moc="' + i + '"'
  + (gh && gh[i] ? ' aria-label="' + esc(CHU_G1['9'][7].replace('{chữ}', () => c)) + '"><span class="gm" aria-hidden="true">' + icoMau(ICON.pin, 'currentColor', 13) + '</span>' : '>')   // T9-03b QĐ759: dòng mốc ghim
  + esc(c) + '</button>').join('') + '</div>';
const ttMocVach = (n, dang, gh) => n < 2 ? '' : '<div class="tt-moc" id="tc-moc" tabindex="0" role="button" aria-label="' + CHU_TC['13'][0] + '">'
  + Array.from({length: n}, (_, i) => gh && gh[i] ? '<span class="g' + (i === dang ? ' on' : '') + '">' + icoMau(ICON.pin, 'currentColor', 12) + '</span>'   // T9-03b QĐ759 B: mốc câu trả lời đã ghim = icon ghim 12
    : '<i' + (i === dang ? ' class="on"' : '') + '></i>').join('') + '</div>';
const ttMocNut = (n, dang) => n < 2 ? '' : '<button type="button" class="nut-ico tt-moc-nut" id="tc-moc-nut" aria-label="' + CHU_TC['13'][0] + '" title="' + CHU_TC['13'][0]
  + '" data-moc-mo>' + icoMau(ICON.list, 'var(--phu)', 16) + '<span>' + hai(dang + 1) + '/' + hai(n) + '</span></button>';
const ttMocGhim = e => e.classList.contains('ai') && !!e.querySelector('[data-ghim-tin][aria-pressed="true"]');   // T9-03b QĐ759: tin AI đã ghim (cờ A12 → nút)
const ttMocTen = e => { const s = e.querySelector('.tn-noi') ? e.querySelector('.tn-noi').innerText : '';   // mốc ghim: dòng đầu câu trả lời (CDO 119)
  return ttMocGhim(e) ? (s.split('\n').map(x => x.trim()).filter(Boolean)[0] || '') : ttMocChu(s); };
const ttHep = () => (typeof S === 'object' && S.xem === 'mb') || window.innerWidth < 860;
// QĐ753 (ảnh 419 A): hộp mốc cách mép trong vùng tin 24 px, tính cả khi vùng tin có thanh cuộn (cuon = offsetWidth − clientWidth);
// giuaPhai = mép trong viền khung giữa (khối chứa của hộp tuyệt đối – .tc-giua viền 01 px, trước tính từ mép ngoài nên lùi 01 px)
// → khe bong bóng ↔ vạch mốc luôn bằng đệm phải .tc-than.co-moc (67) − 24 − 04 − 20 = 19 px, ở mọi khổ máy tính.
const TT_MOC_LE = 24;
const ttMocPhai = (giuaPhai, thanPhai, cuon) => Math.round(giuaPhai - thanPhai + (cuon || 0) + TT_MOC_LE);
function ttMocDang() {   // câu đang xem = câu cuối có đầu tin nằm trên 1/3 vùng tin; ở đáy → câu cuối
  const ds = TT.moc || [], c = typeof vungCuon === 'function' ? vungCuon() : null; if (!ds.length || !c) return 0;
  if (Math.max(0, c.scrollHeight - c.scrollTop - c.clientHeight) <= 2) return ds.length - 1;
  const goc = c === document.scrollingElement ? 0 : c.getBoundingClientRect().top, moc = goc + c.clientHeight / 3;
  let k = 0; ds.forEach((e, i) => { if (e.getBoundingClientRect().top <= moc) k = i; }); return k;
}
function ttMocDong() { ['#tc-moc-ds', '.tt-nen', '.tt-truot'].forEach(q => document.querySelectorAll(q).forEach(e => e.remove())); clearTimeout(TT.mocHen); }
function ttVeMoc() {   // vẽ lại theo các câu hỏi đang có trong #ds-tin (gọi khi danh sách tin đổi, khi đổi cỡ cửa sổ)
  if (typeof document === 'undefined') return;
  const giua = document.querySelector('#p08 .tc-giua'), than = document.querySelector('#p08 .tc-than'), dau = document.querySelector('#p08 .tc-dau');
  ['#tc-moc', '#tc-moc-nut', '#tc-moc-ds'].forEach(q => { const e = document.querySelector(q); if (e) e.remove(); });
  if (!giua || !than || !dau) return;
  TT.moc = [...document.querySelectorAll('#ds-tin > .tn')].filter(e => e.classList.contains('toi') || ttMocGhim(e));   // T9-03b: câu hỏi + mốc ghim (CPO HOI-T903b: đếm gộp)
  const n = TT.moc.length, hep = ttHep(), dang = ttMocDang();
  than.classList.toggle('co-moc', n >= 2 && !hep); if (n < 2) return;
  if (hep) { const t = dau.querySelector('#tc-tieude'); (t || dau.lastElementChild).insertAdjacentHTML('afterend', ttMocNut(n, dang)); return; }
  giua.insertAdjacentHTML('beforeend', ttMocVach(n, dang, TT.moc.map(ttMocGhim)));
  const v = document.querySelector('#tc-moc'); v.style.right = ttMocPhai(giua.getBoundingClientRect().left + giua.clientLeft + giua.clientWidth, than.getBoundingClientRect().right, than.offsetWidth - than.clientWidth) + 'px';
  const mo = () => { clearTimeout(TT.mocHen); TT.mocHen = setTimeout(ttMocMoDs, TT_MOC_GIU); };
  const thoi = () => { clearTimeout(TT.mocHen); TT.mocHen = setTimeout(() => { const l = document.querySelector('#tc-moc-ds'); if (l && !l.matches(':hover')) l.remove(); }, 200); };
  v.addEventListener('pointerenter', mo); v.addEventListener('focus', mo); v.addEventListener('pointerleave', thoi);
  v.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ttMocMoDs(); } });
}
function ttMocMoDs() {   // danh sách nổi 340 bên trái vạch (bản vẽ TC_moc: lệch phải 30, trên 14)
  const v = document.querySelector('#tc-moc'), giua = document.querySelector('#p08 .tc-giua'); if (!v || !giua || document.querySelector('#tc-moc-ds')) return;
  giua.insertAdjacentHTML('beforeend', ttMocDs(TT.moc.map(ttMocTen), ttMocDang(), 'tt-moc-ds', TT.moc.map(ttMocGhim)));
  const l = giua.lastElementChild; l.id = 'tc-moc-ds'; l.style.right = (parseFloat(v.style.right) + 30) + 'px';
  l.addEventListener('pointerleave', () => { TT.mocHen = setTimeout(() => { if (!v.matches(':hover')) l.remove(); }, 200); });
}
function ttMocTruot() {   // điện thoại: tấm trượt đáy "Câu hỏi trong cuộc trò chuyện"
  ttMocDong(); const ds = TT.moc.map(ttMocTen);
  $('#h-them').insertAdjacentHTML('afterend', '<div class="tt-nen"></div><div class="tt-truot" role="dialog" aria-label="' + CHU_TC['13'][0] + '"><div class="tt-truot-dau"><b>' + CHU_TC['13'][0]
    + '</b><button type="button" class="nut-ico" aria-label="Đóng" data-moc-dong>' + icoMau(ICON.x, 'var(--phu)', 18) + '</button></div>' + ttMocDs(ds, ttMocDang(), 'tt-truot-ds', TT.moc.map(ttMocGhim)) + '</div>');
}
function ttMocNhay(i) { ttMocDong(); const e = (TT.moc || [])[i]; if (e) ttNhayE(e); }
function ttMocCapNhat() {   // cuộn: chỉ đổi câu đang xem
  const k = ttMocDang(), v = document.querySelector('#tc-moc'), nut = document.querySelector('#tc-moc-nut span');
  if (v) [...v.children].forEach((e, i) => e.classList.toggle('on', i === k));
  if (nut) nut.textContent = hai(k + 1) + '/' + hai((TT.moc || []).length);
}
if (typeof document !== 'undefined' && document.addEventListener) {
  let hen = 0; const sau = f => { if (!hen) hen = requestAnimationFrame(() => { hen = 0; f(); }); };
  document.addEventListener('scroll', () => sau(ttMocCapNhat), true);
  window.addEventListener('resize', () => sau(ttVeMoc));
  window.addEventListener('resize', () => document.querySelectorAll('#ds-tin .tn.ai.mo').forEach(nhanVua));   // SUA-C907-NHAN (QĐ772): đổi khổ → đo lại nhãn
  document.addEventListener('click', ev => { if (ev.target && ev.target.classList && ev.target.classList.contains('tt-nen')) ttMocDong(); });
  const ds = document.querySelector('#ds-tin'); if (ds && typeof MutationObserver === 'function') new MutationObserver(() => sau(ttVeMoc)).observe(ds, {childList: true});
}
// Cụm d – nút chọn nhanh (BV #21; chữ ĐÃ DUYỆT CHU_TC '10'; CDA phiếu 23 mục 45 (4)): đọc 02 dạng `phu.chon_nhanh` – mảng (tin lưu
// trước cụm d) / đối tượng {nhan, cau_hoi, lua_chon}; kiểm kiểu, cắt lại trần như máy chủ (phòng dữ liệu sửa tay); chỉ tin AI CUỐI vẽ.
const TT_CN = {nhan: 20, cau_hoi: 200, lua: 40, so: 4};
const TT_CN_DK = /[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069]/g;   // = congai._RE_DIEU_KHIEN máy chủ (CDA 45.2 NÊN, CPO T707-D-LOC)
const ttCnChu = (x, n) => typeof x === 'string' ? Array.from(x.replace(TT_CN_DK, ' ').replace(/\s+/g, ' ').trim()).slice(0, n).join('') : '';
function ttCnDoc(phu) {
  const v = phu && phu.chon_nhanh, o = Array.isArray(v) ? {lua_chon: v} : (v && typeof v === 'object' ? v : null); if (!o) return null;
  const ds = Array.isArray(o.lua_chon) ? o.lua_chon.map(x => ttCnChu(x, TT_CN.lua)).filter(Boolean).slice(0, TT_CN.so) : [];
  return ds.length ? {nhan: ttCnChu(o.nhan, TT_CN.nhan), cau_hoi: ttCnChu(o.cau_hoi, TT_CN.cau_hoi), lua_chon: ds} : null;
}
function ttCnHtml(x, ds) {
  if (!Array.isArray(ds) || ds[ds.length - 1] !== x) return '';   // chỉ tin AI cuối (đã có tin sau / tải thêm tin cũ → không vẽ)
  const c = ttCnDoc(x.phu); if (!c) return '';
  const dau = c.nhan || c.cau_hoi ? '<div class="tt-cn-dau">' + (c.nhan ? '<span class="tt-cn-nhan">' + esc(c.nhan) + '</span>' : '')
    + (c.cau_hoi ? '<span>' + esc(c.cau_hoi) + '</span>' : '') + '</div>' : '';   // hàng "{NHÃN} {câu hỏi}" khi có ít nhất 01 trong 02
  return '<div class="tt-cn">' + dau + '<div class="tt-cn-ds">' + c.lua_chon.map(l => '<button type="button" class="chip" data-cn="' + esc(l) + '">'
    + esc(l) + '</button>').join('') + '<button type="button" class="chip tt-cn-khac" data-cn-khac>' + CHU_TC['10'][2] + '</button></div></div>';
}
const ttCnBo = () => document.querySelectorAll('#ds-tin .tt-cn').forEach(e => e.remove());   // đang gửi câu mới → bỏ nút của tin AI cũ
const ttChep = () => CHU_TC['11'][4];   // chữ ĐÃ DUYỆT '11' "Sao chép" cho nút chép dòng mô hình (khối chưa nạp → giữ chữ cũ "Chép")
// </THAOTAC>
// <TUADUNG> 0.11.0 P16 T7-08 PD59 + PD60 (BV #19, #22; QĐ409, QĐ450; bản vẽ đã duyệt 68.Banve_Trochuyen_0110 tc0110.js dòng 368 (dòng
// "Đã dừng trả lời."), 374 (nút Tua lại dưới tin người dùng), 399–404 (nút dừng kiểu Claude Code), 441–442 (hộp tua lại); chữ ĐÃ DUYỆT
// CHU_TC '4c', '7', '8' (QĐ455); câu 409 / 404 / 400 do máy chủ trả – QĐ750, QĐ752, QĐ358; A23, A24 của T7-01, T7-02).
// Hộp tua lại cùng kiểu hộp xóa đã duyệt (p14HopXoa): tiêu điểm vào "Hủy"; Esc / Hủy / ✕ trả tiêu điểm về nút đã mở (SUA-T507).
// CPO T708-LAMRO-CHOT: dòng "Đã dừng trả lời." cho mọi tin AI 'dung' trừ tin kế tiếp là tin xin duyệt (lượt dừng chờ duyệt);
// "Thử lại" ('8' ô 2) thuộc khối lỗi – không làm ở đây.
// Học từ mã gốc (tailieu/Songuongoc.md): dashboard/app.js 87–117 (dừng đúng lượt đang xem), 3604–3628 (hỏi trước, lỗi đang chạy báo câu
// riêng, xong thì mở lại cuộc + đặt câu hỏi vào ô nhập) – chỉ đọc, viết lại (QĐ434); không lấy confirm() / alert() (hộp trong trang).
const TD = {nut: null, tua: false, dungId: null};
const TD_VUONG = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><rect x="1" y="1" width="12" height="12" rx="2.5" fill="var(--xanh-chu)"/></svg>';
const tdCoTrang = () => typeof document !== 'undefined' && !!document.querySelector;
// PD60 – dòng đã dừng: (a) người bấm Dừng, (b) máy chủ chặn công cụ lạ → hiện; (c) dừng chờ duyệt (tin kế tiếp xin_duyet) → không
const tdDaDung = (x, ds, i) => !!x && x.vai === 'ai' && x.trangthai === 'dung'
  && !(ds && i != null && ds[i + 1] && ds[i + 1].phu && ds[i + 1].phu.loai === 'xin_duyet');
const tdDungHtml = () => '<div class="tn-dung">' + icoMau(ICON.square, 'var(--phu)', 12) + '<span>' + esc(CHU_TC['8'][0]) + '</span></div>';
// PD60 – nút Dừng + phím Esc
const tdDangDung = () => !!TD.dungId && TD.dungId === LUOT.id;   // đã gửi lệnh dừng, chờ sự kiện `dung` của luồng
const tdNutHtml = dang => dang ? icoMau(ICON.loader, 'var(--xanh-chu)', 16) : TD_VUONG;
const tdNhanHtml = () => esc(CHU_TC['7'][0]) + '<kbd>' + esc(CHU_TC['7'][1]) + '</kbd>';
function tdVeNutDung() {
  if (!tdCoTrang()) return; const n = $('#tc-dung'); if (!n) return; const dang = tdDangDung();
  n.disabled = dang; n.innerHTML = tdNutHtml(dang); n.setAttribute('aria-label', CHU_TC['7'][0] + ' (' + CHU_TC['7'][1] + ')');
  const nh = n.nextElementSibling; if (nh) nh.innerHTML = tdNhanHtml(); }
async function tdDung() {   // A23: dừng đúng lượt đang xem; kết quả về qua luồng sự kiện (`dung` → xongLuot vẽ tin đã lưu)
  const id = LUOT.id; if (!id || S.tc !== 'dang' || tdDangDung()) return;
  TD.dungId = id; tdVeNutDung();
  try { await api('/trochuyen/luot/' + encodeURIComponent(id) + '/dung', {}); }
  catch (e) { TD.dungId = null; tdVeNutDung(); bao(cau(e.message), 'loi'); } }
if (tdCoTrang() && document.addEventListener) document.addEventListener('keydown', ev => {   // đăng ký TRƯỚC bộ Esc chung (cuối tệp)
  if (ev.key !== 'Escape' || ev.defaultPrevented || S.tc !== 'dang' || !LUOT.id) return;
  const p = $('#p08'); if (!p || p.hidden) return;
  if ($$('.lop').some(e => !e.hidden) || $$('.tha').some(e => !e.hidden)) return;   // đang mở hộp / bảng thả: Esc đóng nó trước
  ev.preventDefault(); tdDung(); });
// PD59 – nút Tua lại + hộp hỏi
function tdHopHtml(id) {
  const C = CHU_TC['4c'];
  return '<div class="hop" role="dialog" aria-modal="true" aria-labelledby="tua-t"><div class="hop-dau">' + icoMau(ICON['rotate-ccw'], 'var(--chu)', 18)
    + '<b id="tua-t" class="f1">' + esc(C[0]) + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_TC['20'][6]) + '">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>'
    + '<div class="hop-than t13">' + esc(C[1]) + '</div><div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(C[2]) + '</button>'
    + '<button type="button" class="btn btn-chinh" data-tua-ok="' + esc(id) + '">' + icoMau(ICON['rotate-ccw'], 'currentColor', 16) + esc(C[3]) + '</button></div></div>';
}
function tdHopTua(id, nut) {
  TD.nut = nut || null; const h = tdHopHtml(id);
  const e = $('#h-tua'); if (e) e.innerHTML = h; else { const k = $('#khung'); if (!k) return; k.insertAdjacentHTML('beforeend', '<div class="lop" id="h-tua" hidden>' + h + '</div>'); }
  mo('h-tua'); const n = $('#h-tua .hop-chan [data-dong]'); if (n) n.focus(); }   // không lấy lại được → tiêu điểm vào "Hủy" (WCAG 2.4.3)
function tdVeNut() {   // đóng hộp → tiêu điểm về nút Tua lại đã mở (hàng nút hiện khi tin có tiêu điểm – :focus-within)
  const n = TD.nut; TD.nut = null; if (n && n.isConnected && n.focus) n.focus(); }
if (tdCoTrang() && document.addEventListener) {
  document.addEventListener('keydown', ev => {
    const h = $('#h-tua'); if (ev.key !== 'Escape' || !h || h.hidden) return; ev.preventDefault(); dongHop(); tdVeNut(); });
  document.addEventListener('click', ev => {
    if (ev.target.closest && ev.target.closest('#h-tua [data-dong]')) setTimeout(tdVeNut, 0); }); }
// Câu hỏi đã gửi kèm trích dẫn (ttGhep: "> dòng" + dòng trống + câu hỏi) → tách lại: phần trích về khối trích, câu hỏi về ô nhập
const tdTach = s => { const m = /^((?:>[^\n]*\n)+)\n([\s\S]*)$/.exec(String(s ?? ''));
  return m ? {trich: m[1].replace(/\n$/, '').split('\n').map(l => l.replace(/^> ?/, '')).join('\n'), hoi: m[2]} : {trich: null, hoi: String(s ?? '')}; };
function tdVeONhap(nd) {
  const k = tdTach(nd); if (k.trich != null) { TT.trich = {id: '', chu: k.trich}; ttVeTrich(); }
  if (!tdCoTrang()) return; const o = $('#tc-o'); if (o) { o.value = k.hoi; if (typeof onCao === 'function') onCao(o); o.focus(); } }
async function tdTua(id) {   // A24: xóa hẳn câu hỏi + mọi tin sau (máy chủ chặn 409 khi đang trả lời / chờ duyệt / chờ kiểm / AI đã đổi dữ liệu)
  const x = (D.tin || []).find(y => y.id === id); if (!x || TD.tua) return;
  TD.tua = true; dongHop();
  try { await api('/trochuyen/tin/' + encodeURIComponent(id) + '/tualai', {}); }
  catch (e) { bao(cau(e.message), 'loi'); return; }
  finally { TD.tua = false; }
  if (D.htId) await moHt(D.htId);
  tdVeONhap(x.noidung); }
if (tdCoTrang()) tdVeNutDung();
// </TUADUNG>
// <GHIMTIN> 0.11.0 P18 T9-03a – PD67 J04 ghim tin, phần giao diện a (QĐ557 J04; BV #16 = bản vẽ VE-0110 trạng thái 'thaotac'; CDO
// 112.Sansang_T903 (06 trạng thái TẠM: khong · mot · dai · menu_thanh · loi · mat_thanh); chữ QĐ568 (8), (9), (10) = CHU_G1; lỗi khác TẠM
// P14-03 CHU_P14B.loi; QĐ759–QĐ762; CDA phiếu 23 mục 70.3). Máy chủ T9-02: A29 POST /trochuyen/tin/{id}/ghim {ghim} → {ghim} · 409 {ma}
// `ghim_day` | `chi_tra_loi` · 404; A30 GET /trochuyen/{ma}/ghim → {ds:[{tin_id, chu, dat_luc}]} (mới nhất trước); A12 cờ `ghim` ở tin `ai`.
// Nút "Ghim tin" chỉ ở tin `ai` có chữ (M3 = B); tin đã ghim → icon pin-off --xanh-chu, nhãn "Bỏ ghim", aria-pressed (QĐ571 (3)).
// Thanh: 0 ghim → ẩn; ghim mới nhất + "+{n} ghim" dạng CHỮ khi ≥ 02 ghim (QĐ760: T9-03b đổi thành nút mở danh sách); ⋯ "Tùy chọn ghim"
// → menu chỉ "Bỏ ghim" (ghim đầu – học pin-bar của mã tham khảo); bấm chữ ghim → nhảy tới tin, nháy 02 giây (M2; nháy khác giữ 1,2 giây);
// tin chưa tải → lật trang `truoc` (PD48) tới khi thấy / hết lịch sử; không còn → chữ ghim màu --phu + hộp báo thông tin QĐ568 (9).
// Không lưu ghim ở trình duyệt (0 localStorage); chữ ghim qua esc(); trang chỉ đọc khóa `ma` của 409.
const GT = {ds: [], ht: null, dang: false, mat: null, xoa: false, mo: false, mats: []}, GT_LAT_TOI_DA = 20;   // T9-03b: mo = danh sách ghim mở; mats = tin đã ghim báo mất (QĐ762)   // lật trang tối đa 20 lần × 200 tin (CDA 70.3: có điểm dừng)
const gtCo = x => !!x && x.vai === 'ai' && String(x.noidung || '').trim() !== '';   // M3 = B: tin AI đã lưu, có chữ
const CHU_GT_TRONG = 'Câu trả lời đã ghim';   // TẠM P18-01 cột A (CDO) – chờ anh chốt (QĐ780 gom chữ); B = CHU_G1['9'][0]
const gtChu = s => ttMdChu(s).replace(/\s+/g, ' ').trim() || CHU_GT_TRONG;   // chữ thường 01 dòng (như khối trích L3b); tin không có chữ
// (chỉ ảnh, ảnh không chú thích) → chữ thay ở thanh ghim, danh sách ghim, nhãn đọc "Đi tới tin đã ghim: …" (P18-01)
const gtViec = bo => (bo === 'dau' ? CHU_G1['9'][5] : bo ? CHU_G1['9'][6] : CHU_G1['8'][0]).toLowerCase();   // {việc} của TẠM P14-03 = chữ nút viết thường (T9-03b: 'dau' = đưa lên đầu)
function gtNut(x) {   // nút trong hàng thao tác tin AI (cùng cỡ nút Trích dẫn: 28 × 28, điện thoại 44 × 44)
  if (!gtCo(x) || GT.xoa) return '';   // cuộc trong mục Đã xóa chỉ đọc → không Ghim tin / Bỏ ghim (QĐ727 (1), CPO T903a-SUA)
  const on = !!x.ghim, nhan = on ? CHU_G1['9'][6] : CHU_G1['8'][0];
  return '<button class="nut-ico nho tt-nut gt-nut" aria-label="' + esc(nhan) + '" title="' + esc(nhan) + '" aria-pressed="' + on + '" data-ghim-tin="' + esc(x.id) + '">'
    + icoMau(ICON[on ? 'pin-off' : 'pin'], on ? 'var(--xanh-chu)' : 'var(--phu)', 15) + '</button>';
}
function gtVeNut(x) {   // vẽ lại 01 nút, giữ tiêu điểm bàn phím
  const o = document.querySelector('.tn[data-tin="' + CSS.escape(x.id) + '"] [data-ghim-tin]'); if (!o) return;
  const tieu = document.activeElement === o; o.outerHTML = gtNut(x);
  if (tieu) { const n = document.querySelector('.tn[data-tin="' + CSS.escape(x.id) + '"] [data-ghim-tin]'); if (n) n.focus(); }
  if (typeof ttVeMoc === 'function') ttVeMoc();   // T9-03b QĐ759: mốc ghim trên thanh mốc theo cờ ghim mới
}
function gtLoi(e, bo) {   // 409 ghim_day → chữ (10); 404 (tin / cuộc không còn) → chữ (9) + nạp lại; khác → TẠM P14-03
  if (e.status === 401) return;
  if (e.status === 409 && e.ma === 'ghim_day') { bao(CHU_G1['10'][0], 'loi'); return; }
  if (e.status === 404) { bao(CHU_G1['9'][8], 'thongtin'); gtNap(); return; }
  bao(CHU_P14B.loi.replace('{việc}', gtViec(bo)), 'loi');
}
async function gtGhim(id, ghim) {   // A29 – nút ở tin và mục "Bỏ ghim" của thanh
  if (GT.dang) return; GT.dang = true; const x = (D.tin || []).find(y => y.id === id);
  try { const r = await api('/trochuyen/tin/' + encodeURIComponent(id) + '/ghim', {ghim: !!ghim}); if (x) { x.ghim = !!(r && r.ghim); gtVeNut(x); } }
  catch (e) { gtLoi(e, !ghim); return; }
  finally { GT.dang = false; }
  await gtNap();
}
async function gtDau(id) {   // T9-03b "Đưa lên đầu": A29 {len_dau: true} (CDA 70.3) rồi nạp lại A30
  if (GT.dang) return; GT.dang = true;
  try { await api('/trochuyen/tin/' + encodeURIComponent(id) + '/ghim', {len_dau: true}); }
  catch (e) { gtLoi(e, 'dau'); return; }
  finally { GT.dang = false; }
  await gtNap();
}
async function gtNap() {   // A30 của cuộc đang mở; đổi cuộc giữa chừng → bỏ kết quả; lỗi đọc → không vẽ thanh (màn giữ nguyên)
  const id = D.htId;
  if (GT.ht !== id) { GT.mat = null; GT.mats = []; GT.mo = false; }   // T9-03b: đổi cuộc → bỏ dấu tin mất, đóng danh sách; cùng cuộc giữ dấu (QĐ762)
  if (!id) { GT.ds = []; GT.ht = null; GT.xoa = false; gtVe(); return; }
  try { const d = await api('/trochuyen/' + encodeURIComponent(id) + '/ghim'); if (D.htId !== id) return; GT.ds = (d && d.ds) || []; }
  catch (e) { if (D.htId !== id) return; GT.ds = []; }
  GT.ht = id; GT.mats = GT.mats.filter(x => GT.ds.some(g => g.tin_id === x)); if (GT.mat && !GT.mats.includes(GT.mat)) GT.mat = null;
  gtVe();
}
const gtBa = (id, dong, dau) => {   // ⋯ "Tùy chọn ghim" + menu: thanh (ghim đầu) và dòng danh sách; ghim đầu không có "Đưa lên đầu" (học pin-bar)
  const C = CHU_G1['9'];
  return '<button type="button" class="nut-ico gt-ba" aria-label="' + esc(C[4]) + '" title="' + esc(C[4]) + '" aria-haspopup="menu" aria-expanded="false" data-ghim-ba' + (dong ? '="1"' : '') + '>'
    + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button>'
    + '<div class="tcm-menu gt-menu" role="menu" aria-label="' + esc(C[4]) + '" hidden>'
    + (dau ? '<button type="button" role="menuitem" data-ghim-dau="' + esc(id) + '">' + icoMau(ICON.pin, 'var(--chu)', 16) + '<span>' + esc(C[5]) + '</span></button>' : '')
    + '<button type="button" role="menuitem" data-ghim-bo="' + esc(id) + '">' + icoMau(ICON['pin-off'], 'var(--chu)', 16) + '<span>' + esc(C[6]) + '</span></button></div>';   // QĐ761: màu chữ thường
};
function gtDsHtml(ds) {   // T9-03b danh sách ghim (VT-08 ds / menu / mat TẠM, CDO 105): đè đúng chỗ thanh, mới nhất trước; tin mất hiện câu (9) luôn (QĐ762)
  const C = CHU_G1['9'], ten = C[2].replace('{n}', hai(ds.length));
  return '<div class="gt-ds" role="region" aria-label="' + esc(ten) + '"><div class="gt-dau"><b>' + esc(ten) + '</b>'
    + '<button type="button" class="gt-thu" aria-expanded="true" data-ghim-ds>' + esc(C[3]) + icoMau(ICON['chevron-up'], 'var(--phu)', 14) + '</button></div><div class="gt-list">'
    + ds.map((g, i) => { const chu = gtChu(g.chu), mat = GT.mat === g.tin_id || GT.mats.includes(g.tin_id);
      return '<div class="gt-dong' + (mat ? ' mat' : '') + '"><button type="button" class="gt-di" data-ghim-di="' + esc(g.tin_id) + '" aria-label="' + esc(C[7].replace('{chữ}', () => chu)) + '">'
        + icoMau(ICON.pin, mat ? 'var(--phu)' : 'var(--xanh-chu)', 15) + '<span class="x"><span class="l">' + esc(chu) + '</span>'
        + (mat ? '<span class="g">' + esc(C[8]) + '</span>' : '') + '</span></button>' + (GT.xoa ? '' : gtBa(g.tin_id, true, i > 0)) + '</div>'; }).join('')
    + '</div></div>';
}
function gtVe() {
  const b = typeof document !== 'undefined' && document.querySelector && document.querySelector('#tc-ghim'); if (!b) return;
  const ds = GT.ht === D.htId ? GT.ds : [], C = CHU_G1['9'];
  if (!ds.length) { b.hidden = true; b.innerHTML = ''; return; }
  const g = ds[0], chu = gtChu(g.chu), mat = GT.mat === g.tin_id || GT.mats.includes(g.tin_id), mo = GT.mo && ds.length > 1;
  b.hidden = false;
  b.innerHTML = icoMau(ICON.pin, 'var(--xanh-chu)', 15) + '<b>' + esc(C[0]) + '</b>'
    + '<button type="button" class="gt-chu' + (mat ? ' mat' : '') + '" data-ghim-di="' + esc(g.tin_id) + '" aria-label="' + esc(C[7].replace('{chữ}', () => chu)) + '">' + esc(chu) + '</button>'
    + (ds.length > 1 ? '<button type="button" class="gt-them" aria-expanded="' + mo + '" data-ghim-ds>' + esc(C[1].replace('{n}', hai(ds.length - 1)))
      + icoMau(ICON['chevron-down'], 'var(--phu)', 14) + '</button>' : '')   // QĐ760: nút mở danh sách (T9-03a: chữ)
    + (GT.xoa ? '' : gtBa(g.tin_id, false, false))   // Đã xóa: không ⋯ (menu chỉ có "Bỏ ghim")
    + (mo ? gtDsHtml(ds) : '');
  gtDatTren();
}
function gtDatTren() {   // điện thoại: dính ngay dưới đầu màn cuộc (56 + cao .tc-dau – xuống dòng thì cao đổi); máy tính: ngang đúng cột
  // tin #ds-tin (cột 860 canh giữa, thanh mốc co-moc thêm đệm phải, thanh cuộn của .tc-than làm cột hẹp lại – thanh ghim nằm ngoài
  // .tc-than nên đo mép thật, CDO số đo 112: 1440 x 544–1340, 1024 x 541–927 theo cột tin)
  const b = document.querySelector('#tc-ghim'), d = document.querySelector('#p08 .tc-dau'); if (!b || !d || !b.style) return;
  b.style.setProperty('--tc-ghim-tren', (56 + d.getBoundingClientRect().height) + 'px');   // G02: số thô, không offsetHeight
  const t = document.querySelector('#ds-tin'), h = document.querySelector('#p08 .tc-than');
  if (!t || !h || !t.getBoundingClientRect || !t.offsetWidth) return;
  const a = t.getBoundingClientRect(), c = h.getBoundingClientRect();
  b.style.setProperty('--gt-trai', Math.max(0, a.left - c.left) + 'px'); b.style.setProperty('--gt-phai', Math.max(0, c.right - a.right) + 'px');
}
function gtMenu(mo, nut) {   // ⋯ "Tùy chọn ghim" của thanh (mặc định) hoặc của 01 dòng danh sách (nut): mở 01 menu, đóng các menu khác
  document.querySelectorAll('#tc-ghim .gt-menu').forEach(m => { m.hidden = true; });
  document.querySelectorAll('#tc-ghim [data-ghim-ba]').forEach(n => n.setAttribute('aria-expanded', 'false'));
  const n = nut || document.querySelector('#tc-ghim [data-ghim-ba]'), m = n && n.nextElementSibling;
  if (!mo || !m || !m.classList.contains('gt-menu')) return;
  m.hidden = false; n.setAttribute('aria-expanded', 'true'); const i = m.querySelector('[role="menuitem"]'); if (i) i.focus();
}
function gtDs(mo, tra) {   // T9-03b mở / đóng danh sách ghim ("+{n} ghim", "Thu gọn", Esc, bấm ngoài); tra = trả tiêu điểm
  GT.mo = !!mo; gtVe();
  if (!tra) return;
  const n = document.querySelector(mo ? '#tc-ghim .gt-thu' : '#tc-ghim .gt-them'); if (n) n.focus();
}
async function gtDi(id) {   // nhảy tới tin đã ghim: đã tải → cuộn + nháy 02 giây; chưa tải → lật trang `truoc`; hết lịch sử → báo (9)
  const tim = () => document.querySelector('#ds-tin .tn[data-tin="' + CSS.escape(id) + '"]');
  const ht = D.htId; let e = tim();
  const cho = async () => { for (let k = 0; k < 100 && P14.dangTin && D.htId === ht; k++) await new Promise(r => setTimeout(r, 50)); };   // CDA N1: đang tải tin cũ (cuộn lên) → chờ, không đếm vòng trống
  for (let i = 0; !e && i < GT_LAT_TOI_DA && P14.tinCu && D.htId === ht; i++) { await cho(); await p14TinCu(200); e = tim(); }
  if (D.htId !== ht) return;
  if (!e) {   // T9-03b (CPO ĐÍNH CHÍNH HOI-T903b (2), CDA XET-T903b-A12): nạp lại A30; còn tin_id → moHt (A12) 01 lần rồi tìm lại
    await gtNap(); if (D.htId !== ht) return;
    if (GT.ds.some(g => g.tin_id === id) && typeof moHt === 'function') { await moHt(ht); if (D.htId !== ht) return; e = tim(); }
  }
  if (!e) { GT.mat = id; if (!GT.mats.includes(id)) GT.mats.push(id); gtVe(); bao(CHU_G1['9'][8], 'thongtin'); return; }
  if (GT.mo) { GT.mo = false; gtVe(); }   // danh sách đè lên vùng tin → thu lại trước khi cuộn tới tin
  if (typeof CU === 'object') CU.theo = false;
  e.scrollIntoView({block: 'center', behavior: 'smooth'}); e.classList.remove('nhay', 'nhay2'); void e.offsetWidth; e.classList.add('nhay2');
  setTimeout(() => e.classList.remove('nhay2'), 2000);
}
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('click', ev => {   // bấm ngoài menu → đóng menu; bấm ngoài thanh ghim → thu danh sách (T9-03b, học chat-pins)
    const e = ev.target; if (!e || !e.closest) return;
    if (!e.closest('#tc-ghim .gt-menu,[data-ghim-ba]')) { const m = document.querySelector('#tc-ghim .gt-menu:not([hidden])'); if (m) gtMenu(false); }
    if (GT.mo && !e.closest('#tc-ghim')) gtDs(false); });
  document.addEventListener('keydown', ev => {   // Esc: đóng menu trước, lần sau thu danh sách ghim (trước bộ Esc chung – không dừng lượt)
    if (ev.key !== 'Escape') return;
    if (document.querySelector('#tc-ghim .gt-menu:not([hidden])')) { const n = document.querySelector('#tc-ghim [data-ghim-ba][aria-expanded="true"]');
      ev.preventDefault(); ev.stopImmediatePropagation(); gtMenu(false); if (n) n.focus(); }
    else if (GT.mo) { ev.preventDefault(); ev.stopImmediatePropagation(); gtDs(false, true); } }, true);
  if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('resize', () => { if (GT.ds.length) gtDatTren(); });
  const dsTin = document.querySelector && document.querySelector('#ds-tin');   // cột tin đổi rộng (thanh cuộn hiện / ẩn, thanh mốc) → đo lại
  if (dsTin && typeof ResizeObserver === 'function') new ResizeObserver(() => { if (GT.ds.length) gtDatTren(); }).observe(dsTin);
}
// </GHIMTIN>
function tinHtml(x) {   // 0.11.0 PD85: gọi qua map → arguments[2] = danh sách tin của cuộc (tin xin duyệt cần tin sau cùng cùng dấu – R8)
  if (x.vai === 'nguoi') return (typeof p13TruocHoi === 'function' ? p13TruocHoi(arguments[2], arguments[1]) : '') + '<div class="tn toi" data-tin="' + esc(x.id) + '"><div class="tn-noi">' + esc(x.noidung).replace(/\n/g, '<br>') + '</div>'
    + (typeof tkTinHtml === 'function' ? tkTinHtml(x) : '')   // T8-05 PD61: thẻ tệp của tin (CSS order:-1 → hiện trên bong bóng)
    + (typeof ttHang === 'function' ? ttHang(x) : '') + '</div>';   // T7-07 PD58: hàng nút dưới tin (data-tin: nhảy về tin gốc)
  if (x.phu && x.phu.loai === 'da_tom') return typeof p13DongTom === 'function' ? p13DongTom(x) : '';   // 0.11.0 P13 T3-06: dòng báo đã tóm (cờ TẮT → không vẽ)
  if (x.phu && (x.phu.loai === 'xin_duyet' || x.phu.loai === 'ket_duyet')) return xdHtml(x, arguments[2]);   // 0.11.0 PD85: trước nhánh hethong – 0 nút "Mở Mô hình AI" (QĐ350)
  if (x.phu && (x.phu.loai === 'de_xuat_kynang' || x.phu.loai === 'ket_dexuat_kynang')) return dxkHtml(x);   // 0.11.0 P21 T4-08 (PD113): thẻ đề xuất kỹ năng – trước nhánh hethong (0 khối lỗi, 0 "Mở Mô hình AI")
  if (x.vai === 'hethong') return '<div class="tn-bao do">' + ICON['circle-alert'] + '<span class="f1">' + cum(x.noidung) + '</span>'
    + (x.phu && x.phu.loai === 'luot_cat' ? '' : '<button class="btn btn-phu nho" data-trang="13">Mở Mô hình AI</button>') + '</div>';   // QĐ350
  return '<div class="tn ai" data-tin="' + esc(x.id) + '"><div class="tn-noi">'   // 0.11.0 T7-05: QĐ461 bỏ ô biểu tượng AI
    + (typeof huTin === 'function' ? huTin(x) : '')   // PD56: ✓ "Đã chạy nn bước" gập sẵn
    + (typeof veMd === 'function' ? '<div class="mk">' + veMd(x.noidung) + '</div>'   // 0.11.0 T7-04 PD54: markdown (khối <MD>)
      : cum(x.noidung).split(/\n{2,}/).map(o => '<p>' + o.replace(/\n/g, '<br>') + '</p>').join(''))
    + (typeof tdDaDung === 'function' && tdDaDung(x, arguments[2], arguments[1]) ? tdDungHtml() : '')   // T7-08 PD60: "Đã dừng trả lời." (bản vẽ dòng 368)
    + (typeof huNguon === 'function' ? huNguon(x) : '')   // PD56: "Nguồn · nn" gập sẵn dưới câu trả lời
    + (typeof xdChip === 'function' ? xdChip(x) : '')   // 0.11.0 PD85: chip tệp AI tạo (Tải về; trang web thêm Xem)
    + (typeof ttCnHtml === 'function' ? ttCnHtml(x, arguments[2]) : '')   // T7-07 PD58 cụm d: nút chọn nhanh – chỉ tin AI cuối
    + (x.ghim_hong || x.md_hong ? '<div class="tn-meta mh-vang"' + ((x.ghim_hong || x.md_hong || {}).loi_ct ? ' title="' + esc((x.ghim_hong || x.md_hong).loi_ct) + '"' : '') + '>' + icoMau(ICON['circle-alert'], 'var(--xem)', 13) + '<span>' + chuGhimHong(x) + '</span></div>' : '')
    + (typeof nhanhTin === 'function' ? nhanhTin(x) : '')   // T8-06 06-4: "Hãng chưa nhận Trả lời nhanh…" (phu.tocdo chuan)
    + '<div class="tn-meta"' + (tieuTraLoi(x) ? ' title="' + esc(tieuTraLoi(x)) + '"' : '') + '>' + (typeof nhanHtml === 'function' ? nhanHtml(x) : cum(nhanTraLoi(x))) + '<button class="nut-ico nho" title="' + (typeof ttChep === 'function' ? ttChep() : 'Chép') + '" aria-label="' + (typeof ttChep === 'function' ? ttChep() : 'Chép') + '" data-chep-tin="' + esc(x.id) + '">' + ICON.copy + '</button>'
    + (typeof ttAi === 'function' ? ttAi(x) : '') + '</div></div></div>';   // T7-07 PD58: giờ, Trích dẫn, cảm xúc (ẩn lúc nghỉ)
}
function veTin(ds, giu) { D.tin = ds; $('#ds-tin').innerHTML = ds.map(tinHtml).join(''); S.tc = ds.length ? 'co' : 'rong'; ve();
  if (typeof hcVe === 'function') hcVe();   // 0.11.0 T8-04: câu chờ chỉ hiện ở đúng cuộc của nó (cuộc mới / cuộc khác → ẩn)
  if (ds.length && typeof P14 !== 'undefined' && P14.mbDs) p14MbDs(false);   // P14 điện thoại: có tin trong cuộc → màn cuộc
  const c = vungCuon(); if (c && !giu) c.scrollTop = c.scrollHeight;   // SUA-P3: vùng cuộn thật; `giu` = người đọc đã cuộn lên
  if (typeof cuonSau === 'function') cuonSau(giu); }   // T7-06 PD57: vẽ lại cả cuộc → theo đáy (không giữ) / chỉ cập nhật nút + mép (giữ)
async function napTroChuyen() {
  if (typeof p14MbDs === 'function') p14MbDs(true);   // P14 điện thoại: vào Trò chuyện AI = màn danh sách (TC_menu_390)
  try { if (typeof p14NapNhom === 'function') await p14NapNhom(); await napDsHt();
    if (!(D.ht || []).length && typeof p14MbDs === 'function') p14MbDs(false);   // điện thoại chưa có cuộc nào → vào thẳng màn cuộc mới   // P14 2b: thư mục; T5-05: 20 / lần (gioihan 21); 0.11.0 P13 T3-06: `nen_bat` cờ toàn hệ thống (cuộc mới chưa mở lần nào)
    const md = D.md || await api('/mohinh').catch(() => null); if (md) D.md = md;
    await napDsMh(); veNutMh();   // QĐ178 (Z10): bỏ ô chọn nguồn đầu cuộc, nút chọn mô hình dưới khung nhập
    if (typeof goiNapTT === 'function') goiNapTT();   // 0.11.1 T10-12a: trạng thái gọi giọng (máy chủ tự tính) → nút Gọi bằng giọng
  } catch (e) { if (e.status && e.status !== 401) bao(cau(e.message), 'loi'); }
}
// <HU2> 0.11.0 P16 T7-05 PD56: hiệu ứng "đang nghĩ" HU2 (QĐ472; bản bấm thử 61.Trochuyen_AI_Toiuu/2.Hieuung_Suynghi) – 04 giai đoạn
// đổi theo SỰ KIỆN, không theo mốc giây: vừa gửi "Đang suy nghĩ…" → có bước công cụ "Đang chạy công cụ (nn bước)" + bước mới nhất
// (kèm tham số rút gọn, chỉ lúc đang chạy, không lưu) → chữ đầu tiên "Đã chạy nn bước · nn giây" (giây đứng yên) → xong ✓ (tin đã lưu).
// Số giây = đồng hồ thật từ lúc bong bóng mở (hiện từ giây 03 như bản vẽ). Tải lại cuộc: chỉ tên bước từ phu.buoc, không có số giây.
// Chữ: CHU_TC '5', '6', '14' (QĐ455); tên bước QĐ571, QĐ208, QĐ749 (anh duyệt P16-06, P16-07, P16-08 04/12 23:19). QĐ461 0 ô biểu tượng AI, QĐ462 0 con trỏ.
const HU_TEN = {Read: 'Đọc tệp', Grep: 'Tìm trong tệp', Glob: 'Tìm tệp', WebSearch: 'Tra web', web_search: 'Tra web',
  webSearch: 'Tra web', WebFetch: 'Mở trang web', Write: 'Ghi tệp', Edit: 'Sửa tệp', MultiEdit: 'Sửa tệp', file_change: 'Sửa tệp',
  fileChange: 'Sửa tệp', Bash: 'Chạy lệnh', command_execution: 'Chạy lệnh', commandExecution: 'Chạy lệnh'};
const HU = {t0: 0, n: 0, cuoi: null, dang: 'nghi', dung: 0, nhip: null, hen: 0, xong: {}};
const huTen = t => { t = String(t ?? ''); return Object.prototype.hasOwnProperty.call(HU_TEN, t) ? HU_TEN[t]
  : /[^\x00-\x7f]/.test(t) ? t : 'Dùng công cụ'; };   // tên tiếng Việt của IGM360 giữ nguyên; tên lạ, công cụ MCP → "Dùng công cụ" (QĐ749)
const huSo = (mau, n) => mau.replace('{nn} ', hai(n) + ' ');   // "05 bước", "12 giây": số và đơn vị không ngắt dòng
const huGiay = () => Math.max(0, Math.floor((Date.now() - HU.t0) / 1000));
const huGio = () => { const g = huGiay(); return g >= 3 ? huSo(CHU_TC['6'][3], g) : ''; };
const huChev = () => '<span class="hu-chev">' + icoMau(ICON['chevron-right'], 'var(--phu)', 14) + '</span>';
function huDung() { clearTimeout(HU.hen); HU.hen = 0; HU.nhip = null; }
function huHen() { clearTimeout(HU.hen); if (!HU.nhip) return;   // khớp mốc giây tròn tính từ lúc gửi; đang viết thì giây đứng yên
  HU.hen = setTimeout(() => { if (HU.dang !== 'viet' && HU.nhip) HU.nhip(); huHen(); }, 1000 - (Date.now() - HU.t0) % 1000 + 5); }
function huBatDau(daMs) {   // daMs: số ms lượt đã chạy (màn xem `luot_dang_ms` – nối lại / tải lại giữa chừng giữ đúng số giây; CPO chốt B)
  huDung(); HU.t0 = Date.now() - (Number(daMs) > 0 ? Number(daMs) : 0); HU.n = 0; HU.cuoi = null; HU.dang = 'nghi'; HU.dung = 0; }
function huChay(nhip) { HU.nhip = typeof nhip === 'function' ? nhip : null; huHen(); }   // nhip: gọi mỗi giây tròn để đổi số giây
function huSuKien(e) {   // trả true khi dòng trạng thái cần vẽ lại
  if (!e) return false;
  if (e.loai === 'buoc') { HU.n++; HU.cuoi = {ten: String(e.ten ?? ''), ct: ''}; HU.dang = 'cc'; return true; }
  if (e.loai === 'buoc_ct') { if (HU.cuoi && HU.cuoi.ten === String(e.ten ?? '') && !HU.cuoi.ct) { HU.cuoi.ct = String(e.ct ?? ''); return true; } return false; }
  if (e.loai === 'lam_lai') { HU.n = 0; HU.cuoi = null; HU.dang = 'nghi'; return true; }   // đổi nguồn: bỏ bước của nguồn trước
  if (e.loai === 'chu' && HU.dang !== 'viet') { HU.dang = 'viet';   // sự kiện mang `ms` từ lúc bắt đầu lượt: phát lại khi nối lại vẫn đúng giây
    HU.dung = Number.isFinite(e.ms) && e.ms >= 0 ? Math.floor(e.ms / 1000) : huGiay(); return true; }
  return false;
}
function huDau() {   // dòng trạng thái trên bong bóng đang chạy
  const T6 = CHU_TC['6'], dong = chu => '<div class="hu"><span aria-hidden="true" class="hu-cham"><i></i><i></i><i></i></span><span class="hu-vet">'
    + esc(chu) + '</span>' + (huGio() ? '<span class="hu-gio">' + huGio() + '</span>' : '') + '</div>';
  if (HU.dang === 'viet') return HU.n ? '<div class="hu-buoc">' + huChev() + '<span>' + huSo(T6[2], HU.n) + ' · ' + huSo(T6[3], HU.dung) + '</span></div>' : '';
  if (HU.dang === 'cc' && HU.cuoi) return '<div class="hu-buoc">' + huChev() + '<span>' + huSo(T6[0], HU.n) + '</span></div>'
    + dong(huTen(HU.cuoi.ten) + (HU.cuoi.ct ? ': ' + HU.cuoi.ct : ''));
  return dong(CHU_TC['5'][0]);
}
function huXong(tl) { huDung(); if (tl && tl.id && HU.n) HU.xong[tl.id] = HU.dang === 'viet' ? HU.dung : huGiay(); }   // số giây chỉ giữ trong phiên
const huKhoi = (dau, ds, lop) => '<div class="hu-khoi' + (lop ? ' ' + lop : '') + '"><button type="button" class="hu-mo" aria-expanded="false" data-hu-mo>' + dau
  + '</button><div class="hu-ds" hidden><ul>' + ds.join('') + '</ul></div></div>';
function huTin(x) {   // tin đã lưu: ✓ "Đã chạy nn bước" gập sẵn, mở ra danh sách TÊN bước (0 tham số)
  const b = x && x.phu && x.phu.buoc; if (!b || !(b.so > 0)) return '';
  const g = HU.xong[x.id], ten = Array.isArray(b.ten) ? b.ten : [];
  return huKhoi('<span class="hu-xong">' + icoMau(ICON.check, 'var(--dat)', 14) + '</span>' + huChev() + '<span>' + huSo(CHU_TC['6'][2], b.so)
    + (g != null ? ' · ' + huSo(CHU_TC['6'][3], g) : '') + '</span>', ten.map(t => '<li>' + esc(huTen(t)) + '</li>'));
}
function huNguon(x) {   // "Nguồn · nn" gập sẵn dưới câu trả lời; link hiện tên miền (Diem_Thietke nhóm 5.2), mở thẻ mới
  // 0.12.1b M11 (QĐ820; bản vẽ M11 QĐ818; K21 QĐ819): mục tài liệu kho TRƯỚC mục web, đếm chung – "{tên} · {vị trí}" (Word chỉ
  // tên); vị trí giữ 01 cụm (dấu cách không ngắt, Quychuan 121); bấm → Xem bản chữ trong ngăn kho (khnNguon)
  const kho = (x && x.phu && Array.isArray(x.phu.nguon_kho) ? x.phu.nguon_kho : []).map(k => {
    if (!k || typeof k.ten !== 'string' || !k.ten || typeof k.id !== 'string' || !KHN_MA_RE.test(k.id)) return '';
    return '<li><a href="#" data-kho-nguon="' + esc(k.id) + '">' + khnIc(/\.xls[xm]?$/i.test(k.ten) ? 'file-spreadsheet' : 'file-text', 'var(--xanh-chu)', 14)   // icon tệp 14 (bản vẽ M11 VK_nguon); .xlsm (CDO lần 02)
      + '<span>' + khnTenNgat(k.ten) + (typeof k.vitri === 'string' && k.vitri ? '\u00a0· ' + esc(k.vitri).replace(/ /g, '\u00a0') : '') + '</span></a></li>'; }).filter(Boolean);   // chỉ xuống dòng sau "·" (bản vẽ M11 dòng 27); tên ngắt ở "_" (CPO M11-NGAT, khnTenNgat), anywhere chặn tên không có "_"
  const web = (x && x.phu && Array.isArray(x.phu.nguon_web) ? x.phu.nguon_web : []).map(u => { if (typeof u !== 'string' || !/^https?:\/\/\S+$/i.test(u)) return '';
    try { return '<li><a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">' + esc(new URL(u).hostname) + '</a></li>'; } catch (e) { return ''; } }).filter(Boolean);
  const ds = kho.concat(web);
  return ds.length ? huKhoi(huChev() + '<span>' + CHU_TC['14'][0] + ' · ' + hai(ds.length) + '</span>', ds, 'hu-nguon') : '';   // nút viền như TC_xuong (BV đã duyệt)
}
function huMo(nut) { const k = nut.closest('.hu-khoi'), d = k && k.querySelector('.hu-ds'); if (!d) return;
  const mo = nut.getAttribute('aria-expanded') !== 'true'; nut.setAttribute('aria-expanded', String(mo)); d.hidden = !mo; }
// </HU2>
// <LUOT> N0 (QĐ344, QĐ352, QĐ355; CDO HINH-TC45 H1–H9; CDA T1–T4, M2, N3): lượt trả lời chạy nền + chữ chạy dần.
// Gửi `nen: true` → máy chủ trả ngay mã lượt; trang nghe luồng sự kiện (EventSource, tự nối lại kèm Last-Event-ID).
// Đóng, tải lại trang không dừng lượt; mở lại cuộc còn lượt chạy thì nối lại (`luot_dang`). Không lưu gì ở trình duyệt.
const LUOT = {es: null, id: null, chu: '', hen: 0};
function boLuot() { if (LUOT.es) LUOT.es.close(); if (LUOT.hen) cancelAnimationFrame(LUOT.hen);
  if (typeof huDung === 'function') huDung();   // 0.11.0 T7-05: tắt đồng hồ giây HU2
  LUOT.es = null; LUOT.id = null; LUOT.chu = ''; LUOT.hen = 0; }
// H1: bong bóng trả lời có sẵn, mở ngay khi gửi. H7: aria-busy. H9: chưa có dòng dưới.
// 0.11.0 T7-05 PD56: bong bóng mở = đồng hồ HU2 bắt đầu; .hu-dau dòng trạng thái (khối <HU2>), .hu-chu chữ chạy dần; QĐ461 0 ô biểu tượng AI, QĐ462 0 con trỏ.
const htmlChay = daMs => { if (typeof huBatDau === 'function') huBatDau(daMs);   // daMs: lượt đã chạy (nối lại) – CPO chốt B
  return '<div class="tn ai" id="tn-chay" aria-busy="true"><div class="tn-noi"><div class="hu-dau">' + (typeof huDau === 'function' ? huDau() : '')
    + '</div><div class="hu-chu"></div></div></div>'; };
const huVe = () => { const b = $('#tn-chay'), d = b && b.querySelector('.hu-dau'); if (d && typeof huDau === 'function') d.innerHTML = huDau(); };
const huNhip = () => { const b = $('#tn-chay'), d = b && b.querySelector('.hu-dau'); if (!d) return;   // mỗi giây chỉ đổi số giây – vệt sáng chạy liền
  const g = d.querySelector('.hu-gio'), s = huGio(); if (g) g.textContent = s; else if (s) huVe(); };
// H2–H4, T4: chữ qua cum() (thoát chữ), tách đoạn như tin đã xong. H5: chỉ bám đáy khi đang ở đáy (≤ 40 px).
// SUA-H5 (CDO BT-N0 BT04): vùng cuộn thật – .tc-than khi có thanh cuộn riêng (sau QĐ317 B1), chưa có thì cả trang.
const vungCuon = () => { const c = $('.tc-than'); if (c && c.scrollHeight > c.clientHeight) return c;   // KH-090 2.2 (b): khổ máy tính trang cuộn ở .cuon-trong
  const v = S.xem !== 'mb' && $('#app .cuon-trong'); return v && v.scrollHeight > v.clientHeight ? v : (document.scrollingElement || document.documentElement); };
function veChay() { LUOT.hen = 0; const b = $('#tn-chay'), c = vungCuon(); if (!b) return;
  if (typeof mdVeChay === 'function') { const o_day = !c || c.scrollHeight - c.scrollTop - c.clientHeight <= 40;   // 0.11.0 T7-04 PD54: vẽ dần markdown
    mdVeChay(b.querySelector('.hu-chu'), boKhoiAn(LUOT.chu));
    if (typeof cuonDay === 'function') cuonDay(); else if (c && o_day) c.scrollTop = c.scrollHeight; return; }   // 0.11.0 T7-06 PD57: theo đáy theo khối <CUON> (≤ 90 px)
  const day = !c || c.scrollHeight - c.scrollTop - c.clientHeight <= 40, doan = cum(boKhoiAn(LUOT.chu)).split(/\n{2,}/);
  b.querySelector('.hu-chu').innerHTML = doan.map(o => (o.trim() === '\u0004' ? (typeof dxkDongChay === 'function' ? dxkDongChay() : '') : '<p>' + o.replace(/\n/g, '<br>')   // P21 PD112: khối kỹ năng → K01
    + '</p>')).join('');
  if (typeof cuonDay === 'function') cuonDay(); else if (c && day) c.scrollTop = c.scrollHeight; }
// PD08 (F04 CDA): khối ẩn <!--IGM360_XUNGHO {json}--> máy chủ bỏ trước khi lưu tin; lúc chữ chạy dần cũng không hiện
// 0.11.0 P21 PD112: + khối `igm360-kynang` (cả khi chưa đóng) → 01 dòng K01 (dxkAnChay – khối <DXK>)
const boKhoiAn = s => (r => typeof dxkAnChay === 'function' ? dxkAnChay(r) : r)(String(s).replace(/<!--IGM360_[A-Z]+[\s\S]*?(?:-->|$)/g, '').replace(/<!-{0,2}[A-Z0-9_]*$/, ''));
const henVe = () => { if (!LUOT.hen) LUOT.hen = requestAnimationFrame(veChay); };   // H4: gộp mẩu, vẽ 01 lần mỗi khung hình
async function xongLuot(ds, tl, gh) {   // T1, T2: thay toàn bộ phần đang chạy bằng câu đã lưu (giữ dòng vàng, nhãn như nay)
  const v = vungCuon(), day = typeof CU === 'object' ? CU.theo : !v || v.scrollHeight - v.scrollTop - v.clientHeight <= 40;   // SUA-P3: đo trước khi vẽ lại; T7-06: trạng thái theo đáy (≤ 90 px)
  if (tl && tl.xungho && typeof datXh === 'function') datXh(tl.xungho);   // PD08: AI vừa học cách xưng mới → chữ đổi ngay
  // 0.11.0 PD85: lượt dừng chờ duyệt (tin xin duyệt + tin AI 'dung') hoặc còn tin chờ bị bỏ qua khi gửi tin mới → tải lại cuộc đã lưu
  if (D.htId && ((tl && tl.phu && tl.phu.loai === 'xin_duyet') || (typeof xdCho === 'function' && xdCho(ds)))) { ghiHong(tl, gh); await moHt(D.htId); veNutMh(); return; }
  if (D.nenBat && D.htId) { try { const c = await api('/trochuyen/' + encodeURIComponent(D.htId)); P14.tinCu = !!c.con_cu; ghiHong(tl, gh); veTin(c.tinnhan, !day); veNutMh(); if (!day && typeof cuonMoi === 'function') cuonMoi();   // T7-06 PD57 "Tin mới"; 0.11.0 P13 T3-06: cờ BẬT – tin `da_tom` ghi trong lượt chỉ có ở bản đã lưu
      await napDsHt(); return; } catch (e) { /* vẽ như cũ */ } }   // P14 T5-05: giữ số đang hiện + chỗ cuộn
  ghiHong(tl, gh); veTin([...ds, tl, ...(tl && tl.tin_them ? [tl.tin_them] : [])], !day); veNutMh();   // P21 PD112: + tin đề xuất kỹ năng (PD104)
  if (!day && typeof cuonMoi === 'function') cuonMoi();   // T7-06 PD57: câu trả lời xong khi đang đọc phía trên → nút "Tin mới"
  try { await napDsHt(); } catch (e) { /* danh sách cuộc cập nhật ở lần sau */ } }   // P14 T5-05: giữ số đang hiện + chỗ cuộn
function theoLuot(id, ds, gh) { boLuot(); LUOT.id = id; if (typeof tdVeNutDung === 'function') tdVeNutDung();   // T7-08: lượt mới – nút Dừng về ô vuông
  const es = new EventSource('/api/trochuyen/luot/' + encodeURIComponent(id) + '/sukien'); LUOT.es = es;
  if (typeof huChay === 'function') huChay(huNhip);   // 0.11.0 T7-05: đồng hồ giây HU2 (giữ mốc lúc bong bóng mở)
  if (typeof lvLuotMoi === 'function') lvLuotMoi(id);   // 0.11.0 T10-03: lượt mới → Đang nghĩ; nối lại cùng lượt giữ
  const hu = e => { if (typeof huSuKien === 'function' && huSuKien(e)) huVe(); };   // PD56: buoc, buoc_ct, chữ đầu, đổi nguồn → vẽ lại dòng trạng thái
  es.onmessage = m => { if (LUOT.id !== id) return; let e; try { e = JSON.parse(m.data); } catch (_) { return; }
    if (typeof lvSuKien === 'function') lvSuKien(e);   // 0.11.0 T10-03: vẻ mặt linh vật nổi theo sự kiện lượt
    if (typeof goiSauLuot === 'function') goiSauLuot(e);   // 0.11.1 T10-12b: cuộc gọi Cơ bản – Đang làm, đọc câu trả lời rồi nghe tiếp
    if (e.loai === 'chu') { LUOT.chu += e.them || ''; hu(e); henVe(); }
    else if (e.loai === 'lam_lai') { LUOT.chu = ''; hu(e); henVe(); }                   // T3, H8: xóa sạch chữ dở
    else if (e.loai === 'buoc' || e.loai === 'buoc_ct') hu(e);
    else if (e.loai === 'xong' || e.loai === 'dung') { if (typeof huXong === 'function') huXong(e.tra_loi); boLuot(); if (e.loai === 'xong' && typeof gdTuDoc === 'function') gdTuDoc(e.tra_loi);   /* T10-10b QĐ430: công tắc bật → tự đọc */ const pX = xongLuot(ds, e.tra_loi, gh);
      if (typeof hcSauLuot === 'function') hcSauLuot(e, pX);   // 0.11.0 T8-04: lượt kế của hàng chờ / câu chờ đổi trạng thái
      if (e.loai === 'xong' && !e.luot_tiep && typeof gySauLuot === 'function') gySauLuot(pX); }   // T8-07 PD63: gợi ý câu tiếp
    else if (e.loai === 'loi') { boLuot(); if (D.htId) moHt(D.htId); } };              // N3, M2: tải lại cuộc, không để chữ dở
  // QĐ358 N2 câu 2: luồng đóng → tự tải lại hội thoại; chỉ khi tải lại cũng lỗi mới hỏi lại luồng để lấy câu báo của máy chủ
  es.onerror = () => { if (es.readyState === 2 && LUOT.id === id) { boLuot(); if (typeof lvTheoLuot === 'function') lvTheoLuot('cho');   // T10-03: luồng đóng → Nghỉ
    if (typeof goiSauLuot === 'function') goiSauLuot({loai: 'loi'});   // T10-12b: cuộc gọi Cơ bản nghe tiếp
    if (D.htId) moHt(D.htId).catch(async () => {
    try { await api('/trochuyen/luot/' + encodeURIComponent(id) + '/sukien'); } catch (e) { bao(cau(e.message), 'loi'); } }); } }; }
// QĐ347 H1, QĐ352: đang chờ cập nhật – câu báo ngay dưới câu hỏi vừa gửi (khung "Cần xem", không ghi vào hội thoại,
// vẽ lại khung chat thì mất), câu hỏi trở lại ô nhập. Chữ đúng chữ máy chủ trả (đã duyệt), không thêm dấu.
const htmlChoCn = t => '<div class="tn-bao">' + icoMau(ICON['cloud-download'], 'var(--xem)', 16) + '<span class="f1">' + cum(t) + '</span></div>';
// </LUOT>
// <CUON> 0.11.0 P16 T7-06 PD57 – cuộn vùng tin (BV #13; bản vẽ đã duyệt 68.Banve_Trochuyen_0110 TC_xuong, TC_xuong_moi: nút tròn 40,
// điện thoại 44, nhãn đọc "Tin mới nhất"; có tin mới khi đang đọc phía trên → nút 36 "Tin mới" chữ --xanh-chu – chữ CHU_TC '9').
// Theo đáy khi cách đáy ≤ 90 px (trước 40); rời đáy thì 0 kéo xuống, hiện nút; về đáy (cuộn tay / bấm nút / gửi) thì ẩn nút, bỏ "Tin mới".
// Mép nhạt 16 px đầu / đáy vùng tin CHỈ khi còn nội dung phía đó (Quychuan 5.20, CDO 5.399 điểm i) – khi .tc-than tự cuộn (máy tính).
// ResizeObserver: khung tin / khối ô nhập đổi cỡ (ô nhập cao lên, bàn phím điện thoại) mà đang theo đáy → giữ đáy; đang tải tin cũ thì thôi.
// Học và viết lại từ mã gốc (tailieu/Songuongoc.md – dashboard/chat-scroll.js: ngưỡng 90 dòng 25, 02 dáng nút 54–61, theo đáy 84–98,
// đo khi cuộn 134–137, giữ đáy khi khung thấp đi 138–152). Không lấy: giữ theo khi rê chuột trên tin (hold), giữ tin neo khi chèn tin cũ (đã có M17), chữ dịch.
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/chat-scroll.js – viết lại, không chép nguyên văn.
const CUON_GAN = 90, CHU_CUON = {nhan: 'Tin mới nhất', moi: 'Tin mới'};   // CHU_TC '9' (đã duyệt)
const CU = {theo: true, moi: false, dang: null, ro: null};
const cuonCach = c => c ? Math.max(0, c.scrollHeight - c.scrollTop - c.clientHeight) : 0;
const cuonGan = c => cuonCach(c) <= CUON_GAN;
const cuonDsMb = () => typeof P14 === 'object' && P14.mbDs && !!$('#app.mb');   // 0.11.0 sửa 390 (CPO QD747-T707 b): điện thoại đang ở màn danh sách → không theo đáy (trang cuộn chung, kéo nút Trò chuyện mới xuống dưới thanh trên)
function cuonVeNut() {   // 03 dáng: ẩn (đang theo đáy) · tròn mũi tên · "Tin mới"; chỉ viết lại khi đổi dáng
  const n = $('#tc-xuong'); if (!n) return;
  const dang = CU.theo ? 'an' : CU.moi ? 'moi' : 'tron'; if (dang === CU.dang) return; CU.dang = dang;
  n.hidden = dang === 'an'; n.classList.toggle('moi', dang === 'moi');
  n.innerHTML = dang === 'moi' ? icoMau(ICON['arrow-down'], 'var(--xanh-chu)', 16) + '<b>' + CHU_CUON.moi + '</b>' : icoMau(ICON['arrow-down'], 'var(--chu)', 18);
  n.setAttribute('aria-label', dang === 'moi' ? CHU_CUON.moi : CHU_CUON.nhan); }
function cuonMep() {   // mép nhạt chỉ khi .tc-than là vùng cuộn thật: đầu khi đã cuộn > 1 px, đáy khi chưa tới cuối (> 1 px)
  const t = $('.tc-than'); if (!t || !t.classList) return; const rieng = vungCuon() === t;
  t.classList.toggle('mep-tren', rieng && t.scrollTop > 1); t.classList.toggle('mep-duoi', rieng && cuonCach(t) > 1); }
function cuonRo() {   // gắn 01 lần: khung tin, khối ô nhập đổi cỡ → giữ đáy khi đang theo
  if (CU.ro || typeof ResizeObserver !== 'function') return;
  CU.ro = new ResizeObserver(() => { if (CU.theo && !(typeof P14 === 'object' && P14.dangTin) && !cuonDsMb()) { const c = vungCuon(); if (c) c.scrollTop = c.scrollHeight; } cuonMep(); });
  ['.tc-than', '.tc-day'].forEach(s => { const e = $(s); if (e) CU.ro.observe(e); }); }
function cuonDay(ep) {   // có nội dung mới; ep = gửi tin / mở cuộc / bấm nút → về đáy và theo đáy
  cuonRo(); const c = vungCuon(); if (ep) { CU.theo = true; CU.moi = false; }
  if (cuonDsMb()) return;   // điện thoại màn danh sách: tin vẫn chạy ngầm, không kéo trang; mở lại cuộc thì veTin đưa về đáy
  if (CU.theo) { if (c) c.scrollTop = c.scrollHeight; } else CU.moi = true;
  cuonVeNut(); cuonMep(); }
const cuonMoi = () => { if (!CU.theo) { CU.moi = true; cuonVeNut(); } };   // tin xong khi đang đọc phía trên
const cuonSau = giu => { if (giu) { cuonVeNut(); cuonMep(); } else cuonDay(true); };   // veTin vẽ lại cả cuộc
function cuonDo(ev) {   // sự kiện cuộn của đúng vùng tin: đo lại khoảng cách đáy
  const c = vungCuon(); if (ev && !(ev.target === c || (c === document.scrollingElement && ev.target === document))) return;
  CU.theo = cuonGan(c); if (CU.theo) CU.moi = false; cuonVeNut(); cuonMep(); }
document.addEventListener('scroll', cuonDo, true);
// </CUON>
async function moHt(id) { boLuot(); if (typeof ttBoTrich === 'function') ttBoTrich();   // T7-07: sang cuộc khác bỏ khối trích
  if (D.htId !== id) baoBoCuoc();   // 0.11.0 P18 T9-06 (HC-P18-1): sang cuộc khác ẩn hộp báo của cuộc cũ; tải lại cùng cuộc giữ
  if (typeof gyBo === 'function') gyBo();   // T8-07 PD63: sang cuộc khác / tải lại cuộc bỏ gợi ý
  if (XT && XT.ht !== id) dongXem();   // 0.11.0 PD84: sang cuộc khác thì đóng khung xem
  const d = await api('/trochuyen/' + encodeURIComponent(id)); D.htId = id; P14.tinCu = !!d.con_cu;   // P14 T5-05: 30 tin cuối + còn tin cũ
  if (typeof GT === 'object') GT.xoa = d.trangthai === 'daxoa';   // 0.11.0 T9-03a: cuộc Đã xóa chỉ đọc → ẩn Ghim tin / Bỏ ghim (QĐ727 (1)) – trước veTin
  if (typeof ghimChuyen === 'function') ghimChuyen(id, d.tuychon);   // 0.11.0 T8-02 A27: ghim theo cuộc từ máy chủ, chuyển khóa cũ
  D.nenBat = !!d.nen_bat; D.htNen = d.nen !== false; p13NutTc();   // 0.11.0 P13 T3-06: cờ toàn hệ thống + công tắc tự tóm của cuộc
  $('#tc-tieude').textContent = d.tieude; veTin(d.tinnhan); veDsHt(); dongMh(); if (typeof p14HenDoc === 'function') p14HenDoc(id);   // P14 PD50: tự đọc sau 400 ms
  if (typeof khnChip === 'function' && KHN.chip !== (d.nhom_id || null)) khnChip(d.nhom_id);   // T121b-06 M1
  if (typeof p14MbDs === 'function') p14MbDs(false);   // P14 điện thoại: sang màn cuộc
  if (typeof p14KhoaNhap === 'function') p14KhoaNhap({id, trangthai: d.trangthai, xoa_luc: d.xoa_luc});   // P14 2c: cuộc đã xóa chỉ đọc (HC-02)
  if (d.luot_dang) { $('#ds-tin').insertAdjacentHTML('beforeend', htmlChay(d.luot_dang_ms)); S.tc = 'dang'; ve();   // nối lại lượt đang chạy (T7-05: giữ số giây đã chạy)
    if (typeof cuonDay === 'function') cuonDay(true);   // T7-06 PD57: mở cuộc đang chạy → đáy có bong bóng đang trả lời
    theoLuot(d.luot_dang, d.tinnhan, ghimKhoa()); }
  if (typeof gtNap === 'function') gtNap();   // 0.11.0 T9-03a: thanh ghim của cuộc (A30) – mở cuộc, tua lại, tải lại
  if (typeof hcTuXem === 'function') hcTuXem(id, d); }   // 0.11.0 T8-04 A26: hàng chờ + the_he của cuộc
// <ONHAP> 0.11.0 P17 T8-01 – ô nhập Trò chuyện: PD62 (BV #29) phím Enter, gõ dấu, màn chạm, ô tự cao; PD70 hộp báo trên ô nhập.
// Học và viết lại từ mã gốc (tailieu/Songuongoc.md – dashboard/chat-acts.js 132–157: Enter gửi, Shift+Enter xuống dòng, không gửi khi
// đang gõ dấu – isComposing, keyCode 229, tự theo compositionstart / compositionend vì trình duyệt báo isComposing không chắc –,
// màn chạm (pointer: coarse, không theo bề rộng) Enter xuống dòng; dashboard/app.js 4999–5011: ô cao theo chữ, trần 40% cửa sổ).
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be – 02 tệp trùng từng byte bản b03b0ef; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md) – viết lại, không chép nguyên văn.
const ON = {go: false};   // đang gõ dấu trong #tc-o
const onCham = w => { try { return !!(w && w.matchMedia && w.matchMedia('(pointer: coarse)').matches); } catch (e) { return false; } };
function onEnterGui(ev, dangGo, w) {   // true = Enter này gửi tin
  if (!ev || dangGo || ev.isComposing || ev.keyCode === 229) return false;
  if (ev.key !== 'Enter' || ev.shiftKey) return false;
  return !onCham(w); }
const onTran = h => Math.round(h * 0.4);   // trần 40% cửa sổ – QĐ757 (anh chọn B, 05/12/2026)
function onCaoLai() { const o = $('#tc-o'); if (o && o.value && !o.style.height) onCao(o); }   // ô hiện lại sau lúc ẩn (onCao bỏ qua khi ẩn) → đo lại
function onCao(o) {   // ô cao theo chữ tới 40% cửa sổ; quá thì cuộn trong ô
  if (!o || !o.style) return; const gy = typeof gyCan === 'function' ? gyCan(o) : 0;   // T8-07 PD63: đang hiện gợi ý câu tiếp → cao theo phần xám
  if (o.dataset && o.dataset.gyPb !== undefined) { o.style.paddingBottom = ''; delete o.dataset.gyPb; }   // L-T807-TRANCUON: bỏ đệm cũ trước khi đo
  if (!o.value && !gy) { o.style.height = ''; o.style.overflowY = ''; return; }   // ô trống: 01 dòng (CSS) – chữ gợi ý dài không kéo ô cao (đo 390: 40)
  if (o.offsetParent === null) { o.style.height = ''; o.style.overflowY = ''; return; }   // 0.12.8 LOI-0128-QA-4: màn đang ẩn đo ra 0 → để trống, ve() đo lại khi hiện
  const tran = onTran(innerHeight);
  o.style.height = 'auto'; const chu = o.value ? o.scrollHeight : 0, can = Math.max(chu, gy);
  o.style.height = Math.min(can, tran) + 'px'; o.style.overflowY = can > tran ? 'auto' : 'hidden';
  if (can > tran && gy > chu && o.dataset) {   // L-T807-TRANCUON: ô ở trần (QĐ757) mà phần xám cao hơn chữ đã gõ → đệm dưới thêm phần dư để cuộn đáy thấy ">"
    const pb = parseFloat(getComputedStyle(o).paddingBottom) || 0; o.dataset.gyPb = pb; o.style.paddingBottom = (pb + gy - chu) + 'px'; } }
// PD70 (CDO 5.399 f, 5.401; Quychuan dòng 211 khe 08): --cao-nhap = từ đáy cửa sổ tới mép trên khối ô nhập .tc-day màn 08, đo
// getBoundingClientRect (số thô – G02); hộp báo có lớp tren-nhap đặt đáy cao hơn 08 px (index.html #tb-msg.tren-nhap), máy tính và điện
// thoại. 0 = màn 08 không hiện / khối không hiện → hộp báo giữ cách đặt cũ của viTriBao.
function caoNhap() {
  const p = $('#p08'), d = p && !p.hidden && $('#p08 .tc-day'); if (!d || !d.getBoundingClientRect) return 0;
  const r = d.getBoundingClientRect(); return r.height ? Math.max(0, innerHeight - r['top']) : 0; }
function datCaoNhap() { const c = caoNhap(); if (c) document.documentElement.style.setProperty('--cao-nhap', c + 'px'); return c; }
function onDoiCo() {   // L-C8A-1 (QA, QĐ757): cửa sổ đổi cỡ → tính lại cao ô theo trần 40% mới (mã gốc app.js 4999–5011 cũng tính lại), rồi --cao-nhap
  onCao($('#tc-o')); datCaoNhap(); if (typeof baoCho === 'function') baoCho(); }   // T9-07 QĐ763: đổi khổ → tính lại phần chừa
function onGan() {   // gắn 01 lần: theo gõ dấu, ô tự cao khi gõ, khối ô nhập / cửa sổ đổi cỡ → đặt lại --cao-nhap
  if (onGan.xong) return; onGan.xong = true;
  document.addEventListener('compositionstart', ev => { if (ev.target && ev.target.id === 'tc-o') ON.go = true; });
  document.addEventListener('compositionend', ev => { if (ev.target && ev.target.id === 'tc-o') ON.go = false; });
  document.addEventListener('input', ev => { if (ev.target && ev.target.id === 'tc-o') onCao(ev.target); });
  if (typeof ResizeObserver === 'function') { const d = $('#p08 .tc-day'); if (d) new ResizeObserver(datCaoNhap).observe(d); }
  if (typeof addEventListener === 'function') addEventListener('resize', onDoiCo); }
// </ONHAP>
// <HANGCHO> 0.11.0 P17 T8-04 – A26 hàng chờ gõ chen (PD62, QĐ441, J05; CDA PTD-23 mục 46.4, 50, 50.1 – 04 điểm A; bản vẽ TC_xephang,
// TC_xephang1). Gõ khi AI đang trả lời → nút Dừng đổi thành nút gửi "Gửi sau lượt này" (CSS :has – ô có chữ); Gửi / Enter → POST /cho, câu
// hiện dưới khung tin, viền nét đứt, dòng "Đang chờ · sẽ gửi sau lượt này" + Hủy. Lượt xong → máy chủ tự mở lượt câu đầu (sự kiện `xong`
// có `luot_tiep`) → trang tải lại cuộc để theo lượt mới. Lượt dừng / lỗi / tệp đã dọn → câu "đã dừng" (mã dòng báo `ma_bao`), không tự chạy,
// Hủy được. Còn câu "chờ" mà máy rảnh (đang chờ duyệt) → tin mới cũng qua /cho (M5 A: 01 cửa, đúng thứ tự gõ). Máy chủ khởi động lại
// (`the_he` đổi) mà câu chờ của trang không còn → hộp báo P17-06, chữ các câu đó trả về ô nhập để gửi lại. Hàng chỉ ở máy chủ (M4 A):
// trang giữ toàn văn câu mình gõ trong bộ nhớ (HC.chu) để trả lại ô nhập, không lưu trình duyệt.
// Học và viết lại từ mã gốc (tailieu/Songuongoc.md – server/steer_inbox.py 1–22, 95–135; dashboard/app.js 1432–1438, 3168–3181: dòng báo
// dưới câu chờ, không nút gửi lại); MIT – tailieu/Giayphep_Benthuba.md. Viết lại, không chép nguyên văn.
const HC = {ht: null, ds: [], chu: {}, theHe: null};
const CHU_HC = {
  get day() { return (typeof xh === 'function' ? xh : String)('Hàng chờ đã đủ 10 câu. {Gọi} hủy bớt câu chờ rồi gửi lại.'); },   // TẠM P17-21 cột A (CDO HOI-CHU-T804) – chờ anh ở đợt gom chữ (QĐ648)
  mat: 'Phần mềm vừa khởi động lại nên câu chờ gửi đã mất. Gõ lại câu nếu vẫn cần.',   // TẠM P17-06 cột A – chờ anh ở đợt gom chữ (QĐ648)
  loi: 'Chưa làm tin này: lượt trước bị lỗi',   // TẠM P17-20 (CPO CHU-T804) – chờ anh ở đợt gom chữ (QĐ648)
  get matTep() { return (typeof xh === 'function' ? xh : String)('Tệp đính kèm không còn trên máy chủ, {gọi} tải lại tệp'); } };   // chữ có sẵn PD17 (máy chủ docchu CHU_DINHKEM mat_tep) – CDA 50 (3)
const hcCho = () => !!D.htId && HC.ht === D.htId && HC.ds.some(x => x.trangthai === 'cho');
const hcChen = () => S.tc === 'dang' || hcCho();   // guiTin: đang chạy / còn câu chờ → gửi là xếp hàng (A26)
const hcHuyChu = () => { const h = String(CHU_TC['15b'][4]), m = h.match(/nhãn đọc: ([^)]+)\)/); return [h.split(' (')[0], m ? m[1] : h]; };
function hcDong(x) {   // dòng dưới câu: chờ (15b) · đã dừng: dừng G1 (12) (CHU_G1, QĐ568) · lỗi P17-20 · tệp đã dọn PD17
  const C = CHU_TC['15b'];
  if (x.trangthai !== 'dung') return [ICON.clock, C[2] + ' · ' + C[3], 'var(--phu)'];
  if (x.ma_bao === 'loi') return [ICON['circle-alert'], CHU_HC.loi, 'var(--canh)'];   // bản vẽ TẠM DG_loi (CDO VE-T804-DUNG): màu cảnh báo
  if (x.ma_bao === 'mat_tep') return [ICON['circle-alert'], CHU_HC.matTep, 'var(--canh)'];   // DG_mattep
  return [ICON.square, CHU_G1['12'][0], 'var(--phu)']; }   // DG_dung; câu sau câu lỗi tệp cũng mã 'dung' (CDA 50.1 (3))
const HC_LIEN = ['bị dừng', 'bị lỗi', 'máy chủ', 'tải lại tệp'];   // CDO VE-T804-DUNG: khoảng trắng không ngắt trong cụm (chỉ chữ cố định)
const hcLien = s => HC_LIEN.reduce((t, c) => t.split(c).join(c.replace(/ /g, '\u00a0')), String(s));
function hcHtml(x) {
  const [ic, chu, mau] = hcDong(x), [nhan, doc] = hcHuyChu();
  return '<div class="hc-muc' + (x.trangthai === 'dung' ? ' dung' : '') + '" data-hc="' + esc(x.cho_id) + '"><div class="hc-noi">' + esc(x.noidung) + '</div>'
    + '<div class="hc-hang">' + icoMau(ic, mau, 14) + '<span>' + esc(hcLien(chu)) + '</span><button type="button" class="hc-huy" data-hc-huy="' + esc(x.cho_id)
    + '" aria-label="' + esc(doc) + '">' + esc(nhan) + '</button></div></div>'; }
function hcVe() {
  const e = $('#hc-ds'); if (!e) return;
  e.innerHTML = HC.ht && HC.ht === D.htId ? HC.ds.map(hcHtml).join('') : '';
  const n = $('#tc-xep'); if (n && !n.dataset.ve) { const C = CHU_TC['15b']; n.dataset.ve = '1';   // nút gửi khi đang chạy (TC_xephang1): mũi tên lên trắng
    n.innerHTML = icoMau(ICON['arrow-up'], 'var(--chu-tren-nut)', 18); n.setAttribute('aria-label', C[0]);
    const nh = n.nextElementSibling; if (nh) nh.textContent = C[0] + ' · ' + C[1]; }
  if (e.innerHTML && typeof cuonDay === 'function') cuonDay(); }
function hcTuXem(id, d) {   // màn xem (A26): hang_cho + the_he của cuộc `id`
  if (!d) return; const cu = HC.ht === id ? HC.ds : [], doi = !!HC.theHe && !!d.the_he && d.the_he !== HC.theHe;
  if (d.the_he) HC.theHe = d.the_he;
  const moi = (d.hang_cho || []).map(x => ({...x, noidung: HC.chu[x.cho_id] || x.noidung_rut}));
  const mat = doi ? cu.filter(x => !moi.some(y => y.cho_id === x.cho_id)) : [];
  HC.ht = id; HC.ds = moi; hcVe();
  if (mat.length) { const o = $('#tc-o'), chu = mat.map(x => HC.chu[x.cho_id] || x.noidung).join('\n\n');   // giữ chữ để gửi lại (Tasklist T8-04)
    if (o) { o.value = o.value ? chu + '\n\n' + o.value : chu; if (typeof onCao === 'function') onCao(o); }
    bao(CHU_HC.mat, 'thongtin'); hcChuaBao(); } }   // N-C8B-1 B (CPO 18:50): P17-06 giữ tới ✕ – tin cuối nằm trên hộp như N2
async function hcNap() { if (!D.htId) return; const id = D.htId;
  try { const d = await api('/trochuyen/' + encodeURIComponent(id)); if (D.htId === id) hcTuXem(id, d); } catch (e) { /* lần mở cuộc sau vẽ lại */ } }
async function hcXep(chu) {   // A26 POST /cho: câu gõ khi đang chạy (hoặc còn câu chờ) → cuối hàng
  const o = $('#tc-o'), cao = () => { if (typeof onCao === 'function') onCao(o); };
  const nd = typeof ttGhep === 'function' ? ttGhep((chu ?? o.value).trim()) : (chu ?? o.value).trim(); if (!nd || !D.htId) return;
  if (typeof tkChan === 'function' && tkChan(() => hcXep(chu))) return;   // T8-05 PD61: như guiTin
  if (typeof tkMkCho === 'function' && tkMkCho()) return;   // T128-09
  const tg = typeof tkGom === 'function' ? tkGom() : null;   // api() kèm `tep_ids`
  const id = D.htId; if (chu == null) { o.value = ''; cao(); }
  let kq;
  try { kq = await api('/trochuyen/' + encodeURIComponent(id) + '/cho', {noidung: nd}); }
  catch (e) { if (chu == null) { o.value = nd; cao(); }   // mọi lỗi: câu trở lại ô nhập (như guiTin)
    if (e.ma === 'hangcho_day') { await hcNap(); bao(CHU_HC.day, 'loi'); hcChuaBao(); }   // N3 (CPO SUA-N3-T804): hàng theo máy chủ
    // (thẻ khác vừa thêm câu) RỒI mới báo + chừa chỗ (N2: câu chờ cuối + Hủy nằm trên hộp báo)
    else bao(cau(e.message), 'loi'); return; }
  if (typeof ttCnBo === 'function') ttCnBo();
  HC.chu[kq.cho_id] = nd; if (tg && typeof tkXong === 'function') tkXong();
  if (typeof lbGhiCho === 'function') lbGhiCho(kq.cho_id, nd);   // T125-02 (CDA 6.40): câu chờ có "lưu vào bộ não" → chạy khi câu được mở lượt
  if (kq.luot_tiep) { if (D.htId === id) { await moHt(id); if (typeof lbSauCho === 'function') lbSauCho(id, kq.luot_tiep.cho_id); } return; }   // máy rảnh: máy chủ đã mở lượt câu "chờ" đầu → theo lượt đó
  if (HC.ht !== id) { HC.ht = id; HC.ds = []; }
  HC.ds.push({cho_id: kq.cho_id, noidung: nd, noidung_rut: nd, tep_so: tg ? tg.ma.length : 0, trangthai: 'cho'}); hcVe();
  if (typeof cuonDay === 'function') cuonDay(true); }
function hcChuaBao() {   // N2 (CPO SUA-T804-GD; hộp báo lỗi giữ tới khi bấm ✕ – QĐ419, QĐ667): hộp báo nằm trên dải ô nhập (T8-01) có thể
  // đè câu chờ cuối → chừa chỗ dưới hàng chờ rồi về đáy để câu cuối và nút Hủy nằm trên hộp (khe 8, đo đè M01 – QĐ681 (3)); hộp đóng → bỏ chỗ chừa
  const b = $('#tb-msg'), h = $('#hc-ds'), d = h && h.lastElementChild ? h : $('#ds-tin'), c = d && d.lastElementChild;   // hàng trống: dưới tin cuối (N-C8B-1)
  if (!b || b.hidden || !c || typeof b.getBoundingClientRect !== 'function') return;
  const de = () => Math.ceil(c.getBoundingClientRect().bottom + 8 - b.getBoundingClientRect()['top']);
  const n = $('#p08 .tc-day'), y = () => (n && n.getBoundingClientRect ? n.getBoundingClientRect()['top'] : 0), y0 = y();   // N3: ô nhập đứng yên
  let them = parseFloat(d.style['paddingBottom']) || 0;
  for (let i = 0; i < 3 && de() > 0; i++) { const cu = them; them += de(); d.style['paddingBottom'] = them + 'px'; if (typeof cuonDay === 'function') cuonDay(true);
    if (Math.abs(y() - y0) > 0.5) { them = cu; d.style['paddingBottom'] = cu ? cu + 'px' : ''; if (typeof cuonDay === 'function') cuonDay(true); break; } }   // cuộc ngắn: chừa chỗ chỉ đẩy ô nhập → trả lại
  if (!them || hcChuaBao.mo || typeof MutationObserver !== 'function') return;
  hcChuaBao.mo = new MutationObserver(() => { if (!b.hidden) return; d.style['paddingBottom'] = ''; hcChuaBao.mo.disconnect(); hcChuaBao.mo = null; });
  hcChuaBao.mo.observe(b, {attributes: true, attributeFilter: ['hidden']}); }
async function hcHuy(ma) {   // A26 POST /cho/{id}/huy – 404 / 409 da_chay: tải lại hàng của cuộc
  try { await api('/trochuyen/cho/' + encodeURIComponent(ma) + '/huy', {}); HC.ds = HC.ds.filter(x => x.cho_id !== ma); delete HC.chu[ma]; hcVe(); }
  catch (e) { await hcNap(); if (e.status !== 409 && e.status !== 404) bao(cau(e.message), 'loi'); } }
function hcSauLuot(e, pX) {   // sự kiện kết thúc lượt, SAU khi xongLuot vẽ xong (không đua 02 lần vẽ lại): có `luot_tiep` → tải lại cuộc
  // (theo lượt mới đã vào sổ – CDA 50.1 điểm 4); dừng / lỗi / xong mà còn câu → tải lại hàng (câu chuyển "đã dừng")
  const id = D.htId, tiep = !!(e && e.luot_tiep); if (!id || (!tiep && !(HC.ht === id && HC.ds.length))) return;
  Promise.resolve(pX).catch(() => {}).then(() => { if (D.htId !== id || LUOT.id) return;
    if (tiep) moHt(id).then(() => { if (typeof lbSauCho === 'function') lbSauCho(id, e.luot_tiep.cho_id); }); else hcNap(); }); }
// </HANGCHO>
// <TEPDK> 0.11.0 P17 T8-05 – PD61 nút "+" (sổ mục menu), thẻ tệp đính kèm, kéo thả, dán ảnh, dán đoạn dài (Tasklist T8-05; QĐ440 C,
// QĐ448 bản vẽ TC_tep, TC_teptin, TC_khongtep; QĐ754 P17-01, P17-02; QĐ755 P17-03; bản vẽ P17 ca_hc_p17_ve). Tệp tải lên ngay khi chọn
// (A04 – thân yêu cầu là byte tệp), tiến độ vẽ lại ≤ 01 lần / 250 ms, trần 99% tới khi máy chủ trả mã tệp. Gửi khi còn tệp đang tải →
// báo P17-04, tải xong tự gửi 01 lần kèm đủ mã tệp; có tệp lỗi → chặn cả tin, báo P17-05. Tin đã gửi: thẻ tệp [{ten, co, con}] của máy
// chủ (CDA PT-T805-TEPTIN, mục 54.1 – cách C: quá 03 ngày thì "không còn xem lại được"). Mục menu khác (công tắc gợi ý T8-07) gắn
// bằng tkDangKy.
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be – 03 tệp trùng từng byte bản b03b0ef; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):
// dashboard/app.js 2039–2059 chờ tải xong rồi gửi, tệp lỗi thì không gửi; 4806–4860 tải lên có tiến độ; 4939–4994 dán, kéo thả, chép
// byte tệp thả; dashboard/chat-paste.js 13–22, 111–122 ngưỡng đoạn dài, chèn đúng chỗ con trỏ, tệp .txt; dashboard/composer-plus.js
// 10–17 sổ mục menu – viết lại, không chép nguyên văn.
const CHU_TK = {
  cho: 'Chờ tệp tải lên xong rồi gửi…',   // TẠM P17-04 cột A – chờ anh ở đợt gom chữ (QĐ648)
  loi: 'Có tệp chưa tải lên được. Gỡ tệp lỗi (nút ✕) hoặc bấm Tải lại rồi gửi.',   // TẠM P17-05 cột A – chờ anh ở đợt gom chữ (QĐ648)
  lenh: 'Lệnh',   // P17-01 (QĐ754)
  dan: ['Đoạn dán dài', '{n} ký tự · {m} dòng. Dán vào ô nhập hoặc đính kèm thành tệp .txt, không cắt chữ nào.', 'Toàn bộ đoạn dán', 'Hủy',
    'Đính kèm thành tệp', 'Dán vào ô nhập'],   // P17-03 (QĐ755)
  mk: 'Tệp có mật khẩu', mkNhan: 'Mật khẩu tệp nén', mkGhi: 'Chỉ dùng để mở tệp trong lượt này, không lưu, không gửi cho AI.',   // 0.12.8 T128-09 (QĐ900)
  get mkCho() { return (typeof xh === 'function' ? xh : String)('AI đang trả lời câu hỏi trước. {Gọi} gửi câu mới khi câu trả lời xong'); },   // QĐ358: câu đã duyệt của máy chủ
  tepDan: 'van-ban-dan-{gio}.txt' };   // TẠM tên tệp đoạn dán (theo mã gốc) – chờ anh ở đợt gom chữ (QĐ648)
const TK_SVG = b => '<svg style="flex:none;vertical-align:middle;color:var(--chu)" xmlns="http://www.w3.org/2000/svg" width="24" height="24"'
  + ' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + b + '</svg>';
const TK_IC = {   // Lucide (ISC) – đúng nét bản vẽ tc0110.js 178–179, ca_hc_p17_ve (icon.js chưa có)
  'square-slash': TK_SVG('<rect width="18" height="18" x="3" y="3" rx="2"/><line x1="9" x2="15" y1="15" y2="9"/>'),
  'clipboard-paste': TK_SVG('<path d="M11 14h10"/><path d="M16 4h2a2 2 0 0 1 2 2v1.344"/><path d="m17 18 4-4-4-4"/>'
    + '<path d="M8 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 1.793-1.113"/><rect x="8" y="2" width="8" height="4" rx="1"/>'),
  image: TK_SVG('<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>'),
  'image-off': TK_SVG('<line x1="2" x2="22" y1="2" y2="22"/><path d="M10.41 10.41a2 2 0 1 1-2.83-2.83"/><line x1="13.5" x2="6" y1="13.5" y2="21"/>'
    + '<line x1="18" x2="21" y1="12" y2="15"/><path d="M3.59 3.59A1.99 1.99 0 0 0 3 5v14a2 2 0 0 0 2 2h14c.55 0 1.052-.22 1.41-.59"/><path d="M21 15V5a2 2 0 0 0-2-2H9"/>') };
const tkIc = (k, mau, co) => icoMau(ICON[k] || TK_IC[k] || '', mau, co).replace('<svg', '<svg aria-hidden="true"');
const TK = {ds: [], so: 0, menu: [], cho: false, sau: 0, gui: null, mk: null, dan: null};
const TK_DAI = {chu: 12000, dong: 150};   // Tasklist T8-05: dán > 12.000 ký tự hoặc > 150 dòng → hỏi (theo mã gốc)
const tkMac = () => /Mac|iPhone|iPad/.test(navigator.platform || '');
const tkAnh = ten => /\.(png|jpe?g|gif|webp|bmp|heic|heif|avif|svg)$/i.test(String(ten || ''));
const tkSo = n => Number(n).toLocaleString('vi-VN');
function tkDangKy(m) { TK.menu = TK.menu.filter(x => x.id !== m.id).concat(m).sort((a, b) => a.thu - b.thu); }   // sổ mục menu "+"
tkDangKy({id: 'tep', thu: 10, ic: 'file-text', nhan: () => CHU_TC['4d'][0], phim: () => tkMac() ? 'Cmd+U' : 'Ctrl+U', chay: () => tkChon()});   // P17-02 (QĐ754)
tkDangKy({id: 'lenh', thu: 20, ic: 'square-slash', nhan: () => CHU_TK.lenh, phim: () => '/', chay: () => {   // P17-01: gõ "/" vào ô nhập
  const o = $('#tc-o'); if (!o) return; o.focus(); const a = o.selectionStart ?? o.value.length;
  if (a === 0 || /\s$/.test(o.value.slice(0, a))) o.setRangeText('/', a, o.selectionEnd ?? a, 'end');
  else o.setRangeText(' /', a, o.selectionEnd ?? a, 'end');
  o.dispatchEvent(new Event('input', {bubbles: true})); }});
const tkMoDuoc = () => { const o = $('#tc-o'); return S.trang === '08' && !!o && o.offsetParent !== null && !o.disabled && !o.readOnly; };
function tkGan() {   // nút "+" trái ô nhập, vùng thẻ tệp trên hàng nhập (TC_tep), ô chọn tệp ẩn
  const o = $('#tc-o'), k = o && o.parentElement; if (!k || $('#tk-cong')) return;
  const n = document.createElement('button'); n.type = 'button'; n.id = 'tk-cong'; n.className = 'tk-cong';
  n.setAttribute('aria-label', CHU_TC['20'][0]); n.setAttribute('aria-haspopup', 'menu'); n.setAttribute('aria-expanded', 'false'); n.title = CHU_TC['20'][0];
  n.innerHTML = tkIc('plus', 'var(--phu)', 18); k.insertBefore(n, o);
  const d = document.createElement('div'); d.id = 'tk-ds'; d.hidden = true; k.insertBefore(d, k.firstChild);
  const i = document.createElement('input'); i.type = 'file'; i.id = 'tk-chon'; i.multiple = true; i.hidden = true; i.tabIndex = -1;
  i.addEventListener('change', () => { [...(i.files || [])].forEach(tkThem); i.value = ''; }); k.appendChild(i); }
function tkChon() { if (!tkMoDuoc()) return; tkDong(false); const i = $('#tk-chon'); if (i) i.click(); }
function tkMo() {
  const n = $('#tk-cong'), g = $('#p08 .tc-giua'); if (!n || !g) return;
  let m = $('#tk-menu'); if (!m) { m = document.createElement('div'); m.id = 'tk-menu'; m.className = 'tcm-menu'; m.setAttribute('role', 'menu'); g.appendChild(m); }
  m.setAttribute('aria-label', CHU_TC['20'][0]);
  m.innerHTML = TK.menu.map((x, i) => (x.vach && i ? '<hr>' : '') + '<button type="button" role="' + (x.cong ? 'menuitemcheckbox" aria-checked="' + !!x.cong() : 'menuitem')
    + '" data-tk-muc="' + esc(x.id) + '">' + tkIc(x.ic, 'var(--chu)', 16) + '<span class="tk-f">' + esc(x.nhan()) + '</span>'
    + (x.phim ? '<span class="p17-phim">' + esc(x.phim()) + '</span>' : '')
    + (x.cong ? '<span class="gat-o" style="margin:0"><input type="checkbox" tabindex="-1" aria-hidden="true"' + (x.cong() ? ' checked' : '')   // T8-07 HC17a: mục công tắc
      + '><span class="gat"></span></span>' : '') + '</button>').join('');
  m.hidden = false; const r = n.getBoundingClientRect(), q = g.getBoundingClientRect();
  m.style.left = Math.round(r.left - q.left) + 'px'; m.style.bottom = Math.round(q.bottom - r['top'] + 6) + 'px';
  n.setAttribute('aria-expanded', 'true'); const b = m.querySelector('button'); if (b) b.focus(); }
function tkDong(tra) { const m = $('#tk-menu'); if (!m || m.hidden) return false; m.hidden = true;
  const n = $('#tk-cong'); if (n) { n.setAttribute('aria-expanded', 'false'); if (tra) n.focus(); } return true; }
function tkThem(f) { if (!f) return; const t = {so: ++TK.so, f, ten: f.name || 'tep', co: f.size || 0, nn: 0, ma: null, loi: false, xhr: null};
  TK.ds.push(t); tkTai(t); tkVe(); }
function tkTai(t) {   // A04: POST /api/trochuyen/tep, thân = byte tệp, đầu báo x-ten-tep (mã hóa địa chỉ web) → {ma_tep, ten, co}
  t.loi = false; t.nn = 0; t.ma = null;
  t.xong = new Promise(xong => {
    const x = new XMLHttpRequest(); t.xhr = x; let lan = 0;
    x.open('POST', '/api/trochuyen/tep'); x.setRequestHeader('X-IGM360', '1'); x.setRequestHeader('x-ten-tep', encodeURIComponent(t.ten));
    if (x.upload) x.upload.onprogress = e => { if (!e.lengthComputable) return; const bay = Date.now(); if (bay - lan < 250) return; lan = bay;
      t.nn = Math.min(99, Math.floor(e.loaded * 100 / Math.max(1, e.total))); tkVeThe(t); };
    x.onload = () => { if (t.xhr !== x) return xong(); t.xhr = null; let d = null; try { d = JSON.parse(x.responseText); } catch (e) { d = null; }
      if (x.status === 200 && d && d.ma_tep) { t.ma = d.ma_tep; t.co = d.co ?? t.co; t.nn = 100; t.can_mk = !!d.can_mk;
        if (typeof d.ten === 'string' && d.ten) t.ten = d.ten; } else t.loi = true;   // CDA mục 58: tên máy chủ đã làm sạch (như sau khi tải lại)
      if (x.status === 401 && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); }
      if (t.can_mk) tkVe(); else tkVeThe(t); xong(); };
    x.onerror = () => { if (t.xhr === x) { t.xhr = null; t.loi = true; tkVeThe(t); } xong(); };
    x.onabort = () => xong();
    x.send(t.f); }); }
function tkGo(so) { const t = TK.ds.find(x => x.so === so); if (!t) return; const x = t.xhr; t.xhr = null; if (x) x.abort();
  TK.ds = TK.ds.filter(y => y !== t); tkVe(); const o = $('#tc-o'); if (o) o.focus(); }
function tkTheHtml(t) {   // thẻ tệp trên ô nhập (TC_tep): đang tải (tiến độ) · xong (cỡ) · lỗi (Tải lại)
  const C = CHU_TC['18'], go = '<button type="button" class="tk-go" data-tk-go="' + t.so + '" aria-label="' + esc(CHU_TC['20'][7]) + '" title="'
    + esc(CHU_TC['20'][7]) + '">' + tkIc('x', 'var(--phu)', 14) + '</button>', ten = '<b title="' + esc(t.ten) + '">' + esc(t.ten) + '</b>';
  if (t.loi) return '<div class="tcm-the loi" data-tk="' + t.so + '">' + tkIc('circle-alert', 'var(--canh)', 20) + '<div class="t">' + ten
    + '<span class="tk-loi">' + esc(C[2]) + '</span></div><button type="button" class="tcm-btn tk-lai" data-tk-lai="' + t.so + '">' + esc(C[3]) + '</button>' + go + '</div>';
  const ic = tkAnh(t.ten) ? '<span class="tcm-anh">' + tkIc('image', 'var(--phu)', 18) + '</span>' : tkIc('file-text', 'var(--xanh-chu)', 20);
  return '<div class="tcm-the" data-tk="' + t.so + '">' + ic + '<div class="t">' + ten + '<span class="phu">' + esc(t.ma ? xdCo(t.co) : C[1].replace('{nn}', t.nn))
    + '</span>' + (t.ma ? '' : '<div class="tcm-tien" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + t.nn + '"><i style="width:' + t.nn + '%"></i></div>')
    + '</div>' + go + '</div>'; }
function tkMkHtml(t) {   // 0.12.8 T128-09: tệp .zip có khóa – nút mở ô; mật khẩu chỉ ở bộ nhớ trang (t.mk), gán vào ô sau khi vẽ, không ghi vào HTML
  if (!t.mkMo) return '<div class="tk-mk0"><button type="button" class="btn-chu" data-tk-mk="' + t.so + '" title="' + esc(t.ten) + '">' + tkIc('lock-keyhole', 'var(--xanh-chu)', 16) + esc(CHU_TK.mk) + '</button></div>';
  const nhan = t.mkHien ? CHU_DN.an : CHU_DN.hien, ten = TK.ds.filter(x => x.can_mk).length > 1 ? ' · ' + t.ten : '';   // nhiều tệp có khóa: nhãn kèm tên tệp
  return '<div class="cgn-mk"><label for="tk-mk-' + t.so + '">' + esc(CHU_TK.mkNhan + ten) + '</label><div class="o-nhap"><input id="tk-mk-' + t.so + '" data-tk-mko="' + t.so
    + '" type="' + (t.mkHien ? 'text' : 'password') + '" autocomplete="new-password" autocapitalize="off" spellcheck="false" aria-describedby="tk-mkg-' + t.so + '"><button type="button" class="nut-ico" data-tk-mkmat="' + t.so
    + '" aria-label="' + esc(nhan) + '" title="' + esc(nhan) + '">' + tkIc(t.mkHien ? 'eye' : 'eye-off', 'var(--phu)', 18) + '</button></div><div class="g" id="tk-mkg-' + t.so + '">' + esc(CHU_TK.mkGhi) + '</div></div>'; }
function tkMkNut(b) {   // nút "Tệp có mật khẩu", nút con mắt
  const so = +(b.dataset.tkMk || b.dataset.tkMkmat), t = TK.ds.find(x => x.so === so); if (!t) return;
  if (b.dataset.tkMk) t.mkMo = true; else t.mkHien = !t.mkHien; tkVe(); const o = $('#tk-mk-' + so); if (o) { o.focus(); o.setSelectionRange(o.value.length, o.value.length); } }
function tkQuenNhap() {   // đăng xuất: bỏ tệp đính kèm, chữ đang gõ, câu trích; hết phiên thì giữ cho chính người đó đăng nhập lại
  if (typeof MIC === 'object' && MIC.R) { MIC.goc = ''; micHuy(); }
  TK.ds.forEach(t => { const x = t.xhr; t.xhr = null; if (x) x.abort(); }); TK.ds = []; TK.gui = TK.mk = null; TK.cho = false;
  tkDongDan(); if (typeof ttBoTrich === 'function') ttBoTrich(); if (typeof gyBo === 'function') gyBo(); const o = $('#tc-o'); if (o) o.value = ''; tkVe(); }
function tkQuenMk() {   // về màn đăng nhập: trang không tải lại nên tự bỏ mật khẩu đã gõ
  const co = TK.mk || TK.ds.some(t => t.mk || t.mkMo || t.mkHien); TK.mk = null; if (!co) return;
  TK.ds.forEach(t => { if (t.can_mk) { t.mk = ''; t.mkMo = t.mkHien = false; } }); tkVe(); }
function tkMkCho() {   // hàng chờ không mang mật khẩu (không lưu ở đâu): giữ câu và tệp ở ô nhập tới khi lượt trước xong
  if (!TK.ds.some(t => t.mk)) return false; bao(CHU_TK.mkCho, 'loi'); return true; }
function tkVe() { const e = $('#tk-ds'); if (!e) return; e.hidden = !TK.ds.length;
  e.innerHTML = TK.ds.length ? '<div class="tcm-tep">' + TK.ds.map(tkTheHtml).join('') + '</div>' + TK.ds.filter(t => t.can_mk).map(tkMkHtml).join('') + '<div class="tk-ghi">' + tkIc('info', 'var(--phu)', 14)
    + '<span>' + esc(CHU_TC['18'][0]) + '</span></div>' : '';
  TK.ds.forEach(t => { const o = t.can_mk && t.mkMo && $('#tk-mk-' + t.so); if (o) o.value = t.mk || ''; });
  if (typeof onCao === 'function') { const o = $('#tc-o'); if (o) onCao(o); } }
function tkVeThe(t) { const e = document.querySelector('#tk-ds [data-tk="' + t.so + '"]'); if (e) e.outerHTML = tkTheHtml(t); else tkVe(); }
function tkChan(lai) {   // guiTin / hcXep: true = chặn lần gửi này (QĐ440 C – chờ tải xong rồi tự gửi; tệp lỗi → không gửi)
  if (!TK.ds.length) return false;
  if (TK.ds.some(t => t.loi)) { bao(CHU_TK.loi, 'loi'); return true; }
  if (TK.ds.every(t => t.ma)) return false;
  if (!TK.cho) { TK.cho = true; const ht = D.htId; bao(CHU_TK.cho, 'thongtin');
    Promise.all(TK.ds.map(t => t.xong)).then(() => { TK.cho = false;
      const e = $('#tb-msg'), s = e && e.querySelector('span.f1'); if (e && !e.hidden && s && s.textContent === CHU_TK.cho) e.hidden = true;   // CDO XEP-N-T805 N1: tải xong → bỏ câu chờ (báo khác giữ)
      if (D.htId === ht) lai(); }); }
  return true; }
function tkGom() {   // tệp đã tải xong của lần gửi này: mã (api() kèm vào thân tin) + thẻ cho bong bóng tin vừa gửi
  if (!TK.ds.length) return null; TK.gui = TK.ds.map(t => t.ma); const mk = TK.ds.filter(t => t.mk).map(t => [t.ma, t.mk]); TK.mk = mk.length ? Object.fromEntries(mk) : null;
  return {ma: TK.gui, the: TK.ds.map(t => ({ten: t.ten, co: t.co, con: true}))}; }
function tkThan(duong, than) {   // api(): kèm mã tệp vào tin A31 (`tep`) / câu chờ A26 (`tep_ids`) – dùng 01 lần
  const k = duong === '/trochuyen' ? 'tep' : /^\/trochuyen\/[^/]+\/cho$/.test(duong) ? 'tep_ids' : null;
  if (!k || !TK.gui) return than; const ma = TK.gui, mk = TK.mk; TK.gui = TK.mk = null;
  return {...than, [k]: ma, ...(k === 'tep' && mk ? {mk_nen: mk} : {})}; }   // T128-09: mật khẩu chỉ đi kèm tin A31, 01 lần
function tkXong() { TK.ds = []; TK.gui = TK.mk = null; tkVe(); }   // gửi được: bỏ thẻ trên ô nhập
function tkTinHtml(x) {   // thẻ tệp trong tin đã gửi (TC_teptin): ảnh / tệp còn · "không còn xem lại được" (QĐ455 cột A; CPO T805-CHU-DADON)
  const ds = Array.isArray(x.tep) ? x.tep : []; if (!ds.length) return '';
  const C = CHU_TC['18'], mat = ds.some(t => !t.con);
  return '<div class="tk-tin">' + ds.map(t => {
    if (!t.con) return '<div class="tcm-anh lon tk-mat" role="img" aria-label="' + esc(C[7].replace('{tên ảnh}', t.ten)) + '" title="' + esc(C[8]) + '">'
      + tkIc(tkAnh(t.ten) ? 'image-off' : 'file-text', 'var(--phu)', 24) + '<span><b>' + esc(t.ten) + '</b><br>' + esc(C[7].replace('{tên ảnh} ', '')) + '</span></div>';
    return '<div class="tcm-the">' + (tkAnh(t.ten) ? '<span class="tcm-anh">' + tkIc('image', 'var(--phu)', 18) + '</span>' : tkIc('file-text', 'var(--xanh-chu)', 20))
      + '<div class="t"><b title="' + esc(t.ten) + '">' + esc(t.ten) + '</b><span class="phu">' + esc(xdCo(t.co)) + '</span></div></div>'; }).join('') + '</div>'
    + (mat ? '<div class="tcm-dung tk-dadon">' + tkIc('info', 'var(--phu)', 14) + '<span>' + esc(C[8]) + '</span></div>' : ''); }
function tkTha(hien) {   // lớp thả tệp phủ khung trò chuyện (TC_tep kéo thả)
  const g = $('#p08 .tc-giua'); if (!g) return; let l = $('#tk-tha');
  if (!hien) { if (l) l.hidden = true; return; }
  if (!l) { l = document.createElement('div'); l.id = 'tk-tha'; l.className = 'tk-tha'; l.setAttribute('aria-hidden', 'true'); g.appendChild(l); }
  const C = CHU_TC['18']; l.innerHTML = tkIc('file-text', 'var(--xanh-chu)', 36) + '<b>' + esc(C[4]) + '</b><span>' + esc(C[5] + ' · ' + C[6]) + '</span>'; l.hidden = false; }
const tkCoTep = ev => !!ev.dataTransfer && [...(ev.dataTransfer.types || [])].includes('Files') && tkMoDuoc();
window.addEventListener('dragenter', ev => { if (!tkCoTep(ev)) return; ev.preventDefault(); TK.sau++; tkTha(true); });
window.addEventListener('dragover', ev => { if (!tkCoTep(ev)) return; ev.preventDefault(); ev.dataTransfer.dropEffect = 'copy'; });
window.addEventListener('dragleave', ev => { if (!tkCoTep(ev)) return; TK.sau = Math.max(0, TK.sau - 1); if (!TK.sau) tkTha(false); });
window.addEventListener('drop', ev => { if (!tkCoTep(ev)) { if (TK.sau) { TK.sau = 0; tkTha(false); } return; }
  ev.preventDefault(); TK.sau = 0; tkTha(false);
  Promise.all([...(ev.dataTransfer.files || [])].map(tkChup)).then(ds => ds.forEach(tkThem)); });
function tkChup(f) {   // đọc byte ngay trong lúc thả (tệp kéo từ ứng dụng khác có thể không đọc lại được sau sự kiện)
  let doc; try { doc = f.arrayBuffer(); } catch (e) { return Promise.resolve(f); }
  return Promise.resolve(doc).then(b => b && b.byteLength ? new File([b], f.name || 'tep', {type: f.type || 'application/octet-stream'}) : f).catch(() => f); }
const tkDai = s => { const c = String(s || '').replace(/\r\n?/g, '\n'); return c.length > TK_DAI.chu || c.split('\n').length > TK_DAI.dong; };
document.addEventListener('paste', ev => {   // dán ảnh / tệp → thẻ tệp; dán đoạn dài → hộp hỏi P17-03 (không cắt chữ nào)
  const o = ev.target; if (!o || o.id !== 'tc-o' || !ev.clipboardData) return;
  const tep = [...(ev.clipboardData.items || [])].filter(x => x.kind === 'file').map(x => x.getAsFile()).filter(Boolean);
  if (tep.length) { ev.preventDefault(); tep.forEach(tkThem); return; }
  const chu = ev.clipboardData.getData('text/plain'); if (!tkDai(chu)) return;
  ev.preventDefault(); tkHoiDan(chu, o.selectionStart ?? o.value.length, o.selectionEnd ?? o.value.length); });
function tkHoiDan(chu, dau, cuoi) {
  const c = String(chu).replace(/\r\n?/g, '\n'), H = CHU_TK.dan; tkDongDan(false);
  const l = document.createElement('div'); l.id = 'tk-lop'; l.className = 'tcm-lop';
  l.innerHTML = '<div class="tcm-hop tk-hop" role="dialog" aria-modal="true" aria-labelledby="tk-dan-ten"><div class="d">' + tkIc('clipboard-paste', 'var(--chu)', 20)
    + '<span class="tk-f" id="tk-dan-ten">' + esc(H[0]) + '</span><button type="button" class="tk-x" data-tk-dan="huy" aria-label="' + esc(CHU_TC['20'][6]) + '">'
    + tkIc('x', 'var(--phu)', 18) + '</button></div><div class="t"><div>' + esc(H[1].replace('{n}', tkSo(c.length)).replace('{m}', tkSo(c.split('\n').length)))
    + '</div><textarea class="tk-xem" readonly aria-label="' + esc(H[2]) + '"></textarea></div><div class="c"><button type="button" class="tcm-btn" data-tk-dan="huy">'
    + esc(H[3]) + '</button><button type="button" class="tcm-btn" data-tk-dan="kem">' + esc(H[4]) + '</button><button type="button" class="tcm-btn chinh" data-tk-dan="vao">'
    + esc(H[5]) + '</button></div></div>';
  document.body.appendChild(l); l.querySelector('.tk-xem').value = c; TK.dan = {chu: c, dau, cuoi};
  l.querySelector('[data-tk-dan="vao"]').focus(); }
function tkDongDan(tra) { const l = $('#tk-lop'); if (l) l.remove(); TK.dan = null; if (tra) { const o = $('#tc-o'); if (o) o.focus(); } }
function tkDan(k) {   // P17-03: Hủy · Đính kèm thành tệp .txt · Dán vào ô nhập (đủ chữ, đúng chỗ con trỏ)
  const d = TK.dan; if (!d) return; tkDongDan(true); const o = $('#tc-o');
  if (k === 'vao' && o) { o.setRangeText(d.chu, Math.min(d.dau, o.value.length), Math.min(d.cuoi, o.value.length), 'end');
    o.dispatchEvent(new Event('input', {bubbles: true})); if (typeof onCao === 'function') onCao(o); }
  if (k === 'kem') { const b = new Date(), g = [b.getHours(), b.getMinutes(), b.getSeconds()].map(x => String(x).padStart(2, '0')).join('');
    tkThem(new File([d.chu], CHU_TK.tepDan.replace('{gio}', g), {type: 'text/plain'})); } }
document.addEventListener('click', ev => {
  const e = ev.target, b = e && e.closest ? e.closest('button') : null, m = $('#tk-menu');
  if (m && !m.hidden && !(e.closest && (e.closest('#tk-menu') || e.closest('#tk-cong')))) tkDong(false);
  if (TK.dan && e && e.id === 'tk-lop') return tkDan('huy');   // bấm ngoài hộp = Hủy
  if (!b) return;
  if (b.id === 'tk-cong') { if (m && !m.hidden) tkDong(true); else tkMo(); return; }
  if (b.dataset.tkMuc) { const x = TK.menu.find(y => y.id === b.dataset.tkMuc); if (!(x && x.giu)) tkDong(false); if (x) x.chay(); return; }   // T8-07: mục công tắc giữ menu mở
  if (b.dataset.tkGo) return tkGo(+b.dataset.tkGo);
  if (b.dataset.tkMk || b.dataset.tkMkmat) return tkMkNut(b);
  if (b.dataset.tkLai) { const t = TK.ds.find(y => y.so === +b.dataset.tkLai); if (t) { tkTai(t); tkVeThe(t); } const o = $('#tc-o'); if (o) o.focus(); return; }   // N5: thẻ vẽ lại → tiêu điểm về ô nhập
  if (b.dataset.tkDan) tkDan(b.dataset.tkDan); });
document.addEventListener('input', ev => { const so = ev.target && ev.target.dataset && ev.target.dataset.tkMko, t = so && TK.ds.find(x => x.so === +so); if (t) t.mk = ev.target.value; });   // T128-09
document.addEventListener('keydown', ev => {   // đăng ký TRƯỚC bộ Esc chung (cuối tệp)
  if (ev.key === 'Enter' && ev.target && ev.target.dataset && ev.target.dataset.tkMko) { ev.preventDefault(); const o = $('#tc-o'); if (o) o.focus(); return; }
  if (TK.dan) { const l = $('#tk-lop');
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); tkDan('huy'); return; }
    if (ev.key === 'Tab' && l) { const ds = [...l.querySelectorAll('button,textarea')], i = ds.indexOf(document.activeElement);   // giữ con trỏ trong hộp
      ev.preventDefault(); ds[(i + (ev.shiftKey ? -1 : 1) + ds.length) % ds.length].focus(); }
    return; }
  const m = $('#tk-menu');
  if (m && !m.hidden) { const ds = [...m.querySelectorAll('button')], i = ds.indexOf(document.activeElement);
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); tkDong(true); return; }
    if (ev.key === 'Tab') { tkDong(false); return; }
    const k = {ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: ds.length - 1}[ev.key];
    if (k !== undefined && ds.length) { ev.preventDefault(); ds[(k + ds.length) % ds.length].focus(); return; } }
  if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && !ev.shiftKey && String(ev.key).toLowerCase() === 'u' && tkMoDuoc()) { ev.preventDefault(); tkChon(); } });
tkGan();
// </TEPDK>
// <GOIY> 0.11.0 P17 T8-07 – PD63 gợi ý câu tiếp theo (QĐ443 mặc định tắt; bản vẽ TC_goiy, TC_goiy2 tc0110.js 395–397, HC17a menu nút +;
// CDO 99.Ra_C8C 07-1…07-4; CPO 16:56 áp 07-2: ">" là nút, vùng chạm 44 × 44 ở điện thoại, ≥ 24 ở máy tính – QĐ751). Lượt xong (sự kiện
// 'xong', không còn lượt kế) → A28 {hoithoai_id} → chữ xám trong ô trống: lớp gương đặt đè ô nhập (phần đã gõ trong suốt, phần còn lại
// màu --phu, ">" ngay sau chữ cuối). Gõ theo gợi ý (không xét hoa / dấu) thì phần còn lại vẫn xám; gõ khác → nghỉ 1.200 ms thì hỏi A28
// {dang_go} đoán nốt câu, ≤ 05 lần / lượt, 01 lần 01 lúc. Tab / bấm ">" nhận cả câu, → ở cuối chữ nhận 01 từ. Gửi tin, sang cuộc khác,
// tắt công tắc → bỏ gợi ý. Chữ gợi ý chỉ ở bộ nhớ trang: không lưu trình duyệt, không gửi đi đâu khác.
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/chat-suggest.js
// 43–92 (so chữ bỏ dấu 01 ký tự đổi 01 ký tự, phần còn lại, 01 từ, phím Tab / →, chữ đủ để đoán nốt), 236–313 (lớp gương, ô cao theo
// phần xám), 330–375 (đoán nốt khi gõ, 01 lần 01 lúc), 426–445 (mục công tắc trong menu nút +) – viết lại, không chép nguyên văn.
const CHU_GY = {menu: CHU_TC['4d'][1].replace(/\s*\(.*\)$/, ''),   // "Gợi ý câu tiếp theo" (4d, bỏ phần ghi chú "(công tắc)")
  nhan: CHU_TC['4d'][3].replace(/^nhãn đọc:\s*/, '')};   // "Gợi ý câu tiếp theo, bấm Tab để nhận" (4d)
const GY_CHO = 1200, GY_LAN = 5, GY_NHAP = 200;   // Tasklist T8-07: chờ 1.200 ms, ≤ 05 lần / lượt; máy chủ nhận đoán nốt ≤ 200 ký tự
const GY = {bat: false, nap: null, ht: null, sug: '', live: '', so: 0, hen: 0, ban: false, dung: 0, hoi: {}, lop: null, ph: null, can: 0, canCua: null};
const gyCan = o => (GY.lop && !GY.lop.hidden && GY.canCua === o.value ? GY.can : 0);   // onCao: cao cần cho phần xám (0 = không hiện)
const gyNfc = s => { s = String(s ?? ''); try { return s.normalize('NFC'); } catch (e) { return s; } };
function gyGap(s) {   // chữ thường, bỏ dấu tiếng Việt; 01 ký tự vào 01 ký tự ra → vị trí trong chữ gập = vị trí trong chữ NFC
  const t = gyNfc(s); let o = '';
  for (let i = 0; i < t.length; i++) { const c = t[i], th = c.toLowerCase(); let g = th; try { g = th.normalize('NFD').charAt(0); } catch (e) { g = th; }
    if (g === '\u0111') g = 'd'; o += g >= 'a' && g <= 'z' ? g : (th.length === 1 ? th : c); }
  return o; }
function gyCon(v, f) { v = gyNfc(v); f = gyNfc(f); if (!f || v.length >= f.length) return ''; return gyGap(f).slice(0, v.length) === gyGap(v) ? f.slice(v.length) : ''; }
const gyTu = r => { const m = /^\s*\S+/.exec(String(r || '')); return m ? m[0] : String(r || ''); };
const gyNhapDuoc = v => { v = String(v || ''); return v.length <= GY_NHAP && v.trim().indexOf('\n') < 0 && v.replace(/\s/g, '').length >= 2; };
function gyChon(v) { if (!v) return GY.sug; if (GY.live && gyCon(v, GY.live)) return GY.live; return GY.sug && gyCon(v, GY.sug) ? GY.sug : ''; }
function gyNap(lai) {   // công tắc P01 `goiy_cautiep` (chưa có dòng = tắt) – đọc qua GET riêng, không làm hỏng trang khi lỗi
  if (!GY.nap || lai) GY.nap = fetch('/api/trochuyen/goiy/congtac', {credentials: 'same-origin', headers: {'X-IGM360': '1'}})
    .then(r => r.ok ? r.json() : null).then(d => { if (d) { GY.bat = d.bat === true; tkVeCong(); if (!GY.bat) gyBo(); } else GY.nap = null; })
    .catch(() => { GY.nap = null; });
  return GY.nap; }
async function gyGoi(than) {   // A28 – lỗi / 409 / mất kết nối → null (gợi ý im lặng, không báo lỗi, không đổi dải mất kết nối)
  try { const r = await fetch('/api/trochuyen/goiy', {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-IGM360': '1'}, body: JSON.stringify(than)});
    const d = await r.json().catch(() => null);
    if (r.status === 409 && d && d.ma === 'goiy_tat') { GY.bat = false; tkVeCong(); }
    return r.ok ? d : null; } catch (e) { return null; } }
function gyBo() {   // bỏ gợi ý của lượt (gửi tin, sang cuộc khác, tắt công tắc)
  GY.so++; clearTimeout(GY.hen); GY.hen = 0; GY.ban = false; GY.dung = 0; GY.hoi = {}; GY.ht = null; GY.sug = ''; GY.live = ''; gyAn(); }
async function gyHoi(ht) {   // gọi khi lượt xong: đọc lại công tắc (thẻ khác có thể vừa đổi) rồi hỏi A28
  gyBo(); const so = GY.so; await gyNap(true); if (so !== GY.so || !GY.bat || !ht || D.htId !== ht) return;
  GY.ht = ht; const d = await gyGoi({hoithoai_id: ht}); if (so !== GY.so || D.htId !== ht) return;
  GY.sug = (d && Array.isArray(d.goiy) && typeof d.goiy[0] === 'string') ? d.goiy[0] : ''; gyVe(); gyHen(); }
function gyMuon(o) {   // có nên hỏi đoán nốt chữ đang gõ không
  return !!o && GY.bat && !!GY.ht && GY.ht === D.htId && GY.dung < GY_LAN && gyNhapDuoc(o.value) && !GY.hoi[o.value] && !gyChon(o.value)
    && (o.selectionStart == null || o.selectionStart === o.value.length) && document.activeElement === o
    && !(typeof MIC !== 'undefined' && MIC && MIC.R); }
function gyHen() { clearTimeout(GY.hen); GY.hen = 0; if (gyMuon($('#tc-o'))) GY.hen = setTimeout(gyNot, GY_CHO); }
async function gyNot() {
  GY.hen = 0; const o = $('#tc-o'); if (GY.ban || !gyMuon(o)) return; if (ON.go) { gyHen(); return; }   // đang gõ dấu: chữ chưa xong
  const go = o.value, so = GY.so; GY.ban = true; GY.dung++; GY.hoi[go] = 1;
  const d = await gyGoi({hoithoai_id: GY.ht, dang_go: go}); if (so !== GY.so) return; GY.ban = false;
  const f = (d && Array.isArray(d.goiy) && typeof d.goiy[0] === 'string') ? d.goiy[0] : ''; if (f && gyCon(go, f)) GY.live = f;
  gyVe(); gyHen(); }
function gyAn() {
  const l = GY.lop; if (l) l.hidden = true; if (GY.vung) GY.vung.hidden = true; const o = $('#tc-o'); if (!o) return;
  if (GY.ph !== null) { o.placeholder = GY.ph; GY.ph = null; } o.classList.remove('gy-co');
  if (GY.can) { GY.can = 0; GY.canCua = null; if (typeof onCao === 'function') onCao(o); } }   // ô về cao theo chữ đã gõ
function gyVe() {
  const o = $('#tc-o'), f = o && GY.bat && GY.ht && GY.ht === D.htId && !o.disabled && !o.readOnly ? gyChon(o.value) : '';
  const con = f ? gyCon(o.value, f) : ''; if (!con) { gyAn(); return; }
  const k = o.parentElement; if (!k) return; let l = GY.lop;
  if (!l) { l = document.createElement('div'); l.className = 'gy-lop';
    l.innerHTML = '<span class="gy-da" aria-hidden="true"></span><span class="gy-con" aria-hidden="true"></span><span class="gy-duoi"><span class="gy-con"'
      + ' aria-hidden="true"></span><span class="gy-di" aria-hidden="true">&gt;</span></span>';
    GY.lop = l; }
  let v = GY.vung;   // L-T807-VUNGBAM: vùng bấm ">" là nút riêng CẠNH lớp gương (lớp gương cắt theo khung ô)
  if (!v) { v = document.createElement('button'); v.type = 'button'; v.className = 'gy-vung'; v.tabIndex = -1;
    v.addEventListener('mousedown', ev => ev.preventDefault());   // giữ con trỏ ở ô (điện thoại giữ bàn phím)
    v.addEventListener('click', () => gyNhan(false)); GY.vung = v; }
  v.setAttribute('aria-label', CHU_GY.nhan); v.title = CHU_GY.nhan;
  if (l.parentElement !== k || l.previousElementSibling !== o) k.insertBefore(l, o.nextSibling);
  if (v.parentElement !== k || v.previousElementSibling !== l) k.insertBefore(v, l.nextSibling);
  const m = /^([\s\S]*?)(\S\s*)$/.exec(con) || [con, con, ''], ds = l.querySelectorAll('.gy-con');   // ">" dính 01 ký tự cuối (CDO (4): cả từ cuối dài → ">" ra ngoài ô)
  l.querySelector('.gy-da').textContent = o.value; ds[0].textContent = m[1]; ds[1].textContent = m[2];
  if (GY.ph === null) GY.ph = o.placeholder; o.placeholder = o.value ? GY.ph : f; o.classList.add('gy-co');   // máy đọc màn hình đọc gợi ý ở ô trống
  const cs = getComputedStyle(o);
  ['fontFamily', 'fontSize', 'fontWeight', 'lineHeight', 'letterSpacing', 'wordSpacing', 'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft']
    .forEach(p => { l.style[p] = cs[p]; });
  if (o.dataset.gyPb !== undefined) l.style.paddingBottom = o.dataset.gyPb + 'px';   // L-T807-TRANCUON: lớp gương giữ đệm GỐC (đệm thêm chỉ ở ô)
  l.hidden = false; l.style.width = o.clientWidth + 'px'; l.style.height = 'auto';
  GY.can = l.offsetHeight; GY.canCua = o.value; if (typeof onCao === 'function') onCao(o);   // phần xám dài → ô cao theo (onCao, trần 40% – QĐ757)
  l.style['top'] = (o.offsetTop + o.clientTop) + 'px'; l.style['left'] = (o.offsetLeft + o.clientLeft) + 'px';
  l.style.width = o.clientWidth + 'px'; l.style.height = o.clientHeight + 'px'; l.scrollTop = o.scrollTop;
  gyDatVung(); }
function gyDatVung() {   // L-T807-VUNGBAM: đặt vùng bấm theo ">" – gọi ở gyVe và lúc cuộn ô
  const l = GY.lop, v = GY.vung, o = $('#tc-o'); if (!l || !v || !o) return;
  if (l.hidden) { v.hidden = true; return; }
  const q = l.querySelector('.gy-di').getBoundingClientRect(), ql = l.getBoundingClientRect(), qo = o.getBoundingClientRect();
  const qk = o.parentElement.getBoundingClientRect(), gy = q['top'] + q.height / 2, gx = q.left + q.width / 2;
  v.hidden = gy < ql['top'] || gy > ql['bottom'] || gx < ql.left || gx > ql['right'];   // ">" khuất khỏi ô (cuộn / ngang) → không có vùng bấm
  if (v.hidden) return;
  const w = v.offsetWidth, h = v.offsetHeight;   // CDO (2): ngang trong ô (không đè nút Thêm tệp / Ghi âm, khe 08 px), dọc trong khung ô nhập
  const x = Math.min(Math.max(gx - w / 2, qo.left), qo['right'] - w), y = Math.min(Math.max(gy - h / 2, qk['top']), qk['bottom'] - h);
  v.style['left'] = (l.offsetLeft + x - ql.left) + 'px'; v.style['top'] = (l.offsetTop + y - ql['top']) + 'px'; }
function gyNhan(tu) {   // Tab / ">" nhận cả câu; tu = true (phím →): nhận 01 từ
  const o = $('#tc-o'), f = o ? gyChon(o.value) : '', con = f ? gyCon(o.value, f) : ''; if (!con) return false;
  const chu = tu ? f.slice(0, f.length - con.length + gyTu(con).length) : f;
  o.value = chu; try { o.focus(); o.setSelectionRange(chu.length, chu.length); } catch (e) { /* ô không chọn được vùng */ }
  o.dispatchEvent(new Event('input', {bubbles: true})); return true; }
async function gyDat(bat) {   // mục công tắc trong menu nút +: đường riêng POST /trochuyen/goiy/congtac {bat} (F04 01 dòng khi đổi)
  const cu = GY.bat; GY.bat = bat; tkVeCong();
  try { const d = await api('/trochuyen/goiy/congtac', {bat}); GY.bat = d.bat === true; } catch (e) { GY.bat = cu; bao(cau(e.message), 'loi'); }
  tkVeCong(); if (!GY.bat) gyBo(); }
function tkVeCong() {   // vẽ lại trạng thái công tắc của mục đang hiện trong menu nút + (không đóng menu)
  const m = $('#tk-menu'); if (!m || m.hidden) return;
  m.querySelectorAll('[data-tk-muc]').forEach(b => { const x = TK.menu.find(y => y.id === b.dataset.tkMuc); if (!x || !x.cong) return;
    const on = !!x.cong(); b.setAttribute('aria-checked', String(on)); const i = b.querySelector('input'); if (i) i.checked = on; }); }
tkDangKy({id: 'goiy', thu: 90, vach: true, ic: 'sparkles', nhan: () => CHU_GY.menu, cong: () => GY.bat, giu: true, chay: () => gyDat(!GY.bat)});   // HC17a
document.addEventListener('input', ev => { const o = ev.target; if (!o || o.id !== 'tc-o') return; gyVe(); gyHen(); });   // sau bộ onCao của ô (đăng ký trước)
document.addEventListener('keydown', ev => {   // Tab nhận cả câu · → ở cuối chữ nhận 01 từ (không phím bổ trợ, không đang gõ dấu)
  const o = ev.target; if (!o || o.id !== 'tc-o' || ev.defaultPrevented || ev.shiftKey || ev.ctrlKey || ev.altKey || ev.metaKey || ON.go || ev.isComposing) return;
  if (ev.key === 'Tab') { if (gyNhan(false)) ev.preventDefault(); return; }
  if (ev.key === 'ArrowRight' && o.selectionStart === o.value.length && o.selectionEnd === o.value.length && gyNhan(true)) ev.preventDefault(); });
addEventListener('resize', () => { if (GY.lop && !GY.lop.hidden) gyVe(); });
function gySauLuot(pX) {   // theoLuot: lượt xong, không còn lượt kế → SAU khi xongLuot vẽ xong mới hỏi A28 (không đua vẽ lại)
  const id = D.htId; if (!id) return; Promise.resolve(pX).catch(() => {}).then(() => { if (D.htId === id && !LUOT.id) gyHoi(id); }); }
(() => { const o = $('#tc-o'); if (o) o.addEventListener('scroll', () => { if (GY.lop && !GY.lop.hidden) { GY.lop.scrollTop = o.scrollTop; gyDatVung(); } }); })();
gyNap();
// </GOIY>
// <LENH> 0.11.0 P17 T8-07 – PD65 lệnh "/" (QĐ546 (8); R2: chỉ lệnh của bản có tính năng; QĐ756 bảng lệnh HC17c – bám mép trái
// ô nhập, đáy bảng cách ô 06, rộng min(560, rộng ô) / điện thoại bằng ô, cao tối đa min(320, nửa cửa sổ) rồi cuộn; tên + mô tả 05 lệnh
// QĐ698 (2)). Lệnh chỉ nhận ở ĐẦU ô nhập; gõ "/" + chữ không khớp lệnh nào → ẩn bảng (CDO 07-6). ↑ ↓ chọn, Enter / Tab chạy, Esc đóng
// (bắt ở pha capture: không tới Esc dừng lượt, không tới Enter gửi tin). Câu trả lời lệnh: /help, /model → bong bóng cục bộ trong luồng,
// không gửi AI, không lưu (CDO 07-9 A, TẠM VT-03); /stop, /export → hộp báo nhanh. Trường `nhom` để sẵn: ≥ 02 nhóm mới hiện tiêu đề.
// Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/chat-slash.js
// 76 (lệnh phiên chỉ ở đầu ô), 364–395 (vẽ bảng, nhóm), 401–421 (chọn: lệnh không cần nội dung chạy ngay), 427–452 (mở theo chữ gõ, phím) –
// viết lại, không chép nguyên văn.
const CHU_LH = {
  ds: [['new', 'Trò chuyện mới', 'Bắt đầu cuộc trò chuyện mới'], ['stop', 'Dừng', 'Dừng lượt đang trả lời'],
    ['model', 'Đổi mô hình', 'Mở bảng chọn mô hình, hoặc gõ /model kèm tên mô hình'], ['export', 'Xuất ra tệp .md', 'Tải cuộc trò chuyện này về thành tệp .md'],
    ['help', 'Trợ giúp', 'Xem các lệnh của phần mềm'],   // QĐ698 (2) – F05-4
    ['memory', 'Mục lục bộ não', 'Xem các mục bộ não đang nhớ']],   // T125-01 (QĐ546 (8)); chữ QĐ861 (MEM-01, MEM-02 cột B)
  nhom: {lenh: CHU_TK.lenh},   // P17-01 (QĐ754) "Lệnh"
  tieu: 'Lệnh của phần mềm', chan: 'Lệnh chỉ chạy khi gõ ở đầu ô nhập.',   // TẠM P17-08 cột A – chờ anh ở đợt gom chữ (QĐ648)
  khongDung: 'Không có lượt nào đang trả lời.',   // TẠM P17-09 cột A (QĐ648)
  mhDang: 'Đang dùng {nguồn} · {mô hình}. Gõ /model kèm tên để đổi.', mhDoi: 'Đã chuyển sang {nguồn} · {mô hình}.',
  mhNhieu: '"{chữ}" khớp nhiều mô hình: {ds}. Gõ đủ tên hơn hoặc mở bảng chọn.',
  mhKhong: 'Không có mô hình nào khớp "{chữ}". Gõ /model để mở bảng chọn.',   // TẠM P17-07 cột A (QĐ648)
  xuat: 'Đã tải cuộc trò chuyện về: {tên tệp}.', xuatRong: 'Chưa có tin nào để xuất.',   // F17b – QĐ702
  mcTieu: 'Mục lục {tên bộ não}',   // QĐ861 MEM-03 B
  get mcRong() { return (typeof xh === 'function' ? xh : String)('Bộ não này chưa có mục nào. AI tự ghi khi học từ trò chuyện hoặc khi {Gọi} gửi câu "lưu vào bộ não".'); },   // QĐ861 MEM-04 B
  mcCat: 'Còn {n} mục nữa – xem đủ ở mục Bộ não.', mcChu: 'Chỉ tài khoản Chủ xem được mục lục bộ não.',
  mcLoi: 'Chưa đọc được mục lục bộ não. Thử lại sau.' };   // T125-01 /memory – chữ QĐ861: MEM-05 A, MEM-06, MEM-07 B (mcChu mẫu QĐ651 / QĐ652, QĐ483)
const LH_DS = CHU_LH.ds.map(([ma, ten, mota]) => ({ma, ten, mota, nhom: 'lenh'}));
// T125-01: /memory chỉ Chủ thấy (QĐ483 "giai đoạn 1 chỉ Chủ xem" – như lối vào Bộ não bnLoiVao T124-05); vai khác không có lệnh trong
// bảng, gõ "/memory" thì gửi như tin thường. Chưa biết vai (trước khi nạp tài khoản) → giữ, máy chủ chặn 403 chi_chu.
const lhDs = () => LH_DS.filter(x => x.ma !== 'memory' || !D.vaiTro || D.vaiTro === 'chu');
const LH = {ds: [], chon: 0};
const lhMo = () => { const b = $('#lh-bang'); return !!b && !b.hidden; };
function lhLoc(v) {   // chữ đang gõ ở đầu ô nhập ("/" + tên chưa có dấu cách) → các lệnh khớp đầu tên; không phải lệnh → null
  const m = /^\/([^\s/]*)$/.exec(String(v || '')); if (!m) return null; const q = m[1].toLowerCase();
  return lhDs().filter(x => x.ma.startsWith(q)); }
function lhAn() { const b = $('#lh-bang'); if (b) b.hidden = true; LH.ds = []; const o = $('#tc-o'); if (o) o.removeAttribute('aria-activedescendant'); }
function lhVe() {
  const o = $('#tc-o'), k = o && o.parentElement, g = $('#p08 .tc-giua');
  const ds = o && k && g && (o.selectionStart == null || o.selectionStart === o.value.length) ? lhLoc(o.value) : null;
  if (!ds || !ds.length) { lhAn(); return; }
  if (LH.ds.map(x => x.ma).join() !== ds.map(x => x.ma).join()) LH.chon = 0; LH.ds = ds;
  let b = $('#lh-bang'); if (!b) { b = document.createElement('div'); b.id = 'lh-bang'; b.className = 'lh-bang'; b.setAttribute('role', 'listbox'); g.appendChild(b);
    b.addEventListener('mousedown', ev => ev.preventDefault());   // giữ con trỏ ở ô nhập
    b.addEventListener('click', ev => { const r = ev.target.closest && ev.target.closest('[data-lh]'); if (r) lhChon(+r.dataset.lh); }); }
  b.setAttribute('aria-label', CHU_TK.lenh);
  const nhom = [...new Set(ds.map(x => x.nhom))], loc = o.value.length > 1, dau = nhom.length >= 2 && !loc;
  let html = '', nCu = null;
  ds.forEach((x, i) => { if (dau && x.nhom !== nCu) { html += '<div class="lh-nhom" role="presentation">' + esc(CHU_LH.nhom[x.nhom] || '') + '</div>'; nCu = x.nhom; }
    html += '<div class="lh-dong' + (i === LH.chon ? ' on' : '') + '" role="option" id="lh-' + i + '" data-lh="' + i + '" aria-selected="' + (i === LH.chon) + '">'
      + '<span class="lh-k">/' + esc(x.ma) + '</span><span class="lh-x"><span class="lh-n">' + esc(x.ten) + '</span><span class="lh-m">' + esc(x.mota) + '</span>'
      + (nhom.length >= 2 && loc ? '<span class="lh-m">' + esc(CHU_LH.nhom[x.nhom] || '') + '</span>' : '') + '</span></div>'; });
  b.innerHTML = html; b.hidden = false; o.setAttribute('aria-activedescendant', 'lh-' + LH.chon);
  const r = k.getBoundingClientRect(), q = g.getBoundingClientRect(), mb = !!$('#app.mb');
  b.style['left'] = Math.round(r.left - q.left) + 'px'; b.style['bottom'] = Math.round(q['bottom'] - r['top'] + 6) + 'px';
  const dc = $('#p08 .tc-dau'), tren = Math.max(8, dc && dc.getBoundingClientRect ? dc.getBoundingClientRect()['bottom'] + 8 : 8);   // không lọt dưới thanh đầu cuộc
  b.style.width = Math.round(mb ? r.width : Math.min(560, r.width)) + 'px';
  b.style.maxHeight = Math.round(Math.max(120, Math.min(320, innerHeight / 2, r['top'] - 6 - tren))) + 'px';
  const on = b.querySelector('.lh-dong.on'); if (on && on.scrollIntoView) on.scrollIntoView({block: 'nearest'}); }
function lhChon(i) { const x = LH.ds[i]; if (!x) return; const o = $('#tc-o'); lhAn(); if (o) { o.value = ''; o.dispatchEvent(new Event('input', {bubbles: true})); } lhChay(x.ma, ''); }
function lhGui(chu) {   // guiTin: gõ đủ lệnh ở đầu ô rồi Enter ("/model opus") → chạy tại chỗ, không gửi AI; không phải lệnh → gửi như tin thường
  const m = /^\/([a-z]+)(?:\s+([\s\S]*))?$/i.exec(String(chu || '').trim()); const x = m && lhDs().find(y => y.ma === m[1].toLowerCase()); if (!x) return false;
  const o = $('#tc-o'); lhAn(); if (o) { o.value = ''; o.dispatchEvent(new Event('input', {bubbles: true})); } lhChay(x.ma, (m[2] || '').trim()); return true; }
async function lhBoNho() {   // T125-01 /memory: mục lục sổ tri thức của bộ não đang chọn (bộ não của cuộc đang mở, không có cuộc → chung) – chỉ Chủ
  // (QĐ483; máy chủ chặn 403 chi_chu). Bong bóng cục bộ như /help (VT-03), không gửi AI, không lưu. Chữ từ sổ luôn qua esc().
  // Phần lấy từ mã nguồn bên thứ ba (commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/chat-lenh.js 398–402 (lenhMemory), 212–221 (dinhDangBoNho), server/main.py
  // 34652–34675 (_doc_muc_luc_bo_nho, /slash/memory) – không chép nguyên văn.
  let kq; try { kq = await api('/bonao/mucluc' + (D.htId ? '?hoithoai_id=' + encodeURIComponent(D.htId) : '')); }
  catch (e) { if (e.matKetNoi) return; lhTra('<p>' + esc(e.ct && e.ct.ma === 'chi_chu' ? CHU_LH.mcChu : CHU_LH.mcLoi) + '</p>'); return; }
  const tieu = '<p><b>' + esc(CHU_LH.mcTieu.replace('{tên bộ não}', kq.ten_bonao || '')) + '</b></p>';
  if (!kq.so) { lhTra(tieu + '<p>' + (typeof cum === 'function' ? cum : esc)(CHU_LH.mcRong) + '</p>'); return; }   // CDO QĐ861 mục 8: giữ cụm "lưu vào bộ não" (Quychuan 121)
  const ten = Object.fromEntries(CHU_M9.loai), dau = m => (m.luongui ? ' · ' + CHU_BN.luonGui : '') + (m.khoa ? ' · ' + CHU_BN.khoa : '');
  lhTra(tieu + (kq.loai || []).filter(g => g.so).map(g => '<p><b>' + esc(ten[g.loai] || g.loai) + '</b> · ' + esc(CHU_BN.soMuc.replace('{n}', soVN(g.so))) + '</p><ul>'
    + (g.muc || []).map(m => '<li>' + esc(m.noidung) + esc(dau(m)) + '</li>').join('') + '</ul>'
    + (g.cat ? '<p>' + esc(CHU_LH.mcCat.replace('{n}', soVN(g.cat))) + '</p>' : '')).join('')); }
// 0.12.5 T125-02 "lưu vào bộ não" (QĐ477, QĐ859 A, QĐ497; chữ S5 QĐ509; CDA phiếu 24 mục 6.38.1, 6.39): tin của Chủ có câu "lưu vào bộ
// não" → máy chủ nạp tệp đính kèm vào kho thư mục (hoặc tài liệu kho câu trả lời liền trước) rồi chưng cất. Không nút mới (QĐ859, CDO):
// gửi tin như thường, kết quả là bong bóng cục bộ như /memory (07-9 A) hiện sau khi lượt AI xong. Chữ S5 đã duyệt; LB-01…08 duyệt QĐ861 (cột A).
const LB_RE = /lưu\s+(?:vào|lên)\s+bộ\s+não/i;
const CHU_LB = {dang: 'Đang chưng cất mẻ {i}/{s}', xong: 'Đã chưng cất {K} mục vào kho kiến thức.', trong: 'Không có điều gì mới để ghi.',   // S5 (QĐ509)
  xem: 'Xem', ht: 'Hoàn tác', daHt: 'Đã hoàn tác lần ghi này.', chay: 'Chạy {s} mẻ', huy: 'Hủy',
  get hoi() { return (typeof xh === 'function' ? xh : String)('Tài liệu dài, cần chưng cất {s} mẻ. {Gọi} đồng ý chạy không?'); },   // QĐ861 LB-01 A (S5 viết cho cuộc dài, đổi "Cuộc trò chuyện này" → "Tài liệu")
  loi: {ngoai_thumuc: 'Cuộc trò chuyện chưa nằm trong thư mục nào. Chuyển cuộc vào 01 thư mục rồi gửi lại câu "lưu vào bộ não".',   // QĐ861 LB-02 (S7)
    da_don: 'Tệp đính kèm không còn trên máy chủ. Đính kèm lại tệp rồi gửi "lưu vào bộ não".',   // QĐ861 LB-04 (L3)
    khong_tailieu: 'Chưa có tài liệu để lưu: đính kèm tệp, hoặc gửi "lưu vào bộ não" ngay sau câu trả lời có dùng tài liệu kho.',   // QĐ861 LB-03 (S6)
    dang_hoc: 'Bộ não đang học. Thử lại sau ít phút.', chi_chu: 'Chỉ tài khoản Chủ lưu được vào bộ não.',   // QĐ861 LB-05, LB-06
    hoan: 'Hết hạn mức AI nên chưa chưng cất được. Thử lại sau.', khac: 'Chưa chưng cất được. Thử lại sau.'}};   // QĐ861 LB-07, LB-08
const LB = {cho: new Set()};   // mã câu chờ (A26) có câu lệnh – câu gõ lúc lượt AI đang chạy đi hàng chờ, chưa có mã tin (CDA 6.40)
function lbGhiCho(cho, nd) { if (cho && LB_RE.test(nd || '')) LB.cho.add(cho); }
function lbSauCho(ht, cho) {   // câu chờ vừa được mở lượt + cuộc đã tải lại: tin người cuối cùng là câu đó → chạy như tin gửi thẳng
  if (!cho || !LB.cho.has(cho)) return; LB.cho.delete(cho); if (D.htId !== ht) return;
  const t = (D.tin || []).filter(x => x.vai === 'nguoi').pop(); if (t && t.id && LB_RE.test(t.noidung || '')) lbChay(ht, t.id); }
const lbHai = n => soVN(n);   // 1–9 → 02 chữ số, từ 1.000 chấm ngăn nghìn (Quychuan, CDO T125-01)
function lbTra(ht, html) {   // chờ lượt AI của cuộc xong mới vẽ (veTin vẽ lại #ds-tin); đã sang cuộc khác → không vẽ (kết quả ở Bộ não › Tự học)
  if (D.htId !== ht) return;
  if (S.tc === 'dang') { setTimeout(() => lbTra(ht, html), 1000); return; }
  lhTra(html); }
const lbP = chu => '<p>' + (typeof cum === 'function' ? cum : esc)(chu) + '</p>';   // cum(): đã thoát HTML, không tách cụm (CDO mục 5)
async function lbChay(ht, tin, dongY) {
  let r; try { r = await api('/trochuyen/' + encodeURIComponent(ht) + '/luubonao', {tin_id: tin, dong_y: !!dongY}); }
  catch (e) { if (e.matKetNoi) return; const m = e.ct && e.ct.ma; lbTra(ht, lbP(e.ct && e.ct.chu || CHU_LB.loi[m] || CHU_LB.loi.khac)); return; }
  if (r.kq === 'hoi') { lbTra(ht, lbP(CHU_LB.hoi.replace('{s}', lbHai(r.so_me))) + '<p><button type="button" class="btn btn-chinh nho" data-lb-chay="' + esc(tin) + '" data-lb-ht="' + esc(ht)
    + '">' + esc(CHU_LB.chay.replace('{s}', lbHai(r.so_me))) + '</button> <button type="button" class="btn btn-phu nho" data-lb-huy>' + esc(CHU_LB.huy) + '</button></p>'); return; }
  lbTheo(ht, tin); }
async function lbTheo(ht, tin) {   // hỏi tiến độ mỗi 02 giây tới khi xong
  let x; try { x = await api('/trochuyen/' + encodeURIComponent(ht) + '/luubonao/' + encodeURIComponent(tin)); }
  catch (e) { if (e.matKetNoi) setTimeout(() => lbTheo(ht, tin), 5000); else lbTra(ht, lbP(CHU_LB.loi.khac)); return; }
  if (x.kq === 'dang') { if (D.htId === ht) bao(CHU_LB.dang.replace('{i}', x.me || 1).replace('{s}', x.so_me || 1), 'thongtin'); setTimeout(() => lbTheo(ht, tin), 2000); return; }
  if (x.kq === 'trong') { lbTra(ht, lbP(CHU_LB.trong)); return; }
  if (x.kq !== 'xong') { lbTra(ht, lbP(CHU_LB.loi[x.kq] || CHU_LB.loi.khac)); return; }
  lbTra(ht, lbP(CHU_LB.xong.replace('{K}', lbHai(x.so || 0))) + '<p><button type="button" class="btn btn-phu nho" data-lb-xem="' + esc(x.bonao || '') + '">' + esc(CHU_LB.xem)
    + '</button> <button type="button" class="btn btn-phu nho" data-lb-undo="' + esc(x.tep || '') + '" data-lb-bn="' + esc(x.bonao || '') + '">' + esc(CHU_LB.ht) + '</button></p>'); }
async function lbBam(ev) {   // nút trong bong bóng: Chạy {s} mẻ · Hủy · Xem (Bộ não › Tự học) · Hoàn tác (đường hoàn tác mẻ sẵn có)
  const n = ev.target.closest && ev.target.closest('[data-lb-chay],[data-lb-huy],[data-lb-xem],[data-lb-undo]'); if (!n) return;
  const bb = n.closest('.lh-tra'), d = n.dataset;
  if (d.lbChay) { if (bb) bb.remove(); await lbChay(d.lbHt, d.lbChay, true); return; }
  if (d.lbHuy !== undefined) { if (bb) bb.remove(); return; }
  if (d.lbXem !== undefined) { BN.ma = d.lbXem || 'chung'; S.trang = 'bn'; BN.the = 'hoc'; ve(); if (typeof napBn === 'function') await napBn(); return; }
  let chu = CHU_LB.daHt; try { await api('/bonao/' + encodeURIComponent(d.lbBn || 'chung') + '/hoc/hoantac', {tep: d.lbUndo}); }
  catch (e) { if (e.matKetNoi) return; chu = CHU_LB.loi[e.ct && e.ct.ma] || CHU_LB.loi.khac; }   // lỗi ghi vào bong bóng (0 hộp báo mới)
  if (bb) bb.querySelector('.mk').innerHTML = lbP(chu); }
if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('click', lbBam);
function lhTra(html) {   // bong bóng trả lời cục bộ (07-9 A, TẠM): kiểu câu AI, không hàng nút, không vào D.tin – vẽ lại cuộc thì mất
  const d = $('#ds-tin'); if (!d) return; if (S.tc === 'rong') { S.tc = 'co'; ve(); }
  d.insertAdjacentHTML('beforeend', '<div class="tn ai lh-tra"><div class="tn-noi"><div class="mk">' + html + '</div></div></div>');
  if (typeof cuonDay === 'function') cuonDay(true); }
async function lhChay(ma, chu) {
  if (ma === 'new') { const n = document.querySelector('[data-tc-moi]'); if (n) n.click(); return; }
  if (ma === 'stop') { if (LUOT.id && S.tc === 'dang') await tdDung(); else bao(CHU_LH.khongDung, 'thongtin'); return; }
  if (ma === 'export') { if (!D.htId || !(D.tin || []).length) { bao(CHU_LH.xuatRong, 'thongtin'); return; }
    try { const ten = await p14XuatMd(D.htId); bao(CHU_LH.xuat.replace('{tên tệp}', ten || ''), 'xong'); } catch (e) { bao(cau(e.message), 'loi'); } return; }
  if (ma === 'memory') { await lhBoNho(); return; }
  if (ma === 'help') { lhTra('<p><b>' + esc(CHU_LH.tieu) + '</b></p><ul>' + lhDs().map(x => '<li><code>/' + esc(x.ma) + '</code> ' + esc(x.ten) + ' – ' + esc(x.mota) + '</li>').join('')
    + '</ul><p>' + esc(CHU_LH.chan) + '</p>'); return; }
  if (ma === 'model') { if (!chu) { MH.noi = 'chat'; MH.tim = ''; MH.mo = null; veNutMh(); if (await napDsMh(true)) veLaiMh(); return; }
    await napDsMh(); const tim = gyGap(chu), ds = [];
    for (const g of (D.dsmh ? D.dsmh.nhom : [])) for (const m of g.mohinh) { const ten = String(tenMh(m.ma, g.nhom, g)).replace(/\u00a0/g, ' ');
      if (gyGap(ten).includes(tim) || gyGap(m.ma || '').includes(tim)) ds.push({g, m, ten, tn: String(tenNguon(g)).replace(/\u00a0/g, ' ')}); }
    const dung = ds.filter(x => gyGap(x.ten) === tim || gyGap(x.m.ma || '') === tim), x = ds.length === 1 ? ds[0] : dung.length === 1 ? dung[0] : null;
    const dien = (t, y) => t.replace('{nguồn}', y.tn).replace('{mô hình}', y.ten);
    if (!ds.length) { lhTra('<p>' + esc(CHU_LH.mhKhong.replace('{chữ}', chu)) + '</p>'); return; }
    if (!x) { lhTra('<p>' + esc(CHU_LH.mhNhieu.replace('{chữ}', chu).replace('{ds}', ds.map(y => y.tn + ' · ' + y.ten).join(', '))) + '</p>'); return; }
    const cu = ghimKhoa(); if (cu && cu === x.m.khoa) { lhTra('<p>' + esc(dien(CHU_LH.mhDang, x)) + '</p>'); return; }
    const ok = await datGhim(x.m.khoa); if (!ok) return; delete D.hong[D.htId]; dongMh(); veNutMh();   // như chọn ở bảng chọn mô hình (A27)
    lhTra('<p>' + esc(dien(CHU_LH.mhDoi, x)) + '</p>'); } }
document.addEventListener('keydown', ev => {   // pha capture: chạy trước Esc dừng lượt (tdDung) và Enter gửi tin của trang
  if (!ev.target || ev.target.id !== 'tc-o') return;
  if (!lhMo()) {   // gõ đủ lệnh ở đầu ô rồi Enter ("/model opus", "/stop" khi đang trả lời) → chạy tại chỗ, không gửi AI, không xếp hàng
    if (onEnterGui(ev, ON.go, window) && lhGui(ev.target.value)) { ev.preventDefault(); ev.stopImmediatePropagation(); } return; }
  if (ON.go || ev.isComposing) return; const n = LH.ds.length; if (!n) return;
  const doi = {ArrowDown: 1, ArrowUp: -1}[ev.key];
  if (doi) { ev.preventDefault(); ev.stopImmediatePropagation(); LH.chon = (LH.chon + doi + n) % n; lhVe(); return; }
  if ((ev.key === 'Enter' && !ev.shiftKey) || (ev.key === 'Tab' && !ev.shiftKey)) { ev.preventDefault(); ev.stopImmediatePropagation(); lhChon(LH.chon); return; }
  if (ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); lhAn(); } }, true);
document.addEventListener('input', ev => { if (ev.target && ev.target.id === 'tc-o') lhVe(); });
document.addEventListener('focusout', ev => { if (ev.target && ev.target.id === 'tc-o') setTimeout(() => { if (document.activeElement !== $('#tc-o')) lhAn(); }, 120); });
// </LENH>
// <HANGDUOI> 0.11.0 P17 T8-03 – hàng dưới ô nhập (PD62 BV #26 TC_muc, #27 TC_hanmuc, #28 TC_mic / TC_khongmic, mục 30b; QĐ441, QĐ455 dòng 16,
// QĐ751; HC-P17-4 C – CPO T803-MUC-C; bản vẽ TẠM 95.Ra_P17 4.Banve_Theohang, 5.Banve_Mukhoa): chip mức suy nghĩ theo mô hình (nấc + mức
// mặc định do máy chủ cấp ở /mohinh/danhsach; cuộc đã có đổi qua A27, cuộc mới gửi kèm tin đầu), vòng hạn mức (số lớn hơn của 05 giờ /
// tuần), micro Web Speech vi-VN (không tự gửi, tự dừng 05 phút, Enter khi đang ghi → dừng + gửi, Hủy → trả chữ cũ).
// Học và viết lại từ mã gốc (tailieu/Songuongoc.md – tệp thanh chọn mức của dashboard 13–16, 104–110, 139–150: thanh theo nấc, phím mũi tên,
// khóa khi mô hình không cho chọn; plan-limit.js: vòng theo số cao hơn; dictate.js 409–460, 538–575: trình duyệt tự dừng thì nghe tiếp
// (tối đa 200 lần), không đợi onend quá lâu, lỗi quyền micro là lỗi dừng hẳn). Không chép nguyên văn.
const MUC_CHU = {minimal: 'Rất thấp', low: 'Thấp', medium: 'Vừa', high: 'Cao', xhigh: 'Rất cao', max: 'Tối đa',
  ultra: 'Cực cao'};   // CHU_TC '15' + bản vẽ tc0110.js 204; minimal, ultra TẠM (P17-14, P17-15 – Danhsach_Chu_Tam mục 1n)
const CHU_HD = {theoHang: 'Theo hãng',   // TẠM P17-16
  theoHangGiua: 'Theo mức mặc định của hãng',   // TẠM P17-17
  khoa: 'Mô hình này chưa báo các mức suy nghĩ. AI chạy theo mức của hãng.',   // TẠM P17-18
  dungGhi: 'Dừng ghi',   // TẠM (nhãn đọc nút ■ khi đang ghi – bản vẽ TC_mic)
  micKhongCo: 'Trình duyệt này chưa ghi âm thành chữ được. Dùng Chrome, Edge hoặc Safari bản mới.',   // TẠM P17-10 (1)
  micRong: 'Chưa nghe ra chữ nào. Nói gần micro hơn rồi thử lại.',   // TẠM P17-10 (2)
  micLoi: 'Ghi âm thành chữ bị lỗi. Thử lại.',   // TẠM P17-10 (3)
  micChan: 'Trình duyệt chưa cho dùng micro'};   // đã duyệt QĐ569
const mucTen = k => MUC_CHU[k] || CHU_HD.theoHang;
const LIEN_CUM = ['Mô hình', 'mức suy nghĩ', 'mức của hãng', 'Làm mới lúc'];   // N5 (CPO SUA-T803-GD): không ngắt dòng giữa 01 cụm từ
const lienCum = s => LIEN_CUM.reduce((t, c) => t.split(c).join(c.replace(/ /g, '\u00a0')), String(s));
const lucHm = iso => { if (!iso) return ''; const [d, m, y] = ngay(iso).split('/');   // N4 TC_hanmuc: "07:00 thứ Hai 01/12"; ngày theo múi đã chọn (ngay)
  if (y + '-' + m + '-' + d === homNay()) return luc(iso);
  const t = TT_THU[new Date(Date.UTC(+y, m - 1, +d)).getUTCDay()].replace(/^Thứ/, 'thứ');
  return (gio(iso) + ' ' + t + ' ' + d + '/' + m).replace(/ /g, '\u00a0'); };
const HD = {mo: null};   // hộp nổi đang mở: 'muc' | 'hm' | null
const mucDang = () => (D.htId ? (D.tcMuc && D.htId in D.tcMuc ? D.tcMuc[D.htId] : null) : D.mucMoi) || null;
const mucThem = than => (!than || than.hoithoai_id || !D.mucMoi ? than : {...than, muc: D.mucMoi});   // api(): tin đầu cuộc mới mang mức
async function mucChon(k) {   // true = đã nhận (cuộc mới: giữ ở trang tới tin đầu; cuộc đã có: máy chủ đã ghi H07)
  const ht = D.htId; if (!ht) { D.mucMoi = k || null; return true; }
  const tc = D.tcMuc = D.tcMuc || {}, cu = ht in tc ? tc[ht] : undefined; tc[ht] = k || null;
  try { const kq = await api('/trochuyen/' + encodeURIComponent(ht) + '/tuychon', {muc: k || null});
    tc[ht] = kq && kq.tuychon ? kq.tuychon.muc : (k || null); return true; }
  catch (e) { if (cu === undefined) delete tc[ht]; else tc[ht] = cu; bao(cau(e.message), 'loi'); return false; } }
function vongHm(n) {   // QĐ455 dòng 16: vòng theo số cao hơn – dưới 50 xanh lá, 50–79 vàng, từ 80 đỏ; không có số nào → null (ẩn vòng)
  const so = n ? [n.tyle_5gio, n.tyle_tuan].filter(x => typeof x === 'number' && isFinite(x)) : [];
  if (!so.length) return null;
  const pt = Math.max(0, Math.min(100, Math.round(Math.max(...so))));
  return {pt, mau: mauHm(pt)}; }
const mauHm = pt => (pt >= 80 ? 'var(--canh)' : pt >= 50 ? 'var(--xem)' : 'var(--dat)');
const vongSvg = (pt, mau, co) => { const r = co / 2 - 3, cv = 2 * Math.PI * r, t = co / 2;   // bản vẽ tc0110.js 325
  return '<svg width="' + co + '" height="' + co + '" viewBox="0 0 ' + co + ' ' + co + '" aria-hidden="true"><circle cx="' + t + '" cy="' + t + '" r="' + r
    + '" fill="none" stroke="var(--xam)" stroke-width="3"/><circle cx="' + t + '" cy="' + t + '" r="' + r + '" fill="none" stroke="' + mau
    + '" stroke-width="3" stroke-dasharray="' + (cv * pt / 100).toFixed(1) + ' ' + cv.toFixed(1) + '" transform="rotate(-90 ' + t + ' ' + t
    + ')" stroke-linecap="round"/></svg>'; };
function hdChon() {   // {g, m, nac, md, ten nguồn} của mô hình cuộc đang dùng
  const c = D.dsmh && typeof dangChonChat === 'function' ? dangChonChat() : {};
  const nac = c.m ? (c.m.muc || []) : c.g && c.g.nhom === 'goi_claude' ? ['low', 'medium', 'high', 'xhigh', 'max'] : [];
  const ng = c.g && typeof timNguon === 'function' ? timNguon(c.g.nguon_id) : null;
  return {g: c.g, m: c.m, nac, md: c.m ? c.m.muc_macdinh || null : null, ng, tenNg: ng && typeof tenNguon === 'function' ? tenNguon(ng) : ''}; }
function mucHop(x) {   // hộp "Mức suy nghĩ" (TC_muc; TH_mo khi chưa chọn và mô hình không báo mặc định); x.lv = loại việc (T10-13)
  const chon = x.lv ? x.chon : mucDang(), dang = chon && x.nac.includes(chon) ? chon : (x.lv || typeof mucLvTc !== 'function' ? null : mucLvTc(x)) || x.md, i = x.nac.indexOf(dang), n = x.nac.length;
  const at = x.lv ? 'data-lvtruc="' + x.lv + '"' : 'data-muctruc', an = k => (x.lv ? 'data-lv="' + x.lv + '" data-lvnac="' : 'data-mucnac="') + k + '"';
  const vt = j => (n > 1 ? 100 * j / (n - 1) : 0);
  return '<div class="tc-noi muc-noi" role="dialog" aria-label="' + CHU_TC['15'][0] + '"><div class="tc-noi-tieu">' + CHU_TC['15'][0] + '</div>'
    + '<div class="t12 phu">' + esc(CHU_TC['15'][1]) + '</div>'
    + '<div class="muc-truc" role="slider" tabindex="0" ' + at + ' aria-label="' + CHU_TC['15'][0] + '" aria-valuemin="0" aria-valuemax="' + (n - 1)
    + '"' + (i >= 0 ? ' aria-valuenow="' + i + '" aria-valuetext="' + esc(mucTen(dang)) + '"' : ' aria-valuetext="' + esc(CHU_HD.theoHangGiua) + '"') + '>'
    + '<i class="muc-nen"></i>' + (i > 0 ? '<i class="muc-day" style="width:' + vt(i) + '%"></i>' : '')
    + x.nac.map((k, j) => '<button type="button" class="muc-nac' + (j === i ? ' on' : j < i ? ' qua' : '') + '" style="left:' + vt(j) + '%" ' + an(k)
      + ' tabindex="-1" aria-label="' + esc(mucTen(k)) + '"><i></i></button>').join('') + '</div>'
    + '<div class="muc-nhan t12 phu"><span>Nhanh' + NB + 'hơn</span><b>' + (i >= 0 ? esc(mucTen(dang)) + (dang === x.md ? ' <span class="phu">·' + NB
      + CHU_TC['15'][4] + '</span>' : '') : esc(CHU_HD.theoHangGiua)) + '</b><span>Kỹ' + NB + 'hơn</span></div>'
    + '<div class="t12 phu">' + (x.lv ? CHU_MDLV.ap : CHU_TC['15'][5]) + (x.tenNg ? ' ·' + NB + esc(x.tenNg) : '') + '</div>'
    + (!x.lv && typeof nhanhCo === 'function' && nhanhCo(x) ? nhanhHang(x) : '') + '</div>'; }   // T8-06: công tắc Trả lời nhanh (06-3: ẩn khi mô hình không hỗ trợ)
function hmHop(x) {   // hộp "Hạn mức gói" (TC_hanmuc)
  const n = x.ng || {}, d = CHU_TC['16'];
  const dong = (ten, pt, dl) => typeof pt !== 'number' ? '' : '<div class="hm-dong"><span>' + nbsp(ten) + '</span><span class="hm-thanh"><i style="width:'
    + Math.max(0, Math.min(100, pt)) + '%;background:' + mauHm(pt) + '"></i></span><b>' + Math.round(pt) + '%</b></div>'
    + (dl && typeof luc === 'function' ? '<div class="t12 phu hm-moi">' + esc(lienCum(d[4].replace('{giờ}', lucHm(dl)))) + '</div>' : '');
  return '<div class="tc-noi hm-noi" role="dialog" aria-label="' + d[0] + '"><div class="tc-noi-tieu">' + d[0] + (x.tenNg ? ' ·' + NB + esc(x.tenNg) : '') + '</div>'
    + dong(d[2], n.tyle_5gio, n.datlai_5gio_luc) + dong(d[3], n.tyle_tuan, n.datlai_tuan_luc) + '<div class="t12 phu hm-chu">' + esc(d[5]) + '</div></div>'; }
function veHangDuoi() {   // vẽ 02 chip sau nút chọn mô hình (#mh-chat) – gọi từ veNutMh
  const em = $('#muc-chat'), eh = $('#hm-chat'); if (!em || !eh || !em.insertAdjacentHTML) return;
  const x = hdChon(), khoa = !x.nac.length, chon = mucDang();
  const nh = typeof nhanhCo === 'function' && nhanhCo(x) && nhanhDang();   // T8-06 06-5 (TẠM cách A): icon zap 14 trước chữ chip khi bật
  const thuc = !khoa && !chon ? (typeof mucLvTc === 'function' && mucLvTc(x)) || x.md : null;   // CPO TRA-HOI-T1013 (2): chưa chọn → mức loại việc Trò chuyện AI > mặc định
  const ten = !khoa && chon ? mucTen(chon) : thuc ? mucTen(thuc) : CHU_HD.theoHang;
  em.hidden = !x.g;
  em.innerHTML = !x.g ? '' : '<button type="button" class="mh-nut muc-nut' + (HD.mo === 'muc' ? ' mo' : '') + '" data-mucnut aria-label="' + CHU_TC['15'][0] + ': '
    + esc(ten) + (nh ? ' ·' + NB + CHU_G1['1'][0] : '') + '"' + (khoa ? ' aria-disabled="true" aria-describedby="muc-khoa-nhan"' : ' aria-expanded="' + (HD.mo === 'muc') + '"') + '>'
    + (nh ? icoMau(ICON.zap, 'var(--xem)', 14) : '') + esc(ten)
    + icoMau(ICON['chevron-down'], 'var(--phu)', 14) + '</button>'
    + (khoa ? '<span class="tc-nhan-noi" role="tooltip" id="muc-khoa-nhan">' + esc(lienCum(CHU_HD.khoa)) + '</span>' : HD.mo === 'muc' ? mucHop(x) : '');
  const v = vongHm(x.ng); eh.hidden = !v;
  eh.innerHTML = !v ? '' : '<button type="button" class="mh-nut hm-nut' + (HD.mo === 'hm' ? ' mo' : '') + '" data-hmnut aria-expanded="' + (HD.mo === 'hm')
    + '" aria-label="' + esc(CHU_TC['20'][3].replace('{nn}', v.pt)) + '">' + vongSvg(v.pt, v.mau, 22) + '</button>' + (HD.mo === 'hm' ? hmHop(x) : '');
  hdKeo(em); hdKeo(eh); }
function hdKeo(e) {   // hộp nổi tràn mép phải cửa sổ (đo 1024: tràn 30) → kéo sang trái, cách mép 08
  const n = e.querySelector && e.querySelector('.tc-noi'); if (!n || !n.getBoundingClientRect) return;
  const du = n.getBoundingClientRect().right - (innerWidth - 8); if (du > 0) n.style.left = -Math.ceil(du) + 'px';
  // T8-06 L1 (CDO SOAT-T806-GD-KQ): hộp mở lên bị thanh đầu cuộc .tc-dau (dính trên) che tiêu đề (đo 390, cuộc ngắn: đỉnh 14,5 <
  // đáy thanh 109) → đủ chỗ dưới nút thì mở xuống, cách nút 06 (cùng khe mở lên); không đủ thì giữ mở lên. 0 chữ mới
  const r = n.getBoundingClientRect(), nut = e.querySelector('button'), dau = $('#p08 .tc-dau');
  const day = dau && dau.getBoundingClientRect ? dau.getBoundingClientRect()['bottom'] : 0;
  if (nut && r['top'] < day + 8 && nut.getBoundingClientRect()['bottom'] + 6 + r.height <= innerHeight - 8) {
    n.style['bottom'] = 'auto'; n.style['top'] = 'calc(100% + 6px)'; } }
function hdDong() { if (!HD.mo) return; HD.mo = null; veHangDuoi(); }
// <NHANH> 0.11.0 P17 T8-06 PD64 (QĐ453, QĐ457; chữ QĐ568 (1)–(4); bản vẽ TC_muc tc0110.js 434 biến thể c20; CDO 99.Ra_C8C 06-1…06-5;
// HC-P17-8 A): Trả lời nhanh theo cuộc – H07 khóa `nhanh` (A27; cuộc mới: tin đầu mang `nhanh`, mặc định tắt). Công tắc chỉ hiện khi
// mô hình có (`nhanh` của GET /mohinh/danhsach). Tin AI chạy tốc độ thường dù đã bật (`phu.tocdo` = "chuan") → dòng QĐ568 (4).
const CHU_NH = {loiLuu: () => (typeof xh === 'function' ? xh : String)('Chưa lưu được tùy chọn của cuộc này. {Gọi} thử lại.'),   // TẠM P17-22 (A27 lỗi máy chủ; đọc lại lỗi – HC-P17-8)
  giuaCuoc: 'Bật giữa cuộc: lượt đầu tính tín dụng cho cả nội dung đã trò chuyện.'};   // TẠM P17-23 (HC-P17-9; chỉ Claude, cuộc đã có tin)
const nhanhDang = () => !!(D.htId ? D.tcNhanh && D.tcNhanh[D.htId] : D.nhanhMoi);
const nhanhCo = x => !!(x && x.m && x.m.nhanh === true);
const nhanhThem = than => (!than || than.hoithoai_id || !D.nhanhMoi ? than : {...than, nhanh: true});
const nhanhLoi = e => (e && e.status >= 500 ? CHU_NH.loiLuu() : cau(e.message));
function nhanhHang(x) {   // TC_muc c20: viền trên, zap 16 --xem, chữ (1) + dòng phụ (2) Claude / (3) ChatGPT, công tắc
  const cl = !(x.g && x.g.nhom === 'goi_chatgpt'), bat = nhanhDang();
  const giua = cl && D.htId && (D.tin || []).length ? '<br><span class="phu t12">' + esc(CHU_NH.giuaCuoc) + '</span>' : '';
  return '<div class="muc-nhanh">' + icoMau(ICON.zap, 'var(--xem)', 16) + '<span class="f1"><b>' + CHU_G1['1'][0] + '</b><br><span class="phu t12">'
    + esc(CHU_G1[cl ? '2' : '3'][0]) + '</span>' + giua + '</span><button type="button" class="gat-o nut-gat" data-nhanh role="switch" aria-checked="' + bat
    + '" aria-label="' + CHU_G1['1'][0] + '"><input type="checkbox" tabindex="-1"' + (bat ? ' checked' : '') + '><span class="gat"></span></button></div>'; }
async function nhanhChon(v) {   // true = đã nhận (cuộc mới: giữ ở trang tới tin đầu; cuộc đã có: A27 đã ghi H07); lỗi → giữ lựa chọn cũ
  const ht = D.htId; if (!ht) { D.nhanhMoi = !!v; return true; }
  const tc = D.tcNhanh = D.tcNhanh || {}, cu = !!tc[ht]; tc[ht] = !!v;
  try { const kq = await api('/trochuyen/' + encodeURIComponent(ht) + '/tuychon', {nhanh: !!v});
    tc[ht] = kq && kq.tuychon ? kq.tuychon.nhanh === true : !!v; return true; }
  catch (e) { tc[ht] = cu; bao(nhanhLoi(e), 'loi'); return false; } }
const nhanhTin = x => (x && x.phu && x.phu.tocdo === 'chuan'   // 06-4 (TẠM cách A): dòng nhỏ dưới câu trả lời của lượt đó; mở lại cuộc vẫn thấy
  ? '<div class="tn-meta tn-tocdo">' + icoMau(ICON['info'], 'var(--phu)', 13) + '<span>' + cum(CHU_G1['4'][0]) + '</span></div>' : '');
async function nhanhThe() {   // HC-P17-8 A: thẻ hiện lại → đọc lại tùy chọn H07 của cuộc đang mở (GET gioihan=1), vẽ lại chip
  if (typeof document === 'undefined' || document.hidden || !D.htId) return;
  const ht = D.htId;
  try { const d = await api('/trochuyen/' + encodeURIComponent(ht) + '?gioihan=1'); if (D.htId !== ht || !d) return;
    ghimMay(ht, d.tuychon); if (typeof veNutMh === 'function') veNutMh(); else veHangDuoi(); }
  catch (e) { if (e.status && e.status !== 401) bao(CHU_NH.loiLuu(), 'loi'); } }
// </NHANH>
// ---- micro (TC_mic, TC_khongmic)
const MIC_TRAN = 5 * 60 * 1000, MIC_CHO_HET = 1500, MIC_LAI_TOIDA = 200;
const MIC = {R: null, r: null};
const micCo = w => !!(w && (w.SpeechRecognition || w.webkitSpeechRecognition));
function micChu() { return [MIC.goc, ...MIC.chot, MIC.tam].map(s => String(s || '').trim()).filter(Boolean).join(' '); }
function micChay() {   // 01 lượt nghe; trình duyệt tự kết thúc (im lặng, ~01 phút) thì micHet nghe tiếp
  const r = new MIC.R(); r.lang = 'vi-VN'; r.continuous = true; r.interimResults = true;
  r.onresult = ev => { if (MIC.r !== r) return; let tam = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) { const x = ev.results[i]; if (x.isFinal) MIC.chot.push(x[0].transcript); else tam += x[0].transcript; }
    MIC.tam = tam; const o = $('#tc-o'); o.value = micChu(); onCao(o); };
  r.onerror = ev => { if (MIC.r === r) MIC.loi = ev && ev.error; };
  r.onend = () => { if (MIC.r === r) micHet(); };
  MIC.r = r; try { r.start(); return true; } catch (e) { MIC.loi = MIC.loi || 'khac'; return false; } }
function micBat(w) {   // true = đang ghi
  if (MIC.R) return false;
  const R = w && (w.SpeechRecognition || w.webkitSpeechRecognition); if (!R) return false;   // TC_khongmic: không có nút
  Object.assign(MIC, {R, goc: $('#tc-o').value, chot: [], tam: '', loi: null, huy: false, gui: false, dung: false, lai: 0, bd: Date.now()});
  MIC.hen = setTimeout(() => micDung(), MIC_TRAN);   // tự dừng 05 phút – không gửi
  if (!micChay()) { micXong(); return false; }
  veMic(true); return true; }
function micHet() {   // trình duyệt báo hết 01 lượt nghe
  const dung = MIC.dung || MIC.huy || (MIC.loi && !['no-speech', 'aborted'].includes(MIC.loi));
  if (!dung && MIC.lai < MIC_LAI_TOIDA) { MIC.lai++; MIC.tam && MIC.chot.push(MIC.tam); MIC.tam = ''; MIC.loi = null; if (micChay()) return; }
  micXong(); }
function micDung(gui) {   // ■ / 05 phút / Enter (gui = true: dừng xong thì gửi)
  if (!MIC.R) return false; if (gui) MIC.gui = true; if (MIC.dung) return true; MIC.dung = true;
  MIC.henHet = setTimeout(micXong, MIC_CHO_HET);   // trình duyệt không trả onend: tự kết thúc, giữ chữ đã nghe
  try { MIC.r && MIC.r.stop(); } catch (e) { micXong(); } return true; }
function micHuy() { if (!MIC.R) return false; MIC.huy = true; MIC.henHet = setTimeout(micXong, MIC_CHO_HET);
  try { MIC.r && MIC.r.abort(); } catch (e) { micXong(); } return true; }
const micPhim = gui => (MIC.R ? micDung(gui) : false);   // Enter / Gửi khi đang ghi → dừng + gửi (gọi ở dòng 03 của guiTin; micXong gửi sau khi dừng xong)
function micXong() {
  if (!MIC.R) return; const {loi, huy, gui, r} = MIC, co = MIC.chot.some(s => String(s).trim()) || String(MIC.tam || '').trim();
  clearTimeout(MIC.hen); clearTimeout(MIC.henHet); if (r) { r.onresult = r.onerror = r.onend = null; }
  const o = $('#tc-o'); o.value = huy ? MIC.goc : micChu(); MIC.R = MIC.r = null; veMic(false); onCao(o);
  if (huy) return;
  if (loi === 'not-allowed' || loi === 'service-not-allowed') bao(CHU_HD.micChan, 'loi');
  else if (loi && loi !== 'no-speech' && loi !== 'aborted') bao(CHU_HD.micLoi, 'loi');
  else if (!co) bao(CHU_HD.micRong, 'loi');
  if (gui) guiTin(); }
function veMic(dang) {
  const n = $('#p08 .tc-nhap'); if (n && n.classList) n.classList.toggle('ghi', !!dang);
  const g = $('#mic-ghi'); if (g) g.hidden = !dang;
  clearInterval(MIC.dem); const ve1 = () => { const gi = $('#mic-gio'), s = Math.floor((Date.now() - (MIC.bd || Date.now())) / 1000);
    if (gi) gi.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  if (dang) { ve1(); MIC.dem = setInterval(ve1, 1000); }
  if (!dang && typeof document !== 'undefined') { const o = document.getElementById('tc-o'); if (o) o.focus(); } }
const MIC_SVG = {mic: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--phu)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19v3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><rect x="9" y="2" width="6" height="13" rx="3"/></svg>',
  x: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--phu)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',
  vuong: '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><rect x="1" y="1" width="12" height="12" rx="2.5" fill="var(--xanh-chu)"/></svg>'};   // Lucide mic, x (ISC) + ô vuông nút Dừng (bản vẽ tc0110.js 400)
const MIC_SONG = [6, 12, 18, 10, 22, 14, 8, 16, 20, 12, 6, 10, 18, 14, 8, 12, 20, 16, 10, 6];   // bản vẽ TC_mic tc0110.js 406
function micKhung() {   // dải ghi âm thay hàng ô nhập (bản vẽ TC_mic): dòng báo 17[1] + Hủy · Đang nghe… · sóng · giờ · ■
  return '<div class="mic-bao t12 phu">' + icoMau(ICON['info'], 'var(--phu)', 14) + '<span>' + esc(CHU_TC['17'][1]) + '</span></div>'
    + '<div class="mic-hang"><button type="button" class="mic-tron" data-michuy aria-label="' + CHU_P14B.huy + '">' + MIC_SVG.x + '</button>'
    + '<div class="mic-dang"><span>' + esc(CHU_TC['17'][0]) + '</span><div class="mic-song" aria-hidden="true">' + MIC_SONG.map(h => '<i style="height:' + h + 'px"></i>').join('')
    + '</div><span class="t13 phu" id="mic-gio">0:00</span></div><button type="button" class="mic-tron" data-micdung aria-label="' + CHU_HD.dungGhi + '">' + MIC_SVG.vuong + '</button></div>'; }
function hdGan() {   // gắn 01 lần: nút micro, chip, phím
  if (hdGan.xong || typeof document === 'undefined' || !document.addEventListener) return; hdGan.xong = true;
  const b = document.querySelector('[data-mic]'), g = document.getElementById('mic-ghi');
  if (b) { b.innerHTML = MIC_SVG.mic; b.setAttribute('aria-label', CHU_TC['20'][1]); b.classList.toggle('khong-mic', !micCo(window)); }   // TC_khongmic: không có nút
  if (g) g.innerHTML = micKhung();
  const gui = document.querySelector('[data-tc-gui]'); if (gui) gui.setAttribute('aria-label', CHU_TC['20'][2]);   // 0.11.0 P18 T9-05 T905-7 (WCAG 4.1.2)
  const mh = document.getElementById('mh-chat');   // 02 chip đứng sau nút mô hình (khung index.html giữ nguyên – bài Y31)
  if (mh && !document.getElementById('muc-chat')) mh.insertAdjacentHTML('afterend', '<div class="mh-chon" id="muc-chat" hidden></div><div class="mh-chon" id="hm-chat" hidden></div>');
  document.addEventListener('click', ev => {
    const t = ev.target.closest ? ev.target.closest('[data-mic],[data-michuy],[data-micdung],[data-mucnut],[data-mucnac],[data-hmnut],[data-nhanh]') : null;
    if (!t) { if (HD.mo && !(ev.target.closest && ev.target.closest('.tc-noi'))) hdDong(); return; }
    if (t.hasAttribute('data-nhanh')) { const p = nhanhChon(t.getAttribute('aria-checked') !== 'true'); veHangDuoi();   // T8-06: hiện ngay, lỗi thì trả lại
      p.then(() => { veHangDuoi(); const n = document.querySelector('[data-nhanh]'); if (n) n.focus(); }); return; }
    if (t.hasAttribute('data-mic')) { micBat(window); return; }
    if (t.hasAttribute('data-michuy')) { micHuy(); return; }
    if (t.hasAttribute('data-micdung')) { micDung(); return; }
    if (t.hasAttribute('data-mucnut')) { if (t.getAttribute('aria-disabled') === 'true') return; HD.mo = HD.mo === 'muc' ? null : 'muc'; veHangDuoi(); return; }
    if (t.hasAttribute('data-hmnut')) { HD.mo = HD.mo === 'hm' ? null : 'hm'; veHangDuoi();
      if (HD.mo === 'hm') api('/mohinh').then(md => { D.md = md; veHangDuoi(); }).catch(() => {}); return; }   // số hạn mức mới nhất
    if (t.hasAttribute('data-mucnac')) mucChon(t.dataset.mucnac).then(() => { veHangDuoi(); const s = document.querySelector('[data-muctruc]'); if (s) s.focus(); }); });
  document.addEventListener('visibilitychange', nhanhThe);   // HC-P17-8 A
  document.addEventListener('keydown', ev => {
    if (MIC.R && ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing && ev.target && ev.target.id !== 'tc-o') { ev.preventDefault(); micPhim(true); return; }
    if (ev.key === 'Escape' && HD.mo) { hdDong(); return; }
    const s = ev.target && ev.target.closest ? ev.target.closest('[data-muctruc]') : null; if (!s) return;
    const x = hdChon(), i = Math.max(0, x.nac.indexOf(mucDang() || (typeof mucLvTc === 'function' && mucLvTc(x)) || x.md)), n = x.nac.length;
    const j = {ArrowLeft: i - 1, ArrowDown: i - 1, ArrowRight: i + 1, ArrowUp: i + 1, Home: 0, End: n - 1}[ev.key];
    if (j === undefined || !n) return; ev.preventDefault();
    const k = x.nac[Math.max(0, Math.min(n - 1, j))]; mucChon(k).then(() => { veHangDuoi(); const t = document.querySelector('[data-muctruc]'); if (t) t.focus(); }); }); }
if (typeof document !== 'undefined') hdGan();
// </HANGDUOI>
// <MUCLV> 0.11.1 T10-13 – mức suy nghĩ theo loại việc (T08; QĐ435, QĐ441, QĐ546 (5); QĐ777 cột "Mức suy nghĩ" màn Mô hình AI –
// bản vẽ CDO 125.Ve_Dot3 VD3_02 bố cục A; CDA phiếu 23 mục 133.3 D1–D6; CPO TRA-HOI-T1013 (1) B, (2)). Dùng lại chip + hộp
// "Mức suy nghĩ" của ô nhập (mucHop): chân hộp đổi chữ, bỏ "Trả lời nhanh" (của cuộc trò chuyện). Dòng chưa đặt hiện mức mặc
// định của mô hình; nguồn không có thang và dòng việc nền chạy Codex (lệnh exec không nhận mức – QĐ374) → chip mờ "Theo hãng".
// Lưu: POST /api/mohinh/mucsuynghi {loai_viec, muc} → {muc} (P01 `mucsuynghi_loaiviec`).
const CHU_MDLV = {ap: 'Áp cho loại việc này'};   // TẠM T08-1 (QĐ777; CDO 125.Ve_Dot3 cột A)
const CHU_MDLV_KHOA = 'Chỉ tài khoản Chủ đổi mức suy nghĩ';   // TẠM (QĐ648) – QĐ789 chỉ Chủ đổi; mẫu CHU_LVANH.khoa (HC-C10-12 A); máy chủ 403 chi_chu
const mdlvChiXem = () => typeof laChuTk === 'function' && !laChuTk();   // QĐ789: không phải Chủ → cột chỉ đọc
const MDLV = {mo: null};   // loại việc đang mở hộp
const MUC_CL = ['low', 'medium', 'high', 'xhigh', 'max'];   // QĐ441: thang Claude 05 nấc
function mdlvMh(k) {   // {g, m, nac, md, tenNg} của mô hình sẽ chạy loại việc k (thứ tự như máy chủ `macdinh_khoa`)
  const x = mdLoai(k) || (k !== 'trochuyen' && k !== 'viecnen_chung' ? mdLoai('viecnen_chung') : null) || {g: nhomChinh(), m: null};
  const g = x.g, m = x.m, codexNen = k !== 'trochuyen' && !!g && g.nhom === 'goi_chatgpt';   // CPO TRA-HOI-T1013 (1) B
  const nac = !g || codexNen ? [] : m ? (m.muc || []) : g.nhom === 'goi_claude' ? MUC_CL : [];
  const ng = g && typeof timNguon === 'function' ? timNguon(g.nguon_id) : null;
  return {g, m, nac, md: m ? m.muc_macdinh || null : null, tenNg: ng && typeof tenNguon === 'function' ? tenNguon(ng) : ''}; }
// CPO TRA-HOI-T1013 (2): chip ô nhập hiện mức THỰC DÙNG – mức cuộc (H07) > mức loại việc Trò chuyện AI > mặc định của mô hình (CDA D4)
const mucLvTc = x => { const l = (D.mucLv || {}).trochuyen; return l && x.nac.includes(l) ? l : null; };
function mdlvO(k) {   // ô "Mức suy nghĩ" của 01 dòng
  const x = mdlvMh(k), khoa = !x.nac.length, ro = !khoa && mdlvChiXem(), dat = (D.mucLv || {})[k] || null, dang = dat && x.nac.includes(dat) ? dat : x.md;
  const ten = khoa ? CHU_HD.theoHang : mucTen(dang), mo = !khoa && !ro && MDLV.mo === k;
  return '<span data-l="' + CHU_TC['15'][0] + '"><span class="mdlv-o"><button type="button" class="mh-nut muc-nut' + (mo ? ' mo' : '') + '" data-lvmuc="' + k + '"'
    + (khoa || ro ? ' aria-disabled="true" title="' + esc(khoa ? CHU_HD.khoa : CHU_MDLV_KHOA) + '"' : ' aria-expanded="' + mo + '"') + ' aria-label="' + CHU_TC['15'][0] + ': ' + esc(ten) + '">'
    + esc(ten) + icoMau(ICON['chevron-down'], 'var(--phu)', 14) + '</button>' + (mo ? mucHop({...x, lv: k, chon: dat}) : '') + '</span></span>'; }
function mdlvSau() {   // điện thoại / bảng hẹp thành thẻ (SUA-T1013, khổ 900 / 768): hộp rộng theo thẻ dòng (CSS trái / phải 16), mở ngay dưới chip (bản vẽ A)
  if (typeof document === 'undefined' || !document.querySelector) return;
  const n = document.querySelector('#ds-mohinh .muc-noi'), app = document.querySelector('#app');
  const td = document.querySelector('#ds-mohinh .hang.tieu-de');
  const the = !!app && (app.classList.contains('mb') || (!!td && typeof getComputedStyle === 'function' && getComputedStyle(td).display === 'none'));
  if (!n || !the) return;
  const hg = n.closest('.hang'), c = n.parentElement.querySelector('.muc-nut'); if (!hg || !c || !c.getBoundingClientRect) return;
  n.style['top'] = Math.round(c.getBoundingClientRect().bottom - hg.getBoundingClientRect().top + 6) + 'px'; }
function mdlvVe() { if (D.md && $('#ds-mohinh')) veMoHinh(); if (typeof veHangDuoi === 'function') veHangDuoi(); }
async function mdlvChon(k, m) {   // hiện ngay, máy chủ trả bảng mới; lỗi thì trả lại
  if (mdlvChiXem()) return;   // QĐ789: chỉ Chủ đổi (máy chủ vẫn chặn 403)
  const cu = D.mucLv || {}; D.mucLv = {...cu, [k]: m}; mdlvVe();
  try { const kq = await api('/mohinh/mucsuynghi', {loai_viec: k, muc: m}); if (kq && kq.muc) D.mucLv = kq.muc; }
  catch (e) { D.mucLv = cu; bao(cau(e.message), 'loi'); }
  mdlvVe(); const s = document.querySelector('[data-lvtruc]'); if (s) s.focus(); }
async function mdlvNap() { try { const kq = await api('/mohinh/mucsuynghi'); D.mucLv = kq && kq.muc ? kq.muc : {}; } catch (e) { /* giữ bảng cũ */ } }
function mdlvGan() {
  document.addEventListener('click', ev => {
    const t = ev.target.closest ? ev.target.closest('[data-lvmuc],[data-lvnac]') : null;
    if (!t) { if (MDLV.mo && !(ev.target.closest && ev.target.closest('.mdlv-o .muc-noi'))) { MDLV.mo = null; mdlvVe(); } return; }
    if (t.hasAttribute('data-lvnac')) { mdlvChon(t.dataset.lv, t.dataset.lvnac); return; }
    if (t.getAttribute('aria-disabled') === 'true') return;
    MDLV.mo = MDLV.mo === t.dataset.lvmuc ? null : t.dataset.lvmuc; mdlvVe();
    if (MDLV.mo) { const n = document.querySelector('#ds-mohinh .muc-noi'); if (n && n.scrollIntoView) n.scrollIntoView({block: 'nearest'}); } });
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && MDLV.mo) { MDLV.mo = null; mdlvVe(); return; }
    const s = ev.target && ev.target.closest ? ev.target.closest('[data-lvtruc]') : null; if (!s) return;
    const k = s.dataset.lvtruc, x = mdlvMh(k), n = x.nac.length, dat = (D.mucLv || {})[k];
    const i = Math.max(0, x.nac.indexOf(dat && x.nac.includes(dat) ? dat : x.md));
    const j = {ArrowLeft: i - 1, ArrowDown: i - 1, ArrowRight: i + 1, ArrowUp: i + 1, Home: 0, End: n - 1}[ev.key];
    if (j === undefined || !n) return; ev.preventDefault(); mdlvChon(k, x.nac[Math.max(0, Math.min(n - 1, j))]); }); }
if (typeof document !== 'undefined') mdlvGan();
// </MUCLV>
// <GOIGIONG> 0.11.1 T10-12a – gọi giọng ChatGPT Live phía trình duyệt (QĐ446, QĐ691 bản vẽ TC_goi_*, QĐ568 (5) câu báo trước khi gọi;
// QĐ186 + QĐ189 dòng nguồn tin AI). Trình duyệt dựng RTCPeerConnection (track mic + kênh dữ liệu "oai-events" – offer thiếu kênh này
// bị từ chối), gửi offer qua POST /api/giong/goi, nhận answer rồi nói chuyện thẳng với OpenAI; lời 02 bên máy chủ ghi H08 và đẩy về
// qua luồng /api/giong/goi/{cuoc_id}/sukien → tin trò chuyện thường (0 dấu "từ cuộc gọi"; tin AI "ChatGPT · Codex · Mặc định" vì
// app-server không báo mô hình giọng, IGM360 không gửi mô hình). "AI đang nói" đo mức âm track nhận về (ngưỡng 0,01, giữ 400 ms).
// Tiếng phát qua thẻ audio tạo bằng createElement (0 tệp âm, 0 đường dẫn tạm – giữ CSP). Đường Cơ bản, Cài đặt › Giọng nói: phần T10-12b
// cuối khối.
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):
// dashboard/voice-live.js startWebRTC, attachRemote, waitIce, setMuted – viết lại.
const CHU_GOI = {nut: 'Gọi bằng giọng',   // bao TẠM (QĐ787: gửi các tin gần nhất khi bắt đầu gọi + báo rõ; thay câu QĐ568 (5))
  bao: 'Tiếng nói và các tin gần nhất của cuộc trò chuyện được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi, kể cả khi cuộc trò chuyện đang dùng AI hãng khác; phần mềm không lưu tiếng.',
  goi: 'Gọi', live: 'ChatGPT Live', ketnoi: 'Đang kết nối', nghe: 'Đang nghe', noi: 'AI đang nói', tat: 'Mic đang tắt', nolai: 'Đang nối lại',
  tatMic: 'Tắt mic', batMic: 'Bật mic', cup: 'Cúp máy'};   // QĐ691 T1–T4 – đã duyệt
const goiSvg = p => '<svg style="flex:none;vertical-align:middle;color:var(--chu)" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24"'
  + ' fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>';
const GOI_SVG = {   // Lucide (ISC) – nét theo bản vẽ tc0110.js EX2 (QĐ691)
  'mic': goiSvg('<path d="M12 19v3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><rect x="9" y="2" width="6" height="13" rx="3"/>'),
  'mic-off': goiSvg('<line x1="2" x2="22" y1="2" y2="22"/><path d="M18.89 13.23A7.12 7.12 0 0 0 19 12v-2"/><path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/><path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><line x1="12" x2="12" y1="19" y2="22"/>'),
  'phone-off': goiSvg('<path d="M10.1 13.9a14 14 0 0 0 3.732 2.668 1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2 18 18 0 0 1-12.728-5.272"/><path d="M22 2 2 22"/><path d="M4.76 13.582A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 .244.473"/>')};
const GOI_ICE = 3000, GOI_TO = 0.01, GOI_GIU = 400;
const GOI = {tt: null, c: null, dem: null};   // tt: trạng thái máy chủ (T10-11a); c: cuộc đang gọi (01 cuộc / trang)
const goiCo = w => !!(w && w.RTCPeerConnection && w.navigator && w.navigator.mediaDevices && w.navigator.mediaDevices.getUserMedia);
async function goiNapTT() { try { GOI.tt = await api('/giong/goi/trangthai'); } catch (e) { GOI.tt = null; } goiVeNut(); return GOI.tt; }
function goiVeNut() {   // nút tròn ngay sau nút micro (bản vẽ tc0110.js 110–112); đang gọi thì ẩn (thanh gọi thay)
  if (typeof document === 'undefined') return; const mic = document.querySelector('[data-mic]'); if (!mic) return;
  let b = document.querySelector('[data-goi]');
  if (!b) { mic.insertAdjacentHTML('afterend', '<button type="button" class="mic-tron nut-goi" data-goi hidden></button>'); b = document.querySelector('[data-goi]');
    b.innerHTML = icoMau(ICON['audio-lines'], 'var(--phu)', 18); b.setAttribute('aria-label', CHU_GOI.nut); b.title = CHU_GOI.nut; }
  b.hidden = !!GOI.c || !goiDuoc(); }   // Live không dùng được nhưng có nhận dạng giọng → vẫn hiện (đường Cơ bản, QĐ776)
function goiBam() {   // Live: câu báo (QĐ787, bản vẽ TC_goi_bao) chỉ cho người chưa có dòng F04 bắt đầu cuộc gọi (QĐ703 (a); máy chủ trả khóa
  if (GOI.c) return;  // `bao`, CPO TRA-HOI-T1012b-BAO A) – bấm Gọi mới xin micro; đã gọi rồi thì vào thẳng; Live không dùng được → Cơ bản
  if (goiLive() && GOI.tt && GOI.tt.bao === false) goiBatDau();
  else if (goiLive()) xacnhan(CHU_GOI.nut, esc(CHU_GOI.bao), CHU_GOI.goi, () => goiBatDau(), 'audio-lines');
  else goiCoBan(!(GOI.tt && GOI.tt.ly_do === 'chu_tat')); }   // Chủ đã chọn Cơ bản: vào thẳng, không câu báo (CPO TRA-HOI-T1012b (1) A)
const goiGio = c => { const s = Math.max(0, Math.floor((Date.now() - c.bd) / 1000)); return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0'); };
function goiChoIce(pc, ms) { return new Promise(res => { if (pc.iceGatheringState === 'complete') return res();
  const h = setTimeout(res, ms); pc.onicegatheringstatechange = () => { if (pc.iceGatheringState === 'complete') { clearTimeout(h); res(); } }; }); }
async function goiBatDau() {
  if (GOI.c || !goiCo(window)) return;
  const c = GOI.c = {id: null, ht: D.htId || null, pc: null, mic: null, es: null, ac: null, the: null, st: 'ketnoi', tat: false, noi: false, to: 0, bd: Date.now(), nhap: {nguoi: '', ai: ''}};
  const AC = window.AudioContext || window.webkitAudioContext;   // mở trong cú bấm Gọi (điện thoại chỉ cho phát tiếng khi do bấm)
  try { c.ac = AC ? new AC() : null; if (c.ac) c.ac.resume().catch(() => {}); } catch (e) { c.ac = null; }
  c.the = document.createElement('audio'); c.the.autoplay = true; c.the.setAttribute('playsinline', '');
  goiVe();
  try { c.mic = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1}}); }
  catch (e) { goiDon(c, true); bao(CHU_HD.micChan, 'loi'); return; }   // QĐ569: "Trình duyệt chưa cho dùng micro"
  if (GOI.c !== c) { c.mic.getTracks().forEach(t => t.stop()); return; }
  try {
    const pc = c.pc = new RTCPeerConnection();
    const tr = pc.addTransceiver('audio', {direction: 'sendrecv'}); await tr.sender.replaceTrack(c.mic.getAudioTracks()[0]);
    pc.createDataChannel('oai-events');
    pc.ontrack = e => goiNhan(c, e.streams && e.streams[0] ? e.streams[0] : new MediaStream([e.track]));
    pc.onconnectionstatechange = () => goiNoi(c);
    await pc.setLocalDescription(await pc.createOffer()); await goiChoIce(pc, GOI_ICE);
    if (GOI.c !== c) return;
    const kq = await api('/giong/goi', {sdp: pc.localDescription.sdp, hoithoai_id: c.ht}); c.id = kq.cuoc_id;
    if (GOI.tt) GOI.tt.bao = false;   // máy chủ đã ghi dòng F04 bắt đầu cuộc gọi → lần sau vào thẳng (QĐ703 (a))
    if (GOI.c !== c) { goiGac(kq.cuoc_id); return; }   // đã cúp trong lúc bắt tay
    await pc.setRemoteDescription({type: 'answer', sdp: kq.sdp});
    goiNghe(c);
  } catch (e) { if (GOI.c !== c) return; goiDon(c, false, true);
    if (e && e.matKetNoi) { bao(e.message, 'loi'); return; }
    goiCoBan(true); goiNapTT(); } }   // QĐ776: Live không mở được → tự chuyển Cơ bản, 01 câu báo T5, không hộp hỏi
function goiNhan(c, st) {   // tiếng AI: thẻ audio phát, bộ đo mức âm báo "AI đang nói"
  if (GOI.c !== c) return;
  try { c.the.srcObject = st; const p = c.the.play(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* trình duyệt chặn phát: vẫn còn chữ */ }
  if (!c.ac) return;
  try { const an = c.ac.createAnalyser(); an.fftSize = 512; c.ac.createMediaStreamSource(st).connect(an); const buf = new Float32Array(an.fftSize);
    clearInterval(c.do); c.do = setInterval(() => { if (GOI.c !== c) return; an.getFloatTimeDomainData(buf); let t = 0; for (const v of buf) t += v * v;
      const bay = Date.now(), to = Math.sqrt(t / buf.length) > GOI_TO; if (to) c.to = bay;
      const noi = to || (c.noi && bay - c.to <= GOI_GIU); if (noi !== c.noi) { c.noi = noi; goiVe(); } }, 50); } catch (e) { /* không đo được: giữ Đang nghe */ } }
function goiNoi(c) {   // trạng thái đường nối: nối xong → Đang nghe; rớt → Đang nối lại; hỏng hẳn → cúp
  if (GOI.c !== c || !c.pc) return; const s = c.pc.connectionState;
  if (s === 'connected') { c.thong = true; c.st = 'nghe'; } else if (s === 'disconnected') c.st = 'nolai';
  else if (s === 'failed') { const lui = !c.thong; goiDon(c, false, lui); if (lui) goiCoBan(true); return; }   // chưa thông lần nào → lùi Cơ bản (QĐ776)
  goiVe(); }
function goiNghe(c) {   // luồng sự kiện của cuộc (khuôn lượt trò chuyện)
  const es = c.es = new EventSource('/api/giong/goi/' + encodeURIComponent(c.id) + '/sukien');
  es.onmessage = m => { if (GOI.c !== c) return; let e; try { e = JSON.parse(m.data); } catch (_) { return; }
    if (e.loai === 'chu') goiChu(c, e); else if (e.loai === 'hoithoai') goiHt(c, e.hoithoai_id); else if (e.loai === 'ket_thuc') goiDon(c, true); };
  es.onerror = () => { if (es.readyState === 2 && GOI.c === c) goiDon(c, false); }; }
const goiXem = c => D.htId === c.ht || (!c.ht && !D.htId);   // người dùng đang xem đúng cuộc của cuộc gọi
function goiChu(c, e) {
  const vai = e.vai === 'nguoi' ? 'nguoi' : 'ai';
  if (!e.xong) { c.nhap[vai] = String(e.chu || ''); goiVeNhap(c); return; }
  c.nhap[vai] = '';
  if (e.tin_id && c.ht && D.htId === c.ht) {
    const x = {id: e.tin_id, vai, noidung: String(e.chu || ''), luc: e.luc || null, trangthai: 'xong', phu: null};
    if (vai === 'ai') Object.assign(x, {phu: e.nguon_id ? {nguon_id: e.nguon_id} : null, nguon_id: e.nguon_id || null, mohinh: e.mohinh || null,
      mohinh_bao: e.mohinh_bao || null, camxuc: null, ghim: false});   // QĐ186: không báo, không gửi → "Mặc định"
    veTin([...(D.tin || []), x], typeof CU === 'object' && !CU.theo); }
  goiVeNhap(c); }
function goiHt(c, id) {   // câu nói đầu của cuộc gọi ở cuộc mới: máy chủ vừa tạo cuộc
  const xem = goiXem(c); c.ht = id; if (!xem) return; D.htId = id;
  api('/trochuyen/' + encodeURIComponent(id) + '?gioihan=1').then(d => { if (D.htId === id && d) $('#tc-tieude').textContent = d.tieude; }).catch(() => {});
  if (typeof napDsHt === 'function') napDsHt().catch(() => {}); }
function goiVeNhap(c) {   // chữ đang nói (chưa chốt): người chữ nhạt (bản vẽ tc0110.js 121), AI chữ thường
  let n = document.getElementById('goi-nhap');
  if (!n) { const h = document.getElementById('hc-ds') || document.getElementById('ds-tin'); if (!h) return; h.insertAdjacentHTML('afterend', '<div id="goi-nhap"></div>'); n = document.getElementById('goi-nhap'); }
  const ng = c && GOI.c === c && goiXem(c) ? c.nhap.nguoi : '', ai = c && GOI.c === c && goiXem(c) ? c.nhap['ai'] : '';   // không viết .ai liền tên (máy quét tên miền)
  n.innerHTML = (ng ? '<div class="tn toi"><div class="tn-noi nhap">' + esc(ng) + '</div></div>' : '') + (ai ? '<div class="tn ai"><div class="tn-noi"><p>' + esc(ai) + '</p></div></div>' : '');
  if ((ng || ai) && S.tc === 'rong') { S.tc = 'co'; ve(); }
  if ((ng || ai) && typeof cuonDay === 'function') cuonDay(false); }
function goiVe() {   // thanh gọi trên ô nhập (bản vẽ TC_goi_*): chấm · ChatGPT Live · trạng thái · giờ · Tắt mic · Cúp máy; cập nhật tại chỗ (giữ nút đang chọn)
  if (typeof document === 'undefined') return; const c = GOI.c, n = document.querySelector('#p08 .tc-nhap'); let b = document.getElementById('goi-thanh');
  if (!c) { if (b) b.remove(); clearInterval(GOI.dem); GOI.dem = null; goiVeNut(); return; }
  if (!b && n) { n.insertAdjacentHTML('beforebegin', '<div class="goi-thanh" id="goi-thanh"><i class="goi-dot" aria-hidden="true"></i><b class="may">'
    + (c.coban ? CHU_GOI_CB.may : CHU_GOI.live) + '</b><span class="tt" role="status"></span><span class="gio"></span><button type="button" class="goi-nut" data-goimic></button><button type="button" class="goi-nut cup" data-goicup aria-label="'
    + CHU_GOI.cup + '" title="' + CHU_GOI.cup + '">' + icoMau(GOI_SVG['phone-off'], 'var(--canh)', 16) + '<span class="nhan">' + CHU_GOI.cup + '</span></button></div>'); b = document.getElementById('goi-thanh'); }
  if (!b) return;
  const may = b.querySelector('.may'), ten = c.coban ? CHU_GOI_CB.may : CHU_GOI.live; if (may && may.textContent !== ten) may.textContent = ten;
  const st = c.st === 'nolai' || c.st === 'ketnoi' ? c.st : c.tat ? 'tat' : c.st === 'lam' ? 'lam' : (c.noi || c.st === 'noi') ? 'noi' : 'nghe';
  b.dataset.st = st === 'nolai' ? 'ketnoi' : st; b.classList.toggle('dt', !!document.querySelector('#app.mb'));
  const chu = st === 'lam' ? (c.viec ? CHU_GOI_CB.lam.replace('{việc}', c.viec) : CHU_GOI_CB.lamViec) : CHU_GOI[st];
  const tt = b.querySelector('.tt'); if (tt.textContent !== chu) tt.textContent = chu;
  b.querySelector('.gio').textContent = goiGio(c);
  const m = b.querySelector('[data-goimic]'), nhan = c.tat ? CHU_GOI.batMic : CHU_GOI.tatMic;
  if (m.getAttribute('aria-label') !== nhan) { m.setAttribute('aria-pressed', String(c.tat)); m.setAttribute('aria-label', nhan); m.title = nhan;   // QĐ788: thanh hẹp chỉ còn icon
    m.innerHTML = icoMau(GOI_SVG[c.tat ? 'mic' : 'mic-off'], 'var(--chu)', 16) + '<span class="nhan">' + nhan + '</span>'; }
  if (!GOI.dem) GOI.dem = setInterval(() => { const g = document.querySelector('#goi-thanh .gio'); if (g && GOI.c) g.textContent = goiGio(GOI.c); }, 1000);
  goiVeNut(); }
function goiMic() { const c = GOI.c; if (!c) return; c.tat = !c.tat;   // tắt mic: track còn (bật lại ngay), không gửi tiếng
  try { if (c.mic) c.mic.getAudioTracks().forEach(t => { t.enabled = !c.tat; }); } catch (e) { /* bỏ qua */ }
  if (c.coban) { if (c.tat && c.r) { const r = c.r; c.r = null; try { r.abort(); } catch (e) { /* bỏ qua */ } c.nhap.nguoi = ''; goiVeNhap(c); }
    else if (!c.tat) goiCbNghe(c); }   // Cơ bản: tắt mic = thôi nghe; bật lại = nghe tiếp (đang chờ AI thì chờ xong)
  goiVe(); }
function goiGac(id, giu) { const u = '/api/giong/goi/' + encodeURIComponent(id) + '/ketthuc';
  return fetch(u, {method: 'POST', credentials: 'same-origin', keepalive: !!giu, headers: {'Content-Type': 'application/json', 'X-IGM360': '1'}, body: '{}'}).catch(() => {}); }
function goiCup() { const c = GOI.c; if (c) goiDon(c, false); }
function goiDon(c, daKet, lui) {   // kết thúc phía trang: nhả micro, đóng đường nối, luồng sự kiện; máy chủ chưa kết thúc thì báo gác máy
  if (!c || GOI.c !== c) return; GOI.c = null;
  if (c.coban) { const r = c.r; c.r = null; try { if (r) r.abort(); } catch (e) { /* bỏ qua */ }
    if (GD.tin !== null) gdDung();   // đang đọc câu trả lời: dừng đọc
    goiVeNhap(null); goiVe(); return; }   // tin đã là lượt thường: không vẽ lại cuộc
  if (c.id && !daKet) goiGac(c.id);
  try { if (c.es) c.es.close(); } catch (e) { /* bỏ qua */ }
  clearInterval(c.do);
  try { if (c.pc) { c.pc.ontrack = c.pc.onconnectionstatechange = null; c.pc.close(); } } catch (e) { /* bỏ qua */ }
  try { if (c.mic) c.mic.getTracks().forEach(t => t.stop()); } catch (e) { /* bỏ qua */ }
  try { if (c.the) { c.the.pause(); c.the.srcObject = null; } } catch (e) { /* bỏ qua */ }
  try { if (c.ac) c.ac.close().catch(() => {}); } catch (e) { /* bỏ qua */ }
  goiVeNhap(null); goiVe();
  if (!lui && c.ht && D.htId === c.ht && typeof moHt === 'function') moHt(c.ht).catch(() => {}); }   // vẽ lại cuộc bằng tin đã lưu
// T10-12b – đường Cơ bản + Cài đặt › Giọng nói (QĐ447, QĐ691 T2, T3, T5; QĐ693 (2); QĐ694 (1) G03, G05–G08; QĐ775; QĐ776; QĐ782;
// QĐ787; CPO TRA-HOI-T1012b (1) A, (3) A + SUA-TRA-T1012b-3, TRA-KQ-GIONG-T1012b). Live không dùng được (trạng thái máy chủ, bắt tay
// lỗi, đường nối hỏng trước khi thông) → cuộc gọi tự chuyển đường Cơ bản, 01 câu báo T5 (QĐ776, không hộp hỏi); Chủ đã chọn Cơ bản
// (ly_do chu_tat) → vào thẳng, không câu báo. Cơ bản: nhận dạng giọng của trình duyệt (01 câu) → lượt trò chuyện thường (guiTin) →
// đọc câu trả lời bằng giọng đọc (gdDoc, T10-10) → nghe tiếp; không nghe trong lúc AI làm / đọc (không tự nghe lại tiếng của loa).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):
// dashboard/app.js chuyenSangCoBan, doiDuongGoi (lùi Cơ bản, câu báo 01 lần); dashboard/voice-catalog.js GIOI, tenDep (giới tính giọng
// gọi, tên viết hoa chữ đầu) – viết lại.
const CHU_GOI_CB = {may: 'Cơ bản', lam: 'Đang làm: {việc}', bao: 'ChatGPT Live chưa mở được, cuộc gọi chuyển sang đường Cơ bản.',
  lamViec: 'Đang làm việc'};   // lamViec TẠM (CPO SUA-TRA-T1012b-3; mẫu call.working_plain) – còn lại đã duyệt QĐ691 T2, T3, T5
const goiNb = s => s.replace(/ /g, ' ');   // cụm không ngắt dòng (bản vẽ 141)
const GOI_LYDO_DAU = 'Đang dùng ' + goiNb('đường Cơ bản') + '. ';
const GOI_LYDO = {   // TẠM L1–L5 (cột A CDO, bản vẽ 141.Ve_T1012_Lydo gn_t1012.js LYDO) – dòng phụ dưới "Giọng khi gọi" khi Live chưa dùng được
  chua_dang_nhap: GOI_LYDO_DAU + 'Muốn dùng ' + goiNb('ChatGPT Live') + ': nối ' + goiNb('ChatGPT · Codex') + ' ở ' + goiNb('màn Mô hình AI') + '.',
  codex_cu: GOI_LYDO_DAU + 'Muốn dùng ' + goiNb('ChatGPT Live') + ': bấm ' + goiNb('Nâng công cụ AI') + ' ở ' + goiNb('màn Cập nhật') + '.',
  het_luot: GOI_LYDO_DAU + goiNb('Gói ChatGPT') + ' đang hết ' + goiNb('hạn mức') + '; ' + goiNb('ChatGPT Live') + ' dùng lại khi gói mở lại.',
  chu_tat: GOI_LYDO_DAU + goiNb('Chủ đã tắt') + ' ' + goiNb('ChatGPT Live') + ' cho ' + goiNb('AI dùng chung') + '.',
  nguon_khong_ho_tro: GOI_LYDO_DAU + goiNb('Nguồn AI') + ' của bạn chưa có ' + goiNb('ChatGPT Live') + '.'};
const CHU_GOI_CD = {coban: 'Nói vào micro, AI trả lời bằng giọng đọc ở trên.', cach: 'Cách gọi', giong: 'Giọng khi gọi', macdinh: 'Mặc định',
  gioi: {f: 'Nữ', m: 'Nam'}, micro: 'Micro', microPt: 'Tiếng nói được gửi tới dịch vụ nhận dạng giọng nói của trình duyệt (máy chủ của hãng) để chuyển thành chữ; phần mềm không lưu tiếng.',
  dangNghe: 'Đang nghe…', dungThu: 'Dừng thử', micHd: 'Bấm biểu tượng ổ khóa cạnh địa chỉ trang, chọn Cho phép micro, rồi bấm Thử mic.'};   // QĐ694 G03, G05–G08 + bản vẽ lv_cd.js 84–97; "Mặc định" QĐ186
const GOI_GIOI = {juniper: 'f', maple: 'f', sol: 'f', vale: 'f', arbor: 'm', breeze: 'm', cove: 'm', ember: 'm', spruce: 'm',
  marin: 'f', coral: 'f', sage: 'f', shimmer: 'f', nova: 'f', cedar: 'm', ash: 'm', ballad: 'm', echo: 'm', verse: 'm', fable: 'm', onyx: 'm'};
const goiTenGiong = ma => { const s = String(ma || ''), g = Object.prototype.hasOwnProperty.call(GOI_GIOI, s) ? GOI_GIOI[s] : '';
  return (s.charAt(0).toUpperCase() + s.slice(1)) + (g ? ' · ' + CHU_GOI_CD.gioi[g] : ''); };   // không có trong bảng → chỉ tên
const GOI_CB_NGHI = 250, GOI_CB_LAI = 200, GOI_THU_CAO = [6, 10, 16, 12, 18, 8, 4, 4];
const GOI_CD = {bat: null, giong: null, ds: null, thu: null, chan: false};
const goiLive = () => !!(GOI.tt && GOI.tt.duoc_bat) && goiCo(window);
const goiDuoc = () => goiLive() || micCo(window);
function goiCoBan(baoTruoc) {   // vào đường Cơ bản; baoTruoc: báo T5 (Live không mở được)
  if (GOI.c) return;
  if (!micCo(window)) return;   // trình duyệt không nhận dạng giọng: không có đường lùi (nút ẩn khi Live cũng không dùng được)
  const c = GOI.c = {coban: true, ht: D.htId || null, st: 'nghe', tat: false, noi: false, bd: Date.now(), nhap: {nguoi: '', ai: ''}, r: null, cho: false,
    viec: '', lai: 0, chot: '', loi: null};
  if (baoTruoc) bao(CHU_GOI_CB.bao, 'thongtin');
  goiVe(); goiCbNghe(c); }
function goiCbNghe(c) {   // nghe 01 câu bằng nhận dạng giọng của trình duyệt
  if (GOI.c !== c || c.tat || c.cho || c.r) return;
  const R = window.SpeechRecognition || window.webkitSpeechRecognition; if (!R) { goiCup(); return; }
  const r = c.r = new R(); r.lang = 'vi-VN'; r.continuous = false; r.interimResults = true; c.chot = ''; c.loi = null;
  r.onresult = ev => { if (c.r !== r) return; let tam = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) { const x = ev.results[i]; if (x.isFinal) c.chot += x[0].transcript; else tam += x[0].transcript; }
    c.nhap.nguoi = (c.chot + ' ' + tam).trim(); goiVeNhap(c); };
  r.onerror = ev => { if (c.r === r) c.loi = ev && ev.error; };
  r.onend = () => { if (c.r !== r) return; c.r = null; if (GOI.c !== c) return;
    const chu = c.chot.trim(); c.nhap.nguoi = ''; goiVeNhap(c);
    if (c.loi === 'not-allowed' || c.loi === 'service-not-allowed') { goiCup(); bao(CHU_HD.micChan, 'loi'); return; }
    if (chu) { c.lai = 0; goiCbGui(c, chu); return; }
    if (++c.lai > GOI_CB_LAI) { goiCup(); return; }   // im lặng quá lâu: cúp như hết lượt nghe của micro
    setTimeout(() => goiCbNghe(c), GOI_CB_NGHI); };
  try { r.start(); } catch (e) { c.r = null; goiCup(); } }
async function goiCbGui(c, chu) {   // câu đã chốt → lượt trò chuyện thường (dòng nguồn theo QĐ189 của lượt thật)
  c.cho = true; c.st = 'lam'; c.viec = ''; goiVe();
  try { await guiTin(chu); } catch (e) { /* guiTin tự báo lỗi */ }
  if (GOI.c !== c) return; c.ht = D.htId || c.ht;
  if (!LUOT.id) goiCbTiep(c); }   // không mở được lượt: nghe lại
function goiSauLuot(e) {   // sự kiện lượt (theoLuot): bước công cụ → "Đang làm: {việc}"; xong → đọc câu trả lời rồi nghe tiếp
  const c = GOI.c; if (!c || !c.coban || !c.cho || !e) return;
  if (e.loai === 'buoc') { c.viec = huTen(e.ten); goiVe(); return; }
  if (e.loai !== 'xong' && e.loai !== 'dung' && e.loai !== 'loi') return;
  const tl = e.loai === 'xong' ? e.tra_loi : null;
  if (tl && tl.id && typeof tl.noidung === 'string' && tl.noidung.trim()) {
    GD.daTu = tl.id; c.st = 'noi'; goiVe();   // tự đọc (QĐ430) bỏ qua tin này: cuộc gọi đọc
    Promise.resolve(gdDoc(tl.id, tl.noidung)).catch(() => {}).then(() => goiCbTiep(c)); }
  else goiCbTiep(c); }
function goiCbTiep(c) { if (GOI.c !== c) return; c.cho = false; c.st = 'nghe'; c.viec = ''; goiVe(); goiCbNghe(c); }
// ---- Cài đặt › Giọng nói: Gọi bằng giọng (Cách gọi = công tắc P01 của Chủ) · Giọng khi gọi + dòng lý do · Micro – Thử mic
async function goiCdNap() {
  const [a, b] = await Promise.all([api('/giong/goi/congtac').catch(() => null), api('/giong/goi/giong').catch(() => null), goiNapTT()]);
  if (a && typeof a.bat === 'boolean') GOI_CD.bat = a.bat;
  if (b) { GOI_CD.giong = typeof b.giong === 'string' ? b.giong : null; GOI_CD.ds = Array.isArray(b.ds) ? b.ds.filter(x => typeof x === 'string') : []; }
  veGiongNoi(); }
function goiCdHtml() {
  const C = CHU_GOI_CD, chu = laChuTk(), live = GOI_CD.bat !== false, tt = GOI.tt, khoa = chu ? '' : ' disabled';
  let h = '<div class="cg-d">' + icCg('audio-lines') + '<span class="cg-tt">' + esc(CHU_G3['1'][1]) + '<span class="cg-pt">' + cum(live ? CHU_GOI.bao : C.coban)
    + '</span></span><span class="cg-seg" role="radiogroup" aria-label="' + C.cach + '">' + [[true, CHU_GOI.live], [false, CHU_GOI_CB.may]].map(([v, t]) =>
      '<button type="button" class="cg-sg' + (v === live ? ' on' : '') + '" role="radio" aria-checked="' + (v === live) + '" data-goilive="' + (v ? '1' : '0') + '"' + khoa + '>'
      + t + '</button>').join('') + '</span></div>';
  if (live) {
    const ly = tt && !tt.duoc_bat && Object.prototype.hasOwnProperty.call(GOI_LYDO, tt.ly_do) ? tt.ly_do : '', ds = (GOI_CD.ds || []).slice();
    if (GOI_CD.giong && !ds.includes(GOI_CD.giong)) ds.unshift(GOI_CD.giong);
    h += '<div class="cg-d lv-con"><span class="cg-tt">' + C.giong + (ly ? '<span class="cg-pt" data-goilydo="' + ly + '">' + GOI_LYDO[ly] + '</span>' : '')
      + '</span><span class="gd-tr"><select class="o-nhap gd-o" data-goigiong aria-label="' + C.giong + '"' + khoa + '>'
      + ['', ...ds].map(k => '<option value="' + esc(k) + '"' + (k === (GOI_CD.giong || '') ? ' selected' : '') + '>' + esc(k ? goiTenGiong(k) : C.macdinh) + '</option>').join('')
      + '</select></span></div>'; }
  const thu = !!GOI_CD.thu;
  h += '<div class="cg-d gd-mic">' + icCg('mic') + '<span class="cg-tt">' + C.micro + '<span class="cg-pt">' + C.microPt + '</span></span><span class="lv-mic">'
    + (thu ? '<span class="lv-moi" role="status">' + icoMau(ICON.mic, 'var(--dat)', 16) + C.dangNghe + '<span class="lv-muc" aria-hidden="true">'
      + GOI_THU_CAO.map(v => '<b class="t" style="height:' + v + 'px"></b>').join('') + '</span></span>' : '')
    + '<button type="button" class="btn btn-phu" data-goithu aria-pressed="' + thu + '">' + icoMau(ICON[thu ? 'square' : 'mic'], 'var(--chu)', 16)
    + (thu ? C.dungThu : esc(CHU_G1['6'][3])) + '</button></span>'
    + (GOI_CD.chan ? '<div class="lv-bao" role="alert">' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span>' + esc(CHU_HD.micChan) + '. ' + C.micHd + '</span></div>' : '')
    + '</div>';
  return h; }
async function goiCdLive(bat) {   // chỉ Chủ; máy chủ chặn 403 với vai trò khác
  if (!laChuTk() || GOI_CD.bat === bat) return;
  try { const k = await api('/giong/goi/congtac', {bat}); GOI_CD.bat = k.bat; } catch (e) { bao(cau(e.message), 'loi'); }
  await goiNapTT(); veGiongNoi(); }
async function goiCdGiong(v) {
  try { const k = await api('/giong/goi/giong', {giong: v}); GOI_CD.giong = k.giong; } catch (e) { bao(cau(e.message), 'loi'); }
  veGiongNoi(); }
async function goiThuMic() {   // Thử mic: mức âm 08 vạch (bản vẽ lv_cd.js 93); bấm lần nữa / rời ngăn thì dừng
  if (GOI_CD.thu) { goiThuDung(); return; }
  let st;
  try { st = await navigator.mediaDevices.getUserMedia({audio: true}); } catch (e) { GOI_CD.chan = true; veGiongNoi(); return; }
  const AC = window.AudioContext || window.webkitAudioContext, t = GOI_CD.thu = {st, ac: null, hen: null}; GOI_CD.chan = false;
  try { t.ac = new AC(); const an = t.ac.createAnalyser(); an.fftSize = 512; t.ac.createMediaStreamSource(st).connect(an); const buf = new Float32Array(an.fftSize);
    t.hen = setInterval(() => { const g = document.getElementById('ngan-giongnoi');
      if (GOI_CD.thu !== t || !g || !g.isConnected || g.offsetParent === null) { goiThuDung(); return; }
      an.getFloatTimeDomainData(buf); let s = 0; for (const v of buf) s += v * v; const n = Math.min(8, Math.round(Math.sqrt(s / buf.length) * 80));
      g.querySelectorAll('.lv-muc b').forEach((b, i) => b.classList.toggle('t', i >= n)); }, 80); } catch (e) { /* không đo được: vẫn hiện Đang nghe */ }
  veGiongNoi(); }
function goiThuDung() { const t = GOI_CD.thu; GOI_CD.thu = null; if (!t) return; clearInterval(t.hen);
  try { t.st.getTracks().forEach(x => x.stop()); } catch (e) { /* bỏ qua */ }
  try { if (t.ac) t.ac.close().catch(() => {}); } catch (e) { /* bỏ qua */ }
  veGiongNoi(); }
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('click', ev => { const t = ev.target && ev.target.closest ? ev.target.closest('[data-goi],[data-goimic],[data-goicup],[data-goilive],[data-goithu]') : null;
    if (!t) return;
    if (t.hasAttribute('data-goi')) goiBam(); else if (t.hasAttribute('data-goimic')) goiMic(); else if (t.hasAttribute('data-goicup')) goiCup();
    else if (t.hasAttribute('data-goilive')) goiCdLive(t.dataset.goilive === '1'); else goiThuMic(); });
  document.addEventListener('change', ev => { const t = ev.target; if (t && t.hasAttribute && t.hasAttribute('data-goigiong')) goiCdGiong(t.value); });
  if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('pagehide', () => { if (GOI.c && GOI.c.id) goiGac(GOI.c.id, true); }); }
// </GOIGIONG>
async function guiTin(chu) {
  const o = $('#tc-o'); if (typeof hcChen === 'function' && hcChen()) return hcXep(chu);   // T8-04 A26
  if (!chu && typeof micPhim === 'function' && micPhim(true)) return;
  const cao = () => { if (typeof onCao === 'function') onCao(o); };   // T8-01 PD62 cao ô
  const nd = typeof ttGhep === 'function' ? ttGhep((chu ?? o.value).trim()) : (chu ?? o.value).trim(); if (!nd) return;   // T7-07 PD58: ghép khối trích
  if (typeof tkChan === 'function' && tkChan(() => guiTin(chu))) return;   // T8-05
  const tg = typeof tkGom === 'function' ? tkGom() : null;
  o.value = ''; cao(); const cu = D.tin && D.htId ? D.tin : [], toi = tinHtml({vai: 'nguoi', noidung: nd, tep: tg ? tg.the : undefined});
  $('#ds-tin').innerHTML = cu.map(tinHtml).join('') + toi + htmlChay(); if (typeof ttCnBo === 'function') ttCnBo(); S.tc = 'dang'; ve();
  if (typeof gyBo === 'function') gyBo();   // T8-07 PD63: gửi tin bỏ gợi ý
  const c = vungCuon(); if (c) c.scrollTop = c.scrollHeight;   // vừa gửi: đưa tới đáy
  if (typeof cuonDay === 'function') cuonDay(true);   // T7-06 PD57: gửi tin → theo đáy lại, ẩn nút
  try { if (D.htId && D.ghimCho && D.ghimCho[D.htId]) await D.ghimCho[D.htId];   // T8-02 (CDA NÊN): đang chuyển khóa ghim cũ → chờ xong rồi gửi
    const ht0 = D.htId, gh = ghimKhoa();   // QĐ180: mỗi tin gửi kèm khóa mô hình ghim (trình duyệt nhớ)
    const kq = await api('/trochuyen', {hoithoai_id: D.htId, noidung: nd, mohinh_id: gh});   // api() thêm nen: true
    if (kq.trung) { o.value = nd; cao(); await moHt(kq.hoithoai_id); return; }
    if (tg && typeof tkXong === 'function') tkXong();   // T8-05: tin đã vào máy chủ kèm tệp → bỏ thẻ trên ô nhập   // N5 (CDA, cách a): cuộc đang có lượt chạy (mở ở 02 nơi) → trả câu hỏi về ô nhập, vẽ cuộc thật, nối vào lượt đang chạy
    if (!D.htId) $('#tc-tieude').textContent = nd.slice(0, 80);
    D.htId = kq.hoithoai_id; if (!ht0) { (D.tcGhim = D.tcGhim || {})[D.htId] = D.ghimMoi || null; D.ghimMoi = null; }   // T8-02 M1 A: máy chủ ghi lúc INSERT
    if (!ht0) { (D.tcMuc = D.tcMuc || {})[D.htId] = D.mucMoi || null; D.mucMoi = null; }   // T8-03: mức gửi kèm tin đầu, máy chủ ghi lúc INSERT
    if (!ht0) { (D.tcNhanh = D.tcNhanh || {})[D.htId] = !!D.nhanhMoi; D.nhanhMoi = false; }   // T8-06: Trả lời nhanh gửi kèm tin đầu
    if (!ht0) { D.htNen = true; p13NutTc(); }   // 0.11.0 P13 T3-06: cuộc mới – công tắc tự tóm mặc định bật
    theoLuot(kq.luot_id, [...cu, kq.hoi || {vai: 'nguoi', noidung: nd}], gh);
    if (LB_RE.test(nd) && kq.hoi && kq.hoi.id) lbChay(kq.hoithoai_id, kq.hoi.id); }   // T125-02: "lưu vào bộ não" – chạy song song lượt AI
  catch (e) {
    o.value = nd; cao();   // 0.11.0 T8-01: mọi nhánh lỗi trả câu hỏi về ô nhập → đặt lại cao ô (nhánh dưới gán lại cùng chữ)
    if (e.ma === 'cho_capnhat') { $('#ds-tin').innerHTML = cu.map(tinHtml).join('') + toi + htmlChoCn(e.message);
      o.value = nd; S.tc = 'co'; ve(); return; }
    // SUA-BT7 (CDO BT25): mọi lỗi gửi (409, mất kết nối, 500…) – vẽ lại như trước khi gửi (bỏ câu hỏi, bong bóng đang chạy),
    // câu hỏi trở lại ô nhập như H1, N5, QĐ358 N2 câu 1; chữ báo giữ nguyên
    $('#ds-tin').innerHTML = cu.map(tinHtml).join(''); o.value = nd; cao();
    S.tc = cu.length ? 'co' : 'rong'; ve(); bao(cau(e.message), 'loi'); }
}

async function napTab() {
  try {
    await napThongSo();   // QĐ574, QĐ583: khối tiến độ + nút lọc hiện ở mọi ngăn
    if (S.tab === 'chung') await napChung();
    else if (S.tab === 'ketkhoa') await napKetKhoa();
    else if (S.tab === 'thongbao') await napThongBaoCd();
    else if (S.tab === 'mucdung') await napMucDung();
    else if (S.tab === 'giongnoi') { veGiongNoi(); await gdNap(); }   // T10-10b
    else if (S.tab === 'linhvat') { LVS.loiNap = false; veLinhVat(); if (!lvsDoi()) lvsNap(false); }   // T10-09a: vào ngăn → tải menu đã lưu
    else if (S.tab === 'taikhoan') await napTaiKhoan();
    else if (S.tab === 'capnhat') { veCapNhat(await api('/capnhat')); await napCongCu(); }   // Y46: khối Công cụ AI
    if (S.tab === 'giongnoi' && typeof goiCdNap === 'function') await goiCdNap();   // T10-12b: khối Gọi bằng giọng
  } catch (e) { if (e.status && e.status !== 401) bao(cau(e.message), 'loi'); }
}

// ---- Màn 09 ngăn Chung (QĐ627; chế độ màu QĐ411, QĐ562; tên miền QĐ634 – chữ QĐ650, QĐ651; múi giờ QĐ636 – chữ QĐ652, Bổ sung
// QĐ652; dấu ảnh AI QĐ647, QĐ649; icon QĐ653). Đổi tên miền, múi giờ: chỉ Chủ, hỏi mật khẩu + mã 02 lớp (máy chủ kiểm lại).
const CHU_CG = {mau: 'Chế độ màu', seg: [['sang', 'sun', 'Sáng'], ['toi', 'moon', 'Tối'], ['hethong', 'monitor', 'Theo hệ thống']],
  c2pa: 'Giữ dấu ảnh AI', c2paGhi: 'Chưa có tác dụng: GĐ 1 chưa tạo ảnh. Dùng khi có module Marketing.', c2paHt: 'Gỡ dấu ảnh AI?',
  c2paHc: 'Dấu cho biết ảnh do AI tạo; Facebook đọc dấu này để gắn nhãn nội dung AI. Chỉ áp dụng cho ảnh tạo từ lúc này, ảnh đã tạo không đổi.',
  c2paHn: 'Gỡ dấu', mk: 'Mật khẩu đang dùng', ma: 'Mã 06 số'};
const CHU_TM = {ten: 'Tên miền', cot: ['Địa chỉ', 'DNS', 'HTTPS'], goc: 'Tên gốc', rieng: 'Tên riêng', dok: 'Đã trỏ đúng', dsai: 'Chưa trỏ về máy chủ',
  hok: 'Đang chạy · đến {n}', hcho: 'Chờ DNS', hchua: 'Chưa đọc được', dkr: 'Chưa kiểm được, bấm Kiểm tra lại', onhan: 'Tên miền riêng', ogy: 'Ví dụ: igm.tencongty.vn',
  luu: 'Lưu và kiểm tra', kt: 'Kiểm tra lại', bo: 'Bỏ tên riêng',
  cdns: 'Tên miền chưa trỏ về máy chủ này: trỏ bản ghi A về cùng địa chỉ với tên gốc, rồi bấm Kiểm tra lại. Trong lúc chờ vẫn vào bằng tên gốc.',
  cbat: 'Chưa bật đổi tên miền: máy chủ cần chạy 01 lệnh nâng cấu hình. Tên gốc vẫn chạy.',
  ghi: 'Đổi tên miền thì đăng nhập lại ở địa chỉ mới. Nối lại Google Drive: thêm địa chỉ mới ở Google Cloud. Tên gốc luôn dùng được.',
  khoa: 'Chỉ tài khoản Chủ đổi tên miền', ht: 'Đổi tên miền?', hn: 'Lưu tên miền',
  hc: 'IGM360 sẽ mở được ở {moi}; tên gốc {goc} vẫn dùng được. Nhập mật khẩu và mã 06 số đang hiện trên điện thoại để xác nhận.',
  // QĐ657 (4), (5) cột B: hộp "Bỏ tên riêng"
  boHt: 'Bỏ tên riêng?', boHn: 'Bỏ tên riêng',
  boHc: 'IGM360 chỉ còn mở ở tên gốc {goc}. Nhập mật khẩu và mã 06 số đang hiện trên điện thoại để xác nhận.'};
const CHU_MG = {ten: 'Múi giờ', vn: 'Việt Nam – Hồ Chí Minh (UTC+7)', tim: 'Tìm thành phố hoặc nước', goiy: 'Gợi ý', tatca: 'Tất cả múi giờ · {n}',
  khop: 'khớp “{q}”', bay: 'Giờ ở đó lúc này: {g}', luu: 'Lưu', ghi: 'Dùng cho giờ hiện, ngày số liệu, kỳ mới, giờ gửi báo cáo và giờ nhắc.',
  khoa: 'Chỉ tài khoản Chủ đổi múi giờ', ht: 'Đổi múi giờ sang {ten}?', hc: 'Từ lúc lưu, giờ hiện, ngày số liệu và kỳ mới tính theo {ten}.',
  ds: ['Kỳ đang mở {ky}: dòng ghi quanh nửa đêm hôm đổi có thể lệch 01 ngày.', 'Số các kỳ đã chốt không đổi.', 'Báo cáo đã gửi không đổi.',
    'Đối soát với sàn vẫn theo giờ của sàn.', 'Giờ gửi báo cáo, giờ nhắc dời theo múi mới.'], hn: 'Đổi múi giờ'};
const DCG = {c2pa: true, tm: null, kiem: null, mg: null, mgChon: null, mgMo: false, mgTim: '', canMa: true, xmLam: null};
const lechMui = tz => { try { const p = new Intl.DateTimeFormat('en-US', {timeZone: tz, timeZoneName: 'shortOffset'}).formatToParts(new Date())
  .find(x => x.type === 'timeZoneName').value.replace('GMT', ''); return 'UTC' + (p ? p.replace('-', '\u2212') : '+0'); } catch (e) { return ''; } };
const thanhPho = tz => tz.split('/').pop().replace(/_/g, ' ');
const tenNuoc = tz => nuocVi(DCG.mg && (DCG.mg.quoc_gia || {})[tz]);
const tenMui = tz => tz === 'Asia/Ho_Chi_Minh' ? CHU_MG.vn : (tenNuoc(tz) ? tenNuoc(tz) + ' – ' : '') + thanhPho(tz) + ' (' + lechMui(tz) + ')';
const tenMuiNgan = tz => tz === 'Asia/Ho_Chi_Minh' ? 'Hồ Chí Minh (UTC+7)' : thanhPho(tz) + ' (' + lechMui(tz) + ')';
const gioO = tz => { try { return new Intl.DateTimeFormat('vi-VN', {timeZone: tz, hour: '2-digit', minute: '2-digit', hour12: false}).format(new Date()); } catch (e) { return ''; } };
const icCg = k => '<span class="cg-ic' + (k ? '' : ' trong') + '">' + (k ? icoMau(ICON[k], 'var(--phu)', 16) : '') + '</span>';
const canhCg = t => '<div class="tm-w" role="status">' + icoMau(ICON['circle-alert'], 'var(--xem)', 16) + '<span>' + cum(t) + '</span></div>';
async function napChung() {
  const [c, tm, mg, toi] = await Promise.all([api('/caidat/chung'), api('/tenmien'), api('/muigio'), api('/toi')]);
  DCG.c2pa = c.c2pa; DCG.tm = tm; DCG.mg = mg; DCG.canMa = !!toi.da_bat_2lop; if (!DCG.mgChon) DCG.mgChon = mg.muigio; veChung();
  api('/tenmien/kiem').then(k => { DCG.kiem = k; veChung(); }).catch(() => {});   // dò DNS, đọc chứng chỉ chạy lâu: vẽ trước, điền sau
}
function veChung() {
  const g = $('#ngan-chung'); if (!g) return; const o = $('#tm-o'), giu = o ? o.value : null;
  const che = window.CHEDO ? CHEDO.doc() : 'hethong';
  let h = '<div class="cg-d">' + icCg(che === 'toi' ? 'moon' : 'sun') + '<span class="cg-tt">' + CHU_CG.mau + '</span><span class="cg-seg" role="radiogroup" aria-label="' + CHU_CG.mau + '">'
    + CHU_CG.seg.map(([k, ic, t]) => '<button class="cg-sg' + (k === che ? ' on' : '') + '" role="radio" aria-checked="' + (k === che) + '" data-chedo="' + k + '">'
      + icoMau(ICON[ic], k === che ? 'var(--chu-tren-nut)' : 'var(--phu)', 14) + t + '</button>').join('') + '</span></div>';
  h += veTenMien() + veMuiGio();
  h += '<div class="cg-d">' + icCg('stamp') + '<span class="cg-tt">' + CHU_CG.c2pa + '<span class="cg-pt">' + cum(CHU_CG.c2paGhi) + '</span></span>'
    + '<button class="gat-o nut-gat" data-c2pa role="switch" aria-checked="' + DCG.c2pa + '" aria-label="' + CHU_CG.c2pa + '"><input type="checkbox" tabindex="-1"'
    + (DCG.c2pa ? ' checked' : '') + '><span class="gat"></span></button></div>';
  g.innerHTML = h;
  if (giu !== null && $('#tm-o')) $('#tm-o').value = giu;
}
function veTenMien() {
  const tm = DCG.tm; if (!tm) return ''; const k = DCG.kiem, C = CHU_TM;
  const tt = (ic, cls, t) => '<span class="tm-t ' + cls + '">' + (ic ? icoMau(ICON[ic], cls === 'dat' ? 'var(--dat)' : 'var(--xem)', 16) : '') + '<span>' + t + '</span></span>';
  const https = x => !x ? tt('', 'pt0', '–') : x.https === 'chay' ? tt('circle-check', 'dat', C.hok.replace('{n}', ngay(x.den)))
    : tt('', 'pt0', x.https === 'cho_dns' ? C.hcho : C.hchua);   // QĐ650
  const dns = x => !x ? tt('', 'pt0', '–') : x.dns === 'khong_ro' ? tt('', 'pt0', C.dkr) : x.dns === 'dung' ? tt('circle-check', 'dat', C.dok) : tt('circle-alert', 'xem', C.dsai);
  const dong = (ten, nhan, d, ht) => '<div class="tm-r"><div class="tm-c"><b>' + esc(ten) + '</b><span class="tm-g">' + nhan + '</span></div><div class="tm-c"><span class="tm-nl">'
    + C.cot[1] + '</span>' + d + '</div><div class="tm-c"><span class="tm-nl">' + C.cot[2] + '</span>' + ht + '</div></div>';
  let s = '<div class="cg-d cg-tm">' + icCg('globe') + '<div class="tm-k"><div>' + C.ten + '</div><div class="tm-b" role="table"><div class="tm-r tm-th">'
    + C.cot.map(x => '<div class="tm-c">' + x + '</div>').join('') + '</div>' + dong(tm.goc, C.goc, tt('', 'pt0', '–'), https(k && k.goc));
  if (tm.rieng) s += dong(tm.rieng, C.rieng, dns(k && k.rieng), https(k && k.rieng));
  s += '</div>';
  if (k && k.rieng && k.rieng.dns === 'chua') s += canhCg(C.cdns);
  if (!tm.bat) s += canhCg(C.cbat);
  if (tm.la_chu) {
    s += '<div class="tm-n"><label class="tm-l" for="tm-o">' + C.onhan + '</label><div class="tm-h"><span class="cg-onhap' + (tm.bat ? '' : ' tat') + '"><input id="tm-o"'
      + (tm.bat ? '' : ' disabled') + ' value="' + esc(tm.rieng || '') + '" placeholder="' + C.ogy + '" autocomplete="off" spellcheck="false"></span>'
      + '<button class="btn btn-chinh" data-tm-luu' + (tm.bat ? '' : ' disabled') + '>' + C.luu + '</button></div>';
    if (tm.rieng) s += '<div class="tm-x">' + (k && k.rieng && (k.rieng.dns === 'chua' || k.rieng.dns === 'khong_ro') ? '<button class="btn-chu" data-tm-kiem>' + C.kt + '</button>' : '')
      + '<button class="btn-chu" data-tm-bo>' + C.bo + '</button></div>';
    s += '</div>';
  } else s += '<div class="tm-k2">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + C.khoa + '</span></div>';
  return s + '<div class="cg-pt">' + cum(C.ghi) + '</div></div></div>';
}
function veMuiGio() {
  const mg = DCG.mg; if (!mg) return ''; const C = CHU_MG, chon = DCG.mgChon || mg.muigio, doi = chon !== mg.muigio;
  let s = '<div class="cg-d cg-mg">' + icCg('') + '<div class="tm-k"><div>' + C.ten + '</div>';
  if (mg.ban) s += canhCg(mg.ban);
  if (mg.la_chu) {
    s += '<div class="tm-h"><button class="mg-o' + (DCG.mgMo ? ' mo' : '') + '" data-mg-mo aria-expanded="' + DCG.mgMo + '"><span class="mg-och">' + esc(tenMui(chon))
      + '</span>' + icoMau(ICON['chevron-down'], 'var(--phu)', 16) + '</button>' + (doi ? '<button class="btn btn-chinh" data-mg-luu>' + C.luu + '</button>' : '') + '</div>';
    if (DCG.mgMo) s += '<div class="mg-p" role="listbox">' + veMgDs() + '</div>';
  } else s += '<div class="tm-h"><span class="mg-o tat"><span class="mg-och">' + esc(tenMui(chon)) + '</span></span></div><div class="tm-k2">'
    + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + C.khoa + '</span></div>';
  return s + '<div class="cg-pt">' + C.bay.replace('{g}', gioO(chon)) + ' · ' + cum(C.ghi) + '</div></div></div>';
}
function veMgDs() {
  const mg = DCG.mg, q = DCG.mgTim.trim().toLowerCase();
  const goiy = [...new Set([mg.muigio, 'Asia/Ho_Chi_Minh', 'Asia/Singapore'])].filter(x => mg.danh_sach.includes(x));
  const khop = q ? mg.danh_sach.filter(x => (x + ' ' + tenMui(x)).toLowerCase().includes(q)) : mg.danh_sach;
  const muc = x => '<button class="mg-i' + (x === DCG.mgChon ? ' on' : '') + '" role="option" aria-selected="' + (x === DCG.mgChon) + '" data-mg-chon="' + esc(x) + '">'
    + (x === DCG.mgChon ? icoMau(ICON.check, 'var(--xanh-chu)', 16) : '<i></i>') + esc(tenMui(x)) + '</button>';
  return '<label class="cg-onhap mg-t">' + icoMau(ICON.search, 'var(--phu)', 16) + '<input id="mg-tim" value="' + esc(DCG.mgTim) + '" placeholder="' + CHU_MG.tim
    + '" aria-label="' + CHU_MG.tim + '"></label><div class="mg-ds">' + (q ? '' : '<div class="mg-n">' + CHU_MG.goiy + '</div>' + goiy.map(muc).join(''))
    + '<div class="mg-n">' + CHU_MG.tatca.replace('{n}', hai(mg.danh_sach.length)) + (q ? ' · ' + CHU_MG.khop.replace('{q}', esc(DCG.mgTim.trim())) : '') + '</div>'
    + khop.map(muc).join('') + '</div>';
}
function moXacMinh(ico, tieu, chu, nut, lam) {   // hộp hỏi mật khẩu + mã 02 lớp (QĐ634, QĐ636); lỗi hiện theo cách hộp 02 lớp (loi2Lop)
  let l = $('#h-xacminh');
  if (!l) { l = document.createElement('div'); l.className = 'lop'; l.id = 'h-xacminh'; l.hidden = true;
    l.innerHTML = '<div class="hop" role="dialog" aria-modal="true" aria-labelledby="xm-tieu"><div class="hop-dau"><span id="xm-ico"></span><b class="f1 t16" id="xm-tieu"></b>'
      + '<button class="nut-ico" data-dong aria-label="Đóng">' + icoMau(ICON.x, 'var(--phu)', 18) + '</button></div><div class="hop-than"><div class="t13" id="xm-chu"></div>'
      + '<label class="tm-l xm-l">' + CHU_CG.mk + '<span class="o-nhap cg-onhap"><input type="password" id="xm-mk" autocomplete="current-password"></span></label>'
      + '<div class="xm-l" id="xm-ma"><span class="tm-l">' + CHU_CG.ma + '</span><div class="o6-hang">' + '<input class="o6" maxlength="1" inputmode="numeric">'.repeat(6) + '</div></div>'
      + '<div class="dong t13" data-loi2lop style="gap:6px;color:var(--canh);align-items:flex-start;margin-top:12px" hidden>' + icoMau(ICON['circle-alert'], 'var(--canh)', 16)
      + '<span></span></div></div><div class="hop-chan"><button class="btn btn-phu" data-dong>Hủy</button><button class="btn btn-chinh" id="xm-nut" data-xacminh></button></div></div>';
    $('#khung').appendChild(l); }
  $('#xm-ico').innerHTML = icoMau(ICON[ico], 'var(--xanh-chu)', 20); $('#xm-tieu').textContent = tieu; $('#xm-chu').innerHTML = chu; $('#xm-nut').textContent = nut;
  $('#xm-ma').hidden = !DCG.canMa; DCG.xmLam = lam; xoa6(l); $('#xm-mk').value = ''; $('[data-loi2lop]', l).hidden = true;
  $$('.o6', l).forEach(i => i.style.borderColor = ''); $$('.o-nhap', l).forEach(e => e.classList.remove('loi')); mo('h-xacminh'); $('#xm-mk').focus();
}
function veLinhVat() {   // 0.11.0 T10-01 (L2): ngăn Cài đặt › Linh vật – dòng bật / tắt (ảnh LV_S_1440_Macdinh); T10-04, T10-06, T10-09 thêm dòng
  const g = $('#ngan-linhvat'); if (!g) return; const bat = !lvnTat();
  const co = lvCoChon(lvnDoc(LV_CO.ky), lvnDt());   // T10-04: thanh + nhãn giữ số đã chọn (R3)
  g.innerHTML = '<div class="cg-d">' + icCg('power') + '<span class="cg-tt">' + CHU_LVN.ten + '<span class="cg-pt">' + cum(CHU_LVN.phu) + '</span></span>'
    + '<button class="gat-o nut-gat" data-lvgat role="switch" aria-checked="' + bat + '" aria-label="' + CHU_LVN.ten + '"><input type="checkbox" tabindex="-1"'
    + (bat ? ' checked' : '') + '><span class="gat"></span></button></div>'
    // T10-06 (QĐ429, QĐ692 L02 / L11, QĐ569 (7); bản vẽ DM lv_cd.js 45–47): dòng Hình – dòng phụ quy cách thường trực, ảnh xem trước khi có
    // ảnh riêng, "Tải ảnh lên", "Về linh vật gốc" chỉ khi có ảnh riêng, hộp báo role=alert khi tệp lỗi; ô chọn tệp ẩn do nút mở
    + '<div class="cg-d">' + icCg('image-up') + '<span class="cg-tt">' + CHU_LVANH.ten + '<span class="cg-pt">' + cum(CHU_G3['7'][2]) + '</span></span><span class="lv-tr">'
    + (LV_ANH.ten ? '<span class="lv-xt' + (lvnToi() ? ' lv-toi' : '') + '" id="lv-xt"></span>' : '')
    + (laChuTk() ? '<button type="button" class="btn btn-phu" data-lvanh-tai' + (LVA.dang ? ' disabled' : '') + '>' + icoMau(ICON['image-up'], 'var(--chu)', 16) + esc(CHU_G3['7'][0]) + '</button>'
      + (LV_ANH.ten ? '<button type="button" class="btn btn-phu" data-lvanh-goc>' + icoMau(ICON['rotate-ccw'], 'var(--chu)', 16) + esc(CHU_G3['7'][1]) + '</button>' : '')
    + '<input type="file" accept="image/png,image/jpeg,image/webp,image/gif" data-lvanh-tep hidden tabindex="-1">'
      : '<span class="tm-k2">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + esc(CHU_LVANH.khoa) + '</span></span>') + '</span>'   // HC-C10-12 A: không phải Chủ – chỉ xem
    + (LVA.loi ? '<div class="lv-bao" role="alert">' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span>' + esc(CHU_LVANH.loi) + ' ' + esc(CHU_G3['7'][2]) + '</span></div>' : '') + '</div>'
    // T10-04 (QĐ431, QĐ692 lv_cd.js 48): dòng Kích cỡ – thanh trượt 44–150 bước 02 (R1), nhãn "tên mức · số px", 0 nút mức, 0 chữ 02 đầu thanh (R2)
    + '<div class="cg-d">' + icCg('scaling') + '<span class="cg-tt">' + CHU_LVCO.ten + '<span class="cg-pt">' + cum(CHU_LVCO.phu) + '</span></span><span class="lv-tt"><input type="range" id="lv-co" min="' + LV_CO.min + '" max="' + LV_CO.max + '" step="' + LV_CO.buoc + '" value="' + co + '" aria-label="' + CHU_LVCO.doc + '" aria-valuetext="' + lvCoNhan(co) + '"><span class="lv-so" id="lv-co-so" aria-hidden="true">' + lvCoNhan(co) + '</span></span></div>'
    + lvsHtml();   // T10-09a: khối Menu linh vật (khối <LVSUA>)
  if (!LVS.luu && !LVS.nap && !LVS.loiNap) lvsNap(false);
  const xt = document.getElementById('lv-xt'), a = xt && lvnAr(LV_ANH.ten, 'cho');   // T10-06: ảnh xem trước 44 px (bản vẽ DM lv_cd.js 44)
  if (a) { a.style.setProperty('--co', '44px'); xt.appendChild(a); }
  lvtVua();   // T10-09b CDO SOAT (1), (3): bộ chọn vừa vùng thấy
}
// <LVSUA> 0.11.0 T10-09a – Cài đặt › Linh vật › Menu linh vật: danh sách, bỏ mục, kéo sắp (chuột, ngón tay) + phím ↑ ↓ trên tay nắm,
// Hủy thay đổi / Lưu, báo lệch rev (QĐ428 tự thêm, xóa, kéo sắp – Thêm mục / Hủy thay đổi / Lưu; QĐ692 ảnh LV_*_Sua_Keo, bản vẽ DM lv_cd.js
// hangMenu 32–39, veLinhVat 49–56, CSS lv_noi.js 46–59; chữ QĐ692 L05, L06, L07, L14; Tasklist_0110 T10-09; Dauvao_Cum10_CTO T10-09a;
// máy chủ T10-07 GET / POST /linhvat/menu {muc, rev_goc} → {menu}; 409 lech_rev kèm menu đang lưu; chỉ Chủ lưu – 403 chi_chu, HC-C10-12 A).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/pet-menu.js
// renderSettings 232–420 (bản nháp riêng, dirty, nudge phím ↑ ↓ trên tay nắm, bỏ mục rồi tiêu điểm sang dòng kề, lưu kèm rev gốc, lệch rev
// giữ bản nháp + nút Tải lại, menu rỗng vẫn lưu được), beginDrag (kéo dòng: dời các dòng giữa bằng translateY) – viết lại cho 04 loại mục.
// - Bản nháp LVS.nhap giữ qua các lần vẽ lại ngăn; chỉ thay bằng bản máy chủ khi chưa đổi gì (hoặc bấm Tải lại).
// - Chữ người dùng (nhãn câu hỏi mẫu, lối tắt) qua esc(); mục mã lạ vẫn hiện để bỏ được (tên = mã, esc).
// - Không phải Chủ: chỉ xem danh sách, không tay nắm / ✕ / Lưu.
const CHU_LVS = {ten: 'Menu linh vật', dem: n => hai(n) + ' / 30 mục',   // QĐ692 L05
  phu: 'Các mục hiện khi bấm linh vật, theo thứ tự dưới đây. Kéo để đổi chỗ, bấm ✕ để bỏ.',   // QĐ692 L06
  mac: 'Mặc định', man: 'Màn', hd: 'Hành động', ch: 'Câu hỏi mẫu', lt: 'Lối tắt',   // QĐ692 L07; "Màn" = nhóm L08 (màn thêm ngoài mặc định)
  boloc: 'kèm bộ lọc đang chọn',   // QĐ569 (6) "Kèm bộ lọc đang chọn" – bản vẽ lv_cd.js 34 viết thường sau tên màn
  keo: 'Kéo đổi chỗ', bo: 'Bỏ khỏi menu', huy: 'Hủy thay đổi', luu: 'Lưu',   // Quychuan 5.17 (QĐ571); QĐ692 L14; QĐ428
  dangLuu: 'Đang lưu…',   // TẠM (QĐ648) – chữ nút trong lúc lưu (mã gốc "Saving...")
  daLuu: 'Đã lưu menu linh vật.',   // TẠM (QĐ648) – mã gốc petmenu.saved
  lech: 'Menu linh vật vừa được đổi ở nơi khác. Bấm Tải lại để xem bản mới (thay đổi chưa lưu ở đây sẽ bỏ).',   // TẠM (QĐ648) – petmenu.conflict
  taiLai: 'Tải lại',   // TẠM (QĐ648) – petmenu.reload
  loi: 'Chưa lưu được menu linh vật. Thử lại.',   // TẠM (QĐ648) – petmenu.save_err
  napLoi: 'Chưa tải được menu đã lưu.',   // TẠM (QĐ648) – petmenu.load_err
  hong: 'Menu đã lưu bị hỏng, đang dùng các mục mặc định. Bấm Lưu để ghi lại.',   // TẠM (QĐ648) – petmenu.invalid
  rong: 'Menu trống: bấm linh vật chỉ bước ra, không mở menu.',   // TẠM (QĐ648) – petmenu.empty
  khoa: 'Chỉ tài khoản Chủ sửa menu linh vật'};   // TẠM (QĐ648) – cùng mẫu CHU_LVANH.khoa (HC-C10-12 A)
const LVS = {luu: null, nhap: null, dang: false, bao: null, nap: null, loiNap: false};
const lvsSao = ds => JSON.parse(JSON.stringify(Array.isArray(ds) ? ds : []));
const lvsDoi = () => !!LVS.luu && JSON.stringify(LVS.nhap) !== JSON.stringify(LVS.luu.muc);
const lvsCoLuu = () => lvsDoi() || (!!LVS.luu && LVS.luu.trangthai === 'hong' && Array.isArray(LVS.nhap));   // CDA O5 (phiếu 23 mục 112): menu hỏng – Lưu bật để ghi lại mặc định
function lvsHuy() { LVS.nhap = lvsSao(LVS.luu && LVS.luu.muc); LVS.bao = null; lvsVe('[data-lvs-luu]'); }   // Hủy thay đổi: bản nháp = bản đã lưu (QĐ428)
function lvsDoiCho(ds, tu, den) {   // mã gốc moveItem: dời 01 mục từ vị trí tu sang den, giữ thứ tự các mục còn lại
  const r = ds.slice(); if (tu < 0 || tu >= r.length) return r;
  const [x] = r.splice(tu, 1); r.splice(Math.max(0, Math.min(r.length, den)), 0, x); return r;
}
const lvsLaMac = m => LVM_MAC.some(x => x.loai === m.loai && x.ma === m.ma);
function lvsLoai(m, tenMan) {   // dòng phụ loại mục (QĐ692 L07, bản vẽ lv_cd.js 34)
  if (m.loai === 'man' || m.loai === 'hanhdong') return lvsLaMac(m) ? CHU_LVS.mac : m.loai === 'man' ? CHU_LVS.man : CHU_LVS.hd;
  if (m.loai === 'cauhoi') return CHU_LVS.ch + ' · ' + (m.cach === 'gui' ? CHU_G3['4'][1] : CHU_G3['4'][0].replace(/ \(.*\)$/, ''));
  if (m.loai === 'loitat') return CHU_LVS.lt + ' · ' + (tenMan(m.man) || m.man) + (m.boloc && Object.keys(m.boloc).length ? ', ' + CHU_LVS.boloc : '');
  return '';
}
const lvsCum = s => s.split(' · ').map(p => p.split(', ').map(x => x.replace(/ /g, ' ')).join(', ')).join(' · ');   // CDO SOAT-T1009a (1): dòng phụ chỉ ngắt ở " · ", sau ", " (bản vẽ chup_cap.mjs 20–23)
function lvsHang(m, i, c, chu) {   // 01 dòng (bản vẽ hangMenu): tay nắm · icon · tên + loại · ✕
  const v = lvmMuc(m, c), nhan = v ? v.nhan : String((m && (m.nhan || m.ma)) || '?'), keo = chu && !LVS.dang;
  return '<div class="lv-mr" role="listitem" data-lvs-i="' + i + '">'
    + (keo ? '<button type="button" class="tay" data-lvs-keo="' + i + '" aria-label="' + esc(CHU_LVS.keo + ': ' + nhan) + '" title="' + esc(CHU_LVS.keo) + '">'
      + icoMau(ICON['grip-vertical'], 'var(--phu)', 16) + '</button>' : '<span class="tay0" aria-hidden="true"></span>')
    + (v ? lvmIc(v.ic, false) : '<i class="lvm-ic0" aria-hidden="true"></i>')
    + '<span class="lv-tn">' + esc(nhan) + '<small>' + esc(lvsCum(lvsLoai(m || {}, c.ten))) + '</small></span><span class="lv-nut">'
    + (keo && v && (m.loai === 'cauhoi' || m.loai === 'loitat') ? '<button type="button" class="nut-ico" data-lvs-sua="' + i + '" aria-label="' + esc(CHU_LVT.sua + ': ' + nhan)
      + '" title="' + esc(CHU_LVT.sua) + '">' + icoMau(ICON.pencil, 'var(--phu)', 16) + '</button>' : '')   // T10-09b
    + (keo ? '<button type="button" class="nut-ico" data-lvs-bo="' + i + '" aria-label="' + esc(CHU_LVS.bo + ': ' + nhan) + '" title="' + esc(CHU_LVS.bo) + '">'
      + icoMau(ICON.x, 'var(--phu)', 16) + '</button>' : '') + '</span></div>';
}
function lvsHtml() {   // khối "Menu linh vật" cuối ngăn (bản vẽ veLinhVat 49–56)
  const chu = laChuTk(), ds = Array.isArray(LVS.nhap) ? LVS.nhap : null, c = lvmCanh(), B = LVS.bao;
  let h = '<div class="cg-d lv-k">' + icCg('menu') + '<div class="cg-tt"><span class="lv-dau"><span>' + CHU_LVS.ten + '</span>'
    + (ds ? '<span class="lv-dem">' + cum(CHU_LVS.dem(ds.length)) + '</span>' : '') + '</span><span class="cg-pt">' + cum(CHU_LVS.phu) + '</span>';
  if (LVS.luu && LVS.luu.trangthai === 'hong') h += '<div class="lv-bao" role="alert">' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span>' + esc(CHU_LVS.hong) + '</span></div>';
  if (!ds) return h + (LVS.loiNap ? '<div class="lv-bao" role="alert">' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span>' + esc(CHU_LVS.napLoi) + '</span></div>' : '') + '</div></div>';
  h += '<div class="lv-mn" role="list" aria-label="' + esc(CHU_LVS.ten) + '">' + ds.map((m, i) => lvsHang(m, i, c, chu)).join('')
    + (ds.length ? '' : '<div class="lv-mr lv-rong">' + esc(CHU_LVS.rong) + '</div>') + '</div>';
  if (chu) h += (ds.length >= LVT_TOIDA ? '<div class="lv-bao" role="status">' + icoMau(ICON['badge-info'], 'var(--tin)', 16) + '<span>' + cum(CHU_G3['5'][2]) + '</span></div>' : '')   // T10-09b trần 30
    + '<div class="lv-chan"><button type="button" class="btn btn-phu" data-lvs-them aria-haspopup="menu" aria-expanded="' + LVT.chon + '"' + (lvtDu() || LVS.dang ? ' disabled' : '') + '>'
    + icoMau(ICON.plus, 'currentColor', 16) + esc(CHU_LVT.them) + '</button><span class="f1"></span>' + (lvsDoi() && !LVS.dang ? '<button type="button" class="btn btn-phu" data-lvs-huy>' + CHU_LVS.huy + '</button>' : '')
    + '<button type="button" class="btn btn-chinh" data-lvs-luu' + (lvsCoLuu() && !LVS.dang ? '' : ' disabled') + '>' + (LVS.dang ? CHU_LVS.dangLuu : CHU_LVS.luu) + '</button>'
    + (LVT.chon && !lvtDu() && !LVS.dang ? lvtChonHtml() : '') + '</div>';
  else h += '<span class="tm-k2 lv-khoa">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + esc(CHU_LVS.khoa) + '</span></span>';
  h += '<div class="lv-tb" role="status" aria-live="polite">' + (B ? icoMau(ICON[B.ok ? 'circle-check' : 'circle-alert'], B.ok ? 'var(--dat)' : 'var(--canh)', 16)
    + '<span>' + esc(B.chu) + '</span>' + (B.tai ? '<button type="button" class="btn btn-phu nho" data-lvs-tai>' + CHU_LVS.taiLai + '</button>' : '') : '') + '</div>';
  return h + '</div></div>';
}
function lvsVe(tieuDiem) {   // vẽ lại cả ngăn (giữ bản nháp), đặt tiêu điểm theo bộ chọn
  if (S.trang !== '09' || S.tab !== 'linhvat') return;
  veLinhVat(); if (!tieuDiem) return;
  const e = document.querySelector('#ngan-linhvat ' + tieuDiem); if (e && !e.disabled) e.focus();
}
function lvsNap(ep) {   // GET /linhvat/menu; bản nháp đang đổi dở không bị thay (trừ khi ep – nút Tải lại)
  if (LVS.nap) return LVS.nap;
  LVS.nap = api('/linhvat/menu').then(r => {
    const m = r && r.menu; if (!m || !Array.isArray(m.muc)) throw new Error('menu');
    const doi = lvsDoi(); LVS.luu = m; LVS.loiNap = false; LVM.ds = m.muc;
    if (ep || !doi || !Array.isArray(LVS.nhap)) LVS.nhap = lvsSao(m.muc);
    if (ep) LVS.bao = null;
  }).catch(() => { LVS.loiNap = true; }).finally(() => { LVS.nap = null; lvsVe(ep ? '[data-lvs-luu]' : ''); });
  return LVS.nap;
}
function lvsBo(i) {   // mã gốc: bỏ dòng i, tiêu điểm sang ✕ của dòng kề (hết dòng → nút Lưu)
  if (!Array.isArray(LVS.nhap) || i < 0 || i >= LVS.nhap.length) return;
  LVS.nhap = LVS.nhap.filter((_, k) => k !== i); LVS.bao = null;
  const k = Math.min(i, LVS.nhap.length - 1); lvsVe(k >= 0 ? '[data-lvs-bo="' + k + '"]' : '[data-lvs-luu]');
}
function lvsDich(i, d) {   // phím ↑ ↓ trên tay nắm (mã gốc nudge): dời 01 bậc, tiêu điểm theo dòng
  const j = Math.max(0, Math.min(LVS.nhap.length - 1, i + d)); if (j === i) return;
  LVS.nhap = lvsDoiCho(LVS.nhap, i, j); LVS.bao = null; lvsVe('[data-lvs-keo="' + j + '"]');
}
async function lvsLuu() {   // POST {muc, rev_goc}; lệch rev giữ bản nháp + Tải lại (mã gốc doSave)
  if (LVS.dang || !lvsCoLuu() || !laChuTk()) return;
  LVS.dang = true; LVS.bao = null; lvsVe();
  try {
    const r = await api('/linhvat/menu', {muc: LVS.nhap, rev_goc: LVS.luu.rev});
    LVS.luu = r.menu; LVS.nhap = lvsSao(r.menu.muc); LVM.ds = r.menu.muc; LVS.bao = {ok: true, chu: CHU_LVS.daLuu};
  } catch (e) {
    LVS.bao = e.status === 409 && e.ct && e.ct.ma === 'lech_rev' ? {chu: CHU_LVS.lech, tai: true} : {chu: e.matKetNoi ? e.message : CHU_LVS.loi};
  }
  LVS.dang = false; lvsVe(LVS.bao && LVS.bao.tai ? '[data-lvs-tai]' : '[data-lvs-luu]');
}
document.addEventListener('keydown', ev => {
  const g = ev.target && ev.target.closest && ev.target.closest('[data-lvs-keo]');
  if (!g || (ev.key !== 'ArrowUp' && ev.key !== 'ArrowDown')) return;
  ev.preventDefault(); lvsDich(Number(g.dataset.lvsKeo), ev.key === 'ArrowUp' ? -1 : 1);
});
document.addEventListener('pointerdown', ev => {   // kéo bằng tay nắm (chuột, ngón tay – touch-action none ở CSS); mã gốc beginDrag
  const g = ev.target && ev.target.closest && ev.target.closest('[data-lvs-keo]'); if (!g || ev.button > 0 || LVS.dang) return;
  const ds = g.closest('.lv-mn'), r = g.closest('.lv-mr'); if (!ds || !r) return;
  const hang = [...ds.querySelectorAll('.lv-mr[data-lvs-i]')], tu = hang.indexOf(r); if (tu < 0) return;
  const giua = hang.map(x => { const b = x.getBoundingClientRect(); return b['top'] + b.height / 2; }), cao = r.getBoundingClientRect().height, y0 = ev.clientY;
  let den = tu, dang = false; ev.preventDefault();
  try { g.setPointerCapture(ev.pointerId); } catch (e) { /* trình duyệt cũ */ }
  const di = e => { const dy = e.clientY - y0; if (!dang && Math.abs(dy) < 4) return; dang = true; r.classList.add('keo'); r.style.transform = 'translateY(' + dy + 'px)';
    const o = giua[tu] + dy; den = tu;
    for (let k = 0; k < tu; k++) if (o < giua[k]) { den = k; break; }
    for (let k = giua.length - 1; k > tu; k--) if (o > giua[k]) { den = k; break; }
    hang.forEach((x, k) => { if (x === r) return; const s = tu < den && k > tu && k <= den ? -cao : tu > den && k < tu && k >= den ? cao : 0; x.style.transform = s ? 'translateY(' + s + 'px)' : ''; }); };
  const xong = () => { g.removeEventListener('pointermove', di); g.removeEventListener('pointerup', xong); g.removeEventListener('pointercancel', xong);
    hang.forEach(x => { x.style.transform = ''; }); r.classList.remove('keo');
    if (dang && den !== tu) { LVS.nhap = lvsDoiCho(LVS.nhap, tu, den); LVS.bao = null; lvsVe('[data-lvs-keo="' + den + '"]'); } };
  g.addEventListener('pointermove', di); g.addEventListener('pointerup', xong); g.addEventListener('pointercancel', xong);
});
// ---- T10-09b Thêm mục (QĐ428 Thêm mục; QĐ454 danh mục: màn có sẵn · hành động · tự tạo; QĐ569 (4)–(6); QĐ692 bản vẽ DM lv_cd.js veLinhVat
// 53–55, chonMuc 60–67 – 02 cột Màn | Hành động + Tự tạo, 0 ô tìm (CPO HOI-T1009b-TIM 00:11), hopCau 69–75, hopLoi 76–82; CSS lv_noi.js 62–79;
// CPO HOI-T1009b A: ô "Kèm bộ lọc đang chọn" chỉ ở màn 08 khi đang chọn 01 thư mục → boloc {nhom}).
// Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): dashboard/pet-menu.js
// openPicker 431–480 + addItem (mục đã có mờ kèm dấu, mục không có mờ kèm lý do; thêm vào cuối, không thêm 02 lần; thêm xong đóng bộ chọn,
// tiêu điểm vào dòng mới; Esc đóng, tiêu điểm về nút Thêm mục) – viết lại cho 04 loại mục + 02 hộp tự tạo.
// - Mục mới chỉ vào bản nháp LVS.nhap; ghi máy chủ khi bấm Lưu (QĐ428). Trần 30 mục (CDA 81 T20): nút Thêm mục tắt + dòng báo CHU_G3['5'][2].
// - Nhãn, nội dung đếm theo ký tự (điểm mã) như máy chủ menu_linhvat._chuoi (len Python), không theo UTF-16; bỏ ký tự điều khiển như máy chủ.
// - Lối tắt chỉ chọn màn nội bộ trong ô chọn – không có ô gõ đường dẫn (Dauvao_Cum10_CTO T10-09b; CDA 81).
// - Chỉ lý do "Màn này chưa có" chặn thêm; lý do theo lúc mở (micro, mô hình, cuộc đang mở) không chặn – mục vẫn mờ ở menu khi chưa chạy được.
const LVT_TOIDA = 30, LVT_NHAN = 40, LVT_CHU = 2000;   // = menu_linhvat TOIDA_MUC, TOIDA_NHAN, TOIDA_CHU
const CHU_LVT = {them: 'Thêm mục',   // QĐ428
  tu: 'Tự tạo',   // QĐ692 (nhóm của bộ chọn, bản vẽ chonMuc)
  khiBam: 'Khi bấm trong menu', dangChon: 'Đang chọn: ',   // QĐ692 (bản vẽ hopCau, hopLoi)
  sua: 'Sửa',   // bản vẽ hangMenu (nút bút chì của mục tự tạo)
  daThem: 'Đã thêm',   // TẠM (CPO 21:17) – mã gốc petmenu.added
  suaCh: 'Sửa câu hỏi mẫu', suaLt: 'Sửa lối tắt',   // TẠM (QĐ648) – tiêu đề hộp khi sửa mục tự tạo
  trungNhan: 'Đã có mục cùng loại với nhãn này.',   // TẠM (QĐ648) – trùng nhãn (máy chủ kiem_menu "trung", CDA 107 N3)
  trungChu: 'Đã có câu hỏi mẫu cùng nội dung.',   // TẠM (QĐ648)
  trungLoi: 'Đã có lối tắt tới màn này với cùng bộ lọc.'};   // TẠM (QĐ648)
const LVT = {chon: false, hop: null};
const LVT_CC = /[\u0000-\u001f\u007f-\u009f]/g, LVT_CC_CHU = /[\u0000-\u0008\u000b-\u001f\u007f-\u009f]/g;   // chữ nội dung giữ \n, \t (_chuoi xuongdong)
const lvtDem = s => [...String(s)].length;
const lvtCat = (s, n) => (lvtDem(s) > n ? [...s].slice(0, n).join('') : s);
const lvtSo = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');   // 2.000 (QĐ312)
const lvtNhan = s => String(s || '').trim().toLocaleLowerCase('vi');
const lvtBoloc = m => JSON.stringify(Object.keys((m && m.boloc) || {}).sort().map(k => [k, m.boloc[k]]));
const lvtDu = () => !Array.isArray(LVS.nhap) || LVS.nhap.length >= LVT_TOIDA;
const lvtTen = ma => (typeof TEN === 'object' && TEN && TEN[ma]) || '';
const lvtManTT = () => {   // màn theo thứ tự thanh trái thật (Object.keys(TEN) bị JS xếp khóa số "10" trước "03")
  const ds = [...document.querySelectorAll('nav.menu .muc[data-trang]')].map(e => e.dataset.trang).filter((ma, i, a) => /^[0-9]{2}$/.test(ma) && a.indexOf(ma) === i);
  return ds.length ? ds : Object.keys(typeof TEN === 'object' && TEN ? TEN : {}).filter(ma => /^[0-9]{2}$/.test(ma)).sort();
};
function lvtChonHtml() {   // bộ chọn (bản vẽ chonMuc): màn theo thứ tự thanh trái (TEN icon.js, QĐ88) · hành động theo bản vẽ MUC (LVM_HD) · tự tạo
  const c = lvmCanh(), L0 = CHU_G3['2'][0], co = (loai, ma) => LVS.nhap.some(x => x && x.loai === loai && x.ma === ma);
  const dong = m => { const v = lvmMuc(m, c); if (!v) return '';
    const da = co(m.loai, m.ma), khong = !da && v.ly === L0;
    return '<button type="button" class="lvn-mi' + (da ? ' da' : '') + '" role="menuitem" tabindex="-1" data-lvt-chon="' + esc(m.loai + ':' + m.ma) + '"'
      + (da || khong ? ' aria-disabled="true"' : '') + (da ? ' aria-label="' + esc(v.nhan + ', ' + CHU_LVT.daThem) + '"' : '') + '>' + lvmIc(v.ic, khong)
      + '<span>' + esc(v.nhan) + (da ? '<i class="lvt-da" aria-hidden="true">' + icoMau(ICON.check, 'var(--dat)', 14) + '</i>' : '') + '</span>'
      + (khong ? '<small>' + esc(L0) + '</small>' : '') + '</button>'; };
  const tao = (loai, ic, chu) => '<button type="button" class="lvn-mi lvt-tao" role="menuitem" tabindex="-1" data-lvt-tao="' + loai + '">'
    + icoMau(ICON[ic], 'var(--xanh-chu)', 18) + '<span>' + esc(chu) + '</span></button>';
  const nhom = (ten, h) => '<div role="group" aria-label="' + esc(ten) + '"><div class="nh" aria-hidden="true">' + esc(ten) + '</div>' + h + '</div>';
  return '<div class="lv-chon" role="menu" aria-label="' + esc(CHU_LVT.them) + '">'
    + '<div>' + nhom(CHU_LVS.man, lvtManTT().map(ma => dong({loai: 'man', ma})).join('')) + '</div>'
    + '<div>' + nhom(CHU_LVS.hd, Object.keys(LVM_HD).map(ma => dong({loai: 'hanhdong', ma})).join(''))
    + nhom(CHU_LVT.tu, tao('cauhoi', 'message-square-text', CHU_G3['3'][0]) + tao('loitat', 'corner-down-right', CHU_G3['3'][1])) + '</div></div>';
}
function lvtMo(mo) {   // mở / đóng bộ chọn; mở → tiêu điểm mục đầu chọn được; đóng → về nút Thêm mục
  if (mo && (lvtDu() || LVS.dang || !laChuTk())) return;
  LVT.chon = !!mo; lvsVe(mo ? '.lv-chon .lvn-mi:not([aria-disabled])' : '[data-lvs-them]');
}
function lvtVua() {   // CDO SOAT-T1009b (1) QĐ692 chonMuc "thấy đủ … không phải cuộn" + lv_noi.js 62 (trần 440, cuộn trong): khung cuộn đưa đáy hàng nút
  // xuống sát đáy vùng thấy rồi đặt trần = khoảng thấy phía trên bộ chọn (≤ 440) – tiêu đề nhóm, mục đầu, nút Thêm mục luôn thấy;
  // (3) CDO SOAT (3) "không ngắt dòng giữa một cụm từ": khối hẹp hơn 560 (bản vẽ) → 01 cột 320. Điện thoại: bộ chọn nằm trong dòng chảy, giữ nguyên.
  const p = document.querySelector('#ngan-linhvat .lv-chon'), ch = p && p.parentElement, kh = ch && ch.closest('.cd-than');
  if (!p || !kh || $('#app.mb')) return;
  p.classList.toggle('mot', ch.getBoundingClientRect().width < 560);
  const lech = ch.getBoundingClientRect().bottom - (kh.getBoundingClientRect().bottom - 8); if (lech) kh.scrollTop += lech;
  const tren = Math.max(kh.getBoundingClientRect().top, 0) + 8, day = p.getBoundingClientRect().bottom;
  p.style.maxHeight = Math.max(120, Math.min(440, Math.floor(day - tren))) + 'px';
}
if (typeof addEventListener === 'function') addEventListener('resize', () => { if (typeof LVT === 'object' && LVT.chon) lvtVua(); });
function lvtAn() {   // đóng bộ chọn không vẽ lại (Tab, bấm ra ngoài): tiêu điểm đi theo trình duyệt
  LVT.chon = false; const p = document.querySelector('#ngan-linhvat .lv-chon'); if (p) p.remove();
  const b = document.querySelector('#ngan-linhvat [data-lvs-them]'); if (b) b.setAttribute('aria-expanded', 'false');
}
function lvtThem(m) {   // mã gốc addItem: thêm vào cuối; màn / hành động không thêm 02 lần; không quá 30 mục
  if (lvtDu() || !m) return false;
  if ((m.loai === 'man' || m.loai === 'hanhdong') && LVS.nhap.some(x => x && x.loai === m.loai && x.ma === m.ma)) return false;
  LVS.nhap = LVS.nhap.concat([m]); LVS.bao = null; return true;
}
function lvtChon(k) {   // chọn 01 màn / hành động trong bộ chọn → dòng mới cuối danh sách, tiêu điểm vào tay nắm dòng mới
  const b = document.querySelector('#ngan-linhvat [data-lvt-chon="' + CSS.escape(String(k)) + '"]');
  if (!b || b.getAttribute('aria-disabled') === 'true') return;
  const [loai, ma] = String(k).split(':');
  if ((loai !== 'man' && loai !== 'hanhdong') || !lvtThem({loai, ma})) return;
  LVT.chon = false; lvsVe('[data-lvs-keo="' + (LVS.nhap.length - 1) + '"]');
}
function lvtManDs(them) {   // màn cho ô "Mở màn": màn nội bộ đang có ở thanh trái (+ màn của mục đang sửa)
  const c = lvmCanh(), ds = lvtManTT().filter(ma => c.man(ma));
  return them && !ds.includes(them) ? ds.concat([them]) : ds;
}
async function lvtHop(loai, i) {   // mở hộp tạo (i = -1) / sửa dòng i; lối tắt: nạp tên thư mục cho dòng "Đang chọn: …"
  if (!laChuTk() || LVS.dang || !Array.isArray(LVS.nhap) || (loai !== 'cauhoi' && loai !== 'loitat')) return;
  const x = i >= 0 ? LVS.nhap[i] : null;
  if (i >= 0 ? !x || x.loai !== loai : lvtDu()) return;
  LVT.chon = false; lvsVe();
  if (loai === 'loitat' && typeof p14NapNhom === 'function') await p14NapNhom();
  const coTen = id => typeof id === 'string' && !!(typeof p14TenNhom === 'function' && p14TenNhom(id));
  const luu = x && x.boloc && x.boloc.nhom, dang = typeof P14 === 'object' && P14 ? P14.nhom : null;
  const nhom = coTen(luu) ? luu : coTen(dang) ? dang : null;   // thư mục đã xóa → không còn ô (lưu lại thì bỏ bộ lọc)
  LVT.hop = {loai, i, nhan: x ? String(x.nhan || '') : '', chu: x ? String(x.chu || '') : '', cach: x && x.cach === 'gui' ? 'gui' : 'dien',
    man: x ? String(x.man || '') : (lvtManDs()[0] || '08'), nhom, kem: x ? !!luu && nhom === luu : true,
    ve: i >= 0 ? '[data-lvs-sua="' + i + '"]' : '[data-lvs-them]'};
  const h = lvtHopHtml(), e = $('#h-lvt');
  if (e) e.innerHTML = h; else $('#khung').insertAdjacentHTML('beforeend', '<div class="lop" id="h-lvt" hidden>' + h + '</div>');
  mo('h-lvt'); lvtDoc(); const o = $('#lvt-nhan'); if (o) o.focus();
}
function lvtHopHtml() {   // bản vẽ hopCau / hopLoi: tiêu đề · Nhãn + đếm · (Nội dung + đếm · Khi bấm trong menu) | (Mở màn · Kèm bộ lọc) · Hủy · Lưu
  const H = LVT.hop, ch = H.loai === 'cauhoi', L5 = CHU_G3['5'];
  const tieu = ch ? (H.i >= 0 ? CHU_LVT.suaCh : CHU_G3['3'][0]) : (H.i >= 0 ? CHU_LVT.suaLt : CHU_G3['3'][1]);
  let h = '<div class="hop lvt-hop" role="dialog" aria-modal="true" aria-labelledby="lvt-t"><h3 id="lvt-t">' + esc(tieu) + '</h3>'
    + '<label for="lvt-nhan">' + esc(L5[0]) + '</label><input id="lvt-nhan" class="lvt-o" type="text" autocomplete="off" value="' + esc(H.nhan)
    + '" aria-describedby="lvt-dn"><div class="lvt-dem" id="lvt-dn" data-lvt-dem="nhan"></div>';
  if (ch) h += '<label for="lvt-chu">' + esc(L5[1]) + '</label><textarea id="lvt-chu" class="lvt-o" rows="4" aria-describedby="lvt-dc">' + esc(H.chu) + '</textarea>'
    + '<div class="lvt-dem" id="lvt-dc" data-lvt-dem="chu"></div><fieldset class="lvt-r"><legend>' + esc(CHU_LVT.khiBam) + '</legend>'
    + [['dien', CHU_G3['4'][0]], ['gui', CHU_G3['4'][1]]].map(([g, t]) => '<label><input type="radio" name="lvt-cach" value="' + g + '"' + (H.cach === g ? ' checked' : '')
      + '><span>' + esc(t) + '</span></label>').join('') + '</fieldset>';
  else h += '<label for="lvt-man">' + esc(CHU_G3['6'][0]) + '</label><select id="lvt-man" class="lvt-o">'
    + lvtManDs(H.i >= 0 ? H.man : '').map(ma => '<option value="' + esc(ma) + '"' + (ma === H.man ? ' selected' : '') + '>' + esc(lvtTen(ma) || ma) + '</option>').join('') + '</select>'
    + '<div class="lvt-loc" data-lvt-loc><label class="lvt-ok"><input type="checkbox" id="lvt-kem"' + (H.kem ? ' checked' : '') + '><span>' + esc(CHU_G3['6'][1]) + '</span></label>'
    + '<div class="lvt-dc">' + esc(CHU_LVT.dangChon + ((H.nhom && p14TenNhom(H.nhom)) || '')) + '</div></div>';
  return h + '<div class="lvt-bao" role="alert" data-lvt-bao></div><div class="lvt-hn"><button type="button" class="btn btn-phu" data-lvt-huy>' + esc(CHU_P14B.huy)
    + '</button><button type="button" class="btn btn-chinh" data-lvt-luu>' + esc(CHU_LVS.luu) + '</button></div></div>';
}
function lvtMuc() {   // hộp → mục đúng khuôn máy chủ menu_linhvat.chuan_muc
  const H = LVT.hop; if (!H) return null;
  if (H.loai === 'cauhoi') return {loai: 'cauhoi', nhan: H.nhan, chu: H.chu, cach: H.cach};
  const m = {loai: 'loitat', nhan: H.nhan, man: H.man};
  if (H.man === '08' && H.nhom && H.kem) m.boloc = {nhom: H.nhom};   // CPO HOI-T1009b A
  return m;
}
function lvtLoi(m) {   // '' = lưu được; '-' = còn trống (chỉ tắt Lưu); trùng trong cùng loại như máy chủ kiem_menu (CDA 107 N3)
  if (!m || !m.nhan.trim() || (m.loai === 'cauhoi' && !m.chu.trim()) || (m.loai === 'loitat' && !/^[0-9]{2}$/.test(m.man))) return '-';
  const ds = LVS.nhap.filter((x, k) => k !== LVT.hop.i && x && x.loai === m.loai);
  if (ds.some(x => lvtNhan(x.nhan) === lvtNhan(m.nhan))) return CHU_LVT.trungNhan;
  if (m.loai === 'cauhoi' && ds.some(x => String(x.chu || '').trim() === m.chu.trim())) return CHU_LVT.trungChu;
  if (m.loai === 'loitat' && ds.some(x => x.man === m.man && lvtBoloc(x) === lvtBoloc(m))) return CHU_LVT.trungLoi;
  return '';
}
function lvtDoc() {   // đọc hộp → LVT.hop; cắt trần ký tự, bỏ ký tự điều khiển; cập nhật đếm, ô bộ lọc, báo trùng, nút Lưu
  const H = LVT.hop, q = s => document.querySelector('#h-lvt ' + s); if (!H) return;
  const doc = (o, cc, n) => { const v = lvtCat(o.value.replace(cc, ''), n); if (v !== o.value) o.value = v; return v; };
  const on = q('#lvt-nhan'), oc = q('#lvt-chu'), r = q('input[name="lvt-cach"]:checked'), s = q('#lvt-man'), k = q('#lvt-kem');
  if (on) H.nhan = doc(on, LVT_CC, LVT_NHAN);
  if (oc) H.chu = doc(oc, LVT_CC_CHU, LVT_CHU);
  if (r) H.cach = r.value === 'gui' ? 'gui' : 'dien';
  if (s) H.man = s.value;
  if (k) H.kem = k.checked;
  const dn = q('[data-lvt-dem="nhan"]'), dc = q('[data-lvt-dem="chu"]'), lc = q('[data-lvt-loc]'), b = q('[data-lvt-bao]'), l = q('[data-lvt-luu]');
  if (dn) dn.textContent = lvtDem(H.nhan) + ' / ' + LVT_NHAN;
  if (dc) dc.textContent = lvtSo(lvtDem(H.chu)) + ' / ' + lvtSo(LVT_CHU);
  if (lc) lc.hidden = !(H.man === '08' && H.nhom);
  const loi = lvtLoi(lvtMuc());
  if (b) { b.replaceChildren(); if (loi && loi !== '-') { b.innerHTML = icoMau(ICON['circle-alert'], 'var(--canh)', 16); const t = document.createElement('span'); t.textContent = loi; b.appendChild(t); } }
  if (l) l.disabled = !!loi || (H.i < 0 && lvtDu());
}
function lvtLuu() {   // Lưu trong hộp: đưa mục vào bản nháp (chưa ghi máy chủ – nút Lưu của khối, QĐ428)
  const H = LVT.hop; if (!H) return; lvtDoc();
  const m = lvtMuc(); if (lvtLoi(m)) return;
  if (H.i >= 0) {
    if (!Array.isArray(LVS.nhap) || !LVS.nhap[H.i] || LVS.nhap[H.i].loai !== m.loai) return;
    LVS.nhap = LVS.nhap.map((x, k) => (k === H.i ? m : x)); LVS.bao = null;
  } else if (!lvtThem(m)) return;
  LVT.hop = null; dongHop(); lvsVe(H.i >= 0 ? '[data-lvs-sua="' + H.i + '"]' : '[data-lvs-keo="' + (LVS.nhap.length - 1) + '"]');
}
function lvtDong() { const H = LVT.hop; LVT.hop = null; dongHop(); if (H) lvsVe(H.ve); }   // Hủy / Esc / bấm nền: tiêu điểm về nút đã mở hộp
document.addEventListener('input', ev => { if (LVT.hop && ev.target && ev.target.closest && ev.target.closest('#h-lvt')) lvtDoc(); });
document.addEventListener('change', ev => { if (LVT.hop && ev.target && ev.target.closest && ev.target.closest('#h-lvt')) lvtDoc(); });
document.addEventListener('keydown', ev => {   // đăng ký TRƯỚC bộ Esc chung (cuối tệp – bộ đó vẽ lại cả trang)
  if (ev.key === 'Escape') {
    const h = $('#h-lvt');
    if (LVT.hop && h && !h.hidden) { ev.preventDefault(); ev.stopImmediatePropagation(); lvtDong(); return; }
    if (LVT.chon && ev.target && ev.target.closest && ev.target.closest('#ngan-linhvat')) { ev.preventDefault(); ev.stopImmediatePropagation(); lvtMo(false); }
    return;
  }
  if (ev.key === 'Enter' && LVT.hop && ev.target && ev.target.id === 'lvt-nhan') { ev.preventDefault(); lvtLuu(); return; }
  const p = LVT.chon && ev.target && ev.target.closest && ev.target.closest('#ngan-linhvat .lv-chon'); if (!p) return;
  if (ev.key === 'Tab') { lvtAn(); return; }
  const ds = [...p.querySelectorAll('.lvn-mi')], i = ds.indexOf(document.activeElement), k = ev.key;
  const j = !ds.length ? -1 : k === 'ArrowDown' ? (i + 1) % ds.length : k === 'ArrowUp' ? (i - 1 + ds.length) % ds.length : k === 'Home' ? 0 : k === 'End' ? ds.length - 1 : -1;
  if (j < 0) return; ev.preventDefault(); ds[j].focus();
});
document.addEventListener('click', ev => {   // đăng ký TRƯỚC bộ bấm chung: bấm nền hộp → như Hủy; bấm ngoài bộ chọn → đóng bộ chọn
  const t = ev.target;
  if (LVT.hop && t && t.id === 'h-lvt') { ev.stopImmediatePropagation(); lvtDong(); return; }
  if (LVT.chon && t && t.closest && !t.closest('#ngan-linhvat .lv-chon') && !t.closest('[data-lvs-them]')) lvtAn();
});
// </LVSUA>
document.addEventListener('input', ev => { if (ev.target && ev.target.id === 'lv-co') lvCoKeo(ev.target); });   // T10-04: linh vật đổi cỡ ngay khi kéo (L04)
async function nutChung(t, d) {   // trả true khi đã xử lý nút của ngăn Chung
  if (d.chedo) { CHEDO.dat(d.chedo); veChung(); return true; }
  if ('c2pa' in d) { const bat = !DCG.c2pa;
    const lam = async () => { try { await api('/thongso/anh_ai_giu_dau_c2pa/gat', {bat}); DCG.c2pa = bat; } catch (e) { if (e.status) bao(cau(e.message), 'loi'); } veChung(); };
    if (bat) await lam(); else xacnhan(CHU_CG.c2paHt, cum(CHU_CG.c2paHc), CHU_CG.c2paHn, lam, 'circle-alert');   // QĐ647: chỉ hỏi khi gỡ dấu
    return true; }
  if ('tmLuu' in d || 'tmBo' in d) { const bo = 'tmBo' in d, ten = bo ? '' : ($('#tm-o').value || '').trim(), C = CHU_TM;
    moXacMinh(bo ? 'globe' : 'globe', bo ? C.boHt : C.ht, cum((bo ? C.boHc : C.hc).replace('{moi}', esc(ten)).replace('{goc}', esc(DCG.tm.goc))), bo ? C.boHn : C.hn,
      async (mk, ma) => { const kq = await api('/tenmien', {ten, matkhau: mk, ma}); DCG.tm.rieng = kq.ten || null; DCG.kiem = kq.kiem; veChung(); });
    return true; }
  if ('tmKiem' in d) { DCG.kiem = null; veChung(); try { DCG.kiem = await api('/tenmien/kiem'); } catch (e) { if (e.status) bao(cau(e.message), 'loi'); } veChung(); return true; }
  if ('mgMo' in d) { DCG.mgMo = !DCG.mgMo; DCG.mgTim = ''; veChung(); const i = $('#mg-tim'); if (i) i.focus(); return true; }
  if (d.mgChon) { DCG.mgChon = d.mgChon; DCG.mgMo = false; veChung(); return true; }
  if ('mgLuu' in d) { const tz = DCG.mgChon, ten = tenMuiNgan(tz), C = CHU_MG, [nam, thang] = DCG.mg.hom_nay.split('-'), ky = thang + '/' + nam;   // kỳ đang mở theo ngày số liệu ② (QĐ636)
    moXacMinh('circle-alert', C.ht.replace('{ten}', ten), cum(C.hc.replace('{ten}', ten)) + '<ol class="mg-l">' + C.ds.map(x => '<li>' + cum(x.replace('{ky}', ky)) + '</li>').join('') + '</ol>',
      C.hn, async (mk, ma) => { const kq = await api('/muigio', {ten: 'muigio', giatri: tz, matkhau: mk, ma}); DCG.mg.muigio = tz; DCG.mg.hom_nay = kq.hom_nay; MUI = tz; veChung(); ve(); });
    return true; }
  if ('xacminh' in d) { const l = $('#h-xacminh'), goc = t.textContent; t.classList.add('dang'); t.textContent = CHU_DN.dang;
    try { await DCG.xmLam($('#xm-mk').value, ma6(l)); l.hidden = true; }
    catch (e) { if (e.matKetNoi) bao(cau(e.message), 'loi'); else loi2Lop(l, e); xoa6(l); }
    finally { t.classList.remove('dang'); t.textContent = goc; }
    return true; }
  return false;
}
document.addEventListener('input', ev => { if (ev.target.id !== 'mg-tim') return; DCG.mgTim = ev.target.value; const ds = $('.mg-ds');
  if (ds) { const tam = document.createElement('div'); tam.innerHTML = veMgDs(); ds.replaceWith($('.mg-ds', tam)); } });

// ---- QĐ548 B, QĐ551, QĐ553, QĐ559, chữ QĐ566: chuông · âm thanh · chế độ màu ở góc phải khung; menu tài khoản; Tạm tắt
// icon Lucide (ISC) mới – QĐ566 (9): bell-off (nét bản DM lc_010.js), volume-x, megaphone (nét bản CDO Toi_Lop.js)
ICON['badge-info'] = ICON['badge-info'] || svgLucide('badge-info', ['M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z',
  '<line x1="12" x2="12" y1="16" y2="12" />', '<line x1="12" x2="12.01" y1="8" y2="8" />']);   // Lucide (ISC) 0.468.0: hộp báo loại thông tin (QĐ667)
ICON.watch = ICON.watch || svgLucide('watch', ['<circle cx="12" cy="12" r="6" />', '<polyline points="12 10 12 12 13 13" />',
  'm16.13 7.66-.81-4.05a2 2 0 0 0-2-1.61h-2.68a2 2 0 0 0-2 1.61l-.78 4.05', 'm7.88 16.36.8 4a2 2 0 0 0 2 1.61h2.72a2 2 0 0 0 2-1.61l.81-4.05']);   // Lucide (ISC) 0.468.0: tin đổi múi giờ (QĐ663)
ICON['bell-off'] = svgLucide('bell-off', ['M10.268 21a2 2 0 0 0 3.464 0', 'M17 17H4a1 1 0 0 1-.74-1.673C4.59 13.956 6 12.499 6 8a6 6 0 0 1 .258-1.742',
  'm2 2 20 20', 'M8.668 3.01A6 6 0 0 1 18 8c0 2.687.77 4.653 1.707 6.05']);
ICON['volume-x'] = svgLucide('volume-x', ['M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z',
  '<line x1="22" x2="16" y1="9" y2="15" />', '<line x1="16" x2="22" y1="9" y2="15" />']);
ICON.megaphone = svgLucide('megaphone', ['m3 11 18-5v12L3 14v-3z', 'M11.6 16.8a3 3 0 1 1-5.8-1.6']);
const CHU_BA = {amBat: 'Đang bật âm thanh – bấm để tắt', amTat: 'Đang tắt âm thanh – bấm để bật', cheDo: 'Chế độ màu',   // QĐ566 (2), (3)
  tamTat: 'Tạm tắt', moLai: 'Mở lại', canXl: 'Cần xử lý', thongBao: 'Thông báo', hienDoc: n => 'Hiện ' + n + ' tin đã đọc',   // QĐ566 (6)
  daiTat: 'Đang tạm tắt thông báo. Tin nghiêm trọng (sao lưu lỗi, ổ đầy) vẫn báo.', coGiMoi: 'Có gì mới', docHet: 'Đọc hết',   // QĐ566 (7)
  rong: 'Không có thông báo nào còn mở.'};
const KHOA_AM = 'igm360_amthanh';   // QĐ547: âm thanh mặc định bật, nhớ theo từng máy
const amBat = () => { try { return localStorage.getItem(KHOA_AM) !== 'tat'; } catch (e) { return true; } };
function datAm(bat) { try { if (bat) localStorage.removeItem(KHOA_AM); else localStorage.setItem(KHOA_AM, 'tat'); } catch (e) { /* máy chặn lưu */ } veBa(); }
function keuChuong() {   // tiếng báo tin mới: 02 nốt ngắn bằng Web Audio của trình duyệt (0 thư viện, 0 tệp âm thanh)
  try { const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const a = D.amCtx || (D.amCtx = new C());
    [[880, 0], [1175, .12]].forEach(([f, t]) => { const o = a.createOscillator(), g = a.createGain(); o.type = 'sine'; o.frequency.value = f;
      g.gain.setValueAtTime(.0001, a.currentTime + t); g.gain.exponentialRampToValueAtTime(.08, a.currentTime + t + .02);
      g.gain.exponentialRampToValueAtTime(.0001, a.currentTime + t + .25); o.connect(g).connect(a.destination); o.start(a.currentTime + t); o.stop(a.currentTime + t + .3); });
  } catch (e) { /* trình duyệt chặn âm thanh khi chưa bấm gì */ }
}
const icoChedo = () => ({sang: 'sun', toi: 'moon', hethong: 'monitor'})[window.CHEDO ? CHEDO.doc() : 'hethong'];
const TEN_CHEDO = {sang: 'Sáng', toi: 'Tối', hethong: 'Theo hệ thống'};   // QĐ566 (4)
function dienIco(goc) { $$('i[data-ic]', goc).forEach(i => { if (ICON[i.dataset.ic]) i.outerHTML = icoMau(ICON[i.dataset.ic], 'currentColor', +(i.dataset.co || 18)); }); }
function veBa() {
  const so = D.tbSoMoi || 0, tat = !!D.tbTamTat, c = $('[data-chuong]'), am = amBat();
  if (c) { c.classList.toggle('tat', tat);
    c.innerHTML = icoMau(ICON[tat ? 'bell-off' : 'bell'], 'currentColor', 20) + (tat ? CHU_BA.tamTat : '')
      + (so ? '<span class="so' + (D.tbCoDo ? ' do' : '') + '">' + (so > 99 ? '99+' : soVN(so)) + '</span>' : ''); }   // QĐ553 (2): tối đa "99+"
  const a = $('.vi-tri [data-amthanh]'); if (a) { a.innerHTML = icoMau(ICON[am ? 'volume-2' : 'volume-x'], 'currentColor', 20); a.title = am ? CHU_BA.amBat : CHU_BA.amTat; a.setAttribute('aria-label', a.title); }
  const m = $('.vi-tri > [data-chedonut]'); if (m) m.innerHTML = icoMau(ICON[icoChedo()], 'currentColor', 20);
  const t = $('.vi-tri > [data-tk]'); if (t && !t.firstChild) t.innerHTML = icoMau(ICON['user-round'], 'currentColor', 20);
  const ta = $('#tk-am'); if (ta) ta.innerHTML = '<span class="tl-cong' + (am ? ' bat' : '') + '" role="switch" aria-checked="' + am + '"></span>';
  const tc = $('#tk-chedo'); if (tc && window.CHEDO) tc.textContent = TEN_CHEDO[CHEDO.doc()];
  const tb = $('#tk-ban'); if (tb) tb.textContent = D.tbBan || '';
}
function veCheDoTha() {
  const c = window.CHEDO ? CHEDO.doc() : 'hethong';
  $('#tha-chedo').innerHTML = [['sang', 'sun'], ['toi', 'moon'], ['hethong', 'monitor']].map(([k, ic]) => '<button class="tha-muc' + (k === c ? ' on' : '')
    + '" role="menuitemradio" aria-checked="' + (k === c) + '" data-cdmau="' + k + '">' + icoMau(ICON[ic], 'currentColor', 18) + '<span class="f1">' + TEN_CHEDO[k] + '</span>'
    + (k === c ? icoMau(ICON.check, 'var(--xanh-chu)', 16) : '') + '</button>').join('');
}
// <COTHT> 0.10.1 P3 – kéo độ rộng, thu gọn cột hội thoại (QĐ426, QĐ427, QĐ672; Quychuan dòng 418; phiếu PD10, PD11; CDA SOAT-PD0101:
// khóa trình duyệt kiểu igm360_<tên>, giá trị hỏng / rỗng về mặc định). Trạng thái đặt trên #p08, không trên #app (ve() ghi đè lớp #app – G09).
const CHU_COT = {thu: 'Thu gọn cột', mo: 'Mở lại cột',   // QĐ686 (anh "C nhé"): nút panel-left-close / panel-left-open ở dải 56 px
  keo: 'Kéo đổi độ rộng danh sách',   // đã duyệt QĐ455 (bảng chữ TK-CHAT dòng 19)
  tim: 'Tìm cuộc trò chuyện cũ'};   // QĐ687 (anh "A. 03 nút"): nút tìm ở dải – mở lại cột + con trỏ vào ô tìm
const KHOA_COT = 'igm360_tc_cot', KHOA_THU = 'igm360_tc_thu', COT_MD = 260, COT_MIN = 240, COT_MAX = 420, KHE_COT = 8, KHUNG_MIN = 480, DAI_LV = 36;
// T10-02 (QĐ456, QĐ765): khung chat chừa thêm dải 36 px cho linh vật nép (DAI_LV) – 1024 (.tc 768): trần 768 − 08 − 480 − 36 = 244
const tranCot = khung => Math.max(COT_MIN, Math.min(COT_MAX, khung - KHE_COT - KHUNG_MIN - DAI_LV));
const COT_HEP = COT_MIN + KHE_COT + KHUNG_MIN + DAI_LV;   // 0.11.0 P18 T9-07 QĐ764, QĐ765: .tc dưới 764 (cửa sổ 769–1019) thì đủ 03 cột khung < 480 (QĐ714)
const kepCot = (w, khung) => { const t = tranCot(khung), s = w === null || w === undefined ? '' : String(w).trim(), n = Number(s);
  return s === '' || !Number.isFinite(n) ? Math.min(COT_MD, t) : Math.round(Math.max(COT_MIN, Math.min(t, n))); };
const docCot = () => { try { return localStorage.getItem(KHOA_COT); } catch (e) { return null; } };
const luuCot = w => { try { localStorage.setItem(KHOA_COT, String(w)); } catch (e) { /* máy chặn lưu: lần sau dùng mặc định */ } };
const docThu = () => { try { return localStorage.getItem(KHOA_THU) === '1'; } catch (e) { return false; } };   // giá trị lạ: coi là mở
// QĐ716 (0.11.0 PD117 (10); CDA QD716-DL): người dùng tự bấm thu / mở = lựa chọn mới → ghi khóa như cũ + bỏ cờ trang S.thuTam
function datThu(thu, p) { S.thuTam = false; S.cotMoTay = !thu; try { localStorage.setItem(KHOA_THU, thu ? '1' : '0'); } catch (e) { /* máy chặn lưu */ } if (p) p.classList.toggle('thu-cot', thu); }
function veCot(w) {   // áp độ rộng (đã kẹp) + trạng thái thu gọn lên #p08; điện thoại không áp
  const p = $('#p08'), tc = p && p.querySelector('.tc'); if (!tc || S.xem === 'mb') return null;
  const k = kepCot(w === undefined ? docCot() : w, tc.clientWidth); p.style.setProperty('--tc-cot', k + 'px');
  const v = p.querySelector('.tc-vach'); if (v) { v.setAttribute('aria-valuenow', k); v.setAttribute('aria-valuemax', tranCot(tc.clientWidth)); }
  // 0.11.0 P18 T9-07 QĐ764 (CDA phiếu 23 mục 80.2): khổ hẹp tính lại mỗi lần vẽ, từ bề rộng .tc (cả 03 cột – không đổi khi thu), 0 khóa
  // lưu mới, không dùng S.thuTam; clientWidth 0 (trang ẩn) bỏ qua; người dùng tự mở (S.cotMoTay, cờ trang) thắng tự thu (QĐ716 (b)); qua
  // khổ rộng thì xóa cờ tự mở (ca 80.3 D2).
  const r = tc.clientWidth, hep = r > 0 && r < COT_HEP; if (r >= COT_HEP) S.cotMoTay = false;
  p.classList.toggle('thu-cot', docThu() || !!S.thuTam || (hep && !S.cotMoTay)); return k; }   // QĐ716: khung xem đang mở → cột tự thu (cờ trang, KHÔNG ghi khóa)
function ganChuCot() {
  [['[data-tc-thu]', CHU_COT.thu], ['[data-tc-mo]', CHU_COT.mo], ['[data-tc-timdai]', CHU_COT.tim], ['#p08 .tc-vach', CHU_COT.keo]].forEach(([q, c]) => {
    const e = $(q); if (e) { e.setAttribute('aria-label', c); e.setAttribute('title', c); } }); }
// 0.11.0 PD117 (QĐ714, C13 cách A – CPO CUA0-P19P20-DONGY): mã kéo 0.10.1 tách thành 01 hàm dùng chung, gọi 02 lần (cột hội thoại ở
// đây, khung xem ở khối <XT>). o = {chon, dau: +1 kéo phải thì rộng thêm / −1 kéo phải thì hẹp lại, rong() bề rộng lúc bắt đầu,
// ap(w) áp + trả bề rộng đã kẹp (null = không áp), luu(w), md() bề rộng nhấp đúp, thu (chỉ khung xem – QĐ715, PD118):
// {duoi, mo(bat), chay()} – thả khi bề rộng thô dưới `duoi` thì gọi chay() thay vì lưu}. Pointer + setPointerCapture: chuột đi qua
// iframe không mất sự kiện; lớp xt-keo trên body tắt nhận chuột của iframe trong lúc kéo. Phím ← / → 16 px, nhấp đúp KHÔNG gọi thu.
function ganVach(o) { let k = null; const trung = ev => ev.target && ev.target.closest && ev.target.closest(o.chon), tho = ev => k.w + o.dau * (ev.clientX - k.x);
  document.addEventListener('pointerdown', ev => { const v = trung(ev); if (!v || S.xem === 'mb') return;
    k = {x: ev.clientX, w: o.rong(), v, sap: false}; v.classList.add('keo'); document.body.classList.add('xt-keo'); v.setPointerCapture(ev.pointerId); ev.preventDefault(); });
  document.addEventListener('pointermove', ev => { if (!k) return; const r = tho(ev);
    if (o.thu && (r < o.thu.duoi) !== k.sap) { k.sap = !k.sap; o.thu.mo(k.sap); } o.ap(r); });
  document.addEventListener('pointerup', ev => { if (!k) return; const r = tho(ev), v = k.v, sap = !!o.thu && r < o.thu.duoi; k = null;
    v.classList.remove('keo'); document.body.classList.remove('xt-keo'); if (sap) { o.thu.mo(false); o.thu.chay(); return; }
    const w = o.ap(r); if (w) o.luu(w); });
  document.addEventListener('dblclick', ev => { if (!trung(ev)) return; const w = o.ap(o.md()); if (w) o.luu(w); });
  document.addEventListener('keydown', ev => { if (!trung(ev) || !/^Arrow(Left|Right)$/.test(ev.key)) return;
    ev.preventDefault(); const w = o.ap(o.rong() + o.dau * (ev.key === 'ArrowLeft' ? -16 : 16)); if (w) o.luu(w); }); }
ganVach({chon: '#p08 .tc-vach', dau: 1, rong: () => $('#p08 .tc-trai').getBoundingClientRect().width, ap: veCot, luu: luuCot, md: () => COT_MD});
window.addEventListener('resize', () => { if (S.trang === '08') veCot(); });
// </COTHT>
// <XT> 0.11.0 P19 – khung xem trang web AI tạo, cách ly (PD84 – QĐ710 cách A; CDA PTD-22 5.2–5.5; CPO PT-QD710-CHOT) trong 01 khối liền
// với vùng tin, đường ngăn kéo được (PD117 – QĐ714, dùng chung ganVach của <COTHT>, C13 cách A), tự đóng khi kéo quá hẹp (PD118 –
// QĐ715), cột hội thoại tự thu khi mở (QĐ716). Số theo VE-QD714 / VE-QD716 (CDO 5.427–5.432; C14): cuộc tối thiểu 480 (KHUNG_MIN),
// khung xem tối thiểu 400, vùng kéo 8, mặc định 55% khối (không quá tối đa = khối − 8 − 480); khối < 888 → khung xem phủ cả khối +
// X09, 0 đường ngăn (xét bề rộng khối thật – CPO QD716-PHIEU-NHAN); điện thoại mở toàn màn; cảm ứng 0 tay kéo.
// Khung: iframe sandbox ĐÚNG 01 giá trị "allow-scripts" (không cùng nguồn: trang không đọc được phiên, khóa trình duyệt), nguồn A37;
// .svg hiện bằng <img> (ảnh SVG trong thẻ ảnh không chạy mã – H1). H4: khung tải lần 02 trở đi (trang tự chuyển) → gỡ khung, X06
// hiện TRONG khung (giữ đầu khung + Tải về), không hộp báo nổi. Khóa `igm360_tc_xem_rong`: 01 số px, chỉ ghi khi khung đang mở và
// bề rộng ≥ 400 (CDA QD715-DL); tự đóng không ghi đè. Cờ trang S.thuTam: KHÔNG ghi `igm360_tc_thu` (CDA QD716-DL).
const XT_MIN = 400, XT_VACH = 8, XT_TL = 0.55, XT_THU = XT_MIN - 60, XT_CHIA = KHUNG_MIN + XT_VACH + XT_MIN, KHOA_XT = 'igm360_tc_xem_rong';
const XT_TRAN = 5 * 1024 * 1024, XT_DUOI = ['.html', '.htm', '.svg'];   // H6: 5 MB / tệp xem (số đề xuất PTD-22 5.4) – lớn hơn chỉ tải về
var XT = null;   // var: ve() (đầu tệp) đọc được trước dòng này khi khởi động – khung đang mở: {ht, tin, so, ten, el, than, khung (iframe), vach, rong, muon, tai}
const duoiTep = t => ((/\.[^./\\]+$/.exec(String(t || '')) || [''])[0]).toLowerCase();   // đuôi cuối, chữ thường (DUOI-HOA)
const laTrangWeb = t => XT_DUOI.includes(duoiTep(t));
const duongXt = (loai, tin, so) => '/api/trochuyen/tin/' + encodeURIComponent(tin) + '/' + loai + '/' + encodeURIComponent(so);   // A36 'tep', A37 'xem'
const xtToiDa = khoi => khoi - XT_VACH - KHUNG_MIN;
const xtMd = khoi => Math.min(xtToiDa(khoi), Math.max(XT_MIN, Math.round(khoi * XT_TL)));
const xtKep = (w, khoi) => Math.round(Math.max(XT_MIN, Math.min(xtToiDa(khoi), Number(w))));
const docXem = () => { try { const s = String(localStorage.getItem(KHOA_XT) ?? '').trim(); return /^\d+$/.test(s) && Number(s) >= XT_MIN ? Number(s) : null; }
  catch (e) { return null; } };   // giá trị lạ / < 400 / máy chặn lưu → mặc định
const luuXem = w => { try { localStorage.setItem(KHOA_XT, String(Math.round(w))); } catch (e) { /* máy chặn lưu: lần sau dùng mặc định */ } };
function veXem(w) {   // chia đôi (--xt-rong đã kẹp) hay phủ cả khối; trả bề rộng đã áp, null khi phủ
  const p = $('#p08'), g = p && p.querySelector('.tc-giua'); if (!XT || !g) return null;
  const khoi = g.clientWidth, phu = S.xem === 'mb' || khoi < XT_CHIA; p.classList.toggle('xt-phu', phu); p.classList.toggle('xt-chia', !phu);
  if (phu) return null;
  const r = w === undefined || w === null || !Number.isFinite(Number(w)) ? xtMd(khoi) : xtKep(w, khoi); p.style.setProperty('--xt-rong', r + 'px'); XT.rong = r;
  if (XT.vach) { XT.vach.setAttribute('aria-valuenow', r); XT.vach.setAttribute('aria-valuemax', xtToiDa(khoi)); }
  return r; }
function moXem(tin, so, ten) {   // nút Xem ở chip tệp (X01)
  const p = $('#p08'), g = p && p.querySelector('.tc-giua'); if (!g) return; if (XT) dongXem(true);
  const C = CHU_XD, mb = S.xem === 'mb', cam = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches, svg = duoiTep(ten) === '.svg';
  const tai = '<a class="' + (mb ? 'xt-tron' : 'btn btn-phu xt-tai') + '" href="' + esc(duongXt('tep', tin, so)) + '" download' + (mb ? ' aria-label="' + esc(xh(C.tai)) + '" title="' + esc(xh(C.tai)) + '"' : '') + '>'
    + icoMau(ICON.download, 'var(--chu)', mb ? 20 : 16) + (mb ? '' : xdDien(C.tai)) + '</a>';
  const nut = (nhan, ic, lop) => '<button class="xt-tron' + (lop ? ' ' + lop : '') + '" data-xt-dong aria-label="' + esc(xh(nhan)) + '" title="' + esc(xh(nhan)) + '">' + icoMau(ICON[ic], 'var(--chu)', 20) + '</button>';
  const k = document.createElement('section'); k.className = 'xt-khung'; k.setAttribute('aria-label', ten);
  k.innerHTML = '<div class="xt-dau">' + (mb ? nut(C.quay_lai, 'chevron-left') : nut(C.ve_cuoc, 'chevron-left', 'xt-lai')) + icoMau(ICON.globe, 'var(--xanh-chu)', 18)
    + '<span class="xt-ten">' + esc(ten) + '</span>' + (mb ? '' : '<span class="xt-loai">' + xdDien(C.loai_web) + '</span>') + '<span class="xt-cach"></span>'
    + tai + (mb ? '' : nut(C.dong, 'x')) + '</div><div class="xt-ghi">' + xdDien(C.ghi_xem) + '</div>';
  const than = document.createElement('div'); than.className = 'xt-than'; k.appendChild(than);
  const f = document.createElement(svg ? 'img' : 'iframe');
  if (svg) { f.className = 'xt-anh'; f.setAttribute('alt', ten); }
  else { f.setAttribute('sandbox', 'allow-scripts'); f.setAttribute('referrerpolicy', 'no-referrer'); f.setAttribute('title', ten);   // PTD-22 5.3 – đặt trước nguồn
    f.addEventListener('load', () => { if (XT && XT.khung === f && ++XT.tai >= 2) goKhung(); }); }   // H4
  f.setAttribute('src', duongXt('xem', tin, so)); than.appendChild(f);
  let v = null;
  if (!mb && !cam) { v = document.createElement('div'); v.className = 'xt-vach'; v.setAttribute('role', 'separator'); v.setAttribute('aria-orientation', 'vertical');
    v.setAttribute('tabindex', '0'); v.setAttribute('aria-label', xh(C.keo)); v.setAttribute('title', xh(C.keo_re)); v.setAttribute('aria-valuemin', XT_MIN);
    v.innerHTML = '<span class="xt-goi">' + xdDien(C.tha_dong) + '</span>'; g.appendChild(v); }
  g.appendChild(k);
  XT = {ht: D.htId, tin, so, ten, el: k, than, khung: svg ? null : f, vach: v, rong: null, muon: docXem(), tai: 0};
  p.classList.add('xt-mo'); if (!mb) { S.thuTam = true; veCot(); }   // QĐ716: cột tự thu (cờ trang), khối rộng ra trước khi tính
  veXem(XT.muon); }
function goKhung() {   // H4: trang tự chuyển → gỡ khung, X06 trong thân khung (icon circle-slash – I4 TẠM)
  if (!XT || !XT.than) return; XT.khung = null; const C = CHU_XD;
  XT.than.innerHTML = '<div class="xt-go">' + icoMau(ICON['circle-slash'], 'var(--phu)', 32) + '<div class="xt-go-tieude">' + xdDien(C.go_tieude) + '</div>'
    + '<div class="xt-go-dong">' + xdDien(C.go_dong) + '</div></div>'; }
function dongXem(thay) {   // 01 hàm đóng: nút ✕ / ‹ (X04, X09) và tự đóng QĐ715; `thay` = mở tệp khác ngay sau (giữ cột thu)
  if (!XT) return; const p = $('#p08'); XT.el.remove(); if (XT.vach) XT.vach.remove(); XT = null;
  if (p) { p.classList.remove('xt-mo', 'xt-phu', 'xt-chia'); p.style.removeProperty('--xt-rong'); }
  if (!thay) { S.thuTam = typeof KHN === 'object' && !!KHN.ma; veCot(); } }   // QĐ716: bỏ cờ, ĐỌC LẠI igm360_tc_thu; ngăn thư mục M9 còn mở → giữ thu (QĐ842)
ganVach({chon: '#p08 .xt-vach', dau: -1, rong: () => (XT && XT.rong) || XT_MIN, ap: w => veXem(w), md: () => null,
  luu: w => { if (XT && w >= XT_MIN) { XT.muon = w; luuXem(w); } },
  thu: {duoi: XT_THU, mo: b => { if (XT) { XT.el.classList.toggle('xt-dang-thu', b); if (XT.vach) XT.vach.classList.toggle('xt-sap', b); } }, chay: () => dongXem()}});
window.addEventListener('resize', () => { if (XT) veXem(XT.muon); });
// </XT>
// 0.10.1 PD27 (QĐ684; QĐ579 + bổ sung; bản vẽ F10): máy tính – dòng ghi chú chân khối (dòng giai đoạn .gd-dong cuối ngăn) lên dải 52 ở đáy
// khối chi tiết, khối menu dải trống (CSS); ngăn không có ghi chú (Chung, Cập nhật, Két khóa) không dải. Điện thoại giữ như cũ.
function datChanCd() {
  const p = $('#p09'), d = $('#cd-chan'); if (!p || !d) return;
  const g = S.xem !== 'mb' && S.trang === '09' ? [...$$('#p09 .cd-than .gd-dong')].filter(x => !x.closest('[hidden]')).pop() : null;
  $$('#p09 .cd-than .gd-dong.o-chan').forEach(x => { if (x !== g) x.classList.remove('o-chan'); }); if (g) g.classList.add('o-chan');   // QA C05: chỉ ẩn dòng đưa xuống dải
  d.innerHTML = g ? g.innerHTML : ''; p.classList.toggle('co-chan', !!g);
}
{ const t = $('#p09 .cd-than'); if (t) new MutationObserver(datChanCd).observe(t, {childList: true, subtree: true, attributes: true, attributeFilter: ['hidden']}); }
dienIco(document); veBa(); ganChuCot();

// ---- Màn 09 ngăn Két khóa (bản DM-03NGAN-0100; QĐ661: 1440 bảng, 1024 và 390 hàng gọn + nút ⋯ mở Đổi / Xóa; chữ bản GĐ 1 màn 09, QĐ297)
ICON.ellipsis = ICON.ellipsis || svgLucide('ellipsis', ['<circle cx="12" cy="12" r="1" />', '<circle cx="19" cy="12" r="1" />', '<circle cx="5" cy="12" r="1" />']);   // Lucide (ISC): nút ⋯
const CHU_KK = {tong: (n, h, s) => hai(n) + ' khóa · ' + hai(h) + ' hết\u00a0hạn · ' + hai(s) + ' sắp\u00a0hết\u00a0hạn',
  ghi: n => 'Khóa được mã hóa, AI không đọc được. Màn này chỉ hiện 04 ký tự cuối. Báo trước <b>' + hai(n) + ' ngày</b> khi khóa sắp hết hạn, đổi số ngày ở ngăn Thông số.',
  cot: ['Dịch vụ · dùng cho', 'Khóa', 'Hạn', 'Dùng lần cuối', 'Trạng thái'], dung: 'Đang dùng', sap: 'Sắp hết hạn', het: 'Hết hạn',
  con: n => 'Còn ' + hai(n) + ' ngày', khongHan: 'Không đặt hạn', doi: 'Đổi', xoa: 'Xóa', them: 'Đổi, Xóa', chung: 'Dùng chung',
  doiT: t => 'Đổi khóa · ' + t, khoa: 'Khóa', han: 'Hạn (nếu có)', luuGhi: 'Lưu xong, khóa được mã hóa và chỉ hiện 04 ký tự cuối.', luu: 'Lưu khóa',
  daLuu: 'Đã lưu khóa. Màn chỉ hiện 04 ký tự cuối.', xoaT: t => 'Xóa khóa ' + t + '?', xoaN: 'Xóa khóa', daXoa: 'Đã xóa khóa.',
  xoaC: 'Nguồn đang dùng khóa này sẽ ngừng lấy số cho tới khi có khóa mới. Xóa rồi không lấy lại được.', rong: 'Chưa có khóa nào trong két.'};   // rong: QĐ670 (anh duyệt)
async function napKetKhoa() { D.kk = await api('/kekhoa'); veKetKhoa(); }
function veKetKhoa() {
  const g = $('#ngan-ketkhoa'); if (!g || !D.kk) return; const k = D.kk, C = CHU_KK, dem = k.dem || {};
  const sap = dem.saphet || 0, het = dem.hethan || 0, dung = (dem.dung || 0) + (dem.khong_han || 0);
  const tt = x => x.tinhtrang === 'hethan' ? ['canh', C.het] : x.tinhtrang === 'saphet' ? ['xem', C.con(Math.max(0, x.con_ngay || 0))] : ['dat', C.dung];
  const nhan = x => { const [m, t] = tt(x); return '<span class="kk-tt ' + m + '"><i></i>' + cum(t) + '</span>'; };
  const han = x => x.han ? ngay(x.han) : C.khongHan, dung1 = x => x.lan_dung_cuoi ? luc(x.lan_dung_cuoi) : '–';
  const tac = x => '<button class="btn-chu" data-kkdoi="' + esc(x.id) + '">' + icoMau(ICON.replace || ICON['refresh-cw'], 'var(--xanh-chu)', 15) + C.doi + '</button>'
    + '<button class="btn-chu do" data-kkxoa="' + esc(x.id) + '">' + icoMau(ICON['trash-2'], 'var(--canh)', 15) + C.xoa + '</button>';
  let h = '<div class="the kk-tong"><span class="kk-ic">' + icoMau(ICON.vault, 'var(--xanh-chu)', 22) + '</span><div class="f1"><b class="t16">' + cum(C.tong(k.tong, het, sap)) + '</b>'
    + '<div class="kk-thanh"><i style="flex:' + dung + ';background:var(--h-dat)"></i><i style="flex:' + sap + ';background:var(--h-xem)"></i><i style="flex:' + het + ';background:var(--h-canh)"></i></div>'
    + '<div class="kk-chu"><span><i style="background:var(--h-dat)"></i>' + C.dung + '</span><span><i style="background:var(--h-xem)"></i>' + C.sap + '</span><span><i style="background:var(--h-canh)"></i>' + C.het + '</span></div></div></div>'
    + '<div class="dong t13 kk-ghi">' + icoMau(ICON['lock-keyhole'] || ICON.lock, 'var(--dat)', 15) + '<span>' + C.ghi(k.songay_baotruoc) + '</span></div>';
  if (!k.ds.length) h += '<div class="the cho-dung"><div class="phu">' + C.rong + '</div></div>';
  else h += '<div class="kk-bang"><div class="kk-h kk-dau">' + C.cot.map(x => '<span>' + x + '</span>').join('') + '<span></span></div>'
    + k.ds.map(x => '<div class="kk-h"><span class="kk-ten"><b>' + esc(x.ten) + '</b><span class="t12 phu">' + C.chung + '</span></span><span class="so">•••• ' + esc(x.kytu_cuoi || '') + '</span>'
      + '<span class="nw" data-l="' + C.cot[2] + '">' + esc(han(x)) + '</span><span class="nw" data-l="' + C.cot[3] + '">' + esc(dung1(x)) + '</span><span>' + nhan(x) + '</span>'
      + '<span class="phai kk-tac">' + tac(x) + '</span><button class="nut-ico kk-ba" data-kkba="' + esc(x.id) + '" aria-label="' + C.them + '" title="' + C.them + '">' + icoMau(ICON.ellipsis || ICON['more-horizontal'] || '', 'var(--phu)', 18) + '</button></div>').join('') + '</div>';
  g.innerHTML = h;
}
function moDoiKhoa(id) {
  const x = D.kk.ds.find(k => k.id === id); if (!x) return; const C = CHU_KK;
  if (!$('#h-kkdoi')) $('#h-them').insertAdjacentHTML('afterend', '<div class="lop" id="h-kkdoi" hidden><div class="hop"><div class="hop-dau">' + icoMau(ICON['key-round'], 'var(--xanh-chu)', 20)
    + '<b class="f1 t16" data-tieu></b><button class="nut-ico" data-dong aria-label="Đóng">' + icoMau(ICON.x, 'var(--phu)', 18) + '</button></div><div class="hop-than">'
    + '<label class="tm-l">' + C.khoa + '<span class="o-nhap cg-onhap"><input id="kk-gt" autocomplete="off" spellcheck="false"></span></label>'
    + '<label class="tm-l xm-l">' + C.han + '<span class="o-nhap cg-onhap"><input id="kk-han" type="date"></span></label><div class="t12 phu" style="margin-top:10px">' + C.luuGhi + '</div></div>'
    + '<div class="hop-chan"><button class="btn btn-phu" data-dong>Hủy</button><button class="btn btn-chinh" data-kkluu>' + C.luu + '</button></div></div></div>');
  $('#h-kkdoi [data-tieu]').textContent = C.doiT(x.ten); $('#kk-gt').value = ''; $('#kk-han').value = x.han ? String(x.han).split('T')[0] : ''; D.kkDoi = id; mo('h-kkdoi'); $('#kk-gt').focus();
}
async function nutKetKhoa(t, d) {
  if (d.kkdoi) { dongTha(); moDoiKhoa(d.kkdoi); return true; }
  if (d.kkxoa) { dongTha(); const x = D.kk.ds.find(k => k.id === d.kkxoa); if (!x) return true;
    xacnhan(CHU_KK.xoaT(x.ten), cum(CHU_KK.xoaC), CHU_KK.xoaN, async () => { try { await api('/kekhoa/' + encodeURIComponent(x.id) + '/xoa', {}); bao(CHU_KK.daXoa, 'xong'); }
      catch (e) { if (e.status) bao(cau(e.message), 'loi'); } await napKetKhoa(); }, 'trash-2'); return true; }
  if ('kkluu' in d) { const gt = $('#kk-gt').value.trim(); if (!gt) { $('#kk-gt').focus(); return true; }
    try { await api('/kekhoa/' + encodeURIComponent(D.kkDoi) + '/doi', {giatri: gt, han: $('#kk-han').value || null}); dongHop(); bao(CHU_KK.daLuu, 'xong'); }
    catch (e) { if (e.status) bao(cau(e.message), 'loi'); } $('#kk-gt').value = ''; await napKetKhoa(); return true; }
  if (d.kkba) { const e = $('#tha-kk') || (() => { $('#khung').insertAdjacentHTML('beforeend', '<div class="tha tha-kk" id="tha-kk" hidden role="menu"></div>'); return $('#tha-kk'); })();
    const v = e.hidden; dongTha(); e.innerHTML = '<button class="tha-muc" data-kkdoi="' + esc(d.kkba) + '">' + icoMau(ICON.replace || ICON['refresh-cw'], 'currentColor', 16) + CHU_KK.doi + '</button>'
      + '<button class="tha-muc do-chu" data-kkxoa="' + esc(d.kkba) + '">' + icoMau(ICON['trash-2'], 'var(--canh)', 16) + CHU_KK.xoa + '</button>';
    e.hidden = !v; const r = t.getBoundingClientRect(); e.style.position = 'fixed'; e.style['top'] = Math.round(r.bottom + 4) + 'px'; e.style['left'] = Math.round(Math.max(8, r.right - 180)) + 'px'; return true; }
  return false;
}

// ---- Màn 09 ngăn Thông báo (bản DM-CAIDAT-010 15.Caidat_Mucdung_Thongbao; QĐ553 (5) bật / tắt theo loại, 08 loại đỏ luôn báo;
// QĐ664 Cập nhật xong; QĐ665 02 lớp đang tắt có công tắc; chữ QĐ666 dòng 14, 15, 17). Tên nhóm = tên mức chuông đã dùng.
ICON['package-check'] = ICON['package-check'] || svgLucide('package-check', ['m16 16 2 2 4-4',
  'M21 10V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l2-1.14', 'm7.5 4.27 9 5.15',
  '<polyline points="3.29 7 12 12 20.71 7" />', '<line x1="12" x2="12" y1="22" y2="12" />']);   // Lucide (ISC) 0.468.0: tin Cập nhật xong (QĐ664)
const CHU_TBL = {dem: (n, k) => hai(n) + ' loại' + (k ? ' · ' + hai(k) + ' đang tắt' : ''), luon: 'Luôn báo', chan: 'Từ GĐ 2: Chỉ số vượt ngưỡng.',
  nhom: {do: 'Cần xử lý ngay', xem: 'Sắp tới hạn', tin: 'Tin mới'},
  ten: {goi_hetphien: 'Gói AI hết phiên', khoa_hethan: 'Khóa hết hạn', madaihan_hethan: 'Mã hết hạn', saoluu_loi: 'Sao lưu lỗi',
    ocung_vuot: 'Ổ cứng quá ngưỡng', swap_vuot_nguong: 'Hoán đổi quá ngưỡng', capnhat_kiem: 'Cập nhật hỏng', quayve_loi: 'Quay về hỏng',
    hanmuc_tuan: 'Sắp hết hạn mức', khoa_saphethan: 'Khóa sắp hết hạn', madaihan_saphethan: 'Mã sắp hết hạn', drive_nen: 'Bản sao Drive lỗi',
    cli_loi: 'Công cụ AI lỗi', cli_defer_loi: 'Tạm tắt tính năng AI' /* TAM R21 */, cli_o: 'Thiếu ổ trống', cli_mang: 'Không kết nối hãng', dangnhap_2lop_tat: '02 lớp đang tắt',
    banmoi: 'Có bản mới', capnhat_xong: 'Cập nhật xong', cli_nang: 'Nâng công cụ AI', tenmien_doi: 'Đổi tên miền riêng', muigio_doi: 'Đổi múi giờ',
    hoso_vuot: 'Hồ sơ vượt mức',   // hoso_vuot: QĐ700 (F05-8)
    quytac_chung_thieu: 'Thiếu quy tắc chung', quytac_chung_vuot: 'Quy tắc vượt mức',   // PD30: TẠM – chưa có ở QĐ (tên loại chuông (07), (08)), chờ CDO
    congcu_la: 'Chặn công cụ lạ',   // PD35: F05-12 cột A – QĐ718 (anh "Duyệt cột A")
    token_truocsau: 'So token trước / sau',   // T10-14 (QĐ785): TẠM, CPO gom duyệt cuối bản
    tk_khoa: 'Tài khoản bị khóa',   // 0.12.0 T120-02: CDO Chu_0120 dòng 1 cột A (QĐ807)
    hoc_boqua: 'Sự việc bị bỏ qua'}};   // 0.12.4 T124-13 (QĐ845): T8-28 cột A (QĐ854)
async function napThongBaoCd() { D.tbl = await api('/thongbao/loai'); D.tbTamTat = !!D.tbl.tamtat; veThongBaoCd(); }   // nút Mở lại / Tạm tắt dùng trạng thái mới nhất
function veThongBaoCd() {
  const g = $('#ngan-thongbao'); if (!g || !D.tbl) return; const C = CHU_TBL, ds = D.tbl.ds;
  if (S.tab === 'thongbao') $('#cd-dem').textContent = C.dem(ds.length, ds.filter(x => x.tat).length);   // QĐ666 dòng 14
  let h = D.tbl.tamtat ? '<div class="tbl-dai" role="status">' + icoMau(ICON['bell-off'], 'var(--xem)', 20) + '<span class="f1">' + cum(CHU_BA.daiTat)
    + '</span><button class="tl-nutchu x" data-tamtat>' + CHU_BA.moLai + '</button></div>' : '';
  for (const m of ['do', 'xem', 'tin']) {
    const n = ds.filter(x => x.muc === m); if (!n.length) continue;
    h += '<div class="tbl-nhm"><span class="tbl-cham ' + m + '"></span>' + C.nhom[m] + ' · ' + hai(n.length) + '</div>'
      + n.map(x => { const ten = C.ten[x.loai] || x.loai;
        return '<div class="tbl-h' + (x.tat ? ' tat' : '') + '"><span class="cg-ic">' + icoMau(ICON[x.icon] || ICON['circle-alert'], 'var(--phu)', 16) + '</span>'
          + '<span class="f1">' + cum(ten) + '</span>' + (x.luon ? '<span class="tbl-luon">' + icoMau(ICON.lock, 'var(--phu)', 14) + C.luon + '</span>'
            : '<button class="gat-o nut-gat" data-tblgat="' + esc(x.loai) + '" role="switch" aria-checked="' + !x.tat + '" aria-label="' + esc(ten) + '">'
              + '<input type="checkbox" tabindex="-1"' + (x.tat ? '' : ' checked') + '><span class="gat"></span></button>') + '</div>'; }).join('');
  }
  g.innerHTML = h + '<div class="gd-dong">' + C.chan + '</div>';
}
async function nutThongBaoCd(t, d) {
  if (!d.tblgat) return false;
  const x = (D.tbl || {ds: []}).ds.find(k => k.loai === d.tblgat); if (!x) return true;
  try { await api('/thongbao/loai', {loai: x.loai, bat: x.tat}); } catch (e) { if (e.status) bao(cau(e.message), 'loi'); }
  await napThongBaoCd(); await demSo(); return true;
}

// ---- Màn 09 ngăn Mức dùng (bản DM-CAIDAT-010 15.Caidat_Mucdung_Thongbao, CDO 5.368 ĐẠT; QĐ564 B, QĐ416; chữ QĐ666 dòng 01–13;
// ô "Cửa sổ 05 giờ" không icon (CPO ICON-ACTIVITY); biểu đồ cột Quychuan 5.13 mẫu B2 – rê / chạm / phím ← → hiện số; số từ /api/mucdung;
// "Chưa đủ lượt để so" chỉ khi đỉnh 60 ngày = 0 (CPO NGUONG-AP); không hiện "≈ … đ" tới khi có tỷ giá (CPO MUCDUNG-TRALOI)
ICON['chart-no-axes-column'] = ICON['chart-no-axes-column'] || svgLucide('chart-no-axes-column', ['<line x1="18" x2="18" y1="20" y2="10" />',
  '<line x1="12" x2="12" y1="20" y2="4" />', '<line x1="6" x2="6" y1="20" y2="14" />']);   // Lucide (ISC) 0.468.0: ngăn Mức dùng (QĐ653)
const CHU_MDG = {hmGoi: 'Hạn mức gói', phien: 'Phiên 05 giờ', tuan: 'Tuần', do: (a, b) => 'Đo lúc ' + a + (b ? ' · đặt lại 05 giờ lúc ' + b : ''),
  cs: 'Cửa sổ 05 giờ', tok: 'token', dinhP: (p, d, k) => p + '% đỉnh 60 ngày (' + d + (k ? ', ' + k : '') + ')', chuaTran: 'Chưa đặt mức trần 05 giờ',
  tranP: (p, t) => p + '% mức trần 05 giờ ' + t, chiPhi: m => 'Chi phí AI tháng ' + m, tamTinh: 'Tạm tính',
  chiTiet: (a, b) => '= phí kỳ khai báo các gói ' + a + ' USD + khóa API ' + b + ' USD',
  hmThang: x => 'Hạn mức chi tháng: ' + (x == null ? 'Chưa đặt' : soVN(x) + ' USD'), bd1: 'Cửa sổ 05 giờ · 24 giờ qua', bd2: 'Token mỗi giờ', bd3: 'Giờ bận · 07 ngày',
  nay: 'Giờ này', truoc: 'Giờ trước', ban3: '03 giờ bận nhất', dinh: 'Đỉnh 60 ngày', tran: 'Mức trần', nguon: 'Nguồn: ', tatCa: 'Tất cả',
  ghi1Dinh: p => 'Giờ này bằng <b>' + p + '%</b> đỉnh 60 ngày', ghi1Tran: p => 'Giờ này <b>' + p + '%</b> mức trần',
  doi: 'nên dời việc nền sang giờ vắng', caoNhat: (v, h) => ' · cao nhất 24 giờ qua <b>' + v + '</b> lúc ' + h,
  ghi2: (t, v, h) => '24 giờ qua: <b>' + t + '</b> token · cao nhất <b>' + v + '</b> lúc ' + h, ghi3: (b, v) => 'Bận nhất <b>' + b + '</b> · vắng nhất ' + v,
  tip1: (h, v) => h + ' · ' + v + ' token trong 05 giờ', tip2: (h, v) => h + ' · ' + v + ' token', tip3: (h, v) => h + ' · trung bình ' + v + ' token',
  chua: 'Chưa đủ lượt để so', coLuot: n => 'Có ' + hai(n) + ' lượt AI trong 24 giờ qua', coLuotNgan: n => 'có ' + hai(n) + ' lượt',
  nganSach: 'Ngân sách', tran5: 'Mức trần 05 giờ', viDu: 'Ví dụ: 500.000', deTrong: d => 'Để trống: so với đỉnh 60 ngày' + (d ? ' (' + d + ' token)' : ''),
  luu: 'Lưu', hmThangTen: 'Hạn mức chi tháng', chuaDat: 'Chưa đặt', datTs: 'Đặt ở Thông số', daLuu: 'Đã lưu mức trần 05 giờ.',
  chan: 'Token đếm từ lượt AI chạy qua IGM360; % hạn mức gói lấy từ hãng.'};   // daLuu: QĐ670 (anh duyệt) – câu báo xong sau khi bấm Lưu
const fTok = v => !v ? '0' : v >= 1e6 ? soVN(Math.round(v / 1e5) / 10) + ' triệu' : v >= 1000 ? soVN(Math.round(v / 1000)) + ' nghìn' : soVN(v);
const fUsd = v => { const x = Math.round((v || 0) / 1e4) / 100; return x ? soVN(x) : '0'; };   // phần triệu USD → USD, tối đa 02 số lẻ
const mucMd = t => t >= .9 ? 'canh' : t >= .7 ? 'xem' : '';
const tronMd = v => { if (v <= 0) return 1; const m = Math.pow(10, Math.floor(Math.log10(v))); return Math.ceil(v * 1.1 / m) * m; };
const BD_MD = {};
function cotMd(k, vals, o) {   // biểu đồ cột B2: cả vùng là 01 ô nhận rê / chạm, 01 điểm Tab, phím ← →
  const mx = o.max, H = o.h, n = vals.length; BD_MD[k] = {vals, mx, tip: o.tip};
  return '<div class="md-vung"><div class="md-truc" style="height:' + H + 'px">' + [1, .5, 0].map(f => '<span style="top:' + ((1 - f) * 100) + '%">' + (f ? fTok(Math.round(mx * f)) : '0') + '</span>').join('') + '</div>'
    + '<div class="md-cot" style="height:' + H + 'px" data-mdcot="' + k + '" role="slider" tabindex="0" aria-label="' + esc(o.ten) + '" aria-valuemin="0" aria-valuemax="' + (n - 1)
    + '" aria-valuenow="' + (n - 1) + '" aria-valuetext="' + esc(o.tip(n - 1)) + '">' + [.5, 1].map(f => '<div class="md-luoi" style="bottom:' + (f * 100) + '%"></div>').join('')
    + (o.moc ? '<div class="md-moc" style="bottom:' + Math.min(100, o.moc / mx * 100) + '%"><span>' + o.mocTen + ' ' + fTok(o.moc) + '</span></div>' : '')
    + vals.map((v, i) => '<div class="c' + (o.cls ? o.cls(v, i) : '') + '" style="height:' + Math.max(.5, v / mx * 100) + '%"></div>').join('')
    + '<div class="md-do" hidden></div><div class="md-tip" hidden></div></div><div></div>'
    + '<div class="md-trucx">' + o.nhan.map((x, i) => '<span>' + (i % 6 === 0 || i === n - 1 ? hai(x) + 'h' : '') + '</span>').join('') + '</div></div>';
}
function roMd(el, i, an) {
  const c = BD_MD[el.dataset.mdcot], n = c.vals.length; i = Math.max(0, Math.min(n - 1, i)); el.dataset.i = i;
  el.querySelectorAll('.c').forEach((x, j) => x.classList.toggle('ro', !an && j === i));
  const d = el.querySelector('.md-do'), tp = el.querySelector('.md-tip'); d.hidden = tp.hidden = !!an; if (an) return;
  d.style['left'] = tp.style['left'] = ((i + .5) / n * 100) + '%'; tp.style['bottom'] = 'calc(' + Math.min(100, c.vals[i] / c.mx * 100) + '% + 10px)'; tp.style.marginLeft = '0';
  tp.textContent = c.tip(i); el.setAttribute('aria-valuenow', i); el.setAttribute('aria-valuetext', c.tip(i));
  const b = el.getBoundingClientRect(), r = tp.getBoundingClientRect();
  if (r.left < b.left) tp.style.marginLeft = (b.left - r.left) + 'px'; else if (r.right > b.right) tp.style.marginLeft = (b.right - r.right) + 'px';
}
function ganMd(g) {
  g.querySelectorAll('[data-mdcot]').forEach(el => {
    const n = () => BD_MD[el.dataset.mdcot].vals.length, ix = e => { const b = el.getBoundingClientRect(); return Math.floor((e.clientX - b.left) / b.width * n()); };
    el.addEventListener('pointermove', e => roMd(el, ix(e))); el.addEventListener('pointerdown', e => roMd(el, ix(e)));
    el.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && document.activeElement !== el) roMd(el, 0, 1); });
    el.addEventListener('focus', () => roMd(el, +(el.dataset.i ?? n() - 1))); el.addEventListener('blur', () => roMd(el, 0, 1));
    el.addEventListener('keydown', e => { const i = +(el.dataset.i ?? n() - 1), k = {ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: n() - 1}[e.key];
      if (k !== undefined) { roMd(el, k); e.preventDefault(); } });
  });
  const ch = g.querySelector('[data-mdnguon]'); if (ch) ch.onchange = () => { D.mdNguon = ch.value || null; napMucDung(); };
}
async function napMucDung() { D.md2 = await api('/mucdung' + (D.mdNguon ? '?nguon=' + encodeURIComponent(D.mdNguon) : ''));
  if (typeof mdTsNap === 'function') await mdTsNap();   // T10-14 (QĐ785): khối bảng trước / sau, chỉ Chủ
  veMucDung(); }
function veMucDung() {
  const g = $('#ngan-mucdung'); if (!g || !D.md2) return; const k = D.md2, C = CHU_MDG, du = k.du, h2 = i => hai(k.gio[i]) + 'h';
  const moc = k.tran || k.dinh, tl = moc ? k.cua_so / moc : 0, lop = k.tran ? mucMd(tl) : '';
  const thanh = (p, ten) => '<span class="nh">' + ten + '</span><div class="md-th"><i class="' + mucMd((p || 0) / 100) + '" style="width:' + Math.min(100, p || 0) + '%"></i></div><b>' + (p == null ? '–' : p + '%') + '</b>';
  let h = '<div class="md-o3"><div class="md-os"><div class="md-tn">' + icoMau(ICON.hourglass, 'var(--phu)', 16) + C.hmGoi + '</div>'
    + (k.goi.length ? k.goi.map(x => '<div class="md-hm"><span class="ng">' + esc(x.ten || x.ma) + '</span>' + thanh(x.tyle_5gio, C.phien) + thanh(x.tyle_tuan, C.tuan)
      + (x.do_luc ? '<span class="nh" style="grid-column:1/-1">' + C.do(gio(x.do_luc), x.datlai_5gio_luc ? gio(x.datlai_5gio_luc) : '') + '</span>' : '') + '</div>').join('') : '<div class="md-ph">–</div>')
    + '</div><div class="md-os"><div class="md-tn">' + C.cs + '</div>';
  if (!du) h += '<div class="md-so">–</div><div class="md-ph">' + C.chua + ' · ' + C.coLuotNgan(k.luot_24h) + '</div>';
  else {
    const kh = k.dinh_tu && k.dinh_den ? gio(k.dinh_tu).split(':')[0] + 'h–' + gio(k.dinh_den).split(':')[0] + 'h ' + ngay(k.dinh_tu).slice(0, 5) : '';
    h += '<div class="md-so ' + lop + '">' + fTok(k.cua_so) + '<small>' + C.tok + '</small></div><div class="md-th"><i class="' + lop + '" style="width:' + Math.min(100, tl * 100).toFixed(1) + '%"></i></div>'
      + (k.tran ? '<div class="md-ph' + (lop ? ' xem' : '') + '">' + C.tranP(Math.round(tl * 100), fTok(k.tran)) + '</div>'
        : '<div class="md-ph">' + C.dinhP(Math.round(tl * 100), fTok(k.dinh), kh) + '</div><div class="md-ph">' + C.chuaTran + '</div>');
  }
  h += '</div><div class="md-os"><div class="md-tn">' + icoMau(ICON['circle-dollar-sign'] || ICON.wallet || ICON['receipt'] || '', 'var(--phu)', 16) + C.chiPhi(k.thang) + '</div>'
    + '<div class="md-so">' + fUsd(k.tien_thang) + ' USD<span class="md-tag">' + C.tamTinh + '</span></div><div class="md-ph">' + vnd((k.tien_thang || 0) / 1e6, k.ty_gia_usd) + '</div><div class="md-ph">' + C.chiTiet(fUsd(k.phi_goi), fUsd(k.tien_api)) + '</div>'   // H11 (QĐ122): đồng Việt tham khảo lúc hiện
    + '<div class="md-ph">' + C.hmThang(k.tran_tien_thang) + '</div></div></div>';
  if (typeof mdTsHtml === 'function') h += mdTsHtml();   // T10-14: dưới 03 ô số (bản vẽ VD3_03)
  // biểu đồ 1: cửa sổ 05 giờ tại mỗi giờ
  const csMax = Math.max(...k.cs_gio), csI = k.cs_gio.indexOf(csMax);
  h += '<div class="md-bd"><div class="md-tdb"><b>' + C.bd1 + '</b>' + (du ? '<span class="r"><span class="md-cg"><i></i>' + C.nay + '</span><span class="md-cg"><i class="cu"></i>' + C.truoc + '</span></span>' : '') + '</div>'
    + (!du ? '<div class="md-chua" style="height:150px"><b>' + C.chua + '</b>' + C.coLuot(k.luot_24h) + '</div>'
      : cotMd('cs', k.cs_gio, {max: tronMd(Math.max(csMax, moc)), h: 140, ten: C.bd1, moc, mocTen: k.tran ? C.tran : C.dinh, nhan: k.gio,
        tip: i => C.tip1(h2(i), fTok(k.cs_gio[i])), cls: (v, i) => i === 23 ? (k.tran && tl >= .9 ? ' canh' : ' nay') : ''})
        + '<div class="md-ghi">' + (k.tran ? C.ghi1Tran(Math.round(tl * 100)) + (tl >= .7 ? ' · <span class="xem">' + C.doi + '</span>' : '') : C.ghi1Dinh(Math.round(tl * 100)))
        + C.caoNhat(fTok(csMax), h2(csI)) + '</div>') + '</div>';
  // biểu đồ 2 + 3: token mỗi giờ (lọc nguồn) · giờ bận 07 ngày
  const tMax = Math.max(...k.tok_gio), tI = k.tok_gio.indexOf(tMax), tong = k.tok_gio.reduce((a, b) => a + b, 0);
  const tenNg = k.nguon ? ((k.nguon_co.find(x => x.id === k.nguon) || {}).ten || k.nguon) : C.tatCa;
  h += '<div class="md-bd2"><div class="md-bd"><div class="md-tdb"><b>' + C.bd2 + '</b><span class="r"><label class="md-chon">' + C.nguon + '<select data-mdnguon aria-label="' + C.nguon.trim() + '">'
    + '<option value="">' + C.tatCa + '</option>' + k.nguon_co.map(x => '<option value="' + esc(x.id) + '"' + (x.id === k.nguon ? ' selected' : '') + '>' + esc(x.ten) + '</option>').join('')
    + '</select></label></span></div>' + (!du ? '<div class="md-chua" style="height:110px"><b>' + C.chua + '</b>' + C.coLuot(k.luot_24h) + '</div>'
      : cotMd('tok', k.tok_gio, {max: tronMd(tMax), h: 100, ten: C.bd2 + ' · ' + tenNg, nhan: k.gio, tip: i => C.tip2(h2(i), fTok(k.tok_gio[i])), cls: (v, i) => i === 23 ? ' nay' : ''})
        + '<div class="md-ghi">' + C.ghi2(fTok(tong), fTok(tMax), h2(tI)) + '</div>') + '</div>';
  const top = [...k.ban.keys()].sort((a, b) => k.ban[b] - k.ban[a]).slice(0, 3), mn = Math.min(...k.ban);
  let ds = [], cur = [];
  k.ban.forEach((v, i) => { if (v === mn) cur.push(i); else { if (cur.length > ds.length) ds = cur; cur = []; } }); if (cur.length > ds.length) ds = cur;
  const vang = ds.length > 1 ? hai(ds[0]) + 'h–' + hai(ds[ds.length - 1]) + 'h' : ds.length ? hai(ds[0]) + 'h' : '';
  h += '<div class="md-bd"><div class="md-tdb"><b>' + C.bd3 + '</b>' + (du ? '<span class="r"><span class="md-cg"><i></i>' + C.ban3 + '</span></span>' : '') + '</div>'
    + (!du ? '<div class="md-chua" style="height:110px"><b>' + C.chua + '</b>' + C.coLuot(k.luot_24h) + '</div>'
      : cotMd('ban', k.ban, {max: tronMd(Math.max(...k.ban)), h: 100, ten: C.bd3, nhan: k.ban.map((_, i) => i), tip: i => C.tip3(hai(i) + 'h', fTok(k.ban[i])), cls: (v, i) => top.includes(i) ? ' nay' : ''})
        + '<div class="md-ghi">' + C.ghi3(top.map(i => hai(i) + 'h').join(', '), vang) + '</div>') + '</div></div>';
  // khối Ngân sách: mức trần 05 giờ sửa ở đây; hạn mức chi tháng chỉ hiện số + nút sang Thông số (CDA 13.3 (1))
  h += '<div class="md-bd md-ns"><div class="md-tdb"><b>' + C.nganSach + '</b></div><div class="md-nsg"><div class="md-nsm"><label class="md-tml" for="md-tran">' + C.tran5 + '</label>'
    + '<div class="md-nsh"><span class="md-onhap"><input id="md-tran" inputmode="numeric" value="' + (k.tran ? soVN(k.tran) : '') + '" placeholder="' + C.viDu + '" aria-describedby="md-tran-g"><span class="dv">' + C.tok + '</span></span>'
    + '<button class="btn btn-chinh" data-mdluu>' + C.luu + '</button></div><div class="md-ph" id="md-tran-g">' + C.deTrong(k.dinh ? fTok(k.dinh) : '') + '</div></div>'
    + '<div class="md-nsm"><span class="md-tml">' + C.hmThangTen + '</span><div class="md-nsh">' + (k.tran_tien_thang == null ? '<span class="md-nhan">' + C.chuaDat + '</span>' : '<span class="md-so20">' + soVN(k.tran_tien_thang) + ' USD</span>')
    + '<button class="btn btn-phu" data-tab="thongso" data-nhom="AI">' + C.datTs + icoMau(ICON['circle-chevron-right'], 'var(--chu)', 16) + '</button></div></div></div></div>'
    + '<div class="gd-dong">' + C.chan + '</div>';
  g.innerHTML = h; ganMd(g); if (typeof mdTsCuon === 'function') mdTsCuon();
}
// <MDTS> 0.11.1 T10-14 – T33 (4) khối bảng token trước / sau cập nhật 0.11.0 ở Cài đặt › Mức dùng (QĐ785 C; QĐ564 "báo anh 01 lần
// bằng bảng trước / sau", không ô / chữ "tiết kiệm", không tô xanh lá / đỏ; bản vẽ CDO 125.Ve_Dot3 VD3_03; CDA phiếu 23 mục 82 cách B:
// cả 03 dòng chia số lượt trò chuyện, dòng Cộng). Chỉ Chủ đọc (máy chủ 403 với vai khác). Chữ TẠM theo cột A bản vẽ – CPO gom duyệt cuối bản.
const CHU_MDTS = {tieuDe: b => 'So token trước / sau bản\u00a0' + b, moc: (b, g, n) => 'Mốc: cập\u00a0nhật\u00a0' + b + ' lúc ' + g + '\u00a0' + n,   // TẠM VD3_03; số bản / giờ ngày dính chữ trước, "cập nhật" không ngắt (SUA-T1014, QA LOI-0111-QA-G14)
  truoc: '07 ngày trước', sau: '07 ngày sau', doi: 'Thay đổi', tc: 'Trò chuyện AI', nen: 'Việc nền', cong: 'Cộng',
  dvTc: 'token mỗi lượt', dvTcCuoc: 'token mỗi lượt trò chuyện', giam: p => 'giảm\u00a0' + p + '%', tang: p => 'tăng\u00a0' + p + '%',
  ghi: 'Token vào trung bình mỗi lượt AI chạy qua IGM360.', chuaB: n => 'Đã có ' + n + '/07 ngày sau cập nhật', chuaP: 'Đủ 07 ngày thì hiện số so.'};
const mdTsSo = v => v == null ? '–' : soVN(v);
const mdTsDoi = (a, b) => a == null || b == null || !a ? '–' : (b < a ? CHU_MDTS.giam : CHU_MDTS.tang)(Math.round(Math.abs(b - a) / a * 100));
async function mdTsNap() {   // chỉ Chủ gọi; lỗi đọc → không hiện khối (ngăn Mức dùng vẫn vẽ)
  if (typeof laChuTk !== 'function' || !laChuTk()) { D.mdTs = null; return; }
  try { D.mdTs = await api('/mucdung/truoc_sau'); } catch (e) { D.mdTs = null; } }
function mdTsHtml() {
  const k = D.mdTs; if (!k || !k.moc) return ''; const C = CHU_MDTS;
  let h = '<div class="md-bd md-ts" id="md-truocsau"><div class="md-tdb"><b>' + esc(C.tieuDe(k.ban)) + '</b><span class="r">' + esc(C.moc(k.ban, gio(k.moc), ngay(k.moc).slice(0, 5))) + '</span></div>';
  if (!k.du) return h + '<div class="md-chua" style="height:110px"><b>' + C.chuaB(hai(k.ngay_co)) + '</b>' + C.chuaP + '</div></div>';
  const t = k.truoc.moi_luot, s = k.sau.moi_luot;
  // tiêu đề cột qua cum(): khối ≤ 299 px xuống 02 dòng chỉ sau cụm "07 ngày" (CPO duyệt 18:33, SUA-T1014)
  h += '<div class="md-ts-bang" role="table"><span class="dau dau0" role="columnheader"></span><span class="dau so" role="columnheader">' + cum(C.truoc)
    + '</span><span class="dau so" role="columnheader">' + cum(C.sau) + '</span><span class="dau so" role="columnheader">' + C.doi + '</span>';
  [[C.tc, C.dvTc, 'tc'], [C.nen, C.dvTcCuoc, 'vn'], [C.cong, C.dvTcCuoc, 'cong']].forEach(([ten, dv, n], i) => { const c = i === 2 ? ' cuoi' : '';
    h += '<span class="ten' + c + '" role="rowheader">' + ten + '<small>' + dv + '</small></span><span class="so' + c + '" data-l="' + C.truoc + '">' + mdTsSo(t[n]) + '</span><span class="so' + c + '" data-l="' + C.sau + '">'
      + mdTsSo(s[n]) + '</span><span class="so' + c + '" data-l="' + C.doi + '">' + mdTsDoi(t[n], s[n]) + '</span>'; });   // data-l: khối hẹp ≤ 239 px xếp dọc
  return h + '</div><div class="md-ghi">' + C.ghi + '</div></div>'; }
function mdTsCuon() {   // tin chuông → Mức dùng: cuộn tới khối sau khi vẽ (ngăn nạp xong mới có khối)
  if (!D.mdTsCuon || typeof document === 'undefined') return; const e = document.getElementById('md-truocsau'); if (!e) return;
  D.mdTsCuon = false; e.scrollIntoView({block: 'start'}); }
// Tin chuông token_truocsau (di = mucdung): nhánh d.di của trình bấm đặt D.mdTsCuon, ngăn nạp xong mới cuộn (d.cuon setTimeout 0 chạy trước khi có khối).
// </MDTS>
async function nutMucDung(t, d) {
  if (!('mdluu' in d)) return false;
  try { await api('/mucdung/tran', {tran: $('#md-tran').value.trim()}); bao(CHU_MDG.daLuu, 'xong'); } catch (e) { if (e.status) bao(cau(e.message), 'loi'); }
  await napMucDung(); return true;
}

// <KYNANG> 0.11.0 P7 – màn 27 "Kỹ năng, quy tắc" (phiếu PD23, PD24, PD69; QĐ629 hướng B danh sách → trang chi tiết, QĐ635 mục
// riêng NĂNG LỰC, QĐ637 quyền, QĐ638–QĐ643 chữ + icon, QĐ695 mức 8.000 ở thông số, QĐ697 Ngừng / Bật lại phụ lục). Bản vẽ
// 14.Kynang_Quytac_DM Kynang_03, 04, 06–10, 12 (Kynang_11 dời GĐ 2 – QĐ637). Gọi A10–A15 (Phieudung_0110 bảng ĐƯỜNG API); khóa dữ liệu
// theo kynang.danh_sach / chi_tiet: ngay, do_dai (lõi), ngung_tu, cac_ban [{ban, ngay, dang_dung}], khinao chuỗi 03 phần "Nhãn – nội dung · …".
// PD69 (QĐ642): màn này GĐ 1 KHÔNG có dòng / nút / liên kết sang IGM360 Store – GĐ 2 thêm khi Store có gói (bài test_pd69 ghi chú).
// Hàm vẽ veDsKynang / veCtKynang thuần (trả chuỗi HTML, không đụng DOM) để bài kiểm chạy bằng node với dữ liệu giả.
// Mọi lớp mang tiền tố kn- (G12, CDO 5.401). Chữ máy chủ (tên, mô tả, mã, câu lỗi) qua esc(); chữ cố định qua cum().
// <KYNANG_CHU> 0.11.0 P7 (phiếu PD23, PD24): chữ màn 27 "Kỹ năng, quy tắc". SINH BẰNG CÔNG CỤ CHÉP CHỮ từ bảng chữ đã duyệt
// (Bangdulieu_Manhinh_GD2 màn 27) – không sửa tay; đổi chữ thì sửa bảng chữ theo QĐ rồi chạy lại công cụ. Khóa = số dòng
// (NN) của bảng chữ: (00)–(05), (20)–(22) QĐ640 · (09), (16) QĐ639 · (06)–(08), (17)–(19) QĐ641 · tên QĐ638.
// (10)–(15) là câu lỗi máy chủ gửi về (A13 422) – không chép. (19) dùng từ GĐ 2 (QĐ637).
const CHU_KN = {
  'ten': "Kỹ năng, quy tắc",
  '00': "Cách làm viết sẵn và quy tắc chung cho AI",
  '01': "Quy tắc · Kỹ năng",
  '02': "{n} tệp",
  '03': "Bản {n} · {ngày}",
  '04': "Dùng {n} lần",
  '05': "{n} / 8.000 ký tự",
  '06': ["Chưa có", "AI đang theo phần cố định"],
  '07': "Chưa có bộ quy tắc chung. AI đang trả lời theo phần cố định.",
  '08': "Bộ quy tắc chung dài {n} ký tự, vượt mức {mức} đã đặt.",
  '09': "Chưa tải lên: tệp sai khuôn",
  '16': "Sửa tệp rồi tải lại. Bản đang dùng giữ nguyên.",
  '17': "{Tên}: nội dung giống bản {n} đang dùng, không tạo bản mới.",
  '18': "Đã tải lên {Tên} – bản {n}. AI dùng từ lượt sau.",
  '19': "Chỉ tài khoản Chủ tải tệp lên, đổi bản",
  '20': "Mô tả · Khi nào dùng · Hành động · Đối tượng, mảng · Cách làm · Số lần dùng · Các bản",
  '21': "{n} / 150 ký tự · Dùng {n} lần · gần nhất {ngày giờ} · Dùng {n} lần · đã ngừng từ {ngày giờ}",
  '22': "Phụ lục: {chủ đề}"};
// Tên nút theo QĐ: QĐ623 "Tải tệp lên", "Trả về bản N"; QĐ629 "Ngừng", "Tải bản đang dùng"; QĐ697 "Bật lại" (phụ lục, kỹ năng).
const CHU_KN_NUT = {
  tai_len: "Tải tệp lên",
  ngung: "Ngừng",
  tai_ban: "Tải bản đang dùng",
  tra_ve: "Trả về bản {n}",
  bat_lai: "Bật lại"};
// </KYNANG_CHU>
// Chữ chưa có ở bảng chữ màn 27 (Bangdulieu_Manhinh_GD2): lấy theo bản vẽ, chờ CDO / CPO đối chiếu (QĐ648: dùng tên theo bản
// vẽ, đánh dấu "TẠM" ở 01 chỗ). TẠM – chưa có ở bảng chữ.
const CHU_KN_TAM = {
  qt_chung: 'Bộ quy tắc chung',   // TẠM – bản vẽ Kynang_03; Quychuan 5.17 dòng 339 (nghĩa icon scroll-text, QĐ643 ảnh 305)
  qt_hoc: 'Bản nền quy tắc học',   // TẠM – như trên
  dang_dung: 'Đang dùng'};   // TẠM – bản vẽ Kynang_04: nhãn bản đang dùng ở bảng "Các bản"
// <KYNANG_SUA> 0.11.0 P12 (PD39–PD41): chữ QĐ645 cột A (anh "Duyệt cột A", ảnh 307 – Bangdulieu_Manhinh_GD2 dòng 108), phần giao diện
// hiện; khóa = d + số dòng (NN) của bảng chữ (tránh khóa '15' trùng dạng mã màn 15 – bài PD69), chữ cái sau = vế thứ mấy. (04)–(08) "Cách sửa" do máy chủ ghép (quytac.CHU_SUA) – không chép ở đây.
const CHU_SUA = {
  'd01': "Cách sửa:",
  'd02': "Sửa tự động",
  'd02b': "Sửa tự động {n} lỗi",
  'd03': "AI viết lại mô tả",
  'd08b': "Dùng mã này",
  'd09': "AI đang viết lại mô tả… (01 lượt AI)",
  'd10': "AI chưa viết được: {lý do}. Thử lại hoặc tự sửa tệp rồi tải lại.",
  'd10b': "Thử lại",
  'd11': "Bản đề xuất đã hết hạn (quá 30 phút) và đã xóa. Tải tệp lên lại để sửa.",
  'd12': "Xem trước bản sửa",
  'd12b': "Trước",
  'd12c': "Sau",
  'd12d': "Thân và các trường khác giữ nguyên từng ký tự (máy đã so).",
  'd12e': "Bản đề xuất giữ đến {giờ} (30 phút).",
  'd13': "Bỏ bản sửa",
  'd13b': "Duyệt và tải lên",
  'd14': "Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc.",
  'd15': "Chọn mục tách ra phụ lục (máy chuyển nguyên chữ, không sửa):",
  'd15b': "Phần 2, Phần 6 luôn ở lõi – không tách",
  'd15c': "Tách ra phụ lục"};
// </KYNANG_SUA>
// TẠM – chưa có ở QĐ645 (P12-CHU, chờ CDO / CPO – QĐ648): ô Trước / Sau trống (bản vẽ Kynang_20_SuaGiup_4 "(không có)"); nhãn ẩn cho
// trình đọc màn hình (PD40 "đã thêm" / "đã bỏ"); đơn vị số ký tự của mục tách (bản vẽ Kynang_20_SuaGiup_8).
const CHU_SUA_TAM = {khong_co: '(không có)', them: 'đã thêm ', bo: 'đã bỏ ', ky_tu: '{n} ký tự',
  // PL05 cột A (CDO CHU-E3-KQ + E3b-QD vế cuối, Danhsach_Chu_Tam_0110 mục 1j) – TẠM, chờ anh (QĐ648): A45 dừng giữa chừng (CDA E3)
  pl05_dau: 'Đã tải lên {so} phụ lục trước khi dừng:',
  pl05: '{ds}. Bộ quy tắc chung giữ bản đang dùng, chưa tách mục nào – AI không thiếu quy tắc. Sửa lỗi trên rồi tải tệp lên lại – máy dùng lại phụ lục đã tải, không tạo thêm phụ lục trùng.',
  pl05_muc: '{ten} – bản {n}'};
const KN = {ds: null, ct: null, ma: null, loi: null, bao: null,   // ds: A10 · ct: A11 của mã đang mở · loi: dòng lỗi A13 (422) · bao: tin (17) / (18)
  // P12: tep = tệp vừa tải (gửi lại khi bấm sửa – máy chủ không giữ tệp sai khuôn) · tudong: số dòng máy tự sửa · tach: mục tách ra phụ lục ·
  // dx: bản đề xuất đang xem (A43) · dxCho: bản đề xuất tạo để AI viết lại (chưa xem) · ai: {dang} / {loi} · het: hết hạn · duyet: đã duyệt
  tep: null, tudong: 0, tach: null, dx: null, dxCho: null, aiViet: null, het: false, duyet: null};
const THU_TU_QT = {quytac_chung: 0, phuluc: 1, quytac_hoc: 2};
const knIc = (ten, mau, co) => ICON[ten] ? icoMau(ICON[ten], mau, co) : '';
const knNgay = iso => iso ? ngay(iso) : '';
const knNgayGio = iso => iso ? ngay(iso) + ' ' + gio(iso) : '';
const knSo = n => { const v = Number(n) || 0; return v === 0 ? '0' : soVN(v); };   // N2 (QA lượt A P7): 1–9 ghi 02 chữ số (hai qua soVN), 0 ghi '0', từ 10 giữ nguyên
// Tên hiện của 01 tệp: bộ quy tắc chung / bản nền quy tắc học theo tên cố định; phụ lục "Phụ lục: {chủ đề}" (QĐ640 (22)); kỹ năng theo `ten`
const knTen = x => x.kieu === 'quytac_chung' ? CHU_KN_TAM.qt_chung : x.kieu === 'quytac_hoc' ? CHU_KN_TAM.qt_hoc
  : x.kieu === 'phuluc' ? CHU_KN['22'].replace('{chủ đề}', String(x.chu_de || x.ten || x.ma || '')) : String(x.ten || x.ma || '');
const knNgung = x => x.trangthai === 'ngung';
// Bộ đếm "{n} / 8.000 ký tự" (QĐ640 (05)): số mức lấy từ máy chủ (A10 muc_canhbao, thông số – QĐ695); vượt → chữ cảnh báo + icon
function knBoDem(so, muc) {
  const vuot = so > muc, w = Math.max(0, Math.min(100, so / muc * 100)).toFixed(1);
  return '<span class="kn-v' + (vuot ? ' kn-canh' : '') + '"><span class="kn-mini' + (vuot ? ' kn-vuot' : '') + '"><i style="width:' + w + '%"></i></span>'
    + '<span class="kn-dem8">' + (vuot ? knIc('circle-alert', 'var(--canh)', 14) : '') + cum(CHU_KN['05'].replace('{n}', knSo(so)).replace('8.000', knSo(muc))) + '</span></span>';
}
function knHang(x, muc) {   // 01 dòng danh sách (bản vẽ Kynang_03): icon · tên + "Bản {n} · {ngày}" · cột phải
  const ic = '<span class="kn-ic30">' + knIc(x.kieu === 'kynang' ? 'graduation-cap' : 'scroll-text', 'var(--phu)', 16) + '</span>';
  let v = '';
  const so = x.do_dai ?? x.so_kytu;   // lõi: số ký tự gửi AI = len(cat_phan_gui) (G09)
  if (x.kieu === 'quytac_chung' && so != null && Number.isFinite(Number(so)) && Number(muc) > 0) v = knBoDem(Number(so), Number(muc));
  else if (knNgung(x)) v = '<span class="kn-v"><span class="kn-trang kn-ngung"><span class="kn-cham"></span>' + esc(CHU_KN_NUT.ngung) + '</span></span>';
  else if (x.so_lan_dung != null && (x.kieu === 'kynang' || x.kieu === 'phuluc')) v = '<span class="kn-v"><span>' + cum(CHU_KN['04'].replace('{n}', knSo(x.so_lan_dung))) + '</span></span>';
  const g = '<span class="kn-g">' + cum(CHU_KN['03'].replace('{n}', String(x.ban ?? '')).replace('{ngày}', knNgay(x.ngay ?? x.luc))) + '</span>';
  return '<button type="button" class="kn-hang" data-kn-ma="' + esc(x.ma) + '">' + ic + '<span class="kn-tt"><span class="kn-tn">' + esc(knTen(x)) + '</span>'
    + g + '</span>' + v + '</button>';
}
function knHangChuaCo() {   // Kynang_09 (QĐ641 (06)): chưa có bộ quy tắc chung – nhãn "Chưa có" + "AI đang theo phần cố định"; không bấm được
  return '<div class="kn-hang"><span class="kn-ic30">' + knIc('scroll-text', 'var(--phu)', 16) + '</span><span class="kn-tt"><span class="kn-tn">'
    + esc(CHU_KN_TAM.qt_chung) + '</span><span class="kn-g kn-xem">' + esc(CHU_KN['06'].join(' · ')) + '</span></span>'
    + '<span class="kn-v"><span class="kn-chip">' + esc(CHU_KN['06'][0]) + '</span></span></div>';
}
// P12 (PD39, PD41): nút nhỏ cạnh "Cách sửa:" – Sửa tự động (01 dòng máy tự sửa) · Dùng mã này (QĐ645 (08)) · chọn loại (05) · AI viết lại mô tả (03)
const knNutNho = (thuoc, chu, ic) => '<button type="button" class="kn-nut-nho" ' + thuoc + '>' + (ic ? knIc(ic, 'var(--chu)', 16) + '<span>' + esc(chu) + '</span>' : esc(chu)) + '</button>';
function knAiNut() {   // Kynang_20_SuaGiup_3 (đang chạy: (09), không bấm lần 02) · _5 (lỗi: (10) + nút "Thử lại")
  const a = KN.aiViet || {};
  if (a.dang) return '<span class="kn-ai-cho" role="status">' + knIc('loader', 'var(--xanh-chu)', 16) + '<span>' + esc(CHU_SUA['d09']) + '</span></span>';
  if (a.loi) return '<span class="kn-ai-loi" role="alert">' + knIc('circle-alert', 'var(--canh)', 16) + '<span>' + esc(a.loi) + '</span></span>' + knNutNho('data-kn-ai', CHU_SUA['d10b']);
  return knNutNho('data-kn-ai', CHU_SUA['d03'], 'brain-circuit');
}
function knDongLoi(x) {   // 01 dòng lỗi: nhãn vị trí · câu máy chủ (không lặp nhãn) · "Cách sửa: …" (QĐ645 (01) + chữ máy chủ) + nút
  const nhan = typeof x.dong === 'number' ? 'Dòng ' + x.dong : String(x.dong ?? ''); let chu = String(x.chu ?? '');
  if (nhan && chu.startsWith(nhan + ' · ')) chu = chu.slice(nhan.length + 3);
  if (!x.cach_sua) return '<li class="kn-dong-loi"><span class="kn-nhan-loi">' + esc(nhan) + '</span><span>' + esc(chu) + '</span></li>';
  let nut = '';
  if (x.sua === 'tu_dong' && (KN.tudong || 0) < 2) nut = knNutNho('data-kn-sua', CHU_SUA['d02']);
  else if (x.sua === 'dung_ma' && x.ma_de_xuat) nut = knNutNho('data-kn-dungma="' + esc(x.ma_de_xuat) + '"', CHU_SUA['d08b']);
  else if (x.sua === 'chon_kieu') nut = (x.chon || []).map(c => knNutNho('data-kn-kieu="' + esc(c.kieu) + '"', c.ten)).join('');
  else if (x.sua === 'ai') nut = knAiNut();
  return '<li class="kn-dong-loi"><span class="kn-nhan-loi">' + esc(nhan) + '</span><span class="kn-dl-nd"><span>' + esc(chu) + '</span>'
    + '<span class="kn-cs"><span>' + esc(CHU_SUA['d01'] + ' ' + x.cach_sua) + '</span>' + nut + '</span></span></li>';
}
function knKhoiLoi(loi) {   // Kynang_06 (QĐ639): tiêu đề (09) · từng dòng lỗi máy chủ gửi về (A13 422 {dong, chu, cach_sua, sua}) · ghi chú (16) · nút đóng
  const n = KN.tudong || 0, chung = n >= 2 ? knNutNho('data-kn-sua', CHU_SUA['d02b'].replace('{n}', knSo(n))) : '';   // (02) vế 2: n ≥ 02 → 01 nút chung
  return '<div class="kn-loi" role="alert">' + knIc('circle-alert', 'var(--canh)', 20) + '<div class="kn-loi-nd"><b>' + esc(CHU_KN['09']) + '</b>'
    + '<ul class="kn-ds-loi">' + loi.map(knDongLoi).join('') + '</ul>'
    + (chung ? '<span class="kn-loi-chan"><span class="kn-ghi">' + cum(CHU_KN['16']) + '</span>' + chung + '</span>' : '<span class="kn-ghi">' + cum(CHU_KN['16']) + '</span>') + '</div>'
    + '<button type="button" class="kn-x" data-kn-dong aria-label="Đóng">' + knIc('x', 'var(--phu)', 16) + '</button></div>';
}
// Chữ máy chủ → HTML so trước / sau (QĐ646, Quychuan 5.21): chữ THOÁT TRƯỚC rồi mới bọc <ins> / <del> + nhãn ẩn cho trình đọc màn hình
function knSeg(ds) {
  if (!Array.isArray(ds) || !ds.length) return '<span class="kn-ts-khong">' + esc(CHU_SUA_TAM.khong_co) + '</span>';
  return ds.map(([k, c]) => k === '+' ? '<ins><span class="chu-an">' + esc(CHU_SUA_TAM.them) + '</span>' + esc(c) + '</ins>'
    : k === '-' ? '<del><span class="chu-an">' + esc(CHU_SUA_TAM.bo) + '</span>' + esc(c) + '</del>' : esc(c)).join('');
}
function knKhoiTruocSau(dx) {   // Kynang_20_SuaGiup_4: "Xem trước bản sửa · {tên}" · bảng Trước / Sau (điện thoại: nhãn trong ô) · ghi chú (12) · Bỏ / Duyệt (13)
  let h = '<div class="kn-loi kn-ts" role="region" aria-label="' + esc(CHU_SUA['d12']) + '">' + knIc('info', 'var(--xanh-chu)', 20) + '<div class="kn-loi-nd">';
  for (const t of dx.tep || []) {
    h += '<b>' + esc(CHU_SUA['d12'] + ' · ' + knTen({kieu: t.kieu, ten: t.ten, ma: t.ma})) + '</b><div class="so-truoc-sau" role="table">'
      + '<div class="kn-ts-dau" role="row"><span role="columnheader"></span><span role="columnheader">' + esc(CHU_SUA['d12b']) + '</span><span role="columnheader">' + esc(CHU_SUA['d12c']) + '</span></div>'
      + (t.hang || []).map(r => '<div class="kn-ts-hang" role="row"><span class="kn-ts-ten" role="rowheader">' + esc(r.truong) + '</span>'
        + '<span class="kn-ts-o" role="cell"><span class="kn-ts-nhan">' + esc(CHU_SUA['d12b']) + '</span>' + knSeg(r.truoc) + '</span>'
        + '<span class="kn-ts-o" role="cell"><span class="kn-ts-nhan">' + esc(CHU_SUA['d12c']) + '</span>' + knSeg(r.sau) + '</span></div>').join('') + '</div>';
    if (t.loi && t.loi.length) h += '<ul class="kn-ds-loi">' + t.loi.map(knDongLoi).join('') + '</ul>';
  }
  const dd = KN.dxDung && KN.dxDung.ma_dx === dx.ma_dx ? KN.dxDung : null;   // E3: A45 dừng giữa chừng – dòng lỗi tệp hỏng + PL05 (các phụ lục đã lưu), trên hàng nút
  if (dd) {
    if (dd.loi.length) h += '<ul class="kn-ds-loi">' + dd.loi.map(knDongLoi).join('') + '</ul>';
    const pl = dd.da_luu.filter(x => x.kieu === 'phuluc');
    if (pl.length) h += '<div class="t13 kn-pl05">' + knIc('info', 'var(--xanh-chu)', 16) + '<span><b>' + esc(CHU_SUA_TAM.pl05_dau.replace('{so}', knSo(pl.length)))
      + '</b> ' + esc(CHU_SUA_TAM.pl05.replace('{ds}', pl.map(x => CHU_SUA_TAM.pl05_muc.replace('{ten}', knTen({kieu: 'phuluc', ten: x.ten, ma: x.ma})).replace('{n}', knSo(x.ban))).join(', '))) + '</span></div>';
  }
  const ghi = (dx.than_giu ? CHU_SUA['d12d'] + ' ' : '') + CHU_SUA['d12e'].replace('{giờ}', gio(dx.het_han));
  return h + '<span class="kn-ghi">' + esc(ghi) + '</span><div class="kn-hang-nut"><button type="button" class="btn btn-phu" data-kn-bo>' + esc(CHU_SUA['d13'])
    + '</button><button type="button" class="btn btn-chinh" data-kn-duyet' + (dx.duyet_duoc ? '' : ' disabled') + '>' + esc(CHU_SUA['d13b']) + '</button></div></div></div>';
}
function knKhoiTach(tach) {   // Kynang_20_SuaGiup_8 (QĐ645 (15); CDA 15.7 (2): chỉ lõi đã đọc trọn trong trần): ô chọn mục · ghi chú · nút Tách ra phụ lục
  const loi = ((KN.ds && KN.ds.quytac) || []).find(x => x.kieu === 'quytac_chung') || {}, so = Number(loi.do_dai ?? loi.so_kytu), muc = Number(KN.ds && KN.ds.muc_canhbao);
  const td = !KN.loi && so > muc ? '<b>' + cum(CHU_KN['08'].replace('{n}', knSo(so)).replace('{mức}', knSo(muc))) + '</b>' : '';
  return '<div class="kn-loi kn-tach" role="group">' + knIc('info', 'var(--xanh-chu)', 20) + '<div class="kn-loi-nd">' + td + '<span>' + esc(CHU_SUA['d15']) + '</span>'
    + '<ul class="kn-ds-tach">' + tach.map(x => '<li><label class="kn-tach-o"><input type="checkbox" data-kn-muc="' + esc(x.so) + '"><span>' + esc(x.ten) + '</span></label>'
      + '<span class="kn-tach-so">' + cum(CHU_SUA_TAM.ky_tu.replace('{n}', knSo(x.so_kytu))) + '</span></li>').join('') + '</ul>'
    + '<span class="kn-ghi">' + esc(CHU_SUA['d15b']) + '</span><div class="kn-hang-nut"><button type="button" class="btn btn-chinh" data-kn-tach>' + esc(CHU_SUA['d15c']) + '</button></div></div></div>';
}
const knKhoiHet = () => '<div class="kn-loi kn-het" role="status">' + knIc('info', 'var(--xanh-chu)', 20) + '<div class="kn-loi-nd"><b>' + esc(CHU_SUA['d11'])   // Kynang_20_SuaGiup_6
  + '</b><div class="kn-hang-nut kn-trai">' + knNutTai() + '</div></div></div>';
const knKhoiDuyet = b => '<div class="kn-loi kn-xong" role="status">' + knIc('circle-check', 'var(--dat)', 20) + '<div class="kn-loi-nd"><b>' + esc(b.chu || '')   // Kynang_20_SuaGiup_7: (18) + (14) + Tải bản đang dùng
  + '</b><span>' + esc(b.nhac || CHU_SUA['d14']) + '</span><div class="kn-hang-nut kn-trai"><button type="button" class="btn btn-phu" data-kn-tepma="' + esc(b.ma || '') + '">'
  + knIc('file-down', 'var(--phu)', 16) + '<span>' + esc(CHU_KN_NUT.tai_ban) + '</span></button></div></div></div>';
const knNutTai = () => '<button type="button" class="btn btn-chinh" data-kn-tai>' + knIc('hard-drive-upload', 'var(--chu-tren-nut)', 16) + '<span>' + esc(CHU_KN_NUT.tai_len) + '</span></button>';
// Danh sách (Kynang_03, 06, 09, 10): d = A10 {quytac: [...], kynang: [...], muc_canhbao}; loi = dòng lỗi A13 hoặc null
function veDsKynang(d, loi) {
  d = d || {}; const loiCo = !(d.quytac_chung && d.quytac_chung.co === false);   // A10 quytac_chung.co: lõi có / chưa có
  const qt = (d.quytac || []).filter(x => loiCo || x.kieu !== 'quytac_chung').slice().sort((a, b) => (THU_TU_QT[a.kieu] ?? 9) - (THU_TU_QT[b.kieu] ?? 9)), kn = d.kynang || [];
  const nhom = CHU_KN['01'].split(' · ');
  let h = '<div class="kn-kd"><span class="kn-ic">' + knIc('graduation-cap', 'var(--xanh-chu)', 18) + '</span><b class="kn-ten">' + esc(CHU_KN.ten) + '</b>'
    + '<span class="kn-dem">' + cum(CHU_KN['02'].replace('{n}', knSo(qt.length + kn.length))) + '</span></div><div class="kn-ds">';
  if (KN.dx) h += knKhoiTruocSau(KN.dx);   // P12: 01 khối đầu danh sách theo trạng thái (Kynang_20_SuaGiup_1–8)
  else if (KN.het) h += knKhoiHet();
  else if (KN.duyet) h += knKhoiDuyet(KN.duyet);
  else if (loi && loi.length) h += knKhoiLoi(loi);
  if (!KN.dx && !KN.het && !KN.duyet && Array.isArray(KN.tach) && KN.tach.length) h += knKhoiTach(KN.tach);
  h += '<div class="kn-nhom">' + esc(nhom[0]) + '</div>' + (qt.some(x => x.kieu === 'quytac_chung') ? '' : knHangChuaCo())
    + qt.map(x => knHang(x, d.muc_canhbao)).join('');
  h += '<div class="kn-nhom">' + esc(nhom[1]) + '</div>' + kn.map(x => knHang({...x, kieu: 'kynang'}, d.muc_canhbao)).join('');
  return h + '</div><div class="kn-chan">' + knNutTai() + '</div>';
}
// Khi nào dùng 03 phần (QĐ640 (20)): chuỗi "Hành động – … · Đối tượng – … · Cách làm – …" (khuôn khinao, quytac.KHINAO_PHAN)
// → 03 nội dung; cũng nhận mảng 03 chữ hoặc {hanh_dong, doi_tuong, cach_lam}. Không đủ 03 phần → null (hiện nguyên chuỗi).
const knKhiNao = k => { if (Array.isArray(k)) return k; if (k && typeof k === 'object') return [k.hanh_dong, k.doi_tuong, k.cach_lam];
  if (typeof k !== 'string') return null; const p = k.split(' · ').map(x => { const i = x.search(/\s[–-]\s/); return i < 0 ? null : x.slice(i + 3).trim(); });
  return p.length === 3 && p.every(x => x) ? p : null; };
// Trang chi tiết (Kynang_04, 12): x = A11 {ten, mota, khinao, so_lan_dung, lan_gannhat, cac_ban: [{ban, luc, dang_dung}], trangthai, kieu?}
function veCtKynang(ma, x) {
  x = x || KN.ct || {};
  const ds = KN.ds || {}, goc = [...(ds.quytac || []), ...(ds.kynang || []).map(y => ({...y, kieu: 'kynang'}))].find(y => y.ma === ma) || {};
  const kieu = x.kieu || goc.kieu || 'kynang', ngung = knNgung(x), nhan = CHU_KN['20'].split(' · '), ct = CHU_KN['21'].split(' · ');
  let h = '<div class="kn-kd"><button type="button" class="kn-lui" data-kn-lui aria-label="Quay lại">' + knIc('chevron-left', 'var(--xanh-chu)', 20) + '</button>'
    + '<b class="kn-ten">' + esc(knTen({...goc, ...x, kieu})) + '</b></div><div class="kn-than">';
  if (x.mota) h += '<div class="kn-phan"><div class="kn-nh">' + esc(nhan[0]) + '<span class="kn-dem8">' + cum(ct[0].replace('{n}', knSo([...String(x.mota)].length))) + '</span></div><p>' + esc(x.mota) + '</p></div>';
  const kn3 = knKhiNao(x.khinao);
  if (kn3) h += '<div class="kn-phan"><div class="kn-nh">' + esc(nhan[1]) + '</div><dl class="kn-dl">'
    + [2, 3, 4].map((i, j) => '<dt>' + esc(nhan[i]) + '</dt><dd>' + esc(kn3[j] ?? '') + '</dd>').join('') + '</dl></div>';
  else if (typeof x.khinao === 'string' && x.khinao) h += '<div class="kn-phan"><div class="kn-nh">' + esc(nhan[1]) + '</div><p>' + esc(x.khinao) + '</p></div>';
  const ngTu = x.ngung_tu ?? x.ngung_luc;
  if (x.so_lan_dung != null && (kieu === 'kynang' || kieu === 'phuluc')) { const dung = cum(ct[1].replace('{n}', knSo(x.so_lan_dung)));
    const sau = ngung ? (ngTu ? ' · ' + cum(ct[4].replace('{ngày giờ}', knNgayGio(ngTu))) : '')
      : (x.lan_gannhat ? ' · ' + cum(ct[2].replace('{ngày giờ}', knNgayGio(x.lan_gannhat))) : '');
    h += '<div class="kn-phan"><div class="kn-nh">' + esc(nhan[5]) + '</div><p>' + dung + sau + '</p></div>'; }
  const bans = (x.cac_ban || []).slice().sort((a, b) => (Number(b.ban) || 0) - (Number(a.ban) || 0));
  const dang = (bans.find(b => b.dang_dung) || bans[0] || {}).ban, traVe = kieu === 'kynang' || x.tra_ve_duoc === true;
  if (bans.length) h += '<div class="kn-phan"><div class="kn-nh">' + esc(nhan[6]) + '</div><div class="kn-ban">' + bans.map(b => '<div class="kn-h"><b>'
    + cum(CHU_KN['03'].split(' · ')[0].replace('{n}', String(b.ban))) + '</b><span class="kn-ng">' + esc(knNgayGio(b.ngay ?? b.luc)) + '</span>'
    + (b.ban === dang ? (ngung ? '<span class="kn-trang kn-ngung"><span class="kn-cham"></span>' + esc(CHU_KN_NUT.ngung) + '</span>'
      : '<span class="kn-trang kn-dung"><span class="kn-cham"></span>' + esc(CHU_KN_TAM.dang_dung) + '</span>')
      : traVe ? '<button type="button" class="kn-lk" data-kn-trave="' + esc(b.ban) + '">' + cum(CHU_KN_NUT.tra_ve.replace('{n}', String(b.ban))) + '</button>' : '')
    + '</div>').join('') + '</div></div>';
  h += '</div><div class="kn-chan">';
  // Ngừng / Bật lại: kỹ năng + phụ lục (QĐ629, QĐ697); lõi bộ quy tắc chung, bản nền quy tắc học không có (QĐ617, QĐ697)
  if (kieu === 'kynang' || kieu === 'phuluc') h += '<button type="button" class="btn btn-phu" data-kn-ngung="' + (ngung ? 'bat' : 'ngung') + '">'
    + esc(ngung ? CHU_KN_NUT.bat_lai : CHU_KN_NUT.ngung) + '</button>';
  h += '<button type="button" class="btn btn-phu" data-kn-tep>' + knIc('file-down', 'var(--phu)', 16) + '<span>' + esc(CHU_KN_NUT.tai_ban) + '</span></button>' + knNutTai();
  return h + '</div>';
}
// Tin trong khối (bản vẽ Kynang_07 "không đổi" – icon info; Kynang_08 "tải xong" – icon circle-check): góc dưới phải, trên dải chân
// T2-07 (h) (QĐ667, Quychuan 5.10): loại thông tin – icon badge-info màu Thông tin, nút ✕ "Đóng", giữ tới khi bấm; loại xong giữ như cũ
function knTinBao(b) { if (!b) return ''; const xong = b.loai === 'xong';
  return '<div class="kn-bao" role="status">' + knIc(xong ? 'circle-check' : 'badge-info', xong ? 'var(--dat)' : 'var(--tin)', 20) + '<span>' + cum(b.chu) + '</span>'
    + (xong ? '' : '<button type="button" class="nut-ico hb-dong" data-kn-dongbao aria-label="Đóng">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button>') + '</div>'; }
// T2-07 (d) (CDO T2-07d-KQ, Quychuan 5.10 "màn có dải nút dính đáy thì hộp nằm trên dải"): hộp trong dòng chảy ngay TRƯỚC dải chân
function veKn() { const k = $('#kn-khoi'); if (!k) return; const h = KN.ma ? veCtKynang(KN.ma, KN.ct) : veDsKynang(KN.ds, KN.loi), i = h.lastIndexOf('<div class="kn-chan">');
  k.innerHTML = i < 0 ? h + knTinBao(KN.bao) : h.slice(0, i) + knTinBao(KN.bao) + h.slice(i); }
// Lỗi đường gọi (có mã HTTP): 403 → ẩn mục (không có quyền xem); khác → hộp báo lỗi câu máy chủ. Mất kết nối: api() đã hiện dải báo.
const knLoi = e => { if (e.status === 403) anMucKn(); else if (e.status) bao(cau(String(e.message)), 'loi'); };
// Không có quyền xem (A10 403 – QĐ637, PD22): ẩn mục thanh trái + ô lưới điện thoại, về Bảng điều hành
function anMucKn() { $$('[data-trang="27"]').forEach(x => { x.hidden = true; }); if (S.trang === '27') { S.trang = '03'; ve(); } }
async function napKynang() {
  KN.ma = null; KN.ct = null; KN.bao = null;
  try { KN.ds = await api('/kynang'); }
  catch (e) { knLoi(e); return; }
  veKn();
}
async function moCtKn(ma) {
  try { const x = await api('/kynang/' + encodeURIComponent(ma)); KN.ct = x; KN.ma = ma; KN.loi = null; veKn(); const t = $('#kn-khoi .kn-than'); if (t) t.scrollTop = 0; }
  catch (e) { knLoi(e); }
}
// Tải tệp lên (A13): thân = tệp; 422 → khối lỗi theo dòng (Kynang_06); giống bản đang dùng → (17); xong → (18)
async function taiTepKn(f) {
  let r, d = {};
  KN.tep = f; KN.dx = null; KN.dxCho = null; KN.aiViet = null; KN.het = false; KN.duyet = null; KN.tach = null; KN.tudong = 0;   // P12
  clearTimeout(taiTepKn.h); KN.bao = null;   // T2-07 (d) (QA LUOTA-CUM2 (4), QĐ678): tải lần sau gỡ khung thông báo tạm của lần trước
  try { r = await fetch('/api/kynang/tai_len', {method: 'POST', credentials: 'same-origin', body: f,
    headers: {'Content-Type': 'text/markdown; charset=utf-8', 'X-IGM360': '1', 'x-ten-tep': encodeURIComponent(f.name || '')}}); }
  catch (e) { S.k = 'matketnoi'; ve(); return; }   // như api(): dải báo mất kết nối
  if (S.k === 'matketnoi') S.k = 'binhthuong';
  d = await r.json().catch(() => ({}));
  if (r.status === 401) { S.g = '01'; S.dn = 'hethan'; ve(); return; }
  const ct = d.detail !== undefined ? d.detail : d;   // A13 422 trả {loi, tieude, ghichu} ở gốc (không bọc detail)
  if (r.status === 422 && ct && Array.isArray(ct.loi)) { KN.loi = ct.loi; KN.tudong = Number(ct.tu_dong) || 0; KN.tach = Array.isArray(ct.tach) && ct.tach.length ? ct.tach : null;   // P12 PD39
    KN.ma = null; KN.ct = null; veKn(); const t = $('#kn-khoi .kn-ds'); if (t) t.scrollTop = 0; return; }
  if (!r.ok) { knLoi({status: r.status, message: typeof ct === 'string' ? ct : (ct && typeof ct.loi === 'string' && ct.loi) || 'Có lỗi'}); return; }
  const maMo = KN.ma; KN.loi = null; KN.tach = Array.isArray(d.tach) && d.tach.length ? d.tach : null;   // P12: lõi trong khoảng cảnh báo – mục tách (Kynang_20_SuaGiup_8)
  try { KN.ds = await api('/kynang'); } catch (e) { /* giữ danh sách cũ */ }
  const tat = [...((KN.ds || {}).quytac || []), ...((KN.ds || {}).kynang || []).map(y => ({...y, kieu: 'kynang'}))];
  const x = tat.find(y => y.ma === d.ma) || (maMo && tat.find(y => y.ma === maMo)) || {};
  const ten = d.ten ? String(d.ten) : x.ma ? knTen(x) : '';
  KN.bao = {loai: d.khong_doi ? 'tin' : 'xong', chu: typeof d.chu === 'string' && d.chu ? d.chu   // máy chủ ghép (17) / (18) với tên tệp
    : CHU_KN[d.khong_doi ? '17' : '18'].replace('{Tên}', ten).replace('{n}', String(d.ban ?? ''))};
  clearTimeout(taiTepKn.h); if (!d.khong_doi) taiTepKn.h = setTimeout(() => { KN.bao = null; veKn(); }, 3200);   // tải xong tự tắt như hộp báo 'xong'
  if (maMo && (!d.ma || d.ma === maMo)) await moCtKn(maMo); else { KN.ma = null; KN.ct = null; veKn(); }
}
// P12 A43: tạo bản đề xuất – gửi lại tệp vừa tải (máy chủ đọc theo khối như A13, không đọc trọn tệp vượt trần) + lựa chọn của Chủ
async function knTaoDx(q, ai) {
  if (!KN.tep) return;
  const qs = new URLSearchParams(Object.entries(q || {}).filter(([, v]) => v != null && v !== '')).toString();
  let r, d = {};
  try { r = await fetch('/api/kynang/de_xuat' + (qs ? '?' + qs : ''), {method: 'POST', credentials: 'same-origin', body: KN.tep,
    headers: {'Content-Type': 'text/markdown; charset=utf-8', 'X-IGM360': '1'}}); }
  catch (e) { S.k = 'matketnoi'; ve(); return; }
  if (S.k === 'matketnoi') S.k = 'binhthuong';
  d = await r.json().catch(() => ({}));
  if (r.status === 401) { S.g = '01'; S.dn = 'hethan'; ve(); return; }
  const ct = d.detail !== undefined ? d.detail : d;
  if (r.status === 422 && ct && Array.isArray(ct.loi)) { KN.loi = ct.loi; KN.tudong = Number(ct.tu_dong) || 0; KN.tach = Array.isArray(ct.tach) && ct.tach.length ? ct.tach : null; KN.dx = null; veKn(); return; }
  if (!r.ok) { knLoi({status: r.status, message: typeof ct === 'string' ? ct : 'Có lỗi'}); return; }
  KN.het = false; KN.duyet = null;
  if (ai) { KN.dxCho = d; await knAi(0); return; }
  KN.dx = d; KN.aiViet = null; veKn(); const t = $('#kn-khoi .kn-ds'); if (t) t.scrollTop = 0;
}
function knHetHan() { KN.dx = null; KN.dxCho = null; KN.aiViet = null; KN.loi = null; KN.tach = null; KN.het = true; }   // 410 (QĐ645 (11))
// P12 A47: AI viết lại ten, mota, khinao (01 lượt; thân khóa – máy chủ so băm, sai thì giữ bản cũ và trả loi_ai (10))
async function knAi(so) {
  const dx = KN.dx || KN.dxCho; if (!dx || !dx.ma_dx) return;
  KN.aiViet = {dang: true}; veKn();
  try { const r = await api('/kynang/de_xuat/' + encodeURIComponent(dx.ma_dx) + '/ai_viet_lai', {so: so || 0});
    if (r && r.dx && r.loi_ai) { KN.aiViet = {loi: r.loi_ai}; if (KN.dx) KN.dx = r.dx; else KN.dxCho = r.dx; }
    else if (r && r.dx) { KN.dx = r.dx; KN.dxCho = null; KN.aiViet = null; }
    else KN.aiViet = null; }
  catch (e) { if (e.status === 410) knHetHan(); else if (e.status === 404) { KN.dx = null; KN.dxCho = null; KN.aiViet = null; }
    else KN.aiViet = {loi: CHU_SUA['d10'].replace('{lý do}', String(e.message || '').replace(/\.$/, ''))}; }
  veKn();
}
async function nutKynang(t, d) {   // trả true khi nút thuộc màn 27
  if (Object.keys(d).some(k => k.startsWith('kn'))) KN.bao = null;   // bấm thao tác mới thì tắt tin cũ
  if (d.knMa !== undefined) { await moCtKn(d.knMa); return true; }
  if ('knLui' in d) { KN.ma = null; KN.ct = null; veKn(); return true; }
  if ('knDongbao' in d) { veKn(); return true; }   // T2-07 (h): ✕ "Đóng" hộp thông tin (dòng đầu hàm đã tắt KN.bao)
  if ('knDong' in d) { KN.loi = null; KN.tach = null; KN.aiViet = null; KN.dxCho = null; veKn(); return true; }
  // P12 (PD39–PD41): Sửa tự động · chọn loại · Dùng mã này · Tách ra phụ lục → A43; AI viết lại mô tả → A43 (nếu chưa có bản đề xuất) + A47
  if ('knSua' in d) { await knTaoDx({}); return true; }
  if (d.knKieu) { await knTaoDx({kieu: d.knKieu}); return true; }
  if (d.knDungma) { await knTaoDx({ma: d.knDungma}); return true; }
  if ('knTach' in d) { const so = $$('#kn-khoi input[data-kn-muc]').filter(x => x.checked).map(x => x.dataset.knMuc); if (so.length) await knTaoDx({tach: so.join(',')}); return true; }
  if ('knAi' in d) { if (KN.dx || KN.dxCho) await knAi(0); else await knTaoDx({}, true); return true; }
  if ('knBo' in d) { const dx = KN.dx;   // A46 Bỏ bản sửa → về khối lỗi (tệp gốc chưa sửa)
    if (dx) { try { await api('/kynang/de_xuat/' + encodeURIComponent(dx.ma_dx) + '/bo', {}); } catch (e) { if (e.status !== 404 && e.status !== 410) knLoi(e); } }
    KN.dx = null; KN.aiViet = null; veKn(); return true; }
  if ('knDuyet' in d) { const dx = KN.dx; if (!dx) return true; t.disabled = true;   // A45 Duyệt và tải lên → (18) + (14) nhắc Tải bản đang dùng
    try { const r = await api('/kynang/de_xuat/' + encodeURIComponent(dx.ma_dx) + '/duyet', {});
      KN.dx = null; KN.dxCho = null; KN.loi = null; KN.tach = null; KN.aiViet = null; KN.duyet = {chu: r.chu, nhac: r.nhac, ma: r.ma};
      try { KN.ds = await api('/kynang'); } catch (e) { /* giữ danh sách cũ */ } }
    catch (e) { if (e.status === 410) knHetHan();
      else if (e.status === 422 && e.ct && Array.isArray(e.ct.loi)) {   // E3: dừng giữa chừng – bản đề xuất đã xóa ở máy chủ, tắt Duyệt
        KN.dx = {...dx, duyet_duoc: false}; KN.dxDung = {ma_dx: dx.ma_dx, loi: e.ct.loi, da_luu: Array.isArray(e.ct.da_luu) ? e.ct.da_luu : []}; }
      else knLoi(e); }
    t.disabled = false; veKn(); return true; }
  if (d.knTepma) { const a = document.createElement('a'); a.href = '/api/kynang/' + encodeURIComponent(d.knTepma) + '/tep'; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); return true; }
  if ('knTai' in d) { const i = $('#kn-tep'); if (i) { i.value = ''; i.click(); } return true; }
  if ('knTep' in d) { if (!KN.ma) return true;   // Tải bản đang dùng (A12 – tệp .md, Content-Disposition: attachment)
    const a = document.createElement('a'); a.href = '/api/kynang/' + encodeURIComponent(KN.ma) + '/tep'; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); return true; }
  if (d.knNgung) { const ma = KN.ma; if (!ma) return true; t.disabled = true;   // A14 (api.py NgungKyNang): {ngung: true} Ngừng · {ngung: false} Bật lại (QĐ697)
    try { await api('/kynang/' + encodeURIComponent(ma) + '/ngung', {ngung: d.knNgung !== 'bat'}); } catch (e) { knLoi(e); }
    t.disabled = false; try { KN.ds = await api('/kynang'); } catch (e) { /* */ } await moCtKn(ma); return true; }
  if (d.knTrave) { const ma = KN.ma; if (!ma) return true; t.disabled = true;   // A15: {ban} → {ban_moi}
    try { await api('/kynang/' + encodeURIComponent(ma) + '/tra_ve', {ban: Number(d.knTrave)}); } catch (e) { knLoi(e); }
    t.disabled = false; try { KN.ds = await api('/kynang'); } catch (e) { /* */ } await moCtKn(ma); return true; }
  return false;
}
document.addEventListener('change', ev => { const i = ev.target; if (i && i.id === 'kn-tep' && i.files && i.files[0]) taiTepKn(i.files[0]); });
// </KYNANG>

// <THUTU> 0.11.0 P20 – Thứ tự dùng nguồn AI ở màn 13 (phiếu PD94, PD95; QĐ705, QĐ706 hướng A, QĐ160; PTD-22 4.2 S4, S5, S7).
// Thẻ vẽ theo thứ tự máy chủ đã xếp (`d.nguon` – dangnhap_goi.thu_tu); đổi bằng ⇅ (đổi chỗ 02 thẻ gói), nút lên / xuống (tài khoản
// trong thẻ), kéo tay nắm (chỉ chuột – cảm ứng chỉ có nút, xét `(pointer: coarse)` / pointerType 'touch', KHÔNG theo bề rộng – S5).
// Lưu: A38 POST /api/mohinh/thutu {thutu: [id dòng G06 đang dùng theo thứ tự mới – ttdThan]} → {nguon}; lỗi → vẽ lại thứ tự cũ + hộp báo.
// Thẻ Khóa API luôn sau gói (QĐ160): không tay nắm, không ⇅; khóa chỉ đổi chỗ với khóa cùng hãng. Lớp mới tiền tố ttd- (C9, G12).
// Hàm thuần (ttdDs, ttdThe, ttdTkXep, ttdDoiThe, ttdDoiTk, ttdKeoTk, ttdKeoThe) – bài kiểm chạy bằng node với dữ liệu giả.
// <THUTU_CHU> 0.11.0 P20 (phiếu PD90, PD94, PD95): chữ "Thứ tự dùng". SINH BẰNG CÔNG CỤ CHÉP CHỮ từ Danhsach_Chu_Tam_0110
// (mục 1e T01–T05, M01, M02, M04; mục 1f R14–R18) cột A – không sửa tay. TAM P20-CHU – chờ anh chốt cuối bản (QĐ648, QĐ690).
const CHU_TTD = {   // TAM P20-CHU
  T01: "Thứ tự dùng: kéo thẻ hoặc bấm ⇅ để đổi; ưu tiên 1 hết hạn mức thì sang ưu tiên 2, rồi khóa API.",
  T02: "Ưu tiên {n}",
  T03: "Luôn dùng sau gói",
  T04: ["Kéo đổi chỗ", "Lên", "Xuống", "Đổi chỗ"],
  T05: "Đã đổi thứ tự dùng. Áp dụng từ lượt AI sau.",
  M01: "Theo Thứ tự dùng ở trên",
  M02: "Ưu tiên 1: {nguồn thẻ đầu}",
  M04: "Trò chuyện AI chạy theo Thứ tự dùng ở trên; chọn mô hình ở khung chat chỉ áp cho cuộc đang mở. Việc nền chưa đặt riêng theo dòng \"{viecnen_chung}\"",
  R14: "Đã chọn {mô hình} ({nguồn}) cho cuộc này.",
  R15: "Đã bỏ ghim: cuộc này chạy theo Thứ tự dùng.",
  R16: "Chỉ áp cho cuộc này",
  R16_re: "Bỏ ghim · cuộc này chạy theo Thứ tự dùng",
  get R17() { return (typeof xh === 'function' ? xh : String)("Thứ tự vừa đổi ở nơi khác. Đã tải lại thứ tự mới, {gọi} đổi lại nếu cần."); },
  R18: "Chưa lưu được: gói luôn dùng trước khóa API.",
  R22: "Chưa lưu được: danh sách gửi lên không khớp các nguồn đang dùng. Đã tải lại thứ tự hiện có.",
  R23: "Chưa lưu được: các tài khoản cùng loại phải đứng liền nhau (vd Tài khoản 1, Tài khoản 2 của Claude).",
  R24: ["Hết hạn mức đến {giờ}", "Tạm nghỉ đến {giờ}"]};
// </THUTU_CHU>
// Mã loại nguồn – cùng luật dangnhap_goi.loai_nguon: mọi tài khoản cùng gói / mọi khóa cùng hãng chung 01 mã
const ttdLoai = ma => { const m = /^(goi_(?:claude|chatgpt)|khoa_[a-z0-9]+?)_\d\d$/.exec(String(ma || '')); return m ? m[1] : String(ma || ''); };
const ttdLaGoi = l => l.startsWith('goi_');
const ttdDs = nguon => (nguon || []).filter(n => n.trangthai === 'dung').map(n => n.ma);   // thân A38: mã dòng G06 đang dùng
const ttdBang = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
// L-C1-1 (QA lượt A cụm ①): thân A38 là `id` dòng G06 (khóa chính – `dangnhap_goi.dat_thu_tu` so theo id); giao diện xếp theo `ma`
const ttdThan = (nguon, ds) => { const id = {}; (nguon || []).forEach(n => { if (n.trangthai === 'dung') id[n.ma] = n.id; }); return ds.map(m => id[m] || m); };
// Thứ tự thẻ gói: theo dòng gói đang dùng đầu tiên của mỗi gói; gói chưa có dòng xếp sau (Claude, ChatGPT)
const ttdThe = nguon => { const r = []; (nguon || []).forEach(n => { if (n.loai === 'goi' && n.trangthai === 'dung' && n.goi && !r.includes(n.goi)) r.push(n.goi); });
  ['claude', 'chatgpt'].forEach(g => { if (!r.includes(g)) r.push(g); }); return r; };
// Tài khoản trong thẻ theo `uutien` dòng G06 (thứ tự máy chủ); tài khoản chưa có dòng đang dùng đứng sau, giữ số tài khoản
const ttdTkXep = (ds, nguon) => { const vt = ma => { const i = (nguon || []).findIndex(n => n.ma === ma && (n.trangthai === 'dung' || n.hang_khoa)); return i < 0 ? 1e6 : i; };   // T120-03: Hãng khóa đứng nguyên chỗ
  return (ds || []).map((x, i) => [x, i]).sort((a, b) => (vt(a[0].ma) - vt(b[0].ma)) || (a[1] - b[1])).map(p => p[0]); };
const ttdKhoi = ds => { const k = []; ds.forEach(ma => { const l = ttdLoai(ma); if (k.length && k[k.length - 1][0] === l) k[k.length - 1][1].push(ma); else k.push([l, [ma]]); }); return k; };
// ⇅: đổi chỗ 02 khối gói đầu; khóa API giữ sau (QĐ160)
function ttdDoiThe(ds) { const k = ttdKhoi(ds), i = k.findIndex(x => ttdLaGoi(x[0])), j = i < 0 ? -1 : k.findIndex((x, n) => n > i && ttdLaGoi(x[0]));
  if (i < 0 || j < 0) return ds.slice(); [k[i], k[j]] = [k[j], k[i]]; return k.flatMap(x => x[1]); }
// Kéo thẻ gói `a` thả lên thẻ gói `b`: khối `a` vào chỗ khối `b` (chỉ giữa các khối gói)
function ttdKeoThe(ds, a, b) { const k = ttdKhoi(ds), i = k.findIndex(x => x[0] === a), j = k.findIndex(x => x[0] === b);
  if (i < 0 || j < 0 || i === j || !ttdLaGoi(a) || !ttdLaGoi(b)) return ds.slice(); const [x] = k.splice(i, 1); k.splice(j, 0, x); return k.flatMap(y => y[1]); }
// Lên (-1) / xuống (+1) 01 bậc trong cùng loại (S4: không sang thẻ khác)
function ttdDoiTk(ds, ma, buoc) { const i = ds.indexOf(ma), j = i + buoc;
  if (i < 0 || j < 0 || j >= ds.length || ttdLoai(ds[j]) !== ttdLoai(ma)) return ds.slice(); const r = ds.slice(); [r[i], r[j]] = [r[j], r[i]]; return r; }
// Kéo tài khoản `ma` thả lên tài khoản `toi` cùng loại; khác loại (thẻ khác) → không đổi (S4)
function ttdKeoTk(ds, ma, toi) { if (!toi || ma === toi || ttdLoai(ma) !== ttdLoai(toi) || !ds.includes(ma) || !ds.includes(toi)) return ds.slice();
  const i = ds.indexOf(ma), j = ds.indexOf(toi), r = ds.filter(x => x !== ma); r.splice(r.indexOf(toi) + (i < j ? 1 : 0), 0, ma); return r; }
// Xếp lại d.nguon theo danh sách mới (dòng đang dùng theo `moi`, dòng khác giữ sau) – vẽ ngay trước khi máy chủ trả lời
const ttdXepNguon = (nguon, moi) => [...moi.map(m => nguon.find(n => n.ma === m && n.trangthai === 'dung')).filter(Boolean), ...nguon.filter(n => !(n.trangthai === 'dung' && moi.includes(n.ma)))];
// ---- Phần vẽ (theGoi / veMoHinh đọc TTD_VE trong lúc vẽ)
let TTD_VE = null;
const ttdCam = () => !!(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(pointer: coarse)').matches);   // S5
const ttdIc = (t, mau, co) => ICON[t] ? icoMau(ICON[t], mau, co) : '';
const ttdNam = (k, v) => '<span class="ttd-nam" data-ttd-' + k + '="' + esc(v) + '" title="' + esc(CHU_TTD.T04[0]) + '" aria-hidden="true">' + ttdIc('grip-vertical', 'var(--phu)', 18) + '</span>';
const ttdNut = (k, ma, nhan, ic, duoc) => '<button type="button" class="ttd-nut" data-ttd-' + k + '="' + esc(ma) + '" aria-label="' + esc(nhan) + '"' + (duoc ? '' : ' disabled') + '>' + ttdIc(ic, 'var(--chu)', 16) + '</button>';
// Nút lên / xuống của 01 dòng (tài khoản gói hoặc khóa API) đang dùng; dòng chưa có G06 đang dùng: không nút
function ttdLn(ds, ma) { const i = ds.indexOf(ma); if (i < 0) return '';
  const len = i > 0 && ttdLoai(ds[i - 1]) === ttdLoai(ma), xuong = i < ds.length - 1 && ttdLoai(ds[i + 1]) === ttdLoai(ma);
  return '<span class="ttd-ln">' + ttdNut('len', ma, CHU_TTD.T04[1], 'chevron-up', len) + ttdNut('xuong', ma, CHU_TTD.T04[2], 'chevron-down', xuong) + '</span>'; }
// R24 (TAM): nguồn không chạy được → nhãn chấm vàng thay "Đã kết nối" (như nút mô hình khung chat); rê chuột = câu đầy đủ đang chạy
// (tieuHetMh: "{Mô hình} của tài khoản {n} hết hạn mức đến {giờ}" / "Tài khoản {n} đang tạm nghỉ đến {giờ}"); {giờ} theo denLuc.
// Tạm nghỉ (tk_nghi_den) đứng trước hết hạn mức mô hình; nhiều mô hình hết thì {giờ} = giờ sớm nhất.
function ttdNhan(n, tk) { if (!n) return ''; const het = n.het_mh || [], nghi = !!n.tk_nghi_den; if (!nghi && !het.length) return '';
  const den = nghi ? n.tk_nghi_den : het.map(m => m.den).filter(Boolean).sort()[0] || '';
  const chu = den ? CHU_TTD.R24[nghi ? 1 : 0].replace('{giờ}', denLuc(den)) : CHU_TTD.R24[nghi ? 1 : 0].replace(' đến {giờ}', '');
  return '<span class="nhan n-xem"' + tieuHetMh(n, tk) + '><i></i>' + esc(chu) + '</span>'; }
// Phần thêm vào thẻ gói `g`: tay nắm đầu thẻ + nhãn "Ưu tiên n" (T02) + tay nắm / nút / nhãn R24 từng tài khoản
function ttdPhanGoi(g, ds, d, uu) { const dsMa = ttdDs(d.nguon), co = (ds || []).some(x => dsMa.includes(x.ma)), trai = {}, phai = {}, nhan = {};
  (ds || []).forEach(x => { if (dsMa.includes(x.ma)) { trai[x.taikhoan] = ttdNam('tk', x.ma); phai[x.taikhoan] = ttdLn(dsMa, x.ma);
    nhan[x.taikhoan] = ttdNhan((d.nguon || []).find(n => n.ma === x.ma && n.trangthai === 'dung'), x.taikhoan); } });
  return {nam: co ? ttdNam('the', g) : '', uu: '<span class="ttd-uu">' + esc(CHU_TTD.T02.replace('{n}', uu)) + '</span>', trai, phai, nhan}; }
const ttdNutDoi = () => '<button type="button" class="ttd-doi" data-ttd-doi aria-label="' + esc(CHU_TTD.T04[3]) + '" title="' + esc(CHU_TTD.T04[3]) + '">' + ttdIc('arrow-up-down', 'var(--chu)', 16) + '</button>';
// ⇅ nằm giữa 02 thẻ gói (máy tính: khe giữa 02 cột, icon xoay ngang; điện thoại: khe giữa 02 thẻ xếp dọc) – đặt theo thẻ thật
function ttdDatDoi() { const l = document.getElementById('ds-nguonai'), n = l && l.querySelector('.ttd-doi'); if (!n) return;
  const t = [...l.querySelectorAll(':scope > .o-goi')], a = t[0] && t[0].getBoundingClientRect(), b = t[1] && t[1].getBoundingClientRect(), g = l.getBoundingClientRect();
  if (!a || !b) return; const doc = b['top'] >= a.bottom - 1;
  n.classList.toggle('ttd-doc', doc);
  n.style.left = Math.round((doc ? (a.left + a.right) / 2 : (a.right + b.left) / 2) - g.left) + 'px';
  n.style['top'] = Math.round((doc ? (a.bottom + b['top']) / 2 : a['top']) - g['top']) + 'px'; }   // máy tính: tâm ở mép trên thẻ (M23 1024: giữa thẻ đè nút trong thẻ)
// Lưu thứ tự (A38) – vẽ ngay thứ tự mới; lỗi → vẽ lại thứ tự cũ + hộp báo (R17 409 danh sách cũ – tải lại; R18 400)
async function ttdLuu(moi) {
  const d = D.md; if (!d) return; const goc = d.nguon; if (ttdBang(ttdDs(goc), moi)) return;
  d.nguon = ttdXepNguon(goc, moi); veMoHinh();
  try { const kq = await api('/mohinh/thutu', {thutu: ttdThan(goc, moi)});
    if (kq && Array.isArray(kq.nguon)) d.nguon = kq.nguon;   // A38 trả {nguon} qua api._ds_nguon như GET /mohinh (đủ het_mh, tk_nghi_den)
    veMoHinh(); bao(CHU_TTD.T05, 'xong'); }
  catch (e) { d.nguon = goc; veMoHinh(); const ct = e.ct && typeof e.ct === 'object' ? e.ct : {}, chu = typeof ct.chu === 'string' ? ct.chu : '';
    if (e.status === 409 || (e.status === 400 && ct.loi === 'tap_sai')) { bao(chu || (e.status === 409 ? CHU_TTD.R17 : CHU_TTD.R22), 'loi'); await napMoHinh(); }   // R17, R22: tải lại
    else if (e.status === 400) bao(chu || (ct.loi === 'tach_loai' ? CHU_TTD.R23 : CHU_TTD.R18), 'loi');   // R23 tách loại · R18 gói sau khóa API
    else if (e.status) bao(cau(String(e.message)), 'loi'); }
}
async function nutTtd(t, d) {   // trả true khi nút thuộc khối Thứ tự dùng (Enter / Space bấm được – thẻ <button>)
  const ds = D.md ? ttdDs(D.md.nguon) : [];
  if (d.vcBa) { vcMoMenu(t, d.vcBa); return true; }   // SUA-M13-UT: nút "…" của tài khoản (khối M13_TK)
  if ('ttdDoi' in d) { await ttdLuu(ttdDoiThe(ds)); return true; }
  if (d.ttdLen) { await ttdLuu(ttdDoiTk(ds, d.ttdLen, -1)); return true; }
  if (d.ttdXuong) { await ttdLuu(ttdDoiTk(ds, d.ttdXuong, 1)); return true; }
  if ('ttdCuon' in d) { const e = document.getElementById('ds-nguonai'); if (e) e.scrollIntoView({block: 'start', behavior: 'smooth'}); return true; }   // M03
  return false;
}
// ---- Kéo bằng chuột (pointer, setPointerCapture như kéo cột hội thoại; 0 thư viện)
const KEO_TTD = {el: null};
function ttdBatDau(ev) {
  const n = ev.target && ev.target.closest && ev.target.closest('#p13 .ttd-nam'); if (!n || ev.button !== 0) return;
  if (ev.pointerType === 'touch' || ttdCam()) return;   // S5: cảm ứng chỉ dùng nút
  const the = n.dataset.ttdThe, el = n.closest(the ? '.o-goi' : '.tk-dong, .vc-tk'); if (!el) return;   // SUA-M13-UT: tài khoản gói trong khung .vc-tk
  Object.assign(KEO_TTD, {loai: the ? 'the' : 'tk', ma: the || n.dataset.ttdTk, el, x0: ev.clientX, y0: ev.clientY, pid: ev.pointerId, dich: null});
  try { n.setPointerCapture(ev.pointerId); } catch (e) { /* trình duyệt cũ */ }
  el.classList.add('ttd-keo'); ev.preventDefault();
}
function ttdDi(ev) {
  const k = KEO_TTD; if (!k.el || ev.pointerId !== k.pid) return;
  const l = document.getElementById('ds-nguonai'); if (!l) return;
  const g = l.getBoundingClientRect(), r0 = k.el.getBoundingClientRect(), tx = parseFloat(k.el.dataset.ttdX || 0), ty = parseFloat(k.el.dataset.ttdY || 0);
  let dx = k.loai === 'the' ? ev.clientX - k.x0 : 0, dy = ev.clientY - k.y0;
  const tr = r0.left - tx, tp = r0['top'] - ty;   // vị trí gốc; giữ thẻ trong khối thẻ (không đè thanh trái)
  dx = Math.max(g.left - tr, Math.min(g.right - (tr + r0.width), dx)); dy = Math.max(g['top'] - tp, Math.min(g.bottom - tp - r0.height, dy));
  k.el.dataset.ttdX = dx; k.el.dataset.ttdY = dy; k.el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
  const chon = k.loai === 'the' ? [...l.querySelectorAll(':scope > .o-goi')].filter(e => e !== k.el && e.querySelector('[data-ttd-the]'))
    : [...k.el.parentElement.querySelectorAll(':scope > .tk-dong, :scope > .vc-tk')].filter(e => e !== k.el && e.querySelector('[data-ttd-tk]'));
  // thẻ: con trỏ trong thẻ đích; tài khoản: chỉ xét chiều dọc (tay nắm nằm ngoài mép trái dòng – M24), chỉ trong cùng thẻ (S4)
  const t = chon.find(e => { const r = e.getBoundingClientRect(); return (k.loai === 'tk' || (ev.clientX >= r.left && ev.clientX <= r.right)) && ev.clientY >= r['top'] && ev.clientY <= r.bottom; });
  chon.forEach(e => e.classList.toggle('ttd-dich', e === t));
  k.dich = t ? (k.loai === 'the' ? t.querySelector('[data-ttd-the]').dataset.ttdThe : t.querySelector('[data-ttd-tk]').dataset.ttdTk) : null;
}
function ttdTha(ev) {
  const k = KEO_TTD; if (!k.el) return;
  k.el.classList.remove('ttd-keo'); k.el.style.transform = ''; const dd = k.el.dataset || {}; delete dd.ttdX; delete dd.ttdY;
  if (typeof document.querySelectorAll === 'function') document.querySelectorAll('#p13 .ttd-dich').forEach(e => e.classList.remove('ttd-dich'));
  const loai = k.loai, ma = k.ma, dich = k.dich; k.el = null; k.dich = null;
  if (!dich || !D.md) return;
  const ds = ttdDs(D.md.nguon), moi = loai === 'the' ? ttdKeoThe(ds, 'goi_' + ma, 'goi_' + dich) : ttdKeoTk(ds, ma, dich);
  if (!ttdBang(ds, moi)) ttdLuu(moi);   // thả → 01 lần A38; cùng chỗ / sang thẻ khác → 0 lần
}
document.addEventListener('pointerdown', ttdBatDau);
document.addEventListener('pointermove', ttdDi);
document.addEventListener('pointerup', ttdTha);
document.addEventListener('pointercancel', ttdTha);
if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('resize', () => ttdDatDoi());
// </THUTU>

// ---- Bấm
document.addEventListener('click', async ev => {
  if (ev.target.classList && ev.target.classList.contains('lop')) { dongHop(); return; }
  const kn = ev.target.closest('[data-kho-nguon]'); if (kn) { ev.preventDefault(); khnNguon(kn.dataset.khoNguon); return; }   // M11: mục nguồn kho
  const t = ev.target.closest('button'); if (!t) { if (!ev.target.closest('.tha')) dongTha(); return; }
  const d = t.dataset;
  if ('chepKhoi' in d) { mdChepKhoi(t); return; }   // 0.11.0 T7-04 PD55: nút chép khối mã / lệnh / bảng
  if ('huMo' in d) { huMo(t); return; }   // 0.11.0 T7-05 PD56: mở / gập danh sách bước, nguồn
  if ('cuonDay' in d) { cuonDay(true); return; }
  if ('cn' in d) { guiTin(d.cn); return; }   // T7-07 PD58 cụm d: bấm lựa chọn = gửi đúng chữ như tin người dùng
  if ('cnKhac' in d) { const o = $('#tc-o'); if (o) o.focus(); return; }   // "Ý khác…": người dùng tự gõ
  if (d.trichTin) { ttTrich(d.trichTin); return; }   // 0.11.0 T7-07 PD58 cụm b: khối trích trên ô nhập
  if ('trichBo' in d) { ttBoTrich(); const o = $('#tc-o'); if (o) o.focus(); return; }
  if (d.trichNhay) { ttNhay(d.trichNhay); return; }
  if ('moc' in d) { ttMocNhay(+d.moc); return; }   // T7-07 PD58 cụm c: thanh mốc
  if ('mocMo' in d) { ttMocTruot(); return; }
  if ('mocDong' in d) { ttMocDong(); return; }
  if (d.tuaTin) { tdHopTua(d.tuaTin, t); return; }   // 0.11.0 T7-08 PD59: hộp tua lại
  if (d.tuaOk) { await tdTua(d.tuaOk); return; }
  if ('tcDung' in d) { await tdDung(); return; }   // 0.11.0 T7-08 PD60: nút Dừng
  if ('cxMo' in d) { ttMoCx(t); return; }   // 0.11.0 T7-07 PD58: mở 06 cảm xúc
  if (d.ghimTin) { const x = (D.tin || []).find(y => y.id === d.ghimTin); await gtGhim(d.ghimTin, !(x && x.ghim)); return; }   // 0.11.0 T9-03a: A29
  if (d.ghimDi) { await gtDi(d.ghimDi); return; }   // T9-03a: bấm chữ ghim trên thanh
  if ('ghimDs' in d) { gtDs(!GT.mo, true); return; }   // T9-03b: "+{n} ghim" / "Thu gọn" (QĐ760)
  if ('ghimBa' in d && d.ghimBa) { gtMenu(t.getAttribute('aria-expanded') !== 'true', t); return; }   // T9-03b: ⋯ của 01 dòng danh sách
  if (d.ghimDau) { gtMenu(false); await gtDau(d.ghimDau); return; }   // T9-03b: Đưa lên đầu (A29 len_dau)
  if ('ghimBa' in d) { gtMenu(t.getAttribute('aria-expanded') !== 'true'); return; }   // T9-03a: ⋯ Tùy chọn ghim
  if (d.ghimBo) { gtMenu(false); await gtGhim(d.ghimBo, false); return; }   // T9-03a: Bỏ ghim (ghim đầu)
  if (d.cx && d.cxTin) { t.closest('.tt-cx-ds').hidden = true; await ttCx(d.cxTin, d.cx); return; }   // T7-07 PD58: A25   // 0.11.0 T7-06 PD57: nút tròn / "Tin mới" → về đáy
  if (!('chuong' in d) && !('tk' in d) && !('chedonut' in d) && !('cgnBa' in d) && !t.closest('.tha')) dongTha();
  if (d.set) { const [k, v] = d.set.split(':'); S[k] = v; }
  else if (D.anToan && ((d.trang && d.trang !== '09') || (d.tab && d.tab !== 'capnhat'))) { bao(CHU_CN.chan, 'loi'); return; }   // QĐ218 dòng 37
  else if (d.trang) { if (S.g !== '01') { S.trang = d.trang; dongHop(); $$('#app .cuon, #app .cuon-trong').forEach(c => c.scrollTop = 0); if (d.trang === '09') napTab(); if (d.trang === '13') napMoHinh(); if (d.trang === '08') napTroChuyen(); if (d.trang === '27') napKynang(); if (d.trang === '11') napNguon(); if (d.trang === 'bn') napBn(); if (d.trang === '06') napBmc(); if (d.trang === '07') napTg(); } }   // KH-090 2.2 (a): khổ máy tính cuộn ở .cuon-trong
  else if (S.trang === '27' && await nutKynang(t, d)) { /* 0.11.0 PD24: màn 27 Kỹ năng, quy tắc */ }
  else if (S.trang === '04' && await nutCgn(t, d)) { /* 0.12.8 T128-03: màn 04 Cổng nạp (khối <CGN>) */ }
  else if (S.trang === '07' && await nutTg(t, d)) { /* 0.12.6 T126-03: màn 07 Tỷ giá (khối <TG>) */ }
  else if (S.trang === '06' && await nutBmc(t, d)) { /* 0.12.6 T126-02: màn 06 Bộ mã chung (khối <BMC>) */ }
  else if (S.trang === '11' && await nutNguon(t, d)) { /* 0.12.1a T121a-05: thẻ Drive màn 11 */ }
  else if (S.trang === '13' && await nutTtd(t, d)) { /* 0.11.0 PD94, PD95: Thứ tự dùng màn 13 */ }
  else if (S.trang === '08' && await nutP13(t, d)) { /* 0.11.0 P13 T3-06: dòng báo đã tóm, hộp bản tóm, công tắc tự tóm */ }
  else if (S.trang === '08' && await nutP14(t, d)) { /* 0.11.0 P14 T5-06: menu ⋯ dòng hội thoại, hộp xóa, lưu trữ / đã xóa */ }
  else if (S.trang === '08' && await nutP15(t, d)) { /* 0.11.0 P15 T6-03: hộp chia sẻ, Quản lý link, thu hồi, sửa tên / địa chỉ */ }
  else if ('thu' in d) S.thu = S.thu ? 0 : 1;
  else if (S.trang === '09' && S.tab === 'chung' && await nutChung(t, d)) { /* ngăn Chung */ }
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvgat' in d) { lvnGat(lvnTat()); veLinhVat(); }
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsBo' in d) lvsBo(Number(d.lvsBo));   // T10-09a (khối <LVSUA>)
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsHuy' in d) lvsHuy();
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsThem' in d) lvtMo(!LVT.chon);   // T10-09b
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvtChon' in d) lvtChon(d.lvtChon);
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvtTao' in d) await lvtHop(d.lvtTao, -1);
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsSua' in d) { const k = Number(d.lvsSua), m = Array.isArray(LVS.nhap) && LVS.nhap[k]; if (m) await lvtHop(m.loai, k); }
  else if (LVT.hop && 'lvtLuu' in d) lvtLuu();
  else if (LVT.hop && 'lvtHuy' in d) lvtDong();
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsLuu' in d) await lvsLuu();
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvsTai' in d) lvsNap(true);
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvanhTai' in d) { const i = $('#ngan-linhvat [data-lvanh-tep]'); if (i) i.click(); }   // T10-06
  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvanhGoc' in d) await lvAnhGoc();   // T10-06
  else if (await nutKetKhoa(t, d)) { /* ngăn Két khóa */ }
  else if (await nutThongBaoCd(t, d)) { /* ngăn Thông báo */ }
  else if (await nutMucDung(t, d)) { /* ngăn Mức dùng */ }
  else if (d.tab) { S.tab = d.tab; if (d.tab === 'thongso') S.nhom = d.nhom || NHOM_CD[0]; if (t.closest('#cd-menu')) S.cdMan = 2; napTab(); }
  else if ('cdLui' in d) S.cdMan = 1;   // điện thoại: về danh sách ngăn
  else if ('mat' in d) { const i = $('#mk'), hien = i.type === 'password'; i.type = hien ? 'text' : 'password';   // QĐ369 (6), QĐ404
    t.innerHTML = icoMau(ICON[hien ? 'eye' : 'eye-off'], 'var(--phu)', 18).replace('<svg', '<svg aria-hidden="true"'); t.setAttribute('aria-label', hien ? CHU_DN.an : CHU_DN.hien); }
  else if ('dangnhap' in d) { await dangNhap(); return; }
  else if ('xacnhan' in d) { await xacNhanMa(t); return; }
  else if ('dangxuat' in d) { dongHop(); try { await api('/dangxuat', {}); } catch (e) { /* vẫn ra màn đăng nhập */ }
    tkQuenNhap(); nguoiBao(); S.g = '01'; S.dn = 'matkhau'; bao('Đã đăng xuất. Phiên trên máy này đã được thu hồi.', 'xong'); }
  else if ('chuong' in d) { const e = $('#tha-chuong'), v = e.hidden; dongTha(); D.tbHienDoc = false; if (D.tbCuoi) veChuong(D.tbCuoi); e.hidden = !v; datTha(e, t); if (v) demSo(true); }
  else if ('tamtat' in d) { try { await api('/thongso/chuong_tamtat/gat', {bat: !D.tbTamTat}); } catch (er) { if (er.status) bao(er.message + '.', 'loi'); } await demSo();   // QĐ551
    if (S.tab === 'thongbao' && S.trang === '09') await napThongBaoCd(); }
  else if (d.tbthe) { D.tbThe = d.tbthe; D.tbHienDoc = false; if (D.tbCuoi) veChuong(D.tbCuoi); }
  else if ('tbhien' in d) { D.tbHienDoc = true; if (D.tbCuoi) veChuong(D.tbCuoi); }
  else if ('amthanh' in d) datAm(!amBat());   // QĐ547
  else if ('chedonut' in d) { const e = $('#tha-chedo'), v = e.hidden; dongTha(); veCheDoTha(); e.hidden = !v; datTha(e, $('.vi-tri > [data-chedonut]')); }
  else if (d.cdmau) { CHEDO.dat(d.cdmau); dongTha(); veBa(); if (S.trang === '09' && S.tab === 'chung') veChung(); }   // QĐ411, QĐ566 (3), (4)
  else if ('tk' in d) { const e = $('#tha-tk'), v = e.hidden; dongTha(); veBa(); e.hidden = !v; datTha(e, t); }
  else if ('gat2lop' in d) { if (D.tat2lop) hop2Lop('h-bat2lop'); else if (D.anToan) bao(CHU_2LOP.antoan, 'loi'); else hop2Lop('h-tat2lop'); }   // QĐ390
  else if ('bat2lopmo' in d) hop2Lop('h-bat2lop');   // nút "Bật lại" ở dòng cảnh báo
  else if ('tat2lop' in d) await gui2Lop(true);
  else if ('bat2lop' in d) await gui2Lop(false);
  else if ('dochet' in d) { try { await api('/thongbao/dochet', {}); } catch (e) { bao(cau(e.message), 'loi'); } await demSo(); return; }
  else if (d.di && D.anToan && d.di !== 'capnhat') { bao(CHU_CN.chan, 'loi'); return; }   // QĐ218 dòng 37
  else if (d.di === '08' && ('cuoc' in d || 'cuocxoa' in d)) { tbDoc(d.tbid); dongTha(); await moCuocTb(d.cuoc); }
  else if (d.di === 'bonao') { tbDoc(d.tbid); dongTha(); if (typeof napHoc === 'function' && $('#pbn')) { S.trang = 'bn'; BN.the = 'hoc'; BN.cuon = d.cuon || null; ve(); await napBn(); } }   // T124-13 (QĐ845): tin chuông hoc_boqua → Bộ não › Tự học, cuộn tới khối báo   // QĐ718: tin chuông mở đúng 01 cuộc
  else if (d.di) { tbDoc(d.tbid); dongTha(); if (d.di === 'mucdung' || d.di === 'taikhoan' || d.di === 'ketkhoa' || d.di === 'capnhat' || d.di === 'chung') { S.trang = '09'; S.tab = d.di; S.cdMan = 2; napTab(); } else { S.trang = d.di; if (d.di === '09') napTab(); if (d.di === '13') napMoHinh(); if (d.di === '27') napKynang(); if (d.di === 'bn') napBn(); }   // T01-0110: tin chuông hoso_vuot mở màn 27
    if (d.di === 'mucdung') D.mdTsCuon = true; if (d.cuon) setTimeout(() => { const e = document.getElementById(d.cuon); if (e) e.scrollIntoView({block: 'start'}); }, 0); }
  else if ('noilai' in d) { try { await api('/demso'); S.k = 'binhthuong'; bao('Đã nối lại máy chủ.', 'xong'); } catch (e) { /* vẫn mất */ } }
  else if (d.mo) { if (d.mo === 'h-2lop') datLaiDoiMay(); mo(d.mo); }
  else if ('dong' in d) dongHop();
  else if (d.tsI) { const x = ((D.thongso || {}).thongso || []).find(y => y.ten === d.tsI); if (x && x.nut_i) bao(x.nut_i, 'thongtin'); }   // QĐ877 M7-12
  else if (d.sua) { await moSua(d.sua); }
  else if (d.gat) { await gatCongTac(d.gat); }   // QĐ278: công tắc Thông số
  else if (d.nhomNut !== undefined) { batNhom(d.nhomNut); return; }   // Y52 L1: bấm tiêu đề nhóm
  else if ('cagat' in d) { await gatCongCu(); }   // Y46 (Z20 dòng 1, 12, 13): công tắc Tự nâng mỗi ngày
  else if (d.canang) moNangCongCu(d.canang);   // Z20 dòng 7
  else if (d.cave) moVeCongCu(d.cave);   // Z20 dòng 11
  else if ('luusua' in d) { await luuSua(); }
  else if ('locChua' in d) { S.tab = 'thongso'; S.nhom = 'gom'; S.cdMan = 2; napTab(); }   // QĐ583: 01 bấm sang trang gom
  else if (d.thuhoi) xacnhan('Thu hồi phiên này?', 'Máy đó phải đăng nhập lại mới dùng tiếp được.', 'Thu hồi', async () => {
    try { await api('/phien/' + encodeURIComponent(d.thuhoi) + '/thuhoi', {}); bao('Đã thu hồi phiên.', 'xong'); napTaiKhoan(); } catch (e) { bao(cau(e.message), 'loi'); } });
  else if ('kiemtra' in d) { try { const k = await api('/capnhat/kiemtra', {}); veCapNhat(k); if (!k.loi) bao(k.co_ban_moi ? 'Có bản mới ' + k.ban_moi + '.' : 'Đã kiểm tra: chưa có bản mới.', 'xong'); }
    catch (e) { bao('Kiểm tra lại chưa được: ' + (e.status ? e.message : 'mất kết nối máy chủ') + '.', 'loi'); } }   // Y17 (c)
  else if ('capnhat' in d) moCapNhat();
  else if ('cnngay' in d) { await capNhat('ngay'); }
  else if ('quayve' in d) { moQuayVe(); }
  else if ('cnVan' in d) { await chonDrive(true); return; }
  else if ('cnHuy' in d) { await chonDrive(false); return; }
  else if ('cnKetnoi' in d) { dongHop(); S.trang = '11'; ve(); napNguon(); return; }   // T121a-05: màn 11 có thẻ Drive
  else if ('mdGt' in d) { moMdGt(); return; }
  else if ('mdChep' in d) { if (await chep(CHU_Z15.lenh)) bao(CHU_Z15.daChep, 'xong'); else bao(CHU_Z15.chepLoi, 'thongtin'); return; }   // N34
  else if ('cncho' in d) { await capNhat('cho'); }
  else if ('gd' in d) { const g = t.nextElementSibling; g.hidden = !g.hidden; gdCuon(); }
  else if ('giu' in d) { try { const k = await api('/phien/giahan', {}); D.hetLuc = k.het_luc; S.k = 'binhthuong';
      bao(Date.parse(k.het_luc) - Date.now() > 5 * 60e3 ? 'Đã gia hạn phiên đăng nhập.' : (typeof xh === 'function' ? xh : String)('Đã đủ 30 ngày từ lần đăng nhập, {gọi} đăng nhập lại để dùng tiếp.'), 'xong'); } catch (e) { /* */ } }
  else if ('dxkhac' in d) xacnhan('Đăng xuất mọi máy khác?', 'Các máy khác phải đăng nhập lại. Máy này vẫn giữ đăng nhập.', 'Đăng xuất', async () => {
    try { const k = await api('/phien/thuhoi_khac', {}); bao('Đã đăng xuất ' + hai(k.so) + ' phiên trên các máy khác.', 'xong'); napTaiKhoan(); } catch (e) { bao(cau(e.message), 'loi'); } });
  else if ('them' in d) mo('h-them');
  else if (d.dnGoi) { dongHop(); if (S.trang !== '13' || !D.md) { S.trang = '13'; ve(); await napMoHinh(); }
    const tk = Number(d.dnTk); if (tk) await batDauDn(d.dnGoi, tk); else await themTk(d.dnGoi); return; }
  else if (d.themGoi) { await themTk(d.themGoi); return; }
  else if ('mcXacnhan' in d) { await danMaClaude(); return; }
  else if (d.mdLay) { t.disabled = true; await mdLay(Number(d.mdLay)); t.disabled = false; return; }
  else if (d.mdDan) { moMdDan(Number(d.mdDan)); return; }
  else if (d.mdGui) { const tk = Number(d.mdGui), o = $('#md-ma-web'), ma = (o || {}).value || '';
    if (!ma.trim()) { bao((typeof xh === 'function' ? xh : String)('{Gọi} dán mã trang Claude hiện ra.'), 'thongtin'); return; }
    t.disabled = true; if (o) o.value = '';
    const dai = lamSachMa(ma).startsWith('sk-ant-oat01-');   // N28 (b): mã dài hạn dán nhầm ô bước 2 → lưu như Dán mã
    try { await mdXong(tk, await api(dai ? '/mohinh/goi/claude/madaihan/dan' : '/mohinh/goi/claude/madaihan/ma', {taikhoan: tk, ma: dai ? lamSachMa(ma) : ma})); }
    catch (e) { D.mdh[tk] = {...(D.mdh[tk] || {}), loi: e.message, ct: (e.ct || {}).chi_tiet || ''}; veMoHinh(); } t.disabled = false; return; }
  else if (d.mdLuu) { const tk = Number(d.mdLuu), o = $('#md-ma-dan'), ma = lamSachMa((o || {}).value);   // N28 (a)
    if (!ma) { D.mdDan = {...D.mdDan, loi: CHU_Z15.danTrong}; veMdDan(); return; }
    if (!/^sk-ant-oat01-[A-Za-z0-9_-]{20,}$/.test(ma)) { if (o) o.value = '';
      D.mdDan = {...D.mdDan, loi: ma.startsWith('sk-ant-oat01-') ? CHU_Z15.chuaTron(ma.length) : ma.startsWith('sk-ant-api') ? CHU_Z15.khoaApi
        : CHU_Z15.saiTienTo}; veMdDan(); return; }   // 23, N30
    t.disabled = true; if (o) o.value = '';   // không giữ mã trên màn
    try { const kq = await api('/mohinh/goi/claude/madaihan/dan', {taikhoan: tk, ma}); dongHop(); D.mdDan = null; await mdXong(tk, kq); }
    catch (e) { D.mdDan = {...D.mdDan, loi: e.message}; veMdDan(); } t.disabled = false; return; }
  else if (d.mdHuy) { const tk = Number(d.mdHuy); try { await api('/mohinh/goi/claude/madaihan/huy', {taikhoan: tk}); } catch (e) { /* */ }
    D.mdh[tk] = null; veMoHinh(); return; }
  else if (d.tkBatlai) { t.disabled = true; const ma = d.tkBatlai, n = ((D.md && D.md.nguon) || []).find(y => y.ma === ma) || {};   // 0.12.0 T120-03 (Chu_0120 dòng 6)
    try { const kq = await api('/mohinh/batlai', {ma: ma}); bao(hkBao(kq.taikhoan || tenNguon(n)), 'xong'); }
    catch (e) { bao(cau(e.message), 'loi'); } t.disabled = false; await napMoHinh(); }
  else if (d.goGoi) { const g = d.goGoi, tk = Number(d.goTk), ten = 'tài khoản ' + tk + ' của ' + tenNguon({goi: g});
    const coMd = g === 'claude' && ((D.md && D.md.goi.claude) || []).some(x => x.taikhoan === tk && x.ma_daihan);
    xacnhan('Gỡ ' + ten + '?', 'Phần mềm ngừng dùng tài khoản này, ô ẩn khỏi màn. Số đã dùng và chi phí cũ giữ nguyên; thao tác ghi vào nhật ký.'
      + (coMd ? '<br><br>' + CHU_MDH + (typeof xh === 'function' ? xh : String)(' của tài khoản này bị xóa khỏi Két&nbsp;khóa; mã vẫn còn hiệu lực ở Claude tới khi {gọi} thu hồi trên trang của&nbsp;Claude.') : '')
      + '<br><br>Dùng lại thì kết nối lại.', 'Gỡ tài khoản', async () => {
      D.trung[g] = 0;
      try { await api('/mohinh/goi/' + g + '/go', {taikhoan: tk}); bao('Đã gỡ ' + ten + '. Nhật ký đã ghi.', 'xong'); } catch (e) { bao(cau(e.message), 'loi'); }
      await napMoHinh(); }); }
  else if (d.dnHuy) { try { await api('/mohinh/goi/' + d.dnHuy + '/huy', {taikhoan: (D.dn[d.dnHuy] || {}).tk || 1}); } catch (e) { /* */ } D.dn[d.dnHuy] = {}; veMoHinh(); }
  else if (d.goithu) { t.disabled = true; const t0 = Date.now();
    try { const k = await api('/mohinh/' + encodeURIComponent(d.goithu) + '/goithu', {}); bao('Gọi thử đạt: ' + (tenNguon(timNguon(d.goithu)) || k.nguon) + ' trả lời sau ' + soVN(Math.round((Date.now() - t0) / 100) / 10) + ' giây.', 'xong'); }
    catch (e) { bao('Gọi thử chưa đạt: ' + cau(e.message), 'loi'); } t.disabled = false; await napMoHinh(); return; }
  else if (d.chep) { if (await chep(d.chep)) bao('Đã chép mã thiết bị.', 'xong'); else bao((typeof xh === 'function' ? xh : String)('{Gọi} chép tay mã ') + d.chep + '.', 'thongtin'); }
  else if (d.docTin) gdBam(d.docTin);   // T10-10b: Nghe đọc / Dừng đọc
  else if (S.trang === '09' && S.tab === 'giongnoi' && 'gdgat' in d) { lvnGhi(GD.ky, gdBat() ? '0' : '1'); veGiongNoi(); }   // T10-10b công tắc Đọc câu trả lời
  else if (S.trang === '09' && S.tab === 'giongnoi' && 'gdthu' in d) gdThu();
  else if (d.chepTin) { const x = (D.tin || []).find(y => y.id === d.chepTin); if (x && await chep(x.noidung)) bao(x.vai === 'nguoi' ? 'Đã chép.' : 'Đã chép câu trả lời.', 'xong'); }   // T7-04 PD55; T7-07 tin người dùng: chữ 'Đã chép.' (đã duyệt, CHU màn 13 mục 11)
  else if ('tcThu' in d) { datThu(true, $('#p08')); if (XT) veXem(XT.muon); }   // 0.10.1 PD11 (QĐ427): thu cột hội thoại thành dải 56 px
  else if ('tcMo' in d) { datThu(false, $('#p08')); veCot(); if (XT) veXem(XT.muon); }   // QĐ716: khung xem đang mở → tính lại chia đôi / phủ
  else if ('tcTimdai' in d) { datThu(false, $('#p08')); veCot(); if (XT) veXem(XT.muon); const i = $('#tc-tim input'); if (i) i.focus(); }   // CDO F7: mở cột + con trỏ vào ô tìm
  else if (d.xdDuyet) { await duyetTin(d.xdDuyet, d.xdCho === '1', t); return; }   // 0.11.0 PD85: Cho phép 01 lần / Từ chối → A35
  else if (d.dxkLuu || d.dxkTuchoi) { await dxkBam(d.dxkLuu || d.dxkTuchoi, d.dxkLuu ? 'luu' : 'tuchoi', t); return; }   // 0.11.0 P21: A41 / A42
  else if (d.dxkMo) { const c = vungCuon(), q = '[data-dxk="' + d.dxkMo + '"]', the0 = document.querySelector(q), t0 = the0 ? the0.getBoundingClientRect().top : 0;   // K07 Xem toàn văn / Thu gọn
    CU.theo = false;   // M26 (GitHub lượt 271): người dùng mở / thu thẻ để đọc → thôi theo đáy, bộ giữ đáy PD57 không kéo thẻ đi
    D.dxkMo = D.dxkMo || {}; D.dxkMo[d.dxkMo] = !D.dxkMo[d.dxkMo]; dxkVeLai(d.dxkMo);
    const the1 = document.querySelector(q); if (c && the0 && the1) c.scrollTop += the1.getBoundingClientRect().top - t0; }   // M26: đầu thẻ đứng yên, thân mở xuống dưới (vùng cuộn đang bám đáy)
  else if (d.dxkTep) { const a = document.createElement('a'); a.href = '/api/kynang/' + encodeURIComponent(d.dxkTep) + '/tep'; a.download = '';   // A12 Tải bản đang dùng
    document.body.appendChild(a); a.click(); a.remove(); }
  else if (d.xtXem) moXem(d.xtXem, d.xtSo, d.xtTen);   // 0.11.0 PD84: Xem trang web AI tạo (A37)
  else if ('xtDong' in d) dongXem();   // ✕ / ‹ (X04, X09)
  else if ('tcMoi' in d) { boLuot(); baoBoCuoc(); dongXem(); if (typeof gyBo === 'function') gyBo(); if (typeof ttBoTrich === 'function') ttBoTrich(); D.htId = null; if (typeof khnChip === 'function') khnChip(null); if (typeof p14KhoaNhap === 'function') p14KhoaNhap(null); if (typeof p14MbDs === 'function') p14MbDs(false); D.ghimMoi = null; D.mucMoi = null; D.nhanhMoi = false; HD.mo = null; dongMh(); D.tin = []; $('#ds-tin').innerHTML = ''; $('#tc-tieude').textContent = 'Trò chuyện mới'; S.tc = 'rong'; p13NutTc(); veDsHt(); if (typeof gtNap === 'function') gtNap(); $('#tc-o').focus(); }
  else if (d.ht) { await moHt(d.ht); return; }
  else if ('tcMau' in d) { await guiTin(t.textContent); return; }
  else if ('tcGui' in d) { if (typeof lhGui === 'function' && lhGui(($('#tc-o') || {}).value)) return; await guiTin(); return; }   // T8-07 PD65
  else if ('tcXep' in d && typeof lhGui === 'function' && lhGui(($('#tc-o') || {}).value)) return;   // T8-07 PD65 (CDA SOAT-T807-S2 NÊN): lệnh "/" đủ chạy tại chỗ, không vào hàng chờ
  else if ('tcXep' in d) { await guiTin(); return; }   // 0.11.0 T8-04: nút "Gửi sau lượt này" (guiTin → hcXep khi đang chạy)
  else if (d.hcHuy) { await hcHuy(d.hcHuy); return; }   // 0.11.0 T8-04: Hủy câu chờ
  else if ('luumk' in d) { await doiMatKhau(); return; }
  else if ('luu2lop' in d) { await doiMay(); return; }
  if (t.id === 'xn-nut') { $('#h-xacnhan').hidden = true; const cb = D.xnCb; D.xnCb = null; if (cb) await cb(); }
  ve();
});
document.addEventListener('input', ev => { const e = ev.target; if (e.classList.contains('o6')) { e.value = e.value.replace(/\D/g, '').slice(0, 1);
  if (e.value && e.nextElementSibling) e.nextElementSibling.focus(); } });
document.addEventListener('paste', ev => { const e = ev.target; if (!e.classList || !e.classList.contains('o6')) return;
  const so = (ev.clipboardData.getData('text') || '').replace(/\D/g, '').slice(0, 6); if (!so) return; ev.preventDefault();
  $$('.o6', e.parentElement).forEach((o, i) => o.value = so[i] || ''); });
document.addEventListener('keydown', ev => { const e = ev.target;
  if (e.classList && e.classList.contains('o6') && ev.key === 'Backspace' && !e.value && e.previousElementSibling) e.previousElementSibling.focus();
  if (ev.key === 'Enter' && S.g === '01') { if (S.dn === 'matkhau' || S.dn === 'sai' || S.dn === 'hethan') dangNhap();
    else { const n = $('[data-s="dn:' + S.dn + '"] [data-xacnhan]'); if (n) xacNhanMa(n); } }
  if (e.id === 'tc-o' && onEnterGui(ev, ON.go, window)) { ev.preventDefault(); guiTin(); }   // 0.11.0 T8-01 PD62: khối <ONHAP>
  if (ev.key === 'Enter' && e.id === 'ma-claude') danMaClaude();
  if (ev.key === 'Escape') { dongHop(); dongTha(); ve(); } });
document.addEventListener('input', ev => { if (ev.target.closest && ev.target.closest('#tc-tim')) { if (typeof p14GoTim === 'function') p14GoTim(); else veDsHt(); } });   // P14 2d: tìm ở máy chủ, chờ 280 ms
setInterval(() => {   // phiên 30 ngày (QĐ90): báo trước 05 phút; khóa đăng nhập hết thì bật lại nút
  if (S.g !== '01' && D.hetLuc) { const con = Date.parse(D.hetLuc) - Date.now();
    if (con <= 0) { S.g = '01'; S.dn = 'hethan'; S.k = 'binhthuong'; ve(); } else if (con <= 5 * 60e3 && S.k === 'binhthuong') { S.k = 'saphethan'; ve(); } }
  if ((S.dn === 'khoa' || S.dn === 'khoatk') && D.khoaDen && Date.now() / 1000 >= D.khoaDen) { S.dn = 'matkhau'; D.khoaDen = 0; ve(); }
}, 20000);

// <KHO> 0.12.1b T121b-06 (QĐ818: ngăn bên phải trong Trò chuyện; QĐ819: chữ K01–K21; bản vẽ cuối CDO VE-0121b; CPO: lối vào
// chip "Tài liệu · nn" trên đầu cuộc + mục "Tài liệu" ở menu ⋯ hàng thư mục): danh sách, nạp, tìm, xem bản chữ, thay, gỡ tài liệu kho
// của 01 thư mục. Máy chủ: GET /nhomtc/{H15}/kho, …/kho/tim, …/kho/{H16}/chu (chỉ đọc); POST …/kho, …/kho/{H16}/thay; DELETE
// …/kho/{H16}. Chữ máy chủ (c05, c06, c09, c11, c14, c17 – QĐ816) đi qua esc(). Tiền tố khn (kn đã dùng cho màn Kỹ năng).
const CHU_KHN = {   // QĐ819 cột A; K07 chia 03 dạng theo CPO 11/12 00:04
  K01: 'Tài liệu', K02: 'Nạp tài liệu', K03: 'Tìm tài liệu', K04: 'PDF, Word, Excel · mỗi tệp tối đa 300 MB', K05: 'Đang đẩy lên Drive', K06: 'Đang đọc',
  K07pdf: 'Đã đọc · {n} trang · {ngày}', K07xls: 'Đã đọc · {n} trang tính · {ngày}', K07doc: 'Đã đọc · {ngày}', K08: 'Đọc lỗi', K09: 'Chỉ đọc một phần',
  K07quet: 'Đã đọc · {n}/{tổng} trang · {ngày}', quet: '{tên}: trang {trang} là ảnh quét, chưa đọc được chữ.',   // QĐ821 (ảnh 509 cột A) · câu QĐ699
  K10: 'Bản mới của {tên cũ}', K11a: 'Xem bản chữ', K11b: 'Gỡ khỏi kho', K12: 'Gỡ {tên} khỏi kho?', K13: 'AI không đọc tài liệu này nữa. Tệp gốc vẫn còn trên Google Drive.',
  K14a: 'Gỡ', K14b: 'Hủy', K15: 'Đã gỡ {tên} khỏi kho.', K16: 'Đang đọc bản mới. AI vẫn dùng bản cũ tới khi đọc xong.',
  K17: 'Bản mới đọc lỗi nên AI vẫn dùng bản cũ. Nạp lại tệp này.', K18: 'Thư mục này chưa có tài liệu. Nạp PDF, Word, Excel để AI đọc khi trả lời.',
  K19: 'Đang nạp {n}/{tổng}', K20: 'Không có tài liệu khớp "{từ}".',
  thay: 'Thay bằng bản mới',   // QĐ822 #1 – mục menu ⋯ dòng tài liệu (bản vẽ cuối CDO M8)
  dong: 'Đóng', lai: 'Quay lại',
  // M12 Khôi phục (QĐ817 dòng T121b-06; bản vẽ CDO điểm T4) – chữ QĐ822 #2–#9
  cu: 'Bản cũ', cuGoiy: 'Khôi phục là tải lại tệp gốc từ Google Drive rồi đọc lại.', cuThay: 'Đã thay · {ngày}', cuGo: 'Đã gỡ · {ngày}',
  kp: 'Khôi phục', kpHoi: 'Khôi phục {tên}?', kpThan: 'Tải lại tệp gốc từ Google Drive và đọc lại.', kpThan2: '{tên} chuyển vào mục Bản cũ.',
  daGo: 'Tài liệu này đã gỡ khỏi kho.'};   // QĐ825 – M11 bấm mục nguồn của tài liệu đã gỡ (QĐ820)
const KHN_MA_RE = /^[0-9A-Z]{26}$/;   // mã H16 (ULID) – kiểm trước khi ghép đường gọi máy chủ (CDA M11-13)
// giữ cụm trên 01 dòng (Quychuan 121) bằng dấu cách không ngắt – như bản vẽ cuối (CUM), không đổi chữ
const KHN_CUM = ['ký tự', 'kết nối', 'tối đa', 'tài liệu', 'Nạp lại', 'nạp lại', 'Tách nhỏ', 'Tách tệp', 'Google Drive', 'bản cũ', 'bản mới', 'tệp này', 'Thư mục', 'trả lời',
  'còn lại', 'giữa chừng', '300 MB', 'trong kho', 'đã có', 'quá lớn', 'giống hệt', 'đọc xong', 'tới khi', 'tài khoản', 'không đọc', 'vẫn còn', 'đọc lỗi', 'vẫn dùng'];
const KHN = {ma: null, ten: '', ds: null, drive: null, q: '', kq: null, xem: null, moDong: null, hen: 0, henTim: 0, lan: 0, nap: null, chip: null, chipLan: 0, chon: null, go: null, cu: null, soCu: 0, cuMo: false};
const KHN_CHO = 3000, KHN_CHO_TIM = 280, KHN_DOAN = 600;   // tự đọc lại khi còn tài liệu đang đẩy / đang đọc; chờ gõ tìm (như ô tìm cuộc P14)
const khnNb = s => KHN_CUM.reduce((a, c) => a.split(c).join(c.replace(/ /g, ' ')), String(s == null ? '' : s));
const khnD = (s, o) => Object.keys(o).reduce((a, k) => a.split('{' + k + '}').join(o[k]), s);
const khnC = s => esc(khnNb(s));
const khnIc = (n, m, c) => icoMau(ICON[n], m, c || 16);
const khnMb = () => S.xem === 'mb';
const khnDuong = (ma, duoi) => '/nhomtc/' + encodeURIComponent(ma) + '/kho' + (duoi || '');
const khnLoi = e => (e && e.ct && typeof e.ct === 'object' && e.ct.chu) || (e && e.message) || '';
async function khnGoi(cach, duong, tep) {   // DELETE / POST thân tệp + đầu báo x-ten-tep (api() chỉ GET / POST JSON)
  let r;
  try { r = await fetch('/api' + duong, {method: cach, credentials: 'same-origin', body: tep || undefined,
    headers: Object.assign({'X-IGM360': '1'}, tep ? {'Content-Type': tep.type || 'application/octet-stream', 'x-ten-tep': encodeURIComponent(tep.name)} : {})}); }
  catch (e) { S.k = 'matketnoi'; ve(); const m = new Error(''); m.matKetNoi = true; throw m; }   // dải mất kết nối chung (QĐ361)
  const d = await r.json().catch(() => ({}));
  if (r.status === 401 && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); }
  if (!r.ok) { const ct = d.detail, e = new Error(typeof ct === 'string' ? ct : (ct && ct.chu) || ''); e.status = r.status; e.ct = ct; throw e; }
  return d;
}
function khnBaoLoi(e) { if (e && !e.matKetNoi && e.status !== 401) { const t = khnLoi(e); if (t) bao(khnNb(t), 'loi'); } }
// ---- chip "Tài liệu · nn" (M1): cuộc thuộc thư mục; thư mục rỗng → "Tài liệu"; cuộc ngoài thư mục → không có chip
async function khnChip(ma) {
  const lan = ++KHN.chipLan; KHN.chip = ma || null; const cu = $('#khn-chip'); if (cu) cu.remove();
  if (!ma) return;
  let n; try { n = ((await api(khnDuong(ma))).tailieu || []).length; } catch (e) { return; }
  if (lan === KHN.chipLan) khnVeChip(n);
}
function khnVeChip(n) {
  const dau = $('#p08 .tc-dau'), cu = $('#khn-chip'); if (cu) cu.remove(); if (!dau || !KHN.chip) return;
  const h = '<button type="button" class="tt-moc-nut khn-chip" id="khn-chip" data-khn-mo="' + esc(KHN.chip) + '" aria-haspopup="dialog">' + khnIc('files', 'var(--chu)', 16)
    + '<span>' + esc(CHU_KHN.K01 + (n ? ' · ' + hai(n) : '')) + '</span></button>';
  const vt = dau.querySelector(':scope > .vi-tri'), td = $('#tc-tieude');   // máy tính: trước cụm chuông · loa · chế độ; điện thoại: phải tên cuộc
  if (!khnMb() && vt) vt.insertAdjacentHTML('beforebegin', h); else if (td) td.insertAdjacentHTML('afterend', h); else dau.insertAdjacentHTML('beforeend', h);
}
// ---- menu ⋯ (M8 dòng tài liệu; T2 hàng thư mục) – khuôn .tha .ht-menu .tha-muc như menu ⋯ của cuộc, nổi, canh mép phải nút
function khnMenu(nut, html) {
  const goc = khnMb() ? $('#app') : $('#khung'); let e = $('#tha-khn');
  if (!e || e.parentElement !== goc) { if (e) e.remove(); goc.insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-khn" hidden></div>'); e = $('#tha-khn'); }
  const dang = !e.hidden && e.dataset.nut === nut.dataset.khnBa + '|' + nut.dataset.khnTm; dongTha(); if (dang) return;
  e.innerHTML = '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_P14B.them) + '">' + html + '</div>'; e.hidden = false; e.dataset.nut = nut.dataset.khnBa + '|' + nut.dataset.khnTm;
  const hang = nut.closest('.ht-hang'); if (hang) hang.classList.add('mo');
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  Object.assign(e.style, {position: 'fixed', right: 'auto', left: v['left'] + 'px', top: v['top'] + 'px', zIndex: 90});
  const dau = e.querySelector('[role="menuitem"]'); if (dau) dau.focus();
}
const khnMuc = (ic, chu, them) => '<button type="button" class="tha-muc" role="menuitem" tabindex="-1"' + them + '>' + khnIc(ic, 'var(--chu)', 16) + '<span>' + esc(chu) + '</span></button>';
// ---- T124-09 M6 (QĐ834, QĐ835, QĐ842 bản vẽ VB_m6_menu / VB_m6_xoa / VB_m6_xoa_rong): menu ⋯ hàng thư mục trò chuyện + hộp xóa
const CHU_M6 = {
  tieu: "Xóa thư mục \"{tên}\"?",   // T6-03 (QĐ854)
  cuoc: "{n} cuộc trò chuyện chuyển ra ngoài thư mục, giữ nguyên nội dung.",   // T6-04 (n = 0 thì bỏ dòng) (QĐ854, QĐ855)
  tailieu: "{m} tài liệu bị gỡ khỏi kho, AI không đọc nữa. Tệp gốc vẫn còn trên Google Drive.",   // T6-05 (QĐ854) (m = 0 thì bỏ dòng)
  trithuc: "{k} mục tri thức dựa vào các tài liệu này hết hiệu lực.",   // T6-06 (QĐ854) (k = 0 thì bỏ dòng)
  rong: "Thư mục trống, xóa không ảnh hưởng gì khác.",   // T6-07 (QĐ854) (n = m = 0)
  nut: "Xóa thư mục",   // T6-08 (QĐ854) (nút chính; nút phụ "Hủy" dùng lại)
  khongHt: "Không hoàn tác được. Muốn dùng lại tài liệu thì nạp lại từ Google Drive.",   // T6-09 (QĐ854) (m > 0 hoặc k > 0)
};
// QĐ851 (bản vẽ VB_m6_icon / VB_m6_icon_rong): bảng chọn icon thư mục – 28 icon trong từ điển 5.17, lưới 07 cột, ô lọc, "Bỏ icon" về icon thư mục.
// Phần lấy từ mã nguồn bên thứ ba (commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): bảng chọn icon `pickIcon` –
// viết lại: đóng menu ⋯, bảng mới cùng neo nút ⋯; ô lọc theo tên, lọc không ra thì 01 dòng báo; bấm ô → lưu rồi đóng. Đã đổi: tên lọc là tên
// tiếng Việt (T6-11), không phải tên icon; lưu qua POST /nhomtc/{ma}/ten có sẵn (trường icon, 0 cột mới); "Bỏ icon" lưu 'folder'.
const CHU_M6IC = {
  doiIcon: "Đổi icon",   // T6-02 (QĐ854)
  loc: "Lọc theo tên icon", bo: "Bỏ icon", rong: "Không có icon nào tên chứa \"{q}\".",   // T6-10 (QĐ854)
};
ICON['palette'] = ICON['palette'] || svgLucide('palette', ['M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z',
  '<circle cx="13.5" cy="6.5" r=".5" fill="currentColor" />', '<circle cx="17.5" cy="10.5" r=".5" fill="currentColor" />',
  '<circle cx="6.5" cy="12.5" r=".5" fill="currentColor" />', '<circle cx="8.5" cy="7.5" r=".5" fill="currentColor" />']);   // Lucide (ISC) – bản vẽ Banve_Cuoi dòng 85
function khnMenuTm(nut) {   // Ghim lên đầu / Bỏ ghim · Đổi tên · Đổi icon · Tài liệu │ Xóa (T6-01, T6-02)
  const ma = nut.dataset.khnTm, n = (D.nhom || []).find(x => x.id === ma) || {}, m = (k, ic, chu) => khnMuc(ic, chu, ' data-khn-tmviec="' + k + '" data-khn-id="' + esc(ma) + '"');
  khnMenu(nut, (n.ghim_luc ? m('boGhim', 'pin-off', CHU_P14B.boGhim) : m('ghim', 'pin', CHU_TC['3'][0])) + m('doiTen', 'pencil', CHU_TC['3'][2]) + m('doiIcon', 'palette', CHU_M6IC.doiIcon)
    + khnMuc('files', CHU_KHN.K01, ' data-khn-mo="' + esc(ma) + '"') + '<div class="ht-vach" role="separator"></div>'
    + '<button type="button" class="tha-muc ht-xoa" role="menuitem" tabindex="-1" data-khn-tmviec="xoa" data-khn-id="' + esc(ma) + '">' + khnIc('trash-2', 'var(--canh)', 16)
    + '<span>' + esc(CHU_TC['3'][7]) + '</span></button>'); }
async function m6Lam(viec, ma, t) {
  if (viec === 'ghim' || viec === 'boGhim') { dongTha(); if (await p14Lam(viec, () => api('/nhomtc/' + encodeURIComponent(ma) + '/ghim', {ghim: viec === 'ghim'}))) { await p14NapNhom(); veDsHt(); } }
  else if (viec === 'doiTen') m6DoiTen(ma);
  else if (viec === 'doiIcon') m6MoIcon(ma, '');
  else if (viec === 'chonIcon' || viec === 'boIcon') await m6LuuIcon(ma, viec === 'boIcon' ? 'folder' : t.dataset.ic);
  else if (viec === 'xoa') await m6HopXoa(ma);
  else if (viec === 'xoaThat') await m6Xoa(ma); }
function m6DoiTen(ma) {   // như "Tạo thư mục": ô nhập tại hàng (≤ 80), Enter lưu · Esc bỏ · rời ô lưu
  dongTha(); const b = document.querySelector('#ds-ht [data-p14-nhom="' + CSS.escape(ma) + '"]'), h = b && b.closest('.ht-hang'), n = (D.nhom || []).find(x => x.id === ma); if (!h || !n) return;
  h.classList.add('sua'); h.innerHTML = icoMau(m6IcNhom(n.icon), 'var(--phu)', 16) + '<input class="ht-ten" maxlength="80" aria-label="' + esc(CHU_TC['3'][2]) + '">';
  const o = h.querySelector('input'); o.value = n.ten || ''; o.focus(); o.select(); let xong = false;
  const luu = async huy => { if (xong) return; xong = true; const v = o.value.trim();
    if (huy || !v || v === n.ten) { veDsHt(); return; }
    if (await p14Lam('doiTen', () => api('/nhomtc/' + encodeURIComponent(ma) + '/ten', {ten: v}))) { await p14NapNhom(); p14VeLoc(); } veDsHt(); };
  o.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); luu(false); } else if (ev.key === 'Escape') { ev.preventDefault(); luu(true); } });
  o.addEventListener('blur', () => luu(false)); }
function m6LuoiIcon(ma, q, cur) {   // lưới 07 cột; lọc theo tên (không phân biệt hoa thường); không ra → 01 dòng T6-10
  const k = q.trim().toLowerCase(), ds = k ? M6_ICON.filter(x => x[1].toLowerCase().includes(k)) : M6_ICON;
  return !ds.length ? '<div class="m6ic-rong" role="status">' + esc(CHU_M6IC.rong.replace('{q}', q.trim())) + '</div>' : ds.map(([n, ten]) =>
    '<button type="button" class="m6ic-o' + (n === cur ? ' on' : '') + '" role="option" aria-selected="' + (n === cur) + '" aria-label="' + esc(ten) + '" title="' + esc(ten)
    + '" data-khn-tmviec="chonIcon" data-khn-id="' + esc(ma) + '" data-ic="' + esc(n) + '">' + icoMau(ICON[n], n === cur ? 'var(--xanh-chu)' : 'var(--chu)', khnMb() ? 20 : 18) + '</button>').join(''); }
function m6MoIcon(ma, q) {   // mở tại chỗ menu ⋯ (cùng neo nút ⋯ của hàng): mép phải canh nút, thiếu chỗ thì lật lên, cách mép màn 08
  dongTha(); const nut = document.querySelector('#ds-ht [data-khn-tm="' + CSS.escape(ma) + '"]'), n = (D.nhom || []).find(x => x.id === ma); if (!nut || !n) return;
  const goc = khnMb() ? $('#app') : $('#khung'); let e = $('#tha-khic'); if (e) e.remove();
  goc.insertAdjacentHTML('beforeend', '<div class="tha" id="tha-khic" role="dialog" aria-label="' + esc(CHU_M6IC.doiIcon) + '"><div class="m6ic-dau"><label class="m6ic-loc">'
    + icoMau(ICON.search, 'var(--phu)', 16) + '<input type="text" placeholder="' + esc(CHU_M6IC.loc) + '" aria-label="' + esc(CHU_M6IC.loc) + '"></label>'
    + '<button type="button" class="btn btn-phu m6ic-bo" data-khn-tmviec="boIcon" data-khn-id="' + esc(ma) + '">' + esc(CHU_M6IC.bo) + '</button></div>'
    + '<div class="m6ic-luoi" role="listbox" aria-label="' + esc(CHU_M6IC.doiIcon) + '">' + m6LuoiIcon(ma, q, n.icon) + '</div></div>');
  e = $('#tha-khic'); const hang = nut.closest('.ht-hang'); if (hang) hang.classList.add('mo');
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  Object.assign(e.style, {position: 'fixed', right: 'auto', left: v['left'] + 'px', top: v['top'] + 'px', zIndex: 90});
  const o = e.querySelector('input'); o.value = q; o.addEventListener('input', () => { e.querySelector('.m6ic-luoi').innerHTML = m6LuoiIcon(ma, o.value, n.icon); });
  e.addEventListener('keydown', ev => { if (ev.key !== 'Escape') return; ev.preventDefault(); dongTha();   // Esc: con trỏ về nút ⋯; nút ẩn (hết rê) thì về hàng thư mục
    const v = nut.offsetParent ? nut : hang && hang.querySelector('[data-p14-nhom]'); if (v) v.focus(); });
  o.focus(); }
async function m6LuuIcon(ma, ic) {   // chỉ gửi icon – máy chủ giữ tên hiện có (không ghi đè tên vừa đổi ở thẻ khác)
  const n = (D.nhom || []).find(x => x.id === ma); dongTha(); if (!n || !ic || ic === (n.icon || 'folder')) return;
  if (await p14Lam('doiIcon', () => api('/nhomtc/' + encodeURIComponent(ma) + '/ten', {icon: ic}))) { await p14NapNhom(); veDsHt(); } }
const m6Cum = s => s.replace(/^(\d+) /, '$1\u00a0')   // không tách cụm từ khi xuống dòng (Quychuan dòng 121)
  .replace(/(giữ|nội|hiệu|nạp|Google|[Tt]hư|tài|tri|trò|hoàn) (nguyên|dung|lực|lại|Drive|mục|liệu|thức|chuyện|tác)/g, '$1\u00a0$2');
async function m6HopXoa(ma) {   // hộp 03 dòng đếm (GET /nhomtc/{ma}/xoa, chỉ đọc) – 0 confirm()
  dongTha(); const n = (D.nhom || []).find(x => x.id === ma); if (!n) return;
  let d; try { d = await api('/nhomtc/' + encodeURIComponent(ma) + '/xoa'); } catch (e) { bao(e.message || String(e), 'loi'); return; }
  const C = CHU_M6, p = (chu, lop) => '<p' + (lop ? ' class="' + lop + '"' : '') + '>' + esc(m6Cum(chu)) + '</p>';
  const ds = (d.so_cuoc ? p(C.cuoc.replace('{n}', so2(d.so_cuoc))) : '') + (d.so_tailieu ? p(C.tailieu.replace('{m}', so2(d.so_tailieu))) : '')
    + (d.so_trithuc ? p(C.trithuc.replace('{k}', so2(d.so_trithuc))) : '');
  const h = '<div class="hop" role="dialog" aria-modal="true" aria-labelledby="m6x-t"><div class="hop-dau">' + icoMau(ICON['trash-2'], 'var(--chu)', 18)
    + '<b id="m6x-t" class="f1">' + esc(C.tieu.replace('{tên}', n.ten || '')) + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_TC['20'][6]) + '">' + icoMau(ICON.x, 'var(--phu)', 16) + '</button></div>'
    + '<div class="hop-than">' + (ds || p(C.rong)) + (d.so_tailieu || d.so_trithuc ? p(C.khongHt, 'm6-phu') : '') + '</div>'
    + '<div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_P14B.huy) + '</button>'
    + '<button type="button" class="btn btn-chinh" data-khn-tmviec="xoaThat" data-khn-id="' + esc(ma) + '">' + icoMau(ICON['trash-2'], 'currentColor', 16) + esc(C.nut) + '</button></div></div>';
  const e = $('#h-m6xoa'); if (e) e.innerHTML = h; else $('#khung').insertAdjacentHTML('beforeend', '<div class="lop" id="h-m6xoa" hidden>' + h + '</div>');
  mo('h-m6xoa'); const nh = $('#h-m6xoa .hop-chan [data-dong]'); if (nh) nh.focus(); }
async function m6Xoa(ma) {
  const nut = $('#h-m6xoa [data-khn-tmviec="xoaThat"]'); if (nut) nut.disabled = true;
  try { await api('/nhomtc/' + encodeURIComponent(ma) + '/xoa', {}); }
  catch (e) { if (nut) { nut.disabled = false; nut.focus(); } bao((e.ct && e.ct.chu) || e.message || String(e), 'loi'); return; }   // 409: tiêu điểm ở lại trong hộp (Quychuan dòng 445)
  dongHop(); if (P14.nhom === ma) P14.nhom = null; if (KHN.ma === ma) khnDong();
  await p14NapNhom(); p14VeLoc(); await napDsHt(); }
function khnMenuDong(nut) {
  if (KHN.the === 'dh' && !KHN.xem && !KHN.cuMo) { m9MenuDh(nut); return; }   // M9 Đã học
  if (KHN.cuMo) { const c = (KHN.cu || []).find(y => y.id === nut.dataset.khnBa); if (c) khnMenu(nut, khnMuc('archive-restore', CHU_KHN.kp, ' data-khn-viec="kp" data-khn-id="' + esc(c.id) + '"')); return; }   // M12
  const vach = '<div class="ht-vach" role="separator"></div>', x = (KHN.ds || []).find(y => y.id === nut.dataset.khnBa);
  if (!x) { const g = (KHN.gan || []).find(y => y.id === nut.dataset.khnBa); if (g) khnMenu(nut, m9MucGhim(g) + vach + khnMuc('file-x', CHU_KHN.K11b, ' data-khn-gogan="' + esc(g.id) + '"')); return; }
  const doc = x.tt === 'xong' || x.tt === 'cat', id = ' data-khn-id="' + esc(x.id) + '"';
  khnMenu(nut, m9MucGhim(x) + vach + (doc ? khnMuc('eye', CHU_KHN.K11a, ' data-khn-viec="xem"' + id) + khnMuc('replace', CHU_KHN.thay, ' data-khn-viec="thay"' + id) : '')
    + khnMuc('file-x', CHU_KHN.K11b, ' data-khn-viec="go"' + id));
}
// ---- 0.12.4 T124-12 M9 (QĐ841; bản vẽ CDO 155 M9 – m9_hd, m9_hoc, m9_rong, m9_them, m9_tl, m9_tl_them, m9_tl_tai, m9_tl_link, m9_tl_menu, m9_moi;
// chữ T9-01…T9-22 duyệt QĐ854): khung thư mục 03 thẻ Hướng dẫn · Đã học · Tài liệu trên ngăn kho đã duyệt (QĐ818–QĐ825).
// Máy chủ có sẵn: /nhomtc/{ma}/huongdan (+ mã bộ não) · /dahoc · /tailieu · /tailieu/{h16}/ghim; tìm tệp bộ não /bonao/{ma}/tep/tim.
// Phần lấy từ mã nguồn bên thứ ba (commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): khung project 03 thẻ –
// viết lại: ô hướng dẫn tự lưu sau 0,8 giây ngừng gõ và khi rời ô, đếm n/4.000; danh sách đã học (nội dung, nhãn loại, nguồn · ngày) +
// hộp thêm ghi chú (loại, đếm n/300, nút Thêm tắt khi trống); tài liệu: 03 cách thêm, nhóm ghim / còn lại, ghi chú cuối. Đã đổi: chữ
// tiếng Việt T9, đường máy chủ IGM360, tài liệu kho + tệp bộ não + link chung 01 danh sách, bỏ Repository GitHub (CDA 6.37.15), vai khác
// Chủ không có thẻ Đã học và ô Tìm trong Bộ não (QĐ483), kết quả tìm chỉ tệp .md / .txt (máy chủ chỉ gắn tệp).
const CHU_M9 = {
  hd: 'Hướng dẫn', dh: 'Đã học',   // T9-01 (thẻ thứ 03 dùng K01)
  hdGy: 'Hướng dẫn riêng cho thư mục này. Ví dụ: báo số theo VNĐ, làm tròn đến nghìn.',   // T9-02 (QĐ854) (bỏ ví dụ thứ 02 "gọi khách là anh, chị": giao diện không xưng "anh" – bài y38; CPO duyệt)
  hdGhep: 'Ghép vào đầu mỗi lượt trò chuyện trong thư mục này', daLuu: 'Đã lưu', kyTu: '{n}/4.000 ký tự', dangLuu: 'Đang lưu…',   // T9-03 (QĐ854) ("Đang lưu…" có sẵn)
  get hdLoi() { return (typeof xh === 'function' ? xh : String)('Chưa lưu được hướng dẫn. {Gọi} thử lại.'); }, get gcLoi() { return (typeof xh === 'function' ? xh : String)('Chưa lưu được ghi chú. {Gọi} thử lại.'); },   // TAM (CTO HOI-T12412 (4)) – khuôn T7-05
  get dhGy() { return (typeof xh === 'function' ? xh : String)('AI tự ghi trong lúc làm việc ở thư mục này. {Gọi} sửa, gỡ, thêm được.'); },   // T9-04 (QĐ854)
  them: 'Thêm ghi chú', themGy: 'Thêm một điều AI cần nhớ về thư mục này',   // T9-05, T9-06 (QĐ854)
  loai: [['suthat', 'Sự thật'], ['trithuc', 'Tri thức'], ['quyetdinh', 'Quyết định'], ['cauhoi', 'Câu hỏi']],   // T9-07 (QĐ601; 04 tệp sổ QĐ469)
  dem: '{n}/300', aiGhi: 'AI tự ghi', get banGhi() { return (typeof xh === 'function' ? xh : String)('{Gọi} ghi'); }, themNut: 'Thêm', daThem: 'Đã thêm',   // T9-08, T9-09, T9-17 (QĐ854)
  dhRong: 'Chưa có gì. Cứ trò chuyện và nạp tài liệu vào thư mục, AI sẽ tự ghi dần.',   // T9-10 (QĐ854)
  moi: 'Thư mục vừa tạo xong. Thêm hướng dẫn và tài liệu ở đây, AI dùng chúng cho mọi cuộc trò chuyện trong thư mục này.', hieu: 'Đã hiểu',   // T9-11 (QĐ854, QĐ855)
  themTl: 'Thêm tài liệu', tai: 'Tải từ máy lên', timBn: 'Tìm trong Bộ não', link: 'Dán link',   // T9-13, T9-14 (QĐ854)
  keo: 'Bấm để chọn tệp từ máy (chọn được nhiều), hoặc kéo thả vào đây', timGy: 'Gõ tên tệp hoặc thư mục trong Bộ não',   // T9-15, T9-16 (QĐ854)
  url: 'Dán địa chỉ trang (http:// hoặc https://)', tenGn: 'Tên gợi nhớ (không bắt buộc)',   // T9-18 (QĐ854)
  get link_sai() { return (typeof xh === 'function' ? xh : String)('Địa chỉ chưa đúng. {Gọi} dán địa chỉ bắt đầu bằng http:// hoặc https://.'); },   // T9-18a (QĐ854) (QĐ846)
  get link_noibo() { return (typeof xh === 'function' ? xh : String)('Địa chỉ này chỉ mở được trong mạng nội bộ, AI không gắn được. {Gọi} dán địa chỉ trang công khai.'); },   // T9-18b (QĐ854) (CPO KD-0124)
  tmSo: 'Thư mục · {n} tệp',   // T9-17 (QĐ854) (dòng thư mục ở kết quả tìm + danh sách, cách C CDA 6.37.50)
  linkTt: 'Link · {miền}', nhomGhim: 'Đã ghim · AI đọc trước', nhomCon: 'Còn lại · AI mở khi cần', ghim: 'Ghim', boGhim: 'Bỏ ghim',   // T9-19…T9-21 (QĐ854)
  ghiChu: 'Tệp ghim được AI đọc trước ở mỗi lượt trò chuyện trong thư mục này. Tệp còn lại AI chỉ thấy tên và tự mở khi cần.',   // T9-22 (QĐ854) (cách C)
};
const M9_CUM = ['thư mục', 'trò chuyện', 'tự ghi', 'thêm được', 'cần nhớ', 'ký tự', 'tự mở', 'Bộ não', 'kéo thả', 'không bắt buộc', 'đọc trước', 'mở khi cần',
  'nội bộ', 'công khai', 'tự học', 'nghìn', 'tự ghi dần'];
const M9_HIEU = 'igm360_m9_hieu', M9_DUOI = /\.(md|txt)$/i, M9_CHO_LUU = 800;   // thư mục đã bấm "Đã hiểu" (chỉ trên máy này) · tệp gắn được · chờ ngừng gõ
const m9N = s => M9_CUM.reduce((a, c) => a.split(c).join(c.replace(/ /g, ' ')), khnNb(xh(s)));
const m9C = s => esc(m9N(s));
const m9Chu = () => D.vaiTro === 'chu';
const m9So = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const m9Ngay = s => /^\d{4}-\d{2}-\d{2}/.test(s || '') ? ngay(s) : '';   // ngày hiệu lực của mục sổ (chuỗi ngày, không đổi múi)
const m9Mien = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return String(u || ''); } };
const m9Ten = g => g.mota || (g.loai === 'link' ? m9Mien(g.duongdan) : String(g.duongdan || '').replace(/\/$/, '').split('/').pop());   // thư mục: "/" cuối
const m9SoTep = n => khnD(CHU_M9.tmSo, {n: n < 10 ? dxkSo(n) : m9So(n)});
const m9Hieu = () => { try { const a = JSON.parse(localStorage.getItem(M9_HIEU) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
const m9Moi = () => !!KHN.ma && Array.isArray(KHN.ds) && !KHN.ds.length && !(KHN.gan || []).length && KHN.hd === '' && !m9Hieu().includes(KHN.ma);
const m9TenHang = (ten, ghim) => ghim ? '<div class="khn-tn khn-tng"><span>' + esc(ten) + '</span><span class="khn-ghim" role="img" aria-label="' + esc(CHU_TC['12'][0])
  + '" title="' + esc(CHU_TC['12'][0]) + '">' + khnIc('pin', 'var(--xanh-chu)', 14) + '</span></div>' : '<div class="khn-tn">' + esc(ten) + '</div>';
const m9MucGhim = x => khnMuc(x.ghim ? 'pin-off' : 'pin', x.ghim ? CHU_M9.boGhim : CHU_M9.ghim, ' data-khn-ghim="' + esc(x.id) + '"');   // T9-21: đầu menu ⋯
async function m9Tai(ma) {   // tệp bộ não + link đang gắn; hướng dẫn + mã bộ não (01 lần / lần mở). Lỗi → giữ như cũ, ngăn kho vẫn dùng được
  const duong = '/nhomtc/' + encodeURIComponent(ma);
  const [g, h] = await Promise.all([api(duong + '/tailieu').catch(() => null), KHN.hd == null ? api(duong + '/huongdan').catch(() => null) : null]);
  if (KHN.ma !== ma) return;
  if (g) KHN.gan = g.tailieu || [];
  if (h) Object.assign(KHN, {hd: h.huongdan || '', bn: h.bonao || ''});
}
function m9HtmlKt() {   // T9-01: 03 thẻ (vai khác Chủ: 02 thẻ – QĐ483)
  const t = (k, ic, chu) => '<button type="button" class="tab' + (KHN.the === k ? ' on' : '') + '" role="tab" aria-selected="' + (KHN.the === k) + '" data-khn-the="' + k + '">'
    + khnIc(ic, KHN.the === k ? 'var(--xanh-chu)' : 'var(--phu)', 16) + '<span>' + esc(chu) + '</span></button>';
  return t('hd', 'scroll-text', CHU_M9.hd) + (m9Chu() ? t('dh', 'brain', CHU_M9.dh) : '') + t('tl', 'files', CHU_KHN.K01);
}
function m9The(k) {
  if (k === 'dh' && !m9Chu()) return; m9XaHd(); dongTha(); KHN.the = k; khnVeDau(); khnVeThan();
  if (k === 'dh' && KHN.dh == null) m9TaiDh();
  const b = document.querySelector('#khn-kt [data-khn-the="' + k + '"]'); if (b) b.focus();
}
function m9DoiTen() {   // T9-12: đổi tên tại đầu ngăn – Enter lưu · Esc bỏ · rời ô lưu (≤ 80 như "Tạo thư mục")
  const e = $('#khn-td'), ma = KHN.ma; if (!e || !ma) return;
  e.outerHTML = '<input class="khn-tenmoi" id="khn-tenmoi" maxlength="80" aria-label="' + esc(CHU_TC['3'][2]) + '">';
  const o = $('#khn-tenmoi'), cu = KHN.ten; o.value = cu; o.focus(); o.select(); let xong = false;
  const luu = async huy => { if (xong) return; xong = true; const v = o.value.trim();
    if (!huy && v && v !== cu && await p14Lam('doiTen', () => api('/nhomtc/' + encodeURIComponent(ma) + '/ten', {ten: v}))) {
      if (KHN.ma === ma) KHN.ten = v; await p14NapNhom(); p14VeLoc(); veDsHt(); }
    if (KHN.ma === ma) { khnVeDau(); const n = $('#khn-dau [data-khn-doiten]'); if (n) n.focus(); } };
  o.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); luu(false); } else if (ev.key === 'Escape') { ev.preventDefault(); luu(true); } });
  o.addEventListener('blur', () => luu(false));
}
// ---- thẻ Hướng dẫn (T9-02, T9-03; QĐ196 ≤ 4.000)
function m9VeHd(e) {
  e.innerHTML = '<textarea class="khn-hd" id="khn-hd" maxlength="4000" aria-label="' + esc(CHU_M9.hd) + '" aria-describedby="khn-hdtt" placeholder="' + m9C(CHU_M9.hdGy) + '"'
    + (KHN.hd == null ? ' disabled' : '') + '></textarea><div class="khn-hdc"><span>' + m9C(CHU_M9.hdGhep) + '</span><span id="khn-hdtt" role="status"></span></div>';
  $('#khn-hd').value = KHN.hd || ''; m9VeLuu();
}
function m9VeLuu() {
  const e = $('#khn-hdtt'), o = $('#khn-hd'); if (!e || !o) return; const dem = m9C(khnD(CHU_M9.kyTu, {n: m9So(o.value.length)}));
  e.innerHTML = KHN.hdTt === 'dang' ? esc(CHU_M9.dangLuu) + ' · ' + dem : KHN.hdTt === 'loi' || KHN.hd == null ? dem
    : khnIc('circle-check', 'var(--dat)', 14) + esc(CHU_M9.daLuu) + ' · ' + dem;
}
function m9GoHd() { const o = $('#khn-hd'), ma = KHN.ma; if (!o || !ma) return; KHN.hdTt = 'dang'; m9VeLuu(); clearTimeout(KHN.hdHen);
  KHN.hdHen = setTimeout(() => m9LuuHd(ma, o.value), M9_CHO_LUU); }
function m9XaHd() {   // đẩy ngay phần đang chờ: rời ô, đổi thẻ, đóng ngăn
  if (!KHN.hdHen) return; clearTimeout(KHN.hdHen); KHN.hdHen = 0; const o = $('#khn-hd'); if (o && KHN.ma) m9LuuHd(KHN.ma, o.value); }
async function m9LuuHd(ma, v) {
  KHN.hdHen = 0; let r;
  try { r = await api('/nhomtc/' + encodeURIComponent(ma) + '/huongdan', {huongdan: v}); }
  catch (e) { if (!e.matKetNoi && e.status !== 401) bao(m9N(CHU_M9.hdLoi), 'loi'); if (KHN.ma === ma && !KHN.hdHen) { KHN.hdTt = 'loi'; m9VeLuu(); } return; }
  if (KHN.ma !== ma) return; KHN.hd = r.huongdan || ''; if (!KHN.hdHen) { KHN.hdTt = ''; m9VeLuu(); }
}
// ---- thẻ Đã học (T9-04…T9-10; chỉ Chủ – QĐ483)
async function m9TaiDh() {
  const ma = KHN.ma; let r;
  try { r = await api('/nhomtc/' + encodeURIComponent(ma) + '/dahoc'); }
  catch (e) { if (KHN.ma === ma) { KHN.dh = []; if (KHN.the === 'dh' && !KHN.xem && !KHN.cuMo) khnVeThan(); } khnBaoLoi(e); return; }
  if (KHN.ma !== ma) return; KHN.dh = r.muc || []; if (KHN.the === 'dh' && !KHN.xem && !KHN.cuMo) khnVeThan();
}
const m9TenLoai = l => (CHU_M9.loai.find(x => x[0] === l) || [l, l])[1];
const m9HtmlMuc = m => '<div class="bn-muc"><div class="bn-ct"><div class="bn-nd">' + esc(m.noidung) + '</div><div class="bn-meta">'
  + (m.khoa ? '<span class="bn-the">' + bnI('lock', 'var(--phu)', 12) + esc(CHU_BN.khoa) + '</span>' : '') + '<span class="bn-the">' + esc(m9TenLoai(m.loai))   // T1-05, QĐ848: nhãn Khóa như màn Tệp tin (CDO SOAT bcc66c4)
  + '</span><span>' + esc(xh(m.anh_ghi ? CHU_M9.banGhi : CHU_M9.aiGhi)) + (m9Ngay(m.tu) ? ' · ' + m9Ngay(m.tu) : '') + '</span></div></div>'
  + (m.khoa ? '' : '<button type="button" class="nut-ico khn-ba" data-khn-ba="' + esc(m.ma) + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">'
    + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button>') + '</div>';   // menu ⋯ Sửa · Gỡ = hộp M1 (CPO HOI-T12412 (1)); mục đã khóa không có menu
function m9MenuDh(nut) {
  const m = (KHN.dh || []).find(y => y.ma === nut.dataset.khnBa); if (!m || m.khoa) return; const id = ' data-khn-id="' + esc(m.ma) + '"';
  khnMenu(nut, khnMuc('pencil', CHU_BN.sua, ' data-khn-dhviec="sua"' + id) + '<div class="ht-vach" role="separator"></div>'
    + '<button type="button" class="tha-muc ht-xoa" role="menuitem" tabindex="-1" data-khn-dhviec="go"' + id + '>' + khnIc('circle-x', 'var(--canh)', 16) + '<span>' + esc(CHU_BN.go) + '</span></button>');
}
function m9HopDh(k, ma) {   // hộp Sửa / Gỡ của màn Bộ não (M1): ô lý do không bắt buộc (QĐ839), trần nội dung như máy chủ
  dongTha(); const m = (KHN.dh || []).find(y => y.ma === ma); if (!m || !KHN.bn) return;
  if (k === 'sua') bnHop('pencil', CHU_BN.suaT, '<div><label for="bn-nd">' + esc(CHU_BN.noiDung) + '</label><textarea id="bn-nd" maxlength="' + BN_TRAN.noidung + '">' + esc(m.noidung) + '</textarea></div>' + bnOLyDo(),
    '<button type="button" class="btn btn-chinh" data-khn-dhluu="' + esc(ma) + '">' + esc(CHU_BN.luu) + '</button>');
  else bnHop('circle-x', CHU_BN.goT, '<p>' + cum(CHU_BN.goThan()) + '</p>' + bnOLyDo(),
    '<button type="button" class="btn btn-chinh" data-khn-dhgo="' + esc(ma) + '">' + khnIc('circle-x', 'currentColor', 16) + esc(CHU_BN.go) + '</button>');
}
async function m9DhGhi(k, ma, nut) {   // 01 thao tác = 01 commit sổ tri thức bộ não của thư mục (đường M1 có sẵn)
  const bn = KHN.bn; if (!bn || nut.disabled) return; nut.disabled = true;
  const than = k === 'sua' ? {ma, noidung: ($('#bn-nd') || {}).value || '', lydo: bnLyDo()} : {ma, lydo: bnLyDo()};
  let r; try { r = await api('/bonao/' + encodeURIComponent(bn) + '/trithuc/' + k, than); }
  catch (e) { nut.disabled = false; khnBaoLoi(e); if (e.ct && (e.ct.ma === 'khong_con' || e.ct.ma === 'da_khoa')) { bnDongHop(); await m9TaiDh(); } return; }
  bnDongHop(); await m9TaiDh(); const b = $('#khn-than [data-khn-ghichu]'); if (b) b.focus();
  bao(k === 'sua' ? CHU_BN.daSua : CHU_BN.daGo, 'xong'); clearTimeout(bao.h); const e = $('#tb-msg');   // nút Hoàn tác như M1 (T1-12)
  if (r && r.commit) e.insertAdjacentHTML('beforeend', '<button type="button" class="bn-ht" data-khn-dhht="' + esc(r.commit) + '">' + esc(CHU_BN.hoanTac) + '</button>');
  bao.h = setTimeout(() => { e.hidden = true; }, 10000);
}
async function m9DhHt(commit, nut) {
  const bn = KHN.bn; if (!bn || nut.disabled) return; nut.disabled = true; $('#tb-msg').hidden = true;
  try { await api('/bonao/' + encodeURIComponent(bn) + '/trithuc/hoantac', {commit}); } catch (e) { khnBaoLoi(e); return; }
  if (KHN.ma) await m9TaiDh(); bao(CHU_BN.daHt, 'xong');
}
function m9VeDh(e) {
  const ds = KHN.dh;
  e.innerHTML = '<div class="khn-h1 khn-dhd"><div class="khn-goiy f1">' + m9C(CHU_M9.dhGy) + '</div><button type="button" class="btn btn-phu nho" data-khn-ghichu>'
    + khnIc('plus', 'var(--chu)', 16) + '<span>' + esc(CHU_M9.them) + '</span></button></div>'
    + (ds == null ? '' : !ds.length ? '<div class="khn-rong">' + khnIc('brain', 'var(--phu)', 32) + '<div>' + m9C(CHU_M9.dhRong) + '</div></div>'
      : '<div class="khn-ds">' + ds.map(m9HtmlMuc).join('') + '</div>');
}
function m9HopGc() {   // T9-05…T9-08: ô chữ ≤ 300 + 04 chip loại (≤ 01) + đếm; nút Thêm tắt khi trống
  dongTha(); const cu = $('#h-m9gc'); if (cu) cu.remove();
  const h = '<div class="lop" id="h-m9gc" hidden><div class="hop bn-hop" role="dialog" aria-modal="true" aria-labelledby="m9gc-t"><div class="hop-dau">' + khnIc('plus', 'var(--chu)', 18)
    + '<b id="m9gc-t" class="f1">' + esc(CHU_M9.them) + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_KHN.dong) + '" title="' + esc(CHU_KHN.dong) + '">'
    + khnIc('x', 'var(--phu)', 16) + '</button></div><div class="hop-than"><textarea id="m9-gc" maxlength="300" aria-label="' + esc(CHU_M9.them) + '" placeholder="' + m9C(CHU_M9.themGy) + '"></textarea>'
    + '<div class="khn-loai" role="radiogroup" aria-labelledby="m9gc-t">' + CHU_M9.loai.map(([k, c], i) => '<button type="button" class="chip' + (i ? '' : ' on') + '" role="radio" aria-checked="'
      + !i + '" data-khn-loai="' + k + '">' + esc(c) + '</button>').join('') + '</div><div class="phu t13" id="m9-dem">' + esc(khnD(CHU_M9.dem, {n: 0})) + '</div></div>'
    + '<div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>' + esc(CHU_KHN.K14b) + '</button><button type="button" class="btn btn-chinh" data-khn-luugc disabled>'
    + khnIc('plus', 'currentColor', 16) + esc(CHU_M9.themNut) + '</button></div></div></div>';
  (khnMb() ? $('#app') : $('#khung')).insertAdjacentHTML('beforeend', h); if (khnMb()) $('#h-m9gc').style.position = 'fixed';
  mo('h-m9gc'); $('#m9-gc').focus();
}
function m9DemGc() { const o = $('#m9-gc'), d = $('#m9-dem'), n = $('#h-m9gc [data-khn-luugc]'); if (!o) return;
  if (d) d.textContent = khnD(CHU_M9.dem, {n: o.value.length}); if (n) n.disabled = !o.value.trim(); }
function m9ChonLoai(t) { t.parentElement.querySelectorAll('.chip').forEach(c => { const on = c === t; c.classList.toggle('on', on); c.setAttribute('aria-checked', String(on)); }); }
async function m9LuuGc(nut) {
  const ma = KHN.ma, o = $('#m9-gc'), c = $('#h-m9gc .khn-loai .chip.on'); if (!ma || !o || !o.value.trim() || nut.disabled) return;
  nut.disabled = true;
  try { await api('/nhomtc/' + encodeURIComponent(ma) + '/dahoc', {loai: c ? c.dataset.khnLoai : 'suthat', noidung: o.value.trim()}); }
  catch (e) { nut.disabled = false; if (!e.matKetNoi && e.status !== 401) bao(m9N(CHU_M9.gcLoi), 'loi'); o.focus(); return; }   // tiêu điểm ở lại trong hộp
  dongHop(); if (KHN.ma !== ma) return; KHN.dh = null; await m9TaiDh(); const b = $('#khn-than [data-khn-ghichu]'); if (b) b.focus();
}
// ---- thẻ Tài liệu: khung "Thêm tài liệu" 03 cách (T9-13…T9-18b), ghim (T9-19…T9-22), khối chào (T9-11)
function m9HtmlThem() {
  const c = KHN.them, ch = (k, ic, chu) => '<button type="button" class="chip' + (c === k ? ' on' : '') + '" role="radio" aria-checked="' + (c === k) + '" data-khn-cach="' + k + '">'
    + khnIc(ic, c === k ? 'var(--xanh-chu)' : 'var(--chu)', 16) + '<span>' + m9C(chu) + '</span></button>';   // CDO SOAT bcc66c4: cụm 'Bộ não' không ngắt (Quychuan dòng 121)
  let nd;
  if (c === 'tai') nd = '<button type="button" class="khn-tha" data-khn-nap>' + khnIc('upload', 'var(--phu)', 24) + '<span>' + m9C(CHU_M9.keo) + '</span></button><div class="khn-goiy">' + khnC(CHU_KHN.K04) + '</div>';
  else if (c === 'tim') nd = '<div class="khn-o">' + khnIc('search', 'var(--phu)', 16) + '<input type="search" id="khn-timbn" aria-label="' + esc(CHU_M9.timBn) + '" placeholder="'
    + m9C(CHU_M9.timGy) + '" value="' + esc(KHN.timQ) + '"></div><div id="khn-kqbn">' + m9HtmlKqBn() + '</div>';
  else { const l = KHN.linkLoi;
    nd = '<div><input class="khn-in' + (l ? ' loi' : '') + '" id="khn-url" type="url" maxlength="2000" aria-label="' + m9C(CHU_M9.url) + '" placeholder="' + m9C(CHU_M9.url) + '" value="' + esc(KHN.linkUrl) + '"'
      + (l ? ' aria-invalid="true" aria-describedby="khn-urlloi"' : '') + '>' + (l ? '<div class="khn-loi" id="khn-urlloi" role="alert">' + m9C(CHU_M9[l]) + '</div>' : '') + '</div>'
      + '<input class="khn-in" id="khn-tengn" type="text" maxlength="160" aria-label="' + m9C(CHU_M9.tenGn) + '" placeholder="' + m9C(CHU_M9.tenGn) + '" value="' + esc(KHN.linkTen) + '">'
      + '<div class="khn-ph"><button type="button" class="btn btn-phu" data-khn-them>' + esc(CHU_KHN.K14b) + '</button><button type="button" class="btn btn-chinh" data-khn-link'
      + (l || !KHN.linkUrl.trim() ? ' disabled' : '') + '>' + khnIc('plus', 'currentColor', 16) + esc(CHU_M9.themNut) + '</button></div>'; }
  return '<div class="khn-them" id="khn-them" role="group" aria-label="' + esc(CHU_M9.themTl) + '"><div class="khn-che' + (m9Chu() ? '' : ' hai') + '" role="radiogroup" aria-label="'
    + esc(CHU_M9.themTl) + '">' + ch('tai', 'upload', CHU_M9.tai) + (m9Chu() ? ch('tim', 'search', CHU_M9.timBn) : '') + ch('link', 'link', CHU_M9.link) + '</div>' + nd + '</div>';
}
function m9Them() {   // nút "Thêm tài liệu" bật / tắt khung; "Hủy" của Dán link cũng tắt
  dongTha(); KHN.them = KHN.them ? null : (m9Chu() ? 'tim' : 'tai'); KHN.linkLoi = null; khnVeThan();
  const v = KHN.them ? $('#khn-them .khn-che .chip.on') : $('#khn-nap'); if (v) v.focus();
}
function m9Cach(k) {
  if (k === 'tim' && !m9Chu()) return; KHN.them = k; khnVeThan();
  const v = k === 'tim' ? $('#khn-timbn') : k === 'link' ? $('#khn-url') : $('#khn-them .khn-che .chip.on'); if (v) v.focus();
}
function m9HtmlKqBn() {
  const kq = KHN.timKq, q = KHN.timQ.trim(); if (!q || kq == null) return '';
  if (!kq.length) return '<div class="khn-goiy" role="status">' + khnC(khnD(CHU_KHN.K20, {'từ': q})) + '</div>';
  const daIc = ICON.check ? 'check' : 'circle-check';
  return kq.map(m => { const dd = m.duong + (m.thumuc ? '/' : ''), da = (KHN.gan || []).some(g => g.loai === 'bonao' && g.duongdan === dd), cha = m.duong.includes('/') ? m.duong.slice(0, m.duong.lastIndexOf('/')) : '';
    const phu = m.thumuc ? m9SoTep(m.so_tep || 0) + (cha ? ' · ' + cha : '') : cha;   // thư mục: "Thư mục · NN tệp" (T9-17)
    return '<div class="khn-kqbn">' + khnIc(m.thumuc ? 'folder' : 'file-text', 'var(--chu)', 16) + '<div class="khn-ct"><div class="khn-tn">' + esc(m.ten) + '</div>' + (phu ? '<div class="khn-tt"><span>' + esc(phu) + '</span></div>' : '') + '</div>'
      + (da ? '<span class="khn-da">' + khnIc(daIc, 'var(--dat)', 14) + esc(CHU_M9.daThem) + '</span>'
        : '<button type="button" class="btn btn-phu nho" data-khn-gan="' + esc(m.duong) + '">' + khnIc('plus', 'var(--chu)', 14) + esc(CHU_M9.themNut) + '</button>') + '</div>'; }).join('');
}
function m9GoTim() {   // gõ liền: 01 lượt gọi sau khi ngừng gõ; gan=1: máy chủ chỉ trả mục gắn được (tệp .md / .txt + thư mục, cách C)
  clearTimeout(KHN.timHen); const o = $('#khn-timbn'); KHN.timQ = (o && o.value) || ''; KHN.timKq = null;
  const q = KHN.timQ.trim(), ma = KHN.ma, bn = KHN.bn, ve = () => { const e = $('#khn-kqbn'); if (e) e.innerHTML = m9HtmlKqBn(); };
  if (!q || !bn) { ve(); return; }
  KHN.timHen = setTimeout(async () => { let r; try { r = await api('/bonao/' + encodeURIComponent(bn) + '/tep/tim?kieu=ten&gan=1&q=' + encodeURIComponent(q)); } catch (e) { khnBaoLoi(e); return; }
    if (KHN.ma !== ma || KHN.timQ.trim() !== q) return; KHN.timKq = (r.muc || []).filter(m => m.thumuc || M9_DUOI.test(m.ten || '')); ve(); }, KHN_CHO_TIM);
}
async function m9GanBn(duong, nut) {
  const ma = KHN.ma; if (!ma || nut.disabled) return; nut.disabled = true;
  try { await api('/nhomtc/' + encodeURIComponent(ma) + '/tailieu', {loai: 'bonao', duongdan: duong}); } catch (e) { nut.disabled = false; khnBaoLoi(e); return; }
  if (KHN.ma !== ma) return; await m9Tai(ma); khnVeDs(); const e = $('#khn-kqbn'); if (e) e.innerHTML = m9HtmlKqBn(); const o = $('#khn-timbn'); if (o) o.focus();
}
function m9GoUrl(o) {   // sửa ô địa chỉ → bỏ câu lỗi, nút Thêm bật khi có chữ
  KHN.linkUrl = o.value; if (KHN.linkLoi) { KHN.linkLoi = null; o.classList.remove('loi'); o.removeAttribute('aria-invalid'); o.removeAttribute('aria-describedby'); const l = $('#khn-urlloi'); if (l) l.remove(); }
  const n = $('#khn-them [data-khn-link]'); if (n) n.disabled = !o.value.trim();
}
async function m9GanLink(nut) {   // 400 link_sai / link_noibo → câu dưới ô (T9-18a, T9-18b), viền --canh, nút Thêm tắt
  const url = (KHN.linkUrl || '').trim(), ma = KHN.ma; if (!ma || !url || KHN.linkLoi || nut.disabled) return; nut.disabled = true;
  try { await api('/nhomtc/' + encodeURIComponent(ma) + '/tailieu', {loai: 'link', duongdan: url, mota: (KHN.linkTen || '').trim() || null}); }
  catch (e) { if (KHN.ma !== ma) return; const m = e.ct && e.ct.ma;
    if (m === 'link_sai' || m === 'link_noibo') { KHN.linkLoi = m; khnVeThan(); const o = $('#khn-url'); if (o) o.focus(); } else { nut.disabled = false; khnBaoLoi(e); } return; }
  if (KHN.ma !== ma) return; Object.assign(KHN, {them: null, linkUrl: '', linkTen: '', linkLoi: null}); await m9Tai(ma); khnVeThan(); const b = $('#khn-nap'); if (b) b.focus();
}
async function m9Ghim(id) {   // ghim cách C (CDA 6.37.12): tài liệu kho, tệp bộ não, link
  const ma = KHN.ma, x = (KHN.ds || []).concat(KHN.gan || []).find(y => y.id === id); dongTha(); if (!ma || !x) return;
  try { await api('/nhomtc/' + encodeURIComponent(ma) + '/tailieu/' + encodeURIComponent(id) + '/ghim', {ghim: !x.ghim}); } catch (e) { khnBaoLoi(e); return; }
  if (KHN.ma !== ma) return; await m9Tai(ma); await khnTai(); const b = document.querySelector('#khn-ds [data-khn-ba="' + CSS.escape(id) + '"]'); if (b) b.focus();
}
async function m9GoGan(id) {   // tệp bộ não / link: gỡ khỏi thư mục (tệp trong bộ não giữ nguyên) – báo K15
  const ma = KHN.ma, x = (KHN.gan || []).find(y => y.id === id); dongTha(); if (!ma || !x) return;
  try { await khnGoi('DELETE', '/nhomtc/' + encodeURIComponent(ma) + '/tailieu/' + encodeURIComponent(id)); } catch (e) { khnBaoLoi(e); return; }
  bao(khnNb(khnD(CHU_KHN.K15, {'tên': m9Ten(x)})), 'xong'); if (KHN.ma === ma) { await m9Tai(ma); khnVeDs(); const k = $('#khn-kqbn'); if (k) k.innerHTML = m9HtmlKqBn(); const b = $('#khn-nap'); if (b) b.focus(); }
}
function m9HtmlGan(g) {   // dòng tệp bộ não (đường trong bộ não) / link (T9-19); tệp không còn đọc được → biểu tượng đỏ
  const link = g.loai === 'link', tm = !!g.thumuc, [ic, m, c] = link ? ['circle-check', 'var(--dat)', khnD(CHU_M9.linkTt, {'miền': m9Mien(g.duongdan)})]
    : !g.con ? ['circle-alert', 'var(--canh)', g.duongdan] : ['circle-check', 'var(--dat)', tm ? m9SoTep(g.so_tep || 0) + (g.duongdan.slice(0, -1).includes('/') ? ' · ' + g.duongdan.slice(0, g.duongdan.slice(0, -1).lastIndexOf('/')) : '') : g.duongdan];   // thư mục: số tệp + thư mục cha (như kết quả tìm)
  return '<div class="khn-dong" data-khn-id="' + esc(g.id) + '"><div class="khn-ic">' + khnIc(link ? 'link' : tm ? 'folder' : 'file-text', 'var(--chu)', 18) + '</div><div class="khn-ct">' + m9TenHang(m9Ten(g), g.ghim)
    + '<div class="khn-tt">' + khnIc(ic, m, 14) + '<span>' + esc(c) + '</span></div></div><button type="button" class="nut-ico khn-ba" data-khn-ba="' + esc(g.id) + '" aria-haspopup="menu" aria-label="'
    + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">' + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button></div>';
}
function m9DaHieu() {
  const a = m9Hieu().filter(x => x !== KHN.ma).concat(KHN.ma).slice(-200); try { localStorage.setItem(M9_HIEU, JSON.stringify(a)); } catch (e) {}
  khnVeThan(); const b = $('#khn-nap'); if (b) b.focus();
}
// ---- ngăn (M2–M10)
function khnBo() { ['#khn', '.khn-lop', '.khn-nen'].forEach(q => document.querySelectorAll(q).forEach(e => e.remove())); }
// QĐ716 + bản vẽ M9 (QĐ842, ngăn 420 / 398 px): ngăn thư mục mở ở khổ không phải điện thoại mà khối giữa (lúc cột danh sách mở)
// hẹp hơn bề rộng ngăn → cột tự thu (cờ trang S.thuTam, KHÔNG ghi igm360_tc_thu), kể cả khi người dùng đã tự mở cột; khối giữa
// đủ rộng (1440, 1024) → giữ cột như bản vẽ. Đóng → bỏ cờ, đọc lại khóa (khung xem còn mở thì giữ thu) – như khung xem.
const KHN_RONG = 420;
function khnCot(mo) { if (khnMb()) return; const p = $('#p08'), g = $('#p08 .tc-giua');
  const hep = !!mo && !!g && (p && p.classList.contains('thu-cot') ? !!S.thuTam : g.clientWidth < KHN_RONG);
  S.thuTam = hep || !!XT; veCot(); }
function khnDong() { m9XaHd(); clearTimeout(KHN.hen); clearTimeout(KHN.timHen); clearTimeout(KHN.henTim); KHN.ma = null; KHN.xem = null; KHN.cuMo = false; KHN.lan++; khnBo(); dongTha(); khnCot(false);
  const c = $('#khn-chip'); if (c && !khnMb()) c.focus(); }
async function khnMo(ma) {
  if (!ma) return; dongTha(); khnBo(); clearTimeout(KHN.hen);
  Object.assign(KHN, {ma, ten: p14TenNhom(ma) || '', ds: null, drive: null, q: '', kq: null, xem: null, moDong: null, cu: null, soCu: 0, cuMo: false,
    the: 'tl', hd: null, hdTt: '', hdHen: 0, dh: null, gan: [], bn: '', them: null, timQ: '', timKq: null, linkUrl: '', linkTen: '', linkLoi: null});   // M9 (T124-12)
  const k = '<div class="khn" id="khn" role="dialog" aria-labelledby="khn-td"><div class="khn-keo"></div><div class="khn-dau" id="khn-dau"></div>'
    + '<div class="tabs khn-kt" id="khn-kt" role="tablist"></div><div class="khn-than" id="khn-than"></div></div>';
  if (khnMb()) $('#app').insertAdjacentHTML('beforeend', '<div class="khn-nen"></div>' + k);
  else { const g = $('#p08 .tc-giua'); if (!g) return; khnCot(true); g.insertAdjacentHTML('beforeend', '<div class="khn-lop"></div>' + k); }   // cột thu trước khi gắn ngăn
  khnVeDau(); await m9Tai(ma); if (KHN.ma === ma) await khnTai(true);
}
async function khnTai(dau) {
  const ma = KHN.ma, lan = ++KHN.lan; if (!ma) return; clearTimeout(KHN.hen);
  let d; try { d = await api(khnDuong(ma)); } catch (e) { if (lan !== KHN.lan) return; khnDong(); khnBaoLoi(e); return; }
  if (lan !== KHN.lan || KHN.ma !== ma) return;
  const doiDrive = !KHN.drive || KHN.drive.noi !== !!(d.drive || {}).noi;
  Object.assign(KHN, {ds: d.tailieu || [], drive: d.drive || {noi: true}, ten: d.thumuc || KHN.ten, soCu: d.so_ban_cu || 0});
  if (KHN.chip === ma) khnVeChip(KHN.ds.length);
  if (!KHN.xem && !KHN.cuMo && KHN.the === 'tl') { if (dau || doiDrive || !$('#khn-ds')) khnVeThan(); else khnVeDs(); }   // M9: thẻ khác không vẽ lại (giữ ô đang gõ)
  khnVeDau();
  if (KHN.ds.some(x => x.tt === 'cho' || x.tt === 'dang')) KHN.hen = setTimeout(() => { if (KHN.ma === ma && $('#khn')) khnTai(); }, KHN_CHO);   // trạng thái tự cập nhật
}
function khnVeDau() {
  const e = $('#khn-dau'); if (!e) return; const x = KHN.xem, cu = KHN.cuMo;
  e.innerHTML = (x || cu ? '<button type="button" class="nut-ico" data-khn-lai aria-label="' + esc(CHU_KHN.lai) + '" title="' + esc(CHU_KHN.lai) + '">' + khnIc('chevron-left', 'var(--chu)', 18) + '</button>'
    : icoMau(m6IcNhom(((D.nhom || []).find(n => n.id === KHN.ma) || {}).icon), 'var(--chu)', 18)) + '<div class="khn-ten" id="khn-td">'   // M9: icon + tên thư mục + Đổi tên (T9-12)
    + (x ? esc(x.ten) : cu ? esc(CHU_KHN.cu) + (KHN.ten ? ' <span>· ' + esc(KHN.ten) + '</span>' : '') : esc(KHN.ten)) + '</div>'
    + (x || cu ? '' : '<button type="button" class="nut-ico" data-khn-doiten aria-label="' + esc(CHU_TC['3'][2]) + '" title="' + esc(CHU_TC['3'][2]) + '">' + khnIc('pencil', 'var(--chu)', 16) + '</button>')
    + '<button type="button" class="nut-ico" data-khn-dong aria-label="' + esc(CHU_KHN.dong) + '" title="' + esc(CHU_KHN.dong) + '">' + khnIc('x', 'var(--phu)', 18) + '</button>';
  const kt = $('#khn-kt'); if (kt) { kt.style.display = x || cu ? 'none' : ''; kt.innerHTML = x || cu ? '' : m9HtmlKt(); }
}
function khnTt(x) {   // [icon, màu, chữ] dòng trạng thái (M2)
  if (x.tt === 'cho' && x.ban_cu) return ['replace', 'var(--xanh-chu)', khnD(CHU_KHN.K10, {'tên cũ': x.ban_cu.ten})];
  if (x.tt === 'cho') return ['cloud-upload', 'var(--xanh-chu)', CHU_KHN.K05];
  if (x.tt === 'dang') return ['loader', 'var(--xanh-chu)', CHU_KHN.K06];
  if (x.tt === 'cat') return ['circle-alert', 'var(--xem)', CHU_KHN.K09];
  if (x.tt === 'loi') return ['circle-alert', 'var(--canh)', CHU_KHN.K08];
  // QĐ821: PDF có trang ảnh quét → biểu tượng vàng như "Chỉ đọc một phần" + "{n}/{tổng} trang" (toàn ảnh quét "00/01")
  if (khnQuet(x)) return ['circle-alert', 'var(--xem)', khnD(CHU_KHN.K07quet, {n: hai(x.so_trang || 0), 'tổng': hai(x.so_trang_tong), 'ngày': x.ngay || ''})];
  const k = x.so_trang == null ? CHU_KHN.K07doc : x.duoi === 'pdf' ? CHU_KHN.K07pdf : CHU_KHN.K07xls;
  return ['circle-check', 'var(--dat)', khnD(k, {n: hai(x.so_trang || 0), 'ngày': x.ngay || ''})];
}
const khnXls = x => /^xls/.test(x.duoi || '');
const khnDai = ds => { const r = []; [...new Set(ds.map(Number).filter(Number.isInteger))].sort((a, b) => a - b).forEach(x => { const c = r[r.length - 1]; if (c && x === c[1] + 1) c[1] = x; else r.push([x, x]); });
  return r.map(([a, b]) => a === b ? String(a) : a + '\u2060–\u2060' + b).join(', '); };   // QĐ824 gộp dải (cùng cách docchu.gop_dai), U+2060 giữ 01 cụm
const khnQuet = x => x.duoi === 'pdf' && Array.isArray(x.trang_quet) && x.trang_quet.length > 0 && Number.isInteger(x.so_trang_tong) && x.so_trang_tong > 0;
function khnHtmlDong(x) {
  const [ic, m, c] = khnTt(x), thay = !!x.ban_cu && (x.tt === 'cho' || x.tt === 'dang' || x.tt === 'loi'), mo = !thay && !!x.ghichu && KHN.moDong === x.id;
  const ghi = thay ? (x.tt === 'loi' ? CHU_KHN.K17 : CHU_KHN.K16) : mo ? x.ghichu : '';   // M10: dòng bản mới đứng đầu; M2: mở dòng lỗi / cắt → câu giải thích
  // QĐ821: câu QĐ699 luôn hiện ngay dưới; {tên} ngắt ở "_" như hộp Gỡ / Khôi phục (khnTenNgat – CPO TIẾP-0122), dải trang QĐ824
  const quet = !ghi && khnQuet(x) ? khnD(khnC(CHU_KHN.quet), {'tên': khnTenNgat(x.ten), trang: esc(khnDai(x.trang_quet))}) : '';
  const ct = (x.ghim ? m9TenHang(x.ten, true) : '<div class="khn-tn">' + esc(x.ten) + '</div>') + '<div class="khn-tt">' + khnIc(ic, m, 14) + '<span>' + khnC(c) + '</span></div>'
    + (ghi ? '<div class="khn-ghi">' + khnC(ghi) + '</div>' : quet ? '<div class="khn-ghi">' + quet + '</div>' : '');
  const ba = x.tt === 'cho' || x.tt === 'dang' ? '' : '<button type="button" class="nut-ico khn-ba" data-khn-ba="' + esc(x.id) + '" aria-haspopup="menu" aria-label="'
    + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">' + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button>';
  return '<div class="khn-dong" data-khn-id="' + esc(x.id) + '"><div class="khn-ic">' + khnIc(khnXls(x) ? 'file-spreadsheet' : 'file-text', 'var(--chu)', 18) + '</div>'
    + (!thay && x.ghichu ? '<button type="button" class="khn-ct" data-khn-hang="' + esc(x.id) + '" aria-expanded="' + mo + '">' + ct + '</button>' : '<div class="khn-ct">' + ct + '</div>') + ba + '</div>';
}
const khnNutNap = () => KHN.nap ? '<button type="button" class="btn btn-chinh khn-nap" id="khn-nap" disabled>' + khnIc('loader', 'currentColor', 16) + '<span>' + esc(khnD(CHU_KHN.K19, {n: KHN.nap.n, 'tổng': KHN.nap.tong})) + '</span></button>'
  : '<button type="button" class="btn ' + (KHN.them ? 'btn-phu' : 'btn-chinh') + ' khn-nap" id="khn-nap" data-khn-them aria-expanded="' + !!KHN.them + '">'   // M9 T9-13 (thay K02)
    + khnIc(KHN.them ? 'chevron-up' : 'plus', KHN.them ? 'var(--chu)' : 'currentColor', 16) + '<span>' + esc(CHU_M9.themTl) + '</span></button>';
function khnVeNut() { const n = $('#khn-nap'); if (n) n.outerHTML = khnNutNap(); }
function khnVeThan() {
  const e = $('#khn-than'); if (!e) return; const x = KHN.xem;
  if (x) {   // M7: bản chữ AI đọc – tiêu đề mục "## …" thành dòng đậm
    const r = (KHN.ds || []).find(y => y.id === x.id) || x, [ic, m, c] = khnTt(r);
    e.innerHTML = '<div class="khn-tt">' + khnIc(ic, m, 14) + '<span>' + khnC(c) + '</span></div><div class="khn-banchu">' + khnBanChu(x.chu) + '</div>'; e.scrollTop = 0; return;
  }
  if (KHN.cuMo) { e.innerHTML = '<div class="khn-goiy">' + khnC(CHU_KHN.cuGoiy) + '</div><div class="khn-ds" id="khn-ds"></div>'; e.scrollTop = 0; khnVeDs(); return; }   // M12
  if (KHN.the === 'hd') { m9VeHd(e); return; }
  if (KHN.the === 'dh') { m9VeDh(e); return; }
  const dv = KHN.drive || {noi: true}, mb = khnMb();
  let h = m9Moi() ? '<div class="khn-bao khn-moi">' + khnIc('info', 'var(--tin)', 18) + '<div class="f1">' + m9C(CHU_M9.moi) + '</div><button type="button" class="btn btn-phu nho" data-khn-hieu>'
    + esc(CHU_M9.hieu) + '</button></div>' : '';   // T9-11
  if (!dv.noi) h += '<div class="khn-bao">' + khnIc('info', 'var(--tin)', 18) + '<div>' + khnC(dv.chu) + (D.vaiTro === 'chu' ? '<div style="margin-top:10px"><button type="button" class="btn btn-phu" data-cn-ketnoi>'
    + esc(CHU_CN.nutKetNoi) + '</button></div>' : '') + '</div></div>'   // M4: Chủ c05 + nút; người khác c06, chỉ xem
    + khnNutNap() + (KHN.them ? m9HtmlThem() : '');   // M9: Tìm trong Bộ não, Dán link không cần Drive
  else h += '<div class="khn-h1"><div class="khn-o">' + khnIc('search', 'var(--phu)', 16) + '<input type="search" id="khn-tim" placeholder="' + esc(CHU_KHN.K03) + '" aria-label="'
    + esc(CHU_KHN.K03) + '" value="' + esc(KHN.q) + '"></div>' + (mb ? '' : khnNutNap()) + '</div>' + (mb ? khnNutNap() : '') + (KHN.them ? m9HtmlThem() : '');   // M9: K04 dưới vùng thả
  e.innerHTML = h + '<div class="khn-ds" id="khn-ds"></div>'; khnVeDs();
}
function khnVeDs() {
  const e = $('#khn-ds'); if (!e) return;
  if (KHN.q) {   // M6: kết quả gom theo tài liệu, vị trí + đoạn ≤ 03 dòng, chữ khớp in đậm
    if (!KHN.kq) { e.innerHTML = ''; return; }
    if (!KHN.kq.length) { e.innerHTML = '<div class="khn-rong" role="status">' + khnIc('search', 'var(--phu)', 32) + '<div>' + khnC(khnD(CHU_KHN.K20, {'từ': KHN.q})) + '</div></div>'; return; }
    const nhom = []; KHN.kq.forEach(d => { const g = nhom.find(y => y.h16 === d.h16); if (g) g.ds.push(d); else nhom.push({h16: d.h16, ten: d.ten, ds: [d]}); });
    e.innerHTML = nhom.map(g => '<button type="button" class="khn-kq" data-khn-kq="' + esc(g.h16) + '"><div class="khn-tn">' + esc(g.ten) + '</div>'
      + g.ds.map(d => '<div class="khn-vt">' + esc(d.vitri) + '</div><div class="khn-doan">' + khnDam(String(d.noidung || '').slice(0, KHN_DOAN), KHN.q) + '</div>').join('') + '</button>').join('');
    return;
  }
  if (KHN.cuMo) { e.innerHTML = (KHN.cu || []).map(khnHtmlCu).join(''); return; }   // M12: bản cũ
  const ds = KHN.ds || [], gan = KHN.gan || [], tat = ds.concat(gan), ghim = tat.filter(y => y.ghim), con = tat.filter(y => !y.ghim);   // M9: kho + tệp bộ não + link, 02 nhóm (T9-20)
  const hang = y => gan.includes(y) ? m9HtmlGan(y) : khnHtmlDong(y), nhom = c => '<div class="khn-nhom">' + m9C(c) + '</div>';
  e.innerHTML = (tat.length ? (ghim.length ? nhom(CHU_M9.nhomGhim) + ghim.map(hang).join('') + (con.length ? nhom(CHU_M9.nhomCon) : '') : '') + con.map(hang).join('')
      + '<div class="khn-ghichu">' + khnIc('info', 'var(--phu)', 16) + '<span>' + m9C(CHU_M9.ghiChu) + '</span></div>' : '<div class="khn-rong">' + khnIc('files', 'var(--phu)', 32) + '<div>' + khnC(CHU_KHN.K18) + '</div></div>')   // M3
    + (KHN.soCu && (KHN.drive || {noi: true}).noi ? '<button type="button" class="khn-culoi" data-khn-culoi>' + khnIc('archive-restore', 'var(--phu)', 16) + '<span class="f1">' + esc(CHU_KHN.cu)
      + '</span><span class="khn-so">' + hai(KHN.soCu) + '</span>' + khnIc('chevron-right', 'var(--phu)', 16) + '</button>' : '');   // M12: lối vào, ẩn khi 00 / Drive chưa nối (CPO tự áp theo QĐ812)
}
function khnHtmlCu(x) {   // M12: tên · "Đã thay · {ngày}" (replace) / "Đã gỡ · {ngày}" (file-x), màu --phu; ⋯ → Khôi phục
  const thay = x.loai === 'thay', c = khnD(thay ? CHU_KHN.cuThay : CHU_KHN.cuGo, {'ngày': x.ngay || ''});
  return '<div class="khn-dong" data-khn-id="' + esc(x.id) + '"><div class="khn-ic">' + khnIc(khnXls(x) ? 'file-spreadsheet' : 'file-text', 'var(--chu)', 18) + '</div>'
    + '<div class="khn-ct"><div class="khn-tn">' + esc(x.ten) + '</div><div class="khn-tt">' + khnIc(thay ? 'replace' : 'file-x', 'var(--phu)', 14) + '<span>' + khnC(c) + '</span></div></div>'
    + '<button type="button" class="nut-ico khn-ba" data-khn-ba="' + esc(x.id) + '" aria-haspopup="menu" aria-label="' + esc(CHU_P14B.them) + '" title="' + esc(CHU_P14B.them) + '">'
    + icoMau(ICON.ellipsis, 'var(--phu)', 16) + '</button></div>';
}
async function khnMoCu() {   // M12: màn "Bản cũ · {thư mục}" trong ngăn (nút quay lại như M7)
  const ma = KHN.ma; if (!ma) return; dongTha(); Object.assign(KHN, {cuMo: true, cu: null, xem: null}); khnVeDau(); khnVeThan();
  const n = $('#khn-dau [data-khn-lai]'); if (n) n.focus();
  let j; try { j = await api(khnDuong(ma, '/cu')); } catch (e) { khnBaoLoi(e); if (KHN.ma === ma && KHN.cuMo) khnLai(); return; }
  if (KHN.ma !== ma || !KHN.cuMo) return; KHN.cu = j.tailieu || []; KHN.soCu = j.so_ban_cu || 0; khnVeDs();
}
function khnDam(chu, q) {   // chữ khớp in đậm – thoát chữ trước, chỉ thêm thẻ <b>
  const tu = [...new Set(String(q).toLowerCase().split(/\s+/).filter(Boolean))].sort((a, b) => b.length - a.length).map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  if (!tu.length) return esc(chu);
  return String(chu).split(new RegExp('(' + tu.join('|') + ')', 'gi')).map((p, i) => i % 2 ? '<b>' + esc(p) + '</b>' : esc(p)).join('');
}
function khnBanChu(chu) {
  const ra = []; let dd = [];
  const day = () => { const t = dd.join('\n').replace(/^\n+|\n+$/g, ''); if (t) ra.push(esc(t)); dd = []; };
  String(chu || '').split('\n').forEach(l => { if (l.startsWith('## ')) { day(); ra.push('<b>' + esc(l.slice(3)) + '</b>'); } else dd.push(l); });
  day(); return ra.join('');
}
function khnGoTim() {
  clearTimeout(KHN.henTim); const o = $('#khn-tim'), q = ((o && o.value) || '').trim(), ma = KHN.ma; KHN.q = q; KHN.kq = null;
  if (!q) { khnVeDs(); return; }
  KHN.henTim = setTimeout(async () => { try { const kq = await api(khnDuong(ma, '/tim?q=' + encodeURIComponent(q))); if (KHN.q !== q || KHN.ma !== ma) return; KHN.kq = kq.doan || []; khnVeDs(); }
    catch (e) { khnBaoLoi(e); } }, KHN_CHO_TIM);
}
async function khnXem(id) {
  const ma = KHN.ma; dongTha();
  let j; try { j = await api(khnDuong(ma, '/' + encodeURIComponent(id) + '/chu')); } catch (e) { khnBaoLoi(e); if (e.status === 404) khnTai(); return; }
  if (KHN.ma !== ma || !$('#khn')) return; KHN.xem = j; khnVeDau(); khnVeThan(); const n = $('#khn-dau [data-khn-lai]'); if (n) n.focus();
}
async function khnNguon(id) {   // M11 (C6): bấm mục nguồn kho → Xem bản chữ (K11a) trong ngăn kho của thư mục cuộc; đã gỡ (404) → câu TẠM
  const ma = KHN.chip; if (!ma || typeof id !== 'string' || !KHN_MA_RE.test(id)) return;
  let j; try { j = await api(khnDuong(ma, '/' + encodeURIComponent(id) + '/chu')); }
  catch (e) { if (e.status === 404) bao(khnNb(CHU_KHN.daGo), 'thongtin'); else khnBaoLoi(e); return; }
  if (KHN.ma !== ma || !$('#khn')) await khnMo(ma);
  if (KHN.ma !== ma || !$('#khn')) return;
  KHN.xem = j; khnVeDau(); khnVeThan(); const n = $('#khn-dau [data-khn-lai]'); if (n) n.focus();
}
function khnLai() { KHN.xem = null; KHN.cuMo = false; KHN.cu = null; khnVeDau(); khnVeThan(); khnTai(); }
function khnChonTep(cach, id) {   // Nạp (nhiều tệp) / Thay (01 tệp) – 01 ô chọn tệp ẩn dùng chung
  let o = $('#khn-tep'); if (!o) { $('#app').insertAdjacentHTML('beforeend', '<input type="file" id="khn-tep" hidden accept=".pdf,.docx,.xlsx,.xlsm">'); o = $('#khn-tep');
    o.addEventListener('change', () => { const ds = [...(o.files || [])], c = KHN.chon; o.value = ''; KHN.chon = null; if (!ds.length || !c) return;
      if (c.cach === 'thay') khnThay(c.ma, c.id, ds[0]); else khnNap(c.ma, ds); }); }
  KHN.chon = {cach, id, ma: KHN.ma}; o.multiple = cach !== 'thay'; dongTha(); o.click();
}
const khnGiong = r => { if (r && r.ketqua === 'giong_het' && r.chu) bao(khnNb(r.chu), 'thongtin'); };   // c09 / giống hệt bản đang có – máy chủ không nạp
async function khnNap(ma, ds) {   // nạp lần lượt từng tệp (đường nạp 0.12.1a); M5 "Đang nạp n/tổng"
  if (KHN.nap) return; KHN.nap = {n: 0, tong: ds.length};
  try {
    for (let i = 0; i < ds.length; i++) {
      KHN.nap.n = i + 1; khnVeNut();
      try { khnGiong(await khnGoi('POST', khnDuong(ma), ds[i])); }   // c09
      catch (e) { khnBaoLoi(e); if (e.matKetNoi) break; }   // c11 …
      if (KHN.ma === ma) await khnTai();
    }
  } finally { KHN.nap = null; khnVeNut(); if (KHN.ma === ma) khnTai(); else if (KHN.chip === ma) khnChip(ma); }
}
async function khnThay(ma, id, tep) {
  try { khnGiong(await khnGoi('POST', khnDuong(ma, '/' + encodeURIComponent(id) + '/thay'), tep)); }
  catch (e) { khnBaoLoi(e); }
  if (KHN.ma === ma) khnTai();
}
function khnHop(ic, hoi, than, nut, them) {   // M9 (gỡ) · M12 (khôi phục): 01 khuôn hộp như hộp xóa cuộc – Hủy · nút chính
  dongTha(); const cu = $('#h-khngo'); if (cu) cu.remove();
  const h = '<div class="lop" id="h-khngo" hidden><div class="hop" role="dialog" aria-modal="true" aria-labelledby="khngo-t"><div class="hop-dau">' + khnIc(ic, 'var(--chu)', 18)
    + '<b id="khngo-t" class="f1">' + hoi + '</b><button type="button" class="nut-ico" data-dong aria-label="' + esc(CHU_KHN.dong) + '" title="' + esc(CHU_KHN.dong) + '">'
    + khnIc('x', 'var(--phu)', 16) + '</button></div><div class="hop-than t13">' + than + '</div><div class="hop-chan"><button type="button" class="btn btn-phu" data-dong>'
    + esc(CHU_KHN.K14b) + '</button><button type="button" class="btn btn-chinh"' + them + '>' + khnIc(ic, 'currentColor', 16) + esc(nut) + '</button></div></div></div>';
  (khnMb() ? $('#app') : $('#khung')).insertAdjacentHTML('beforeend', h); if (khnMb()) $('#h-khngo').style.position = 'fixed';
  mo('h-khngo'); const n = $('#h-khngo .hop-chan [data-dong]'); if (n) n.focus();
}
const khnTenNgat = t => esc(t).replace(/_/g, '_<wbr>');   // tên dài ngắt ở dấu gạch (CDO góp ý) – thoát chữ trước
function khnHopGo(id) {   // M9
  const x = (KHN.ds || []).find(y => y.id === id); if (!x) return;
  khnHop('file-x', khnD(khnC(CHU_KHN.K12), {'tên': khnTenNgat(x.ten)}), khnC(CHU_KHN.K13), CHU_KHN.K14a, ' data-khn-go="' + esc(id) + '"');
}
function khnHopKp(id) {   // M12: "Khôi phục {tên}?" · thân 02 câu (bản đã gỡ không còn bản đang dùng → bỏ câu 2)
  const x = (KHN.cu || []).find(y => y.id === id); if (!x) return;
  khnHop('archive-restore', khnD(khnC(CHU_KHN.kpHoi), {'tên': khnTenNgat(x.ten)}),
    khnC(CHU_KHN.kpThan) + (x.ban_hien ? ' ' + khnD(khnC(CHU_KHN.kpThan2), {'tên': khnTenNgat(x.ban_hien.ten)}) : ''), CHU_KHN.kp, ' data-khn-kp="' + esc(id) + '"');
}
async function khnKp(id) {   // POST …/khoiphuc (T121b-05): xong → về danh sách chính, dòng hiện như nạp; lỗi → câu máy chủ (mat_tep_drive, lech_bam, loi_drive…)
  const ma = KHN.ma, x = (KHN.cu || []).find(y => y.id === id), nut = $('#h-khngo [data-khn-kp]'); if (!ma || !x || (nut && nut.disabled)) return;
  if (nut) nut.disabled = true;
  try { khnGiong(await khnGoi('POST', khnDuong(ma, '/' + encodeURIComponent(id) + '/khoiphuc'))); dongHop(); if (KHN.ma === ma) { khnLai(); return; } }
  catch (e) { if (nut) nut.disabled = false; dongHop(); khnBaoLoi(e); }
  if (KHN.ma === ma && KHN.cuMo) khnMoCu();
}
async function khnGo(id) {
  const ma = KHN.ma, x = (KHN.ds || []).find(y => y.id === id), nut = $('#h-khngo [data-khn-go]'); if (!ma || !x || (nut && nut.disabled)) return;
  if (nut) nut.disabled = true;
  try { await khnGoi('DELETE', khnDuong(ma, '/' + encodeURIComponent(id))); dongHop(); bao(khnNb(khnD(CHU_KHN.K15, {'tên': x.ten})), 'xong'); }   // K15
  catch (e) { if (nut) nut.disabled = false; dongHop(); khnBaoLoi(e); }
  if (KHN.ma === ma) khnTai();
}
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('click', ev => {   // pha bắt: các nút của khối này xử lý tại đây, không qua bộ bấm chung
    const t = ev.target.closest && ev.target.closest('[data-khn-tmviec],[data-khn-mo],[data-khn-tm],[data-khn-ba],[data-khn-viec],[data-khn-dong],[data-khn-lai],[data-khn-nap],[data-khn-hang],[data-khn-kq],[data-khn-go],[data-khn-culoi],[data-khn-kp],'
      + '[data-khn-the],[data-khn-doiten],[data-khn-them],[data-khn-cach],[data-khn-gan],[data-khn-link],[data-khn-ghim],[data-khn-gogan],[data-khn-hieu],[data-khn-ghichu],[data-khn-loai],[data-khn-luugc],'
      + '[data-khn-dhviec],[data-khn-dhluu],[data-khn-dhgo],[data-khn-dhht]');
    if (!t) { const c = ev.target.classList; if (c && (c.contains('khn-lop') || c.contains('khn-nen'))) khnDong();
      else if (ev.target.closest && ev.target.closest('#khn [data-cn-ketnoi]')) khnDong(); return; }   // "Kết nối Drive" → màn 11 (bộ bấm chung)
    ev.stopImmediatePropagation(); const d = t.dataset;
    if (d.khnTmviec) m6Lam(d.khnTmviec, d.khnId, t);
    else if (d.khnMo) khnMo(d.khnMo);
    else if (d.khnTm) khnMenuTm(t);
    else if (d.khnBa) khnMenuDong(t);
    else if (d.khnViec) { const id = d.khnId; if (d.khnViec === 'xem') khnXem(id); else if (d.khnViec === 'thay') khnChonTep('thay', id); else if (d.khnViec === 'kp') khnHopKp(id); else khnHopGo(id); }
    else if ('khnDong' in d) khnDong();
    else if ('khnLai' in d) khnLai();
    else if ('khnNap' in d) khnChonTep('nap');
    else if (d.khnHang) { KHN.moDong = KHN.moDong === d.khnHang ? null : d.khnHang; khnVeDs(); const n = document.querySelector('[data-khn-hang="' + CSS.escape(d.khnHang) + '"]'); if (n) n.focus(); }
    else if (d.khnKq) khnXem(d.khnKq);
    else if (d.khnGo) khnGo(d.khnGo);
    else if ('khnCuloi' in d) khnMoCu();
    else if (d.khnKp) khnKp(d.khnKp);
    else if (d.khnThe) m9The(d.khnThe);   // M9 (T124-12)
    else if ('khnDoiten' in d) m9DoiTen();
    else if ('khnThem' in d) m9Them();
    else if (d.khnCach) m9Cach(d.khnCach);
    else if (d.khnGan) m9GanBn(d.khnGan, t);
    else if ('khnLink' in d) m9GanLink(t);
    else if (d.khnGhim) m9Ghim(d.khnGhim);
    else if (d.khnGogan) m9GoGan(d.khnGogan);
    else if ('khnHieu' in d) m9DaHieu();
    else if ('khnGhichu' in d) m9HopGc();
    else if (d.khnLoai) m9ChonLoai(t);
    else if ('khnLuugc' in d) m9LuuGc(t);
    else if (d.khnDhviec) m9HopDh(d.khnDhviec, d.khnId);
    else if (d.khnDhluu) m9DhGhi('sua', d.khnDhluu, t);
    else if (d.khnDhgo) m9DhGhi('go', d.khnDhgo, t);
    else if (d.khnDhht) m9DhHt(d.khnDhht, t);
  }, true);
  document.addEventListener('input', ev => { const id = ev.target && ev.target.id; if (id === 'khn-tim') khnGoTim(); else if (id === 'khn-hd') m9GoHd(); else if (id === 'khn-timbn') m9GoTim();
    else if (id === 'khn-url') m9GoUrl(ev.target); else if (id === 'khn-tengn') KHN.linkTen = ev.target.value; else if (id === 'm9-gc') m9DemGc(); });
  document.addEventListener('focusout', ev => { if (ev.target && ev.target.id === 'khn-hd') m9XaHd(); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Enter' && ev.target && ev.target.id === 'khn-url') { ev.preventDefault(); const n = $('#khn-them [data-khn-link]'); if (n) m9GanLink(n); } });
  ['dragenter', 'dragover'].forEach(k => document.addEventListener(k, ev => { const z = ev.target.closest && ev.target.closest('#khn .khn-tha'); if (!z) return; ev.preventDefault(); z.classList.add('keo'); }));   // T9-15 kéo thả
  document.addEventListener('dragleave', ev => { const z = ev.target.closest && ev.target.closest('#khn .khn-tha'); if (z) z.classList.remove('keo'); });
  document.addEventListener('drop', ev => { const z = ev.target.closest && ev.target.closest('#khn .khn-tha'); if (!z) return; ev.preventDefault(); z.classList.remove('keo');
    const ds = [...((ev.dataTransfer && ev.dataTransfer.files) || [])]; if (ds.length && KHN.ma) khnNap(KHN.ma, ds); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && $('#khn') && !document.querySelector('.lop:not([hidden])') && !document.querySelector('#tha-khn:not([hidden])')
    && !(ev.target && ev.target.id === 'khn-tenmoi')) khnDong(); }, true);   // M9: Esc trong ô đổi tên chỉ bỏ đổi tên
}
// </KHO>
// <BONAO> 0.12.4 T124-05 (QĐ469, QĐ470, QĐ473, QĐ476, QĐ483, QĐ507, QĐ839; bản vẽ CDO 155 M1–M3 đã duyệt QĐ842; chữ
// T1-01…T1-13, T2-01…T2-03, T7-01, T7-09, T7-10 duyệt QĐ854): màn Bộ não › Tệp tin. Cây thư mục thật của bộ não
// (đường cây tệp T124-09 máy chủ, chỉ đọc ở task này) + sổ tri thức 04 tệp (xem, sửa, gỡ, luôn gửi, hoàn tác – /bonao/{ma}/trithuc).
// Chỉ Chủ (QĐ483, CDA S7): vai khác không có lối vào; máy chủ vẫn chặn 403. Chữ từ tệp luôn qua esc() (CDA: dòng có <script>).
// Bổ sung (CPO 11/12): tìm Tên · Nội dung qua máy chủ (/tep/tim, T7-02, T7-10); tên bộ não lấy từ máy chủ; bấm mục mở hộp xem có
// lời trích (T1-07b); QĐ848 Khóa / Mở khóa ở menu ⋯ mục (T1-14…T1-17; icon lock-open QĐ849).
const CHU_BN = {bn: 'Bộ não', bnPhu: () => (typeof xh === 'function' ? xh : String)('Điều AI tự học từ trò chuyện, tài liệu kho · {gọi} xem, sửa, gỡ được'),   // T1-01 (QĐ854)
  tep: 'Tệp tin', tim: 'Tìm tệp…', timRong: 'Không có tệp nào tên khớp "{q}".', timRongNd: 'Không có tệp nào chứa "{q}".', locTen: 'Tên', locNd: 'Nội dung', cam: 'Phần mềm tự quản lý tệp này, không sửa, không xóa được.',   // T7-01, T7-10, T7-09
  soMuc: '{n} mục đang hiệu lực', soCho: ' · {c} mục chờ rà', choRa: 'Chờ rà', luonGui: 'Ưu tiên', khoa: 'Khóa', hetHl: 'Hết hiệu lực',   // T1-02…T1-06 (QĐ854); QĐ850 nhãn / menu dấu @luongui = "Ưu tiên"
  nguon: 'Nguồn: {tên}', tc: 'trò chuyện {ngày}', tu: 'từ {ngày}', rr: 'Rủi ro', ch: 'Cơ hội',   // T1-07 (QĐ854); S13 (QĐ570)
  trich: 'Trích lời trò chuyện ngày {ngày}: “{trích}”',   // T1-07b (QĐ854)
  moKhoa: 'Mở khóa', daKhoa: 'Đã khóa mục tri thức.', daMoKhoa: 'Đã mở khóa mục tri thức.',   // T1-14…T1-17 (QĐ848, QĐ854)
  sua: 'Sửa', thoiGui: 'Bỏ ưu tiên',   /* QĐ850 */ go: 'Gỡ', suaT: 'Sửa mục tri thức', goT: 'Gỡ mục này?',   // T1-08…T1-10 (QĐ854)
  goThan: () => (typeof xh === 'function' ? xh : String)('AI không dùng mục này nữa. {Gọi} hoàn tác được ngay sau khi gỡ.'), daGo: 'Đã gỡ mục tri thức.', daSua: 'Đã lưu mục tri thức.',   // T1-11…T1-13 (QĐ854)
  lyDo: 'Lý do (không bắt buộc)', lyDoGy: () => (typeof xh === 'function' ? xh : String)('Ghi ngắn vì sao {gọi} sửa hoặc gỡ mục này'), luu: 'Lưu', huy: 'Hủy', noiDung: 'Nội dung',   // T2-01…T2-03
  hoanTac: 'Hoàn tác', dong: 'Đóng', lai: 'Quay lại', them: 'Thêm thao tác',
  xemT: 'Mục tri thức',   // T1-30 cột A (QĐ854): tiêu đề hộp xem mục
  chuaHetT: 'Chưa tìm hết', chuaHet: () => (typeof xh === 'function' ? xh : String)('Bộ não nhiều tệp nên mới tìm được một phần. {Gọi} thêm từ khóa để thu\u00a0hẹp.'),   // S9: không ngắt cụm "thu hẹp"   // T1-31 cột A (QĐ854)
  nguoiGhi: () => (typeof xh === 'function' ? xh : String)('{gọi} ghi'),   // T9-09 (QĐ854): nguồn mục người dùng ghi tay; sau "Nguồn: " viết thường như "trò chuyện"
  // T1-18…T1-25 cột A (QĐ854): câu báo theo mã máy chủ; hàm để mẫu xưng hô thay lúc hiện
  loi: {khoa_bimat: () => (typeof xh === 'function' ? xh : String)('Lý do có chuỗi giống mật khẩu hoặc khóa bí mật nên chưa lưu. {Gọi} xóa chuỗi đó rồi lưu lại.'),
    chen_lenh: () => (typeof xh === 'function' ? xh : String)('Lý do có câu giống lệnh cho AI nên chưa lưu. {Gọi} viết lại lý do.'),
    qua_dai: () => 'Chữ dài quá mức nên chưa lưu: nội dung tối đa 1.000, lý do tối đa 300 ký tự.',
    rong: () => (typeof xh === 'function' ? xh : String)('Nội dung đang trống. {Gọi} nhập nội dung rồi lưu.'),
    da_khoa: () => (typeof xh === 'function' ? xh : String)('Mục này đang khóa nên không sửa, không gỡ được. {Gọi} mở khóa trước.'),
    khong_con: () => (typeof xh === 'function' ? xh : String)('Mục này vừa thay đổi. Phần mềm đã mở lại bản mới để {gọi} xem.'),
    da_du: () => (typeof xh === 'function' ? xh : String)('Đã đủ 03 mục ưu tiên. {Gọi} bỏ ưu tiên 01 mục khác trước.'),   // QĐ850
    da_doi: () => (typeof xh === 'function' ? xh : String)('Không hoàn tác được vì sổ đã có thay đổi mới hơn. {Gọi} sửa hoặc gỡ mục trực tiếp.')},   // T1-25 (câu lỗi kèm cách xử lý)
  daBat: 'Đã ưu tiên.', daTat: 'Đã bỏ ưu tiên.', daHt: 'Đã hoàn tác.',
  taoTep: 'Tạo tệp', taoTm: 'Tạo thư mục con', ghimDau: 'Ghim lên đầu', boGhim: 'Bỏ ghim', moSan: 'Luôn mở sẵn', thoiMoSan: 'Thôi mở sẵn',   // T7-03 (QĐ854)
  taiTm: 'Tải thư mục', doiTen: 'Đổi tên', xoa: 'Xóa', tenTep: 'Tên tệp mới', tenTm: 'Tên thư mục mới', tao: 'Tạo',   // T7-03, T7-04 (QĐ854)
  tenRong: 'Tên chưa có chữ.', tenTrung: () => (typeof xh === 'function' ? xh : String)('Đã có "{tên}" trong thư mục này. {Gọi} đặt tên khác.'),   // T7-05 (QĐ854; dòng lỗi nói rõ cách sửa)
  tenWin: () => (typeof xh === 'function' ? xh : String)('"{tên}" là tên Windows dành riêng. {Gọi} đặt tên khác.'),   // T7-05b (QĐ854)
  xoaTepT: 'Xóa "{tên}"?', xoaTmT: 'Xóa "{tên}" và {n} tệp bên trong?', xoaThan: () => (typeof xh === 'function' ? xh : String)('{Gọi} hoàn tác được ngay sau khi xóa.'),   // T7-06, T7-07 (QĐ854)
  daXoa: 'Đã xóa "{tên}".'};   // T7-08 (QĐ854)   // QĐ850 (T1-26, T1-27); T1-28 (QĐ854)
const BN_TRI = {'suthat.md': 'suthat', 'trithuc.md': 'trithuc', 'quyetdinh.md': 'quyetdinh', 'cauhoi.md': 'cauhoi'};   // 04 tệp sổ ở gốc bộ não
const BN_TRAN = {lydo: 300, noidung: 1000};   // máy chủ: sotrithuc.TRAN_LYDO, trithuc.TRAN_NOIDUNG
const BN = {the: 'tep', hoc: null, bq: null, gsHet: false, nkHet: false, cuon: null, ma: 'chung', ten: '', cay: {}, ghim: [], mo: new Set(), moSan: new Set(), chon: '', xem: null, q: '', kieu: 'ten', kq: null, lanTim: 0, tH: 0, het: false, man: 'cay', lan: 0, sua: null, goMa: null};
const bnI = (n, m, c) => icoMau(ICON[n] || ICON['circle-help'], m, c || 16);
const bnD = (s, o) => Object.keys(o).reduce((a, k) => a.split('{' + k + '}').join(o[k]), s);
const bnApi = (duoi, than) => api('/bonao/' + encodeURIComponent(BN.ma) + duoi, than);
const bnMot = () => { const p = $('#pbn'); return S.xem === 'mb' || !!(p && p.classList.contains('bn-hep')); };
ICON['brain'] = ICON['brain'] || svgLucide('brain', ['M12 18V5', 'M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4', 'M17.598 6.5A3 3 0 1 0 12 5a3 3 0 1 0-5.598 1.5', 'M17.997 5.125a4 4 0 0 1 2.526 5.77', 'M18 18a4 4 0 0 0 2-7.464', 'M19.967 17.483A4 4 0 1 1 12 18a4 4 0 1 1-7.967-.517', 'M6 18a4 4 0 0 1-2-7.464', 'M6.003 5.125a4 4 0 0 0-2.526 5.77']);
ICON['folder'] = ICON['folder'] || svgLucide('folder', ['M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z']);
ICON['folder-open'] = ICON['folder-open'] || svgLucide('folder-open', ['m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2']);
ICON['lock-open'] = ICON['lock-open'] || svgLucide('lock-open', ['<rect width="18" height="11" x="3" y="11" rx="2" ry="2" />', 'M7 11V7a5 5 0 0 1 9.9-1']);
ICON['pin-off'] = ICON['pin-off'] || svgLucide('pin-off', ['M12 17v5', 'M15 9.34V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H7.89', 'm2 2 20 20', 'M9 9v1.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h11']);   // Lucide (ISC) – bộ 06 icon mới QĐ842, lock-open QĐ849 + icon có sẵn của Lucide
ICON['folder-plus'] = ICON['folder-plus'] || svgLucide('folder-plus', ['M12 10v6', 'M9 13h6', 'M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z']);   // Lucide (ISC) – T124-09 Tạo thư mục con (bản vẽ 155 mục 3 điểm 2)
// Lối vào (M3): mục "Bộ não" ở nhóm TRÒ CHUYỆN ngay sau "Trò chuyện AI", ô lưới điện thoại sau ô "Trò chuyện AI"; chỉ Chủ
function bnLoiVao() {
  const chu = D.vaiTro === 'chu';
  $$('[data-trang="bn"]').forEach(x => x.remove());
  if (!chu) { const p = $('#pbn'); if (p) p.remove(); if (S.trang === 'bn') { S.trang = '03'; ve(); } return; }
  TEN.bn = CHU_BN.bn; ICO.bn = icoMau(ICON.brain, 'var(--phu)', 18);
  const tc = $('nav.menu .muc[data-trang="08"]');
  if (tc) { const b = tc.cloneNode(false); b.dataset.trang = 'bn'; b.title = CHU_BN.bn; b.innerHTML = icoMau(ICON.brain, 'var(--phu)', 18) + '<span>' + esc(CHU_BN.bn) + '</span>'; tc.after(b); }
  const o = $('.o-mb[data-trang="08"]');
  if (o) { const b = o.cloneNode(false); b.dataset.trang = 'bn'; b.innerHTML = icoMau(ICON.brain, 'var(--phu)', 22) + '<span>' + esc(CHU_BN.bn) + '</span>'; o.after(b); }
  if (!$('#pbn')) { const p27 = $('#p27'), d = document.createElement('div'); d.className = 'trang'; d.id = 'pbn'; d.hidden = true;
    d.innerHTML = '<div class="dau-trang"><div class="ico-tron">' + bnI('brain', 'var(--xanh-chu)', 22) + '</div><div class="f1"><div class="t20 b7">' + esc(CHU_BN.bn)
      + '</div><div class="phu t13">' + cum(CHU_BN.bnPhu()) + '</div></div><span class="bn-chip">' + bnI('brain', 'var(--xanh-chu)', 16) + '<span id="bn-ten"></span></span></div><div class="tabs" id="bn-the" role="tablist"></div><div id="bn-khoi"></div>';
    if (p27) p27.after(d); }
  ve();
}
// ---- nạp
async function napBn() {
  if (BN.the === 'hoc') { bnVe(); return napHoc(); }   // T124-11: thẻ Tự học
  const lan = ++BN.lan; BN.cay = {}; BN.xem = null; BN.q = ''; BN.kq = null; BN.het = false; BN.man = 'cay'; let t;
  try { const [g, r, so] = await Promise.all([bnApi('/tep/ghim'), bnApi('/tep?duong='), bnApi('/trithuc?loai=trithuc')]);
    if (lan !== BN.lan) return; BN.ghim = g.ghim || []; BN.mo = new Set(g.mo || []); BN.moSan = new Set(g.mo || []); BN.cay[''] = r.muc || []; BN.ten = so.ten_bonao || BN.ma; t = so;
    await Promise.all([...BN.mo].map(d => bnTaiTm(d).catch(() => { BN.mo.delete(d); })));
  } catch (e) { bnLoi(e); return; }
  if (lan !== BN.lan) return;
  const md = (BN.cay[''] || []).find(x => x.ten === 'trithuc.md');
  bnHep();   // CDO S2: đo khổ trước khi chọn mở sổ – khổ hẹp vào cây trước
  if (md && !bnMot()) { BN.chon = 'trithuc.md'; BN.xem = {loai: 'trithuc', d: t}; BN.man = 'xem'; }
  bnVe();
}
async function bnTaiTm(duong) { const r = await bnApi('/tep?duong=' + encodeURIComponent(duong)); BN.cay[duong] = r.muc || []; }
async function bnMoTep(duong, lang) {
  const ten = duong.split('/').pop(), loai = !duong.includes('/') && BN_TRI[ten], lan = BN.lan;
  try { const d = loai ? await bnApi('/trithuc?loai=' + loai) : await bnApi('/tep/doc?duong=' + encodeURIComponent(duong));
    if (lan !== BN.lan) return; BN.chon = duong; BN.xem = loai ? {loai, d} : {chu: d.chu || ''}; if (loai && d.ten_bonao) BN.ten = d.ten_bonao; BN.het = false; BN.man = 'xem'; }
  catch (e) { if (!lang) bnLoi(e); }
  bnVe();
}
function bnLoi(e) {
  if (e && e.status === 403 && e.ct && e.ct.ma === 'vung_cam') { bao(CHU_BN.cam, 'loi'); return; }   // T124-09: vùng cấm (T7-09)
  if (e && e.status === 403) { D.vaiTro = null; bnLoiVao(); return; }   // không phải Chủ (QĐ483): ẩn lối vào, về Bảng điều hành
  if (!e || !e.status) return;   // mất kết nối: api() đã hiện dải báo
  const ma = e.ct && e.ct.ma, f = CHU_BN.loi[ma]; bao(cau(f ? f() : String(e.message)), 'loi');
}
// ---- vẽ
function bnHep() { const pg = $('#pbn'); if (pg && pg.clientWidth > 0) pg.classList.toggle('bn-hep', S.xem !== 'mb' && pg.clientWidth < 700); }   // VE-0124-KHO: vùng màn < 700 px – cây và khung xem là 02 màn
function bnVe() {
  const k = $('#bn-khoi'), pg = $('#pbn'); if (!k || !pg) return;
  bnHep();
  const mot = bnMot();
  const tn = $('#bn-ten'); if (tn) tn.textContent = BN.ten || BN.ma;
  const th = $('#bn-the'); if (th) th.innerHTML = bnHtmlThe();
  if (BN.the === 'hoc') { k.innerHTML = '<div class="bn-hoc">' + bnHtmlHoc() + '</div>'; return; }   // T124-11
  k.innerHTML = '<div class="bn-tt">' + (mot ? (BN.man === 'xem' && BN.xem ? bnVeXem(true) : bnVeCay()) : bnVeCay() + bnVeXem(false)) + '</div>';
}
function bnN(x, duong, cap) {   // 01 dòng cây: thư mục / tệp; vùng cấm mờ + khóa (T7-09); nút ⋯ mép phải hàng (T124-09 M7)
  const tm = x.loai === 'thumuc', mo = tm && BN.mo.has(duong), cam = x.chi_doc;
  const ba = cam ? '' : '<button type="button" class="nut-ico bn-tmba" data-bn-tmba="' + esc(duong) + '" aria-haspopup="menu" aria-label="' + esc(CHU_BN.them + ': ' + x.ten) + '" title="' + esc(CHU_BN.them) + '">'
    + bnI('ellipsis', 'var(--phu)', 16) + '</button>';
  return '<div class="bn-hang' + (cam ? '' : ' co-ba') + '">' + bnN1(x, duong, cap, tm, mo, cam) + ba + '</div>';
}
function bnN1(x, duong, cap, tm, mo, cam) {
  return '<button type="button" class="bn-n' + (BN.chon === duong ? ' on' : '') + (cam ? ' cam' : '') + '" role="treeitem" data-bn-n="' + esc(duong) + '"'
    + (tm ? ' aria-expanded="' + mo + '"' : '') + ' style="padding-left:' + (6 + cap * 18) + 'px">'
    + '<span class="bn-mui">' + (tm ? bnI(mo ? 'chevron-down' : 'chevron-right', 'var(--phu)', 14) : '') + '</span>'
    + bnI(tm ? (mo ? 'folder-open' : 'folder') : 'file-text', cam ? 'var(--phu)' : 'var(--chu)', 16) + '<span class="bn-ten">' + esc(x.ten) + '</span>'
    + (BN.ghim.includes(duong) ? bnI('pin', 'var(--phu)', 14) : '')
    + (cam ? '<span class="bn-cam" data-bn-cam aria-label="' + esc(CHU_BN.cam) + '">' + bnI('lock', 'var(--phu)', 14) + '</span>' : '') + '</button>';
}
function bnCay(duong, cap) {
  return (BN.cay[duong] || []).map(x => { const d = duong ? duong + '/' + x.ten : x.ten;
    return bnN(x, d, cap) + (x.loai === 'thumuc' && BN.mo.has(d) ? bnCay(d, cap + 1) : ''); }).join('');
}
function bnDam(s, q) {   // đoạn khớp: từ khớp in đậm (M1 `tim`); mọi phần qua esc()
  const i = s.toLowerCase().indexOf(q.toLowerCase()); if (i < 0 || !q) return esc(s);
  return esc(s.slice(0, i)) + '<b>' + esc(s.slice(i, i + q.length)) + '</b>' + esc(s.slice(i + q.length));
}
function bnKq(x) {   // 01 kết quả tìm: tên tệp + đường thư mục cha (Tên) hoặc đoạn khớp (Nội dung)
  const cha = x.duong.includes('/') ? x.duong.slice(0, x.duong.lastIndexOf('/')) : '';
  return '<button type="button" class="bn-n bn-kq' + (BN.chon === x.duong ? ' on' : '') + '" data-bn-n="' + esc(x.duong) + '"><span class="bn-mui"></span>' + bnI('file-text', 'var(--chu)', 16)
    + '<span class="bn-ten">' + esc(x.ten) + (x.khop === 'noidung' ? '<span class="bn-trich">' + bnDam(x.trich, BN.q.trim()) + '</span>' : cha ? '<span class="bn-trich">' + esc(cha) + '</span>' : '') + '</span></button>';
}
function bnVeCay() {
  const q = BN.q.trim();
  let ds;
  if (q) ds = (BN.kq !== null && BN.con ? '<div class="bn-chuahet" role="status">' + bnI('info', 'var(--phu)', 16) + '<span><b>' + esc(CHU_BN.chuaHetT) + '</b> · ' + cum(CHU_BN.chuaHet()) + '</span></div>' : '')   // T1-31: cờ con của máy chủ (trần 50 kết quả / tệp / byte / giây); đầu danh sách (CPO đồng ý CDO KD-0124-TL)
    + (BN.kq === null ? '' : BN.kq.length ? BN.kq.map(bnKq).join('') : '<div class="bn-rong phu t13">' + esc(bnD(BN.kieu === 'noidung' ? CHU_BN.timRongNd : CHU_BN.timRong, {q})) + '</div>');
  else { const gh = BN.ghim.map(d => { const ten = d.split('/').pop(), cha = d.includes('/') ? d.slice(0, d.lastIndexOf('/')) : '';
      const x = (BN.cay[cha] || []).find(y => y.ten === ten) || {ten, loai: 'thumuc', chi_doc: false}; return bnN(x, d, 0); }).join('');
    ds = (gh ? gh + '<div class="bn-vach" role="separator"></div>' : '') + bnCay('', 0); }
  const loc = (k, chu) => '<button type="button" class="chip' + (BN.kieu === k ? ' on' : '') + '" data-bn-kieu="' + k + '" aria-pressed="' + (BN.kieu === k) + '">' + esc(chu) + '</button>';
  const nt = (k, ic, chu) => '<button type="button" class="nut-ico" data-bn-tao="' + k + '" aria-label="' + esc(chu) + '" title="' + esc(chu) + '">' + bnI(ic, 'var(--chu)', 16) + '</button>';
  return '<div class="the bn-cay"><div class="bn-dau"><b>' + esc(BN.ten || BN.ma) + '</b><span class="bn-dau-nut">' + nt('tep', 'file-plus', CHU_BN.taoTep) + nt('thumuc', 'folder-plus', CHU_BN.taoTm) + '</span></div>'
    + '<div class="bn-loc"><div class="bn-tim">' + bnI('search', 'var(--phu)', 16) + '<input type="search" id="bn-tim" placeholder="' + esc(CHU_BN.tim) + '" aria-label="' + esc(CHU_BN.tim)
    + '" value="' + esc(BN.q) + '"></div><div class="bn-locs" role="group" aria-label="' + esc(CHU_BN.tim) + '">' + loc('ten', CHU_BN.locTen) + loc('noidung', CHU_BN.locNd) + '</div></div><div class="bn-ds" role="tree" aria-label="' + esc(CHU_BN.tep) + '">' + ds + '</div></div>';
}
function bnThe(m) {
  const t = [];   // thứ tự bản vẽ M1 (CDO S5): Khóa · Ưu tiên (không icon) · Chờ rà · Rủi ro / Cơ hội · Nguồn · từ ngày
  if (m.khoa) t.push('<span class="bn-the">' + bnI('lock', 'var(--phu)', 12) + esc(CHU_BN.khoa) + '</span>');
  if (m.luongui) t.push('<span class="bn-the">' + esc(CHU_BN.luonGui) + '</span>');
  if (m.cho_ra) t.push('<span class="bn-the">' + bnI('hourglass', 'var(--xem)', 12) + esc(CHU_BN.choRa) + '</span>');
  if (m.nhan.includes('loai/ruiro')) t.push('<span class="bn-the">' + bnI('triangle-alert', 'var(--canh)', 12) + esc(CHU_BN.rr) + '</span>');
  if (m.nhan.includes('loai/cohoi')) t.push('<span class="bn-the">' + bnI('circle-arrow-up', 'var(--dat)', 12) + esc(CHU_BN.ch) + '</span>');
  const n = m.nguon || {}, ten = n.loai === 'tailieu' ? (n.ten || []).join(', ') : n.loai === 'trochuyen' ? bnD(CHU_BN.tc, {'ngày': ngay(n.ngay)}) : n.loai === 'nguoidung' ? CHU_BN.nguoiGhi() : '';
  if (ten) t.push('<span>' + esc(bnD(CHU_BN.nguon, {'tên': ten})) + '</span>');
  t.push('<span>' + esc(bnD(CHU_BN.tu, {'ngày': ngay(m.tu)})) + '</span>');
  return t.join('');
}
function bnMuc(m, cu) {
  return '<div class="bn-muc' + (cu ? ' bn-cu' : '') + (BN.sua === m.ma ? ' chon' : '') + '"><button type="button" class="bn-ct" data-bn-xem="' + esc(m.ma) + '"><span class="bn-nd">' + esc(m.noidung) + '</span><span class="bn-meta">' + bnThe(m) + '</span></button>'
    + (cu ? '' : '<button type="button" class="nut-ico" data-bn-ba="' + esc(m.ma) + '" aria-haspopup="menu" aria-label="' + esc(CHU_BN.them) + '" title="' + esc(CHU_BN.them) + '">' + bnI('ellipsis', 'var(--phu)', 16) + '</button>') + '</div>';
}
function bnVeXem(mot) {
  const x = BN.xem, lai = mot ? '<button type="button" class="nut-ico" data-bn-lai aria-label="' + esc(CHU_BN.lai) + '" title="' + esc(CHU_BN.lai) + '">' + bnI('chevron-left', 'var(--chu)', 18) + '</button>' : '';
  if (!x) return '<div class="the bn-xem"></div>';
  const ten = BN.chon.split('/').pop();
  if (!x.loai) return '<div class="the bn-xem"><div class="bn-dau">' + lai + bnI('file-text', 'var(--chu)', 16) + '<b>' + esc(ten) + '</b></div><div class="bn-than"><div class="bn-chu">' + esc(x.chu) + '</div></div></div>';
  const d = x.d, phu = bnD(CHU_BN.soMuc, {n: hai(d.so_hieuluc)}) + (d.so_chora ? bnD(CHU_BN.soCho, {c: hai(d.so_chora)}) : '');
  const het = d.het.length ? '<button type="button" class="kn-cu" data-bn-het aria-expanded="' + BN.het + '">' + bnI('archive', 'var(--phu)', 16) + '<span>' + esc(CHU_BN.hetHl) + '</span><span class="kn-cu-so">' + hai(d.het.length) + '</span>'
    + bnI(BN.het ? 'chevron-down' : 'chevron-right', 'var(--phu)', 16) + '</button>' + (BN.het ? d.het.map(m => bnMuc(m, true)).join('') : '') : '';
  return '<div class="the bn-xem"><div class="bn-dau">' + lai + bnI('file-text', 'var(--chu)', 16) + '<b>' + esc(ten) + ' <span class="phu">' + esc(phu) + '</span></b></div>'
    + '<div class="bn-than">' + d.muc.map(m => bnMuc(m, false)).join('') + het + '</div></div>';
}
// ---- menu ⋯ mục (T1-08, QĐ850): Sửa · Ưu tiên / Bỏ ưu tiên · Khóa / Mở khóa · Gỡ; mục khóa không Sửa, không Gỡ (máy chủ 409); đã đủ 03 luôn gửi: không tắt nút, máy chủ trả da_du → báo T1-24 (CDO S3)
function bnMucCua(ma) { return BN.xem && BN.xem.d && BN.xem.d.muc.find(m => m.ma === ma); }
function bnMucXem(ma) { return bnMucCua(ma) || (BN.xem && BN.xem.d && BN.xem.d.het.find(m => m.ma === ma)); }
function bnMenu(nut) {
  const m = bnMucCua(nut.dataset.bnBa); if (!m) return;
  const goc = S.xem === 'mb' ? $('#app') : $('#khung'); let e = $('#tha-bn');
  if (!e || e.parentElement !== goc) { if (e) e.remove(); goc.insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-bn" hidden></div>'); e = $('#tha-bn'); }
  const dang = !e.hidden && e.dataset.nut === m.ma; dongTha(); if (dang) return;
  const muc = (ic, chu, viec, xoa, tat) => '<button type="button" class="tha-muc' + (xoa ? ' ht-xoa' : '') + '" role="menuitem" tabindex="-1" data-bn-viec="' + viec + '" data-bn-ma="' + esc(m.ma) + '"'
    + (tat ? ' disabled aria-disabled="true"' : '') + '>' + bnI(ic, xoa ? 'var(--canh)' : 'var(--chu)', 16) + '<span>' + esc(chu) + '</span></button>';
  e.innerHTML = '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_BN.them) + '">' + (m.khoa ? '' : muc('pencil', CHU_BN.sua, 'sua'))
    + muc(m.luongui ? 'pin-off' : 'pin', m.luongui ? CHU_BN.thoiGui : CHU_BN.luonGui, 'gui')
    + muc(m.khoa ? 'lock-open' : 'lock', m.khoa ? CHU_BN.moKhoa : CHU_BN.khoa, 'khoa')
    + (m.khoa ? '' : '<div class="ht-vach" role="separator"></div>' + muc('circle-x', CHU_BN.go, 'go', true)) + '</div>';
  e.hidden = false; e.dataset.nut = m.ma;
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  Object.assign(e.style, {position: 'fixed', right: 'auto', left: v['left'] + 'px', top: v['top'] + 'px', zIndex: 90});
  const dau = e.querySelector('[role="menuitem"]:not([disabled])'); if (dau) dau.focus();
}
// ---- hộp sửa / gỡ (M2): ô lý do không bắt buộc (QĐ839), trần như máy chủ
function bnHop(ic, tieu, than, nut, chuDong) {
  const goc = S.xem === 'mb' ? $('#app') : $('#khung'); let l = $('#h-bn');
  if (!l || l.parentElement !== goc) { if (l) l.remove(); goc.insertAdjacentHTML('beforeend', '<div class="lop" id="h-bn" hidden></div>'); l = $('#h-bn'); }
  l.innerHTML = '<div class="hop bn-hop" role="dialog" aria-modal="true" aria-labelledby="h-bn-t"><div class="hop-dau">' + bnI(ic, 'var(--chu)', 18) + '<b id="h-bn-t" class="f1">' + esc(tieu) + '</b>'
    + '<button type="button" class="nut-ico" data-bn-dong aria-label="' + esc(CHU_BN.dong) + '">' + bnI('x', 'var(--phu)', 16) + '</button></div><div class="hop-than">' + than + '</div>'
    + '<div class="hop-chan"><button type="button" class="btn btn-phu" data-bn-dong>' + esc(chuDong || CHU_BN.huy) + '</button>' + nut + '</div></div>';
  mo('h-bn'); if (S.xem === 'mb') l.style.position = 'fixed';
  const o = l.querySelector('textarea'); if (o) o.focus();
}
const bnOLyDo = () => '<div><label for="bn-ld">' + esc(CHU_BN.lyDo) + '</label><textarea id="bn-ld" maxlength="' + BN_TRAN.lydo + '" placeholder="' + esc(CHU_BN.lyDoGy()) + '"></textarea></div>';
function bnHopSua(ma) {
  const m = bnMucCua(ma); if (!m) return; BN.sua = ma;
  bnHop('pencil', CHU_BN.suaT, '<div><label for="bn-nd">' + esc(CHU_BN.noiDung) + '</label><textarea id="bn-nd" maxlength="' + BN_TRAN.noidung + '">' + esc(m.noidung) + '</textarea></div>' + bnOLyDo(),
    '<button type="button" class="btn btn-chinh" data-bn-luu="' + esc(ma) + '">' + esc(CHU_BN.luu) + '</button>');
}
function bnHopGo(ma) {
  if (!bnMucCua(ma)) return; BN.goMa = ma;
  bnHop('circle-x', CHU_BN.goT, '<p>' + cum(CHU_BN.goThan()) + '</p>' + bnOLyDo(),
    '<button type="button" class="btn btn-chinh" data-bn-go="' + esc(ma) + '">' + bnI('circle-x', 'currentColor', 16) + esc(CHU_BN.go) + '</button>');
}
function bnHopXem(ma) {   // T1-07b: nội dung đủ + dòng phụ; nguồn trò chuyện thì thêm lời trích (≤ 200 ký tự máy chủ cắt)
  const m = bnMucXem(ma); if (!m) return; const n = m.nguon || {};
  const tc = n.loai === 'trochuyen' && n.trich ? '<p class="phu t13 bn-trich-hop">' + esc(bnD(CHU_BN.trich, {'ngày': ngay(n.ngay), 'trích': n.trich})) + '</p>' : '';
  bnHop('file-text', CHU_BN.xemT, '<p class="bn-nd">' + esc(m.noidung) + '</p><div class="bn-meta">' + bnThe(m) + '</div>' + tc, '', CHU_BN.dong);
}
function bnDongHop() { const l = $('#h-bn'); if (l) l.hidden = true; BN.sua = null; BN.goMa = null; }
// ---- ghi: 01 thao tác = 01 commit; báo + nút Hoàn tác (T1-12)
function bnBaoHt(chu, commit) {
  bao(chu, 'xong'); clearTimeout(bao.h); const e = $('#tb-msg');
  if (commit) e.insertAdjacentHTML('beforeend', '<button type="button" class="bn-ht" data-bn-ht="' + esc(commit) + '">' + esc(CHU_BN.hoanTac) + '</button>');
  bao.h = setTimeout(() => { e.hidden = true; }, 10000);
}
async function bnGhi(duoi, than, chu, nut) {
  if (nut) nut.disabled = true;
  let r; try { r = await bnApi('/trithuc/' + duoi, than); }
  catch (e) { if (nut) nut.disabled = false; bnLoi(e); if (e.ct && e.ct.ma === 'khong_con') { bnDongHop(); await bnMoTep(BN.chon); } return; }
  bnDongHop(); await bnMoTep(BN.chon); bnBaoHt(chu, r.commit);
}
async function bnHoanTac(commit, nut) {
  if (nut) nut.disabled = true; $('#tb-msg').hidden = true;
  try { await bnApi('/trithuc/hoantac', {commit}); } catch (e) { bnLoi(e); return; }
  await bnMoTep(BN.chon); bao(CHU_BN.daHt, 'xong');
}
const bnLyDo = () => { const o = $('#bn-ld'); return o && o.value.trim() ? o.value.trim() : null; };
// ---- cây tệp (T124-09 M7, QĐ834): menu ⋯ 07 mục 03 nhóm như mã tham khảo; tạo / đổi tên / xóa = 01 commit, xóa hoàn tác được
const bnCha = d => d.includes('/') ? d.slice(0, d.lastIndexOf('/')) : '';
const bnX = d => (BN.cay[bnCha(d)] || []).find(y => y.ten === d.split('/').pop());
function bnMenuTm(nut) {
  const d = nut.dataset.bnTmba, x = bnX(d); if (!x || x.chi_doc) return;
  const goc = S.xem === 'mb' ? $('#app') : $('#khung'); let e = $('#tha-bn');
  if (!e || e.parentElement !== goc) { if (e) e.remove(); goc.insertAdjacentHTML('beforeend', '<div class="tha ht-menu" id="tha-bn" hidden></div>'); e = $('#tha-bn'); }
  const dang = !e.hidden && e.dataset.nut === 'tm:' + d; dongTha(); if (dang) return;
  const muc = (ic, chu, viec, xoa) => '<button type="button" class="tha-muc' + (xoa ? ' ht-xoa' : '') + '" role="menuitem" tabindex="-1" data-bn-tmviec="' + viec + '" data-bn-d="' + esc(d) + '">'
    + bnI(ic, xoa ? 'var(--canh)' : 'var(--chu)', 16) + '<span>' + esc(chu) + '</span></button>', vach = '<div class="ht-vach" role="separator"></div>';
  const gh = BN.ghim.includes(d), ms = BN.moSan.has(d);
  e.innerHTML = '<div class="ht-menu-ds" role="menu" aria-label="' + esc(CHU_BN.them) + '">' + (x.loai === 'thumuc'
    ? muc('file-plus', CHU_BN.taoTep, 'taoTep') + muc('folder-plus', CHU_BN.taoTm, 'taoTm') + vach + muc(gh ? 'pin-off' : 'pin', gh ? CHU_BN.boGhim : CHU_BN.ghimDau, 'ghim')
      + muc(ms ? 'folder' : 'folder-open', ms ? CHU_BN.thoiMoSan : CHU_BN.moSan, 'moSan') + vach + muc('file-down', CHU_BN.taiTm, 'tai') + muc('pencil', CHU_BN.doiTen, 'doiTen')
    : muc('pencil', CHU_BN.doiTen, 'doiTen')) + muc('trash-2', CHU_BN.xoa, 'xoa', true) + '</div>';
  e.hidden = false; e.dataset.nut = 'tm:' + d; nut.setAttribute('aria-expanded', 'true');
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight);
  Object.assign(e.style, {position: 'fixed', right: 'auto', left: v['left'] + 'px', top: v['top'] + 'px', zIndex: 90});
  const dau = e.querySelector('[role="menuitem"]'); if (dau) dau.focus();
}
// hộp tên (T7-04, T7-05, T7-05b): tạo tệp (đuôi .md cố định) / tạo thư mục con / đổi tên; nút Tạo / Lưu tắt khi tên lỗi
function bnHopTen(kieu, d) {   // kieu: tep | thumuc (tạo trong thư mục d) · doi (đổi tên d)
  const x = kieu === 'doi' ? bnX(d) : null; if (kieu === 'doi' && !x) return;
  const tm = kieu === 'thumuc' || (x && x.loai === 'thumuc'), duoi = tm ? '' : (x && /\.txt$/i.test(x.ten) ? '.txt' : '.md');
  const dau = x ? (duoi ? x.ten.slice(0, -duoi.length) : x.ten) : '';
  BN.ten0 = {kieu, d, duoi, cha: kieu === 'doi' ? bnCha(d) : d, cu: x ? x.ten : null};
  bnHop(kieu === 'doi' ? 'pencil' : tm ? 'folder-plus' : 'file-plus', kieu === 'doi' ? CHU_BN.doiTen : tm ? CHU_BN.taoTm : CHU_BN.taoTep,
    '<div><label for="bn-tenmoi">' + esc(tm ? CHU_BN.tenTm : CHU_BN.tenTep) + '</label><div class="bn-o-ten"><input id="bn-tenmoi" maxlength="120" autocomplete="off" value="' + esc(dau) + '" aria-describedby="bn-ten-loi">'
    + (duoi ? '<span class="bn-duoi">' + duoi + '</span>' : '') + '</div><p class="bn-ten-loi" id="bn-ten-loi" role="alert"></p></div>',
    '<button type="button" class="btn btn-chinh" data-bn-tenok disabled>' + (kieu === 'doi' ? esc(CHU_BN.luu) : bnI(tm ? 'folder-plus' : 'file-plus', 'currentColor', 16) + esc(CHU_BN.tao)) + '</button>');
  const o = $('#bn-tenmoi'); if (o) { o.focus(); o.select(); bnKiemTen(false); }
}
const BN_TEN_WIN = /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i;   // máy chủ caytep.TEN_WINDOWS
function bnKiemTen(hien, loiMay) {   // trả tên gửi máy chủ hoặc null; hien: đã gõ → hiện câu lỗi
  const o = $('#bn-tenmoi'), k = BN.ten0, nut = $('[data-bn-tenok]'), l = $('#bn-ten-loi'); if (!o || !k || !nut) return null;
  const goc = o.value.trim(), ten = goc + k.duoi, ds = (BN.cay[k.cha] || []).filter(y => y.ten !== k.cu);
  let loi = loiMay || '';
  if (!loi && !goc) loi = hien ? CHU_BN.tenRong : ' ';
  else if (!loi && BN_TEN_WIN.test(goc.split('.')[0])) loi = bnD(CHU_BN.tenWin(), {'tên': goc});
  else if (!loi && ds.some(y => y.ten.toLowerCase() === ten.toLowerCase())) loi = bnD(CHU_BN.tenTrung(), {'tên': ten});
  else if (!loi && k.cu === ten) loi = ' ';   // đổi tên mà chưa đổi: tắt nút, không báo
  l.textContent = loi.trim(); o.classList.toggle('sai', !!loi.trim()); o.setAttribute('aria-invalid', String(!!loi.trim())); nut.disabled = !!loi;
  return loi ? null : ten;
}
async function bnGuiTen(nut) {
  const k = BN.ten0, ten = bnKiemTen(true); if (!k || !ten) return; nut.disabled = true; let r;
  try { r = k.kieu === 'doi' ? await bnApi('/tep/doiten', {duong: k.d, ten}) : await bnApi('/tep/tao', {duong: k.d, ten, loai: k.kieu}); }
  catch (e) { const ma = e.ct && e.ct.ma;
    if (ma === 'da_co') return bnKiemTen(true, bnD(CHU_BN.tenTrung(), {'tên': ten}));
    if (ma === 'ten_danh_rieng') return bnKiemTen(true, bnD(CHU_BN.tenWin(), {'tên': ten}));
    nut.disabled = false; bnLoi(e); return; }
  bnDongHop(); BN.ten0 = null;
  if (k.kieu === 'doi') { const cu = k.d, moi = r.duong, doi = p => p === cu ? moi : p.startsWith(cu + '/') ? moi + p.slice(cu.length) : p;
    BN.mo = new Set([...BN.mo].map(doi)); BN.chon = doi(BN.chon || ''); await bnNapLai(); return; }
  if (k.d) BN.mo.add(k.d); await bnNapLai();
  if (k.kieu === 'tep') await bnMoTep(r.duong);   // tạo xong: tệp mới được chọn, khung xem mở (da_tao)
}
async function bnNapLai() {   // sau tạo / đổi tên / xóa / hoàn tác: nạp lại ghim + các thư mục đang có, bỏ thư mục không còn
  const lan = BN.lan; let g;
  try { g = await bnApi('/tep/ghim'); const ds = ['', ...[...BN.mo].sort()], cay = {};
    for (const d of ds) { if (d && !(cay[bnCha(d)] || []).some(y => y.ten === d.split('/').pop() && y.loai === 'thumuc')) { BN.mo.delete(d); continue; }
      try { cay[d] = (await bnApi('/tep?duong=' + encodeURIComponent(d))).muc || []; } catch (e) { BN.mo.delete(d); } }
    if (lan !== BN.lan) return; BN.cay = cay; BN.ghim = g.ghim || []; BN.moSan = new Set(g.mo || []);
  } catch (e) { bnLoi(e); return; }
  if (BN.chon && !bnX(BN.chon)) { BN.chon = ''; BN.xem = null; BN.man = 'cay'; }
  else if (BN.chon && BN.xem && !BN.xem.loai) { await bnMoTep(BN.chon, true); return; }
  bnVe();
}
async function bnHopXoa(d) {   // T7-06 tệp / T7-07 thư mục (đếm tệp bên trong bằng đo trước của Tải thư mục)
  const x = bnX(d); if (!x) return; let n = 0;
  if (x.loai === 'thumuc') { try { n = (await bnApi('/tep/nen?duong=' + encodeURIComponent(d) + '&do=1')).so_tep || 0; } catch (e) { bnLoi(e); return; } }
  bnHop('trash-2', bnD(x.loai === 'thumuc' ? CHU_BN.xoaTmT : CHU_BN.xoaTepT, {'tên': x.ten, n: String(n).padStart(2, '0')}), '<p>' + cum(CHU_BN.xoaThan()) + '</p>',
    '<button type="button" class="btn btn-chinh" data-bn-xoaok="' + esc(d) + '">' + bnI('trash-2', 'currentColor', 16) + esc(CHU_BN.xoa) + '</button>');
}
async function bnXoa(d, nut) {
  const x = bnX(d); if (!x) return; nut.disabled = true; let r;
  try { r = await bnApi('/tep/xoa', {duong: d}); } catch (e) { nut.disabled = false; bnLoi(e); return; }
  bnDongHop(); BN.ghim = BN.ghim.filter(p => p !== d && !p.startsWith(d + '/')); await bnNapLai();
  bao(bnD(CHU_BN.daXoa, {'tên': x.ten}), 'xong'); clearTimeout(bao.h); const e = $('#tb-msg');   // da_xoa: hộp báo nhanh + Hoàn tác (T7-08)
  if (r.commit) e.insertAdjacentHTML('beforeend', '<button type="button" class="bn-ht" data-bn-htt="' + esc(r.commit) + '">' + esc(CHU_BN.hoanTac) + '</button>');
  bao.h = setTimeout(() => { e.hidden = true; }, 10000);
}
async function bnHoanTacTep(commit, nut) {
  if (nut) nut.disabled = true; $('#tb-msg').hidden = true;
  try { await bnApi('/tep/hoantac', {commit}); } catch (e) { bnLoi(e); return; }
  await bnNapLai(); bao(CHU_BN.daHt, 'xong');
}
async function bnGhimTm(d, loai) {   // Ghim lên đầu / Luôn mở sẵn: lưu đè 02 danh sách (0 commit)
  const gh = BN.ghim.slice(), ms = new Set(BN.moSan);
  if (loai === 'ghim') { const i = gh.indexOf(d); if (i >= 0) gh.splice(i, 1); else gh.push(d); } else if (ms.has(d)) ms.delete(d); else ms.add(d);
  let r; try { r = await bnApi('/tep/ghim', {ghim: gh, mo: [...ms]}); } catch (e) { bnLoi(e); return; }
  BN.ghim = r.ghim || []; BN.moSan = new Set(r.mo || []);
  if (BN.moSan.has(d) && !BN.mo.has(d)) { try { await bnTaiTm(d); BN.mo.add(d); } catch (e) { bnLoi(e); } }
  bnVe();
}
async function bnTai(d) {   // Tải thư mục: đo trước (quá trần → câu báo máy chủ), rồi tải tệp nén
  try { await bnApi('/tep/nen?duong=' + encodeURIComponent(d) + '&do=1'); } catch (e) { bnLoi(e); return; }
  const a = document.createElement('a'); a.href = '/api/bonao/' + encodeURIComponent(BN.ma) + '/tep/nen?duong=' + encodeURIComponent(d); a.download = '';
  document.body.appendChild(a); a.click(); a.remove();
}
// ---- tìm (máy chủ /tep/tim, như trang Files của mã tham khảo – 0 bảng; không vào tên "." / "_")
function bnVeGiu() { const o = $('#bn-tim'), dang = o && document.activeElement === o, vt = o ? o.selectionStart : null; bnVe();
  const n = $('#bn-tim'); if (n && dang) { n.focus(); if (vt !== null) n.setSelectionRange(vt, vt); } }
async function bnTim() {
  const q = BN.q.trim(), lan = ++BN.lanTim; if (!q) return;
  let r; try { r = await bnApi('/tep/tim?q=' + encodeURIComponent(q) + '&kieu=' + BN.kieu); } catch (e) { if (lan === BN.lanTim) bnLoi(e); return; }
  if (lan !== BN.lanTim || q !== BN.q.trim()) return; BN.kq = r.muc || []; BN.con = !!r.con; bnVeGiu();
}
// ---- bong bóng vùng cấm (CDO S4, bản vẽ VB_cam): bấm / rê ổ khóa → T7-09; điện thoại không rê được nên bấm
function bnPop(o) { bnPopDong(); const goc = S.xem === 'mb' ? $('#app') : $('#khung'), rb = o.getBoundingClientRect();
  goc.insertAdjacentHTML('beforeend', '<div class="bn-pop" role="tooltip">' + esc(CHU_BN.cam) + '</div>');
  const p = $('.bn-pop'), w = p.getBoundingClientRect().width;
  Object.assign(p.style, {left: Math.max(8, Math.min(innerWidth - 8 - w, Math.round(rb.left - 12))) + 'px', top: Math.round(rb.bottom + 6) + 'px'}); }
function bnPopDong() { $$('.bn-pop').forEach(x => x.remove()); }
// ---- bấm (pha bắt, như khối <KHO>)
// ---- Tự học (0.12.4 T124-11 QĐ837, QĐ838, QĐ469, QĐ474, QĐ499 (4), QĐ483; T124-13 QĐ844–QĐ846; bản vẽ CDO 155 M8; CDA 6.37.51)
// Phần lấy từ mã nguồn bên thứ ba (commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): `dashboard/console.js`
// 2680–2875 `renderLearn` (chỉ số, Hoàn tác lần học gần nhất, nhật ký học) – lấy bố cục qua bản vẽ CDO 155 M8, viết lại: 04 ô số
// theo bản vẽ (không số token), không nút Học ngay / Dừng / cấu hình (chưa có QĐ), thêm khối báo nhóm bị bỏ qua (T124-13).
const CHU_HOC = {the: 'Tự học',   // QĐ469 (tên màn theo ảnh 111)
  m1: 'Mục tri thức', m2: 'Mẻ học hôm nay', m3: 'Lần ghi sổ', m4: 'Lượt AI hôm nay',   // T8-01…T8-04 (QĐ854)
  gs: 'Lần ghi sổ gần đây', nk: 'Nhật ký học', undo: 'Hoàn tác lần học gần nhất', dangHoc: 'Đang học…',   // T8-06…T8-09 (QĐ854)
  me: 'Mẻ học · thêm {a}, sửa {b}, hết hiệu lực {c}',   // T8-10 (QĐ854)
  get anhSua() { return (typeof xh === 'function' ? xh : String)('{Gọi} sửa 01 mục'); },   // T8-11 (QĐ854)
  get anhGo() { return (typeof xh === 'function' ? xh : String)('{Gọi} gỡ 01 mục'); },
  get uuTien() { return (typeof xh === 'function' ? xh : String)('{Gọi} ưu tiên 01 mục'); },   // T8-31…T8-35 (CDO HOI-T12411-2, QĐ854)
  get boUuTien() { return (typeof xh === 'function' ? xh : String)('{Gọi} bỏ ưu tiên 01 mục'); },
  get khoa() { return (typeof xh === 'function' ? xh : String)('{Gọi} khóa 01 mục'); },
  get moKhoa() { return (typeof xh === 'function' ? xh : String)('{Gọi} mở khóa 01 mục'); },
  get htTt() { return (typeof xh === 'function' ? xh : String)('{Gọi} hoàn tác 01 thao tác'); },
  hetNguon: 'Mục tri thức hết hiệu lực vì tài liệu nguồn đã gỡ',
  get ghiChu() { return (typeof xh === 'function' ? xh : String)('{Gọi} thêm 01 ghi chú ở thư mục {tên}'); },
  get ghiChuXoa() { return (typeof xh === 'function' ? xh : String)('{Gọi} thêm 01 ghi chú ở thư mục đã xóa'); },   // T8-34b (QĐ854): thư mục đã xóa
  get htMe() { return (typeof xh === 'function' ? xh : String)('{Gọi} hoàn tác lần học lúc {giờ}'); },
  khac: 'Cập nhật sổ tri thức',   // T8-36 (QĐ854): lần ghi sổ không thuộc loại nào ở trên
  nkDong: 'Học {n} cuộc trò chuyện · {m} lượt AI · thêm {a}, sửa {b}',   // T8-12 (số theo CPO HOI-T12411-1, QĐ854)
  nkLoi: 'Mẻ học dừng: AI không trả lời, mẻ sau học lại', nkHoan: 'Mẻ học hoãn: AI đã hết hạn mức, mẻ sau học lại',   // T8-13, T8-16
  nkJson: 'Mẻ học dừng: AI trả lời không đúng mẫu, mẻ sau học lại', nkGhi: 'Mẻ học dừng: chưa ghi được sổ tri thức, mẻ sau học lại',   // T8-17, T8-18
  nkBo: 'Bỏ qua {n} sự việc sau 03 lần học hỏng',   // T8-19
  rongGs: 'Chưa có lần học nào.', rongNk: 'Chưa có nhật ký học.', xemThem: 'Xem thêm',   // T8-14
  daUndo: 'Đã hoàn tác lần học lúc {giờ}.',   // T8-15
  get daDoi() { return (typeof xh === 'function' ? xh : String)('Không hoàn tác được vì sổ tri thức đã thay đổi sau lần học này. {Gọi} sửa hoặc gỡ mục ở mục Tệp tin.'); },   // T8-29 (QĐ854; tên màn trong câu thêm chữ mục, QĐ139)
  get dangChan() { return (typeof xh === 'function' ? xh : String)('Bộ não đang học nên chưa hoàn tác được. {Gọi} thử lại khi mẻ học xong.'); },   // T8-30 (QĐ854)
  bqT: '{n} nhóm sự việc bị bỏ qua sau 03 lần học hỏng',   // T8-20 (QĐ854)
  get bqG() { return (typeof xh === 'function' ? xh : String)('AI chưa học được các sự việc này. {Gọi} nhờ AI xem nguyên nhân hoặc cho học lại.'); },   // T8-21
  bqD: '{n} sự việc', bqLy: 'Lý do: {lý do}',   // T8-22
  lyDo: {json_hong: 'AI trả lời không đúng mẫu', loi_ghi: 'chưa ghi được sổ tri thức', loi: 'lỗi khi gọi AI'},
  nhoAi: 'Nhờ AI xử lý', hocLai: 'Học lại',   // T8-23, T8-24
  nhoCau: 'Mẻ học bộ não bỏ qua {n} sự việc ({m} nhóm) sau 03 lần học hỏng. Nhờ AI xem nguyên nhân và cách xử lý.',   // T8-25
  daHocLai: 'Đã đưa {n} sự việc vào mẻ học sau.'};   // T8-26
const HOC_HIEN = 5;   // bản vẽ M8: 05 dòng + "Xem thêm" (≤ 12 lần)
const HOC_CUM = ['mẻ học', 'Mẻ học', 'Tệp tin', 'học lại', 'học hỏng'];   // CDO SOAT 233fbef (Quychuan dòng 121): cụm không ngắt dòng
const hocN = s => HOC_CUM.reduce((a, c) => a.split(c).join(c.replace(/ /g, NB)), String(s));
ICON['history'] = ICON['history'] || svgLucide('history', ['M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8', 'M3 3v5h5', 'M12 7v5l4 2']);   // Lucide (ISC) – bản vẽ 155 M8
ICON['folder-tree'] = ICON['folder-tree'] || svgLucide('folder-tree', ['M20 10a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1h-2.5a1 1 0 0 1-.8-.4l-.9-1.2A1 1 0 0 0 15 3h-2a1 1 0 0 0-1 1v5a1 1 0 0 0 1 1Z',
  'M20 21a1 1 0 0 0 1-1v-3a1 1 0 0 0-1-1h-2.9a1 1 0 0 1-.88-.55l-.42-.85a1 1 0 0 0-.92-.6H13a1 1 0 0 0-1 1v5a1 1 0 0 0 1 1Z', 'M3 5a2 2 0 0 0 2 2h3', 'M3 3v13a2 2 0 0 0 2 2h3']);   // Lucide (ISC) – QĐ842
const hocSo = n => Number.isInteger(n) ? soVN(n) : '–';
const hocLuc = s => gio(s) + ' · ' + ngay(s);
function bnHtmlThe() {   // 02 thẻ đầu trang Bộ não (bản vẽ M1, M8)
  const t = (k, ic, chu) => { const on = BN.the === k; return '<button type="button" class="tab' + (on ? ' on' : '') + '" role="tab" aria-selected="' + on + '" data-bn-the="' + k + '">'
    + bnI(ic, on ? 'var(--xanh-chu)' : 'var(--phu)', 16) + esc(chu) + '</button>'; };
  return t('tep', 'folder-tree', CHU_BN.tep) + t('hoc', 'history', CHU_HOC.the);
}
function hocDongGs(x) {   // 01 lần ghi sổ: loại + giờ + tệp sổ đã đổi
  const c = x.loai === 'me' || x.loai === 'ra' ? bnD(CHU_HOC.me, {a: hai(x.moi || 0), b: hai(x.sua || 0), c: hai(x.het || 0)})
    : x.loai === 'sua' ? CHU_HOC.anhSua : x.loai === 'go' ? CHU_HOC.anhGo : x.loai === 'uutien' ? CHU_HOC.uuTien : x.loai === 'bo_uutien' ? CHU_HOC.boUuTien
    : x.loai === 'khoa' ? CHU_HOC.khoa : x.loai === 'mo_khoa' ? CHU_HOC.moKhoa : x.loai === 'hoantac_tt' ? CHU_HOC.htTt : x.loai === 'het_nguon' ? CHU_HOC.hetNguon
    : x.loai === 'ghichu' ? (x.thumuc_ten ? bnD(CHU_HOC.ghiChu, {'tên': x.thumuc_ten}) : CHU_HOC.ghiChuXoa)
    : x.loai === 'hoantac_me' && x.gio_me ? bnD(CHU_HOC.htMe, {'giờ': gio(x.gio_me)}) : CHU_HOC.khac;
  return '<div class="bn-dg">' + bnI('list-checks', 'var(--phu)', 16) + '<div class="bn-ct"><div>' + cum(hocN(c)) + '</div><div class="phu">' + esc([hocLuc(x.luc)].concat(x.tep || []).join(' · ')) + '</div></div></div>';
}
function hocChuNk(x) {   // 01 mẻ trong nhật ký học: [icon, màu, chữ]
  if (x.kq === 'xong' && x.me === 'ra') return ['circle-check', 'var(--dat)', bnD(CHU_HOC.me, {a: hai(0), b: hai(x.sua || 0), c: hai(x.het || 0)})];   // mẻ rà – theo T8-10 (QĐ854) (HOI-T12411-2)
  if (x.kq === 'xong') {   // T8-12: vế thiếu số trong tệp nhật ký (mẻ cũ) thì bỏ vế đó
    const v = bnD(CHU_HOC.nkDong, {n: hai(x.cuoc), m: hai(x.luot_ai), a: hai(x.moi || 0), b: hai(x.thay || 0)}).split(' · ');
    return ['circle-check', 'var(--dat)', v.filter((_, i) => i > 1 || Number.isInteger(i ? x.luot_ai : x.cuoc)).join(' · ')]; }
  if (x.kq === 'hoan') return ['hourglass', 'var(--xem)', CHU_HOC.nkHoan];
  const c = x.kq === 'json_hong' ? CHU_HOC.nkJson : x.kq === 'loi_ghi' ? CHU_HOC.nkGhi : CHU_HOC.nkLoi;
  return ['circle-alert', 'var(--xem)', c + (x.bo_qua ? ' · ' + bnD(CHU_HOC.nkBo, {n: hai(x.bo_qua)}) : '')];
}
function hocKhoi(tieu, ds, het, kieu, rong) {   // 01 khối: tiêu đề + 05 dòng + Xem thêm (≤ 12)
  const than = ds.length ? (het ? ds : ds.slice(0, HOC_HIEN)).map(kieu).join('')
    : '<div class="kn-rong bn-rongk">' + bnI('history', 'var(--phu)', 28) + '<div>' + esc(rong) + '</div></div>';
  return '<div class="the bn-k"><div class="bn-dau"><b>' + esc(tieu) + '</b></div><div class="bn-than">' + than + '</div>'
    + (ds.length > HOC_HIEN && !het ? '<div class="bn-chan"><button type="button" class="btn btn-phu nho" data-bn-xt="' + (kieu === hocDongGs ? 'gs' : 'nk') + '">' + esc(CHU_HOC.xemThem) + '</button></div>' : '') + '</div>';
}
function hocHtmlBq() {   // T124-13 khối báo nhóm bị bỏ qua (QĐ844; T8-20…T8-24): có ≥ 01 nhóm thì hiện, viền --vien-xem, 0 vạch mép trái (QĐ575)
  const ds = (BN.bq && BN.bq.nhom) || []; if (!ds.length) return '';
  return '<div class="bn-bq" id="bn-boqua" role="status"><div class="bn-bq-dau">' + bnI('circle-alert', 'var(--xem)', 20) + '<div><b>' + cum(hocN(bnD(CHU_HOC.bqT, {n: hai(ds.length)}))) + '</b>'
    + '<div class="phu">' + cum(hocN(CHU_HOC.bqG)) + '</div></div></div><div class="bn-bq-ds">'
    + ds.map(g => '<div class="bn-bq-d"><span><b>' + cum(bnD(CHU_HOC.bqD, {n: hai(g.so)})) + '</b> · ' + esc(g.ngay ? ngay(g.ngay) : '') + '</span><span class="phu">'
      + esc(bnD(CHU_HOC.bqLy, {'lý do': CHU_HOC.lyDo[g.ly_do] || CHU_HOC.lyDo.loi})) + '</span></div>').join('')
    + '</div><div class="bn-bq-nut"><button type="button" class="btn btn-chinh" data-bn-nhoai>' + bnI('message-square', 'var(--chu-tren-nut)', 16) + esc(CHU_HOC.nhoAi) + '</button>'
    + '<button type="button" class="btn btn-phu" data-bn-hoclai>' + bnI('refresh-cw', 'var(--chu)', 16) + esc(CHU_HOC.hocLai) + '</button></div></div>';
}
function bnHtmlHoc() {   // M8: khối báo + 04 ô số + nút hoàn tác + 02 khối cao bằng nhau
  const h = BN.hoc; if (!h) return '';
  const o = (ic, nhan, so) => '<div class="the bn-o"><div class="bn-on">' + bnI(ic, 'var(--phu)', 16) + '<span>' + esc(nhan) + '</span></div><div class="bn-os">' + hocSo(so) + '</div></div>';
  const s = h.so || {}, dang = !!(h.hoan_tac && h.hoan_tac.dang), co = !!(h.hoan_tac && h.hoan_tac.tep);
  return hocHtmlBq() + '<div class="bn-so4">' + o('brain', CHU_HOC.m1, s.muc) + o('history', CHU_HOC.m2, s.me_hom_nay) + o('list-checks', CHU_HOC.m3, s.lan_ghi) + o('sparkles', CHU_HOC.m4, s.luot_ai) + '</div>'
    + '<div class="bn-nut"><button type="button" class="btn btn-phu" data-bn-hthoc' + (co && !dang ? '' : ' disabled') + '>' + bnI('rotate-ccw', 'var(--chu)', 16) + esc(CHU_HOC.undo) + '</button>'
    + (dang ? '<span class="bn-dang">' + bnI('loader', 'var(--xanh-chu)', 16) + esc(CHU_HOC.dangHoc) + '</span>' : '') + '</div>'
    + '<div class="bn-2k">' + hocKhoi(CHU_HOC.gs, h.lan_ghi || [], BN.gsHet, hocDongGs, CHU_HOC.rongGs)
    + hocKhoi(CHU_HOC.nk, h.nhat_ky || [], BN.nkHet, x => { const [ic, m, c] = hocChuNk(x); return '<div class="bn-dg">' + bnI(ic, m, 16) + '<div class="bn-ct"><div>' + cum(hocN(c)) + '</div><div class="phu">' + esc(hocLuc(x.luc)) + '</div></div></div>'; }, CHU_HOC.rongNk) + '</div>';
}
async function napHoc() {
  const lan = ++BN.lan;
  try { const [h, q] = await Promise.all([bnApi('/hoc'), bnApi('/hoc/boqua')]); if (lan !== BN.lan) return; BN.hoc = h; BN.bq = q; }
  catch (e) { bnLoi(e); return; }
  bnVe();
  if (BN.cuon) { const e = document.getElementById(BN.cuon); BN.cuon = null; if (e) e.scrollIntoView({block: 'start'}); }   // tin chuông hoc_boqua → khối báo
}
async function hocHoanTac(nut) {   // H1: gửi tên tệp mẻ trang đang hiện – máy chủ kiểm lại mẻ mới nhất
  const tep = BN.hoc && BN.hoc.hoan_tac && BN.hoc.hoan_tac.tep; if (!tep) return;
  if (nut) nut.disabled = true;
  try { const r = await bnApi('/hoc/hoantac', {tep}); bao(hocN(bnD(CHU_HOC.daUndo, {'giờ': gio(r.luc)})), 'xong'); }
  catch (e) { const ma = e && e.ct && e.ct.ma;
    if (e && e.status === 409 && ma === 'da_doi') bao(hocN(cau(CHU_HOC.daDoi)), 'loi');
    else if (e && e.status === 409 && ma === 'dang_hoc') bao(hocN(cau(CHU_HOC.dangChan)), 'thongtin');
    else if (!(e && e.status === 409)) bnLoi(e); }
  await napHoc();
}
async function hocHocLai(nut) {
  if (nut) nut.disabled = true;
  try { const r = await bnApi('/hoc/hoclai', {}); bao(hocN(bnD(CHU_HOC.daHocLai, {n: hai(r.n)})), 'xong'); }
  catch (e) { if (!(e && e.status === 409)) bnLoi(e); }
  await napHoc();
}
async function hocNhoAi() {   // T8-23: mở Trò chuyện mới, điền sẵn T8-25; người dùng tự bấm gửi (QĐ837); tin đầu cuộc mới kèm {bonao, tep}
  const ds = (BN.bq && BN.bq.nhom) || []; if (!ds.length) return;
  D.nhoAi = {bonao: BN.ma, tep: ds.map(g => g.tep)};
  S.trang = '08'; ve(); await napTroChuyen();
  const m = $('[data-tc-moi]'); if (m) m.click();
  const o = $('#tc-o'); if (o) { o.value = bnD(CHU_HOC.nhoCau, {n: hai(ds.reduce((a, g) => a + g.so, 0)), m: hai(ds.length)}); if (typeof onCao === 'function') onCao(o); o.focus(); }
}
if (typeof document !== 'undefined' && document.addEventListener) {
  document.addEventListener('click', async ev => {
    const cam = ev.target.closest && ev.target.closest('[data-bn-cam]');
    if (cam) { ev.stopImmediatePropagation(); ev.preventDefault(); if ($('.bn-pop') && S.xem === 'mb') bnPopDong(); else bnPop(cam); return; }   // QĐ842 M7: máy tính bấm luôn hiện; điện thoại bấm lại thì tắt (CDO soát a7e1fd9)
    bnPopDong();
    const t = ev.target.closest && ev.target.closest('[data-bn-n],[data-bn-xem],[data-bn-kieu],[data-bn-ba],[data-bn-viec],[data-bn-dong],[data-bn-luu],[data-bn-go],[data-bn-ht],[data-bn-het],[data-bn-lai],'
      + '[data-bn-tmba],[data-bn-tmviec],[data-bn-tao],[data-bn-tenok],[data-bn-xoaok],[data-bn-htt],[data-bn-the],[data-bn-hthoc],[data-bn-hoclai],[data-bn-nhoai],[data-bn-xt]');   // T124-09 M7; T124-11, T124-13
    if (!t) return; ev.stopImmediatePropagation(); const d = t.dataset; if (!d.bnBa && !d.bnTmba) dongTha();
    if (d.bnThe) { if (BN.the !== d.bnThe) { BN.the = d.bnThe; BN.gsHet = BN.nkHet = false; if (BN.the === 'tep') { bnVe(); await napBn(); } else { bnVe(); await napHoc(); } } return; }   // T124-11: 02 thẻ
    if ('bnHthoc' in d) { await hocHoanTac(t); return; }
    if ('bnHoclai' in d) { await hocHocLai(t); return; }   // T124-13
    if ('bnNhoai' in d) { await hocNhoAi(); return; }
    if (d.bnXt) { BN[d.bnXt === 'gs' ? 'gsHet' : 'nkHet'] = true; bnVe(); return; }
    if (d.bnTmba !== undefined) { bnMenuTm(t); return; }
    if (d.bnTmviec) { dongTha(); const v = d.bnTmviec, p = d.bnD;
      if (v === 'taoTep' || v === 'taoTm') bnHopTen(v === 'taoTep' ? 'tep' : 'thumuc', p); else if (v === 'doiTen') bnHopTen('doi', p);
      else if (v === 'xoa') await bnHopXoa(p); else if (v === 'tai') await bnTai(p); else await bnGhimTm(p, v); return; }
    if (d.bnTao) { bnHopTen(d.bnTao, ''); return; }
    if ('bnTenok' in d) { await bnGuiTen(t); return; }
    if (d.bnXoaok !== undefined) { await bnXoa(d.bnXoaok, t); return; }
    if (d.bnHtt) { await bnHoanTacTep(d.bnHtt, t); return; }
    if (d.bnN !== undefined) { const duong = d.bnN, x = (BN.cay[duong.includes('/') ? duong.slice(0, duong.lastIndexOf('/')) : ''] || []).find(y => y.ten === duong.split('/').pop());
      if (x && x.loai === 'thumuc') { if (BN.mo.has(duong)) BN.mo.delete(duong); else { try { await bnTaiTm(duong); } catch (e) { bnLoi(e); return; } BN.mo.add(duong); } bnVe(); }
      else await bnMoTep(duong); }
    else if (d.bnXem) bnHopXem(d.bnXem);
    else if (d.bnKieu) { BN.kieu = d.bnKieu; if (BN.q.trim()) { BN.kq = null; bnTim(); } else bnVe(); }
    else if (d.bnBa) bnMenu(t);
    else if (d.bnViec) { dongTha(); const m = bnMucCua(d.bnMa); if (!m) return;
      if (d.bnViec === 'sua') bnHopSua(m.ma); else if (d.bnViec === 'go') bnHopGo(m.ma);
      else if (d.bnViec === 'khoa') await bnGhi('khoa', {ma: m.ma, bat: !m.khoa}, m.khoa ? CHU_BN.daMoKhoa : CHU_BN.daKhoa);
      else await bnGhi('luongui', {ma: m.ma, bat: !m.luongui}, m.luongui ? CHU_BN.daTat : CHU_BN.daBat); }
    else if ('bnDong' in d) bnDongHop();
    else if (d.bnLuu) await bnGhi('sua', {ma: d.bnLuu, noidung: ($('#bn-nd') || {}).value || '', lydo: bnLyDo()}, CHU_BN.daSua, t);
    else if (d.bnGo) await bnGhi('go', {ma: d.bnGo, lydo: bnLyDo()}, CHU_BN.daGo, t);
    else if (d.bnHt) await bnHoanTac(d.bnHt, t);
    else if ('bnHet' in d) { BN.het = !BN.het; bnVe(); }
    else if ('bnLai' in d) { BN.man = 'cay'; bnVe(); }
  }, true);
  document.addEventListener('input', ev => {
    if (ev.target && ev.target.id === 'bn-tenmoi') { bnKiemTen(true); return; }   // T7-05, T7-05b
    if (!ev.target || ev.target.id !== 'bn-tim') return; BN.q = ev.target.value; clearTimeout(BN.tH);
    if (!BN.q.trim()) { BN.kq = null; ++BN.lanTim; bnVeGiu(); return; }
    BN.tH = setTimeout(bnTim, 250);   // gõ liền: 01 lượt gọi sau khi ngừng gõ
  });
  document.addEventListener('mouseover', ev => { const cam = ev.target.closest && ev.target.closest('[data-bn-cam]'); if (cam && S.xem !== 'mb') bnPop(cam); });
  document.addEventListener('mouseout', ev => { if (ev.target.closest && ev.target.closest('[data-bn-cam]') && S.xem !== 'mb') bnPopDong(); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && $('#h-bn') && !$('#h-bn').hidden) bnDongHop();
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'bn-tenmoi') { ev.preventDefault(); const n = $('[data-bn-tenok]'); if (n && !n.disabled) bnGuiTen(n); } });
  addEventListener('resize', () => { if (S.trang === 'bn') { bnPopDong(); bnVe(); } });
}
// </BONAO>

// <BMC> 0.12.6 T126-02 – màn 06 Bộ mã chung (QĐ79 màn 06, QĐ863, QĐ864, QĐ866 "A. Làm đủ", QĐ873; bản vẽ V2 của CDO 13/12/2026, lớp bmv-*;
// hợp đồng /api/bomachung của T126-01). Chữ bản vẽ GĐ 1 đã duyệt + dấu kiểu mới; dòng có chú thích QĐ876 là chữ mới anh đã duyệt (gom 01 lần cuối bản,
// QĐ723 (2)). Không hiện mã nội bộ `id` (Kehoach T126-02). Tài khoản chỉ xem: ẩn nút ghi (máy chủ vẫn chặn 403).
const CHU_BMC = {
  them: 'Thêm', barcode: 'Sinh barcode nội bộ', tim: 'Tìm mã, tên', dangDung: 'Đang dùng', ngung: 'Ngừng dùng', tatCa: 'Tất cả', chuaGhep: 'Chưa ghép',
  o1: 'SKU đang dùng', o2: 'Mã ngoài chưa ghép', o3: 'Combo thiếu thành phần', moGhep: 'Mở Ghép mã ngoài',   // o2, moGhep QĐ876 (L4: "mã sàn" → "mã ngoài")
  cMa: 'Mã', cTen: 'Tên', cLoai: 'Loại', cDm: 'Định mức', cHl: 'Hiệu lực từ', cBan: 'Bản', cTt: 'Trạng thái', cNguon: 'Nguồn', cMaNgoai: 'Mã ngoài', cGhepVoi: 'Ghép với',
  cSku: 'SKU', cCombo: 'Combo', cThanhPhan: 'Thành phần', cSoChiec: 'Số chiếc', cGia: 'Giá / chiếc', cTien: 'Tiền tệ', cDen: 'đến',   // cThanhPhan… cDen QĐ876
  sua: 'Sửa', ls: 'Lịch sử', xoa: 'Xóa', dungLai: 'Dùng lại', boGhep: 'Bỏ ghép', ghep: 'Ghép', thieuTp: 'Thiếu thành phần', dangTai: 'Đang tải thêm…',
  ghi: 'Mã do máy cấp, không sửa. Sửa lỗi gõ sửa ngay trên bản đang dùng; thay đổi từ ngày tạo bản mới, bản cũ giữ để tính lại kỳ trước.',   // QĐ876 (QĐ864)
  ghiGhep: '01 mã ngoài chỉ ghép 01 mã trong cùng nguồn, cùng shop. Bỏ ghép: thôi ghép từ ngày chọn, số đã nạp giữ nguyên.',   // QĐ876
  maCap: 'Mã máy cấp khi lưu', huy: 'Hủy', luu: 'Lưu', donVi: 'Đơn vị', barcodeTu: 'Sinh khi lưu · đầu 20',   // maCap QĐ876
  apDung: 'Áp dụng thay đổi', kieu1: 'Sửa lỗi gõ', kieu1p: 'Sửa ngay trên bản đang dùng; số cũ hiện theo chữ mới.',
  kieu2: 'Thay đổi từ ngày', kieu2p: 'Tạo bản {moi} từ ngày chọn; bản {cu} giữ để tính lại kỳ trước.',   // kieu1p, kieu2p QĐ876
  xoaTieu: 'Không xóa được {dm} {ma}', xoaThan: 'Mã đang được {n} dòng số liệu dùng. Ngừng dùng: ẩn khỏi ô chọn và lần nạp mới, số cũ vẫn hiện đúng tên mã. Dùng lại được bất cứ lúc nào.',   // QĐ876
  daXoa: 'Đã xóa {dm} {ma} {ten}.', hoanTac: 'Hoàn tác', daLuu: 'Đã lưu.', daHoanTac: 'Đã hoàn tác.',   // daXoa, daLuu, daHoanTac QĐ876
  lsTieu: 'Lịch sử {dm} {ma}', lsRong: 'Chưa có thay đổi nào.',   // lsRong QĐ876
  rongTieu: 'Danh mục {dm} còn trống', rongPhu: 'Thêm từng {dm}; mã do máy cấp.',   // rongPhu QĐ876 (nạp file sang Cổng nạp 0.12.8, QĐ867)
  dmChon: 'Danh mục', chuaKhaiLoai: 'Chưa khai loại',   // chuaKhaiLoai QĐ876 (CDA L6 (3))
  boGhepTieu: 'Bỏ ghép {ma}', boGhepTu: 'Thôi ghép từ ngày', ghepTieu: 'Ghép {ma}', ghepLoai: 'Loại mã', themTieu: 'Thêm {dm}', suaTieu: 'Sửa {dm} {ma}',   // boGhepTu, ghepLoai QĐ876
  loi: {sai_truong: 'Kiểm lại ô {o}.', da_doi: 'Mã vừa được sửa ở nơi khác. Mở lại để xem bản mới.', tu_ngay_sai: 'Ngày áp dụng phải sau ngày hiệu lực của bản đang dùng.',
    da_dung: 'Mã đã được dùng, không xóa được.', barcode_trung: 'Barcode này đang thuộc SKU khác.', chong_lan_hieuluc: 'Đã có dòng ghép đang hiệu lực cho mã này.',
    so_da_cap: 'Số này đã cấp cho mã khác, không hoàn tác được.', da_hoantac: 'Thao tác này đã được hoàn tác.', sotk_qua_dai: 'Tên tài khoản không được chứa số tài khoản đầy đủ.',
    het_so: 'Danh mục đã dùng hết dải số.', khong_quyen: 'Tài khoản không có quyền sửa Bộ mã chung.', khong_xoa: 'Giá vốn tạm tính không xóa; thêm giá mới từ ngày khác.'},   // loi.* QĐ876
  nguoi: {chu: 'Chủ tài khoản', nhanvien: 'Nhân viên', ai: 'AI'},   // chu: bản vẽ; nhanvien, ai QĐ876 (C20 nguoi_sua_loai của Chủ → chu)
  viec: {them: 'Thêm mã · Bản 01', loigo: 'Sửa lỗi gõ', tungay: 'Bản {pb} từ {ngay}', ngung: 'Ngừng dùng', dunglai: 'Dùng lại', xoa: 'Xóa', boghep: 'Bỏ ghép', giavon: 'Giá mới', hoantac: 'Hoàn tác'}};   // viec.* trừ them QĐ876
// 13 danh mục (CDA phiếu 25 mục 12.1) + A15 Nhân viên (qua Sổ người A18, CDA L3) + C19 giá vốn tạm tính (CDA L2, Từ điển dòng 13; chữ hiện có dấu cách không ngắt sau "vốn") – nhóm theo bản vẽ GĐ 1.
// QĐ882: bỏ nhóm Tỷ giá (vào từ thanh trái), đánh số lại 01–07
const BMC_NHOM = [['01 · Công ty, kênh, shop', ['congty', 'kenh', 'shop', 'lydo_shopchet']], ['02 · Kho', ['kho']], ['03 · SKU', ['sku', 'barcode', 'giavon_tam']],
  ['04 · Combo', ['combo']], ['05 · Ghép mã ngoài, tài khoản', ['mangoai', 'taikhoan']], ['06 · Danh mục khác', ['nhacungcap', 'nhanvien', 'khoanchi']], ['07 · Khu vực', ['khuvuc']]];
// [tên, icon]; icon lydo_shopchet, giavon_tam QĐ876 (L1, L2). Tên "Lý do shop chết", "Ghép mã ngoài" QĐ876 (L1, L4).
const BMC_DM = {congty: ['Công ty', 'building-2'], kenh: ['Kênh', 'network'], shop: ['Shop', 'store'], lydo_shopchet: ['Lý do shop chết', 'circle-x'], kho: ['Kho', 'warehouse'],
  sku: ['SKU', 'package'], barcode: ['Barcode', 'barcode'], giavon_tam: ['Giá vốn tạm tính', 'circle-dollar-sign'], combo: ['Combo', 'boxes'], mangoai: ['Ghép mã ngoài', 'link-2'],
  taikhoan: ['Tài khoản', 'landmark'], nhacungcap: ['Nhà cung cấp', 'truck'], nhanvien: ['Nhân viên', 'users'], khoanchi: ['Khoản chi', 'receipt'], khuvuc: ['Khu vực', 'map-pin']};
const BMC_GHEP = ['barcode', 'combo', 'mangoai'];
// Nhãn giá trị mã (QĐ876 trừ 05 loại SKU – CDO V2 L6; 02 tên quà QĐ876).
const BMC_GT = {loai_sku: {hang: 'Hàng bán', combo: 'Combo', qua_kemdieukien: 'Quà kèm điều kiện', qua_khongdieukien: 'Quà không kèm điều kiện', baobi: 'Bao bì'},
  loai_tk: {banhang: 'Bán hàng', quangcao: 'Quảng cáo', nganhang: 'Ngân hàng'}, tinhtrang: {danglam: 'Đang làm', danghi: 'Đã nghỉ việc'},
  ds_loai_kenh: {tiktokshop: 'TikTok Shop', shopee: 'Shopee', trangbanhang: 'Trang bán hàng', tructiep: 'Trực tiếp', khac: 'Khác'},
  ds_nguon_mangoai: {tiktokshop: 'TikTok Shop', shopee: 'Shopee', pancake: 'Pancake', zalo: 'Zalo', telegram: 'Telegram', whatsapp: 'WhatsApp', mail: 'Mail'},
  ds_nhom_khoanchi: {banhang: 'Bán hàng', quanly: 'Quản lý', khuyenmai: 'Khuyến mãi', tonthat: 'Tổn thất', khac: 'Khác', nhansu: 'Nhân sự'},
  doituong: {sku: 'SKU', combo: 'Combo', taikhoan: 'Tài khoản', kho: 'Kho', shop: 'Shop'}, nguon_bc: {noibo: 'Nội bộ', nhacungcap: 'Nhà cung cấp'}};
// Ô nhập từng danh mục: [cột, nhãn, kiểu]; kiểu: chu · so · ngay · gt:<bảng nhãn> · ds:<danh sách mở rộng> · dm:<danh mục> · dm:sku:<loại>. Nhãn ngoài bản vẽ: QĐ876.
const BMC_O = {
  congty: [['ten', 'Tên', 'chu'], ['tien_goc', 'Tiền gốc', 'ds:ds_tien']],
  kenh: [['ten', 'Tên', 'chu'], ['loai', 'Loại kênh', 'ds:ds_loai_kenh']],
  shop: [['ten', 'Tên', 'chu'], ['ma_trensan', 'Mã trên sàn', 'chu'], ['kenh_id', 'Kênh', 'dm:kenh'], ['congty_id', 'Công ty', 'dm:congty'], ['thitruong', 'Thị trường', 'ds:ds_thitruong'], ['tien_ma', 'Tiền tệ', 'ds:ds_tien']],
  lydo_shopchet: [['ten', 'Tên', 'chu'], ['nhom', 'Nhóm', 'ds:ds_nhom_lydo_shopchet']],
  kho: [['ten', 'Tên', 'chu'], ['ma_kho_pancake', 'Mã kho Pancake', 'chu'], ['quocgia', 'Quốc gia', 'chu']],
  sku: [['ten', 'Tên', 'chu'], ['loai', 'Loại', 'gt:loai_sku'], ['donvi', 'Đơn vị', 'chu'], ['nganhhang', 'Ngành hàng', 'chu'], ['dinhmuc_baobi', 'Định mức', 'so']],
  taikhoan: [['ten', 'Tên', 'chu'], ['loai', 'Loại', 'gt:loai_tk'], ['sotk_4socuoi', '04 số cuối', 'chu'], ['shop_id', 'Shop', 'dm:shop'], ['tien_ma', 'Tiền tệ', 'ds:ds_tien'], ['phapnhan_dungten_id', 'Pháp nhân đứng tên', 'dm:congty']],
  nhacungcap: [['ten', 'Tên', 'chu'], ['dieukhoan_tra', 'Điều khoản trả', 'chu'], ['songay_no', 'Số ngày nợ', 'so'], ['tien_ma', 'Tiền tệ', 'ds:ds_tien']],
  nhanvien: [['ten', 'Tên', 'chu'], ['phongban', 'Phòng ban', 'chu'], ['tinhtrang', 'Tình trạng', 'gt:tinhtrang'], ['ngay_nghiviec', 'Ngày nghỉ việc', 'ngay']],
  khoanchi: [['ten', 'Tên', 'chu'], ['nhom', 'Nhóm', 'ds:ds_nhom_khoanchi']],
  khuvuc: [['ten', 'Tên', 'chu'], ['thitruong', 'Thị trường', 'ds:ds_thitruong'], ['tinh_bang', 'Tỉnh / bang', 'chu'], ['nhom_vung', 'Nhóm vùng', 'chu']],
  barcode: [['sku_id', 'SKU', 'dm:sku'], ['barcode', 'Barcode', 'chu']],
  combo: [['combo_id', 'Combo', 'dm:sku:combo'], ['sku_id', 'Thành phần', 'dm:sku:le'], ['so_chiec', 'Số chiếc', 'so']],
  mangoai: [['nguon', 'Nguồn', 'ds:ds_nguon_mangoai'], ['shop_id', 'Shop', 'dm:shop'], ['ma_ngoai', 'Mã ngoài', 'chu']],
  giavon_tam: [['sku_id', 'SKU', 'dm:sku'], ['gia_chiec', 'Giá / chiếc', 'so'], ['tien_ma', 'Tiền tệ', 'ds:ds_tien']]};
// Cột thứ 03 của bảng danh mục (bản vẽ: SKU có cột Loại; danh mục khác dùng cột phân loại chính nếu có).
const BMC_COT3 = {sku: 'loai', kenh: 'loai', taikhoan: 'loai', khoanchi: 'nhom', lydo_shopchet: 'nhom', nhanvien: 'tinhtrang'};
// Cột "sửa lỗi gõ" của từng danh mục – khớp `DM[...][2]` máy chủ; cột khác đổi theo "Thay đổi từ ngày".
const BMC_LOIGO = {congty: ['ten'], kenh: ['ten'], shop: ['ten', 'ma_trensan'], lydo_shopchet: ['ten'], kho: ['ten', 'ma_kho_pancake'], sku: ['ten', 'nganhhang'],
  taikhoan: ['ten', 'sotk_4socuoi'], nhacungcap: ['ten'], khoanchi: ['ten'], khuvuc: ['ten'], nhanvien: ['ten', 'tinhtrang', 'ngay_nghiviec']};
const BMC = {dm: 'sku', loc: 'tat', locGhep: 'chuaghep', tim: '', th: null, ds: [], hien: 100, duoc: false, chon: {}, mo: null, dang: false, moNhom: -1, nhomDm: null};
const bmcNb = s => String(s).replace(/ /g, ' ');   // cụm mã + số liền (V2 gửi CTO (2))
const bmcTen = k => (BMC_DM[k] || [k])[0];
const bmcIco = (k, m, c) => icoMau(ICON[(BMC_DM[k] || [])[1]] || ICON['circle-help'] || '', m || 'var(--phu)', c || 16);
// 0.12.7 T127-00 (QĐ881, QĐ882, QĐ883 bản vẽ 561): tiêu đề nhóm cột trái là nút mở / thu như nhóm thanh trái – mũi tên QĐ331,
// mở 01 nhóm thì nhóm khác thu (L1 A), nhóm chứa danh mục đang chọn tự mở; dùng chung cột trái máy tính và hộp Danh mục điện thoại
const bmcNhomCua = k => BMC_NHOM.findIndex(([, ks]) => ks.includes(k));
function bmcDsNhom() {
  if (BMC.nhomDm !== BMC.dm) { BMC.nhomDm = BMC.dm; BMC.moNhom = bmcNhomCua(BMC.dm); }   // vào màn, đổi danh mục: mở nhóm chứa danh mục
  const so = (BMC.th && BMC.th.so) || {}, dm = BMC.dm;
  return BMC_NHOM.map(([n, ks], i) => { const mo = BMC.moNhom === i;
    return `<button type="button" class="bmv-nh" data-bmc-nhom="${i}" aria-expanded="${mo}"><span>${esc(n)}</span>${muiTen(mo)}</button>` + (mo ? ks.map(k =>
      `<button class="bmv-dm${k === dm ? ' on' : ''}" data-bmc-dm="${k}"${k === dm ? ' aria-current="true"' : ''}>${bmcIco(k, k === dm ? 'var(--xanh-chu)' : 'var(--phu)')}<span>${esc(bmcTen(k))}</span><em>${esc(hai(so[k] || 0))}</em></button>`).join('') : ''); }).join(''); }
function bmcBatNhom(i, nut) {   // bấm lại nhóm đang mở thì thu; Tab / Enter: vẽ lại xong con trỏ phím ở lại tiêu đề vừa bấm
  const g = nut && document.activeElement === nut ? nut.closest('[data-bmc-dsnhom]') : null;
  BMC.moNhom = BMC.moNhom === i ? -1 : i;
  $$('[data-bmc-dsnhom]').forEach(x => { x.innerHTML = bmcDsNhom(); });
  const b = g && g.querySelector('[data-bmc-nhom="' + i + '"]'); if (b) b.focus();
  bmcCao(); }
const bmcI = (n, m, c) => icoMau(ICON[n] || ICON['circle-help'] || '', m || 'var(--phu)', c || 16);
const bmcNgay = s => { const m = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(String(s || '')); return m ? m[3] + '/' + m[2] + '/' + m[1] + (m[4] ? ' ' + m[4] + ':' + m[5] : '') : ''; };
const bmcHomNay = () => homNay();   // ngày theo múi giờ đang chọn (hàm chung, không tự cộng giờ)
const bmcNgaySau = s => { const d = new Date(Date.parse(s + 'T00:00:00Z') + 864e5); return d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0') + '-' + String(d.getUTCDate()).padStart(2, '0'); };   // ngày lịch kế tiếp của chuỗi ngày 'YYYY-MM-DD' (cộng trên UTC, không cắt giờ, không lệch múi)
const bmcGvMin = sku => { const d = (BMC.ds || []).filter(x => x.sku_id === sku && x.hieuluc_den == null).map(x => x.hieuluc_tu || '').sort().pop(); return d ? bmcNgaySau(d) : ''; };   // giá vốn tạm: ngày > giá đang dùng của SKU (BOGHEP-A)
const bmcChu = (t, o) => String(t).replace(/\{(\w+)\}/g, (_, k) => o && o[k] != null ? o[k] : '');
const bmcSo = n => Number(n || 0).toLocaleString('vi-VN');
// Giữ cụm không tách dòng (Quychuan dòng 121; danh sách cụm bản vẽ V2 + "điều kiện" – CDO SOAT-T126-02 (1)); áp 01 lần cho CHU_BMC, BMC_GT, BMC_DM.
const BMC_CUM = ['chưa ghép', 'nạp tệp', 'có thêm', 'Bộ mã', 'mã chung', 'Đang dùng', 'Ngừng dùng', 'Dùng lại', 'Bỏ ghép', 'Hoàn tác', 'Lịch sử', 'Sửa lỗi', 'lỗi gõ', 'Thay đổi', 'từ ngày', 'bản mới', 'bản cũ', 'kỳ trước', 'máy cấp', 'mã ngoài', 'cùng nguồn', 'cùng shop', 'số liệu', 'ô chọn', 'nạp mới', 'số cũ', 'tên mã', 'bất cứ', 'thành phần', 'Chủ tài khoản', 'chữ mới', 'Khu vực', 'còn trống', 'điều kiện', 'đã nạp'].sort((a, b) => b.length - a.length);
const bmcGiuCum = s => BMC_CUM.reduce((t, c) => t.split(c).join(c.replace(/ /g, '\u00a0')), String(s));
(function giu(o) { for (const k in o) { if (typeof o[k] === 'string') o[k] = bmcGiuCum(o[k]); else if (o[k] && typeof o[k] === 'object') giu(o[k]); } })(CHU_BMC);
for (const b of Object.values(BMC_GT)) for (const k in b) b[k] = bmcGiuCum(b[k]);
for (const k in BMC_DM) BMC_DM[k][0] = bmcGiuCum(BMC_DM[k][0]);
// Định mức bao bì: "01 túi / đơn" (bản vẽ V2; A07 chiếc mỗi đơn – CDO SOAT-T126-02 (4)).
const bmcDmHien = (n, dv) => hai(n) + (dv ? ' ' + dv : '') + ' / đơn';
const bmcGtO = (o, v, dv) => o[0] === 'dinhmuc_baobi' && v != null && v !== '' ? bmcDmHien(v, dv) : bmcGt(o[2], v);
function bmcGt(kieu, v) {
  if (v == null || v === '') return '';
  if (kieu.startsWith('gt:')) return (BMC_GT[kieu.slice(3)] || {})[v] || v;
  if (kieu.startsWith('ds:')) return (BMC_GT[kieu.slice(3)] || {})[v] || v;
  return v; }
function bmcLoiChu(e) {
  const ct = e && e.ct, k = ct && ct.loi, c = CHU_BMC.loi[k];
  if (k === 'sai_truong') { const o = ((BMC_O[BMC.dm] || []).find(x => x[0] === ct.truong) || [0, ct.truong || ''])[1]; return bmcChu(c, {o}); }
  return c || (e && e.message) || 'Có lỗi'; }
async function napBmc(giu) {
  if (BMC.dang) return; BMC.dang = true;
  try {
    const [th, ds] = await Promise.all([api('/bomachung'), api('/bomachung/' + BMC.dm)]);
    BMC.th = th; BMC.duoc = !!th.duoc_sua; BMC.ds = ds.ds || []; if (!giu) BMC.hien = 100;
  } catch (e) { BMC.dang = false; if (e.status === 403) { anMucBmc(); return; } bao(bmcLoiChu(e), 'loi'); return; }
  BMC.dang = false; veBmc(); }
// Không có quyền xem màn 06 (403 – CPO quyết theo QĐ144, cách màn 27 QĐ637): ẩn mục thanh trái + ô lưới điện thoại, về Bảng điều hành; không báo lỗi
function anMucBmc() { $$('[data-trang="06"]').forEach(x => { x.hidden = true; }); if (S.trang === '06') { S.trang = '03'; ve(); } }
function bmcLoc() {
  const t = BMC.tim.trim().toLocaleLowerCase('vi'), hn = bmcHomNay();
  let ds = BMC.ds;
  if (BMC.dm === 'mangoai') {
    if (BMC.locGhep === 'chuaghep') {   // QĐ873 (2): cặp (nguồn, shop, mã ngoài) không còn dòng hiệu lực có đối tượng – mỗi cặp 01 dòng mới nhất
      const co = new Set(ds.filter(d => d.doituong_id && d.hieuluc_tu <= hn && (!d.hieuluc_den || d.hieuluc_den > hn)).map(d => [d.nguon, d.shop_id, d.ma_ngoai].join('\u0001')));
      const da = new Set(); ds = ds.filter(d => { const k = [d.nguon, d.shop_id, d.ma_ngoai].join('\u0001'); if (co.has(k) || da.has(k)) return false; da.add(k); return true; }); }
  } else if (!BMC_GHEP.includes(BMC.dm) && BMC.dm !== 'giavon_tam' && BMC.loc !== 'tat') ds = ds.filter(d => d.trangthai === BMC.loc);
  if (t) ds = ds.filter(d => ['ma', 'ten', 'barcode', 'ma_ngoai', 'sku_ma', 'sku_ten', 'doituong_ma', 'doituong_ten', 'combo_ma', 'combo_ten'].some(k => String(d[k] || '').toLocaleLowerCase('vi').includes(t)));
  return ds; }
const bmcDangHl = d => { const hn = bmcHomNay(); return d.hieuluc_tu <= hn && (!d.hieuluc_den || d.hieuluc_den > hn); };
function bmcDongGhep(d) {   // [ô 1 (2 dòng), ô 2, ô 3, hiệu lực, nút]
  const dt = (ma, ten) => ma ? esc(bmcNb((ma || '') + ' ' + (ten || ''))) : '';
  const hl = bmcNgay(d.hieuluc_tu) + (d.hieuluc_den ? ' ' + CHU_BMC.cDen + ' ' + bmcNgay(d.hieuluc_den) : '');
  const nutBo = BMC.duoc && bmcDangHl(d) && (BMC.dm !== 'mangoai' || d.doituong_id) && !(d.hieuluc_den);
  const khoa = [d.nguon, d.shop_id, d.ma_ngoai].join('\u0001'), moi = BMC.dm === 'mangoai' && (BMC.ds.find(x => [x.nguon, x.shop_id, x.ma_ngoai].join('\u0001') === khoa) || {}).id === d.id;
  const nutGhep = BMC.duoc && moi && !BMC.ds.some(x => x.doituong_id && bmcDangHl(x) && [x.nguon, x.shop_id, x.ma_ngoai].join('\u0001') === khoa);   // chỉ dòng mới nhất của cặp chưa ghép
  const nut = nutBo ? `<button class="btn btn-phu nho" data-bmc-boghep="${esc(d.id)}">${CHU_BMC.boGhep}</button>`
    : nutGhep ? `<button class="btn btn-phu nho" data-bmc-ghep="${esc(d.id)}">${bmcI('link-2', 'var(--chu)')}${CHU_BMC.ghep}</button>` : '';
  if (BMC.dm === 'mangoai') {
    const ghep = d.doituong_id && (bmcDangHl(d) || !moi) ? dt(d.doituong_ma, d.doituong_ten) : `<span style="color:var(--xem);font-weight:600">${CHU_BMC.chuaGhep}</span>`;
    return [esc(bmcGt('ds:ds_nguon_mangoai', d.nguon)) + ' · ' + esc(d.shop_ten || ''), esc(d.ma_ngoai), ghep, hl, nut]; }
  if (BMC.dm === 'barcode') return [esc(d.barcode), dt(d.sku_ma, d.sku_ten), esc(BMC_GT.nguon_bc[d.nguon] || ''), hl, nut];
  return [dt(d.combo_ma, d.combo_ten), dt(d.sku_ma, d.sku_ten), esc(hai(d.so_chiec)), hl, nut]; }
function bmcTacDm(d) {
  if (!BMC.duoc) return `<span class="bmv-tac">${bmcNutIco('history', CHU_BMC.ls, 'data-bmc-ls="' + esc(d.id) + '"')}</span>`;
  return `<span class="bmv-tac">${bmcNutIco('pencil', CHU_BMC.sua, 'data-bmc-sua="' + esc(d.id) + '"')}${bmcNutIco('history', CHU_BMC.ls, 'data-bmc-ls="' + esc(d.id) + '"')}`
    + (d.trangthai === 'ngung' ? bmcNutIco('rotate-ccw', CHU_BMC.dungLai, 'data-bmc-dunglai="' + esc(d.id) + '"', 'var(--xanh-chu)') : bmcNutIco('trash-2', CHU_BMC.xoa, 'data-bmc-xoa="' + esc(d.id) + '"')) + '</span>'; }
const bmcNutIco = (ic, t, a, m) => `<button class="nut-ico" aria-label="${t}" title="${t}" ${a}>${bmcI(ic, m)}</button>`;
function bmcTt(d) {
  const [t, m, ic] = d.trangthai === 'ngung' ? [CHU_BMC.ngung, 'var(--phu)', 'ban'] : BMC.dm === 'sku' && d.loai === 'combo' && (BMC.th.combo_thieu || []).some(x => x.ma === d.ma)
    ? [CHU_BMC.thieuTp, 'var(--xem)', 'circle-alert'] : [CHU_BMC.dangDung, 'var(--xanh-chu)', 'circle-check'];
  return `<span class="bmv-tt" style="color:${m}">${bmcI(ic, m, 14)}${t}</span>`; }
function bmcCot3(d) {
  const c = BMC_COT3[BMC.dm]; if (!c) return null;
  const o = BMC_O[BMC.dm].find(x => x[0] === c), v = d[c];
  if (BMC.dm === 'sku' && !v) return `<span style="color:var(--xem);font-weight:600">${CHU_BMC.chuaKhaiLoai}</span>`;
  let h = esc(bmcGt(o[2], v));
  if (BMC.dm === 'sku' && v === 'baobi' && d.dinhmuc_baobi != null) h += '<span>' + CHU_BMC.cDm + ' ' + esc(bmcDmHien(d.dinhmuc_baobi, d.donvi)) + '</span>';
  return h; }
function veBmc() {
  const g = $('#bmc'); if (!g || !BMC.th) return;
  const p = $('#p06'), mb = S.xem === 'mb'; p.classList.remove('hep');
  const pw = Math.round(p.getBoundingClientRect().width), hep = !mb && pw > 0 && pw < 900, the1 = mb || hep; p.classList.toggle('hep', hep);
  const so = BMC.th.so || {}, dm = BMC.dm, nutThem = $('[data-bmc-them]');
  if (nutThem) nutThem.hidden = !BMC.duoc;
  const ct = BMC.th.combo_thieu || [];
  const o3 = `<div class="bmv-o3wrap"><div class="bmv-o3">
    <div class="the bmv-o"><div class="bmv-oc">${bmcI('package', 'var(--xanh-chu)')}<span>${CHU_BMC.o1}</span></div><div class="bmv-os">${esc(bmcSo(BMC.th.sku_dung))} / ${esc(bmcSo(BMC.th.sku_tong))}</div></div>
    <div class="the bmv-o"><div class="bmv-oc">${bmcI('link-2', 'var(--xem)')}<span>${CHU_BMC.o2}</span></div><div class="bmv-os">${esc(hai(BMC.th.chua_ghep || 0))}</div>${the1 ? '' : `<button class="btn-chu" style="margin:-4px 0 -8px -8px;height:28px" data-bmc-moghep>${CHU_BMC.moGhep}</button>`}</div>
    <div class="the bmv-o"><div class="bmv-oc">${bmcI('boxes', 'var(--xem)')}<span>${CHU_BMC.o3}</span></div><div class="bmv-os">${esc(hai(ct.length))}</div>${the1 || !ct.length ? '' : `<div class="bmv-op">${esc(bmcNb(ct[0].ma + ' ' + (ct[0].ten || '')))}</div>`}</div></div></div>`;
  const chonDm = `<button class="o-nhap bmv-chondm" data-bmc-chondm>${bmcIco(dm, 'var(--xanh-chu)')}<span class="f1" style="text-align:left">${esc(bmcTen(dm))} · ${esc(hai(so[dm] || 0))}</span>${bmcI('chevron-down', 'var(--phu)')}</button>`;
  const ghep = BMC_GHEP.includes(dm), ds = bmcLoc(), coDs = BMC.ds.length > 0, phan = ds.slice(0, BMC.hien), con = ds.length > phan.length;
  const loc = dm === 'mangoai' ? `<div class="bmv-loc"><button class="chip${BMC.locGhep === 'chuaghep' ? ' on' : ''}" data-bmc-locghep="chuaghep">${CHU_BMC.chuaGhep}</button><button class="chip${BMC.locGhep === 'tat' ? ' on' : ''}" data-bmc-locghep="tat">${CHU_BMC.tatCa}</button></div>`
    : ghep || dm === 'giavon_tam' ? '' : `<div class="bmv-loc">${[['dung', CHU_BMC.dangDung], ['ngung', CHU_BMC.ngung], ['tat', CHU_BMC.tatCa]].map(([v, t]) => `<button class="chip${BMC.loc === v ? ' on' : ''}" data-bmc-loc="${v}">${t}</button>`).join('')}</div>`;
  const cc = `<div class="bmv-cc"><label class="o-nhap bmv-tim">${bmcI('search', 'var(--phu)')}<input data-bmc-tim placeholder="${CHU_BMC.tim}" aria-label="${CHU_BMC.tim}" value="${esc(BMC.tim)}" style="border:0;outline:0;background:none;flex:1;min-width:0;font:inherit;color:var(--chu)"></label>${loc}${dm === 'sku' && BMC.duoc ? `<button class="btn btn-phu" data-bmc-sinhbc>${bmcI('barcode', 'var(--chu)')}${CHU_BMC.barcode}</button>` : ''}</div>`;
  let bang, the;
  const tai = con ? (the1 ? `<div class="bmv-th" style="align-items:center;color:var(--phu);font-size:13px;border-bottom:0">${CHU_BMC.dangTai}</div>` : `<tr><td colspan="7" class="tai">${CHU_BMC.dangTai}</td></tr>`) : '';
  if (ghep) {
    const dau = dm === 'mangoai' ? [CHU_BMC.cNguon, CHU_BMC.cMaNgoai, CHU_BMC.cGhepVoi] : dm === 'barcode' ? ['Barcode', CHU_BMC.cSku, CHU_BMC.cNguon] : [CHU_BMC.cCombo, CHU_BMC.cThanhPhan, CHU_BMC.cSoChiec];
    const r = phan.map(bmcDongGhep);
    bang = `<table class="bmv-bg"><thead><tr>${dau.map(x => `<th>${x}</th>`).join('')}<th>${CHU_BMC.cHl}</th><th></th></tr></thead><tbody>${r.map(c => `<tr><td>${c[0]}</td><td class="ma">${c[1]}</td><td${dm === 'combo' ? ' class="so"' : ''}>${c[2]}</td><td>${c[3]}</td><td class="tac">${c[4]}</td></tr>`).join('')}${tai}</tbody></table>`;
    the = r.map(c => `<div class="bmv-th"><div class="d1"><b>${c[1]}</b></div><div class="d2">${c[2]}</div><div class="d3">${c[0]} · ${CHU_BMC.cHl} ${c[3]}</div>${c[4] ? `<div class="d4">${c[4].replace(/btn btn-phu nho/, 'btn-chu')}</div>` : ''}</div>`).join('') + tai;
  } else if (dm === 'giavon_tam') {
    bang = `<table class="bmv-bg"><thead><tr><th>${CHU_BMC.cSku}</th><th class="so">${CHU_BMC.cGia}</th><th>${CHU_BMC.cTien}</th><th>${CHU_BMC.cHl}</th></tr></thead><tbody>${phan.map(d => `<tr><td class="ten">${esc(bmcNb((d.sku_ma || '') + ' ' + (d.sku_ten || '')))}</td><td class="so">${esc(bmcSo(d.gia_chiec))}</td><td>${esc(d.tien_ma || '')}</td><td>${bmcNgay(d.hieuluc_tu)}${d.hieuluc_den ? ' ' + CHU_BMC.cDen + ' ' + bmcNgay(d.hieuluc_den) : ''}</td></tr>`).join('')}${tai}</tbody></table>`;
    the = phan.map(d => `<div class="bmv-th"><div class="d1"><b>${esc(d.sku_ma || '')}</b><span class="t12 phu">${esc(d.tien_ma || '')}</span></div><div class="d2">${esc(d.sku_ten || '')} · ${esc(bmcSo(d.gia_chiec))}</div><div class="d3">${CHU_BMC.cHl} ${bmcNgay(d.hieuluc_tu)}</div></div>`).join('') + tai;
  } else {
    const c3 = BMC_COT3[dm], n3 = c3 ? BMC_O[dm].find(x => x[0] === c3)[1] : '';
    bang = `<table class="bmv-bg"><thead><tr><th>${CHU_BMC.cMa}</th><th>${CHU_BMC.cTen}</th>${c3 ? `<th>${esc(n3)}</th>` : ''}<th>${CHU_BMC.cHl}</th><th class="so">${CHU_BMC.cBan}</th><th>${CHU_BMC.cTt}</th><th></th></tr></thead><tbody>${phan.map(d => {
      const v3 = bmcCot3(d); return `<tr><td class="ma">${esc(d.ma)}</td><td class="ten" title="${esc(d.ten || '')}">${esc(d.ten || '')}</td>${c3 ? `<td${/<span>/.test(v3) ? ' class="hai"' : ''}>${v3}</td>` : ''}<td>${bmcNgay(d.hieuluc_tu)}</td><td class="so">${esc(hai(d.phienban || 1))}</td><td>${bmcTt(d)}</td><td class="tac">${bmcTacDm(d)}</td></tr>`; }).join('')}${tai}</tbody></table>`;
    the = phan.map(d => { const v3 = bmcCot3(d);
      const nut = (ic, t, a) => `<button class="btn-chu" ${a}>${bmcI(ic, 'var(--xanh-chu)')}${t}</button>`;
      return `<div class="bmv-th"><div class="d1"><b>${esc(d.ma)}</b>${v3 ? `<span class="t12 phu">${v3.replace(/<span>.*$/, '')}</span>` : ''}${bmcTt(d)}</div><div class="d2">${esc(d.ten || '')}</div><div class="d3">${CHU_BMC.cHl} ${bmcNgay(d.hieuluc_tu)} · ${CHU_BMC.cBan} ${esc(hai(d.phienban || 1))}</div><div class="d4">`
        + (BMC.duoc ? nut('pencil', CHU_BMC.sua, `data-bmc-sua="${esc(d.id)}"`) : '') + nut('history', CHU_BMC.ls, `data-bmc-ls="${esc(d.id)}"`)
        + (BMC.duoc ? (d.trangthai === 'ngung' ? nut('rotate-ccw', CHU_BMC.dungLai, `data-bmc-dunglai="${esc(d.id)}"`) : nut('trash-2', CHU_BMC.xoa, `data-bmc-xoa="${esc(d.id)}"`)) : '') + '</div></div>'; }).join('') + tai;
  }
  const ten = bmcTen(dm), tenThuong = ten.charAt(0).toLocaleLowerCase('vi') + ten.slice(1);
  const rong = `<div class="bmv-rong"><div class="bmv-vong">${bmcIco(dm, 'var(--xanh-chu)', 28)}</div><div class="t20 b7">${esc(bmcChu(CHU_BMC.rongTieu, {dm: ten}))}</div><div class="phu">${esc(bmcChu(CHU_BMC.rongPhu, {dm: dm === 'sku' ? ten : tenThuong}))}</div>${BMC.duoc ? `<button class="btn btn-chinh" data-bmc-them>${bmcI('plus', 'var(--chu-tren-nut)')}${CHU_BMC.them}</button>` : ''}</div>`;
  const ghi = the1 || dm === 'giavon_tam' ? '' : `<div class="bmv-ghi">${ghep ? CHU_BMC.ghiGhep : CHU_BMC.ghi}</div>`;
  const danh = !coDs ? `<div class="the bmv-ds">${rong}</div>` : `<div class="the bmv-ds">${cc}<div class="bmv-cuon" data-bmc-cuon>${the1 ? the : bang}</div>${ghi}</div>`;
  const cuonCu = $('[data-bmc-cuon]', g), giuCuon = cuonCu ? cuonCu.scrollTop : 0, coTim = document.activeElement && document.activeElement.matches && document.activeElement.matches('[data-bmc-tim]');
  g.innerHTML = `<div class="the bmv-trai" data-bmc-dsnhom>${bmcDsNhom()}</div><div class="bmv-phai">${the1 ? chonDm : ''}${!coDs && dm !== 'sku' ? '' : o3}${danh}</div>`;
  const cuon = $('[data-bmc-cuon]', g); if (cuon) cuon.scrollTop = giuCuon;
  if (coTim) { const i = $('[data-bmc-tim]', g); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
  bmcCao(); }
// Cả trang không cuộn, danh sách cuộn riêng (QĐ685, Quychuan 140): chiều cao màn = đáy vùng chứa thật trừ đệm dưới (bản vẽ V3).
function bmcCao() {
  const p = $('#p06'); if (!p || p.hidden) return;
  if (S.xem === 'mb') { p.style.height = ''; return; }
  p.style.height = ''; const top = p.getBoundingClientRect().top;
  let vc = p.parentElement; while (vc && vc !== document.body) { const o = getComputedStyle(vc).overflowY; if (o === 'auto' || o === 'scroll') break; vc = vc.parentElement; }
  const r = vc && vc !== document.body ? vc.getBoundingClientRect() : null;
  const day = r ? r['top'] + vc.clientTop + vc.clientHeight - parseFloat(getComputedStyle(vc).paddingBottom) : innerHeight;
  p.style.height = Math.max(day - top, 24 + 110 + 16 + 360 + (p.classList.contains('hep') ? 60 : 0)) + 'px';
  $$('#p06 .bmv-cuon, #p06 .bmv-trai').forEach(c => { const f = () => c.classList.toggle('mep-d', c.scrollTop + c.clientHeight < c.scrollHeight - 1); f(); if (!c.dataset.bmcMep) { c.dataset.bmcMep = '1'; c.addEventListener('scroll', f); } }); }
// ---- hộp
function bmcHop(cls, ic, tieu, than, chan) {
  BMC.khoa = Date.now();   // khóa chống gửi trùng: 01 lần mở hộp = 01 khóa (máy chủ giữ 10 phút)
  let l = $('#bmc-lop');
  if (!l) { const cha = ($('#h-xacnhan') || {}).parentElement || document.body; cha.insertAdjacentHTML('beforeend', '<div class="lop" id="bmc-lop" hidden></div>'); l = $('#bmc-lop'); }
  l.innerHTML = `<div class="hop bmv-hop ${cls}" role="dialog" aria-modal="true" aria-labelledby="bmc-hop-tieu"><div class="hop-dau">${ic}<b class="f1 t16" id="bmc-hop-tieu">${tieu}</b><button class="nut-ico" aria-label="Đóng" data-dong>${bmcI('x', 'var(--phu)')}</button></div><div class="hop-than">${than}</div>${chan ? `<div class="hop-chan">${chan}</div>` : ''}</div>`;
  mo('bmc-lop'); const o = $('#bmc-lop .hop-than input, #bmc-lop .hop-than select'); if (o) o.focus(); }
const bmcChan = (t, a) => `<button class="btn btn-phu" data-dong>${CHU_BMC.huy}</button><button class="btn btn-chinh" ${a}>${t}</button>`;
async function bmcDsChon(kieu) {   // dm:<tên>[:<lọc>] → [[id, "mã tên", mã]]; chỉ dòng đang dùng (ngừng dùng ẩn khỏi ô chọn – chữ hộp xóa)
  const [, ten, loc] = kieu.split(':'); BMC.chon[ten] = BMC.chon[ten] || (await api('/bomachung/' + ten + '?trangthai=dung')).ds || [];
  return BMC.chon[ten].filter(d => !loc || (loc === 'le' ? d.loai !== 'combo' : d.loai === loc)).map(d => [d.id, (d.ma || '') + ' ' + (d.ten || ''), d.ma]); }
function bmcGvNgay() { const o = $('#bmc-lop [data-o="hieuluc_tu"]'), s = $('#bmc-lop [data-o="sku_id"]'); if (!o || !s) return; const min = bmcGvMin(s.value), hn = bmcHomNay(); if (min) { o.min = min; if (!o.value || o.value < min) o.value = min > hn ? min : hn; } else o.removeAttribute('min'); }
async function bmcO(o, gt) {
  const [c, nhan, kieu] = o, v = gt == null ? '' : gt;
  let h;
  if (kieu === 'chu' || kieu === 'so' || kieu === 'ngay') h = `<input class="o-nhap" data-o="${c}" ${kieu === 'so' ? 'inputmode="numeric"' : ''} type="${kieu === 'ngay' ? 'date' : 'text'}" value="${esc(v)}">`;
  else {
    let ds;
    if (kieu.startsWith('dm:')) ds = await bmcDsChon(kieu);
    else if (kieu.startsWith('ds:')) ds = ((BMC.th.ds || {})[kieu.slice(3)] || []).map(x => [x, bmcGt(kieu, x)]);
    else ds = Object.entries(BMC_GT[kieu.slice(3)] || {});
    if (kieu.startsWith('ds:') && !ds.length) return '';   // danh sách mở rộng trống: không có giá trị hợp lệ để chọn
    h = `<select class="o-nhap" data-o="${c}"><option value=""></option>${ds.map(([k, t]) => `<option value="${esc(k)}"${String(k) === String(v) ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>`; }
  return `<label data-nhan="${c}">${esc(nhan)}${h}</label>`; }
function bmcDoc(o) {   // đọc ô nhập → giá trị gửi máy chủ
  const e = $('#bmc-lop [data-o="' + o[0] + '"]'); if (!e) return undefined;
  const v = e.value.trim(); if (v === '') return null;
  return o[2] === 'so' ? (/^\d+$/.test(v.replace(/\./g, '')) ? Number(v.replace(/\./g, '')) : v) : v; }
async function bmcMoThem(tuSinh) {
  const dm = BMC.dm, os = BMC_O[dm] || [];
  if (!os.length) return;
  const ds = BMC_GHEP.includes(dm) || dm === 'giavon_tam', hn = bmcHomNay();
  let than = BMC_DM[dm] && !ds ? `<div class="bmv-cap">${bmcI('info', 'var(--phu)')}<span>${CHU_BMC.maCap}</span></div>` : '';
  const oHtml = [];
  for (const o of os) { if (dm === 'barcode' && o[0] === 'barcode' && tuSinh) { oHtml.push(`<label>Barcode<span class="o-nhap" style="color:var(--phu);font-weight:400">${CHU_BMC.barcodeTu}</span></label>`); continue; }
    if (dm === 'sku' && o[0] === 'dinhmuc_baobi') continue; oHtml.push(await bmcO(o)); }
  if (dm === 'sku') oHtml.push(await bmcO(['dinhmuc_baobi', CHU_BMC.cDm, 'so']), `<label>Barcode<span class="o-nhap" style="color:var(--phu);font-weight:400">${CHU_BMC.barcodeTu}</span></label>`);
  oHtml.push(`<label>${CHU_BMC.cHl}<input class="o-nhap" type="date" data-o="hieuluc_tu" value="${hn}"></label>`);
  than += bmcLuoi(oHtml.filter(Boolean));
  bmcHop('toan', bmcIco(dm, 'var(--xanh-chu)', 18), esc(bmcChu(CHU_BMC.themTieu, {dm: bmcTen(dm)})), than, bmcChan(CHU_BMC.luu, 'data-bmc-luuthem' + (tuSinh ? ' data-tusinh' : '')));
  if (dm === 'giavon_tam') { const s = $('#bmc-lop [data-o="sku_id"]'); if (s) s.addEventListener('change', bmcGvNgay); }
  bmcDinhMuc(); }
function bmcLuoi(ds) { let h = ''; for (let i = 0; i < ds.length; i++) { if (i === 0 || /data-nhan="ten"/.test(ds[i])) { h += ds[i]; continue; } h += `<div class="bmv-2">${ds[i]}${ds[i + 1] || ''}</div>`; i++; } return h; }
function bmcDinhMuc() {   // định mức chỉ cho hàng bao bì (bản vẽ V2: dòng phụ Định mức ở ô Loại)
  const l = $('#bmc-lop [data-o="loai"]'), d = $('#bmc-lop [data-nhan="dinhmuc_baobi"]'); if (!l || !d || BMC.dm !== 'sku') return;
  const f = () => { d.hidden = l.value !== 'baobi'; }; f(); l.onchange = f; }
async function bmcLuuThem(tuSinh) {
  const dm = BMC.dm, than = {}; for (const o of BMC_O[dm]) { const v = bmcDoc(o); if (v !== undefined && v !== null) than[o[0]] = v; }
  const hl = $('#bmc-lop [data-o="hieuluc_tu"]'); if (hl && hl.value) than.hieuluc_tu = hl.value;
  if (dm === 'barcode' && tuSinh) { than.tu_sinh = true; delete than.barcode; }
  if (dm === 'sku' && than.loai !== 'baobi') delete than.dinhmuc_baobi;
  than.khoa_gui = 'them:' + dm + ':' + BMC.khoa;
  try {
    const kq = await api('/bomachung/' + dm, than);
    if (dm === 'sku' && kq.id) await api('/bomachung/barcode', {sku_id: kq.id, tu_sinh: true, hieuluc_tu: than.hieuluc_tu, khoa_gui: 'bc:' + kq.id});   // bản vẽ V2: Barcode "Sinh khi lưu · đầu 20" (QĐ41)
  } catch (e) { bao(bmcLoiChu(e), 'loi'); return; }
  dongHop(); BMC.chon = {}; bao(CHU_BMC.daLuu, 'xong'); await napBmc(true); }
async function bmcMoSua(id) {
  const d = BMC.ds.find(x => x.id === id); if (!d) return;
  const dm = BMC.dm, oHtml = [];
  for (const o of BMC_O[dm]) { if (dm === 'sku' && o[0] === 'dinhmuc_baobi') continue; oHtml.push(await bmcO(o, d[o[0]])); }
  if (dm === 'sku') oHtml.push(await bmcO(['dinhmuc_baobi', CHU_BMC.cDm, 'so'], d.dinhmuc_baobi));
  const pb = Number(d.phienban || 1), hn = bmcHomNay(), min = d.hieuluc_tu ? bmcNgaySau(d.hieuluc_tu) : '', dien = min > hn ? min : hn;   // máy chủ: từ ngày > hiệu lực bản đang dùng (BOGHEP-A)
  const than = bmcLuoi(oHtml.filter(Boolean)) + `<div class="bmv-doi" data-bmc-doi></div><div><div class="t13 b7" style="margin-bottom:8px">${CHU_BMC.apDung}</div><div class="bmv-chon">`
    + `<div data-kieu="loigo"><i></i><span><b>${CHU_BMC.kieu1}</b><span>${CHU_BMC.kieu1p}</span></span></div>`
    + `<div data-kieu="tungay"><i></i><span style="flex:1"><b>${CHU_BMC.kieu2}</b><span>${esc(bmcChu(CHU_BMC.kieu2p, {moi: hai(pb + 1), cu: hai(pb)}))}</span><input class="o-nhap" style="margin-top:8px" type="date" data-o="tu_ngay"${min ? ` min="${min}"` : ''} value="${dien}"></span></div></div></div>`;
  BMC.mo = d; bmcHop('toan', bmcI('pencil', 'var(--xanh-chu)', 18), esc(bmcNb(bmcChu(CHU_BMC.suaTieu, {dm: bmcTen(dm), ma: d.ma}))), than, bmcChan(CHU_BMC.luu, 'data-bmc-luusua'));
  bmcDinhMuc(); const l = $('#bmc-lop'); l.oninput = l.onchange = () => { bmcDinhMuc(); bmcDoiSua(); }; bmcDoiSua(); }
function bmcThayDoi() {   // {cột: giá trị mới} các ô đã đổi so với bản đang xem
  const d = BMC.mo, dm = BMC.dm, kq = {}; if (!d) return kq;
  for (const o of BMC_O[dm]) { const v = bmcDoc(o); if (v === undefined) continue; if (String(v ?? '') !== String(d[o[0]] ?? '')) kq[o[0]] = v; }
  if (dm === 'sku' && kq.loai !== undefined && kq.loai !== 'baobi' && 'dinhmuc_baobi' in kq) delete kq.dinhmuc_baobi;
  return kq; }
function bmcDoiSua() {   // dòng so cũ → mới (phiếu 25 mục 9.2 A) + kiểu sửa theo cột đã đổi: mỗi cột 01 kiểu (máy chủ DM[...][2], [3])
  const d = BMC.mo, dm = BMC.dm, doi = bmcThayDoi(), lg = BMC_LOIGO[dm] || [];
  const k = Object.keys(doi), coLg = k.some(c => lg.includes(c)), coTn = k.some(c => !lg.includes(c));
  const e = $('#bmc-lop [data-bmc-doi]'); if (e) e.innerHTML = k.map(c => { const o = BMC_O[dm].find(x => x[0] === c) || [c, c, 'chu'];
    const dv = doi.donvi !== undefined ? doi.donvi : d.donvi;
    return `${esc(o[1])}: <s>${esc(bmcGtO(o, d[c], d.donvi) || '—')}</s> → <b>${esc(bmcGtO(o, doi[c], dv) || '—')}</b>`; }).join('<br>');
  $$('#bmc-lop .bmv-chon > div').forEach(x => { const on = x.dataset.kieu === 'loigo' ? coLg : coTn; x.classList.toggle('on', on); });   // bản vẽ V2 không làm mờ kiểu không áp dụng (CDO SOAT-T126-02 (2))
  const n = $('#bmc-lop [data-bmc-luusua]'); if (n) n.disabled = !k.length; }
async function bmcLuuSua() {
  const d = BMC.mo, dm = BMC.dm, doi = bmcThayDoi(), lg = BMC_LOIGO[dm] || []; if (!d || !Object.keys(doi).length) return;
  const a = {}, b = {}; Object.entries(doi).forEach(([c, v]) => { (lg.includes(c) ? a : b)[c] = v; });
  const canLoai = dm === 'sku' && !d.loai;   // CDA L6 (1): dòng cũ chưa khai loại – bắt chọn loại ở cả 02 kiểu
  if (canLoai && !doi.loai) { bao(bmcChu(CHU_BMC.loi.sai_truong, {o: CHU_BMC.cLoai}), 'loi'); return; }
  if (canLoai) { if (Object.keys(a).length) a.loai = doi.loai; else b.loai = doi.loai; }
  const tu = ($('#bmc-lop [data-o="tu_ngay"]') || {}).value;
  try {
    let pb = d.phienban, id = d.id;
    if (Object.keys(a).length) { const k = await api(`/bomachung/${dm}/${id}/sua`, {kieu: 'loigo', phienban: pb, thaydoi: a, khoa_gui: 'sua:' + id + ':' + BMC.khoa}); pb = k.phienban; id = k.id; }
    if (Object.keys(b).length) await api(`/bomachung/${dm}/${id}/sua`, {kieu: 'tungay', phienban: pb, tu_ngay: tu, thaydoi: b, khoa_gui: 'sua2:' + id + ':' + BMC.khoa});
  } catch (e) { bao(bmcLoiChu(e), 'loi'); return; }
  dongHop(); BMC.chon = {}; BMC.mo = null; bao(CHU_BMC.daLuu, 'xong'); await napBmc(true); }
async function bmcXoa(id) {
  const d = BMC.ds.find(x => x.id === id); if (!d) return;
  try {
    const kq = await api(`/bomachung/${BMC.dm}/${id}/xoa`, {khoa_gui: 'xoa:' + id});
    BMC.chon = {}; await napBmc(true);
    bao(bmcChu(CHU_BMC.daXoa, {dm: bmcNb(bmcTen(BMC.dm) + ' ' + d.ma), ma: '', ten: d.ten || ''}).replace(/  +/g, ' ').replace(/ \./, '.'), 'xong');
    const e = $('#tb-msg'); if (e && kq.dieuchinh_id) { e.insertAdjacentHTML('beforeend', `<button type="button" class="bn-ht" data-bmc-hoantac="${esc(kq.dieuchinh_id)}">${CHU_BMC.hoanTac}</button>`);
      clearTimeout(bao.h); bao.h = setTimeout(() => { e.hidden = true; }, 8000); }   // thông số CTO: 08 giây để kịp bấm Hoàn tác
  } catch (e) {
    if (e.ct && e.ct.loi === 'da_dung') {   // phiếu 25 mục 9.1 A: đã dùng → hộp "Không xóa được" + nút Ngừng dùng
      bmcHop('', bmcI('circle-alert', 'var(--xem)', 18), esc(bmcNb(bmcChu(CHU_BMC.xoaTieu, {dm: bmcTen(BMC.dm), ma: d.ma}))),
        `<div class="t13">${esc(bmcChu(CHU_BMC.xoaThan, {n: e.ct.so_cho_tro < 10 ? hai(e.ct.so_cho_tro) : bmcSo(e.ct.so_cho_tro)}))}</div>`, bmcChan(CHU_BMC.ngung, `data-bmc-ngung="${esc(id)}"`)); return; }
    bao(bmcLoiChu(e), 'loi'); } }
async function bmcLam(duong, than) { try { await api(duong, than); } catch (e) { bao(bmcLoiChu(e), 'loi'); return false; } dongHop(); BMC.chon = {}; await napBmc(true); return true; }
async function bmcLichSu(id) {
  let kq; try { kq = await api(`/bomachung/${BMC.dm}/${id}/lichsu`); } catch (e) { bao(bmcLoiChu(e), 'loi'); return; }
  const d = BMC.ds.find(x => x.id === id) || {}, dm = BMC.dm, ten = c => ((BMC_O[dm] || []).find(x => x[0] === c) || [c, c])[1];
  const pbCua = {}; (kq.phienban || []).forEach(p => { pbCua[p.id] = p; });
  const gt = s => { try { return JSON.parse(s); } catch (e) { return s; } };
  const dong = [...(kq.ds || [])].reverse().map(r => {
    const [loai, cot] = String(r.truong || '').split(':'), cu = gt(r.giatri_cu), moi = gt(r.giatri_moi);
    let viec = CHU_BMC.viec[loai] || loai, chi = '';
    if (loai === 'tungay') { const p = pbCua[r.dong_id] || {}; viec = bmcChu(viec, {pb: hai(p.phienban || ''), ngay: bmcNgay(p.hieuluc_tu)}); }
    if ((loai === 'loigo' || loai === 'tungay') && cot) chi = cot.split(',').map(c => { const o = (BMC_O[dm] || []).find(x => x[0] === c) || [c, c, 'chu'];
      const a = cu && typeof cu === 'object' ? cu[c] : cu, b = moi && typeof moi === 'object' ? moi[c] : moi; return o[1] + ': ' + (bmcGtO(o, a, d.donvi) || '—') + ' → ' + (bmcGtO(o, b, d.donvi) || '—'); }).join(' · ');
    if (cot && loai !== 'loigo' && loai !== 'tungay') viec += ' · ' + ten(cot);
    if (loai === 'loigo' && cot) viec += ' · ' + cot.split(',').map(ten).join(', ');
    const ng = CHU_BMC.nguoi[r.nguoi_sua_loai === 'nhanvien' || r.nguoi_sua_loai === 'ai' ? r.nguoi_sua_loai : 'chu'] || '';
    return `<div><span class="gio">${bmcNgay(r.sua_luc)}</span><span><b>${esc(viec)}</b><span>${esc([chi, ng].filter(Boolean).join(' · '))}</span></span></div>`; }).join('');
  bmcHop('toan', bmcI('history', 'var(--xanh-chu)', 18), esc(bmcNb(bmcChu(CHU_BMC.lsTieu, {dm: bmcTen(dm), ma: d.ma || kq.ma || ''}))) + (d.ten ? ' · ' + esc(d.ten) : ''),
    dong ? `<div class="bmv-ls">${dong}</div>` : `<div class="t13 phu">${CHU_BMC.lsRong}</div>`, ''); }
async function bmcMoGhep(id) {   // dòng "Chưa ghép" → ghép với 01 mã trong cùng nguồn, cùng shop (hiệu lực từ hôm nay)
  const d = BMC.ds.find(x => x.id === id); if (!d) return;
  const loai = Object.entries(BMC_GT.doituong);
  const than = `<label>${CHU_BMC.ghepLoai}<select class="o-nhap" data-o="doituong_loai">${loai.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></label><label data-nhan="doituong_id">${CHU_BMC.cGhepVoi}<select class="o-nhap" data-o="doituong_id"></select></label><label>${CHU_BMC.cHl}<input class="o-nhap" type="date" data-o="hieuluc_tu" value="${bmcHomNay()}"></label>`;
  BMC.mo = d; bmcHop('', bmcI('link-2', 'var(--xanh-chu)', 18), esc(bmcNb(bmcChu(CHU_BMC.ghepTieu, {ma: d.ma_ngoai}))), than, bmcChan(CHU_BMC.ghep, 'data-bmc-luughep'));
  const l = $('#bmc-lop [data-o="doituong_loai"]'), f = async () => { const ds = await bmcDsChon('dm:' + (l.value === 'combo' ? 'sku:combo' : l.value === 'sku' ? 'sku:le' : l.value));
    $('#bmc-lop [data-o="doituong_id"]').innerHTML = ds.map(([k, t, m]) => `<option value="${esc(m || k)}">${esc(t)}</option>`).join(''); }; l.onchange = f; await f(); }   // A10 gửi mã (khóa bền QĐ142)
async function bmcLuuGhep() {
  const d = BMC.mo; if (!d) return; const v = c => ($('#bmc-lop [data-o="' + c + '"]') || {}).value;
  if (await bmcLam('/bomachung/mangoai', {nguon: d.nguon, shop_id: d.shop_id, ma_ngoai: d.ma_ngoai, doituong_loai: v('doituong_loai'), doituong_id: v('doituong_id'), hieuluc_tu: v('hieuluc_tu'), khoa_gui: 'ghep:' + d.id + ':' + v('doituong_id')})) bao(CHU_BMC.daLuu, 'xong'); }
function bmcMoBoGhep(id) {
  const d = BMC.ds.find(x => x.id === id); if (!d) return; BMC.mo = d;
  const ma = d.ma_ngoai || d.barcode || ((d.combo_ma || '') + ' · ' + (d.sku_ma || ''));
  const min = d.hieuluc_tu ? bmcNgaySau(d.hieuluc_tu) : '', hn = bmcHomNay(), dien = min > hn ? min : hn;   // máy chủ: ngày thôi ghép > ngày hiệu lực (BOGHEP-A)
  bmcHop('', bmcI('link-2', 'var(--xanh-chu)', 18), esc(bmcNb(bmcChu(CHU_BMC.boGhepTieu, {ma}))), `<div class="t13 phu">${CHU_BMC.ghiGhep}</div><label>${CHU_BMC.boGhepTu}<input class="o-nhap" type="date" data-o="den_ngay"${min ? ` min="${min}"` : ''} value="${dien}"></label>`, bmcChan(CHU_BMC.boGhep, 'data-bmc-luuboghep')); }
async function nutBmc(t, d) {
  if ('bmcDm' in d) { BMC.dm = d.bmcDm; BMC.tim = ''; BMC.loc = 'tat'; dongHop(); await napBmc(); return true; }
  if ('bmcMoghep' in d) { BMC.dm = 'mangoai'; BMC.locGhep = 'chuaghep'; BMC.tim = ''; await napBmc(); return true; }
  if ('bmcLoc' in d) { BMC.loc = d.bmcLoc; BMC.hien = 100; veBmc(); return true; }
  if ('bmcLocghep' in d) { BMC.locGhep = d.bmcLocghep; BMC.hien = 100; veBmc(); return true; }
  if ('bmcChondm' in d) { bmcHop('toan bmv-sheet', bmcI('layers', 'var(--xanh-chu)', 18), CHU_BMC.dmChon, `<div style="margin:0 -16px" data-bmc-dsnhom>${bmcDsNhom()}</div>`, ''); return true; }
  if ('bmcNhom' in d) { bmcBatNhom(+d.bmcNhom, t); return true; }
  if ('bmcThem' in d) { await bmcMoThem(false); return true; }
  if ('bmcSinhbc' in d) { BMC.dm = 'barcode'; await napBmc(); await bmcMoThem(true); return true; }
  if ('bmcLuuthem' in d) { await bmcLuuThem('tusinh' in d); return true; }
  if ('bmcSua' in d) { await bmcMoSua(d.bmcSua); return true; }
  if ('bmcLuusua' in d) { await bmcLuuSua(); return true; }
  if ('bmcLs' in d) { await bmcLichSu(d.bmcLs); return true; }
  if ('bmcXoa' in d) { await bmcXoa(d.bmcXoa); return true; }
  if ('bmcNgung' in d) { if (await bmcLam(`/bomachung/${BMC.dm}/${d.bmcNgung}/ngung`, {khoa_gui: 'ngung:' + d.bmcNgung})) bao(CHU_BMC.daLuu, 'xong'); return true; }
  if ('bmcDunglai' in d) { if (await bmcLam(`/bomachung/${BMC.dm}/${d.bmcDunglai}/dunglai`, {khoa_gui: 'dunglai:' + d.bmcDunglai})) bao(CHU_BMC.daLuu, 'xong'); return true; }
  if ('bmcHoantac' in d) { const e = $('#tb-msg'); if (e) e.hidden = true; if (await bmcLam(`/bomachung/${BMC.dm}/hoantac`, {dieuchinh_id: d.bmcHoantac, khoa_gui: 'ht:' + d.bmcHoantac})) bao(CHU_BMC.daHoanTac, 'xong'); return true; }
  if ('bmcGhep' in d) { await bmcMoGhep(d.bmcGhep); return true; }
  if ('bmcLuughep' in d) { await bmcLuuGhep(); return true; }
  if ('bmcBoghep' in d) { bmcMoBoGhep(d.bmcBoghep); return true; }
  if ('bmcLuuboghep' in d) { const den = ($('#bmc-lop [data-o="den_ngay"]') || {}).value; if (BMC.mo && await bmcLam(`/bomachung/${BMC.dm}/${BMC.mo.id}/boghep`, {den_ngay: den, khoa_gui: 'bo:' + BMC.mo.id})) bao(CHU_BMC.daLuu, 'xong'); return true; }
  return false; }
document.addEventListener('input', ev => { if (!ev.target.matches || !ev.target.matches('[data-bmc-tim]')) return; BMC.tim = ev.target.value; BMC.hien = 100; veBmc(); });
document.addEventListener('scroll', ev => { const c = ev.target; if (!c.matches || !c.matches('[data-bmc-cuon]')) return;
  if (c.scrollTop + c.clientHeight > c.scrollHeight - 80 && bmcLoc().length > BMC.hien) { BMC.hien += 100; veBmc(); } }, true);
addEventListener('resize', () => { if (S.trang === '06' && BMC.th) veBmc(); });
// </BMC>
// <TG> 0.12.6 T126-03 màn 07 Tỷ giá – bản vẽ V3 của CDO (lớp tgv-*; QĐ91 bản vẽ GĐ 1, QĐ685 danh sách cuộn riêng, Quychuan 5.10 thanh báo).
// Căn cứ: QĐ50 (tỷ giá quản trị tháng nhập tay, khóa), QĐ93 (Vietcombank, giờ đọc từ lịch), QĐ868 C (sửa giá ghi lý do), QĐ871 (giữ nút Nhập tay);
// Bảng dữ liệu màn 07: cặp tiền chính MYR/VND, biểu đồ 14 ngày theo loại giá thông số P01, ô tháng: tỷ giá quản trị, khóa chưa, số ngày có giá.
// Dòng nhắc khóa ngày 01 ẩn tới 0.13.0 (tin bot, QĐ626). Máy chủ: /api/tygia… (maychu/hethong/tygia.py).
const CHU_TG = {   // chữ bản vẽ đã duyệt (QĐ91 + V3); chữ ngoài bản vẽ anh duyệt QĐ876 (M7-01 … M7-10), QĐ877 (M7-11)
  nhapThang: 'Nhập tỷ giá tháng', nhapNgay: 'Nhập tỷ giá ngày', layLai: 'Lấy lại từ Vietcombank', tay: 'Nhập tay',
  baoB: 'Hôm nay {d} chưa có tỷ giá {cap}.', baoP: 'Lần lấy {g} từ Vietcombank chưa được. Đang dùng giá {dg}, gắn nhãn giá cũ.',
  choP: 'Giá lấy lúc {g} hằng ngày từ Vietcombank.',   // QĐ876 M7-01: chưa tới giờ lấy
  thuP: 'Lần lấy {g} từ Vietcombank chưa được, đang thử lại.',   // QĐ876 M7-02: giữa giờ lấy và giờ báo
  bd: '{cap} · {loai} · 14 ngày', bdGhi: 'Loại giá theo thông số "Loại tỷ giá dùng để quy đổi" ở mục Cài đặt.', giaCu: 'Giá cũ · giá {d}',
  thang: 'Tháng {t}', tgqt: 'Tỷ giá quản trị {cap}', tt: 'Trạng thái', chuaKhoa: 'Chưa khóa', daKhoa: 'Đã khóa', ngayCo: 'Ngày có giá', ngaySo: '{n}/{t} ngày',
  gio: 'Lấy giá {g} hằng ngày', khoaThang: 'Khóa tháng', tabNgay: 'Tỷ giá ngày', tabThang: 'Tỷ giá quản trị tháng',
  ghiThang: 'Khóa khi khóa sổ; tháng đã khóa không sửa được',
  cNgay: 'Ngày', cCap: 'Cặp tiền', cLoai: 'Loại giá', cTg: 'Tỷ giá', cNguon: 'Nguồn', cNhan: 'Nhãn', cThang: 'Tháng', cTgqt: 'Tỷ giá quản trị',
  loai: {mua_chuyenkhoan: 'Mua chuyển khoản', ban: 'Bán'},   // ban: QĐ876 M7-09
  nguon: {VCB: 'Vietcombank', nhaptay: 'Nhập tay'}, dangTai: 'Đang tải thêm…',
  khoaHoi: 'Khóa tỷ giá tháng {t}?', khoaThan: 'Tỷ giá quản trị {ds}. Khóa rồi không sửa được.', huy: 'Hủy', luu: 'Lưu', loaiGhi: 'Theo thông số ở mục Cài đặt',
  trongB: 'Chưa có tỷ giá nào.', trongP: 'Lần lấy đầu lúc {g} từ Vietcombank. Cần dùng ngay thì lấy bây giờ hoặc nhập tay.', layNgay: 'Lấy từ Vietcombank',
  bdTrong: 'Chưa có giá để vẽ biểu đồ', dangLay: 'Đang lấy…', loiP: 'Lần lấy lúc {g} từ Vietcombank chưa được. Lấy lại hoặc nhập tay.',
  loiBao: 'Không lấy được tỷ giá từ Vietcombank.', dsTrong: 'Chưa có tỷ giá ngày', dsTrongP: 'Giá lấy về hoặc nhập tay sẽ hiện ở đây.',
  // QĐ876 (ngoài bản vẽ, anh đã duyệt): hộp tháng, lý do sửa, câu báo, câu lỗi
  thTrong: 'Chưa có tỷ giá quản trị tháng', cLydo: 'Lý do sửa', lydoGhi: 'Ngày này đã có giá {g}. Sửa thì ghi lý do.',
  daLuu: 'Đã lưu.', daLay: 'Đã lấy tỷ giá ngày {d}.', cho: 'Vietcombank chỉ cho lấy 01 lần / 05 phút. Thử lại sau {n} phút.', daKhoaBao: 'Đã khóa tỷ giá tháng {t}.',
  // QĐ877 M7-11: hộp hỏi lại khi tỷ giá nhập tay lệch quá ngưỡng (CDA phiếu 25 mục 14.4 dòng 3; thông số M7-12 ở Cài đặt)
  lechTieu: 'Giá lệch {p}% so với ngày {d}', lechThan: 'Giá {cap} ngày {d}: {cu}. Giá vừa nhập: {moi}. Kiểm lại dấu chấm, dấu phẩy. Đúng giá thì ghi lý do rồi lưu.',
  cLydoLech: 'Lý do giá lệch', suaLai: 'Sửa lại', vanLuu: 'Vẫn lưu', lechTrong: 'Ghi lý do giá lệch.',
  loi: {gia_sai: 'Tỷ giá chưa đúng.', ngay_sai: 'Ngày chưa đúng: không nhập ngày tới.', thang_sai: 'Tháng chưa đúng.', cap_la: 'Cặp tiền chưa có trong danh sách.',
    sai_truong: 'Loại giá chưa đúng.', da_khoaso: 'Tỷ giá này đã dùng cho {n} dòng ở kỳ đã khóa sổ, không sửa được.', da_khoa: 'Tháng đã khóa, không sửa được.',
    thieu_lydo: 'Ghi lý do sửa.', chua_co_gia: 'Chưa có tỷ giá quản trị để khóa.', dang_lay: 'Đang lấy tỷ giá, chờ xong rồi bấm lại.',
    khong_quyen: 'Tài khoản không có quyền sửa Tỷ giá.'}};
const tgSoNgay = n => n ? hai(n) : '0';   // CDO SOAT-T126-03: chưa có giá ghi "0/13" (bản vẽ V3 "0/21"), chỉ số 1–9 mới ghi 02 chữ số
const TG_CUM = ['Giá vừa nhập: {moi}', 'Giá {cap} ngày {d}: {cu}', 'tỷ giá', 'Tỷ giá', 'giá cũ', 'Giá cũ', 'chuyển khoản', 'quản trị', 'khóa sổ', 'không sửa', 'hằng ngày', 'Cài đặt', 'quy đổi', 'Lấy lại',
  'chưa có', 'Hôm nay', 'gắn nhãn', 'sửa được', 'Khóa rồi', 'thông số', 'Loại giá', 'Đang dùng', 'Lần lấy', 'lấy bây giờ', 'nhập tay', 'biểu đồ', 'lấy về',
  'ở đây', 'dùng ngay', 'lý do', 'thử lại', 'rồi lưu', 'dấu chấm', 'dấu phẩy', 'vừa nhập', 'Giá lệch', 'giá lệch', 'ngày {d}'];   // cụm không tách dòng (bản vẽ V3; 02 cụm đầu – nhãn liền số, CPO TIEN-SOLA – và 07 cụm cuối: hộp M7-11 QĐ877; 'ngày {d}' CPO TOM-SOAT-SOLA)
const tgCum = s => TG_CUM.reduce((a, c) => a.split(c).join(c.replace(/ /g, ' ')), String(s));
(function tgCumHet(o) { for (const k in o) { if (typeof o[k] === 'string') o[k] = tgCum(o[k]); else tgCumHet(o[k]); } })(CHU_TG);
const TG_CAP = 'MYR/VND', TG_CAC_CAP = ['MYR/VND', 'USD/VND'];   // cặp tiền chính: Bảng dữ liệu màn 07 dòng "Còn vướng"
const TG = {d: null, bd: [], ds: [], con: false, tab: 'ngay', th: null, lay: '', lucLoi: '', dang: false, dangTai: false, lech: null};
const tgI = (n, m, c) => icoMau(ICON[n] || ICON['circle-help'], m, c || 16);
const tgDm = iso => { if (!iso) return ''; const [, m, d] = iso.split('-'); return d + '/' + m; };   // ngày máy chủ trả (YYYY-MM-DD, không giờ)
const tgTh = t => { if (!t) return ''; const [y, m] = t.split('-'); return m + '/' + y; };
const tgSo = g => g == null || g === '' ? '—' : soVN(Number(g));
const tgLui = (iso, n) => { const d = new Date(iso + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - n); return d.toISOString().split('T')[0]; };   // lùi n ngày trên ngày lịch (UTC, không múi)
const tgBayGio = () => gio(new Date().toISOString());
function tgLoiChu(e) { const k = e && e.ct && e.ct.loi; return CHU_TG.loi[k] ? bmcChu(CHU_TG.loi[k], {n: soVN((e.ct && e.ct.so_dong) || 0)}) : (e && e.message) || 'Có lỗi'; }   // QĐ868 C: kèm số dòng bị chặn
async function napTg() {
  if (TG.dang) return; TG.dang = true;
  try {
    const d = await api('/tygia'), hn = d.hom_nay;
    const [bd, ds] = await Promise.all([api('/tygia/ngay?tu=' + tgLui(hn, 13) + '&den=' + hn), api('/tygia/ngay?gioi=20')]);
    TG.d = d; TG.bd = bd.ds || []; TG.ds = ds.ds || []; TG.con = !!ds.con;
    if (TG.tab === 'thang') TG.th = await api('/tygia/thang');
  } catch (e) { TG.dang = false; if (e.status === 403) { anMucTg(); return; } bao(tgLoiChu(e), 'loi'); return; }
  TG.dang = false; veTg(); }
function anMucTg() { $$('[data-trang="07"]').forEach(x => { x.hidden = true; }); if (S.trang === '07') { S.trang = '03'; ve(); } }   // CPO áp QĐ144 cho màn 07: vai trò không có `xem` → ẩn mục, về Bảng điều hành
function tgDinh() { const k = $('#p07 .tgv-ds'); if (k) k.classList.toggle('dinh', S.xem === 'mb' && k.getBoundingClientRect()['top'] <= 56.5); }   // CPO chọn A (giữ bản vẽ V3): hàng thẻ chỉ dính khi khối danh sách chạm đỉnh 56
addEventListener('scroll', tgDinh, {passive: true});
function tgTinh() {   // trạng thái hôm nay của cặp chính: du | thieu (cu = dòng giá cũ) | trong (chưa có giá nào)
  const d = TG.d, hn = d.hom_nay;
  if (!TG.bd.length && !TG.ds.length) return {tt: 'trong'};
  const r = TG.bd.find(x => x.ngay === hn && x.cap === TG_CAP && x.loai === d.loai_chinh);
  if (r && !r.la_giacu) return {tt: 'du'};
  return {tt: 'thieu', cu: r && r.la_giacu ? r : null}; }
function tgVach(k) {
  $$('#tg-vach').forEach(e => e.remove());
  if (k.tt === 'du') return;
  const d = TG.d, g = d.gio_lay || '', dang = TG.lay === 'dang', loi = TG.lay === 'loi';
  const b = k.tt === 'trong' ? CHU_TG.trongB : bmcChu(CHU_TG.baoB, {d: tgDm(d.hom_nay), cap: TG_CAP});
  const p = loi ? bmcChu(CHU_TG.loiP, {g: TG.lucLoi}) : !g ? '' : k.tt === 'trong' ? bmcChu(CHU_TG.trongP, {g}) : k.cu ? bmcChu(CHU_TG.baoP, {g, dg: tgDm(k.cu.ngay_giagoc)})
    : bmcChu(tgBayGio() < g ? CHU_TG.choP : d.gio_bao && tgBayGio() >= d.gio_bao ? CHU_TG.loiP : CHU_TG.thuP, {g});   // qua giờ báo: không còn tự thử
  const nut = !d.duoc_sua ? '' : `<div class="tgv-vn">${dang ? `<button class="btn btn-phu nho dang" disabled>${tgI('loader', 'var(--chu)')}${CHU_TG.dangLay}</button>`
    : `<button class="btn btn-phu nho" data-tg-lay>${tgI('download', 'var(--chu)')}${k.tt === 'trong' && !loi ? CHU_TG.layNgay : CHU_TG.layLai}</button>`}<button class="btn btn-chinh nho" data-tg-nhap>${CHU_TG.tay}</button></div>`;
  const h = `<div class="vach" id="tg-vach">${tgI('circle-alert', 'var(--xem)', 18)}<span class="f1"><b style="color:var(--xem)">${esc(b)}</b> ${esc(p)}</span>${nut}</div>`;
  if (S.xem === 'mb') { const dau = $('#p07 > .dau-trang'); if (dau) dau.insertAdjacentHTML('afterend', h); } else { const o = $('#dau-man'); if (o) o.insertAdjacentHTML('afterend', h); } }
function tgBieuDo(k) {
  const d = TG.d, v = TG.bd.filter(x => x.cap === TG_CAP && x.loai === d.loai_chinh).sort((a, b) => a.ngay < b.ngay ? -1 : 1);
  const tieu = bmcChu(CHU_TG.bd, {cap: TG_CAP, loai: CHU_TG.loai[d.loai_chinh] || d.loai_chinh});
  const dau = `<div class="tgv-kd">${tgI('trending-up', 'var(--xanh-chu)')}<span>${esc(tieu)}</span></div>`;
  if (!v.length) return `<div class="the tgv-k tgv-bd">${dau}<div class="tgv-trong">${tgI('trending-up', 'var(--phu)', 28)}<span>${CHU_TG.bdTrong}</span></div><div class="tgv-ghi">${CHU_TG.bdGhi}</div></div>`;
  const so = v.map(x => Number(x.gia)), n = so.length, lo = Math.min(...so), hi = Math.max(...so), du = Math.max((hi - lo) * 0.1, 1);
  const W = 600, H = 120, x = i => n === 1 ? W / 2 : 8 + i * (W - 16) / (n - 1), y = s => 8 + (hi + du - s) * (H - 30) / (hi - lo + 2 * du);
  const duong = so.map((s, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(s).toFixed(1)).join(' ');
  const moc = [...new Set([0, 3, 6, 9, n - 1].filter(i => i < n))];
  const cuoi = v[n - 1], cu = cuoi.la_giacu ? `<span class="tgv-nhan">${esc(bmcChu(CHU_TG.giaCu, {d: tgDm(cuoi.ngay_giagoc)}))}</span>` : '';
  const svg = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(tieu)}"><path d="${duong} L ${x(n - 1).toFixed(1)} ${H - 22} L ${x(0).toFixed(1)} ${H - 22} Z" fill="rgba(var(--xanh-rgb),.08)" stroke="none"/><path d="${duong}" fill="none" stroke="var(--h-chinh)" stroke-width="2" vector-effect="non-scaling-stroke"/><line x1="0" x2="${W}" y1="${H - 22}" y2="${H - 22}" stroke="var(--ke)" vector-effect="non-scaling-stroke"/></svg>`;
  return `<div class="the tgv-k tgv-bd">${dau}<div class="tgv-so"><b>${tgSo(cuoi.gia)}</b>${cu}</div>${svg}<div class="tgv-truc">${moc.map(i => '<span>' + tgDm(v[i].ngay) + '</span>').join('')}</div><div class="tgv-ghi">${CHU_TG.bdGhi}</div></div>`; }
function tgThe() {
  const d = TG.d, hn = d.hom_nay, qt = d.quantri || [], q = qt.find(x => x.cap === TG_CAP), khoa = qt.length > 0 && qt.every(x => x.khoa);
  const n = new Set((d.ngay || []).filter(x => !x.la_giacu).map(x => x.ngay)).size, t = Number(hn.split('-')[2]), pt = t ? Math.min(100, Math.round(n * 100 / t)) : 0;
  const nut = d.duoc_sua ? `<button class="btn btn-phu nho" data-tg-khoa${!qt.length || khoa ? ' disabled' : ''}>${tgI('lock', 'var(--chu)')}${CHU_TG.khoaThang}</button>` : '';
  const g = d.gio_lay ? `<span class="tgv-ghi">${tgI('clock', 'var(--phu)', 14)}<span>${esc(bmcChu(CHU_TG.gio, {g: d.gio_lay}))}</span></span>` : '<span class="tgv-ghi"></span>';
  return `<div class="the tgv-k tgv-th"><div class="tgv-kd">${tgI('calendar', 'var(--xanh-chu)')}<span>${esc(bmcChu(CHU_TG.thang, {t: tgTh(hn.slice(0, 7))}))}</span></div>
    <div class="kv"><span>${esc(bmcChu(CHU_TG.tgqt, {cap: TG_CAP}))}</span><b>${tgSo(q && q.gia)}</b></div>
    <div class="kv"><span>${CHU_TG.tt}</span><b style="color:${khoa ? 'var(--phu)' : 'var(--xem)'}">${khoa ? CHU_TG.daKhoa : CHU_TG.chuaKhoa}</b></div>
    <div class="kv"><span>${CHU_TG.ngayCo}</span><b>${esc(bmcChu(CHU_TG.ngaySo, {n: tgSoNgay(n), t: hai(t)})).replace(' ngày', '&nbsp;ngày')}</b></div><div class="xh-n" style="height:6px"><div style="width:${pt}%"></div></div>
    <div class="tgv-chan">${g}${nut}</div></div>`; }
function tgDsHtml() {
  if (TG.tab === 'thang') {
    const r = ((TG.th || {}).ds || []).flatMap(t => t.quantri.map(q => [t.thang, q]));
    if (!r.length) return `<div class="tgv-trong">${(ICO['07'] || '').replace(/width="\d+"/, 'width="28"').replace(/height="\d+"/, 'height="28"')}<b>${CHU_TG.thTrong}</b></div>`;
    return `<table class="tgv-bg"><thead><tr><th>${CHU_TG.cThang}</th><th>${CHU_TG.cCap}</th><th class="so">${CHU_TG.cTgqt}</th><th>${CHU_TG.tt}</th></tr></thead><tbody>${r.map(([t, q]) => `<tr><td>${tgTh(t)}</td><td>${esc(q.cap)}</td><td class="so">${tgSo(q.gia)}</td><td><span class="tgv-kh" style="color:${q.khoa ? 'var(--phu)' : 'var(--xem)'}">${tgI('lock', q.khoa ? 'var(--phu)' : 'var(--xem)', 14)}${q.khoa ? CHU_TG.daKhoa : CHU_TG.chuaKhoa}</span></td></tr>`).join('')}</tbody></table>`; }
  if (!TG.ds.length) return `<div class="tgv-trong">${(ICO['07'] || '').replace(/width="\d+"/, 'width="28"').replace(/height="\d+"/, 'height="28"')}<b>${CHU_TG.dsTrong}</b><span>${CHU_TG.dsTrongP}</span></div>`;
  const dong = TG.ds.map(r => `<tr><td>${tgDm(r.ngay)}</td><td>${esc(r.cap)}</td><td class="so">${tgSo(r.gia)}</td><td>${r.la_giacu ? `<span class="tgv-nhan">${esc(bmcChu(CHU_TG.giaCu, {d: tgDm(r.ngay_giagoc)}))}</span>` : ''}</td><td>${esc(CHU_TG.nguon[r.nguon] || r.nguon || '')}</td><td>${esc(CHU_TG.loai[r.loai] || r.loai)}</td></tr>`);
  if (TG.con) dong.push(`<tr data-tg-tai><td colspan="6" class="tai">${CHU_TG.dangTai}</td></tr>`);
  return `<table class="tgv-bg"><thead><tr><th>${CHU_TG.cNgay}</th><th>${CHU_TG.cCap}</th><th class="so">${CHU_TG.cTg}</th><th>${CHU_TG.cNhan}</th><th>${CHU_TG.cNguon}</th><th>${CHU_TG.cLoai}</th></tr></thead><tbody>${dong.join('')}</tbody></table>`; }
function veTg() {
  const p = $('#p07'); if (!p || !TG.d) return;
  const mb = S.xem === 'mb', dau = $('#p07 > .dau-trang') || $('#dau-man > .dau-trang[data-cua="p07"]'), k = tgTinh();
  [...p.children].forEach(c => { if (!c.classList.contains('dau-trang')) c.remove(); });
  $$('.tgv-nut').forEach(e => e.remove());
  if (dau && TG.d.duoc_sua) dau.insertAdjacentHTML('beforeend', `<div class="tgv-nut"><button class="btn btn-phu" data-tg-nhapthang>${tgI('calendar', 'var(--chu)')}${CHU_TG.nhapThang}</button><button class="btn btn-chinh" data-tg-nhap>${tgI('plus', 'var(--chu-tren-nut)')}${CHU_TG.nhapNgay}</button></div>`);
  tgVach(k);
  const ds = `<div class="the tgv-ds"><div class="tabs" data-tg-chon="${TG.tab === 'thang' ? 'thang' : 'ngay'}"><button class="tab${TG.tab === 'thang' ? '' : ' on'}" data-tg-tab="ngay">${CHU_TG.tabNgay}</button><button class="tab${TG.tab === 'thang' ? ' on' : ''}" data-tg-tab="thang">${CHU_TG.tabThang}</button></div>${TG.tab === 'thang' ? `<div class="tgv-dg">${CHU_TG.ghiThang}</div>` : ''}<div class="tgv-cuon">${tgDsHtml()}</div></div>`;
  p.insertAdjacentHTML('beforeend', `<div class="tgv-h1">${tgBieuDo(k)}${tgThe()}</div>` + ds);
  p.classList.remove('hep'); const hep = !mb && p.clientWidth > 0 && p.clientWidth < 760; p.classList.toggle('hep', hep);
  if (hep && dau) { const n = dau.querySelector('.tgv-nut'); if (n) p.prepend(n); }
  $$('#tg-vach').forEach(v => v.classList.toggle('hep', hep));
  tgCao(); tgTheoDoi(); tgDinh(); }
function tgCao() {   // Chân khối: trang cao tới đáy vùng cuộn, danh sách giãn và cuộn bên trong (máy tính); điện thoại cuộn cả trang
  const p = $('#p07'); if (!p || p.hidden) return;
  if (S.xem === 'mb') { p.style.height = ''; return; }
  p.style.height = ''; const top = p.getBoundingClientRect().top;
  let vc = p.parentElement; while (vc && vc !== document.body) { const o = getComputedStyle(vc).overflowY; if (o === 'auto' || o === 'scroll') break; vc = vc.parentElement; }
  const r = vc && vc !== document.body ? vc.getBoundingClientRect() : null;
  const day = r ? r['top'] + vc.clientTop + vc.clientHeight - parseFloat(getComputedStyle(vc).paddingBottom) : innerHeight;
  const h1 = p.querySelector('.tgv-h1'), n = p.querySelector(':scope > .tgv-nut');
  p.style.height = Math.max(day - top, (h1 ? h1.offsetHeight : 0) + (n ? n.offsetHeight + 16 : 0) + 16 + 24 + 40 + 200) + 'px';
  const c = p.querySelector('.tgv-cuon'); if (c) { const f = () => c.classList.toggle('mep-d', c.scrollTop + c.clientHeight < c.scrollHeight - 1); f(); c.onscroll = f; } }
function tgTheoDoi() {   // "Đang tải thêm…" lọt vào khung nhìn → tải 20 ngày cũ hơn (QĐ685)
  if (TG.quan) TG.quan.disconnect(); const t = $('#p07 [data-tg-tai]'); if (!t || typeof IntersectionObserver === 'undefined') return;
  TG.quan = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) tgThem(); }, {root: S.xem === 'mb' ? null : $('#p07 .tgv-cuon')}); TG.quan.observe(t); }
async function tgThem() {
  if (TG.dangTai || !TG.con || !TG.ds.length) return; TG.dangTai = true;
  try { const kq = await api('/tygia/ngay?gioi=20&truoc=' + TG.ds[TG.ds.length - 1].ngay); TG.ds = TG.ds.concat(kq.ds || []); TG.con = !!kq.con; }
  catch (e) { TG.con = false; bao(tgLoiChu(e), 'loi'); }
  TG.dangTai = false; const c = $('#p07 .tgv-cuon'); if (c && TG.tab === 'ngay') { const y = c.scrollTop; c.innerHTML = tgDsHtml(); c.scrollTop = y; tgTheoDoi(); } }
async function tgLay() {
  TG.lay = 'dang'; tgVach(tgTinh());
  try {
    const kq = await api('/tygia/laylai', {});
    if (kq.kq === 'dat') { TG.lay = ''; bao(bmcChu(CHU_TG.daLay, {d: tgDm(kq.ngay)}), 'xong'); await napTg(); return; }
    if (kq.kq === 'cho') { TG.lay = ''; tgVach(tgTinh()); bao(bmcChu(CHU_TG.cho, {n: hai(Math.max(1, Math.ceil(kq.con_giay / 60)))}), 'loi'); return; }   // chưa lấy được lúc này: hộp lỗi (không thêm hộp thông tin – bài đếm hopbao)
    TG.lay = 'loi'; TG.lucLoi = tgBayGio(); tgVach(tgTinh()); bao(CHU_TG.loiBao, 'loi'); if (kq.ghi) await napTg();   // số lạ ở ô khác: ô đúng đã ghi
  } catch (e) { TG.lay = ''; tgVach(tgTinh()); bao(tgLoiChu(e), 'loi'); } }
function tgGiaGui(v) {   // "5.880,25" | "5880.25" → "5880.25" (máy chủ đổi Decimal); sai → ''
  let s = String(v || '').trim().replace(/\s/g, '');
  if (/,/.test(s)) s = s.replace(/\./g, '').replace(',', '.'); else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, '');
  return /^\d+(\.\d+)?$/.test(s) ? s : ''; }
function tgMoNhap(giu) {
  const d = TG.d, hn = d.hom_nay;
  const than = `<label class="t13 b7">${CHU_TG.cNgay}<input class="o-nhap" style="margin-top:6px" type="date" data-tg-o="ngay" value="${hn}" max="${hn}"></label>
    <label class="t13 b7">${CHU_TG.cCap}<select class="o-nhap" style="margin-top:6px" data-tg-o="cap">${TG_CAC_CAP.map(c => `<option>${c}</option>`).join('')}</select></label>
    <div class="t13"><b>${CHU_TG.cLoai}</b><div class="tgv-chi">${CHU_TG.loai[d.loai_chinh] || esc(d.loai_chinh)}</div><div class="tgv-ghi" style="margin-top:4px">${CHU_TG.loaiGhi}</div></div>
    <label class="t13 b7">${CHU_TG.cTg}<input class="o-nhap" style="margin-top:6px" inputmode="decimal" data-tg-o="gia"></label>
    <div data-tg-lydo hidden><div class="tgv-ghi" data-tg-lydoghi></div><label class="t13 b7">${CHU_TG.cLydo}<input class="o-nhap" style="margin-top:6px" maxlength="500" data-tg-o="lydo"></label></div>`;
  bmcHop('', (ICO['07'] || '').replace(/width="\d+"/, 'width="18"').replace(/height="\d+"/, 'height="18"'), CHU_TG.nhapNgay, than, bmcChan(CHU_TG.luu, 'data-tg-luunhap'));
  if (giu) tgGiu(giu); else tgDoiNhap(); }
async function tgDoiNhap() {   // ngày + cặp đã có giá thật → hiện ô lý do (QĐ868 C)
  const o = k => $('#bmc-lop [data-tg-o="' + k + '"]'), ng = o('ngay') && o('ngay').value, cap = o('cap') && o('cap').value; if (!ng || !cap) return;
  let r = TG.bd.concat(TG.ds).find(x => x.ngay === ng && x.cap === cap && x.loai === TG.d.loai_chinh);
  if (!r && ng < tgLui(TG.d.hom_nay, 13)) { try { r = ((await api('/tygia/ngay?tu=' + ng + '&den=' + ng)).ds || []).find(x => x.cap === cap && x.loai === TG.d.loai_chinh); } catch (e) { r = null; } }
  const k = $('#bmc-lop [data-tg-lydo]'); if (!k) return; k.hidden = !(r && !r.la_giacu);
  const g = $('#bmc-lop [data-tg-lydoghi]'); if (g) g.textContent = r ? bmcChu(CHU_TG.lydoGhi, {g: tgSo(r.gia)}) : ''; }
async function tgLuuNhap() {
  const o = k => ($('#bmc-lop [data-tg-o="' + k + '"]') || {}).value || '', gia = tgGiaGui(o('gia'));
  if (!gia) { bao(CHU_TG.loi.gia_sai, 'loi'); return; }
  const body = {ngay: o('ngay'), cap: o('cap'), loai: TG.d.loai_chinh, gia, lydo: o('lydo')}, l = $('#bmc-lop [data-tg-lydo]'), lg = $('#bmc-lop [data-tg-lydoghi]');
  const giu = {o: {ngay: o('ngay'), cap: o('cap'), gia: o('gia'), lydo: o('lydo')}, an: l ? l.hidden : true, ghi: lg ? lg.textContent : ''};
  try {
    await api('/tygia/ngay', body);
    dongHop(); bao(CHU_TG.daLuu, 'xong'); await napTg();
  } catch (e) { if (e.ct && e.ct.loi === 'gia_lech') { tgHopLech({kieu: 'ngay', duong: '/tygia/ngay', body, ct: e.ct, giu}); return; }
    if (e.ct && e.ct.loi === 'thieu_lydo') { const k = $('#bmc-lop [data-tg-lydo]'); if (k) k.hidden = false; } bao(tgLoiChu(e), 'loi'); } }
function tgMoThang(giu) {
  const hn = TG.d.hom_nay;
  const than = `<label class="t13 b7">${CHU_TG.cThang}<input class="o-nhap" style="margin-top:6px" type="month" data-tg-o="thang" value="${hn.slice(0, 7)}" max="${hn.slice(0, 7)}"></label>
    <label class="t13 b7">${CHU_TG.cCap}<select class="o-nhap" style="margin-top:6px" data-tg-o="cap">${TG_CAC_CAP.map(c => `<option>${c}</option>`).join('')}</select></label>
    <label class="t13 b7">${CHU_TG.cTgqt}<input class="o-nhap" style="margin-top:6px" inputmode="decimal" data-tg-o="gia"></label><div class="tgv-ghi">${CHU_TG.ghiThang}</div>`;
  bmcHop('', tgI('calendar', 'var(--xanh-chu)', 18), CHU_TG.nhapThang, than, bmcChan(CHU_TG.luu, 'data-tg-luuthang')); if (giu) tgGiu(giu); }
async function tgLuuThang() {
  const o = k => ($('#bmc-lop [data-tg-o="' + k + '"]') || {}).value || '', gia = tgGiaGui(o('gia')), th = o('thang');
  if (!gia) { bao(CHU_TG.loi.gia_sai, 'loi'); return; }
  if (!/^\d{4}-\d{2}$/.test(th)) { bao(CHU_TG.loi.thang_sai, 'loi'); return; }
  const body = {cap: o('cap'), gia}, giu = {o: {thang: th, cap: o('cap'), gia: o('gia')}};
  try { await api('/tygia/quantri/' + th, body); dongHop(); bao(CHU_TG.daLuu, 'xong'); TG.th = null; await napTg(); }
  catch (e) { if (e.ct && e.ct.loi === 'gia_lech') { tgHopLech({kieu: 'thang', duong: '/tygia/quantri/' + th, body, ct: e.ct, giu}); return; }
    bao(tgLoiChu(e), 'loi'); } }
// QĐ877 M7-11: máy chủ trả gia_lech (CDA phiếu 25 mục 14.4 dòng 3) → hỏi lại; "Vẫn lưu" chỉ bấm được khi đã ghi lý do;
// "Sửa lại" về hộp nhập, giữ chữ đã gõ, đặt con trỏ ở ô Tỷ giá (0 lời gọi máy chủ)
function tgHopLech(k) {
  TG.lech = k; const c = k.ct, d = tgDm(c.ngay_gan_nhat);
  const than = `<div class="t13">${esc(bmcChu(CHU_TG.lechThan, {cap: k.body.cap, d, cu: tgSo(c.gia_gan_nhat), moi: tgSo(c.gia_moi)}))}</div>
    <label class="t13 b7">${CHU_TG.cLydoLech}<input class="o-nhap" style="margin-top:6px" maxlength="500" data-tg-o="lydolech"></label><div class="t12 xem-chu" data-tg-lechbao hidden>${CHU_TG.lechTrong}</div>`;
  bmcHop('', tgI('triangle-alert', 'var(--xem)', 18), esc(bmcChu(CHU_TG.lechTieu, {p: bmcSo(c.lech), d})), than,
    `<button class="btn btn-phu" data-tg-sualai>${CHU_TG.suaLai}</button><button class="btn btn-chinh" data-tg-vanluu disabled>${CHU_TG.vanLuu}</button>`); }
function tgLechO() {   // ô lý do trống → "Vẫn lưu" khóa + câu "Ghi lý do giá lệch."
  const o = $('#bmc-lop [data-tg-o="lydolech"]'), n = $('#bmc-lop [data-tg-vanluu]'), b = $('#bmc-lop [data-tg-lechbao]'); if (!o || !n) return;
  const trong = !o.value.trim(); n.disabled = trong; if (b) b.hidden = !trong; }
async function tgVanLuu() {
  const k = TG.lech, o = $('#bmc-lop [data-tg-o="lydolech"]'), ly = o ? o.value.trim() : ''; if (!k) return;
  if (!ly) { tgLechO(); return; }
  const lydo = k.body.lydo ? k.body.lydo + ' · ' + ly : ly;   // sửa giá đã có: giữ lý do sửa, nối lý do giá lệch
  try { await api(k.duong, {...k.body, lydo, xacnhan_lech: true}); TG.lech = null; dongHop(); bao(CHU_TG.daLuu, 'xong'); if (k.kieu === 'thang') TG.th = null; await napTg(); }
  catch (e) { bao(e.ct && e.ct.loi === 'thieu_lydo' ? CHU_TG.lechTrong : tgLoiChu(e), 'loi'); } }
function tgSuaLai() { const k = TG.lech; if (!k) return; TG.lech = null; if (k.kieu === 'thang') tgMoThang(k.giu); else tgMoNhap(k.giu); }
function tgGiu(g) {   // điền lại hộp nhập như lúc bấm Lưu
  for (const k in g.o) { const e = $('#bmc-lop [data-tg-o="' + k + '"]'); if (e) e.value = g.o[k]; }
  const l = $('#bmc-lop [data-tg-lydo]'); if (l && g.an !== undefined) l.hidden = g.an;
  const t = $('#bmc-lop [data-tg-lydoghi]'); if (t && g.ghi != null) t.textContent = g.ghi;
  const gia = $('#bmc-lop [data-tg-o="gia"]'); if (gia) { gia.focus(); gia.select(); } }
function tgMoKhoa() {
  const d = TG.d, t = tgTh(d.hom_nay.slice(0, 7)), ds = (d.quantri || []).map(q => q.cap + ' ' + tgSo(q.gia)).join(', ');
  bmcHop('', tgI('lock', 'var(--xanh-chu)', 18), esc(bmcChu(CHU_TG.khoaHoi, {t})), `<div class="t13">${esc(bmcChu(CHU_TG.khoaThan, {ds}))}</div>`, bmcChan(CHU_TG.khoaThang, 'data-tg-luukhoa')); }
async function tgLuuKhoa() {
  const th = TG.d.hom_nay.slice(0, 7);
  try { await api('/tygia/quantri/' + th + '/khoa', {}); dongHop(); bao(bmcChu(CHU_TG.daKhoaBao, {t: tgTh(th)}), 'xong'); TG.th = null; await napTg(); }
  catch (e) { bao(tgLoiChu(e), 'loi'); } }
async function nutTg(t, d) {
  if ('tgTab' in d) { TG.tab = d.tgTab; if (TG.tab === 'thang' && !TG.th) { try { TG.th = await api('/tygia/thang'); } catch (e) { bao(tgLoiChu(e), 'loi'); } } veTg(); return true; }
  if ('tgLay' in d) { await tgLay(); return true; }
  if ('tgNhap' in d) { tgMoNhap(); return true; }
  if ('tgNhapthang' in d) { tgMoThang(); return true; }
  if ('tgKhoa' in d) { tgMoKhoa(); return true; }
  if ('tgLuunhap' in d) { await tgLuuNhap(); return true; }
  if ('tgLuuthang' in d) { await tgLuuThang(); return true; }
  if ('tgLuukhoa' in d) { await tgLuuKhoa(); return true; }
  if ('tgVanluu' in d) { await tgVanLuu(); return true; }
  if ('tgSualai' in d) { tgSuaLai(); return true; }
  return false; }
document.addEventListener('change', e => { if (S.trang === '07' && e.target.closest('#bmc-lop [data-tg-o="ngay"], #bmc-lop [data-tg-o="cap"]')) tgDoiNhap(); });
document.addEventListener('input', e => { if (S.trang === '07' && e.target.closest && e.target.closest('#bmc-lop [data-tg-o="lydolech"]')) tgLechO(); });
addEventListener('resize', () => { if (S.trang === '07' && TG.d) { clearTimeout(TG.rs); TG.rs = setTimeout(veTg, 150); } });
// </TG>
// <CGN> 0.12.8 T128-03 màn 04 Cổng nạp, T128-06 nút Hỏi AI về tệp này – bản vẽ bảng dòng (QĐ898), tên nhóm (QĐ899), chữ và biểu tượng (QĐ900).
// Căn cứ: QĐ887 (nhận mọi loại tệp), QĐ812 (chưa kết nối Drive thì không nhận), QĐ685 (danh sách cuộn riêng, tự tải thêm 20), QĐ678 (khối cân đối),
// QĐ888, QĐ891 (hỏi AI: mở cuộc mới, tệp kèm sẵn, người dùng tự gõ câu hỏi). Máy chủ: /api/congnap… (maychu/hethong/congnap.py).
// Không hiện nội dung tệp trong trình duyệt, kể cả ảnh; bản gốc luôn tải xuống.
const CHU_CGN = {   // QĐ900; dòng ghi QĐ816 là câu có sẵn của Kho tài liệu
  nap: 'Nạp tệp', keo: 'Kéo tệp vào đây hoặc bấm để chọn', keoMb: 'Chọn tệp hoặc ảnh trên máy', keoPhu: 'Mọi loại tệp · mỗi tệp tối đa 300 MB',
  chon: 'Chọn tệp', tha: 'Thả tệp vào đây để nạp', dangNap: 'Đang nạp {n}/{tong}', tai: 'Đang tải lên… {nn}%', day: 'Đã nhận, đang đẩy lên Drive',
  luu: 'Đã lưu', trung: 'Đã nạp lúc {gio} ngày {ngay}, không nạp lại.', trungAn: 'Tệp này đã có trong Cổng nạp.', xemCu: 'Xem lô cũ',
  loiTai: 'Tải lên chưa được.', taiLai: 'Tải lại',
  quaLon: '{ten} quá lớn: mỗi tệp tối đa 300 MB. Tách nhỏ tệp rồi nạp lại.',   // QĐ816
  hetCho: 'Ổ trống máy chủ không đủ để nhận {ten} (luôn giữ 5 GB trống). Dọn bớt rồi nạp lại.',   // QĐ816
  loiDrive: 'Chưa tải được {ten} từ Google Drive. Thử lại sau.',   // QĐ822
  ls: 'Lịch sử lô nạp', lsPhu: 'Lô cũ không xóa', tat: 'Lô chờ', tatPhu: 'Cả 03 nhóm', cTep: 'Tệp', cLuc: 'Nạp lúc', cDrive: 'Drive',
  dLuu: 'Đã lưu', dDay: 'Đang đẩy', dLoi: 'Chưa đẩy được', dLoiCau: 'Google Drive chưa nhận tệp này, chưa có bản gốc. Nạp lại tệp.',
  rong: 'Chưa có lô nào', rongPhu: 'Kéo tệp vào khung Nạp tệp để bắt đầu.', rongMb: 'Bấm Chọn tệp để bắt đầu.', them: 'Đang tải thêm…',
  noi: 'Kết nối Google Drive trước khi nạp tệp.', noiPhu: 'Bản gốc lưu trên Drive nên Cổng nạp chỉ nhận tệp khi đã kết nối.', noiNut: 'Kết nối Drive',
  noiNv: 'Cổng nạp chưa dùng được: tài khoản Chủ cần kết nối Google Drive.',
  hoi: 'Hỏi AI về tệp này', xem: 'Xem trước', goc: 'Tải bản gốc', thaotac: 'Thao tác', dong: 'Đóng',
  hangDau: '{n} hàng đầu', oLoi: 'Ô lỗi', trangTinh: 'Trang tính', hang: 'Hàng', cot: 'Cột', lyDo: 'Lý do',
  nhom: 'Nhóm', loai: 'Loại', co: 'Cỡ', soTrang: 'Số trang', nguoi: 'Người nạp',
  gocDu: 'Bản gốc vẫn lưu đủ.', cat: 'Tệp lớn nên chỉ xem trước một phần{so}. Bản gốc vẫn đủ, bấm Tải bản gốc để xem hết.', catSo: ' ({n}/{tong} trang tính)',
  trangTrong: 'Xem trang tính này ở bản gốc.', sapCo: 'Sắp có: tự nhận khuôn, mục Chờ duyệt, AI trích số từ văn bản.',
  lydo: {loi_congthuc: 'Công thức trong ô bị lỗi', chua_tinh: 'Công thức chưa có kết quả', so_sai: 'Số không hợp lệ', ngay_sai: 'Ngày không hợp lệ',
    so_dai: 'Số dài hơn 15 chữ số, các số cuối có thể sai', cot_sai: 'Ô nằm ngoài bảng tính'}};
const CGN_CUM = ['bấm Tải bản gốc', 'bấm để chọn', 'bấm Chọn tệp', 'Bấm Chọn tệp', 'Cả 03 nhóm', 'xem trước', 'Xem trước', 'một phần', 'trang tính', 'Trang tính', 'Bản gốc', 'bản gốc', 'vẫn đủ', 'vẫn lưu đủ',
  'xem hết', 'Công thức', 'trong ô', 'chữ số', 'các số cuối', 'có thể sai', 'chưa nhận', 'chưa có', 'Nạp lại tệp', 'Nạp tệp', 'nạp tệp', 'chỉ nhận tệp', 'từ văn bản', 'AI trích số', 'lưu trên', 'Cổng nạp', 'Google Drive', 'lên Drive',
  'Mọi loại tệp', 'mỗi tệp', 'tối đa', '300 MB', '5 GB', 'Đang nạp', 'Đã lưu', 'Đã nhận', 'đang đẩy', 'Đang đẩy', 'Tải lên', 'chưa được', 'nạp lại', 'Tải lại', 'Xem lô cũ', 'Lịch sử', 'lô nạp', 'Lô cũ', 'không xóa',
  'Bảng số liệu', 'Văn bản, ảnh', 'Tệp khác', 'Lô chờ', 'Nạp lúc', 'Người nạp', 'Hỏi AI', 'về tệp này', 'Kết nối', 'kết nối', 'Tách nhỏ', 'tự nhận khuôn', 'Chờ duyệt', 'tệp này', 'Chưa có lô nào', 'Kéo tệp', 'vào đây', 'Thả tệp',
  'để nạp', 'để bắt đầu', 'hoặc ảnh', 'Sắp có', 'tài khoản Chủ', 'trước khi', 'Chưa đẩy được', 'Tải bản gốc', 'ghi chú', 'Tệp nén', 'Ổ trống', 'máy chủ', 'không đủ', 'Dọn bớt', 'Thử lại sau', 'hợp lệ', 'bảng tính', 'hàng đầu',
  'không mở được', 'nội dung', 'Số trang', 'Ô lỗi', 'Lý do', 'Chưa tải được', 'dùng được', 'Đã nạp lúc {gio}', 'ngày {ngay}', 'Loại tệp'].sort((a, b) => b.length - a.length);
const cgnCum = s => CGN_CUM.reduce((t, c) => t.split(c).join(c.replace(/ /g, '\u00a0')), String(s));
(function cgnCumHet(o) { for (const k in o) { if (typeof o[k] === 'string') o[k] = cgnCum(o[k]); else cgnCumHet(o[k]); } })(CHU_CGN);
ICON.image = ICON.image || svgLucide('image', ['M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z', 'm21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21', 'M9 7a2 2 0 1 0 0 4 2 2 0 0 0 0-4z']);
ICON.file = ICON.file || svgLucide('file', ['M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z', 'M14 2v4a2 2 0 0 0 2 2h4']);   // nhóm Tệp khác (QĐ900)
const CGN_NHOM = {a: {ic: 'file-spreadsheet', ten: cgnCum('Bảng số liệu'), phu: 'Excel, CSV', mau: 'var(--dat)'},
  b: {ic: 'file-text', ten: cgnCum('Văn bản, ảnh'), phu: cgnCum('Word, PDF, ảnh, ghi chú'), mau: 'var(--xanh-chu)'},
  c: {ic: 'file', ten: cgnCum('Tệp khác'), phu: cgnCum('Tệp nén, video, khác'), mau: 'var(--phu)'}};
const CGN_DRIVE = {da_day: ['cloud-check', 'var(--dat)', 'dLuu'], cho_day: ['cloud-upload', 'var(--phu)', 'dDay'], loi: ['cloud-alert', 'var(--xem)', 'dLoi']};
const CGN_TOIDA = 300 * 1048576, CGN_SONG = 2;   // QĐ813: 300 MB / tệp; 02 tệp tải lên cùng lúc
const CGN = {d: null, ds: [], trang: 1, het: true, nhom: '', lan: 0, nap: [], so: 0, vao: false, hen: 0, cho: 3000, them: false, keo: 0, xem: null, rs: 0};
const cgnI = (n, m, c) => icoMau(ICON[n] || ICON['circle-help'], m, c || 16).replace('<svg', '<svg aria-hidden="true"');
const cgnD = (k, o) => esc(bmcChu(CHU_CGN[k], o));
const cgnAnh = ten => tkAnh(ten) && !/\.svg$/i.test(String(ten || ''));
const cgnIc = r => r.nhom === 'b' && cgnAnh(r.ten_hienthi) ? 'image' : (CGN_NHOM[r.nhom] || CGN_NHOM.c).ic;
const cgnMau = r => (CGN_NHOM[r.nhom] || CGN_NHOM.c).mau;
const cgnTep = (r, co) => cgnI(cgnIc(r), cgnMau(r), co || 20);
const cgnCo = b => esc(xdCo(b)).replace(' ', '\u00a0');
const cgnLuc = iso => ngay(iso).slice(0, 5) + '\u00a0' + gio(iso);
const cgnDr = k => { const [ic, m, t] = CGN_DRIVE[k] || CGN_DRIVE.loi; return `<span class="bmv-tt" style="color:${m}">${cgnI(ic, m)}${esc(CHU_CGN[t])}</span>`; };
const cgnDuocGoc = r => r.trangthai_day === 'da_day' && !!CGN.d && CGN.d.drive !== false;   // hỏi AI, tải bản gốc: chỉ khi Drive đã giữ bản gốc và đang kết nối
const cgnLoi = e => { if (e.status !== 401) bao(cau(String(e.message)), 'loi'); };
const cgnDaNoi = () => !CGN.d || CGN.d.drive !== false;
function cgnVao() {   // ve() gọi: vừa mở màn 04 → tải danh sách lô; rời màn → thôi hỏi lại máy chủ
  const o = S.trang === '04' && S.g !== '01'; if (o && !CGN.vao) { CGN.vao = true; CGN.cho = 3000; veCgn(); napCgn(); } else if (!o) { CGN.vao = false; clearTimeout(CGN.hen); } }
function cgnQuen() {   // về màn đăng nhập: bỏ danh sách lô, tệp chờ tải lên, hộp Xem trước của người vừa dùng
  if (!CGN.d && !CGN.nap.length && !CGN.xem && !CGN.an) return; if (CGN.an) $$('[data-trang="04"]').forEach(x => { x.hidden = false; });
  Object.assign(CGN, {d: null, ds: [], nap: [], xem: null, nhom: '', trang: 1, het: true, an: false, lan: CGN.lan + 1});
  const l = $('#cgn-lop'), p = $('#p04'); if (l) { l.hidden = true; l.innerHTML = ''; } if (p) [...p.children].forEach(c => { if (!c.classList.contains('dau-trang')) c.remove(); }); }
const cgnDuong = (trang, nhom) => '/congnap/lo?trang=' + trang + (nhom ? '&nhom=' + nhom : '');
async function napCgn() {
  const lan = ++CGN.lan; let d;
  try { d = await api(cgnDuong(1, CGN.nhom)); }
  catch (e) { if (lan !== CGN.lan) return; if (e.status === 403) anMucCgn(); else cgnLoi(e); return; }
  if (lan !== CGN.lan) return;
  const noi = cgnDaNoi(), dau = !CGN.d; CGN.d = d; CGN.ds = d.ds || []; CGN.trang = 1; CGN.het = CGN.ds.length >= d.tong || !CGN.ds.length;
  if (dau || noi !== cgnDaNoi()) veCgn(); else { cgnVeO(); cgnVeDs(); }
  cgnKhop(CGN.ds); cgnHen(); }
function anMucCgn() { CGN.an = true; $$('[data-trang="04"]').forEach(x => { x.hidden = true; }); if (S.trang === '04') { S.trang = '03'; ve(); } }   // QĐ144: vai trò không có quyền xem thì ẩn mục
// ---- lô đang đẩy lên Drive: hỏi lại máy chủ, chỉ đổi dòng có thay đổi, giữ chỗ đang cuộn
function cgnHen() { clearTimeout(CGN.hen); if (S.trang !== '04') return;
  if (CGN.ds.some(r => r.trangthai_day === 'cho_day') || CGN.nap.some(t => t.tt === 'day')) CGN.hen = setTimeout(cgnHoiLai, CGN.cho); }
async function cgnHoiLai() {
  if (S.trang !== '04') return; CGN.cho = Math.min(15000, CGN.cho + 1500); const lan = CGN.lan;
  try {
    const can = () => CGN.nap.some(t => t.tt === 'day' && !t.thay); CGN.nap.forEach(t => { t.thay = false; });
    const co = new Map(); let d = null, tr = 1;
    do { d = await api(cgnDuong(tr)); d.ds.forEach(r => co.set(r.lonap_id, r)); CGN.nap.forEach(t => { if (co.has(t.lo)) t.thay = true; }); tr++; } while (can() && d.ds.length === 20 && tr <= 10);
    if (lan !== CGN.lan || S.trang !== '04') return;
    const noi = cgnDaNoi(), hien = JSON.stringify(CGN.ds), moi = [...co.values()].filter(r => (!CGN.nhom || r.nhom === CGN.nhom) && !CGN.ds.some(x => x.lonap_id === r.lonap_id));
    CGN.ds = CGN.ds.map(r => co.get(r.lonap_id) || r);
    if (moi.length && !CGN.nhom) CGN.ds = moi.filter(r => !CGN.ds.length || r.tao_luc >= CGN.ds[0].tao_luc).concat(CGN.ds);
    CGN.d = {...CGN.d, dem: d.dem, drive: d.drive, tong: CGN.nhom ? d.dem[CGN.nhom] : d.tong};
    if (noi !== cgnDaNoi()) veCgn(); else { cgnVeO(); if (JSON.stringify(CGN.ds) !== hien) cgnVeDs(); }
    cgnKhop([...co.values()]);
  } catch (e) { /* mất kết nối: lần sau hỏi lại */ }
  cgnHen(); }
function cgnKhop(ds) {   // dòng tiến độ "đang đẩy" → đã lưu / chưa đẩy được theo trạng thái thật của lô
  let doi = false; CGN.nap.forEach(t => { if (t.tt !== 'day') return; const r = ds.find(x => x.lonap_id === t.lo); if (r && r.trangthai_day !== 'cho_day') { t.tt = r.trangthai_day === 'da_day' ? 'luu' : 'loiday'; if (t.tt === 'luu') t.f = null; doi = true; } });
  if (doi) cgnVeNap(); }
async function cgnThemTrang() {   // cuộn tới cuối: thêm 20 lô (QĐ685); lô mới nạp đẩy trang lệch thì bỏ dòng đã có
  if (CGN.them || CGN.het) return; CGN.them = true; const lan = CGN.lan;
  try { const d = await api(cgnDuong(CGN.trang + 1, CGN.nhom)); if (lan !== CGN.lan) return;
    CGN.trang++; const co = new Set(CGN.ds.map(r => r.lonap_id)); CGN.ds = CGN.ds.concat(d.ds.filter(r => !co.has(r.lonap_id)));
    CGN.het = d.ds.length < 20 || CGN.ds.length >= d.tong; cgnVeDs(); }
  catch (e) { CGN.het = true; cgnVeDs(); cgnLoi(e); }
  finally { CGN.them = false; if (lan === CGN.lan) cgnTheoDoi(); } }
// ---- vẽ
function veCgn() {
  const p = $('#p04'); if (!p || S.trang !== '04') return;
  const mb = S.xem === 'mb', pw = Math.round(p.getBoundingClientRect().width), mot = mb || pw < 820;
  p.classList.toggle('hep', !mb && pw < 1060); p.classList.toggle('mot', mot); CGN.gon = mb || pw < 620; CGN.mot = mot;
  const i = $('#cgn-chon'); if (i) i.remove();   // giữ ô chọn tệp qua mọi lần vẽ lại (điện thoại đang mở bảng chọn ảnh)
  [...p.children].forEach(c => { if (!c.classList.contains('dau-trang')) c.remove(); });
  const sap = `<div class="cgn-sap">${esc(CHU_CGN.sapCo)}</div>`;
  p.insertAdjacentHTML('beforeend', `<div class="cgn-g"><div class="the cgn-nap"><div class="cgn-dau">${esc(CHU_CGN.nap)}<span class="phu" id="cgn-dem" role="status"></span></div><div id="cgn-vung"></div><div class="cgn-td" id="cgn-td"></div>${mot ? '' : sap}</div>`
    + `<div class="cgn-phai"><div class="cgn-o4" id="cgn-o4"></div><div class="the bmv-ds"><div class="cgn-dau">${esc(CHU_CGN.ls)}<span class="phu">${esc(CHU_CGN.lsPhu)}</span></div><div class="cgn-than" id="cgn-ds"></div>${mot ? sap : ''}</div></div></div>`);
  if (i) p.append(i); else { const n = document.createElement('input'); n.type = 'file'; n.id = 'cgn-chon'; n.multiple = true; n.hidden = true; n.tabIndex = -1;
    n.addEventListener('change', () => { cgnNhan([...(n.files || [])]); n.value = ''; }); p.append(n); }
  cgnVeVung(); cgnVeNap(); cgnVeO(); cgnVeDs(); cgnCaoMan(); }
function cgnVeVung() {   // vùng thả tệp; chưa kết nối Drive thì thay bằng lời nhắc (QĐ812)
  const v = $('#cgn-vung'); if (!v) return; const mb = S.xem === 'mb', chu = D.vaiTro === 'chu';
  v.innerHTML = !cgnDaNoi()
    ? `<div class="cgn-tha">${cgnI('cloud-alert', 'var(--xem)', 32)}<b>${esc(chu ? CHU_CGN.noi : CHU_CGN.noiNv)}</b>${chu ? `<span>${esc(CHU_CGN.noiPhu)}</span><button type="button" class="btn btn-chinh" data-cn-ketnoi>${esc(CHU_CGN.noiNut)}</button>` : ''}</div>`
    : `<div class="cgn-tha chon${CGN.keo ? ' keo' : ''}">${mb ? '' : cgnI('upload', 'var(--xanh-chu)', 32)}<b>${esc(CGN.keo ? CHU_CGN.tha : mb ? CHU_CGN.keoMb : CHU_CGN.keo)}</b><span>${esc(CHU_CGN.keoPhu)}</span><button type="button" class="btn btn-chinh" data-cgn-chon>${cgnI('upload', 'var(--chu-tren-nut)')}${esc(CHU_CGN.chon)}</button></div>`; }
function cgnDongNap(t) {
  const s = (k, ic, c) => `<div class="s ${k}">${cgnI(ic, k === 'ok' ? 'var(--dat)' : k === 'loi' ? 'var(--canh)' : 'var(--phu)', 14)}<span>${c}</span></div>`, lai = `<button type="button" class="btn-chu" data-cgn-lai="${t.so}">${esc(CHU_CGN.taiLai)}</button>`;
  const r = {nhom: t.nhom || cgnDoan(t.ten), ten_hienthi: t.ten}; let than = '', nut = '';
  if (t.tt === 'cho' || t.tt === 'tai') than = `<div class="s">${cgnD('tai', {nn: t.nn})}</div><div class="cgn-thanh" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${t.nn}"><i style="width:${t.nn}%"></i></div>`;
  else if (t.tt === 'day') than = s('', 'cloud-upload', esc(CHU_CGN.day));
  else if (t.tt === 'luu') than = s('ok', 'circle-check', esc(CHU_CGN.luu));
  else if (t.tt === 'trung') { than = s('', 'files', t.luc ? cgnD('trung', {gio: gio(t.luc), ngay: ngay(t.luc).slice(0, 5)}) : esc(CHU_CGN.trungAn)); if (t.luc) nut = `<button type="button" class="btn-chu" data-cgn-cu="${t.so}">${esc(CHU_CGN.xemCu)}</button>`; }
  else if (t.tt === 'loiday') { than = s('loi', 'cloud-alert', esc(CHU_CGN.dLoiCau)); nut = lai; }
  else { than = s('loi', 'circle-alert', t.cau ? cgnD(t.cau, {ten: t.ten}) : esc(CHU_CGN.loiTai)); if (t.cau !== 'quaLon') nut = lai; }
  return `<div class="cgn-t" data-cgn-t="${t.so}">${cgnTep(r, 18)}<div class="n"><span class="ten" title="${esc(t.ten)}">${esc(t.ten)}</span>${than}</div>${nut}</div>`; }
const cgnDoan = ten => /\.(xlsx|xlsm|csv)$/i.test(ten) ? 'a' : /\.(docx?|pdf|txt|md|pptx|odt|rtf)$/i.test(ten) || cgnAnh(ten) ? 'b' : 'c';   // icon tạm lúc đang tải; nhóm thật do máy chủ trả
function cgnVeNap() {
  const e = $('#cgn-td'), m = $('#cgn-dem'); if (!e) return; const c = e.scrollTop;
  const me = CGN.nap.filter(t => t.me), xong = me.filter(t => t.tt !== 'cho' && t.tt !== 'tai').length, dang = xong < me.length;
  if (m) m.textContent = dang ? bmcChu(CHU_CGN.dangNap, {n: hai(Math.min(me.length, xong + 1)), tong: hai(me.length)}) : '';
  e.hidden = !CGN.nap.length && CGN.mot; e.classList.toggle('trong', !CGN.nap.length); e.innerHTML = CGN.nap.map(cgnDongNap).join(''); e.scrollTop = c; }
function cgnVeDong(t) { const e = document.querySelector('#cgn-td [data-cgn-t="' + t.so + '"]'); if (e) e.outerHTML = cgnDongNap(t); }
function cgnVeO() {
  const e = $('#cgn-o4'); if (!e) return; const m = (CGN.d || {}).dem || {a: 0, b: 0, c: 0}, so = n => n ? hai(n) : '0';
  const o = (k, ic, c, s, p, mau) => `<button type="button" class="cgn-o${CGN.nhom === k ? ' on' : ''}" data-cgn-nhom="${k}" aria-pressed="${CGN.nhom === k}"><span class="c">${cgnI(ic, mau)}${esc(c)}</span><span class="s">${so(s)}</span><span class="p">${esc(p)}</span></button>`;
  const n = document.activeElement, giu = n && e.contains(n) ? n.dataset.cgnNhom : null;
  e.innerHTML = o('', 'file-stack', CHU_CGN.tat, m.a + m.b + m.c, CHU_CGN.tatPhu, 'var(--xanh-chu)') + ['a', 'b', 'c'].map(g => o(g, CGN_NHOM[g].ic, CGN_NHOM[g].ten, m[g], CGN_NHOM[g].phu, CGN_NHOM[g].mau)).join('');
  if (giu != null) { const b = e.querySelector('[data-cgn-nhom="' + giu + '"]'); if (b) b.focus({preventScroll: true}); } }
const cgnNut = (a, id, ic, ten, khoa, mau) => `<button type="button" class="nut-ico" data-cgn-${a}="${esc(id)}" aria-label="${esc(ten)}" title="${esc(ten)}"${khoa ? ' disabled' : ''}>${cgnI(ic, mau || 'var(--phu)', 18)}</button>`;
function cgnHang(r) {
  const n = CGN_NHOM[r.nhom] || CGN_NHOM.c, ten = esc(r.ten_hienthi), khoa = !cgnDuocGoc(r), id = r.lonap_id;
  if (CGN.gon) return `<div class="cgn-l" data-cgn-hang="${esc(id)}"><div class="d">${cgnTep(r)}<div><span class="ten" title="${ten}">${ten}</span><div class="m">${esc(n.ten)} · ${cgnCo(r.co_byte)} · ${cgnLuc(r.tao_luc)}</div><div class="m dr">${cgnDr(r.trangthai_day)}</div></div><button type="button" class="nut-ico" data-cgn-ba="${esc(id)}" aria-label="${esc(CHU_CGN.thaotac)}" title="${esc(CHU_CGN.thaotac)}" aria-haspopup="menu">${cgnI('ellipsis', 'var(--phu)', 18)}</button></div></div>`;
  return `<tr data-cgn-hang="${esc(id)}"><td><div class="cgn-ten">${cgnTep(r)}<div><span title="${ten}">${ten}</span><em>${esc(n.ten)} · ${cgnCo(r.co_byte)}</em></div></div></td><td class="hai">${cgnLuc(r.tao_luc)}<span title="${esc(r.nguoi || '')}">${esc(r.nguoi || '')}</span></td><td>${cgnDr(r.trangthai_day)}</td><td class="tac"><span class="bmv-tac">`
    + cgnNut('hoi', id, 'bot-message-square', CHU_CGN.hoi, khoa, 'var(--xanh-chu)') + cgnNut('xem', id, 'eye', CHU_CGN.xem) + cgnNut('goc', id, 'file-down', CHU_CGN.goc, khoa) + '</span></td></tr>'; }
function cgnVeDs() {
  const e = $('#cgn-ds'); if (!e || !CGN.d) return; const cu = e.querySelector('.bmv-cuon'), c = cu ? cu.scrollTop : 0, n = document.activeElement;
  const k = n && e.contains(n) ? ['hoi', 'xem', 'goc', 'ba'].map(a => ['data-cgn-' + a, n.getAttribute('data-cgn-' + a)]).find(x => x[1]) : null;
  if (!CGN.ds.length) { e.innerHTML = `<div class="bmv-rong"><div class="bmv-vong">${cgnI('file-stack', 'var(--xanh-chu)', 28)}</div><div class="t16 b7">${esc(CHU_CGN.rong)}</div>${cgnDaNoi() && !CGN.nhom ? `<div class="phu">${esc(S.xem === 'mb' ? CHU_CGN.rongMb : CHU_CGN.rongPhu)}</div>` : ''}</div>`; return; }
  const h = CGN.ds.map(cgnHang).join(''), w = $('#p04').classList.contains('hep') ? [108, 136] : [124, 148];
  e.innerHTML = '<div class="bmv-cuon">' + (CGN.gon ? h + (CGN.het ? '' : `<div class="cgn-them" data-cgn-tai>${esc(CHU_CGN.them)}</div>`)
    : `<table class="bmv-bg"><colgroup><col><col style="width:${w[0]}px"><col style="width:${w[1]}px"><col style="width:120px"></colgroup><thead><tr><th>${esc(CHU_CGN.cTep)}</th><th>${esc(CHU_CGN.cLuc)}</th><th>${esc(CHU_CGN.cDrive)}</th><th></th></tr></thead><tbody>${h}${CGN.het ? '' : `<tr data-cgn-tai><td colspan="4" class="tai">${esc(CHU_CGN.them)}</td></tr>`}</tbody></table>`) + '</div>';
  const v = e.querySelector('.bmv-cuon'); v.scrollTop = c; const mep = () => v.classList.toggle('mep-d', S.xem !== 'mb' && v.scrollTop + v.clientHeight < v.scrollHeight - 1); v.onscroll = mep; mep();
  if (k) { const b = e.querySelector('[' + k[0] + '="' + CSS.escape(k[1]) + '"]'); if (b) b.focus({preventScroll: true}); }
  cgnTheoDoi(); }
function cgnTheoDoi() {
  if (CGN.quan) CGN.quan.disconnect(); const t = $('#cgn-ds [data-cgn-tai]'); if (!t || typeof IntersectionObserver === 'undefined') return;
  CGN.quan = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) cgnThemTrang(); }, {root: S.xem === 'mb' ? null : $('#cgn-ds .bmv-cuon')}); CGN.quan.observe(t); }
function cgnCaoMan() {   // trang cao tới đáy vùng cuộn, danh sách cuộn bên trong (máy tính); điện thoại cuộn cả trang – như bmcCao
  const p = $('#p04'); if (!p || p.hidden) return; p.style.height = p.style.minHeight = ''; if (S.xem === 'mb') return;
  let vc = p.parentElement; while (vc && vc !== document.body) { const o = getComputedStyle(vc).overflowY; if (o === 'auto' || o === 'scroll') break; vc = vc.parentElement; }
  const r = vc && vc !== document.body ? vc.getBoundingClientRect() : null, day = r ? r['top'] + vc.clientTop + vc.clientHeight - parseFloat(getComputedStyle(vc).paddingBottom) : innerHeight;
  p.style[CGN.mot ? 'minHeight' : 'height'] = Math.max(day - p.getBoundingClientRect()['top'], CGN.mot ? 760 : 480) + 'px'; const c = $('#cgn-ds .bmv-cuon'); if (c && c.onscroll) c.onscroll(); }
// ---- nạp tệp: thân yêu cầu = byte tệp, đầu báo x-ten-tep, 02 tệp cùng lúc
function cgnNhan(ds) {
  if (!ds.length || !cgnDaNoi()) return;
  if (!CGN.nap.some(t => t.tt === 'cho' || t.tt === 'tai')) CGN.nap = CGN.nap.filter(t => t.tt !== 'luu' && t.tt !== 'trung').map(t => ({...t, me: false}));   // lượt chọn mới: bỏ dòng đã xong
  ds.forEach(f => { const t = {so: ++CGN.so, f, ten: f.name || 'tep', nn: 0, tt: 'cho', me: true}; if (f.size > CGN_TOIDA) { t.tt = 'loi'; t.cau = 'quaLon'; } CGN.nap.push(t); });
  cgnVeNap(); cgnChay(); }
function cgnChay() { let n = CGN.nap.filter(t => t.tt === 'tai').length; for (const t of CGN.nap) { if (n >= CGN_SONG) break; if (t.tt === 'cho') { n++; cgnTaiLen(t); } } }
function cgnTaiLen(t) {
  t.tt = 'tai'; t.nn = 0; t.cau = null; cgnVeNap(); const x = new XMLHttpRequest(); let lan = 0;
  x.open('POST', '/api/congnap/tep'); x.setRequestHeader('X-IGM360', '1'); x.setRequestHeader('x-ten-tep', encodeURIComponent(t.ten));
  if (x.upload) x.upload.onprogress = e => { if (!e.lengthComputable) return; const b = Date.now(); if (b - lan < 250) return; lan = b; t.nn = Math.min(99, Math.floor(e.loaded * 100 / Math.max(1, e.total))); cgnVeDong(t); };
  const xong = (tt, cau) => { t.tt = tt; t.cau = cau || null; if (tt === 'luu' || tt === 'trung') t.f = null; cgnVeNap(); cgnChay(); };
  x.onload = () => { let d = null; try { d = JSON.parse(x.responseText); } catch (e) { d = null; }
    if (x.status === 200 && d && d.lonap_id) { t.lo = d.lonap_id; t.nhom = d.nhom; t.luc = d.tao_luc || null; t.cu = d.lo_cu || null; CGN.cho = 3000;
      xong(d.trung && d.trangthai_day === 'da_day' ? 'trung' : d.trangthai_day === 'cho_day' ? 'day' : d.trangthai_day === 'loi' ? 'loiday' : 'luu'); napCgn(); return; }
    if (x.status === 401 && S.g !== '01') { S.g = '01'; S.dn = 'hethan'; ve(); }
    const ma = ((d || {}).detail || {}).loi; xong('loi', ma === 'qua_lon' ? 'quaLon' : ma === 'het_cho' ? 'hetCho' : null);
    if (ma === 'chua_noi_drive' && CGN.d) { CGN.d.drive = false; veCgn(); } };
  x.onerror = () => xong('loi'); x.send(t.f); }
// ---- menu ⋯ ở dòng gọn
function cgnMenu(nut) {
  const r = cgnLo(nut.dataset.cgnBa); if (!r) return; const goc = S.xem === 'mb' ? $('#app') : $('#khung'); let e = $('#tha-cgn');
  if (!e || e.parentElement !== goc) { if (e) e.remove(); goc.insertAdjacentHTML('beforeend', '<div class="tha ht-menu cgn-menu" id="tha-cgn" hidden></div>'); e = $('#tha-cgn'); }
  const dang = !e.hidden && e.dataset.lo === r.lonap_id; dongTha(); if (dang) return; e.dataset.lo = r.lonap_id; const khoa = !cgnDuocGoc(r);
  const m = (a, ic, c, k) => `<button type="button" class="tha-muc" role="menuitem" data-cgn-${a}="${esc(r.lonap_id)}"${k ? ' disabled' : ''}>${cgnI(ic, 'var(--chu)', 18)}<span>${esc(c)}</span></button>`;
  e.innerHTML = `<div class="ht-menu-ds" role="menu" aria-label="${esc(CHU_CGN.thaotac)}">${m('hoi', 'bot-message-square', CHU_CGN.hoi, khoa)}${m('xem', 'eye', CHU_CGN.xem)}${m('goc', 'file-down', CHU_CGN.goc, khoa)}</div>`; e.hidden = false;
  const v = p14ViTri(nut.getBoundingClientRect(), innerWidth, innerHeight, e.offsetWidth, e.offsetHeight); Object.assign(e.style, {position: 'fixed', right: 'auto', left: v['left'] + 'px', top: v['top'] + 'px', zIndex: 70});
  const b = e.querySelector('button:not([disabled])'); if (b) b.focus(); }
const cgnLo = id => CGN.ds.find(r => r.lonap_id === id) || (CGN.xem && CGN.xem.r.lonap_id === id ? CGN.xem.r : null);
// ---- xem trước
function cgnHop(r, rong, than) {
  let l = $('#cgn-lop'); if (!l) { const cha = ($('#h-xacnhan') || {}).parentElement || document.body; cha.insertAdjacentHTML('beforeend', '<div class="lop" id="cgn-lop" hidden></div>'); l = $('#cgn-lop'); }
  const khoa = !cgnDuocGoc(r) ? ' disabled' : '', id = esc(r.lonap_id), ten = esc(r.ten_hienthi), mo_ = l.hidden;
  l.innerHTML = `<div class="hop cgn-hop${rong ? ' rong' : ''}" role="dialog" aria-modal="true" aria-labelledby="cgn-hop-ten"><div class="hop-dau">${cgnTep(r)}<b class="f1 t16" id="cgn-hop-ten" title="${ten}">${ten}</b><button type="button" class="nut-ico" aria-label="${esc(CHU_CGN.dong)}" data-dong>${cgnI('x', 'var(--phu)')}</button></div><div class="hop-than">${than}</div>`
    + `<div class="hop-chan"><button type="button" class="btn btn-phu" data-cgn-goc="${id}"${khoa}>${cgnI('file-down', 'var(--chu)')}${esc(CHU_CGN.goc)}</button><button type="button" class="btn btn-chinh" data-cgn-hoi="${id}"${khoa}>${cgnI('bot-message-square', 'var(--chu-tren-nut)')}${esc(CHU_CGN.hoi)}</button></div></div>`;
  if (mo_) mo('cgn-lop'); const b = l.querySelector('[data-dong]'); if (b) b.focus({preventScroll: true}); }
function cgnBang(r, kq) {   // thông tin tệp; trạng thái Drive "chưa đẩy được" ghi đủ câu
  const ds = [['nhom', esc((CGN_NHOM[r.nhom] || CGN_NHOM.c).ten)], ['loai', esc(cgnCum((kq || {}).loai_byte || r.loai_byte || ''))], ['co', r.co_byte == null ? '' : cgnCo(r.co_byte)], ['soTrang', kq && kq.so_trang ? esc(soVN(kq.so_trang)) : ''],
    ['cLuc', r.tao_luc ? ngay(r.tao_luc) + ' ' + gio(r.tao_luc) : ''], ['nguoi', esc(r.nguoi || '')], ['cDrive', r.trangthai_day === 'loi' ? `<span class="cgn-chualuu">${esc(CHU_CGN.dLoiCau)}</span>` : cgnDr(r.trangthai_day)]];
  return `<dl class="cgn-tt">${ds.filter(x => x[1]).map(([k, v]) => `<dt>${esc(CHU_CGN[k])}</dt><dd>${v}</dd>`).join('')}</dl>`; }
const cgnBaoLoi = (r, cau_) => `<div class="cgn-hong" role="alert">${cgnI('circle-alert', 'var(--canh)', 18)}<span>${esc(cau_)}</span></div>` + cgnBang(r);
async function cgnXem(r) {
  const x = CGN.xem = {r, kq: null, i: 0}; if (r.trangthai_day !== 'da_day') { cgnHop(r, false, cgnBang(r)); return; }   // chưa có bản gốc trên Drive: chỉ có thông tin tệp
  const mo_ = () => CGN.xem === x && $('#cgn-lop') && !$('#cgn-lop').hidden;
  cgnHop(r, r.nhom === 'a', `<div class="cgn-cho" role="status" aria-busy="true" aria-label="${esc(CHU_CGN.xem)}">${cgnI('loader', 'var(--phu)', 24)}</div>`);
  let kq; try { kq = await api('/congnap/lo/' + encodeURIComponent(r.lonap_id) + '/xemtruoc'); }
  catch (e) { if (!mo_()) return; if (e.status === 401) { dongHop(); return; } cgnHop(r, false, cgnBaoLoi(r, bmcChu(CHU_CGN.loiDrive, {ten: r.ten_hienthi}))); return; }
  if (!mo_()) return; x.kq = kq;
  if (kq.nhom !== 'a') { cgnHop(r, false, cgnBang(r, kq)); return; }
  if (kq.loi_tep || !(kq.sheet || []).length) { cgnHop(r, false, cgnBaoLoi(r, (kq.loi_tep ? cgnCum(kq.loi_tep) + ' ' : '') + CHU_CGN.gocDu)); return; }
  cgnHop(r, true, '<div class="cgn-xem" id="cgn-xem"></div>'); cgnVeXem(); }
const cgnChuO = v => { const m = /^(\d{4})-(\d\d)-(\d\d)( \d\d:\d\d:\d\d)?$/.exec(v); return m ? m[3] + '/' + m[2] + '/' + m[1] + (m[4] || '') : v; };   // ngày máy chủ trả YYYY-MM-DD
const cgnTenCot = i => { let s = ''; for (let n = i + 1; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; };
function cgnVeXem() {
  const e = $('#cgn-xem'), {kq, i} = CGN.xem; if (!e) return; const ds = kq.sheet, s = ds[i], loi = ds.flatMap(t => t.loi.map(x => [t.ten, x])), so = ds.reduce((a, t) => a + t.so_loi, 0);
  const n = s.hang.length, dai = s.hang.reduce((a, h) => Math.max(a, h.length), 0), cot = Array.from({length: dai}, (_, c) => c);
  const hong = new Set(s.loi.map(x => x.hang + '_' + x.cot)), laSo = cot.map(c => {   // cột số canh phải; ô lỗi (#REF!…) không làm đổi kiểu cột
    const v = s.hang.map((h, k) => k && !hong.has(s.so_hang[k] + '_' + cgnTenCot(c)) ? h[c] : '').filter(Boolean); return v.length > 0 && v.every(x => /^-?\d{1,12}([.,]\d+)?$/.test(x)); });
  const cu = e.querySelector('.cgn-tab'), cuon = cu ? cu.scrollLeft : 0, nhieu = ds.length > 8;
  e.innerHTML = `<div class="cgn-sh"><div class="cgn-tab${nhieu ? ' nh' : ''}" role="tablist" aria-label="${esc(CHU_CGN.trangTinh)}">${ds.map((t, k) => `<button type="button" class="chip${k === i ? ' on' : ''}" role="tab" aria-selected="${k === i}" data-cgn-sheet="${k}">${esc(t.ten).replace(/ /g, '\u00a0')}</button>`).join('')}</div>${n ? `<span class="phu${nhieu ? ' nh' : ''}">${cgnD('hangDau', {n: s.cat_xem || n < 20 ? hai(n) : 20})}</span>` : ''}</div>`
    + (kq.cat_xem ? `<div class="cgn-cat" role="status">${cgnI('info', 'var(--xanh-chu)')}<span>${cgnD('cat', {so: kq.tong_sheet > ds.length ? cgnCum(bmcChu(CHU_CGN.catSo, {n: ds.length, tong: kq.tong_sheet})) : ''})}</span></div>` : '')
    + `<div class="cgn-xb" tabindex="0">${n ? `<table class="bmv-bg"><thead><tr><th class="stt"></th>${cot.map(c => `<th${laSo[c] ? ' class="so"' : ''}>${cgnTenCot(c)}</th>`).join('')}</tr></thead><tbody>${s.hang.map((h, k) => `<tr><td class="stt">${s.so_hang[k]}</td>${cot.map(c => { const v = cgnChuO(h[c] || ''); return `<td class="${laSo[c] ? 'so' : ''}${hong.has(s.so_hang[k] + '_' + cgnTenCot(c)) ? ' loi' : ''}"${v.length > 40 ? ' title="' + esc(v) + '"' : ''}>${esc(v)}</td>`; }).join('')}</tr>`).join('')}</tbody></table>` : `<div class="bmv-rong"><div class="phu">${esc(CHU_CGN.trangTrong)}</div></div>`}</div>`
    + (s.loi_trang && n ? `<div class="cgn-cat duoi" role="status">${cgnI('info', 'var(--xanh-chu)')}<span>${esc(CHU_CGN.trangTrong)}</span></div>` : '')   // trang tính đọc dở vì lỗi riêng: còn hàng thì vẫn hiện, kèm câu nhắc
    + (so ? `<div class="cgn-ldau">${cgnI('circle-alert', 'var(--canh)')}${esc(CHU_CGN.oLoi)}\u00a0·\u00a0${so < 10 ? hai(so) : esc(soVN(so))}</div><div class="cgn-loi" tabindex="0"><table class="bmv-bg"><thead><tr><th>${esc(CHU_CGN.trangTinh)}</th><th>${esc(CHU_CGN.hang)}</th><th>${esc(CHU_CGN.cot)}</th><th>${esc(CHU_CGN.lyDo)}</th></tr></thead><tbody>${loi.map(([t, x]) => `<tr><td>${esc(t)}</td><td>${esc(x.hang)}</td><td>${esc(x.cot || '—')}</td><td class="ly">${esc(CHU_CGN.lydo[x.lydo] || '')}</td></tr>`).join('')}</tbody></table></div>` : '');
  const tab = e.querySelector('.cgn-tab'); tab.scrollLeft = cuon; }
// ---- tải bản gốc · hỏi AI
async function cgnGoc(r, nut) {
  if (nut) nut.disabled = true;
  try { const k = await fetch('/api/congnap/lo/' + encodeURIComponent(r.lonap_id) + '/tai', {credentials: 'same-origin', headers: {'X-IGM360': '1'}}); if (!k.ok) throw new Error('tai');
    const u = URL.createObjectURL(await k.blob()), a = document.createElement('a'); a.href = u; a.download = r.ten_hienthi || ''; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); }
  catch (e) { bao(bmcChu(CHU_CGN.loiDrive, {ten: r.ten_hienthi}), 'loi'); }
  if (nut && nut.isConnected) nut.disabled = !cgnDuocGoc(r); }
async function cgnHoi(r, nut) {   // QĐ891: mở cuộc mới, tệp đã kèm ở ô nhập; không tự gửi câu hỏi
  if (nut) nut.disabled = true; let t;
  try { t = await api('/congnap/lo/' + encodeURIComponent(r.lonap_id) + '/hoi_ai', {}); }
  catch (e) { if (nut && nut.isConnected) nut.disabled = !cgnDuocGoc(r); if (e.status !== 401) bao(bmcChu(CHU_CGN.loiDrive, {ten: r.ten_hienthi}), 'loi'); return; }
  dongHop(); dongTha(); S.trang = '08'; ve(); await napTroChuyen(); const m = $('[data-tc-moi]'); if (m) m.click();
  TK.ds = TK.ds.filter(x => x.ma !== t.ma_tep).concat({so: ++TK.so, f: null, ten: t.ten, co: t.co, nn: 100, ma: t.ma_tep, can_mk: !!t.can_mk, loi: false, xhr: null, xong: Promise.resolve()}); tkVe();
  const o = $('#tc-o'); if (o) o.focus(); }
async function nutCgn(t, d) {
  if ('cgnChon' in d) { const i = $('#cgn-chon'); if (i) i.click(); return true; }
  if ('cgnNhom' in d) { CGN.nhom = CGN.nhom === d.cgnNhom ? '' : d.cgnNhom; cgnVeO(); const c = $('#cgn-ds .bmv-cuon'); if (c) c.scrollTop = 0; await napCgn(); return true; }
  if (d.cgnLai) { const x = CGN.nap.find(y => y.so === +d.cgnLai); if (x && x.f) { x.tt = 'cho'; x.nn = 0; x.me = true; cgnVeNap(); cgnChay(); } return true; }
  if (d.cgnCu) { const x = CGN.nap.find(y => y.so === +d.cgnCu); const r = x && (cgnLo(x.lo) || x.cu); if (r) await cgnXem(r); return true; }
  if (d.cgnBa) { cgnMenu(t); return true; }
  if (d.cgnSheet) { CGN.xem.i = +d.cgnSheet; cgnVeXem(); const b = $('#cgn-xem [data-cgn-sheet="' + d.cgnSheet + '"]'); if (b) b.focus({preventScroll: true}); return true; }
  const id = d.cgnHoi || d.cgnXem || d.cgnGoc, r = id && cgnLo(id); if (!r) return !!id;
  dongTha(); if (d.cgnXem) await cgnXem(r); else if (d.cgnGoc) await cgnGoc(r, t); else await cgnHoi(r, t); return true; }
document.addEventListener('click', ev => { const e = ev.target; if (S.trang === '04' && e.closest && e.closest('#p04 .cgn-tha.chon') && !e.closest('button')) { const i = $('#cgn-chon'); if (i) i.click(); } });   // bấm cả vùng
document.addEventListener('keydown', ev => {   // menu ⋯: mũi tên, Esc trả con trỏ về nút; trang tính: mũi tên trái, phải
  const m = $('#tha-cgn');
  if (m && !m.hidden) { const ds = [...m.querySelectorAll('button:not([disabled])')], i = ds.indexOf(document.activeElement), k = {ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: ds.length - 1}[ev.key];
    if (k !== undefined) { ev.preventDefault(); ds[(k + ds.length) % ds.length].focus(); } else if (ev.key === 'Escape') { const b = $('#cgn-ds [data-cgn-ba="' + CSS.escape(m.dataset.lo) + '"]'); setTimeout(() => { if (b && b.isConnected) b.focus(); }, 0); } else if (ev.key === 'Tab') dongTha(); return; }
  const n = ev.target && ev.target.closest && ev.target.closest('#cgn-xem [data-cgn-sheet]'), b = n && {ArrowRight: 1, ArrowLeft: -1}[ev.key]; if (!b) return; ev.preventDefault(); const k = (CGN.xem.i + b + CGN.xem.kq.sheet.length) % CGN.xem.kq.sheet.length;
  CGN.xem.i = k; cgnVeXem(); const c = $('#cgn-xem [data-cgn-sheet="' + k + '"]'); if (c) { c.focus({preventScroll: true}); c.scrollIntoView({block: 'nearest', inline: 'nearest'}); } });
const cgnCoTep = ev => S.trang === '04' && S.g !== '01' && !!ev.dataTransfer && [...(ev.dataTransfer.types || [])].includes('Files');
const cgnKeo = n => { const cu = CGN.keo > 0; CGN.keo = Math.max(0, n); if (cu !== CGN.keo > 0 && cgnDaNoi()) cgnVeVung(); };
window.addEventListener('dragenter', ev => { if (!cgnCoTep(ev)) return; ev.preventDefault(); cgnKeo(CGN.keo + 1); });
window.addEventListener('dragover', ev => { if (!cgnCoTep(ev)) return; ev.preventDefault(); ev.dataTransfer.dropEffect = cgnDaNoi() ? 'copy' : 'none'; });
window.addEventListener('dragleave', ev => { if (cgnCoTep(ev)) cgnKeo(CGN.keo - 1); });
window.addEventListener('drop', ev => { if (!cgnCoTep(ev)) return; ev.preventDefault(); cgnKeo(0); cgnNhan([...(ev.dataTransfer.files || [])]); });
addEventListener('resize', () => { if (S.trang === '04') { clearTimeout(CGN.rs); CGN.rs = setTimeout(veCgn, 150); } });
// </CGN>


document.addEventListener('visibilitychange', () => { if (!document.hidden) nguoiHoi(); });
window.addEventListener('focus', () => { nguoiHoi(); });
window.addEventListener('online', () => { nguoiHoi(); });
if (typeof BroadcastChannel === 'function') { NGUOI.kenh = new BroadcastChannel('igm360_nguoi'); NGUOI.kenh.onmessage = () => { nguoiHoi(true); }; }
onGan();
ve();
api('/toi').then(vaoPhanMem).catch(() => { S.g = '01'; ve(); });
