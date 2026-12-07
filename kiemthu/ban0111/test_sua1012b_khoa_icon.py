"""Bài kiểm 0.11.1 cụm 10 SUA-T1012b – ngăn Cài đặt › Giọng nói trống vì thiếu icon "mic" (CDO SOAT-0111-CDO-T1012b).

Căn cứ:
- QĐ694 bản vẽ lv_cd.js 92–94 (dòng Micro: icon "mic", nút Thử mic; khối báo micro bị chặn margin-left:42px) – QĐ678 bố cục thẳng hàng.
- QĐ681 (4): mỗi lỗi đã gặp thành 01 bài tự chặn – mọi khóa truyền vào icCg(...) / ICON[...] / ICON.x phải có trong ICON
  (icon.js hoặc dòng gán ICON... = trong app.js). Lỗi gốc: a9414f1 gọi icCg('mic'), ICON không có khóa "mic" → icoMau đọc
  undefined.replace → TypeError, cả ngăn Giọng nói không vẽ.
- Nét icon "mic" lấy đúng bản vẽ 125.Ve_Dot3/0.Bandung/nguon_dm/lc_lv.js (Lucide, giấy phép ISC).
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

NET_MIC = ['M12 19v3', 'M19 10v2a7 7 0 0 1-14 0v-2', '<rect x="9" y="2" width="6" height="13" rx="3" />']


def chay_node(js):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "chay.js"
        p.write_text(js, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return r.stdout


def khoa_icon_co(app):
    """Khóa có trong ICON: icon.js (chạy thật trong node) + mọi dòng gán ICON.x = / ICON['x'] = trong app.js."""
    co = set(chay_node(kn_node.doc("icon.js") + "\nconsole.log(JSON.stringify(Object.keys(ICON)));").strip()
             .strip("[]").replace('"', "").split(","))
    for m in re.finditer(r"ICON(?:\.([A-Za-z_]\w*)|\[\s*'([^']+)'\s*\])\s*=(?!=)", app):
        co.add(m.group(1) or m.group(2))
    return co


def khoa_icon_can(app):
    """Khóa chữ cố định truyền vào icCg(...) / ICON[...] / ICON.x. Bỏ: chuỗi so sánh (=== 'toi'), vế trước '||' (có đường lùi)."""
    can = {}
    for m in re.finditer(r"icCg\(([^()]*(?:\([^()]*\)[^()]*)*)\)", app):
        for q in re.finditer(r"(?<![=!]==\s)'([a-z0-9-]+)'", m.group(1)):
            can.setdefault(q.group(1), "icCg dòng %d" % (app.count("\n", 0, m.start()) + 1))
    for m in re.finditer(r"ICON(?:\[([^\]]*)\]|\.([A-Za-z_]\w*)\b)(?!\s*(?:\|\||=(?!=)))", app):
        ds = [q.group(1) for q in re.finditer(r"'([a-z0-9-]+)'", m.group(1))] if m.group(1) is not None else [m.group(2)]
        for k in ds:
            can.setdefault(k, "ICON dòng %d" % (app.count("\n", 0, m.start()) + 1))
    return can


@unittest.skipUnless(kn_node.CO_NODE, "chưa có node")
class KiemKhoaIcon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")

    def test_moi_khoa_icon_deu_co(self):
        """QĐ681 (4): khóa icon cố định nào cũng có trong ICON (bắt lỗi icCg('mic') của a9414f1)."""
        co, can = khoa_icon_co(self.app), khoa_icon_can(self.app)
        self.assertGreater(len(can), 50)
        self.assertIn("mic", can)
        thieu = {k: v for k, v in can.items() if k not in co}
        self.assertEqual(thieu, {})

    def test_bo_loc_bat_duoc_khoa_thieu(self):
        """Bài tự kiểm: chèn 01 icCg('khong-co-icon') thì bộ lọc phải báo thiếu."""
        app = self.app + "\nconst x = icCg('khong-co-icon') + icoMau(ICON['khong-co-2'], 'red', 16);\n"
        co, can = khoa_icon_co(app), khoa_icon_can(app)
        self.assertEqual({k for k in can if k not in co}, {"khong-co-icon", "khong-co-2"})

    def test_icon_mic_dung_ban_ve_va_ve_duoc(self):
        """ICON.mic = nét Lucide "mic" của bản vẽ; icCg('mic') và icoMau(ICON.mic) chạy thật không lỗi."""
        dong = [l for l in self.app.split("\n") if l.startswith("ICON.mic = ")]
        self.assertEqual(len(dong), 1)
        i = self.app.index("const svgLucide = ")
        svg = self.app[i:self.app.index("'</svg>';", i) + len("'</svg>';")]
        ic = next(l for l in self.app.split("\n") if l.startswith("const icCg = "))
        js = (kn_node.doc("icon.js") + "\n" + kn_node.dau_app(self.app) + svg + "\n" + dong[0] + "\n" + ic
              + "\nconsole.log(JSON.stringify([icCg('mic'), icoMau(ICON.mic, 'var(--dat)', 16)]));")
        a, b = __import__("json").loads(chay_node(js))
        for x in (a, b):
            self.assertIn("lucide-mic", x)
            for n in NET_MIC:
                self.assertIn(n if n.startswith("<") else '<path d="%s" />' % n, x)
        self.assertIn('class="cg-ic"', a)


class KiemLeBaoMic(unittest.TestCase):
    def test_bao_micro_thang_cot_chu(self):
        """QĐ694 lv_cd.js 94 + QĐ678: khối báo micro bị chặn lùi 42 px (icon 30 px + khe 12 px) cho thẳng cột chữ."""
        html = kn_node.doc("index.html")
        self.assertIn("#ngan-giongnoi .lv-bao{flex-basis:100%;margin-left:42px}", html)
        self.assertIn(".cg-ic{width:30px;", html)
        self.assertIn(".cg-d{display:flex;align-items:center;flex-wrap:wrap;gap:8px 12px;", html)


if __name__ == "__main__":
    unittest.main()
