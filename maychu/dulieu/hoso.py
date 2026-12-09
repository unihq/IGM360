"""Hồ sơ theo người (Bổ sung QĐ598 (1), CDA PT-XUNGHO phương án A; phiếu dựng 0.11.0 PD07, PD09).

- 01 tệp / người: `<dữ liệu>/hoso/<mã A18>.md` (mã A18 = F01 `nguoi_id`), ngoài các bộ não, dùng chung mọi bộ não;
  0 bảng, 0 cột. Đầu tệp giữa 02 dòng `---`: `goi` (phần mềm gọi người dùng), `xung` (phần mềm tự xưng), `luc` (lúc đặt).
  Phần sau đầu tệp là phần tự do; ghi xưng hô giữ nguyên phần tự do.
- PD13 (Bổ sung QĐ614 (1)–(3), QĐ617): tệp luôn lưu đủ, không cắt lúc ghi; `MUC_GUI` 4.000 ký tự là mức GỬI AI của
  phần tự do, không phải trần lưu. Vượt mức thì `phan_gui` giữ nguyên chữ từ đầu phần tự do, cắt ở ký tự cuối còn vừa
  mức rồi thêm "…" (Đính chính Bổ sung QĐ614 (3), CDA PT-B01-0110 cách A – như cách hồ sơ của mã gốc cắt [:4000]) và trả
  số ký tự chưa gửi để lời dặn có 01 dòng báo (`loidan.nap_hoso`) – không cắt im lặng.
- Chưa có tệp → mặc định "bạn / tôi" (QĐ598 (2)). Lần mới nhất thắng; "gọi tôi là bạn" → về mặc định.
- Ghi nguyên tử (tệp tạm cùng thư mục rồi đổi tên 01 lần), thư mục quyền 700, tệp quyền 600 (như `bonao.khoi_tao`).
- Chữ cố định dạng mẫu `{Gọi}` / `{gọi}` / `{Xưng}` / `{xưng}` (Bổ sung QĐ598 (3)): `ghep_xungho` thay theo hồ sơ,
  mẫu viết hoa thì viết hoa chữ đầu. Bot trả lời khách (H09) không dùng hồ sơ này (Bổ sung QĐ598 (4)).
- 0.11.2 T11-05 (QĐ799; CDA KT-LV-MAYCHU phương án D, KT-QD799): đầu tệp thêm `lv_ben` (trai / phai), `lv_y` (0,06–0,94) –
  chỗ linh vật nổi của người đó, theo người không theo máy. Mọi lần ghi (xưng hô, chỗ linh vật) giữ mọi khóa khác của đầu tệp
  và phần tự do; đọc – sửa – ghi trong khóa riêng từng người, tệp tạm tên riêng mỗi lần. `doc` không trả 02 khóa này (không
  gửi AI).
"""
import math
import os
import re
import secrets
import threading
from pathlib import Path

from maychu.dulieu import ketnoi, muigio

TEN_THUMUC = "hoso"
MAC_DINH = {"goi": "bạn", "xung": "tôi"}
MAU = ("{Gọi}", "{gọi}", "{Xưng}", "{xưng}")
TOIDA_TIENG = 2      # CDA PT-XUNGHO mục 11.3: mỗi bên tối đa 02 tiếng, chỉ chữ cái
TOIDA_KYTU = 20
_TEN_TEP = re.compile(r"[0-9A-Za-z_-]{1,64}")
MUC_GUI = 4000         # Bổ sung QĐ614 (3): mức gửi AI của phần tự do – số đã chốt (phiếu PD13), không phải TẠM
DAU_CAT = "…"          # dấu cuối dòng đã rút
BEN_LV = ("trai", "phai")   # 0.11.2 T11-05: mép linh vật nổi (khóa trình duyệt igm360_lv_ben)
Y_LV = (0.06, 0.94)         # tâm linh vật theo phần chiều cao màn (khóa igm360_lv_y, lvnKep)
_KHOA_NGUOI: dict = {}      # tên tệp hồ sơ → threading.Lock: đọc – sửa – ghi 01 người không chen nhau
_KHOA = threading.Lock()


def thumuc_hoso(thumuc: Path | None = None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / TEN_THUMUC


def duong_hoso(nguoi_id: str, thumuc: Path | None = None) -> Path:
    """Đường tệp hồ sơ của 01 người; mã lạ (có `/`, `..`, ký tự ngoài chữ số – chữ cái) thì báo lỗi, không ra ngoài thư mục."""
    if not isinstance(nguoi_id, str) or not _TEN_TEP.fullmatch(nguoi_id):
        raise ValueError("mã người không hợp lệ")
    return thumuc_hoso(thumuc) / f"{nguoi_id}.md"


def kiem_tu(chu) -> str | None:
    """Chuẩn hóa 01 bên xưng hô: 01–02 tiếng, chỉ chữ cái, viết thường. Không hợp lệ → None."""
    if not isinstance(chu, str):
        return None
    tieng = chu.strip().lower().split()
    if not 1 <= len(tieng) <= TOIDA_TIENG or not all(t.isalpha() for t in tieng):
        return None
    kq = " ".join(tieng)
    return kq if len(kq) <= TOIDA_KYTU else None


def _tach(chu: str) -> tuple[dict, str]:
    """Tách đầu tệp (khóa: giá trị) và phần tự do. Không có đầu tệp → ({}, toàn bộ chữ)."""
    dong = chu.splitlines(keepends=True)
    if not dong or dong[0].strip() != "---":
        return {}, chu
    dau = {}
    for i in range(1, len(dong)):
        if dong[i].strip() == "---":
            return dau, "".join(dong[i + 1:])
        k, _, v = dong[i].partition(":")
        if k.strip():
            dau[k.strip()] = v.strip()
    return {}, chu   # thiếu dòng đóng: coi như không có đầu tệp


def doc(nguoi_id: str, thumuc: Path | None = None) -> dict:
    """{goi, xung, luc, tudo}. Chưa có tệp, tệp hỏng, trường sai khuôn → mặc định "bạn / tôi" cho trường đó."""
    try:
        chu = duong_hoso(nguoi_id, thumuc).read_text(encoding="utf-8")
    except (OSError, ValueError, UnicodeDecodeError):
        return {**MAC_DINH, "luc": None, "tudo": ""}
    dau, tudo = _tach(chu)
    goi, xung = kiem_tu(dau.get("goi")), kiem_tu(dau.get("xung"))
    return {"goi": goi or MAC_DINH["goi"], "xung": xung or MAC_DINH["xung"], "luc": dau.get("luc") or None, "tudo": tudo}


def _ghi_nguyen_tu(duong: Path, chu: str) -> None:
    goc = duong.parent
    goc.mkdir(parents=True, exist_ok=True)
    os.chmod(goc, 0o700)
    tam = goc / f".{duong.name}.{os.getpid()}.{secrets.token_hex(6)}.tam"   # T11-05: tên riêng mỗi lần ghi (02 luồng không đè)
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(chu)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tam, 0o600)
        os.replace(tam, duong)
    except BaseException:
        try:
            tam.unlink()
        except OSError:
            pass
        raise


def _khoa(duong: Path) -> threading.Lock:
    with _KHOA:
        return _KHOA_NGUOI.setdefault(duong.name, threading.Lock())


def _sua_dau(duong: Path, moi: dict) -> None:
    """T11-05: đọc – sửa – ghi đầu tệp trong khóa của người đó: khóa trong `moi` thay / thêm, mọi khóa khác và phần tự do
    giữ nguyên; goi, xung, luc đứng đầu như cũ. Gọi trong `with _khoa(duong)`."""
    try:
        dau, tudo = _tach(duong.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        dau, tudo = {}, ""
    dau.update(moi)
    thu_tu = [k for k in ("goi", "xung", "luc") if k in dau] + [k for k in dau if k not in ("goi", "xung", "luc")]
    _ghi_nguyen_tu(duong, "---\n" + "".join(f"{k}: {dau[k]}\n" for k in thu_tu) + "---\n" + tudo)


def ghi_xungho(nguoi_id: str, goi: str, xung: str, thumuc: Path | None = None) -> dict:
    """Ghi cách xưng hô đã học (lần mới nhất thắng); giữ phần tự do và mọi khóa khác của đầu tệp (T11-05: lv_ben, lv_y).
    Sai khuôn → ValueError, không ghi."""
    g, x = kiem_tu(goi), kiem_tu(xung)
    if not g or not x:
        raise ValueError("xưng hô sai khuôn")
    duong = duong_hoso(nguoi_id, thumuc)
    luc = muigio.gio_luu()
    with _khoa(duong):
        _sua_dau(duong, {"goi": g, "xung": x, "luc": luc})
    return {"goi": g, "xung": x, "luc": luc}


def kiem_vitri_lv(ben, y) -> dict | None:
    """T11-05: chỗ linh vật nổi đúng khuôn → {ben, y} (y làm tròn 04 số lẻ); mép ngoài trai / phai, y không phải số thật
    (chuỗi, đúng / sai, NaN, vô cực) hoặc ngoài 0,06–0,94 → None."""
    if ben not in BEN_LV or isinstance(y, bool) or not isinstance(y, (int, float)) or not math.isfinite(y):
        return None
    return {"ben": ben, "y": round(float(y), 4)} if Y_LV[0] <= y <= Y_LV[1] else None


def vitri_lv(nguoi_id: str, thumuc: Path | None = None) -> dict | None:
    """T11-05: chỗ linh vật nổi đã lưu của 01 người; chưa có, tệp hỏng, sai khuôn → None (giao diện giữ bản trình duyệt)."""
    try:
        dau, _ = _tach(duong_hoso(nguoi_id, thumuc).read_text(encoding="utf-8"))
        return kiem_vitri_lv(dau.get("lv_ben"), float(dau.get("lv_y", "")))
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def ghi_vitri_lv(nguoi_id: str, ben, y, thumuc: Path | None = None) -> dict:
    """T11-05 (QĐ799): ghi chỗ linh vật nổi (chỉ gọi khi thả); giữ xưng hô, mọi khóa khác và phần tự do. Sai khuôn →
    ValueError, không ghi."""
    v = kiem_vitri_lv(ben, y)
    if v is None:
        raise ValueError("chỗ linh vật sai khuôn")
    duong = duong_hoso(nguoi_id, thumuc)
    with _khoa(duong):
        _sua_dau(duong, {"lv_ben": v["ben"], "lv_y": repr(v["y"])})
    return v


def cua_nguoidung(nguoidung_id: str | None, thumuc: Path | None = None) -> dict:
    """Hồ sơ của người đăng nhập (F01 `nguoidung.id` → `nguoi_id` A18). Không rõ người → mặc định."""
    ma = ma_a18(nguoidung_id, thumuc)
    return doc(ma, thumuc) if ma else {**MAC_DINH, "luc": None, "tudo": ""}


def ma_a18(nguoidung_id: str | None, thumuc: Path | None = None) -> str | None:
    if not nguoidung_id:
        return None
    try:
        cn = ketnoi.mo("Baomat", thumuc)
    except Exception:  # noqa: BLE001 - chưa có tệp dữ liệu (bài kiểm, máy mới): dùng mặc định
        return None
    try:
        d = cn.execute("SELECT nguoi_id FROM nguoidung WHERE id = ?", (nguoidung_id,)).fetchone()
    except Exception:  # noqa: BLE001
        d = None
    finally:
        cn.close()
    return d[0] if d else None


def _hoa(chu: str) -> str:
    return chu[:1].upper() + chu[1:]


def ghep_xungho(chu: str, hoso: dict | None = None) -> str:
    """Thay mẫu xưng hô trong 01 chữ cố định theo hồ sơ (thiếu trường → mặc định). Chữ không có mẫu giữ nguyên."""
    if not isinstance(chu, str) or "{" not in chu:
        return chu
    h = hoso or {}
    goi, xung = h.get("goi") or MAC_DINH["goi"], h.get("xung") or MAC_DINH["xung"]
    return (chu.replace("{Gọi}", _hoa(goi)).replace("{gọi}", goi)
            .replace("{Xưng}", _hoa(xung)).replace("{xưng}", xung))


def co_mau(chu: str) -> bool:
    return isinstance(chu, str) and any(m in chu for m in MAU)


def phan_gui(hoso: dict | str | None, muc: int = MUC_GUI) -> dict:
    """PD13: phần tự do gửi AI. {tudo: chữ gửi (≤ `muc` ký tự), tong: số ký tự phần tự do, con: số ký tự chưa gửi}.

    Đính chính Bổ sung QĐ614 (3) (CDA PT-B01-0110 cách A, CPO B01-0110-CHOT; lỗi B01-0110 – bản rút theo bậc gửi 100 ký tự
    cho hồ sơ 4.001): không vượt mức → gửi nguyên; vượt → giữ nguyên chữ từ đầu phần tự do, cắt ở ký tự cuối còn vừa
    (`muc` − 01 cho dấu "…"), bỏ khoảng trắng cuối, thêm "…". Kết quả giống từng byte giữa các lần gọi (QĐ617).
    Trường gọi / xưng / lúc đặt không tính ở đây: luôn gửi đủ (Bổ sung QĐ614 (2)). Hàm không đọc, không ghi tệp."""
    goc = ((hoso.get("tudo") if isinstance(hoso, dict) else hoso) or "").strip()
    tong = len(goc)
    if tong <= muc:
        return {"tudo": goc, "tong": tong, "con": 0}
    cat = goc[:muc - len(DAU_CAT)].rstrip()
    return {"tudo": cat + DAU_CAT, "tong": tong, "con": tong - len(cat)}
