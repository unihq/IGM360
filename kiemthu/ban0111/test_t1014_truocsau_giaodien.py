"""Bài kiểm 0.11.1 cụm 10 T10-14 – phía trình duyệt: khối bảng token trước / sau ở Cài đặt › Mức dùng + tin chuông (QĐ785 C).

Căn cứ: QĐ785 (tin chuông 01 lần + khối bảng ở Mức dùng, chưa đủ 07 ngày hiện "Đã có N/07 ngày"); QĐ564 (không ô / chữ "tiết
kiệm", không tô xanh lá / đỏ); bản vẽ CDO 125.Ve_Dot3 VD3_03 + td_dot3.js (bố cục, CSS, chữ TẠM cột A); CDA phiếu 23 mục 82 cách B
(dòng Cộng, cả 03 dòng chia số lượt trò chuyện); CDO 125 mục 5 ("giảm / tăng" dính số bằng dấu cách không ngắt).
Chạy khối `// <MDTS>` thật trong node với dữ liệu SỐ MẪU – 0 máy chủ, 0 trình duyệt.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

NB = " "
DU = {"moc": "2026-12-01T08:30:00+07:00", "ban": "0.11.0", "ngay_co": 7, "so_ngay": 7, "du": True,
      "truoc": {"tc": {"luot": 2, "vao": 4000}, "vn": {"luot": 1, "vao": 400}, "moi_luot": {"tc": 2000, "vn": 200, "cong": 2200}},
      "sau": {"tc": {"luot": 2, "vao": 2400}, "vn": {"luot": 2, "vao": 800}, "moi_luot": {"tc": 1200, "vn": 400, "cong": 1600}},
      "theo_nguon": []}


def khoi(js):
    i = js.index("// <MDTS> ")
    return js[i:js.index("// </MDTS>", i) + len("// </MDTS>")]


def chay(js_them):
    app = kn_node.doc("app.js")
    js = (kn_node.doc("icon.js") + "\n" + kn_node.dau_app(app)
          + "\nconst D = {vaiTro: 'chu'}; const GOI_API = []; const laChuTk = () => D.vaiTro === 'chu';\n"
          + "let API_TRA = null; const api = async u => { GOI_API.push(u); if (API_TRA instanceof Error) throw API_TRA; return API_TRA; };\n"
          + "let CUON = 0; const EL = {scrollIntoView: () => { CUON++; }}; const document = {getElementById: id => id === 'md-truocsau' && D.coKhoi ? EL : null};\n"
          + khoi(app) + "\n(async () => {\n" + js_them + "\n})().catch(e => { console.error(e); process.exit(1); });\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "chay.js"
        p.write_text(js, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(kn_node.CO_NODE, "chưa có node")
class KiemKhoi(unittest.TestCase):
    def test_chi_chu_goi_duong(self):
        kq = chay("D.vaiTro = 'nhanvien'; await mdTsNap(); const a = [GOI_API.length, D.mdTs, mdTsHtml()];"
                  "D.vaiTro = 'chu'; API_TRA = new Error('500'); await mdTsNap(); console.log(JSON.stringify([...a, D.mdTs, GOI_API]));")
        self.assertEqual(kq, [0, None, "", None, ["/mucdung/truoc_sau"]])   # nhân viên 0 lời gọi; lỗi đọc → không khối

    def test_chua_co_moc_khong_khoi(self):
        kq = chay("API_TRA = {moc: null, ban: null, ngay_co: 0, so_ngay: 7, du: false}; await mdTsNap(); console.log(JSON.stringify(mdTsHtml()));")
        self.assertEqual(kq, "")

    def test_chua_du_07_ngay(self):   # QĐ785 / CDA 56: chỉ "Đã có N/07 ngày", không số so
        kq = chay("API_TRA = {moc: '2026-12-01T08:30:00+07:00', ban: '0.11.0', ngay_co: 3, so_ngay: 7, du: false}; await mdTsNap();"
                  "console.log(JSON.stringify(mdTsHtml()));")
        self.assertIn('id="md-truocsau"', kq)
        self.assertIn("So token trước / sau bản" + NB + "0.11.0", kq)         # SUA-T1014: số bản dính chữ trước
        self.assertIn("Mốc: cập" + NB + "nhật" + NB + "0.11.0 lúc ", kq)   # QA LOI-0111-QA-G14: cụm "cập nhật" không ngắt
        self.assertIn("<b>Đã có 03/07 ngày sau cập nhật</b>Đủ 07 ngày thì hiện số so.", kq)
        self.assertNotIn("md-ts-bang", kq)

    def test_du_bang_03_dong(self):   # cách B: Trò chuyện AI, Việc nền, Cộng; giảm / tăng dính số
        kq = chay("API_TRA = " + json.dumps(DU) + "; await mdTsNap(); console.log(JSON.stringify(mdTsHtml()));")
        for x in ('role="columnheader">07&nbsp;ngày trước</span>', 'role="columnheader">07&nbsp;ngày sau</span>',   # SUA-T1014: chỉ ngắt sau cụm "07 ngày" (CPO 18:33)
                  'role="columnheader">Thay đổi</span>', "Trò chuyện AI<small>token mỗi lượt</small>",
                  "Việc nền<small>token mỗi lượt trò chuyện</small>", "Cộng<small>token mỗi lượt trò chuyện</small>",
                  '<span class="so" data-l="07 ngày trước">2.000</span><span class="so" data-l="07 ngày sau">1.200</span><span class="so" data-l="Thay đổi">giảm' + NB + '40%</span>',
                  '<span class="so" data-l="07 ngày trước">200</span><span class="so" data-l="07 ngày sau">400</span><span class="so" data-l="Thay đổi">tăng' + NB + '100%</span>',
                  '<span class="so cuoi" data-l="07 ngày trước">2.200</span><span class="so cuoi" data-l="07 ngày sau">1.600</span><span class="so cuoi" data-l="Thay đổi">giảm' + NB + '27%</span>',
                  "Token vào trung bình mỗi lượt AI chạy qua IGM360."):
            self.assertIn(x, kq)
        self.assertEqual(kq.count('role="rowheader"'), 3)
        self.assertNotIn("tiết kiệm", kq.lower())                      # QĐ564
        for mau in ("var(--dat)", "var(--canh)", "style=\"color"):     # QĐ564: không tô xanh lá / đỏ
            self.assertNotIn(mau, kq)

    def test_0_luot_gach(self):
        d = json.loads(json.dumps(DU))
        d["truoc"]["moi_luot"] = {"tc": None, "vn": None, "cong": None}
        kq = chay("API_TRA = " + json.dumps(d) + "; await mdTsNap(); console.log(JSON.stringify(mdTsHtml()));")
        self.assertIn('<span class="so" data-l="07 ngày trước">–</span><span class="so" data-l="07 ngày sau">1.200</span><span class="so" data-l="Thay đổi">–</span>', kq)

    def test_cuon_toi_khoi_khi_bam_tin(self):
        kq = chay("D.mdTsCuon = true; mdTsCuon(); const a = CUON; D.coKhoi = true; mdTsCuon(); mdTsCuon();"
                  "console.log(JSON.stringify([a, CUON, D.mdTsCuon]));")
        self.assertEqual(kq, [0, 1, False])                              # chưa có khối thì chờ lần vẽ sau; cuộn 01 lần


class KiemGan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = kn_node.doc("app.js")
        cls.html = kn_node.doc("index.html")

    def test_gan_vao_ngan_muc_dung(self):
        self.assertIn("  if (typeof mdTsNap === 'function') await mdTsNap();", self.js)
        i = self.js.index("C.hmThang(k.tran_tien_thang) + '</div></div></div>';")
        self.assertEqual(self.js.index("if (typeof mdTsHtml === 'function') h += mdTsHtml();"), self.js.index("\n", i) + 3)   # ngay dưới 03 ô số
        self.assertIn("g.innerHTML = h; ganMd(g); if (typeof mdTsCuon === 'function') mdTsCuon();", self.js)

    def test_tin_chuong(self):
        self.assertIn("token_truocsau: 'So token trước / sau'", self.js)
        self.assertIn("if (d.di === 'mucdung') D.mdTsCuon = true;", self.js)
        self.assertIn("if (d.di === 'mucdung' || d.di === 'taikhoan' || d.di === 'ketkhoa'", self.js)
        self.assertIn("ICON['chart-no-axes-column'] = ", self.js)       # icon tin (máy chủ LOAI) có trong ICON

    def test_css(self):
        self.assertIn(".md-ts-bang{display:grid;grid-template-columns:minmax(0,1.4fr) repeat(3,minmax(0,1fr));font-size:14px}", self.html)
        self.assertIn(".md-ts-bang>.ten{grid-column:1/-1;border-bottom:0;padding-bottom:0}", self.html)   # SUA-T1014: trong @container 559


if __name__ == "__main__":
    unittest.main()
