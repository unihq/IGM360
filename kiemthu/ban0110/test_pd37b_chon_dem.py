"""Bài kiểm 0.11.0 – sửa sau P12 cho T2-02 (PD37): E1 đếm lần dùng phụ lục, C1 chèn tối đa 01 kỹ năng + 01 phụ lục.

- E1 (CDA phiếu 18 mục 15.8): lần dùng phụ lục ghi F04 `quytac` / `dung` / `<stem gốc>@` (không ghi mã chuẩn hóa dưới
  `kynang`); `kynang_dung` mang `kieu`, `goc` từ bảng tra chung; màn 27 đếm phụ lục theo `quytac` + stem. Kỹ năng trùng mã
  chuẩn hóa (tệp có từ trước D1) KHÔNG nhận lần dùng của phụ lục.
- C1 (CDA 15.9; CPO T2-02-HOI-TL cách B): chấm BM25 01 lần trên bảng chung, lấy mục cao nhất của TỪNG loại, mỗi mục tự qua
  `NGUONG_CHON` + cặp tiếng; khối phụ lục (PL02) SAU khối kỹ năng; dòng tham số Q29 chỉ đi với khối kỹ năng.
0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm (không /dulieu).
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import CO_GIT, tep_kynang
from kiemthu.ban0110.khung_p8 import MAU, NenP8, than
from kiemthu.ban0110.test_pd37_phuluc import TEN_PL, THAN_PL, tep_pl
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, kynang

STEM = "Quy_Dinh.Ban-2"
MA_PL = "quy-dinh-ban-2"
KN = MAU[0][0]   # phan-tich-du-lieu-nghiep-vu
CAU_CA_HAI = "Phân tích doanh thu, chi phí theo quy định giá bán và khuyến mại trên sàn kỳ T10 so với T9"
CAU_CHI_PL = "Quy định giá bán và khuyến mại trên sàn kỳ T10 thế nào"
CAU_CHI_KN = "Phân tích dữ liệu nghiệp vụ doanh thu, chi phí, dòng tiền kỳ T10 so với T9"


class NenPD37b(NenP8):
    def setUp(self):
        super().setUp()
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.nap_mau(co_ngung=False)
        kq = kynang.tai_len(tep_pl(STEM).encode(), self.ng, self.dl)
        self.assertEqual((kq.get("kieu"), "loi" in kq, "loi_git" in kq), ("phuluc", False, False), kq)

    def f04(self) -> list[tuple]:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'dung' ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def dong_pl(self) -> dict:
        return next(x for x in kynang.danh_sach(self.dl)["quytac"] if x["kieu"] == "phuluc" and x["ma"] == STEM)

    def dong_kn(self, ma: str) -> dict | None:
        return next((x for x in kynang.danh_sach(self.dl)["kynang"] if x["ma"] == ma), None)


class KiemE1DemPhuluc(NenPD37b):
    def kiem_01_lan(self, dung: list) -> None:
        self.assertEqual(dung, [{"ma": MA_PL, "phienban": None, "kieu": "phuluc", "goc": STEM}])
        self.assertEqual(kynang.ghi_dung(dung, self.dl), 1)
        self.assertEqual(self.f04(), [("quytac", f"{STEM}@")])                     # không ghi mã chuẩn hóa dưới kynang
        self.assertEqual(self.dong_pl()["so_lan_dung"], 1)                          # màn 27: dòng phụ lục 01 lần
        self.assertIsNotNone(self.dong_pl()["lan_gannhat"])
        ct = kynang.chi_tiet(STEM, self.dl)
        self.assertEqual((ct["kieu"], ct["so_lan_dung"]), ("phuluc", 1))
        # kỹ năng trùng mã chuẩn hóa (tệp có từ trước D1 – giả bằng cách bỏ lớp chặn lúc tải) → kỹ năng 0 lần dùng
        with mock.patch.object(kynang, "ma_chuan_dang_co", return_value={"kynang": set(), "phuluc": {}}):
            kq = kynang.tai_len(tep_kynang(ma=MA_PL, ten="Kỹ năng trùng mã", than="# KN trùng\n").encode(), self.ng, self.dl)
        self.assertFalse("loi" in kq or "loi_git" in kq, kq)
        self.assertEqual(self.dong_kn(MA_PL)["so_lan_dung"], 0)
        self.assertEqual(kynang.chi_tiet(MA_PL, self.dl)["so_lan_dung"], 0)
        self.assertEqual(self.dong_pl()["so_lan_dung"], 1)

    def test_e1_claude_doc_tep(self):
        """Claude (cách D): slug `_kynang/quy-dinh-ban-2.md` đã Read → tra bảng chung → phụ lục + stem gốc."""
        self.kiem_01_lan(kynang.gan_loai([MA_PL], self.dl))

    def test_e1_codex_cong_cu(self):
        """Codex app-server (công cụ K23): mã trả thân thành công → `da_dung` mang kieu / goc."""
        cc = congai._CongCuKn(self.dl)
        self.assertIs(cc.xu_ly({"arguments": {"ma": MA_PL}})["success"], True)
        self.kiem_01_lan(cc.da_dung())

    def test_e1_codex_chen_san(self):
        """Codex exec / việc nền (cách A): khối phụ lục máy chủ chèn → `dung` mang kieu / goc."""
        kq = kynang.chon_cho_codex(CAU_CHI_PL, self.dl)
        self.kiem_01_lan(kq["dung"])

    def test_e1_ky_nang_van_dem_nhu_cu(self):
        """Kỹ năng vẫn ghi `kynang` / `<ma>@<bản>`; 02 loại cùng lượt → 02 dòng; trùng trong lượt → 01 dòng / loại."""
        ds = kynang.gan_loai([KN, MA_PL, KN], self.dl)
        self.assertEqual([x["kieu"] for x in ds], ["kynang", "phuluc", "kynang"])
        self.assertEqual(kynang.ghi_dung(ds, self.dl), 2)
        self.assertEqual(self.f04(), [("kynang", f"{KN}@1"), ("quytac", f"{STEM}@")])
        self.assertEqual(self.dong_kn(KN)["so_lan_dung"], 1)
        self.assertEqual(self.dong_pl()["so_lan_dung"], 1)


class KiemC1ChonHaiLoai(NenPD37b):
    def test_c1_khop_ca_hai_hai_khoi_dung_thu_tu(self):
        """Câu khớp cả 01 kỹ năng lẫn 01 phụ lục → 02 khối: kỹ năng (Q28 + Q29 + Q30 + thân) rồi phụ lục (PL02 + thân)."""
        diem = kynang.cham_bm25(kynang.tach_thamso(CAU_CA_HAI, self.dl)[1], kynang.bang_tra(self.dl))
        hai = {x[1]["kieu"]: x for x in reversed(diem)}
        self.assertGreaterEqual(hai["kynang"][0], kynang.NGUONG_CHON)
        self.assertGreaterEqual(hai["phuluc"][0], kynang.NGUONG_CHON)
        kq = kynang.chon_cho_codex(CAU_CA_HAI, self.dl)
        A = kynang.CHU_AI
        dau_kn = A["chen_dau"].format(ma=KN, ten=MAU[0][1])
        dau_pl = A["chen_dau_pl"].format(ma=MA_PL, ten=f"Phụ lục: {TEN_PL}")
        c = kq["chen"]
        self.assertTrue(c.startswith(dau_kn + "\n" + A["thamso"].split("{")[0]))
        i_kn, i_pl = c.index(dau_kn), c.index(dau_pl)
        self.assertLess(i_kn, i_pl)                                                  # phụ lục SAU kỹ năng
        self.assertIn(A["than_dau"] + "\n" + than(KN), c[:i_pl])
        self.assertTrue(c.endswith(dau_pl + "\n" + A["than_dau_pl"] + "\n" + THAN_PL))
        self.assertEqual(c.count(A["thamso"].split("{")[0]), 1)                     # Q29 01 lần, trong khối kỹ năng
        self.assertNotIn(A["thamso"].split("{")[0], c[i_pl:])
        self.assertEqual(c.count(dau_kn) + c.count(dau_pl), 2)
        self.assertEqual(kq["ma"], KN)
        self.assertEqual([(x["kieu"], x["ma"], x["goc"]) for x in kq["dung"]], [("kynang", KN, None), ("phuluc", MA_PL, STEM)])

    def test_c1_chi_phu_luc_khop_01_khoi_khong_q29(self):
        """Chỉ phụ lục khớp (câu có kỳ T10) → 01 khối phụ lục, KHÔNG có dòng tham số Q29, 0 Q28."""
        kq = kynang.chon_cho_codex(CAU_CHI_PL, self.dl)
        A = kynang.CHU_AI
        self.assertTrue(kq["thamso"]["ky"])                                          # câu có tham số mà không ghi Q29
        self.assertEqual(kq["chen"], A["chen_dau_pl"].format(ma=MA_PL, ten=f"Phụ lục: {TEN_PL}") + "\n"
                         + A["than_dau_pl"] + "\n" + THAN_PL)
        self.assertNotIn(A["thamso"].split("{")[0], kq["chen"])
        self.assertNotIn(A["chen_dau"].split("{")[0], kq["chen"])
        self.assertEqual([x["kieu"] for x in kq["dung"]], ["phuluc"])

    def test_c1_phu_luc_duoi_nguong_chi_ky_nang(self):
        """Phụ lục có điểm > 0 nhưng dưới `NGUONG_CHON` → chỉ chèn khối kỹ năng."""
        diem = kynang.cham_bm25(kynang.tach_thamso(CAU_CHI_KN, self.dl)[1], kynang.bang_tra(self.dl))
        pl = [x[0] for x in diem if x[1]["kieu"] == "phuluc"]
        self.assertTrue(pl and 0 < pl[0] < kynang.NGUONG_CHON, pl)
        kq = kynang.chon_cho_codex(CAU_CHI_KN, self.dl)
        self.assertNotIn(kynang.CHU_AI["chen_dau_pl"].split("{")[0], kq["chen"])
        self.assertNotIn(THAN_PL.strip(), kq["chen"])
        self.assertEqual([x["kieu"] for x in kq["dung"]], ["kynang"])

    def test_c1_cham_mot_lan_tren_bang_chung(self):
        """Điểm từng loại lấy từ 01 lần chấm trên bảng chung (giữ IDF như lúc đo ngưỡng) – không chấm riêng từng tập."""
        goi = []
        that = kynang.cham_bm25
        with mock.patch.object(kynang, "cham_bm25", side_effect=lambda c, ds: goi.append(len(ds)) or that(c, ds)):
            kynang.chon_cho_codex(CAU_CA_HAI, self.dl)
        self.assertEqual(goi, [len(kynang.bang_tra(self.dl))])


if __name__ == "__main__":
    unittest.main()
