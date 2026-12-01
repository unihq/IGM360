"""Bài kiểm 0.11.0 P14 T5-08 [DL] (QĐ728 – anh "Chọn C" 01/12/2026 08:08; CPO QD728, T508-HOI-TL): vòng dọn mỗi giờ (cùng nhịp
`don_tam_luot`) xóa tệp phiên Codex (tệp `rollout-*.jsonl` trong thư mục `sessions` của `$CODEX_HOME`) quá 30 ngày, GIỮ 01 tệp mới nhất (đọc hạn mức –
`congai._doc_han_muc_codex`); tệp phiên Claude để CLI tự xóa; 0 đổi lệnh gọi AI; mặc định TẮT trên máy chủ tới lượt B.
Thư mục giả, 0 CLI thật, 0 mạng.
"""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from maychu.hethong.mohinh import congai

GOC = Path(__file__).resolve().parents[2]
NGAY = 86400


class KiemT508(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.t, ignore_errors=True))
        self.bay = time.time()

    def tep(self, duong: str, tuoi_ngay: float) -> Path:
        p = self.t / "sessions" / duong
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('{"payload": {"rate_limits": {}}}\n', encoding="utf-8")
        m = self.bay - tuoi_ngay * NGAY
        os.utime(p, (m, m))
        return p

    def test_t508_tat_mac_dinh(self):
        self.assertFalse(congai.DON_PHIEN_CODEX_BAT)                                              # mặc định TẮT tới lượt B
        a = self.tep("2026/10/01/rollout-a.jsonl", 40)
        self.tep("2026/11/20/rollout-c.jsonl", 10)
        self.assertEqual(congai.don_phien_codex(self.t, self.bay), 0)
        self.assertTrue(a.exists())

    def test_t508_xoa_qua_30_ngay_giu_moi_nhat(self):
        a, b = self.tep("2026/10/01/rollout-a.jsonl", 40), self.tep("2026/10/30/rollout-b.jsonl", 31)
        c, d = self.tep("2026/11/20/rollout-c.jsonl", 29), self.tep("2026/11/30/rollout-d.jsonl", 1)
        khac = self.tep("2026/10/01/ghi.txt", 40)                                                    # tệp khác mẫu: không đụng
        with mock.patch.object(congai, "DON_PHIEN_CODEX_BAT", True):
            self.assertEqual(congai.don_phien_codex(self.t, self.bay), 2)
        self.assertEqual([p.exists() for p in (a, b, c, d, khac)], [False, False, True, True, True])
        self.assertFalse((self.t / "sessions" / "2026" / "10" / "30").exists())                    # thư mục ngày trống → bỏ
        self.assertTrue((self.t / "sessions" / "2026" / "10" / "01").exists())                     # còn ghi.txt → giữ

    def test_t508_tat_ca_qua_30_ngay_van_giu_01_tep(self):   # hạn mức đọc tệp mới nhất – luôn còn 01 tệp
        a, b = self.tep("2026/09/01/rollout-a.jsonl", 70), self.tep("2026/10/01/rollout-b.jsonl", 40)
        with mock.patch.object(congai, "DON_PHIEN_CODEX_BAT", True):
            self.assertEqual(congai.don_phien_codex(self.t, self.bay), 1)
        self.assertEqual((a.exists(), b.exists()), (False, True))

    def test_t508_khong_co_thu_muc(self):
        with mock.patch.object(congai, "DON_PHIEN_CODEX_BAT", True):
            self.assertEqual(congai.don_phien_codex(self.t / "khong_co", self.bay), 0)

    def test_t508_khong_theo_lien_ket(self):   # liên kết trỏ ra ngoài thư mục phiên: không xóa đích
        ngoai = self.t / "ngoai.jsonl"
        ngoai.write_text("x", encoding="utf-8")
        self.tep("2026/11/30/rollout-d.jsonl", 1)
        lk = self.t / "sessions" / "2026" / "10" / "01" / "rollout-lk.jsonl"
        lk.parent.mkdir(parents=True, exist_ok=True)
        try:
            lk.symlink_to(ngoai)
        except (OSError, NotImplementedError):
            self.skipTest("máy không tạo được liên kết")
        m = self.bay - 40 * NGAY
        os.utime(ngoai, (m, m))
        with mock.patch.object(congai, "DON_PHIEN_CODEX_BAT", True):
            congai.don_phien_codex(self.t, self.bay)
        self.assertTrue(ngoai.exists())

    def test_t508_moi_tai_khoan_giu_01_tep(self):   # CDA N-T508-1 (phiếu 23 mục 27): tài khoản 02 trở đi ở `taikhoan_NN` (dangnhap_goi.thu_muc)
        a = [self.tep(f"2026/09/0{i}/rollout-a{i}.jsonl", 40 + i) for i in range(1, 4)]
        b = []
        for i in range(1, 4):
            p = self.t / "taikhoan_02" / "sessions" / f"2026/09/0{i}" / f"rollout-b{i}.jsonl"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("{}\n", encoding="utf-8")
            m = self.bay - (50 + i) * NGAY
            os.utime(p, (m, m))
            b.append(p)
        la = self.t / "taikhoan_x" / "sessions" / "rollout-z.jsonl"   # không đúng dạng taikhoan_NN → không đụng
        la.parent.mkdir(parents=True)
        la.write_text("{}\n", encoding="utf-8")
        os.utime(la, (self.bay - 90 * NGAY,) * 2)
        with mock.patch.object(congai, "DON_PHIEN_CODEX_BAT", True):
            self.assertEqual(congai.don_phien_codex(self.t, self.bay), 4)
        self.assertEqual([p.exists() for p in a], [True, False, False])                            # tài khoản 01: còn tệp mới nhất (41 ngày)
        self.assertEqual([p.exists() for p in b], [True, False, False])                            # tài khoản 02: còn tệp mới nhất của riêng nó
        self.assertTrue(la.exists())

    def test_t508_thu_muc_mac_dinh_gom_tai_khoan(self):   # không truyền thư mục: CODEX_HOME + gốc gói ChatGPT + taikhoan_NN
        goc = self.t / "goi"
        (goc / "taikhoan_02").mkdir(parents=True)
        (goc / "taikhoan_03").mkdir()
        with mock.patch.dict(os.environ, {"CODEX_HOME": str(self.t / "tk1"), "IGM360_THUMUC_CHATGPT": str(goc)}):
            ds = congai._thumuc_codex()
        self.assertEqual(ds, [self.t / "tk1", goc, goc / "taikhoan_02", goc / "taikhoan_03"])

    def test_t508_vong_don_moi_gio(self):   # cùng nhịp don_tam_luot, lỗi không làm bỏ việc khác
        lich = (GOC / "maychu" / "hethong" / "giamsat" / "lich.py").read_text(encoding="utf-8")
        i, j = lich.index("loidan.don_tam_luot"), lich.index("congai.don_phien_codex")
        self.assertLess(i, j)
        self.assertLess(j, lich.index("gio_do_cuoi = moc"))
        self.assertIn('log.exception("dọn tệp phiên Codex quá 30 ngày lỗi")', lich)
