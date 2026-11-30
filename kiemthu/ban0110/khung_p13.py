"""Khung dùng chung cho bài kiểm 0.11.0 P13 cụm ③a (T3-01, T3-02, T3-03; QĐ725) – không phải tệp bài kiểm.

Dữ liệu tạm (`IGM360_THUMUC_DULIEU`), 01 người dùng nối A18, nguồn gói Claude / ChatGPT ghi thẳng G07; CLI giả: chỉ
giả `congai._goi_claude` / `congai._goi_chatgpt` (đường `trochuyen` → `congai` → `_thu` là đường thật). 0 mạng, 0 npm,
0 ghi `/dulieu` thật. Cuộc mẫu: chữ không có chữ số, không mã chữ hoa + số (bước kiểm số `kiem_ban_tom` không vướng).
"""
import contextlib
import json
import os
from unittest import mock

from kiemthu.ban075.test_y31 import Nen as NenCong
from maychu.dulieu import ketnoi, maso, songuoi
from maychu.hethong import capnhat
from maychu.hethong.mohinh import congai, lichsu, loidan, luot, trochuyen

SO_CHU = "abcdefghij"
TRA = {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
       "mohinh_bao": None}
TIEU_DE = ("Chủ đề, mục tiêu", "Quyết định đã chốt", "Số liệu", "Tệp, mã, tên riêng", "Việc dở, câu hỏi mở",
           "Yêu cầu của người dùng")


def ma_chu(n: int) -> str:
    """Số lượt viết bằng chữ cái (01 → 'b'), để cuộc mẫu không có chữ số."""
    return "".join(SO_CHU[int(c)] for c in str(n))


def chu_tin(luot_so: int, vai: str, dai: int = 1250) -> str:
    dau, cuoi = f"‹{vai}-{ma_chu(luot_so)}› ", f" ‹het-{vai}-{ma_chu(luot_so)}›."
    than = ("nội dung mẫu " * (dai // 13 + 2))
    return (dau + than)[:dai - len(cuoi)] + cuoi


def ban_tom(them: str = "") -> str:
    """Bản tóm đúng khuôn 06 mục (N34)."""
    return "\n".join(f"## {t}\n- Ý mẫu của mục (lượt 1)" for t in TIEU_DE) + (("\n" + them) if them else "")


def goi_mau(so_luot: int, dai: int = 1250, tomtat: str | None = None, den_luot: int | None = None, nen: bool = True,
            hoi: str = "Câu hỏi mới", n_ts: int = 50_000) -> dict:
    """Gói dữ liệu thuần như `lichsu.doc_goi` trả (T3-01): `den_luot` = lượt cuối đã tóm."""
    tin = []
    for i in range(1, so_luot + 1):
        tin.append({"id": f"n{i:04d}", "vai": "nguoi", "noidung": chu_tin(i, "nguoi", dai), "luot": i})
        tin.append({"id": f"a{i:04d}", "vai": "ai", "noidung": chu_tin(i, "ai", dai), "luot": i})
    return {"tin": tin, "tomtat": tomtat, "den_tin_id": f"a{den_luot:04d}" if den_luot else None, "nen": nen, "hoi": hoi,
            "n_ts": n_ts}


def khoi_cu(tin: list, hoi: str) -> str:
    """Khuôn câu của bản trước (e6fd38d `trochuyen.py` 307–308) khi không bỏ tin nào."""
    ls = "\n\n".join(f"{trochuyen.VAI_CHU[t['vai']]}: {t['noidung']}" for t in tin)
    return f"Các lượt trước của cuộc trò chuyện:\n{ls}\n\nCâu hỏi tiếp:\n{hoi}" if ls else hoi


def tin_trong(chu: str, tin: list) -> tuple[list, list]:
    """(lượt có đủ nguyên văn, tin bị cắt giữa chừng): mỗi tin phải có trọn hoặc vắng trọn."""
    du, cat = [], []
    for t in tin:
        dong = f"{trochuyen.VAI_CHU[t['vai']]}: {t['noidung']}"
        dau, cuoi = t["noidung"].split(" ", 1)[0], t["noidung"].rsplit(" ", 1)[-1]   # dấu đầu / cuối riêng từng tin
        if dong in chu:
            du.append(t)
        elif dau in chu or cuoi in chu:
            cat.append(t)
    return du, cat


def hai_trang_thai():
    """Mọi bài chạy CẢ 02 trạng thái cờ toàn hệ thống (CPO C3a-TL (8))."""
    return (False, True)


class NenP13(NenCong):
    """Thư mục dữ liệu tạm + người dùng + nguồn gói; `_goi_claude`, `_goi_chatgpt` giả (ghi câu nhận được)."""

    def setUp(self):
        super().setUp()
        self.dl = self.g / "dulieu"
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_CLAUDE": str(self.g / "claude"), "IGM360_LICH": "tat"}))
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        self.enterContext(mock.patch.object(loidan, "nap_quytac", return_value="# Bộ quy tắc chung\n## Phần 1. Vai"))
        with luot._KHOA:
            luot._DANG.clear()
            luot._DA_XONG.clear()
        lichsu._LUONG.clear()
        lichsu._LOI.clear()   # E-C3a-1: dấu tóm lỗi theo cuộc nằm trong bộ nhớ
        self.a18 = songuoi.tao("Người thử", "nhanvien", "hethong", self.dl)["id"]
        self.ng = maso.tao()
        cn = ketnoi.mo("Baomat", self.dl)
        try:
            cn.execute("INSERT INTO nguoidung (id, ma, ten, vaitro, nguoi_id) VALUES (?, 'thu', 'Người thử', 'chu', ?)",
                       (self.ng, self.a18))
        finally:
            cn.close()
        self.cau_claude, self.cau_codex, self.cau_tom = [], [], []
        self.tom_tra = [ban_tom()]

    def tearDown(self):
        self.cho_nen()
        super().tearDown()

    def cho_nen(self):
        for t in list(lichsu._LUONG.values()):
            t.join(10)

    # ---- CLI giả ----
    def la_cau_tom(self, cau: str) -> bool:
        return lichsu.CHU["N34"].split("\n")[0] in cau

    def tra(self, cau: str) -> dict:
        if self.la_cau_tom(cau):
            self.cau_tom.append(cau)
            return {**TRA, "chu": self.tom_tra[min(len(self.cau_tom), len(self.tom_tra)) - 1]}
        return dict(TRA)

    def goi_claude(self, taikhoan, cau, mohinh, cli=None):
        self.cau_claude.append(cau)
        return self.tra(cau)

    def goi_codex(self, taikhoan, cau, mohinh, cli=None):
        self.cau_codex.append(cau)
        return self.tra(cau)

    @contextlib.contextmanager
    def cli_gia(self, claude=None, codex=None):
        with mock.patch.object(congai, "_goi_claude", side_effect=claude or self.goi_claude), \
                mock.patch.object(congai, "_goi_chatgpt", side_effect=codex or self.goi_codex):
            yield

    # ---- nguồn ----
    def nguon_claude(self, uu: int = 1) -> str:
        return self.nguon("goi_claude_01", "goi", uu, "anthropic")

    def nguon_codex(self, uu: int = 2, cua_so: int = 272_000, pct: int | None = None) -> str:
        nid = self.nguon("goi_chatgpt_01", "goi", uu, "openai")
        m = {"slug": "gpt-mau", "visibility": "list", "priority": 1, "context_window": cua_so}
        if pct is not None:
            m["effective_context_window_percent"] = pct
        (self.g / "codex").mkdir(parents=True, exist_ok=True)
        (self.g / "codex" / "models_cache.json").write_text(json.dumps({"models": [m]}), encoding="utf-8")
        return nid

    # ---- cuộc mẫu trong H08 ----
    def cuoc(self, so_luot: int, dai: int = 1250, tuychon: dict | None = None) -> tuple[str, list]:
        ht = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc,"
                       " tuychon_ghim_json) VALUES (?, 'troly', ?, 'Cuộc mẫu', 'dung', '2026-11-30 08:00:00',"
                       " '2026-11-30 08:00:00', ?)", (ht, self.ng, json.dumps(tuychon) if tuychon is not None else None))
            tin = []
            for i in range(1, so_luot + 1):
                for vai in ("nguoi", "ai"):
                    t = trochuyen._ghi_tin(cn, ht, vai, chu_tin(i, vai, dai))
                    tin.append({"id": t["id"], "vai": vai, "noidung": t["noidung"], "luot": i})
        finally:
            cn.close()
        return ht, tin

    def h07(self, ht: str) -> tuple:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT tomtat, tomtat_den_tin_id FROM hoithoai WHERE id = ?", (ht,)).fetchone()
        finally:
            cn.close()

    def dat_h07(self, ht: str, tomtat, den) -> None:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE hoithoai SET tomtat = ?, tomtat_den_tin_id = ? WHERE id = ?", (tomtat, den, ht))
        finally:
            cn.close()

