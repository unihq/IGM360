"""Bài kiểm 0.11.0 P7 – PD27: kỹ năng vào G13 `kynang` theo phiên bản (QĐ623, QĐ629; QĐ641 (17), (18) chữ cột A;
`Viecnen.sql` 196–211 – 0 cột mới). Mỗi lần tải lên / Ngừng / Bật lại / Trả về: 01 dòng F04 (`nhatky.ghi`).
"""
import re
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p7 import NenP7, tep_kynang
from maychu.hethong.mohinh import kynang, quytac

GOC = Path(__file__).resolve().parents[2]
Q17 = "Phân tích thử: nội dung giống bản 2 đang dùng, không tạo bản mới."   # QĐ641 (17)
Q18 = "Đã tải lên Phân tích thử – bản 2. AI dùng từ lượt sau."             # QĐ641 (18)


class KiemPD27(NenP7):
    def tai(self, chu: str) -> dict:
        return kynang.tai_len(chu.encode("utf-8"), self.ng, self.dl)

    def test_pd27_g13(self):
        kq1 = self.tai(tep_kynang())
        self.assertEqual((kq1["kieu"], kq1["ma"], kq1["ban"]), ("kynang", "phan-tich-thu", 1))
        kq2 = self.tai(tep_kynang(than="# Phân tích thử\n\nBước 1 sửa.\n"))
        self.assertEqual((kq2["ban"], kq2["chu"]), (2, Q18))
        g = self.g13("phan-tich-thu")
        self.assertEqual([x["phienban"] for x in g], [1, 2])
        self.assertIsNotNone(g[0]["hieuluc_den"])                                  # dòng 01 đã đóng
        self.assertIsNone(g[1]["hieuluc_den"])
        self.assertEqual(g[0]["noidung"], "# Phân tích thử\n\nBước 1.\n")           # dòng cũ giữ nguyên nội dung
        self.assertEqual(g[1]["nguoi_khai"], self.ng)
        self.assertEqual(quytac.tach_mota_khinao(g[1]["mota_khinao"])[0], "Mô tả ngắn của kỹ năng thử.")
        # tải trùng → 0 dòng mới + chữ (17)
        kq3 = self.tai(tep_kynang(than="# Phân tích thử\n\nBước 1 sửa.\n").replace("\n", "\r\n"))
        self.assertEqual(kq3, {"kieu": "kynang", "ma": "phan-tich-thu", "ban": 2, "chu": Q17, "khong_doi": True})
        self.assertEqual(len(self.g13("phan-tich-thu")), 2)
        # Trả về bản 01 → dòng mới (bản 03) chép nội dung bản 01
        self.assertEqual(kynang.tra_ve("phan-tich-thu", 1, self.ng, self.dl), {"ban_moi": 3})
        g = self.g13("phan-tich-thu")
        self.assertEqual([x["phienban"] for x in g], [1, 2, 3])
        self.assertEqual(g[2]["noidung"], g[0]["noidung"])
        self.assertEqual([x["hieuluc_den"] is None for x in g], [False, False, True])
        # D1 (CDA phiếu 18 mục 12.5): tải tệp lên → nguon 'chuyen'; Trả về giữ nguon của bản được chép
        self.assertEqual([x["nguon"] for x in g], ["chuyen", "chuyen", "chuyen"])
        self.assertEqual(kynang.tra_ve("phan-tich-thu", 3, self.ng, self.dl), {"trung": True})   # bản đang dùng → 409
        self.assertEqual(kynang.tra_ve("phan-tich-thu", 9, self.ng, self.dl), {"khong_co": True})
        # Ngừng / Bật lại: trangthai của dòng đang dùng (CHECK dung / ngung)
        self.assertEqual(kynang.ngung("phan-tich-thu", self.ng, self.dl), {"trangthai": "ngung"})
        self.assertEqual(self.g13("phan-tich-thu")[2]["trangthai"], "ngung")
        self.assertEqual(kynang.chi_tiet("phan-tich-thu", self.dl)["trangthai"], "ngung")
        self.assertIsNotNone(kynang.chi_tiet("phan-tich-thu", self.dl)["ngung_luc"])    # QĐ640 (21) "đã ngừng từ"
        self.assertEqual(kynang.ngung("phan-tich-thu", self.ng, self.dl, bat_lai=True), {"trangthai": "dung"})
        # mỗi lần 01 dòng F04 (tải trùng không ghi)
        self.assertEqual([x[:3] for x in self.f04()], [
            ("kynang", "tai_len", "phan-tich-thu@1"), ("kynang", "tai_len", "phan-tich-thu@2"),
            ("kynang", "tra_ve", "phan-tich-thu@3"), ("kynang", "ngung", "phan-tich-thu@3"),
            ("kynang", "bat_lai", "phan-tich-thu@3")])
        self.assertEqual({x[3] for x in self.f04()}, {self.ng})

    def test_pd27_khong_update_noidung_dong_cu(self):
        """Dò mã: 0 lệnh `UPDATE … noidung` trên G13 (dòng cũ chỉ đổi `hieuluc_den`, trạng thái qua `phienban.sua`)."""
        for p in (GOC / "maychu/hethong/mohinh/kynang.py", GOC / "maychu/hethong/mohinh/quytac.py"):
            chu = p.read_text(encoding="utf-8")
            for m in re.finditer(r"UPDATE[^\"']*", chu):
                self.assertNotIn("noidung", m.group(0), p.name)
                self.assertNotIn("mota_khinao", m.group(0), p.name)

    def test_pd27_tai_ban_dang_dung(self):
        """Tải bản đang dùng = khối đầu tệp 05 trường QĐ630 + thân; tải lại tệp này → không tạo bản (QĐ644 (14))."""
        chu = tep_kynang(them_dong=["trang_thai: Đã duyệt", "luu_y: nội bộ"])
        self.tai(chu)
        ten, du_lieu = kynang.tep_dang_dung("phan-tich-thu", self.dl)
        self.assertEqual(ten, "phan-tich-thu.md")
        tep = du_lieu.decode("utf-8")
        self.assertEqual(tep, tep_kynang())                                         # bỏ trường khác của kho tài liệu
        self.assertTrue(self.tai(tep).get("khong_doi"))

    def test_pd27_danh_sach_dem_dung_f04(self):
        """A10 đếm lần dùng từ F04 `lenhcon = 'dung'` (PD33 – câu CDA đã xác nhận); dòng tải lên không tính."""
        from maychu.hethong import nhatky
        self.tai(tep_kynang())
        for _ in range(2):
            nhatky.ghi("kynang", "dung", "phan-tich-thu@1", thumuc=self.dl)
        ds = kynang.danh_sach(self.dl)
        self.assertEqual([(x["ma"], x["ban"], x["so_lan_dung"], x["trangthai"]) for x in ds["kynang"]],
                         [("phan-tich-thu", 1, 2, "dung")])
        self.assertEqual(ds["muc_canhbao"], 8000)
        self.assertEqual((ds["quytac"], set(ds)), ([], {"quytac", "kynang", "muc_canhbao"}))


if __name__ == "__main__":
    unittest.main()
