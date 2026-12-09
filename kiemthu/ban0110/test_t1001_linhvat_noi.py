"""Bài kiểm 0.11.0 cụm ⑩ T10-01 – linh vật nổi mọi trang sau đăng nhập (QĐ424, QĐ425, QĐ456; bản vẽ DM QĐ692 lv_noi.js;
CDA phiếu 23 mục 81; CPO L1–L6 06/12/2026; hợp đồng HD-T1001; CPO TRA-HOI-T1001 (1)–(3); CDO 126.Sansang_T1001 K1–K14).

- Gốc #lvn.lvn, nút .lvn-than (<button>, nhãn đọc "Mở menu linh vật" QĐ692 L13); data-ra="1" khi bước ra, data-keo khi kéo.
- Khóa trình duyệt igm360_lv_y (số 0–1, kẹp 0,06–0,94; vắng / hỏng → 0,5 máy tính, 0,45 điện thoại < 700) và igm360_lv_tat ("1" = tắt).
- Màn 01 và lúc tắt: 0 phần tử; bấm / Enter / Space: bước ra ↔ nép (T10-08 mới có menu); Esc trên nút: nép; kéo dọc, thả thì hút mép
  phải và nép; 0 phím mũi tên (L4 như mã gốc linh vật); 0 lời gọi /api; máy yếu / giảm chuyển động (lvTinh) → lớp .tinh.
- Thân = linh vật 3D màn 01 bỏ bệ xanh; dangnhap3d.css: bộ chọn thân linh vật :is(#s01,.lvn), bệ / đĩa / màu #0E44C4 chỉ #s01.
- Cài đặt › Linh vật (L2): ngăn thứ 08 (icon smile I02 QĐ692), dòng bật / tắt "Linh vật" + dòng phụ L01 (QĐ692).
Số đo phần tử thật (K2–K14): bộ ca CDO 126.Sansang_T1001 trên Edge – bài này giữ hợp đồng.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

KHOI_A, KHOI_B = "// <LVNOI> ", "// </LVNOI>"
CSS_A, CSS_B = "/* <LVNOI> ", "/* </LVNOI> */"
# 0.11.2 T11-04 (QĐ795 02 mép thay "mép phải"): dòng phụ = chữ chờ duyệt R1 cột A (cũ: "Nổi ở mép phải mọi trang, … kéo lên, xuống để đổi chỗ.")
L01 = "Nổi ở\\u00a0mép\\u00a0màn\\u00a0hình mọi\\u00a0trang, đổi\\u00a0vẻ\\u00a0mặt theo\\u00a0việc\\u00a0AI đang\\u00a0làm. Bấm\\u00a0để\\u00a0mở menu\\u00a0nhanh; kéo\\u00a0để\\u00a0đổi\\u00a0chỗ, thả\\u00a0sát\\u00a0mép thì\\u00a0nép\\u00a0vào."   # 0.11.2: chữ trong mã nguồn giữ liền cụm bằng \u00a0 (CDO đo 08 khổ)


def khoi(s, a, b):
    i = s.index(a)
    return s[i:s.index(b, i) + len(b)]


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.css3d = kn_node.doc("dangnhap3d.css")
        cls.k = khoi(cls.app, KHOI_A, KHOI_B)
        cls.css = khoi(cls.ix, CSS_A, CSS_B)

    def test_chu_da_duyet(self):   # QĐ692 L13 (nhãn đọc), L01 (dòng phụ), tên dòng / ngăn theo ảnh LV_S_*_Macdinh
        self.assertIn("const CHU_LVN = {mo: 'Mở menu linh vật', ten: 'Linh vật',", self.k)
        self.assertIn("phu: '" + L01 + "'};", self.k)

    def test_khoa_trinh_duyet_va_khong_goi_may_chu(self):   # CDA 81: khóa igm360_<tên>, 0 API
        self.assertIn("const LVN = {ky: 'igm360_lv_y', tat: 'igm360_lv_tat', keo: null, boBam: false, bien: [.06, .94]};", self.k)
        # T10-04 (Tasklist_0110 T10-04 "lưu trình duyệt"; CTO HD-T1001, CPO CHỐT 129 R3): + khóa cỡ igm360_lv_co
        self.assertEqual(sorted(set(re.findall(r"igm360_\w+", self.k))), ["igm360_lv_ben", "igm360_lv_co", "igm360_lv_tat", "igm360_lv_y"])   # 0.11.2 T11-04 (QĐ795): + khóa mép igm360_lv_ben (ghi khi thả)
        for cam in ("api(", "fetch(", "EventSource", "XMLHttpRequest", "sessionStorage"):
            self.assertNotIn(cam, self.k, cam)

    def test_khong_do_khoi_trong_luc_dat(self):   # G02: không đọc cỡ phần tử; riêng lvnBien đo 02 thanh (CPO T1001-KEP-DT)
        i = self.k.index("function lvnBien(dt, co) {")
        bien = self.k[i:self.k.index("\n}\n", i) + 2]
        self.assertEqual(self.k.count("getBoundingClientRect"), 1)
        self.assertIn("getBoundingClientRect", bien)
        # KEP-MT (CPO 06/12/2026, QĐ424, QĐ442 đk 1): thêm cụm nút đầu màn .vi-tri cho kẹp trên ở máy tính – bài test_kep_mt_linhvat
        self.assertEqual(re.findall(r"querySelector\('([^']+)'\)", bien) + re.findall(r"khung\('([^']+)'\)", bien), ["header.thanh-tren", "nav.tab-duoi", ".vi-tri"])
        self.assertNotIn("setProperty", bien)
        self.assertIn("    LVN.bien = lvnBien(dt, co);", self.k)                 # đo 01 lần mỗi lần vẽ / đổi khổ, không đo lúc kéo
        for cam in ("offsetHeight", "offsetWidth", "clientWidth", "clientHeight", "getComputedStyle"):
            self.assertNotIn(cam, self.k, cam)
        self.assertNotIn("Arrow", self.k)   # L4: mã gốc linh vật không có phím mũi tên → không thêm

    def test_goi_trong_ve_va_doi_kho(self):
        self.assertIn("  lvnVe();   // 0.11.0 T10-01: linh vật nổi (màn 01, đang tắt → 0); đặt trước veNhom – bài ban086 test_y52 giữ veNhom cuối ve()\n"
                      "  veNhom();   // Y52: thu gọn nhóm thanh trái\n}", self.app)   # đủ bộ Docker 11:14 0e42b40: test_y52 dòng 68
        self.assertIn("addEventListener('resize', () => lvnVe());", self.k)

    def test_css_lop_duoi_moi_thanh_menu_hop(self):   # L5: z < 80 (lớp hộp), dưới thanh 20+, menu 30 / 60
        z = re.findall(r"z-index:(\d+)", self.css)
        self.assertEqual(z, ["15"])
        self.assertIn(".lvn{position:fixed;right:0;top:50%;z-index:15;width:var(--co);height:var(--co);transform:translateY(-50%);pointer-events:none}", self.css)
        self.assertIn("transform:translateX(48%)", self.css)   # QĐ456 nép 48%
        self.assertIn('.lvn.dt[data-ra="1"]{right:12px}', self.css)   # điện thoại bước ra cách mép 12 px (bản vẽ DM)
        self.assertIn(".lvn-than:focus-visible{outline:2px solid var(--xanh-chu)", self.css)   # K10 vòng tiêu điểm 02 px
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", self.css))   # 0 mã màu ngoài :root
        self.assertNotIn("!important", self.css)   # CDA 85 G9: 0 !important mới
        self.assertIn(".lvn.tinh .lvn-than{transition:none}", self.css)   # L6: lvTinh có sẵn
        self.assertIn("@media (prefers-reduced-motion:reduce){.lvn-than{transition:none}}", self.css)
        for mau in ("#0E44C4", "rgba(14,68,196", "rgba(8,30,90", "linear-gradient(160deg"):   # CDA 85 G4
            self.assertNotIn(mau.lower(), self.css.lower())
        for v in re.findall(r"var\((--[\w-]+)", self.css):
            self.assertTrue(v in ("--co", "--k") or re.search(r":root[^{]*\{[^}]*" + re.escape(v) + ":", self.ix), v)

    def test_dangnhap3d_than_dung_chung_be_mau_chi_s01(self):   # CPO TRA-HOI-T1001 (1)
        for c in (":is(#s01,.lvn) .lv-nguoi{", ":is(#s01,.lvn) .lv-cau{", ":is(#s01,.lvn) .vang{", ":is(#s01,.lvn) .lv-o{",
                  ":is(#s01,.lvn) .lv-mat{", ":is(#s01,.lvn) .lv-o .vang{"):
            self.assertIn(c, self.css3d)
        for c in ("#s01 .be{", "#s01 .be i{", "#s01 .dia{", "#s01 .sk{", "#s01 .nen{", "#s01 .kb{"):
            self.assertIn(c, self.css3d)
        for c in (".lvn) .be", ".lvn) .dia", ".lvn) .sk{", ".lvn) .nen", ".lvn) .kb", ".lvn) .qd", ".lvn) .dt-vao"):
            self.assertNotIn(c, self.css3d)
        # tắt chuyển động: nới đúng 02 quy tắc có sẵn (CDA 85 G10), không thêm !important (G9)
        self.assertIn("@media (prefers-reduced-motion:reduce){:is(#s01,.lvn) .lv-goc *{animation:none!important}}", self.css3d)
        self.assertIn(":is(#s01,.lvn).tinh .lv-goc *,#s01.tinh .nen *,", self.css3d)
        self.assertEqual(self.css3d.count("!important"), 7)   # như 1288279 (đo git show)
        # G5: không chép bệ; T10-03 (CPO GIAO-T1003, QĐ442 d, CDO 128 V6): giữ bóng đất .lv-dat
        self.assertIn("const be = v.querySelector('.be'); if (be) be.remove();", self.k)
        self.assertIn("v.querySelectorAll('.huy').forEach(x => x.remove());", self.k)

    def test_ngan_cai_dat(self):   # L2 + QĐ692 I02; vị trí theo ảnh LV_S_1024_Macdinh (trước Tài khoản và 02 lớp)
        # T10-10b: chuỗi dò đổi theo QĐ694 (bản vẽ lv_cd.js 85: ngăn Giọng nói sau Mức dùng, trước Linh vật) – vị trí Linh vật giữ (kiemthu/AGENTS.md)
        self.assertIn("['mucdung', 'chart-no-axes-column', 'Mức dùng'],   // QĐ573 L05, QĐ653\n  ['giongnoi', 'mic-vocal', 'Giọng nói'],", self.app)
        self.assertIn("CHU_G1 dòng 6\n  ['linhvat', 'smile', 'Linh vật'], ['taikhoan',", self.app)
        self.assertIn("ICON.smile = ICON.smile || svgLucide('smile', ['<circle cx=\"12\" cy=\"12\" r=\"10\" />', 'M8 14s1.5 2 4 2 4-2 4-2', "
                      "'<line x1=\"9\" x2=\"9.01\" y1=\"9\" y2=\"9\" />', '<line x1=\"15\" x2=\"15.01\" y1=\"9\" y2=\"9\" />']);", self.app)
        self.assertRegex(self.app, r"\n    else if \(S\.tab === 'linhvat'\) \{[^\n]*veLinhVat\(\);")   # T10-09a: vào ngăn kèm tải menu đã lưu
        self.assertIn('<div data-s="tab:linhvat" class="cot-doc" id="ngan-linhvat"></div>', self.ix)
        self.assertIn("  else if (S.trang === '09' && S.tab === 'linhvat' && 'lvgat' in d) { lvnGat(lvnTat()); veLinhVat(); }\n", self.app)
        v = khoi(self.app, "function veLinhVat() {", "\n}\n")
        self.assertIn("icCg('power') + '<span class=\"cg-tt\">' + CHU_LVN.ten + '<span class=\"cg-pt\">' + cum(CHU_LVN.phu)", v)
        self.assertIn("data-lvgat role=\"switch\" aria-checked=\"' + bat + '\" aria-label=\"' + CHU_LVN.ten + '\"", v)


DOM = r"""
const HANG = [], A = {api: 0};
const setTimeout = f => { HANG.push(f); };
const api = () => { A.api++; }, fetch = () => { A.api++; };
let innerWidth = 1440, innerHeight = 900, TINH = false;
const lvTinh = () => TINH;
const KHO = {};
const localStorage = {getItem: k => (k in KHO ? KHO[k] : null), setItem: (k, v) => { KHO[k] = String(v); }, removeItem: k => { delete KHO[k]; }};
const S = {g: '01'};
function El(tag) {
  const e = {tag, id: '', className: '', type: '', dataset: {}, attrs: {}, con: [], cha: null, nghe: {},
    style: {p: {}, setProperty(k, v) { this.p[k] = v; }},
    classList: {toggle(c, on) { const s = new Set(e.className.split(' ').filter(Boolean)); if (on === undefined ? !s.has(c) : on) s.add(c); else s.delete(c); e.className = [...s].join(' '); },
      contains: c => e.className.split(' ').includes(c)},
    setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return this.attrs[k]; },
    appendChild(c) { c.cha = this; this.con.push(c); return c; },
    remove() { if (this.cha) { this.cha.con = this.cha.con.filter(x => x !== this); this.cha = null; } },
    addEventListener(t, f) { (this.nghe[t] = this.nghe[t] || []).push(f); },
    phat(t, ev) { const o = Object.assign({mac: 0, preventDefault() {}, stopPropagation() { o.dung = 1; }}, ev || {}); (this.nghe[t] || []).forEach(f => f(o)); return o; },
    setPointerCapture() {}, querySelector(q) { return tim(this, x => q === '.' + x.className.split(' ')[0]); },
    querySelectorAll(q) { const r = []; (function di(g) { for (const c of g.con) { if (q === '.' + c.className.split(' ')[0]) r.push(c); di(c); } })(this); return r; }};
  return e;
}
function tim(g, f) { for (const c of g.con) { if (f(c)) return c; const r = tim(c, f); if (r) return r; } return null; }
const body = El('body');
const MAU = El('div'); MAU.className = 'lv-o lv-xanh dt-chao';
MAU.cloneNode = () => { const v = El('div'); v.className = MAU.className;
  for (const c of ['lv-dat', 'be', 'lv-nguoi']) { const x = El('div'); x.className = c; v.appendChild(x); }
  const n = v.con[2]; for (const c of ['huy c-xong', 'huy c-loi']) { const x = El('i'); x.className = c; n.appendChild(x); } return v; };
const document = {body, createElement: t => El(t), getElementById: id => tim(body, x => x.id === id),
  querySelector: q => (q === '#s01 .sk-dt .lv-o' ? MAU : null)};
let NGHE_CUA_SO = [];
const addEventListener = (t, f) => { if (t === 'resize') NGHE_CUA_SO.push(f); };
"""

CA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const n = () => body.con.filter(x => x.id === 'lvn').length;
const nut = () => g().con[0];
lvnVe(); a.man01 = n();
S.g = '02'; lvnVe(); lvnVe(); a.mot = n();
a.mac = [g().className, g().style.top, g().style.p['--co'], g().style.p['--k'], g().style.p['--dy'] || null, g().dataset.ra];
a.nut = [nut().tag, nut().type, nut().className, nut().getAttribute('aria-label'), nut().getAttribute('aria-haspopup') || null];
const sk = nut().con[0]; a.than = [sk.className, sk.getAttribute('aria-hidden'), sk.con[0].className, sk.con[0].con.map(x => x.className), sk.con[0].con[0].con.length];
// bấm: bước ra ↔ nép; Esc trên nút: nép (chặn lan tới bộ Esc chung); Esc khi đang nép: không làm gì
nut().phat('click'); a.bam = [g().dataset.ra]; nut().phat('click'); a.bam.push(g().dataset.ra);
nut().phat('click'); const e1 = nut().phat('keydown', {key: 'Escape'}); a.esc = [g().dataset.ra, e1.dung || 0];
const e2 = nut().phat('keydown', {key: 'Escape'}); a.esc.push(g().dataset.ra, e2.dung || 0);
// kéo: thả ở 0,25H (kéo ngang 150 px sang trái vẫn hút mép, nép); click sau kéo bị bỏ; sau đó bấm lại được
nut().phat('click');
nut().phat('pointerdown', {button: 0, pointerId: 1, clientX: 1430, clientY: 450});
nut().phat('pointermove', {pointerId: 1, clientX: 1280, clientY: 225}); a.keo = [g().dataset.keo, g().style.top];
nut().phat('pointerup', {pointerId: 1, clientX: 1280, clientY: 225});
a.tha = ['keo' in g().dataset, g().dataset.ra, g().style.top, KHO.igm360_lv_y];
nut().phat('click'); a.sau_keo = g().dataset.ra; HANG.splice(0).forEach(f => f()); nut().phat('click'); a.sau_keo2 = g().dataset.ra; nut().phat('click');
// rung tay < 05 px: vẫn là bấm
nut().phat('pointerdown', {button: 0, pointerId: 2, clientX: 1430, clientY: 225}); nut().phat('pointermove', {pointerId: 2, clientX: 1428, clientY: 227});
nut().phat('pointerup', {pointerId: 2, clientX: 1428, clientY: 227}); nut().phat('click'); a.rung = [g().dataset.ra, KHO.igm360_lv_y]; nut().phat('click');
// nút chuột phải: không kéo
nut().phat('pointerdown', {button: 2, pointerId: 3, clientX: 1430, clientY: 225}); nut().phat('pointermove', {pointerId: 3, clientX: 1430, clientY: 600}); a.phai = g().style.top;
// kẹp trên: kéo tới 0,005H → 0,06
nut().phat('pointerdown', {button: 0, pointerId: 4, clientX: 1430, clientY: 225}); nut().phat('pointermove', {pointerId: 4, clientX: 1430, clientY: 4.5});
nut().phat('pointerup', {pointerId: 4, clientX: 1430, clientY: 4.5}); a.kep = [g().style.top, KHO.igm360_lv_y]; HANG.splice(0).forEach(f => f());
// hủy giữa chừng: về chỗ đã nhớ, không ghi
nut().phat('pointerdown', {button: 0, pointerId: 5, clientX: 1430, clientY: 54}); nut().phat('pointermove', {pointerId: 5, clientX: 1430, clientY: 700});
nut().phat('pointercancel', {pointerId: 5}); a.huy = [g().style.top, KHO.igm360_lv_y, 'keo' in g().dataset, g().dataset.ra];
// tải lại nhớ chỗ
g().remove(); KHO.igm360_lv_y = '0.25'; lvnVe(); a.tai = g().style.top;
// giá trị hỏng / ngoài 0–1 → mặc định; 0,03 / 0,99 → kẹp
a.hong = {}; for (const v of ['xyz', '{', '-5', 'NaN', '', '1.5', 'null', ' ', 'Infinity', '0.03', '0.99', '0', '1', '0.5']) { KHO.igm360_lv_y = v; lvnVe(); a.hong[v] = g().style.top; }
delete KHO.igm360_lv_y; lvnVe(); a.vang = g().style.top;
// điện thoại < 700: 52 px, 0,45; đổi khổ qua lại
innerWidth = 390; NGHE_CUA_SO.forEach(f => f()); a.dt = [g().style.p['--co'], g().style.top, g().classList.contains('dt'), g().style.p['--k']];
innerWidth = 699; lvnVe(); a.b699 = g().style.p['--co']; innerWidth = 700; lvnVe(); a.b700 = [g().style.p['--co'], g().classList.contains('dt')];
// tắt / bật: khóa riêng, bật lại đúng chỗ nhớ
KHO.igm360_lv_y = '0.3'; KHO.igm360_lv_tat = '1'; lvnVe(); a.tat = n();
KHO.igm360_lv_tat = '0'; lvnVe(); a.khac1 = n(); delete KHO.igm360_lv_tat;
lvnGat(false); a.gat_tat = [n(), KHO.igm360_lv_tat, lvnTat()]; lvnGat(true); a.gat_bat = [n(), 'igm360_lv_tat' in KHO, g().style.top, lvnTat()];
// máy yếu / giảm chuyển động
TINH = true; lvnVe(); a.tinh = g().classList.contains('tinh'); TINH = false; lvnVe(); a.tinh2 = g().classList.contains('tinh');
// về màn 01 (hết phiên): gỡ hẳn
S.g = '01'; lvnVe(); a.ve01 = n();
// trình duyệt chặn lưu: không lỗi, dùng mặc định
S.g = '02'; localStorage.getItem = () => { throw new Error('chan'); }; localStorage.setItem = () => { throw new Error('chan'); }; lvnVe(); a.chan = [n(), g().style.top];
// điện thoại có 02 thanh cố định (CPO T1001-KEP-DT): tâm trong [đáy trên + 26 + 8, đỉnh dưới − 26 − 8]; 360 / 390 / 414
localStorage.getItem = k => (k in KHO ? KHO[k] : null); localStorage.setItem = (k, v) => { KHO[k] = String(v); };
const THANH = {};
document.querySelector = q => (q === '#s01 .sk-dt .lv-o' ? MAU : THANH[q] || null);
a.thanh = {};
for (const [w, h] of [[360, 780], [390, 844], [414, 896]]) {
  innerWidth = w; innerHeight = h;
  THANH['header.thanh-tren'] = {getBoundingClientRect: () => ({top: 0, bottom: 56, height: 56})};
  THANH['nav.tab-duoi'] = {getBoundingClientRect: () => ({top: h - 60, bottom: h, height: 60})};
  const r = [];
  for (const v of ['0', '0.03', '0.45', '0.99', '1']) { KHO.igm360_lv_y = v; lvnVe(); r.push(g().style.top); }
  nut().phat('pointerdown', {button: 0, pointerId: 9, clientX: w - 10, clientY: h / 2}); nut().phat('pointermove', {pointerId: 9, clientX: w - 10, clientY: 2});
  r.push(g().style.top); nut().phat('pointerup', {pointerId: 9, clientX: w - 10, clientY: 2}); r.push(KHO.igm360_lv_y); HANG.splice(0).forEach(f => f());
  nut().phat('pointerdown', {button: 0, pointerId: 9, clientX: w - 10, clientY: h / 2}); nut().phat('pointermove', {pointerId: 9, clientX: w - 10, clientY: h - 2});
  nut().phat('pointerup', {pointerId: 9, clientX: w - 10, clientY: h - 2}); r.push(g().style.top); HANG.splice(0).forEach(f => f());
  a.thanh[w] = r;
}
// máy tính: thanh ẩn (cao 0) → 0,06–0,94
innerWidth = 1440; innerHeight = 900; THANH['header.thanh-tren'] = {getBoundingClientRect: () => ({top: 0, bottom: 0, height: 0})};
KHO.igm360_lv_y = '0'; lvnVe(); a.thanh_mt = g().style.top;
// màn quá thấp (02 thanh sát nhau): đứng giữa
innerWidth = 390; innerHeight = 150; THANH['header.thanh-tren'] = {getBoundingClientRect: () => ({top: 0, bottom: 56, height: 56})};
THANH['nav.tab-duoi'] = {getBoundingClientRect: () => ({top: 90, bottom: 150, height: 60})}; KHO.igm360_lv_y = '0'; lvnVe(); a.thap = g().style.top;
a.api = A.api; a.khoa = Object.keys(KHO).sort();
console.log(JSON.stringify(a));
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_hanh_vi(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(DOM + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        self.assertEqual(kq["man01"], 0)   # L1: màn đăng nhập 0 linh vật nổi
        self.assertEqual(kq["mot"], 1)   # K1: đúng 01
        self.assertEqual(kq["mac"], ["lvn", "50.00%", "72px", "0.3495", None, "0"])   # K2 máy tính 72 px ở 0,5; khung DM k = 72 / 206; dy = 22px × k trong CSS (0 biến --dy – test_hemau)
        # K10; T10-08 (bản vẽ DM QĐ692 lv_noi.js 124; Tasklist T10-08): nút mở menu nhanh → aria-haspopup="menu" (trước T10-08: chưa có menu → None)
        self.assertEqual(kq["nut"], ["button", "button", "lvn-than", "Mở menu linh vật", "menu"])
        # bỏ bệ, 02 dấu xong / lỗi; Nghỉ. T10-03 (CPO GIAO-T1003, QĐ442 d, CDO 128 V6): giữ bóng đất .lv-dat
        self.assertEqual(kq["than"], ["sk", "true", "lv-o lv-xanh dt-cho", ["lv-dat", "lv-nguoi"], 0])
        self.assertEqual(kq["bam"], ["1", "0"])   # K3
        self.assertEqual(kq["esc"], ["0", 1, "0", 0])
        self.assertEqual(kq["keo"], ["1", "25.00%"])
        self.assertEqual(kq["tha"], [False, "0", "25.00%", "0.25"])   # K4
        self.assertEqual(kq["sau_keo"], "0")
        self.assertEqual(kq["sau_keo2"], "1")
        self.assertEqual(kq["rung"], ["1", "0.25"])
        self.assertEqual(kq["phai"], "25.00%")
        self.assertEqual(kq["kep"], ["6.00%", "0.06"])   # K5
        self.assertEqual(kq["huy"], ["6.00%", "0.06", False, "0"])
        self.assertEqual(kq["tai"], "25.00%")   # K6
        mac = {v: "50.00%" for v in ("xyz", "{", "-5", "NaN", "", "1.5", "null", " ", "Infinity")}
        mac.update({"0.03": "6.00%", "0.99": "94.00%", "0": "6.00%", "1": "94.00%", "0.5": "50.00%"})
        self.assertEqual(kq["hong"], mac)
        self.assertEqual(kq["vang"], "50.00%")
        self.assertEqual(kq["dt"], ["52px", "45.00%", True, "0.2524"])   # điện thoại 52 px ở 0,45
        self.assertEqual(kq["b699"], "52px")
        self.assertEqual(kq["b700"], ["72px", False])
        self.assertEqual(kq["tat"], 0)   # K7
        self.assertEqual(kq["khac1"], 1)
        self.assertEqual(kq["gat_tat"], [0, "1", True])
        self.assertEqual(kq["gat_bat"], [1, False, "30.00%", False])
        self.assertTrue(kq["tinh"])   # K11
        self.assertFalse(kq["tinh2"])
        self.assertEqual(kq["ve01"], 0)
        self.assertEqual(kq["chan"], [1, "50.00%"])
        self.assertEqual(kq["api"], 0)   # K12
        self.assertEqual(kq["khoa"], ["igm360_lv_ben", "igm360_lv_y"])   # 0.11.2 T11-04 (QĐ795): + khóa mép igm360_lv_ben (ghi khi thả)
        # CPO T1001-KEP-DT: điện thoại kẹp theo thanh trên 0–56, thanh dưới H−60–H, cỡ 52 → tâm ∈ [(56 + 26 + 8) / H, (H − 60 − 26 − 8) / H]
        # = linh vật cách 02 thanh ≥ 08 px (0 px² đè); thứ tự: khóa 0 / 0,03 / 0,45 / 0,99 / 1, kéo lên sát đỉnh, khóa ghi, kéo xuống sát đáy
        self.assertEqual(kq["thanh"], {"360": ["11.54%", "11.54%", "45.00%", "87.95%", "87.95%", "11.54%", "0.1154", "87.95%"],
                                       "390": ["10.66%", "10.66%", "45.00%", "88.86%", "88.86%", "10.66%", "0.1066", "88.86%"],
                                       "414": ["10.04%", "10.04%", "45.00%", "89.51%", "89.51%", "10.04%", "0.1004", "89.51%"]})
        self.assertEqual(kq["thanh_mt"], "6.00%")      # máy tính: thanh ẩn → giữ 0,06–0,94
        self.assertEqual(kq["thap"], "48.67%")         # màn quá thấp: giữa (0,6 + 0,3733) / 2


if __name__ == "__main__":
    unittest.main()
