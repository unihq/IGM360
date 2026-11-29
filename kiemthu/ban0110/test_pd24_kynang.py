"""Bài kiểm 0.11.0 P7 – PD24: khối `// <KYNANG>` màn 27 "Kỹ năng, quy tắc" (danh sách → trang chi tiết, QĐ629 hướng B).

Chữ CHU_KN do công cụ chép chữ sinh từ bảng chữ đã duyệt (Bangdulieu_Manhinh_GD2 màn 27: QĐ638, QĐ639 (09) (16), QĐ640 (00)–(05)
(20)–(22), QĐ641 (06)–(08) (17)–(19)) – bài ghim từng ký tự; tên nút theo QĐ623, QĐ629, QĐ697. Hàm vẽ chạy bằng node với dữ liệu giả
(SỐ MẪU bản vẽ Kynang_03, 04): 02 nhóm, đúng icon, bộ đếm lấy mức từ máy chủ (QĐ695), lỗi khuôn theo dòng (Kynang_06), chưa có
(Kynang_09), vượt mức (Kynang_10), đã ngừng (Kynang_12), Ngừng / Bật lại phụ lục (QĐ697). Bản đo trình duyệt: M14 (kiemthu/giaodien).
"""
import re
import unittest

from kiemthu.ban0110.kn_node import CO_NODE, MOTA, chay, doc, khoi_kn, ve_tat_ca

MONG_KN = {
    "ten": "Kỹ năng, quy tắc",
    "00": "Cách làm viết sẵn và quy tắc chung cho AI",
    "01": "Quy tắc · Kỹ năng",
    "02": "{n} tệp",
    "03": "Bản {n} · {ngày}",
    "04": "Dùng {n} lần",
    "05": "{n} / 8.000 ký tự",
    "06": ["Chưa có", "AI đang theo phần cố định"],
    "07": "Chưa có bộ quy tắc chung. AI đang trả lời theo phần cố định.",
    "08": "Bộ quy tắc chung dài {n} ký tự, vượt mức {mức} đã đặt.",
    "09": "Chưa tải lên: tệp sai khuôn",
    "16": "Sửa tệp rồi tải lại. Bản đang dùng giữ nguyên.",
    "17": "{Tên}: nội dung giống bản {n} đang dùng, không tạo bản mới.",
    "18": "Đã tải lên {Tên} – bản {n}. AI dùng từ lượt sau.",
    "19": "Chỉ tài khoản Chủ tải tệp lên, đổi bản",
    "20": "Mô tả · Khi nào dùng · Hành động · Đối tượng, mảng · Cách làm · Số lần dùng · Các bản",
    "21": "{n} / 150 ký tự · Dùng {n} lần · gần nhất {ngày giờ} · Dùng {n} lần · đã ngừng từ {ngày giờ}",
    "22": "Phụ lục: {chủ đề}",
}
MONG_NUT = {"tai_len": "Tải tệp lên", "ngung": "Ngừng", "tai_ban": "Tải bản đang dùng", "tra_ve": "Trả về bản {n}", "bat_lai": "Bật lại"}
MONG_TAM = {"qt_chung": "Bộ quy tắc chung", "qt_hoc": "Bản nền quy tắc học", "dang_dung": "Đang dùng"}   # TẠM – chưa có ở bảng chữ


def chu(h):
    """Chữ hiện (bỏ thẻ, đổi &nbsp; thành dấu cách) – để so câu."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace("&nbsp;", " ").replace(" ", " ")).strip()


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemPD24(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = doc("app.js")
        cls.kn = khoi_kn(cls.js)
        cls.ve = ve_tat_ca(cls.js)

    def test_pd24_chu_qd640_641(self):
        self.assertEqual(self.js.count("// <KYNANG_CHU>"), 1)
        self.assertIn("SINH BẰNG CÔNG CỤ CHÉP CHỮ", self.kn)
        b = chay("console.log(JSON.stringify({CHU_KN, CHU_KN_NUT, CHU_KN_TAM}));", self.js)
        self.assertEqual(set(b["CHU_KN"]), set(MONG_KN))   # khóa số ("16"…"22") node xếp trước – so tập, không so thứ tự
        for k, v in MONG_KN.items():   # ghim từng ký tự
            with self.subTest(dong=k):
                self.assertEqual(b["CHU_KN"][k], v)
        self.assertEqual(b["CHU_KN_NUT"], MONG_NUT)
        self.assertEqual(b["CHU_KN_TAM"], MONG_TAM)
        self.assertEqual(self.kn.count("TẠM – chưa có ở bảng chữ"), 1)   # 01 chỗ dò TẠM (QĐ648)

    def test_pd24_danh_sach_02_nhom(self):   # Kynang_03
        h = self.ve["03_danhsach"]
        t = chu(h)
        self.assertEqual(re.findall(r'<div class="kn-nhom">([^<]*)</div>', h), ["Quy tắc", "Kỹ năng"])
        self.assertIn("Kỹ năng, quy tắc 06 tệp", t)
        # thứ tự trong nhóm Quy tắc: bộ quy tắc chung → phụ lục → bản nền quy tắc học (dữ liệu giả cố tình không theo thứ tự này? – theo kieu)
        self.assertLess(t.index("Bộ quy tắc chung"), t.index("Phụ lục: Quảng cáo trên sàn"))
        self.assertLess(t.index("Phụ lục: Quảng cáo trên sàn"), t.index("Bản nền quy tắc học"))
        self.assertIn("Bộ quy tắc chung Bản 2 · 27/11/2026 7.226 / 8.000 ký tự", t)
        self.assertIn("Phụ lục: Quảng cáo trên sàn Bản 1 · 27/11/2026 Dùng 04 lần", t)
        self.assertIn("Phân tích dữ liệu nghiệp vụ Bản 2 · 27/11/2026 Dùng 12 lần", t)
        self.assertIn("Báo cáo theo tư duy CEO Bản 1 · 27/11/2026 Ngừng", t)
        # icon đúng nghĩa: 03 dòng quy tắc scroll-text, 03 dòng kỹ năng graduation-cap
        hang = re.findall(r'<button type="button" class="kn-hang" data-kn-ma="([^"]*)">(.*?)</button>', h, re.S)
        self.assertEqual([m for m, _ in hang], ["UNI-QT-AI-10", "UNI-QT-PL-QC", "UNI-QT-HOC-10", "phan-tich-du-lieu-nghiep-vu",
                                                "viet-quy-trinh-cong-viec", "bao-cao-tu-duy-ceo"])
        self.assertEqual([re.search(r"lucide-([a-z-]+)", x).group(1) for _, x in hang], ["scroll-text"] * 3 + ["graduation-cap"] * 3)
        # bộ đếm theo mức máy chủ gửi (QĐ695: thông số, không viết cứng)
        b = chay("console.log(JSON.stringify(veDsKynang({...DS, muc_canhbao: 10000}, null)));", self.js)
        self.assertIn("7.226 / 10.000 ký tự", chu(b))
        self.assertIn('style="width:72.3%"', b)
        # nút chân khối
        self.assertIn('<div class="kn-chan"><button type="button" class="btn btn-chinh" data-kn-tai>', h)
        self.assertIn("lucide-hard-drive-upload", h[h.index('class="kn-chan"'):])
        self.assertTrue(h.endswith("<span>Tải tệp lên</span></button></div>"))

    def test_pd24_moi_trang_thai(self):   # Kynang_06, 09, 10, 12 + phụ lục (QĐ697) + quy tắc chung (không Ngừng)
        v = self.ve
        for k, h in v.items():
            with self.subTest(trang_thai=k):
                self.assertNotIn("undefined", h)
                self.assertNotIn("NaN", h)
                self.assertNotIn("null", chu(h))
        # 06 lỗi khuôn: tiêu đề (09) · nhãn dòng · câu máy chủ (không lặp nhãn) · ghi chú (16) · nút Đóng
        h = v["06_loi_khuon"]
        self.assertIn('<div class="kn-loi" role="alert">', h)
        self.assertEqual(re.findall(r'<li class="kn-dong-loi"><span class="kn-nhan-loi">([^<]*)</span><span>([^<]*)</span></li>', h),
                         [("Đầu tệp", "Thiếu loại tệp (kieu)"), ("Dòng 4", "Mô tả (mota) dài 176 ký tự, tối đa 150"),
                          ("Thân", "Dài 12.480 ký tự, tối đa 12.000")])
        self.assertIn("<b>Chưa tải lên: tệp sai khuôn</b>", h)
        self.assertIn("Sửa tệp rồi tải lại. Bản đang dùng giữ nguyên.", chu(h))
        self.assertIn('data-kn-dong aria-label="Đóng"', h)
        self.assertLess(h.index("kn-loi"), h.index('<div class="kn-nhom">'))   # khối lỗi đầu danh sách
        # 09 chưa có bộ quy tắc chung
        t = chu(v["09_chua_co"])
        self.assertIn("Bộ quy tắc chung Chưa có · AI đang theo phần cố định Chưa có", t)
        self.assertIn('<span class="kn-chip">Chưa có</span>', v["09_chua_co"])
        self.assertIn("05 tệp", t)
        self.assertNotIn('data-kn-ma="UNI-QT-AI-10"', v["09_chua_co"])
        # 10 vượt mức: chữ cảnh báo + icon, thanh đỏ; không chặn gì khác
        h = v["10_vuot_muc"]
        self.assertIn('<span class="kn-v kn-canh"><span class="kn-mini kn-vuot"><i style="width:100.0%"></i></span><span class="kn-dem8">', h)
        self.assertIn("lucide-circle-alert", h[h.index("kn-v kn-canh"):h.index("ký tự")])
        self.assertIn("8.412 / 8.000 ký tự", chu(h))
        self.assertNotIn("kn-canh", v["03_danhsach"])
        # tin (17) không đổi – icon badge-info + ✕ "Đóng" (T2-07 (h), QĐ667 – trước: icon info theo bản vẽ Kynang_07); (18) tải xong –
        # icon circle-check (bản vẽ Kynang_08), role status. ICON['badge-info'] gán ở mã đầu trang (ngoài khối KYNANG) → gán giả cùng lớp lucide
        b = chay("ICON['badge-info'] = ICON['badge-info'] || '<svg class=\"lucide lucide-badge-info\"></svg>'; console.log(JSON.stringify([knTinBao({loai: 'tin', chu: CHU_KN['17'].replace('{Tên}', 'Phân tích dữ liệu nghiệp vụ').replace('{n}', '2')}),"
                 " knTinBao({loai: 'xong', chu: CHU_KN['18'].replace('{Tên}', 'Phân tích dữ liệu nghiệp vụ').replace('{n}', '3')}), knTinBao(null)]));", self.js)
        self.assertIn('<div class="kn-bao" role="status">', b[0])
        self.assertIn("lucide-badge-info", b[0])
        self.assertIn('aria-label="Đóng"', b[0])
        self.assertEqual(chu(b[0]), "Phân tích dữ liệu nghiệp vụ: nội dung giống bản 2 đang dùng, không tạo bản mới.")
        self.assertIn("lucide-circle-check", b[1])
        self.assertEqual(chu(b[1]), "Đã tải lên Phân tích dữ liệu nghiệp vụ – bản 3. AI dùng từ lượt sau.")
        self.assertEqual(b[2], "")
        # A10 quytac_chung.co = false: dòng "Chưa có" dù danh sách còn tệp lõi; bản nền quy tắc học không hiện "Dùng 00 lần"
        self.assertIn("Bộ quy tắc chung Chưa có · AI đang theo phần cố định Chưa có", chu(v["09_chua_co_co_false"]))
        self.assertNotIn('data-kn-ma="UNI-QT-AI-10"', v["09_chua_co_co_false"])
        self.assertIn("Bản nền quy tắc học Bản 1 · 27/11/2026 Kỹ năng", chu(v["03_danhsach"]))
        # khinao không đủ 03 phần "Nhãn – nội dung" → hiện nguyên chuỗi, không vỡ
        b = chay("console.log(JSON.stringify((KN.ds = DS, veCtKynang('x', {ten: 'A', khinao: 'chỉ 01 phần', cac_ban: []}))));", self.js)
        self.assertIn("Khi nào dùng chỉ 01 phần", chu(b))
        # danh sách rỗng: vẫn 02 nhóm + dòng "Chưa có"
        self.assertEqual(re.findall(r'<div class="kn-nhom">([^<]*)</div>', v["danh_sach_rong"]), ["Quy tắc", "Kỹ năng"])
        self.assertIn("quy tắc 0 tệp", chu(v["danh_sach_rong"]))   # N2 (QA lượt A P7): số 0 ghi "0", không "00"

    def test_pd24_trang_chi_tiet(self):   # Kynang_04
        h = self.ve["04_chitiet"]
        t = chu(h)
        self.assertIn('data-kn-lui aria-label="Quay lại"', h)
        self.assertEqual(len(MOTA), 136)
        self.assertIn("Phân tích dữ liệu nghiệp vụ Mô tả 136 / 150 ký tự", t)   # n = số ký tự mô tả máy chủ gửi (bản vẽ ghi 128 – số mẫu)
        self.assertIn("Khi nào dùng Hành động Phân tích, so sánh, tìm nguyên nhân Đối tượng, mảng Doanh thu, lãi góp, chi phí, dòng tiền, quảng cáo "
                      "Cách làm Số kỳ này so kỳ trước và kế hoạch; tách lượng – giá – cơ cấu", t)
        self.assertIn("Số lần dùng Dùng 12 lần · gần nhất 27/11/2026 14:05", t)
        self.assertIn("Các bản Bản 2 27/11/2026 10:52 Đang dùng Bản 1 27/11/2026 10:17 Trả về bản 1", t)   # bản mới ở trên
        self.assertIn('<span class="kn-trang kn-dung"><span class="kn-cham"></span>Đang dùng</span>', h)   # chữ màu Đạt luôn có chấm
        self.assertIn('data-kn-trave="1">Trả về bản&nbsp;1</button>', h)
        c = h[h.index('<div class="kn-chan">'):]
        self.assertEqual(re.findall(r'data-kn-(ngung="ngung"|tep|tai)', c), ['ngung="ngung"', "tep", "tai"])   # Ngừng · Tải bản đang dùng · Tải tệp lên
        self.assertEqual(chu(c), "Ngừng Tải bản đang dùng Tải tệp lên")
        self.assertIn("lucide-file-down", c)
        # 12 đã ngừng: "đã ngừng từ", nhãn Ngừng ở bản đang dùng, nút Bật lại (QĐ697)
        h = self.ve["12_da_ngung"]
        self.assertIn("Dùng 03 lần · đã ngừng từ 27/11/2026 15:20", chu(h))
        self.assertIn('<span class="kn-trang kn-ngung"><span class="kn-cham"></span>Ngừng</span>', h)
        self.assertIn('data-kn-ngung="bat">Bật lại</button>', h)
        self.assertNotIn("Đang dùng<", h)
        # phụ lục: Ngừng / Bật lại như kỹ năng (QĐ697); không Trả về (không phải G13)
        self.assertIn('data-kn-ngung="ngung">Ngừng</button>', self.ve["phuluc"])
        self.assertIn('data-kn-ngung="bat">Bật lại</button>', self.ve["phuluc_ngung"])
        self.assertIn("<b class=\"kn-ten\">Phụ lục: Quảng cáo trên sàn</b>", self.ve["phuluc"])
        # lõi bộ quy tắc chung: KHÔNG có nút Ngừng (QĐ617, QĐ697); vẫn Tải bản đang dùng + Tải tệp lên
        h = self.ve["quytac_chung"]
        self.assertNotIn("data-kn-ngung", h)
        self.assertNotIn("data-kn-trave", h)
        self.assertIn("<b class=\"kn-ten\">Bộ quy tắc chung</b>", h)
        self.assertEqual(chu(h[h.index('<div class="kn-chan">'):]), "Tải bản đang dùng Tải tệp lên")

    def test_pd24_chu_may_chu_qua_esc(self):   # AGENTS giaodien: chữ máy chủ không ghép thẳng vào HTML
        b = chay("console.log(JSON.stringify([veDsKynang({quytac: [], kynang: [{ma: 'a\"><b>', ten: '<img src=x onerror=1>', ban: 1, luc: '', so_lan_dung: 0}],"
                 " muc_canhbao: 8000}, [{dong: '<i>', chu: '<script>'}]), (KN.ds = null, veCtKynang('x', {ten: '<u>', mota: '<s>', cac_ban: []}))]));", self.js)
        for h in b:
            self.assertNotRegex(h, r"<(img|script|u|s|i)[ >]")
        self.assertIn("&lt;img src=x onerror=1&gt;", b[0])
        self.assertIn('data-kn-ma="a&quot;&gt;&lt;b&gt;"', b[0])

    def test_pd24_duong_api(self):   # A10–A15 (Phieudung_0110 bảng ĐƯỜNG API); A16–A18 (P12) chưa làm ở phần này
        k = self.kn
        self.assertIn("KN.ds = await api('/kynang');", k)                                               # A10
        self.assertIn("api('/kynang/' + encodeURIComponent(ma))", k)                                    # A11
        self.assertIn("'/api/kynang/' + encodeURIComponent(KN.ma) + '/tep'", k)                         # A12
        self.assertIn("fetch('/api/kynang/tai_len', {method: 'POST'", k)                                # A13
        self.assertIn("r.status === 422 && ct && Array.isArray(ct.loi)", k)
        self.assertIn("const ct = d.detail !== undefined ? d.detail : d;", k)                          # 422 {loi} ở gốc (api.py)
        self.assertIn("api('/kynang/' + encodeURIComponent(ma) + '/ngung', {ngung: d.knNgung !== 'bat'})", k)   # A14 (api.py NgungKyNang)
        # Hợp đồng giao diện ↔ máy chủ (CTO soát P7 29/11: bản đầu gửi {bat_lai}, máy chủ bỏ qua khóa lạ → "Bật lại"
        # thành Ngừng): mọi khóa thân A14, A15 giao diện gửi phải là trường của mô hình đầu vào ở api.py.
        from maychu.web import api
        for duong, mohinh in (("/ngung', {", api.NgungKyNang), ("/tra_ve', {", api.TraVeBan)):
            than = k[k.index(duong) + len(duong) - 1:]
            khoa = set(re.findall(r"[{,]\s*(\w+):", than[:than.index("}") + 1]))
            self.assertTrue(khoa and khoa <= set(mohinh.model_fields), (duong, khoa, set(mohinh.model_fields)))
        self.assertIn("api('/kynang/' + encodeURIComponent(ma) + '/tra_ve', {ban: Number(d.knTrave)})", k)        # A15
        self.assertNotIn("goi_y_sua", k)
        self.assertIn("'X-IGM360': '1'", k)                                                              # đường ghi có đầu báo giao diện
        self.assertIn("else if (S.trang === '27' && await nutKynang(t, d))", self.js)

    def test_pd24_css_khong_vach_trai_khong_nen_do(self):   # QĐ575, AGENTS giaodien (không nền đỏ, hồng; tối đa 04 màu nền)
        html = doc("index.html")
        i = html.index("/* 0.11.0 P7 – màn 27")
        het = html.index("</style>", i)
        sau = html.find("\n/* ", i + 10)   # tới khối chú thích kế (khối CSS P20 màn 13 đứng sau)
        css = html[i:sau if 0 < sau < het else het]
        luat = re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
        self.assertGreater(len(luat), 40)
        for bc, than in luat:
            with self.subTest(bo_chon=bc.strip()):
                self.assertTrue("#p27" in bc or bc.strip().startswith("@media"), bc)
                self.assertNotRegex(than, r"border-left|inset")
                for m in re.findall(r"background(?:-color)?:([^;]+)", than):
                    if "kn-mini" in bc and " i" in bc:   # phần tô của thanh bộ đếm (Kynang_10: đỏ khi vượt) – không phải nền vùng
                        continue
                    self.assertIn(m.strip(), ("var(--khoi)", "var(--xam)", "currentColor"), bc)


if __name__ == "__main__":
    unittest.main()
