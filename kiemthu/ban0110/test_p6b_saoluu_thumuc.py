"""Bài kiểm 0.11.0 phần P6b – sao lưu thư mục bộ não + hồ sơ (phiếu dựng PD72; QĐ696, QĐ697; CDA DS-SOAT-696 S01–S12,
SOAT-PD72-KQ C1–C4).

Lượt hằng ngày thêm 02 bản nén `bonao.zip`, `hoso.zip` sau 07 tệp: mã hóa bằng `ma_hoa_tep`, 01 dòng N01 mỗi bản
(`cach_chup` NULL), 01 dòng M01 mỗi bản khi Drive bật, dọn 03 ngày như 07 tệp. Lượt trước cập nhật không nén thư mục.
Khôi phục: chặn `..`, đường tuyệt đối, liên kết mềm; quyền 700 / 600; F04; đánh dấu chỉ mục bộ não cũ (C4).
Dữ liệu tạm, 0 CLI, 0 mạng (Google giả bằng httpx.MockTransport), 0 ghi `/dulieu` thật (S12).
"""
import json
import os
import shutil
import stat
import tempfile
import time
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import httpx

from maychu.dulieu import bonao, hoso, ketnoi, khoitao, saoluu
from maychu.ketnoi import drive

LA_WIN = os.name == "nt"
NGAY = datetime(2026, 11, 29, 2, 5, tzinfo=saoluu.MUIGIO_VN)


def _ngay(n: int) -> datetime:
    return NGAY + timedelta(days=n)


class NenSaoLuu(unittest.TestCase):
    """Thư mục dữ liệu tạm có `bonao/` (kho cha + bộ não `chung/` + `Quytac_Chung_AI/.ngung/`), `hoso/`, `tam_luot/`."""

    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.drive_bat = self.enterContext(mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=False))
        b = self.dl / "bonao"
        for d in (".git/refs/heads", ".git/objects/info", "Quytac_Chung_AI/.ngung", "chung/kienthuc"):
            (b / d).mkdir(parents=True, exist_ok=True)
        (b / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (b / ".git" / "index").write_bytes(b"DIRC-gia")
        (b / ".gitignore").write_text("/chung/\n", encoding="utf-8")
        (b / "Quytac_Chung_AI" / "Loi.md").write_text("# Lõi quy tắc chung\n", encoding="utf-8")
        (b / "Quytac_Chung_AI" / ".ngung" / "Phuluc_Ngung.md").write_text("phụ lục đã ngừng\n", encoding="utf-8")
        (b / "chung" / "kienthuc" / "Baihoc.md").write_text("bài học\n", encoding="utf-8")
        h = self.dl / "hoso"
        h.mkdir(exist_ok=True)
        (h / "0000001.md").write_text("---\ngoi: anh\nxung: em\n---\nphần tự do\n", encoding="utf-8")
        (h / "0000002.md").write_text("---\ngoi: chị\nxung: em\n---\n", encoding="utf-8")
        (h / ".0000003.md.4242.tam").write_text("ghi dở", encoding="utf-8")   # tệp ghi dở của hồ sơ: không nén
        (self.dl / "tam_luot" / "luot01").mkdir(parents=True, exist_ok=True)
        (self.dl / "tam_luot" / "luot01" / "dinhkem.txt").write_text("tạm", encoding="utf-8")

    # ---- tiện ích ----
    def noi(self, n: int = 0) -> Path:
        return saoluu.thumuc_saoluu(self.dl) / _ngay(n).strftime("%Y-%m-%d")

    def ten_trong(self, tep: Path) -> list[str]:
        with zipfile.ZipFile(tep) as z:
            return z.namelist()

    def giai(self, tep: Path) -> bytes:
        return saoluu._khoa_saoluu(self.dl).decrypt(tep.read_bytes())

    def sql(self, ten: str, cau: str, ts=()) -> list:
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def n01(self, ten: str) -> list[dict]:
        cot = ("loai", "file_dulieu", "chup_luc", "cach_chup", "kiemtra", "mabam", "dungluong_byte", "noi_luu",
               "ketqua_tungbuoc_json", "ketqua")
        return [dict(zip(cot, r)) for r in self.sql("Nhatky", f"SELECT {', '.join(cot)} FROM saoluu WHERE file_dulieu = ?"
                                                     " ORDER BY rowid", (ten,))]

    def quyen(self, p: Path) -> int:
        return stat.S_IMODE(p.stat().st_mode)


class KiemPD72(NenSaoLuu):
    def test_pd72_nen_ma_hoa(self):
        kq = saoluu.chay(self.dl, _ngay(0))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        noi = self.noi(0)
        for ten in ("bonao", "hoso"):
            self.assertTrue((noi / f"{ten}.zip").is_file())
            self.assertTrue((noi / f"{ten}.zip.mahoa").is_file())
            self.assertEqual(self.giai(noi / f"{ten}.zip.mahoa"), (noi / f"{ten}.zip").read_bytes())   # ma_hoa_tep, 0 khóa mới
            self.assertNotIn(b"PK\x03\x04", (noi / f"{ten}.zip.mahoa").read_bytes()[:64])
        ds = self.ten_trong(noi / "bonao.zip")
        for can in ("Quytac_Chung_AI/.ngung/Phuluc_Ngung.md", "Quytac_Chung_AI/Loi.md", ".git/HEAD", ".git/index",
                    ".git/refs/heads/", ".git/objects/info/", ".gitignore", "chung/kienthuc/Baihoc.md"):
            self.assertIn(can, ds)                                    # QĐ697 `.ngung/`, `.git` kho cha, thư mục rỗng
        if shutil.which("git"):
            self.assertIn("chung/.git/HEAD", ds)                      # `.git` của bộ não con
        hs = self.ten_trong(noi / "hoso.zip")
        self.assertEqual(sorted(hs), ["0000001.md", "0000002.md"])   # không gồm tệp ghi dở `.tam`
        for ten in ds + hs:                                          # S01, S06: 0 đường tuyệt đối, 0 `..`, 0 tam_luot
            self.assertFalse(ten.startswith("/") or ":" in ten or "\\" in ten or ".." in ten.split("/"), ten)
            self.assertNotIn("tam_luot", ten)
            self.assertNotIn("saoluu", ten)
        if not LA_WIN:                                               # S07: bản chưa mã hóa 600, thư mục 700
            self.assertEqual(self.quyen(noi / "bonao.zip"), 0o600)
            self.assertEqual(self.quyen(noi / "hoso.zip"), 0o600)
            self.assertEqual(self.quyen(noi), 0o700)
        # C2, S06: bỏ qua MỌI liên kết mềm (ra ngoài và trong thư mục), ghi số đã bỏ vào ketqua_tungbuoc_json
        b = self.dl / "bonao"
        try:
            os.symlink(self.dl / "tam_luot", b / "ra_tam_luot", target_is_directory=True)
            os.symlink(self.dl / "tam_luot" / "luot01" / "dinhkem.txt", b / "tep_ngoai.txt")
            os.symlink(b / "Quytac_Chung_AI" / "Loi.md", b / "lienket_trong.md")
        except (OSError, NotImplementedError) as loi:
            self.skipTest(f"máy này không tạo được liên kết mềm ({type(loi).__name__}); máy GitHub Linux kiểm phần này")
        saoluu.chay(self.dl, _ngay(1))
        ds2 = self.ten_trong(self.noi(1) / "bonao.zip")
        for ten in ("ra_tam_luot/", "ra_tam_luot/luot01/dinhkem.txt", "tep_ngoai.txt", "lienket_trong.md"):
            self.assertNotIn(ten, ds2)
        self.assertFalse([x for x in ds2 if "dinhkem" in x])
        self.assertEqual(json.loads(self.n01("bonao")[-1]["ketqua_tungbuoc_json"])["bo_lienket"], 3)

    def test_pd72_n01(self):
        saoluu.chay(self.dl, _ngay(0))
        tat_ca = self.sql("Nhatky", "SELECT count(*) FROM saoluu WHERE chup_luc = ?", (_ngay(0).isoformat(timespec="seconds"),))
        self.assertEqual(tat_ca[0][0], 10)                            # 07 tệp + 03 bản nén (QĐ741 thêm chiase_tep)
        for ten in ("bonao", "hoso"):
            d = self.n01(ten)[-1]
            tep = self.noi(0) / f"{ten}.zip"
            self.assertEqual((d["loai"], d["cach_chup"], d["kiemtra"], d["ketqua"]), ("hangngay", None, "ok", "xong_tren_may"))
            self.assertEqual(d["mabam"], saoluu._mabam(tep))
            self.assertEqual(d["dungluong_byte"], tep.stat().st_size)
            self.assertEqual(d["noi_luu"], str(tep))
            buoc = json.loads(d["ketqua_tungbuoc_json"])
            with zipfile.ZipFile(tep) as z:
                self.assertEqual(buoc["so_tep"], sum(1 for m in z.infolist() if not m.is_dir()))   # kiemtra đếm tệp
            self.assertEqual([buoc[k] for k in ("1_nen", "2_kiemtra", "3_doiten", "4_mahoa")], ["dat"] * 4)
        self.assertEqual(json.loads(self.n01("hoso")[-1]["ketqua_tungbuoc_json"])["so_tep"], 2)
        cot = {r[1] for r in self.sql("Nhatky", "PRAGMA table_info(saoluu)")}
        self.assertEqual(len(cot), 11)                                # 0 đổi lược đồ (S02)
        # lệch số tệp đọc lại → 'loi', không có bản nén chính thức
        that = saoluu._ghi_nen

        def lech(goc, tam):
            kq = that(goc, tam)
            if goc.name == "bonao":
                kq["so_tep"] += 1
            return kq
        with mock.patch.object(saoluu, "_ghi_nen", side_effect=lech):
            kq = saoluu.chay(self.dl, _ngay(1))
        d = self.n01("bonao")[-1]
        self.assertEqual(d["ketqua"], "loi")
        self.assertTrue(d["kiemtra"].startswith("lệch số mục"), d["kiemtra"])
        self.assertIsNone(d["noi_luu"])
        self.assertFalse((self.noi(1) / "bonao.zip").exists())
        self.assertFalse((self.noi(1) / "bonao.zip.tam").exists())
        self.assertEqual(kq["ketqua"], "loi")

    def test_pd72_drive(self):
        self.drive_bat.return_value = True
        saoluu.chay(self.dl, _ngay(0))
        dong = self.sql("Hotho", "SELECT duongdan_tam, saoluu_id FROM cho_day_drive WHERE loai = 'saoluu' AND trangthai = 'cho'")
        self.assertEqual(len(dong), 10)                               # QĐ741: + chiase_tep
        for ten in ("bonao", "hoso", "chiase_tep"):                   # S03: mỗi tệp nén đúng 01 dòng M01
            tep = str(self.noi(0) / f"{ten}.zip.mahoa")
            self.assertEqual(sum(1 for r in dong if r[0] == tep), 1)
            self.assertEqual(drive._ten_tren_drive(Path(tep)), f"{self.noi(0).name}_{ten}.zip.mahoa")
        ten_tai = []

        def google(req: httpx.Request) -> httpx.Response:
            u = str(req.url)
            if req.method == "PUT":
                return httpx.Response(200, json={"id": "tep"})
            if u.startswith(drive.URL_TAI):
                ten_tai.append(json.loads(req.content)["name"])
                return httpx.Response(200, headers={"Location": drive.URL_TAI + "/phien/" + ten_tai[-1]})
            if u.startswith(drive.URL_API):
                return httpx.Response(200, json={"files": [{"id": "thumuc-gia"}]})
            return httpx.Response(200, json={"id": "tep"})
        with mock.patch.object(drive, "dang_noi", return_value=True), mock.patch.object(drive, "_ma", return_value="gia"):
            kq = drive.day_hang_cho(self.dl, client=httpx.Client(transport=httpx.MockTransport(google)))
        self.assertEqual(kq, {"day": 10, "loi": 0})                   # QĐ741: + chiase_tep
        ngay = self.noi(0).name
        self.assertIn(f"{ngay}_bonao.zip.mahoa", ten_tai)
        self.assertIn(f"{ngay}_hoso.zip.mahoa", ten_tai)
        self.assertEqual(len(ten_tai), len(set(ten_tai)))           # không đẩy 01 tệp 02 lần
        self.assertFalse((self.noi(0) / "bonao.zip.mahoa").exists())  # đẩy xong xóa tệp mã hóa, giữ bản .zip 03 ngày
        self.assertTrue((self.noi(0) / "bonao.zip").exists())

    def test_pd72_truoc_capnhat(self):
        bao = []
        kq = saoluu.chay(self.dl, _ngay(0), truoc_ban="0.11.0", bao=lambda i, n: bao.append((i, n)))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertEqual(len(kq["file"]), 7)
        self.assertEqual(bao, [(i, 7) for i in range(1, 8)])        # S04, S11: n = 07, chữ "07 tệp" giữ nguyên
        self.assertEqual(self.sql("Nhatky", "SELECT count(*) FROM saoluu WHERE file_dulieu IN ('bonao', 'hoso')")[0][0], 0)
        self.assertFalse(list(kq["noi"].glob("*.zip*")))
        self.assertFalse(saoluu.da_co_hom_nay(self.dl, _ngay(0)))     # lượt trước cập nhật không làm hằng ngày đúng

    def test_pd72_index_lock(self):
        self.enterContext(mock.patch.object(saoluu, "CHO_KHOA_GIAY", 0))
        self.enterContext(mock.patch.object(saoluu, "SO_LAN_THU_KHOA", 3))
        khoa = self.dl / "bonao" / ".git" / "index.lock"
        # (a) git đang ghi: chờ, khóa mất thì nén
        khoa.write_bytes(b"")
        with mock.patch.object(saoluu.time, "sleep", side_effect=lambda _g: khoa.unlink()) as ngu:
            kq = saoluu.chay(self.dl, _ngay(0))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertEqual(ngu.call_count, 1)
        buoc = json.loads(self.n01("bonao")[-1]["ketqua_tungbuoc_json"])
        self.assertEqual(buoc["cho_khoa"], 1)
        self.assertNotIn(".git/index.lock", self.ten_trong(self.noi(0) / "bonao.zip"))
        # (b) khóa không mất sau 03 lần: thư mục 'loi', cả lượt 'loi', hồ sơ vẫn nén
        khoa.write_bytes(b"")
        with mock.patch.object(saoluu.time, "sleep") as ngu:
            kq = saoluu.chay(self.dl, _ngay(1))
        self.assertEqual(kq["ketqua"], "loi")
        self.assertEqual(ngu.call_count, 2)
        d = self.n01("bonao")[-1]
        self.assertEqual(d["ketqua"], "loi")
        self.assertIn("index.lock", json.loads(d["ketqua_tungbuoc_json"])["loi"])
        self.assertFalse((self.noi(1) / "bonao.zip").exists())
        self.assertTrue((self.noi(1) / "hoso.zip").exists())
        # (c) khóa sót quá 10 phút (git đã dừng, kho không đổi): nén, ghi khoa_cu
        cu = time.time() - saoluu.KHOA_CU_GIAY - 60
        os.utime(khoa, (cu, cu))
        with mock.patch.object(saoluu.time, "sleep") as ngu:
            kq = saoluu.chay(self.dl, _ngay(2))
        self.assertEqual((kq["ketqua"], ngu.call_count), ("xong_tren_may", 0))
        self.assertEqual(json.loads(self.n01("bonao")[-1]["ketqua_tungbuoc_json"])["khoa_cu"], 1)
        khoa.unlink()
        # (d) git ghi trong lúc nén (index đổi): nén lại, không giữ bản chụp lệch
        that, goi = saoluu._ghi_nen, []

        def ghi_giua(goc, tam):
            kq = that(goc, tam)
            goi.append(goc.name)
            if goc.name == "bonao" and goi.count("bonao") == 1:
                (goc / ".git" / "index").write_bytes(b"DIRC-gia-moi-hon")
            return kq
        with mock.patch.object(saoluu, "_ghi_nen", side_effect=ghi_giua), mock.patch.object(saoluu.time, "sleep"):
            kq = saoluu.chay(self.dl, _ngay(3))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertEqual(goi.count("bonao"), 2)
        with zipfile.ZipFile(self.noi(3) / "bonao.zip") as z:
            self.assertEqual(z.read(".git/index"), b"DIRC-gia-moi-hon")

    def test_pd72_don_03_ban(self):
        for n in range(4):
            saoluu.chay(self.dl, _ngay(n))
        goc = saoluu.thumuc_saoluu(self.dl)
        ngay = sorted(p.name for p in goc.iterdir() if p.is_dir() and len(p.name) == 10)
        self.assertEqual(ngay, [self.noi(n).name for n in (1, 2, 3)])   # GIU_SO_NGAY = 3, bản nén dọn cùng thư mục ngày
        for n in (1, 2, 3):
            self.assertTrue((self.noi(n) / "bonao.zip").exists())
        if not LA_WIN:
            self.assertEqual(self.quyen(goc), 0o700)
        # Drive bật + đã nối: bản nén chưa lên Drive giữ lại (chỉ tệp .mahoa), dòng chờ mất tệp thì xóa (QĐ279)
        self.drive_bat.return_value = True
        with mock.patch.object(drive, "dang_noi", return_value=True):
            for n in range(4, 8):
                saoluu.chay(self.dl, _ngay(n))
            cu = self.noi(4)
            self.assertEqual(sorted(p.name for p in cu.iterdir()),
                             sorted([f"{t}.sqlite3.mahoa" for t in ketnoi.CAC_FILE] + ["bonao.zip.mahoa", "hoso.zip.mahoa",
                                                                                     "chiase_tep.zip.mahoa"]))   # QĐ741
            self.assertIn(str(cu / "bonao.zip.mahoa"), saoluu._tep_dang_cho(self.dl))
            (cu / "bonao.zip.mahoa").unlink()
            saoluu.don_khi_khoidong(self.dl)
        self.assertNotIn(str(cu / "bonao.zip.mahoa"), saoluu._tep_dang_cho(self.dl))
        self.assertIn(str(cu / "hoso.zip.mahoa"), saoluu._tep_dang_cho(self.dl))

    def test_pd72_khoi_phuc(self):
        saoluu.chay(self.dl, _ngay(0))
        b = self.dl / "bonao"
        truoc = sorted(str(p.relative_to(b)) for p in b.rglob("*"))
        (b / "Quytac_Chung_AI" / "Loi.md").write_text("đã sửa sau sao lưu", encoding="utf-8")
        (b / "Them_Sau.md").write_text("thêm sau", encoding="utf-8")
        tep = self.noi(0) / "bonao.zip.mahoa"
        chu = {"vaitro": "chu", "nguoidung_id": "ND-thu"}
        with self.assertRaises(PermissionError):                      # QĐ598: chỉ Chủ
            saoluu.khoi_phuc_thumuc(tep, "bonao", {"vaitro": "nhanvien", "nguoidung_id": "ND-2"}, self.dl)
        with self.assertRaises(ValueError):
            saoluu.khoi_phuc_thumuc(tep, "tam_luot", chu, self.dl)
        bonao.xoa_dau_chimuc(self.dl)
        self.assertFalse(bonao.chimuc_cu(self.dl))
        kq = saoluu.khoi_phuc_thumuc(tep, "bonao", chu, self.dl)
        self.assertEqual(sorted(str(p.relative_to(b)) for p in b.rglob("*")), truoc)
        self.assertEqual((b / "Quytac_Chung_AI" / "Loi.md").read_text(encoding="utf-8"), "# Lõi quy tắc chung\n")
        self.assertEqual((b / "Quytac_Chung_AI" / ".ngung" / "Phuluc_Ngung.md").read_text(encoding="utf-8"), "phụ lục đã ngừng\n")
        self.assertEqual(kq["so_tep"], json.loads(self.n01("bonao")[-1]["ketqua_tungbuoc_json"])["so_tep"])
        self.assertTrue(bonao.chimuc_cu(self.dl))                    # C4: chỉ mục bộ não đánh dấu cũ
        self.assertFalse((b / bonao.TEP_CHIMUC_CU).exists())          # dấu nằm ngoài bonao/ (không vào kho git)
        if shutil.which("git"):
            self.assertTrue(bonao.hop_le(self.dl))                    # kho git bộ não chung còn hợp lệ
        if not LA_WIN:
            for p in [b, *b.rglob("*")]:
                self.assertEqual(self.quyen(p), 0o700 if p.is_dir() else 0o600, str(p))
        f04 = self.sql("Nhatky", "SELECT nguoi_id, ketqua, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'saoluu'"
                                 " AND lenhcon = 'khoi_phuc_thumuc' ORDER BY rowid")
        self.assertEqual(f04[-1][:2], ("ND-thu", "dat"))
        self.assertIn("bonao", f04[-1][2])
        # hồ sơ: khôi phục bản .zip trên máy (không mã hóa) cũng được; không đổi dấu chỉ mục
        bonao.xoa_dau_chimuc(self.dl)
        (self.dl / "hoso" / "0000001.md").unlink()
        saoluu.khoi_phuc_thumuc(self.noi(0) / "hoso.zip", "hoso", chu, self.dl)
        self.assertTrue((self.dl / "hoso" / "0000001.md").is_file())
        self.assertFalse(bonao.chimuc_cu(self.dl))
        # S08: chặn `..`, đường tuyệt đối, ổ đĩa, liên kết mềm – thư mục đích giữ nguyên, 0 tệp ghi ra ngoài
        hien = sorted(str(p.relative_to(b)) for p in b.rglob("*"))
        lienket = zipfile.ZipInfo("lienket")
        lienket.external_attr = (stat.S_IFLNK | 0o777) << 16
        for ten, sai in (("thoat", "../thoat_ra_ngoai.md"), ("tuyetdoi", "/tuyet_doi.md"), ("odia", "C:/o_dia.md"),
                         ("lienket", lienket), ("cham", "a/./b.md")):
            with self.subTest(ten):
                xau = self.dl / f"xau_{ten}.zip"
                with zipfile.ZipFile(xau, "w") as z:
                    z.writestr("Hop_Le.md", "trước mục xấu")
                    z.writestr(sai, "../../etc")
                with self.assertRaises(ValueError):
                    saoluu.khoi_phuc_thumuc(xau, "bonao", chu, self.dl)
                self.assertEqual(sorted(str(p.relative_to(b)) for p in b.rglob("*")), hien)
                self.assertFalse((self.dl / "thoat_ra_ngoai.md").exists())
                self.assertFalse(list(self.dl.glob(".bonao_khoiphuc_*")))   # thư mục tạm đã dọn
        self.assertEqual(self.sql("Nhatky", "SELECT count(*) FROM nhatky_thaotac WHERE lenhcon = 'khoi_phuc_thumuc'"
                                            " AND ketqua = 'loi'")[0][0], 5)

    def test_pd72_loi_thumuc(self):
        for n in range(3):
            saoluu.chay(self.dl, _ngay(n))
        that = saoluu._ghi_nen

        def hong(goc, tam):
            if goc.name == "bonao":
                raise OSError("đọc thư mục bộ não lỗi")
            return that(goc, tam)
        with mock.patch.object(saoluu, "_ghi_nen", side_effect=hong):
            kq = saoluu.chay(self.dl, _ngay(3))
        # C1: thư mục lỗi → cả lượt 'loi', giữ bản cũ (không dọn), hồ sơ vẫn nén, 07 tệp giữ
        self.assertEqual(kq["ketqua"], "loi")
        self.assertEqual({d["file_dulieu"]: d["ketqua"] for d in kq["file"]},
                         {**{t: "xong_tren_may" for t in ketnoi.CAC_FILE}, "bonao": "loi", "hoso": "xong_tren_may",
                          "chiase_tep": "xong_tren_may"})   # QĐ741
        self.assertTrue(self.noi(0).is_dir())                         # bản cũ nhất (ngày thứ 04 trở về trước) chưa dọn
        self.assertFalse(saoluu.da_co_hom_nay(self.dl, _ngay(3)))     # S03: thiếu bản nén → lượt sau chạy lại
        # lượt sau (lịch): 07 tệp đã đủ thì không chụp lại, chỉ nén thư mục còn thiếu
        kq = saoluu.chay(self.dl, _ngay(3))
        self.assertEqual(kq["ketqua"], "xong_tren_may")
        self.assertEqual([d["file_dulieu"] for d in kq["file"]], ["bonao"])
        self.assertTrue(saoluu.da_co_hom_nay(self.dl, _ngay(3)))
        self.assertFalse(self.noi(0).exists())                        # lượt đạt thì dọn như cũ
        self.assertEqual(len(self.n01("Dulieu_Chinh")), 4)            # 04 ngày, mỗi ngày 01 lần chụp
        # 07 tệp lỗi: cả lượt dừng như cũ, không nén thư mục
        that_mo = ketnoi.mo

        def mo_hong(ten, thumuc=None):
            if ten == "Viecnen":
                raise OSError("mở tệp lỗi")
            return that_mo(ten, thumuc)
        with mock.patch.object(saoluu.ketnoi, "mo", side_effect=mo_hong):
            kq = saoluu.chay(self.dl, _ngay(4))
        self.assertEqual(kq["ketqua"], "loi")
        self.assertFalse([d for d in kq["file"] if d["file_dulieu"] in ("bonao", "hoso")])
        self.assertFalse(list(self.noi(4).glob("*.zip")))
        # S12: bài chỉ ghi trong thư mục tạm
        self.assertNotEqual(ketnoi.thumuc_dulieu(), Path("/dulieu"))


if __name__ == "__main__":
    unittest.main()
