"""Khung dùng chung bài kiểm giao diện 0.11.0 P19 (PD84, PD85, PD117, PD118; QĐ707, QĐ709, QĐ710, QĐ714, QĐ715, QĐ716).

Chạy mã thật của app.js bằng node, không máy chủ, không trình duyệt: phần định dạng đầu app.js (esc, xh, cum, gio…) + svgLucide,
icoMau, denLuc + khối `// <COTHT>` (hàm kéo dùng chung `ganVach`, cột hội thoại) + khối `// <XD>` (tin xin duyệt, chip tệp AI tạo)
+ khối `// <XT>` (khung xem cách ly, đường ngăn, tự đóng, tự thu cột) + hàm `tinHtml`. `document` là cây giả tối giản (El): đủ cho
createElement, classList, thuộc tính, style, bộ nghe sự kiện; bộ nghe của `document` gom vào `NGHE` để bài phát sự kiện con trỏ giả.
Dữ liệu tin: SỐ MẪU theo khuôn phiếu dựng PD80 (phu_json `xin_duyet`), PD81 (`ket_duyet`), PD83 (tệp của tin AI) – không phải dữ liệu thật.
"""
import json
import subprocess
import tempfile
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, dau_app, doc  # noqa: F401 (CO_NODE dùng ở bài)


def khoi(js: str, ten: str) -> str:
    i = js.index("// <" + ten + ">")
    return js[i:js.index("// </" + ten + ">", i) + len("// </" + ten + ">")]


def ham_tin(js: str) -> str:
    i = js.index("function tinHtml(")
    return js[i:js.index("\nfunction veTin(", i)]


def dong_dau(js: str, dau: str, so: int = 1) -> str:
    d = js.split("\n")
    i = next(k for k, x in enumerate(d) if x.startswith(dau))
    return "\n".join(d[i:i + so]) + "\n"


# Cây giả tối giản: chọn theo bộ chọn đơn cuối cùng (".lop", "#ma", "the"); innerHTML là chuỗi (con tạo bằng createElement nối sau)
CAY_GIA = r"""
class El { constructor(tag) { this.tagName = String(tag).toUpperCase(); this.con = []; this.tt = {}; this.lop = new Set(); this.cha = null; this._h = '';
    this.nghe = {}; this.clientWidth = 0; this.id = ''; const st = {}; this.style = {_: st, setProperty: (k, v) => { st[k] = v; }, removeProperty: k => { delete st[k]; }};
    this.disabled = false; this.dataset = {}; }
  get classList() { const s = this.lop; return {add: (...c) => c.forEach(x => s.add(x)), remove: (...c) => c.forEach(x => s.delete(x)),
    toggle: (c, b) => { b = b === undefined ? !s.has(c) : !!b; if (b) s.add(c); else s.delete(c); return b; }, contains: c => s.has(c)}; }
  set className(v) { this.lop = new Set(String(v).split(/\s+/).filter(Boolean)); } get className() { return [...this.lop].join(' '); }
  setAttribute(k, v) { this.tt[k] = String(v); } getAttribute(k) { return k in this.tt ? this.tt[k] : null; } removeAttribute(k) { delete this.tt[k]; }
  get children() { return this.con; }
  appendChild(c) { if (c.cha) c.remove(); c.cha = this; this.con.push(c); return c; }
  remove() { if (this.cha) { this.cha.con = this.cha.con.filter(x => x !== this); this.cha = null; } this.da_go = true; }
  set innerHTML(h) { this._h = String(h); this.con.forEach(c => { c.cha = null; c.da_go = true; }); this.con = []; }
  get innerHTML() { return this._h + this.con.map(c => c.outerHTML).join(''); }
  get outerHTML() { const t = this.tagName.toLowerCase(); return '<' + t + (this.lop.size ? ' class="' + this.className + '"' : '')
    + Object.entries(this.tt).map(([k, v]) => ' ' + k + '="' + v + '"').join('') + '>' + this.innerHTML + '</' + t + '>'; }
  addEventListener(t, f) { (this.nghe[t] = this.nghe[t] || []).push(f); }
  phat(t, e) { (this.nghe[t] || []).forEach(f => f(e || {})); }
  khop(q) { const s = q.trim().split(/\s+/).pop(); return s[0] === '.' ? s.slice(1).split('.').every(c => this.lop.has(c)) : s[0] === '#' ? this.id === s.slice(1) : this.tagName === s.toUpperCase(); }
  querySelector(q) { for (const c of this.con) { if (c.khop(q)) return c; const r = c.querySelector(q); if (r) return r; } return null; }
  closest(q) { for (let x = this; x; x = x.cha) if (x.khop && x.khop(q)) return x; return null; }
  setPointerCapture() { this.bat = true; } focus() {} insertAdjacentHTML(n, h) { this._h += h; }
  getBoundingClientRect() { return {width: this.rong || 0, left: 0, top: 0, right: this.rong || 0, bottom: 0, height: 0}; }
}
const NGHE = {};
const document = {addEventListener(t, f) { (NGHE[t] = NGHE[t] || []).push(f); }, createElement: t => new El(t), body: new El('body'),
  querySelectorAll() { return []; }};
const window = {addEventListener(t, f) { (NGHE['w_' + t] = NGHE['w_' + t] || []).push(f); }};
const phat = (t, e) => (NGHE[t] || []).forEach(f => f(e));
const KHO = {}; let CHAN = false;
const localStorage = {getItem: k => { if (CHAN) throw new Error('chặn'); return k in KHO ? KHO[k] : null; },
  setItem: (k, v) => { if (CHAN) throw new Error('chặn'); KHO[k] = String(v); }, removeItem: k => { delete KHO[k]; }};
let CAM = false; const matchMedia = q => ({matches: CAM && /coarse/.test(q)});
// #p08 > .tc > (.tc-trai, .tc-vach, .tc-giua > #ds-tin)
const p08 = new El('div'); p08.id = 'p08'; const tc = p08.appendChild(new El('div')); tc.className = 'tc';
const trai = tc.appendChild(new El('div')); trai.className = 'tc-trai'; trai.rong = 260;
const vachCot = tc.appendChild(new El('div')); vachCot.className = 'tc-vach';
const giua = tc.appendChild(new El('div')); giua.className = 'tc-giua'; const dsTin = giua.appendChild(new El('div')); dsTin.id = 'ds-tin';
const $ = q => q === '#p08' ? p08 : q === '#p08 .tc-trai' ? trai : q === '#ds-tin' ? dsTin : p08.querySelector(q);
const S = {xem: 'dt', trang: '08', tc: 'co'}, D = {tin: [], htId: 'ht1'}, BAO = [];
const bao = (t, l) => BAO.push([t, l]); const ve = () => {}; const ghimKhoa = () => null;
const tieuTraLoi = () => '', nhanTraLoi = () => '', chuGhimHong = () => '';
// khối tin: 1440 thanh trái mở → khối = khổ − 322 khi cột về dải 56 (C14); cột mở 260 → khối nhỏ hơn 204
let KHOI_THU = 1118;
Object.defineProperty(giua, 'clientWidth', {get: () => p08.lop.has('thu-cot') ? KHOI_THU : KHOI_THU - 204});
Object.defineProperty(tc, 'clientWidth', {get: () => KHOI_THU + 64});
"""

# Tin mẫu (SỐ MẪU) – khuôn phu_json PD80 / PD81; tệp của tin AI khuôn PD83 ({ten, co} – tên tương đối trong thư mục lượt)
TIN = {
    "cho": [
        {"id": "t1", "vai": "nguoi", "noidung": "Lập bảng doanh thu tháng 11 theo từng shop, xuất ra tệp để mình mở bằng Excel.", "luc": "2026-11-29T14:00:00+07:00"},
        {"id": "t2", "vai": "ai", "noidung": "Tôi sẽ tạo tệp CSV.", "trangthai": "dung", "luc": "2026-11-29T14:01:00+07:00"},
        {"id": "t3", "vai": "hethong", "noidung": "", "trangthai": "dung", "luc": "2026-11-29T14:01:00+07:00",
         "phu": {"loai": "xin_duyet", "dau": "d1", "ten_congcu": "Write", "tomtat": "Baocao_Doanhthu_T11.csv", "luot_goc": "g1",
                 "canh_bao_tep": None, "canh_bao_nguon": True}},
    ],
}


def ket(kq, luc="2026-11-29T14:05:00+07:00"):
    return {"id": "t4", "vai": "hethong", "noidung": "", "trangthai": "dung", "luc": luc, "phu": {"loai": "ket_duyet", "dau": "d1", "kq": kq}}


def chay(ma_sau: str, js=None):
    """Chạy đoạn nạp + `ma_sau` (phải console.log 01 chuỗi JSON) → giá trị đã đọc."""
    js = js if js is not None else doc("app.js")
    ma = (CAY_GIA + doc("icon.js") + "\n" + dau_app(js) + dong_dau(js, "const svgLucide = ", 3)
          + dong_dau(js, "ICON['triangle-alert'] = ") + dong_dau(js, "const denLuc = ") + khoi(js, "COTHT") + "\n" + khoi(js, "XD") + "\n" + khoi(js, "XT") + "\n" + ham_tin(js)
          + "\nconst TIN = " + json.dumps(TIN, ensure_ascii=False) + ";\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2500:])
    return json.loads(r.stdout)
