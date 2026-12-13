"""Bài kiểm 0.12.4 T124-05 (b) – giao diện màn Bộ não › Tệp tin (bản vẽ CDO 155 M1–M3, QĐ842; QĐ483 chỉ Chủ; QĐ839 ô lý do
không bắt buộc): khối <BONAO> trong app.js + kiểu trong index.html. Đọc tệp, 0 mạng, 0 npm.
"""
import re
import unittest
from pathlib import Path

from maychu.hethong.mohinh import sotrithuc
from maychu.dulieu import trithuc

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


class KiemT12405b(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = (GD / "app.js").read_text(encoding="utf-8")
        cls.khoi = app[app.index("// <BONAO>"):app.index("// </BONAO>")]
        cls.app = app
        cls.html = (GD / "index.html").read_text(encoding="utf-8")

    # Lối vào chỉ Chủ (QĐ483, CDA S7): vai khác gỡ mục, gỡ trang; 403 → ẩn lối vào
    def test_chi_chu(self):
        self.assertIn("const chu = D.vaiTro === 'chu';", self.khoi)
        self.assertIn("if (!chu) { const p = $('#pbn'); if (p) p.remove();", self.khoi)
        self.assertIn("if (e && e.status === 403) { D.vaiTro = null; bnLoiVao(); return; }", self.khoi)
        self.assertIn("if (typeof bnLoiVao === 'function') bnLoiVao();", self.app)
        self.assertIn("if (d.trang === 'bn') napBn();", self.app)

    # Chữ từ tệp / máy chủ luôn qua esc() (CDA: dòng tệp có <script>)
    def test_thoat_html(self):
        for x in ("esc(m.noidung)", "esc(x.chu)", "esc(x.ten)", "esc(m.noidung) + '</textarea>"):
            self.assertIn(x, self.khoi)
        self.assertNotRegex(self.khoi, r"\+ m\.noidung|\+ x\.chu\b|'>' \+ x\.ten\b|\+ x\.ten \+ '<")

    # Trần ô nhập trùng máy chủ; ô lý do để trống thì gửi null (QĐ839)
    def test_tran(self):
        self.assertIn(f"lydo: {sotrithuc.TRAN_LYDO}, noidung: {trithuc.TRAN_NOIDUNG}", self.khoi)
        self.assertIn("o && o.value.trim() ? o.value.trim() : null", self.khoi)

    # Đường gọi đúng 05 đường máy chủ sổ tri thức + cây tệp chỉ đọc (T124-05 không ghi cây – ghi là T124-09)
    def test_duong_goi(self):
        goi = set(re.findall(r"bnApi\('(/[a-z/]+)", self.khoi)) | set(re.findall(r"bnGhi\('([a-z]+)'", self.khoi))
        self.assertEqual(goi, {"/tep/ghim", "/tep", "/tep/doc", "/tep/tim", "/trithuc", "/trithuc/", "/trithuc/hoantac", "luongui", "sua", "go", "khoa",
                               "/tep/tao", "/tep/doiten", "/tep/xoa", "/tep/hoantac", "/tep/nen",   # T124-09 M7: tạo, đổi tên, xóa, hoàn tác, tải
                               "/hoc", "/hoc/boqua", "/hoc/hoantac", "/hoc/hoclai"})   # T124-11, T124-13 Tự học (QĐ837, QĐ838, QĐ844; CPO DEM-T12411 (2))
        self.assertNotRegex(self.khoi, r"bnApi\('/tep/ghi'")   # sửa chữ tệp: chưa có trong bản vẽ M7

    # Chữ TẠM đúng Danh sách chữ 0.12.4 (T1-01, T1-11, T2-01, T7-09)
    def test_chu_tam(self):
        for c in ("Điều AI tự học từ trò chuyện, tài liệu kho · {gọi} xem, sửa, gỡ được", "AI không dùng mục này nữa. {Gọi} hoàn tác được ngay sau khi gỡ.",
                  "Lý do (không bắt buộc)", "Phần mềm tự quản lý tệp này, không sửa, không xóa được.",
                  "Trích lời trò chuyện ngày {ngày}: “{trích}”", "locTen: 'Tên', locNd: 'Nội dung'", "Không có tệp nào chứa \"{q}\".", "tim: 'Tìm tệp…'",
                  "moKhoa: 'Mở khóa', daKhoa: 'Đã khóa mục tri thức.', daMoKhoa: 'Đã mở khóa mục tri thức.'",
                  "xemT: 'Mục tri thức'", "chuaHetT: 'Chưa tìm hết'",   # T1-30, T1-31 TẠM (CDO cột A)
                  "Bộ não nhiều tệp nên mới tìm được một phần. {Gọi} thêm từ khóa để thu\\u00a0hẹp."):
            self.assertIn(c, self.khoi)

    # Tên bộ não lấy từ máy chủ (CPO 11/12 điểm 3 – không chữ cố định); tìm qua máy chủ, đoạn khớp qua esc() rồi mới in đậm
    def test_ten_va_tim(self):
        self.assertIn("BN.ten = so.ten_bonao || BN.ma", self.khoi)
        self.assertNotIn("'Bộ não chung'", self.khoi)
        self.assertIn("return esc(s.slice(0, i)) + '<b>' + esc(s.slice(i, i + q.length)) + '</b>' + esc(s.slice(i + q.length));", self.khoi)
        self.assertIn("'&kieu=' + BN.kieu", self.khoi)
        self.assertIn("esc(bnD(CHU_BN.trich, {'ngày': ngay(n.ngay), 'trích': n.trich}))", self.khoi)
        self.assertIn("muc(m.khoa ? 'lock-open' : 'lock', m.khoa ? CHU_BN.moKhoa : CHU_BN.khoa, 'khoa')", self.khoi)   # QĐ849 icon lock-open

    # CDO soát ae4e150 (S1–S5): nguồn người dùng ghi (T9-09) · khổ hẹp đo trước khi mở sổ · Luôn gửi không tắt (da_du → T1-24) ·
    # bong bóng T7-09 khi bấm / rê ổ khóa · nhãn Khóa trước, Luôn gửi không icon; câu báo lỗi T1-18…T1-25 (CDO cột A, TẠM)
    def test_soat_cdo(self):
        self.assertIn("n.loai === 'nguoidung' ? CHU_BN.nguoiGhi() : ''", self.khoi)
        self.assertIn("bnHep();   // CDO S2", self.khoi)
        self.assertNotIn("duGui", self.khoi)
        self.assertIn("data-bn-cam", self.khoi)
        self.assertNotIn("title=\"' + esc(CHU_BN.cam)", self.khoi)
        self.assertLess(self.khoi.index("if (m.khoa) t.push"), self.khoi.index("if (m.luongui) t.push"))
        self.assertIn("if (m.luongui) t.push('<span class=\"bn-the\">' + esc(CHU_BN.luonGui) + '</span>');", self.khoi)
        for c in ("Đã đủ 03 mục ưu tiên. {Gọi} bỏ ưu tiên 01 mục khác trước.", "Mục này đang khóa nên không sửa, không gỡ được. {Gọi} mở khóa trước.",
                  "Không hoàn tác được vì sổ đã có thay đổi mới hơn. {Gọi} sửa hoặc gỡ mục trực tiếp."):
            self.assertIn(c, self.khoi)
        self.assertIn(".bn-pop{position:fixed", self.html)

    # QĐ850 (anh 00:04): chữ dấu @luongui trên giao diện = "Ưu tiên" / "Bỏ ưu tiên"; không còn "luôn gửi" ở chữ hiện
    def test_qd850(self):
        for c in ("luonGui: 'Ưu tiên'", "thoiGui: 'Bỏ ưu tiên'", "daBat: 'Đã ưu tiên.', daTat: 'Đã bỏ ưu tiên.'"):
            self.assertIn(c, self.khoi)
        chu = re.findall(r"'([^'\n]*)'", "\n".join(d for d in self.khoi.splitlines() if not d.lstrip().startswith("//")))
        self.assertFalse([c for c in chu if "luôn gửi" in c.lower()])

    # S8 (CPO chọn B, QĐ842 bản vẽ VB_menu_tm, VB_teptin): nhóm TRÒ CHUYỆN đếm cả Bộ não → hiện tiêu đề; mở trang / nhóm khác không gập TRÒ CHUYỆN;
    # T1-31 "Chưa tìm hết" đứng đầu danh sách kết quả (CPO đồng ý CDO KD-0124-TL)
    def test_s8_nhom_tro_chuyen(self):
        import json, subprocess
        goc = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js"
        app = goc.read_text(encoding="utf-8"); ma = app[app.index("// <NHOM>"):app.index("// </NHOM>")]
        self.assertIn("so: g.ds.querySelectorAll(':scope > .muc').length,", ma)
        dau = "const esc = x => String(x), $ = () => null, ICON = {}, S = {trang: '03'};\nfunction veNhom() {}\n"
        cau = ("(() => { const kq = []; NHOM.mo = new Set(['TRÒ CHUYỆN']); batNhom('NĂNG LỰC'); kq.push([...NHOM.mo]);"
               " batNhom('KẾT NỐI'); kq.push([...NHOM.mo]); batNhom('TRÒ CHUYỆN'); kq.push([...NHOM.mo]); batNhom('NĂNG LỰC'); kq.push([...NHOM.mo]); return kq; })()")
        ra = subprocess.run(["node", "-e", dau + ma.replace("function veNhom()", "function veNhomCu()") + "\nconsole.log(JSON.stringify(" + cau + "));"],
                            capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(ra.returncode, 0, ra.stderr)
        self.assertEqual(json.loads(ra.stdout), [["TRÒ CHUYỆN", "NĂNG LỰC"], ["TRÒ CHUYỆN", "KẾT NỐI"], ["KẾT NỐI"], ["NĂNG LỰC"]])
        self.assertIn("  if (giu) NHOM.mo.add(NHOM_GIU);", ma)
        i = self.khoi.index("  if (q) ds = (BN.kq !== null && BN.con ? '<div class=\"bn-chuahet\""); j = self.khoi.index("BN.kq.map(bnKq)")
        self.assertLess(i, j)

    # S8 cách C (QĐ678, QĐ682, QĐ842): bài M06 chấm thẳng hàng màn 08; thiếu số đo tiêu đề nhóm thì CHƯA ĐẠT (CPO 12/12)
    def test_s8_m06_cham(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "giaodien"))
        import maythu_ci as m
        H = lambda top, cao: {"hop": [8, top, 232, cao], "tam": top + cao / 2}
        gt = {"muc_tc": H(123, 40), "tc_nhom": H(75.5, 37.5), "tc_loc": H(74, 40), "tc_tim": H(123, 40)}
        gt.update(tc_dau=H(9, 56), logo_ke=H(63, 3))   # QĐ870 (0.12.6 T126-05): đường kẻ chân logo tâm 64,5 = viền dưới khối đầu màn 08
        ca = lambda g: m.cham("M06", {"ten": "M06_p08", "kho": "1440x900", "chedo": "sang", "gt": g})
        self.assertEqual(ca(gt), [])
        self.assertTrue(ca({k: v for k, v in gt.items() if k != "tc_nhom"}))   # thiếu tiêu đề → báo
        self.assertTrue(ca(dict(gt, muc_tc=H(99.5, 40))))                      # mốc 99,5 cũ → báo
        self.assertTrue(ca(dict(gt, tc_nhom=H(62, 37.5))))                     # tiêu đề lệch hàng lọc → báo

    # T124-09 M6 (QĐ834, QĐ835, bản vẽ VB_m6_menu / VB_m6_xoa / VB_m6_xoa_rong): menu ⋯ hàng thư mục + hộp xóa 03 dòng đếm
    def test_m6_menu_xoa(self):
        js = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        a = js.index("const CHU_M6 = {"); k = js[a:js.index("await napDsHt(); }", js.index("async function m6Xoa(ma)", a))]
        for chu in ('tieu: "Xóa thư mục \\"{tên}\\"?"', 'cuoc: "{n} cuộc trò chuyện chuyển ra ngoài thư mục, giữ nguyên nội dung."',
                    'tailieu: "{m} tài liệu bị gỡ khỏi kho, AI không đọc nữa. Tệp gốc vẫn còn trên Google Drive."',
                    'trithuc: "{k} mục tri thức dựa vào các tài liệu này hết hiệu lực."', 'rong: "Thư mục trống, xóa không ảnh hưởng gì khác."',
                    'nut: "Xóa thư mục"', 'khongHt: "Không hoàn tác được. Muốn dùng lại tài liệu thì nạp lại từ Google Drive."'):
            self.assertIn(chu, k)
        # thứ tự menu: Ghim / Bỏ ghim · Đổi tên · Tài liệu │ Xóa (chữ --canh)
        m = k[k.index("function khnMenuTm(nut)"):k.index("async function m6Lam")]
        vt = [m.index(x) for x in ("m('ghim', 'pin', CHU_TC['3'][0])", "m('doiTen', 'pencil'", "khnMuc('files', CHU_KHN.K01", 'role="separator"', 'data-khn-tmviec="xoa"')]
        self.assertEqual(vt, sorted(vt))
        self.assertIn("khnIc('trash-2', 'var(--canh)', 16)", m)
        # hộp: đếm trước bằng GET (0 thân), xóa bằng POST; dòng n / m / k = 0 thì bỏ; T6-07 khi không có dòng nào; T6-09 khi m > 0 hoặc k > 0
        self.assertIn("d = await api('/nhomtc/' + encodeURIComponent(ma) + '/xoa'); }", k)
        self.assertIn("await api('/nhomtc/' + encodeURIComponent(ma) + '/xoa', {}); }", k)
        self.assertIn("(ds || p(C.rong)) + (d.so_tailieu || d.so_trithuc ? p(C.khongHt, 'm6-phu') : '')", k)
        self.assertIn("'[data-khn-tmviec],[data-khn-mo],[data-khn-tm],", js)
        self.assertIn("#h-m6xoa .hop-than p{margin:0;font-size:14px;line-height:1.55;color:var(--chu);text-wrap:pretty}", html)
        # CDO soát 36f6ed8 (QA KD-0124): 409 → tiêu điểm về nút Xóa thư mục (Quychuan dòng 445); dấu ghim sau tên thư mục ghim (QĐ834)
        self.assertIn("if (nut) { nut.disabled = false; nut.focus(); }", k)
        self.assertIn("(n.ghim_luc ? '<span class=\"ht-ghim\" role=\"img\" aria-label=\"' + esc(CHU_TC['12'][0])", js)
        self.assertIn("icoMau(ICON.pin, 'var(--xanh-chu)', 14)", js)
        # cụm từ không tách dòng ở hộp (Quychuan dòng 121)
        self.assertIn("esc(m6Cum(chu))", k)

    # QĐ851 (bản vẽ VB_m6_icon / VB_m6_icon_rong): bảng chọn icon thư mục – 28 icon, ô lọc, "Bỏ icon", viền xanh icon đang dùng; hàng vẽ icon đã chọn
    def test_m6_doi_icon(self):
        goc = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"
        js = (goc / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        html = (goc / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")
        icon = (goc / "icon.js").read_text(encoding="utf-8")
        a = js.index("const M6_ICON = ["); ds = re.findall(r"\['([a-z0-9-]+)', '([^']+)'\]", js[a:js.index("];", a)])
        self.assertEqual(len(ds), 28)
        self.assertEqual([t for _, t in ds][:7], ["Shop", "Hàng hóa", "Combo", "Mã vạch", "Kho", "Nhà cung cấp", "Kênh bán"])
        for n, _ in ds:   # 28 icon có sẵn trong bộ icon (0 icon tự vẽ)
            self.assertIn('"%s":' % n, icon, n)
        for chu in ('doiIcon: "Đổi icon"', 'loc: "Lọc theo tên icon"', 'bo: "Bỏ icon"', 'rong: "Không có icon nào tên chứa \\"{q}\\"."'):
            self.assertIn(chu, js)
        # menu: Đổi tên · Đổi icon · Tài liệu
        m = js[js.index("function khnMenuTm(nut)"):js.index("async function m6Lam")]
        self.assertLess(m.index("m('doiTen'"), m.index("m('doiIcon', 'palette'")); self.assertLess(m.index("m('doiIcon'"), m.index("khnMuc('files'"))
        # lưu qua đường đổi tên có sẵn, giữ tên; Bỏ icon = folder; hàng chỉ vẽ 28 icon, còn lại folder
        self.assertIn("api('/nhomtc/' + encodeURIComponent(ma) + '/ten', {icon: ic})", js)
        self.assertIn("viec === 'boIcon' ? 'folder' : t.dataset.ic", js)
        self.assertIn("const m6IcNhom = ic => ICON[M6_ICON.some(x => x[0] === ic) ? ic : 'folder'];", js)
        self.assertIn("icoMau(m6IcNhom(n.icon), 'var(--phu)', 16)   // QĐ851", js)
        self.assertIn("(commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): bảng chọn icon `pickIcon`", js)   # QĐ471 ghi nguồn
        self.assertIn("Bảng chọn icon thư mục", (Path(__file__).resolve().parents[2] / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8"))
        self.assertLess(js.index("const M6_ICON = ["), js.index("const p14HtmlNhom = () =>"))   # khối P14 dùng được
        # số đo bản vẽ: rộng 292 / 348, lưới 07 × 36 / 44, khe 04
        for x in ("#tha-khic{width:292px;padding:8px}", ".mb #tha-khic{left:auto;right:auto;width:348px}",
                  "#tha-khic .m6ic-luoi{display:grid;grid-template-columns:repeat(7,36px);gap:4px}",
                  ".mb #tha-khic .m6ic-luoi{grid-template-columns:repeat(7,44px)}", "#tha-khic .m6ic-o.on{border-color:var(--xanh-chu)}"):
            self.assertIn(x, html)

    # M05 tiêu đề nhóm (GitHub a7e1fd9 đỏ): chỉ đo icon nhóm svg.nhom-ic; TRÒ CHUYỆN không icon (QĐ674, bản vẽ QĐ842), nhóm khác 16
    def test_s8_m05_nhom(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "giaodien"))
        import maythu_ci as m
        mjs = (Path(__file__).resolve().parents[1] / "giaodien" / "ca_giaodien.mjs").read_text(encoding="utf-8")
        self.assertIn("i = b.querySelector('svg.nhom-ic');", mjs)
        N = lambda ten, icon: {"ten": ten, "co": "13px", "icon": icon, "mau_chu": "rgb(1, 2, 3)", "stroke_icon": "rgb(1, 2, 3)" if icon else None}
        ca = lambda ds: m.cham("M05", {"ten": "M05_p03", "kho": "1440x900", "chedo": "sang", "gt": {"nhom": ds}})
        # QĐ869 + QĐ870 (13/12/2026) thay QĐ842: nhóm TRÒ CHUYỆN có icon 16 như 04 nhóm (CPO đồng ý đổi câu kiểm, Tasklist Lịch sử)
        self.assertEqual(ca([N("TRÒ CHUYỆN", [16, 16]), N("QUẢN TRỊ TMĐT", [16, 16])]), [])
        self.assertTrue(ca([N("TRÒ CHUYỆN", None)]))        # thiếu icon → báo
        self.assertTrue(ca([N("TRÒ CHUYỆN", [14, 14])]))    # icon sai cỡ (vd. lấy nhầm mũi tên) → báo
        self.assertTrue(ca([N("QUẢN TRỊ TMĐT", None)]))    # nhóm khác thiếu icon → báo

    # CPO tự quyết theo QĐ678 (CDO soát 72cccfe): dải icon cột 2 – nút Tìm đỉnh 125, tâm 143 thẳng mục Trò chuyện AI;
    # khung thấp 720 × 450: khối "Hiện thêm khi tới giai đoạn" không co dưới phần nút, không đè HỆ THỐNG (lỗi có từ 3c748a7)
    def test_dai_icon_va_gd_sau(self):
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertIn("#app:not(.mb) #p08.thu-cot .tc-dai [data-tc-timdai]{margin-top:6px}", html)
        self.assertIn("#app:not(.mb) nav.menu .gd-sau{flex:0 1 auto;min-height:38.5px;overflow:clip;overflow-clip-margin:4px;", html)
        # CPO chốt 12/12 (phương án CDO): danh sách "Hiện thêm" < 120 px → cả thanh trái cuộn, đóng lại về đầu
        self.assertIn("#app:not(.mb) nav.menu.gd-cuon{overflow-y:auto}", html)
        self.assertIn("#app:not(.mb) nav.menu.gd-cuon .gd-sau{flex:none;overflow:visible}", html)
        self.assertIn("#app:not(.mb) nav.menu.gd-cuon .menu-giua{flex:none;overflow:visible}", html)   # 01 thanh cuộn (CDO soát 5b2016f)
        js = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        self.assertIn("const GD_CUON = 120;", js)
        self.assertIn("if (!g.hidden && g.clientHeight < GD_CUON && g.clientHeight < g.scrollHeight) { nav.classList.add('gd-cuon');", js)
        self.assertIn("nav.classList.remove('gd-cuon'); nav.scrollTop = 0; }", js)
        self.assertIn("g.hidden = !g.hidden; gdCuon(); }", js)

    # T124-09 M7 (bản vẽ 155 menu_tm, hop_tao, hop_xoa, da_xoa; chữ T7-03…T7-08 TẠM): menu ⋯ thư mục 07 mục 03 nhóm, tệp 02 mục;
    # vùng cấm không có ⋯; 403 vung_cam không bị coi là "không phải Chủ"; đuôi .md cố định; tên Windows dành riêng như máy chủ
    def test_m7_cay(self):
        for c in ("taoTep: 'Tạo tệp', taoTm: 'Tạo thư mục con', ghimDau: 'Ghim lên đầu', boGhim: 'Bỏ ghim', moSan: 'Luôn mở sẵn', thoiMoSan: 'Thôi mở sẵn'",
                  "taiTm: 'Tải thư mục', doiTen: 'Đổi tên', xoa: 'Xóa', tenTep: 'Tên tệp mới', tenTm: 'Tên thư mục mới', tao: 'Tạo'",
                  "tenRong: 'Tên chưa có chữ.', tenTrung: () =>", "'Đã có \"{tên}\" trong thư mục này. {Gọi} đặt tên khác.'", "là tên Windows dành riêng. {Gọi} đặt tên khác.",
                  "xoaTepT: 'Xóa \"{tên}\"?', xoaTmT: 'Xóa \"{tên}\" và {n} tệp bên trong?'", "'{Gọi} hoàn tác được ngay sau khi xóa.'", "daXoa: 'Đã xóa \"{tên}\".'"):
            self.assertIn(c, self.khoi)
        menu = self.khoi[self.khoi.index("function bnMenuTm("):self.khoi.index("function bnHopTen(")]
        self.assertEqual(menu.count("muc("), 8)   # 07 lời gọi mục thư mục + Đổi tên của tệp (Xóa dùng chung 02 nhánh)
        self.assertEqual(menu.count("+ vach +"), 2)   # 02 vạch ngăn 03 nhóm
        self.assertIn("const ba = cam ? '' :", self.khoi)
        self.assertIn("e.ct.ma === 'vung_cam') { bao(CHU_BN.cam, 'loi'); return; }", self.khoi)
        self.assertIn("BN_TEN_WIN = /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i", self.khoi)
        self.assertIn("if ($('.bn-pop') && S.xem === 'mb') bnPopDong(); else bnPop(cam);", self.khoi)   # QĐ842 M7: máy tính bấm ổ khóa luôn hiện bong bóng
        self.assertIn("'.md'", self.khoi)
        self.assertNotIn("<button type=\"button\" class=\"bn-n' + (BN.chon === duong ? ' on' : '') + (cam ? ' cam' : '') + '\" role=\"treeitem\" data-bn-n=\"' + esc(duong) + '\"'"
                         " + (tm ? ' aria-expanded=\"' + mo + '\"' : '') + ' style=\"padding-left:' + (6 + cap * 18) + 'px\">' + ba", self.khoi)   # không lồng nút ⋯ trong nút dòng

    # Kiểu: 01 khối, chữ ASCII (index.html giữ ASCII), không vạch mép trái (QĐ575)
    def test_kieu(self):
        i = self.html.index("/* <BONAO>")
        css = self.html[i:self.html.index("</style>", i)]
        self.assertTrue(css.isascii())
        self.assertNotRegex(css, r"border-left\s*:\s*[2-9]")
        self.assertIn(".mb #tha-bn{width:210px;right:auto}", css)   # CDO S7: menu ⋯ khổ điện thoại rộng 210, canh mép phải nút (VB_muc_menu_390)


if __name__ == "__main__":
    unittest.main()
