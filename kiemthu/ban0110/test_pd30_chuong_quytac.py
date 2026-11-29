"""Bài kiểm 0.11.0 P7 – PD30 (T29b): chuông (07) chưa có bộ quy tắc chung (khóa `quytac_chung_thieu`), (08) vượt mức theo
bản (khóa `quytac_chung_vuot:{bản}`); chữ QĐ641 (07), (08) cột A ghim từng ký tự; mức 8.000 ở thông số (QĐ695); mỗi việc
01 dòng đang mở (đổi mức chỉ cập nhật số); quét ngay sau tải lên + lịch 10 phút; KHÔNG chặn lưu.
"""
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7, tep_loi
from maychu.dulieu import ketnoi
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao

GOC = Path(__file__).resolve().parents[2]
Q07 = "Chưa có bộ quy tắc chung. AI đang trả lời theo phần cố định."          # QĐ641 (07)


def _dai(so_chu: int) -> str:
    """Tệp lõi mà phần gửi AI dài hơn `so_chu` ký tự."""
    return tep_loi(than_phan=[f"## Phần {i}. Mục {i}\n\n" + "x" * (so_chu // 8 + 10) + "\n" for i in range(1, 9)])


class KiemPD30(NenP7):
    def chuong(self) -> list[dict]:
        return [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"].startswith("quytac_chung")]

    def mo(self) -> list[tuple]:
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return cn.execute("SELECT khoa_chongtrung, nguong, giatri FROM canhbao WHERE khoa_chongtrung LIKE 'quytac_chung%'"
                              " AND trangthai IN ('moi', 'dabao', 'dagiao_task') ORDER BY tao_luc, rowid").fetchall()
        finally:
            cn.close()

    def tai(self, chu: str) -> dict:
        from maychu.hethong.mohinh import kynang
        return kynang.tai_len(chu.encode("utf-8"), self.ng, self.dl)

    def test_pd30_chuong_07_08(self):
        self.can_git()
        from maychu.hethong.mohinh import quytac
        # chưa có → 01 dòng (07) chữ nguyên văn, mức xem, màn 27; quét lại không mở đôi
        thongbao.quet_quytac(self.dl)
        thongbao.quet_quytac(self.dl)
        c = self.chuong()
        self.assertEqual([(x["loai"], x["chu"], x["muc"], x["di"]) for x in c], [("quytac_chung_thieu", Q07, "xem", "27")])
        # tải xong (dưới mức) → đóng (07), không mở (08)
        self.assertNotIn("loi", self.tai(tep_loi()))
        self.assertEqual(self.chuong(), [])
        # bản 2 vượt mức → (08) theo bản 2; tải lên KHÔNG bị chặn (QĐ695)
        kq = self.tai(_dai(8100))
        self.assertEqual(kq["ban"], 2)
        n2 = quytac.do_dai_gui(_dai(8100))
        self.assertGreater(n2, 8000)
        self.assertEqual(self.mo(), [("quytac_chung_vuot:2", 8000, n2)])
        self.assertEqual([x["chu"] for x in self.chuong()],
                         [f"Bộ quy tắc chung dài {n2:,}".replace(",", ".") + " ký tự, vượt mức 8.000 đã đặt."])   # QĐ641 (08)
        # đổi mức ở Cài đặt › Thông số (QĐ695 "đổi được"; đường sửa chung `thongso.dat`, thêm 01 phiên bản có ngày áp
        # dụng – áp từ ngày mai, bài đặt "hôm nay" = ngày mai) → cùng dòng chuông, chỉ cập nhật số; A10 theo mức mới
        from datetime import date, timedelta
        from maychu.hethong.mohinh import kynang
        mai = (date.fromisoformat(thongso._hom_nay()) + timedelta(days=1)).isoformat()
        self.assertEqual(thongso.dat(quytac.TEN_MUC, "8050", mai, nguoi=self.ng, thumuc=self.dl), {"ok": True})
        self.assertEqual(quytac.muc_canh_bao(self.dl), 8000)                       # chưa tới ngày áp dụng
        self.enterContext(mock.patch.object(thongso, "_hom_nay", return_value=mai))
        self.assertEqual(quytac.muc_canh_bao(self.dl), 8050)
        self.assertEqual(kynang.danh_sach(self.dl)["muc_canhbao"], 8050)
        self.assertIn("loi", thongso.dat(quytac.TEN_MUC, "-1", "2099-01-01", nguoi=self.ng, thumuc=self.dl))   # số âm từ chối
        thongbao.quet_quytac(self.dl)
        self.assertEqual(self.mo(), [("quytac_chung_vuot:2", 8050, n2)])
        self.assertTrue(self.chuong()[0]["chu"].endswith("vượt mức 8.050 đã đặt."))   # chuông (08) theo mức mới
        # tải bản mới vẫn vượt → đóng tin bản cũ, mở 01 tin bản mới
        self.tai(_dai(8200))
        n3 = quytac.do_dai_gui(_dai(8200))
        self.assertEqual(self.mo(), [("quytac_chung_vuot:3", 8050, n3)])
        # về dưới mức → đóng
        self.tai(tep_loi())
        self.assertEqual(self.mo(), [])

    def test_pd30_loai_va_lich(self):
        self.assertEqual(thongbao.LOAI["quytac_chung_thieu"][:3], ("xem", "scroll-text", "27"))
        self.assertEqual(thongbao.LOAI["quytac_chung_vuot"][:3], ("xem", "scroll-text", "27"))
        self.assertEqual(thongbao.CHU_QUYTAC["quytac_chung_thieu"], Q07)
        self.assertEqual(thongbao.CHU_QUYTAC["quytac_chung_vuot"], "Bộ quy tắc chung dài {n} ký tự, vượt mức {muc} đã đặt.")
        lich = (GOC / "maychu/hethong/giamsat/lich.py").read_text(encoding="utf-8")
        khoi = lich[lich.index("NHIP_THONGBAO_GIAY:"):lich.index("lan_bm_cuoi is None")]   # khối 10 phút
        self.assertIn("await asyncio.to_thread(thongbao.quet_quytac)", khoi)
        self.assertNotIn(thongbao.quet_quytac, thongbao.NGUON)                        # quet() giữ đúng nguồn cũ


if __name__ == "__main__":
    unittest.main()
