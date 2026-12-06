"""Bài kiểm 0.11.0 P19 – phần GIAO DIỆN (phiếu dựng Phieudung_0110 Phần P19: PD84, PD85, PD117, PD118).

PD84 (QĐ710 cách A): khung xem .html / .htm trong iframe sandbox ĐÚNG 01 giá trị "allow-scripts" + referrerpolicy no-referrer, nguồn
  A37; .svg hiện bằng <img> (không chạy mã – H1); H4: khung tải lần 02 (trang tự chuyển) → gỡ khung, X06 TRONG khung, giữ đầu khung +
  Tải về, 0 hộp báo nổi.
PD85 (QĐ707 (2), QĐ709 (2), (3)): tin xin duyệt vẽ 01 khối / dấu theo tin SAU CÙNG cùng dấu (R8) – 06 trạng thái; dòng cảnh báo
  theo `canh_bao_tep` (D11a / D11b / không); D05 khi `canh_bao_nguon`; chip tệp AI tạo (mọi tệp Tải về, trang web thêm Xem đứng trước;
  > 5 MB: 0 Xem + R12; đã dọn: R10, 0 nút); lớp tiền tố xd-.
PD117 (QĐ714, C13 cách A; QĐ716): 01 hàm kéo dùng chung `ganVach` (cột hội thoại giữ hành vi 0.10.1); cuộc ≥ 480, khung xem ≥ 400,
  mặc định 55% khối (≤ tối đa); khối < 888 → phủ cả khối + X09, 0 đường ngăn; ← / → 16 px; nhấp đúp → mặc định; khóa
  `igm360_tc_xem_rong` 01 số; cảm ứng / điện thoại 0 tay kéo; mở khung → cột tự thu (cờ trang, KHÔNG ghi `igm360_tc_thu`).
PD118 (QĐ715): kéo hẹp hơn 340 (400 − 60) rồi thả → đóng bằng CÙNG hàm nút ✕; trong lúc quá mức: lớp xt-dang-thu, dừng 400; kéo về
  → bỏ lớp, không đóng; mở lại → bề rộng đã lưu trước lúc đóng; phím / nhấp đúp không đóng; chỉ khung xem.
Chạy mã thật của app.js bằng node (khung_p19.py) – 0 máy chủ, 0 trình duyệt; đo bằng trình duyệt ở M22, M25, M27 (kiemthu/giaodien).
"""
import json
import re
import unittest

from kiemthu.ban0101.test_baihoc_0100 import KHONG_TRAN_CO_SAN, luat_tran, quy_tac
from kiemthu.ban0110.khung_p19 import CO_NODE, chay, doc, khoi

# Giờ của hôm nay hiện không kèm ngày (denLuc); bài cũ ghi cứng 29/11 nên đỏ từ 30/11. Ngày "hôm nay" lấy TRONG từng ca (homNay() của
# app.js, Date.now đứng yên cả ca), không tính 01 lần lúc nạp tệp: lượt đủ bộ vắt qua 00:00 làm ngày dữ liệu khác ngày giao diện
# (GOP-M13 00:19 07/12 đỏ "lúc 14:05 ngày 06/12" – CPO SUA-P19-NUADEM, QĐ681 (4)).
BAY = "{ const BAY_LUC = Date.now(); Date.now = () => BAY_LUC; }"
KET = {"id": "t4", "vai": "hethong", "noidung": "", "trangthai": "dung"}


def tin_ket(kq: str, luc: str = "homNay() + 'T14:05:00+07:00'") -> str:
    """TIN.cho + 01 tin kết thúc duyệt; `luc` là biểu thức JS (mặc định: 14:05 của ngày hôm nay theo đồng hồ của ca)."""
    return ("[...TIN.cho, Object.assign(" + json.dumps({**KET, "phu": {"loai": "ket_duyet", "dau": "d1", "kq": kq}})
            + ", {luc: " + luc + "})]")

MO = "moXem('t9', 0, 'Baocao_Doanhthu_T11.html');"
# kéo đường ngăn khung xem bằng con trỏ giả: bề rộng thô = bề rộng lúc nhấn − (x − x0) (kéo sang phải thì khung xem hẹp lại)
KEO = """const keoXt = (...ds) => { const v = XT.vach, w0 = XT.rong; phat('pointerdown', {target: v, clientX: 0, pointerId: 1, preventDefault() {}});
  let x = 0; for (const r of ds) { x = w0 - r; phat('pointermove', {target: v, clientX: x}); } phat('pointerup', {target: v, clientX: x}); };
const phim = k => phat('keydown', {target: XT.vach, key: k, preventDefault() {}});
const lop = () => [...p08.lop].sort();"""


def thuan(h: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h).replace("&nbsp;", " ").replace("\u00a0", " ")).strip()


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemKhungXem(unittest.TestCase):   # PD84
    def test_pd84_iframe_mot_gia_tri(self):
        kq = chay(MO + "const f = XT.el.querySelector('iframe'); console.log(JSON.stringify({tt: f.tt, anh: !!XT.el.querySelector('img')}));")
        self.assertEqual(kq["tt"]["sandbox"], "allow-scripts")   # đúng 01 giá trị (PTD-22 5.3)
        self.assertEqual(kq["tt"]["referrerpolicy"], "no-referrer")
        self.assertEqual(kq["tt"]["src"], "/api/trochuyen/tin/t9/xem/0")   # A37
        self.assertFalse(kq["anh"])
        js = doc("app.js")
        for x in ("allow-same-origin", "allow-top-navigation", "allow-popups", "allow-forms", "allow-modals"):
            self.assertNotIn(x, js)
        self.assertEqual(len(re.findall(r"setAttribute\('sandbox'", js)), 1)
        self.assertEqual(js.count("sandbox="), 0)   # không viết sandbox trong chuỗi HTML – 01 chỗ đặt

    def test_pd84_svg_img_khong_khung_chay_ma(self):   # H1: ảnh SVG trong thẻ ảnh không chạy mã
        kq = chay("moXem('t9', 2, 'Bieudo.SVG'); const a = XT.el.querySelector('img');"
                  " console.log(JSON.stringify({ifr: !!XT.el.querySelector('iframe'), src: a && a.tt.src, vach: !!XT.vach}));")
        self.assertFalse(kq["ifr"])
        self.assertEqual(kq["src"], "/api/trochuyen/tin/t9/xem/2")
        self.assertTrue(kq["vach"])   # .svg cũng mở cạnh cuộc, có đường ngăn

    def test_pd84_h4_go_khung_bao_trong_khung(self):   # (k) đơn vị: khung tải lần 02 → gỡ, X06 trong khung, giữ Tải về, 0 hộp báo
        kq = chay(MO + "const f = XT.el.querySelector('iframe'); f.phat('load'); const lan1 = !f.da_go; f.phat('load');"
                  " console.log(JSON.stringify({lan1, go: !!f.da_go, h: XT.el.innerHTML, bao: BAO.length, mo: !!XT}));")
        self.assertTrue(kq["lan1"])
        self.assertTrue(kq["go"])
        t = thuan(kq["h"])
        self.assertIn("Đã đóng trang này", t)
        self.assertIn("Trang tự chuyển sang trang ngoài nên IGM360 đã gỡ khung xem. Bạn bấm Tải về để xem tệp bằng trình duyệt.", t)
        self.assertIn('href="/api/trochuyen/tin/t9/tep/0"', kq["h"])   # đầu khung + nút Tải về (A36) giữ
        self.assertNotIn("<iframe", kq["h"])
        self.assertEqual(kq["bao"], 0)
        self.assertTrue(kq["mo"])

    def test_pd84_dau_khung_chu(self):   # X02–X04, X09 (đầu khung, chữ TẠM P19-CHU)
        kq = chay(MO + "const h1 = XT.el.innerHTML; dongXem(); KHOI_THU = 700; " + MO + "const h2 = XT.el.innerHTML; dongXem(); S.xem = 'mb'; " + MO
                  + "console.log(JSON.stringify({h1, h2, h3: XT.el.innerHTML}));")
        t1 = thuan(kq["h1"])
        for x in ("Baocao_Doanhthu_T11.html", "Trang web", "Tải về", "Xem trong khung cách ly: mã trong trang không đọc được phiên đăng nhập."):
            self.assertIn(x, t1)
        self.assertIn('aria-label="Đóng"', kq["h1"])
        self.assertIn('aria-label="Quay lại cuộc trò chuyện"', kq["h2"])   # X09 khi phủ cả khối
        self.assertIn('aria-label="Quay lại"', kq["h3"])   # X04 điện thoại


    def test_pd84_khong_nghe_message(self):
        """CDA SOAT-P19-GD-KQ (ghi nhận): trang AI trong khung cách ly postMessage lên là vô hại vì app.js KHÔNG nghe sự kiện
        `message` của cửa sổ. Ai thêm trình nghe đó phải kiểm `e.source === XT.khung.contentWindow` và sửa bài này."""
        js = doc("app.js")
        self.assertIsNone(re.search(r"addEventListener\(\s*['\"]message['\"]", js))
        self.assertIsNone(re.search(r"onmessage\s*=", js))


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemTinXinDuyet(unittest.TestCase):   # PD85
    def ve(self, sau_tin="", truoc=""):
        return chay(truoc + "const ds = " + sau_tin + "; console.log(JSON.stringify(ds.map(tinHtml).join('')));")

    def test_pd85_vat_nua_dem(self):   # CPO SUA-P19-NUADEM (QĐ681 (4)): đồng hồ của ca ở 02 phía 00:00 → vẫn không kèm ngày
        for moc in ("2026-12-06T23:59:59.900+07:00", "2026-12-07T00:00:00.100+07:00"):
            with self.subTest(moc=moc):
                h = self.ve(tin_ket("cho_phep"), "Date.now = () => Date.parse('" + moc + "');")
                self.assertIn("Đã cho phép 01 lần lúc 14:05 · Ghi tệp: Baocao_Doanhthu_T11.csv", thuan(h))
        # cách cũ: ngày cố định lúc nạp tệp (06/12), ca chạy lúc 00:00 07/12 → giao diện thêm "ngày 06/12" (đúng hành vi denLuc)
        h = self.ve(tin_ket("cho_phep", "'2026-12-06T14:05:00+07:00'"), "Date.now = () => Date.parse('2026-12-07T00:00:00.100+07:00');")
        self.assertIn("Đã cho phép 01 lần lúc 14:05 ngày 06/12 · Ghi tệp", thuan(h))

    def test_pd85_tin_xin_duyet_ve(self):
        h = self.ve("TIN.cho")
        t = thuan(h)
        for x in ("AI xin dùng công cụ", "Chờ bạn duyệt", "Công cụ", "Ghi tệp", "Việc định làm",
                  "Tạo tệp Baocao_Doanhthu_T11.csv trong thư mục của cuộc này",
                  "Yêu cầu này có thể đến từ nội dung tệp hoặc trang web AI vừa đọc. Chỉ cho phép khi đúng việc bạn cần.",
                  "Cho phép 01 lần", "Từ chối", "Lượt trả lời đang dừng chờ bạn"):
            self.assertIn(x, t)
        self.assertEqual(h.count('data-xd-duyet="t3"'), 2)
        self.assertIn('data-xd-cho="1"', h)
        self.assertIn('data-xd-cho="0"', h)
        self.assertNotIn("Mở Mô hình AI", t)   # QĐ350
        self.assertNotIn("Đã dừng", t)   # C3: tin AI 'dung' trước tin xin duyệt không nhãn "đã dừng"
        self.assertEqual(h.count("xd-the"), 1)
        trang = {"cho_phep": "Đã cho phép 01 lần lúc 14:05 · Ghi tệp: Baocao_Doanhthu_T11.csv",
                 "tu_choi": "Đã từ chối lúc 14:05 · Ghi tệp: Baocao_Doanhthu_T11.csv",
                 "bo_qua": "Đã bỏ qua: bạn đã gửi tin mới · Ghi tệp: Baocao_Doanhthu_T11.csv",
                 "het_han": "Đã hết hạn · Ghi tệp: Baocao_Doanhthu_T11.csv – tệp của lượt đã được dọn, bạn gửi lại yêu cầu nếu vẫn cần."}
        for kq, chu in trang.items():
            with self.subTest(kq=kq):
                h = self.ve(tin_ket(kq), BAY)
                self.assertIn(chu, thuan(h))
                self.assertNotIn("data-xd-duyet", h)   # đã kết thúc → 0 nút
                self.assertEqual(h.count("xd-gon"), 1)   # 01 khối / dấu (R8)
                self.assertNotIn("xd-the", h)
        h = self.ve("TIN.cho", "D.xdHm = {d1: new Date(Date.now() + 3600e3).toISOString()};")   # R02: 409 cho_hanmuc → chờ hạn mức
        self.assertRegex(thuan(h), r"Đã cho phép 01 lần · chờ hạn mức, chạy tiếp lúc \d\d:\d\d")
        self.assertNotIn("data-xd-duyet", h)

    def test_pd85_canh_bao_tep(self):   # QĐ709 (2), PD-0110f: 03 giá trị
        def mot(canh, tomtat, nguon=True):
            p = {"loai": "xin_duyet", "dau": "d9", "ten_congcu": "Write", "tomtat": tomtat, "luot_goc": "g", "canh_bao_tep": canh, "canh_bao_nguon": nguon}
            return thuan(self.ve("[" + json.dumps({"id": "x", "vai": "hethong", "noidung": "", "trangthai": "dung",
                                                                  "luc": "2026-11-29T14:00:00+07:00", "phu": p}) + "]"))
        d11a = "Trang web có thể chạy mã khi mở. IGM360 mở trong khung cách ly, mã không đọc được phiên đăng nhập."
        self.assertIn(d11a, mot("trang_web", "Baocao.html"))
        self.assertIn("Tệp .sh có thể chạy lệnh khi mở. IGM360 chỉ cho tải về.", mot("tep_lenh", "chay.sh"))
        self.assertIn("Tệp .bat có thể chạy lệnh khi mở.", mot("tep_lenh", "CHAY.BAT"))   # đuôi cuối, chữ thường
        t = mot(None, "bao_cao.csv")
        self.assertNotIn("có thể chạy", t)
        self.assertNotIn("Yêu cầu này", mot(None, "bao_cao.csv", False))   # D05 chỉ khi canh_bao_nguon

    def test_pd85_xung_ho_va_thoat_chu(self):
        h = self.ve("TIN.cho.map(x => x.phu ? {...x, phu: {...x.phu, tomtat: '<img src=x onerror=1>.csv'}} : x)", "XH.goi = 'anh';")
        self.assertIn("Chờ anh duyệt", thuan(h))
        self.assertIn("đúng việc anh cần", thuan(h))
        self.assertNotIn("<img src=x", h)
        self.assertIn("&lt;img", h)
        k = khoi(doc("app.js"), "XD")
        self.assertNotRegex(k, r"\+ ?C(HU_XD)?\.\w+ ?\+")   # chữ cố định không ghép thẳng – qua xdDien / cum / esc

    def test_pd85_tien_to_xd(self):
        h = self.ve("TIN.cho") + self.ve("[...TIN.cho, {id: 't4', vai: 'hethong', luc: '2026-11-29T14:05:00+07:00', phu: {loai: 'ket_duyet', dau: 'd1', kq: 'cho_phep'}}]")
        khoi_xd = re.findall(r'<div class="xd-tin">.*?</div></div>(?=<div class="(?:tn|xd-tin)|$)', h, flags=re.S) or [h]
        lop = set(x for m in re.findall(r'class="([^"]*)"', "".join(khoi_xd)) for x in m.split())
        chung = {"btn", "btn-chinh", "btn-phu", "nho", "lucide"}   # nút, icon dùng chung (không phải lớp mới)
        la = sorted(x for x in lop if not x.startswith(("xd-", "lucide-")) and x not in chung and not x.startswith("tn"))
        self.assertEqual(la, [], "lớp mới trong khối tin xin duyệt phải mang tiền tố xd-")
        html = doc("index.html").replace("\r\n", "\n")
        tran = {k: v for k, v in luat_tran(html).items() if k.startswith(("xd-", "xt-"))}
        self.assertTrue(tran)
        self.assertEqual({k: v for k, v in tran.items() if len(v) > 1}, {})   # 01 luật trần / lớp (G01)
        self.assertEqual(sorted(k for k in tran if k in KHONG_TRAN_CO_SAN), [])

    def test_pd85_chip_tep(self):
        tep = ("[{id: 'a1', vai: 'ai', noidung: 'Đã tạo tệp.', luc: '2026-11-29T14:06:00+07:00', tep: [{ten: 'Baocao.csv', co: 3000},"
               " {ten: 'Baocao.html', co: 12000}, {ten: 'Lon.htm', co: 5 * 1024 * 1024 + 1, con: true, xem: true, qua_lon: true}, {ten: 'Cu.html', co: 900, con: false, xem: true, qua_lon: false}]}]")
        h = self.ve(tep)
        t = thuan(h)
        self.assertEqual(h.count("data-xt-xem="), 1)   # chỉ Baocao.html (Lon.htm > 5 MB, Cu.html đã dọn)
        self.assertEqual(h.count("/tep/"), 3)   # mọi tệp còn có Tải về (A36)
        self.assertIn('href="/api/trochuyen/tin/a1/tep/0"', h)
        self.assertIn('data-xt-xem="a1" data-xt-so="1"', h)
        i_xem, i_tai = h.index("data-xt-xem="), h.index('href="/api/trochuyen/tin/a1/tep/1"')
        self.assertLess(i_xem, i_tai)   # Xem đứng trước Tải về
        for x in ("CSV · 3 KB", "Trang web · 12 KB", "Trang web · 5 MB · lớn hơn 5 MB, chỉ tải về", "Tệp đã được dọn sau 03 ngày"):
            self.assertIn(x, t)
        cu = h[h.index("Cu.html"):]
        self.assertNotIn("href=", cu)   # đã dọn: ẩn Xem, Tải về
        self.assertNotIn("Đã dừng", t)

    def test_pd85_duyet_goi_a35(self):
        kq = chay("let GOI = [], LOI = null, TRA = {luot_id: 'L2', hoithoai_id: 'ht1', kq: 'cho_phep'}, MOHT = 0; const api = async (d, t) => { GOI.push([d, t]); if (LOI) throw LOI; return TRA; };"
                  " const THEO = []; const theoLuot = (...a) => THEO.push(a[0]); const htmlChay = () => ''; const veTin = ds => { D.tin = ds; }; const moHt = async () => { MOHT++; };"
                  " D.tin = TIN.cho; const nut = new El('button');"
                  " (async () => { await duyetTin('t3', true, nut); const a = {goi: GOI.slice(), theo: THEO.slice(), cuoi: D.tin[D.tin.length - 1].phu};"
                  " S.tc = 'co'; D.tin = TIN.cho; LOI = Object.assign(new Error('x'), {status: 409, ma: 'cho_hanmuc', ct: {ma: 'cho_hanmuc', den: '2026-11-29T16:30:00+07:00'}});"   # khuôn api.py A35: detail {ma, den}
                  " await duyetTin('t3', true, nut); a.hm = {...D.xdHm}; LOI = Object.assign(new Error('Tin đã xử lý'), {status: 409});"
                  " await duyetTin('t3', false, nut); a.bao = BAO; a.dis = nut.disabled; LOI = null; TRA = {luot_id: null, hoithoai_id: 'ht1', kq: 'het_han'}; const n0 = THEO.length; await duyetTin('t3', true, nut); a.het_han = [MOHT, THEO.length - n0]; console.log(JSON.stringify(a)); })();")
        self.assertEqual(kq["goi"], [["/trochuyen/tin/t3/duyet", {"cho_phep": True}]])
        self.assertEqual(kq["theo"], ["L2"])
        self.assertEqual(kq["cuoi"], {"loai": "ket_duyet", "dau": "d1", "kq": "cho_phep"})
        self.assertEqual(kq["hm"], {"d1": "2026-11-29T16:30:00+07:00"})
        self.assertEqual(kq["bao"][-1], ["Yêu cầu này đã được xử lý hoặc cuộc đang trả lời. Tải lại cuộc để xem trạng thái mới.", "loi"])   # R13
        self.assertFalse(kq["dis"])
        self.assertEqual(kq["het_han"], [1, 0])   # A35 'het_han' (luot_id null): vẽ lại cuộc đã lưu, không nghe lượt


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemDuongNgan(unittest.TestCase):   # PD117, PD118
    def test_pd117_vach_keo(self):
        kq = chay(KEO + MO + "const v = XT.vach, a = {tt: {...v.tt}, rong: p08.style._['--xt-rong'], lop: lop()};"
                  " phim('ArrowLeft'); a.trai = XT.rong; phim('ArrowRight'); phim('ArrowRight'); a.phai = XT.rong; a.khoa = KHO.igm360_tc_xem_rong;"
                  " phat('dblclick', {target: v}); a.dup = XT.rong; dongXem();"
                  " KHOI_THU = 887; " + MO + " a.k887 = {lop: lop(), rong: XT.rong || null}; dongXem();"
                  " KHOI_THU = 888; " + MO + " a.k888 = {lop: lop(), rong: XT.rong}; dongXem(); KHOI_THU = 1118;"
                  " KHO.igm360_tc_xem_rong = 'abc'; " + MO + " a.la = XT.rong; dongXem(); KHO.igm360_tc_xem_rong = '300'; " + MO + " a.nho = XT.rong; dongXem();"
                  " KHO.igm360_tc_xem_rong = '500'; " + MO + " a.luu = XT.rong; dongXem(); CHAN = true; " + MO + " phim('ArrowLeft'); a.chan = XT.rong;"
                  " console.log(JSON.stringify(a));")
        tt = kq["tt"]
        self.assertEqual((tt["role"], tt["aria-orientation"], tt["tabindex"]), ("separator", "vertical", "0"))
        self.assertEqual((tt["aria-valuemin"], tt["aria-valuemax"], tt["aria-valuenow"]), ("400", "630", "615"))   # 1440: khối 1.118
        self.assertEqual(tt["aria-label"], "Kéo đổi độ rộng khung xem")   # X07
        self.assertEqual(tt["title"], "Kéo để đổi độ rộng · nhấp đúp để về mặc định")   # X08
        self.assertEqual(kq["rong"], "615px")   # mặc định 55% × 1.118
        self.assertIn("xt-chia", kq["lop"])
        self.assertEqual(kq["trai"], 630)   # ← 16 px rộng thêm, kẹp tối đa 1.118 − 8 − 480
        self.assertEqual(kq["phai"], 598)   # → → 16 px mỗi lần
        self.assertRegex(kq["khoa"], r"^\d+$")   # khóa chỉ 01 số
        self.assertEqual(kq["dup"], 615)
        self.assertIn("xt-phu", kq["k887"]["lop"])   # khối 887 → phủ cả khối, 0 đường ngăn
        self.assertNotIn("xt-chia", kq["k887"]["lop"])
        self.assertIn("xt-chia", kq["k888"]["lop"])
        self.assertEqual(kq["k888"]["rong"], 400)
        self.assertEqual((kq["la"], kq["nho"], kq["luu"]), (615, 615, 500))   # giá trị lạ / < 400 → mặc định
        self.assertEqual(kq["chan"], 630)   # máy chặn lưu: vẫn chạy

    def test_pd117_tu_thu_cot(self):   # QĐ716 – 04 ca QA + 02 ca CDA
        kq = chay(KEO + "const a = {};" + MO + "a.c1 = p08.lop.has('thu-cot'); dongXem(); a.c2_x = p08.lop.has('thu-cot'); a.c3 = 'igm360_tc_thu' in KHO;"
                  + MO + "keoXt(330); a.c2_tu = [XT === null, p08.lop.has('thu-cot')];"
                  " KHO.igm360_tc_thu = '1'; " + MO + "dongXem(); a.c4 = [p08.lop.has('thu-cot'), KHO.igm360_tc_thu];"
                  + MO + "datThu(false, p08); veCot(); a.c5_mo = p08.lop.has('thu-cot'); dongXem(); a.c5 = [p08.lop.has('thu-cot'), KHO.igm360_tc_thu];"
                  " delete KHO.igm360_tc_thu; " + MO + "(NGHE.w_resize || []).forEach(f => f()); a.c6 = [p08.lop.has('thu-cot'), XT.rong];"
                  " console.log(JSON.stringify(a));")
        self.assertTrue(kq["c1"])   # (1) mở khung xem ở màn chia đôi → cột về dải 56
        self.assertFalse(kq["c2_x"])   # (2) đóng ✕ → cột về lựa chọn đọc lại từ khóa
        self.assertEqual(kq["c2_tu"], [True, False])   # (2) tự đóng QĐ715 → như ✕
        self.assertFalse(kq["c3"])   # (3) CDA (a): mở rồi đóng → igm360_tc_thu không đổi
        self.assertEqual(kq["c4"], [True, "1"])   # (4) đang thu sẵn → vẫn thu
        self.assertFalse(kq["c5_mo"])
        self.assertEqual(kq["c5"], [False, "0"])   # (5) CDA (b): tự bấm mở cột khi khung mở → lựa chọn mới giữ sau khi đóng
        self.assertEqual(kq["c6"], [True, 615])   # (6) đổi cỡ cửa sổ khi khung mở → cột vẫn thu

    def test_pd117_sandbox_giu(self):
        kq = chay(KEO + MO + "keoXt(500, 520); console.log(JSON.stringify([XT.el.querySelector('iframe').tt.sandbox, XT.rong]));")
        self.assertEqual(kq, ["allow-scripts", 520])

    def test_pd117_kep_toi_thieu(self):
        kq = chay(KEO + MO + "keoXt(360); const a = [XT.rong, !!XT, XT.el.lop.has('xt-dang-thu')]; keoXt(2000); a.push(XT.rong);"
                  " console.log(JSON.stringify(a));")
        self.assertEqual(kq, [400, True, False, 630])   # dưới 400 chưa tới 340: giữ 400, không đóng; rộng ra: cuộc còn 480

    def test_pd117_cam_ung(self):
        kq = chay("CAM = true; " + MO + "const a = [XT.vach]; dongXem(); CAM = false; S.xem = 'mb'; " + MO
                  + "a.push(XT.vach, [...p08.lop].includes('xt-phu')); console.log(JSON.stringify(a));")
        self.assertEqual(kq, [None, None, True])   # (pointer: coarse) và điện thoại: 0 tay kéo

    def test_pd117_dung_chung_ham_keo(self):   # C13 cách A: 01 hàm dùng chung, cột hội thoại giữ hằng / tên 0.10.1
        js = doc("app.js")
        k = khoi(js, "COTHT")
        self.assertIn("function ganVach(o)", k)
        self.assertEqual(js.count("function ganVach("), 1)
        self.assertEqual(js.count("ganVach({"), 2)
        for x in ("KHOA_COT = 'igm360_tc_cot'", "COT_MD = 260", "COT_MIN = 240", "COT_MAX = 420", "KHUNG_MIN = 480", "const kepCot", "const luuCot", "function veCot"):
            self.assertIn(x, k)
        self.assertNotIn("col-resize.js", js)

    def test_pd118_tu_dong(self):
        kq = chay(KEO + "let dem = 0; const goc = dongXem; dongXem = (...a) => { dem++; return goc(...a); };" + MO
                  + "keoXt(330); const a = {a: [XT === null, dem]};"
                  + MO + "keoXt(330, 450); a.b = [!!XT, XT.rong, XT.el.lop.has('xt-dang-thu')];"
                  " const v = XT.vach, w0 = XT.rong; phat('pointerdown', {target: v, clientX: 0, pointerId: 1, preventDefault() {}});"
                  " phat('pointermove', {target: v, clientX: w0 - 330}); a.c = [XT.el.lop.has('xt-dang-thu'), XT.rong, v.lop.has('xt-sap')];"
                  " phat('pointermove', {target: v, clientX: w0 - 420}); a.c.push(XT.el.lop.has('xt-dang-thu'), v.lop.has('xt-sap')); phat('pointerup', {target: v, clientX: w0 - 420});"
                  " dongXem(); dem = 0; KHO.igm360_tc_xem_rong = '520';" + MO + "keoXt(300); a.d = [XT === null, KHO.igm360_tc_xem_rong];" + MO + "a.d.push(XT.rong);"
                  " dem = 0; for (let i = 0; i < 20; i++) phim('ArrowRight'); phat('dblclick', {target: XT.vach}); a.e = [!!XT, dem];"
                  " console.log(JSON.stringify(a));")
        self.assertEqual(kq["a"], [True, 1])   # (a) thả dưới 340 → đóng, đúng 01 lần gọi hàm đóng của nút ✕
        self.assertEqual(kq["b"], [True, 450, False])   # (b) kéo quá rồi kéo về → thả không đóng
        self.assertEqual(kq["c"], [True, 400, True, False, False])   # (c) quá mức: mờ, dừng 400, gợi ý X10; kéo về: bỏ lớp
        self.assertEqual(kq["d"], [True, "520", 520])   # (d) tự đóng không ghi đè khóa → mở lại đúng số đã lưu
        self.assertEqual(kq["e"], [True, 0])   # (e) phím ← / → và nhấp đúp không đóng

    def test_pd118_chi_khung_xem(self):
        kq = chay("phat('pointerdown', {target: vachCot, clientX: 0, pointerId: 1, preventDefault() {}}); phat('pointermove', {target: vachCot, clientX: -500});"
                  " phat('pointerup', {target: vachCot, clientX: -500}); console.log(JSON.stringify([KHO.igm360_tc_cot, p08.lop.has('thu-cot'), p08.style._['--tc-cot']]));")
        self.assertEqual(kq, ["240", False, "240px"])   # cột hội thoại kéo tới 0 → kẹp COT_MIN, không đóng (0.10.1)
        k = khoi(doc("app.js"), "COTHT")
        goi_cot = k[k.index("ganVach({chon: '#p08 .tc-vach'"):]
        self.assertNotIn("thu:", goi_cot[:goi_cot.index("});")])


class KiemCss(unittest.TestCase):   # luật CSS của khối mới (index.html)
    @classmethod
    def setUpClass(cls):
        cls.html = doc("index.html").replace("\r\n", "\n")
        cls.qt = quy_tac(cls.html)

    def luat(self, chon):
        return " ".join(b for s, b in self.qt if s == chon)

    def test_pd117_ke_luon_hien_va_vach(self):
        self.assertIn("background:var(--ke)", self.luat(".xt-vach::before"))   # kẻ 01 px luôn hiện
        self.assertIn("width:1px", self.luat(".xt-vach::before"))
        self.assertIn("width:8px", self.luat(".xt-vach"))
        self.assertIn("cursor:col-resize", self.luat(".xt-vach"))
        self.assertIn("background:var(--xanh)", self.luat(".xt-vach:hover::after,.xt-vach.keo::after,.xt-vach:focus-visible::after"))
        self.assertIn("display:none", self.luat("#p08.xt-phu .xt-vach"))
        self.assertIn("pointer-events:none", self.luat("body.xt-keo iframe"))   # kéo qua iframe không mất

    def test_pd118_lop_mo(self):
        x = self.luat(".xt-dang-thu")
        self.assertIn("opacity:.45", x)
        self.assertIn("transition:opacity .12s", x)

    def test_qd575_khong_vach_trai(self):
        k = " ".join(b for s, b in self.qt if re.search(r"\.(xd|xt)-", s))
        self.assertTrue(k)
        self.assertNotRegex(k, r"border-left|inset \d+px 0 0")


if __name__ == "__main__":
    unittest.main()
