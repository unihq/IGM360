"""Bài kiểm 0.12.1b T121b-06 – phần GIAO DIỆN ngăn kho (QĐ818 ngăn bên phải trong Trò chuyện, QĐ819 K01–K20; QĐ575; QĐ681 điểm 4).

Bài tĩnh đọc `app.js` / `index.html` (0 mạng, 0 trình duyệt): đủ chữ K01–K20, mọi nút `data-khn-*` có nơi xử lý, khối CSS
ngăn kho không dùng vạch màu mép trái (QĐ575), và lỗi đã gặp khi đo (tên tệp dài không dấu cách đẩy hộp gỡ cuộn ngang, đè nút
Đóng – M9) có luật chặn.
"""
import re
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


def khoi(chu: str, mo: str, dong: str) -> str:
    a, b = chu.index(mo), chu.index(dong)
    return chu[a:b]


class KiemNganKho(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = khoi((GD / "app.js").read_text(encoding="utf-8"), "// <KHO>", "// </KHO>")
        cls.css = khoi((GD / "index.html").read_text(encoding="utf-8"), "/* <KHO>", "</KHO> */")

    def test_du_chu_qd819(self):
        chu = khoi(self.js, "const CHU_KHN = {", "};")
        for k in ["K%02d" % i for i in range(1, 21) if i not in (7, 11, 14)] + ["K07pdf", "K07xls", "K07doc", "K11a", "K11b", "K14a", "K14b"]:
            self.assertRegex(chu, r"\b%s: '" % k, k)
        self.assertIn("K12: 'Gỡ {tên} khỏi kho?'", chu)

    def test_moi_nut_co_noi_xu_ly(self):
        phat = set(re.findall(r"data-khn-([a-z]+)", self.js)) - {"id"}                # data-khn-id chỉ mang mã, không phải nút
        bat = set(re.findall(r"\[data-khn-([a-z]+)\]", self.js))
        self.assertEqual(phat - bat, set())

    def test_khong_vach_mau_mep_trai(self):                                            # QĐ575: cấm vạch màu đánh dấu mục / khối báo
        for v in re.findall(r"border-left\s*:\s*([^;}]*)", self.css):                     # chỉ cho đường kẻ ngăn 1 px màu kẻ trung tính, hoặc 0
            self.assertRegex(v.strip(), r"^(0|1px solid var\(--(ke|vien)\))$", v)
        self.assertNotRegex(self.css, r"box-shadow\s*:\s*inset\s+\d")

    def test_moc_khong_nuot_loi_goi_cu(self):                                          # QA LOI-KB6-01: móc chèn đẩy p14HenDoc vào chú thích
        dong = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        ma = [d.split("//", 1)[0] for d in dong]                                     # phần mã trước chú thích cuối dòng
        self.assertGreaterEqual(sum("p14HenDoc(id)" in m for m in ma), 1)             # P14 PD50: tự đọc sau 400 ms vẫn chạy
        self.assertTrue(any("khnChip(d.nhom_id)" in m for m in ma))
        for d in dong:                                                                # chú thích "// T121b-06 …" không được nối thêm mã
            if "// T121b-06" in d:
                self.assertNotRegex(d.split("// T121b-06", 1)[1], r"\bif \(|\w\([^)]*\);", d)

    def test_hop_go_ten_dai_xuong_dong(self):                                          # M9 – lỗi đo 11/12/2026 (390 / 1024)
        self.assertIn("#h-khngo .hop-dau b{min-width:0;overflow-wrap:anywhere}", self.css)

    def test_menu_dien_thoai_thang_nut(self):                                         # CDO L1 (QĐ678): không trải cả khổ như .mb .tha
        self.assertIn(".mb #tha-khn{left:auto;right:auto;width:240px}", self.css)
        self.assertIn("const khnTenNgat = t => esc(t).replace(/_/g, '_<wbr>')", self.js)   # hộp gỡ / khôi phục: tên dài ngắt ở dấu gạch (CDO góp ý)
        self.assertIn("{'tên': khnTenNgat(x.ten)}", self.js)

    def test_khoi_phuc_m12(self):                                                         # QĐ817 dòng T121b-06; bản vẽ M12 CDO – chữ QĐ822
        for chu in ("cu: 'Bản cũ'", "cuThay: 'Đã thay · {ngày}'", "cuGo: 'Đã gỡ · {ngày}'", "kp: 'Khôi phục'", "kpHoi: 'Khôi phục {tên}?'",
                    "kpThan: 'Tải lại tệp gốc từ Google Drive và đọc lại.'", "kpThan2: '{tên} chuyển vào mục Bản cũ.'",
                    "cuGoiy: 'Khôi phục là tải lại tệp gốc từ Google Drive rồi đọc lại.'"):
            self.assertIn(chu, self.js)
        self.assertIn("// M12 Khôi phục (QĐ817 dòng T121b-06; bản vẽ CDO điểm T4) – chữ QĐ822 #2–#9", self.js)
        self.assertNotIn("// TẠM – M12 Khôi phục", self.js)                                   # QĐ822: bỏ dấu TẠM
        self.assertIn("(KHN.soCu && (KHN.drive || {noi: true}).noi ? '<button type=\"button\" class=\"khn-culoi\" data-khn-culoi>'", self.js)   # ẩn khi 00 / Drive chưa nối (QĐ812)
        self.assertIn("khnDuong(ma, '/cu')", self.js)
        self.assertIn("'/khoiphuc'", self.js)
        self.assertIn("(x.ban_hien ? ' ' + khnD(khnC(CHU_KHN.kpThan2)", self.js)       # bản đã gỡ: bỏ câu 2
        self.assertIn(".mb .khn-culoi{height:44px}", self.css)

    def test_dong_tai_lieu_dien_thoai_44(self):                                         # QA G4: .khn-ct là nút khi dòng có ghi chú
        self.assertIn(".mb .khn-ct{min-height:44px}", self.css)

    def test_o_tim_va_nut_dien_thoai_44(self):                                         # AGENTS.md giao diện: điện thoại ≥ 44 px
        self.assertRegex(self.css, r"\.mb \.khn[^{]*\{[^}]*(min-height|height)\s*:\s*44px")


if __name__ == "__main__":
    unittest.main()
