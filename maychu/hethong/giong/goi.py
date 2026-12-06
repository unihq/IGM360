"""0.11.0 T10-11a – gọi giọng (ChatGPT Live) phía máy chủ: 01 tiến trình `codex app-server` sống lâu cho mỗi nguồn AI + trạng
thái "đã bật được chưa" (QĐ446, QĐ449, QĐ693 (2), QĐ703 (a); hợp đồng 02 đầu QĐ738 (1); CDA A1–A14;
CPO T1011a-LYDO 07/12/2026: bản Codex tối thiểu 0.172.0; CPO T1011a-CHUTAT, T1011a-CHUTAT-2 07/12/2026: ly_do
`het_luot`, `chu_tat`, thông số P01 `goi_giong_live`, bỏ `chi_chu`).

Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): khuôn 01
tiến trình app-server sống lâu nói JSON từng dòng qua stdin / stdout, luồng nền đọc stdout chia trả lời theo `id`, thông
báo theo `threadId`, mọi yêu cầu app-server gửi lên bị từ chối ngay; 01 tiến trình cho mỗi tài khoản ChatGPT (mỗi
CODEX_HOME); tiến trình chết thì lần sau mở lại; so số bản Codex tối thiểu. Viết lại theo khuôn IGM360:

- Môi trường tiến trình = `dangnhap_goi._env("chatgpt", tk)` (danh sách trắng QĐ374 (b)); CODEX_HOME theo đúng nguồn
  (QĐ703 (a)); mã IGM360 không đọc tệp đăng nhập của Codex – app-server tự lo đăng nhập (QĐ446).
- Chạy trong nhóm tiến trình riêng, thư mục làm việc tạm; dừng bằng `congai.dung_nhom` (cả nhóm); stderr bỏ đi, nhật ký
  chỉ ghi tên lỗi (không SDP, không lời thoại, không biến môi trường – CDA A12).
- Không truyền cờ `features.realtime_conversation`: ở rust-v0.172.0 cờ đã luôn bật. Lệnh mang `CODEX_TAT_LENH`
  như mọi app-server khác (QĐ374).
- `initialize` bật `capabilities.experimentalApi` (phương thức `thread/realtime/*` gắn thử nghiệm ở rust-v0.172.0).
- 01 khóa cho mỗi nguồn: 02 lời gọi cùng lúc chỉ mở 01 tiến trình (CDA A11); máy chủ dừng → `dung_het` (khoidong.vongdoi).
- `trang_thai` chỉ đọc G06 + bản Codex đã ghi, KHÔNG mở app-server (CDA – ngoài QĐ, không chặn).
- Bắt tay SDP, H12, lời nói → H08: T10-11b. Tua lại / xóa hẳn: T10-11c.
"""
import json
import logging
import os
import queue
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from maychu.dulieu import ketnoi

GIAY_KHOI_DAU = 20          # initialize (mã gốc chờ 20 giây)
TOI_THIEU = (0, 172, 0)     # CPO T1011a-LYDO (2): bản duy nhất đã đối chiếu `thread/realtime/*`
LY_DO = ("chua_dang_nhap", "nguon_khong_ho_tro", "chu_tat", "codex_cu", "het_luot")   # hợp đồng 02 đầu + CPO T1011a-CHUTAT-2
TEN_P01 = "goi_giong_live"   # CPO T1011a-CHUTAT: công tắc Chủ cho AI dùng chung (QĐ693 (2), QĐ776); bat / tat
MAC_DINH_P01 = "bat"         # QĐ776 "Live bật mặc định"; chưa có dòng, đọc lỗi, giá trị lạ → bat
MA_TU_CHOI = {"code": -32601, "message": "IGM360 không cấp quyền"}   # như lượt trò chuyện (congai `tu_choi`)
_log = logging.getLogger(__name__)


class LoiMay(RuntimeError):
    """app-server không chạy / không trả lời / trả lỗi. `ma` là tên lỗi ngắn (không chứa chữ của app-server)."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma = ma


def _lenh(cli: str) -> list:
    """QĐ374 (mohinh/AGENTS.md): app-server luôn mang `CODEX_TAT_LENH` (tắt công cụ lệnh máy, đọc ảnh), đặt sau lệnh con."""
    from maychu.hethong.mohinh import congai
    return [cli, "app-server", *congai.CODEX_TAT_LENH]


class MayAS:
    """01 tiến trình `codex app-server` sống lâu của 01 nguồn (tài khoản ChatGPT `tk`)."""

    def __init__(self, tk: int, cli: str):
        self.tk, self.cli = tk, cli
        self.pr = None
        self.tm = None
        self.da_khoi = False
        self._khoa = threading.Lock()
        self._so = 0
        self._cho: dict = {}      # id → [Event, tin trả lời | None]
        self._nghe: dict = {}     # threadId → queue.Queue (T10-11b)
        self._chet = False

    @property
    def song(self) -> bool:
        return self.pr is not None and not self._chet and self.pr.poll() is None

    def khoi_dong(self) -> None:
        from maychu.hethong.mohinh import dangnhap_goi as dg
        self.tm = tempfile.mkdtemp(prefix="igm360_goi_")
        try:
            self.pr = subprocess.Popen(_lenh(self.cli), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", bufsize=1,
                                       env=dg._env("chatgpt", self.tk), cwd=self.tm, start_new_session=os.name != "nt")
        except OSError:
            raise LoiMay("khong_chay") from None
        threading.Thread(target=self._doc, args=(self.pr,), daemon=True, name="igm360-goi-as").start()
        self.hoi("initialize", {"clientInfo": {"name": "igm360", "version": "1"}, "capabilities": {"experimentalApi": True}},
                 GIAY_KHOI_DAU)
        self._ghi({"method": "initialized", "params": {}})
        self.da_khoi = True

    def dong(self) -> None:
        pr, self._chet = self.pr, True
        if pr is not None:
            try:
                from maychu.hethong.mohinh import congai
                congai.dung_nhom(pr)
            except Exception as e:  # noqa: BLE001 – dừng lỗi không chặn tắt máy chủ
                _log.warning("goi_giong dung loai=%s", type(e).__name__)
            for o in (pr.stdin, pr.stdout):
                try:
                    o.close()
                except (OSError, ValueError, AttributeError):
                    pass
        if self.tm:
            shutil.rmtree(self.tm, ignore_errors=True)

    def _ghi(self, tin: dict) -> None:
        dong = json.dumps(tin, ensure_ascii=False) + "\n"
        with self._khoa:
            if not self.song:
                raise LoiMay("da_thoat")
            try:
                self.pr.stdin.write(dong)
                self.pr.stdin.flush()
            except (OSError, ValueError):
                self._chet = True
                raise LoiMay("da_thoat") from None

    def hoi(self, phuongthuc: str, thamso: dict, giay: float) -> dict:
        """01 yêu cầu JSON-RPC, chờ trả lời đúng `id` tối đa `giay` giây."""
        with self._khoa:
            self._so += 1
            ma = self._so
            cho = self._cho[ma] = [threading.Event(), None]
        try:
            self._ghi({"method": phuongthuc, "id": ma, "params": thamso})
            if not cho[0].wait(giay):
                raise LoiMay("khong_tra_loi")
        finally:
            with self._khoa:
                self._cho.pop(ma, None)
        tin = cho[1]
        if tin is None:
            raise LoiMay("da_thoat")
        if tin.get("error"):
            raise LoiMay("tra_loi_loi")
        return tin.get("result") or {}

    def theo_doi(self, luong: str) -> "queue.Queue":
        """Hàng nhận mọi thông báo có `params.threadId == luong` (và `_thoat` khi tiến trình chết)."""
        q: "queue.Queue" = queue.Queue()
        with self._khoa:
            self._nghe[str(luong)] = q
        return q

    def bo_theo_doi(self, luong: str) -> None:
        with self._khoa:
            self._nghe.pop(str(luong), None)

    def _doc(self, pr) -> None:
        try:
            for dong in iter(pr.stdout.readline, ""):
                try:
                    tin = json.loads(dong)
                except ValueError:
                    continue
                if not isinstance(tin, dict):
                    continue
                if "id" in tin and "method" not in tin:   # trả lời
                    with self._khoa:
                        cho = self._cho.get(tin["id"])
                    if cho:
                        cho[1] = tin
                        cho[0].set()
                    continue
                if "id" in tin:   # yêu cầu từ app-server (duyệt lệnh, duyệt tệp, gọi công cụ…): luôn từ chối (QĐ446, CDA A7)
                    try:
                        self._ghi({"id": tin["id"], "error": dict(MA_TU_CHOI)})
                    except LoiMay:
                        pass
                    continue
                luong = str((tin.get("params") or {}).get("threadId") or "")
                with self._khoa:
                    q = self._nghe.get(luong)
                if q is not None:
                    q.put(tin)
        except (OSError, ValueError) as e:
            _log.warning("goi_giong doc loai=%s", type(e).__name__)
        finally:
            if pr is self.pr:
                self._chet = True
            with self._khoa:
                cho_ds, nghe_ds = list(self._cho.values()), list(self._nghe.values())
            for cho in cho_ds:
                cho[0].set()
            for q in nghe_ds:
                q.put({"method": "_thoat", "params": {}})


_MAY: dict = {}          # tk → MayAS
_KHOA_TK: dict = {}      # tk → threading.Lock (01 tiến trình / nguồn)
_KHOA = threading.Lock()


def lay_may(tk: int) -> MayAS:
    """app-server đang sống của nguồn `tk`, hoặc mở mới khi chưa có / đã chết (dọn tiến trình cũ trước)."""
    from maychu.hethong.mohinh import dangnhap_goi as dg
    with _KHOA:
        khoa = _KHOA_TK.setdefault(tk, threading.Lock())
    with khoa:
        m = _MAY.get(tk)
        if m is not None and m.song and m.da_khoi:
            return m
        if m is not None:
            m.dong()
            _MAY.pop(tk, None)
        m = MayAS(tk, dg._cli("chatgpt"))
        try:
            m.khoi_dong()
        except Exception as e:
            m.dong()
            _log.warning("goi_giong khoi_dong nguon=chatgpt_%02d loai=%s", tk, getattr(e, "ma", type(e).__name__))
            raise
        _MAY[tk] = m
        return m


def dung_het() -> None:
    """Máy chủ dừng (khoidong.vongdoi): dừng mọi app-server (cả nhóm tiến trình)."""
    with _KHOA:
        ds = list(_MAY.values())
        _MAY.clear()
    for m in ds:
        m.dong()


_COT_G06 = ("id", "dungchung", "tyle_5gio", "tyle_tuan", "datlai_5gio_luc", "datlai_tuan_luc", "do_luc")


def _nguon(thumuc: Path | None = None) -> tuple:
    """(tk, dungchung, het) của nguồn gọi giọng: tài khoản gói ChatGPT đã đăng nhập theo đúng thứ tự chọn tài khoản kiểm
    bản (`nangcli.tk_da_noi` = `_tk_kiem`, CDA A9), không ghim tài khoản 01. Tài khoản đang hết hạn mức (cùng 01 chỗ quyết
    với lượt trò chuyện: `congai.het_tai_khoan`, `_het_luc_dat_lai`) thì chuyển sang tài khoản kế tiếp như mã gốc; mọi
    tài khoản đã đăng nhập đều hết → tài khoản đầu, het = True (QĐ776 "hết lượt gói"). Tài khoản 01 chưa có dòng G06 (đăng
    nhập lúc cài máy) / dòng chưa ghi `dungchung` → 1 (mọi tài khoản gói trước A' là của Chủ, QĐ693)."""
    from maychu.hethong.mohinh import congai, dangnhap_goi as dg, nangcli
    dau = None
    for tk in nangcli.tk_da_noi("chatgpt", thumuc, bo_nho=False):
        cn = ketnoi.mo("Viecnen", thumuc)
        try:
            r = cn.execute(f"SELECT {', '.join(_COT_G06)} FROM nguon_ai WHERE ma = ?", (dg.ma_nguon("chatgpt", tk),)).fetchone()
        finally:
            cn.close()
        d = dict(zip(_COT_G06, r)) if r else None
        dungchung = 1 if d is None or d["dungchung"] is None else int(d["dungchung"])
        if d is None or not (congai.het_tai_khoan(d["id"]) or congai._het_luc_dat_lai(d)):
            return tk, dungchung, False
        dau = dau or (tk, dungchung, True)
    return dau or (None, None, False)


def live_bat(thumuc: Path | None = None) -> bool:
    """Công tắc P01 `goi_giong_live` (T10-11a chỉ đọc; đường đổi ở T10-12). Chỉ "tat" mới là tắt."""
    from maychu.hethong.caidat import thongso
    try:
        gt = thongso.doc_mot(TEN_P01, MAC_DINH_P01, thumuc)
    except Exception:  # noqa: BLE001 - đọc lỗi giữ mặc định bật (QĐ776)
        return True
    return gt != "tat"


def trang_thai(p: dict | None, thumuc: Path | None = None) -> dict:
    """GET /api/giong/goi/trangthai: {duoc_bat, nguon, ly_do} – đúng 03 khóa. Máy chủ tự tính từ phiên đăng nhập + G06 +
    bản Codex + công tắc P01, không nhận cờ từ trình duyệt (QĐ703 (a), QĐ693 (2)). Không mở app-server. Nguồn dùng chung:
    Chủ bật tính năng cho cả nguồn (QĐ693 nguyên văn "để tk chủ bật tính năng là đúng"), công tắc tắt thì mọi người – kể cả
    Chủ – không bật được (QĐ776 "Chủ vẫn tắt được cho AI dùng chung"; CPO T1011a-CHUTAT-2, bỏ `chi_chu`). `p` chỉ để
    đường gọi qua `can_dang_nhap`."""
    from maychu.hethong.mohinh import nangcli

    def khong(ly_do):
        return {"duoc_bat": False, "nguon": None, "ly_do": ly_do}

    tk, dungchung, het = _nguon(thumuc)
    if tk is None:
        return khong("chua_dang_nhap")
    if dungchung != 1:   # QĐ703 (a): GĐ 1 nhánh dùng riêng trả "không"
        return khong("nguon_khong_ho_tro")
    if not live_bat(thumuc):   # QĐ776; CPO T1011a-CHUTAT-2: Chủ đã tắt cho nguồn dùng chung
        return khong("chu_tat")
    if nangcli._khoa_so(nangcli.ban_cli("chatgpt", thumuc)[0]) < TOI_THIEU:   # so theo số (CDA A9)
        return khong("codex_cu")
    if het:   # QĐ776: hết lượt gói ở mọi tài khoản ChatGPT đã đăng nhập
        return khong("het_luot")
    return {"duoc_bat": True, "nguon": f"chatgpt_{tk:02d}", "ly_do": None}
