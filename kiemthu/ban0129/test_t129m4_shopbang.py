"""T129-M4: khối "Số liệu theo shop" không tràn khỏi thẻ (QĐ943): tên shop, ngày có số xuống dòng, cột số giữ 01 dòng; bảng còn rộng hơn thẻ thì chữ 12 px, vẫn không vừa thì dạng danh sách.

Số bịa, tên giả, 0 máy chủ, 0 AI, 0 mạng. Bề rộng thật đo riêng trên trình duyệt.
"""
import json
import unittest

from kiemthu.ban0129.test_t129m4_gopman import MYR, NEN, VND
from kiemthu.ban0129.test_t129m4_man04 import CSS, ve

DAI = "Shop Mỹ Phẩm Chăm Sóc Da Selangor Chi Nhánh 01"


def shop(ten, tien):
    return {"shop": ten, "ten": ten, "ngay": {"so": 3, "tu": "2026-12-01", "den": "2026-12-03"}, "tuan": None, "thang": None, "so_dong": 3, "gmv": tien, "so_don": 6, "quangcao": None, "huyhoan": None, "gmv_don": tien}


HAI = NEN | {"theo_shop": [shop(DAI, MYR(30000)), shop("Shop B", VND(412_500_000_000))], "theo_shop_tong": [shop("", MYR(30000)) | {"tien": "MYR"}, shop("", VND(412_500_000_000)) | {"tien": "VND"}]}
# trang giả: bảng rộng `rong[0]` lúc chữ 13 px, `rong[1]` lúc chữ 12 px; vùng trong của thẻ rộng 664 px
VUA = """const LOP = [], the = {outerHTML: 'bang'}, cha = {clientWidth: 696}; getComputedStyle = () => ({paddingLeft: '16px', paddingRight: '16px'});
const bang = {parentElement: cha, classList: {add: x => LOP.push(x)}, closest: () => the, getBoundingClientRect: () => ({width: VAO.v.rong[LOP.length]})};
cnaShopVua({querySelector: c => c === '.cna-bg.sl' && VAO.v.co ? bang : null}, VAO.d, {...cnaV()}); console.log(JSON.stringify({lop: LOP, the: the.outerHTML}));"""


class KiemShopBang(unittest.TestCase):
    def test_lop_rieng(self):
        """Chỉ bảng này đổi: có lớp riêng; điện thoại giữ dạng danh sách."""
        viec = "console.log(JSON.stringify(cnaShop(VAO.d, {...cnaV(), gon: VAO.gon})))"
        may, gon = ve(HAI, False, viec=viec), ve(HAI, True, viec=viec)
        self.assertIn('<table class="cna-bg sl">', may)
        self.assertEqual((may.count("</th>"), gon.count("<table"), gon.count('class="cna-ls"')), (9, 0, 4))

    def test_quy_tac_chu(self):
        for q in (".cna-bg.sl td:first-child,.cna-bg.sl td.tl{white-space:normal;overflow-wrap:break-word;padding-top:6px;padding-bottom:6px}",
                  ".chat .cna-bg.sl th:not(:first-child),.chat .cna-bg.sl td:not(:first-child){padding-left:8px}", ".cna-bg.sl.nho td{font-size:12px}"):
            with self.subTest(q):
                self.assertIn(q, CSS)

    def vua(self, *rong, co=True):
        return ve(HAI, viec=VUA, rong=rong, co=co)

    def test_ba_bac(self):
        self.assertEqual(self.vua(664, 0), {"lop": [], "the": "bang"}, "vừa thẻ thì như cũ")
        self.assertEqual(self.vua(700, 660), {"lop": ["nho"], "the": "bang"})
        r = self.vua(760, 700)
        self.assertEqual((r["lop"], r["the"].count("<table"), r["the"].count('class="cna-ls"')), (["nho"], 0, 4))
        self.assertIn(DAI, json.dumps(r, ensure_ascii=False))
        self.assertEqual(self.vua(1, co=False), {"lop": [], "the": "bang"}, "màn không có bảng này")


if __name__ == "__main__":
    unittest.main()
