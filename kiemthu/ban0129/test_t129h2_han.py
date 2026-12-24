"""Bài kiểm 0.12.9 T129-H2 – giới hạn thời gian riêng cho 01 lần gọi AI (QĐ905; phiếu tác động CX-205): `congai.goi(giay=…)` dừng
đúng hạn, tính chung mọi nguồn thử trong lần gọi, không để chương trình con chạy tiếp; lời gọi khác giữ 600 giây. CLI giả, 0 mạng."""
import inspect
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import httpx

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.hethong.mohinh import congai

TREO = "import time; time.sleep(60)"
AS_GIA = Path(__file__).parents[1] / "ban0110" / "as_gia_p13.py"
MO_THAT = subprocess.Popen


def nguon(so, loai="goi"):
    ma = f"goi_claude_{so:02d}" if loai == "goi" else f"khoa_openai_{so}"
    return {"id": f"n{so}", "ma": ma, "ten": f"Nguồn {so}", "loai": loai, "hang": "anthropic",
            "mohinh": {"id": "m", "ma": "mh-gia", "gia_vao": 1, "gia_ra": 1, "tien_ma": "USD"}}


class KiemChay(unittest.TestCase):
    """`_chay` khi có hạn: chạy như cũ nếu kịp, quá hạn thì dừng cả nhóm chương trình."""

    def chay(self, lenh, con, vao=None):
        tok = congai._HAN.set(time.monotonic() + con)
        try:
            return congai._chay([sys.executable, "-c", *lenh], dict(os.environ), vao=vao)
        finally:
            congai._HAN.reset(tok)

    def test_kip_han_thi_nhu_cu(self):
        r = self.chay(["import sys; sys.stdout.reconfigure(encoding='utf-8'); print(len(sys.stdin.read())); print('tiếng Việt'); sys.exit(3)"], 30, "x" * 300_000)
        self.assertEqual((r.returncode, r.stdout.split("\n")[:2]), (3, ["300000", "tiếng Việt"]))

    def test_qua_han_thi_dung(self):
        t0 = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.chay([TREO], 1)
        self.assertLess(time.monotonic() - t0, 8)
        with mock.patch.object(subprocess, "Popen", side_effect=AssertionError("hết hạn thì không mở chương trình")), \
                self.assertRaises(subprocess.TimeoutExpired):
            self.chay([TREO], -1)

    @unittest.skipIf(os.name == "nt", "nhóm tiến trình chỉ có ở máy chủ Linux")
    def test_khong_de_chuong_trinh_con(self):
        """Chương trình con lờ lệnh dừng, chương trình mẹ đã thoát hoặc chưa: đều phải hết."""
        with tempfile.TemporaryDirectory() as tm:
            for ten, cuoi in (("mẹ còn", "time.sleep(60)"), ("mẹ đã thoát", "")):
                with self.subTest(ten):
                    f = Path(tm) / "pid"
                    f.unlink(missing_ok=True)
                    con = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
                    me = f"import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', {con!r}]); open({str(f)!r}, 'w').write(str(p.pid)); {cuoi}"
                    with self.assertRaises(subprocess.TimeoutExpired):
                        self.chay([me], 2)
                    pid = int(f.read_text())
                    for _ in range(30):
                        try:
                            if Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z":
                                break
                        except FileNotFoundError:
                            break
                        time.sleep(0.1)
                    else:
                        self.fail("chương trình con còn chạy")


class KiemGoi(NenP7):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(congai, "dung_duoc", return_value=(True, "")))

    def goi(self, ds, **k):
        with mock.patch.object(congai, "_nguon", return_value=ds):
            return congai.goi("câu giả", loai_viec="viecnen_chung", bo_kynang=True, thumuc=self.dl, **k)

    def test_mac_dinh_600_giay(self):
        self.assertEqual((congai.GIAY_TOIDA, inspect.signature(congai.goi).parameters["giay"].default), (600, None))
        han = []
        with mock.patch.object(congai, "_goi_claude", side_effect=lambda *a, **k: han.append(congai._HAN.get()) or {"chu": "ok"}):
            self.assertEqual(self.goi([nguon(1)])["chu"], "ok")
            self.goi([nguon(1)], giay=180)
        self.assertIsNone(han[0])
        self.assertTrue(170 < han[1] - time.monotonic() <= 180)
        self.assertIsNone(congai._HAN.get())
        with mock.patch.object(congai, "_cho_lam"), mock.patch.object(congai.subprocess, "run") as r:
            congai._chay(["x"], {}, vao="a")
        self.assertEqual(r.call_args.kwargs["timeout"], 600)

    def test_han_chung_moi_nguon(self):
        """Nguồn 01 dùng hết hạn thì nguồn 02 không được gọi; không ghi sổ cho nguồn chưa gọi."""
        ds, goi = [nguon(1), nguon(2)], []

        def treo(so, *a, **k):
            goi.append(so)
            raise subprocess.TimeoutExpired("x", 1) if time.sleep(max(0, congai._HAN.get() - time.monotonic())) is None else None
        with mock.patch.object(congai, "_goi_claude", side_effect=treo):
            kq = self.goi(ds, giay=1)
        self.assertEqual((goi, [x["lydo"] for x in kq["bo_qua"]]), ([1], ["quá giờ", "quá giờ"]))
        self.assertIn("loi", kq)

    def test_cho_toi_luot_khong_tinh_vao_han(self):
        sem = threading.Semaphore(0)
        with mock.patch.object(congai, "_cho_phep", return_value=sem), \
                mock.patch.object(congai, "_goi_claude", side_effect=lambda *a, **k: {"chu": f"{congai._HAN.get() - time.monotonic():.1f}"}):
            threading.Timer(1.2, sem.release).start()
            self.assertGreater(float(self.goi([nguon(1)], giay=5)["chu"]), 4.5)

    def test_khoa_api(self):
        """Đường khóa API: hãng trả lời chậm thì dừng đúng hạn; hãng báo quá giờ thì là quá giờ, không phải lỗi."""
        d = nguon(9, "khoa")
        cho = threading.Event()
        self.addCleanup(cho.set)
        ca = {"trả chậm": lambda *a, **k: cho.wait(20), "hãng quá giờ": httpx.ReadTimeout("x")}
        for ten, viec in ca.items():
            with self.subTest(ten), mock.patch.object(congai.kho, "tim", return_value={}), mock.patch.object(congai.kho, "doc", return_value="khoa-gia"):
                c = mock.Mock()
                c.post.side_effect = viec
                t0 = time.monotonic()
                kq = self.goi([d], giay=1, client=c)
                self.assertLess(time.monotonic() - t0, 4)
                self.assertEqual([x["lydo"] for x in kq["bo_qua"]], ["quá giờ"])
                self.assertLessEqual(c.post.call_args.kwargs["timeout"], 1)


class KiemKhongCongCu(NenP7):
    """`goi(chi_chu=True)`: soi đúng lệnh, đúng yêu cầu gửi đi của từng đường gọi AI. Lượt đọc tệp không có công cụ nào."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(congai, "dung_duoc", return_value=(True, "")))
        self.enterContext(mock.patch.object(congai.dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.kb, self.ghi = self.dl / "kb.json", self.dl / "ghi.json"
        self.kb.write_text("{}", encoding="utf-8")
        self.lenh = []

    def goi(self, ma, loai="goi", **k):
        d = nguon(1, loai) | {"ma": ma}
        with mock.patch.object(congai, "_nguon", return_value=[d]):
            return congai.goi("câu giả", loai_viec="viecnen_chung", bo_kynang=True, thumuc=self.dl, giay=k.pop("giay", 30), chi_chu=True, **k)

    def mo_gia(self, *a, **k):
        """Thay đúng lúc mở chương trình, nên lệnh ở đây là lệnh thật đã dựng."""
        self.lenh.append(list(a[0]))
        return MO_THAT([sys.executable, "-X", "utf8", str(AS_GIA), str(self.kb), str(self.ghi)], *a[1:], **k)

    def test_chatgpt(self):
        with mock.patch.object(congai.subprocess, "Popen", side_effect=self.mo_gia), mock.patch.object(congai, "muc_codex", return_value=None), \
                mock.patch.object(congai, "_muc_thap_codex", side_effect=AssertionError("lượt đọc tệp không ép mức thấp nhất")):
            kq = self.goi("goi_chatgpt_01")
        self.assertEqual(kq.get("chu"), "ok", kq)
        self.assertEqual(self.lenh, [["cli-khong-co", "app-server", *congai.CODEX_TAT_LENH]])
        gui = json.loads(self.ghi.read_text(encoding="utf-8"))
        ts = gui["thread_start"]
        self.assertEqual((ts["config"], ts["ephemeral"], ts["sandbox"], ts["approvalPolicy"]), ({"web_search": "disabled"}, True, "read-only", "never"))
        self.assertNotIn("dynamicTools", ts)
        self.assertNotIn("effort", gui["turn_start"])

    def test_chatgpt_loi_khong_roi_ve_exec(self):
        def hong(*a, **k):
            self.lenh.append(list(a[0]))
            return MO_THAT([sys.executable, "-c", "raise SystemExit(3)"], *a[1:], **k)
        with mock.patch.object(congai.subprocess, "Popen", side_effect=hong), mock.patch.object(congai.subprocess, "run", side_effect=AssertionError("không chạy exec")):
            kq = self.goi("goi_chatgpt_01")
        self.assertIn("loi", kq)
        self.assertEqual([x[1] for x in self.lenh], ["app-server"])

    def test_chatgpt_giu_han(self):
        """App-server không trả lời: dừng đúng hạn của lượt, báo quá giờ."""
        with mock.patch.object(congai.subprocess, "Popen", side_effect=lambda *a, **k: MO_THAT([sys.executable, "-c", TREO], *a[1:], **k)):
            t0 = time.monotonic()
            kq = self.goi("goi_chatgpt_01", giay=2)
        self.assertLess(time.monotonic() - t0, 10)
        self.assertEqual([x["lydo"] for x in kq["bo_qua"]], ["quá giờ"])

    def test_claude(self):
        ra = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "usage": {"input_tokens": 1, "output_tokens": 1}})

        def chay(lenh, env, vao=None):
            self.lenh.append(lenh)
            return subprocess.CompletedProcess(lenh, 0, ra, "")
        with mock.patch.object(congai, "_chay", side_effect=chay):
            self.assertEqual(self.goi("goi_claude_01").get("chu"), "ok")
        lenh, = self.lenh
        self.assertEqual(lenh[lenh.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", lenh)
        self.assertEqual(lenh[lenh.index("--max-turns") + 1], "1")
        for c in ("--mcp-config", "--allowedTools", "--add-dir", "--resume"):
            self.assertNotIn(c, lenh)

    def khoa(self, ma, tra, **k):
        r = mock.Mock(status_code=200, text="")
        r.json.return_value = tra
        c = mock.Mock()
        c.post.return_value = r
        with mock.patch.object(congai.kho, "tim", return_value={}), mock.patch.object(congai.kho, "doc", return_value="khoa-gia"):
            return self.goi(ma, "khoa", client=c, **k), c.post.call_args.kwargs["json"]

    def test_khoa_api(self):
        """Câu trả lời dài hơn 4.096 token vẫn nhận đủ; trần riêng chỉ áp cho lượt có khai. Thân yêu cầu không có công cụ."""
        dai = "x" * 60_000
        an = {"content": [{"type": "text", "text": dai}], "usage": {"input_tokens": 3, "output_tokens": 15_000}, "stop_reason": "end_turn"}
        kq, than = self.khoa("khoa_anthropic_1", an, tra_toida=21_000)
        self.assertEqual((kq["chu"], than["max_tokens"]), (dai, 21_000))
        self.assertLessEqual(set(than), {"model", "max_tokens", "messages", "system"})
        self.assertEqual(self.khoa("khoa_anthropic_1", an)[1]["max_tokens"], 4_096, "lượt khác giữ như cũ")
        op = {"choices": [{"message": {"content": dai}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 3, "completion_tokens": 15_000}}
        kq, than = self.khoa("khoa_openai_1", op, tra_toida=21_000)
        self.assertEqual(kq["chu"], dai)
        self.assertLessEqual(set(than), {"model", "messages"})

    def test_cau_tra_loi_cham_tran(self):
        """Hãng nào báo dừng vì chạm trần độ dài thì kết quả có `bi_cat`; trả lời trọn thì không. Lượt trò chuyện không nhận thêm mục này."""
        dung = {"input_tokens": 3, "output_tokens": 21_000}
        for ly, cat in (("max_tokens", True), ("end_turn", False)):
            with self.subTest("khóa Anthropic", ly=ly):
                an = {"content": [{"type": "text", "text": '{"khoi": ['}], "usage": dung, "stop_reason": ly}
                self.assertEqual(self.khoa("khoa_anthropic_1", an, tra_toida=21_000)[0].get("bi_cat"), cat or None)
            with self.subTest("Claude", ly=ly):
                ra = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "x", "stop_reason": ly, "usage": dung})
                with mock.patch.object(congai, "_chay", side_effect=lambda lenh, env, vao=None: subprocess.CompletedProcess(lenh, 0, ra, "")):
                    self.assertEqual(self.goi("goi_claude_01").get("bi_cat"), cat or None)
        for ly, cat in (("length", True), ("stop", False)):
            with self.subTest("khóa OpenAI", ly=ly):
                op = {"choices": [{"message": {"content": "x"}, "finish_reason": ly}], "usage": {"prompt_tokens": 3, "completion_tokens": 9}}
                self.assertEqual(self.khoa("khoa_openai_1", op)[0].get("bi_cat"), cat or None)

    def test_hang_bao_loi_cham_tran(self):
        """Claude Code, Codex báo lỗi thay vì trả phần đầu: lý do của nguồn đó có `bi_cat`."""
        ra = json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "API Error: Claude's response exceeded the 32000 output token maximum.",
                         "usage": {}})
        with mock.patch.object(congai, "_chay", side_effect=lambda lenh, env, vao=None: subprocess.CompletedProcess(lenh, 1, ra, "")):
            kq = self.goi("goi_claude_01")
        self.assertEqual([x.get("bi_cat") for x in kq["bo_qua"]], [True], kq)
        a = {"loi": "Incomplete response returned, reason: max_output_tokens", "chu": [], "hanmuc": {"x": 1}}
        with mock.patch.object(congai, "_chay_as", return_value=a):
            kq = self.goi("goi_chatgpt_01")
        self.assertEqual([x.get("bi_cat") for x in kq["bo_qua"]], [True], kq)


if __name__ == "__main__":
    unittest.main()
