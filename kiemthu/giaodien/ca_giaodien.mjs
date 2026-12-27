// Tệp ca đo giao diện 0.10.1 (M01–M12) + 0.11.0 M14 (màn 27), M28 (màn 27 gợi ý sửa P12), M15 (dòng nhắc Q26 màn Thông số), M22 (tin xin duyệt, chip tệp AI tạo), M23, M24 (màn 13 Thứ tự dùng), M27 (khung xem + đường ngăn), M29 (P13 dòng báo đã tóm, hộp bản tóm, công tắc tự tóm) – bản chạy trên máy GitHub (QĐ683), cùng nội dung bộ đo tự kiểm trên máy (Cửa 0, QĐ681).
// cách chèn học từ CDO sc_chatdai.mjs / sau.js (mauChat, dongMau). Mã chạy ở trang không dùng dấu gạch ngược.
// Chọn bài: biến BAI = "M01,M02,M03" (mặc định cả 03); KHO = "1920,1440,1280,1024,390".
const BAI = (process.env.BAI || 'M01,M02,M03').split(',');
const KHO_CHON = (process.env.KHO || '1920,1440,1280,1024,390').split(',').map(Number);
const KHO = [[1920, 1080, false], [1440, 900, false], [1366, 768, false], [1280, 800, false], [1024, 768, false], [390, 844, true],
  [1020, 768, false], [1019, 768, false], [360, 780, true], [414, 896, true]]   // SUA-GH317: 1020 / 1019 quanh ngưỡng trần cột T10-02 – chỉ chạy khi lượt chọn (KHO)
  .filter(k => KHO_CHON.includes(k[0]));
const CHEDO = process.env.CHEDO || 'sang';
const MAN = (process.env.MAN || '03,04,05,06,07,08,09,10,11,12,13,14,15').split(',');

// Mở màn bằng bấm mục menu như người dùng
const MO = (t, xoa = true) => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  if ('${t}' === '08' && ${xoa}) { try { localStorage.removeItem('igm360_tc_cot'); localStorage.removeItem('igm360_tc_thu'); } catch (e) {} }   // khóa nhớ cột có thể còn sót do Edge bị tắt cưỡng bức trước khi ghi xuống đĩa
  const c = [...document.querySelectorAll('[data-trang="${t}"]')].find(e => e.offsetParent !== null) || document.querySelector('[data-trang="${t}"]');
  if (c) { c.click(); await ngu(1500); } })()`;
// 0.11.0 P14 (QĐ448 TC_menu_390; CPO C5B-GITHUB-DO-TL): điện thoại đã có cuộc → vào trang 08 là màn danh sách; bấm "Trò chuyện mới" như người dùng để sang màn cuộc
const VAO_CUOC_08 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); const p = document.getElementById('p08');
  if (!p || !p.classList.contains('ds-mb')) return; const n = [...p.querySelectorAll('[data-tc-moi]')].find(e => e.offsetParent !== null);
  if (n) { n.click(); await ngu(800); } })()`;

// Chèn dữ liệu dài: 60 dòng vào thân trang (màn 09 vào khối cuộn trong), 40 đoạn tin vào vùng tin màn 08
const CHEN = t => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const p = document.getElementById('p${t}'); if (!p) return;
  if ('${t}' === '08') { const th = p.querySelector('.tc-than'); const d = document.createElement('div'); d.className = 'gia-dai';
    for (let i = 1; i <= 40; i++) { const e = document.createElement('p'); e.textContent = 'Đoạn thử ' + i + ' – dữ liệu giả chèn trong trình duyệt đo, không phải dữ liệu thật.'; d.appendChild(e); }
    th.appendChild(d); const ds = p.querySelector('#ds-ht'); if (ds) for (let i = 1; i <= 30; i++) { const e = document.createElement('div'); e.className = 'gia-dai'; e.textContent = 'Hội thoại mẫu ' + i; ds.appendChild(e); } }
  else { const dich = (('${t}' === '09') && p.querySelector('.cd-than')) || p; const d = document.createElement('div'); d.className = 'gia-dai';
    for (let i = 1; i <= 60; i++) { const e = document.createElement('p'); e.textContent = 'Dòng mẫu ' + i + ' – dữ liệu giả chèn trong trình duyệt đo.'; d.appendChild(e); }
    dich.appendChild(d); }
  await ngu(300); })()`;

// Công cụ đo dùng chung (đặt vào trang)
const CONG_CU = `const vis = e => { if (!e) return false; const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && (e.offsetParent !== null || s.position === 'fixed'); };
  const R = e => { const b = e.getBoundingClientRect(); return [Math.round(b.left * 2) / 2, Math.round(b['top'] * 2) / 2, Math.round(b.width * 2) / 2, Math.round(b.height * 2) / 2]; };
  const ten = e => (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(' ').slice(0, 2).join('.') : e.tagName.toLowerCase()) + ':' + ((e.innerText || e.getAttribute('aria-label') || '').trim().replace(/ +/g, ' ').slice(0, 24));
  const cuonDuoc = () => [...document.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 2 && vis(e); });`;

// M01: phần tử bấm được + chữ lá đang hiện, từng cặp không lồng nhau giao > 1 px
const DO_M01 = `(() => { ${CONG_CU}
  const bam = [...document.querySelectorAll('button, a, input, select, textarea, [role=button], [data-trang]')].filter(vis)
    .filter(e => !e.closest('.tha:not([hidden]), .lop, [hidden]') && !e.classList.contains('bao'));
  const la = [...document.querySelectorAll('#khung *')].filter(e => vis(e) && e.children.length === 0 && (e.innerText || '').trim() && !bam.some(b => b.contains(e)));
  // chữ lá: hộp của CHÍNH dòng chữ (Range) cắt theo khung phần tử – chữ bị cắt "…" chỉ tính phần hiện (QA giữ; chữ bị cắt do M05 bắt)
  // SUA-M01-CUON (CPO 06/12/2026 QĐ723; QĐ424, QĐ681 (4); QA XAC-M01C, XAC-M01C-2): so phần HIỆN THẬT = hộp cắt theo khung mọi tổ tiên có
  // overflow khác visible (dừng ở phần tử fixed – thoát khung cuộn; không xét body / html) và theo cửa sổ → phần tử đã cuộn khỏi khung không
  // tính. loDuoc (miễn trừ thanh fixed / sticky) giữ hộp chưa cắt (hop0) như cũ
  const KHUNG = new Map(); const khung = e => { if (KHUNG.has(e)) return KHUNG.get(e); let L = 0, T = 0, P = innerWidth, D = innerHeight;
    for (let x = e; x && x !== document.body && x !== document.documentElement; x = x.parentElement) { const s = getComputedStyle(x);
      if (x !== e && (s.overflowX !== 'visible' || s.overflowY !== 'visible')) { const k = x.getBoundingClientRect(), l = k.left + x.clientLeft, t = k['top'] + x.clientTop;
        L = Math.max(L, l); T = Math.max(T, t); P = Math.min(P, l + x.clientWidth); D = Math.min(D, t + x.clientHeight); }
      if (s.position === 'fixed') break; }
    const v = {L, T, P, D}; KHUNG.set(e, v); return v; };
  const catK = (e, r) => { const v = khung(e), L = Math.max(r.left, v.L), T = Math.max(r['top'], v.T), P = Math.min(r.right, v.P), D = Math.min(r.bottom, v.D);
    return {left: L, top: T, right: P, bottom: D, width: Math.max(0, P - L), height: Math.max(0, D - T)}; };
  const hop0 = e => { const k = e.getBoundingClientRect(); if (!la.includes(e)) return k; const g = document.createRange(); g.selectNodeContents(e); const r = g.getBoundingClientRect();
    const s = getComputedStyle(e); if (s.overflowX === 'visible') return r; const L = Math.max(r.left, k.left), T = Math.max(r['top'], k['top']);
    return {left: L, top: T, right: Math.min(r.right, k.right), bottom: Math.min(r.bottom, k.bottom), width: Math.max(0, Math.min(r.right, k.right) - L)}; };
  const hop = e => catK(e, hop0(e));
  // thanh cố định / dính (QA SOAT-BODO-P1, P2): (i) cặp cả 02 bên thuộc thanh (kể cả 02 thanh khác nhau) vẫn so;
  // (ii) [thanh] × [nội dung]: chỉ bỏ qua khi vùng cuộn GẦN NHẤT chứa nội dung còn đủ LƯỢNG cuộn để kéo nó ra khỏi thanh:
  //      thanh dưới: scrollHeight − scrollTop − clientHeight ≥ r.bottom − rb['top']; thanh trên: scrollTop ≥ rb.bottom − r['top']
  // SUA-M01-CUON (CPO 14:39 QĐ723; QĐ767 điện thoại mọi trang trừ #p08 nội dung chừa lề phải ≥ 38, QĐ424): linh vật nổi (#lvn, fixed) ở điện thoại
  // KHÔNG được miễn trừ như thanh – cặp linh vật × nội dung luôn so
  const MB = !!document.querySelector('#app.mb');
  const noi = e => { for (let x = e; x && x !== document.body; x = x.parentElement) { if (MB && x.id === 'lvn') return null; const ps = getComputedStyle(x).position; if (ps === 'fixed' || ps === 'sticky') return x; } return null; };
  const vungGan = e => { for (let x = e.parentElement; x && x !== document.body && x !== document.documentElement; x = x.parentElement) {
      if (/(auto|scroll)/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 2) return x; } return document.scrollingElement; };
  const loDuoc = (e, thanh) => { const v = vungGan(e), r = hop0(e), rb = thanh.getBoundingClientRect();
    const ch = v === document.scrollingElement ? innerHeight : v.clientHeight;
    return rb['top'] > innerHeight / 2 ? v.scrollHeight - v.scrollTop - ch >= r.bottom - rb['top'] : v.scrollTop >= rb.bottom - r['top']; };
  const boQua = (a, b) => { const na = noi(a), nb = noi(b); if (!na === !nb) return false; return na ? loDuoc(b, na) : loDuoc(a, nb); };
  const ds = [...bam, ...la].filter(e => { const r = hop(e); return r.width > 0 && r.height > 0 && r.bottom > 0 && r['top'] < innerHeight && r.right > 0 && r.left < innerWidth; });
  // DUNG-P13 B (CPO 06/12/2026, QĐ723; QĐ424): chữ lá so theo TỪNG DÒNG (Range.getClientRects, mỗi dòng cắt theo khung như hop khi
  // overflowX khác visible) – hộp bao câu nhiều dòng trải cả bề ngang mọi dòng nên chữ đứng sau ở khoảng trống dòng cuối bị tính đè dù
  // không chồng (v704.js 317 màn 13). Nút: 01 hộp như cũ; lọc khung nhìn (ds), loDuoc vẫn dùng hộp bao (hop); so_de đếm theo cặp phần tử
  const dong = e => { if (!la.includes(e)) return [catK(e, e.getBoundingClientRect())]; const k = e.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(e);
    const cat = getComputedStyle(e).overflowX !== 'visible';
    const r = [...g.getClientRects()].map(x => cat ? {left: Math.max(x.left, k.left), top: Math.max(x['top'], k['top']), right: Math.min(x.right, k.right), bottom: Math.min(x.bottom, k.bottom)} : x)
      .map(x => catK(e, x)).filter(x => x.right - x.left > 0 && x.bottom - x['top'] > 0);
    return r.length ? r : [hop(e)]; };
  const DONG = new Map(ds.map(e => [e, dong(e)]));
  const de = [];
  for (let i = 0; i < ds.length; i++) for (let j = i + 1; j < ds.length; j++) { const a = ds[i], b = ds[j]; if (a.contains(b) || b.contains(a) || boQua(a, b)) continue;
    let w = 0, h = 0; for (const x of DONG.get(a)) for (const y of DONG.get(b)) { const w1 = Math.min(x.right, y.right) - Math.max(x.left, y.left), h1 = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
      if (w1 > 1 && h1 > 1 && w1 * h1 > w * h) { w = w1; h = h1; } }
    if (w > 1 && h > 1) de.push([ten(a), ten(b), Math.round(w) + 'x' + Math.round(h)]); }
  // (iii) elementFromPoint tại tâm mỗi nút trong khung: phần tử trên cùng phải là chính nút (hoặc con của nút)
  const tam = e => { const r = catK(e, e.getBoundingClientRect()); return r.width > 0 && r.height > 0 ? [(r.left + r.right) / 2, (r['top'] + r.bottom) / 2] : null; };   // SUA-M01-CUON
  const che = bam.filter(e => { const c = tam(e); if (!c) return false; const [x, y] = c;
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return false; const t = document.elementFromPoint(x, y); if (!t || t === e || e.contains(t)) return false;
      // (iii) cùng điều kiện (ii): nút nội dung bị thanh che chỉ bỏ qua khi còn đủ lượng cuộn để lộ ra
      const tb = noi(t); if (!tb || noi(e)) return true; return !loDuoc(e, tb); })
    .map(e => { const [x, y] = tam(e); const t = document.elementFromPoint(x, y); return [ten(e), ten(t)]; });
  return {so_de: de.length, de: de.slice(0, 10), so_che: che.length, che: che.slice(0, 10), so_phan_tu: ds.length}; })()`;

// M01C: như M01 nhưng đo ở vị trí cuộn cuối (QA SOAT-BODO-P2 – nút cuối trang dưới thanh tab)
const DO_M01C = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  document.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 2 && /(auto|scroll)/.test(getComputedStyle(e).overflowY)) e.scrollTop = e.scrollHeight; });
  window.scrollTo(0, 99999); await ngu(400); return ${DO_M01}; })()`;

// M02: đầu màn (máy tính) / thanh trên + thanh đáy (điện thoại) đứng yên khi cuộn tới cuối với dữ liệu dài
const DO_M02 = t => `(async () => { ${CONG_CU} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const p = document.getElementById('p${t}'); const dt = document.getElementById('app').classList.contains('mb');
  const moc = dt ? [document.querySelector('.thanh-tren'), document.querySelector('nav.tab-duoi')]
    : [document.querySelector('#dau-man .dau-trang') || (p && p.querySelector('.dau-trang, .tc-dau')), document.querySelector('.vi-tri')];
  const truoc = moc.map(e => vis(e) ? R(e) : null);
  const vung = cuonDuoc().sort((a, b) => b.clientHeight * b.clientWidth - a.clientHeight * a.clientWidth);
  vung.forEach(v => v.scrollTop = v.scrollHeight); window.scrollTo(0, 99999); await ngu(400);
  const sau = moc.map(e => vis(e) ? R(e) : null);
  const lech = truoc.map((a, i) => a && sau[i] ? Math.abs(a[1] - sau[i][1]) : null);
  const cum = document.querySelector('.vi-tri'); const cr = cum && vis(cum) ? cum.getBoundingClientRect() : null;
  return {man: '${t}', vung_cuon: vung.map(v => (v.className || v.tagName).toString().slice(0, 24) + ' ' + v.clientHeight + '/' + v.scrollHeight).slice(0, 3),
    trang_cuon: document.scrollingElement.scrollHeight > innerHeight, truoc, sau, lech, cum_trong_khung: cr ? cr['top'] >= 0 && cr.bottom <= innerHeight : null}; })()`;

// M03: ô nhập + chọn mô hình màn 08 luôn trong khung ở đầu / giữa / cuối vùng tin
const DO_M03 = `(async () => { ${CONG_CU} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const n = document.querySelector('#p08 .tc-nhap'), d = document.querySelector('#p08 .tc-duoi');
  const vung = cuonDuoc().sort((a, b) => b.clientHeight - a.clientHeight); const kq = [];
  for (const vt of [0, 0.5, 1]) { vung.forEach(v => v.scrollTop = (v.scrollHeight - v.clientHeight) * vt); window.scrollTo(0, (document.scrollingElement.scrollHeight - innerHeight) * vt); await ngu(300);
    const a = n.getBoundingClientRect(), b = d.getBoundingClientRect(); const tab = [...document.querySelectorAll('nav.tab-duoi')].find(vis);
    const day = tab ? tab.getBoundingClientRect()['top'] : innerHeight;   // (iv) QA: 390 đáy ô nhập không được thấp hơn mép trên thanh tab
    const kd = document.querySelector('#p08 .tc-day');   // SOAT-GD-0101 (02): đáy khối nhập = mép trên thanh tab, không đổi khi cuộn
    kq.push({vt, nhap: R(n), duoi: R(d), day_khung: Math.round(day), day_khoi: kd ? Math.round(kd.getBoundingClientRect().bottom * 100) / 100 : null, mep_tab: tab ? Math.round(day * 100) / 100 : null, ngoai_px: Math.round(Math.max(0, -a['top'], a.bottom - day, -b['top'], b.bottom - day))}); }
  return {vung_cuon: vung.map(v => (v.className || v.tagName).toString().slice(0, 24) + ' ' + v.clientHeight + '/' + v.scrollHeight).slice(0, 3), kq}; })()`;

// M06: hộp bao (trái, trên, rộng, cao) + tâm dọc các khối cùng hàng giữa các cột (VE0101_13), mô tả đầu màn 01 dòng
const DO_M06 = `(() => { ${CONG_CU}
  const H = q => { const e = [...document.querySelectorAll(q)].find(vis); if (!e) return null; const r = e.getBoundingClientRect(); return {hop: R(e), tam: Math.round((r['top'] + r.height / 2) * 2) / 2}; };
  const mt = [...document.querySelectorAll('#dau-man .dau-trang .phu')].find(vis);
  return {dau_man: H('#dau-man'), dau_trang: H('#dau-man .dau-trang'), cum: H('.vi-tri'), nut_chinh: H('#dau-man .btn-chinh'),
    logo: H('nav.menu .logo'), logo_ke: H('nav.menu .logo-ke'), muc_tc: H('nav.menu [data-trang="08"]'), tc_nhom: H('nav.menu .nhom-nut.giu'), tc_hang: H('#p08 .tc-hang'), tc_dau: H('#p08 .tc-dau'), tc_tim: H('#p08 #tc-tim'), tc_loc: H('#p08 #tc-loc'),
    tc_day: H('#p08 .tc-day'), tc_nhap: H('#p08 .tc-nhap'), chan: H('nav.menu .chan-menu'), he_thong: H('nav.menu [data-nhom-nut="HỆ THỐNG"]'),
    o_go: (() => { const i = document.querySelector('#p08 .tc-nhap input'), k = document.querySelector('#p08 .tc-nhap'); return i && k ? {nen_o_go: getComputedStyle(i).backgroundColor, nen_khoi: getComputedStyle(k).backgroundColor, chu: getComputedStyle(i).color} : null; })(),
    mo_ta: mt ? {mot_dong: mt.getBoundingClientRect().height < 26, cat: mt.scrollWidth > mt.clientWidth, ellipsis: getComputedStyle(mt).textOverflow} : null}; })()`;

// M05 (G04, QA R01, S03; CPO P2-COT): phần tử con vượt mép thẻ chứa (không có lớp cắt ở giữa) · chữ bị cắt KHÔNG có "…" ·
// trang cuộn ngang · vạch màu sát mép trái (QĐ575, công thức QA ca_do02) · tên nhóm thanh trái 13 px (QĐ556), icon nhóm 16 × 16 cùng màu chữ (QĐ674)
const DO_M05 = `(() => { ${CONG_CU}
  const KHOI_CHINH = ['nav.menu', '#dau-man', '.thanh-tren', 'nav.tab-duoi', '.tc-trai', '.tc-giua'];
  const laKhoi = x => { const s = getComputedStyle(x); return (parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderTopLeftRadius) > 0)
      || s.overflowX !== 'visible' || s.overflowY !== 'visible' || KHOI_CHINH.some(q => x.matches(q)); };
  const khoi = e => { for (let x = e.parentElement; x && x !== document.body; x = x.parentElement) if (laKhoi(x)) return x; return null; };
  const cuonDoc = x => /(auto|scroll)/.test(getComputedStyle(x).overflowY);   // khối cuộn dọc: nội dung dài hơn khối theo chiều dọc là bình thường
  const chu = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
  const hien = e => { const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.getClientRects().length > 0 && !e.closest('[hidden]'); };
  // phần tử xét: bấm được, ô nhập, thẻ, nút, mọi khối có lớp cắt (khối bọc tự tràn), chữ lá (gồm thẻ dòng) – không lọc "đang thấy"
  const cac = [...document.querySelectorAll('#khung *')].filter(hien).filter(e => e.matches('button, input, select, textarea, a, .o-nhap, .the, .btn')
      || getComputedStyle(e).overflowX !== 'visible' || (e.children.length === 0 && (e.textContent || '').trim()));
  const vuot = [];
  const chuCat = e => { const r = chu(e), k = e.getBoundingClientRect(), st = getComputedStyle(e); if (st.overflowX === 'visible' || k.width === 0) return r;
    const L = Math.max(r.left, k.left), T = Math.max(r['top'], k['top']), Rr = Math.min(r.right, k.right), B = Math.min(r.bottom, k.bottom); return {left: L, top: T, right: Rr, bottom: B, width: Math.max(0, Rr - L), height: Math.max(0, B - T)}; };   // QA M05b: chữ tự cắt "…"
  for (const e of cac) { const laChu = e.children.length === 0 && !e.matches('button, input, select, textarea, a'); const a = laChu ? chuCat(e) : e.getBoundingClientRect();
    if (a.width === 0 && a.height === 0) continue;
    const c = khoi(e); if (c) { const b = c.getBoundingClientRect(); const ngang = Math.max(b.left - a.left, a.right - b.right);
      const doc = cuonDoc(c) ? 0 : Math.max(b['top'] - a['top'], a.bottom - b.bottom); const d = Math.max(ngang, doc);
      if (d > 0.5) vuot.push([ten(e), ten(c), Math.round(d * 2) / 2, ngang >= doc ? 'ngang' : 'doc']); }
    const w = Math.max(-a.left, a.right - innerWidth); if (w > 0.5) vuot.push([ten(e), 'mép cửa sổ', Math.round(w * 2) / 2, 'ngang']); }
  const la = [...document.querySelectorAll('#khung *')].filter(e => hien(e) && e.children.length === 0 && (e.textContent || '').trim());
  // chữ bị cắt không "…": ngang (khối có lớp cắt, không ellipsis) hoặc dọc (khối cao cố định có lớp cắt); thẻ dòng đo bằng Range so khối gần nhất
  const catKhong = la.filter(e => { const s = getComputedStyle(e); const ngang = e.clientWidth > 0 ? e.scrollWidth > e.clientWidth + 1 && s.overflowX !== 'visible' && !/(auto|scroll)/.test(s.overflowX) && s.textOverflow !== 'ellipsis' : false;
      const doc = e.clientHeight > 0 && e.scrollHeight > e.clientHeight + 1 && s.overflowY === 'hidden';
      let dong = false; if (e.clientWidth === 0) { const c = khoi(e); if (c && getComputedStyle(c).overflowX === 'hidden' && getComputedStyle(c).textOverflow !== 'ellipsis') { const r = chu(e), b = c.getBoundingClientRect(); dong = r.right > b.right + 1 || r.left < b.left - 1; } }
      return ngang || doc || dong; }).map(ten);
  const catCo = la.filter(e => { const s = getComputedStyle(e); return e.scrollWidth > e.clientWidth + 1 && s.textOverflow === 'ellipsis'; }).map(ten);
  const vach = [...document.querySelectorAll('#khung *')].filter(vis).filter(e => { const s = getComputedStyle(e); const bl = parseFloat(s.borderLeftWidth), br = parseFloat(s.borderRightWidth), bt = parseFloat(s.borderTopWidth);
      const sh = s.boxShadow || ''; const q = sh.indexOf('inset') >= 0 ? sh.split('inset')[1].trim().split(' ') : null; const inset = q && parseFloat(q[0]) > 0 && parseFloat(q[1]) === 0;
      return (bl >= 2 && bl > br && bl > bt && s.borderLeftColor !== 'rgba(0, 0, 0, 0)') || inset; }).map(ten);
  const nhom = [...document.querySelectorAll('nav.menu .nhom-nut')].filter(vis).map(b => { const t = b.querySelector('.nhom-ten'), i = b.querySelector('svg.nhom-ic');   // icon nhóm, không lấy mũi tên ˅ (T124-05 S8)
    const ri = i ? i.getBoundingClientRect() : null; const pa = i ? i.querySelector('path, rect, circle, line') : null;
    return {ten: (t ? t.innerText : b.innerText).trim(), co: getComputedStyle(t || b).fontSize, icon: ri ? [Math.round(ri.width), Math.round(ri.height)] : null,
      mau_chu: getComputedStyle(t || b).color, stroke_icon: pa ? getComputedStyle(pa).stroke : null}; });
  return {so_vuot: vuot.length, vuot: vuot.slice(0, 12), so_cat_khong_cham: catKhong.length, cat_khong_cham: catKhong.slice(0, 8), cat_co_cham: catCo.slice(0, 6),
    cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1, so_vach_trai: vach.length, vach: vach.slice(0, 5), nhom}; })()`;
const DO_M05C = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  document.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 2 && /(auto|scroll)/.test(getComputedStyle(e).overflowY)) e.scrollTop = e.scrollHeight; });
  window.scrollTo(0, 99999); await ngu(400); return ${DO_M05}; })()`;

// M10 (CPO P2-COT): cột danh sách với 100 cuộc giả – đáy cột = đáy khung chat, cuộn riêng, thanh cuộn kiểu C (12 px), cuộn danh sách không làm trôi trang
const CHEN_100 = `(async () => { const ds = document.querySelector('#ds-ht'); let h = '';
  for (let i = 1; i <= 100; i++) h += '<button class="ht gia-dai"><span>Hội thoại mẫu ' + i + ' – dữ liệu giả</span></button>';
  ds.insertAdjacentHTML('beforeend', h); await new Promise(r => setTimeout(r, 300)); })()`;
// M04 (0.11.0 P14 T5-06, PD50; S1 + T1 + T4 QA; QĐ448 TC_menu_1440 / 390): hộp nổi trọn cửa sổ – menu ⋯ ở dòng cuối danh sách đang thấy,
// menu con "Chuyển vào thư mục ▸", hộp hỏi xóa; 0 px ngoài cửa sổ, 0 cặp mục giao > 1 px; đóng → 0 phần tử hộp còn hiện, ô nhập 0 px ngoài.
const M04_MO = `const ngu = ms => new Promise(r => setTimeout(r, ms)); const c = document.getElementById('ds-ht'); if (!c) return {loi_man: 'chưa hiện #ds-ht'};
  const v = c.scrollHeight > c.clientHeight ? c : document.scrollingElement; v.scrollTop = v.scrollHeight; await ngu(700);
  const ds = [...c.querySelectorAll('[data-ht-ba]')].filter(e => { const r = e.getBoundingClientRect(); return e.offsetParent && r.bottom <= innerHeight && r.height > 0; });
  const nut = ds[ds.length - 1]; if (!nut) return {loi_man: 'không có nút ⋯ đang thấy'}; nut.click(); await ngu(350); const m = document.getElementById('tha-ht');`;
const M04_DO = `const hop = e => { const r = e.getBoundingClientRect(); return {ngoai: Math.round(Math.max(0, -r.left, -r['top'], r.right - innerWidth, r.bottom - innerHeight) * 10) / 10, w: Math.round(r.width), h: Math.round(r.height)}; };
  const de = e => { const ds = [...e.querySelectorAll('[role^="menuitem"], button')].filter(x => x.offsetParent), d = [];
    for (let i = 0; i < ds.length; i++) for (let j = i + 1; j < ds.length; j++) { if (ds[i].contains(ds[j]) || ds[j].contains(ds[i])) continue; const a = ds[i].getBoundingClientRect(), b = ds[j].getBoundingClientRect();
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a['top'], b['top']) > 1) d.push(i + 'x' + j); } return d; };
  const cao = e => Math.min(999, ...[...e.querySelectorAll('[role^="menuitem"], .btn')].filter(x => x.offsetParent).map(x => Math.round(x.getBoundingClientRect().height)));`;
const DO_M04 = buoc => `(async () => { ${M04_MO} ${M04_DO}
  if (!m || m.hidden) return {loi_man: 'menu ⋯ không mở'};
  if (['chiase', 'dslink', 'thuhoi'].includes(${JSON.stringify(buoc)})) {   // 0.11.0 P15 T6-03 (QĐ448 TC_chiase / TC_dslink / TC_thuhoi)
    const cao15 = e => Math.min(999, ...[...e.querySelectorAll('.btn, .nut-ico, .p15-ico')].filter(x => x.offsetParent).map(x => Math.round(x.getBoundingClientRect().height)));
    const ch = m.querySelector('[data-p14="chiaSe"]'); if (!ch) return {loi_man: 'menu ⋯ không có mục Chia sẻ link'}; ch.click(); await ngu(1500);
    let h = document.querySelector('#h-p15 .hop'); if (!h || !h.offsetParent || !h.querySelector('input.p15-o')) return {loi_man: 'hộp chia sẻ không mở / không có link'};
    if (${JSON.stringify(buoc)} === 'chiase') return {buoc: 'chiase', ...hop(h), de: de(h), cao_muc: cao15(h), tam: false};
    h.querySelector('[data-p15="ds"]').click(); await ngu(1200); h = document.querySelector('#h-p15 .hop');
    if (!h || !h.offsetParent || !h.querySelector('.p15-dong')) return {loi_man: 'Quản lý link không mở / không có dòng'};
    if (${JSON.stringify(buoc)} === 'dslink') return {buoc: 'dslink', ...hop(h), de: de(h), cao_muc: cao15(h), tam: false, so_dong: h.querySelectorAll('.p15-dong').length,
      vach_trai: [...h.querySelectorAll('*')].filter(x => parseFloat(getComputedStyle(x).borderLeftWidth) >= 2 && getComputedStyle(x).borderTopWidth === '0px').length};
    const nutTh = h.querySelector('[data-p15="thuHoi"]'), maTh = nutTh.dataset.p15Ma; nutTh.click(); await ngu(500); h = document.querySelector('#h-p15 .hop');
    if (!h || !h.offsetParent || !h.querySelector('[data-p15="thuHoiThat"]')) return {loi_man: 'hộp hỏi thu hồi không mở'};
    const kq = {buoc: 'thuhoi', ...hop(h), de: de(h), cao_muc: cao15(h), tam: false}; h.querySelector('[data-dong]').click(); await ngu(300);
    const s = await fetch('/api/chiase').then(r => r.json()); return {...kq, con_song: (s.ds || []).filter(x => x.ma_lienket === maTh).length}; }   // CDA mục 23 NÊN (1): đúng link vừa bấm
  if (${JSON.stringify(buoc)} === 'menu') { const mo = [...document.querySelectorAll('#ds-ht .ht-hang.mo')];   // CDO T50506 (3): hàng mở menu tô nền, ⋯ viền; (6) chữ mục 01 dòng
    return {buoc: 'menu', ...hop(m), de: de(m), so_muc: m.querySelectorAll('[role^="menuitem"]').length, cao_muc: cao(m), tam: !!m.querySelector('.tam-truot, .tt-day'),
      so_mo: mo.length, nen_mo: mo[0] ? getComputedStyle(mo[0]).backgroundColor : '', vien_ba: mo[0] && mo[0].querySelector('.ht-ba') ? getComputedStyle(mo[0].querySelector('.ht-ba')).borderTopWidth : '',
      hai_dong: [...m.querySelectorAll('.tha-muc > span')].filter(s => s.getClientRects().length > 1).map(s => s.textContent)}; }
  if (${JSON.stringify(buoc)} === 'con') { const t = m.querySelector('[data-p14="thuMuc"]'); t.focus(); t.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); await ngu(300);
    return {buoc: 'con', con: m.dataset.con === '1', ...hop(m), de: de(m), cao_muc: cao(m)}; }
  if (${JSON.stringify(buoc)} === 'xoa') { m.querySelector('[data-p14="xoa"]').click(); await ngu(400); const h = document.querySelector('#h-p14xoa .hop');
    if (!h || !h.offsetParent) return {loi_man: 'hộp hỏi xóa không mở'}; return {buoc: 'xoa', ...hop(h), de: de(h), cao_muc: cao(h)}; }
  if (${JSON.stringify(buoc)} === 'doiten') {   // M05R (T7 QA): đổi tên tại hàng 120 ký tự – ô trọn cột; lưu → dòng 01 hàng cắt bằng "…", 0 tràn
    const ma = nut.dataset.htBa; m.querySelector('[data-p14="doiTen"]').click(); await ngu(300);
    const o = document.querySelector('#ds-ht .ht-ten'); if (!o) return {loi_man: 'không có ô đổi tên'};
    const ten = ('Tên rất dài để đo tràn cột – đối soát doanh thu TikTok Shopee tuần 48 theo từng shop và từng kênh bán ').repeat(3).slice(0, 119) + '.';   // 120 ký tự, không kết bằng khoảng trắng (máy chủ bỏ khoảng trắng hai đầu)
    o.value = ten; o.dispatchEvent(new Event('input', {bubbles: true})); const rc = c.getBoundingClientRect(), ro = o.getBoundingClientRect();
    const tran_o = Math.round(Math.max(0, rc.left - ro.left, ro.right - rc.right) * 10) / 10, dai = o.value.length;
    o.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); await ngu(900);
    const h = document.querySelector('#ds-ht [data-ht-hang="' + ma + '"] .ht span'); if (!h) return {loi_man: 'không thấy dòng sau khi lưu'};
    const s = getComputedStyle(h), rh = h.getBoundingClientRect(), dong = Math.round(rh.height / parseFloat(s.lineHeight || 18));
    return {buoc: 'doiten', dai, tran_o, luu: h.textContent === ten, cat: s.textOverflow, dong, tran_dong: Math.round(Math.max(0, rh.right - rc.right) * 10) / 10, ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; }
  const t = m.querySelector('[role^="menuitem"]'); t.focus(); t.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); await ngu(250);
  const an = m.hidden, ve = document.activeElement === nut; nut.click(); await ngu(300); m.querySelector('[data-p14="xoa"]').click(); await ngu(400);
  const h = document.getElementById('h-p14xoa'); [...h.querySelectorAll('[data-dong]')].pop().click(); await ngu(300);
  const o = document.getElementById('tc-o'), ro = o && o.offsetParent ? hop(o).ngoai : 0;
  return {buoc: 'dong', an, ve, an_hop: h.hidden, so_mo: document.querySelectorAll('#ds-ht .ht-hang.mo').length, con_hien: [...document.querySelectorAll('#tha-ht [role^="menuitem"], #h-p14xoa .hop')].filter(e => e.offsetParent).length, o_ngoai: ro}; })()`;
// M16 (0.11.0 P14 T5-05, PD47): 500 cuộc thật (maythu_ci.gieo_m16) – cuộn cột tới cuối 04 lần: mỗi lần tự tải thêm 20 (lề 120 px),
// trang không trôi (máy tính); tải lại như sau 01 lượt trả lời (napDsHt) → chỗ cuộn cột giữ nguyên.
const DO_M16 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const c = document.getElementById('ds-ht'); if (!c) return {loi_man: 'chưa hiện #ds-ht'};
  const dem = () => c.querySelectorAll('.ht[data-ht]').length, tr = document.scrollingElement, cuon = () => c.scrollHeight > c.clientHeight ? c : tr;
  const y0 = tr.scrollTop, buoc = [dem()];
  for (let i = 0; i < 4; i++) { const v = cuon(); v.scrollTop = v.scrollHeight; await ngu(1200); buoc.push(dem()); }
  const troi = c.scrollHeight > c.clientHeight ? Math.abs(tr.scrollTop - y0) : 0;
  const v = cuon(); v.scrollTop = Math.min(300, v.scrollHeight); await ngu(200); const y1 = v.scrollTop;
  await napDsHt(); await ngu(300);
  const ch = document.getElementById('tc-chan'), rc = ch && ch.offsetParent ? ch.getBoundingClientRect() : null;   // KT-C5B2-01: hàng chân luôn trong màn (đo sau khi đã cuộn 04 lần)
  const td = document.querySelector('.tab-duoi'), tdt = td && td.offsetParent ? td.getBoundingClientRect().top : innerHeight;
  return {buoc, troi, lech: Math.abs(cuon().scrollTop - y1), nut: c.querySelectorAll('button[data-ht-them]').length,
    cuon_ngang: tr.scrollWidth > innerWidth + 1, chan: rc ? {tren: Math.round(rc['top']), duoi: Math.round(rc.bottom), tab: Math.round(tdt)} : null}; })()`;
// M17 (PD48): 01 cuộc 300 tin (m17-ht) – mở cuộc (30 tin cuối), cuộn lên đầu vùng tin → tự tải 30 tin cũ; tin đang đứng đầu giữ vị trí
const DO_M17 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  await moHt('m17-ht'); await ngu(800);
  const ds = () => [...document.querySelectorAll('#ds-tin .tn')], dau = ds()[0]; if (!dau) return {loi_man: 'chưa có tin'};
  const chu = dau.textContent.trim().slice(0, 7), n0 = ds().length, c = vungCuon();
  c.scrollTop = 0; await ngu(80); const t0 = dau.getBoundingClientRect().top; c.dispatchEvent(new Event('scroll')); await ngu(1500);
  const lai = ds().find(e => e.textContent.trim().startsWith(chu));
  return {n0, n1: ds().length, chu, lech: lai ? Math.abs(lai.getBoundingClientRect().top - t0) : null,
    dau_moi: (ds()[0] || {textContent: ''}).textContent.trim().slice(0, 7), cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;
const DO_M10 = `(async () => { ${CONG_CU} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const p = document.getElementById('p08'), tr = p.querySelector('.tc-trai'), g = p.querySelector('.tc-giua'), ds = p.querySelector('#ds-ht'), hang = p.querySelector('.tc-hang'), ct = document.querySelector('.cuon-trong');
  const truoc = {hang: R(hang), ct: ct.scrollTop, trang: document.scrollingElement.scrollTop};
  ds.scrollTop = ds.scrollHeight; await ngu(300);
  const a = tr.getBoundingClientRect(), b = g.getBoundingClientRect();
  const cs = getComputedStyle(ds), thanh = ds.offsetWidth - ds.clientWidth - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth);
  const muc = [...ds.children].filter(x => x.getClientRects().length).pop(); const rm = muc.getBoundingClientRect(), rd = ds.getBoundingClientRect();
  const tam = document.elementFromPoint(rm.left + rm.width / 2, rm['top'] + rm.height / 2);
  const luat = []; for (const ss of document.styleSheets) { let r = []; try { r = [...ss.cssRules]; } catch (e) {} for (const x of r) if (x.selectorText && /::-webkit-scrollbar-thumb(?!:)/.test(x.selectorText)) luat.push(x.cssText.slice(0, 220)); }
  return {muc_cuoi_tron: rm.bottom <= rd.bottom + 0.5 && rd.bottom <= a.bottom + 0.5 && !!tam && (tam === muc || muc.contains(tam)), muc_cuoi: [Math.round(rm['top']), Math.round(rm.bottom)], day_ds: Math.round(rd.bottom),
    thanh_cuon_tru_vien: thanh, luat_thanh_cuon: luat,
    day_cot: Math.round(a.bottom), day_khung: Math.round(b.bottom), lech_day: Math.round(Math.abs(a.bottom - b.bottom) * 2) / 2,
    ds_cuon: [ds.clientHeight, ds.scrollHeight, ds.scrollTop], thanh_cuon_px: ds.offsetWidth - ds.clientWidth, hang_truoc: truoc.hang, hang_sau: R(hang),
    trang_troi: ct.scrollTop !== truoc.ct || document.scrollingElement.scrollTop !== truoc.trang}; })()`;

// M07 (PD10, PD11): cột hội thoại – tọa độ tính theo bố cục chốt: thẻ cột trái mép trái 248, vạch kéo ở [248 + cột, +8], tâm +4;
// nút thu (cuối hàng đầu cột) tâm x = 248 + 260 − 1 − 10 − 18 = 479, y = 37; nút "Hiện lịch sử" ở dải tâm x = 248 + 28 = 276, y = 37
const DAT_LAI = `(async () => { try { localStorage.removeItem('igm360_tc_cot'); localStorage.removeItem('igm360_tc_thu'); } catch (e) {}
  window.dispatchEvent(new Event('resize')); await new Promise(r => setTimeout(r, 300)); })()`;
const DO_M07 = `(() => { const p = document.getElementById('p08'), tr = p.querySelector('.tc-trai'), g = p.querySelector('.tc-giua'), v = p.querySelector('.tc-vach');
  const hien = e => e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const dau = p.querySelector('.tc-dai-dau'); const rd = dau && hien(dau) ? dau.getBoundingClientRect() : null;
  let k = {}; try { k = {cot: localStorage.getItem('igm360_tc_cot'), thu: localStorage.getItem('igm360_tc_thu')}; } catch (e) {}
  return {cot: Math.round(tr.getBoundingClientRect().width), khung: Math.round(g.getBoundingClientRect().width), tc: Math.round(p.querySelector('.tc').clientWidth),
    khoa: k, thu: p.classList.contains('thu-cot'), vach: hien(v) ? [Math.round(v.getBoundingClientRect().left), Math.round(v.getBoundingClientRect().width)] : null,
    dai_nut: [...p.querySelectorAll('.tc-dai button')].filter(hien).map(b => b.getAttribute('aria-label')),
    dai_dau: rd ? [Math.round(rd['top']), Math.round(rd.height), Math.round((rd['top'] + rd.height / 2) * 2) / 2] : null,
    nhan: [...p.querySelectorAll('[data-tc-thu], .tc-vach')].map(e => e.getAttribute('aria-label'))}; })()`;
const keo = (tu, toi) => [['mouseMoved', tu, 400], ['mousePressed', tu, 400], ['mouseMoved', (tu + toi) / 2, 400], ['mouseMoved', toi, 400], ['mouseReleased', toi, 400]];
const bam = (x, y) => [['mouseMoved', x, y], ['mousePressed', x, y], ['mouseReleased', x, y]];
const CA_M07 = (kho, NOI) => { const c = (ten, them) => ({ten: 'M07_' + ten, kho, chedo: CHEDO, cho: 2200, cho_sau: 400, do: DO_M07, anh: kho[0] === 1440, ...them});
  // T10-02 (QĐ456): trần cột trừ dải 36 – 1024 (.tc 768) cột mặc định 244 → vạch, nút thu tính theo cột thật (1440 giữ 512 / 522 / 479)
  const tran = Math.max(240, Math.min(420, kho[0] - 256 - 8 - 480 - 36)), c0 = Math.min(260, tran), v0 = 248 + c0 + 4, v270 = 248 + Math.min(270, tran) + 4;
  const mo = NOI(MO('08'), DAT_LAI);
  return [
    c('0_macdinh', {truoc: mo}),
    c('1_keo_nho', {truoc: mo, chuot: keo(v0, 300)}),
    c('2_keo_lon', {truoc: mo, chuot: keo(v0, 1200)}),
    c('3_phim', {truoc: NOI(mo, `(async () => { document.querySelector('#p08 .tc-vach').focus(); })()`), phim: ['ArrowRight', 'ArrowRight']}),
    c('4_bam_dup', {truoc: NOI(mo, `(async () => { localStorage.setItem('igm360_tc_cot', '270'); window.dispatchEvent(new Event('resize')); await new Promise(r => setTimeout(r, 300)); })()`),
      chuot: [['mouseMoved', v270, 400], ['mousePressed', v270, 400, 1], ['mouseReleased', v270, 400, 1], ['mousePressed', v270, 400, 2], ['mouseReleased', v270, 400, 2]]}),
    c('5_nho_tai_lai', {truoc: mo, chuot: keo(v0, 552), tai_lai: true, truoc_sau_tai: MO('08', false)}),   // không xóa khóa: đo đúng phần nhớ
    c('6_thu', {truoc: mo, chuot: bam(248 + c0 - 29, 37)}),
    c('7_thu_tai_lai', {truoc: MO('08', false), tai_lai: true, truoc_sau_tai: MO('08', false)}),
    c('8_mo_lai', {truoc: MO('08', false), chuot: bam(276, 37)}),
    c('9_don', {truoc: mo}),
  ]; };

// M11 (P4: PD12–PD17, PD26): thanh trái – hộp bao + tâm các khối, chân, nút thu; Hiện thêm; thu gọn; cuộn khối giữa
const DO_M11 = `(async () => { ${CONG_CU} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const H = q => { const e = [...document.querySelectorAll(q)].find(vis); if (!e) return null; const r = e.getBoundingClientRect(); return {hop: R(e), tam: Math.round((r['top'] + r.height / 2) * 2) / 2, tamx: Math.round((r.left + r.width / 2) * 2) / 2}; };
  const nav = document.querySelector('nav.menu'), mg = nav.querySelector('.menu-giua'), nt = nav.querySelector('.chan-menu [data-thu]');
  const tt = () => ({nav_rong: Math.round(nav.getBoundingClientRect().width), logo: H('nav.menu .logo'), logo_bt: H('nav.menu .logo-bt'), ghim: H('nav.menu [data-trang="08"]'),
    he_thong: H('nav.menu [data-nhom-nut="HỆ THỐNG"]') || H('nav.menu .nhom-ds[data-nhom="HỆ THỐNG"]'), gd: H('nav.menu .gd-sau'), chan: H('nav.menu .chan-menu'),
    ban_so: (nav.querySelector('#nav-ban-so') || {}).textContent, ban_thu_hien: vis(nav.querySelector('#nav-ban-thu')) ? nav.querySelector('#nav-ban-thu').textContent : null,
    ban_tg_hien: vis(nav.querySelector('.ban-tg')), nut: H('nav.menu .chan-menu [data-thu]'), nut_nhan: nt ? nt.getAttribute('aria-label') : null,
    giua: mg ? [mg.clientHeight, mg.scrollHeight, getComputedStyle(mg).overflowY] : null, chu_thu_gon_hien: /Thu gọn menu/.test(nav.querySelector('.chan-menu').innerText),
    chu_cat: [...nav.querySelectorAll('*')].filter(e => vis(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !e.closest('svg')).filter(e => { const r = e.getBoundingClientRect(), n = nav.getBoundingClientRect(), s = getComputedStyle(e); return r.right > n.right + 0.5 || r.left < n.left - 0.5 || (e.scrollWidth > e.clientWidth + 1 && s.textOverflow !== 'ellipsis'); }).map(ten).slice(0, 5)});   // LOI-THU-GDSAU: chữ bị cắt / tràn thanh trái
  const kq = {mo: tt()};
  const gdn = nav.querySelector('[data-gd]'); if (gdn) { gdn.click(); await ngu(300); kq.hien_them = tt(); gdn.click(); await ngu(300); }
  if (mg && innerHeight <= 768) { nav.querySelectorAll('.nhom-nut').forEach(b => { if (b.getAttribute('aria-expanded') === 'false' && b.dataset.nhomNut !== 'HỆ THỐNG') b.click(); });
    if (gdn) gdn.click(); await ngu(300); const t0 = tt(); mg.scrollTop = mg.scrollHeight; await ngu(300); kq.cuon_giua = {truoc: t0, sau: tt()}; if (gdn) gdn.click(); await ngu(200); }
  nt.click(); await ngu(500); kq.thu = tt(); nt.click(); await ngu(400);
  return kq; })()`;
// M12 (P4: PD27, QĐ684): màn Cài đặt – ngăn có dòng ghi chú (Thông báo) có dải 52, ngăn Chung không dải; đáy khối = đáy chân thanh trái
const DO_M12 = n => `(async () => { ${CONG_CU} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const b = document.querySelector('#cd-menu [data-tab="${n}"]:not([data-nhom])'); if (b) { b.click(); await ngu(1500); }
  const H = q => { const e = [...document.querySelectorAll(q)].find(vis); return e ? R(e) : null; };
  const mn = document.querySelector('#p09 .cd-menu'), sau = mn ? getComputedStyle(mn, '::after') : null;
  return {ngan: '${n}', co_chan: document.getElementById('p09').classList.contains('co-chan'), cd_chan: H('#cd-chan'), chu_chan: (document.getElementById('cd-chan') || {}).textContent,
    menu_sau: sau ? {cao: sau.height, ke: sau.borderTopWidth, noi_dung: sau.content} : null, khoi_menu: H('#p09 .cd-menu'), khoi_ct: H('#p09 .cd-ct'),
    chan_trai: H('nav.menu .chan-menu'), gd_dong_trong_than_hien: [...document.querySelectorAll('#p09 .cd-than .gd-dong')].filter(vis).length,
    p09_dem: getComputedStyle(document.getElementById('p09')).paddingBottom + ' / ' + getComputedStyle(document.getElementById('p09')).paddingLeft}; })()`;

// M08 (P5: PD19–PD21, QĐ680, QĐ682; CDO CUOI-b, VE0101_12): 03 thẻ nguồn AI
const DO_M08 = `(() => { ${CONG_CU}
  const the = [...document.querySelectorAll('#ds-nguonai > .the')].filter(vis);
  const so = r => [Math.round(r['top'] * 2) / 2, Math.round(r.bottom * 2) / 2];
  // SUA-M08-VCTK: đếm từ dùng gạch ngược đôi (chuỗi mẫu) – bản cũ một gạch thành /s+/ (tách theo chữ s), tu luôn 01, "chữ vỡ từng từ" không bao giờ đỏ
  const dong = e => { if (!e) return null; const r = e.getBoundingClientRect(), lh = parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.4;
    const tu = (e.innerText || '').trim().split(/\\s+/).length; const sd = Math.round(r.height / lh); return {rong: Math.round(r.width), dong: sd, tu, vo_tung_tu: tu > 1 && sd >= tu}; };
  return {so_the: the.length, top: the.map(e => Math.round(e.getBoundingClientRect()['top'])), rong: the.map(e => Math.round(e.getBoundingClientRect().width)),
    cao: the.map(e => Math.round(e.getBoundingClientRect().height)),
    nut_chinh: the.map(e => { const b = e.querySelector('.chan-goi .btn-chinh'); return b && vis(b) ? so(b.getBoundingClientRect()) : null; }),
    hang_nut: the.map(e => { const b = e.querySelector(':scope > .chan-goi'); return b ? so(b.getBoundingClientRect()) : null; }),
    chi_phi: the.map(e => { const b = e.querySelector(':scope > .kv'); return b ? so(b.getBoundingClientRect()) : null; }),
    ten: the.map(e => dong(e.querySelector('.tk-dong b'))), mo_ta: the.map(e => dong(e.querySelector('.tk-dong .f1 > .t12.phu'))),
    nhan: the.map(e => { const n = e.querySelector('.tk-dong > .nhan, .tk-dong > .ttag'); return n ? so(n.getBoundingClientRect()) : null; }),
    // SUA-M08-VCTK (CPO 06/12; QĐ770, QĐ774): tài khoản đã nối vẽ trong khung .vc-tk (SUA-M13-UT) – đo tên tài khoản + dòng trạng thái
    vc: [...document.querySelectorAll('#ds-nguonai .vc-tk')].filter(vis).map(e => ({tk: e.dataset.vcTk, ten: dong(e.querySelector('.vc-ten > b')),
      tt: dong(e.querySelector('.vc-tt > .phu'))}))}; })()`;

// M14 (0.11.0 P7: PD23, PD24; QĐ629, QĐ635, QĐ678): màn 27 "Kỹ năng, quy tắc" – danh sách (Kynang_03), trang chi tiết (Kynang_04),
// lỗi khuôn (Kynang_06). Dữ liệu giả (SỐ MẪU bản vẽ, cùng khuôn A10 / A11 với bài kiemthu/ban0110/kn_node.py) đặt vào biến trang KN rồi
// vẽ lại bằng veKn() – không phụ thuộc dữ liệu máy thử. Đo: thanh trái căn hàng như M11 (logo, mục ghim, chân 52) + mục 27 đang chọn
// nằm trọn trong khối giữa; máy tính: đáy khối = đáy chân thanh trái, dải chân khối cùng hàng chân thanh trái; 0 cặp phần tử bấm giao
// > 1 px; 0 phần tử vượt mép khối; 0 cuộn ngang; 0 vạch màu mép trái (QĐ575); tương phản chữ ≥ 4,5:1; điện thoại: nút chân ≥ 44 px.
const KN_MAU = '{"quytac":[{"ma":"UNI-QT-AI-10","kieu":"quytac_chung","ten":"Quy tắc chung AI","ban":2,"ngay":"2026-11-27T10:52:00+07:00","do_dai":7226,"trangthai":"dung"},'
  + '{"ma":"UNI-QT-PL-QC","kieu":"phuluc","ten":"Quảng cáo trên sàn","chu_de":"Quảng cáo trên sàn","ban":1,"ngay":"2026-11-27T10:17:00+07:00","so_lan_dung":4,"trangthai":"dung"},'
  + '{"ma":"UNI-QT-HOC-10","kieu":"quytac_hoc","ten":"Quy tắc tự học","ban":1,"ngay":"2026-11-27T09:00:00+07:00","trangthai":"dung"}],'
  + '"kynang":[{"ma":"phan-tich-du-lieu-nghiep-vu","ten":"Phân tích dữ liệu nghiệp vụ","ban":2,"ngay":"2026-11-27T10:52:00+07:00","so_lan_dung":12,"trangthai":"dung"},'
  + '{"ma":"viet-quy-trinh-cong-viec","ten":"Viết quy trình thực hiện công việc","ban":1,"ngay":"2026-11-27T10:17:00+07:00","so_lan_dung":5,"trangthai":"dung"},'
  + '{"ma":"bao-cao-tu-duy-ceo","ten":"Báo cáo theo tư duy CEO","ban":1,"ngay":"2026-11-27T10:17:00+07:00","so_lan_dung":3,"trangthai":"ngung"}],"muc_canhbao":8000}';
const KN_CT = '{"ten":"Phân tích dữ liệu nghiệp vụ","mota":"Phân tích số liệu bán hàng, chi phí, dòng tiền của công ty bán trên sàn; tách nguyên nhân chênh lệch, nêu việc cần làm có người, có hạn.",'
  + '"khinao":"Hành động – Phân tích, so sánh, tìm nguyên nhân · Đối tượng – Doanh thu, lãi góp, chi phí, dòng tiền, quảng cáo · Cách làm – Số kỳ này so kỳ trước và kế hoạch; tách lượng – giá – cơ cấu",'
  + '"so_lan_dung":12,"lan_gannhat":"2026-11-27T14:05:00+07:00","trangthai":"dung","cac_ban":[{"ban":2,"ngay":"2026-11-27T10:52:00+07:00","dang_dung":true},{"ban":1,"ngay":"2026-11-27T10:17:00+07:00","dang_dung":false}]}';
const KN_LOI = '[{"dong":"Đầu tệp","chu":"Thiếu loại tệp (kieu)"},{"dong":4,"chu":"Mô tả (mota) dài 176 ký tự, tối đa 150"},{"dong":"Thân","chu":"Dài 12.480 ký tự, tối đa 12.000"}]';
const DAT_KN = tt => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  KN.ds = JSON.parse('${KN_MAU}'); KN.loi = '${tt}' === 'loi' ? JSON.parse('${KN_LOI}') : null;
  if ('${tt}' === 'ct') { KN.ma = 'phan-tich-du-lieu-nghiep-vu'; KN.ct = JSON.parse('${KN_CT}'); } else { KN.ma = null; KN.ct = null; }
  veKn(); ve(); await ngu(300); })()`;
const DO_M14 = `(async () => { ${CONG_CU}
  const H = q => { const e = [...document.querySelectorAll(q)].find(vis); if (!e) return null; const r = e.getBoundingClientRect(); return {hop: R(e), tam: Math.round((r['top'] + r.height / 2) * 2) / 2}; };
  const p = document.getElementById('p27'), k = document.getElementById('kn-khoi');
  if (!p || !vis(k)) return {loi_man: 'chưa hiện #p27 / #kn-khoi'};
  const kb = k.getBoundingClientRect();
  const bam = [...p.querySelectorAll('button, a, input, [role=button]')].filter(vis);
  // hộp NHÌN THẤY: cắt theo mọi khối cha có overflow khác visible (dòng cuộn khuất dưới dải chân không tính là đè)
  const hop = e => { const r = e.getBoundingClientRect(); let x = {left: r.left, 'top': r['top'], right: r.right, bottom: r.bottom};
    for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const q = a.getBoundingClientRect(); x = {left: Math.max(x.left, q.left), 'top': Math.max(x['top'], q['top']), right: Math.min(x.right, q.right), bottom: Math.min(x.bottom, q.bottom)}; }
    return x; };
  const de = []; for (let i = 0; i < bam.length; i++) for (let j = i + 1; j < bam.length; j++) { const a = bam[i], b = bam[j]; if (a.contains(b) || b.contains(a)) continue;
    const x = hop(a), y = hop(b); const w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
    if (w > 1 && h > 1) de.push(ten(a) + ' × ' + ten(b)); }
  const vuot = [...k.querySelectorAll('*')].filter(vis).filter(e => !e.closest('svg')).filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.right > kb.right + 0.5 || r.left < kb.left - 0.5 || (e.scrollWidth > e.clientWidth + 1 && s.overflowX !== 'auto' && s.overflowX !== 'scroll' && s.textOverflow !== 'ellipsis' && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())); }).map(ten);
  const vach = [...p.querySelectorAll('*')].filter(vis).filter(e => { const s = getComputedStyle(e); const bl = parseFloat(s.borderLeftWidth), br = parseFloat(s.borderRightWidth), bt = parseFloat(s.borderTopWidth);
    return bl >= 2 && bl > br && bl > bt; }).map(ten);
  const mau = c => { const m = c.match(/[0-9.]+/g) || [0, 0, 0, 0]; return [+m[0], +m[1], +m[2], m[3] === undefined ? 1 : +m[3]]; };
  const sang = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const nen = e => { for (let x = e; x; x = x.parentElement) { const c = mau(getComputedStyle(x).backgroundColor); if (c[3] >= 0.99) return c; } return [255, 255, 255, 1]; };
  const tuong = [...p.querySelectorAll('*')].filter(vis).filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => {
    const c = mau(getComputedStyle(e).color), b = nen(e), l1 = sang(c), l2 = sang(b); return {e: ten(e), tl: Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100}; }).filter(x => x.tl < 4.5);
  const m27 = document.querySelector('nav.menu [data-trang="27"]'), mg = document.querySelector('nav.menu .menu-giua');
  const tron = m27 && mg && vis(m27) ? (() => { const a = mg.getBoundingClientRect(), b = m27.getBoundingClientRect(); return b['top'] >= a['top'] - 0.5 && b.bottom <= a.bottom + 0.5; })() : null;
  return {khoi: R(k), chan: H('#p27 .kn-chan'), chan_trai: H('nav.menu .chan-menu'), logo: H('nav.menu .logo'), ghim: H('nav.menu [data-trang="08"]'),
    muc27_on: !!(m27 && m27.classList.contains('on')), muc27_tron: tron, nut_chan: [...p.querySelectorAll('.kn-chan .btn')].filter(vis).map(e => Math.round(e.getBoundingClientRect().height)),
    so_de: de.length, de: de.slice(0, 5), so_vuot: vuot.length, vuot: vuot.slice(0, 5), cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1,
    so_vach_trai: vach.length, vach: vach.slice(0, 5), so_tuong_phan: tuong.length, tuong_phan: tuong.slice(0, 5),
    so_hang: p.querySelectorAll('.kn-hang').length, so_dong_loi: p.querySelectorAll('.kn-dong-loi').length, co_ct: !!p.querySelector('.kn-than')}; })()`;

// M28 (0.11.0 P12: PD39–PD41; QĐ644 B, QĐ645, QĐ646, QĐ575, QĐ678; bản vẽ Kynang_20_SuaGiup_1–8): màn 27 – khối lỗi kèm "Cách sửa:" +
// nút (Sửa tự động, chọn loại, Dùng mã này, AI viết lại mô tả), AI đang chạy / lỗi, xem trước / sau, hết hạn, đã duyệt, tách phụ lục.
// Dữ liệu giả (SỐ MẪU bản vẽ, khuôn A13 422 / A43 của bài kiemthu/ban0110/test_p12_duong_that.py) đặt vào biến trang KN rồi vẽ lại bằng
// veKn() – không phụ thuộc dữ liệu máy thử. Đo như M14 (đè, vượt mép khối, cuộn ngang, vạch mép trái, tương phản chữ ≥ 4,5:1, thanh trái +
// đáy khối thẳng hàng; điện thoại: mọi nút ≥ 44) + 03 bài đo Cửa 0: đè · đầu màn đứng yên khi đổi 07 trạng thái (M28_doi) · ô nhập
// (ô chọn mục tách nằm trọn trong khối, dòng ≥ 44 ở điện thoại).
const SUA_LOI = [
  {dong: 'Đầu tệp', ma_loi: 'thieu_kieu', chu: 'Đầu tệp · Thiếu loại tệp (kieu)', sua: 'tu_dong', cach_sua: 'Mã "phan-tich-du-lieu" đã có ở Kỹ năng → máy thêm dòng "kieu: kynang" vào đầu tệp.'},
  {dong: 4, ma_loi: 'mota_dai', chu: 'Dòng 4 · Mô tả (mota) dài 176 ký tự, tối đa 150', sua: 'ai', cach_sua: 'Rút 26 ký tự; đưa ví dụ xuống mục "Khi nào dùng".'},
  {dong: 3, ma_loi: 'ma_trung', chu: 'Dòng 3 · Mã (ma) "pt_dulieu" đã dùng cho Kỹ năng', sua: 'dung_ma', ma_de_xuat: 'pt_dulieu-2', cach_sua: 'Đề xuất mã chưa dùng: "pt_dulieu-2".'},
  {dong: 'Thân', ma_loi: 'than_dai', chu: 'Thân · Dài 12.480 ký tự, tối đa 12.000', cach_sua: 'Rút 480 ký tự ở mục dài nhất: "## Cách làm" 4.120 ký tự · "## Ví dụ" 2.860 ký tự. Thân là cách làm của Chủ – người sửa, AI không rút.'}];
const SUA_CHON = [{dong: 'Đầu tệp', ma_loi: 'thieu_kieu', chu: 'Đầu tệp · Thiếu loại tệp (kieu)', sua: 'chon_kieu', cach_sua: 'Mã "ke-hoach-quang-cao" chưa có ở loại nào – chọn loại để máy thêm dòng kieu vào đầu tệp:',
  chon: [{kieu: 'kynang', ten: 'Kỹ năng'}, {kieu: 'quytac_chung', ten: 'Bộ quy tắc chung'}, {kieu: 'phuluc', ten: 'Phụ lục'}, {kieu: 'quytac_hoc', ten: 'Bản nền quy tắc học'}]}];
const SUA_DX = {ma_dx: '01KAAAAAAAAAAAAAAAAAAAAAAA', het_han: '2026-11-30T15:52:00+07:00', than_giu: true, duyet_duoc: true, da_sua: ['thieu_kieu'],
  tep: [{so: 0, kieu: 'kynang', ma: 'phan-tich-du-lieu', ten: 'Phân tích dữ liệu nghiệp vụ', moi_tao: false, loi: [], hang: [
    {truong: 'kieu', truoc: [], sau: [['+', 'kynang']]},
    {truong: 'mota', truoc: [['=', 'Phân tích số liệu bán hàng, chi phí, dòng tiền của công ty bán trên sàn; tách nguyên nhân chênh lệch, nêu việc cần làm có người, có hạn.'], ['-', ' Ví dụ: doanh thu Shopee tháng 10 giảm 12% so với tháng 9.']],
     sau: [['=', 'Phân tích số liệu bán hàng, chi phí, dòng tiền của công ty bán trên sàn; tách nguyên nhân chênh lệch, nêu việc cần làm có người, có hạn.']]}]}]};
const SUA_TACH = [{so: 3, ten: 'Phần 3. Số liệu, kỳ, đối soát', so_kytu: 1240}, {so: 5, ten: 'Phần 5. Báo cáo, trình bày', so_kytu: 980},
  {so: 7, ten: 'Phần 7. Việc nền, lịch', so_kytu: 760}, {so: 8, ten: 'Phần 8. Mức ký tự, ngoại lệ', so_kytu: 410}];
const SUA_THAN = `KN.ds = JSON.parse('${KN_MAU}'); KN.ma = null; KN.ct = null; KN.bao = null; KN.tep = null;
  Object.assign(KN, {loi: null, tudong: 0, tach: null, dx: null, dxCho: null, aiViet: null, het: false, duyet: null, dxDung: null, bao: null});
  const L = ${JSON.stringify(SUA_LOI)}, C = ${JSON.stringify(SUA_CHON)}, X = ${JSON.stringify(SUA_DX)}, P = ${JSON.stringify(SUA_TACH)};
  if (T === 'loi') { KN.loi = L.concat(C); KN.tudong = 1; }
  if (T === 'ai_cho') { KN.loi = L; KN.tudong = 1; KN.aiViet = {dang: true}; }
  if (T === 'ai_loi') { KN.loi = L; KN.tudong = 1; KN.aiViet = {loi: 'AI chưa viết được: hết hạn mức phiên 05 giờ của gói. Thử lại hoặc tự sửa tệp rồi tải lại.'}; }
  if (T === 'ts') KN.dx = X;
  if (T === 'het') KN.het = true;
  if (T === 'duyet') KN.duyet = {chu: 'Đã tải lên Phân tích dữ liệu nghiệp vụ – bản 3. AI dùng từ lượt sau.', nhac: 'Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc.', ma: 'phan-tich-du-lieu'};
  if (T === 'tach') { KN.tach = P; KN.ds.quytac[0].do_dai = 8412; }
  if (T === 'bao') { KN.tach = P; KN.ds.quytac[0].do_dai = 9113; KN.bao = {loai: 'tin', chu: 'Bộ quy tắc chung: nội dung giống bản 3 đang dùng, không tạo bản mới.'}; }   // T2-07 (d) QA KQ-T207-QA: hộp báo (17) đang hiện + danh sách dài
  if (T === 'dung') { KN.dx = {...X, duyet_duoc: false}; KN.dxDung = {ma_dx: X.ma_dx, loi: [L[0]], da_luu: [   // E3 (CDA SOAT-P12-KQ): A45 dừng giữa chừng – PL05
    {kieu: 'phuluc', ma: 'so-lieu-ky-doi-soat', ten: 'Số liệu, kỳ, đối soát', ban: 1}, {kieu: 'phuluc', ma: 'bao-cao-trinh-bay', ten: 'Báo cáo, trình bày', ban: 2}]}; }
  veKn(); ve();`;
const DAT_SUA = tt => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); const T = '${tt}'; ${SUA_THAN} await ngu(300); })()`;
// .chu-an: chữ ẩn cho trình đọc màn hình (khuôn sr-only 1 × 1 px, PD40) – không phải chữ nhìn thấy: ẩn hẳn trong lúc đo M14 rồi trả lại
// T2-07 (d) (QA KQ-T207-QA, QĐ678): hộp báo .kn-bao đang hiện × phần NHÌN THẤY của dòng danh sách / bộ đếm / chữ trong #kn-khoi
// (cắt theo khối cha cuộn) – giao nhau > 1 × 1 px là đè. bao_hien = hộp có hiện.
const BAO_DE = `const baoDe = p => { const b = [...p.querySelectorAll('.kn-bao')].find(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; });
    if (!b) return {bao_hien: false, so_bao_de: 0, bao_de: []}; const y = b.getBoundingClientRect();
    const thay = e => { const r = e.getBoundingClientRect(); let x = {l: r.left, t: r['top'], r: r.right, b: r.bottom};
      for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
        const q = a.getBoundingClientRect(); x = {l: Math.max(x.l, q.left), t: Math.max(x.t, q['top']), r: Math.min(x.r, q.right), b: Math.min(x.b, q.bottom)}; } return x; };
    const ds = [...p.querySelectorAll('#kn-khoi .kn-hang, #kn-khoi .kn-tn, #kn-khoi .kn-dem8, #kn-khoi .kn-ds-tach li, #kn-khoi button')].filter(e => !b.contains(e) && !e.contains(b)).filter(e => {
      const x = thay(e); const w = Math.min(x.r, y.right) - Math.max(x.l, y.left), h = Math.min(x.b, y.bottom) - Math.max(x.t, y['top']); return w > 1 && h > 1; });
    const c = [...p.querySelectorAll('#kn-khoi .kn-chan')].find(e => e.getBoundingClientRect().height > 0);
    return {bao_hien: true, so_bao_de: ds.length, bao_de: ds.slice(0, 5).map(e => e.className || e.tagName), bao_chan: c ? Math.round(c.getBoundingClientRect().top - y.bottom) : null}; };
  // CPO T2-07-D-TL: đo ở ĐẦU và CUỐI danh sách (cuộn .kn-ds xuống đáy) – cộng số chỗ đè của 02 lần
  const baoDe2 = async p => { const a = baoDe(p), l = p.querySelector('#kn-khoi .kn-ds'); if (!a.bao_hien || !l) return a;
    l.scrollTop = l.scrollHeight; await new Promise(r => setTimeout(r, 120)); const b = baoDe(p); l.scrollTop = 0; await new Promise(r => setTimeout(r, 60));
    return {...a, so_bao_de: a.so_bao_de + b.so_bao_de, bao_de: a.bao_de.concat(b.bao_de).slice(0, 5), bao_chan_cuoi: b.bao_chan}; };`;
const DO_M28 = `(async () => { ${BAO_DE} const an = [...document.querySelectorAll('#p27 .chu-an')]; an.forEach(e => { e.style.display = 'none'; });
  const g = await ${DO_M14}; an.forEach(e => { e.style.display = ''; }); ${CONG_CU}
  const p = document.getElementById('p27'), k = document.getElementById('kn-khoi'); if (!p || !k) return g;
  const kb = k.getBoundingClientRect();
  const nut = [...p.querySelectorAll('.kn-loi button')].filter(vis).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
  const o = [...p.querySelectorAll('.kn-ds-tach input')].filter(vis), dong = [...p.querySelectorAll('.kn-ds-tach li')].filter(vis);
  const o_ngoai = o.filter(e => { const r = e.getBoundingClientRect(); return r.left < kb.left - 0.5 || r.right > kb.right + 0.5; }).length;
  return {...g, khoi_sua: !!p.querySelector('.kn-loi'), so_cach_sua: (p.innerText.match(/Cách sửa:/g) || []).length, so_ins: p.querySelectorAll('.so-truoc-sau ins').length,
    so_del: p.querySelectorAll('.so-truoc-sau del').length, nut_sua: nut, so_o: o.length, o_ngoai, so_pl05: p.querySelectorAll('.kn-pl05').length, ...(await baoDe2(p)), dong_o: dong.map(e => Math.round(e.getBoundingClientRect().height))}; })()`;
// M28_doi: đổi lần lượt 09 trạng thái (thêm 'dung' – E3 PL05, 'bao' – T2-07 (d)) trong 01 trang – đầu màn (#dau-man) và khối (#kn-khoi) đứng yên (lệch 0 px)
const DO_M28_DOI = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); ${CONG_CU}
  const dat = async T => { ${SUA_THAN} };
  const ds = []; for (const t of ['loi', 'ai_cho', 'ai_loi', 'ts', 'het', 'duyet', 'tach', 'dung', 'bao']) { await dat(t); await ngu(150);
    window.scrollTo(0, 0); await ngu(100);
    const mb = document.getElementById('app').classList.contains('mb');
    const d = mb ? document.querySelector('.thanh-tren') : (document.querySelector('#dau-man .dau-trang') || document.getElementById('dau-man')), k = document.getElementById('kn-khoi');
    ds.push([d && vis(d) ? R(d) : [0, 0, 0, 0], k && vis(k) ? R(k) : [0, 0, 0, 0], mb]); }
  // máy tính: đầu màn + khối đứng yên cả 04 số; điện thoại: khối cao theo nội dung (trang cuộn) – so mép trái, mép trên, bề rộng
  const lech = ds.map(x => Math.max(...[0, 1].flatMap(j => (j === 1 && x[2] ? [0, 1, 2] : [0, 1, 2, 3]).map(i => Math.abs(x[j][i] - ds[0][j][i])))));
  return {lech_dau: Math.max(...lech), cac: ds, co_dau: ds[0][0][2] > 0, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;

// M15 (0.11.0 L-P8-2, QĐ717 Q26): màn Cài đặt › Thông số nhóm AI – dòng nhắc Q26 (chữ 12 + icon triangle-alert) dưới 02 dòng mức
// bộ quy tắc chung. Chữ SỐ MẪU (khuôn CHU_QUYTAC_TAM Q26, 60.000 > 50.000) đặt vào D.thongso.nhac_quytac rồi vẽ lại bằng veThongSo() –
// không phụ thuộc thông số máy thử. Đo: dòng nhắc hiện, nằm ngay dưới dòng "mức không nhận", trọn trong #ds-thongso; icon hiện;
// 0 cặp nút / chữ đè dòng nhắc > 1 px; 0 chữ bị cắt; 0 cuộn ngang; 0 vạch màu mép trái (QĐ575); tương phản chữ ≥ 4,5:1.
const Q26_MAU = 'Mức báo (60.000 ký tự) đang lớn hơn mức không nhận (50.000 ký tự) nên sẽ không có cảnh báo trước khi tệp bị chặn. Nên đặt mức báo nhỏ hơn.';
const DAT_Q26 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const b = document.querySelector('#cd-menu [data-tab="thongso"][data-nhom="AI"]'); if (b) { b.click(); await ngu(1500); }
  if (D.thongso) { D.thongso = Object.assign({}, D.thongso, {nhac_quytac: '${Q26_MAU}'}); veThongSo(); } await ngu(300); })()`;
const DO_M15 = `(() => { ${CONG_CU}
  const ds = document.getElementById('ds-thongso'), n = ds && ds.querySelector('.q26-nhac');
  if (!vis(n)) return {loi_man: 'chưa hiện .q26-nhac'};
  const k = ds.getBoundingClientRect(), r = n.getBoundingClientRect(), ic = n.querySelector('svg.lucide-triangle-alert');
  const chan = ds.querySelector('[data-sua="quytac_chung_muc_chan"]'), dongChan = chan ? chan.closest('.ts') : null, rc = dongChan ? dongChan.getBoundingClientRect() : null;
  const bam = [...document.querySelectorAll('#p09 button, #p09 a, #p09 input')].filter(vis);
  const de = bam.filter(e => { const x = e.getBoundingClientRect(); const w = Math.min(x.right, r.right) - Math.max(x.left, r.left), h = Math.min(x.bottom, r.bottom) - Math.max(x['top'], r['top']); return w > 1 && h > 1; }).map(ten);
  const mau = c => { const m = c.match(/[0-9.]+/g) || [0, 0, 0, 0]; return [+m[0], +m[1], +m[2], m[3] === undefined ? 1 : +m[3]]; };
  const sang = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const nen = e => { for (let x = e; x; x = x.parentElement) { const c = mau(getComputedStyle(x).backgroundColor); if (c[3] >= 0.99) return c; } return [255, 255, 255, 1]; };
  const s = n.querySelector('span'), l1 = sang(mau(getComputedStyle(s).color)), l2 = sang(nen(s));
  const st = getComputedStyle(n);
  return {hop: R(n), khoi: R(ds), dong_chan: rc ? R(dongChan) : null, ngay_duoi_dong_chan: !!rc && dongChan.nextElementSibling === n && r['top'] >= rc.bottom - 0.5,
    tron_khoi: r.left >= k.left - 0.5 && r.right <= k.right + 0.5, icon: !!ic && vis(ic), co_chu: s.textContent.replace(/\\u00a0/g, ' ').trim() === '${Q26_MAU}',
    so_de: de.length, de: de.slice(0, 5), chu_cat: s.scrollWidth > s.clientWidth + 1, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1,
    vach_trai: parseFloat(st.borderLeftWidth) >= 2, tuong_phan: Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100,
    co_chu_px: st.fontSize}; })()`;
// M23, M24 (0.11.0 P20: PD94, PD95; QĐ706 hướng A, QĐ160, QĐ678; S5): màn 13 "Thứ tự dùng". Dữ liệu giả (SỐ MẪU: 02 gói × 02 tài khoản
// + 01 khóa API, cùng khuôn GET /api/mohinh với bài kiemthu/ban0110/test_p20_thutu_nguon.py) đặt vào D.md rồi vẽ lại bằng veMoHinh();
// A38 POST /api/mohinh/thutu được chặn trong trang (fetch giả trả {nguon} theo thân gửi) để ĐẾM số lần gửi – không phụ thuộc máy thử.
const TTD_MAU = (() => { const tk = (g, n, u, t5, tt) => ({id: 'g' + (g === 'claude' ? 1 : 2) + n, ma: 'goi_' + g + '_0' + n, loai: 'goi', goi: g, taikhoan: n, trangthai: 'dung', uutien: u, tyle_5gio: t5, tyle_tuan: tt, do_luc: null});
  const g = (ma, n) => ({taikhoan: n, ma, da_noi: true, mota_goi: n === 1 ? 'Max' : 'Pro', goi_ten: null, ten_hien: null, ma_daihan: null});
  return JSON.stringify({so_viec_ai_songsong: 3, ty_gia_usd: null, thang: {thang: 11, tien_that_usd: 2.28},
    nguon: [tk('claude', 1, 1, 38, 62), tk('claude', 2, 2, 0, 0), tk('chatgpt', 1, 3, 12, 88), tk('chatgpt', 2, 4, 0, 0),
      {id: 'k31', ma: 'khoa_anthropic_01', loai: 'khoa_api', hang: 'anthropic', ten: 'Anthropic', trangthai: 'dung', uutien: 5}],
    goi: {claude: [g('goi_claude_01', 1), g('goi_claude_02', 2)], chatgpt: [g('goi_chatgpt_01', 1), g('goi_chatgpt_02', 2)]}}); })();
const DAT_TTD = tt => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  window.DEM_A38 = 0; const f0 = window.fetch; window.fetch = async (u, o) => { if (String(u).endsWith('/api/mohinh/thutu')) { window.DEM_A38++;
    const t = JSON.parse(o.body).thutu, ng = D.md.nguon; return new Response(JSON.stringify({nguon: t.map(m => ng.find(n => n.id === m))}), {status: 200, headers: {'Content-Type': 'application/json'}}); }
    return f0(u, o); };
  D.md = JSON.parse('${TTD_MAU}'); if (new Set(D.md.nguon.map(n => n.id)).size !== D.md.nguon.length) throw new Error('TTD_MAU: id dòng mẫu trùng');   // CDA SOAT-LC11B-KQ E1: id mẫu duy nhất như khóa chính thật
  D.dn = {}; D.mdh = {}; veMoHinh(); await ngu(300);
  if ('${tt}' === 'sau') { await ttdLuu(ttdDoiThe(ttdDs(D.md.nguon))); await ngu(400); } })()`;
const DO_M23 = `(async () => { ${CONG_CU}
  const p = document.getElementById('p13'), l = document.getElementById('ds-nguonai'); if (!p || !vis(l)) return {loi_man: 'chưa hiện #ds-nguonai'};
  const the = [...l.querySelectorAll(':scope > .o-goi')].filter(vis), rt = the.map(e => R(e));
  const hop = e => { const r = e.getBoundingClientRect(); let x = {left: r.left, 'top': r['top'], right: r.right, bottom: r.bottom};
    for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const q = a.getBoundingClientRect(); x = {left: Math.max(x.left, q.left), 'top': Math.max(x['top'], q['top']), right: Math.min(x.right, q.right), bottom: Math.min(x.bottom, q.bottom)}; }
    return x; };
  const bam = [...l.querySelectorAll('button, a, input, [role=button]')].filter(vis), de = [];
  for (let i = 0; i < bam.length; i++) for (let j = i + 1; j < bam.length; j++) { const a = bam[i], b = bam[j]; if (a.contains(b) || b.contains(a)) continue;
    const x = hop(a), y = hop(b); const w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
    if (w > 1 && h > 1) de.push(ten(a) + ' × ' + ten(b)); }
  const vuot = the.flatMap(t => { const k = t.getBoundingClientRect(); return [...t.querySelectorAll('*')].filter(vis).filter(e => !e.closest('svg')).filter(e => { const r = e.getBoundingClientRect(); return r.right > k.right + 0.5 || r.left < k.left - 0.5; }).map(ten); });
  const mau = c => { const m = c.match(/[0-9.]+/g) || [0, 0, 0, 0]; return [+m[0], +m[1], +m[2], m[3] === undefined ? 1 : +m[3]]; };
  const sang = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const nen = e => { for (let x = e; x; x = x.parentElement) { const c = mau(getComputedStyle(x).backgroundColor); if (c[3] >= 0.99) return c; } return [255, 255, 255, 1]; };
  const tp = [...l.querySelectorAll('*')].filter(vis).filter(e => !e.closest('[disabled]') && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => {
    const l1 = sang(mau(getComputedStyle(e).color)), l2 = sang(nen(e)); return {e: ten(e), tl: Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100}; }).filter(x => x.tl < 4.5);
  const nut = [...l.querySelectorAll('.ttd-nut, .ttd-doi')].filter(vis).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
  const tb = document.getElementById('tb-msg'), rb = tb && !tb.hidden && vis(tb) ? tb.getBoundingClientRect() : null;
  return {so_the: the.length, the: rt, so_de: de.length, de: de.slice(0, 5), so_vuot: vuot.length, vuot: vuot.slice(0, 5), cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1,
    so_tuong_phan: tp.length, tuong_phan: tp.slice(0, 5), co_khoa: !!(the[the.length - 1] && the[the.length - 1].querySelector('.ttd-khoa .lucide-lock')),
    nam_hien: [...l.querySelectorAll('.ttd-nam')].filter(vis).length, nut, doi_hien: vis(l.querySelector('.ttd-doi')), cam: matchMedia('(pointer: coarse)').matches,
    dau: ttdThe(D.md.nguon)[0], bao: rb ? {chu: tb.innerText.trim(), trong: rb.left >= 0 && rb['top'] >= 0 && rb.right <= innerWidth && rb.bottom <= innerHeight} : null}; })()`;
// M24 kéo bằng chuột thật (CDP Input.dispatchMouseEvent): tọa độ tính trong trang lúc chạy (chuot_tinh) – tay nắm thẻ ChatGPT → giữa thẻ
// Claude; rồi tay nắm tài khoản 02 thẻ Claude → dòng tài khoản 01. Theo dõi trong lúc kéo: thẻ đè thanh trái, đầu màn, cuộn.
const THEO_M24 = `const dau = document.getElementById('dau-man'), cuon = document.querySelector('#app .cuon-trong'), nav = document.querySelector('nav.menu').getBoundingClientRect();
  window.THEO = {dau0: dau ? dau.getBoundingClientRect()['top'] : null, cuon0: cuon ? cuon.scrollTop : 0, de_nav: 0, dau_lech: 0, troi: 0};
  document.addEventListener('pointermove', () => { const k = document.querySelector('#p13 .ttd-keo'); if (k) { const r = k.getBoundingClientRect(); THEO.de_nav = Math.max(THEO.de_nav, Math.round((nav.right - r.left) * 100) / 100); }
    if (dau) THEO.dau_lech = Math.max(THEO.dau_lech, Math.abs(Math.round((dau.getBoundingClientRect()['top'] - THEO.dau0) * 100) / 100)); if (cuon) THEO.troi = Math.max(THEO.troi, Math.abs(cuon.scrollTop - THEO.cuon0)); });`;
const KEO_M24 = `(() => { ${THEO_M24} const t = [...document.querySelectorAll('#ds-nguonai > .o-goi')], c = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left + r.width / 2), Math.round(r['top'] + r.height / 2)]; };
  const nC = document.querySelector('#ds-nguonai [data-ttd-the="chatgpt"]'), tC = t.find(e => e.querySelector('[data-ttd-the="claude"]'));
  const [x0, y0] = c(nC), [x1, y1] = c(tC), d = [['mousePressed', x0, y0]];
  for (let i = 1; i <= 8; i++) d.push(['mouseMoved', Math.round(x0 + (x1 - x0) * i / 8), Math.round(y0 + (y1 - y0) * i / 8)]);
  d.push(['mouseReleased', x1, y1]); return d; })()`;
const KEO_M24_TK = `(() => { ${THEO_M24} const g = document.querySelector('#ds-nguonai [data-ttd-tk="goi_claude_02"]'), r1 = document.querySelector('#ds-nguonai [data-ttd-tk="goi_claude_01"]').closest('.tk-dong, .vc-tk').getBoundingClientRect();
  const a = g.getBoundingClientRect(), x0 = Math.round(a.left + a.width / 2), y0 = Math.round(a['top'] + a.height / 2), y1 = Math.round(r1['top'] + r1.height / 2), d = [['mousePressed', x0, y0]];
  for (let i = 1; i <= 6; i++) d.push(['mouseMoved', x0, Math.round(y0 + (y1 - y0) * i / 6)]); d.push(['mouseReleased', x0, y1]); return d; })()`;
const DO_M24 = `(async () => { await new Promise(r => setTimeout(r, 300)); const l = document.getElementById('ds-nguonai'); const ds = ttdDs(D.md.nguon);
  const vis = e => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  return {a38: window.DEM_A38, dau: ttdThe(D.md.nguon)[0], tk02_truoc_01: ds.indexOf('goi_claude_02') < ds.indexOf('goi_claude_01'), theo: window.THEO || null,
    cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1, cam: matchMedia('(pointer: coarse)').matches,
    nam_hien: [...l.querySelectorAll('.ttd-nam')].filter(vis).length, nut: [...l.querySelectorAll('.ttd-nut, .ttd-doi')].filter(vis).map(e => Math.round(Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height)))}; })()`;

// M22, M27 (0.11.0 P19: PD85, PD84, PD117, PD118; QĐ707, QĐ709, QĐ710, QĐ714, QĐ715, QĐ716, QĐ575, QĐ678). Dữ liệu giả (SỐ MẪU – khuôn tin
// phu_json 'xin_duyet' / 'ket_duyet' PD80, PD81; tệp tin AI {ten, co, con, xem, qua_lon} PD83) vẽ bằng veTin() của trang – không ghi máy chủ.
const XD_TIN = (id, dau, cong, tep, canh, nguon) => ({id, vai: 'hethong', noidung: '', trangthai: 'dung', luc: '2026-11-29T14:01:00+07:00',
  phu: {loai: 'xin_duyet', dau, ten_congcu: cong, tomtat: tep, luot_goc: 'g-' + dau, canh_bao_tep: canh, canh_bao_nguon: nguon}});
const XD_KET = (dau, kq) => ({id: 'k-' + dau, vai: 'hethong', noidung: '', trangthai: 'dung', luc: '2026-11-29T14:05:00+07:00', phu: {loai: 'ket_duyet', dau, kq}});
const XD_AI = {id: 'a1', vai: 'ai', noidung: 'Đã tạo tệp CSV (mở được bằng Excel) và 01 trang HTML có bảng, biểu đồ cột theo shop.', trangthai: 'xong',
  luc: '2026-11-29T14:06:00+07:00', tep: [{ten: 'Baocao_Doanhthu_T11.csv', co: 3000, con: true, xem: false, qua_lon: false},
    {ten: 'Baocao_Doanhthu_T11.html', co: 12000, con: true, xem: true, qua_lon: false}]};
const XD_MAU = JSON.stringify([
  {id: 'h1', vai: 'nguoi', noidung: 'Lập bảng doanh thu tháng 11 theo từng shop, xuất ra tệp để mình mở bằng Excel.', luc: '2026-11-29T14:00:00+07:00'},
  XD_TIN('x1', 'd1', 'Write', 'Baocao_Doanhthu_T11.csv', null, true), XD_KET('d1', 'cho_phep'), XD_AI,
  XD_TIN('x2', 'd2', 'Write', 'Baocao_Doanhthu_T11.html', 'trang_web', true), XD_KET('d2', 'tu_choi'),
  XD_TIN('x3', 'd3', 'Edit', 'Ghichu_Doanhthu.md', null, false), XD_KET('d3', 'bo_qua'),
  XD_TIN('x4', 'd4', 'Write', 'Baocao_Cu.csv', null, false), XD_KET('d4', 'het_han'),
  XD_TIN('x6', 'd6', 'Write', 'Baocao_Doanhthu_T12.csv', null, false),   // chờ hạn mức (D.xdHm)
  XD_TIN('x5', 'd5', 'Write', 'Tonghop_Doanhthu_Theo_Shop.sh', 'tep_lenh', true)]);   // chờ, cảnh báo tệp lệnh + D05
const DAT_XD = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  D.htId = 'ht-mau'; D.xdHm = {d6: new Date(Date.now() + 2 * 3600e3).toISOString()}; veTin(JSON.parse(${JSON.stringify(XD_MAU)})); await ngu(400); })()`;
const TUONG_PHAN = `const mau = c => { const m = c.match(/[0-9.]+/g) || [0, 0, 0, 0]; return [+m[0], +m[1], +m[2], m[3] === undefined ? 1 : +m[3]]; };
  const sang = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const nen = e => { for (let x = e; x; x = x.parentElement) { const c = mau(getComputedStyle(x).backgroundColor); if (c[3] >= 0.99) return c; } return [255, 255, 255, 1]; };
  const tl = (a, b) => { const l1 = sang(a), l2 = sang(b); return Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100; };`;
// M22: 0 đè (cách M01 – cặp lá / nút không lồng nhau giao > 1 px), 0 tràn khỏi khối / vùng tin, 0 chữ bị cắt, chữ ≥ 4,5:1, icon + viền nút ≥ 3:1,
// nút ≥ 44 × 44 ở 390, 0 vạch màu sát mép trái (QĐ575). Viền thẻ (--ke) là đường trang trí như mọi thẻ của app – không tính 3:1.
const DO_M22 = `(async () => { ${CONG_CU} ${TUONG_PHAN}
  const k = document.getElementById('ds-tin'); if (!k || !vis(k)) return {loi_man: 'chưa hiện #ds-tin'}; const rk = k.getBoundingClientRect();
  const goc = [...k.querySelectorAll('.xd-tin, .xd-chip')].filter(vis), tat = goc.flatMap(b => [b, ...b.querySelectorAll('*')]).filter(e => vis(e) && !e.closest('svg'));
  const bam = tat.filter(e => e.matches('button, a')), la = tat.filter(e => bam.includes(e) || (e.children.length === 0 && (e.textContent || '').trim()) || e.tagName === 'svg');
  const hop = e => e.getBoundingClientRect(), de = [];
  for (let i = 0; i < la.length; i++) for (let j = i + 1; j < la.length; j++) { const a = la[i], b = la[j]; if (a.contains(b) || b.contains(a)) continue;
    const x = hop(a), y = hop(b), w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
    if (w > 1 && h > 1) de.push(ten(a) + ' × ' + ten(b)); }
  const vuot = tat.filter(e => { const r = hop(e), c = (e.parentElement && e.parentElement.closest('.xd-the, .xd-gon, .xd-chip')) || k, q = c.getBoundingClientRect();
    return r.right > q.right + 0.5 || r.left < q.left - 0.5 || r.right > rk.right + 0.5; }).map(ten);
  const cat = tat.filter(e => { const s = getComputedStyle(e); return s.textOverflow !== 'ellipsis' && s.overflowX !== 'visible' && e.scrollWidth > e.clientWidth + 1; }).map(ten);
  const chu = tat.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => ({e: ten(e), tl: tl(mau(getComputedStyle(e).color), nen(e))})).filter(x => x.tl < 4.5);
  const ico = [...k.querySelectorAll('.xd-tin svg, .xd-chip svg')].filter(vis).map(e => ({e: ten(e.parentElement) + ' svg', tl: tl(mau(getComputedStyle(e).color), nen(e.parentElement))})).filter(x => x.tl < 3);
  const vien = bam.filter(e => e.classList.contains('btn-phu')).map(e => ({e: ten(e), tl: tl(mau(getComputedStyle(e).borderTopColor), nen(e.parentElement))})).filter(x => x.tl < 3);
  const trai = tat.filter(e => { const s = getComputedStyle(e), l = parseFloat(s.borderLeftWidth), r = parseFloat(s.borderRightWidth);
    return (l >= 2 && l > r) || (l > 0 && s.borderLeftColor !== s.borderRightColor && r > 0) || /inset/.test(s.boxShadow); }).map(ten);
  const nut = [...k.querySelectorAll('[data-xd-duyet], .xd-chip .btn')].filter(vis).map(e => [Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)]);
  return {so_the: k.querySelectorAll('.xd-the').length, so_gon: k.querySelectorAll('.xd-gon').length, so_nut_duyet: k.querySelectorAll('[data-xd-duyet]').length,
    so_chip: k.querySelectorAll('.xd-chip').length, so_xem: k.querySelectorAll('[data-xt-xem]').length, mo_mh: (k.innerText || '').includes('Mở Mô hình AI'),
    so_de: de.length, de: de.slice(0, 5), so_vuot: vuot.length, vuot: vuot.slice(0, 5), so_cat: cat.length, cat: cat.slice(0, 5),
    so_tuong_phan: chu.length, tuong_phan: chu.slice(0, 5), so_icon: ico.length, icon: ico.slice(0, 5), so_vien: vien.length, vien: vien.slice(0, 5),
    so_vach_trai: trai.length, vach_trai: trai.slice(0, 5), nut, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;
// M26 (0.11.0 P21 T4-08: PD112–PD114, M26; QĐ711, QĐ712, QĐ575, QĐ678; bản vẽ CDO VE704_04, Q704_kn_*; CDO-C4-DOICHIEU (1)). Dữ liệu
// giả (SỐ MẪU – khuôn tin 'de_xuat_kynang' + `dxk` của trochuyen.xem, dữ liệu A40 kynang.xem_de_xuat_trochuyen) vẽ bằng veTin() của
// trang – không ghi máy chủ: 05 thẻ (tạo mới thân 12.000 ký tự · nâng cấp trước / sau · lỗi khuôn · cảnh báo · chuỗi F2) + 02 dòng
// gọn (hết hạn · đã lưu); `chu` = tài khoản Chủ (02 nút / thẻ) hay không (K17, 0 nút).
const DXK_DX = (n, k) => ({ma_dx: '01J00000000000000000000M2' + n, ma: 'ky-nang-' + n, ten: 'Kỹ năng mẫu ' + n, mota: 'Mô tả mẫu ' + n + '.',
  khinao: 'Hành động – soát · Đối tượng – kho · Cách làm – từng bước', kieu_dx: 'moi', het_han: '2026-12-03T14:30:00+07:00', trangthai: 'cho',
  phienban_goc: null, da_sua: [], dien_tu_ban_dang: [], canh_bao: [], loi: [], duyet_duoc: true, than: '# Kỹ năng mẫu ' + n + '\n\nBước 1. Đọc bảng.\n', ...k});
const DXK_F2 = '<script>alert(1)</script> <img src=x onerror=alert(2)> </div><button>bam</button> &lt;b&gt;';
const DXK_DS = [
  DXK_DX(1, {than: ('# Kỹ năng mẫu 1\n\n' + 'Bước mẫu của thân dài. '.repeat(600)).slice(0, 12000)}),
  DXK_DX(2, {kieu_dx: 'nangcap', phienban_goc: 2, than: undefined, than_giu: false, so: [
    {truong: 'khinao', truoc: [['=', 'Khi cần phân tích doanh thu, chi phí theo tháng'], ['-', '.']], sau: [['=', 'Khi cần phân tích doanh thu, chi phí theo tháng'], ['+', ' hoặc so với cùng kỳ.']]},
    {truong: 'Thân', truoc: [['-', '4. Ghi kết luận 03 dòng.']], sau: [['+', '4. So với cùng kỳ năm trước, ghi % tăng giảm từng shop.\n5. Ghi kết luận 03 dòng.']]}]}),
  DXK_DX(3, {loi: [{dong: 5, ma_loi: 'mota_dai', chu: 'Dòng 5: mô tả dài 176 ký tự, tối đa 150.', cach_sua: 'Rút 26 ký tự; đưa ví dụ xuống mục "Khi nào dùng".'}], duyet_duoc: false}),
  DXK_DX(4, {canh_bao: [{loai: 'duong_tep', so: 1, mau: ['../Baocao/xuat.ps1']}, {loai: 'tep_chay', so: 1, mau: ['.ps1']},
    {loai: 'dia_chi_web', so: 1, mau: ['example.com']}, {loai: 'tra_web'}]}),
  DXK_DX(5, {ten: DXK_F2, mota: DXK_F2, khinao: DXK_F2, than: '# F2\n\n' + DXK_F2 + '\n'})];
const DXK_TIN = (dx, tt, k) => ({id: 'hx' + dx.ma_dx.slice(-2), vai: 'hethong', noidung: '', trangthai: 'xong', luc: '2026-11-30T14:30:00+07:00',
  phu: {loai: 'de_xuat_kynang', ma_dx: dx.ma_dx, ma: dx.ma, kieu_dx: dx.kieu_dx, ten: dx.ten.slice(0, 80), so_loi: dx.loi.length, canh_bao: []},
  dxk: {trangthai: tt, het_han: dx.het_han, ...k}});
const DXK_MAU = JSON.stringify([
  {id: 'h1', vai: 'nguoi', noidung: 'Tạo kỹ năng kiểm hàng tồn dưới mức an toàn, mỗi sáng thứ Hai mình sẽ dùng.', luc: '2026-11-30T14:29:00+07:00'},
  {id: 'a1', vai: 'ai', noidung: 'Tôi đã soạn kỹ năng mới theo khuôn kỹ năng của phần mềm.', trangthai: 'xong', luc: '2026-11-30T14:30:00+07:00'},
  ...DXK_DS.map(d => DXK_TIN(d, 'cho')),
  DXK_TIN(DXK_DX(6, {}), 'het_han'), DXK_TIN(DXK_DX(7, {}), 'da_luu', {phienban: 3})]);
const DAT_DXK = chu => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  D.htId = 'ht-mau'; D.vaiTro = ${chu ? "'chu'" : "'nhanvien'"}; D.dxkMo = {}; D.dxk = {};
  for (const d of JSON.parse(${JSON.stringify(JSON.stringify(DXK_DS))})) D.dxk[d.ma_dx] = d;
  veTin(JSON.parse(${JSON.stringify(DXK_MAU)})); await ngu(400); })()`;
// M26: như M22 (0 đè, 0 tràn, 0 cắt, chữ ≥ 4,5:1, icon + viền nút ≥ 3:1, 0 vạch mép trái) + thẻ ≤ 720 px, mép trái thẻ = mép trái chữ tin AI
// (≤ 1 px); 390: bảng Trước · Sau 01 cột + nhãn, 02 nút cao ≥ 44; F2: 0 phần tử lạ trong thẻ F2; đầu màn đứng yên + ô nhập không bị
// che khi bấm Xem toàn văn / Thu gọn (M02, M03 – Cửa 0 QĐ681 (3)).
const DO_M26 = `(async () => { ${CONG_CU} ${TUONG_PHAN} const ngu = ms => new Promise(r => setTimeout(r, ms));
  const k = document.getElementById('ds-tin'); if (!k || !vis(k)) return {loi_man: 'chưa hiện #ds-tin'}; const rk = k.getBoundingClientRect();
  const goc = [...k.querySelectorAll('.dxk-tin')].filter(vis), tat = goc.flatMap(b => [b, ...b.querySelectorAll('*')]).filter(e => vis(e) && !e.closest('svg'));
  const bam = tat.filter(e => e.matches('button, a')), la = tat.filter(e => bam.includes(e) || (e.children.length === 0 && (e.textContent || '').trim()) || e.tagName === 'svg');
  const hop = e => e.getBoundingClientRect(), de = [];
  for (let i = 0; i < la.length; i++) for (let j = i + 1; j < la.length; j++) { const a = la[i], b = la[j]; if (a.contains(b) || b.contains(a)) continue;
    const x = hop(a), y = hop(b), w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
    if (w > 1 && h > 1) de.push(ten(a) + ' × ' + ten(b)); }
  const vuot = tat.filter(e => { const r = hop(e), c = (e.parentElement && e.parentElement.closest('.dxk-the, .dxk-gon, .dxk-bao, .dxk-nhac')) || k, q = c.getBoundingClientRect();
    return r.right > q.right + 0.5 || r.left < q.left - 0.5 || r.right > rk.right + 0.5; }).map(ten);
  const cat = tat.filter(e => { const s = getComputedStyle(e); return s.textOverflow !== 'ellipsis' && s.overflowX !== 'visible' && !e.classList.contains('dxk-thu')
    && !e.classList.contains('chu-an') && e.scrollWidth > e.clientWidth + 1; }).map(ten);   // .chu-an: chữ ẩn cho trình đọc màn hình (PD40) – cố ý 1 px
  const chu = tat.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => ({e: ten(e), tl: tl(mau(getComputedStyle(e).color), nen(e))})).filter(x => x.tl < 4.5);
  const ico = [...k.querySelectorAll('.dxk-tin svg')].filter(vis).map(e => ({e: ten(e.parentElement) + ' svg', tl: tl(mau(getComputedStyle(e).color), nen(e.parentElement))})).filter(x => x.tl < 3);
  const vien = bam.filter(e => e.classList.contains('btn-phu')).map(e => ({e: ten(e), tl: tl(mau(getComputedStyle(e).borderTopColor), nen(e.parentElement))})).filter(x => x.tl < 3);
  const trai = tat.filter(e => { const s = getComputedStyle(e), l = parseFloat(s.borderLeftWidth), r = parseFloat(s.borderRightWidth);
    return (l >= 2 && l > r) || (l > 0 && s.borderLeftColor !== s.borderRightColor && r > 0) || /inset/.test(s.boxShadow); }).map(ten);
  const the = [...k.querySelectorAll('.dxk-the')].filter(vis), noi = k.querySelector('.tn.ai .tn-noi');
  const mep = noi ? Math.max(0, ...the.map(t => Math.abs(hop(t).left - hop(noi).left))) : null;
  const so = k.querySelector('.dxk-so'), cot = so ? getComputedStyle(so).gridTemplateColumns.split(' ').length : 0;
  const nhan = [...k.querySelectorAll('.dxk-so-nhan')].filter(vis).length;
  const f2 = the.find(t => (t.innerText || '').includes('<script>'));
  const la_f2 = f2 ? f2.querySelectorAll('script, img, iframe, [onerror], [onclick]').length + [...f2.querySelectorAll('button')].filter(b => !Object.keys(b.dataset).some(x => x.startsWith('dxk'))).length : -1;
  const nut = [...k.querySelectorAll('[data-dxk-luu], [data-dxk-tuchoi]')].filter(vis).map(e => [Math.round(hop(e).width), Math.round(hop(e).height)]);
  const o = document.getElementById('tc-o'), dau = document.querySelector('#p08 .tc-dau'), mo = k.querySelector('[data-dxk-mo]');
  // CDO T408-SOAT-KQ: (1) đã lưu – khối nhắc tải riêng, chữ + nút cùng hàng (1440); (2) nút Xem toàn văn cao; (3) "bản N" không tách
  // dòng (Range qua từng cụm); (4) thân thu gọn = số dòng tròn; (5) cột tên Trước · Sau
  const nhac = [...k.querySelectorAll('.dxk-nhac')].filter(vis);
  const nhac_hang = nhac.map(b => { const s = b.querySelector(':scope > span'), n = b.querySelector('.btn'); if (!s || !n) return false;
    const a = hop(s), c = hop(n); return Math.min(a.bottom, c.bottom) - Math.max(a['top'], c['top']) > 0; });
  const mo_cao = mo ? Math.round(hop(mo).height * 10) / 10 : null;
  const ban_tach = [...k.querySelectorAll('.dxk-ten, .dxk-gon')].filter(vis).flatMap(e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), ra = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) { const re = /bản\\s\\d+/g; for (let m = re.exec(n.textContent); m; m = re.exec(n.textContent)) {
      const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
      if (new Set([...r.getClientRects()].map(q => Math.round(q['top']))).size > 1) ra.push(m[0]); } } return ra; });
  const thu_dong = [...k.querySelectorAll('.dxk-thu')].filter(vis).map(e => { const s = getComputedStyle(e);
    return Math.round((e.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom)) / parseFloat(s.lineHeight) * 100) / 100; });
  const cot_ten = so ? Math.round(parseFloat(getComputedStyle(so).gridTemplateColumns.split(' ')[0])) : null;
  let lech = null, lech_the = null, che = 0;
  if (mo && dau) { const d0 = hop(dau)['top'], t0 = hop(mo.closest('.dxk-the'))['top']; mo.click(); await ngu(400);
    const t1 = k.querySelector('.dxk-the'); lech = Math.abs(hop(dau)['top'] - d0); lech_the = t1 ? Math.abs(hop(t1)['top'] - t0) : null;
    if (o && vis(o)) { const ro = hop(o); che = [...k.querySelectorAll('.dxk-tin *')].filter(vis).filter(e => { const r = hop(e); return r.bottom > ro['top'] + 1 && r['top'] < ro.bottom - 1 && r.right > ro.left && r.left < ro.right && getComputedStyle(e).position === 'fixed'; }).length; }
    const m2 = k.querySelector('[data-dxk-mo]'); if (m2) { m2.click(); await ngu(300); } }
  return {so_the: the.length, so_gon: k.querySelectorAll('.dxk-gon').length, so_nut: k.querySelectorAll('[data-dxk-luu]').length,
    so_k17: (k.innerText || '').replace(/\\u00a0/g, ' ').split('Chỉ tài khoản Chủ lưu kỹ năng.').length - 1, so_tai: k.querySelectorAll('[data-dxk-tep]').length,
    mo_mh: (k.innerText || '').includes('Mở Mô hình AI'), tn_bao: k.querySelectorAll('.tn-bao').length,
    rong: Math.round(Math.max(0, ...the.map(t => hop(t).width))), mep, cot, nhan, la_f2, lech, lech_the, che,
    so_nhac: nhac.length, nhac_hang, mo_cao, ban_tach, thu_dong, cot_ten,
    so_de: de.length, de: de.slice(0, 5), so_vuot: vuot.length, vuot: vuot.slice(0, 5), so_cat: cat.length, cat: cat.slice(0, 5),
    so_tuong_phan: chu.length, tuong_phan: chu.slice(0, 5), so_icon: ico.length, icon: ico.slice(0, 5), so_vien: vien.length, vien: vien.slice(0, 5),
    so_vach_trai: trai.length, vach_trai: trai.slice(0, 5), nut, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;
// M27: mở khung xem bằng nút Xem thật ở chip (tin AI mẫu); kéo đường ngăn bằng chuột thật (CDP), có đoạn chuột đi qua iframe. Trang trong
// khung: nguồn A37 của máy thử; ca hoạt ảnh (F3 d) gắn srcdoc có hoạt ảnh CSS – XT.tai = -9 để lần tải srcdoc không bị coi là "tự chuyển" (H4).
const MO_XT = (rong, thu) => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_tc_xem_rong'); ${thu ? "localStorage.setItem('igm360_tc_thu', '" + thu + "');" : "localStorage.removeItem('igm360_tc_thu');"}
    ${rong ? "localStorage.setItem('igm360_tc_xem_rong', '" + rong + "');" : ''} } catch (e) {}
  window.dispatchEvent(new Event('resize')); await ngu(200);
  D.htId = 'ht-mau'; veTin(JSON.parse(${JSON.stringify(JSON.stringify([XD_AI]))})); await ngu(200);
  const b = document.querySelector('[data-xt-xem]'); if (b) { b.click(); await ngu(700); }
  window.THEO = {mau: [], dau0: null, lech: 0, cuon: 0}; const dau = document.querySelector('#p08 .tc-dau');
  document.addEventListener('pointerdown', ev => { if (!ev.target.closest('.xt-vach')) return; THEO.x0 = ev.clientX; THEO.w0 = XT ? XT.rong : null; THEO.dau0 = dau.getBoundingClientRect()['top']; });
  document.addEventListener('pointermove', ev => { if (THEO.x0 === undefined || !XT) return; const k = XT.el.getBoundingClientRect(), g = document.querySelector('#p08 .tc-giua');
    const toi = g.clientWidth - 488, mong = Math.max(400, Math.min(toi, Math.round(THEO.w0 - (ev.clientX - THEO.x0))));
    THEO.mau.push([Math.round(ev.clientX), Math.round(k.width), mong]); THEO.lech = Math.max(THEO.lech, Math.abs(dau.getBoundingClientRect()['top'] - THEO.dau0));
    THEO.cuon = Math.max(THEO.cuon, document.scrollingElement.scrollLeft, document.querySelector('#p08 .tc-than').scrollLeft); }); })()`;
const HOAT_ANH = `(async () => { if (!XT || !XT.khung) return; XT.tai = -9; XT.khung.srcdoc = '<!doctype html><style>body{margin:0;font:14px sans-serif}.o{width:120px;height:40px;background:#1456F0;animation:c 1s linear infinite alternate}@keyframes c{to{transform:translateX(300px)}}</style><div class=o></div><p>Trang mẫu có hoạt ảnh</p>';
  await new Promise(r => setTimeout(r, 500)); })()`;
// tọa độ kéo tính trong trang: tâm đường ngăn → lần lượt dịch dx (px, dương = sang phải, đi qua iframe); tha = thả chuột ở điểm cuối
const KEO_XT = (ds, tha = true) => `(() => { const v = document.querySelector('#p08 .xt-vach'); if (!v) return []; const r = v.getBoundingClientRect(), x = Math.round(r.left + r.width / 2), y = Math.round(r['top'] + r.height / 2);
  const d = [['mouseMoved', x, y], ['mousePressed', x, y]]; let cuoi = x; for (const dx of ${JSON.stringify(ds)}) { const n = 6, tu = cuoi; for (let i = 1; i <= n; i++) d.push(['mouseMoved', Math.round(tu + (x + dx - tu) * i / n), y]); cuoi = x + dx; }
  if (${tha}) d.push(['mouseReleased', cuoi, y]); return d; })()`;
const DO_M27 = `(async () => { ${CONG_CU} await new Promise(r => setTimeout(r, 300));
  const p = document.getElementById('p08'), g = p.querySelector('.tc-giua'), tr = p.querySelector('.tc-trai'), k = p.querySelector('.xt-khung'), v = p.querySelector('.xt-vach');
  const dau = p.querySelector('.tc-dau'), o = document.getElementById('tc-o'), menu = document.querySelector('nav.menu'), B = e => e ? e.getBoundingClientRect() : null;
  const rg = B(g), rk = vis(k) ? B(k) : null, rv = vis(v) ? B(v) : null, rd = B(dau), rt = B(tr), khoi = g.clientWidth;
  let khoa = {}; try { khoa = {thu: localStorage.getItem('igm360_tc_thu'), xem: localStorage.getItem('igm360_tc_xem_rong')}; } catch (e) {}
  const ke = v ? getComputedStyle(v, '::before') : null, ro = o ? B(o) : null;
  const tam = ro ? document.elementFromPoint(ro.left + ro.width / 2, ro['top'] + ro.height / 2) : null, ifr = k && k.querySelector('iframe');
  const mau = (window.THEO && THEO.mau) || [], lech_mau = mau.reduce((m, x) => Math.max(m, Math.abs(x[1] - x[2])), 0);
  return {mo: !!rk, phu: p.classList.contains('xt-phu'), khoi, khung: rk ? Math.round(rk.width * 100) / 100 : null, cuoc: Math.round(rd.width * 100) / 100,
    md_tinh: Math.min(khoi - 488, Math.max(400, Math.round(khoi * 0.55))), vach_hien: !!rv, vach_rong: rv ? Math.round(rv.width) : null,
    khe: rk && rv ? Math.round((rk.left - rd.right) * 100) / 100 : null, trong_khoi: rk ? (p.classList.contains('xt-phu') || (rk.left >= rg.left - 0.5 && rk.right <= rg.right + 0.5 && rk['top'] >= rg['top'] - 0.5 && rk.bottom <= rg.bottom + 0.5)) : null,
    phu_khoi: rk && p.classList.contains('xt-phu') ? [Math.round(rk.left - rg.left), Math.round(rg.right - rk.right), Math.round(rk['top'] - rg['top']), Math.round(rg.bottom - rk.bottom)] : null,
    toan_man: rk ? [Math.round(rk.left), Math.round(rk['top']), Math.round(rk.width), Math.round(rk.height), innerWidth, innerHeight] : null,
    ke: ke ? [ke.width, ke.backgroundColor] : null, sandbox: ifr ? ifr.getAttribute('sandbox') : null, lai_hien: vis(p.querySelector('.xt-lai')),
    dang_thu: !!k && k.classList.contains('xt-dang-thu'), do_mo: k ? getComputedStyle(k).opacity : null, goi_hien: vis(p.querySelector('.xt-goi')),
    cot: Math.round(rt.width * 100) / 100, thu: p.classList.contains('thu-cot'), khoa, cam: matchMedia('(pointer: coarse)').matches,
    thang_hang: rt && vis(tr) ? [Math.round((rg['top'] - rt['top']) * 100) / 100, Math.round((rg.bottom - rt.bottom) * 100) / 100] : null,
    thang_menu: menu && vis(menu) ? [Math.round((rg['top'] - B(menu)['top']) * 100) / 100, Math.round((rg.bottom - B(menu).bottom) * 100) / 100] : null,
    o_nhap_lo: !o || !vis(o) ? null : !!tam && (tam === o || o.contains(tam)), so_mau: mau.length, lech_mau, dau_lech: window.THEO ? Math.round(THEO.lech * 100) / 100 : 0,
    cuon: window.THEO ? THEO.cuon : 0, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1, mau: mau.slice(0, 3)}; })()`;
// sau ca molai: bấm Xem lại (nút chip) trong bước đo – mở lại phải đúng số đã lưu 520
const DO_M27_MOLAI = `(async () => { const a = window.XT; const b = document.querySelector('[data-xt-xem]'); if (b) { b.click(); await new Promise(r => setTimeout(r, 600)); } return {...(await ${DO_M27}), dong_truoc: !a}; })()`;
const CA_M27 = (kho) => { const c = (ten, them) => ({ten: 'M27_' + ten, kho, chedo: CHEDO, cam: !!them.cam, cho: 2200, cho_sau: 400, do: DO_M27, anh: kho[0] === 1440 && !them.khong_anh, ...them});
  const mo = (r, t) => NOI(MO('08'), MO_XT(r, t));
  if (kho[2]) return [c('md_cam', {truoc: mo(), cam: true}), c('md_cam_ngang', {kho: [844, 390, true], truoc: mo(), cam: true}),
    c('md_cam_1024', {kho: [1024, 768, true], truoc: mo(), cam: true})];   // F4: 390 × 844, 844 × 390, 1024 × 768 cảm ứng
  const ds = [c('md', {truoc: mo()})];
  if (kho[0] === 1024) return ds;   // khối < 888: phủ cả khối – không đường ngăn
  ds.push(c('keo', {truoc: mo(), chuot_tinh: KEO_XT([kho[0] === 1440 ? 160 : 50])}),   // 1280: mặc định = tối đa 470 → chỉ kéo hẹp, 50 px chưa tới điểm tự đóng
    c('phim', {truoc: NOI(mo(), `(async () => { document.querySelector('#p08 .xt-vach').focus(); })()`), phim: ['ArrowRight', 'ArrowRight']}),
    c('dup', {truoc: mo('500'), chuot_tinh: `(() => { const v = document.querySelector('#p08 .xt-vach').getBoundingClientRect(), x = Math.round(v.left + 4), y = Math.round(v['top'] + v.height / 2);
      return [['mouseMoved', x, y], ['mousePressed', x, y, 1], ['mouseReleased', x, y, 1], ['mousePressed', x, y, 2], ['mouseReleased', x, y, 2]]; })()`}));
  if (kho[0] !== 1440) return ds;
  ds.push(c('tai_lai', {truoc: mo(), chuot_tinh: KEO_XT([100]), tai_lai: true, truoc_sau_tai: NOI(MO('08', false), `(async () => { D.htId = 'ht-mau'; veTin(JSON.parse(${JSON.stringify(JSON.stringify([XD_AI]))}));
      await new Promise(r => setTimeout(r, 200)); document.querySelector('[data-xt-xem]').click(); await new Promise(r => setTimeout(r, 600)); })()`)}),
    c('sap', {truoc: mo(), chuot_tinh: KEO_XT([300], false)}), c('dong', {truoc: mo(), chuot_tinh: KEO_XT([300])}), c('ve', {truoc: mo(), chuot_tinh: KEO_XT([300, 165])}),
    c('molai', {truoc: mo('520'), chuot_tinh: KEO_XT([300]), do: DO_M27_MOLAI}),
    c('thu_san', {truoc: mo(null, '1')}), c('hoat_anh', {truoc: NOI(mo(), HOAT_ANH), chuot_tinh: KEO_XT([120, -60, 200])}));
  return ds; };
// M25 (0.11.0 P19 PD84 – QĐ710 cách A; PTD-22 5.5 ca (a)–(l), (n)–(p); S2, S3 QA): dữ liệu do maythu_ci.gieo_m25 gieo trên máy thử (cuộc m25-ht,
// tin AI m25-ai có 07 tệp: 0 thu_cachly.html, 1 tu_chuyen.html, 2 hinh.svg, 3 lon.html (5 MB), 4 qua_lon.html (5 MB + 1), 5 baocao.csv, 6 chay.sh).
// Trang mẫu chạy trong khung thật (đường A37 thật) gửi kết quả bằng postMessage; máy nghe 127.0.0.1:CONG_NGHE (bộ đo mở) đếm mọi yêu cầu
// trang gửi ra – phải 0. Số máy nghe nhận được gắn vào kết quả từng ca lúc đo (getter `do`).
const CONG_NGHE = Number(process.env.CONG_NGHE || 8393), NGHE = [];
if (BAI.includes('M25')) { const { createServer } = await import('node:http');
  const sv = createServer((q, r) => { NGHE.push(q.method + ' ' + q.url); r.writeHead(204); r.end(); }); sv.on('upgrade', (q, s) => { NGHE.push('WS ' + q.url); s.destroy(); });
  await new Promise((ok, loi) => { sv.once('error', loi); sv.listen(CONG_NGHE, '127.0.0.1', ok); }); sv.unref(); }
const MO_M25 = so => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  window.KQ25 = null; window.addEventListener('message', e => { if (e.data && e.data.m25) window.KQ25 = e.data.m25; });
  window.URL0 = location.href; await moHt('m25-ht'); ve(); await ngu(500); window.TAI_MS = null;
  const b = [...document.querySelectorAll('[data-xt-xem]')].find(x => x.dataset.xtSo === '${so}'); const t0 = performance.now();
  if (b) { b.click(); const f = XT && XT.khung; if (f) f.addEventListener('load', () => { if (window.TAI_MS === null) window.TAI_MS = Math.round(performance.now() - t0); }); }
  await ngu(3000); })()`;
const DO_M25 = `(async () => { const p = document.getElementById('p08'), k = p.querySelector('.xt-khung'), f = k && k.querySelector('iframe'), a = k && k.querySelector('img.xt-anh');
  const tb = document.getElementById('tb-msg'), o = document.getElementById('tc-o'), ro = o && o.getBoundingClientRect(), tam = ro ? document.elementFromPoint(ro.left + ro.width / 2, ro['top'] + ro.height / 2) : null;
  return {kq: window.KQ25, mo: !!k, sandbox: f ? f.getAttribute('sandbox') : null, referrer: f ? f.getAttribute('referrerpolicy') : null, khung_con: !!f, go: !!(k && k.querySelector('.xt-go')),
    chu_go: k && k.querySelector('.xt-go') ? k.querySelector('.xt-go').innerText.replace(/\\s+/g, ' ').trim() : null, tai_ve: !!(k && k.querySelector('.xt-dau a[download]')),
    anh_rong: a ? a.naturalWidth : null, url_giu: location.href === window.URL0, bao_noi: !!tb && !tb.hidden && tb.getClientRects().length > 0, tai_ms: window.TAI_MS,
    tai_ms_mang: (e => e ? Math.round(e.responseEnd - e.startTime) : null)(performance.getEntriesByType('resource').filter(x => x.name.includes('/xem/')).pop()),
    phu: p.classList.contains('xt-phu'), o_nhap_lo: !o || !ro || ro.width === 0 ? null : !!tam && (tam === o || o.contains(tam))}; })()`;
const DO_M25_DUONG = `(async () => { const s = async u => (await fetch(u, {credentials: 'same-origin'})).status, t = '/api/trochuyen/tin/';
  const x = (D.tin || []).find(y => y.id === 'm25-ai') || {};
  return {khac_xem: await s(t + 'm25-ai-khac/xem/0'), khac_tai: await s(t + 'm25-ai-khac/tep/0'), sh_xem: await s(t + 'm25-ai/xem/6'), csv_xem: await s(t + 'm25-ai/xem/5'),
    qua_lon: await s(t + 'm25-ai/xem/4'), lon: await s(t + 'm25-ai/xem/3'), tai_sh: await s(t + 'm25-ai/tep/6'),
    so_xem: document.querySelectorAll('[data-xt-xem]').length, tep: (x.tep || []).map(y => [y.ten, y.xem, y.qua_lon, y.con])}; })()`;
const DO_M25_TAB = `(async () => { let c; try { c = document.cookie; } catch (e) { c = e.name; } let l; try { l = localStorage.length; } catch (e) { l = e.name; }
  return {nguon: self.origin, cookie: c, kho: l, chay: document.documentElement.getAttribute('data-chay'), tieude: document.title}; })()`;
const CA25 = (ten, kho, truoc, doBt, them = {}) => { const c = {ten: 'M25_' + ten, kho, chedo: CHEDO, cho: 2200, cho_sau: 600, anh: kho[0] === 1440 && !!them.anh, ...them}; let moc = 0;
  Object.defineProperty(c, 'truoc', {enumerable: true, get() { moc = NGHE.length; return truoc; }});
  Object.defineProperty(c, 'do', {enumerable: true, get() { return '(async () => { const g = await ' + doBt + '; return {...g, nghe: ' + JSON.stringify(NGHE.slice(moc)) + '}; })()'; }});
  return c; };
const CA_M25 = kho => { const ds = [CA25('cachly', kho, NOI(MO('08'), MO_M25(0)), DO_M25, {anh: true})];
  if (kho[0] !== 1440) return ds;
  return [...ds, CA25('tu_chuyen', kho, NOI(MO('08'), MO_M25(1)), DO_M25, {anh: true}), CA25('svg', kho, NOI(MO('08'), MO_M25(2)), DO_M25),
    CA25('lon_5mb', kho, NOI(MO('08'), MO_M25(3)), DO_M25), CA25('duong', kho, NOI(MO('08'), `(async () => { await moHt('m25-ht'); ve(); })()`), DO_M25_DUONG),
    CA25('tab_html', kho, null, DO_M25_TAB, {duong: '/api/trochuyen/tin/m25-ai/xem/0'}), CA25('tab_svg', kho, null, DO_M25_TAB, {duong: '/api/trochuyen/tin/m25-ai/xem/2'})]; };

// M29 (0.11.0 P13 T3-06: QĐ725 (3); bản vẽ VE-P13; QĐ575, QĐ678; Cửa 0 QĐ681 (3) – 03 bài đo đè, đầu màn đứng yên, ô nhập). Dữ liệu giả (SỐ MẪU – khuôn
// tin `da_tom`, `phu.bo_luot`, bản tóm GET …/bantom của T3-06) vẽ bằng veTin() + hàm khối P13 của trang – không ghi máy chủ. Trạng thái: tom (dòng báo +
// Xem bản tóm), hop (hộp bản tóm), menu / menu_tat (bấm nút ⋯ thật), tran (N10 + Bật lại tự tóm), co_tat (cờ toàn hệ thống TẮT).
const P13_LUC = '2026-11-30T22:14:00+07:00';
const P13_TIN = tran => [
  {id: 'q1', vai: 'nguoi', noidung: 'Xuất giúp mình bảng đối soát Shopee tháng 11, đánh dấu các đơn lệch.', luc: P13_LUC},
  {id: 'a1', vai: 'ai', noidung: 'Bảng đối soát Shopee tháng 11 có 1.926 đơn, lệch 2.115.000 ₫ ở 07 đơn phí vận chuyển. Tôi đã đánh dấu 07 đơn này ở cột cuối.', trangthai: 'xong', luc: P13_LUC},
  ...(tran ? [] : [{id: 'h1', vai: 'hethong', noidung: '', trangthai: 'xong', luc: P13_LUC, phu: {loai: 'da_tom', den_luot: 54, giu_luot: 6}}]),
  {id: 'q2', vai: 'nguoi', noidung: 'Phí sàn TikTok mình chốt bao nhiêu nhỉ, áp từ ngày nào?', luc: P13_LUC},
  {id: 'a2', vai: 'ai', trangthai: 'xong', luc: P13_LUC, noidung: tran ? 'Trong các lượt tôi đang đọc chưa có mức phí sàn TikTok đã chốt. Bạn bật lại tự tóm, hoặc cho tôi biết mức phí để tính tiếp.'
    : 'Phí sàn TikTok đã chốt 6,5%, áp từ 01/12 (trước đó 5,9%) – theo quyết định ở lượt 12.', phu: tran ? {bo_luot: {den_luot: 18, ly_do: 'tat_nen', loai: 'goi_claude'}} : null}];
const P13_BAN = {hoithoai_id: 'ht-p13', tom_den_luot: 54, luc: P13_LUC, chi_tiet: [], muc: [
  [{chu: 'Đối soát doanh thu tháng 11 của 03 shop TikTok, Shopee; lập báo cáo gửi kế toán trước 05/12', luot: '1'}],
  [{chu: 'Phí sàn TikTok tính 6,5% từ 01/12 (trước 5,9%)', luot: '12'}, {chu: 'Hoàn tiền trừ vào kỳ phát sinh, không trừ kỳ trước', luot: '27'}, {chu: 'Báo cáo xuất tệp CSV, mỗi shop 01 trang', luot: '41'}],
  [{chu: 'Doanh thu tháng 11: 1.284.600.000 ₫', luot: '33'}, {chu: 'Hoàn tiền: 18.240.000 ₫, 46 đơn', luot: '38'}, {chu: 'Chênh lệch đối soát Shopee: 2.115.000 ₫', luot: '52'}],
  [{chu: 'Doanhthu_T11_TikTok.xlsx, Doisoat_Shopee_T11.csv', luot: '3'}, {chu: 'Baocao_Doanhthu_T11.csv', luot: '41'}],
  [{chu: 'Chưa rõ 07 đơn lệch phí vận chuyển ở Shopee', luot: '52'}, {chu: 'Chờ kế toán gửi bảng phí tháng 12', luot: '54'}],
  [{chu: 'Số tiền ghi đủ, dấu chấm ngăn nghìn; trả lời ngắn, có bảng', luot: '2'}]]};
// Hàm đặt trạng thái chạy trong trang (dùng chung ca đo từng trạng thái và ca đổi trạng thái liên tiếp)
const P13_DAT = `window.P13_DAT = async tt => { const ngu = ms => new Promise(r => setTimeout(r, ms)); dongHop(); dongTha();
  D.htId = 'ht-p13'; D.nenBat = tt !== 'co_tat'; D.htNen = !['menu_tat', 'tran'].includes(tt);
  document.getElementById('tc-tieude').textContent = 'Đối soát doanh thu tháng 11';
  veTin(JSON.parse(tt === 'tran' ? ${JSON.stringify(JSON.stringify(P13_TIN(true)))} : ${JSON.stringify(JSON.stringify(P13_TIN(false)))})); p13NutTc(); await ngu(300);
  if (tt === 'hop') { p13MoHop(JSON.parse(${JSON.stringify(JSON.stringify(P13_BAN))})); await ngu(300); }
  if (tt === 'menu' || tt === 'menu_tat') { const b = document.getElementById('tc-ba'); if (b) b.click(); await ngu(300); } };`;
const DAT_P13 = tt => `(async () => { ${P13_DAT} await P13_DAT('${tt}'); })()`;
// Vùng đo: dòng báo trong #ds-tin, hộp bản tóm, menu ⋯, hàng tên cuộc (bỏ cụm chuông của khung – đã có M01, M11)
const DO_M29 = `(async () => { ${CONG_CU} ${TUONG_PHAN} await new Promise(r => setTimeout(r, 200));
  const goc = [...document.querySelectorAll('#ds-tin .tg-dong, #h-bantom:not([hidden]) .tg-hop, #tha-p13:not([hidden]), #p08 .tc-dau')].filter(vis);
  const tat = goc.flatMap(b => [b, ...b.querySelectorAll('*')]).filter(e => vis(e) && !e.closest('svg') && !e.closest('.vi-tri'));
  const bam = tat.filter(e => e.matches('button, a')), la = tat.filter(e => bam.includes(e) || (e.children.length === 0 && (e.textContent || '').trim()) || e.tagName === 'svg');
  // hộp thấy được: cắt theo khung cuộn chứa nó (thân hộp bản tóm cuộn dưới chân hộp – phần bị cắt không tính đè; cách M23)
  const hop = e => { const r = e.getBoundingClientRect(); let x = {left: r.left, 'top': r['top'], right: r.right, bottom: r.bottom};
    for (let a = e.parentElement; a && a !== document.body; a = a.parentElement) { const s = getComputedStyle(a); if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const q = a.getBoundingClientRect(); x = {left: Math.max(x.left, q.left), 'top': Math.max(x['top'], q['top']), right: Math.min(x.right, q.right), bottom: Math.min(x.bottom, q.bottom)}; }
    return x; }, noi = e => !!e.closest('#tha-p13, #h-bantom'), de = [];
  for (let i = 0; i < la.length; i++) for (let j = i + 1; j < la.length; j++) { const a = la[i], b = la[j]; if (a.contains(b) || b.contains(a) || noi(a) !== noi(b)) continue;   // lớp nổi (menu, hộp) đè nội dung dưới là chủ ý
    const x = hop(a), y = hop(b), w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x['top'], y['top']);
    if (w > 1 && h > 1) de.push(ten(a) + ' × ' + ten(b)); }
  const vuot = tat.filter(e => { const r = hop(e), c = e.parentElement && e.parentElement.closest('.tg-gon, .tg-hop, #tha-p13, .tc-dau'), q = c ? c.getBoundingClientRect() : null;
    return (q && (r.right > q.right + 0.5 || r.left < q.left - 0.5)) || r.right > innerWidth + 0.5 || r.left < -0.5; }).map(ten);
  const cat = tat.filter(e => { const s = getComputedStyle(e); return s.textOverflow !== 'ellipsis' && s.overflowX !== 'visible' && e.scrollWidth > e.clientWidth + 1; }).map(ten);
  const chu = tat.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => ({e: ten(e), tl: tl(mau(getComputedStyle(e).color), nen(e))})).filter(x => x.tl < 4.5);
  const ico = goc.flatMap(b => [...b.querySelectorAll('svg')]).filter(e => vis(e) && !e.closest('.vi-tri')).map(e => ({e: ten(e.parentElement) + ' svg', tl: tl(mau(getComputedStyle(e).color), nen(e.parentElement))})).filter(x => x.tl < 3);
  const trai = tat.filter(e => { const s = getComputedStyle(e), l = parseFloat(s.borderLeftWidth), r = parseFloat(s.borderRightWidth);
    return (l >= 2 && l > r) || (l > 0 && s.borderLeftColor !== s.borderRightColor && r > 0) || /inset/.test(s.boxShadow); }).map(ten);
  const nut = bam.filter(e => !e.closest('.tc-dau') || e.id === 'tc-ba').map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
  const o = document.getElementById('tc-o'), ro = o && vis(o) ? o.getBoundingClientRect() : null;
  const tam = ro ? document.elementFromPoint(ro.left + ro.width / 2, ro['top'] + ro.height / 2) : null;
  const k = document.getElementById('ds-tin'), m = document.getElementById('tha-p13'), hb = document.getElementById('h-bantom'), dau = document.querySelector('#p08 .tc-dau');
  const mb = m && vis(m) ? m.querySelector('[role=menuitemcheckbox]') : null;
  // SUA-GH317 (CPO 06/12/2026; VE-P13 vp13.js 70): nút trong .tg-gon xuống hàng → mép trái nút thẳng mép trái cột chữ .tg-chu (lệch ≤ 0,5)
  const thang = [...k.querySelectorAll('.tg-gon')].filter(vis).map(g => { const c = g.querySelector('.tg-chu'), n = g.querySelector('.btn'); if (!c || !n || !vis(n)) return null;
    const rc = c.getBoundingClientRect(), rn = n.getBoundingClientRect(); return rn['top'] >= rc.bottom - 1 ? +(rn.left - rc.left).toFixed(1) : null; }).filter(x => x !== null);
  // CPO SOAT-4B1DD3A (vp13.js 26): nút cùng hàng chữ → khe mép phải .tg-chu – mép trái nút = 08 (±0,5); khung chữ không tràn khỏi .tg-gon
  const khe = [...k.querySelectorAll('.tg-gon')].filter(vis).map(g => { const c = g.querySelector('.tg-chu'), n = g.querySelector('.btn'); if (!c || !n || !vis(n)) return null;
    const rc = c.getBoundingClientRect(), rn = n.getBoundingClientRect(); return rn['top'] < rc.bottom - 1 ? +(rn.left - rc.right).toFixed(1) : null; }).filter(x => x !== null);
  const tran_chu = [...k.querySelectorAll('.tg-gon')].filter(vis).map(g => { const c = g.querySelector('.tg-chu'); if (!c) return null;
    const cs = getComputedStyle(g), mep = g.getBoundingClientRect().right - parseFloat(cs.borderRightWidth) - parseFloat(cs.paddingRight), rc = c.getBoundingClientRect(); return rc.right > mep + 0.5 ? +(rc.right - mep).toFixed(1) : null; }).filter(x => x !== null);
  return {thang, khe, tran_chu, so_tom: k.querySelectorAll('.tg-gon > .lucide-list-collapse').length, so_bo: k.querySelectorAll('.tg-gon > .lucide-triangle-alert').length,
    so_xem: k.querySelectorAll('[data-p13-xem]').length, so_batlai: k.querySelectorAll('[data-p13-batlai]').length, mo_mh: (k.innerText || '').includes('Mở Mô hình AI'),
    ba_hien: vis(document.getElementById('tc-ba')), menu_hien: !!m && vis(m), menu_bat: mb ? mb.getAttribute('aria-checked') : null,
    hop_hien: !!hb && !hb.hidden && vis(hb.querySelector('.tg-hop')), so_muc: hb && !hb.hidden ? hb.querySelectorAll('.tg-muc').length : 0,
    dong_lo: hb && !hb.hidden ? [...hb.querySelectorAll('[data-dong]')].every(e => { const r = e.getBoundingClientRect(); return vis(e) && r['top'] >= 0 && r.bottom <= innerHeight + 0.5; }) : null,
    so_de: de.length, de: de.slice(0, 5), so_vuot: vuot.length, vuot: vuot.slice(0, 5), so_cat: cat.length, cat: cat.slice(0, 5),
    so_tuong_phan: chu.length, tuong_phan: chu.slice(0, 5), so_icon: ico.length, icon: ico.slice(0, 5), so_vach_trai: trai.length, vach_trai: trai.slice(0, 5), nut,
    o_nhap_lo: !ro ? null : !!tam && (tam === o || o.contains(tam)), dau: dau && vis(dau) ? R(dau) : null, cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;
// M29_doi: đổi 07 trạng thái liên tiếp trên cùng trang (không tải lại): máy tính – hàng tên cuộc + ô nhập (ngoài vùng cuộn) 0 lệch; điện thoại
// (cả trang cuộn theo nội dung – KH-090 2.2, ô nhập đi theo nội dung) – thanh trên + thanh tab 0 lệch (cách M02)
const DO_M29_DOI = `(async () => { ${CONG_CU} ${P13_DAT} const dt = document.getElementById('app').classList.contains('mb');
  const dau = () => { const e = dt ? document.querySelector('.thanh-tren') : document.querySelector('#p08 .tc-dau'); return e && vis(e) ? R(e) : null; },
    o = () => { const e = dt ? document.querySelector('nav.tab-duoi') : document.getElementById('tc-o'); return e && vis(e) ? R(e) : null; };
  await P13_DAT('tom'); const moc = [[dau(), o()]];
  for (const tt of ['menu', 'menu_tat', 'tran', 'hop', 'co_tat', 'tom']) { await P13_DAT(tt); moc.push([dau(), o()]); }
  dongHop(); dongTha();
  const lech = (i, j) => Math.max(0, ...moc.map(x => x[i] && moc[0][i] ? Math.abs(x[i][j] - moc[0][i][j]) : 99));
  return {co_dau: !!moc[0][0], lech_dau: Math.max(lech(0, 1), lech(0, 3)), lech_o: lech(1, 1), cuon_ngang: document.scrollingElement.scrollWidth > innerWidth + 1}; })()`;

// M19 (0.11.0 T10-02; QĐ456, QĐ701, QĐ765, QĐ766; Phieudung_0110 dòng 463; bộ ca CDO 127.Sansang_T1002): dải chừa linh vật nép ở mép
// phải cột giữa màn 08 – 36 px máy tính, 38 px điện thoại. Cuộc 300 tin (m17-ht) để vùng tin có thanh cuộn. Đo: 0 phần tử của vùng tin / khối
// ô nhập đè dải; vùng tin + khối ô nhập dừng ở mép dải (1440: x 1395); trần cột 1024 = 244; linh vật (mặc định nép) 0 đè vùng tin, thanh cuộn,
// thanh mốc, ô nhập, khối ô nhập.
const VAO_M19 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { ['igm360_tc_cot', 'igm360_tc_thu', 'igm360_lv_tat', 'igm360_lv_y'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
  if (typeof p14MbDs === 'function') p14MbDs(false); await moHt('m17-ht'); await ngu(800);
  if (typeof veCot === 'function') veCot(); if (typeof lvnVe === 'function') lvnVe(); if (typeof cuonDay === 'function') cuonDay(true); await ngu(400);
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); await ngu(200); })()`;
const DO_M19 = `(() => { const W = innerWidth, mb = !!document.querySelector('#app.mb'), DAI = mb ? 38 : 36;
  const hien = e => e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden';
  const q = s => [...document.querySelectorAll(s)].find(hien) || null;
  const R = e => { if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r['top'], r.right, r.bottom].map(x => +x.toFixed(1)); };
  const giao = (a, b) => !a || !b ? 0 : Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const tc = q('#p08 .tc'), tr = q('#p08 .tc-trai'), g = q('#p08 .tc-giua'), th = q('#p08 .tc-than'), dy = q('#p08 .tc-day'), nh = q('#p08 .tc-nhap'), moc = q('#p08 .tc-dai');
  const rg = R(g), rt = R(th), rd = R(dy), rn = R(nh), rm = R(moc);
  const cg = g ? getComputedStyle(g) : null, mg = rg ? +(rg[2] - parseFloat(cg.borderRightWidth) - parseFloat(cg.paddingRight)).toFixed(1) : null;   // mép trong cột giữa
  const sw = th ? th.offsetWidth - th.clientWidth : 0, sb = rt && sw > 0 ? [rt[2] - sw, rt[1], rt[2], rt[3]] : null;
  const dai = mg !== null && rt && rd ? [mg - DAI, rt[1], mg, rd[3]] : null;
  const ds = [...document.querySelectorAll('#p08 .tc-than *, #p08 .tc-day *')].filter(e => hien(e) && !e.closest('.lvn'));
  const de_dai = dai ? [th, dy].concat(ds).filter(Boolean).map(e => [e, giao(R(e), dai)]).filter(x => x[1] > 0.5).slice(0, 6)
    .map(([e, a]) => e.tagName + '.' + String(e.className).slice(0, 18) + ' ' + Math.round(a)) : null;
  const la = ds.filter(e => e.matches('button,input,textarea,svg,img,[contenteditable]') || [...e.childNodes].some(x => x.nodeType === 3 && x.nodeValue.trim()));
  const kq = {mb, DAI, tc: tc ? tc.clientWidth : null, cot: tr && hien(tr) ? Math.round(tr.getBoundingClientRect().width) : null, giua_phai: mg,
    than_phai: rt ? rt[2] : null, day_phai: rd ? rd[2] : null, noi_phai: la.length ? +Math.max(...la.map(e => e.getBoundingClientRect().right)).toFixed(1) : null,
    co_cuon: !!sb, de_dai, tran: document.documentElement.scrollWidth > W + 1};
  const lv = [...document.querySelectorAll('.lvn')].filter(e => hien(e) && !e.classList.contains('lvn-bong'));
  kq.so_lv = lv.length; if (!lv.length) return kq;
  const t = lv[0].querySelector('.lvn-than') || lv[0], r = t.getBoundingClientRect(), v = [Math.max(r.left, 0), Math.max(r['top'], 0), Math.min(r.right, W), Math.min(r.bottom, innerHeight)];
  return Object.assign(kq, {lo: Math.round(Math.min(r.right, W) - r.left), de: {than: Math.round(giao(v, rt)), day: Math.round(giao(v, rd)), cuon: Math.round(giao(v, sb)),
    moc: Math.round(giao(v, rm)), nhap: Math.round(giao(v, rn))}}); })()`;

// M01K (KEP-MT, CPO 06/12/2026; QĐ424 "không che nút", QĐ442 đk 1; CDO 126 mục 10): máy tính, linh vật kéo sát mép trên (khóa vị trí 0)
// → đo như M01 (0 cặp đè > 1 px, gồm nút "Chế độ màu" ở cụm đầu màn); đo xong trả khóa vị trí
const VAO_M01K = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_lv_tat'); localStorage.setItem('igm360_lv_y', '0'); } catch (e) {}
  if (typeof lvnVe === 'function') lvnVe(); await ngu(300); })()`;
const DO_M01K = `(() => { const kq = ${DO_M01}; try { localStorage.removeItem('igm360_lv_y'); } catch (e) {} return kq; })()`;

// M01H (QĐ767, anh 06/12/2026; QĐ424): điện thoại 360 / 414, cỡ linh vật theo khóa igm360_lv_co (52 và 150 – nép hiện tối đa 72),
// đo như M01 (0 cặp đè > 1 px); đo xong trả khóa cỡ. 390 cỡ mặc định đã có ở M01
const CO_M01H = (process.env.CO || '52,150').split(',');
const VAO_M01H = co => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_lv_tat'); localStorage.removeItem('igm360_lv_y'); localStorage.setItem('igm360_lv_co', '${co}'); } catch (e) {}
  if (typeof lvnVe === 'function') lvnVe(); await ngu(300); })()`;
const DO_M01H = `(() => { const kq = ${DO_M01}; try { localStorage.removeItem('igm360_lv_co'); } catch (e) {} return kq; })()`;
// 0.12.6 T126-03b (CDO SOAT-T126-03b, CPO; QĐ681 (4)): màn 07 khi bảng tỷ giá ĐỦ GIÁ – máy thử chưa có giá nên bảng trống, #428 xanh
// mà đầu cột bảng (sticky) đè thanh dưới ở 414. Vẽ lại màn bằng SỐ MẪU 14 ngày × 02 cặp (không ghi máy chủ), về đầu trang rồi đo như M01H.
const VAO_TGDU = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  for (let i = 0; i < 40 && !(typeof TG !== 'undefined' && TG.d); i++) await ngu(150);
  window.__tgdu = 0; if (typeof TG === 'undefined' || !TG.d) return; const hn = TG.d.hom_nay, ds = [];
  for (let n = 0; n < 14; n++) for (const cap of ['MYR/VND', 'USD/VND']) ds.push({id: 'mau' + n + cap, ngay: tgLui(hn, n), cap, loai: TG.d.loai_chinh,
    gia: cap === 'MYR/VND' ? '5810' : '25300', nguon: 'VCB', la_giacu: false, ngay_giagoc: null});
  TG.ds = ds; TG.bd = ds; TG.con = false; TG.tab = 'ngay'; veTg(); scrollTo(0, 0); await ngu(400);
  window.__tgdu = document.querySelectorAll('.tgv-bg tbody tr').length; })()`;
// CDA SOAT-SOLA-TYGIA (d): chưa vẽ được bảng số mẫu (TG.d chưa có / bảng 0 dòng) → ca báo lỗi chạy, không xanh với bảng trống
const DO_TGDU = `(() => { if (!window.__tgdu) throw new Error('M01H_p07du: bảng tỷ giá chưa có dòng số mẫu'); return ${DO_M01H}; })()`;
// M01L (SUA-T1006-H13, CPO áp A; QĐ424 "không che nút", QĐ681 (4); CDO 130 mục 7): máy tính 1440 / 1024, cỡ linh vật 124 / 150 (nép lộ
// cỡ × 0,52), ngăn Cài đặt › Linh vật trước và sau khi có ảnh riêng (nút "Tải ảnh lên", "Về linh vật gốc" sát mép phải) → đo như M01.
// Ca "sau": đặt tên ảnh hợp lệ (máy thử không có tệp – giữ ảnh, không về gốc) rồi vẽ lại ngăn. Đo xong trả khóa cỡ, tên ảnh
const CO_M01L = (process.env.CO || '124,150').split(',');
const VAO_M01L = (co, anh) => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_lv_tat'); localStorage.removeItem('igm360_lv_y'); localStorage.setItem('igm360_lv_co', '${co}'); } catch (e) {}
  const n = [...document.querySelectorAll('#cd-menu [data-tab="linhvat"]')].find(e => e.offsetParent !== null); if (n) { n.click(); await ngu(800); }
  if (${anh}) { window.lvAnhHong = () => {}; LV_ANH.ten = 'a'.repeat(20) + '.png'; }
  if (typeof lvnVe === 'function') lvnVe(); if (typeof veLinhVat === 'function') veLinhVat(); await ngu(300); })()`;
const DO_M01L = `(() => { const kq = ${DO_M01}; const p = document.getElementById('ngan-linhvat');
  kq.so_nut = p ? [...p.querySelectorAll('.lv-tr button')].filter(e => e.getClientRects().length).length : 0;
  kq.le = getComputedStyle(document.getElementById('p09')).paddingRight;
  try { localStorage.removeItem('igm360_lv_co'); LV_ANH.ten = null; } catch (e) {} return kq; })()`;
// M01D (SUA-P08-DS, CPO 06/12/2026; QĐ767 "MỌI màn … 0 px² đè nút mép phải", QĐ424; QA LOI-P08-DS): điện thoại, màn 08 ở dạng danh sách
// cuộc (p14MbDs) có hàng cuộc (dữ liệu gieo M25) – nút ⋯ "Thêm thao tác" sát mép phải; cỡ linh vật 52 / 72 / 100 / 150; đo như M01H.
// so_ba = số nút ⋯ đang hiện (0 → ca rỗng, chấm lỗi). Linh vật đặt ngang tâm nút ⋯ đầu tiên (khóa igm360_lv_y như M01K) – danh sách ít
// cuộc thì hàng cuộc ở đầu màn, linh vật mặc định giữa màn không chạm tới (QA đo trên dữ liệu nhiều cuộc)
const CO_M01D = ['52', '72', '100', '150'];
const VAO_M01D = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); if (typeof p14MbDs === 'function') p14MbDs(true); await ngu(500); })()`;
// O2 CDA phiếu 23 mục 103 (CPO QĐ723, QĐ681 (4)): thêm ca linh vật ngang 02 nút chân danh sách #tc-chan ("Trò chuyện mới", "Tạo thư mục")
const Y_M01D = (chon = '#ds-ht .ht-ba') => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); const b = [...document.querySelectorAll('${chon}')].find(e => e.getClientRects().length);
  if (b) { const r = b.getBoundingClientRect(); try { localStorage.setItem('igm360_lv_y', String(Math.min(.94, Math.max(.06, (r['top'] + r.bottom) / 2 / innerHeight)))); } catch (e) {} }
  if (typeof lvnVe === 'function') lvnVe(); await ngu(300); })()`;
const DO_M01D = `(() => { const so_ba = [...document.querySelectorAll('#ds-ht .ht-ba')].filter(e => e.getClientRects().length).length, ds_mb = !!document.querySelector('#p08.ds-mb');
  const so_chan = [...document.querySelectorAll('#tc-chan button')].filter(e => e.getClientRects().length).length;
  const kq = ${DO_M01H}; kq.so_ba = so_ba; kq.ds_mb = ds_mb; kq.so_chan = so_chan; try { localStorage.removeItem('igm360_lv_y'); } catch (e) {} return kq; })()`;

// M01T (DUNG-P13 B, CPO 06/12/2026; CDA phiếu 23 mục 97): bài tự chặn kiểu đột biến cho cách đo từng dòng của M01 – chèn khối thử ở đầu
// trang đang mở rồi chạy DO_M01. Phải ĐỎ: a×b chữ 01 dòng, h×i / d×e / j×k chữ đè dòng 01 / 02 / 03 câu dài, c×n nút đè dòng 02, q×r chữ
// nowrap tràn (overflow visible) đè. Phải XANH: f×g câu nhiều dòng rồi số cùng dòng cuối (kiểu màn 13), l×m chữ ở khoảng trống cuối dòng
// ngắn (dòng 01 căn đều chạm mép phải 200), o×p chữ nowrap bị cắt (overflow hidden). Ca xanh f×g, l×m phải có hộp bao giao > 1 (đúng
// kiểu cách cũ bắt nhầm). Mỗi ca cách nhau ≥ 70 px (câu 03 dòng × 20) để các ca không đè lẫn nhau; so_de của khối phải đúng 06 (de giữ 10)
const VAO_M01T = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const t = [...document.querySelectorAll('.trang')].find(e => !e.hidden && e.getClientRects().length); if (!t) return;
  const o = document.createElement('div'); o.id = 'm01t'; o.style.cssText = 'position:relative;width:240px;height:610px;font-size:14px;line-height:20px;margin:8px 0';
  o.innerHTML = '<span id="m01t-a" style="position:absolute;left:0;top:0;white-space:nowrap">Chữ một dòng thử</span><span id="m01t-b" style="position:absolute;left:30px;top:2px;white-space:nowrap">Chữ đè</span>' + '<div style="position:absolute;left:0;top:70px;width:200px"><span id="m01t-c">Câu dài thử đo xuống dòng thứ hai để kiểm nút đè dòng sau</span></div><button id="m01t-n" type="button" style="position:absolute;left:10px;top:92px;width:60px;height:16px;padding:0;font-size:12px;line-height:14px">Nút</button>' + '<div style="position:absolute;left:0;top:140px;width:200px"><span id="m01t-d">Câu dài thử đo xuống dòng thứ hai để kiểm chữ đè dòng sau</span></div><span id="m01t-e" style="position:absolute;left:10px;top:162px;white-space:nowrap">Chữ đè dòng hai</span>' + '<div style="position:absolute;left:0;top:210px;width:200px"><span id="m01t-h">Câu dài thử đo xuống dòng thứ hai để kiểm chữ đè dòng đầu</span></div><span id="m01t-i" style="position:absolute;left:40px;top:212px;white-space:nowrap">Đè dòng một</span>' + '<div style="position:absolute;left:0;top:280px;width:150px"><span id="m01t-j">Câu dài thử đo ba dòng để kiểm chữ đè ở dòng thứ ba của câu này</span></div><span id="m01t-k" style="position:absolute;left:10px;top:322px;white-space:nowrap">Đè ba</span>' + '<div style="position:absolute;left:0;top:380px;width:200px;text-align:justify"><span id="m01t-l">Câu thử hai dòng để dòng cuối thật ngắn nha</span></div><span id="m01t-m" style="position:absolute;left:186px;top:402px;white-space:nowrap">Ô</span>' + '<div style="position:absolute;left:0;top:450px;width:200px"><span id="m01t-f">Thứ tự dùng thử: kéo thẻ để đổi, câu này xuống nhiều dòng rồi </span>Số việc: <b id="m01t-g">03</b></div>' + '<span id="m01t-o" style="position:absolute;left:0;top:530px;display:inline-block;width:100px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">Chữ rất dài bị cắt bớt ở đây</span><span id="m01t-p" style="position:absolute;left:104px;top:530px;white-space:nowrap">Kế</span>' + '<span id="m01t-q" style="position:absolute;left:0;top:570px;display:inline-block;width:100px;white-space:nowrap;overflow:visible">Chữ rất dài tràn ra ngoài ô</span><span id="m01t-r" style="position:absolute;left:120px;top:572px;white-space:nowrap">Đè</span>';
  t.prepend(o); await ngu(200);
  // CDA phiếu 23 mục 98 (rủi ro phông Linux): đặt phần tử đè theo tọa độ dòng ĐO THẬT (Range.getClientRects), không theo số cố định – phông khác
  // đổi số dòng / bề rộng dòng thì vẫn đè đúng dòng 01 / 02 / 03; số dòng ghi vào window.M01T_DONG để chấm (thiếu dòng = khối thử sai, không phải M01 sai)
  const k = o.getBoundingClientRect(), L = id => { const g = document.createRange(); g.selectNodeContents(document.getElementById(id));
    return [...g.getClientRects()].filter(x => x.width > 0).map(x => ({l: x.left - k.left, t: x['top'] - k['top'], r: x.right - k.left})); };
  const dat = (id, x, y) => { const e = document.getElementById(id); e.style.left = Math.round(x) + 'px'; e.style['top'] = Math.round(y) + 'px'; };
  const Lc = L('m01t-c'), Ld = L('m01t-d'), Lh = L('m01t-h'), Lj = L('m01t-j'), Ll = L('m01t-l'), Lq = L('m01t-q');
  if (Lc[1]) dat('m01t-n', Lc[1].l + 4, Lc[1]['t'] + 2); if (Ld[1]) dat('m01t-e', Ld[1].l + 4, Ld[1]['t'] + 2);
  if (Lh[0]) dat('m01t-i', Lh[0].l + 30, Lh[0]['t'] + 2); if (Lj[2]) dat('m01t-k', Lj[2].l + 4, Lj[2]['t'] + 2);
  const cuoi = Ll[Ll.length - 1]; if (cuoi) dat('m01t-m', cuoi.r + 8, cuoi['t'] + 2);
  if (Lq[0]) dat('m01t-r', Math.max(104, Lq[0].r - 30), Lq[0]['t'] + 2); await ngu(100);
  const m = document.getElementById('m01t-m').getBoundingClientRect();
  window.M01T_DONG = {c: Lc.length, d: Ld.length, h: Lh.length, j: Lj.length, l: Ll.length, l_trong: Ll[0] && cuoi ? Math.round(Ll[0].r - (m.right - k.left)) : null,
    q_tran: Lq[0] ? Math.round(Lq[0].r - 100) : null, o_tran: Math.round(document.getElementById('m01t-o').scrollWidth - 100)}; })()`;   // o_tran: CDA NÊN mục 98.2
const DO_M01T = `(() => { const kq = ${DO_M01}; const bao = (a, b) => { const x = document.getElementById(a), y = document.getElementById(b); if (!x || !y) return null;
    const g1 = document.createRange(); g1.selectNodeContents(x); const r = g1.getBoundingClientRect(), q = y.getBoundingClientRect();
    return Math.round(Math.max(0, Math.min(r.right, q.right) - Math.max(r.left, q.left)) * Math.max(0, Math.min(r.bottom, q.bottom) - Math.max(r['top'], q['top']))); };
  kq.bao = {fg: bao('m01t-f', 'm01t-g'), lm: bao('m01t-l', 'm01t-m')};
  kq.dong = window.M01T_DONG || null;
  const o = document.getElementById('m01t'); kq.co_khoi = !!o; if (o) o.remove(); return kq; })()`;

// M01U (SUA-M01-CUON, CPO 06/12/2026 QĐ723; QĐ681 (4) bài tự chặn 02 chiều; QA bản đồ SUA-M01-CUON ca (1) (2) (4)): chèn khối thử vào #khung
// rồi chạy DO_M01. Phải XANH: a × b – nút a đã cuộn khỏi khung cuộn (nằm dưới đáy khung), nút b ngoài khung đặt đúng chỗ hộp chưa cắt của a.
// Phải ĐỎ: c × d – chữ c đè nút d, cả 02 đang hiện trong khung cuộn; điện thoại thêm e × linh vật – nút e trong khung cuộn đã cuộn 200 px,
// nằm dưới nút linh vật nép (cách cũ coi linh vật là thanh fixed, đủ lượng cuộn nên bỏ qua; QĐ767 + QĐ424: không miễn trừ)
const VAO_M01U = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_lv_tat'); localStorage.removeItem('igm360_lv_y'); } catch (e) {} if (typeof lvnVe === 'function') lvnVe(); await ngu(300);
  const kh = document.getElementById('khung'); if (!kh) return;
  const w = document.createElement('div'); w.id = 'm01u'; w.style.cssText = 'position:absolute;left:0;top:0;width:0;height:0;z-index:1;visibility:visible';
  // ẩn nội dung trang trong lúc thử (khối thử không đè nhầm phần tử của trang ở mọi khổ); linh vật gắn ở body nên vẫn hiện
  [...kh.children].forEach(x => { x.dataset.m01uAn = x.style.visibility; x.style.visibility = 'hidden'; }); kh.appendChild(w);
  const g = w.getBoundingClientRect(); const dat = (e, x, y) => { e.style.left = Math.round(x - g.left) + 'px'; e.style['top'] = Math.round(y - g['top']) + 'px'; };
  const nut = (id, chu) => { const b = document.createElement('button'); b.type = 'button'; b.id = id; b.textContent = chu;
    b.style.cssText = 'position:absolute;width:60px;height:24px;padding:0;font-size:12px;line-height:14px'; return b; };
  const khung = (id, cao) => { const k = document.createElement('div'); k.id = id; k.style.cssText = 'position:absolute;width:160px;height:60px;overflow:auto;background:none';
    k.innerHTML = '<div style="position:relative;height:' + cao + 'px"></div>'; w.appendChild(k); return k; };
  const k1 = khung('m01u-k1', 300), a = nut('m01u-a', 'Cuộn'); a.style.left = '10px'; a.style['top'] = '140px'; k1.firstChild.appendChild(a); dat(k1, 20, 140);
  const b = nut('m01u-b', 'Ngoài'); w.appendChild(b); dat(b, 30, 280);
  const k2 = khung('m01u-k2', 300), d = nut('m01u-d', 'Nút'); d.style.left = '10px'; d.style['top'] = '10px'; k2.firstChild.appendChild(d);
  const c = document.createElement('span'); c.id = 'm01u-c'; c.textContent = 'Chữ đè'; c.style.cssText = 'position:absolute;left:24px;top:14px;white-space:nowrap;pointer-events:none;font-size:12px';
  k2.firstChild.appendChild(c); dat(k2, 200, 140);
  const lv = [...document.querySelectorAll('#lvn .lvn-than')].find(e => e.getClientRects().length);
  window.M01U_LV = null;
  if (lv && document.querySelector('#app.mb')) { const r = lv.getBoundingClientRect(); window.M01U_LV = [Math.round(r.left), Math.round(r['top']), Math.round(r.width), Math.round(r.height)];
    const k3 = khung('m01u-k3', 400), e = nut('m01u-e', 'Dưới'); e.style.left = '10px'; e.style['top'] = '230px'; k3.firstChild.appendChild(e);
    k3.style.width = '80px'; k3.style.height = '80px'; dat(k3, r.left - 20, r['top'] + r.height / 2 - 42); k3.scrollTop = 200; }
  await ngu(150); })()`;
const DO_M01U = `(() => { const kq = ${DO_M01}; kq.lv = window.M01U_LV || null; kq.mb = !!document.querySelector('#app.mb');
  const w = document.getElementById('m01u'); kq.co_khoi = !!w; const k3 = document.getElementById('m01u-k3'); kq.k3_cuon = k3 ? k3.scrollTop : null;
  if (w) w.remove(); document.querySelectorAll('#khung > [data-m01u-an]').forEach(x => { x.style.visibility = x.dataset.m01uAn; delete x.dataset.m01uAn; }); return kq; })()`;

// M30 (SUA-C905, CPO 06/12/2026; luật T905 CDO 117: bảng neo mép phải khung ô nhập, không tràn; QĐ766 dải 38): mở bảng chọn mô hình ở màn 08,
// đo bảng so với khung đáy .tc-duoi – trái ≥ max(12, mép trái khung), phải ≤ mép phải khung và ≤ cửa sổ − 12; đo xong đóng bảng.
// Máy thử CI chưa kết nối nguồn AI (nút mô hình là dòng chữ "Chưa có nguồn AI đã kết nối"): mở bảng bằng hàm vẽ của trang (MH.noi = 'chat',
// veNutMh) – cùng bảng .mh-bang, cùng CSS; có nút thì bấm thật. Ghi cach: bam | ve
const DO_M30 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  if (!document.querySelector('#p08 #mh-chat')) return {loi_man: 'không thấy #mh-chat'};
  const n = [...document.querySelectorAll('#mh-chat .mh-nut')].find(e => e.offsetParent !== null), cach = n ? 'bam' : 've';
  if (n) n.click(); else { MH.noi = 'chat'; veNutMh(); } await ngu(600); const b = document.querySelector('#mh-chat .mh-bang'), d = document.querySelector('#p08 .tc-duoi');
  if (!b || !d || !b.getClientRects().length) return {loi_man: 'bảng / khung đáy không hiện'};
  const R = e => { const r = e.getBoundingClientRect(); return [r.left, r['top'], r.right, r.bottom].map(x => +x.toFixed(1)); };
  const kq = {cach, W: innerWidth, bang: R(b), duoi: R(d), cuon_ngang: document.documentElement.scrollWidth > innerWidth + 1};
  MH.noi = null; veNutMh(); await ngu(200); return kq; })()`;

// M31 (SUA-C907, CPO 06/12/2026; QĐ763, QA c907 360 / 390 / 414): hộp báo "Tin này không còn…" đang hiện, chạm tin AI có nhãn nguồn · mô hình
// dài (lượt thật; máy thử chưa có nguồn AI nên đặt chữ nhãn mẫu) – khung nhìn không giãn, hộp + ✕ trọn trong màn, hộp 0 đè ô nhập, hàng nút
// tin AI không bị hộp che và đủ nút, bấm ✕ đóng được. Cuộc m25-ht (maythu_ci.gieo_m25 – có ở mọi phần)
const DO_M31 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { await moHt('m25-ht'); ve(); await ngu(800); if (typeof cuonDay === 'function') cuonDay(true); await ngu(300); } catch (e) { return {loi_man: 'mở cuộc: ' + e.message}; }
  const ai = [...document.querySelectorAll('#ds-tin > .tn.ai')].filter(e => e.getClientRects().length), tn = ai[ai.length - 1]; if (!tn) return {loi_man: 'không thấy tin AI'};
  const m = tn.querySelector('.tn-meta:not(.mh-vang)'), nh = m && (m.querySelector('.tt-nhan') || [...m.childNodes].find(n => n.nodeType === 3)); if (!nh) return {loi_man: 'không thấy nhãn nguồn'};   // SUA-C907-NHAN: nhãn bọc .tt-nhan
  nh.textContent = 'ChatGPT Plus\u00a0· GPT-5.1 Codex Max (số mẫu)';
  bao('Tin này không còn trong lịch sử đã lưu', 'thongtin'); await ngu(600);
  const p = tn.querySelector('.tn-noi .mk') || tn.querySelector('.tn-noi'); p.click(); await ngu(800);
  const R = e => { const r = e.getBoundingClientRect(); return [r.left, r['top'], r.right, r.bottom].map(x => +x.toFixed(1)); };
  const h = document.querySelector('#tb-msg'), x = h && h.querySelector('.hb-dong'), n = document.querySelector('#p08 .tc-nhap'), t = document.querySelector('#p08 .tc-than');
  if (!h || h.hidden || !x || !n) return {loi_man: 'hộp báo / ✕ / ô nhập không hiện'};
  const nut = [...m.querySelectorAll('button')].filter(b => b.getClientRects().length && getComputedStyle(b).visibility !== 'hidden');
  const kq = {W: innerWidth, cw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth, mo: tn.classList.contains('mo'),
    hop: R(h), x: R(x), nhap: R(n), than: t ? R(t) : null, meta: R(m), so_nut: nut.length, nut_ngoai: nut.filter(b => { const r = b.getBoundingClientRect(); return r.right > (t ? t.getBoundingClientRect().right : innerWidth) + 0.5; }).length};
  // L1–L3 (CPO 06/12/2026; bản vẽ 68 tc0110.js 26–27 + 376; CDO CHUP-C905-C907): gom phần tử hiện (giờ, nút, từng dòng nhãn) theo hàng –
  // phần tử có tâm dọc nằm trong dải hàng thì cùng hàng; nhan_cx = mép trái nút cảm xúc − mép phải dòng nhãn cuối (nhãn dồn phải sát cảm xúc)
  const hang = () => { const it = [], g = m.querySelector('.tt-gio'), cx = m.querySelector('.tt-cx-nut');
    if (g && g.getClientRects().length) it.push({k: 'gio', r: g.getBoundingClientRect()});
    [...m.querySelectorAll('button')].filter(b => b.getClientRects().length && getComputedStyle(b).visibility !== 'hidden').forEach(b => it.push({k: 'nut', r: b.getBoundingClientRect()}));
    const rg = document.createRange(); rg.selectNodeContents(nh); const dn = [...rg.getClientRects()].filter(r => r.width > 0.5);
    if (dn.length) it.push({k: 'nhan', r: {left: Math.min(...dn.map(r => r.left)), 'top': Math.min(...dn.map(r => r['top'])), right: Math.max(...dn.map(r => r.right)), bottom: Math.max(...dn.map(r => r.bottom))}});   // cả khối nhãn (nhiều dòng) = 01 phần tử
    const ds = []; it.sort((a, b) => a.r['top'] - b.r['top']).forEach(o => { const c = (o.r['top'] + o.r.bottom) / 2, v = ds.find(q => c > q.t && c < q.b);
      if (v) { v.ds.push(o.k); v.t = Math.min(v.t, o.r['top']); v.b = Math.max(v.b, o.r.bottom); } else ds.push({t: o.r['top'], b: o.r.bottom, ds: [o.k]}); });
    const cuoi = dn.length ? dn.reduce((a, r) => r.bottom > a.bottom ? r : a) : null;
    const nk = it.find(o => o.k === 'nhan'), mr = m.getBoundingClientRect(), le = nk ? +(mr.right - parseFloat(getComputedStyle(m).paddingRight) - nk.r.right).toFixed(1) : null;
    return {hang: ds.map(q => q.ds), nhan_cx: cuoi && cx ? +(cx.getBoundingClientRect().left - cuoi.right).toFixed(1) : null,
      rieng: !!(nh.classList && nh.classList.contains('rieng')), cao: nk ? +(nk.r.bottom - nk.r['top']).toFixed(1) : null, le};   // SUA-C907-NHAN (QĐ772): hàng riêng canh phải
  };
  kq.dai = hang(); nh.textContent = 'Claude · Code · Opus'; if (typeof nhanVua === 'function') nhanVua(tn); await ngu(300); kq.ngan = hang();
  // T10-10b (CPO HOI-T1010b-M31 07/12/2026 căn cứ QĐ772; CDA 119 G15 a–b): bỏ hàng riêng tạm để đo nhãn ngắn có vừa ô không; ghi chữ + độ tràn đang hiện
  if (nh.classList) { const r0 = nh.classList.contains('rieng'); nh.classList.remove('rieng');
    kq.ngan.vua = nh.scrollWidth <= nh.clientWidth + 0.5 && nh.getBoundingClientRect().height <= 44.5; if (r0) nh.classList.add('rieng');
    kq.ngan.chu = nh.textContent; kq.ngan.tran = nh.scrollWidth - nh.clientWidth; kq.ngan.cat = getComputedStyle(nh).textOverflow; }
  // CDA mục 100: dòng phụ trong tin đang chạm (.tn-meta.mh-vang app.js 3175, .tn-meta.tn-tocdo app.js 3994) giữ dạng hàng, không canh phải
  kq.phu = ['mh-vang', 'tn-tocdo'].map(l => { const d = document.createElement('div'); d.className = 'tn-meta ' + l; d.innerHTML = '<span>Dòng phụ (số mẫu)</span>';
    m.parentNode.insertBefore(d, m); const c = getComputedStyle(d), o = {lop: l, display: c.display, canh: c.textAlign}; d.remove(); return o; });
  x.click(); await ngu(300); kq.dong = h.hidden; return kq; })()`;

// M33 (T10-10b; QĐ779 bỏ thụt 42 + QĐ772, bản vẽ Linhvat_06; CDO SOAT-T1010b (4)): ngăn Cài đặt › Giọng nói điện thoại – mép trái dòng ô chọn
// thẳng mép icon; mỗi giọng trong ô chọn đủ chữ (CDO đo: "Hoài My · Nữ" cần ô ≥ 130, "Nam Minh · Nam" ≥ 154); Thử loa cùng hàng nếu đủ chỗ, không thì hàng dưới canh phải; 0 tràn ngang
const DO_M33 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const b = [...document.querySelectorAll('[data-tab="giongnoi"]')].find(e => e.offsetParent !== null) || document.querySelector('[data-tab="giongnoi"]');
  if (!b) return {loi_man: 'không thấy ngăn Giọng nói'}; b.click();
  const g = document.getElementById('ngan-giongnoi'); let o = null, t = null;   // chờ dò tới khi ngăn vẽ xong (gdNap gọi /giong), tối đa 05 giây
  for (let i = 0; i < 50; i++) { o = g && g.querySelector('select.gd-o'); t = g && g.querySelector('[data-gdthu]');
    if (o && t && o.getClientRects().length && t.getClientRects().length && o.options.length) break; await ngu(100); }
  await ngu(300);
  o = g && g.querySelector('select.gd-o'); t = g && g.querySelector('[data-gdthu]');
  if (!o || !t || !o.getClientRects().length || !t.getClientRects().length) return {loi_man: 'ngăn Giọng nói không hiện ô chọn / Thử loa'};
  const R = e => { const r = e.getBoundingClientRect(); return [r.left, r['top'], r.right, r.bottom].map(x => +x.toFixed(1)); };
  const tr = o.closest('.gd-tr'), cs = getComputedStyle(tr), ic = tr.closest('.cg-d') && tr.closest('.cg-d').querySelector('.cg-ic');   // QĐ779: mép icon
  return {W: innerWidth, cw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth, o: R(o), t: R(t), tr: R(tr),
    tr_phai: +(tr.getBoundingClientRect().right - parseFloat(cs.paddingRight)).toFixed(1), ic: ic ? R(ic) : null, chu: o.selectedOptions[0] ? o.selectedOptions[0].textContent : null,
    giong: await (async () => { const v0 = o.value, ra = [];   // đo lần lượt từng giọng đang chọn (đặt value, không phát change – 0 lời gọi), rồi trả lại
      for (const op of [...o.options]) { o.value = op.value; await ngu(60); ra.push({ma: op.value, chu: o.selectedOptions[0].textContent, o: R(o), t: R(t)}); }
      o.value = v0; return ra; })()}; })()`;

// M32 (SUA-C907-NHAN, CPO 06/12/2026; Quychuan dòng 121, QĐ772; bộ đo CDO 133 ca_nhan_450.mjs): 27 nhãn nguồn · mô hình thật (TEN_NGUON_GOI,
// TEN_NGUON_HANG, tenHang, "Mặc định", 02 tên tự đặt – số mẫu) dưới tin AI đang chạm: đủ chữ, không tràn, không đè nút, tên mô hình 01 dòng,
// "·" không đứng đầu dòng; điện thoại: không vừa ô (tràn ngang / cao > 44) → hàng riêng dưới hàng nút, canh phải; vừa ô → cạnh nút cảm xúc.
// Mở danh sách cảm xúc lúc nhãn dài nhất: trọn trong màn. Mã cũ (nhãn chữ trần) vẫn đo được để thấy ĐỎ
const DO_M32 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { await moHt('m25-ht'); ve(); await ngu(800); if (typeof cuonDay === 'function') cuonDay(true); await ngu(300); } catch (e) { return {loi_man: 'mở cuộc: ' + e.message}; }
  const ai = [...document.querySelectorAll('#ds-tin > .tn.ai')].filter(e => e.getClientRects().length), tn = ai[ai.length - 1]; if (!tn) return {loi_man: 'không thấy tin AI'};
  const m = tn.querySelector('.tn-meta:not(.mh-vang)'); if (!m) return {loi_man: 'không thấy dòng mô hình'};
  let sp = m.querySelector('.tt-nhan'); if (!sp) { const t = [...m.childNodes].find(n => n.nodeType === 3); if (!t) return {loi_man: 'không thấy nhãn nguồn'}; sp = document.createElement('span'); t.replaceWith(sp); }
  const mb = document.getElementById('app').classList.contains('mb');
  if (mb) { const p = tn.querySelector('.tn-noi .mk') || tn.querySelector('.tn-noi'); p.click(); await ngu(800); } else { tn.classList.add('mo'); await ngu(300); }
  if (!tn.classList.contains('mo')) return {loi_man: 'chạm tin không mở hàng nút'};
  // CDO SOAT-NHAN + CPO NHAN-CTO-3 (QĐ176, Z9, Quychuan 121): nhãn dựng bằng ĐƯỜNG THẬT nhanHtml(x) → nhanTraLoi → tenLoai / tenNguon / tenMh
  // trên nguồn giả gắn tạm vào D.md (trả lại sau đo) – không thay chữ trước khi đo; giu = cụm nguồn "Hãng · Công cụ" phải 01 dòng
  const NB = String.fromCharCode(160), ds = [], md0 = D.md, gia = [];
  const them = (n, ma, mong, giu) => { n.id = 'm32-' + gia.length; gia.push(n); ds.push([{nguon_id: n.id, mohinh: ma}, mong, giu]); };
  [['claude-haiku-4-5', 'Haiku'], ['claude-sonnet-4-5', 'Sonnet'], ['claude-opus-5-5', 'Opus'], ['claude-fable-5-2', 'Fable'], ['claude-mythos-1', 'Mythos'], [null, 'Mặc định']]
    .forEach(([ma, t]) => them({goi: 'claude', taikhoan: 1, ma: 'goi_claude_01'}, ma, TEN_NGUON_GOI.claude + ' · ' + t, true));
  ['gpt-6.2-sol', 'gpt-6.2-astra', 'gpt-6.1-terra', 'gpt-6.1-sol', 'gpt-6-astra', 'gpt-6-sol', 'gpt-6-luna', 'gpt-5.6-sol', 'gpt-5.6-terra', 'gpt-5.6-luna', 'gpt-5-codex', null]
    .forEach(s => them({goi: 'chatgpt', taikhoan: 1, ma: 'goi_chatgpt_01'}, s, TEN_NGUON_GOI.chatgpt + ' · ' + (s ? tenHang(s) : 'Mặc định'), true));
  Object.entries(TEN_NGUON_HANG).forEach(([k, t]) => { const ma = k === 'anthropic' ? 'claude-opus-5-5' : k === 'openai' ? 'gpt-6.2-astra' : null;
    them({loai: 'khoa_api', hang: k, ten: 'Khóa ' + k}, ma, t + ' · ' + (k === 'anthropic' ? 'Opus' : k === 'openai' ? tenHang('gpt-6.2-astra') : 'Mặc định'), true); });
  ['Cổng AI nội bộ công ty', 'Máy chủ DeepSeek văn phòng Hà Nội'].forEach(t => them({loai: 'khoa_api', hang: 'tu_dat', ten: t}, null, t + ' · Mặc định', false));   // tên khách tự đặt (số mẫu): được xuống dòng
  D.md = {...(md0 || {}), nguon: [...((md0 && md0.nguon) || []), ...gia]};
  const dat = x => { const h = typeof nhanHtml === 'function' ? nhanHtml(x) : '<span class="tt-nhan">' + cum(nhanTraLoi(x)) + '</span>';
    const d = document.createElement('div'); d.innerHTML = h; const moi = d.firstElementChild; sp.replaceWith(moi); sp = moi;
    if (typeof nhanVua === 'function') nhanVua(tn); };
  const rg = document.createRange(), kq = [];
  for (const [x, mong, giu] of ds) { dat(x); await ngu(30);
    const mr = m.getBoundingClientRect(), cs = getComputedStyle(m), trong = [mr.left + parseFloat(cs.paddingLeft), mr.right - parseFloat(cs.paddingRight)];
    const nut = [...m.querySelectorAll('button')].filter(b => b.getClientRects().length && getComputedStyle(b).visibility !== 'hidden' && !b.closest('.tt-cx-ds')).map(b => b.getBoundingClientRect());
    const cx = m.querySelector('.tt-cx-nut').getBoundingClientRect(), kt = [], w = document.createTreeWalker(sp, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) for (let i = 0; i < n.length; i++) { rg.setStart(n, i); rg.setEnd(n, i + 1); const k = rg.getClientRects()[0];
      kt.push(k ? [n.data[i], k.left, k['top'], k.right, k.bottom] : [n.data[i], null]); }
    const chu = kt.map(c => c[0]).join(''), co = kt.filter(c => c[1] !== null && c[0].trim()), loi = [];
    if (kt.some(c => c[1] === null && c[0].trim())) loi.push('ký tự không hiện');
    if (sp.scrollWidth > sp.clientWidth + 0.5) loi.push('tràn ngang ' + (sp.scrollWidth - sp.clientWidth));
    if (co.some(c => c[1] < trong[0] - 0.5 || c[3] > trong[1] + 0.5)) loi.push('chữ ra ngoài dòng');
    const de = co.filter(c => nut.some(b => Math.min(c[3], b.right) - Math.max(c[1], b.left) > 0.5 && Math.min(c[4], b.bottom) - Math.max(c[2], b['top']) > 0.5)).length;
    if (de) loi.push('chữ đè nút ' + de);
    const j = chu.lastIndexOf('·'), mo = kt.slice(j + 1).filter(c => c[1] !== null && c[0].trim());
    if (new Set(mo.map(c => Math.round(c[2]))).size > 1) loi.push('tên mô hình tách dòng');
    kt.forEach((c, i) => { if (c[0] !== '·' || c[1] === null) return; const tr = kt.slice(0, i).filter(d => d[1] !== null && d[0].trim()).pop();
      if (!tr || Math.round(tr[2]) !== Math.round(c[2])) loi.push('"·" đứng đầu dòng'); });
    const L = co.length ? {l: Math.min(...co.map(c => c[1])), t: Math.min(...co.map(c => c[2])), r: Math.max(...co.map(c => c[3])), b: Math.max(...co.map(c => c[4]))} : null;
    const rieng = sp.classList.contains('rieng'), cao = L ? +(L.b - L.t).toFixed(1) : 0;
    if (rieng) { sp.classList.remove('rieng'); const vua = sp.scrollWidth <= sp.clientWidth + 0.5 && sp.getBoundingClientRect().height <= 44.5; sp.classList.add('rieng');   // CDA mục 102 N1a (QĐ772 "nhãn vừa ô giữ chỗ cũ")
      if (vua) loi.push('hàng riêng khi vừa ô'); }
    if (mb && L && rieng) { if (L.t < cx.bottom - 0.5) loi.push('hàng riêng không nằm dưới hàng nút'); if (trong[1] - L.r > 1) loi.push('hàng riêng không canh phải ' + (trong[1] - L.r).toFixed(1)); }
    if (mb && L && !rieng) { if (cao > 44.5) loi.push('nhãn cao ' + cao + ' mà không xuống hàng riêng'); const k = cx.left - L.r; if (k < -0.5 || k > 12.5) loi.push('nhãn không sát nút cảm xúc (khe ' + k.toFixed(1) + ')'); }
    if (!mb && L && new Set(co.map(c => Math.round(c[2]))).size > 1) loi.push('máy tính: nhãn xuống dòng');
    if (chu.split(NB).join(' ') !== mong.split(NB).join(' ')) loi.push('chữ khác mong đợi "' + mong.split(NB).join(' ') + '"');
    const jn = chu.lastIndexOf('·'), ng = kt.slice(0, jn).filter(c => c[1] !== null && c[0].trim());
    if (giu && new Set(ng.map(c => Math.round(c[2]))).size > 1) loi.push('cụm nguồn tách dòng');   // QĐ176, Z9: "Hãng · Công cụ" giữ 01 cụm
    kq.push({nhan: chu.split(NB).join(' '), rieng, cao, loi}); }
  const nc = m.querySelector('.tt-cx-nut'); nc.click(); await ngu(300); const dc = m.querySelector('.tt-cx-ds'), cw = document.documentElement.clientWidth;
  const r = dc && !dc.hidden ? dc.getBoundingClientRect() : null, ds_cx = r ? [r.left, r['top'], r.right, r.bottom].map(x => +x.toFixed(1)) : null;
  if (r) nc.click(); await ngu(200);
  // O1 (CPO 06/12/2026, QĐ723 căn cứ QĐ772): nhãn đang ở hàng riêng, chạm tin khác → tin cũ đóng, nhãn bỏ hàng riêng
  let o1 = null; const i1 = kq.findIndex(x => x.rieng);
  if (mb && i1 >= 0) { dat(ds[i1][0]); await ngu(30);
    const khac = [...document.querySelectorAll('#ds-tin > .tn')].filter(e => e !== tn && e.getClientRects().length).pop(), p2 = khac && (khac.querySelector('.tn-noi .mk') || khac.querySelector('.tn-noi') || khac);
    if (!sp.classList.contains('rieng') || !p2) o1 = {loi: 'không dựng được ca (rieng ' + sp.classList.contains('rieng') + ', tin khác ' + !!p2 + ')'};
    else { p2.click(); await ngu(300); o1 = {rieng_con: !!tn.querySelector('.tt-nhan.rieng'), mo: tn.classList.contains('mo'), khac_mo: khac.classList.contains('mo')}; } }
  D.md = md0;
  return {W: innerWidth, cw, sw: document.documentElement.scrollWidth, mb, so_nhan: kq.length, so_rieng: kq.filter(x => x.rieng).length, ds_cx, o1, kq}; })()`;

// M34 (SUA-CHUNG-360; QĐ779 anh "Chọn A", cách B3 CDO 139 mục 2; quy chuẩn "không ngắt dòng giữa một cụm từ", QĐ678, QĐ767): điện thoại
// Cài đặt › Chung, khối "Chế độ màu" – linh vật bật (cỡ 150, lề 38) / tắt: 03 nút 01 hàng, chữ mỗi nút 01 dòng không bị cắt (trong nút, khung
// cha), mép trái khối thẳng mép icon, mép phải thẳng mép phải hàng (thẻ dưới), 0 đè linh vật, 0 cuộn ngang. Đo xong trả khóa linh vật
const VAO_M34 = tat => `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  try { localStorage.removeItem('igm360_lv_y'); localStorage.setItem('igm360_lv_co', '150'); ${tat ? "localStorage.setItem('igm360_lv_tat', '1');" : "localStorage.removeItem('igm360_lv_tat');"} } catch (e) {}
  if (typeof lvnVe === 'function') lvnVe(); await ngu(300);
  const b = [...document.querySelectorAll('[data-tab="chung"]')].find(e => e.offsetParent !== null) || document.querySelector('[data-tab="chung"]');
  if (b) { b.click(); await ngu(900); } scrollTo(0, 0); await ngu(200); })()`;
const DO_M34 = `(() => { const xong = kq => { try { localStorage.removeItem('igm360_lv_tat'); localStorage.removeItem('igm360_lv_co'); } catch (e) {} return kq; };
  const seg = [...document.querySelectorAll('.cg-seg')].find(e => e.getClientRects().length); if (!seg) return xong({loi_man: 'không thấy khối Chế độ màu'});
  const d = seg.closest('.cg-d'), dr = d.getBoundingClientRect(), ds = getComputedStyle(d), sr = seg.getBoundingClientRect(), ic = d.querySelector('.cg-ic').getBoundingClientRect();
  let clip = innerWidth; for (let x = seg.parentElement; x; x = x.parentElement) { if (getComputedStyle(x).overflowX !== 'visible') { clip = Math.min(clip, x.getBoundingClientRect().right); break; } }
  const nut = [...seg.querySelectorAll('.cg-sg')].map(b => { const r = b.getBoundingClientRect(), tw = document.createTreeWalker(b, NodeFilter.SHOW_TEXT), hop = [];
    for (let n = tw.nextNode(); n; n = tw.nextNode()) if (n.nodeValue.trim()) { const rg = document.createRange(); rg.selectNodeContents(n); hop.push(...rg.getClientRects()); }   // chỉ chữ, bỏ icon
    const dong = new Set(hop.filter(q => q.width > 1).map(q => Math.round(q['top']))).size;
    return {chu: b.textContent.trim(), l: +r.left.toFixed(1), r: +r.right.toFixed(1), w: +r.width.toFixed(1), h: Math.round(r.height), tr: Math.round(r['top']), d: Math.round(r.bottom), dong, tran: b.scrollWidth > b.clientWidth + 1}; });
  const g = document.getElementById('lvn'), lt = g && g.querySelector('.lvn-than'), lv = lt && lt.getClientRects().length && document.body.classList.contains('lvn-bat') ? lt.getBoundingClientRect() : null;
  return xong({W: innerWidth, cw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth, lv_bat: !!lv, clip: +clip.toFixed(1),
    seg: [+sr.left.toFixed(1), +sr.right.toFixed(1)], hang_phai: +(dr.right - parseFloat(ds.paddingRight)).toFixed(1), ic: [+ic.left.toFixed(1), +ic.right.toFixed(1)], nut,
    de: lv ? nut.filter(n => !(n.r <= lv.left || n.l >= lv.right || n.d <= lv['top'] || n.tr >= lv.bottom)).map(n => n.chu) : []}); })()`;

// M35 (0.11.2 T11-07; QĐ678; quy chuẩn không ngắt dòng giữa 01 cụm từ, không cắt chữ): Cài đặt › Cập nhật, bảng Lịch sử cập nhật ở máy
// tính 1280 / 1100 / 1024 / 900 / 768 (Cài đặt có cột menu nên khung bảng hẹp). 03 hàng mẫu vẽ bằng veCapNhat (không phụ thuộc dữ liệu
// máy thử). Đo: ô Nội dung rộng từ 200 px, 0 chữ bị cắt, 0 tiếng bị bẻ 02 dòng, mọi ô nằm trong hàng, 0 cuộn ngang, số bản thẳng
// hàng ngày cài (dòng chữ đầu, lệch ≤ 01 px – CDO SOAT-0112-CDO-T1107). Đi chung lượt M11
const KHO_M35 = [[1280, 800, false], [1100, 800, false], [1024, 768, false], [900, 800, false], [768, 1024, false]];
const VAO_M35 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const t = [...document.querySelectorAll('[data-tab="capnhat"]')].find(e => e.offsetParent !== null); if (t) { t.click(); await ngu(1500); }
  const d = (typeof D !== 'undefined') && D.capnhat; if (!d || typeof veCapNhat !== 'function') return;
  const tt = Object.assign({}, d.tomtat || {}, {'9.9.3': 'Chuông đọc từng tin, linh vật đổi mép và nhớ chỗ', '9.9.1': 'Trò chuyện với AI, kỹ năng và quy tắc'});
  veCapNhat(Object.assign({}, d, {tomtat: tt, lichsu: [{ban: '9.9.3', luc: '2026-12-09T12:00:00+07:00', kiem: {dat: true, chu: 'đạt 06/06 bước'}},
    {ban: '9.9.2', luc: '2026-12-07T21:00:00+07:00', kiem: {dat: false, chu: 'cảnh báo 01 bước'}}, {ban: '9.9.1', luc: '2026-12-05T09:00:00+07:00', kiem: null}]}));
  await ngu(400); })()`;
const DO_M35 = `(() => { const ls = document.getElementById('ls-capnhat'); if (!ls || !ls.offsetParent) return {loi_man: 'không thấy bảng Lịch sử cập nhật'};
  const bang = ls.parentElement, br = bang.getBoundingClientRect(), td = bang.querySelector('.hang.tieu-de');
  const hang = [...ls.querySelectorAll(':scope > .hang')].map(h => { const o = [...h.children], hr = h.getBoundingClientRect();
    const nd = o.find(x => x.dataset.l === 'Nội dung'), nc = o.find(x => x.dataset.l === 'Ngày cài'); if (!nd || !nc) return {thieu_o: true};
    const bevo = [], tw = document.createTreeWalker(nd, NodeFilter.SHOW_TEXT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) { let i = 0; for (const m of n.nodeValue.split(' ')) { if (m.trim()) { const r = document.createRange();
      r.setStart(n, i); r.setEnd(n, i + m.length); if (new Set([...r.getClientRects()].filter(q => q.width > 0).map(q => Math.round(q['top']))).size > 1) bevo.push(m); }
      i += m.length + 1; } }
    const dau = e => { const g = document.createRange(); g.selectNodeContents(e); const r = [...g.getClientRects()].filter(q => q.width > 0);
      return r.length ? r[0]['top'] : null; };   // dòng chữ đầu của ô (không tính nhãn ::before)
    const tb = dau(o[0]), tn = dau(nc);
    return {ban: o[0].textContent, lech: tb === null || tn === null ? null : Math.round(Math.abs(tb - tn) * 10) / 10, nd_w: Math.round(nd.getBoundingClientRect().width), cat: nd.scrollWidth > nd.clientWidth + 1 || nc.scrollWidth > nc.clientWidth + 1,
      bevo: bevo.slice(0, 3), ngoai: o.filter(x => { const r = x.getBoundingClientRect(); return r.right > hr.right + 0.5 || r.left < hr.left - 0.5; }).length}; });
  return {W: innerWidth, bang: [Math.round(br.left), Math.round(br.width)], td_hien: !!(td && td.getClientRects().length), hang,
    cuon_ngang: document.documentElement.scrollWidth > innerWidth + 1}; })()`;

// M36 (0.12.8; QĐ678 bố cục cân đối; CDO đo lệch trái 364 px ở 1440): Trò chuyện mới, khối trống – vòng biểu tượng và mọi dòng cùng trục giữa khối, khe giữa các dòng 10 px (QĐ448)
const VAO_M36 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms));
  const n = [...document.querySelectorAll('#p08 [data-tc-moi]')].find(e => e.offsetParent !== null); if (n) { n.click(); await ngu(700); } })()`;
const DO_M36 = `(() => { const k = document.querySelector('#p08 .tc-rong'); if (!k || !k.offsetParent) return {loi_man: 'không thấy khối trống Trò chuyện mới'};
  const giua = e => { const r = e.getBoundingClientRect(); return Math.round((r.left + r.width / 2) * 10) / 10; };
  const t = k.closest('.tc-than'), c = [...k.children].map(e => e.getBoundingClientRect()), m = k.querySelector('.mau').getBoundingClientRect(), b = k.getBoundingClientRect();
  return {khe: c.slice(1).map((r, i) => Math.round((r['top'] - c[i].bottom) * 10) / 10), mau: Math.round(m.width), mau_tran: m.left < b.left - 1 || m.right > b.right + 1 || document.documentElement.scrollWidth > innerWidth + 1, cao: Math.round(b.height), W: innerWidth, khoi: giua(k), than: giua(t), con: [...k.children].map(e => [e.className || e.tagName, giua(e)]), tran: k.scrollWidth > k.clientWidth + 1}; })()`;

// Điện thoại cuộn hết trang (QĐ681): dòng cuối so với thanh tab dưới, vị trí đầu màn trước / sau
const DO_DAY = `const doDay = async p => { const dm = document.querySelector('.thanh-tren'), tab = document.querySelector('nav.tab-duoi'), truoc = dm.getBoundingClientRect()['top'];
    const cuon = [document.scrollingElement, ...document.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 2 && (e === document.scrollingElement || /(auto|scroll)/.test(getComputedStyle(e).overflowY)) && e.contains(p));
    cuon.forEach(e => { e.scrollTop = e.scrollHeight; }); await new Promise(r => setTimeout(r, 400));
    const la = [...p.querySelectorAll('*')].filter(e => e.getClientRects().length > 0 && (!e.children.length || e.matches('button'))).map(e => e.getBoundingClientRect().bottom);
    const day = {cuon: Math.round(cuon.reduce((a, e) => Math.max(a, e.scrollTop), 0)), cuoi: Math.round(Math.max(...la)), tab: Math.round(tab.getBoundingClientRect()['top']), dau: [Math.round(truoc), Math.round(dm.getBoundingClientRect()['top'])]};
    cuon.forEach(e => { e.scrollTop = 0; }); await new Promise(r => setTimeout(r, 200)); return day; };`;

// M37 (0.12.8 T128-04; QĐ898, QĐ899, QĐ678): màn Cổng nạp – 24 lô giả đặt ngay trên trang, không gọi Drive: 04 ô đếm thẳng hàng cùng cỡ, không tràn,
// nút đủ lớn để bấm, hộp Xem trước nằm trọn màn; điện thoại cuộn hết trang: dòng cuối nằm trên thanh tab, đầu màn đứng yên (QĐ681)
const VAO_M37 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); await ngu(500); CGN.lan++;
  const N = ['a', 'b', 'c'], T = ['xlsx', 'pdf', 'zip'], ds = Array.from({length: 24}, (_, i) => ({lonap_id: 'GIA' + i, ten_hienthi: 'Bangke_Doisoat_Donvi_Vanchuyen_Quy' + i + '.' + T[i % 3], nhom: N[i % 3], dinhdang: T[i % 3], co_byte: 4096 * (i + 1), tao_luc: Date.now() - i * 60000, trangthai_day: i % 8 === 7 ? 'loi' : 'da_day', nguoi: 'nguoi_gia'}));
  CGN.d = {ds, tong: 24, dem: {a: 8, b: 8, c: 8}, drive: true}; CGN.ds = ds; CGN.het = true; veCgn(); await ngu(400); })()`;
const DO_M37 = `(async () => { ${DO_DAY} const p = document.querySelector('#p04'); if (!p || !p.offsetParent || !p.querySelector('#cgn-o4')) return {loi_man: 'không thấy màn Cổng nạp'};
  const o = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r['top']), Math.round(r.width), Math.round(r.height)]; }, thay = e => e.getClientRects().length > 0;
  const kq = {W: innerWidth, mb: S.xem === 'mb', o4: [...p.querySelectorAll('#cgn-o4 .cgn-o')].map(o), hang: p.querySelectorAll('[data-cgn-hang]').length, tran: document.documentElement.scrollWidth > innerWidth + 1,
    tran_o: [...p.querySelectorAll('.the, .cgn-o')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.className), nut: [...p.querySelectorAll('button')].filter(thay).map(e => [e.getAttribute('aria-label') || e.innerText.trim().slice(0, 30), ...o(e).slice(2)])};
  if (kq.mb) { kq.cat = [...p.querySelectorAll('#cgn-o4 .p')].filter(e => e.scrollWidth > e.clientWidth || e.scrollHeight > e.clientHeight).map(e => e.innerText); kq.day = await doDay(p); }
  CGN.xem = {r: CGN.ds[0], i: 0, kq: {nhom: 'a', loi_tep: null, cat_xem: false, tong_sheet: 1, sheet: [{ten: 'Trang 1', hang: Array.from({length: 20}, (_, i) => Array.from({length: 12}, (_, c) => i ? String(i * c) : 'Cột ' + c)), so_hang: Array.from({length: 20}, (_, i) => i + 1), loi: [], so_loi: 0, loi_trang: null, cat_xem: false}]}};
  cgnHop(CGN.ds[0], true, '<div class="cgn-xem" id="cgn-xem"></div>'); cgnVeXem(); await new Promise(r => setTimeout(r, 400));
  const h = document.querySelector('#cgn-lop .cgn-hop'); kq.hop = h && thay(h) ? o(h) : null; kq.cao = innerHeight; kq.bang = p.ownerDocument.querySelectorAll('#cgn-xem tbody tr').length; dongHop(); return kq; })()`;

// M38 (0.12.8; QĐ677, QĐ681; 0.12.9 QĐ685): màn Bộ mã chung trên điện thoại – 115 dòng giả đặt ngay trên trang ở 04 bảng dùng chung hàm vẽ (SKU, Giá vốn, Nhân viên, Mã ngoài):
// mỗi lượt hiện 100 dòng, cuộn tới cuối phải đủ 115/115; bảng SKU cuộn hết trang như M37
const VAO_M38 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)); await ngu(500); if (!BMC.th) return;
  window.m38Bang = dm => { BMC.dm = dm; BMC.loc = BMC.locGhep = 'tat'; BMC.tim = ''; BMC.hien = 100;
    BMC.ds = Array.from({length: 115}, (_, i) => ({id: 'GIA' + i, ma: 'MAGIA' + i, ten: 'Mẫu ' + i, loai: 'don', trangthai: 'dung', phienban: 1, sku_ma: 'SKUGIA' + i, sku_ten: 'Sản phẩm mẫu ' + i, gia_chiec: 10, tien_ma: 'MYR', nguon: 'tiktok', shop_id: 'S1', ma_ngoai: 'NGOAI' + i, doituong_id: null, hieuluc_tu: '2026-01-01', hieuluc_den: null}));
    veBmc(); }; m38Bang('sku'); await ngu(400); })()`;
const DO_M38 = `(async () => { ${DO_DAY} const p = document.querySelector('#p06'); if (!p || !p.offsetParent || !p.querySelector('.bmv-ds')) return {loi_man: 'không thấy màn Bộ mã chung'};
  const ngu = ms => new Promise(r => setTimeout(r, ms)), dem = () => p.querySelectorAll('.bmv-th:not([data-bmc-tai])').length, ra = {dau: dem(), bang: {}};
  for (const dm of ['giavon_tam', 'nhanvien', 'mangoai', 'sku']) { m38Bang(dm); await ngu(200);      // cuộn tới cuối như người dùng, tới khi trang không dài thêm
    const cuon = [document.scrollingElement, ...document.querySelectorAll('*')].filter(e => (e === document.scrollingElement || /(auto|scroll)/.test(getComputedStyle(e).overflowY)) && e.contains(p));
    for (let i = 0, cu = -1; i < 6 && cu !== dem(); i++) { cu = dem(); cuon.forEach(e => { e.scrollTop = e.scrollHeight; }); await ngu(300); }
    ra.bang[dm] = dem(); cuon.forEach(e => { e.scrollTop = 0; }); await ngu(100); }
  return {...ra, hang: dem(), day: await doDay(p)}; })()`;

// M39 (0.12.10 T1210-13; QĐ448, QĐ461): lề trái câu trả lời AI không đổi theo độ dài câu – câu ngắn, dài, có bảng, có tệp, dòng đang trả lời
const DO_M39 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)), th = document.querySelector('#p08 .tc-than'); if (!th || typeof veTin !== 'function') return {loi_man: 'không thấy vùng tin Trò chuyện'};
  const hoi = x => ({id: 'h', vai: 'nguoi', noidung: 'Chào', luc: '2026-01-05T09:00:00Z', ...x}), ai = s => ({id: 'a', vai: 'ai', noidung: s, luc: '2026-01-05T09:00:05Z'});
  const cot = '| Ngày | Doanh thu | Chi phí quảng cáo | Tỷ lệ chi phí quảng cáo | Số đơn |', gach = '|---|---|---|---|---|', dong = '| 05/01 | 1.000 | 100 | 10% | 5 |', xuong = String.fromCharCode(10);
  const ca = {ngan: [hoi(), ai('Chào bạn.')], dai: [hoi(), ai('Câu trả lời mẫu đủ dài để xuống nhiều dòng trên mọi khổ màn. '.repeat(12))], bang: [hoi(), ai([cot, gach, dong, dong].join(xuong))],
    tep: [hoi({noidung: '', tep: [{ma: 'm1', ten: 'So_Thu.csv', kichco: 1200}]}), ai('Đã đọc.')], cho: [hoi()]};
  const ra = {W: innerWidth, mb: !!document.querySelector('#app.mb'), o: {}};
  for (const k of Object.keys(ca)) { veTin(ca[k]); if (k === 'cho') { document.getElementById('ds-tin').insertAdjacentHTML('beforeend', htmlChay()); S.tc = 'dang'; ve(); } await ngu(150);
    const e = th.querySelector('.tn.ai'), r = e && e.offsetParent && e.getBoundingClientRect(), v = th.getBoundingClientRect(), so = x => Math.round(x * 10) / 10;
    ra.o[k] = r ? {trai: so(r.left), phai: so(innerWidth - v.right), tran: document.documentElement.scrollWidth > innerWidth + 1 || r.right > v.right + 1} : null; }
  veTin([]); return ra; })()`;

// M40 (0.12.10 KT-01210-08; QĐ1110, QĐ747): bấm Gửi lúc đang trích dẫn mà tệp còn tải, tệp lỗi, tệp nén có mật khẩu chờ lượt trước → hộp báo
// nằm trên khối trích, cách 08; bấm được nút bỏ trích; đoạn trích, chữ, tệp còn đủ
const DO_M40 = `(async () => { const ngu = ms => new Promise(r => setTimeout(r, ms)), o = document.querySelector('#tc-o'), e = document.querySelector('#tb-msg'); if (!o || typeof tkChan !== 'function') return {loi_man: 'không thấy ô nhập Trò chuyện'};
  const ra = {W: innerWidth, o: {}}, so = x => Math.round(x * 10) / 10, ca = {dang_tai: {}, loi: {loi: 'Lỗi mẫu'}, mat_khau: {ma: 'm1', mk: 'x', can_mk: true}};
  for (const k of Object.keys(ca)) { e.hidden = true; TK.cho = false; TT.trich = {id: 'a', chu: 'Đoạn trích mẫu'}; ttVeTrich(); TK.ds = [{so: 990, ten: 'So_Thu.zip', co: 1200, xong: new Promise(() => {}), ...ca[k]}]; tkVe(); o.value = 'Vì sao'; onCao(o);
    const ht = D.htId; if (k === 'mat_khau') { S.tc = 'dang'; D.htId = 'h1'; } await ngu(150); if (k === 'mat_khau') hcXep(); else guiTin(); D.htId = ht; await ngu(250);
    const hop = !e.hidden && e.getBoundingClientRect(), t = document.querySelector('#tc-trich'), rt = t && t.getBoundingClientRect(), d = document.querySelector('#p08 .tc-day').getBoundingClientRect(), n = t && t.querySelector('[data-trich-bo]'), rn = n && n.getBoundingClientRect();
    ra.o[k] = hop && rt ? {khe: so(d.y - hop.bottom), de: so(Math.max(0, Math.min(hop.bottom, rt.bottom) - Math.max(hop.y, rt.y))), bam: n.contains(document.elementFromPoint(rn.left + rn.width / 2, rn.y + rn.height / 2)), con: [!!TT.trich, o.value, TK.ds.length]} : null; }
  e.hidden = true; TK.ds = []; TK.cho = false; TT.trich = null; S.tc = 'co'; ttVeTrich(); tkVe(); o.value = ''; onCao(o); return ra; })()`;

const NOI =(...ds) => '(async () => { ' + ds.map(x => 'await ' + x + ';').join(' ') + ' })()';   // chạy lần lượt, chờ xong từng bước
export const CA = [];
if (BAI.includes('M35')) for (const k of KHO_M35)   // T11-07: khổ riêng của M35, không theo KHO của lượt
  CA.push({ten: 'M35_lscn', kho: k, chedo: CHEDO, cho: 2200, truoc: NOI(MO('09'), VAO_M35), cho_sau: 400, do: DO_M35, anh: false});
for (const kho of KHO) {
  const nho = kho[0] === 1440 || kho[0] === 390;
  for (const t of MAN) {
    if (BAI.includes('M01')) CA.push({ten: 'M01_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: MO(t), cho_sau: 500, do: DO_M01, anh: false});
    if (BAI.includes('M01D') && kho[2] && t === '08') for (const co of CO_M01D) for (const [vt, chon] of [['', '#ds-ht .ht-ba'], ['chan_', '#tc-chan button']])
      CA.push({ten: 'M01D_p08_' + vt + co, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_M01D, VAO_M01H(co), Y_M01D(chon)), cho_sau: 500, do: DO_M01D, anh: false});   // SUA-P08-DS (+ O2 chân)
    if (BAI.includes('M01K') && !kho[2]) CA.push({ten: 'M01K_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), VAO_M01K), cho_sau: 500, do: DO_M01K, anh: false});   // KEP-MT
    if (BAI.includes('M01L') && !kho[2] && t === '09') for (const co of CO_M01L) for (const anh of [0, 1])   // SUA-T1006-H13
      CA.push({ten: 'M01L_p09_' + co + (anh ? '_anh' : ''), kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('09'), VAO_M01L(co, anh)), cho_sau: 500, do: DO_M01L, anh: false});
    if (BAI.includes('M01H') && kho[2]) for (const co of CO_M01H) CA.push({ten: 'M01H_p' + t + '_' + co, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), VAO_M01H(co)), cho_sau: 500, do: DO_M01H, anh: false});   // QĐ767
    if (BAI.includes('M01H') && kho[2] && t === '07') for (const co of CO_M01H) CA.push({ten: 'M01H_p07du_' + co, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('07'), VAO_M01H(co), VAO_TGDU), cho_sau: 500, do: DO_TGDU, anh: false});   // T126-03b
    if (BAI.includes('M01T')) CA.push({ten: 'M01T_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), VAO_M01T), cho_sau: 300, do: DO_M01T, anh: false});   // DUNG-P13 B
    if (BAI.includes('M01U')) CA.push({ten: 'M01U_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), VAO_M01U), cho_sau: 300, do: DO_M01U, anh: false});   // SUA-M01-CUON
    if (BAI.includes('M01C')) CA.push({ten: 'M01C_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: MO(t), cho_sau: 500, do: DO_M01C, anh: false});
    if (BAI.includes('M05')) CA.push({ten: 'M05_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: MO(t), cho_sau: 500, do: DO_M05, anh: false});
    if (BAI.includes('M05D')) CA.push({ten: 'M05D_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), CHEN(t)), cho_sau: 500, do: DO_M05, anh: false});
    if (BAI.includes('M05C')) CA.push({ten: 'M05C_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), CHEN(t)), cho_sau: 500, do: DO_M05C, anh: false});
    if (BAI.includes('M06')) CA.push({ten: 'M06_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: MO(t), cho_sau: 500, do: DO_M06, anh: false});
    if (BAI.includes('M02')) CA.push({ten: 'M02_p' + t, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO(t), CHEN(t)), cho_sau: 500, do: DO_M02(t), anh: nho});
  }
  if (BAI.includes('M07') && !kho[2]) CA.push(...CA_M07(kho, NOI));
  if (BAI.includes('M07') && kho[2]) CA.push({ten: 'M07_390', kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 400, do: `(() => { const v = document.querySelector('#p08 .tc-vach'); return {vach_hien: !!v && v.getClientRects().length > 0, dai_hien: [...document.querySelectorAll('#p08 .tc-dai, [data-tc-thu]')].some(e => e.getClientRects().length > 0)}; })()`});
  if (BAI.includes('M04')) for (const b of ['menu', 'con', 'xoa', 'dong', 'doiten', 'chiase', 'dslink', 'thuhoi']) CA.push({ten: (b === 'doiten' ? 'M05R_' : 'M04_') + b, kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 600, do: DO_M04(b), anh: b !== 'dong' && b !== 'doiten'});
  if (BAI.includes('M16')) CA.push({ten: 'M16_tu_tai', kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 600, do: DO_M16, anh: false});
  if (BAI.includes('M17')) CA.push({ten: 'M17_tin_cu', kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 300, do: DO_M17, anh: false});
  if (BAI.includes('M10') && !kho[2]) CA.push({ten: 'M10_p08', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), CHEN_100), cho_sau: 400, do: DO_M10, anh: true});
  if (BAI.includes('M11') && !kho[2]) CA.push({ten: 'M11_thanh', kho, chedo: CHEDO, cho: 2200, truoc: MO('03'), cho_sau: 400, do: DO_M11, anh: kho[0] === 1440});
  if (BAI.includes('M12') && !kho[2]) for (const n of ['thongbao', 'chung']) CA.push({ten: 'M12_' + n, kho, chedo: CHEDO, cho: 2200, truoc: MO('09'), cho_sau: 600, do: DO_M12(n), anh: kho[0] === 1440});
  if (BAI.includes('M14')) for (const tt of ['ds', 'ct', 'loi']) CA.push({ten: 'M14_' + tt, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('27'), DAT_KN(tt)), cho_sau: 500, do: DO_M14, anh: kho[0] === 1440 || kho[2]});
  if (BAI.includes('M28')) { for (const tt of ['loi', 'ai_cho', 'ai_loi', 'ts', 'het', 'duyet', 'tach', 'dung', 'bao']) CA.push({ten: 'M28_' + tt, kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('27'), DAT_SUA(tt)), cho_sau: 500, do: DO_M28, anh: kho[0] === 1440 || kho[2]});   // 0.11.0 P12 PD39–PD41
    CA.push({ten: 'M28_doi', kho, chedo: CHEDO, cho: 2200, truoc: MO('27'), cho_sau: 500, do: DO_M28_DOI, anh: false}); }
  if (BAI.includes('M15')) CA.push({ten: 'M15_q26', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('09'), DAT_Q26), cho_sau: 500, do: DO_M15, anh: kho[0] === 1440 || kho[2]});   // L-P8-2
  if (BAI.includes('M23')) for (const tt of ['truoc', 'sau']) CA.push({ten: 'M23_' + tt, kho, chedo: CHEDO, cam: !!kho[2], cho: 2200, truoc: NOI(MO('13'), DAT_TTD(tt)), cho_sau: 500, do: DO_M23, anh: kho[0] === 1440 || kho[2]});
  if (BAI.includes('M24') && kho[0] === 1440) { CA.push({ten: 'M24_the', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('13'), DAT_TTD('truoc')), cho_sau: 500, chuot_tinh: KEO_M24, do: DO_M24, anh: true});
    CA.push({ten: 'M24_tk', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('13'), DAT_TTD('truoc')), cho_sau: 500, chuot_tinh: KEO_M24_TK, do: DO_M24, anh: false});
    CA.push({ten: 'M24_cam', kho: [844, 390, true], chedo: CHEDO, cam: true, cho: 2200, truoc: NOI(MO('13'), DAT_TTD('truoc')), cho_sau: 500, do: DO_M24, anh: true}); }   // S5: điện thoại xoay ngang, cảm ứng, không .mb
  if (BAI.includes('M22')) CA.push({ten: 'M22_xd', kho, chedo: CHEDO, cam: !!kho[2], cho: 2200, truoc: NOI(MO('08'), DAT_XD), cho_sau: 500, do: DO_M22, anh: kho[0] === 1440 || kho[2]});   // 0.11.0 P19 PD85
  if (BAI.includes('M26')) for (const chu of [true, false]) CA.push({ten: 'M26_dxk_' + (chu ? 'chu' : 'khac'), kho, chedo: CHEDO, cam: !!kho[2], cho: 2200,   // 0.11.0 P21 T4-08
    truoc: NOI(MO('08'), DAT_DXK(chu)), cho_sau: 500, do: DO_M26, anh: chu && (kho[0] === 1440 || kho[2])});
  if (BAI.includes('M29')) { for (const tt of ['tom', 'hop', 'menu', 'menu_tat', 'tran', 'co_tat']) CA.push({ten: 'M29_' + tt, kho, chedo: CHEDO, cam: !!kho[2], cho: 2200, truoc: NOI(MO('08'), DAT_P13(tt)), cho_sau: 500, do: DO_M29, anh: kho[0] === 1440 || kho[2]});   // 0.11.0 P13 T3-06
    CA.push({ten: 'M29_doi', kho, chedo: CHEDO, cam: !!kho[2], cho: 2200, truoc: MO('08'), cho_sau: 500, do: DO_M29_DOI, anh: false}); }
  if (BAI.includes('M27')) CA.push(...CA_M27(kho));   // 0.11.0 P19 PD84, PD117, PD118 (QĐ714–QĐ716)
  if (BAI.includes('M25')) CA.push(...CA_M25(kho));   // 0.11.0 P19 PD84 (QĐ710): khung xem cách ly – dữ liệu maythu_ci.gieo_m25
  if (BAI.includes('M08')) CA.push({ten: 'M08_p13', kho, chedo: CHEDO, cho: 2200, truoc: MO('13'), cho_sau: 800, do: DO_M08, anh: true});
  if (BAI.includes('M08')) CA.push({ten: 'M08_tk', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('13'), DAT_TTD('truoc')), cho_sau: 800, do: DO_M08, anh: true});   // SUA-M08-VCTK: dữ liệu mẫu có tài khoản đã nối (cùng mẫu M24_tk)
  if (BAI.includes('M34') && kho[2]) for (const tat of [false, true])   // SUA-CHUNG-360 (QĐ779)
    CA.push({ten: 'M34_chung_' + (tat ? 'tat' : 'bat'), kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('09'), VAO_M34(tat)), cho_sau: 500, do: DO_M34, anh: false});
  if (BAI.includes('M33')) CA.push({ten: 'M33_giongnoi', kho, chedo: CHEDO, cho: 2200, truoc: MO('09'), cho_sau: 300, do: DO_M33, anh: false});   // T10-10b
  if (BAI.includes('M36')) CA.push({ten: 'M36_tcrong', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_M36), cho_sau: 300, do: DO_M36, anh: false});   // 0.12.8
  if (BAI.includes('M38') && kho[2]) CA.push({ten: 'M38_bomachung', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('06'), VAO_M38), cho_sau: 300, do: DO_M38, anh: false});   // 0.12.8 (QĐ681)
  if (BAI.includes('M37')) CA.push({ten: 'M37_congnap', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('04'), VAO_M37), cho_sau: 300, do: DO_M37, anh: false});   // 0.12.8 T128-04
  if (BAI.includes('M39')) for (const k of kho[0] === 390 ? [kho, [768, 1024, true]] : [kho])   // 0.12.10 T1210-13: thêm khổ 768 của riêng ca này
    CA.push({ten: 'M39_letin', kho: k, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_CUOC_08), cho_sau: 300, do: DO_M39, anh: false});
  if (BAI.includes('M40')) for (const k of kho[0] === 390 ? [kho, [768, 1024, true]] : [kho])   // 0.12.10 KT-01210-08
    CA.push({ten: 'M40_hoptrich', kho: k, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_CUOC_08), cho_sau: 300, do: DO_M40, anh: false});
  if (BAI.includes('M32')) CA.push({ten: 'M32_nhan', kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 300, do: DO_M32, anh: false});   // SUA-C907-NHAN
  if (BAI.includes('M31')) CA.push({ten: 'M31_hopbao', kho, chedo: CHEDO, cho: 2200, truoc: MO('08'), cho_sau: 300, do: DO_M31, anh: false});   // SUA-C907
  if (BAI.includes('M30')) CA.push({ten: 'M30_bang', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_CUOC_08), cho_sau: 400, do: DO_M30, anh: false});   // SUA-C905
  if (BAI.includes('M19')) CA.push({ten: 'M19_dai', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_M19), cho_sau: 500, do: DO_M19, anh: kho[0] === 1440 || kho[2]});   // 0.11.0 T10-02
  if (BAI.includes('M03')) CA.push({ten: 'M03_p08', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_CUOC_08, CHEN('08')), cho_sau: 500, do: DO_M03, anh: false});
}
