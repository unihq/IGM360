"""Hồ sơ theo người (Bổ sung QĐ598 (1), CDA PT-XUNGHO phương án A; phiếu dựng 0.11.0 PD07, PD09).

- 01 tệp / người: `<dữ liệu>/hoso/<mã A18>.md` (mã A18 = F01 `nguoi_id`), ngoài các bộ não, dùng chung mọi bộ não;
  0 bảng, 0 cột. Đầu tệp giữa 02 dòng `---`: `goi` (phần mềm gọi người dùng), `xung` (phần mềm tự xưng), `luc` (lúc đặt).
  Phần sau đầu tệp là phần tự do; ghi xưng hô giữ nguyên phần tự do.
- PD13 (Bổ sung QĐ614 (1)–(3), QĐ617): tệp luôn lưu đủ, không cắt lúc ghi; `MUC_GUI` 4.000 ký tự là mức GỬI AI của
  phần tự do, không phải trần lưu. Vượt mức thì `phan_gui` rút gọn theo bậc (dòng dài còn 100 → còn 60 ký tự → cùng lắm
  giữ các dòng đầu) và trả số ký tự chưa gửi để lời dặn có 01 dòng báo (`loidan.nap_hoso`) – không cắt im lặng.
- Chưa có tệp → mặc định "bạn / tôi" (QĐ598 (2)). Lần mới nhất thắng; "gọi tôi là bạn" → về mặc định.
- Ghi nguyên tử (tệp tạm cùng thư mục rồi đổi tên 01 lần), thư mục quyền 700, tệp quyền 600 (như `bonao.khoi_tao`).
- Chữ cố định dạng mẫu `{Gọi}` / `{gọi}` / `{Xưng}` / `{xưng}` (Bổ sung QĐ598 (3)): `ghep_xungho` thay theo hồ sơ,
  mẫu viết hoa thì viết hoa chữ đầu. Bot trả lời khách (H09) không dùng hồ sơ này (Bổ sung QĐ598 (4)).
"""
import os
import re
from pathlib import Path

from maychu.dulieu import ketnoi, muigio

TEN_THUMUC = "hoso"
MAC_DINH = {"goi": "bạn", "xung": "tôi"}
MAU = ("{Gọi}", "{gọi}", "{Xưng}", "{xưng}")
TOIDA_TIENG = 2      # CDA PT-XUNGHO mục 11.3: mỗi bên tối đa 02 tiếng, chỉ chữ cái
TOIDA_KYTU = 20
_TEN_TEP = re.compile(r"[0-9A-Za-z_-]{1,64}")
MUC_GUI = 4000         # Bổ sung QĐ614 (3): mức gửi AI của phần tự do – số đã chốt (phiếu PD13), không phải TẠM
BAC_RUT = (100, 60)    # bậc rút dòng dài trước khi phải bỏ dòng (cùng cách rút theo bậc CDA phiếu 18 mục 7.3 dẫn)
DAU_CAT = "…"          # dấu cuối dòng đã rút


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
    tam = goc / f".{duong.name}.{os.getpid()}.tam"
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


def ghi_xungho(nguoi_id: str, goi: str, xung: str, thumuc: Path | None = None) -> dict:
    """Ghi cách xưng hô đã học (lần mới nhất thắng); giữ phần tự do. Sai khuôn → ValueError, không ghi."""
    g, x = kiem_tu(goi), kiem_tu(xung)
    if not g or not x:
        raise ValueError("xưng hô sai khuôn")
    duong = duong_hoso(nguoi_id, thumuc)
    try:
        _, tudo = _tach(duong.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        tudo = ""
    luc = muigio.gio_luu()
    _ghi_nguyen_tu(duong, f"---\ngoi: {g}\nxung: {x}\nluc: {luc}\n---\n{tudo}")
    return {"goi": g, "xung": x, "luc": luc}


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

    Không vượt mức → gửi nguyên. Vượt → hạ dần theo bậc, dừng ở bậc đầu tiên vừa mức: (1) mỗi dòng dài hơn 100 ký tự
    rút còn 100 + "…"; (2) còn 60 + "…"; (3) bậc cuối: giữ các dòng đầu (đã rút 60) tới khi vừa mức, bỏ dòng sau.
    `con` = ký tự của bản gốc không tới AI (phần bị rút + dòng bị bỏ) – lời dặn báo số này. Trường gọi / xưng / lúc đặt
    không tính ở đây: luôn gửi đủ (Bổ sung QĐ614 (2)). Hàm không đọc, không ghi tệp."""
    goc = ((hoso.get("tudo") if isinstance(hoso, dict) else hoso) or "").strip()
    tong = len(goc)
    if tong <= muc:
        return {"tudo": goc, "tong": tong, "con": 0}
    dong = goc.split("\n")

    def rut(tran):
        ra, gui = [], []
        for d in dong:
            if len(d) <= tran:
                ra.append(d)
                gui.append(len(d))
            else:
                g = d[:tran].rstrip()
                ra.append(g + DAU_CAT)
                gui.append(len(g))
        return ra, gui

    for tran in BAC_RUT:
        ra, gui = rut(tran)
        chu = "\n".join(ra)
        if len(chu) <= muc:
            return {"tudo": chu, "tong": tong, "con": tong - sum(gui) - (len(dong) - 1)}
    ra, gui = rut(BAC_RUT[-1])
    giu, dai = 0, -1
    for d in ra:
        if dai + 1 + len(d) > muc:
            break
        dai += 1 + len(d)
        giu += 1
    chu = "\n".join(ra[:giu])
    return {"tudo": chu, "tong": tong, "con": tong - sum(gui[:giu]) - max(giu - 1, 0)}
