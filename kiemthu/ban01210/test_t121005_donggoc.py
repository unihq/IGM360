"""T1210-05 (QĐ1030, QĐ1093): số cộng từ bao nhiêu hàng thì "Nội dung gốc" hiện đủ bấy nhiêu hàng, số từng hàng cùng loại với số trên màn, tổng khớp.
Tệp giả, số giả, AI giả, 0 mạng."""
import json
import tempfile
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129r4_donggoc import _Goi, T12
from maychu.hethong import bocuc, congnap, ghiso
from maychu.hethong.mohinh import bannhin

COT = ("ngay", "shop", "gmv", "so_don", "giatri_huy", "qc_gmvmax")


class KiemNhieuHang(_Goi, NenGhi):
    def mo(self, so, ngay="2026-12-15", ma=200, **q):
        d = next(d for d in self.dong(so, ky=T12)["ds"] if d["ngay"] == ngay and all(d[k] == v for k, v in q.items()))
        r = self.c.get(f"/api/dieuhanh/dong/{d['dong']}", params={"so": d["ve"] or so} | ({"tien": d["tien"]} if d["tien"] else {}))
        self.assertEqual(r.status_code, ma, r.text[:300])
        return d, r.json()

    def cong(self, *hang, **k):
        lo = self.nap_doc(*hang, **k)
        for _ in range(4):
            if not (q := self.hoi(self.xem(lo))):
                break
            self.tra(lo, q[0], "cong")
        self.ghi(lo)
        return lo

    def hang(self, x):
        return [(h["trang"], h["hang"], h["so"]) for h in x["hang_goc"]]

    def test_ba_hang(self):
        self.cong((15, "Shop A", 320, 8), (16, "Shop A", 5, 1), (15, "Shop A", 410.5, 9), (15, "Shop A", 520, 1))
        d, x = self.mo("gmv")
        self.assertEqual((d["so"], self.hang(x), x["tong"], x["tong_tep"], x["sua_tay"], x["khop"]), (125050, [(None, 2, 32000), (None, 4, 41050), (None, 5, 52000)], 125050, 125050, False, True))
        self.assertEqual([[o["giatri"] for o in h["o"]] for h in x["hang_goc"]], [["2026-12-15", "Shop A", "320", "8"], ["2026-12-15", "Shop A", "410.5", "9"], ["2026-12-15", "Shop A", "520", "1"]])
        self.assertEqual([o["truong"] for o in x["hang_goc"][2]["o"]], ["ngay", "shop", "gmv", "so_don"])
        d, x = self.mo("so_don")
        self.assertEqual((d["so"], self.hang(x), x["tong"], x["khop"]), (18, [(None, 2, 8), (None, 4, 9), (None, 5, 1)], 18, True))

    def test_doanh_thu_tru_hoan(self):
        """Doanh thu từng hàng đã trừ hoàn, không phải cột GMV; hủy hoàn, quảng cáo chỉ gồm hàng có số đó."""
        self.cong((15, "Shop A", 300, 3, 20, 7), (15, "Shop A", 200, 2, None, None), (15, "Shop A", None, None, 5, 3), cot=COT)
        for so, hang, tong in (("doanhthu", [28000, 20000, -500], 47500), ("gmv", [30000, 20000], 50000), ("huyhoan", [2000, 500], 2500), ("quangcao", [700, 300], 1000)):
            with self.subTest(so):
                d, x = self.mo(so)
                self.assertEqual((d["so"], [h["so"] for h in x["hang_goc"]], x["tong"], x["khop"]), (tong, hang, tong, True))
        self.assertEqual([h["hang"] for h in self.mo("huyhoan")[1]["hang_goc"]], [2, 4])

    def test_mot_hang_gop_so_thi_mo_dung_hang(self):
        """GMV cộng 02 hàng nhưng tiền hủy chỉ ở hàng thứ hai: bấm Hủy, hoàn mở đúng hàng đó, không có danh sách hàng."""
        self.cong((15, "Shop A", 300, 3, None, None), (15, "Shop A", 200, 2, 20, None), cot=COT)
        d, x = self.mo("huyhoan")
        self.assertNotIn("hang_goc", x)
        self.assertEqual((x["hang"], x["vi_tri"], [o["giatri"] for o in x["o"]][2:5]), (3, [[None, 3]], ["200", "2", "20"]))

    def test_mot_hang_giu_nhu_cu(self):
        self.nap_ghi((15, "Shop A", 100, 1))
        d, x = self.mo("gmv")
        cu = self.mot(d["dong"])
        self.assertEqual(x, cu)
        self.assertNotIn("hang_goc", x)
        self.assertEqual(self.c.get(f"/api/dieuhanh/dong/{d['dong']}", params={"so": "bịa"}).status_code, 422)

    def test_sua_tay(self):
        """Số đã sửa tay: tổng là số đang dùng, kèm tổng trong tệp, không ghi khớp."""
        lo = self.cong((15, "Shop A", 300, 3), (15, "Shop A", 200, 2))
        (i,), = self.dc("SELECT id FROM chiso_shop WHERE ma_chiso = 'gmv' AND ngay = '2026-12-15'")
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute("UPDATE chiso_shop SET sotien_nguyente = 55000 WHERE id = ?", (i,)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES ('d1', 'chiso_shop', ?, 'sotien_nguyente', ?, ?, 'anh', 1)",
            (i, json.dumps({"nguon": 50000, "truoc": 50000}), json.dumps({"so": 55000, "lonap": lo})))))
        d, x = self.mo("gmv")
        self.assertEqual((d["so"], x["tong"], x["tong_tep"], x["sua_tay"], x["khop"], [h["so"] for h in x["hang_goc"]]), (55000, 55000, 50000, True, False, [30000, 20000]))
        self.assertFalse(any(o["sua_tay"] for h in x["hang_goc"] for o in h["o"]))
        self.assertTrue(self.mo("so_don")[1]["khop"], "số khác của cùng hàng không sửa")

    def test_hang_giong_het_tep_truoc(self):
        """Hàng đã có ở tệp nạp trước: chữ từng ô vẫn đúng hàng của tệp đang giữ số."""
        self.cong((15, "Shop A", 300, 3), (15, "Shop A", 200, 2), ten="cu.csv")
        self.cong((17, "Shop A", 9, 1), (15, "Shop A", 300, 3), (15, "Shop A", 200, 2), ten="moi.csv")
        _, x = self.mo("gmv")
        self.assertEqual((x["ten_hienthi"], self.hang(x), [h["o"][2]["giatri"] for h in x["hang_goc"]]), ("moi.csv", [(None, 3, 30000), (None, 4, 20000)], ["300", "200"]))
        with mock.patch.object(congnap, "_tai", side_effect=congnap.LoiNap(502, "drive_loi")):
            _, x = self.mo("gmv")
        self.assertEqual((self.hang(x), [h["o"] for h in x["hang_goc"]], x["khop"]), ([(None, 3, 30000), (None, 4, 20000)], [[], []], True), "không mở được tệp gốc: vẫn đủ hàng, đủ số")

    def test_khong_dung_lai_duoc_thi_khong_doan_so(self):
        self.cong((15, "Shop A", 300, 3), (15, "Shop A", 200, 2))
        with mock.patch.object(ghiso, "so_tep", return_value={}):
            _, x = self.mo("gmv")
        self.assertEqual((self.hang(x), x["tong"], x["tong_tep"], x["khop"]), ([(None, 2, None), (None, 3, None)], 50000, None, False))

    def test_hai_trang(self):
        """Bán hàng ở trang này, tiền hủy ở trang kia: doanh thu nêu đủ 02 hàng ở 02 trang."""
        o = lambda v, r, c: f'<c r="{c}{r}"><v>{v}</v></c>' if isinstance(v, float) else f'<c r="{c}{r}" t="inlineStr"><is><t>{v}</t></is></c>'
        trang = lambda *ds: "".join(f'<row r="{r}">' + "".join(o(v, r, c) for v, c in zip(h, "ABC")) + "</row>" for r, h in enumerate(ds, 1))
        with tempfile.TemporaryDirectory() as t:
            tep = xlsx(Path(t) / "so.xlsx", [("Tuần 1", trang(("Ngày", "Shop", "GMV (RM)"), ("2026-12-15", "Shop A", 730.5))),
                                             ("Tuần 2", trang(("Ngày", "Shop", "Giá trị hủy (RM)"), ("2026-12-14", "Shop A", 1.0), ("2026-12-15", "Shop A", 30.5)))]).read_bytes()
        cot = lambda c: [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": c, "kieu": "tien"}]
        with mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi(tep, "so.xlsx")
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [
                {"ten": t, "sheet": t, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": cot(c)} for t, c in (("Tuần 1", "gmv"), ("Tuần 2", "giatri_huy"))]})
        self.ghi(lo)
        d, x = self.mo("doanhthu")
        self.assertEqual((d["so"], self.hang(x), x["khop"]), (70000, [("Tuần 1", 2, 73050), ("Tuần 2", 3, -3050)], True))
        self.assertEqual([h["o"][2]["cot"] for h in x["hang_goc"]], ["GMV (RM)", "Giá trị hủy (RM)"])
        self.assertEqual((self.mo("huyhoan")[1]["trang"], self.mo("huyhoan")[1]["hang"]), ("Tuần 2", 3))
