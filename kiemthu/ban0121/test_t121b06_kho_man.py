"""Bài kiểm 0.12.1b T121b-06 – phần MÁY CHỦ của ngăn kho (QĐ818, QĐ819 K05–K10, K20; CDA phiếu 24 K7).

Đường gọi thật (Drive giả, 0 mạng): `GET /api/nhomtc/{H15}/kho` (danh sách, số trang K07, bản mới của … K10, Drive),
`GET …/kho/tim?q=` (M6), `GET …/kho/{H16}/chu` (M7); project / tài liệu của người khác → 404, không lộ tên.
"""
from unittest import mock

from kiemthu.ban0121.test_t121a06_kho import NenKho
from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from maychu.dulieu import kho, maso
from maychu.ketnoi import drive


class KiemDanhSach(NenKho):
    def ds(self, h15=None):
        return self.c.get(f"/api/nhomtc/{h15 or self.h15}/kho")

    def test_danh_sach_sau_nap(self):
        self.nap("BaoCao.pdf", self.pdf())
        r = self.ds()
        self.assertEqual(r.status_code, 200, r.text)
        j = r.json()
        self.assertEqual((j["thumuc"], j["drive"]), ("P", {"noi": True, "chu": None}))
        (t,) = j["tailieu"]
        md = (self.dl / "bonao" / "chung" / "sources" / self.md()[0]).read_text(encoding="utf-8")
        self.assertEqual((t["ten"], t["duoi"], t["tt"], t["ban_cu"], t["ghichu"]), ("BaoCao.pdf", "pdf", "xong", None, None))
        self.assertEqual(t["so_trang"], md.count("\n## trang ") + md.startswith("## trang "))
        self.assertRegex(t["ngay"], r"^\d{2}/\d{2}/\d{4}$")
        self.assertNotIn("duongdan", t)

    def test_ban_moi_dang_thay_dung_dau(self):
        self.nap("A.pdf", self.pdf())
        self.nap("B.pdf", b"%PDF-1.4 khac" + self.pdf())
        a = self.h16()[0][0]
        moi = maso.tao()
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id)"
                        " VALUES (?, ?, 'kho', 'A_v2.pdf', 'dang', '2000-01-01T00:00:00+07:00', ?)", moi, self.h15, a)
        ds = self.ds().json()["tailieu"]
        self.assertEqual(ds[0]["id"], moi)
        self.assertEqual(ds[0]["ban_cu"], {"id": a, "ten": "A.pdf"})
        self.assertIn(a, [x["id"] for x in ds[1:]])                                         # bản cũ vẫn ở danh sách

    def test_da_go_khong_hien(self):
        self.nap("A.pdf", self.pdf())
        h = self.h16()[0][0]
        self.c.delete(f"/api/nhomtc/{self.h15}/kho/{h}", headers={"X-IGM360": "1"})
        self.assertEqual(self.ds().json()["tailieu"], [])

    def test_drive_chua_noi(self):
        self.noi.return_value = False
        self.assertEqual(self.ds().json()["drive"], {"noi": False, "chu": kho.CHU["can_drive_chu"]})
        j = kho.danh_sach(self.h15, {"nguoidung_id": self.ng, "vaitro": "nhanvien"}, self.dl)
        self.assertEqual(j["drive"]["chu"], kho.CHU["can_drive_khac"])

    def test_dem_trang_excel_word(self):
        p = self.dl / "x.md"
        p.write_text("## trang tính Kho, hàng 1–100\n\na\n\n## trang tính Kho, hàng 101–120\n\nb\n\n## trang tính Thuế, hàng 1–3\n",
                     encoding="utf-8")
        self.assertEqual(kho._dem_trang(p, ".xlsx"), 2)
        self.assertIsNone(kho._dem_trang(p, ".docx"))

    def test_nguoi_khac_404_khong_lo_ten(self):
        self.nap("BiMat.pdf", self.pdf())
        h = self.h16()[0][0]
        khac = self.project(nguoi=maso.tao())
        for u in (f"/api/nhomtc/{khac}/kho", "/api/nhomtc/KHONGCO/kho", f"/api/nhomtc/{khac}/kho/tim?q=Doanh",
                  f"/api/nhomtc/{khac}/kho/{h}/chu", f"/api/nhomtc/{self.h15}/kho/KHONGCO/chu"):
            r = self.c.get(u)
            self.assertEqual(r.status_code, 404, u)
            self.assertNotIn("BiMat", r.text)


class KiemNhoTrang(NenKho):                                             # M19 (CDA; CPO 11/12): không đọc lại bản chữ mỗi lần mở ngăn
    def setUp(self):
        super().setUp()
        kho._TRANG_NHO.clear()

    def test_lan_02_khong_doc_ban_chu(self):
        self.nap("BaoCao.pdf", self.pdf())
        with mock.patch.object(kho, "_dem_trang", wraps=kho._dem_trang) as dem:
            a = self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["tailieu"][0]["so_trang"]
            b = self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["tailieu"][0]["so_trang"]
        self.assertEqual((a, b, dem.call_count), (a, a, 1))
        self.assertIsInstance(a, int)

    def test_ban_chu_doi_thi_dem_lai(self):                               # khôi phục / bóc lại ghi lại bản chữ → cỡ / giờ đổi
        self.nap("BaoCao.pdf", self.pdf())
        a = self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["tailieu"][0]["so_trang"]
        md = self.dl / "bonao" / "chung" / "sources" / self.md()[0]
        md.write_text(md.read_text(encoding="utf-8") + "\n## trang 99\n\nthêm\n", encoding="utf-8")
        b = self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["tailieu"][0]["so_trang"]
        self.assertEqual(b, a + 1)


class KiemAnhQuet(NenKho):                                             # ANH-QUET (QA KB6a; CPO 11/12)
    def mot(self):
        return self.c.get(f"/api/nhomtc/{self.h15}/kho").json()["tailieu"][0]

    def test_mot_trang_quet(self):
        self.nap("HoaDon.pdf", pdf_mau(["Trang mot co du chu de doc duoc.", None, "Trang ba cung co du chu de doc."]))
        t = self.mot()
        self.assertEqual((t["tt"], t["so_trang"], t["trang_quet"], t["so_trang_tong"], t["ghichu"]), ("xong", 2, [2], 3, None))

    def test_toan_anh_quet_dem_0(self):
        self.nap("Scan.pdf", pdf_mau([None, None]))
        t = self.mot()
        self.assertEqual((t["so_trang"], t["trang_quet"], t["so_trang_tong"]), (0, [1, 2], 2))

    def test_ten_tep_khong_gia_duoc(self):
        self.assertEqual(kho._trang_quet("x: trang 9 là ảnh quét, chưa đọc được chữ..pdf: trang 2, 4 là ảnh quét, chưa đọc được chữ."), [2, 4])
        self.assertEqual(kho._trang_quet(None), [])


class KiemTimXem(NenKho):
    def test_tim_trong_project(self):
        self.nap("BaoCao.pdf", self.pdf())
        khac = self.project()
        self.nap("Khac.pdf", b"%PDF-1.4 x" + self.pdf(), h15=khac)
        r = self.c.get(f"/api/nhomtc/{self.h15}/kho/tim", params={"q": "chi phi van chuyen"})
        self.assertEqual(r.status_code, 200, r.text)
        doan = r.json()["doan"]
        self.assertTrue(doan)
        self.assertTrue(all(d["ten"] == "BaoCao.pdf" for d in doan))
        self.assertTrue(any("Chi phi van chuyen" in d["noidung"] for d in doan))
        self.assertTrue(all(d["vitri"].startswith("trang ") for d in doan))
        self.assertEqual(self.c.get(f"/api/nhomtc/{self.h15}/kho/tim", params={"q": "zzzkhongco"}).json(), {"doan": []})

    def test_xem_ban_chu(self):
        self.nap("BaoCao.pdf", self.pdf())
        h = self.h16()[0][0]
        j = self.c.get(f"/api/nhomtc/{self.h15}/kho/{h}/chu").json()
        self.assertEqual((j["id"], j["ten"], j["tt"]), (h, "BaoCao.pdf", "xong"))
        self.assertIn("Doanh thu thang mot", j["chu"])
        self.assertTrue(j["chu"].startswith("## trang "))

    def test_xem_ban_loi_404(self):
        with mock.patch.object(drive, "day_tep_kho", side_effect=OSError("mạng giả")):
            self.nap("Loi.pdf", self.pdf())
        h = self.h16()[0][0]
        self.assertEqual(self.h16()[0][2], "loi")
        self.assertEqual(self.c.get(f"/api/nhomtc/{self.h15}/kho/{h}/chu").status_code, 404)
