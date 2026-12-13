"""Bài kiểm 0.12.5 T125-01 – phần GIAO DIỆN lệnh `/memory` (khối `// <LENH>` của app.js): gõ "/memory" → gọi
`/bonao/mucluc` kèm cuộc đang mở, vẽ bong bóng cục bộ như /help (VT-03): tiêu đề tên bộ não, nhóm theo 04 loại sổ, dấu Ưu tiên /
Khóa, "còn {n} mục"; 0 mục → câu rỗng; 403 chi_chu → câu chỉ Chủ (QĐ483); lỗi khác → câu lỗi. Chữ từ sổ luôn qua esc().
Chạy khối thật bằng node với DOM / API giả (0 trình duyệt, 0 máy chủ, 0 AI).
"""
import json
import re
import subprocess
import tempfile
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd65_lenh import GIA, khoi

API_CU = "const api = async (u, t) => { GOI.push(['/api' + u, t]); return {bat: t.bat}; };"
GIA2 = GIA.replace(API_CU, """let TRA_API = null, LOI_API = null;
const api = async (u, t) => { GOI.push(['/api' + u, t === undefined ? null : t]); if (LOI_API) throw LOI_API; return TRA_API; };
const DS = {html: '', insertAdjacentHTML(v, h) { this.html += h; }}; PHAN['#ds-tin'] = DS;
""")


def so_js(js: str) -> str:
    """Hàm hai + soVN lấy nguyên từ đầu app.js (số 1–9 → 02 chữ số, từ 1.000 chấm ngăn nghìn) – khối LENH dùng soVN."""
    return js[js.index("const hai = "):js.index("\n", js.index("const soVN = ")) + 1] + js[js.index("\n", js.index("const soVN = ")) + 1:].split(" };\n", 1)[0] + " };\n"


def chay(kich: str) -> dict:
    js = kn_node.doc("app.js")
    m9 = re.search(r"\n  loai: (\[\['suthat'.*?\]\]),", js).group(1)
    bn = js[js.index("const CHU_BN = {"):]
    them = so_js(js) + ("const CHU_M9 = {loai: " + m9 + "};\nconst CHU_BN = {luonGui: " + json.dumps(re.search(r"luonGui: '([^']*)'", bn).group(1), ensure_ascii=False)
            + ", khoa: " + json.dumps(re.search(r"\bkhoa: '([^']*)'", bn).group(1), ensure_ascii=False)
            + ", soMuc: " + json.dumps(re.search(r"soMuc: '([^']*)'", bn).group(1), ensure_ascii=False) + "};\n")
    assert API_CU in GIA
    with tempfile.TemporaryDirectory() as t:
        p = f"{t}/k.js"
        with open(p, "w", encoding="utf-8") as f:
            f.write(GIA2 + them + khoi(js) + "\n(async () => { const KQ = {};\n" + kich
                    + "\nprocess.stdout.write(JSON.stringify(KQ)); })().catch(e => { console.error(e.stack); process.exit(1); });\n")
        r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


MAU = {"ten_bonao": "Bộ não <chung>", "so": 23, "loai": [
    {"loai": "suthat", "so": 1, "cat": 0, "muc": [{"noidung": "Kho nghỉ <script>x</script>", "luongui": True, "khoa": False}]},
    {"loai": "trithuc", "so": 22, "cat": 2, "muc": [{"noidung": "Phí sàn tăng", "luongui": False, "khoa": True}]},
    {"loai": "quyetdinh", "so": 0, "cat": 0, "muc": []}, {"loai": "cauhoi", "so": 0, "cat": 0, "muc": []}]}


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemBoNhoGiaoDien(unittest.TestCase):
    def test_ve_muc_luc(self):
        kq = chay("TRA_API = " + json.dumps(MAU, ensure_ascii=False) + "; doi('/memory'); lhGui('/memory'); await cho(); await cho();"
                  "KQ.goi = GOI.filter(x => x[0].startsWith('/api/bonao')); KQ.html = DS.html; KQ.bao = BAO;")
        self.assertEqual(kq["goi"], [["/api/bonao/mucluc?hoithoai_id=h1", None]])
        h = kq["html"]
        self.assertIn('class="tn ai lh-tra"', h)
        self.assertIn("<b>Mục lục Bộ não &lt;chung&gt;</b>", h)
        self.assertIn("<b>Sự thật</b> · 01 mục đang hiệu lực", h)
        self.assertIn("<li>Kho nghỉ &lt;script&gt;x&lt;/script&gt; · Ưu tiên</li>", h)
        self.assertIn("<b>Tri thức</b> · 22 mục đang hiệu lực", h)
        self.assertIn("<li>Phí sàn tăng · Khóa</li>", h)
        self.assertIn("Còn 02 mục nữa – xem đủ ở mục Bộ não.", h)
        self.assertNotIn("Quyết định", h)          # loại 0 mục không hiện
        self.assertNotIn("<script>", h)
        self.assertEqual(kq["bao"], [])

    # CDO T125-01: số mục, số còn theo soVN – 1–9 ghi 02 chữ số, từ 1.000 chấm ngăn nghìn (không "1234")
    def test_so_ngan_nghin(self):
        mau = {"ten_bonao": "Bộ não chung", "so": 1254, "loai": [{"loai": "trithuc", "so": 1234, "cat": 1214, "muc": [{"noidung": "A", "luongui": False, "khoa": False}]},
               {"loai": "suthat", "so": 20, "cat": 0, "muc": [{"noidung": "B", "luongui": False, "khoa": False}]}]}
        kq = chay("TRA_API = " + json.dumps(mau, ensure_ascii=False) + "; lhGui('/memory'); await cho(); await cho(); KQ.html = DS.html;")
        h = kq["html"]
        self.assertIn("<b>Tri thức</b> · 1.234 mục đang hiệu lực", h)
        self.assertIn("Còn 1.214 mục nữa", h)
        self.assertIn("<b>Sự thật</b> · 20 mục đang hiệu lực", h)
        self.assertNotIn("1234", h)

    def test_rong_khong_cuoc(self):
        kq = chay("D.htId = null; TRA_API = {ten_bonao: 'Bộ não chung', so: 0, loai: []}; lhGui('/memory'); await cho(); await cho();"
                  "KQ.goi = GOI.filter(x => x[0].startsWith('/api/bonao')); KQ.html = DS.html;")
        self.assertEqual(kq["goi"], [["/api/bonao/mucluc", None]])
        self.assertIn("Bộ não này chưa có mục nào. AI tự ghi khi học từ trò chuyện hoặc khi {Gọi} gửi câu", kq["html"])   # QĐ861 MEM-04 (khung bài không có xh)

    def test_chi_chu_va_loi(self):
        kq = chay("LOI_API = Object.assign(new Error('Có lỗi'), {status: 403, ct: {ma: 'chi_chu'}}); lhGui('/memory'); await cho(); await cho();"
                  "KQ.a = DS.html; DS.html = ''; LOI_API = Object.assign(new Error('Có lỗi'), {status: 500, ct: {ma: 'x'}}); lhGui('/memory');"
                  "await cho(); await cho(); KQ.b = DS.html; DS.html = ''; LOI_API = Object.assign(new Error('mất'), {matKetNoi: true});"
                  "lhGui('/memory'); await cho(); await cho(); KQ.c = DS.html;")
        self.assertIn("Chỉ tài khoản Chủ xem được mục lục bộ não.", kq["a"])
        self.assertIn("Chưa đọc được mục lục bộ não. Thử lại sau.", kq["b"])
        self.assertEqual(kq["c"], "")              # mất kết nối: dải báo chung của api() đã hiện, không thêm bong bóng

    def test_vai_khac_khong_co_lenh(self):
        """QĐ483 (giai đoạn 1 chỉ Chủ xem; như lối vào Bộ não T124-05): nhân viên không thấy /memory, gõ đủ thì gửi như tin thường."""
        kq = chay("D.vaiTro = 'nhanvien'; KQ.loc = lhLoc('/m').map(x => x.ma); KQ.help = (lhGui('/help'), DS.html); DS.html = '';"
                  "KQ.gui = lhGui('/memory'); await cho(); KQ.goi = GOI.filter(x => x[0].startsWith('/api/bonao')).length;"
                  "D.vaiTro = 'chu'; KQ.loc2 = lhLoc('/m').map(x => x.ma);")
        self.assertEqual(kq["loc"], ["model"])
        self.assertNotIn("/memory", kq["help"])
        self.assertEqual((kq["gui"], kq["goi"]), (False, 0))
        self.assertEqual(kq["loc2"], ["model", "memory"])

    def test_help_liet_ke_memory(self):
        kq = chay("lhGui('/help'); await cho(); KQ.html = DS.html;")
        self.assertIn("<li><code>/memory</code> Mục lục bộ não – Xem các mục bộ não đang nhớ</li>", kq["html"])


if __name__ == "__main__":
    unittest.main()
