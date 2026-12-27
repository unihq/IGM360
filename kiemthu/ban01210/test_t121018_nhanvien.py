"""0.12.10 T1210-18 (QĐ1129): hộp Thêm nhân viên có ô Tình trạng, Ngày nghỉ việc thì lưu đúng như đã nhập; để trống như cũ; giá trị sai vẫn từ chối."""
import unittest

from kiemthu.ban0126.test_t12601_bomachung import U, H, NenBMC
from maychu.dulieu import muigio

HN = muigio.hom_nay()


class KiemThemNhanVien(NenBMC):
    def them(self, ten, http=200, **o):
        r = self.c.post(U + "/nhanvien", json={"ten": ten, **o}, headers=H)
        self.assertEqual(r.status_code, http, r.text)
        return r.json() if http == 200 else r.json()["detail"]

    def dong(self, ma):
        return tuple(self.sql(f"SELECT tinhtrang, ngay_nghiviec, hieuluc_tu FROM nhanvien WHERE ma = '{ma}'")[0])

    def test_luu_dung_nhu_da_nhap(self):
        for ten, o, tt, ngay in (("Mai Lan", {"tinhtrang": "danglam"}, "danglam", None), ("Quốc Bảo", {"tinhtrang": "danghi"}, "danghi", None),
                                 ("Thu Hà", {"tinhtrang": "danghi", "ngay_nghiviec": "2026-11-30"}, "danghi", "2026-11-30"),
                                 ("Đức Phú", {"ngay_nghiviec": "2099-01-31"}, "danglam", "2099-01-31")):
            with self.subTest(o):
                self.assertEqual(self.dong(self.them(ten, **o)["ma"]), (tt, ngay, HN))          # ngày hiệu lực không suy từ ngày nghỉ

    def test_de_trong_nhu_cu(self):
        for ten, o in (("Mai Lan", {}), ("Quốc Bảo", {"tinhtrang": "", "ngay_nghiviec": ""}), ("Thu Hà", {"tinhtrang": None, "ngay_nghiviec": None})):
            with self.subTest(o):
                self.assertEqual(self.dong(self.them(ten, **o)["ma"]), ("danglam", None, HN))

    def test_gia_tri_sai_van_tu_choi(self):
        for o, truong in (({"tinhtrang": "nghiphep"}, "tinhtrang"), ({"tinhtrang": 1}, "tinhtrang"), ({"ngay_nghiviec": "30/11/2026"}, None), ({"ngay_nghiviec": "2026-02-30"}, None)):
            with self.subTest(o):
                d = self.them("Mai Lan", 422, **o)
                self.assertEqual(d["loi"], "sai_truong")
                if truong:
                    self.assertEqual(d["truong"], truong)
        self.assertEqual(self.sql("SELECT count(*) FROM nhanvien")[0][0], 0)

    def test_hoi_ten_gan_giong_roi_luu_van_giu_du(self):
        a = self.them("Mai Lan")
        o = {"tinhtrang": "danghi", "ngay_nghiviec": "2026-11-30"}
        self.assertEqual(self.them("mai lan", 409, **o)["loi"], "ten_gan_giong")
        self.assertEqual(self.dong(self.them("mai lan", da_hoi=[a["ma"]], **o)["ma"]), ("danghi", "2026-11-30", HN))

    def test_danh_muc_khac_khong_nhan_o_nay(self):
        for ten in ("shop", "kho"):
            r = self.c.post(f"{U}/{ten}", json={"ten": "A1", "tinhtrang": "danglam"}, headers=H)
            self.assertEqual((r.status_code, r.json()["detail"]["truong"]), (422, "tinhtrang"), ten)


if __name__ == "__main__":
    unittest.main()
