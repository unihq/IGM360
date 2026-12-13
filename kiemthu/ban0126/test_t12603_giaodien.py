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
        gui = re.search(r"api\('/tygia/ngay', \{(.*?)\}\)", TG).group(1)
        self.assertEqual(set(re.findall(r"(?:^|, )(\w+)", gui)), {"ngay", "cap", "loai", "gia", "lydo"})
        for k in ("ngay", "cap", "loai", "gia", "lydo"):
            self.assertIn(f'dl.get("{k}")', TYGIA)
        self.assertIn("{cap: o('cap'), gia}", TG)

    def test_moi_ma_loi_co_cau(self):
        ma = set(re.findall(r'LoiTyGia\("(\w+)"', TYGIA)) | {"khong_quyen", "dang_lay"}
        cau = set(re.findall(r"(\w+): '", re.search(r"loi: \{(.*?)\}\}", TG, re.S).group(1)))
        self.assertLessEqual(ma, cau, ma - cau)

    def test_cap_chinh_va_khong_nhac_khoa(self):
        self.assertIn("TG_CAP = 'MYR/VND'", TG)   # Bảng dữ liệu màn 07: cặp tiền chính MYR/VND
        self.assertNotIn("Nhắc khóa", TG)          # ẩn tới 0.13.0 (tin bot, QĐ626)
        self.assertIn("data-tg-nhap>${CHU_TG.tay}", TG)   # QĐ871: giữ nút Nhập tay ở thanh báo

    def test_chu_moi_co_tam(self):
        for k in ("choP:", "thuP:", "ban:", "// TẠM (ngoài bản vẽ)"):
            dong = next(d for d in TG.splitlines() if k in d)
            self.assertIn("TẠM", dong, k)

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
        dong = next(d for d in APP.splitlines() if "e.dataset.tab === S.tab" in d and "classList.toggle('on'" in d)
        bo_chon = dong.split("$$('", 1)[1].split("')", 1)[0]
        self.assertIn(":not([data-tg-tab])", bo_chon)   # ve() không gỡ "on" khỏi thẻ màn 07 (thẻ tự giữ trạng thái như thẻ Bộ não)
        self.assertIn(":not([data-bn-the])", bo_chon)

    def test_2_so_ngay_0_khong_dem(self):
        hai = next(d for d in APP.splitlines() if d.startswith("const hai = "))
        ham = next((d for d in TG.splitlines() if d.startswith("const tgSoNgay = ")), None)
        self.assertIsNotNone(ham, "chưa có hàm tgSoNgay")
        ra = _node(hai + "\n" + ham + "\nconsole.log([0, 5, 13, 31].map(tgSoNgay).join(','));")
        self.assertEqual(ra, "0,05,13,31")   # bản vẽ V3 "0/21"; số 1–9 mới ghi 02 chữ số
        dong = next(d for d in TG.splitlines() if "CHU_TG.ngaySo" in d and "bmcChu(" in d)
        self.assertIn("n: tgSoNgay(n)", dong)


if __name__ == "__main__":
    unittest.main()
