"""0.12.4 T124-05 – màn sổ tri thức (Bộ não › Tệp tin): xem, sửa, gỡ, bật / tắt "luôn gửi", hoàn tác 01 thao tác.

Căn cứ: QĐ469, QĐ470 (màn Tệp tin của bộ não), QĐ473 (máy chủ là bên ghi duy nhất; người dùng sửa / gỡ mục đã
ghi), QĐ476 ("luôn gửi"), QĐ483 (giai đoạn 1 chỉ Chủ xem – CDA 6.37.2 S7, P9), QĐ507 (chờ rà / hết hiệu lực), QĐ839
(ô lý do không bắt buộc; mục AI tự học bị gỡ tính là học sai), CDA phiếu 24 mục 6.37.1 (P4: lý do → T01 `anh_sua_dong`
+ `trithuc_ma` + `lydo_chu`, qua quét khóa bí mật + câu chèn lệnh, có trần).

- Mọi ghi đi qua `trithuc.ap_dung` (01 thao tác = 01 commit `hoc: người dùng …`). Dòng `@khoa` không sửa / gỡ được
  (QĐ601 Phần 6.4, như `ap_dung`); dấu "luôn gửi" đổi được (không đụng nội dung).
- Hoàn tác = `bonao.hoan_tac_commit`, chỉ commit của các thao tác này và chỉ khi sau nó chưa có commit nào đổi sổ tri
  thức (đảo bản cũ sẽ mất thay đổi mới hơn) → 409 `da_doi`.
- Lỗi `{ma}`: chi_chu 403 · khong_co 404 · rong / khoa_bimat / chen_lenh / sai 400 · qua_dai 413 · da_khoa / khong_con /
  da_du / da_doi 409 · loi_ghi 500.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from pathlib import Path

from maychu.dulieu import bonao, ketnoi, muigio, suviec, trithuc

log = logging.getLogger(__name__)

TIEN_TO = "hoc: người dùng"            # tiền tố commit các thao tác ở màn này (trang Tự học tách "người dùng sửa / gỡ")
TRAN_LYDO = 300                         # TẠM (CDA 6.37.1 P4 "có trần ký tự"; cùng trần ghi chú thư mục 300 – T9-08)
LUONGUI_TOIDA = 3                       # Kehoach T124-05: "luôn gửi" ≤ 03 mục còn hiệu lực / bộ não
NGUON_TC = re.compile(r"^lời người dùng ngày (\d{4}-\d{2}-\d{2})(?:: “(.*)”)?", re.S)   # khuôn nguồn mẻ học (`hoc.CHU["nguon"]`)
NGUON_ANH = "người dùng ghi"           # khuôn nguồn mục chủ ghi tay (`khungthumuc.NGUON_ANH`)
_COMMIT = re.compile(r"[0-9a-f]{4,40}")


class LoiSo(Exception):
    def __init__(self, http: int, ma: str):
        super().__init__(ma)
        self.http, self.ma = http, ma


def _kiem(ma: str, p: dict, thumuc=None) -> None:
    if p.get("vaitro") != "chu":
        raise LoiSo(403, "chi_chu")
    if not bonao.ma_hop_le(ma) or not bonao.thumuc(ma, thumuc).is_dir():
        raise LoiSo(404, "khong_co")


def _f04(lenh: str, tomtat: str, p: dict, thumuc) -> None:
    try:
        from maychu.hethong import nhatky
        nhatky.ghi("trithuc", lenh, tomtat, nguoi_id=p.get("nguoidung_id"), thumuc=thumuc)
    except Exception:  # noqa: BLE001 – nhật ký không chặn việc chính
        log.warning("Chưa ghi F04 sổ tri thức", exc_info=True)


# ---------- xem ----------

def _ten_tailieu(ids: list, thumuc) -> dict:
    if not ids:
        return {}
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ra = {}
        for i in range(0, len(ids), 500):
            phan = ids[i:i + 500]
            ra.update(cn.execute(f"SELECT id, mota FROM tailieu_gan WHERE id IN ({','.join('?' * len(phan))})", phan).fetchall())
        return ra
    finally:
        cn.close()


def _nguon(m, ten: dict) -> dict:
    h16 = trithuc._H16_NGUON.findall(m.nguon)
    if h16:
        return {"loai": "tailieu", "ten": [ten[h] for h in dict.fromkeys(h16) if ten.get(h)]}
    t = NGUON_TC.match(m.nguon)
    if t:
        return {"loai": "trochuyen", "ngay": t.group(1), "trich": (t.group(2) or "")[:200]}   # T1-07b: lời trích (mẻ học cắt 200)
    if m.nguon == NGUON_ANH:
        return {"loai": "nguoidung"}
    return {"loai": "khac", "chu": m.nguon[:200]}


def doc(ma: str, loai: str, p: dict, thumuc: Path | None = None) -> dict:
    """{loai, tep, muc: [còn hiệu lực, mới trước], het: [đã hết hiệu lực], so_hieuluc, so_chora, so_luongui, luongui_toida}.
    Mỗi mục {ma, noidung, nhan, nguon, tu, den, khoa, luongui, cho_ra, nguon_go}. Chữ là chữ của tệp – trang thoát HTML."""
    _kiem(ma, p, thumuc)
    if loai not in trithuc.LOAI:
        raise LoiSo(400, "sai")
    from maychu.dulieu import chimuc
    ngay = muigio.hom_nay(thumuc)
    het_bn = trithuc.doc_het(ma, thumuc)
    try:
        chimuc.cap_nhat_trithuc(ma, thumuc)
        tt = chimuc.nguon_dong(ma, thumuc)
    except Exception:  # noqa: BLE001 – thiếu chỉ mục vẫn xem được sổ (không có dấu chờ rà)
        log.warning("Chưa đọc được trạng thái nguồn sổ tri thức", exc_info=True)
        tt = {}
    ds = [m for m in het_bn if m.loai == loai]
    ten = _ten_tailieu(sorted({h for m in ds for h in trithuc._H16_NGUON.findall(m.nguon)}), thumuc)

    def ra(m) -> dict:
        return {"ma": m.ma, "noidung": m.noidung, "nhan": list(m.nhan), "nguon": _nguon(m, ten), "tu": m.tu, "den": m.den,
                "khoa": m.khoa, "luongui": m.luongui, "cho_ra": tt.get(m.ma) == "cho_ra", "nguon_go": tt.get(m.ma) == "go"}

    con = sorted((m for m in ds if not m.den or ngay < m.den), key=lambda m: (m.tu, m.ma), reverse=True)
    het = sorted((m for m in ds if m.den and m.den <= ngay), key=lambda m: (m.den, m.ma), reverse=True)
    from maychu.hethong.giamsat import thongbao
    return {"loai": loai, "tep": trithuc.TEP[loai], "ten_bonao": thongbao._ten_bonao(ma, thumuc), "muc": [ra(m) for m in con], "het": [ra(m) for m in het],
            "so_hieuluc": len(con), "so_chora": sum(1 for m in con if tt.get(m.ma) == "cho_ra"),
            "so_luongui": sum(1 for m in het_bn if m.luongui and m.con_hieu_luc(ngay)), "luongui_toida": LUONGUI_TOIDA}


# ---------- ghi ----------

def _ly_do(lydo) -> str | None:
    """QĐ839: để trống được; có chữ → NFC, 01 dòng, ≤ TRAN_LYDO, không khóa bí mật / câu chèn lệnh (400)."""
    if lydo is None:
        return None
    if not isinstance(lydo, str):
        raise LoiSo(400, "sai")
    s = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f-\x9f  ]+", " ", unicodedata.normalize("NFC", lydo))).strip()
    if not s:
        return None
    if len(s) > TRAN_LYDO:
        raise LoiSo(413, "qua_dai")
    if trithuc.lo_khoa(s):
        raise LoiSo(400, "khoa_bimat")
    if trithuc.lo_chen_lenh(s):
        raise LoiSo(400, "chen_lenh")
    return s


def _ap(ma: str, thao_tac: list, thongdiep: str, thumuc) -> dict:
    try:
        kq = trithuc.ap_dung(ma, thao_tac, muigio.hom_nay(thumuc), thongdiep, thumuc)
    except trithuc.DaDuLuonGui:
        raise LoiSo(409, "da_du") from None
    except trithuc.LoiTriThuc as e:
        raise LoiSo(409, "da_khoa" if str(e) == "dòng đã khóa" else "khong_con") from None
    except bonao.LoiGhi:
        raise LoiSo(500, "loi_ghi") from None
    if kq["bo"]:
        ly = kq["bo"][0][1]
        raise LoiSo(400, ly if ly in ("khoa_bimat", "chen_lenh") else "rong")
    return kq


def _t01(ma: str, ma_dong: str, commit: str | None, lydo: str | None, thumuc) -> None:
    """P4: 01 dòng `anh_sua_dong` / thao tác (khóa theo commit – gỡ, hoàn tác, gỡ lại cùng mã vẫn ra dòng mới). Lỗi ghi T01
    không làm hỏng lần sửa đã commit (như CDA 6.31 điểm 03-7)."""
    if not commit:
        return
    try:
        suviec.ghi("anh_sua_dong", "sotrithuc", "trithuc", ma_dong, khoa_chongtrung=f"anh_sua_dong:{ma}:{commit}",
                   bonao=ma, trithuc_ma=ma_dong, lydo_chu=lydo, thumuc=thumuc)
    except Exception:  # noqa: BLE001
        log.warning("suviec: không ghi được sự việc người dùng sửa mục", exc_info=True)


def _muc(ma: str, ma_dong, thumuc):
    if not isinstance(ma_dong, str) or not trithuc.MA_DONG.fullmatch(ma_dong):
        raise LoiSo(400, "sai")
    for m in trithuc.doc_het(ma, thumuc):
        if m.ma == ma_dong:
            return m
    raise LoiSo(409, "khong_con")


def sua(ma: str, ma_dong, noidung, lydo, p: dict, thumuc: Path | None = None) -> dict:
    """Đóng hạn dòng cũ + dòng mới giữ loại, nhãn, nguồn, độ tin, liên kết (`trithuc.sua`). {ma_moi, commit}."""
    _kiem(ma, p, thumuc)
    if not isinstance(noidung, str) or not noidung.strip():
        raise LoiSo(400, "rong")
    noidung = unicodedata.normalize("NFC", noidung).strip()
    if len(noidung) > trithuc.TRAN_NOIDUNG:
        raise LoiSo(413, "qua_dai")
    ld = _ly_do(lydo)
    m = _muc(ma, ma_dong, thumuc)
    if m.khoa:
        raise LoiSo(409, "da_khoa")
    kq = _ap(ma, [{"sua": m.ma, "moi": {"loai": m.loai, "noidung": noidung, "nhan": list(m.nhan), "nguon": m.nguon,
                                        "dotin": m.dotin, "lienket": list(m.lienket)}}], f"{TIEN_TO} sửa mục", thumuc)
    _t01(ma, m.ma, kq["commit"], ld, thumuc)
    _f04("sua", f"sửa {m.ma} → {', '.join(kq['ma_moi'])} (commit {kq['commit']})", p, thumuc)
    return {"ma_moi": kq["ma_moi"][0] if kq["ma_moi"] else None, "commit": kq["commit"]}


def go(ma: str, ma_dong, lydo, p: dict, thumuc: Path | None = None) -> dict:
    """Đóng hạn hôm nay (`trithuc.go`) – AI không dùng nữa; mục AI tự học bị gỡ không học lại (QĐ839, `hoc._da_go`)."""
    _kiem(ma, p, thumuc)
    ld = _ly_do(lydo)
    m = _muc(ma, ma_dong, thumuc)
    if m.khoa:
        raise LoiSo(409, "da_khoa")
    kq = _ap(ma, [{"go": m.ma}], f"{TIEN_TO} gỡ mục", thumuc)
    _t01(ma, m.ma, kq["commit"], ld, thumuc)
    _f04("go", f"gỡ {m.ma} (commit {kq['commit']})", p, thumuc)
    return {"commit": kq["commit"]}


def luon_gui(ma: str, ma_dong, bat, p: dict, thumuc: Path | None = None) -> dict:
    """QĐ476: bật / tắt dấu luôn gửi tại chỗ; ≤ LUONGUI_TOIDA dòng còn hiệu lực (409 `da_du`). {commit}."""
    _kiem(ma, p, thumuc)
    if not isinstance(bat, bool):
        raise LoiSo(400, "sai")
    m = _muc(ma, ma_dong, thumuc)
    kq = _ap(ma, [{"luongui": m.ma, "bat": bat, "toida": LUONGUI_TOIDA}],
             f"{TIEN_TO} {'bật' if bat else 'tắt'} luôn gửi", thumuc)
    _f04("luongui", f"{'bật' if bat else 'tắt'} luôn gửi {m.ma} (commit {kq['commit']})", p, thumuc)
    return {"commit": kq["commit"]}


def khoa(ma: str, ma_dong, bat, p: dict, thumuc: Path | None = None) -> dict:
    """QĐ848 (anh 23:37 "B"): Khóa / Mở khóa 01 mục = ghi / bỏ dấu `@khoa` đúng dòng, giữ mã và nội dung. {commit}."""
    _kiem(ma, p, thumuc)
    if not isinstance(bat, bool):
        raise LoiSo(400, "sai")
    m = _muc(ma, ma_dong, thumuc)
    kq = _ap(ma, [{"khoa": m.ma, "bat": bat}], f"{TIEN_TO} {'khóa' if bat else 'mở khóa'} mục", thumuc)
    _f04("khoa", f"{'khóa' if bat else 'mở khóa'} {m.ma} (commit {kq['commit']})", p, thumuc)
    return {"commit": kq["commit"]}


def hoan_tac(ma: str, commit, p: dict, thumuc: Path | None = None) -> dict:
    """Đảo 01 commit của màn này bằng 01 commit `hoc: người dùng hoàn tác …`. {commit}."""
    _kiem(ma, p, thumuc)
    if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
        raise LoiSo(400, "sai")
    goc = bonao.thumuc(ma, thumuc)
    with bonao.KHOA_GIT:
        r = bonao.chay_git(goc, "log", "-1", "--format=%s", commit, "--")
        if r.returncode != 0 or not (r.stdout or "").strip():
            raise LoiSo(404, "khong_co")
        if not r.stdout.strip().startswith(TIEN_TO):
            raise LoiSo(409, "khong_con")
        sau = bonao.chay_git(goc, "log", "--format=%h", f"{commit}..HEAD", "--", *trithuc.TEP.values())
        if sau.returncode != 0 or (sau.stdout or "").strip():
            raise LoiSo(409, "da_doi")
        try:
            kq = bonao.hoan_tac_commit(ma, commit, f"{TIEN_TO} hoàn tác {commit}", thumuc_dl=thumuc)
        except ValueError:
            raise LoiSo(400, "sai") from None
        except bonao.LoiGhi:
            raise LoiSo(500, "loi_ghi") from None
    _f04("hoantac", f"hoàn tác {commit} (commit {kq['commit']})", p, thumuc)
    return {"commit": kq["commit"]}

# ---------- mục lục cho lệnh /memory (0.12.5 T125-01) ----------

MUCLUC_TOIDA = 20     # TẠM: số mục mỗi loại hiện trong bong bóng /memory; còn lại xem ở màn Bộ não
MUCLUC_CHU = 200      # TẠM: cắt nội dung 01 mục (như trích nguồn `_nguon`)


# 0.12.5 T125-01 /memory. Phần lấy từ mã nguồn bên thứ ba (commit 838ea70; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):
# server/main.py `_doc_muc_luc_bo_nho` 34652–34671 (mục lục bộ nhớ có trần) – viết lại trên sổ tri thức IGM360, không chép nguyên văn.
def muc_luc(hoithoai_id, p: dict, thumuc: Path | None = None) -> dict:
    """0.12.5 T125-01 – lệnh `/memory` (QĐ546 (8) "/memory nối bộ não"): mục lục sổ tri thức của bộ não đang chọn – bộ não
    của cuộc đang mở (`suviec.bonao_cua_cuoc`: thư mục có bộ não → bộ não đó, không → chung); không có cuộc → bộ não chung.
    Chỉ đọc: 0 ghi, 0 F04, 0 bảng, 0 cột. Chỉ Chủ (QĐ483) → 403 chi_chu; cuộc không có / không của người hỏi → 404
    khong_co_cuoc (như `_cuoc_cua` của Trò chuyện: người ngoài không biết cuộc có hay không).
    {ten_bonao, so, loai: [{loai, so, muc: [{noidung, luongui, khoa}], cat}]} – chỉ mục còn hiệu lực; "luôn gửi" trước, rồi mới
    trước; mỗi loại tối đa MUCLUC_TOIDA mục (`cat` = số mục không hiện). Chữ là chữ của tệp – trang thoát HTML."""
    if p.get("vaitro") != "chu":
        raise LoiSo(403, "chi_chu")
    ma = bonao.CHUNG
    if hoithoai_id is not None:
        if not isinstance(hoithoai_id, str) or not hoithoai_id:
            raise LoiSo(404, "khong_co_cuoc")
        cn = ketnoi.mo("Bot", thumuc)
        try:
            r = cn.execute("SELECT nguoidung_id FROM hoithoai WHERE id = ? AND loai = 'troly'", (hoithoai_id,)).fetchone()
        finally:
            cn.close()
        if not r or r[0] != p.get("nguoidung_id"):
            raise LoiSo(404, "khong_co_cuoc")
        bn = suviec.bonao_cua_cuoc(hoithoai_id, thumuc)
        if bn and bn[0]:
            ma = bn[0]
    ngay = muigio.hom_nay(thumuc)
    ds = trithuc.doc_het(ma, thumuc) if bonao.thumuc(ma, thumuc).is_dir() else []
    ra, tong = [], 0
    for loai in trithuc.LOAI:
        con = sorted((m for m in ds if m.loai == loai and m.con_hieu_luc(ngay)), key=lambda m: (m.luongui, m.tu, m.ma), reverse=True)
        tong += len(con)
        ra.append({"loai": loai, "so": len(con), "cat": max(0, len(con) - MUCLUC_TOIDA),
                   "muc": [{"noidung": m.noidung if len(m.noidung) <= MUCLUC_CHU else m.noidung[:MUCLUC_CHU - 1] + "…",
                            "luongui": m.luongui, "khoa": m.khoa} for m in con[:MUCLUC_TOIDA]]})
    from maychu.hethong.giamsat import thongbao
    return {"ten_bonao": thongbao._ten_bonao(ma, thumuc), "so": tong, "loai": ra}
