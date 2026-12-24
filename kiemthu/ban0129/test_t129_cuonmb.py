"""QĐ685: Bộ mã chung trên điện thoại cuộn tới cuối phải đủ mọi dòng; máy tính giữ cách cuộn cũ. Chạy hàm thật bằng node, bộ chấm ca M38 thử cả ca đỏ."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from kiemthu.ban0129.test_t129r3_man03 import APP

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "giaodien"))
import maythu_ci  # noqa: E402

GIA = """const S = {xem: VAO.xem}, BMC = {hien: 100, quan: null}, MAU = Array(VAO.tong), NHAT = []; let thay = null;
const $ = () => BMC.hien < MAU.length ? {} : null, bmcLoc = () => MAU, veBmc = () => { NHAT.push(BMC.hien); bmcTheoDoi(); };
class IntersectionObserver { constructor(f, o) { this.f = f; this.goc = (o || {}).root || null; } observe() { thay = this; } disconnect() { if (thay === this) thay = null; } }
"""


def chay(xem: str, tong: int) -> list:
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    i = APP.index("function bmcTheoDoi() {")
    ma = "const VAO = " + json.dumps({"xem": xem, "tong": tong}) + ";\n" + GIA + APP[i:APP.index("addEventListener('resize'", i)] + """
bmcTheoDoi(); for (let i = 0; i < 9 && thay; i++) { const t = thay; t.f([{isIntersecting: false}]); t.f([{isIntersecting: true}]); } console.log(JSON.stringify([NHAT, BMC.hien >= MAU.length, thay === null]));"""
    r = subprocess.run([nd, "-"], input=ma, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


class KiemCuon(unittest.TestCase):
    def test_dien_thoai_tai_het(self):
        self.assertEqual(chay("mb", 115), [[200], True, True])
        self.assertEqual(chay("mb", 315), [[200, 300, 400], True, True])
        self.assertEqual(chay("mb", 30), [[], True, True])

    def test_may_tinh_nhu_cu(self):
        """Máy tính cuộn trong khung danh sách: bộ nghe cuộn cũ lo, không thêm bộ theo dõi."""
        self.assertEqual(chay("dt", 115), [[], False, True])
        self.assertIn("if (c.scrollTop + c.clientHeight > c.scrollHeight - 80 && bmcLoc().length > BMC.hien) { BMC.hien += 100; veBmc(); } }, true);", APP)


class KiemCham(unittest.TestCase):
    def test_bo_cham(self):
        ngay = {"cuon": 900, "cuoi": 759, "tab": 784, "dau": [0, 0]}
        du = dict.fromkeys(("giavon_tam", "nhanvien", "mangoai", "sku"), 115)
        self.assertEqual(maythu_ci.cham_m38({"hang": 115, "bang": du, "day": ngay}), [])
        for doi, cau in (({"hang": 100}, "thiếu dòng"), ({"bang": du | {"mangoai": 100}}, "mangoai"), ({"hang": 0}, "ca rỗng"), ({"day": None}, "không cuộn được")):
            with self.subTest(cau):
                self.assertIn(cau, " ".join(maythu_ci.cham_m38({"hang": 115, "bang": du, "day": ngay} | doi)))


if __name__ == "__main__":
    unittest.main()
