"""Bài kiểm 0.11.0 cụm ⑩ T10-03 – linh vật nổi đổi vẻ mặt theo lượt AI + bóng mờ + bỏ nền xanh + chế độ Tối.

Căn cứ:
- QĐ424: vẫn đổi vẻ mặt theo lượt AI; tự đứng yên khi giảm chuyển động / máy yếu.
- QĐ442 (d): bóng mờ không viền, bóng đất elip, bỏ bệ; đk (1) vầng và mắt luôn hiện.
- Tasklist_0110 dòng T10-03.
- CDO 128.Sansang_T1003 V1–V10. CPO 10:00 + 10:08: Dừng → "cho", không chào ngoài màn 01, Xong giữ 1.700 ms.
- Mã gốc linh vật pet.js 259 (QĐ721). TẠM HC-C10-10 / HC-C10-11 – 01 chỗ.
- Tối: CPO TRA-HOI-T1003-TOI chọn A; QĐ692 (1) bộ vẻ mặt Sáng / Tối; QĐ558. Bản vẽ DM 24.Linhvat_Noi_Caidat, lv_tn.js gồm
  bang_mau, css_toi, defs_toi.

Ánh xạ sự kiện lượt → lớp dt-* của .lvn .lv-o:
  lượt mới → chay · buoc / lam_lai → chay · chu → danglam · xong → xong, 1.700 ms sau → cho · loi → loi, 1.700 ms sau → cho ·
  dung → cho · luồng đóng → cho.
Nối lại cùng lượt (moHt luot_dang) giữ trạng thái; dựng lại .lvn (đổi trang, đổi khổ) giữ trạng thái.
Số đo phần tử thật (vầng, mắt, bóng đất, màu Tối, hoạt ảnh): bộ ca CDO 128 trên Edge – bài này giữ hợp đồng.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import DOM, KHOI_A, KHOI_B, CSS_A, CSS_B, khoi

# Bảng màu Tối DM (lv_tn.js bang_mau) – áp cho fill / stroke của hình linh vật nổi; #1F2329 (mắt, miệng) giữ nguyên
BANG_MAU = {"#FFFFFF": "#C7C7C7", "#1456F0": "#6F95ED", "#0E44C4": "#678EEB"}
TT_TOI = ":is(#s01,.lvn).lv-toi "


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.css3d = kn_node.doc("dangnhap3d.css")
        cls.k = khoi(cls.app, KHOI_A, KHOI_B)
        cls.css = khoi(cls.ix, CSS_A, CSS_B)
        i = cls.app.index("function theoLuot(id, ds, gh) {")
        cls.tl = cls.app[i:cls.app.index("\n// QĐ347 H1", i)]

    def test_anh_xa_su_kien_va_tam_01_cho(self):
        self.assertIn("const LV_LUOT = {buoc: 'chay', lam_lai: 'chay', chu: 'danglam', xong: 'xong', loi: 'loi', dung: 'cho'};", self.k)
        self.assertIn("const LVL = {tt: 'cho', id: null, hen: 0, giu: 1700};", self.k)
        # TẠM đúng 01 chỗ (QĐ648): HC-C10-10 dừng / chờ duyệt → Nghỉ, HC-C10-11 Lỗi giữ 1.700 ms như Xong
        self.assertEqual(self.k.count("TẠM"), 1)
        self.assertIn("TẠM HC-C10-10", self.k)
        self.assertIn("HC-C10-11", self.k)
        self.assertNotIn("'chao'", self.k)   # L1 / T3-4: không chào ngoài màn 01

    def test_noi_vao_theo_luot(self):   # V1: gọi trong theoLuot thật, không đọc HU.dang (CDO 128 mục 2: HU không đặt lại khi xong)
        self.assertIn("  if (typeof lvLuotMoi === 'function') lvLuotMoi(id);   // 0.11.0 T10-03: lượt mới → Đang nghĩ; nối lại cùng lượt giữ", self.tl)
        self.assertIn("    if (typeof lvSuKien === 'function') lvSuKien(e);   // 0.11.0 T10-03: vẻ mặt linh vật nổi theo sự kiện lượt", self.tl)
        self.assertIn("if (typeof lvTheoLuot === 'function') lvTheoLuot('cho');", self.tl)   # luồng đóng → Nghỉ (mã gốc: turnDone → nghỉ)
        self.assertNotIn("HU.dang", self.k)
        # lvSuKien đặt trước các nhánh: chạy với mọi sự kiện, kể cả xong / dung / loi (nhánh này gọi boLuot)
        self.assertLess(self.tl.index("lvSuKien(e)"), self.tl.index("if (e.loai === 'chu')"))

    def test_than_giu_bong_dat_bo_be(self):   # V4, V6: chép hình giữ .lv-dat; bỏ bệ + 02 dấu xong / lỗi
        self.assertIn("const be = v.querySelector('.be'); if (be) be.remove();", self.k)
        self.assertNotIn("'.lv-dat'", self.k)
        self.assertIn("v.className = 'lv-o lv-xanh dt-' + LVL.tt;", self.k)
        # bóng đất theo bản vẽ DM lv-bong-d (70, 232, 160 × 24 trên khung 300), không nhận bấm; mạnh hơn :is(#s01,.lvn) .lv-dat
        self.assertIn(".lvn#lvn .lv-dat{left:calc(70px * var(--k));top:calc(232px * var(--k));width:calc(160px * var(--k));height:calc(24px * var(--k))}", self.css)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", self.css.replace(".lvn#lvn", "")))   # 0 mã màu ngoài :root

    def test_toi_lop_rieng_cua_lvn(self):   # .lv-toi do lvnVe đặt theo html.toi; #s01 không mang lớp này
        self.assertIn("g.classList.toggle('lv-toi', lvnToi());", self.k)
        self.assertIn("const lvnToi = () => !!(document.documentElement && document.documentElement.classList.contains('toi'));", self.k)
        self.assertIn("new MutationObserver(lvnMau).observe(document.documentElement, {attributes: true, attributeFilter: ['class']});", self.k)
        self.assertNotIn("lv-toi", self.ix[self.ix.index('<section id="s01"'):self.ix.index("</section>", self.ix.index('<section id="s01"'))])

    def test_toi_bang_mau_dm(self):   # CPO A: đổi trọn bảng màu DM – mỗi mã màu của hình (trừ bệ) có quy tắc Tối
        s01 = self.ix[self.ix.index('<section id="s01"'):]
        lvo = s01[s01.index('<div class="lv-o'):]
        lvo = lvo[:lvo.index('<div class="kx"')] if '<div class="kx"' in lvo else lvo
        lvo = re.sub(r'<div class="be">.*?</div><div class="lv-nguoi">', '<div class="lv-nguoi">', lvo, flags=re.S)
        co = set(re.findall(r'(fill|stroke)="(#[0-9A-F]{6})"', lvo))
        for tt, m in sorted(co):
            if m == "#1F2329":
                continue
            self.assertIn(TT_TOI + '.lv-o [' + tt + '="' + m + '"]{' + tt + ':' + BANG_MAU[m] + '}', self.css3d, (tt, m))
        self.assertIn(TT_TOI + '.lv-o [fill="url(#vang-sang)"]{fill:url(#vang-sang-toi)}', self.css3d)
        self.assertIn('<linearGradient id="vang-sang-toi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C7C7C7" stop-opacity=".5"/>'
                      '<stop offset=".5" stop-color="#C7C7C7" stop-opacity="0"/></linearGradient>', self.ix)
        # bóng đen mềm thay quầng trắng (DM css_toi dòng cuối) – không phải viền (V5)
        self.assertIn(TT_TOI + ".lv-xanh .lv-canh{filter:drop-shadow(0 calc(17.17px*var(--k)) calc(40px*var(--k)) rgba(0,0,0,.45))}", self.css3d)
        self.assertIn(TT_TOI + ".lv-cau{background:radial-gradient(ellipse 30% 22% at 33% 24%,rgba(255,255,255,1),rgba(255,255,255,0)),"
                      "radial-gradient(circle at 50% 122%,rgba(111,149,237,.5),rgba(111,149,237,0) 50%),radial-gradient(circle at 37% 30%,"
                      "rgba(103,142,235,0) 30%,rgba(103,142,235,.1) 58%,rgba(103,142,235,.3) 84%,rgba(103,142,235,.46) 100%),#C7C7C7}", self.css3d)
        self.assertIn(TT_TOI + ".tay{background:radial-gradient(ellipse 34% 26% at 36% 26%,rgba(255,255,255,1),rgba(255,255,255,0)),"
                      "radial-gradient(circle at 38% 30%,rgba(103,142,235,0) 30%,rgba(103,142,235,.16) 58%,rgba(103,142,235,.46) 100%),#C7C7C7}", self.css3d)
        self.assertIn(TT_TOI + ".lv-cham{background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.6),rgba(255,255,255,0) 40%),"
                      "radial-gradient(circle at 45% 40%,#6F95ED 50%,#678EEB 100%)}", self.css3d)
        # Tối không thêm chuyển động, không !important; Sáng giữ nguyên
        toi = [l for l in self.css3d.split("\n") if l.startswith(TT_TOI)]
        self.assertTrue(toi)
        for l in toi:
            self.assertNotIn("animation", l)
            self.assertNotIn("!important", l)
        self.assertIn(":is(#s01,.lvn) .lv-xanh .lv-canh{filter:drop-shadow(0 0 1.5px #FFFFFF) drop-shadow(0 0 1.5px #FFFFFF) drop-shadow(0 0 8px rgba(255,255,255,.7))}", self.css3d)


CA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const o = () => g().con[0].con[0].con[0];
const chay = () => { const ds = HANG.splice(0); ds.forEach(x => x[1]()); return ds.length; };
const tt = () => o().className;
S.g = '02'; lvnVe();
a.dau = [tt(), o().con.map(x => x.className)];
lvLuotMoi('L1'); a.gui = tt();
lvSuKien({loai: 'buoc', ten: 'Đọc tệp'}); a.buoc = tt();
lvSuKien({loai: 'buoc_ct', ten: 'Đọc tệp', ct: 'x'}); a.buoc_ct = tt();
lvSuKien({loai: 'chu', them: 'Câu'}); a.chu = tt();
lvSuKien({loai: 'chu', them: ' tiếp'}); a.chu2 = [tt(), HANG.length];
lvnVe(); lvnVe(); a.doi_trang = tt();                              // V10: ve() khi đổi trang giữ
g().remove(); lvnVe(); a.dung_lai = [tt(), o().con.map(x => x.className)];   // dựng lại .lvn giữ trạng thái + bóng đất
lvLuotMoi('L1'); a.noi_lai = tt();                                 // moHt luot_dang cùng lượt: giữ
lvSuKien({loai: 'xong', tra_loi: {}}); a.xong = [tt(), HANG.length];
a.chay1 = chay(); a.sau_xong = tt();
lvLuotMoi('L2'); a.gui2 = tt();
lvSuKien({loai: 'loi'}); a.loi = tt(); a.chay2 = chay(); a.sau_loi = tt();
lvLuotMoi('L3'); lvSuKien({loai: 'lam_lai'}); a.lam_lai = tt();
lvSuKien({loai: 'dung', tra_loi: {}}); a.dung = [tt(), HANG.length];
// xong rồi lượt mới trước 1.700 ms: hẹn cũ bị hủy, không kéo về Nghỉ giữa lượt mới
lvLuotMoi('L4'); lvSuKien({loai: 'xong'}); lvLuotMoi('L5'); a.huy_hen = [tt(), HANG.length]; chay(); a.huy_hen.push(tt());
lvSuKien({loai: 'xyz'}); a.la = tt();
lvTheoLuot('cho'); a.dong = tt();
// màn 01: gỡ linh vật; sự kiện lượt khi không có .lvn không lỗi; về trang khác thì mang trạng thái đang có
S.g = '01'; lvnVe(); lvLuotMoi('L6'); lvSuKien({loai: 'chu'}); a.khong_lvn = g() ? 1 : 0;
S.g = '02'; lvnVe(); a.ve_lai = tt();
// Tối: lớp .lv-toi theo html.toi, đổi chế độ lúc đang mở
a.toi = [g().classList.contains('lv-toi')]; HTML.className = 'toi'; lvnMau(); a.toi.push(g().classList.contains('lv-toi'));
lvnVe(); a.toi.push(g().classList.contains('lv-toi')); HTML.className = ''; lvnMau(); a.toi.push(g().classList.contains('lv-toi'));
a.cac_tt = [...new Set(NHAT)].sort();
console.log(JSON.stringify(a));
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_trang_thai_theo_luot(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        dom = DOM
        cu = "const setTimeout = f => { HANG.push(f); };"
        self.assertEqual(dom.count(cu), 1)
        dom = dom.replace(cu, "let SO = 0; const setTimeout = (f, ms) => { HANG.push([++SO, f, ms]); return SO; };\n"
                              "const clearTimeout = i => { const j = HANG.findIndex(x => x[0] === i); if (j >= 0) HANG.splice(j, 1); };")
        dom += "const HTML = El('html'); document.documentElement = HTML; const NHAT = [];\n"
        # ghi mọi lớp dt-* từng đặt trên .lv-o (bắt 'chao' lọt ra ngoài màn 01)
        k = k.replace("function lvTheoLuot(tt) {", "function lvTheoLuot(tt) { NHAT.push(tt);")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(dom + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        D = "lv-o lv-xanh dt-"
        self.assertEqual(kq["dau"], [D + "cho", ["lv-dat", "lv-nguoi"]])   # V6 giữ bóng đất, V4 bỏ bệ, dấu xong / lỗi bỏ
        self.assertEqual(kq["gui"], D + "chay")
        self.assertEqual(kq["buoc"], D + "chay")
        self.assertEqual(kq["buoc_ct"], D + "chay")
        self.assertEqual(kq["chu"], D + "danglam")
        self.assertEqual(kq["chu2"], [D + "danglam", 0])
        self.assertEqual(kq["doi_trang"], D + "danglam")
        self.assertEqual(kq["dung_lai"], [D + "danglam", ["lv-dat", "lv-nguoi"]])
        self.assertEqual(kq["noi_lai"], D + "danglam")
        self.assertEqual(kq["xong"], [D + "xong", 1])
        self.assertEqual(kq["chay1"], 1)
        self.assertEqual(kq["sau_xong"], D + "cho")   # 1.700 ms (mã gốc pet.js 259)
        self.assertEqual(kq["gui2"], D + "chay")
        self.assertEqual(kq["loi"], D + "loi")
        self.assertEqual(kq["chay2"], 1)
        self.assertEqual(kq["sau_loi"], D + "cho")    # TẠM HC-C10-11
        self.assertEqual(kq["lam_lai"], D + "chay")
        self.assertEqual(kq["dung"], [D + "cho", 0])  # TẠM HC-C10-10, mã gốc: Dừng → nghỉ
        self.assertEqual(kq["huy_hen"], [D + "chay", 0, D + "chay"])
        self.assertEqual(kq["la"], D + "chay")
        self.assertEqual(kq["dong"], D + "cho")
        self.assertEqual(kq["khong_lvn"], 0)
        self.assertEqual(kq["ve_lai"], D + "danglam")
        self.assertEqual(kq["toi"], [False, True, True, False])
        self.assertEqual(kq["cac_tt"], ["chay", "cho", "danglam", "loi", "xong"])   # 0 "chao"


if __name__ == "__main__":
    unittest.main()
