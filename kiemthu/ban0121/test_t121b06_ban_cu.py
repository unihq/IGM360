"""Bài kiểm 0.12.1b T121b-06 – Khôi phục: danh sách bản cũ (QĐ817 dòng T121b-06 "Thay bằng bản mới, Khôi phục"; bản vẽ M12
CDO; phiếu CDA BAN-CU: 0 bảng / cột, K7).

Đường gọi thật: `GET /api/nhomtc/{H15}/kho/cu` (bản đã gỡ / đã bị thay từng vào kho, go_luc mới trước, trần 200) và khóa
`so_ban_cu` ở `GET …/kho`. Nhãn "thay" khi có bản khác (đã vào kho) thay cho nó, không thì "go"; `ban_hien` = cuối chuỗi
thay (trùng `kho._ban_hien`). Project người khác → 404, không lộ tên.
"""
from kiemthu.ban0121.test_t121a06_kho import H, NenKho
from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from maychu.dulieu import kho, maso


class KiemBanCu(NenKho):
    def them(self, ten, tt="xong", go=None, thay=None, h15=None):
        h = maso.tao()
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id, go_luc)"
                        " VALUES (?, ?, 'kho', ?, ?, '2026-12-01T08:00:00+07:00', ?, ?)", h, h15 or self.h15, ten, tt, thay, go)
        return h

    def cu(self, h15=None):
        return self.c.get(f"/api/nhomtc/{h15 or self.h15}/kho/cu")

    def so(self):
        return self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["so_ban_cu"]

    def test_chuoi_a_b_c(self):
        a = self.them("A.pdf", go="2026-12-01T09:00:00+07:00")
        b = self.them("B.pdf", go="2026-12-02T09:00:00+07:00", thay=a)
        c = self.them("C.pdf", thay=b)
        r = self.cu()
        self.assertEqual(r.status_code, 200, r.text)
        j = r.json()
        self.assertEqual((j["thumuc"], j["so_ban_cu"]), ("P", 2))
        self.assertEqual(j["tailieu"], [
            {"id": b, "ten": "B.pdf", "duoi": "pdf", "loai": "thay", "ngay": "02/12/2026", "ban_hien": {"id": c, "ten": "C.pdf"}},
            {"id": a, "ten": "A.pdf", "duoi": "pdf", "loai": "thay", "ngay": "01/12/2026", "ban_hien": {"id": c, "ten": "C.pdf"}}])
        for x in j["tailieu"]:
            self.assertEqual(x["ban_hien"]["id"], kho._ban_hien(x["id"], self.dl))      # CDA (3): trùng _ban_hien
        self.assertEqual(self.so(), 2)

    def test_thay_roi_go(self):
        a = self.them("A.xlsx", go="2026-12-01T09:00:00+07:00")
        b = self.them("B.xlsx", go="2026-12-02T09:00:00+07:00", thay=a)
        ds = {x["id"]: (x["loai"], x["ban_hien"]) for x in self.cu().json()["tailieu"]}
        self.assertEqual(ds, {a: ("thay", None), b: ("go", None)})
        self.assertIsNone(kho._ban_hien(a, self.dl))

    def test_ban_moi_chua_vao_kho_khong_tinh_thay(self):                                   # bản mới lỗi / đang đọc
        a = self.them("A.pdf", go="2026-12-01T09:00:00+07:00")
        self.them("A2.pdf", tt="loi", thay=a)
        self.them("A3.pdf", tt="dang", thay=a)
        (x,) = self.cu().json()["tailieu"]
        self.assertEqual((x["id"], x["loai"], x["ban_hien"]), (a, "go", None))

    def test_ban_loi_da_go_khong_vao(self):                                                # chưa từng vào kho
        self.them("Loi.pdf", tt="loi", go="2026-12-01T09:00:00+07:00")
        self.them("DangDung.pdf")
        self.assertEqual(self.cu().json(), {"thumuc": "P", "so_ban_cu": 0, "tailieu": []})
        self.assertEqual(self.so(), 0)

    def test_khong_tra_truong_noi_bo(self):
        self.them("A.pdf", go="2026-12-01T09:00:00+07:00")
        (x,) = self.cu().json()["tailieu"]
        self.assertEqual(set(x), {"id", "ten", "duoi", "loai", "ngay", "ban_hien"})

    def test_tran_200(self):
        for i in range(201):
            self.them(f"T{i:03}.pdf", go=f"2026-12-01T09:{i // 60:02}:{i % 60:02}+07:00")
        j = self.cu().json()
        self.assertEqual((len(j["tailieu"]), j["so_ban_cu"], j["tailieu"][0]["ten"], j["tailieu"][-1]["ten"]), (200, 201, "T200.pdf", "T001.pdf"))
        self.assertEqual(self.so(), 201)

    def test_nguoi_khac_404_khong_lo_ten(self):
        khac = self.project(nguoi=maso.tao())
        self.them("BiMat.pdf", go="2026-12-01T09:00:00+07:00", h15=khac)
        for h15 in (khac, "KHONGCO"):
            r = self.cu(h15)
            self.assertEqual(r.status_code, 404, h15)
            self.assertNotIn("BiMat", r.text)

    def test_tep_drive_mat_van_liet_ke(self):                                              # CDA (5): bấm → 409 mat_tep_drive
        a = self.them("A.pdf", go="2026-12-01T09:00:00+07:00")
        self.assertEqual([x["id"] for x in self.cu().json()["tailieu"]], [a])
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{a}/khoiphuc", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "mat_tep_drive"), r.text)


class KiemDangKhoiPhuc(NenKho):                                         # CDA: đang khôi phục A → A vẫn liệt kê, bấm lần 2 → 409
    def test_bam_lan_02(self):
        from urllib.parse import quote
        r = self.nap("BaoCao.pdf", pdf_mau(["Doanh thu thang mot ban goc"]))
        a = r.json()["tailieu_id"]
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{a}/thay", content=pdf_mau(["Doanh thu thang hai ban moi"]),
                        headers={**H, "x-ten-tep": quote("BaoCao_v2.pdf")})
        kho.cho_nen(30)
        b = r.json()["tailieu_id"]
        dang = maso.tao()                                                                  # bản khôi phục đang đọc, thay bản đang dùng
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id)"
                        " VALUES (?, ?, 'kho', 'BaoCao.pdf', 'dang', '2026-12-03T08:00:00+07:00', ?)", dang, self.h15, b)
        (x,) = self.c.get(f"/api/nhomtc/{self.h15}/kho/cu").json()["tailieu"]
        self.assertEqual((x["id"], x["loai"], x["ban_hien"]), (a, "thay", {"id": b, "ten": "BaoCao_v2.pdf"}))
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{a}/khoiphuc", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_thay"), r.text)
