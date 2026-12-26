"""Bài kiểm 0.11.0 P14 cụm ⑤b – T5-05 (PD47, PD48 giao diện; QĐ685 + Bổ sung; CDO T505-CHU-KQ: "Tải thêm" QĐ698).

Chạy khối `// <P14>` của app.js bằng node với DOM / máy chủ / IntersectionObserver giả (0 trình duyệt, 0 máy chủ):
- test_pd47_tu_tai: lần đầu gọi `/trochuyen?gioihan=21` (20 hiện + 01 dò); dòng canh hiện (IntersectionObserver giả báo
  giao) → `gioihan=41`; hết `con_nua` → không còn dòng canh; trình duyệt không có IntersectionObserver → dòng cuối là NÚT
  "Tải thêm" (không icon), bấm → tải 20 kế; tải lại sau lượt giữ số đang hiện + chỗ cuộn cột.
- test_pd48_tin_cu: cuộn lên đầu vùng tin → `GET /trochuyen/{ma}?truoc=<mã tin đầu>&gioihan=30`, ghép trước, bù `scrollTop`
  để tin đang xem đứng yên (lệch 0); `con_cu` false → không gọi nữa; đổi cuộc giữa chừng → bỏ kết quả.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc


def khoi_p14(js: str) -> str:
    i = js.index("// <P14> ")
    return js[i:js.index("// </P14>", i)]


GIA = r"""
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const ICON = {};
const icoMau = (s, m) => '<svg data-ic></svg>', svgLucide = (t) => '<svg class="lucide-' + t + '"></svg>';
let GOI = [], TRA = [], BAO = [];
const api = async (u) => { GOI.push(u); const t = TRA.shift(); if (t instanceof Error) throw t; return t; };
const bao = (t, k) => BAO.push([t, k]), cau = s => s;
const cot = {scrollTop: 0, scrollHeight: 2000, clientHeight: 600, innerHTML: ''};
let IO_CO = true, IO_DS = [];
class IOGia { constructor(f, o) { this.f = f; this.o = o; this.ds = []; IO_DS.push(this); } observe(el) { this.ds.push(el); } disconnect() { this.ds = []; this.tat = true; } }
const D = {ht: [], htId: null, tin: []}, S = {};
let VE_DS = 0;
function veDsHt() { VE_DS++; cot.innerHTML = D.ht.map(x => '<b>' + x.id + '</b>').join('') + p14HtmlCanh(); cot.scrollTop = 0; }
const canh = {dataset: {}};
const document = {querySelector: q => (q === '#ds-ht [data-ht-them]' && cot.innerHTML.includes('data-ht-them')) ? canh : null,
  addEventListener: () => {}, scrollingElement: null};
const $ = q => q === '#ds-ht' ? cot : null;
const vung = {scrollTop: 0, scrollHeight: 3000, clientHeight: 700};
const vungCuon = () => vung;
function veTin(ds, giu) { D.tin = ds; vung.scrollHeight = 100 * ds.length; }
const trang = (n, dau = 0) => Array.from({length: n}, (_, i) => ({id: 'c' + (dau + i)}));
const tin = (a, b) => Array.from({length: b - a}, (_, i) => ({id: 't' + (a + i)}));
"""


def chay(ma_sau: str, co_io: bool = True) -> dict:
    js = doc("app.js")
    ma = (GIA + ("const IntersectionObserver = IOGia;\n" if co_io else "") + khoi_p14(js) + "\n(async () => {" + ma_sau
          + "})().catch(e => { console.log(JSON.stringify({loi: String(e && e.stack || e)})); });\n")
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "p14.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0 or not r.stdout.strip():
        raise AssertionError(r.stderr[-2000:])
    kq = json.loads(r.stdout.strip().splitlines()[-1])
    if "loi" in kq:
        raise AssertionError(kq["loi"])
    return kq


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT505(unittest.TestCase):
    def test_pd47_tu_tai(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true, so_luutru: 2, so_daxoa: 1, nen_bat: false},
                 {hoithoai: trang(40), con_nua: true, so_luutru: 2, so_daxoa: 1},
                 {hoithoai: trang(45), con_nua: false, so_luutru: 2, so_daxoa: 1},
                 {hoithoai: trang(45), con_nua: false, so_luutru: 2, so_daxoa: 1}];
          await napDsHt();
          const a = {goi: [...GOI], canh: cot.innerHTML.includes('data-ht-them'), le: IO_DS.at(-1).o.rootMargin, dem: D.htDem};
          IO_DS.at(-1).f([{isIntersecting: true}]); await new Promise(r => setTimeout(r, 0));
          const b = {goi: GOI.at(-1), so: D.ht.length};
          IO_DS.at(-1).f([{isIntersecting: true}]); await new Promise(r => setTimeout(r, 0));
          const c = {goi: GOI.at(-1), so: D.ht.length, canh: cot.innerHTML.includes('data-ht-them'), tat: IO_DS.every(x => x.tat || !x.ds.length)};
          cot.scrollTop = 777; await napDsHt();                                         // tải lại sau lượt: giữ số đang hiện + chỗ cuộn
          console.log(JSON.stringify({a, b, c, d: {goi: GOI.at(-1), cuon: cot.scrollTop}}));""")
        self.assertEqual(kq["a"]["goi"], ["/trochuyen?gioihan=21"])
        self.assertTrue(kq["a"]["canh"])
        self.assertEqual(kq["a"]["le"], "120px")                                       # lề 120 px (Bổ sung QĐ685)
        self.assertEqual(kq["a"]["dem"], {"luu": 2, "xoa": 1})
        self.assertEqual(kq["b"], {"goi": "/trochuyen?gioihan=41", "so": 40})
        self.assertEqual((kq["c"]["goi"], kq["c"]["so"], kq["c"]["canh"]), ("/trochuyen?gioihan=61", 45, False))
        self.assertEqual(kq["d"], {"goi": "/trochuyen?gioihan=61", "cuon": 777})

    def test_pd47_khong_io_la_nut(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true}, {hoithoai: trang(40), con_nua: true}];
          await napDsHt(); const h = cot.innerHTML; await p14Them();
          console.log(JSON.stringify({h, goi: GOI, io: IO_DS.length}));""", co_io=False)
        nut = kq["h"][kq["h"].index("<button"):]
        self.assertIn('data-ht-them', nut)
        self.assertIn(">Tải thêm<", nut)                                                 # QĐ698 S32 F05-7 (CDO T505-CHU-KQ)
        self.assertNotIn("<svg", nut)                                                     # không icon
        self.assertEqual(kq["goi"], ["/trochuyen?gioihan=21", "/trochuyen?gioihan=41"])
        self.assertEqual(kq["io"], 0)

    def test_pd47_loi_giu_so(self):
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true}, Object.assign(new Error('Mất kết nối'), {status: 500})];
          await napDsHt(); await p14Them();
          console.log(JSON.stringify({so: P14.so, bao: BAO, dang: P14.dang}));""")
        self.assertEqual((kq["so"], kq["dang"]), (20, False))                            # lỗi → giữ số cũ, lần sau thử lại
        self.assertEqual(kq["bao"], [["Mất kết nối", "loi"]])

    def test_pd48_tin_cu(self):
        kq = chay("""
          D.htId = 'h1'; P14.tinCu = true; veTin(tin(270, 300)); vung.scrollTop = 40;
          TRA = [{tinnhan: tin(240, 270), con_cu: true}, {tinnhan: tin(210, 240), con_cu: false}];
          await p14TinCu();
          const a = {goi: GOI[0], dau: D.tin[0].id, so: D.tin.length, cuon: vung.scrollTop};
          await p14TinCu(); const b = {goi: GOI[1], cuon: vung.scrollTop, con: P14.tinCu};
          await p14TinCu(); const c = GOI.length;
          console.log(JSON.stringify({a, b, c}));""")
        self.assertEqual(kq["a"], {"goi": "/trochuyen/h1?truoc=t270&gioihan=30", "dau": "t240", "so": 60, "cuon": 40 + 3000})
        self.assertEqual(kq["b"], {"goi": "/trochuyen/h1?truoc=t240&gioihan=30", "cuon": 40 + 3000 + 3000, "con": False})
        self.assertEqual(kq["c"], 2)                                                      # hết tin cũ → không gọi nữa

    def test_pd48_doi_cuoc_giua_chung(self):
        kq = chay("""
          D.htId = 'h1'; P14.tinCu = true; veTin(tin(10, 40));
          TRA = [{tinnhan: tin(0, 10), con_cu: false}];
          const p = p14TinCu(); D.htId = 'h2'; await p;
          console.log(JSON.stringify({so: D.tin.length}));""")
        self.assertEqual(kq["so"], 30)                                                    # kết quả của cuộc cũ bị bỏ


GIA_506 = r"""
const CHU_TC = {'3': ["Ghim lên đầu", "Chuyển vào thư mục ▸", "Đổi tên", "Chia sẻ link", "Xuất ra tệp .md", "Đánh dấu chưa đọc", "Lưu trữ", "Xóa"],
  '4': ["Xóa cuộc trò chuyện?", "\"{tên}\" chuyển vào mục Đã xóa, lấy lại được trong 30 ngày. Muốn giữ mà cho gọn thì chọn Lưu trữ."]};
const CHU_P13 = {N07: 'Tự tóm cuộc trò chuyện dài', N08: ['Đang bật: tóm khi cuộc dài', 'Đang tắt: AI đọc toàn bộ']};
['pin', 'pencil', 'file-down', 'archive', 'trash-2', 'arrow-up', 'list-collapse'].forEach(k => ICON[k] = '<svg class="lucide-' + k + '"></svg>');
const boKhoiAn = s => String(s).replace(/<!--IGM360_[A-Z]+[\s\S]*?(?:-->|$)/g, '');
const gio = iso => iso.slice(11, 16), ngay = iso => iso.slice(8, 10) + '/' + iso.slice(5, 7) + '/' + iso.slice(0, 4);
let HEN = [];
const setTimeout = (f, ms) => { HEN.push({f, ms}); return HEN.length; }, clearTimeout = k => { if (HEN[k - 1]) HEN[k - 1].huy = true; };
const chayHen = ms => HEN.filter(h => !h.huy && h.ms <= ms).forEach(h => { h.huy = true; h.f(); });
"""


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT506(unittest.TestCase):
    def test_pd50_muc_menu(self):   # PD50 + QĐ455 / QĐ208; "Chia sẻ link" bỏ ẩn ở P15 T6-03 (sau "Đổi tên" – TC_menu); N07 chỉ khi cờ BẬT
        kq = chay_506("""
          const ten = ds => ds.map(m => m ? m[2] : '|');
          D.nenBat = false; const a = ten(p14Muc({id: 'a', chua_doc: false}));
          const b = ten(p14Muc({id: 'b', ghim_luc: 'x', chua_doc: true}));
          D.nenBat = true; const h = p14HtmlMenu({id: 'c', nen: false});
          console.log(JSON.stringify({a, b, h}));""")
        self.assertEqual(kq["a"], ["Ghim lên đầu", "Chuyển vào thư mục ▸", "Đổi tên", "Chia sẻ link", "Xuất ra tệp .md", "Đánh dấu chưa đọc",
                                   "Lưu trữ", "|", "Xóa"])
        self.assertEqual(kq["b"], ["Bỏ ghim", "Lên trên", "Xuống dưới", "Chuyển vào thư mục ▸", "Đổi tên", "Chia sẻ link", "Xuất ra tệp .md",
                                   "Đánh dấu đã đọc", "Lưu trữ", "|", "Xóa"])
        self.assertIn('data-p14="chiaSe"', kq["h"])
        self.assertIn('role="menu"', kq["h"])
        self.assertIn('role="menuitemcheckbox" aria-checked="false"', kq["h"])         # N07 sau Lưu trữ, trước Xóa (CDO 5.4xx)
        self.assertLess(kq["h"].index("Lưu trữ"), kq["h"].index("Tự tóm cuộc trò chuyện dài"))
        self.assertLess(kq["h"].index("Tự tóm cuộc trò chuyện dài"), kq["h"].index(">Xóa<"))

    def test_pd50_menu_noi_390(self):   # QĐ448 TC_menu_390: 01 hộp nổi role=menu neo theo nút ⋯, trọn trong cửa sổ, 0 tấm trượt
        kq = chay_506("""
          const m = {style: {}, offsetWidth: 220, offsetHeight: 360, hidden: true, innerHTML: '', querySelector: () => null};
          const ra = [];
          for (const [w, h, r] of [[390, 844, {left: 320, right: 364, top: 700, bottom: 744}], [1440, 900, {left: 460, right: 488, top: 280, bottom: 308}]]) {
            const v = p14ViTri(r, w, h, 220, 360); ra.push(v); }
          console.log(JSON.stringify({ra, tam: /tam-truot|sheet/.test(p14HtmlMenu({id: 'a'}))}));""")
        for (w, h), v in zip(((390, 844), (1440, 900)), kq["ra"]):
            self.assertGreaterEqual(v["left"], 8)
            self.assertLessEqual(v["left"] + 220, w - 8)
            self.assertGreaterEqual(v["top"], 8)
            self.assertLessEqual(v["top"] + 360, h - 8)
        self.assertLessEqual(kq["ra"][0]["top"] + 360, 700)                               # 390 dòng gần đáy → mở lên trên nút
        self.assertFalse(kq["tam"])

    def test_pd50_xuat_md(self):   # T10 QA (PD-0110c): # tiêu đề, 01 dòng giờ xuất, ## nhãn vai (QĐ702), 0 khối ẩn IGM360_, 0 tin hệ thống
        kq = chay_506("""
          const ds = [{vai: 'nguoi', noidung: 'Doanh thu tuần 48?'}, {vai: 'ai', noidung: 'Tổng 120 triệu.<!--IGM360_XUNGHO {"goi":"anh"}-->'},
            {vai: 'hethong', noidung: 'Đã tóm', phu: {loai: 'da_tom'}}, {vai: 'ai', noidung: '', phu: {loai: 'de_xuat_kynang'}},
            {vai: 'nguoi', noidung: 'Chi tiết shop A'}, {vai: 'ai', noidung: 'Shop A 70 triệu.'}];
          console.log(JSON.stringify({md: p14Md('Doanh thu tuần 48', ds, '2026-12-01T09:05:00+07:00')}));""")
        self.assertEqual(kq["md"], "# Doanh thu tuần 48\n\n09:05 01/12/2026\n\n## Người dùng\n\nDoanh thu tuần 48?\n\n## Trợ lý\n\nTổng 120 triệu.\n\n"
                                   "## Người dùng\n\nChi tiết shop A\n\n## Trợ lý\n\nShop A 70 triệu.\n")

    def test_pd50_doc_400(self):   # T10 QA: mở cuộc chưa đọc → 399 ms: 0 lần gọi A34; 401 ms: 01 lần {doc: true}; đã đọc → 0 lần
        kq = chay_506("""
          D.ht = [{id: 'h1', chua_doc: true}, {id: 'h2', chua_doc: false}]; D.htId = 'h1'; TRA = [{doc_luc: 'x'}];
          p14HenDoc('h1'); chayHen(399); const a = GOI.length; chayHen(401); await new Promise(r => setImmediate(r));
          const b = [...GOI]; D.htId = 'h2'; p14HenDoc('h2'); chayHen(1000);
          D.htId = 'h1'; D.ht[0].chua_doc = true; p14HenDoc('h1'); D.htId = 'h2'; chayHen(1000);   // rời cuộc trước 400 ms → không gọi
          console.log(JSON.stringify({a, b, c: GOI.length, chua: D.ht[0].chua_doc}));""")
        self.assertEqual(kq["a"], 0)
        self.assertEqual(kq["b"], [["/trochuyen/h1/doc", {"doc": True}]])
        self.assertEqual(kq["c"], 1)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT506ThuMuc(unittest.TestCase):   # QA BDK-C5 (c): lọc thư mục ở MÁY CHỦ; bản vẽ TC_thumuc (QĐ448)
    def test_pd50_thu_muc(self):
        kq = chay_506("""
          CHU_TC['2'] = ["Tất cả", "Tìm cuộc trò chuyện cũ", "Tạo thư mục"]; CHU_TC.chua_xep = "Chưa xếp thư mục";
          D.nhom = [{id: 'n1', ten: 'Đối soát tháng 11', so: 3}, {id: 'n2', ten: 'Thuế, hóa đơn', so: 12}];
          P14.nhom = 'n2'; TRA = [{hoithoai: [], con_nua: false}]; await napDsHt();
          const loc = p14HtmlLoc(), nhom = p14HtmlNhom(), con = p14HtmlCon({id: 'h1', nhom_id: 'n1'});
          P14.nhom = null; const loc0 = p14HtmlLoc();
          console.log(JSON.stringify({goi: GOI, loc, loc0, nhom, con}));""")
        self.assertEqual(kq["goi"], ["/trochuyen?gioihan=21&nhom=n2"])
        self.assertIn(">Thuế, hóa đơn<", kq["loc"])                                    # ô lọc hiện thư mục đang chọn
        self.assertIn(">Tất cả<", kq["loc0"])
        self.assertIn('aria-haspopup="menu"', kq["loc0"])
        self.assertIn('aria-label="Tạo thư mục"', kq["loc0"])
        self.assertIn(">THƯ MỤC<", kq["nhom"])
        self.assertIn(">03<", kq["nhom"])                                                 # số đếm 02 chữ số, canh phải
        self.assertIn(">12<", kq["nhom"])
        self.assertEqual(kq["nhom"].count('data-p14-nhom="'), 2)
        self.assertIn('role="menu"', kq["con"])
        self.assertIn('data-p14="vaoNhom" data-p14-ma="h1" data-p14-nhom-moi="n1" role="menuitemradio" aria-checked="true"', kq["con"])
        self.assertIn('data-p14-nhom-moi="n2" role="menuitemradio" aria-checked="false"', kq["con"])
        self.assertIn(">Chưa xếp thư mục<", kq["con"])                                    # QĐ698: ra khỏi thư mục
        self.assertIn(">Tạo thư mục<", kq["con"])


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT506Xem(unittest.TestCase):   # QA BDK-C5 (d), (e); bản vẽ TC_xoa (hàng chân), TẠM 74.Banve_Luutru_Daxoa (HC-01, HC-02)
    def test_pd50_hang_chan_va_man_xem(self):
        kq = chay_506("""
          CHU_TC['4b'] = ["Đã lưu trữ", "Đã xóa", "30 ngày"]; D.htDem = {luu: 2, xoa: 1};
          const chan = p14HtmlChan();
          const bay = Date.parse('2026-12-01T10:00:00+07:00'), ngay28 = new Date(bay - 2 * 86400e3 - 3600e3).toISOString();
          P14.xem = 'luutru'; P14.dsXem = [{id: 'a', tieude: 'Đối soát tháng 9', luutru_luc: '2026-11-12T09:00:00+07:00', trangthai: 'luutru'}];
          const luu = p14HtmlXem(bay);
          P14.xem = 'daxoa'; P14.dsXem = [{id: 'b', tieude: 'Tỷ giá MYR', xoa_luc: ngay28, trangthai: 'daxoa'}];
          const xoa = p14HtmlXem(bay); P14.dsXem = []; const rong = p14HtmlXem(bay); P14.xem = 'luutru'; const rong2 = p14HtmlXem(bay);
          const khoi = p14HtmlKhoaXoa({id: 'b', xoa_luc: ngay28}, bay);
          console.log(JSON.stringify({chan, luu, xoa, rong, rong2, khoi}));""")
        self.assertIn('data-p14-xem="luutru"', kq["chan"])
        self.assertIn(">Đã lưu trữ<", kq["chan"])
        self.assertIn(">Đã xóa · 30 ngày<", kq["chan"])                                  # bản vẽ TC_xoa: không ngoặc (CDO-C5-DOICHIEU (2))
        self.assertIn(">02<", kq["chan"])
        self.assertIn(">01<", kq["chan"])
        self.assertIn('aria-label="Quay lại danh sách"', kq["luu"])                      # HC01-1
        self.assertIn(">Đã lưu trữ<", kq["luu"])
        self.assertIn(">12/11<", kq["luu"])                                                # HC01-2 {dd/mm}
        self.assertIn('data-ht-ba="a"', kq["luu"])
        self.assertIn(">Đã xóa · 30 ngày<", kq["xoa"])
        self.assertIn("Quá 30 ngày phần mềm tự xóa hẳn", kq["xoa"])                       # QĐ208 #25
        self.assertIn(">Còn 28 ngày<", kq["xoa"])                                         # QĐ208 #24
        self.assertIn("Chưa có cuộc trò chuyện đã xóa", kq["rong"])                             # QĐ208 #28
        self.assertIn("Chưa có cuộc trò chuyện lưu trữ", kq["rong2"])                           # QĐ208 #32
        self.assertIn("<b>Cuộc trò chuyện đã xóa</b> · còn 28 ngày. Lấy lại để hỏi tiếp.", kq["khoi"])   # HC02-1 (TẠM)
        self.assertIn('data-p14="layLai" data-p14-ma="b"', kq["khoi"])
        self.assertIn(">Lấy lại<", kq["khoi"])


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT506Tim(unittest.TestCase):   # PD49 + T10 QA: ô tìm chờ 280 ms, tìm ở máy chủ (A03), "Đang tìm" · "Không tìm thấy" (QĐ208 #06, #07)
    def test_pd49_cho_280(self):
        kq = chay_506("""
          const o = {value: ''}; P14.oTim = () => o; CHU_TC['4b'] = ["Đã lưu trữ", "Đã xóa", "30 ngày"];
          TRA = [{ketqua: [{hoithoai_id: 'h1', tieude: 'Đơn hàng tuần', luutru: false, tin_id: 't1', doan: 'kiem tra don hang'},
                           {hoithoai_id: 'h2', tieude: 'Shop A', luutru: true, tin_id: 't2', doan: 'đơn trả lại'}], con_nua: false},
                 {ketqua: [], con_nua: false}];
          o.value = 'đ'; p14GoTim(); chayHen(100); o.value = 'đơ'; p14GoTim(); chayHen(200); o.value = 'đơn'; p14GoTim();
          HEN.filter(h => !h.huy).forEach(h => { h.ms_con = h.ms; });
          const cho = HEN.filter(h => !h.huy).map(h => h.ms);
          const dang = cot.innerHTML;
          chayHen(279); const a = GOI.length; chayHen(280); await new Promise(r => setImmediate(r));
          const b = [...GOI], h1 = cot.innerHTML;
          o.value = 'không có'; p14GoTim(); chayHen(280); await new Promise(r => setImmediate(r)); const h2 = cot.innerHTML;
          o.value = '  '; p14GoTim(); const h3 = GOI.length;
          console.log(JSON.stringify({cho, dang, a, b, h1, h2, h3}));""")
        self.assertEqual(kq["cho"], [280])                                                 # 03 phím → còn đúng 01 hẹn 280 ms
        self.assertIn("Đang tìm", kq["dang"])                                              # QĐ208 #06
        self.assertEqual(kq["a"], 0)
        self.assertEqual(kq["b"], ["/trochuyen/tim?q=%C4%91%C6%A1n"])
        self.assertEqual(kq["h1"].count('data-ht="'), 2)
        self.assertIn("kiem tra don hang", kq["h1"])
        self.assertIn(">Đã lưu trữ<", kq["h1"])                                             # nhãn cuộc lưu trữ
        self.assertIn("Không tìm thấy", kq["h2"])                                          # QĐ208 #07
        self.assertEqual(kq["h3"], 2)                                                      # ô rỗng → danh sách thường, 0 lần gọi


def chay_506(ma_sau: str) -> dict:
    js = doc("app.js")
    ma = (GIA.replace("const api = async (u) => { GOI.push(u);", "const api = async (u, b) => { GOI.push(b === undefined ? u : [u, b]);")
          + GIA_506 + "const IntersectionObserver = IOGia;\n" + khoi_p14(js) + "\n(async () => {" + ma_sau
          + "})().catch(e => { console.log(JSON.stringify({loi: String(e && e.stack || e)})); });\n")
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "p14b.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0 or not r.stdout.strip():
        raise AssertionError(r.stderr[-2000:])
    kq = json.loads(r.stdout.strip().splitlines()[-1])
    if "loi" in kq:
        raise AssertionError(kq["loi"])
    return kq


class KiemT505Css(unittest.TestCase):
    def test_pd47_css_tai_them(self):   # CDO T505-CHU-KQ, Quychuan 140, 443
        html = doc("index.html")
        self.assertIn(".ht-them{", html)
        luat = html[html.index(".ht-them{"):html.index("}", html.index(".ht-them{"))]
        for m in ("justify-content:center", "font-size:12px", "color:var(--phu)", "min-height:32px"):
            self.assertIn(m, luat)
        self.assertIn(".mb .ht-them{min-height:44px}", html)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemSoatCheoT50506(unittest.TestCase):   # CDO T50506-SOAT-KQ (5.474) + CPO T50506-CHOT; bản vẽ QĐ448 TC_chuadoc / TC_menu / TC_thumuc, TẠM HC-01
    def luat(self, html, dau):
        i = html.index(dau)
        return html[i:html.index("}", i)]

    def test_cham_chua_doc(self):   # PHẢI (2): chấm xanh 08 px cuối hàng, nhãn rê "Trả lời chưa đọc" (QĐ208 #33)
        kq = chay_506("""
          console.log(JSON.stringify({c: p14HtmlDong({id: 'a', tieude: 'Đơn hoàn', chua_doc: true}),
                                      k: p14HtmlDong({id: 'b', tieude: 'Tỷ giá', chua_doc: false})}));""")
        self.assertIn('class="ht-cham"', kq["c"])
        self.assertIn('title="Trả lời chưa đọc"', kq["c"])
        self.assertLess(kq["c"].index("Đơn hoàn"), kq["c"].index("ht-cham"))             # cuối hàng, sau tên
        self.assertNotIn("ht-cham", kq["k"])
        l = self.luat(doc("index.html"), ".ht-cham{")
        for m in ("width:8px", "height:8px", "border-radius:50%", "background:var(--xanh-chu)", "flex:none"):
            self.assertIn(m, l)

    def test_hang_mo_menu(self):   # PHẢI (3): hàng đang mở menu ⋯ nền xám, ⋯ trắng viền (TC_menu_1440)
        html, js = doc("index.html"), doc("app.js")
        self.assertIn(".ht-hang.on,.ht-hang.mo{background:var(--xam)}", html)
        self.assertIn(".ht-hang.on .ht-ba,.ht-hang.mo .ht-ba{border:1px solid var(--ke);background:var(--khoi)}", html)
        dong = js[js.index("function dongTha()"):js.index("\n", js.index("function dongTha()"))]
        self.assertIn(".ht-hang.mo", dong)                                                # đóng menu → bỏ tô
        mo = js[js.index("function p14MoMenu("):js.index("const p14Viec")]
        self.assertIn("classList.add('mo')", mo)

    def test_390_vung_bam_44(self):   # PHẢI (4): Quychuan 443 – nút hàng hội thoại + hàng chân ≥ 44 trên điện thoại
        self.assertIn(".mb #p08 .ht{min-height:44px}", doc("index.html"))
        self.assertIn(".mb #p08 [data-p14-ve]{width:44px;height:44px}", doc("index.html"))   # CDO T50506-SOAT-2-KQ (a): nút ‹ quay lại

    def test_xem_ngay_cho_ba(self):   # NÊN (5): HC-01-DO-2 – ngày đứng chỗ ⋯; ⋯ chỉ hiện khi chọn / mở menu / rê / có tiêu điểm
        kq = chay_506("""
          CHU_TC['4b'] = ["Đã lưu trữ", "Đã xóa", "30 ngày"];
          P14.xem = 'luutru'; P14.dsXem = [{id: 'a', tieude: 'Đối soát', luutru_luc: '2026-11-12T09:00:00+07:00', trangthai: 'luutru'}];
          console.log(JSON.stringify({h: p14HtmlXem(Date.parse('2026-12-01T10:00:00+07:00'))}));""")
        self.assertIn('class="ht-hang xem"', kq["h"])
        html = doc("index.html")
        self.assertIn(".ht-hang.xem .ht-ba{display:none}", html)
        # CDO T50506-SOAT-2-KQ (b): mép phải số đếm đầu mục = ngày = ⋯ (đầu mục lề phải 04 → hàng lề phải 04, nút hàng lề phải 0)
        self.assertIn(".ht-xem-dau{display:flex;align-items:center;gap:6px;padding:8px 4px 6px}", html)
        self.assertIn(".ht-hang.xem{padding-right:4px}", html)
        self.assertIn(".ht-hang.xem .ht{padding-right:0}", html)
        self.assertIn(".ht-hang.xem:hover .ht-ba,.ht-hang.xem.on .ht-ba,.ht-hang.xem.mo .ht-ba,.ht-hang.xem:focus-within .ht-ba{display:flex}", html)
        self.assertIn(".ht-hang.xem:hover .ht .ht-so,.ht-hang.xem.on .ht .ht-so,.ht-hang.xem.mo .ht .ht-so,.ht-hang.xem:focus-within .ht .ht-so{display:none}", html)

    def test_menu_rong_210(self):   # NÊN (6): TC_menu ~210, lùi trong cột (mép phải canh nút ⋯ – p14ViTri)
        self.assertIn(".ht-menu{width:210px;", doc("index.html"))

    def test_nhan_ghim_cach_6(self):   # NÊN (7): icon ghim cách chữ "ĐÃ GHIM" 06 px
        self.assertIn("'<div class=\"nhom-ht' + (x.ghim_luc ? ' nhom-ghim' : '') + '\">'", doc("app.js"))
        self.assertIn(".nhom-ghim{display:flex;align-items:center;gap:6px}", doc("index.html"))


class KiemBoDoM03CoCuoc(unittest.TestCase):   # GitHub run 46497845070 (f1f30f1): M03_p08 390 đỏ khi đã có cuộc (gieo M25 trước mọi lượt) – CPO C5B-GITHUB-DO-TL
    def test_m03_vao_man_cuoc_khi_co_cuoc(self):
        goc = Path(__file__).resolve().parents[1] / "giaodien"
        ca, may = (goc / "ca_giaodien.mjs").read_text(encoding="utf-8"), (goc / "maythu_ci.py").read_text(encoding="utf-8")
        i = ca.index("const VAO_CUOC_08 = ")
        dinh = ca[i:ca.index("})()`;", i)]
        for m in ("classList.contains('ds-mb')", "[data-tc-moi]", ".click()"):   # QĐ448 TC_menu_390: điện thoại có cuộc → màn danh sách; bấm "Trò chuyện mới" như người dùng
            self.assertIn(m, dinh)
        self.assertIn("ten: 'M03_p08', kho, chedo: CHEDO, cho: 2200, truoc: NOI(MO('08'), VAO_CUOC_08, CHEN('08'))", ca)
        # điều kiện tái hiện có sẵn trên máy GitHub: dữ liệu M25 (có cuộc) gieo TRƯỚC vòng lượt, lượt M03 nằm trong cùng vòng
        self.assertLess(may.index("gieo_m25(dl, phien"), may.index("for bai, bien in LUOT:"))
        self.assertLess(may.index('("M03", {"BAI": "M03", "KHO": "1440,1024,390"})'), may.index('("M25", {"BAI": "M25"'))


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemLuotAC5b(unittest.TestCase):   # QA LUOTA-C5B (ee4ab60) KT-0110-C5B-01…05; CDA phiếu 23 mục 20; CPO LUOTA-C5B-SUA, KT-C5B-01-TL
    def test_kt01_may_tra_it_thi_thoi(self):   # K2: máy chủ trả ít hơn số xin → thôi gọi (không vòng gọi không dừng)
        kq = chay("""
          TRA = [{hoithoai: trang(20), con_nua: true, so_luutru: 0, so_daxoa: 0}, {hoithoai: trang(30), con_nua: true, so_luutru: 0, so_daxoa: 0}];
          await napDsHt(); IO_DS.at(-1).f([{isIntersecting: true}]); await new Promise(r => setTimeout(r, 0));
          const n = GOI.length; await p14Them();
          console.log(JSON.stringify({con: P14.con, canh: cot.innerHTML.includes('data-ht-them'), goi: GOI, n}));""")
        self.assertEqual(kq["goi"], ["/trochuyen?gioihan=21", "/trochuyen?gioihan=41"])
        self.assertFalse(kq["con"])
        self.assertFalse(kq["canh"])
        self.assertEqual(kq["n"], len(kq["goi"]))

    def test_k3_xem_tai_theo_trang(self):   # K3: Lưu trữ / Đã xóa tải "số đang hiện + 1" + dòng canh, số đầu mục = tổng máy chủ
        kq = chay_506("""
          CHU_TC['4b'] = ["Đã lưu trữ", "Đã xóa", "30 ngày"];
          const t = n => Array.from({length: n}, (_, i) => ({id: 'l' + i, tieude: 'L' + i, luutru_luc: '2026-11-12T09:00:00+07:00', trangthai: 'luutru'}));
          TRA = [{hoithoai: t(20), con_nua: true, so_luutru: 45, so_daxoa: 0}, {hoithoai: t(40), con_nua: true, so_luutru: 45, so_daxoa: 0},
                 {hoithoai: t(45), con_nua: false, so_luutru: 45, so_daxoa: 0}];
          P14.xem = 'luutru'; P14.soXem = P14_TRANG; await p14NapXem();
          const h1 = p14HtmlXem(Date.parse('2026-12-01T10:00:00+07:00'));
          await p14Them(); await p14Them();
          const h3 = p14HtmlXem(Date.parse('2026-12-01T10:00:00+07:00')); await p14Them();
          console.log(JSON.stringify({goi: GOI, h1, h3, so: P14.dsXem.length}));""")
        self.assertEqual(kq["goi"], ["/trochuyen?gioihan=21&trangthai=luutru", "/trochuyen?gioihan=41&trangthai=luutru",
                                     "/trochuyen?gioihan=61&trangthai=luutru"])
        self.assertIn("data-ht-them", kq["h1"])
        self.assertIn('<span class="ht-so">45</span>', kq["h1"])
        self.assertNotIn("data-ht-them", kq["h3"])
        self.assertEqual(kq["so"], 45)
        self.assertNotIn("gioihan=501", doc("app.js"))

    def test_kt03_nut_ve_lai_sau_ve_danh_sach(self):   # KT-03: vẽ lại danh sách khi menu mở → tìm lại nút ⋯ theo mã
        kq = chay_506("""
          globalThis.CSS = {escape: s => String(s)}; const moi = {id: 'nut-moi', isConnected: true}; let hoi = '';
          document.querySelector = q => { hoi = q; return moi; };
          P14.menu = 'c1'; P14.nut = {id: 'nut-cu', isConnected: false}; const a = p14Nut();
          P14.nut = {id: 'nut-con', isConnected: true}; const b = p14Nut();
          console.log(JSON.stringify({a: a.id, b: b.id, hoi}));""")
        self.assertEqual((kq["a"], kq["b"]), ("nut-moi", "nut-con"))
        self.assertIn('[data-ht-ba="', kq["hoi"])
        js = khoi_p14(doc("app.js"))
        con = js[js.index("function p14MenuCon("):js.index("function p14MoLoc(")]
        self.assertIn("p14Nut()", con)
        self.assertNotIn("P14.nut ?", con)
        self.assertIn("const n = p14Nut(); if (n && n.focus) n.focus();", js)                    # Esc trả con trỏ về nút ⋯ (không về BODY)

    def test_kt04_ve_menu_chinh(self):   # KT-04 (PD50): ← / "‹ Chuyển vào thư mục" quay lại menu chính, không đóng hẳn
        js = khoi_p14(doc("app.js"))
        self.assertIn("function p14MoMenu(nut, ma, diem, ve) {", js)
        self.assertIn("if (dang && !diem && !ve) return;", js)
        self.assertIn("ev.key === 'ArrowLeft' && m.dataset.con) { ev.preventDefault(); p14MoMenu(p14Nut(), P14.menu, null, true); }", js)
        self.assertIn("k === 'veMenu') p14MoMenu(p14Nut(), ma, null, true);", js)

    def test_kt05_giu_mo_menu_khong_mo_cuoc(self):   # KT-05 (PD50): giữ 550 ms mở menu → cú bấm khi thả bị bỏ (không mở cuộc)
        js = khoi_p14(doc("app.js"))
        i = js.index("document.addEventListener('click', ev => {   // KT-05")
        doan = js[i:js.index("\n", js.index("}, true);", i))]
        for m in ("P14.giuXong", "ev.preventDefault()", "ev.stopImmediatePropagation()", "P14.giuXong = false", "}, true);"):
            self.assertIn(m, doan)
        self.assertIn("P14.giuXong = false; const h = ev.target.closest", js)                     # nhấn mới → xóa dấu cũ

    def test_kt02_dau_cuoc_dinh_tren(self):   # KT-02: 390 đầu màn cuộc (nút về danh sách) dính dưới thanh trên 56 px
        self.assertIn(".mb #p08 .tc-dau{position:sticky;top:56px;z-index:39;background:var(--khoi)}", doc("index.html"))

    def test_kt_c5b2_chan_ghim_day(self):   # QA lượt lại ⑤b KT-C5B2-01 (CPO): 390 hàng chân Lưu trữ / Đã xóa ghim đáy vùng danh sách, trên thanh dưới 60
        self.assertIn(".mb #p08.ds-mb .tc-chan{position:sticky;bottom:60px;z-index:39;background:var(--khoi)}", doc("index.html"))
        may = (Path(__file__).resolve().parents[1] / "giaodien" / "maythu_ci.py").read_text(encoding="utf-8")
        self.assertIn('("M16", {"BAI": "M16", "KHO": "1440,1024,390"})', may)                       # M16 đo cả 390 (528 cuộc)
        self.assertIn("hàng chân Lưu trữ / Đã xóa ngoài màn", may)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT507Gd(unittest.TestCase):   # QĐ727 T5-07 giao diện – chữ / bản vẽ TẠM CDO T507-CHU-TL (Danhsach mục 1k T507-1…6, 74.Banve_Luutru_Daxoa/2.Anh_T507)
    T507 = {"T507-1": "Xóa vĩnh viễn", "T507-2": "Xóa vĩnh viễn?",
            "T507-3": "\\\"{tên}\\\" và tệp trong cuộc bị xóa hẳn khỏi máy chủ ngay, không chờ đủ 30 ngày. Không lấy lại được.",
            "T507-5": "Đã xóa vĩnh viễn cuộc trò chuyện."}

    def test_t507_menu_va_khoi_chi_doc(self):
        kq = chay_506("""
          CHU_TC['4b'] = ["Đã lưu trữ", "Đã xóa", "30 ngày"]; P14.xem = 'daxoa';
          const ten = p14Muc({id: 'a'}).map(m => m ? m[2] : '|'), h = p14HtmlMenu({id: 'a'});
          const bay = Date.parse('2026-12-01T10:00:00+07:00'), k = p14HtmlKhoaXoa({id: 'b', xoa_luc: '2026-11-29T10:00:00+07:00'}, bay);
          console.log(JSON.stringify({ten, h, k}));""")
        self.assertEqual(kq["ten"], ["Lấy lại", "|", "Xóa vĩnh viễn"])
        self.assertIn('class="tha-muc ht-xoa" role="menuitem" tabindex="-1" data-p14="xoaVinhVien"', kq["h"])   # chữ + icon --canh như "Xóa"
        self.assertLess(kq["k"].index('data-p14="xoaVinhVien"'), kq["k"].index('data-p14="layLai"'))        # nút phụ TRƯỚC "Lấy lại"
        self.assertIn('class="btn btn-phu p14-xvv"', kq["k"])

    def test_t507_chu_va_hop(self):
        js, html = doc("app.js"), doc("index.html")
        p14 = khoi_p14(js)
        for k, v in self.T507.items():
            self.assertIn(v, p14, k)                                                                 # T507-3 có \" trong chuỗi JS
            self.assertIn({"T507-3": "T507-3 – QĐ1112"}.get(k, "TAM " + k), p14, k)
        self.assertIn("function p14HopXvv(", p14)
        self.assertIn("{viec: 'xoa_vinh_vien'}", p14)
        self.assertNotIn("confirm(", re.sub(r"(?m)(^|\s)//.*$", "", p14))   # bỏ chú thích "0 confirm()" có sẵn (p14HopXoa) – chỉ bắt lời gọi thật
        self.assertIn('CHU_XVV_DANG_CHAY = "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi xóa vĩnh viễn."   # TAM T507-6',
                      (Path(__file__).resolve().parents[2] / "maychu" / "web" / "api.py").read_text(encoding="utf-8"))
        self.assertIn(".p14-xvv{color:var(--canh);border-color:var(--canh)}", html)
        self.assertIn(".mb .tc-daxoa>span{flex:1 0 calc(100% - 26px)}", html)                                       # 390: 02 nút chia đôi hàng, cao 44
        self.assertIn(".mb .tc-daxoa .btn{height:44px;flex:1 1 0}", html)


class KiemT507Sua(unittest.TestCase):
    """CDO T507-SOAT-KQ (80.Soatcheo_T507) + CPO SUA-T507: (1) ✕ ở mép phải đầu hộp (tiêu đề flex:1, như TC_xoa_1440); (2) 390 thẻ
    giữa màn, không tấm trượt đáy (TC_xoa_390, như .mb #h-p15); (3) số "Đã xóa · 30 ngày" giảm ngay sau xóa vĩnh viễn; (4) mở hộp
    tiêu điểm vào "Hủy"; (5) Esc đóng hộp → tiêu điểm về nút đã mở hộp (WCAG 2.4.3)."""

    def setUp(self):
        goc = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
        self.js = (goc / "app.js").read_text(encoding="utf-8")
        self.p14 = khoi_p14(self.js)
        self.html = (goc / "index.html").read_text(encoding="utf-8")

    def test_t507_1_x_mep_phai(self):
        self.assertIn("'<b id=\"p14x-t\" class=\"f1\">'", self.p14)
        self.assertIn("'<b id=\"p14v-t\" class=\"f1\">'", self.js)

    def test_t507_2_the_giua_390(self):
        self.assertIn(".mb #h-p14xoa{align-items:center;padding:16px}", self.html)
        self.assertIn(".mb #h-p14xoa .hop{height:auto;max-height:90%;border-radius:14px}", self.html)

    def test_t507_3_so_dem_giam(self):   # gốc (CTO tái hiện 08:43): màn Đã xóa vẽ lại danh sách nhưng không vẽ lại hàng chân (ẩn) → còn số cũ
        i = self.p14.index("function p14VeDs(")
        self.assertIn("$('#ds-ht').innerHTML = p14HtmlXem(); p14Canh(); p14VeChan(); return true; }", self.p14[i:i + 500])

    def test_t507_4_tieu_diem_huy(self):
        for ham in ("function p14HopXoa(", "function p14HopXvv("):
            j = self.js.index(ham)
            k = self.js.index("mo('h-p14xoa')", j)
            self.assertIn("$('#h-p14xoa .hop-chan [data-dong]')", self.js[k:k + 160], ham)

    def test_t507_5_esc_tra_tieu_diem(self):
        self.assertIn("P14.veNut", self.p14)
        i = self.p14.index("const h = $('#h-p14xoa'); if (ev.key !== 'Escape' || !h || h.hidden) return;")
        self.assertIn("p14VeNutHop()", self.p14[i:i + 300])
        self.assertLess(self.js.index("const h = $('#h-p14xoa'); if (ev.key !== 'Escape'"), self.js.index("if (ev.key === 'Escape') { dongHop(); dongTha(); ve(); }"))   # chạy trước bộ Esc chung


class KiemEscXem(unittest.TestCase):
    def test_cdo_40a70ef_5_esc_muc_da_xoa(self):   # ⋯ ở mục Đã xóa ẩn tới khi dòng :focus-within → tiêu điểm nút dòng trước rồi ⋯
        p14 = khoi_p14((Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8"))
        i = p14.index("function p14VeNutHop()")
        than = p14[i:p14.index("document.addEventListener('keydown'", i)]
        self.assertIn("if (n.offsetParent === null) { const d = n.closest('[data-ht-hang]'), b = d && d.querySelector('.ht'); if (b) b.focus(); }", than)
        self.assertLess(than.index("b.focus()"), than.rindex("n.focus()"))
        css = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertIn(".ht-hang.xem:focus-within .ht-ba{display:flex}", css)


class KiemC56Huy(unittest.TestCase):
    def test_kt_c56_huy_tra_tieu_diem(self):   # CPO SUA-C56 (3): bấm "Hủy" / ✕ hộp xóa → tiêu điểm về nút đã mở hộp như Esc
        p14 = khoi_p14((Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8"))
        i = p14.index("ev.target.closest('#h-p14xoa [data-dong]')")
        self.assertIn("p14VeNutHop", p14[i:i + 200])
