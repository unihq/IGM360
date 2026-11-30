"""Bài kiểm 0.11.0 P13 T3-02 [DL] (QĐ725 (3); PT-P13 chốt chặn (1)–(4); CDA PTD-23 mục 3 (2), 10 (8); CPO C3a-TL; CDO N34–N38).

Việc tóm: nền sau lượt khi phần chưa nén ngoài 06 lượt > N; đồng bộ trước lượt khi > 2N; gộp bản tóm cũ + ĐỦ đoạn mới
(không cắt từng tin); khuôn 06 mục ≤ 6.000 ký tự (vượt → gộp lại 01 lần, vẫn vượt → bỏ); `congai.goi(loai_viec=
"viecnen_chung", bo_kynang=True)`; ghi H07 `tomtat` + `tomtat_den_tin_id` 01 giao dịch kèm điều kiện mốc cũ chưa đổi; hết
hạn mức → hoãn (lượt không hỏng); 01 việc tóm / cuộc. Cờ TẮT → 0 lượt tóm. CLI giả (`_goi_claude`), 0 lượt AI thật.
"""
import threading
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, hai_trang_thai
from maychu.hethong.mohinh import congai, lichsu
from maychu.hethong.mohinh import danhmuc_mohinh as dm

CLAUDE = {"cua_so": 1_000_000, "co_congcu": True, "loai": "goi_claude"}


class NenTom(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        dm.danh_sach()

    def ls(self, n=50_000, co=True, nen=True):
        return {"N": n, "co_congcu": co, "cuoc_nen": nen}

    def goi(self, ht, bo=None):
        g = lichsu._doc(ht, self.dl, bo)
        return {**g, "hoi": "Câu hỏi mới", "n_ts": 50_000}


class KiemTomNen(NenTom):
    def test_duoi_n_khong_tom(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                ht, _ = self.cuoc(20)                       # 14 lượt ngoài 06 lượt ≈ 35.000 < N 50.000
                lichsu.sau_luot(ht, self.ls(), self.dl)
                self.cho_nen()
                self.assertEqual(self.cau_tom, [])
                self.assertEqual(self.h07(ht), (None, None))

    def test_qua_n_tom_nen_01_luot(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                self.cau_tom.clear()
                ht, tin = self.cuoc(30)                     # 24 lượt ngoài 06 lượt ≈ 60.700 > N, < 2N
                with self.cli_gia(), mock.patch.object(congai, "goi", wraps=congai.goi) as g:
                    t = lichsu.sau_luot(ht, self.ls(), self.dl)
                    self.cho_nen()
                if not bat:                                 # TẮT: 0 việc nền, 0 lượt tóm
                    self.assertIsNone(t)
                    self.assertEqual(self.cau_tom, [])
                    self.assertEqual(self.h07(ht), (None, None))
                    continue
                self.assertEqual(len(self.cau_tom), 1)
                self.assertEqual(self.h07(ht), (ban_tom(), tin[-13]["id"]))     # mốc = tin cuối của lượt 24
                k = g.call_args.kwargs
                self.assertEqual((k["loai_viec"], k["bo_kynang"]), ("viecnen_chung", True))
                self.assertNotIn("lichsu", k)
                cau = self.cau_tom[0]
                self.assertTrue(cau.startswith(lichsu.CHU["N34"].replace("{toida}", "6.000")))
                self.assertIn("\n\nBản tóm hiện có: chưa có.\n\nĐoạn hội thoại cần gộp thêm (lượt 1–24):\nLượt 1\n", cau)
                for t in tin[:-12]:                          # ĐỦ đoạn: mỗi tin nguyên văn (không cắt 1.500 ký tự / tin)
                    self.assertIn(lichsu.dong(t), cau)
                for t in tin[-12:]:                          # 06 lượt gần nhất không vào bản tóm
                    self.assertNotIn(t["noidung"], cau)

    def test_khong_cong_cu_hoac_cuoc_tat(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, _ = self.cuoc(30)
            for ls in (self.ls(co=False), self.ls(nen=False), None):
                self.assertIsNone(lichsu.sau_luot(ht, ls, self.dl))
            self.cho_nen()
            self.assertEqual(self.cau_tom, [])

    def test_gop_ban_tom_cu(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, tin = self.cuoc(40)
            cu = ban_tom("- Ý cũ")
            self.dat_h07(ht, cu, tin[19]["id"])           # đã tóm lượt 1–10
            self.tom_tra = [ban_tom("- Ý mới")]
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")
            cau = self.cau_tom[0]
            self.assertIn("\n\nBản tóm hiện có (lượt 1–10):\n" + cu + "\n\nĐoạn hội thoại cần gộp thêm (lượt 11–34):\n", cau)
            self.assertNotIn(lichsu.dong(tin[19]), cau)
            self.assertEqual(self.h07(ht), (ban_tom("- Ý mới"), tin[-13]["id"]))

    def test_mot_viec_moi_cuoc(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, _ = self.cuoc(30)
            vao, mo = threading.Event(), threading.Event()

            def cham(taikhoan, cau, mohinh, cli=None):
                vao.set()
                mo.wait(10)
                return self.goi_claude(taikhoan, cau, mohinh)

            with self.cli_gia(claude=cham):
                t1 = lichsu.sau_luot(ht, self.ls(), self.dl)
                self.assertTrue(vao.wait(10))
                self.assertIsNone(lichsu.sau_luot(ht, self.ls(), self.dl))        # đang có việc nền của cuộc này
                self.assertEqual(lichsu.tom(ht, 50_000, self.dl, cho=False), "dang_tom")
                mo.set()
                t1.join(10)
            self.assertEqual(len(self.cau_tom), 1)


class KiemTomTruocLuot(NenTom):
    def test_qua_2n_tom_dong_bo(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                self.cau_tom.clear()
                ht, tin = self.cuoc(60)                     # 54 lượt ngoài 06 lượt ≈ 136.000 > 2N 100.000
                g = self.goi(ht)
                moi = lichsu.truoc_luot(g, ht, CLAUDE, self.dl)
                if not bat:
                    self.assertIs(moi, g)
                    self.assertEqual(self.cau_tom, [])
                    continue
                self.assertEqual(len(self.cau_tom), 1)
                self.assertEqual((moi["tomtat"], moi["den_tin_id"]), (ban_tom(), tin[-13]["id"]))
                self.assertEqual((moi["hoi"], moi["n_ts"]), ("Câu hỏi mới", 50_000))
                kq = lichsu.dung_lichsu(moi, "goi_claude", CLAUDE, True)
                self.assertTrue(kq["nen"])

    def test_tu_n_den_2n_khong_tom_dong_bo(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, _ = self.cuoc(30)
            g = self.goi(ht)
            self.assertIs(lichsu.truoc_luot(g, ht, CLAUDE, self.dl), g)
            self.assertEqual(self.cau_tom, [])

    def test_khong_cong_cu_khong_tom(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, _ = self.cuoc(60)
            g = self.goi(ht)
            self.assertIs(lichsu.truoc_luot(g, ht, {**CLAUDE, "co_congcu": False}, self.dl), g)
            self.assertIs(lichsu.truoc_luot(g, ht, None, self.dl), g)
            self.assertEqual(self.cau_tom, [])

    def test_het_han_muc_hoan(self):
        """Hết hạn mức lúc tóm → hoãn: H07 giữ nguyên, lượt không hỏng (gói cũ → trần an toàn)."""
        def het(taikhoan, cau, mohinh, cli=None):
            raise congai.HetHanMuc("usage limit reached", {})

        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia(claude=het):
                congai._HET_TK.clear()
                ht, _ = self.cuoc(60)
                g = self.goi(ht)
                self.assertIs(lichsu.truoc_luot(g, ht, CLAUDE, self.dl), g)
                self.assertEqual(self.h07(ht), (None, None))
                if bat:
                    congai._HET_TK.clear()
                    self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "hoan")
                kq = lichsu.dung_lichsu(g, "goi_claude", CLAUDE, True)
                self.assertFalse(kq["nen"])
                self.assertTrue(kq["chu"].endswith("Câu hỏi mới"))


class KiemGopLai(NenTom):
    def test_qua_6000_gop_lai_01_lan(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, tin = self.cuoc(30)
            dai = ban_tom("- " + ("ý dài " * 1200).strip())
            self.tom_tra = [dai, ban_tom("- Ý gọn")]
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")
            self.assertEqual(len(self.cau_tom), 2)
            gop = self.cau_tom[1]
            self.assertIn(lichsu.CHU["N36"].replace("{n}", lichsu.so_cham(len(dai))).replace("{toida}", "6.000"), gop)
            self.assertIn("\n\nBản tóm cần viết lại:\n" + dai, gop)
            self.assertTrue(gop.startswith(lichsu.CHU["N34"].replace("{toida}", "6.000")))    # đi kèm khuôn N34
            self.assertEqual(self.h07(ht)[0], ban_tom("- Ý gọn"))

    def test_van_qua_6000_bo(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, _ = self.cuoc(30)
            dai = ban_tom("- " + "ý dài " * 1200)
            self.tom_tra = [dai, dai]
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "qua_dai")
            self.assertEqual(len(self.cau_tom), 2)                    # 01 lần gộp lại, không lần thứ 03
            self.assertEqual(self.h07(ht), (None, None))              # không cắt câm, không ghi

    def test_sai_khuon_hoac_rong_bo(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, _ = self.cuoc(30)
            self.tom_tra = ["- Ý không theo khuôn"]
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "sai_khuon")
            self.tom_tra = ["   "]
            self.cau_tom.clear()
            lichsu._LOI.clear()   # E-C3a-1 (CDA SOAT-C3a): bỏ dấu lỗi lần 01 để xét riêng ca "rong"
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "rong")
            self.assertEqual(self.h07(ht), (None, None))


class KiemMocDoi(NenTom):
    def test_moc_doi_trong_luc_tom_khong_de(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, tin = self.cuoc(30)

            def chen(taikhoan, cau, mohinh, cli=None):
                self.dat_h07(ht, "bản khác", tin[1]["id"])           # việc khác vừa đổi mốc
                return self.goi_claude(taikhoan, cau, mohinh)

            with self.cli_gia(claude=chen):
                self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "doi_moc")
            self.assertEqual(self.h07(ht), ("bản khác", tin[1]["id"]))


if __name__ == "__main__":
    unittest.main()
