"""0.12.6 T126-02 – màn 06 Bộ mã chung: hợp đồng 02 đầu giữa giao diện (app.js khối <BMC>) và máy chủ (bomachung, api).

Bài đọc mã nguồn, 0 mạng, 0 trình duyệt: mọi đường gọi giao diện dùng phải có ở máy chủ; cột giao diện gửi phải là cột máy chủ nhận;
cột "sửa lỗi gõ" giao diện tách phải khớp DM của máy chủ (sai thì máy chủ bỏ cột, người dùng mất thay đổi).
"""
import pathlib
import re
import unittest

from maychu.dulieu import bomachung

GOC = pathlib.Path(__file__).resolve().parents[2]
APP = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
HTML = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
API = (GOC / "maychu/web/api.py").read_text(encoding="utf-8")
BMC = APP.split("// <BMC>", 1)[1].split("// </BMC>", 1)[0]


def _js_dict(ten: str) -> str:
    m = re.search(r"const " + ten + r" = \{(.*?)\};\n", BMC, re.S)
    assert m, ten
    return m.group(1)


class KiemHopDongBMC(unittest.TestCase):
    def test_khung_va_moc(self):
        self.assertIn('<div class="bmv-g" id="bmc"></div>', HTML)
        p06 = HTML.split('id="p06"', 1)[1].split('id="p07"', 1)[0]
        self.assertFalse("cho-dung" in p06, "màn 06 còn khối chờ")
        self.assertIn("data-bmc-them hidden", HTML)   # nút Thêm ẩn tới khi máy chủ báo được sửa
        self.assertIn("else if (S.trang === '06' && await nutBmc(t, d))", APP)
        self.assertIn("if (d.trang === '06') napBmc();", APP)
        self.assertIn("ICON.history", (GOC / "maychu/web/giaodien/icon.js").read_text(encoding="utf-8"))

    def test_duong_goi_co_o_may_chu(self):
        for duong in ('@router.get("/bomachung")', '@router.get("/bomachung/{danhmuc}")', '@router.post("/bomachung/{danhmuc}")',
                      '@router.post("/bomachung/{danhmuc}/hoantac")', '@router.get("/bomachung/{danhmuc}/{dong_id}/lichsu")',
                      '@router.post("/bomachung/{danhmuc}/{dong_id}/{thaotac}")'):
            self.assertIn(duong, API)
        thaotac = set(re.findall(r"/bomachung/\$\{[^}]+\}/\$\{[^}]+\}/(\w+)`", BMC))
        self.assertLessEqual(thaotac, {"sua", "xoa", "ngung", "dunglai", "boghep", "lichsu"})
        self.assertTrue({"sua", "xoa", "ngung", "dunglai", "boghep", "lichsu"} <= thaotac)

    def test_danh_muc_khop(self):
        dm = set(re.findall(r"^\s*(\w+): \[", _js_dict("BMC_O"), re.M))
        self.assertEqual(dm, set(bomachung.CAC_TEN))
        nhom = set(re.findall(r"'(\w+)'", re.search(r"const BMC_NHOM = (\[.*?\]);\n", BMC, re.S).group(1))) - {"_tygia"}
        self.assertEqual(nhom, set(bomachung.CAC_TEN))

    def test_cot_gui_la_cot_may_chu_nhan(self):
        o = _js_dict("BMC_O")
        for ten, than in re.findall(r"^\s*(\w+): \[(.*?)\],?\n", o, re.M):
            cot = set(re.findall(r"\['(\w+)', '", than))
            if ten in bomachung.DM:
                _b, _r, lg, tn = bomachung.DM[ten]
                nhan = {"ten", *lg, *tn}
            elif ten in bomachung.GHEP:
                nhan = set(bomachung.GHEP[ten][1]) | ({"barcode"} if ten == "barcode" else set())
            else:
                nhan = {"sku_id", "gia_chiec", "tien_ma"}
            self.assertLessEqual(cot, nhan, ten)

    def test_cot_sua_loi_go_khop_dm(self):
        lg = _js_dict("BMC_LOIGO")
        for ten, than in re.findall(r"(\w+): \[([^\]]*)\]", lg):
            self.assertEqual(set(re.findall(r"'(\w+)'", than)), set(bomachung.DM[ten][2]), ten)
        self.assertEqual(set(re.findall(r"(\w+): \[", lg)), set(bomachung.DM))

    def test_loai_sku_du_05(self):
        self.assertEqual(set(re.findall(r"(\w+): '", re.search(r"loai_sku: \{(.*?)\}", BMC).group(1))), set(bomachung.LOAI_SKU))

    def test_khong_hien_id(self):
        # `id` chỉ nằm trong thuộc tính data-* để bấm, không in ra ô bảng / thẻ (Kehoach T126-02 "Không hiện mã nội bộ id")
        self.assertNotRegex(BMC, r">\$\{esc\(d\.id\)\}<")
        self.assertNotRegex(BMC, r"<td[^>]*>\$\{esc\(d\.id\)\}")

    def test_chu_moi_co_danh_dau_tam(self):
        # chữ ngoài bản vẽ GĐ 1 phải nằm trong khối CHU_BMC có chú thích TẠM (QĐ723 (2) gom 01 lần)
        self.assertGreaterEqual(BMC.count("TẠM"), 15)
        for k in ("chuaKhaiLoai", "daXoa", "rongPhu", "maCap", "kieu2p"):
            dong = next(d for d in BMC.splitlines() if k + ":" in d)
            self.assertIn("TẠM", dong, k)

    def test_dau_kieu_moi(self):
        for cu in ("xo\u00e1", "kho\u00e1", "ho\u00e1", "hu\u1ef7", "Xo\u00e1", "Hu\u1ef7"):   # dấu kiểu cũ viết bằng mã (bài Y50 quét cả kho)
            self.assertNotIn(cu, BMC)


if __name__ == "__main__":
    unittest.main()
