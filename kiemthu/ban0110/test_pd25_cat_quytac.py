"""Bài kiểm 0.11.0 P7 – PD25 (T26; QĐ631 "A + tiêu đề"; Đính chính QĐ628) + G09: hàm cắt phần bộ quy tắc chung gửi AI.

Phần gửi = dòng `# ` tiêu đề + từ `## Phần 1.` tới hết Phần 8; bỏ khối `---`, "Cách dùng", "Điểm CPO đề xuất thêm",
"Lịch sử". Số trên màn 27 (A10, A11) và số trong chuông (08) đều = len(cat_phan_gui(lõi)) (G09).
"""
import unittest

from kiemthu.ban0110.khung_p7 import NenP7, tep_loi
from maychu.hethong.mohinh import quytac


class KiemPD25(unittest.TestCase):
    def test_pd25_ham_cat(self):
        chu = tep_loi()
        gui = quytac.cat_phan_gui(chu)
        self.assertTrue(gui.startswith("# BỘ QUY TẮC THỬ\n\n## Phần 1. Mục 1\n"))
        for bo in ("Cách dùng", "Lịch sử", "Điểm CPO đề xuất thêm", "kieu:", "trang_thai", "---"):
            self.assertNotIn(bo, gui)
        self.assertIn("## Phần 8. Mục 8\n\nLuật 8 của bộ thử.", gui)
        self.assertTrue(gui.endswith("Luật 8 của bộ thử."))
        # CRLF, BOM: cắt như LF (chuẩn hóa im lặng – CDA 9.8)
        self.assertEqual(quytac.cat_phan_gui("﻿" + chu.replace("\n", "\r\n")), gui)
        self.assertEqual(quytac.do_dai_gui(chu), len(gui))

    def test_pd25_thieu_tieude_hoac_moc_tu_choi(self):
        thieu_tieude = tep_loi().replace("# BỘ QUY TẮC THỬ", "BỘ QUY TẮC THỬ")
        thieu_moc = tep_loi().replace("## Phần 1. Mục 1", "## Mục 1")
        for chu in (thieu_tieude, thieu_moc):
            self.assertEqual(quytac.cat_phan_gui(chu), "")
            loi = quytac.kiem_khuon(quytac.chuan_chu(chu))
            self.assertEqual([x["chu"] for x in loi],
                             ['Thân · Thiếu dòng tiêu đề "# " hoặc mốc "## Phần 1." (tệp quy tắc chung)'])   # QĐ639 (12)


class KiemG09(NenP7):
    def test_g09_so_bang_ham(self):
        """Số ký tự trên màn 27 (A10, A11 `so_kytu`) và trong chuông (08) lấy từ cùng `len(cat_phan_gui(...))`."""
        self.can_git()
        from maychu.hethong.caidat import thongso
        from maychu.hethong.giamsat import thongbao
        from maychu.hethong.mohinh import kynang
        chu = tep_loi(than_phan=[f"## Phần {i}. Mục {i}\n\n" + "chữ " * 400 + "\n" for i in range(1, 9)])
        n = len(quytac.cat_phan_gui(chu))
        self.assertGreater(n, 8000)
        self.assertNotIn("loi", kynang.tai_len(chu.encode("utf-8"), self.ng, self.dl))
        self.assertEqual(kynang.danh_sach(self.dl)["quytac"][0]["so_kytu"], n)
        self.assertEqual(kynang.chi_tiet("QT-THU-01", self.dl)["so_kytu"], n)
        ds = [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "quytac_chung_vuot"]
        so = f"{n:,}".replace(",", ".")
        self.assertEqual([x["chu"] for x in ds], [f"Bộ quy tắc chung dài {so} ký tự, vượt mức 8.000 đã đặt."])
        self.assertEqual(thongso.doc_mot(quytac.TEN_MUC, None, self.dl), "8000")   # mức khởi tạo ở thông số (QĐ695)


if __name__ == "__main__":
    unittest.main()
