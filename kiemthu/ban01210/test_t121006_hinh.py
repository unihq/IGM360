"""T1210-06: các lỗi hình của màn 03, 04 (nhãn trục, cột Drive, thẻ đếm, bảng số rộng hơn thẻ, bố cục không đổi khi bấm nút)."""
import re
import unittest
from pathlib import Path

from kiemthu.ban0129 import test_t129m4_man04 as man04

GOC = Path(__file__).resolve().parents[2] / "maychu/web/giaodien"
BANG = """const mo = (lop, tong, rong, dataset = {}) => { const them = [], ngang = [], o = {n: ['1.234.567,80\\u00a0MYR · 9.876\\u00a0VND', 'Kho\\u00a0hàng']}, chu = c => ({textContent: c, dataset: {}}), dau = ['Ghi vào', 'Hàng', 'Quảng cáo GMV Max'].map(chu), hang = [0, 1].map(() => ({children: ['a', '1', '2'].map(chu)}));
  const k = {clientWidth: 300, classList: {add: x => ngang.push(x)}}, t = {className: lop, dataset, parentElement: k, classList: {add: x => them.push(x), contains: x => lop.split(' ').includes(x)}, getBoundingClientRect: () => ({width: rong[Math.min(them.length, rong.length - 1)]}),
    querySelector: x => x === 'tr.c' && tong ? hang[1] : null, querySelectorAll: x => x === 'th' ? dau : x === 'tbody tr' ? hang : [o]};
  let i; getComputedStyle = () => ({paddingLeft: '10px', paddingRight: '10px'}); document.createTreeWalker = x => (i = 0, {get currentNode() { return {get data() { return x.n[i - 1]; }, set data(v) { x.n[i - 1] = v; }}; }, nextNode: () => ++i <= x.n.length});
  cnaBangVua({querySelectorAll: () => [t]}); return [them, ngang, o.n, hang.map(h => h.children.map(x => x.dataset.t || ''))]; }, R = [390, 380, 370, 360, 360];
console.log(JSON.stringify({tong: [[280], [290, 280], R].map(r => mo('cna-bg td', 1, r)), le: [[280], [290, 280], [330, 310, 280], R].map(r => mo('cna-bg td', 0, r)), so: [[280], [290, 280], [330, 310, 280], R].map(r => mo('cna-bg dc', 0, r)), dt: [[280], [290, 280], [330, 310, 280], R].map(r => mo('cna-bg dc', 0, r, {khoi: ''}))}));"""


class KiemHinh(unittest.TestCase):
    def setUp(self):
        self.css, self.js = ((GOC / t).read_text(encoding="utf-8") for t in ("index.html", "app.js"))

    def test_bang_rong_hon_the(self):
        """Bảng vừa thẻ thì giữ nguyên; rộng hơn thì từng bước, loại tiền chỉ xuống dòng từ bước 02; còn rộng thì bảng "AI hiểu là" (QĐ1122), bảng "Đối chiếu tổng tháng" (QĐ1123) xếp khối, bảng so tháng trước cuộn trong ô."""
        kq = man04.ve({}, viec=BANG)
        goc, doi = ["1.234.567,80\u00a0MYR · 9.876\u00a0VND", "Kho\u00a0hàng"], ["1.234.567,80 MYR · 9.876 VND", "Kho\u00a0hàng"]
        trong, nhan = [["", "", ""]] * 2, [["", "Hàng", "Quảng cáo GMV\u00a0Max"]] * 2      # hàng thứ 02 là hàng Tổng
        self.assertEqual(kq["tong"], [[[], [], goc, trong], [["vua1"], [], goc, trong], [["vua1", "khoi"], [], goc, nhan]])
        dau = [[[], [], goc, trong], [["vua1"], [], goc, trong], [["vua1", "vua2"], [], doi, trong]]
        self.assertEqual(kq["le"], [*dau, [["vua1", "vua2", "vua3", "khoi"], [], doi, nhan]])
        self.assertEqual(kq["dt"], kq["le"])
        self.assertEqual(kq["so"], [*dau, [["vua1", "vua2", "vua3"], ["cna-ngang"], doi, trong]])

    def test_chi_bang_doi_chieu_tong_xep_khoi(self):
        ham = lambda ten: self.js[self.js.index("function " + ten):].split("\nfunction ", 1)[0]
        self.assertIn('<table class="cna-bg dc" data-khoi>', ham("cnaDoi("))
        self.assertIn('<table class="cna-bg dc">', ham("cnaThang("))

    def test_luat_hinh_cua_khoi(self):
        luat = dict(re.findall(r"\.cna \.cna-bg\.khoi:is\(\.td,\.dc\) ([^{},]+)\{([^}]*)\}", self.css))
        self.assertIn("display:none", luat["thead"])
        self.assertIn("content:attr(data-t)", luat["td[data-t]::before"])
        self.assertIn("display:none", luat["td:empty"])      # ô trống ở hàng Tổng không thành dòng trơ

    def test_nhan_truc_mot_hang(self):
        self.assertIn(".bdh-tr span{position:absolute;right:0;transform:translateY(-50%);white-space:nowrap}", self.css)
        self.assertEqual(re.findall(r"\.bdh-bd\{[^}]*grid-template-columns:minmax\((\d+)px,max-content\)", self.css), ["52", "40"])
        self.assertIn('data-dai="${[truc(tran), truc(tran / 2)]', self.js)

    def test_bo_cuc_khong_doi_theo_thanh_cuon(self):
        """Bề rộng để chọn bố cục luôn tính như đã có thanh cuộn 12: lần vẽ đầu và lần vẽ sau ra cùng bố cục."""
        self.assertIn("::-webkit-scrollbar{width:12px;", self.css)
        bieu = re.search(r"const pw = (p\.clientWidth - .*?);  ", self.js)[1]
        kq = man04.ve({}, viec="document.body = {}; const tinh = (co, mb) => { const p = {clientWidth: 766 - (co ? 12 : 0)}, vc = {offsetWidth: 800, clientWidth: 800 - (co ? 12 : 0)}; return "
                      + bieu + "; }; console.log(JSON.stringify([tinh(false, false), tinh(true, false), tinh(false, true)]));")
        self.assertEqual(kq, [754, 754, 766])

    def test_the_dem_va_chan_trang(self):
        self.assertIn(".mb .cgn-o .p{white-space:normal}", self.css)
        self.assertRegex(self.css, r"\.mb \.cgn-o4\{[^}]*grid-auto-rows:1fr")   # KT-01210-22: dòng phụ xuống dòng thì cả 04 ô cao bằng nhau
        self.assertIn("? 178 : 168, 108, 148]", self.js)
        self.assertIn(".cna-c .cna-k~.cna-cxd{padding-left:1px;gap:9px}", self.css)   # hàng vàng thứ 02 thẳng hàng với hàng đầu


if __name__ == "__main__":
    unittest.main()
