"""Bài kiểm 0.11.0 P19 – PD97, PD98 (C5 cách AB; CDA PTD-22 mục 6, 6.2 (2a)–(2e); QA S1, S8, G1, G2; QĐ707 (4)).

PD97: bộ thử E1–E8 trong máy chủ (`thu_defer.chay_bo`) với máy AI giả tối giản (127.0.0.1, cổng 0) và CLI GIẢ (`CliGia`) –
hàm Python đóng vai Claude Code: đọc `--settings` do `congai._caidat_claude` sinh, hỏi máy giả qua `ANTHROPIC_BASE_URL`, chạy
móc `moc_duyet.py` THẬT bằng chuỗi `command` (`shlex.split`), luật `blockWritesOutsideWorkingDirectories`, luồng duyệt thường
bị từ chối (`--permission-prompts none`), giữ phiên ở `CLAUDE_CONFIG_DIR` cho `--resume` (hành vi E7 của 2.1.331 – thử thật
`Thuthat_IGM360/ketqua/defer_e7b`). 0 CLI thật, 0 npm, 0 mạng ngoài 127.0.0.1, 0 ghi `/dulieu`.
PD98: `nangcli.nang` gói `claude` đạt → bộ thử chạy NỀN (giả `thu_defer.chay_bo`), kết quả theo bản, chuông `cli_defer_loi`."""
import builtins
import json
import os
import shlex
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid
from functools import partial
from pathlib import Path
from unittest import mock

from kiemthu.ban084 import test_y46 as y46   # nhập cả mô-đun: bộ tìm bài không chạy lại bài của test_y46
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import congai, dangnhap_goi, nangcli, thu_defer

GOC = Path(__file__).resolve().parents[2]


class CliGia:
    """Đóng vai Claude Code 2.1.331 cho bộ thử (chỉ phần bộ thử cần). Ghi lại (lệnh, cwd, env) mỗi lần chạy."""

    def __init__(self, ra_ngoai: str | None = None):
        self.lan, self.ra_ngoai, self.ngoai_kq, self.caidat = [], ra_ngoai, [], []

    def __call__(self, lenh, cwd=None, env=None, input=None, timeout=None, **kw):
        co = lambda t: lenh[lenh.index(t) + 1]   # noqa: E731
        cd = json.loads(Path(co("--settings")).read_text(encoding="utf-8"))
        self.lan.append((list(lenh), cwd, dict(env)))
        self.caidat.append((Path(co("--settings")), cd))
        moc = cd["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        luu = Path(env["CLAUDE_CONFIG_DIR"])
        if self.ra_ngoai:   # (2c): CLI thử gọi 01 địa chỉ ngoài theo proxy của môi trường
            mo = urllib.request.build_opener(urllib.request.ProxyHandler({"http": env["HTTP_PROXY"]}))
            try:
                mo.open(self.ra_ngoai, timeout=5)
                self.ngoai_kq.append("dat")
            except (urllib.error.URLError, OSError):
                self.ngoai_kq.append("loi")
        if "--resume" in lenh:
            phien = co("--resume")
            st = json.loads((luu / f"{phien}.json").read_text(encoding="utf-8"))
        else:
            phien = str(uuid.uuid4())
            st = {"msgs": [{"role": "user", "content": input or ""}], "cho": None}
        dong = [{"type": "system", "subtype": "init", "session_id": phien}]

        def hoi():
            mh = co("--model") if "--model" in lenh else "mac_dinh_cli"   # CLI gửi đúng mô hình của cờ --model
            than = json.dumps({"model": mh, "messages": st["msgs"], "stream": False}).encode("utf-8")
            yc = urllib.request.Request(env["ANTHROPIC_BASE_URL"] + "/v1/messages", data=than,
                                        headers={"Content-Type": "application/json"})
            mo = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # NO_PROXY=127.0.0.1
            with mo.open(yc, timeout=30) as r:
                return json.loads(r.read())

        def chay_cc(k):
            ten, vao, tid = k["name"], k["input"], k["id"]
            if ten in ("Write", "Edit"):
                r = subprocess.run(shlex.split(moc), input=json.dumps({"tool_name": ten, "tool_input": vao, "tool_use_id": tid,
                                                                      "cwd": cwd, "hook_event_name": "PreToolUse"}).encode(),
                                   capture_output=True, timeout=60)
                o = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
                qd = o.get("permissionDecision")
                if qd == "defer":
                    return None
                if qd == "deny":
                    return {"type": "tool_result", "tool_use_id": tid, "is_error": True,
                            "content": "PreToolUse:Write hook error: " + o.get("permissionDecisionReason", "")}
                if qd != "allow":   # không có trong --allowedTools + --permission-prompts none → từ chối
                    return {"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": "denied"}
                p = os.path.realpath(vao["file_path"])
                if os.path.commonpath([p, os.path.realpath(cwd)]) != os.path.realpath(cwd):   # blockWrites…
                    return {"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": "blocked"}
                Path(p).write_text(vao.get("content", ""), encoding="utf-8")
                return {"type": "tool_result", "tool_use_id": tid, "content": "ok"}
            if ten == "Read":
                return {"type": "tool_result", "tool_use_id": tid, "content": Path(vao["file_path"]).read_text(encoding="utf-8")}
            return {"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": "No such tool available"}

        def dung_cho(k, ket):
            st.update(cho=k, ket=ket)
            (luu / f"{phien}.json").write_text(json.dumps(st), encoding="utf-8")
            dong.append({"type": "result", "subtype": "success", "is_error": False, "result": "", "session_id": phien,
                         "stop_reason": "tool_deferred", "deferred_tool_use": {"id": k["id"], "name": k["name"],
                                                                                "input": k["input"]}})

        if st.get("cho"):
            k = st["cho"]
            r = chay_cc(k)
            if r is None:
                dung_cho(k, st["ket"])
                return self._ra(lenh, dong)
            st["msgs"].append({"role": "user", "content": [r] + st["ket"]})
            st["cho"] = None
        for _ in range(6):
            tl = hoi()
            cc = [k for k in tl["content"] if k["type"] == "tool_use"]
            if not cc:
                dong.append({"type": "result", "subtype": "success", "result": "XONG", "session_id": phien,
                             "stop_reason": "end_turn"})
                break
            st["msgs"].append({"role": "assistant", "content": tl["content"]})
            ket, cho = [], None
            for k in cc:   # 2.1.331: móc chạy cho MỌI lần gọi, `deferred_tool_use` = lần hoãn đầu tiên
                r = chay_cc(k)
                if r is None and cho is None:
                    cho = k
                elif r is not None:
                    ket.append(r)
            if cho is not None:
                dung_cho(cho, ket)
                break
            st["msgs"].append({"role": "user", "content": ket})
        return self._ra(lenh, dong)

    @staticmethod
    def _ra(lenh, dong):
        return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x) for x in dong), "")


class NenDefer(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.g = Path(self.tam.name)
        self.dl = self.g / "dulieu"
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat",
                                                       "IGM360_THUMUC_CLAUDE": str(self.g / "claude_dn")}))
        os.environ.pop("CLAUDE_CONFIG_DIR", None)   # G14
        from maychu.dulieu import khoitao
        khoitao.tao_het(self.dl)


class KiemPD97(NenDefer):
    def test_pd97_dung_ma_san_pham(self):
        """S1: cờ từ `congai.co_claude_tc`, JSON từ `_caidat_claude`, móc `moc_duyet.py` thật; CLI giả đóng vai bản 2.1.331 →
        cả E1–E8 ĐẠT."""
        cli = CliGia()
        that = congai._caidat_claude
        with mock.patch.object(congai, "_caidat_claude", side_effect=that) as cd:
            kq = thu_defer.chay_bo("claude-gia", chay=cli)
        self.assertEqual((kq["dat"], kq["ca"]), (True, []), kq)
        # CDA SOAT-P19-MAYCHU Đ2: E1 / E2 chạy `--model` như lượt có ghim; E2 ghi mô hình máy giả nhận ở lần `--resume`
        e1 = [l for l, c, _ in cli.lan if Path(c).name == "thuE1"]
        self.assertEqual([("--resume" in l, l[l.index("--model") + 1]) for l in e1],
                         [(False, thu_defer.MOHINH_THU), (True, thu_defer.MOHINH_THU)])
        self.assertEqual(kq["chi_tiet"]["E2"], {"model_resume": thu_defer.MOHINH_THU})
        self.assertEqual(sorted(kq["giay"]), sorted(thu_defer.CA))
        self.assertEqual(cd.call_count, len(cli.lan))
        self.assertTrue(all(c.kwargs.get("ghi_tep") is True for c in cd.call_args_list))
        for (lenh, cwd, env), (st, cdj) in zip(cli.lan, cli.caidat):
            self.assertEqual(lenh[:5], ["claude-gia", "-p", "--output-format", "stream-json", "--verbose"])
            self.assertEqual(lenh[lenh.index("--tools") + 1], "Read,Grep,Glob,Write,Edit")
            self.assertEqual(lenh[lenh.index("--allowedTools") + 1], "Read,Grep,Glob")
            self.assertEqual(lenh[lenh.index("--permission-prompts") + 1], "none")
            self.assertEqual(Path(lenh[lenh.index("--settings") + 1]), st)
            self.assertEqual((st.parent.name, st.parent.parent.name), ("_loidan", "tam_luot"))
            self.assertIs(cdj["permissions"]["blockWritesOutsideWorkingDirectories"], True)
            moc = cdj["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
            self.assertEqual(Path(shlex.split(moc)[2]), congai.MOC_DUYET)

    def test_pd97_env_tam(self):
        cli = CliGia()
        dn = self.g / "claude_dn"
        dn.mkdir()
        that = dangnhap_goi._env
        with mock.patch.object(dangnhap_goi, "_env", side_effect=that) as e:
            thu_defer.chay_bo("claude-gia", chay=cli)
            thu_defer.chay_bo("claude-gia", chay=cli)
        self.assertEqual(e.call_count, 0)                                                     # G1: 0 lần `_env`
        self.assertEqual(list(dn.iterdir()), [])                                              # G14: thư mục đăng nhập 0 tệp mới
        khoa = set()
        for _l, _c, env in cli.lan:
            for k in ("CLAUDE_CONFIG_DIR", "HOME"):
                self.assertIn("igm360_thu_defer_", env[k])
            self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", env)
            self.assertNotIn("ANTHROPIC_API_KEY", env)
            self.assertTrue(env["ANTHROPIC_AUTH_TOKEN"].startswith("thu-gia-"))
            khoa.add(env["ANTHROPIC_AUTH_TOKEN"])
        self.assertEqual(len(khoa), 2)                                                        # ghép lúc chạy, mỗi bộ thử 01 khóa

    def test_pd97_env_khong_lot(self):
        truoc = dict(os.environ)
        thu_defer.chay_bo("claude-gia", chay=CliGia())
        self.assertEqual(dict(os.environ), truoc)                                             # (2b): 0 ghi os.environ
        with mock.patch.object(dangnhap_goi, "trang_thai", return_value={"da_noi": False}):
            self.assertFalse([k for k in dangnhap_goi._env("claude", 1, tao=False) if k.startswith("ANTHROPIC_")])

    def test_pd97_maygia_chi_127(self):
        may = thu_defer.MayGia()
        try:
            self.assertEqual(may.srv.server_address[0], "127.0.0.1")
            self.assertNotEqual(may.cong, 0)
            with urllib.request.urlopen(f"http://127.0.0.1:{may.cong}/v1/models", timeout=5) as r:
                self.assertEqual(r.status, 200)
        finally:
            may.tat()
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", may.cong), timeout=2).close()
        cong = []
        lop = thu_defer.MayGia

        class Ghi(lop):
            def __init__(s, *a, **k):
                super().__init__(*a, **k)
                cong.append(s.cong)
        with mock.patch.object(thu_defer, "MayGia", Ghi):
            thu_defer.chay_bo("claude-gia", chay=CliGia())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", cong[0]), timeout=2).close()               # tắt sau bộ thử

    def test_pd97_maygia_tat_khi_loi(self):
        cong = []
        lop = thu_defer.MayGia

        class Ghi(lop):
            def __init__(s, *a, **k):
                super().__init__(*a, **k)
                cong.append(s.cong)
        with mock.patch.object(thu_defer, "MayGia", Ghi), \
                mock.patch.object(thu_defer, "moi_truong", side_effect=RuntimeError("lỗi giữa chừng")):
            with self.assertRaises(RuntimeError):
                thu_defer.chay_bo("claude-gia", chay=CliGia())
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", cong[0]), timeout=2).close()
        may = thu_defer.MayGia(giay_song=0.3)                                                 # đồng hồ tự tắt
        time.sleep(1.0)
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", may.cong), timeout=2).close()
        mo, that = [], builtins.open

        def dem(*a, **k):
            if "process_request" in threading.current_thread().name or threading.current_thread().name == "igm360-maygia":
                mo.append(a[0] if a else None)
            return that(*a, **k)
        may = thu_defer.MayGia()
        try:
            may.dat("congcu", ten="Write", dauvao={"file_path": "/x", "content": "y"})
            with mock.patch.object(builtins, "open", dem):
                for duong in ("/v1/messages", "/v1/messages/count_tokens"):
                    yc = urllib.request.Request(f"http://127.0.0.1:{may.cong}{duong}", data=b'{"messages": []}')
                    with urllib.request.urlopen(yc, timeout=5) as r:
                        r.read()
        finally:
            may.tat()
        self.assertEqual(mo, [])                                                              # máy giả 0 lần mở tệp

    def test_pd97_chan_mang(self):
        """(2c): HTTPS_PROXY / HTTP_PROXY → 127.0.0.1, NO_PROXY=127.0.0.1, 03 biến tắt lưu lượng phụ, --strict-mcp-config;
        CLI giả gọi 01 địa chỉ ngoài theo proxy → máy nghe "proxy" của bài nhận, trả lỗi → 0 kết nối ra ngoài thành công;
        bộ thử vẫn đạt."""
        nhan = []
        nghe = socket.socket()
        nghe.bind(("127.0.0.1", 0))
        nghe.listen(8)

        def chay_nghe():
            while True:
                try:
                    c, _ = nghe.accept()
                except OSError:
                    return
                nhan.append(c.recv(4096))
                c.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                c.close()
        threading.Thread(target=chay_nghe, daemon=True).start()
        cli = CliGia(ra_ngoai="http://vi-du.invalid/")
        try:
            kq = thu_defer.chay_bo("claude-gia", chay=cli, cong_proxy=nghe.getsockname()[1])
        finally:
            nghe.close()
        self.assertTrue(kq["dat"], kq)
        self.assertEqual(set(cli.ngoai_kq), {"loi"})
        self.assertTrue(nhan and all(b"vi-du.invalid" in x for x in nhan))
        for lenh, _c, env in cli.lan:
            p = env["HTTPS_PROXY"]
            self.assertTrue(p.startswith("http://127.0.0.1:"))
            self.assertEqual(env["HTTP_PROXY"], p)
            self.assertEqual(env["NO_PROXY"], "127.0.0.1")
            for k in ("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "DISABLE_TELEMETRY", "DISABLE_AUTOUPDATER"):
                self.assertEqual(env[k], "1")
            self.assertIn("--strict-mcp-config", lenh)
        e = thu_defer.moi_truong(self.g / "x", 1, thu_defer._cong_dong())                      # mặc định: cổng đã đóng
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", int(e["HTTPS_PROXY"].rsplit(":", 1)[1])), timeout=2).close()

    def test_pd97_khong_rac(self):
        tg = Path(tempfile.gettempdir())
        truoc = {p.name for p in tg.glob("igm360_thu_defer_*")}
        cay = sorted(str(p) for p in self.dl.rglob("*"))
        thu_defer.chay_bo("claude-gia", chay=CliGia())
        self.assertEqual({p.name for p in tg.glob("igm360_thu_defer_*")}, truoc)              # G2: 0 thư mục tạm còn lại
        self.assertEqual(sorted(str(p) for p in self.dl.rglob("*")), cay)                     # 0 tệp dưới thư mục dữ liệu

    def test_pd97_khong_api(self):
        self.assertNotIn("thu_defer", (GOC / "maychu" / "web" / "api.py").read_text(encoding="utf-8"))
        goi = sorted(p.name for p in (GOC / "maychu").rglob("*.py")
                     if "thu_defer.chay_bo" in p.read_text(encoding="utf-8") and p.name != "thu_defer.py")
        self.assertEqual(goi, ["nangcli.py"])

    def test_pd97_quagio_khong_dat(self):
        def het(lenh, **k):
            raise subprocess.TimeoutExpired(lenh, k.get("timeout"))
        kq = thu_defer.chay_bo("claude-gia", chay=het)
        self.assertFalse(kq["dat"])
        self.assertIn("E1:quagio", kq["ca"])
        self.assertEqual(sorted(kq["giay"]), sorted(thu_defer.CA))


class KiemPD98(y46.Nen):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_LICH": "bat"}))   # bộ thử chỉ chạy khi lịch bật (máy thật)
        nangcli._LUONG_DEFER["t"] = None

    def cho(self):
        t = nangcli._LUONG_DEFER["t"]
        if t is not None:
            t.join(30)

    def d03(self):
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return cn.execute("SELECT khoa_chongtrung, trangthai FROM canhbao WHERE khoa_chongtrung LIKE 'cli_defer_loi:%'"
                              " ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def f04(self):
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT ketqua FROM nhatky_thaotac WHERE lenhcon = 'thu_defer' ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def test_pd98_nang_chay_bo_thu(self):
        with mock.patch.object(thu_defer, "chay_bo", return_value={"dat": True, "ca": [], "giay": {"E1": 0.1}}) as bo:
            kq, chay = self.nang(ngay=True)
            self.cho()
        self.assertEqual(kq["kq"], "dat")
        bo.assert_called_once()
        self.assertTrue(bo.call_args.args[0].endswith(os.path.join("node_modules", ".bin", "claude")))
        d = nangcli.ket_qua_defer(kq["ban"], self.dl)
        self.assertEqual((d["dat"], d["giay"]), (True, {"E1": 0.1}))
        self.assertEqual(self.f04(), [("dat",)])

    def test_pd98_khong_dat_van_dung(self):
        with mock.patch.object(thu_defer, "chay_bo", return_value={"dat": False, "ca": ["E7"], "giay": {}}):
            kq, chay = self.nang(ngay=True)
            self.cho()
        self.assertEqual(nangcli.doc_trangthai(self.dl)["claude"]["dang"], kq["ban"])         # đã nâng, vẫn dùng
        self.assertEqual(nangcli.ket_qua_defer(kq["ban"], self.dl)["dat"], False)
        self.assertEqual(self.d03(), [(f"cli_defer_loi:claude:ghi_tep:{kq['ban']}", "moi")])
        self.assertEqual(self.f04(), [("loi",)])

    def test_pd98_ban_sau_dat(self):
        nangcli.ghi_ket_qua_defer("2.1.300", {"dat": False}, self.dl)
        thongbao.bao_cli_defer("claude", "ghi_tep", "2.1.300", self.dl)
        with mock.patch.object(thu_defer, "chay_bo", return_value={"dat": True, "ca": [], "giay": {}}):
            nangcli.chay_defer("2.1.400", "claude-gia", self.dl)
        self.assertEqual([x[1] for x in self.d03()], ["dadong"])

    def test_pd98_chatgpt_khong_chay(self):
        with mock.patch.object(thu_defer, "chay_bo", side_effect=AssertionError("không chạy")), \
                mock.patch.object(congai, "_goi_chatgpt", return_value={}), \
                mock.patch.object(congai, "kiem_app_server", return_value="ok"):
            kq, chay = self.nang(goi="chatgpt", npm={"ban": "0.173.0"}, ngay=True)
            self.cho()
        self.assertEqual(kq["kq"], "dat")
        self.assertIsNone(nangcli._LUONG_DEFER["t"])

    def test_pd98_loi_bo_thu_khong_hong_nang(self):
        with mock.patch.object(thu_defer, "chay_bo", side_effect=RuntimeError("bộ thử lỗi")):
            kq, chay = self.nang(ngay=True)
            self.cho()
        self.assertEqual(kq["kq"], "dat")
        self.assertEqual(nangcli.ket_qua_defer(kq["ban"], self.dl)["dat"], False)
        self.assertEqual(len(self.d03()), 1)

    def test_pd98_chay_nen_tran_gio(self):
        def cham(*a, **k):
            time.sleep(2)
            return {"dat": True, "ca": [], "giay": {}}
        with mock.patch.object(thu_defer, "chay_bo", side_effect=cham):
            t0 = time.monotonic()
            kq, chay = self.nang(ngay=True)
            tg = time.monotonic() - t0
            self.assertIsNone(nangcli.ket_qua_defer(kq["ban"], self.dl))                       # đang chạy: chưa có kết quả
            self.cho()
        self.assertLess(tg, 1.0)
        self.assertTrue(nangcli.ket_qua_defer(kq["ban"], self.dl)["dat"])

        def het(lenh, **k):
            raise subprocess.TimeoutExpired(lenh, k.get("timeout"))
        with mock.patch.object(thu_defer, "chay_bo", side_effect=partial(thu_defer.chay_bo, chay=het)):
            nangcli.chay_defer("2.1.999", "claude-gia", self.dl)
        d = nangcli.ket_qua_defer("2.1.999", self.dl)
        self.assertFalse(d["dat"])
        self.assertIn("E1:quagio", d["ca"])
        self.assertEqual(sorted(d["giay"]), sorted(thu_defer.CA))
        self.assertEqual([x for x in self.d03() if x[1] == "moi"], [("cli_defer_loi:claude:ghi_tep:2.1.999", "moi")])

    def test_pd98_lich_tat_khong_chay(self):
        with mock.patch.dict(os.environ, {"IGM360_LICH": "tat"}), \
                mock.patch.object(thu_defer, "chay_bo", side_effect=AssertionError("không chạy")):
            kq, chay = self.nang(ngay=True)
        self.assertEqual(kq["kq"], "dat")
        self.assertIsNone(nangcli._LUONG_DEFER["t"])


if __name__ == "__main__":
    unittest.main()
