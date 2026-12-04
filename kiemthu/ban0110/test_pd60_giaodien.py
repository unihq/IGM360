"""Bài kiểm 0.11.0 P16 T7-08 – PD60 nút dừng, phía giao diện (QĐ409; BV #22; bản vẽ đã duyệt 68.Banve_Trochuyen_0110 tc0110.js
dòng 368 – dòng "Đã dừng trả lời." cuối tin AI đã dừng, dòng 399–404 – nút dừng kiểu Claude Code: thường ô vuông xanh
var(--xanh-chu) không nền; rê chuột vòng nền --xam + nhãn nổi "Dừng" + phím "Esc"; đang dừng: loader, khóa; chữ ĐÃ DUYỆT
CHU_TC '7', '8' (QĐ455); A23 của T7-01; CPO T708-LAMRO-CHOT: dòng "Đã dừng trả lời." cho mọi tin AI 'dung' trừ tin kế tiếp là
tin xin duyệt; "Thử lại" ('8' ô 2) thuộc khối lỗi – không làm ở T7-08).

- Nút Dừng (thay nút khóa cũ) + phím Esc khi đang chạy lượt → A23 POST /api/trochuyen/luot/{luot_id}/dung; bấm lại khi đang
  dừng không gọi thêm; lỗi → hộp báo nguyên câu máy chủ (QĐ358), bấm lại được.
- 01 bài đi đường thật (QĐ738 (1)): đường + thân do hàm giao diện tạo → POST lên máy chủ thật → 200 {"trangthai": "dung"}.
0 CLI thật, 0 mạng.
"""
import json
import re
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_giaodien import khoi, luat
from kiemthu.ban0110.test_pd59_giaodien import chay
from kiemthu.ban0110.test_pd60_dung import CHU_404, HDR, NenDung
from maychu.dulieu import maso


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD60Nut(unittest.TestCase):
    def test_pd60_chu_da_duyet(self):
        kq = chay("console.log(JSON.stringify([CHU_TC['7'], CHU_TC['8']]));")
        self.assertEqual(kq, [["Dừng", "Esc"], ["Đã dừng trả lời.", "Thử lại"]])

    def test_pd60_nut_hai_dang(self):
        """Thường: ô vuông 14 tô var(--xanh-chu), bo 2,5 (bản vẽ dòng 400); đang dừng: loader var(--xanh-chu) 16."""
        kq = chay("console.log(JSON.stringify([tdNutHtml(false), tdNutHtml(true), tdNhanHtml()]));")
        thuong, dang, nhan = kq
        self.assertEqual(thuong, '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14">'
                                 '<rect x="1" y="1" width="12" height="12" rx="2.5" fill="var(--xanh-chu)"/></svg>')
        self.assertIn("lucide-loader", dang)
        self.assertIn("color:var(--xanh-chu)", dang)
        self.assertEqual(nhan, "Dừng<kbd>Esc</kbd>")

    def test_pd60_dung_goi_a23(self):
        """Đang chạy lượt → A23 đúng đường, thân {}; bấm lại khi đang dừng → 0 lệnh thêm; chưa chạy / không có lượt → 0 lệnh."""
        kq = chay("(async () => { S.tc = 'co'; LUOT.id = 'l1'; await tdDung(); S.tc = 'dang'; LUOT.id = null; await tdDung();"
                  " LUOT.id = 'l1'; await tdDung(); const d1 = tdDangDung(); await tdDung();"
                  " LUOT.id = 'l2'; const d2 = tdDangDung(); console.log(JSON.stringify({GOI, BAO, d1, d2})); })();")
        self.assertEqual(kq["GOI"], [["/trochuyen/luot/l1/dung", {}]])
        self.assertEqual(kq["BAO"], [])
        self.assertTrue(kq["d1"])                                          # chờ sự kiện `dung` của luồng – nút giữ loader, khóa
        self.assertFalse(kq["d2"])                                         # lượt mới → nút về ô vuông

    def test_pd60_dung_loi(self):
        """Lỗi (409 lượt đã xong – câu QĐ358) → hộp báo nguyên câu; thôi trạng thái đang dừng, bấm lại được."""
        kq = chay("(async () => { S.tc = 'dang'; LUOT.id = 'l1'; LOI = new Error(" + json.dumps(CHU_404) + "); await tdDung();"
                  " const d = tdDangDung(); LOI = null; await tdDung(); console.log(JSON.stringify({GOI, BAO, d})); })();")
        self.assertEqual(len(kq["GOI"]), 2)
        self.assertEqual(kq["BAO"], [[CHU_404 + ".", "loi"]])
        self.assertFalse(kq["d"])

    def test_pd60_da_dung_ba_truong_hop(self):
        """CPO T708-LAMRO-CHOT: (a) người bấm Dừng, (b) máy chủ chặn công cụ lạ → hiện "Đã dừng trả lời."; (c) dừng chờ duyệt
        (tin kế tiếp là xin_duyet) → không hiện; tin 'xong', tin người dùng → không hiện."""
        ai = {"id": "a1", "vai": "ai", "noidung": "Phần đầu", "trangthai": "dung"}
        xin = {"id": "s1", "vai": "hethong", "noidung": "", "trangthai": "dung", "phu": {"loai": "xin_duyet"}}
        hoi = {"id": "q2", "vai": "nguoi", "noidung": "Câu sau"}
        kq = chay("const A = " + json.dumps(ai) + ", X = " + json.dumps(xin) + ", Q = " + json.dumps(hoi) + ";"
                  " console.log(JSON.stringify([tdDaDung(A, [A], 0), tdDaDung(A, [A, Q], 0), tdDaDung(A, [A, X], 0),"
                  " tdDaDung({...A, trangthai: 'xong'}, [A], 0), tdDaDung({...A, trangthai: null}, [A], 0), tdDaDung(Q, [Q], 0),"
                  " tdDaDung(A, undefined, undefined), tdDungHtml()]));")
        self.assertEqual(kq[:7], [True, True, False, False, False, False, True])
        h = kq[7]
        self.assertTrue(h.startswith('<div class="tn-dung">'))
        self.assertIn("lucide-square", h)
        self.assertIn("color:var(--phu)", h)
        self.assertIn("<span>Đã dừng trả lời.</span>", h)
        self.assertNotIn("Thử lại", h)


class KiemPD60NoiSuKien(unittest.TestCase):
    def setUp(self):
        self.js = kn_node.doc("app.js")
        self.html = kn_node.doc("index.html")
        self.td = khoi(self.js, "// <TUADUNG> ", "// </TUADUNG>")

    def test_pd60_nut_trong_o_nhap(self):
        """Nút khóa cũ ("Đang trả lời", disabled) thay bằng nút Dừng bấm được + nhãn nổi; chỉ hiện khi đang chạy (tc:dang)."""
        self.assertNotIn('title="Đang trả lời"', self.html)
        self.assertIn('<span class="tc-dung-o" data-s="tc:dang"><button type="button" class="nut-tron dung" id="tc-dung" data-tc-dung>'
                      '</button><span class="tc-dung-nhan" aria-hidden="true"></span></span>', self.html)
        self.assertIn("if ('tcDung' in d) { await tdDung(); return; }", self.js)
        luot = khoi(self.js, "function theoLuot(", "\n")
        self.assertIn("if (typeof tdVeNutDung === 'function') tdVeNutDung();", luot)   # lượt mới: nút về ô vuông

    def test_pd60_phim_esc(self):
        """Esc dừng khi đang chạy lượt ở màn 08; có hộp / bảng thả đang mở thì Esc đóng nó trước (không dừng); đăng ký trước bộ Esc chung."""
        self.assertIn("if (ev.key !== 'Escape' || ev.defaultPrevented || S.tc !== 'dang' || !LUOT.id) return;", self.td)
        self.assertIn("const p = $('#p08'); if (!p || p.hidden) return;", self.td)
        self.assertIn("if ($$('.lop').some(e => !e.hidden) || $$('.tha').some(e => !e.hidden)) return;", self.td)
        self.assertIn("ev.preventDefault(); tdDung();", self.td)
        self.assertLess(self.js.index("// <TUADUNG> "), self.js.index("if (ev.key === 'Escape') { dongHop(); dongTha(); ve(); }"))

    def test_pd60_tinhtml(self):
        """tinHtml gắn dòng "Đã dừng trả lời." ngay sau nội dung tin AI (bản vẽ dòng 368), trước "Nguồn"."""
        self.assertIn("+ (typeof tdDaDung === 'function' && tdDaDung(x, arguments[2], arguments[1]) ? tdDungHtml() : '')", self.js)
        t = khoi(self.js, "function tinHtml(", "\n}\n")
        self.assertLess(t.index("veMd(x.noidung)"), t.index("tdDaDung("))
        self.assertLess(t.index("tdDaDung("), t.index("huNguon(x)"))

    def test_pd60_css(self):
        """Nút: không nền lúc thường; rê / tiêu điểm: nền --xam + viền trong --ke, nhãn nổi 12 px (bản vẽ dòng 403–404); dòng đã dừng 13 px --phu."""
        self.assertEqual(luat(self.html, ".nut-tron.dung"), ["background:transparent;border:0"])
        self.assertEqual(luat(self.html, ".nut-tron.dung:hover:not(:disabled),.nut-tron.dung:focus-visible"),
                         ["background:var(--xam);box-shadow:inset 0 0 0 1px var(--ke)"])
        self.assertEqual(luat(self.html, ".nut-tron.dung:disabled"), ["cursor:progress"])
        self.assertEqual(luat(self.html, ".tc-dung-o"), ["position:relative;display:inline-flex;flex:none"])
        self.assertIn(".tc-dung-nhan{position:absolute;bottom:44px;right:-6px;white-space:nowrap;background:var(--khoi);color:var(--chu);"
                      "border:1px solid var(--ke);box-shadow:0 4px 12px rgba(var(--bong),.15);font-size:12px;border-radius:6px;"
                      "padding:4px 8px;display:none;gap:6px;align-items:center;z-index:5;pointer-events:none}", self.html)
        self.assertIn(".tc-dung-o:hover .tc-dung-nhan,.tc-dung-o:focus-within .tc-dung-nhan{display:flex}", self.html)
        self.assertIn(".tc-dung-nhan kbd{border:1px solid var(--vien);border-radius:4px;padding:0 4px;font:inherit;font-size:12px;color:var(--phu)}",
                      self.html)
        self.assertEqual(luat(self.html, ".tn-dung"), ["display:flex;align-items:center;gap:6px;font-size:13px;color:var(--phu)"])
        self.assertIn(".mb .tc-dung-nhan{display:none!important}", self.html)    # điện thoại: không rê chuột, không phím Esc

    def test_pd60_nut_tron_390_44(self):
        """CPO SUA-T708-1 (2): điện thoại nút tròn ô nhập (Gửi, Dừng) 44 × 44 – ảnh TC_dung_390 (QĐ448), P16_trich_390 (QĐ747),
        Quychuan dòng 447 (≥ 44); máy tính giữ 38 (điểm 36 / 38 ở Hàng chờ anh)."""
        self.assertEqual(luat(self.html, ".mb .nut-tron"), ["width:44px;height:44px"])
        self.assertIn(".nut-tron{width:38px;height:38px;", self.html)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD60DuongThat(NenDung):
    """Hợp đồng 02 đầu A23 (QĐ738 (1)): đường + thân do tdDung tạo → POST nguyên lên máy chủ thật."""

    def test_pd60_a23_giao_dien_that(self):
        ma = self.chay_luot()
        kq = chay("(async () => { S.tc = 'dang'; LUOT.id = " + json.dumps(ma) + "; await tdDung(); console.log(JSON.stringify(GOI)); })();")
        duong, than = kq[0]
        r = self.api(maso.tao()).post("/api" + duong, json=than, headers=HDR)
        self.assertEqual((r.status_code, r.json()["detail"]), (404, CHU_404))
        r = self.api().post("/api" + duong, json=than, headers=HDR)
        self.assertEqual((r.status_code, r.json()), (200, {"trangthai": "dung"}))
        lt = self.cho_xong(ma)
        self.assertEqual([e["loai"] for e in lt.su_kien if e["loai"] in ("xong", "dung", "loi")], ["dung"])
        ai = [t for t in self.tin() if t[1] == "ai"]
        self.assertEqual([t[3] for t in ai], ["dung"])                    # tin AI 'dung' → giao diện vẽ "Đã dừng trả lời." (a)
        r = self.api().post("/api" + duong, json=than, headers=HDR)
        self.assertEqual(r.status_code, 409)
        bao = chay("(async () => { S.tc = 'dang'; LUOT.id = 'x'; LOI = new Error(" + json.dumps(r.json()["detail"]) + "); await tdDung();"
                   " console.log(JSON.stringify(BAO)); })();")
        self.assertEqual(bao, [[CHU_404 + ".", "loi"]])


if __name__ == "__main__":
    unittest.main()
