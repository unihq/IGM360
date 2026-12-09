"""Bài kiểm 0.11.0 cụm ⑩ T10-04 – cỡ linh vật 44–150 ở Cài đặt › Linh vật.

Căn cứ:
- QĐ431 + đính chính 25/11/2026 22:08: thanh trượt 44–150; 04 mức Nhỏ 52 · Vừa 72 · Lớn 96 · Rất lớn 124 CHỈ là tên trên nhãn cạnh
  thanh ("tên mức gần nhất · số px"), 0 nút; mặc định 72; ngoài 44–150 thì kẹp; lưu trên trình duyệt.
- Tasklist_0110 T10-04: lưu trình duyệt, kẹp 44–150; KHÔNG lưu máy chủ.
- QĐ692 bản vẽ DM lv_cd.js 48 (icon scaling I03, chữ L03 "Kích cỡ", L04 "Linh vật ở mép màn đổi cỡ ngay khi kéo.", nhãn đọc L14
  "Kích cỡ linh vật", nhãn "Vừa · 72 px"); lv_noi.js 117–119 (mặc định máy tính 72, điện thoại 52; điện thoại hiện tối đa 100).
- CPO CHỐT 129 R1 bước 02 · R2 theo L03 + DM (0 chữ ở 02 đầu thanh) · R3 01 khóa chung igm360_lv_co, điện thoại hiện tối đa 100,
  thanh + nhãn giữ số đã chọn · R4 kẹp 44–150 rồi làm tròn về bước 02 tính từ 44, cách đều lấy số lớn ('96.6' → 96, '97' → 98) ·
  R5 đổi cỡ khi đang bước ra giữ thế ra.
- QĐ701: màn Trò chuyện (08) lúc nép hiện min(cỡ, 72), bước ra đúng cỡ đã chọn; màn khác nép 48% đúng cỡ.
- CDO 129.Sansang_T1004 C1–C12 (số đo phần tử thật trên Edge – bài này giữ hợp đồng). Nép điện thoại cỡ lớn che nút: chờ HC-C10-13.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import DOM, KHOI_A, KHOI_B, CSS_A, CSS_B, khoi

L04 = "Linh vật ở mép màn đổi cỡ ngay khi kéo."


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.k = khoi(cls.app, KHOI_A, KHOI_B)
        cls.css = khoi(cls.ix, CSS_A, CSS_B)

    def test_chu_va_khoa(self):   # QĐ692 L03, L04, L14; QĐ431 04 mức; R3 khóa chung
        self.assertIn("const CHU_LVCO = {ten: 'Kích cỡ', phu: '" + L04 + "', doc: 'Kích cỡ linh vật'};", self.k)
        self.assertIn("const LV_CO = {ky: 'igm360_lv_co', min: 44, max: 150, buoc: 2, tranDt: 100, nep08: 72, hien: 72,\n"
                      "  muc: [[52, 'Nhỏ'], [72, 'Vừa'], [96, 'Lớn'], [124, 'Rất lớn']]};", self.k)
        for cam in ("api(", "fetch(", "EventSource", "XMLHttpRequest", "sessionStorage"):   # không lưu máy chủ
            self.assertNotIn(cam, self.k, cam)

    def test_dong_kich_co_trong_ngan(self):   # C1, C2, C3 (0 nút mức), R2 (0 chữ 02 đầu thanh)
        v = khoi(self.app, "function veLinhVat() {", "\n}\n")
        self.assertIn("icCg('scaling') + '<span class=\"cg-tt\">' + CHU_LVCO.ten + '<span class=\"cg-pt\">' + cum(CHU_LVCO.phu) + '</span></span>"
                      "<span class=\"lv-tt\"><input type=\"range\" id=\"lv-co\" min=\"' + LV_CO.min + '\" max=\"' + LV_CO.max + '\" step=\"' + LV_CO.buoc + '\" "
                      "value=\"' + co + '\" aria-label=\"' + CHU_LVCO.doc + '\" aria-valuetext=\"' + lvCoNhan(co) + '\">"
                      "<span class=\"lv-so\" id=\"lv-co-so\" aria-hidden=\"true\">' + lvCoNhan(co) + '</span></span></div>'", v)
        self.assertLess(v.index("icCg('power')"), v.index("icCg('scaling')"))   # thứ tự Linh vật · (Hình) · Kích cỡ
        self.assertIn("const co = lvCoChon(lvnDoc(LV_CO.ky), lvnDt());", v)
        # T10-06 (QĐ429, QĐ569 (7), bản vẽ DM lv_cd.js 46; Tasklist T10-06): dòng Hình thêm đúng 02 nút "Tải ảnh lên", "Về linh vật gốc";
        # dòng Kích cỡ vẫn 0 nút mức (bật / tắt + 02 nút Hình = 03)
        self.assertEqual(v.count("<button"), 3)
        self.assertEqual(re.findall(r"<button[^>]*?(data-lv[a-z-]+)", v), ["data-lvgat", "data-lvanh-tai", "data-lvanh-goc"])
        self.assertIn("document.addEventListener('input', ev => { if (ev.target && ev.target.id === 'lv-co') lvCoKeo(ev.target); });", self.app)
        self.assertIn("ICON.scaling = ICON.scaling || svgLucide('scaling', ['M12 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7', "
                      "'M14 15H9v-5', 'M16 3h5v5', 'M21 3 9 15']);", self.app)   # QĐ692 I03 (Lucide ISC, nét theo bản vẽ DM lc_lv.js)

    def test_css_thanh_truot(self):   # bản vẽ DM lv_noi.js 41–43; C5 vòng tiêu điểm; C11 0 tràn ngang
        for d in ("#ngan-linhvat .lv-tt{display:flex;align-items:center;gap:12px;flex:1 1 380px;justify-content:flex-end;min-width:0}",
                  "#ngan-linhvat .lv-tt input[type=range]{flex:1;min-width:0;max-width:320px;margin:0;accent-color:var(--xanh)}",
                  "#ngan-linhvat .lv-tt input[type=range]:focus-visible{outline:2px solid var(--xanh-chu);outline-offset:2px}",
                  "#ngan-linhvat .lv-so{min-width:118px;text-align:right;font-size:14px;color:var(--chu);font-variant-numeric:tabular-nums}"):
            self.assertIn(d, self.css)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", self.css))   # 0 mã màu ngoài :root
        self.assertNotIn("transition:width", self.css)   # C12: đổi cỡ 0 chuyển cảnh


CA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const nut = () => g().con[0];
const co = () => [g().style.p['--co'], g().style.p['--k']];
S.g = '02'; S.trang = '03';
// vắng khóa: máy tính 72, điện thoại 52 (R3)
lvnVe(); a.mac_mt = co(); innerWidth = 390; lvnVe(); a.mac_dt = co(); innerWidth = 1440;
// C7 + R4: khóa → cỡ (máy tính)
a.khoa = {}; for (const v of ['xyz', '{', '-5', 'NaN', '', 'null', '0', ' ', 'Infinity', '1.5', '30', '44', '45', '96.6', '97', '149', '150', '200', ' 80 ', '1e2'])
  a.khoa[v] = lvCoChon(v, false);
a.khoa_dt = [lvCoChon('xyz', true), lvCoChon(null, true), lvCoChon('150', true)];
// C3: tên mức gần nhất, cách đều lấy mức nhỏ
a.ten = {}; for (const v of [44, 52, 62, 63, 72, 84, 85, 96, 110, 111, 124, 150]) a.ten[v] = lvCoNhan(v);
// C4: cỡ hiện – máy tính = giá trị; điện thoại = min(giá trị, 100); thanh / nhãn giữ số đã chọn
KHO.igm360_lv_co = '150'; lvnVe(); a.mt150 = co(); innerWidth = 390; lvnVe(); a.dt150 = co();
KHO.igm360_lv_co = '96'; lvnVe(); a.dt96 = co(); innerWidth = 1440;
// kéo thanh: lưu khóa (chuỗi số), nhãn + nhãn đọc, linh vật đổi ngay; đang bước ra thì giữ thế ra (R5); 0 API
nut().phat('click'); const R = {value: '124', attrs: {}, setAttribute(k, v) { this.attrs[k] = String(v); }};
a.keo = [lvCoKeo(R), KHO.igm360_lv_co, co(), g().dataset.ra, R.attrs['aria-valuetext']];
R.value = '97'; a.keo97 = [lvCoKeo(R), KHO.igm360_lv_co]; nut().phat('click');
// QĐ701: Trò chuyện (08) nép min(cỡ, 72); bước ra đúng cỡ; bấm lại / Esc / thả sau kéo → nép 72; màn khác đúng cỡ
KHO.igm360_lv_co = '150'; S.trang = '08'; lvnVe(); a.t08 = [co()[0], g().dataset.ra];
nut().phat('click'); a.t08ra = [co()[0], g().dataset.ra]; nut().phat('click'); a.t08nep = co()[0];
nut().phat('click'); nut().phat('keydown', {key: 'Escape'}); a.t08esc = co()[0];
nut().phat('click'); nut().phat('pointerdown', {button: 0, pointerId: 7, clientX: 1430, clientY: 450});
nut().phat('pointermove', {pointerId: 7, clientX: 1430, clientY: 300}); nut().phat('pointerup', {pointerId: 7, clientX: 1430, clientY: 300});
a.t08tha = [co()[0], g().dataset.ra]; HANG.splice(0).forEach(f => f());
KHO.igm360_lv_co = '44'; lvnVe(); a.t08_44 = co()[0];
KHO.igm360_lv_co = '150'; innerWidth = 390; lvnVe(); a.t08dt = co()[0]; nut().phat('click'); a.t08dtra = co()[0]; nut().phat('click');
innerWidth = 1440; S.trang = '03'; lvnVe(); a.t03 = co()[0];
// QĐ767 (HC-C10-13 A; GitHub #329 M01H_p09_150 414 đè tab Chung): điện thoại MỌI màn nép min(cỡ, 72), bước ra đúng cỡ
// (tối đa 100), bấm lại nép 72; cỡ nhỏ hơn 72 giữ nguyên; máy tính màn khác vẫn đúng cỡ (QĐ701 chỉ màn 08)
innerWidth = 390; a.dt_nep = {}; for (const t of ['03', '09', '13']) { S.trang = t; KHO.igm360_lv_co = '150'; lvnVe(); const n = co()[0];
  nut().phat('click'); const r = co()[0]; nut().phat('click'); const l = co()[0]; KHO.igm360_lv_co = '52'; lvnVe(); a.dt_nep[t] = [n, r, l, co()[0]]; }
innerWidth = 1440; S.trang = '09'; KHO.igm360_lv_co = '150'; lvnVe(); a.mt09 = co()[0]; S.trang = '03';
// C9: điện thoại kẹp theo cỡ đang hiện (tâm ≥ đáy thanh trên + cỡ hiện / 2 + 08)
const THANH = {};
document.querySelector = q => (q === '#s01 .sk-dt .lv-o' ? null : THANH[q] || null);
innerWidth = 390; innerHeight = 844;
THANH['header.thanh-tren'] = {getBoundingClientRect: () => ({top: 0, bottom: 56, height: 56})};
THANH['nav.tab-duoi'] = {getBoundingClientRect: () => ({top: 784, bottom: 844, height: 60})};
a.bien = {}; for (const v of ['44', '150']) { KHO.igm360_lv_co = v; KHO.igm360_lv_y = '0'; lvnVe(); a.bien[v] = g().style.top; }
// trình duyệt chặn lưu: không lỗi, mặc định
localStorage.getItem = () => { throw new Error('chan'); }; localStorage.setItem = () => { throw new Error('chan'); };
innerWidth = 1440; lvnVe(); R.value = '100'; a.chan = [co()[0], lvCoKeo(R), co()[0]];   // chặn lưu: chỉ mất phần nhớ, cỡ vẫn đổi trong phiên
a.api = A.api; a.ky = Object.keys(KHO).sort();
console.log(JSON.stringify(a));
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_co_theo_khoa_thanh_va_trang(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(DOM + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        self.assertEqual(kq["mac_mt"], ["72px", "0.3495"])
        self.assertEqual(kq["mac_dt"], ["52px", "0.2524"])
        mac = {v: 72 for v in ("xyz", "{", "-5", "NaN", "", "null", "0", " ", "Infinity")}
        mac.update({"1.5": 44, "30": 44, "44": 44, "45": 46, "96.6": 96, "97": 98, "149": 150, "150": 150, "200": 150, " 80 ": 80, "1e2": 100})
        self.assertEqual(kq["khoa"], mac)
        self.assertEqual(kq["khoa_dt"], [52, 52, 150])   # điện thoại: mặc định 52; số đã chọn giữ (hiện tối đa 100 ở linh vật)
        self.assertEqual(kq["ten"], {"44": "Nhỏ · 44 px", "52": "Nhỏ · 52 px", "62": "Nhỏ · 62 px", "63": "Vừa · 63 px", "72": "Vừa · 72 px",
                                     "84": "Vừa · 84 px", "85": "Lớn · 85 px", "96": "Lớn · 96 px", "110": "Lớn · 110 px",
                                     "111": "Rất lớn · 111 px", "124": "Rất lớn · 124 px", "150": "Rất lớn · 150 px"})
        self.assertEqual(kq["mt150"], ["150px", "0.7282"])
        self.assertEqual(kq["dt150"], ["72px", "0.3495"])   # QĐ767: điện thoại nép min(cỡ, 72); bước ra tối đa 100 ở dt_nep
        self.assertEqual(kq["dt96"], ["72px", "0.3495"])
        self.assertEqual(kq["keo"], [124, "124", ["124px", "0.6019"], "1", "Rất lớn · 124 px"])
        self.assertEqual(kq["keo97"], [98, "98"])
        self.assertEqual(kq["t08"], ["72px", "0"])
        self.assertEqual(kq["t08ra"], ["150px", "1"])
        self.assertEqual(kq["t08nep"], "72px")
        self.assertEqual(kq["t08esc"], "72px")
        self.assertEqual(kq["t08tha"], ["72px", "0"])
        self.assertEqual(kq["t08_44"], "44px")
        self.assertEqual(kq["t08dt"], "72px")
        self.assertEqual(kq["t08dtra"], "100px")
        self.assertEqual(kq["t03"], "150px")
        for t in ("03", "09", "13"):   # QĐ767: điện thoại mọi màn nép min(cỡ, 72); bước ra 100; bấm lại 72; cỡ 52 giữ 52
            self.assertEqual(kq["dt_nep"][t], ["72px", "100px", "72px", "52px"], t)
        self.assertEqual(kq["mt09"], "150px")   # máy tính màn khác 08: đúng cỡ (QĐ701)
        self.assertEqual(kq["bien"], {"44": "10.19%", "150": "13.51%"})   # (56 + 22 + 8) / 844 · (56 + 50 + 8) / 844
        self.assertEqual(kq["chan"], ["98px", 100, "100px"])   # chặn lưu: giữ cỡ vừa kéo trong phiên (98 ở keo97), kéo tiếp vẫn đổi
        self.assertEqual(kq["api"], 0)
        self.assertEqual(kq["ky"], ["igm360_lv_ben", "igm360_lv_co", "igm360_lv_y"])   # 0.11.2 T11-04 (QĐ795): + khóa mép igm360_lv_ben (ghi khi thả)


if __name__ == "__main__":
    unittest.main()
