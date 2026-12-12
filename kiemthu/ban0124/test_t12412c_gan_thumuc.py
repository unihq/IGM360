"""Bài kiểm 0.12.4 T124-12 (c) – gắn cả thư mục bộ não vào thư mục trò chuyện, cách C (CPO chốt HOI-T12412-3; CDA phiếu 24
mục 6.37.50, 06 điều kiện an toàn; QĐ841, QĐ842 bản vẽ M9 "Thư mục · 02 tệp"; QĐ483 chỉ Chủ) + mục Đã học trả `khoa` cho menu
⋯ Sửa · Gỡ (CPO HOI-T12412 (1)). Đường gọi thật, dữ liệu tạm; 0 mạng, 0 CLI.
"""
import os
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import ketnoi, maso, trithuc
from maychu.hethong.mohinh import khungthumuc

H = {"X-IGM360": "1"}


class KiemT12412c(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.c = self.khach("chu")
        self.goc = self.dl / "bonao" / "chung"
        r = self.c.post("/api/nhomtc", json={"ten": "TEST THU MUC"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.tm = r.json()["nhom"]["id"]
        d = self.goc / "Thue"
        (d / "Con").mkdir(parents=True)
        (d / "Hoadon.md").write_text("a", encoding="utf-8")
        (d / "Ke_khai.txt").write_text("b", encoding="utf-8")
        (d / "_an.md").write_text("x", encoding="utf-8")       # tên "_" – vùng cấm, không đếm
        (d / "anh.pdf").write_bytes(b"%PDF")                    # không phải .md / .txt – không đếm
        (d / "Con" / "Sau.md").write_text("c", encoding="utf-8")   # tầng dưới – không đếm vào tầng này
        (self.goc / "sources" / "Goc").mkdir(parents=True, exist_ok=True)
        (self.goc / "_rieng").mkdir()

    def url(self, duoi=""):
        return f"/api/nhomtc/{self.tm}{duoi}"

    def cuoc(self, nhom):
        ma = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, nguoidung_id, trangthai, loai, nhom_id) VALUES (?, ?, 'dung', 'troly', ?)",
                       (ma, self.ng, nhom))
        finally:
            cn.close()
        return ma

    def gan(self, duong, c=None):
        return (c or self.c).post(self.url("/tailieu"), json={"loai": "bonao", "duongdan": duong}, headers=H)

    # (1) chỉ Chủ (QĐ483)
    def test_chi_chu(self):
        r = self.gan("Thue", self.khach("nhanvien"))
        self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}))

    # (2) đường gốc, vùng cấm, ra ngoài, liên kết tượng trưng → 400; (4) "Thue" / "/Thue/" cùng 01 dòng "Thue/"
    def test_duong(self):
        for sai in ("", "/", "//", "sources", "sources/Goc", "_rieng", ".git", "Thue/../..", "../x", "Khong", "Thue\\Con"):
            r = self.gan(sai)
            self.assertEqual((r.status_code, r.json()["detail"]), (400, {"ma": "duong_sai"}), sai)
        try:
            os.symlink(self.goc / "Thue", self.goc / "Lienket", target_is_directory=True)
        except (OSError, NotImplementedError):
            pass
        else:
            self.assertEqual(self.gan("Lienket").status_code, 400)
        r = self.gan("Thue")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["tailieu"]["duongdan"], r.json()["moi"]), ("Thue/", True))
        r2 = self.gan("/Thue/")
        self.assertEqual((r2.json()["tailieu"]["id"], r2.json()["moi"]), (r.json()["tailieu"]["id"], False))
        self.assertEqual(self.gan("Thue/Con").json()["tailieu"]["duongdan"], "Thue/Con/")
        self.assertEqual(self.gan("Thue/Hoadon.md").json()["tailieu"]["duongdan"], "Thue/Hoadon.md")

    # (5) danh sách: thư mục `thumuc`, `so_tep` chỉ đếm tệp đọc được ngay trong thư mục; (3) không còn → con False, khối không nêu
    def test_danhsach_khoi(self):
        self.gan("Thue")
        ds = self.c.get(self.url("/tailieu")).json()["tailieu"]
        self.assertEqual([(x["duongdan"], x["thumuc"], x["so_tep"], x["con"]) for x in ds], [("Thue/", True, 2, True)])
        ma = self.cuoc(self.tm)
        k = khungthumuc.khoi(ma, self.ng, self.dl)
        self.assertIn("- thư mục bộ não: Thue/ (mở bằng công cụ liệt kê tệp bộ não khi cần)", k)
        self.assertNotIn("Hoadon", k)                          # chỉ là 01 dòng, không nạp cây / nội dung vào lượt
        (self.goc / "Thue").rename(self.goc / "Thue2")
        x = self.c.get(self.url("/tailieu")).json()["tailieu"][0]
        self.assertEqual((x["con"], x["so_tep"]), (False, 0))
        self.assertIsNone(khungthumuc.khoi(ma, self.ng, self.dl))

    # (6) gỡ thư mục chỉ điền go_luc – tệp trong bộ não giữ nguyên
    def test_go(self):
        h16 = self.gan("Thue").json()["tailieu"]["id"]
        self.assertEqual(self.c.delete(self.url(f"/tailieu/{h16}"), headers=H).status_code, 200)
        self.assertEqual(self.c.get(self.url("/tailieu")).json()["tailieu"], [])
        self.assertTrue((self.goc / "Thue" / "Hoadon.md").is_file())
        self.assertEqual(self.gan("Thue").json()["moi"], True)

    # Ô Tìm trong Bộ não: gan=1 trả thêm thư mục (thumuc, so_tep), bỏ vùng cấm; tìm thường của cây tệp (M2) không đổi
    def test_tim(self):
        muc = self.c.get("/api/bonao/chung/tep/tim", params={"q": "thue", "kieu": "ten", "gan": 1}).json()["muc"]
        self.assertEqual([(m["duong"], m.get("thumuc"), m.get("so_tep")) for m in muc], [("Thue", True, 2)])
        self.assertEqual(self.c.get("/api/bonao/chung/tep/tim", params={"q": "thue", "kieu": "ten"}).json()["muc"], [])
        muc = self.c.get("/api/bonao/chung/tep/tim", params={"q": "goc", "kieu": "ten", "gan": 1}).json()["muc"]
        self.assertEqual(muc, [])                               # sources/Goc: vùng cấm
        muc = self.c.get("/api/bonao/chung/tep/tim", params={"q": "an", "kieu": "ten", "gan": 1}).json()["muc"]
        self.assertNotIn("Thue/_an.md", [m["duong"] for m in muc])
        self.assertNotIn("Thue/anh.pdf", [m["duong"] for m in muc])
        self.assertEqual(self.khach("nhanvien").get("/api/bonao/chung/tep/tim", params={"q": "thue", "gan": 1}).status_code, 403)

    # Đã học: mỗi mục có `khoa` (menu ⋯ Sửa · Gỡ ẩn với mục đã khóa)
    def test_dahoc_khoa(self):
        r = self.c.post(self.url("/dahoc"), json={"loai": "suthat", "noidung": "Mục thử"}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        ds = self.c.get(self.url("/dahoc")).json()["muc"]
        self.assertEqual([(x["noidung"], x["khoa"]) for x in ds], [("Mục thử", False)])
        self.assertTrue(set(ds[0]) >= {"ma", "loai", "noidung", "nguon", "anh_ghi", "tu", "khoa"})
        self.assertTrue(hasattr(trithuc, "doc_het"))


if __name__ == "__main__":
    unittest.main()
