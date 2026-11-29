"""Bài kiểm 0.11.0 P11 – PD38 (task T2-03; QĐ617, QĐ695, QĐ717; CPO N-C2-2): 01 bài gộp, 0 sửa mã sản phẩm (mã đã có ở
`cfbee6e`, `88da34a`).

- Lõi phần gửi AI 8.001 ký tự (> mức báo 8.000): tải được, lượt AI vẫn chạy với đủ lõi, bộ đếm màn 27 ở trạng thái vượt,
  đúng 01 chuông (08) theo bản – KHÔNG chặn lưu, KHÔNG chặn lượt.
- Lõi phần gửi 50.000 ký tự (= mức chặn): tải được. 50.001 ký tự: không nhận tệp, báo lý do (Q24) + cách sửa (Q24_sua);
  bản đang dùng giữ nguyên; đường gọi A13 trả 422.
0 CLI thật (đường gọi AI chặn ở `_goi_trong`), 0 mạng, dữ liệu tạm (không /dulieu).
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7
from kiemthu.ban0110.test_pd26_qd717 import H, Q, loi_gui
from maychu.dulieu import bonao, ketnoi
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import congai, kynang, quytac


class KiemPD38(NenP7):
    def chuong_vuot(self) -> list[tuple]:
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return cn.execute("SELECT khoa_chongtrung, nguong, giatri FROM canhbao WHERE khoa_chongtrung LIKE"
                              " 'quytac_chung_vuot%' AND trangthai IN ('moi', 'dabao', 'dagiao_task')").fetchall()
        finally:
            cn.close()

    def luot(self) -> dict:
        """01 lượt AI thật tới chỗ chọn nguồn: ghi lại lời dặn của lượt, nguồn trả lời giả."""
        da = {}

        def trong(cau, *a, **k):
            da["ld"] = congai._LOIDAN.get()
            return {"chu": "ok"}
        with mock.patch.object(congai, "_goi_trong", side_effect=trong):
            kq = congai.goi("Câu hỏi", loai_viec="trochuyen", thumuc=self.dl)
        return {**kq, **da}

    def test_pd38_vuot_khong_chan(self):
        self.can_git()
        # 8.001 > mức báo 8.000: nhận, lượt chạy với đủ lõi, bộ đếm vượt, 01 chuông
        a = loi_gui(8_001)
        kq = kynang.tai_len(a.encode(), self.ng, self.dl)
        self.assertNotIn("loi", kq, kq)
        ban = kq["ban"]
        self.assertEqual({k: v for k, v in quytac.trang_thai_loi(self.dl).items() if k in ("do_dai", "muc", "vuot")},
                         {"do_dai": 8_001, "muc": 8_000, "vuot": True})
        ds = kynang.danh_sach(self.dl)
        loi = next(x for x in ds["quytac"] if x["kieu"] == "quytac_chung")
        self.assertGreater(loi["so_kytu"], ds["muc_canhbao"])                       # màn 27: so_kytu > muc → đỏ (PD24)
        self.assertEqual(self.chuong_vuot(), [(f"quytac_chung_vuot:{ban}", 8_000, 8_001)])
        thongbao.quet_quytac(self.dl)
        self.assertEqual(len(self.chuong_vuot()), 1)                                 # quét lại không mở đôi
        r = self.luot()
        self.assertEqual(r["chu"], "ok")                                             # lượt không bị chặn
        self.assertTrue(r["ld"]["codinh"].startswith(quytac.cat_phan_gui(a)))         # đủ lõi, không cắt theo mức
        self.assertEqual(len(quytac.cat_phan_gui(a)), 8_001)
        # 50.000 = mức chặn: nhận
        b = loi_gui(50_000)
        self.assertNotIn("loi", kynang.tai_len(b.encode(), self.ng, self.dl))
        # 50.001: không nhận, lý do + cách sửa; bản đang dùng giữ nguyên
        kq = kynang.tai_len(loi_gui(50_001).encode(), self.ng, self.dl)
        self.assertEqual(kq, {"loi": [{"dong": "Thân", "ma_loi": "loi_vuot_chan",
                                       "chu": "Thân · Phần gửi AI dài 50.001 ký tự, tối đa 50.000", "cach_sua": Q["Q24_sua"]}]})
        r = self.khach("chu").post("/api/kynang/tai_len", content=loi_gui(50_001).encode(), headers=H)
        self.assertEqual(r.status_code, 422)
        d = r.json()["detail"]["loi"][0]
        self.assertEqual((d["ma_loi"], d["chu"], d["cach_sua"]),
                         ("loi_vuot_chan", "Thân · Phần gửi AI dài quá 50.000 ký tự", Q["Q24_sua"]))   # Q24-SOM
        self.assertEqual((self.dl / "bonao" / bonao.TEP_LOI).read_text(encoding="utf-8"), b)
        self.assertEqual([x[2] for x in self.f04("quytac")], [f"QT-THU-01@{ban}", f"QT-THU-01@{ban + 1}"])


if __name__ == "__main__":
    unittest.main()
