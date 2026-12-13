"""Bài kiểm 0.12.6 T126-01 – Bộ mã chung, lớp ghi màn 06 (QĐ38, QĐ41, QĐ43, QĐ48, QĐ108, QĐ142, QĐ863, QĐ864;
phiếu tác động 25 mục 9, 12, 16 – H3–H8, H12, S5, S7, S9, S12, S13; L2, L3, L6 kèm 04 điều kiện "chưa khai loại").

Đường gọi thật qua TestClient; 0 mạng, 0 CLI AI; dữ liệu ở thư mục tạm.
"""
import json
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bomachung, dsmorong, ketnoi, phienban, songuoi

H = {"X-IGM360": "1"}
U = "/api/bomachung"


class NenBMC(NenP7):
    def setUp(self):
        super().setUp()
        self.addCleanup(bomachung._DA_GUI.clear)
        self.c = self.khach("chu")

    def sql(self, cau, *ts, ten="Dulieu_Chinh"):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def c20(self, bang=None):
        if bang:
            return self.sql("SELECT truong, giatri_cu, giatri_moi, nguoi_sua_loai, nguoi_sua_id FROM dieuchinh WHERE bang = ?"
                            " ORDER BY rowid", bang)
        return self.sql("SELECT truong FROM dieuchinh ORDER BY rowid")

    def post(self, duong, body=None, ma=200):
        r = self.c.post(U + duong, json=body or {}, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        return r.json()

    def loi(self, duong, body, ma, khoa):
        r = self.c.post(U + duong, json=body, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        self.assertEqual(r.json()["detail"]["loi"], khoa)
        return r.json()["detail"]

    def sku(self, ten="Nho xanh", loai="hang"):
        return self.post("/sku", {"ten": ten, "loai": loai})


class KiemThemVaSo(NenBMC):
    def test_them_sku_so_tang_dan_mot_c20_mot_f04(self):
        a = self.sku()
        b = self.sku("Táo đỏ")
        self.assertEqual((a["ma"], a["ma_hienthi"], b["ma"]), ("00001", "00001", "00002"))
        self.assertEqual([r[0] for r in self.c20("sku")], ["them", "them"])
        self.assertEqual(len(self.f04("bomachung")), 2)
        ds = self.c.get(U + "/sku").json()
        self.assertEqual(ds["tong"], 2)
        self.assertEqual(self.c.get(U + "/sku", params={"tim": "táo"}).json()["tong"], 1)

    def test_sku_bat_buoc_loai(self):
        """CDA L6 (QĐ48): thêm SKU thiếu loại → 422 sai_truong; loại lạ → 422."""
        self.assertEqual(self.loi("/sku", {"ten": "X"}, 422, "sai_truong")["truong"], "loai")
        self.loi("/sku", {"ten": "X", "loai": "lung_tung"}, 422, "sai_truong")
        self.assertEqual(self.sql("SELECT count(*) FROM sku")[0][0], 0)

    def test_xoa_khong_cap_lai_so(self):
        """S12: số đã xóa không cấp lại."""
        a = self.sku()
        self.post(f"/sku/{a['id']}/xoa")
        self.assertEqual(self.sku("Mới")["ma"], "00002")

    def test_danh_muc_la_va_quyen(self):
        """H3: tên lạ → 404, không ghép tên bảng từ chữ người dùng; S9: không phải Chủ → 403."""
        self.loi("/nguoidung", {"ten": "x"}, 404, "danhmuc_la")
        self.loi("/sku;drop", {"ten": "x"}, 404, "danhmuc_la")
        self.assertEqual(self.c.get(U + "/dieuchinh").status_code, 404)
        c2 = self.khach("nhanvien")
        r = c2.post(U + "/sku", json={"ten": "x", "loai": "hang"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (403, "khong_quyen"))
        self.assertEqual(c2.get(U + "/sku").status_code, 403)

    def test_truong_la_bi_tu_choi(self):
        self.assertEqual(self.loi("/kho", {"ten": "Kho 1", "id": "zzz"}, 422, "sai_truong")["truong"], "id")
        self.loi("/kho", {"ten": "   "}, 422, "sai_truong")

    def test_taikhoan_chi_4_so_cuoi(self):
        """S7 (QĐ39): tên có ≥ 08 chữ số liền → 422 sotk_qua_dai; 4 số cuối khác 04 chữ số → 422."""
        self.loi("/taikhoan", {"ten": "VCB 0123456789", "loai": "nganhang"}, 422, "sotk_qua_dai")
        self.loi("/taikhoan", {"ten": "VCB", "loai": "nganhang", "sotk_4socuoi": "12345"}, 422, "sai_truong")
        kq = self.post("/taikhoan", {"ten": "VCB chi nhánh 1", "loai": "nganhang", "sotk_4socuoi": "6789", "tien_ma": "VND"})
        self.assertEqual(kq["ma"], "001")

    def test_tien_usd_va_nhom_nhansu(self):
        """USD, nhóm `nhansu` có trong danh sách (CPO tự áp theo QĐ122; CDA phiếu 25)."""
        self.post("/congty", {"ten": "Công ty A", "tien_goc": "USD"})
        self.post("/khoanchi", {"ten": "Lương", "nhom": "nhansu"})
        self.loi("/congty", {"ten": "Công ty B", "tien_goc": "SGD"}, 422, "sai_truong")

    def test_bo_sung_danh_sach_may_chu_cu(self):
        """Máy chủ đã chạy bản trước giữ danh sách cũ → `bo_sung` thêm USD, `nhansu`, không mất giá trị cũ."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                for ten in ("ds_tien", "ds_nhom_khoanchi"):
                    d = cn.execute("SELECT id, giatri FROM thongso WHERE ten = ? AND hieuluc_den IS NULL", (ten,)).fetchone()
                    cu = [x for x in json.loads(d[1]) if x not in ("USD", "nhansu")]
                    cn.execute("UPDATE thongso SET giatri = ? WHERE id = ?", (json.dumps(cu), d[0]))
            self.assertNotIn("USD", dsmorong.doc(cn, "ds_tien"))
            dsmorong.bo_sung(cn)
            self.assertEqual(dsmorong.doc(cn, "ds_tien"), ["VND", "MYR", "USD"])
            self.assertIn("nhansu", dsmorong.doc(cn, "ds_nhom_khoanchi"))
            self.assertIn("tonthat", dsmorong.doc(cn, "ds_nhom_khoanchi"))
        finally:
            cn.close()

    def test_nhanvien_tao_nguoi_a18_cung_giao_dich(self):
        """CDA L3 (QĐ108): thêm nhân viên chưa có người → tạo A18 trong cùng giao dịch, `nguoi_id` gắn đúng."""
        truoc = self.sql("SELECT count(*) FROM nguoi")[0][0]
        kq = self.post("/nhanvien", {"ten": "Nguyễn Văn B", "phongban": "kinhdoanh"})
        self.assertEqual(self.sql("SELECT count(*) FROM nguoi")[0][0], truoc + 1)
        nid = self.sql("SELECT nguoi_id FROM nhanvien WHERE id = ?", kq["id"])[0][0]
        self.assertEqual(self.sql("SELECT ten, loai FROM nguoi WHERE id = ?", nid)[0], ("Nguyễn Văn B", "nhanvien"))
        self.loi("/nhanvien", {"ten": "C", "nguoi_id": "khong_co"}, 422, "sai_truong")

    def test_nguoi_sua_c20_la_a18_cua_chu(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                anh = songuoi.them(cn, "Chủ thử", "anh", "thu")["id"]
        finally:
            cn.close()
        self.sku()
        self.assertEqual(self.c20("sku")[0][3:], ("anh", anh))


class KiemSua(NenBMC):
    def test_sua_loi_go_va_da_doi(self):
        a = self.sku()
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"ten": "Nho"}, "phienban": 9}, 409, "da_doi")
        kq = self.post(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"ten": "Nho xanh Úc"}, "phienban": 1})
        self.assertEqual(kq["phienban"], 1)
        self.assertEqual(self.sql("SELECT ten FROM sku WHERE id = ?", a["id"])[0][0], "Nho xanh Úc")
        t = self.c20("sku")[-1]
        self.assertEqual((t[0], json.loads(t[1]), json.loads(t[2])), ("loigo:ten", {"ten": "Nho xanh"}, {"ten": "Nho xanh Úc"}))
        # cột của kiểu "từ ngày" không sửa lỗi gõ được; cột khóa không sửa được
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"donvi": "kg"}, "phienban": 1}, 422, "sai_truong")
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"ma": "9"}, "phienban": 1}, 422, "sai_truong")
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "khac", "thaydoi": {"ten": "x"}, "phienban": 1}, 422, "sai_truong")

    def test_sua_tu_ngay_mo_phien_ban_moi(self):
        a = self.post("/sku", {"ten": "Nho", "loai": "hang", "donvi": "hop", "hieuluc_tu": "2026-01-01"})
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "tungay", "tu_ngay": "2026-01-01", "thaydoi": {"donvi": "kg"}, "phienban": 1},
                 422, "tu_ngay_sai")
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "tungay", "tu_ngay": "01/02/2026", "thaydoi": {"donvi": "kg"}, "phienban": 1},
                 422, "tu_ngay_sai")
        kq = self.post(f"/sku/{a['id']}/sua", {"kieu": "tungay", "tu_ngay": "2026-02-01", "thaydoi": {"donvi": "kg"},
                                               "phienban": 1})
        self.assertEqual(kq["phienban"], 2)
        self.assertEqual(self.sql("SELECT phienban, donvi, hieuluc_tu, hieuluc_den FROM sku ORDER BY phienban"),
                         [(1, "hop", "2026-01-01", "2026-02-01"), (2, "kg", "2026-02-01", None)])
        # sửa trên phiên bản cũ → da_doi
        self.loi(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"ten": "x"}, "phienban": 1}, 409, "da_doi")
        self.assertEqual(self.c20("sku")[-1][0], "tungay:donvi")

    def _sku_chua_loai(self):
        """Dòng SKU cũ chưa khai loại (trước 0.12.6) – ghi qua lớp phiên bản như bản cũ."""
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                return phienban.them(cn, "sku", {"ma": "00007", "ten": "Cũ", "hieuluc_tu": "2026-01-01"})
        finally:
            cn.close()

    def test_l6_dong_cu_chua_loai(self):
        """CDA L6 – 04 điều kiện: (1) sửa cả 02 kiểu bắt chọn loại; ngừng / dùng lại / xóa / hoàn tác không bắt;
        (2) "từ ngày" ghi loại vào phiên bản mới; (4) thiếu loại → 422, có loại → đạt + 01 dòng C20."""
        i = self._sku_chua_loai()
        self.loi(f"/sku/{i}/sua", {"kieu": "loigo", "thaydoi": {"ten": "Cũ 2"}, "phienban": 1}, 422, "sai_truong")
        self.loi(f"/sku/{i}/sua", {"kieu": "tungay", "tu_ngay": "2026-03-01", "thaydoi": {"donvi": "kg"}, "phienban": 1},
                 422, "sai_truong")
        self.assertEqual(self.c20("sku"), [])
        self.post(f"/sku/{i}/sua", {"kieu": "loigo", "thaydoi": {"ten": "Cũ 2", "loai": "combo"}, "phienban": 1})
        self.assertEqual(self.sql("SELECT loai FROM sku WHERE id = ?", i)[0][0], "combo")
        self.assertEqual(len(self.c20("sku")), 1)

    def test_l6_tu_ngay_ghi_loai_vao_phien_ban_moi(self):
        i = self._sku_chua_loai()
        self.post(f"/sku/{i}/sua", {"kieu": "tungay", "tu_ngay": "2026-03-01", "thaydoi": {"loai": "hang"}, "phienban": 1})
        self.assertEqual(self.sql("SELECT phienban, loai FROM sku ORDER BY phienban"), [(1, None), (2, "hang")])

    def test_l6_ngung_dung_xoa_khong_bat_loai(self):
        i = self._sku_chua_loai()
        self.post(f"/sku/{i}/ngung")
        self.post(f"/sku/{i}/dunglai")
        kq = self.post(f"/sku/{i}/xoa")
        self.post("/sku/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]})
        self.assertEqual(self.sql("SELECT loai, ten FROM sku WHERE id = ?", i), [(None, "Cũ")])


class KiemXoaNgungHoanTac(NenBMC):
    def test_da_dung_thi_khong_xoa_han(self):
        """H5: shop đã có tài khoản trỏ tới → 409 da_dung + so_cho_tro; không tự đổi thành Ngừng."""
        s = self.post("/shop", {"ten": "Shop A"})
        self.post("/taikhoan", {"ten": "TK bán", "loai": "banhang", "shop_id": s["id"]})
        d = self.loi(f"/shop/{s['id']}/xoa", {}, 409, "da_dung")
        self.assertGreaterEqual(d["so_cho_tro"], 1)
        self.assertEqual(self.sql("SELECT trangthai FROM shop WHERE id = ?", s["id"])[0][0], "dung")

    def test_cot_loai_k_cung_tinh_la_da_dung(self):
        s = self.post("/shop", {"ten": "Shop B"})
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            cn.execute("INSERT INTO chiphi_chung (id, phanbo_json) VALUES ('c1', ?)", (json.dumps({s["ma"]: 1}),))
        finally:
            cn.close()
        self.loi(f"/shop/{s['id']}/xoa", {}, 409, "da_dung")

    def test_ngung_dung_lai_moi_phien_ban(self):
        a = self.post("/sku", {"ten": "Nho", "loai": "hang", "hieuluc_tu": "2026-01-01"})
        self.post(f"/sku/{a['id']}/sua", {"kieu": "tungay", "tu_ngay": "2026-02-01", "thaydoi": {"donvi": "kg"}, "phienban": 1})
        self.post(f"/sku/{a['id']}/ngung")
        self.assertEqual({r[0] for r in self.sql("SELECT trangthai FROM sku")}, {"ngung"})
        self.assertTrue(self.post(f"/sku/{a['id']}/ngung")["trung"])
        self.assertEqual(self.c.get(U + "/sku", params={"trangthai": "ngung"}).json()["tong"], 1)
        self.post(f"/sku/{a['id']}/dunglai")
        self.assertEqual({r[0] for r in self.sql("SELECT trangthai FROM sku")}, {"dung"})
        self.assertEqual([r[0] for r in self.c20("sku")], ["them", "tungay:donvi", "ngung", "dunglai"])

    def test_hoan_tac_xoa_va_da_hoan_tac(self):
        """H6, S13: hoàn tác xóa trả đúng dòng cũ; hoàn tác lần 2 → 409 da_hoantac."""
        a = self.sku()
        kq = self.post(f"/sku/{a['id']}/xoa")
        self.assertEqual(self.sql("SELECT count(*) FROM sku")[0][0], 0)
        self.assertEqual(self.post(f"/sku/{a['id']}/xoa")["trung"], True)
        self.post("/sku/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]})
        self.assertEqual(self.sql("SELECT id, ma, ten FROM sku"), [(a["id"], "00001", "Nho xanh")])
        self.loi("/sku/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]}, 409, "da_hoantac")
        self.loi("/sku/hoantac", {"dieuchinh_id": "khong_co"}, 404, "khong_co")
        ls = self.c.get(U + f"/sku/{a['id']}/lichsu").json()
        self.assertEqual([d["truong"] for d in ls["ds"]], ["them", "xoa", "hoantac"])

    def test_hoan_tac_xoa_khi_so_da_cap(self):
        a = self.sku()
        kq = self.post(f"/sku/{a['id']}/xoa")
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                phienban.them(cn, "sku", {"ma": "00001", "ten": "Khác", "loai": "hang", "hieuluc_tu": "2026-01-01"})
        finally:
            cn.close()
        self.loi("/sku/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]}, 409, "so_da_cap")

    def test_hoan_tac_sua_loi_go_va_ngung(self):
        a = self.sku()
        s = self.post(f"/sku/{a['id']}/sua", {"kieu": "loigo", "thaydoi": {"ten": "Nho Úc"}, "phienban": 1})
        self.post("/sku/hoantac", {"dieuchinh_id": s["dieuchinh_id"]})
        self.assertEqual(self.sql("SELECT ten FROM sku")[0][0], "Nho xanh")
        n = self.post(f"/sku/{a['id']}/ngung")
        self.post("/sku/hoantac", {"dieuchinh_id": n["dieuchinh_id"]})
        self.assertEqual(self.sql("SELECT trangthai FROM sku")[0][0], "dung")

    def test_khoa_gui_khong_ghi_lan_hai(self):
        """H12: gửi lại cùng `khoa_gui` → trả kết quả cũ kèm trung, không thêm dòng, không thêm F04."""
        a = self.post("/kho", {"ten": "Kho HN", "khoa_gui": "k1"})
        b = self.post("/kho", {"ten": "Kho HN", "khoa_gui": "k1"})
        self.assertEqual((b["id"], b.get("trung")), (a["id"], True))
        self.assertEqual(self.sql("SELECT count(*) FROM kho")[0][0], 1)
        self.assertEqual(len(self.f04("bomachung")), 1)


class KiemGhepVaGiaVon(NenBMC):
    def test_so_kiem_ean13(self):
        self.assertEqual(bomachung.so_kiem_ean13("400638133393"), "1")   # mẫu GS1 4006381333931
        self.assertEqual(bomachung.so_kiem_ean13("200000000001"), "5")   # 2×1 + 1×3 = 5 → 10 − 5

    def test_barcode_tu_sinh_va_trung(self):
        """QĐ41: barcode nội bộ EAN-13 đầu 20, số kiểm đúng; cùng barcode cho SKU khác → 409 barcode_trung (H8)."""
        a, b = self.sku(), self.sku("Táo")
        kq = self.post("/barcode", {"sku_id": a["id"], "tu_sinh": True})
        ma = kq["barcode"]
        self.assertEqual((len(ma), ma[:2], ma[-1]), (13, "20", bomachung.so_kiem_ean13(ma[:12])))
        self.assertEqual(self.post("/barcode", {"sku_id": b["id"], "tu_sinh": True})["barcode"][:12], "200000000002")
        self.loi("/barcode", {"sku_id": b["id"], "barcode": ma}, 409, "barcode_trung")
        self.loi("/barcode", {"sku_id": a["id"], "barcode": "abc"}, 422, "sai_truong")

    def test_bo_ghep_va_hoan_tac(self):
        a = self.sku()
        g = self.post("/barcode", {"sku_id": a["id"], "barcode": "8934567890123", "hieuluc_tu": "2026-01-01"})
        kq = self.post(f"/barcode/{g['id']}/boghep", {"den_ngay": "2026-06-01"})
        self.assertEqual(self.sql("SELECT hieuluc_den FROM barcode")[0][0], "2026-06-01")
        self.assertTrue(self.post(f"/barcode/{g['id']}/boghep", {"den_ngay": "2026-06-01"})["trung"])
        self.post("/barcode/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]})
        self.assertIsNone(self.sql("SELECT hieuluc_den FROM barcode")[0][0])
        self.loi(f"/sku/{a['id']}/boghep", {}, 422, "sai_truong")

    def test_combo_khong_chua_combo(self):
        c1 = self.sku("Combo 1", "combo")
        c2 = self.sku("Combo 2", "combo")
        h = self.sku("Nho")
        self.post("/combo", {"combo_id": c1["id"], "sku_id": h["id"], "so_chiec": 2})
        self.loi("/combo", {"combo_id": c1["id"], "sku_id": c2["id"], "so_chiec": 1}, 422, "sai_truong")
        self.loi("/combo", {"combo_id": h["id"], "sku_id": c1["id"], "so_chiec": 1}, 422, "sai_truong")
        self.loi("/combo", {"combo_id": c1["id"], "sku_id": h["id"], "so_chiec": 0}, 422, "sai_truong")
        self.loi("/combo", {"combo_id": c1["id"], "sku_id": h["id"], "so_chiec": 3}, 409, "chong_lan_hieuluc")

    def test_ghep_ma_ngoai(self):
        s = self.post("/shop", {"ten": "Shop A"})
        h = self.sku()
        self.post("/mangoai", {"nguon": "tiktokshop", "shop_id": s["id"], "ma_ngoai": "TT-1", "doituong_loai": "sku",
                               "doituong_id": h["id"]})
        self.loi("/mangoai", {"nguon": "tiktokshop", "shop_id": s["id"], "ma_ngoai": "TT-1", "doituong_loai": "sku",
                              "doituong_id": h["id"]}, 409, "chong_lan_hieuluc")
        self.loi(f"/sku/{h['id']}/xoa", {}, 409, "da_dung")   # A10 `doituong_id` trỏ SKU → đã dùng

    def test_ma_ngoai_chua_ghep_dem_va_loc(self):
        """QĐ873 (2): ô số + lọc "Chưa ghép" – cặp (nguồn, shop, mã ngoài) không còn dòng hiệu lực có đối tượng."""
        s = self.post("/shop", {"ten": "Shop A"})
        h = self.sku()
        g = self.post("/mangoai", {"nguon": "shopee", "shop_id": s["id"], "ma_ngoai": "SP-9", "doituong_loai": "sku",
                                   "doituong_id": h["id"], "hieuluc_tu": "2026-01-01"})
        kq = self.c.get(U + "/mangoai").json()
        self.assertEqual((kq["tong"], kq["chua_ghep"]), (1, 0))
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": "2026-02-01"})
        kq = self.c.get(U + "/mangoai").json()
        self.assertEqual(kq["chua_ghep"], 1)
        loc = self.c.get(U + "/mangoai", params={"trangthai": "chuaghep"}).json()
        self.assertEqual([d["ma_ngoai"] for d in loc["ds"]], ["SP-9"])
        self.post("/mangoai", {"nguon": "shopee", "shop_id": s["id"], "ma_ngoai": "SP-9", "doituong_loai": "sku",
                               "doituong_id": h["id"], "hieuluc_tu": "2026-03-01"})   # ghép lại
        self.assertEqual(self.c.get(U + "/mangoai").json()["chua_ghep"], 0)
        self.assertNotIn("chua_ghep", self.c.get(U + "/sku").json())

    def test_gia_von_tam_theo_sku(self):
        """CDA L2 (QĐ43): đổi giá = dòng mới từ ngày, dòng trước đóng; không xóa hẳn."""
        h = self.sku()
        a = self.post("/giavon_tam", {"sku_id": h["id"], "gia_chiec": 12000, "tien_ma": "VND", "hieuluc_tu": "2026-01-01"})
        self.loi("/giavon_tam", {"sku_id": h["id"], "gia_chiec": 13000, "hieuluc_tu": "2026-01-01"}, 422, "tu_ngay_sai")
        self.post("/giavon_tam", {"sku_id": h["id"], "gia_chiec": 13000, "tien_ma": "VND", "hieuluc_tu": "2026-02-01"})
        self.assertEqual(self.sql("SELECT gia_chiec, loai_gia, hieuluc_tu, hieuluc_den FROM giavon_chiec ORDER BY hieuluc_tu"),
                         [(12000, "tam", "2026-01-01", "2026-02-01"), (13000, "tam", "2026-02-01", None)])
        self.loi(f"/giavon_tam/{a['id']}/xoa", {}, 422, "khong_xoa")
        self.loi("/giavon_tam", {"sku_id": h["id"], "gia_chiec": -1}, 422, "sai_truong")
        self.assertEqual([r[0] for r in self.c20("giavon_chiec")], ["giavon", "giavon"])


class KiemPhienBanSua(NenBMC):
    def test_sua_co_c20_moi_ghi(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            with phienban.giao_dich(cn):
                i = phienban.them(cn, "kho", {"ma": "01", "ten": "K", "hieuluc_tu": "2026-01-01"})
                self.assertIsNone(phienban.sua(cn, "kho", i, {"trangthai": "ngung"}))
                c = phienban.sua(cn, "kho", i, {"trangthai": "dung"}, {"truong": "dunglai", "nguoi_loai": "anh"})
        finally:
            cn.close()
        self.assertEqual(self.sql("SELECT id, truong, giatri_cu, giatri_moi FROM dieuchinh"),
                         [(c, "dunglai", '{"trangthai": "ngung"}', '{"trangthai": "dung"}')])


class KiemSoatCDA(NenBMC):
    """CDA SOAT-T126-01 (03 điểm CHƯA ĐẠT): khóa bền A10 (QĐ142), chỗ trỏ rỗng (QĐ864 S5), chỗ trỏ khác tệp Viecnen (QĐ864 S11)."""

    def test_a10_luu_ma_ben_qua_doi_tu_ngay(self):
        s = self.post("/shop", {"ten": "Shop A"})
        h = self.post("/sku", {"ten": "Nho xanh", "loai": "hang", "hieuluc_tu": "2026-01-01"})
        self.post("/mangoai", {"nguon": "tiktokshop", "shop_id": s["id"], "ma_ngoai": "TT-7", "doituong_loai": "sku",
                               "doituong_id": h["id"], "hieuluc_tu": "2026-01-01"})
        self.assertEqual(self.sql("SELECT doituong_id FROM ghep_mangoai")[0][0], h["ma"])   # nhận id → lưu ma
        self.post(f"/sku/{h['id']}/sua", {"kieu": "tungay", "thaydoi": {"donvi": "kg"}, "phienban": 1, "tu_ngay": "2026-02-01"})
        self.assertEqual(self.sql("SELECT count(*) FROM sku WHERE ma = ?", h["ma"])[0][0], 2)
        self.assertEqual(self.sql("SELECT doituong_id FROM ghep_mangoai")[0][0], h["ma"])   # vẫn trỏ mã sau khi có bản 02
        self.post("/mangoai", {"nguon": "tiktokshop", "shop_id": s["id"], "ma_ngoai": "TT-8", "doituong_loai": "sku",
                               "doituong_id": h["ma"]})   # nhận thẳng ma
        self.loi(f"/sku/{h['id']}/xoa", {}, 409, "da_dung")

    def test_a10_tu_choi_cho_tro_rong(self):
        s = self.post("/shop", {"ten": "Shop A"})
        for loai in ("sku", "combo", "shop", "kho", "taikhoan", "nguoi"):
            d = self.loi("/mangoai", {"nguon": "tiktokshop", "shop_id": s["id"], "ma_ngoai": "X-" + loai, "doituong_loai": loai,
                                      "doituong_id": "KHONG_CO_DONG_NAY"}, 422, "sai_truong")
            self.assertEqual(d["truong"], "doituong_id", loai)
        self.assertEqual(self.sql("SELECT count(*) FROM ghep_mangoai")[0][0], 0)

    def test_xoa_han_dem_cho_tro_viecnen(self):
        s, k, l = self.post("/shop", {"ten": "Shop A"}), self.post("/kenh", {"ten": "Kênh A"}), self.post("/lydo_shopchet", {"ten": "Khóa"})
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("INSERT INTO bn_suviec (id, luc, loai, shop_id, kenh_id) VALUES ('sv1', '2026-01-01T00:00:00+07:00', 'sua', ?, ?)",
                       (s["id"], k["id"]))
            cn.execute("INSERT INTO baihoc (id, lydo_shopchet_id) VALUES ('bh1', ?)", (l["id"],))
            cn.commit()
        finally:
            cn.close()
        self.loi(f"/shop/{s['id']}/xoa", {}, 409, "da_dung")
        self.loi(f"/kenh/{k['id']}/xoa", {}, 409, "da_dung")
        self.loi(f"/lydo_shopchet/{l['id']}/xoa", {}, 409, "da_dung")


if __name__ == "__main__":
    unittest.main()


class KiemTongHopT12602(NenBMC):
    """0.12.6 T126-02: GET /api/bomachung – số cột trái, 03 ô số; danh sách ghép kèm mã + tên, không cần đọc `id`."""

    def test_tong_hop_va_ten_kem(self):
        s = self.post("/shop", {"ten": "Shop A"})
        h = self.sku()
        cb = self.post("/sku", {"ten": "Combo 02 áo", "loai": "combo", "hieuluc_tu": "2026-01-01"})
        kq = self.c.get("/api/bomachung", headers=H).json()
        self.assertEqual((kq["sku_dung"], kq["sku_tong"], kq["so"]["sku"], kq["so"]["shop"]), (2, 2, 2, 1))
        self.assertEqual([x["ma"] for x in kq["combo_thieu"]], [cb["ma"]])
        self.assertTrue(kq["duoc_sua"])
        self.assertIn("USD", kq["ds"]["ds_tien"])
        self.assertNotIn("file_*", kq["ds"]["ds_nguon_mangoai"])
        self.post("/combo", {"combo_id": cb["id"], "sku_id": h["id"], "so_chiec": 2, "hieuluc_tu": "2026-01-01"})
        self.post("/mangoai", {"nguon": "shopee", "shop_id": s["id"], "ma_ngoai": "SP-1", "doituong_loai": "sku",
                               "doituong_id": h["id"], "hieuluc_tu": "2026-01-01"})
        kq = self.c.get("/api/bomachung", headers=H).json()
        self.assertEqual((kq["combo_thieu"], kq["so"]["combo"], kq["so"]["mangoai"], kq["chua_ghep"]), ([], 1, 1, 0))
        g = self.c.get(U + "/mangoai").json()["ds"][0]
        self.assertEqual((g["doituong_ma"], g["shop_ten"]), (h["ma"], "Shop A"))
        c = self.c.get(U + "/combo").json()["ds"][0]
        self.assertEqual((c["combo_ma"], c["sku_ma"]), (cb["ma"], h["ma"]))
        self.assertEqual(self.c.get(U + "/mangoai", params={"tim": h["ma"]}).json()["tong"], 1)

    def test_chi_xem_khong_sua(self):
        with mock.patch("maychu.web.api.quyen.duoc_phep", side_effect=lambda p, l, m, t: t == "xem"):
            kq = self.c.get("/api/bomachung", headers=H)
        self.assertEqual(kq.status_code, 200)
        self.assertFalse(kq.json()["duoc_sua"])
