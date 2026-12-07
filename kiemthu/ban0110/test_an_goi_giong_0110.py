"""Bài kiểm 0.11.0 – đóng bản (QĐ780): chưa có cuộc gọi giọng (T10-12 dời 0.11.1) nên mục "Gọi bằng giọng" ẩn hẳn ở menu nhanh
linh vật và bộ chọn Thêm mục (tập `LVM_AN`, `lvmMuc` trả null); mục khác giữ nguyên; máy chủ vẫn nhận mã `goi_giong`
(menu_linhvat.HANHDONG_CO) để bản sau chỉ cần bỏ khỏi tập.
QĐ782 (anh 07/12/2026 "B. Ẩn tới 0.11.1"): bản 0.11.1 có gọi giọng (T10-12a, T10-12b) thì hiện lại – tập LVM_AN rỗng, mục hiện ở menu
nhanh và bộ chọn Thêm mục; các bài dưới đổi theo QĐ782.
Chạy `lvmMuc` thật của app.js bằng node (kn_node), không trình duyệt. 0 CLI thật, 0 mạng.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from maychu.hethong.caidat import menu_linhvat


def khoi(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


def dong(js, dau):
    i = js.index(dau)
    return js[i:js.index("\n", i)]


CHAY = r"""
const c = {anToan: false, ten: () => 'Màn', man: () => true, mic: true, micBat: false, nhanh: true, ht: true};
const kq = {an: [...LVM_AN], muc: {}};
for (const ma of Object.keys(LVM_HD)) { const v = lvmMuc({loai: 'hanhdong', ma}, c); kq.muc[ma] = v ? v.nhan : null; }
const ds = [{loai: 'hanhdong', ma: 'goi_giong'}, {loai: 'hanhdong', ma: 'thong_bao'}, {loai: 'man', ma: '08'}];
kq.menu = ds.map(x => [x, lvmMuc(x, c)]).filter(x => x[1]).map(x => x[0].ma);   // cùng cách lọc của menu nhanh (lvmVe)
console.log(JSON.stringify(kq));
"""


class AnGoiGiong0110(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = kn_node.doc("app.js")
        cls.js = js
        phan = [khoi(js, "const CHU_G3 = {", "]};"), khoi(js, "const CHU_LVM = {", "};"),
                khoi(js, "const LVM_HD = {", "};"), dong(js, "const LVM_AN = "), dong(js, "const LVM_ANTOAN = "),
                dong(js, "const lvmTen = "), khoi(js, "function lvmMuc(m, c) {", "\n}\n"), CHAY]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "an_goi_giong.js"
            p.write_text("\n".join(phan), encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        cuoi = (r.stdout.strip().splitlines() or [""])[-1]
        cls.kq = json.loads(cuoi) if cuoi.startswith("{") else {"LOI": r.stderr[-1500:]}

    def test_chay_duoc(self):
        self.assertNotIn("LOI", self.kq)

    def test_tap_an_chi_goi_giong(self):
        self.assertEqual(self.kq["an"], [])   # QĐ782: 0.11.1 hiện lại

    def test_lvmmuc_an_goi_giong_giu_muc_khac(self):
        m = self.kq["muc"]
        self.assertEqual(m["goi_giong"], "Gọi bằng giọng")   # QĐ782: 0.11.1 hiện lại
        self.assertEqual(sorted(k for k, v in m.items() if v), sorted(m))
        self.assertEqual(m["thong_bao"], "Thông báo")

    def test_menu_nhanh_bo_muc(self):
        self.assertEqual(self.kq["menu"], ["goi_giong", "thong_bao", "08"])   # QĐ782: 0.11.1 hiện lại

    def test_bo_chon_va_menu_di_qua_lvmmuc(self):   # 02 chỗ hiện mục đều lọc theo lvmMuc nên mục ẩn không ra
        chon = khoi(self.js, "function lvtChonHtml() {", "\n}\n")
        self.assertIn("const v = lvmMuc(m, c); if (!v) return '';", chon)
        self.assertRegex(self.js, r"\.map\(x => \[x, lvmMuc\(x, c\)\]\)\.filter\(x => x\[1\]\)")

    def test_may_chu_van_nhan_ma(self):   # bản sau bật lại chỉ cần bỏ khỏi LVM_AN
        self.assertIn("goi_giong", menu_linhvat.HANHDONG_CO)


if __name__ == "__main__":
    unittest.main()
