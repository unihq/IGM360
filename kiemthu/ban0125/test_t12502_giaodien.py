"""Bài kiểm 0.12.5 T125-02 – phần GIAO DIỆN "lưu vào bộ não" (khối `// <LENH>` của app.js): tin có câu lệnh → POST
`/trochuyen/{ma}/luubonao` với mã tin vừa gửi; > 01 mẻ → bong bóng hỏi trước "Chạy {s} mẻ" · "Hủy" (S5 QĐ509); đang chạy → hộp báo
"Đang chưng cất mẻ {i}/{s}"; xong → bong bóng "Đã chưng cất {K} mục vào kho kiến thức." + Xem · Hoàn tác; lỗi → câu TẠM theo mã.
Bong bóng chỉ vẽ khi lượt AI của cuộc đã xong (S.tc khác 'dang'). Chạy khối thật bằng node với DOM / API giả (0 trình duyệt, 0 máy chủ).
"""
import json
import re
import subprocess
import tempfile
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd65_lenh import GIA, khoi
from kiemthu.ban0125.test_t12501_giaodien import so_js

API_CU = "const api = async (u, t) => { GOI.push(['/api' + u, t]); return {bat: t.bat}; };"
GIA3 = GIA.replace(API_CU, """let API_FN = () => ({});
const api = async (u, t) => { GOI.push(['/api' + u, t === undefined ? null : t]); return API_FN(u, t); };
const DS = {html: '', insertAdjacentHTML(v, h) { this.html += h; }}; PHAN['#ds-tin'] = DS;
globalThis.setTimeout = f => { setImmediate(f); return 0; };   // hẹn giờ chạy ở vòng sau (không chờ 02 giây)
""")


def chay(kich: str) -> dict:
    js = kn_node.doc("app.js")
    assert API_CU in GIA
    with tempfile.TemporaryDirectory() as t:
        p = f"{t}/k.js"
        with open(p, "w", encoding="utf-8") as f:
            f.write(GIA3 + so_js(js) + khoi(js) + "\nconst nghi = async n => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };"
                    "\n(async () => { const KQ = {};\n" + kich
                    + "\nprocess.stdout.write(JSON.stringify(KQ)); })().catch(e => { console.error(e.stack); process.exit(1); });\n")
        r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


def loi(ma, chu=None, ket=False):
    ct = {"ma": ma, **({"chu": chu} if chu else {})}
    return "Object.assign(new Error('x'), {status: 409, ct: " + json.dumps(ct, ensure_ascii=False) + (", matKetNoi: true" if ket else "") + "})"


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemLuuBoNaoGiaoDien(unittest.TestCase):
    def test_xong(self):
        kq = chay("let lan = 0; API_FN = (u, t) => u.endsWith('/luubonao') ? {kq: 'dang', so_me: 1}"
                  " : (lan++ ? {kq: 'xong', so: 3, so_me: 1, tep: '2026-12-13_101010_ab12.md', bonao: 'chung'} : {kq: 'dang', me: 1, so_me: 1});"
                  "await lbChay('h1', 't9'); await nghi(20); KQ.goi = GOI.filter(x => x[0].includes('/luubonao')); KQ.html = DS.html; KQ.bao = BAO;")
        self.assertEqual(kq["goi"][0], ["/api/trochuyen/h1/luubonao", {"tin_id": "t9", "dong_y": False}])
        self.assertEqual(kq["goi"][1], ["/api/trochuyen/h1/luubonao/t9", None])
        self.assertIn(["Đang chưng cất mẻ 1/1", "thongtin"], kq["bao"])
        h = kq["html"]
        self.assertIn('class="tn ai lh-tra"', h)
        self.assertIn("<p>Đã chưng cất 03 mục vào kho kiến thức.</p>", h)
        self.assertIn('data-lb-xem="chung">Xem</button>', h)
        self.assertIn('data-lb-undo="2026-12-13_101010_ab12.md" data-lb-bn="chung">Hoàn tác</button>', h)

    # CDA 6.40 (QĐ859): gõ lệnh lúc lượt AI đang chạy → câu đi hàng chờ (chưa có mã tin); câu chờ được mở lượt → cuộc tải lại →
    # chạy lưu với mã tin người cuối. Câu chờ không có lệnh / câu chờ khác → 0 lời gọi.
    def test_cau_cho(self):
        kq = chay("API_FN = (u, t) => u.endsWith('/luubonao') ? {kq: 'dang', so_me: 1} : {kq: 'trong'};"
                  "D.htId = 'h1'; lbGhiCho('c1', 'Nhờ lưu vào bộ não tài liệu này'); lbGhiCho('c2', 'Tóm tắt giúp');"
                  "D.tin = [{id: 't1', vai: 'nguoi', noidung: 'chào'}, {id: 't2', vai: 'ai', noidung: 'x'}, {id: 't3', vai: 'nguoi', noidung: 'Nhờ lưu vào bộ não tài liệu này'}];"
                  "lbSauCho('h1', 'c2'); lbSauCho('h1', 'c9'); await nghi(3); KQ.truoc = GOI.filter(x => x[0].includes('/luubonao')).length;"
                  "lbSauCho('h1', 'c1'); await nghi(10); lbSauCho('h1', 'c1'); await nghi(3);"
                  "KQ.goi = GOI.filter(x => x[0].includes('/luubonao')); KQ.html = DS.html;")
        self.assertEqual(kq["truoc"], 0)
        self.assertEqual(kq["goi"][0], ["/api/trochuyen/h1/luubonao", {"tin_id": "t3", "dong_y": False}])
        self.assertEqual(len([x for x in kq["goi"] if x[1]]), 1)          # 01 lần POST dù gọi lại
        self.assertIn("<p>Không có điều gì mới để ghi.</p>", kq["html"])

    def test_hang_cho_goi_lbsaucho(self):   # 02 đường mở câu chờ (hcXep máy rảnh, sự kiện xong có luot_tiep) đều gọi lbSauCho
        js = kn_node.doc("app.js")
        xep = js[js.index("async function hcXep("):js.index("function hcChuaBao(")]
        sau = js[js.index("function hcSauLuot("):js.index("// </HANGCHO>")]
        self.assertIn("lbGhiCho(kq.cho_id, nd)", xep)
        self.assertIn("lbSauCho(id, kq.luot_tiep.cho_id)", xep)
        self.assertIn("lbSauCho(id, e.luot_tiep.cho_id)", sau)
        duyet = js[js.index("/duyet', {cho_phep: !!cho}"):]   # CDA 6.40.1: duyệt ghi tệp hết hạn (het_han) cũng trả luot_tiep
        duyet = duyet[:duyet.index("const ket = ")]
        self.assertIn("lbSauCho(ht, kq.luot_tiep.cho_id)", duyet)

    # CDO mục 5 (Quychuan 121): câu báo qua cum() – "lưu vào bộ não", "Đính kèm" không tách dòng; chữ vẫn thoát HTML
    def test_cau_bao_khong_tach_cum(self):
        from kiemthu.ban0111.test_sua1013_hep import chay as chay_cum
        js = kn_node.doc("app.js")
        self.assertIn("const lbP = chu => '<p>' + (typeof cum === 'function' ? cum : esc)(chu) + '</p>';", js)
        loi = re.search(r"loi: \{(.*?)\}\};", js, re.S).group(1)
        ds = {k: v for k, v in re.findall(r"(ngoai_thumuc|da_don|khong_tailieu): '([^']*)'", loi)}
        kq = chay_cum("console.log(JSON.stringify(" + json.dumps([ds["ngoai_thumuc"], ds["da_don"], ds["khong_tailieu"]], ensure_ascii=False)
                       + ".map(cum)));")
        self.assertIn("lưu&nbsp;vào&nbsp;bộ&nbsp;não", kq[0])
        self.assertIn("Đính&nbsp;kèm", kq[1])
        self.assertIn("đính&nbsp;kèm", kq[2])
        self.assertIn("&quot;lưu&nbsp;vào&nbsp;bộ&nbsp;não&quot;", kq[1])

    def test_mcrong_khong_tach_cum(self):   # CDO QĐ861 mục 8: khổ 390 tách "lưu vào bộ / não" → cum() như lbP
        from kiemthu.ban0111.test_sua1013_hep import chay as chay_cum
        js = kn_node.doc("app.js")
        self.assertIn("lhTra(tieu + '<p>' + (typeof cum === 'function' ? cum : esc)(CHU_LH.mcRong) + '</p>')", js)
        chu = re.search(r"get mcRong\(\) \{ return \(typeof xh === 'function' \? xh : String\)\('([^']*)'\)", js).group(1)
        kq = chay_cum("console.log(JSON.stringify(cum(" + json.dumps(chu, ensure_ascii=False) + ")));")
        self.assertIn("&quot;lưu&nbsp;vào&nbsp;bộ&nbsp;não&quot;", kq)

    def test_hoi_truoc_nhieu_me(self):
        kq = chay("API_FN = (u, t) => t && !t.dong_y ? {kq: 'hoi', so_me: 3, so_tailieu: 1} : {kq: 'dang', so_me: 3};"
                  "await lbChay('h1', 't9'); await nghi(5); KQ.html = DS.html; KQ.goi = GOI.filter(x => x[0].includes('/luubonao')).length;")
        # CDO 4 (Quychuan 419): không viết cứng "Bạn" – mẫu {Gọi} qua xh() (khung bài không có xh → giữ nguyên mẫu)
        self.assertIn("<p>Tài liệu dài, cần chưng cất 03 mẻ. {Gọi} đồng ý chạy không?</p>", kq["html"])
        self.assertIn('data-lb-chay="t9" data-lb-ht="h1">Chạy 03 mẻ</button>', kq["html"])
        self.assertIn("data-lb-huy>Hủy</button>", kq["html"])
        self.assertEqual(kq["goi"], 1)                          # chưa đồng ý: chỉ 01 lời gọi, chưa theo dõi
        kq = chay("API_FN = (u, t) => t ? {kq: 'dang', so_me: 3} : {kq: 'trong', so_me: 3};"
                  "await lbChay('h1', 't9', true); await nghi(10); KQ.goi = GOI.filter(x => x[0].includes('/luubonao')); KQ.html = DS.html;")
        self.assertEqual(kq["goi"][0][1], {"tin_id": "t9", "dong_y": True})
        self.assertIn("<p>Không có điều gì mới để ghi.</p>", kq["html"])

    def test_loi(self):
        for ma, chu in (("ngoai_thumuc", "Cuộc trò chuyện chưa nằm trong thư mục nào."), ("da_don", "Tệp đính kèm không còn trên máy chủ."),
                        ("khong_tailieu", "Chưa có tài liệu để lưu"), ("dang_hoc", "Bộ não đang học."),
                        ("chi_chu", "Chỉ tài khoản Chủ lưu được vào bộ não."), ("la", "Chưa chưng cất được. Thử lại sau.")):
            kq = chay("API_FN = () => { throw " + loi(ma) + "; }; await lbChay('h1', 't9'); await nghi(5); KQ.html = DS.html;")
            self.assertIn(chu, kq["html"], ma)
        kq = chay("API_FN = () => { throw " + loi("sai_loai", "anh.png: kho chỉ nhận PDF, Word, Excel.") + "; };"
                  "await lbChay('h1', 't9'); await nghi(5); KQ.html = DS.html;")
        self.assertIn("<p>anh.png: kho chỉ nhận PDF, Word, Excel.</p>", kq["html"])   # câu của kho giữ nguyên
        kq = chay("API_FN = () => { throw " + loi("x", ket=True) + "; }; await lbChay('h1', 't9'); await nghi(5); KQ.html = DS.html;")
        self.assertEqual(kq["html"], "")
        kq = chay("let lan = 0; API_FN = (u, t) => t ? {kq: 'dang', so_me: 1} : {kq: 'hoan'};"
                  "await lbChay('h1', 't9'); await nghi(10); KQ.html = DS.html;")
        self.assertIn("Hết hạn mức AI nên chưa chưng cất được.", kq["html"])

    def test_cho_luot_ai_xong(self):
        kq = chay("S.tc = 'dang'; API_FN = (u, t) => t ? {kq: 'dang', so_me: 1} : {kq: 'trong'};"
                  "await lbChay('h1', 't9'); await nghi(10); KQ.a = DS.html; S.tc = 'co'; await nghi(10); KQ.b = DS.html;")
        self.assertEqual(kq["a"], "")
        self.assertIn("Không có điều gì mới để ghi.", kq["b"])

    def test_noi_vao_guiTin_va_cau_lenh(self):
        js = kn_node.doc("app.js")
        g = js[js.index("async function guiTin(chu) {"):]
        g = g[:g.index("\n}\n")]
        self.assertIn("if (LB_RE.test(nd) && kq.hoi && kq.hoi.id) lbChay(kq.hoithoai_id, kq.hoi.id); }", g)
        kq = chay("KQ.co = ['lưu vào bộ não', 'Lưu  lên Bộ Não giúp em', 'LƯU VÀO BỘ NÃO'].map(x => LB_RE.test(x));"
                  "KQ.khong = ['lưu lại', 'bộ não là gì', ''].map(x => LB_RE.test(x));")
        self.assertEqual((kq["co"], kq["khong"]), ([True] * 3, [False] * 3))
        self.assertNotRegex(js[js.index("const CHU_LB = {"):js.index("const lbHai")], r"\banh\b")


if __name__ == "__main__":
    unittest.main()
