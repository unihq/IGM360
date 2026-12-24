"""Gõ 01 ý chưa nói tới các hàng đang hỏi ở câu "hàng ngoài bảng": câu đó vẫn hỏi, tệp mở lại được (QĐ915, QĐ935). Dựng màn hỏng thì không lưu câu trả lời: các câu trước đó
còn nguyên, tệp vẫn mở được (QĐ1021). Số bịa, tên giả, AI giả, 0 mạng."""
import json
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, THU2, NenBang, bang, mau, y_kem
from maychu.hethong import doctep, xemso

LECH = [*bang("Shop A", NGAY), [None, None, 3400, 15, 15]]          # tổng thật 3.300: hàng 5 cộng không khớp
TONG = {"hang_tong": [{"cot": "A", "phep": "trong", "pham_vi": "toan_khoi"}]}


class KiemMoLai(NenBang):
    them_khoi = {}

    def doc(self, lo, ct, *a, **k):
        return super().doc(lo, ct | {"khoi": [y | self.them_khoi for y in ct["khoi"]]}, *a, **k)

    def luu(self, lo):
        return json.loads(doctep._doc_viec(lo, self.dl)[1])

    def con_hoi(self, m, ma="CH7"):
        return [(q["ma"], q["con_lai"]) for q in m["cau"] if q["ma"] == ma and q["con_lai"]]

    def test_y_khac_o_cau_hang_ngoai_bang(self):
        """Tệp dừng bảng sớm, và tệp có hàng tổng cộng không khớp: gõ ý về cột, về kỳ."""
        for ten, y in (("ngoai", "C"), ("ngoai", "K"), ("ngoai", "TC"), ("lech", "C"), ("lech", "TC")):
            with self.subTest(ten, y=y):
                self.doCleanups()
                self.setUp()
                ngay = THU2 if "K" in y else NGAY
                hang, tep = mau("CH7", ngay)[:2] if ten == "ngoai" else (LECH, {})
                self.them_khoi = {} if ten == "ngoai" else TONG
                lo = self.nap_bang(hang, **tep)
                con = self.con_hoi(self.xem(lo))
                self.assertEqual(len(con), 1)
                kem = [y_kem(z, "CH7", ngay) for z in y]
                r = self.go_y(lo, ", ".join(a for a, _ in kem), [b for _, b in kem], ma="CH7")
                self.assertEqual(r["trangthai"], "cho_ap", r["hoi"] or r["loi_ma"])
                m = self.ap(lo, r)
                self.assertEqual(self.con_hoi(m), con)
                self.assertEqual(self.xem(lo), m, "mở lại như lúc vừa áp dụng")

    def test_dung_man_hong_thi_giu_cau_cu(self):
        """Áp dụng câu gõ, bấm nút, Đổi, bỏ câu gõ: dựng màn hỏng thì phần đã lưu không đổi, mở lại vẫn đúng màn trước đó; hết hỏng thì làm lại được."""
        hang, tep = mau("CH3", NGAY)[:2]
        lo = self.nap_bang(hang, **tep)
        chu, y = y_kem("C", "CH3", NGAY)
        r = self.go_y(lo, chu, [y], phan="p1")
        cau = self.hoi(self.xem(lo))[0]
        for ten, viec in (("áp dụng", lambda: self.ap(lo, r)), ("bấm nút", lambda: self.tra(lo, cau, "MYR")), ("Đổi", lambda: self.tra(lo, cau, None)), ("bỏ câu gõ", lambda: self.goi_tudo(lo, f"/{r['id']}/bo", {}))):
            with self.subTest(ten):
                luu, man = self.luu(lo), self.xem(lo)
                with mock.patch.object(xemso, "_bo_ten_csv", side_effect=TypeError("màn hỏng")), self.assertRaises(TypeError):
                    viec()
                self.assertEqual((self.luu(lo), self.xem(lo)), (luu, man))
                viec()
                self.assertNotEqual(self.luu(lo), luu)
