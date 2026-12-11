"""Bài kiểm 0.12.4 T124-07 – 02 lần gỡ cùng lúc: bước đọc → ghi của `trithuc.dong_theo_nguon_go` nằm trọn dưới
`bonao.KHOA_GIT`, lần thứ 02 thấy mục đã đóng nên 0 lỗi, 0 dòng F04 lỗi thừa (QĐ507; CDA phiếu 24 mục 6.37).
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import threading
import time
import unittest
from unittest import mock

from kiemthu.ban0123 import test_t12302_chimuc_trithuc as goc
from maychu.dulieu import bonao, maso, trithuc

NGAY = goc.NGAY


class KiemT12407(goc.KiemT12302):
    # chỉ mượn hàm dựng dữ liệu, không chạy lặp bài 0.12.3
    test_dung_lai = test_nguon_sai_dang = test_het_hieu_luc = test_nguon_dong = None
    test_khong_lan_vao_kho = test_tach_bo_nao = test_nguon_khong_hop_le = None

    def test_doc_trong_khoa(self):
        g = maso.tao()
        self.tl(g, go=True)
        self.them("Chỉ nguồn đã gỡ", nguon=self.nguon(g))
        that = trithuc.doc_het
        trong = []

        def doc(*a, **k):
            trong.append(bonao.KHOA_GIT._is_owned())
            return that(*a, **k)
        with mock.patch.object(trithuc, "doc_het", side_effect=doc):
            trithuc.dong_theo_nguon_go("chung", NGAY, "thử", self.dl)
        self.assertTrue(trong)
        self.assertTrue(all(trong))

    def test_hai_lan_cung_luc(self):
        g = maso.tao()
        self.tl(g, go=True)
        m = self.them("Chỉ nguồn đã gỡ", nguon=self.nguon(g))
        that = trithuc.doc_het

        def doc_cham(*a, **k):
            kq = that(*a, **k)
            time.sleep(0.3)   # mở rộng khe giữa đọc và ghi: không có khóa thì 02 luồng cùng thấy mục còn mở
            return kq
        kq, loi = [], []

        def chay():
            try:
                kq.append(trithuc.dong_theo_nguon_go("chung", NGAY, "thử", self.dl))
            except Exception as e:  # noqa: BLE001
                loi.append(e)
        with mock.patch.object(trithuc, "doc_het", side_effect=doc_cham):
            ts = [threading.Thread(target=chay) for _ in range(2)]
            for t in ts:
                t.start()
            for t in ts:
                t.join(10)
        self.assertEqual(loi, [])
        self.assertEqual(sorted(len(x["ma"]) for x in kq), [0, 1])
        self.assertEqual([x["ma"] for x in kq if x["ma"]], [[m]])


if __name__ == "__main__":
    unittest.main()
