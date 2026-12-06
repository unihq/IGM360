"""Bài kiểm 0.11.0 cụm 10 T10-02 – dải chừa linh vật nép ở màn Trò chuyện (QĐ456, QĐ701; VE-0110 QĐ751, CDO 5.398) + QĐ765 + QĐ766.

- Dải nằm ngoài vùng cuộn và ô nhập: .tc-than + .tc-day lùi lề phải 36 px (máy tính), 38 px (điện thoại – QĐ766), kèm width:auto
  (G13: .tc-than có width:100%). Không đặt dải bằng đệm phải của khung tin (trái QĐ456: linh vật nép sẽ đè thanh cuộn, thanh mốc).
- Trần cột hội thoại trừ thêm dải: 1024 (.tc 768) → 768 − 08 − 480 − 36 = 244 (Phieudung dòng 463, M19).
- QĐ765: ngưỡng tự thu cột .tc 728 → 764 (= 240 + 08 + 480 + 36), cửa sổ biên 1020 (.tc = cửa sổ − 256): 1019 thu, 1020 không.
Số đo phần tử thật (dải, M19, 0 đè): bộ ca CDO 127.Sansang_T1002 + M19 trên máy GitHub (ca_giaodien.mjs, maythu_ci.py).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.khung_p19 import CO_NODE, chay

DAI_MT = "#app:not(.mb) #p08 .tc-than,#app:not(.mb) #p08 .tc-day{margin-right:36px;width:auto;align-self:stretch}"
DAI_DT = ".mb #p08 .tc-than,.mb #p08 .tc-day{margin-right:38px;width:auto;align-self:stretch}"


def khoi(s, dau, het):
    i = s.index(dau)
    return s[i:s.index(het, i)]


class KiemCssDai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = kn_node.doc("index.html")

    def test_dai_may_tinh_va_dien_thoai(self):
        self.assertEqual(self.h.count(DAI_MT), 1)
        self.assertEqual(self.h.count(DAI_DT), 1)

    def test_dai_sau_moi_quy_tac_tc_than(self):   # cùng độ ưu tiên với quy tắc margin:0 dòng "khung tin máy tính" → phải đứng sau
        i = self.h.index(DAI_MT)
        self.assertGreater(i, self.h.index("#app:not(.mb) #p08 .tc-than{flex:1;min-height:0;overflow-y:auto;max-width:none;margin:0;"))
        self.assertGreater(i, self.h.index("body.dien-thoai #app.mb .kh:has(#p08:not([hidden]):not(.ds-mb)) #p08 .tc-than{"))
        self.assertLess(i, self.h.index("</style>", i))

    def test_khong_dat_dai_bang_dem_phai(self):   # QĐ456: dải ngoài vùng cuộn – không đệm phải 36 / 38
        for m in re.finditer(r"[^{}]*\.tc-(?:than|day)[^{}]*\{([^}]*)\}", self.h):
            # N1 (CDA phiếu 23 mục 96.1, CPO 06/12/2026; căn cứ QĐ456): siết – bắt cả padding-inline-end, padding-inline, padding gộp, có dấu cách
            self.assertNotRegex(m.group(1), r"padding-(?:right|inline-end)\s*:\s*3[68]px|padding(?:-inline)?\s*:[^;}]*\b3[68]px", m.group(0)[:120])
        self.assertNotIn("padding-right:36px", self.h)
        self.assertNotIn("padding-right:38px", self.h)


class KiemTranCot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = kn_node.doc("app.js")

    def test_hang_so_dai(self):
        self.assertIn("COT_MAX = 420, KHE_COT = 8, KHUNG_MIN = 480, DAI_LV = 36;", self.js)
        self.assertIn("const tranCot = khung => Math.max(COT_MIN, Math.min(COT_MAX, khung - KHE_COT - KHUNG_MIN - DAI_LV));", self.js)
        self.assertIn("const COT_HEP = COT_MIN + KHE_COT + KHUNG_MIN + DAI_LV;", self.js)
        self.assertEqual(self.js.count("DAI_LV"), 4)   # khai báo + trần + ngưỡng tự thu (+ 01 chú thích)

    @unittest.skipUnless(CO_NODE, "không có node")
    def test_tran_1024_va_nguong(self):
        ma = khoi(self.js, "const KHOA_COT = ", "\nconst docCot = ")
        ma += ("\nconsole.log(JSON.stringify([tranCot(768), kepCot(420, 768), kepCot(260, 768), kepCot(null, 768), tranCot(1184),"
               " COT_HEP, tranCot(764), tranCot(763)]));")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "cot.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        # 1024: 244 (khung 516); 1440 (.tc 1184): trần 420, mặc định 260; .tc 764 / 763: 240 (sàn)
        self.assertEqual(json.loads(r.stdout), [244, 244, 244, 244, 420, 764, 240, 240])

    @unittest.skipUnless(CO_NODE, "không có node")
    def test_bien_1019_1020(self):   # QĐ765: .tc = cửa sổ − 256 (thanh trái 248 + khe 08); khung giả: .tc = KHOI_THU + 64
        kq = chay("const a = {}; const thu = () => p08.lop.has('thu-cot');\n"
                  "KHOI_THU = 1019 - 256 - 64; veCot(); a.c1019 = [p08.querySelector('.tc').clientWidth, thu()];\n"
                  "KHOI_THU = 1020 - 256 - 64; veCot(); a.c1020 = [p08.querySelector('.tc').clientWidth, thu()];\n"
                  "KHOI_THU = 1024 - 256 - 64; veCot(); a.c1024 = thu();\n"
                  "KHOI_THU = 983 - 256 - 64; veCot(); a.c983 = thu(); KHOI_THU = 1118;\n"
                  "a.khoa = Object.keys(KHO); console.log(JSON.stringify(a));")
        self.assertEqual(kq["c1019"], [763, True])
        self.assertEqual(kq["c1020"], [764, False])
        self.assertFalse(kq["c1024"])
        self.assertTrue(kq["c983"])
        self.assertNotIn("igm360_tc_thu", kq["khoa"])


if __name__ == "__main__":
    unittest.main()
