"""Bài kiểm 0.12.5 T125-00 (QĐ448 TC_thumuc, Quychuan điểm 23): tên thư mục dài trong 02 menu – ô lọc "Tất cả ▾" (p14MoLoc)
và menu con "Chuyển vào thư mục ▸" (p14HtmlCon) – cắt "…" trong khung, tên đủ ở title + aria-label. Chỉ thêm luật cho chữ trong
mục của .ht-menu; lớp .tha-muc dùng chung không đổi. 0 chữ mới. 0 CLI thật, 0 mạng.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
TEN_DAI = 'Thư mục kế hoạch kinh doanh quý 4 năm 2026 <b>&"'


def ham(js, ten):
    i = js.index("function " + ten + "(")
    return js[i:js.index("\nfunction ", i + 1)]


class TenThuMucDai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (GD / "app.js").read_text(encoding="utf-8")
        cls.html = (GD / "index.html").read_text(encoding="utf-8")

    def test_css_cat_trong_menu(self):
        self.assertIn(".ht-menu .tha-muc[title]>span{min-width:0;overflow:hidden;text-overflow:ellipsis}.ht-menu .tha-muc[title]>svg{flex:none}", self.html)
        self.assertIn(".tha-muc{display:flex;gap:10px;align-items:center;width:100%;padding:9px 10px;border-radius:8px;text-align:left;font-size:14px}", self.html)
        self.assertIn(".ht-menu{width:210px;padding:6px}", self.html)
        # QA 5e47479: quy tắc cắt chỉ áp mục có title (tên thư mục) – mục "Chuyển vào thư mục ▸", menu kho, bộ não không bị co
        self.assertNotIn(".ht-menu .tha-muc>span{", self.html)
        self.assertNotIn("title", self.app.split("const khnMuc = ", 1)[1].split("\n", 1)[0])

    def test_title_aria_hai_menu(self):
        loc = ham(self.app, "p14MoLoc")
        self.assertIn("'\" title=\"' + esc(chu) + '\" aria-label=\"' + esc(chu) + '\">'", loc)
        con = ham(self.app, "p14HtmlCon")
        self.assertIn("' title=\"' + esc(n.ten) + '\" aria-label=\"' + esc(n.ten) + '\"'", con)

    @unittest.skipUnless(shutil.which("node"), "cần node")
    def test_html_menu_con_ten_dai(self):
        ma = ham(self.app, "p14HtmlCon")
        chay = ("const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');"
                "const icoMau = () => '<svg></svg>'; const ICON = new Proxy({}, {get: () => '<svg></svg>'});"
                "const CHU_TC = {'3': ['', 'Chuyển vào thư mục ▸'], '2': ['Tất cả', '', 'Tạo thư mục'], chua_xep: 'Chưa xếp'};"
                "const D = {nhom: [{id: 'n1', ten: " + json.dumps(TEN_DAI) + "}]};" + ma
                + "\nconsole.log(p14HtmlCon({id: 'c1', nhom_id: 'n1'}));")
        kq = subprocess.run(["node", "-e", chay], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(kq.returncode, 0, kq.stderr)
        e = 'Thư mục kế hoạch kinh doanh quý 4 năm 2026 &lt;b&gt;&amp;&quot;'
        self.assertIn('title="' + e + '" aria-label="' + e + '"', kq.stdout)
        self.assertIn('<span>' + e + '</span>', kq.stdout)
        self.assertNotIn("<b>", kq.stdout)


if __name__ == "__main__":
    unittest.main()
