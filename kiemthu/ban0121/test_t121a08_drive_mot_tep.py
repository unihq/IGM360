"""Bài kiểm 0.12.1a T121a-08 – Drive: đẩy 01 tệp trả mã Drive, đọc theo khối (QĐ812, QĐ506, QĐ813; CDA phiếu 24 mục 6.7.1).

Drive giả bằng `httpx.MockTransport` (0 mạng). Hàng chờ sao lưu cũ đi qua hàm chung, hành vi giữ nguyên (bài ngay05,
ban0110/test_p6b vẫn xanh).
"""
import json
import unittest
from pathlib import Path
from unittest import mock

import httpx

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.ketnoi import drive


class DriveGia:
    def __init__(self, loi_put=False):
        self.loi_put, self.thumuc, self.tai, self.put_byte, self.goi = loi_put, {}, [], 0, []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        self.goi.append(req.method)
        if req.method == "PUT":
            if self.loi_put:
                return httpx.Response(503)
            self.put_byte = len(req.content)
            self.put_do_dai = req.headers.get("content-length")
            return httpx.Response(200, json={"id": "drive-tep-1"})
        if u.startswith(drive.URL_TAI):
            meta = json.loads(req.content)
            self.tai.append(meta)
            return httpx.Response(200, headers={"Location": "https://phien.tai/x"})
        if u.startswith(drive.URL_API):
            if req.method == "GET":
                q = req.url.params["q"]
                ds = [{"id": v} for k, v in self.thumuc.items() if f"name = '{k[0]}'" in q and (k[1] is None or f"'{k[1]}' in parents" in q)]
                return httpx.Response(200, json={"files": ds})
            than = json.loads(req.content)
            cha = (than.get("parents") or [None])[0]
            ma = f"tm-{len(self.thumuc) + 1}"
            self.thumuc[(than["name"], cha)] = ma
            return httpx.Response(200, json={"id": ma})
        return httpx.Response(404)


class KiemT121a08(NenP7):
    def tep(self, co=3 * 1024 * 1024 + 7):
        p = self.dl / "tam_kho_thu.bin"
        p.write_bytes(b"\x01" * co)
        return p

    def goi_kho(self, gia, tep, h15="01M9H15KHOTHU0000000000000"):
        with mock.patch.object(drive, "dang_noi", return_value=True), mock.patch.object(drive, "_ma", return_value="gia"):
            return drive.day_tep_kho(tep, "BaoCao.xlsx", h15, self.dl, client=httpx.Client(transport=httpx.MockTransport(gia)))

    def test_tra_ma_drive_vao_thumuc_kho(self):
        gia, tep = DriveGia(), self.tep()
        self.assertEqual(self.goi_kho(gia, tep), "drive-tep-1")
        goc = gia.thumuc[(drive.THUMUC_KHO, None)]
        con = gia.thumuc[("01M9H15KHOTHU0000000000000", goc)]                     # IGM360_Khotailieu/<mã H15>
        self.assertEqual(gia.tai, [{"name": "BaoCao.xlsx", "parents": [con]}])
        self.assertEqual(gia.put_byte, tep.stat().st_size)
        self.assertEqual(gia.put_do_dai, str(tep.stat().st_size))                  # cỡ đặt theo tệp, không chunked
        self.assertTrue(tep.exists())                                              # không xóa tệp của bên gọi
        self.assertEqual(self.goi_kho(gia, tep), "drive-tep-1")                    # lần 2: thư mục có sẵn, không tạo thêm
        self.assertEqual(len(gia.thumuc), 2)

    def test_khong_doc_ca_tep(self):
        gia, tep = DriveGia(), self.tep()
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("đọc cả tệp vào bộ nhớ")):
            self.assertEqual(self.goi_kho(gia, tep), "drive-tep-1")
        self.assertEqual(gia.put_byte, tep.stat().st_size)

    def test_loi_nem_lai_giu_tep(self):
        gia, tep = DriveGia(loi_put=True), self.tep()
        with self.assertRaises(httpx.HTTPStatusError):
            self.goi_kho(gia, tep)
        self.assertTrue(tep.exists())

    def test_chua_noi(self):
        with mock.patch.object(drive, "dang_noi", return_value=False):
            with self.assertRaises(LookupError):
                drive.day_tep_kho(self.tep(10), "a.pdf", "H15", self.dl, client=httpx.Client(transport=httpx.MockTransport(DriveGia())))

    def test_hang_cho_saoluu_khong_cham_b02(self):
        nguon = (Path(drive.__file__)).read_text(encoding="utf-8")
        ham = nguon[nguon.index("def _day_hang_cho"):nguon.index("def _ghi_loi_xoa")]
        self.assertIn("day_mot_tep(c, h, tep, _ten_tren_drive(tep), cha)", ham)
        self.assertNotIn("filegoc", ham)                                           # M01 sao lưu không ghi B02
        self.assertNotIn("read_bytes", nguon)


if __name__ == "__main__":
    unittest.main()
