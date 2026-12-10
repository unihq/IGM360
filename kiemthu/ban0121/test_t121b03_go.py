"""Bài kiểm 0.12.1b T121b-03 – gỡ tài liệu khỏi kho (QĐ504, QĐ810; CDA phiếu 24 mục 6.12 P5 (a), (c), (e), (f), K1, K2, K7).

Đường gọi thật `DELETE /api/nhomtc/{H15}/kho/{H16}` qua TestClient (Drive giả, 0 mạng): xóa bản chữ + 01 commit `kho:`,
đặt `go_luc`, 0 đoạn tìm ra; giữ B02 + mã tệp Drive (QĐ504); project người khác → 404, 0 commit; đang bóc → từ chối;
đường bản chữ trỏ ra ngoài `sources/` → từ chối, 0 xóa; gỡ lần 2 → báo đã gỡ, 0 commit; commit lỗi → hoàn tác, không đặt `go_luc`.
"""
from unittest import mock

from kiemthu.ban0121.test_t121a06_kho import H, NenKho
from maychu.dulieu import bonao, chimuc, kho, maso


class KiemGo(NenKho):
    def nap_xong(self, ten="BaoCao.pdf"):
        r = self.nap(ten, self.pdf())
        return r.json()["tailieu_id"]

    def go(self, h16, h15=None, c=None):
        return (c or self.c).delete(f"/api/nhomtc/{h15 or self.h15}/kho/{h16}", headers=H)

    def go_luc(self, h16):
        return self.sql("Bot", "SELECT go_luc FROM tailieu_gan WHERE id = ?", h16)[0][0]

    def tim(self, cau="doanh thu"):
        return chimuc.tim("chung", cau, [self.h15], thumuc=self.dl)["doan"]

    def test_go_xong(self):
        h16 = self.nap_xong()
        self.assertEqual(len(self.tim()), 1)
        r = self.go(h16)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"ketqua": "da_go", "tailieu_id": h16, "chu": kho.CHU["da_go"].format(ten="BaoCao.pdf")})
        self.assertEqual(r.json()["chu"], "Đã gỡ BaoCao.pdf khỏi kho.")                    # QĐ819 K15
        self.assertIsNotNone(self.go_luc(h16))
        self.assertEqual(self.md(), [])
        self.assertEqual(self.commit_kho(), [f"kho: gỡ {h16}", f"kho: nạp {h16}"])        # QĐ810: 01 commit kho:
        self.assertEqual(self.git("-C", "chung", "show", "--name-only", "--format=", "HEAD").split(),
                         [f"sources/{self.h15}/{h16}.md"])
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.tim(), [])
        cn = chimuc.mo("chung", self.dl)
        try:
            self.assertEqual(cn.execute("SELECT count(*) FROM chimuc_doan").fetchone()[0], 0)
        finally:
            cn.close()
        b02 = self.sql("Hotho", "SELECT drive_file_id, trangthai_day FROM filegoc")               # QĐ504: giữ tệp gốc Drive, B02
        self.assertEqual(b02, [("drive-1", "da_day")])
        (fg,), = self.sql("Bot", "SELECT filegoc_id FROM tailieu_gan WHERE id = ?", h16)
        self.assertTrue(fg)
        f04 = [t for _c, l, t, _n in self.f04("kho") if l == "go"]
        self.assertEqual(len(f04), 1)
        self.assertIn(h16, f04[0])
        self.assertNotIn("BaoCao", f04[0])

    def test_go_lan_2(self):
        h16 = self.nap_xong()
        self.go(h16)
        r = self.go(h16)
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "da_go"))
        self.assertEqual(len(self.commit_kho()), 2)                                        # nạp + 01 gỡ

    def test_nap_lai_sau_go(self):                                                         # QĐ504: tệp gốc còn → nạp lại không đẩy Drive lần 2
        h16 = self.nap_xong()
        self.go(h16)
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(r.json()["ketqua"], "dang_nap", r.text)
        moi = r.json()["tailieu_id"]
        self.assertNotEqual(moi, h16)
        self.assertEqual(len(self.gia.goi), 1)
        self.assertEqual([d["h16"] for d in self.tim()], [moi])

    def test_project_nguoi_khac_404(self):                                                 # K7, P5 (e)
        h16 = self.nap_xong()
        ng, self.ng = self.ng, maso.tao()                                                 # người khác gọi (phiên giả đọc self.ng)
        r = self.go(h16)
        self.ng = ng
        self.assertEqual(r.status_code, 404)
        self.assertIsNone(self.go_luc(h16))
        self.assertEqual(len(self.commit_kho()), 1)
        self.assertEqual(len(self.md()), 1)

    def test_h16_khong_thuoc_project(self):
        h16 = self.nap_xong()
        khac = self.project()
        self.assertEqual(self.go(h16, khac).status_code, 404)
        self.assertEqual(self.go("01ZZZZZZZZZZZZZZZZZZZZZZZZ").status_code, 404)
        self.assertIsNone(self.go_luc(h16))

    def test_dang_boc_tu_choi(self):                                                       # P5 (a)
        h16 = self.nap_xong()
        for tt in ("cho", "dang"):
            with self.subTest(tt=tt):
                self.sql("Bot", "UPDATE tailieu_gan SET boc_trangthai = ? WHERE id = ?", tt, h16)
                r = self.go(h16)
                self.assertEqual(r.status_code, 409)
                self.assertEqual(r.json()["detail"]["ma"], "dang_boc")
                self.assertIsNone(self.go_luc(h16))
        self.assertEqual(len(self.commit_kho()), 1)

    def test_duong_ra_ngoai_tu_choi(self):                                                 # P5 (f), K1
        h16 = self.nap_xong()
        for xau in ("../../Baomat.db", f"sources/{self.h15}/../../.git/config", f"sources/khac/{h16}.md", "/etc/passwd"):
            with self.subTest(xau=xau):
                self.sql("Bot", "UPDATE tailieu_gan SET duongdan = ? WHERE id = ?", xau, h16)
                self.assertEqual(self.go(h16).status_code, 409)
                self.assertIsNone(self.go_luc(h16))
        self.assertEqual(len(self.md()), 1)

    def test_go_tai_lieu_loi(self):                                                        # bóc lỗi: 0 bản chữ → gỡ, 0 commit
        h16 = self.nap_xong()
        self.sql("Bot", "UPDATE tailieu_gan SET boc_trangthai = 'loi', duongdan = NULL WHERE id = ?", h16)
        r = self.go(h16)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIsNotNone(self.go_luc(h16))
        self.assertEqual(len(self.commit_kho()), 1)

    def test_commit_loi_hoan_tac(self):
        h16 = self.nap_xong()
        that = bonao.chay_git

        def loi(noi, *a, **k):
            if a and a[0] == "commit":
                return mock.Mock(returncode=1, stdout="", stderr="")
            return that(noi, *a, **k)
        with mock.patch.object(bonao, "chay_git", side_effect=loi):
            r = self.go(h16)
        self.assertEqual(r.status_code, 500)
        self.assertIsNone(self.go_luc(h16))
        self.assertEqual(len(self.md()), 1)
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(len(self.tim()), 1)
