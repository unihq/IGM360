"""Bài kiểm 0.11.0 P18 T9-07 – QĐ763 (HC-P18-6 B) + QĐ764 (HC-P17-14 B(a)); CDO 123.Sansang_T907 (T907-1…18), CDA phiếu 23 mục 80.

- QĐ763: hộp báo thông tin (9) hiện trên ô nhập màn 08 → vùng tin chừa chỗ (đệm dưới .tc-than = đáy vùng tin nhìn thấy − đỉnh hộp
  + 08) rồi về đáy nếu đang theo đáy; hộp ẩn bằng bất kỳ đường nào (✕, đổi cuộc, Trò chuyện mới, tự tắt, câu chờ xong) → bỏ phần chừa
  ngay (bộ theo dõi thuộc tính hidden). Chỉ loại 'thongtin' (đúng chữ QĐ763); 0 chữ mới, 0 màu mới, 0 khóa lưu.
- QĐ764: .tc dưới 728 px (cửa sổ 769–983) → cột tự thu, tính lại mỗi lần vẽ cột, 0 ghi igm360_tc_thu, không dùng S.thuTam; người dùng
  tự mở (cờ trang S.cotMoTay) thắng tự thu; qua khổ rộng xóa cờ; clientWidth 0 bỏ qua; điện thoại không áp. 08 ca CDA 80.3.
Số đo phần tử thật: kichban_cto/do_t907 (bộ ca CDO 123, Edge) – bài này giữ hợp đồng.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.khung_p19 import CO_NODE, chay

MO = "moXem('t9', 0, 'Baocao_Doanhthu_T11.html');"


def than(js, dau, het):
    i = js.index(dau)
    return js[i:js.index(het, i) + len(het)]


class KiemQd763(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.cho = than(cls.app, "function baoCho() {", "c.scrollTop = c.scrollHeight; } }\n")

    def test_bao_goi_chua_cho_sau_khi_hien(self):
        b = than(self.app, "function bao(t, loai) {", "\n}\n")
        self.assertIn("if (!giu) bao.h = setTimeout(() => { e.hidden = true; }, 3200);\n"
                      "  bao.loai = loai; if (typeof baoCho === 'function') baoCho();", b)

    def test_chi_loai_thong_tin_tren_o_nhap(self):
        self.assertIn("if (e.hidden || bao.loai !== 'thongtin' || !e.classList || !e.classList.contains('tren-nhap')", self.cho)

    def test_bo_cho_moi_duong_an(self):   # ✕, đổi cuộc, Trò chuyện mới, tự tắt, câu chờ xong – 01 bộ theo dõi hidden
        self.assertIn("new MutationObserver(() => { if (e.hidden) baoCho(); }); baoCho.mo.observe(e, {attributes: true, attributeFilter: ['hidden']});", self.cho)
        self.assertIn("if (t.dataset && t.dataset.choBao !== undefined) { t.style['paddingBottom'] = ''; delete t.dataset.choBao; }", self.cho)
        self.assertIn("onCao($('#tc-o')); datCaoNhap(); if (typeof baoCho === 'function') baoCho(); }", self.app)   # đổi khổ tính lại

    def test_khong_chu_mau_khoa_moi(self):
        for cam in ("localStorage", "var(--", "textContent", "innerHTML", "offsetHeight", "clientHeight"):
            self.assertNotIn(cam, self.cho, cam)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b(?![-\w])", self.cho))   # 0 mã màu

    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_chua_cho_chay_that(self):
        ma = (
            "let CU = {theo: true}; const c = {scrollTop: 0, scrollHeight: 3000}; const vungCuon = () => c;\n"
            "const getComputedStyle = x => ({paddingBottom: x.pb});\n"
            "const El = (r, pb) => ({style: {}, dataset: {}, pb, getBoundingClientRect: () => r});\n"
            "const t = El({top: 60, bottom: 796, height: 736}, '24px'), n = El({top: 796, height: 94});\n"
            "const e = Object.assign(El({top: 738, bottom: 788, height: 50}), {hidden: false, lop: new Set(['tren-nhap'])});\n"
            "e.classList = {contains: k => e.lop.has(k)};\n"
            "const document = {querySelector: q => ({'#p08 .tc-than': t, '#tb-msg': e, '#p08 .tc-day': n})[q] || null};\n"
            "const bao = () => {}; bao.loai = 'thongtin';\n" + self.cho +
            "const a = {}; baoCho(); a.hien = [t.style['paddingBottom'], t.dataset.choBao, c.scrollTop];\n"
            "baoCho(); a.lai = t.style['paddingBottom'];\n"
            "e.hidden = true; baoCho(); a.an = [t.style['paddingBottom'], 'choBao' in t.dataset];\n"
            "e.hidden = false; bao.loai = 'loi'; baoCho(); a.loi = t.style['paddingBottom'] || '';\n"
            "bao.loai = 'thongtin'; e.lop.delete('tren-nhap'); baoCho(); a.ngoai08 = t.style['paddingBottom'] || '';\n"
            "e.lop.add('tren-nhap'); CU.theo = false; c.scrollTop = 5; baoCho(); a.doc_tren = c.scrollTop;\n"
            "console.log(JSON.stringify(a));\n")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        kq = json.loads(r.stdout)
        self.assertEqual(kq["hien"], ["90px", 66, 3000])   # 796 − 738 + 08 = 66; 24 + 66; về đáy
        self.assertEqual(kq["lai"], "90px")   # gọi lại không cộng dồn
        self.assertEqual(kq["an"], ["", False])
        self.assertEqual(kq["loi"], "")   # hộp lỗi: giữ như cũ (QĐ763 chỉ hộp thông tin)
        self.assertEqual(kq["ngoai08"], "")   # không ở màn 08 (không tren-nhap)
        self.assertEqual(kq["doc_tren"], 5)   # đang đọc phía trên: không kéo về đáy


@unittest.skipUnless(CO_NODE, "không có node")
class KiemQd764(unittest.TestCase):
    def test_tinh_hep_tu_tc(self):
        app = kn_node.doc("app.js")
        self.assertIn("const COT_HEP = COT_MIN + KHE_COT + KHUNG_MIN + DAI_LV;", app)   # T10-02 (QĐ765): ngưỡng 728 → 764
        v = than(app, "function veCot(w) {", "return k; }")
        self.assertIn("const r = tc.clientWidth, hep = r > 0 && r < COT_HEP; if (r >= COT_HEP) S.cotMoTay = false;", v)
        self.assertIn("p.classList.toggle('thu-cot', docThu() || !!S.thuTam || (hep && !S.cotMoTay)); return k; }", v)
        self.assertNotIn("localStorage", v)
        self.assertIn("function datThu(thu, p) { S.thuTam = false; S.cotMoTay = !thu; try {", app)

    def test_tam_ca_cda_80_3(self):
        kq = chay(
            "const a = {}; const thu = () => p08.lop.has('thu-cot');\n"
            # D1: rộng → hẹp tự thu → rộng mở; 0 ghi khóa
            "KHOI_THU = 1118; veCot(); a.d1 = [thu()]; KHOI_THU = 600; veCot(); a.d1.push(thu()); KHOI_THU = 1118; veCot(); a.d1.push(thu(), 'igm360_tc_thu' in KHO);\n"
            # D2: hẹp bấm mở → 03 cột → rộng → hẹp thu lại (xóa cờ tự mở)
            "KHOI_THU = 600; veCot(); datThu(false, p08); veCot(); a.d2 = [thu(), KHO.igm360_tc_thu]; KHOI_THU = 1118; veCot(); a.d2.push(thu()); KHOI_THU = 600; veCot(); a.d2.push(thu());\n"
            # D3: hẹp bấm mở → bấm thu → rộng vẫn thu, khóa '1'
            "datThu(false, p08); veCot(); datThu(true, p08); KHOI_THU = 1118; veCot(); a.d3 = [thu(), KHO.igm360_tc_thu];\n"
            # D4: tự mở rồi tải lại = cờ trang mất → thu lại
            "delete KHO.igm360_tc_thu; KHOI_THU = 600; veCot(); datThu(false, p08); veCot(); S.cotMoTay = undefined; delete KHO.igm360_tc_thu; veCot(); a.d4 = thu();\n"
            # D5: hẹp mở khung xem → đóng → vẫn thu
            + MO + "dongXem(); a.d5 = thu();\n"
            # D6: hẹp khung xem mở + tự mở cột → đóng khung → vẫn 03 cột (QĐ716 (b))
            + MO + "datThu(false, p08); veCot(); a.d6_mo = thu(); dongXem(); a.d6 = thu(); delete KHO.igm360_tc_thu; S.cotMoTay = false;\n"
            # D7: điện thoại không áp
            "S.xem = 'mb'; p08.classList.toggle('thu-cot', false); a.d7 = [veCot(), thu()]; S.xem = 'dt';\n"
            # clientWidth 0 (trang ẩn): bỏ qua điều kiện hẹp, không xóa cờ tự mở
            "KHOI_THU = -64; veCot(); a.k0 = thu(); S.cotMoTay = true; veCot(); a.k0_co = S.cotMoTay; S.cotMoTay = false;\n"
            # biên 764 (T10-02, QĐ765 – trước đó 728): 699 + 64 = 763 thu, 700 + 64 = 764 không
            "KHOI_THU = 699; veCot(); a.b727 = thu(); KHOI_THU = 700; veCot(); a.b728 = thu(); KHOI_THU = 1118;\n"
            "a.khoa = Object.keys(KHO); console.log(JSON.stringify(a));")
        self.assertEqual(kq["d1"], [False, True, False, False])
        self.assertEqual(kq["d2"], [False, "0", False, True])
        self.assertEqual(kq["d3"], [True, "1"])
        self.assertTrue(kq["d4"])
        self.assertTrue(kq["d5"])
        self.assertFalse(kq["d6_mo"])
        self.assertFalse(kq["d6"])
        self.assertEqual(kq["d7"], [None, False])
        self.assertFalse(kq["k0"])
        self.assertTrue(kq["k0_co"])
        self.assertTrue(kq["b727"])
        self.assertFalse(kq["b728"])
        self.assertNotIn("igm360_tc_cot_hep", kq["khoa"])


if __name__ == "__main__":
    unittest.main()
