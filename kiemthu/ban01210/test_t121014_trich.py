"""T1210-14 (QĐ1110, QĐ434): bấm Gửi lúc tệp còn đang tải không làm mất đoạn trích dẫn. Chạy guiTin, hcXep, khối trích và khối tệp thật của app.js
bằng node, máy chủ giả."""
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110 import test_pd61_nut_cong as pd61
from kiemthu.ban0110 import test_pd62_o_nhap as onhap
from kiemthu.ban01210.test_t121003_nut_gui import GUI


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemTrich(unittest.TestCase):
    def chay(self, kich, dang="co", cuoc="'h1'"):
        js = kn_node.doc("app.js")

        def ham(a, b):
            i = js.index(a)
            return js[i:js.index("\n" + b, i)] + "\n"
        gui = GUI[:GUI.index("const ttVeTrich")] + "const ttVeTrich = () => { HIEN.push(!!TT.trich); }, HIEN = [];\n" + ham("function ttBoTrich()", "function ttNhay(") \
            + "Object.assign(globalThis, {TT, ttGhep, ttVeTrich, ON, onEnterGui, ...(typeof ttTra === 'function' ? {ttTra} : {})});" + GUI[GUI.index("\nconst TIN"):]
        gui = gui.replace("TIN = () => [DS.innerHTML.includes('tn-noi'),", "TIN = () => [", 1)
        ma = gui + ham("function tinHtml(x) {", "  if (x.phu && x.phu.loai === 'da_tom')") + "}\n" + ham("async function hcXep(chu) {", "function hcChuaBao() {") + ham("async function guiTin(chu) {", "async function napTab() {")
        return pd61.chay(ma + "S.tc = '" + dang + "'; D.htId = " + cuoc + "; TT.trich = {id: 'a1', chu: 'Dòng 1\\nDòng 2'}; let xong; const t = kem('a.csv', null); t.xong = new Promise(r => { xong = r; });\n" + kich)["kq"]

    def test_tep_tai_cham(self):
        """Trích, câu hỏi, tệp đi cùng 01 tin, đúng 01 lần; trong lúc chờ khối trích vẫn còn trên ô nhập. Cuộc mới, cuộc cũ, lúc AI đang trả lời."""
        for dang, cuoc, duong in (("co", "'h1'", "/trochuyen"), ("co", "null", "/trochuyen"), ("dang", "'h1'", "/trochuyen/h1/cho")):
            for chu, noi in (("Vì sao", "> Dòng 1\n> Dòng 2\n\nVì sao"), ("", "> Dòng 1\n> Dòng 2")):
                with self.subTest(duong, cuoc=cuoc, chu=chu):
                    kq = self.chay("O.value = '" + chu + "'; await bam(); await bam(); const cho = [!!TT.trich, HIEN.at(-1) ?? true, O.value, GOI.length]; t.ma = 'm1'; xong(); await nghi();"
                                   " CHO[0].duoc(); await nghi(); return [cho, GOI, TT.trich, O.value];", dang, cuoc)
                    self.assertEqual(kq, [[True, True, chu, 0], [[duong, noi, ["m1"]]], None, ""])

    def test_bo_trich_luc_dang_tai(self):
        kq = self.chay("O.value = 'Vì sao'; await bam(); ttBoTrich(); t.ma = 'm1'; xong(); await nghi(); return GOI;")
        self.assertEqual(kq, [["/trochuyen", "Vì sao", ["m1"]]])

    def test_tep_loi(self):
        """Tệp tải lỗi: không gửi; trích và chữ còn ở ô nhập. Tệp lỗi lúc đang chờ cũng vậy."""
        for dang in ("co", "dang"):
            for kich in ("t.loi = true; await bam();", "await bam(); t.loi = true; xong(); await nghi();"):
                with self.subTest(dang, kich=kich):
                    self.assertEqual(self.chay("O.value = 'Vì sao'; " + kich + " return [GOI, TT.trich.chu, O.value, HIEN.at(-1) ?? true];", dang), [[], "Dòng 1\nDòng 2", "Vì sao", True])

    def test_tep_co_mat_khau_dang_cho_luot_truoc(self):
        """AI đang trả lời, tệp nén đã gõ mật khẩu: chưa xếp hàng được, trích và chữ còn nguyên."""
        self.assertEqual(self.chay("O.value = 'Vì sao'; t.ma = 'm1'; t.mk = 'x'; await bam(); return [GOI, !!TT.trich, O.value];", "dang"), [[], True, "Vì sao"])

    def test_do_lai_o_nhap_khi_khoi_trich_doi(self):
        """KT-01210-08: hộp báo hiện đúng lúc khối trích đang tạm gỡ thì chiều cao ô nhập phải được đo lại khi trả khối."""
        js = kn_node.doc("app.js")
        ve = js[js.index("function ttVeTrich() {"):js.index("function ttTrich(id) {")]
        kq = onhap.chay("let co = false; const TT = {trich: null, vua: null}, ttTrichHtml = () => '', CHO = [], baoCho = () => CHO.push(BIEN['--cao-nhap']);"
                        "PHAN['#p08'] = {hidden: false}; PHAN['#p08 .tc-day'] = {getBoundingClientRect: () => ({top: co ? 740 : 800, height: 100})};"
                        "PHAN['#p08 .tc-nhap'] = {insertAdjacentHTML: () => { co = true; PHAN['#tc-trich'] = {remove() { co = false; delete PHAN['#tc-trich']; }}; }};"
                        "document.querySelector = s => PHAN[s] || null;" + ve +
                        "const ra = [], xem = () => ra.push(BIEN['--cao-nhap']), t = {id: 'a', chu: 'x'}; TT.trich = t; ttVeTrich(); xem();"
                        "TT.trich = null; ttVeTrich(); datCaoNhap(); xem(); TT.trich = t; ttVeTrich(); xem(); console.log(JSON.stringify([ra, CHO.at(-1)]));")
        self.assertEqual(kq, [["160px", "100px", "160px"], "160px"])


if __name__ == "__main__":
    unittest.main()
