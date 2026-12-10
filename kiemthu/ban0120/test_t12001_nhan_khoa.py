"""Bài kiểm 0.12.0 T120-01 (QĐ803, QĐ807; CDA phiếu 24 mục 6.3): nhận câu hãng khóa tài khoản CHỈ trong lỗi của công cụ AI.

Câu khóa nằm trong câu trả lời → không nhận (không ai ngắt được tài khoản bằng cách bắt AI nhắc lại câu). Câu khóa trong lỗi
(Claude Code `result` lỗi / stderr, Codex sự kiện lỗi, app-server, thân lỗi HTTP khóa API) → TaiKhoanBiKhoa, xét TRƯỚC hết
hạn mức. Dòng nói về MCP không nhận. CLI giả (`_chay`, `_chay_as`), mạng giả (MockTransport), 0 lượt AI thật.
"""
import json
import subprocess
import unittest
from unittest import mock

import httpx

from kiemthu.ban075.test_y31 import Nen
from maychu.hethong.mohinh import congai, khoa_tk

CAU_KHOA = "This organization has been disabled."
CAU_GOOGLE = ("This service has been disabled in this account for violation of Terms of Service. Please submit an appeal"
              " to continue using this product.")


def _xong(stdout="", stderr="", ma=0):
    return subprocess.CompletedProcess([], ma, stdout, stderr)


def _dong(*o):
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in o) + "\n"


class KiemNhanCau(unittest.TestCase):
    def test_mau_cau(self):
        for chu in (CAU_KHOA, CAU_GOOGLE, '{"error": {"code": "account_deactivated"}}',
                    "Error: Your account has been deactivated", "API Error: 403 " + CAU_KHOA.lower()):
            with self.subTest(chu=chu):
                self.assertTrue(khoa_tk.la_loi_khoa(chu))
        for chu in ("", None, "usage limit reached", "rate limit 429", "Not logged in · Please run /login",
                    "mcp server github: " + CAU_KHOA, "x" * 2000 + CAU_KHOA):
            with self.subTest(chu=chu):
                self.assertFalse(khoa_tk.la_loi_khoa(chu))

    def test_dong_mcp_bo_dong_khac_van_nhan(self):
        self.assertTrue(khoa_tk.la_loi_khoa("MCP server slack failed\n" + CAU_KHOA))

    def test_kiem_nem_loi(self):
        khoa_tk.kiem(None, "", "quota exceeded")
        with self.assertRaises(khoa_tk.TaiKhoanBiKhoa) as c:
            khoa_tk.kiem("", CAU_KHOA)
        self.assertIn("organization has been disabled", c.exception.loi)


class KiemDuongGoi(Nen):
    def test_claude_loi_result(self):
        r = _xong(_dong({"type": "result", "subtype": "success", "is_error": True, "result": "API Error: 403 " + CAU_KHOA}), ma=1)
        with mock.patch.object(congai, "_chay", return_value=r), self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
            congai._goi_claude(1, "hỏi", None)

    def test_claude_loi_stderr(self):
        r = _xong("", "Error: " + CAU_KHOA, ma=1)
        with mock.patch.object(congai, "_chay", return_value=r), self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
            congai._goi_claude(1, "hỏi", None)

    def test_claude_cau_tra_loi_khong_nhan(self):
        r = _xong(_dong({"type": "result", "subtype": "success", "is_error": False, "result": "Khách viết: " + CAU_KHOA,
                         "usage": {"input_tokens": 1, "output_tokens": 1}}))
        with mock.patch.object(congai, "_chay", return_value=r):
            kq = congai._goi_claude(1, "hỏi", None)
        self.assertIn(CAU_KHOA, kq["chu"])

    def test_claude_het_han_muc_giu_nhu_cu(self):
        r = _xong(_dong({"type": "result", "subtype": "success", "is_error": True, "result": "You've hit your limit"}), ma=1)
        with mock.patch.object(congai, "_chay", return_value=r), self.assertRaises(congai.HetHanMuc):
            congai._goi_claude(1, "hỏi", None)

    def test_codex_exec_su_kien_loi(self):
        r = _xong(_dong({"type": "error", "message": "unexpected status 403: " + CAU_KHOA}), ma=1)
        with mock.patch.object(congai, "_chay", return_value=r), self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
            congai._goi_chatgpt(1, "hỏi", None)

    def test_codex_exec_cau_tra_loi_khong_nhan(self):
        r = _xong(_dong({"type": "item.completed", "item": {"type": "agent_message", "text": CAU_KHOA}},
                        {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}))
        with mock.patch.object(congai, "_chay", return_value=r):
            kq = congai._goi_chatgpt(1, "hỏi", None)
        self.assertEqual(kq["chu"], CAU_KHOA)

    def test_codex_exec_stdout_loi_khong_doc(self):
        # mã thoát ≠ 0, không sự kiện lỗi: stdout có chữ trả lời dở → không nhận khóa, vẫn là lỗi thường như cũ
        r = _xong(_dong({"type": "item.completed", "item": {"type": "agent_message", "text": CAU_KHOA}}), ma=1)
        with mock.patch.object(congai, "_chay", return_value=r), self.assertRaises(RuntimeError) as c:
            congai._goi_chatgpt(1, "hỏi", None)
        self.assertNotIsInstance(c.exception, khoa_tk.TaiKhoanBiKhoa)

    def _as(self, loi=None, chu=None):
        return {"loi": loi, "chu": chu or [], "hanmuc": {}, "vao": 1, "ra": 1, "mohinh_bao": None}

    def test_app_server_nen_va_kiem_ban(self):
        with mock.patch.object(congai, "_chay_as", return_value=self._as(loi=CAU_KHOA)):
            with self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
                congai._goi_codex_nen(1, "hỏi", None, {})
            with self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
                congai.kiem_app_server(1, "hỏi", "codex-gia")
        with mock.patch.object(congai, "_chay_as", return_value=self._as(chu=[CAU_KHOA])):
            self.assertEqual(congai._goi_codex_nen(1, "hỏi", None, {})["chu"], CAU_KHOA)
            self.assertEqual(congai.kiem_app_server(1, "hỏi", "codex-gia"), CAU_KHOA)

    def _khoa_api(self, ma, ma_tt, than):
        nid = self.nguon(ma, "khoa_api", 9, "anthropic" if "anthropic" in ma else "openai")
        d = {"id": nid, "ma": ma, "mohinh": {"ma": "m-thu", "tien_ma": "USD", "gia_vao": 0, "gia_ra": 0}}
        c = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(ma_tt, json=than)))
        with mock.patch.object(congai.kho, "doc", return_value="k"), mock.patch.object(congai.kho, "tim", return_value="x"):
            return congai._goi_khoa(d, "hỏi", None, c)

    def test_khoa_api_than_loi(self):
        for ma in ("khoa_anthropic_01", "khoa_openai_01"):
            with self.subTest(ma=ma), self.assertRaises(khoa_tk.TaiKhoanBiKhoa):
                self._khoa_api(ma, 403, {"error": {"type": "permission_error", "message": CAU_KHOA}})
        with self.assertRaises(congai.HetHanMuc):   # 429 thường vẫn là hết hạn mức
            self._khoa_api("khoa_openai_02", 429, {"error": {"message": "Rate limit reached"}})

    def test_khoa_api_tra_loi_200_khong_nhan(self):
        kq = self._khoa_api("khoa_anthropic_02", 200, {"content": [{"type": "text", "text": CAU_KHOA}],
                                                        "usage": {"input_tokens": 1, "output_tokens": 1}})
        self.assertEqual(kq["chu"], CAU_KHOA)


if __name__ == "__main__":
    unittest.main()
