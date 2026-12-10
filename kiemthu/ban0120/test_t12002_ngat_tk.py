"""Bài kiểm 0.12.0 T120-02 (QĐ803, QĐ807; ca CDA phiếu 24 mục 6.3): hãng khóa 01 tài khoản → ngắt RIÊNG tài khoản đó.

- Câu khóa trong LỖI → đúng 01 tài khoản `ngung` (G06), 01 dòng F04 (`congai` / `khoa_tk`, `bichan`), 01 tin chuông
  `tk_khoa:<mã nguồn>` mức Cần xử lý ngay; lượt chuyển sang tài khoản kế theo thứ tự dùng, tài khoản khác giữ `dung`.
- Câu khóa trong CÂU TRẢ LỜI → không ngắt.
- Khởi động lại (xóa mọi nhớ trong bộ nhớ) vẫn `ngung`, không gọi lại tài khoản bị khóa.
- Lỗi lặp 03 lần → vẫn 01 F04, 01 chuông.
- Tài khoản 01 chưa có dòng G06 (đăng nhập lúc cài máy) → tạo dòng rồi `ngung`.
- Kiểm bản CLI mới gặp khóa → ngắt tài khoản, "hoãn" (không tính bản mới hỏng – như hết hạn mức QĐ306).
CLI giả, 0 lượt AI thật.
"""
import unittest
from unittest import mock

from kiemthu.ban075.test_y31 import Nen
from maychu.dulieu import ketnoi
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import congai, khoa_tk, nangcli
from maychu.hethong.mohinh import danhmuc_mohinh as dm

CAU_KHOA = "API Error: 403 This organization has been disabled."
NB = " "


def _ok(chu="được"):
    return {"chu": chu, "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
            "mohinh_bao": None}


class NenKhoa(Nen):
    def setUp(self):
        super().setUp()
        self.c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.c2 = self.nguon("goi_claude_02", "goi", 2, "anthropic")
        dm.danh_sach()
        self.goi_tk = []

    def claude(self, khoa=(1,), tra_loi=None):
        def f(tk, cau, mohinh, cli=None):
            self.goi_tk.append(tk)
            if tk in khoa:
                raise khoa_tk.TaiKhoanBiKhoa(CAU_KHOA)
            return _ok(tra_loi or f"tk{tk}")
        return mock.patch.object(congai, "_goi_claude", side_effect=f)

    def tt(self, ma):
        cn = ketnoi.mo("Viecnen")
        try:
            r = cn.execute("SELECT trangthai, uutien FROM nguon_ai WHERE ma = ?", (ma,)).fetchone()
        finally:
            cn.close()
        return r

    def f04(self):
        cn = ketnoi.mo("Nhatky")
        try:
            return cn.execute("SELECT thamso_tomtat, ketqua, lydo_chan FROM nhatky_thaotac WHERE congcu = 'congai'"
                              " AND lenhcon = 'khoa_tk'").fetchall()
        finally:
            cn.close()

    def chuong(self):
        return [x for x in thongbao.danh_sach()["ds"] if x["loai"] == "tk_khoa"]


class KiemNgat(NenKhoa):
    def test_loi_khoa_ngat_01_tai_khoan_chuyen_tk_ke(self):
        with self.claude():
            kq = congai.goi("hỏi", loai_viec="trochuyen")
        self.assertEqual(kq["chu"], "tk2")                        # lượt chuyển sang tài khoản kế
        self.assertEqual(self.goi_tk, [1, 2])
        self.assertEqual(self.tt("goi_claude_01"), ("ngung", 1))   # giữ `uutien` để bật lại đứng nguyên chỗ
        self.assertEqual(self.tt("goi_claude_02"), ("dung", 2))
        f = self.f04()
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0][:2], ("goi_claude_01", "bichan"))
        self.assertIn("organization has been disabled", f[0][2])
        ch = self.chuong()
        self.assertEqual(len(ch), 1)
        self.assertEqual((ch[0]["muc"], ch[0]["icon"], ch[0]["di"], ch[0]["noi"]), ("do", "lock", "13", "Mô hình AI"))
        self.assertEqual(ch[0]["chu"], f"Gói Claude · Tài{NB}khoản{NB}1 bị{NB}hãng{NB}khóa: đã ngắt, bật{NB}lại ở"
                                       f" Mô{NB}hình{NB}AI")
        cn = ketnoi.mo("Nhatky")
        try:
            g04 = cn.execute("SELECT ketqua, lydo FROM nhatky_ai WHERE nguon_ai_id = ?", (self.c1,)).fetchall()
        finally:
            cn.close()
        self.assertEqual(g04, [("loi", "tk_khoa")])

    def test_cau_tra_loi_co_cau_khoa_khong_ngat(self):
        with self.claude(khoa=(), tra_loi="Khách dán: " + CAU_KHOA):
            congai.goi("hỏi", loai_viec="trochuyen")
        self.assertEqual(self.tt("goi_claude_01")[0], "dung")
        self.assertEqual((self.f04(), self.chuong()), ([], []))

    def test_khoi_dong_lai_van_ngung(self):
        with self.claude():
            congai.goi("hỏi", loai_viec="trochuyen")
        for nho in (congai._HET_MH, congai._KHUNG_HET, congai._TEN_HET, congai._HET_TK, dm._NHO, dm._DANG_TAI):
            nho.clear()   # như khởi động lại: mọi nhớ trong bộ nhớ mất, chỉ còn tệp dữ liệu
        dm.danh_sach()
        self.goi_tk.clear()
        with self.claude():
            congai.goi("hỏi", loai_viec="trochuyen")
        self.assertEqual(self.goi_tk, [2])                        # không gọi lại tài khoản bị khóa
        self.assertEqual(self.tt("goi_claude_01")[0], "ngung")
        self.assertEqual((len(self.f04()), len(self.chuong())), (1, 1))

    def test_loi_lap_03_lan_01_chuong(self):
        self.assertEqual([khoa_tk.ngat("goi_claude_01", CAU_KHOA) for _ in range(3)], [True, False, False])
        self.assertEqual((len(self.f04()), len(self.chuong())), (1, 1))
        self.assertEqual(self.tt("goi_claude_02")[0], "dung")

    def test_tai_khoan_chua_co_dong_g06(self):
        self.assertIsNone(self.tt("goi_chatgpt_01"))
        self.assertTrue(khoa_tk.ngat("goi_chatgpt_01", CAU_KHOA))
        self.assertEqual(self.tt("goi_chatgpt_01")[0], "ngung")
        self.assertEqual(len(self.chuong()), 1)

    def test_f04_che_khoa(self):   # chữ lỗi ghi F04 qua che_loi (CDA KT-QD799)
        khoa = "sk-" + "proj-" + "A" * 40   # ghép lúc chạy
        khoa_tk.ngat("goi_claude_01", CAU_KHOA + " key " + khoa + chr(10) + "z" * 500)
        ly = self.f04()[0][2]
        self.assertNotIn("A" * 40, ly)
        self.assertNotIn(chr(10), ly)
        self.assertLessEqual(len(ly), 300)

    def test_ma_nguon_la_khong_ngat(self):
        self.assertFalse(khoa_tk.ngat("goi_la_01", CAU_KHOA))
        self.assertEqual((self.f04(), self.chuong()), ([], []))

    def test_dang_khoa(self):
        khoa_tk.ngat("goi_claude_01", CAU_KHOA)
        self.assertEqual(set(khoa_tk.dang_khoa()), {"goi_claude_01"})


class KiemBanCliMoi(NenKhoa):
    def test_kiem_ban_moi_gap_khoa_hoan(self):
        with self.claude():
            self.assertEqual(nangcli._kiem_goi_ngan("claude", "claude-moi", tk=1), "hoan")
        self.assertEqual(self.tt("goi_claude_01")[0], "ngung")
        self.assertEqual(len(self.chuong()), 1)

    def test_kiem_congcu_codex_gap_khoa(self):
        self.nguon("goi_chatgpt_01", "goi", 3, "openai")
        congai._CC_DA_CHAY.add("9.9.9")
        with mock.patch.object(congai, "kiem_congcu_as", side_effect=khoa_tk.TaiKhoanBiKhoa(CAU_KHOA)), \
                mock.patch.object(nangcli, "ghi_ket_qua_congcu") as ghi:
            congai._kiem_congcu_nen("9.9.9", 1, "codex-gia")
        ghi.assert_not_called()                                   # chưa kết luận bản – không lưu kết quả
        self.assertNotIn("9.9.9", congai._CC_DA_CHAY)
        self.assertEqual(self.tt("goi_chatgpt_01")[0], "ngung")


if __name__ == "__main__":
    unittest.main()
