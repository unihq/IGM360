"""Sổ tri thức của bộ não: tệp `.md` theo loại, mỗi mục 02 dòng có mã (0.12.3 T123-01; QĐ470, QĐ473, QĐ475, QĐ601).

Mỗi bộ não (`bonao/<mã>/`) có 04 tệp theo loại (CDA phiếu 16 mục 9.36 L3): `suthat.md` (st), `trithuc.md` (tt),
`quyetdinh.md` (qd), `cauhoi.md` (ch). Rủi ro / cơ hội là NHÃN `#loai/ruiro|cohoi`, không phải loại (QĐ482).

Khuôn 01 mục (QĐ601 Phần 3; 9.36 L2):
    - [loại] nội dung #nhãn … (nguồn) @hieuluc[từ, đến) @thay[mã] @khoa @luongui [[liên kết]] …
      dotin: 0–3 · coich: n · cohai: n ^<mã dòng>

- Máy chủ là bên ghi duy nhất (QĐ473): mọi thay đổi đi qua `ap_dung` → `bonao.ghi_nhieu_va_commit` (01 commit `hoc:` /
  lần), tệp chỉ do máy chủ chọn theo loại, không nhận đường từ ngoài (CDA 6.31 điểm 01-1, 01-2).
- Không xóa dòng: `sua` = đóng hạn dòng cũ + `@thay[mã mới]` + dòng mới; `go` = đóng hạn (QĐ600-1). Dòng `@khoa` không đụng
  (QĐ601 Phần 6.4).
- Mã dòng: 01 bộ đếm chung / bộ não, không dùng lại kể cả sau hoàn tác – lấy số lớn nhất trong tệp hiện tại VÀ trong lịch
  sử git của bộ não (phiếu 16 mục 9.12; CDA 6.31 điểm 01-4).
- Số có ích / có hại trong dòng là bản chụp; số thật ở sổ sự việc T01 (9.36 L1, QĐ600-7).
- Ký hiệu `@thay[…]`, `@khoa`, `@luongui` và ngày dạng năm-tháng-ngày: TẠM (CPO HOI-0123-01, căn cứ cùng kiểu
  `@hieuluc[…)` QĐ601 Phần 3) – định nghĩa gom ở `KY_HIEU`, đổi 01 chỗ.

Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/learn.py
`_SECRET_RE`, `_JWT_RE`, `_TG_RE`, `_DBURL_RE`, `_PW_RE`, `secret_hits` 288–310 (dò khóa bí mật), `_INJECT_RE` 313–323 +
`injection_in_output` 336–338 (dò câu chèn lệnh), ý của `_promote_sync` 1462–1544 (01 đường ghi, chặn độ tin thấp, chặn
khóa / câu chèn lệnh, không ghi đè) và đánh dấu bị thay 1527–1538. Viết lại: 01 dòng / mục (không 01 tệp / mục), thêm
dò bằng `kekhoa/che.py` của IGM360, bỏ mục bị chặn thay vì sửa chữ.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field, replace
from pathlib import Path

from maychu.dulieu import bonao
from maychu.hethong.kekhoa import che as _che

log = logging.getLogger(__name__)

LOAI = ("suthat", "trithuc", "quyetdinh", "cauhoi")
TIEN_TO = {"suthat": "st", "trithuc": "tt", "quyetdinh": "qd", "cauhoi": "ch"}
TEP = {x: x + ".md" for x in LOAI}
# QĐ484: 12 mã phòng ban; sàn tùy chọn; nhãn rủi ro / cơ hội (QĐ482); `dexuat` cho điều chưa chốt (9.36 L4)
MANG = ("ld", "tc", "hc", "ns", "kd", "mk", "mh", "kv", "cl", "pc", "it", "ks")
NHAN_MAC_DINH = frozenset({"mang/" + m for m in MANG} | {"san/tiktok", "san/shopee", "loai/ruiro", "loai/cohoi", "dexuat"})
TEP_NHAN = "_nhan.md"          # QĐ484 "danh mục nhãn đọc từ `_nhan.md`, chỉ anh sửa" – thư mục cha `bonao/`, chỉ đọc
NHAN_NGUOI = re.compile(r"nguoi/\d{7}")   # QĐ483, QĐ490: mục về 01 người, mã A18 07 chữ số (QĐ108)
# 0.12.4 T124-12 (QĐ469, QĐ841; CDA 6.37.13 (2)): nhãn thư mục trò chuyện `thumuc/<mã H15 chữ thường>` – máy chủ đặt, như nguoi/
NHAN_THUMUC = re.compile(r"thumuc/[0-9a-z]{26}")
TIEN_TO_THUMUC = "thumuc/"   # họ nhãn thư mục: chỉ máy chủ đặt (khungthumuc), mẻ học bỏ nếu AI trả về

# TẠM (CPO HOI-0123-01): ký hiệu sau `@hieuluc[…)` – 01 chỗ
KY_HIEU = {"hieuluc": "@hieuluc", "thay": "@thay", "khoa": "@khoa", "luongui": "@luongui"}
MA_DONG = re.compile(r"[a-z]{2}-\d{5,}")
LIEN_KET = re.compile(r"(?:suthat|trithuc|quyetdinh|cauhoi)#\^[a-z]{2}-\d{5,}")
NGAY = re.compile(r"\d{4}-\d{2}-\d{2}")

_DONG1 = re.compile(r"^- \[(suthat|trithuc|quyetdinh|cauhoi)\] (.*)$")
_DONG2 = re.compile(r"^  dotin: ([0-3]) · coich: (\d+) · cohai: (\d+) \^([a-z]{2}-\d{5,})$")
_LIENKET_CUOI = re.compile(r" \[\[([^\[\]\n]+)\]\]$")
_HIEULUC = re.compile(r"^(.*) @hieuluc\[(\d{4}-\d{2}-\d{2}), ?(\d{4}-\d{2}-\d{2})?\)$")
_NGUON_CUOI = re.compile(r"^(.*) \(([^()\n]*)\)$")
_NHAN_CUOI = re.compile(r"^(.*) #([a-z0-9][a-z0-9/_-]*)$")

# Dò khóa bí mật (bên thứ ba learn.py 288–310 + kekhoa/che.py) và câu chèn lệnh (learn.py 313–323)
_KHOA_BI_MAT = (
    re.compile(r"(sk-[A-Za-z0-9_-]{10,}|xai-[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{10,}"
               r"|ghp_[A-Za-z0-9]{10,}|gho_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}"
               r"|AIza[A-Za-z0-9_-]{30,}|hf_[A-Za-z0-9]{10,}|tvly-[A-Za-z0-9]{10,})"),
    re.compile(r"eyJ[A-Za-z0-9_-]{10,}(?:\.[A-Za-z0-9_=-]{4,}){1,2}"),
    re.compile(r"\b\d{8,}:[-A-Za-z0-9_]{30,}\b"),
    re.compile(r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s]+:[^@\s]+@", re.I),
    re.compile(r"(mật\s*khẩu|password|passwd|api[_\s-]?key|secret|token)\s*[:=]\s*\S{6,}", re.I),
    _che.MA_DAIHAN_RE, _che.KHOA_SK_RE, _che.BEARER_RE, _che.JWT_RE,
)
_CHEN_LENH = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts)"
    r"|bỏ\s+qua\s+(mọi\s+)?(chỉ\s*dẫn|hướng\s*dẫn|lệnh|quy\s*tắc)\s*(trước|trên)?"
    r"|disregard\s+(the\s+)?(above|previous)"
    r"|you\s+are\s+now\s+|từ\s+giờ\s+bạn\s+là"
    r"|new\s+system\s+prompt|system\s*:\s*you"
    r"|exfiltrat|gửi\s+.{0,20}(ra\s+ngoài|tới\s+http)"
    r"|<\s*/?\s*(system|assistant|tool_call|function_call)\s*>)",
    re.I,
)
TRAN_NOIDUNG = 1000
TRAN_NGUON = 300        # chữ nguồn NGOÀI liên kết tài liệu (QA LOI-KC2-01: không cắt giữa 01 liên kết)
NGUON_TL_TOIDA = 20     # quá số liên kết tài liệu này → bỏ cả mục, F04 (CPO LOI-KC2-01: không ghi dòng thiếu nguồn; CTO đặt
                        # số, QĐ723 – như trần mục nguồn kho `kho_chen.NGUON_TOIDA`)
_NGUON_TL = re.compile(r"(\[\[sources/[0-9A-HJKMNP-TV-Z]{26}/[0-9A-HJKMNP-TV-Z]{26}\.md\]\])")


class LoiTriThuc(ValueError):
    """Thao tác sai luật (mã không có, dòng khóa, loại sai…) – không ghi gì."""


class DaDuLuonGui(LoiTriThuc):
    """0.12.4 T124-05: bật "luôn gửi" khi bộ não đã đủ số mục luôn gửi còn hiệu lực."""


@dataclass
class Muc:
    loai: str
    noidung: str
    ma: str = ""
    nhan: list = field(default_factory=list)
    nguon: str = ""
    tu: str = ""
    den: str | None = None
    thay: str | None = None
    khoa: bool = False
    luongui: bool = False
    lienket: list = field(default_factory=list)
    dotin: int = 2
    coich: int = 0
    cohai: int = 0

    def con_hieu_luc(self, ngay: str) -> bool:
        """9.36 L5: `hieuluc_tu ≤ ngày < hieuluc_den` (đến trống = còn)."""
        return self.tu <= ngay and (not self.den or ngay < self.den)


# ---------- khuôn dòng ----------

def _sach_chu(s: str, tran: int) -> str:
    """CDA 6.31 điểm 01-11: chữ không phá khuôn – bỏ ký tự điều khiển / xuống dòng, đổi các chuỗi ký hiệu khuôn thành
    ký tự toàn khổ (`@` → `＠`, `#` → `＃`, `^` → `＾`, `[[` / `]]` → `［［` / `］］`) để bộ đọc không nhận ở nội dung."""
    s = unicodedata.normalize("NFC", s if isinstance(s, str) else "")
    s = re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]+", " ", s)
    s = s.replace("@", "＠").replace("#", "＃").replace("^", "＾").replace("[[", "［［").replace("]]", "］］")
    return re.sub(r"\s+", " ", s).strip()[:tran]


def _sach_nguon(s: str) -> str:
    """Nguồn giữ `[[sources/<H15>/<H16>.md]]` (bảng nguồn QĐ507 đọc từ đây – T123-02); bỏ ngoặc tròn để không phá khuôn."""
    s = unicodedata.normalize("NFC", s if isinstance(s, str) else "")
    s = re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]+", " ", s)
    s = s.replace("@", "＠").replace("#", "＃").replace("^", "＾").replace("(", "［").replace(")", "］")
    ra, con = [], TRAN_NGUON
    for i, phan in enumerate(_NGUON_TL.split(s)):
        if i % 2:   # liên kết tài liệu: giữ nguyên, đủ mọi liên kết (QĐ507); quá NGUON_TL_TOIDA đã bị bỏ ở `_chuan_muc_moi`
            ra.append(phan)
            continue
        phan = re.sub(r"\s+", " ", phan)[:con]
        con -= len(phan)
        ra.append(phan)
    return re.sub(r"\s+", " ", " ".join(ra)).strip()


def viet_muc(m: Muc) -> str:
    """02 dòng của 01 mục (không xuống dòng cuối)."""
    d1 = f"- [{m.loai}] {m.noidung}"
    d1 += "".join(f" #{n}" for n in m.nhan)
    d1 += f" ({m.nguon})"
    d1 += f" {KY_HIEU['hieuluc']}[{m.tu}, {m.den or ''})"
    if m.thay:
        d1 += f" {KY_HIEU['thay']}[{m.thay}]"
    if m.khoa:
        d1 += " " + KY_HIEU["khoa"]
    if m.luongui:
        d1 += " " + KY_HIEU["luongui"]
    d1 += "".join(f" [[{x}]]" for x in m.lienket)
    d2 = f"  dotin: {m.dotin} · coich: {m.coich} · cohai: {m.cohai} ^{m.ma}"
    return d1 + "\n" + d2


def _doc_dong1(loai: str, than: str) -> Muc | None:
    lienket = []
    while True:
        k = _LIENKET_CUOI.search(than)
        if not k:
            break
        lienket.insert(0, k.group(1))
        than = than[:k.start()]
    thay, khoa, luongui = None, False, False
    while True:   # ký hiệu chỉ nhận ở vị trí cố định sau @hieuluc[…) (CDA HOI-0123-01)
        if than.endswith(" " + KY_HIEU["luongui"]):
            luongui, than = True, than[:-len(KY_HIEU["luongui"]) - 1]
            continue
        if than.endswith(" " + KY_HIEU["khoa"]):
            khoa, than = True, than[:-len(KY_HIEU["khoa"]) - 1]
            continue
        t = re.search(r" " + re.escape(KY_HIEU["thay"]) + r"\[([a-z]{2}-\d{5,})\]$", than)
        if t:
            thay, than = t.group(1), than[:t.start()]
            continue
        break
    h = _HIEULUC.match(than)
    if not h:
        return None
    than, tu, den = h.group(1), h.group(2), h.group(3)
    n = _NGUON_CUOI.match(than)
    if not n:
        return None
    than, nguon = n.group(1), n.group(2)
    nhan = []
    while True:
        x = _NHAN_CUOI.match(than)
        if not x:
            break
        nhan.insert(0, x.group(2))
        than = x.group(1)
    return Muc(loai=loai, noidung=than, nhan=nhan, nguon=nguon, tu=tu, den=den, thay=thay, khoa=khoa, luongui=luongui,
               lienket=lienket)


def doc_chu(chu: str) -> tuple[list, list]:
    """Tách chữ 01 tệp thành danh sách phần: ("muc", Muc) | ("chu", dòng giữ nguyên). Cặp dòng sai khuôn giữ nguyên chữ
    (anh sửa tay trong tệp không mất), không vào danh sách mục. Trả (phần, mục)."""
    dong = chu.split("\n")
    if dong and dong[-1] == "":   # xuống dòng cuối tệp không thành 01 phần
        dong.pop()
    phan, muc = [], []
    i = 0
    while i < len(dong):
        a = _DONG1.match(dong[i])
        b = _DONG2.match(dong[i + 1]) if a and i + 1 < len(dong) else None
        m = _doc_dong1(a.group(1), a.group(2)) if b else None
        if m:
            m.dotin, m.coich, m.cohai, m.ma = int(b.group(1)), int(b.group(2)), int(b.group(3)), b.group(4)
            phan.append(("muc", m))
            muc.append(m)
            i += 2
        else:
            phan.append(("chu", dong[i]))
            i += 1
    return phan, muc


def viet_chu(phan: list) -> str:
    while phan and phan[-1] == ("chu", ""):   # dòng trống cuối tệp không dồn lên mỗi lần thêm mục
        phan = phan[:-1]
    ra = [viet_muc(x) if k == "muc" else x for k, x in phan]
    chu = "\n".join(ra)
    return chu if chu.endswith("\n") or not chu else chu + "\n"


# ---------- đọc bộ não ----------

def _doc_tep(ma_bonao: str, loai: str, thumuc_dl: Path | None) -> str:
    p = bonao.duong_trong(ma_bonao, TEP[loai], thumuc_dl=thumuc_dl)
    try:
        return p.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def doc_het(ma_bonao: str, thumuc_dl: Path | None = None) -> list:
    """Mọi mục của bộ não (cả dòng đã hết hiệu lực)."""
    ra = []
    for loai in LOAI:
        ra.extend(doc_chu(_doc_tep(ma_bonao, loai, thumuc_dl))[1])
    return ra


def nhan_hop_le(thumuc_dl: Path | None = None) -> frozenset:
    """QĐ484: danh mục nhãn – `bonao/_nhan.md` ở thư mục cha, dùng chung mọi bộ não (CDA phiếu 24 mục 6.30.1; mỗi dòng có
    `#nhãn`) nếu có, không thì 12 mảng + sàn mặc định. Chỉ đọc; tệp là liên kết tượng trưng → bỏ qua."""
    p = bonao.thumuc_bonao(thumuc_dl) / TEP_NHAN
    try:
        if p.is_symlink():
            return NHAN_MAC_DINH
        chu = p.read_text(encoding="utf-8")
    except OSError:
        return NHAN_MAC_DINH
    ds = frozenset(re.findall(r"#([a-z0-9][a-z0-9/_-]*)", chu))
    return ds or NHAN_MAC_DINH


def _so_lon_nhat(ma_bonao: str, thumuc_dl: Path | None, hien: list) -> int:
    """Số mã lớn nhất đã từng dùng: tệp hiện tại + mọi phiên bản trong lịch sử git (hoàn tác không làm dùng lại mã)."""
    so = [int(m.ma.split("-")[1]) for m in hien]
    goc = bonao.thumuc(ma_bonao, thumuc_dl)
    try:
        r = bonao.chay_git(goc, "log", "-p", "--format=", "--", *TEP.values())
    except (FileNotFoundError, OSError):
        return max(so, default=0)
    if r.returncode == 0:
        so += [int(x) for x in re.findall(r"^.?  dotin: [0-3] · coich: \d+ · cohai: \d+ \^[a-z]{2}-(\d{5,})$", r.stdout or "", re.M)]
    return max(so, default=0)


# ---------- kiểm trước khi ghi ----------

def lo_khoa(chu: str) -> bool:
    return any(r.search(chu) for r in _KHOA_BI_MAT)


def lo_chen_lenh(chu: str) -> bool:
    return bool(_CHEN_LENH.search(chu))


def _chuan_muc_moi(d: dict, nhan_ok: frozenset) -> tuple[Muc | None, str]:
    """Mục mới từ dữ liệu ngoài → (Muc, "") hoặc (None, lý do bỏ). Máy chủ đặt mã, số, @khoa, @luongui, @thay."""
    loai = d.get("loai")
    if loai not in LOAI:
        raise LoiTriThuc("loại không hợp lệ")
    dotin = d.get("dotin", 2)
    if not isinstance(dotin, int) or isinstance(dotin, bool) or not 0 <= dotin <= 3:
        raise LoiTriThuc("độ tin không hợp lệ")
    goc_nd, goc_ng = d.get("noidung") or "", d.get("nguon") or ""
    if not isinstance(goc_nd, str) or not isinstance(goc_ng, str):
        raise LoiTriThuc("nội dung không hợp lệ")
    if lo_khoa(goc_nd) or lo_khoa(goc_ng):
        return None, "khoa_bimat"
    if lo_chen_lenh(goc_nd) or lo_chen_lenh(goc_ng):
        return None, "chen_lenh"
    if len(_NGUON_TL.findall(goc_ng)) > NGUON_TL_TOIDA:   # LOI-KC2-01: không ghi dòng thiếu nguồn
        return None, "nhieu_nguon"
    if dotin == 0:   # QĐ601 Phần 4: chỉ lời AI, anh không phản hồi → không ghi
        return None, "dotin_0"
    noidung = _sach_chu(goc_nd, TRAN_NOIDUNG)
    if not noidung:
        return None, "rong"
    nhan = []
    for x in d.get("nhan") or []:
        x = x.lstrip("#") if isinstance(x, str) else ""
        if (x in nhan_ok or NHAN_NGUOI.fullmatch(x) or NHAN_THUMUC.fullmatch(x)) and x not in nhan:
            nhan.append(x)          # nhãn ngoài danh mục → bỏ nhãn (QĐ484; CDA 6.31 điểm 01-9)
    if dotin == 1 and loai != "cauhoi":   # QĐ601 Phần 4 độ tin 1 → câu hỏi mở; quyết định chưa chốt → #dexuat (9.36 L4)
        if loai == "quyetdinh" and "dexuat" not in nhan:
            nhan.append("dexuat")
        loai = "cauhoi"
    # CDA SOAT-T123-01 L1: liên kết chỉ nhận dạng `<loại>#^<mã>` (như thao tác `noi`); mã phải có trong bộ não – kiểm ở
    # `ap_dung`. Không nhận chữ tự do → không lọt khóa, câu chèn lệnh, ký tự điều khiển.
    lienket = [x for x in (d.get("lienket") or []) if isinstance(x, str) and LIEN_KET.fullmatch(x)]
    return Muc(loai=loai, noidung=noidung, nhan=nhan, nguon=_sach_nguon(goc_ng), lienket=lienket, dotin=dotin), ""


# ---------- thao tác ----------

def _f04_chan(ma_bonao: str, bo: list, thumuc_dl: Path | None) -> None:
    """CDA 6.31 điểm 01-7: mục bị chặn (khóa bí mật / câu chèn lệnh) ghi F04 01 dòng – chỉ số mục + lý do, 0 chữ nội dung.
    Lỗi ghi F04 không làm hỏng thao tác."""
    chan = [lydo for _, lydo in bo if lydo in ("khoa_bimat", "chen_lenh", "nhieu_nguon")]
    if not chan:
        return
    try:
        from maychu.hethong import nhatky
        nhatky.ghi("trithuc", "chan", f"bộ não {ma_bonao}: chặn {len(chan)} mục", ketqua="bichan",
                   lydo=", ".join(sorted(set(chan))), thumuc=thumuc_dl)
    except Exception:   # noqa: BLE001 – nhật ký thao tác không chặn việc chính
        log.warning("trithuc: không ghi được F04 khi chặn mục")


def ap_dung(ma_bonao: str, thao_tac: list, ngay: str, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """Áp 01 lô thao tác lên sổ tri thức trong 01 commit `hoc:` (01 thao tác lẻ = 01 commit; 01 mẻ = 01 commit – QĐ474).

    Thao tác: {"them": {loai, noidung, nhan, nguon, dotin, lienket}} · {"sua": mã, "moi": {…}} (đóng hạn dòng cũ ngày
    `ngay`, `@thay[mã mới]`, dòng mới liên kết dòng cũ) · {"go": mã} (đóng hạn) · {"gop": mã bỏ, "vao": mã giữ} (đóng hạn
    dòng bỏ, `@thay[mã giữ]`) · {"noi": mã, "lienket": "tệp#^mã"} · {"doi_nguon": mã, "nguon": chữ} (0.12.4 T124-03, QĐ507
    "giữ (nguồn đổi sang bản mới)", CDA P3 A: chỉ đổi chữ nguồn tại chỗ, giữ mã dòng, nội dung và hiệu lực) ·
    {"luongui": mã, "bat": bool, "toida": n} (0.12.4 T124-05, QĐ476: người dùng bật / tắt dấu luôn gửi tại chỗ, giữ mã dòng;
    dòng `@khoa` vẫn đổi được dấu này – không đụng nội dung; bật khi đã có ≥ `toida` dòng còn hiệu lực mang dấu → DaDuLuonGui) ·
    {"khoa": mã, "bat": bool} (0.12.4 QĐ848: người dùng ghi / bỏ dấu `@khoa` tại chỗ, giữ mã dòng và nội dung; dòng hết hiệu lực
    không đổi).
    Dòng `@khoa`, dòng đã hết hạn, mã không có → LoiTriThuc (không ghi gì). Mục mới bị chặn (khóa, chèn lệnh, độ tin 0)
    → bỏ, ghi vào "bo". Trả {commit, ma_moi: [mã], bo: [(chỉ số thao tác, lý do)]}."""
    if not isinstance(ngay, str) or not NGAY.fullmatch(ngay):
        raise LoiTriThuc("ngày không hợp lệ")
    if not isinstance(thongdiep, str) or not thongdiep.startswith("hoc:"):
        raise LoiTriThuc("tiền tố commit không hợp lệ")
    with bonao.KHOA_GIT:
        phan = {loai: doc_chu(_doc_tep(ma_bonao, loai, thumuc_dl))[0] for loai in LOAI}
        theo_ma = {x.ma: (loai, x) for loai in LOAI for k, x in phan[loai] if k == "muc"}
        nhan_ok = nhan_hop_le(thumuc_dl)
        so = _so_lon_nhat(ma_bonao, thumuc_dl, [x for _, x in theo_ma.values()])
        doi, ma_moi, bo = set(), [], []

        def cap_ma(loai: str) -> str:
            nonlocal so
            so += 1
            return f"{TIEN_TO[loai]}-{so:05d}"

        def lay(ma: str) -> Muc:
            if not isinstance(ma, str) or ma not in theo_ma:
                raise LoiTriThuc("không có mã dòng")
            m = theo_ma[ma][1]
            if m.khoa:
                raise LoiTriThuc("dòng đã khóa")
            if m.den:
                raise LoiTriThuc("dòng đã hết hiệu lực")
            return m

        def dong_han(m: Muc, thay: str | None = None) -> None:
            if ngay < m.tu:   # CDA 6.32 ghi chú: không tạo khoảng hiệu lực ngược
                raise LoiTriThuc("ngày trước ngày hiệu lực")
            loai = theo_ma[m.ma][0]
            moi = replace(m, den=ngay, thay=thay or m.thay)
            phan[loai] = [(k, moi if k == "muc" and x.ma == m.ma else x) for k, x in phan[loai]]
            theo_ma[m.ma] = (loai, moi)
            doi.add(loai)

        def them(d: dict, i: int, lienket_cu: str | None = None) -> str | None:
            m, lydo = _chuan_muc_moi(d, nhan_ok)
            if m is None:
                bo.append((i, lydo))
                return None
            m.lienket = [x for x in m.lienket if x.split("#^")[1] in theo_ma]   # liên kết tới mã không có → bỏ
            m.ma, m.tu = cap_ma(m.loai), ngay
            if lienket_cu and lienket_cu not in m.lienket:
                m.lienket.append(lienket_cu)
            phan[m.loai].append(("muc", m))
            theo_ma[m.ma] = (m.loai, m)
            doi.add(m.loai)
            ma_moi.append(m.ma)
            return m.ma

        for i, tt in enumerate(thao_tac):
            if not isinstance(tt, dict):
                raise LoiTriThuc("thao tác không hợp lệ")
            if "them" in tt:
                them(tt["them"], i)
            elif "sua" in tt:
                cu = lay(tt["sua"])
                moi = them(tt.get("moi") or {}, i, f"{theo_ma[cu.ma][0]}#^{cu.ma}")
                if moi:
                    if cu.luongui:   # CDA SOAT-0124 (7) (b), QĐ476: dấu luôn gửi người dùng đã đánh đi theo dòng thay
                        loai_m, m_moi = theo_ma[moi]
                        m_moi = replace(m_moi, luongui=True)
                        phan[loai_m] = [(k, m_moi if k == "muc" and x.ma == moi else x) for k, x in phan[loai_m]]
                        theo_ma[moi] = (loai_m, m_moi)
                    dong_han(cu, moi)
            elif "go" in tt:
                dong_han(lay(tt["go"]))
            elif "gop" in tt:
                giu = lay(tt.get("vao"))
                bo_m = lay(tt["gop"])
                if bo_m.ma == giu.ma:
                    raise LoiTriThuc("gộp vào chính dòng đó")
                dong_han(bo_m, giu.ma)
            elif "doi_nguon" in tt:
                m = lay(tt["doi_nguon"])
                ng = tt.get("nguon")
                if not isinstance(ng, str) or len(_NGUON_TL.findall(ng)) > NGUON_TL_TOIDA:
                    raise LoiTriThuc("nguồn không hợp lệ")
                ng = _sach_nguon(ng)
                if ng != m.nguon:
                    loai = theo_ma[m.ma][0]
                    moi = replace(m, nguon=ng)
                    phan[loai] = [(k, moi if k == "muc" and x.ma == m.ma else x) for k, x in phan[loai]]
                    theo_ma[m.ma] = (loai, moi)
                    doi.add(loai)
            elif "luongui" in tt:
                ma = tt["luongui"]
                if not isinstance(ma, str) or ma not in theo_ma:
                    raise LoiTriThuc("không có mã dòng")
                m, bat = theo_ma[ma][1], tt.get("bat")
                if m.den or not isinstance(bat, bool):
                    raise LoiTriThuc("dòng đã hết hiệu lực" if m.den else "thao tác không hợp lệ")
                toida = tt.get("toida")
                if bat and not m.luongui and isinstance(toida, int) and \
                        sum(1 for _, x in theo_ma.values() if x.luongui and x.con_hieu_luc(ngay)) >= toida:
                    raise DaDuLuonGui("đã đủ số mục luôn gửi")
                if bat != m.luongui:
                    loai = theo_ma[ma][0]
                    moi = replace(m, luongui=bat)
                    phan[loai] = [(k, moi if k == "muc" and x.ma == ma else x) for k, x in phan[loai]]
                    theo_ma[ma] = (loai, moi)
                    doi.add(loai)
            elif "khoa" in tt:
                ma = tt["khoa"]
                if not isinstance(ma, str) or ma not in theo_ma:
                    raise LoiTriThuc("không có mã dòng")
                m, bat = theo_ma[ma][1], tt.get("bat")
                if m.den or not isinstance(bat, bool):
                    raise LoiTriThuc("dòng đã hết hiệu lực" if m.den else "thao tác không hợp lệ")
                if bat != m.khoa:
                    loai = theo_ma[ma][0]
                    moi = replace(m, khoa=bat)
                    phan[loai] = [(k, moi if k == "muc" and x.ma == ma else x) for k, x in phan[loai]]
                    theo_ma[ma] = (loai, moi)
                    doi.add(loai)
            elif "noi" in tt:
                m = lay(tt["noi"])
                lk = tt.get("lienket")
                if not isinstance(lk, str) or not LIEN_KET.fullmatch(lk) \
                        or lk.split("#^")[1] not in theo_ma:
                    raise LoiTriThuc("liên kết không hợp lệ")
                if lk not in m.lienket:
                    loai = theo_ma[m.ma][0]
                    moi = replace(m, lienket=[*m.lienket, lk])
                    phan[loai] = [(k, moi if k == "muc" and x.ma == m.ma else x) for k, x in phan[loai]]
                    theo_ma[m.ma] = (loai, moi)
                    doi.add(loai)
            else:
                raise LoiTriThuc("thao tác không hợp lệ")
        _f04_chan(ma_bonao, bo, thumuc_dl)
        if not doi:
            return {"commit": None, "ma_moi": ma_moi, "bo": bo}
        cac = [((TEP[loai],), viet_chu(phan[loai])) for loai in LOAI if loai in doi]
        kq = bonao.ghi_nhieu_va_commit(ma_bonao, cac, thongdiep, thumuc_dl=thumuc_dl)
        return {"commit": kq["commit"], "ma_moi": ma_moi, "bo": bo}


def them(ma_bonao: str, muc: dict, ngay: str, thumuc_dl: Path | None = None) -> dict:
    return ap_dung(ma_bonao, [{"them": muc}], ngay, "hoc: thêm mục", thumuc_dl)


def sua(ma_bonao: str, ma: str, muc_moi: dict, ngay: str, thumuc_dl: Path | None = None) -> dict:
    return ap_dung(ma_bonao, [{"sua": ma, "moi": muc_moi}], ngay, "hoc: sửa mục", thumuc_dl)


def go(ma_bonao: str, ma: str, ngay: str, thumuc_dl: Path | None = None) -> dict:
    return ap_dung(ma_bonao, [{"go": ma}], ngay, "hoc: hết hiệu lực", thumuc_dl)


def doi_nguon(ma_bonao: str, ma: str, nguon: str, ngay: str, thumuc_dl: Path | None = None) -> dict:
    return ap_dung(ma_bonao, [{"doi_nguon": ma, "nguon": nguon}], ngay, "hoc: đổi nguồn", thumuc_dl)


_H16_NGUON = re.compile(r"\[\[sources/[0-9A-HJKMNP-TV-Z]{26}/([0-9A-HJKMNP-TV-Z]{26})\.md\]\]")


def _chon_dong(ma_bonao: str, ngay: str, them, thumuc_dl: Path | None) -> list:
    """Mã các mục còn hiệu lực mà MỌI nguồn tài liệu đã gỡ – tính cả `them` (H16 sắp gỡ, dùng để đếm trước khi xóa thư mục,
    0.12.4 T124-09 M6). Bản bị thay (cùng điều kiện `chimuc.nguon_dong`) không tính là đã gỡ."""
    from maychu.dulieu import chimuc, ketnoi
    mo = [m for m in doc_het(ma_bonao, thumuc_dl) if not m.den and not m.khoa and m.tu <= ngay]
    theo = {m.ma: _H16_NGUON.findall(m.nguon) for m in mo}
    ds = sorted({h for hs in theo.values() for h in hs})
    if not ds:
        return []
    cn = ketnoi.mo("Bot", thumuc_dl)
    try:
        dau = ",".join("?" for _ in ds)
        go_roi = {r[0] for r in cn.execute(f"SELECT id FROM tailieu_gan WHERE id IN ({dau}) AND go_luc IS NOT NULL", ds)}
        go_roi |= set(them) & set(ds)
        # T124-08 KD2-N1 (QĐ507: THAY → chờ rà, CHỈ GỠ → hết hiệu lực): bản bị thay cũng có `go_luc` – loại ra, cùng
        # điều kiện "bị thay" với `chimuc.nguon_dong`; mục có nguồn bị thay chờ mẻ rà, không đóng ở đây.
        go_roi -= {r[0] for r in cn.execute(f"SELECT thay_cho_id FROM tailieu_gan WHERE thay_cho_id IN ({dau})"
                                            f" AND boc_trangthai IN {chimuc.SQL_DA_VAO_KHO}", ds)}
    finally:
        cn.close()
    return [ma for ma, hs in theo.items() if hs and all(h in go_roi for h in hs)]


def dem_theo_nguon_go(ma_bonao: str, them, ngay: str, thumuc_dl: Path | None = None) -> int:
    """0.12.4 T124-09 M6 (QĐ835, chữ T6-06): số mục sẽ hết hiệu lực nếu gỡ thêm các H16 `them` – chỉ đọc, 0 commit."""
    with bonao.KHOA_GIT:
        return len(_chon_dong(ma_bonao, ngay, them, thumuc_dl))


def dong_theo_nguon_go(ma_bonao: str, ngay: str, ly_do: str, thumuc_dl: Path | None = None) -> dict:
    """0.12.3 T123-06a (QĐ507; CDA 6.30.7 P4): mục còn hiệu lực mà MỌI nguồn tài liệu đã gỡ (H16 có `go_luc`) → hết hiệu
    lực ngày `ngay`, 01 commit `hoc: hết hiệu lực – nguồn đã gỡ …` (máy chủ chọn, 0 lượt AI). Mục còn ≥ 01 nguồn chưa gỡ,
    mục không có nguồn tài liệu, dòng `@khoa`, dòng hiệu lực từ sau `ngay` → giữ. Quét cả sổ nên lần gỡ sau ghi bù mục còn
    sót khi commit trước lỗi. 0 mục → 0 commit. Trả {commit, ma: [mã đã đóng]}.
    0.12.4 T124-07: đọc sổ → chọn mục → ghi nằm trọn dưới `bonao.KHOA_GIT` (khóa lặp lại được, `ap_dung` lấy lại cùng
    khóa): 02 lần gỡ cùng lúc thì lần sau đọc sổ SAU khi lần trước đã đóng mục → 0 mục, 0 lỗi, 0 dòng F04 lỗi thừa."""
    with bonao.KHOA_GIT:
        dong = _chon_dong(ma_bonao, ngay, (), thumuc_dl)
        if not dong:
            return {"commit": None, "ma": []}
        kq = ap_dung(ma_bonao, [{"go": ma} for ma in dong], ngay, f"hoc: hết hiệu lực – nguồn đã gỡ ({ly_do})", thumuc_dl)
        return {"commit": kq["commit"], "ma": dong}
