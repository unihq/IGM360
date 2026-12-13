"""Bài kiểm 0.11.0 P17 T8-07 – phần GIAO DIỆN: PD63 gợi ý câu tiếp (khối `// <GOIY>`) và PD65 lệnh "/" (khối `// <LENH>`).

Căn cứ: QĐ443 (mặc định tắt), QĐ546 (8), QĐ698 (2) tên + mô tả 05 lệnh, QĐ702 F17b, QĐ756 bảng lệnh HC17c, CHU_TC '4d'; Tasklist
T8-07 (chờ 1.200 ms, ≤ 05 lần / lượt, 01 lần 01 lúc); CDO 07-2 (">" là nút), 07-6 ("/" + chữ không khớp → ẩn bảng).
Chạy 02 khối thật của app.js bằng node với DOM / fetch giả (0 trình duyệt, 0 máy chủ, 0 AI). Số đo thật 03 khổ: CDO, QA.
"""
import json
import re
import subprocess
import tempfile
import unittest

from kiemthu.ban0110 import kn_node


def khoi(js: str) -> str:
    d4 = re.search(r"\n  '4d': (\[.*\]),", js).group(1)   # CHU_TC '4d' – bảng chữ anh duyệt
    i = js.index("// <GOIY> ")
    j = js.index("// </LENH>", i)
    lenh = re.search(r"\n  lenh: '([^']*)',", js[js.index("const CHU_TK = {"):]).group(1)
    return ("const CHU_TC = {'4d': " + d4 + "};\nconst CHU_TK = {lenh: " + json.dumps(lenh, ensure_ascii=False) + "};\n"
            + js[i:j])


GIA = """
const esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const cau = s => s;
const PHAN = {}, BAO = [], NGHE = {}, MENU = [], GOI = [], DA = [];
const $ = s => PHAN[s] || null;
const S = {trang: '08', tc: 'co'}; const D = {htId: 'h1', tin: [{id: 1}], dsmh: null, hong: {}}; const LUOT = {id: null};
const ON = {go: false}; const MIC = {R: null}; const window = {};
const onEnterGui = (ev, dangGo) => !dangGo && !ev.isComposing && ev.key === 'Enter' && !ev.shiftKey;   // như app.js (bỏ phần cảm ứng) const ve = () => {}; const onTran = h => Math.round(h * 0.4); let innerHeight = 900;
const bao = (t, k) => BAO.push([t, k]);
const tkDangKy = m => MENU.push(m); const TK = {menu: MENU};
const addEventListener = (k, f) => { (NGHE['w' + k] = NGHE['w' + k] || []).push(f); };
const document = {activeElement: null, addEventListener: (k, f, cap) => { (NGHE[k] = NGHE[k] || []).push([f, !!cap]); },
  querySelector: s => (s === '[data-tc-moi]' ? {click: () => DA.push('moi')} : null), createElement: () => ({})};
class Event { constructor(k) { this.type = k; } }
const getComputedStyle = () => ({});
let TRA = {goiy: []}, TRA_CONG = {bat: true};
const fetch = (u, o) => { GOI.push([u, o && o.body ? JSON.parse(o.body) : null]);
  const d = u.endsWith('/congtac') ? TRA_CONG : TRA; return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve(d)}); };
const api = async (u, t) => { GOI.push(['/api' + u, t]); return {bat: t.bat}; };
const tdDung = async () => DA.push('dung'); const p14XuatMd = async ma => { DA.push('xuat:' + ma); return 'Cuoc_thu.md'; };
const MH = {}; const veNutMh = () => DA.push('veNutMh'); const napDsMh = async () => true; const veLaiMh = () => DA.push('moBangMh');
const dongMh = () => {}; const tenNguon = g => g.ten; const tenMh = ma => ma; let GHIM = null;
const ghimKhoa = () => GHIM; const datGhim = async k => { GHIM = k; DA.push('ghim:' + k); return true; };
const O = {id: 'tc-o', value: '', selectionStart: 0, selectionEnd: 0, placeholder: 'Nhập tin', disabled: false, readOnly: false,
  style: {}, classList: {add() {}, remove() {}}, parentElement: null, focus() {}, setSelectionRange(a) { this.selectionStart = this.selectionEnd = a; },
  dispatchEvent() {}, removeAttribute() {}, setAttribute() {}, addEventListener() {}};
PHAN['#tc-o'] = O; document.activeElement = O;
const doi = v => { O.value = v; O.selectionStart = O.selectionEnd = v.length; };
const cho = () => new Promise(r => setTimeout(r, 0));
"""


def chay(kich: str) -> dict:
    js = khoi(kn_node.doc("app.js"))
    with tempfile.TemporaryDirectory() as t:
        p = f"{t}/k.js"
        with open(p, "w", encoding="utf-8") as f:
            f.write(GIA + js + "\n(async () => { const KQ = {};\n" + kich
                    + "\nprocess.stdout.write(JSON.stringify(KQ)); })().catch(e => { console.error(e.stack); process.exit(1); });\n")
        r = subprocess.run([kn_node.NODE, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout)


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemLenh(unittest.TestCase):
    def test_go_gach_cheo_hien_dung_05_lenh_qd698(self):
        kq = chay("KQ.ds = lhLoc('/').map(x => [x.ma, x.ten, x.mota]); KQ.m = lhLoc('/M').map(x => x.ma); KQ.x = lhLoc('/xyz');"
                  "KQ.giua = lhLoc('xem /new'); KQ.cach = lhLoc('/new '); KQ.mem = lhLoc('/memory').map(x => x.ma);")
        self.assertEqual(kq["ds"], [
            ["new", "Trò chuyện mới", "Bắt đầu cuộc trò chuyện mới"], ["stop", "Dừng", "Dừng lượt đang trả lời"],
            ["model", "Đổi mô hình", "Mở bảng chọn mô hình, hoặc gõ /model kèm tên mô hình"],
            ["export", "Xuất ra tệp .md", "Tải cuộc trò chuyện này về thành tệp .md"], ["help", "Trợ giúp", "Xem các lệnh của phần mềm"],
            ["memory", "Bộ nhớ", "Xem mục lục điều AI đã nhớ trong bộ não"]])   # 0.12.5 T125-01 (QĐ546 (8), QĐ858, QĐ860): +/memory, chữ TẠM
        self.assertEqual(kq["m"], ["model", "memory"])   # 0.12.5 T125-01: "/M" khớp đầu cả /memory
        self.assertEqual(kq["x"], [])          # 07-6: "/" + chữ không khớp → 0 dòng → ẩn bảng
        self.assertIsNone(kq["giua"])         # lệnh chỉ ở đầu ô nhập
        self.assertIsNone(kq["cach"])
        self.assertEqual(kq["mem"], ["memory"])   # R2: 0.11.0 chưa có /memory; 0.12.5 T125-01 thêm (QĐ546 (8), QĐ860)

    def test_khong_co_lenh_ngoai_pham_vi(self):
        js = kn_node.doc("app.js")
        k = js[js.index("// <LENH> "):js.index("// </LENH>")]
        for tu in ("'compact'", "'clear'", "'skill'"):   # 0.12.5 T125-01: /memory vào phạm vi (QĐ860)
            self.assertNotIn(tu, k)

    def test_gui_lenh_chay_tai_cho_khong_gui_ai(self):
        kq = chay("KQ.a = lhGui('/export'); await cho(); KQ.b = lhGui('/newsletter'); KQ.c = lhGui('/stop'); await cho();"
                  "KQ.d = lhGui('/new'); KQ.bao = BAO; KQ.da = DA;")
        self.assertTrue(kq["a"])
        self.assertFalse(kq["b"])             # không phải lệnh → gửi như tin thường
        self.assertTrue(kq["c"])
        self.assertTrue(kq["d"])
        self.assertIn(["Đã tải cuộc trò chuyện về: Cuoc_thu.md.", "xong"], kq["bao"])   # F17b QĐ702
        self.assertIn(["Không có lượt nào đang trả lời.", "thongtin"], kq["bao"])        # TẠM P17-09
        self.assertEqual(kq["da"], ["xuat:h1", "moi"])

    def test_xuat_khi_chua_co_tin(self):
        kq = chay("D.tin = []; lhGui('/export'); await cho(); KQ.bao = BAO; KQ.da = DA;")
        self.assertEqual(kq["bao"], [["Chưa có tin nào để xuất.", "thongtin"]])
        self.assertEqual(kq["da"], [])

    def test_stop_khi_dang_tra_loi(self):
        kq = chay("LUOT.id = 'l1'; S.tc = 'dang'; lhGui('/stop'); await cho(); KQ.da = DA; KQ.bao = BAO;")
        self.assertEqual(kq["da"], ["dung"])
        self.assertEqual(kq["bao"], [])

    def test_model_khong_chu_mo_bang_chon(self):
        kq = chay("lhGui('/model'); await cho(); await cho(); KQ.da = DA; KQ.noi = MH.noi;")
        self.assertEqual(kq["noi"], "chat")
        self.assertIn("moBangMh", kq["da"])

    def test_model_kem_ten(self):
        kq = chay("const TRA_LOI = []; PHAN['#ds-tin'] = {insertAdjacentHTML: (_, h) => TRA_LOI.push(h)};"
                  "D.dsmh = {nhom: [{nhom: 'claude', ten: 'Claude', mohinh: [{ma: 'opus', khoa: 'k-opus'}, {ma: 'sonnet', khoa: 'k-son'}]},"
                  " {nhom: 'chatgpt', ten: 'ChatGPT', mohinh: [{ma: 'gpt-5', khoa: 'k-g5'}, {ma: 'gpt-5-mini', khoa: 'k-g5m'}]}]};"
                  "await lhChay('model', 'Opus'); await lhChay('model', 'gpt'); await lhChay('model', 'gpt-5'); await lhChay('model', 'xyz');"
                  "await lhChay('model', 'gpt-5'); KQ.tra = TRA_LOI; KQ.da = DA;")
        t = [re.sub(r"<[^>]+>", "", x).replace("&quot;", '"') for x in kq["tra"]]
        self.assertEqual(t[0], "Đã chuyển sang Claude · opus.")
        self.assertEqual(t[1], '"gpt" khớp nhiều mô hình: ChatGPT · gpt-5, ChatGPT · gpt-5-mini. Gõ đủ tên hơn hoặc mở bảng chọn.')
        self.assertEqual(t[2], "Đã chuyển sang ChatGPT · gpt-5.")
        self.assertEqual(t[3], 'Không có mô hình nào khớp "xyz". Gõ /model để mở bảng chọn.')
        self.assertEqual(t[4], "Đang dùng ChatGPT · gpt-5. Gõ /model kèm tên để đổi.")
        self.assertEqual([x for x in kq["da"] if x.startswith("ghim:")], ["ghim:k-opus", "ghim:k-g5"])
        self.assertTrue(all('class="tn ai lh-tra"' in x for x in kq["tra"]))   # bong bóng cục bộ, không hàng nút (07-9 A)

    def test_phim_bat_o_pha_capture(self):
        kq = chay("KQ.cap = (NGHE.keydown || []).map(x => x[1]);")
        self.assertIn(True, kq["cap"])        # Esc / Enter của bảng lệnh chạy trước Esc dừng lượt, Enter gửi tin

    def test_enter_lenh_du_chay_tai_cho_ke_ca_khi_dang_tra_loi(self):
        kq = chay("const f = NGHE.keydown.find(x => x[1])[0]; const ev = v => { doi(v); const e = {key: 'Enter', target: O, shiftKey: false,"
                  " isComposing: false, chan: 0, preventDefault() { this.chan++; }, stopImmediatePropagation() { this.chan++; }}; f(e); return e.chan; };"
                  "LUOT.id = 'l1'; S.tc = 'dang'; KQ.stop = ev('/stop'); await cho(); KQ.da = DA.slice(); KQ.o = O.value;"
                  "KQ.thuong = ev('xin chào'); KQ.la = ev('/newsletter'); KQ.go = (ON.go = true, ev('/new'));")
        self.assertEqual(kq["stop"], 2)                                                  # chặn Enter gửi tin / xếp hàng
        self.assertIn("dung", kq["da"])                                                 # /stop khi đang trả lời → Dừng
        self.assertEqual(kq["o"], "")
        self.assertEqual((kq["thuong"], kq["la"], kq["go"]), (0, 0, 0))                    # tin thường, lệnh lạ, đang gõ dấu → để trang gửi


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemGoiY(unittest.TestCase):
    def test_hang_so_va_chu_4d(self):
        kq = chay("KQ.cho = GY_CHO; KQ.lan = GY_LAN; KQ.chu = CHU_GY; KQ.menu = MENU.map(m => [m.id, m.thu, !!m.vach, m.ic, m.nhan(), !!m.giu]);")
        self.assertEqual((kq["cho"], kq["lan"]), (1200, 5))
        self.assertEqual(kq["chu"], {"menu": "Gợi ý câu tiếp theo", "nhan": "Gợi ý câu tiếp theo, bấm Tab để nhận"})
        self.assertEqual(kq["menu"], [["goiy", 90, True, "sparkles", "Gợi ý câu tiếp theo", True]])

    def test_so_chu_bo_dau(self):
        kq = chay("KQ.a = gyCon('toi muon', 'Tôi muốn xem báo cáo'); KQ.b = gyCon('Tôi mua', 'Tôi muốn xem'); KQ.c = gyTu(' xem báo cáo');"
                  "KQ.d = gyCon('Đa', 'đã xong'); KQ.e = gyCon('Tôi muốn xem', 'Tôi muốn xem'); KQ.g = gyGap('ĐƯỜNG').length;")
        self.assertEqual(kq["a"], " xem báo cáo")
        self.assertEqual(kq["b"], "")
        self.assertEqual(kq["c"], " xem")
        self.assertEqual(kq["d"], " xong")
        self.assertEqual(kq["e"], "")
        self.assertEqual(kq["g"], 5)          # 01 ký tự vào 01 ký tự ra

    def test_luot_xong_hoi_a28_roi_nhan_tab(self):
        kq = chay("TRA = {goiy: ['Xem báo cáo tuần này']}; await gyHoi('h1'); await cho();"
                  "KQ.goi = GOI.map(g => [g[0], g[1]]); KQ.sug = GY.sug; KQ.chon = gyChon('');"
                  "doi('xem bao'); KQ.con = gyCon(O.value, gyChon(O.value)); KQ.tu = gyNhan(true); KQ.sau1 = O.value;"
                  "KQ.ca = gyNhan(false); KQ.sau2 = O.value; KQ.het = gyNhan(false);")
        self.assertEqual([g[0] for g in kq["goi"]], ["/api/trochuyen/goiy/congtac"] * 2 + ["/api/trochuyen/goiy"])   # nạp trang + đọc lại
        self.assertEqual(kq["goi"][2], ["/api/trochuyen/goiy", {"hoithoai_id": "h1"}])
        self.assertEqual(kq["sug"], "Xem báo cáo tuần này")
        self.assertEqual(kq["con"], " cáo tuần này")   # gõ theo (không xét hoa / dấu) → phần còn lại vẫn xám
        self.assertEqual(kq["sau1"], "Xem báo cáo")   # → ở cuối chữ: nhận 01 từ
        self.assertTrue(kq["ca"])
        self.assertEqual(kq["sau2"], "Xem báo cáo tuần này")   # Tab: nhận cả câu
        self.assertFalse(kq["het"])

    def test_cong_tac_tat_thi_khong_hoi(self):
        kq = chay("TRA_CONG = {bat: false}; await gyHoi('h1'); await cho(); KQ.goi = GOI.map(g => g[0]); KQ.sug = GY.sug;")
        self.assertNotIn("/api/trochuyen/goiy", kq["goi"])
        self.assertEqual(kq["sug"], "")

    def test_doan_not_toi_da_05_lan_01_luc(self):
        kq = chay("TRA = {goiy: []}; await gyHoi('h1'); await cho(); GOI.length = 0;"
                  "for (let i = 0; i < 7; i++) { doi('cau go thu ' + i); await gyNot(); }"
                  "KQ.n = GOI.filter(g => g[1] && 'dang_go' in g[1]).length; KQ.ds = GOI.map(g => g[1].dang_go);"
                  "await gyHoi('h1'); await cho(); GOI.length = 0; TRA = {goiy: []};"
                  "doi('song song 1'); const p = gyNot(); doi('song song 2'); await gyNot(); await p; KQ.cung = GOI.length;")
        self.assertEqual(kq["n"], 5)
        self.assertEqual(kq["ds"], ["cau go thu %d" % i for i in range(5)])
        self.assertEqual(kq["cung"], 1)       # 01 lần 01 lúc

    def test_gui_tin_bo_goi_y(self):
        kq = chay("TRA = {goiy: ['Xem báo cáo']}; await gyHoi('h1'); await cho(); KQ.truoc = GY.sug; gyBo(); KQ.sau = GY.sug;"
                  "KQ.chon = gyChon('');")
        self.assertEqual(kq["truoc"], "Xem báo cáo")
        self.assertEqual((kq["sau"], kq["chon"]), ("", ""))

    def test_moc_vao_guiTin_moHt_tcMoi_theoLuot(self):
        js = kn_node.doc("app.js")
        g = js[js.index("async function guiTin(chu) {"):]
        # 05/12 (day_an_toan eaf203a đỏ 04 bài cũ): móc lệnh "/" KHÔNG ở đầu guiTin (giữ cửa sổ 400 / 900 ký tự của bài pd58)
        # mà ở nút Gửi + Enter pha capture; gyBo sau dòng vẽ tin
        self.assertNotIn("lhGui", g[:g.index("\n}\n")])
        d = g.index("$('#ds-tin').innerHTML = cu.map(tinHtml).join('') + toi + htmlChay();")
        self.assertIn("if (typeof gyBo === 'function') gyBo();", g[d:d + 300])
        self.assertIn("else if ('tcGui' in d) { if (typeof lhGui === 'function' && lhGui(($('#tc-o') || {}).value)) return; await guiTin(); return; }", js)
        # CDA SOAT-T807-S2 NÊN (CPO áp): nút "Gửi sau lượt này" cũng chạy lệnh "/" đủ tại chỗ (không vào hàng chờ, không gửi AI);
        # nhánh lệnh đứng TRƯỚC nhánh tcXep cũ (dòng cũ giữ nguyên – bài pd62 t804 dòng 182)
        lx = "else if ('tcXep' in d && typeof lhGui === 'function' && lhGui(($('#tc-o') || {}).value)) return;"
        self.assertIn(lx, js)
        self.assertLess(js.index(lx), js.index("else if ('tcXep' in d) { await guiTin(); return; }"))
        self.assertGreater(js.index(lx), js.index("else if ('tcGui' in d)"))
        self.assertIn("gyBo()", js[js.index("async function moHt(id) {"):][:300])
        self.assertIn("gyBo()", js[js.index("else if ('tcMoi' in d)"):][:120])
        self.assertIn("gySauLuot(pX)", js[js.index("const pX = xongLuot(ds, e.tra_loi, gh);"):][:400])


class KiemCssBangLenh(unittest.TestCase):
    """CDO SOAT-T807-GD L1 (05/12/2026 20:03): ở 1024 mô tả /model, /export bị cắt "…" – bản vẽ HC17c mô tả xuống dòng
    (dòng 52). `.lh-x` khối thường (không flex, không overflow:hidden), `.lh-m` không nowrap / ellipsis; điện thoại giữ cột."""

    def quy_tac(self, chon: str) -> str:
        from pathlib import Path
        css = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        m = re.search(r"\n" + re.escape(chon) + r"\{([^}]*)\}", css)
        self.assertIsNotNone(m, chon)
        return m.group(1)

    def test_mo_ta_xuong_dong_khong_cat(self):
        x, mo = self.quy_tac(".lh-x"), self.quy_tac(".lh-m")
        self.assertIn("display:block", x)
        for cam in ("overflow:hidden", "display:flex"):
            self.assertNotIn(cam, x)
        for cam in ("nowrap", "ellipsis", "overflow"):
            self.assertNotIn(cam, mo)
        self.assertIn("display:flex", self.quy_tac(".mb .lh-x"))                        # 390: tên trên, mô tả dưới


if __name__ == "__main__":
    unittest.main()
