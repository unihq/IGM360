"""KT-01210-09 (QĐ1106): tin chỉ có tệp thì máy không tự chọn kỹ năng nào ở cả 03 đường gọi AI; tin có gõ chữ thì chọn theo đúng câu gõ.
Kỹ năng giả, AI giả, 0 mạng."""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p8 import NenP8, tep_kynang, than
from maychu.dulieu import maso
from maychu.hethong.mohinh import congai, kynang, loidan

TOM = "tom-tat-tai-lieu"


class KiemKyNang(NenP8):
    def chon(self, cau, **k):
        """Kỹ năng máy chủ chèn cho lượt này, xét ở chỗ dùng chung của mọi nguồn AI."""
        ra = []

        def goi(*a, **kw):
            ra.append(congai._KN_A.get())
            return {"chu": "ok"}
        with mock.patch.object(congai, "_goi_trong", side_effect=goi):
            congai.goi(cau, loai_viec="trochuyen", ma_luot=maso.tao(), thumuc=self.dl, **k)
        return ra[0] and ra[0]["ma"]

    def test_chi_co_tep_thi_khong_chon(self):
        self.nap_mau()
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma=TOM, ten="Tóm tắt tài liệu", mota="Tóm tắt tệp, tài liệu thành vài ý chính.",
                                                          khinao="Hành động – tóm tắt · Đối tượng – tệp, tài liệu · Cách làm – vài ý chính", than=than(TOM)).encode(), self.ng, self.dl))
        self.assertIsNotNone(kynang.chon_cho_codex(loidan.CHU_DAN_TEP, self.dl), "câu dặn giống chữ của kỹ năng: ca này mới có nghĩa")
        self.assertIsNone(self.chon(loidan.CHU_DAN_TEP, cau_kn=""))
        self.assertIsNone(self.chon("Hỏi: tóm tắt tài liệu\n\n" + loidan.CHU_DAN_TEP, cau_kn=""), "lịch sử cuộc cũng không kéo kỹ năng vào")
        self.assertEqual(self.chon("Hỏi: chào\n\ntóm tắt tệp này", cau_kn="tóm tắt tệp này"), TOM)
        self.assertEqual(self.chon("tóm tắt tệp này"), TOM, "không khai chữ gõ thì xét cả câu như cũ")

    def test_cau_dan_noi_ro_khong_dung_ky_nang(self):
        """Claude và ChatGPT tự mở kỹ năng theo danh sách nên câu dặn phải nói rõ."""
        self.assertIn("Không dùng kỹ năng nào", loidan.CHU_DAN_TEP)


del NenP8

if __name__ == "__main__":
    unittest.main()
