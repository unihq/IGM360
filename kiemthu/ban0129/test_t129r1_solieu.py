"""T129-R1: số liệu màn Báo cáo điều hành, `GET /api/dieuhanh/solieu` (QĐ35, QĐ50, QĐ137, QĐ922, QĐ926, QĐ927, QĐ929). Tên giả, số giả, 0 mạng."""
import random
import time
import unittest

from kiemthu.ban0129.khung_t129r import NenBaoCao, ngay
from maychu.dulieu import phienban
from maychu.hethong import baocao

T10, T11, T12, W49 = "2026-10", "2026-11", "2026-12", "2026-W49"


def m(so, tien="MYR"):
    return [{"tien": tien, "so": so}]


class NenSoLieu(NenBaoCao):
    def setUp(self):
        super().setUp()
        self.c = self.khach("chu")

    def tra(self, ma=200, **q):
        r = self.c.get("/api/dieuhanh/solieu", params=q)
        self.assertEqual(r.status_code, ma, r.text)
        return r.json()

    def ck(self, **q):
        x = self.tra(**q)["the"]["doanhthu"]["cungky"]
        return x and {"ngay_thieu": x["ngay_thieu"], **{c: (x[c]["tyle"], *(x[c][k] and x[c][k]["so"] for k in ("nay", "truoc"))) for c in ("bo", "giu")}}


class KiemKhuon(NenSoLieu):
    def test_chua_co_du_lieu(self):
        x = self.tra()
        self.assertEqual((x["co_dulieu"], x["capnhat_luc"], x["ky"], x["tygia"], x["tien_le"]),
                         (False, None, {"ma": T12, "tu": "2026-12-01", "den": "2026-12-31", "den_tinh": "2026-12-21"}, {"trangthai": "du", "thang": []}, {"VND": 0}))
        self.assertEqual(x["loc"], {"san": [{"san": "tiktokshop", "ten": "TikTok Shop"}], "shop": [{"shop": "S1", "ten": "Shop A", "san": "tiktokshop"}], "ky": {"thang": [], "tuan": []}})
        self.assertEqual(x["dophu"], {"co": 0, "phaico": 21, "tyle": 0, "thieu": [{"shop": "S1", "ten": "Shop A", "ngay": ngay("2026-12-01", "2026-12-21")}], "khong_so": [{"shop": "S1", "ten": "Shop A"}]})
        t = x["the"]
        self.assertEqual((t["doanhthu"]["goc"], t["doanhthu"]["vnd"], t["doanhthu"]["gmv"], t["doanhthu"]["so_don"], t["doanhthu"]["cungky"], t["doanhthu"]["tamtinh"], t["doanhthu"]["tong"]), ([], None, [], None, None, [], []))
        self.assertEqual((t["quangcao"]["ads"], t["quangcao"]["ads_gomthue"], t["quangcao"]["thieu"], t["huyhoan"]["thieu"]), (None, False, ["quangcao"], ["huyhoan"]))
        self.assertEqual(t["loinhuan"], {"goc": None, "vnd": None, "thieu": ["giavon", "phisan"]})
        self.assertEqual((x["bieudo"]["homqua"], x["bieudo"]["caonhat"], x["bieudo"]["binhquan"], len(x["bieudo"]["ngay"]), x["bieudo"]["ngay"][0]), (None, None, None, 21, {"ngay": "2026-12-01", "so": None, "co": 0, "phaico": 1}))
        self.assertEqual([(o["ma"], o["so"], o["thieu"]) for o in x["cau10"]], [
            ("01", None, ["don_sku", "giavon"]), ("02", None, ["don_khuvuc"]), ("03", None, []), ("04", None, ["quangcao"]), ("05", None, ["tonkho", "vanchuyen"]),
            ("06", None, ["quyettoan"]), ("07", None, ["giavon", "phisan"]), ("08", None, ["nhiemvu"]), ("09", None, ["tinhtrang_shop"]), ("10", None, ["kehoach"])])
        self.assertEqual((x["cau10"][9]["tiendo"], x["xephang"]), ({"qua": 21, "tong": 31}, [{"shop": "S1", "ten": "Shop A", "san": "tiktokshop", "goc": [], "vnd": None, "so_don": None, "ads": None, "thanh": 0, "tamtinh": [], "tong": []}]))

    def test_tham_so_va_quyen(self):
        for ky in ("2026", "2026-13", "2026-W60", "abc", "2026-12-32"):
            self.assertEqual(self.tra(422, ky=ky)["detail"], {"loi": "sai_truong", "truong": "ky"})
        for q in ({"san": "lazada"}, {"shop": "S9"}, {"shop": "s1"}):
            self.assertEqual(self.tra(404, **q)["detail"]["loi"], "khong_co")
        self.assertEqual(self.tra(ky="", san="", shop="")["ky"]["ma"], T12)
        for ky in ("2000-01", "2000-W01", "2099-12"):
            self.assertIsNone(self.tra(ky=ky)["the"]["doanhthu"]["cungky"])
        r = self.khach("nhanvien").get("/api/dieuhanh/solieu")
        self.assertEqual((r.status_code, r.json()), (403, {"detail": {"loi": "khong_quyen"}}))

    def test_mot_ngay_mot_shop_du_cot(self):
        self.tygia(T12, 5850)
        self.them("S1", "2026-12-05", gmv=100000, so_don=20, giatri_huy=3000, don_huy=2, giatri_hoan=1000, don_hoan=1, qc_gmvmax=10000, qc_cads=5000)
        x = self.tra()
        t = x["the"]
        self.assertEqual((t["doanhthu"]["goc"], t["doanhthu"]["vnd"], t["doanhthu"]["gmv"], t["doanhthu"]["so_don"], t["doanhthu"]["san"], t["doanhthu"]["tamtinh"], t["doanhthu"]["thieu"]),
                         (m(96000), 5616000, m(100000), 20, [{"san": "tiktokshop", "tyle": 10000}], [], []))
        self.assertEqual((t["quangcao"]["goc"], t["quangcao"]["vnd"], t["quangcao"]["ads"], t["quangcao"]["tamtinh"], t["quangcao"]["thieu"]), (m(15000), 877500, 1563, [], []))
        self.assertEqual({k: t["huyhoan"][k] for k in ("goc", "vnd", "phan_huy", "tyle_huy", "tyle_hoan", "so_huy", "so_hoan", "tamtinh", "thieu")},
                         {"goc": m(4000), "vnd": 234000, "phan_huy": 7500, "tyle_huy": 1000, "tyle_hoan": 500, "so_huy": 2, "so_hoan": 1, "tamtinh": [], "thieu": []})
        self.assertEqual(x["tygia"], {"trangthai": "du", "thang": [{"thang": T12, "cap": "MYR/VND", "gia": "5850", "tu_thang": T12}]})
        self.assertEqual((x["tien_le"], x["bieudo"]["tien"], x["bieudo"]["caonhat"], x["bieudo"]["binhquan"], x["bieudo"]["homqua"]), ({"MYR": 2, "VND": 0}, "MYR", {"ngay": "2026-12-05", "so": 96000}, 96000, None))
        self.assertEqual((x["cau10"][2]["so"], x["cau10"][3]["so"]), ({"shop": 1, "san": [{"san": "tiktokshop", "tyle": 10000}]}, {"goc": m(750), "vnd": 43875, "ads": 1563, "tamtinh": []}))
        self.assertEqual({k: x["xephang"][0][k] for k in ("goc", "vnd", "so_don", "ads", "thanh")}, {"goc": m(96000), "vnd": 5616000, "so_don": 20, "ads": 1563, "thanh": 10000})
        self.assertEqual((x["co_dulieu"], x["capnhat_luc"]), (True, "2026-12-22T09:05:00+07:00"))

    def test_lo_loai_bo_khong_tinh_gio_cap_nhat(self):
        self.lo("L2", "2026-12-22", "2026-12-30")
        self.them("S1", "2026-12-01", gmv=5)
        self.them("S1", "2026-12-02", "L2", gmv=7)
        self.assertEqual((self.tra()["the"]["doanhthu"]["goc"], self.tra()["capnhat_luc"]), (m(12), "2026-12-30T09:05:00+07:00"))
        self.chay(lambda c: c.execute("UPDATE lonap SET trangthai = 'loaibo' WHERE id = 'L2'"))
        self.assertEqual((self.tra()["the"]["doanhthu"]["goc"], self.tra()["capnhat_luc"]), (m(5), "2026-12-22T09:05:00+07:00"))
        self.xoa("ngay = '2026-12-01'")
        self.assertEqual((self.tra()["the"]["doanhthu"]["goc"], self.tra()["co_dulieu"]), ([], False))

    def test_so_sua_tay_va_doi_phien_ban_shop(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-02", gmv=100, so_don=1)
        self.chay(lambda c: phienban.phienban_moi(c, "shop", "S1", "2026-12-03", {"ten": "Shop A mới"}, "x"))
        moi = self.cn().execute("SELECT id FROM shop WHERE hieuluc_den IS NULL").fetchone()[0]
        self.assertNotEqual(moi, "s1")
        self.moi_ngay("S1", "2026-12-03", "2026-12-04", gmv=100, so_don=1, shop_id=moi)
        self.chay(lambda c: (c.execute("UPDATE chiso_shop SET sotien_nguyente = 150 WHERE ma_chiso = 'gmv' AND ngay = '2026-12-01'"),
                             phienban.ghi_c20(c, "chiso_shop", c.execute("SELECT id FROM chiso_shop WHERE ma_chiso = 'gmv' AND ngay = '2026-12-01'").fetchone()[0], "sotien_nguyente", {"nguon": "100", "truoc": 100}, 150)))
        x = self.tra()
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["so_don"], x["dophu"]["co"], x["dophu"]["phaico"]), (m(450), 4, 4, 21))
        self.assertEqual([(s["shop"], s["ten"]) for s in x["xephang"]], [("S1", "Shop A mới")])


class KiemChiSo(NenSoLieu):
    def test_hai_loai_quang_cao_mot_ngay_khong_nhan_gmv(self):
        self.them("S1", "2026-12-05", gmv=150, qc_gmvmax=10, qc_cads=20)
        x = self.tra()["the"]
        self.assertEqual((x["doanhthu"]["goc"], x["quangcao"]["goc"], x["quangcao"]["ads"]), (m(150), m(30), 2000))

    def test_ty_le_la_tong_chia_tong(self):
        self.them("S1", "2026-12-05", gmv=1000, so_don=100, don_huy=1, don_hoan=0, giatri_huy=0, qc_chung=10)
        self.them("S1", "2026-12-06", gmv=10, so_don=2, don_huy=1, don_hoan=0, giatri_huy=0, qc_chung=10)
        x = self.tra()["the"]
        self.assertEqual((x["quangcao"]["ads"], x["huyhoan"]["tyle_huy"], x["huyhoan"]["phan_huy"], x["huyhoan"]["goc"]), (198, 196, None, m(0)))

    def test_khong_chia_cho_khong(self):
        self.them("S1", "2026-12-05", gmv=100, giatri_huy=100, giatri_hoan=20, so_don=0, don_huy=0, qc_chung=10)
        x = self.tra()
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["quangcao"]["ads"], x["the"]["huyhoan"]["tyle_huy"], x["cau10"][3]["so"], x["xephang"][0]["thanh"], x["xephang"][0]["goc"]), (m(-20), None, None, None, 0, m(-20)))

    def test_thieu_huy_hoan(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-03", gmv=100)
        x = self.tra()["the"]
        self.assertEqual((x["doanhthu"]["tamtinh"], x["huyhoan"]["tamtinh"], x["huyhoan"]["goc"], x["huyhoan"]["thieu"], x["huyhoan"]["so_huy"]), (*[[{"ma": "khong_cot_huyhoan", "ngay": 3}]] * 2, [], ["huyhoan"], None))
        self.shop("S2", "Shop B")
        self.them("S2", "2026-12-02", gmv=100, giatri_huy=5, don_hoan=0, so_don=9)     # đủ: số đơn hoàn ghi rõ 0
        self.them("S2", "2026-12-04", gmv=100, don_huy=2, giatri_hoan=0, so_don=9)     # 02 đơn hủy, chưa có giá trị
        x = self.tra()
        self.assertEqual((x["the"]["doanhthu"]["tamtinh"], x["the"]["huyhoan"]["goc"]), ([{"ma": "thieu_huyhoan", "ngay": 4}], m(5)))
        self.assertEqual({s["shop"]: s["tamtinh"] for s in x["xephang"]}, {"S1": [{"ma": "khong_cot_huyhoan", "ngay": 3}], "S2": [{"ma": "thieu_huyhoan", "ngay": 1}]})
        self.assertEqual((x["the"]["huyhoan"]["so_huy"], x["the"]["huyhoan"]["tyle_huy"]), (2, 2222), "chỉ chia cho số đơn của ngày có số đơn hủy")

    def test_ty_le_huy_hoan_tu_va_mau_cung_ngay(self):
        """Ngày chỉ có số đơn hủy (hoàn), không có số đơn: vẫn đếm vào số đơn hủy, không vào tỷ lệ (QĐ35)."""
        self.shop("S2", "Shop B")
        self.them("S1", "2026-12-01", so_don=100, don_huy=5, don_hoan=2)
        self.them("S1", "2026-12-02", don_huy=5, don_hoan=4)
        self.them("S1", "2026-12-03", so_don=900)
        self.them("S2", "2026-12-01", don_huy=7, don_hoan=1)
        xem = lambda **q: tuple(self.tra(**q)["the"]["huyhoan"][k] for k in ("tyle_huy", "so_huy", "tyle_hoan", "so_hoan"))
        self.assertEqual(xem(shop="S1"), (500, 10, 200, 6))
        self.assertEqual(xem(shop="S2"), (None, 7, None, 1), "không ngày nào có cả 02 số")
        self.assertEqual(xem(), (500, 17, 200, 7))
        self.them("S2", "2026-12-02", so_don=100, don_huy=25)
        self.assertEqual(xem(), (1500, 42, 200, 7), "hủy và hoàn có mẫu riêng")

    def test_ty_le_huy_hoan_dong_tong(self):
        self.shop("S2", "Shop B")
        self.lo("T", "2026-12-08")
        for ky in (T11, W49):
            self.them("S1", ky, "T", gmv=1000, so_don=100, don_huy=5, don_hoan=2)
            self.them("S2", ky, "T", gmv=1000, don_huy=50, don_hoan=40)
            x = self.tra(ky=ky)["the"]["huyhoan"]
            self.assertEqual((x["tyle_huy"], x["so_huy"], x["tyle_hoan"], x["so_hoan"]), (500, 55, 200, 42), ky)

    def test_so_don_huy_hoan_bang_khong_la_khong_thieu(self):
        self.them("S1", "2026-12-01", gmv=100, so_don=5, don_huy=0, don_hoan=0)
        x = self.tra()["the"]
        self.assertEqual((x["doanhthu"]["tamtinh"], x["huyhoan"]["goc"], x["huyhoan"]["phan_huy"], x["huyhoan"]["tyle_huy"], x["huyhoan"]["thieu"]), ([], m(0), None, 0, ["tygia"]))

    def test_the_huy_hoan_chi_co_mot_phan(self):
        """Tệp không có giá trị hoàn: không chia thanh, nói rõ phần chưa có số; ghi 0 là có số."""
        ca = (("2026-08", {"giatri_huy": 25}, None, ["hoan"]), ("2026-09", {"giatri_huy": 25, "giatri_hoan": 0}, 10000, []), ("2026-10", {"giatri_huy": 0, "giatri_hoan": 0}, None, []),
              ("2026-11", {"giatri_huy": 25, "don_hoan": 10}, None, ["hoan"]), ("2026-12", {}, None, ["huy", "hoan"]))
        for thang, so, phan, thieu in ca:
            self.them("S1", f"{thang}-01", gmv=1000, so_don=100, **so)
            x = self.tra(ky=thang)["the"]["huyhoan"]
            self.assertEqual((x["phan_huy"], x["thieu_phan"], x["so_hoan"]), (phan, thieu, so.get("don_hoan")), thang)

    def test_thieu_quang_cao(self):
        du = {"gmv": 1000, "giatri_huy": 0, "giatri_hoan": 0}
        self.moi_ngay("S1", "2026-12-01", "2026-12-05", so_don=2, qc_chung=100, **du)
        self.moi_ngay("S1", "2026-12-06", "2026-12-08", so_don=2, **du)
        self.them("S1", "2026-12-09", so_don=2, qc_chung=0, **du)            # ghi rõ 0: không thiếu
        self.them("S1", "2026-12-10", so_don=0, **du)                         # không có đơn: không thiếu
        self.them("S1", "2026-12-11", qc_chung=100)                            # có quảng cáo, chưa có bán hàng
        x = self.tra()
        can = [{"ma": "thieu_quangcao", "ngay": 3}, {"ma": "thieu_banhang", "ngay": 1}]
        self.assertEqual((x["the"]["quangcao"]["tamtinh"], x["cau10"][3]["so"]["tamtinh"], x["the"]["doanhthu"]["tamtinh"], x["xephang"][0]["tamtinh"]), (can, can, [], can))
        self.assertEqual((x["the"]["quangcao"]["ads"], x["cau10"][3]["so"]["goc"]), (600, m(33)))

    def test_huy_cua_ngay_chua_co_gmv(self):
        """Ngày chưa có GMV là ngày thiếu số: chưa trừ hủy của ngày đó, thẻ vẫn bằng tổng các cột biểu đồ."""
        self.them("S1", "2026-12-01", gmv=100, giatri_huy=0, giatri_hoan=0)
        self.them("S1", "2026-12-02", giatri_huy=30)
        x = self.tra()
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["huyhoan"]["goc"], [o["so"] for o in x["bieudo"]["ngay"][:2]], x["dophu"]["co"]), (m(100), m(30), [100, None], 1))

    def test_bieu_do(self):
        self.shop("S2", "Shop B")
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", bo=("2026-12-04",), gmv=100)
        self.moi_ngay("S2", "2026-12-01", "2026-12-03", gmv=0)
        self.them("S2", "2026-12-10", gmv=500)
        b = self.tra()["bieudo"]
        self.assertEqual(([b["ngay"][i] for i in (0, 3, 9)], b["homqua"], b["caonhat"], b["binhquan"]),
                         ([{"ngay": "2026-12-01", "so": 100, "co": 2, "phaico": 2}, {"ngay": "2026-12-04", "so": None, "co": 0, "phaico": 2}, {"ngay": "2026-12-10", "so": 600, "co": 2, "phaico": 2}], 100, {"ngay": "2026-12-10", "so": 600}, 125))
        self.dat_ngay("2027-01-01")
        self.assertIsNone(self.tra(ky=T12)["bieudo"]["homqua"], "kỳ đã qua thì không có hôm qua")

    def test_ngay_mung_mot(self):
        self.dat_ngay("2026-12-01")
        self.moi_ngay("S1", "2026-11-01", "2026-12-01", gmv=100)
        x = self.tra()
        self.assertEqual((x["ky"]["den_tinh"], x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["cungky"], x["bieudo"]["ngay"], x["cau10"][9]["tiendo"]), (None, [], None, [], {"qua": 0, "tong": 31}))
        self.assertEqual(x["dophu"], {"co": 0, "phaico": 0, "tyle": None, "thieu": [], "khong_so": []})
        self.assertEqual(self.tra(ky=T11)["the"]["doanhthu"]["goc"], m(3000))

    def test_tien_do_thoi_gian(self):
        for hn, ky, ra in (("2026-12-22", T12, (21, 31)), ("2027-01-05", T12, (31, 31)), ("2026-12-30", "2026-W53", (29, 31)), ("2027-01-10", "2026-W53", (3, 31)), ("2026-12-28", "2026-W53", (27, 31)),
                           ("2026-12-22", "2026-12-21", (21, 31)), ("2026-12-01", "2026-12-01", (0, 31)), ("2026-12-22", "2027-01", (0, 31))):
            self.dat_ngay(hn)
            self.assertEqual(tuple(self.tra(ky=ky)["cau10"][9]["tiendo"].values()), ra, (hn, ky))

    def test_aov_roi_co_ham_khong_gui(self):
        self.assertEqual((baocao.aov(100000, 3), baocao.aov(5, 0), baocao.aov(5, None), baocao.roi(500, 200), baocao.roi(500, 0)), (33333, None, None, 25000, None))
        self.them("S1", "2026-12-01", gmv=5, so_don=1)
        self.assertNotRegex(self.c.get("/api/dieuhanh/solieu").text, "aov|roi")


class KiemDoPhu(NenSoLieu):
    def test_do_phu(self):
        self.shop("S2", "Shop B", tu="2026-12-11")
        self.shop("S3", "Shop C")
        self.moi_ngay("S1", "2026-12-01", "2026-12-20", gmv=0)
        self.them("S1", "2026-12-21", so_don=5)              # có số đơn, chưa có GMV
        self.moi_ngay("S2", "2026-12-10", "2026-12-21", gmv=1)    # có số trước ngày khai: tính từ ngày có số
        x = self.tra()["dophu"]
        self.assertEqual((x["co"], x["phaico"], x["tyle"], x["khong_so"]), (32, 54, 59, [{"shop": "S3", "ten": "Shop C"}]))
        self.assertEqual([(s["shop"], len(s["ngay"])) for s in x["thieu"]], [("S1", 1), ("S3", 21)])

    def test_lam_tron_xuong(self):
        self.moi_ngay("S1", "2026-10-01", "2026-10-31", gmv=1)
        self.moi_ngay("S1", "2026-11-01", "2026-11-29", gmv=1)
        self.assertEqual(self.tra(ky=T11)["dophu"]["tyle"], 96)
        self.assertEqual(self.tra(ky=T10)["dophu"]["tyle"], 100)

    def test_shop_ngung(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-08", gmv=1)
        self.chay(lambda c: (c.execute("UPDATE shop SET trangthai = 'ngung'"),
                             c.execute("INSERT INTO dieuchinh (id, bang, dong_id, truong, sua_luc, con_hieuluc) VALUES ('n', 'shop', 's1', 'ngung', '2026-12-10T08:00:00+07:00', 1)")))
        x = self.tra()
        self.assertEqual((x["dophu"]["co"], x["dophu"]["phaico"], x["the"]["doanhthu"]["goc"]), (8, 10, m(8)))
        self.them("S1", "2026-12-15", gmv=5)     # số sau ngày ngừng vẫn vào báo cáo, không vào độ phủ
        x = self.tra()
        self.assertEqual((x["dophu"]["co"], x["dophu"]["phaico"], x["the"]["doanhthu"]["goc"], x["bieudo"]["ngay"][14]), (8, 10, m(13), {"ngay": "2026-12-15", "so": 5, "co": 0, "phaico": 0}))
        self.dat_ngay("2027-01-20")
        self.assertEqual((self.tra(ky="2027-01")["dophu"]["phaico"], self.tra(ky="2027-01")["xephang"]), (0, []))


class KiemTien(NenSoLieu):
    def setUp(self):
        super().setUp()
        self.shop("S2", "Shop B", tien="VND", kenh="k2")

    def test_hai_loai_tien_du_ty_gia(self):
        self.tygia(T12, 5480.25)
        self.them("S1", "2026-12-01", gmv=1250, so_don=1, qc_chung=125)
        self.them("S2", "2026-12-01", tien="VND", gmv=31497, so_don=3, qc_chung=3150)
        x = self.tra()
        t = x["the"]
        self.assertEqual((t["doanhthu"]["goc"], t["doanhthu"]["vnd"], t["doanhthu"]["san"]), ([*m(1250), *m(31497, "VND")], 100000, [{"san": "tiktokshop", "tyle": 6850}, {"san": "shopee", "tyle": 3150}]))
        self.assertEqual((t["quangcao"]["vnd"], t["quangcao"]["ads"], x["bieudo"]["tien"], x["bieudo"]["ngay"][0]["so"]), (10000, 1000, "VND", 100000))
        self.assertEqual([(s["shop"], s["vnd"], s["thanh"]) for s in x["xephang"]], [("S1", 68503, 10000), ("S2", 31497, 4598)])
        self.assertEqual(x["cau10"][3]["so"], {"goc": [*m(125), *m(1050, "VND")], "vnd": 2500, "ads": 1000, "tamtinh": []})

    def test_hai_loai_tien_thieu_ty_gia_khong_cong_lan(self):
        self.tygia("2027-01", 5000)      # chỉ khai tháng sau: không lấy lùi
        self.moi_ngay("S1", "2026-11-01", "2026-12-03", gmv=1250, so_don=1, qc_chung=125)
        self.moi_ngay("S2", "2026-11-01", "2026-12-03", tien="VND", gmv=90000, so_don=3, qc_chung=300)
        x = self.tra()
        t = x["the"]
        self.assertEqual((t["doanhthu"]["goc"], t["doanhthu"]["vnd"], t["doanhthu"]["thieu"], t["doanhthu"]["cungky"]), ([*m(3750), *m(270000, "VND")], None, ["tygia"], None))
        self.assertEqual((t["quangcao"]["ads"], t["quangcao"]["vnd"], x["bieudo"]["tien"], {o["so"] for o in x["bieudo"]["ngay"]}, x["bieudo"]["binhquan"]), (None, None, None, {None}, None))
        self.assertEqual(x["tygia"], {"trangthai": "thieu", "thang": [{"thang": T12, "cap": "MYR/VND", "gia": None, "tu_thang": None}]})
        self.assertEqual([(s["shop"], s["goc"], s["ads"], s["thanh"]) for s in x["xephang"]], [("S1", m(3750), 1000, None), ("S2", m(270000, "VND"), 33, None)])
        self.assertEqual(x["cau10"][3], {"ma": "04", "so": {"goc": [*m(125), *m(100, "VND")], "vnd": None, "ads": None, "tamtinh": []}, "thieu": ["tygia"]})
        self.assertEqual(self.tra(shop="S2")["the"]["doanhthu"]["vnd"], 270000, "lọc còn VND thì không cần tỷ giá")
        self.assertEqual(self.tra(shop="S1")["the"]["doanhthu"]["cungky"]["bo"]["tyle"], 0, "cùng 01 loại tiền thì so trên tiền gốc")

    def test_ty_gia_thang_truoc(self):
        self.tygia(T10, 5000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-02", gmv=100)
        x = self.tra(ky=T11)
        self.assertEqual((x["the"]["doanhthu"]["vnd"], x["tygia"]), (10000, {"trangthai": "thang_truoc", "thang": [{"thang": T11, "cap": "MYR/VND", "gia": "5000", "tu_thang": T10}]}))

    def test_tuan_vat_hai_thang(self):
        self.tygia(T12, 6000)
        self.them("S1", "2026-11-30", gmv=100)
        self.them("S1", "2026-12-01", gmv=100)
        x = self.tra(ky=W49)
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["vnd"], x["tygia"]["trangthai"], [o["tu_thang"] for o in x["tygia"]["thang"]]), (m(200), None, "thieu", [None, T12]))
        self.assertEqual(x["the"]["doanhthu"]["thieu"], ["tygia"])
        self.tygia(T11, 5000)
        x = self.tra(ky=W49)
        self.assertEqual((x["the"]["doanhthu"]["vnd"], [o["thang"] for o in x["tygia"]["thang"]]), (11000, [T11, T12]))
        self.assertEqual((x["ky"], len(x["bieudo"]["ngay"])), ({"ma": W49, "tu": "2026-11-30", "den": "2026-12-06", "den_tinh": "2026-12-06"}, 7))

    def test_vnd_lam_tron_mot_lan(self):
        self.tygia(T12, 5480.25)
        self.moi_ngay("S1", "2026-12-01", "2026-12-03", gmv=1)      # 54,8025 × 3 = 164,4 → 164, không phải 55 × 3
        self.assertEqual(self.tra()["the"]["doanhthu"]["vnd"], 164)

    def test_loc(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-02", gmv=100)
        self.moi_ngay("S2", "2026-12-01", "2026-12-02", tien="VND", gmv=70000)
        x = self.tra(san="shopee")
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["san"], x["dophu"]["phaico"], [s["shop"] for s in x["xephang"]], len(x["loc"]["shop"]), len(x["loc"]["san"])), (m(140000, "VND"), [{"san": "shopee", "tyle": 10000}], 21, ["S2"], 2, 2))
        x = self.tra(shop="S1")
        self.assertEqual((x["the"]["doanhthu"]["goc"], [s["shop"] for s in x["xephang"]]), (m(200), ["S1"]))
        x = self.tra(san="shopee", shop="S1")
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["xephang"], x["dophu"]["phaico"], x["co_dulieu"]), ([], [], 0, True))

    def test_san_khong_co_so(self):
        self.them("S1", "2026-12-01", gmv=100)
        x = self.tra()
        self.assertEqual((x["the"]["doanhthu"]["san"], x["cau10"][2]["so"]["shop"]), ([{"san": "tiktokshop", "tyle": 10000}, {"san": "shopee", "tyle": None}], 1))


class KiemTong(NenSoLieu):
    """Tổng tháng, tổng tuần trên màn (QĐ926, QĐ927, QĐ929)."""

    def setUp(self):
        super().setUp()
        self.lo("T", "2026-12-08")

    def test_tong_thang_quang_cao_thieu_ngay(self):
        self.them("S1", T11, "T", gmv=55000, giatri_huy=0, giatri_hoan=0, so_don=100)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", qc_chung=200)
        x = self.tra(ky=T11)
        self.assertEqual((x["the"]["quangcao"]["ads"], x["the"]["quangcao"]["tamtinh"]), (727, [{"ma": "thieu_quangcao", "ngay": 10}]))
        dau = [{"shop": "S1", "ten": "Shop A", "ky": T11, "nap": "2026-12-08", "tron": True, "co": 0, "phaico": 30, "them": 0}]
        self.assertEqual((x["the"]["doanhthu"]["tong"], x["xephang"][0]["tong"]), (dau, dau))
        self.assertEqual((x["dophu"]["co"], x["dophu"]["phaico"], x["dophu"]["tyle"], x["dophu"]["thieu"]), (30, 30, 100, []))
        self.assertEqual((x["bieudo"]["binhquan"], x["bieudo"]["caonhat"], {o["so"] for o in x["bieudo"]["ngay"]}), (None, None, {None}))

    def test_tong_giua_thang_cong_cac_ngay_sau(self):   # QĐ938
        self.them("S1", T12, "T", gmv=90000, giatri_huy=1000, giatri_hoan=0, so_don=9)
        self.moi_ngay("S1", "2026-12-05", "2026-12-13", gmv=10000, giatri_huy=100, giatri_hoan=0, so_don=1)
        self.tygia(T12, 5000)
        x = self.tra(ky=T12)
        t = x["the"]["doanhthu"]
        self.assertEqual((t["gmv"], t["goc"], t["vnd"], t["so_don"], t["tamtinh"]), (m(140000), m(138500), 6925000, 14, []))
        self.assertEqual([(o["nap"], o["them"], o["co"], o["tron"]) for o in t["tong"]], [("2026-12-08", 5, 9, False)])
        self.assertEqual((x["dophu"]["co"], x["dophu"]["phaico"], x["dophu"]["thieu"][0]["ngay"][0]), (12, 21, "2026-12-08"), "có số: 01–07 của tổng và 09–13")
        self.assertEqual([o["so"] for o in x["bieudo"]["ngay"]][3:9], [None, 9900, 9900, 9900, 9900, 9900], "biểu đồ chỉ vẽ số ngày")
        self.assertEqual(self.tra(ky=T12, shop="S1")["xephang"][0]["goc"], m(138500))

    def test_so_ngay_da_co_cua_shop_dung_tong(self):   # QĐ926 điểm 3: theo lịch của kỳ, không theo ngày mở shop
        for s, ten in (("S2", "Shop B"), ("S3", "Shop C")):
            self.shop(s, ten)
        self.shop("S4", "Shop D", tu="2026-11-29")
        for s in ("S1", "S2", "S3", "S4"):
            self.them(s, T11, "T", gmv=900000)
        self.them("S1", T11, "T", qc_chung=90000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-12", gmv=100)
        self.moi_ngay("S1", "2026-11-01", "2026-11-05", qc_chung=5)
        self.moi_ngay("S3", "2026-11-11", "2026-11-14", gmv=100)
        self.moi_ngay("S4", "2026-11-29", "2026-11-30", gmv=100)
        x = self.tra(ky=T11)
        dem = lambda ds: {t["shop"]: (t["co"], t["phaico"]) for t in ds}
        self.assertEqual(dem(x["the"]["doanhthu"]["tong"]), {"S1": (12, 30), "S2": (0, 30), "S3": (4, 30), "S4": (2, 30)})
        self.assertEqual(dem(x["the"]["quangcao"]["tong"]), {"S1": (5, 30)})
        self.assertEqual(dem([t for s in x["xephang"] for t in s["tong"]]), dem(x["the"]["doanhthu"]["tong"]))

    def test_gmv_doi_ra_vnd(self):
        self.shop("S2", "Shop B")
        self.them("S1", "2026-12-01", gmv=100033)
        self.them("S2", "2026-12-01", tien="USD", gmv=7777)
        self.tygia(T12, 5850)
        x = self.tra(ky=T12)["the"]["doanhthu"]
        self.assertEqual((x["gmv_vnd"], "tygia" in x["thieu"]), (None, True))
        self.tygia(T12, 25400, "USD/VND")
        self.assertEqual(self.tra(ky=T12)["the"]["doanhthu"]["gmv_vnd"], 7827289)

    def test_danh_sach_ky_da_co_so(self):   # QĐ926 điểm 3, QĐ927
        ky = lambda **q: {k: [x["ma"] for x in v] for k, v in self.tra(**q)["loc"]["ky"].items()}
        self.them("S1", self.HOM_NAY, gmv=100)
        self.them("S1", "2027-01", "T", gmv=100)
        self.assertEqual(ky(), {"thang": [], "tuan": []}, "số của hôm nay, tổng của kỳ chưa tới: chưa tính")
        self.them("S1", T10, "T", gmv=5000)
        self.them("S1", W49, "T", gmv=900)
        self.assertEqual(ky(), {"thang": [T10], "tuan": [W49]})
        self.assertEqual(self.tra(ky=T10)["the"]["doanhthu"]["goc"], m(5000))
        self.them("S1", "2026-01-01", qc_chung=5)
        self.assertEqual(ky(shop="S1"), {"thang": [T10, "2026-01"], "tuan": [W49, "2026-W01"]})
        self.assertEqual(self.tra()["loc"]["ky"]["tuan"][-1], {"ma": "2026-W01", "tu": "2025-12-29", "den": "2026-01-04"})

    def test_dau_tong_rieng_ban_hang_va_quang_cao(self):
        self.shop("S2", "Shop B")
        self.lo("D", "2026-11-20")
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", gmv=100, qc_chung=5)
        self.moi_ngay("S2", "2026-11-01", "2026-11-30", gmv=100)
        xem = lambda **q: (lambda t: (t["doanhthu"]["tong"], t["quangcao"]["tong"]))(self.tra(ky=T11, **q)["the"])
        self.assertEqual(xem(), ([], []))
        self.them("S2", T11, "D", qc_gmvmax=300, qc_cads=20)
        dau = [{"shop": "S2", "ten": "Shop B", "ky": T11, "nap": "2026-11-20", "tron": False, "co": 0, "phaico": 30, "them": 0}]
        self.assertEqual((xem(), xem(shop="S1")), (([], dau), ([], [])), "chỉ quảng cáo của Shop B dùng tổng")
        self.assertEqual([s["tong"] for s in self.tra(ky=T11)["xephang"]], [[], []])
        self.them("S1", W49, "T", gmv=9000)
        x = self.tra(ky=W49)["the"]
        self.assertEqual(([t["shop"] for t in x["doanhthu"]["tong"]], x["quangcao"]["tong"]), (["S1"], []))

    def test_quang_cao_phu_nhieu_ngay_hon(self):
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1000, so_don=1, giatri_huy=0, giatri_hoan=0)
        self.them("S1", T11, "T", qc_chung=3000)
        self.assertEqual(self.tra(ky=T11)["the"]["quangcao"]["tamtinh"], [{"ma": "thieu_banhang", "ngay": 10}])

    def test_the_lay_tong_bieu_do_lay_ngay(self):
        self.them("S1", T11, "T", gmv=55000)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=1800)
        x = self.tra(ky=T11)
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["bieudo"]["binhquan"], sum(o["so"] or 0 for o in x["bieudo"]["ngay"]), x["the"]["doanhthu"]["tamtinh"]), (m(55000), 1800, 36000, [{"ma": "khong_cot_huyhoan", "ngay": 30}]))
        self.shop("S2", "Shop B")
        self.moi_ngay("S2", "2026-11-01", "2026-11-30", gmv=10)
        x = self.tra(ky=T11)
        self.assertEqual((x["the"]["doanhthu"]["goc"], sum(s["goc"][0]["so"] for s in x["xephang"]), [t["shop"] for t in x["the"]["doanhthu"]["tong"]]), (m(55300), 55300, ["S1"]))

    def test_tong_chua_tron_ky(self):
        self.lo("D", "2026-12-22")
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", gmv=1000)
        self.them("S1", T12, "D", gmv=40000)
        self.dat_ngay("2027-01-05")
        x = self.tra(ky=T12)
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["tong"][0]["tron"], x["dophu"]["co"], x["dophu"]["phaico"], x["dophu"]["thieu"][0]["ngay"][0]), (m(40000), False, 21, 31, "2026-12-22"))
        self.assertEqual(self.ck(ky=T12), {"ngay_thieu": 0, "bo": (3333, 40000, 30000), "giu": (3333, 40000, 30000)})
        self.assertEqual([(s["shop"], s["so_ngay"]) for s in x["the"]["doanhthu"]["cungky"]["it_ngay"]["nay"]], [("S1", 21)])

    def test_tuan(self):
        self.tygia(T11, 5850)
        self.tygia(T12, 5900)
        self.them("S1", W49, "T", gmv=1200000)
        x = self.tra(ky=W49)
        self.assertEqual((x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["vnd"], x["the"]["doanhthu"]["tong"][0]["ky"], [o["thang"] for o in x["tygia"]["thang"]]), (m(1200000), 70800000, W49, [T12]))
        self.assertEqual((self.tra(ky=T11)["the"]["doanhthu"]["goc"], self.tra(ky=T12)["the"]["doanhthu"]["goc"], self.tra(ky="2026-12-02")["the"]["doanhthu"]["goc"]), ([], [], []))
        self.assertEqual(self.tra(ky=T12)["dophu"]["co"], 0)

    def tam_tuan(self, **q):
        """Chỗ nào có dấu tuần giữa 02 tháng → số ngày: 03 thẻ, ô 04, từng shop."""
        x = self.tra(**q)
        o = {**{t: x["the"][t]["tamtinh"] for t in ("doanhthu", "huyhoan", "quangcao")}, "04": (x["cau10"][3]["so"] or {"tamtinh": []})["tamtinh"], **{s["shop"]: s["tamtinh"] for s in x["xephang"]}}
        return {k: [t["ngay"] for t in v if t["ma"] == "tuan_haithang"] for k, v in o.items() if any(t["ma"] == "tuan_haithang" for t in v)}

    def test_tuan_hai_thang_la_tam_tinh(self):
        """Tổng tuần nằm ở 02 tháng, đổi VND bằng 01 tỷ giá: số VND là tạm tính (QĐ929)."""
        self.shop("S2", "Shop B", tien="VND", kenh="k2")
        so = {"gmv": 1200000, "giatri_huy": 0, "giatri_hoan": 0, "so_don": 10}
        self.them("S1", W49, "T", **so)
        self.them("S2", W49, "T", tien="VND", **so)
        self.tygia("2027-01", 5000)
        self.assertEqual(self.tam_tuan(ky=W49), {}, "chưa ra số VND")
        self.tygia(T11, 5850)
        self.tygia(T12, 5900)
        t = self.tra(ky=W49, shop="S1")["the"]["doanhthu"]
        self.assertEqual((t["goc"], t["vnd"], t["tamtinh"]), (m(1200000), 70800000, [{"ma": "tuan_haithang", "ngay": 1}]))
        self.assertEqual(self.tam_tuan(ky=W49), {"doanhthu": [1], "huyhoan": [1], "S1": [1]})
        self.assertEqual(self.tam_tuan(ky=W49, shop="S2"), {}, "shop bán VND")
        # tuần gọn trong 01 tháng
        self.lo("T2", "2026-12-14")
        self.them("S1", "2026-W50", "T2", **so)
        x = self.tra(ky="2026-W50", shop="S1")["the"]["doanhthu"]
        self.assertEqual((x["vnd"], x["tamtinh"], len(x["tong"])), (70800000, [], 1))
        # đủ 07 số ngày: mỗi ngày theo tỷ giá của tháng mình
        self.moi_ngay("S1", "2026-11-30", "2026-12-06", gmv=100, giatri_huy=0, giatri_hoan=0)
        x = self.tra(ky=W49, shop="S1")["the"]["doanhthu"]
        self.assertEqual((x["goc"], x["vnd"], x["tamtinh"], x["tong"]), (m(700), 41250, [], []))

    def test_tuan_hai_thang_dem_ngay_o_thang_kia(self):
        """Tháng của ngày thứ Năm là tháng lấy tỷ giá; đếm các ngày ở tháng còn lại, dù ở đầu hay cuối tuần."""
        self.tygia("2026-01", 5000)
        self.lo("T2", "2026-12-20")
        for ky, n in (("2026-W40", 3), ("2026-W27", 2), ("2026-W18", 3), ("2026-W31", 2)):
            self.them("S1", ky, "T2", gmv=1000)
            self.assertEqual(self.tam_tuan(ky=ky), {"doanhthu": [n], "S1": [n]}, ky)

    def test_tuan_hai_thang_nhom_quang_cao(self):
        self.tygia(T11, 5850)
        self.tygia(T12, 5900)
        self.moi_ngay("S1", "2026-11-30", "2026-12-06", gmv=1000, so_don=1)
        self.them("S1", W49, "T", qc_chung=700)
        self.assertEqual(self.tam_tuan(ky=W49), {"quangcao": [1], "04": [1]}, "chỉ quảng cáo dùng tổng tuần")

    def test_tuan_hai_thang_ty_le_quang_cao_phai_doi_vnd(self):
        """Quảng cáo lấy từ số ngày, doanh thu lấy từ tổng tuần: %Ads chia trên tiền gốc thì đúng, phải đổi VND thì là tạm tính."""
        self.tygia(T11, 5850)
        self.tygia(T12, 5900)
        self.them("S1", W49, "T", gmv=100000, so_don=10)
        self.moi_ngay("S1", "2026-11-30", "2026-12-06", qc_chung=100)
        self.assertEqual(self.tam_tuan(ky=W49), {"doanhthu": [1], "S1": [1]})
        self.shop("S2", "Shop B", tien="VND", kenh="k2")
        self.moi_ngay("S2", "2026-11-30", "2026-12-06", tien="VND", gmv=100000, so_don=1, qc_chung=1000)
        self.assertEqual(self.tam_tuan(ky=W49), {"doanhthu": [1], "quangcao": [1], "04": [1], "S1": [1]})

    def test_shop_khai_sau_thang_do(self):
        self.shop("S2", "Shop B", tu="2026-12-20")
        self.them("S2", T11, "T", gmv=55000)
        x = self.tra(ky=T11, shop="S2")
        self.assertEqual((x["the"]["doanhthu"]["goc"], [s["shop"] for s in x["xephang"]], x["dophu"]["phaico"]), (m(55000), ["S2"], 0))


class KiemCungKy(NenSoLieu):
    """So cùng kỳ: bỏ hoặc không bỏ ngày thiếu số (QĐ922, QĐ926, QĐ929)."""

    def test_thieu_mot_ngay(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=100)
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", bo=("2026-11-05",), gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 1, "bo": (0, 2000, 2000), "giu": (500, 2100, 2000)})
        self.assertEqual(self.tra()["the"]["doanhthu"]["cungky"]["ky"], T11)
        self.them("S1", "2026-11-05", gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (0, 2100, 2100), "giu": (0, 2100, 2100)})

    def test_moi_dung_thang_truoc_chi_co_mot_shop(self):
        """03 shop, tháng trước mới nạp 01 shop: 02 shop kia tính tháng trước là 0, vẫn vào phép so, có chú thích (QĐ944)."""
        for s in ("S2", "S3"):
            self.shop(s, "Shop " + s)
            self.moi_ngay(s, "2026-12-01", "2026-12-21", gmv=100)
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=100)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=95)
        self.them("S1", "2026-11-21", gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (21500, 6300, 2000), "giu": (21500, 6300, 2000)})
        self.assertEqual(self.tra()["the"]["doanhthu"]["cungky"]["bang0"], {"truoc": [{"shop": s, "ten": "Shop " + s, "ngay_dau": None} for s in ("S2", "S3")], "nay": []})
        self.assertEqual(self.tra()["the"]["doanhthu"]["goc"], m(6300), "số trên thẻ không đổi theo cách so")

    def test_ky_truoc_chua_co_so_thi_tinh_0(self):
        """QĐ944: A 100 → 105, B 0 → 60, C 0 → 50: tổng +115%, riêng B, riêng C +100%."""
        for s in ("S2", "S3"):
            self.shop(s, "Shop " + s)
        self.them("S1", "2026-11-05", gmv=100)
        for s, v in (("S1", 105), ("S2", 60), ("S3", 50)):
            self.them(s, "2026-12-05", gmv=v)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (11500, 215, 100), "giu": (11500, 215, 100)})
        for s, v in (("S2", 60), ("S3", 50)):
            self.assertEqual((self.ck(shop=s)["bo"], self.bang0(shop=s)), ((10000, v, 0), ([s], [])))
        self.assertEqual(self.bang0(shop="S1"), ([], []), "không có tháng tính 0 thì không chú thích")

    def bang0(self, **q):
        x = self.tra(**q)["the"]["doanhthu"]["cungky"]["bang0"]
        return tuple([s["shop"] for s in x[k]] for k in ("truoc", "nay"))

    def test_ky_nay_chua_co_so_thi_tinh_0(self):
        """QĐ945: A 100 → 105, B 60 → chưa có: tổng −34%, riêng B −100%; shop trống cả 02 kỳ không nêu."""
        for s in ("S2", "S3"):
            self.shop(s, "Shop " + s)
        for s, n, v in (("S1", "2026-11-05", 100), ("S1", "2026-12-05", 105), ("S2", "2026-11-05", 60)):
            self.them(s, n, gmv=v)
        self.assertEqual((self.ck(), self.bang0()), ({"ngay_thieu": 0, "bo": (-3438, 105, 160), "giu": (-3438, 105, 160)}, ([], ["S2"])))
        self.assertEqual((self.ck(shop="S2")["bo"], self.bang0(shop="S2")), ((-10000, 0, 60), ([], ["S2"])))
        self.assertIsNone(self.ck(shop="S3"))

    def test_shop_chua_co_ky_truoc_va_shop_thieu_ngay(self):
        """Shop kỳ trước có số nhưng thiếu ngày vẫn theo cách bỏ ngày thiếu; shop kỳ trước chưa có số thì tính 0 ở cả 02 cách."""
        self.shop("S2", "Shop B")
        self.moi_ngay("S1", "2026-11-01", "2026-12-21", gmv=100)
        self.xoa("ngay = '2026-11-05'")
        self.moi_ngay("S2", "2026-12-01", "2026-12-21", gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 1, "bo": (10500, 4100, 2000), "giu": (11000, 4200, 2000)})

    def it(self, **q):
        x = self.tra(**q)["the"]["doanhthu"]["cungky"]["it_ngay"]
        return tuple([(s["shop"], s["so_ngay"]) for s in x[k]] for k in ("truoc", "nay"))

    def test_khong_ngay_nao_trung_thi_khong_thanh_tang_100(self):
        """02 kỳ đều có số nhưng không cặp ngày nào chung: không coi là 0, cả 02 cách so nguyên số đang có (QĐ949)."""
        self.them("S1", "2026-11-03", gmv=100)
        self.them("S1", "2026-12-05", gmv=100)
        x = self.ck()
        self.assertEqual((x["bo"][0], x["giu"], x["ngay_thieu"]), (0, (0, 100, 100), 0))
        self.assertEqual(self.it(), ([("S1", 1)], [("S1", 1)]))
        self.dat_ngay("2027-04-02")
        self.them("S1", "2027-02-03", gmv=100)
        self.them("S1", "2027-03-31", gmv=100)
        self.assertEqual(self.ck(ky="2027-03")["bo"], (0, 100, 100), "ngày 31 không có ở tháng trước")

    def test_shop_nghi_thang_nay(self):
        self.shop("S2", "Shop B")
        self.moi_ngay("S1", "2026-11-01", "2026-12-21", gmv=100)
        self.moi_ngay("S2", "2026-11-01", "2026-11-30", gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (-5000, 2100, 4200), "giu": (-5000, 2100, 4200)}, "kỳ này chưa có số: tính 0 (QĐ945)")

    def test_khong_co_so_de_so(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=100)
        self.assertEqual(self.ck()["bo"], (10000, 2100, 0), "cả kỳ trước chưa có số: tính 0 (QĐ944)")
        self.assertIsNone(self.ck(ky="2026-12-05"), "kỳ 01 ngày không so")
        self.moi_ngay("S1", "2026-11-01", "2026-11-21", gmv=0)
        self.assertEqual((self.ck()["bo"][0], self.ck()["giu"][0]), (10000, 10000), "kỳ trước bằng 0")
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=0)
        self.assertEqual((self.ck()["bo"][0], self.ck()["giu"][0]), (None, None), "cả 02 kỳ bằng 0 thì không có tỷ lệ")

    def test_thang_dai_ngan_khac_nhau(self):
        self.dat_ngay("2027-04-02")
        self.moi_ngay("S1", "2027-02-01", "2027-02-28", gmv=100)
        self.moi_ngay("S1", "2027-03-01", "2027-03-31", gmv=100)
        self.assertEqual(self.ck(ky="2027-03")["bo"], (1071, 3100, 2800))
        self.assertEqual(self.ck(ky="2027-03")["ngay_thieu"], 0)
        self.dat_ngay("2027-03-31")
        self.assertEqual(self.ck(ky="2027-03")["bo"], (714, 3000, 2800))
        self.moi_ngay("S1", "2027-01-01", "2027-01-31", gmv=100)
        self.assertEqual(self.ck(ky="2027-02")["bo"], (-968, 2800, 3100))

    def test_tuan_cung_cac_thu(self):
        self.moi_ngay("S1", "2026-12-14", "2026-12-22", gmv=100)
        self.dat_ngay("2026-12-24")
        self.them("S1", "2026-12-23", gmv=160)
        self.assertEqual(self.ck(ky="2026-W52"), {"ngay_thieu": 0, "bo": (2000, 360, 300), "giu": (2000, 360, 300)})
        self.assertEqual(self.tra(ky="2026-W52")["the"]["doanhthu"]["cungky"]["ky"], "2026-W51")

    def test_hai_loai_tien_theo_ty_gia_tung_thang(self):
        self.shop("S2", "Shop B", tien="VND")
        self.moi_ngay("S1", "2026-11-01", "2026-12-21", gmv=100)
        self.moi_ngay("S2", "2026-11-01", "2026-12-21", tien="VND", gmv=1000)
        self.tygia(T12, 6000)
        self.assertIsNone(self.ck(), "thiếu tỷ giá tháng trước")
        self.tygia(T11, 5000)
        self.assertEqual(self.ck()["bo"], (1667, 147000, 126000))

    def test_tong_thang(self):
        self.lo("T", "2026-12-08")
        self.moi_ngay("S1", "2026-10-01", "2026-10-31", gmv=100)
        self.them("S1", T11, "T", gmv=3410)
        self.assertEqual(self.ck(ky=T11), {"ngay_thieu": 0, "bo": (1000, 3410, 3100), "giu": (1000, 3410, 3100)}, "tổng trọn kỳ với đủ ngày")
        self.xoa("ngay = '2026-10-31'")
        self.assertEqual(self.ck(ky=T11), {"ngay_thieu": 0, "bo": (1367, 3410, 3000), "giu": (1367, 3410, 3000)})
        self.assertEqual(self.it(ky=T11), ([], []))
        self.them("S1", T10, "T", gmv=3100)
        self.assertEqual(self.ck(ky=T11)["bo"], (1000, 3410, 3100), "02 tổng trọn kỳ")
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=100)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (-3842, 2100, 3410), "giu": (-3842, 2100, 3410)}, "tổng cả tháng không cắt được theo ngày vẫn đưa vào so")
        self.assertEqual(self.it(), ([], [("S1", 21)]))

    def test_tong_thang_dang_chay_so_voi_so_ngay(self):
        """Tổng của tháng đang chạy so với cùng số ngày đầu tháng trước, không so với cả tháng trước."""
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", gmv=100)
        self.them("S1", T12, gmv=2310)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (1000, 2310, 2100), "giu": (1000, 2310, 2100)})

    def test_mot_shop_theo_ngay_mot_shop_chi_co_tong(self):
        """QĐ949: A theo ngày 2.000 → 2.100, B tháng trước chỉ có tổng 3.000, tháng này 21 ngày 2.100: 5.000 → 4.200 = −16%, chọn cách nào cũng vậy."""
        self.lo("T", "2026-12-08")
        self.shop("S2", "Shop B")
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=100)
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=95)
        self.them("S1", "2026-11-21", gmv=100)
        self.moi_ngay("S2", "2026-12-01", "2026-12-21", gmv=100)
        self.them("S2", T11, "T", gmv=3000)
        self.assertEqual(self.ck(), {"ngay_thieu": 0, "bo": (-1600, 4200, 5000), "giu": (-1600, 4200, 5000)})
        self.assertEqual((self.bang0(), self.it()), (([], []), ([], [("S2", 21)])))

    def test_tuan_co_tong_tuan(self):
        """Kỳ tuần, tuần trước chỉ có tổng cả tuần, tuần này mới 02 ngày: vẫn đưa vào so, kèm số ngày (QĐ949)."""
        self.lo("T", "2026-12-20")
        self.them("S1", "2026-W51", "T", gmv=700)
        self.moi_ngay("S1", "2026-12-21", "2026-12-21", gmv=100)
        self.assertEqual(self.ck(ky="2026-W52"), {"ngay_thieu": 0, "bo": (-8571, 100, 700), "giu": (-8571, 100, 700)})
        self.assertEqual(self.it(ky="2026-W52"), ([], [("S1", 1)]))

    def test_hai_loai_tien_kem_tong(self):
        """Shop bán MYR theo ngày, shop bán VND chỉ có tổng tháng trước: quy đổi rồi so chung, không bỏ shop nào."""
        self.tygia(T11, 5000)
        self.tygia(T12, 5000)
        self.lo("T", "2026-12-08")
        self.shop("S2", "Shop B", tien="VND")
        self.moi_ngay("S1", "2026-11-01", "2026-12-21", gmv=100)
        self.moi_ngay("S2", "2026-12-01", "2026-12-21", tien="VND", gmv=1000)
        self.them("S2", T11, "T", tien="VND", gmv=30000)
        x = self.ck()
        self.assertEqual((x["ngay_thieu"], x["bo"] == x["giu"], self.it()), (0, True, ([], [("S2", 21)])))
        self.assertEqual((x["bo"][1], x["bo"][2]), (21 * 100 * 50 + 21 * 1000, 21 * 100 * 50 + 30000))

    def test_shop_ban_sau_cac_ngay_dang_so(self):
        """Shop bán từ 25/11, đang so 21 ngày đầu tháng: tháng trước là 0, nói rõ chỉ 21 ngày đầu chưa có số (QĐ949)."""
        self.moi_ngay("S1", "2026-11-25", "2026-12-21", gmv=100)
        self.assertEqual(self.ck()["bo"], (10000, 2100, 0))
        self.assertEqual(self.tra()["the"]["doanhthu"]["cungky"]["bang0"], {"truoc": [{"shop": "S1", "ten": "Shop A", "ngay_dau": 21}], "nay": []})

    def test_tong_thang_shop_khong_co_thang_kia(self):
        self.lo("T", "2026-12-08")
        self.shop("S2", "Shop B")
        self.moi_ngay("S1", "2026-10-01", "2026-11-30", gmv=100)
        self.them("S2", T11, "T", gmv=5000)
        x = self.ck(ky=T11)
        self.assertEqual((x["bo"], x["giu"], x["ngay_thieu"]), ((15806, 8000, 3100), (15806, 8000, 3100), 0), "tháng 10 của S2 chưa có số: tính 0 (QĐ944)")


class KiemChuoi(NenSoLieu):
    def test_ngau_nhien(self):
        """Thẻ = tổng xếp hạng; nguồn là ngày thì = tổng các cột biểu đồ; không bao giờ là ngày + tổng cộng lại."""
        r = random.Random(1290)
        for i, s in enumerate(("S2", "S3", "S4", "S5")):
            self.shop(s, "Shop " + s, kenh=("k1", "k2")[i % 2])
        self.lo("T", "2026-12-08")
        for lan in range(12):
            self.chay(lambda c: (c.execute("DELETE FROM chiso_shop"), c.execute("DELETE FROM quangcao_tieu")))
            ds, can = [], {}
            for s in ("S1", "S2", "S3", "S4", "S5"):
                ty = r.choice((0, .4, .9, 1))
                gom = {}
                for n in ngay("2026-11-01", "2026-11-30"):
                    if r.random() < ty:
                        so = {"gmv": r.randint(0, 9000)} | ({"giatri_huy": r.randint(0, 300)} if r.random() < .7 else {}) | ({"so_don": r.randint(0, 9)} if r.random() < .8 else {}) | ({"qc_cads": r.randint(0, 500)} if r.random() < .6 else {})
                        ds.append((s, n, so))
                        gom[n] = so
                t = {"gmv": r.randint(1, 250000), "giatri_huy": r.randint(0, 900)} if r.random() < .6 else None
                cong = sum(o["gmv"] for o in gom.values())
                net = sum(o["gmv"] - o.get("giatri_huy", 0) for o in gom.values())
                can[s] = (t["gmv"] - t["giatri_huy"], True) if t and len(gom) < 30 and cong <= t["gmv"] else (net if gom else None, False)
                if t:
                    self.nhieu([(s, T11, t)], "T")
            self.nhieu(ds)
            x = self.tra(ky=T11)
            the = sum(o["so"] for o in x["the"]["doanhthu"]["goc"])
            self.assertEqual(the, sum(v or 0 for v, _ in can.values()))
            self.assertEqual({o["shop"]: (o["goc"][0]["so"] if o["goc"] else None, bool(o["tong"])) for o in x["xephang"]}, can)
            cot = sum(o["so"] or 0 for o in x["bieudo"]["ngay"])
            if not any(t for _, t in can.values()):
                self.assertEqual(the, cot)
            self.assertLessEqual(x["dophu"]["co"], x["dophu"]["phaico"])
            self.assertEqual(sum(len(o["ngay"]) for o in x["dophu"]["thieu"]), x["dophu"]["phaico"] - x["dophu"]["co"])

    def test_nhanh(self):
        """20 shop × 62 ngày × 05 chỉ số: 01 lần gọi phải nhanh."""
        for i in range(2, 21):
            self.shop(f"S{i}", f"Shop {i}")
        so = {"gmv": 1000, "so_don": 5, "giatri_huy": 10, "giatri_hoan": 5, "qc_chung": 90}
        self.nhieu([(f"S{i}", n, so) for i in range(1, 21) for n in ngay("2026-10-21", "2026-12-21")])
        self.tygia(T10, 5000)
        self.tra()
        luc = time.perf_counter()
        x = self.tra()
        mat = time.perf_counter() - luc
        print(f"[do] solieu 20 shop x 62 ngay x 05 chi so: {mat:.3f} giay")
        self.assertEqual((x["dophu"]["tyle"], x["the"]["doanhthu"]["goc"], x["the"]["doanhthu"]["cungky"]["bo"]["tyle"]), (100, m(985 * 20 * 21), 0))
        self.assertLess(mat, 3)

    def test_khong_truy_van_theo_ngay(self):
        self.moi_ngay("S1", "2026-11-01", "2026-12-21", gmv=100, qc_chung=5)
        dem = []
        cn = self.cn()
        cn.set_trace_callback(dem.append)
        baocao.so_lieu(cn, T12, None, None, self.HOM_NAY, self.dl)
        self.assertLess(len(dem), 20, "số câu đọc không phụ thuộc số ngày")


if __name__ == "__main__":
    unittest.main()
