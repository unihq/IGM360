"""T129-R4: bấm số ở báo cáo thấy các dòng tạo ra số và ô trong tệp, `GET /api/dieuhanh/dong`, `GET /api/dieuhanh/dong/{dong}` (QĐ35, QĐ50, QĐ905, QĐ915, QĐ922,
QĐ926, QĐ927). Chốt: tổng ở chân bằng đúng số vừa bấm; vị trí theo lô đang giữ số. AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
import json
import random
import unittest
from collections import defaultdict
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129.khung_t129r import NenBaoCao, ngay
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129c1_tong import NenTong
from maychu.hethong import bocuc, congnap
from maychu.hethong.mohinh import bannhin
from maychu.hethong.taikhoan import quyen

T11, T12, W49 = "2026-11", "2026-12", "2026-W49"
DU = ("doanhthu", "gmv", "so_don", "quangcao", "huyhoan", "ads", "chiphi_don")


def m(so, tien="MYR"):
    return [{"tien": tien, "so": so}]


class _Goi:
    def dong(self, so, ma=200, **q):
        r = self.c.get("/api/dieuhanh/dong", params={"so": so, **q})
        self.assertEqual(r.status_code, ma, r.text[:300])
        return r.json() if ma == 200 else r.json()["detail"]

    def mot(self, dong, ma=200):
        r = self.c.get(f"/api/dieuhanh/dong/{dong}")
        self.assertEqual(r.status_code, ma, r.text[:300])
        return r.json() if ma == 200 else r.json()["detail"]

    def solieu(self, **q):
        return self.c.get("/api/dieuhanh/solieu", params=q).json()


class KiemDanhSach(_Goi, NenBaoCao):
    def setUp(self):
        super().setUp()
        self.c = self.khach("chu")

    def het(self, so, **q):
        """Mọi dòng của mọi trang; tổng, cách tính trang nào cũng như trang đầu."""
        x, ds = self.dong(so, **q), []
        y, trang = x, 1
        while True:
            self.assertEqual([y[k] for k in ("cachtinh", "tong_dong", "tong")], [x[k] for k in ("cachtinh", "tong_dong", "tong")])
            ds += y["ds"]
            if not y["con"]:
                break
            self.assertEqual(len(y["ds"]), 100)
            trang += 1
            y = self.dong(so, trang=trang, **q)
        self.assertEqual((len(ds), len({(d["dong"], d["ve"], d["tien"]) for d in ds})), (x["tong_dong"],) * 2)
        return x, ds

    @staticmethod
    def cong(ds, dau=False):
        ra = defaultdict(int)
        for d in ds:
            ra[d["ve"], d["tien"]] += -d["so"] if dau and d["dau"] == "-" else d["so"]
        return dict(ra)

    def khop(self, **q):
        """Mọi số bấm được của màn: danh sách cộng lại = cách tính = tổng ở chân = số trên màn."""
        s = self.solieu(**q)
        t, c4 = s["the"], s["cau10"][3]["so"]
        man = {"doanhthu": (t["doanhthu"]["goc"], t["doanhthu"]["vnd"]), "gmv": (t["doanhthu"]["gmv"], None), "quangcao": (t["quangcao"]["goc"], t["quangcao"]["vnd"]),
               "huyhoan": (t["huyhoan"]["goc"], t["huyhoan"]["vnd"]), "so_don": (t["doanhthu"]["so_don"] or 0, None)}
        for so in DU:
            with self.subTest(so, **q):
                x, ds = self.het(so, **q)
                tinh = [y for y in x["cachtinh"] if y["ma"] != "quydoi"]
                self.assertEqual(self.cong(ds), self.cong(tinh, True))
                self.assertEqual(x["dong_ve"], None if so in man else {ve: sum(d["ve"] == ve for d in ds) for ve in ("quangcao", {"ads": "doanhthu"}.get(so, "so_don"))})
                if so not in man:
                    self.assertIsNone(x["tong"])
                    mau, vnd = {"ads": "doanhthu", "chiphi_don": "so_don"}[so], t["quangcao"]["vnd"]
                    for ve in ("quangcao", mau):
                        self.assertEqual({k[1]: v for k, v in self.cong(ds).items() if k[0] == ve}, {None: man[ve][0]} if ve == "so_don" and ds and man[ve][0] else {} if ve == "so_don" else {g["tien"]: g["so"] for g in man[ve][0]})
                    self.assertEqual([d["ve"] for d in ds], sorted((d["ve"] for d in ds), key=("quangcao", mau).index))
                    self.assertTrue(c4 is None or any(d["ve"] == "so_don" for d in ds) or so == "ads")
                    ve = "quangcao"
                else:
                    self.assertEqual(x["tong"], man[so][0])
                    self.assertEqual(sum(d["so"] for d in ds), man[so][0] if so == "so_don" else sum(g["so"] for g in man[so][0]))
                    vnd, ve = man[so][1], None
                if so != "gmv" and vnd is not None:
                    doi = [y["so"] for y in x["cachtinh"] if y["ma"] == "quydoi" and y["ve"] == ve]
                    self.assertEqual(sum(doi) + sum(y["so"] if y["dau"] == "+" else -y["so"] for y in tinh if y["tien"] == "VND" and y["ve"] == ve), vnd, "các dòng quy đổi cộng lại khác số VND trên thẻ")
        return s

    def test_du_truong(self):
        self.tygia(T12, 5850)
        self.them("S1", "2026-12-05", gmv=10000, so_don=4, giatri_huy=500, don_huy=1, giatri_hoan=300, qc_gmvmax=700, qc_cads=100)
        x = self.dong("doanhthu", ky=T12)
        d, = x.pop("ds")
        self.assertEqual(x, {"cachtinh": [{"ma": "gmv", "ve": None, "tien": "MYR", "so": 10000, "dau": "+"}, {"ma": "giatri_huy", "ve": None, "tien": "MYR", "so": 500, "dau": "-"},
                                          {"ma": "giatri_hoan", "ve": None, "tien": "MYR", "so": 300, "dau": "-"},
                                          {"ma": "quydoi", "ve": None, "thang": T12, "cap": "MYR/VND", "gia": "5850", "tu_thang": T12, "so": 538200}],
                             "tong_dong": 1, "dong_ve": None, "tong": m(9200), "con": False, "tien_le": {"MYR": 2, "VND": 0}})
        ma = d.pop("dong")
        self.assertEqual(d, {"ve": None, "ngay": "2026-12-05", "shop": "S1", "ten": "Shop A", "tien": "MYR", "so": 9200, "trang": None, "hang": None, "sua_tay": [],
                             "lonap_id": "L1", "ten_hienthi": None}, "không tìm được vị trí thì trống")
        x = self.dong("quangcao")
        self.assertEqual(([(y["ma"], y.get("so")) for y in x["cachtinh"]], x["tong"], x["tong_dong"]), ([("qc_gmvmax", 700), ("qc_cads", 100), ("quydoi", 46800)], m(800), 1))
        x = self.dong("chiphi_don")
        self.assertEqual((x["tong"], [(y["ma"], y["ve"], y["so"]) for y in x["cachtinh"]], [(y["dong"] == ma, y["ve"], y["tien"], y["so"]) for y in x["ds"]]),
                         (None, [("quangcao", "quangcao", 800), ("quydoi", "quangcao", 46800), ("so_don", "so_don", 4)], [(True, "quangcao", "MYR", 800), (True, "so_don", None, 4)]))
        self.assertEqual((self.dong("so_don")["tong"], self.dong("so_don", ky=T11)), (4, {"cachtinh": [], "ds": [], "tong_dong": 0, "dong_ve": None, "tong": 0, "con": False, "tien_le": {"VND": 0}}))
        x = self.mot(ma)
        self.assertEqual((x["lonap_id"], x["trang"], x["hang"], x["o"], x["xem_duoc"]), ("L1", None, None, [], False))

    def test_tong_giua_thang_cong_cac_ngay_sau(self):   # QĐ938: 01 dòng tổng và các ngày sau ngày nhận; ngày trước đó không nằm trong danh sách
        self.lo("T", "2026-12-10")
        self.tygia(T12, 5850)
        self.them("S1", T12, "T", gmv=90000, giatri_huy=1000, giatri_hoan=0, so_don=9, qc_chung=5000)
        self.moi_ngay("S1", "2026-12-08", "2026-12-15", gmv=10000, giatri_huy=100, giatri_hoan=0, so_don=1, qc_chung=300)
        self.khop(ky=T12)
        self.assertEqual([d["ngay"] for d in self.dong("gmv", ky=T12)["ds"]], [T12, "2026-12-15", "2026-12-14", "2026-12-13", "2026-12-12", "2026-12-11"])
        self.assertEqual([d["ngay"] for d in self.dong("gmv", ky=T12, ngay="2026-12-09")["ds"]], ["2026-12-09"])

    def test_tham_so_va_quyen(self):
        for so in ("bịa", "", "aov"):
            self.assertEqual(self.dong(so, 422), {"loi": "sai_truong", "truong": "so"})
        self.assertEqual(self.c.get("/api/dieuhanh/dong").status_code, 422)
        self.assertEqual(self.dong("gmv", 422, ky="2026-13"), {"loi": "sai_truong", "truong": "ky"})
        for n in ("2026-11-30", "2027-01-01", "2026-12", "abc", "2026-12-32"):
            self.assertEqual(self.dong("gmv", 422, ky=T12, ngay=n), {"loi": "sai_truong", "truong": "ngay"})
        for q in ({"san": "lazada"}, {"shop": "S9"}):
            self.assertEqual(self.dong("gmv", 404, **q)["loi"], "khong_co")
        self.assertEqual(self.c.get("/api/dieuhanh/dong", params={"so": "gmv", "trang": 0}).status_code, 422)
        for d in ("abc", "W10", "%00", "eyJhIjoxfQ", "x" * 5000, "WyJcdWQ4MDAiLCIyMDI2LTEyLTA1IiwiTDEiLGZhbHNlXQ"):
            self.assertEqual(self.mot(d, 404)["loi"], "khong_co")
        self.them("S1", "2026-12-05", gmv=77701)
        ma, c = self.dong("gmv")["ds"][0]["dong"], self.khach("nhanvien")
        for d in ("dong?so=gmv", f"dong/{ma}", "dong/abc"):
            r = c.get(f"/api/dieuhanh/{d}")
            self.assertEqual((r.status_code, r.json()), (403, {"detail": {"loi": "khong_quyen"}}))

    def test_trang_va_thu_tu(self):
        self.shop("S2", "Shop B")
        for s in ("S1", "S2"):
            self.moi_ngay(s, "2026-10-01", "2026-10-31", gmv=1000, so_don=1)
            self.moi_ngay(s, "2026-10-01", "2026-10-31", qc_chung=7, lo="L1")
        x, ds = self.het("ads", ky="2026-10")
        self.assertEqual((x["tong_dong"], x["tong"]), (124, None))
        self.assertEqual([(d["ve"], d["ngay"], d["ten"]) for d in ds], [(v, n, t) for v in ("quangcao", "doanhthu") for n in reversed(ngay("2026-10-01", "2026-10-31")) for t in ("Shop A", "Shop B")])
        self.assertEqual((self.dong("ads", ky="2026-10", trang=3)["ds"], self.dong("ads", ky="2026-10", trang=3)["con"]), ([], False))

    def test_dung_nguon_da_chon(self):
        """Tháng lấy tổng thì 01 dòng tổng, không cộng số ngày; bấm cột biểu đồ thì số của đúng ngày đó."""
        self.moi_ngay("S1", "2026-11-01", "2026-11-20", gmv=180000, so_don=5, qc_chung=20000)
        self.them("S1", T11, gmv=5500000, so_don=150, giatri_huy=1000)
        x = self.dong("doanhthu", ky=T11)
        self.assertEqual(([(d["ngay"], d["so"]) for d in x["ds"]], x["tong"]), ([(T11, 5499000)], m(5499000)))
        self.assertEqual(self.dong("quangcao", ky=T11)["tong_dong"], 20)
        x = self.dong("doanhthu", ky=T11, ngay="2026-11-05")
        self.assertEqual(([(d["ngay"], d["so"]) for d in x["ds"]], x["tong"], self.solieu(ky=T11)["bieudo"]["ngay"][4]["so"]), ([("2026-11-05", 180000)], m(180000), 180000))
        self.assertEqual(self.dong("doanhthu", ky=T11, ngay="2026-11-25")["tong"], [])
        self.khop(ky=T11)
        self.moi_ngay("S1", "2026-11-21", "2026-11-30", gmv=180000, so_don=5)
        self.assertEqual((self.dong("doanhthu", ky=T11)["tong_dong"], self.dong("doanhthu", ky=T11)["tong"]), (30, m(5400000)))
        self.khop(ky=T11)

    def test_hai_lo_cung_ngay(self):
        """Bán hàng ở tệp này, giá trị hủy ở tệp kia: mỗi tệp 01 dòng, cộng lại bằng doanh thu. Ngày chỉ có hủy mà chưa có GMV thì chưa tính."""
        self.lo("L2", "2026-12-22")
        self.them("S1", "2026-12-05", gmv=10000, so_don=1)
        self.them("S1", "2026-12-05", lo="L2", giatri_huy=1500)
        self.them("S1", "2026-12-06", lo="L2", giatri_huy=900)
        x = self.dong("doanhthu")
        self.assertEqual(([(d["ngay"], d["lonap_id"], d["so"]) for d in x["ds"]], x["tong"]), ([("2026-12-05", "L1", 10000), ("2026-12-05", "L2", -1500)], m(8500)))
        self.assertEqual(self.dong("huyhoan")["tong"], m(2400))
        self.khop()

    def test_ghi_ro_khong_don_huy(self):
        self.them("S1", "2026-12-05", gmv=10000, so_don=1, don_huy=0)
        x = self.dong("huyhoan")
        self.assertEqual((x["tong"], [(d["ngay"], d["so"]) for d in x["ds"]]), (self.solieu()["the"]["huyhoan"]["goc"], [("2026-12-05", 0)]))
        self.assertEqual(x["tong"], m(0))

    def test_quy_doi_tung_thang(self):
        """Tuần giữa 02 tháng: mỗi tháng 01 dòng quy đổi, làm tròn rồi vẫn cộng lại bằng số trên thẻ; tháng thiếu tỷ giá thì để trống."""
        self.tygia(T11, 33.33)
        self.tygia(T12, 41.41)
        for n in ngay("2026-11-30", "2026-12-06"):
            self.them("S1", n, gmv=101, so_don=1)
        x = self.dong("doanhthu", ky=W49)
        self.assertEqual([(y["thang"], y["gia"]) for y in x["cachtinh"] if y["ma"] == "quydoi"], [(T11, "33.33"), (T12, "41.41")])
        self.khop(ky=W49)
        self.chay(lambda c: c.execute("DELETE FROM tygia_quantri WHERE thang = ?", (T11,)))
        self.assertEqual([(y["thang"], y["gia"], y["so"]) for y in self.dong("doanhthu", ky=W49)["cachtinh"] if y["ma"] == "quydoi"], [(T11, None, None), (T12, "41.41", 251)])

    def test_dong_khong_con_tinh(self):
        self.lo("L2", "2026-12-20", tt="loaibo")
        self.them("S1", "2026-12-04", lo="L2", gmv=5)
        self.them("S1", "2026-12-05", gmv=10000)
        self.them("S1", "2026-12-22", gmv=333)
        x = self.dong("gmv")
        self.assertEqual((x["tong"], x["tong_dong"]), (m(10000), 1), "lô đã loại bỏ, hôm nay: không tính")
        self.xoa("ngay = '2026-12-05'")
        self.mot(x["ds"][0]["dong"], 404)

    def test_ngau_nhien_khop_man(self):
        rd = random.Random(129)
        self.shop("S2", "Shop B", tien="VND", kenh="k2")
        self.shop("S3", "Shop C")
        self.lo("L2", "2026-12-08")
        self.tygia(T11, 5812.37)
        for lan in range(6):
            if lan == 3:
                self.tygia(T12, 5849.91)
            for s, tien in (("S1", "MYR"), ("S2", "VND"), ("S3", "MYR")):
                for k in (*rd.sample(ngay("2026-11-20", "2026-12-22"), 14), *rd.sample((T11, T12, W49), 2)):
                    if not self.chay(lambda c: c.execute("SELECT 1 FROM chiso_shop WHERE shop_id = ? AND coalesce(ngay, ky) = ?", (s.lower(), k)).fetchone()):
                        nhom = {f: rd.randrange(0, 99999) for f in ("gmv", "giatri_huy", "giatri_hoan", "so_don") if rd.random() < .7} | ({"don_huy": rd.choice((0, 2))} if rd.random() < .5 else {})
                        self.nhieu([(s, k, nhom)], rd.choice(("L1", "L2")), tien)
                        self.nhieu([(s, k, {f: rd.randrange(0, 9999) for f in ("qc_gmvmax", "qc_cads") if rd.random() < .7})], rd.choice(("L1", "L2")), tien)
            for q in ({"ky": T11}, {"ky": T12}, {"ky": W49}, {"ky": "2026-12-03"}, {"ky": T12, "shop": "S1"}, {"ky": T11, "san": "shopee"}):
                self.khop(**q)
            for o in self.solieu(ky=T12, shop="S1")["bieudo"]["ngay"]:
                self.assertEqual(self.dong("doanhthu", ky=T12, shop="S1", ngay=o["ngay"])["tong"], [] if o["so"] is None else m(o["so"]))


class KiemMotDong(_Goi, NenGhi):
    def bang(self, x):
        return {o["cot"]: (o["truong"], o["giatri"]) for o in x["o"]}

    def test_o_trong_tep(self):
        """Chữ đúng như trong tệp, ô trống thì trống, cột không dùng thì không có tên trường."""
        with mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi("Ngày;Shop;GMV (RM);Ghi chú;Số đơn\n2026-12-15;Shop A;1250,50;khách quen;\n2026-12-16;Shop A;990;;2\n".encode())
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
                "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
                "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
                        {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "E", "truong": "so_don", "kieu": "so"}]}]})
        self.ghi(lo)
        a, b = self.dong("gmv", ky=T12)["ds"]
        self.assertEqual([(d["ngay"], d["hang"], d["trang"], d["ten_hienthi"], d["lonap_id"]) for d in (a, b)], [("2026-12-16", 3, None, "so.csv", lo), ("2026-12-15", 2, None, "so.csv", lo)])
        x = self.mot(b["dong"])
        self.assertEqual([(o["cot"], o["truong"], o["giatri"], o["sua_tay"], o["moi"]) for o in x["o"]], [
            ("Ngày", "ngay", "2026-12-15", False, None), ("Shop", "shop", "Shop A", False, None), ("GMV (RM)", "gmv", "1250,50", False, None),
            ("Ghi chú", None, "khách quen", False, None), ("Số đơn", "so_don", None, False, None)])
        (nhan,), = self.sql("Hotho", "SELECT nhan_luc FROM filegoc")
        self.assertEqual({k: x[k] for k in ("lonap_id", "ten_hienthi", "trang", "hang", "nhan_luc", "xem_duoc", "vi_tri", "nguoi")},
                         {"lonap_id": lo, "ten_hienthi": "so.csv", "trang": None, "hang": 2, "nhan_luc": nhan, "xem_duoc": True, "vi_tri": [[None, 2]], "nguoi": self.lo()["ds"][0]["nguoi"]})
        that = quyen.duoc_phep
        with mock.patch.object(quyen, "duoc_phep", side_effect=lambda p, loai, man, viec: man != "04" and that(p, loai, man, viec)):
            self.assertFalse(self.mot(b["dong"])["xem_duoc"], "không được xem màn Cổng nạp")
        congnap._giao_dich("Hotho", self.dl, lambda c: c.execute("UPDATE filegoc SET trangthai_day = 'loi'"))
        self.assertFalse(self.mot(b["dong"])["xem_duoc"], "chưa có bản gốc")

    def test_hang_giong_het_o_tep_sau(self):
        """HD-13, CX-402, CX-403: vị trí theo lô đang giữ số, kể cả khi lô đầu đã loại bỏ."""
        a = self.nap_ghi((15, "Shop A", 100, 1), (16, "Shop A", 200, 2), ten="cu.csv")
        cu = self.dong("gmv", ky=T12)["ds"]
        b = self.nap_ghi((18, "Shop A", 5, 1), (17, "Shop A", 6, 1), (16, "Shop A", 200, 2), (15, "Shop A", 100, 1), ten="moi.csv")
        self.assertEqual(self.sql("Hotho", "SELECT count(*) FROM banghigoc"), [(4,)], "hàng giống hệt không chép lại")
        for _ in range(2):
            ds = {d["ngay"][-2:]: d for d in self.dong("gmv", ky=T12)["ds"]}
            self.assertEqual({n: (d["lonap_id"], d["ten_hienthi"], d["hang"]) for n, d in ds.items()}, {n: (b, "moi.csv", h) for n, h in (("18", 2), ("17", 3), ("16", 4), ("15", 5))})
            x = self.mot(ds["16"]["dong"])
            self.assertEqual((x["lonap_id"], x["ten_hienthi"], x["hang"], self.bang(x)["GMV (RM)"]), (b, "moi.csv", 4, ("gmv", "200")))
            self.assertEqual([self.mot(d["dong"], 404)["loi"] for d in cu], ["khong_co"] * 2, "lô cũ không còn giữ số")
            self.goi_api(a, "loaibo", {})
        self.assertEqual(self.tt(a), "loaibo")
        self.goi_api(b, "loaibo", {})
        self.assertEqual((self.dong("gmv", ky=T12)["tong"], self.mot(ds["16"]["dong"], 404)["loi"]), ([], "khong_co"))

    def go(self, truong, so, nguon, lo, ma="d1"):
        bang, cot = ("quangcao_tieu", "sotien_nguyente") if truong.startswith("qc_") else ("chiso_shop", "giatri" if truong == "so_don" else "sotien_nguyente")
        (i,), = self.dc(f"SELECT id FROM {bang} WHERE {'ma_chiendich' if bang[0] == 'q' else 'ma_chiso'} = ? AND ngay = '2026-12-15'", truong)
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute(f"UPDATE {bang} SET {cot} = ? WHERE id = ?", (so, i)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES (?, ?, ?, ?, ?, ?, 'anh', 1)",
            (ma, bang, i, cot, json.dumps({"nguon": nguon, "truoc": nguon}), json.dumps({"so": so, "lonap": lo})))))

    def test_sua_tay(self):
        """Số đang dùng ở `moi`, chữ trong tệp giữ ở `giatri`; danh sách ở 02 đường khớp nhau; bỏ sửa tay thì cả hai chỗ hết dấu."""
        lo = self.nap_ghi((15, "Shop A", 100, None, 7), (16, "Shop A", 50, 1, 2), cot=("ngay", "shop", "gmv", "so_don", "qc_gmvmax"))
        self.go("gmv", 15000, 10000, lo, "d2")
        self.go("qc_gmvmax", 900, 700, lo, "d3")
        d = next(d for d in self.dong("doanhthu", ky=T12)["ds"] if d["ngay"] == "2026-12-15")
        x = self.mot(d["dong"])
        self.assertEqual((d["so"], sorted(d["sua_tay"])), (15000, ["gmv", "qc_gmvmax"]))
        self.assertEqual({o["truong"]: (o["giatri"], o["moi"]) for o in x["o"] if o["sua_tay"]}, {"gmv": ("100", {"tien": "MYR", "so": 15000}), "qc_gmvmax": ("7", {"tien": "MYR", "so": 900})})
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE dieuchinh SET con_hieuluc = 0"))
        self.assertEqual(([y["sua_tay"] for y in self.dong("doanhthu", ky=T12)["ds"]], [o for o in self.mot(d["dong"])["o"] if o["sua_tay"] or o["moi"]]), ([[], []], []))

    def test_sua_tay_so_dem(self):
        lo = self.nap_ghi((15, "Shop A", 100, 4))
        self.go("so_don", 2500, 400, lo)
        d, = self.dong("so_don", ky=T12)["ds"]
        self.assertEqual((d["so"], d["sua_tay"], [(o["giatri"], o["moi"]) for o in self.mot(d["dong"])["o"] if o["sua_tay"]]), (25, ["so_don"], [("4", 25)]))

    def test_ban_hang_va_quang_cao_o_hai_hang(self):
        """01 ngày mà doanh số và quảng cáo nằm ở 02 hàng: 02 dòng khác mã, mỗi dòng về đúng hàng của mình. Cùng 01 hàng thì cùng mã."""
        self.nap_ghi((15, "Shop A", 100, 4, None), (15, "Shop A", None, None, 9), (16, "Shop A", 50, 1, 3), cot=("ngay", "shop", "gmv", "so_don", "qc_gmvmax"))
        ds = {(d["ngay"][-2:], d["ve"]): d for d in self.dong("ads", ky=T12)["ds"]}
        self.assertEqual({k: d["hang"] for k, d in ds.items()}, {("15", "quangcao"): 3, ("15", "doanhthu"): 2, ("16", "quangcao"): 4, ("16", "doanhthu"): 4})
        self.assertEqual((ds["16", "quangcao"]["dong"] == ds["16", "doanhthu"]["dong"], ds["15", "quangcao"]["dong"] == ds["15", "doanhthu"]["dong"]), (True, False))
        self.assertEqual([(x["hang"], self.bang(x)["GMV Max (RM)"][1]) for x in (self.mot(ds["15", v]["dong"]) for v in ("quangcao", "doanhthu"))], [(3, "9"), (2, None)])

    def test_cong_nhieu_hang(self):
        """02 hàng cùng shop, cùng ngày được cộng: 01 dòng mang tổng, nêu đủ các hàng."""
        lo = self.nap_doc((15, "Shop A", 100, 1), (15, "Shop A", 30, 1), (16, "Shop A", 5, 1))
        self.tra(lo, self.hoi(self.xem(lo))[0], "cong")
        self.ghi(lo)
        d = next(d for d in self.dong("gmv", ky=T12)["ds"] if d["ngay"] == "2026-12-15")
        x = self.mot(d["dong"])
        self.assertEqual((d["so"], d["hang"], x["hang"], x["vi_tri"]), (13000, 2, 2, [[None, 2], [None, 3]]))

    def test_bang_ngang(self):
        """01 hàng nhiều shop: chỉ cột của đúng shop đang xem có tên trường."""
        with mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi(";Shop A;;Shop B;\nNgày;GMV (RM);Số đơn;GMV (RM);Số đơn\n2026-12-15;100;1;200;2\n2026-12-16;300;3;400;4\n".encode())
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
                "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}],
                "nhom_lap": {"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}],
                             "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]}}]})
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo)
        for shop, truong in (("S1", ["ngay", "gmv", "so_don", None, None]), ("S2", ["ngay", None, None, "gmv", "so_don"])):
            d = self.dong("gmv", ky=T12, shop=shop)["ds"][1]
            x = self.mot(d["dong"])
            self.assertEqual((x["hang"], [o["truong"] for o in x["o"]], [o["giatri"] for o in x["o"]]), (3, truong, ["2026-12-15", "100", "1", "200", "2"]))


class KiemDongTong(_Goi, NenTong):
    def test_tong_thang(self):
        """Tổng tháng, tổng tuần: 01 dòng, về đúng hàng của tệp."""
        lo = self.ghi_(self.thang_(("11/2026", "Shop A", 55000, 61)))
        x = self.dong("doanhthu", ky=T11)
        d, = x["ds"]
        self.assertEqual((d["ngay"], d["so"], d["hang"], d["lonap_id"], x["tong"]), (T11, 5500000, 2, lo, self.solieu(ky=T11)["the"]["doanhthu"]["goc"]))
        y = self.mot(d["dong"])
        self.assertEqual((y["hang"], {o["truong"]: o["giatri"] for o in y["o"]}), (2, {"ngay": "11/2026", "shop": "Shop A", "gmv": "55000", "so_don": "61"}))
        self.c.post(f"/api/congnap/lo/{lo}/loaibo", json={}, headers=H)
        self.mot(d["dong"], 404)


del NenGhi, NenBaoCao, NenTong

if __name__ == "__main__":
    unittest.main()
