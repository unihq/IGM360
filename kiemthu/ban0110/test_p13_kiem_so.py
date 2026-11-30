"""Bài kiểm 0.11.0 P13 T3-02 – kiểm số bản tóm ở máy chủ, 0 lượt AI (CDA PTD-23 mục 3 (2), 10 (8); CPO C3a-TL (6); CDO N38).

Mẫu chung: số (kèm `.` `,` và đơn vị liền sau), ngày dd/mm/yyyy, giờ HH:MM, tên tệp <chữ>.<đuôi>, mã chữ hoa + số
`[A-ZĐ]{1,6}[-_]?\\d+` (bắt "QĐ725"); so sau khi chuẩn chữ ("1.234,5" = "1234,5"). Thiếu → nối mục "## Chi tiết giữ
nguyên văn" (mỗi dòng "- … (lượt {số})", ≤ 2.000 ký tự); vẫn thiếu chỗ → không dùng bản tóm (không ghi H07). Không dò tên
người. Khuôn 06 tiêu đề cố định (N34).
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, chu_tin, hai_trang_thai
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import lichsu
from maychu.hethong.mohinh import danhmuc_mohinh as dm


def doan(*noi):
    return [{"id": f"t{i}", "vai": "nguoi" if i % 2 == 0 else "ai", "noidung": n, "luot": i // 2 + 1}
            for i, n in enumerate(noi)]


class KiemKiemSo(unittest.TestCase):
    def test_thieu_so_noi_chi_tiet(self):
        d = doan("Tổng nhập kho tháng này là 1.234,5 kg, chốt theo biên bản.", "Đã ghi nhận.")
        kq = lichsu.kiem_ban_tom(ban_tom(), d)
        self.assertIsNotNone(kq)
        self.assertTrue(kq.startswith(ban_tom()))
        self.assertIn("\n## Chi tiết giữ nguyên văn\n- Tổng nhập kho tháng này là 1.234,5 kg, chốt theo biên bản. (lượt 1)",
                      kq)
        self.assertTrue(lichsu.dung_khuon(kq))

    def test_du_giu_nguyen(self):
        d = doan("Tổng nhập kho là 1.234,5 kg.", "Đã ghi nhận.")
        for ban in (ban_tom("- Nhập kho 1.234,5 kg (lượt 1)"), ban_tom("- Nhập kho 1234,5 kg (lượt 1)"),
                    ban_tom("- Nhập kho 1234,5kg (lượt 1)")):
            with self.subTest(ban=ban[-30:]):
                self.assertEqual(lichsu.kiem_ban_tom(ban, d), ban)     # "1.234,5" và "1234,5" coi là 01

    def test_so_gan_dung_khong_tinh(self):
        d = doan("Đơn giá 125 USD.", "Ghi.")
        self.assertNotEqual(lichsu.kiem_ban_tom(ban_tom("- Đơn giá 1250 USD (lượt 1)"), d), ban_tom("- Đơn giá 1250 USD (lượt 1)"))
        self.assertNotEqual(lichsu.kiem_ban_tom(ban_tom("- Đơn giá 125 (lượt 1)"), d), ban_tom("- Đơn giá 125 (lượt 1)"))

    def test_mau_chung(self):
        d = doan("Theo QĐ725 và PD-16, họp ngày 30/11/2026 lúc 06:46, tệp Baocao_Thang.xlsx; tăng 12% so với SKU_88.",
                 "Rõ.")
        ct = [x["chu"] for x in lichsu.chi_tiet(d)]
        for x in ("QĐ725", "PD-16", "30/11/2026", "06:46", "Baocao_Thang.xlsx", "12%", "SKU_88"):
            self.assertIn(x, ct)
        self.assertNotIn("2026", ct)          # 01 chỗ chỉ thuộc 01 loại (ngày không tách thành số)
        self.assertNotIn("16", ct)

    def test_khong_do_ten_nguoi(self):
        d = doan("Chị Lan bên kho Hải Phòng gửi lời chào.", "Vâng.")
        self.assertEqual(lichsu.chi_tiet(d), [])
        self.assertEqual(lichsu.kiem_ban_tom(ban_tom(), d), ban_tom())

    def test_qua_2000_bo(self):
        noi = [f"Mục {i}: {i * 1000 + 7} đ, ghi chú đầy đủ để câu dài hơn một chút cho đủ cỡ." for i in range(1, 120)]
        d = doan(*noi)
        self.assertIsNone(lichsu.kiem_ban_tom(ban_tom(), d))

    def test_qua_2000_theo_cau_thu_chi_tiet(self):
        """Câu chứa dài quá 2.000 ký tự cộng lại nhưng chi tiết gọn thì vẫn nối được (chỉ ghi chi tiết)."""
        noi = [f"Mục ghi số {i * 1000 + 7} đ" + ", lời diễn giải thêm" * 6 + "." for i in range(1, 40)]
        kq = lichsu.kiem_ban_tom(ban_tom(), doan(*noi))
        self.assertIsNotNone(kq)
        muc = kq.split("## Chi tiết giữ nguyên văn\n", 1)[1]
        self.assertLessEqual(len("## Chi tiết giữ nguyên văn\n" + muc), lichsu.CHITIET_TOIDA)
        self.assertIn("- 1007 đ (lượt 1)", muc)

    def test_sai_khuon(self):
        d = doan("Không số.", "Rõ.")
        self.assertIsNone(lichsu.kiem_ban_tom("- Ý không theo khuôn", d))
        dao = ban_tom().split("\n")
        dao[0], dao[2] = dao[2], dao[0]
        self.assertIsNone(lichsu.kiem_ban_tom("\n".join(dao), d))               # sai thứ tự 06 mục
        self.assertIsNone(lichsu.kiem_ban_tom("", d))


class KiemKiemSoQuaTom(NenP13):
    """Đường `tom` thật: bản tóm thiếu số → H07 có mục chi tiết; thiếu quá 2.000 → không ghi H07."""

    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        dm.danh_sach()

    def sua_tin(self, tin_id, noidung):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE tinnhan SET noidung = ? WHERE id = ?", (noidung, tin_id))
        finally:
            cn.close()

    def test_thieu_noi_vao_h07(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), self.cli_gia():
                ht, tin = self.cuoc(30)
                self.sua_tin(tin[2]["id"], chu_tin(2, "nguoi") + " Số chốt: 1.234,5 kg.")
                r = lichsu.tom(ht, 50_000, self.dl)       # tom gọi thẳng (việc tóm không tự xét cờ – nơi gọi xét)
                self.assertEqual(r, "da_tom")
                tt = self.h07(ht)[0]
                self.assertTrue(tt.startswith(ban_tom() + "\n## Chi tiết giữ nguyên văn\n"))
                self.assertIn("Số chốt: 1.234,5 kg. (lượt 2)", tt)

    def test_thieu_qua_2000_khong_ghi(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, tin = self.cuoc(30)
            for i in range(0, 40):
                self.sua_tin(tin[i]["id"], chu_tin(i // 2 + 1, tin[i]["vai"], 900)
                             + " " + " ".join(f"mã KHO{i * 100 + j} giá {i * 100 + j}.{j}5 USD." for j in range(1, 6)))
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "thieu")
            self.assertEqual(self.h07(ht), (None, None))


if __name__ == "__main__":
    unittest.main()
