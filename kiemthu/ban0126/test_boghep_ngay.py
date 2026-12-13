"""0.12.6 BOGHEP-A – hộp "Bỏ ghép" màn 06: ngày thôi ghép phải sau ngày hiệu lực của dòng ghép.

Căn cứ: quy tắc máy chủ `bomachung.bo_ghep` (ngày thôi ghép > ngày hiệu lực, khác thì 422 `tu_ngay_sai`; phiếu tác động 25
mục 9.1); màn 06 T126-02 (QĐ863, QĐ864). Lỗi cũ: ghép hôm nay rồi mở Bỏ ghép → ô ngày điền sẵn hôm nay → lưu bị từ chối.
Giao diện: ô ngày có min = ngày hiệu lực + 01 ngày, điền sẵn max(hôm nay, ngày hiệu lực + 01 ngày). Máy chủ không đổi.
"""
import json
import unittest

from kiemthu.ban0126.test_t12601_bomachung import NenBMC, U
from kiemthu.ban0126.test_t12602_giaodien import BMC, _node
from maychu.dulieu import muigio


def _ham(ten: str) -> str:
    i = BMC.index("function " + ten + "(")
    return BMC[i:BMC.index("\n", BMC.index("bmcChan(", i))] + "\n"


def mo_hop(hn: str, tu: str) -> dict:
    """Chạy `bmcMoBoGhep` thật của app.js (giả lập bmcHop, hàm chữ), trả {value, min} của ô ngày."""
    dong = [x for x in BMC.split("\n") if x.startswith("const bmcNgaySau = ")]
    ma = ("const BMC = {ds: [{id: 'g1', barcode: '8934567890123', hieuluc_tu: " + json.dumps(tu) + "}]};\n"
          "const homNay = () => " + json.dumps(hn) + "; const bmcHomNay = () => homNay();\n"
          "const CHU_BMC = {boGhepTieu: 'Bỏ ghép {ma}', ghiGhep: 'x', boGhepTu: 'Thôi ghép từ ngày', boGhep: 'Bỏ ghép'};\n"
          "const esc = s => String(s), bmcNb = s => s, bmcChu = (s, o) => s.replace('{ma}', o.ma), bmcI = () => '', bmcChan = () => '';\n"
          "let than = ''; const bmcHop = (a, b, c, d) => { than = d; };\n"
          + "\n".join(dong) + "\n" + _ham("bmcMoBoGhep")
          + "bmcMoBoGhep('g1');\nconst o = than.match(/<input[^>]*data-o=\"den_ngay\"[^>]*>/)[0];\n"
          "console.log(JSON.stringify({value: (o.match(/value=\"([^\"]*)\"/) || [])[1], min: (o.match(/min=\"([^\"]*)\"/) || [])[1]}));")
    return json.loads(_node(ma))


class KiemHopBoGhep(unittest.TestCase):
    def test_ghep_hom_nay_thi_dien_ngay_mai(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-12-14"), {"value": "2026-12-15", "min": "2026-12-15"})

    def test_ghep_tu_truoc_thi_dien_hom_nay(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-01-01"), {"value": "2026-12-14", "min": "2026-01-02"})

    def test_ghep_tu_ngay_sau_thi_dien_ngay_hieu_luc_cong_01(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-12-20"), {"value": "2026-12-21", "min": "2026-12-21"})

    def test_qua_thang_nam(self):
        self.assertEqual(mo_hop("2026-12-31", "2026-12-31")["value"], "2027-01-01")
        self.assertEqual(mo_hop("2028-02-28", "2028-02-28")["value"], "2028-02-29")   # năm nhuận


class KiemMayChuBoGhep(NenBMC):
    """Hợp đồng 02 đầu: dòng ghép trả `hieuluc_tu` cho giao diện; ngày giao diện điền sẵn thì máy chủ nhận."""

    def test_ghep_hom_nay_bo_ghep_ngay_mai_luu_duoc(self):
        hn = muigio.hom_nay()
        a = self.sku()
        g = self.post("/barcode", {"sku_id": a["id"], "barcode": "8934567890123", "hieuluc_tu": hn})
        dong = next(x for x in self.c.get(U + "/barcode").json()["ds"] if x["id"] == g["id"])
        self.assertEqual(dong["hieuluc_tu"], hn)
        self.loi(f"/barcode/{g['id']}/boghep", {"den_ngay": hn}, 422, "tu_ngay_sai")   # ngày cũ hộp điền sẵn → bị từ chối
        mai = mo_hop(hn, dong["hieuluc_tu"])["value"]
        self.assertEqual(self.post(f"/barcode/{g['id']}/boghep", {"den_ngay": mai})["kq"], "da_bo")


if __name__ == "__main__":
    unittest.main()
