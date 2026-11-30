"""Bài kiểm 0.11.0 P13 T3-01 [DL] (QĐ725 (1), (2); PT-P13 mục 4; CDA PTD-23 mục 10 (4), (5); CPO C3a-TL).

- Ngân sách N = min(Thông số N; 15% × cua_so × 0,79) làm tròn xuống: Codex 272K → 30.620 · Claude 1M → 50.000 ·
  Thông số 20.000 → 20.000. Trần an toàn 40%: Claude 316.000 · Codex 475K 150.100 · Codex 272K 81.654.
- `dung_lichsu` thuần: 06 lượt (12 tin) nguyên văn + phần chưa nén ≤ N + bản tóm; cắt ở ranh giới tin; cờ TẮT → 0 bản
  tóm, trần an toàn 40% + câu N18 khi bỏ lượt; không bỏ tin nào → câu giống hệt khuôn cũ (bài PD06).
- `cua_so` đọc G08 `khanang_json` (Codex context_window × effective_context_window_percent, thiếu thì 95; Claude
  1.000.000; mô hình lạ → nhỏ nhất cùng loại; không có → 258.400).
- 01 bài đường thật `trochuyen.gui` → `congai` thật (chỉ giả `_goi_claude` / `_goi_chatgpt`); 01 bài đổi nguồn trong lượt
  (Claude hết hạn mức → Codex 272K): câu dựng lại theo N, trần của nguồn mới.
Mọi bài chạy cả 02 trạng thái cờ `lichsu.NEN_BAT` (mock.patch).
"""
import json
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, goi_mau, hai_trang_thai, khoi_cu, tin_trong
from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import congai, lichsu, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

CLAUDE = {"cua_so": 1_000_000}
CODEX_272 = {"cua_so": 258_400}


class KiemNganSach(unittest.TestCase):
    def test_ngan_sach_va_tran(self):
        self.assertEqual(lichsu.ngan_sach(258_400, 50_000), 30_620)
        self.assertEqual(lichsu.ngan_sach(1_000_000, 50_000), 50_000)
        self.assertEqual(lichsu.ngan_sach(1_000_000, 20_000), 20_000)
        self.assertEqual(lichsu.tran_antoan(1_000_000), 316_000)
        self.assertEqual(lichsu.tran_antoan(475_000), 150_100)
        self.assertEqual(lichsu.tran_antoan(258_400), 81_654)
        self.assertEqual((lichsu.GIU_TIN, lichsu.TOM_TOIDA, lichsu.CHITIET_TOIDA), (12, 6000, 2000))
        self.assertIs(lichsu.NEN_BAT, False)                     # QĐ725 (4): mặc định TẮT tới khi Đ6 đạt

    def test_thong_so_n_an(self):
        dong = thongso.THEO_TEN["trochuyen_ngansach_lichsu"]
        self.assertEqual(dong[5], "50000")
        self.assertIn("trochuyen_ngansach_lichsu", thongso.AN_O_THONGSO)   # ẩn khỏi màn, không chữ mới

    def test_bo_cat_cam(self):
        self.assertFalse(hasattr(trochuyen, "GIU_CHU"))          # bỏ hẳn cắt 24.000 ký tự (CPO C3a-TL (7))


class KiemDungLichSu(unittest.TestCase):
    def test_bai_bat_duoc_cat_giua_tin(self):
        """Hàm dò của bài bắt được tin bị cắt đầu / cắt cuối (như cắt câm 24.000 ký tự của bản trước)."""
        g = goi_mau(30)
        cu = khoi_cu(g["tin"], g["hoi"])
        ls = cu.split("\n\nCâu hỏi tiếp:\n")[0]
        for chu in (ls[-24_000:], ls[:-500]):
            self.assertTrue(tin_trong(chu, g["tin"])[1])
        self.assertEqual(tin_trong(cu, g["tin"]), (g["tin"], []))

    def test_cuoc_ngan_giu_khuon_cu(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(2, dai=40)
                kq = lichsu.dung_lichsu(g, "goi_claude", CLAUDE, True)
                self.assertEqual(kq["chu"], khoi_cu(g["tin"], g["hoi"]))
                self.assertEqual(lichsu.dung_lichsu(goi_mau(0), "goi_claude", CLAUDE, True)["chu"], "Câu hỏi mới")

    def test_60_luot_nen_bat(self):
        """Cờ BẬT + cuộc bật nén + có công cụ: N14 + bản tóm + N15 + nguyên văn sau mốc; 12 tin cuối đủ; 0 cắt giữa tin."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(60, tomtat=ban_tom(), den_luot=40)
                kq = lichsu.dung_lichsu(g, "goi_claude", CLAUDE, True)
                du, cat = tin_trong(kq["chu"], g["tin"])
                self.assertEqual(cat, [])                                                  # 0 cắt giữa tin
                self.assertTrue(all(t in du for t in g["tin"][-12:]))                     # 12 tin cuối nguyên văn
                self.assertTrue(kq["chu"].endswith("\n\nCâu hỏi tiếp:\nCâu hỏi mới"))
                if bat:
                    self.assertTrue(kq["nen"])
                    self.assertTrue(kq["chu"].startswith(lichsu.CHU["N16"].format(n=40, tep=lichsu.TEP_LICHSU) + "\n\n"   # QĐ725 (3) T3-04: câu dặn N16 đầu khối
                                                         + "Bản tóm lượt 1–40 của cuộc này:\n" + ban_tom()))
                    self.assertIn("\n\nNguyên văn lượt 41–60:\n", kq["chu"])
                    self.assertEqual({t["luot"] for t in du}, set(range(41, 61)))           # phần đã tóm không gửi lại
                    chua = [t for t in g["tin"] if 41 <= t["luot"] <= 54]
                    self.assertLessEqual(len(lichsu.khoi(chua)), 2 * kq["N"])            # phần chưa nén ≤ 2N
                else:                                                                       # TẮT: 0 bản tóm, đủ tới trần
                    self.assertFalse(kq["nen"])
                    self.assertNotIn(ban_tom(), kq["chu"])
                    self.assertEqual(kq["chu"], khoi_cu(g["tin"], g["hoi"]))              # 150.000 < 316.000: gửi đủ
                    self.assertEqual(kq["bo_den_luot"], 0)

    def test_khong_cong_cu_khong_nen(self):
        """Khóa API / Codex exec (không công cụ) hoặc cuộc tắt nén → không dùng bản tóm, trần an toàn (CPO C3a-TL (1))."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                for co, nen in ((False, True), (True, False)):
                    g = goi_mau(60, tomtat=ban_tom(), den_luot=40, nen=nen)
                    kq = lichsu.dung_lichsu(g, "goi_chatgpt", CODEX_272, co)
                    self.assertFalse(kq["nen"])
                    self.assertNotIn(ban_tom(), kq["chu"])
                    self.assertTrue(kq["chu"].startswith(lichsu.CHU["N18"].format(n=kq["bo_den_luot"])))

    def test_chua_nen_qua_2n_ve_tran(self):
        """Chưa có bản tóm mà phần chưa nén > 2N (tóm đồng bộ lỗi) → trần an toàn + N18 (CPO C3a-TL (5))."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(60)
                kq = lichsu.dung_lichsu(g, "goi_chatgpt", CODEX_272, True)
                self.assertEqual(kq["N"], 30_620)
                self.assertFalse(kq["nen"])
                self.assertLessEqual(len(kq["chu"].split("\n\nCâu hỏi tiếp:\n")[0]), 81_654 + 400)
                self.assertGreater(kq["bo_den_luot"], 0)

    def test_chua_nen_tu_n_den_2n_gui_du(self):
        """Phần chưa nén trong khoảng N…2N, việc nền chưa kịp tóm → gửi đủ (CPO C3a-TL (5))."""
        with mock.patch.object(lichsu, "NEN_BAT", True):
            g = goi_mau(20)                                   # 14 lượt ngoài 06 lượt ≈ 35.000 > N 30.620, < 2N
            kq = lichsu.dung_lichsu(g, "goi_chatgpt", CODEX_272, True)
            self.assertTrue(kq["nen"])
            self.assertEqual(kq["chu"], khoi_cu(g["tin"], g["hoi"]))


class KiemCuaSo(NenP13):
    def test_cua_so_ba_truong_hop(self):
        c = self.nguon_claude(1)
        x = self.nguon_codex(2, cua_so=272_000)
        dm.danh_sach()
        dong_x = dm.dong_cua(x, "gpt-mau")
        self.assertEqual(json.loads(self.sql_g08(dong_x["id"]))["cua_so"], 258_400)          # thiếu % → 95
        self.assertEqual(dm.cua_so({"id": x, "ma": "goi_chatgpt_01", "mohinh": dong_x}), 258_400)   # (1) dòng G08
        self.assertEqual(dm.cua_so({"id": x, "ma": "goi_chatgpt_01", "mohinh": None}), 258_400)     # (2) nhỏ nhất cùng loại
        self.assertEqual(dm.cua_so({"id": c, "ma": "goi_claude_01", "mohinh": None}), 1_000_000)
        self.assertEqual(dm.cua_so({"id": "khac", "ma": "khoa_openai_01", "mohinh": None}), 258_400)  # (3) không có
        self.assertEqual(dm.CUA_SO_THIEU, 258_400)

    def test_cua_so_co_phan_tram(self):
        x = self.nguon_codex(1, cua_so=500_000, pct=95)
        dm.danh_sach()
        self.assertEqual(dm.cua_so({"id": x, "ma": "goi_chatgpt_01", "mohinh": None}), 475_000)
        self.assertEqual(lichsu.tran_antoan(475_000), 150_100)

    def sql_g08(self, mid):
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT khanang_json FROM mohinh_ai WHERE id = ?", (mid,)).fetchone()[0]
        finally:
            cn.close()


class KiemDuongThat(NenP13):
    """`trochuyen.gui` → `bat_luot` → `_chay_luot` → `congai.goi` → `_thu` (thật); chỉ `_goi_claude` giả."""

    def test_duong_that_claude(self):
        self.nguon_claude(1)
        dm.danh_sach()
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                self.cau_claude.clear()
                self.cau_tom.clear()
                ht, tin = self.cuoc(60)
                with self.cli_gia():
                    kq = trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                self.assertEqual(kq["tra_loi"]["noidung"], "ok")
                cau = [c for c in self.cau_claude if not self.la_cau_tom(c)]
                self.assertEqual(len(cau), 1)
                du, cat = tin_trong(cau[0], tin)
                self.assertEqual(cat, [])
                self.assertTrue(all(t in du for t in tin[-12:]))
                if bat:   # phần chưa nén lượt 1–54 ≈ 135.000 > 2N 100.000 → tóm đồng bộ trước lượt, rồi dùng bản tóm
                    self.assertEqual(len(self.cau_tom), 1)
                    self.assertEqual(self.h07(ht), (ban_tom(), tin[-13]["id"]))
                    self.assertTrue(cau[0].startswith(lichsu.CHU["N16"].format(n=54, tep=lichsu.TEP_LICHSU) + "\n\n"   # QĐ725 (3) T3-04: câu dặn N16 đầu khối
                                                      + "Bản tóm lượt 1–54 của cuộc này:\n" + ban_tom()))
                else:     # TẮT: 0 lượt tóm, gửi đủ tới trần 316.000 (không cắt 24.000 như cũ)
                    self.assertEqual(self.cau_tom, [])
                    self.assertEqual(self.h07(ht), (None, None))
                    self.assertEqual(cau[0], khoi_cu(tin, "Câu hỏi mới"))
                    self.assertGreater(len(cau[0]), 150_000)

    def test_doi_nguon_trong_luot(self):
        """Claude hết hạn mức → Codex 272K cùng lượt: câu gửi Codex dựng lại theo N 30.620 / trần 81.654."""
        self.nguon_claude(1)
        self.nguon_codex(2, cua_so=272_000)
        dm.danh_sach()
        kqls = []
        that = lichsu.dung_lichsu

        def ghi(*a, **k):
            r = that(*a, **k)
            kqls.append((a[1], r))
            return r

        def het(taikhoan, cau, mohinh, cli=None):
            self.cau_claude.append(cau)
            raise congai.HetHanMuc("usage limit reached", {})

        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), \
                    mock.patch.object(lichsu, "dung_lichsu", side_effect=ghi):
                congai._HET_TK.clear()
                congai._HET_MH.clear()
                self.cau_claude.clear()
                self.cau_codex.clear()
                kqls.clear()
                ht, tin = self.cuoc(60)
                with self.cli_gia(claude=het):
                    kq = trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                self.assertEqual(kq["tra_loi"]["noidung"], "ok")
                cx = [c for c in self.cau_codex if not self.la_cau_tom(c)]
                self.assertEqual(len(cx), 1)
                codex = [r for loai, r in kqls if loai == "goi_chatgpt"]
                self.assertTrue(codex)
                self.assertEqual((codex[-1]["N"], codex[-1]["tran"]), (30_620, 81_654))
                self.assertEqual(codex[-1]["chu"], cx[0])                                     # câu gửi = câu dựng cho Codex
                self.assertTrue(cx[0].startswith(lichsu.CHU["N18"].format(n=codex[-1]["bo_den_luot"])))
                self.assertLessEqual(len(lichsu.khoi([t for t in tin if t["luot"] > codex[-1]["bo_den_luot"]])), 81_654)
                du, cat = tin_trong(cx[0], tin)
                self.assertEqual(cat, [])
                cl = [r for loai, r in kqls if loai == "goi_claude"]
                if cl:   # lần thử Claude (nếu có) dựng theo trần 316.000: không bỏ lượt
                    self.assertEqual(cl[-1]["tran"], 316_000)


if __name__ == "__main__":
    unittest.main()
