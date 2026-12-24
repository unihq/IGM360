"""T129-S01, S09 (QĐ1034): dấu số khác lần đã nhớ thì chỉ hỏi ô theo dấu đó; "Dòng gốc" chỉ nêu cột của bảng chứa hàng; 02 cột trùng tên để chờ là 02 phần. Số bịa, tên giả, AI giả, 0 mạng."""
import unittest

from kiemthu.ban0129 import test_t129m4_loaicot as loaicot
from kiemthu.ban0129 import test_t129m4_phamvi as phamvi
from kiemthu.ban0129.test_t129m4_bangy import NenBang
from kiemthu.ban0129.test_t129m4_chodaghi import chu, ve

N1, N2 = ("2026-12-07", "2026-12-08", "2026-12-09"), ("2026-12-14", "2026-12-15", "2026-12-16")


class KiemSuaNgay(NenBang):
    def hai_lan(self, truoc, chon, sau, nap=None):
        """Tệp 1 ghi `truoc` theo cách đọc `chon`; tệp 2 cùng bố cục ghi `sau` → lô của tệp 2."""
        nap = nap or (lambda ngay, so, ten, nho: self.nap_bang([(n, "Shop A", g, 5 + i) for i, (n, g) in enumerate(zip(ngay, so))], ten=ten, nho=nho))
        a = nap(N1, truoc, "a.csv", False)
        while h := self.hoi(self.xem(a)):
            self.assertTrue(h[0].startswith("CH4"), h)
            self.tra(a, h[0], chon)
        self.ghi(a)
        return nap(N2, sau, "b.csv", True)

    def tuan_sau(self, f):
        return {n: v[1] / 100 for (_, n, x), v in self.so_kho().items() if x == f and n in N2}

    def test_s01_chi_hoi_o_khac_dau(self):
        """KT-0129-187 (QĐ956): đã nhớ "1.250" là 1250, tệp sau có "1,250.50": câu chỉ nêu ô đó; để chờ thì số đơn và ô "300" vẫn ghi, trả lời sau thì ghi thêm đúng ô còn lại."""
        for lan, sau, cho in ((1, ("1,250.50", "300", "310"), 1), (2, ("300", "1,250.50", "1,300"), 2)):
            for chon in "de_cho", "phay":
                with self.subTest(lan=lan, chon=chon):
                    self.doCleanups()
                    self.setUp()
                    b = self.hai_lan(("1.250", "1.300", "1.400"), "cham", sau)
                    m = self.xem(b)
                    i, = self.hoi(m)
                    self.assertTrue(i.startswith("CH4"), i)
                    q, = [q for q in m["cau"] if q["id"] == i]
                    self.assertEqual(q["so_dong"], cho)
                    self.assertEqual(self.hoi(self.tra(b, i, chon)), [])
                    self.ghi(b)
                    het = dict(zip(N2, (1250.5, 300, 310) if lan == 1 else (300, 1250.5, 1300)))
                    khac = {n for n, g in zip(N2, sau) if "," in g}
                    self.assertEqual(self.tuan_sau("so_don"), dict(zip(N2, (5, 6, 7))))
                    self.assertEqual(self.tuan_sau("gmv"), {n: g for n, g in het.items() if chon == "phay" or n not in khac})
                    if chon == "de_cho":
                        self.tra(b, i, "phay")
                        self.ghi(b, ghi_lai=True)
                        self.assertEqual(self.tuan_sau("gmv"), het)

    def test_s01_nut_ghi_nhan_phan_da_ro(self):
        """Đúng bước tái hiện của KT-0129-187: 02 dòng, câu có nút "Ghi nhận phần đã rõ"; bấm nút thì 02 số đơn và ô 300 vào sổ, chỉ ô "1,250.50" chờ."""
        nap = lambda ngay, so, ten, nho: self.nap_bang([(n, "Shop A", g, d) for n, g, d in zip(ngay, so, (3, 2))], ten=ten, nho=nho)
        b = self.hai_lan(("1.250", "300"), "cham", ("1,250.50", "300"), nap)
        m = self.xem(b)
        i, = self.hoi(m)
        q, = [q for q in m["cau"] if q["id"] == i]
        self.assertEqual((q["ma"], q["so_dong"], q["con_ro"], "de_cho" in [c["ma"] for c in q["chon"]]), ("CH4", 1, True, True))
        m = self.tra(b, i, "de_cho")
        self.assertEqual((self.hoi(m), [(y["cau"], y["so_dong"]) for y in m["cho"]]), ([], [(i, 1)]))
        self.ghi(b)
        self.assertEqual((self.tuan_sau("so_don"), self.tuan_sau("gmv")), ({N2[0]: 3, N2[1]: 2}, {N2[1]: 300}))

    def test_s09b_hai_cot_trung_ten_de_cho(self):
        """02 cột cùng tên cùng để chờ: 02 phần, mỗi phần đúng số hàng của cột đó, nêu chữ cột; ghi xong, danh sách lần nạp vẫn vậy."""
        nap = lambda td: loaicot.KiemLoaiCot.nap_la(self, [["2026-12-14", "Shop A", 1000, 5, ""], ["2026-12-15", "Shop A", 1100, 6, 7], ["2026-12-16", "Shop A", 1200, "", 8]],
                                                    td=("GMV (RM)", *td), truong=("gmv", "?", "?"))
        for td, mong in ((("Phí (RM)", "Phí (RM)"), ["02 hàng ở cột D “Phí (RM)”", "02 hàng ở cột E “Phí (RM)”"]), (("Phí (RM)", "Phụ thu (RM)"), ["02 hàng ở cột “Phí (RM)”", "02 hàng ở cột “Phụ thu (RM)”"])):
            with self.subTest(td=td):
                self.doCleanups()
                self.setUp()
                lo = nap(td)
                while h := self.hoi(m := self.xem(lo)):
                    self.tra(lo, h[0], "de_cho")
                self.ghi(lo)
                for ds in m["cho"], self.xem(lo)["cho"], self.c.get("/api/congnap/lo").json()["ds"][0]["cho"]:
                    self.assertEqual([y["so_dong"] for y in ds], [2, 2])
                    self.assertEqual(ve({}, viec="console.log(JSON.stringify(VAO.v.cho.map(cnaChoChu)))", cho=ds), mong)


class KiemDongGocCanh(phamvi.NenPhamVi):
    def test_s09a_chi_cot_cua_bang_chua_hang(self):
        """02 bảng cạnh nhau cùng số hàng: "Dòng gốc" của shop nào chỉ nêu cột, ô của bảng có shop đó."""
        K = phamvi.KiemCanhNhau
        for kieu, dau in K.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.doCleanups()
                self.setUp()
                self.thuong, self.chiso = K.thuong.__get__(self), K.chiso.__get__(self)
                lo, m = K.canh(self, kieu, dau=dau)
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                ds = self.c.get("/api/dieuhanh/dong", params={"so": "gmv", "ky": "2026-12"}).json()["ds"]
                self.assertEqual(len(ds), 6)
                for d in ds:
                    o = self.c.get("/api/dieuhanh/dong/" + d["dong"]).json()["o"]
                    kia = "Shop B" if d["ten"] == "Shop A" else "Shop A"
                    chu_ = [y["giatri"] for y in o]
                    self.assertEqual((d["ten"] in chu_, kia in chu_, len(o)), (True, False, 4 if kieu["Shop A" != d["ten"]] == "chiso" else 5), o)


if __name__ == "__main__":
    unittest.main()
