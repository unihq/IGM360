"""Bài kiểm 0.11.0 P17 – SUA-T804-GD (CDO SOAT-T804-GD-KQ @9f54e5b, 98.Soatcheo_T804 mục E; CPO SUA-T804-GD).

- L1 (390): câu chờ rộng tối đa bằng câu người dùng (88% – `.mb .tn.toi .tn-noi`, QĐ678); chữ dòng báo 02 dòng thì icon thẳng
  dòng đầu (align-items:start – CDO đính chính).
- L2 (03 khổ): hàng dòng báo có khe 2 px như bản vẽ duyệt (tc0110.js 303 `.tcm-hangtt`).
- N2 (390): hộp báo "hàng đầy" (lỗi, giữ tới khi bấm ✕ – QĐ419, QĐ667, KHÔNG tự tắt) không đè câu chờ cuối và nút Hủy: chừa chỗ
  dưới hàng chờ rồi về đáy; hộp đóng → bỏ chỗ chừa.
0 chữ mới, 0 bảng, 0 cột. Chạy bằng node với phần tử giả (không trình duyệt); đo Edge thật ở kịch bản bam_t804b.
"""
import json
import re
import subprocess
import tempfile
import unittest

from kiemthu.ban0110 import kn_node


def luat(html, chon):
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


class KiemCss(unittest.TestCase):
    def test_l1_l2(self):
        h = kn_node.doc("index.html")
        self.assertIn("gap:2px", luat(h, ".hc-hang")[0])
        self.assertEqual(luat(h, ".mb .hc-muc"), ["max-width:88%"])
        self.assertEqual(luat(h, ".mb .tn.toi .tn-noi"), ["max-width:88%"])          # cùng cỡ câu người dùng
        self.assertEqual(luat(h, ".mb .hc-muc .hc-hang"), ["align-items:start"])


def ham(js, ten):
    i = js.index("function " + ten + "(")
    return js[i:js.index(" }\n", js.index("hcChuaBao.mo.observe", i)) + 2]


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemChuaBao(unittest.TestCase):
    def chay(self, kich):
        ma = ("let MO_GOI = null, CUON = 0;\n"
              "class MutationObserver { constructor(f) { this.f = f; MO_GOI = this; } observe(e, o) { this.e = e; this.o = o; } disconnect() { this.tat = true; } }\n"
              "const PHAN = {};\n"
              "const $ = s => PHAN[s];\n"
              "function cuonDay(ep) { CUON++; PHAN['#hc-ds'].dich = parseFloat(PHAN['#hc-ds'].style.paddingBottom) || 0; }\n"
              + ham(kn_node.doc("app.js").replace("\r\n", "\n"), "hcChuaBao") + "\n"
              + "(() => { " + kich + " })();\n")
        with tempfile.TemporaryDirectory() as tm:
            p = f"{tm}/cb.js"
            with open(p, "w", encoding="utf-8") as f:
                f.write(ma)
            r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        return json.loads(r.stdout.strip().split("\n")[-1])

    NEN = ("const b = {hidden: false, getBoundingClientRect: () => ({top: 443})};"
           " const d = {style: {}, dich: 0}; const c = {getBoundingClientRect: () => ({bottom: 505 - d.dich})};"
           " d.lastElementChild = c; PHAN['#tb-msg'] = b; PHAN['#hc-ds'] = d;")

    def test_de_thi_chua_cho_roi_ve_day(self):
        o = self.chay(self.NEN + " hcChuaBao(); const pad = d.style.paddingBottom, cuoi = c.getBoundingClientRect().bottom;"
                      " b.hidden = true; MO_GOI.f(); console.log(JSON.stringify({pad, cuoi, cuon: CUON, sau: d.style.paddingBottom,"
                      " loc: MO_GOI.o, tat: !!MO_GOI.tat}));")
        self.assertEqual(o["pad"], "70px")                  # 505 + 08 − 443
        self.assertLessEqual(o["cuoi"] + 8, 443)            # Hủy câu cuối trên hộp báo, khe ≥ 08
        self.assertEqual(o["cuon"], 1)
        self.assertEqual(o["loc"], {"attributes": True, "attributeFilter": ["hidden"]})
        self.assertEqual((o["sau"], o["tat"]), ("", True))   # hộp đóng (✕) → bỏ chỗ chừa

    def test_khong_de_thi_khong_doi(self):
        o = self.chay(self.NEN.replace("505", "400") + " hcChuaBao(); console.log(JSON.stringify({pad: d.style.paddingBottom || '',"
                      " cuon: CUON, mo: MO_GOI !== null}));")
        self.assertEqual(o, {"pad": "", "cuon": 0, "mo": False})

    def test_hop_an_hoac_hang_rong(self):
        o = self.chay(self.NEN + " b.hidden = true; hcChuaBao(); const a = d.style.paddingBottom || '';"
                      " b.hidden = false; d.lastElementChild = null; hcChuaBao();"
                      " console.log(JSON.stringify({a, b2: d.style.paddingBottom || '', cuon: CUON}));")
        self.assertEqual(o, {"a": "", "b2": "", "cuon": 0})


class KiemGoi(unittest.TestCase):
    def test_hcxep_409_day_goi_chua_bao(self):
        js = kn_node.doc("app.js")
        x = js[js.index("async function hcXep(chu) {"):js.index("async function hcHuy(ma) {")]
        # đổi theo CPO SUA-N3-T804 (Lịch sử 18:16; CPO N3-1-DUYET): 409 đầy → tải lại hàng máy chủ rồi mới báo + chừa chỗ
        self.assertIn("if (e.ma === 'hangcho_day') { await hcNap(); bao(CHU_HC.day, 'loi'); hcChuaBao(); }", x)
        self.assertNotIn("setTimeout", ham(js, "hcChuaBao"))   # QĐ419, QĐ667: hộp báo lỗi không tự tắt


if __name__ == "__main__":
    unittest.main()
