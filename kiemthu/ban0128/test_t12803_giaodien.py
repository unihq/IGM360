"""0.12.8 T128-03, T128-06, T128-09 (phần màn) – màn 04 Cổng nạp, nút Hỏi AI về tệp này, ô mật khẩu tệp nén (QĐ898, QĐ899, QĐ900).

Bài đọc mã nguồn và chạy hàm thuần bằng node: 0 mạng, 0 trình duyệt, 0 dữ liệu thật. Chữ đối chiếu nguyên văn bảng chữ đã duyệt.
"""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

from maychu.dulieu import kho
from maychu.hethong import congnap
from maychu.hethong.mohinh import docchu

GOC = pathlib.Path(__file__).resolve().parents[2]


def doc(ten: str) -> str:
    return (GOC / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


APP, HTML, API = doc("maychu/web/giaodien/app.js"), doc("maychu/web/giaodien/index.html"), doc("maychu/web/api.py")


def khoi(ten: str) -> str:
    return APP.split(f"// <{ten}>", 1)[1].split(f"// </{ten}>", 1)[0] if f"// <{ten}>" in APP else ""


CGN, TK = khoi("CGN"), khoi("TEPDK")
P04 = HTML.split('id="p04"', 1)[1].split('id="p05"', 1)[0]


def node(ma: str):
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    r = subprocess.run([nd, "-"], input=ma, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def dong(dau: str, nguon: str = "") -> str:
    return next(d for d in (nguon or CGN).splitlines() if d.startswith(dau))


class KiemManCongnap(unittest.TestCase):
    def test_man_het_khoi_cho(self):
        self.assertNotIn("cho-dung", P04)
        self.assertIn("Nạp mọi loại tệp, bản gốc lưu trên Google Drive", P04.replace("&nbsp;", " "))
        self.assertNotIn("04&nbsp;đường", P04)

    def test_moc_noi_vao_man(self):
        self.assertIn("else if (S.trang === '04' && await nutCgn(t, d))", APP)
        ve = APP.split("\nfunction ve() {", 1)[1].split("\n}", 1)[0]
        self.assertIn("cgnVao()", ve)
        self.assertLess(ve.index("cgnVao()"), ve.index("veNhom();"), "veNhom giữ cuối ve()")
        self.assertIn("!('cgnBa' in d)", APP)   # bấm ⋯ lần 02 đóng menu

    def test_duong_goi_co_o_may_chu(self):
        for duong in ('@router.post("/congnap/tep")', '@router.get("/congnap/lo")', '@router.get("/congnap/lo/{lonap_id}/xemtruoc")',
                      '@router.get("/congnap/lo/{lonap_id}/tai")', '@router.post("/congnap/lo/{lonap_id}/hoi_ai")'):
            self.assertIn(re.sub(r"\{\w+\}", "{}", duong), re.sub(r"\{\w+\}", "{}", API))
        for goi in ("'/api/congnap/tep'", "'/congnap/lo?trang='", "'/xemtruoc'", "'/tai'", "'/hoi_ai'"):
            self.assertIn(goi, CGN)

    def test_chu_dung_bang_da_duyet(self):
        for c in ("Kéo tệp vào đây hoặc bấm để chọn", "Chọn tệp hoặc ảnh trên máy", "Mọi loại tệp · mỗi tệp tối đa 300 MB", "Thả tệp vào đây để nạp",
                  "Đã nhận, đang đẩy lên Drive", "Đã nạp lúc {gio} ngày {ngay}, không nạp lại.", "Tệp này đã có trong Cổng nạp.", "Xem lô cũ",
                  "Lịch sử lô nạp", "Lô cũ không xóa", "Cả 03 nhóm", "Excel, CSV", "Word, PDF, ảnh, ghi chú", "Tệp nén, video, khác",
                  "Bảng số liệu", "Văn bản, ảnh", "Tệp khác", "Chưa đẩy được", "Google Drive chưa nhận tệp này, chưa có bản gốc. Nạp lại tệp.",
                  "Chưa có lô nào", "Kéo tệp vào khung Nạp tệp để bắt đầu.", "Bấm Chọn tệp để bắt đầu.", "Kết nối Google Drive trước khi nạp tệp.",
                  "Bản gốc lưu trên Drive nên Cổng nạp chỉ nhận tệp khi đã kết nối.", "Cổng nạp chưa dùng được: tài khoản Chủ cần kết nối Google Drive.",
                  "Hỏi AI về tệp này", "Xem trước", "Tải bản gốc", "Bản gốc vẫn lưu đủ.", "Xem trang tính này ở bản gốc.",
                  "Tệp lớn nên chỉ xem trước một phần{so}. Bản gốc vẫn đủ, bấm Tải bản gốc để xem hết.",
                  "Sắp có: ghi số từ hóa đơn, văn bản, mục Chờ duyệt.", "Công thức trong ô bị lỗi", "Công thức chưa có kết quả",
                  "Số không hợp lệ", "Ngày không hợp lệ", "Số dài hơn 15 chữ số, các số cuối có thể sai", "Ô nằm ngoài bảng tính"):
            self.assertIn("'" + c + "'", CGN, c)
        self.assertEqual(CGN.count("TẠM"), 0)   # 0.12.9: câu "Sắp có" đã duyệt (QĐ988)
        self.assertEqual(khoi("CNA").count("// TẠM"), 0)   # trang đọc 01 tệp: hết chữ chưa duyệt (QĐ1018, QĐ1019)

    def test_cau_may_chu_theo_bang_da_duyet(self):
        self.assertEqual(docchu.CHU_DINHKEM["loi_doc"], "{ten}: không mở được nội dung.")
        self.assertEqual(docchu.CHU_DINHKEM["o_sai"], "{ten}: có ô nằm ngoài bảng tính, đã bỏ qua ô đó.")

    def test_ly_do_o_loi_du_ma_may_chu(self):
        ma = set(re.findall(r"(\w+): '", re.search(r"lydo: \{(.*?)\}", CGN, re.S).group(1)))
        ma_mc = set(re.findall(r'"(loi_congthuc|chua_tinh|so_sai|ngay_sai|so_dai|cot_sai)"', doc("maychu/hethong/mohinh/docchu.py")))
        self.assertEqual(ma, ma_mc)

    def test_cau_dung_chung_kho_trung_nguyen_van(self):
        for khoa, ten in (("quaLon", "qua_lon"), ("hetCho", "o_day"), ("loiDrive", "loi_drive")):
            self.assertIn(f"{khoa}: '{kho.CHU[ten]}'".replace("\u00a0", " "), CGN)
        self.assertEqual(kho.TRAN_TEP, 300 * 1048576)
        self.assertIn("const CGN_TOIDA = 300 * 1048576", CGN)

    def test_nhan_moi_loai_tep(self):
        # QĐ887: ô chọn không lọc loại tệp, không chặn theo đuôi
        self.assertNotIn(".accept", CGN)
        self.assertNotIn("accept=", P04)
        self.assertIn("n.multiple = true", CGN)

    def test_khong_hien_noi_dung_tep(self):
        # không mở nội dung tệp (kể cả ảnh, svg) trong trình duyệt; bản gốc chỉ tải xuống
        for cam in ("<img", "<iframe", "<embed", "<object", "<video", "window.open"):
            self.assertNotIn(cam, CGN)
        self.assertIn("a.download = r.ten_hienthi", CGN)

    def test_chua_co_ban_goc_thi_khoa_nut(self):
        kq = node("const CGN = {d: {drive: true}};\n" + dong("const cgnDuocGoc") + "\nconst a = ['da_day', 'cho_day', 'loi'].map(k => cgnDuocGoc({trangthai_day: k}));"
                  "CGN.d.drive = false; a.push(cgnDuocGoc({trangthai_day: 'da_day'})); console.log(JSON.stringify(a))")
        self.assertEqual(kq, [True, False, False, False])

    def test_cot_va_ngay(self):
        kq = node(dong("const cgnTenCot") + "\n" + dong("const cgnChuO")
                  + "\nconsole.log(JSON.stringify([0, 25, 26, 51, 701, 702].map(cgnTenCot).concat(['2026-12-01', '2026-12-01 08:05:00', '2026-12', 'A-1'].map(cgnChuO))))")
        self.assertEqual(kq, ["A", "Z", "AA", "AZ", "ZZ", "AAA", "01/12/2026", "01/12/2026 08:05:00", "2026-12", "A-1"])

    def test_loi_rieng_tung_trang_tinh(self):
        # lỗi cả tệp (loi_tep) và lỗi riêng 01 trang tính (loi_trang) đều hiện; trang 0 hàng luôn có câu nhắc xem bản gốc
        self.assertIn("kq.loi_tep", CGN)
        self.assertIn("s.loi_trang && n", CGN)

    def test_khong_thanh_mau_mep_trai_khong_nen_do(self):
        css = HTML.split("/* <CGN> ", 1)[1].split("/* </CGN> */", 1)[0]
        self.assertNotRegex(css, r"border-left:\s*[2-9]")
        self.assertNotRegex(css, r"background:[^;}]*(--canh|--do|red|pink)")

    def test_hop_xem_truoc_va_menu_cho_ban_phim(self):
        for c in ('role="dialog"', 'aria-modal="true"', 'role="menu"', 'role="menuitem"', 'role="tablist"', 'aria-haspopup="menu"', 'role="progressbar"', "data-dong"):
            self.assertIn(c, CGN)


class KiemTrangThaiDrive(unittest.TestCase):
    def test_ds_lo_bao_drive(self):
        self.assertIn('"drive":', doc("maychu/hethong/congnap.py").split("def ds_lo", 1)[1].split("\ndef ", 1)[0])
        self.assertTrue(callable(congnap.ds_lo))


class KiemTaiLai(unittest.TestCase):
    def test_drive_tu_choi_roi_tai_lai(self):
        # máy chủ nhận → đẩy Drive lỗi → Tải lại: gửi lại đúng tệp, đã lưu thì mới bỏ tệp khỏi bộ nhớ trang (QĐ812)
        ham = "\n".join(re.search(r"function " + t + r"\(.*?\n(?=function |const |// ----)", CGN, re.S).group(0) for t in ("cgnTaiLen", "cgnKhop", "cgnChay"))
        lai = re.search(r"\n  (if \(d\.cgnLai\).*)\n", CGN).group(1)
        kq = node("""const gui = [], CGN = {nap: [], cho: 0}, CGN_SONG = 2, S = {g: '02'}, cgnVeNap = () => {}, cgnVeDong = cgnVeNap, napCgn = cgnVeNap, ve = cgnVeNap, veCgn = cgnVeNap;
            class XMLHttpRequest { open() {} setRequestHeader() {} send(f) { gui.push(f); this.status = 200; this.responseText = JSON.stringify({lonap_id: 'L1', nhom: 'b', trung: false, trangthai_day: 'cho_day'}); this.onload(); } }\n"""
                  + ham + "\nconst bam = d => { " + lai + """ };
            const t = {so: 1, f: 'tep', ten: 'a.pdf', tt: 'cho', nn: 0}, sau = []; CGN.nap.push(t); cgnChay(); sau.push([t.tt, t.f]);
            cgnKhop([{lonap_id: 'L1', trangthai_day: 'loi'}]); sau.push([t.tt, t.f]);
            bam({cgnLai: '1'}); sau.push([t.tt, t.f]); cgnKhop([{lonap_id: 'L1', trangthai_day: 'da_day'}]); sau.push([t.tt, t.f]);
            console.log(JSON.stringify({gui, sau}))""")
        self.assertEqual(kq, {"gui": ["tep", "tep"], "sau": [["day", "tep"], ["loiday", "tep"], ["day", "tep"], ["luu", None]]})


class KiemLoCu(unittest.TestCase):
    def test_xem_lo_cu_ngoai_cac_lo_da_tai(self):
        lai = re.search(r"\n  (if \(d\.cgnCu\).*)\n", CGN).group(1)
        kq = node("""const mo = [], cgnXem = async r => { mo.push(r); }, cgnLo = id => id === 'L2' ? {lonap_id: 'L2', ten_hienthi: 'da tai'} : null;
            const CGN = {nap: [{so: 1, lo: 'L1', ten: 'moi.csv', cu: {lonap_id: 'L1', ten_hienthi: 'cu.csv', co_byte: 9, nguoi: 'A'}}, {so: 2, lo: 'L2', ten: 'x', cu: null}]};
            const bam = async d => { """ + lai + " }; bam({cgnCu: '1'}).then(() => bam({cgnCu: '2'})).then(() => console.log(JSON.stringify(mo)))")
        self.assertEqual(kq, [{"lonap_id": "L1", "ten_hienthi": "cu.csv", "co_byte": 9, "nguoi": "A"}, {"lonap_id": "L2", "ten_hienthi": "da tai"}])

    def test_dau_man_khong_tach_cum(self):
        self.assertIn("Nạp mọi loại&nbsp;tệp, bản&nbsp;gốc lưu trên Google&nbsp;Drive", P04)


class KiemHoiAi(unittest.TestCase):
    def test_mo_cuoc_moi_kem_tep_khong_tu_gui(self):
        ham = CGN.split("async function cgnHoi(", 1)[1].split("async function nutCgn(", 1)[0]
        self.assertIn("$('[data-tc-moi]')", ham)
        self.assertIn("can_mk: !!t.can_mk", ham)
        self.assertNotIn("guiTin", ham)   # QĐ891: người dùng tự gõ câu hỏi
        self.assertLess(ham.index("[data-tc-moi]"), ham.index("TK.ds ="))


class KiemDoiTaiKhoan(unittest.TestCase):
    """Phần đang soạn của người này không để lại cho người đăng nhập sau trên cùng trang (QĐ888)."""

    def test_dang_xuat_bo_tep_va_chu_dang_go(self):
        ham = re.search(r"function tkQuenNhap\(.*?\n(?=function |const )", TK, re.S).group(0)
        kq = node("""let huy = 0, trich = 0, dan = 0, goi = 0, ve_ = 0; const o = {value: 'dang go'}, $ = () => o, MIC = {R: 1, goc: 'cu'}, micHuy = () => { huy++; }, ttBoTrich = () => { trich++; },
            tkDongDan = () => { dan++; }, gyBo = () => { goi++; }, tkVe = () => { ve_++; };
            const x = {abort() { this.bo = 1; }}, t = {so: 1, ten: 'a', xhr: x}; const TK = {ds: [t], gui: ['m'], mk: {m: 1}, cho: true};\n"""
                  + ham + "\ntkQuenNhap(); console.log(JSON.stringify({TK, o: o.value, goc: MIC.goc, bo: x.bo, xhr: t.xhr, dem: [huy, trich, dan, goi, ve_]}))")
        self.assertEqual(kq, {"TK": {"ds": [], "gui": None, "mk": None, "cho": False}, "o": "", "goc": "", "bo": 1, "xhr": None, "dem": [1, 1, 1, 1, 1]})
        nhanh = APP.split("else if ('dangxuat' in d)", 1)[1].split("else if ('chuong' in d)", 1)[0]
        self.assertIn("tkQuenNhap()", nhanh)
        ve = APP.split("\nfunction ve() {", 1)[1].split("\n}", 1)[0]
        self.assertNotIn("tkQuenNhap", ve, "hết phiên thì giữ chữ và tệp cho chính người đó đăng nhập lại")

    def test_tai_khoan_khac_thi_tai_lai_trang(self):
        dau = APP.split("async function vaoPhanMem() {\n", 1)[1].split("  const chu = ", 1)[0]
        kq = node("""let lai = 0; const location = {reload: () => { lai++; }}, D = {}; let ten = 'a'; const api = async () => ({ten_dangnhap: ten});
            const vao = async () => {\n""" + dau + """ return 1; };
            (async () => { const ra = []; for (const t of ['a', 'a', 'b']) { ten = t; ra.push([await vao() || 0, lai]); } console.log(JSON.stringify(ra)); })()""")
        self.assertEqual(kq, [[1, 0], [1, 0], [0, 1]])


class KiemKhungKhongBiEp(unittest.TestCase):
    """M05D máy GitHub (58b70d4): nội dung dài chèn vào màn thì khung nạp tệp bị ép còn 02 px, dòng cuối tràn 348 px."""

    def test_khung_co_chieu_cao_toi_thieu(self):
        html = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"#p04\.ngang \.cgn-tren\{[^}]*flex:none\}", "hàng khung nạp và 04 ô không bị ép (QĐ1135)")
        cao = int(re.search(r"#p04\.ngang \.bmv-ds\{min-height:(\d+)px\}", html).group(1))
        self.assertGreaterEqual(cao, 44 + 144 + 40 + 52, "đủ chỗ: đầu khối, 03 tệp đang nạp, tiêu đề bảng, 01 tệp")
        self.assertLessEqual(cao, 330, "không cao hơn phần còn lại của màn thấp nhất (480 px) để không sinh thanh cuộn thừa")


class KiemDoiNguoiTheKhac(unittest.TestCase):
    """Thẻ / cửa sổ khác của cùng trình duyệt đổi tài khoản: quay lại thì trang tự tải lại, câu đang gửi không vào tài khoản người sau (QĐ888)."""

    def chay(self, than: str):
        khoi = re.search(r"const NGUOI = \{.*?\n(?=async function api\()", APP, re.S).group(0)
        return node("""let lai = 0, ve_ = 0, goi = 0, tra = {}; const vao = [], vaoPhanMem = async () => { vao.push(1); }; const D = {nguoi: 'a'}, S = {g: '02', dn: ''}, location = {reload: () => { lai++; }}, ve = () => { ve_++; }, cho = ms => new Promise(r => setTimeout(r, ms));
            const fetch = async () => { goi++; const t = tra; await cho(20); if (t.mat) throw new Error('mang'); return {ok: (t.status || 200) < 400, status: t.status || 200, json: async () => ({ten_dangnhap: t.ten})}; };
            const kq = () => ({lai, ve: ve_, goi, g: S.g, dn: S.dn, khac: NGUOI.khac, hoi: !!NGUOI.hoi});\n""" + khoi + "\n(async () => { " + than + " })();")

    def test_hoi_may_chu_dang_la_ai(self):
        for ten, tra, cho_ in (("cùng người", "{ten: 'a'}", [0, "02"]), ("khác người", "{ten: 'b'}", [1, "02"]), ("mất mạng", "{mat: 1}", [0, "02"]),
                               ("máy chủ lỗi", "{status: 503}", [0, "02"]), ("hết phiên", "{status: 401}", [0, "01"])):
            with self.subTest(ten):
                kq = self.chay(f"tra = {tra}; await nguoiHoi(); console.log(JSON.stringify(kq()));")
                self.assertEqual([kq["lai"], kq["g"]], cho_)
                self.assertEqual((kq["hoi"], kq["goi"]), (False, 1))

    def test_chua_dang_nhap_thi_khong_hoi(self):
        self.assertEqual(self.chay("D.nguoi = undefined; await nguoiHoi(); console.log(JSON.stringify(kq()));")["goi"], 0)

    def test_cung_nguoi_vao_lai_o_the_khac_thi_vao_luon(self):
        kq = self.chay("S.g = '01'; S.dn = 'hethan'; tra = {ten: 'a'}; await nguoiHoi(); const cung = [...vao]; D.nguoi = 'a'; tra = {ten: 'b'}; await nguoiHoi(); console.log(JSON.stringify({cung, vao, ...kq()}));")
        self.assertEqual((kq["cung"], kq["vao"], kq["lai"]), ([1], [1], 1))
        self.assertEqual(self.chay("tra = {ten: 'a'}; await nguoiHoi(); console.log(JSON.stringify({vao, ...kq()}));")["vao"], [], "đang ở trong phần mềm thì không nạp lại")

    def test_dang_o_man_dang_nhap_thi_giu_man(self):
        kq = self.chay("S.g = '01'; tra = {status: 401}; const p = nguoiHoi(); S.g = '02'; await p; console.log(JSON.stringify(kq()));")
        self.assertEqual((kq["g"], kq["ve"]), ("02", 0), "trả lời cũ về muộn không đẩy người vừa đăng nhập ra ngoài")

    def test_hai_su_kien_lien_nhau_hoi_mot_lan(self):
        kq = self.chay("tra = {ten: 'a'}; nguoiHoi(); nguoiHoi(); await cho(60); const mot = goi; nguoiHoi(); tra = {ten: 'b'}; nguoiHoi(true); await cho(80); console.log(JSON.stringify({mot, ...kq()}));")
        self.assertEqual((kq["mot"], kq["goi"], kq["lai"]), (1, 3, 1), "thẻ khác báo lúc đang hỏi thì hỏi lại, không bỏ lời báo")

    def test_gui_cho_ket_qua(self):
        kq = self.chay("""tra = {ten: 'a'}; nguoiHoi(); let di = 0; await nguoiCho().then(() => { di++; }); const cung = [di, !!NGUOI.hoi];
            tra = {ten: 'b'}; nguoiHoi(); let sai = 0; nguoiCho().then(() => { sai++; }); await cho(80); console.log(JSON.stringify({cung, sai, ...kq()}));""")
        self.assertEqual((kq["cung"], kq["sai"], kq["lai"]), ([1, False], 0, 1), "khác người thì câu không được gửi đi")

    def test_cac_loi_goi(self):
        goi = APP.split("async function api(", 1)[1].split("\n}", 1)[0]
        self.assertLess(goi.index("await nguoiCho()"), goi.index("await fetch("))
        self.assertGreater(goi.index("await nguoiCho()"), goi.index("nen: true"), "phần ghép thân đọc trạng thái lúc bấm, không được đứng sau chỗ chờ")
        self.assertIn("if (!document.hidden) nguoiHoi();", APP)
        self.assertIn("window.addEventListener('focus', () => { nguoiHoi(); });", APP)
        self.assertIn("window.addEventListener('online', () => { nguoiHoi(); });", APP)
        noi_lai = next(d for d in goi.splitlines() if "S.k = 'binhthuong';" in d)
        self.assertIn("nguoiHoi();", noi_lai, "nối lại được máy chủ thì hỏi lại ngay")
        self.assertIn("nguoiBao();", APP.split("async function vaoPhanMem() {", 1)[1].split("\n}", 1)[0])
        self.assertIn("nguoiBao();", APP.split("else if ('dangxuat' in d)", 1)[1].split("else if ('chuong' in d)", 1)[0])


class KiemCaoONhap(unittest.TestCase):
    def test_o_dang_an_thi_khong_do(self):
        # màn 08 đang ẩn thì scrollHeight = 0: không được đặt cao 0 (chữ giữ lại sau khi đăng nhập lại vẫn phải thấy)
        ham = re.search(r"function onCao\(.*?\n(?=// )", APP, re.S).group(0)
        kq = node("const innerHeight = 900, onTran = h => Math.round(h * 0.4);\n" + ham + """
            const an = {value: 'x', style: {height: '72px', overflowY: 'hidden'}, scrollHeight: 0, offsetParent: null}; onCao(an);
            const hien = {value: 'x', style: {}, scrollHeight: 72, offsetParent: {}}; onCao(hien); console.log(JSON.stringify([an.style, hien.style.height]))""")
        self.assertEqual(kq, [{"height": "", "overflowY": ""}, "72px"])

    def test_vao_lai_man_08_thi_do_lai(self):
        ve = APP.split("\nfunction ve() {", 1)[1].split("\n}", 1)[0]
        dong_ = next(d for d in ve.splitlines() if "if (S.trang === '08') {" in d)
        self.assertIn("onCaoLai();", dong_)

    def test_dien_thoai_mo_cuoc_tu_danh_sach_thi_do_lai(self):
        ham = re.search(r"function onCaoLai\(.*?\n", APP).group(0) + re.search(r"function p14MbDs\(.*?\n(?=const )", APP, re.S).group(0)
        kq = node("""const P14 = {}, GOI = [], o = {value: 'x', style: {height: ''}}, p = {classList: {toggle() {}}};
            const $ = q => q === '#p08' ? p : q === '#tc-o' ? o : q === '#tc-vds' ? {} : null, onCao = x => GOI.push(x === o);\n""" + ham + """
            p14MbDs(true); const an = GOI.length; p14MbDs(false); const mo = GOI.length;
            o.style.height = '60px'; p14MbDs(false); const du = GOI.length; o.style.height = ''; o.value = ''; p14MbDs(false);
            console.log(JSON.stringify([an, mo, du, GOI.length]))""")
        self.assertEqual(kq, [0, 1, 1, 1])


class KiemMatKhau(unittest.TestCase):
    def _tk(self, them: str):
        ham = "\n".join(re.search(r"function " + t + r"\(.*?\n(?=function |const )", TK, re.S).group(0) for t in ("tkGom", "tkThan", "tkXong"))
        return node("const TK = {ds: [], gui: null, mk: null}; const tkVe = () => {};\n" + ham + "\n" + them)

    def test_chi_gui_kem_tin_va_01_lan(self):
        kq = self._tk("""TK.ds = [{ma: 'm1', ten: 'a.zip', co: 1, can_mk: true, mk: 'x' + 'y'}, {ma: 'm2', ten: 'b.zip', co: 1, can_mk: true, mk: ''}, {ma: 'm3', ten: 'c', co: 1}];
            const the = tkGom(), khac = tkThan('/caidat', {a: 1}), mot = tkThan('/trochuyen', {noidung: 'q'}), hai = tkThan('/trochuyen', {noidung: 'q'});
            tkGom(); const cho = tkThan('/trochuyen/h1/cho', {noidung: 'q'}), sau = TK.mk;
            console.log(JSON.stringify({the, khac, mot, hai, cho, sau: sau ?? null}))""")
        self.assertEqual(kq["mot"], {"noidung": "q", "tep": ["m1", "m2", "m3"], "mk_nen": {"m1": "xy"}})
        self.assertEqual((kq["khac"], kq["hai"], kq["sau"]), ({"a": 1}, {"noidung": "q"}, None))
        self.assertEqual(kq["cho"], {"noidung": "q", "tep_ids": ["m1", "m2", "m3"]})
        self.assertNotIn("xy", json.dumps(kq["the"]), "thẻ của tin vừa gửi không mang mật khẩu")

    def test_gui_xong_thi_bo_mat_khau(self):
        self.assertEqual(self._tk("TK.ds = [{ma: 'm1', mk: 'x'}]; tkGom(); tkXong(); console.log(JSON.stringify([TK.ds, TK.gui, TK.mk]))"), [[], None, None])

    def test_khong_luu_khong_vao_hang_cho(self):
        self.assertNotIn("localStorage", TK)
        self.assertNotIn("sessionStorage", TK)
        xep = APP.split("async function hcXep(", 1)[1].split("\n}", 1)[0]
        self.assertLess(xep.index("tkMkCho("), xep.index("tkGom()"), "câu chờ không mang mật khẩu: giữ câu và tệp ở ô nhập")

    def test_ve_man_dang_nhap_thi_quen_mat_khau(self):
        # đăng xuất, hết phiên: trang không tải lại, người đăng nhập sau không được thấy hay gửi kèm mật khẩu của người trước (QĐ888)
        ham = re.search(r"function tkQuenMk\(.*?\n(?=function |const )", TK, re.S).group(0)
        kq = node("let ve_ = 0; const TK = {ds: [{ma: 'm1', ten: 'a.zip', can_mk: true, mk: 'x', mkMo: true, mkHien: true}, {ma: 'm2', ten: 'b'}], gui: null, mk: {m1: 'x'}}; const tkVe = () => { ve_++; };\n"
                  + ham + "\ntkQuenMk(); tkQuenMk(); console.log(JSON.stringify({ds: TK.ds, mk: TK.mk, ve: ve_}))")
        self.assertEqual(kq, {"ds": [{"ma": "m1", "ten": "a.zip", "can_mk": True, "mk": "", "mkMo": False, "mkHien": False},
                                     {"ma": "m2", "ten": "b"}], "mk": None, "ve": 1})
        ve = APP.split("\nfunction ve() {", 1)[1].split("\n}", 1)[0]   # mọi đường về màn đăng nhập đều đặt S.g = '01' rồi gọi ve()
        self.assertRegex(ve, r"if \(S\.g === '01'[^\n]*tkQuenMk\(\)")
        self.assertRegex(ve, r"if \(S\.g === '01'[^\n]*cgnQuen\(\)")

    def test_ve_man_dang_nhap_thi_quen_lo_cua_nguoi_truoc(self):
        ham = re.search(r"function cgnQuen\(.*?\n(?=function |const )", CGN, re.S).group(0)
        kq = node("""const muc = [{hidden: true}], lop = {hidden: false, innerHTML: 'ten tep'}, con = [{classList: {contains: c => c === 'dau-trang'}, remove() { this.bo = 1; }}, {classList: {contains: () => false}, remove() { this.bo = 1; }}];
            const $ = s => s === '#cgn-lop' ? lop : {children: con}, $$ = () => muc;
            const CGN = {d: {tong: 1}, ds: [{ten_hienthi: 'x'}], nap: [{f: 1}], xem: {}, nhom: 'a', trang: 3, het: false, an: true, lan: 4};\n"""
                  + ham + "\ncgnQuen(); console.log(JSON.stringify({CGN, muc, lop, con: con.map(c => c.bo || 0)}))")
        self.assertEqual(kq["CGN"], {"d": None, "ds": [], "nap": [], "xem": None, "nhom": "", "trang": 1, "het": True, "an": False, "lan": 5})
        self.assertEqual((kq["muc"], kq["lop"], kq["con"]), ([{"hidden": False}], {"hidden": True, "innerHTML": ""}, [0, 1]))

    def test_chu_va_o_nhap(self):
        for c in ("Tệp có mật khẩu", "Mật khẩu tệp nén", "Chỉ dùng để mở tệp trong lượt này, không lưu, không gửi cho AI."):
            self.assertIn("'" + c + "'", TK)
        o = TK.split("function tkMkHtml(", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn('autocomplete="new-password"', o)   # "off" có thể bị bỏ qua: trình duyệt tự điền mật khẩu đăng nhập
        self.assertIn("t.mkHien ? 'text' : 'password'", o)
        self.assertNotIn("value=", o)   # mật khẩu không nằm trong HTML


if __name__ == "__main__":
    unittest.main()
