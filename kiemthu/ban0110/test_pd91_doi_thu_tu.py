"""Bài kiểm 0.11.0 P20 – PD91 (S2, S4, QĐ160, C8), PD92 (S3), PD96 (S5): ghi "Thứ tự dùng" bằng `phienban.sua` trong 01
giao dịch; tập sai / tách loại / khóa API trước gói → lỗi, 0 dòng đổi; gỡ rồi đăng nhập lại xuống cuối, gọi lại dòng
đang dùng giữ `uutien`; kiểm bản CLI mới dùng tài khoản đầu theo thứ tự mới."""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p20 import NenP20
from maychu.dulieu import phienban
from maychu.hethong.mohinh import congai, dangnhap_goi, nangcli


class KiemPD91(NenP20):
    def test_pd91_doi_thu_tu(self):
        kq = dangnhap_goi.dat_thu_tu([self.g1, self.c1], self.ng)
        self.assertEqual(kq, {"cu": ["goi_claude_01", "goi_chatgpt_01"], "moi": ["goi_chatgpt_01", "goi_claude_01"]})
        self.assertEqual(self.g06(), [("goi_chatgpt_01", 1, "dung"), ("goi_claude_01", 2, "dung")])
        self.assertEqual([d["id"] for d in congai._nguon()], [self.g1, self.c1])
        # lỗi giữa chừng (dòng 02) → 0 dòng đổi
        that, lan = phienban.sua, []

        def hong(*a, **k):
            lan.append(1)
            if len(lan) == 2:
                raise RuntimeError("hỏng giả")
            return that(*a, **k)
        with mock.patch.object(phienban, "sua", side_effect=hong):
            with self.assertRaises(RuntimeError):
                dangnhap_goi.dat_thu_tu([self.c1, self.g1], self.ng)
        self.assertEqual(self.g06(), [("goi_chatgpt_01", 1, "dung"), ("goi_claude_01", 2, "dung")])

    def test_pd91_tap_sai(self):
        for ds, ma in (([self.c1], "cu"), ([self.c1, self.g1, "khong-co"], "tap_sai"), ([self.c1, self.c1, self.g1], "tap_sai")):
            with self.assertRaises(dangnhap_goi.LoiThuTu) as cm:
                dangnhap_goi.dat_thu_tu(ds, self.ng)
            self.assertEqual(cm.exception.ma_loi, ma, ds)
        self.go(self.g1)
        with self.assertRaises(dangnhap_goi.LoiThuTu) as cm:                  # có nguồn đã gỡ → danh sách cũ
            dangnhap_goi.dat_thu_tu([self.c1, self.g1], self.ng)
        self.assertEqual(cm.exception.ma_loi, "cu")
        self.assertEqual([x[1] for x in self.g06()], [2, 1])

    def test_pd91_tach_loai(self):
        c2 = self.nguon("goi_claude_02", "goi", 3, "anthropic")
        with self.assertRaises(dangnhap_goi.LoiThuTu) as cm:
            dangnhap_goi.dat_thu_tu([self.c1, self.g1, c2], self.ng)               # Claude 1, ChatGPT 1, Claude 2 (S4)
        self.assertEqual(cm.exception.ma_loi, "tach_loai")
        self.assertEqual([x[1] for x in self.g06()], [2, 1, 3])
        self.assertEqual(dangnhap_goi.dat_thu_tu([c2, self.c1, self.g1], self.ng)["moi"],
                         ["goi_claude_02", "goi_claude_01", "goi_chatgpt_01"])

    def test_pd91_khoa_sau_goi(self):
        k = self.nguon("khoa_anthropic_01", "khoa_api", 3, "anthropic")
        with self.assertRaises(dangnhap_goi.LoiThuTu) as cm:
            dangnhap_goi.dat_thu_tu([k, self.c1, self.g1], self.ng)                # C8: không tự xếp lại
        self.assertEqual(cm.exception.ma_loi, "goi_sau_khoa")
        self.assertEqual([x[1] for x in self.g06()], [2, 1, 3])
        dangnhap_goi.dat_thu_tu([self.g1, self.c1, k], self.ng)
        cn_ds = [d["ma"] for d in dangnhap_goi.danh_sach() if d["trangthai"] == "dung"]
        self.assertEqual(cn_ds[-1], "khoa_anthropic_01")                        # QĐ160: gói vẫn trước khóa API


class KiemPD92(NenP20):
    def test_pd92_dang_nhap_lai_xuong_cuoi(self):
        self.go(self.c1)
        self.assertEqual(dangnhap_goi.ghi_nguon("claude", 1, self.dl), self.c1)
        self.assertEqual(self.g06(), [("goi_chatgpt_01", 2, "dung"), ("goi_claude_01", 3, "dung")])
        self.assertEqual([d["id"] for d in congai._nguon(loai_viec="trochuyen")], [self.g1, self.c1])

    def test_pd92_goi_lai_khong_doi(self):
        for _ in range(3):
            dangnhap_goi.ghi_nguon("claude", 1, self.dl)
        self.assertEqual(self.g06(), [("goi_chatgpt_01", 2, "dung"), ("goi_claude_01", 1, "dung")])


class KiemPD96(NenP20):
    def test_pd96_kiem_ban_theo_thutu(self):
        c2 = self.nguon("goi_claude_02", "goi", 3, "anthropic")
        with mock.patch.object(dangnhap_goi, "trang_thai", return_value={"da_noi": True}):
            self.assertEqual(nangcli._tk_kiem("claude", self.dl), 1)
            dangnhap_goi.dat_thu_tu([c2, self.c1, self.g1], self.ng)
            self.assertEqual(nangcli._tk_kiem("claude", self.dl), 2)                # tài khoản đầu theo thứ tự mới


if __name__ == "__main__":
    unittest.main()
