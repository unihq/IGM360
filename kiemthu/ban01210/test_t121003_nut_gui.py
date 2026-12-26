"""T1210-03 (QĐ1013, QĐ448): nút Gửi ở Trò chuyện AI mờ, không bấm được khi ô trống và chưa kèm tệp; có chữ hoặc có tệp kèm thì bấm
được, bấm thì gửi đi đúng 01 lần. Chạy khối ONHAP, khối tệp đính kèm và hàm gửi của app.js bằng node với DOM giả."""
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110 import test_pd61_nut_cong as pd61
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

    def test_hinh(self):
        """Ảnh đã duyệt: cùng nút xanh, mờ đi; chỉ nút Gửi, không động tới nút Dừng, nút gửi sau lượt."""
        html = kn_node.doc("index.html")
        self.assertEqual(luat(html, ".nut-tron[data-tc-gui]:disabled"), ["opacity:.4;cursor:not-allowed"])
        self.assertEqual(html.count("data-tc-gui>"), 1)


GUI = r"""
const O = PHAN['#tc-o'] = {id: 'tc-o', value: '', focus() {}}, DS = PHAN['#ds-tin'] = {innerHTML: ''}; PHAN['#tc-tieude'] = {};
const GOI = [], CHO = [], HC = {ht: null, ds: [], chu: {}}, CHU_HC = {}, ON = {}, LB_RE = /^$/, TT = {trich: null};
const onEnterGui = () => true, hcChen = () => S.tc === 'dang', tinHtml = x => '[' + (x.noidung || tkCau(x.tep)) + ']', htmlChay = () => '', vungCuon = () => null;
const ghimKhoa = () => null, cau = s => s, hcVe = () => {}, p13NutTc = () => {}, theoLuot = (id, ds) => { S.tc = 'dang'; DS.cuoi = ds[ds.length - 1]; };
const ttVeTrich = () => {}, ttGhep = nd => { if (!nd || !TT.trich) return nd; const q = '> ' + TT.trich.chu; TT.trich = null; return q + '\n\n' + nd; };
Object.assign(globalThis, {TT, ttGhep, ttVeTrich, ON, onEnterGui});
function api(u, than) { than = tkThan(u, than); GOI.push([u, than.noidung, than.tep || than.tep_ids || []]);   // giữ lại tới khi bài cho trả lời: mạng chậm
  return new Promise((duoc, hong) => CHO.push({duoc: () => duoc({hoithoai_id: 'h1', luot_id: 'l1', cho_id: 'c' + GOI.length, hoi: {noidung: than.noidung}}), hong: () => hong(new Error('mất mạng'))})); }
const nghi = () => new Promise(r => setTimeout(r, 5));
const nut = {closest: s => s === '[data-tc-gui]' ? nut : null};
const enter = async () => { (NGHE.keydown || []).forEach(f => f({target: O, key: 'Enter'})); guiTin(); await nghi(); };
const bam = async () => { (NGHE.click || []).forEach(f => f({target: nut})); guiTin(); await nghi(); };
const kem = (ten, ma) => { const t = {so: ++TK.so, ten, co: 1, ma, loi: false, xong: Promise.resolve()}; TK.ds.push(t); return t; };
"""


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemGuiTep(unittest.TestCase):
    """Chạy guiTin, hcXep và khối tệp đính kèm thật của app.js; máy chủ giả trả lời khi bài cho phép."""
    def chay(self, kich):
        js = kn_node.doc("app.js")
        ham = "".join(js[js.index(a):js.index("\n" + b, js.index(a))] + "\n" for a, b in (
            ("async function hcXep(chu) {", "function hcChuaBao() {"), ("async function guiTin(chu) {", "async function napTab() {")))
        return pd61.chay(GUI + ham + kich)["kq"]

    def test_chi_kem_tep(self):
        """Chưa gõ chữ: câu gửi là tên các tệp; đã gõ thì giữ đúng chữ; không chữ, không tệp thì không gửi. Ô nhập không bao giờ có tên tệp."""
        kq = self.chay("""await bam(); O.value = '  '; await bam(); const trong = GOI.length; kem('a.csv', 'm1'); kem('b.xlsx', 'm2'); await bam();
const o = O.value, hien = DS.innerHTML; CHO[0].duoc(); await nghi(); S.tc = 'co'; kem('c.csv', 'm3'); O.value = 'Tóm tắt'; await bam(); return [trong, o, hien, GOI];""")
        self.assertEqual(kq, [0, "", "[a.csv, b.xlsx]", [["/trochuyen", "a.csv, b.xlsx", ["m1", "m2"]], ["/trochuyen", "Tóm tắt", ["m3"]]]])

    def test_mang_cham_enter_lan_nua_khong_gui_lai_tep(self):
        """KT-01210-01: tin chưa tới máy chủ mà Enter lần nữa thì không gửi thêm; gõ câu mới thì câu đó đi một mình, không mang lại tệp."""
        for cuoc in ("'h1'", "null"):
            with self.subTest(cuoc):
                self.assertEqual(self.chay("D.htId = " + cuoc + "; kem('a.csv', 'm1'); O.value = 'Đọc tệp'; await enter(); await enter(); await bam(); return [GOI, O.value];"),
                                 [[["/trochuyen", "Đọc tệp", ["m1"]]], ""])
        kq = self.chay("""kem('a.csv', 'm1'); O.value = 'Đọc tệp'; await enter(); O.value = 'Câu hai'; await enter(); kem('b.csv', 'm2');
CHO[0].duoc(); CHO[1].duoc(); await nghi(); return [GOI, TK.ds.map(t => t.ten)];""")
        self.assertEqual(kq, [[["/trochuyen", "Đọc tệp", ["m1"]], ["/trochuyen/h1/cho", "Câu hai", []]], ["b.csv"]])   # tệp vừa kèm thêm vẫn còn

    def test_go_tep_luc_dang_tai(self):
        """KT-01210-02: bấm Gửi lúc tệp đang tải rồi gỡ tệp thì không gửi gì; không gỡ thì tải xong gửi 01 lần."""
        for go, gui in (("tkGo(1);", []), ("", [["/trochuyen", "a.csv", ["m1"]]])):
            with self.subTest(go):
                self.assertEqual(self.chay("let xong; const t = kem('a.csv', null); t.xong = new Promise(r => { xong = r; }); await bam(); await bam(); " + go
                                           + " t.ma = 'm1'; xong(); await nghi(); return [GOI, O.value];"), [gui, ""])

    def test_tep_loi_roi_go(self):
        """KT-01210-03: tệp tải lỗi thì không gửi; gỡ tệp xong ô nhập vẫn trống."""
        self.assertEqual(self.chay("kem('a.csv', null).loi = true; await bam(); tkGo(1); return [GOI, O.value, TK.ds.length];"), [[], "", 0])

    def test_gui_khong_duoc_thi_tra_nhu_cu(self):
        """Mất mạng: tệp, khối trích, chữ đã gõ còn nguyên, ô không có tên tệp; bấm lại gửi đủ. Áp cho cả câu xếp hàng."""
        for dang, duong in (("co", "/trochuyen"), ("dang", "/trochuyen/h1/cho")):
            with self.subTest(duong):
                kq = self.chay("S.tc = '" + dang + "'; TT.trich = {chu: 'Dòng trích'}; kem('a.csv', 'm1'); await bam(); CHO[0].hong(); await nghi(); const o = O.value, tr = !!TT.trich;"
                               " S.tc = '" + dang + "'; await bam(); return [o, tr, GOI];")
                gui = [duong, "> Dòng trích\n\na.csv", ["m1"]]
                self.assertEqual(kq, ["", True, [gui, gui]])


if __name__ == "__main__":
    unittest.main()
