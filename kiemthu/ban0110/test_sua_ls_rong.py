"""Bài kiểm 0.11.0 cụm ⑩ SUA-LS-RONG – giọng đọc: chữ chỉ có dấu định dạng thì 0 lời gọi dịch vụ giọng (CPO 07/12/2026, QĐ723;
ghi nhận QA lượt 2 T10-10a: lam_sach giữ "__" nên "**__" vẫn gọi dịch vụ giọng 01 lần).

Hợp đồng 02 đầu (giữ nguyên T10-10a): POST /api/giong/doc {"chu"} chữ còn lại sau làm sạch không có chữ cái / chữ số → 400
{"detail": {"ma": "thieu_chu"}}, 0 lần gọi dịch vụ giọng, không tính vào trần 60 lần / phút. Giao diện (gdSach) đã bỏ hết dấu
định dạng nên không gửi chữ rỗng – người dùng không thấy hộp báo.
"""
import unittest

from kiemthu.ban0110.test_t1010a_giong_maychu import NenGiong, gd

CHI_DAU = ["__", "**__", "**__**", "_ _", "__ ** ~~", "~~__**", "**\n__", "# __", "> __", "- __", "`` __", "*", "_", "~", "`"]


class KiemLamSachRong(NenGiong):
    def test_chi_dau_dinh_dang_thanh_rong(self):   # đỏ trên 7e2dd6c: "__" → "__", "**__" → "**__", "_ _" → "_ _"
        for vao in CHI_DAU:
            with self.subTest(vao=vao):
                self.assertEqual(gd.lam_sach(vao), "")

    def test_bo_dau_thua_giu_chu(self):   # dấu định dạng lẻ cạnh chữ bị bỏ; dấu nằm trong chữ, dấu phép tính giữ (bài T10-10a "2 * 3 = 6")
        ca = {
            "Xin chào **__": "Xin chào",
            "__ Đơn mới": "Đơn mới",
            "Đơn ~~ mới": "Đơn mới",
            "Xin chào _ nhé ` ~": "Xin chào nhé",
            "Biến ten_bien = 5": "Biến ten_bien = 5",
            "2 * 3 = 6": "2 * 3 = 6",
            "Khoảng ~5 phút": "Khoảng ~5 phút",
        }
        for vao, ra in ca.items():
            with self.subTest(vao=vao):
                self.assertEqual(gd.lam_sach(vao), ra)

    def test_may_chu_khong_goi_dich_vu(self):   # 0 lời gọi dịch vụ giọng, mã thieu_chu, không tính vào trần / phút
        for vao in CHI_DAU:
            with self.subTest(vao=vao):
                self.loi(self.doc({"chu": vao}), "thieu_chu")
        self.assertEqual(self.goi, [])
        self.assertEqual(sum(len(q) for q in gd._DEM.values()), 0)
        self.assertEqual(self.doc({"chu": "Xin chào **__"}).status_code, 200)
        self.assertEqual([x["chu"] for x in self.goi], ["Xin chào"])


if __name__ == "__main__":
    unittest.main()
