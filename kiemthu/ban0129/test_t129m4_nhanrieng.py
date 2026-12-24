"""Màn nói đúng cái người nạp thấy: Excel hiện số nhỏ hơn số trong ô thì báo ở mọi cột tiền; 02 shop cùng nhãn thì thêm mã shop (KHAC-5, QĐ1030). Số bịa, tên giả, AI giả, 0 mạng."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129 import test_t129m4_man04 as man
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml, kieu
from kiemthu.ban0129.test_t129m4_bangy import NGAY, NenBang
from maychu.hethong import bocuc

# mọi giá trị câu trả lời máy lưu, kể cả giá trị nay không còn nút (câu của lần ghi trước)
GIA_TRI = ("de_cho", "theo_shop", "chon_lai", "theo_o", "nhu_hang_tren", "khong_dung", "ro_loai", "cong", "chung", "gmv", "giatri_hoan", "so_don", "dung", "bo", "ghi", "thay", "giu", "dau", "cuoi", "nam_khac",
           "lay_cot_tong", "lay_tong_loai", "go_giu", "go_doi", "go_du", "go_theo", "tudo", "MYR", "S1", "p1", 1, 1000, 1_000_000, 2025)
SOI = """const LO = {lonap_id: 'L1', nhom: 'a', ten_hienthi: 'Tệp thử.xlsx', co_byte: 1, tao_luc: '2026-12-22T08:12:00+07:00', trangthai_day: 'da_day', doc: {}}, ra = [];
CGN.d = {drive: true}; for (const q of VAO.d.cau) for (const m of new Set([...q.chon.map(x => x.ma), ...VAO.v.ma])) for (const truoc of [false, true]) {
  const t = {chon: m, them: m === 'theo_shop' ? {'Shop A': 'MYR', 'Shop B': 'de_cho'} : m === 'nam_khac' ? {nam: 2025} : null, boi: 'nguoi'}, moi = truoc ? {traloi: {chon: 'de_cho', them: null, boi: 'nguoi'}, lan_truoc: t} : {traloi: t};
  CNA.d = {...VAO.d, cau: VAO.d.cau.map(y => y.id === q.id ? {...y, con_lai: 0, ...moi} : y)}; CNA.v = {...cnaV(), gon: false, chu: true}; ra.push([m, truoc, cnaThan(LO, CNA.d, CNA.v, 1)]); }
console.log(JSON.stringify(ra));"""

chu = lambda m: " ".join(man.chu(man.ve(m))).replace("\u00a0", " ").replace("\u2060", "")


class KiemNhanRieng(NenBang):
    def nap_excel(self, o, khoi, *khuon):
        """`o` = {địa chỉ ô: giá trị | (giá trị, kiểu số)}; kiểu số thứ i dùng khuôn thứ i."""
        with tempfile.TemporaryDirectory() as d:
            than = xlsx(Path(d) / "t.xlsx", [("T", hang_xml(o))], kieu=kieu(*khuon)).read_bytes()
        lo = self.lo_moi(than, "a.xlsx")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{"ten": "chính", "sheet": "T", "khuon_dich": "chiso_shop_ngay"} | khoi]})
        return lo

    def test_excel_hien_khac_so_trong_o(self):
        """Mọi cột tiền có khuôn chia nghìn đều báo, tên cột không cần ghi "nghìn"; ô chỉ làm tròn thì không báo; số ghi là số trong ô."""
        o = {"A1": "Ngày", "B1": "Shop", "C1": "GMV (RM)", "D1": "Giá trị hoàn (RM)", "E1": "Giá trị hủy (RM)"}
        for i, n in enumerate(NGAY, 2):
            o |= {f"A{i}": n, f"B{i}": "Shop A", f"C{i}": (1250000 + i * 1000, 1), f"D{i}": (3000 + i * 1000, 1), f"E{i}": (1250.4 + i, 2)}
        cot = [{"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, f, k in (("A", "ngay", "ngay"), ("B", "shop", "chu"), ("C", "gmv", "tien"), ("D", "giatri_hoan", "tien"), ("E", "giatri_huy", "tien"))]
        lo = self.nap_excel(o, {"hang_tieu_de": [1], "hang_dau": 2, "cot": cot}, "#,##0,", "#,##0")
        m = self.xem(lo)
        t = chu(m)
        self.assertEqual(self.hoi(m), [], t)
        self.assertEqual(re.findall(r"Cột (.+?) hiện (\S+), số trong ô là (\S+?)\. Ghi theo số trong ô", t), [("GMV (RM)", "1.252", "1.252.000"), ("Giá trị hoàn (RM)", "5", "5.000")], t)
        self.ghi(lo)
        so = {(n, f): v[1] / 100 for (_, n, f), v in self.so_kho().items()}
        self.assertEqual([so[NGAY[0], f] for f in ("gmv", "giatri_hoan", "giatri_huy")], [1252000, 5000, 1252.4])

    def test_o_dau_bang_khong(self):
        """Ô đầu của cột bằng 0: số mẫu ở câu báo là ô đầu tiên khác 0; cột toàn số 0 thì không báo (chưa có hoàn, hủy)."""
        o = {"A1": "Ngày", "B1": "Shop", "C1": "GMV (RM)", "D1": "Giá trị hoàn (RM)"}
        for i, (n, g) in enumerate(zip(NGAY, (0, 1250000, 1300000)), 2):
            o |= {f"A{i}": n, f"B{i}": "Shop A", f"C{i}": (g, 1), f"D{i}": (0, 1)}
        cot = [{"cot": c, "truong": f, "kieu": k} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for c, f, k in (("A", "ngay", "ngay"), ("B", "shop", "chu"), ("C", "gmv", "tien"), ("D", "giatri_hoan", "tien"))]
        t = chu(self.xem(self.nap_excel(o, {"hang_tieu_de": [1], "hang_dau": 2, "cot": cot}, "#,##0,")))
        self.assertEqual(re.findall(r"Cột (.+?) hiện (\S+), số trong ô là (\S+?)\. Ghi theo số trong ô", t), [("GMV (RM)", "1.250", "1.250.000")], t)

    def test_bang_ngang_bao_mot_lan(self):
        """Bảng ngang mỗi ngày 01 cột GMV: 01 câu báo, không phải mỗi ngày 01 câu."""
        o = {"A1": "", "A2": "Shop", "A3": "Shop A"}
        for c, n in zip("BCD", ("14/12/2026", "15/12/2026", "16/12/2026")):
            o |= {f"{c}1": n, f"{c}2": "GMV (RM)", f"{c}3": (1250000 if c != "B" else 0, 1)}          # ngày đầu bằng 0: vẫn báo theo ngày sau
        lap = {"cot_dau": "B", "cot_cuoi": "D", "buoc": 1, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy"]}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
        t = chu(self.xem(self.nap_excel(o, {"hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "shop", "kieu": "chu"}], "nhom_lap": lap}, "#,##0,")))
        self.assertEqual(t.count("số trong ô là 1.250.000"), 1, t)

    def test_hai_shop_cung_nhan(self):
        """02 shop cùng tên, cùng loại tiền: nhãn thêm mã shop, chọn nhãn nào vào đúng shop đó; nhãn khác nhau thì không thêm mã."""
        for ten2, tien2, them in ("Shop A", "MYR", True), ("Shop A", "USD", False), ("Shop B", "MYR", False):
            for ma in "S1", "S2":
                with self.subTest(ten=ten2, tien=tien2, chon=ma):
                    self.doCleanups()
                    self.setUp()
                    self.dc("UPDATE shop SET tien_ma = 'MYR' WHERE ma = 'S1'")
                    self.dc("UPDATE shop SET ten = ?, tien_ma = ? WHERE ma = 'S2'", ten2, tien2)
                    lo = self.nap_bang([(n, "Shop A" if ten2 == "Shop A" else "Tiệm X", g, 5) for n, g in zip(NGAY, (1000, 1100, 1200))])
                    m = self.xem(lo)
                    q, = [q for q in m["cau"] if q["ma"] == "CH8"]
                    h = man.ve(m, khac={q["id"]: 1})
                    nhan = {q["chon"][int(i)]["ma"]: re.sub(r"<[^>]+>", " ", x).replace("\u00a0", " ").replace("\u2060", "").split() for i, x in re.findall(r'data-cna-chon="(\d+)"[^>]*>(<b>.*?</em>)</button>', h)}
                    self.assertEqual(set(nhan), {"S1", "S2"}, h[:600])
                    self.assertNotEqual(nhan["S1"], nhan["S2"])
                    self.assertEqual([nhan[s][-1] == s for s in ("S1", "S2")], [them, them], nhan)
                    self.tra(lo, q["id"], ma)
                    while i := next(iter(self.hoi(self.xem(lo))), None):
                        self.assertTrue(i.startswith("CH3"), i)
                        self.tra(lo, i, "MYR")
                    self.ghi(lo)
                    self.assertEqual({s for s, *_ in self.so_kho()}, {ma})

    def test_khong_lo_ma_cua_may(self):
        """KT-0129-189 (QĐ907): câu vừa trả lời và "Lần ghi trước" luôn là chữ của nút, "để chờ" cho phần chờ; không giá trị nào của máy hiện ra màn."""
        k = lambda *so, **o: self.nap_bang([(n, "Shop B" if i % 2 else "Shop A", v, 5) for i, (n, v) in enumerate(zip(NGAY, so))], **o)
        tep = {"CH3": lambda: k(100, 110, 120, gmv="GMV"), "CH4": lambda: k("1.250", "1.300", "1.400"), "CH14": lambda: k("95k", "96", "97"), "CH12": lambda: k("#REF!", 100, 110),
               "CH5": lambda: self.nap_bang([("14/12", "Shop A", 100, 5), ("15/12", "Shop A", 110, 6)]), "CH16": lambda: self.nap_bang([("2026-12-14", "Shop A", 100, 5), ("2026-12-14", "Shop A", 110, 6)]),
               "CH6": lambda: self.nap_bang([("2026-12-14", "Shop A", 100, 5), ("2026-12-15", "", 110, 6)]), "CH8": lambda: self.nap_bang([("2026-12-14", "Tiệm X", 100, 5)])}
        for ma, nap in tep.items():
            with self.subTest(ma=ma):
                m = self.xem(nap())
                self.assertIn(ma, {q["ma"] for q in m["cau"]})
                for gt, truoc, h in man.ve(m, viec=SOI, ma=GIA_TRI):
                    lo = [d for d in man.chu(h) if re.search(r"[a-z]_[a-z]|undefined|\bnull\b|NaN|\[object", d)]
                    self.assertEqual(lo, [], (gt, truoc))
                    if gt == "theo_shop":
                        self.assertIn("Shop A MYR · Shop B để chờ", " ".join(man.chu(h)))


if __name__ == "__main__":
    unittest.main()
