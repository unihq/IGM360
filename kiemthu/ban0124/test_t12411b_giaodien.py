"""Bài kiểm 0.12.4 T124-11 (b), T124-13 (b) – giao diện Bộ não › Tự học (bản vẽ CDO 155 M8; QĐ837, QĐ838, QĐ844–QĐ846, QĐ483):
02 thẻ Tệp tin · Tự học, 04 ô số, nút hoàn tác lần học gần nhất (T8-15, T8-29, T8-30), 02 khối 05 dòng + Xem thêm,
khối báo nhóm bị bỏ qua (Nhờ AI xử lý · Học lại), tin chuông hoc_boqua mở Tự học. Đọc tệp; 0 mạng, 0 CLI, 0 npm.
"""
import re
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


class KiemT12411bGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = (GD / "app.js").read_text(encoding="utf-8")
        cls.app = app
        cls.khoi = app[app.index("const CHU_HOC = {"):app.index("async function hocNhoAi()")]
        cls.nho = app[app.index("async function hocNhoAi()"):app.index("if (typeof document !== 'undefined' && document.addEventListener) {\n  document.addEventListener('click', async ev => {\n    const cam")]
        cls.html = (GD / "index.html").read_text(encoding="utf-8")

    # 02 thẻ; thẻ Bộ não tự giữ trạng thái "on" (hàm ve() chỉ đổi thẻ có data-tab)
    def test_the(self):
        self.assertIn("return t('tep', 'folder-tree', CHU_BN.tep) + t('hoc', 'history', CHU_HOC.the);", self.khoi)
        self.assertIn("$$('.tab:not([data-bn-the])').forEach(e => e.classList.toggle('on', e.dataset.tab === S.tab));", self.app)
        self.assertIn("if (BN.the === 'hoc') { bnVe(); return napHoc(); }", self.app)
        self.assertIn("bnApi('/hoc'), bnApi('/hoc/boqua')", self.khoi)

    # 04 ô số theo thứ tự bản vẽ; số thiếu (lượt AI không có khóa) hiện "–", không bịa 0
    def test_bon_o(self):
        self.assertIn("o('brain', CHU_HOC.m1, s.muc) + o('history', CHU_HOC.m2, s.me_hom_nay) + o('list-checks', CHU_HOC.m3, s.lan_ghi) + o('sparkles', CHU_HOC.m4, s.luot_ai)", self.khoi)
        self.assertIn("const hocSo = n => Number.isInteger(n) ? soVN(n) : '–';", self.khoi)

    # Nút hoàn tác: tắt khi không có mẻ hoặc đang học (T8-09); 409 da_doi → T8-29 loại lỗi, dang_hoc → T8-30 loại thông tin (QĐ667)
    def test_hoan_tac(self):
        self.assertIn("data-bn-hthoc' + (co && !dang ? '' : ' disabled')", self.khoi)
        self.assertIn("bnApi('/hoc/hoantac', {tep})", self.khoi)
        self.assertIn("ma === 'da_doi') bao(hocN(cau(CHU_HOC.daDoi)), 'loi')", self.khoi)
        self.assertIn("ma === 'dang_hoc') bao(hocN(cau(CHU_HOC.dangChan)), 'thongtin')", self.khoi)
        self.assertNotIn("MAU_BAO.", self.khoi)
        self.assertIn("bao(hocN(bnD(CHU_HOC.daUndo, {'giờ': gio(r.luc)})), 'xong')", self.khoi)

    # 02 khối: 05 dòng + Xem thêm; trống thì câu T8-14
    def test_hai_khoi(self):
        self.assertIn("const HOC_HIEN = 5;", self.khoi)
        self.assertIn("ds.length > HOC_HIEN && !het", self.khoi)
        self.assertIn("rongGs: 'Chưa có lần học nào.', rongNk: 'Chưa có nhật ký học.'", self.khoi)

    # H5: tóm tắt do AI viết không đưa lên trang; mọi chữ động đi qua esc() / cum()
    def test_khong_tom_tat(self):
        self.assertNotIn("tom_tat", self.khoi)
        self.assertNotIn("innerHTML = x.", self.khoi)
        for m in re.findall(r"\+ x\.(\w+)", self.khoi):
            self.fail("chữ động chưa esc: x." + m)

    # 05 loại lần ghi sổ T8-31…T8-35 (CDO HOI-T12411-2); thư mục đã xóa / loại lạ → câu TẠM; tên thư mục qua cum() (esc)
    def test_loai_ghi(self):
        for k, c in (("uutien", "uuTien"), ("bo_uutien", "boUuTien"), ("khoa", "khoa"), ("mo_khoa", "moKhoa"), ("hoantac_tt", "htTt"),
                     ("het_nguon", "hetNguon")):
            self.assertIn(f"x.loai === '{k}' ? CHU_HOC.{c}", self.khoi)
        self.assertIn("x.loai === 'ghichu' ? (x.thumuc_ten ? bnD(CHU_HOC.ghiChu, {'tên': x.thumuc_ten}) : CHU_HOC.ghiChuXoa)", self.khoi)
        self.assertIn("x.loai === 'hoantac_me' && x.gio_me ? bnD(CHU_HOC.htMe, {'giờ': gio(x.gio_me)}) : CHU_HOC.khac;", self.khoi)
        self.assertIn("'<div class=\"bn-dg\">' + bnI('list-checks', 'var(--phu)', 16) + '<div class=\"bn-ct\"><div>' + cum(hocN(c)) + '</div>", self.khoi)

    # Chữ gửi người dùng không có "anh" (QĐ T8 dùng {Gọi}); {Gọi} đi qua xh
    def test_khong_anh(self):
        for c in re.findall(r"'([^']*)'", self.khoi):
            self.assertIsNone(re.search(r"(?<![\wÀ-ỹ])anh(?![\wÀ-ỹ])", c), c)
        for d in self.khoi.splitlines():
            if "{Gọi}" in d:
                self.assertIn("(typeof xh === 'function' ? xh : String)", d)

    # T124-13: Nhờ AI xử lý mở Trò chuyện mới, điền sẵn T8-25, người dùng tự gửi; tin đầu cuộc mới kèm {bonao, tep}
    def test_nho_ai(self):
        self.assertIn("D.nhoAi = {bonao: BN.ma, tep: ds.map(g => g.tep)};", self.nho)
        self.assertNotIn("api('/trochuyen'", self.nho)
        self.assertIn("if (duong === '/trochuyen' && than && typeof D === 'object' && D.nhoAi) { if (!than.hoithoai_id) than = {...than, hoc_boqua: D.nhoAi}; D.nhoAi = null; }", self.app)
        self.assertIn("nhoCau: 'Mẻ học bộ não bỏ qua {n} sự việc ({m} nhóm) sau 03 lần học hỏng. Nhờ AI xem nguyên nhân và cách xử lý.'", self.khoi)
        self.assertIn("bnApi('/hoc/hoclai', {})", self.khoi)

    # Tin chuông hoc_boqua (di "bonao", cuon "bn-boqua") → Bộ não › Tự học, cuộn tới khối báo
    def test_chuong(self):
        self.assertIn("else if (d.di === 'bonao') { tbDoc(d.tbid); dongTha(); if (typeof napHoc === 'function' && $('#pbn')) { S.trang = 'bn'; BN.the = 'hoc'; BN.cuon = d.cuon || null;", self.app)
        self.assertIn('id="bn-boqua"', self.khoi)

    # CSS: khối báo viền --vien-xem, 0 vạch mép trái (QĐ575); 02 khối cao bằng nhau (QĐ678); điện thoại nút ≥ 44 px
    def test_css(self):
        k = self.html[self.html.index("/* 0.12.4 T124-11, T124-13 Bo nao > Tu hoc"):self.html.index("</style>", self.html.index("/* 0.12.4 T124-11, T124-13 Bo nao > Tu hoc"))]
        self.assertNotIn("border-left", k)
        self.assertIn(".bn-bq{border:1px solid var(--vien-xem)", k)
        self.assertIn(".bn-2k{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:stretch}", k)
        self.assertIn(".mb .bn-nut .btn{flex:1;min-height:44px}", k)
        self.assertIn(".mb #bn-the .tab{flex:1;justify-content:center;min-height:44px}", k)

    # CDO SOAT 233fbef (Quychuan dòng 121): cụm không ngắt dòng trong chữ trang và hộp báo
    def test_cum_khong_ngat(self):
        self.assertIn("const HOC_CUM = ['mẻ học', 'Mẻ học', 'Tệp tin', 'học lại', 'học hỏng'];", self.khoi)
        self.assertIn("const hocN = s => HOC_CUM.reduce((a, c) => a.split(c).join(c.replace(/ /g, NB)), String(s));", self.khoi)
        for d in self.khoi.splitlines():
            if "bao(" in d and "CHU_HOC." in d:
                self.assertIn("bao(hocN(", d)
        self.assertEqual(self.khoi.count("cum(hocN("), 4)

    # data-bn-* mới đều có trong bộ chọn bấm
    def test_bo_chon(self):
        for a in ("the", "hthoc", "hoclai", "nhoai", "xt"):
            self.assertIn(f"[data-bn-{a}]", self.app)


if __name__ == "__main__":
    unittest.main()
