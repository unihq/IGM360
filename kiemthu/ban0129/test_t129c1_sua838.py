"""T129-C1, vòng sửa tổng tháng, tổng tuần và loại tiền: doanh số tháng không bị bỏ khi bảng ngày chỉ có số đơn, số video (QĐ936, QĐ35); lô đã ghi đổi được
"đúng là ngày" thành "cả tháng" (QĐ931); tuần lệch không báo lệch số (QĐ929); loại tiền phần mềm chưa ghi được thì hàng nằm chờ, có lý do (QĐ35, QĐ50).

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129 import test_t129c1_tong as tg
from kiemthu.ban0129.test_t129c1_tong import T11, W49, ng
from maychu.hethong import bocuc
from maychu.hethong.mohinh import bannhin

NGAY, THANG, TUAN = (tuple(x) for x in (("ngay", "shop", "so_don"), ("thang", "shop", "gmv"), ("tuan", "shop", "gmv", "so_don")))


class NenSua(tg.NenTong):
    def bao(self, x, ma):
        return [b for b in x["bao"] if b["ma"] == ma]


class KiemSua(NenSua):
    def test_bang_ngay_chi_co_so_don(self):
        """Bảng tháng ghi GMV, bảng ngày chỉ có số đơn: GMV tháng vẫn ghi, như khi nạp 02 tệp riêng."""
        lo = self.nap_ky((NGAY, [(f"2026-11-{n:02d}", "Shop A", 2) for n in range(1, 6)]), (THANG, [("11/2026", "Shop A", 55_000)]))
        self.ghi_(lo)
        self.assertEqual(self.bc(T11), ("tong", 55_000))

    def test_thang_tach_02_bang_van_khong_cong_doi(self):
        """Bảng ngày có GMV: tổng tháng chỉ để so, kể cả khi số đơn của tháng nằm ở bảng khác."""
        lo = self.nap_ky((("ngay", "shop", "gmv", "so_don"), ng(11, 1, 5, 1000)), (THANG, [("11/2026", "Shop A", 5000)]), (("thang", "shop", "so_don"), [("11/2026", "Shop A", 10)]))
        self.ghi_(lo)
        self.assertEqual((self.bc(T11), [k for k in self.kho() if k[2] is None]), (("ngay", 5000), []))

    def test_tuan_lech_khong_bao_lech(self):
        """Tuần của tệp 29/11–05/12, số ngày đủ 30/11–06/12: 02 bên khác khoảng ngày, chỉ nêu số và khoảng ngày."""
        ngay = [*ng(11, 30, 30, 1000), *ng(12, 1, 6, 1000)]
        self.ghi_(self.ngay_(ngay))
        lo = self.tuan_(("29/11 - 05/12/2026", "Shop A", 12_000, 9), ten="t.csv")
        x = self.xem(lo)
        i, = self.hoi(x)
        x = self.tra(lo, i, "ghi_tuan")
        b, = self.bao(x, "tong_doichieu")
        d, = b["them"]["dong"]
        self.assertEqual((b["them"]["nguon"], b["them"]["lech"], d["lech"], d["khoang"]), ("kho", 0, False, {"tu": "2026-11-29", "den": "2026-12-05"}))

    def test_tuan_lech_trong_cung_tep_va_nap_truoc(self):
        lo = self.nap_ky((("ngay", "shop", "gmv", "so_don"), [*ng(11, 30, 30, 1000), *ng(12, 1, 6, 1000)]), (TUAN, [("29/11 - 05/12/2026", "Shop A", 12_000, 9)]))
        x = self.xem(lo)
        for i in self.hoi(x):
            x = self.tra(lo, i, "ghi_tuan")
        b, = self.bao(x, "tong_doichieu")
        self.assertEqual((b["them"]["nguon"], b["them"]["lech"], b["them"]["dong"][0]["khoang"]["tu"]), ("tep", 0, "2026-11-29"))
        lo = self.tuan_(("29/11 - 05/12/2026", "Shop B", 12_000, 9), ten="t.csv")
        self.tra(lo, self.hoi(self.xem(lo))[0], "ghi_tuan")
        self.ghi(lo)
        x = self.xem(self.ngay_([*ng(11, 30, 30, 1000, "Shop B"), *ng(12, 1, 6, 1000, "Shop B")], ten="n.csv"))
        self.assertEqual([(y["ky"], y["nguon"], y["lech"]) for y in x["sosanh"]["thang"]], [(W49, "ngay", None)])


class KiemDaGhi(NenSua):
    HOI_MOT_NGAY = True

    def test_da_ghi_la_ngay_roi_doi_thanh_thang(self):
        """01 dòng 30/11 đã ghi là ngày, tệp khác có đủ 01–29/11: đổi thành cả tháng thì ghi lại được, ngày 30 không còn 7.000."""
        lo = self.ngay_([("2026-11-30", "Shop A", 7000, 9)], ten="t.csv")
        i, = self.hoi(self.xem(lo))
        self.tra(lo, i, "dung")
        self.ghi(lo)
        self.ghi_(self.ngay_(ng(11, 1, 29, 200)))
        x = self.tra(lo, i, "thang")
        self.assertEqual((self.hoi(x), x["duoc_ghi"], self.bao(x, "tong_doichieu")), ([], True, []))
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.bc(T11), ("S1", T11, "2026-11-30") in self.kho()), (("tong", 7000), False))


class KiemLoaiTien(tg.NenTong):
    """Nạp 01 bảng ngày: `td` = tiêu đề cột GMV; `tien` = có cột ghi loại tiền."""

    def nap_tien(self, *hang, ten="a.csv", tien=True, td="GMV"):
        dong = [f"Ngày;Shop;{td};Số đơn" + ";Loại tiền" * tien, *(";".join("" if v is None else str(v) for v in (f"2026-12-{h[0]:02d}", *h[1:])) for h in hang)]
        cot = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"},
               {"cot": "D", "truong": "so_don", "kieu": "so"}, *([{"cot": "E", "truong": "tien_ma", "kieu": "chu"}] if tien else [])]
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [
            {"ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": cot}]}
        lo = self.lo_moi("\n".join(dong).encode(), ten)
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, ct)
        return lo

    def test_nut_chi_co_loai_ghi_duoc(self):
        lo = self.nap_tien((1, "Shop A", 100, 2), tien=False)
        q, = self.xem(lo)["cau"]
        self.assertEqual((q["ma"], {c["ma"] for c in q["chon"]}), ("CH3", {"VND", "MYR", "USD", "de_cho"}))
        for than in ({"chon": "SGD", "them": None}, {"chon": "theo_shop", "them": {"Shop A": "SGD"}}):
            self.assertEqual(self.goi_api(lo, "traloi", {"cau": q["id"], **than}).status_code, 422, than)
        self.assertEqual(self.hoi(self.tra(lo, q["id"], "MYR")), [])

    def test_mot_phan_la_thb(self):
        """03 dòng MYR + 02 dòng THB: ghi 03, chờ 02, 0 câu hỏi; dòng chỉ có số đơn vẫn ghi."""
        lo = self.nap_tien(*((n, "Shop A", 100, 2, "MYR") for n in (1, 2, 3)), (4, "Shop A", 500, 2, "THB"), (5, "Shop B", 500, 2, "THB"), (6, "Shop B", None, 3, "THB"))
        x = self.xem(lo)
        b, = [y for y in x["bao"] if y["ma"] == "tien_chua_ghi"]
        self.assertEqual((self.hoi(x), b["so"], b["them"]["dong"]), ([], 2, [{"tien": "THB", "shop": "S1", "ten": "Shop A", "so_dong": 1}, {"tien": "THB", "shop": "S2", "ten": "Shop B", "so_dong": 1}]))
        self.assertEqual([y["so"] for y in x["bao"] if y["ma"] == "cho"], [2])
        self.ghi(lo)
        self.assertEqual(self.so("gmv", "so_don"), {**{("S1", n, f): v for n in (1, 2, 3) for f, v in (("gmv", 10_000), ("so_don", 2))}, ("S2", 6, "so_don"): 3})

    def test_ca_tep_la_thb(self):
        """Loại tiền ở từng hàng, hoặc ở tiêu đề cột: 0 số ghi được, có lý do."""
        for tien in (True, False):
            with self.subTest(tien):
                lo = self.nap_tien(*((n, "Shop A", 500, 2, *(["THB"] if tien else [])) for n in (1, 2)), ten=f"{tien}.csv", tien=tien, td="GMV" if tien else "GMV (THB)")
                x = self.xem(lo)
                self.assertEqual((self.hoi(x), x["duoc_ghi"], [y["so"] for y in x["bao"] if y["ma"] == "tien_chua_ghi"]), ([], False, [2]))
                self.assertEqual(self.goi_api(lo, "ghi", {"dau_xem": x["dau_xem"]}).status_code, 409)
        self.assertEqual(self.so(), {})

    def test_shop_khai_myr_tep_ghi_usd(self):
        """Loại ghi được mà khác loại shop khai thì vẫn hỏi như cũ, nút chỉ có các loại ghi được."""
        lo = self.nap_tien((1, "Shop A", 100, 2, "USD"))
        q, = self.xem(lo)["cau"]
        self.assertEqual((q["id"], {c["ma"] for c in q["chon"]} - {"de_cho"}), ("CH3::S1:USD", {"MYR", "USD", "VND"}))
        self.assertEqual(self.goi_api(lo, "traloi", {"cau": q["id"], "chon": "SGD", "them": None}).status_code, 422)
