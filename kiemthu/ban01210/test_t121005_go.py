"""T1210-05 (QĐ1030, QĐ1093): số từng hàng khi người nạp gõ thay 01 ô, chọn lại đơn vị, gộp cột quảng cáo. Tổng luôn khớp số trên màn hoặc nêu số trong tệp.
Tệp giả, số giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_bangy import NenBang, bang
from kiemthu.ban0129.test_t129r4_donggoc import _Goi
from kiemthu.ban0129.test_t129tdc_thu import hang, x

NGAY = ("2026-12-14", "2026-12-15", "2026-12-15")


class KiemGo(_Goi, NenBang):
    def nap_cong(self, so, tra, go_so=None, **k):
        lo = self.nap_bang(bang("Shop A", NGAY, so, e=0), **k)
        m = self.ap(lo, self.go_y(lo, f"GMV hàng 4 là {go_so} MYR", [x("so", hang(4), truong="gmv", cum=go_so)], phan="p1")) if go_so else self.xem(lo)
        for _ in range(8):
            if not (cho := [q for q in m["cau"] if not q["traloi"]]):
                break
            m = self.tra(lo, cho[0]["id"], tra[cho[0]["ma"]])
        self.ghi(lo)
        d = next(d for d in self.dong("gmv", ky="2026-12")["ds"] if d["ngay"] == NGAY[1])
        return d, self.c.get(f"/api/dieuhanh/dong/{d['dong']}", params={"so": "gmv", "tien": d["tien"]}).json()

    def test_go_thay_mot_o(self):
        """Hàng 4 trong tệp ghi 50, người nạp gõ 70: từng hàng hiện số trong tệp, tổng hiện số đang dùng và số trong tệp."""
        d, y = self.nap_cong((100, 30, 50), {"CH16": "cong", "CH3": "MYR"}, "70")
        self.assertEqual((d["so"], [(h["hang"], h["so"]) for h in y["hang_goc"]], y["tong"], y["tong_tep"], y["sua_tay"], y["khop"]), (10000, [(3, 3000), (4, 5000)], 10000, 8000, True, False))

    def test_don_vi_nghin(self):
        d, y = self.nap_cong((100, 30, 50), {"CH16": "cong", "CH3": "MYR", "CH14": 1000}, gmv="GMV (nghìn)")
        self.assertEqual((d["so"], [h["so"] for h in y["hang_goc"]], y["khop"]), (8000000, [3000000, 5000000], True))

    def test_chon_lai_don_vi(self):
        """Số lệch cỡ, chọn lại đơn vị sau khi đã cộng: số từng hàng theo đơn vị vừa chọn."""
        self.ghi(self.nap_bang(bang("Shop A", [f"2026-12-0{i}" for i in range(1, 6)], [100000 + i for i in range(5)], e=0)))
        d, y = self.nap_cong((100, 60, 41), {"CH16": "cong", "CH11": "chon_lai", "CH3": "MYR", "CH14": 1000}, ten="b.csv")
        self.assertEqual((d["so"], [h["so"] for h in y["hang_goc"]], y["khop"]), (10100000, [6000000, 4100000], True))
