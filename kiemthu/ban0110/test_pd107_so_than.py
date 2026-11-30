"""Bài kiểm 0.11.0 P21 – T4-05 (PD107; QĐ711 (1), QĐ646; QA F2): so trước / sau CẢ thân ≤ 12.000 ký tự + 03 trường đầu tệp
bằng `difflib` (thư viện chuẩn) – DÙNG LẠI hàm so của PD40 (`quytac.xem_truoc` → `so_truoc_sau`), 0 hàm so thứ 02; giao diện
thoát chữ (`esc`) TRƯỚC khi bọc `<ins>` / `<del>` + nhãn ẩn (`knSeg` của màn 27).
"""
import re
import unittest

from kiemthu.ban0110.khung_p12 import CO_NODE, chay_kn, js_json
from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.test_pd106_luu_kynang import NenLuu, khoi
from maychu.hethong.mohinh import kynang, quytac

DONG = [f"Bước {i:05d} của thân dài." for i in range(1, 500)]


def than(doi=()) -> str:
    ds = list(DONG)
    for i, chu in doi:   # dòng thay CÙNG độ dài dòng gốc → phần cắt ở 12.000 ký tự giữ nguyên, chỉ đúng các dòng đổi khác
        ds[i] = (chu + "." * len(ds[i]))[:len(ds[i])]
    return ("# Soạn thử\n\n" + "\n".join(ds))[:11_999] + "\n"   # đúng 12.000 ký tự, giữ xuống dòng cuối (dòng đóng khối riêng)


class KiemPD107(NenLuu):
    def so_than(self, ma_dx) -> dict:
        d = kynang.xem_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        return d, next(h for h in d["so"] if h["truong"] == quytac.THAN)

    def test_pd107_so_than_ba_dong(self):
        self.assertEqual(len(than()), 12_000)
        self.tai(ma="soan-thu", ten="Soạn thử", than=than())
        ht, ma_dx = self.de_xuat(khoi(than=than([(10, "Dòng mười đã đổi."), (200, "Dòng hai trăm đã đổi."),
                                                 (400, "Dòng bốn trăm <script>x</script> đã đổi.")])))
        d, h = self.so_than(ma_dx)
        self.assertEqual(sum(1 for k, _ in h["sau"] if k == "+"), 3)                  # đúng 03 khối thêm
        self.assertEqual(sum(1 for k, _ in h["truoc"] if k == "-"), 3)                # đúng 03 khối bỏ
        self.assertFalse(d["than_giu"])
        self.assertEqual([x["truong"] for x in d["so"]], [quytac.THAN])               # 03 trường đầu tệp giữ nguyên → không có hàng

    def test_pd107_so_than_giong_het(self):
        self.tai(ma="soan-thu", ten="Soạn thử", mota="Mô tả cũ.", than=than())
        ht, ma_dx = self.de_xuat(khoi(than=than(), mota="Mô tả mới."))
        d = kynang.xem_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertTrue(d["than_giu"])                                                # thân giống hệt → 0 khối thân
        self.assertEqual([x["truong"] for x in d["so"]], ["mota"])                    # chỉ trường đổi

    def test_pd107_man27_giu_cach_cu(self):
        # `tach_khoi` chỉ đường Trò chuyện bật; mặc định (màn 27, bản vẽ đã duyệt) giữ cách gộp cũ của PD40
        a = "\n".join(["x1", "y", "x2", "y", "x3"])
        b = "\n".join(["z1", "y", "z2", "y", "z3"])
        cu = quytac.so_truoc_sau(a, b, theo_dong=True)
        self.assertEqual(cu["sau"], [["+", "z1\nz2\nz3"]])
        moi = quytac.so_truoc_sau(a, b, theo_dong=True, tach_khoi=True)
        self.assertEqual(moi["sau"], [["+", "z1"], ["=", "\n"], ["+", "z2"], ["=", "\n"], ["+", "z3"]])
        self.assertEqual(moi["truoc"], [["-", "x1"], ["=", "\n"], ["-", "x2"], ["=", "\n"], ["-", "x3"]])

    def test_pd107_dung_lai_ham_pd40(self):
        # 0 hàm so thứ 02: P21 gọi `quytac.xem_truoc` (PD40); `kynang.py` không gọi difflib
        src = (kynang.__file__ and open(kynang.__file__, encoding="utf-8").read())
        self.assertNotIn("difflib", src)
        self.assertIn("quytac.xem_truoc(", src[src.index("def xem_de_xuat_trochuyen"):])


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemPD107F2(unittest.TestCase):
    def test_pd107_so_than_thoat_chu(self):
        # F2: chữ AI là dữ liệu – `<script>` trong dòng đổi ra `&lt;script&gt;` NẰM TRONG `<ins>`, kèm nhãn ẩn
        h = quytac.so_truoc_sau("Dòng cũ.", "Dòng <script>x</script> mới.", theo_dong=True)
        ins = chay_kn(f"console.log(JSON.stringify(knSeg({js_json(h['sau'])})));")
        dele = chay_kn(f"console.log(JSON.stringify(knSeg({js_json(h['truoc'])})));")
        self.assertNotIn("<script>", ins)
        m = re.search(r"<ins>(.*?)</ins>", ins)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", m.group(1))
        self.assertIn('<span class="chu-an">', m.group(1))                            # nhãn ẩn "đã thêm"
        self.assertRegex(dele, r'<del><span class="chu-an">[^<]+</span>Dòng cũ\.</del>')
