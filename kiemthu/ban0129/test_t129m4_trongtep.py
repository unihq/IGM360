"""Số sửa tay ở màn và ở sổ: mỗi ô 01 dòng, "Trong tệp" theo đơn vị, loại tiền đang dùng, giống Kho sạch (0.12.9 M4; KT-0129-147, KT-0129-149, QĐ1003, QĐ1005)."""
import json
import unittest

from kiemthu.ban0129.test_t129m4_bangy import NenBang, bang, dm, khoang
from kiemthu.ban0129.test_t129tdc_thu import hang, x
from maychu.dulieu import ketnoi
from maychu.hethong import xemso

NGAY = ("2026-12-14", "2026-12-15", "2026-12-16")


class KiemTrongTep(NenBang):
    def o(self, m):
        """[(hàng, chỉ số, số trong tệp, số mới)] của mọi câu gõ đang dùng."""
        return sorted((y["hang"], y["truong"], y["cu"] and (y["cu"]["tien"], y["cu"]["so"]), (y["moi"]["tien"], y["moi"]["so"])) for g in m["da_go"].values() for y in g.get("so") or ())

    def so_tay(self):
        """[số nguồn ở dòng sửa tay, "Trong tệp" ở dòng câu gõ] trong sổ."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return [json.loads(cn.execute("SELECT giatri_cu FROM dieuchinh WHERE bang = 'chiso_shop' AND con_hieuluc = 1").fetchone()[0])["nguon"],
                    json.loads(cn.execute("SELECT giatri_moi FROM dieuchinh WHERE truong = 'traloi_tudo' AND con_hieuluc = 1").fetchone()[0])["so"][0]["cu"]]
        finally:
            cn.close()

    def test_go_lai_mot_o(self):
        """01 câu gõ 02 số, sau đó 01 số được gõ lại: ô đó chỉ còn dòng mới, ô kia giữ nguyên."""
        lo = self.nap_bang(bang("Shop A", NGAY, (100, 100, 100)))
        so = lambda n, v: x("so", khoang(n), truong="gmv", cum=v)
        self.ap(lo, self.go_y(lo, f"GMV ngày {dm(NGAY[0])} là 90, ngày {dm(NGAY[1])} là 80", [so(NGAY[0], "90"), so(NGAY[1], "80")], phan="p1"))
        m = self.ap(lo, self.go_y(lo, f"GMV ngày {dm(NGAY[0])} là 70", [so(NGAY[0], "70")], phan="p1"))
        self.assertEqual(self.o(m), [(2, "gmv", ("MYR", 10000), ("MYR", 7000)), (3, "gmv", ("MYR", 10000), ("MYR", 8000))])

    def test_tep_sau_nho_tien_don_vi_khi_kho_co_so_go(self):
        """Kho sạch đang có số gõ thay cho 01 ô lỗi: tệp sau vẫn mở được, vẫn tự dùng loại tiền, đơn vị đã nhớ (KT-0129-151, QĐ931)."""
        for gmv, nut in (("GMV", {"CH3": "MYR"}), ("GMV (nghìn)", {"CH3": "MYR", "CH14": 1000})):
            with self.subTest(gmv=gmv):
                self.doCleanups(); self.setUp()
                dau = bang("Shop A", NGAY, (100, 101, 102), e=0)
                dau[1][3] = "#REF!"
                lo = self.nap_bang(dau, gmv=gmv, e="Hoàn")
                m = self.xem(lo)
                while cho := [q for q in m["cau"] if not q["traloi"]]:
                    m = self.tra(lo, cho[0]["id"], nut[cho[0]["ma"]]) if cho[0]["ma"] in nut else self.ap(lo, self.go_y(lo, "số đơn hàng 3 là 9", [x("so", hang(3), truong="so_don", cum="9")], ma="CH12"))
                self.ghi(lo)
                sau = ("2026-12-18", "2026-12-19", "2026-12-20")
                b = self.nap_bang(bang("Shop A", sau, (105, 106, 107), e=0), gmv=gmv, e="Hoàn", ten="b.csv", nho=True)
                self.assertEqual([q["id"] for q in self.xem(b)["cau"] if not q["traloi"]], [])
                self.ghi(b)
                self.assertEqual({n: v for (_, n, f), v in self.so_kho().items() if f == "gmv" and n in sau}, {n: ("MYR", (105 + i) * 100 * nut.get("CH14", 1)) for i, n in enumerate(sau)})

    def test_tien_cua_tep_khac_tien_nguoi_go(self):
        """Người nạp gõ rõ loại tiền khác cột: số trong tệp vẫn ghi loại tiền của cột, số mới giữ loại tiền đã gõ (QĐ1005)."""
        o = {"trang": "T", "hang": 2, "cot": "C", "truong": "gmv", "cu": {"tien": None, "so": 10000}, "moi": {"tien": "USD", "so": 9000}}
        for ma, lai, cu in (("MYR", (), ("MYR", 10000)), (None, [["T", 2, "C", 1000, "MYR"]], ("MYR", 10_000_000)), (None, (), ("USD", 10000))):
            y, = xemso.so_trong_tep({"o_tep": [["T", 2, "C", "100", ma]]}, [o], lai)
            self.assertEqual((y["cu"]["tien"], y["cu"]["so"], y["moi"]["tien"], y["moi"]["so"]), (*cu, "USD", 9000))

    def test_chon_lai_don_vi(self):
        """Số lệch cỡ, người nạp chọn lại đơn vị: "Trong tệp" của ô gõ tay cũng theo đơn vị vừa chọn, ở màn và ở sổ; gõ trước hay sau khi chọn lại đều vậy."""
        for truoc in (True, False):
            with self.subTest(go_truoc=truoc):
                self.doCleanups(); self.setUp()
                self.ghi(self.nap_bang(bang("Shop A", [f"2026-12-0{i}" for i in range(1, 6)], [100000 + i for i in range(5)], e=0)))
                lo = self.nap_bang(bang("Shop A", NGAY, (100, 101, 102), e=0), ten="b.csv")
                go = lambda: self.ap(lo, self.go_y(lo, "GMV hàng 2 là 90 MYR", [x("so", hang(2), truong="gmv", cum="90")], phan="p1"))
                m = go() if truoc else self.xem(lo)
                m = self.tra(lo, next(q["id"] for q in m["cau"] if q["ma"] == "CH11"), "chon_lai")
                while cho := [q for q in m["cau"] if not q["traloi"]]:
                    m = self.tra(lo, cho[0]["id"], {"CH3": "MYR", "CH14": 1000}[cho[0]["ma"]])
                m = m if truoc else go()
                self.assertEqual(self.o(m), [(2, "gmv", ("MYR", 10_000_000), ("MYR", 9000))])
                self.ghi(lo)
                self.assertEqual({n: v for (_, n, f), v in self.so_kho().items() if f == "gmv" and n in NGAY}, {NGAY[0]: ("MYR", 9000), NGAY[1]: ("MYR", 10_100_000), NGAY[2]: ("MYR", 10_200_000)})
                self.assertEqual(self.so_tay(), [10_000_000, {"tien": "MYR", "so": 10_000_000}])


if __name__ == "__main__":
    unittest.main()
