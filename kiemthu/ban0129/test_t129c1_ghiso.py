"""T129-C1, B8, B8b: ghi số của tệp vào Kho sạch, nạp lại, loại bỏ lô (QĐ903, QĐ54, QĐ35, QĐ915, QĐ926).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: 01 shop + ngày + chỉ số 01 dòng, không ghi đôi; hỏng giữa chừng 0 dòng đổi; số cũ không còn
thì hỏi; số sửa tay không mất im lặng."""
import json
import sqlite3
import threading
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H
from kiemthu.ban0129.test_t129h2_doctep import NenDoc
from maychu.dulieu import ketnoi
from maychu.hethong import bocuc, congnap, doctep, ghiso, napghi
from maychu.hethong.mohinh import bannhin

COT = {"ngay": ("Ngày", "ngay"), "shop": ("Shop", "chu"), "gmv": ("GMV (RM)", "tien"), "so_don": ("Số đơn", "so"), "giatri_huy": ("Giá trị hủy (RM)", "tien"),
       "qc_gmvmax": ("GMV Max (RM)", "tien"), "qc_cads": ("CADS (RM)", "tien"), "qc_chung": ("Quảng cáo (RM)", "tien")}
BA = ("ngay", "shop", "gmv", "so_don")


class NenGhi(NenDoc):
    def nap_doc(self, *hang, cot=BA, ten="so.csv", nguon="so_quanly", bocuc_cu=False):
        """Tệp giả: hàng = (ngày trong tháng 12 hoặc "tháng-ngày", tên shop, số…) → mã lô, đã đọc xong."""
        ct = {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": nguon, "khoi": [{
            "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
            "cot": [{"cot": "ABCDEFGH"[i], "truong": "qc_gmvmax" if f == "qc_chung" else f, "kieu": COT[f][1]} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for i, f in enumerate(cot)]}]}
        dong = [";".join(COT[f][0] for f in cot), *(";".join("" if v is None else str(v) for v in (f"2026-{h[0]}" if isinstance(h[0], str) else f"2026-12-{h[0]:02d}", *h[1:])) for h in hang)]
        lo = self.lo_moi("\n".join(dong).encode(), ten)
        if bocuc_cu:
            self.doc(lo, ct)
        else:
            with mock.patch.object(bocuc, "tim", return_value=None):
                self.doc(lo, ct)
        return lo

    def goi_api(self, lo, viec, than, c=None):
        return (c or self.c).post(f"/api/congnap/lo/{lo}/{viec}", json=than, headers=H)

    def ghi(self, lo, ma=200, dau=None, **k):
        r = self.goi_api(lo, "ghi", {"dau_xem": dau or self.xem(lo)["dau_xem"], **k})
        self.assertEqual(r.status_code, ma, r.text[:400])
        return r.json() if ma == 200 else r.json()["detail"]

    def tra(self, lo, cau, chon):
        r = self.goi_api(lo, "traloi", {"cau": cau, "chon": chon, "them": None})
        self.assertEqual(r.status_code, 200, r.text[:300])
        return r.json()

    def nap_ghi(self, *hang, **k):
        lo = self.nap_doc(*hang, **k)
        self.ghi(lo)
        return lo

    def dc(self, cau, *ts):
        return self.sql("Dulieu_Chinh", cau, *ts)

    def so(self, *f):
        """Số báo cáo đang tính: {(shop, ngày, chỉ số): số}."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            ds = [c for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con]
        finally:
            cn.close()
        self.assertEqual(len(ds), len({(c.shop, c.ngay, c.truong) for c in ds}), "01 shop, ngày, chỉ số có 02 dòng")
        return {(c.shop, int(c.ngay[-2:]), c.truong): ghiso._hien(c.truong, c.so) for c in ds if not f or c.truong in f}

    def hoi(self, x):
        return [q["id"] for q in x["cau"] if q["traloi"] is None]

    def tt(self, lo):
        return self.dc("SELECT trangthai FROM lonap WHERE id = ?", lo)[0][0]


class KiemGhi(NenGhi):
    # ---- hàng để chờ
    def test_hang_de_cho_khong_keo_hang_dung_theo(self):
        """Hàng có ô lỗi được để chờ: hàng khác cùng shop, cùng ngày vẫn ghi; màn nêu số hàng chờ và ngày có thể thiếu số."""
        lo = self.nap_doc((15, "Shop A", "abc", 1), (15, "Shop A", 200, 2), (16, "Shop A", 50, 1))
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual(q["ma"], "CH12")
        x = self.tra(lo, q["id"], "de_cho")
        self.assertEqual((self.hoi(x), [(y["so"], y["them"]) for y in x["bao"] if y["ma"] == "cho"]), ([], [(1, {"so_ngay": 1, "ngay": [{"shop": "S1", "ten": "Shop A", "ngay": "2026-12-15"}]})]))
        self.assertNotIn("trung", x)
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 20000, ("S1", 16, "gmv"): 5000})
        self.assertEqual(self.dc("SELECT so_dong_loi FROM lonap WHERE id = ?", lo), [(1,)])

    def test_de_cho_ca_hai_hang_trung(self):
        lo = self.nap_doc((15, "Shop A", 100, 1), (15, "Shop A", 200, 2), (16, "Shop A", 50, 1))
        x = self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        self.assertEqual([(y["so"], y["them"]) for y in x["bao"] if y["ma"] == "cho"], [(2, {"so_ngay": 0, "ngay": []})])

    def test_hai_hang_con_lai_trung_nhau_thi_hoi(self):
        lo = self.nap_doc((15, "Shop A", "abc", 1), (15, "Shop A", 200, 2), (15, "Shop A", 300, 3))
        x = self.tra(lo, next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH12"), "de_cho")
        self.assertEqual([(q["ma"], q["so_dong"]) for q in x["cau"] if q["traloi"] is None], [("CH16", 2)])

    def test_cong_hang_trung_thi_dem_mot_dong_moi_ngay(self):
        """QĐ983: 02 hàng cùng shop, cùng ngày cộng lại là 01 dòng số liệu; trước và sau khi ghi như nhau."""
        lo = self.nap_doc(*((n, "Shop A", 100 + i, 1) for i in range(2) for n in (15, 16, 17)))
        x = self.tra(lo, self.hoi(self.xem(lo))[0], "cong")
        self.assertEqual((x["so_dong"], x["so_dong_ghi"]), (6, 3))
        self.assertEqual(self.ghi(lo)["da_ghi"]["so_dong"], 3)

    # ---- ghi
    def test_ghi_dung_so_dung_cho(self):
        lo = self.nap_doc((15, "Shop A", "1250,50", 3), (16, "Shop B", 990, 2))
        x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["duoc_ghi"], x["sosanh"], x["da_ghi"]), ("xem", True, None, None))
        self.assertEqual(self.dc("SELECT count(*) FROM chiso_shop"), [(0,)], "chưa bấm ghi thì 0 số")
        r = self.ghi(lo)
        self.assertEqual((r["trangthai"], r["trung"], r["bao_cao"], r["da_ghi"]["so_dong"], r["da_ghi"]["loaibo_duoc"]), ("da_ghi", False, {"ky": "2026-12", "shop": None, "san": None}, 2, True))
        self.assertEqual(self.so(), {("S1", 15, "gmv"): 125050, ("S1", 15, "so_don"): 3, ("S2", 16, "gmv"): 99000, ("S2", 16, "so_don"): 2})
        self.assertEqual(self.dc("SELECT congty_id, shop_id, ky, nguon, lonap_id, nhan_du, tien_ma, giatri, sotien_quydoi, tygia_id FROM chiso_shop WHERE ma_chiso = 'gmv' ORDER BY ngay LIMIT 1"),
                         [("ct1", "s1", "2026-12", "file", lo, "du", "MYR", None, None, None)])
        self.assertEqual(self.dc("SELECT trangthai, so_dong_doc, so_dong_nhan, so_dong_loi, ky_tu, ky_den, khuon_id IS NOT NULL FROM lonap"), [("xong", 2, 2, 0, "2026-12-15", "2026-12-16", 1)])
        self.assertEqual(napghi.dong_goc("S2", "2026-12-16", "gmv", self.dl), {"lo": lo, "ten": "so.csv", "vi_tri": [[bannhin.TEN_CSV, 3]]})
        goc = dict(self.sql("Hotho", "SELECT id, noidung_json FROM banghigoc"))
        self.assertIn("1250,50", goc[self.dc("SELECT banghigoc_id FROM chiso_shop WHERE ngay = '2026-12-15' LIMIT 1")[0][0]])
        x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["da_ghi"]["so_dong"], self.lo()["ds"][0]["doc"]["trangthai"]), ("da_ghi", 2, "da_ghi"))

    def test_bam_lai_khong_ghi_doi(self):
        lo = self.nap_doc((15, "Shop A", 100, 4))
        dau = self.xem(lo)["dau_xem"]
        self.assertFalse(self.ghi(lo, dau=dau)["trung"])
        id0 = self.dc("SELECT id FROM chiso_shop ORDER BY id")
        self.assertTrue(self.ghi(lo, dau=dau)["trung"])
        self.assertEqual(self.ghi(lo, 409)["loi"], "so_da_doi", "đã ghi, bấm ghi mà không nói ghi lại")
        self.assertFalse(self.ghi(lo, ghi_lai=True)["trung"])
        self.assertEqual(self.dc("SELECT id FROM chiso_shop ORDER BY id"), id0)

    def test_nhieu_nguoi_bam_cung_luc(self):
        a, b = self.nap_doc((15, "Shop A", 100, 4)), self.nap_doc((15, "Shop A", 200, 4), ten="b.csv")
        dau, kq = {x: self.xem(x)["dau_xem"] for x in (a, b)}, []
        ds = [threading.Thread(target=lambda x=x: kq.append((x, self.goi_api(x, "ghi", {"dau_xem": dau[x]})))) for x in (a, b, a, b)]
        [t.start() for t in ds]
        [t.join() for t in ds]
        dat = {x for x, r in kq if r.status_code == 200}
        self.assertEqual((len(dat), sum(r.status_code == 200 and not r.json()["trung"] for _, r in kq), {r.status_code for _, r in kq} <= {200, 409}), (1, 1, True))
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000 if dat == {a} else 20000})

    def test_hong_giua_chung_khong_con_dong_nao(self):
        lo = self.nap_doc((15, "Shop A", 100, 4, 9), cot=(*BA, "qc_gmvmax"))
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("CREATE TRIGGER chan BEFORE INSERT ON quangcao_tieu BEGIN SELECT RAISE(ABORT, 'giả lỗi'); END"))
        with self.assertLogs("maychu.hethong.napghi", "ERROR"):
            self.assertEqual(self.ghi(lo, 503)["loi"], "ghi_loi")
        self.assertEqual((self.so(), self.tt(lo), self.dc("SELECT count(*) FROM chiso_shop")), ({}, "cho_xuly", [(0,)]))
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("DROP TRIGGER chan"))
        self.ghi(lo)
        self.assertEqual(self.so(), {("S1", 15, "gmv"): 10000, ("S1", 15, "so_don"): 4, ("S1", 15, "qc_gmvmax"): 900})

    def test_tu_choi(self):
        lo = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop Lạ", 50, 1))
        self.assertEqual(self.ghi(lo, 409, dau="x")["loi"], "con_cau_hoi")
        for than in ({}, [], {"dau_xem": 5}, {"dau_xem": "x" * 100_000}, {"dau_xem": None, "ghi_lai": "co"}, {"dau_xem": None, "la": 1}):
            self.assertEqual(self.goi_api(lo, "ghi", than).status_code, 422, str(than)[:40])
        self.assertEqual(self.goi_api("khong-co", "ghi", {"dau_xem": None}).status_code, 404)
        lo2 = self.nap_doc((17, "Shop A", 100, 4), ten="c.csv")
        self.gia.tep.clear()
        self.assertEqual((self.ghi(lo2, 409)["loi"], self.so()), ("mat_tep_drive", {}))

    def test_hang_de_cho_khong_ghi_co_viec_cho(self):
        lo = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop Lạ", 50, 1), (17, "Shop Lạ", 60, 1))
        self.tra(lo, "CH8::Shop Lạ", "de_cho")
        self.assertEqual(self.ghi(lo)["da_ghi"]["so_dong"], 1)
        self.assertEqual(self.dc("SELECT so_dong_nhan, so_dong_loi FROM lonap"), [(1, 2)])
        self.assertEqual([(a, json.loads(b)["hang"]) for a, b in self.dc("SELECT loai_loi, dexuat_json FROM cuacho WHERE trangthai = 'moi' ORDER BY dexuat_json")], [("thieu_ma", 3), ("thieu_ma", 4)])
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.dc("SELECT count(*) FROM cuacho"), [(2,)], "ghi lại không thêm việc chờ")

    def test_nho_ten_shop_sau_khi_ghi(self):
        lo = self.nap_doc((15, "Shop A cũ", 100, 4))
        self.tra(lo, "CH8::Shop A cũ", "S1")
        self.assertEqual(self.dc("SELECT count(*) FROM ghep_mangoai"), [(0,)], "chưa ghi số thì chưa nhớ")
        self.ghi(lo)
        self.assertEqual(self.dc("SELECT ma_ngoai, doituong_loai, doituong_id FROM ghep_mangoai"), [("Shop A cũ", "shop", "S1")])
        x = self.xem(self.nap_doc((16, "Shop A cũ", 100, 4), ten="b.csv"))
        self.assertEqual((x["cau"], x["theo_shop"][0]["shop"]), ([], "S1"))

    def test_nho_hong_thi_so_van_du(self):
        lo = self.nap_doc((15, "Shop A", 100, 4))
        with mock.patch.object(bocuc, "luu", side_effect=OSError("giả")), self.assertLogs("maychu.hethong.napghi", "WARNING"):
            self.ghi(lo)
        self.assertEqual((self.so("gmv"), self.tt(lo)), ({("S1", 15, "gmv"): 10000}, "xong"))

    def test_gmv_va_don_o_hai_hang(self):
        """01 hàng chỉ có GMV, 01 hàng chỉ có số đơn: 01 shop, 01 ngày, ghi đủ cả hai (QA, KT-0129-44)."""
        lo = self.nap_doc((15, "Shop A", 100, None), (15, "Shop A", None, 2))
        s, = self.xem(lo)["theo_shop"]
        self.assertEqual((s["gmv"], s["so_don"]), ({"tien": "MYR", "so": 10000}, 2))
        self.ghi(lo)
        self.assertEqual(self.so(), {("S1", 15, "gmv"): 10000, ("S1", 15, "so_don"): 2})
        self.assertEqual(self.dc("SELECT so_dong_nhan FROM lonap"), [(1,)])          # 01 shop 01 ngày là 01 dòng (QĐ983)

    def test_quang_cao_0_khong_de_so_that(self):
        """Cùng ngày, GMV Max 3 ở hàng này, 0 ở hàng kia: ghi 3, dù hàng nào đứng trước (CDA, QĐ35)."""
        for n, (a, b) in ((15, (3, 0)), (16, (0, 3))):
            self.nap_ghi((n, "Shop A", 100, None, a), (n, "Shop A", None, 2, b), cot=(*BA, "qc_gmvmax"), ten=f"{n}.csv")
        self.assertEqual(set(self.so("qc_gmvmax").values()), {300})

    # ---- nạp lại
    def test_so_sanh_moi_doi_giu(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        lo = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 250, 5), (17, "Shop A", 30, 1), ten="b.csv")
        x = self.xem(lo)
        s = x["sosanh"]
        self.assertEqual((s["moi"], s["doi"], s["giu"], s["khong_con"], s["ngoai_khoang"], s["cu_hon"], s["con"], x["cau"]), (1, 1, 1, 0, 0, None, False, []))
        self.assertEqual(s["tong"], [{"cot": "so_don", "tien": None, "truoc": 9, "sau": 10}, {"cot": "gmv", "tien": "MYR", "truoc": 30000, "sau": 38000}]
                         if s["tong"][0]["cot"] == "so_don" else [{"cot": "gmv", "tien": "MYR", "truoc": 30000, "sau": 38000}, {"cot": "so_don", "tien": None, "truoc": 9, "sau": 10}])
        self.assertEqual(s["dong"], [{"shop": "S1", "ten": "Shop A", "ngay": "2026-12-16", "loai": "doi", "cot": "gmv", "tien": "MYR", "truoc": 20000, "sau": 25000}])
        id0 = dict(self.dc("SELECT ngay || ma_chiso, id FROM chiso_shop"))
        self.ghi(lo)
        id1 = dict(self.dc("SELECT ngay || ma_chiso, id FROM chiso_shop"))
        self.assertEqual({k: id1[k] for k in id0}, id0, "sửa tại chỗ, giữ mã dòng")
        self.assertEqual(self.dc("SELECT DISTINCT lonap_id FROM chiso_shop"), [(lo,)])

    def test_xem_tiep_dong_doi(self):
        ds = [(n, s, 100 + n, 4) for n in range(1, 21) for s in ("Shop A", "Shop B")]
        self.nap_ghi(*ds)
        lo = self.nap_doc(*((n, s, g + 1, d + 1) for n, s, g, d in ds), ten="b.csv")
        goi = lambda t: self.c.get(f"/api/congnap/lo/{lo}/sosanh", params={"trang": t})
        with mock.patch.object(ghiso, "DONG_TRANG", 30):
            trang = [goi(t).json() for t in (1, 2, 3, 4)]
            self.assertEqual(self.xem(lo)["sosanh"]["dong"], trang[0]["dong"])
        self.assertEqual([(len(x["dong"]), x["con"]) for x in trang], [(30, True), (30, True), (20, False), (0, False)])
        self.assertEqual(len({(y["shop"], y["ngay"], y["cot"]) for x in trang for y in x["dong"]}), 80)
        self.assertEqual((goi(0).status_code, self.c.get("/api/congnap/lo/khong-co/sosanh").status_code), (422, 404))
        moi = self.lo_moi(b"Ngay;Shop\n1;2\n", "c.csv")
        self.assertEqual(self.c.get(f"/api/congnap/lo/{moi}/sosanh").json(), {"dong": [], "con": False})

    def test_so_doi_sau_luc_xem(self):
        self.nap_ghi((15, "Shop A", 100, 4))
        b, c = self.nap_doc((15, "Shop A", 120, 4), ten="b.csv"), self.nap_doc((15, "Shop A", 130, 4), ten="c.csv")
        dau = self.xem(b)["dau_xem"]
        self.ghi(c)
        r = self.ghi(b, 409, dau=dau)
        self.assertEqual((r["loi"], r["xem"]["sosanh"]["dong"][0]["truoc"], self.so("gmv")), ("so_da_doi", 13000, {("S1", 15, "gmv"): 13000}))
        self.ghi(b)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 12000})

    def test_ngay_khong_con(self):
        """Sửa ngày 16 thành 17 rồi nạp lại: hỏi đúng ngày 16. Bỏ thì hết tính, có lại ở tệp sau thì tính lại đúng 01 lần."""
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5), (18, "Shop A", 300, 5))
        lo = self.nap_doc((15, "Shop A", 100, 4), (17, "Shop A", 200, 5), (18, "Shop A", 300, 5), ten="b.csv")
        x = self.xem(lo)
        q, = x["cau"]
        self.assertEqual((q["id"], q["ma"], [c["ma"] for c in q["chon"]], q["dulieu"]["so_dong_mat"], {y["ngay"] for y in q["dulieu"]["dong"]}, x["duoc_ghi"], x["dau_xem"]),
                         ("CH13::dong_mat", "CH13", ["bo", "giu"], 1, {"2026-12-16"}, False, None))
        self.assertEqual(self.ghi(lo, 409, dau="x")["loi"], "con_cau_hoi")
        self.assertEqual({c["ma"]: c["ketqua"] for c in q["chon"]}, {"bo": [{"tien": "MYR", "so": 60000}], "giu": [{"tien": "MYR", "so": 80000}]})
        a = self.tra(lo, "CH13::dong_mat", "giu")
        b = self.tra(lo, "CH13::dong_mat", "bo")
        self.assertEqual([y["sosanh"]["tong"][0]["sau"] for y in (b, a)], [60000, 80000])          # nút ghi số nào thì bảng so ra đúng số đó
        self.assertEqual((a["sosanh"]["tong"][0]["sau"] != b["sosanh"]["tong"][0]["sau"], a["dau_xem"] != b["dau_xem"], b["duoc_ghi"]), (True, True, True))
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000, ("S1", 17, "gmv"): 20000, ("S1", 18, "gmv"): 30000})
        self.nap_ghi((16, "Shop A", 210, 5), ten="c.csv")
        self.assertEqual(self.so("gmv")["S1", 16, "gmv"], 21000)

    def test_o_nay_trong(self):
        self.nap_ghi((15, "Shop A", 100, 4))
        lo = self.nap_doc((15, "Shop A", None, 5), ten="b.csv")
        q, = self.xem(lo)["cau"]
        self.assertEqual((q["id"], q["dulieu"]["so_o_trong"], q["dulieu"]["so_dong_mat"]), ("CH13::o_trong", 1, 0))
        self.tra(lo, q["id"], "giu")
        self.ghi(lo)
        self.assertEqual(self.so(), {("S1", 15, "gmv"): 10000, ("S1", 15, "so_don"): 5})

    def test_khong_hoi_khi_khac_nguon_hoac_ngoai_khoang(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 100, 4), (17, "Shop A", 100, 4))
        x = self.xem(self.nap_doc((15, "Shop A", 100, 4), (17, "Shop A", 100, 4), ten="b.csv", nguon="tiktok"))
        self.assertEqual((x["cau"], x["sosanh"]["ngoai_khoang"]), ([], 0))
        x = self.xem(self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 100, 4), ten="c.csv"))
        self.assertEqual((x["cau"], x["sosanh"]["ngoai_khoang"], x["sosanh"]["cu_hon"]), ([], 1, {"den_tep": "2026-12-16", "den_truoc": "2026-12-17"}))

    def test_doi_kieu_quang_cao(self):
        """Quảng cáo chưa rõ loại nạp lại thành rõ loại: kiểu cũ rời báo cáo, không cộng cả hai."""
        self.nap_ghi((15, "Shop A", 100, 4, 30), cot=(*BA, "qc_chung"))
        lo = self.nap_doc((15, "Shop A", 100, 4, 20, 10), cot=(*BA, "qc_gmvmax", "qc_cads"), ten="b.csv")
        x = self.xem(lo)
        self.assertEqual((x["cau"], x["sosanh"]["doi"], x["theo_shop"][0]["quangcao"]["so"]), ([], 1, 3000))
        self.ghi(lo)
        self.assertEqual(self.so("qc_gmvmax", "qc_cads", "qc_chung"), {("S1", 15, "qc_gmvmax"): 2000, ("S1", 15, "qc_cads"): 1000})
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 409)

    # ---- sửa tay
    def sua_tay(self, so):
        i, cu = self.dc("SELECT id, sotien_nguyente FROM chiso_shop WHERE ma_chiso = 'gmv'")[0]
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute("UPDATE chiso_shop SET sotien_nguyente = ? WHERE id = ?", (so, i)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES ('d1', 'chiso_shop', ?, 'sotien_nguyente', ?, ?, 'anh', 1)",
            (i, json.dumps({"nguon": cu, "truoc": cu}), json.dumps({"so": so})))))

    def test_giu_so_sua_tay(self):
        self.nap_ghi((15, "Shop A", 100, 4))
        self.sua_tay(15000)
        a = self.nap_doc((15, "Shop A", 100, 5), ten="b.csv")
        x = self.xem(a)
        self.assertEqual((x["theo_shop"][0]["gmv"]["so"], [b["ma"] for b in x["bao"] if b["ma"] == "sua_tay_khac"]), (15000, []))
        self.ghi(a)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dc("SELECT count(*) FROM cuacho")), (15000, [(0,)]), "tệp vẫn là số nguồn cũ: giữ sửa tay")
        b = self.nap_doc((15, "Shop A", 120, 5), ten="c.csv")
        self.assertEqual(next(y["them"]["dong"][0] for y in self.xem(b)["bao"] if y["ma"] == "sua_tay_khac")["tep"], 12000)
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dc("SELECT loai_loi, bang_nguon, dong_nguon_id, trangthai FROM cuacho")), (15000, [("xungdot_sua", "dieuchinh", "d1", "moi")]))
        self.nap_ghi((15, "Shop A", 150, 5), ten="d.csv")
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dc("SELECT con_hieuluc FROM dieuchinh"), self.dc("SELECT trangthai FROM cuacho")), (15000, [(0,)], [("daxuly",)]), "tệp nay bằng số sửa tay")

    def go(self, truong, so, nguon, lo, ma="d1"):
        """Người nạp gõ số cho 01 ô ngày 15 của Shop A."""
        qc = truong.startswith("qc_")
        bang, cot = ("quangcao_tieu", "sotien_nguyente") if qc else ("chiso_shop", "giatri" if truong == "so_don" else "sotien_nguyente")
        (i,), = self.dc(f"SELECT id FROM {bang} WHERE {'ma_chiendich' if qc else 'ma_chiso'} = ? AND ngay = '2026-12-15'", truong)
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute(f"UPDATE {bang} SET {cot} = ? WHERE id = ?", (so, i)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES (?, ?, ?, ?, ?, ?, 'anh', 1)",
            (ma, bang, i, cot, json.dumps({"nguon": nguon, "truoc": nguon}), json.dumps({"so": so, "lonap": lo})))))

    def test_o_trong_da_go_so_thi_giu(self):
        """Ô trống trong tệp, người nạp đã gõ số: tệp sau vẫn trống thì giữ, không hỏi; tệp sau có số khác thì giữ số gõ và báo."""
        a = self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 1, 1))
        self.go("so_don", 1200, None, a)
        b = self.nap_doc((15, "Shop A", 100, None), (16, "Shop A", 2, 1), ten="b.csv")
        self.assertEqual(self.hoi(self.xem(b)), [])
        self.ghi(b)
        self.assertEqual(self.so("so_don"), {("S1", 15, "so_don"): 12, ("S1", 16, "so_don"): 1})
        c = self.nap_doc((15, "Shop A", 100, 9), ten="c.csv")
        self.assertEqual([(y["them"]["dong"][0]["sua_tay"], y["them"]["dong"][0]["tep"]) for y in self.xem(c)["bao"] if y["ma"] == "sua_tay_khac"], [(12, 9)])
        self.ghi(c)
        self.assertEqual(self.so("so_don")["S1", 15, "so_don"], 12)

    def test_so_go_o_chinh_lo_theo_cau_tra_loi(self):
        """Ghi lại chính lô đã gõ số mà câu trả lời nay không còn số gõ: về số của tệp, hết dấu sửa tay."""
        a = self.nap_ghi((15, "Shop A", 100, 4))
        self.go("gmv", 15000, 10000, a)
        self.assertEqual([(d["truoc"], d["sau"]) for d in self.xem(a)["sosanh"]["dong"]], [(15000, 10000)])
        self.ghi(a, ghi_lai=True)
        self.assertEqual((self.so("gmv"), self.dc("SELECT con_hieuluc FROM dieuchinh")), ({("S1", 15, "gmv"): 10000}, [(0,)]))

    def test_sua_tay_quang_cao_roi_tep_doi_kieu(self):
        a = self.nap_ghi((15, "Shop A", 100, 4, 7), cot=(*BA, "qc_gmvmax"))
        self.go("qc_gmvmax", 900, 700, a)
        b = self.nap_doc((15, "Shop A", 100, 4, 14), cot=(*BA, "qc_chung"), ten="b.csv")
        y, = (y for y in self.xem(b)["bao"] if y["ma"] == "sua_tay_khac")
        self.assertEqual((y["so"], [(d["cot"], d["sua_tay"], d["tep"]) for d in y["them"]["dong"]]), (1, [("qc_gmvmax", 900, None)]))
        self.ghi(b)
        self.assertEqual(self.so("qc_gmvmax", "qc_chung"), {("S1", 15, "qc_chung"): 1400})

    # ---- loại bỏ lô
    def test_loai_bo_lo(self):
        a = self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        b = self.nap_ghi((16, "Shop A", 210, 5), (17, "Shop A", 300, 5), ten="b.csv")
        self.assertEqual((self.goi_api(b, "loaibo", {}).json()["detail"]["loi"], self.xem(b)["da_ghi"]["loaibo_duoc"], self.xem(a)["da_ghi"]["loaibo_duoc"]), ("con_lo_khac", False, True))
        self.assertEqual(self.goi_api(a, "loaibo", {}).json(), {"trangthai": "bo"})
        self.assertEqual((self.tt(a), self.so("gmv"), self.goi_api(a, "loaibo", {}).status_code), ("loaibo", {("S1", 16, "gmv"): 21000, ("S1", 17, "gmv"): 30000}, 200))
        self.assertEqual(self.ghi(a, 409, dau="x")["loi"], "da_xong")
        self.assertEqual(self.goi_api(b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(), {})
        c = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        self.assertNotEqual(c, a, "nạp lại tệp của lô đã loại bỏ là lô mới")
        n = self.dc("SELECT count(*) FROM chiso_shop")
        self.ghi(c)
        self.assertEqual((self.so("gmv"), self.dc("SELECT count(*) FROM chiso_shop")), ({("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 20000}, n))

    def test_loai_bo_tra_lai_ngay_da_bo(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5), (18, "Shop A", 300, 5))
        lo = self.nap_doc((19, "Shop B", 1, 1), (17, "Shop A", 200, 5), (15, "Shop A", 100, 4), (18, "Shop A", 300, 5), ten="b.csv")
        self.tra(lo, "CH13::dong_mat", "bo")
        self.ghi(lo)
        self.assertNotIn(("S1", 16, "gmv"), self.so())
        self.assertEqual(self.goi_api(lo, "loaibo", {}).json()["detail"]["loi"], "con_lo_khac")
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            cn.execute("BEGIN IMMEDIATE")
            ghiso.loai_bo(cn, lo, "2026-12-22 21:00:00", self.dl)
            cn.execute("COMMIT")
        finally:
            cn.close()
        self.assertEqual(self.so("gmv"), {("S1", 16, "gmv"): 20000}, "ngày đã bỏ quay lại")

    def test_loai_bo_lo_co_so_sua_tay(self):
        """Hộp hỏi nêu trước số ô sửa tay sẽ mất; số đó đổi trước khi bấm thì hỏi lại. Dòng đã rời báo cáo, lô khác thì không đếm."""
        a = self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        self.assertEqual(self.xem(a)["da_ghi"]["sua_tay"], 0)
        self.sua_tay(15000)
        self.assertEqual(self.xem(a)["da_ghi"]["sua_tay"], 1)
        for than in ({}, {"sua_tay": 2}):
            r = self.goi_api(a, "loaibo", than)
            self.assertEqual((r.status_code, r.json()["detail"], self.tt(a)), (409, {"loi": "so_da_doi", "sua_tay": 1}, "xong"))
        b = self.nap_ghi((15, "Shop A", 100, 4), ten="b.csv")
        self.assertEqual((self.xem(a)["da_ghi"]["sua_tay"], self.xem(b)["da_ghi"]["sua_tay"]), (0, 1), "lô b đang giữ dòng đó")
        self.ghi(a, ghi_lai=True)
        self.assertEqual([self.goi_api(lo, "loaibo", {"sua_tay": n}).json() for lo, n in ((b, 0), (a, 1))], [{"trangthai": "bo"}] * 2)
        self.assertEqual((self.so(), self.dc("SELECT con_hieuluc FROM dieuchinh WHERE id = 'd1'")), ({}, [(0,)]))

    # ---- mở lại lô đã ghi (QĐ926)
    def test_mo_lai_chua_ghi_thi_bao_cao_khong_doi(self):
        """Đổi cột quảng cáo ở lô đã ghi: chưa bấm ghi thì báo cáo như cũ; ghi lại thì chỉ quảng cáo đổi, vẫn 01 lô."""
        lo = self.nap_doc((15, "Shop A", 100, 4, 6, 9), cot=(*BA, "qc_gmvmax", "qc_chung"))
        cau, = self.hoi(self.xem(lo))
        self.assertEqual(cau[:3], "CH2")
        chon = [c["ma"] for c in self.xem(lo)["cau"][0]["chon"] if c["ma"].startswith("cot:")]
        self.tra(lo, cau, chon[0])
        self.ghi(lo)
        dau, x = self.so(), self.xem(lo)
        qc = {v for k, v in dau.items() if k[2] in ghiso.QC}
        self.assertEqual((x["trangthai"], x["nhap"], dau["S1", 15, "gmv"], len(qc), qc < {600, 900}), ("da_ghi", None, 10000, 1, True))
        x = self.tra(lo, cau, chon[1])
        self.assertEqual((x["trangthai"], x["nhap"], x["duoc_ghi"], self.so(), self.tt(lo)), ("da_ghi", "xem", True, dau, "xong"))
        self.assertEqual({d["cot"] for d in x["sosanh"]["dong"]} - set(ghiso.QC), set(), "chỉ quảng cáo đổi")
        self.assertEqual(self.ghi(lo, 409)["loi"], "so_da_doi", "không có `ghi_lai` thì không ghi")
        self.assertEqual(self.so(), dau)
        self.assertFalse(self.ghi(lo, ghi_lai=True)["trung"])
        sau = self.so()
        self.assertEqual({k: v for k, v in sau.items() if k[2] in ghiso.BAN_HANG}, {k: v for k, v in dau.items() if k[2] in ghiso.BAN_HANG})
        self.assertEqual(({v for k, v in sau.items() if k[2] in ghiso.QC}, self.xem(lo)["nhap"], self.dc("SELECT count(*) FROM lonap")), ({600, 900} - qc, None, [(1,)]))

    def test_bo_ban_nhap(self):
        lo = self.nap_doc((15, "Shop A", 100, 4), (15, "Shop A", 30, 1))
        self.tra(lo, "CH16::hang:1", "cong")
        self.ghi(lo)
        x = self.xem(lo)
        n = self.tra(lo, "CH16::hang:1", None)
        self.assertEqual((n["nhap"], n["duoc_ghi"], self.ghi(lo, 409, dau="x", ghi_lai=True)["loi"]), ("hoi", False, "con_cau_hoi"))
        self.tra(lo, "CH16::hang:1", "dau")
        for _ in range(2):
            r = self.goi_api(lo, "bo_nhap", {})
            self.assertEqual((r.status_code, r.json()), (200, x))
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 13000})
        self.tra(lo, "CH16::hang:1", "dau")
        self.assertIsNone(self.tra(lo, "CH16::hang:1", "cong")["nhap"], "trả lời lại như cũ: không còn nháp")

    def test_mo_lai_de_cho_thi_dong_roi_bao_cao(self):
        """Trả lời lại làm 01 ngày không còn được ghi: dòng đó rời báo cáo, gắn đúng lô này; trả lời lại lần nữa thì có lại."""
        lo = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 30, 1), (16, "Shop A", 20, 1))
        self.tra(lo, "CH16::hang:1", "cong")
        self.ghi(lo)
        x = self.tra(lo, "CH16::hang:1", "de_cho")
        self.assertEqual((self.hoi(x), {(d["loai"], d["ngay"], d["cot"], d["truoc"], d["sau"]) for d in x["sosanh"]["dong"]}),
                         ([], {("khong_con", "2026-12-16", "gmv", 5000, None), ("khong_con", "2026-12-16", "so_don", 2, None)}))
        self.assertEqual([(t["truoc"], t["sau"]) for t in x["sosanh"]["tong"] if t["cot"] == "gmv"], [(15000, 10000)])
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000})
        self.assertEqual(self.dc("SELECT DISTINCT json_extract(giatri_moi, '$.lonap') FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1"), [(lo,)])
        self.assertEqual(self.xem(lo)["sosanh"]["dong"], [])
        self.tra(lo, "CH16::hang:1", "cuoi")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.so("gmv"), self.dc("SELECT count(*) FROM chiso_shop WHERE ma_chiso = 'gmv'")), ({("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 2000}, [(2,)]))

    def test_mo_lai_doi_bo_thanh_giu(self):
        """Đã chọn bỏ các dòng cũ không còn trong tệp: mở lại vẫn thấy câu đó, đổi thành giữ thì dòng cũ có lại."""
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 50, 2), (17, "Shop A", 100, 4))
        b = self.nap_doc((15, "Shop A", 100, 4), (17, "Shop A", 100, 4), ten="b.csv")
        self.tra(b, "CH13::dong_mat", "bo")
        self.ghi(b)
        self.assertEqual(len(self.so("gmv")), 2)
        q, = [q for q in self.xem(b)["cau"] if q["ma"] == "CH13"]
        self.assertEqual(q["traloi"]["chon"], "bo")
        x = self.tra(b, "CH13::dong_mat", "giu")
        self.assertEqual((x["nhap"], [(d["loai"], d["ngay"], d["truoc"], d["sau"]) for d in x["sosanh"]["dong"] if d["cot"] == "gmv"]), ("xem", [("doi", "2026-12-16", None, 5000)]))
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 5000, ("S1", 17, "gmv"): 10000})
        self.assertEqual(self.dc("SELECT count(*) FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1"), [(0,)])

    def test_ghi_lai_lo_cu_sau_khi_lo_khac_de(self):
        """Lô a, b cùng ngày, ghi đè nhau: ghi lại lô nào thì ra đúng số lô đó, không báo nhầm là đã ghi; bấm lại vẫn không ghi đôi."""
        a = self.nap_ghi((15, "Shop A", 101, 2), ten="a.csv")
        b = self.nap_ghi((15, "Shop A", 102, 2), ten="b.csv")
        for lo, so in ((a, 10100), (b, 10200), (a, 10100), (b, 10200)):
            dau = self.xem(lo)["dau_xem"]
            self.assertEqual((self.ghi(lo, dau=dau, ghi_lai=True)["trung"], self.so("gmv")), (False, {("S1", 15, "gmv"): so}))
            for lai in (True, False):
                self.assertEqual((self.ghi(lo, dau=dau, ghi_lai=lai)["trung"], self.so("gmv")), (True, {("S1", 15, "gmv"): so}), "mất mạng bấm lại")
        self.assertEqual(self.goi_api(a, "loaibo", {}).status_code, 200, "lô b đang giữ số")

    def test_ghi_lai_lo_cung_so_de_giu_so(self):
        """02 lô cùng số: muốn loại bỏ lô đang giữ thì ghi lại lô kia, lô kia phải nhận giữ số."""
        a, b = self.nap_ghi((15, "Shop A", 100, 2), ten="a.csv"), self.nap_ghi((15, "Shop A", 100, 2), (16, "Shop A", 7, 1), ten="b.csv")
        for giu, kia in ((b, a), (a, b), (b, a)):
            self.assertEqual(self.goi_api(giu, "loaibo", {}).status_code, 409)
            self.assertFalse(self.ghi(kia, ghi_lai=True)["trung"])

    def ten_nho(self):
        return self.dc("SELECT ma_ngoai, doituong_id FROM ghep_mangoai WHERE hieuluc_den IS NULL ORDER BY rowid")

    def test_mo_lai_doi_shop_cua_ten_la(self):
        """Tên lạ đã ghép vào Shop A và đã nhớ: mở lại đổi sang Shop B thì số chuyển hẳn sang Shop B; tệp sau theo câu mới; lô khác đã ghi giữ nguyên."""
        lo = self.nap_doc((15, "Lạ", 100, 4), (16, "Lạ", 70, 3))
        self.tra(lo, "CH8::Lạ", "S1")
        self.ghi(lo)
        khac = self.nap_ghi((10, "Lạ", 5, 1), ten="khac.csv")
        x = self.xem(lo)
        self.assertEqual([(q["id"], q["traloi"]["chon"]) for q in x["cau"]], [("CH8::Lạ", "S1")], "câu đã trả lời vẫn đổi được")
        x = self.tra(lo, "CH8::Lạ", "S2")
        self.assertEqual((self.hoi(x), {(d["shop"], d["ngay"][-2:], d["loai"], d["truoc"], d["sau"]) for d in x["sosanh"]["dong"] if d["cot"] == "gmv"}),
                         ([], {("S1", "15", "khong_con", 10000, None), ("S1", "16", "khong_con", 7000, None)}))
        self.assertEqual([(t["truoc"], t["sau"]) for t in x["sosanh"]["tong"] if t["cot"] == "gmv"], [(17000, 17000)])
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 7000, ("S1", 10, "gmv"): 500}, "chưa ghi")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.so("gmv"), self.ten_nho()), ({("S2", 15, "gmv"): 10000, ("S2", 16, "gmv"): 7000, ("S1", 10, "gmv"): 500}, [("Lạ", "S2")]))
        moi = self.xem(self.nap_doc((20, "Lạ", 1, 1), ten="moi.csv"))
        self.assertEqual((moi["cau"], moi["theo_shop"][0]["shop"]), ([], "S2"))
        self.assertEqual(self.goi_api(khac, "loaibo", {}).status_code, 200)
        x = self.tra(lo, "CH8::Lạ", "de_cho")
        self.assertFalse(x["duoc_ghi"], "không còn dòng nào để ghi")

    def test_mo_lai_lo_khong_hoi_ten_shop(self):
        """Lô b nhận tên lạ theo phần đã nhớ. Lô a đổi tên đó sang shop khác thì lô b vẫn đúng shop đã ghi, và đổi được."""
        a = self.nap_doc((15, "Lạ", 100, 4))
        self.tra(a, "CH8::Lạ", "S1")
        self.ghi(a)
        b = self.nap_doc((20, "Lạ", 50, 1), (21, "Lạ", 60, 1), ten="b.csv")
        dau = self.xem(b)["dau_xem"]
        self.ghi(b, dau=dau)
        x = self.xem(b)
        self.assertEqual([(q["id"], q["traloi"]) for q in x["cau"]], [("CH8::Lạ", {"chon": "S1", "them": None})], "tên lấy từ phần đã nhớ vẫn hiện để đổi được")
        self.tra(a, "CH8::Lạ", "S2")
        self.ghi(a, ghi_lai=True)
        x = self.xem(b)
        self.assertEqual((x["trangthai"], x["nhap"], x["con_ghi"], [s["shop"] for s in x["theo_shop"]], self.so("gmv")), ("da_ghi", None, False, ["S1"], {
            ("S2", 15, "gmv"): 10000, ("S1", 20, "gmv"): 5000, ("S1", 21, "gmv"): 6000}))
        self.assertTrue(self.ghi(b, dau=dau)["trung"])
        self.ghi(b, ghi_lai=True)
        self.assertEqual([s["shop"] for s in self.xem(b)["theo_shop"]], ["S1"])
        x = self.tra(b, "CH8::Lạ", None)
        self.assertEqual((self.hoi(x), x["nhap"]), (["CH8::Lạ"], "hoi"))
        self.assertEqual(([q["traloi"] for q in self.c.post(f"/api/congnap/lo/{b}/bo_nhap", json={}, headers=H).json()["cau"]], self.xem(b)["nhap"]), ([{"chon": "S1", "them": None}], None))
        x = self.tra(b, "CH8::Lạ", "S2")
        self.assertEqual((x["nhap"], [s["shop"] for s in x["theo_shop"]], self.so("gmv")[("S1", 20, "gmv")]), ("xem", ["S2"], 5000))
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S2", 15, "gmv"): 10000, ("S2", 20, "gmv"): 5000, ("S2", 21, "gmv"): 6000})
        self.assertEqual(self.dc("SELECT doituong_id FROM ghep_mangoai WHERE hieuluc_den IS NULL"), [("S2",)])

    def test_doi_ten_da_nho_o_lo_khong_hoi(self):
        """Tên còn nhớ cho shop cũ, người nạp đổi ở chính lô không được hỏi: tệp sau theo lựa chọn mới."""
        a = self.nap_doc((15, "Lạ", 100, 4))
        self.tra(a, "CH8::Lạ", "S1")
        self.ghi(a)
        b = self.nap_ghi((20, "Lạ", 50, 1), ten="b.csv")
        self.tra(b, "CH8::Lạ", "S2")
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.dc("SELECT doituong_id FROM ghep_mangoai WHERE hieuluc_den IS NULL"), [("S2",)])
        self.assertEqual([s["shop"] for s in self.xem(a)["theo_shop"]], ["S1"])

    def test_ngay_trong_neu_tep_khac(self):
        """Lô a ghi đè ngày 15 của tệp trước rồi chuyển sang shop khác: ngày đó trống, màn nêu tệp còn số của ngày đó."""
        dau = self.nap_ghi((15, "Shop A", 50, 1), ten="truoc.csv")
        a = self.nap_doc((15, "Lạ", 100, 4), (16, "Lạ", 70, 4))
        self.tra(a, "CH8::Lạ", "S1")
        self.ghi(a)
        bao = lambda: [(y["so"], y["them"]) for y in self.xem(a)["bao"] if y["ma"] == "ngay_trong"]
        self.assertEqual(bao(), [])
        self.tra(a, "CH8::Lạ", "S2")
        cho = [(1, {"dong": [{"shop": "S1", "ten": "Shop A", "ngay": "2026-12-15", "lo": dau, "tep": "truoc.csv"}]})]
        self.assertEqual(bao(), cho, "nêu trước khi ghi")
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S2", 15, "gmv"): 10000, ("S2", 16, "gmv"): 7000})
        self.ghi(dau, ghi_lai=True)
        self.assertEqual((self.so("gmv")[("S1", 15, "gmv")], bao()), (5000, []))

    def test_mo_lai_de_cho_ten_la(self):
        lo = self.nap_doc((15, "Lạ", 100, 4), (15, "Shop B", 9, 1))
        self.tra(lo, "CH8::Lạ", "S1")
        self.ghi(lo)
        self.tra(lo, "CH8::Lạ", "de_cho")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.so("gmv"), self.ten_nho()), ({("S2", 15, "gmv"): 900}, []), "không rõ là shop nào thì tệp sau phải hỏi")

    def test_ghi_lai_khong_ghi_de_ten_da_nho_sau(self):
        """Ghi lại lô cũ mà không đổi câu tên shop: tên đã nhớ theo lô sau giữ nguyên."""
        a = self.nap_doc((15, "Lạ", 100, 4), (16, "Shop A", 1, 1), (16, "Shop A", 2, 1), ten="a.csv")
        b = self.nap_doc((20, "Lạ", 50, 4), ten="b.csv")
        self.tra(a, "CH8::Lạ", "S1"), self.tra(a, "CH16::hang:1", "dau"), self.tra(b, "CH8::Lạ", "S1")
        self.ghi(a), self.ghi(b)
        self.tra(b, "CH8::Lạ", "S2")
        self.ghi(b, ghi_lai=True)
        self.tra(a, "CH16::hang:1", "cuoi")
        self.ghi(a, ghi_lai=True)
        self.assertEqual((self.so("gmv"), self.ten_nho()), ({("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 200, ("S2", 20, "gmv"): 5000}, [("Lạ", "S2")]))

    def het_dung(self, lo, **k):
        """Như sau khi cập nhật bản: phần đọc đã lưu theo khuôn cũ."""
        for khoa, v in (k or {"goi.ban": 0}).items():
            congnap._giao_dich("Viecnen", self.dl, lambda c: c.execute(f"UPDATE viecnen SET ketqua_json = json_set(ketqua_json, '$.{khoa}', json(?)) WHERE khoa_chongtrung = ?", (json.dumps(v), f"doctep:{lo}")))

    def test_lo_da_ghi_sau_khi_cap_nhat_ban(self):
        lo = self.nap_doc((15, "Lạ", 100, 4), (16, "Lạ", 30, 1), (16, "Lạ", 20, 1))
        self.tra(lo, "CH8::Lạ", "S1"), self.tra(lo, "CH16::hang:1", "cong")
        self.ghi(lo)
        so = self.so()
        self.assertEqual(self.bam(lo).json()["detail"]["loi"], "da_xong", "kết quả đọc còn dùng được")
        self.het_dung(lo)
        x = self.xem(lo)
        self.assertEqual((x["trangthai"], x["doc_lai"], x["nhap"], "theo_shop" in x), ("da_ghi", True, None, False))
        self.assertEqual(self.ghi(lo, 409, dau="x", ghi_lai=True)["loi"], "phai_doc_lai")
        self.goi.clear()
        with self.ai():
            r = self.bam(lo)
        self.assertEqual((r.status_code, r.json(), self.goi), (200, {"trangthai": "da_ghi"}, []), "0 lượt AI")
        x = self.xem(lo)
        self.assertEqual((x["doc_lai"], x["nhap"], self.hoi(x), x["con_ghi"], self.so() == so), (False, None, [], False, True))
        self.tra(lo, "CH16::hang:1", "dau")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000, ("S1", 16, "gmv"): 3000})

    def test_lo_da_ghi_cach_tach_cu_khong_dung_duoc(self):
        """Cách tách cũ cũng hết dùng: đọc lại từ đầu, lô vẫn là đã ghi, số giữ nguyên, câu trả lời cũ còn."""
        lo = self.nap_doc((15, "Lạ", 100, 4), (16, "Shop B", 50, 1))
        self.tra(lo, "CH8::Lạ", "S1")
        self.ghi(lo)
        so = self.so()
        self.het_dung(lo, cach_tach={"khoi": 1}, che=0)
        self.assertEqual(self.doc(lo)["nhap"], None, "bố cục đã nhớ: 0 lượt AI")
        x = self.xem(lo)
        self.assertEqual((self.goi, x["trangthai"], self.tt(lo), self.hoi(x), self.so() == so, x["con_ghi"]), ([], "da_ghi", "xong", [], True, False))
        self.het_dung(lo, che=0, khuon_id=None)
        with mock.patch.object(bocuc, "tim", return_value=None):
            x = self.doc(lo, {"loi": "ai_loi"})
        self.assertEqual((x["trangthai"], x["doc_lai"], x["ly_do"], self.tt(lo), self.so() == so), ("da_ghi", True, "ai_loi", "xong", True))
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)

    def test_mo_lai_hai_nguoi(self):
        """Người thứ hai còn màn cũ: ghi thì 409, số không đổi. Hỏng giữa chừng: số cũ nguyên, bản nháp còn."""
        lo = self.nap_doc((15, "Shop A", 100, 4), (15, "Shop A", 30, 1))
        self.tra(lo, "CH16::hang:1", "cong")
        dau = self.xem(lo)["dau_xem"]
        self.ghi(lo)
        cu = self.xem(lo)["dau_xem"]
        self.tra(lo, "CH16::hang:1", "dau")
        for d in (dau, cu):
            self.assertEqual(self.ghi(lo, 409, dau=d, ghi_lai=True)["loi"], "so_da_doi")
        with mock.patch.object(ghiso, "ghi_kho", side_effect=sqlite3.OperationalError("khoa")):
            self.assertEqual(self.ghi(lo, 503, ghi_lai=True)["loi"], "ghi_loi")
        self.assertEqual((self.so("gmv"), self.xem(lo)["nhap"]), ({("S1", 15, "gmv"): 13000}, "xem"))
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.so("gmv"), {("S1", 15, "gmv"): 10000})
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, 200)
        for viec, than in (("traloi", {"cau": "CH16::hang:1", "chon": "cong", "them": None}), ("bo_nhap", {})):
            r = self.goi_api(lo, viec, than)
            self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "da_xong"))

    def test_mo_lai_quang_cao_khong_lay_nua(self):
        """B thay quảng cáo tách loại của A bằng số chưa rõ loại; mở lại B, để quảng cáo chờ: số của A có lại, không còn số của B."""
        self.nap_ghi((15, "Shop A", 100, 4, 60, 40), cot=(*BA, "qc_gmvmax", "qc_cads"))
        b = self.nap_doc((15, "Shop A", 100, 4, 70), (15, "Shop A", None, None, 50), ten="b.csv", cot=(*BA, "qc_chung"))
        cau, = self.hoi(self.xem(b))
        self.tra(b, cau, "cong")
        self.ghi(b)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_chung"): 12000})
        self.tra(b, cau, "de_cho")
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_gmvmax"): 6000, ("S1", 15, "qc_cads"): 4000})

    def test_mo_lai_khong_lan_hai_kieu_quang_cao(self):
        """Số chưa rõ loại của A đã bị B thay; C ghi tiếp rồi mở lại, để chờ: chỉ còn số của B, số của A không quay lại nằm cạnh (QĐ35)."""
        tach = {"cot": (*BA, "qc_gmvmax", "qc_cads")}
        self.nap_ghi((15, "Shop A", 100, 4, 100), cot=(*BA, "qc_chung"))
        b = self.nap_ghi((15, "Shop A", 100, 4, 80, None), ten="b.csv", **tach)
        c = self.nap_doc((15, "Shop A", 100, 4, None, 20), (15, "Shop A", None, None, None, 5), ten="c.csv", **tach)
        cau, = [i for i in self.hoi(self.xem(c)) if i.startswith("CH16")]
        self.tra(c, cau, "cong")
        for i in self.hoi(self.xem(c)):
            self.tra(c, i, "giu")
        self.ghi(c)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_gmvmax"): 8000, ("S1", 15, "qc_cads"): 2500})
        self.tra(c, cau, "de_cho")
        self.ghi(c, ghi_lai=True)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_gmvmax"): 8000})
        self.assertEqual(self.dc("SELECT DISTINCT json_extract(d.giatri_moi, '$.lonap') FROM dieuchinh d JOIN quangcao_tieu c ON c.id = d.dong_id WHERE c.ma_chiendich = 'qc_chung' AND d.con_hieuluc = 1"), [(b,)])

    # ---- tổng trên màn, loại bỏ lô
    def test_tong_theo_shop_bang_so_se_ghi(self):
        """Tiền lẻ hơn đơn vị nhỏ nhất: Kho sạch làm tròn từng dòng, tổng theo shop trên màn cũng cộng số đã làm tròn (CDA)."""
        lo = self.nap_doc(*((n, "Shop A", "10,0043", 2, "1,0062") for n in range(1, 21)), cot=(*BA, "qc_gmvmax"))
        x = self.xem(lo)
        s, = x["theo_shop"]
        self.ghi(lo)
        kho = self.so()
        self.assertEqual((s["gmv"]["so"], s["quangcao"]["so"], s["gmv_don"]["so"]), (20000, 2020, 500))
        self.assertEqual((sum(v for k, v in kho.items() if k[2] == "gmv"), sum(v for k, v in kho.items() if k[2] == "qc_gmvmax")), (20000, 2020))

    def test_loai_bo_khong_cong_doi_quang_cao(self):
        """A tách loại, B chưa rõ loại, C sửa lại B: loại bỏ B thì quảng cáo đúng bằng số của C, số của A không quay lại cộng thêm (CDA, QĐ35)."""
        tach, chung = {"cot": (*BA, "qc_gmvmax", "qc_cads")}, {"cot": (*BA, "qc_chung")}
        a = self.nap_ghi((15, "Shop A", 100, 4, 60, 40), **tach)
        b = self.nap_ghi((15, "Shop A", 100, 4, 100), ten="b.csv", **chung)
        c = self.nap_ghi((15, "Shop A", 100, 4, 110), ten="c.csv", **chung)
        self.assertEqual(self.goi_api(b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_chung"): 11000})
        self.assertEqual(self.dc("SELECT DISTINCT json_extract(giatri_moi, '$.lonap') FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1"), [(c,)])
        self.ghi(c, ghi_lai=True)
        self.assertEqual(self.goi_api(a, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_chung"): 11000})

    def test_loai_bo_ngay_da_bo_ghi_lai_kieu_khac(self):
        """B bỏ ngày 16 vì không còn trong tệp, C ghi lại ngày 16 bằng kiểu quảng cáo khác: loại bỏ B thì chỉ còn số của C (CDA, QĐ35)."""
        tach, chung = {"cot": (*BA, "qc_gmvmax", "qc_cads")}, {"cot": (*BA, "qc_chung")}
        self.nap_ghi((15, "Shop A", 100, 4, 6, 4), (16, "Shop A", 100, 4, 60, 40), (17, "Shop A", 100, 4, 6, 4), **tach)
        b = self.nap_doc((15, "Shop A", 100, 4, 6, 4), (17, "Shop A", 100, 4, 6, 4), ten="b.csv", **tach)
        self.tra(b, "CH13::dong_mat", "bo")
        self.ghi(b)
        self.nap_ghi((15, "Shop A", 100, 4, 10), (16, "Shop A", 100, 4, 110), (17, "Shop A", 100, 4, 10), ten="c.csv", **chung)
        self.assertEqual(self.goi_api(b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(*ghiso.QC), {("S1", 15, "qc_chung"): 1000, ("S1", 16, "qc_chung"): 11000, ("S1", 17, "qc_chung"): 1000})

    def test_lo_dang_doc_va_quyen(self):
        lo = self.nap_doc((15, "Shop A", 100, 4))
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE lonap SET trangthai = 'dangdoc'"))
        self.assertEqual(self.goi_api(lo, "loaibo", {}).json()["detail"]["loi"], "chua_xong")
        self.assertEqual(self.goi_api(lo, "loaibo", {"la": 1}).status_code, 422)

    # ---- số lệch cỡ so với số cũ
    def test_chon_lai_don_vi(self):
        """Tệp ghi nghìn, số cũ của shop ghi đủ: hỏi; bấm chọn lại thì hỏi loại tiền, đơn vị của đúng shop đó rồi mới tính lại."""
        self.nap_ghi(*((n, "Shop A", 100_000 + n, 10) for n in range(1, 16)))
        lo = self.nap_doc((16, "Shop A", 100, 10), (16, "Shop B", 100, 10), ten="b.csv")
        q, = self.xem(lo)["cau"]
        self.assertEqual((q["id"], [c["ma"] for c in q["chon"]]), ("CH11::S1:co", ["dung", "chon_lai", "de_cho"]))
        x = self.tra(lo, q["id"], "chon_lai")
        self.assertEqual(self.hoi(x), ["CH3::S1:lai", "CH14::S1:lai"])
        self.tra(lo, "CH3::S1:lai", "MYR")
        x = self.tra(lo, "CH14::S1:lai", 1000)
        self.assertEqual((self.hoi(x), {y["shop"]: y["gmv"]["so"] for y in x["theo_shop"]}), ([], {"S1": 10_000_000, "S2": 10_000}))
        y = self.tra(lo, "CH14::S1:lai", 1)
        self.assertEqual([(q["id"], [c["ma"] for c in q["chon"]]) for q in y["cau"] if q["traloi"] is None], [("CH11::S1:co2", ["dung", "de_cho"])], "vẫn lệch thì chỉ còn đúng hoặc để chờ")
        self.tra(lo, "CH14::S1:lai", 1000)
        self.ghi(lo)
        self.assertEqual(self.so("gmv")["S1", 16, "gmv"], 10_000_000)
