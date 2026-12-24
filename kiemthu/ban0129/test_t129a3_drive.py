"""Bài kiểm 0.12.9 T129-A3 – Cổng nạp nhắc đúng việc ở 03 trạng thái Google Drive (QĐ812, QĐ278).
Chưa nối · đã nối mà công tắc tắt · đã nối và bật. Điều kiện nhận tệp không đổi. Drive giả, 0 mạng."""
import re
import unittest
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import NenNap
from kiemthu.ban0128.test_t12803_giaodien import CGN, dong, node
from kiemthu.ban0129.test_t129a2_nguoi import APP


class KiemMayChu(NenNap):
    def test_ba_trang_thai(self):
        for noi, bat, cho, lydo in ((False, False, False, "chua_noi"), (False, True, False, "chua_noi"), (True, False, False, "tat"), (True, True, True, None)):
            with self.subTest(noi=noi, bat=bat):
                self.noi.return_value = noi
                with mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=bat):
                    d = self.lo()
                    self.assertEqual((d["drive"], d.get("drive_lydo")), (cho, lydo))
                    r = self.nap("a.txt", f"{noi}{bat}".encode())
                self.assertEqual(r.status_code, 200 if cho else 409, "điều kiện nhận tệp giữ nguyên")


class KiemManHinh(unittest.TestCase):
    def ve(self, d, vai="chu"):
        chu = re.search(r"const CHU_CGN = \{.*?\n[^\n]*\}\};\n", CGN, re.S).group(0)
        vung = re.search(r"function cgnVeVung\(\).*?\n(?=function )", CGN, re.S).group(0)
        return node("const o = {innerHTML: ''}, $ = () => o, S = {xem: 'dt'}, xh = x => x, esc = String, cgnI = () => '';\n" + chu
                    + dong("const CGN_CUM") + "\n" + CGN.split("const CGN_CUM", 1)[1].split("\n", 1)[1].split("const cgnCum", 1)[0]
                    + dong("const cgnCum") + "\nconst D = " + repr({"vaiTro": vai}) + ", CGN = {d: " + d + "};\n" + dong("const cgnDaNoi") + "\n" + vung
                    + "\ncgnVeVung(); console.log(JSON.stringify(o.innerHTML.replace(/\\u00a0/g, ' ')))")

    def test_chu_va_nut(self):
        chua, tat, bat = self.ve("{drive: false, drive_lydo: 'chua_noi'}"), self.ve("{drive: false, drive_lydo: 'tat'}"), self.ve("{drive: true, drive_lydo: null}")
        self.assertIn("Kết nối Google Drive trước khi nạp tệp.", chua)
        self.assertIn("data-cn-ketnoi", chua)
        self.assertNotIn("data-ng-ts", chua)
        self.assertIn("Bật sao lưu Google Drive trước khi nạp tệp.", tat)
        self.assertIn("data-ng-ts", tat)
        self.assertIn("Bật ở Thông số", tat)
        self.assertNotIn("Kết nối", tat)
        self.assertNotIn("data-cn-ketnoi", tat)
        self.assertIn("data-cgn-chon", bat)

    def test_nguoi_khac_chu_khong_co_nut(self):
        chua, tat = self.ve("{drive: false, drive_lydo: 'chua_noi'}", "nhanvien"), self.ve("{drive: false, drive_lydo: 'tat'}", "nhanvien")
        self.assertIn("tài khoản Chủ cần kết nối Google Drive", chua)
        self.assertIn("tài khoản Chủ cần bật sao lưu Google Drive", tat)
        for h in (chua, tat):
            self.assertNotIn("<button", h)

    def test_nut_bam_duoc_o_man_04(self):
        """Nút "Bật ở Thông số" dùng chung bộ bấm của thẻ Drive màn 11: ở màn 04 cũng phải tới Cài đặt › Thông số."""
        gac = re.search(r"  else if \((.*?) && await nutNguon\(t, d\)\)", APP).group(1)
        kq = node("const thu = (S, d) => !!(" + gac + "); console.log(JSON.stringify([thu({trang: '04'}, {ngTs: ''}), thu({trang: '11'}, {ngNoi: ''}), thu({trang: '04'}, {cgnChon: ''})]))")
        self.assertEqual(kq, [True, True, False])

    def test_doi_ly_do_thi_ve_lai(self):
        """Đang nối mà gạt tắt, hay đang tắt mà ngắt kết nối: lần hỏi lại sau phải đổi câu nhắc."""
        kq = node("const CGN = {d: null};\n" + dong("const cgnDrive") + """
            const a = []; for (const d of [{drive: true, drive_lydo: null}, {drive: false, drive_lydo: 'tat'}, {drive: false, drive_lydo: 'chua_noi'}]) { CGN.d = d; a.push(cgnDrive()); }
            console.log(JSON.stringify(new Set(a).size))""")
        self.assertEqual(kq, 3)
        for t in ("async function napCgn(", "async function cgnHoiLai("):
            self.assertRegex(CGN.split(t, 1)[1].split("\nfunction ", 1)[0], r"noi !== cgnDrive\(\)", t)

    def test_bi_tu_choi_giua_chung_thi_hoi_ly_do(self):
        d = next(x for x in CGN.splitlines() if "ma === 'chua_noi_drive'" in x)
        self.assertIn("napCgn()", d)


if __name__ == "__main__":
    unittest.main()
