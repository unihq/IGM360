"""Bài kiểm 0.11.0 – đóng bản (QĐ780), P18-01: tin đã ghim không có dòng chữ (chỉ ảnh, ảnh không chú thích) → chữ thay
"Câu trả lời đã ghim" ở thanh ghim, danh sách ghim và nhãn đọc "Đi tới tin đã ghim: …" (CDO cột A; chờ anh chốt). Tin có chữ
giữ nguyên chữ của tin. Chạy khối // <GHIMTIN> thật của app.js bằng node (bộ chạy của test_t903b). 0 CLI thật, 0 mạng.
"""
import unittest

from kiemthu.ban0110.test_t903a_ghim_giaodien import chay
from kiemthu.ban0110.test_t903b_ghim_ds import ve

THAY = "Câu trả lời đã ghim"
ANH = "![](/api/tep/a1.png)"


class GhimKhongChu0110(unittest.TestCase):
    def test_chu_thay_nguyen_van(self):
        self.assertEqual(chay("console.log(JSON.stringify([CHU_GT_TRONG, gtChu('" + ANH + "'), gtChu('  '), gtChu('**Tỷ giá** MYR')]));"),
                         [THAY, THAY, THAY, "Tỷ giá MYR"])

    def test_thanh_ghim(self):
        h = ve([{"tin_id": "t0", "chu": ANH}])["innerHTML"]
        self.assertIn(">" + THAY + "</button>", h)
        self.assertIn('aria-label="Đi tới tin đã ghim: ' + THAY + '"', h)

    def test_danh_sach_ghim(self):
        h = ve([{"tin_id": "t0", "chu": ANH}, {"tin_id": "t1", "chu": "Hôm nay là Thứ Tư"}], mo=True)["innerHTML"]
        self.assertIn('<span class="l">' + THAY + "</span>", h)
        self.assertIn('<span class="l">Hôm nay là Thứ Tư</span>', h)
        self.assertIn('aria-label="Đi tới tin đã ghim: ' + THAY + '"', h)


if __name__ == "__main__":
    unittest.main()
