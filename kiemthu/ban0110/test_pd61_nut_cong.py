"""Bài kiểm 0.11.0 P17 T8-05 – PD61 phần GIAO DIỆN: nút "+" (sổ mục menu, P17-01, P17-02 QĐ754), thẻ tệp tải lên (tiến độ, lỗi,
Tải lại, Gỡ tệp – QĐ448 TC_tep), gửi khi còn tệp đang tải / tệp lỗi (QĐ440 C, TẠM P17-04, P17-05), dán đoạn dài (P17-03 QĐ755),
thẻ tệp trong tin đã gửi (TC_teptin, CDA PT-T805-TEPTIN mục 54.1 cách C; chữ "không còn xem lại được" QĐ455 cột A).

Chạy khối `// <TEPDK>` thật của app.js bằng node với DOM / XHR giả (không trình duyệt); 01 bài đường thật: hàm giao diện →
máy chủ thật (QĐ738 (1)). Số đo thật 03 khổ × Sáng / Tối: CDO soát chéo, QA M04, M03.
"""
import json
import re
import subprocess
import tempfile
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_p3_xungho_loidan import NenDl
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap

DAU = {"X-IGM360": "1"}


def khoi(js: str) -> str:
    a = js.index("const esc = ")
    b = js.index("const CHU_TC = {")
    c = js.index("\n};", b) + 3
    x = js.index("const xdCo = ")
    y = js.index("\n", js.index("\n", x) + 1)
    i = js.index("// <TEPDK> ")
    co = js[x:y] if not b <= x < c else ""   # khối CHU_TC (tới "};" đầu dòng) đã gồm xdCo
    return (js[a:js.index("\n", a)] + "\n" + js[b:c] + "\n" + co + "\n"
            + js[i:js.index("// </TEPDK>", i)].replace("\ntkGan();", "\n"))


GIA = """
const ICON = new Proxy({}, {get: (_, k) => '<svg width="24" height="24" stroke="x" style="color:x" data-i="' + String(k) + '"></svg>'});
const icoMau = (svg, mau, co) => svg.replace(/style="[^"]*"/, 'style="color:' + mau + '"').replace(/width="\\d+"/, 'width="' + co + '"');
const PHAN = {}, BAO = [], NGHE = {}, XHR = [];
const $ = s => PHAN[s] || null;
const S = {trang: '08', g: '08'}; const D = {htId: 'h1'};
const ve = () => {}; const onCao = () => {};
const bao = (t, k) => BAO.push([t, k]);
const navigator = {platform: NEN};
const window = {addEventListener: (k, f) => { (NGHE['w' + k] = NGHE['w' + k] || []).push(f); }};
const document = {addEventListener: (k, f) => { (NGHE[k] = NGHE[k] || []).push(f); }, querySelector: () => null};
class Event { constructor(k) { this.type = k; } }
class File { constructor(ds, ten, o) { this.name = ten; this.size = ds.join('').length; this.type = (o || {}).type; this.ds = ds; } }
class XMLHttpRequest {
  constructor() { this.dau = {}; this.upload = {}; XHR.push(this); }
  open(m, u) { this.m = m; this.u = u; } setRequestHeader(k, v) { this.dau[k] = v; } send(b) { this.than = b; }
  abort() { this.huy = true; if (this.onabort) this.onabort(); } }
PHAN['#tk-ds'] = {innerHTML: '', hidden: true};
"""


def chay(kich: str, nen: str = "Win32") -> dict:
    ma = ("const NEN = " + json.dumps(nen) + ";\n" + GIA + khoi(kn_node.doc("app.js")) + "\n"
          + "(async () => { const kq = await (async () => { " + kich + " })();"
          " console.log(JSON.stringify({kq: kq === undefined ? null : kq, bao: BAO, ds: PHAN['#tk-ds'].innerHTML, an: PHAN['#tk-ds'].hidden,"
          " xhr: XHR.map(x => ({m: x.m, u: x.u, dau: x.dau, than: x.than && x.than.name, huy: !!x.huy}))})); })()"
          ".catch(e => { console.error(e.stack); process.exit(3); });\n")
    with tempfile.TemporaryDirectory() as tm:
        p = f"{tm}/tk.js"
        with open(p, "w", encoding="utf-8") as f:
            f.write(ma)
        r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


P17_04 = "Chờ tệp tải lên xong rồi gửi…"
P17_05 = "Có tệp chưa tải lên được. Gỡ tệp lỗi (nút ✕) hoặc bấm Tải lại rồi gửi."
THEM = "const tep = n => new File(['x'.repeat(n)], 'Bangke_Thang11.xlsx'); const ngu = t => new Promise(x => setTimeout(x, t));"


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemKhoiTepDk(unittest.TestCase):

    def test_so_muc_menu_va_phim_tat(self):
        o = chay("tkDangKy({id: 'goiy', thu: 30, vach: true, ic: 'sparkles', nhan: () => 'x', chay: () => {}});"
                 " tkDangKy({id: 'giua', thu: 15, ic: 'info', nhan: () => 'y', chay: () => {}});"
                 " return TK.menu.map(x => [x.id, x.nhan(), x.phim ? x.phim() : null]);")
        self.assertEqual(o["kq"], [["tep", "Thêm tệp", "Ctrl+U"], ["giua", "y", None], ["lenh", "Lệnh", "/"], ["goiy", "x", None]])
        self.assertEqual(chay("return TK.menu[0].phim();", "MacIntel")["kq"], "Cmd+U")                 # P17-02 (QĐ754)

    def test_tai_len_tien_do_va_xong(self):
        o = chay(THEM + " tkThem(tep(48 * 1024)); const x = XHR[0], t = TK.ds[0]; const h = [];"
                 " x.upload.onprogress({lengthComputable: true, loaded: 55, total: 100}); h.push(PHAN['#tk-ds'].innerHTML);"
                 " x.upload.onprogress({lengthComputable: true, loaded: 80, total: 100}); h.push(t.nn);"   # < 250 ms: bỏ qua
                 " await ngu(260); x.upload.onprogress({lengthComputable: true, loaded: 100, total: 100}); h.push(t.nn);"   # trần 99
                 " x.status = 200; x.responseText = JSON.stringify({ma_tep: 'a'.repeat(64), ten: 'Bangke_Thang11.xlsx', co: 49152}); x.onload();"
                 " await t.xong; h.push(t.ma, PHAN['#tk-ds'].innerHTML); return h;")
        x, = o["xhr"]
        self.assertEqual((x["m"], x["u"], x["than"]), ("POST", "/api/trochuyen/tep", "Bangke_Thang11.xlsx"))
        self.assertEqual(x["dau"], {"X-IGM360": "1", "x-ten-tep": "Bangke_Thang11.xlsx"})
        dang, nn2, nn3, ma, xong = o["kq"]
        self.assertIn("Đang tải lên… 55%", dang)
        self.assertIn('width:55%', dang)
        self.assertIn('aria-label="Gỡ tệp"', dang)
        self.assertEqual((nn2, nn3, ma), (55, 99, "a" * 64))
        self.assertIn("48 KB", xong)
        self.assertNotIn("tcm-tien", xong)
        self.assertIn("Nội dung tệp được gửi tới hãng AI của mô hình đang chọn để đọc.", xong)          # 18[0]

    def test_ten_tep_ma_hoa_va_loi_tai_lai(self):
        o = chay("tkThem(new File(['x'], 'Hợp đồng <b>.pdf')); const x = XHR[0]; x.status = 500; x.responseText = '{}'; x.onload();"
                 " await TK.ds[0].xong; const loi = PHAN['#tk-ds'].innerHTML; const lan1 = TK.ds[0].loi;"
                 " tkTai(TK.ds[0]); return [loi, lan1, TK.ds[0].loi, XHR.length];")
        self.assertEqual(o["xhr"][0]["dau"]["x-ten-tep"], "H%E1%BB%A3p%20%C4%91%E1%BB%93ng%20%3Cb%3E.pdf")
        loi, lan1, lan2, so = o["kq"]
        self.assertIn("Tải lên chưa được.", loi)
        self.assertIn(">Tải lại</button>", loi)
        self.assertIn("Hợp đồng &lt;b&gt;.pdf", loi)                                                   # esc tên tệp
        self.assertIn('class="tcm-the loi"', loi)
        self.assertEqual((lan1, lan2, so), (True, False, 2))                                           # Tải lại = tải lần mới

    def test_go_tep_huy_tai(self):
        o = chay("tkThem(new File(['x'], 'a.txt')); tkThem(new File(['y'], 'b.txt')); tkGo(1); return TK.ds.map(t => t.ten);")
        self.assertEqual(o["kq"], ["b.txt"])
        self.assertTrue(o["xhr"][0]["huy"])

    def test_chan_gui_khi_dang_tai_gui_01_lan(self):
        o = chay(THEM + " let lan = 0; tkThem(tep(10)); tkThem(tep(20)); const r = [tkChan(() => lan++), tkChan(() => lan++)];"
                 " for (const x of XHR) { x.status = 200; x.responseText = JSON.stringify({ma_tep: String(XHR.indexOf(x)).repeat(64), co: 1}); }"
                 " XHR[0].onload(); await ngu(5); r.push(lan); XHR[1].onload(); await ngu(5); r.push(lan, tkChan(() => lan++), tkGom().ma); return r;")
        a, b, sau1, sau2, chan3, ma = o["kq"]
        self.assertEqual((a, b), (True, True))
        self.assertEqual(o["bao"], [[P17_04, "thongtin"]])                                             # bấm 02 lần: báo 01 lần
        self.assertEqual((sau1, sau2), (0, 1))                                                         # tải xong đủ → tự gửi 01 lần
        self.assertFalse(chan3)
        self.assertEqual(ma, ["0" * 64, "1" * 64])                                                     # mang đủ mã tệp

    def test_tep_loi_chan_ca_tin(self):
        o = chay("tkThem(new File(['x'], 'a.pdf')); XHR[0].onerror(); await TK.ds[0].xong; let lan = 0; return [tkChan(() => lan++), lan];")
        self.assertEqual(o["kq"], [True, 0])
        self.assertEqual(o["bao"], [[P17_05, "loi"]])

    def test_cuoc_doi_khi_cho_khong_gui(self):
        o = chay(THEM + " let lan = 0; tkThem(tep(1)); tkChan(() => lan++); D.htId = 'h2';"
                 " XHR[0].status = 200; XHR[0].responseText = JSON.stringify({ma_tep: 'b'.repeat(64)}); XHR[0].onload(); await ngu(5); return lan;")
        self.assertEqual(o["kq"], 0)

    def test_than_tin_va_cau_cho_01_lan(self):
        o = chay("TK.ds = [{so: 1, ten: 'a.txt', co: 3, ma: 'm1'}, {so: 2, ten: 'b.png', co: 4, ma: 'm2'}]; const g = tkGom();"
                 " const a = tkThan('/trochuyen', {noidung: 'x'}), b = tkThan('/trochuyen', {noidung: 'y'});"
                 " tkGom(); const c = tkThan('/trochuyen/h1/cho', {noidung: 'z'}); tkGom(); const d = tkThan('/trochuyen/tep', {k: 1});"
                 " tkXong(); return [g, a, b, c, d, TK.ds.length, TK.gui];")
        g, a, b, c, d, con, gui = o["kq"]
        self.assertEqual(g, {"ma": ["m1", "m2"], "the": [{"ten": "a.txt", "co": 3, "con": True}, {"ten": "b.png", "co": 4, "con": True}]})
        self.assertEqual(a, {"noidung": "x", "tep": ["m1", "m2"]})
        self.assertEqual(b, {"noidung": "y"})                                                          # dùng 01 lần
        self.assertEqual(c, {"noidung": "z", "tep_ids": ["m1", "m2"]})                                 # A26 câu chờ
        self.assertEqual(d, {"k": 1})
        self.assertEqual((con, gui), (0, None))
        self.assertTrue(o["an"])

    def test_dan_dai_nguong(self):
        o = chay("const d = n => 'x'.repeat(n); const dong = n => Array(n).fill('a').join('\\r\\n');"
                 " return [tkDai(d(12000)), tkDai(d(12001)), tkDai(dong(150)), tkDai(dong(151)), tkDai(''), tkDai(null)];")
        self.assertEqual(o["kq"], [False, True, False, True, False, False])

    def test_the_tin_da_gui(self):
        o = chay("return [tkTinHtml({vai: 'nguoi', tep: [{ten: 'Baocao_Nap_Tuan47.csv', co: 49152, con: true}]}),"
                 " tkTinHtml({vai: 'nguoi', tep: [{ten: 'Hoadon_Shopee.png', co: 1, con: false}, {ten: '<x>.csv', co: 2048, con: true}]}),"
                 " tkTinHtml({vai: 'nguoi'})];")
        con, mat, rong = o["kq"]
        self.assertIn("Baocao_Nap_Tuan47.csv", con)
        self.assertIn("48 KB", con)
        self.assertNotIn("tk-dadon", con)
        self.assertIn('data-i="image-off"', mat.replace("image-off", "image-off"))
        self.assertIn("không còn xem lại được", mat)                                                   # QĐ455 cột A (CPO T805-CHU-DADON)
        self.assertIn('aria-label="Hoadon_Shopee.png không còn xem lại được"', mat)
        self.assertIn("Tệp không còn trên máy chủ. Cần AI đọc lại thì đính kèm lại.", mat)
        self.assertIn("&lt;x&gt;.csv", mat)
        self.assertEqual(rong, "")


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemNoiVaoTrang(unittest.TestCase):
    def test_noi_trang(self):
        js = kn_node.doc("app.js")
        g = js[js.index("async function guiTin(chu) {"):]
        g = g[:g.index("\n}\n")]
        nd = g.index("const nd = ")
        self.assertLess(nd, g.index("tkChan(() => guiTin(chu))"))                                     # chặn sau khi có nd, trước khi xóa ô
        self.assertLess(g.index("tkChan(() => guiTin(chu))"), g.index("o.value = ''; cao();"))
        self.assertIn("tinHtml({vai: 'nguoi', noidung: nd, tep: tg ? tg.the : undefined})", g)
        self.assertIn("api('/trochuyen', {hoithoai_id: D.htId, noidung: nd, mohinh_id: gh})", g)     # bài Y31 giữ
        h = js[js.index("async function hcXep(chu) {"):js.index("async function hcHuy(")]
        self.assertIn("tkChan(() => hcXep(chu))", h)
        a = js[js.index("async function api(duong, than) {"):js.index("  try {", js.index("async function api(duong, than) {"))]
        self.assertIn("tkThan(duong, than)", a)
        self.assertIn("tkTinHtml(x)", js[js.index("function tinHtml(x) {"):js.index("function veTin(")])
        self.assertIn("\ntkGan();\n", js)

    def test_html_css(self):
        h = kn_node.doc("index.html")
        c = h[h.index("/* <TEPDK>"):h.index("/* </TEPDK> */")]
        self.assertIn(".mb .p17-phim,body.dien-thoai .p17-phim{display:none}", c)                     # QĐ754: phím tắt chỉ máy tính
        self.assertIn(".mb .tk-cong{width:44px;height:44px}", c)
        self.assertIn("body.dien-thoai .tcm-hop .c{flex-direction:column-reverse}", c)
        self.assertNotRegex(c, r"border-left:\s*[2-9]")                                               # QĐ575
        self.assertNotRegex(c, r"#[0-9a-fA-F]{3,8}\b")
        for co in re.findall(r"font-size:(\d+)px", c):
            self.assertIn(co, {"12", "13", "14", "16", "18"})


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDuongThatTepDk(NenDl):
    """QĐ738 (1): hàm giao diện thật → máy chủ thật. (1) đầu báo tải lên do `tkTai` đặt → A04 thật 200; (2) thân tin do `tkGom`
    + `tkThan` dựng → A31 thật 200; (3) màn xem thật → `tkTinHtml` vẽ đúng tên, cỡ, chưa "không còn"."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.hethong.taikhoan import phien
        self.sql("Baomat", "UPDATE nguoidung SET trangthai = 'dung' WHERE id = ?", (self.ng,))
        self.c = TestClient(khoidong.app)
        self.c.cookies.set("igm360_phien", phien.tao(self.ng, "x", self.dl))

    def test_tai_gui_xem_duong_that(self):
        o = chay("tkThem(new File(['x'], 'Hóa đơn tháng 11.csv')); return 0;")
        dau = o["xhr"][0]["dau"]
        r = self.c.post(o["xhr"][0]["u"], content="ngày,tiền\n".encode("utf-8"), headers=dau)          # (1)
        self.assertEqual(r.status_code, 200, r.text)
        ma = r.json()["ma_tep"]
        o = chay("TK.ds = [{so: 1, ten: 'Hóa đơn tháng 11.csv', co: 1, ma: " + json.dumps(ma) + "}]; tkGom();"
                 " return tkThan('/trochuyen', {hoithoai_id: null, noidung: 'Đối chiếu giúp mình', mohinh_id: null});")
        from unittest import mock
        from maychu.hethong.mohinh import trochuyen
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json=o["kq"], headers=DAU)                              # (2)
        self.assertEqual(r.status_code, 200, r.text)
        ht = r.json()["hoithoai_id"]
        tin = self.c.get("/api/trochuyen/" + ht).json()["tinnhan"]                                    # (3)
        o = chay("return tkTinHtml(" + json.dumps(tin[0]) + ");")
        self.assertIn("Hóa đơn tháng 11.csv", o["kq"])
        self.assertIn("1 KB", o["kq"])
        self.assertNotIn("tk-dadon", o["kq"])


if __name__ == "__main__":
    unittest.main()
