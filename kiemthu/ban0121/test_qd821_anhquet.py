"""Bài kiểm 0.12.1b QĐ821 – PDF có trang ảnh quét trong ngăn kho (anh "Chọn A" ảnh 509; ảnh CDO 04_Sosanh_Anhquet cột A).

- Dòng trạng thái: biểu tượng vàng như "Chỉ đọc một phần" (circle-alert, --xem) + "Đã đọc · {n}/{tổng} trang · {ngày}".
- Câu QĐ699 "{tên}: trang {trang} là ảnh quét, chưa đọc được chữ." luôn hiện ngay dưới (khuôn dòng giải thích có sẵn .khn-ghi).
- PDF toàn ảnh quét: "Đã đọc · 00/01 trang" + câu QĐ699. Tệp đọc đủ giữ K07 dấu tích xanh.
Chạy hàm thật của app.js bằng node (0 mạng, 0 trình duyệt).
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


def doan(js: str, mo: str, dong: str) -> str:
    a = js.index(mo)
    return js[a:js.index(dong, a) + len(dong)]


@unittest.skipUnless(shutil.which("node"), "máy không có node")
class KiemAnhQuet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        cls.ma = "\n".join([
            "const esc = s => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;');",
            "const icoMau = (i, m) => '[' + m + ']'; const ICON = {ellipsis: 'e'}; const CHU_P14B = {them: 'Thêm'};",
            doan(js, "const hai = ", ";\n"),
            doan(js, "const CHU_KHN = {", "};"),
            doan(js, "const KHN_CUM = [", "];"),
            "const KHN = {moDong: null};",
            doan(js, "const khnNb = ", ";\n"), doan(js, "const khnD = ", ";\n"), doan(js, "const khnC = ", ";\n"),
            "const khnIc = (n, m) => '<i data-ic=\"' + n + '\" data-mau=\"' + m + '\"></i>';",
            doan(js, "function khnTt(x) {", "\n}"), doan(js, "const khnXls = ", ";\n"), doan(js, "const khnDai = ", "join(', '); };"), doan(js, "const khnTenNgat = ", ";"), doan(js, "const khnQuet = ", ";\n"),
            doan(js, "function khnHtmlDong(x) {", "\n}"),
        ])

    def chay(self, x: dict) -> dict:
        code = self.ma + "\nconst x = " + json.dumps(x, ensure_ascii=False) + ";\nprocess.stdout.write(JSON.stringify({tt: khnTt(x), html: khnHtmlDong(x)}));"
        r = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def pdf(self, n, quet, ten="Hoso_Thue_Q4.pdf"):
        return {"id": "01KC0000000000000000000000", "ten": ten, "duoi": "pdf", "tt": "xong", "ghichu": None, "ngay": "10/12/2026",
                "so_trang": n, "trang_quet": quet, "so_trang_tong": n + len(quet), "ban_cu": None}

    def test_mot_trang_quet(self):
        k = self.chay(self.pdf(4, [3]))
        self.assertEqual(k["tt"], ["circle-alert", "var(--xem)", "Đã đọc · 04/05 trang · 10/12/2026"])
        self.assertIn('<div class="khn-ghi">Hoso_Thue_Q4.pdf: trang 3 là ảnh quét, chưa đọc được chữ.</div>',
                      k["html"].replace(" ", " ").replace("<wbr>", ""))

    def test_nhieu_trang_quet(self):
        k = self.chay(self.pdf(3, [2, 5]))
        self.assertEqual(k["tt"][2], "Đã đọc · 03/05 trang · 10/12/2026")
        self.assertIn("trang 2, 5 là ảnh quét", k["html"].replace(" ", " "))

    def test_toan_anh_quet(self):
        k = self.chay(self.pdf(0, [1], "Phieu_Nhap_Kho.pdf"))
        self.assertEqual(k["tt"], ["circle-alert", "var(--xem)", "Đã đọc · 00/01 trang · 10/12/2026"])
        self.assertIn("Phieu_Nhap_Kho.pdf: trang 1 là ảnh quét, chưa đọc được chữ.", k["html"].replace(" ", " ").replace("<wbr>", ""))

    def test_doc_du_giu_k07(self):
        k = self.chay(self.pdf(42, []))
        self.assertEqual(k["tt"], ["circle-check", "var(--dat)", "Đã đọc · 42 trang · 10/12/2026"])
        self.assertNotIn("khn-ghi", k["html"])

    def test_ten_ngat_o_gach(self):   # CPO TIẾP-0122 (CDO góp ý 684f4ae): {tên} trong câu QĐ699 ngắt ở "_" như hộp Gỡ / Khôi phục
        k = self.chay(self.pdf(4, [3], "Bao_cao_tong_hop.pdf"))
        self.assertIn('<div class="khn-ghi">Bao_<wbr>cao_<wbr>tong_<wbr>hop.pdf: trang 3 là ảnh quét', k["html"].replace("\u00a0", " "))

    def test_ten_qua_esc(self):
        k = self.chay(self.pdf(1, [2], "<b>x</b>.pdf"))
        self.assertNotIn("<b>x</b>", k["html"])

    def test_ten_dai_khong_tran(self):   # QA LOI-KB16-01: tên tệp 94 ký tự không dấu cách tràn ngang ngăn 420 / tấm 390 (Quychuan 121)
        html = (GD / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"\.khn-ghi\{[^}]*overflow-wrap:anywhere")

    def test_chu_da_duyet(self):
        js = (GD / "app.js").read_text(encoding="utf-8")
        self.assertIn("K07quet: 'Đã đọc · {n}/{tổng} trang · {ngày}'", js)            # QĐ821
        self.assertIn("quet: '{tên}: trang {trang} là ảnh quét, chưa đọc được chữ.'", js)   # QĐ699


if __name__ == "__main__":
    unittest.main()
