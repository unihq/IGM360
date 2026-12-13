"""0.12.6 T126-03 – màn 07 Tỷ giá: hợp đồng 02 đầu giữa giao diện (app.js khối <TG>) và máy chủ (api.py, tygia.py).

Bài đọc mã nguồn, 0 mạng, 0 trình duyệt: đường gọi giao diện dùng phải có ở máy chủ; trường gửi là trường máy chủ đọc;
mã lỗi máy chủ trả đều có câu ở giao diện; chữ ngoài bản vẽ đánh dấu TẠM; dòng nhắc khóa ẩn tới 0.13.0 (QĐ626).
"""
import pathlib
import re
import unittest

GOC = pathlib.Path(__file__).resolve().parents[2]
APP = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
HTML = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
API = (GOC / "maychu/web/api.py").read_text(encoding="utf-8")
TYGIA = (GOC / "maychu/hethong/tygia.py").read_text(encoding="utf-8")
ICONJS = (GOC / "maychu/web/giaodien/icon.js").read_text(encoding="utf-8")
TG = APP.split("// <TG>", 1)[1].split("// </TG>", 1)[0]


class KiemHopDongTG(unittest.TestCase):
    def test_khung_va_moc(self):
        p07 = HTML.split('id="p07"', 1)[1].split('id="p09"', 1)[0]
        self.assertNotIn("cho-dung", p07)
        self.assertIn("/* <TG>", HTML)
        self.assertIn("if (d.trang === '07') napTg();", APP)
        self.assertIn("else if (S.trang === '07' && await nutTg(t, d))", APP)
        self.assertIn("$$('#tg-vach').forEach(e => e.hidden = S.trang !== '07');", APP)   # thanh báo không lọt sang màn khác
        self.assertIn("ICON.tygia = ICO['07']", ICONJS)   # Từ điển icon dòng 267, không còn badge-check

    def test_duong_goi_co_o_may_chu(self):
        goc = {d.rstrip("/") for d in re.findall(r"api\('(/tygia[a-z/]*)", TG)}
        self.assertEqual(goc, {"/tygia", "/tygia/ngay", "/tygia/thang", "/tygia/laylai", "/tygia/quantri"})
        self.assertIn("api('/tygia/quantri/' + th + '/khoa', {})", TG)
        for d in ('@router.get("/tygia")', '@router.get("/tygia/ngay")', '@router.get("/tygia/thang")', '@router.post("/tygia/ngay")',
                  '@router.post("/tygia/quantri/{thang}")', '@router.post("/tygia/quantri/{thang}/khoa")', '@router.post("/tygia/laylai")'):
            self.assertIn(d, API)

    def test_truong_gui_may_chu_doc(self):
        gui = re.search(r"const body = \{(ngay: .*?)\}", TG).group(1)   # SOLA-TYGIA: thân gửi đặt tên `body` (gửi lại khi xác nhận lệch)
        self.assertEqual(set(re.findall(r"(?:^|, )(\w+)", gui)), {"ngay", "cap", "loai", "gia", "lydo"})
        self.assertIn("await api('/tygia/ngay', body);", TG)
        for k in ("ngay", "cap", "loai", "gia", "lydo", "xacnhan_lech"):
            self.assertIn(f'dl.get("{k}")', TYGIA)
        self.assertIn("{cap: o('cap'), gia}", TG)
        self.assertIn("{...k.body, lydo, xacnhan_lech: true}", TG)   # QĐ877 M7-11: gửi lại kèm xác nhận + lý do

    def test_moi_ma_loi_co_cau(self):
        ma = set(re.findall(r'LoiTyGia\("(\w+)"', TYGIA)) | {"khong_quyen", "dang_lay"}
        cau = set(re.findall(r"(\w+): '", re.search(r"loi: \{(.*?)\}\}", TG, re.S).group(1)))
        self.assertLessEqual(ma - {"gia_lech"}, cau, ma - cau)
        self.assertEqual(TG.count("e.ct.loi === 'gia_lech'"), 2)   # gia_lech không có câu lỗi: mở hộp hỏi lại M7-11 (QĐ877) ở 02 hộp nhập

    def test_cap_chinh_va_khong_nhac_khoa(self):
        self.assertIn("TG_CAP = 'MYR/VND'", TG)   # Bảng dữ liệu màn 07: cặp tiền chính MYR/VND
        self.assertNotIn("Nhắc khóa", TG)          # ẩn tới 0.13.0 (tin bot, QĐ626)
        self.assertIn("data-tg-nhap>${CHU_TG.tay}", TG)   # QĐ871: giữ nút Nhập tay ở thanh báo

    def test_chu_moi_co_tam(self):
        # chữ ngoài bản vẽ đánh dấu TẠM tới khi anh duyệt – QĐ876 đã duyệt → chú thích QĐ876
        for k in ("choP:", "thuP:", "ban:", "// QĐ876 (ngoài bản vẽ"):
            dong = next(d for d in TG.splitlines() if k in d)
            self.assertIn("QĐ876", dong, k)
        self.assertNotIn("TẠM", TG)

    def test_dau_kieu_moi(self):
        for cu in ("xo\u00e1", "kho\u00e1", "ho\u00e1", "hu\u1ef7", "Kho\u00e1", "Hu\u1ef7"):   # dấu kiểu cũ viết bằng mã (bài Y50 quét cả kho)
            self.assertNotIn(cu, TG)

    def test_dong_viet_khong_dem_so_0(self):
        dong = next(d for d in APP.splitlines() if d.startswith("const vnd = "))
        self.assertNotIn("soVN(", dong)   # soVN đệm "00" cho số < 10 – tiền 0 USD thành "≈ 00 đ"


def _node(ma: str) -> str:
    import shutil
    import subprocess
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    r = subprocess.run([nd, "-"], input=ma, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class KiemSoatCDO(unittest.TestCase):
    """CDO SOAT-T126-03 màn 07 (13/12/2026) 02 điểm: thẻ đang chọn (bản vẽ V3, QĐ91); số đếm 0 không đệm."""

    def test_1_ve_khong_go_on_the_ty_gia(self):
        # ve() gỡ "on" khỏi mọi .tab theo S.tab; dòng ngay sau trả "on" cho thẻ màn 07 theo data-tg-chon do veTg vẽ (giữ nguyên dòng cũ – bài t12411b)
        ds = APP.splitlines()
        i = next(i for i, d in enumerate(ds) if "e.dataset.tab === S.tab" in d and "classList.toggle('on'" in d)
        self.assertIn("$$('.tabs[data-tg-chon] > [data-tg-tab]').forEach(e => e.classList.toggle('on', e.dataset.tgTab === e.parentElement.dataset.tgChon));", ds[i + 1])
        self.assertIn("<div class=\"tabs\" data-tg-chon=\"${TG.tab === 'thang' ? 'thang' : 'ngay'}\">", TG)

    def test_2_so_ngay_0_khong_dem(self):
        hai = next(d for d in APP.splitlines() if d.startswith("const hai = "))
        ham = next((d for d in TG.splitlines() if d.startswith("const tgSoNgay = ")), None)
        self.assertIsNotNone(ham, "chưa có hàm tgSoNgay")
        ra = _node(hai + "\n" + ham + "\nconsole.log([0, 5, 13, 31].map(tgSoNgay).join(','));")
        self.assertEqual(ra, "0,05,13,31")   # bản vẽ V3 "0/21"; số 1–9 mới ghi 02 chữ số
        dong = next(d for d in TG.splitlines() if "CHU_TG.ngaySo" in d and "bmcChu(" in d)
        self.assertIn("n: tgSoNgay(n)", dong)


    def test_3_khong_quyen_xem_an_muc(self):
        # CPO áp QĐ144 cho màn 07 (như màn 06): GET /tygia 403 → ẩn mục menu, đang ở màn 07 thì về Bảng điều hành; không báo lỗi
        nap = TG.split("async function napTg(", 1)[1].split("veTg(); }", 1)[0]
        self.assertIn("if (e.status === 403) { anMucTg(); return; }", nap)
        an = TG.split("function anMucTg()", 1)[1].split("\n", 1)[0]
        self.assertIn("$$('[data-trang=\"07\"]').forEach(x => { x.hidden = true; })", an)
        self.assertIn("if (S.trang === '07') { S.trang = '03'; ve(); }", an)

    def test_3_xem_khong_sua_chi_doc(self):
        # có `xem` không có `sua`: Nhập tay, Nhập theo tháng, Lấy lại, Khóa tháng đều theo duoc_sua của máy chủ
        for nut in ("data-tg-nhap>", "data-tg-nhapthang>", "data-tg-lay>", "data-tg-khoa"):
            ds = TG.splitlines()
            dong = [ds[i - 1] + ds[i] for i in range(1, len(ds)) if "<button" in ds[i] and nut in ds[i]]   # câu dài: điều kiện ở dòng trước
            self.assertTrue(dong, nut)
            for d in dong:
                self.assertRegex(d, r"duoc_sua", nut + " :: " + d[-160:])

    def test_4_hang_the_chi_dinh_khi_cham_dinh(self):
        # CPO chọn A (QĐ723, giữ bản vẽ V3): điện thoại, hàng thẻ chỉ dính khi khối danh sách chạm đỉnh 56 – lúc mở không chồng thanh dưới
        self.assertNotIn(".mb .tgv-ds .tabs{position:sticky", HTML)
        self.assertIn(".mb .tgv-ds.dinh .tabs{position:sticky;top:56px", HTML)
        ham = next(d for d in TG.splitlines() if d.startswith("function tgDinh()"))
        ma = ("const S = {xem: 'mb'}; let tren = 0; const k = {lop: new Set(), classList: {toggle(c, b) { b ? k.lop.add(c) : k.lop.delete(c); }},"
              " getBoundingClientRect: () => ({top: tren})}; const $ = () => k;\n" + ham +
              "\nconst ra = []; for (const t of [784, 57, 56, -300]) { tren = t; tgDinh(); ra.push(k.lop.has('dinh')); }"
              " S.xem = 'dt'; tgDinh(); ra.push(k.lop.has('dinh')); console.log(ra.join(','));")
        self.assertEqual(_node(ma), "false,false,true,true,false")
        self.assertIn("addEventListener('scroll', tgDinh, {passive: true})", TG)
        self.assertIn("tgDinh()", TG.split("function veTg()", 1)[1].split("\nfunction ", 1)[0])


if __name__ == "__main__":
    unittest.main()
