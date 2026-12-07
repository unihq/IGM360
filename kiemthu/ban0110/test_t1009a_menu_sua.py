"""Bài kiểm 0.11.0 cụm ⑩ T10-09a – Cài đặt › Linh vật › Menu linh vật: danh sách, bỏ mục, kéo sắp + phím ↑ ↓, Hủy thay đổi / Lưu,
báo lệch rev (giao diện).

Căn cứ:
- QĐ428 (tự thêm, xóa, kéo sắp; Thêm mục / Hủy thay đổi / Lưu), QĐ692 (ảnh LV_*_1440_Sua_Keo; bản vẽ DM lv_cd.js hangMenu 32–39,
  veLinhVat 49–56, CSS lv_noi.js 46–59; chữ L05 "05 / 30 mục", L06 dòng phụ, L07 loại mục, L14 "Bỏ khỏi menu").
- Tasklist_0110 T10-09 (tách 09a theo DAUVAO-C10 mục 3); Dauvao_Cum10_CTO T10-09a (ngăn Menu linh vật, báo lệch rev).
- Máy chủ T10-07: GET / POST /linhvat/menu {muc, rev_goc} → {menu}; 409 {ma: lech_rev, menu}; chỉ Chủ lưu (HC-C10-12 A).
- Phần lấy từ mã nguồn bên thứ ba (dashboard/pet-menu.js renderSettings, commit 40774792; MIT).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node

IMG = '<img src=x onerror="globalThis.LOT=1">'


def khoi(js, dau, cuoi):
    i = js.index(dau)
    return js[i:js.index(cuoi, i) + len(cuoi)]


def dong(js, dau):
    i = js.index(dau)
    return js[i:js.index("\n", i)]


GIA = r"""
const LVM_AN = new Set();   // QĐ780 (đóng 0.11.0) ẩn "Gọi bằng giọng" theo tập LVM_AN; bài này kiểm hành vi khi mục còn hiện – tập rỗng
const NGHE = {}; let FOCUS = null; const VE = []; const GOI = [];
const document = {addEventListener: (t, f) => { (NGHE[t] = NGHE[t] || []).push(f); }, querySelector: q => { const e = {q, focus() { FOCUS = q; }, disabled: false}; return e; }};
const S = {trang: '09', tab: 'linhvat'}; const D = {}; let CHU = true; const laChuTk = () => CHU;
const icCg = k => '<span class="cg-ic">[' + k + ']</span>';
const TENM = {"03": "Bảng điều hành", "08": "Trò chuyện AI", "13": "Mô hình AI", "14": "Chờ duyệt"};
const lvmCanh = () => ({anToan: false, ten: ma => TENM[ma] || '', man: () => true, mic: true, micBat: false, nhanh: true, ht: true});
const lvmIc = ic => '<i data-ic="' + ic + '"></i>';
function veLinhVat() { VE.push(lvsHtml()); }
let TRA = null; async function api(duong, than) { GOI.push([duong, than === undefined ? null : JSON.parse(JSON.stringify(than))]); const r = TRA(duong, than); if (r instanceof Error) throw r; return r; }
const loi = (status, ct) => Object.assign(new Error('x'), {status, ct});
const LVM = {ds: null};
"""

CHAY = r"""
const MAC = JSON.parse(JSON.stringify(LVM_MAC));
const CH = {loai: 'cauhoi', nhan: IMG, chu: 'Hôm qua có lô nạp nào lỗi?', cach: 'dien'};
const LT = {loai: 'loitat', nhan: 'Chờ duyệt quá hạn', man: '14', boloc: {tt: 'qua_han'}};
const ds8 = [MAC[0], {loai: 'hanhdong', ma: 'goi_giong'}, MAC[1], CH, MAC[2], LT, MAC[3], MAC[4]];
const KQ = {};
(async () => {
  KQ.doi = [lvsDoiCho([1, 2, 3, 4], 0, 2), lvsDoiCho([1, 2, 3, 4], 3, 0), lvsDoiCho([1, 2, 3], 1, 1)];
  KQ.loai = [MAC[0], {loai: 'man', ma: '03'}, {loai: 'hanhdong', ma: 'goi_giong'}, CH, Object.assign({}, CH, {cach: 'gui'}), LT,
    {loai: 'loitat', nhan: 'a', man: '14'}, MAC[4]].map(m => lvsLoai(m, ma => TENM[ma] || ''));
  // tải lần đầu
  TRA = () => ({menu: {trangthai: 'rieng', rev: 4, muc: ds8}});
  // CDA O3: vào ngăn gọi lvsNap 02 chỗ (veLinhVat + napTab) cùng lúc → 01 GET
  const n0 = GOI.length; const p1 = lvsNap(false), p2 = lvsNap(false); await p1; await p2; KQ.get1 = [GOI.length - n0, p1 === p2];
  await lvsNap(false); KQ.dau = VE[VE.length - 1]; KQ.lvm = LVM.ds.length;
  // bỏ mục 1 → đổi; tiêu điểm sang ✕ dòng kề
  lvsBo(1); KQ.sauBo = VE[VE.length - 1]; KQ.tdBo = FOCUS; KQ.so = LVS.nhap.length;
  // phím ↓ trên tay nắm dòng 0
  const g = {dataset: {lvsKeo: '0'}}; const ev = {key: 'ArrowDown', target: {closest: q => (q === '[data-lvs-keo]' ? g : null)}, preventDefault() { ev.chan = 1; }};
  NGHE.keydown.forEach(f => f(ev)); KQ.phim = [LVS.nhap[0], LVS.nhap[1], ev.chan === 1, FOCUS];
  const ev2 = {key: 'Enter', target: ev.target, preventDefault() { ev2.chan = 1; }}; NGHE.keydown.forEach(f => f(ev2)); KQ.phimKhac = ev2.chan || 0;
  // phím ↑ trên tay nắm dòng 1: đưa mục về chỗ cũ
  const g1 = {dataset: {lvsKeo: '1'}}; const ev3 = {key: 'ArrowUp', target: {closest: q => (q === '[data-lvs-keo]' ? g1 : null)}, preventDefault() {}};
  NGHE.keydown.forEach(f => f(ev3)); KQ.phimLen = [LVS.nhap[0], LVS.nhap[1], FOCUS];
  // tải lại khi đang đổi dở: không thay bản nháp
  TRA = () => ({menu: {trangthai: 'rieng', rev: 5, muc: ds8}}); await lvsNap(false); KQ.giuNhap = LVS.nhap.length; KQ.revMoi = LVS.luu.rev;
  // lưu đạt
  const gui = LVS.nhap.slice(); TRA = (d, t) => ({menu: {trangthai: 'rieng', rev: 6, muc: t.muc}, doi: true});
  await lvsLuu(); KQ.luu = GOI[GOI.length - 1]; KQ.sauLuu = VE[VE.length - 1]; KQ.dangLuu = VE[VE.length - 2]; KQ.lvm2 = LVM.ds.length; KQ.gui = gui.length;
  // lưu khi không đổi: không gọi máy chủ
  const n = GOI.length; await lvsLuu(); KQ.khongGoi = GOI.length === n;
  // lệch rev: giữ bản nháp, có Tải lại
  lvsBo(0); const nhap = JSON.stringify(LVS.nhap);
  TRA = () => loi(409, {ma: 'lech_rev', menu: {trangthai: 'rieng', rev: 9, muc: ds8}}); await lvsLuu();
  KQ.lech = [VE[VE.length - 1], JSON.stringify(LVS.nhap) === nhap, FOCUS];
  TRA = () => ({menu: {trangthai: 'rieng', rev: 9, muc: ds8}}); await lvsNap(true); KQ.taiLai = [LVS.nhap.length, LVS.luu.rev, LVS.bao, lvsDoi()];
  // lỗi khác
  lvsBo(0); TRA = () => loi(400, {ma: 'trung', o: 1}); await lvsLuu(); KQ.loiKhac = VE[VE.length - 1];
  // hủy thay đổi
  const bnHuy = lvsDoi(); lvsHuy(); const hHuy = VE[VE.length - 1];   // CDA O1: Hủy thay đổi → bản nháp = bản đã lưu, Lưu tắt
  KQ.huy = [bnHuy, lvsDoi(), JSON.stringify(LVS.nhap) === JSON.stringify(LVS.luu.muc), hHuy.includes('data-lvs-luu disabled>'), hHuy.includes('data-lvs-huy'), FOCUS, LVS.bao];
  // rỗng
  LVS.nhap = []; KQ.rong = lvsHtml();
  // hỏng
  LVS.luu = {trangthai: 'hong', rev: 2, muc: MAC}; LVS.nhap = lvsSao(MAC); KQ.hong = lvsHtml();
  // CDA O5: menu hỏng – Lưu bật, bấm Lưu ghi lại danh sách đang hiện
  TRA = (d, t) => ({menu: {trangthai: 'rieng', rev: 3, muc: t.muc}, doi: true}); const n4 = GOI.length; await lvsLuu();
  KQ.hongLuu = [GOI.length - n4, GOI[GOI.length - 1][1], LVS.luu.trangthai, lvsHtml().includes('Menu đã lưu bị hỏng')];
  // không phải Chủ
  CHU = false; KQ.khach = lvsHtml();
  // không phải Chủ: lvsLuu không gọi máy chủ dù bản nháp đã đổi
  LVS.nhap = lvsSao(MAC).slice(1); const n3 = GOI.length; await lvsLuu(); KQ.khachLuu = GOI.length === n3; CHU = true;
  // chưa tải được
  LVS.luu = null; LVS.nhap = null; TRA = () => loi(500, {}); await lvsNap(false); KQ.napLoi = [VE[VE.length - 1], LVS.loiNap];
  KQ.LOT = typeof LOT === 'undefined' ? 0 : LOT;
  console.log(JSON.stringify(KQ));
})().catch(e => { console.log(JSON.stringify({LOI: String(e && e.stack || e)})); });
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemT1009a(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = kn_node.doc("app.js")
        cls.js = js
        icon = kn_node.doc("icon.js")
        phan = [icon, kn_node.dau_app(js), "const IMG = " + json.dumps(IMG) + ";", GIA,
                khoi(js, "const CHU_G3 = {", "]};"), khoi(js, "const LVM_HD = {", "};"),
                khoi(js, "const LVM_MAC = [", "];"), dong(js, "const lvmTen = "),
                khoi(js, "function lvmMuc(m, c) {", "\n}\n"), khoi(js, "const CHU_LVM = {", "};"),
                khoi(js, "// <LVSUA>", "// </LVSUA>"), CHAY]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "t1009a.js"
            p.write_text("\n".join(phan), encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        dong_cuoi = (r.stdout.strip().splitlines() or [""])[-1]
        cls.kq = json.loads(dong_cuoi) if dong_cuoi.startswith("{") else {"LOI": r.stderr[-800:]}

    def setUp(self):
        self.assertNotIn("LOI", self.kq, self.kq.get("LOI"))

    def test_doi_cho_nhu_ma_goc(self):
        self.assertEqual(self.kq["doi"], [[2, 3, 1, 4], [4, 1, 2, 3], [1, 2, 3]])

    def test_dong_phu_loai_muc_l07(self):   # QĐ692 L07; bản vẽ lv_cd.js 34; QĐ569 (4), (6)
        self.assertEqual(self.kq["loai"], ["Mặc định", "Màn", "Hành động", "Câu hỏi mẫu · Điền vào ô nhập", "Câu hỏi mẫu · Gửi ngay",
                                           "Lối tắt · Chờ duyệt, kèm bộ lọc đang chọn", "Lối tắt · Chờ duyệt", "Mặc định"])

    def test_ve_dung_ban_ve(self):   # QĐ692 L05, L06, L14; ảnh LV_S_1440_Sua_Keo
        h = self.kq["dau"]
        self.assertIn("08 / 30&nbsp;mục", h)
        self.assertIn("Các mục hiện khi bấm linh vật, theo thứ tự dưới đây. Kéo để đổi chỗ, bấm ✕ để bỏ.", h)
        self.assertEqual(len(re.findall(r'class="lv-mr" role="listitem"', h)), 8)
        self.assertEqual(len(re.findall(r"data-lvs-keo=", h)), 8)
        self.assertEqual(len(re.findall(r'data-lvs-bo="\d"', h)), 8)
        self.assertIn('aria-label="Bỏ khỏi menu: Trò chuyện AI"', h)
        self.assertIn('aria-label="Kéo đổi chỗ: Mô hình AI"', h)
        self.assertIn('<span class="lv-tn">Chờ duyệt quá hạn<small>Lối tắt · Chờ duyệt, kèm bộ lọc đang chọn</small></span>', h)   # CDA O4: nhãn lối tắt nguyên văn; CDO SOAT-T1009a (1): chỉ ngắt ở " · ", sau ", "
        self.assertIn('data-lvs-luu disabled>Lưu<', h)   # chưa đổi: Lưu mờ, không có Hủy thay đổi (bản vẽ: Hủy chỉ khi đã đổi)
        self.assertNotIn("data-lvs-huy", h)
        self.assertEqual(self.kq["lvm"], 8)   # menu nổi dùng ngay bản vừa tải

    def test_chu_nguoi_dung_khong_chay(self):
        for k in ("dau", "sauBo", "sauLuu"):
            self.assertNotIn("<img", self.kq[k])
        self.assertIn("&lt;img src=x onerror=", self.kq["dau"])
        self.assertEqual(self.kq["LOT"], 0)

    def test_bo_muc_va_tieu_diem(self):   # mã gốc: bỏ dòng → tiêu điểm ✕ dòng kề; đã đổi → Hủy thay đổi + Lưu sáng
        self.assertEqual(self.kq["so"], 7)
        self.assertEqual(self.kq["tdBo"], '#ngan-linhvat [data-lvs-bo="1"]')
        self.assertIn("data-lvs-huy>Hủy thay đổi<", self.kq["sauBo"])
        self.assertIn("data-lvs-luu>Lưu<", self.kq["sauBo"])
        self.assertIn("07 / 30&nbsp;mục", self.kq["sauBo"])

    def test_phim_mui_ten_tren_tay_nam(self):
        a, b, chan, td = self.kq["phim"]
        self.assertEqual(a, {"loai": "hanhdong", "ma": "thong_bao"})
        self.assertEqual(b, {"loai": "man", "ma": "08"})
        self.assertTrue(chan)
        self.assertEqual(td, '#ngan-linhvat [data-lvs-keo="1"]')
        self.assertEqual(self.kq["phimKhac"], 0)
        a2, b2, td2 = self.kq["phimLen"]
        self.assertEqual(a2, {"loai": "man", "ma": "08"})
        self.assertEqual(b2, {"loai": "hanhdong", "ma": "thong_bao"})
        self.assertEqual(td2, '#ngan-linhvat [data-lvs-keo="0"]')

    def test_tai_lai_khong_de_ban_nhap(self):
        self.assertEqual(self.kq["giuNhap"], 7)
        self.assertEqual(self.kq["revMoi"], 5)

    def test_luu_gui_rev_goc(self):   # hợp đồng T10-07 {muc, rev_goc}
        duong, than = self.kq["luu"]
        self.assertEqual(duong, "/linhvat/menu")
        self.assertEqual(set(than), {"muc", "rev_goc"})
        self.assertEqual(than["rev_goc"], 5)
        self.assertEqual(len(than["muc"]), self.kq["gui"])
        self.assertIn("Đang lưu…", self.kq["dangLuu"])
        self.assertIn("Đã lưu menu linh vật.", self.kq["sauLuu"])
        self.assertIn("data-lvs-luu disabled>Lưu<", self.kq["sauLuu"])
        self.assertEqual(self.kq["lvm2"], 7)
        self.assertTrue(self.kq["khongGoi"])

    def test_lech_rev_giu_ban_nhap(self):   # mã gốc: lệch rev giữ bản nháp, người dùng bấm Tải lại
        h, giu, td = self.kq["lech"]
        self.assertIn("Menu linh vật vừa được đổi ở nơi khác.", h)
        self.assertIn("data-lvs-tai>Tải lại<", h)
        self.assertTrue(giu)
        self.assertEqual(td, "#ngan-linhvat [data-lvs-tai]")
        self.assertEqual(self.kq["taiLai"], [8, 9, None, False])

    def test_loi_khac_huy_rong_hong(self):
        self.assertIn("Chưa lưu được menu linh vật. Thử lại.", self.kq["loiKhac"])
        self.assertNotIn("data-lvs-tai", self.kq["loiKhac"])
        self.assertIn("Menu trống: bấm linh vật chỉ bước ra, không mở menu.", self.kq["rong"])
        self.assertIn("00 / 30&nbsp;mục", self.kq["rong"])
        self.assertIn("data-lvs-luu>Lưu<", self.kq["rong"])   # menu rỗng vẫn lưu được (mã gốc)
        self.assertIn("Menu đã lưu bị hỏng", self.kq["hong"])

    def test_huy_thay_doi(self):   # CDA O1 (phiếu 23 mục 112), QĐ428
        self.assertEqual(self.kq["huy"], [True, False, True, True, False, "#ngan-linhvat [data-lvs-luu]", None])

    def test_vao_ngan_mot_get(self):   # CDA O3: 02 chỗ gọi khi vào ngăn → 01 GET
        self.assertEqual(self.kq["get1"], [1, True])

    def test_menu_hong_luu_bat(self):   # CDA O5: chữ TẠM "Bấm Lưu để ghi lại" → nút Lưu bật khi menu hỏng
        self.assertIn("data-lvs-luu>Lưu<", self.kq["hong"])
        self.assertNotIn("data-lvs-huy", self.kq["hong"])
        n, than, tt, con = self.kq["hongLuu"]
        self.assertEqual((n, than["rev_goc"], len(than["muc"]), tt, con), (1, 2, 5, "rieng", False))

    def test_khong_phai_chu_chi_xem(self):   # HC-C10-12 A – máy chủ 403 chi_chu
        h = self.kq["khach"]
        for k in ("data-lvs-keo", "data-lvs-bo", "data-lvs-luu", "data-lvs-huy"):
            self.assertNotIn(k, h)
        self.assertIn("Chỉ tài khoản Chủ sửa menu linh vật", h)
        self.assertEqual(len(re.findall(r'class="lv-mr" role="listitem"', h)), 5)
        self.assertTrue(self.kq["khachLuu"])   # lvsLuu tự chặn, không chỉ ẩn nút

    def test_chua_tai_duoc(self):
        h, loi = self.kq["napLoi"]
        self.assertTrue(loi)
        self.assertIn("Chưa tải được menu đã lưu.", h)
        self.assertNotIn("lv-mn", h)


class KiemT1009aTinh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = kn_node.doc("app.js")
        cls.ix = kn_node.doc("index.html")
        cls.khoi = khoi(cls.app, "// <LVSUA>", "// </LVSUA>")

    def test_noi_vao_ngan_va_bo_bam(self):
        v = khoi(self.app, "function veLinhVat() {", "\n}\n")
        self.assertIn("+ lvsHtml();", v)
        self.assertIn("lvsNap(false)", dong(self.app, "    else if (S.tab === 'linhvat')"))
        for k in ("'lvsBo' in d", "'lvsHuy' in d", "'lvsLuu' in d", "'lvsTai' in d"):
            self.assertIn(k, self.app)

    def test_nguon_va_tam(self):   # QĐ471, QĐ721: câu ghi nguồn + Sổ nguồn gốc; chữ chưa duyệt ghi TẠM
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md)", self.khoi)
        so = (kn_node.GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        d = [x for x in so.splitlines() if "T10-09a" in x]
        self.assertEqual(len(d), 1)
        self.assertTrue(d[0].startswith("| Sửa menu linh vật – bỏ mục, kéo sắp, lưu (0.11.0 cụm 10 T10-09a"), d[0][:80])
        self.assertEqual(len(d[0].strip().strip("|").split("|")), 8)   # Sổ nguồn gốc 08 cột
        self.assertIn("dashboard/pet-menu.js", d[0])
        self.assertIn("maychu/web/giaodien/app.js", d[0])
        for k in ("dangLuu", "daLuu", "lech", "taiLai", "loi", "napLoi", "hong", "rong", "khoa"):
            self.assertRegex(self.khoi, k + r": [^\n]*// TẠM \(QĐ648\)")
        self.assertNotRegex(self.khoi.lower(), "ja" + "vis|uni" + "mate")   # tên mã gốc ghép chuỗi (máy quét 683 ten_maygoc)

    def test_dien_thoai_390(self):   # CDO SOAT-T1009a (1): bản vẽ lv_noi.js 55 – danh sách giãn tới mép cột icon (.cg-ic 30 + khe 12)
        self.assertIn("#app.mb #ngan-linhvat .lv-k .lv-mn{margin-left:-42px}", self.ix)   # biến riêng phải khai :root (bài T10-01 L5) → ghi thẳng số
        self.assertRegex(self.ix, r"\.cg-ic\{width:30px;")
        self.assertRegex(self.ix, r"\.cg-d\{[^}]*gap:8px 12px;")
        self.assertIn("esc(lvsCum(lvsLoai(m || {}, c.ten)))", self.khoi)

    def test_css_ban_ve(self):   # bản vẽ lv_noi.js 46–59; 0 !important; màu qua biến
        i = self.ix.index("/* 0.11.0 T10-09a")
        css = self.ix[i:self.ix.index("#ngan-linhvat .lv-tb:not(:empty)", i)]
        self.assertNotIn("!important", css)
        self.assertIn("#ngan-linhvat .lv-mr{display:grid;grid-template-columns:24px 18px 1fr auto;align-items:center;gap:10px;min-height:52px", css)
        self.assertIn("#ngan-linhvat .lv-mn{border:1px solid var(--ke);border-radius:12px", css)
        self.assertRegex(css, r"#ngan-linhvat \.lv-mr \.tay\{[^}]*touch-action:none")   # kéo bằng tay nắm, không cuộn trang
        self.assertIn("rgba(var(--bong),.15)", css)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b|rgba\(\d", css))


if __name__ == "__main__":
    unittest.main()
