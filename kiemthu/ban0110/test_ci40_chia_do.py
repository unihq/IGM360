"""Bài kiểm SUA-CI-40P (CPO 05/12/2026) – chia vòng đo giao diện trên máy GitHub thành 03 việc song song.

Lỗi gặp: việc dogiaodien lượt số 283 mất 33 phút 43 giây, giới hạn 40 phút (dongimage.yml). Cách sửa: ma trận "phan" [1, 2, 3], mỗi việc
chạy maythu_ci.py với PHAN_DO = "k/3" (02 phần ≈ 17 phút / phần, chưa dư 50%; 03 phần ≈ 11 phút). Điều kiện CPO: giữ đủ 100% lượt đo (tổng số lượt trước = sau), không bỏ ca, không giảm ngưỡng,
không chỉ nới giới hạn, không đổi việc dongimage.
"""
import importlib.util
import re
import unittest
from pathlib import Path
from unittest import mock

GOC = Path(__file__).resolve().parents[2]
GDO = GOC / "kiemthu" / "giaodien"
LUONG = GOC / ".github" / "workflows" / "dongimage.yml"


def nap():
    sp = importlib.util.spec_from_file_location("maythu_ci_ci40", GDO / "maythu_ci.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class KiemChiaPhan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = nap()

    def test_cac_phan_du_luot_khong_trung(self):   # đủ 100%: mỗi lượt đúng 01 phần, thứ tự giữ như LUOT
        self.assertEqual(self.m.SO_PHAN, 3)
        phan = [self.m.luot_cua_phan(f"{k}/3") for k in (1, 2, 3)]
        self.assertTrue(all(phan))
        self.assertEqual(sum(len(p) for p in phan), len(self.m.LUOT))
        for x in self.m.LUOT:
            self.assertEqual(sum(x in p for p in phan), 1, x)
        thu_tu = lambda ds: [self.m.LUOT.index(x) for x in ds]
        for p in phan:
            self.assertEqual(thu_tu(p), sorted(thu_tu(p)))
        self.assertEqual(len(self.m.LUOT), 48)   # + M01L (SUA-T1006-H13, CPO áp A, 06/12/2026) + M01U (SUA-M01-CUON, 06/12/2026); số lượt lúc chia (05/12/2026: 33) + M19 (T10-02, 06/12/2026) + M01K (KEP-MT) + 02 M01H (QĐ767) + M01T (DUNG-P13 B, 06/12/2026) + 02 M30 (SUA-C905, 06/12/2026) + 02 M31 (SUA-C907, 06/12/2026) + 02 M32 (SUA-C907-NHAN, 06/12/2026) + 02 M01D (SUA-P08-DS, 06/12/2026); thêm lượt thì sửa số này cùng NHOM_DO

    def test_sang_toi_cung_phan(self):   # 02 lượt Sáng / Tối của 01 bài cùng 01 phần
        for bai in {b for b, _ in self.m.LUOT}:
            phan = {self.m.NHOM_DO.get(bai, 1)}
            self.assertEqual(len(phan), 1, bai)
        self.assertTrue(set(self.m.NHOM_DO) <= {b for b, _ in self.m.LUOT}, "NHOM_DO có bài không còn trong LUOT")
        self.assertTrue(set(self.m.NHOM_DO.values()) <= {2, 3})

    def test_khong_bien_la_du_luot(self):   # máy anh (không PHAN_DO) chạy đủ LUOT như cũ
        self.assertEqual(self.m.luot_cua_phan(""), list(self.m.LUOT))

    def test_bien_sai_thi_dung(self):   # không để việc đo xanh mà 0 lượt
        for sai in ("4/3", "1/2", "2/2", "0/3", "3", "x/3", "1/3/3"):
            with self.assertRaises(SystemExit, msg=sai):
                self.m.luot_cua_phan(sai)
        with mock.patch.object(self.m, "NHOM_DO", {b: 2 for b, _ in self.m.LUOT}):
            with self.assertRaises(SystemExit):
                self.m.luot_cua_phan("1/3")

    def test_main_chon_phan_truoc_khi_dung_may(self):   # sai PHAN_DO dừng trước khi mở máy chủ thử
        nd = (GDO / "maythu_ci.py").read_text(encoding="utf-8")
        i = nd.index("def main():")
        self.assertLess(nd.index("chon = luot_cua_phan(PHAN_DO)", i), nd.index("subprocess.Popen", i))
        self.assertIn("if (bai, bien) not in chon:", nd[i:])
        self.assertLess(nd.index("gieo_m25(dl, phien", i), nd.index("if (bai, bien) not in chon:", i))   # M03 390 cần có cuộc ở cả 02 phần
        self.assertIn('PHAN_DO = os.environ.get("PHAN_DO", "")', nd)


class KiemLuong(unittest.TestCase):
    def test_ma_tran_ba_phan(self):
        yml = LUONG.read_text(encoding="utf-8").replace("\r\n", "\n")
        i = yml.index("\n  dogiaodien:\n")
        m = re.search(r"\n  [A-Za-z_][\w-]*:\n", yml[i + 3:])
        v = yml[i:i + 3 + m.start()]
        self.assertIn("    timeout-minutes: 40\n", v)   # không nới giới hạn
        self.assertIn("    strategy:\n      fail-fast: false\n      matrix:\n        phan: [1, 2, 3]\n", v)
        self.assertIn("        env:\n          PHAN_DO: ${{ matrix.phan }}/3\n        run: python kiemthu/giaodien/maythu_ci.py\n", v)
        self.assertEqual(yml.count("python kiemthu/giaodien/maythu_ci.py"), 1)
        self.assertIn("  dongimage:\n    needs: kiemthu\n", yml)   # việc đóng ảnh không đổi


if __name__ == "__main__":
    unittest.main()
