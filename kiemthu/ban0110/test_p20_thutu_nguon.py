"""Bài kiểm 0.11.0 P20 – Thứ tự dùng nguồn AI, PHẦN GIAO DIỆN (phiếu PD90, PD94, PD95; QĐ705, QĐ706 hướng A, QĐ160; S4, S5, S7).

PD90: ô chọn mô hình ở khung chat chỉ ghim cuộc đang mở – 0 lời gọi `/mohinh/macdinh` với `trochuyen` (QĐ705 (2)).
PD94: màn 13 vẽ thẻ theo thứ tự máy chủ đã xếp (`d.nguon` – thu_tu), tài khoản trong thẻ theo `uutien`, thẻ Khóa API luôn sau
gói, có ổ khóa, không tay nắm, không ⇅ (QĐ160); dòng Trò chuyện AI ở bảng mặc định theo Thứ tự dùng (M01–M04); lớp mới `ttd-`.
PD95: kéo bằng pointer chỉ với chuột; cảm ứng (pointerType 'touch' hoặc `(pointer: coarse)`) chỉ có nút (S5 – KHÔNG theo bề rộng);
thả → 01 lần A38; không kéo tài khoản sang thẻ khác (S4); A38 lỗi → vẽ lại thứ tự cũ + hộp báo (R17 409, R18 400).
Chữ CHU_TTD chép bằng công cụ từ Danhsach_Chu_Tam_0110 (mục 1e T01–T05, M01, M02, M04; mục 1f R14–R18) – TAM P20-CHU.
Hàm chạy bằng node với dữ liệu giả (SỐ MẪU), không cần máy chủ.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"
NODE = shutil.which("node") or (r"C:\Program Files\nodejs\node.exe" if os.name == "nt" else None)
CO_NODE = bool(NODE and Path(NODE).exists())

MONG_TTD = {
    "T01": "Thứ tự dùng: kéo thẻ hoặc bấm ⇅ để đổi; ưu tiên 1 hết hạn mức thì sang ưu tiên 2, rồi khóa API.",
    "T02": "Ưu tiên {n}",
    "T03": "Luôn dùng sau gói",
    "T04": ["Kéo đổi chỗ", "Lên", "Xuống", "Đổi chỗ"],
    "T05": "Đã đổi thứ tự dùng. Áp dụng từ lượt AI sau.",
    "M01": "Theo Thứ tự dùng ở trên",
    "M02": "Ưu tiên 1: {nguồn thẻ đầu}",
    "M04": "Trò chuyện AI chạy theo Thứ tự dùng ở trên; chọn mô hình ở khung chat chỉ áp cho cuộc đang mở. Việc nền chưa đặt riêng theo dòng \"{viecnen_chung}\"",
    "R14": "Đã chọn {mô hình} ({nguồn}) cho cuộc này.",
    "R15": "Đã bỏ ghim: cuộc này chạy theo Thứ tự dùng.",
    "R16": "Chỉ áp cho cuộc này",
    "R16_re": "Bỏ ghim · cuộc này chạy theo Thứ tự dùng",
    "R17": "Thứ tự vừa đổi ở nơi khác. Đã tải lại thứ tự mới, {gọi} đổi lại nếu cần.",
    "R18": "Chưa lưu được: gói luôn dùng trước khóa API.",
    "R22": "Chưa lưu được: danh sách gửi lên không khớp các nguồn đang dùng. Đã tải lại thứ tự hiện có.",
    "R23": "Chưa lưu được: các tài khoản cùng loại phải đứng liền nhau (vd Tài khoản 1, Tài khoản 2 của Claude).",
    "R24": ["Hết hạn mức đến {giờ}", "Tạm nghỉ đến {giờ}"],
}


def doc(ten):
    return (GD / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


def doan_ham(a, dau):
    i = a.index(dau)
    return a[i:a.index("\n}\n", i) + 3]


def khoi_m13(js):   # SUA-M13-UT: khung tài khoản thẻ gói (QĐ770 C3, QĐ771, QĐ773) – theGoi gọi vcMaDung / vcTk
    i = js.index("// <M13_TK> ")
    return js[i:js.index("// </M13_TK>", i) + len("// </M13_TK>")]


def khoi_ttd(js):
    i = js.index("// <THUTU> ")
    return js[i:js.index("// </THUTU>", i) + len("// </THUTU>")]


# SỐ MẪU: ChatGPT đã kéo lên trước Claude; Claude tài khoản 02 trước tài khoản 01; 01 khóa API Anthropic
NGUON = [
    {"id": "n3", "ma": "goi_chatgpt_01", "loai": "goi", "goi": "chatgpt", "taikhoan": 1, "trangthai": "dung", "uutien": 1},
    {"id": "n2", "ma": "goi_claude_02", "loai": "goi", "goi": "claude", "taikhoan": 2, "trangthai": "dung", "uutien": 2},
    {"id": "n1", "ma": "goi_claude_01", "loai": "goi", "goi": "claude", "taikhoan": 1, "trangthai": "dung", "uutien": 3},
    {"id": "k1", "ma": "khoa_anthropic_01", "loai": "khoa_api", "hang": "anthropic", "ten": "Anthropic", "trangthai": "dung", "uutien": 4},
]
MD = {"nguon": NGUON, "so_viec_ai_songsong": 3, "ty_gia_usd": None, "thang": {"thang": 11, "tien_that_usd": 2.28},
      "goi": {"claude": [{"taikhoan": 1, "ma": "goi_claude_01", "da_noi": True}, {"taikhoan": 2, "ma": "goi_claude_02", "da_noi": True}],
              "chatgpt": [{"taikhoan": 1, "ma": "goi_chatgpt_01", "da_noi": True}]}}

DUNG_SAN = ("const GOI_NGAN = {claude: 'Gói Claude', chatgpt: 'Gói ChatGPT'}; const GOI_TEN = {claude: 'Claude · Code', chatgpt: 'ChatGPT · Codex'};"
            "const CHU_MDH = 'Mã dài hạn'; const ICON = new Proxy({}, {get: (o, k) => typeof k === 'string' ? '<svg class=\"lucide lucide-' + k + '\"></svg>' : undefined});"
            "const icoMau = s => s; const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\"/g, '&quot;');"
            "const cum = s => esc(s); const cau = s => s; const xh = s => String(s).replace('{gọi}', 'bạn'); const hai = n => (n < 10 ? '0' : '') + n;"
            "const nbsp = s => String(s); const usd = v => v + ' USD'; const vnd = () => 'chưa có tỷ giá'; const CHU_VN = 'i';"
            "const logoGoi = g => '<i></i>'; const oTrong = ds => 1; const denLuc = s => String(s).slice(11, 16);"
            "const tieuHetMh = (n, tk) => n.tk_nghi_den ? ' title=\"Tài khoản ' + tk + ' đang tạm nghỉ đến ' + denLuc(n.tk_nghi_den) + '\"' : (n.het_mh || []).length ? ' title=\"het ' + tk + '\"' : '';"
            "const tenTk = x => 'Tài khoản ' + x.taikhoan;"
            "const dnLuc = () => 'lúc 1'; const gio = s => s; const luc = s => s; const theMd = () => ''; const coBaoLayLai = () => false;"
            "const baoLayLai = () => ''; const thanhHm = () => ''; const theMdHet = () => ''; const theMdKetNoi = () => ''; const giuTienTo = s => s;"
            "const canhTk = () => ''; const mdLoai = () => null; const tenMh = m => m;"
            "const pct = v => v ?? null; const CHU_P14B = {them: 'Thêm thao tác'}; const nutMdGt = () => ''; const CHU_Z15 = {}; const gioKiem = s => s;"
            "const ngay = s => s; const dongTha = () => {}; const P14 = {}; const p14ViTri = () => ({left: 0, top: 0});"
            "const TEN_NGUON_GOI = {claude: 'Claude · Code', chatgpt: 'ChatGPT · Codex'};"
            "const tenNguon = n => !n ? '' : n.goi ? TEN_NGUON_GOI[n.goi] + (n.taikhoan > 1 ? ' · Tài khoản ' + n.taikhoan : '') : 'Khóa ' + (n.ten || '');"
            "const EL = {}; const $ = q => (EL[q] = EL[q] || {innerHTML: '', textContent: '', querySelectorAll: () => []}); const $$ = () => [];"
            "const requestAnimationFrame = () => 0; let CAM = false; const window = {matchMedia: q => ({matches: q === '(pointer: coarse)' && CAM}), addEventListener() {}};"
            "const matchMedia = window.matchMedia; const NGHE = {}; const document = {addEventListener: (t, f) => { (NGHE[t] = NGHE[t] || []).push(f); }, querySelectorAll: () => []};"
            "const S = {trang: '13', xem: 'dt'}; const GOI_API = [], BAO = []; let API_LOI = null, NAP = 0;"
            "const api = async (d, t) => { GOI_API.push([d, t]); if (API_LOI) { const e = new Error('lỗi'); e.status = API_LOI.status || API_LOI; e.ct = API_LOI.ct; throw e; } return {nguon: t ? t.thutu.map(m => ({...NGUON_GOC.find(n => n.id === m)})) : []}; };"
            "const bao = (t, l) => BAO.push([t, l]); const napMoHinh = async () => { NAP++; };\n")


def chay(sau, js=None):
    js = js if js is not None else doc("app.js")
    ma = (DUNG_SAN + "const NGUON_GOC = " + json.dumps(NGUON, ensure_ascii=False) + ";\n"
          + "const D = {md: " + json.dumps(MD, ensure_ascii=False) + ", dn: {}, mdh: {}, trung: {}, trungTk: {}, trungChu: {},"
          + " hmCu: {}, dsmh: {loai_viec: {trochuyen: 'Trò chuyện AI', dexuat: 'Đề xuất ở mục Chờ duyệt', viecnen_chung: 'Việc nền chung'}}};\n"
          + khoi_ttd(js) + "\n" + khoi_m13(js) + "\n" + doan_ham(js, "function theGoi(g, ds, nguon, uu) {") + doan_ham(js, "function veMoHinh() {") + "\n" + sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


def chay_tho(ma):
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


def the_html(h):
    """Các thẻ con trực tiếp của #ds-nguonai (theo thẻ <div class="the o-goi">)."""
    h = h.split('<button type="button" class="ttd-doi"')[0]   # ⇅ đứng sau 03 thẻ (con định vị tuyệt đối của #ds-nguonai)
    vt = [m.start() for m in re.finditer(r'<div class="the o-goi">', h)]
    return [h[a:b] for a, b in zip(vt, vt[1:] + [len(h)])]


class KiemPD90(unittest.TestCase):
    def test_pd90_chat_chi_ghim(self):   # QĐ705 (2): chọn ở khung chat chỉ ghim cuộc đang mở
        js = doc("app.js")
        k1 = js[js.index("  if (d.mhchon) {"):js.index("  if (d.mhmd) {")]
        k2 = js[js.index("  if (d.mhmd) {"):js.index("  if (d.doimd) {")]
        for k in (k1, k2):
            self.assertNotIn("loai_viec: 'trochuyen'", k)
        # nhánh khung chat: chỉ datGhim; nhánh hộp "Đổi" ở màn 13 (MH.noi === 'md') vẫn gọi /mohinh/macdinh
        self.assertIn("datGhim(x.m.khoa);", k1)
        self.assertIn("datGhim(null);", k2)
        self.assertIn("try { await api('/mohinh/macdinh', {loai_viec: lv, khoa: x.m.khoa}); }", k1)
        self.assertIn("try { await api('/mohinh/macdinh', {loai_viec: lv, khoa: g.khoa_md}); }", k2)
        self.assertEqual(k1.count("'/mohinh/macdinh'"), 1)
        self.assertEqual(k2.count("'/mohinh/macdinh'"), 1)
        # chữ mới (TAM P20-CHU R14–R16) thay câu "… và các cuộc mới" trái QĐ705
        self.assertNotIn("các cuộc mới", js)
        self.assertIn("bao(CHU_TTD.R14.replace('{mô hình}', ten).replace('{nguồn}', tn), 'xong');", k1)
        self.assertIn("bao(CHU_TTD.R15, 'xong');", k2)
        self.assertIn("(noi === 'chat' ? CHU_TTD.R16 :", js)
        self.assertIn("(noi === 'chat' ? ' title=\"' + esc(CHU_TTD.R16_re) + '\"' : '')", js)


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemPD94(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = doc("app.js")
        cls.kq = chay("veMoHinh(); console.log(JSON.stringify({the: $('#ds-nguonai').innerHTML, bang: $('#ds-mohinh').innerHTML,"
                      " ghichu: $('#md-ghichu').textContent, dong1: $('#ttd-dong1').innerHTML, CHU_TTD}));", cls.js)

    def test_pd94_chu_ttd(self):
        self.assertIn("SINH BẰNG CÔNG CỤ CHÉP CHỮ", khoi_ttd(self.js))
        self.assertEqual(self.kq["CHU_TTD"], {**MONG_TTD, "R17": MONG_TTD["R17"].replace("{gọi}", "bạn")})   # ghim từng ký tự (TAM P20-CHU); R17 getter xh
        self.assertIn("  get R17() { return (typeof xh === 'function' ? xh : String)(" + json.dumps(MONG_TTD["R17"], ensure_ascii=False) + "); },", self.js)
        self.assertEqual(self.js.count("TAM P20-CHU"), 2)
        self.assertEqual(self.kq["dong1"], MONG_TTD["T01"] + " ")
        # chữ có sẵn trong trang = cum(T01) thật của app.js (01 nguồn chữ: CHU_TTD; index.html là bản vẽ sẵn của đúng câu đó)
        js = self.js
        dau = js[js.index("// ---- Định dạng"):js.index("// ---- Gọi máy chủ")]
        that = chay_tho(dau + "console.log(JSON.stringify(cum(" + json.dumps(MONG_TTD["T01"], ensure_ascii=False) + ") + ' '));")
        self.assertIn('<span id="ttd-dong1">' + that + '</span>Số việc AI chạy cùng lúc:', doc("index.html"))

    def test_pd94_ve_theo_thutu(self):
        the = the_html(self.kq["the"])
        self.assertEqual(len(the), 3)
        self.assertIn('data-ttd-the="chatgpt"', the[0])                # ChatGPT kéo lên 1 → vẽ trước
        self.assertIn('data-ttd-the="claude"', the[1])
        self.assertIn("Khóa API", the[2])                               # QĐ160: khóa API luôn sau gói
        self.assertIn('<span class="ttd-uu">Ưu tiên 1</span>', the[0])
        self.assertIn('<span class="ttd-uu">Ưu tiên 2</span>', the[1])
        self.assertNotIn("ưu&nbsp;tiên&nbsp;", the[0])                  # nhãn "· ưu tiên n" cũ thay bằng nhãn thẻ (T02)
        self.assertIn('class="ttd-doi" data-ttd-doi aria-label="Đổi chỗ" title="Đổi chỗ"', self.kq["the"])   # ⇅ giữa 02 thẻ gói
        self.assertEqual(self.kq["the"].count("data-ttd-doi"), 1)

    def test_pd94_tk_theo_uutien(self):
        claude = the_html(self.kq["the"])[1]
        self.assertLess(claude.index('data-ttd-tk="goi_claude_02"'), claude.index('data-ttd-tk="goi_claude_01"'))
        self.assertLess(claude.index("Tài khoản 2"), claude.index("Tài khoản 1"))
        # lên / xuống chỉ trong cùng loại: 02 đầu không lên, 01 cuối không xuống
        self.assertIn('data-ttd-len="goi_claude_02" aria-label="Lên" disabled', claude)
        self.assertIn('data-ttd-xuong="goi_claude_02" aria-label="Xuống">', claude)
        self.assertIn('data-ttd-len="goi_claude_01" aria-label="Lên">', claude)
        self.assertIn('data-ttd-xuong="goi_claude_01" aria-label="Xuống" disabled', claude)
        chatgpt = the_html(self.kq["the"])[0]
        self.assertIn('data-ttd-len="goi_chatgpt_01" aria-label="Lên" disabled', chatgpt)   # 01 tài khoản: không sang thẻ Claude
        self.assertIn('data-ttd-xuong="goi_chatgpt_01" aria-label="Xuống" disabled', chatgpt)

    def test_pd94_khoa_api_sau(self):
        k = the_html(self.kq["the"])[2]
        self.assertNotIn("data-ttd-the", k)                              # thẻ khóa API không kéo
        self.assertNotIn("data-ttd-doi", k)
        self.assertIn("lucide-lock", k)
        self.assertIn('</div><span class="ttd-khoa">', k)
        self.assertIn('<div class="t16 b7">Khóa API</div>', k)   # khuôn tên thẻ giữ (ban074 test_y29)
        self.assertIn("Luôn dùng sau gói", k)
        self.assertIn("Phí theo lượt</div></div></div><div class=\"than-goi\">", k)   # khuôn thẻ giữ (test_p5_the_nguonai)

    def test_pd94_dong_trochuyen_md(self):   # M01–M04; dòng Trò chuyện AI không mở hộp chọn mô hình
        hang = re.findall(r'<div class="hang" style="[^"]*">(.*?)</button></div>', self.kq["bang"])
        tc = [h for h in hang if "Trò chuyện AI" in h]
        self.assertEqual(len(tc), 1)
        self.assertIn("lucide-arrow-down-wide-narrow", tc[0])
        self.assertIn("Theo Thứ tự dùng ở trên", tc[0])
        self.assertIn("Ưu tiên 1: ChatGPT · Codex", tc[0])
        self.assertIn("data-ttd-cuon", tc[0])
        self.assertNotIn("data-doimd", tc[0])
        self.assertEqual(sum("data-doimd" in h for h in hang), 2)          # 02 dòng còn lại vẫn có nút Đổi
        self.assertEqual(self.kq["ghichu"], MONG_TTD["M04"].replace("{viecnen_chung}", "Việc nền chung"))

    def test_pd94_nhan_khong_chay(self):   # R24: nhãn vàng thay "Đã kết nối"; rê chuột = câu đầy đủ (tieuHetMh); nguồn chạy được giữ nhãn cũ
        r = chay("D.md.nguon = D.md.nguon.map(n => n.ma === 'goi_claude_01' ? {...n, tk_nghi_den: '2026-11-29T20:45:00+07:00'}"
                 " : n.ma === 'goi_claude_02' ? {...n, het_mh: [{ma: 'opus', den: '2026-11-29T22:00:00+07:00'}, {ma: 'sonnet', den: '2026-11-29T21:00:00+07:00'}]} : n);"
                 " veMoHinh(); console.log(JSON.stringify($('#ds-nguonai').innerHTML));")
        self.assertIn('<span class="nhan n-xem" title="Tài khoản 1 đang tạm nghỉ đến 20:45"><i></i>Tạm nghỉ đến 20:45</span>', r)
        self.assertIn('<span class="nhan n-xem" title="het 2"><i></i>Hết hạn mức đến 21:00</span>', r)   # giờ sớm nhất
        # SUA-M13-UT (QĐ771 C-a, như JAVIS console.js 3839): ChatGPT tài khoản 1 = tài khoản đầu còn chạy được → "Đang dùng" thay "Đã kết nối"
        self.assertEqual((r.count("Đã kết nối"), r.count("Đang dùng")), (0, 1))
        b = chay("console.log(JSON.stringify([ttdNhan({het_mh: [{ma: 'opus'}]}, 1), ttdNhan({}, 1), ttdNhan(null, 1)]));")
        self.assertEqual(b, ['<span class="nhan n-xem" title="het 1"><i></i>Hết hạn mức</span>', "", ""])

    def test_pd94_tien_to_ttd(self):
        k = khoi_ttd(self.js)
        lop = {x for c in re.findall(r'class="([^"]*)"', k + self.kq["the"]) for x in c.split() if re.fullmatch(r"[a-z][\w-]*", x)}
        moi = {x for x in re.findall(r'class="([^"]*)"', k) for x in x.split() if re.fullmatch(r"[a-z][\w-]*", x)}
        self.assertTrue(moi)
        self.assertEqual(sorted(x for x in moi if not x.startswith("ttd-") and not x.startswith("lucide") and x not in ("nhan", "n-xem")), [])   # nhan n-xem: nhãn trạng thái dùng chung của thẻ (R24 chấm vàng như "Chưa kết nối")
        self.assertTrue({"ttd-nam", "ttd-ln", "ttd-nut", "ttd-uu", "ttd-doi", "ttd-khoa"} <= lop)
        html = doc("index.html")
        i = html.index("/* 0.11.0 P20 – Thứ tự dùng")
        css = re.sub(r"/\*.*?\*/", "", html[i:html.index("</style>", i)], flags=re.S)
        for bc, _ in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if bc.strip().startswith("@media"):
                continue
            with self.subTest(bo_chon=bc.strip()):
                self.assertIn("#p13", bc)
                self.assertTrue(all(x.startswith("ttd-") or x in ("mb", "the", "o-goi", "tk-dong", "goi3", "dong") for x in re.findall(r"\.([\w-]+)", bc)), bc)


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemPD95(unittest.TestCase):
    def test_pd95_ham_doi(self):   # thuần: ⇅, lên / xuống, kéo – S4 tài khoản cùng loại liền nhau, khóa API giữ sau (QĐ160)
        r = chay("const ds = ttdDs(NGUON_GOC); console.log(JSON.stringify({ds, doi: ttdDoiThe(ds), len: ttdDoiTk(ds, 'goi_claude_01', -1),"
                 " qua: ttdDoiTk(ds, 'goi_claude_02', -1), keo: ttdKeoTk(ds, 'goi_claude_01', 'goi_claude_02'), sang: ttdKeoTk(ds, 'goi_claude_01', 'goi_chatgpt_01'),"
                 " the: ttdKeoThe(ds, 'goi_claude', 'goi_chatgpt'), cung: ttdKeoThe(ds, 'goi_chatgpt', 'goi_chatgpt'), xep: ttdThe(NGUON_GOC)}));")
        a, b, c, k = "goi_chatgpt_01", "goi_claude_02", "goi_claude_01", "khoa_anthropic_01"
        self.assertEqual(r["ds"], [a, b, c, k])
        self.assertEqual(r["doi"], [b, c, a, k])
        self.assertEqual(r["len"], [a, c, b, k])
        self.assertEqual(r["qua"], [a, b, c, k])          # không lên quá khối loại (sang thẻ ChatGPT) – S4
        self.assertEqual(r["keo"], [a, c, b, k])
        self.assertEqual(r["sang"], [a, b, c, k])         # kéo tài khoản Claude sang thẻ ChatGPT → không đổi
        self.assertEqual(r["the"], [b, c, a, k])
        self.assertEqual(r["cung"], [a, b, c, k])
        self.assertEqual(r["xep"], ["chatgpt", "claude"])

    def test_pd95_keo_tha(self):   # pointer giả: chuột kéo được, thả đúng chỗ → 01 lần A38; thả cùng chỗ → 0 lần
        r = chay("const nam = (k, v) => ({dataset: {[k]: v}, setPointerCapture() {}, closest: s => s.includes('o-goi') || s.includes('tk-dong') ? the : null});"
                 "const the = {classList: {add() {}, remove() {}}, style: {}};"
                 "const ev = (n, loai) => ({button: 0, pointerType: loai, pointerId: 1, clientX: 10, clientY: 10, target: {closest: s => s.includes('ttd-nam') ? n : null}, preventDefault() {}});"
                 "const kq = {}; ttdBatDau(ev(nam('ttdThe', 'chatgpt'), 'mouse')); kq.chuot = !!KEO_TTD.el; KEO_TTD.dich = 'claude'; ttdTha(ev(null, 'mouse'));"
                 "kq.sau_tha = !!KEO_TTD.el; ttdBatDau(ev(nam('ttdThe', 'chatgpt'), 'touch')); kq.cham = !!KEO_TTD.el;"
                 "CAM = true; ttdBatDau(ev(nam('ttdThe', 'chatgpt'), 'mouse')); kq.coarse = !!KEO_TTD.el; CAM = false;"
                 "ttdBatDau(ev(nam('ttdTk', 'goi_claude_01'), 'mouse')); KEO_TTD.dich = null; ttdTha(ev(null, 'mouse'));"
                 "ttdBatDau(ev(nam('ttdTk', 'goi_claude_01'), 'mouse')); KEO_TTD.dich = 'goi_chatgpt_01'; ttdTha(ev(null, 'mouse'));"
                 "setTimeout(() => { kq.api = GOI_API; console.log(JSON.stringify(kq)); }, 20);")
        self.assertEqual((r["chuot"], r["sau_tha"], r["cham"], r["coarse"]), (True, False, False, False))   # S5: cảm ứng không kéo
        # L-C1-1 (QA lượt A cụm ①): thân A38 là `id` dòng G06 (máy chủ so theo id) – bản trước ghi `ma` là sai hợp đồng
        self.assertEqual(r["api"], [["/mohinh/thutu", {"thutu": ["n2", "n1", "n3", "k1"]}]])

    def test_pd95_dien_thoai_khong_keo(self):   # S5: tắt kéo theo cảm ứng, không theo bề rộng; nút ≥ 44 khi cảm ứng / .mb
        k = khoi_ttd(doc("app.js"))
        self.assertIn("ev.pointerType === 'touch' || ttdCam()", k)
        self.assertIn("matchMedia('(pointer: coarse)')", k)
        self.assertNotIn("innerWidth", k)
        html = doc("index.html")
        i = html.index("/* 0.11.0 P20 – Thứ tự dùng")
        css = html[i:html.index("</style>", i)]
        self.assertIn("@media (pointer:coarse){#p13 .ttd-nam{display:none}", css)
        self.assertRegex(css, r"#p13 \.ttd-nut\{[^}]*width:44px;height:44px")
        self.assertIn(".mb #p13 .ttd-doi,", css)

    def test_pd95_loi_ve_lai(self):   # A38 409 → thứ tự cũ + R17 + tải lại; 400 → R18; đạt → T05
        r = chay("(async () => { const kq = {}; const ds = ttdDs(D.md.nguon), moi = ttdDoiThe(ds);"
                 "API_LOI = 409; await ttdLuu(moi); kq.l409 = [ttdDs(D.md.nguon), BAO.slice(), NAP]; BAO.length = 0;"
                 "API_LOI = 400; await ttdLuu(moi); kq.l400 = [ttdDs(D.md.nguon), BAO.slice()]; BAO.length = 0;"
                 "API_LOI = {status: 409, ct: {loi: 'cu', chu: 'C409'}}; await ttdLuu(moi); kq.m409 = [BAO.slice(), NAP]; BAO.length = 0;"
                 "API_LOI = {status: 400, ct: {loi: 'tap_sai', chu: 'C-tap'}}; await ttdLuu(moi); kq.tap = [ttdDs(D.md.nguon), BAO.slice(), NAP]; BAO.length = 0;"
                 "API_LOI = {status: 400, ct: {loi: 'tap_sai'}}; await ttdLuu(moi); kq.tap0 = [BAO.slice(), NAP]; BAO.length = 0;"
                 "API_LOI = {status: 400, ct: {loi: 'tach_loai'}}; await ttdLuu(moi); kq.tach = [BAO.slice(), NAP]; BAO.length = 0;"
                 "API_LOI = {status: 400, ct: {loi: 'tach_loai', chu: 'C-tach'}}; await ttdLuu(moi); kq.tach2 = BAO.slice(); BAO.length = 0;"
                 "API_LOI = null; GOI_API.length = 0; await ttdLuu(moi); kq.dat = [ttdDs(D.md.nguon), BAO.slice(), GOI_API.length];"
                 "GOI_API.length = 0; await ttdLuu(ttdDs(D.md.nguon)); kq.trung = GOI_API.length; console.log(JSON.stringify(kq)); })();")
        cu = ["goi_chatgpt_01", "goi_claude_02", "goi_claude_01", "khoa_anthropic_01"]
        self.assertEqual(r["l409"], [cu, [[MONG_TTD["R17"].replace("{gọi}", "bạn"), "loi"]], 1])
        self.assertEqual(r["l400"], [cu, [[MONG_TTD["R18"], "loi"]]])
        self.assertEqual(r["m409"], [[["C409", "loi"]], 2])                 # chữ máy chủ (detail.chu) trước chữ dự phòng
        self.assertEqual(r["tap"], [cu, [["C-tap", "loi"]], 3])            # R22: 400 tap_sai tải lại như 409
        self.assertEqual(r["tap0"], [[[MONG_TTD["R22"], "loi"]], 4])
        self.assertEqual(r["tach"], [[[MONG_TTD["R23"], "loi"]], 4])       # R23: không tải lại
        self.assertEqual(r["tach2"], [["C-tach", "loi"]])
        self.assertEqual(r["dat"], [["goi_claude_02", "goi_claude_01", "goi_chatgpt_01", "khoa_anthropic_01"], [[MONG_TTD["T05"], "xong"]], 1])
        self.assertEqual(r["trung"], 0)


if __name__ == "__main__":
    unittest.main()
