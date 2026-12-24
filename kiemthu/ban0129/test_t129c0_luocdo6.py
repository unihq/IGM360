"""0.12.9 T129-C0 – lược đồ bản 6: C14 `chiso_shop` thêm 04 cột tiền (QĐ50, QĐ868, QĐ905).

Tạo mới đủ 04 cột, 0 bảng mới · nâng 5 → 6 ra đúng như tạo mới, giữ đủ dòng và từng giá trị cũ, cột mới trống · nâng hỏng
giữa chừng trả cả 07 tệp về bản 5 · quay về 6 → 5 mất đúng 04 cột, giữ dòng đã có trước khi nâng · tiền ngoài danh sách bị
chặn · tỷ giá mà C14 đã dùng ở kỳ đã khóa sổ thì giữ nguyên. Dữ liệu bản 5 dựng từ `luocdo_ban5/` (đúng lược đồ 0.12.8
`ffd19af`). Tên, số giả; 0 mạng, 0 gọi CLI thật.
"""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import dsmorong, ketnoi, khoitao, maso, muigio
from maychu.hethong import antoan, tygia

BAN5 = Path(__file__).resolve().parent / "luocdo_ban5"
COT_TIEN = ["tien_ma", "sotien_nguyente", "sotien_quydoi", "tygia_id"]
COT_CU = ("id", "ky", "ngay", "ma_chiso", "giatri", "so_vipham", "nguon", "nhan_du", "tao_luc")


def dung_ban5(dl: Path) -> None:
    """07 tệp đúng lược đồ bản 5 (0.12.8)."""
    dl.mkdir(parents=True, exist_ok=True)
    for ten in ketnoi.CAC_FILE:
        cn = ketnoi.mo(ten, dl)
        try:
            cn.executescript((BAN5 / f"{ten}.sql").read_text(encoding="utf-8"))
            cn.execute("PRAGMA user_version=5")
            khoitao._dong_khoitao(cn, ten)
        finally:
            cn.close()


class Nen(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.g = Path(self.tam.name)
        self.dl = self.g / "dulieu"
        bien = mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat",
                                            "IGM360_CLAUDE_CLI": str(self.g / "khong_co_cli_claude"),
                                            "IGM360_CODEX_CLI": str(self.g / "khong_co_cli_codex")})
        bien.start()
        self.addCleanup(bien.stop)
        antoan.CHE_DO.update(an_toan=False, den=None, luc=None, lydo=None)
        self.addCleanup(antoan.CHE_DO.update, an_toan=False, den=None, luc=None, lydo=None)

    def chay(self, sql, ts=(), ten="Dulieu_Chinh", dl=None):
        cn = ketnoi.mo(ten, dl or self.dl)
        try:
            return cn.execute(sql, ts).fetchall()
        finally:
            cn.close()

    def cot(self, bang="chiso_shop", dl=None):
        return [r[1] for r in self.chay(f"PRAGMA table_info({bang})", dl=dl)]

    def ban(self, dl=None):
        return {self.chay("PRAGMA user_version", ten=t, dl=dl)[0][0] for t in ketnoi.CAC_FILE}

    def dong_cu(self) -> list:
        """03 dòng C14 giả ở bản 5: số đơn, điểm shop, 01 dòng số trống."""
        for i, (ma, so) in enumerate((("so_don", 4200), ("diem_shop", 470), ("so_koc", None)), 1):
            self.chay("INSERT INTO chiso_shop (id, ky, ngay, ma_chiso, giatri, so_vipham, nguon, nhan_du, tao_luc)"
                      " VALUES (?, '2026-11', ?, NULL, ?, ?, 'file', 'du', ?)",
                      (maso.tao(), f"2026-11-0{i}", so, i, f"2026-12-0{i}T08:00:00+07:00"))
        return self.doc_cu()

    def doc_cu(self, dl=None) -> list:
        return self.chay(f"SELECT {', '.join(COT_CU)} FROM chiso_shop ORDER BY ngay", dl=dl)


class KiemTaoMoi(Nen):
    def test_tao_moi_du_04_cot_cuoi_bang_0_bang_moi(self):
        kq = khoitao.tao_het(self.dl)
        self.assertEqual(self.ban(), {6})
        self.assertEqual(sum(kq.values()), 125)                       # QĐ905: chỉ thêm cột, không thêm bảng
        self.assertEqual(self.cot()[-4:], COT_TIEN)
        tt = {r[1]: r for r in self.chay("PRAGMA table_info(chiso_shop)")}
        for c, kieu in zip(COT_TIEN, ("TEXT", "INTEGER", "INTEGER", "TEXT")):
            self.assertEqual((tt[c][2], tt[c][3], tt[c][4]), (kieu, 0, None), c)      # cho phép trống, không mặc định
        self.assertIn(("tygia_ngay", "tygia_id"), {(r[2], r[3]) for r in self.chay("PRAGMA foreign_key_list(chiso_shop)")})

    def test_tien_ngoai_danh_sach_bi_chan(self):
        khoitao.tao_het(self.dl)
        chen = "INSERT INTO chiso_shop (id, ngay, tien_ma, sotien_nguyente) VALUES (?, '2026-11-01', ?, 1250)"
        self.chay(chen, (maso.tao(), "MYR"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.chay(chen, (maso.tao(), "TIEN_LA"))


class KiemNang(Nen):
    def test_nang_ra_dung_nhu_tao_moi(self):
        dung_ban5(self.dl)
        self.assertEqual(self.ban(), {5})
        self.assertNotIn("tien_ma", self.cot())
        khoitao.tao_het(self.dl)
        moi = self.g / "moi"
        khoitao.tao_het(moi)
        for ten in ketnoi.CAC_FILE:
            q = "SELECT type, name, tbl_name FROM sqlite_master ORDER BY type, name"
            a, b = self.chay(q, ten=ten), self.chay(q, ten=ten, dl=moi)
            self.assertEqual(a, b, ten)
            for loai, bang, _ in a:
                if loai == "table":
                    self.assertEqual(self.chay(f"PRAGMA table_xinfo('{bang}')", ten=ten),
                                     self.chay(f"PRAGMA table_xinfo('{bang}')", ten=ten, dl=moi), f"{ten}.{bang}")
        self.assertEqual(self.ban(), {6})

    def test_nang_giu_du_dong_cot_moi_trong_chay_lai_khong_doi(self):
        dung_ban5(self.dl)
        truoc = self.dong_cu()
        self.assertEqual(len(truoc), 3)
        for _ in range(2):                                            # lần 02: chạy lại không đổi gì
            khoitao.tao_het(self.dl)
            self.assertEqual(self.doc_cu(), truoc)
            self.assertEqual(self.chay(f"SELECT DISTINCT {', '.join(COT_TIEN)} FROM chiso_shop"), [(None,) * 4])
        self.assertEqual(self.doc_cu(dl=self.dl / "saoluu" / "truoc_nangcap_v06"), truoc)      # bản chụp trước khi nâng

    def test_nang_hong_giua_chung_tra_ca_07_tep_ve_ban_5(self):
        """Hỏng ở đúng bước thêm cột, và hỏng ở tệp nâng sau cùng (các tệp trước đã nâng xong)."""
        that = khoitao.tao_mot

        def hong_cuoi(ten, *a, **k):
            if ten == ketnoi.CAC_FILE[-1]:
                raise RuntimeError("hỏng giả")
            return that(ten, *a, **k)
        for i, (ten_ham, thay) in enumerate((("_them_cot", mock.Mock(side_effect=RuntimeError("hỏng giả"))), ("tao_mot", hong_cuoi))):
            with self.subTest(ten_ham):
                self.dl = self.g / f"dulieu{i}"
                dung_ban5(self.dl)
                truoc = self.dong_cu()
                with mock.patch.object(khoitao, ten_ham, thay), self.assertRaisesRegex(RuntimeError, "hỏng giả"):
                    khoitao.tao_het(self.dl)
                self.assertEqual(self.ban(), {5})
                self.assertNotIn("tien_ma", self.cot())
                self.assertEqual(self.doc_cu(), truoc)
                self.assertIsNone(antoan.doc(self.dl).get("dang_nang"))
                khoitao.tao_het(self.dl)                              # hết hỏng: nâng lại được
                self.assertEqual((self.ban(), self.doc_cu()), ({6}, truoc))


class KiemQuayVe6ve5(Nen):
    def test_quay_ve_mat_dung_04_cot_giu_dong_cu(self):
        from maychu import chay
        dung_ban5(self.dl)
        truoc = self.dong_cu()
        khoitao.tao_het(self.dl)
        self.chay("INSERT INTO chiso_shop (id, ngay, tien_ma, sotien_nguyente) VALUES (?, '2026-12-01', 'MYR', 1250)", (maso.tao(),))
        g = self.g / "app"
        (g / "ban_truoc" / "maychu").mkdir(parents=True)
        (g / "VERSION").write_text("0.12.9", encoding="utf-8")
        (g / "ban_truoc" / "VERSION").write_text("0.12.8", encoding="utf-8")
        antoan.ghi(self.dl, chay_ban_truoc={"ban_anh": "0.12.9", "ban_truoc": "0.12.8", "nguoi": None,
                                            "tra_du_lieu": {"thumuc": "truoc_nangcap_v06", "tep": list(ketnoi.CAC_FILE)}})
        self.assertEqual(chay.chon(self.dl, g), g / "ban_truoc")
        self.assertEqual(self.ban(), {5})
        self.assertFalse(set(COT_TIEN) & set(self.cot()))
        self.assertEqual(self.doc_cu(), truoc)                        # dòng nạp sau khi nâng mất, dòng trước khi nâng còn đủ


class KiemDanhSach(Nen):
    """Thiết kế mục 1.5: 09 mã chỉ số shop (03 tiền, 06 không phải tiền), 02 loại lỗi mới ở cửa chờ."""
    CHISO = ["gmv", "giatri_huy", "giatri_hoan", "so_don", "don_huy", "don_hoan", "diem_shop", "so_koc", "so_video"]
    LOI = ["thieu_tygia", "o_loi"]

    def ds(self, ten):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return dsmorong.doc(cn, ten)
        finally:
            cn.close()

    def test_may_cai_moi(self):
        khoitao.tao_het(self.dl)
        self.assertEqual(self.ds("ds_chiso_shop"), self.CHISO)
        self.assertEqual(self.ds("ds_loai_loi_cuacho")[-2:], self.LOI)
        chen = "INSERT INTO chiso_shop (id, ngay, ma_chiso, giatri) VALUES (?, '2026-11-01', ?, 100)"
        for ma in self.CHISO:
            self.chay(chen, (maso.tao(), ma))
        with self.assertRaises(sqlite3.IntegrityError):
            self.chay(chen, (maso.tao(), "chiso_la"))

    def test_may_da_cai_nhan_gia_tri_moi_khong_mat_gia_tri_cu(self):
        dung_ban5(self.dl)
        self.chay("DELETE FROM thongso WHERE ten IN ('ds_chiso_shop', 'ds_loai_loi_cuacho')")
        for ten, gt in (("ds_chiso_shop", "[]"), ("ds_loai_loi_cuacho", '["file_la", "loi_tu_them"]')):    # như máy chạy 0.12.8
            self.chay("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, tao_luc) VALUES"
                      " (?, ?, ?, 'danhsach', '', '2026-09-01', 'hethong', '2026-09-01T08:00:00+07:00')", (maso.tao(), ten, gt))
        for _ in range(2):
            khoitao.tao_het(self.dl)
            self.assertEqual(self.ds("ds_chiso_shop"), self.CHISO)
            self.assertEqual(self.ds("ds_loai_loi_cuacho"), ["file_la", "loi_tu_them"] + self.LOI)
            for ten in ("ds_chiso_shop", "ds_loai_loi_cuacho"):                 # 01 dòng cũ đã đóng hạn + 01 dòng đang dùng
                self.assertEqual(self.chay("SELECT count(*), sum(hieuluc_den IS NULL) FROM thongso WHERE ten = ?", (ten,)), [(2, 1)], ten)


class KiemTygiaKhoaSo(Nen):
    def test_c14_trong_danh_sach_bang_dung_tygia(self):
        """QĐ868 C: C14 đã dùng tỷ giá ở kỳ đã khóa sổ thì tỷ giá đó được tính là đang giữ; kỳ chưa khóa thì không."""
        khoitao.tao_het(self.dl)
        ct, tg = maso.tao(), maso.tao()
        self.chay("INSERT INTO congty (id, ma, ten) VALUES (?, '1', 'Công ty giả')", (ct,))
        self.chay("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu, nguoi_nhap, tao_luc)"
                  " VALUES (?, 'MYR/VND', 'mua_chuyenkhoan', '2026-11-01', 5480250000, 'VCB', 0, 'hethong', ?)", (tg, muigio.gio_luu()))
        self.chay("INSERT INTO chiso_shop (id, congty_id, ky, ngay, tien_ma, sotien_nguyente, tygia_id)"
                  " VALUES (?, ?, '2026-11', '2026-11-01', 'MYR', 1250, ?)", (maso.tao(), ct, tg))
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            self.assertEqual(tygia.so_dong_khoaso(cn, tg), 0)
            cn.execute("INSERT INTO ky_chotso (id, congty_id, ky, trangthai) VALUES (?, ?, '2026-11', 'dachot')", (maso.tao(), ct))
            self.assertEqual(tygia.so_dong_khoaso(cn, tg), 1)
        finally:
            cn.close()


if __name__ == "__main__":
    unittest.main()
