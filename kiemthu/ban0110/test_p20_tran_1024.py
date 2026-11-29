"""Bài kiểm 0.11.0 P20 – màn 13 "Mô hình AI" khổ 1024 không tràn thẻ (QĐ681 (4): lỗi đã gặp thành 01 bài tự chặn; QĐ678).

Lỗi đã gặp (đo M23 khổ 1024 trên 5a7ed82, Sáng / Tối, trước / sau: so_vuot 12): thẻ rộng 222, thân 184.
(1) Thẻ là lưới con (display:grid, cột tự sinh auto) nên cột nở theo chữ không ngắt – nhãn "Chưa đặt hạn mức" + đệm phải 86 của dòng
    có nút lên / xuống, nhãn "Luôn dùng sau gói" cạnh tên thẻ → `.dong`, `.ttd-khoa`, `.than-goi`, `.kv` của thẻ Khóa API vượt mép 25 px.
(2) Nút "Chuyển sang mã dài hạn" (nowrap, rộng 207) trong khối mã dài hạn lùi 40 → vượt mép thẻ Claude 44 px (có từ 64c4777).
(3) Đầu thẻ: khối tên flex 1 1 0 → tên "ChatGPT · Codex" (có &nbsp;) đè nhãn "Ưu tiên n".
Bài đọc luật CSS của index.html và chữ nút ở app.js (không cần máy chủ); đo thật ở ca M23 khổ 1024 (kiemthu/giaodien, maythu_ci).
"""
import re
import unittest
from pathlib import Path

from kiemthu.ban0101.test_baihoc_0100 import quy_tac

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"
LUOI_1440 = 1114   # bề rộng lưới 03 thẻ đo ở khổ 1440 (M23): giữ đầu thẻ 01 hàng như bản vẽ
CAN_1HANG = 1010   # đo ở 1440: tay nắm 8 + logo 40 + tên "ChatGPT · Codex" 139 + nhãn "Ưu tiên 3" 71 + 03 khe 10 = 288 → thẻ 326 → lưới 1010


def khoi_container(html, dau):
    """Thân 01 khối @container một dòng `dau{ ... }}` (luật lồng 01 tầng)."""
    i = html.index(dau)
    return html[i:html.index("}}", i) + 2]


class KiemTran1024(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (GD / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        cls.js = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        cls.qt = quy_tac(cls.html)

    def luat(self, chon):
        return " ".join(b for s, b in self.qt if s == chon)

    def test_cot_the_khong_no_theo_chu(self):   # (1) cột lưới con không nở theo min-content → thẻ Khóa API không vượt mép
        self.assertIn("grid-template-columns:minmax(0,1fr)", self.luat("#p13 .goi3>.the.o-goi"))
        self.assertIn("grid-template-rows:subgrid", self.luat("#p13 .goi3>.the.o-goi"))   # giữ lưới con P5 (cao bằng nhau)
        self.assertNotIn("container", self.luat("#p13 .goi3>.the.o-goi"))   # thẻ có container-type thì mất lưới con

    def test_dau_the_hai_hang_khi_luoi_hep(self):   # (3) lưới hẹp: hàng 1 logo + nhãn mép phải, hàng 2 tên rộng hết thẻ – 03 thẻ cùng kiểu
        self.assertIn("container:ttd / inline-size", self.luat("#p13 #ds-nguonai"))
        m = re.search(r"@container ttd \(width < (\d+)px\)\{", self.html)
        self.assertIsNotNone(m, "thiếu truy vấn bề rộng lưới 03 thẻ")
        nguong = int(m.group(1))
        self.assertGreaterEqual(nguong, CAN_1HANG)   # dưới ngưỡng đo được mà vẫn 01 hàng → tên đè nhãn
        self.assertLess(nguong, LUOI_1440)           # khổ 1440 giữ đầu thẻ 01 hàng
        k = khoi_container(self.html, m.group(0))
        f1 = re.search(r"#app:not\(\.mb\) #p13 \.o-goi>\.dong:has\(>\.ttd-uu,>\.ttd-khoa\)>\.f1\{([^{}]*)\}", k)
        self.assertIsNotNone(f1, k)
        self.assertIn("order:3", f1.group(1))
        self.assertIn("flex:1 0 100%", f1.group(1))
        dong = self.luat("#app:not(.mb) #p13 .o-goi>.dong:has(>.ttd-uu,>.ttd-khoa)")
        self.assertIn("flex-wrap:wrap", dong)
        self.assertIn("flex-basis:auto", self.luat("#app:not(.mb) #p13 .o-goi>.dong:has(>.ttd-uu,>.ttd-khoa)>.f1"))   # dự phòng: nhãn xuống hàng, không đè tên
        self.assertIn("margin-left:auto", self.luat("#app:not(.mb) #p13 .o-goi>.dong>.ttd-uu"))   # nhãn "Ưu tiên n" mép phải như 1440
        self.assertIn("margin-left:auto", self.luat("#p13 .ttd-khoa"))

    def test_nut_ma_daihan_xuong_dong_o_than_hep(self):   # (2) nút rộng 207 > 144: chữ xuống 02 dòng, giữ cụm "mã dài hạn"
        k = khoi_container(self.html, "@container (width < 392px){#app:not(.mb) #p13 .md-khoi .btn{")
        for x in ("max-width:100%", "white-space:normal", "height:auto", "min-height:32px", "text-wrap:balance"):
            self.assertIn(x, k)
        self.assertIn("'Chuyển sang ' + CHU_MDH.toLowerCase().replace(/ /g, '&nbsp;')", self.js)   # chữ không đổi, cụm giữ &nbsp;

    def test_khong_vach_trai_khong_mau_moi(self):   # QĐ575; nền chỉ màu có sẵn
        i = self.html.index("/* 0.11.0 P20 – sửa tràn khổ 1024")
        k = self.html[i:self.html.index("/* 0.11.0 P7", i)]
        k = re.sub(r"/\*.*?\*/", "", k, flags=re.S)
        self.assertNotRegex(k, r"border-left|box-shadow|background|#[0-9A-Fa-f]{3,6}\b")


if __name__ == "__main__":
    unittest.main()
