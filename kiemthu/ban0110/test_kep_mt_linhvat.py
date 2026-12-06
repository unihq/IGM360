"""Bài kiểm KEP-MT (CPO 06/12/2026, QĐ723) – kẹp trên của linh vật nổi ở máy tính không che cụm nút đầu màn.

Căn cứ:
- QĐ424 "không che nút"; QĐ442 đk 1 (kẹp theo thanh đo thật, như điện thoại – CPO T1001-KEP-DT).
- CDO 126.Sansang_T1001 mục 10 (PT-126-MT trên c869c03): kéo sát mép trên (kẹp 0,06), cỡ 72, linh vật nép đè nút "Chế độ màu"
  (cụm .vi-tri y 19–55): trang 08 448 px², trang 09 16 px². Công thức: tâm ≥ đáy cụm (đo khi chạy) + cỡ / 2 + 08; dưới giữ 0,94.
- Không đổi kẹp điện thoại, lề nép (QĐ767 làm ở commit riêng).
Số đo phần tử thật (0 px² đè ở 1440 / 1024, trang 08, 09): lượt M01K trong kiemthu/giaodien (ca_giaodien.mjs, maythu_ci.py).
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import DOM, KHOI_A, KHOI_B, khoi

CA = r"""
const a = {}; const g = () => document.getElementById('lvn'); const nut = () => g().con[0];
const THANH = {}; document.querySelector = q => (q === '#s01 .sk-dt .lv-o' ? MAU : THANH[q] || null);
const VT = (t, b) => ({getBoundingClientRect: () => ({top: t, bottom: b, height: b - t})});
S.g = '02'; a.mt = {};
for (const [w, h] of [[1440, 900], [1024, 768]]) {
  innerWidth = w; innerHeight = h; THANH['.vi-tri'] = VT(19, 55);
  const r = [];
  for (const v of ['0', '0.5', '1']) { KHO.igm360_lv_y = v; lvnVe(); r.push(g().style.top); }
  nut().phat('pointerdown', {button: 0, pointerId: 5, clientX: w - 10, clientY: h / 2}); nut().phat('pointermove', {pointerId: 5, clientX: w - 10, clientY: 2});
  r.push(g().style.top); nut().phat('pointerup', {pointerId: 5, clientX: w - 10, clientY: 2}); r.push(KHO.igm360_lv_y); HANG.splice(0).forEach(f => f());
  r.push(lvnBien(false, 150).map(x => +x.toFixed(4)));
  a.mt[w] = r;
}
innerWidth = 1440; innerHeight = 900; KHO.igm360_lv_y = '0';
THANH['.vi-tri'] = VT(400, 436); lvnVe(); a.xa = g().style.top;
THANH['.vi-tri'] = VT(0, 0); lvnVe(); a.an = g().style.top;
delete THANH['.vi-tri']; lvnVe(); a.vang = g().style.top;
innerHeight = 100; THANH['.vi-tri'] = VT(19, 55); a.thap = lvnBien(false, 72);
innerWidth = 390; innerHeight = 844; THANH['.vi-tri'] = VT(0, 300); KHO.igm360_lv_y = '0'; lvnVe(); a.dt = g().style.top;
console.log(JSON.stringify(a));
"""


class KiemHopDong(unittest.TestCase):
    def test_do_cum_nut_trong_lvnbien(self):   # đo 01 lần mỗi lần vẽ (lvnBien), không đo lúc kéo; dưới giữ 0,94
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        i = k.index("function lvnBien(dt, co) {")
        bien = k[i:k.index("\n}\n", i) + 2]
        self.assertIn("    const vt = khung('.vi-tri');\n", bien)
        self.assertIn("    if (vt && vt['top'] < H / 3) a = Math.min(z, Math.max(a, (vt.bottom + co / 2 + 8) / H));\n", bien)
        self.assertIn("  let a = .06, z = .94;\n", bien)


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_hanh_vi(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(DOM + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        # 1440 × 900: (55 + 36 + 8) / 900 = 0,11; cỡ 150: (55 + 75 + 8) / 900 = 0,1533
        self.assertEqual(kq["mt"]["1440"], ["11.00%", "50.00%", "94.00%", "11.00%", "0.11", [0.1533, 0.94]])
        # 1024 × 768: 99 / 768 = 0,1289; cỡ 150: 138 / 768 = 0,1797
        self.assertEqual(kq["mt"]["1024"], ["12.89%", "50.00%", "94.00%", "12.89%", "0.1289", [0.1797, 0.94]])
        self.assertEqual([kq["xa"], kq["an"], kq["vang"]], ["6.00%", "6.00%", "6.00%"])   # cụm dời xuống / ẩn / vắng: như cũ
        self.assertEqual(kq["thap"], [0.94, 0.94])   # màn quá thấp: không vượt kẹp dưới
        self.assertEqual(kq["dt"], "6.00%")   # điện thoại không dùng cụm .vi-tri (giữ T1001-KEP-DT)


if __name__ == "__main__":
    unittest.main()
