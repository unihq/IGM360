"""Câu "… hàng có số ở các cột bên phải bảng. Bỏ hay giữ?": bảng mẫu phải hiện đúng cột đang hỏi, kể cả điện thoại (QĐ907, QĐ991). Số bịa, tên giả, AI giả, 0 mạng."""
import re

from kiemthu.ban0129.test_t129m4_bangy import NenBang, T
import kiemthu.ban0129.test_t129m4_haibang as hb
from kiemthu.ban0129.test_t129m4_man04 import chu, ve


class KiemCotPhai(NenBang):
    doc_ct = hb.KiemHaiBang.doc_ct

    def test_bang_mau_hien_cot_dang_hoi(self):
        lap = {"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        dong = [";Shop A;Shop B;Shop C", "Ngày;GMV (RM);GMV (RM);GMV (RM)", *(f"2026-12-0{i + 1};{1000 + 10 * i};{900 + 10 * i};{800 + 10 * i}" for i in range(6))]
        _, m = self.doc_ct(dong, [k], "a.csv", False)
        q, = m["cau"]
        self.assertEqual((q["ma"], q["ly"], [c["cot"] for c in q["dulieu"]["cac_cot"]]), ("CH7", "cot", ["D"]))
        for gon in (True, False):
            with self.subTest(gon=gon):
                t = "\n".join(chu(ve(m, gon)))
                self.assertRegex(t, r"Hàng \| Ngày \| [^\n]*Shop C / GMV \(RM\)\n3 \| 01/12 \| 1000 \| [^\n]*800(\n|$)")
        self.assertRegex(re.sub(r"\s+", " ", ve(m, True)), r'white-space:nowrap">02/12<')
