"""Bài kiểm 0.11.0 P16 T7-07 – PD58 giao diện (BV #14, #15, #17, #20, #21; QĐ434, QĐ575; bản vẽ đã duyệt 68.Banve_Trochuyen_0110
TC_thaotac – giờ "21:04 · Thứ Tư" hiện sẵn (CPO 18:32), TC_moc, P16_trich; chữ ĐÃ DUYỆT CHU_TC '11', '13'; QĐ748 (P16-02, P16-03, P16-05);
Phieudung_0110 PD58; Tasklist cụm ⑦ T7-07).

Cụm a: hàng nút dưới tin – tin người dùng "giờ · Thứ" + Trích dẫn + Sao chép (tua lại là T7-08); tin AI lúc nghỉ giữ dòng
"mô hình [chép]", rê chuột / chạm thì hiện giờ, Trích dẫn, nút Bày tỏ cảm xúc (06 cảm xúc qua A25 – T7-03). Chạy khối `// <THAOTAC>`
thật bằng node; 01 bài đi đường thật: thân A25 do hàm giao diện tạo → POST lên máy chủ thật (QĐ738 (1)).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_maychu import H, NenCX


def khoi(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


GIA = r"""
const GOI = []; let TRA = null, LOI = null;
async function api(duong, than) { GOI.push([duong, than]); if (LOI) throw LOI; return TRA || {bieutuong: than && than.bieutuong}; }
const BAO = []; function bao(c, k) { BAO.push([c, k]); }
const D = {tin: []};
const crypto = globalThis.crypto || require('crypto').webcrypto;
"""


def chay(ma_sau: str, js=None):
    js = js if js is not None else kn_node.doc("app.js")
    i = js.index("const svgLucide = ")
    ma = (kn_node.doc("icon.js") + "\n" + GIA + kn_node.dau_app(js)
          + js[i:js.index("</svg>';", i) + len("</svg>';")] + "\n"
          + "const CHU_TC = " + chu_tc(js) + ";\n"
          + khoi(js, "// <THAOTAC> ", "// </THAOTAC>") + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "tt.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


def chu_tc(js):
    i = js.index("const CHU_TC = ") + len("const CHU_TC = ")
    sau, sau_ngoac = 0, i
    for k in range(i, len(js)):
        if js[k] == "{":
            sau += 1
        elif js[k] == "}":
            sau -= 1
            if not sau:
                sau_ngoac = k + 1
                break
    return js[i:sau_ngoac]


def luat(html, chon):
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


TOI = {"id": "q1", "vai": "nguoi", "noidung": "Hôm qua nạp bao nhiêu lô, lỗi gì?", "luc": "2026-11-25T21:04:00+07:00"}
AI = {"id": "a1", "vai": "ai", "noidung": "Hôm qua nạp 12 lô.", "luc": "2026-11-25T21:04:30+07:00", "camxuc": None}


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD58HangNut(unittest.TestCase):
    def test_pd58_gio_thu(self):
        """Giờ "HH:MM · Thứ X" theo múi đã chọn (QĐ636); 25/11/2026 là Thứ Tư (bản vẽ TC_thaotac); Chủ Nhật cùng chữ THU máy chủ T7-03."""
        kq = chay("console.log(JSON.stringify([ttGio('2026-11-25T21:04:00+07:00'), ttGio('2026-11-29T08:05:00+07:00'),"
                  " ttGio('2026-11-25T23:30:00Z'), ttGio(''), ttGio(null)]));")
        self.assertEqual(kq[:2], ["21:04 · Thứ Tư", "08:05 · Chủ Nhật"])
        self.assertEqual(kq[2], "06:30 · Thứ Năm")          # 23:30 UTC = 06:30 hôm sau giờ VN
        self.assertEqual(kq[3:], ["", ""])

    def test_pd58_hang_tin_nguoi(self):
        """Tin người dùng: giờ + Tua lại (T7-08 – test_pd59_giaodien) + Trích dẫn để hỏi tiếp + Sao chép (chữ '11'); id thoát ký tự."""
        kq = chay("console.log(JSON.stringify([ttHang(" + json.dumps(TOI) + "), ttHang({id: 'x\"<', vai: 'nguoi', noidung: 'a'})]));")
        h = kq[0]
        self.assertIn('class="tn-hang"', h)
        self.assertIn('<span class="tt-gio">21:04 · Thứ Tư</span>', h)
        self.assertIn('aria-label="Trích dẫn để hỏi tiếp"', h)
        self.assertIn('data-trich-tin="q1"', h)
        self.assertIn('aria-label="Sao chép"', h)
        self.assertIn('data-chep-tin="q1"', h)
        self.assertIn('data-tua-tin="q1"', h)                    # T7-08 thêm nút Tua lại (trước: 0 nút ở T7-07)
        self.assertLess(h.index("tt-gio"), h.index("data-trich-tin"))
        self.assertLess(h.index("data-trich-tin"), h.index("data-chep-tin"))
        self.assertNotIn("tt-gio", kq[1])                   # không có giờ → không có ô giờ
        self.assertIn('data-chep-tin="x&quot;&lt;"', kq[1])

    def test_pd58_them_tin_ai(self):
        """Tin AI: giờ, Trích dẫn, khoảng giãn, nút Bày tỏ cảm xúc + 06 cảm xúc (QĐ748) – đã chọn thì hiện đúng cảm xúc."""
        kq = chay("console.log(JSON.stringify([ttAi(" + json.dumps(AI) + "), ttAi(" + json.dumps({**AI, "camxuc": "love"}) + ")]));")
        h, h2 = kq
        for k in ('<span class="tt-gio">21:04 · Thứ Tư</span>', 'data-trich-tin="a1"', 'class="tt-gian"', 'aria-label="Bày tỏ cảm xúc"',
                  'data-cx-mo="a1"', 'aria-expanded="false"'):
            self.assertIn(k, h)
        self.assertEqual(re.findall(r'data-cx="(\w+)"', h), ["like", "love", "haha", "wow", "sad", "angry"])
        self.assertEqual(re.findall(r'data-cx="\w+" data-cx-tin="a1" aria-label="([^"]+)"', h),
                         ["Thích", "Yêu thích", "Haha", "Ngạc nhiên", "Buồn", "Phẫn nộ"])
        self.assertEqual(h.count('aria-pressed="true"'), 0)
        self.assertIn("lucide-thumbs-up", h.split('class="tt-cx-ds"')[0])          # chưa chọn → icon ngón cái
        self.assertEqual(h2.count('aria-pressed="true"'), 1)
        self.assertIn('data-cx="love" data-cx-tin="a1" aria-label="Yêu thích" aria-pressed="true"', h2)
        self.assertIn("❤️", h2.split('class="tt-cx-ds"')[0])                        # đã chọn → hiện đúng cảm xúc
        self.assertIn("hidden", h.split('class="tt-cx-ds"')[1][:20])                 # danh sách 06 cảm xúc ẩn tới khi bấm

    def test_pd58_cam_xuc_goi_a25(self):
        """Bấm cảm xúc → A25 {bieutuong, ma_gui} mã mới mỗi lần [0-9A-Za-z_-]{16,40}; bấm lại cảm xúc đang chọn → null (bỏ); lỗi → báo."""
        kq = chay("D.tin = [" + json.dumps(AI) + "]; (async () => { await ttCx('a1', 'wow'); const c1 = D.tin[0].camxuc;"
                  " await ttCx('a1', 'wow'); const c2 = D.tin[0].camxuc;"
                  " LOI = new Error('Cảm xúc đang được cập nhật'); await ttCx('a1', 'sad'); const c3 = D.tin[0].camxuc;"
                  " await ttCx('khong', 'like');"
                  " console.log(JSON.stringify({GOI, c1, c2, c3, BAO})); })();")
        self.assertEqual([g[0] for g in kq["GOI"]], ["/trochuyen/tin/a1/camxuc"] * 3)
        self.assertEqual([g[1]["bieutuong"] for g in kq["GOI"]], ["wow", None, "sad"])
        ma = [g[1]["ma_gui"] for g in kq["GOI"]]
        self.assertTrue(all(re.fullmatch(r"[0-9A-Za-z_-]{16,40}", m) for m in ma), ma)
        self.assertEqual(len(set(ma)), 3)                     # mỗi lần bấm 01 mã mới (gửi lại cùng mã máy chủ trả giá trị cũ)
        self.assertEqual((kq["c1"], kq["c2"], kq["c3"]), ("wow", None, None))
        self.assertEqual(kq["BAO"], [["Cảm xúc đang được cập nhật.", "loi"]])

    def test_pd58_tinhtml_gan_hang(self):
        """tinHtml: tin người dùng có hàng nút sau bong bóng; tin AI giữ dòng ghim test_y29 + thêm phần ẩn sau nút Sao chép; data-tin để nhảy."""
        js = kn_node.doc("app.js")
        th = js[js.index("function tinHtml(x) {"):js.index("function veTin(ds, giu)")]
        self.assertIn("'<div class=\"tn toi\" data-tin=\"' + esc(x.id) + '\"><div class=\"tn-noi\">'", th)
        self.assertIn("(typeof ttHang === 'function' ? ttHang(x) : '')", th)
        self.assertIn("'<div class=\"tn ai\" data-tin=\"' + esc(x.id) + '\"><div class=\"tn-noi\">'", th)
        self.assertIn("aria-label=\"' + (typeof ttChep === 'function' ? ttChep() : 'Chép') + '\" data-chep-tin=\"' + esc(x.id) + '\">' + ICON.copy + '</button>'\n"
                      "    + (typeof ttAi === 'function' ? ttAi(x) : '') + '</div></div></div>'", th)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD58Trich(unittest.TestCase):
    """Cụm b – khối trích trên ô nhập (QĐ747 bản vẽ P16_trich_*; chữ QĐ748 P16-02 "Bỏ trích dẫn", P16-03 câu cắt > 1.200)."""

    def test_pd58_trich_cat_1200(self):
        """Trích dẫn 1.201 ký tự → giữ 1.200 + câu báo (Phieudung PD58); ≤ 1.200 → giữ nguyên, 0 câu báo; emoji không bị cắt đôi."""
        kq = chay("D.tin = [{id: 'a1', vai: 'ai', noidung: 'x'.repeat(1201)}, {id: 'q1', vai: 'nguoi', noidung: 'Câu ngắn'},"
                  " {id: 'e1', vai: 'ai', noidung: '😀'.repeat(1300)}];"
                  " ttTrich('a1'); const a = TT.trich; ttTrich('q1'); const b = TT.trich; const bao1 = BAO.length; ttTrich('e1');"
                  " ttTrich('khong'); console.log(JSON.stringify({a: [a.id, a.chu.length], b, bao1, BAO, e: Array.from(TT.trich.chu).length,"
                  " e_dung: Array.from(TT.trich.chu).every(c => c === '😀')}));")
        self.assertEqual(kq["a"], ["a1", 1200])
        self.assertEqual(kq["b"], {"id": "q1", "chu": "Câu ngắn"})
        self.assertEqual(kq["bao1"], 1)
        self.assertEqual(kq["BAO"], [["Trích dẫn quá dài, chỉ giữ 1.200 ký tự đầu.", "thongtin"]] * 2)
        self.assertEqual((kq["e"], kq["e_dung"]), (1200, True))

    def test_pd58_trich_html(self):
        """Khối: icon ngoặc kép + chữ (bấm nhảy về tin gốc) + nút ✕ "Bỏ trích dẫn"; chữ thoát ký tự."""
        h = chay("console.log(JSON.stringify(ttTrichHtml({id: 'q\"1', chu: '<b>x</b>'})));")
        self.assertIn('class="tt-trich"', h)
        self.assertIn("lucide-quote", h)
        self.assertIn('data-trich-nhay="q&quot;1"', h)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", h)
        self.assertIn('aria-label="Bỏ trích dẫn" title="Bỏ trích dẫn" data-trich-bo', h)
        self.assertNotIn("<b>x</b>", h)

    def test_pd58_trich_bo_ky_hieu_md(self):
        """L3 (CPO L3-CHOT, QĐ747 ảnh P16_trich): khối trích chỉ VẼ chữ thường – bỏ ký hiệu markdown; chữ gửi AI giữ nguyên gốc."""
        goc = ("Hôm qua nạp **12 lô**, lỗi `ma_loi` ở [kho Hà Nội](https://a.test/kho).\n# Tổng hợp\n- mục *một*\n2. mục __hai__\n"
               "> dòng trích\n~~bỏ~~ _nghiêng_ ten_tep_moi 3*4 = 12\n---\n| Cột A | Cột B |\n|---|:-:|\n| 01 | 02 |\n```python\nx = 1\n```")
        kq = chay("D.tin = [{id: 'a1', vai: 'ai', noidung: " + json.dumps(goc, ensure_ascii=False) + "}]; ttTrich('a1');"
                  " const h = ttTrichHtml(TT.trich); const chu = TT.trich.chu; const g = ttGhep('Câu hỏi');"
                  " console.log(JSON.stringify({h, chu, g, rong: ttMdChu(''), nul: ttMdChu(null)}));")
        hien = re.search(r'<button type="button" class="tt-trich-chu"[^>]*><span>(.*?)</span>', kq["h"], re.S).group(1)
        # L3b (CPO L3B-CHOT, ảnh P16_trich: chữ chạy liền 02 dòng, bản vẽ p16ve.js 59 nối bằng dấu cách): xuống dòng → 01 dấu cách
        self.assertEqual(hien, "Hôm qua nạp 12 lô, lỗi ma_loi ở kho Hà Nội. Tổng hợp mục một mục hai dòng trích "
                               "bỏ nghiêng ten_tep_moi 3*4 = 12 Cột A · Cột B 01 · 02 x = 1")
        for k in ("**", "`", "](", "~~", "# ", "> ", "|", "---", "\n", "  "):
            self.assertNotIn(k, hien)
        self.assertEqual(kq["chu"], goc)                                                     # TT.trich giữ chữ gốc
        self.assertEqual(kq["g"], "\n".join("> " + l for l in goc.split("\n")) + "\n\nCâu hỏi")   # gửi AI: chữ gốc
        self.assertEqual((kq["rong"], kq["nul"]), ("", ""))
        dt = chay("console.log(JSON.stringify(ttTrichHtml({id: 'a2', chu: " + json.dumps("Đã nạp 12 lô (05 ngày).\n\nLô lỗi đang ở mục Chờ duyệt.\n", ensure_ascii=False) + "})));")
        self.assertIn("<span>Đã nạp 12 lô (05 ngày). Lô lỗi đang ở mục Chờ duyệt.</span>", dt)   # tin có đoạn trống → chạy liền
        h2 = chay("console.log(JSON.stringify(ttTrichHtml({id: 'q1', chu: '**<b>x</b>**'})));")
        self.assertIn("<span>&lt;b&gt;x&lt;/b&gt;</span>", h2)                               # bỏ ký hiệu rồi vẫn thoát ký tự

    def test_pd58_trich_ghep_khi_gui(self):
        """Gửi: chữ trích thành dòng "> " trước câu hỏi, cách 01 dòng trống; gửi xong bỏ khối; câu rỗng → 0 gửi, giữ khối."""
        kq = chay("TT.trich = {id: 'a1', chu: 'Dòng 1\\nDòng 2'}; const r0 = ttGhep(''); const con = !!TT.trich;"
                  " const r1 = ttGhep('Câu hỏi'); const r2 = ttGhep('Câu khác'); console.log(JSON.stringify([r0, con, r1, TT.trich, r2]));")
        self.assertEqual(kq, ["", True, "> Dòng 1\n> Dòng 2\n\nCâu hỏi", None, "Câu khác"])
        js = kn_node.doc("app.js")
        g = js[js.index("async function guiTin(chu) {"):]
        self.assertIn("nd = typeof ttGhep === 'function' ? ttGhep((chu ?? o.value).trim()) : (chu ?? o.value).trim();", g[:400])
        self.assertIn("if (typeof ttBoTrich === 'function') ttBoTrich();", js[js.index("async function moHt(id) {"):][:200])


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD58ChonNhanhGd(unittest.TestCase):
    """Cụm d – nút chọn nhanh (BV #21; chữ ĐÃ DUYỆT CHU_TC '10' "{NHÃN} {câu hỏi}", "{lựa chọn}", "Ý khác…"; CDA phiếu 23 mục 45 (h)):
    đọc 02 dạng `phu.chon_nhanh` (mảng cũ / đối tượng mới), kiểm kiểu, cắt lại trần; chỉ tin AI cuối vẽ; 03 khóa qua esc."""
    DS = "const ds = (pcn, them) => [{id: 'q1', vai: 'nguoi', noidung: 'Hỏi'}, {id: 'a1', vai: 'ai', noidung: 'Đáp', phu: {chon_nhanh: pcn}}].concat(them || []);"

    def ve(self, pcn, them="null"):
        return chay(self.DS + f" const d = ds({pcn}, {them}); console.log(JSON.stringify(ttCnHtml(d[1], d)));")

    def test_pd58_cn_h_mang_cu(self):
        h = self.ve("['Có', 'Không']")
        self.assertEqual(re.findall(r'data-cn="([^"]*)"', h), ["Có", "Không"])
        self.assertNotIn("tt-cn-dau", h)                                                        # 0 hàng nhãn
        self.assertIn('data-cn-khac>Ý khác…</button>', h)                                       # chữ duyệt '10'[2]

    def test_pd58_cn_h_doi_tuong(self):
        h = self.ve("{nhan: 'ĐỊA ĐIỂM', cau_hoi: 'Bạn muốn xem nơi nào?', lua_chon: ['Hà Nội', 'Đà Nẵng']}")
        self.assertIn('<div class="tt-cn-dau"><span class="tt-cn-nhan">ĐỊA ĐIỂM</span><span>Bạn muốn xem nơi nào?</span></div>', h)
        self.assertEqual(re.findall(r'data-cn="([^"]*)"', h), ["Hà Nội", "Đà Nẵng"])
        h = self.ve("{nhan: '', cau_hoi: 'Chỉ câu hỏi', lua_chon: ['x']}")
        self.assertIn('<div class="tt-cn-dau"><span>Chỉ câu hỏi</span></div>', h)               # có 01 trong 02 → vẫn vẽ hàng
        h = self.ve("{nhan: 'NHÃN', lua_chon: ['x']}")
        self.assertIn('<div class="tt-cn-dau"><span class="tt-cn-nhan">NHÃN</span></div>', h)

    def test_pd58_cn_h_thoat_ky_tu(self):
        x = "'<img src=x onerror=alert(1)>'"
        h = self.ve("{nhan: " + x + ", cau_hoi: " + x + ", lua_chon: [" + x + "]}")
        self.assertNotIn("<img", h)
        self.assertEqual(h.count("&lt;img src=x onerror=alert(1)&gt;"), 3)

    def test_pd58_cn_h_sai_kieu_cat_tran(self):
        """Dữ liệu sửa tay: kiểu sai → ''; > trần → cắt lại (nhãn 20, câu hỏi 200, lựa chọn 04 × 40); 0 lựa chọn hợp lệ → không vẽ."""
        kq = chay(self.DS + " console.log(JSON.stringify([ttCnDoc({chon_nhanh: {nhan: 5, cau_hoi: ['x'], lua_chon: ['a', 7, '', 'b']}}),"
                  " ttCnDoc({chon_nhanh: {nhan: 'N'.repeat(30), cau_hoi: 'C'.repeat(300), lua_chon: ['1', '2', '3', '4', '5', 'L'.repeat(50)]}}),"
                  " ttCnDoc({chon_nhanh: {nhan: 'A', lua_chon: [1, null]}}), ttCnDoc({chon_nhanh: 'Có'}), ttCnDoc({}), ttCnDoc(null),"
                  " ttCnDoc({chon_nhanh: ['😀'.repeat(45)]}).lua_chon[0].length]));")
        self.assertEqual(kq[0], {"nhan": "", "cau_hoi": "", "lua_chon": ["a", "b"]})
        self.assertEqual((len(kq[1]["nhan"]), len(kq[1]["cau_hoi"]), kq[1]["lua_chon"]), (20, 200, ["1", "2", "3", "4"]))
        self.assertEqual(kq[2:6], [None, None, None, None])
        self.assertEqual(kq[6], 80)                                                               # 40 emoji = 80 đơn vị UTF-16, không cắt đôi

    def test_pd58_cn_h_loc_dao_chieu(self):
        """CPO T707-D-LOC (CDA 45.2 NÊN): giao diện bỏ ký tự điều khiển / đảo chiều ở 03 khóa như máy chủ (`congai._RE_DIEU_KHIEN`) –
        tin mảng cũ lưu từ 3713562 chưa lọc."""
        kq = chay(self.DS + r" console.log(JSON.stringify(ttCnDoc({chon_nhanh: {nhan: 'AB‮C‏D', cau_hoi: 'x\u0007y⁦z w',"
                  r" lua_chon: ['m‮n', '​']}})));")
        self.assertEqual(kq, {"nhan": "AB C D", "cau_hoi": "x y z w", "lua_chon": ["m n"]})
        from maychu.hethong.mohinh import congai
        js = kn_node.doc("app.js")
        mau = re.search(r"const TT_CN_DK = /(\[[^\]]*\])/g;", js).group(1)
        gd = re.compile(mau)                                                                      # \x, \u – Python đọc như JS
        self.assertEqual([c for c in range(0x2100) if gd.match(chr(c))], [c for c in range(0x2100) if congai._RE_DIEU_KHIEN.match(chr(c))])

    def test_pd58_cn_h_chi_tin_ai_cuoi(self):
        kq = chay(self.DS + " const a = ds(['Có']); const b = ds(['Có'], [{id: 'q2', vai: 'nguoi', noidung: 'Tiếp'}]);"
                  " const c = ds(['Có'], [{id: 'a2', vai: 'ai', noidung: 'Sau'}]);"
                  " console.log(JSON.stringify([ttCnHtml(a[1], a), ttCnHtml(b[1], b), ttCnHtml(c[1], c), ttCnHtml(a[1])]));")
        self.assertIn('class="tt-cn"', kq[0])
        self.assertEqual(kq[1:], ["", "", ""])                                                   # có tin sau / không có danh sách → không vẽ

    def test_pd58_cn_h_gan_tinhtml_gui(self):
        """tinHtml gọi ttCnHtml(x, arguments[2]) sau chip tệp; bấm lựa chọn gửi đúng chữ như tin người dùng; "Ý khác…" đưa con trỏ vào ô nhập;
        đang gửi thì bỏ hàng nút của tin AI cũ."""
        js = kn_node.doc("app.js")
        th = js[js.index("function tinHtml(x) {"):js.index("function veTin(ds, giu)")]
        self.assertLess(th.index("xdChip(x)"), th.index("(typeof ttCnHtml === 'function' ? ttCnHtml(x, arguments[2]) : '')"))
        self.assertLess(th.index("ttCnHtml(x, arguments[2])"), th.index("'<div class=\"tn-meta\""))
        self.assertIn("if ('cn' in d) { guiTin(d.cn); return; }", js)
        self.assertIn("if ('cnKhac' in d) { const o = $('#tc-o'); if (o) o.focus(); return; }", js)
        g = js[js.index("async function guiTin(chu) {"):]
        self.assertIn("$('#ds-tin').innerHTML = cu.map(tinHtml).join('') + toi + htmlChay(); if (typeof ttCnBo === 'function') ttCnBo();", g[:900])

    def test_pd58_cn_css(self):
        """Bản vẽ chat.js dòng 196: viền trên --ke, đệm trên 10, khe 08; nhãn viền --ke bo 6, chữ --phu 700 – cỡ 11 của bản vẽ → 12
        (Quychuan 06 cỡ, như CPO SUA-T707-1 (b)); "Ý khác…" chữ --phu; điện thoại nút ≥ 44 (Quychuan dòng 447); 0 vạch trái."""
        html = kn_node.doc("index.html")
        self.assertEqual(luat(html, ".tt-cn"), ["align-self:stretch;border-top:1px solid var(--ke);padding-top:10px;display:flex;flex-direction:column;gap:8px"])
        self.assertEqual(luat(html, ".tt-cn-dau"), ["display:flex;gap:8px;align-items:center;font-size:13px"])
        self.assertEqual(luat(html, ".tt-cn-nhan"), ["flex:none;font-size:12px;font-weight:700;color:var(--phu);border:1px solid var(--ke);"
                                                     "border-radius:6px;padding:1px 6px"])
        self.assertEqual(luat(html, ".tt-cn-ds"), ["display:flex;flex-wrap:wrap;gap:8px"])
        self.assertEqual(luat(html, ".tt-cn-khac"), ["color:var(--phu)"])
        self.assertEqual(luat(html, ".mb .tt-cn .chip"), ["height:44px"])


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD58Moc(unittest.TestCase):
    """Cụm c – thanh mốc câu hỏi (BV #14; TC_moc đã duyệt; Quychuan "Thanh mốc câu hỏi"; chữ ĐÃ DUYỆT CHU_TC '13')."""

    def test_pd58_moc_chu(self):
        """Chữ mốc: bỏ phần trích "> " đầu câu (cụm b), gộp khoảng trắng; thoát ký tự ở danh sách."""
        kq = chay("console.log(JSON.stringify([ttMocChu('> Dòng trích\\n> dòng 2\\n\\nHôm qua   nạp\\nbao nhiêu lô?'), ttMocChu('Câu thường'),"
                  " ttMocChu('> chỉ trích'), ttMocDs(['<b>a</b>', 'b'], 1, 'tt-moc-ds')]));")
        self.assertEqual(kq[:3], ["Hôm qua nạp bao nhiêu lô?", "Câu thường", "chỉ trích"])
        self.assertIn("&lt;b&gt;a&lt;/b&gt;", kq[3])
        self.assertEqual(re.findall(r'class="(tt-moc-muc[^"]*)" data-moc="(\d)"', kq[3]), [("tt-moc-muc", "0"), ("tt-moc-muc on", "1")])

    def test_pd58_moc_hai_tro_len(self):
        """≥ 02 câu hỏi mới hiện: máy tính vạch (câu đang xem dài, xanh); điện thoại nút "≡ nn/nn" nhãn '13'."""
        kq = chay("console.log(JSON.stringify([ttMocVach(1, 0), ttMocVach(3, 2), ttMocNut(1, 0), ttMocNut(3, 1)]));")
        self.assertEqual((kq[0], kq[2]), ("", ""))
        self.assertEqual(kq[1].count("<i"), 3)
        self.assertEqual(re.findall(r"<i( class=\"on\")?", kq[1]), ["", "", ' class="on"'])
        self.assertIn('aria-label="Câu hỏi trong cuộc trò chuyện"', kq[1])
        self.assertIn('aria-label="Câu hỏi trong cuộc trò chuyện"', kq[3])
        self.assertIn("lucide-list", kq[3])
        self.assertIn("<span>02/03</span>", kq[3])
        self.assertIn("data-moc-mo", kq[3])

    def test_pd58_moc_css(self):
        """Lề phải cho thanh mốc: .tc-than đệm phải theo khổ khi có mốc (QĐ753 ảnh 419 A: khe 19 / 16 tới vạch – thay 24 + 28 theo Quychuan dòng 445 cũ;
        hình học ở test_sua_moc753); vạch #858B94 (--vien) / #1456F0 (--xanh)."""
        html = kn_node.doc("index.html")
        self.assertEqual(luat(html, "#app:not(.mb) #p08 .tc-than.co-moc"), ["padding-right:max(64px,calc((100% - 860px)/2 + 40px))"])   # QĐ753 (trước 52)
        self.assertIn(".tc-than{flex:1;padding:24px;", html)
        self.assertEqual(luat(html, ".tt-moc i"), ["display:block;width:12px;height:2px;border-radius:1px;background:var(--vien)"])
        self.assertEqual(luat(html, ".tt-moc i.on"), ["width:20px;background:var(--xanh)"])
        self.assertEqual(luat(html, ".tt-moc-muc.on"), ["background:var(--xam);font-weight:600;color:var(--xanh-chu)"])
        js = kn_node.doc("app.js")
        self.assertIn("TT_MOC_GIU = 260", js)                                                   # Phieudung PD58: giữ 260 ms mới hiện danh sách
        self.assertIn("setTimeout(() => e.classList.remove('nhay'), 1200);", js)                 # nháy 1,2 giây


class KiemPD58Css(unittest.TestCase):
    def setUp(self):
        self.html = kn_node.doc("index.html")

    def test_pd58_an_khi_nghi(self):
        """QĐ434: hàng nút ẩn lúc nghỉ, hiện khi rê chuột (máy tính) / chạm (.mo – điện thoại) / tiêu điểm phím."""
        self.assertEqual(luat(self.html, ".tn-hang"), ["display:flex;align-items:center;gap:2px;font-size:12px;color:var(--phu);"
                                                       "opacity:0;pointer-events:none"])
        self.assertEqual(luat(self.html, ".tn-meta .tt-gio,.tn-meta .tt-nut,.tn-meta .tt-gian,.tn-meta .tt-cx"), ["display:none"])
        self.assertIn("#app:not(.mb) .tn.toi:hover .tn-hang,.tn.toi:focus-within .tn-hang,.tn.toi.mo .tn-hang{opacity:1;pointer-events:auto}",
                      self.html)
        self.assertEqual(luat(self.html, ".tn.toi"), ["flex-direction:column;align-items:flex-end;gap:4px"])

    def test_pd58_trich_css(self):
        """QĐ747: nền --xam, bo 8, cách ô nhập 8 px, CÙNG mép trái / phải ô nhập (.tc-nhap lề 24 / điện thoại 12, rộng tối đa 860)."""
        self.assertEqual(luat(self.html, ".tt-trich"), ["display:flex;align-items:flex-start;gap:10px;box-sizing:border-box;"
                         "margin:0 24px 8px;max-width:860px;align-self:center;width:calc(100% - 48px);padding:8px 6px 8px 12px;"
                         "border-radius:8px;background:var(--xam);color:var(--phu);font-size:13px;line-height:1.5"])
        self.assertEqual(luat(self.html, ".mb .tt-trich"), ["margin:0 12px 8px;width:calc(100% - 24px)"])
        self.assertIn(".tc-nhap{display:flex;align-items:center;gap:8px;margin:0 24px 20px;border:1px solid var(--vien);border-radius:14px;"
                      "padding:6px 6px 6px 8px;max-width:860px;align-self:center;width:calc(100% - 48px)}", self.html)
        self.assertIn(".mb .tc-nhap{margin:0 12px 14px;width:calc(100% - 24px)}", self.html)
        self.assertIn("@keyframes tt-nhay{", self.html)                                        # bấm khối trích → tin gốc nháy 1,2 giây
        self.assertIn(".tn.nhay>.tn-noi{animation:tt-nhay 1.2s ease-out}", self.html)

    def test_pd58_bo_trich_390_44(self):
        """CDO SOAT-T707-ABC-KQ L1 (CPO SUA-T707-1 (a), Quychuan dòng 447): nút bỏ trích điện thoại 44 – luật cũ ".mb .tt-trich-bo"
        (0,2,0) đứng trước ".nut-ico.nho{28}" (0,2,0) nên bị đè, đo 28 × 28. Luật 44 phải mạnh hơn (0,3,0)."""
        self.assertEqual(luat(self.html, ".mb .tt-trich .tt-trich-bo"), ["width:44px;height:44px"])
        self.assertEqual(luat(self.html, ".mb .tt-trich-bo"), [])
        self.assertIn('class="nut-ico nho tt-trich-bo"', kn_node.doc("app.js"))                  # nút vẫn mang .nho (28 ở máy tính)
        self.assertIn(".nut-ico.nho{width:28px;height:28px}", self.html)

    def test_pd58_sau_co_chu(self):
        """CPO SUA-T707-1 (b) (Quychuan dòng 110, 121 – chỉ 06 cỡ 28 · 20 · 16 · 14 · 13 · 12): chữ đầu tấm trượt mốc 16 (bản vẽ ghi 15 – CDO nhận lỗi);
        mọi luật CHỮ mới T7-07 không dùng cỡ khác. Biểu tượng cảm xúc (.tt-cx-*: 15 đã chọn, 18 bảng chọn) là hình theo bản vẽ chat.js
        dòng 149, 306 – không phải chữ, không xét ở đây."""
        self.assertEqual(luat(self.html, ".tt-truot-dau"), ["display:flex;align-items:center;padding:8px 16px 8px 20px;font-size:16px"])
        moi = [x for x in re.findall(r"[^{}]*\.(?:tn-hang|tt-[a-z-]+)[^{}]*\{[^}]*\}", self.html) if ".tt-cx-" not in x.split("{")[0]]
        self.assertGreater(len(moi), 10)
        co = {int(x) for luat_moi in moi for x in re.findall(r"font-size:(\d+)px", luat_moi)}
        self.assertLessEqual(co, {28, 20, 16, 14, 13, 12}, co)

    def test_pd58_qd575_dien_thoai(self):
        """0 vạch trái (QĐ575) ở mọi luật mới T7-07; nút điện thoại ≥ 44 (Tasklist T7-07 tiêu chí)."""
        moi = re.findall(r"[^{}]*\.(?:tn-hang|tt-[a-z-]+)[^{}]*\{[^}]*\}", self.html)
        self.assertTrue(moi)
        self.assertEqual([x for x in moi if re.search(r"border-left|border-inline-start|box-shadow:[^;}]*inset", x)], [])
        self.assertIn(".mb .tn.mo .tn-hang .nut-ico,.mb .tn.mo .tn-meta .nut-ico,.mb .tt-cx-ds button{width:44px;height:44px}", self.html)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD58DuongThat(NenCX):
    """Hợp đồng 02 đầu A25 (QĐ738 (1)): thân do hàm giao diện ttCx tạo → POST nguyên thân lên máy chủ thật → 200, H21 có dòng."""

    def test_pd58_a25_giao_dien_that(self):
        _ht, _t, a = self.cuoc_ai()
        kq = chay("D.tin = [{id: " + json.dumps(a) + ", vai: 'ai', camxuc: null}];"
                  " (async () => { await ttCx(" + json.dumps(a) + ", 'haha'); console.log(JSON.stringify(GOI)); })();")
        duong, than = kq[0]
        r = self.khach().post("/api" + duong, json=than, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"bieutuong": "haha"}), r.text)
        self.assertEqual([(x[1], x[3]) for x in self.h21()], [(a, "haha")])


if __name__ == "__main__":
    unittest.main()
