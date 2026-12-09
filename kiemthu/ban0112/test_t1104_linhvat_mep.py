"""Bài kiểm 0.11.2 T11-04 – linh vật đổi mép trái / phải (QĐ795, QĐ798; QĐ778 kéo tránh; CPO 09/12/2026 09:27 (a) điện thoại không chừa
lề trái, (b) máy tính không kẹp theo thanh trái; CSS theo CDO VE-0111-CDO).

- Khóa trình duyệt igm360_lv_ben = trai / phai; vắng, lạ, chặn lưu → phai; lưu khi thả, không lưu lúc kéo.
- Kéo qua nửa màn thì đổi mép (data-ben); thả cách mép > nửa cỡ đang hiện thì đứng ngoài (data-ngoai="1"), sát mép thì nép (data-ngoai="0").
- data-ngoai tách khỏi data-ra (menu T10-08): đóng menu khi đang đứng ngoài thì vẫn đứng ngoài; hủy kéo trả mép, thế đứng cũ.
- Đứng ngoài = đủ cỡ (điện thoại / màn 08 không thu về 72); lề phải trang máy tính chỉ chừa khi ở mép phải.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import CSS_A, CSS_B, DOM, KHOI_A, KHOI_B, L01, khoi
from kiemthu.ban0111.test_sua1013_hep import chay as chay_cum

GOC = Path(__file__).resolve().parents[2]

# document.querySelectorAll giả: ghi lề phải các trang (lvnLe)
THEM = r"""
const TRANG = {style: {}};
document.querySelectorAll = q => (q === '.trang:not(#p08)' ? [TRANG] : []);
"""

CA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const nut = () => g().con[0];
const xa = () => HANG.splice(0).forEach(f => f());
const keo = (id, x0, x, y, huy) => { nut().phat('pointerdown', {pointerId: id, button: 0, clientX: x0, clientY: 450});
  nut().phat('pointermove', {pointerId: id, clientX: x, clientY: y}); const giua = [g().dataset.ben, g().dataset.keo];
  nut().phat(huy ? 'pointercancel' : 'pointerup', {pointerId: id, clientX: x, clientY: y}); xa(); return giua; };
const tt = () => [g().dataset.ben, g().dataset.ngoai || null, g().dataset.ra, KHO.igm360_lv_ben || null];
S.g = '02';
lvnVe(); a.mac = tt();
KHO.igm360_lv_ben = 'trai'; lvnVe(); a.doc_trai = g().dataset.ben;
KHO.igm360_lv_ben = 'giua'; lvnVe(); a.doc_la = g().dataset.ben;
delete KHO.igm360_lv_ben; lvnVe();
// máy tính 1440, cỡ 72: kéo sang nửa trái, thả cách mép 300 → đứng ngoài mép trái, lưu mép
a.keo_trai = keo(1, 1430, 300, 450); a.tha_trai = tt(); a.le_trai = TRANG.style.paddingInlineEnd;
// bấm: mở menu (ra 1), bấm lại đóng menu → vẫn đứng ngoài (không nép)
nut().phat('click'); a.mo = tt(); nut().phat('click'); a.dong = tt();
// ném sát mép trái (cách 10 < 36) → nép
keo(2, 300, 10, 300); a.sat_trai = tt();
// hủy kéo: đang trai + nép, kéo sang phải rồi hủy → trả trai, nép, chỗ cũ
keo(3, 10, 1200, 600, true); a.huy = [...tt(), g().style.top];
// đứng ngoài rồi hủy kéo → giữ đứng ngoài
keo(4, 10, 400, 300); keo(5, 400, 1300, 300, true); a.huy_ngoai = tt();
// ném sát mép phải → mép phải, nép; lề phải trang theo cỡ 150 = round(150 × 0,52) − 30 = 48
KHO.igm360_lv_co = '150'; lvnVe(); keo(6, 400, 1435, 450); a.sat_phai = tt(); a.le_phai = TRANG.style.paddingInlineEnd;
keo(9, 1435, 500, 450); a.le_trai150 = [g().dataset.ben, TRANG.style.paddingInlineEnd]; keo(10, 500, 1435, 450);   // cỡ 150 mép trái: bỏ lề
// điện thoại 390, cỡ 150 (hiện tối đa 100): nép 72; thả giữa màn (cách mép 195 > 36) → đứng ngoài đủ 100
innerWidth = 390; lvnVe(); a.dt_nep = g().style.p['--co']; keo(7, 385, 195, 400); a.dt_ngoai = [g().dataset.ngoai, g().style.p['--co']];
keo(8, 195, 5, 400); a.dt_sat = [g().dataset.ben, g().dataset.ngoai, g().style.p['--co']];
// chặn lưu: đọc lỗi → phai
innerWidth = 1440; localStorage.getItem = () => { throw new Error('chan'); }; lvnVe(); a.chan = g().dataset.ben;
a.api = A.api;
console.log(JSON.stringify(a));
"""


class KiemHopDong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.k = khoi(cls.app, KHOI_A, KHOI_B)
        cls.css = khoi(kn_node.doc("index.html"), CSS_A, CSS_B)
        cls.ix = kn_node.doc("index.html")

    def test_khoa_va_chu(self):
        self.assertIn("const LVN_BEN = 'igm360_lv_ben';", self.k)
        self.assertIn("const lvnBen = () => (lvnDoc(LVN_BEN) === 'trai' ? 'trai' : 'phai');", self.k)
        self.assertEqual(self.k.count("lvnGhi(LVN_BEN"), 1)   # chỉ ghi khi thả
        self.assertIn("phu: '" + L01 + "'};", self.k)
        self.assertNotIn("TẠM", khoi(self.k, "const CHU_LVN = {", "};"))   # TẠM của khối giữ 01 chỗ (test_t1003)
        self.assertNotIn("igm360_lv_ben", self.app.replace(self.k, ""))   # khóa chỉ ở khối linh vật nổi

    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_dong_phu_khong_ngat_cum(self):   # CDO SOAT-0112-CDO-CUM (đo 08 khổ): 03 chữ mới giữ liền cụm bằng U+00A0 đặt trong chữ
        app = kn_node.doc("app.js")
        nguon = [re.search(r"^  phu: '(Nổi ở[^']+)'", app, re.M).group(1),
                 re.search(r"^  loi: '(Giọng[^']+)'", app, re.M).group(1),
                 re.search(r'^  \'7\': \["(Chữ[^"]+)"\]', app, re.M).group(1)]
        kq = chay_cum("console.log(JSON.stringify([" + ", ".join("'" + x + "'" for x in nguon) + "].map(s => [s, cum(s)])));")
        mong = ["Nổi ở~mép~màn~hình mọi~trang, đổi~vẻ~mặt theo~việc~AI đang~làm. Bấm~để~mở menu~nhanh; kéo~để~đổi~chỗ, "
                "thả~sát~mép thì~nép~vào.",
                "Giọng~đọc đã~chọn chưa~phát~được. Bấm~thử~lại sau~ít~phút.",
                "Chữ~câu~trả~lời được~gửi~tới Microsoft để~đọc thành~tiếng."]
        for (that, qua_cum), m in zip(kq, mong):
            self.assertEqual(that, m.replace("~", "\u00a0"))
            self.assertEqual(qua_cum, that)   # cum() không đổi thêm chỗ ngắt (không thêm CUM chung)
        for c in ("'thành tiếng'", "'theo việc AI'", "'vẻ mặt'", "'sát mép'", "'nép vào'"):
            self.assertNotIn("CUM.push(" + c, app)
        self.assertNotIn("CUM.unshift(", app)

    def test_css_mep_trai(self):
        c = self.css
        for dong in ('.lvn[data-ben="trai"]{right:auto;left:0}', '.lvn[data-ben="trai"] .lvn-than{transform:translateX(-48%)}',
                     '.lvn[data-ngoai="1"] .lvn-than{transform:none}', '.lvn.dt[data-ben="trai"][data-ra="1"]{right:auto;left:12px}'):
            self.assertIn(dong, c)
        # cùng độ ưu tiên: dòng nép trái phải đứng trước dòng transform:none (bước ra, kéo)
        self.assertLess(c.index('.lvn[data-ben="trai"] .lvn-than{'), c.index('.lvn[data-ra="1"] .lvn-than,.lvn[data-keo] .lvn-than{transform:none}'))
        self.assertLess(c.index('.lvn[data-ben="trai"] .lvn-than{'), c.index('.lvn[data-ngoai="1"] .lvn-than{transform:none}'))
        self.assertIn('.lvn[data-ben="trai"] .lvn-menu{right:auto;left:calc(100% + 10px)}', self.ix)
        self.assertNotIn('left:38px', c)   # (a) điện thoại không chừa lề trái

    def test_khong_kep_thanh_trai(self):   # (b) lvnBien không đo thanh trái
        bien = self.k[self.k.index("function lvnBien(dt, co) {"):]
        bien = bien[:bien.index("\n}\n")]
        self.assertNotIn("nav.menu", bien)
        self.assertNotIn("ben", bien)

    def test_nguon_va_huong_dan(self):
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        dong = [d for d in sn.splitlines() if "0.11.2 T11-04" in d]
        self.assertEqual(len(dong), 1)
        self.assertIn("86e93eb5", dong[0])
        self.assertIn("pet.js", dong[0])
        ag = (GOC / "maychu" / "web" / "giaodien" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("igm360_lv_ben", ag)


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_hanh_vi(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(DOM + THEM + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        self.assertEqual(kq["mac"], ["phai", None, "0", None])
        self.assertEqual(kq["doc_trai"], "trai")
        self.assertEqual(kq["doc_la"], "phai")
        self.assertEqual(kq["keo_trai"], ["trai", "1"])             # đang kéo: đổi mép, chưa lưu
        self.assertEqual(kq["tha_trai"], ["trai", "1", "0", "trai"])
        self.assertEqual(kq["le_trai"], "")                          # mép trái: không chừa lề phải
        self.assertEqual(kq["mo"], ["trai", "1", "1", "trai"])
        self.assertEqual(kq["dong"], ["trai", "1", "0", "trai"])     # đóng menu, vẫn đứng ngoài
        self.assertEqual(kq["sat_trai"], ["trai", "0", "0", "trai"])
        self.assertEqual(kq["huy"], ["trai", "0", "0", "trai", "33.33%"])
        self.assertEqual(kq["huy_ngoai"], ["trai", "1", "0", "trai"])
        self.assertEqual(kq["sat_phai"], ["phai", "0", "0", "phai"])
        self.assertEqual(kq["le_phai"], "48px")
        self.assertEqual(kq["le_trai150"], ["trai", ""])
        self.assertEqual(kq["dt_nep"], "72px")
        self.assertEqual(kq["dt_ngoai"], ["1", "100px"])
        self.assertEqual(kq["dt_sat"], ["trai", "0", "72px"])
        self.assertEqual(kq["chan"], "phai")
        self.assertEqual(kq["api"], 0)


if __name__ == "__main__":
    unittest.main()
