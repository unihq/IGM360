"""T129-R1: chọn nguồn số cho báo cáo: số từng ngày hay tổng tháng, tổng tuần (QĐ35, QĐ926, QĐ927). Tên giả, số giả, 0 mạng."""
import random
import unittest

from kiemthu.ban0129.khung_t129r import NenBaoCao, ngay
from maychu.hethong import nguonso

T11, T12, W49 = "2026-11", "2026-12", "2026-W49"
M = ("gmv", "MYR")


class KiemKhoang(unittest.TestCase):
    def test_khoang(self):
        for ky, ra in ((T11, ("2026-11-01", "2026-11-30")), ("2024-02", ("2024-02-01", "2024-02-29")), (W49, ("2026-11-30", "2026-12-06")),
                       ("2026-W53", ("2026-12-28", "2027-01-03")), ("2026-11-05", ("2026-11-05", "2026-11-05"))):
            self.assertEqual(nguonso.khoang(ky), ra)

    def test_sai(self):
        for ky in ("", None, 5, "2026", "2026-13", "2026-00", "2026-1", "2026-W00", "2026-W54", "2025-W53", "2026-W5", "2026-11-31", "2026-11-05 ", "2026-11\n", "٢٠٢٦-11", "2026-w49", "0000-01"):
            with self.subTest(ky), self.assertRaises(ValueError):
                nguonso.khoang(ky)


class KiemChon(NenBaoCao):
    def chon(self, ky, hn=None, nhom="ban", shop="S1"):
        cn = self.cn()
        return nguonso.chon(ky, nguonso.doc(cn, ky, thumuc=self.dl), hn or self.HOM_NAY).get((shop, nhom))

    def gmv(self, ky, hn=None):
        x = self.chon(ky, hn)
        return (x["nguon"], x["so"].get(M)) if x else None

    # ---- bảng chọn nguồn
    def test_chi_co_tong(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=55000)
        x = self.chon(T11)
        self.assertEqual(x, {"nguon": "tong", "so": {M: 55000}, "ngay": {}, "co": 30, "co_ngay": 0, "phaico": 30, "tron": True, "nap": "2026-12-05", "lech": None, "du": False, "tong": {M: 55000}, "phu": 30, "them": {}})
        self.assertIsNone(self.chon("2026-11-05"), "xem 01 ngày không dùng tổng tháng")
        self.assertIsNone(self.chon(W49))

    def test_mot_phan_ngay_van_lay_tong_khong_cong(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1800)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["so"], len(x["ngay"]), sum(o[M] for o in x["ngay"].values()), x["lech"]), ("tong", {M: 55000}, 20, 36000, None))
        self.assertEqual(self.gmv("2026-11-05"), ("ngay", 1800))

    def test_du_ngay_lay_ngay(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", gmv=1800)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["so"], x["co"], x["phaico"], x["tron"], x["nap"]), ("ngay", {M: 54000}, 30, 30, None, None))
        self.assertEqual(x["lech"], {"ngay": [{"tien": "MYR", "so": 54000}], "tong": [{"tien": "MYR", "so": 55000}]})

    def test_loai_bo_lo_ngay_thi_ve_tong(self):
        self.lo("T", "2026-12-05")
        self.lo("N", "2026-12-06")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1800)
        self.moi_ngay("S1", "2026-11-21", "2026-11-30", gmv=1800, lo="N")
        self.assertEqual(self.gmv(T11), ("ngay", 54000))
        self.chay(lambda c: c.execute("UPDATE lonap SET trangthai = 'loaibo' WHERE id = 'N'"))
        self.assertEqual(self.gmv(T11), ("tong", 55000))

    def test_ngay_lon_hon_tong(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=30000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1800)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["so"][M], x["co"], x["lech"]["tong"][0]["so"]), ("ngay", 36000, 20, 30000))

    def test_ngay_bang_tong_khong_bao_lech(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=54000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", gmv=1800)
        self.assertEqual((self.gmv(T11), self.chon(T11)["lech"]), (("ngay", 54000), None))

    def test_shop_moi_co_hai_ngay_khong_phai_du(self):
        self.lo("T", "2026-12-21")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-29", "2026-11-30", gmv=100)
        self.assertEqual(self.gmv(T11), ("tong", 55000))

    # ---- ngày nhận tệp
    def test_thang_dang_chay_khong_tu_doi_so(self):
        """Đủ 21 ngày tới trước ngày nhận tệp tổng: lấy các ngày, hôm sau và tháng sau mở lại vẫn vậy."""
        self.them("S1", T12, gmv=40000)
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=1880)
        for hn in ("2026-12-22", "2026-12-23", "2027-01-05"):
            self.assertEqual(self.gmv(T12, hn), ("ngay", 39480), hn)

    def test_ghi_lai_dung_tep_khong_doi_so(self):
        self.them("S1", T12, gmv=40000)
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=1880)
        self.chay(lambda c: c.execute("UPDATE lonap SET xong_luc = '2027-01-05T10:00:00+07:00'"))
        self.assertEqual(self.gmv(T12, "2027-01-05"), ("ngay", 39480))

    def test_tong_chua_tron_ky(self):
        self.them("S1", T12, gmv=40000)
        x = self.chon(T12, "2027-01-05")
        self.assertEqual((x["nguon"], x["tron"], x["nap"], x["co"], x["phaico"]), ("tong", False, "2026-12-22", 21, 31))
        self.lo("T", "2026-12-31")
        self.them("S1", T12, "T", gmv=41000)
        self.assertFalse(self.chon(T12, "2027-01-05")["tron"], "nhận đúng ngày cuối tháng: chưa hết ngày đó")

    def test_ngay_nhan_theo_mui_gio(self):
        self.chay(lambda c: c.execute("INSERT INTO lonap (id, trangthai, tao_luc) VALUES ('U', 'xong', '2026-11-30T20:00:00+00:00')"))
        self.them("S1", T11, "U", gmv=5)
        self.assertEqual((self.chon(T11)["nap"], self.chon(T11)["tron"]), ("2026-12-01", True))

    def test_tep_nhan_ngay_dau_ky_khong_phai_du_ngay(self):
        self.lo("T", "2026-11-01")
        self.them("S1", T11, "T", gmv=55000)
        self.them("S1", "2026-11-02", gmv=100)
        self.assertEqual(self.gmv(T11), ("tong", 55100), "tổng nhận ngày 01 chưa thể gồm ngày 02")
        self.lo("C", "2026-10-31")
        self.them("S1", T11, "C", gmv=55000)
        self.assertEqual(self.gmv(T11), ("tong", 55000), "nhận trước cả kỳ: không cộng thêm")

    def test_lo_khong_ro_ngay_nhan(self):
        self.chay(lambda c: c.execute("INSERT INTO lonap (id, trangthai) VALUES ('K', 'xong')"))
        self.them("S1", T11, "K", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=100)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["nap"], x["tron"], x["co"]), ("tong", None, False, 20))

    def test_hai_lo_giu_tong(self):
        """GMV và hủy ở 02 tệp: hạn lấy theo tệp có GMV, trọn kỳ khi cả 02 tệp nhận sau kỳ."""
        self.lo("A", "2026-11-10")
        self.lo("B", "2026-12-02")
        self.them("S1", T11, "A", giatri_huy=10)
        self.them("S1", T11, "B", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-09", gmv=100)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["nap"], x["tron"]), ("tong", "2026-12-02", False))

    # ---- hôm nay, tương lai
    def test_hom_nay_khong_tinh(self):
        self.moi_ngay("S1", "2026-12-20", "2026-12-23", gmv=100)
        x = self.chon(T12)
        self.assertEqual((sorted(x["ngay"]), x["so"], x["co"], x["phaico"]), (["2026-12-20", "2026-12-21"], {M: 200}, 2, 21))
        x = self.chon(T12, "2026-12-01")
        self.assertEqual((x["nguon"], x["so"], x["ngay"], x["co"], x["phaico"]), (None, {}, {}, 0, 0))

    # ---- thiếu cột, khác loại tiền
    def test_tong_thieu_gmv(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", so_don=99, giatri_huy=7)
        self.moi_ngay("S1", "2026-11-01", "2026-11-03", gmv=100, so_don=1)
        x = self.chon(T11)
        self.assertEqual((x["nguon"], x["so"]), ("ngay", {M: 300, ("so_don", None): 300}))

    def test_ngay_thieu_gmv(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", so_don=5)
        self.assertEqual(self.chon(T11)["so"], {M: 55000})

    def test_khong_ai_co_gmv_thi_theo_so_don(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", so_don=99)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", so_don=4)
        self.assertEqual(self.chon(T11)["so"], {("so_don", None): 9900})
        self.moi_ngay("S1", "2026-11-21", "2026-11-30", so_don=4)
        self.assertEqual(self.chon(T11)["so"], {("so_don", None): 12000})

    def test_khac_loai_tien(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", tien="VND", gmv=9)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1800)
        self.assertEqual((self.chon(T11)["nguon"], self.chon(T11)["so"]), ("tong", {("gmv", "VND"): 9}), "chưa đủ ngày: không so được lớn hơn, lấy tổng")
        self.moi_ngay("S1", "2026-11-21", "2026-11-30", gmv=1800)
        self.assertEqual((self.chon(T11)["nguon"], self.chon(T11)["lech"]["tong"]), ("ngay", [{"tien": "VND", "so": 9}]))

    # ---- quảng cáo chọn riêng
    def test_quang_cao_chon_rieng(self):
        self.lo("T", "2026-12-05")
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", qc_gmvmax=150, qc_cads=50)
        x = self.chon(T11, nhom="qc")
        self.assertEqual((x["nguon"], sum(x["so"].values()), x["co"], self.gmv(T11)), ("ngay", 4000, 20, ("tong", 55000)))
        self.them("S1", T11, "T", qc_chung=7000)
        self.assertEqual(self.chon(T11, nhom="qc")["so"], {("qc_chung", "MYR"): 7000}, "không cộng tổng tháng với số ngày")
        self.them("S1", T11, "T", qc_cads=100)
        self.moi_ngay("S1", "2026-11-21", "2026-11-22", qc_gmvmax=4000)
        x = self.chon(T11, nhom="qc")
        self.assertEqual((x["nguon"], sum(x["so"].values()), x["lech"]["tong"]), ("ngay", 12000, [{"tien": "MYR", "so": 7100}]), "so bằng tổng quảng cáo mọi loại")

    # ---- tuần
    def test_tong_tuan(self):
        self.lo("T", "2026-12-08")
        self.them("S1", W49, "T", gmv=12000)
        self.assertEqual((self.gmv(W49), self.gmv(T11), self.gmv(T12)), (("tong", 12000), None, None))
        self.moi_ngay("S1", "2026-11-30", "2026-12-02", gmv=1500)
        self.assertEqual(self.gmv(W49), ("tong", 12000))
        self.chay(lambda c: c.execute("DELETE FROM chiso_shop WHERE ngay IS NOT NULL"))
        self.moi_ngay("S1", "2026-11-30", "2026-12-06", gmv=1700)
        self.assertEqual((self.gmv(W49), self.gmv(T11), self.gmv(T12)), (("ngay", 11900), ("ngay", 1700), ("ngay", 10200)))

    def test_tong_tuan_va_tong_thang(self):
        self.lo("T", "2027-01-08")
        self.them("S1", W49, "T", gmv=12000)
        self.them("S1", T12, "T", gmv=60000)
        self.assertEqual((self.gmv(W49, "2027-01-09"), self.gmv(T12, "2027-01-09")), (("tong", 12000), ("tong", 60000)))

    # ---- lọc dòng
    def test_dong_da_bo_va_shop_doi_phien_ban(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-04", gmv=100)
        self.xoa("ngay = '2026-12-02'")
        self.chay(lambda c: c.execute("UPDATE shop SET hieuluc_den = '2026-12-05'"))
        self.shop("S1", "Shop A mới", tu="2026-12-05", id="s1b", phienban=2)
        self.moi_ngay("S1", "2026-12-05", "2026-12-06", gmv=100, shop_id="s1b")
        cn = self.cn()
        ra = nguonso.chon(T12, nguonso.doc(cn, T12, thumuc=self.dl), self.HOM_NAY)
        self.assertEqual((list(ra), ra["S1", "ban"]["so"]), ([("S1", "ban")], {M: 500}))

    def test_doc_theo_shop(self):
        self.shop("S2", "Shop B")
        self.them("S1", "2026-12-01", gmv=1)
        self.them("S2", "2026-12-01", gmv=2, qc_cads=3)
        cn = self.cn()
        for loc, ra in ((None, {"S1", "S2"}), ("S2", {"S2"}), (["S1"], {"S1"}), ([], set())):
            self.assertEqual({d.shop for d in nguonso.doc(cn, T12, loc, self.dl)}, ra)
        d = nguonso.doc(cn, T12, "S1", self.dl)[0]
        self.assertEqual((d.ngay, d.ky, d.truong, d.tien, d.so, d.lo, d.nhan), ("2026-12-01", T12, "gmv", "MYR", 1, "L1", "2026-12-22"))

    def test_hai_dong_cung_khoa_khong_cong_doi(self):
        self.them("S1", "2026-12-01", gmv=100)
        self.them("S1", "2026-12-01", gmv=120)
        self.assertEqual(self.gmv(T12), ("ngay", 120))

    # ---- tổng tháng nạp giữa tháng, sau đó có số của các ngày sau (QĐ938)
    def tong_giua_thang(self, *khoang, tong=900, nap="2026-12-10", **k):
        """Tổng tháng 12 nạp ngày 10, mỗi ngày trong các khoảng 100 → (nguồn, GMV, số ngày cộng thêm, số ngày có số)."""
        D = nguonso.Dong
        dong = [D("S1", None, T12, "gmv", "MYR", tong, "T", nap)] + [D("S1", n, T12, "gmv", k.get("tien", "MYR"), 100, "N", "2026-12-20") for a, b in khoang for n in ngay(f"2026-12-{a:02d}", f"2026-12-{b:02d}")]
        x = nguonso.chon(T12, dong, self.HOM_NAY)["S1", "ban"]
        return x["nguon"], x["so"].get(M), len(x["them"]), x["co"]

    def test_cong_them_ngay_sau_ngay_nhan(self):
        for khoang, can in ((((11, 15),), ("tong", 1400, 5, 14)), (((3, 5), (11, 15)), ("tong", 1400, 5, 14)), (((10, 15),), ("tong", 1400, 5, 14)),
                            (((11, 20),), ("tong", 1900, 10, 19)), (((1, 9), (11, 15)), ("ngay", 1400, 0, 14)), ((), ("tong", 900, 0, 9))):
            with self.subTest(khoang):
                self.assertEqual(self.tong_giua_thang(*khoang), can)

    def test_cac_ngay_lon_hon_ca_tong_cong_them(self):
        self.assertEqual(self.tong_giua_thang((2, 9), (11, 15), tong=700)[:3], ("ngay", 1300, 0))
        self.assertEqual(self.tong_giua_thang((2, 9), (11, 15), tong=801)[:3], ("tong", 1301, 5))

    def test_cong_them_khac_loai_tien_thi_giu_rieng(self):
        D = nguonso.Dong
        dong = [D("S1", None, T12, "gmv", "MYR", 900, "T", "2026-12-10"), *(D("S1", n, T12, "gmv", "VND", 5000, "N", None) for n in ngay("2026-12-08", "2026-12-12"))]
        x = nguonso.chon(T12, dong, self.HOM_NAY)["S1", "ban"]
        self.assertEqual((x["nguon"], x["so"]), ("tong", {M: 900, ("gmv", "VND"): 10000}))

    def test_cong_them_o_tuan_va_quang_cao(self):
        D, W51 = nguonso.Dong, "2026-W51"
        dong = [D("S1", None, W51, "qc_gmvmax", "MYR", 300, "T", "2026-12-16"), *(D("S1", n, T12, "qc_gmvmax", "MYR", 50, "N", None) for n in ngay("2026-12-15", "2026-12-18"))]
        x = nguonso.chon(W51, dong, self.HOM_NAY)["S1", "qc"]
        self.assertEqual((x["nguon"], x["so"], list(x["them"])), ("tong", {("qc_gmvmax", "MYR"): 400}, ["2026-12-17", "2026-12-18"]))

    def test_moi_chi_so_theo_ngay_nhan_cua_no(self):
        """Tổng GMV nhận ngày 10, tổng số đơn nhận ngày 18 đã gồm các ngày 11–15: không cộng số đơn lần nữa (QĐ35)."""
        D = nguonso.Dong
        tong = [D("S1", None, T12, "gmv", "MYR", 90000, "T", "2026-12-10"), D("S1", None, T12, "so_don", None, 14000, "D", "2026-12-18")]
        ngay_ = [D("S1", n, T12, f, t, v, "N", "2026-12-20") for n in ngay("2026-12-11", "2026-12-15") for f, t, v in (("gmv", "MYR", 10000), ("so_don", None, 1000))]
        x = nguonso.chon(T12, tong + ngay_, self.HOM_NAY)["S1", "ban"]
        self.assertEqual((x["nguon"], x["so"], len(x["them"])), ("tong", {M: 140000, ("so_don", None): 14000}, 5))

    def test_chi_so_khong_co_dong_tong_thi_chua_co_so(self):
        """Tổng chỉ có GMV: số đơn của vài ngày không đứng cạnh GMV cả tháng; hủy, hoàn thì vẫn cộng vì màn đã báo thiếu."""
        D = nguonso.Dong
        tong = [D("S1", None, T12, "gmv", "MYR", 90000, "T", "2026-12-10")]
        ngay_ = [D("S1", n, T12, f, t, v, "N", "2026-12-20") for n in ngay("2026-12-11", "2026-12-15") for f, t, v in
                 (("gmv", "MYR", 10000), ("so_don", None, 1000), ("so_koc", None, 200), ("giatri_huy", "MYR", 300), ("don_hoan", None, 100))]
        x = nguonso.chon(T12, tong + ngay_, self.HOM_NAY)["S1", "ban"]
        self.assertEqual(x["so"], {M: 140000, ("giatri_huy", "MYR"): 1500, ("don_hoan", None): 500})

    def test_quang_cao_nhieu_dong_tong_khac_ngay_nhan(self):
        """Loại quảng cáo có dòng tổng thì theo ngày nhận dòng đó; loại chưa có thì theo ngày nhận muộn nhất: chi phí không bị sót."""
        D = nguonso.Dong
        tong = [D("S1", None, T12, "qc_gmvmax", "MYR", 1000, "T", "2026-12-10"), D("S1", None, T12, "qc_cads", "MYR", 700, "K", "2026-12-14")]
        ngay_ = [D("S1", n, T12, f, "MYR", 10, "N", None) for n in ngay("2026-12-09", "2026-12-16") for f in ("qc_gmvmax", "qc_cads")]
        x = nguonso.chon(T12, tong + ngay_, self.HOM_NAY)["S1", "qc"]
        self.assertEqual(x["so"], {("qc_gmvmax", "MYR"): 1060, ("qc_cads", "MYR"): 720})

    def test_tong_chi_co_mot_loai_quang_cao(self):
        """Tổng tháng chỉ ghi GMV Max, C Ads có theo ngày: lấy đủ cả 02, không để ngày của C Ads thay cho tổng của GMV Max."""
        D = nguonso.Dong
        cads = [D("S1", n, T12, "qc_cads", "MYR", 5, "N", "2026-12-20") for n in ngay("2026-12-01", "2026-12-15")]
        for nhan, hom_nay in (("2026-12-10", self.HOM_NAY), ("2027-01-03", "2027-01-05"), (None, self.HOM_NAY)):
            for thieu in (0, 4):
                with self.subTest(nhan=nhan, thieu=thieu):        # nhận giữa tháng, khi đã hết tháng, không rõ ngày nhận
                    x = nguonso.chon(T12, [D("S1", None, T12, "qc_gmvmax", "MYR", 90, "T", nhan), *cads[thieu:]], hom_nay)["S1", "qc"]
                    self.assertEqual((x["nguon"], x["so"]), ("tong", {("qc_gmvmax", "MYR"): 90, ("qc_cads", "MYR"): 75 - 5 * thieu}))
        gmax = [D("S1", n, T12, "qc_gmvmax", "MYR", 11, "N", "2026-12-20") for n in ngay("2026-12-01", "2026-12-09")]
        x = nguonso.chon(T12, [D("S1", None, T12, "qc_gmvmax", "MYR", 90, "T", "2026-12-10"), *cads, *gmax], self.HOM_NAY)["S1", "qc"]
        self.assertEqual((x["nguon"], x["so"]), ("ngay", {("qc_gmvmax", "MYR"): 99, ("qc_cads", "MYR"): 75}), "đủ ngày của chính loại đó thì lấy các ngày")
        x = nguonso.chon(T12, [D("S1", None, T12, "qc_chung", "MYR", 90, "T", "2026-12-10"), *cads], self.HOM_NAY)["S1", "qc"]
        self.assertEqual((x["nguon"], x["so"]), ("ngay", {("qc_cads", "MYR"): 75}), "tổng chưa rõ loại: có thể đã gồm C Ads, không cộng đôi")

    def test_them_ngay_khong_bao_gio_lam_so_giam(self):
        r = random.Random(938)
        D = nguonso.Dong
        for _ in range(1500):
            that = {n: r.randint(1, 1000) for n in ngay("2026-12-01", "2026-12-21")}
            nap = r.choice(ngay("2026-12-01", "2026-12-22"))
            tong = sum(v for n, v in that.items() if n < nap) + r.choice((0, that.get(nap, 0)))
            dong, truoc = [D("S1", None, T12, "gmv", "MYR", tong, "T", nap)], tong
            for n in r.sample(sorted(that), r.randint(1, 21)):
                dong.append(D("S1", n, T12, "gmv", "MYR", that[n], "N", None))
                x = nguonso.chon(T12, dong, self.HOM_NAY)["S1", "ban"]
                self.assertLessEqual(x["so"][M], sum(that.values()))
                if not x["du"]:
                    self.assertGreaterEqual(x["so"][M], truoc)
                truoc = x["so"][M]

    def test_ngau_nhien(self):
        """Số chọn được luôn bằng đúng các ngày cộng lại, hoặc tổng cộng các ngày sau ngày nhận tệp; không cần kết nối dữ liệu."""
        r = random.Random(129)
        for _ in range(1500):
            ky = r.choice((T11, T12, W49))
            tu, den = nguonso.khoang(ky)
            co = [n for n in ngay(tu, den) if r.random() < r.choice((0, .5, 1))]
            hn = r.choice(ngay("2026-11-02", "2027-01-10"))
            theo = {n: r.randint(1, 3000) for n in co}
            tong = r.choice((None, r.randint(1, 90000)))
            dong = [nguonso.Dong("S1", n, n[:7], "gmv", "MYR", v, "L", hn) for n, v in theo.items()]
            if tong:
                dong.append(nguonso.Dong("S1", None, ky, "gmv", "MYR", tong, "T", r.choice([n for n in ngay("2026-11-01", hn)])))
            r.shuffle(dong)
            x = nguonso.chon(ky, dong, hn).get(("S1", "ban"))
            cong = sum(v for n, v in theo.items() if n < hn)
            if x is None:
                self.assertFalse(dong)
            elif x["nguon"] == "tong":
                sau = sum(v for n, v in theo.items() if tu <= x["nap"] < n < hn)
                self.assertEqual(x["so"], {M: tong + sau})
                self.assertGreaterEqual(tong + sau, cong)
            else:
                self.assertEqual(x["so"].get(M, 0), cong)
            if x:
                self.assertLessEqual(x["co"], x["phaico"])


if __name__ == "__main__":
    unittest.main()
