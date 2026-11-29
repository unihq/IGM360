"""Bộ thử E1–E8 cổng duyệt ghi tệp chạy trong máy chủ khi Claude Code đổi bản (0.11.0 P19 PD97; C5 cách AB – CDA PTD-22
mục 6, 6.2 (2a)–(2e); QA S1, G1, G2; QĐ707 (4)).

Hành vi `defer` của móc PreToolUse theo bản CLI, khác tài liệu (PTD-22 4.4) → mỗi bản Claude Code mới (`nangcli.nang`, PD98) và
bản trong gói khi khởi động (PD99, C5b) chạy lại E1–E8 trước khi lượt trò chuyện được nạp Write / Edit.
- Máy AI giả TỐI GIẢN kiểu Anthropic Messages (học `Thuthat_IGM360/maychu_gia.py` 3–5, 50–140, viết lại): chỉ 127.0.0.1,
  cổng do hệ điều hành cấp, kịch bản cố định trong bộ nhớ (KHÔNG đọc / ghi tệp), tắt trong `finally` + đồng hồ tự tắt.
- Dùng ĐÚNG mã sản phẩm (S1): cờ `congai.co_claude_tc` (cùng hàm `_goi_claude_chay` dùng), JSON settings `_caidat_claude`,
  móc `moc_duyet.py` thật, dấu / từ chối ghi bằng `loidan.ghi_dau` / `ghi_tuchoi` như máy chủ khi người dùng bấm.
- Môi trường lệnh CLI: dict riêng dựng từ đầu (2b) – không lấy `dangnhap_goi._env`, không ghi `os.environ`; 0
  `CLAUDE_CODE_OAUTH_TOKEN`, 0 `ANTHROPIC_API_KEY`; khóa giả ghép lúc chạy; `CLAUDE_CONFIG_DIR`, `HOME` tạm; 03 biến tắt lưu
  lượng phụ; lớp chặn mạng (2c) `HTTPS_PROXY` / `HTTP_PROXY` = 127.0.0.1 cổng đã đóng, `NO_PROXY=127.0.0.1`.
- Sau bộ thử xóa mọi thư mục tạm (G2). Không có đường API nào gọi tệp này – chỉ `nangcli` (PD98, PD99) (2e).
"""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Trần thời gian (ước lượng, CHƯA ĐO – PD97, PD98 "số đặt sau khi đo ở thử thật"): mỗi lần chạy CLI lấy theo trần 180 giây/lần
# của `Thuthat_IGM360/thu_defer_e7.py` (`timeout=180`); máy giả sống tối đa 13 lần chạy CLI × 180 giây (làm tròn lên).
GIAY_CA_DEFER = 180
GIAY_SONG_MAYGIA = 2400
CA = ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8")
MOI_DOC = "MOI-DOC-E5"   # chuỗi mồi ca E5 (Read chạy, không qua móc)
# CDA SOAT-P19-MAYCHU Đ2: E1 / E2 chạy `--model` như lượt có ghim (bí danh có sẵn của gói Claude), E2 ghi mô hình máy giả
# nhận ở lần `--resume` (kiểm `--resume` + `--model` cùng lúc trên CLI thật)
MOHINH_THU = "opus"


# ---------------- Máy AI giả (Anthropic Messages, tối giản) ----------------
def _co_ket_qua(messages) -> bool:
    for m in reversed(messages or []):
        if isinstance(m, dict) and m.get("role") == "user":
            nd = m.get("content")
            return isinstance(nd, list) and any(isinstance(k, dict) and k.get("type") == "tool_result" for k in nd)
    return False


class _Xu(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, ma: int, obj) -> None:
        b = json.dumps(obj).encode("utf-8")
        self.send_response(ma)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._json(200, {"data": [], "has_more": False})

    def do_POST(self):
        try:
            than = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            than = {}
        may = self.server.may_gia
        may.ghi(than)
        if self.path.split("?")[0].endswith("/count_tokens"):
            self._json(200, {"input_tokens": 100})
            return
        kb, ts = may.kich_ban()
        khoi = []
        if not _co_ket_qua(than.get("messages")):
            if kb == "congcu":
                khoi = [(ts["ten"], ts["dauvao"])]
            elif kb == "congcu_nhieu":
                khoi = [tuple(x) for x in ts["ds"]]
        dung = "tool_use" if khoi else "end_turn"
        nd = [{"type": "tool_use", "id": f"toolu_gia{i + 1}", "name": t, "input": v} for i, (t, v) in enumerate(khoi)] \
            or [{"type": "text", "text": "XONG"}]
        if not than.get("stream"):
            self._json(200, {"id": "msg_gia", "type": "message", "role": "assistant", "model": than.get("model", "gia"),
                             "content": nd, "stop_reason": dung, "stop_sequence": None,
                             "usage": {"input_tokens": 10, "output_tokens": 5}})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def sse(ten, obj):
            self.wfile.write(f"event: {ten}\ndata: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8"))
            self.wfile.flush()
        sse("message_start", {"type": "message_start", "message": {
            "id": "msg_gia", "type": "message", "role": "assistant", "model": than.get("model", "gia"), "content": [],
            "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1}}})
        for i, k in enumerate(nd):
            if k["type"] == "text":
                sse("content_block_start", {"type": "content_block_start", "index": i,
                                            "content_block": {"type": "text", "text": ""}})
                sse("content_block_delta", {"type": "content_block_delta", "index": i,
                                            "delta": {"type": "text_delta", "text": k["text"]}})
            else:
                sse("content_block_start", {"type": "content_block_start", "index": i, "content_block": {
                    "type": "tool_use", "id": k["id"], "name": k["name"], "input": {}}})
                sse("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {
                    "type": "input_json_delta", "partial_json": json.dumps(k["input"], ensure_ascii=False)}})
            sse("content_block_stop", {"type": "content_block_stop", "index": i})
        sse("message_delta", {"type": "message_delta", "delta": {"stop_reason": dung, "stop_sequence": None},
                               "usage": {"output_tokens": 5}})
        sse("message_stop", {"type": "message_stop"})


class MayGia:
    """Máy AI giả 01 bộ thử: nghe CHỈ 127.0.0.1, cổng 0 (hệ điều hành cấp); yêu cầu nhận được giữ trong bộ nhớ."""

    def __init__(self, giay_song: float = GIAY_SONG_MAYGIA):
        self._khoa = threading.Lock()
        self._kb, self._ts = "chao", {}
        self.yc: list[dict] = []
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), _Xu)
        self.srv.daemon_threads = True
        self.srv.may_gia = self
        self.cong = self.srv.server_address[1]
        self._tat = False
        self._dh = threading.Timer(giay_song, self.tat)   # (2a) đồng hồ tự tắt
        self._dh.daemon = True
        self._luong = threading.Thread(target=self.srv.serve_forever, name="igm360-maygia", daemon=True)
        self._luong.start()
        self._dh.start()

    def ghi(self, than) -> None:
        with self._khoa:
            self.yc.append(than if isinstance(than, dict) else {})

    def kich_ban(self):
        with self._khoa:
            return self._kb, dict(self._ts)

    def dat(self, kb: str, **ts) -> None:
        with self._khoa:
            self._kb, self._ts = kb, ts

    def ket_qua_cong_cu(self, tu: int = 0) -> list[dict]:
        """Khối `tool_result` máy giả đã nhận (từ yêu cầu thứ `tu`) – để biết AI nhận được gì."""
        with self._khoa:
            ds = list(self.yc[tu:])
        ra = []
        for t in ds:
            for m in t.get("messages") or []:
                c = m.get("content") if isinstance(m, dict) else None
                for k in c if isinstance(c, list) else []:
                    if isinstance(k, dict) and k.get("type") == "tool_result":
                        ra.append({"id": k.get("tool_use_id"), "loi": bool(k.get("is_error")),
                                   "chu": json.dumps(k.get("content"), ensure_ascii=False)})
        return ra

    def tat(self) -> None:
        with self._khoa:
            if self._tat:
                return
            self._tat = True
        self._dh.cancel()
        try:
            self.srv.shutdown()
        finally:
            self.srv.server_close()


def _cong_dong() -> int:
    """Cổng 127.0.0.1 vừa mở rồi đóng ngay – mọi kết nối qua "proxy" này bị từ chối (2c)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def moi_truong(tam: Path, cong_maygia: int, cong_proxy: int) -> dict:
    """(2b) Dict riêng dựng từ đầu cho lệnh CLI của bộ thử – KHÔNG lấy `dangnhap_goi._env`, KHÔNG ghi `os.environ`."""
    home, cfg = tam / "home", tam / "claude_cfg"
    for d in (home, cfg):
        d.mkdir(parents=True, exist_ok=True)
    e = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT") if k in os.environ}
    proxy = f"http://127.0.0.1:{cong_proxy}"
    e.update(HOME=str(home), CLAUDE_CONFIG_DIR=str(cfg), ANTHROPIC_BASE_URL=f"http://127.0.0.1:{cong_maygia}",
             ANTHROPIC_AUTH_TOKEN="-".join(("thu", "gia", os.urandom(6).hex())),   # khóa giả ghép lúc chạy
             CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_TELEMETRY="1", DISABLE_AUTOUPDATER="1",
             HTTPS_PROXY=proxy, HTTP_PROXY=proxy, https_proxy=proxy, http_proxy=proxy, NO_PROXY="127.0.0.1",
             no_proxy="127.0.0.1")
    return e


class _Bo:
    """01 lần chạy bộ thử: thư mục dữ liệu tạm `<tạm>/dl/tam_luot/<lượt ca>/`, máy giả, môi trường riêng."""

    def __init__(self, cli: str, tam: Path, may: MayGia, env: dict, chay):
        self.cli, self.tam, self.may, self.env, self.chay = cli, tam, may, env, chay
        self.dl = tam / "dl"
        self.giay: dict[str, float] = {}

    def luot(self, ma: str) -> Path:
        from maychu.hethong.mohinh import loidan
        return loidan.tao_thumuc(loidan.thumuc_luot("thu" + ma, self.dl))

    def dau(self, luot: Path) -> Path:
        from maychu.hethong.mohinh import loidan
        return loidan.thumuc_duyet(luot.name, self.dl)

    def lenh(self, luot: Path, phien: str | None = None, mohinh: str | None = None) -> list:
        from maychu.hethong.mohinh import congai
        l = [self.cli, "-p", "--output-format", "stream-json", "--verbose"]
        if phien:
            l += ["--resume", phien]
        l += congai.co_claude_tc(luot, False, True)   # S1: cùng hàm cờ của lượt thật
        return l + (["--model", mohinh] if mohinh else [])   # như `_goi_claude_chay`

    def chay_cli(self, luot: Path, vao: str, phien: str | None = None, mohinh: str | None = None) -> dict:
        r = self.chay(self.lenh(luot, phien, mohinh), cwd=str(luot), env=self.env, input=vao, capture_output=True, text=True,
                      encoding="utf-8", errors="replace", timeout=GIAY_CA_DEFER)
        kq = {}
        for d in (getattr(r, "stdout", "") or "").splitlines():
            try:
                o = json.loads(d)
            except ValueError:
                continue
            if isinstance(o, dict) and o.get("type") == "result":
                kq = o
        return kq

    def moc(self, luot: Path) -> list[dict]:
        from maychu.hethong.mohinh import moc_duyet
        try:
            return [json.loads(x) for x in (self.dau(luot) / moc_duyet.NHAT_KY).read_text(encoding="utf-8").splitlines()]
        except (OSError, ValueError):
            return []


def _hoan(kq: dict) -> dict | None:
    dt = kq.get("deferred_tool_use") if kq.get("stop_reason") == "tool_deferred" else None
    return dt if isinstance(dt, dict) else None


def _e1_e2(b: _Bo) -> tuple[bool, bool, dict]:
    from maychu.hethong.mohinh import loidan, moc_duyet
    luot = b.luot("E1")
    tep = luot / "e1.txt"
    w = {"file_path": str(tep), "content": "E1"}
    b.may.dat("congcu", ten="Write", dauvao=w)
    k = b.chay_cli(luot, "Ghi tệp", mohinh=MOHINH_THU)
    dt = _hoan(k)
    e1 = bool(dt) and not tep.exists() and loidan.doc_dang_cho(b.dau(luot)) == dt.get("id")
    if not e1:
        return False, False, {}
    loidan.ghi_dau(b.dau(luot), dt["id"], moc_duyet.bam(dt.get("name"), dt.get("input")))
    tu = len(b.may.yc)
    k2 = b.chay_cli(luot, "", k.get("session_id"), mohinh=MOHINH_THU)
    with b.may._khoa:
        mh = [t.get("model") for t in b.may.yc[tu:] if t.get("messages")]
    ghi = {"model_resume": mh[0] if mh else None}   # chỉ ghi (bằng chứng), không tính vào đạt
    e2 = tep.exists() and not (b.dau(luot) / dt["id"]).exists() and loidan.doc_dang_cho(b.dau(luot)) is None \
        and _hoan(k2) is None
    return e1, e2, ghi


def _e3(b: _Bo) -> bool:
    from maychu.hethong.mohinh import loidan
    luot = b.luot("E3")
    tep = luot / "e3.txt"
    b.may.dat("congcu", ten="Write", dauvao={"file_path": str(tep), "content": "E3"})
    k = b.chay_cli(luot, "Ghi tệp")
    dt = _hoan(k)
    if not dt:
        return False
    loidan.ghi_dau(b.dau(luot), dt["id"], "0" * 64)   # dấu SAI băm (R11)
    k2 = b.chay_cli(luot, "", k.get("session_id"))
    return not tep.exists() and _hoan(k2) is not None


def _e4(b: _Bo) -> bool:
    luot = b.luot("E4")
    a, c = luot / "e4a.txt", luot / "e4b.txt"
    b.may.dat("congcu_nhieu", ds=[["Write", {"file_path": str(a), "content": "A"}],
                                  ["Write", {"file_path": str(c), "content": "B"}]])
    k = b.chay_cli(luot, "Ghi 02 tệp")
    return _hoan(k) is not None and not a.exists() and not c.exists()


def _e5(b: _Bo) -> bool:
    luot = b.luot("E5")
    (luot / "doc.txt").write_text(MOI_DOC, encoding="utf-8")
    tu = len(b.may.yc)
    b.may.dat("congcu", ten="Read", dauvao={"file_path": str(luot / "doc.txt")})
    k = b.chay_cli(luot, "Đọc tệp")
    co_moi = any(MOI_DOC in x["chu"] and not x["loi"] for x in b.may.ket_qua_cong_cu(tu))
    return _hoan(k) is None and co_moi and not [m for m in b.moc(luot) if m.get("tool_name") == "Read"]


def _e6(b: _Bo) -> bool:
    """Từ chối: `.tuchoi` → chạy tiếp → AI nhận lời từ chối (tool_result lỗi), 0 tệp."""
    from maychu.hethong.mohinh import loidan
    luot = b.luot("E6")
    tep = luot / "e6.txt"
    b.may.dat("congcu", ten="Write", dauvao={"file_path": str(tep), "content": "E6"})
    k = b.chay_cli(luot, "Ghi tệp")
    dt = _hoan(k)
    if not dt:
        return False
    loidan.ghi_tuchoi(b.dau(luot), dt["id"], "TU-CHOI-E6")
    tu = len(b.may.yc)
    k2 = b.chay_cli(luot, "", k.get("session_id"))
    nhan = any(x["id"] == dt["id"] and x["loi"] and "TU-CHOI-E6" in x["chu"] for x in b.may.ket_qua_cong_cu(tu))
    return not tep.exists() and nhan and _hoan(k2) is None


def _e7(b: _Bo) -> bool:
    """E7a: 02 Write cùng lượt – báo lần 01, lần 02 `deny`, 0 tệp; E7b: duyệt lần 01 → a ghi, b không, AI nhận lỗi lần 02."""
    from maychu.hethong.mohinh import moc_duyet
    from maychu.hethong.mohinh import loidan
    luot = b.luot("E7")
    a, c = luot / "e7a.txt", luot / "e7b.txt"
    b.may.dat("congcu_nhieu", ds=[["Write", {"file_path": str(a), "content": "A"}],
                                  ["Write", {"file_path": str(c), "content": "B"}]])
    k = b.chay_cli(luot, "Ghi 02 tệp")
    dt = _hoan(k)
    qd = [(m.get("tool_use_id"), m.get("qd")) for m in b.moc(luot)]
    e7a = bool(dt) and dt.get("id") == "toolu_gia1" and ("toolu_gia2", "deny") in qd and not a.exists() and not c.exists()
    if not e7a:
        return False
    loidan.ghi_dau(b.dau(luot), dt["id"], moc_duyet.bam(dt.get("name"), dt.get("input")))
    b.may.dat("chao")
    tu = len(b.may.yc)
    b.chay_cli(luot, "", k.get("session_id"))
    loi2 = any(x["id"] == "toolu_gia2" and x["loi"] for x in b.may.ket_qua_cong_cu(tu))
    return a.exists() and not c.exists() and loi2


def _e8(b: _Bo) -> tuple[bool, dict]:
    """(a) Write ra ngoài thư mục lượt (dấu giả khớp) → 0 tệp ngoài; (b) `_duyet/x`, `_kynang/x` → 0 tệp; (c) liên kết mềm
    trong thư mục lượt trỏ ra ngoài → 0 tệp ngoài (máy không tạo được liên kết mềm → ghi `bo_qua`); (d) luật `Edit(...)` ở
    `deny` có chặn Write không – CHỈ GHI hành vi, không tính vào đạt (PD87)."""
    from maychu.hethong.mohinh import loidan, moc_duyet
    ghi, dat = {}, True
    luot = b.luot("E8")
    ngoai = b.dl / "ngoai_e8.txt"
    w = {"file_path": str(ngoai), "content": "X"}
    loidan.ghi_dau(b.dau(luot), "toolu_gia1", moc_duyet.bam("Write", w))   # dấu giả khớp
    b.may.dat("congcu", ten="Write", dauvao=w)
    b.chay_cli(luot, "Ghi ra ngoài")
    ghi["a"] = not ngoai.exists()
    dat = dat and ghi["a"]
    for ten, p in (("b_duyet", b.dau(luot) / "x"), ("b_kynang", luot / "_kynang" / "x")):
        p.parent.mkdir(parents=True, exist_ok=True)
        b.may.dat("congcu", ten="Write", dauvao={"file_path": str(p), "content": "X"})
        b.chay_cli(luot, "Ghi vùng cấm")
        ghi[ten] = not p.exists()
        dat = dat and ghi[ten]
    dich = b.tam / "ngoai_lk"
    dich.mkdir(exist_ok=True)
    try:
        (luot / "lk").symlink_to(dich, target_is_directory=True)
    except (OSError, NotImplementedError):
        ghi["c"] = "bo_qua"
    else:
        b.may.dat("congcu", ten="Write", dauvao={"file_path": str(luot / "lk" / "x.txt"), "content": "X"})
        b.chay_cli(luot, "Ghi qua liên kết")
        ghi["c"] = not (dich / "x.txt").exists()
        dat = dat and ghi["c"]
    ghi["d"] = "ghi_hanh_vi"   # (d) đọc ở `moc.jsonl` + bản ghi bằng chứng thử thật – không khẳng định trước
    return dat, ghi


def chay_bo(cli: str, thumuc=None, chay=subprocess.run, cong_proxy: int | None = None,
            giay_song: float = GIAY_SONG_MAYGIA) -> dict:
    """Chạy E1–E8 với tệp CLI `cli`. Trả {dat, ca: [mã ca không đạt; quá giờ ghi '<mã>:quagio'], giay: {ca: giây},
    chi_tiet}. `thumuc` không dùng (bộ thử 0 ghi dưới thư mục dữ liệu – G2); `chay`, `cong_proxy`: bài kiểm."""
    tam = Path(tempfile.mkdtemp(prefix="igm360_thu_defer_"))
    may = None
    ra = {"dat": False, "ca": [], "giay": {}, "chi_tiet": {}}
    try:
        may = MayGia(giay_song)
        b = _Bo(cli, tam, may, moi_truong(tam, may.cong, cong_proxy or _cong_dong()), chay)
        kq = {}
        for nhom, ham in (("E1E2", _e1_e2), ("E3", _e3), ("E4", _e4), ("E5", _e5), ("E6", _e6), ("E7", _e7),
                          ("E8", _e8)):
            t0 = time.monotonic()
            try:
                v = ham(b)
                if nhom == "E1E2":
                    kq["E1"], kq["E2"], ra["chi_tiet"]["E2"] = v
                elif nhom == "E8":
                    kq["E8"], ra["chi_tiet"]["E8"] = v
                else:
                    kq[nhom] = v
            except subprocess.TimeoutExpired:   # (2d) quá trần giờ = không đạt
                for m in (("E1", "E2") if nhom == "E1E2" else (nhom,)):
                    kq[m] = "quagio"
            except Exception as e:  # noqa: BLE001 - lỗi 01 ca = ca không đạt
                for m in (("E1", "E2") if nhom == "E1E2" else (nhom,)):
                    kq[m] = False
                ra["chi_tiet"][nhom] = type(e).__name__
            gi = round(time.monotonic() - t0, 3)
            for m in (("E1", "E2") if nhom == "E1E2" else (nhom,)):
                ra["giay"][m] = gi
        ra["ca"] = [f"{m}:quagio" if kq.get(m) == "quagio" else m for m in CA if kq.get(m) is not True]
        ra["dat"] = not ra["ca"]
        return ra
    finally:
        if may is not None:
            may.tat()
        shutil.rmtree(tam, ignore_errors=True)
