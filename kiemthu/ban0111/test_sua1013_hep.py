"""Bài kiểm 0.11.1 SUA-T1013 (phần 2): bảng loại việc màn Mô hình AI – khổ 1024 không ngắt giữa cụm, khổ 900 / 768 thành thẻ.

Căn cứ: CPO SUA-T1013 (2) ("không ngắt dòng giữa một cụm từ", QĐ678); CDO SUA-T1013 số đo t1013_suathu
(144.Soat_0111/1.Ket_Qua): (1) cột Loại việc / Mô hình qua cum() + CUM thêm 'đường D', 'Thứ tự dùng'; (2) lỗi mới khổ 900 / 768:
chip "Theo hãng" 110 px tràn cột Mức (900: 04 ô, 768: 10 ô) – bản vẽ A "0 tràn", QĐ678; tiền lệ QA C08 #ds-phien: bảng hẹp thành thẻ;
ngưỡng 679 px từ số đo CDO: cột Mức cần ≥ 122 px, bảng khổ 1024 rộng 696 px phải giữ bảng. QĐ681 (4): bài tự chặn.
Số đo trình duyệt thật: CDO đo lại trên commit.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

BANG_1024 = 696          # CDO: bề rộng bảng ở khổ 1024 (phải còn là bảng)
NGUONG_CDO = 679         # CDO: dưới mức này cột Mức < 122 px


def chay(js_them):
    js = kn_node.doc("app.js")
    i = js.index("const CUM = [")
    dau = js[i:js.index("// ---- Gọi máy chủ")] if js.index("// ---- Gọi máy chủ") > i else ""
    ma = kn_node.dau_app(js) + "\n" + js_them
    if "const CUM = [" not in kn_node.dau_app(js):
        ma = dau + "\n" + ma
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(kn_node.CO_NODE, "chưa có node")
class KiemCum(unittest.TestCase):
    def test_ten_loai_viec_khong_ngat_cum(self):
        kq = chay("console.log(JSON.stringify([cum('Trích văn bản (đường D)'), cum('Đề xuất ở mục Chờ duyệt'), cum('Thứ tự dùng')]));")
        self.assertIn("(đường&nbsp;D)", kq[0])
        self.assertIn("Chờ&nbsp;duyệt", kq[1])
        self.assertEqual(kq[2], "Thứ&nbsp;tự&nbsp;dùng")

    def test_cot_qua_cum(self):
        js = kn_node.doc("app.js")
        self.assertIn("CUM.push('đường D', 'Thứ tự dùng');", js)
        self.assertIn("<b class=\"rong-mb\">' + cum(v) + '</b>", js)                  # dòng Trò chuyện AI
        self.assertIn("(iVn ? '<span>' + cum(v) + '</span>' : cum(v))", js)            # dòng khác
        self.assertIn("16) + cum(CHU_TTD.M01) + '</span>'", js)
        i = js.index("function veMoHinh() {")
        self.assertNotIn("esc(v)", js[i:js.index("\n}\n", i)])


class KiemThe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix = kn_node.doc("index.html")
        cls.js = kn_node.doc("app.js")

    def test_container_theo_bang(self):
        self.assertIn("#ds-mohinh{overflow:visible;container-type:inline-size}", self.ix)   # gộp vào luật cũ (G01)
        m = re.search(r"@container \(max-width: (\d+)px\)\{(#ds-mohinh [^@]*?)\}\}", self.ix)
        self.assertIsNotNone(m)
        n = int(m.group(1))
        self.assertGreaterEqual(n, NGUONG_CDO)      # khổ 900 / 768: thành thẻ, 0 tràn
        self.assertLess(n, BANG_1024)               # khổ 1024: giữ bảng
        for x in ("#ds-mohinh .hang.tieu-de{display:none}", "#ds-mohinh .hang{grid-template-columns:1fr 1fr!important",
                  "#ds-mohinh .hang>[data-l]::before{content:attr(data-l);display:block", "#ds-mohinh .hang>.rong-mb{grid-column:1/-1}",
                  "#ds-mohinh .mdlv-o{position:static}", "#ds-mohinh .mdlv-khoa{padding:14px 16px}",
                  "#app #ds-mohinh .mdlv-o .muc-noi{left:16px;right:16px;width:auto;max-width:none}"):   # #app: thắng #app:not(.mb) .tc-noi (CDO SUA1013 (a))
            self.assertIn(x, m.group(2) + "}")

    @unittest.skipUnless(kn_node.CO_NODE, "chưa có node")
    def test_hop_dat_top_khi_the(self):   # mdlvSau: .mb hoặc hàng tiêu đề ẩn → đặt top; bảng thường → không
        i = self.js.index("function mdlvSau() {")
        ham = self.js[i:self.js.index("\nfunction mdlvVe()", i)]
        ma = (ham + """
const kq = [];
for (const [mb, an] of [[false, false], [false, true], [true, false]]) {
  const n = {style: {}, closest: () => hg, parentElement: {querySelector: () => c}};
  const hg = {getBoundingClientRect: () => ({top: 100})}, c = {getBoundingClientRect: () => ({bottom: 140})};
  const td = {display: an ? 'none' : 'grid'};
  globalThis.document = {querySelector: q => q === '#ds-mohinh .muc-noi' ? n : q === '#app' ? {classList: {contains: k => k === 'mb' && mb}} : q === '#ds-mohinh .hang.tieu-de' ? td : null};
  globalThis.getComputedStyle = e => ({display: e.display});
  mdlvSau(); kq.push(n.style['top'] || null); }
console.log(JSON.stringify(kq));
""")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual(json.loads(r.stdout), [None, "46px", "46px"])


if __name__ == "__main__":
    unittest.main()
