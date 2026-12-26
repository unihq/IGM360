"""Bài kiểm 0.11.0 P16 T7-08 – PD59 tua lại, phía giao diện (QĐ450; BV #19; bản vẽ đã duyệt 68.Banve_Trochuyen_0110
tc0110.js dòng 374 – hàng nút tin người dùng "giờ · Tua lại · Trích dẫn · Sao chép", dòng 441–442 – hộp tua lại; chữ ĐÃ DUYỆT
CHU_TC '4c', '11' (QĐ455); câu 409 / 404 / 400 do máy chủ trả – QĐ750, QĐ752; A24 của T7-02; Tasklist_0110 cụm ⑦ T7-08).

- Nút "Tua lại từ câu này" (icon rotate-ccw) chỉ dưới tin người dùng, đứng sau giờ, trước Trích dẫn.
- Hộp hỏi cùng kiểu hộp xóa đã duyệt (.hop · .hop-dau · .hop-than · .hop-chan; Hủy · Tua lại); mở thì tiêu điểm vào "Hủy",
  Esc / Hủy / ✕ đóng hộp và trả tiêu điểm về nút đã mở (như SUA-T507, WCAG 2.4.3).
- Bấm "Tua lại" → A24 POST /api/trochuyen/tin/{id}/tualai → tải lại cuộc → câu hỏi về ô nhập (khối trích "> " về khối trích).
  Lỗi → hộp báo hiện nguyên câu máy chủ (cau()), không tải lại, ô nhập giữ nguyên.
- 01 bài đi đường thật (QĐ738 (1)): đường + thân do hàm giao diện tạo → POST lên máy chủ thật → 200 / 409 câu QĐ750.
Chạy khối `// <THAOTAC>` + `// <TUADUNG>` thật bằng node; 0 CLI thật, 0 mạng.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_giaodien import chu_tc, khoi
from kiemthu.ban0110.test_pd59_tua_lai import CHU_DANG_CHAY, H, NenTua
from maychu.hethong.mohinh import trochuyen

GIA = r"""
const GOI = []; let TRA = null, LOI = null, CHO = null;
async function api(duong, than) { GOI.push([duong, than]); if (CHO) await CHO; if (LOI) throw LOI; return TRA || {}; }
const BAO = []; function bao(c, k) { BAO.push([c, k]); }
const D = {tin: [], htId: null};
const S = {tc: 'co'};
const LUOT = {id: null};
const MO = []; async function moHt(id) { MO.push(id); }
let DONG = 0; function dongHop() { DONG++; }
const crypto = globalThis.crypto || require('crypto').webcrypto;
"""


def chay(ma_sau: str, js=None):
    js = js if js is not None else kn_node.doc("app.js")
    i = js.index("const svgLucide = ")
    ma = (kn_node.doc("icon.js") + "\n" + GIA + kn_node.dau_app(js)
          + js[i:js.index("</svg>';", i) + len("</svg>';")] + "\n"
          + "const CHU_TC = " + chu_tc(js) + ";\n"
          + khoi(js, "// <THAOTAC> ", "// </THAOTAC>") + "\n"
          + khoi(js, "// <TUADUNG> ", "// </TUADUNG>") + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "td.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


TOI = {"id": "q1", "vai": "nguoi", "noidung": "Hôm qua nạp bao nhiêu lô, lỗi gì?", "luc": "2026-11-25T21:04:00+07:00"}
AI = {"id": "a1", "vai": "ai", "noidung": "Hôm qua nạp 12 lô.", "luc": "2026-11-25T21:04:30+07:00", "camxuc": None}
C4C = ["Tua lại từ câu này?", "Xóa câu này và mọi thứ bên dưới, kể cả tệp? Không lấy lại được. Câu hỏi sẽ quay về ô nhập để sửa rồi gửi lại.",
       "Hủy", "Tua lại"]


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD59Nut(unittest.TestCase):
    def test_pd59_chu_da_duyet(self):
        """Chữ '4c' và '11' ô 3 đúng bảng chữ ĐÃ DUYỆT (QĐ455 cột A; C16 = B "Xóa hẳn" QĐ450)."""
        kq = chay("console.log(JSON.stringify([CHU_TC['4c'], CHU_TC['11'][2]]));")
        self.assertEqual(kq, [C4C, "Tua lại từ câu này"])

    def test_pd59_nut_tren_tin_nguoi(self):
        """Tin người dùng: giờ · Tua lại (rotate-ccw) · Trích dẫn · Sao chép (bản vẽ dòng 374); tin AI 0 nút tua lại; id thoát ký tự."""
        kq = chay("console.log(JSON.stringify([ttHang(" + json.dumps(TOI) + "), ttAi(" + json.dumps(AI) + "),"
                  " ttHang({id: 'x\"<', vai: 'nguoi', noidung: 'a'})]));")
        h, ai, x = kq
        self.assertIn('aria-label="Tua lại từ câu này" title="Tua lại từ câu này" data-tua-tin="q1"', h)
        self.assertIn("lucide-rotate-ccw", h)
        self.assertLess(h.index("tt-gio"), h.index("data-tua-tin"))
        self.assertLess(h.index("data-tua-tin"), h.index("data-trich-tin"))
        self.assertLess(h.index("data-trich-tin"), h.index("data-chep-tin"))
        self.assertNotIn("data-tua-tin", ai)
        self.assertIn('data-tua-tin="x&quot;&lt;"', x)

    def test_pd59_hop_cung_kieu_hop_xoa(self):
        """Hộp hỏi: cùng lớp hộp xóa đã duyệt; icon rotate-ccw · tiêu đề · ✕ "Đóng" · thân · Hủy (data-dong) · Tua lại (nút chính)."""
        kq = chay("console.log(JSON.stringify([tdHopHtml('q1'), tdHopHtml('x\"<')]));")
        h = kq[0]
        self.assertTrue(h.startswith('<div class="hop" role="dialog" aria-modal="true" aria-labelledby="tua-t"><div class="hop-dau">'))
        self.assertIn('<b id="tua-t" class="f1">Tua lại từ câu này?</b>', h)
        self.assertIn('data-dong aria-label="Đóng"', h)
        self.assertIn('<div class="hop-than t13">' + C4C[1] + '</div>', h)
        chan = h.split('<div class="hop-chan">')[1]
        self.assertTrue(chan.startswith('<button type="button" class="btn btn-phu" data-dong>Hủy</button>'))
        self.assertIn('<button type="button" class="btn btn-chinh" data-tua-ok="q1">', chan)
        self.assertTrue(chan.split('data-tua-ok="q1">')[1].endswith("Tua lại</button></div></div>"))
        self.assertEqual(h.count("lucide-rotate-ccw"), 2)                  # đầu hộp + nút chính (bản vẽ dòng 442)
        self.assertIn('data-tua-ok="x&quot;&lt;"', kq[1])

    def test_pd59_tua_goi_a24(self):
        """Bấm "Tua lại" → A24 đúng đường, thân {} → tải lại cuộc → câu hỏi về ô nhập; bấm 02 lần liền chỉ gọi 01 lần."""
        kq = chay("D.tin = [" + json.dumps(TOI) + "]; D.htId = 'h1'; let ONHAP = null; tdVeONhap = nd => { ONHAP = nd; };"
                  " (async () => { let mo; CHO = new Promise(r => { mo = r; }); const p = tdTua('q1'); await tdTua('q1'); mo(); await p;"
                  " console.log(JSON.stringify({GOI, MO, ONHAP, DONG, BAO})); })();")
        self.assertEqual(kq["GOI"], [["/trochuyen/tin/q1/tualai", {}]])
        self.assertEqual(kq["MO"], ["h1"])
        self.assertEqual(kq["ONHAP"], TOI["noidung"])
        self.assertEqual(kq["DONG"], 1)                                     # đóng hộp trước khi gọi
        self.assertEqual(kq["BAO"], [])

    def test_pd59_tua_loi_bao_nguyen_cau(self):
        """409 / 404 / 400 → hộp báo hiện nguyên câu máy chủ (QĐ750, QĐ752), không tải lại, ô nhập không đổi; lỗi xong bấm lại được."""
        kq = chay("D.tin = [" + json.dumps(TOI) + "]; D.htId = 'h1'; let ONHAP = null; tdVeONhap = nd => { ONHAP = nd; };"
                  " (async () => { LOI = new Error(" + json.dumps(CHU_DANG_CHAY) + "); await tdTua('q1');"
                  " LOI = new Error('Tin không còn'); await tdTua('q1'); LOI = null; await tdTua('khong-co');"
                  " console.log(JSON.stringify({GOI, MO, ONHAP, BAO})); })();")
        self.assertEqual(len(kq["GOI"]), 2)                                 # tin không có trong cuộc đang xem → 0 lệnh gọi
        self.assertEqual(kq["MO"], [])
        self.assertIsNone(kq["ONHAP"])
        self.assertEqual(kq["BAO"], [[CHU_DANG_CHAY, "loi"], ["Tin không còn.", "loi"]])

    def test_pd59_ve_o_nhap_tach_trich(self):
        """Câu hỏi gửi kèm trích dẫn ("> " – ttGhep T7-07) tua lại → phần trích về khối trích, câu hỏi về ô nhập; gửi lại ra đúng chữ cũ."""
        goc = "> dòng 1\n> \n> dòng 3\n\nCâu hỏi tiếp?"
        kq = chay("const a = tdTach(" + json.dumps(goc) + "), b = tdTach('Câu thường'), c = tdTach('> chỉ có trích');"
                  " TT.trich = {id: '', chu: a.trich}; const lai = ttGhep(a.hoi);"
                  " console.log(JSON.stringify({a, b, c, lai})); ")
        self.assertEqual(kq["a"], {"trich": "dòng 1\n\ndòng 3", "hoi": "Câu hỏi tiếp?"})
        self.assertEqual(kq["b"], {"trich": None, "hoi": "Câu thường"})
        self.assertEqual(kq["c"], {"trich": None, "hoi": "> chỉ có trích"})  # không đúng khuôn ttGhep → giữ nguyên
        self.assertEqual(kq["lai"], goc)


class KiemPD59NoiSuKien(unittest.TestCase):
    def setUp(self):
        self.js = kn_node.doc("app.js")

    def test_pd59_bam_va_tieu_diem(self):
        """Bộ bấm gọi đúng hàm; mở hộp tiêu điểm vào "Hủy"; Esc / Hủy / ✕ trả tiêu điểm về nút đã mở (đăng ký trước bộ Esc chung)."""
        self.assertIn("if (d.tuaTin) { tdHopTua(d.tuaTin, t); return; }", self.js)
        self.assertIn("if (d.tuaOk) { await tdTua(d.tuaOk); return; }", self.js)
        td = khoi(self.js, "// <TUADUNG> ", "// </TUADUNG>")
        self.assertIn("mo('h-tua'); const n = $('#h-tua .hop-chan [data-dong]'); if (n) n.focus();", td)
        self.assertIn("const h = $('#h-tua'); if (ev.key !== 'Escape' || !h || h.hidden) return; ev.preventDefault(); dongHop(); tdVeNut();", td)
        self.assertIn("if (ev.target.closest && ev.target.closest('#h-tua [data-dong]')) setTimeout(tdVeNut, 0);", td)
        self.assertLess(self.js.index("// <TUADUNG> "), self.js.index("if (ev.key === 'Escape') { dongHop(); dongTha(); ve(); }"))

    def test_pd59_hop_390_giua_man(self):
        """CDO SOAT-T708 T1: điện thoại hộp tua lại là thẻ giữa màn như hộp xóa (ảnh TC_tua_390, Quychuan dòng 439) – 0 tấm trượt đáy."""
        html = kn_node.doc("index.html")
        self.assertIn(".mb #h-tua{align-items:center;padding:16px}", html)   # cùng số luật .mb #h-p14xoa (bài P14 giữ nguyên)
        self.assertIn(".mb #h-tua .hop{height:auto;max-height:90%;border-radius:14px}", html)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemPD59DuongThat(NenTua):
    """Hợp đồng 02 đầu A24 (QĐ738 (1)): đường + thân do tdTua tạo → POST nguyên lên máy chủ thật."""

    def test_pd59_a24_giao_dien_that(self):
        d = self.dung()
        t1 = d["xoa"][0]
        kq = chay("D.tin = [{id: " + json.dumps(t1) + ", vai: 'nguoi', noidung: 'Câu tua'}]; D.htId = 'h';"
                  " tdVeONhap = () => {}; (async () => { await tdTua(" + json.dumps(t1) + "); console.log(JSON.stringify(GOI)); })();")
        duong, than = kq[0]
        c = self.khach()
        with mock.patch.object(trochuyen.luot, "dang_chay_cua", return_value="l9"):
            r = c.post("/api" + duong, json=than, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, CHU_DANG_CHAY))
        bao = chay("D.tin = [{id: 'q', vai: 'nguoi', noidung: 'x'}]; (async () => { LOI = new Error(" + json.dumps(r.json()["detail"])
                   + "); await tdTua('q'); console.log(JSON.stringify(BAO)); })();")
        self.assertEqual(bao, [[CHU_DANG_CHAY, "loi"]])                    # giao diện hiện nguyên câu máy chủ
        r = c.post("/api" + duong, json=than, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"da_xoa": 5}))


if __name__ == "__main__":
    unittest.main()
