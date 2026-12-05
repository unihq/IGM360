"""Bài kiểm 0.11.0 P18 T9-03b – PD67 J04 ghim tin, phần giao diện b: danh sách ghim, "Đưa lên đầu", dòng tin mất, mốc ghim PD58.

Căn cứ: QĐ760 ("+{n} ghim" nút viền --ke bo 6, cao 28 / 44, chevron-down 14, chỉ từ 02 ghim, aria-expanded) · QĐ761 ("Bỏ ghim" màu chữ
thường) · QĐ762 (câu "Tin này không còn trong lịch sử đã lưu" hiện luôn) · QĐ759 B (mốc câu trả lời đã ghim = icon ghim 12, CDO 119.Ve_M4B;
đếm "≡ nn/nn" + ngưỡng ≥ 02 gộp câu hỏi + mốc ghim – CPO HOI-T903b) · chữ QĐ568 (9) = CHU_G1 '9' · VT-08 TẠM (CDO 105.Banve_VT08: ds,
menu, mat) · CDA phiếu 23 mục 70.3 (A29 `len_dau`; tin mất → tải lại A30 – CPO HOI-T903b (2)) · QĐ738 (1) bài đi đường thật (A29 `len_dau`
→ A30 đổi thứ tự; A29 trên cuộc Đã xóa → 404, 0 dòng ghi – CDA SOAT-T903a-SUA-KQ ghi nhận, CPO gom vào T9-03b).
Chạy hàm vẽ thuần bằng node với `document` giả (SỐ MẪU, không phải dữ liệu thật).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_giaodien import GIA, chu_tc
from kiemthu.ban0110.test_pd58_giaodien import khoi as khoi_tt
from kiemthu.ban0110.test_pd58_maychu import H
from kiemthu.ban0110.test_pd67_ghim_tin import NenGhim
from kiemthu.ban0110.test_t903a_ghim_giaodien import _lenh, chay, khoi

DS3 = [{"tin_id": "t0", "chu": "Hôm qua nạp 12 lô"}, {"tin_id": "t1", "chu": "Hôm nay là Thứ Tư"}, {"tin_id": "t2", "chu": "Tỷ giá MYR 5.680"}]


def ve(ds, mo=False, mat=None, mats=None, xoa=False):
    return chay("GT.ds = %s; GT.ht = 'h1'; GT.mo = %s; GT.mat = %s; GT.mats = %s; GT.xoa = %s; gtVe(); console.log(JSON.stringify(THANH));"
                % (json.dumps(ds, ensure_ascii=False), json.dumps(mo), json.dumps(mat), json.dumps(mats or []), json.dumps(xoa)))


def chay3b(ma_sau):
    """Như test_t903a.chay nhưng máy chủ giả trả theo TRA (hàm hoặc đối tượng) và #ds-tin giả có các tin trong TIM (bấm tới tin)."""
    js = kn_node.doc("app.js")
    nap = ("const THANH = {hidden: true, innerHTML: '', style: {setProperty(k, v) { this[k] = v; }}};\n"
           "const DAU = {getBoundingClientRect: () => ({height: 65})};\n"
           "const TIM = new Set(), NHAY = []; let TRA = {ds: []};\n"
           "const tinGia = id => ({scrollIntoView() { NHAY.push(id); }, offsetWidth: 1, classList: {remove() {}, add() {}}});\n"
           "const document = {addEventListener() {}, querySelector(s) { if (s === '#tc-ghim') return THANH; if (s === '#p08 .tc-dau') return DAU;"
           " const m = /data-tin=\"([^\"]+)\"/.exec(s); return m && TIM.has(m[1]) ? tinGia(m[1]) : null; }, createElement() { return {}; }, body: {}};\n"
           "const BAO = []; const bao = (t, l) => BAO.push([t, l]); let GOI = [];"
           " const api = async (u, b) => { GOI.push([u, b]); return typeof TRA === 'function' ? TRA(u, b) : TRA; };\n"
           "const D = {htId: 'h1', tin: []}, P14 = {tinCu: false}, P14_TIN = 30, CSS = {escape: s => s};\n"
           + kn_node.doc("icon.js") + "\n" + kn_node.dau_app(js)
           + _lenh(js, "const svgLucide") + _lenh(js, "ICON.ellipsis") + _lenh(js, "ICON['pin-off']")
           + _lenh(js, "const CHU_G1") + _lenh(js, "const CHU_P14B") + _lenh(js, "const ttMdChu") + khoi(js) + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu3b.js"
        p.write_text(nap, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


def chay_moc(ma_sau):
    """Khối // <THAOTAC> (thanh mốc PD58) + CHU_G1 + icon – như test_pd58_giaodien.chay, thêm chữ QĐ568 (9) cho dòng mốc ghim."""
    js = kn_node.doc("app.js")
    i = js.index("const svgLucide = ")
    ma = (kn_node.doc("icon.js") + "\n" + GIA + kn_node.dau_app(js) + js[i:js.index("</svg>';", i) + len("</svg>';")] + "\n"
          + "const CHU_TC = " + chu_tc(js) + ";\n" + _lenh(js, "const CHU_G1") + khoi_tt(js, "// <THAOTAC> ", "// </THAOTAC>") + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "moc.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemNutThemGhim(unittest.TestCase):
    def test_tu_02_ghim_la_nut_mo_danh_sach(self):
        h = ve(DS3)["innerHTML"]
        self.assertIn('<button type="button" class="gt-them" aria-expanded="false" data-ghim-ds>+02 ghim', h)   # QĐ760
        self.assertIn("lucide-chevron-down", h)
        self.assertNotIn("gt-ds", h)                                                    # đóng: không vẽ danh sách
        self.assertNotIn("gt-them", ve(DS3[:1])["innerHTML"])                          # 01 ghim: không có nút

    def test_mo_danh_sach(self):
        h = ve(DS3, mo=True)["innerHTML"]
        self.assertIn('class="gt-them" aria-expanded="true"', h)
        d = h[h.index('<div class="gt-ds"'):]
        self.assertIn('role="region" aria-label="Danh sách ghim (03)"', d)             # QĐ568 (9) [2]
        self.assertIn("<b>Danh sách ghim (03)</b>", d)
        self.assertIn('class="gt-thu" aria-expanded="true" data-ghim-ds>Thu gọn', d)    # [3]
        self.assertIn("lucide-chevron-up", d)
        self.assertEqual(re.findall(r'data-ghim-di="(t\d)"', d), ["t0", "t1", "t2"])  # A30: mới nhất trước
        self.assertIn('aria-label="Đi tới tin đã ghim: Tỷ giá MYR 5.680"', d)         # [7]
        self.assertEqual(d.count('aria-haspopup="menu"'), 3)                            # [4] ⋯ "Tùy chọn ghim" mỗi dòng

    def test_menu_dong(self):
        d = ve(DS3, mo=True)["innerHTML"]
        d = d[d.index('<div class="gt-ds"'):]
        m = re.findall(r'<div class="tcm-menu gt-menu" role="menu"[^>]*hidden>(.*?)</div>', d, re.S)
        self.assertEqual(len(m), 3)
        self.assertNotIn("data-ghim-dau", m[0])                                         # ghim đầu: chỉ "Bỏ ghim"
        self.assertIn('data-ghim-bo="t0"', m[0])
        self.assertIn('data-ghim-dau="t1"', m[1])
        self.assertIn("<span>Đưa lên đầu</span>", m[1])                                 # [5]
        self.assertIn("<span>Bỏ ghim</span>", m[2])                                     # [6]
        self.assertNotIn("--canh", "".join(m))                                          # QĐ761: không đỏ
        self.assertIn("color:var(--chu)", m[2])

    def test_dong_tin_mat_hien_cau_luon(self):
        d = ve(DS3, mo=True, mats=["t2"])["innerHTML"]
        d = d[d.index('<div class="gt-ds"'):]
        dong = d[d.index('<div class="gt-dong mat"'):]
        self.assertIn('<span class="g">Tin này không còn trong lịch sử đã lưu</span>', dong)   # QĐ762: hiện luôn, không chờ rê chuột
        self.assertIn("color:var(--phu)", dong[:dong.index("</button>")])               # icon --phu
        self.assertEqual(d.count("gt-dong mat"), 1)

    def test_cuoc_da_xoa_danh_sach_chi_doc(self):
        h = ve(DS3, mo=True, xoa=True)["innerHTML"]
        self.assertIn("data-ghim-ds", h)                                                # vẫn xem được danh sách
        self.assertNotIn("data-ghim-ba", h)                                             # QĐ727 (1): 0 ⋯, 0 Bỏ ghim / Đưa lên đầu
        self.assertNotIn("data-ghim-dau", h)

    def test_chu_qua_esc(self):
        h = ve([{"tin_id": "t0", "chu": "<img src=x onerror=1>"}, {"tin_id": "t1", "chu": "<b>x</b>"}], mo=True)["innerHTML"]
        self.assertNotIn("<img", h)
        self.assertNotIn("<b>x</b>", h)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDuaLenDauVaTinMat(unittest.TestCase):
    def test_dua_len_dau_goi_a29_len_dau_roi_a30(self):
        d = chay("gtDau('t2').then(() => console.log(JSON.stringify(GOI)));")
        self.assertEqual(d, [["/trochuyen/tin/t2/ghim", {"len_dau": True}], ["/trochuyen/h1/ghim", None]])   # CDA 70.3

    def test_dua_len_dau_loi_tam_p14(self):
        d = chay("gtLoi({status: 500}, 'dau'); setTimeout(() => console.log(JSON.stringify(BAO)), 0);")
        self.assertEqual(d, [["Chưa làm được: đưa lên đầu. Thử lại sau ít phút.", "loi"]])

    # CPO ĐÍNH CHÍNH HOI-T903b (2) theo CDA XET-T903b-A12: chưa thấy tin → nạp lại A30; không còn tin_id → câu (9); còn tin_id → moHt (A12)
    # 01 lần rồi tìm lại, vẫn không thấy mới báo (9); tối đa 01 lượt A12 thêm / lần bấm.
    MO = "const MO = []; async function moHt(id) { MO.push(id); if (typeof SAU_MO === 'object') SAU_MO.forEach(x => TIM.add(x)); }\n"

    def test_ghim_khong_con_trong_a30_bao_9(self):
        d = chay3b(self.MO + "GT.ht = 'h1'; GT.ds = [{tin_id: 't9', chu: 'A'}]; TRA = {ds: []};"
                   " gtDi('t9').then(() => console.log(JSON.stringify([GOI, MO, BAO, GT.mat])));")
        self.assertEqual(d[0], [["/trochuyen/h1/ghim", None]])                          # chỉ A30
        self.assertEqual(d[1], [])                                                      # không A12
        self.assertEqual(d[2], [["Tin này không còn trong lịch sử đã lưu", "thongtin"]])

    def test_ca2_ghim_moi_hon_tin_cuoi_da_tai_mo_lai_cuoc(self):
        # ca 2 CDA: tin đã ghim mới hơn tin cuối trang đang có (ghim ở thẻ khác / tin về sau) → A30 còn → moHt 01 lần → thấy, cuộn + nháy
        d = chay3b(self.MO + "const SAU_MO = ['t9']; TRA = {ds: [{tin_id: 't9', chu: 'A'}]};"
                   " gtDi('t9').then(() => console.log(JSON.stringify([GOI, MO, BAO, NHAY, GT.mats])));")
        self.assertEqual(d[0], [["/trochuyen/h1/ghim", None]])
        self.assertEqual(d[1], ["h1"])                                                  # đúng 01 lượt A12
        self.assertEqual(d[2], [])                                                      # không báo mất
        self.assertEqual(d[3], ["t9"])
        self.assertEqual(d[4], [])

    def test_con_trong_a30_mo_lai_van_khong_thay_bao_9(self):
        d = chay3b(self.MO + "TRA = {ds: [{tin_id: 't9', chu: 'A'}]}; gtDi('t9').then(() => console.log(JSON.stringify([MO, BAO, GT.mats, GT.mat])));")
        self.assertEqual(d[0], ["h1"])                                                  # tối đa 01 lượt A12
        self.assertEqual(d[1], [["Tin này không còn trong lịch sử đã lưu", "thongtin"]])
        self.assertEqual(d[2:], [["t9"], "t9"])                                         # dòng danh sách + chữ thanh hiện tin mất (QĐ762)

    def test_nap_lai_cung_cuoc_giu_dau_tin_mat(self):
        d = chay3b("GT.ht = 'h1'; GT.mats = ['t9', 't8']; GT.mat = 't9'; GT.mo = true; TRA = {ds: [{tin_id: 't9', chu: 'A'}]};"
                   " gtNap().then(() => { const a = [GT.mats, GT.mat, GT.mo]; D.htId = 'h2'; return gtNap().then(() => console.log(JSON.stringify([a, GT.mats, GT.mat, GT.mo]))); });")
        self.assertEqual(d[0], [["t9"], "t9", True])                                    # cùng cuộc: giữ dấu tin mất còn trong A30, bỏ dấu đã hết
        self.assertEqual(d[1:], [[], None, False])                                      # đổi cuộc: xóa dấu, đóng danh sách

    def test_xong_luot_nen_bat_dat_co_tin_cu(self):
        # CPO ĐÍNH CHÍNH (a): nhánh D.nenBat của xongLuot nạp lại cuộc mà không đặt P14.tinCu (lỗi P14 có sẵn) → lật trang dừng sai, báo mất sai
        js = kn_node.doc("app.js")
        x = js[js.index("async function xongLuot("):js.index("function theoLuot(")]
        self.assertIn("const c = await api('/trochuyen/' + encodeURIComponent(D.htId)); P14.tinCu = !!c.con_cu;", x)


class KiemNoiSuKienT903b(unittest.TestCase):
    def setUp(self):
        self.js = kn_node.doc("app.js")
        self.k = khoi(self.js)
        self.h = kn_node.doc("index.html")

    def test_bam(self):
        for s in ("if ('ghimDs' in d) { gtDs(!GT.mo, true); return; }",
                  "if ('ghimBa' in d && d.ghimBa) { gtMenu(t.getAttribute('aria-expanded') !== 'true', t); return; }",
                  "if (d.ghimDau) { gtMenu(false); await gtDau(d.ghimDau); return; }"):
            self.assertIn(s, self.js)
        self.assertLess(self.js.index("if ('ghimBa' in d && d.ghimBa)"), self.js.index("if ('ghimBa' in d) {"))   # ⋯ dòng trước ⋯ thanh

    def test_esc_dong_menu_roi_danh_sach_bam_ngoai(self):
        self.assertIn("else if (GT.mo) { ev.preventDefault(); ev.stopImmediatePropagation(); gtDs(false, true); }", self.k)   # Esc lần 02
        self.assertIn("if (GT.mo && !e.closest('#tc-ghim')) gtDs(false);", self.k)                                         # bấm ngoài

    def test_doi_ghim_ve_lai_moc(self):
        self.assertIn("if (typeof ttVeMoc === 'function') ttVeMoc();", self.k[self.k.index("function gtVeNut"):self.k.index("function gtLoi")])

    def test_khong_luu_trinh_duyet_khong_ma_mau(self):
        self.assertNotIn("localStorage", re.sub(r"//[^\n]*", "", self.k))
        i = self.h.index("/* 0.11.0 P18 T9-03b")
        c = self.h[i:self.h.index("/* het T9-03b */", i)]
        self.assertIsNone(re.search(r"border-left|#[0-9a-fA-F]{3,8}\b|animation|transition", c))   # QĐ575, 0 mã màu, 0 chuyển động
        self.assertEqual(set(re.findall(r"font-size:(\d+)px", c)), {"12", "13", "14"})
        self.assertGreater(i, self.h.index("/* 0.9.0 – phông nền Mẫu 1"))

    def test_css_kich_thuoc(self):
        i = self.h.index("/* 0.11.0 P18 T9-03b")
        c = self.h[i:self.h.index("/* het T9-03b */", i)]
        self.assertIn(".tc-ghim .gt-them{height:28px;padding:0 6px 0 8px;border:1px solid var(--ke);border-radius:6px;", c)   # QĐ760
        self.assertIn(".mb .tc-ghim .gt-them,.mb .gt-thu{height:44px;min-width:44px}", c)
        self.assertIn(".gt-ds{position:absolute;top:0;left:0;right:0;z-index:6;", c)   # VT-08: đè đúng chỗ thanh, cùng rộng
        self.assertIn("max-height:min(60vh,440px)", c)
        self.assertIn(".mb .gt-dong .gt-ba{width:44px;height:44px}", c)
        self.assertIn(".mb .gt-di{min-height:44px}", c)   # CDO 120 B2: dòng 390 cao 44–45 (Edge DO_040038 đo 52–53 khi 52px)
        self.assertIn(".tt-moc .g{display:flex;justify-content:flex-end;width:12px;height:12px;color:var(--xanh-chu)}", c)   # QĐ759 B


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemMocGhim(unittest.TestCase):
    def test_vach_icon_ghim(self):
        d = chay_moc("console.log(JSON.stringify([ttMocVach(3, 2, [false, true, false]), ttMocVach(3, 1, [false, true, false]), ttMocVach(3, 2)]));")
        self.assertEqual(d[0].count("<i"), 2)
        self.assertIn('<span class="g">', d[0])
        self.assertIn("lucide-pin", d[0])
        self.assertIn('<span class="g on">', d[1])                                       # mốc ghim đang xem
        self.assertEqual(d[2].count("<i"), 3)                                            # không cờ: như cũ

    def test_dong_danh_sach_moc(self):
        d = chay_moc("console.log(JSON.stringify(ttMocDs(['Câu 1', 'Trả lời <b>2</b>'], 0, 'tt-moc-ds', [false, true])));")
        self.assertIn('data-moc="0">Câu 1</button>', d)
        self.assertIn('data-moc="1" aria-label="Đi tới tin đã ghim: Trả lời &lt;b&gt;2&lt;/b&gt;"><span class="gm" aria-hidden="true">', d)
        self.assertNotIn("<b>2</b>", d)

    def test_moc_gom_cau_hoi_va_tin_da_ghim(self):
        js = kn_node.doc("app.js")
        self.assertIn("TT.moc = [...document.querySelectorAll('#ds-tin > .tn')].filter(e => e.classList.contains('toi') || ttMocGhim(e));", js)
        self.assertIn("const ttMocGhim = e => e.classList.contains('ai') && !!e.querySelector('[data-ghim-tin][aria-pressed=\"true\"]');", js)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDuongThatT903b(NenGhim):
    """QĐ738 (1): đường + thân do gtDau tạo → máy chủ thật; A29 trên cuộc Đã xóa → 404, 0 dòng ghi."""

    def test_dua_len_dau_duong_that(self):
        ht, ds = self.nhieu_ai(2)
        k = self.khach()
        for a in ds:
            self.assertEqual(k.post("/api/trochuyen/tin/%s/ghim" % a, json={"ghim": True}, headers=H).status_code, 200)
        cu = [x["tin_id"] for x in k.get("/api/trochuyen/%s/ghim" % ht, headers=H).json()["ds"]]
        duoi = cu[-1]
        (d29, t29), (d30, t30) = chay("D.htId = %s; gtDau(%s).then(() => console.log(JSON.stringify(GOI)));" % (json.dumps(ht), json.dumps(duoi)))
        r = k.post("/api" + d29, json=t29, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ghim": True}), r.text)
        self.assertIsNone(t30)
        moi = [x["tin_id"] for x in k.get("/api" + d30, headers=H).json()["ds"]]
        self.assertEqual(moi[0], duoi)                                                    # lên đầu
        self.assertEqual(sorted(moi), sorted(cu))

    def test_a29_cuoc_da_xoa_404_khong_ghi(self):
        ht, _t, a = self.cuoc_ai()
        self.dat(ht, trangthai="daxoa", xoa_luc=None)
        truoc = self.h13()
        r = self.khach().post("/api/trochuyen/tin/%s/ghim" % a, json={"ghim": True}, headers=H)
        self.assertEqual(r.status_code, 404, r.text)
        self.assertEqual(self.h13(), truoc)                                               # 0 dòng ghi
        r = self.khach().post("/api/trochuyen/tin/%s/ghim" % a, json={"len_dau": True}, headers=H)
        self.assertEqual(r.status_code, 404, r.text)
        self.assertEqual(self.h13(), truoc)


if __name__ == "__main__":
    unittest.main()
