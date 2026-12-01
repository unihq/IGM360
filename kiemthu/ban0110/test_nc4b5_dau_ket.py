"""Bài kiểm 0.11.0 P21 – N-C4b-5 [DL] (QA LUOTA-C4B ghi nhận; CPO C4B-DONG, N-C4b-5-CHOT; CDA phiếu 18 mục 16.8 cách A).

Lưu ghi G13 xong mà ghi tin kết quả H08 lỗi → trước đây thẻ / A40 ra 410 "hết hạn" dù kỹ năng đã lưu. Nay:
tệp dấu `_dexuat_kynang/<ma_dx>.ket.json` {ma_dx, ket, ma, phienban, luc, hoithoai_id} ghi NGAY sau G13 (Lưu) / sau khi giữ
tệp (Từ chối), TRƯỚC F04 và H08; ghi tin kết quả xong mới xóa. F04 / H08 lỗi → 200 + K10, `tin` null, giữ tệp dấu.
Đọc (xem cuộc, A40–A42, dọn 03 ngày) → ghi bù 01 tin kết quả (`bu` true, 01 giao dịch Bot) rồi xóa tệp dấu; A40–A42 → 404 K18.
Đường chỉ đọc (`lichsu._gan_k22`, `dx_con_han`) không ghi bù, dùng tệp dấu. 07 ca (a)–(g) theo phiếu 18 mục 16.8 (5).
CLI giả, 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import os
import sqlite3
import threading
import time
from unittest import mock

from kiemthu.ban0110.test_pd106_luu_kynang import K10, NenLuu, khoi
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import kynang, lichsu, loidan, trochuyen
from maychu.web import api

K22_LUU = "Kỹ năng {ma}: người dùng đã lưu bản {n}"   # TAM P21-CHU – chờ anh chốt (QĐ648)
K22_TUCHOI = "Kỹ năng {ma}: người dùng đã từ chối đề xuất"   # TAM P21-CHU – chờ anh chốt (QĐ648)


def loi_h08(*a, **k):
    raise sqlite3.OperationalError("database is locked")


class NenDau(NenLuu):
    def dau(self, ma_dx):
        return kynang.thumuc_dx_kynang(self.dl) / f"{ma_dx}.ket.json"

    def ket(self, ht) -> list:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            ds = [json.loads(r[0]) for r in cn.execute(
                "SELECT phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json IS NOT NULL ORDER BY rowid",
                (ht,))]
        finally:
            cn.close()
        return [p for p in ds if p.get("loai") == trochuyen.PHU_KET_DXK]

    def so_tin(self, ht) -> int:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT COUNT(*) FROM tinnhan WHERE hoithoai_id = ?", (ht,)).fetchone()[0]
        finally:
            cn.close()

    def luu_loi(self, ma="dau-ket"):
        ht, ma_dx = self.de_xuat(khoi(ma=ma))
        with mock.patch.object(trochuyen, "ghi_ket_dxk", side_effect=loi_h08):
            kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        return ht, ma_dx, kq

    def the(self, ht, ma_dx) -> dict:
        x = trochuyen.xem(ht, self.ng, self.dl)
        return next(t for t in x["tinnhan"] if (t.get("phu") or {}).get("loai") == trochuyen.PHU_DXK
                    and t["phu"].get("ma_dx") == ma_dx)["dxk"]


class KiemNC4b5(NenDau):
    def test_nc4b5_a_luu_h08_loi_van_200(self):
        ht, ma_dx, kq = self.luu_loi()
        self.assertEqual(api._dxk_ket_qua(kq), kq)                                  # 200, không 404 / 409 / 410 / 422
        self.assertEqual((kq["ban"], kq["chu"], kq["tin"]), (1, K10.format(tên="Soạn thử", n=1), None))
        self.assertEqual(len(self.g13("dau-ket")), 1)
        d = json.loads(self.dau(ma_dx).read_text(encoding="utf-8"))
        self.assertEqual({k: d[k] for k in ("ma_dx", "ket", "ma", "phienban", "hoithoai_id")},
                         {"ma_dx": ma_dx, "ket": "luu", "ma": "dau-ket", "phienban": 1, "hoithoai_id": ht})
        self.assertTrue(d["luc"])
        if os.name == "posix":
            self.assertEqual(self.dau(ma_dx).stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.ket(ht), [])                                           # 0 tin kết quả
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertFalse(kynang.dx_con_han(ma_dx, self.dl))                         # có tệp dấu → không còn chờ

    def test_nc4b5_b_xem_ghi_bu(self):
        ht, ma_dx, _ = self.luu_loi()
        self.assertEqual(self.the(ht, ma_dx), {"trangthai": "da_luu", "phienban": 1})
        k = self.ket(ht)
        self.assertEqual(len(k), 1)
        self.assertEqual({x: k[0][x] for x in ("ma_dx", "ket", "ma", "phienban", "bu")},
                         {"ma_dx": ma_dx, "ket": "luu", "ma": "dau-ket", "phienban": 1, "bu": True})
        self.assertFalse(self.dau(ma_dx).exists())
        self.the(ht, ma_dx)
        self.assertEqual(len(self.ket(ht)), 1)                                      # đọc lại: 0 tin bù thêm

    def test_nc4b5_c_xem_song_song_mot_tin_bu(self):
        ht, ma_dx, _ = self.luu_loi()
        rao = threading.Barrier(2)
        kq = []

        def doc():
            rao.wait()
            kq.append(self.the(ht, ma_dx))
        ds = [threading.Thread(target=doc) for _ in range(2)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(30)
        self.assertEqual(kq, [{"trangthai": "da_luu", "phienban": 1}] * 2)
        self.assertEqual(len(self.ket(ht)), 1)
        self.assertFalse(self.dau(ma_dx).exists())

    def test_nc4b5_c2_anh_chup_truoc_khi_luong_khac_bu(self):   # GitHub 4211e3a: luồng B chụp tin TRƯỚC khi luồng A ghi bù + xóa
        ht, ma_dx, _ = self.luu_loi()                                                # tệp dấu → B không được ra "het_han" (xác định, 0 luồng)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            anh = [{"vai": r[0], "phu": trochuyen._doc_phu(r[1])} for r in cn.execute(
                "SELECT vai, phu_json FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid", (ht,))]
        finally:
            cn.close()
        self.assertTrue(trochuyen.bu_ket_dxk(ma_dx, self.dl))                        # luồng A: ghi bù, COMMIT, xóa tệp dấu
        self.assertFalse(self.dau(ma_dx).exists())
        trochuyen._trangthai_dxk(anh, self.dl, hoithoai_id=ht)                        # luồng B: ảnh chụp cũ (0 tin kết quả)
        the = next(t for t in anh if (t.get("phu") or {}).get("loai") == trochuyen.PHU_DXK)
        self.assertEqual(the["dxk"], {"trangthai": "da_luu", "phienban": 1})

    def test_nc4b5_c3_doc_lai_chi_trong_cuoc(self):   # CDA N-NC4B5-1 (phiếu 18 mục 16.13): đọc lại chỉ trong cuộc của thẻ
        ht, ma_dx = self.de_xuat(khoi(ma="het-that"))
        self.tep(ma_dx).unlink()                                                     # hết hạn thật: tệp đề xuất đã dọn, 0 kết quả
        ht2, _ = self.de_xuat(khoi(ma="cuoc-khac"))
        cn = ketnoi.mo("Bot", self.dl)
        try:                                                                          # tin kết quả CÙNG ma_dx nằm ở cuộc KHÁC
            trochuyen._ghi_tin(cn, ht2, "hethong", "x", phu={"loai": trochuyen.PHU_KET_DXK, "ma_dx": ma_dx, "ket": "luu", "phienban": 9})
        finally:
            cn.close()
        self.assertEqual(self.the(ht, ma_dx), {"trangthai": "het_han"})
        anh = [{"vai": "hethong", "phu": {"loai": trochuyen.PHU_DXK, "ma_dx": ma_dx}}]
        trochuyen._trangthai_dxk(anh, self.dl)                                        # không biết cuộc → không đọc lại (0 quét cả bảng)
        self.assertEqual(anh[0]["dxk"], {"trangthai": "het_han"})

    def test_nc4b5_d_a40_a41_a42_co_dau_404(self):
        for ham in (kynang.xem_de_xuat_trochuyen, kynang.luu_de_xuat_trochuyen, kynang.tuchoi_de_xuat_trochuyen):
            with self.subTest(ham=ham.__name__):
                ht, ma_dx, _ = self.luu_loi(ma="dau-" + ham.__name__[:3])
                self.assertEqual(ham(ma_dx, self.ng, self.dl), {"khong_co": True})   # 404 K18, không 410
                self.assertEqual([x["ket"] for x in self.ket(ht)], ["luu"])         # đã ghi bù
                self.assertFalse(self.dau(ma_dx).exists())
                self.assertEqual(len(self.g13("dau-" + ham.__name__[:3])), 1)       # 0 bản thêm

    def test_nc4b5_e_lich_su_chi_doc(self):
        ht, ma_dx, _ = self.luu_loi()
        n = self.so_tin(ht)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            goi = lichsu.doc_goi(cn, ht, thumuc=self.dl)
        finally:
            cn.close()
        chu = json.dumps(goi, ensure_ascii=False)
        self.assertEqual(chu.count(K22_LUU.format(ma="dau-ket", n=1)), 1)
        self.assertNotIn("đề xuất đã hết hạn", chu)
        self.assertEqual(self.so_tin(ht), n)                                         # 0 lệnh ghi
        self.assertTrue(self.dau(ma_dx).exists())                                    # không ghi bù, không xóa

    def test_nc4b5_f_tu_choi_h08_loi(self):
        ht, ma_dx = self.de_xuat(khoi(ma="dau-tc"))
        with mock.patch.object(trochuyen, "ghi_ket_dxk", side_effect=loi_h08):
            kq = kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual(api._dxk_ket_qua(kq), {"tin": None})
        d = json.loads(self.dau(ma_dx).read_text(encoding="utf-8"))
        self.assertEqual((d["ket"], d["phienban"]), ("tuchoi", None))
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertEqual(self.ket(ht), [])
        self.assertEqual(self.the(ht, ma_dx), {"trangthai": "tu_choi"})
        k = self.ket(ht)
        self.assertEqual([(x["ket"], x["bu"]) for x in k], [("tuchoi", True)])
        self.assertNotIn("phienban", k[0])
        self.assertFalse(self.dau(ma_dx).exists())
        self.assertEqual(self.g13("dau-tc"), [])

    def test_nc4b5_g_don_ba_ngay_bu_roi_xoa(self):
        ht, ma_dx, _ = self.luu_loi()
        cu = time.time() - loidan.GIU_GIAY - 60
        os.utime(self.dau(ma_dx), (cu, cu))
        loidan.don_tam_luot(self.dl)
        self.assertEqual([(x["ket"], x["bu"]) for x in self.ket(ht)], [("luu", True)])   # bù TRƯỚC khi xóa
        self.assertFalse(self.dau(ma_dx).exists())
        # tệp dấu mới (chưa quá 03 ngày) → dọn không đụng
        ht2, ma_dx2, _ = self.luu_loi(ma="dau-moi")
        loidan.don_tam_luot(self.dl)
        self.assertTrue(self.dau(ma_dx2).exists())
        self.assertEqual(self.ket(ht2), [])


class KiemNC4c(NenDau):
    """CDA SOAT-C4c-KQ (phiếu 18 mục 16.9): N-C4c-1 – ghi tin kết quả và ghi bù dùng 01 hàm chung, 01 giao dịch, đã có tin cùng
    `ma_dx` thì trả tin đó; N-C4c-2 – tệp dấu thiếu `hoithoai_id` coi là hỏng, dọn xóa."""

    def test_nc4c1_xem_chen_khe_mot_tin(self):
        for ham, ket in ((kynang.luu_de_xuat_trochuyen, "luu"), (kynang.tuchoi_de_xuat_trochuyen, "tuchoi")):
            with self.subTest(ket=ket):
                ht, ma_dx = self.de_xuat(khoi(ma="chen-" + ket))
                goc = trochuyen.ghi_ket_dxk

                def chen(d, *a, **k):   # đã ghi tệp dấu, CHƯA ghi H08 → 01 lần xem cuộc chen vào (ghi bù) ngay trước
                    self.assertTrue(self.dau(ma_dx).exists())
                    self.the(ht, ma_dx)
                    return goc(d, *a, **k)
                with mock.patch.object(trochuyen, "ghi_ket_dxk", side_effect=chen):
                    kq = ham(ma_dx, self.ng, self.dl)
                k = self.ket(ht)
                self.assertEqual(len(k), 1)                                           # đúng 01 tin kết quả
                self.assertEqual((k[0]["ket"], k[0]["bu"]), (ket, True))
                self.assertEqual(kq["tin"]["phu"]["ma_dx"], ma_dx)                     # trả tin đã có
                self.assertFalse(self.dau(ma_dx).exists())
                self.assertEqual(self.the(ht, ma_dx)["trangthai"], "da_luu" if ket == "luu" else "tu_choi")

    def test_nc4c2_dau_thieu_cuoc_don_xoa(self):
        ht, ma_dx, _ = self.luu_loi()
        p = self.dau(ma_dx)
        d = json.loads(p.read_text(encoding="utf-8"))
        del d["hoithoai_id"]
        p.write_text(json.dumps(d), encoding="utf-8")
        self.assertIsNone(kynang.doc_dau_ket(ma_dx, self.dl))
        cu = time.time() - loidan.GIU_GIAY - 60
        os.utime(p, (cu, cu))
        loidan.don_tam_luot(self.dl)
        self.assertFalse(p.exists())                                                  # hỏng → xóa, không giữ mãi
