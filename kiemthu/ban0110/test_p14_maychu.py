"""Bài kiểm 0.11.0 P14 cụm ⑤a [DL] – T5-01…T5-04 (QĐ685 + Bổ sung, QĐ687, QĐ201, QĐ438, QĐ433; PD45, PD46, PD48, PD49, PD50
phần máy chủ; A03, A05–A09, A34; Q2-32; CDA phiếu 23 mục 16.1 (a)–(e), 16.2, CPO T504-LECH-TL A; QA BDK-C5 (a), (c), (d), (e), (h)).

- T5-01 `trang_danh_sach`: 20 / lần + `con_nua`, kẹp 20–500; bỏ `daxoa`; `luutru` chỉ đếm; xếp ghim → mới nhất (chưa đọc chỉ đánh dấu –
  CPO T50506-CHOT đính chính PD45 theo bản vẽ QĐ448); chưa đọc so bằng SỐ GIÂY (không so chuỗi – (a)); lọc `trangthai` / `nhom` ở máy chủ ((c), (d)).
- T5-02 `xem`: 30 tin cuối + `con_cu`; con trỏ = mã tin mốc, máy chủ tra (luc, rowid) – cùng thứ tự `ORDER BY luc, rowid` ((b));
  trạng thái thẻ đề xuất đúng cả khi tin kết quả ở trang mới hơn.
- T5-03 A03 tìm: FTS5 lọc người / cuộc / `daxoa` TRƯỚC `LIMIT 41` ((c) CDA); "đơn" thấy "don"; đường khai trước `/trochuyen/{ma}`.
- T5-04 menu máy chủ: ghim, sắp thứ tự ghim (h), đổi tên ≤ 120, lưu trữ / đưa lại / xóa mềm / khôi phục (30 ngày, quá → 410 (e)),
  đánh dấu đọc (A34), thư mục (A09); cuộc `daxoa`: gửi tin 404, A40–A42 404 ((d)); tên tự đặt 48 ký tự ở ranh giới từ.
- Xóa hẳn sau 30 ngày (16.2): 12 bảng Bot + H14 + tệp đề xuất / dấu + tệp phiên Claude theo H14 (cờ, mặc định TẮT); khóa ngoại
  sạch; 29 ngày còn đủ; đổi múi giờ của chuỗi `xoa_luc` vẫn đúng (so số giây).
- (a) QA: mọi đường mới 401 khi chưa đăng nhập; POST thiếu `x-igm360` → 403.
CLI giả, 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_pd106_luu_kynang import H, NenLuu, khoi
from maychu.dulieu import ketnoi, maso, muigio
from maychu.hethong.mohinh import kynang, phien_cli, trochuyen

NGAY = 86400


def gio(giay_truoc: float = 0, lech: int = 7) -> str:
    """Chuỗi giờ `giay_truoc` giây trước, viết theo độ lệch `lech` giờ (giả múi khác +07:00 – (a))."""
    return datetime.fromtimestamp(time.time() - giay_truoc, timezone(timedelta(hours=lech))).isoformat(timespec="seconds")


class NenP14(NenLuu):
    def cuoc(self, tieude="Cuộc mẫu", ng=None, cap=None, **cot) -> str:
        ht, luc = maso.tao(), cap or gio()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, ?, 'dung', ?, ?)", (ht, ng or self.ng, tieude, luc, luc))
            for k, v in cot.items():
                cn.execute(f"UPDATE hoithoai SET {k} = ? WHERE id = ?", (v, ht))
        finally:
            cn.close()
        return ht

    def tin(self, ht, noidung, vai="nguoi", luc=None, ma=None, **k) -> str:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cap = cn.execute("SELECT cap_nhat_luc FROM hoithoai WHERE id = ?", (ht,)).fetchone()[0]
            t = trochuyen._ghi_tin(cn, ht, vai, noidung, ma=ma, **k)
            if luc:
                cn.execute("UPDATE tinnhan SET luc = ? WHERE id = ?", (luc, t["id"]))
            cn.execute("UPDATE hoithoai SET cap_nhat_luc = ? WHERE id = ?", (cap, ht))   # giữ thứ tự danh sách bài tự đặt
        finally:
            cn.close()
        return t["id"]

    def h07(self, ht, *cot):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            r = cn.execute(f"SELECT {', '.join(cot)} FROM hoithoai WHERE id = ?", (ht,)).fetchone()
        finally:
            cn.close()
        return r if r is None or len(cot) > 1 else r[0]

    def dat(self, ht, **cot):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for k, v in cot.items():
                cn.execute(f"UPDATE hoithoai SET {k} = ? WHERE id = ?", (v, ht))
        finally:
            cn.close()


class KiemT501(NenP14):
    def test_pd45_trang(self):
        ds = [self.cuoc(f"Cuộc {i:02d}", cap=gio(1000 - i), doc_luc=gio(0)) for i in range(45)]   # i lớn = mới hơn, đã đọc
        khac = self.cuoc("Của người khác", ng=maso.tao(), cap=gio(0))
        xoa = self.cuoc("Đã xóa", cap=gio(0), trangthai="daxoa", xoa_luc=gio(10))
        luu = self.cuoc("Lưu trữ", cap=gio(0), trangthai="luutru", luutru_luc=gio(10))
        kq = trochuyen.trang_danh_sach(self.ng, 21, thumuc=self.dl)
        self.assertEqual((len(kq["hoithoai"]), kq["con_nua"]), (20, True))
        self.assertEqual([x["id"] for x in kq["hoithoai"]], ds[::-1][:20])                       # mới nhất trước
        kq = trochuyen.trang_danh_sach(self.ng, thumuc=self.dl)                                   # CPO N-C5a-2: mặc định HIỆN 20
        self.assertEqual((len(kq["hoithoai"]), kq["con_nua"]), (20, True))
        kq = trochuyen.trang_danh_sach(self.ng, 46, thumuc=self.dl)
        self.assertEqual((len(kq["hoithoai"]), kq["con_nua"]), (45, False))
        ma = {x["id"] for x in kq["hoithoai"]}
        self.assertFalse({khac, xoa, luu} & ma)                                                  # người khác, daxoa, luutru: không
        self.assertEqual((kq["so_luutru"], kq["so_daxoa"]), (1, 1))
        # ghim đứng đầu dù cũ hơn; thứ tự ghim theo ghim_thutu; rồi mới nhất – chưa đọc CHỈ đánh dấu, giữ chỗ theo thời gian
        # (CPO T50506-CHOT: đính chính PD45 theo bản vẽ QĐ448 TC_thumuc / TC_chuadoc – nhóm ngày không lặp)
        self.dat(ds[0], ghim_luc=gio(5), ghim_thutu=2)
        self.dat(ds[1], ghim_luc=gio(6), ghim_thutu=1)
        self.dat(ds[2], doc_luc=None)                                                            # chưa đọc
        self.dat(ds[3], doc_luc=gio(2000))                                                       # đọc trước lần cập nhật cuối
        # (a): đọc lúc 10:00 +00:00 = 17:00 +07:00, cập nhật 16:00 +07:00 → ĐÃ đọc (so chuỗi sẽ sai)
        self.dat(ds[4], cap_nhat_luc="2026-11-30T16:00:00+07:00", doc_luc="2026-11-30T10:00:00+00:00")
        kq = trochuyen.trang_danh_sach(self.ng, 46, thumuc=self.dl)["hoithoai"]
        self.assertEqual([x["id"] for x in kq[:4]], [ds[1], ds[0], ds[44], ds[43]])
        self.assertEqual([x["id"] for x in kq[2:] if x["id"] != ds[4]], [ds[i] for i in range(44, 1, -1) if i != 4])
        self.assertEqual({x["id"]: x["chua_doc"] for x in kq if x["id"] in (ds[2], ds[3], ds[5])},
                         {ds[2]: True, ds[3]: True, ds[5]: False})
        self.assertFalse(next(x for x in kq if x["id"] == ds[4])["chua_doc"])
        self.assertEqual(kq[0]["ghim_thutu"], 1)
        # P14 T5-06: `nen` (công tắc tự tóm của cuộc – N07 ở menu ⋯ dòng) đọc từ tuychon_ghim_json, mặc định bật
        self.dat(ds[5], tuychon_ghim_json='{"nen": false}')
        self.dat(ds[6], tuychon_ghim_json='hong')
        nen = {x["id"]: x["nen"] for x in trochuyen.trang_danh_sach(self.ng, 46, thumuc=self.dl)["hoithoai"]}
        self.assertEqual((nen[ds[5]], nen[ds[6]], nen[ds[7]]), (False, True, True))
        # (d) lọc trạng thái ở máy chủ; (c) lọc thư mục
        self.assertEqual([x["id"] for x in trochuyen.trang_danh_sach(self.ng, 20, "luutru", thumuc=self.dl)["hoithoai"]], [luu])
        d = trochuyen.trang_danh_sach(self.ng, 20, "daxoa", thumuc=self.dl)["hoithoai"]
        self.assertEqual(([x["id"] for x in d], bool(d[0]["xoa_luc"])), ([xoa], True))
        nh = trochuyen.tao_nhom(self.ng, "Báo cáo", None, self.dl)["nhom"]["id"]
        trochuyen.chuyen_nhom(ds[7], self.ng, nh, self.dl)
        self.assertEqual([x["id"] for x in trochuyen.trang_danh_sach(self.ng, 20, nhom=nh, thumuc=self.dl)["hoithoai"]], [ds[7]])
        self.assertEqual(trochuyen.danh_sach(self.ng, self.dl)[0]["id"], ds[1])                   # tên cũ giữ (ngay06)

    def test_pd46_api_trang(self):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.executemany("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                           " VALUES (?, 'troly', ?, ?, 'dung', ?, ?)", [(maso.tao(), self.ng, f"C{i}", gio(i), gio(i)) for i in range(520)])
        finally:
            cn.close()
        c = self.khach()
        # `gioihan` = số muốn hiện + 01 dòng dò (Bổ sung QĐ685: `limit = số đang hiện + 1`) → trả
        # `gioihan - 1` cuộc + `con_nua`; CPO SOAT-C5a-CHOT (N-C5a-2): mặc định / tối thiểu 21 → lần đầu HIỆN 20.
        # QA KT-0110-C5B-01 (CDA phiếu 23 mục 20 K1, CPO KT-C5B-01-TL cách A): KHÔNG trần trên – > 499 cuộc vẫn tải hết, con_nua đúng
        for q, mong in (("", (20, True)), ("?gioihan=5", (20, True)), ("?gioihan=41", (40, True)), ("?gioihan=501", (500, True)),
                        ("?gioihan=521", (520, False)), ("?gioihan=9999", (520, False)),
                        ("?gioihan=" + str(2 ** 70), (520, False))):   # CDA mục 20.1 NÊN (1): số khổng lồ → không lỗi 500 (kẹp ≤ 2^62)
            r = c.get("/api/trochuyen" + q)
            self.assertEqual(r.status_code, 200, q)
            d = r.json()
            self.assertEqual((len(d["hoithoai"]), d["con_nua"]), mong, q)
            self.assertIn("nen_bat", d)
            self.assertEqual((d["so_luutru"], d["so_daxoa"]), (0, 0))
        self.assertEqual(c.get("/api/trochuyen?trangthai=khac").status_code, 400)
        self.assertEqual(c.get("/api/trochuyen?trangthai=daxoa").json()["hoithoai"], [])
        self.assertEqual(self.khach(dang_nhap=False).get("/api/trochuyen").status_code, 401)

    def test_kt_c5b_so_thu_muc(self):   # CDA phiếu 23 mục 20 K4, CPO LUOTA-C5B-SUA: số cuộc mỗi thư mục = số cuộc HIỆN khi lọc
        nh = trochuyen.tao_nhom(self.ng, "Báo cáo", None, self.dl)["nhom"]["id"]
        for tt in ("dung", "dung", "luutru", "daxoa"):
            self.cuoc(f"Cuộc {tt}", nhom_id=nh, trangthai=tt)
        self.cuoc("Không thư mục")
        self.assertEqual([x["so"] for x in trochuyen.ds_nhom(self.ng, self.dl)["nhom"]], [2])
        self.assertEqual(len(trochuyen.trang_danh_sach(self.ng, 50, nhom=nh, thumuc=self.dl)["hoithoai"]), 2)


class KiemT502(NenP14):
    def test_pd48_con_tro(self):
        ht = self.cuoc()
        # 75 tin; mỗi 03 tin cùng `luc` (cùng giây); mã tin GIẢM dần – thứ tự đúng theo rowid, không theo mã ((b))
        ma = [f"z{999 - i:03d}" for i in range(75)]
        for i in range(75):
            self.tin(ht, f"Tin {i}", luc=f"2026-11-30T10:{i // 3 // 60:02d}:{(i // 3) % 60:02d}+07:00", ma=ma[i])
        x = trochuyen.xem(ht, self.ng, self.dl)
        self.assertEqual([t["id"] for t in x["tinnhan"]], ma[45:])
        self.assertTrue(x["con_cu"])
        x = trochuyen.xem(ht, self.ng, self.dl, truoc=ma[45])
        self.assertEqual(([t["id"] for t in x["tinnhan"]], x["con_cu"]), (ma[15:45], True))
        x = trochuyen.xem(ht, self.ng, self.dl, truoc=ma[30])
        self.assertEqual(([t["id"] for t in x["tinnhan"]], x["con_cu"]), (ma[:30], False))
        gom, moc = [], None                                                                       # lật trang 07 tin / lần
        while True:
            x = trochuyen.xem(ht, self.ng, self.dl, truoc=moc, gioihan=7)
            gom = [t["id"] for t in x["tinnhan"]] + gom
            if not x["con_cu"]:
                break
            moc = x["tinnhan"][0]["id"]
        self.assertEqual(gom, ma)                                                                 # 0 mất, 0 lặp
        khac = self.cuoc()
        lac = self.tin(khac, "Tin cuộc khác")
        for sai in (lac, "khong-co"):
            with self.assertRaises(ValueError):
                trochuyen.xem(ht, self.ng, self.dl, truoc=sai)
        c = self.khach()
        r = c.get(f"/api/trochuyen/{ht}?truoc={ma[45]}&gioihan=30").json()
        self.assertEqual([t["id"] for t in r["tinnhan"]], ma[15:45])
        self.assertEqual(c.get(f"/api/trochuyen/{ht}?truoc=khong-co").status_code, 400)
        self.assertEqual(self.khach(dang_nhap=False).get(f"/api/trochuyen/{ht}").status_code, 401)

    def test_pd48_the_dexuat_trang_cu(self):
        # tin đề xuất ở trang cũ, tin kết quả Lưu ở trang mới → thẻ trang cũ vẫn 'da_luu'
        ht, ma_dx = self.de_xuat(khoi(ma="trang-cu"))
        kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        for i in range(35):
            self.tin(ht, f"Tin sau {i}", luc=gio(-i - 1))
        x = trochuyen.xem(ht, self.ng, self.dl)
        moc = x["tinnhan"][0]["id"]
        cu = trochuyen.xem(ht, self.ng, self.dl, truoc=moc)
        the = [t for t in cu["tinnhan"] if (t.get("phu") or {}).get("loai") == "de_xuat_kynang"]
        self.assertEqual([t["dxk"]["trangthai"] for t in the], ["da_luu"])


class KiemT503(NenP14):
    def test_pd49_tim(self):
        a = self.cuoc("Đơn hàng tuần")
        t1 = self.tin(a, "kiem tra don hang tuan nay")
        luu = self.cuoc("Lưu trữ", trangthai="luutru", luutru_luc=gio(5))
        self.tin(luu, "Đơn trả lại của shop")
        xoa = self.cuoc("Đã xóa", trangthai="daxoa", xoa_luc=gio(5))
        self.tin(xoa, "đơn đã xóa")
        khac = self.cuoc("Người khác", ng=maso.tao())
        for i in range(50):                                                                       # tin người khác không chiếm chỗ 40
            self.tin(khac, f"đơn người khác {i}")
        kq = trochuyen.tim(self.ng, "đơn", thumuc=self.dl)
        self.assertEqual({(x["hoithoai_id"], x["luutru"]) for x in kq["ketqua"]}, {(a, False), (luu, True)})
        self.assertFalse(kq["con_nua"])
        x = next(x for x in kq["ketqua"] if x["hoithoai_id"] == a)
        self.assertEqual((x["tieude"], x["tin_id"]), ("Đơn hàng tuần", t1))
        self.assertIn("don hang", x["doan"])
        nhieu = self.cuoc("Nhiều")
        for i in range(45):
            self.tin(nhieu, f"báo cáo tồn kho {i}")
        kq = trochuyen.tim(self.ng, "tồn kho", thumuc=self.dl)
        self.assertEqual((len(kq["ketqua"]), kq["con_nua"]), (40, True))
        self.assertEqual(trochuyen.tim(self.ng, "không có chữ này", thumuc=self.dl), {"ketqua": [], "con_nua": False})
        with self.assertRaises(ValueError):
            trochuyen.tim(self.ng, "   ", thumuc=self.dl)
        c = self.khach()
        r = c.get("/api/trochuyen/tim?q=" + "đơn")                                                # khai TRƯỚC /trochuyen/{ma}
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()["ketqua"]), 2)
        self.assertEqual(c.get("/api/trochuyen/tim?q=").status_code, 400)
        self.assertEqual(self.khach(dang_nhap=False).get("/api/trochuyen/tim?q=don").status_code, 401)
        from maychu.web import api
        ds = [p.path for p in api.router.routes if getattr(p, "methods", None) == {"GET"}]
        vt = lambda duoi: next(i for i, x in enumerate(ds) if x.endswith(duoi))
        self.assertLess(vt("/trochuyen/tim"), vt("/trochuyen/{ma}"))


class KiemT504(NenP14):
    def post(self, c, duong, body, ma=200):
        r = c.post("/api" + duong, json=body, headers=H)
        self.assertEqual(r.status_code, ma, (duong, r.text))
        return r.json()

    def test_pd50_menu_maychu(self):
        c, ht, khac = self.khach(), self.cuoc(), self.cuoc(ng=maso.tao())
        # ghim (A05)
        self.assertTrue(self.post(c, f"/trochuyen/{ht}/ghim", {"ghim": True})["ghim_luc"])
        self.assertIsNone(self.post(c, f"/trochuyen/{ht}/ghim", {"ghim": False})["ghim_luc"])
        self.post(c, f"/trochuyen/{khac}/ghim", {"ghim": True}, 404)
        # đổi tên (A07)
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/ten", {"tieude": "  " + "a" * 120 + " "})["tieude"], "a" * 120)
        self.post(c, f"/trochuyen/{ht}/ten", {"tieude": "a" * 121}, 400)
        self.post(c, f"/trochuyen/{ht}/ten", {"tieude": "   "}, 400)
        self.post(c, f"/trochuyen/{khac}/ten", {"tieude": "x"}, 404)
        # trạng thái (A08)
        d = self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "luutru"})
        self.assertEqual((d["trangthai"], bool(self.h07(ht, "luutru_luc"))), ("luutru", True))
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "dua_lai"})["trangthai"], "dung")
        self.assertIsNone(self.h07(ht, "luutru_luc"))
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "xoa"})["trangthai"], "daxoa")
        self.assertTrue(self.h07(ht, "xoa_luc"))
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "khoi_phuc"})["trangthai"], "dung")
        self.assertIsNone(self.h07(ht, "xoa_luc"))
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "khoi_phuc"}, 400)                   # không ở mục Đã xóa
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "khac"}, 400)
        self.post(c, f"/trochuyen/{khac}/trangthai", {"viec": "xoa"}, 404)
        # (e) khôi phục quá 30 ngày → 410 kể cả khi vòng dọn chưa chạy; xóa lúc viết theo múi khác (a)
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "xoa"})
        self.dat(ht, xoa_luc=gio(30 * NGAY + 60, lech=0))
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "khoi_phuc"}, 410)
        self.dat(ht, xoa_luc=gio(29 * NGAY, lech=-5))
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "khoi_phuc"})["trangthai"], "dung")
        # đánh dấu đọc (A34): không đổi trạng thái
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "luutru"})
        self.assertTrue(self.post(c, f"/trochuyen/{ht}/doc", {"doc": True})["doc_luc"])
        self.assertEqual(self.h07(ht, "trangthai"), "luutru")
        self.assertIsNone(self.post(c, f"/trochuyen/{ht}/doc", {"doc": False})["doc_luc"])
        self.post(c, f"/trochuyen/{khac}/doc", {"doc": True}, 404)
        # thư mục (A09)
        nh = self.post(c, "/nhomtc", {"ten": "Báo cáo"})["nhom"]["id"]
        self.post(c, "/nhomtc", {"ten": "a" * 81}, 400)
        self.assertEqual(self.post(c, f"/trochuyen/{ht}/nhom", {"nhom_id": nh})["nhom_id"], nh)
        ds = c.get("/api/nhomtc").json()["nhom"]
        self.assertEqual([(x["ten"], x["so"]) for x in ds], [("Báo cáo", 0)])   # cuộc đang ở Lưu trữ: không đếm (CDA mục 20 K4)
        self.assertEqual(self.post(c, f"/nhomtc/{nh}/ten", {"ten": "Báo cáo tuần"})["nhom"]["ten"], "Báo cáo tuần")
        nh2 = self.post(c, "/nhomtc", {"ten": "Kho"})["nhom"]["id"]
        self.post(c, "/nhomtc/thutu", {"ma": [nh2, nh]})
        self.assertEqual([x["id"] for x in c.get("/api/nhomtc").json()["nhom"]], [nh2, nh])
        nh_khac = trochuyen.tao_nhom(maso.tao(), "Lạ", None, self.dl)["nhom"]["id"]
        self.post(c, f"/trochuyen/{ht}/nhom", {"nhom_id": nh_khac}, 404)                         # thư mục người khác
        self.post(c, f"/nhomtc/{nh_khac}/ten", {"ten": "x"}, 404)
        self.post(c, f"/nhomtc/{nh}/xoa", {})
        self.assertIsNone(self.h07(ht, "nhom_id"))                                               # xóa thư mục: cuộc ra ngoài
        self.assertEqual([x["id"] for x in c.get("/api/nhomtc").json()["nhom"]], [nh2])
        self.assertIsNone(self.post(c, f"/trochuyen/{ht}/nhom", {"nhom_id": None})["nhom_id"])
        # (a) QA: 401 chưa đăng nhập; POST thiếu x-igm360 → 403
        k = self.khach(dang_nhap=False)
        for duong in (f"/api/trochuyen/{ht}/ghim", "/api/trochuyen/ghim_thutu", f"/api/trochuyen/{ht}/ten",
                      f"/api/trochuyen/{ht}/trangthai", f"/api/trochuyen/{ht}/doc", f"/api/trochuyen/{ht}/nhom", "/api/nhomtc"):
            self.assertEqual(k.post(duong, json={}, headers=H).status_code, 401, duong)
        self.assertEqual(k.get("/api/nhomtc").status_code, 401)
        # thiếu đầu báo `x-igm360` → 403 (bước kiểm đầu báo nằm trong `can_dang_nhap` thật – như bài PD106)
        r = k.post(f"/api/trochuyen/{ht}/ghim", json={"ghim": True})
        self.assertEqual((r.status_code, r.json()["detail"]), (403, "Thiếu dấu của trang IGM360"))

    def test_pd50_ghim_thutu(self):   # QA BDK-C5 (h)
        c = self.khach()
        ds = [self.cuoc(f"G{i}", cap=gio(100 - i)) for i in range(3)]
        for x in ds:
            self.post(c, f"/trochuyen/{x}/ghim", {"ghim": True})
        self.assertEqual(self.post(c, "/trochuyen/ghim_thutu", {"ma": ds[::-1]})["so"], 3)
        self.assertEqual([x["id"] for x in c.get("/api/trochuyen").json()["hoithoai"][:3]], ds[::-1])
        self.post(c, "/trochuyen/ghim_thutu", {"ma": [ds[0], self.cuoc(ng=maso.tao())]}, 404)
        self.post(c, "/trochuyen/ghim_thutu", {"ma": [maso.tao() for _ in range(501)]}, 400)
        self.post(c, "/trochuyen/ghim_thutu", {"ma": [ds[0], ds[0]]}, 400)

    def test_pd50_cuoc_daxoa(self):   # CDA 16.1 (d), QA BDK-C5 (e) – 404 như không có
        ht, ma_dx = self.de_xuat(khoi(ma="cuoc-xoa"))
        c = self.khach()
        self.post(c, f"/trochuyen/{ht}/trangthai", {"viec": "xoa"})
        r = c.post("/api/trochuyen", json={"hoithoai_id": ht, "noidung": "Gửi tiếp", "nen": True}, headers=H)
        self.assertEqual(r.status_code, 404)
        with self.assertRaises(PermissionError):
            trochuyen.bat_luot(ht, self.ng, "Gửi tiếp", self.dl)
        for duong, f in ((f"/api/trochuyen/de_xuat/{ma_dx}", c.get), (f"/api/trochuyen/de_xuat/{ma_dx}/luu", c.post),
                         (f"/api/trochuyen/de_xuat/{ma_dx}/tuchoi", c.post)):
            self.assertEqual((f(duong, headers=H) if f == c.post else f(duong)).status_code, 404, duong)
        # CDA N-C5a-3 / CPO SOAT-C5a-CHOT: cuộc ở mục Đã xóa – menu (ghim, đổi tên, đánh dấu đọc, thư mục, lưu trữ, sắp ghim) → 404
        nh = self.post(c, "/nhomtc", {"ten": "Thư mục"})["nhom"]["id"]
        for duong, body in ((f"/trochuyen/{ht}/ghim", {"ghim": True}), (f"/trochuyen/{ht}/ten", {"tieude": "Tên mới"}),
                            (f"/trochuyen/{ht}/doc", {"doc": True}), (f"/trochuyen/{ht}/nhom", {"nhom_id": nh}),
                            (f"/trochuyen/{ht}/trangthai", {"viec": "luutru"}), ("/trochuyen/ghim_thutu", {"ma": [ht]})):
            self.post(c, duong, body, 404)
        self.assertEqual(self.h07(ht, "trangthai", "ghim_luc", "nhom_id", "doc_luc"), ("daxoa", None, None, None))
        x = trochuyen.xem(ht, self.ng, self.dl)                                                   # TẠM HC-02: xem chỉ đọc
        self.assertEqual(x["trangthai"], "daxoa")
        self.assertTrue(x["xoa_luc"])
        self.assertTrue(kynang.thumuc_dx_kynang(self.dl).joinpath(ma_dx + ".json").exists())     # 0 xóa hẳn khi bấm Xóa

    def test_pd50_ten_tu_dat(self):
        cau = "Tổng hợp doanh thu TikTok và Shopee tuần 48 theo từng shop, so cùng kỳ năm trước giúp tôi"
        with self.cli_gia(claude=lambda *a, **k: {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None,
                                                    "tien_ma": "USD", "hanmuc": {}, "mohinh_bao": None}):
            ht = trochuyen.gui(None, self.ng, cau, self.dl)["hoithoai_id"]
        td = self.h07(ht, "tieude")
        self.assertLessEqual(len(td), 48)
        self.assertTrue(cau.startswith(td))
        self.assertEqual(cau[len(td)], " ")                                                       # cắt ở ranh giới từ
        self.assertEqual(trochuyen._ten_tu_dat("Ngắn  gọn\nhai dòng"), "Ngắn gọn hai dòng")
        self.assertEqual(trochuyen._ten_tu_dat("a" * 60), "a" * 48)                                # 01 từ dài: cắt cứng


class _NenXoaHan(NenP14):   # khung dùng chung: dữ liệu đủ 12 bảng + tệp phiên / đề xuất của 01 cuộc, đếm bảng (KiemXoaHan, KiemT507)
    def du_lieu(self, ht) -> dict:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            t1 = trochuyen._ghi_tin(cn, ht, "nguoi", "Câu hỏi có đơn hàng")["id"]
            t2 = trochuyen._ghi_tin(cn, ht, "ai", "Trả lời", tra_loi_cho=t1)["id"]
            cn.execute("UPDATE hoithoai SET tomtat = 'Bản tóm', tomtat_den_tin_id = ? WHERE id = ?", (t2, ht))
            for bang, cot, gt in (("tinnhan_dau", "tinnhan_id", t1), ("tacdong_ai", "tinnhan_id", t2), ("tinnhan_camxuc", "tinnhan_id", t2),
                                  ("cuoc_goi", "hoithoai_id", ht), ("tailieu_gan", "hoithoai_id", ht), ("nhom_dahoc", "hoithoai_id", ht),
                                  ("muctieu", "hoithoai_id", ht)):
                cn.execute(f"INSERT INTO {bang} (id, {cot}) VALUES (?, ?)", (maso.tao(), gt))
            cn.execute("INSERT INTO chiase_lienket (id, hoithoai_id, ma_lienket, moc_tin_id) VALUES (?, ?, ?, ?)",
                       (maso.tao(), ht, maso.tao(), t2))
        finally:
            cn.close()
        ma_phien = str(uuid.uuid4())   # `session_id` Claude dạng UUID
        phien_cli.ghi(ht, None, ma_phien, self.dl)
        tep = Path(os.environ["IGM360_THUMUC_CLAUDE"]) / "projects" / "-ma-luot" / f"{ma_phien}.jsonl"
        tep.parent.mkdir(parents=True, exist_ok=True)
        tep.write_text("{}", encoding="utf-8")
        dx = kynang.thumuc_dx_kynang(self.dl)
        dx.mkdir(parents=True, exist_ok=True)
        ma_dx = maso.tao()
        (dx / f"{ma_dx}.json").write_text(json.dumps({"ma_dx": ma_dx, "hoithoai_id": ht, "het_han": gio(-NGAY)}), encoding="utf-8")
        (dx / f"{ma_dx}.ket.json").write_text(json.dumps({"ma_dx": ma_dx, "ket": "luu", "hoithoai_id": ht}), encoding="utf-8")
        return {"tin": [t1, t2], "phien": ma_phien, "tep_phien": tep, "dx": [dx / f"{ma_dx}.json", dx / f"{ma_dx}.ket.json"]}

    BANG = ("hoithoai", "tinnhan", "tinnhan_tim", "tinnhan_tim_noi", "tinnhan_dau", "tacdong_ai", "tinnhan_camxuc",
            "chiase_lienket", "cuoc_goi", "tailieu_gan", "nhom_dahoc", "muctieu")

    def dem(self) -> dict:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            ra = {b: cn.execute(f"SELECT COUNT(*) FROM {b}").fetchone()[0] for b in self.BANG}
            ra["fk"] = cn.execute("PRAGMA foreign_key_check").fetchall()
        finally:
            cn.close()
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            ra["phien_cli"] = cn.execute("SELECT COUNT(*) FROM phien_cli").fetchone()[0]
        finally:
            cn.close()
        return ra


class KiemXoaHan(_NenXoaHan):
    def test_pd50_xoa_han_30(self):
        ht = self.cuoc("Sẽ xóa hẳn")
        dl = self.du_lieu(ht)
        self.dat(ht, trangthai="daxoa", xoa_luc=gio(29 * NGAY, lech=0))                         # 29 ngày (viết theo múi +00:00)
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 0)
        d = self.dem()
        self.assertTrue(all(d[b] >= 1 for b in self.BANG))
        self.assertEqual(d["phien_cli"], 1)
        self.dat(ht, xoa_luc=gio(30 * NGAY + 60, lech=-5))                                        # 30 ngày + 01 phút (múi -05:00)
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)
        d = self.dem()
        self.assertEqual({b: d[b] for b in self.BANG}, {b: 0 for b in self.BANG})
        self.assertEqual((d["fk"], d["phien_cli"]), ([], 0))
        self.assertFalse(any(p.exists() for p in dl["dx"]))
        self.assertTrue(dl["tep_phien"].exists())                                                 # cờ xóa tệp phiên mặc định TẮT
        self.assertFalse(trochuyen.XOA_PHIEN_CLI_BAT)

    def test_pd50_xoa_han_tep_phien_claude(self):   # CPO T504-LECH-TL A – cờ BẬT (sau lượt B): xóa đúng tệp theo H14
        ht, giu = self.cuoc("Xóa"), self.cuoc("Giữ")
        dl, dl2 = self.du_lieu(ht), self.du_lieu(giu)
        la = dl["tep_phien"].parent / "khong-phai-ma.jsonl"
        la.write_text("{}", encoding="utf-8")
        self.dat(ht, trangthai="daxoa", xoa_luc=gio(31 * NGAY))
        with mock.patch.object(trochuyen, "XOA_PHIEN_CLI_BAT", True):
            self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)
        self.assertFalse(dl["tep_phien"].exists())
        self.assertTrue(dl2["tep_phien"].exists())                                               # cuộc khác giữ
        self.assertTrue(la.exists())
        self.assertEqual(trochuyen._tep_phien_claude("../../etc/passwd"), [])                     # mã sai dạng: 0 ghép đường
        self.assertIsNotNone(phien_cli.mo_cua(giu, self.dl))

    def test_pd50_xoa_han_loi_giua_chung(self):   # CDA N-C5a-1 (phiếu 23 mục 17): phần ngoài Bot làm TRƯỚC, H07 xóa sau cùng
        ht = self.cuoc("Lỗi giữa chừng")
        dl = self.du_lieu(ht)
        self.dat(ht, trangthai="daxoa", xoa_luc=gio(31 * NGAY))
        goc = trochuyen._xoa_phien_cuoc
        with mock.patch.object(trochuyen, "_xoa_phien_cuoc", side_effect=OSError("đĩa bận")):
            self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 0)                              # lần 01: bước H14 lỗi
        self.assertEqual(self.h07(ht, "trangthai"), "daxoa")                                     # cuộc còn → lần sau gặp lại
        self.assertEqual(self.dem()["phien_cli"], 1)
        with mock.patch.object(trochuyen, "_xoa_phien_cuoc", side_effect=goc):
            self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)                              # lần 02: hết sạch
        d = self.dem()
        self.assertEqual(({b: d[b] for b in self.BANG}, d["phien_cli"], d["fk"]), ({b: 0 for b in self.BANG}, 0, []))
        self.assertFalse(any(p.exists() for p in dl["dx"]))

    def test_pd50_xoa_han_lich_goi(self):
        ma = (Path(__file__).resolve().parents[2] / "maychu/hethong/giamsat/lich.py").read_text(encoding="utf-8")
        i = ma.index("trochuyen.don_cuoc_da_xoa")
        self.assertIn("try:", ma[i - 300:i])
        self.assertIn("except Exception", ma[i:i + 300])


class KiemT507(_NenXoaHan):   # QĐ727 T5-07 "Xóa vĩnh viễn" cuộc ở mục Đã xóa; CDA phiếu 23 mục 25; CPO QD727-PT-TL (A08 thêm việc, 0 API mới)
    def post(self, c, ht, ma=200):
        r = c.post(f"/api/trochuyen/{ht}/trangthai", json={"viec": "xoa_vinh_vien"}, headers=H)
        self.assertEqual(r.status_code, ma, r.text)
        return r.json()

    def test_t507_xoa_vinh_vien(self):
        c, ht = self.khach(), self.cuoc("Xóa vĩnh viễn")
        self.du_lieu(ht)
        self.post(c, ht, 404)                                                                       # đang 'dung' → 404
        trochuyen.doi_trangthai(ht, self.ng, "luutru", self.dl)
        self.post(c, ht, 404)                                                                       # 'luutru' → 404
        trochuyen.doi_trangthai(ht, self.ng, "dua_lai", self.dl)
        trochuyen.doi_trangthai(ht, self.ng, "xoa", self.dl)
        truoc = self.dem()
        with mock.patch.object(trochuyen.luot, "dang_chay_cua", return_value="l1"):
            self.post(c, ht, 409)                                                                   # lượt AI đang chạy → 409, không xóa gì
        self.assertEqual(self.dem(), truoc)
        self.assertEqual(self.post(c, ht), {"xoa_vinh_vien": True})
        d = self.dem()
        self.assertEqual({b: d[b] for b in self.BANG}, {b: 0 for b in self.BANG})
        self.assertEqual((d["fk"], d["phien_cli"]), ([], 0))
        self.post(c, ht, 404)                                                                       # gọi lần 02 → 404
        khac = self.cuoc("Lạ", ng=maso.tao(), trangthai="daxoa", xoa_luc=gio(60))
        self.post(c, khac, 404)                                                                     # cuộc người khác → 404
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            f04 = cn.execute("SELECT congcu, lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'xoa_vinh_vien'").fetchall()
        finally:
            cn.close()
        self.assertEqual(f04, [("trochuyen", "xoa_vinh_vien", f"cuộc {ht}")])                     # F04: không tên, không nội dung
        self.assertNotIn("xoa_vinh_vien", trochuyen.VIEC_TT)

    def test_kt_c56_xoa_vinh_vien_dong_thoi(self):   # QA KT-0110-C56 (CPO SUA-C56 (2), CDA SUA-C56-GOIY): 03 lượt cùng lúc → 01 lần 200
        import threading
        c, ht = self.khach(), self.cuoc("Ba lượt cùng lúc")
        self.du_lieu(ht)
        trochuyen.doi_trangthai(ht, self.ng, "xoa", self.dl)
        rao, kq = threading.Barrier(3), []
        def goi():
            rao.wait()
            kq.append(c.post(f"/api/trochuyen/{ht}/trangthai", json={"viec": "xoa_vinh_vien"}, headers=H).status_code)
        ds = [threading.Thread(target=goi) for _ in range(3)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(60)
        self.assertEqual(sorted(kq), [200, 404, 404])
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            n = cn.execute("SELECT count(*) FROM nhatky_thaotac WHERE lenhcon = 'xoa_vinh_vien'").fetchone()[0]
        finally:
            cn.close()
        self.assertEqual(n, 1)                                                                     # F04 01 dòng

    def test_kt_c56_da_nhan_xoa_thi_404(self):   # xác định (0 luồng): lượt 01 đã đặt mốc 0 → lượt sau 404, không gọi xoa_han lần nữa
        c, ht = self.khach(), self.cuoc("Đã nhận xóa")
        self.du_lieu(ht)
        trochuyen.doi_trangthai(ht, self.ng, "xoa", self.dl)
        with mock.patch.object(trochuyen, "_xoa_phien_cuoc", side_effect=OSError("đĩa bận")):
            self.assertEqual(self.post(c, ht), {"xoa_vinh_vien": True, "cho_don": True})        # lượt 01: bước 2 lỗi, đã khóa
        with mock.patch.object(trochuyen, "xoa_han") as xh:
            self.post(c, ht, 404)                                                                   # lượt sau: 404, vòng dọn làm nốt
        xh.assert_not_called()

    def test_t507_xoa_han_loi_vong_don_lam_not(self):   # bước 2 lỗi → đã khóa: Lấy lại 410; vòng dọn mỗi giờ xóa nốt
        c, ht = self.khach(), self.cuoc("Lỗi giữa chừng")
        self.du_lieu(ht)
        trochuyen.doi_trangthai(ht, self.ng, "xoa", self.dl)
        with mock.patch.object(trochuyen, "_xoa_phien_cuoc", side_effect=OSError("đĩa bận")):
            self.assertEqual(self.post(c, ht), {"xoa_vinh_vien": True, "cho_don": True})
        self.assertEqual(self.h07(ht, "trangthai"), "daxoa")
        r = c.post(f"/api/trochuyen/{ht}/trangthai", json={"viec": "khoi_phuc"}, headers=H)
        self.assertEqual(r.status_code, 410)
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)
        self.assertIsNone(self.h07(ht, "trangthai"))
