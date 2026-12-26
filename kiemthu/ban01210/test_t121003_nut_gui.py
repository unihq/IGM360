"""T1210-03 (QĐ1013, QĐ448): nút Gửi ở Trò chuyện AI mờ, không bấm được khi ô trống và chưa kèm tệp; có chữ hoặc có tệp kèm thì bấm
được, bấm thì gửi đi. Chạy khối ONHAP và hàm gửi của app.js bằng node với DOM giả."""
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd62_o_nhap import chay, luat

NEN = """
const NUT = {disabled: false}; document.querySelector = s => s === '[data-tc-gui]' ? NUT : null;
const TK = {ds: []}, O = PHAN['#tc-o'] = {id: 'tc-o', value: '', style: {}, scrollHeight: 20, offsetParent: {}, dataset: {}};
"""


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemNutGui(unittest.TestCase):
    def test_mo_theo_o_chu_va_tep(self):
        kq = chay(NEN + """
const ra = {}; onGan(); ra.mo_man = NUT.disabled;
const go = s => { O.value = s; phat('input', O); return NUT.disabled; };
ra.go = go('Chào'); ra.xoa_het = go(''); ra.dau_cach = go(' \\n '); go('');
TK.ds = [{ten: 'a.csv'}]; onCao(O); ra.kem_tep = NUT.disabled; TK.ds = []; onCao(O); ra.go_tep = NUT.disabled;
O.value = 'chữ còn lại'; onCaoLai(); ra.ve_lai = NUT.disabled; console.log(JSON.stringify(ra));""")
        self.assertEqual(kq, {"mo_man": True, "go": False, "xoa_het": True, "dau_cach": True, "kem_tep": False, "go_tep": True, "ve_lai": False})

    def test_chi_kem_tep_bam_thi_gui(self):
        """Nút sáng thì bấm phải gửi: chưa gõ chữ thì câu gửi là tên tệp; đã gõ thì giữ chữ; không có tệp thì ô vẫn trống."""
        js = kn_node.doc("app.js")
        khoi = js[js.index("function tkTen() {"):js.index("function tkGom() {")]
        kq = chay(NEN + "const window = {}; " + khoi + """
const gui = {closest: s => s === '[data-tc-gui]' ? gui : null}, khac = {closest: () => null}, T = [{ten: 'a.csv'}, {ten: 'b.xlsx'}];
const bam = (v, ds, e) => { O.value = v; TK.ds = ds; phat('click', e || gui); return O.value; };
const go = (v, ds, them) => { O.value = v; TK.ds = ds; (NGHE.keydown || []).forEach(f => f({target: O, key: 'Enter', ...them})); return O.value; };
console.log(JSON.stringify([bam(' ', T), bam('Tóm tắt', T), bam('', []), bam('', T, khac), go('', T), go('', T, {shiftKey: true}), go('Hỏi', T)]));""")
        self.assertEqual(kq, ["a.csv, b.xlsx", "Tóm tắt", "", "", "a.csv, b.xlsx", "", "Hỏi"])
        # đăng ký ở pha bắt (true) nên chạy trước bộ gửi tin
        self.assertEqual(khoi.count("tkTen(); }, true);"), 2)

    def test_hinh(self):
        """Ảnh đã duyệt: cùng nút xanh, mờ đi; chỉ nút Gửi, không động tới nút Dừng, nút gửi sau lượt."""
        html = kn_node.doc("index.html")
        self.assertEqual(luat(html, ".nut-tron[data-tc-gui]:disabled"), ["opacity:.4;cursor:not-allowed"])
        self.assertEqual(html.count("data-tc-gui>"), 1)


if __name__ == "__main__":
    unittest.main()
