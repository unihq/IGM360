"""0.11.0 P16 QĐ752 (anh duyệt cột A 04/12/2026 23:48, CPO QD752): 03 câu báo tua lại / cảm xúc thay chữ TẠM – P16 hết chữ tạm."""
import re
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]


def doc(duong):
    return (GOC / duong).read_text(encoding="utf-8")


class KiemQD752Chu(unittest.TestCase):
    def test_qd752_ba_cau(self):
        from maychu.hethong.mohinh import trochuyen
        from maychu.web import api
        self.assertEqual(trochuyen.CHU_TUA_400, 'Chỉ tua lại được từ câu hỏi. Bấm "Tua lại từ câu này" dưới câu hỏi cần sửa.')
        self.assertEqual(trochuyen.CHU_CX_400, "Chưa ghi được cảm xúc này. Tải lại trang rồi chọn lại.")
        self.assertEqual(api.CHU_CX_409, "Chưa ghi được cảm xúc. Tải lại trang rồi bấm lại.")

    def test_qd752_van_dung_dung_cho(self):
        """Câu vẫn được dùng ở đúng chỗ báo lỗi (400 tua lại, 400 cảm xúc, 409 trùng mã gửi)."""
        tc, ap = doc("maychu/hethong/mohinh/trochuyen.py"), doc("maychu/web/api.py")
        self.assertIn("raise ValueError(CHU_TUA_400)", tc)
        self.assertIn("raise ValueError(CHU_CX_400)", tc)
        self.assertIn("raise HTTPException(409, CHU_CX_409) from None", ap)

    def test_qd752_het_tam_t7(self):
        """03 dòng hằng không còn dấu TẠM (CHU_BI_CHAN bỏ TẠM theo QĐ750 – bài KiemQD750ChuBiChan, nhánh T7-07)."""
        dong = [d for duong in ("maychu/hethong/mohinh/trochuyen.py", "maychu/web/api.py") for d in doc(duong).splitlines()
                if re.match(r"CHU_(TUA_400|CX_400|CX_409) = ", d)]
        self.assertEqual(len(dong), 3)
        self.assertEqual([d for d in dong if "TAM" in d], [])


if __name__ == "__main__":
    unittest.main()
