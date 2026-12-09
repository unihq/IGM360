"""Bài kiểm 0.11.0 P7 – T01-0110 (QA): bấm tin chuông `hoso_vuot` (hồ sơ vượt mức gửi AI) mở màn 27 "Kỹ năng, quy tắc".

QĐ700 (1): "bấm mở màn 27 Kỹ năng, quy tắc". Máy chủ: `thongbao.LOAI["hoso_vuot"]` màn đích "27" → giao diện vẽ tin chuông
`data-di="27"` (dongTb) → nhánh bấm `d.di` đặt S.trang = '27' và nạp màn (napKynang); ve() hiện `#p27` (lớp `.trang`).
Trước P7 (mã 039a2b0) màn đích 27 chưa có: S.trang = '27' nhưng không có trang, không nạp.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc
from maychu.hethong.giamsat import thongbao


class KiemT01(unittest.TestCase):
    def test_t01_loai_hoso_vuot_mo_27(self):
        self.assertEqual(thongbao.LOAI["hoso_vuot"][2], "27")
        self.assertEqual(thongbao.LOAI["hoso_vuot"][4], "Kỹ năng, quy tắc")   # nơi mở = tên màn 27 (QĐ638)

    def test_t01_dong_tin_mang_man_dich(self):
        js = doc("app.js")
        self.assertIn("'<button class=\"tha-muc tb-dong' + (x.moi ? ' moi' : '') + '\" data-di=\"' + esc(x.di) + '\"'", js)
        html = doc("index.html")
        self.assertEqual(len(re.findall(r'<div class="trang" id="p27" hidden>', html)), 1)   # ve(): $$('.trang') hiện đúng 'p' + S.trang

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_t01_bam_tin_chuong_mo_man27(self):
        js = doc("app.js").split("\n")
        i = next(k for k, l in enumerate(js) if l.startswith("  else if (d.di) {"))
        nhanh = "\n".join(js[i:i + 2]).strip()
        self.assertTrue(nhanh.startswith("else if (d.di) {") and nhanh.endswith("}"), nhanh)
        ma = ("const S = {trang: '03', tab: 'chung'}, goi = [];\n"
              "const dongTha = () => {}, napTab = () => goi.push('napTab'), napMoHinh = () => goi.push('napMoHinh'), napKynang = () => goi.push('napKynang');\n"
              "const setTimeout = () => {};\n"
              "const tbDoc = () => {};\n"   # 0.11.2 T11-01 (QĐ794): nhánh bấm tin đánh dấu đã đọc trước khi chuyển màn
              "function bam(d) { if (false) {} " + nhanh + " }\n"
              "bam({di: '27'}); const a = [S.trang, goi.slice()]; goi.length = 0;\n"
              "bam({di: '13'}); const b = [S.trang, goi.slice()];\n"
              "console.log(JSON.stringify([a, b]));")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "t.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [["27", ["napKynang"]], ["13", ["napMoHinh"]]])


if __name__ == "__main__":
    unittest.main()
