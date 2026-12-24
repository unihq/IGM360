"""KT-0129-193 (QĐ956, QĐ915): câu trả lời làm nhiều lần, mỗi lần một số hàng: "Đổi" chỉ mở các hàng của lần cuối, bấm "Đổi" lần nữa thì mở lần trước đó; số vừa gõ không tự mất."""
import unittest

from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129m4_bangy import NenBang
from kiemthu.ban0129.test_t129m4_ngangngay import DON, GMV
from kiemthu.ban0129.test_t129m4_ngangngay import KiemNgangNgay as _Ngang
from kiemthu.ban0129.test_t129tdc_thu import hang, x
from maychu.hethong import doctep

I = lambda *n: [f"2026-12-{y}" for y in n]


class KiemDoiLanCuoi(NenBang):
    def mo(self, *go):
        """Gõ thay GMV cho các hàng, rồi nói cột đó là giá trị hủy → (lô, câu hỏi lại số đã gõ)."""
        a = self.nap_bang([(n, "Shop A", 100, 5) for n in I(14, 15, 16, 17)], gmv="Tiền bán (RM)")
        self.ap(a, self.go_y(a, "GMV " + ", ".join(f"hàng {h} là {s}" for h, s in go), [x("so", hang(h), truong="gmv", cum=str(s)) for h, s in go], phan="p1"))
        m = self.ap(a, self.go_y(a, "cột C là giá trị hủy", [x("nghia_cot", {}, cot="C", truong="giatri_huy")], phan="p1"))
        i, = [j for j in self.hoi(m) if "cot_khac" in j]
        return a, i

    def go_huy(self, a, i, h, so):
        return self.ap(a, self.go_y(a, f"hàng {h} giá trị hủy là {so}", [x("so", hang(h), truong="giatri_huy", cum=str(so))], cau=i))

    def con(self, m, i):
        q, = [q for q in m["cau"] if q["id"] == i]
        return q["con_lai"]

    def so_(self, a, **k):
        self.ghi(a, **k)
        return {(int(n[-2:]), f): v[1] for (_, n, f), v in self.so_kho().items() if f in ("gmv", "giatri_huy") and v[1] is not None}

    def test_de_cho_roi_doi(self):
        HUY = {(16, "giatri_huy"): 10000, (17, "giatri_huy"): 10000, (14, "giatri_huy"): 7000}
        for da_ghi in (False, True):
            for nut, them in (("go_giu", {(15, "gmv"): 8000, (15, "giatri_huy"): 10000}), ("go_doi", {(15, "giatri_huy"): 8000})):
                with self.subTest(da_ghi=da_ghi, nut=nut):
                    self.doCleanups(); self.setUp()
                    a, i = self.mo((2, 90), (3, 80))
                    self.go_huy(a, i, 2, 70)
                    m = self.tra(a, i, "de_cho")
                    self.assertEqual(self.con(m, i), 0)
                    if da_ghi:
                        self.assertEqual(self.so_(a)[14, "giatri_huy"], 7000)
                    m = self.tra(a, i, None)
                    self.assertEqual(self.con(m, i), 1)
                    m = self.tra(a, i, nut)
                    self.assertEqual((self.hoi(m), m["duoc_ghi"]), ([], True))
                    self.assertEqual(self.so_(a, **({"ghi_lai": True} if da_ghi else {})), HUY | them)

    def test_doi_hai_lan_mo_ca_so_go_truoc(self):
        a, i = self.mo((2, 90), (3, 80))
        self.go_huy(a, i, 2, 70)
        for nut in ("de_cho", "go_doi"):
            self.tra(a, i, nut)
            self.assertEqual(self.con(self.tra(a, i, None), i), 1, "lần cuối")
        self.assertEqual(self.con(self.tra(a, i, None), i), 2, "lần trước đó")
        m = self.go_huy(a, i, 2, 60)
        self.assertEqual(self.con(m, i), 1)
        self.tra(a, i, "go_doi")
        self.assertEqual(self.so_(a), {(14, "giatri_huy"): 6000, (15, "giatri_huy"): 8000, (16, "giatri_huy"): 10000, (17, "giatri_huy"): 10000})

    def test_ba_hang_moi_hang_mot_lan(self):
        a, i = self.mo((2, 90), (3, 80), (4, 75))
        self.go_huy(a, i, 2, 70)
        self.go_huy(a, i, 3, 60)
        self.tra(a, i, "go_doi")
        self.assertEqual([self.con(self.tra(a, i, None), i) for _ in range(3)], [1, 2, 3])
        for h, s in ((4, 50), (2, 40), (3, 30)):
            m = self.go_huy(a, i, h, s)
        self.assertEqual((self.con(m, i), self.con(self.tra(a, i, None), i)), (0, 1))
        self.tra(a, i, "go_giu")
        self.assertEqual(self.so_(a), {(14, "giatri_huy"): 4000, (15, "gmv"): 8000, (15, "giatri_huy"): 10000, (16, "giatri_huy"): 5000, (17, "giatri_huy"): 10000})

    def test_mot_lan_cho_ca_hai_hang_thi_mo_ca_hai(self):
        a, i = self.mo((2, 90), (3, 80))
        self.ap(a, self.go_y(a, "hàng 2 giá trị hủy là 70, hàng 3 là 60", [x("so", hang(2), truong="giatri_huy", cum="70"), x("so", hang(3), truong="giatri_huy", cum="60")], cau=i))
        self.assertEqual(self.con(self.tra(a, i, None), i), 2)

    def test_cau_ket_luan_dem_dung_so(self):
        a, i = self.mo((2, 90), (3, 80))
        self.go_huy(a, i, 2, 70)
        t = " ".join(man.chu(man.ve(self.tra(a, i, "de_cho")))).replace("\u00a0", " ")
        self.assertIn("Số 80 đã gõ: để chờ", t)

    def test_cau_gop_co_phan_chua_tra_loi(self):
        """Câu gộp nhiều câu cùng dạng, mới gõ cho 01 hàng: "Đổi" mở lại đúng hàng đó, không bỏ qua vì phần kia chưa có câu trả lời."""
        y = {"id": "a1", "stt": 1, "ap": [{"dong": [["T", [[2, 2]], None]], "viec": {"so:giatri_huy": [1]}}]}
        self.assertIsNone(doctep._bo_lan_cuoi({"x": {"chon": "tudo", "td": [y], "dau0": "d"}, "y": {}}))


class KiemDoiCauGop(NenBang):
    ngang, mo_tep = _Ngang.ngang, _Ngang.mo_tep

    def con(self, m):
        return [q["con_lai"] for q in m["cau"] if q["con_lai"]]

    def test_doi_khi_cau_con_mo(self):
        """Bảng ngang 02 ngày hỏi 01 câu; gõ số cho 01 hàng của 01 ngày rồi bấm "Đổi" khi câu còn mở: hàng đó phải được hỏi lại, số gõ không vào sổ."""
        for ngay in (2, 3):
            with self.subTest(ngay=ngay):
                self.doCleanups(); self.setUp()
                a = self.ngang(["GMV (RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, "abc"], "Shop B": [100, "abc"]}, ngay)
                m = self.xem(a)
                dau, i = self.con(m), next(q["id"] for q in m["cau"] if q["con_lai"])
                m = self.ap(a, self.go_y(a, "hàng 3 ngày 13/12 số đơn là 47", [x("so", hang(3) | {"tu": "2026-12-13", "den": "2026-12-13"}, truong="so_don", cum="47")], cau=i))
                self.assertEqual(len(m["da_go"]), 1)
                m = self.tra(a, i, None)
                self.assertEqual((self.con(m), len(m["da_go"])), (dau, 0))
                while h := self.hoi(m):
                    m = self.tra(a, h[0], "de_cho")
                self.ghi(a)
                self.assertEqual({f for _, _, f in self.so_kho()}, {"gmv"})


if __name__ == "__main__":
    unittest.main()
