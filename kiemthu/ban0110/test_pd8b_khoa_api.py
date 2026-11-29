"""Bài kiểm 0.11.0 PD8b – đường khóa API mang đủ lời dặn (CDA SOAT-P8-MA-KQ (5), SOAT-PD8b-CDA; QA SOAT-PD8b-QA Q1–Q4;
CPO P8b-KHOA-API, CUA0-PD8b-DONGY; QĐ617 "lõi luôn gửi đủ mỗi lượt").

Trước sửa (`congai._goi_khoa`, 6768144 dòng 1124): chỉ gửi 01 tin `user` → không có lõi (Phần 2 chống bịa, Phần 6 an toàn),
hồ sơ xưng hô, danh sách kỹ năng, chữ tệp đính kèm. Sau sửa: phần cố định vào `system` (Anthropic – CHUỖI, 0 `cache_control`)
/ 01 tin `system` (OpenAI), giống từng byte tệp lời dặn đường Claude CLI; câu `user` đúng từng byte câu Codex cùng lượt sau
khi bỏ phần cố định. API giả `httpx.MockTransport`, CLI không chạy (chặn ở `_goi_claude_chay` / `_chay`) – 0 gọi thật.
"""
import json
import subprocess
import unittest
from unittest import mock

import httpx

from maychu.dulieu import ketnoi, maso
from maychu.hethong.kekhoa import kho
from maychu.hethong.mohinh import congai, kynang, loidan, trochuyen
from kiemthu.ngay06 import test_congai as t06   # nhập cả mô-đun: bộ tìm bài không chạy lại bài của ngay06

CODINH = ("# BỘ QUY TẮC THỬ\n\n## Phần 1. Chung\n\nLuật 1 của bộ thử.\n\n## Phần 2. Không bịa\n\nChưa xác minh thì nói rõ.\n\n"
          "Kỹ năng có sẵn – mỗi dòng 01 kỹ năng: mã (tên): mô tả.\n- ma-thu (Kỹ năng thử): mô tả ngắn.\n\n"
          "Hồ sơ người dùng: gọi người dùng là anh; trợ lý xưng em.")
DONG = "Ngày giờ hiện tại: 29/11/2026 16:00 (UTC+07:00)"
KN = {"ma": "ma-thu", "phienban": 2, "chen": "Kỹ năng máy chủ chọn cho câu hỏi này: ma-thu (Kỹ năng thử). KN-THAN"}


def _ld(loai_viec, nguoi_id, ma_luot, thumuc):
    ld = {"codinh": CODINH, "dong": DONG, "mac_dinh": False}
    ld["tep"] = loidan.duong_tep(ma_luot or maso.tao(), thumuc)
    return ld


class NenPD8b(t06.NenCongAI):
    def setUp(self):
        super().setUp()
        self.gui = []
        self.enterContext(mock.patch.object(congai, "_loi_dan", side_effect=_ld))
        self.enterContext(mock.patch.object(congai, "_chon_kn", return_value=None))

    def api(self, req):
        self.gui.append({"url": str(req.url), "than": json.loads(req.content)})
        if "anthropic" in str(req.url):
            return httpx.Response(200, json={"content": [{"type": "text", "text": "Khóa API đây."}],
                                             "usage": {"input_tokens": 1000, "output_tokens": 200}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "OpenAI đây."}}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

    def client(self, xu=None):
        return httpx.Client(transport=httpx.MockTransport(xu or self.api))

    def khoa(self, ma="khoa_anthropic_01", uu=1):
        nid = self.them_khoa(ma, uu, None)
        cn = ketnoi.mo("Viecnen")
        try:
            cn.execute("UPDATE nguon_ai SET tran_tien_thang = 1000000 WHERE id = ?", (nid,))
        finally:
            cn.close()
        return nid

    def cau_codex(self, cau, dk=None, kn=None) -> str:
        """Câu đường Codex `exec` cùng lượt (`_goi_chatgpt_ld`, CLI chặn ở `_chay`)."""
        bat = {}

        def chay(lenh, env, vao=None, giay=None):
            bat["vao"] = vao
            ra = "\n".join(json.dumps(o) for o in (
                {"type": "item.completed", "item": {"id": "i1", "type": "agent_message", "text": "ok"}},
                {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}))
            return subprocess.CompletedProcess(lenh, 0, ra, "")
        a = congai._LOIDAN.set(_ld(None, None, None, None)), congai._TEP.set(dk), congai._KN_A.set(kn)
        try:
            with mock.patch.object(congai, "_chay", side_effect=chay):
                congai._goi_chatgpt_ld(1, cau, None, None)
        finally:
            congai._KN_A.reset(a[2])
            congai._TEP.reset(a[1])
            congai._LOIDAN.reset(a[0])
        return bat["vao"]

    def f04_khoa(self) -> list:
        cn = ketnoi.mo("Nhatky")
        try:
            return [r[0] for r in cn.execute("SELECT coalesce(thamso_tomtat, '') || ' ' || coalesce(lydo_chan, '')"
                                             " FROM nhatky_thaotac").fetchall()]
        finally:
            cn.close()


class KiemPD8b(NenPD8b):
    def test_pd8b_anthropic_system(self):
        # (a) đường Claude CLI cùng lời dặn: byte tệp `--append-system-prompt-file` đúng lúc CLI nhận (CLI không chạy)
        tep_cli = []

        def chay(lenh, *a, **k):
            tep_cli.append(open(lenh[lenh.index(congai.CO_LOIDAN_CLAUDE) + 1], "rb").read())
            return {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
                    "mohinh_bao": None, "kynang_dung": []}
        a = congai._LOIDAN.set(_ld(None, None, None, None))
        try:
            with mock.patch.object(congai, "_goi_claude_chay", side_effect=chay):
                congai._goi_claude_ld(1, "Câu 1", None, None)
        finally:
            congai._LOIDAN.reset(a)
        self.assertEqual(len(tep_cli), 1)
        # (b) đường khóa API Anthropic
        self.khoa()
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["chu"], "Khóa API đây.")
        than = self.gui[-1]["than"]
        self.assertIsInstance(than["system"], str)                                  # CDA (ii): dạng chuỗi
        self.assertEqual(than["system"].encode("utf-8"), tep_cli[0])                 # giống từng byte đường Claude CLI
        for x in ("# BỘ QUY TẮC THỬ", "## Phần 1.", "## Phần 2.", "Kỹ năng có sẵn", "Hồ sơ người dùng"):
            self.assertIn(x, than["system"])
        self.assertEqual(than["messages"], [{"role": "user", "content": DONG + "\n\nCâu 1"}])
        self.assertNotIn("cache_control", json.dumps(than))                         # CDA (ii): 0 cache_control (dời P13)
        self.assertEqual(self.g04()[-1][3], 6000)                                    # sotien công thức cũ: 1000×3 + 200×15

    def test_pd8b_openai_system(self):
        self.khoa("khoa_openai_01")
        congai.goi("Câu 2", loai_viec="dexuat", client=self.client())
        self.assertEqual(self.gui[-1]["than"]["messages"],
                         [{"role": "system", "content": CODINH}, {"role": "user", "content": DONG + "\n\nCâu 2"}])

    def test_pd8b_tep_dinh_kem_va_kynang_a(self):
        """CDA (i): chữ tệp như Codex (câu + chữ tệp + thân kỹ năng A); PD34 chèn 01 lần; PD33 → 01 lần ghi F04."""
        self.khoa()
        with mock.patch.object(congai, "_chon_kn", return_value=KN), mock.patch.object(kynang, "ghi_dung") as ghi:
            congai.goi("Câu 3", loai_viec="trochuyen", ma_luot=maso.tao(), tep={"ds": "DS-TEP", "chen": "CHU-TEP-CHEN"},
                       client=self.client())
        noi = self.gui[-1]["than"]["messages"][0]["content"]
        self.assertEqual(noi, DONG + "\n\nCâu 3\n\nCHU-TEP-CHEN\n\n" + KN["chen"])
        self.assertEqual((noi.count("CHU-TEP-CHEN"), noi.count("KN-THAN")), (1, 1))
        self.assertNotIn("DS-TEP", noi)                                              # danh sách tệp là của Claude CLI
        ghi.assert_called_once()
        self.assertEqual(ghi.call_args.args[0], [{"ma": "ma-thu", "phienban": 2}])

    def test_pd8b_goi_thu_khong_loidan(self):
        nid = self.khoa()
        with mock.patch.object(congai, "_chon_kn", return_value=KN) as chon:
            congai.goi("Câu thử", chi_nguon_id=nid, client=self.client())
        than = self.gui[-1]["than"]
        self.assertNotIn("system", than)                                             # PD12: Gọi thử không mang lời dặn
        self.assertEqual(than["messages"], [{"role": "user", "content": "Câu thử"}])
        chon.assert_not_called()


class KiemPD8bQA(NenPD8b):
    def test_pd8b_luot_loi_khong_dem(self):
        """QA Q1: API giả 500 → lượt lỗi, 0 F04 kỹ năng; 429 → chuyển nguồn kế, F04 đúng 01 dòng."""
        self.khoa()
        with mock.patch.object(congai, "_chon_kn", return_value=KN), mock.patch.object(kynang, "ghi_dung") as ghi:
            kq = congai.goi("Câu", loai_viec="dexuat", client=self.client(lambda r: httpx.Response(500, json={})))
        self.assertIn("loi", kq)
        ghi.assert_not_called()
        self.khoa("khoa_openai_01", 2)

        def xu(req):
            if "anthropic" in str(req.url):
                self.gui.append({"url": str(req.url), "than": json.loads(req.content)})
                return httpx.Response(429, json={})
            return self.api(req)
        with mock.patch.object(congai, "_chon_kn", return_value=KN), mock.patch.object(kynang, "ghi_dung") as ghi:
            kq = congai.goi("Câu", loai_viec="dexuat", client=self.client(xu))
        self.assertNotIn("loi", kq)
        self.assertEqual(kq["chu"], "OpenAI đây.")
        ghi.assert_called_once()
        self.assertEqual(ghi.call_args.args[0], [{"ma": "ma-thu", "phienban": 2}])

    def test_pd8b_cau_user_giong_codex(self):
        """QA Q2: câu `user` đường khóa API đúng TỪNG BYTE câu Codex cùng lượt sau khi bỏ phần cố định – 02 hãng; có ca tệp
        > 100.000 ký tự (cắt + câu F05-5, ghép thật bằng `trochuyen._chuan_bi_tep`) và ca có kỹ năng khớp."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            bam = "a" * 64
            (Path(d) / (bam + ".txt")).write_text("Dòng tệp dài. " * 8000, encoding="utf-8")   # 112.000 ký tự
            dk = trochuyen._chuan_bi_tep([{"ma_tep": bam, "ten": "Dai.txt", "co": 1, "tep": bam + ".txt"}], Path(d))
        self.assertIsNotNone(dk)
        self.assertLess(len(dk["chen"]), 112000)                                     # đã cắt (PD19)
        for kn in (None, KN):
            codex = self.cau_codex("Câu Q2", dk, kn)
            self.assertTrue(codex.startswith(CODINH + "\n\n"))
            bo_codinh = codex[len(CODINH) + 2:]
            for ma in ("khoa_anthropic_q2", "khoa_openai_q2"):
                self.gui.clear()
                nid = self.khoa(ma)
                d_ = {"id": nid, "ma": ma, "ten": "Khóa", "mohinh": {"id": None, "ma": "mo-hinh-x", "gia_vao": 3_000_000,
                                                                     "gia_ra": 15_000_000, "tien_ma": "USD"}}
                a = congai._LOIDAN.set(_ld(None, None, None, None)), congai._TEP.set(dk), congai._KN_A.set(kn)
                try:
                    congai._goi_khoa(d_, "Câu Q2", None, self.client())
                finally:
                    congai._KN_A.reset(a[2])
                    congai._TEP.reset(a[1])
                    congai._LOIDAN.reset(a[0])
                tin = self.gui[-1]["than"]["messages"]
                user = [x for x in tin if x["role"] == "user"][0]["content"]
                self.assertEqual(user.encode("utf-8"), bo_codinh.encode("utf-8"), (ma, kn is not None))

    def test_pd8b_khong_khop_kynang(self):
        """QA Q3: không khớp kỹ năng → 0 chèn, `kynang_dung` rỗng, 0 F04 – 02 hãng."""
        for ma in ("khoa_anthropic_01", "khoa_openai_01"):
            self.gui.clear()
            nid = self.khoa(ma)
            with mock.patch.object(kynang, "ghi_dung") as ghi:
                kq = congai.goi("Câu Q3", loai_viec="dexuat", client=self.client())
            self.assertNotIn("loi", kq)
            self.assertNotIn("Kỹ năng máy chủ chọn", json.dumps(self.gui[-1]["than"], ensure_ascii=False))
            ghi.assert_not_called()
            cn = ketnoi.mo("Viecnen")
            try:
                cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ?", (nid,))
            finally:
                cn.close()

    def test_pd8b_mot_yeu_cau_khoa_khong_lot(self):
        """QA Q4: đúng 01 yêu cầu mỗi lượt; khóa (x-api-key / Bearer) không lọt vào nhật ký máy và câu lỗi khi API giả trả
        401 / 500."""
        self.khoa()
        self.khoa("khoa_openai_01", 2)
        bimat = kho.doc(kho.tim("khoa_anthropic_01"))   # khóa giả `t06.NenCongAI.them_khoa` đã cất – đọc từ kho, không viết lại
        self.assertTrue(bimat)
        congai.goi("Câu", loai_viec="dexuat", client=self.client())
        self.assertEqual(len(self.gui), 1)                                           # nguồn đầu được → 01 yêu cầu
        for ma_http in (401, 500):
            for ma in ("khoa_anthropic_01", "khoa_openai_01"):
                cn = ketnoi.mo("Viecnen")
                try:
                    cn.execute("UPDATE nguon_ai SET trangthai = CASE WHEN ma = ? THEN 'dung' ELSE 'ngung' END"
                               " WHERE loai = 'khoa_api'", (ma,))
                finally:
                    cn.close()
                kq = congai.goi("Câu", loai_viec="dexuat",
                                client=self.client(lambda r, m=ma_http: httpx.Response(m, json={"error": "loi gia"})))
                self.assertIn("loi", kq)
                self.assertNotIn(bimat, json.dumps(kq, ensure_ascii=False))
        for dong in self.f04_khoa():
            self.assertNotIn(bimat, dong)


if __name__ == "__main__":
    unittest.main()
