"""Điều đã trả lời ở tệp trước còn dùng được ở tệp sau (KT-0129-173, 178; QĐ35, QĐ935, QĐ1026): loại tiền của trang có ô để chờ, tệp thêm bảng ở dưới.
Đi tới số trong sổ. Số bịa, tên giả, AI giả, 0 mạng."""
import tempfile
from contextlib import nullcontext
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml
from kiemthu.ban0129.test_t129m4_bangy import KIEU, NenBang
from maychu.dulieu import ketnoi
from maychu.hethong import bocuc

TRUONG = ("ngay", "shop", "gmv", "so_don")
TD = ("Ngày", "Shop", "GMV", "Số đơn")
cac_ngay = lambda a, b: [f"2026-12-{i:02d}" for i in range(a, b)]


def o_bang(td, hang, r=1):
    return {f"{'ABCD'[c]}{r + i}": v for i, h in enumerate([td, *hang]) for c, v in enumerate(h) if v is not None}


def phan(trang, n, r=1, ten="bảng"):
    return {"ten": ten, "sheet": trang, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [r], "hang_dau": r + 1, "hang_cuoi": r + n,
            "cot": [{"cot": "ABCD"[i], "truong": f, "kieu": KIEU[f]} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, f in enumerate(TRUONG)]}


class NenNhoTiep(NenBang):
    def mo_moi(self):
        self.doCleanups()
        self.setUp()

    def tra_het(self, lo, tl):
        """Trả lời lần lượt các câu đang hỏi theo `tl` = {đầu mã câu: câu trả lời}."""
        for _ in range(12):
            if not (h := self.hoi(m := self.xem(lo))):
                return m
            self.tra(lo, h[0], next(v for k, v in tl.items() if h[0].startswith(k)))
        self.fail("hỏi mãi")

    def gmv(self, shop="S1"):
        return {int(n[8:]): v[1] / 100 for (s, n, f), v in self.so_kho().items() if (s, f) == (shop, "gmv")}

    def tep_x(self, trang, khoi, ten, nho=True):
        with tempfile.TemporaryDirectory() as d:
            than = xlsx(Path(d) / "t.xlsx", [(t, hang_xml(o)) for t, o in trang]).read_bytes()
        lo = self.lo_moi(than, ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi})
        return lo


class KiemNhoTienTrang(NenNhoTiep):
    """173: tệp 02 trang không ghi loại tiền."""
    def hai_trang(self, h1, h2, ten):
        return self.tep_x([("T1", o_bang(TD, h1)), ("T2", o_bang(TD, h2))], [phan("T1", len(h1), ten="một"), phan("T2", len(h2), ten="hai")], ten)

    def hang(self, a, shop, *gia):
        return [(n, shop, g, 5) for n, g in zip(cac_ngay(a, a + len(gia)), gia)]

    def test_bo_cuc_cua_shop_khac(self):
        """Tệp 3 khớp bố cục của Shop B (tệp 2 có ô chữ nên khác kiểu ô): loại tiền đã trả lời cho Shop A vẫn dùng."""
        lo = self.hai_trang(self.hang(1, "Shop B", 95000, 96000), self.hang(3, "Shop B", 97000, 98000), "1.xlsx")
        self.tra_het(lo, {"CH3": "MYR"})
        self.ghi(lo)
        lo = self.hai_trang(self.hang(1, "Shop A", "95k", "abc"), [*self.hang(3, "Shop A", 97000), (cac_ngay(4, 5)[0], "Shop A", 98000, None)], "2.xlsx")
        self.assertEqual([i for i in self.hoi(self.xem(lo)) if i.startswith("CH3")], ["CH3:T1:1", "CH3:T2:2"], "Shop A lần đầu: hỏi")
        self.tra_het(lo, {"CH3": "MYR", "CH14": "theo_o", "CH12": "de_cho"})
        self.ghi(lo)
        lo = self.hai_trang(self.hang(5, "Shop A", 95000, 96000), self.hang(7, "Shop A", 97000, 98000), "3.xlsx")
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        self.assertEqual(self.gmv(), {1: 95000, 3: 97000, 4: 98000, 5: 95000, 6: 96000, 7: 97000, 8: 98000})

    def test_o_tien_duy_nhat_de_cho(self):
        """Trang 2 chỉ có 01 ô tiền và đang để chờ: loại tiền trả lời cho trang đó vẫn nhớ; chính câu loại tiền để chờ thì tệp sau hỏi lại."""
        for tra, con in (("MYR", []), ("de_cho", ["CH3:T2:2"])):
            with self.subTest(tra):
                self.mo_moi()
                lo = self.hai_trang(self.hang(1, "Shop A", 1000, 1001), self.hang(3, "Shop A", "abc"), "1.xlsx")
                self.tra_het(lo, {"CH3:T1": "MYR", "CH3:T2": tra, "CH12": "de_cho"})
                self.ghi(lo)
                lo = self.hai_trang(self.hang(5, "Shop A", 1100, 1101), self.hang(7, "Shop A", 1102), "2.xlsx")
                self.assertEqual(self.hoi(self.xem(lo)), con)
                self.tra_het(lo, {"CH3": "MYR"})
                self.ghi(lo)
                self.assertEqual(self.gmv(), {1: 1000, 2: 1001, 5: 1100, 6: 1101, 7: 1102})


class KiemThemBang(NenNhoTiep):
    """178: tệp sau thêm bảng thứ hai ở dưới bảng đã biết."""
    def thu(self, td, dau, tl, td2, gia2, con):
        self.mo_moi()
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        with cn:
            cn.execute("UPDATE shop SET tien_ma = 'USD' WHERE ma = 'S2'")
        cn.close()
        lo = self.tep_x([("T", o_bang(td, dau))], [phan("T", len(dau))], "1.xlsx", nho=False)
        self.tra_het(lo, tl)
        self.ghi(lo)
        moi = [(n, "Shop A", g, 5) for n, g in zip(cac_ngay(16, 19), (1100, 1110, 1120))]
        lo = self.tep_x([("T", o_bang(td, moi) | o_bang(td2, [(n, "Shop B", g, 5) for n, g in zip(cac_ngay(16, 18), gia2)], 7))], [phan("T", 3, ten="ngày"), phan("T", 2, r=7, ten="thêm")], "2.xlsx")
        self.assertEqual(self.hoi(self.xem(lo)), con)
        self.tra_het(lo, {"CH3": "USD", "CH12": "de_cho"})
        self.ghi(lo)
        self.assertEqual(({n: v for n, v in self.gmv().items() if n > 15}, self.gmv("S2")), ({16: 1100, 17: 1110, 18: 1120}, {16: 2000, 17: 2100}))

    def test_bang_cu_khong_hoi_lai(self):
        dau = [(n, "Shop A", 1000 + 10 * i, 5) for i, n in enumerate(cac_ngay(1, 15))]
        for ten, td, tl, td2, con in (("tệp ghi loại tiền", ("Ngày", "Shop", "GMV (RM)", "Số đơn"), {}, ("Ngày", "Shop", "GMV (USD)", "Số đơn"), []),
                                      ("trả lời loại tiền", TD, {"CH3": "MYR"}, ("Ngày", "Cửa hàng", "Doanh thu (USD)", "Đơn"), []),
                                      ("bảng mới không ghi loại tiền", TD, {"CH3": "MYR"}, ("Ngày", "Cửa hàng", "Doanh thu", "Đơn"), ["CH3:T:2"])):
            with self.subTest(ten):
                self.thu(td, dau, tl, td2, (2000, 2100), con)
