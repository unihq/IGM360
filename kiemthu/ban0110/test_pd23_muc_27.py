"""Bài kiểm 0.11.0 P7 – PD23: mục "Kỹ năng, quy tắc" (màn 27) ở nhóm NĂNG LỰC thanh trái + ô lưới điện thoại + trang #p27.

QĐ635 (mục riêng NĂNG LỰC, KHÔNG thêm ngăn Cài đặt), QĐ638 (tên), QĐ640 (00) (dòng phụ), QĐ643 (icon – 01 icon 01 nghĩa,
Quychuan 5.14). Bảng chữ Bangdulieu_Manhinh_GD2 màn 27 dòng 100, 102, 103, 110; bản vẽ 17.Kynang_Chodat/Chodat_C_*.
"""
import json
import re
import unittest

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc, khoi_kn  # noqa: F401
import subprocess
import tempfile
from pathlib import Path

TEN = "Kỹ năng, quy tắc"                                       # QĐ638
DONG_PHU = "Cách làm viết sẵn và quy tắc chung cho AI"          # QĐ640 (00)


def thanh_trai(html):
    """Mã trang các mục thanh trái máy tính theo thứ tự (khối nav.menu)."""
    i = html.index('<nav class="menu"')
    nav = html[i:html.index("</nav>", i)]
    return nav, re.findall(r'<button class="muc[^"]*" data-trang="(\d\d)"', nav)


def nhom(khoi, ten, sau):
    """Đoạn của 01 nhóm (từ tiêu đề `ten` tới tiêu đề kế `sau`)."""
    i = khoi.index(ten)
    return khoi[i:khoi.index(sau, i)]


def icon_js(dong):
    s = doc("icon.js").split("\n")[dong]
    return json.loads(s[s.index("=") + 1:-1])


class KiemPD23(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html, cls.js = doc("index.html"), doc("app.js")

    def test_pd23_muc_27(self):
        nav, ds = thanh_trai(self.html)
        nl = nhom(nav, '<div class="nhom">NĂNG LỰC</div>', '<div class="nhom">KẾT NỐI</div>')
        self.assertEqual(re.findall(r'data-trang="(\d\d)"', nl), ["10", "27", "14"])        # QĐ635: Giám sát AI → 27 → Công cụ
        self.assertEqual(ds.count("27"), 1)
        m = re.search(r'<button class="muc" data-trang="27" title="([^"]*)"><svg[^>]*class="lucide lucide-([a-z-]+)"', nav)
        self.assertEqual(m.groups(), (TEN, "graduation-cap"))                                # QĐ643
        self.assertIn('<span>' + TEN + '</span></button><button class="muc" data-trang="14"', nav)
        # ô lưới điện thoại: nhóm NĂNG LỰC cùng thứ tự
        mb = nhom(self.html, '<div class="nhom-mb">NĂNG LỰC</div>', '<div class="nhom-mb">KẾT NỐI</div>')
        self.assertEqual(re.findall(r'<button class="o-mb" data-trang="(\d\d)"', mb), ["10", "27", "14"])
        self.assertRegex(mb, r'data-trang="27"><svg[^>]*class="lucide lucide-graduation-cap"[\s\S]*?<span>' + TEN + '</span></button>')
        # tên màn (icon.js TEN, ICO – dùng ở thanh trên điện thoại); khóa đúng thứ tự nhóm
        ten = icon_js(1)
        self.assertEqual(ten["27"], TEN)
        k = list(ten)
        self.assertEqual(k[k.index("10"):k.index("10") + 3], ["10", "27", "14"])
        self.assertIn('class="lucide lucide-graduation-cap"', icon_js(2)["27"])
        # trang #p27: khung trang có sẵn (đầu trang icon + tiêu đề + dòng phụ – ghim từng ký tự) + khối thẻ
        i = self.html.index('<div class="trang" id="p27" hidden>')
        p = self.html[i:self.html.index('<div class="trang" id="p15"', i)]
        self.assertIn('<div class="t20 b7">' + TEN + '</div><div class="phu t13">' + DONG_PHU + '</div>', p)
        self.assertEqual(DONG_PHU, "Cách làm viết sẵn và quy tắc chung cho AI")
        self.assertIn('<section class="the kn-khoi" id="kn-khoi"', p)
        self.assertIn('<input type="file" id="kn-tep"', p)
        # định tuyến: bấm mục data-trang="27" → napKynang()
        self.assertIn("if (d.trang === '27') napKynang();", self.js)
        self.assertIn("async function napKynang()", khoi_kn(self.js))

    def test_pd23_caidat_giu_07_ngan(self):   # T9 QA (3), QĐ635: KHÔNG thêm ngăn "Kỹ năng và quy tắc" / "Trợ lý AI" vào Cài đặt
        m = re.search(r"const NGAN_CD = \[(.*?)\];", self.js, re.S)
        ngan = re.findall(r"\['(\w+)', '[\w-]+', '([^']*)'\]", m.group(1))
        self.assertEqual(len(ngan), 9)                                                       # 07 ngăn 0.10.0 + Linh vật T10-01 (CPO TRA-HOI-T1001 (3)) + Giọng nói T10-10b (bản vẽ QĐ694 lv_cd.js 85)
        for x in ("Kỹ năng", "Trợ lý AI", "quy tắc"):
            self.assertFalse(any(x in t for _, t in ngan), x)

    def test_pd23_icon_mot_nghia(self):   # T9 QA (2), QĐ643, Quychuan 5.14 – 01 icon 01 nghĩa
        kn = khoi_kn(self.js)
        # P21 T4-08 (QĐ711, QĐ643): thẻ đề xuất kỹ năng trong cuộc (khối DXK) dùng graduation-cap ở đầu thẻ – cùng nghĩa
        # "kỹ năng" (Danhsach_Chu_Tam_0110 mục 1g dòng K02); đúng 01 chỗ, scroll-text / hard-drive-upload không dùng
        dxk = self.js[self.js.index("// <DXK>"):self.js.index("// </DXK>")]
        self.assertEqual(dxk.count("'graduation-cap'"), 1)
        self.assertIn("icoMau(ICON['graduation-cap'], 'var(--xanh-chu)', 20)", dxk)
        for ic in ("scroll-text", "hard-drive-upload"):
            self.assertNotIn("'" + ic + "'", dxk, ic)
        # QĐ851 + CPO 12/12 (QĐ643 01 icon 01 nghĩa): bảng chọn icon thư mục có graduation-cap, tên lọc "Kỹ năng" – cùng nghĩa, đúng 01 chỗ
        a = self.js.index("const M6_ICON = ["); m6 = self.js[a:self.js.index("];", a) + 2]
        self.assertEqual(m6.count("'graduation-cap'"), 1)
        self.assertIn("['graduation-cap', 'Kỹ năng']", m6)
        # QĐ842 + quy chuẩn giao diện mục 5.17 (CPO HOI-T12412-5): scroll-text thêm nghĩa thẻ "Hướng dẫn" của thư mục trò chuyện (M9) – cùng
        # họ "quy tắc, hướng dẫn" với dòng 340 (QĐ643), đúng 01 chỗ
        m9 = "t('hd', 'scroll-text', CHU_M9.hd)"
        self.assertEqual(self.js.count(m9), 1)
        ngoai = self.js.replace(kn, "").replace(dxk, "").replace(m6, "").replace(m9, "")
        # index.html: graduation-cap đúng 03 chỗ – mục thanh trái, ô điện thoại, đầu trang #p27
        self.assertEqual(self.html.count("lucide-graduation-cap"), 3)
        for c in ('data-trang="27" title="' + TEN + '"><svg', 'data-trang="27"><svg', '<div class="trang" id="p27" hidden><div class="dau-trang"><div class="ico-tron"><svg'):
            i = self.html.index(c)
            self.assertIn("lucide-graduation-cap", self.html[i:i + 260], c)
        for ic in ("scroll-text", "hard-drive-upload"):
            self.assertNotIn("lucide-" + ic, self.html, ic)
        # app.js: 03 icon chỉ dùng trong khối KYNANG, đúng chỗ QĐ643
        for ic in ("graduation-cap", "scroll-text", "hard-drive-upload"):
            self.assertNotIn("'" + ic + "'", ngoai, ic)
        self.assertEqual(kn.count("'graduation-cap'"), 2)   # đầu khối (đầu trang) + dòng mỗi kỹ năng
        self.assertIn("knIc(x.kieu === 'kynang' ? 'graduation-cap' : 'scroll-text', 'var(--phu)', 16)", kn)   # dòng kỹ năng / dòng quy tắc
        self.assertEqual(kn.count("'scroll-text'"), 2)      # dòng quy tắc (bộ quy tắc chung, phụ lục, bản nền) + dòng "Chưa có"
        self.assertEqual(kn.count("'hard-drive-upload'"), 1)   # nút "Tải tệp lên"
        self.assertIn("data-kn-tai>' + knIc('hard-drive-upload'", kn)
        # nút quay lại chevron-left có nhãn đọc
        self.assertIn('<button type="button" class="kn-lui" data-kn-lui aria-label="Quay lại">\' + knIc(\'chevron-left\'', kn)
        # icon.js có đủ nét Lucide 03 icon (graduation-cap, chevron-left có sẵn – grep 29/11)
        ico = icon_js(3)
        for ic in ("graduation-cap", "scroll-text", "hard-drive-upload", "chevron-left", "file-down"):
            self.assertIn('class="lucide lucide-' + ic + '"', ico.get(ic, ""), ic)

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd23_cuon_muc_giua(self):   # 1024 × 768: mục đang chọn ngoài vùng nhìn khối giữa thanh trái → cuộn vào giữa, 01 lần mỗi lần đổi trang
        self.assertIn("  cuonMucChon();   // 0.11.0 PD23", self.js)
        i = self.js.index("function cuonMucChon() {")
        ham = self.js[i:self.js.index("\n}\n", i) + 2]
        ma = ("const S = {xem: 'dt', trang: '27'}; let mTop = 600;\n"
              "const g = {scrollTop: 0, getBoundingClientRect: () => ({top: 100, bottom: 400, height: 300}),\n"
              "  querySelector: q => q === '[data-trang=\"' + S.trang + '\"]' ? m : null};\n"
              "const m = {offsetParent: {}, getBoundingClientRect: () => ({top: mTop - g.scrollTop, bottom: mTop - g.scrollTop + 40, height: 40})};\n"
              "const $ = q => q === 'nav.menu .menu-giua' ? g : null;\n" + ham + "\n"
              "const kq = []; cuonMucChon(); kq.push(g.scrollTop); cuonMucChon(); kq.push(g.scrollTop);\n"
              "S.trang = '10'; m.offsetParent = {}; mTop = 200; g.scrollTop = 0; cuonMucChon(); kq.push(g.scrollTop);\n"
              "S.trang = '27'; S.xem = 'mb'; mTop = 600; cuonMucChon(); kq.push(g.scrollTop);\n"
              "console.log(JSON.stringify(kq));")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "c.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        # tâm mục 620 → tâm khối 250: cuộn 370; gọi lại cùng trang: giữ; mục đang thấy: không cuộn; điện thoại: không cuộn
        self.assertEqual(json.loads(r.stdout), [370, 370, 0, 0])


if __name__ == "__main__":
    unittest.main()
