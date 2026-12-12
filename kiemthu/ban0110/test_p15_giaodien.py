"""Bài kiểm 0.11.0 P15 cụm ⑥b – T6-03 (PD53; QĐ439, QĐ448 bản vẽ TC_chiase / TC_dslink / TC_thuhoi; chữ QĐ455 dòng 3, 3b, 3c +
TẠM P15-04…14 – Danhsach_Chu_Tam_0110 mục 1l; CPO C6-QR: mã QR TẠM BỎ (HC-05); CPO C6-DINHCHINH: 0 nhãn trạng thái cuộc (HC-07)).

Chạy khối `// <P15>` (+ khối `// <P14>`) của app.js bằng node với DOM / máy chủ giả (0 trình duyệt, 0 máy chủ):
- test_pd53_chu_chiase: chữ 3b, 3c dùng đúng bảng đã duyệt; chữ TẠM P15-04…14 ghim nguyên văn; chữ mã QR P15-01…03 có lại theo QĐ730 / QĐ736 (KiemQrGd).
- test_pd53_hop_chiase: hộp chia sẻ (TC_chiase) – tiêu đề, câu giải thích, ô link `<gốc>/s/…`, Chép link · Mở xem · Cập nhật tới tin mới
  nhất · Thu hồi link · Quản lý ở danh sách link chia sẻ →; đang tạo → P15-12; 01 nút Mã QR (QĐ736).
- test_pd53_ds_link: Quản lý link (TC_dslink) – "Link đang chia sẻ · {nn} link đang sống" (cụm số không tách), câu cảnh báo 3c[4], mỗi
  dòng "Tạo {giờ} · {nn} lượt xem · 7 ngày: {nn}" / "Chưa ai xem", nút chép / mở / sửa / Thu hồi có nhãn đọc; rỗng → P15-13; 0 nhãn
  trạng thái cuộc.
- test_pd53_thu_hoi_hoi_lai: bấm Thu hồi → hộp hỏi lại trong trang (TC_thuhoi), CHƯA gọi A21; bấm "Thu hồi link" trong hộp → gọi A21;
  0 `confirm(`.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc
from kiemthu.ban0110.test_p14_giaodien import GIA, GIA_506, khoi_p14

C3B = ["Link chia sẻ cuộc trò chuyện", "Ai có link đều đọc được, không cần đăng nhập. Link chỉ chứa các tin tới lúc chia sẻ; tin gõ sau không tự hiện ra.",
       "Chép link", "Mở xem", "Cập nhật tới tin mới nhất", "Thu hồi link", "Quản lý ở danh sách link chia sẻ →"]
C3C = ["Thu hồi link?", "Thu hồi link \"{tên}\"? Ai đang giữ link sẽ không mở được nữa.", "Link đang chia sẻ", "{nn} link đang sống",
       "Ai có link đều xem được, không cần đăng nhập và không có hạn dùng. Thu hồi là link chết ngay với tất cả mọi người.", "Tạo {giờ}",
       "{nn} lượt xem", "7 ngày: {nn}", "Chưa ai xem", "Thu hồi", "Cuộc trò chuyện được chia sẻ", "chỉ đọc", "Các tin tới lúc chia sẻ: {giờ · ngày}"]
TAM = {"P15-04": "Sửa tên, địa chỉ", "P15-05a": "Tên link", "P15-05b": "Địa chỉ link", "P15-05c": "Từ 03 đến 64 ký tự.",
       "P15-08": "Đã chép link.", "P15-09": "Đã cập nhật link tới tin mới nhất.", "P15-10": "Đã thu hồi link.",
       "P15-11": "Đã lưu tên, địa chỉ link.", "P15-12": "Đang tạo link…", "P15-13": "Chưa có link nào đang chia sẻ."}


def khoi_p15(js: str) -> str:
    i = js.index("// <P15> ")
    return js[i:js.index("// </P15>", i)]


GIA_P15 = r"""
CHU_TC['3b'] = %s; CHU_TC['3c'] = %s; CHU_TC['20'] = ["", "", "", "", "", "", "Đóng", ""];
const location = {origin: 'https://igm.example'};
const luc = iso => 'GIO(' + iso + ')';
let MO = [], HOP = {};
function mo(id) { MO.push(id); }
function dongHop() { MO.push('dong'); }
""" % (json.dumps(C3B, ensure_ascii=False), json.dumps(C3C, ensure_ascii=False))


def chay(ma_sau: str) -> dict:
    js = doc("app.js")
    ma = (GIA.replace("const api = async (u) => { GOI.push(u);", "const api = async (u, b) => { GOI.push(b === undefined ? u : [u, b]);")
          + GIA_506 + GIA_P15 + "const IntersectionObserver = IOGia;\n" + khoi_p14(js) + "\n" + khoi_p15(js) + "\n(async () => {" + ma_sau
          + "})().catch(e => { console.log(JSON.stringify({loi: String(e && e.stack || e)})); });\n")
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "p15.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0 or not r.stdout.strip():
        raise AssertionError(r.stderr[-2000:])
    kq = json.loads(r.stdout.strip().splitlines()[-1])
    if "loi" in kq:
        raise AssertionError(kq["loi"])
    return kq


LINK = {"ma_lienket": "Ab-12_xy", "nhan": "Tỷ giá MYR tuần này", "duongdan": "/s/ty-gia-myr", "hoithoai_id": "h1", "luotxem": 3,
        "luotxem_7ngay": 3, "khach": 2, "tao_luc": "2026-12-01T21:04:00+07:00"}


CUM = "(typeof giuCumTC === 'function' ? giuCumTC : String)"   # QĐ855 cụm không ngắt

@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT603(unittest.TestCase):
    def test_pd53_chu_chiase(self):
        p15 = khoi_p15(doc("app.js"))
        for k, v in TAM.items():
            self.assertIn('"' + v + '"', p15, k)
            self.assertIn("TAM " + k[:6], p15, k)
        self.assertNotIn("segno", p15)                                                              # QĐ730 / QĐ736: mã QR có lại (KiemQrGd) – dựng ở máy chủ
        self.assertNotIn("confirm(", p15)
        app = doc("app.js")                                                                          # 3b, 3c đúng bảng chữ đã duyệt (QĐ455)
        self.assertIn("'3b': " + json.dumps(C3B, ensure_ascii=False), app)
        self.assertIn("'3c': " + json.dumps(C3C, ensure_ascii=False), app)

    def test_pd53_hop_chiase(self):
        kq = chay("""console.log(JSON.stringify({h: p15HtmlHop(%s), d: p15HtmlHop(null)}));""" % json.dumps(LINK, ensure_ascii=False))
        h = kq["h"]
        for co in C3B:
            self.assertIn(co, h)
        self.assertIn('value="https://igm.example/s/ty-gia-myr"', h)
        self.assertIn('href="https://igm.example/s/ty-gia-myr"', h)
        self.assertIn('rel="noopener noreferrer"', h)
        for k in ('data-p15="chep"', 'data-p15="capNhat"', 'data-p15="thuHoi"', 'data-p15="ds"'):
            self.assertIn(k, h)
        self.assertIn('role="dialog"', h)
        self.assertEqual(h.count('data-p15="qr"'), 1)                                              # QĐ736: 01 nút "Mã QR" cuối hàng nút 1
        self.assertIn(TAM["P15-12"], kq["d"])                                                        # đang tạo link

    def test_pd53_ds_link(self):
        moi = dict(LINK, ma_lienket="Cd-34", nhan="Lô nạp lỗi tuần 47", duongdan="/s/Cd-34", luotxem=0, luotxem_7ngay=0, khach=0,
                   tao_luc="2026-11-30T09:12:00+07:00")
        kq = chay("""console.log(JSON.stringify({h: p15HtmlDs(%s), r: p15HtmlDs([])}));""" % json.dumps([LINK, moi], ensure_ascii=False))
        h = kq["h"]
        self.assertIn(">" + C3C[2] + "<", h)
        self.assertIn('<span class="p15-so">· 02 link đang sống</span>', h)                          # cụm số không tách giữa
        self.assertIn(C3C[4], h)
        self.assertIn("Tạo GIO(2026-12-01T21:04:00+07:00) · 03 lượt xem · 7 ngày: 03", h)
        self.assertIn("Tạo GIO(2026-11-30T09:12:00+07:00) · Chưa ai xem", h)
        for nhan in (C3B[2], C3B[3], TAM["P15-04"]):
            self.assertEqual(h.count('aria-label="' + nhan + '"'), 2, nhan)
        self.assertEqual(h.count(">" + C3C[9] + "<"), 2)
        for k in ("luutru", "daxoa", "Đã lưu trữ", "Đã xóa"):                                         # HC-07: 0 nhãn trạng thái cuộc
            self.assertNotIn(k, h)
        self.assertIn(TAM["P15-13"], kq["r"])

    def test_pd53_thu_hoi_hoi_lai(self):
        kq = chay("""
          P15.ds = [%s];
          const a = p15HtmlThuHoi(P15.ds[0]); await p15Bam({p15: 'thuHoi', p15Ma: 'Ab-12_xy'}); const goi1 = [...GOI];
          TRA = [{thuhoi_luc: '2026-12-01T06:10:00+07:00'}, {ds: []}];
          await p15Bam({p15: 'thuHoiThat', p15Ma: 'Ab-12_xy'});
          console.log(JSON.stringify({a, goi1, goi2: GOI, bao: BAO}));""" % json.dumps(LINK, ensure_ascii=False))
        a = kq["a"]
        self.assertIn(">" + C3C[0] + "<", a)
        self.assertIn(C3C[1].replace("{tên}", LINK["nhan"]).replace('"', "&quot;"), a)
        self.assertIn('data-p15="thuHoiThat"', a)
        self.assertIn(">" + C3B[5] + "<", a)                                                           # nút xác nhận "Thu hồi link"
        self.assertEqual(kq["goi1"], [])                                                              # hỏi lại: CHƯA gọi A21
        self.assertEqual(kq["goi2"][0], ["/chiase/Ab-12_xy/thuhoi", {}])
        self.assertIn([TAM["P15-10"], "xong"], kq["bao"])

    def test_cdo_t603_soat(self):   # CDO T603-SOAT-KQ (5.479): 02 phải + 03 nên
        html, p15 = doc("index.html"), khoi_p15(doc("app.js"))
        canh = html[html.index(".p15-canh{"):html.index("}", html.index(".p15-canh{"))]
        self.assertIn("border:1px solid var(--xem)", canh)                                        # (1) viền như bản vẽ (≥ 3:1), cùng màu icon
        self.assertIn(".mb .p15-ds{min-height:44px", html)                                          # (2) 390 dòng "Quản lý …" ≥ 44
        self.assertIn("#app:not(.mb) .p15-nut .btn{height:36px}", html)                              # (3) Thu hồi cùng cao 36 với 03 nút icon
        self.assertIn("p15Hop(p15HtmlDs(P15.ds), P15.ds.length ? '[data-p15=\"chep\"]' : '[data-dong]')", p15)   # (4) đặt tiêu điểm
        self.assertIn("ev.key !== 'Escape'", p15)                                                    # (5) Esc → về nút ⋯ của dòng
        self.assertIn("p15VeNut()", p15)


class KiemSuaC6bGd(unittest.TestCase):
    def test_kt_c6b_01_chi_gui_truong_doi(self):   # QA KT-0110-C6B-01: hộp sửa link tên không đổi → không gửi nhan
        p15 = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("{nhan: bn, duongdan: bd}", p15)
        self.assertIn("if (bn !== null && (!x || bn.trim() !== (x.nhan || ''))) gui.nhan = bn;", p15)
        self.assertIn("if (bd !== null && (!x || bd.trim() !== cu)) gui.duongdan = bd;", p15)
        self.assertIn("'/doi', gui)", p15)


class KiemQrGd(unittest.TestCase):
    """QĐ730 (anh "Chọn B" 01/12 08:12): nút "Mã QR" + khối mã theo bản vẽ TẠM CDO 77.Banve_QR_Chiase (QR_hop / hopqr / ds / dsqr
    1440 + 390); chữ TẠM P15-01…03; icon I4 qr-code (Lucide 0.460.0 ISC); mã lấy từ GET /api/chiase/{mã}/qr khi bấm."""

    def setUp(self):
        goc = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
        js = (goc / "app.js").read_text(encoding="utf-8")
        self.p15 = js[js.index("// <P15>"):js.index("// </P15>")]
        self.html = (goc / "index.html").read_text(encoding="utf-8")

    def test_pd52_qr_chu_icon(self):
        for v in ('qr: "Mã QR",   // TAM P15-01', 'qrTieu: "Mã QR của link", qrGiai: "Quét bằng camera điện thoại để mở cuộc trò chuyện.",   // TAM P15-02',
                  'taiQr: "Tải ảnh QR",   // TAM P15-03'):
            self.assertIn(v, self.p15)
        i = self.p15.index("ICON['qr-code'] = ICON['qr-code'] || svgLucide('qr-code', [")
        net = self.p15[i:self.p15.index("\n", i)]
        for d in ('<rect width="5" height="5" x="3" y="3" rx="1" />', '<rect width="5" height="5" x="16" y="3" rx="1" />',
                  '<rect width="5" height="5" x="3" y="16" rx="1" />', "M21 16h-3a2 2 0 0 0-2 2v3", "M21 21v.01", "M12 7v3a2 2 0 0 1-2 2H7",
                  "M3 12h.01", "M12 3h.01", "M12 16v.01", "M16 12h1", "M21 12v.01", "M12 21v-1"):
            self.assertIn(d, net)                                                                # đúng tệp gốc qr-code_lucide.svg

    def test_pd52_qr_vi_tri_nut(self):
        hop = self.p15[self.p15.index("function p15HtmlHop("):self.p15.index("function p15HtmlDs(")]
        self.assertIn("p15Mo1(u, 'btn btn-phu', '', C[3]) + p15NutQr('btn btn-phu p15-qr-nut', x.ma_lienket, CHU_P15.qr) + '</div>'", hop)   # cuối hàng nút 1
        ds = self.p15[self.p15.index("function p15HtmlDs("):self.p15.index("const p15HtmlThuHoi")]
        self.assertIn("p15Mo1(p15Url(x), 'nut-ico p15-ico', B[3], '') + p15NutQr('nut-ico p15-ico p15-qr-nut', x.ma_lienket, '')"
                      " + p15Nut('nut-ico p15-ico', 'sua'", ds)                                    # giữa "Mở" và "Sửa"
        self.assertIn('aria-expanded="false"', self.p15)
        self.assertNotIn("p15-thu', 'qr'", self.p15)

    def test_pd52_qr_khoi(self):
        self.assertIn("api('/chiase/' + encodeURIComponent(ma) + '/qr')", self.p15)              # tải khi bấm, không dựng N mã
        for v in ("<div class=\"p15-qr-ma\">' + svg + '</div>", "esc(CHU_P15.qrTieu)", "esc(" + CUM + "(CHU_P15.qrGiai))",
                  "p15Nut('btn btn-phu', 'taiQr', ma, 'download', CHU_P15.taiQr)", "'/qr?kieu=png'", "'.png'"):   # QĐ739: tải .png
            self.assertIn(v, self.p15)
        css = {".p15-qr-nut[aria-expanded=\"true\"]{background:var(--xam)}",
               ".p15-qr{display:flex;gap:16px;align-items:center;border:1px solid var(--ke);border-radius:10px;padding:14px}",
               ".p15-qr-ma{flex:none;width:148px;height:148px;padding:8px;background:#FFFFFF;border:1px solid var(--ke);border-radius:8px;box-sizing:border-box}",
               ".p15-dong .p15-qr{flex:1 0 calc(100% - 26px);max-width:calc(100% - 26px);box-sizing:border-box;margin:4px 0 0 26px}",
               ".mb .p15-qr-ma{width:124px;height:124px;padding:6px}", ".mb .p15-dong .p15-qr{flex-basis:100%;max-width:100%;margin-left:0}"}
        for v in css:
            self.assertIn(v, self.html)
        self.assertNotRegex(self.html, r"\.p15-qr[^{]*\{[^}]*border-left")                       # QĐ575: 0 vạch mép trái

    def test_pd52_qr_luoi_390(self):   # CDO QR390-VE (CPO QD678): 390 lưới 02 cột [Chép link · Mở xem] · [Mã QR · Thu hồi link] · khối · [Cập nhật]
        hop = self.p15[self.p15.index("function p15HtmlHop("):self.p15.index("function p15HtmlDs(")]
        self.assertIn("'<div class=\"p15-nhom\"><div class=\"p15-hang\">'", hop)
        for v in (".p15-nhom{display:flex;flex-direction:column;gap:14px}",   # 1440 giữ khoảng 14 như .hop-than
                  ".mb .p15-nhom{display:grid;grid-template-columns:1fr 1fr;gap:8px}", ".mb .p15-nhom>.p15-hang{display:contents}",
                  ".mb .p15-nhom .btn{width:100%;min-width:0;height:44px;justify-content:center;margin:0}",
                  '.mb .p15-nhom [data-p15="thuHoi"]{order:4}', ".mb .p15-nhom .p15-qr{order:5;grid-column:1 / -1}",
                  '.mb .p15-nhom [data-p15="capNhat"]{order:6;grid-column:1 / -1}'):
            self.assertIn(v, self.html)


class KiemQD732Gd(unittest.TestCase):
    """QĐ732: nhãn nhỏ cạnh tên link ở Quản lý link theo bản vẽ TẠM CDO 79.Banve_Nhan_Link; chữ TẠM P15-16, P15-17."""

    def setUp(self):
        goc = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
        js = (goc / "app.js").read_text(encoding="utf-8")
        self.p15 = js[js.index("// <P15>"):js.index("// </P15>")]
        self.html = (goc / "index.html").read_text(encoding="utf-8")

    def test_qd732_nhan(self):
        self.assertIn('nhanXoa: "Đã xóa · link tạm ẩn",   // TAM P15-16', self.p15)
        self.assertIn('nhanLuu: "Đã lưu trữ",   // TAM P15-17', self.p15)
        ds = self.p15[self.p15.index("function p15HtmlDs("):self.p15.index("const p15HtmlThuHoi")]
        self.assertIn("'<span class=\"p15-ten-hang\"><b>' + esc(x.nhan || '') + '</b>' + p15NhanTt(x) + '</span>", ds)
        self.assertIn("x.trangthai_cuoc === 'daxoa'", self.p15)
        self.assertIn("x.trangthai_cuoc === 'luutru'", self.p15)
        for v in (".p15-ten-hang{display:flex;align-items:center;gap:8px;min-width:0;", ".p15-ten-hang>b{min-width:0;flex:0 1 auto}",
                  ".p15-tt{flex:none;display:inline-flex;align-items:center;height:22px;padding:0 8px;border-radius:6px;border:1px solid var(--ke);"
                  "background:var(--khoi);font-size:12px;font-weight:600;line-height:1;color:var(--phu);white-space:nowrap}",
                  ".p15-tt.xoa{color:var(--xem);border-color:var(--xem)}"):
            self.assertIn(v, self.html)

class KiemQD743Gd(unittest.TestCase):
    def test_qd743_hop_quan_ly_680(self):   # QĐ743 (anh "Chọn B"): hộp Quản lý link máy tính 680 (ảnh CDO S732B_B_1440), 390 không đổi
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertIn(".p15-hop:has(.p15-canh){width:680px}", html)
        self.assertNotIn(".p15-hop:has(.p15-canh){width:600px}", html)

class KiemSua743Gd(unittest.TestCase):
    def test_sua743_dong_deu_khong_nho(self):   # CPO SUA-QD743-1PX (QA LUOTA-C56-LAI): mọi dòng cao bằng nhau; 390 "Thu hồi" không nhô
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertIn(".p15-ten-hang{display:flex;align-items:center;gap:8px;min-width:0;min-height:22px}", html)   # dòng đều (22); 01 luật / lớp (G01)
        self.assertIn(".mb .p15-nut .p15-thu{flex:0 1 auto;min-width:0}", html)    # 390: 26 + 4 × 44 + 4 × 8 + 85 = 319 > 318 → co 01 px
