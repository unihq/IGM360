"""Bài kiểm 0.11.0 P20 – PD93 (A38 `POST /api/mohinh/thutu`; QĐ706; S6, C8): {thutu: [mã dòng G06]} → {nguon}; chỉ Chủ;
thiếu đầu báo → 403; chưa đăng nhập → 401; tập sai / tách loại / khóa API trước gói → 400; danh sách cũ → 409; đúng →
200 + 01 dòng F04 `mohinh` / `doi_thutu` (cũ → mới). Chữ R17, R18 cột A (TẠM P20-CHU)."""
import unittest

from kiemthu.ban0110.khung_p20 import NenP20
from maychu.hethong.mohinh import dangnhap_goi

H = {"X-IGM360": "1"}
R17 = "Thứ tự vừa đổi ở nơi khác. Đã tải lại thứ tự mới, bạn đổi lại nếu cần."   # R17 cột A, ghép xưng hô mặc định
R18 = "Chưa lưu được: gói luôn dùng trước khóa API."
R22 = "Chưa lưu được: danh sách gửi lên không khớp các nguồn đang dùng. Đã tải lại thứ tự hiện có."   # R22 cột A (TẠM)


class KiemPD93(NenP20):
    def khach(self, vaitro: str | None = "chu"):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        if vaitro:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": vaitro}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def test_pd93_api_thutu(self):
        c = self.khach(None)
        self.assertEqual(c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}).status_code, 403)   # thiếu đầu báo
        self.assertEqual(c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}, headers=H).status_code, 401)
        c = self.khach("nhanvien")
        self.assertEqual(c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}, headers=H).status_code, 403)
        c = self.khach("chu")
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1]}, headers=H)                          # danh sách cũ
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": "cu", "chu": R17}))
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.g1, self.c1]}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (400, {"loi": "tap_sai", "chu": R22}))
        k = self.nguon("khoa_anthropic_01", "khoa_api", 3, "anthropic")
        r = c.post("/api/mohinh/thutu", json={"thutu": [k, self.g1, self.c1]}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (400, {"loi": "goi_sau_khoa", "chu": R18}))
        self.assertEqual(self.f04("doi_thutu"), [])
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1, k]}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([n["id"] for n in r.json()["nguon"]], [self.g1, self.c1, k])
        self.assertEqual(self.f04("doi_thutu"), [("mohinh", "goi_claude_01, goi_chatgpt_01, khoa_anthropic_01 → "
                                                            "goi_chatgpt_01, goi_claude_01, khoa_anthropic_01", self.ng)])

    def test_pd93_cung_khuon_get_mohinh(self):
        """CDA P20-MAYCHU-HOI-KQ (2): A38 trả `nguon` cùng khuôn `GET /mohinh` – có `het_mh`, `tk_nghi_den` (01 chỗ ghép)."""
        c = self.khach("chu")
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}, headers=H)
        self.assertEqual(r.status_code, 200)
        g = c.get("/api/mohinh", headers=H)
        self.assertEqual(g.status_code, 200)
        moi, xem = r.json()["nguon"], g.json()["nguon"]
        self.assertEqual([sorted(x) for x in moi], [sorted(x) for x in xem])
        for x in moi:
            self.assertIn("het_mh", x)
            self.assertIn("tk_nghi_den", x)
        self.assertEqual(moi, xem)

    def test_pd93_dang_nhap_moi_vao_cuoi(self):
        dangnhap_goi.dat_thu_tu([self.g1, self.c1], self.ng)
        dangnhap_goi.ghi_nguon("claude", 2, self.dl)                 # tài khoản mới: sau nguồn cuối (`uutien` lớn nhất + 1)
        c = self.khach("chu")
        r = c.post("/api/mohinh/thutu", json={"thutu": [self.g1, self.c1]}, headers=H)
        self.assertEqual(r.status_code, 409)                         # danh sách cũ (vừa có đăng nhập mới)
        ds = [d["ma"] for d in dangnhap_goi.danh_sach() if d["trangthai"] == "dung"]
        self.assertEqual(ds, ["goi_chatgpt_01", "goi_claude_01", "goi_claude_02"])


if __name__ == "__main__":
    unittest.main()
