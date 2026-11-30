"""Bài kiểm 0.11.0 P13 T3-03 (QĐ725 (3) trần an toàn + nhánh B; PT-P13 mục 5; CTO A6c; CPO C3a-TL (1), (8); CDO N18).

Trần an toàn = 40% cửa sổ dùng được × 0,79 ký tự / token (Claude 1M 316.000 · Codex 475K 150.100 · Codex 272K 81.654):
khi cờ TẮT, cuộc tắt nén, tóm lỗi, nhánh B (Codex exec / không đạt `congcu_as`, khóa API) → bỏ TRỌN lượt cũ nhất ở ranh giới
tin, câu N18 đầu khối (không cắt câm, không cắt giữa tin). Codex exec → 0 lượt tóm (đường thật `trochuyen.gui`).
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, goi_mau, hai_trang_thai, khoi_cu, tin_trong
from maychu.hethong.mohinh import congai, lichsu, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

BA_MO_HINH = ((1_000_000, 316_000), (475_000, 150_100), (258_400, 81_654))


class KiemTranAnToan(unittest.TestCase):
    def test_ba_mo_hinh_dung_tran(self):
        g = goi_mau(200)                                    # 200 lượt × 2.500 ≈ 504.000 ký tự > mọi trần
        for bat in hai_trang_thai():
            for cs, tran in BA_MO_HINH:
                with self.subTest(bat=bat, cua_so=cs), mock.patch.object(lichsu, "NEN_BAT", bat):
                    kq = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": cs}, False)
                    self.assertEqual(kq["tran"], tran)
                    n = kq["bo_den_luot"]
                    self.assertGreater(n, 0)
                    dau = lichsu.CHU["N18"].format(n=n)
                    self.assertTrue(kq["chu"].startswith(dau + "\n\nCác lượt trước của cuộc trò chuyện:\n"))   # dòng báo
                    giu = [t for t in g["tin"] if t["luot"] > n]
                    self.assertEqual(kq["chu"], dau + "\n\n" + khoi_cu(giu, g["hoi"]))
                    self.assertLessEqual(len(lichsu.khoi(giu)), tran)                                  # vừa trần
                    them = [t for t in g["tin"] if t["luot"] >= n]                                    # thêm 01 lượt là vượt
                    self.assertGreater(len(lichsu.khoi(them)), tran)
                    du, cat = tin_trong(kq["chu"], g["tin"])
                    self.assertEqual(cat, [])                                                           # 0 cắt giữa tin
                    self.assertEqual(du, giu)

    def test_vua_tran_khong_bo(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(30)                             # ≈ 75.800 < 81.654
                kq = lichsu.dung_lichsu(g, "khoa_openai", {"cua_so": 258_400}, False)
                self.assertEqual(kq["chu"], khoi_cu(g["tin"], g["hoi"]))
                self.assertNotIn(lichsu.CHU["N18"][:20], kq["chu"])

    def test_luot_moi_nhat_qua_tran(self):
        """01 lượt mới nhất dài hơn cả trần → không gửi lượt nào (không cắt giữa tin), N18 + câu hỏi."""
        g = goi_mau(3, dai=50_000)
        kq = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, False)
        self.assertEqual(kq["chu"], lichsu.CHU["N18"].format(n=3) + "\n\nCâu hỏi tiếp:\nCâu hỏi mới")
        self.assertEqual(tin_trong(kq["chu"], g["tin"]), ([], []))

    def test_tom_loi_ve_tran(self):
        """Bản tóm có mà nguồn không mở lại được gốc (nhánh B) → bỏ bản tóm, đi trần an toàn."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(200, tomtat=ban_tom(), den_luot=150)
                kq = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, False)
                self.assertNotIn(ban_tom(), kq["chu"])
                self.assertTrue(kq["chu"].startswith(lichsu.CHU["N18"].format(n=kq["bo_den_luot"])))

    def test_chu_n18(self):
        self.assertEqual(lichsu.CHU["N18"], "Lượt 1–{n} không gửi kèm vì cuộc quá dài. Câu hỏi cần nội dung các lượt đó thì"
                                            " nói rõ với người dùng là chưa đọc được phần đó – không đoán.")


class KiemCodexExec(NenP13):
    """Đường thật: chỉ nguồn Codex, lượt không người nghe (`gui` → `codex exec`) → không công cụ → 0 lượt tóm."""

    def test_codex_exec_khong_tom(self):
        self.nguon_codex(1, cua_so=272_000)
        dm.danh_sach()
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                self.cau_codex.clear()
                self.cau_tom.clear()
                ht, tin = self.cuoc(60)
                kq = trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                self.assertEqual(kq["tra_loi"]["noidung"], "ok")
                self.assertEqual(self.cau_tom, [])                                      # 0 lượt tóm (cả 02 trạng thái)
                self.assertEqual(self.h07(ht), (None, None))
                self.assertEqual(len(self.cau_codex), 1)
                cau = self.cau_codex[0]
                n = int(cau.split("–", 1)[1].split(" ", 1)[0])
                self.assertTrue(cau.startswith(lichsu.CHU["N18"].format(n=n)))           # dòng báo đã bỏ lượt
                du, cat = tin_trong(cau, tin)
                self.assertEqual(cat, [])
                self.assertEqual(du, [t for t in tin if t["luot"] > n])
                self.assertLessEqual(len(lichsu.khoi(du)), 81_654)

    def test_codex_app_server_theo_congcu_as(self):
        """Nhánh A / B theo kết quả `congcu_as` đã lưu (chỉ đọc – không chạy ca kiểm): có người nghe + đạt → có công cụ."""
        d = {"id": "x", "ma": "goi_chatgpt_01", "mohinh": None}
        self.assertFalse(congai._co_congcu_lichsu(d))                                    # không người nghe = exec
        tok = congai._NGHE.set(object())
        try:
            with mock.patch.object(congai, "_ban_codex", return_value="0.172.0"):
                for kq, mong in (({"dat": True}, True), ({"dat": False}, False), (None, False)):
                    with mock.patch("maychu.hethong.mohinh.nangcli.ket_qua_congcu", return_value=kq), \
                            mock.patch.object(congai, "_kiem_congcu_nen") as kiem:
                        self.assertIs(congai._co_congcu_lichsu(d), mong)
                        kiem.assert_not_called()
            self.assertTrue(congai._co_congcu_lichsu({"id": "c", "ma": "goi_claude_01", "mohinh": None}))
            self.assertFalse(congai._co_congcu_lichsu({"id": "k", "ma": "khoa_anthropic_01", "mohinh": None}))
        finally:
            congai._NGHE.reset(tok)


if __name__ == "__main__":
    unittest.main()
