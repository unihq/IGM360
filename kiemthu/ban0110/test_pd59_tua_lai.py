"""Bài kiểm 0.11.0 P16 T7-02 – PD59 tua lại, phía máy chủ [DL] (QĐ450; BV #19; CDA Bando mục 9 bảng 13 bước + phiếu 23 mục
38.1 L-P16-1…7, 38.4 điểm 4; Tasklist_0110 cụm ⑦ T7-02).

D = tin hỏi được chọn + mọi tin sau (thứ tự số giây của `luc`, rowid). `trochuyen.tua_lai(tin_id, nguoidung_id)`:
- Bước 0: tin không có / cuộc người khác / cuộc Đã xóa → LookupError (404, L-P16-6); tin không phải `nguoi` → ValueError (400);
  lượt đang chạy (sổ bộ nhớ hoặc G02 `dangchay`), tin xin duyệt còn chờ (L-P16-5), đang chờ kiểm sau cập nhật
  (`antoan.dang_cho_kiem`) → BiChan (409).
- Bước 1: H20 `tacdong_ai` gắn tin ∈ D → BiChan 'tacdong' (409), không xóa gì.
- Bước 2–9: 01 giao dịch (`secure_delete`): H07 bản tóm trỏ D → trống; H18 mốc ∈ D: link sống dời về tin cuối còn lại (hết tin →
  thu hồi), link đã thu hồi → mốc trống (L-P16-1); H13, H21 của D; chỉ mục tìm chữ; H08; H11 (theo `giongnoi_id` + `tin_id`).
  Lỗi giữa chừng → ROLLBACK, 0 dòng, 0 tệp mất.
- Bước 10 (sau COMMIT): `chiase_tep/*/<tin>_*` của D (L-P16-2), thư mục link vừa thu hồi; thư mục lượt + `_duyet` của các lượt
  thuộc D (L-P16-3); tệp đề xuất + dấu kỹ năng `ma_dx` ∈ D (L-P16-4); H14 + tệp phiên của cuộc (L-P16-5).
- Bước 11: sự kiện lượt thuộc D bỏ khỏi `_DA_XONG`. Bước 12: F04 01 dòng (cuộc, số tin, số tệp – không nội dung).
- A24 `POST /api/trochuyen/tin/{tin_id}/tualai` → 200 {"da_xoa": n} · 400 · 404 · 409.
- NÊN CDA 38.4: `xoa_vinh_vien` (409) và `don_cuoc_da_xoa` (bỏ qua) cũng chặn khi đang chờ kiểm sau cập nhật.
L-P16-7 (bản sao lưu `chiase_tep` không xóa được) là ghi chú cho câu xác nhận – không có bài kiểm.
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import unittest
import os
import uuid
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p14_maychu import H, NenP14, gio
from maychu.dulieu import ketnoi, maso
from maychu.hethong import antoan, capnhat
from maychu.hethong.mohinh import chiase, kynang, loidan, luot, phien_cli, trochuyen

CHU_DANG_CHAY = "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi tua lại."   # QĐ750 (anh 04/12/2026 23:24)


class NenTua(NenP14):
    def setUp(self):
        super().setUp()
        self.addCleanup(lambda: [luot._DA_XONG.pop(k, None) for k in list(luot._DA_XONG)])

    def bot(self, sql, *ts):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute(sql, ts).fetchall()
        finally:
            cn.close()

    def lam_luot(self, ht, tin_hoi) -> str:
        """01 lượt đã xong: G02 'xong' (tin hỏi), thư mục lượt có tệp + `_lichsu/`, thư mục `_duyet`, sự kiện trong `_DA_XONG`."""
        ma = maso.tao()
        self.assertIsNone(luot.mo_g02(ma, ht, tin_hoi, self.dl))
        luot.dong_g02(ma, "xong", thumuc=self.dl)
        d = loidan.tao_thumuc(loidan.thumuc_luot(ma, self.dl))
        (d / "bao.txt").write_text("abc", encoding="utf-8")
        loidan.tao_thumuc(d / "_lichsu")
        (d / "_lichsu" / "goc.json").write_text("{}", encoding="utf-8")
        dd = loidan.tao_thumuc(loidan.thumuc_duyet(ma, self.dl))
        (dd / "dau.json").write_text("{}", encoding="utf-8")
        lt = luot.Luot(ma, ht, self.ng)
        luot.vao_so(lt)
        luot.roi_so(lt)
        return ma

    def dung(self) -> dict:
        """Cuộc 07 tin: t0, a0 (giữ) · t1 (chọn), a1, s1 (thẻ đề xuất), t2, a2 (xóa). Mọi bảng / tệp gắn cả phần giữ lẫn phần xóa."""
        ht = self.cuoc("Cuộc tua")
        t0 = self.tin(ht, "Câu trước")
        a0 = self.tin(ht, "Trả lời trước", "ai", tra_loi_cho=t0, tep=[{"ten": "giu.txt", "co": 3}])
        l0 = self.lam_luot(ht, t0)
        t1 = self.tin(ht, "Câu tua có đơnhàngtua")
        l1 = self.lam_luot(ht, t1)
        a1 = self.tin(ht, "Trả lời tua", "ai", tra_loi_cho=t1, phu={"luot_goc": l1}, tep=[{"ten": "bao.txt", "co": 3}])
        dx = kynang.thumuc_dx_kynang(self.dl)
        dx.mkdir(parents=True, exist_ok=True)
        mx, my = maso.tao(), maso.tao()
        s1 = self.tin(ht, "", "hethong", phu={"loai": trochuyen.PHU_DXK, "ma_dx": mx})
        for m in (mx, my):
            (dx / f"{m}.json").write_text(json.dumps({"ma_dx": m, "hoithoai_id": ht}), encoding="utf-8")
            (dx / f"{m}{kynang.DUOI_KET}").write_text(json.dumps({"ma_dx": m, "ket": "luu", "hoithoai_id": ht}), encoding="utf-8")
        t2 = self.tin(ht, "Câu sau")
        l2 = self.lam_luot(ht, t2)
        a2 = self.tin(ht, "Trả lời sau", "ai", tra_loi_cho=t2)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE hoithoai SET tomtat = 'Bản tóm', tomtat_den_tin_id = ? WHERE id = ?", (a1, ht))
            for bang, tin in (("tinnhan_dau", t0), ("tinnhan_dau", t1), ("tinnhan_camxuc", a0), ("tinnhan_camxuc", a1)):
                cn.execute(f"INSERT INTO {bang} (id, tinnhan_id) VALUES (?, ?)", (maso.tao(), tin))
            g0, g1, g2 = maso.tao(), maso.tao(), maso.tao()
            cn.execute("INSERT INTO giongnoi_luot (id, chieu, tin_id, chu_nghe) VALUES (?, 'nghe', ?, 'giữ')", (g0, t0))
            cn.execute("INSERT INTO giongnoi_luot (id, chieu, chu_nghe) VALUES (?, 'nghe', 'câu nói tua')", (g1,))
            cn.execute("UPDATE tinnhan SET giongnoi_id = ? WHERE id = ?", (g1, t1))
            cn.execute("INSERT INTO giongnoi_luot (id, chieu, tin_id, chu_nghe) VALUES (?, 'doc', ?, 'đọc tua')", (g2, a2))
            song, cu = maso.tao(), maso.tao()
            cn.execute("INSERT INTO chiase_lienket (id, hoithoai_id, ma_lienket, moc_tin_id) VALUES (?, ?, ?, ?)",
                       (song, ht, maso.tao(), a2))
            cn.execute("INSERT INTO chiase_lienket (id, hoithoai_id, ma_lienket, moc_tin_id, thuhoi_luc) VALUES (?, ?, ?, ?, ?)",
                       (cu, ht, maso.tao(), a1, gio(60)))
        finally:
            cn.close()
        for link in (song, cu):
            d = chiase.thumuc_tep(link, self.dl)
            d.mkdir(parents=True, exist_ok=True)
            for tin in (a0, a1):
                (d / f"{tin}_0").write_text("abc", encoding="utf-8")
        ma_phien = str(uuid.uuid4())
        phien_cli.ghi(ht, None, ma_phien, self.dl)
        return {"ht": ht, "giu": [t0, a0], "xoa": [t1, a1, s1, t2, a2], "luot": (l0, l1, l2), "dx": (mx, my),
                "g": (g0, g1, g2), "song": song, "cu": cu}

    def dem(self, ht) -> dict:
        ra = {b: self.bot(f"SELECT COUNT(*) FROM {b}")[0][0] for b in
              ("tinnhan", "tinnhan_tim_noi", "tinnhan_dau", "tinnhan_camxuc", "giongnoi_luot", "chiase_lienket")}
        ra["h07"] = self.bot("SELECT tomtat, tomtat_den_tin_id FROM hoithoai WHERE id = ?", ht)[0]
        ra["h18"] = sorted(self.bot("SELECT id, moc_tin_id, thuhoi_luc IS NOT NULL FROM chiase_lienket"))
        ra["fk"] = self.bot("PRAGMA foreign_key_check")
        return ra

    def f04(self) -> list:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'tua_lai'").fetchall()
        finally:
            cn.close()

    def h14(self) -> int:
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT COUNT(*) FROM phien_cli").fetchone()[0]
        finally:
            cn.close()


class KiemPD59(NenTua):
    def test_pd59_tua_lai_13_buoc(self):
        d = self.dung()
        ht, (t0, a0), (t1, a1, s1, t2, a2) = d["ht"], d["giu"], d["xoa"]
        l0, l1, l2 = d["luot"]
        self.assertEqual(trochuyen.tua_lai(t1, self.ng, self.dl), {"da_xoa": 5})
        # bước 7: H08 chỉ còn phần trước mốc; bước 6: chỉ mục tìm chữ của D mất (tìm không ra)
        self.assertEqual([r[0] for r in self.bot("SELECT id FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid", ht)], [t0, a0])
        self.assertEqual(self.bot("SELECT tin_id FROM tinnhan_tim_noi ORDER BY so"), [(t0,), (a0,)])
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan_tim WHERE tinnhan_tim MATCH 'đơnhàngtua'"), [(0,)])
        # bước 3: bản tóm trỏ tin ∈ D → trống
        self.assertEqual(self.bot("SELECT tomtat, tomtat_den_tin_id FROM hoithoai WHERE id = ?", ht), [(None, None)])
        # bước 4 + L-P16-1: link sống dời mốc về tin cuối còn lại; link đã thu hồi → mốc trống
        self.assertEqual(sorted(self.bot("SELECT id, moc_tin_id, thuhoi_luc IS NOT NULL FROM chiase_lienket")),
                         sorted([(d["song"], a0, 0), (d["cu"], None, 1)]))
        # bước 5, 8: H13 / H21 / H11 của D mất, phần trước giữ
        self.assertEqual(self.bot("SELECT tinnhan_id FROM tinnhan_dau"), [(t0,)])
        self.assertEqual(self.bot("SELECT tinnhan_id FROM tinnhan_camxuc"), [(a0,)])
        self.assertEqual(self.bot("SELECT id FROM giongnoi_luot"), [(d["g"][0],)])
        self.assertEqual(self.bot("PRAGMA foreign_key_check"), [])
        # bước 10 + L-P16-2: bản tệp giữ cùng link của tin ∈ D mất, của tin trước giữ
        for link in (d["song"], d["cu"]):
            self.assertEqual(sorted(p.name for p in chiase.thumuc_tep(link, self.dl).iterdir()), [f"{a0}_0"])
        # L-P16-3: thư mục lượt + `_duyet` của lượt thuộc D mất; lượt trước giữ
        for ma, con in ((l0, True), (l1, False), (l2, False)):
            self.assertEqual((loidan.thumuc_luot(ma, self.dl).exists(), loidan.thumuc_duyet(ma, self.dl).exists()), (con, con))
        # L-P16-4: tệp đề xuất + dấu của `ma_dx` ∈ D mất; đề xuất khác giữ
        dx = kynang.thumuc_dx_kynang(self.dl)
        self.assertEqual(sorted(p.name for p in dx.iterdir()), sorted([f"{d['dx'][1]}.json", f"{d['dx'][1]}{kynang.DUOI_KET}"]))
        # L-P16-5: H14 của cuộc mất (lượt sau không tiếp phiên còn chữ đã xóa)
        self.assertEqual(self.h14(), 0)
        # bước 11: sự kiện lượt thuộc D bỏ khỏi sổ; lượt trước giữ
        self.assertEqual((l0 in luot._DA_XONG, l1 in luot._DA_XONG, l2 in luot._DA_XONG), (True, False, False))
        # bước 12: F04 01 dòng, không nội dung
        self.assertEqual(self.f04(), [("trochuyen", "tua_lai", f"cuộc {ht} · 05 tin · 01 tệp")])

    def test_pd59_tua_tu_dau_thu_hoi_link(self):
        """Bước 4: không còn tin nào → link sống thu hồi + thư mục `chiase_tep/<link>/` xóa (như A21)."""
        d = self.dung()
        self.assertEqual(trochuyen.tua_lai(d["giu"][0], self.ng, self.dl), {"da_xoa": 7})
        self.assertEqual(sorted(self.bot("SELECT id, moc_tin_id, thuhoi_luc IS NOT NULL FROM chiase_lienket")),
                         sorted([(d["song"], None, 1), (d["cu"], None, 1)]))
        self.assertFalse(chiase.thumuc_tep(d["song"], self.dl).exists())
        self.assertEqual(list(chiase.thumuc_tep(d["cu"], self.dl).iterdir()), [])   # link thu hồi từ trước: 0 bản giữ của D
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan"), [(0,)])
        self.assertEqual([loidan.thumuc_luot(x, self.dl).exists() for x in d["luot"]], [False, False, False])

    def test_pd59_kiem_dau_vao(self):
        """Bước 0 + L-P16-6: 404 (không có / người khác / cuộc Đã xóa) · 400 (tin AI, tin hệ thống) – 0 dòng đổi."""
        d = self.dung()
        truoc = self.dem(d["ht"])
        with self.assertRaises(LookupError):
            trochuyen.tua_lai("khong-co", self.ng, self.dl)
        with self.assertRaises(LookupError):
            trochuyen.tua_lai(d["xoa"][0], maso.tao(), self.dl)
        for tin in (d["xoa"][1], d["xoa"][2]):
            with self.assertRaises(ValueError):
                trochuyen.tua_lai(tin, self.ng, self.dl)
        self.dat(d["ht"], trangthai="daxoa", xoa_luc=gio(60))
        with self.assertRaises(LookupError):
            trochuyen.tua_lai(d["xoa"][0], self.ng, self.dl)
        self.assertEqual(self.dem(d["ht"]), truoc)
        self.assertEqual(self.f04(), [])

    def test_pd59_chan_409(self):
        """Bước 0: đang chạy (sổ bộ nhớ / G02 'dangchay'), chờ duyệt (L-P16-5), chờ kiểm; bước 1: H20 → 409, 0 dòng đổi."""
        d = self.dung()
        ht, t1 = d["ht"], d["xoa"][0]
        truoc = self.dem(ht)

        def chan(ma):
            with self.assertRaises(trochuyen.BiChan) as e:
                trochuyen.tua_lai(t1, self.ng, self.dl)
            self.assertEqual(e.exception.ma, ma)
            self.assertEqual(self.dem(ht), truoc)
            self.assertTrue(loidan.thumuc_luot(d["luot"][1], self.dl).exists())

        with mock.patch.object(trochuyen.luot, "dang_chay_cua", return_value="l9"):
            chan("dang_chay")
        g = maso.tao()
        self.assertIsNone(luot.mo_g02(g, ht, t1, self.dl))                  # G02 'dangchay' còn (chưa vào sổ bộ nhớ)
        chan("dang_chay")
        luot.dong_g02(g, "huy", thumuc=self.dl)
        with mock.patch.object(antoan, "dang_cho_kiem", return_value=True):
            chan("cho_kiem")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            tid = maso.tao()
            cn.execute("INSERT INTO tacdong_ai (id, tinnhan_id) VALUES (?, ?)", (tid, d["xoa"][4]))
        finally:
            cn.close()
        chan("tacdong")
        self.bot("DELETE FROM tacdong_ai WHERE id = ?", tid)
        dau = "a" * 64
        xin = self.tin(ht, "", "hethong", phu={"loai": trochuyen.PHU_XIN, "dau": dau, "luot_goc": d["luot"][2]})
        truoc = self.dem(ht)
        chan("cho_duyet")
        self.tin(ht, "", "hethong", phu={"loai": trochuyen.PHU_KET, "dau": dau, "kq": "tuchoi"}, tra_loi_cho=xin)
        self.assertEqual(trochuyen.tua_lai(t1, self.ng, self.dl), {"da_xoa": 7})   # đã có kết quả duyệt → tua được

    def test_pd59_loi_giua_chung_rollback(self):
        """Bước 9: lỗi giữa giao dịch → ROLLBACK, 0 dòng mất, 0 tệp mất (tệp chỉ xóa SAU COMMIT), 0 F04."""
        d = self.dung()
        truoc = self.dem(d["ht"])
        tep = sorted(str(p) for p in Path(self.dl).rglob("*") if p.is_file() and "sqlite" not in p.name)
        with mock.patch.object(trochuyen.timchu, "xoa_tin", side_effect=RuntimeError("hỏng")):
            with self.assertRaises(RuntimeError):
                trochuyen.tua_lai(d["xoa"][0], self.ng, self.dl)
        self.assertEqual(self.dem(d["ht"]), truoc)
        self.assertEqual(sorted(str(p) for p in Path(self.dl).rglob("*") if p.is_file() and "sqlite" not in p.name), tep)
        self.assertEqual((self.f04(), self.h14()), ([], 1))
        self.assertIn(d["luot"][1], luot._DA_XONG)

    def test_pd59_secure_delete(self):
        """Bước 2: kết nối xóa bật `secure_delete` (chữ đã xóa không nằm lại trong trang trống của tệp SQLite)."""
        d = self.dung()
        that, bat = ketnoi.mo, []

        def mo(ten, thumuc=None):
            cn = that(ten, thumuc)
            if ten == "Bot":
                goc = cn.execute

                class Bao:
                    def __getattr__(self, k):
                        return getattr(cn, k)

                    def execute(self, sql, *a):
                        if "secure_delete" in sql.lower():
                            bat.append(sql)
                        return goc(sql, *a)
                return Bao()
            return cn
        with mock.patch.object(trochuyen.ketnoi, "mo", side_effect=mo):
            trochuyen.tua_lai(d["xoa"][0], self.ng, self.dl)
        self.assertTrue(any("secure_delete" in s.lower() and "on" in s.lower() for s in bat), bat)

    def test_pd59_a24_duong_that(self):
        """Hợp đồng 02 đầu A24: 200 {"da_xoa": n} · 400 · 404 · 409 (câu TẠM); qua `can_dang_nhap` (POST)."""
        d = self.dung()
        c = self.khach()
        r = self.khach(maso.tao()).post(f"/api/trochuyen/tin/{d['xoa'][0]}/tualai", headers=H)
        self.assertEqual(r.status_code, 404)
        c = self.khach()
        self.assertEqual(c.post(f"/api/trochuyen/tin/{d['xoa'][1]}/tualai", headers=H).status_code, 400)
        with mock.patch.object(trochuyen.luot, "dang_chay_cua", return_value="l9"):
            r = c.post(f"/api/trochuyen/tin/{d['xoa'][0]}/tualai", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, CHU_DANG_CHAY))
        r = c.post(f"/api/trochuyen/tin/{d['xoa'][0]}/tualai", headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"da_xoa": 5}))
        self.assertEqual(c.post(f"/api/trochuyen/tin/{d['xoa'][0]}/tualai", headers=H).status_code, 404)   # tin đã xóa
        from maychu.web import api
        rt = next(x for x in api.router.routes if getattr(x, "path", "").endswith("/trochuyen/tin/{tin_id}/tualai"))
        self.assertEqual(rt.methods, {"POST"})
        self.assertIn(api.can_dang_nhap, [x.call for x in rt.dependant.dependencies])


class KiemChoKiem(NenTua):
    """CDA 38.4 điểm 4: `antoan.dang_cho_kiem` = đang chuẩn bị cập nhật hoặc tệp trạng thái còn `yeu_cau` (chưa kiểm xong)."""
    def test_dang_cho_kiem(self):
        self.assertFalse(antoan.dang_cho_kiem(self.dl))
        antoan.ghi(self.dl, yeu_cau={"ban": "0.11.0"})
        self.assertTrue(antoan.dang_cho_kiem(self.dl))
        antoan.ghi(self.dl, yeu_cau=None)
        self.assertFalse(antoan.dang_cho_kiem(self.dl))
        with mock.patch.object(capnhat, "dang_cho", return_value=True):   # khung chung giả `dang_cho` = False
            self.assertTrue(antoan.dang_cho_kiem(self.dl))

    def test_xoa_vinh_vien_va_vong_don_cho_kiem(self):
        """NÊN CDA: xóa vĩnh viễn → 409 khi chờ kiểm (0 dòng mất); vòng dọn 30 ngày bỏ qua lượt này, lượt sau làm."""
        ht = self.cuoc("Đã xóa", trangthai="daxoa", xoa_luc=gio(31 * 86400))
        self.tin(ht, "Câu")
        antoan.ghi(self.dl, yeu_cau={"ban": "0.11.0"})
        with self.assertRaises(trochuyen.BiChan) as e:
            trochuyen.xoa_vinh_vien(ht, self.ng, self.dl)
        self.assertEqual(e.exception.ma, "cho_kiem")
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 0)
        self.assertEqual(self.bot("SELECT COUNT(*) FROM tinnhan WHERE hoithoai_id = ?", ht), [(1,)])
        r = self.khach().post(f"/api/trochuyen/{ht}/trangthai", json={"viec": "xoa_vinh_vien"}, headers=H)
        self.assertEqual(r.status_code, 409)
        antoan.ghi(self.dl, yeu_cau=None)
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)



class KiemQD750ChuBiChan(unittest.TestCase):
    """QĐ750 (anh 04/12/2026 23:24): 04 câu báo tua lại; cho_duyet ghép {gọi} (QĐ598); cho_kiem dùng chung Tua lại + Xóa vĩnh viễn."""

    def test_qd750_chu(self):
        from maychu.dulieu import hoso
        from maychu.web import api
        self.assertEqual(api.CHU_BI_CHAN, {
            "dang_chay": "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi tua lại.",
            "cho_duyet": "Cuộc đang có yêu cầu chờ {gọi} duyệt. Cho phép hoặc từ chối yêu cầu đó rồi tua lại.",
            "cho_kiem": "Phần mềm đang cập nhật hoặc đang tự kiểm sau cập nhật. Thử lại khi xong.",
            "tacdong": "Từ câu này, AI đã thay đổi dữ liệu nên không tua lại được. Hỏi tiếp bên dưới hoặc mở Trò chuyện mới."})
        self.assertEqual(hoso.ghep_xungho(api.CHU_BI_CHAN["cho_duyet"], {"goi": "anh", "xung": "em"}),
                         "Cuộc đang có yêu cầu chờ anh duyệt. Cho phép hoặc từ chối yêu cầu đó rồi tua lại.")
        self.assertIn("chờ bạn duyệt", hoso.ghep_xungho(api.CHU_BI_CHAN["cho_duyet"]))       # chưa có hồ sơ → "bạn"
        ma = Path(api.__file__).read_text(encoding="utf-8")
        self.assertEqual(ma.count("raise HTTPException(409, hoso.ghep_xungho(CHU_BI_CHAN[e.ma], _hs(p))) from None"), 2)   # Tua lại + Xóa vĩnh viễn
        self.assertNotIn("CHU_BI_CHAN[e.ma]) from None", ma.replace("_hs(p))) from None", ""))


if __name__ == "__main__":
    import unittest
    unittest.main()
