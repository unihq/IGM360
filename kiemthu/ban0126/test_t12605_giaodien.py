"""0.12.6 T126-05 – thanh trái: icon nhóm TRÒ CHUYỆN + đường kẻ chân khối logo (QĐ869, QĐ870 "A. Thon trơn").

Đo trên máy thử 8363 (CTO 13/12/2026): tâm đường kẻ trùng tâm đường kẻ khối đầu màn (lệch 0 px ở màn 03, 06, 07, 08, Bộ não, 09;
mở và thu gọn), dài 160 cách mỗi mép 44, thu gọn 40; chân chữ "Quản trị vận hành 360" cách 08 px; điện thoại ẩn. Bài này giữ mã.
"""
import json
import pathlib
import re
import subprocess
import unittest

GD = pathlib.Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
APP = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
HTML = (GD / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")


def luat(chon):
    m = re.search(re.escape(chon) + r"\{([^}]*)\}", HTML)
    return m.group(1) if m else ""


class KiemThanhTrai(unittest.TestCase):
    def test_icon_tro_chuyen(self):
        a = APP
        ma = ((GD / "icon.js").read_text(encoding="utf-8") + "\n"   # hình message-square thật (cỡ gốc 18) – phải đổi về 16
              + a[a.index("const svgLucide = "):a.index(";\n", a.index("const svgLucide = ")) + 2]
              + a[a.index("const NHOM_IC = "):a.index(";\n", a.index("const icoNhomGhim = ")) + 2])
        r = subprocess.run(["node", "-"], input=ma + "\nconsole.log(JSON.stringify([icoNhomGhim('TRÒ CHUYỆN'), icoNhomGhim('QUẢN TRỊ TMĐT'), icoNhom('TRÒ CHUYỆN')]));",
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        h, khac, cu = json.loads(r.stdout)
        for x in ('lucide-message-square', 'width="16"', 'height="16"', "color:currentColor", 'class="nhom-ic'):
            self.assertIn(x, h)
        self.assertEqual((khac, cu), ("", ""))   # 04 nhóm giữ bộ A QĐ674; icoNhom cũ không đổi
        self.assertIn("if (!b.querySelector('.nhom-ic')) b.insertAdjacentHTML('afterbegin', icoNhomGhim(ten));", a)

    def test_duong_ke_css(self):
        k = luat(".logo-ke")
        for x in ("position:absolute", "left:50%", "translateX(-50%)", "width:160px", "height:3px", "background:var(--chu)",
                  "clip-path:polygon(0 50%,50% 0,100% 50%,50% 100%)", "pointer-events:none"):
            self.assertIn(x, k)
        self.assertIn("width:40px", luat("#app.thu:not(.mb) .logo-ke"))
        self.assertIn("display:none", luat(".mb .logo-ke"))
        lg = luat("#app:not(.mb) nav.menu .logo")
        for x in ("position:relative", "margin-top:-5px", "margin-bottom:5px", "height:50px"):
            self.assertIn(x, lg)

    def test_do_vi_tri_theo_dau_man(self):
        ham = APP[APP.index("function datKeLogo() {"):APP.index("\n}\n", APP.index("function datKeLogo() {"))]
        for x in ("'#dau-man, #p08 .tc-dau'", "borderBottomWidth", "if (S.xem === 'mb') { k.hidden = true; return; }", "- 1.5"):
            self.assertIn(x, ham)
        self.assertIn("  datKeLogo();   // 0.12.6 T126-05", APP)
        self.assertIn("addEventListener('resize', () => datKeLogo());", APP)

    def test_datkelogo_chay_khi_khong_co_logo(self):   # ve() trong bài giả DOM cũ: không có logo thì thoát, không lỗi
        ham = APP[APP.index("function datKeLogo() {"):APP.index("\n}\n", APP.index("function datKeLogo() {")) + 2]
        r = subprocess.run(["node", "-e", "const $ = () => null; const S = {xem: 'dt'};\n" + ham + "\ndatKeLogo(); console.log('ok');"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "ok"), r.stderr)


if __name__ == "__main__":
    unittest.main()
