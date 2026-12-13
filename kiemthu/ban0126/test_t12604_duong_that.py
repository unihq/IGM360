"""Bài kiểm 0.12.6 T126-04 – Kiểm và thử thật 0.12.6 (QĐ738 (1), QĐ786; L-C1-1; phiếu tác động 25 mục 4, 9.4).

- Mỗi đường gọi của T126-01 (`/api/bomachung/*`) và T126-03 (`/api/tygia/*`) có ≥ 01 lời gọi máy chủ thật qua TestClient.
  Danh sách đường lấy thẳng từ `api.router`: thêm đường mới mà chưa thêm vào bài này → bài đỏ.
- Tỷ giá dùng đầu trả giả (`tygia._tai`), 0 mạng: suốt lượt rà, mọi lần mở kết nối ra ngoài máy đều bị chặn và báo lỗi.
- Màn 06, 07 khổ 390 có trong bộ đo giao diện (danh sách màn, danh sách khổ của `kiemthu/giaodien/ca_giaodien.mjs`).
"""
import re
import socket
import unittest
from unittest import mock

from kiemthu.ban0126.test_t12603_tygia import H, NenTG
from maychu.dulieu import muigio
from maychu.web import api

GOC = __import__("pathlib").Path(__file__).resolve().parents[2]
TIEN_TO = ("/api/bomachung", "/api/tygia")
THAOTAC = "/api/bomachung/{danhmuc}/{dong_id}/{thaotac}"


def duong_may_chu() -> set:
    """(phương thức, đường) của T126-01, T126-03 lấy từ router thật."""
    ra = set()
    for r in api.router.routes:
        p = getattr(r, "path", "")
        if p.startswith(TIEN_TO):
            ra |= {(m, p) for m in (r.methods or set()) - {"HEAD", "OPTIONS"}}
    return ra


def thaotac_may_chu() -> set:
    """Các thao tác `bmc_thaotac` nhận (khóa của bảng hàm trong mã)."""
    nguon = (GOC / "maychu/web/api.py").read_text(encoding="utf-8")
    than = nguon.split("def bmc_thaotac(")[1].split("\n\n\n")[0]
    return set(re.findall(r'^\s+"(\w+)": lambda', than, re.M))


class KiemDuongThat(NenTG):
    def setUp(self):
        super().setUp()
        self.da_goi = set()
        self.thaotac = set()
        self.mo_mang = 0

        goc_noi, goc_tao = socket.socket.connect, socket.create_connection

        def ra_ngoai(dc) -> bool:   # vòng lặp sự kiện của TestClient tự nối 01 cặp ổ cắm nội bộ 127.0.0.1 – cho qua
            return not (isinstance(dc, tuple) and str(dc[0]) in ("127.0.0.1", "::1", "localhost"))

        def noi(sock, dc, *a, **k):
            if ra_ngoai(dc):
                self.mo_mang += 1
                raise OSError("bài T126-04: không mở kết nối mạng")
            return goc_noi(sock, dc, *a, **k)

        def tao(dc, *a, **k):
            if ra_ngoai(dc):
                self.mo_mang += 1
                raise OSError("bài T126-04: không mở kết nối mạng")
            return goc_tao(dc, *a, **k)
        self.enterContext(mock.patch.object(socket.socket, "connect", noi))
        self.enterContext(mock.patch.object(socket, "create_connection", tao))

    def gui(self, pt, mau, that, body=None, ma=200):
        r = (self.c.get(that, headers=H) if pt == "GET" else self.c.post(that, json=body or {}, headers=H))
        self.assertEqual(r.status_code, ma, f"{pt} {that}: {r.text}")
        self.da_goi.add((pt, mau))
        return r.json()

    def bo_ma_chung(self):
        U = "/api/bomachung"
        self.gui("GET", U, U)
        a = self.gui("POST", U + "/{danhmuc}", U + "/sku", {"ten": "Nho xanh", "loai": "hang"})
        self.assertEqual(self.gui("GET", U + "/{danhmuc}", U + "/sku")["tong"], 1)
        g = self.gui("POST", U + "/{danhmuc}", U + "/barcode", {"sku_id": a["id"], "barcode": "8934567890123", "hieuluc_tu": "2026-01-01"})
        for tt, dong, body in (("boghep", "/barcode/" + g["id"], {"den_ngay": "2026-06-01"}),
                               ("sua", "/sku/" + a["id"], {"kieu": "loigo", "thaydoi": {"ten": "Nho xanh Úc"}, "phienban": 1}),
                               ("ngung", "/sku/" + a["id"], None), ("dunglai", "/sku/" + a["id"], None)):
            self.gui("POST", THAOTAC, U + dong + "/" + tt, body)
            self.thaotac.add(tt)
        ls = self.gui("GET", U + "/{danhmuc}/{dong_id}/lichsu", U + "/sku/" + a["id"] + "/lichsu")
        self.assertEqual([d["truong"] for d in ls["ds"]][:1], ["them"])
        b = self.gui("POST", U + "/{danhmuc}", U + "/sku", {"ten": "Táo đỏ", "loai": "hang"})
        x = self.gui("POST", THAOTAC, U + "/sku/" + b["id"] + "/xoa")
        self.thaotac.add("xoa")
        self.gui("POST", U + "/{danhmuc}/hoantac", U + "/sku/hoantac", {"dieuchinh_id": x["dieuchinh_id"]})

    def ty_gia(self):
        T, hn = "/api/tygia", muigio.hom_nay()
        th = hn[:7]
        self.gui("POST", T + "/ngay", T + "/ngay", {"ngay": hn, "cap": "MYR/VND", "loai": "mua_chuyenkhoan", "gia": "6326.47"})
        self.gui("POST", T + "/quantri/{thang}", T + "/quantri/" + th, {"cap": "MYR/VND", "gia": "6400"})
        self.gui("POST", T + "/quantri/{thang}/khoa", T + "/quantri/" + th + "/khoa")
        for d in ("", "/ngay", "/thang", "/moinhat"):
            self.gui("GET", T + d, T + d)
        self.gui("POST", T + "/laylai", T + "/laylai")
        self.assertEqual(self.goi, 1)          # lấy lại từ VCB qua đầu trả giả đúng 01 lần

    def test_moi_duong_goi_may_chu_that(self):
        self.bo_ma_chung()
        self.ty_gia()
        self.assertEqual(self.da_goi, duong_may_chu(), "đường mới chưa có lời gọi thật ở bài T126-04 (QĐ738 (1))")
        self.assertEqual(self.thaotac, thaotac_may_chu())
        self.assertEqual(len(self.da_goi), 14)                                    # 06 đường bộ mã chung + 08 đường tỷ giá
        self.assertEqual(self.thaotac, {"sua", "xoa", "ngung", "dunglai", "boghep"})   # 05 thao tác của 01 đường

    def test_ty_gia_dau_tra_gia_khong_mo_mang(self):
        self.ty_gia()
        self.assertEqual(self.mo_mang, 0)      # 0 lần mở kết nối mạng suốt lượt
        with self.assertRaises(OSError):       # chặn thật: thử mở kết nối thì báo lỗi
            socket.create_connection(("vcb.invalid", 443))   # đuôi .invalid dành riêng, không có máy thật; bị chặn trước khi tra tên miền
        self.assertEqual(self.mo_mang, 1)


class KiemKho390(unittest.TestCase):
    def test_man_06_07_kho_390_trong_bo_do(self):
        js = (GOC / "kiemthu/giaodien/ca_giaodien.mjs").read_text(encoding="utf-8")
        man = re.search(r"const MAN = \(process\.env\.MAN \|\| '([^']+)'\)", js).group(1).split(",")
        kho = re.search(r"const KHO_CHON = \(process\.env\.KHO \|\| '([^']+)'\)", js).group(1).split(",")
        self.assertTrue({"06", "07"} <= set(man), man)
        self.assertIn("390", kho)
        self.assertIn("[390, 844, true]", js)                                   # 390 chạy chế độ điện thoại
        self.assertIn("if (BAI.includes('M01H') && kho[2] && t === '07')", js)   # bảng tỷ giá đủ hàng ở khổ điện thoại (T126-03b)


if __name__ == "__main__":
    unittest.main()
