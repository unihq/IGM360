"""Bài kiểm 0.11.0 P20 – PD89 (QĐ705-DL (b); CDA PTD-22 4.5 (4)): bước nâng bỏ `trochuyen` khỏi mọi G08
`macdinh_cho_json` 01 lần lúc khởi động (F04 chỉ khi có bỏ, chạy lại 0 đổi, lỗi không chặn khởi động) + A39 (C7): đặt
mặc định cho `trochuyen` → 400 (chữ R19 TẠM)."""
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p20 import NenP20
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai
from maychu.hethong.mohinh import danhmuc_mohinh as dm

GOC = Path(__file__).resolve().parents[2]
R19 = "Trò chuyện AI chạy theo Thứ tự dùng, không đặt mô hình mặc định riêng."   # TAM P20-CHU R19 cột A


class KiemPD89(NenP20):
    def dat_json(self, mid: str, gt) -> None:
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE mohinh_ai SET macdinh_cho_json = ? WHERE id = ?", (json.dumps(gt) if gt is not None else None, mid))
        finally:
            cn.close()

    def json_cua(self, mid: str):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            j = cn.execute("SELECT macdinh_cho_json FROM mohinh_ai WHERE id = ?", (mid,)).fetchone()[0]
        finally:
            cn.close()
        return json.loads(j) if j else None

    def test_pd89_nang_bo_trochuyen(self):
        ids = {m["ma"]: m["id"] for m in dm.danh_sach()["nhom"][0]["mohinh"]}
        a, b = ids["sonnet"], ids["opus"]
        self.dat_json(a, ["trochuyen", "dexuat"])
        self.dat_json(b, ["trochuyen"])
        self.assertEqual(sorted(dm.bo_macdinh_trochuyen(self.dl)), sorted([a, b]))
        self.assertEqual((self.json_cua(a), self.json_cua(b)), (["dexuat"], None))
        f = self.f04("bo_macdinh_trochuyen")
        self.assertEqual(len(f), 1)
        self.assertEqual((f[0][0], sorted(f[0][1].split(", ")), f[0][2]), ("mohinh", sorted([a, b]), None))
        self.assertEqual(dm.bo_macdinh_trochuyen(self.dl), [])                  # chạy lại: 0 đổi, 0 F04
        self.assertEqual(len(self.f04("bo_macdinh_trochuyen")), 1)
        congai.goi("hỏi", loai_viec="trochuyen")                                 # cuộc mới theo thẻ đầu Thứ tự dùng
        self.assertEqual(self.goi[-1], ("claude", 1, None))

    def test_pd89_loi_khong_chan_khoidong(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        bien = {"IGM360_LICH": "tat", "IGM360_COOKIE_SECURE": "0"}
        with mock.patch.dict(os.environ, bien), \
                mock.patch.object(dm, "bo_macdinh_trochuyen", side_effect=RuntimeError("hỏng giả")) as bo:
            with TestClient(khoidong.app) as c:
                self.assertEqual(c.get("/suckhoe").status_code, 200)
        self.assertEqual(bo.call_count, 1)                                        # đã gọi 01 lần lúc khởi động
        ma = (GOC / "maychu/khoidong.py").read_text(encoding="utf-8")
        self.assertIn("danhmuc_mohinh.bo_macdinh_trochuyen()", ma)

    def test_pd89_api_tu_choi_trochuyen(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        c = TestClient(khoidong.app)
        h = {"X-IGM360": "1"}
        r = c.post("/api/mohinh/macdinh", json={"loai_viec": "trochuyen", "khoa": "goi_claude|sonnet"}, headers=h)
        self.assertEqual((r.status_code, r.json()["detail"]), (400, R19))
        self.assertEqual(self.f04("doi_macdinh"), [])
        r = c.post("/api/mohinh/macdinh", json={"loai_viec": "dexuat", "khoa": "goi_claude|sonnet"}, headers=h)
        self.assertEqual(r.status_code, 200)


if __name__ == "__main__":
    unittest.main()
