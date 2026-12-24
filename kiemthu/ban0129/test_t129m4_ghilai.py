"""Tệp đã ghi mà tệp nạp sau ghi đè: chân trang có nút "Ghi lại số này" kèm bảng Trước, Sau; ghi lại rồi thì loại bỏ được tệp nạp nhầm (KT-0129-176, QĐ1006, QĐ1031). Bài bấm nút thật của trang,
gửi đúng yêu cầu đó tới máy chủ thật. Số bịa, tên giả, AI giả, 0 mạng."""
import json
import re
import unittest

from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129m4_bangy import NGAY, NenBang
from maychu.hethong import congnap

NUT = "data-cna-ghilai"


class KiemGhiLai(NenBang):
    def nap_roi_ghi(self, ten, *gmv):
        lo = self.nap_bang([(n, "Shop A", g, 5) for n, g in zip((*NGAY, "2026-12-17"), gmv)], ten=ten)
        while i := next(iter(self.hoi(self.xem(lo))), None):
            self.tra(lo, i, self.xem(lo)["cau"][0]["chon"][0]["ma"])
        self.ghi(lo)
        return lo

    def co_nut(self, lo):
        m, ra = self.xem(lo), set()
        for mb in False, True:
            h = man.ve(m, gon=mb, mb=mb)
            t = " ".join(man.chu(h)).replace("\u00a0", " ")
            ra.add((NUT in h, "So với số đã ghi" in t))
            nut = re.findall(r"data-cna-(loaibo|ghilai|baocao)", h.split('class="the cna-c')[1])
            self.assertEqual(nut, (["ghilai", "loaibo", "baocao"] if mb else ["loaibo", "ghilai", "baocao"]) if NUT in h else ["loaibo", "baocao"])
        self.assertEqual(len(ra), 1)
        nut, bang = ra.pop()
        self.assertEqual(nut, bang)
        return nut

    def bam_ghi_lai(self, lo):
        """Bấm nút của trang → yêu cầu trang gửi đi, chuyển nguyên tới máy chủ thật."""
        gui = man.ve(self.xem(lo), viec=man.BAM, nut=["cnaGhilai"], tra=[[200, {"bao_cao": {}, "da_ghi": {"so_dong": 3}}]])
        (cach, duong, than), = [x for x in gui if x[0] == "POST"]
        self.assertTrue(duong.endswith("/ghi"), duong)
        r = self.goi_api(lo, "ghi", than)
        self.assertEqual(r.status_code, 200, r.text[:300])

    def test_nap_nham_roi_lay_lai(self):
        """A ghi, B nạp nhầm đè cùng ngày và thừa 01 ngày: mở A bấm "Ghi lại số này", loại bỏ B, sổ y như chưa nạp B."""
        a = self.nap_roi_ghi("a.csv", 1000, 1100, 1200)
        truoc = self.so_kho()
        self.assertFalse(self.co_nut(a))
        b = self.nap_roi_ghi("b.csv", 2000, 2100, 2200, 2300)
        self.assertEqual((self.co_nut(a), self.co_nut(b)), (True, False))
        self.bam_ghi_lai(a)
        self.assertFalse(self.co_nut(a))
        r = self.goi_api(b, "loaibo", {"sua_tay": 0})
        self.assertEqual(r.status_code, 200, r.text[:300])
        self.assertEqual(self.so_kho(), truoc)

    def mo_cau(self, lo, nut="cnaGhilai", **k):
        """Bấm nút khi còn câu chờ → (yêu cầu gửi đi, trang sau khi bấm)."""
        viec = man.BAM.replace("console.log(JSON.stringify(NHAT))", "console.log(JSON.stringify([NHAT, cnaThan(CNA.r, CNA.d, {...cnaV(), mb: false, gon: false}, 0)]))")
        return man.ve(self.xem(lo), viec=viec, nut=[nut], tra=[], **k)

    def test_con_cau_moi_hien(self):
        """B đè A và có thêm 01 ngày ở giữa khoảng ngày của A: mở A chỉ thấy nút; bấm nút thì hiện câu hỏi; trả lời xong thì ghi đủ số của A, loại bỏ được B."""
        for chon in ("giu", "bo"):
            for duong in ("nút", "hộp"):
                with self.subTest(chon=chon, duong=duong):
                    self.doCleanups(); self.setUp()
                    a = self.nap_bang([(n, "Shop A", g, 5) for n, g in zip((NGAY[0], NGAY[2]), (1000, 1200))], ten="a.csv")
                    self.ghi(a)
                    truoc = self.so_kho()
                    self.assertNotIn(NUT, man.ve(self.xem(a)))
                    b = self.nap_roi_ghi("b.csv", 2000, 2100, 2200)
                    m = self.xem(a)
                    self.assertEqual((self.hoi(m), m["nhap"]), (["CH13::dong_mat"], None))
                    for mb in False, True:
                        h = man.ve(m, gon=mb, mb=mb)
                        self.assertEqual((NUT in h, "data-cna-q=" in h, "So với số đã ghi" in " ".join(man.chu(h))), (True, False, False), "chỉ mở tệp để xem thì không hỏi")
                    gui, h = self.mo_cau(a) if duong == "nút" else self.mo_cau_hop(a)
                    self.assertEqual([x for x in gui if x[0] == "POST"], [])
                    self.assertIn('data-cna-q="CH13::dong_mat"', h)
                    self.assertNotIn(NUT, h)
                    m = self.tra(a, "CH13::dong_mat", chon)
                    self.assertEqual((self.hoi(m), m["sosanh"]["doi"]), ([], 2))
                    gui = man.ve(m, viec=man.BAM, nut=["cnaGhi"], tra=[[200, {"bao_cao": {}, "da_ghi": {"so_dong": 2}}]])
                    (_, _, than), = [x for x in gui if x[0] == "POST"]
                    self.assertEqual(self.goi_api(a, "ghi", than).status_code, 200)
                    self.assertFalse(self.co_nut(a))
                    self.assertEqual(self.goi_api(b, "loaibo", {"sua_tay": 0}).status_code, 200)
                    self.assertEqual(self.so_kho(), truoc)

    def mo_cau_hop(self, lo):
        """Hộp "Không loại bỏ được" cũng có nút đó."""
        m = self.xem(lo)
        m["da_ghi"]["loaibo_duoc"] = False
        viec = man.BAM.replace("console.log(JSON.stringify(NHAT))", "console.log(JSON.stringify([NHAT, cnaThan(CNA.r, CNA.d, {...cnaV(), mb: false, gon: false}, 0)]))")
        return man.ve(m, viec=viec, nut=["cnaLoaibo"], tra=[], dongy=True)

    def test_so_moi_nhat_con_cau_thi_khong_co_nut(self):
        """Tệp đang là số mới nhất mà có câu mới hiện (shop vừa chuyển sang đã ngừng): không có nút."""
        a = self.nap_roi_ghi("a.csv", 1000, 1100, 1200)
        (cu,), = self.dc("SELECT hieuluc_tu FROM shop WHERE ma = 'S1'")
        khai = lambda tt, tu: congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE shop SET trangthai = ?, hieuluc_tu = ? WHERE ma = 'S1'", (tt, tu)))
        for lan in range(2):
            khai("ngung", "2026-12-10")
            m = self.xem(a)
            self.assertEqual([i.split(":")[0] for i in self.hoi(m)], ["CH8"])
            self.assertEqual(NUT in man.ve(m), bool(lan))
            khai("dung", cu)
            if not lan:
                self.nap_roi_ghi("b.csv", 2000, 2100, 2200)

    def test_ba_tep_de_nhau(self):
        """03 tệp ghi đè nhau: tệp nào không phải số mới nhất thì có nút; bấm tệp nào thì sổ là số của tệp đó."""
        gia = {"a": (1000, 1100, 1200), "b": (2000, 2100, 2200), "c": (3000, 3100, 3200)}
        lo = {k: self.nap_roi_ghi(k + ".csv", *g) for k, g in gia.items()}
        self.assertEqual({k: self.co_nut(x) for k, x in lo.items()}, {"a": True, "b": True, "c": False})
        for k in "b", "a", "c":
            self.bam_ghi_lai(lo[k])
            self.assertEqual([self.so_kho()["S1", n, "gmv"][1] // 100 for n in NGAY], [*gia[k]])
            self.assertEqual({y for y, x in lo.items() if not self.co_nut(x)}, {k})

    def test_cung_so_thi_khong_co_nut(self):
        """Tệp sau ghi đúng các số cũ: không có số nào đổi thì không có nút."""
        a = self.nap_roi_ghi("a.csv", 1000, 1100, 1200)
        self.nap_roi_ghi("b.csv", 1000, 1100, 1200, 1300)
        self.assertFalse(self.co_nut(a))


if __name__ == "__main__":
    unittest.main()
