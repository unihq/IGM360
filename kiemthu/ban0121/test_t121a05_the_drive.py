"""Bài kiểm 0.12.1a T121a-05 – thẻ Google Drive màn 11 (QĐ809 bản vẽ A, QĐ811 chỉ Chủ, QĐ288 công tắc; CDA K7-0121a).

Máy chủ: 04 đường Drive (ungdung, batdau, daythu, ngung) → tài khoản khác 403 `chi_chu`; GET /nguon có `drive_bat`, `la_chu`;
mã bí mật không bao giờ trả ra; người khác không thấy địa chỉ chuyển về, 04 ký tự cuối mã ứng dụng.
Giao diện (đọc tĩnh): màn 11 không còn chỗ trống "có từ ngày 07"; ô mã, nút chỉ vẽ cho Chủ; chữ TẠM đúng bảng CDO 151.
"""
import json
import re
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.khung_p7 import NenP7
from maychu.ketnoi import drive

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}
ID_UD = "123456789-abcdwxyz.apps.googleusercontent.com"
MAU_BM = "-".join(("mau", "giatri", "thu"))   # chuỗi mẫu, ghép từ mảnh (máy quét 683 không coi là mã thật)


class KiemMayChu(NenP7):
    def test_4_duong_chi_chu(self):
        c = self.khach("nhanvien")
        for duong, than in (("ungdung", {"client_id": ID_UD, "client_secret": MAU_BM}), ("batdau", None),
                            ("daythu", None), ("ngung", None)):
            r = c.post(f"/api/ketnoi/drive/{duong}", json=than, headers=H)
            self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}), duong)
        self.assertIsNone(drive.kho.tim(drive.DV_UNGDUNG, self.dl))                  # 0 mã nào được lưu

    def test_nguon_chu_va_nguoi_khac(self):
        c = self.khach("chu")
        r = c.post("/api/ketnoi/drive/ungdung", json={"client_id": ID_UD, "client_secret": MAU_BM}, headers=H)
        self.assertEqual(r.status_code, 200)
        kq = c.get("/api/nguon").json()
        self.assertEqual((kq["la_chu"], kq["drive_bat"], kq["drive"]["ma_ud_cuoi"]), (True, False, "wxyz"))
        self.assertTrue(kq["duong_ve"].endswith("/api/ketnoi/drive/vetrang"))
        self.assertNotIn(MAU_BM, json.dumps(kq))                           # K7: mã bí mật không trả ra
        with mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=True):
            kq = self.khach("nhanvien").get("/api/nguon").json()
        self.assertEqual((kq["la_chu"], kq["drive_bat"]), (False, True))
        self.assertNotIn("duong_ve", kq)
        self.assertNotIn("ma_ud_cuoi", kq["drive"])
        self.assertNotIn(MAU_BM, json.dumps(kq))


class KiemCumLoi(unittest.TestCase):
    @unittest.skipUnless(kn_node.CO_NODE, "không có node")
    def test_ket_noi_lai_khong_ngat(self):                               # CPO K3: câu lỗi máy chủ giữ "Kết nối lại" liền 01 dòng
        from kiemthu.ban0111.test_sua1013_hep import chay
        cau = "Google từ chối quyền đẩy tệp (có thể bạn đã gỡ quyền); bấm Kết nối lại"
        self.assertIn("bấm Kết nối lại\"", (GOC / "maychu/ketnoi/drive.py").read_text(encoding="utf-8"))   # câu gốc máy chủ
        self.assertIn("bấm Kết&nbsp;nối&nbsp;lại", chay("console.log(JSON.stringify(cum(" + json.dumps(cau) + ")));"))


class KiemGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        cls.html = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        a = cls.app.index("// <NGUON11>")
        cls.khoi = cls.app[a:cls.app.index("// </NGUON11>")]

    def test_man11_khong_con_cho_trong(self):
        p11 = self.html[self.html.index('id="p11"'):]
        p11 = p11[:p11.index('<nav class="tab-duoi">')]
        self.assertIn('id="nguon-drive"', p11)
        self.assertNotIn("cho-dung", p11)

    def test_chu_tam_dung_bang_cdo(self):
        for chu in ("Mã bí mật ứng dụng", "Dán mã bí mật vào đây", "Địa chỉ chuyển về (dán vào trang Google):", "Bật ở Thông số",
                    "Đẩy bản sao lưu và tệp đã nạp lên Drive của {gọi}"):
            self.assertIn(chu, self.khoi, chu)
        self.assertIn("Chữ anh duyệt QĐ816", self.khoi)                          # QĐ816: hết TẠM
        self.assertNotIn("TẠM", self.khoi)

    def test_o_ma_nut_chi_chu(self):
        ve = self.khoi[self.khoi.index("function veNguon"):self.khoi.index("async function nutNguon")]
        nhanh = ve[ve.index("} else if (chu) {"):ve.index("h += '<div class=\"dong t12 phu\"")]
        for x in ("ng-ma-ud", "ng-ma-bm", "data-ng-noi", "data-ng-chep"):
            self.assertIn(x, nhanh, x)
        for x in ("data-ng-ts", "data-ng-thu", "data-ng-ngung"):
            for m in re.finditer(x, ve):
                truoc = ve[max(0, m.start() - 160):m.start()]
                self.assertTrue("chu ?" in truoc or "if (chu)" in truoc, x)               # chỉ vẽ khi la_chu
        self.assertIn('type="password"', nhanh)                                     # ô mã bí mật không hiện chữ

    def test_man09_nut_ket_noi(self):
        v = self.app[self.app.index("function veCongTac"):self.app.index("async function gatCongTac")]
        self.assertIn("data-cn-ketnoi", v)
        self.assertIn("napNguon();", self.app[self.app.index("'cnKetnoi' in d"):][:120])


if __name__ == "__main__":
    unittest.main()
