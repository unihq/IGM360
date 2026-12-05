"""Bài kiểm 0.11.0 P17 T8-04 – A26 hàng chờ gõ chen, phần GIAO DIỆN (PD62, QĐ441 chữ 15b, J05; G1 (12) QĐ568; TẠM P17-06,
P17-20 (CPO CHU-T804), TẠM hàng đầy (CTO HOI-CHU-T804); CDA PTD-23 mục 46.4, 50, 50.1; bản vẽ TC_xephang, TC_xephang1).

Chạy khối `// <HANGCHO>` thật của app.js bằng node với DOM / `api` giả (không trình duyệt); 01 bài đường thật: hàm giao diện →
máy chủ thật (QĐ738 (1)). Số đo thật 03 khổ × Sáng / Tối: CDO soát chéo, QA M13.
"""
import json
import re
import subprocess
import tempfile
import time
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd62_t804_hangcho import HDR, NenT804
from maychu.hethong.mohinh import docchu, hangcho


def luat(html, chon):   # cùng cách đọc luật CSS của test_pd58_giaodien
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


def khoi(js: str) -> str:
    a = js.index("const esc = ")
    b = js.index("const CHU_TC = {")
    c = js.index("\n};", b) + 3
    i = js.index("// <HANGCHO> ")
    return js[a:js.index("\n", a)] + "\n" + js[b:c] + "\n" + js[i:js.index("// </HANGCHO>", i)]


GIA = """
const ICON = new Proxy({}, {get: (_, k) => '<svg width="24" height="24" stroke="x" style="color:x" data-i="' + String(k) + '"></svg>'});
const icoMau = (svg, mau, co) => svg.replace('style="color:x"', 'style="color:' + mau + '"').replace('width="24"', 'width="' + co + '"');
const PHAN = {}, GOI = [], BAO = [], MO = []; let CUON = 0, BO = 0;
const $ = s => PHAN[s] || null;
const D = {htId: 'h1'}; const LUOT = {id: null};
function phanTu(id) { return PHAN[id] = {innerHTML: '', value: '', dataset: {}, attr: {}, setAttribute(k, v) { this.attr[k] = v; },
  nextElementSibling: {textContent: ''}}; }
phanTu('#hc-ds'); phanTu('#tc-o'); phanTu('#tc-xep');
let TRA = [];   // câu trả lời của api giả theo thứ tự; phần tử {loi: {...}} → ném lỗi
async function api(u, b) { GOI.push([u, b === undefined ? null : b]); const t = TRA.shift();
  if (t && t.loi) { const e = new Error(t.loi.message || 'lỗi'); Object.assign(e, t.loi); throw e; } return t || {}; }
const bao = (t, k) => BAO.push([t, k]); const cau = s => s; const cuonDay = () => { CUON++; };
const ttCnBo = () => { BO++; };
async function moHt(id) { MO.push(id); }
"""


def chay(kich: str, tra=None, d=None) -> dict:
    ma = (GIA + khoi(kn_node.doc("app.js")) + "\n"
          + "TRA = " + json.dumps(tra or []) + ";\n" + (f"Object.assign(D, {json.dumps(d)});\n" if d else "")
          + "(async () => { const kq = await (async () => { " + kich + " })();"
          " console.log(JSON.stringify({kq: kq === undefined ? null : kq, goi: GOI, bao: BAO, mo: MO, ds: HC.ds, o: PHAN['#tc-o'].value,"
          " html: PHAN['#hc-ds'].innerHTML, bo: BO})); })().catch(e => { console.error(e.stack); process.exit(3); });\n")
    with tempfile.TemporaryDirectory() as tm:
        p = f"{tm}/hc.js"
        with open(p, "w", encoding="utf-8") as f:
            f.write(ma)
        r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


CHO = "Đang chờ · sẽ gửi sau lượt này"


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemKhoiHangCho(unittest.TestCase):

    def test_cau_cho_chu_15b_icon_nhan_doc(self):
        o = chay("HC.ht = 'h1'; HC.ds = [{cho_id: 'a1', noidung: 'Thêm <b>THB</b>', trangthai: 'cho'}]; hcVe();")
        h = o["html"]
        self.assertIn('<div class="hc-noi">Thêm &lt;b&gt;THB&lt;/b&gt;</div>', h)                      # nội dung qua esc
        self.assertIn('data-i="clock"', h)
        self.assertIn('style="color:var(--phu)" data-i="clock"', h.replace('width="14" ', ''))
        self.assertIn("<span>" + CHO + "</span>", h)
        self.assertIn('aria-label="Hủy câu chờ">Hủy</button>', h)
        self.assertIn('data-hc-huy="a1"', h)

    def test_cau_da_dung_03_ma_bao(self):   # CDA 50 (3), (5): G1 (12) · P17-20 · PD17 có xưng hô
        o = chay("HC.ht = 'h1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'dung', ma_bao: 'dung'},"
                 " {cho_id: 'b', noidung: 'B', trangthai: 'dung', ma_bao: 'loi'}, {cho_id: 'c', noidung: 'C', trangthai: 'dung', ma_bao: 'mat_tep'}];"
                 " XH.goi = 'anh'; hcVe();")
        h = o["html"]
        self.assertEqual(h.count('class="hc-muc dung"'), 3)
        NB = " "   # CDO VE-T804-DUNG: không ngắt cụm "bị dừng", "bị lỗi", "máy chủ", "tải lại tệp"
        self.assertIn("<span>Chưa làm tin này: lượt đã bị" + NB + "dừng</span>", h)
        self.assertIn("<span>Chưa làm tin này: lượt trước bị" + NB + "lỗi</span>", h)
        self.assertIn("<span>Tệp đính kèm không còn trên máy" + NB + "chủ, anh tải" + NB + "lại" + NB + "tệp</span>", h)
        self.assertEqual(h.count('style="color:var(--canh)" data-i="circle-alert"'), 2)                 # DG_loi, DG_mattep
        self.assertEqual(h.count('style="color:var(--phu)" data-i="square"'), 1)                          # DG_dung
        self.assertNotIn(CHO, h)
        self.assertEqual(h.count('aria-label="Hủy câu chờ"'), 3)                                       # Hủy được (15b)

    def test_chu_mat_tep_trung_may_chu(self):
        js = kn_node.doc("app.js")
        self.assertIn("get matTep() { return (typeof xh === 'function' ? xh : String)(" + json.dumps(docchu.CHU_DINHKEM["mat_tep"], ensure_ascii=False).replace('"', "'") + "); }", js)

    def test_cuoc_khac_khong_hien(self):
        o = chay("HC.ht = 'h2'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}]; hcVe();")
        self.assertEqual(o["html"], "")

    def test_nut_gui_sau_luot_nay(self):
        o = chay("hcVe(); return [PHAN['#tc-xep'].attr['aria-label'], PHAN['#tc-xep'].nextElementSibling.textContent,"
                 " PHAN['#tc-xep'].innerHTML.includes('data-i=\"arrow-up\"'), PHAN['#tc-xep'].innerHTML.includes('var(--chu-tren-nut)')];")
        self.assertEqual(o["kq"], ["Gửi sau lượt này", "Gửi sau lượt này · Esc vẫn dừng lượt đang chạy", True, True])

    def test_xep_200(self):
        o = chay("PHAN['#tc-o'].value = '  Thêm tỷ giá THB nữa nhé '; await hcXep();", tra=[{"cho_id": "c1", "vitri": 1}])
        self.assertEqual(o["goi"], [["/trochuyen/h1/cho", {"noidung": "Thêm tỷ giá THB nữa nhé"}]])
        self.assertEqual(o["o"], "")
        self.assertEqual([(x["cho_id"], x["noidung"], x["trangthai"]) for x in o["ds"]], [("c1", "Thêm tỷ giá THB nữa nhé", "cho")])
        self.assertIn(CHO, o["html"])
        self.assertEqual(o["bo"], 1)                                                                     # khối trích bỏ như gửi thẳng

    def test_xep_409_day_tra_chu_ve_o(self):
        o = chay("XH.goi = 'anh'; PHAN['#tc-o'].value = 'Câu 11'; await hcXep();",
                 tra=[{"loi": {"status": 409, "ma": "hangcho_day", "message": "hangcho_day"}}])
        self.assertEqual(o["o"], "Câu 11")
        self.assertEqual(o["bao"], [["Hàng chờ đã đủ 10 câu. Anh hủy bớt câu chờ rồi gửi lại.", "loi"]])
        self.assertEqual(o["ds"], [])

    def test_xep_khi_may_ranh_theo_luot_moi(self):   # M5 A + CDA 50 (4): /cho trả luot_tiep → mở lại cuộc theo lượt đó
        o = chay("PHAN['#tc-o'].value = 'Câu'; await hcXep();", tra=[{"cho_id": "c1", "vitri": 1, "luot_tiep": {"cho_id": "c1", "luot_id": "l2"}}])
        self.assertEqual((o["mo"], o["ds"]), (["h1"], []))

    def test_xep_chua_co_cuoc_giu_chu(self):
        o = chay("PHAN['#tc-o'].value = 'Câu'; await hcXep();", d={"htId": None})
        self.assertEqual((o["goi"], o["o"]), ([], "Câu"))

    def test_huy_200_va_409(self):
        o = chay("HC.ht = 'h1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}, {cho_id: 'b', noidung: 'B', trangthai: 'cho'}];"
                 " await hcHuy('a');", tra=[{"ok": True}])
        self.assertEqual((o["goi"], [x["cho_id"] for x in o["ds"]]), ([["/trochuyen/cho/a/huy", {}]], ["b"]))
        o = chay("HC.ht = 'h1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}]; await hcHuy('a');",
                 tra=[{"loi": {"status": 409, "ma": "da_chay"}}, {"hang_cho": [], "the_he": "t1"}])
        self.assertEqual([g[0] for g in o["goi"]], ["/trochuyen/cho/a/huy", "/trochuyen/h1"])              # đã chạy: tải lại hàng
        self.assertEqual((o["ds"], o["bao"]), ([], []))

    def test_the_he_doi_tra_chu_ve_o(self):   # M4 A: khởi động lại → báo P17-06, chữ câu mất trả về ô nhập
        o = chay("HC.theHe = 't1'; HC.ht = 'h1'; HC.chu = {a: 'Câu dài đầy đủ'}; HC.ds = [{cho_id: 'a', noidung: 'Câu dài đầy đủ', trangthai: 'cho'}];"
                 " hcTuXem('h1', {hang_cho: [], the_he: 't2'});")
        self.assertEqual(o["o"], "Câu dài đầy đủ")
        self.assertEqual(o["bao"], [["Phần mềm vừa khởi động lại nên câu chờ gửi đã mất. Gõ lại câu nếu vẫn cần.", "thongtin"]])
        o = chay("HC.theHe = 't1'; HC.ht = 'h1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}];"
                 " hcTuXem('h1', {hang_cho: [{cho_id: 'a', noidung_rut: 'A', tep_so: 0, trangthai: 'dung', ma_bao: 'dung'}], the_he: 't1'});")
        self.assertEqual((o["bao"], o["o"], o["ds"][0]["trangthai"]), ([], "", "dung"))                 # cùng thế hệ: chỉ cập nhật

    def test_xem_giu_toan_van_cau_minh_go(self):   # máy chủ trả noidung_rut ≤ 300; trang hiện toàn văn câu mình gõ
        o = chay("HC.chu = {a: 'x'.repeat(400)}; hcTuXem('h1', {hang_cho: [{cho_id: 'a', noidung_rut: 'x'.repeat(300), tep_so: 0,"
                 " trangthai: 'cho'}], the_he: 't1'});")
        self.assertEqual(len(o["ds"][0]["noidung"]), 400)

    def test_sau_luot(self):   # có luot_tiep → mở lại cuộc SAU khi xongLuot vẽ xong; không → tải lại hàng khi còn câu
        o = chay("let xong; const pX = new Promise(r => { xong = r; }); hcSauLuot({loai: 'xong', luot_tiep: {cho_id: 'a', luot_id: 'l2'}}, pX);"
                 " await 0; const truoc = MO.length; xong(); await new Promise(r => setTimeout(r, 5)); return truoc;")
        self.assertEqual((o["kq"], o["mo"]), (0, ["h1"]))
        o = chay("HC.ht = 'h1'; HC.ds = [{cho_id: 'a', noidung: 'A', trangthai: 'cho'}]; hcSauLuot({loai: 'dung'}, null);"
                 " await new Promise(r => setTimeout(r, 5));", tra=[{"hang_cho": [], "the_he": "t1"}])
        self.assertEqual([g[0] for g in o["goi"]], ["/trochuyen/h1"])
        o = chay("hcSauLuot({loai: 'xong'}, null); await new Promise(r => setTimeout(r, 5));")
        self.assertEqual(o["goi"], [])                                                                   # 0 câu chờ: 0 gọi thêm


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemNoiVaoTrang(unittest.TestCase):
    """Chỗ khối HANGCHO nối vào trang (dò dòng mã) + CSS theo bản vẽ / số đo CDO."""

    def test_noi_trang(self):
        js = kn_node.doc("app.js")
        g = js[js.index("async function guiTin(chu) {"):js.index("async function napTab()")]
        self.assertTrue(g.split("\n")[1].startswith("  const o = $('#tc-o'); if (typeof hcChen === 'function' && hcChen()) return hcXep(chu);"), g[:300])
        self.assertIn("const hcChen = () => S.tc === 'dang' || hcCho();", js)
        # T8-07 PD63 (CPO 05/12 theo kiemthu/AGENTS.md dòng 24): chỉ đổi chuỗi tìm – hcSauLuot(e, pX) vẫn gọi ngay sau xongLuot trong
        # khối xong / dung; dòng gySauLuot (chỉ khi xong, không luot_tiep) đứng sau nên dấu "}" dời xuống dòng đó
        self.assertIn("const pX = xongLuot(ds, e.tra_loi, gh);\n      if (typeof hcSauLuot === 'function') hcSauLuot(e, pX);", js.replace("\r\n", "\n"))
        self.assertIn("hcSauLuot(e, pX);   // 0.11.0 T8-04: lượt kế của hàng chờ / câu chờ đổi trạng thái\n      if (e.loai === 'xong' && "
                      "!e.luot_tiep && typeof gySauLuot === 'function') gySauLuot(pX); }", js.replace("\r\n", "\n"))
        self.assertIn("  if (typeof hcTuXem === 'function') hcTuXem(id, d); }", js)
        self.assertIn("  if (typeof hcVe === 'function') hcVe();", js)
        self.assertIn("else if ('tcXep' in d) { await guiTin(); return; }", js)
        self.assertIn("else if (d.hcHuy) { await hcHuy(d.hcHuy); return; }", js)

    def test_html_css(self):
        h = kn_node.doc("index.html")
        self.assertIn('<div data-s="tc:co dang" id="ds-tin"></div><div data-s="tc:co dang" id="hc-ds"></div>', h)
        self.assertIn('<span class="tc-xep-o" data-s="tc:dang"><button type="button" class="nut-tron" id="tc-xep" data-tc-xep></button>'
                      '<span class="tc-dung-nhan" aria-hidden="true"></span></span>', h)
        noi, = luat(h, ".hc-noi")
        for x in ("background:var(--khoi)", "border:1px dashed var(--vien)", "padding:10px 14px", "font-size:14px"):
            self.assertIn(x, noi)
        self.assertIn("font-size:12px", luat(h, ".hc-hang")[0])
        self.assertEqual(luat(h, "#app:not(.mb) .hc-hang>svg"), ["margin-top:7px;flex:none"])              # CDO mục D
        self.assertEqual(luat(h, "#app:not(.mb) .hc-hang>span"), ["padding-top:5px"])
        self.assertEqual(luat(h, ".mb .hc-hang"), ["display:grid;grid-template-columns:14px minmax(0,1fr)"])
        self.assertEqual(luat(h, ".mb .hc-hang>button"), ["grid-column:1/-1;justify-self:start"])
        self.assertIn("gap:4px", luat(h, ".hc-muc")[0])
        huy, = luat(h, ".hc-huy")
        for x in ("font-size:12px", "color:var(--chu)", "border-radius:6px", "padding:0 8px", "height:28px", "border:0"):
            self.assertIn(x, huy)
        self.assertEqual(luat(h, ".mb .hc-huy"), ["min-width:44px;height:44px"])
        self.assertIn(".tc-nhap:has(#tc-o:not(:placeholder-shown)) .tc-dung-o{display:none}", h)
        self.assertIn(".tc-nhap:has(#tc-o:not(:placeholder-shown)) .tc-xep-o:not([hidden]){display:inline-flex}", h)
        k = h[h.index("/* <HANGCHO>"):h.index("/* </HANGCHO> */")]
        self.assertNotIn("border-left", k)                                                               # QĐ575
        self.assertEqual(set(re.findall(r"font-size:(\d+)px", k)), {"12", "14"})


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDuongThatHangCho(NenT804):
    """QĐ738 (1): hàm giao diện thật → máy chủ thật. (1) chạy `hcXep` của app.js, ghi lời gọi; (2) POST nguyên thân lên A26 thật
    → 200; (3) GET cuộc thật → `hcTuXem` của app.js vẽ câu chờ có đúng mã máy chủ; (4) `hcHuy` → POST huy thật → hàng rỗng."""

    def test_xep_xem_huy_duong_that(self):
        ht, _ = self.bat_dau()
        c = self.api()
        o = chay("PHAN['#tc-o'].value = 'Thêm tỷ giá THB nữa nhé'; await hcXep();", tra=[{"cho_id": "tam", "vitri": 1}],
                 d={"htId": ht})                                                                          # (1)
        (u, than), = o["goi"]
        r = c.post("/api" + u, json=than, headers=HDR)                                                    # (2)
        self.assertEqual(r.status_code, 200, r.text)
        ma = r.json()["cho_id"]
        d = c.get(f"/api/trochuyen/{ht}", headers=HDR).json()                                            # (3)
        o = chay("hcTuXem(" + json.dumps(ht) + ", " + json.dumps(d) + ");", d={"htId": ht})
        self.assertIn(f'data-hc="{ma}"', o["html"])
        self.assertIn(CHO, o["html"])
        o = chay("HC.ht = " + json.dumps(ht) + "; HC.ds = [{cho_id: " + json.dumps(ma) + ", noidung: 'x', trangthai: 'cho'}];"
                 " await hcHuy(" + json.dumps(ma) + ");", tra=[{"ok": True}], d={"htId": ht})              # (4)
        (u, than), = o["goi"]
        self.assertEqual(c.post("/api" + u, json=than, headers=HDR).json(), {"ok": True})
        self.assertEqual(hangcho.ds(ht), [])
        self.mo.set()
        self.cho_het(ht)
        time.sleep(0.05)


if __name__ == "__main__":
    unittest.main()
