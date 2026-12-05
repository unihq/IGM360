"""Bài kiểm 0.11.0 P18 T9-03a – PD67 J04 ghim tin, phần giao diện a (khối // <GHIMTIN> app.js + thanh #tc-ghim index.html).

Căn cứ: QĐ557 J04; BV #16 (VE-0110 'thaotac'); CDO 112.Sansang_T903 (06 trạng thái TẠM, số đo 1440 / 1024 / 390); chữ QĐ568 (8), (9),
(10) = CHU_G1; lỗi khác TẠM P14-03 CHU_P14B.loi; QĐ759–QĐ762; QĐ575 (0 vạch mép trái); CPO HOI-T903a-VITRI chọn A (thanh ngoài vùng
cuộn, ngay sau .tc-dau); CDA phiếu 23 mục 70.3 (lật trang có điểm dừng). Máy chủ T9-02: A29, A30, cờ ghim A12.
Chạy hàm vẽ thuần bằng node với `document` giả (SỐ MẪU, không phải dữ liệu thật); phần nối sự kiện kiểm bằng chuỗi.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_maychu import H
from kiemthu.ban0110.test_pd67_ghim_tin import NenGhim


def _lenh(js, dau):
    """01 câu lệnh cấp đầu tệp bắt đầu bằng `dau`: dòng đầu + các dòng thụt vào sau nó (+ dòng đóng `}` / `};`)."""
    i = js.index("\n" + dau) + 1
    dong = js[i:].split("\n")
    ra = [dong[0]]
    for d in dong[1:]:
        if d[:1] in (" ", "\t", "."):
            ra.append(d)
            continue
        if d.startswith("}"):
            ra.append(d)
        break
    return "\n".join(ra) + "\n"


def khoi(js):
    i = js.index("// <GHIMTIN>")
    return js[i:js.index("// </GHIMTIN>", i) + len("// </GHIMTIN>")]


def chay(ma_sau, js=None):
    js = js if js is not None else kn_node.doc("app.js")
    nap = ("const THANH = {hidden: true, innerHTML: '', style: {setProperty(k, v) { this[k] = v; }}};\n"
           "const DAU = {getBoundingClientRect: () => ({height: 65})};\n"
           "const document = {addEventListener() {}, querySelector(s) { return s === '#tc-ghim' ? THANH : s === '#p08 .tc-dau' ? DAU : null; },"
           " createElement() { return {}; }, body: {}};\n"
           "const BAO = []; const bao = (t, l) => BAO.push([t, l]); let GOI = []; const api = async (u, b) => { GOI.push([u, b]); return {ds: []}; };\n"
           "const D = {htId: 'h1', tin: []}, P14 = {tinCu: false}, P14_TIN = 30, CSS = {escape: s => s};\n"
           + kn_node.doc("icon.js") + "\n" + kn_node.dau_app(js)
           + _lenh(js, "const svgLucide") + _lenh(js, "ICON.ellipsis") + _lenh(js, "ICON['pin-off']")
           + _lenh(js, "const CHU_G1") + _lenh(js, "const CHU_P14B") + _lenh(js, "const ttMdChu") + khoi(js) + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(nap, encoding="utf-8")
        r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


AI = {"id": "t1", "vai": "ai", "noidung": "Doanh thu tuần này tăng 12%"}


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemNutGhim(unittest.TestCase):
    def test_nut_chi_o_tin_ai_co_chu(self):
        d = chay("console.log(JSON.stringify([gtNut(%s), gtNut({id:'t2',vai:'nguoi',noidung:'Hỏi'}), gtNut({id:'t3',vai:'ai',noidung:'  '}),"
                 " gtNut(null)]));" % json.dumps(AI, ensure_ascii=False))
        self.assertIn('data-ghim-tin="t1"', d[0])
        self.assertEqual(d[1:], ["", "", ""])                                        # M3 = B: chỉ tin AI đã lưu, có chữ

    def test_nut_chua_ghim_va_da_ghim(self):
        d = chay("console.log(JSON.stringify([gtNut(%s), gtNut(Object.assign({}, %s, {ghim: true}))]));"
                 % (json.dumps(AI, ensure_ascii=False), json.dumps(AI, ensure_ascii=False)))
        self.assertIn('aria-label="Ghim tin"', d[0])                                  # QĐ568 (8)
        self.assertIn('aria-pressed="false"', d[0])
        self.assertIn("lucide-pin\"", d[0])
        self.assertIn('aria-label="Bỏ ghim"', d[1])                                   # QĐ568 (9) [6]
        self.assertIn('aria-pressed="true"', d[1])
        self.assertIn("lucide-pin-off", d[1])                                         # QĐ571 (3)
        self.assertIn("color:var(--xanh-chu)", d[1])
        for x in d:
            self.assertIn("nut-ico nho tt-nut gt-nut", x)                             # cùng cỡ nút Trích dẫn 28 (điện thoại 44)

    def test_cuoc_da_xoa_khong_ghim(self):
        # CPO T903a-SUA (QĐ727 (1)): cuộc trong mục Đã xóa chỉ đọc → không nút "Ghim tin" / "Bỏ ghim", thanh không có ⋯ (menu chỉ "Bỏ ghim")
        d = chay("GT.xoa = true; const n = [gtNut(%s), gtNut(Object.assign({}, %s, {ghim: true}))]; GT.ds = [{tin_id: 't1', chu: 'A'}]; GT.ht = 'h1'; gtVe();"
                 " console.log(JSON.stringify([n, THANH.innerHTML, THANH.hidden]));" % (json.dumps(AI, ensure_ascii=False), json.dumps(AI, ensure_ascii=False)))
        self.assertEqual(d[0], ["", ""])
        self.assertNotIn("data-ghim-ba", d[1])
        self.assertNotIn("data-ghim-bo", d[1])
        self.assertIn('data-ghim-di="t1"', d[1])                                      # vẫn xem / nhảy tới tin đã ghim
        self.assertFalse(d[2])
        js = kn_node.doc("app.js")
        m = js[js.index("async function moHt(id) {"):]
        self.assertLess(m.index("if (typeof GT === 'object') GT.xoa = d.trangthai === 'daxoa';"), m.index("veTin(d.tinnhan)"))   # đặt cờ trước khi vẽ tin
        self.assertIn("if (!id) { GT.ds = []; GT.ht = null; GT.xoa = false; gtVe(); return; }", js)                          # cuộc mới bỏ cờ

    def test_nhay_toi_cho_tai_tin_cu(self):
        # CDA N1: đang tải tin cũ (P14.dangTin – p14TinCu trả ngay) → chờ, không đếm 20 vòng trống rồi báo nhầm (9)
        d = chay("let thuc = 0, trong = 0; P14.tinCu = true; P14.dangTin = true; setTimeout(() => { P14.dangTin = false; }, 120);"
                 " async function p14TinCu(n) { if (P14.dangTin) { trong++; return; } thuc++; P14.tinCu = false; }"
                 " gtDi('t9').then(() => console.log(JSON.stringify([thuc, trong, BAO])));")
        self.assertEqual(d[:2], [1, 0])
        self.assertEqual(d[2], [["Tin này không còn trong lịch sử đã lưu", "thongtin"]])

    def test_ma_tin_qua_esc(self):
        d = chay("console.log(JSON.stringify(gtNut({id:'a\"><b>', vai:'ai', noidung:'x'})));")
        self.assertNotIn('"><b>', d)
        self.assertIn("&quot;&gt;&lt;b&gt;", d)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemThanhGhim(unittest.TestCase):
    def ve(self, ds, ht="h1", mat=None):
        return chay("GT.ds = %s; GT.ht = %s; GT.mat = %s; gtVe(); console.log(JSON.stringify(THANH));"
                    % (json.dumps(ds, ensure_ascii=False), json.dumps(ht), json.dumps(mat)))

    def test_khong_ghim_an_thanh(self):
        b = self.ve([])
        self.assertTrue(b["hidden"])
        self.assertEqual(b["innerHTML"], "")

    def test_cuoc_khac_an_thanh(self):
        self.assertTrue(self.ve([{"tin_id": "t1", "chu": "A"}], ht="h9")["hidden"])   # kết quả của cuộc cũ không vẽ

    def test_mot_ghim(self):
        b = self.ve([{"tin_id": "t1", "chu": "**Doanh thu** tuần\nnày tăng"}])
        h = b["innerHTML"]
        self.assertFalse(b["hidden"])
        self.assertIn("<b>Tin nhắn</b>", h)                                           # M1
        self.assertIn('>Doanh thu tuần này tăng</button>', h)                        # chữ thường 01 dòng
        self.assertIn('aria-label="Đi tới tin đã ghim: Doanh thu tuần này tăng"', h)
        self.assertNotIn("gt-them", h)                                                # 01 ghim: không có "+{n} ghim"
        self.assertEqual(b["style"].get("--tc-ghim-tren"), "121px")                   # 56 + cao .tc-dau

    def test_nhieu_ghim_nut_mo_danh_sach(self):
        h = self.ve([{"tin_id": "t%d" % i, "chu": "Tin %d" % i} for i in range(3)])["innerHTML"]
        self.assertIn('<button type="button" class="gt-them" aria-expanded="false" data-ghim-ds>+02 ghim', h)   # QĐ760: T9-03b là nút (CPO HOI-T903b (1))
        self.assertNotIn('<span class="gt-them">', h)                               # CPO HOI-T903b (1): hết dạng chữ của T9-03a
        self.assertIn('data-ghim-di="t0"', h)                                         # ghim mới nhất (A30 xếp mới trước)

    def test_menu_chi_bo_ghim(self):
        h = self.ve([{"tin_id": "t1", "chu": "A"}])["innerHTML"]
        self.assertIn('aria-label="Tùy chọn ghim"', h)
        self.assertIn('aria-haspopup="menu" aria-expanded="false" data-ghim-ba', h)
        m = h[h.index('<div class="tcm-menu gt-menu"'):]
        self.assertIn('role="menu"', m)
        self.assertIn(" hidden>", m)
        self.assertEqual(m.count('role="menuitem"'), 1)                               # ghim đầu: chỉ "Bỏ ghim"
        self.assertIn('data-ghim-bo="t1"', m)
        self.assertIn("<span>Bỏ ghim</span>", m)
        self.assertIn("color:var(--chu)", m)                                          # QĐ761 màu chữ thường

    def test_tin_mat(self):
        h = self.ve([{"tin_id": "t1", "chu": "A"}], mat="t1")["innerHTML"]
        self.assertIn('class="gt-chu mat"', h)

    def test_chu_ghim_qua_esc(self):
        h = self.ve([{"tin_id": "t1", "chu": "<img src=x onerror=1>"}])["innerHTML"]
        self.assertNotIn("<img", h)


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemLoiGhim(unittest.TestCase):
    def loi(self, e, bo=False):
        return chay("gtLoi(%s, %s); setTimeout(() => console.log(JSON.stringify(BAO)), 0);" % (json.dumps(e), json.dumps(bo)))

    def test_tran_100(self):
        d = self.loi({"status": 409, "ma": "ghim_day"})
        g = chay("console.log(JSON.stringify(CHU_G1['10'][0]));")
        self.assertEqual(d, [[g, "loi"]])                                             # QĐ568 (10)

    def test_tin_khong_con(self):
        self.assertEqual(self.loi({"status": 404}), [["Tin này không còn trong lịch sử đã lưu", "thongtin"]])   # QĐ568 (9) [8]

    def test_loi_khac_tam_p14(self):
        self.assertEqual(self.loi({"status": 500}), [["Chưa làm được: ghim tin. Thử lại sau ít phút.", "loi"]])
        self.assertEqual(self.loi({"status": 0}, True), [["Chưa làm được: bỏ ghim. Thử lại sau ít phút.", "loi"]])
        self.assertEqual(self.loi({"status": 409, "ma": "chi_tra_loi"}), [["Chưa làm được: ghim tin. Thử lại sau ít phút.", "loi"]])

    def test_het_phien_khong_bao(self):
        self.assertEqual(self.loi({"status": 401}), [])

    def test_ghim_goi_a29_roi_a30(self):
        d = chay("D.tin = [%s]; gtGhim('t1', true).then(() => console.log(JSON.stringify(GOI)));" % json.dumps(AI, ensure_ascii=False))
        self.assertEqual(d, [["/trochuyen/tin/t1/ghim", {"ghim": True}], ["/trochuyen/h1/ghim", None]])


class KiemNoiSuKien(unittest.TestCase):
    def setUp(self):
        self.js = kn_node.doc("app.js")
        self.k = khoi(self.js)
        self.h = kn_node.doc("index.html")

    def test_khong_luu_trinh_duyet_khong_ma_mau(self):
        ma = re.sub(r"//[^\n]*", "", self.k)                                          # bỏ dòng chú thích
        self.assertNotIn("localStorage", ma)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", ma))

    def test_nap_ghim_khi_mo_cuoc_va_cuoc_moi(self):
        self.assertIn("if (typeof gtNap === 'function') gtNap();   // 0.11.0 T9-03a", self.js[self.js.index('async function moHt(id) {'):][:4000])   # moHt
        self.assertIn("veDsHt(); if (typeof gtNap === 'function') gtNap(); $('#tc-o').focus(); }", self.js)   # tcMoi (sau D.htId = null)

    def test_bam_nut_va_thanh(self):
        for s in ("if (d.ghimTin) {", "if (d.ghimDi) { await gtDi(d.ghimDi); return; }",
                  "if ('ghimBa' in d) { gtMenu(t.getAttribute('aria-expanded') !== 'true'); return; }",
                  "if (d.ghimBo) { gtMenu(false); await gtGhim(d.ghimBo, false); return; }"):
            self.assertIn(s, self.js)

    def test_nhay_02_giay_va_lat_trang_co_diem_dung(self):
        self.assertIn("e.classList.add('nhay2');", self.k)
        self.assertIn("setTimeout(() => e.classList.remove('nhay2'), 2000);", self.k)                    # M2
        self.assertIn("GT_LAT_TOI_DA = 20", self.k)                                                         # CDA 70.3
        self.assertIn("await p14TinCu(200)", self.k)
        self.assertIn("async function p14TinCu(gioihan) {", self.js)
        self.assertIn("'&gioihan=' + (gioihan || P14_TIN)", self.js)                                       # PD48 giữ 30 / lần
        self.assertIn(".tn.nhay2>.tn-noi{animation:tt-nhay 2s ease-out}", self.h)
        self.assertIn(".tn.nhay>.tn-noi{animation:tt-nhay 1.2s ease-out}", self.h)                         # nháy khác giữ 1,2 giây
        self.assertLess(self.h.index(".tn.nhay2>"), self.h.index("/* 0.9.0 – phông nền Mẫu 1"))             # ban090: khối 0.9.0 trở đi cấm chuyển động

    def test_esc_dong_menu_pha_bat(self):
        self.assertIn("ev.preventDefault(); ev.stopImmediatePropagation(); gtMenu(false);", self.k)
        self.assertIn("}, true);", self.k)

    def test_thanh_ngay_sau_dau_man(self):
        self.assertIn('<div class="tc-dau"><b class="f1 nw" id="tc-tieude">Trò chuyện mới</b></div>\n'
                      '        <div class="tc-ghim" id="tc-ghim" hidden></div>\n        <div class="tc-than">', self.h)
        self.assertIn("grid-template-rows:auto auto minmax(0,1fr) auto}", self.h)
        self.assertIn("#p08.xt-chia .tc-giua>.tc-ghim{grid-column:1;grid-row:2}", self.h)
        self.assertIn("#p08.xt-chia .tc-giua>.tc-than{grid-column:1;grid-row:3}", self.h)
        self.assertIn("#p08.xt-chia .tc-giua>.xt-khung{grid-column:3;grid-row:1/5}", self.h)

    def test_css_thanh(self):
        i = self.h.index("/* 0.11.0 P18 T9-03a")
        c = self.h[i:self.h.index("/* het T9-03a */", i)]
        self.assertIsNone(re.search(r"border-left|#[0-9a-fA-F]{3,8}\b", c))                               # QĐ575, 0 mã màu
        self.assertEqual(set(re.findall(r"font-size:(\d+)px", c)), {"12", "13"})
        self.assertIn("#app:not(.mb) #p08 .tc-ghim{margin:24px var(--gt-phai) 0 var(--gt-trai)}", c)          # ngang theo cột tin, cách đầu màn 24
        goc = self.h[self.h.index(":root{"):self.h.index("}", self.h.index(":root{"))]                        # ban0100 test_hemau: biến phải khai ở :root
        self.assertIn("--tc-ghim-tren:121px;--gt-trai:max(24px,calc((100% - 860px)/2));--gt-phai:max(24px,calc((100% - 860px)/2))", goc)
        self.assertIn("b.style.setProperty('--gt-trai', Math.max(0, a.left - c.left) + 'px');", self.js)   # mép #ds-tin thật
        self.assertIn("new ResizeObserver(() => { if (GT.ds.length) gtDatTren(); }).observe(dsTin);", self.js)
        self.assertIn(".mb #p08 .tc-ghim{position:sticky;top:var(--tc-ghim-tren)", c)
        self.assertIn(".mb .tc-ghim .gt-ba{width:44px;height:44px}", c)
        self.assertIn(".tc-ghim .gt-chu{flex:1;min-width:0;height:28px;line-height:28px;", c)                              # bộ đo chung G-NUT ≥ 24
        self.assertIn(".mb .tc-ghim .gt-chu{height:44px;line-height:44px}", c)                                              # điện thoại ≥ 44

    def test_tua_lai_nap_lai_ghim(self):
        self.assertIn("if (D.htId) await moHt(D.htId);", self.js)                                         # tdTua → moHt → gtNap


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDuongThat(NenGhim):
    """Hợp đồng 02 đầu A29 → A30 (QĐ738 (1)): đường + thân do gtGhim tạo → máy chủ thật → 200 {ghim}; A30 thật → gtVe vẽ đúng tin."""

    def test_a29_a30_giao_dien_that(self):
        ht, _t, a = self.cuoc_ai()
        goi = chay("D.htId = %s; D.tin = [{id: %s, vai: 'ai', noidung: 'Trả lời'}]; gtGhim(%s, true).then(() => console.log(JSON.stringify(GOI)));"
                   % (json.dumps(ht), json.dumps(a), json.dumps(a)))
        (d29, t29), (d30, t30) = goi
        self.assertIsNone(t30)
        k = self.khach()
        r = k.post("/api" + d29, json=t29, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ghim": True}), r.text)
        r = k.get("/api" + d30, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        ds = r.json()["ds"]
        self.assertEqual([x["tin_id"] for x in ds], [a])
        b = chay("D.htId = %s; GT.ds = %s; GT.ht = D.htId; gtVe(); console.log(JSON.stringify(THANH));"
                 % (json.dumps(ht), json.dumps(ds, ensure_ascii=False)))
        self.assertIn('data-ghim-di="%s"' % a, b["innerHTML"])
        self.assertIn(">Trả lời</button>", b["innerHTML"])


if __name__ == "__main__":
    unittest.main()
