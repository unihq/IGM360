"""Bài kiểm 0.12.3 T123-02 – chỉ mục tri thức + bảng nguồn QĐ507 (QĐ507, QĐ601, QĐ828; CDA phiếu 24 mục 6.30.1, 6.30.2 (4),
6.12 P4; 6.31 điểm 02-1 … 02-6). 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao, chimuc, ketnoi, maso, trithuc

NGAY = "2026-12-11"


class KiemT12302(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.h15, self.h16 = maso.tao(), maso.tao()

    def cm(self, sql, *ts, ma="chung"):
        cn = chimuc.mo(ma, self.dl)
        try:
            return cn.execute(sql, ts).fetchall()
        finally:
            cn.close()

    def tl(self, h16, go=False, thay_cho=None, trangthai="xong"):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT OR IGNORE INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')",
                       (self.h15, self.ng))
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc, go_luc, thay_cho_id)"
                       " VALUES (?, ?, 'kho', ?, '2026-12-10', ?, ?)",
                       (h16, self.h15, trangthai, "2026-12-11" if go else None, thay_cho))
        finally:
            cn.close()

    def nguon(self, *h16):
        return " ".join(f"[[sources/{self.h15}/{h}.md]]" for h in h16)

    def them(self, nd, **kw):
        d = {"loai": "trithuc", "noidung": nd, "nhan": ["mang/kd"], "nguon": "", "dotin": 2, **kw}
        return trithuc.them("chung", d, NGAY, self.dl)["ma_moi"][0]

    # 02-1, 02-2: đổi phiên bản → dựng lại hết, có bản ghi tri thức; xóa tệp chỉ mục → dựng lại đủ
    def test_dung_lai(self):
        a = self.them("Giá vốn bình quân", nguon=self.nguon(self.h16))
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual(self.cm("SELECT ma, loai, mang, trangthai FROM chimuc_trithuc"), [(a, "trithuc", "kd", "mo")])
        self.assertEqual(self.cm("SELECT ma_dong, tailieu_id, nhom_id FROM chimuc_nguon"), [(a, self.h16, self.h15)])
        self.cm("UPDATE chimuc_meta SET giatri = '1' WHERE khoa = 'phienban'")
        self.cm("DELETE FROM chimuc_trithuc")
        self.assertTrue(chimuc.dung_lai("chung", self.dl)["het"])
        self.assertEqual(len(self.cm("SELECT 1 FROM chimuc_trithuc")), 1)
        self.assertEqual(self.cm("SELECT giatri FROM chimuc_meta WHERE khoa = 'phienban'"), [("2",)])
        p = chimuc.duong("chung", self.dl)
        for x in (p, p.with_name(p.name + "-wal"), p.with_name(p.name + "-shm")):
            x.unlink(missing_ok=True)
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual(self.cm("SELECT ma_dong, tailieu_id FROM chimuc_nguon"), [(a, self.h16)])
        self.assertTrue(chimuc.kiem("chung", self.dl))
        # chỉ mục ngoài 07 tệp, ngoài bộ não
        self.assertFalse(str(p).startswith(str(bonao.thumuc_bonao(self.dl))))

    # 02-3: nguồn sai dạng → bỏ cặp, dòng vẫn vào chỉ mục
    def test_nguon_sai_dang(self):
        xau = [f"[[sources/{self.h15}/../{self.h16}.md]]", f"[[sources/x/{self.h16}.md]]", f"[[sources/{self.h15}/abc.md]]",
               f"[[sources/{self.h15}/{self.h16.lower()}.md]]"]
        a = self.them("Mục nguồn xấu", nguon=" ".join(xau))
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual(self.cm("SELECT ma FROM chimuc_trithuc"), [(a,)])
        self.assertEqual(self.cm("SELECT * FROM chimuc_nguon"), [])

    # 02-4: dòng hết hiệu lực vẫn trong chỉ mục; tệp đổi → chỉ mục theo
    def test_het_hieu_luc(self):
        a = self.them("Mục sẽ gỡ")
        chimuc.dung_lai("chung", self.dl)
        trithuc.go("chung", a, "2026-12-12", self.dl)
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual(self.cm("SELECT hieuluc_tu, hieuluc_den, trangthai FROM chimuc_trithuc"), [(NGAY, "2026-12-12", "dong")])

    # 02-4: nguồn gỡ hết → go; nguồn bị thay → cho_ra; còn nguồn dùng được → không có
    def test_nguon_dong(self):
        g, t, con, moi = maso.tao(), maso.tao(), maso.tao(), maso.tao()
        self.tl(g, go=True)
        self.tl(t)
        self.tl(moi, thay_cho=t)
        self.tl(con)
        a = self.them("Chỉ nguồn đã gỡ", nguon=self.nguon(g))
        b = self.them("Nguồn bị thay", nguon=self.nguon(t))
        c = self.them("Còn 01 nguồn", nguon=self.nguon(g, con))
        d = self.them("Không nguồn tài liệu")
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.nguon_dong("chung", self.dl)
        self.assertEqual(kq, {a: "go", b: "cho_ra"})
        self.assertNotIn(c, kq)
        self.assertNotIn(d, kq)

    # 02-5: tri thức không ra ở tìm kho
    def test_khong_lan_vao_kho(self):
        self.them("Chiết khấu khách sỉ mười phần trăm")
        chimuc.dung_lai("chung", self.dl)
        self.tl(self.h16)
        kq = chimuc.tim("chung", "chiết khấu khách sỉ", [self.h15], thumuc=self.dl)
        self.assertEqual(kq.get("doan") or [], [])
        self.assertEqual(len(self.cm("SELECT rowid FROM chimuc_tt_tim WHERE chimuc_tt_tim MATCH 'khau'")), 1)
        self.assertEqual(self.cm("SELECT COUNT(*) FROM chimuc_doan"), [(0,)])

    # 02-6: 01 tệp chỉ mục / bộ não, không lẫn
    def test_tach_bo_nao(self):
        bonao.tao_bonao("kh01", self.dl)
        trithuc.them("kh01", {"loai": "suthat", "noidung": "Riêng bộ não khách", "dotin": 2}, NGAY, self.dl)
        self.them("Bộ não chung")
        chimuc.dung_lai("chung", self.dl)
        chimuc.dung_lai("kh01", self.dl)
        self.assertEqual([x[0] for x in self.cm("SELECT noidung FROM chimuc_trithuc")], ["Bộ não chung"])
        self.assertEqual([x[0] for x in self.cm("SELECT noidung FROM chimuc_trithuc", ma="kh01")], ["Riêng bộ não khách"])


    # CDA 6.33 (QĐ584): nguồn không có trong Bot / project khác bộ não / bóc lỗi / ghi sai project → không dùng được
    def test_nguon_khong_hop_le(self):
        khac, h_khac, h_loi, h_sai = maso.tao(), maso.tao(), maso.tao(), maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai, bonao) VALUES (?, 'K', ?, 'dung', 'kh01')",
                       (khac, self.ng))
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc) VALUES (?, ?, 'kho', 'xong',"
                       " '2026-12-10')", (h_khac, khac))
        finally:
            cn.close()
        self.tl(h_loi, trangthai="loi")
        self.tl(h_sai)
        a = self.them("Nguồn không có", nguon=self.nguon(maso.tao()))
        b = self.them("Nguồn bộ não khác", nguon=f"[[sources/{khac}/{h_khac}.md]]")
        c = self.them("Nguồn bóc lỗi", nguon=self.nguon(h_loi))
        d = self.them("Nguồn ghi sai project", nguon=f"[[sources/{khac}/{h_sai}.md]]")
        e = self.them("Nguồn dùng được", nguon=self.nguon(h_sai))
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual(chimuc.nguon_dong("chung", self.dl), {a: "go", b: "go", c: "go", d: "go"})
        self.assertNotIn(e, chimuc.nguon_dong("chung", self.dl))

if __name__ == "__main__":
    unittest.main()
