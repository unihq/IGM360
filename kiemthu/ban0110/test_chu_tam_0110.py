"""Bài kiểm 0.11.0 – gom chữ đóng bản (QĐ780, chữ anh duyệt QĐ781): 07 câu báo đổi theo cột A – Q16–Q20 (màn 27 Kỹ năng, quy tắc),
P15-07 (đổi địa chỉ link trùng, QĐ733), P17-13 (tùy chọn cuộc: mô hình không còn ở nguồn, A27 400; cùng câu ở màn 13 "Đổi" mặc định – danhmuc_mohinh.dat_macdinh). Ghim nguyên văn để chữ không
tự trôi; mỗi câu kết thúc 01 dấu chấm (giao diện `cau()` không thêm dấu chấm thứ 02).
0 CLI thật, 0 mạng.
"""
import unittest

from kiemthu.ban075.test_y31 import Nen
from maychu.hethong.mohinh import chiase, danhmuc_mohinh as dm, kynang, trochuyen

COT_A = {
    "khong_co": "Không còn kỹ năng, quy tắc này – tải lại màn để xem danh sách mới.",          # Q16
    "khong_co_ban": "Không còn bản này – tải lại để xem các bản.",                              # Q17
    "ban_dang_dung": "Bản này đang dùng – chọn bản khác để trả về.",                            # Q18
    "khong_ngung": "Bộ quy tắc chung và bản nền quy tắc học luôn dùng, không có Ngừng.",        # Q19
    "thieu_git": "Máy chủ chưa lưu được tệp quy tắc. Bản đang dùng giữ nguyên.",                # Q20
}
P15_07 = "Địa chỉ này đã có link khác dùng. Chọn địa chỉ khác."
P17_13 = "Mô hình này không còn dùng được. Chọn mô hình khác."


class ChuTam0110(unittest.TestCase):
    def test_q16_q20_cot_a(self):
        self.assertEqual(kynang.CHU_TAM, COT_A)

    def test_p15_07_cot_a(self):
        self.assertEqual(chiase.CHU["trung"], P15_07)

    def test_p17_13_cot_a(self):
        self.assertEqual(trochuyen.CHU_MH_SAI, P17_13)

    def test_mot_dau_cham_cuoi(self):
        for c in [*COT_A.values(), P15_07, P17_13]:
            self.assertTrue(c.endswith(".") and not c.endswith(".."), c)

    def test_bo_chu_cu(self):   # chữ cũ không còn ở câu báo (Q20 bỏ "(thiếu git hoặc kho lỗi)")
        for c in kynang.CHU_TAM.values():
            self.assertNotIn("thiếu git hoặc kho lỗi", c)
        self.assertNotEqual(chiase.CHU["trung"], "Địa chỉ đã dùng, chọn địa chỉ khác")


class ChuMacDinh0110(Nen):   # P17-13 (QĐ781): màn 13 "Đổi" mặc định hiện nguyên câu máy chủ trả (app.js bao(cau(e.message)))
    def test_dat_macdinh_mo_hinh_khong_con(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with self.assertRaises(ValueError) as e:
            dm.dat_macdinh("dexuat", "khong-co-ma")
        self.assertEqual(str(e.exception), P17_13)
        with self.assertRaises(ValueError) as e:
            dm.dat_macdinh("dexuat", khoa="goi_claude|khong-co-ma")
        self.assertEqual(str(e.exception), P17_13)


if __name__ == "__main__":
    unittest.main()
