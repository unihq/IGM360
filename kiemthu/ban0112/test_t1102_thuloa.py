"""Bài kiểm 0.11.2 T11-02 – nút Thử loa đổi trạng thái (lời anh 09/12/2026 08:57 điểm 3; CPO tự áp 09:21 – phương án A của CDO
146.Raso_0111/Raso_Linhvat_Thuloa.md; "Dừng thử" QĐ694 G07; icon vuông QĐ691 T6; icon loader đứng yên Quychuan dòng 339, QĐ369;
mẫu nút Thử mic GN_S_1440_Thumic – app.js khối GOIGIONG).

- Nghỉ: icon play + "Thử loa". Ngay lúc bấm (chưa có tiếng): icon loader đứng yên + "Dừng thử", bấm được để hủy.
- Đang phát: icon vuông + "Dừng thử" (cùng chữ nên nút không đổi bề rộng giữa tải và phát). Xong / dừng / lỗi: về "Thử loa".
- Rời ngăn Giọng nói (nút không còn hiện) → tự dừng, như Thử mic. 0 chữ mới; máy chủ không đổi.
Chạy bằng node, giả máy chủ và âm thanh, 0 máy chủ thật.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1010b_giong_giaodien import NEN, chu_that, khoi

THEM = r"""
ICON.loader = '<svg loader/>';
const NUT = {outerHTML: '', isConnected: true, offsetParent: {}, focus() { document.activeElement = NUT; }};
Object.defineProperty(NUT, 'outerHTML', {get() { return this._h || ''; }, set(v) { this._h = v; VE_NUT.push(v); }});
const VE_NUT = []; EL['[data-gdthu]'] = NUT;
const doiNut = () => VE_NUT[VE_NUT.length - 1] || '';
"""

CA = r"""
(async () => {
const a = {};
EL['#ngan-giongnoi'] = {innerHTML: ''}; EL['[data-gdgiong]'] = {value: 'hoaimy'};
veGiongNoi(); a.nghi = EL['#ngan-giongnoi'].innerHTML;
// bấm → ngay lúc bấm, chưa có tiếng: loader + Dừng thử
lam(); gdThu(); a.tai = [doiNut(), GD.tin, PHAT.length];
await ngu(); a.phat = [doiNut(), PHAT.length];           // khúc đầu đang phát: icon vuông
veGiongNoi(); a.phat_ngan = EL['#ngan-giongnoi'].innerHTML;   // vẽ lại cả ngăn khi đang phát vẫn đúng trạng thái
await het(); a.xong = [doiNut(), GD.tin];                  // đọc xong câu mẫu → về Thử loa
// bấm hủy khi đang tải (chưa có tiếng): dừng, 0 phát, về Thử loa
lam(); gdThu(); gdThu(); await ngu(); a.huy = [doiNut(), GD.tin, PHAT.length];
// bấm dừng khi đang phát
lam(); gdThu(); await ngu(); const n0 = NGUON[0]; gdThu(); await ngu(); a.dung = [doiNut(), GD.tin, !!(n0 && n0.dung)];
// giữ tiêu điểm bàn phím khi vẽ lại
lam(); document.activeElement = NUT; gdThu(); a.tieu = document.activeElement === NUT; gdThu(); document.activeElement = null;
// rời ngăn Giọng nói khi đang Thử loa: nút không còn hiện → tự dừng
lam(); gdThu(); await ngu(); NUT.offsetParent = null; await new Promise(r => setTimeout(r, 700)); a.roi = [GD.tin, NGUON[0] && NGUON[0].dung];
NUT.offsetParent = {};
// đang đọc 01 tin trả lời (không phải Thử loa) → nút Thử loa vẫn nghỉ
D.tin = [{id: 't1', vai: 'ai', noidung: 'Một câu trả lời.'}]; lam(); gdBam('t1'); await ngu(); veGiongNoi(); a.khac = EL['#ngan-giongnoi'].innerHTML; gdDung();
await ngu();
console.log(JSON.stringify(a));
})().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""


def dung_thu(app):
    return re.search(r"dungThu: '([^']+)'", app).group(1)


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemThuLoa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = kn_node.doc("app.js")
        cls.app = app
        g6, g7, t11 = chu_that(app)
        cls.g6 = g6
        chu = ("const CHU_G1 = {'6': " + json.dumps(g6, ensure_ascii=False) + ", '7': " + json.dumps(g7, ensure_ascii=False) + "};\n"
               + "const CHU_TC = {'11': " + json.dumps(t11, ensure_ascii=False) + "};\n"
               + "const CHU_GOI_CD = {dungThu: " + json.dumps(dung_thu(app), ensure_ascii=False) + "};\n")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(NEN + THEM + chu + khoi(app) + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.a = json.loads(r.stdout)

    def nut(self, ico, chu, an):
        return ('data-gdthu aria-pressed="' + an + '"' + (' aria-busy="true"' if ico == "loader" else "") + ">[<svg " + ico
                + "/> var(--chu) 16]" + chu + "</button>")

    def test_chu_co_san(self):   # 0 chữ mới: "Thử loa" QĐ694 (CHU_G1 dòng 6), "Dừng thử" QĐ694 G07 dùng chung với Thử mic
        self.assertEqual(self.g6[4], "Thử loa")
        self.assertEqual(dung_thu(self.app), "Dừng thử")

    def test_nghi(self):
        self.assertIn(self.nut("play", "Thử loa", "false"), self.a["nghi"])

    def test_bam_doi_ngay_loader(self):   # ngay lúc bấm, chưa có tiếng: loader đứng yên + Dừng thử, đã gửi máy chủ
        nut, tin, phat = self.a["tai"]
        self.assertIn(self.nut("loader", "Dừng thử", "true"), nut)
        self.assertEqual((tin, phat), ("#thu", 0))

    def test_dang_phat_icon_vuong(self):
        self.assertIn(self.nut("square", "Dừng thử", "true"), self.a["phat"][0])
        self.assertEqual(self.a["phat"][1], 1)
        self.assertIn(self.nut("square", "Dừng thử", "true"), self.a["phat_ngan"])

    def test_xong_ve_thu_loa(self):
        self.assertIn(self.nut("play", "Thử loa", "false"), self.a["xong"][0])
        self.assertIsNone(self.a["xong"][1])

    def test_huy_khi_dang_tai(self):
        nut, tin, phat = self.a["huy"]
        self.assertIn(self.nut("play", "Thử loa", "false"), nut)
        self.assertEqual((tin, phat), (None, 0))

    def test_dung_khi_dang_phat(self):
        nut, tin, dung = self.a["dung"]
        self.assertIn(self.nut("play", "Thử loa", "false"), nut)
        self.assertEqual((tin, dung), (None, True))

    def test_giu_tieu_diem(self):
        self.assertTrue(self.a["tieu"])

    def test_roi_ngan_tu_dung(self):   # như Thử mic (app.js goiThuMic: nút không còn hiện thì dừng)
        self.assertEqual(self.a["roi"], [None, True])

    def test_doc_tin_khac_nut_thu_nghi(self):
        self.assertIn(self.nut("play", "Thử loa", "false"), self.a["khac"])

    def test_loader_dung_yen(self):   # Quychuan dòng 339, QĐ369: loader trong nút đứng yên, không quay
        ix = kn_node.doc("index.html")
        self.assertNotRegex(ix, r"\[data-gdthu\][^{]*\{[^}]*animation")
