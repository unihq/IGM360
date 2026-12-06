"""Bài kiểm QĐ767 (anh 06/12/2026, "Chọn A" Câu 1/3 HC-C10-13, ảnh 445) – điện thoại: nội dung chừa lề phải cho linh vật nép.

Căn cứ:
- QĐ767: trên điện thoại, mọi màn, linh vật nép hiện cỡ min(cỡ, 72); bấm ra hiện đúng cỡ (tối đa 100); nội dung chừa lề phải ≥ 38 px,
  đè 0 px² lên nút / thẻ / tab mép phải. Máy tính không thuộc QĐ này (KEP-MT).
- QĐ424 "không che nút"; lượt GitHub số 316: M01_p09 390 linh vật đè tab "Chung".
- Màn 08 đã có dải 38 riêng ngoài vùng cuộn (T10-02, QĐ456 – không đệm khung tin) → trừ ra.
Số đo phần tử thật (0 cặp đè): lượt M01 (390) + M01H (360 / 414, Sáng + Tối) trong kiemthu/giaodien.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1001_linhvat_noi import DOM, KHOI_A, KHOI_B, CSS_A, CSS_B, khoi

CA = r"""
const a = {}; const bat = () => body.classList.contains('lvn-bat');
lvnVe(); a.man01 = bat();
S.g = '02'; lvnVe(); a.vao = bat(); lvnVe(); a.lai = bat();
KHO.igm360_lv_tat = '1'; lvnVe(); a.tat = bat();
delete KHO.igm360_lv_tat; lvnVe(); a.bat_lai = bat();
S.g = '01'; lvnVe(); a.ra01 = bat();
console.log(JSON.stringify(a));
"""


class KiemHopDong(unittest.TestCase):
    def test_css_le_phai_dien_thoai(self):
        css = khoi(kn_node.doc("index.html"), CSS_A, CSS_B)
        self.assertIn("body.lvn-bat .mb .trang:not(#p08){padding-inline-end:38px}\n", css)
        # SUA-P08-DS (CPO QĐ723; QĐ767 "MỌI màn", QĐ424; QA LOI-P08-DS; CDA phiếu 23 mục 103 ĐẠT): màn 08 dạng danh sách điện thoại
        # (.ds-mb) không có dải T10-02 → thêm đúng 01 quy tắc cho cột danh sách; khung tin màn 08 vẫn không đệm (QĐ456).
        self.assertIn("body.lvn-bat .mb #p08.ds-mb .tc-trai{padding-inline-end:38px}\n", css)
        self.assertEqual(len(re.findall(r"lvn-bat", css)), 2)   # 02 quy tắc, chỉ điện thoại (.mb): mọi trang trừ 08 + cột danh sách 08
        self.assertEqual(len(re.findall(r"lvn-bat[^{]*(tc-than|tc-day)", css)), 0)   # không đệm khung tin / hàng nhập màn 08
        ix = kn_node.doc("index.html")
        self.assertEqual(ix.count("lvn-bat"), 2)


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemChayThat(unittest.TestCase):
    def test_lop_theo_linh_vat(self):
        k = khoi(kn_node.doc("app.js"), KHOI_A, KHOI_B)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(DOM + k + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        kq = json.loads(r.stdout)
        self.assertEqual(kq, {"man01": False, "vao": True, "lai": True, "tat": False, "bat_lai": True, "ra01": False})


if __name__ == "__main__":
    unittest.main()
