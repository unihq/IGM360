"""Bài kiểm 0.12.1a T121a-03 – chỉ mục chung của bộ não (QĐ463, QĐ505, QĐ814; CDA phiếu 24 mục 6.7.2, K8, K10).

Dựng từ thư mục ra đúng số đoạn; không đổi → không dựng; sửa 01 tệp → chỉ dựng tệp đó; có dấu chỉ mục cũ → dựng hết, xóa
dấu; "doanh thu" khớp "Doanh thu", "đ" khớp "d"; tệp `sources/` không có H16 `xong` → 0 đoạn, F04 01 dòng, tệp còn nguyên;
`SO_BANG` không đổi; tệp chỉ mục ngoài `bonao/`.
"""
import os
import time
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao, chimuc, ketnoi, maso, timchu


class KiemT121a03(NenP7):
    def setUp(self):
        super().setUp()
        self.h15 = maso.tao()

    def them_h16(self, trangthai="xong", h15=None):
        h16 = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT OR IGNORE INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')",
                       (h15 or self.h15, self.ng))
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc) VALUES (?, ?, 'kho', ?, '2026-12-10')",
                       (h16, h15 or self.h15, trangthai))
        finally:
            cn.close()
        return h16

    def ghi_md(self, h16, chu, h15=None):
        p = self.dl / "bonao" / "chung" / "sources" / (h15 or self.h15) / f"{h16}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(chu, encoding="utf-8")
        return p

    def tim(self, chu, ma="chung"):
        cn = chimuc.mo(ma, self.dl)
        try:
            return [r[0] for r in cn.execute(
                "SELECT d.duong FROM chimuc_tim t JOIN chimuc_doan d ON d.id = t.rowid WHERE chimuc_tim MATCH ?",
                (timchu.cau_tim(chu),))]
        finally:
            cn.close()

    def test_chia_doan(self):
        chu = "## trang 1\nDòng một.\nDòng hai.\n\nĐoạn hai.\n## trang 2\n" + "x" * 3000 + "\n"
        ds = chimuc.chia_doan(chu)
        self.assertEqual(ds[0], ("trang 1", 2, 3, "Dòng một.\nDòng hai."))
        self.assertEqual(ds[1], ("trang 1", 5, 5, "Đoạn hai."))
        self.assertEqual([x[0] for x in ds[2:]], ["trang 2"] * 3)                 # 3.000 ký tự → 03 mẩu ≤ 1.400
        self.assertTrue(all(len(x[3]) <= chimuc.TOI_DA_DOAN for x in ds))
        self.assertEqual({(x[1], x[2]) for x in ds[2:]}, {(7, 7)})                 # giữ số dòng thật

    def test_dung_tim_va_dau_van_tay(self):
        a, b = self.them_h16(), self.them_h16()
        self.ghi_md(a, "## trang 1\nDoanh thu tháng 11 tăng.\n\nĐơn hàng đổi trả.\n")
        self.ghi_md(b, "## trang tính Kho, hàng 1–5\nTồn kho cuối kỳ.\n")
        kq = chimuc.dung_lai("chung", self.dl)
        self.assertEqual((kq["dung"], kq["so_tep"], kq["so_doan"]), (True, 2, 3))
        self.assertEqual(len(self.tim("doanh thu")), 1)
        self.assertEqual(len(self.tim("Doanh Thu")), 1)
        self.assertEqual(len(self.tim("don hang")), 1)                            # "đ" khớp "d", bỏ dấu
        self.assertEqual(len(self.tim("tồn kho")), 1)
        # không đổi → không dựng
        self.assertFalse(chimuc.dung_lai("chung", self.dl)["dung"])
        # sửa 01 tệp → chỉ dựng tệp đó
        time.sleep(0.01)
        self.ghi_md(b, "## trang tính Kho, hàng 1–5\nHàng chậm bán.\n")
        kq = chimuc.dung_lai("chung", self.dl)
        self.assertEqual((kq["dung"], kq["het"], kq["doi"], kq["bo"]), (True, False, 1, 0))
        self.assertEqual(self.tim("tồn kho"), [])
        self.assertEqual(len(self.tim("chậm bán")), 1)
        self.assertTrue(chimuc.kiem("chung", self.dl))

    def test_mo_coi_khong_vao_chimuc(self):
        a = self.them_h16()
        cho = self.them_h16("cho")
        self.ghi_md(a, "Doanh thu.\n")
        p_cho = self.ghi_md(cho, "Chữ của tệp chưa xong.\n")
        p_la = self.ghi_md("01KHONGCODONG", "Tệp mồ côi sau quay về.\n")
        kq = chimuc.dung_lai("chung", self.dl)
        self.assertEqual(kq["so_tep"], 1)
        self.assertEqual(len(kq["mo_coi"]), 2)
        self.assertTrue(p_cho.exists() and p_la.exists())                         # không tự xóa
        self.assertEqual(self.tim("mồ côi"), [])
        dong = self.f04("bonao")
        self.assertEqual(len([d for d in dong if "chimuc_mo_coi" in d]), 1)
        self.assertFalse(any("sau quay về" in str(d) for d in dong))              # F04 không ghi chữ tài liệu

    def test_dau_chimuc_cu_dung_het(self):
        a = self.them_h16()
        self.ghi_md(a, "Doanh thu.\n")
        chimuc.dung_lai("chung", self.dl)
        bonao.danh_dau_chimuc_cu(self.dl)
        kq = chimuc.dung_lai_het(self.dl)
        self.assertTrue(kq["chung"]["het"])
        self.assertFalse(bonao.chimuc_cu(self.dl))

    def test_xoa_tep_chimuc_dung_lai(self):
        a = self.them_h16()
        self.ghi_md(a, "Doanh thu.\n\nLợi nhuận.\n")
        chimuc.dung_lai("chung", self.dl)
        os.remove(chimuc.duong("chung", self.dl))
        for duoi in ("-wal", "-shm"):
            p = chimuc.duong("chung", self.dl).with_name("chung.sqlite3" + duoi)
            if p.exists():
                os.remove(p)
        self.assertFalse(chimuc.kiem("chung", self.dl))
        self.assertEqual(chimuc.dung_lai("chung", self.dl)["so_doan"], 2)
        self.assertTrue(chimuc.kiem("chung", self.dl))

    def test_ngoai_bonao_ngoai_so_bang(self):
        so = ketnoi.SO_BANG
        a = self.them_h16()
        self.ghi_md(a, "Doanh thu.\n")
        chimuc.dung_lai("chung", self.dl)
        p = chimuc.duong("chung", self.dl)
        self.assertEqual(p.parent, self.dl / "chimuc")
        self.assertNotIn("bonao", p.parts)
        self.assertEqual(ketnoi.SO_BANG, so)
        if os.name == "posix":
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertEqual(p.parent.stat().st_mode & 0o777, 0o700)

    def test_loc_h15_trong_sql(self):
        h15b = maso.tao()
        a, b = self.them_h16(), self.them_h16(h15=h15b)
        self.ghi_md(a, "Doanh thu A.\n")
        self.ghi_md(b, "Doanh thu B.\n", h15=h15b)
        chimuc.dung_lai("chung", self.dl)
        cn = chimuc.mo("chung", self.dl)
        try:
            ds = cn.execute("SELECT d.noidung FROM chimuc_tim t JOIN chimuc_doan d ON d.id = t.rowid "
                            "WHERE chimuc_tim MATCH ? AND d.nhom_id = ?", (timchu.cau_tim("doanh thu"), h15b)).fetchall()
        finally:
            cn.close()
        self.assertEqual([r[0] for r in ds], ["Doanh thu B."])


if __name__ == "__main__":
    unittest.main()
