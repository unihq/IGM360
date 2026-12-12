"""Bài kiểm 0.12.4 T124-12 (b) – giao diện khung thư mục 03 thẻ Hướng dẫn · Đã học · Tài liệu trên ngăn kho (bản vẽ CDO 155 M9;
QĐ841, QĐ846, QĐ483 chỉ Chủ; CDA 6.37.15 bỏ Repository GitHub) + trường `bonao` của GET /huongdan cho ô Tìm trong Bộ não.
Đọc tệp + đường gọi thật trên dữ liệu tạm; 0 mạng, 0 CLI, 0 npm.
"""
import re
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p7 import NenP7
from kiemthu.ban0110.khung_p19 import CO_NODE, chay

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
H = {"X-IGM360": "1"}


class KiemT12412bMayChu(NenP7):
    # GET /huongdan trả thêm mã bộ não của thư mục (0 cột, 0 đường mới) – giao diện dùng cho ô Tìm trong Bộ não
    def test_huongdan_co_bonao(self):
        c = self.khach("chu")
        r = c.post("/api/nhomtc", json={"ten": "TEST M9"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        tm = r.json()["nhom"]["id"]
        d = c.get(f"/api/nhomtc/{tm}/huongdan").json()
        self.assertEqual(set(d), {"thumuc", "huongdan", "toida", "bonao"})
        self.assertEqual((d["huongdan"], d["toida"], d["bonao"]), ("", 4000, "chung"))


class KiemT12412bGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = (GD / "app.js").read_text(encoding="utf-8")
        cls.app = app
        cls.khoi = app[app.index("const CHU_M9 = {"):app.index("// ---- ngăn (M2–M10)")]
        cls.html = (GD / "index.html").read_text(encoding="utf-8")

    # 03 thẻ; vai khác Chủ không có Đã học và Tìm trong Bộ não (QĐ483)
    def test_the_chi_chu(self):
        self.assertIn("t('hd', 'scroll-text', CHU_M9.hd) + (m9Chu() ? t('dh', 'brain', CHU_M9.dh) : '') + t('tl', 'files', CHU_KHN.K01)", self.khoi)
        self.assertIn("const m9Chu = () => D.vaiTro === 'chu';", self.khoi)
        self.assertIn("ch('tai', 'upload', CHU_M9.tai) + (m9Chu() ? ch('tim', 'search', CHU_M9.timBn) : '') + ch('link', 'link', CHU_M9.link)", self.khoi)
        self.assertNotIn("GitHub", self.khoi)
        self.assertNotIn("Repository", self.khoi)

    # Hướng dẫn: tự lưu sau 0,8 giây ngừng gõ + đẩy ngay khi rời ô / đổi thẻ / đóng ngăn; trần 4.000 ký tự
    def test_tu_luu(self):
        self.assertIn("M9_CHO_LUU = 800", self.khoi)
        self.assertIn("KHN.hdHen = setTimeout(() => m9LuuHd(ma, o.value), M9_CHO_LUU);", self.khoi)
        self.assertIn("document.addEventListener('focusout', ev => { if (ev.target && ev.target.id === 'khn-hd') m9XaHd(); });", self.app)
        self.assertIn("function khnDong() { m9XaHd();", self.app)
        self.assertIn('maxlength="4000"', self.khoi)
        self.assertIn("'/nhomtc/' + encodeURIComponent(ma) + '/huongdan', {huongdan: v}", self.khoi)

    # Ghi chú ≤ 300 ký tự, 04 loại; nút Thêm tắt khi trống
    def test_ghichu(self):
        self.assertIn('maxlength="300"', self.khoi)
        for k in ("suthat", "trithuc", "quyetdinh", "cauhoi"):
            self.assertIn(f"'{k}'", self.khoi)
        self.assertIn("api('/nhomtc/' + encodeURIComponent(ma) + '/dahoc', {loai: c ? c.dataset.khnLoai : 'suthat', noidung: o.value.trim()})", self.khoi)

    # CDO SOAT bcc66c4: nhãn 03 cách thêm qua m9C (cụm "Bộ não" không ngắt – Quychuan dòng 121); mục khóa có nhãn Khóa (T1-05, QĐ848)
    def test_soat_bcc66c4(self):
        self.assertIn("'<span>' + m9C(chu) + '</span></button>';", self.khoi)
        self.assertIn("'Bộ não'", self.khoi[self.khoi.index("const M9_CUM = ["):self.khoi.index("const M9_HIEU")])
        self.assertIn("+ (m.khoa ? '<span class=\"bn-the\">' + bnI('lock', 'var(--phu)', 12) + esc(CHU_BN.khoa) + '</span>' : '')", self.khoi)

    # Dán link: lỗi theo mã máy chủ (QĐ846), câu dưới ô có role=alert, viền --canh
    def test_link_loi(self):
        self.assertIn("if (m === 'link_sai' || m === 'link_noibo') { KHN.linkLoi = m;", self.khoi)
        self.assertIn('role="alert">\' + m9C(CHU_M9[l])', self.khoi)
        self.assertIn(".khn-in.loi{border-color:var(--canh)}", self.html)

    # Tìm trong Bộ não: tệp .md / .txt + thư mục (cách C, CDA 6.37.50), 01 lượt gọi sau khi ngừng gõ, mã bộ não lấy từ máy chủ
    def test_tim_bonao(self):
        self.assertIn("M9_DUOI = /\\.(md|txt)$/i", self.khoi)
        self.assertIn("'/bonao/' + encodeURIComponent(bn) + '/tep/tim?kieu=ten&gan=1&q=' + encodeURIComponent(q)", self.khoi)
        self.assertIn("filter(m => m.thumuc || M9_DUOI.test(m.ten || ''))", self.khoi)
        self.assertIn("tmSo: 'Thư mục · {n} tệp'", self.khoi)
        self.assertIn("const dd = m.duong + (m.thumuc ? '/' : '')", self.khoi)          # "Đã thêm" khớp đường lưu có "/" cuối
        self.assertIn("khnIc(link ? 'link' : tm ? 'folder' : 'file-text'", self.khoi)
        self.assertIn("{loai: 'bonao'", self.khoi)

    # Chữ từ máy chủ / người dùng vào HTML qua esc() (tên tệp, đường, nội dung ghi chú, URL)
    def test_esc(self):
        self.assertIn("'<span>' + esc(c) + '</span></div></div>", self.khoi)
        self.assertIn('value="\' + esc(KHN.linkTen) + \'"', self.khoi)
        self.assertNotRegex(self.khoi, r"\+ (g|x|m)\.(duongdan|noidung|duong|mota|ten) \+")

    # Đã học: menu ⋯ Sửa · Gỡ dùng hộp màn Bộ não (M1) + Hoàn tác; mục đã khóa không có menu (CPO HOI-T12412 (1))
    def test_dahoc_menu(self):
        self.assertIn("(m.khoa ? '' : '<button type=\"button\" class=\"nut-ico khn-ba\" data-khn-ba=\"' + esc(m.ma)", self.khoi)
        self.assertIn("if (KHN.the === 'dh' && !KHN.xem && !KHN.cuMo) { m9MenuDh(nut); return; }", self.app)
        self.assertIn("bnHop('pencil', CHU_BN.suaT,", self.khoi)
        self.assertIn("bnHop('circle-x', CHU_BN.goT,", self.khoi)
        self.assertIn("api('/bonao/' + encodeURIComponent(bn) + '/trithuc/' + k, than)", self.khoi)
        self.assertIn("api('/bonao/' + encodeURIComponent(bn) + '/trithuc/hoantac', {commit})", self.khoi)

    # Mỗi thuộc tính data-khn-* mới có lời bắt bấm
    def test_bat_bam(self):
        for k in ("the", "doiten", "them", "cach", "gan", "link", "ghim", "gogan", "hieu", "ghichu", "loai", "luugc", "dhviec", "dhluu", "dhgo",
                  "dhht"):
            self.assertIn(f"[data-khn-{k}]", self.app)
        for h in ("m9The(d.khnThe)", "m9DoiTen()", "m9Them()", "m9Cach(d.khnCach)", "m9GanBn(d.khnGan, t)", "m9GanLink(t)",
                  "m9Ghim(d.khnGhim)", "m9GoGan(d.khnGogan)", "m9DaHieu()", "m9HopGc()", "m9ChonLoai(t)", "m9LuuGc(t)",
                  "m9HopDh(d.khnDhviec, d.khnId)", "m9DhGhi('sua', d.khnDhluu, t)", "m9DhGhi('go', d.khnDhgo, t)", "m9DhHt(d.khnDhht, t)"):
            self.assertIn(h, self.app)

    # Danh sách: nhóm Đã ghim / Còn lại chỉ khi có tệp ghim; ghi chú cách C (T9-22); thẻ khác không vẽ lại danh sách
    def test_danhsach(self):
        self.assertIn("(ghim.length ? nhom(CHU_M9.nhomGhim) + ghim.map(hang).join('') + (con.length ? nhom(CHU_M9.nhomCon) : '') : '')", self.app)
        self.assertIn("m9C(CHU_M9.ghiChu)", self.app)
        self.assertIn("if (!KHN.xem && !KHN.cuMo && KHN.the === 'tl')", self.app)

    # Vùng thả tệp không trùng lớp thanh kéo ngăn (.khn-keo) – lỗi đã gặp: ngăn hở 42 px đầu ở màn rộng
    def test_vung_tha(self):
        self.assertEqual(re.findall(r"\.khn-keo\{[^}]*\}", self.html), [".khn-keo{display:none}",
                         ".khn-keo{display:block;width:40px;height:4px;border-radius:2px;background:var(--ke);margin:8px auto 0;flex:none}"])
        self.assertIn(".khn-tha{display:flex;flex-direction:column", self.html)
        self.assertIn("closest('#khn .khn-tha')", self.app)
        self.assertNotIn('class="khn-keo" data-khn-nap', self.app)

    # Màn hẹp: vùng chạm ≥ 44 px (bản vẽ CDO 155 M9 khổ 390)
    def test_mb_44(self):
        self.assertIn(".mb .khn-che .chip{flex-direction:row;min-height:44px", self.html)
        self.assertIn(".mb .khn-in,.mb .khn-kqbn .btn,.mb .khn-dhd .btn,.mb .khn-moi .btn,.mb #h-m9gc .chip{height:44px;min-height:44px}", self.html)


class KiemT12412bCotThu(unittest.TestCase):
    """Soát CDO 756176a (quan sát QA T124-06): khổ 768 / 720, cột danh sách tự mở rồi mở ngăn M9 → ngăn bị ép 262 / 214 px.
    Bản vẽ M9 (QĐ842: ngăn 420 / 398 px), QĐ716 (khung bên mở → cột tự thu, cờ trang, không ghi igm360_tc_thu), QĐ678."""

    @classmethod
    def setUpClass(cls):
        cls.app = (GD / "app.js").read_text(encoding="utf-8")

    def test_hop_dong(self):
        a = self.app
        self.assertIn("function khnCot(mo) { if (khnMb()) return; S.thuTam = !!mo || !!XT; veCot(); }", a)
        self.assertIn("if (!g) return; khnCot(true); g.insertAdjacentHTML('beforeend', '<div class=\"khn-lop\"></div>' + k); }", a)
        self.assertIn("KHN.lan++; khnBo(); dongTha(); khnCot(false);", a)
        self.assertIn("if (!thay) { S.thuTam = typeof KHN === 'object' && !!KHN.ma; veCot(); } }", a)

    @unittest.skipUnless(CO_NODE, "máy không có node")
    def test_cot_thu_that(self):
        a = self.app
        ham = a[a.index("function khnCot(mo) {"):]
        ham = ham[:ham.index("\n") + 1]
        kq = chay(
            "const khnMb = () => S.xem === 'mb'; const KHN = {ma: null};\n" + ham
            + "const a = {}; const thu = () => p08.lop.has('thu-cot');\n"
            # 768: .tc hẹp, người dùng tự mở cột → mở ngăn: cột thu, khóa giữ '0'; đóng ngăn: cột mở lại (lựa chọn tự mở còn)
            "KHOI_THU = 600; veCot(); datThu(false, p08); veCot(); a.a = [thu()]; KHN.ma = 'tm1'; khnCot(true); a.a.push(thu(), KHO.igm360_tc_thu);"
            " KHN.ma = null; khnCot(false); a.a.push(thu(), KHO.igm360_tc_thu);\n"
            # Khổ rộng, cột mở: mở ngăn → thu; khung xem cũng mở → đóng ngăn vẫn thu; đóng khung xem khi ngăn còn mở → vẫn thu
            "KHOI_THU = 1118; delete KHO.igm360_tc_thu; veCot(); a.b = [thu()]; KHN.ma = 'tm1'; khnCot(true); a.b.push(thu());"
            " XT = {el: new El('div')}; KHN.ma = null; khnCot(false); a.b.push(thu()); KHN.ma = 'tm1'; khnCot(true); dongXem(); a.b.push(thu());"
            " KHN.ma = null; khnCot(false); a.b.push(thu(), 'igm360_tc_thu' in KHO);\n"
            # Điện thoại: không đụng cờ
            "S.xem = 'mb'; S.thuTam = false; khnCot(true); a.c = S.thuTam;\n"
            "console.log(JSON.stringify(a));")
        self.assertEqual(kq["a"], [False, True, "0", False, "0"])
        self.assertEqual(kq["b"], [False, True, True, True, False, False])
        self.assertFalse(kq["c"])


if __name__ == "__main__":
    unittest.main()
