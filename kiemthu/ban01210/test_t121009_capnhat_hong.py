"""T1210-09 (QĐ1021, QĐ1075): lệnh cập nhật chưa gửi được hoặc bị từ chối thì phần mềm tự trở lại bình thường, không phải khởi động lại; chưa rõ
kết quả thì hỏi AI, đọc tệp dùng lại ngay, việc xóa hẳn chờ tối đa 75 phút. Không gọi mạng, không gọi máy cập nhật thật."""
import os
import unittest
from datetime import timedelta
from unittest import mock

import httpx

from kiemthu.ban0110.test_p3_xungho_loidan import NenDl
from maychu.dulieu import ketnoi, muigio, saoluu
from maychu.hethong import antoan, capnhat, tiendo

LOI = httpx.Request("POST", "http://may-cap-nhat")
DANG_CHO = capnhat.dang_cho   # hàm thật: NenDl thay bằng hàm giả


def tra(ma):
    return mock.Mock(return_value=httpx.Response(ma, request=LOI))


def nem(loai):
    return mock.Mock(side_effect=loai("thử", request=LOI))


HONG = {"thiếu mã": (tra(200), ""), "ConnectError": (nem(httpx.ConnectError), "m"), "ConnectTimeout": (nem(httpx.ConnectTimeout), "m"),
        "401": (tra(401), "m"), "403": (tra(403), "m"), "404": (tra(404), "m")}
CHUA_RO = {"429": tra(429), "500": tra(500), "503": tra(503), **{x.__name__: nem(x) for x in (
    httpx.ReadTimeout, httpx.WriteTimeout, httpx.ReadError, httpx.WriteError, httpx.RemoteProtocolError)}}


class Kiem(NenDl):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(capnhat._SAO, {"buoc": None, "loi": None, "cho_viec": False}))
        self.enterContext(mock.patch.object(capnhat, "_chay_nen", side_effect=lambda f: f()))
        self.enterContext(mock.patch.object(capnhat, "dang_cho", DANG_CHO))
        self.enterContext(mock.patch.object(tiendo, "NHIP_GHI_GIAY", 0))
        self.enterContext(mock.patch.object(capnhat, "NGHI_DAY_GIAY", 0))
        self.enterContext(mock.patch.object(antoan, "CHO_DRIVE_GIAY", 0))
        self.enterContext(mock.patch("maychu.ketnoi.drive.day_hang_cho", return_value={}))
        self.enterContext(mock.patch.object(saoluu, "chay", return_value={"ketqua": "xong", "file": [], "noi": "x"}))

    def bam(self, duong, post, ma="m", viec=None, cho_viec=False):
        """duong "ngay": Cập nhật ngay; "van": bản sao chưa lên Drive, bấm Vẫn cập nhật."""
        antoan.ghi(yeu_cau=None)
        capnhat._SAO.update(buoc=None, loi=None)
        tiendo.bat_dau("0.0.1", "99.0.0", tiendo._bay())
        with mock.patch.dict(os.environ, {"WATCHTOWER_TOKEN": ma}), mock.patch.object(capnhat.httpx, "post", post), \
                mock.patch.object(capnhat, "so_viec_ai_dangchay", side_effect=viec, return_value=0), \
                mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=duong == "van"), \
                mock.patch("maychu.ketnoi.drive.dang_noi", return_value=True), mock.patch.object(capnhat, "_con_cho_drive", return_value=1):
            capnhat.bat_dau("hethong", "99.0.0", cho_viec=cho_viec)
            if duong == "van":
                self.assertEqual(capnhat._SAO["buoc"], "qua_gio")
                self.assertEqual(capnhat.tiep_tuc("hethong", True), {"ok": True})

    def f04(self):
        cn = ketnoi.mo("Nhatky")
        try:
            return cn.execute("SELECT ketqua, lydo_chan FROM nhatky_thaotac WHERE congcu = 'capnhat' AND lenhcon = 'capnhat_ngay' ORDER BY rowid DESC LIMIT 1").fetchone()
        finally:
            cn.close()

    def dung_lai_duoc(self):
        self.assertFalse(capnhat.dang_cho())          # hỏi AI, đọc tệp
        self.assertFalse(antoan.dang_cho_kiem())      # Tua lại, Xóa vĩnh viễn
        self.assertNotIn("yeu_cau", antoan.doc())
        self.assertIsNone(capnhat._SAO["buoc"])

    def test_chua_gui_hoac_bi_tu_choi(self):
        for duong in ("ngay", "van"):
            for ten, (post, ma) in HONG.items():
                with self.subTest(ten, duong=duong):
                    self.bam(duong, post, ma)
                    self.dung_lai_duoc()
                    self.assertEqual(capnhat._SAO["loi"], capnhat.CHUA_GUI if ma else "Máy chủ chưa có mã cập nhật")
                    self.assertEqual((tiendo.doc()["buoc"], tiendo.doc()["loi"]), ("gui", "gui"))
                    self.assertEqual(tiendo.doc().get("loi_ct"), {"": "thiếu mã cập nhật"}.get(ma, "máy chủ cập nhật không trả lời" if "Connect" in ten else None))
                    if ma:
                        self.assertEqual(self.f04(), ("loi", ten if "Connect" in ten else "HTTP " + ten))

    def test_loi_truoc_khi_gui(self):
        """Đọc việc AI đang chạy bị lỗi lúc "Chờ xong rồi cập nhật": không gửi, không kẹt."""
        for duong in ("ngay", "van"):
            with self.subTest(duong):
                post = tra(200)
                with self.assertLogs("maychu.hethong.capnhat", "ERROR"):
                    self.bam(duong, post, viec=OSError("thử"), cho_viec=True)
                self.dung_lai_duoc()
                post.assert_not_called()
                self.assertEqual((capnhat._SAO["loi"], tiendo.doc()["loi"]), (capnhat.CHUA_GUI, "gui"))

    def test_chua_ro_ket_qua(self):
        """Lượt cập nhật có thể đang chạy: giữ bản đích để kiểm, hỏi AI dùng lại ngay, việc xóa hẳn chờ tối đa 75 phút kể cả khi khởi động lại."""
        for duong in ("ngay", "van"):
            for ten, post in CHUA_RO.items():
                with self.subTest(ten, duong=duong):
                    self.bam(duong, post)
                    self.assertFalse(capnhat.dang_cho())
                    self.assertEqual((antoan.doc()["yeu_cau"]["den"], capnhat._SAO["loi"], tiendo.doc()["buoc"]), ("99.0.0", None, "tai"))
                    self.assertTrue(antoan.dang_cho_kiem())
        self.assertEqual(self.f04(), ("dat", "RemoteProtocolError"))
        capnhat._SAO.update(buoc=None)   # khởi động lại cùng bản: bộ nhớ trống, tệp trạng thái còn
        for phut, cho in ((74, True), (76, False)):
            with self.subTest(phut=phut):
                antoan.ghi(yeu_cau={"den": "99.0.0", "luc": (muigio.bay() - timedelta(minutes=phut)).isoformat()})
                self.assertEqual(antoan.dang_cho_kiem(), cho)

    def test_nut_quay_ve_mo_lai_sau_han(self):
        """Đã gửi (200) hay chưa rõ (503) mà bản mới không lên: nút Quay về bản trước khóa tới hết 75 phút rồi dùng lại được, không cần khởi động lại."""
        for ma in (200, 503):
            self.bam("ngay", tra(ma))
            for phut, buoc in ((0, "tai"), (74, "tai"), (76, None)):
                with self.subTest(ma=ma, phut=phut):
                    antoan.ghi(yeu_cau={"den": "99.0.0", "luc": (muigio.bay() - timedelta(minutes=phut)).isoformat()})
                    self.assertEqual(capnhat.trang_thai_sao()["dang_sao"], buoc)

    def test_gui_duoc(self):
        self.bam("ngay", tra(200))
        self.assertEqual((self.f04(), antoan.doc()["yeu_cau"]["den"], capnhat._SAO["buoc"]), (("dat", None), "99.0.0", "tai"))
        self.assertTrue(antoan.dang_cho_kiem())

    def test_nhat_ky_loi_khong_doi_ket_qua(self):
        """Đã gửi được mà ghi nhật ký lỗi: vẫn là đã gửi, giữ bản đích."""
        with mock.patch.object(capnhat, "_ghi_f04", side_effect=OSError("thử")), self.assertLogs("maychu.hethong.capnhat", "ERROR"):
            self.bam("ngay", tra(200))
        self.assertEqual((capnhat._SAO["buoc"], capnhat._SAO["loi"], antoan.doc()["yeu_cau"]["den"]), ("tai", None, "99.0.0"))


if __name__ == "__main__":
    unittest.main()
