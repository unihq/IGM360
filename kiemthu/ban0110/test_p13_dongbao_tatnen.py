"""Bài kiểm 0.11.0 P13 T3-06 phần máy chủ (QĐ725 (3) dòng báo + xem bản tóm + công tắc; CDA PTD-23 mục 3 (5); CPO
CUM3-BOSUNG: cờ `NEN_BAT` TẮT → không tóm, không dòng "Đã tóm"; mọi bài chạy CẢ 02 trạng thái cờ).

Hợp đồng (tên trường):
- Tin hệ thống H08 khi tóm ghi H07 thành công (cùng giao dịch): `vai` 'hethong', `noidung` '', `trangthai` 'xong',
  `phu_json` {loai: 'da_tom', den_luot (lượt cuối đã tóm), giu_luot (06 – số lượt AI đọc nguyên văn)}; 01 tin / lần tóm.
- Tin AI của lượt đã bỏ lượt cũ ở trần an toàn: `phu_json.bo_luot` {den_luot, ly_do ('tat_nen' | 'tran'), loai (mã loại
  nguồn vừa trả lời)}; 'tat_nen' chỉ khi cờ BẬT + cuộc tắt tự tóm + nguồn mở lại được gốc (bật lại thì tóm được – N10).
- GET /api/trochuyen/{ma} thêm `nen` (công tắc cuộc), `nen_bat` (cờ toàn hệ thống) – giao diện ẩn công tắc khi cờ TẮT.
- GET /api/trochuyen/{ma}/bantom → {hoithoai_id, tom_den_luot (0 = chưa có), luc (giờ tin `da_tom` mới nhất | null),
  muc: 06 danh sách [{chu, luot}] theo 06 tiêu đề khuôn N34, chi_tiet: [{chu, luot}] (mục N38 máy chủ nối)}.
- POST /api/trochuyen/{ma}/nen {bat} → {hoithoai_id, nen}; ghi H07 `tuychon_ghim_json` khóa `nen` (giữ khóa khác); F04 01 dòng.
- Người không trong cuộc → 404 như cuộc không có (CPO N-T306-1, tiền lệ T2-07 (c)); cuộc không có → 404. 0 bảng / cột mới. CLI giả, 0 lượt AI thật.
"""
import json
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, hai_trang_thai
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, lichsu, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

TOM_MAU = ("## Chủ đề, mục tiêu\n- Đối soát doanh thu tháng mẫu (lượt 1)\n"
           "## Quyết định đã chốt\n- Phí sàn tính theo bảng mới (lượt 12)\n- Hoàn tiền trừ vào kỳ phát sinh (lượt 3, 7)\n"
           "## Số liệu\n- Chưa có\n"
           "## Tệp, mã, tên riêng\n- Bảng đối soát mẫu (thay ở lượt 9) (lượt 2)\n"
           "## Việc dở, câu hỏi mở\n- Chờ bảng phí mới\n"
           "## Yêu cầu của người dùng\n- Trả lời ngắn, có bảng (lượt 2)\n"
           "## Chi tiết giữ nguyên văn\n- mã mẫu (lượt 5)")


class NenDongBao(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        dm.danh_sach()

    def he(self, ht: str) -> list[dict]:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return [{"noidung": n, "trangthai": t, "phu": json.loads(p) if p else None} for n, t, p in cn.execute(
                "SELECT noidung, trangthai, phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' ORDER BY luc, rowid",
                (ht,))]
        finally:
            cn.close()

    def da_tom(self, ht: str) -> list[dict]:
        return [t for t in self.he(ht) if (t["phu"] or {}).get("loai") == "da_tom"]

    def tc(self, ht: str):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT tuychon_ghim_json FROM hoithoai WHERE id = ?", (ht,)).fetchone()[0]
        finally:
            cn.close()

    def ai_cuoi(self, ht: str) -> dict:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            p = cn.execute("SELECT phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'ai' ORDER BY luc DESC, rowid DESC"
                           " LIMIT 1", (ht,)).fetchone()[0]
        finally:
            cn.close()
        return json.loads(p) if p else {}

    def khach(self, ng: str | None = "_"):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides.clear()
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
            "nguoidung_id": self.ng if ng == "_" else ng, "phien_id": "p1", "vaitro": "chu", "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def f04(self) -> list[tuple]:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = 'tu_tom'"
                              " ORDER BY rowid").fetchall()
        finally:
            cn.close()


class KiemTinDaTom(NenDongBao):
    def test_tom_duoc_ghi_01_tin_da_tom(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                self.cau_tom.clear()
                ht, tin = self.cuoc(60)              # 54 lượt ngoài 06 lượt > 2N → tóm đồng bộ trước lượt (cờ BẬT)
                with self.cli_gia():
                    kq = trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                self.assertEqual(kq["tra_loi"]["noidung"], "ok")
                dt = self.da_tom(ht)
                if not bat:                          # cờ TẮT: 0 tóm, 0 dòng "Đã tóm"
                    self.assertEqual((self.cau_tom, dt), ([], []))
                    continue
                self.assertEqual(len(self.cau_tom), 1)
                self.assertEqual(self.h07(ht), (ban_tom(), tin[-13]["id"]))
                self.assertEqual(dt, [{"noidung": "", "trangthai": "xong", "phu": {"loai": "da_tom", "den_luot": 54, "giu_luot": 6}}])

    def test_moi_lan_tom_01_tin(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            ht, tin = self.cuoc(40)
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")             # lượt 1–34
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "chua_can")           # không tóm → không thêm tin
            self.assertEqual([t["phu"]["den_luot"] for t in self.da_tom(ht)], [34])
            cn = ketnoi.mo("Bot", self.dl)
            try:
                for i in range(41, 66):
                    for vai in ("nguoi", "ai"):
                        trochuyen._ghi_tin(cn, ht, vai, ("nội dung mẫu " * 100)[:1250])
            finally:
                cn.close()
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")             # gộp lượt 35–59
            self.assertEqual([t["phu"]["den_luot"] for t in self.da_tom(ht)], [34, 59])

    def test_tom_loi_khong_ghi_tin(self):
        for tra, kq in (("không đúng khuôn", "sai_khuon"), ("", "rong")):
            with self.subTest(kq=kq), mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
                lichsu._LOI.clear()
                self.tom_tra = [tra]
                ht, _ = self.cuoc(40)
                self.assertEqual(lichsu.tom(ht, 50_000, self.dl), kq)
                self.assertEqual((self.h07(ht), self.da_tom(ht)), ((None, None), []))

    def test_ghi_h07_loi_thi_khong_co_tin(self):
        """Tin `da_tom` cùng giao dịch với H07: ghi tin lỗi → H07 giữ nguyên (không có bản tóm mà không có dòng báo)."""
        ht, _ = self.cuoc(40)
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia(), \
                mock.patch.object(trochuyen, "_ghi_tin", side_effect=RuntimeError("hỏng")):
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "loi")
        self.assertEqual((self.h07(ht), self.da_tom(ht)), ((None, None), []))


class KiemXemBanTom(NenDongBao):
    def test_xem_ban_tom_06_muc(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            self.tom_tra = [TOM_MAU]
            ht, _ = self.cuoc(40)
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")
        luc = [t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if (t["phu"] or {}).get("loai") == "da_tom"][0]["luc"]
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                r = self.khach().get(f"/api/trochuyen/{ht}/bantom")
                self.assertEqual(r.status_code, 200, r.text)
                d = r.json()
                self.assertEqual((d["hoithoai_id"], d["tom_den_luot"], d["luc"]), (ht, 34, luc))
                self.assertEqual(d["muc"], [
                    [{"chu": "Đối soát doanh thu tháng mẫu", "luot": "1"}],
                    [{"chu": "Phí sàn tính theo bảng mới", "luot": "12"}, {"chu": "Hoàn tiền trừ vào kỳ phát sinh", "luot": "3, 7"}],
                    [],                                                                      # "- Chưa có" → mục trống
                    [{"chu": "Bảng đối soát mẫu (thay ở lượt 9)", "luot": "2"}],
                    [{"chu": "Chờ bảng phí mới", "luot": ""}],
                    [{"chu": "Trả lời ngắn, có bảng", "luot": "2"}]])
                self.assertEqual(d["chi_tiet"], [{"chu": "mã mẫu", "luot": "5"}])

    def test_chua_tom(self):
        ht, _ = self.cuoc(3)
        d = self.khach().get(f"/api/trochuyen/{ht}/bantom").json()
        self.assertEqual((d["tom_den_luot"], d["luc"], d["muc"], d["chi_tiet"]), (0, None, [[]] * 6, []))

    def test_nguoi_khac_403_khong_co_404(self):
        ht, _ = self.cuoc(3)
        self.assertEqual(self.khach(maso.tao()).get(f"/api/trochuyen/{ht}/bantom").status_code, 404)   # CPO N-T306-1: 403 → 404
        self.assertEqual(self.khach().get(f"/api/trochuyen/{maso.tao()}/bantom").status_code, 404)


class KiemCongTac(NenDongBao):
    def test_xem_cuoc_tra_nen_va_co(self):
        ht, _ = self.cuoc(3, tuychon={"khac": 1, "nen": False})
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                d = self.khach().get(f"/api/trochuyen/{ht}").json()
                self.assertEqual((d["nen"], d["nen_bat"]), (False, bat))
        ht2, _ = self.cuoc(3)
        self.assertIs(self.khach().get(f"/api/trochuyen/{ht2}").json()["nen"], True)          # mặc định bật
        for bat in hai_trang_thai():                                                          # danh sách cuộc: cờ cho cuộc mới
            with self.subTest(ds=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                d = self.khach().get("/api/trochuyen").json()
                self.assertEqual((d["nen_bat"], len(d["hoithoai"])), (bat, 2))

    def test_dat_cong_tac_giu_khoa_khac(self):
        ht, _ = self.cuoc(3, tuychon={"khac": 1})
        c = self.khach()
        r = c.post(f"/api/trochuyen/{ht}/nen", json={"bat": False}, headers={"X-IGM360": "1"})
        self.assertEqual((r.status_code, r.json()), (200, {"hoithoai_id": ht, "nen": False}))
        self.assertEqual(json.loads(self.tc(ht)), {"khac": 1, "nen": False})
        self.assertFalse(lichsu._doc(ht, self.dl)["nen"])
        r = c.post(f"/api/trochuyen/{ht}/nen", json={"bat": True}, headers={"X-IGM360": "1"})
        self.assertEqual(r.json(), {"hoithoai_id": ht, "nen": True})
        self.assertEqual(json.loads(self.tc(ht)), {"khac": 1, "nen": True})
        self.assertEqual([x[:2] for x in self.f04()], [("trochuyen", "tu_tom")] * 2)
        self.assertTrue(all(ht in x[2] for x in self.f04()))

    def test_nguoi_khac_403_khong_co_404_thieu_dau_bao(self):
        ht, _ = self.cuoc(3)
        r = self.khach(maso.tao()).post(f"/api/trochuyen/{ht}/nen", json={"bat": False}, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, 404)                                              # CPO N-T306-1: 403 → 404
        self.assertIsNone(self.tc(ht))
        self.assertEqual(self.khach().post(f"/api/trochuyen/{maso.tao()}/nen", json={"bat": False},
                                           headers={"X-IGM360": "1"}).status_code, 404)
        self.assertEqual(self.f04(), [])

    def test_nguoi_ngoai_404_ca_hai_duong(self):
        """CPO N-T306-1 (CDA phiếu 23 mục 14): người ngoài cuộc → 404, mã + câu y như GET /trochuyen/{ma}; H07 không đổi."""
        ht, tin = self.cuoc(3, tuychon={"khac": 1})
        self.dat_h07(ht, TOM_MAU, tin[1]["id"])
        truoc = (self.h07(ht), self.tc(ht))
        ngoai = self.khach(maso.tao())
        mau = ngoai.get(f"/api/trochuyen/{ht}")
        self.assertEqual(mau.status_code, 404)
        for r in (ngoai.get(f"/api/trochuyen/{ht}/bantom"),
                  ngoai.post(f"/api/trochuyen/{ht}/nen", json={"bat": False}, headers={"X-IGM360": "1"}),
                  ngoai.post(f"/api/trochuyen/{ht}/nen", json={"bat": True}, headers={"X-IGM360": "1"})):
            self.assertEqual((r.status_code, r.json()), (404, mau.json()))
            self.assertEqual(r.json(), {"detail": "Không có cuộc trò chuyện này"})
        self.assertEqual((self.h07(ht), self.tc(ht)), truoc)
        self.assertEqual(self.f04(), [])

    def test_tat_thi_luot_sau_khong_tom_bat_lai_thi_tom(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                self.cau_tom.clear()
                ht, _ = self.cuoc(60)
                c = self.khach()
                self.assertEqual(c.post(f"/api/trochuyen/{ht}/nen", json={"bat": False}, headers={"X-IGM360": "1"}).status_code, 200)
                with self.cli_gia():
                    trochuyen.gui(ht, self.ng, "Câu hỏi một", self.dl)
                self.cho_nen()
                self.assertEqual((self.cau_tom, self.h07(ht), self.da_tom(ht)), ([], (None, None), []))
                c.post(f"/api/trochuyen/{ht}/nen", json={"bat": True}, headers={"X-IGM360": "1"})
                with self.cli_gia():
                    trochuyen.gui(ht, self.ng, "Câu hỏi hai", self.dl)
                self.cho_nen()
                self.assertEqual(len(self.cau_tom), 1 if bat else 0)
                self.assertEqual(len(self.da_tom(ht)), 1 if bat else 0)


class KiemBoLuot(NenDongBao):
    """Lượt bỏ lượt cũ ở trần an toàn (Claude 1M: 316.000 ký tự) → tin AI mang `bo_luot` cho dòng báo N10 / N11."""

    def test_bo_luot_tat_nen_va_co_tat(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                ht, _ = self.cuoc(130, tuychon={"nen": False})              # 130 lượt × 2.500 ≈ 327.000 > 316.000
                with self.cli_gia():
                    trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                b = self.ai_cuoi(ht).get("bo_luot")
                self.assertIsNotNone(b)
                self.assertGreaterEqual(b["den_luot"], 1)
                self.assertEqual((b["ly_do"], b["loai"]), ("tat_nen" if bat else "tran", "goi_claude"))
                self.assertEqual(self.cau_tom, [])

    def test_khong_bo_luot_khong_co_truong(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                ht, _ = self.cuoc(10)
                with self.cli_gia():
                    trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
                self.cho_nen()
                self.assertNotIn("bo_luot", self.ai_cuoi(ht))

    def test_nguon_khong_cong_cu_ly_do_tran(self):
        """Codex exec (không người nghe) không mở lại được gốc → N11 dù cờ BẬT + cuộc tắt tự tóm."""
        congai._HET_TK.clear()
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE ma = 'goi_claude_01'")
        finally:
            cn.close()
        self.nguon_codex(3, cua_so=272_000)
        dm.danh_sach()
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, _ = self.cuoc(60, tuychon={"nen": False})
            with self.cli_gia():
                trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl)
            self.cho_nen()
            b = self.ai_cuoi(ht).get("bo_luot")
            self.assertEqual((b["ly_do"], b["loai"]), ("tran", "goi_chatgpt"))


if __name__ == "__main__":
    unittest.main()
