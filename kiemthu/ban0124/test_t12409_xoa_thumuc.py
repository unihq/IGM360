"""Bài kiểm 0.12.4 T124-09 (phần máy chủ) – xóa thư mục trò chuyện = gỡ cả kho rồi xóa (QĐ835 "A. Gỡ kho"; QĐ504, QĐ507;
CDA phiếu 24 mục 6.37.3 điều kiện (a)–(f)). Đường gọi thật `POST /api/nhomtc/{H15}/xoa` (Drive giả, 0 mạng, 0 CLI).
"""
import unittest
from unittest import mock

from kiemthu.ban0121.test_t121a06_kho import H, NenKho, pdf_mau
from maychu.dulieu import bonao, kho, ketnoi, maso, muigio, trithuc
from maychu.hethong.mohinh import congai

NGAY = muigio.hom_nay()


class KiemT12409(NenKho):
    def nap_xong(self, ten="BaoCao.pdf", h15=None):
        return self.nap(ten, pdf_mau(["Doanh thu thang mot " + ten, None, "Chi phi"]), h15=h15).json()["tailieu_id"]

    def xoa(self, h15=None):
        return self.c.post(f"/api/nhomtc/{h15 or self.h15}/xoa", headers=H)

    def them(self, nd, *h16):
        nguon = " ".join(f"[[sources/{self.h15}/{h}.md]]" for h in h16)
        return trithuc.them("chung", {"loai": "trithuc", "noidung": nd, "nguon": nguon, "dotin": 2}, NGAY, self.dl)["ma_moi"][0]

    def muc(self, ma):
        return next(m for m in trithuc.doc_het("chung", self.dl) if m.ma == ma)

    def log(self):
        return self.git("-C", "chung", "log", "--format=%s").splitlines()

    def h15_tt(self, h15=None):
        return self.sql("Bot", "SELECT trangthai FROM nhom_trochuyen WHERE id = ?", h15 or self.h15)[0][0]

    def go_luc(self, *h16):
        return [self.sql("Bot", "SELECT go_luc FROM tailieu_gan WHERE id = ?", h)[0][0] for h in h16]

    def cuoc(self):
        ma = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, nguoidung_id, nhom_id, trangthai) VALUES (?, ?, ?, 'dung')", (ma, self.ng, self.h15))
        finally:
            cn.close()
        return ma

    # (a) (c): 02 tài liệu → 01 commit kho: + 01 commit hoc:, bản chữ hết, go_luc, H15 daxoa, cuộc ra ngoài, Drive giữ, 0 AI
    def test_go_ca_kho(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        chi = self.them("Chỉ từ thư mục này", a, b)
        khong = self.them("Không nguồn tài liệu")
        c = self.cuoc()
        truoc = self.log()
        b02 = self.sql("Bot", "SELECT COUNT(*) FROM tailieu_gan WHERE filegoc_id IS NOT NULL AND id IN (?, ?)", a, b)[0][0]
        with mock.patch.object(congai, "goi", side_effect=AssertionError("không được gọi AI")):
            r = self.xoa()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["so_cuoc"], r.json()["so_tailieu"], r.json()["chua_go"]), (1, 2, 0))
        moi = self.log()[:len(self.log()) - len(truoc)]
        self.assertEqual(moi, [f"hoc: hết hiệu lực – nguồn đã gỡ (thư mục {self.h15})", f"kho: gỡ thư mục {self.h15}"])
        self.assertEqual(self.md(), [])
        self.assertTrue(all(self.go_luc(a, b)))
        self.assertEqual(self.h15_tt(), "daxoa")
        self.assertIsNone(self.sql("Bot", "SELECT nhom_id FROM hoithoai WHERE id = ?", c)[0][0])
        self.assertIsNotNone(self.muc(chi).den)
        self.assertIsNone(self.muc(khong).den)
        self.assertEqual(b02, 2)
        self.assertEqual(self.sql("Bot", "SELECT COUNT(*) FROM tailieu_gan WHERE filegoc_id IS NOT NULL AND id IN (?, ?)", a, b)[0][0], 2)
        self.assertEqual(self.xoa().status_code, 404)                          # (f) đã xóa → 404 như cũ

    # M6 (QĐ835, chữ T6-04…T6-06): GET /xoa đếm trước, chỉ đọc; số mục tri thức = đúng số POST /xoa đóng
    def test_dem_truoc(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        khac = self.project()
        x = self.nap_xong("X.pdf", h15=khac)
        chi = self.them("Chỉ từ thư mục này", a, b)
        self.them("Không nguồn tài liệu")
        nua = trithuc.them("chung", {"loai": "trithuc", "noidung": "Một nguồn ở thư mục khác",
                                     "nguon": f"[[sources/{self.h15}/{a}.md]] [[sources/{khac}/{x}.md]]", "dotin": 2}, NGAY, self.dl)["ma_moi"][0]
        self.cuoc(), self.cuoc()
        truoc = self.log()
        r = self.c.get(f"/api/nhomtc/{self.h15}/xoa", headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"so_cuoc": 2, "so_tailieu": 2, "so_trithuc": 1})
        self.assertEqual(self.log(), truoc)                                     # chỉ đọc: 0 commit
        self.assertEqual(self.h15_tt(), "dung")
        self.assertEqual(self.go_luc(a, b), [None, None])
        self.assertEqual(self.xoa().status_code, 200)
        self.assertIsNotNone(self.muc(chi).den)
        self.assertIsNone(self.muc(nua).den)
        self.assertEqual(self.c.get(f"/api/nhomtc/{self.h15}/xoa", headers=H).status_code, 404)   # đã xóa
        rong = self.project()
        self.assertEqual(self.c.get(f"/api/nhomtc/{rong}/xoa", headers=H).json(), {"so_cuoc": 0, "so_tailieu": 0, "so_trithuc": 0})
        self.assertEqual(self.c.get(f"/api/nhomtc/{self.project(nguoi=maso.tao())}/xoa", headers=H).status_code, 404)

    # thư mục không có tài liệu kho → xóa như cũ, 0 commit
    def test_doi_icon_giu_ten(self):   # QĐ851 + CPO 12/12 (CDA 6.37.48): Đổi icon chỉ gửi icon, không ghi đè tên vừa đổi ở thẻ khác
        dg = lambda body, h15=None: self.c.post(f"/api/nhomtc/{h15 or self.h15}/ten", json=body, headers=H)
        self.assertEqual(dg({"ten": "Tên đổi ở thẻ khác"}).status_code, 200)
        r = dg({"icon": "store"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["nhom"]["ten"], r.json()["nhom"]["icon"]), ("Tên đổi ở thẻ khác", "store"))
        self.assertEqual(self.sql("Bot", "SELECT ten, icon FROM nhom_trochuyen WHERE id = ?", self.h15)[0], ("Tên đổi ở thẻ khác", "store"))
        self.assertEqual(dg({"icon": "folder"}).json()["nhom"]["icon"], "folder")                     # Bỏ icon
        self.assertEqual(dg({}).status_code, 400)                                                      # không tên, không icon
        self.assertEqual(dg({"icon": "Sai!"}).status_code, 400)
        self.assertEqual(dg({"ten": "  "}).status_code, 400)
        self.assertEqual(dg({"icon": "store"}, self.project(nguoi=maso.tao())).status_code, 404)        # thư mục người khác
        self.assertEqual(self.sql("Bot", "SELECT ten FROM nhom_trochuyen WHERE id = ?", self.h15)[0][0], "Tên đổi ở thẻ khác")

    def test_thumuc_rong(self):
        truoc = self.log()
        r = self.xoa()
        self.assertEqual((r.status_code, r.json()["so_tailieu"]), (200, 0))
        self.assertEqual(self.log(), truoc)
        self.assertEqual(self.h15_tt(), "daxoa")

    # (b): tài liệu đang đọc → 409 dang_boc, chưa đổi gì
    def test_dang_boc(self):
        a = self.nap_xong("A.pdf")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc, mota) VALUES (?, ?, 'kho', 'dang', ?, 'C.pdf')",
                       (maso.tao(), self.h15, muigio.gio_luu()))
        finally:
            cn.close()
        truoc = self.log()
        r = self.xoa()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["detail"]["ma"], "dang_boc")
        self.assertEqual(self.h15_tt(), "dung")
        self.assertEqual(self.log(), truoc)
        self.assertEqual(self.go_luc(a), [None])

    # (f): thư mục của người khác → 404, không đổi
    def test_nguoi_khac(self):
        khac = self.project(nguoi=maso.tao())
        self.assertEqual(self.xoa(khac).status_code, 404)
        self.assertEqual(self.h15_tt(khac), "dung")

    # (d): commit kho lỗi → H15 vẫn daxoa, F04 lỗi ghi tài liệu chưa gỡ; khởi động sau gỡ bù (01 commit kho: + hoc:)
    def test_loi_giua_chung_go_bu(self):
        a = self.nap_xong("A.pdf")
        chi = self.them("Chỉ từ A", a)
        ghi = []
        that = kho._f04
        with mock.patch.object(bonao, "xoa_nhieu_va_commit", side_effect=bonao.LoiGhi("git commit lỗi")), \
                mock.patch.object(kho, "_f04", side_effect=lambda *x, **k: (ghi.append((x, k)), that(*x, **k))):
            r = self.xoa()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["chua_go"], 1)
        self.assertEqual(self.h15_tt(), "daxoa")
        self.assertEqual(self.go_luc(a), [None])
        self.assertTrue(any(k.get("ketqua") == "loi" and a in x[1] for x, k in ghi))
        self.assertEqual(kho.go_bu(self.dl), 1)
        self.assertEqual(self.md(), [])
        self.assertTrue(all(self.go_luc(a)))
        self.assertIsNotNone(self.muc(chi).den)
        self.assertIn(f"kho: gỡ thư mục {self.h15}", self.log())

    # CDA SOAT-0124 (2) điểm 1: tài liệu mới vào giữa lần đọc đầu và lúc lấy khóa → lấy khóa theo danh sách mới, gỡ đủ
    def test_danh_sach_doi(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        self.sql_ghi("UPDATE tailieu_gan SET go_luc = 'x' WHERE id = ?", b)      # lần đọc đầu không thấy B
        khoa, that = [], kho._khoa_h16

        def boc(h):
            if not khoa:
                self.sql_ghi("UPDATE tailieu_gan SET go_luc = NULL WHERE id = ?", b)
            khoa.append(h)
            return that(h)
        with mock.patch.object(kho, "_khoa_h16", side_effect=boc):
            r = self.xoa()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["so_tailieu"], r.json()["chua_go"]), (2, 0))
        self.assertIn(b, khoa)
        self.assertTrue(all(self.go_luc(a, b)))
        self.assertEqual(self.md(), [])

    # CDA SOAT-0124 (2) điểm 2: gỡ bù lỗi ở 01 thư mục không ném ra ngoài (khởi động chạy tiếp), lần sau gỡ lại
    def test_go_bu_loi(self):
        a = self.nap_xong("A.pdf")
        self.sql_ghi("UPDATE nhom_trochuyen SET trangthai = 'daxoa' WHERE id = ?", self.h15)
        with mock.patch.object(bonao, "ma_cua_project", side_effect=ValueError("mã bộ não lỗi")), \
                self.assertLogs("maychu.dulieu.kho", "ERROR"):
            self.assertEqual(kho.go_bu(self.dl), 0)
        self.assertEqual(self.go_luc(a), [None])
        self.assertEqual(kho.go_bu(self.dl), 1)

    def sql_ghi(self, sql, *ts):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute(sql, ts)
        finally:
            cn.close()

    # (a) (d): bản nạp lọt vào thư mục đã xóa (xong sau lúc daxoa) → khởi động gỡ bù, lần 02 không còn gì
    def test_nap_dang_do(self):
        a = self.nap_xong("A.pdf")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE nhom_trochuyen SET trangthai = 'daxoa' WHERE id = ?", (self.h15,))
        finally:
            cn.close()
        self.assertEqual(kho.go_bu(self.dl), 1)
        self.assertEqual(self.md(), [])
        self.assertTrue(all(self.go_luc(a)))
        self.assertEqual(kho.go_bu(self.dl), 0)

    # (a): thư mục bị xóa trong lúc AI đang đọc tài liệu → lượt nạp dừng trước commit, 0 bản chữ, 0 commit kho:
    def test_nap_gap_daxoa(self):
        from maychu.hethong.mohinh import docchu
        that = docchu.boc

        def boc(*a, **k):
            cn = ketnoi.mo("Bot", self.dl)
            try:
                cn.execute("UPDATE nhom_trochuyen SET trangthai = 'daxoa' WHERE id = ?", (self.h15,))
            finally:
                cn.close()
            return that(*a, **k)
        with mock.patch.object(docchu, "boc", side_effect=boc):
            h = self.nap("A.pdf", pdf_mau(["Doanh thu", None, "Chi phi"])).json()["tailieu_id"]
        self.assertEqual(self.md(), [])
        self.assertEqual(self.commit_kho(), [])
        self.assertEqual(self.sql("Bot", "SELECT boc_trangthai FROM tailieu_gan WHERE id = ?", h)[0][0], "loi")
        self.assertEqual(kho.go_bu(self.dl), 1)

    # QĐ834: ghim / bỏ ghim thư mục; ghim đứng trước thư mục chưa sắp tay; thứ tự tay đứng trên cùng; người khác 404
    def test_ghim_thumuc(self):
        a = self.c.post("/api/nhomtc", json={"ten": "A"}, headers=H).json()["nhom"]["id"]
        b = self.c.post("/api/nhomtc", json={"ten": "B"}, headers=H).json()["nhom"]["id"]
        ds = lambda: [x["id"] for x in self.c.get("/api/nhomtc").json()["nhom"] if x["id"] in (a, b, self.h15)]
        self.assertEqual(ds(), [self.h15, a, b])
        r = self.c.post(f"/api/nhomtc/{b}/ghim", json={"ghim": True}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertIsNotNone(r.json()["nhom"]["ghim_luc"])
        self.assertEqual(ds(), [b, self.h15, a])
        self.assertIsNone(self.c.post(f"/api/nhomtc/{b}/ghim", json={"ghim": False}, headers=H).json()["nhom"]["ghim_luc"])
        self.assertEqual(ds(), [self.h15, a, b])
        self.c.post(f"/api/nhomtc/{b}/ghim", json={"ghim": True}, headers=H)
        self.c.post("/api/nhomtc/thutu", json={"ma": [a]}, headers=H)
        self.assertEqual(ds(), [a, b, self.h15])
        khac = self.project(nguoi=maso.tao())
        self.assertEqual(self.c.post(f"/api/nhomtc/{khac}/ghim", json={"ghim": True}, headers=H).status_code, 404)


if __name__ == "__main__":
    unittest.main()
