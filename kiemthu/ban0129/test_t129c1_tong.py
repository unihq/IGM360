"""T129-C1: tệp chỉ có tổng tháng, tổng tuần (QĐ926, QĐ927, QĐ929, QĐ936). Shop không có ngày nào trong tệp thì ghi tổng vào đúng kỳ; có số ngày thì tổng chỉ
để so. Không bao giờ cộng tổng với số ngày; báo cáo đổi số thì nói trước khi ghi.

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
import unittest
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from maychu.dulieu import ketnoi, muigio
from maychu.hethong import baocao, bocuc, ghiso, napghi, nguonso
from maychu.hethong.mohinh import bannhin, docgia

T11, T12, W48, W49 = "2026-11", "2026-12", "2026-W48", "2026-W49"
TEN = {"ngay": "Ngày", "thang": "Tháng", "tuan": "Tuần", "shop": "Shop", "gmv": "GMV (RM)", "so_don": "Số đơn", "qc_gmvmax": "GMV Max (RM)"}
KIEU = {"ngay": "ngay", "thang": "ngay", "tuan": "ngay", "shop": "chu", "gmv": "tien", "so_don": "so", "qc_gmvmax": "tien"}


def ng(thang, tu, den, so, shop="Shop A"):
    return [(f"2026-{thang:02d}-{n:02d}", shop, so, 2) for n in range(tu, den + 1)]


class NenTong(c1g.NenGhi):
    def setUp(self):
        super().setUp()
        self.addCleanup(mock.patch.stopall)
        self.hom_nay("2026-12-22")

    def hom_nay(self, n):
        if getattr(self, "_va", None):
            self._va.stop()
        self._va = mock.patch.object(muigio, "hom_nay", return_value=n)
        self._va.start()

    def nap_ky(self, *bang, ten="tong.csv", nho=False, nhan=None):
        """`bang` = (các cột, các hàng); nhiều bảng thì nối tiếp trong 01 trang → mã lô, đã đọc xong. `nhan` = ngày nhận tệp."""
        if not isinstance(bang[0][0], tuple):
            bang = (bang,)
        dong, khoi = [], []
        for cot, hang in bang:
            td = len(dong) + 1
            dong += [";".join(TEN[f] for f in cot), *(";".join("" if v is None else str(v) for v in h) for h in hang), ""]
            khoi.append({"ten": f"b{td}", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [td], "hang_dau": td + 1, "hang_cuoi": td + len(hang),
                         "cot": [{"cot": "ABCDEFGH"[i], "truong": f, "kieu": KIEU[f]} for i, f in enumerate(cot)]})
        lo = self.lo_moi("\n".join(dong).encode(), ten)
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": khoi}
        if nho:
            self.doc(lo, ct)
        else:
            with mock.patch.object(bocuc, "tim", return_value=None):
                self.doc(lo, ct)
        self.sql("Dulieu_Chinh", "UPDATE lonap SET tao_luc = ? WHERE id = ?", f"{nhan or muigio.hom_nay()}T08:00:00+07:00", lo)
        return lo

    def sql(self, tep, cau, *ts):
        if not cau.startswith("UPDATE"):
            return super().sql(tep, cau, *ts)
        cn = ketnoi.mo(tep, self.dl)
        try:
            cn.execute(cau, ts)
        finally:
            cn.close()

    def ngay_(self, hang, **k):
        return self.nap_ky(("ngay", "shop", "gmv", "so_don"), hang, ten=k.pop("ten", "ngay.csv"), **k)

    def thang_(self, *hang, **k):
        return self.nap_ky(("thang", "shop", "gmv", "so_don"), hang, **k)

    def tuan_(self, *hang, **k):
        return self.nap_ky(("tuan", "shop", "gmv", "so_don"), hang, **k)

    def ghi_(self, lo):
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        return lo

    def bc(self, ky, shop="S1", nhom="ban"):
        """Số báo cáo kỳ `ky` lấy: (nguồn, GMV)."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            x = nguonso.chon(ky, nguonso.doc(cn, ky, thumuc=self.dl), muigio.hom_nay()).get((shop, nhom))
        finally:
            cn.close()
        return x and (x["nguon"], x["so"].get(("gmv", "MYR"), 0) // 100)

    def kho(self):
        """Mọi dòng GMV đang tính: {(shop, ky, ngay): số}."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            con = {c.id for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con}
            return {(s, k, n): v // 100 for i, s, k, n, v in cn.execute("SELECT c.id, s.ma, c.ky, c.ngay, c.sotien_nguyente FROM chiso_shop c JOIN shop s ON s.id = c.shop_id WHERE c.ma_chiso = 'gmv'") if i in con}
        finally:
            cn.close()

    def doi(self, x, *f):
        return [tuple(y[g][0]["so"] // 100 if g in ("truoc", "sau") and y[g] else y[g] for g in f or ("ky", "truoc", "sau", "nguon")) for y in ((x["sosanh"] or {}).get("thang") or ())]

    def bao(self, x, ma):
        return next((b for b in x["bao"] if b["ma"] == ma), None)

    def bo(self, lo):
        r = self.c.post(f"/api/congnap/lo/{lo}/loaibo", json={}, headers=H)
        self.assertEqual(r.status_code, 200, r.text[:300])


class KiemThang(NenTong):
    def test_chi_co_tong_thang(self):
        lo = self.thang_(("11/2026", "Shop A", 55000, 61))
        x = self.xem(lo)
        self.assertEqual((x["cau"], x["duoc_ghi"], x["tu"], x["den"]), ([], True, "2026-11-01", "2026-11-30"))
        s, = x["theo_shop"]
        self.assertEqual((s["ngay"], s["tuan"], s["thang"], s["gmv"]["so"]), (None, None, {"so": 1, "tu": "2026-11-01", "den": "2026-11-30"}, 5500000))
        self.ghi(lo)
        self.assertEqual((self.kho(), self.bc(T11), self.bc("2026-11-01"), self.bc(W48)), ({("S1", T11, None): 55000}, ("tong", 55000), None, None))
        self.assertEqual(self.dc("SELECT ky_tu, ky_den, so_dong_nhan FROM lonap WHERE id = ?", lo), [("2026-11-01", "2026-11-30", 1)])
        self.assertEqual(napghi.dong_goc("S1", T11, "gmv", self.dl)["vi_tri"], [[bannhin.TEN_CSV, 2]])

    def test_roi_nap_tung_ngay(self):
        """55.000; thêm 20 ngày × 1.800 thì tháng vẫn 55.000; đủ 30 ngày thì 54.000 và nói trước khi ghi; loại bỏ lô cuối thì về 55.000."""
        self.ghi_(self.thang_(("11/2026", "Shop A", 55000, 61)))
        lo = self.ngay_(ng(11, 1, 20, 1800))
        x = self.xem(lo)
        self.assertEqual(self.doi(x), [], "báo cáo tháng không đổi thì không nêu")
        self.ghi(lo)
        self.assertEqual((self.bc(T11), self.bc("2026-11-05")), (("tong", 55000), ("ngay", 1800)))
        lo = self.ngay_(ng(11, 21, 30, 1800), ten="cuoi.csv")
        x = self.xem(lo)
        self.assertEqual((self.hoi(x), self.doi(x, "ky", "truoc", "sau", "nguon_cu", "nguon", "co", "phaico")), ([], [(T11, 55000, 54000, "tong", "ngay", 30, 30)]))
        self.assertTrue(x["sosanh"]["thang"][0]["lech"])
        r = self.ghi(lo)
        self.assertEqual(self.bc(T11), ("ngay", 54000))
        self.assertEqual([(y["ky"], y["truoc"][0]["so"], y["sau"][0]["so"]) for y in r["da_ghi"]["thang"]], [(T11, 5400000, 5500000)], "hộp loại bỏ lô nêu số cũ, số mới của tháng")
        self.bo(lo)
        self.assertEqual(self.bc(T11), ("tong", 55000))

    def test_tong_giua_thang_cong_cac_ngay_sau(self):
        """QĐ938: tổng 900 nạp ngày 10/12; ngày tới hết 10/12 không cộng thêm, ngày 11–15 cộng 500 thành 1.400; bỏ tệp ngày thì về 900; đủ các ngày trước thì lấy các ngày."""
        self.ghi_(self.thang_(("12/2026", "Shop A", 900, 9), nhan="2026-12-10"))
        self.assertEqual(self.bc(T12), ("tong", 900))
        lo = self.ngay_(ng(12, 8, 10, 100), ten="dau.csv")
        self.assertEqual(self.doi(self.xem(lo)), [])
        self.ghi(lo)
        lo = self.ngay_(ng(12, 11, 15, 100), ten="sau.csv")
        x = self.xem(lo)
        self.assertEqual((self.hoi(x), self.doi(x, "ky", "truoc", "sau", "nguon_cu", "nguon", "co", "nap", "them")), ([], [(T12, 900, 1400, "tong", "tong", 8, "2026-12-10", 5)]))
        self.assertIsNone(x["sosanh"]["thang"][0]["lech"])
        r = self.ghi(lo)
        self.assertEqual((self.bc(T12), [(y["truoc"][0]["so"], y["sau"][0]["so"], y["them"]) for y in r["da_ghi"]["thang"]]), (("tong", 1400), [(140000, 90000, 0)]))
        self.bo(lo)
        self.assertEqual(self.bc(T12), ("tong", 900))
        self.ghi_(self.ngay_(ng(12, 11, 15, 100), ten="sau2.csv", nhan="2026-12-23"))
        self.ghi_(self.ngay_(ng(12, 1, 7, 100), ten="du.csv"))
        self.assertEqual(self.bc(T12), ("ngay", 1500))

    def test_tong_sau_mot_phan_ngay(self):
        self.ghi_(self.ngay_(ng(11, 1, 20, 1800)))
        lo = self.thang_(("11/2026", "Shop A", 55000, 61))
        x = self.xem(lo)
        self.assertEqual((self.hoi(x), self.doi(x, "ky", "truoc", "sau", "nguon", "co", "phaico")), ([], [(T11, 36000, 55000, "tong", 20, 30)]))
        self.ghi(lo)
        self.assertEqual((self.bc(T11), len(self.kho())), (("tong", 55000), 21))

    def test_cac_ngay_da_lon_hon_tong(self):
        """QĐ936: 20 ngày cộng 36.000 mà tổng ghi 30.000: lấy 36.000, báo 02 số."""
        self.ghi_(self.ngay_(ng(11, 1, 20, 1800)))
        lo = self.thang_(("11/2026", "Shop A", 30000, 33))
        x = self.xem(lo)
        self.assertEqual(self.doi(x), [(T11, 36000, 36000, "ngay")])
        self.assertTrue(x["sosanh"]["thang"][0]["lech"])
        self.ghi(lo)
        self.assertEqual(self.bc(T11), ("ngay", 36000))

    def test_du_ngay_thi_tong_chi_de_so(self):
        self.ghi_(self.ngay_(ng(11, 1, 30, 1800)))
        truoc = self.kho()
        x = self.xem(self.thang_(("11/2026", "Shop A", 55000, 60)))
        self.assertEqual((x["duoc_ghi"], x["so_dong"], x["cau"], self.doi(x)), (False, 0, [], []))
        b = self.bao(x, "tong_doichieu")
        d, = b["them"]["dong"]
        self.assertEqual((b["them"]["nguon"], b["them"]["lech"], d["shop"], d["ky"], d["so_ngay"], d["tep"]["so"], d["ngay"]["so"], d["lech"]), ("kho", 1, "S1", T11, 30, 5500000, 5400000, True))
        self.assertEqual(self.kho(), truoc)

    def test_thang_dang_chay_khong_tu_nhay_so(self):
        """Đủ 21 ngày rồi nạp tổng tháng 12 lúc 22/12: chỉ để so. Hôm sau, năm sau mở lại, không ai nạp gì thì số không đổi."""
        self.ghi_(self.ngay_(ng(12, 1, 21, 1880)))
        x = self.xem(self.thang_(("12/2026", "Shop A", 40000, 300)))
        self.assertEqual((x["duoc_ghi"], self.bc(T12)), (False, ("ngay", 39480)))
        self.ghi_(self.thang_(("12/2026", "Shop B", 40000, 300), ten="b.csv"))
        for n in ("2026-12-23", "2027-01-05"):
            self.hom_nay(n)
            self.assertEqual((self.bc(T12), self.bc(T12, "S2")), (("ngay", 39480), ("tong", 40000)))

    def test_shop_moi_khong_bi_coi_la_du_ngay(self):
        self.ghi_(self.ngay_(ng(11, 29, 30, 100)))
        lo = self.thang_(("11/2026", "Shop A", 55000, 61))
        self.assertTrue(self.xem(lo)["duoc_ghi"])
        self.ghi(lo)
        self.assertEqual(self.bc(T11), ("tong", 55000))

    def test_nap_lai_tong(self):
        a = self.ghi_(self.thang_(("11/2026", "Shop A", 55000, 61)))
        lo = self.thang_(("11/2026", "Shop A", 56000, 62), ten="moi.csv")
        x = self.xem(lo)
        self.assertEqual((x["sosanh"]["doi"], self.doi(x)), (1, [(T11, 55000, 56000, "tong")]))
        self.ghi(lo)
        self.assertEqual((self.kho(), self.tt(a)), ({("S1", T11, None): 56000}, "xong"))

    def test_nap_lai_y_nguyen_doi_ngay_nhan(self):
        """Tổng như cũ, tệp mới: dòng đổi sang lô mới để ngày nhận tệp đúng."""
        self.ghi_(self.thang_(("12/2026", "Shop A", 40000, 300), nhan="2026-12-10"))
        self.hom_nay("2026-12-23")
        lo = self.ghi_(self.thang_(("12/2026", "Shop A", 40000, 300), ("12/2026", "Shop B", 9, 1), ten="b.csv"))
        self.assertEqual(self.dc("SELECT DISTINCT c.lonap_id FROM chiso_shop c JOIN shop s ON s.id = c.shop_id WHERE s.ma = 'S1'"), [(lo,)])

    def test_co_ngay_trong_tep_thi_tong_khong_ghi(self):
        """QĐ936: bảng 12 tháng đi cùng sổ ngày tháng 12: tháng 12 để so, tháng 10, 11 ghi tổng."""
        lo = self.nap_ky((("ngay", "shop", "gmv", "so_don"), ng(12, 1, 3, 100)), (("thang", "shop", "gmv", "so_don"), [("10/2026", "Shop A", 900, 9), ("11/2026", "Shop A", 800, 8), ("12/2026", "Shop A", 350, 6)]))
        x = self.xem(lo)
        b = self.bao(x, "tong_doichieu")
        d, = b["them"]["dong"]
        self.assertEqual((x["cau"], b["them"]["nguon"], d["ky"], d["so_ngay"], d["tep"]["so"], d["ngay"]["so"], d["lech"]), ([], "tep", T12, 3, 35000, 30000, True))
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", "2026-10", None): 900, ("S1", T11, None): 800} | {("S1", T12, f"2026-12-0{n}"): 100 for n in (1, 2, 3)})

    def test_moi_shop_mot_cach_ghi(self):
        self.ghi_(self.nap_ky((("ngay", "shop", "gmv", "so_don"), ng(11, 1, 30, 100)), (("thang", "shop", "gmv", "so_don"), [("11/2026", "Shop B", 5000, 50)])))
        self.assertEqual((self.bc(T11), self.bc(T11, "S2")), (("ngay", 3000), ("tong", 5000)))

    def test_quang_cao_xet_rieng(self):
        """Shop có GMV theo ngày, quảng cáo chỉ có tổng tháng: GMV của tháng để so, quảng cáo thì ghi."""
        lo = self.nap_ky((("ngay", "shop", "gmv", "so_don"), ng(11, 1, 30, 100)), (("thang", "shop", "gmv", "qc_gmvmax"), [("11/2026", "Shop A", 3000, 500)]))
        x = self.xem(lo)
        d, = self.bao(x, "tong_doichieu")["them"]["dong"]
        self.assertEqual((x["cau"], d["nhom"], d["lech"]), ([], "ban", False))
        self.ghi(lo)
        self.assertEqual((self.bc(T11), self.bc(T11, nhom="qc")[0], self.dc("SELECT ky, ngay, sotien_nguyente FROM quangcao_tieu")), (("ngay", 3000), "tong", [(T11, None, 50000)]))

    def test_thieu_dong_tong_chi_so_voi_dong_tong(self):
        """Tệp sau của cùng nguồn thiếu tháng 10: hỏi dòng tháng 10 còn hay không; số từng ngày không bị hỏi."""
        self.ghi_(self.ngay_(ng(11, 1, 3, 100)))
        self.ghi_(self.thang_(("09/2026", "Shop A", 1, 1), ("10/2026", "Shop A", 900, 9), ("11/2026", "Shop A", 800, 8)))
        lo = self.thang_(("09/2026", "Shop A", 1, 1), ("11/2026", "Shop A", 800, 8))
        x = self.xem(lo)
        q, = (q for q in x["cau"] if q["traloi"] is None)
        self.assertEqual((q["ma"], q["so_dong"]), ("CH13", 1))

    def test_so_ngay_khong_hoi_dong_thang(self):
        self.ghi_(self.thang_(("11/2026", "Shop A", 800, 8), ten="so.csv"))
        self.assertEqual(self.hoi(self.xem(self.ngay_(ng(11, 1, 5, 100), ten="so.csv"))), [])

    def test_quy_nam_chua_ghi(self):
        lo = self.thang_(("11/2026", "Shop A", 800, 8), ("Quý 4/2026", "Shop A", 2400, 24))
        x = self.xem(lo)
        self.assertEqual((x["cau"], x["so_dong"], self.bao(x, "ky_khac")["so"]), ([], 1, 1))


class KiemTuan(NenTong):
    def test_tong_tuan_chi_vao_ky_tuan(self):
        self.ghi_(self.tuan_(("30/11/2026 - 06/12/2026", "Shop A", 12000, 300)))
        self.assertEqual((self.kho(), self.bc(W49), self.bc(T11), self.bc(T12)), ({("S1", W49, None): 12000}, ("tong", 12000), None, None))
        self.ghi_(self.ngay_([("2026-12-01", "Shop A", 1500, 2), ("2026-12-02", "Shop A", 1500, 2), ("2026-12-04", "Shop A", 1500, 2)]))
        self.assertEqual(self.bc(W49), ("tong", 12000))
        lo = self.ngay_([("2026-11-30", "Shop A", 1700, 2), *ng(12, 1, 6, 1700)], ten="du.csv")
        self.assertEqual(self.doi(self.xem(lo)), [(W49, 12000, 11900, "ngay")])
        self.ghi(lo)
        self.assertEqual(self.bc(W49), ("ngay", 11900))

    def test_tuan_va_thang_khong_cong(self):
        lo = self.nap_ky((("tuan", "shop", "gmv", "so_don"), [("02/11/2026 - 08/11/2026", "Shop A", 7000, 70), ("09/11/2026 - 15/11/2026", "Shop A", 6000, 60)]),
                         (("thang", "shop", "gmv", "so_don"), [("11/2026", "Shop A", 30000, 300)]))
        x = self.xem(lo)
        s, = x["theo_shop"]
        self.assertEqual((x["cau"], x["so_dong"], s["gmv"]["so"], s["so_don"], s["tuan"]["so"], s["thang"]["so"]), ([], 3, 3000000, 300, 2, 1))
        self.ghi(lo)
        self.assertEqual((self.bc(T11), self.bc("2026-W45"), self.bc("2026-W46")), (("tong", 30000), ("tong", 7000), ("tong", 6000)))
        x = self.xem(self.ngay_(ng(12, 1, 2, 10), ten="khac.csv"))
        self.assertEqual([t["so"] // 100 for t in x["sosanh"]["tong"]["gmv"]["truoc"]] if "gmv" in x["sosanh"]["tong"] else None, None if "gmv" not in x["sosanh"]["tong"] else [30000])

    def test_tuan_lech(self):
        """QĐ929: tuần Chủ nhật tới thứ Bảy: hỏi 01 câu cho cả bảng; ghi vào tuần trùng nhiều ngày nhất, giữ khoảng thật."""
        lo = self.tuan_(("29/11/2026 - 05/12/2026", "Shop A", 12000, 300), ("06/12/2026 - 12/12/2026", "Shop A", 9000, 200))
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual((q["id"], q["ly"], [c["ma"] for c in q["chon"]], q["so_dong"], q["dulieu"]["khoang"][0], q["chon"][0]["ketqua"]),
                         ("CH5::tep:tuan_lech", "tuan_lech", ["ghi_tuan", "khong_ghi", "de_cho"], 2, {"tu": "2026-11-29", "den": "2026-12-05"}, {"tu": "2026-11-30", "den": "2026-12-06"}))
        self.tra(lo, q["id"], "ghi_tuan")
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", W49, None): 12000, ("S1", "2026-W50", None): 9000})
        self.assertEqual(napghi.dong_goc("S1", W49, "gmv", self.dl)["khoang"], ["2026-11-29", "2026-12-05"])
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            ds = [baocao.so_lieu(cn, k, None, None, "2026-12-22", self.dl)["the"]["doanhthu"]["tong"] for k in (W49, T12)]
        finally:
            cn.close()
        self.assertEqual([t.get("khoang") for t in ds[0]], [{"tu": "2026-11-29", "den": "2026-12-05"}], "màn báo cáo nói rõ là số của những ngày nào")
        self.assertEqual(ds[1], [])

    def test_tuan_lech_khong_ghi(self):
        lo = self.tuan_(("29/11/2026 - 05/12/2026", "Shop A", 12000, 300))
        x = self.tra(lo, "CH5::tep:tuan_lech", "khong_ghi")
        self.assertEqual((x["duoc_ghi"], self.hoi(x), x["so_dong"]), (False, [], 0))

    def test_hai_tuan_cua_tep_roi_vao_mot_tuan(self):
        lo = self.tuan_(("28/11/2026 - 02/12/2026", "Shop A", 700, 30), ("03/12/2026 - 06/12/2026", "Shop A", 400, 20))
        x = self.tra(lo, "CH5::tep:tuan_lech", "ghi_tuan")
        self.assertEqual((self.bao(x, "tuan_trung")["so"], self.hoi(x)), (1, []))
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", W49, None): 400})

    def test_chi_ghi_so_tuan(self):
        """"Tuần 49" không nói từ ngày nào: hỏi kèm khoảng ngày."""
        lo = self.tuan_(("W49/2026", "Shop A", 12000, 300))
        q, = self.xem(lo)["cau"]
        self.assertEqual((q["ly"], [(c["ma"], c["ketqua"] and c["ketqua"]["tu"]) for c in q["chon"]], q["dulieu"]["tuan"]),
                         ("so_tuan", [("dung", "2026-11-30"), ("tuan_truoc", "2026-11-23"), ("tuan_sau", "2026-12-07"), ("de_cho", None)], [{"so": 49, "nam": 2026}]))
        self.tra(lo, q["id"], "dung")
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", W49, None): 12000})


class KiemNgayLaKy(NenTong):
    """Cột ngày mà mỗi ngày là tên của cả tuần, cả tháng: trả lời xong thì ghi đúng kỳ, 0 số ở ngày đó; nhớ theo bố cục."""
    HOI_MOT_NGAY = True

    def test_mot_ngay_la_ca_tuan(self):
        lo = self.ngay_([("2026-11-23", "Shop A", 7000, 90)])
        q, = self.xem(lo)["cau"]
        self.assertEqual([(c["ma"], c["ketqua"]) for c in q["chon"]], [("dung", {"tu": "2026-11-23", "den": "2026-11-23"}), ("tuan_dau", {"tu": "2026-11-23", "den": "2026-11-29"}),
                                                                       ("thang", {"tu": "2026-11-01", "den": "2026-11-30"}), ("de_cho", None)])
        x = self.tra(lo, q["id"], "tuan_dau")
        self.assertEqual((x["theo_shop"][0]["tuan"], x["theo_shop"][0]["ngay"]), ({"so": 1, "tu": "2026-11-23", "den": "2026-11-29"}, None))
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", W48, None): 7000})

    def test_nho_tuan_cho_tep_sau(self):
        """Tệp sau cùng thứ thì không hỏi lại; khác thứ thì hỏi."""
        lo = self.ngay_([("2026-11-23", "Shop A", 7000, 90)], nho=True)
        self.tra(lo, self.hoi(self.xem(lo))[0], "tuan_dau")
        self.ghi(lo)
        b = self.ngay_([("2026-11-30", "Shop A", 8000, 95)], ten="b.csv", nho=True)
        x = self.xem(b)
        self.assertEqual((self.hoi(x), x["theo_shop"][0]["tuan"]), ([], {"so": 1, "tu": "2026-11-30", "den": "2026-12-06"}))
        self.ghi(b)
        c = self.ngay_([("2026-12-09", "Shop A", 8500, 97)], ten="c.csv", nho=True)
        self.assertEqual(self.hoi(self.xem(c)), ["CH5::tep:mot_ngay"])
        self.assertEqual(self.kho(), {("S1", W48, None): 7000, ("S1", W49, None): 8000})

    def test_nho_thang_ngay_cuoi_thang(self):
        """Ngày 31/10, 30/11 đều là ngày cuối tháng: đã nhớ "cả tháng" thì tệp sau không hỏi lại."""
        lo = self.ngay_([("2026-09-30", "Shop A", 7000, 90)], nho=True)
        self.tra(lo, self.hoi(self.xem(lo))[0], "thang")
        self.ghi(lo)
        b = self.ngay_([("2026-10-31", "Shop A", 8000, 95)], ten="b.csv", nho=True)
        self.assertEqual(self.hoi(self.xem(b)), [])
        self.ghi(b)
        self.assertEqual(self.kho(), {("S1", "2026-09", None): 7000, ("S1", "2026-10", None): 8000})

    def test_da_ghi_la_ngay_roi_doi_thanh_tuan(self):
        """Ghi lại với câu trả lời khác: số rời ngày 23/11, sang cả tuần, không nằm ở 02 chỗ."""
        lo = self.ngay_([("2026-11-23", "Shop A", 7000, 90)])
        cau = self.hoi(self.xem(lo))[0]
        self.tra(lo, cau, "dung")
        self.ghi(lo)
        self.assertEqual(self.kho(), {("S1", T11, "2026-11-23"): 7000})
        self.tra(lo, cau, "tuan_dau")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.kho(), {("S1", W48, None): 7000})
        self.tra(lo, cau, "dung")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.kho(), {("S1", T11, "2026-11-23"): 7000})

    def test_shop_ghi_tuan_trong_so_ngay(self):
        lo = self.ngay_([*ng(11, 1, 30, 100), *((n, "Shop B", 700, 7) for n in ("2026-11-16", "2026-11-23", "2026-11-30"))])
        q, = self.xem(lo)["cau"]
        x = self.tra(lo, q["id"], "tuan_dau")
        self.assertEqual([(s["shop"], s["ngay"] and s["ngay"]["so"], s["tuan"] and s["tuan"]["so"], s["gmv"]["so"]) for s in x["theo_shop"]], [("S1", 30, None, 300000), ("S2", None, 3, 210000)])
        self.ghi(lo)
        self.assertEqual({k: v for k, v in self.kho().items() if k[0] == "S2"}, {("S2", k, None): 700 for k in ("2026-W47", W48, W49)})


class KiemDocKy(unittest.TestCase):
    """Chữ trong ô thành kỳ: 2026-11 (tháng), 2026-W49 (thứ Hai tới Chủ nhật), "đầu/cuối" (khoảng khác), W49/2026 (chỉ có số tuần), ~… (chưa ghi được)."""

    def doc(self, *chu, **k):
        c = docgia.CotNgay([(x, "chu", x) for x in chu], **k)
        return [c.doc((x, "chu", x))[:2] for x in chu]

    def test_thang(self):
        self.assertEqual({x for x, _ in self.doc("T11/2026", "11/2026", "Tháng 11 năm 2026", "2026-11", "Nov 2026", "tháng 11/26")}, {T11})
        self.assertEqual(self.doc("Tháng 11"), [(None, "thieu_nam")])
        self.assertEqual(self.doc("T5", "T11", nam=2026)[0], (None, "loi"), "T5 có thể là thứ Năm")
        self.assertEqual(self.doc("T5", "5", nam=2026, loai="thang"), [("2026-05", None)] * 2)

    def test_tuan(self):
        self.assertEqual(self.doc("30/11 – 06/12", "Tuần 49 (30/11 - 06/12)", "từ 30/11 đến 06/12/2026", nam=2026), [(W49, None)] * 3)
        self.assertEqual(self.doc("28/12/2026 - 03/01/2027", "29/11/2026 - 05/12/2026", "01/11/2026 - 30/11/2026"), [("2026-W53", None), ("2026-11-29/2026-12-05", None), (T11, None)])
        self.assertEqual(self.doc("30/11 – 06/12"), [(None, "thieu_nam")])
        self.assertEqual(self.doc("Tuần 49", "W49", nam=2026), [("W49/2026", None)] * 2)

    def test_khong_doan(self):
        self.assertEqual(self.doc("Tổng", "Tổng tháng 11", "Tuần này", "th 5/11", nam=2026), [(None, "loi")] * 4)
        self.assertEqual([x[0][0] for x in self.doc("Quý 4/2026", "Năm 2026")], ["~", "~"])

    def test_ngay_ky(self):
        self.assertEqual([docgia.la_ky(x) for x in ("2026-11-05", T11, W49, "2026-13", "2026-11-29/2026-12-05", "~Quý 4", None)], [True, True, True, False, False, False, False])
        self.assertEqual(docgia.tuan_chong({("S1", False, "2026-W45"), ("S1", False, T11), ("S1", False, "2026-W51"), ("S2", False, "2026-W45")}), {("S1", False, "2026-W45")})
