"""Bài kiểm 0.11.0 cụm ⑩ T10-06 – giao diện ảnh riêng thay linh vật + vành theo lượt.

Căn cứ:
- QĐ429: cho tải ảnh riêng PNG, JPEG, WEBP, GIF ≤ 2 MB, không SVG; luôn có đường về linh vật gốc.
- QĐ445: vành #1456F0 / Tối #6F95ED, phóng 1,14, CHỈ khi AI làm việc (đang nghĩ gạch 100 80 quay 1,2 s; đang trả lời 56 34 quay 2 s;
  lỗi vòng hở 286 74 đứng yên + dấu "!"); nghỉ không vành; giảm chuyển động không quay. QĐ431 cỡ áp cả ảnh riêng.
- Chữ QĐ569 (7) CHU_G3['7']; QĐ692 L02 "Hình", L11 "Không tải được ảnh này."; bản vẽ DM lv_cd.js 45–47, lv_tn.js ar / ar_css.
- Tasklist_0110 T10-06; CDA phiếu 23 mục 90.2 A1–A11; CDO 130.Sansang_T1006 H1–H13 (số đo phần tử thật trên Edge – bài này giữ
  hợp đồng mã); máy chủ T10-05 (POST byte thô → {anh, url}; 400 {loi, ma}; GET → {anh}; POST /goc → {anh: null}).
- Phần thu nhỏ lấy từ mã nguồn bên thứ ba (agent-avatar.js thuNho / uploadImage, commit 40774792; MIT).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

GOC = kn_node.GOC
L11 = "Không tải được ảnh này."
QC = "Chỉ nhận ảnh PNG, JPEG, WEBP, GIF, tối đa 2 MB."


def ham(js, dau):
    i = js.index(dau)
    return js[i:js.index("\n}\n", i) + 3]


def chay(ma):
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.noi = cls.app[cls.app.index("// <LVNOI> "):cls.app.index("// </LVNOI>")]
        cls.anh = cls.app[cls.app.index("// <LVANH> "):cls.app.index("// </LVANH>")]
        cls.css = cls.ix[cls.ix.index("/* <LVNOI> "):cls.ix.index("/* </LVNOI> */")]

    def test_chu_dong_hinh(self):   # QĐ692 L02, L11; QĐ569 (7); thứ tự Linh vật · Hình · Kích cỡ (lv_cd.js 44–48)
        self.assertIn("const CHU_LVANH = {ten: 'Hình', loi: '" + L11 + "',", self.anh)
        v = ham(self.app, "function veLinhVat() {")
        # CPO HC-C10-12 A (QĐ723; mẫu QĐ651 / QĐ652; máy chủ 403 chi_chu): không phải Chủ → chỉ xem + 01 dòng khóa, chữ TẠM (QĐ648)
        self.assertIn("  khoa: 'Chỉ tài khoản Chủ đổi hình linh vật'};   // TẠM (QĐ648)", self.anh)
        self.assertIn("    + (laChuTk() ? '<button type=\"button\" class=\"btn btn-phu\" data-lvanh-tai'", v)
        self.assertIn("      : '<span class=\"tm-k2\">' + icoMau(ICON.lock, 'var(--phu)', 14) + '<span>' + esc(CHU_LVANH.khoa) + '</span></span>') + '</span>'", v)
        self.assertLess(v.index("data-lvanh-tep"), v.index("CHU_LVANH.khoa"))   # ô chọn tệp chỉ ở nhánh Chủ
        self.assertIn("'7': [\"Tải ảnh lên\", \"Về linh vật gốc\", \"" + QC + "\"],", self.app)
        v = ham(self.app, "function veLinhVat() {")
        self.assertLess(v.index("icCg('power')"), v.index("icCg('image-up')"))
        self.assertLess(v.index("icCg('image-up')"), v.index("icCg('scaling')"))
        self.assertIn("CHU_LVANH.ten + '<span class=\"cg-pt\">' + cum(CHU_G3['7'][2])", v)
        self.assertIn("data-lvanh-tai' + (LVA.dang ? ' disabled' : '') + '>' + icoMau(ICON['image-up'], 'var(--chu)', 16) + esc(CHU_G3['7'][0])", v)
        self.assertIn("(LV_ANH.ten ? '<button type=\"button\" class=\"btn btn-phu\" data-lvanh-goc>' + icoMau(ICON['rotate-ccw'], 'var(--chu)', 16) + esc(CHU_G3['7'][1])", v)
        self.assertIn("(LVA.loi ? '<div class=\"lv-bao\" role=\"alert\">' + icoMau(ICON['circle-alert'], 'var(--canh)', 16) + '<span>' + esc(CHU_LVANH.loi) + ' ' + esc(CHU_G3['7'][2])", v)
        self.assertIn('<input type="file" accept="image/png,image/jpeg,image/webp,image/gif" data-lvanh-tep hidden', v)
        # A10: 0 chữ mới ngoài QĐ569 / QĐ692 trong khối tải ảnh
        ma = re.sub(r"//[^\n]*", "", self.anh)   # bỏ chú thích
        chu = set(re.findall(r"'([^'\n]*[À-ỹ][^'\n]*)'", ma))
        self.assertEqual(chu, {"Hình", L11, "Chỉ tài khoản Chủ đổi hình linh vật"})

    def test_csp_va_khong_blob(self):   # A2: xem trước không dùng blob:, CSP giữ nguyên
        for k in (self.noi, self.anh, ham(self.app, "function veLinhVat() {")):
            self.assertNotIn("createObjectURL", k)
        self.assertIn("createImageBitmap(f)", self.anh)
        ksd = (GOC / "maychu" / "khoidong.py").read_text(encoding="utf-8")
        self.assertIn("\"img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'\")", ksd)

    def test_khong_goi_trong_lvnoi_va_01_get(self):   # A6, A7
        for cam in ("api(", "fetch(", "localStorage"):
            self.assertNotIn(cam, self.noi.split("// 0.11.0 T10-06")[1].split("function lvnDung()")[0], cam)
        self.assertEqual(self.app.count("api('/linhvat/anh_rieng')"), 1)
        self.assertIn("  ve(); demSo(); lvAnhNap();", ham(self.app, "async function vaoPhanMem() {"))
        self.assertEqual(re.findall(r"igm360_\w+", self.anh), [])
        self.assertNotIn("lvAnhNap", ham(self.app, "function lvnVe() {"))

    def test_css_vanh_theo_ban_ve(self):   # QĐ445, ar_css; màu khai :root; 0 HEX, 0 !important, 0 z-index mới trong khối
        for x in ('.ar.cach-a[data-tt="chay"] .ar-vanh circle{stroke-width:max(2px,calc(var(--co)*8/156));stroke-dasharray:100 80;animation:ar-quay 1.2s linear infinite}',
                  '.ar.cach-a[data-tt="danglam"] .ar-vanh circle{stroke-width:max(2px,calc(var(--co)*8/156));stroke-dasharray:56 34;animation:ar-quay 2s linear infinite}',
                  '.ar.cach-a[data-tt="loi"] .ar-vanh circle{stroke-dasharray:286 74}',
                  '.ar .ar-vanh circle{fill:none;stroke:var(--lv-vanh);stroke-width:max(1.5px,calc(var(--co)*5/156));',
                  '.ar .ar-vanh{position:absolute;left:-7%;top:-7%;width:114%;height:114%;',
                  '.lv-toi .ar .ar-vanh circle{stroke:var(--lv-vanh-toi)}',
                  '.ar.cach-a[data-tt="loi"] .ar-huy{display:block}',
                  '.lvn.tinh .ar.cach-a[data-tt] .ar-vanh circle{animation:none}',
                  '@media (prefers-reduced-motion:reduce){.ar.cach-a[data-tt] .ar-vanh circle{animation:none}}',
                  '.lv-toi .ar .ar-dat{display:none}',
                  '.ar img{display:block;width:100%;height:100%;border-radius:50%;object-fit:cover}'):
            self.assertIn(x, self.css)
        hien = re.findall(r'\.ar\.cach-a\[data-tt="(\w+)"\] \.ar-vanh(?:,|\{display:block)', self.css)
        self.assertEqual(sorted(set(hien)), ["chay", "danglam", "loi"])   # nghỉ, xong: không vành
        self.assertIn(":root{--lv-trang:#FFFFFF;--lv-vanh:#1456F0;--lv-vanh-toi:#6F95ED;--lv-cham:#1F2329;", self.ix)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", self.css.replace(".lvn#lvn", "")))
        self.assertNotIn("!important", self.css)
        self.assertEqual(re.findall(r"z-index:(\d+)", self.css), ["15"])


DOM = r"""
const S = {trang: '03', tab: ''}; let VE = 0; const veLinhVat = () => { VE++; };
const MAU = {cloneNode: () => ({className: '', querySelector: () => null, querySelectorAll: () => []})};
function El(tag) { const e = {tag, className: '', dataset: {}, attrs: {}, con: [], nghe: {}, style: {p: {}, setProperty(k, v) { this.p[k] = v; }},
  setAttribute(k, v) { this.attrs[k] = String(v); }, addEventListener(t, f) { (this.nghe[t] = this.nghe[t] || []).push(f); },
  appendChild(c) { this.con.push(c); return c; }, replaceChildren() { this.con = []; },
  set innerHTML(v) { this.h = v; this.img = El('img'); }, get innerHTML() { return this.h; },
  querySelector(q) { return q === 'img' ? this.img : q === '.ar' ? this.con.find(x => x.className === 'ar cach-a') || null : null; }}; return e; }
const SK = El('span');
const document = {createElement: El, querySelector: q => q === '#s01 .sk-dt .lv-o' ? MAU : q === '#lvn .sk' ? SK : null,
  getElementById: id => id === 'lvn' ? {querySelector: q => q === '.ar' ? SK.querySelector('.ar') : null} : null};
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        noi = cls.app[cls.app.index("// <LVNOI> "):cls.app.index("// </LVNOI>")]
        i = noi.index("// 0.11.0 T10-06")
        cls.t6 = noi[i:noi.index("function lvnDung()", i)]
        cls.luot = noi[noi.index("const LV_LUOT = "):noi.index("// Tối (CPO")]

    def test_ten_anh_kiem_mau_va_anh_hong_ve_goc(self):   # A4, A5
        r = chay(DOM + self.luot + self.t6 + r"""
const k = {};
k.xau = [lvnAr('x"onerror=alert(1).png', 'cho'), lvnAr('../a.png', 'cho'), lvnAr('0123456789abcdef0123.svg', 'cho'), lvnAr(null, 'cho')].map(x => x === null);
lvAnhDoi('x" onerror="a.png'); k.ten_xau = LV_ANH.ten;
const T = '0123456789abcdef0123.webp'; lvAnhDoi(T); k.ten = LV_ANH.ten;
const ar = SK.con[0]; k.lop = ar.className; k.tt = ar.dataset.tt; k.src = ar.img.attrs.src; k.ten_trong_html = ar.innerHTML.includes(T);
lvTheoLuot('chay'); k.chay = ar.dataset.tt; lvTheoLuot('danglam'); k.dl = ar.dataset.tt; lvTheoLuot('loi'); k.loi = ar.dataset.tt;
S.trang = '09'; S.tab = 'linhvat'; ar.img.nghe.error[0](); k.sau_hong = LV_ANH.ten; k.goc = SK.con.length === 1 && SK.con[0].className.startsWith('lv-o'); k.ve = VE;
console.log(JSON.stringify(k));
""")
        self.assertEqual(r["xau"], [True, True, True, True])
        self.assertIsNone(r["ten_xau"])
        self.assertEqual((r["ten"], r["lop"], r["tt"], r["src"], r["ten_trong_html"]),
                         ("0123456789abcdef0123.webp", "ar cach-a", "cho", "/api/linhvat/anh_rieng/0123456789abcdef0123.webp", False))
        self.assertEqual((r["chay"], r["dl"], r["loi"]), ("chay", "danglam", "loi"))
        self.assertEqual((r["sau_hong"], r["goc"], r["ve"]), (None, True, 1))

    def test_thu_nho_webp_256_va_chan_svg(self):   # A1, QĐ429: SVG / loại khác chặn trước khi giải mã; ảnh → canvas vuông ≤ 256 WEBP
        anh = self.app[self.app.index("// <LVANH> "):self.app.index("// </LVANH>")]
        tn = ham(anh, "async function lvThuNho(f) {")
        r = chay(r"""
const LVA = {nhan: ['image/png', 'image/jpeg', 'image/webp', 'image/gif']}; let GM = 0, VE = [];
const createImageBitmap = async f => { GM++; if (f.hong) throw new Error('decode'); return {width: f.w, height: f.h, close() {}}; };
const document = {createElement: () => ({getContext: () => ({drawImage: (...a) => VE.push(a)}), toBlob(cb, t, q) { cb({type: t, q, n: this.width}); }})};
""" + tn + r"""
(async () => { const k = {};
  for (const f of [{type: 'image/svg+xml', name: 'a.svg'}, {type: '', name: 'b.SVG'}, {type: 'text/plain', name: 'c.png'}]) {
    try { await lvThuNho(f); k.lot = 1; } catch (e) { (k.chan = k.chan || []).push(e.message); } }
  k.gm_chan = GM;
  try { await lvThuNho({type: 'image/png', name: 'chu.png', hong: 1}); } catch (e) { k.hong = e.message; }
  const b = await lvThuNho({type: 'image/jpeg', name: 'x.jpg', w: 400, h: 300}); k.blob = b; k.ve = VE[0].slice(1);
  const n = await lvThuNho({type: 'image/gif', name: 'n.gif', w: 100, h: 120}); k.nho = n.n;
  console.log(JSON.stringify(k)); })();
""")
        self.assertEqual((r.get("lot"), r["chan"], r["gm_chan"]), (None, ["loai", "loai", "loai"], 0))
        self.assertEqual(r["hong"], "decode")
        self.assertEqual(r["blob"], {"type": "image/webp", "q": 0.9, "n": 256})
        self.assertEqual(r["ve"], [50, 0, 300, 300, 0, 0, 256, 256])
        self.assertEqual(r["nho"], 100)

    def test_api_than_tho_giu_lop_chung(self):   # A3: byte thô qua api() – X-IGM360, credentials, 401 → màn 01, 400 → detail.loi
        a = ham(self.app, "async function api(duong, than) {")
        r = chay(r"""
const S = {g: '02', k: ''}; const ve = () => {}; let G = [], TL = [];
const fetch = async (u, o) => { G.push({u, m: o.method, ct: o.headers['Content-Type'], x: o.headers['X-IGM360'], c: o.credentials, tho: o.body instanceof Blob});
  const t = TL.shift(); return {status: t[0], ok: t[0] < 300, json: async () => t[1]}; };
""" + a + r"""
(async () => { const k = {}; const b = new Blob([new Uint8Array([1, 2])], {type: 'image/webp'});
  TL.push([200, {anh: 'a'}]); k.ok = await api('/linhvat/anh_rieng', b);
  TL.push([400, {detail: {loi: 'QC', ma: 'anh_sai_loai'}}]); try { await api('/linhvat/anh_rieng', b); } catch (e) { k.loi = [e.message, e.status, e.ct.ma]; }
  TL.push([401, {detail: 'x'}]); try { await api('/linhvat/anh_rieng', b); } catch (e) { k.g = S.g; }
  TL.push([200, {}]); await api('/linhvat/anh_rieng/goc', {});
  k.goi = G; console.log(JSON.stringify(k)); })();
""")
        self.assertEqual(r["ok"], {"anh": "a"})
        self.assertEqual(r["loi"], ["QC", 400, "anh_sai_loai"])
        self.assertEqual(r["g"], "01")
        self.assertEqual(r["goi"][0], {"u": "/api/linhvat/anh_rieng", "m": "POST", "ct": "image/webp", "x": "1", "c": "same-origin", "tho": True})
        self.assertEqual(r["goi"][3], {"u": "/api/linhvat/anh_rieng/goc", "m": "POST", "ct": "application/json", "x": "1", "c": "same-origin", "tho": False})


if __name__ == "__main__":
    unittest.main()
