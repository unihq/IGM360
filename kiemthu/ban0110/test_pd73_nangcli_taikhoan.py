"""Bài kiểm 0.11.0 PD73 (Phần P6c; CPO DIEM04-CHOT; CDA PT-QD693c điểm (4)) – bản sửa lỗi có từ trước.

Lỗi: bước kiểm bản CLI mới (kiểm đăng nhập + gọi ngắn; PTD-14 mục 5, QĐ263, QĐ351) gắn cứng tài khoản 01
(`nangcli.py` 214, 242–246 ở d9a2bc5): Chủ gỡ tài khoản 01, còn tài khoản 02 đang dùng thì bước kiểm bị bỏ qua mãi.
Sửa: dùng tài khoản gói đầu tiên còn dùng được (G06 'dung', theo `thu_tu`) đã đăng nhập; tài khoản 01 chưa có dòng G06
vẫn xét đầu tiên như cũ. 0 cột, 0 chữ mới. Giả tiến trình như test_y46: KHÔNG gọi npm, CLI, hãng thật.
"""
import os
from unittest import mock

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, dangnhap_goi, nangcli
from kiemthu.ban084 import test_y46 as y46   # nhập cả mô-đun: bộ tìm bài không chạy lại bài của test_y46


class KiemTaiKhoanKiem(y46.Nen):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_CLAUDE": str(self.dl / "claude_goc"),
                                                       "IGM360_THUMUC_CHATGPT": str(self.dl / "codex_goc")}))

    def g06(self, tk, trangthai, uutien, goi="claude"):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            ma = dangnhap_goi.ma_nguon(goi, tk)
            cn.execute("INSERT INTO nguon_ai (id, ma, ten, loai, hang, uutien, trangthai, cach_goi, hieuluc_tu, phienban,"
                       " nguoi_khai, tao_luc, dungchung) VALUES (?, ?, ?, 'goi', ?, ?, ?, 'cli', '2026-11-29', 1,"
                       " 'hethong', '2026-11-29T00:00:00+07:00', 1)",
                       (f"g06_{goi}_{tk}", ma, ma, dangnhap_goi.GOI[goi]["hang"], uutien, trangthai))
            cn.commit()
        finally:
            cn.close()

    def da_noi(self, *tk_noi):
        self.trang_thai.side_effect = lambda goi, tk, bo_nho=False: {"da_noi": tk in tk_noi}

    def lenh_auth(self, chay):
        return [(l, e) for l, e in zip(chay.lenh, chay.env) if l[1:] == ["auth", "status", "--json"]]

    def test_pd73_go_01_con_02_van_kiem(self):
        self.g06(1, "ngung", 1)
        self.g06(2, "dung", 2)
        self.da_noi(1, 2)   # tài khoản 01 còn tệp đăng nhập nhưng đã gỡ (G06 'ngung') → không dùng
        with mock.patch.object(congai, "_goi_claude", return_value={}) as g:
            kq, chay = self.nang(ngay=True)
        self.assertEqual(kq["kq"], "dat")
        auth = self.lenh_auth(chay)
        self.assertEqual(len(auth), 1)                                         # bước kiểm đăng nhập vẫn chạy
        self.assertTrue(auth[0][1]["CLAUDE_CONFIG_DIR"].endswith("taikhoan_02"), auth[0][1].get("CLAUDE_CONFIG_DIR"))
        g.assert_called_once()
        self.assertEqual(g.call_args.args[0], 2)                               # gọi ngắn bằng tài khoản 02

    def test_pd73_theo_thu_tu_uutien(self):
        self.g06(1, "dung", 5)
        self.g06(2, "dung", 3)
        self.da_noi(1, 2)
        self.assertEqual(nangcli._tk_kiem("claude", self.dl), 2)               # thu_tu: uutien nhỏ đứng trước

    def test_pd73_01_chua_co_dong_g06_van_dung_01(self):
        self.da_noi(1)   # đăng nhập lúc cài máy (bước 2.04), chưa có dòng G06
        with mock.patch.object(congai, "_goi_claude", return_value={}) as g:
            kq, chay = self.nang(ngay=True)
        self.assertEqual(kq["kq"], "dat")
        auth = self.lenh_auth(chay)
        self.assertEqual(len(auth), 1)
        self.assertEqual(auth[0][1].get("CLAUDE_CONFIG_DIR"), os.environ.get("CLAUDE_CONFIG_DIR"))   # 01: thư mục mặc định
        self.assertEqual(g.call_args.args[0], 1)

    def test_pd73_khong_tai_khoan_nao_dang_nhap_bo_qua(self):
        self.g06(1, "ngung", 1)
        self.g06(2, "dung", 2)
        self.da_noi()
        with mock.patch.object(congai, "_goi_claude", side_effect=AssertionError("không được gọi hãng")):
            kq, chay = self.nang(ngay=True)
        self.assertEqual(kq["kq"], "dat")
        self.assertEqual(self.lenh_auth(chay), [])                             # chỉ --version như cũ
        self.assertIsNone(nangcli._tk_kiem("claude", self.dl))

    def test_pd73_chatgpt_02_kiem_app_server(self):
        """CDA SOAT-PD73-74-KQ N3: ChatGPT gỡ 01, còn 02 → `login status` với CODEX_HOME tài khoản 02, gọi ngắn exec +
        `kiem_app_server` đều nhận số 2."""
        self.g06(1, "ngung", 1, "chatgpt")
        self.g06(2, "dung", 2, "chatgpt")
        self.da_noi(1, 2)
        with mock.patch.object(congai, "_goi_chatgpt", return_value={}) as g,                 mock.patch.object(congai, "kiem_app_server", return_value="ok") as a:
            kq, chay = self.nang(goi="chatgpt", npm={"ban": "0.173.0"}, ngay=True)
        self.assertEqual(kq["kq"], "dat", kq)
        dn = [(l, e) for l, e in zip(chay.lenh, chay.env) if l[1:] == ["login", "status"]]
        self.assertEqual(len(dn), 1)
        self.assertTrue(dn[0][1]["CODEX_HOME"].endswith("taikhoan_02"), dn[0][1].get("CODEX_HOME"))
        self.assertEqual(g.call_args.args[0], 2)
        a.assert_called_once()
        self.assertEqual(a.call_args.args[0], 2)

    def test_pd73_goi_khac_khong_lan(self):
        self.g06(1, "ngung", 1)
        self.g06(2, "dung", 2)
        self.da_noi(1, 2)
        self.assertEqual(nangcli._tk_kiem("chatgpt", self.dl), 1)              # ChatGPT chưa có dòng G06: 01 như cũ


if __name__ == "__main__":
    import unittest
    unittest.main()
