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
        # chữ ngoài bản vẽ GĐ 1: chú thích TẠM (QĐ723 (2) gom 01 lần) – anh đã duyệt QĐ876 → chú thích QĐ876, không còn TẠM
        self.assertEqual(BMC.count("TẠM"), 0)
        self.assertGreaterEqual(BMC.count("QĐ876"), 15)
        for k in ("chuaKhaiLoai", "daXoa", "rongPhu", "maCap", "kieu2p"):
            dong = next(d for d in BMC.splitlines() if k + ":" in d)
            self.assertIn("QĐ876", dong, k)

    def test_dau_kieu_moi(self):
        for cu in ("xo\u00e1", "kho\u00e1", "ho\u00e1", "hu\u1ef7", "Xo\u00e1", "Hu\u1ef7"):   # dấu kiểu cũ viết bằng mã (bài Y50 quét cả kho)
            self.assertNotIn(cu, BMC)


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
    """CDO SOAT-T126-02 (13/12/2026) 06 điểm + CPO quyết điểm (6) (QĐ144, cách màn 27 QĐ637)."""

    def test_1_giu_cum_khong_tach_dong(self):
        # Quychuan dòng 121: cụm không tách dòng – danh sách cụm bản vẽ V2 + "điều kiện"
        dong = next(d for d in BMC.splitlines() if d.startswith("const BMC_CUM = "))
        for c in ("chữ mới", "kỳ trước", "còn trống", "điều kiện"):
            self.assertIn("'" + c + "'", dong, c)
        ham = next(d for d in BMC.splitlines() if d.startswith("const bmcGiuCum = "))
        kq = _node(dong + "\n" + ham + "\nconsole.log(JSON.stringify([bmcGiuCum('Quà kèm điều kiện'), "
                   "bmcGiuCum('Danh mục Khu vực còn trống'), bmcGiuCum('bản 01 giữ để tính lại kỳ trước.'), bmcGiuCum('số cũ hiện theo chữ mới.')]))")
        self.assertEqual(kq.count("\\u00a0") + kq.count("\u00a0"), 6, kq)
        self.assertIn("bmcGiuCum", BMC.split("const BMC_GT = ", 1)[1].split("function bmcGt", 1)[0])   # áp cho CHU_BMC, BMC_GT, BMC_DM

    def test_2_hop_sua_khong_lam_mo(self):
        # bản vẽ V2 không làm mờ kiểu không áp dụng (opacity .55 → tương phản 3,02 < 4,5)
        self.assertNotIn(".style.opacity", BMC)
        self.assertNotIn("'.55'", BMC)

    def test_3_o_dung_rieng_gian_het_hang(self):
        # QĐ678: ô đứng 01 mình trong hàng 02 ô (ô bên cạnh ẩn / không có) giãn hết hàng
        self.assertIn(".bmv-2>:only-child,.bmv-2:has(>[hidden])>:not([hidden]){grid-column:1/-1}", HTML)

    def test_4_dinh_muc_co_don_vi(self):
        # bản vẽ V2 "01 túi / đơn" (A07: chiếc mỗi đơn)
        dong = next(d for d in BMC.splitlines() if d.startswith("const bmcDmHien = "))
        kq = _node("const hai = n => (Number.isInteger(n) && n >= 0 && n < 10) ? '0' + n : String(n);\n" + dong
                   + "\nconsole.log(JSON.stringify([bmcDmHien(2, 'túi'), bmcDmHien(12, ''), bmcDmHien(1, null)]))")
        self.assertEqual(kq, '["02 túi / đơn","12 / đơn","01 / đơn"]')
        self.assertNotIn("CHU_BMC.cDm + ' ' + esc(hai(d.dinhmuc_baobi))", BMC)

    def test_5_o_tim_dien_thoai_44(self):
        self.assertIn(".mb .bmv-tim{max-width:none;flex:1 1 100%;height:44px}", HTML)

    def test_6_khong_quyen_xem_an_muc_ve_bang_dieu_hanh(self):
        # vai trò không có `xem` màn 06: GET /bomachung 403 → ẩn mục menu, đang ở màn 06 thì về Bảng điều hành (03); không báo lỗi, không màn trắng
        nap = BMC.split("async function napBmc(", 1)[1].split("\n}", 1)[0].split("veBmc(); }", 1)[0]
        self.assertIn("if (e.status === 403) { anMucBmc(); return; }", nap)
        an = BMC.split("function anMucBmc()", 1)[1].split("\n", 1)[0]
        self.assertIn("$$('[data-trang=\"06\"]').forEach(x => { x.hidden = true; })", an)
        self.assertIn("if (S.trang === '06') { S.trang = '03'; ve(); }", an)

    def test_6_xem_khong_sua_chi_doc(self):
        # có `xem` không có `sua` → danh sách chỉ đọc: Thêm, Sửa, Xóa, Dùng lại, Ghép, Bỏ ghép đều theo BMC.duoc (máy chủ duoc_sua)
        self.assertIn("BMC.duoc = !!th.duoc_sua", BMC)
        self.assertIn("nutThem.hidden = !BMC.duoc", BMC)
        self.assertIn("if (!BMC.duoc) return `<span class=\"bmv-tac\">${bmcNutIco('history'", BMC)
        tac = BMC.split("function bmcTacDm(", 1)[1].split("const bmcNutIco", 1)[0]
        self.assertTrue(tac.lstrip("d) {\n ").startswith("if (!BMC.duoc) return"), tac[:80])   # nút ghi của hàng sau chốt chỉ xem
        for nut in ("data-bmc-sua=", "data-bmc-xoa=", "data-bmc-dunglai=", "data-bmc-ghep=", "data-bmc-boghep=", "data-bmc-them"):
            for m in re.finditer(re.escape(nut), BMC):
                dong = BMC[BMC.rfind("\n", 0, m.start()) + 1:BMC.find("\n", m.start())]
                if "'bmc" in dong or "in d)" in dong or "$('[" + nut in dong or dong in tac:
                    continue   # dòng xử lý bấm, hoặc trong bmcTacDm (đã chốt ở đầu hàm)
                self.assertRegex(dong, r"BMC\.duoc|!BMC\.duoc|nutBo|nutGhep", nut + " :: " + dong[:120])
        self.assertIn("const nutBo = BMC.duoc", BMC)
        self.assertIn("const nutGhep = BMC.duoc", BMC)


if __name__ == "__main__":
    unittest.main()
