"""Ngày người nạp gõ để chờ vẫn là ngày có trong tệp: không hỏi "số cũ không còn trong tệp", số cũ ngày đó giữ nguyên; ngày thật sự không có thì vẫn hỏi (KT-0129-198; QĐ956).
Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129 import test_t129m4_ogo as ogo
from kiemthu.ban0129.test_t129m4_bangy import NenBang
from kiemthu.ban0129.test_t129tdc_thu import x


def k(a, b=None):
    return {"tu": f"2026-12-{a}", "den": f"2026-12-{b or a}"}


def bang(ngay, shop="Shop A", them=0):
    return [ogo.TD5[:4], *([f"2026-12-{n}", shop, n * 100 + them, n] for n in ngay)]


class KiemChoSoCu(ogo.NenOgo):
    so_kho = NenBang.so_kho

    def so(self):
        return {(int(n[-2:]), f): v[1] // 100 for (_, n, f), v in self.so_kho().items()}

    def hoi_(self, m):
        return [(q["id"], [d["ngay"][-2:] for d in q["dulieu"].get("dong") or ()]) for q in m["cau"] if not q["traloi"]]

    def kho(self, ngay=(15, 16)):
        lo = self.nap_trang(("Bán", bang(ngay)))
        self.ghi(lo)
        return self.so()

    def go_ap(self, lo, ma, goc, *y):
        self.go(lo, goc, ogo.tt(*y), ma=ma)
        return self.ap(lo, self.xem(lo)["tudo"])

    def hai_bang(self):
        return self.nap_trang(("T1", bang((14, 15, 16), them=1)), ("T2", bang((15, 16, 17), them=2)))

    CHO = x("de_cho", k(16)), x("hang", k(15) | {"trang": "T2"}, lay=False)

    def test_hai_bang_lech(self):
        """02 bảng cùng ngày khác số, gõ "ngày 16 để chờ, còn lại lấy trang T1": không hỏi thêm, số cũ ngày 16 còn nguyên sau khi ghi."""
        cu = self.kho()
        lo = self.hai_bang()
        m = self.go_ap(lo, "CH16", "ngày 16 để chờ, còn lại lấy trang T1", *self.CHO)
        self.assertEqual(self.hoi_(m), [])
        self.ghi(lo)
        so = self.so()
        self.assertEqual({f: so[16, f] for f in ("gmv", "so_don")}, {f: cu[16, f] for f in ("gmv", "so_don")})
        self.assertEqual((so[15, "gmv"], so[17, "gmv"]), (1501, 1702))

    def test_ngay_khong_co_van_hoi(self):
        """Kho có thêm ngày 18 nằm giữa các ngày của tệp mà tệp không có: vẫn hỏi đúng ngày đó, không nêu ngày để chờ."""
        self.kho((15, 16, 18))
        lo = self.nap_trang(("T1", bang((14, 15, 16), them=1)), ("T2", bang((15, 16, 19), them=2)))
        m = self.go_ap(lo, "CH16", "ngày 16 để chờ, còn lại lấy trang T1", *self.CHO)
        self.assertEqual([(i, sorted(set(n))) for i, n in self.hoi_(m)], [("CH13::dong_mat", ["18"])])

    def test_ten_shop_tra_loi_bang_nut(self):
        """Tên shop lạ đã trả lời là Shop A, rồi gõ để chờ 01 ngày ở câu khác: vẫn biết ngày đó của Shop A."""
        self.kho()
        lo = self.nap_trang(("T1", bang((14, 15, 16), "Tiệm X", 1)), ("T2", bang((15, 16, 17), "Tiệm X", 2)))
        q = next(q for q in self.xem(lo)["cau"] if q["ma"] == "CH8")
        self.assertTrue(self.tra(lo, q["id"], "S1"))
        self.assertEqual(self.hoi_(self.go_ap(lo, "CH16", "ngày 16 để chờ, còn lại lấy trang T1", *self.CHO)), [])

    def test_ten_shop_go(self):
        """Gõ shop cho cả tệp trước, gõ để chờ 01 ngày sau."""
        self.kho()
        lo = self.nap_trang(("T1", bang((14, 15, 16), "Tiệm X", 1)), ("T2", bang((15, 16, 17), "Tiệm X", 2)))
        self.go_ap(lo, "CH8", "đều là Shop A", x("shop", k(14, 17), shop="Shop A"))
        self.assertEqual(self.hoi_(self.go_ap(lo, "CH16", "ngày 16 để chờ, còn lại lấy trang T1", *self.CHO)), [])
