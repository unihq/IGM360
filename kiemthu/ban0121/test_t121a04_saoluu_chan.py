"""Bài kiểm 0.12.1a T121a-04 – ghim sao lưu, chặn lượt AI, kiểm sau cập nhật (QĐ696, QĐ374, QĐ814; CDA phiếu 24 mục
6.7.4 K3, K9; phiếu 16 mục 9.41).

1. Bản nén `bonao` có `sources/…md` + `.git` của bộ não.  2. Không có `chimuc/` (dựng lại được, không sao lưu).
3. Khôi phục → có dấu chỉ mục cũ → dựng lại hết.  4. `--settings` lượt Claude có `deny` cho `bonao/` và `chimuc/`.
5. Liên kết tượng trưng trong `sources/` không vào bản nén.  K9: điểm "lược đồ" đỏ khi `chung/` 0 commit hoặc chỉ mục
hỏng không dựng lại được; xóa tệp chỉ mục → dựng lại rồi mới chấm.
"""
import json
import os
import shutil
import unittest
import zipfile
from pathlib import Path

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao, chimuc, ketnoi, maso, saoluu


class KiemT121a04(NenP7):
    def nap_mau(self):
        self.can_git()
        h15, h16 = maso.tao(), maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')", (h15, self.ng))
            cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai, them_luc) VALUES (?, ?, 'kho', 'xong', 'x')",
                       (h16, h15))
        finally:
            cn.close()
        bonao.ghi_va_commit("chung", ("sources", h15, f"{h16}.md"), "## trang 1\nDoanh thu.\n", f"kho: nạp {h16}",
                            thumuc_dl=self.dl)
        chimuc.dung_lai("chung", self.dl)
        return h15, h16

    def nen_bonao(self):
        noi = self.dl / "nen_thu"
        noi.mkdir()
        d = saoluu._nen_thumuc(self.dl, "bonao", noi, "hangngay", saoluu.datetime.now(), False)
        self.assertIn(d["ketqua"], ("dat", "xong_tren_may"), d)                     # Drive tắt: nén xong trên máy
        zp = Path(d["noi_luu"])
        with zipfile.ZipFile(zp) as z:
            return zp, z.namelist()

    def test_nen_co_sources_va_git_khong_chimuc(self):
        h15, h16 = self.nap_mau()
        _zp, ds = self.nen_bonao()
        self.assertTrue(any(x.endswith(f"chung/sources/{h15}/{h16}.md") for x in ds), ds[:20])
        self.assertTrue(any(x.endswith("chung/.git/HEAD") for x in ds))
        self.assertFalse(any("chimuc" in x for x in ds))
        self.assertTrue(chimuc.duong("chung", self.dl).exists())

    @unittest.skipUnless(os.name == "posix", "liên kết tượng trưng: máy GitHub (Linux) kiểm")
    def test_lien_ket_trong_sources_khong_vao_nen(self):
        self.nap_mau()
        ngoai = self.dl / "ngoai_bimat"
        ngoai.mkdir()
        (ngoai / "bimat.md").write_text("bí mật", encoding="utf-8")
        (self.dl / "bonao" / "chung" / "sources" / "lk").symlink_to(ngoai, target_is_directory=True)
        _zp, ds = self.nen_bonao()
        self.assertFalse(any("bimat" in x or x.endswith("sources/lk") for x in ds), ds)

    def test_khoi_phuc_dung_lai_chimuc(self):
        self.nap_mau()
        bonao.danh_dau_chimuc_cu(self.dl)     # khôi phục `bonao/` đặt dấu này (`saoluu.py` 546–547)
        kq = chimuc.dung_lai_het(self.dl)
        self.assertTrue(kq["chung"]["het"])
        self.assertEqual(kq["chung"]["so_doan"], 1)
        self.assertFalse(bonao.chimuc_cu(self.dl))

    def test_deny_bonao_chimuc_luot_claude(self):
        from maychu.hethong.mohinh import congai, loidan
        self.nap_mau()
        luot = loidan.tao_thumuc(loidan.thumuc_luot("LUOT0121", self.dl))
        cd = json.loads(Path(congai._caidat_claude(luot)).read_text(encoding="utf-8"))
        cam = cd["permissions"]["deny"]
        for ten in ("bonao", "chimuc"):
            self.assertTrue(any(x.startswith("Read(//") and x.endswith(f"/{ten}/**)") for x in cam), (ten, cam))
        self.assertEqual(congai._caidat_claude(luot, nen=True), json.dumps({"fastMode": False}, separators=(",", ":")))

    def test_k9_luocdo(self):
        from maychu.hethong import antoan
        self.nap_mau()
        self.assertTrue(antoan.luocdo_bonao(self.dl))
        # xóa tệp chỉ mục → dựng lại rồi mới chấm: vẫn đạt
        p = chimuc.duong("chung", self.dl)
        for x in (p, p.with_name(p.name + "-wal"), p.with_name(p.name + "-shm")):
            x.unlink(missing_ok=True)
        self.assertTrue(antoan.luocdo_bonao(self.dl))
        self.assertTrue(chimuc.kiem("chung", self.dl))
        # `chung/` 0 commit → đỏ
        shutil.rmtree(self.dl / "bonao" / "chung" / ".git")
        bonao.chay_git(self.dl / "bonao" / "chung", "init", "-q")
        self.assertFalse(antoan.luocdo_bonao(self.dl))


if __name__ == "__main__":
    unittest.main()
