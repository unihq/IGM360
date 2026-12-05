"""Bài kiểm 0.11.0 P17 T8-05 – thẻ tệp trong tin đã gửi (QĐ448 TC_teptin; PD61; CDA PT-T805-TEPTIN, phiếu 23 mục 54;
CPO HOI-T805-BAICU cách B: `tep_json` giữ nguyên {ma_tep, ten, co}, mã lượt tra ở G02 qua `tin_hoi_id`).

Hợp đồng 02 đầu: A31 POST /api/trochuyen → `hoi.tep` · màn xem GET /api/trochuyen/{id} → `tinnhan[i].tep` của vai "nguoi"
= [{ten, co, con}] (không `ma_tep`, `luot`, đường dẫn); `con` = tệp còn trong thư mục lượt. Tin "ai" không đổi.
Dữ liệu tạm, CLI giả (giả `congai.goi`), 0 mạng, 0 ghi `/dulieu` thật.
"""
import json
import shutil
import unittest
from unittest import mock
from urllib.parse import quote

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
        self.assertEqual({k for x in json.loads(tep[0][0]) for k in x}, {"ma_tep", "ten", "co"})   # cách B: tep_json giữ nguyên

    def test_xoa_thumuc_luot_con_false(self):
        a = self.tai(b"abc", "Ghi chu.txt")
        kq, ma_luot = self.gui("Xem tệp", [a])
        shutil.rmtree(loidan.thumuc_luot(ma_luot, self.dl))
        self.assertEqual(self.xem(kq["hoithoai_id"])[0]["tep"], [{"ten": "Ghi chu.txt", "co": 3, "con": False}])

    def test_xoa_mot_tep_chi_the_do_false(self):
        a = self.tai(b"mot", "A.txt")
        b = self.tai(b"hai", "B.xlsx")
        kq, ma_luot = self.gui("Hai tệp", [a, b])
        (loidan.thumuc_luot(ma_luot, self.dl) / (a + ".txt")).unlink()
        self.assertEqual([t["con"] for t in self.xem(kq["hoithoai_id"])[0]["tep"]], [False, True])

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

    def test_hai_cuoc_khong_lan_luot(self):
        a = self.tai(b"1", "Mot.txt")
        k1, l1 = self.gui("Cuộc 1", [a])
        b = self.tai(b"22", "Hai.txt")
        k2, _ = self.gui("Cuộc 2", [b])
        shutil.rmtree(loidan.thumuc_luot(l1, self.dl))
        self.assertFalse(self.xem(k1["hoithoai_id"])[0]["tep"][0]["con"])
        self.assertTrue(self.xem(k2["hoithoai_id"])[0]["tep"][0]["con"])

    def test_g02_mat_dong_con_false(self):
        a = self.tai(b"g", "G.txt")
        kq, _ = self.gui("Mất G02", [a])
        self.sql("Viecnen", "DELETE FROM viecnen")
        self.assertEqual(self.xem(kq["hoithoai_id"])[0]["tep"], [{"ten": "G.txt", "co": 1, "con": False}])

    def test_tep_tin_nguoi_chan_ma_sai(self):
        ra = trochuyen._tep_tin_nguoi([{"ma_tep": "../x", "ten": "a.txt", "co": "3"}, "rac", {"ten": "b", "co": "x"}],
                                      "../ngoai", self.dl)
        self.assertEqual(ra, [{"ten": "a.txt", "co": 3, "con": False}, {"ten": "b", "co": 0, "con": False}])
        self.assertEqual(trochuyen._tep_tin_nguoi("khong phai json", None, self.dl), [])


if __name__ == "__main__":
    unittest.main()
