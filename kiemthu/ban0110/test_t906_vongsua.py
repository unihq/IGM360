"""Bài kiểm 0.11.0 P18 T9-06 – vòng sửa (CDO 121.Sansang_T906, tiêu chí T906-1…3).

- T906-1 (HC-P18-1): đổi sang cuộc khác / bấm "Trò chuyện mới" → hộp báo (#tb-msg) đang hiện của cuộc cũ ẩn; tải lại cùng cuộc giữ
  như cũ (QĐ419, QĐ667). Vị trí hộp báo trong cùng cuộc không đổi (HC-P18-6 chờ anh).
- T906-2 (HC-P18-2, QĐ677): màn danh sách hội thoại điện thoại (#p08.ds-mb) khóa khung như T9-04 – .kh = cửa sổ − thanh tab,
  #ds-ht cuộn trong khối, cuộn trang 0.
- T906-3 (HC-P17-12, WCAG 2.4.7): ô "Tìm cuộc trò chuyện cũ" có tiêu điểm – viền --xanh-chu + vòng 3 px như .mh-tim:focus-within (T9-05),
  khung không đổi cỡ (CPO SANSANG-T906, tiền lệ HOI-T905-BONG).
Số đo phần tử thật: kichban_cto/do_t906 (Edge 1440 / 1024 / 390 / 360 / 414 × Sáng / Tối) – bài này giữ hợp đồng.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node


def khoi_t906(html):
    i = html.index("/* 0.11.0 P18 T9-06 ")
    return html[i:html.index("/* het T9-06 */", i)]


def luat(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2).strip()) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


K = "body.dien-thoai #app.mb .kh:has(#p08.ds-mb:not([hidden]))"


class KiemT906(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = kn_node.doc("index.html")
        cls.app = kn_node.doc("app.js")
        cls.ds = dict(luat(khoi_t906(cls.html)))

    # ---- T906-1
    def test_doi_cuoc_an_hop_bao(self):
        i = self.app.index("async function moHt(id) {")
        doan = self.app[i:self.app.index("const d = await api('/trochuyen/' + encodeURIComponent(id));", i)]
        self.assertIn("if (D.htId !== id) baoBoCuoc();", doan)   # so trước khi D.htId đổi → cùng cuộc giữ hộp báo

    def test_tro_chuyen_moi_an_hop_bao(self):
        self.assertIn("else if ('tcMoi' in d) { boLuot(); baoBoCuoc(); dongXem();", self.app)

    def test_ham_bo_cuoc_chi_an_hop_bao(self):
        i = self.app.index("function baoBoCuoc() {")
        than = self.app[i:self.app.index("\n}\n", i)]
        self.assertIn("clearTimeout(bao.h); e.hidden = true;", than)
        for cam in ("innerHTML", "textContent", "style", "bao("):
            self.assertNotIn(cam, than.replace("clearTimeout(bao.h)", ""))

    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_ham_bo_cuoc_chay_that(self):
        i = self.app.index("function baoBoCuoc() {")
        ham = self.app[i:self.app.index("\n}\n", i) + 2]
        ma = ("const e = {hidden: false}; let xoa = 0; const bao = () => {}; bao.h = 7;\n"
              "const clearTimeout = h => { if (h === 7) xoa++; };\n"
              "let document = {querySelector: s => s === '#tb-msg' ? e : null};\n" + ham +
              "baoBoCuoc(); const a = {an: e.hidden, xoa};\n"
              "document = {querySelector: () => null}; baoBoCuoc();\n"
              "console.log(JSON.stringify(a));\n")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        self.assertEqual(json.loads(r.stdout), {"an": True, "xoa": 1})

    # ---- T906-2
    def test_khoa_khung_danh_sach_dien_thoai(self):
        self.assertEqual(self.ds[K], "height:calc(100vh - var(--cao-tab,60px));height:calc(100dvh - var(--cao-tab,60px));min-height:0")
        self.assertEqual(self.ds[K + " .vung"], "min-height:0")
        self.assertEqual(self.ds[K + " .cuon-trong"], "flex:1;min-height:0;display:flex;flex-direction:column")
        for s in (" #p08", " #p08>.tc", " #p08 .tc-trai"):
            self.assertEqual(self.ds[K + s], "flex:1;min-height:0")
        self.assertEqual(self.ds[K + " #p08 #ds-ht"], "flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain")

    def test_chi_ap_man_danh_sach(self):   # màn cuộc trên điện thoại (#p08 không .ds-mb) và máy tính giữ như cũ
        for s in self.ds:
            if s.startswith("#tc-tim"):
                continue
            self.assertTrue(s.startswith(K), s)

    # ---- T906-3
    def test_vien_chon_o_tim_hoi_thoai(self):
        self.assertEqual(self.ds["#tc-tim:focus-within"], "border-color:var(--xanh-chu);box-shadow:0 0 0 3px rgba(var(--xanh-rgb),.2)")
        self.assertIn(".mh-tim:focus-within{border-color:var(--xanh-chu);box-shadow:0 0 0 3px rgba(var(--xanh-rgb),.2)}", self.html)   # mẫu T9-05

    def test_o_tim_khong_doi_co(self):
        for t in self.ds.values():
            if "box-shadow" in t:
                for cam in ("width", "height", "padding", "margin", "border-width", "border:"):
                    self.assertNotIn(cam, t)

    def test_khong_ma_mau_khong_chuyen_dong(self):
        k = khoi_t906(self.html)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b(?![-\w])", re.sub(r"#(p08|app|ds-ht|tc-tim)\b", "", k)))
        for cam in ("transition", "animation", "@keyframes", "border-left"):
            self.assertNotIn(cam, k)


if __name__ == "__main__":
    unittest.main()
