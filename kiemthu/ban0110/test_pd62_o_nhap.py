"""Bài kiểm 0.11.0 P17 T8-01 – ô nhập Trò chuyện (PD62 phần ô chữ) + hộp báo nhanh trên ô nhập (PD70, G11).

Căn cứ: Tasklist_0110 cụm ⑧ dòng T8-01; Phieudung PD62 (BV #29: Enter gửi, Shift+Enter xuống dòng, không gửi khi đang gõ dấu
– isComposing, keyCode 229 –, màn chạm Enter xuống dòng, ô cao tới 40%), PD70 + G11 (CDO 5.399 f, 5.401: khe 08 – Quychuan
dòng 211, biến --cao-nhap đo bằng getBoundingClientRect – G02); QĐ413, QĐ575 (0 vạch trái hộp báo).
Chạy khối `// <ONHAP>` của app.js bằng node với DOM giả (không trình duyệt). Bài đo đè thật ở 03 khổ: M13 (e) – chay_do.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node


def luat(html, chon):   # cùng cách đọc luật CSS của test_pd58_giaodien (không nhập tệp đó: kéo theo khung máy chủ)
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


GIA = """
const NGHE = {}, BIEN = {}, PHAN = {}, QUAN = [];
let innerHeight = 900;
const document = {addEventListener(t, f) { (NGHE[t] = NGHE[t] || []).push(f); },
  documentElement: {style: {setProperty(k, v) { BIEN[k] = v; }}}};
function addEventListener(t, f) { (NGHE['cuaso:' + t] = NGHE['cuaso:' + t] || []).push(f); }
const $ = s => PHAN[s] || null;
class ResizeObserver { constructor(f) { this.f = f; } observe(e) { QUAN.push([e.ten, this.f]); } }
const phat = (t, target) => (NGHE[t] || []).forEach(f => f({target}));
"""


def khoi_onhap(js):
    i = js.index("// <ONHAP> ")
    return js[i:js.index("// </ONHAP>", i) + len("// </ONHAP>")]


def chay(ma_sau, js=None):
    js = js if js is not None else kn_node.doc("app.js")
    ma = GIA + khoi_onhap(js) + "\n" + ma_sau
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "on.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


CUA_SO_CHUOT = "{matchMedia: q => ({matches: false})}"
CUA_SO_CHAM = "{matchMedia: q => ({matches: q === '(pointer: coarse)'})}"


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD62ONhap(unittest.TestCase):

    def test_pd62_enter_go_dau(self):
        """Enter gửi; Shift+Enter, đang gõ dấu (isComposing / keyCode 229 / compositionstart chưa end), màn chạm, phím khác → không gửi."""
        ca = {
            "enter": "onEnterGui({key: 'Enter'}, false, CS)",
            "shift": "onEnterGui({key: 'Enter', shiftKey: true}, false, CS)",
            "isComposing": "onEnterGui({key: 'Enter', isComposing: true}, false, CS)",
            "ma229": "onEnterGui({key: 'Enter', keyCode: 229}, false, CS)",
            "dang_go": "onEnterGui({key: 'Enter'}, true, CS)",
            "man_cham": "onEnterGui({key: 'Enter'}, false, CHAM)",
            "phim_a": "onEnterGui({key: 'a'}, false, CS)",
            "khong_cua_so": "onEnterGui({key: 'Enter'}, false, null)",
        }
        kq = chay("const CS = " + CUA_SO_CHUOT + ", CHAM = " + CUA_SO_CHAM + ";\nconsole.log(JSON.stringify({"
                  + ", ".join(f"{k}: {v}" for k, v in ca.items()) + "}));")
        self.assertEqual(kq, {"enter": True, "shift": False, "isComposing": False, "ma229": False, "dang_go": False,
                              "man_cham": False, "phim_a": False, "khong_cua_so": True})

    def test_pd62_theo_go_dau(self):
        """compositionstart / compositionend trên #tc-o bật / tắt cờ đang gõ dấu; ô khác không đổi cờ; gắn 01 lần."""
        kq = chay("onGan(); onGan(); const o = {id: 'tc-o'}, k = {id: 'tc-tim'}, r = [];"
                  "phat('compositionstart', k); r.push(ON.go); phat('compositionstart', o); r.push(ON.go);"
                  "phat('compositionend', k); r.push(ON.go); phat('compositionend', o); r.push(ON.go);"
                  "console.log(JSON.stringify({r, so: (NGHE.compositionstart || []).length}));")
        self.assertEqual(kq, {"r": [False, True, True, False], "so": 1})

    def test_pd62_gu_viet_dau_enter_giua_chung(self):
        """Gõ dấu tiếng Việt, Enter giữa chừng (trình duyệt báo isComposing sai = false) → 0 lần gửi nhờ cờ compositionstart."""
        kq = chay("onGan(); const o = {id: 'tc-o'}; let gui = 0; phat('compositionstart', o);"
                  "if (onEnterGui({key: 'Enter', isComposing: false}, ON.go, " + CUA_SO_CHUOT + ")) gui++;"
                  "phat('compositionend', o); if (onEnterGui({key: 'Enter'}, ON.go, " + CUA_SO_CHUOT + ")) gui++;"
                  "console.log(JSON.stringify(gui));")
        self.assertEqual(kq, 1)

    def test_pd62_o_tu_cao(self):
        """Ô cao theo chữ tới 40% cửa sổ (900 → 360), quá thì cuộn trong ô; ô trống về 01 dòng (chữ gợi ý dài ở 390 không kéo ô cao); gõ trong #tc-o tự gọi."""
        kq = chay("const a = {value: 'x', style: {}, scrollHeight: 100}, b = {value: 'x', style: {}, scrollHeight: 500}; onCao(a); onCao(b);"
                  "innerHeight = 500; const c = {value: 'x', style: {}, scrollHeight: 500}; onCao(c);"
                  "const r = {value: '', style: {height: '200px', overflowY: 'auto'}, scrollHeight: 40}; onCao(r);"
                  "onGan(); const o = {id: 'tc-o', value: 'x', style: {}, scrollHeight: 60}; phat('input', o); const k = {id: 'x', value: 'x', style: {}, scrollHeight: 60}; phat('input', k);"
                  "console.log(JSON.stringify([a.style, b.style, c.style, r.style, o.style.height, k.style.height || null]));")
        self.assertEqual(kq, [{"height": "100px", "overflowY": "hidden"}, {"height": "360px", "overflowY": "auto"},
                              {"height": "200px", "overflowY": "auto"}, {"height": "", "overflowY": ""}, "60px", None])

    def test_l_c8a_1_doi_co_cua_so_giu_tran_40(self):
        """L-C8A-1 (QA LUOTA-C8A-LOI, QĐ757): ô đang ở trần (900 → 360) rồi cửa sổ thu nhỏ còn 740 / 600 → ô về trần mới 296 / 240,
        cuộn trong ô; cửa sổ cao lại 900 → 360; ô trống không đổi khi đổi cỡ; không có ô (màn khác) → không lỗi."""
        kq = chay("onGan(); const o = {id: 'tc-o', value: 'x', style: {}, scrollHeight: 500}; PHAN['#tc-o'] = o; phat('input', o);"
                  "const r = [o.style.height]; const doi = h => { innerHeight = h; NGHE['cuaso:resize'].forEach(f => f()); r.push(o.style.height, o.style.overflowY); };"
                  "doi(740); doi(600); doi(900); o.value = ''; doi(500); r.push(o.style.height); delete PHAN['#tc-o']; doi(800);"
                  "console.log(JSON.stringify(r));")
        self.assertEqual(kq, ["360px", "296px", "auto", "240px", "auto", "360px", "auto", "", "", "", "", ""])

    def test_pd62_textarea_giu_id(self):
        """#tc-o là <textarea rows="1"> (giữ id, giữ chữ gợi ý cũ); 0 <input id="tc-o">."""
        h = kn_node.doc("index.html")
        self.assertNotIn('<input id="tc-o"', h)
        self.assertIn('<textarea id="tc-o" rows="1" placeholder="Hỏi về số liệu, mục Chờ duyệt, mục Bộ mã chung…"></textarea>', h)
        t = luat(h, ".tc-nhap textarea")
        self.assertEqual(len(t), 1, t)
        for x in ("resize:none", "background:transparent", "color:var(--chu)", "font-size:14px", "line-height:20px",
                  "overflow-y:hidden", "padding:0"):
            self.assertIn(x, t[0])

    def test_pd62_phim_va_gui(self):
        """Bộ nghe phím dùng onEnterGui + chặn xuống dòng; gửi / trả chữ về ô → đặt lại cao ô; gắn khối lúc chạy."""
        js = kn_node.doc("app.js")
        self.assertNotIn("if (ev.key === 'Enter' && e.id === 'tc-o') guiTin();", js)
        self.assertIn("if (e.id === 'tc-o' && onEnterGui(ev, ON.go, window)) { ev.preventDefault(); guiTin(); }", js)
        g = js[js.index("async function guiTin(chu) {"):js.index("async function napTab()")]
        self.assertEqual(g.count("o.value = ''; cao();") + g.count("o.value = nd; cao();"), 4, g)
        self.assertIn("const cao = () => { if (typeof onCao === 'function') onCao(o); };", g)
        self.assertIn("if (o) { o.value = k.hoi; if (typeof onCao === 'function') onCao(o); o.focus(); }", js)   # tdVeONhap: sửa câu hỏi đưa chữ về ô
        self.assertIn("onGan();\nve();\napi('/toi')", js)

    def test_pd62_nut_gui_bam_day(self):
        """CPO SUA-T801-NUT (bản vẽ tc0110.js 261 .tcm-hang align-items:flex-end): ô nhiều dòng – nút Gửi / Dừng bám đáy hàng;
        hàng giữ align-items:center để ô 01 dòng (nút là phần cao nhất) không đổi vị trí nút, chữ."""
        h = kn_node.doc("index.html")
        self.assertEqual(luat(h, ".tc-nhap>:not(textarea)"), ["align-self:flex-end"])
        self.assertIn(".tc-nhap{display:flex;align-items:center;gap:8px;margin:0 24px 20px;", h)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemG11BaoTrenONhap(unittest.TestCase):

    def test_g11_baonhanh_tren_o_nhap(self):
        """Luật riêng: hộp báo có lớp tren-nhap → đáy = --cao-nhap + 08 px (máy tính + điện thoại; id thắng .mb .thongbao)."""
        h = kn_node.doc("index.html")
        self.assertEqual(luat(h, "#tb-msg.tren-nhap"), ["bottom:calc(var(--cao-nhap,0px) + 8px)"])
        js = kn_node.doc("app.js")
        b = js[js.index("function bao(t, loai) {"):js.index("\n}\n", js.index("function bao(t, loai) {"))]
        self.assertIn("const cn = typeof datCaoNhap === 'function' ? datCaoNhap() : 0; e.classList.toggle('tren-nhap', cn > 0);", b)
        self.assertIn("e.style['bottom'] = viTriBao();", b)   # bài cũ ban0100 test_vi_tri_quychuan_208 dò nguyên dòng
        v = js[js.index("function viTriBao() {"):js.index("\n}\n", js.index("function viTriBao() {"))]
        self.assertTrue(v.startswith("function viTriBao() {\n  if (typeof caoNhap === 'function' && caoNhap() > 0) return '';"), v[:200])
        self.assertIn("--cao-nhap:0px", h[h.index(":root{"):h.index("}", h.index(":root{"))])   # bài ban0100 test_hemau: biến dùng phải khai ở :root

    def test_g11_do_cao_nhap(self):
        """--cao-nhap = cửa sổ − mép trên .tc-day (getBoundingClientRect, số thô); màn 08 ẩn / khối không hiện → 0, không đặt biến."""
        kq = chay("PHAN['#p08'] = {hidden: false}; PHAN['#p08 .tc-day'] = {ten: 'day', getBoundingClientRect: () => ({top: 796.5, height: 94})};"
                  "const a = datCaoNhap(), b1 = BIEN['--cao-nhap'];"
                  "PHAN['#p08 .tc-day'] = {ten: 'day', getBoundingClientRect: () => ({top: 0, height: 0})}; const b = datCaoNhap();"
                  "PHAN['#p08'] = {hidden: true}; const c = datCaoNhap(); delete PHAN['#p08']; const d = datCaoNhap();"
                  "console.log(JSON.stringify([a, b1, b, c, d, BIEN['--cao-nhap']]));")
        self.assertEqual(kq, [103.5, "103.5px", 0, 0, 0, "103.5px"])

    def test_g11_o_cao_len_dat_lai(self):
        """Khối ô nhập đổi cỡ (ô cao lên, thẻ tệp) hoặc cửa sổ đổi cỡ → đặt lại --cao-nhap (ResizeObserver trên .tc-day + resize)."""
        kq = chay("let tren = 796; PHAN['#p08'] = {hidden: false}; PHAN['#p08 .tc-day'] = {ten: 'day', getBoundingClientRect: () => ({top: tren, height: 900 - tren})};"
                  "onGan(); tren = 540; QUAN.forEach(([t, f]) => f()); const a = BIEN['--cao-nhap'];"
                  "innerHeight = 700; NGHE['cuaso:resize'].forEach(f => f()); console.log(JSON.stringify([QUAN.map(x => x[0]), a, BIEN['--cao-nhap']]));")
        self.assertEqual(kq, [["day"], "360px", "160px"])

    def test_g11_khong_vach_trai(self):
        """QĐ575: luật hộp báo mới không thêm viền / vạch trái; không đổi giao diện hộp báo (chỉ bottom)."""
        h = kn_node.doc("index.html")
        for t in luat(h, "#tb-msg.tren-nhap"):
            self.assertNotRegex(t, r"border-left|box-shadow|background")


if __name__ == "__main__":
    unittest.main()
