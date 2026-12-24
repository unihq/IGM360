"""Chữ trên nút khi AI hỏi lại (QĐ1018, QĐ1019): "Giữ tuần 49", "Bỏ, không ghi", "Chỉ lấy số" và "Theo chữ trong ô" kèm ví dụ lấy từ ô thật; bấm nút nào thì sổ ghi đúng số đã nêu.

Số bịa, tên giả, AI giả, 0 mạng.
"""
import re

import kiemthu.ban0129.test_t129m4_bangy as by
import kiemthu.ban0129.test_t129m4_haibang as hb
from kiemthu.ban0129.test_t129m4_man04 import ve
from kiemthu.ban0129.test_t129m4_ogo import cau

NUT = "console.log(JSON.stringify(VAO.v.ds.map(q => { const c = cnaTra(VAO.d, q); return q.chon.filter(x => x.ma !== 'de_cho').map(x => c.nut(x.ma, x.ketqua).slice(0, 2).filter(Boolean).join(' | ').replace(/\\u00a0/g, ' ')); })))"
KL = "console.log(JSON.stringify(VAO.v.ds.map(q => cnaKl(VAO.d, q, cnaTra(VAO.d, q)).join(' ').replace(/\\u00a0/g, ' '))))"
D = {"cau": [], "phan": [], "tien_le": {"MYR": 2}}
COT = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "D", "truong": "so_don", "kieu": "so"}]


class KiemChuNut(by.NenBang):
    doc_ct = hb.KiemHaiBang.doc_ct

    def dv(self, *o, chon=(1, "theo_o")):
        return cau("CH14", len(o), chon, tieu_de="GMV (RM)", mau=[{"o": f"C{i}", "chu": x} for i, x in enumerate(o, 4)])

    def test_nut_don_vi_trong_o(self):
        ds = [self.dv("95k", "110k"), self.dv("1,2tr"), self.dv("2 tỷ"), self.dv("1.250k"), self.dv("1.250k", "95 nghìn"), self.dv("95", chon=(1, 1000))]
        self.assertEqual(ve(D, viec=NUT, ds=ds), [
            ["Chỉ lấy số | 95k là 95", "Theo chữ trong ô | 95k là 95.000"], ["Chỉ lấy số | 1,2tr là 1,2", "Theo chữ trong ô | 1,2tr là 1.200.000"],
            ["Chỉ lấy số | 2 tỷ là 2", "Theo chữ trong ô | 2 tỷ là 2.000.000.000"], ["Chỉ lấy số", "Theo chữ trong ô"],      # dấu chấm có 02 cách đọc: không nêu ví dụ
            ["Chỉ lấy số | 95 nghìn là 95", "Theo chữ trong ô | 95 nghìn là 95.000"], ["Ghi đủ", "Theo nghìn"]])
        q = lambda x, m: x | {"con_lai": 0, "traloi": {"chon": m, "them": None, "boi": "nguoi"}}
        self.assertEqual(ve(D, viec=KL, ds=[q(ds[0], 1), q(ds[0], "theo_o"), q(ds[5], 1)]), ["Cột GMV (RM) ghi: chỉ lấy số", "Cột GMV (RM) ghi: theo chữ trong ô", "Cột GMV (RM) ghi: đủ số tiền"])

    def test_nut_tuan_va_hang_trong(self):
        tuan = lambda *so: cau("CH5", 2, ("dung", "tuan_truoc", "tuan_sau"), kieu="so_tuan", tuan=[{"so": n, "nam": 2026} for n in so], so_ngay=len(so), dong_mau=[])
        self.assertEqual([x[0] for x in ve(D, viec=NUT, ds=[tuan(49), tuan(5), tuan(49, 50), tuan(48, 49, 50)])], ["Giữ tuần 49", "Giữ tuần 05", "Giữ tuần 49, 50", "Giữ tuần 48, 49…"])
        self.assertEqual(ve(D, viec=NUT, ds=[cau("CH6", 2, ("nhu_hang_tren", "bo"), thieu="shop", cot="B")]), [["Như hàng trên", "Bỏ, không ghi"]])

    def test_so_ghi_dung_so_tren_nut(self):
        """Bấm thật rồi ghi: "95k là 95" ra 95,00, "95k là 95.000" ra 95.000,00 trong sổ."""
        for thu, chu, so in ((0, "Theo chữ trong ô 95k là 95.000", 9500000), (1, "Chỉ lấy số 95k là 95", 9500)):
            with self.subTest(chu):
                self.doCleanups()
                self.setUp()
                dong = ["Ngày;Shop;GMV (RM);Số đơn", *(f"2026-12-{n:02d};Shop A;{'95k' if n == 3 else 1000 + n};{20 + n}" for n in range(1, 13))]
                lo, m = self.doc_ct(dong, [{"ten": "chính", "sheet": by.T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [dict(c) for c in COT]}], "a.csv", False)
                q, = m["cau"]
                self.assertEqual((q["ma"], q["ly"], q["so_dong"]), ("CH14", "don_vi", 1))
                for gon in (False, True):      # nút đúng thứ tự đã duyệt (QĐ1019); bấm gửi về vị trí của lựa chọn ở máy chủ
                    nut = [(int(i), re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\u2060", "", t.replace("\u00a0", " "))).strip()) for i, t in re.findall(r'data-cna-chon="(\d+)"[^>]*>(.*?)</button>', ve(m, gon))]
                    self.assertEqual([t for _, t in nut[:2]], ["Theo chữ trong ô 95k là 95.000", "Chỉ lấy số 95k là 95"])
                self.assertEqual(nut[thu][1], chu)
                self.tra(lo, q["id"], q["chon"][nut[thu][0]]["ma"])
                self.ghi(lo)
                self.assertEqual([v for k, v in self.so_kho().items() if k[1:] == ("2026-12-03", "gmv")], [("MYR", so)])
