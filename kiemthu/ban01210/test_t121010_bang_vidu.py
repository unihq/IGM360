"""T1210-10 (QĐ1075, QĐ1089): bảng ví dụ dưới câu "ghi nhiều hàng" hiện đủ hàng của ngày đã hiện; ngày chưa hiện thì nêu rõ.

Tệp giả → máy chủ đọc → màn vẽ bằng app.js thật. 0 AI, 0 mạng, tên giả, số giả."""
import re
import unittest
from pathlib import Path

from kiemthu.ban0129 import test_t129m4_man04 as man04
from kiemthu.ban0129.test_t129h3_chepso import TD, NenChep


class KiemBangViDu(NenChep):
    chon, xem, chu_ = man04.KiemHangBo.chon, man04.KiemHangBo.xem, man04.KiemHangBo.chu_

    def bang_(self, *ngay, gon=False):
        """`ngay` = (ngày trong tháng 12, shop, số hàng) → (các hàng của bảng ví dụ, câu dưới bảng)."""
        hang, gia = [TD], 100
        for n, shop, so in ngay:
            for _ in range(so):
                hang.append([f"2026-12-{n:02d}", shop, gia, 1])
                gia += 1
        x = self.xem(("T", hang, {}))
        self.assertEqual([(q["ma"], q["ly"]) for q in x["cau"]], [("CH16", "hang")])
        t = self.chu_(x, gon).split("\n")
        return [d for d in t if re.match(r"\d+ \| \d\d/12 \|", d)], next((d for d in t if d.startswith("Chưa hiện")), None), t

    def test_ngay_da_hien_thi_du_hang(self):
        for ngay in (((15, "Shop A", 3), (16, "Shop A", 3)), ((15, "Shop A", 2), (16, "Shop A", 2), (17, "Shop A", 2)), ((15, "Shop A", 12),)):
            for gon in (False, True):
                with self.subTest(ngay, gon=gon):
                    hang, cau, _ = self.bang_(*ngay, gon=gon)
                    self.assertEqual((len(hang), cau), (sum(x[2] for x in ngay), None))
        hang, *_ = self.bang_((15, "Shop A", 12))
        self.assertEqual((hang[0], hang[-1]), ("2 | 15/12 | 100,00 | 1", "13 | 15/12 | 111,00 | 1"))

    def test_neu_ro_ngay_chua_hien(self):
        A = "Shop A"
        hang, cau, _ = self.bang_((1, A, 2), (2, A, 2), (3, A, 2), (4, A, 3), (5, A, 3))
        self.assertEqual((len(hang), cau), (6, "Chưa hiện 06 hàng của 02 ngày: 04/12, 05/12."))
        ba = [(n, A, 2) for n in range(1, 7)]
        self.assertEqual(self.bang_(*ba)[1], "Chưa hiện 06 hàng của 03 ngày: 04/12, 05/12, 06/12.")
        hang, cau, _ = self.bang_(*[(n, A, 2) for n in (1, 2, 3)], (4, A, 4), *[(n, A, 2) for n in range(5, 10)])
        self.assertEqual((len(hang), cau), (6, "Chưa hiện 14 hàng của 06 ngày: 04/12, 05/12, 06/12 và 03 ngày khác."))

    def test_nhieu_shop(self):
        """Ngày chưa hiện thuộc shop khác vẫn nêu tên shop, câu hỏi nói đúng số shop."""
        A, B = "Shop A", "Shop B"
        hang, cau, t = self.bang_((1, A, 2), (2, A, 2), (3, A, 2), (4, A, 3), (5, B, 3))
        self.assertEqual((len(hang), cau), (6, "Chưa hiện 06 hàng của 02 ngày: Shop A 04/12, Shop B 05/12."))
        self.assertTrue(any(d.startswith("02 shop có 05 ngày") for d in t), t)
        self.assertEqual(hang[0], "2 | 01/12 | Shop A | 100,00 | 1")

    def test_cau_trung_bang_giu_nhu_cu(self):
        a = [[f"2026-12-{n:02d}", "Shop A", 100 + n, 1] for n in range(1, 8)]
        x = self.xem(("A", [TD, *a], {}), ("B", [TD, *a[:6], [a[6][0], "Shop A", 999, 1]], {}))
        self.assertEqual([(q["ma"], q["ly"], len(q["dulieu"]["dong_mau"])) for q in x["cau"]], [("CH16", "bang", 5)])
        self.assertNotIn("Chưa hiện", self.chu_(x))


class KiemKhe(unittest.TestCase):
    def test_khe_rieng_cho_cau_moi(self):
        """Khe 08 chỉ đặt cho câu nêu ngày chưa hiện; câu "AI gợi ý lấy…" cũng đứng ngay sau bảng, giữ khe đã duyệt."""
        goc = Path(__file__).resolve().parents[2] / "maychu/web/giaodien"
        css, js = ((goc / t).read_text(encoding="utf-8") for t in ("index.html", "app.js"))
        self.assertIn(".cna-gy.ch{margin-top:0}", css)
        self.assertNotIn("+.cna-gy{", css)
        self.assertEqual(js.count('class="cna-gy ch"'), 1)
        self.assertIn('class="cna-gy ch"', js[js.index("const cnaChuaHien = "):].split("\n")[0])


class KiemONgay(KiemBangViDu):
    """QĐ1118: từ 02 shop trên điện thoại, ngày ở bảng ví dụ nằm trọn 01 dòng; từ 430 trở lên giữ như cũ."""
    test_ngay_da_hien_thi_du_hang = test_neu_ro_ngay_chua_hien = test_nhieu_shop = test_cau_trung_bang_giu_nhu_cu = None

    def test_o_ngay_du_rong(self):
        css = (Path(__file__).resolve().parents[2] / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        luat = "@media(max-width:429px){.mb .cna .cna-bg.ml td.tr:nth-child(2){min-width:50px;box-sizing:border-box}}"
        self.assertEqual(css.count(luat), 1)
        self.assertGreater(css.index(luat), css.index(".cna .cna-bg.ml td.tr{white-space:normal;overflow-wrap:anywhere}"))
        x = self.xem(("T", [TD, *([f"2026-12-{n:02d}", s, 100 + k, 1] for n, s in ((1, "Shop A"), (2, "Shop B")) for k in range(2))], {}))
        bang = re.search(r'<table class="([^"]*)".*?<tbody>(.*?)</tbody>', man04.ve(x, True), re.S)
        self.assertIn("ml", bang[1].split())
        for hang in re.findall(r"<tr[^>]*>(.*?)</tr>", bang[2], re.S):          # luật nhắm đúng ô thứ hai = ô ngày
            o = re.findall(r'<td([^>]*)>(.*?)</td>', hang, re.S)[1]
            self.assertRegex(o[1], r"\d\d/12")
            self.assertRegex(o[0], r'class="[^"]*\btr\b')


class KiemKhungCuon(KiemBangViDu):
    """Bảng dài cuộn trong khung riêng (QĐ1113, QĐ317): đủ hàng ở trong khung, câu "Chưa hiện…" và các nút ở ngoài."""
    test_ngay_da_hien_thi_du_hang = test_neu_ro_ngay_chua_hien = test_nhieu_shop = test_cau_trung_bang_giu_nhu_cu = None

    def test_cau_va_nut_ngoai_khung(self):
        hang = [TD, *([f"2026-12-{n:02d}", "Shop A" if n % 2 else "Shop B", 100 + k, 1] for n in range(1, 6) for k in range(400))]
        x = self.xem(("T", hang, {}))
        for gon in (False, True):
            h = man04.ve(x, gon)
            khung = re.search(r'<div class="cna-cuon" data-cna-cuon="([^"]+)">(<table.*?</table>)</div>(.*)', h, re.S)
            self.assertEqual(khung[1], x["cau"][0]["id"])
            self.assertEqual(khung[2].split("<tbody>")[1].count("<tr>"), 1200, "đủ hàng, không cắt")
            self.assertLess(khung[3].index("Chưa hiện"), khung[3].index("<button"))

    def test_ve_lai_giu_cho_cuon(self):
        kq = man04.ve({}, viec="""const lop = new Set(), e = {dataset: {cnaCuon: 'C1'}, scrollTop: 0, scrollHeight: 900, clientHeight: 280, classList: {toggle: (l, b) => b ? lop.add(l) : lop.delete(l)}};
const ra = [], p = {querySelectorAll: () => [e]}; cnaCuon(p, {C1: 200}); ra.push([e.scrollTop, lop.has('mep-d')]); e.scrollTop = 620; e.onscroll(); ra.push([e.scrollTop, lop.has('mep-d')]);
cnaCuon(p, {}); ra.push([e.scrollTop, lop.has('mep-d')]); console.log(JSON.stringify(ra));""")
        self.assertEqual(kq, [[200, True], [620, False], [0, True]])
