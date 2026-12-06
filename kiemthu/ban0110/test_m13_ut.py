"""Bài kiểm 0.11.0 SUA-M13-UT P1 – khóa `dung_gannhat_luc` của thẻ tài khoản màn 13 (QĐ771 C-b; CDA phiếu 23 mục 101.1
G1–G8, mục 101.3 G11a–G11d; CPO quyết mục 101.2). "Dùng gần nhất lúc" = giờ lượt AI có `ketqua = 'xong'` gần nhất của
nguồn (tính cả việc nền, lượt chờ duyệt); 0 bảng / cột; `mohinh_gannhat` giữ cách tính cũ (mọi `ketqua`, có `mohinh_id`);
01 lần đọc G04 mỗi lần `danh_sach`. Dữ liệu tạm (khung NenP20), 0 CLI thật, 0 mạng, không ghi /dulieu."""
import re
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p20 import NenP20
from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, chay
from kiemthu.ban0110.kn_node import NODE as NODE_M13
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import dangnhap_goi

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}
NGAY = "2026-12-06T"


def gio(hhmm: str) -> str:
    return NGAY + hhmm + ":00+07:00"


class KiemM13UT(NenP20):
    def luot(self, nid, hhmm, ketqua, mohinh_id=None, viecnen_id=None, lydo=None):
        nk = ketnoi.mo("Nhatky")
        try:
            nk.execute("INSERT INTO nhatky_ai (id, luc, nguon_ai_id, mohinh_id, ketqua, viecnen_id, lydo) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (maso.tao(), gio(hhmm), nid, mohinh_id, ketqua, viecnen_id, lydo))
        finally:
            nk.close()

    def ds(self) -> dict:
        return {d["id"]: d for d in dangnhap_goi.danh_sach()}

    def test_g7_chi_luot_xong(self):
        """G7: xong 10:00 + loi / het_hanmuc / huy / quagio sau đó → 10:00; nguồn chỉ có loi → null."""
        for hhmm, kq in (("10:00", "xong"), ("11:00", "loi"), ("12:00", "het_hanmuc"), ("13:00", "huy"), ("14:00", "quagio")):
            self.luot(self.c1, hhmm, kq)
        self.luot(self.g1, "09:00", "loi")
        d = self.ds()
        self.assertEqual(d[self.c1]["dung_gannhat_luc"], gio("10:00"))
        self.assertIsNone(d[self.g1]["dung_gannhat_luc"])            # G4: null, không "" / 0

    def test_g7_viecnen_va_cho_duyet_duoc_tinh(self):
        """G7 (CPO 101.2 điểm 1): lượt xong có `lydo` cho_duyet và lượt xong có `viecnen_id` đều được tính."""
        self.luot(self.c1, "08:00", "xong")
        self.luot(self.c1, "09:30", "xong", lydo="cho_duyet:tep")
        self.luot(self.g1, "08:00", "xong")
        self.luot(self.g1, "10:45", "xong", viecnen_id=maso.tao())
        d = self.ds()
        self.assertEqual(d[self.c1]["dung_gannhat_luc"], gio("09:30"))
        self.assertEqual(d[self.g1]["dung_gannhat_luc"], gio("10:45"))

    def test_g4_nguon_da_xoa_va_chua_dung(self):
        """G4: lượt của nguồn không còn trong G06 không làm lỗi; nguồn chưa có lượt nào → null."""
        self.luot(maso.tao(), "10:00", "xong")
        d = self.ds()
        self.assertEqual({d[self.c1]["dung_gannhat_luc"], d[self.g1]["dung_gannhat_luc"]}, {None})

    def test_g11c_hai_khoa_tach_biet(self):
        """G11c: xong 10:00 mô hình A + het_hanmuc 10:05 mô hình B → mohinh_gannhat = B, dung_gannhat_luc = 10:00;
        xong 10:10 không ghi mô hình → dung_gannhat_luc = 10:10, mohinh_gannhat vẫn B."""
        a, b = self.mh(self.c1, "mo-hinh-a-m13"), self.mh(self.c1, "mo-hinh-b-m13")
        self.luot(self.c1, "10:00", "xong", mohinh_id=a)
        self.luot(self.c1, "10:05", "het_hanmuc", mohinh_id=b)
        d = self.ds()[self.c1]
        self.assertEqual((d["mohinh_gannhat"], d["dung_gannhat_luc"]), ("mo-hinh-b-m13", gio("10:00")))
        self.luot(self.c1, "10:10", "xong")
        d = self.ds()[self.c1]
        self.assertEqual((d["mohinh_gannhat"], d["dung_gannhat_luc"]), ("mo-hinh-b-m13", gio("10:10")))
        self.assertIsNone(self.ds()[self.g1]["mohinh_gannhat"])

    def test_g11a_mot_lan_doc_g04(self):
        """G11a: đúng 01 lệnh execute trên kết nối Nhatky mỗi lần danh_sach (đọc tên mô hình ở Viecnen giữ như cũ)."""
        a = self.mh(self.c1, "mo-hinh-a-m13")
        self.luot(self.c1, "10:00", "xong", mohinh_id=a)
        self.luot(self.g1, "10:01", "xong")
        goc, dem = ketnoi.mo, []

        class Dem:
            def __init__(self, cn):
                self._cn = cn

            def execute(self, *a, **k):
                dem.append(a[0])
                return self._cn.execute(*a, **k)

            def __getattr__(self, ten):
                return getattr(self._cn, ten)

        def mo(ten, *a, **k):
            cn = goc(ten, *a, **k)
            return Dem(cn) if ten == "Nhatky" else cn
        with mock.patch.object(ketnoi, "mo", side_effect=mo):
            d = {x["id"]: x for x in dangnhap_goi.danh_sach()}
        self.assertEqual(len(dem), 1, dem)
        self.assertIn("nhatky_ai", dem[0])
        self.assertEqual((d[self.c1]["mohinh_gannhat"], d[self.c1]["dung_gannhat_luc"]), ("mo-hinh-a-m13", gio("10:00")))
        self.assertEqual(d[self.g1]["dung_gannhat_luc"], gio("10:01"))

    def test_g11d_mot_cho_quet_g04(self):
        """G11d: `FROM nhatky_ai` chỉ còn 01 chỗ trong dangnhap_goi.py; hàm cũ `_mohinh_gannhat` không còn."""
        ma = (GOC / "maychu" / "hethong" / "mohinh" / "dangnhap_goi.py").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"FROM nhatky_ai\b", ma)), 1)
        self.assertFalse("def _mohinh_gannhat(" in ma, "hàm cũ _mohinh_gannhat còn")

    def khach(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def test_g8_get_mohinh_va_a38(self):
        """G8 + G5 (QĐ738 (1)): máy chủ thật – GET /api/mohinh và A38 POST /api/mohinh/thutu đều có khóa trong mỗi nguồn."""
        self.luot(self.c1, "10:00", "xong")
        c = self.khach()
        g = c.get("/api/mohinh", headers=H)
        self.assertEqual(g.status_code, 200)
        xem = {n["id"]: n for n in g.json()["nguon"]}
        self.assertTrue(all("dung_gannhat_luc" in n for n in xem.values()))
        self.assertEqual(xem[self.c1]["dung_gannhat_luc"], gio("10:00"))
        self.assertIsNone(xem[self.g1]["dung_gannhat_luc"])
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}, headers=H)
        self.assertEqual(r.status_code, 200)
        moi = {n["id"]: n for n in r.json()["nguon"]}
        self.assertEqual(moi[self.c1]["dung_gannhat_luc"], gio("10:00"))
        self.assertIn("dung_gannhat_luc", moi[self.g1])


def chay_gio_that(gio_that, sau):
    """Chạy khung KiemM13Node với hàm giờ THẬT (thay 03 hàm giả gio / luc / ngay của DUNG_SAN)."""
    import kiemthu.ban0110.test_p20_thutu_nguon as p20
    goc = p20.DUNG_SAN
    gia = goc.replace("const gio = s => s; const luc = s => s;", "").replace("const ngay = s => s;", "")
    assert gia.count("const luc ") == 0 and gia.count("const gio ") == 0 and gia.count("const ngay ") == 0
    p20.DUNG_SAN = gia + gio_that + "\n"
    try:
        return chay(sau)
    finally:
        p20.DUNG_SAN = goc


# ---- P2 giao diện (QĐ770 C3 + đính chính, QĐ771 C-a / C-b, QĐ773 A; bản vẽ CDO 132; CDA phiếu 23 mục 101) – chạy node, SỐ MẪU
@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemM13Node(unittest.TestCase):
    MAU = ("D.md.nguon[0].dung_gannhat_luc = '2026-12-06T10:00';"
           " D.md.goi.claude[0].ma_daihan = {kytu_cuoi: 'AB12', han: '2027-01-01', con_ngay: 26};")

    def the(self, them=""):
        return chay(self.MAU + them + " veMoHinh(); console.log(JSON.stringify($('#ds-nguonai').innerHTML));")

    def test_c_a_dang_dung_mot_tai_khoan(self):
        """QĐ771 C-a: đúng 01 tài khoản "Đang dùng" = tài khoản gói đầu thứ tự còn chạy được; nghỉ / hết hạn mức thì sang tài khoản kế."""
        t = self.the()
        self.assertEqual(re.findall(r'<div class="vc-tk[^"]*" data-vc-tk="([^"]+)"', t), ["chatgpt:1", "claude:2", "claude:1"])
        self.assertEqual(re.findall(r'<div class="vc-tk dung" data-vc-tk="([^"]+)"', t), ["chatgpt:1"])
        self.assertEqual(t.count("Đang dùng"), 1)
        t = self.the("D.md.nguon = D.md.nguon.map(n => n.ma === 'goi_chatgpt_01' ? {...n, tk_nghi_den: '2026-12-06T20:00:00+07:00'} : n);")
        self.assertEqual(re.findall(r'<div class="vc-tk dung" data-vc-tk="([^"]+)"', t), ["claude:2"])
        t = self.the("D.md.nguon = D.md.nguon.map(n => n.loai === 'goi' ? {...n, het_mh: [{ma: 'x'}]} : n);")
        self.assertEqual(t.count("Đang dùng"), 0)                       # không tài khoản nào chạy được: không gắn nhãn

    def test_c_b_dung_gan_nhat(self):
        """QĐ771 C-b: "Dùng gần nhất lúc …" từ khóa dung_gannhat_luc; null → "Chưa dùng lần nào" (CPO UT-5 thay TẠM M13-01; QĐ771, Tudien 89)."""
        t = self.the()
        self.assertEqual((t.count("Dùng gần nhất lúc 2026-12-06T10:00"), t.count("Chưa dùng lần nào")), (1, 2))

    def test_qd770_dau_khung_va_than(self):
        """QĐ770 C3: Gọi thử rời khỏi thẻ (vào nút "…"); mỗi khung 01 nút "…" đọc "Thêm thao tác"; "Chuyển sang mã dài hạn" hiện thẳng
        ở tài khoản Claude chưa có mã dài hạn; thân khung có Cửa sổ 05 giờ | Tuần này."""
        t = self.the()
        self.assertNotIn("data-goithu", t)
        self.assertEqual(t.count('data-vc-ba="'), 3)
        self.assertEqual(t.count('aria-haspopup="menu" aria-label="Thêm thao tác"'), 3)
        self.assertEqual(t.count("Chuyển sang mã&nbsp;dài&nbsp;hạn"), 1)   # claude:2 chưa có mã; claude:1 đã có
        self.assertEqual((t.count("Cửa sổ 05 giờ"), t.count("Tuần này")), (3, 3))
        self.assertNotIn('class="tk-dong"', t.split('data-ttd-the="chatgpt"')[1].split("Khóa API")[0])   # tài khoản đã kết nối không còn dòng cũ

    def test_g9_luc_that(self):
        """G9 (CDA phiếu 23 mục 104 N1): "Dùng gần nhất lúc" qua luc() THẬT của app.js (dòng MUI … luc – QĐ636 múi đã chọn), không
        hàm giả: (a) cùng giờ lưu, đổi múi +07 → +09 thì giờ hiện đổi; (b) ngày khác hôm nay → "dd/mm/yyyy · hh:mm"; (c) hôm nay → "hh:mm hôm nay".
        Mốc "bây giờ" cố định (Date.now giả, mã sản phẩm giữ nguyên) – CDA phiếu 23 mục 104.1 O2 + CPO 06/12/2026 (QĐ723; "kết quả trên máy GitHub
        là chuẩn"): bản cũ lấy Date.now() − 60 giây, chạy phút đầu sau 00:00 đỏ giả. (d) 23:59 hôm qua lúc 00:00:30 → không "hôm nay"."""
        js = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        gio_that = js[js.index("let MUI = "):js.index("\n", js.index("const luc = iso =>"))]
        sau = ("const ve = () => { veMoHinh(); const t = $('#ds-nguonai').innerHTML; return (t.match(/Dùng gần nhất lúc [^<]*/) || [''])[0]; };"
               " const bay = s => { Date.now = () => Date.parse(s); };"
               " bay('2026-03-01T12:00:00+07:00'); D.md.nguon[0].dung_gannhat_luc = '2026-01-15T10:00:00+07:00'; const a = ve();"
               " MUI = 'Asia/Tokyo'; const b = ve(); MUI = 'Asia/Ho_Chi_Minh';"
               " bay('2026-01-15T00:00:30+07:00'); D.md.nguon[0].dung_gannhat_luc = '2026-01-15T00:00:10+07:00'; const c = ve();"
               " D.md.nguon[0].dung_gannhat_luc = '2026-01-14T23:59:00+07:00'; const d = ve();"
               " console.log(JSON.stringify([a, b, c, d]));")
        a, b, c, d = chay_gio_that(gio_that, sau)
        nb = chr(160)
        self.assertEqual(a, "Dùng gần nhất lúc 15/01/2026 · 10:00")
        self.assertEqual(b, "Dùng gần nhất lúc 15/01/2026 · 12:00")      # múi Asia/Tokyo (+09): cùng giờ lưu, giờ hiện đổi
        self.assertEqual(c, "Dùng gần nhất lúc 00:00" + nb + "hôm" + nb + "nay")  # phút đầu sau nửa đêm: vẫn "hôm nay"
        self.assertEqual(d, "Dùng gần nhất lúc 14/01/2026 · 23:59")    # 23:59 hôm qua: ngày đủ, không "hôm nay"

    def menu(self, hep):
        r = chay(self.MAU + " veMoHinh(); document.querySelector = () => " + ("({})" if hep else "null") + ";"
                 " console.log(JSON.stringify([vcMuc('claude', 1), vcMuc('claude', 2), vcMuc('chatgpt', 1)]));")
        return [(re.findall(r"<span>([^<]*)</span>", m), m.count('role="separator"'), m.count("data-vc-muc")) for m in r]

    def test_qd773_menu(self):
        """QĐ770 + QĐ773: menu "…" = (Lên / Xuống khi tên không vừa, theo luật ▲ ▼) · Lấy mã mới · Dán mã (khi có mã) · Gọi thử · vạch · Gỡ tài khoản."""
        self.assertEqual(self.menu(False), [(["Lấy mã&nbsp;mới", "Dán mã", "Gọi thử", "Gỡ tài&nbsp;khoản"], 1, 4),
                                            (["Gọi thử", "Gỡ tài&nbsp;khoản"], 1, 2), (["Gọi thử", "Gỡ tài&nbsp;khoản"], 1, 2)])
        hep = self.menu(True)
        self.assertEqual(hep[0][0][0], "Lên")                          # claude:1 đứng sau claude:2 → chỉ "Lên"
        self.assertNotIn("Xuống", hep[0][0])
        self.assertEqual(hep[1][0][0], "Xuống")                        # claude:2 đứng đầu loại → chỉ "Xuống"
        self.assertNotIn("Lên", hep[1][0])
        self.assertNotIn("Lên", hep[2][0])                             # chatgpt 01 tài khoản: không sang thẻ khác (S4)
        self.assertNotIn("Xuống", hep[2][0])

    def test_css_m13(self):
        """CSS khối SUA-M13-UT: 0 vạch mép trái (QĐ575), 0 HEX; điện thoại: đầu thẻ 01 hàng (CDO 129 mục 12); nút "…" ≥ 44 khi cảm ứng."""
        html = (GOC / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        i = html.index("/* SUA-M13-UT (QĐ770")
        css = html[i:html.index("</style>", i)]
        self.assertNotRegex(css, r"border-left|inset-inline-start|box-shadow:\s*inset")
        self.assertNotRegex(css, r"[:\s(]#[0-9a-fA-F]{3,8}\b")
        for x in ("#app.mb #p13 .o-goi>.dong:has(>.ttd-uu),#app.mb #p13 .o-goi>.dong:has(>.ttd-khoa){flex-wrap:nowrap}",
                  "@media (pointer:coarse){#p13 .vc-ib{width:44px;height:44px}}", "#app.mb #p13 .vc-ib{width:44px;height:44px}",
                  "#p13 .vc-tk.vc-hep .vc-dau>.ttd-ln{display:none}"):
            self.assertIn(x, css)

    def test_p3_bo_cuc_do_that(self):
        """P3 (đo công cụ CDO 129, 06/12): (a) điện thoại nhãn "Ưu tiên n" cao 19 px theo chân chữ "Phí cố định tháng" – lệch đỉnh
        ≤ 04 px (cao 22 px lệch 05); (b) 1024: 02 cột hạn mức tự xếp 01 cột (1fr 1fr chồng "Cửa sổ 05 giờ × Tuần này");
        (c) 1024: nút chữ trong khung được xuống dòng, không tràn sang thẻ bên; (d) vcHep không bỏ qua ô tên 0 px."""
        html = (GOC / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        i = html.index("/* SUA-M13-UT (QĐ770")
        css = html[i:html.index("</style>", i)]
        self.assertIn("#app.mb #p13 .o-goi>.dong>.ttd-uu{align-self:last baseline;line-height:17px}", css)
        # CDO SOAT-M13-UT 132 mục 12 (QĐ770 ảnh 448, QĐ773 ảnh 451 – điện thoại "Cửa sổ 05 giờ │ Tuần này" 02 cột): 112 px làm 360 / 390 xuống
        # 01 cột (thẻ cao thêm 90 px) → 85 px: 1024 01 cột, 1280 / 360 / 390 / 414 / 1440 02 cột (đo CDO)
        self.assertIn("#p13 .vc-hm2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,85px),1fr))", css)
        self.assertNotIn("grid-template-columns:1fr 1fr", css[css.index("#p13 .vc-hm2{"):])
        self.assertIn("#app:not(.mb) #p13 .vc-nut>.btn{max-width:100%;height:auto;min-height:32px;padding-block:6px;white-space:normal", css)
        js = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("!tn.clientWidth", js[js.index("function vcHep()"):js.index("function vcHep()") + 1500])
        self.assertIn("!b.getClientRects().length", js[js.index("function vcHep()"):js.index("function vcHep()") + 1500])
    def test_qd774_tach_hang(self):
        """QĐ774 (anh "Chọn P1" 06/12/2026, ảnh 452; bản vẽ CDO 132 mục 10–11): chạy vcHep THẬT của app.js trên khung tài khoản giả –
        ô tên sau khi ▲ ▼ vào "…" 60 px (thẻ 1024) → vc-hang; 145 px (1280) / 203 px (1440) → không tách; tên vừa ô (không vc-hep) → không tách;
        đo lại sau khi đổi khổ thì bỏ vc-hang (60 → 145); khung ẩn → không đổi lớp."""
        js = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        i = js.index("function vcHep() {")
        ham = js[i:js.index("\nif (typeof document !== 'undefined' && document.addEventListener) {", i)]
        ca = r"""
const lop = () => { const s = new Set(); return {add: (...a) => a.forEach(x => s.add(x)), remove: (...a) => a.forEach(x => s.delete(x)),
  contains: x => s.has(x), toggle: (x, v) => { if (v) s.add(x); else s.delete(x); }, ds: () => [...s].sort()}; };
const tk = (ten1, oLn, oHep, hien = true) => { const b = {classList: lop(), getClientRects: () => hien ? [1] : []};
  const bb = {style: {whiteSpace: ''}, get scrollWidth() { return this.style.whiteSpace === 'nowrap' ? ten1 : Math.min(ten1, 10); }};
  const tn = {querySelector: s => s === 'b' ? bb : null, get clientWidth() { return b.classList.contains('vc-hep') ? b.o.hep : b.o.ln; },
    getBoundingClientRect: () => ({left: 40})};
  const th = {style: {marginLeft: ''}, getBoundingClientRect: () => ({left: 40})};
  b.o = {ln: oLn, hep: oHep};
  b.querySelector = s => s === '.vc-ten' ? tn : s === '.vc-than' ? th : s === '.vc-dau>.ttd-ln' ? {} : null; return b; };
let DS = []; const $$ = () => DS;
""" + ham + r"""
const kq = {};
const a = tk(78, 0, 60); DS = [a]; vcHep(); kq.k1024 = a.classList.ds();
const c = tk(78, 77, 145); DS = [c]; vcHep(); kq.k1280 = c.classList.ds();
const d = tk(305, 121, 203); /* 1440 tên dài (số mẫu bản vẽ 132): đã vào "…", ô 203 ≥ 100 */ DS = [d]; vcHep(); kq.k1440 = d.classList.ds();
const e = tk(78, 90, 150); DS = [e]; vcHep(); kq.vua = e.classList.ds();
a.o = {ln: 77, hep: 145}; DS = [a]; vcHep(); kq.doi_kho = a.classList.ds();
const f = tk(78, 0, 60, false); f.classList.add('vc-hang'); DS = [f]; vcHep(); kq.an = f.classList.ds();
console.log(JSON.stringify(kq));
"""
        import json, subprocess, tempfile
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(ca, encoding="utf-8")
            r = subprocess.run([NODE_M13, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(json.loads(r.stdout), {"k1024": ["vc-hang", "vc-hep"], "k1280": ["vc-hep"], "k1440": ["vc-hep"], "vua": [],
                                                "doi_kho": ["vc-hep"], "an": ["vc-hang"]})
        html = (GOC / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        for x in ("#p13 .vc-tk.vc-hang .vc-dau{flex-wrap:wrap;row-gap:6px}", "#p13 .vc-tk.vc-hang .vc-ten{order:9;flex:1 0 100%}",
                  "#p13 .vc-tk.vc-hang .vc-ib{margin-left:auto}"):
            self.assertIn(x, html)


if __name__ == "__main__":
    unittest.main()
