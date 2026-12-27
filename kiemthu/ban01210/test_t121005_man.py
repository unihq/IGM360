"""T1210-05, phần màn: ngăn Dòng gốc của số cộng nhiều hàng (QĐ1030, QĐ1093, ảnh 669; chữ V9 đã duyệt). Tên giả, số giả, 0 mạng, 0 trình duyệt."""
import re
import unittest

from kiemthu.ban0128.test_t12803_giaodien import HTML
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129r4_man import KiemHanhVi as _HV
from kiemthu.ban0129.test_t129r4_man import _Ngan


class KiemManNhieuHang(_Ngan, NenGhi):
    def mo_(self, *hang, q=None, so="gmv"):
        lo = self.nap_doc(*hang)
        if cho := self.hoi(self.xem(lo)):
            self.tra(lo, cho[0], "cong")
        self.ghi(lo)
        x = self.dong(so, ky="2026-12")
        i = next(i for i, o in enumerate(x["ds"]) if o["ngay"] == "2026-12-15")
        o = x["ds"][i]
        kq = self.c.get(f"/api/dieuhanh/dong/{o['dong']}", params={"so": so} if o.get("nhieu") else {}).json() if so == "so_don" else self.c.get(
            f"/api/dieuhanh/dong/{o['dong']}", params={"so": so, "tien": o["tien"]} if o.get("nhieu") else {}).json()
        return (*self.goi_ve("bdhNganMot", self.solieu(ky="2026-12"), {"so": so, "x": x, "mot": i, "kq": kq | (q or {})}), o)

    BA = ((15, "Shop A", 320, 8), (15, "Shop A", 410.5, 9), (15, "Shop A", 520, 1))

    def test_du_hang_du_tong(self):
        h, c, o = self.mo_(*self.BA)
        self.assertEqual(o["nhieu"], 3)
        for y in ("Dòng gốc Shop A · 15/12/2026 · GMV 1.250,50 MYR", "Tệp so.csv Hàng 03 hàng Nạp lúc", "Nội dung gốc Hàng 2 320,00 Cột Giá trị Ngày 15/12/2026 Shop Shop A GMV (RM) 320 Số đơn 8",
                  "Hàng 3 410,50 Cột", "Hàng 4 520,00 Cột", "Tổng 03 hàng 1.250,50", "Khớp số trên màn Xem trước tệp"):
            self.assertIn(y, c)
        self.assertNotIn("Trang tính", c)
        self.assertNotIn("sửa tay", c)
        self.assertEqual(re.findall(r'aria-expanded="(\w+)"', h), ["true", "false", "false"])
        self.assertEqual([bool(x) for x in re.findall(r'class="bdh-hb"( hidden)?>', h)], [False, True, True], "hàng đầu mở sẵn")

    def test_so_don(self):
        _, c, _ = self.mo_(*self.BA, so="so_don")
        for y in ("Số đơn 18", "Hàng 2 8 Cột", "Tổng 03 hàng 18", "Khớp số trên màn"):
            self.assertIn(y, c)

    def test_mot_hang_giu_nhu_cu(self):
        h, c, o = self.mo_((15, "Shop A", 100, 1))
        self.assertNotIn("nhieu", o)
        self.assertIn("Hàng 2 Nạp lúc", c)
        for y in ("Tổng", "Khớp", "bdh-hg"):
            self.assertNotIn(y, h)

    def test_sua_tay_hai_trang(self):
        hang = [{"trang": t, "hang": n, "so": s, "o": [{"cot": "GMV", "truong": "gmv", "giatri": "1", "sua_tay": False, "moi": None}]} for t, n, s in (("Tuần 1", 7, 73050), ("Tuần 2", 3, 52000))]
        _, c, _ = self.mo_(*self.BA, q={"hang_goc": hang, "tong": 130000, "tong_tep": 125050, "sua_tay": True, "khop": False})
        for y in ("Hàng 02 hàng ở 02 trang tính Nạp lúc", "Tuần 1, hàng 7 730,50", "Tuần 2, hàng 3 520,00", "Tổng 02 hàng 1.300,00 sửa tay Trong tệp: 1.250,50 Xem trước tệp"):
            self.assertIn(y, c)
        self.assertNotIn("Trang tính", c)
        self.assertNotIn("Khớp", c)

    def test_bon_muoi_hang_va_so_khong_ro(self):
        hang = [{"trang": None, "hang": n, "so": None if n == 5 else 2500.5 if n == 6 else 100, "o": []} for n in range(5, 45)]
        h, c, _ = self.mo_(*self.BA, q={"hang_goc": hang, "tong": 139000, "tong_tep": None, "sua_tay": False, "khop": False})
        for y in ("Hàng 40 hàng", "Hàng 5 –", "Hàng 6 25,005", "Tổng 40 hàng 1.390,00"):
            self.assertIn(y, c)
        self.assertNotIn("Khớp", c)
        self.assertNotIn("data-bdh-hang", h, "không có chữ từng ô thì không bấm được")

    def test_man_co_so_moi_hon_thi_khong_ghi_khop(self):
        """Tổng của tệp khác số ở danh sách đang mở: không ghi "Khớp số trên màn"."""
        self.assertNotIn("Khớp", self.mo_(*self.BA, q={"tong": 1})[1])


class KiemBam(_HV):
    def test_duong_goi_va_bam_hang(self):
        kq = self.chay(self.SO + """(async () => { const ra = {}; BDH.d = D1(500); BDH.dLoc = {ky: '2026-12', san: '', shop: ''};
          const x = X(500, 3, false, 0); x.ds[1].nhieu = 2; x.ds[2].nhieu = 2; x.ds[2].tien = null; x.ds[2].ve = 'so_don'; tra = {'/dieuhanh/dong?': x, '/dieuhanh/dong/': {o: [], vi_tri: [['T', 2]], xem_duoc: false}};
          await nutBdh(nut, {bdhSo: 'gmv'}); for (const i of ['0', '1', '2']) { await nutBdh(nut, {bdhDong: i}); await nutBdh(nut, {bdhLui: ''}); } ra.goi = goi.filter(u => u.includes('/dong/'));
          await nutBdh(nut, {bdhDong: '1'}); const t = {a: 'true', getAttribute() { return this.a; }, setAttribute(k, v) { this.a = String(v); }, nextElementSibling: {hidden: false}}; ra.bam = [];
          for (let i = 0; i < 2; i++) { await nutBdh(t, {bdhHang: ''}); ra.bam.push([t.a, t.nextElementSibling.hidden]); } console.log(JSON.stringify(ra)); })()""")
        self.assertEqual(kq["goi"], ["/dieuhanh/dong/d0", "/dieuhanh/dong/d1?so=gmv&tien=MYR", "/dieuhanh/dong/d2?so=so_don"])
        self.assertEqual(kq["bam"], [["false", True], ["true", False]])


del _HV


class KiemTenTrangDu(unittest.TestCase):
    """QĐ1136: tên trang tính hiện đủ ở Nội dung gốc và danh sách dòng tạo ra số, dài thì xuống dòng; "hàng n" không tách đôi."""

    def test_khong_cat_ten_trang(self):
        luat = re.findall(r"([^{}]*\.bdh-cd[^{}]*)\{([^}]*)\}", HTML)
        self.assertTrue(luat)
        for ten, than in luat:
            with self.subTest(ten=ten):
                self.assertNotRegex(than, r"ellipsis|overflow:hidden|display:(flex|inline-block)")
                if not ten.rstrip().endswith(".h"):
                    self.assertNotIn("nowrap", than)
        gop = {t.strip(): x for t, x in luat}
        self.assertIn("overflow-wrap:anywhere", gop[".bdh-cd"])
        self.assertIn("white-space:nowrap", gop[".bdh-cd .h"])
