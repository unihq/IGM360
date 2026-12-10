"""0.11.0 P16 T7-04 – PD54 bộ vẽ markdown trong tin AI + PD55 nút sao chép từng khối (QĐ433, QĐ465, QĐ467, QĐ468, QĐ575;
BV #11, #11b; bản vẽ TẠM CDO 85.Banve_P16 P16_md_*; Phieudung_0110 PD54, PD55).

Chạy khối `// <MD>` của app.js bằng node (0 thư viện, 0 trình duyệt): icon.js + phần định dạng đầu app.js (esc, xh, cum) + khối MD.
Câu kiểm dò CSS đọc `index.html`.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

GD = kn_node.GD


def khoi_md(js):
    i = js.index("// <MD> ")
    return js[i:js.index("// </MD>", i) + len("// </MD>")]


def chay(ma_sau: str):
    js = kn_node.doc("app.js")
    ma = ("const document = {addEventListener() {}, createElement() { return {}; }, body: {}};\n" + kn_node.doc("icon.js") + "\n" + kn_node.dau_app(js) + khoi_md(js) + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "md.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


def ve(*cau):
    return chay("console.log(JSON.stringify([" + ", ".join("veMd(" + json.dumps(c, ensure_ascii=False) + ")" for c in cau) + "]));")


THE_LA = re.compile(r"<[a-z][^>]*\son[a-z]+\s*=", re.I)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD54Md(unittest.TestCase):
    def test_pd54_md(self):
        """Thoát ký tự trước; link chỉ http(s) / mailto, tab mới noopener; bảng → <table> + nút chép; khối mã có nhãn + nút chép."""
        k = ve("<script>alert(1)</script> & <img src=x onerror=alert(1)>",
               "[a](javascript:alert(1)) [d](data:text/html,x) [v](vbscript:x) [r](/duong/noi-bo)",
               "[b](https://x.test/a?b=1&c=2) [m](mailto:ke@x.test)",
               "| Sàn | Phí sàn | Số đơn |\n|---|---:|:---:|\n| Shopee | 12.400.000 | 1.236 |\n| TikTok Shop | 8.700.000 | 842 |",
               "```python\nprint('<b>')\n```\n\n```bash\nls -la\n```\n\n```\nSKU-01\n```",
               "Xem https://x.test/a_(b), rồi https://y.test.",
               "0 [x](https://a.test) `0`")
        self.assertNotIn("<script", k[0])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; &lt;img", k[0])
        for h in k:
            self.assertIsNone(THE_LA.search(h), h)                                 # 0 thuộc tính on*= lọt
            self.assertNotRegex(h, r"href=\"(?!https?:|mailto:)", h)              # 0 link ngoài http(s) / mailto
        self.assertNotIn("<a ", k[1])
        self.assertIn("a", k[1])
        self.assertIn('<a href="https://x.test/a?b=1&amp;c=2" target="_blank" rel="noopener noreferrer">b</a>', k[2])
        self.assertIn('<a href="mailto:ke@x.test" target="_blank" rel="noopener noreferrer">m</a>', k[2])
        b = k[3]
        self.assertEqual(b.count("<table>"), 1)
        self.assertEqual(len(re.findall(r"<th[ >]", b)), 3)
        self.assertIn('<div class="mk-bg"><button type="button" class="mk-nc" data-chep-khoi="bg" title="Sao chép bảng"'
                      ' aria-label="Sao chép bảng">', b)
        self.assertIn('<td class="so">12.400.000</td>', b)                         # cột canh phải ":" → số canh phải
        self.assertIn('<td class="giua">842</td>', b)
        self.assertIn('<div class="mk-bg-cuon">', b)                              # M05: bảng rộng cuộn ngang TRONG khối
        m = k[4]
        self.assertIn('<span class="mk-km-ten">Python</span>', m)
        self.assertIn('title="Sao chép mã"', m)
        self.assertIn('<span class="mk-km-ten">Lệnh</span>', m)                    # QĐ468: khối lệnh
        self.assertIn('title="Sao chép lệnh"', m)
        self.assertIn('<span class="mk-km-ten">Mã</span>', m)                      # TẠM P16-01: khối không ghi ngôn ngữ
        self.assertIn("<pre>print(&#39;&lt;b&gt;&#39;)</pre>", m)
        self.assertEqual(m.count('class="mk-km"'), 3)
        self.assertIn('<a href="https://x.test/a_(b)" target="_blank" rel="noopener noreferrer">https://x.test/a_(b)</a>,', k[5])
        self.assertIn('<a href="https://y.test" target="_blank" rel="noopener noreferrer">https://y.test</a>.', k[5])
        self.assertEqual(k[6].count("<a "), 1)                                     # ký tự mốc riêng trong chữ AI bị bỏ – không chèn lại
        self.assertNotRegex(k[6], "[]")

    def test_pd54_md_khoi(self):
        """Tiêu đề h1–h3; danh sách lồng + ô tích; trích dẫn; đường kẻ; chữ đậm / nghiêng / gạch; mã trong dòng; số liền chữ (cum)."""
        k = ve("# Một\n## Hai\n### Ba",
               "- [x] Tải báo cáo\n- [ ] Ghép SKU\n  - 03 mã Shopee\n  - 01 mã TikTok Shop\n- [ ] Gửi kế toán",
               "> Số liệu tuần 48\n> còn chờ sàn chốt",
               "Đầu **đậm** và *nghiêng* ~~bỏ~~ `<b>` \\*sao\\*\n\n---\n\nSau",
               "3. ba\n4. bốn",
               "```js\nlet a = 1")
        self.assertEqual(k[0], "<h1>Một</h1><h2>Hai</h2><h3>Ba</h3>")
        d = k[1]
        self.assertTrue(d.startswith('<ul class="mk-tich-ds"><li class="mk-tich xong"><span class="mk-o co">'), d)
        self.assertIn('<li class="mk-tich"><span class="mk-o"></span><span>Ghép SKU</span><ul><li>03&nbsp;mã Shopee</li>', d)
        self.assertEqual(d.count("<ul"), 2)
        self.assertEqual(k[2], "<blockquote><p>Số liệu tuần 48<br>còn chờ sàn chốt</p></blockquote>")
        self.assertIn("<strong>đậm</strong>", k[3])
        self.assertIn("<em>nghiêng</em>", k[3])
        self.assertIn("<del>bỏ</del>", k[3])
        self.assertIn("<code>&lt;b&gt;</code>", k[3])
        self.assertIn("*sao*", k[3])
        self.assertIn("<hr>", k[3])
        self.assertTrue(k[4].startswith('<ol start="3"><li>ba</li>'), k[4])
        self.assertIn('<span class="mk-km-ten">JavaScript</span>', k[5])            # khối mã chưa đóng (đang chảy) vẫn vẽ khối
        self.assertIn("<pre>let a = 1</pre>", k[5])

    def test_pd54_mau_xau(self):
        """Mẫu xấu 60.000 ký tự, lồng sâu: vẽ < 1 giây, 0 lỗi tràn ngăn xếp, 0 thẻ lạ."""
        kq = chay(r"""
const mau = [
  '>'.repeat(20000) + ' sâu',
  Array.from({length: 3000}, (_, i) => ' '.repeat(i * 2) + '- mục ' + i).join('\n'),
  ('**a *b ~~c `d [e](f ' + '|'.repeat(5)).repeat(2500),
  ('| a | b |\n|---|---|\n' + '| x | y |\n'.repeat(5000)),
  '```\n' + 'x'.repeat(59990),
  ('[' .repeat(30000)) + '](https://a.test)' + ('('.repeat(29000)),
  ('<!--' + '-'.repeat(10)).repeat(4000) + 'onerror=x <script>',
];
const ra = mau.map(m => { const t = Date.now(); const h = veMd(m.slice(0, 60000)); return [Date.now() - t, h.length, /<script|\son[a-z]+\s*=/i.test(h.replace(/&[a-z]+;/g, ''))]; });
console.log(JSON.stringify(ra));""")
        sau = chay(r"""
const sau = (h, the) => { let d = 0, m = 0; for (const x of h.matchAll(new RegExp('<(/?)' + the + '[ >]', 'g'))) { d += x[1] ? -1 : 1; m = Math.max(m, d); } return m; };
console.log(JSON.stringify([sau(veMd(Array.from({length: 40}, (_, i) => ' '.repeat(i * 2) + '- mục ' + i).join('\n')), 'ul'),
  sau(veMd('>'.repeat(40) + ' x'), 'blockquote')]));""")
        url = chay(r"""
const t = Date.now(), h = veMd('https://a.example/' + ')'.repeat(60000)), ms = Date.now() - t;
console.log(JSON.stringify([ms, h.indexOf('<a href="https://a.example/"'), veMd('x https://a.test/b_(c)_(d)).'), veMd('(https://a.test/b)')]));""")
        self.assertLess(url[0], 50, url[0])                                         # CDA N-T704-1: cắt ")" thừa bậc 1 (đếm 01 lần)
        self.assertGreaterEqual(url[1], 0)
        self.assertIn('href="https://a.test/b_(c)_(d)"', url[2])                      # ngoặc cân bằng vẫn giữ, ")" thừa + "." bỏ
        self.assertIn('href="https://a.test/b"', url[3])
        self.assertEqual(sau, [8, 9])                                               # lồng tối đa 08 tầng danh sách; trích dẫn 08 + 01
        for ms, dai, la in kq:
            self.assertLess(ms, 1000, kq)
            self.assertGreater(dai, 0)
            self.assertFalse(la, kq)

    def test_pd54_ve_dan(self):
        """Vẽ dần khi chảy: mỗi khối đã xong được vẽ đúng 01 lần (Phieudung PD54); ghép các lần = vẽ cả câu một lần."""
        kq = chay(r"""
const chu = 'Đoạn A1 hết.\n\n## Tiêu đề A2\n\nĐoạn A3 có bảng:\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```py\nx = 1\n\nĐoạn giả trong mã\n```\n\nĐoạn A4 hết.\n\n- một\n\n- hai\n\nĐoạn A5 cuối';
const tt = {chu: ''}, them = [];
let duoi = '';
for (let i = 1; i <= chu.length; i += 3) { const r = mdChay(tt, chu.slice(0, i)); if (r.them) them.push(r.them); duoi = r.duoi; }
const r = mdChay(tt, chu); if (r.them) them.push(r.them); duoi = r.duoi;
console.log(JSON.stringify({them, duoi, ca: veMd(chu), lai: mdChay({chu: 'khác hẳn\n\n'}, chu)}));""")
        tat = "".join(kq["them"])
        for m in ("Đoạn A1 hết.", "Tiêu đề A2", "Đoạn A3 có bảng:", "Đoạn giả trong mã", "Đoạn A4 hết.", "<li>một</li>"):
            self.assertEqual(tat.count(m), 1, m)                                    # khối xong vẽ đúng 01 lần
        self.assertEqual(sum(t.count('class="mk-km"') for t in kq["them"]), 1)     # khối mã có dòng trống bên trong không bị cắt giữa
        for t in kq["them"]:
            self.assertEqual(t.count("<pre>"), t.count("</pre>"))
        self.assertNotIn("Đoạn A5", tat)                                            # đoạn cuối còn đang chảy → chỉ ở phần đuôi
        self.assertIn("Đoạn A5 cuối", kq["duoi"])
        self.assertEqual(tat + kq["duoi"], kq["ca"])
        self.assertTrue(kq["lai"]["lai"])                                           # chữ không nối tiếp phần đã chốt → vẽ lại từ đầu


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD54Css(unittest.TestCase):
    def test_pd54_trich_qd575(self):
        """QĐ575: khối trích trong tin AI nền --xam, bo 8; 0 vạch màu sát mép trái ở mọi luật CSS mới của khối markdown (.mk*)."""
        css = kn_node.doc("index.html")
        luat = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        trich = [t for s, t in luat if s.strip() == ".mk blockquote"]
        self.assertEqual(len(trich), 1)
        self.assertIn("background:var(--xam)", trich[0])
        self.assertIn("border-radius:8px", trich[0])
        moi = [(s.strip(), t) for s, t in luat if re.search(r"\.mk(?:[-\s.:>{]|$)", s)]
        self.assertGreater(len(moi), 15)
        for s, t in moi:
            self.assertNotRegex(t, r"border-left|border-inline-start|box-shadow:[^;]*inset", s)   # clip-path:inset() không phải vạch
            self.assertNotRegex(t, r"border:\s*[^;]*;?.*border-left", s)

    def test_pd54_nut_bang_khong_de(self):
        """Đo ảnh 390 (19:39): bảng 12 cột cuộn ngang thì tiêu đề trôi dưới nút chép bảng → nút nền đặc cùng nền hàng tiêu đề (--xam), chữ không lẫn biểu tượng."""
        css = kn_node.doc("index.html")
        luat = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        nut = [t for s, t in luat if s.strip() == ".mk-bg>.mk-nc"]
        self.assertEqual(len(nut), 1)
        self.assertIn("position:absolute", nut[0])
        self.assertIn("background:var(--xam)", nut[0])
        self.assertIn("box-shadow:0 0 0 4px var(--xam)", nut[0])            # lấp khe 4px quanh nút (right / top 4px)
        # CDO SOAT-T704-GD-KQ (C): nền che chỉ trong hàng tiêu đề – cắt 03 px dưới nút (máy tính 4 + 28 + 3 = 35 < 36; điện thoại
        # 4 + 44 + 3 = 51 < 52 – chừa đường kẻ dưới hàng), góc vuông (0 lộ góc bo nền nút)
        self.assertIn("border-radius:0", nut[0])
        self.assertIn("clip-path:inset(-4px -4px -3px -24px)", nut[0])
        mo = [t for s, t in luat if s.strip() == ".mk-bg>.mk-nc::before"]   # CDO SOAT-T704-GD (3), CPO chốt QĐ678: mép trái mờ dần 16 px
        self.assertEqual(len(mo), 1)
        for c in ("position:absolute", "top:-4px", "bottom:-3px", "right:calc(100% + 4px)", "width:16px",
                  "linear-gradient(to right,transparent,var(--xam))", "pointer-events:none"):
            self.assertIn(c, mo[0])

    def test_pd54_co_chu_bang(self):
        """CDO SOAT-T704-GD (1), (2): tiêu đề theo 06 cỡ Quychuan Phần 3 (h1, h2 16/600; h3–h6 14/600); ô bảng không ngắt giữa cụm."""
        css = kn_node.doc("index.html")
        qt = {s.strip(): t for s, t in re.findall(r"([^{}]+)\{([^{}]*)\}", css)}
        self.assertEqual(qt[".mk h1,.mk h2"], "font-size:16px;font-weight:600")
        self.assertEqual(qt[".mk h3,.mk h4,.mk h5,.mk h6"], "font-size:14px;font-weight:600")
        co = {int(x) for s, t in qt.items() if re.search(r"\.mk(?:[-\s.:>]|$)", s) for x in re.findall(r"font-size:(\d+)px", t)}
        self.assertLessEqual(co, {28, 20, 16, 14, 13, 12})                        # 0 cỡ ngoài 06 cỡ
        self.assertIn("white-space:nowrap", qt[".mk-bg th"])
        self.assertIn("white-space:nowrap", qt[".mk-bg td"])                      # CDO SOAT-T704-GD-KQ (A): "Giá trị 01" 01 dòng
        self.assertIn("min-width:6em", qt[".mk-bg td"])
        self.assertEqual(qt[".mk-bg td.dai"], "white-space:normal;min-width:16em;max-width:320px")   # ô > 40 ký tự
        self.assertIn("vertical-align:middle", qt[".mk-bg thead th"])             # (B): thẳng hàng nút chép
        b = ve("| Tên | Ghi chú | Số |\n|---|---|---:|\n| A | " + "x" * 41 + " | " + "9" * 41 + " |\n| B | " + "y" * 40 + " | 1 |")[0]
        self.assertIn('<td class="dai">' + "x" * 41 + "</td>", b)
        self.assertIn('<td class="so dai">', b)
        self.assertIn("<td>" + "y" * 40 + "</td>", b)                             # đúng 40 ký tự: không gắn lớp
        # cột cuối chừa chỗ nút + viền bóng 4 + vùng mờ 16: máy tính 4 + 28 + 4 + 16 = 52 ≤ 56; điện thoại 4 + 44 + 4 + 16 = 68 ≤ 72
        self.assertEqual(qt[".mk-bg th:last-child,.mk-bg td:last-child"], "padding-right:56px")
        self.assertEqual(qt[".mb .mk-bg th:last-child,.mb .mk-bg td:last-child"], "padding-right:72px")


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD55Chep(unittest.TestCase):
    def test_pd55_chep(self):
        """01 hàm chép chung: clipboard khi isSecureContext; dự phòng ô chữ ẩn + execCommand; trả true / false, không ném."""
        kq = chay(r"""
const ghi = [], o_an = [];
const lamDoc = (kq) => ({body: {appendChild: o => o_an.push(o)}, createElement: () => ({style: {}, setAttribute() {}, select() { this.da_chon = true; }, remove() { this.bo = true; }}),
  execCommand: c => { if (kq === 'nem') throw new Error('x'); return kq; }});
const nav = (loi) => ({clipboard: {writeText: s => { ghi.push(s); return loi ? Promise.reject(new Error('cam')) : Promise.resolve(); }}});
(async () => {
  const r = [];
  r.push(await chep('a\tb', {nav: nav(false), win: {isSecureContext: true}, doc: lamDoc(true)}));
  r.push(await chep('http', {nav: nav(false), win: {isSecureContext: false}, doc: lamDoc(true)}));
  r.push(await chep('loi', {nav: nav(true), win: {isSecureContext: true}, doc: lamDoc(true)}));
  r.push(await chep('nem', {nav: {}, win: {}, doc: lamDoc('nem')}));
  r.push(await chep('sai', {nav: {}, win: {}, doc: lamDoc(false)}));
  r.push(await chep('khong_doc', {nav: {}, win: {}, doc: {}}));
  console.log(JSON.stringify({r, ghi, an: o_an.map(o => [o.value, !!o.da_chon, !!o.bo]),
    tsv: mdTsv([['Sàn', 'Phí\tsàn', 'Ghi\nchú'], ['Shopee', ' 12.400.000 ', 'a\r\nb']]),
    chu: [CHU_KHOI.lenh, CHU_KHOI.chepLenh, CHU_KHOI.chepBang, CHU_KHOI.daChep, CHU_KHOI.ma, CHU_KHOI.chepMa]}));
})();""")
        self.assertEqual(kq["r"], [True, True, True, False, False, False])
        self.assertEqual(kq["ghi"], ["a\tb", "loi"])                               # http: không gọi clipboard; bị chặn → dự phòng
        self.assertEqual(kq["an"][:2], [["http", True, True], ["loi", True, True]])  # ô chữ ẩn được chọn rồi gỡ
        self.assertEqual(kq["tsv"], "Sàn\tPhí sàn\tGhi chú\nShopee\t12.400.000\ta b")   # QĐ467: Tab giữa ô, mỗi hàng 01 dòng
        self.assertEqual(kq["chu"], ["Lệnh", "Sao chép lệnh", "Sao chép bảng", "✓ Đã chép",
                                     "Mã", "Sao chép mã"])   # QĐ468 + TẠM P16-01

    def test_pd55_nut_khoi(self):
        """Bấm nút chép khối: lệnh → chép chữ trong <pre>; bảng → Tab / dòng; xong "✓ Đã chép" 1,5 giây; lỗi → 01 dòng dưới khối."""
        kq = chay(r"""
const hen = [], chen = [];
globalThis.setTimeout = (f, ms) => { hen.push(ms); return 1; }; globalThis.clearTimeout = () => {};
const lop = (ds) => ({contains: c => ds.includes(c), add(c) { ds.push(c); }, remove(c) { const i = ds.indexOf(c); if (i >= 0) ds.splice(i, 1); }});
const o = (t) => ({textContent: t});
const km = {classList: lop(['mk-km']), querySelector: q => q === 'pre' ? o('ls -la') : null, nextElementSibling: null,
  insertAdjacentHTML: (v, h) => chen.push(h)};
const bg = {classList: lop(['mk-bg']), querySelectorAll: q => q === 'tr' ? [{children: [o('Sàn'), o('Phí')]}, {children: [o('Shopee'), o('12.400.000')]}] : [],
  nextElementSibling: null, insertAdjacentHTML: (v, h) => chen.push(h)};
const nut = k => ({closest: () => k, classList: lop([]), innerHTML: 'icon'});
let ket = true; const da = [];
chep = async s => { da.push(s); return ket; };   // khai báo hàm trong tệp node là biến của tệp
(async () => {
  const n1 = nut(km); await mdChepKhoi(n1);
  const n2 = nut(bg); await mdChepKhoi(n2);
  ket = false; const n3 = nut(km); await mdChepKhoi(n3);
  console.log(JSON.stringify({da, hen, chen, n1: [n1.innerHTML, n1.classList.contains('da')], n3: n3.innerHTML}));
})();""")
        self.assertEqual(kq["da"], ["ls -la", "Sàn\tPhí\nShopee\t12.400.000", "ls -la"])
        self.assertEqual(kq["n1"], ["✓ Đã chép", True])
        self.assertEqual(kq["hen"], [1500, 1500])
        self.assertEqual(kq["n3"], "icon")
        self.assertEqual(kq["chen"], ['<div class="mk-loi" role="status">Chưa chép được. Bạn bôi đen rồi nhấn Ctrl+C.</div>'])

    def test_pd55_mot_ham_chep(self):
        """Thay 04 chỗ gọi thẳng clipboard bằng chep(); nút khối nối vào bộ bấm chung; tin AI + chữ chảy vẽ qua veMd."""
        js = kn_node.doc("app.js")
        self.assertEqual(js.count("navigator.clipboard"), 0)                       # chep() đọc qua tham số môi trường
        self.assertEqual(len(re.findall(r"\bchep\(", js[:js.index("// <MD> ")] + js[js.index("// </MD>"):])), 5)   # +01 0.12.1a T121a-05: nutNguon chép địa chỉ chuyển về (QĐ809; CPO DEM-T121a05 đồng ý 10/12)
        self.assertIn("if ('chepKhoi' in d) { mdChepKhoi(t); return; }", js)
        self.assertIn("typeof veMd === 'function'", js[js.index("function tinHtml(x) {"):js.index("function veTin(ds, giu)")])
        self.assertIn("typeof mdVeChay === 'function'", js[js.index("function veChay()"):js.index("// </LUOT>")])


if __name__ == "__main__":
    unittest.main()
