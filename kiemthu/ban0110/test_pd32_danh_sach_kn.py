"""Bài kiểm 0.11.0 P8 – PD32 (Bổ sung QĐ616): lời dặn lớp (1) có danh sách kỹ năng bắt buộc – 01 dòng / kỹ năng (slug +
mô tả ≤ 150), cố định giữa các lượt (giống từng byte – bộ nhớ đệm QĐ617). Lớp (1) = lõi bộ quy tắc chung (PD10, PD25
`cat_phan_gui`) + danh sách; chưa có lõi → `mac_dinh`."""
import unittest

from kiemthu.ban0110.khung_p7 import tep_loi
from kiemthu.ban0110.khung_p8 import MAU, NGUNG, NenP8
from maychu.hethong.mohinh import kynang, loidan, quytac


class KiemPD32(NenP8):
    def test_pd32_danh_sach_kn(self):
        self.nap_mau()
        a = loidan.ghep("trochuyen", None, self.dl)
        b = loidan.ghep("trochuyen", None, self.dl)
        self.assertEqual(a["codinh"].encode("utf-8"), b["codinh"].encode("utf-8"))   # 02 lượt → giống từng byte
        dong = [x for x in a["codinh"].split("\n") if x.startswith("- ")]
        self.assertEqual(dong, [f"- {m} ({t}): {mo}" for m, t, mo, _k in sorted(MAU)])   # 03 kỹ năng → 03 dòng, xếp theo mã
        self.assertFalse([x for x in dong if NGUNG[0] in x])                             # kỹ năng ngừng không vào
        self.assertTrue(all(len(x.split("): ", 1)[1]) <= 150 for x in dong))
        self.assertTrue(a["mac_dinh"])                                                   # chưa có lõi: phần cố định mặc định
        self.assertEqual(a["codinh"], loidan.CHU_DAN_TC + "\n\n" + kynang.danh_sach_loidan(self.dl))   # QĐ711 PD111: + K19 trước Q27; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)

    def test_pd32_loi_truoc_danh_sach(self):
        """Lớp (1): lõi (phần cắt PD25) rồi danh sách; tải lõi xong → `mac_dinh` False, codinh vẫn cố định giữa 02 lượt."""
        self.can_git()
        self.nap_mau()
        self.assertNotIn("loi", kynang.tai_len(tep_loi().encode(), self.ng, self.dl))
        a = loidan.ghep("dexuat", None, self.dl)
        self.assertEqual(a["codinh"], quytac.cat_phan_gui(tep_loi()) + "\n\n" + kynang.danh_sach_loidan(self.dl))
        self.assertFalse(a["mac_dinh"])
        self.assertEqual(loidan.ghep("dexuat", None, self.dl)["codinh"].encode(), a["codinh"].encode())
        self.assertNotIn("Lịch sử", a["codinh"])

    def test_pd32_khong_co_kynang(self):
        self.assertEqual(kynang.danh_sach_loidan(self.dl), "")
        self.assertEqual(loidan.ghep("trochuyen", None, self.dl)["codinh"], loidan.CHU_DAN_TC)   # QĐ711 PD111: K19 (tạo kỹ năng đầu tiên); T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)


class KiemChuQ27Q31(unittest.TestCase):
    """CPO Q27-DAT (CDA SOAT-Q27-CDA ĐẠT): chữ gửi AI của P8 = Q27–Q31 cột A (TẠM, chờ anh – QĐ648), ghim từng ký tự."""

    def test_chu_q27_q31_cot_a(self):
        from maychu.hethong.mohinh import kynang
        self.assertEqual(kynang.CHU_AI, {
            # Q27 mới + PL02: CDO CHU-T202 mục 1j cột A (CDA SOAT-Q27b ĐẠT nghĩa; T2-02 phụ lục tới AI) – thay Q27 mục 1h
            "ds_dau": "Kỹ năng và phụ lục có sẵn – mỗi dòng 01 mục: mã (tên): mô tả; phụ lục có tên \"Phụ lục: …\"; dòng chỉ"
                      " có mã vẫn mở được. Mỗi câu hỏi dùng tối đa 01 kỹ năng và 01 phụ lục, mỗi mục chỉ khi chắc chắn khớp;"
                      " không chắc thì không dùng, trả lời như thường. Câu gửi đã có thân mục thì theo thân đó; chưa có mà"
                      " đọc được tệp thì đọc _kynang/<mã>.md trong thư mục làm việc. Kỹ năng: làm theo các bước trong thân."
                      " Phụ lục: phần thêm của bộ quy tắc chung, áp như quy tắc.",
            "chen_dau": "Kỹ năng máy chủ chọn cho câu hỏi này: {ma} ({ten}). Làm theo thân kỹ năng dưới đây.",
            "thamso": "Tham số lấy từ câu hỏi: {ds}.",
            "than_dau": "Thân kỹ năng:",
            "chen_dau_pl": "Phụ lục máy chủ chọn cho câu hỏi này: {ma} ({ten}). Áp như quy tắc chung.",
            "than_dau_pl": "Nội dung phụ lục:"})
        self.assertEqual(kynang.TEN_THAMSO, {"ky": "kỳ", "so_sanh": "so sánh", "shop": "shop"})


if __name__ == "__main__":
    unittest.main()
