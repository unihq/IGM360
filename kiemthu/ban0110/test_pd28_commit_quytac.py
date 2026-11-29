"""Bài kiểm 0.11.0 P7 – PD28: quy tắc chung / phụ lục / bản nền quy tắc học vào `<dữ liệu>/bonao/` + commit git `quytac:`
(QĐ623); Ngừng phụ lục = chuyển vào `Quytac_Chung_AI/.ngung/` (QĐ697 – TAM P01 đã chốt); máy không có git → báo lỗi,
không ghi nửa chừng.

C5 (CDA SOAT-PD72-MA-KQ, CPO SOAT-PD72-MA-CHUYEN) – bắt buộc trước mã commit `quytac:`:
(a) 01 khóa chung giữa ghi git `bonao/` và `saoluu._nen_thumuc`; (b) `saoluu._dau_git` dò mọi tệp dưới `.git/` trừ
`objects/` (`refs/**`, `logs/**`, mọi `*.lock`). Bài: commit xen giữa lúc nén → bản nén nhất quán (ref trỏ đối tượng có
trong bản nén).
"""
import threading
import time
import unittest
import zipfile
from datetime import datetime
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7, tep_hoc, tep_loi, tep_phuluc
from maychu.dulieu import bonao, saoluu


def _ref_co_doi_tuong(zip_duong) -> tuple[str, bool]:
    """(mã commit ref nhánh trỏ tới, đối tượng đó có trong bản nén). Kho thử chỉ có đối tượng rời (chưa đóng gói)."""
    with zipfile.ZipFile(zip_duong) as z:
        ten = set(z.namelist())
        head = z.read(".git/HEAD").decode().strip()
        ref = head.split(" ", 1)[1]
        ma = z.read(f".git/{ref}").decode().strip()
        return ma, f".git/objects/{ma[:2]}/{ma[2:]}" in ten


class KiemPD28(NenP7):
    def tai(self, chu: str) -> dict:
        from maychu.hethong.mohinh import kynang
        return kynang.tai_len(chu.encode("utf-8"), self.ng, self.dl)

    def so_commit(self) -> int:
        r = bonao.chay_git(self.dl / "bonao", "rev-list", "--count", "HEAD")
        return int(r.stdout.strip()) if r.returncode == 0 else 0

    def test_pd28_commit_quytac(self):
        self.can_git()
        b = self.dl / "bonao"
        kq = self.tai(tep_loi())
        self.assertEqual((kq["kieu"], kq["ma"], kq["ban"]), ("quytac_chung", "QT-THU-01", 1))
        self.assertEqual(kq["chu"], "Đã tải lên Bộ quy tắc chung – bản 1. AI dùng từ lượt sau.")   # QĐ641 (18); N1: tên hiện = tên loại (như knTen)
        self.assertEqual((b / "Quytac_Chung_AI.md").read_text(encoding="utf-8"), tep_loi())
        self.assertEqual(self.so_commit(), 1)
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith("quytac:"))
        self.assertEqual(sorted(self.git("ls-files").split()), [".gitignore", "Quytac_Chung_AI.md"])
        # tải trùng → 0 commit mới, chữ QĐ641 (17)
        kq = self.tai(tep_loi())
        self.assertEqual((kq.get("khong_doi"), kq["ban"], self.so_commit()), (True, 1, 1))
        self.assertEqual(kq["chu"], "Bộ quy tắc chung: nội dung giống bản 1 đang dùng, không tạo bản mới.")   # N1
        # bản 2, rồi Trả về bản 1 = commit mới (không xóa lịch sử)
        self.assertEqual(self.tai(tep_loi().replace("Luật 3", "Luật 3 sửa"))["ban"], 2)
        from maychu.hethong.mohinh import kynang
        self.assertEqual(kynang.tra_ve("QT-THU-01", 1, self.ng, self.dl), {"ban_moi": 3})
        self.assertEqual((b / "Quytac_Chung_AI.md").read_text(encoding="utf-8"), tep_loi())
        self.assertEqual(self.so_commit(), 3)
        self.assertEqual([x["ban"] for x in kynang.chi_tiet("QT-THU-01", self.dl)["cac_ban"]], [1, 2, 3])
        # Lõi và bản nền quy tắc học không có Ngừng (QĐ617, QĐ697)
        self.assertEqual(kynang.ngung("QT-THU-01", self.ng, self.dl), {"khong_ngung": True})
        self.assertEqual(self.tai(tep_hoc())["kieu"], "quytac_hoc")
        self.assertEqual(kynang.ngung("QT-HOC-THU", self.ng, self.dl), {"khong_ngung": True})
        self.assertTrue((b / "Quytac_Tuhoc_Bonao.md").is_file())
        # mỗi lần 01 dòng F04 (`congcu` = 'quytac')
        self.assertEqual([x[1:3] for x in self.f04("quytac")], [
            ("tai_len", "QT-THU-01@1"), ("tai_len", "QT-THU-01@2"), ("tra_ve", "QT-THU-01@3"), ("tai_len", "QT-HOC-THU@1")])

    def test_pd28_ngung_phuluc(self):
        """QĐ697: Ngừng = chuyển vào `.ngung/` + 01 commit `quytac:` + 01 dòng F04; Bật lại = chuyển về; giữ nguyên tệp."""
        self.can_git()
        from maychu.hethong.mohinh import kynang
        b = self.dl / "bonao" / "Quytac_Chung_AI"
        kq = self.tai(tep_phuluc())
        # N1 (QA lượt A P7/P8, CDO L-P7-1-KL): câu (18) phụ lục ghi "Phụ lục: {chủ đề}" (QĐ640 (22)) như knTen giao diện
        self.assertEqual(kq["chu"], "Đã tải lên Phụ lục: Phụ lục thử – bản 1. AI dùng từ lượt sau.")
        self.assertTrue((b / "PL-THU-01.md").is_file())
        so = self.so_commit()
        self.assertEqual(kynang.ngung("PL-THU-01", self.ng, self.dl), {"trangthai": "ngung"})
        self.assertFalse((b / "PL-THU-01.md").exists())
        self.assertEqual((b / ".ngung" / "PL-THU-01.md").read_text(encoding="utf-8"), tep_phuluc())
        self.assertEqual(self.so_commit(), so + 1)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "quytac: ngung Quytac_Chung_AI/PL-THU-01.md")
        self.assertIn("Quytac_Chung_AI/.ngung/PL-THU-01.md", self.git("ls-files").split())
        ct = kynang.chi_tiet("PL-THU-01", self.dl)
        self.assertEqual((ct["trangthai"], ct["kieu"], [x["ban"] for x in ct["cac_ban"]]), ("ngung", "phuluc", [1]))
        self.assertIsNotNone(ct["ngung_luc"])
        self.assertEqual(kynang.ngung("PL-THU-01", self.ng, self.dl), {"trangthai": "ngung"})   # đã ngừng: không commit
        self.assertEqual(self.so_commit(), so + 1)
        self.assertEqual(kynang.ngung("PL-THU-01", self.ng, self.dl, bat_lai=True), {"trangthai": "dung"})
        self.assertTrue((b / "PL-THU-01.md").is_file())
        self.assertFalse((b / ".ngung" / "PL-THU-01.md").exists())
        self.assertEqual([x[1:3] for x in self.f04("quytac")],
                         [("tai_len", "PL-THU-01@1"), ("ngung", "PL-THU-01@1"), ("bat_lai", "PL-THU-01@1")])

    def test_pd28_thieu_git_khong_ghi_nua_chung(self):
        with mock.patch.object(bonao.shutil, "which", return_value=None):
            kq = self.tai(tep_loi())
        self.assertIn("loi_git", kq)
        self.assertFalse((self.dl / "bonao" / "Quytac_Chung_AI.md").exists())
        self.assertEqual(self.f04("quytac"), [])

    def test_pd28_commit_loi_tra_tep_ve(self):
        """Commit lỗi giữa chừng → tệp trả về như cũ, không có dòng F04."""
        self.can_git()
        from maychu.hethong.mohinh import quytac
        self.tai(tep_loi())
        that = quytac._commit

        def hong(*a, **k):
            raise quytac.LoiGit("git commit lỗi")
        with mock.patch.object(quytac, "_commit", side_effect=hong):
            self.assertIn("loi_git", self.tai(tep_loi().replace("Luật 2", "Luật 2 sửa")))
        self.assertIs(quytac._commit, that)
        self.assertEqual((self.dl / "bonao" / "Quytac_Chung_AI.md").read_text(encoding="utf-8"), tep_loi())
        self.assertEqual(self.git("status", "--porcelain").strip(), "")
        self.assertEqual(len(self.f04("quytac")), 1)


class KiemPD28C5(NenP7):
    """C5: bản nén `bonao/` nhất quán khi có commit xen giữa lúc nén."""

    def setUp(self):
        super().setUp()
        self.can_git()
        self.enterContext(mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=False))
        self.enterContext(mock.patch.object(saoluu, "CHO_KHOA_GIAY", 0))
        b = self.dl / "bonao"
        if not (b / ".git").exists():   # mã cũ (trước PD29) chưa có kho cha: tạo để bài chạy được trên mã cũ
            self.git("init", "-q")
            (b / ".gitignore").write_text("/*\n!/.gitignore\n!/Quytac_Chung_AI.md\n", encoding="utf-8")
        (b / "Quytac_Chung_AI.md").write_text(tep_loi(), encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "quytac: tai_len Quytac_Chung_AI.md ban 1")
        self.ngay = datetime(2026, 11, 29, 2, 5, tzinfo=saoluu.MUIGIO_VN)

    def test_pd28_c5_dau_git_nhan_commit_ngoai(self):
        """(b) Commit chỉ đổi `refs/heads/<nhánh>` (không đổi HEAD, index) xen giữa lúc nén → nén lại, ref có đối tượng."""
        b = self.dl / "bonao"
        that, lan = saoluu._ds_muc, []

        def ds_roi_commit(goc):
            kq = that(goc)
            lan.append(goc.name)
            if goc.name == "bonao" and lan.count("bonao") == 1:   # danh sách tệp đã chụp, chưa đọc nội dung
                cay = self.git("write-tree").strip()
                cu = self.git("rev-parse", "HEAD").strip()
                moi = self.git("commit-tree", cay, "-p", cu, "-m", "quytac: xen giữa").strip()
                self.git("update-ref", "HEAD", moi)
            return kq
        with mock.patch.object(saoluu, "_ds_muc", side_effect=ds_roi_commit):
            kq = saoluu.chay(self.dl, self.ngay)
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        ma, co = _ref_co_doi_tuong(saoluu.thumuc_saoluu(self.dl) / "2026-11-29" / "bonao.zip")
        self.assertEqual(ma, self.git("rev-parse", "HEAD").strip())
        self.assertTrue(co, "ref trong bản nén trỏ tới commit không có trong bản nén")
        self.assertGreaterEqual(lan.count("bonao"), 2)                     # đã nén lại

    def test_pd28_c5_khoa_chung_tai_len_cho_nen_xong(self):
        """(a) Việc tải quy tắc của máy chủ chờ khóa chung khi sao lưu đang nén `bonao/` → bản nén chụp trọn bản cũ."""
        from maychu.hethong.mohinh import kynang
        b = self.dl / "bonao"
        cu = self.git("rev-parse", "HEAD").strip()
        that, bat_dau, xong_tai = saoluu._ds_muc, threading.Event(), {}

        def tai():
            xong_tai["kq"] = kynang.tai_len(tep_loi().replace("Luật 4", "Luật 4 mới").encode(), self.ng, self.dl)

        luong = threading.Thread(target=tai)

        def ds_cho(goc):
            kq = that(goc)
            if goc.name == "bonao" and not bat_dau.is_set():
                bat_dau.set()
                luong.start()
                luong.join(0.8)                                            # tải lên phải đang chờ khóa
                xong_tai["dang_cho"] = luong.is_alive()
            return kq
        with mock.patch.object(saoluu, "_ds_muc", side_effect=ds_cho):
            kq = saoluu.chay(self.dl, self.ngay)
        luong.join(30)
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertTrue(xong_tai["dang_cho"], "việc tải quy tắc không chờ khóa chung khi đang nén")
        self.assertEqual(xong_tai["kq"]["ban"], 2)
        ma, co = _ref_co_doi_tuong(saoluu.thumuc_saoluu(self.dl) / "2026-11-29" / "bonao.zip")
        self.assertEqual((ma, co), (cu, True))                             # bản nén = bản trước lần tải, đủ đối tượng
        self.assertNotEqual(self.git("rev-parse", "HEAD").strip(), cu)     # tải lên xong sau khi nén

    def test_pd28_c5_dau_git_gom_refs_logs_lock(self):
        b = self.dl / "bonao"
        dau = {d[0] for d in saoluu._dau_git(b)}
        nhanh = self.git("symbolic-ref", "HEAD").strip()
        for can in (".git/HEAD", ".git/index", f".git/{nhanh}", f".git/logs/{nhanh}", ".git/logs/HEAD"):
            self.assertIn(can, dau)
        self.assertFalse([x for x in dau if x.startswith(".git/objects/")])
        (b / ".git" / "refs" / "heads" / "x.lock").write_bytes(b"")
        self.assertEqual(saoluu._khoa_moi(saoluu._dau_git(b)), [".git/refs/heads/x.lock"])
        (b / ".git" / "refs" / "heads" / "x.lock").unlink()
        self.assertIsInstance(bonao.KHOA_GIT, type(threading.RLock()))
        _ = time


if __name__ == "__main__":
    unittest.main()
