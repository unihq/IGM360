"""Bài kiểm 0.11.0 P16 T7-06 – PD57 cuộn vùng tin (BV #13; bản vẽ đã duyệt 68.Banve_Trochuyen_0110 TC_xuong, TC_xuong_moi;
Quychuan 5.20, CDO 5.399 điểm i; chữ CHU_TC '9'; Phieudung_0110 PD57; Tasklist cụm ⑦ T7-06).

Chạy khối `// <CUON>` thật bằng node với vùng cuộn giả: theo đáy khi cách đáy ≤ 90 px (trước 40), rời đáy thì 0 kéo xuống + nút tròn,
có nội dung mới khi đang đọc phía trên → "Tin mới", về đáy → ẩn; mép nhạt 16 px chỉ khi còn nội dung phía đó; ResizeObserver giữ đáy
khi đang theo; 1024 giữ trần cột hội thoại 280; đợt này 0 dải 36 px.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node


def khoi(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


GIA = r"""
class Lop { constructor() { this.s = new Set(); } toggle(k, b) { if (b) this.s.add(k); else this.s.delete(k); } contains(k) { return this.s.has(k); } }
const vung = (sh, ch, st) => ({scrollHeight: sh, clientHeight: ch, _t: st || 0, classList: new Lop(),
  get scrollTop() { return this._t; }, set scrollTop(v) { this._t = Math.max(0, Math.min(v, this.scrollHeight - this.clientHeight)); }});
const nut = {hidden: true, innerHTML: '', classList: new Lop(), nhan: '', setAttribute(k, v) { if (k === 'aria-label') this.nhan = v; }};
const trang = vung(900, 900, 0), than = vung(2000, 600, 1400), day = {};
const document = {scrollingElement: trang, documentElement: trang, nghe: null, addEventListener(k, f) { if (k === 'scroll') this.nghe = f; }};
const PHAN = {'#tc-xuong': nut, '.tc-than': than, '.tc-day': day};
const $ = s => PHAN[s] || null;
const S = {xem: 'mt'};
let RO_GOI = null; const RO_XEM = [];
class ResizeObserver { constructor(f) { RO_GOI = f; } observe(e) { RO_XEM.push(e); } }
const P14 = {dangTin: false};
const vungCuon = () => { const c = $('.tc-than'); if (c && c.scrollHeight > c.clientHeight) return c; return document.scrollingElement; };
const cuon = st => { than.scrollTop = st; document.nghe({target: than}); };
const dang = () => ({an: nut.hidden, moi: nut.classList.contains('moi'), nhan: nut.nhan, top: than.scrollTop,
  chu: nut.innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ''), mui: /<svg/.test(nut.innerHTML)});
"""


def chay(ma_sau: str):
    js = kn_node.doc("app.js")
    ma = (kn_node.doc("icon.js") + "\n" + GIA + kn_node.dau_app(js)
          + "ICON['arrow-down'] = ICON['arrow-down'] || '<svg></svg>';\n"
          + khoi(js, "// <CUON> ", "// </CUON>") + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "cuon.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD57Cuon(unittest.TestCase):
    def test_pd57_cuon(self):
        """≤ 90 px theo đáy; 120 px không kéo, hiện nút tròn "Tin mới nhất"; nội dung mới → "Tin mới"; về đáy → ẩn; bấm → về đáy."""
        kq = chay(r"""
const ra = [];
cuon(1400 - 80); than.scrollHeight = 2300; cuonDay(); ra.push(dang());     // 0: cách đáy 80 → theo, kéo xuống đáy (1700)
cuon(1700 - 120); ra.push(dang());                                         // 1: cách đáy 120 → không theo: nút tròn
than.scrollHeight = 2600; cuonDay(); ra.push(dang());                       // 2: chữ mới khi đang đọc phía trên → giữ chỗ, "Tin mới"
cuon(2000 - 90); ra.push(dang());                                          // 3: cuộn tay tới cách đáy 90 → theo lại, ẩn, bỏ "Tin mới"
than.scrollHeight = 2700; cuonDay(); ra.push(dang());                       // 4: đang theo → xuống đáy (2100)
cuon(500); cuonMoi(); ra.push(dang());                                      // 5: câu trả lời xong khi đang đọc phía trên → "Tin mới"
cuonDay(true); ra.push(dang());                                            // 6: bấm nút / gửi tin → về đáy, ẩn
cuonMoi(); ra.push(dang());                                                // 7: đang theo đáy thì cuonMoi không hiện gì
cuon(100); cuonSau(true); ra.push(dang());                                  // 8: vẽ lại cả cuộc nhưng giữ chỗ (tải tin cũ) → không "Tin mới"
cuonSau(false); ra.push(dang());                                           // 9: vẽ lại cả cuộc (mở cuộc) → đáy
document.nghe({target: {}}); ra.push(dang());                              // 10: sự kiện cuộn của vùng khác → bỏ qua
console.log(JSON.stringify(ra));
""")
        self.assertEqual((kq[0]["top"], kq[0]["an"]), (1700, True))
        self.assertEqual((kq[1]["an"], kq[1]["moi"], kq[1]["nhan"], kq[1]["chu"], kq[1]["mui"]), (False, False, "Tin mới nhất", "", True))
        self.assertEqual((kq[2]["top"], kq[2]["an"], kq[2]["moi"], kq[2]["nhan"], kq[2]["chu"]), (1580, False, True, "Tin mới", "Tin mới"))
        self.assertEqual((kq[3]["an"], kq[3]["moi"]), (True, False))
        self.assertEqual((kq[4]["top"], kq[4]["an"]), (2100, True))
        self.assertEqual((kq[5]["top"], kq[5]["moi"], kq[5]["an"]), (500, True, False))
        self.assertEqual((kq[6]["top"], kq[6]["an"], kq[6]["moi"]), (2100, True, False))
        self.assertEqual((kq[7]["an"], kq[7]["moi"]), (True, False))
        self.assertEqual((kq[8]["top"], kq[8]["moi"], kq[8]["an"]), (100, False, False))
        self.assertEqual((kq[9]["top"], kq[9]["an"]), (2100, True))
        self.assertEqual(kq[10], kq[9])

    def test_pd57_giu_day_khi_khung_doi_co(self):
        """ResizeObserver theo dõi khung tin + khối ô nhập; đang theo → giữ đáy; đã rời đáy hoặc đang tải tin cũ → không kéo."""
        kq = chay(r"""
const ra = [];
cuonDay(true); ra.push(RO_XEM.length);                                     // 0: gắn 01 lần, 02 phần tử
cuonDay(); ra.push(RO_XEM.length);                                         // 1: không gắn lại
than.clientHeight = 500; RO_GOI(); ra.push(than.scrollTop);                 // 2: ô nhập cao lên, khung thấp đi → giữ đáy 1500
cuon(800); than.clientHeight = 400; RO_GOI(); ra.push(than.scrollTop);      // 3: đã rời đáy → giữ chỗ 800
cuon(1600); P14.dangTin = true; than.clientHeight = 300; RO_GOI(); ra.push(than.scrollTop);   // 4: đang tải tin cũ → không kéo
console.log(JSON.stringify(ra));
""")
        self.assertEqual(kq, [2, 2, 1500, 800, 1600])

    def test_pd57_mep_nhat(self):
        """Mép đầu khi đã cuộn > 1 px; mép đáy khi chưa tới cuối (> 1 px); không cuộn riêng → 0 mép."""
        kq = chay(r"""
const ra = [], m = () => [than.classList.contains('mep-tren'), than.classList.contains('mep-duoi')];
cuon(0); ra.push(m());                                                     // 0: đầu
cuon(700); ra.push(m());                                                   // 1: giữa
cuon(1399); ra.push(m());                                                  // 2: cách đáy 1 px → coi như tới đáy
than.scrollHeight = 600; cuonMep(); ra.push(m());                           // 3: nội dung ngắn, không cuộn riêng
console.log(JSON.stringify(ra));
""")
        self.assertEqual(kq, [[False, True], [True, True], [True, False], [False, False]])

    def test_pd57_noi_goi(self):
        """Nơi gọi: chữ chạy (veChay), xong lượt, vẽ lại cả cuộc, gửi tin, mở cuộc đang chạy, nút bấm; ngưỡng 90; chữ đã duyệt."""
        js = kn_node.doc("app.js")
        cuon = khoi(js, "// <CUON> ", "// </CUON>")
        self.assertIn("const CUON_GAN = 90, CHU_CUON = {nhan: 'Tin mới nhất', moi: 'Tin mới'};", cuon)
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be;", cuon)
        ve = khoi(js, "function veChay() {", "\n// PD08")
        self.assertEqual(ve.count("if (typeof cuonDay === 'function') cuonDay(); else"), 2)
        self.assertIn("if (typeof cuonSau === 'function') cuonSau(giu); }", js)
        self.assertIn("if (!day && typeof cuonMoi === 'function') cuonMoi();", js)
        gui = khoi(js, "async function guiTin(chu) {", "\n}\n")
        self.assertIn("if (typeof cuonDay === 'function') cuonDay(true);", gui)
        self.assertIn("if ('cuonDay' in d) { cuonDay(true); return; }", js)
        html = kn_node.doc("index.html")
        self.assertIn('<div class="tc-day"><button type="button" class="tc-xuong" id="tc-xuong" data-cuon-day hidden></button>', html)

    def test_pd57_kich_thuoc_nut(self):
        """Bản vẽ TC_xuong: tròn 40 (điện thoại 44); "Tin mới" cao 36 bo 18 chữ 13 --xanh-chu; nền --khoi viền --ke."""
        html = kn_node.doc("index.html")
        css = khoi(html, "/* 0.11.0 P16 T7-06", "/* het T7-06 */")
        self.assertIn("width:40px;height:40px;padding:0;border-radius:20px;background:var(--khoi);border:1px solid var(--ke);", css)
        self.assertIn(".tc-xuong.moi{width:auto;height:36px;padding:0 14px;border-radius:18px;font-size:13px;color:var(--xanh-chu)}", css)
        self.assertIn(".mb .tc-xuong{width:44px;height:44px;border-radius:22px;bottom:calc(100% + 22px)}", css)
        # CDO SOAT-T706-GD-KQ (1): đáy nút cách mép trên khung ô nhập 30 px mọi khổ (ảnh duyệt TC_xuong_1440_sang 30 px);
        # máy tính .tc-nhap sát mép .tc-day; điện thoại thanh có đệm trên 8 px nên 30 - 8 = 22 tính từ mép trong .tc-day
        self.assertIn("bottom:calc(100% + 30px)", css)
        self.assertIn("padding:8px 0 4px", re.search(r"\.mb #p08 \.tc-day\{[^}]*\}", html).group(0))
        self.assertIsNone(re.search(r"#[0-9A-Fa-f]{3,6}\b|--[a-z0-9-]+\s*:", css))   # 0 mã màu, 0 biến mới

    def test_pd57_khong_dai(self):
        """Dải chỉ ở đúng 02 quy tắc dải T10-02 (QĐ456 máy tính 36 px, QĐ766 điện thoại 38 px); mọi quy tắc .tc-than, .tc-day
        khác 0 lùi 36 / 38 px; lề 0.10.1 giữ nguyên. (Đợt PD57 trước khi có dải: 0 dải – CPO TRA-HOI-T1002-BAICU-2.)"""
        html = kn_node.doc("index.html")
        luat = [m.group(0) for m in re.finditer(r"[^{}]*\.tc-(?:than|day)[^{}]*\{[^}]*\}", html)]
        self.assertTrue(luat)
        dai = [x for x in luat if "36px" in x or "38px" in x]
        self.assertEqual(len(dai), 2, dai)
        self.assertTrue(dai[0].endswith("\n#app:not(.mb) #p08 .tc-than,#app:not(.mb) #p08 .tc-day{margin-right:36px;width:auto;align-self:stretch}"), dai[0][-200:])
        self.assertEqual(dai[1], "\n.mb #p08 .tc-than,.mb #p08 .tc-day{margin-right:38px;width:auto;align-self:stretch}")
        self.assertIn("#app:not(.mb) #p08 .tc-than{flex:1;min-height:0;overflow-y:auto;max-width:none;margin:0;"
                      "padding:24px max(24px,calc((100% - 860px)/2))}", html)
        self.assertIn(".mb #p08 .tc-day{position:sticky;bottom:var(--cao-tab,0px);z-index:30;background:var(--khoi);"
                      "border-top:1px solid var(--ke);padding:8px 0 4px}", html)

    def test_pd57_tran_1024(self):
        """1024: trần cột hội thoại 244 (T10-02, QĐ456 dải 36 px; trước đó 280 theo QĐ672, QĐ686, F15): khung 768 → tranCot 244."""
        js = kn_node.doc("app.js")
        ma = khoi(js, "const KHOA_COT = ", "\nconst docCot = ")[:-len("\nconst docCot = ")]
        self.assertIn("const kepCot = ", ma)
        ma += "\nconsole.log(JSON.stringify([tranCot(768), kepCot(420, 768), kepCot(260, 768)]));"
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "cot.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [244, 244, 244])   # T10-02 (QĐ456, CPO TRA-HOI-T1002-BAICU-2): 280 → 244, 260 kẹp về trần 244


if __name__ == "__main__":
    unittest.main()
