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
- Bắt tay SDP, H12, lời nói → H08: T10-11b (0.11.1, phần cuối tệp). Tua lại / xóa hẳn: T10-11c.
"""
import json
import logging
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from maychu.dulieu import ketnoi, maso, muigio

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


def dong_may(tk: int, chi=None) -> bool:
    """0.11.2 T11-06 (CPO LIVE-401): đóng app-server Live của nguồn `tk` (lần gọi sau mở mới, đọc lại đăng nhập). `chi` = MayAS
    cụ thể: chỉ đóng khi nó còn là tiến trình đang dùng của nguồn (luồng khác đã mở lại thì thôi). Cuộc khác đang chạy trên
    tiến trình này kết thúc 'loi' như khi app-server chết. Trả True khi đã đóng."""
    with _KHOA:
        khoa = _KHOA_TK.setdefault(tk, threading.Lock())
    with khoa:
        m = _MAY.get(tk)
        if m is None or (chi is not None and m is not chi):
            return False
        _MAY.pop(tk, None)
    m.dong()
    return True


def dung_het() -> None:
    """Máy chủ dừng (khoidong.vongdoi): dừng mọi app-server (cả nhóm tiến trình). 0.11.1 T10-11b: kết thúc cuộc đang gọi
    trước (H12 'loi', bộ đệm AI vẫn ghi)."""
    ket_het()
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
    """GET /api/giong/goi/trangthai: {duoc_bat, nguon, ly_do, bao} – đúng 04 khóa. Máy chủ tự tính từ phiên đăng nhập + G06 +
    bản Codex + công tắc P01, không nhận cờ từ trình duyệt (QĐ703 (a), QĐ693 (2)). Không mở app-server. Nguồn dùng chung:
    Chủ bật tính năng cho cả nguồn (QĐ693 nguyên văn "để tk chủ bật tính năng là đúng"), công tắc tắt thì mọi người – kể cả
    Chủ – không bật được (QĐ776 "Chủ vẫn tắt được cho AI dùng chung"; CPO T1011a-CHUTAT-2, bỏ `chi_chu`). `p` chỉ để
    đường gọi qua `can_dang_nhap` và lấy người của phiên cho khóa `bao` (T10-12b, QĐ703 (a): câu báo gửi giọng ra nước
    ngoài chỉ hiện cho người chưa có dòng F04 bắt đầu cuộc gọi giọng)."""
    from maychu.hethong.mohinh import nangcli

    bao = can_bao((p or {}).get("nguoidung_id"), thumuc)

    def khong(ly_do):
        return {"duoc_bat": False, "nguon": None, "ly_do": ly_do, "bao": bao}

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
    return {"duoc_bat": True, "nguon": f"chatgpt_{tk:02d}", "ly_do": None, "bao": bao}


# T10-12b – khóa `bao` (QĐ703 (a) "câu báo gửi giọng ra nước ngoài hiện cho người chưa có dòng F04 bật giọng"; CPO
# TRA-HOI-T1012b-BAO chọn A; CDA phiếu 23 mục 136 K1–K9). Chỉ đọc (SELECT), lọc theo người của phiên. F04 không có chỉ mục
# ngoài khóa chính (không thêm – đổi lược đồ, K5) → nhớ "đã có" trong bộ nhớ khi lần đọc thấy CÓ dòng; chưa có thì đọc lại
# mỗi lần (người đó có thể vừa gọi xong). Đọc lỗi → vẫn hiện câu báo (K4, QĐ446).
F04_BAT_DAU = "bắt đầu cuộc gọi giọng%"
_DA_CO_DONG: set = set()   # {(thư mục dữ liệu, nguoi_id)} đã có dòng F04 bắt đầu cuộc gọi giọng
_KHOA_DA_CO = threading.Lock()


def can_bao(nguoi: str | None, thumuc: Path | None = None) -> bool:
    """True = người này chưa có dòng F04 bắt đầu cuộc gọi giọng → trang hiện câu báo trước khi gọi."""
    if not nguoi:
        return True
    khoa = (str(thumuc), str(nguoi))
    with _KHOA_DA_CO:
        if khoa in _DA_CO_DONG:
            return False
    try:
        cn = ketnoi.mo("Nhatky", thumuc)
        try:
            co = cn.execute("SELECT 1 FROM nhatky_thaotac WHERE nguoi_id = ? AND congcu = 'giong' AND lenhcon = 'goi'"
                            " AND thamso_tomtat LIKE ? LIMIT 1", (str(nguoi), F04_BAT_DAU)).fetchone() is not None
        finally:
            cn.close()
    except Exception as e:  # noqa: BLE001 - K4: đọc lỗi → vẫn hiện câu báo
        _log.warning("goi_giong bao loai=%s", type(e).__name__)
        return True
    if co:
        with _KHOA_DA_CO:
            _DA_CO_DONG.add(khoa)
    return not co


# ---------------- 0.11.1 T10-11b – bắt tay SDP, H12, lời nói → H08, luồng sự kiện ----------------
# Căn cứ: QĐ446, QĐ449, QĐ703 (a), QĐ786; hợp đồng 02 đầu Dauvao_Cum10_CTO mục 2.3 (QĐ738 (1)); CDA phiếu 23 mục 84 (3), 84.3,
# 133.5 B10, B11; CPO TRA-HOI-T1011b (07/12/2026): đường SSE /sukien, mã lỗi khuôn {"detail", "ma"}, H07 tạo ở câu nói đầu.
# Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/voice_live.py,
# server/main.py – tham số `thread/start` (ephemeral, sandbox read-only, approvalPolicy never, thư mục tạm), tham số `thread/realtime/start` v3 WebRTC,
# lịch sử cuộc làm `initialItems` (12 tin, 8.000 ký tự), chờ SDP 25 giây, nhận biết lỗi hết hạn mức, chữ người dùng chỉ chốt
# khi có `transcript/done`, bộ đệm đoạn cuối của AI. Viết lại theo khuôn IGM360: HTTP POST thay WebSocket (CPO QĐ723), máy chủ
# ghi H08 / H12 / F04, sự kiện cho trang theo khuôn luồng sự kiện lượt (`luot.Luot.phat` / `doi`); không giao việc cho bộ não
# trong cuộc gọi (không bật cờ giao việc của app-server, không công cụ), không lưu tiếng (QĐ449).
GIAY_LUONG = 40         # thread/start (mã gốc 40 giây)
GIAY_BAT_DAU = 30       # thread/realtime/start (mã gốc 30 giây)
GIAY_SDP = 25           # hợp đồng 2.3: chờ SDP trả lời tối đa 25 giây → 504 het_gio
GIAY_DUNG = 5           # thread/realtime/stop khi gác
GIU_XONG_GIAY = 120     # cuộc đã xong giữ trong bộ nhớ để trang nối lại luồng sự kiện (như lượt)
TRAN_SDP = 64 * 1024    # SDP offer của trình duyệt chỉ vài KB
TRAN_THAN = TRAN_SDP + 1024
LS_TIN, LS_CHU, LS_MOT = 12, 8000, 2000   # lịch sử cuộc gửi kèm (mã gốc HISTORY_ITEMS, HISTORY_CHARS, 2.000 / tin)
KENH = "goi_giong"      # H08.kenh_nguon (CDA 84 (3); cột chữ có sẵn, 0 đổi lược đồ)
NCC = "chatgpt_{:02d}"  # H12.nhacungcap = mã nguồn (QĐ703 (a))
# Lời dặn cho mô hình giọng (không phải chữ giao diện); trong cuộc gọi chưa có công cụ tra dữ liệu.
LOI_DAN = ("Bạn là trợ lý AI của phần mềm IGM360, đang nói chuyện với người dùng qua cuộc gọi bằng giọng nói. Nói tiếng Việt "
           "tự nhiên, ngắn 01 đến 02 câu. Xưng hô đúng theo cách người dùng đang xưng, không tự đổi. Chuyện trò, giải thích "
           "kiến thức chung thì trả lời thẳng. Câu cần số liệu thật của doanh nghiệp hay thao tác trong phần mềm thì KHÔNG đoán: "
           "nói ngắn là trong cuộc gọi chưa tra được, mời người dùng hỏi ở ô trò chuyện. Bị chen ngang thì dừng ngay và nghe.")
CHI_DAN_LUONG = "Reply only: [FINAL]"                     # mã gốc: lượt Codex nào lỡ chạy cũng không làm gì
CHI_DAN_BAT_DAU = "Do no work. Reply only: [FINAL]"
LOI_GOI = {"sdp_sai": 400, "khong_co": 404, "dang_goi": 409, "het_han_muc": 429, "chua_duoc_bat": 503, "dung_co_ban": 503,
           "het_gio": 504, "sai_than": 400, "sai_giong": 400}


class LoiGoi(Exception):
    """Lỗi đường gọi giọng: `ma` ∈ LOI_GOI, `http` = mã trạng thái (hợp đồng 2.3)."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma, self.http = ma, LOI_GOI[ma]


class Cuoc:
    """01 cuộc gọi đang mở. Sự kiện cho trang: chu {vai, chu, xong, tin_id?; tin AI đã chốt thêm nguon_id, mohinh,
    mohinh_bao} · hoithoai {hoithoai_id} · ket_thuc {ly_do}."""

    def __init__(self, nguoi: str, tk: int, may: "MayAS", luong: str, hoithoai_id, nguon_id, thumuc):
        self.id, self.nguoi, self.tk, self.may, self.luong = maso.tao(), nguoi, tk, may, luong
        self.hoithoai_id, self.nguon_id, self.thumuc = hoithoai_id, nguon_id, thumuc
        self.q = None
        self.dem_ai = ""          # bộ đệm delta AI (CDA 84.3)
        self.dem_nguoi = ""       # chữ người đang nói (chỉ để hiện nháp; ghi H08 khi có done)
        self.bat_mono = time.monotonic()
        self.su_kien: list = []
        self.dieu = threading.Condition()
        self.ket_thuc = False
        self.xong_mono = 0.0
        self.thoiluong = 0
        self._khoa_ket = threading.Lock()
        self.khoa_xl = threading.Lock()   # 01 thông báo xử lý xong mới ghi bộ đệm khi gác (không ghi trùng)
        self._sdp = None

    def phat(self, loai: str, **du) -> None:
        with self.dieu:
            self.su_kien.append({"so": len(self.su_kien) + 1, "loai": loai, **du})
            if loai == "ket_thuc":
                self.ket_thuc, self.xong_mono = True, time.monotonic()
            self.dieu.notify_all()

    def doi(self, tu: int, giay: float) -> list:
        """Sự kiện có số > `tu`; chưa có thì chờ tối đa `giay` giây (khuôn `luot.Luot.doi`)."""
        with self.dieu:
            if len(self.su_kien) <= tu and not self.ket_thuc:
                self.dieu.wait(giay)
            return list(self.su_kien[tu:])


_CUOC: dict = {}        # cuoc_id → Cuoc (đang gọi + đã xong ≤ GIU_XONG_GIAY)
_THEO_NGUOI: dict = {}  # nguoidung_id → cuoc_id đang gọi (hoặc "" khi đang bắt tay): 01 người 01 cuộc
_KHOA_CUOC = threading.Lock()


def xoa_so() -> None:
    """Bài kiểm: bỏ sổ cuộc trong bộ nhớ (như máy chủ vừa khởi động lại)."""
    with _KHOA_CUOC:
        _CUOC.clear()
        _THEO_NGUOI.clear()


def _don_so() -> None:
    het = time.monotonic() - GIU_XONG_GIAY
    for ma in [m for m, c in _CUOC.items() if c.ket_thuc and c.xong_mono < het]:
        _CUOC.pop(ma, None)


def lay_cuoc(cuoc_id: str, nguoi: str):
    """Cuộc của đúng người gọi (đang gọi hoặc vừa xong); người khác / không có → None (cùng 404 – CDA B10)."""
    with _KHOA_CUOC:
        _don_so()
        c = _CUOC.get(str(cuoc_id))
    return c if c is not None and c.nguoi == nguoi else None


def _kiem_than(than) -> tuple:
    if not isinstance(than, dict):
        raise LoiGoi("sdp_sai")
    sdp, ht = than.get("sdp"), than.get("hoithoai_id")
    if not isinstance(sdp, str) or not sdp.startswith("v=") or len(sdp.encode("utf-8")) > TRAN_SDP:
        raise LoiGoi("sdp_sai")
    if ht is not None and (not isinstance(ht, str) or not ht or len(ht) > 64):
        raise LoiGoi("sdp_sai")
    return sdp, ht


def _lich_su(hoithoai_id, thumuc) -> list:
    """Tin người / AI gần nhất của cuộc làm `initialItems` (như mã gốc restore_history): ≤ 12 tin, mỗi tin ≤ 2.000 ký tự,
    tổng ≤ 8.000 ký tự; bỏ tin hệ thống, tin lỗi."""
    if not hoithoai_id:
        return []
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = cn.execute("SELECT vai, noidung FROM tinnhan WHERE hoithoai_id = ? AND vai IN ('nguoi', 'ai')"
                        " AND (trangthai IS NULL OR trangthai = 'xong') AND noidung IS NOT NULL AND noidung != ''"
                        " ORDER BY luc DESC, rowid DESC LIMIT ?", (hoithoai_id, LS_TIN)).fetchall()
    finally:
        cn.close()
    ra, con = [], LS_CHU
    for vai, chu in ds:
        chu = str(chu)[:min(LS_MOT, con)].strip()
        if chu:
            ra.insert(0, {"role": "user" if vai == "nguoi" else "assistant", "text": chu})
            con -= len(chu)
        if con <= 0:
            break
    return ra


def _tham_so(luong: str, sdp: str, lich_su: list, giong: str | None = None) -> dict:
    ts = {"threadId": luong, "version": "v3", "outputModality": "audio", "transport": {"type": "webrtc", "sdp": sdp},
          "prompt": LOI_DAN, "includeStartupContext": False, "delegationAckFiller": False,
          "flushTranscriptTailOnSessionEnd": False, "realtimeStartInstructions": CHI_DAN_BAT_DAU}
    if lich_su:
        ts["initialItems"] = lich_su
    if giong:   # T10-12b: chỉ gửi khi Chủ đã chọn; Mặc định → app-server tự chọn (core_rtc.rs `params.voice.unwrap_or`)
        ts["voice"] = giong
    return ts


def _id_nguon(tk: int, thumuc) -> str | None:
    from maychu.hethong.mohinh import dangnhap_goi as dg
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = cn.execute("SELECT id FROM nguon_ai WHERE ma = ?", (dg.ma_nguon("chatgpt", tk),)).fetchone()
    finally:
        cn.close()
    return r[0] if r else None


def _f04(nguoi: str, chu: str, thumuc, ketqua: str = "dat") -> None:
    from maychu.hethong.nhatky import ghi
    try:
        ghi("giong", "goi", chu, ketqua=ketqua, nguoi_id=nguoi, thumuc=thumuc)
    except Exception as e:  # noqa: BLE001 - nhật ký lỗi không làm hỏng cuộc gọi
        _log.warning("goi_giong f04 loai=%s", type(e).__name__)


def _h12_mo(c: Cuoc) -> None:
    cn = ketnoi.mo("Bot", c.thumuc)
    try:
        cn.execute("INSERT INTO cuoc_goi (id, nguoidung_id, nhacungcap, hoithoai_id, batdau_luc, trangthai)"
                   " VALUES (?, ?, ?, ?, ?, 'dang_goi')", (c.id, c.nguoi, NCC.format(c.tk), c.hoithoai_id, muigio.gio_luu()))
        cn.commit()
    finally:
        cn.close()


def _h12_dong(c: Cuoc, trangthai: str) -> None:
    cn = ketnoi.mo("Bot", c.thumuc)
    try:
        cn.execute("UPDATE cuoc_goi SET ketthuc_luc = ?, thoiluong_giay = ?, trangthai = ? WHERE id = ?",
                   (muigio.gio_luu(), c.thoiluong, trangthai, c.id))
        cn.commit()
    finally:
        cn.close()


def _ghi_loi_noi(c: Cuoc, vai: str, chu: str):
    """01 câu nói → 01 tin H08 (vai nguoi / ai, kenh_nguon goi_giong, nhatky_ai_id trống, chỉ mục tìm chữ qua `_ghi_tin`).
    Cuộc chưa có H07: tạo H07 (tên tự đặt PD50 từ câu đầu) + ghi H08 + gắn H12.hoithoai_id trong 01 giao dịch (CDA B11);
    lỗi thì ROLLBACK cả 03, câu sau thử lại. Cuộc đã bị xóa hẳn giữa chừng → bỏ câu. Trả tin hoặc None."""
    from maychu.hethong.mohinh import trochuyen
    cn = ketnoi.mo("Bot", c.thumuc)
    moi = None
    try:
        cn.execute("BEGIN IMMEDIATE")
        ht = c.hoithoai_id
        if ht is None:
            moi = ht = maso.tao()
            bay = muigio.gio_luu()
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, ?, 'dung', ?, ?)", (ht, c.nguoi, trochuyen._ten_tu_dat(chu), bay, bay))
            cn.execute("UPDATE cuoc_goi SET hoithoai_id = ? WHERE id = ?", (ht, c.id))
        elif not cn.execute("SELECT 1 FROM hoithoai WHERE id = ?", (ht,)).fetchone():
            cn.execute("ROLLBACK")
            return None
        t = trochuyen._ghi_tin(cn, ht, vai, chu, phu={"nguon_id": c.nguon_id} if vai == "ai" and c.nguon_id else None,
                               kenh_nguon=KENH)
        cn.execute("COMMIT")
    except Exception as e:  # noqa: BLE001 - 01 câu ghi lỗi không làm rớt cuộc gọi
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        _log.warning("goi_giong ghi_tin loai=%s", type(e).__name__)
        return None
    finally:
        cn.close()
    if moi:
        c.hoithoai_id = moi
        c.phat("hoithoai", hoithoai_id=moi)
    return t


def _phat_xong(c: Cuoc, vai: str, chu: str, t) -> None:
    """Câu đã chốt cho trang. Tin AI kèm nguồn để dòng nguồn theo QĐ189 + QĐ186 (T10-12a): app-server không báo mô hình
    giọng và IGM360 không gửi mô hình khi mở luồng → mohinh, mohinh_bao trống, trang hiện "Mặc định"."""
    du = {"tin_id": t["id"], "luc": t["luc"]} if t else {}
    if vai == "ai":
        du.update(nguon_id=c.nguon_id, mohinh=None, mohinh_bao=None)
    c.phat("chu", vai=vai, chu=chu, xong=True, **du)


def _xa_dem_ai(c: Cuoc) -> None:
    chu, c.dem_ai = c.dem_ai.strip(), ""
    if chu:
        _phat_xong(c, "ai", chu, _ghi_loi_noi(c, "ai", chu))


def _xu_ly(c: Cuoc, tin: dict) -> str | None:
    """01 thông báo của luồng cuộc gọi. Trả lý do kết thúc khi cuộc đã dừng ở đầu kia, None khi còn gọi."""
    pt, p = str(tin.get("method") or ""), tin.get("params") or {}
    vai = "nguoi" if p.get("role") == "user" else "ai"
    if pt == "thread/realtime/transcript/delta":
        d = str(p.get("delta") or "")
        if not d:
            return None
        if vai == "nguoi":
            c.dem_nguoi += d
            c.phat("chu", vai="nguoi", chu=c.dem_nguoi.strip(), xong=False)
        else:
            c.dem_ai += d
            c.phat("chu", vai="ai", chu=c.dem_ai.strip(), xong=False)
        return None
    if pt == "thread/realtime/transcript/done":
        if vai == "nguoi":
            chu, c.dem_nguoi = (str(p.get("text") or "").strip() or c.dem_nguoi.strip()), ""
        else:
            chu, c.dem_ai = (str(p.get("text") or "").strip() or c.dem_ai.strip()), ""
        if chu:
            _phat_xong(c, vai, chu, _ghi_loi_noi(c, vai, chu))
        return None
    if pt == "thread/realtime/closed":
        return "ngat"
    if pt == "thread/realtime/error":
        _ghi_loi_realtime(c.tk, tin, "cuoc")
        _ngat_neu_khoa(c, tin)
        return "loi"
    if pt == "_thoat":
        return "loi"
    return None


def _nghe(c: Cuoc) -> None:
    """Luồng nền của 01 cuộc: đọc thông báo tới khi đầu kia đóng / app-server chết / người gọi gác."""
    while not c.ket_thuc:
        try:
            tin = c.q.get(timeout=1)
        except queue.Empty:
            continue
        if tin.get("method") == "_gac":
            return
        with c.khoa_xl:
            ly_do = _xu_ly(c, tin)
        if ly_do:
            _ket(c, ly_do, dung=False)
            return


def _ket(c: Cuoc, ly_do: str, dung: bool = True) -> None:
    """Kết thúc 01 lần duy nhất: dừng realtime, ghi bộ đệm AI còn lại (CDA 84.3), H12 + F04, báo trang, nhả chỗ người gọi."""
    with c._khoa_ket:
        if c.ket_thuc:
            return
        if dung:
            try:
                c.may.hoi("thread/realtime/stop", {"threadId": c.luong}, GIAY_DUNG)
            except LoiMay:
                pass
        with c.khoa_xl:
            _xa_dem_ai(c)
        c.may.bo_theo_doi(c.luong)
        c.thoiluong = max(0, int(round(time.monotonic() - c.bat_mono)))
        tt = "loi" if ly_do == "loi" else "xong"
        try:
            _h12_dong(c, tt)
        except Exception as e:  # noqa: BLE001
            _log.warning("goi_giong h12 loai=%s", type(e).__name__)
        _f04(c.nguoi, f"kết thúc cuộc gọi giọng (nguồn {NCC.format(c.tk)}, {c.thoiluong} giây)", c.thumuc,
             "dat" if tt == "xong" else "loi")
        c.phat("ket_thuc", ly_do=ly_do)
        with _KHOA_CUOC:
            if _THEO_NGUOI.get(c.nguoi) == c.id:
                _THEO_NGUOI.pop(c.nguoi, None)
    if c.q is not None:
        c.q.put({"method": "_gac", "params": {}})


def _ghi_loi_realtime(tk: int, tin: dict, buoc: str) -> None:
    """0.11.2 T11-06 (CDA KT-QD799): nhật ký máy chủ ghi chữ lỗi `params.message` của bên cung cấp (đã che mã / khóa, bỏ
    xuống dòng, ≤ 300 ký tự – `kekhoa.che_loi`); không ghi SDP, lời thoại, mã luồng."""
    from maychu.hethong.kekhoa.che import che_loi
    _log.warning("goi_giong loi_realtime buoc=%s nguon=chatgpt_%02d chu=%s", buoc, tk,
                 che_loi((tin.get("params") or {}).get("message")))


def _ngat_neu_khoa(c: "Cuoc", tin: dict) -> bool:
    """0.12.0 T120-05 (QĐ803, QĐ807; QA BDK-0120 (1)): `realtime/error` mang câu hãng khóa tài khoản (`khoa_tk.la_loi_khoa`,
    chỉ đọc `params.message` của tin lỗi – không đọc lời thoại) → ngắt RIÊNG tài khoản gói ChatGPT của cuộc (G06 `ngung`,
    F04, chuông `tk_khoa`). Lần gọi sau `_nguon` bỏ tài khoản đó (`nangcli.tk_da_noi` lọc `trangthai`). True khi là khóa."""
    from maychu.hethong.mohinh import dangnhap_goi as dg, khoa_tk
    chu = (tin.get("params") or {}).get("message")
    if not khoa_tk.la_loi_khoa(chu):
        return False
    try:
        khoa_tk.ngat(dg.ma_nguon("chatgpt", c.tk), chu, c.thumuc)
    except Exception as e:  # noqa: BLE001 - lỗi ghi không đổi kết quả cuộc gọi (vẫn về Cơ bản)
        _log.warning("goi_giong ngat_khoa loai=%s", type(e).__name__)
    return True


def _la_401(tin: dict) -> bool:
    """0.11.2 T11-06 (CPO LIVE-401): realtime/error do đăng nhập hết hạn (HTTP 401) – app-server giữ đăng nhập trong bộ nhớ,
    đường realtime không tự làm mới khi gặp 401."""
    chu = str((tin.get("params") or {}).get("message") or "")
    return bool(re.search(r"(?<!\d)401(?!\d)", chu)) or "unauthorized" in chu.lower()


def _con_cuoc_khac(c: "Cuoc") -> bool:
    """0.11.2 T11-06 (CPO SOAT-0112-CDA-T11-06 (2)): còn cuộc khác chưa kết thúc dùng cùng tiến trình app-server của nguồn
    (người khác gọi cùng nguồn) → không đóng tiến trình khi gặp 401, để không cắt cuộc đó."""
    with _KHOA_CUOC:
        return any(x is not c and x.may is c.may and not x.ket_thuc for x in _CUOC.values())


def _mo_lai_401(c: "Cuoc", sdp: str, ht, thumuc) -> None:
    """0.11.2 T11-06: 401 lúc bắt tay → đóng app-server của nguồn, mở mới (đọc lại đăng nhập), mở luồng mới, gửi lại
    realtime/start cùng SDP; giữ H12 của cuộc. Lỗi app-server → 503 dung_co_ban như cũ."""
    cu = c.may
    cu.bo_theo_doi(c.luong)
    dong_may(c.tk, cu)
    try:
        may = lay_may(c.tk)
        luong = _mo_luong(may)
        c.may, c.luong = may, luong
        c.q = may.theo_doi(luong)
        may.hoi("thread/realtime/start", _tham_so(luong, sdp, _lich_su(ht, thumuc), _giong_luu(thumuc)), GIAY_BAT_DAU)
    except LoiMay as e:
        _log.warning("goi_giong mo_lai_401 loai=%s", e.ma)
        raise LoiGoi("dung_co_ban") from None


def _mo_luong(may: "MayAS") -> str:
    tm = tempfile.mkdtemp(prefix="igm360_goi_luong_")
    try:
        kq = may.hoi("thread/start", {"ephemeral": True, "cwd": tm, "sandbox": "read-only", "approvalPolicy": "never",
                                      "developerInstructions": CHI_DAN_LUONG}, GIAY_LUONG)
    finally:
        shutil.rmtree(tm, ignore_errors=True)
    luong = str(((kq or {}).get("thread") or {}).get("id") or "")
    if not luong:
        raise LoiMay("khong_luong")
    return luong


def _loi_bat_tay(tin: dict) -> str:
    from maychu.hethong.mohinh import congai
    chu = str((tin.get("params") or {}).get("message") or "").lower()
    return "het_han_muc" if any(x in chu for x in congai.HET_HANMUC) else "dung_co_ban"


def bat_dau(p: dict, than, thumuc: Path | None = None) -> dict:
    """POST /api/giong/goi → {cuoc_id, sdp}. Thứ tự: thân → cuộc của người gọi → 01 người 01 cuộc → trạng thái T10-11a →
    app-server → thread/start → H12 'dang_goi' + F04 → realtime/start → chờ SDP 25 giây. Lỗi sau khi có H12 → H12 'loi'."""
    sdp, ht = _kiem_than(than)
    nguoi = p["nguoidung_id"]
    if ht is not None:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            co = cn.execute("SELECT 1 FROM hoithoai WHERE id = ? AND nguoidung_id = ? AND loai = 'troly'"
                            " AND (trangthai IS NULL OR trangthai != 'daxoa')", (ht, nguoi)).fetchone()
        finally:
            cn.close()
        if not co:
            raise LoiGoi("khong_co")
    with _KHOA_CUOC:
        if nguoi in _THEO_NGUOI:
            raise LoiGoi("dang_goi")
        _THEO_NGUOI[nguoi] = ""
    c = None
    try:
        st = trang_thai(p, thumuc)
        if not st["duoc_bat"]:
            raise LoiGoi("het_han_muc" if st["ly_do"] == "het_luot" else "chua_duoc_bat")
        tk = int(st["nguon"].rsplit("_", 1)[1])
        try:
            may = lay_may(tk)
            luong = _mo_luong(may)
        except LoiMay as e:
            _log.warning("goi_giong luong loai=%s", e.ma)
            raise LoiGoi("dung_co_ban") from None
        c = Cuoc(nguoi, tk, may, luong, ht, _id_nguon(tk, thumuc), thumuc)
        c.q = may.theo_doi(luong)
        _h12_mo(c)
        _f04(nguoi, f"bắt đầu cuộc gọi giọng (nguồn {NCC.format(tk)})", thumuc)
        with _KHOA_CUOC:
            _CUOC[c.id] = c
        try:
            may.hoi("thread/realtime/start", _tham_so(luong, sdp, _lich_su(ht, thumuc), _giong_luu(thumuc)), GIAY_BAT_DAU)
        except LoiMay as e:
            _log.warning("goi_giong bat_dau loai=%s", e.ma)
            raise LoiGoi("dung_co_ban") from None
        het, thu_lai = time.monotonic() + GIAY_SDP, True
        while True:
            con = het - time.monotonic()
            if con <= 0:
                raise LoiGoi("het_gio")
            try:
                tin = c.q.get(timeout=con)
            except queue.Empty:
                raise LoiGoi("het_gio") from None
            pt = tin.get("method")
            if pt == "thread/realtime/sdp":
                tra = str((tin.get("params") or {}).get("sdp") or "")
                if tra:
                    break
                raise LoiGoi("dung_co_ban")
            if pt == "thread/realtime/error":
                _ghi_loi_realtime(c.tk, tin, "bat_tay")
                if _ngat_neu_khoa(c, tin):   # T120-05: khóa xét trước 401 – không mở lại app-server, về Cơ bản như lỗi cũ
                    raise LoiGoi("dung_co_ban")
                if thu_lai and _la_401(tin):   # T11-06: 01 lần, không vòng; lần 02 vẫn 401 → như cũ
                    thu_lai = False
                    if _con_cuoc_khac(c):   # còn cuộc khác trên cùng tiến trình → không đóng, trả lỗi như cũ (về Cơ bản)
                        _log.warning("goi_giong khong_mo_lai_401 con_cuoc=1 nguon=chatgpt_%02d", c.tk)
                        raise LoiGoi(_loi_bat_tay(tin))
                    _mo_lai_401(c, sdp, ht, thumuc)
                    het = time.monotonic() + GIAY_SDP
                    continue
                raise LoiGoi(_loi_bat_tay(tin))
            if _xu_ly(c, tin):
                raise LoiGoi("dung_co_ban")
        with _KHOA_CUOC:
            _THEO_NGUOI[nguoi] = c.id
        threading.Thread(target=_nghe, args=(c,), daemon=True, name="igm360-goi-" + c.id).start()
        return {"cuoc_id": c.id, "sdp": tra}
    except BaseException:
        if c is not None:
            _ket(c, "loi")
        with _KHOA_CUOC:
            if _THEO_NGUOI.get(nguoi) in ("", None if c is None else c.id):
                _THEO_NGUOI.pop(nguoi, None)
        raise


def ket_thuc(cuoc_id: str, nguoi: str, thumuc: Path | None = None) -> dict:
    """POST /api/giong/goi/{cuoc_id}/ketthuc → {thoiluong_giay}. Đang gọi → gác; đã xong → trả số đã ghi (bấm 02 lần vẫn
    200). Không phải cuộc của người gọi / không có → LookupError (404)."""
    c = lay_cuoc(cuoc_id, nguoi)
    if c is not None:
        _ket(c, "gac")
        return {"thoiluong_giay": c.thoiluong}
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT thoiluong_giay, trangthai FROM cuoc_goi WHERE id = ? AND nguoidung_id = ?",
                       (str(cuoc_id), nguoi)).fetchone()
    finally:
        cn.close()
    if not r or r[1] == "dang_goi":
        raise LookupError("khong_co")
    return {"thoiluong_giay": int(r[0] or 0)}


def ket_het(ly_do: str = "loi") -> None:
    """Máy chủ dừng: kết thúc mọi cuộc đang gọi (H12 'loi', bộ đệm AI vẫn ghi)."""
    with _KHOA_CUOC:
        ds = [c for c in _CUOC.values() if not c.ket_thuc]
    for c in ds:
        _ket(c, ly_do)


def don_cuoc_treo(thumuc: Path | None = None) -> int:
    """Khởi động: H12 'dang_goi' không có trong sổ (máy chủ đã tắt giữa cuộc) → 'loi' + giờ kết thúc, để không chặn tua lại
    (T10-11c) mãi. Trả số dòng đã đóng."""
    with _KHOA_CUOC:
        dang = [c.id for c in _CUOC.values() if not c.ket_thuc]
    cn = ketnoi.mo("Bot", thumuc)
    try:
        dau = ",".join("?" * len(dang))
        n = cn.execute("UPDATE cuoc_goi SET trangthai = 'loi', ketthuc_luc = COALESCE(ketthuc_luc, ?) WHERE trangthai = 'dang_goi'"
                       + (f" AND id NOT IN ({dau})" if dang else ""), (muigio.gio_luu(), *dang)).rowcount
        cn.commit()
    finally:
        cn.close()
    return n


# ---------------- 0.11.1 T10-12b – công tắc "Cách gọi" + giọng khi gọi (Cài đặt › Giọng nói) ----------------
# Căn cứ: QĐ693 (2), QĐ694 (1) G03, QĐ776 "Chủ vẫn tắt được cho AI dùng chung"; CPO TRA-HOI-T1012b (1) A, TRA-KQ-GIONG-T1012b.
# Danh sách giọng lấy từ app-server `thread/realtime/listVoices` (bản v3 – IGM360 gọi v3), không có bảng giọng riêng trong mã
# máy chủ; giọng đã lưu gửi ở `thread/realtime/start` khóa `voice` (realtime.rs 391; app-server kiểm lại theo danh sách của bản).
TEN_GIONG = "giong_goi"
GIAY_DS_GIONG = 10
_MA_GIONG = re.compile(r"[a-z][a-z0-9_]{0,29}")


def doc_congtac(thumuc: Path | None = None) -> dict:
    """GET /api/giong/goi/congtac → {bat}. Đọc lỗi / chưa có dòng / giá trị lạ → bật (QĐ776)."""
    return {"bat": live_bat(thumuc)}


def dat_congtac(bat, nguoi: str, thumuc: Path | None = None) -> dict:
    """POST /api/giong/goi/congtac {bat} → {bat, doi}. Đường gọi đã kiểm Chủ; F04 ở đường gọi khi `doi`."""
    from maychu.hethong.caidat import thongso
    if not isinstance(bat, bool):
        raise LoiGoi("sai_than")
    kq = thongso.dat_goi_live(bat, nguoi, thumuc)
    return {"bat": bat, "doi": bool(kq.get("doi"))}


def _giong_luu(thumuc: Path | None = None) -> str | None:
    """Mã giọng đã lưu ở P01; trống / hỏng / đọc lỗi → None (Mặc định)."""
    from maychu.hethong.caidat import thongso
    try:
        gt = thongso.doc_mot(TEN_GIONG, None, thumuc)
    except Exception:  # noqa: BLE001 - đọc lỗi coi như Mặc định
        return None
    return gt if isinstance(gt, str) and _MA_GIONG.fullmatch(gt) else None


def ds_giong(thumuc: Path | None = None) -> list:
    """Danh sách giọng v3 của app-server nguồn đang dùng. Chưa có nguồn → [] (không mở app-server); app-server lỗi → []."""
    tk = _nguon(thumuc)[0]
    if tk is None:
        return []
    try:
        kq = lay_may(tk).hoi("thread/realtime/listVoices", {}, GIAY_DS_GIONG)
    except Exception as e:  # noqa: BLE001 - LoiMay / không mở được tiến trình: chỉ ghi tên lỗi
        _log.warning("goi_giong ds_giong loai=%s", getattr(e, "ma", type(e).__name__))
        return []
    v3 = ((kq or {}).get("voices") or {}).get("v3")
    ra = []
    for x in v3 if isinstance(v3, list) else []:
        if isinstance(x, str) and _MA_GIONG.fullmatch(x) and x not in ra:
            ra.append(x)
    return ra


def doc_giong(thumuc: Path | None = None) -> dict:
    """GET /api/giong/goi/giong → {giong: mã | None, ds: [mã]}."""
    return {"giong": _giong_luu(thumuc), "ds": ds_giong(thumuc)}


def dat_giong(giong, nguoi: str, thumuc: Path | None = None) -> dict:
    """POST /api/giong/goi/giong {giong} → {giong, doi}. "" / None = Mặc định; mã phải có trong danh sách của app-server."""
    from maychu.hethong.caidat import thongso
    if giong is None or giong == "":
        ma = ""
    elif not isinstance(giong, str):
        raise LoiGoi("sai_than")
    elif giong not in ds_giong(thumuc):
        raise LoiGoi("sai_giong")
    else:
        ma = giong
    kq = thongso.dat_giong_goi(ma, nguoi, thumuc)
    return {"giong": ma or None, "doi": bool(kq.get("doi"))}
