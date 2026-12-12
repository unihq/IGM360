"""Bài kiểm QĐ855 (anh: "Theo anh nên dùng thống nhất là Cuộc trò chuyện"): chữ hiện trên màn không còn "hội thoại" – app.js
(chuỗi ngoài chú thích), index.html (ngoài chú thích), chữ máy chủ hiện màn (trang chia sẻ, câu lượt đã xong). Chữ chỉ gửi AI
(goiy, lichsu, hoc) giữ nguyên. Kèm 05 mã chữ 0.12.4 CDO rà lại (CPO tự áp): T7-01, T7-10, T7-05, T8-29,
T1-25. 0 mạng, 0 CLI.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

from maychu.hethong.mohinh import chiase
from maychu.web import api

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"


def chuoi_js(s: str) -> list[str]:
    """Các chuỗi '…', "…", `…` của mã JS, tách theo từng dòng (lệch trạng thái không lan sang dòng sau), bỏ chú thích // và
    /* */ ngoài chuỗi. Chuỗi trong app.js không vắt qua dòng."""
    ra = []
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    for dong in s.split("\n"):
        i, n = 0, len(dong)
        while i < n:
            c = dong[i]
            if dong.startswith("//", i):
                break
            if c in "'\"`":
                j = i + 1
                while j < n and dong[j] != c:
                    j += 2 if dong[j] == "\\" else 1
                ra.append(dong[i + 1:j]); i = j + 1
            else:
                i += 1
    return ra

CUM = "(typeof giuCumTC === 'function' ? giuCumTC : String)"

class KiemQd855(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (GD / "app.js").read_text(encoding="utf-8")
        cls.html = (GD / "index.html").read_text(encoding="utf-8")
        cls.chuoi = chuoi_js(cls.app)

    def test_app_khong_con_hoi_thoai(self):
        self.assertIn("Tìm cuộc trò chuyện cũ", self.chuoi)   # bộ tách chuỗi đọc đúng
        self.assertEqual([c[:60] for c in self.chuoi if "hội thoại" in c.lower()], [])

    def test_html_khong_con_hoi_thoai(self):
        h = re.sub(r"/\*.*?\*/|<!--.*?-->", "", self.html, flags=re.S)
        self.assertNotIn("hội thoại", h.lower())
        self.assertIn('placeholder="Tìm cuộc trò chuyện cũ"', self.html)

    def test_chu_may_chu(self):
        self.assertFalse([v for v in chiase.CHU.values() if isinstance(v, str) and "hội thoại" in v.lower()])
        self.assertEqual(chiase.CHU["chiase"], "Cuộc trò chuyện được chia sẻ")
        self.assertIn("mở lại cuộc trò chuyện để xem", api.CHU_LUOT_HET)

    def test_chu_moi(self):
        for c in ("Tìm cuộc trò chuyện", "Link chia sẻ cuộc trò chuyện", "Tự tóm cuộc trò chuyện dài",
                  "Đã lấy lại cuộc trò chuyện.", "Đã lưu trữ cuộc trò chuyện.", "Đã đưa cuộc trò chuyện trở lại danh sách.",
                  "Chưa có cuộc trò chuyện đã xóa", "Chưa có cuộc trò chuyện lưu trữ", "Đã xóa vĩnh viễn cuộc trò chuyện.",
                  "Quét bằng camera điện thoại để mở cuộc trò chuyện."):
            self.assertIn(c, self.app)

    # QĐ857: ô lọc đầu danh sách và mục bỏ lọc trong danh sách mở ra ghi "Tất cả"
    def test_o_loc_qd857(self):
        a = self.app
        self.assertIn("'2': [\"Tất cả\", \"Tìm cuộc trò chuyện cũ\", \"Tạo thư mục\"],", a)
        self.assertNotIn("Tất cả cuộc trò chuyện", a)
        self.assertNotIn("Tất cả cuộc trò chuyện", self.html)
        self.assertIn("esc((P14.nhom && p14TenNhom(P14.nhom)) || CHU_TC['2'][0])", a)
        self.assertIn("muc('', 'messages-square', CHU_TC['2'][0])", a)

    # CDO rà lại, CPO tự áp: T7-01, T7-10 (file gọi là tệp), T8-29 (QĐ139), T7-05, T1-25 (câu lỗi kèm cách sửa)
    def test_05_ma_chu(self):
        a = self.app
        self.assertIn("tim: 'Tìm tệp…', timRong: 'Không có tệp nào tên khớp \"{q}\".', timRongNd: 'Không có tệp nào chứa \"{q}\".'", a)
        self.assertNotIn("ghi chú nào", a)
        self.assertIn("{Gọi} sửa hoặc gỡ mục ở mục Tệp tin.", a)
        self.assertNotIn("ở màn Tệp tin", a)
        self.assertIn("'Đã có \"{tên}\" trong thư mục này. {Gọi} đặt tên khác.'", a)
        self.assertEqual(a.count("bnD(CHU_BN.tenTrung(), {'tên': ten})"), 2)
        self.assertNotIn("CHU_BN.tenTrung,", a)
        self.assertIn("'Không hoàn tác được vì sổ đã có thay đổi mới hơn. {Gọi} sửa hoặc gỡ mục trực tiếp.'", a)


    # CDO SOAT-QD855 (2)–(4): cụm "cuộc trò chuyện" không ngắt giữa dòng ở hộp báo (mọi câu qua bao()), công tắc N07, chú thích QR
    def test_cum_khong_ngat(self):
        a = self.app
        self.assertIn("e.querySelector('span').textContent = " + CUM + "(t);", a)
        self.assertIn("esc(" + CUM + "(C.N07))", a)
        self.assertIn("esc(" + CUM + "(CHU_P13.N07))", a)
        self.assertIn("esc(" + CUM + "(CHU_P15.qrGiai))", a)
        i = a.index("function giuCumTC(s)"); ham = a[i:a.index("\n", i)]
        ma = ham + "\nconsole.log(JSON.stringify([giuCumTC('Tự tóm cuộc trò chuyện dài'), giuCumTC('Cuộc trò chuyện được chia sẻ'),"
        ma += " giuCumTC('Tìm tệp…')]));"
        ra = json.loads(subprocess.run(["node", "-e", ma], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
        self.assertEqual(ra, ["Tự tóm cuộc\u00a0trò\u00a0chuyện dài", "Cuộc\u00a0trò\u00a0chuyện được chia sẻ", "Tìm tệp…"])

if __name__ == "__main__":
    unittest.main()
