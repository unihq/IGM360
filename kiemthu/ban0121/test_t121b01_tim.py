"""Bài kiểm 0.12.1b T121b-01 – hàm tìm kho `chimuc.tim` (QĐ463, QĐ479 L1 L2, QĐ805; CDA phiếu 24 mục 6.5 A1, 6.12 (2), P7).

Tìm không dấu, "đ" khớp "d"; lọc project NGAY TRONG câu SQL (K10) theo danh sách H16 hợp lệ (kho, chưa gỡ, `xong` / `cat`);
tối đa 06 đoạn (L1), sắp theo điểm; độ tin theo cách mã nguồn bên thứ ba `retrieve` (điểm đầu × 0,65 + độ phủ × 0,35) dưới 0,38 → 0 đoạn
(L2); câu rỗng / chỉ dấu câu → 0 đoạn, không lỗi FTS; chỉ mục hỏng → dựng lại rồi tìm.
"""
import sqlite3

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import chimuc, ketnoi, maso


class KiemT121b01(NenP7):
    def setUp(self):
        super().setUp()
        self.h15 = maso.tao()

    def them_h16(self, trangthai="xong", h15=None, go=False):
        h16 = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT OR IGNORE INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')",
                       (h15 or self.h15, self.ng))
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc, go_luc) "
                       "VALUES (?, ?, 'kho', ?, '2026-12-10', ?)", (h16, h15 or self.h15, trangthai, "2026-12-11" if go else None))
        finally:
            cn.close()
        return h16

    def ghi_md(self, h16, chu, h15=None):
        p = self.dl / "bonao" / "chung" / "sources" / (h15 or self.h15) / f"{h16}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(chu, encoding="utf-8")
        return p

    def nap(self, chu, h15=None, **k):
        h16 = self.them_h16(h15=h15, **k)
        self.ghi_md(h16, chu, h15=h15)
        return h16

    def test_khong_dau_va_d(self):
        h16 = self.nap("## trang 1\nDoanh thu tháng 11 tăng 12%.\n\nĐơn hàng đổi trả giảm.\n")
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.tim("chung", "doanh thu thang 11", [self.h15], thumuc=self.dl)
        self.assertEqual([d["h16"] for d in kq["doan"]], [h16])
        self.assertEqual(kq["doan"][0]["tieude"], "trang 1")
        self.assertEqual(kq["doan"][0]["dong_dau"], 2)
        kq = chimuc.tim("chung", "don hang doi tra", [self.h15], thumuc=self.dl)          # "đ" khớp "d"
        self.assertEqual(len(kq["doan"]), 1)
        self.assertIn("Đơn hàng", kq["doan"][0]["noidung"])
        kq = chimuc.tim("chung", "ĐƠN HÀNG", [self.h15], thumuc=self.dl)
        self.assertEqual(len(kq["doan"]), 1)

    def test_loc_project_trong_sql(self):                                            # A1, K10, CDA 6.12 (2)
        khac = maso.tao()
        self.nap("Doanh thu quý 4 của cửa hàng A.\n")
        self.nap("Doanh thu quý 4 của cửa hàng B.\n", h15=khac)
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.tim("chung", "doanh thu quý 4", [self.h15], thumuc=self.dl)
        self.assertEqual(len(kq["doan"]), 1)
        self.assertIn("cửa hàng A", kq["doan"][0]["noidung"])
        self.assertEqual(chimuc.tim("chung", "doanh thu quý 4", [], thumuc=self.dl)["doan"], [])   # cuộc ngoài project
        self.assertEqual(len(chimuc.tim("chung", "doanh thu quý 4", [self.h15, khac], thumuc=self.dl)["doan"]), 2)

    def test_bo_tai_lieu_da_go_va_dang_boc(self):
        go = self.nap("Hợp đồng thuê kho Bình Dương.\n")
        dang = self.nap("Hợp đồng thuê kho Long An.\n", trangthai="xong")
        chimuc.dung_lai("chung", self.dl)
        cn = ketnoi.mo("Bot", self.dl)                                              # gỡ / đang bóc lại SAU khi dựng chỉ mục
        try:
            cn.execute("UPDATE tailieu_gan SET go_luc = '2026-12-11' WHERE id = ?", (go,))
            cn.execute("UPDATE tailieu_gan SET boc_trangthai = 'dang' WHERE id = ?", (dang,))
        finally:
            cn.close()
        self.assertEqual(chimuc.tim("chung", "hợp đồng thuê kho", [self.h15], thumuc=self.dl)["doan"], [])

    def test_cat_van_tim_duoc(self):                                                # DA_VAO_KHO gồm `cat` (QĐ815)
        h16 = self.nap("Bảng giá sỉ năm 2027.\n", trangthai="cat")
        chimuc.dung_lai("chung", self.dl)
        self.assertEqual([d["h16"] for d in chimuc.tim("chung", "bảng giá sỉ", [self.h15], thumuc=self.dl)["doan"]], [h16])

    def test_toi_da_06_doan_sap_theo_diem(self):                                    # QĐ479 L1
        chu = "\n\n".join(f"Chi phí vận chuyển đơn số {i}." for i in range(10))
        chu += "\n\nChi phí vận chuyển và chi phí đóng gói tháng 12.\n"
        self.nap(chu)
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.tim("chung", "chi phí đóng gói", [self.h15], thumuc=self.dl)
        self.assertEqual(len(kq["doan"]), chimuc.SO_DOAN_CHEN)
        self.assertEqual(chimuc.SO_DOAN_CHEN, 6)
        self.assertIn("đóng gói", kq["doan"][0]["noidung"])                          # đoạn khớp đủ từ đứng đầu
        diem = [d["diem"] for d in kq["doan"]]
        self.assertEqual(diem, sorted(diem, reverse=True))
        self.assertTrue(all(0 < x <= 0.98 for x in diem))

    def test_do_tin_duoi_nguong(self):                                              # QĐ479 L2 (mã nguồn bên thứ ba: min_confidence)
        self.assertEqual(chimuc.NGUONG_TIN, 0.38)
        self.nap("Kế hoạch tuyển dụng nhân sự kho.\n")
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.tim("chung", "tuyển dụng", [self.h15], thumuc=self.dl)
        self.assertEqual(len(kq["doan"]), 1)
        self.assertGreaterEqual(kq["do_tin"], 0.38)
        # 01 từ khớp / 07 từ hỏi: điểm 0,22 + 1/7 × 0,72 ≈ 0,32; độ phủ 1/7 → độ tin 0,32 × 0,65 + 0,14 × 0,35 ≈ 0,26 < 0,38
        kq = chimuc.tim("chung", "tuyển máy bay phản lực siêu thanh", [self.h15], thumuc=self.dl)
        self.assertEqual(kq["doan"], [])
        self.assertLess(kq["do_tin"], 0.38)

    def test_cau_rong_va_dau_cau(self):
        self.nap("Doanh thu.\n")
        chimuc.dung_lai("chung", self.dl)
        for cau in ("", "   ", '"*-()', "OR AND NOT", "a", "là của cho"):
            kq = chimuc.tim("chung", cau, [self.h15], thumuc=self.dl)
            self.assertEqual(kq["doan"], [], cau)

    def test_chua_co_chi_muc(self):
        self.assertEqual(chimuc.tim("chung", "doanh thu", [self.h15], thumuc=self.dl)["doan"], [])

    def test_chi_muc_hong_dung_lai(self):
        h16 = self.nap("Quy trình nhập kho hàng lạnh.\n")
        chimuc.dung_lai("chung", self.dl)
        p = chimuc.duong("chung", self.dl)
        cn = sqlite3.connect(p)
        try:
            cn.execute("DROP TABLE chimuc_tim")                                    # hỏng: mất bảng tìm
        finally:
            cn.close()
        kq = chimuc.tim("chung", "nhập kho hàng lạnh", [self.h15], thumuc=self.dl)
        self.assertEqual([d["h16"] for d in kq["doan"]], [h16])
        self.assertTrue(chimuc.kiem("chung", self.dl))

    def test_tep_chi_muc_rac_dung_lai(self):                                       # QA KB1 (1): tệp rác → đóng kết nối, xóa, dựng lại
        h16 = self.nap("Quy trình nhập kho hàng lạnh.\n")
        p = chimuc.duong("chung", self.dl)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"day khong phai sqlite " * 400)
        kq = chimuc.tim("chung", "nhập kho hàng lạnh", [self.h15], thumuc=self.dl)
        self.assertEqual([d["h16"] for d in kq["doan"]], [h16])

    def test_tu_dem_so_con_dau(self):                                              # QA KB1 (2): không bỏ nhầm từ có nghĩa
        self.assertEqual(chimuc.tu_hoi("thẻ kho"), ["the", "kho"])
        self.assertEqual(chimuc.tu_hoi("tối nay"), ["toi", "nay"])
        self.assertEqual(chimuc.tu_hoi("giá ở chợ, lá cỡ lớn, ảnh"), ["gia", "cho", "la", "co", "lon", "anh"])
        self.assertEqual(chimuc.tu_hoi("Cái này của tôi có không là gì nhé"), ["cai"])
        self.assertEqual(chimuc.tu_hoi("Đơn hàng ĐÃ giao"), ["don", "hang", "da", "giao"])
        h16 = self.nap("Thẻ kho tháng 12.\n")
        self.assertEqual([d["h16"] for d in chimuc.tim("chung", "thẻ kho", [self.h15], thumuc=self.dl)["doan"]], [h16])

    def test_khong_ghi_chu_tai_lieu_ra_ngoai(self):                                 # trả mã + đoạn, không ghi F04
        self.nap("Bí quyết pha chế nước sốt.\n")
        chimuc.dung_lai("chung", self.dl)
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            truoc = cn.execute("SELECT COUNT(*) FROM nhatky_thaotac").fetchone()[0]
        finally:
            cn.close()
        chimuc.tim("chung", "nước sốt", [self.h15], thumuc=self.dl)
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            self.assertEqual(cn.execute("SELECT COUNT(*) FROM nhatky_thaotac").fetchone()[0], truoc)
        finally:
            cn.close()
