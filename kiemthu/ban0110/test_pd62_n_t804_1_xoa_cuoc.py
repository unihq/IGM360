"""Bài kiểm 0.11.0 P17 – sửa N-T804-1 (CDA SOAT-T804-KQ, phiếu 23 mục 57; CPO SUA-N-T804-1, làm trong T8-05): xóa cuộc không dọn
hàng chờ gõ chen trong bộ nhớ → cuộc ở Đã xóa vẫn hiện câu chờ. Căn cứ QĐ727, QĐ729 + CDA L-P16-6 (cuộc Đã xóa → 404 mọi thao tác).

Hợp đồng 02 đầu (không đổi đường, không đổi khóa):
- POST /api/trochuyen/{ma}/trangthai {viec: "xoa"} → 200 như cũ; hàng chờ của cuộc bị bỏ ngay.
- POST /api/trochuyen/{ma}/trangthai {viec: "xoa_vinh_vien"} → 200 như cũ; hàng chờ của cuộc bị bỏ.
- GET /api/trochuyen/{ma} của cuộc 'daxoa' → `hang_cho: []`.
- POST /api/trochuyen/cho/{cho_id}/huy với câu của cuộc đã xóa → 404.
- Lượt đang chạy của cuộc vừa xóa chạy xong → 0 câu chờ nào được chạy, 0 ghi H08.
0 bảng, 0 cột, 0 chữ mới. 0 CLI thật (`congai.goi` giả), 0 mạng, 0 ghi /dulieu thật.
"""
from __future__ import annotations

import time
import unittest

from kiemthu.ban0110.test_pd62_t804_hangcho import HDR, NenT804
from maychu.hethong.mohinh import hangcho, luot, trochuyen


class KiemXoaCuocBoHang(NenT804):
    def trangthai(self, ht, viec):
        return self.api().post(f"/api/trochuyen/{ht}/trangthai", json={"viec": viec}, headers=HDR)

    def test_xoa_mem_bo_hang_luot_xong_khong_chay(self):
        ht, l1 = self.bat_dau()
        a = self.cho(ht, "Chen 1").json()["cho_id"]
        self.cho(ht, "Chen 2")
        r = self.trangthai(ht, "xoa")
        self.assertEqual((r.status_code, r.json()["trangthai"]), (200, "daxoa"), r.text)
        self.assertEqual(hangcho.ds(ht), [])                                                # bỏ ngay khi chuyển Đã xóa
        self.assertEqual(self.api().get(f"/api/trochuyen/{ht}", headers=HDR).json()["hang_cho"], [])
        self.assertEqual(self.api().post(f"/api/trochuyen/cho/{a}/huy", headers=HDR).status_code, 404)
        self.mo.set()
        self.cho_xong(l1)
        time.sleep(0.3)
        self.assertIsNone(luot.dang_chay_cua(ht))
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])                                  # 0 câu chờ chạy
        self.assertEqual([h for h, _ in self.goi_ds], [self.cau_dau])
        self.assertEqual(hangcho.ds(ht), [])

    def test_xem_cuoc_daxoa_khong_tra_hang(self):
        """Phòng sót (mục khác lọt vào hàng sau khi xóa): màn xem cuộc Đã xóa không trả câu chờ; lượt xong thì bỏ cả hàng."""
        ht, l1 = self.bat_dau()
        self.assertEqual(self.trangthai(ht, "xoa").status_code, 200)
        hangcho.them(ht, self.ng, "Lọt sau khi xóa")
        self.assertEqual(self.api().get(f"/api/trochuyen/{ht}", headers=HDR).json()["hang_cho"], [])
        self.mo.set()
        self.cho_xong(l1)
        time.sleep(0.3)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])
        self.assertEqual(hangcho.ds(ht), [])

    def test_xep_cho_cuoc_daxoa_404(self):
        ht, l1 = self.bat_dau()
        self.assertEqual(self.trangthai(ht, "xoa").status_code, 200)
        self.assertEqual(self.cho(ht, "Chen sau xóa").status_code, 404)
        self.assertEqual(hangcho.ds(ht), [])
        self.mo.set()
        self.cho_xong(l1)

    def test_xoa_vinh_vien_bo_hang(self):
        ht, l1 = self.bat_dau()
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(self.trangthai(ht, "xoa").status_code, 200)
        hangcho.them(ht, self.ng, "Lọt sau khi xóa")
        r = self.trangthai(ht, "xoa_vinh_vien")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(hangcho.ds(ht), [])

    def test_luu_tru_va_khoi_phuc_khong_dung_hang(self):
        """Chỉ Đã xóa mới bỏ hàng: lưu trữ giữ hàng; khôi phục không làm câu đã bỏ sống lại."""
        ht, l1 = self.bat_dau()
        self.cho(ht, "Chen 1")
        self.assertEqual(self.trangthai(ht, "luutru").status_code, 200)
        self.assertEqual([x["noidung_rut"] for x in hangcho.ds(ht)], ["Chen 1"])
        self.assertEqual(self.trangthai(ht, "dua_lai").status_code, 200)
        self.assertEqual(self.trangthai(ht, "xoa").status_code, 200)
        self.assertEqual(self.trangthai(ht, "khoi_phuc").status_code, 200)
        self.assertEqual(hangcho.ds(ht), [])
        self.mo.set()
        self.cho_xong(l1)
        time.sleep(0.3)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])


class KiemNguonMa(unittest.TestCase):
    def test_bo_cuoc_o_ca_02_duong_xoa(self):
        import inspect
        self.assertIn("hangcho.bo_cuoc(hoithoai_id)", inspect.getsource(trochuyen.doi_trangthai))
        self.assertIn("hangcho.bo_cuoc(hoithoai_id)", inspect.getsource(trochuyen.xoa_vinh_vien))


if __name__ == "__main__":
    unittest.main()
