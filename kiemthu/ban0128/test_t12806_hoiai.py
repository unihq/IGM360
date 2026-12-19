"""Bài kiểm 0.12.8 T128-06 (phần máy chủ) – "Hỏi AI về tệp này" từ Cổng nạp (QĐ888, QĐ891).

Đường gọi thật: lô → chỗ chờ tệp đính kèm (cùng dạng trả với đường tải tệp của Trò chuyện) → gửi tin kèm `ma_tep` → tệp nằm
trong thư mục lượt. Drive giả, AI giả, 0 mạng, 0 CLI; số giả, tên giả."""
import unittest
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from maychu.hethong.mohinh import trochuyen
from maychu.ketnoi import drive


class KiemHoiAI(NenNap):
    def hoi(self, lo, c=None):
        return (c or self.c).post(f"/api/congnap/lo/{lo}/hoi_ai", headers=H)

    def cho(self):
        p = self.dl / "tam_luot" / "_cho"
        return sorted(x.name for x in p.rglob("*") if x.is_file()) if p.is_dir() else []

    def test_tra_dung_dang_tep_dinh_kem(self):
        for ten, than, nhom in (("so.csv", "Mã,Số\nA1,5\n".encode(), "a"), ("ghi chú.md", b"# a", "b"), ("gia.exe", b"MZ\0\1", "c")):
            with self.subTest(ten):
                r0 = self.nap(ten, than).json()
                self.assertEqual(r0["nhom"], nhom)
                r = self.hoi(r0["lonap_id"])
                self.assertEqual(r.status_code, 200, r.text)
                a04 = self.c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": "x"}).json()
                self.assertEqual(r.json(), {**a04, "ten": ten})
        self.assertEqual(len(self.cho()), 6)
        b02 = self.b02()
        self.assertEqual({x[6] for x in b02}, {"da_day"})
        self.assertEqual(self.tep_tam(), [])
        dong = [x for x in self.f04("congnap") if x[1] == "hoi_ai"]
        self.assertEqual(len(dong), 3)
        self.assertNotIn("ghi chú", str(dong))

    def test_gui_tin_kem_tep(self):
        """Tệp từ Cổng nạp đi đúng đường tệp kèm: nằm trong thư mục lượt, AI nhận danh sách tệp; dọn theo vòng đời lượt."""
        than = "Mã,Số\nA1,5\n".encode()
        kem = self.hoi(self.nap("so.csv", than).json()["lonap_id"]).json()
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"noidung": "Tổng là bao nhiêu?", "tep": [kem["ma_tep"]]}, headers=H)
            self.assertEqual(r.status_code, 200, r.text)
        k = goi.call_args.kwargs
        self.assertEqual((self.dl / "tam_luot" / k["ma_luot"] / (kem["ma_tep"] + ".csv")).read_bytes(), than)
        self.assertIn("so.csv", k["tep"]["ds"])
        self.assertIn("A1,5", k["tep"]["chen"])
        self.assertEqual(self.cho(), [])

    def test_quyen_va_loi(self):
        lo = self.nap("a.txt", b"x").json()["lonap_id"]
        self.assertEqual((self.hoi("KHONGCO").status_code, self.hoi("KHONGCO").json()["detail"]), (404, {"loi": "khong_co"}))
        with mock.patch.object(drive, "tai_tep", side_effect=OSError("mạng giả lỗi")):
            r = self.hoi(lo)
        self.assertEqual((r.status_code, r.json()["detail"]), (502, {"loi": "drive_loi"}))
        (ma,) = self.gia.tep
        self.gia.tep[ma] = b"da bi sua"
        self.assertEqual(self.hoi(lo).json()["detail"], {"loi": "lech_bam"})
        self.assertEqual(self.hoi(lo).json()["detail"], {"loi": "chua_co_bangoc"}, "bản gốc hỏng: chờ nạp lại")
        self.nap("a.txt", b"x")
        with mock.patch.object(trochuyen, "dat_tep_cho", side_effect=OSError("đĩa đầy giả")):
            r = self.hoi(lo)
        self.assertEqual((r.status_code, r.json()["detail"]), (400, {"loi": "loi_luu"}))
        self.noi.return_value = False
        self.assertEqual((self.hoi(lo).status_code, self.hoi(lo).json()["detail"]), (409, {"loi": "chua_noi_drive"}))
        self.noi.return_value = True
        c = self.khach("nhanvien")
        self.assertEqual((self.hoi(lo, c).status_code, self.hoi(lo, c).json()["detail"]), (403, {"loi": "khong_quyen"}))
        with mock.patch("maychu.hethong.taikhoan.quyen.duoc_phep", return_value=True):   # GĐ 2: người khác không nạp → không thấy lô
            self.assertEqual(self.hoi(lo, c).json()["detail"], {"loi": "khong_co"})
        self.assertEqual((self.cho(), self.tep_tam()), ([], []))


if __name__ == "__main__":
    unittest.main()
