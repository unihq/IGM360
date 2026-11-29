"""Bài kiểm 0.11.0 P7 – G12 (viết cùng P7, phiếu dựng mục 4): lớp CSS của màn 27 không trùng tên lớp đang có.

`.dn` là lớp trang đăng nhập (index.html `.dn{display:flex;min-height:820px}`, `<section id="s01" class="dn">`); bản bấm thử màn 27
dùng `dn` cho nhãn dòng lỗi → chép sang mã thì 01 tên lớp 02 nghĩa (cùng kiểu lỗi `.tb-dong` 0.10.0). CDO 5.401: MỌI lớp riêng của
thân màn 27 mang tiền tố `kn-` (dòng lỗi `kn-dong-loi`), trừ lớp dùng chung có chủ ý (danh sách + lý do dưới).
"""
import re
import unittest

from kiemthu.ban0101.test_baihoc_0100 import quy_tac
from kiemthu.ban0110.kn_node import CO_NODE, doc, khoi_kn, ve_tat_ca
from kiemthu.ban0110.test_baihoc_0101 import html_dn_ngoai, js_dn

# Lớp dùng chung có chủ ý trong khối #p27 / hàm vẽ màn 27: {lớp: lý do}
DUNG_CHUNG = {
    "trang": "khung trang chung (ve() bật / tắt theo S.trang)",
    "dau-trang": "đầu trang chung (datDauMan đưa vào #dau-man, cao 56 – QĐ671 (4))",
    "ico-tron": "ô icon đầu trang chung", "f1": "giãn chung", "t20": "cỡ chữ tiêu đề chung", "b7": "đậm chung",
    "phu": "màu chữ phụ chung", "t13": "cỡ chữ dòng phụ chung",
    "the": "khối thẻ chung (viền, bo, bóng tĩnh – AGENTS giaodien 0.9.0)",
    "btn": "nút chung", "btn-chinh": "nút chính chung", "btn-phu": "nút phụ chung",
    "nut-ico": "nút icon chung", "hb-dong": "nút ✕ \"Đóng\" chung của hộp báo nhanh (QĐ667, Quychuan 5.10; T2-07 (h))",
    "lucide": "icon Lucide (icon.js)",
    # 0.11.0 P12 (PD40, PD107 – CDO 5.428, phiếu dựng P21 "trừ lớp dùng chung có chủ ý .so-truoc-sau"): thêm ở phần chuẩn bị
    "so-truoc-sau": "mẫu so trước / sau dùng chung mọi màn (QĐ646, Quychuan 5.21; P21 PD107 dùng lại)",
    "chu-an": "chữ ẩn cho trình đọc màn hình (WCAG 1.4.1 – nhãn \"đã thêm\" / \"đã bỏ\", PD40), dùng chung",
}


def lop_html(h):
    """Lớp trong class="…" (HTML hoặc chuỗi mã JS); mẩu ghép động trong mã (' + (a ? ' x' : '') + ') bỏ – các trạng thái vẽ ra đã gồm."""
    return {x for c in re.findall(r'class=\\?"([^"\\]*)', h) for x in c.split() if re.fullmatch(r"[a-z][\w-]*", x)}


def hop_le(x):
    return x.startswith("kn-") or x in DUNG_CHUNG or x.startswith("lucide-")


class KiemG12Man27(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html, cls.js = doc("index.html"), doc("app.js")
        i = cls.html.index('<div class="trang" id="p27" hidden>')
        cls.p27 = cls.html[i:cls.html.index('<div class="trang" id="p15"', i)]
        cls.kn = khoi_kn(cls.js)

    def test_g12_man27_khong_dung_dn(self):
        self.assertEqual(html_dn_ngoai(self.p27), [])
        self.assertNotRegex(self.p27, r'class="[^"]*\bdn\b')
        self.assertEqual(js_dn(self.kn), [])
        self.assertIn("kn-dong-loi", self.kn)
        css = [c for c, _ in quy_tac(self.html) if "#p27" in c]
        self.assertTrue(css)
        self.assertFalse([c for c in css if re.search(r"\.dn(?![\w-])", c)])

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_g12_man27_tien_to_kn(self):
        lop = lop_html(self.p27) | lop_html(self.kn)
        for h in ve_tat_ca(self.js).values():
            lop |= lop_html(h)
        self.assertEqual(sorted(x for x in lop if not hop_le(x)), [])
        self.assertTrue({"kn-khoi", "kn-hang", "kn-dong-loi", "kn-chan"} <= lop)
        # luật CSS có #p27: lớp được chọn chỉ là kn- hoặc lớp dùng chung (các khối khung #app, .mb, .cuon-trong đứng trước #p27)
        for c, _ in quy_tac(self.html):
            if "#p27" not in c:
                continue
            sau = c[c.index("#p27"):]
            with self.subTest(bo_chon=c):
                self.assertEqual([x for x in re.findall(r"\.([\w-]+)", sau) if not hop_le(x)], [])


if __name__ == "__main__":
    unittest.main()
