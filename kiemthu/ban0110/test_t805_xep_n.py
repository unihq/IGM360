"""Bài kiểm 0.11.0 P17 T8-05 – lỗi CDO XEP-N-T805 (05/12/2026 20:18; CPO giao sửa N1, N3, N5 cùng đợt t807).

N1: hộp báo P17-04 "Chờ tệp tải lên xong rồi gửi…" (CHU_TK.cho) phải ẩn khi tệp tải xong, tin tự gửi (mã tham khảo app.js 1996–2014,
    QĐ440 C); báo khác mới hơn thì giữ.
N3: hàng thẻ tệp trên ô nhập `.tcm-tep` có trần cao 140 + cuộn trong (mã tham khảo style.css 2097–2100): 390, 05 thẻ + ô cao 40% không
    lấn lên dưới thanh đầu cuộc.
N5: bấm "Tải lại" ở thẻ lỗi → thẻ vẽ lại (nút cũ mất) → tiêu điểm về ô nhập (Quychuan dòng 441, WCAG 2.4.3 – CPO tự áp).
Chạy `tkChan` thật của app.js bằng node với phần tử giả (0 trình duyệt, 0 máy chủ). Số đo thật 03 khổ: CDO, QA.
"""
import json
import re
import subprocess
import unittest

from kiemthu.ban0110 import kn_node


def ham_tkchan(js: str) -> str:
    i = js.index("function tkChan(lai) {")
    return js[i:js.index("\nfunction tkGom()", i)]


def chay(kich: str) -> dict:
    js = kn_node.doc("app.js")
    cho = re.search(r"\n  cho: ('[^']*'),", js[js.index("const CHU_TK = {"):]).group(1)
    ma = ("const CHU_TK = {cho: " + cho + ", loi: 'lỗi'};\n"
          "const D = {htId: 'h1'}; const TB = {hidden: true, sp: {textContent: ''}, querySelector: s => s === 'span.f1' ? TB.sp : null};\n"
          "const $ = s => s === '#tb-msg' ? TB : null;\n"
          "const bao = t => { TB.sp.textContent = t; TB.hidden = false; };\n"
          "let xong; const TK = {ds: [{ma: null, loi: false, xong: new Promise(r => { xong = r; })}], cho: false};\n"
          + ham_tkchan(js) + "\n(async () => { const KQ = {}; let gui = 0;\n" + kich
          + "\nprocess.stdout.write(JSON.stringify(KQ)); })().catch(e => { console.error(e.stack); process.exit(1); });\n")
    r = subprocess.run([kn_node.NODE, "-e", ma], capture_output=True, text=True, encoding="utf-8", timeout=30)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemN1BaoCho(unittest.TestCase):
    def test_tai_xong_tu_gui_thi_an_bao_cho(self):
        kq = chay("KQ.chan = tkChan(() => gui++); KQ.hien = !TB.hidden; xong(); await new Promise(r => setTimeout(r, 0));"
                  "KQ.gui = gui; KQ.an = TB.hidden;")
        self.assertEqual((kq["chan"], kq["hien"]), (True, True))
        self.assertEqual((kq["gui"], kq["an"]), (1, True))

    def test_bao_khac_moi_hon_thi_giu(self):
        kq = chay("tkChan(() => gui++); bao('Báo khác'); xong(); await new Promise(r => setTimeout(r, 0));"
                  "KQ.an = TB.hidden; KQ.chu = TB.sp.textContent;")
        self.assertEqual((kq["an"], kq["chu"]), (False, "Báo khác"))


class KiemN3N5(unittest.TestCase):
    def test_n3_hang_the_co_tran_cuon_trong(self):
        html = kn_node.doc("index.html")
        r = re.search(r"\n\.tcm-tep\{([^}]*)\}", html).group(1)
        for x in ("display:flex", "flex-wrap:wrap", "gap:6px", "max-height:140px", "overflow-y:auto", "overflow-x:hidden",
                  "overscroll-behavior:contain"):
            self.assertIn(x, r)

    def test_n5_tai_lai_tra_tieu_diem_ve_o_nhap(self):
        js = kn_node.doc("app.js")
        d = next(l for l in js.split("\n") if "if (b.dataset.tkLai)" in l)
        self.assertIn("tkTai(t); tkVeThe(t);", d)
        self.assertIn("$('#tc-o')", d)
        self.assertIn(".focus()", d[d.index("tkVeThe(t);"):])                              # sau khi vẽ lại thẻ


if __name__ == "__main__":
    unittest.main()
