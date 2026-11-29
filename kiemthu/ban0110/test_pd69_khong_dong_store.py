"""Bài kiểm 0.11.0 P7 – PD69: màn 27 "Kỹ năng, quy tắc" KHÔNG có dòng / nút / liên kết dẫn sang IGM360 Store ở 0.11.0.

QĐ642 (anh 27/11/2026: "Chọn A nhưng phải có ND ghi rõ là sẽ có ở giai đoạn 2 để k bị quên và thiếu phần này."): GĐ 1 không có
dòng dẫn; **VIỆC BẮT BUỘC GĐ 2** – thêm 01 dòng chân khối dẫn sang IGM360 Store để cài gói kỹ năng làm sẵn khi thẻ Kỹ năng của Store
có gói (bảng chữ 14.Kynang_Quytac_DM dòng 23; Kehoach_Giaidoan1 Phần 7 "VIỆC BẮT BUỘC GĐ 2"; Theodoi #35). Khi làm GĐ 2: sửa bài này
theo QĐ của GĐ 2 (chữ, icon chốt lại lúc đó), không xóa bài.
"""
import re
import unittest

from kiemthu.ban0110.kn_node import CO_NODE, TRANG_THAI, doc, khoi_kn, ve_tat_ca


class KiemPD69(unittest.TestCase):
    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd69_khong_dong_store(self):
        v = ve_tat_ca()
        self.assertEqual(set(v), set(TRANG_THAI))   # đủ 04 loại tệp + mọi trạng thái Kynang_03–12 (trừ 11 – GĐ 2)
        for k, h in v.items():
            with self.subTest(trang_thai=k):
                self.assertNotIn("Store", h)
                self.assertNotRegex(h, r'data-(trang|di)="15"')
                self.assertNotIn("data-trang", h)
                self.assertNotIn("href", h)
                self.assertNotIn("circle-chevron-right", h)   # icon gợi ý dòng nối Store (DM) – chưa dùng ở GĐ 1
        # mã khối KYNANG (bỏ chú thích) và khung trang #p27 trong index.html: 0 chỗ nhắc Store, 0 đường sang màn 15
        ma = "\n".join(l.split("//")[0] if not l.lstrip().startswith("//") else "" for l in khoi_kn().split("\n"))
        self.assertNotIn("Store", ma)
        self.assertNotIn("'15'", ma)
        html = doc("index.html")
        i = html.index('<div class="trang" id="p27" hidden>')
        p = html[i:html.index('<div class="trang" id="p15"', i)]
        self.assertNotIn("Store", p)
        self.assertNotRegex(p, r'data-(trang|di)="15"')


if __name__ == "__main__":
    unittest.main()
