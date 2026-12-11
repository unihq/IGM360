"""Bài kiểm 0.11.0 P16 T7-05 – PD56 giao diện: hiệu ứng "đang nghĩ" HU2 04 giai đoạn, "Đã chạy n bước", "Nguồn · n"
(QĐ472 HU2 – bản vẽ 61.Trochuyen_AI_Toiuu/2.Hieuung_Suynghi HU2_*; QĐ461 bỏ ô biểu tượng AI; QĐ462 bỏ con trỏ; QĐ558, QĐ562;
chữ CHU_TC '5', '6', '14' có sẵn; tên bước: QĐ571 "Chạy lệnh", "Ghi tệp", "Sửa tệp", QĐ208 "Đọc tệp", "Tra web", TẠM P16-06
"Tìm tệp", P16-07 "Mở trang web", P16-08 "Dùng công cụ" – CPO T705-CHU-KQ + đính chính SUA-T704-CDO; Tasklist cụm ⑦ T7-05).

Chạy khối `// <HU2>` thật bằng node (đồng hồ giả `Date.now`); giai đoạn chuyển theo SỰ KIỆN (buoc → đang chạy công cụ, chữ đầu →
đang viết), không theo mốc giây; số giây = đồng hồ thật từ lúc gửi. Tải lại cuộc: chỉ tên bước từ `phu.buoc` (0 tham số).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

NB = " "


def khoi(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


def chay(ma_sau: str):
    js = kn_node.doc("app.js")
    i = js.index("const CHU_TC = {")
    chu_tc = js[i:js.index("};", i) + 2] + "\n"   # CHU_TC đóng bằng "};" ngay trên dòng khóa cuối
    ma = ("let BAY = 1000; Date.now = () => BAY; const document = {addEventListener() {}};\n" + kn_node.doc("icon.js") + "\n"
          + kn_node.dau_app(js) + chu_tc + khoi(js, "// <HU2> ", "// </HU2>") + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "hu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


def chu(h):
    return re.sub(r"<[^>]+>", "", re.sub(r"<svg\b[\s\S]*?</svg>", "", h)).replace(NB, " ")   # icon chỉ là hình, không phải chữ


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD56DangNghi(unittest.TestCase):
    def test_pd56_dangnghi(self):
        """04 giai đoạn theo sự kiện; số giây theo đồng hồ (hiện từ 03 giây như bản vẽ); tham số chỉ lúc đang chạy."""
        kq = chay(r"""
const ra = []; const chup = () => ra.push(huDau());
huBatDau(); chup();                                         // 0: vừa gửi
BAY += 2999; chup();                                        // 1: < 03 giây – chưa hiện giây
BAY += 4001; chup();                                        // 2: 07 giây
huSuKien({loai: 'buoc', ten: 'WebSearch'}); chup();         // 3: sang "đang chạy công cụ" ngay khi có bước (không chờ giây)
huSuKien({loai: 'buoc_ct', ten: 'WebSearch', ct: 'dự báo thời tiết Hà Nội tuần này'}); chup();   // 4
BAY += 4000; huSuKien({loai: 'buoc', ten: 'Read'}); huSuKien({loai: 'buoc_ct', ten: 'Read', ct: '<img src=x onerror=a()>'}); chup();   // 5
BAY += 60000; chup();                                       // 6: 60 giây sau vẫn "đang chạy công cụ" (không theo mốc giây)
huSuKien({loai: 'chu', them: 'Tuần này'}); chup();          // 7: chữ đầu → "Đã chạy 02 bước · 71 giây"
BAY += 5000; chup();                                        // 8: số giây đứng yên khi đang viết
huSuKien({loai: 'buoc', ten: 'Grep'}); chup();              // 9: AI lại dùng công cụ → đang chạy công cụ (03 bước)
huSuKien({loai: 'chu', them: ' rét'}); chup();              // 10
huBatDau(); huSuKien({loai: 'chu', them: 'Chào'}); chup();  // 11: lượt không công cụ → 0 dòng trạng thái khi đang viết
huBatDau(); huSuKien({loai: 'buoc', ten: 'Read'}); huSuKien({loai: 'lam_lai'}); chup();   // 12: đổi nguồn → bỏ bước trước
console.log(JSON.stringify(ra));""")
        c = [chu(h) for h in kq]
        self.assertEqual(c[0], "Đang suy nghĩ…")
        self.assertIn('class="hu-cham"><i></i><i></i><i></i></span>', kq[0])                 # 03 chấm
        self.assertIn('class="hu-vet"', kq[0])                                                 # chữ xám có vệt sáng
        self.assertEqual(c[1], "Đang suy nghĩ…")
        self.assertEqual(c[2], "Đang suy nghĩ…07 giây")
        self.assertIn("07" + NB + "giây", kq[2])
        self.assertEqual(c[3], "Đang chạy công cụ (01 bước)Tra web07 giây")
        self.assertEqual(c[4], "Đang chạy công cụ (01 bước)Tra web: dự báo thời tiết Hà Nội tuần này07 giây")
        self.assertEqual(c[5], "Đang chạy công cụ (02 bước)Đọc tệp: <img src=x onerror=a()>11 giây".replace("<", "&lt;").replace(">", "&gt;"))
        self.assertNotIn("<img", kq[5])                                                        # chữ tham số đã thoát
        self.assertEqual(c[6], "Đang chạy công cụ (02 bước)Đọc tệp: &lt;img src=x onerror=a()&gt;71 giây")
        self.assertEqual(c[7], "Đã chạy 02 bước · 71 giây")
        self.assertNotIn("hu-cham", kq[7])
        self.assertNotIn("hu-vet", kq[7])
        self.assertEqual(c[8], c[7])
        self.assertEqual(c[9], "Đang chạy công cụ (03 bước)Tìm trong tệp76 giây")   # QĐ749: Grep "Tìm trong tệp"
        self.assertEqual(c[10], "Đã chạy 03 bước · 76 giây")
        self.assertEqual(kq[11], "")
        self.assertEqual(c[12], "Đang suy nghĩ…")
        for h in kq:
            self.assertNotIn("dang-viet", h)                                                   # QĐ462: 0 con trỏ
            self.assertNotIn("tn-ico", h)                                                      # QĐ461: 0 ô biểu tượng AI

    def test_pd56_noi_lai_giay(self):
        """CPO chốt B (CDA N-T705-2): tải lại ở giây 20 → hiện 20 giây (± 1); sự kiện phát lại mang `ms` → giây đứng yên đúng lúc
        chữ đầu thật, không phải lúc phát lại; mở lại cuộc truyền `luot_dang_ms` vào bong bóng đang chạy."""
        kq = chay(r"""
const ra = [];
huBatDau(20000); ra.push(huDau());                                                       // tải lại ở giây 20
huSuKien({loai: 'buoc', ten: 'Read', ms: 4000}); huSuKien({loai: 'chu', them: 'x', ms: 15400}); ra.push(huDau());   // phát lại
BAY += 3000; ra.push(huDau());
huBatDau(-5); ra.push(huDau()); huBatDau('x'); ra.push(huDau());                         // số hỏng → tính từ bây giờ
console.log(JSON.stringify(ra));""")
        c = [chu(h) for h in kq]
        self.assertEqual(c[0], "Đang suy nghĩ…20 giây")
        self.assertEqual(c[1], "Đã chạy 01 bước · 15 giây")
        self.assertEqual(c[2], c[1])
        self.assertEqual(c[3:], ["Đang suy nghĩ…", "Đang suy nghĩ…"])
        js = kn_node.doc("app.js")
        self.assertIn("htmlChay(d.luot_dang_ms)", js[js.index("async function moHt(id)"):js.index("async function guiTin(chu)")])

    def test_pd56_ten_buoc(self):
        kq = chay(r"""console.log(JSON.stringify(['Read', 'Grep', 'Glob', 'WebSearch', 'web_search', 'webSearch', 'WebFetch', 'Write',
  'Edit', 'command_execution', 'commandExecution', 'mcp_tool_call', 'LaCongCu', 'đọc kỹ năng phan-tich', 'đọc lại lượt 03–05', ''].map(huTen)));""")
        self.assertEqual(kq, ["Đọc tệp", "Tìm trong tệp", "Tìm tệp", "Tra web", "Tra web", "Tra web", "Mở trang web", "Ghi tệp", "Sửa tệp",
                              "Chạy lệnh", "Chạy lệnh", "Dùng công cụ", "Dùng công cụ", "đọc kỹ năng phan-tich", "đọc lại lượt 03–05",
                              "Dùng công cụ"])

    def test_pd56_buoc(self):
        """Tin đã lưu: ✓ + "Đã chạy n bước" gập sẵn, mở ra danh sách TÊN bước (0 tham số); giây chỉ khi vừa chạy xong trong phiên;
        "Nguồn · n" gập sẵn dưới câu trả lời, link http(s) hiện tên miền (Diem_Thietke nhóm 5.2), mở thẻ mới noopener; tin không bước, không nguồn → 0 khối."""
        kq = chay(r"""
const ten = Array.from({length: 20}, (_, i) => i % 2 ? 'WebSearch' : 'Read');
const x = {id: 't1', phu: {buoc: {so: 25, ten}, nguon_web: ['https://a.test/x?b=1&c=2', 'javascript:alert(1)', 'https://b.test/"><script>']}};
const tai_lai = huTin(x) + huNguon(x);
huBatDau(); BAY += 12400; huSuKien({loai: 'buoc', ten: 'Read'}); huSuKien({loai: 'chu', them: 'a'}); huXong({id: 't2'});
const vua_xong = huTin({id: 't2', phu: {buoc: {so: 1, ten: ['Read']}}});
console.log(JSON.stringify([tai_lai, vua_xong, huTin({id: 't3', phu: {}}) + huNguon({id: 't3', phu: {}}), huTin({id: 't4'}) + huNguon({id: 't4'}),
  huTin({id: 't5', phu: {nguon_web: ['https://c.test/']}})]));""")
        h = kq[0]
        self.assertIn('class="hu-xong"', h)                                                    # ✓ xanh lá
        self.assertIn("Đã chạy 25" + NB + "bước", h)
        self.assertNotIn("giây", h)                                                            # tải lại: không lưu số giây
        self.assertIn('aria-expanded="false" data-hu-mo', h)
        self.assertEqual(len(re.findall(r'<div class="hu-ds" hidden>', h)), 2)                 # danh sách bước + nguồn gập sẵn
        ds = h[h.index('<div class="hu-ds" hidden>'):]
        self.assertEqual(ds[:ds.index("</div>")].count("<li>"), 20)
        self.assertIn("Nguồn · 02", chu(h))                                                    # CHU_TC '14' – 01 link xấu bị bỏ
        self.assertIn('<a href="https://a.test/x?b=1&amp;c=2" target="_blank" rel="noopener noreferrer">a.test</a>', h)
        self.assertNotIn("javascript:", h)
        self.assertNotIn("<script", h)
        self.assertIn("Đã chạy 01" + NB + "bước · 12" + NB + "giây", kq[1])
        self.assertEqual(kq[2:], ["", "", ""])                                              # huTin chỉ khối bước; nguồn ở huNguon

    def test_pd56_tinhtml_khong_ico(self):
        """QĐ461, QĐ462: 0 ô biểu tượng AI, 0 con trỏ ở mã và CSS; tinHtml gọi khối HU2; giảm chuyển động thì đứng yên."""
        js, html = kn_node.doc("app.js"), kn_node.doc("index.html")
        self.assertNotIn("tn-ico", js + html)
        self.assertNotIn("dang-viet", js + html)
        tin = js[js.index("function tinHtml(x) {"):js.index("function veTin(ds, giu)")]
        self.assertIn("(typeof huTin === 'function' ? huTin(x) : '')", tin)
        self.assertIn("(typeof huNguon === 'function' ? huNguon(x) : '')", tin)                 # nguồn dưới câu trả lời
        self.assertLess(tin.index("huTin(x)"), tin.index("veMd(x.noidung)"))
        self.assertLess(tin.index("veMd(x.noidung)"), tin.index("huNguon(x)"))
        self.assertIn("@media (prefers-reduced-motion:reduce){.hu-cham i,.hu-vet{animation:none}"
                      ".hu-vet{-webkit-text-fill-color:var(--hu-chu);background:none}.hu-cham i{opacity:1}}", html)

    def test_pd56_khoi_thang_mep_chu_ai(self):
        """Lỗi GitHub a7c99a3 (M26 mép lệch 42 px): bỏ ô biểu tượng AI (QĐ461) thì khối đi kèm tin AI (thẻ duyệt .xd-tin,
        thẻ đề xuất .dxk-tin, dòng báo .tg-dong) không còn lùi 42 px (icon 30 + khe 12) – thẳng mép chữ tin AI."""
        html = kn_node.doc("index.html")
        for lop in ("xd-tin", "dxk-tin", "tg-dong"):
            luat = re.findall(r"(?<![\w-])\." + lop + r"\{([^}]*)\}", html)
            self.assertTrue(luat, lop)
            self.assertEqual([x for x in luat if re.search(r"(?:padding|margin)-left:(?!0[;}]|0$)", x)], [], lop)   # 0 lề trái khác 0

    def test_pd56_vung_bam_cham(self):
        """CDO SOAT-T705-GD (1): link trong "Nguồn" cao ≥ 24 (máy tính) / 44 (điện thoại); (2) 03 chấm --xanh-chu (Tối 6,53:1)."""
        html = kn_node.doc("index.html")
        css = html[html.index("/* 0.11.0 P16 T7-05"):html.index("/* het T7-05 */")]
        self.assertRegex(css, r"\.hu-nguon \.hu-ds a\{display:inline-flex;align-items:center;[^}]*min-height:24px")   # M11 thêm gap / chống tràn (QA KB15, CDO icon)
        self.assertIn(".mb .hu-mo,.mb .hu-nguon .hu-ds a{min-height:44px}", css)
        self.assertIn(".hu-cham i{width:5px;height:5px;border-radius:50%;background:var(--xanh-chu);", css)
        self.assertNotIn("var(--xanh)", css)

    def test_pd56_mau(self):
        """CPO chốt B (SUA-T705-GD (3)): chữ / đỉnh vệt = 02 màu Quychuan 442 (bản vẽ QĐ472) ở Sáng, Tối = --phu / --chu;
        khai báo ở :root / html.toi (khối T7-05 không khai biến); ≥ 4,5:1 trên --khoi, --xam, --phong; đỉnh vệt sáng hơn chữ."""
        html = kn_node.doc("index.html")
        css = html[html.index("/* 0.11.0 P16 T7-05"):html.index("/* het T7-05 */")]
        self.assertIsNone(re.search(r"--[a-z0-9-]+\s*:", css))                               # khối T7-05 không khai biến
        self.assertIn("linear-gradient(90deg,var(--hu-chu) 0%,var(--hu-chu) 38%,var(--hu-vet) 50%,var(--hu-chu) 62%,var(--hu-chu) 100%)", css)

        def bien(khoi_css):
            return dict(re.findall(r"--([a-z0-9-]+):(#[0-9A-Fa-f]{6})", khoi_css))
        sang = bien(html[html.index(":root{"):html.index("}", html.index(":root{"))])
        toi = bien(html[html.index("html.toi{"):html.index("}", html.index("html.toi{"))])

        def sang_do(h):
            k = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            k = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in k]
            return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]

        def tp(a, b):
            x, y = sorted((sang_do(a), sang_do(b)), reverse=True)
            return (x + 0.05) / (y + 0.05)
        self.assertEqual((sang["hu-chu"], sang["hu-vet"]), ("#555B64", "#6B7078"))          # Quychuan 442
        self.assertEqual((toi["hu-chu"], toi["hu-vet"]), (toi["phu"], toi["chu"]))           # Tối giữ bản dựng
        for b in (sang, {**sang, **toi}):
            self.assertGreater(sang_do(b["hu-vet"]), sang_do(b["hu-chu"]))                   # vệt SÁNG hơn chữ
            for nen in ("khoi", "xam", "phong"):
                for mau in ("hu-chu", "hu-vet"):
                    self.assertGreaterEqual(tp(b[mau], b[nen]), 4.5, (mau, nen, b[mau], b[nen]))


if __name__ == "__main__":
    unittest.main()
