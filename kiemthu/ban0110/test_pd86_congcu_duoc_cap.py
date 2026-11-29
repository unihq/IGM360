"""Bài kiểm 0.11.0 P9 – PD86 (QĐ707, QĐ708): danh sách được cấp = {Read, Grep, Glob, WebSearch, WebFetch, Write, Edit};
Write / Edit KHÔNG "lạ" (P19 mới nạp); nhóm "không bao giờ" (Bash, PowerShell, MCP…) vẫn dừng + F04 + chuông (PD35).
Câu lời dặn "công cụ cần duyệt: gọi riêng từng lần" thuộc P19 – không kiểm ở đây."""
import unittest
from unittest import mock

from kiemthu.ban0110.test_pd35_congcu_la import CAU, NenPD35, dong_assistant, dong_cong_cu
from maychu.hethong.mohinh import congai


class KiemPD86(NenPD35):
    def test_pd86_write_khong_la(self):
        for ten in ("Write", "Edit"):
            kq, nghe, _ = self.goi_nghe([dong_cong_cu(ten)], ngu=0)
            self.assertEqual(kq["chu"], "chữ trả lời", ten)
            self.assertFalse(nghe.dung.is_set())
        self.ra = [dong_assistant("Write"), dong_assistant("Edit")]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            self.assertEqual(congai.goi("Câu hỏi", loai_viec="dexuat")["chu"], "chữ trả lời")
        self.assertEqual((self.f04_chan(), self.chuong()), ([], []))
        self.assertEqual(congai.CONGCU_DUOC_CAP, ("Read", "Grep", "Glob", "WebSearch", "WebFetch", "Write", "Edit"))

    def test_pd86_bash_van_chan(self):
        for ten in ("Bash", "PowerShell", "mcp__x__y", "DeferredToolPlaceholder", "MultiEdit", "NotebookEdit"):
            self.assertTrue(congai.congcu_la(ten), ten)
        kq, _, _ = self.goi_nghe([dong_cong_cu("PowerShell")])
        self.assertEqual(kq.ten, "PowerShell")
        self.ra = [dong_assistant("Read"), dong_assistant("mcp__x__y")]            # công cụ MCP sau 01 Read hợp lệ
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            r = congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(r["loi"], CAU.format(ten="mcp__x__y"))
        self.assertEqual(len(r["bo_qua"]), 1)                                     # không thử nguồn kế
        self.assertEqual([x[3] for x in self.f04_chan()], ["congcu_la:PowerShell", "congcu_la:mcp__x__y"])
        self.assertEqual(sorted(x["chu"] for x in self.chuong()),
                         sorted(CAU.format(ten=t) for t in ("PowerShell", "mcp__x__y")))   # 01 dòng / công cụ


if __name__ == "__main__":
    unittest.main()
