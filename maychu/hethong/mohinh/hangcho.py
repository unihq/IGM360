"""0.11.0 P17 T8-04 – A26 hàng chờ gõ chen (PD62; QĐ441, J05; CDA PTD-23 mục 46.4 + M3 A, M4 A, M5 A; mục 50 – 04 điểm A).

Câu người dùng gõ khi AI đang trả lời được giữ ở đây, theo từng cuộc, tới khi lượt đang chạy xong thì `trochuyen` mở lượt cho câu
"chờ" đầu tiên (ghi H08 lúc đó, không ghi lúc xếp). Lượt bị dừng / lỗi, hoặc tệp của câu đã bị dọn lúc tới lượt → các câu "chờ"
chuyển "đã dừng" kèm mã dòng báo (CDA 50 điểm 3, 5): vẫn nằm trong hàng, vẫn tính vào trần 10, không bao giờ tự chạy, người
dùng bấm Hủy để bỏ. Chỉ trong bộ nhớ (M4 A): máy chủ khởi động lại thì hàng rỗng và `THE_HE` đổi – trang thấy `the_he` khác thì
báo và giữ chữ để gửi lại. Mỗi cuộc ≤ 10 mục (trần của mã gốc – CDA PTD-23 mục 46.4); không trần độ dài riêng (M3 A – như tin gửi
thẳng). Mục gắn `nguoidung_id`: người khác hủy → không thấy (404).
"""
# Phần lấy từ mã nguồn bên thứ ba (commit af8ab1be – trùng từng byte bản b03b0ef; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/steer_inbox.py
# (hàng theo cuộc, trần 10 mục, lấy câu đầu khi lượt xong) – viết lại, không chép nguyên văn.
from __future__ import annotations

import itertools
import secrets
import threading
import time
from collections import OrderedDict

TOI_DA = 10                  # mục / cuộc, gồm cả câu "đã dừng" (CDA 46.4 điểm 1; 50.1 điểm 5)
RUT = 300                    # `noidung_rut` ≤ 300 ký tự (cùng trần tóm tắt `trochuyen.TOMTAT_TOIDA`)
NHO_DA_CHAY = 2000           # số mã đã chạy còn nhớ để trả 409 `da_chay` (cũ hơn thì 404)
THE_HE = secrets.token_hex(8)   # mã thế hệ: sinh lúc nạp mô-đun = lúc máy chủ khởi động

CHO, DUNG = "cho", "dung"                       # `trangthai` của mục (CDA 50.1 điểm 5)
BAO_DUNG, BAO_LOI, BAO_MAT_TEP = "dung", "loi", "mat_tep"   # `ma_bao` của câu "đã dừng": lượt bị dừng · lượt lỗi · tệp đã dọn

_KHOA = threading.Lock()
_HANG: dict[str, list[dict]] = {}              # hoithoai_id → [mục] theo thứ tự xếp
_MA: dict[str, str] = {}                       # cho_id → hoithoai_id (mục còn trong hàng)
_DA_CHAY: OrderedDict[str, str] = OrderedDict()   # cho_id → nguoidung_id (mục đã bắt đầu chạy)
_SO = itertools.count(1)


class HangChoDay(Exception):
    """Cuộc đã đủ 10 mục → 409 `hangcho_day`."""


class NoiDungRong(ValueError):
    """Câu chờ rỗng → 400 `noidung_rong`."""


class DaChay(Exception):
    """Mục đã bắt đầu chạy, không hủy được → 409 `da_chay`."""


def them(hoithoai_id: str, nguoidung_id: str, noidung, tep_ids: list | None = None, tep_ten: str | None = None) -> dict:
    """Xếp 01 câu cuối hàng của cuộc (chữ trống được khi có tệp – QĐ1106; `tep_ten` = tên tệp đầu tiên). Trả {cho_id, vitri} (vitri đếm từ 1, tính cả câu "đã dừng" đứng trước)."""
    chu = (noidung or "").strip() if isinstance(noidung, str) or noidung is None else None
    if chu is None or not chu and not tep_ids:
        raise NoiDungRong("noidung_rong")
    with _KHOA:
        hang = _HANG.setdefault(hoithoai_id, [])
        if len(hang) >= TOI_DA:
            raise HangChoDay("hangcho_day")
        ma = f"{secrets.token_hex(6)}{next(_SO):x}"
        hang.append({"cho_id": ma, "nguoidung_id": nguoidung_id, "noidung": chu, "tep_ids": list(tep_ids or []), "tep_ten": tep_ten,
                     "luc": time.time(), "trangthai": CHO, "ma_bao": None})
        _MA[ma] = hoithoai_id
        return {"cho_id": ma, "vitri": len(hang)}


def huy(cho_id: str, nguoidung_id: str) -> dict:
    """Bỏ 01 mục còn trong hàng ("chờ" hoặc "đã dừng"). Không có / của người khác → LookupError (404); đã chạy → DaChay (409)."""
    with _KHOA:
        ht = _MA.get(cho_id)
        if ht is not None:
            hang = _HANG.get(ht, [])
            i = next((i for i, m in enumerate(hang) if m["cho_id"] == cho_id), None)
            if i is not None and hang[i]["nguoidung_id"] == nguoidung_id:
                hang.pop(i)
                _MA.pop(cho_id, None)
                if not hang:
                    _HANG.pop(ht, None)
                return {"ok": True}
            raise LookupError("khong_co")
        if _DA_CHAY.get(cho_id) == nguoidung_id:
            raise DaChay("da_chay")
        raise LookupError("khong_co")


def ds(hoithoai_id: str) -> list[dict]:
    """Hàng chờ của cuộc cho `xem`: [{cho_id, noidung_rut, tep_so, trangthai (+ ma_bao khi 'dung', + tep_ten khi câu chỉ có tệp)}] theo thứ tự xếp.
    Trả mã dòng báo, không trả chữ lỗi thô (CDA 50.1 điểm 5)."""
    with _KHOA:
        return [{"cho_id": m["cho_id"], "noidung_rut": m["noidung"][:RUT], "tep_so": len(m["tep_ids"]),
                 "trangthai": m["trangthai"], **({} if m["noidung"] else {"tep_ten": m["tep_ten"]}), **({"ma_bao": m["ma_bao"]} if m["trangthai"] == DUNG else {})}
                for m in _HANG.get(hoithoai_id, [])]


def co_the_chay(hoithoai_id: str) -> bool:
    """Cuộc còn câu "chờ" (câu "đã dừng" không tính – không bao giờ tự chạy)."""
    with _KHOA:
        return any(m["trangthai"] == CHO for m in _HANG.get(hoithoai_id, []))


def lay_dau(hoithoai_id: str) -> dict | None:
    """Lấy câu "chờ" đầu tiên ra để chạy (bỏ qua câu "đã dừng"); ghi nhớ mã đã chạy (hủy sau đó → 409 `da_chay`)."""
    with _KHOA:
        hang = _HANG.get(hoithoai_id) or []
        i = next((i for i, m in enumerate(hang) if m["trangthai"] == CHO), None)
        if i is None:
            return None
        m = hang.pop(i)
        if not hang:
            _HANG.pop(hoithoai_id, None)
        _MA.pop(m["cho_id"], None)
        _DA_CHAY[m["cho_id"]] = m["nguoidung_id"]
        while len(_DA_CHAY) > NHO_DA_CHAY:
            _DA_CHAY.popitem(last=False)
        m = dict(m)
        m["_vt"] = i
        return m


def tra_lai_dau(hoithoai_id: str, muc: dict, ma_bao: str | None = None) -> None:
    """Mục đã lấy nhưng chưa mở được lượt: đặt lại đúng chỗ cũ, giữ thứ tự. `ma_bao` có → mục chuyển "đã dừng"."""
    with _KHOA:
        _DA_CHAY.pop(muc["cho_id"], None)
        m = {k: v for k, v in muc.items() if k != "_vt"}
        if ma_bao is not None:
            m.update(trangthai=DUNG, ma_bao=ma_bao)
        hang = _HANG.setdefault(hoithoai_id, [])
        hang.insert(min(muc.get("_vt", 0), len(hang)), m)
        _MA[m["cho_id"]] = hoithoai_id


def dung_het(hoithoai_id: str, ma_bao: str) -> int:
    """Mọi câu "chờ" của cuộc chuyển "đã dừng" với `ma_bao` (lượt bị dừng / lỗi – PD62, J05). Trả số câu đã chuyển."""
    with _KHOA:
        n = 0
        for m in _HANG.get(hoithoai_id, []):
            if m["trangthai"] == CHO:
                m.update(trangthai=DUNG, ma_bao=ma_bao)
                n += 1
        return n


def bo_cuoc(hoithoai_id: str) -> None:
    """Cuộc đã xóa / không còn của người gọi: bỏ cả hàng (CDA 50.1 điểm 4)."""
    with _KHOA:
        for m in _HANG.pop(hoithoai_id, []):
            _MA.pop(m["cho_id"], None)


def xoa_het() -> None:
    """Chỉ cho bài kiểm: bỏ mọi mục (như máy chủ vừa khởi động, giữ `THE_HE`)."""
    with _KHOA:
        _HANG.clear()
        _MA.clear()
        _DA_CHAY.clear()
