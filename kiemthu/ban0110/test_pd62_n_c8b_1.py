"""Bài kiểm 0.11.0 P17 – N-C8B-1 (QA LUOTA-C8B 18:34; CDO SOAT-N-C8B-1 phương án B; CPO tự áp B, Tasklist Lịch sử 18:50).

Sau khởi động lại (thế hệ máy chủ đổi) trang hiện hộp P17-06 – loại thông tin, giữ tới khi bấm ✕ (QĐ667), nằm trên dải ô nhập cách 08
(Quychuan dòng 211) – che tin cuối "Câu trả lời bị ngắt…" (luot.py dòng 25). Cách B (cùng cách N2): gọi hcChuaBao khi hiện P17-06; hàng
chờ trống thì chừa chỗ dưới tin cuối (#ds-tin) để tin nằm trên hộp, khe ≥ 08; hộp đóng → bỏ chỗ chừa. 0 chữ mới, 0 bản vẽ mới.
"""
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110 import test_pd62_sua_t804_gd as sg
from kiemthu.ban0110.test_pd62_t804_giaodien import chay


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemGoiKhiP1706(unittest.TestCase):
    def test_the_he_doi_goi_chua_cho(self):
        o = chay("let n = 0; hcChuaBao = () => { n++; }; HC.ht = 'h1'; HC.theHe = 't1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}];"
                 " HC.chu = {a: 'A'}; hcTuXem('h1', {hang_cho: [], the_he: 't2'}); return n;")
        self.assertEqual(o["kq"], 1)
        self.assertEqual([b[1] for b in o["bao"]], ["thongtin"])                         # P17-06 loại thông tin

    def test_khong_mat_cau_khong_goi(self):
        o = chay("let n = 0; hcChuaBao = () => { n++; }; HC.ht = 'h1'; HC.theHe = 't1'; HC.ds = [];"
                 " hcTuXem('h1', {hang_cho: [], the_he: 't1'}); return n;")
        self.assertEqual((o["kq"], o["bao"]), (0, []))


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemChuaDuoiTinCuoi(unittest.TestCase):
    chay = sg.KiemChuaBao.chay
    NEN = ("const b = {hidden: false, getBoundingClientRect: () => ({top: 443})};"
           " const h = {style: {}, lastElementChild: null}; const t = {style: {}};"
           " const c = {getBoundingClientRect: () => ({bottom: 505 - (parseFloat(t.style.paddingBottom) || 0)})};"
           " t.lastElementChild = c; PHAN['#tb-msg'] = b; PHAN['#hc-ds'] = h; PHAN['#ds-tin'] = t;")

    def test_hang_rong_chua_duoi_tin_cuoi_roi_bo(self):
        o = self.chay(self.NEN + " hcChuaBao(); const pad = t.style.paddingBottom, cuoi = c.getBoundingClientRect().bottom;"
                      " b.hidden = true; MO_GOI.f(); console.log(JSON.stringify({pad, cuoi, hc: h.style.paddingBottom || '', sau: t.style.paddingBottom}));")
        self.assertEqual((o["pad"], o["hc"]), ("70px", ""))                               # 505 + 08 − 443, chừa ở vùng tin
        self.assertLessEqual(o["cuoi"] + 8, 443)                                         # tin cuối trên hộp, khe ≥ 08
        self.assertEqual(o["sau"], "")                                                   # bấm ✕ → bỏ chỗ chừa

    def test_hang_co_cau_van_chua_duoi_hang(self):   # N2 giữ nguyên: còn câu chờ → chừa dưới hàng chờ, vùng tin không đổi
        o = self.chay(self.NEN.replace("lastElementChild: null", "lastElementChild: {getBoundingClientRect: () => ({bottom: 400})}")
                      + " hcChuaBao(); console.log(JSON.stringify({hc: h.style.paddingBottom || '', tin: t.style.paddingBottom || ''}));")
        self.assertEqual(o, {"hc": "", "tin": ""})                                       # câu chờ không đè → không chừa


if __name__ == "__main__":
    unittest.main()
