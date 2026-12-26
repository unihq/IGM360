"""Bài kiểm 0.11.0 P17 T8-05 – thẻ tệp trong tin đã gửi (QĐ448 TC_teptin; PD61; CDA PT-T805-TEPTIN, phiếu 23 mục 54;
`tep_json` giữ nguyên {ma_tep, ten, co}; `con` = tệp có thật trên máy chủ, giữ tới khi xóa hẳn cuộc – QĐ1111).

Hợp đồng 02 đầu: A31 POST /api/trochuyen → `hoi.tep` · màn xem GET /api/trochuyen/{id} → `tinnhan[i].tep` của vai "nguoi"
= [{ten, co, con}] (không `ma_tep`, `luot`, đường dẫn); `con` = tệp còn trên máy chủ (QĐ1111). Tin "ai" không đổi.
Dữ liệu tạm, CLI giả (giả `congai.goi`), 0 mạng, 0 ghi `/dulieu` thật.
"""
import json
from datetime import datetime, timedelta
import shutil
import unittest
from unittest import mock
from urllib.parse import quote

from maychu.dulieu import muigio
from maychu.hethong.mohinh import loidan, trochuyen
from kiemthu.ban0110.test_p3_xungho_loidan import NenDl
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap

DAU = {"X-IGM360": "1"}
KHOA = {"ten", "co", "con"}


class KiemT805TepTin(NenDl):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.hethong.taikhoan import phien
        self.sql("Baomat", "UPDATE nguoidung SET trangthai = 'dung' WHERE id = ?", (self.ng,))
        self.c = TestClient(khoidong.app)
        self.c.cookies.set("igm360_phien", phien.tao(self.ng, "x", self.dl))

    def tai(self, than: bytes, ten: str) -> str:
        r = self.c.post("/api/trochuyen/tep", content=than, headers={**DAU, "x-ten-tep": quote(ten)})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["ma_tep"]

    def gui(self, noidung: str, tep: list, ht: str | None = None) -> tuple[dict, str]:
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"hoithoai_id": ht, "noidung": noidung, "tep": tep}, headers=DAU)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json(), goi.call_args.kwargs["ma_luot"]

    def xem(self, ht: str) -> list:
        r = self.c.get("/api/trochuyen/" + ht)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["tinnhan"]

    def test_hai_tep_hai_the_dung_khoa(self):
        a = self.tai(b"\x89PNG anh mau", "Hoadon_Shopee.PNG")
        b = self.tai("ngày,số tiền\n".encode("utf-8"), "Baocao_Nap_Tuan47.csv")
        kq, _ = self.gui("Đối chiếu giúp mình", [a, b])
        mong = [{"ten": "Hoadon_Shopee.PNG", "co": len(b"\x89PNG anh mau"), "con": True},
                {"ten": "Baocao_Nap_Tuan47.csv", "co": len("ngày,số tiền\n".encode("utf-8")), "con": True}]
        self.assertEqual(kq["hoi"]["tep"], mong)                                   # A31 cùng dạng màn xem (CDA (c))
        tin = self.xem(kq["hoithoai_id"])
        nguoi = [t for t in tin if t["vai"] == "nguoi"]
        self.assertEqual(nguoi[0]["tep"], mong)
        for t in nguoi[0]["tep"]:
            self.assertEqual(set(t), KHOA)                                        # không ma_tep, luot, đường dẫn
        than = json.dumps(tin, ensure_ascii=False)
        self.assertNotIn(a, than)
        self.assertNotIn(b, than)
        self.assertNotIn("tam_luot", than)
        tep = self.sql("Bot", "SELECT tep_json FROM tinnhan WHERE vai = 'nguoi'")
        self.assertEqual({k for x in json.loads(tep[0][0]) for k in x}, {"ma_tep", "ten", "co"})   # cách C: tep_json giữ nguyên

    def test_ranh_gioi_giu_giay(self):
        """QĐ1111: không tính theo giờ gửi – quanh mốc 72 giờ cũ, tệp vẫn còn."""
        a = self.tai(b"abc", "Ghi chu.txt")
        kq, _ = self.gui("Xem tệp", [a])
        luc = datetime.fromisoformat(kq["hoi"]["luc"])
        for lech, mong in ((-1, True), (0, True), (1, True), (-60, True), (60, True)):
            with mock.patch.object(muigio, "bay", return_value=luc + timedelta(seconds=loidan.GIU_GIAY + lech)):
                self.assertEqual(self.xem(kq["hoithoai_id"])[0]["tep"], [{"ten": "Ghi chu.txt", "co": 3, "con": mong}], lech)

    def test_mat_thu_muc_luot_va_g02_van_con(self):
        """Hết thư mục lượt, hết dòng việc nền: `con` xét tệp thật ở chỗ giữ của cuộc (QĐ1111)."""
        a = self.tai(b"mot", "A.txt")
        kq, ma_luot = self.gui("Một tệp", [a])
        shutil.rmtree(loidan.thumuc_luot(ma_luot, self.dl))
        self.sql("Viecnen", "DELETE FROM viecnen")
        self.assertEqual(self.xem(kq["hoithoai_id"])[0]["tep"], [{"ten": "A.txt", "co": 3, "con": True}])   # QĐ1111

    def test_tin_ai_va_tin_khong_tep_khong_doi(self):
        a = self.tai(b"x", "X.txt")
        kq, _ = self.gui("Có tệp", [a])
        kq2, _ = self.gui("Không tệp", [], kq["hoithoai_id"])
        self.assertNotIn("tep", kq2["hoi"])
        tin = self.xem(kq["hoithoai_id"])
        for t in tin:
            if t["vai"] == "ai":
                self.assertNotIn("tep", t)                                        # tin AI không tệp: như trước
        self.assertEqual([("tep" in t) for t in tin if t["vai"] == "nguoi"], [True, False])

    def test_tep_tin_nguoi_du_lieu_hong(self):
        noi = ("C" * 20, "T" * 20, self.dl)
        ra = trochuyen._tep_tin_nguoi([{"ma_tep": "../x", "ten": "a.txt", "co": "3"}, "rac", {"ten": "b", "co": "x"}], *noi)
        self.assertEqual(ra, [{"ten": "a.txt", "co": 3, "con": False}, {"ten": "b", "co": 0, "con": False}])   # QĐ1111: không có tệp thật
        self.assertEqual(trochuyen._tep_tin_nguoi([{"ten": "c", "co": 1}], "../x", "", self.dl), [{"ten": "c", "co": 1, "con": False}])
        self.assertEqual(trochuyen._tep_tin_nguoi("khong phai json", *noi), [])


if __name__ == "__main__":
    unittest.main()
