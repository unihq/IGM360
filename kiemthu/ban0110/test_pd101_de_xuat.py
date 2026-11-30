"""Bài kiểm 0.11.0 P21 – T4-02 [DL] (PD101, PD102, PD103; QĐ711 (1), (2); QĐ712; D5, D9; QA F1, F5; CDA QD712-DL;
CPO đính chính (2): đề xuất kỹ năng từ Trò chuyện ghi `tam_luot/_dexuat_kynang/`, tách khỏi `_dexuat_sua/` của màn 27).

- PD101: khối kỹ năng AI soạn → kiểm khuôn như "Tải tệp lên" + 06 loại máy tự sửa (D9); `kieu` phải là `kynang`; `ma` có bản
  đang dùng → nâng cấp (ghi `phienban` gốc + SHA-256 thân gốc), không → tạo mới; nâng cấp AI bỏ trống `ten` / `mota` / `khinao`
  → máy điền từ bản đang dùng (D5). 0 lệnh ghi G13 khi tạo đề xuất.
- PD102: tệp 600, `nguon_dx` 'trochuyen', `het_han` = tạo + 72 giờ, đọc hạn từ tệp (mở lại module vẫn đọc được).
- PD103: `don_tam_luot` dọn TỪNG TỆP `_dexuat_kynang/` quá hạn, không xóa cả cây; vòng 30 phút `_dexuat_sua` không đụng.
- F1: `--settings` có luật CÓ TÊN cho 02 thư mục đề xuất; móc Write / Edit vào 02 thư mục → `deny`.
Tệp mẫu là chữ giả viết riêng cho bài kiểm.
"""
import hashlib
import importlib
import json
import os
import time
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p12 import NenP12, bo_kieu
from kiemthu.ban0110.khung_p7 import tep_kynang
from maychu.dulieu import muigio
from maychu.hethong.mohinh import congai, kynang, loidan, moc_duyet, quytac

GIO = 3600


def khoi(**kw) -> str:
    return tep_kynang(**kw)


class NenDX(NenP12):
    def tao(self, chu, bay=None, canh_bao=None):
        return kynang.de_xuat_tu_trochuyen(chu, self.ng, hoithoai_id="HT01", tin_id="TIN01", canh_bao=canh_bao,
                                           thumuc=self.dl, bay=bay)

    def thu_kn(self) -> Path:
        return self.dl / "tam_luot" / loidan.DEXUAT_KYNANG

    def tep_dx(self, ma_dx) -> dict:
        return json.loads((self.thu_kn() / f"{ma_dx}.json").read_text(encoding="utf-8"))

    def tai_ban(self, **kw):
        kq = kynang.tai_len(tep_kynang(**kw).encode("utf-8"), self.ng, self.dl)
        self.assertNotIn("loi", kq, kq)
        return kq


class KiemPD101(NenDX):
    def test_pd101_de_xuat_tao_moi(self):
        # (a) `ma` mới → tạo mới, không có `phienban` gốc
        kq = self.tao(khoi(ma="bao-cao-moi", ten="Báo cáo mới"))
        self.assertEqual(kq["kieu_dx"], "moi")
        self.assertEqual(kq["so_loi"], 0)
        d = self.tep_dx(kq["ma_dx"])
        self.assertEqual(d["ma"], "bao-cao-moi")
        self.assertEqual(d["kieu_dx"], "moi")
        self.assertIsNone(d["phienban_goc"])
        self.assertIsNone(d["bam_goc"])
        self.assertEqual(d["hoithoai_id"], "HT01")
        self.assertEqual(d["tin_id"], "TIN01")
        self.assertEqual(d["nguoi_id"], self.ng)

    def test_pd101_de_xuat_nang_cap_bam_goc(self):
        # (b) `ma` có bản 03 → nâng cấp, `phienban` gốc 3, băm = SHA-256 thân bản 03
        for i in (1, 2, 3):
            self.tai_ban(ma="phan-tich-thu", than=f"# Phân tích thử\n\nBước {i}.\n")
        dang = kynang.ban_dang_dung("phan-tich-thu", self.dl)
        self.assertEqual(dang["phienban"], 3)
        kq = self.tao(khoi(ma="phan-tich-thu", than="# Phân tích thử\n\nBước mới.\n"))
        d = self.tep_dx(kq["ma_dx"])
        self.assertEqual(d["kieu_dx"], "nangcap")
        self.assertEqual(d["phienban_goc"], 3)
        self.assertEqual(d["bam_goc"], hashlib.sha256(dang["noidung"].encode("utf-8")).hexdigest())

    def test_pd101_de_xuat_kieu_khac_khong_tep(self):
        # (c) `kieu: phuluc` → lỗi khuôn, 0 tệp đề xuất
        kq = self.tao(khoi(ma="PL-THU-09", kieu="phuluc"))
        self.assertIsNone(kq.get("ma_dx"))
        self.assertGreater(kq["so_loi"], 0)
        self.assertTrue(any(x["ma_loi"] == "kieu_khong_phai_kynang" for x in kq["loi"]), kq["loi"])
        self.assertFalse(self.thu_kn().exists() and any(self.thu_kn().iterdir()))

    def test_pd101_de_xuat_loi_khuon_tren_the(self):
        # (d) thân 12.001 ký tự; (h) `ma: Phan-tich`; F5: `mota` > 150, thiếu hẳn `khinao` khi tạo mới → lỗi khuôn trên thẻ
        ca = {"than_dai": khoi(ma="dai-qua", than="x" * 12_001),
              "ma_sai": khoi(ma="Phan-tich"),
              "mota_dai": khoi(ma="mota-dai", mota="m" * 151),
              "thieu_khinao": "\n".join(x for x in khoi(ma="thieu-kn").split("\n") if not x.startswith("khinao:"))}
        for mong, chu in ca.items():
            with self.subTest(mong):
                kq = self.tao(chu)
                self.assertTrue(kq["ma_dx"])                                     # có tệp – thẻ hiện lỗi, nút Lưu tắt
                self.assertGreater(kq["so_loi"], 0)
                d = self.tep_dx(kq["ma_dx"])
                self.assertIn(mong, [x["ma_loi"] for x in d["loi"]])
                self.assertTrue(all("cach_sua" in x for x in d["loi"]))           # PD39: mỗi dòng lỗi kèm "Cách sửa"

    def test_pd101_de_xuat_khong_ghi_g13(self):
        # (e) 0 lệnh ghi G13 khi tạo đề xuất (tạo mới + nâng cấp)
        self.tai_ban(ma="phan-tich-thu")
        truoc = (len(self.g13("phan-tich-thu")), len(self.g13("bao-cao-moi")))
        self.tao(khoi(ma="bao-cao-moi"))
        self.tao(khoi(ma="phan-tich-thu", than="# Khác\n\nBước khác.\n"))
        self.assertEqual((len(self.g13("phan-tich-thu")), len(self.g13("bao-cao-moi"))), truoc)
        self.assertEqual(self.f04("kynang")[-1][1], "tai_len")                    # F04 không thêm dòng khi tạo đề xuất

    def test_pd101_de_xuat_d5_dien_truong(self):
        # (f) D5: nâng cấp, AI bỏ trống `khinao` / `mota` / `ten` → điền từ bản đang dùng; tạo mới thiếu `khinao` → lỗi (ở ca (d))
        kn = "Hành động – soát · Đối tượng – kho · Cách làm – từng bước"
        self.tai_ban(ma="phan-tich-thu", ten="Tên đang dùng", mota="Mô tả đang dùng.", khinao=kn)
        chu = "\n".join(x for x in khoi(ma="phan-tich-thu", than="# B\n\nBước 9.\n").split("\n")
                        if not x.startswith(("khinao:", "mota:", "ten:")))
        kq = self.tao(chu.replace("---\n", "---\nten:\n", 1))                       # `ten:` rỗng cũng là bỏ trống
        self.assertEqual(kq["so_loi"], 0, kq)
        t = quytac.doc_dau_tep(self.tep_dx(kq["ma_dx"])["chu"])["truong"]
        self.assertEqual(t["khinao"][0], kn)
        self.assertEqual(t["mota"][0], "Mô tả đang dùng.")
        self.assertEqual(t["ten"][0], "Tên đang dùng")
        self.assertEqual(sorted(self.tep_dx(kq["ma_dx"])["dien_tu_ban_dang"]), ["khinao", "mota", "ten"])

    def test_pd101_de_xuat_d9_may_tu_sua(self):
        # (g) D9: khối thiếu `kieu` khi `ma` đã có → máy tự sửa, đề xuất có danh sách `da_sua`
        self.tai_ban(ma="phan-tich-thu")
        kq = self.tao(bo_kieu(khoi(ma="phan-tich-thu", than="# Sửa\n\nBước sửa.\n")))
        self.assertEqual(kq["so_loi"], 0, kq)
        self.assertIn("thieu_kieu", kq["da_sua"])
        d = self.tep_dx(kq["ma_dx"])
        self.assertIn("thieu_kieu", d["da_sua"])
        self.assertEqual(quytac.doc_dau_tep(d["chu"])["truong"]["kieu"][0], "kynang")
        self.assertNotIn("kieu:", d["goc"])                                            # bản AI giữ nguyên để so trước / sau

    def test_pd101_de_xuat_canh_bao_luu_tep(self):
        kq = self.tao(khoi(ma="co-canh-bao"), canh_bao=[{"loai": "tep_dinh_kem"}])
        self.assertEqual(self.tep_dx(kq["ma_dx"])["canh_bao"], [{"loai": "tep_dinh_kem"}])
        self.assertEqual(kq["canh_bao"], [{"loai": "tep_dinh_kem"}])


class KiemPD102(NenDX):
    def test_pd102_truong_dexuat(self):
        t = time.time()
        kq = self.tao(khoi(ma="bao-cao-moi"), bay=t)
        p = self.thu_kn() / f"{kq['ma_dx']}.json"
        self.assertTrue(p.is_file())
        self.assertEqual(p.parent.name, "_dexuat_kynang")
        self.assertFalse((self.dl / "tam_luot" / loidan.DEXUAT_SUA / p.name).exists())
        d = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(d["nguon_dx"], "trochuyen")
        self.assertEqual(d["het_han"], muigio.tu_so_giay(t + 72 * GIO))
        self.assertEqual(d["tao_luc"], muigio.tu_so_giay(t))
        if os.name != "nt":
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(kynang.HAN_DX_KN, 72 * GIO)
        # màn 27 không đọc được tệp của Trò chuyện và ngược lại
        self.assertIsNone(quytac.doc_de_xuat(kq["ma_dx"], self.dl))

    def test_pd102_khoi_dong_lai(self):
        # đề xuất 10 phút tuổi, mở lại module (như khởi động lại máy chủ) → đọc từ tệp, vẫn còn hạn
        t = time.time()
        kq = self.tao(khoi(ma="bao-cao-moi"), bay=t - 600)
        importlib.reload(kynang)
        d = kynang.doc_dx_kynang(kq["ma_dx"], self.dl, bay=t)
        self.assertEqual(d["ma"], "bao-cao-moi")
        self.assertFalse(d.get("qua_han"))
        # 72 giờ + 01 phút → quá hạn theo `het_han` trong tệp
        self.assertTrue(kynang.doc_dx_kynang(kq["ma_dx"], self.dl, bay=t - 600 + 72 * GIO + 60)["qua_han"])
        self.assertIsNone(kynang.doc_dx_kynang("../x", self.dl))
        self.assertIsNone(kynang.doc_dx_kynang(kq["ma_dx"], self.dl, nguoi_id="NGUOIKHAC"))


class KiemPD103(NenDX):
    def test_pd103_don_dexuat(self):
        t = time.time()
        cu = self.tao(khoi(ma="cu-qua"), bay=t - 73 * GIO)["ma_dx"]
        moi = self.tao(khoi(ma="con-han"), bay=t - GIO)["ma_dx"]
        kn = self.thu_kn()
        self.assertTrue((kn / f"{cu}.json").exists())
        hong = kn / "hong.json"
        hong.write_text("{", encoding="utf-8")
        os.utime(hong, (t - 73 * GIO, t - 73 * GIO))
        con_hong = kn / "hong_moi.json"
        con_hong.write_text("{", encoding="utf-8")
        cu4 = t - 4 * 86400
        os.utime(kn, (cu4, cu4))                                                     # thư mục cũ 04 ngày vẫn không xóa cả cây
        luot = loidan.tao_thumuc(self.dl / "tam_luot" / "LUOTCU01")
        os.utime(luot, (cu4, cu4))
        so = loidan.don_tam_luot(self.dl, bay=t)
        self.assertFalse((kn / f"{cu}.json").exists())
        self.assertTrue((kn / f"{moi}.json").exists())
        self.assertFalse(hong.exists())                                              # tệp hỏng: theo giờ sửa > 72 giờ
        self.assertTrue(con_hong.exists())
        self.assertTrue(kn.is_dir())
        self.assertFalse(luot.exists())                                              # thư mục lượt thường vẫn dọn như cũ
        self.assertEqual(so, 3)
        # vòng 30 phút của màn 27 không đụng thư mục đề xuất kỹ năng
        self.assertEqual(quytac.don_de_xuat(self.dl, bay=t + 80 * GIO), 0)
        self.assertTrue((kn / f"{moi}.json").exists())

    def test_pd103_don_dexuat_theo_het_han(self):
        # hạn đọc từ `het_han` trong tệp, không theo giờ sửa tệp
        t = time.time()
        ma = self.tao(khoi(ma="con-han"), bay=t - GIO)["ma_dx"]
        p = self.thu_kn() / f"{ma}.json"
        os.utime(p, (t - 80 * GIO, t - 80 * GIO))
        loidan.don_tam_luot(self.dl, bay=t)
        self.assertTrue(p.exists())
        loidan.don_tam_luot(self.dl, bay=t + 72 * GIO)
        self.assertFalse(p.exists())

    def test_pd103_chan_dexuat(self):
        # F1: luật CÓ TÊN cho 02 thư mục đề xuất (không trông vào vòng "mục khác"), có cả khi thư mục chưa có
        luot_dir = loidan.tao_thumuc(self.dl / "tam_luot" / "LUOT0001")
        for ghi in (False, True):
            with self.subTest(ghi_tep=ghi):
                cd = json.loads(Path(congai._caidat_claude(luot_dir, ghi_tep=ghi)).read_text(encoding="utf-8"))
                deny = cd["permissions"]["deny"]
                for con in (loidan.DEXUAT_KYNANG, loidan.DEXUAT_SUA):
                    doc = [x for x in deny if x.startswith("Read(") and x.rstrip(")").endswith(f"tam_luot/{con}/**")]
                    self.assertEqual(len(doc), 1, (con, deny))
                    sua = [x for x in deny if x.startswith("Edit(") and x.rstrip(")").endswith(f"tam_luot/{con}/**")]
                    self.assertEqual(len(sua), 1 if ghi else 0, (con, deny))
        self.assertIn(loidan.DEXUAT_KYNANG, congai.TAM_CO_TEN)
        self.assertIn(loidan.DEXUAT_SUA, congai.TAM_CO_TEN)
        # móc: Write / Edit vào 02 thư mục → deny (nhóm "không bao giờ"); `_kynang/` của lượt vẫn chặn ghi (QĐ711 (2))
        dau = loidan.tao_thumuc(self.dl / "tam_luot" / loidan.DUYET / "LUOT0001")
        dich = [str(self.dl / "tam_luot" / loidan.DEXUAT_KYNANG / "x.json"),
                str(self.dl / "tam_luot" / loidan.DEXUAT_SUA / "x.json"),
                str(luot_dir / moc_duyet.KYNANG / "a.md")]
        for i, duong in enumerate(dich):
            for ten in ("Write", "Edit"):
                with self.subTest(duong=duong, ten=ten):
                    ra = moc_duyet.chay([str(dau), str(luot_dir)], json.dumps({
                        "tool_name": ten, "tool_use_id": f"tu{i}{ten}", "cwd": str(luot_dir),
                        "tool_input": {"file_path": duong, "content": "x"}}))
                    self.assertEqual(json.loads(ra)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_pd103_chan_dexuat_khong_lap(self):
        # 02 thư mục có thật lúc mở lượt → vẫn đúng 01 luật mỗi thư mục (không lặp do vòng "mục khác")
        for con in (loidan.DEXUAT_KYNANG, loidan.DEXUAT_SUA):
            loidan.tao_thumuc(self.dl / "tam_luot" / con)
        luot_dir = loidan.tao_thumuc(self.dl / "tam_luot" / "LUOT0002")
        with mock.patch.object(congai, "_thumuc_dangnhap", return_value=[]):
            deny = json.loads(Path(congai._caidat_claude(luot_dir)).read_text(encoding="utf-8"))["permissions"]["deny"]
        for con in (loidan.DEXUAT_KYNANG, loidan.DEXUAT_SUA):
            self.assertEqual(sum(1 for x in deny if x.rstrip(")").endswith(f"tam_luot/{con}/**")), 1, deny)
