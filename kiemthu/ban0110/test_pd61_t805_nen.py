"""Bài kiểm 0.11.0 P17 – 02 điểm NÊN của CDA SOAT-T805-KQ (phiếu 23 mục 58 dòng 1759, 1760; CPO 18:46 đưa vào commit T8-06).

- (1) tkTai: A04 trả `ten` (tên máy chủ đã làm sạch) → thẻ tin vừa gửi hiện đúng tên đó như sau khi tải lại. 0 chữ giao diện mới.
- (2) test_p13_bo_cau A8 `tep_ma`: hộp không có lệnh git (FileNotFoundError) → đọc thẳng cây tệp như nhánh archive; điều kiện kiểm giữ nguyên.
"""
import unittest
from unittest import mock

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110 import test_p13_bo_cau as p13
from kiemthu.ban0110.test_pd61_nut_cong import THEM, chay


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemTenMayChu(unittest.TestCase):
    def test_ten_lam_sach_tu_a04(self):
        o = chay(THEM + " tkThem(new File(['x'], 'Bang ke/..\\Thang11.xlsx')); const x = XHR[0], t = TK.ds[0];"
                 " x.status = 200; x.responseText = JSON.stringify({ma_tep: 'a'.repeat(64), ten: 'Bang_ke_Thang11.xlsx', co: 1}); x.onload();"
                 " await t.xong; return [t.ten, PHAN['#tk-ds'].innerHTML.includes('Bang_ke_Thang11.xlsx')];")
        self.assertEqual(o["kq"], ["Bang_ke_Thang11.xlsx", True])

    def test_a04_khong_tra_ten_giu_ten_cu(self):
        o = chay(THEM + " tkThem(tep(10)); const x = XHR[0], t = TK.ds[0];"
                 " x.status = 200; x.responseText = JSON.stringify({ma_tep: 'b'.repeat(64), co: 10}); x.onload(); await t.xong; return t.ten;")
        self.assertEqual(o["kq"], "Bangke_Thang11.xlsx")


class KiemKhongCoGit(unittest.TestCase):
    def test_tep_ma_khong_co_lenh_git(self):
        with mock.patch.object(p13.subprocess, "run", side_effect=FileNotFoundError("git")):
            ds = p13.KiemA8GhiNguon().tep_ma()
        self.assertIn("maychu/hethong/mohinh/hangcho.py", ds)
        self.assertTrue(all(d.endswith(".py") for d in ds))


if __name__ == "__main__":
    unittest.main()
