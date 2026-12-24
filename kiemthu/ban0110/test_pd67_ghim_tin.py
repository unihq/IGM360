"""Bài kiểm 0.11.0 P18 T9-02 – PD67 J04 ghim tin, phần máy chủ [DL][AT] (QĐ557 J04, QĐ433; Phieudung PD67, A29, A30;
Tasklist cụm ⑨ T9-02; CDA phiếu 23 mục 62.2 M3 = B, 62.3 M7 = A, 62.4 10 điểm hợp đồng; CPO áp 05/12/2026 20:07).

- `trochuyen.ghim_tin(tin_id, nguoidung_id, ghim, len_dau)` (A29): 01 `BEGIN IMMEDIATE`; kiểm chủ như A25 (JOIN hoithoai
  `loai='troly'`, chủ = người gọi, cuộc không ở "Đã xóa") → LookupError (404); tin không phải `ai` hoặc chữ rỗng → GhimLoi
  `chi_tra_loi` (409); ghim lại tin đã ghim / bỏ ghim tin chưa ghim → trả trạng thái hiện tại, 0 ghi (M5); ghim mới khi cuộc đã
  có 100 ghim hiệu lực → GhimLoi `ghim_day`, 0 dòng; bỏ ghim = điền `go_luc` (giữ dòng); đưa lên đầu = điền `go_luc` dòng cũ +
  01 dòng mới (không tính thêm vào trần); `len_dau` trên tin chưa ghim = ghim mới đứng đầu (áp trần).
- `trochuyen.ds_ghim(hoithoai_id, nguoidung_id)` (A30): kiểm chủ như `_cuoc_cua` (cuộc "Đã xóa" vẫn xem); ≤ 100 dòng hiệu lực,
  mới nhất trước theo SỐ GIÂY rồi dòng ghi sau; `chu` ≤ 600 ký tự.
- `xem` (A12): mọi tin `ai` có khóa `ghim` (true / false), 01 truy vấn theo cuộc; lật trang `truoc` cùng hàm.
- 0 bảng, 0 cột, 0 chỉ mục, 0 dòng F04, 0 lệnh sửa H08; tua lại qua tin đã ghim → ghim mất.
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import inspect
import re
import threading
from unittest import mock

from kiemthu.ban0110.test_p14_maychu import gio
from kiemthu.ban0110.test_pd58_maychu import H, NenCX
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import trochuyen


class NenGhim(NenCX):
    def h13(self, tin=None):
        sql = "SELECT tinnhan_id, loai, dat_luc, go_luc, nguoi_id FROM tinnhan_dau"
        return self.bot(sql + (" WHERE tinnhan_id = ? ORDER BY rowid" if tin else " ORDER BY rowid"), *((tin,) if tin else ()))

    def hieu_luc(self, tin):
        return self.bot("SELECT id FROM tinnhan_dau WHERE tinnhan_id = ? AND loai = 'ghim' AND go_luc IS NULL", tin)

    def nhieu_ai(self, n, ht=None):
        ht = ht or self.cuoc("Cuộc ghim")
        t = self.tin(ht, "Câu hỏi")
        return ht, [self.tin(ht, f"Trả lời {i}", "ai", tra_loi_cho=t) for i in range(n)]

    def gan_ghim(self, ds, luc=None):
        """Ghim sẵn bằng lệnh ghi thẳng (dựng dữ liệu nhanh cho ca trần 100)."""
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for x in ds:
                cn.execute("INSERT INTO tinnhan_dau (id, tinnhan_id, loai, dat_luc, nguoi_id) VALUES (?, ?, 'ghim', ?, ?)",
                           (maso.tao(), x, luc or gio(), self.ng))
            cn.commit()
        finally:
            cn.close()


class KiemPD67GhimTin(NenGhim):
    def test_ghim_bo_ghim_dua_len_dau(self):
        ht, t, a = self.cuoc_ai()
        self.assertEqual(trochuyen.ghim_tin(a, self.ng, True, False, self.dl), {"ghim": True})
        h = self.h13(a)
        self.assertEqual([(x[0], x[1], x[3], x[4]) for x in h], [(a, "ghim", None, self.ng)])
        self.assertTrue(h[0][2])
        self.assertEqual(trochuyen.ghim_tin(a, self.ng, True, False, self.dl), {"ghim": True})        # M5: lặp → 0 ghi
        self.assertEqual(self.h13(a), h)
        self.assertEqual(trochuyen.ghim_tin(a, self.ng, False, False, self.dl), {"ghim": False})      # bỏ = điền go_luc
        h2 = self.h13(a)
        self.assertEqual(len(h2), 1)
        self.assertTrue(h2[0][3])
        self.assertEqual(trochuyen.ghim_tin(a, self.ng, False, False, self.dl), {"ghim": False})      # M5: bỏ lần 02 → 0 ghi
        self.assertEqual(self.h13(a), h2)
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        self.assertEqual(len(self.h13(a)), 2)                                                          # ghim lại = dòng mới
        self.assertEqual(trochuyen.ghim_tin(a, self.ng, None, True, self.dl), {"ghim": True})         # đưa lên đầu
        h3 = self.h13(a)
        self.assertEqual(len(h3), 3)
        self.assertEqual([x[3] is None for x in h3], [False, False, True])                            # dòng cũ có go_luc
        self.assertEqual(len(self.hieu_luc(a)), 1)

    def test_m3_chi_tra_loi(self):
        """M3 = B: mọi tin `ai` đã lưu có chữ (cả `dung`, trangthai NULL); tin người dùng, tin hệ thống, tin `ai` chữ rỗng → 409."""
        ht, t, a = self.cuoc_ai()
        dung = self.tin(ht, "Đã dừng giữa chừng", "ai", trangthai="dung", tra_loi_cho=t)
        rong = self.tin(ht, "  \n ", "ai", trangthai="dung", tra_loi_cho=t)
        ht_ = self.tin(ht, "Báo lỗi", "hethong", trangthai="loi")
        for x in (dung, a):
            self.assertEqual(trochuyen.ghim_tin(x, self.ng, True, False, self.dl), {"ghim": True})
        for x in (t, rong, ht_):
            for g, ld in ((True, False), (None, True), (False, False)):
                with self.assertRaises(trochuyen.GhimLoi) as e:
                    trochuyen.ghim_tin(x, self.ng, g, ld, self.dl)
                self.assertEqual(e.exception.ma, "chi_tra_loi")
        self.assertEqual({x[0] for x in self.h13()}, {dung, a})

    def test_kiem_chu_404(self):
        ht, t, a = self.cuoc_ai()
        _h2, _t2, b = self.cuoc_ai(maso.tao())
        for tin, ng in ((a, maso.tao()), (b, self.ng), ("khong-co", self.ng)):
            with self.assertRaises(LookupError):
                trochuyen.ghim_tin(tin, ng, True, False, self.dl)
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        self.dat(ht, trangthai="daxoa", xoa_luc=gio(60))
        for g, ld in ((False, False), (True, False), (None, True)):                                    # cuộc Đã xóa: chặn ghi
            with self.assertRaises(LookupError):
                trochuyen.ghim_tin(a, self.ng, g, ld, self.dl)
        self.assertEqual(len(self.h13()), 1)
        self.assertEqual([x["tin_id"] for x in trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]], [a])  # A30 vẫn xem được
        with self.assertRaises(LookupError):
            trochuyen.ds_ghim(ht, maso.tao(), self.dl)
        with self.assertRaises(LookupError):
            trochuyen.ds_ghim("khong-co", self.ng, self.dl)

    def test_tran_100(self):
        ht, ds = self.nhieu_ai(102)
        self.gan_ghim(ds[:99])
        self.assertEqual(trochuyen.ghim_tin(ds[99], self.ng, None, True, self.dl), {"ghim": True})     # len_dau tin chưa ghim = ghim
        truoc = self.h13()
        self.assertEqual(len(truoc), 100)
        for g, ld in ((True, False), (None, True)):
            with self.assertRaises(trochuyen.GhimLoi) as e:
                trochuyen.ghim_tin(ds[100], self.ng, g, ld, self.dl)
            self.assertEqual(e.exception.ma, "ghim_day")
        self.assertEqual(self.h13(), truoc)                                                            # 0 dòng thêm
        self.assertEqual(trochuyen.ghim_tin(ds[5], self.ng, None, True, self.dl), {"ghim": True})      # đủ 100 vẫn đưa lên đầu
        self.assertEqual(trochuyen.ghim_tin(ds[5], self.ng, True, False, self.dl), {"ghim": True})     # ghim lại tin đã ghim: M5
        self.assertEqual(len(trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]), 100)
        trochuyen.ghim_tin(ds[0], self.ng, False, False, self.dl)                                      # bỏ 01 → ghim được 01
        self.assertEqual(trochuyen.ghim_tin(ds[100], self.ng, True, False, self.dl), {"ghim": True})
        _h, khac = self.nhieu_ai(1)                                                                    # trần tính theo cuộc
        self.assertEqual(trochuyen.ghim_tin(khac[0], self.ng, True, False, self.dl), {"ghim": True})

    def test_a30_thu_tu_va_chu(self):
        ht, ds = self.nhieu_ai(4)
        dai = self.tin(ht, "ữ" * 700, "ai")
        luc = gio(30)
        self.gan_ghim(ds[:2], luc)                                    # 02 ghim cùng giây → dòng ghi sau đứng trước
        self.gan_ghim([ds[2]], gio(30, lech=0))                       # cùng giây, khác độ lệch giờ → so số giây, không so chuỗi
        self.gan_ghim([ds[3]], gio(3600, lech=9))                     # cũ hơn
        trochuyen.ghim_tin(dai, self.ng, True, False, self.dl)        # mới nhất
        kq = trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]
        self.assertEqual([x["tin_id"] for x in kq], [dai, ds[2], ds[1], ds[0], ds[3]])
        self.assertEqual(set(kq[0]), {"tin_id", "chu", "dat_luc"})
        self.assertEqual(kq[0]["chu"], "ữ" * 600)
        self.assertEqual(kq[1]["chu"], "Trả lời 2")
        trochuyen.ghim_tin(ds[3], self.ng, None, True, self.dl)       # đưa lên đầu
        self.assertEqual(trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"][0]["tin_id"], ds[3])
        trochuyen.ghim_tin(ds[1], self.ng, False, False, self.dl)     # bỏ ghim → không còn trong A30
        self.assertNotIn(ds[1], [x["tin_id"] for x in trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]])

    def test_a30_toi_da_100(self):
        ht, ds = self.nhieu_ai(103)
        self.gan_ghim(ds)                                             # dữ liệu cũ vượt trần (ghi thẳng) → A30 vẫn ≤ 100
        self.assertEqual(len(trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]), 100)

    def test_dua_len_dau_cung_giay(self):
        ht, ds = self.nhieu_ai(2)
        with mock.patch.object(trochuyen.muigio, "gio_luu", return_value=gio(0)):
            trochuyen.ghim_tin(ds[0], self.ng, True, False, self.dl)
            trochuyen.ghim_tin(ds[1], self.ng, True, False, self.dl)
            trochuyen.ghim_tin(ds[0], self.ng, None, True, self.dl)
            self.assertEqual([x["tin_id"] for x in trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]], [ds[0], ds[1]])
            trochuyen.ghim_tin(ds[1], self.ng, None, True, self.dl)
            self.assertEqual([x["tin_id"] for x in trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]], [ds[1], ds[0]])

    def test_xem_co_ghim(self):
        ht, t, a = self.cuoc_ai()
        a2 = self.tin(ht, "Trả lời 02", "ai", tra_loi_cho=t)
        trochuyen.ghim_tin(a2, self.ng, True, False, self.dl)
        tin = {x["id"]: x for x in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"]}
        self.assertEqual((tin[a]["ghim"], tin[a2]["ghim"]), (False, True))
        self.assertNotIn("ghim", tin[t])                                                               # chỉ tin `ai`
        trochuyen.ghim_tin(a2, self.ng, False, False, self.dl)
        tin = {x["id"]: x for x in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"]}
        self.assertIs(tin[a2]["ghim"], False)
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        trang = trochuyen.xem(ht, self.ng, self.dl, truoc=a2)["tinnhan"]                               # lật trang cùng hàm
        self.assertEqual({x["id"]: x.get("ghim") for x in trang}, {t: None, a: True})

    def test_xem_01_truy_van(self):
        """Cờ `ghim` lấy bằng 01 truy vấn theo cuộc (như cảm xúc), không truy vấn theo từng tin."""
        nguon = inspect.getsource(trochuyen.xem)
        self.assertEqual(nguon.count("_SQL_GHIM"), 1)
        self.assertNotIn("_SQL_GHIM", nguon[nguon.index("for r in reversed("):])
        self.assertIn("FROM tinnhan_dau d JOIN tinnhan t ON t.id = d.tinnhan_id WHERE t.hoithoai_id = ?", trochuyen._SQL_GHIM)

    def test_tua_lai_mat_ghim(self):
        ht, t, a = self.cuoc_ai()
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        trochuyen.tua_lai(t, self.ng, self.dl)
        self.assertEqual(self.h13(), [])
        self.assertEqual(trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"], [])
        with self.assertRaises(LookupError):
            trochuyen.ghim_tin(a, self.ng, True, False, self.dl)

    def test_tua_lai_giu_ghim_truoc(self):
        """CDA SOAT-T902 NÊN (1): tua tại câu hỏi SAU → ghim của tin trước điểm tua giữ nguyên, ghim của tin sau mất."""
        ht, t, a = self.cuoc_ai()
        t2 = self.tin(ht, "Câu hỏi 02")
        a2 = self.tin(ht, "Trả lời 02", "ai", tra_loi_cho=t2)
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        trochuyen.ghim_tin(a2, self.ng, True, False, self.dl)
        truoc = self.h13(a)
        trochuyen.tua_lai(t2, self.ng, self.dl)
        self.assertEqual(self.h13(a), truoc)
        self.assertEqual(self.h13(a2), [])
        self.assertEqual([x["tin_id"] for x in trochuyen.ds_ghim(ht, self.ng, self.dl)["ds"]], [a])
        self.assertIs(next(x for x in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if x["id"] == a)["ghim"], True)

    def test_dong_thoi_tran(self):
        """06 lần ghim cùng lúc khi cuộc còn đúng 02 chỗ → đúng 02 ghim mới, 04 lần `ghim_day` (giao dịch BEGIN IMMEDIATE)."""
        ht, ds = self.nhieu_ai(104)
        self.gan_ghim(ds[:98])
        loi, ok = [], []

        def bam(x):
            try:
                ok.append(trochuyen.ghim_tin(x, self.ng, True, False, self.dl))
            except Exception as e:  # noqa: BLE001
                loi.append(e)
        cac = [threading.Thread(target=bam, args=(x,)) for x in ds[98:]]
        for x in cac:
            x.start()
        for x in cac:
            x.join(20)
        self.assertEqual(len(ok), 2)
        self.assertEqual([getattr(e, "ma", e) for e in loi], ["ghim_day"] * 4)
        self.assertEqual(len(self.h13()), 100)

    def test_du_lieu_khong_doi(self):
        """M6: 0 bảng, 0 cột, 0 chỉ mục; 0 lệnh sửa H08; H13 chỉ loại 'ghim'."""
        from kiemthu.luocdo_moc import phienban_luocdo
        self.assertEqual(phienban_luocdo(self, "7c87300"), 5)   # QĐ905: đọc ở mốc 0.11.0
        nguon = inspect.getsource(trochuyen.ghim_tin) + inspect.getsource(trochuyen.ds_ghim)
        self.assertIsNone(re.search(r"UPDATE\s+tinnhan\b|CREATE\s|ALTER\s|DELETE\s", nguon))
        self.assertIn("BEGIN IMMEDIATE", inspect.getsource(trochuyen.ghim_tin))
        self.assertNotIn("an_tua", nguon)
        chi_muc = self.bot("SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'tinnhan_dau'"
                           " AND name NOT LIKE 'sqlite_autoindex%'")
        self.assertEqual(chi_muc, [])


class KiemPD67DuongThat(NenGhim):
    def test_a29_a30_duong_that(self):
        """Hợp đồng 02 đầu: POST A29 {"ghim": bool} | {"len_dau": true} → 200 {"ghim"} · 404 · 409 {"detail","ma"} · 422;
        GET A30 → 200 {"ds": [{tin_id, chu, dat_luc}]} · 404; A12 cờ `ghim`. Qua `can_dang_nhap`, 0 dòng F04."""
        from maychu.web import api
        ht, t, a = self.cuoc_ai()
        c = self.khach()
        with mock.patch.object(api, "ghi_f04") as f04:
            r = c.post(f"/api/trochuyen/tin/{a}/ghim", json={"ghim": True}, headers=H)
            self.assertEqual((r.status_code, r.json()), (200, {"ghim": True}))
            r = c.get(f"/api/trochuyen/{ht}/ghim")
            self.assertEqual(r.status_code, 200)
            self.assertEqual([(x["tin_id"], x["chu"]) for x in r.json()["ds"]], [(a, "Trả lời")])
            self.assertTrue(r.json()["ds"][0]["dat_luc"])
            r = c.get(f"/api/trochuyen/{ht}")
            self.assertIs(next(x for x in r.json()["tinnhan"] if x["id"] == a)["ghim"], True)
            r = c.post(f"/api/trochuyen/tin/{a}/ghim", json={"len_dau": True}, headers=H)
            self.assertEqual((r.status_code, r.json()), (200, {"ghim": True}))
            r = c.post(f"/api/trochuyen/tin/{a}/ghim", json={"ghim": False}, headers=H)
            self.assertEqual((r.status_code, r.json()), (200, {"ghim": False}))
            r = c.post(f"/api/trochuyen/tin/{t}/ghim", json={"ghim": True}, headers=H)
            self.assertEqual((r.status_code, r.json()), (409, {"detail": "chi_tra_loi", "ma": "chi_tra_loi"}))
            for than in ({"ghim": True, "len_dau": True}, {"len_dau": False}, {"ghim": "true"}, {"ghim": 1}, {"ghim": None},
                         {"len_dau": 1}, {}, {"ghim": True, "khac": 1}, {"bo": True}):
                self.assertEqual(c.post(f"/api/trochuyen/tin/{a}/ghim", json=than, headers=H).status_code, 422, than)
            self.assertEqual(self.khach(maso.tao()).post(f"/api/trochuyen/tin/{a}/ghim", json={"ghim": True},
                                                          headers=H).status_code, 404)
            self.assertEqual(self.khach(maso.tao()).get(f"/api/trochuyen/{ht}/ghim").status_code, 404)
            c = self.khach()
            self.assertEqual(c.post("/api/trochuyen/tin/khong-co/ghim", json={"ghim": True}, headers=H).json()["detail"],
                             api.CHU_KHONG_CO_TC)
            r = self.khach(dang_nhap=False).post(f"/api/trochuyen/tin/{a}/ghim", json={"ghim": True})   # thiếu x-igm360
            self.assertEqual((r.status_code, r.json()["detail"]), (403, "Thiếu dấu của trang IGM360"))
            c = self.khach()
            self.assertEqual(self.khach(dang_nhap=False).get(f"/api/trochuyen/{ht}/ghim").status_code, 401)
            self.assertEqual(self.khach(dang_nhap=False).post(f"/api/trochuyen/tin/{a}/ghim", json={"ghim": True},
                                                               headers=H).status_code, 401)
        f04.assert_not_called()
        self.assertEqual(len(self.h13(a)), 2)                         # ghim 01 dòng + đưa lên đầu 01 dòng; bỏ ghim 0 dòng

    def test_a29_ghim_day_duong_that(self):
        from maychu.web import api
        ht, ds = self.nhieu_ai(101)
        self.gan_ghim(ds[:100])
        r = self.khach().post(f"/api/trochuyen/tin/{ds[100]}/ghim", json={"ghim": True}, headers=H)
        self.assertEqual((r.status_code, r.json()), (409, {"detail": "ghim_day", "ma": "ghim_day"}))
        r = self.khach().post(f"/api/trochuyen/tin/{ds[0]}/ghim", json={"len_dau": True}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"ghim": True}))
        for duoi, cach in (("/trochuyen/tin/{tin_id}/ghim", {"POST"}), ("/trochuyen/{ma}/ghim", {"GET"})):
            rt = [x for x in api.router.routes if getattr(x, "path", "").endswith(duoi) and x.methods == cach]
            self.assertEqual(len(rt), 1, duoi)
            self.assertIn(api.can_dang_nhap, [x.call for x in rt[0].dependant.dependencies])


if __name__ == "__main__":
    import unittest
    unittest.main()
