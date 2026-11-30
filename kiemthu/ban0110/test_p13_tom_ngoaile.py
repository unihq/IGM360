"""Bài kiểm 0.11.0 P13 – CDA SOAT-C3a-LAI ghi nhận (ii) (phiếu 23 mục 11.1): `lichsu._tom_ghi` gặp ngoại lệ (vd. lỗi ghi
H07 sau khi đã gọi AI tóm) phải ghi dấu lỗi như kết quả 'loi' (qua `_ghi_loi`, E-C3a-1) → lượt sau không gọi lại AI ngay.
Cả 02 trạng thái cờ ở đường tóm nền sau lượt. CLI giả, 0 lượt AI thật, dữ liệu tạm.
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, hai_trang_thai
from maychu.hethong.mohinh import lichsu
from maychu.hethong.mohinh import danhmuc_mohinh as dm


class KiemTomNgoaiLe(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        dm.danh_sach()

    def test_ngoai_le_ghi_dau_loi(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia(), \
                mock.patch.object(lichsu, "kiem_ban_tom", side_effect=RuntimeError("lỗi ghi")):
            ht, _ = self.cuoc(60)
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "loi")                # không ném lỗi ra ngoài
            self.assertEqual(lichsu._LOI[ht]["lan"], 1)
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "cho_dai_them")       # cùng mốc, chưa dài thêm N
            self.assertEqual(len(self.cau_tom), 1)                                  # 01 lần gọi AI tóm

    def test_ngoai_le_nen_ba_luot(self):
        """Tóm nền sau lượt gặp ngoại lệ 03 lượt liền → ≤ 01 lần gọi AI tóm (cờ TẮT: 0)."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia(), \
                    mock.patch.object(lichsu, "kiem_ban_tom", side_effect=RuntimeError("lỗi ghi")):
                lichsu._LOI.clear()
                self.cau_tom.clear()
                ht, _ = self.cuoc(40)
                for _ in range(3):
                    t = lichsu.sau_luot(ht, {"N": 50_000, "co_congcu": True, "cuoc_nen": True}, self.dl)
                    if t is not None:
                        t.join(10)
                self.assertEqual(len(self.cau_tom), 1 if bat else 0)


if __name__ == "__main__":
    unittest.main()
