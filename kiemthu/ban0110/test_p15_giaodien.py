"""Bài kiểm 0.11.0 P15 cụm ⑥b – T6-03 (PD53; QĐ439, QĐ448 bản vẽ TC_chiase / TC_dslink / TC_thuhoi; chữ QĐ455 dòng 3, 3b, 3c +
TẠM P15-04…14 – Danhsach_Chu_Tam_0110 mục 1l; CPO C6-QR: mã QR TẠM BỎ (HC-05); CPO C6-DINHCHINH: 0 nhãn trạng thái cuộc (HC-07)).

Chạy khối `// <P15>` (+ khối `// <P14>`) của app.js bằng node với DOM / máy chủ giả (0 trình duyệt, 0 máy chủ):
- test_pd53_chu_chiase: chữ 3b, 3c dùng đúng bảng đã duyệt; chữ TẠM P15-04…14 ghim nguyên văn; 0 chữ mã QR (P15-01…03).
- test_pd53_hop_chiase: hộp chia sẻ (TC_chiase) – tiêu đề, câu giải thích, ô link `<gốc>/s/…`, Chép link · Mở xem · Cập nhật tới tin mới
  nhất · Thu hồi link · Quản lý ở danh sách link chia sẻ →; đang tạo → P15-12; 0 QR.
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

C3B = ["Link chia sẻ hội thoại", "Ai có link đều đọc được, không cần đăng nhập. Link chỉ chứa các tin tới lúc chia sẻ; tin gõ sau không tự hiện ra.",
       "Chép link", "Mở xem", "Cập nhật tới tin mới nhất", "Thu hồi link", "Quản lý ở danh sách link chia sẻ →"]
C3C = ["Thu hồi link?", "Thu hồi link \"{tên}\"? Ai đang giữ link sẽ không mở được nữa.", "Link đang chia sẻ", "{nn} link đang sống",
       "Ai có link đều xem được, không cần đăng nhập và không có hạn dùng. Thu hồi là link chết ngay với tất cả mọi người.", "Tạo {giờ}",
       "{nn} lượt xem", "7 ngày: {nn}", "Chưa ai xem", "Thu hồi", "Hội thoại được chia sẻ", "chỉ đọc", "Các tin tới lúc chia sẻ: {giờ · ngày}"]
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


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemT603(unittest.TestCase):
    def test_pd53_chu_chiase(self):
        p15 = khoi_p15(doc("app.js"))
        for k, v in TAM.items():
            self.assertIn('"' + v + '"', p15, k)
            self.assertIn("TAM " + k[:6], p15, k)
        for qr in ("Mã QR", "Tải ảnh QR", "Quét bằng camera", "segno"):
            self.assertNotIn(qr, p15)                                                               # HC-05: 0 mã QR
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
        self.assertNotIn("QR", h)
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
