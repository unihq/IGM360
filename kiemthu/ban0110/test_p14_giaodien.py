"""Bài kiểm 0.11.0 P14 cụm ⑤b – T5-05 (PD47, PD48 giao diện; QĐ685 + Bổ sung; CDO T505-CHU-KQ: "Tải thêm" QĐ698).

Chạy khối `// <P14>` của app.js bằng node với DOM / máy chủ / IntersectionObserver giả (0 trình duyệt, 0 máy chủ):
- test_pd47_tu_tai: lần đầu gọi `/trochuyen?gioihan=21` (20 hiện + 01 dò); dòng canh hiện (IntersectionObserver giả báo
  giao) → `gioihan=41`; hết `con_nua` → không còn dòng canh; trình duyệt không có IntersectionObserver → dòng cuối là NÚT
  "Tải thêm" (không icon), bấm → tải 20 kế; tải lại sau lượt giữ số đang hiện + chỗ cuộn cột.
- test_pd48_tin_cu: cuộn lên đầu vùng tin → `GET /trochuyen/{ma}?truoc=<mã tin đầu>&gioihan=30`, ghép trước, bù `scrollTop`
  để tin đang xem đứng yên (lệch 0); `con_cu` false → không gọi nữa; đổi cuộc giữa chừng → bỏ kết quả.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc


def khoi_p14(js: str) -> str:
    i = js.index("// <P14> ")
    return js[i:js.index("// </P14>", i)]


GIA = r"""
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const ICON = {};
let GOI = [], TRA = [], BAO = [];
const api = async (u) => { GOI.push(u); const t = TRA.shift(); if (t instanceof Error) throw t; return t; };
const bao = (t, k) => BAO.push([t, k]), cau = s => s;
const cot = {scrollTop: 0, scrollHeight: 2000, clientHeight: 600, innerHTML: ''};
let IO_CO = true, IO_DS = [];
class IOGia { constructor(f, o) { this.f = f; this.o = o; this.ds = []; IO_DS.push(this); } observe(el) { this.ds.push(el); } disconnect() { this.ds = []; this.tat = true; } }
const D = {ht: [], htId: null, tin: []}, S = {};
let VE_DS = 0;
function veDsHt() { VE_DS++; cot.innerHTML = D.ht.map(x => '<b>' + x.id + '</b>').join('') + p14HtmlCanh(); cot.scrollTop = 0; }
const canh = {dataset: {}};
const document = {querySelector: q => (q === '#ds-ht [data-ht-them]' && cot.innerHTML.includes('data-ht-them')) ? canh : null,
  addEventListener: () => {}, scrollingElement: null};
const $ = q => q === '#ds-ht' ? cot : null;
const vung = {scrollTop: 0, scrollHeight: 3000, clientHeight: 700};
const vungCuon = () => vung;
function veTin(ds, giu) { D.tin = ds; vung.scrollHeight = 100 * ds.length; }
const trang = (n, dau = 0) => Array.from({length: n}, (_, i) => ({id: 'c' + (dau + i)}));
const tin = (a, b) => Array.from({length: b - a}, (_, i) => ({id: 't' + (a + i)}));
"""


def chay(ma_sau: str, co_io: bool = True) -> dict:
    js = doc("app.js")
    ma = (GIA + ("const IntersectionObserver = IOGia;\n" if co_io else "") + khoi_p14(js) + "\n(async () => {" + ma_sau
          + "})().catch(e => { console.log(JSON.stringify({loi: String(e && e.stack || e)})); });\n")
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "p14.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0 or not r.stdout.strip():
        raise AssertionError(r.stderr[-2000:])
    kq = json.loads(r.stdout.strip().splitlines()[-1])
    if "loi" in kq:
        raise AssertionError(kq["loi"])
    return kq


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT505(unittest.TestCase):
    def test_pd47_tu_tai(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true, so_luutru: 2, so_daxoa: 1, nen_bat: false},
                 {hoithoai: trang(40), con_nua: true, so_luutru: 2, so_daxoa: 1},
                 {hoithoai: trang(45), con_nua: false, so_luutru: 2, so_daxoa: 1},
                 {hoithoai: trang(45), con_nua: false, so_luutru: 2, so_daxoa: 1}];
          await napDsHt();
          const a = {goi: [...GOI], canh: cot.innerHTML.includes('data-ht-them'), le: IO_DS.at(-1).o.rootMargin, dem: D.htDem};
          IO_DS.at(-1).f([{isIntersecting: true}]); await new Promise(r => setTimeout(r, 0));
          const b = {goi: GOI.at(-1), so: D.ht.length};
          IO_DS.at(-1).f([{isIntersecting: true}]); await new Promise(r => setTimeout(r, 0));
          const c = {goi: GOI.at(-1), so: D.ht.length, canh: cot.innerHTML.includes('data-ht-them'), tat: IO_DS.every(x => x.tat || !x.ds.length)};
          cot.scrollTop = 777; await napDsHt();                                         // tải lại sau lượt: giữ số đang hiện + chỗ cuộn
          console.log(JSON.stringify({a, b, c, d: {goi: GOI.at(-1), cuon: cot.scrollTop}}));""")
        self.assertEqual(kq["a"]["goi"], ["/trochuyen?gioihan=21"])
        self.assertTrue(kq["a"]["canh"])
        self.assertEqual(kq["a"]["le"], "120px")                                       # lề 120 px (Bổ sung QĐ685)
        self.assertEqual(kq["a"]["dem"], {"luu": 2, "xoa": 1})
        self.assertEqual(kq["b"], {"goi": "/trochuyen?gioihan=41", "so": 40})
        self.assertEqual((kq["c"]["goi"], kq["c"]["so"], kq["c"]["canh"]), ("/trochuyen?gioihan=61", 45, False))
        self.assertEqual(kq["d"], {"goi": "/trochuyen?gioihan=61", "cuon": 777})

    def test_pd47_khong_io_la_nut(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true}, {hoithoai: trang(40), con_nua: true}];
          await napDsHt(); const h = cot.innerHTML; await p14Them();
          console.log(JSON.stringify({h, goi: GOI, io: IO_DS.length}));""", co_io=False)
        nut = kq["h"][kq["h"].index("<button"):]
        self.assertIn('data-ht-them', nut)
        self.assertIn(">Tải thêm<", nut)                                                 # QĐ698 S32 F05-7 (CDO T505-CHU-KQ)
        self.assertNotIn("<svg", nut)                                                     # không icon
        self.assertEqual(kq["goi"], ["/trochuyen?gioihan=21", "/trochuyen?gioihan=41"])
        self.assertEqual(kq["io"], 0)

    def test_pd47_loi_giu_so(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true}, Object.assign(new Error('Mất kết nối'), {status: 500})];
          await napDsHt(); await p14Them();
          console.log(JSON.stringify({so: P14.so, bao: BAO, dang: P14.dang}));""")
        self.assertEqual((kq["so"], kq["dang"]), (20, False))                            # lỗi → giữ số cũ, lần sau thử lại
        self.assertEqual(kq["bao"], [["Mất kết nối", "loi"]])

    def test_pd48_tin_cu(self):
        kq = chay("""
          D.htId = 'h1'; P14.tinCu = true; veTin(tin(270, 300)); vung.scrollTop = 40;
          TRA = [{tinnhan: tin(240, 270), con_cu: true}, {tinnhan: tin(210, 240), con_cu: false}];
          await p14TinCu();
          const a = {goi: GOI[0], dau: D.tin[0].id, so: D.tin.length, cuon: vung.scrollTop};
          await p14TinCu(); const b = {goi: GOI[1], cuon: vung.scrollTop, con: P14.tinCu};
          await p14TinCu(); const c = GOI.length;
          console.log(JSON.stringify({a, b, c}));""")
        self.assertEqual(kq["a"], {"goi": "/trochuyen/h1?truoc=t270&gioihan=30", "dau": "t240", "so": 60, "cuon": 40 + 3000})
        self.assertEqual(kq["b"], {"goi": "/trochuyen/h1?truoc=t240&gioihan=30", "cuon": 40 + 3000 + 3000, "con": False})
        self.assertEqual(kq["c"], 2)                                                      # hết tin cũ → không gọi nữa

    def test_pd48_doi_cuoc_giua_chung(self):
        kq = chay("""
          D.htId = 'h1'; P14.tinCu = true; veTin(tin(10, 40));
          TRA = [{tinnhan: tin(0, 10), con_cu: false}];
          const p = p14TinCu(); D.htId = 'h2'; await p;
          console.log(JSON.stringify({so: D.tin.length}));""")
        self.assertEqual(kq["so"], 30)                                                    # kết quả của cuộc cũ bị bỏ


class KiemT505Css(unittest.TestCase):
    def test_pd47_css_tai_them(self):   # CDO T505-CHU-KQ, Quychuan 140, 443
        html = doc("index.html")
        self.assertIn(".ht-them{", html)
        luat = html[html.index(".ht-them{"):html.index("}", html.index(".ht-them{"))]
        for m in ("justify-content:center", "font-size:12px", "color:var(--phu)", "min-height:32px"):
            self.assertIn(m, luat)
        self.assertIn(".mb .ht-them{min-height:44px}", html)
