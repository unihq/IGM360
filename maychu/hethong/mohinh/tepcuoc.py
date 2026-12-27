"""T1210-15 (QĐ1111): tệp của cuộc trò chuyện – người dùng gửi, AI tạo – giữ tới khi cuộc bị xóa hẳn.

- Chỗ giữ `<dữ liệu>/tep_cuoc/<mã cuộc>/<mã tin>/`, ngoài `tam_luot/` nên AI không đọc được; vòng dọn 03 ngày của thư mục lượt không
  đụng tới. Giữ bằng liên kết cứng, tệp còn ở cả 02 chỗ chỉ tốn 01 lần dung lượng; ổ không cho liên kết thì chép.
- `_nho.<mã tệp>.json` cạnh tệp: kết quả đọc ở lượt gửi (`teptruoc`). `<mã cuộc>/_luot/<mã lượt>`: tệp rỗng, để xóa hẳn cuộc thì
  xóa được cả thư mục lượt (dòng việc nền chỉ giữ 24 giờ – QĐ348).
- Cuộc ở mục Đã xóa còn đủ tệp; xóa hẳn cuộc, tua lại thì hết tệp của đúng cuộc, đúng tin.
- T1210-16 (QĐ1119, QĐ1120): nhãn tệp (`tep_json`) hỏng thì chuông báo chủ cuộc, mỗi tệp 01 lần (`con_hong`, `thongbao.quet_tep_hong`);
  máy không tự xóa cuộc, tin.
"""
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import time
import unicodedata
from pathlib import Path

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import loidan

log = logging.getLogger("igm360")
THUMUC, LUOT = "tep_cuoc", "_luot"
_MA = re.compile(r"[0-9A-Za-z][0-9A-Za-z_-]{7,63}")
_MA_TEP = re.compile(r"[0-9a-f]{64}")
_DUOI = re.compile(r"\.[0-9a-z]{1,10}")


def ten_luu(ma: str, ten: str) -> str:
    """Tên tệp trên đĩa: mã tệp + đuôi tên gốc đã lọc (như trong thư mục lượt)."""
    duoi = Path(ten).suffix.lower()
    return ma + (duoi if _DUOI.fullmatch(duoi) else "")


def doc_json(tep_json) -> list[dict]:
    """`tep_json` của 01 tin → danh sách tệp; hỏng → trống."""
    try:
        ds = json.loads(tep_json) if isinstance(tep_json, str) else tep_json
    except ValueError:
        return []
    return [t for t in ds if isinstance(t, dict)] if isinstance(ds, list) else []


def cho(cuoc: str, tin: str | None = None, thumuc: Path | None = None) -> Path:
    """Thư mục giữ của cuộc, hoặc của 01 tin trong cuộc (không tạo)."""
    if any(not isinstance(m, str) or not _MA.fullmatch(m) for m in ((cuoc,) if tin is None else (cuoc, tin))):
        raise ValueError("mã cuộc, mã tin không hợp lệ")
    g = (thumuc or ketnoi.thumuc_dulieu()) / THUMUC / cuoc
    return g if tin is None else g / tin


def dat(nguon: Path, dich: Path) -> None:
    """Đặt `nguon` vào `dich` (thay bản cũ trong 01 bước): liên kết cứng, không được thì chép."""
    if dich.exists() and os.path.samefile(nguon, dich):
        return
    loidan.tao_thumuc(dich.parent)
    tam = dich.with_name(f".{secrets.token_hex(6)}.tam")
    try:
        try:
            os.link(nguon, tam)
        except OSError:
            shutil.copy2(nguon, tam)
        os.replace(tam, dich)
    finally:
        tam.unlink(missing_ok=True)


def tach(tep: Path) -> None:
    """Trước khi AI được phép sửa 01 tệp trong thư mục lượt: tách khỏi bản đang giữ để bản giữ không đổi theo."""
    if tep.is_file() and tep.stat().st_nlink > 1:
        tam = tep.with_name(f".{secrets.token_hex(6)}.tam")
        try:
            shutil.copy2(tep, tam)
            os.replace(tam, tep)
        finally:
            tam.unlink(missing_ok=True)


def _nguon(vai: str, t: dict, goc: Path) -> list[tuple[Path, str]]:
    """Các tệp của `t` trong thư mục lượt `goc` → [(tệp, tên giữ)]: tin hỏi = mọi tệp mở đầu bằng mã tệp (gốc, bản chữ, mục đã
    giải nén); tin AI = đúng tệp ghi trong `tep_json`."""
    from maychu.hethong.mohinh import trochuyen
    if not goc.is_dir():
        return []
    if vai == "ai":
        p = trochuyen._tep_trong(goc, t.get("ten"))
        return [(p, p.relative_to(goc.resolve()).as_posix())] if p and p.is_file() else []
    ma = t.get("ma_tep")
    if not isinstance(ma, str) or not _MA_TEP.fullmatch(ma):
        return []
    return [(p, p.name) for p in goc.glob(ma + "*") if p.is_file() and not p.is_symlink()]


def giu(cuoc: str, tin: str, vai: str, ds: list, ma_luot: str, thumuc: Path | None = None) -> bool | None:
    """Giữ tệp của 01 tin. Lỗi không làm hỏng tin, lượt: ghi nhật ký, vòng mỗi giờ (`dong_bo`) giữ bù khi thư mục lượt còn.
    Trả True đã giữ, False chưa giữ được, None dữ liệu của tin hỏng (làm lại cũng không được)."""
    try:
        goc = loidan.thumuc_luot(ma_luot, thumuc)
        for t in ds or []:
            for p, ten in _nguon(vai, t, goc):
                dat(p, cho(cuoc, tin, thumuc) / ten)
        return True
    except ValueError:
        log.warning("Tin có mã lượt hoặc mã tệp hỏng, không giữ được tệp")
        return None
    except OSError:
        log.warning("Chưa giữ được tệp của cuộc trò chuyện, vòng sau giữ bù", exc_info=True)
        return False


def ghi_luot(cuoc: str, ma_luot: str, thumuc: Path | None = None) -> None:
    try:
        (loidan.tao_thumuc(cho(cuoc, None, thumuc) / LUOT) / ma_luot).touch()
    except (OSError, ValueError):
        log.warning("Chưa ghi được mã lượt của cuộc trò chuyện", exc_info=True)


def tep_nguoi(cuoc: str, tin: str, t: dict, thumuc: Path | None = None) -> Path | None:
    """Tệp gốc người dùng gửi ở tin này, còn trên máy chủ."""
    ma = t.get("ma_tep")
    if not isinstance(ma, str) or not _MA_TEP.fullmatch(ma):
        return None
    try:
        p = cho(cuoc, tin, thumuc) / ten_luu(ma, str(t.get("ten") or ""))
        return p if p.is_file() and not p.is_symlink() else None
    except (OSError, ValueError):
        return None


def tep_ai(cuoc: str, tin: str, t: dict, thumuc: Path | None = None) -> Path | None:
    """Tệp AI tạo ghi ở tin này, còn ở chỗ giữ."""
    from maychu.hethong.mohinh import trochuyen
    try:
        g = cho(cuoc, tin, thumuc)
        p = trochuyen._tep_trong(g, t.get("ten")) if g.is_dir() else None
        return p if p and p.is_file() else None
    except (OSError, ValueError):
        return None


def _xoa(d: Path) -> None:
    if d.is_symlink():
        d.unlink()
    elif d.is_dir():
        shutil.rmtree(d)


def xoa_cuoc(cuoc: str, thumuc: Path | None = None) -> None:
    """Xóa mọi tệp của cuộc: thư mục lượt trước, chỗ giữ sau. Lỗi → ném lỗi, gọi lại thì làm tiếp phần còn sót."""
    g = cho(cuoc, None, thumuc)
    for m in (list((g / LUOT).iterdir()) if (g / LUOT).is_dir() else []):
        try:
            ds = loidan.thumuc_luot(m.name, thumuc), loidan.thumuc_duyet(m.name, thumuc)
        except ValueError:   # T1210-16: tên lượt hỏng không trỏ tới thư mục nào, vẫn xóa hết cuộc
            continue
        for d in ds:
            _xoa(d)
    _xoa(g)


def xoa_tin(cuoc: str, tin: str, thumuc: Path | None = None) -> None:
    _xoa(cho(cuoc, tin, thumuc))


def _thieu(cuoc: str, tin: str, vai: str, ds: list, thumuc) -> list[dict]:
    tim = tep_ai if vai == "ai" else tep_nguoi
    return [t for t in ds if tim(cuoc, tin, t, thumuc) is None]


def _dung_ma(p: Path, ma: str) -> bool:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest() == ma


def _giu_bu(hang: list, thumuc) -> tuple[int, int]:
    """Tin có tệp chưa giữ (gửi trước bản này, hoặc lúc gửi giữ lỗi) mà thư mục lượt còn → giữ. Tin hỏi không rõ lượt: tìm theo mã
    băm ghi ở chính tin, chỉ lấy tệp gốc – không lấy mục đã giải nén của người khác gửi cùng tệp. Trả (tin đã giữ, tin lỗi)."""
    from maychu.hethong.mohinh import luot
    thieu = [(tin, cuoc, vai, x, phu) for tin, cuoc, vai, tj, phu in hang if (x := _thieu(cuoc, tin, vai, doc_json(tj), thumuc))]
    tam = loidan.thumuc_tam(thumuc)
    if not thieu or not tam.is_dir():
        return 0, 0
    co = {p.name: p for d in tam.iterdir() if d.is_dir() and not d.is_symlink() and not d.name.startswith("_")
          for p in d.iterdir() if _MA_TEP.match(p.name) and p.is_file() and not p.is_symlink()}
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        luot_tin = {t: m for m, t in cn.execute("SELECT id, json_extract(ketqua_json, '$.tin_hoi_id') FROM viecnen WHERE loai = ?"
                                                " AND json_valid(ketqua_json) ORDER BY tao_luc DESC", (luot.LOAI,))}
    finally:
        cn.close()
    so = loi = 0
    for tin, cuoc, vai, ds, phu in thieu:
        try:
            ma = (json.loads(phu) if phu else {}).get("luot_goc") if vai == "ai" else luot_tin.get(tin)
        except (ValueError, AttributeError):
            ma = None
        if ma:
            dat_duoc = giu(cuoc, tin, vai, ds, ma, thumuc)
            so, loi = so + (dat_duoc is True), loi + (dat_duoc is False)
        if vai == "ai":
            continue
        for t in _thieu(cuoc, tin, vai, ds, thumuc):
            try:
                p = co.get(ten_luu(t["ma_tep"], str(t.get("ten") or "")))
                if p and _dung_ma(p, t["ma_tep"]):
                    dat(p, cho(cuoc, tin, thumuc) / p.name)
                    so += 1
            except (KeyError, ValueError, TypeError):
                continue
            except OSError:
                loi += 1
                log.warning("Chưa giữ được tệp của cuộc trò chuyện, vòng sau giữ bù", exc_info=True)
    return so, loi


# ---------------- T1210-16 (QĐ1119, QĐ1120): nhãn tệp hỏng ----------------
CA = "ca"   # cả danh sách tệp của tin hỏng, không đếm được từng tệp
_CAU_TIN = ("SELECT id, hoithoai_id, vai, tep_json, phu_json, luc FROM tinnhan WHERE tep_json IS NOT NULL AND vai IN ('nguoi', 'ai')"
            "{} ORDER BY luc, rowid")
_CAU_CUOC = "SELECT id, nguoidung_id, tieude, trangthai FROM hoithoai"


def _ten(t) -> str | None:
    """Tên hiện (phần cuối) của 01 mục trong `tep_json`; thiếu, trống → None."""
    ten = t.get("ten") if isinstance(t, dict) else None
    ten = re.split(r"[\\/]", ten)[-1].strip() if isinstance(ten, str) else ""
    return unicodedata.normalize("NFC", ten) if re.search(r"\w", ten) else None


def _da_cat(cuoc: str, tin: str, ten: str, thumuc) -> bool:
    try:
        os.stat(cho(cuoc, tin, thumuc) / ten)
        return True
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return False   # ổ bận → ném OSError: chưa rõ thì không báo, không đóng


def _luot_doc_duoc(phu) -> bool:
    try:
        loidan.thumuc_luot(json.loads(phu)["luot_goc"])
        return True
    except (ValueError, TypeError, LookupError):
        return False


def nhan_tin(cuoc: str, tin: str, vai: str, tj, phu, thumuc: Path | None = None) -> tuple[dict, set]:
    """Xét nhãn tệp của 01 tin → ({thứ tự | CA: tên | None} nhãn hỏng, {tên} nhãn lành). Chỉ xét nhãn: nhãn lành mà tệp không còn
    (hết hạn trước 0.12.10, khôi phục sao lưu) không phải hỏng."""
    from maychu.hethong.mohinh import trochuyen
    try:
        ds = json.loads(tj)
    except (ValueError, TypeError):
        ds = None
    if not isinstance(ds, list) or not ds:
        return {CA: None}, set()
    hong, lanh = {}, set()
    for i, t in enumerate(ds):
        ten = _ten(t)
        if ten is None:
            xau = True
        elif vai == "ai":
            xau = trochuyen._tep_trong(Path("_"), t["ten"]) is None or \
                not (_luot_doc_duoc(phu) or _da_cat(cuoc, tin, t["ten"], thumuc))
        else:
            xau = not (isinstance(t.get("ma_tep"), str) and _MA_TEP.fullmatch(t["ma_tep"]))
        if xau:
            hong[str(i)] = ten
        else:
            lanh.add(ten)
    return hong, lanh


DAI_GIO_MA = 10          # số ký tự đầu của mã tin, mã thông báo ghi giờ tới mili giây


def con_hong(hang: list, cuoc_tt: dict, moc: dict, thumuc: Path | None = None) -> dict:
    """Các tệp nhãn hỏng còn phải báo: {(mã tin, thứ tự | CA): {ten, vai, luc, cuoc}}. `hang` theo `_CAU_TIN`, `cuoc_tt` = {mã cuộc:
    (chủ, tên, trạng thái)}, `moc` = {(mã tin, thứ tự): (giờ, mã) của dòng báo đang mở}. Thôi báo khi cuộc ở mục Đã xóa, tin không
    còn, nhãn lành lại, tin sau trong cuộc có tệp lành cùng tên; không biết tên thì khi có tệp lành gửi vào cuộc sau lúc báo,
    riêng tin AI thì tính cả tệp lành AI tạo."""
    ra, theo = {}, {}
    for r in hang:
        if r[1] in cuoc_tt and cuoc_tt[r[1]][0] and cuoc_tt[r[1]][2] != "daxoa":
            theo.setdefault(r[1], []).append(r)
    for cuoc, ds in theo.items():
        sau, gui = set(), {"nguoi": ("", ""), "ai": ("", "")}   # tên tệp lành ở các tin sau; lần gần nhất có tệp lành: người gửi, AI tạo
        for tin, _, vai, tj, phu, luc in reversed(ds):
            hong, lanh = nhan_tin(cuoc, tin, vai, tj, phu, thumuc)
            if lanh and vai in gui:
                gui[vai] = max(gui[vai], ((luc or "")[:19], tin[:DAI_GIO_MA]))   # cùng giây thì so mili giây ghi ở đầu mã
            for so, ten in hong.items():
                if ten is None:
                    m = moc.get((tin, so))
                    het = bool(m) and (max(gui.values()) if vai == "ai" else gui["nguoi"]) > ((m[0] or "")[:19], m[1][:DAI_GIO_MA])
                else:
                    het = ten in sau
                if not het:
                    ra[(tin, so)] = {"ten": ten, "vai": vai, "luc": luc, "cuoc": cuoc}
            sau |= lanh
    return ra


def hong_dang_bao(moc: dict, cuoc: list[str], thumuc: Path | None = None) -> tuple[dict, dict]:
    """Lúc mở chuông: (`con_hong`, {mã cuộc: (chủ, tên, trạng thái)}) của các cuộc có dòng báo đang mở."""
    o = ",".join("?" * len(cuoc))
    cn = ketnoi.mo("Bot", thumuc)
    try:
        tt = {r[0]: r[1:] for r in cn.execute(f"{_CAU_CUOC} WHERE id IN ({o})", cuoc)}
        hang = cn.execute(_CAU_TIN.format(f" AND hoithoai_id IN ({o})"), cuoc).fetchall()
    finally:
        cn.close()
    return con_hong(hang, tt, moc, thumuc), tt


def dong_bo(thumuc: Path | None = None) -> dict:
    """Vòng mỗi giờ, TRƯỚC `loidan.don_tam_luot`: (1) giữ bù; (2) xóa phần sót của tin, cuộc không còn. Đang chờ kiểm sau cập nhật
    hoặc bảng cuộc trống (vd đang khôi phục dữ liệu) → không xóa gì. Trả {giu, xoa, loi}; `loi` > 0 → lượt này chưa dọn thư mục lượt."""
    from maychu.hethong import antoan
    goc = (thumuc or ketnoi.thumuc_dulieu()) / THUMUC
    # Liệt kê thư mục TRƯỚC khi đọc bảng: cuộc, tin tạo giữa chừng không bị coi là đã mất
    cay = {c.name: [d.name for d in c.iterdir()] for c in goc.iterdir() if c.is_dir() and _MA.fullmatch(c.name)} if goc.is_dir() else {}
    cn = ketnoi.mo("Bot", thumuc)
    try:
        song = {r[0]: r[1:] for r in cn.execute(_CAU_CUOC)}
        hang = cn.execute(_CAU_TIN.format("")).fetchall()
    finally:
        cn.close()
    so, loi = _giu_bu([r[:5] for r in hang], thumuc)
    kq = {"giu": so, "xoa": 0, "loi": loi}
    if not song or antoan.dang_cho_kiem(thumuc):
        return kq
    try:   # T1210-16: báo tệp nhãn hỏng; lỗi thì vẫn dọn
        from maychu.hethong.giamsat import thongbao
        thongbao.quet_tep_hong(lambda moc: con_hong(hang, song, moc, thumuc), thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa xét được nhãn tệp của cuộc trò chuyện, vòng sau xét lại", exc_info=True)
    tin_song, cu = {(r[1], r[0]) for r in hang}, time.time() - loidan.GIU_GIAY
    for cuoc, con in cay.items():
        try:
            if cuoc not in song:
                xoa_cuoc(cuoc, thumuc)
                kq["xoa"] += 1
                continue
            for d in con:
                if d == LUOT:
                    for m in (goc / cuoc / LUOT).iterdir():
                        try:
                            con_tm = loidan.thumuc_luot(m.name, thumuc).exists()
                        except ValueError:   # tên lượt hỏng: để lại tới khi xóa cuộc, vẫn dọn các tin khác
                            continue
                        if not con_tm and m.stat().st_mtime < cu:
                            m.unlink()
                elif (cuoc, d) not in tin_song:
                    xoa_tin(cuoc, d, thumuc)
                    kq["xoa"] += 1
        except (OSError, ValueError):   # tệp đang bị giữ (Windows): vòng sau làm tiếp
            log.warning("Chưa dọn được tệp của cuộc trò chuyện đã xóa", exc_info=True)
    return kq
