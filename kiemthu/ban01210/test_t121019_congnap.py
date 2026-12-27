"""0.12.10 T1210-19 – màn Cổng nạp trên máy tính (QĐ1130, QĐ1135): khung Nạp tệp cùng hàng 04 ô, danh sách rộng trọn khối dưới, tên tệp hiện đủ.

Chạy hàm vẽ thật bằng node, khung trang giả: 0 mạng, 0 trình duyệt, tên tệp giả. Hình thật đo ở bộ đo màn M37.
"""
import json
import re
import unittest

from kiemthu.ban0128.test_t12803_giaodien import CGN, HTML, dong, node


def ham(ten: str) -> str:
    return re.search(r"function " + ten + r"\(.*?\n(?=function |const |// ----)", CGN, re.S).group(0)


def chu() -> str:
    return (re.search(r"const CHU_CGN = \{.*?\n[^\n]*\}\};\n", CGN, re.S).group(0) + dong("const CGN_CUM") + "\n"
            + CGN.split("const CGN_CUM", 1)[1].split("\n", 1)[1].split("const cgnCum", 1)[0] + dong("const cgnCum") + "\n")


def nap(gon: bool, nhom: str = "") -> list:
    """Các dòng hiện ở khung tiến độ khi có đủ 06 trạng thái."""
    return node("const e = {scrollTop: 0, classList: {toggle() {}}}, m = {}, $ = k => k === '#cgn-td' ? e : m, hai = String, bmcChu = String, cgnDongNap = t => t.tt + ' ';\n" + chu()
                + "const CGN = {mot: " + json.dumps(gon) + ", nhom: " + json.dumps(nhom) + ", nap: ['tai', 'cho', 'day', 'luu', 'trung', 'loi', 'loiday'].map(tt => ({tt, nhom: 'a'}))};\n"
                + ham("cgnVeNap") + "\ncgnVeNap(); console.log(JSON.stringify([e.innerHTML.trim().split(' '), e.hidden]))")


class KiemBocuc(unittest.TestCase):
    def ve(self, rong: int, xem: str = "dt") -> dict:
        return node("const lop = {}, p = {children: [], classList: {toggle: (k, v) => { lop[k] = !!v; }}, getBoundingClientRect: () => ({width: " + str(rong) + "}), html: '', insertAdjacentHTML(_, h) { this.html += h; }, append() {}};\n"
                    "const $ = k => k === '#p04' ? p : {remove() {}}, S = {trang: '04', xem: " + json.dumps(xem) + "}, CGN = {}, esc = String, cgnVeVung = () => 0, cgnVeNap = cgnVeVung, cgnVeO = cgnVeVung, cgnVeDs = cgnVeVung, cgnCaoMan = cgnVeVung;\n"
                    + chu() + ham("veCgn") + "\nveCgn(); console.log(JSON.stringify({lop, html: p.html.replace(/\\u00a0/g, ' ')}))")

    def test_may_tinh_mot_hang(self):
        for rong in (822, 1022, 1108, 1182, 1662):
            with self.subTest(rong=rong):
                kq = self.ve(rong)
                h, lop = kq["html"], kq["lop"]
                self.assertTrue(lop.get("ngang") and lop.get("may") and not lop["mot"], lop)
                tt = [h.index(x) for x in ('cgn-tren', 'id="cgn-vung"', 'id="cgn-o4"', 'bmv-ds', 'Lịch sử lô nạp', 'id="cgn-dem"', 'Sắp có: ', 'Lô cũ không xóa', 'id="cgn-td"', 'id="cgn-ds"')]
                self.assertEqual(tt, sorted(tt), "khung nạp, 04 ô, rồi đầu khối, tệp đang nạp, danh sách")

    def test_duoi_1080_va_dien_thoai_xep_tren_duoi(self):
        for rong, xem in ((642, "dt"), (819, "dt"), (390, "mb")):
            with self.subTest(rong=rong):
                kq = self.ve(rong, xem)
                h = kq["html"]
                self.assertTrue(kq["lop"]["mot"] and not kq["lop"].get("ngang"))
                self.assertEqual(kq["lop"].get("may"), xem != "mb")
                self.assertNotIn("cgn-tren", h)
                tt = [h.index(x) for x in ('id="cgn-vung"', 'id="cgn-td"', 'id="cgn-o4"', 'id="cgn-ds"', "Sắp có: ")]
                self.assertEqual(tt, sorted(tt))


class KiemTepDangNap(unittest.TestCase):
    def test_may_tinh_chi_hien_tep_chua_vao_danh_sach(self):
        self.assertEqual(nap(False), [["tai", "cho", "trung", "loi", "loiday"], False])

    def test_dang_loc_nhom_khac_thi_van_thay(self):
        self.assertEqual(nap(False, "b")[0], ["tai", "cho", "day", "luu", "trung", "loi", "loiday"])
        self.assertEqual(nap(False, "a")[0], ["tai", "cho", "trung", "loi", "loiday"])

    def test_dien_thoai_giu_nguyen(self):
        self.assertEqual(nap(True)[0], ["tai", "cho", "day", "luu", "trung", "loi", "loiday"])

    def test_doi_loc_ve_lai_tep_dang_nap(self):
        self.assertIn("cgnVeNap()", CGN.split("if ('cgnNhom' in d)", 1)[1].split("return true", 1)[0])


class KiemTenDu(unittest.TestCase):
    def test_ten_ngat_o_gach_duoi(self):
        self.assertEqual(node("const S = {xem: 'dt'};\n" + dong("const cgnNgat") + "\nconst a = cgnNgat('Bao_cao.xlsx'); S.xem = 'mb'; console.log(JSON.stringify([a, cgnNgat('Bao_cao.xlsx')]))"),
                         ["Bao_<wbr>cao.xlsx", "Bao_cao.xlsx"])
        self.assertEqual(CGN.count("cgnNgat(ten)"), 2, "danh sách dạng bảng và dạng thẻ")
        self.assertIn("cgnNgat(esc(t.ten))", CGN)

    def test_ten_khong_cat(self):
        luat = next(d for d in HTML.splitlines() if d.startswith("#p04.may .cgn-t .ten"))
        for x in (".cgn-l .ten", ".cgn-ten span", "white-space:normal", "overflow:visible", "overflow-wrap:anywhere"):
            self.assertIn(x, luat)


if __name__ == "__main__":
    unittest.main()
