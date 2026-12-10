"""Bài kiểm 0.12.1b T121b-04 – thay tài liệu bằng bản mới (QĐ506, QĐ810, QĐ812; CDA phiếu 24 mục 6.12 P5 (a)–(e)).

Đường gọi thật `POST /api/nhomtc/{H15}/kho/{H16}/thay` (thân = byte tệp, như nạp; Drive giả, 0 mạng): H16 mới
`thay_cho_id` = H16 cũ; bóc + ghi bản mới XONG mới gỡ bản cũ, 01 commit `kho:` chứa cả thêm + xóa; bản mới tìm ra, bản cũ
không; trùng băm → "giống hệt", 0 dòng mới; bóc lỗi → bản cũ giữ nguyên; bản cũ đã gỡ / đang bóc / đang được thay → từ chối;
Drive chưa nối → từ chối (QĐ812); project người khác → 404; giữ B02 bản cũ.
"""
import sqlite3
from unittest import mock
from urllib.parse import quote

from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from kiemthu.ban0121.test_t121a06_kho import H, NenKho
from maychu.dulieu import bonao, chimuc, kho, maso


class KiemThay(NenKho):
    def nap_xong(self, ten="BaoCao.pdf", trang=("Doanh thu thang mot",)):
        r = self.nap(ten, pdf_mau(list(trang)))
        return r.json()["tailieu_id"]

    def thay(self, h16, ten, than: bytes, h15=None):
        r = self.c.post(f"/api/nhomtc/{h15 or self.h15}/kho/{h16}/thay", content=than, headers={**H, "x-ten-tep": quote(ten)})
        kho.cho_nen(30)
        return r

    def dong(self, h16):
        return self.sql("Bot", "SELECT boc_trangthai, go_luc, thay_cho_id FROM tailieu_gan WHERE id = ?", h16)[0]

    def tim(self, cau):
        return [d["h16"] for d in chimuc.tim("chung", cau, [self.h15], thumuc=self.dl)["doan"]]

    def test_thay_xong(self):
        cu = self.nap_xong()
        r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Doanh thu thang hai tang manh"]))
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "dang_nap"), r.text)
        moi = r.json()["tailieu_id"]
        self.assertNotEqual(moi, cu)
        self.assertEqual(self.dong(moi), ("xong", None, cu))
        tt_cu, go_cu, _ = self.dong(cu)
        self.assertEqual(tt_cu, "xong")
        self.assertIsNotNone(go_cu)
        self.assertEqual(self.md(), [f"{self.h15}/{moi}.md"])
        self.assertEqual(self.commit_kho()[0], f"kho: thay {cu} bằng {moi}")
        self.assertEqual(len(self.commit_kho()), 2)                                          # nạp + 01 commit thay
        self.assertEqual(sorted(self.git("-C", "chung", "show", "--name-only", "--format=", "HEAD").split()),
                         sorted([f"sources/{self.h15}/{cu}.md", f"sources/{self.h15}/{moi}.md"]))
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.tim("doanh thu thang hai"), [moi])
        self.assertNotIn(cu, self.tim("doanh thu thang"))
        self.assertEqual(len(self.sql("Hotho", "SELECT id FROM filegoc")), 2)                 # P5 (c): giữ B02 bản cũ

    def test_trung_bam(self):
        cu = self.nap_xong()
        r = self.thay(cu, "BaoCao.pdf", pdf_mau(["Doanh thu thang mot"]))
        self.assertEqual(r.json()["ketqua"], "giong_het")
        self.assertEqual(len(self.h16()), 1)
        self.assertEqual(self.dong(cu)[1], None)

    def test_boc_loi_giu_ban_cu(self):                                                      # P5 (d), QĐ506
        cu = self.nap_xong()
        with mock.patch("maychu.hethong.mohinh.docchu.boc", return_value=None):
            r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi loi"]))
        moi = r.json()["tailieu_id"]
        self.assertEqual(self.dong(moi)[0], "loi")
        self.assertEqual(self.dong(cu)[:2], ("xong", None))
        self.assertEqual(self.md(), [f"{self.h15}/{cu}.md"])
        self.assertEqual(self.tim("doanh thu thang mot"), [cu])
        self.assertEqual(len(self.commit_kho()), 1)

    def test_ban_cu_da_go(self):
        cu = self.nap_xong()
        self.c.delete(f"/api/nhomtc/{self.h15}/kho/{cu}", headers=H)
        r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi"]))
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "da_go"))
        self.assertEqual(len(self.h16()), 1)

    def test_thay_lan_2_cung_ban_cu(self):                                                  # P5 (b): báo đã thay, 0 dòng mới
        cu = self.nap_xong()
        self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Doanh thu thang hai"]))
        r = self.thay(cu, "BaoCao_v3.pdf", pdf_mau(["Doanh thu thang ba"]))
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "da_thay"))
        self.assertEqual(len(self.h16()), 2)

    def test_ban_cu_dang_boc(self):                                                         # P5 (a)
        cu = self.nap_xong()
        self.sql("Bot", "UPDATE tailieu_gan SET boc_trangthai = 'dang' WHERE id = ?", cu)
        r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi"]))
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_boc"))
        self.assertEqual(len(self.h16()), 1)

    def test_dang_duoc_thay(self):                                                          # P5 (b): khóa theo H16 cũ
        cu = self.nap_xong()
        cho = maso.tao()
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id)"
                        " VALUES (?, ?, 'kho', 'x.pdf', 'dang', '2026-12-11', ?)", cho, self.h15, cu)
        r = self.thay(cu, "BaoCao_v3.pdf", pdf_mau(["Ban ba"]))
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_thay"))
        self.assertEqual(len(self.h16()), 2)

    def test_go_khi_dang_thay(self):                                                        # gỡ bản cũ khi bản mới đang bóc → từ chối
        cu = self.nap_xong()
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id)"
                        " VALUES (?, ?, 'kho', 'x.pdf', 'dang', '2026-12-11', ?)", maso.tao(), self.h15, cu)
        r = self.c.delete(f"/api/nhomtc/{self.h15}/kho/{cu}", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_thay"))
        self.assertIsNone(self.dong(cu)[1])

    def test_drive_chua_noi(self):                                                          # QĐ812
        cu = self.nap_xong()
        self.noi.return_value = False
        r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi"]))
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["detail"]["ma"], "can_drive")
        self.assertEqual(len(self.h16()), 1)

    def test_project_nguoi_khac_404(self):                                                  # P5 (e)
        cu = self.nap_xong()
        ng, self.ng = self.ng, maso.tao()
        r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi"]))
        self.ng = ng
        self.assertEqual(r.status_code, 404)
        self.assertEqual(len(self.h16()), 1)

    def test_ghi_h16_loi_sau_commit_thay(self):                                            # CDA N7: 01 commit hoàn tác, bản cũ đủ
        cu = self.nap_xong()
        with mock.patch.object(kho, "_ghi_xong", side_effect=sqlite3.OperationalError("database is locked")):
            moi = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Doanh thu thang hai"])).json()["tailieu_id"]
        self.assertEqual(self.dong(moi)[0], "loi")
        self.assertEqual(self.dong(cu)[:2], ("xong", None))
        self.assertEqual(self.md(), [f"{self.h15}/{cu}.md"])
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.commit_kho()[:2], [f"kho: hoàn tác {moi}", f"kho: thay {cu} bằng {moi}"])
        self.assertEqual(self.tim("doanh thu thang mot"), [cu])

    def test_ghi_h16_loi_sau_commit_nap(self):                                             # cùng lỗi ở đường nạp (có sẵn từ 0.12.1a)
        with mock.patch.object(kho, "_ghi_xong", side_effect=sqlite3.OperationalError("database is locked")):
            h16 = self.nap("BaoCao.pdf", pdf_mau(["Doanh thu"])).json()["tailieu_id"]
        self.assertEqual(self.dong(h16)[0], "loi")
        self.assertEqual(self.md(), [])
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.commit_kho(), [f"kho: hoàn tác {h16}", f"kho: nạp {h16}"])

    def test_hoan_tac_commit_loi_git_sach(self):
        h16 = self.nap_xong()
        (ma,) = [d for d in self.git("-C", "chung", "log", "--format=%h %s").splitlines() if d.endswith(f"kho: nạp {h16}")]
        ma = ma.split()[0]
        for xau in ("../x", "HEAD", "", None):
            with self.subTest(xau=xau), self.assertRaises(ValueError):
                bonao.hoan_tac_commit("chung", xau, "kho: hoàn tác", thumuc_dl=self.dl)
        with self.assertRaises(ValueError):
            bonao.hoan_tac_commit("chung", ma, "sai: tiền tố", thumuc_dl=self.dl)
        that = bonao.chay_git

        def loi(noi, *a, **k):
            if a and a[0] == "commit":
                return mock.Mock(returncode=1, stdout="", stderr="")
            return that(noi, *a, **k)
        with mock.patch.object(bonao, "chay_git", side_effect=loi), self.assertRaises(bonao.LoiGhi):
            bonao.hoan_tac_commit("chung", ma, f"kho: hoàn tác {h16}", thumuc_dl=self.dl)
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.md(), [f"{self.h15}/{h16}.md"])

    def test_commit_loi_giu_ban_cu(self):
        cu = self.nap_xong()
        that = bonao.chay_git

        def loi(noi, *a, **k):
            if a and a[0] == "commit":
                return mock.Mock(returncode=1, stdout="", stderr="")
            return that(noi, *a, **k)
        with mock.patch.object(bonao, "chay_git", side_effect=loi):
            r = self.thay(cu, "BaoCao_v2.pdf", pdf_mau(["Ban moi"]))
        moi = r.json()["tailieu_id"]
        self.assertEqual(self.dong(moi)[0], "loi")
        self.assertEqual(self.dong(cu)[:2], ("xong", None))
        self.assertEqual(self.md(), [f"{self.h15}/{cu}.md"])
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
