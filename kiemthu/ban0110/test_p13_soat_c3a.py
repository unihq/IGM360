"""Bài kiểm 0.11.0 P13 cụm ③a – sửa theo CDA SOAT-C3a (phiếu 23 mục 11; CPO C3a-CDA, Tasklist_0110 "Làm rõ CDA SOAT-C3a").

- E-C3a-1: tóm lỗi (thieu / sai_khuon / qua_dai / rong / loi) để dấu trong bộ nhớ theo cuộc {mốc, độ dài phần chưa nén,
  số lần lỗi}: cùng mốc chỉ thử lại khi phần chưa nén dài thêm ≥ N so với lần lỗi trước, tối đa 02 lần lỗi / mốc; đồng bộ
  (trước lượt) không chạy lại khi lần trước cùng mốc lỗi; đổi mốc → thử lại được; hết hạn mức (hoãn) không tính là lỗi.
- N-C3a-1: `truoc_luot` chờ khóa xong, kết quả `da_tom` / `chua_can` / `doi_moc` → đọc lại gói.
- N-C3a-2: trần lịch sử trừ câu hỏi + câu N18 + nhãn khối – cả câu gửi ≤ trần, 0 cắt giữa tin.
Cả 02 trạng thái cờ `lichsu.NEN_BAT` (TẮT → 0 lượt tóm). CLI giả (`_goi_claude`), 0 lượt AI thật.
"""
import threading
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, chu_tin, goi_mau, hai_trang_thai, tin_trong
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, lichsu, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

CLAUDE = {"cua_so": 1_000_000, "co_congcu": True, "loai": "goi_claude"}
SAI = "- Ý không theo khuôn"


def vet_loi() -> dict:
    return vars(lichsu).get("_LOI", {})   # dấu lỗi theo cuộc (E-C3a-1)


class NenSoat(NenP13):
    def setUp(self):
        super().setUp()
        vet_loi().clear()
        self.nguon_claude(1)
        dm.danh_sach()

    def ls(self, n=50_000):
        return {"N": n, "co_congcu": True, "cuoc_nen": True}

    def goi(self, ht):
        return {**lichsu._doc(ht, self.dl), "hoi": "Câu hỏi mới", "n_ts": 50_000}

    def them_luot(self, ht, so_luot: int, tu: int, dai: int = 1250):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for i in range(tu, tu + so_luot):
                for vai in ("nguoi", "ai"):
                    trochuyen._ghi_tin(cn, ht, vai, chu_tin(i, vai, dai))
        finally:
            cn.close()

    def nen(self, ht):
        lichsu.sau_luot(ht, self.ls(), self.dl)
        self.cho_nen()


class KiemTomLoiNen(NenSoat):
    def test_loi_05_luot_sau_01_lan_goi(self):
        """Đường nền: tóm trả lỗi → 05 lượt sau (mỗi lượt dài thêm 2.500 < N) vẫn chỉ 01 lần gọi AI tóm."""
        for kieu, tra in (("sai_khuon", SAI), ("thieu", None), ("rong", "  ")):
            for bat in hai_trang_thai():
                with self.subTest(kieu=kieu, bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                    vet_loi().clear()
                    self.cau_tom.clear()
                    ht, _ = self.cuoc(30)
                    if tra is None:   # thiếu số quá 2.000 ký tự → 'thieu'
                        self.them_luot(ht, 0, 1)
                        cn = ketnoi.mo("Bot", self.dl)
                        try:
                            ids = [r[0] for r in cn.execute("SELECT id FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid",
                                                            (ht,))]
                            for k, i in enumerate(ids[:40]):
                                cn.execute("UPDATE tinnhan SET noidung = noidung || ? WHERE id = ?", (" " + " ".join(
                                    f"mã KHO{k * 100 + j} giá {k * 100 + j}.{j}5 USD." for j in range(1, 6)), i))
                        finally:
                            cn.close()
                        self.tom_tra = [ban_tom()]
                    else:
                        self.tom_tra = [tra]
                    self.nen(ht)
                    for k in range(5):
                        self.them_luot(ht, 1, 31 + k)
                        self.nen(ht)
                    self.assertEqual(len(self.cau_tom), 1 if bat else 0)
                    self.assertEqual(self.h07(ht), (None, None))

    def test_dai_them_n_thu_lai_toi_da_02(self):
        """Dài thêm ≥ N → thử lại; lỗi lần 02 ở cùng mốc → không thử nữa dù dài thêm; đổi mốc → thử lại."""
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            self.tom_tra = [SAI]
            ht, tin = self.cuoc(30)
            self.nen(ht)
            self.assertEqual(len(self.cau_tom), 1)
            self.them_luot(ht, 19, 31)                         # +19 lượt ≈ 48.000 < N 50.000 → chưa thử lại
            self.nen(ht)
            self.assertEqual(len(self.cau_tom), 1)
            self.them_luot(ht, 2, 50)                          # tổng dài thêm ≥ N → thử lại (lần lỗi 02)
            self.nen(ht)
            self.assertEqual(len(self.cau_tom), 2)
            self.them_luot(ht, 25, 52)                         # dài thêm ≥ N nữa nhưng đã 02 lần lỗi / mốc
            self.nen(ht)
            self.assertEqual(len(self.cau_tom), 2)
            self.dat_h07(ht, ban_tom(), tin[19]["id"])         # mốc đổi → thử lại được
            self.tom_tra = [ban_tom("- Ý mới")]
            self.nen(ht)
            self.assertEqual(len(self.cau_tom), 3)
            self.assertEqual(self.h07(ht)[0], ban_tom("- Ý mới"))
            self.assertNotIn(ht, vet_loi())                  # tóm được → bỏ dấu lỗi

    def test_het_han_muc_khong_tinh_loi(self):
        def het(taikhoan, cau, mohinh, cli=None):
            self.cau_tom.append(cau)
            raise congai.HetHanMuc("usage limit reached", {})

        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia(claude=het):
            ht, _ = self.cuoc(30)
            for _ in range(3):
                congai._HET_TK.clear()
                congai._HET_MH.clear()
                self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "hoan")
            self.assertEqual(len(self.cau_tom), 3)            # hoãn: lượt sau thử lại, không bị chặn
            self.assertNotIn(ht, vet_loi())


class KiemTomLoiDongBo(NenSoat):
    def test_dong_bo_khong_chay_lai_cung_moc(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                vet_loi().clear()
                self.cau_tom.clear()
                self.tom_tra = [SAI]
                ht, _ = self.cuoc(60)                         # > 2N → đồng bộ trước lượt
                for k in range(5):
                    g = self.goi(ht)
                    self.assertIs(lichsu.truoc_luot(g, ht, CLAUDE, self.dl), g)
                    self.them_luot(ht, 1, 61 + k)
                self.assertEqual(len(self.cau_tom), 1 if bat else 0)

    def test_duong_that_03_luot_lien(self):
        """`trochuyen.gui` 03 lượt liền, tóm luôn lỗi → ≤ 01 lần gọi AI tóm (đồng bộ + nền cộng lại)."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                vet_loi().clear()
                self.cau_tom.clear()
                self.tom_tra = [SAI]
                ht, _ = self.cuoc(60)
                for k in range(3):
                    self.assertEqual(trochuyen.gui(ht, self.ng, f"Câu hỏi {chr(97 + k)}", self.dl)["tra_loi"]["noidung"], "ok")
                    self.cho_nen()
                self.assertLessEqual(len(self.cau_tom), 1)
                self.assertEqual(len(self.cau_tom), 1 if bat else 0)


class KiemChoKhoaDocLai(NenSoat):
    def test_cho_khoa_xong_doc_lai(self):
        """Việc nền đang tóm (giữ khóa) → `truoc_luot` chờ; nền ghi xong → gói trả về có bản tóm mới (N-C3a-1)."""
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, tin = self.cuoc(60)
            vao, mo = threading.Event(), threading.Event()

            def cham(taikhoan, cau, mohinh, cli=None):
                vao.set()
                mo.wait(10)
                return self.goi_claude(taikhoan, cau, mohinh)

            ra = {}
            with self.cli_gia(claude=cham):
                t1 = lichsu.sau_luot(ht, self.ls(), self.dl)
                self.assertTrue(vao.wait(10))
                g = self.goi(ht)
                t2 = threading.Thread(target=lambda: ra.update(g=lichsu.truoc_luot(g, ht, CLAUDE, self.dl)))
                t2.start()
                t2.join(0.5)
                self.assertTrue(t2.is_alive())                  # đang chờ khóa cuộc
                mo.set()
                t1.join(10)
                t2.join(10)
            self.assertEqual(len(self.cau_tom), 1)              # lượt đồng bộ không gọi AI lần 02
            self.assertEqual((ra["g"]["tomtat"], ra["g"]["den_tin_id"]), (ban_tom(), tin[-13]["id"]))
            self.assertEqual(ra["g"]["hoi"], "Câu hỏi mới")


class KiemTranTruCauHoi(unittest.TestCase):
    def test_cau_hoi_dai_giam_luot_giu(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                g = goi_mau(200)
                ngan = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, False)
                dai = lichsu.dung_lichsu({**g, "hoi": "Câu hỏi dài " * 2_000}, "goi_chatgpt", {"cua_so": 258_400}, False)
                for kq in (ngan, dai):
                    self.assertLessEqual(len(kq["chu"]), 81_654)                  # cả câu gửi ≤ trần
                    self.assertEqual(tin_trong(kq["chu"], g["tin"])[1], [])
                self.assertGreaterEqual(dai["bo_den_luot"] - ngan["bo_den_luot"], 9)   # 24.000 ký tự ≈ 09–10 lượt

    def test_vua_tran_tinh_ca_cau_hoi(self):
        """Lịch sử vừa trần khi câu ngắn; câu hỏi dài làm vượt → bỏ lượt cũ (không gửi quá trần)."""
        g = goi_mau(30)                                       # ≈ 75.800 < 81.654
        self.assertEqual(lichsu.dung_lichsu(g, "khoa_openai", {"cua_so": 258_400}, False)["bo_den_luot"], 0)
        kq = lichsu.dung_lichsu({**g, "hoi": "x" * 10_000}, "khoa_openai", {"cua_so": 258_400}, False)
        self.assertGreater(kq["bo_den_luot"], 0)
        self.assertLessEqual(len(kq["chu"]), 81_654)

    def test_duong_nen_tinh_ca_cau_hoi(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            g = goi_mau(14)                                   # chưa tóm, ≈ 35.300 – đường nén gửi đủ
            kq = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 100_000}, True)   # trần 31.600 → không vừa
            self.assertLessEqual(len(kq["chu"]), lichsu.tran_antoan(100_000))
            g = goi_mau(12, dai=1000)                         # ≈ 24.300 vừa trần 31.600 khi câu ngắn
            self.assertTrue(lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 100_000}, True)["nen"])
            kq = lichsu.dung_lichsu({**g, "hoi": "y" * 10_000}, "goi_chatgpt", {"cua_so": 100_000}, True)
            self.assertFalse(kq["nen"])
            self.assertLessEqual(len(kq["chu"]), lichsu.tran_antoan(100_000))


if __name__ == "__main__":
    unittest.main()
