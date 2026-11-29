"""F35 Trò chuyện (ngày 06): anh hỏi, Cổng AI trả lời; lưu H07 cuộc trò chuyện, H08 từng tin (chỉ ghi thêm).

Mỗi lượt gửi kèm các tin trước của cùng cuộc trò chuyện (tối đa khoảng 24.000 chữ gần nhất). Tin AI ghi
`nhatky_ai_id` (G04) để truy được nguồn AI, tiền. Không có nguồn AI dùng được thì ghi 01 tin hệ thống nêu lý do.

N0 (QĐ344, QĐ347, QĐ350; kế hoạch Kehoach_Luot_Chaynen mục 2, 8): `bat_luot` ghi tin hỏi rồi trả ngay, lượt chạy nền
(`luot.py`, 01 dòng G02); `gui` (đường đồng bộ cũ, không người nghe) mở lượt rồi chờ xong, trả như trước.
Tin trả lời ghi `trangthai` (`xong`, `dung`) và `tra_loi_cho` = mã tin hỏi; tin hệ thống lỗi cũng ghi `tra_loi_cho` (C1).

0.11.0 P6 (T04; QĐ440, QĐ458, QĐ459, QĐ460; phiếu dựng PD16–PD20): tệp tải lên (`TepCho`, đường A04) nằm chờ ở
`tam_luot/_cho/<mã A18>/<băm>`; `bat_luot` tạo thư mục lượt `tam_luot/<mã lượt>/`, chuyển tệp vào, ghi H08 `tep_json` của tin
hỏi; luồng lượt bóc chữ (`docchu`, bản chữ đặt cạnh tệp gốc) rồi ghép danh sách tệp (Claude tự mở) và chữ chèn (Codex, cắt
100.000 ký tự / tệp) trước khi gọi `congai.goi`.
"""
import hashlib
import json
import logging
import os
import re
import tempfile
import threading
from pathlib import Path
from urllib.parse import unquote

from maychu.dulieu import muigio
from maychu.dulieu import hoso, ketnoi, maso, timchu
from maychu.hethong.mohinh import congai, docchu, kynang, loidan, luot

log = logging.getLogger("igm360.trochuyen")

GIU_CHU = 24_000
# Bổ sung QĐ598 lần 2 (phương án B, CDA phiếu 17 mục 11.5): nhãn vai TRUNG TÍNH, không đại từ – cách xưng chỉ do dòng
# hồ sơ trong lời dặn quyết; giữ mục đích QĐ221 (nhãn không kéo AI xưng sai), lịch sử giống nhau giữa các lượt.
VAI_CHU = {"nguoi": "Người dùng", "ai": "Trợ lý"}
NOI_HOI_TIEP = "Câu hỏi tiếp:"
# Bổ sung QĐ598 (2), F04 CDA đã chốt: AI nhận ra cách xưng mới thì chèn khối ẩn; máy chủ kiểm rồi ghi hồ sơ, bỏ khối
# trước khi lưu tin (0 lượt AI thêm, không dò mẫu chữ ở máy chủ). Khối thiếu dấu đóng (câu bị cắt) cũng bỏ tới hết chữ.
KHOI_XUNGHO = re.compile(r"[ \t]*<!--IGM360_XUNGHO(.*?)(?:-->|\Z)\n?", re.S)
TRUONG_XUNGHO = {"goi", "xung"}
CAT_CODEX = 100_000   # QĐ460 (M1): chữ 01 tệp chèn cho Codex cắt đúng 100.000 ký tự + câu báo cắt (PD19)
_MA_TEP = re.compile(r"[0-9a-f]{64}")   # PD17: tên lưu = băm SHA-256 của thân tệp
_DUOI = re.compile(r"\.[0-9a-z]{1,10}")


class DangTraLoi(Exception):
    """Cuộc đang có lượt trả lời chưa xong (đường đồng bộ): API trả 409 (CDA SOAT-N0-2 N2)."""


class ChoCapNhat(Exception):
    """QĐ347 H1: phần mềm đang chờ cập nhật – không mở lượt, không ghi tin; câu báo `luot.CHU_CHO_CAPNHAT` (QĐ352)."""


def _bay_gio() -> str:
    return muigio.gio_luu()


def _ghi_tin(cn, hoithoai_id: str, vai: str, noidung: str, nhatky_ai_id=None, *, ma: str | None = None,
             trangthai: str | None = None, tra_loi_cho: str | None = None, phu: dict | None = None,
             tep: list | None = None) -> dict:
    """Hàm ghi H08 duy nhất (thiết kế 0.8 Q5). Y40b L1: tin + bảng nối + bảng ảo + `cap_nhat_luc` trong 01 giao dịch; người gọi
    chưa mở giao dịch thì hàm tự mở `BEGIN IMMEDIATE`, lỗi ở bước nào thì `ROLLBACK` (không còn tin thiếu chỉ mục).
    N0: `ma` (mã tin định sẵn, để G02 ghi trước tin hỏi), `trangthai`, `tra_loi_cho`, `phu` (H08 `phu_json`, QĐ350).
    0.11.0 PD17: `tep` = tệp đính kèm của tin hỏi [{ma_tep, ten, co}] → H08 `tep_json` (cột có sẵn, 0 cột mới)."""
    t = {"id": ma or maso.tao(), "hoithoai_id": hoithoai_id, "vai": vai, "noidung": noidung, "nhatky_ai_id": nhatky_ai_id,
         "luc": _bay_gio(), "trangthai": trangthai, "tra_loi_cho": tra_loi_cho, "phu": phu}
    if tep:
        t["tep"] = tep
    tu_mo = not cn.in_transaction
    if tu_mo:
        cn.execute("BEGIN IMMEDIATE")
    try:
        cn.execute("INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, nhatky_ai_id, luc, trangthai, tra_loi_cho, phu_json,"
                   " tep_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (t["id"], hoithoai_id, vai, noidung, nhatky_ai_id, t["luc"], trangthai, tra_loi_cho,
                    json.dumps(phu, ensure_ascii=False) if phu else None,
                    json.dumps(tep, ensure_ascii=False) if tep else None))
        timchu.ghi_tin(cn, t["id"], noidung)   # 0.8.0 (QĐ229): chỉ mục tìm chữ cùng giao dịch
        cn.execute("UPDATE hoithoai SET cap_nhat_luc = ? WHERE id = ?", (t["luc"], hoithoai_id))
        if tu_mo:
            cn.execute("COMMIT")
    except Exception:
        if tu_mo:
            cn.execute("ROLLBACK")
        raise
    return t


def _cua(cn, hoithoai_id: str, nguoidung_id: str) -> bool:
    return bool(cn.execute("SELECT 1 FROM hoithoai WHERE id = ? AND nguoidung_id = ?", (hoithoai_id, nguoidung_id)).fetchone())


# ---------------- 0.11.0 P6: tệp đính kèm (PD17–PD20) ----------------
def ten_tep(v: str | None) -> str:
    """Tên tệp gửi ở đầu báo `x-ten-tep` (giao diện mã hóa kiểu địa chỉ web): giải mã, bỏ phần thư mục (`../`, `\\`), bỏ ký
    tự điều khiển, tối đa 255 ký tự. Chỉ để hiện và ghi `tep_json` – tên lưu trên đĩa luôn là băm."""
    if not v:
        return ""
    try:
        v = v.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    v = re.split(r"[\\/]", unquote(v))[-1]
    v = "".join(c for c in v if c >= " " and c != "\x7f").strip()
    return "" if v in (".", "..") else v[:255]


def _ma_cho(nguoidung_id: str, thumuc=None) -> str:
    return hoso.ma_a18(nguoidung_id, thumuc) or nguoidung_id   # chưa nối sổ người A18 (máy cũ): theo mã người dùng F01


class TepCho:
    """PD17: nhận 01 tệp tải lên (thân yêu cầu gửi thẳng – QĐ429, 0 multipart, 0 thư viện; không mức tối đa dung lượng,
    số tệp, loại tệp – QĐ458). Đọc từng khối ghi thẳng ra đĩa, băm cùng lúc; xong thì đổi tên thành `<băm>` trong
    `tam_luot/_cho/<mã A18>/` (theo người – 02 lượt cùng tệp không giành nhau) + tệp `<băm>.json` giữ tên gốc, cỡ."""

    def __init__(self, nguoidung_id: str, thumuc=None):
        self.thumuc = loidan.tao_thumuc(loidan.thumuc_cho(_ma_cho(nguoidung_id, thumuc), thumuc))
        fd, ten = tempfile.mkstemp(prefix=".tai_", dir=self.thumuc)
        self.f, self.tam, self.bam, self.co = os.fdopen(fd, "wb"), Path(ten), hashlib.sha256(), 0

    def ghi(self, khoi: bytes) -> None:
        if khoi:
            self.f.write(khoi)
            self.bam.update(khoi)
            self.co += len(khoi)

    def xong(self, ten: str) -> dict:
        self.f.close()
        ma = self.bam.hexdigest()
        os.replace(self.tam, self.thumuc / ma)
        fd, tam = tempfile.mkstemp(prefix=".tai_", dir=self.thumuc)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"ten": ten, "co": self.co}, f, ensure_ascii=False)
        os.replace(tam, self.thumuc / f"{ma}.json")
        return {"ma_tep": ma, "ten": ten, "co": self.co}

    def huy(self) -> None:
        try:
            self.f.close()
        finally:
            try:
                self.tam.unlink()
            except OSError:
                pass   # tệp bị giữ (Windows): `loidan.don_tam_luot` dọn sau 03 ngày (G03)


def _tep_cho(nguoidung_id: str, ds: list | None, thumuc=None) -> list[dict]:
    """Kiểm các mã tệp gửi kèm tin (A31) còn ở chỗ chờ của đúng người; thiếu 01 tệp → ValueError (400), 0 tệp bị chuyển."""
    if not ds:
        return []
    goc, ra, da = loidan.thumuc_cho(_ma_cho(nguoidung_id, thumuc), thumuc), [], set()
    hs = hoso.cua_nguoidung(nguoidung_id, thumuc)
    for ma in ds:
        if not isinstance(ma, str) or not _MA_TEP.fullmatch(ma):
            raise ValueError(hoso.ghep_xungho(docchu.CHU_DINHKEM["mat_tep"], hs))
        if ma in da:
            continue
        try:
            tt = json.loads((goc / f"{ma}.json").read_text(encoding="utf-8"))
            if not (goc / ma).is_file():
                raise OSError(ma)
        except (OSError, ValueError):
            raise ValueError(hoso.ghep_xungho(docchu.CHU_DINHKEM["mat_tep"], hs)) from None
        da.add(ma)
        ten = str(tt.get("ten") or ma)
        duoi = Path(ten).suffix.lower()
        ra.append({"ma_tep": ma, "ten": ten, "co": int(tt.get("co") or 0),
                   "tep": ma + (duoi if _DUOI.fullmatch(duoi) else ""), "_tu": goc / ma, "_tt": goc / f"{ma}.json"})
    return ra


def _chuyen_tep(ds: list[dict], thu_muc_luot: Path) -> None:
    """Chuyển tệp chờ vào thư mục lượt (tên = băm + đuôi tệp gốc đã lọc – PD16, PD17)."""
    for t in ds:
        os.replace(t["_tu"], thu_muc_luot / t["tep"])
        try:
            t["_tt"].unlink()
        except OSError:
            pass


def _chuan_bi_tep(ds: list[dict], thu_muc_luot: Path) -> dict | None:
    """PD18–PD20: bóc chữ Word / Excel / PDF (bản chữ `<băm>.chu.txt` đặt cạnh tệp gốc), ghép {ds, chen}:
    `ds` – danh sách tệp cho Claude (tự mở trong thư mục lượt); `chen` – chữ tệp chèn vào câu cho Codex, mỗi tệp cắt đúng
    100.000 ký tự + câu báo cắt. Lỗi 01 tệp không làm hỏng lượt (docchu luôn trả câu báo)."""
    if not ds:
        return None
    C = docchu.CHU_DINHKEM
    dong, chen = [C["ds_dau"]], []
    for t in ds:
        p = thu_muc_luot / t["tep"]
        kq = docchu.boc(p, t["ten"]) if docchu.la_tep_boc(p) else None
        ban_chu = None
        if kq is not None:
            chu, bao = kq["chu"], kq["bao"]
            if chu:
                ban_chu = t["ma_tep"] + ".chu.txt"
                try:
                    (thu_muc_luot / ban_chu).write_text(chu, encoding="utf-8")
                except OSError:
                    ban_chu = None
        else:
            chu, bao = docchu.doc_chu_thuong(p, CAT_CODEX + 1), []
        dong.append(C["ds_dong"].format(ten=t["ten"], tep=t["tep"]) + (C["ds_ban_chu"].format(tep=ban_chu) if ban_chu else ""))
        dong += ["  " + b for b in bao]
        khoi = [C["chen_dau"].format(ten=t["ten"])]
        if chu:
            khoi.append(chu[:CAT_CODEX])
            if len(chu) > CAT_CODEX:
                khoi.append(C["cat_codex"].format(ten=t["ten"]))
        elif not bao:
            khoi.append(C["chen_khong_chu"])
        khoi += bao
        chen.append("\n".join(khoi))
    return {"ds": "\n".join(dong), "chen": "\n\n".join(chen)}


def bat_luot(hoithoai_id: str | None, nguoidung_id: str, noidung: str, thumuc=None, mohinh_id: str | None = None,
             nghe: bool = True, tep: list | None = None) -> dict:
    """Mở 01 lượt: ghi G02 `dangchay` → tin hỏi (thứ tự CDA (4)) rồi chạy nền, trả ngay {hoithoai_id, hoi, luot_id}.
    `nghe`: lượt có người nghe (trang mở luồng sự kiện) thì đọc dần đầu ra CLI. Cuộc đang có lượt chạy thì trả lượt đó.
    0.11.0 PD16, PD17: `tep` = mã tệp đã tải lên (A04) → tạo thư mục lượt, chuyển tệp vào, ghi `tep_json` của tin hỏi."""
    from maychu.hethong import capnhat
    noidung = (noidung or "").strip()
    if not noidung:
        raise ValueError("Chưa có nội dung")
    if capnhat.dang_cho():   # QĐ347 H1: 0 dòng G02, 0 tin
        raise ChoCapNhat(hoso.ghep_xungho(luot.CHU_CHO_CAPNHAT, hoso.cua_nguoidung(nguoidung_id, thumuc)))   # QĐ598 mẫu
    ds_tep = _tep_cho(nguoidung_id, tep, thumuc)   # PD17: thiếu tệp → 400 trước khi mở lượt
    if hoithoai_id is not None:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            if not _cua(cn, hoithoai_id, nguoidung_id):
                raise PermissionError("Không có cuộc trò chuyện này")
        finally:
            cn.close()
        dang = luot.dang_chay_cua(hoithoai_id)
        if dang:
            return {"hoithoai_id": hoithoai_id, "hoi": None, "luot_id": dang, "trung": True}
    moi = hoithoai_id is None
    hoithoai_id = hoithoai_id or maso.tao()
    lt = luot.Luot(maso.tao(), hoithoai_id, nguoidung_id)
    tin_hoi_id = maso.tao()
    luot.vao_so(lt)   # S1: vào sổ TRƯỚC khi ghi G02
    try:
        cu = luot.mo_g02(lt.id, hoithoai_id, tin_hoi_id, thumuc)
    except BaseException:
        luot.roi_so(lt, giu=False)
        raise
    if cu:   # cuộc đã có lượt chạy (01 lượt/cuộc): bỏ lượt mới khỏi sổ ngay (SOAT-SUA-H2)
        luot.roi_so(lt, giu=False)
        return {"hoithoai_id": hoithoai_id, "hoi": None, "luot_id": cu, "trung": True}
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if ds_tep:   # PD16: thư mục lượt tạo ở đây (trước khi lượt chạy); PD17: tệp chờ chuyển vào
            _chuyen_tep(ds_tep, loidan.tao_thumuc(loidan.thumuc_luot(lt.id, thumuc)))
        try:   # PD31 (QĐ616 D): chép kỹ năng `dung` vào `<thư mục lượt>/_kynang/` – lỗi chép không làm hỏng lượt
            kynang.chep_vao_luot(loidan.thumuc_luot(lt.id, thumuc), thumuc)
        except Exception:  # noqa: BLE001
            log.warning("Chưa chép được kỹ năng vào thư mục lượt", exc_info=True)
        cn.execute("BEGIN IMMEDIATE")   # Y40b L1: tạo cuộc (nếu mới) + tin hỏi + chỉ mục: 01 giao dịch
        if moi:
            bay = _bay_gio()
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, ?, 'dung', ?, ?)", (hoithoai_id, nguoidung_id, noidung[:80], bay, bay))
        truoc = cn.execute("SELECT vai, noidung FROM tinnhan WHERE hoithoai_id = ? AND vai IN ('nguoi', 'ai') ORDER BY luc, rowid",
                           (hoithoai_id,)).fetchall()
        hoi = _ghi_tin(cn, hoithoai_id, "nguoi", noidung, ma=tin_hoi_id,
                       tep=[{k: t[k] for k in ("ma_tep", "ten", "co")} for t in ds_tep])
        cn.execute("COMMIT")
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        luot.dong_g02(lt.id, "hong", "ghi tin hỏi lỗi", thumuc)   # không để dòng G02 treo
        luot.roi_so(lt, giu=False)
        raise
    finally:
        cn.close()
    lich_su = "\n\n".join(f"{VAI_CHU[v]}: {n}" for v, n in truoc)[-GIU_CHU:]
    cau = (f"Các lượt trước của cuộc trò chuyện:\n{lich_su}\n\n{NOI_HOI_TIEP}\n{noidung}" if lich_su else noidung)
    if nghe:
        lt.nghe = congai.Nghe(lt.phat)
    lt.phat("bat_dau", luot_id=lt.id, hoithoai_id=hoithoai_id)
    lt.luong = threading.Thread(target=_chay_luot, args=(lt, hoi, cau, mohinh_id, thumuc, ds_tep), daemon=True,
                                name="igm360-luot-" + lt.id)
    lt.luong.start()
    return {"hoithoai_id": hoithoai_id, "hoi": hoi, "luot_id": lt.id}


def _tach_khoi_xungho(chu: str) -> tuple[str, dict | None]:
    """PD08: bỏ MỌI khối `<!--IGM360_XUNGHO {json}-->` khỏi chữ; trả (chữ đã bỏ khối, {goi, xung} của khối hợp lệ cuối
    cùng hoặc None). Hợp lệ = JSON object đúng 02 trường `goi`, `xung`, mỗi bên 01–02 tiếng chỉ chữ cái (CDA 11.3);
    khối hỏng, trường lạ, thiếu trường → bỏ khối, không ghi. Chữ không có khối → trả nguyên chữ."""
    if not isinstance(chu, str) or "<!--IGM360_XUNGHO" not in chu:
        return chu, None
    moi = None
    for m in KHOI_XUNGHO.finditer(chu):
        try:
            o = json.loads(m.group(1).strip())
        except ValueError:
            continue
        if not isinstance(o, dict) or set(o) != TRUONG_XUNGHO:
            continue
        goi, xung = hoso.kiem_tu(o.get("goi")), hoso.kiem_tu(o.get("xung"))
        if goi and xung:
            moi = {"goi": goi, "xung": xung}
    return KHOI_XUNGHO.sub("", chu).rstrip(), moi


def _hoc_xungho(chu: str, nguoidung_id: str | None, thumuc=None) -> tuple[str, dict | None]:
    """PD08: máy chủ kiểm khối rồi ghi hồ sơ (lần mới nhất thắng); lỗi ghi hồ sơ không làm hỏng lượt."""
    chu, moi = _tach_khoi_xungho(chu)
    if moi is None:
        return chu, None
    ma = hoso.ma_a18(nguoidung_id, thumuc)
    if not ma:
        return chu, None
    try:
        return chu, {k: v for k, v in hoso.ghi_xungho(ma, moi["goi"], moi["xung"], thumuc).items() if k != "luc"}
    except (OSError, ValueError):
        return chu, None


def _tra_loi(kq: dict, hoithoai_id: str, tin_hoi_id: str, thumuc=None, nguoidung_id: str | None = None) -> dict:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if kq.get("chan_congcu"):   # PD35 (CDA SOAT-P9-MA-KQ C1): đúng câu QĐ700, không lý do nguồn / gợi ý Mô hình AI
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"], trangthai="loi", tra_loi_cho=tin_hoi_id)
        if "loi" in kq:
            ly = "; ".join(f"{b['nguon']}: {b['lydo']}" for b in kq["bo_qua"])
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"] + (f" ({ly})" if ly else "") + ". Mở mục Mô hình AI để kiểm nguồn AI.",
                            trangthai="loi", tra_loi_cho=tin_hoi_id)
        chu, xungho = _hoc_xungho(kq["chu"], nguoidung_id, thumuc)   # PD08: bỏ khối ẩn TRƯỚC khi lưu tin
        tl = _ghi_tin(cn, hoithoai_id, "ai", chu, kq["nhatky_ai_id"], trangthai="xong", tra_loi_cho=tin_hoi_id)
        if xungho:
            tl["xungho"] = xungho   # giao diện đổi chữ theo cách xưng vừa học (PD09)
        tl["nguon"], tl["nguon_id"] = kq["nguon"], kq.get("nguon_id")   # Z10a: giao diện đặt chữ theo mã nguồn
        tl["mohinh_id"], tl["mohinh"], tl["ghim_hong"] = kq.get("mohinh_id"), kq.get("mohinh"), kq.get("ghim_hong")
        tl["md_hong"] = kq.get("md_hong")   # Y36c: lượt thường đã sang hãng khác vì mô hình mặc định hết hạn mức
        tl["mohinh_bao"] = kq.get("mohinh_bao")   # Y31c S4: mô hình công cụ báo về
        tl["ghim_khoa"] = kq.get("ghim_khoa")     # 0.7.6: khóa ghim chuẩn, giao diện lưu lại thay dạng cũ
        tl["chay_tk"], tl["du_phong"] = kq.get("chay_tk"), kq.get("du_phong")   # QĐ189: chỉ hiện khi rê chuột
        return tl
    finally:
        cn.close()


def _chay_luot(lt, hoi: dict, cau: str, mohinh_id, thumuc, ds_tep: list | None = None) -> None:
    """Luồng nền của 01 lượt. Ghi tin đúng 01 lần (CDA (3)), rồi mới đóng G02 (CDA (4)), rồi rời sổ (S1)."""
    tok = congai._NGHE.set(lt.nghe) if lt.nghe is not None else None
    try:
        try:
            tep_goi = _chuan_bi_tep(ds_tep, loidan.thumuc_luot(lt.id, thumuc)) if ds_tep else None   # PD18–PD20
            kq = congai.goi(cau, thumuc=thumuc, loai_viec="trochuyen", nguoi_id=hoso.ma_a18(lt.nguoidung_id, thumuc),
                            ma_luot=lt.id, tep=tep_goi, cau_kn=hoi.get("noidung"),   # PD34: chọn kỹ năng theo câu hỏi mới
                            hoithoai_id=lt.hoithoai_id, mohinh_id=mohinh_id)   # PD35: nguồn chuông   # CDA (1): không viecnen_id; PD10, PD11
        except congai.DaDung as e:   # nền TC46: ghi phần chữ đã có
            cn = ketnoi.mo("Bot", thumuc)
            try:
                tl = _ghi_tin(cn, lt.hoithoai_id, "ai", _tach_khoi_xungho(lt.nghe.chu_da_co() if lt.nghe else "")[0],
                              trangthai="dung", tra_loi_cho=hoi["id"])   # PD08: lượt dừng giữa chừng không ghi hồ sơ
            finally:
                cn.close()
            chan = isinstance(e, congai.ChanCongCu)   # PD35: máy chủ dừng vì công cụ lạ – F04 chặn đã ghi ở `congai`
            # CDA SOAT-P9-MA-KQ C2: máy chủ dừng vì an toàn → G02 'hong' + câu QĐ700 ('huy' chỉ khi người dùng bấm Dừng)
            luot.dong_g02(lt.id, "hong" if chan else "huy", str(e) if chan else None, thumuc=thumuc)
            if not chan:
                from maychu.hethong import nhatky
                nhatky.ghi(luot.LOAI, "dung_luot", "dừng 01 lượt trò chuyện", nguoi_id=lt.nguoidung_id, thumuc=thumuc)
            lt.ket_qua = {"hoithoai_id": lt.hoithoai_id, "hoi": hoi, "tra_loi": tl}
            lt.phat("dung", tra_loi=tl, **({"ly_do": str(e)} if chan else {}))
            return
        tl = _tra_loi(kq, lt.hoithoai_id, hoi["id"], thumuc, lt.nguoidung_id)
        ly_g02 = (kq["loi"] if kq.get("chan_congcu") else "không nguồn AI nào trả lời") if "loi" in kq else None   # C1
        luot.dong_g02(lt.id, "hong" if "loi" in kq else "xong", ly_g02, thumuc)
        lt.ket_qua = {"hoithoai_id": lt.hoithoai_id, "hoi": hoi, "tra_loi": tl}
        lt.phat("xong", tra_loi=tl)
    except BaseException as e:  # noqa: BLE001 - lỗi không lường trước: đóng G02, báo trang tải lại cuộc
        lt.loi_ngoai = e
        try:
            luot.dong_g02(lt.id, "hong", "lỗi khi chạy lượt", thumuc)
        except Exception:  # noqa: BLE001
            pass
        lt.phat("loi")
    finally:
        if tok is not None:
            congai._NGHE.reset(tok)
        luot.roi_so(lt)   # S1: rời sổ SAU khi đã đóng G02


def gui(hoithoai_id: str | None, nguoidung_id: str, noidung: str, thumuc=None, mohinh_id: str | None = None,
        tep: list | None = None) -> dict:
    """Đường đồng bộ (không người nghe): mở lượt rồi chờ xong, trả {hoithoai_id, hoi, tra_loi} như trước N0.
    `mohinh_id`: mô hình anh ghim cho cuộc này (GĐ 1 trình duyệt nhớ, gửi kèm mỗi tin; QĐ180). `tep`: PD17."""
    kq = bat_luot(hoithoai_id, nguoidung_id, noidung, thumuc, mohinh_id, nghe=False, tep=tep)
    lt = luot.lay(kq["luot_id"], nguoidung_id)
    if lt is None or kq.get("trung"):
        raise DangTraLoi(hoso.ghep_xungho("AI đang trả lời câu hỏi trước. {Gọi} gửi câu mới khi câu trả lời xong",   # QĐ358 (N2 câu 1)
                                          hoso.cua_nguoidung(nguoidung_id, thumuc)))   # không dấu chấm cuối; QĐ598 mẫu
    lt.luong.join()
    if lt.loi_ngoai is not None:
        raise lt.loi_ngoai
    return lt.ket_qua


def danh_sach(nguoidung_id: str, thumuc=None) -> list[dict]:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return [dict(zip(("id", "tieude", "cap_nhat_luc"), r)) for r in cn.execute(
            "SELECT id, tieude, cap_nhat_luc FROM hoithoai WHERE nguoidung_id = ? AND loai = 'troly'"
            " ORDER BY cap_nhat_luc DESC LIMIT 100", (nguoidung_id,))]
    finally:
        cn.close()


def _doc_phu(chu: str | None) -> dict | None:
    try:
        o = json.loads(chu) if chu else None
    except ValueError:
        return None
    return o if isinstance(o, dict) else None


def xem(hoithoai_id: str, nguoidung_id: str, thumuc=None) -> dict | None:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if not _cua(cn, hoithoai_id, nguoidung_id):
            return None
        tin = [dict(zip(("id", "vai", "noidung", "nhatky_ai_id", "luc", "trangthai"), r[:6]), phu=_doc_phu(r[6])) for r in cn.execute(
            "SELECT id, vai, noidung, nhatky_ai_id, luc, trangthai, phu_json FROM tinnhan WHERE hoithoai_id = ? ORDER BY luc, rowid",
            (hoithoai_id,))]
        td = cn.execute("SELECT tieude FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()[0]
    finally:
        cn.close()
    return {"id": hoithoai_id, "tieude": td, "tinnhan": tin, "luot_dang": luot.dang_chay_cua(hoithoai_id)}
