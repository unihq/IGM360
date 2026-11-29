"""Bài kiểm 0.11.0 P8 – PD31 (QĐ616 (D)): lượt trò chuyện → máy chủ chép kỹ năng `dung` vào `<thư mục lượt>/_kynang/<slug>.md`
(thân, không khối đầu tệp; không liên kết mềm); kỹ năng đã ngừng không chép; gọi ở `trochuyen.bat_luot`."""
import os
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p8 import MAU, NGUNG, NenP8, than
from maychu.hethong.mohinh import kynang, trochuyen

GOC = Path(__file__).resolve().parents[2]


class KiemPD31(NenP8):
    def test_pd31_chep_kynang(self):
        self.nap_mau()
        luot = self.dl / "tam_luot" / "luot01"
        ban = kynang.chep_vao_luot(luot, self.dl)
        self.assertEqual(ban, {m[0]: 1 for m in MAU})
        tep = sorted(p.name for p in (luot / "_kynang").iterdir())
        self.assertEqual(tep, sorted(f"{m[0]}.md" for m in MAU))                     # 03 `dung`, không có bản ngừng
        self.assertNotIn(f"{NGUNG[0]}.md", tep)
        for m in MAU:
            p = luot / "_kynang" / f"{m[0]}.md"
            self.assertEqual(p.read_text(encoding="utf-8"), than(m[0]))               # thân, không khối đầu tệp
            self.assertFalse(p.is_symlink())
            if os.name != "nt":
                self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(kynang.chep_vao_luot(self.dl / "tam_luot" / "luot02", self.dl) is not None, True)

    def test_pd31_khong_co_kynang_khong_tao(self):
        self.assertEqual(kynang.chep_vao_luot(self.dl / "tam_luot" / "luot03", self.dl), {})
        self.assertFalse((self.dl / "tam_luot" / "luot03").exists())

    def test_pd31_goi_o_bat_luot(self):
        """`trochuyen.bat_luot` chép trước khi lượt chạy – thư mục lượt có `_kynang/` lúc gọi AI."""
        self.nap_mau()
        thay = []

        def goi(cau, **k):
            thay.append(sorted(p.name for p in (self.dl / "tam_luot" / k["ma_luot"] / "_kynang").iterdir()))
            return {"chu": "ok", "nhatky_ai_id": None, "nguon": "thu"}
        with mock.patch.object(trochuyen.congai, "goi", side_effect=goi):
            trochuyen.gui(None, self.ng, "Phân tích lợi nhuận", self.dl)
        self.assertEqual(thay, [sorted(f"{m[0]}.md" for m in MAU)])
        ma = (GOC / "maychu/hethong/mohinh/trochuyen.py").read_text(encoding="utf-8")
        self.assertIn("kynang.chep_vao_luot(loidan.thumuc_luot(lt.id, thumuc), thumuc)", ma)


if __name__ == "__main__":
    unittest.main()
