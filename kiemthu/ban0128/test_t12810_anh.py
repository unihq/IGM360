"""Bài kiểm 0.12.8 T128-10 – câu hỏi kèm ảnh mà nguồn trả lời không xem được ảnh (QĐ374 (a), QĐ888): nói rõ trong câu trả lời, không
im lặng bỏ ảnh. Nguồn giả, 0 CLI, 0 mạng."""
import unittest
from unittest import mock

from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from kiemthu.ban0128.test_t12809_giainen import zip_
from maychu.hethong.mohinh import congai, docchu

C = docchu.CHU_DINHKEM
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40


class KiemAnh(NenNap):
    def gui(self, ma_nguon, *tep):
        ds = [self.c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": ten}).json()["ma_tep"] for ten, than in tep]
        nguon = {"id": "n1", "ma": ma_nguon, "ten": "Nguồn giả", "mohinh": None}
        self.cau = []

        def thu(d, *a, **k):
            self.cau.append(congai._TEP.get())
            return {"chu": "Trả lời giả", "nhatky_ai_id": None}
        with mock.patch.object(congai, "_nguon", return_value=[nguon]), mock.patch.object(congai, "_thu", side_effect=thu):
            r = self.c.post("/api/trochuyen", json={"noidung": "Ảnh này là gì?", "tep": ds}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["tra_loi"]["noidung"]

    def test_nguon_khong_xem_anh(self):
        for ma in ("goi_chatgpt_01", "goi_chatgpt_02", "khoa_openai_01", "khoa_anthropic_01"):
            with self.subTest(ma):
                chu = self.gui(ma, ("a.png", PNG), ("b.txt", b"chu"))
                self.assertEqual(chu, "Trả lời giả\n\n" + C["anh_bo"].format(ten="a.png"))
                self.assertIn(C["chen_anh"], self.cau[0]["chen"])
                self.assertIn(C["chen_anh"], self.cau[0]["chen_cc"])

    def test_claude_xem_duoc(self):
        for ma in ("goi_claude", "goi_claude_02"):
            self.assertEqual(self.gui(ma, ("a.png", PNG)), "Trả lời giả")

    def test_khong_co_anh(self):
        self.assertEqual(self.gui("goi_chatgpt_01", ("b.txt", b"chu")), "Trả lời giả")

    def test_anh_trong_tep_nen_va_nhieu_anh(self):
        chu = self.gui("goi_chatgpt_01", ("a.zip", zip_({f"{i}.png": PNG for i in range(1, 9)})))
        self.assertIn("a.zip › 1.png, a.zip › 2.png, a.zip › 3.png", chu)
        self.assertIn(C["anh_con"].format(n="05"), chu)
        self.assertNotIn("8.png", chu)


if __name__ == "__main__":
    unittest.main()
