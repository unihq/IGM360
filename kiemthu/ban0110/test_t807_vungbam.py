"""Bài kiểm 0.11.0 P17 T8-07 – lỗi QA L-T807-VUNGBAM (05/12/2026; CDO xác nhận; CPO giao sửa cùng commit NÊN "Gửi sau lượt này").

Lỗi: nút ">" nhận gợi ý nằm TRONG lớp gương `.gy-lop` (overflow:hidden, cao bằng ô nhập – phải cắt để cuộn trùng ô) → vùng chạm
`.gy-di::after` 24 × 24 / 44 × 44 bị cắt còn 24 × 20 (máy tính), 44 × 32 (390). Căn cứ: Quychuan dòng 450 (≥ 44 ở 390), WCAG 2.5.8 (≥ 24).
Sửa: ">" trong lớp gương chỉ còn là chữ (không bấm); vùng bấm là nút riêng `.gy-vung` đặt CẠNH lớp gương (không bị cắt), tâm trùng
tâm ">", 24 × 24 (máy tính) / 44 × 44 (.mb); ">" bị cuộn khuất khỏi ô → ẩn nút. Lớp gương giữ nguyên khung ô (không lộ chữ xám).
Số đo thật 03 khổ (elementFromPoint quét qua tâm ">"): bam_t807 của CTO, QA, CDO.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


def luat(html, chon):
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


class KiemVungBam(unittest.TestCase):
    def setUp(self):
        self.html = kn_node.doc("index.html")
        self.js = kn_node.doc("app.js")
        i = self.js.index("function gyVe() {")
        self.gyve = self.js[i:self.js.index("\nfunction gyNhan(", i)]
        i = self.js.index("function gyAn() {")
        self.gyan = self.js[i:self.js.index("\nfunction gyVe(", i)]

    def test_lop_guong_khong_chua_nut_bam(self):
        dung = re.search(r"l\.innerHTML = ([\s\S]*?);\n", self.gyve).group(1)
        self.assertNotIn("<button", dung)                                                  # ">" là chữ, không bấm trong lớp cắt
        self.assertIn('class="gy-di"', dung)
        self.assertIn("overflow:hidden", luat(self.html, ".gy-lop")[0])                     # lớp gương vẫn cắt theo khung ô

    def test_nut_vung_ngoai_lop_kich_thuoc(self):
        v = luat(self.html, ".gy-vung")
        self.assertTrue(v)
        for x in ("position:absolute", "width:24px", "height:24px", "pointer-events:auto"):
            self.assertIn(x, v[0])
        m = luat(self.html, ".mb .gy-vung")
        self.assertTrue(m and "width:44px" in m[0] and "height:44px" in m[0])
        self.assertFalse(luat(self.html, ".gy-di::after"))                                 # bỏ vùng giả bị cắt
        self.assertIn("k.insertBefore(v, l.nextSibling)", self.gyve)                        # cạnh lớp gương, không nằm trong
        self.assertIn("v.setAttribute('aria-label', CHU_GY.nhan)", self.gyve)
        self.assertIn("ev.preventDefault()", self.gyve)                                    # giữ con trỏ / bàn phím ở ô
        self.assertIn("gyNhan(false)", self.gyve)

    def test_tam_nut_trung_tam_dau_va_an_khi_khuat(self):
        self.assertIn("getBoundingClientRect()", self.gyve)
        self.assertIn("gx - w / 2", self.gyve)
        self.assertIn("v.hidden = ", self.gyve)                                            # ">" cuộn khuất khỏi ô → ẩn nút
        self.assertIn("GY.vung", self.gyan)                                                # ẩn gợi ý → ẩn nút

    def test_chu_dai_cuoi_khong_day_dau_ra_ngoai(self):
        """CDO bổ sung (4): `.gy-duoi` nowrap giữ CẢ từ cuối – gợi ý kết thúc bằng đường dẫn dài hơn 01 dòng đẩy ">" ra ngoài ô
        (1024, 390). Chỉ giữ 01 ký tự cuối dính ">" (phần trước xuống dòng theo overflow-wrap của lớp gương)."""
        self.assertIn(r"/^([\s\S]*?)(\S\s*)$/.exec(con)", self.gyve)
        self.assertNotIn(r"(\S+\s*)$/", self.gyve)

    def test_vung_kep_trong_ngang_o_khong_de_nut_khac(self):
        """CDO bổ sung (2): khe ô – nút Thêm tệp / Ghi âm 08 px; ">" sát mép phải → vùng 44 px căn tâm ">" sẽ đè nút bên cạnh.
        Kẹp vùng trong bề ngang ô (vẫn chứa ">"); ">" ra ngoài ngang lớp gương → ẩn nút."""
        self.assertIn("Math.min(Math.max(gx - w / 2, qo.left), qo['right'] - w)", self.gyve)   # ngang trong ô
        self.assertIn("Math.min(Math.max(gy - h / 2, qk['top']), qk['bottom'] - h)", self.gyve)  # dọc trong khung ô nhập
        self.assertIn("gx < ql.left || gx > ql['right']", self.gyve)

    def test_cuon_o_dat_lai_vung(self):
        """Cuộn ô (ô cao trần 40%, QĐ757): ">" đi theo chữ → vùng bấm đặt lại cùng lúc với lớp gương (không lệch ">")."""
        self.assertIn("gyDatVung();", self.gyve)
        i = self.js.index("o.addEventListener('scroll', () => {")
        self.assertIn("gyDatVung()", self.js[i:i + 200])

    def test_tran_cuon_day_thay_dau(self):
        """L-T807-TRANCUON (CTO phát hiện khi đo, CPO giao sửa trong T8-07): ô đã cao tới trần 40% (QĐ757) mà phần xám xuống thêm
        dòng → dòng đó ngoài vùng cuộn của ô (scrollHeight chỉ tính chữ đã gõ), cuộn đáy không thấy ">". Sửa: ô ở trần và phần xám
        cao hơn chữ đã gõ → đệm dưới ô thêm đúng phần dư (lớp gương giữ đệm gốc); gợi ý ẩn / gõ tiếp → bỏ đệm, tính lại."""
        i = self.js.index("function onCao(o) {")
        oncao = self.js[i:self.js.index("\n// PD70", i)]
        self.assertIn("delete o.dataset.gyPb", oncao)                                   # mỗi lần tính lại: bỏ đệm cũ trước khi đo
        self.assertIn("o.style.paddingBottom = (", oncao)
        self.assertIn("gy > chu", oncao)                                                # chỉ khi phần xám cao hơn chữ đã gõ
        self.assertIn("can > tran", oncao)                                              # chỉ khi ô ở trần (không đổi trần 40%)
        self.assertIn("onTran(innerHeight)", oncao)
        self.assertIn("o.dataset.gyPb", self.gyve)                                      # lớp gương chép đệm GỐC (không vòng lặp cao)

    def test_khong_hex_khong_chu_moi(self):
        v = luat(self.html, ".gy-vung")[0] + "".join(luat(self.html, ".mb .gy-vung"))
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", v))


if __name__ == "__main__":
    unittest.main()
