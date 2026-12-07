"""Bài kiểm 0.11.1 SUA-CI-TREO: bộ đo giao diện máy GitHub in dấu từng lượt, 01 lượt treo không làm hủy cả phần.

Căn cứ: Run 346 (213e1fc, 07/12/2026) dogiaodien (2) quá giới hạn 40 phút, GitHub không giữ nhật ký job bị hủy (CPO đọc: bước
"Đo giao diện" chỉ 01 dòng lệnh, tải nhật ký BlobNotFound) → không biết lượt nào treo; CPO TREO-P2 gợi ý in dòng từng lượt (flush).
Máy CTO đo lại phần 2 trên e236a63: 22 lượt, 1.265 giây, 0 treo; lượt dài nhất 178 giây. QĐ681 (4): bài tự chặn.
"""
import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest import mock

GDO = Path(__file__).resolve().parents[1] / "giaodien"


def nap():
    sp = importlib.util.spec_from_file_location("maythu_ci_treo", GDO / "maythu_ci.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class KiemCiTreo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nd = (GDO / "maythu_ci.py").read_text(encoding="utf-8")
        cls.m = nap()

    def test_gioi_han_luot(self):
        self.assertEqual(self.m.GIAY_LUOT, 600)
        self.assertNotIn("timeout=1800", self.nd)
        self.assertIn("text=True, encoding=\"utf-8\", timeout=GIAY_LUOT)", self.nd)
        self.assertLess(self.m.GIAY_LUOT + 1265, 40 * 60)   # 01 lượt treo + phần 2 đo thật vẫn dưới 40 phút

    def test_dau_tung_luot_flush(self):
        self.assertIn("bắt đầu {nhan}\", flush=True)", self.nd)
        self.assertIn("xong {nhan} {giay[nhan]} giây, mã {r.returncode}\", flush=True)", self.nd)

    def test_luot_treo_ghi_loi_roi_chay_tiep(self):
        i = self.nd.index("except subprocess.TimeoutExpired:   # SUA-CI-TREO (2)")
        khoi = self.nd[i:self.nd.index("giay[nhan] = round(time.monotonic() - t0)   # SUA-CI-40P", i)]
        for x in ("don_trinhduyet()", "dong_bang.append((nhan, 0, 0, [f\"bộ đo quá {GIAY_LUOT} giây – lượt treo\"]))", "loi_tong += 1", "continue"):
            self.assertIn(x, khoi)

    def test_don_trinhduyet_chi_may_github(self):
        with mock.patch.object(self.m.subprocess, "run") as r, mock.patch.dict(self.m.os.environ, {"GITHUB_ACTIONS": ""}):
            self.m.don_trinhduyet()
        r.assert_not_called()   # máy anh: không dọn
        with mock.patch.object(self.m.subprocess, "run") as r, mock.patch.object(self.m.os, "name", "posix"), \
                mock.patch.object(self.m.shutil, "which", return_value="/usr/bin/pkill"), \
                mock.patch.dict(self.m.os.environ, {"GITHUB_ACTIONS": "true", "CONG_DB": "9361"}):
            self.m.don_trinhduyet()
        r.assert_called_once_with(["pkill", "-f", "--", "--remote-debugging-port=9361"], check=False)   # chỉ cổng bộ đo

    def test_timeout_that_bi_bat(self):   # subprocess.run thật với lệnh ngủ: TimeoutExpired là lớp mà khối except bắt
        import sys
        with self.assertRaises(subprocess.TimeoutExpired):
            subprocess.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.5)


if __name__ == "__main__":
    unittest.main()
