"""Tệp quy tắc và khuôn tệp tải lên màn 27 "Kỹ năng, quy tắc" (0.11.0 P7: PD25, PD26, PD28, PD30; QĐ623, QĐ630 +
Đính chính, QĐ631, QĐ639, QĐ641, QĐ695, QĐ697; CDA phiếu 18 mục 9.3–9.6, phiếu 16 mục 9.41).

- `doc_dau_tep`: khối `---` đầu tệp; chỉ đọc `kieu`, `ma`, `ten`, `mota`, `khinao` (bỏ trường khác của kho tài liệu).
- `kiem_khuon`: danh sách dòng lỗi `{dong, ma_loi, chu}` (chữ QĐ639 cột A); rỗng = đạt.
- `cat_phan_gui`: phần bộ quy tắc chung gửi AI = dòng `# ` tiêu đề + từ `## Phần 1.` tới hết Phần 8 (QĐ631). Số ký tự
  trên màn và trong chuông (08) đều là `len(cat_phan_gui(...))` (G09, Đính chính QĐ628).
- 03 loại tệp quy tắc (lõi, phụ lục, bản nền quy tắc học) ghi ở `<dữ liệu>/bonao/` + 01 commit git `quytac:` (PD28);
  phụ lục Ngừng = chuyển sang `Quytac_Chung_AI/.ngung/<ma>.md`, Bật lại = chuyển về (QĐ697). Mọi lần ghi git giữ
  `bonao.KHOA_GIT` (PD28 C5 (a)). Kỹ năng (G13) ở `kynang.py`.
- Mức cảnh báo lõi 8.000 ký tự đọc ở thông số P01 (QĐ695 – TAM P02 đã chốt), không viết cứng ở chỗ dùng.
"""
import codecs
import logging
import os
import re
from pathlib import Path

from maychu.dulieu import bonao

log = logging.getLogger("igm360.quytac")

KIEU = ("kynang", "quytac_chung", "phuluc", "quytac_hoc")   # QĐ630
TRUONG_DOC = ("kieu", "ma", "ten", "mota", "khinao")         # QĐ630 luật 5
MOTA_TOIDA = 150                                             # QĐ623
THAN_TOIDA = 12_000                                          # QĐ623 (kỹ năng; phiếu 18 dòng 106)
# Loại có trần thân 12.000 ký tự: kỹ năng, phụ lục, bản nền quy tắc học (CPO SOAT-P7-MA-KQ-NHAN, CDA DOC-KHOI-TIEUCHI)
CO_TRAN_THAN = ("kynang", "phuluc", "quytac_hoc")
# QĐ717 (anh "B. Chặn 50.000"): lõi – PHẦN GỬI AI (`cat_phan_gui`) vượt mức chặn thì không nhận tệp; mức ở thông số
# (DANHMUC `thongso`, đổi được ở Cài đặt › Thông số), cạnh mức cảnh báo 8.000 (QĐ695, giữ nguyên). Đọc MỖI lần tải;
# giá trị lạ / ≤ 0 → mặc định (K-c4)
TEN_MUC_CHAN = "quytac_chung_muc_chan"
MUC_CHAN_MAC_DINH = "50000"
# CPO QD717-KC-CHOT (CDA phiếu 18 mục 13): trần TOÀN TỆP lõi = 02 × mức chặn (mặc định 100.000 ký tự), tính từ dòng
# mức chặn – 0 dòng thông số mới. Áp cả cho phần đầu tệp chưa đóng khối (chưa biết loại). Tệp lõi thật hiện 10.223 ký tự.
HE_SO_TRAN_TEP = 2
KHINAO_PHAN = ("Hành động", "Đối tượng", "Cách làm")         # QĐ623 "khinao 03 phần"; nhãn QĐ640 (20)
THUMUC_NGUNG = ".ngung"                                      # QĐ697 (TAM P01 đã chốt)
TEN_MUC = "quytac_chung_muc_canhbao"                         # QĐ695 – dòng DANHMUC `thongso` (đổi ở Cài đặt › Thông số)
MUC_MAC_DINH = "8000"
_MA_KYNANG = re.compile(r"[a-z0-9-]+")                       # PD26: kỹ năng chỉ a–z, 0–9, `-`
_MA_PHULUC = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")       # phụ lục: `ma` là tên tệp `<ma>.md` – không `/`, `\`, `..`

# QĐ639 cột A (anh "Chọn A") – bảng chữ Bangdulieu_Manhinh_GD2.md dòng 104; ghim từng ký tự
# (09) tiêu đề "Chưa tải lên: tệp sai khuôn", (16) ghi chú "Sửa tệp rồi tải lại. Bản đang dùng giữ nguyên." ở giao diện
CHU_KHUON = {
    "thieu_kieu": "Đầu tệp · Thiếu loại tệp (kieu)",                                      # (10)
    "khong_khoi_dau": "Đầu tệp · Thiếu khối khai báo mở đầu bằng dòng ---",              # (11)
    "quytac_thieu_moc": 'Thân · Thiếu dòng tiêu đề "# " hoặc mốc "## Phần 1." (tệp quy tắc chung)',   # (12)
    "kieu_la": 'Dòng {n} · Loại tệp (kieu) "{gt}" không nhận – chỉ nhận kynang, quytac_chung, phuluc, quytac_hoc',  # (13)
    "ma_trung": 'Dòng {n} · Mã (ma) "{ma}" đã dùng cho {loai}',                          # (14)
    # (15) lỗi từng dòng: tên tiếng Việt trước, tên trường trong ngoặc (ví dụ đã duyệt ở bảng chữ dòng 104)
    "thieu_ten_kynang": "{vt} · Thiếu tên kỹ năng (ten)",
    "mota_dai": "Dòng {n} · Mô tả (mota) dài {so} ký tự, tối đa {toida}",
    "than_dai": "Thân · Dài {so} ký tự, tối đa {toida}",
    "khinao_thieu": "Dòng {n} · Khi nào dùng (khinao) thiếu phần {phan}",
}
# TẠM – chưa có ở QĐ (P7, chờ CDO soạn / CPO trình; viết theo luật (15) "tên tiếng Việt trước, tên trường trong ngoặc")
CHU_KHUON_TAM = {
    "thieu_ten": "{vt} · Thiếu tên (ten)",
    "thieu_ma": "{vt} · Thiếu mã (ma)",
    "thieu_mota": "{vt} · Thiếu mô tả (mota)",
    "thieu_khinao": "{vt} · Thiếu khi nào dùng (khinao)",
    "ma_kynang_sai": 'Dòng {n} · Mã (ma) "{ma}" chỉ nhận chữ thường a–z, số 0–9 và dấu -',
    "ma_co_a_cong": 'Dòng {n} · Mã (ma) "{ma}" không nhận dấu @',
    "ma_phuluc_sai": 'Dòng {n} · Mã (ma) "{ma}" chỉ nhận chữ, số và dấu - _ .',
    "khong_doc_duoc": "Đầu tệp · Tệp không đọc được chữ (cần mã UTF-8)",
    # dừng đọc sớm (K-b): chưa biết đủ số ký tự thân nên không ghi được số đúng của dòng (15) "Thân · Dài {n} ký tự…"
    "than_dai_som": "Thân · Dài quá {toida} ký tự",   # K-SOM cột A (CDO mục 1h, CPO CHU-DUNGSOM-NHAN) – không lặp số
    # T2-02 (PD37, QĐ617 "Phần 2, Phần 6 LUÔN ở lõi"): phụ lục có mục Phần 2 / Phần 6 → từ chối. TẠM – CHƯA CÓ CỘT A
    # (Danhsach_Chu_Tam_0110 chưa có dòng này): CTO-phụ viết theo luật (15), chờ CDO soạn / CPO trình (QĐ648)
    "phuluc_phan_loi": 'Dòng {n} · Phụ lục không được chứa mục "{muc}" – mục này luôn ở bộ quy tắc chung',
}
# QĐ617: Phần 2 (số liệu – chống bịa), Phần 6 (an toàn) luôn ở lõi → dòng tiêu đề mục `## Phần 2` / `## Phần 6` trong thân
# phụ lục bị từ chối (cho phép tới 03 dấu cách đầu dòng như tiêu đề markdown; "## Phần 20", "### Phần 2" không tính)
_RE_PHAN_LOI = re.compile(r"^ {0,3}##[ \t]+Phần[ \t]+[26](?!\d)")
# TẠM – chưa có ở QĐ: tên loại trong dòng (14) "{loại khác}" (bản bấm thử DM ghi "Kỹ năng")
TEN_LOAI = {"kynang": "Kỹ năng", "quytac_chung": "Bộ quy tắc chung", "phuluc": "Phụ lục",
            "quytac_hoc": "Bản nền quy tắc học"}


# ---------------- Đọc tệp ----------------
def chuan_chu(du_lieu) -> str:
    """Bỏ dấu BOM, đổi CRLF / CR → LF (CDA 9.8: chuẩn hóa im lặng, không coi là lỗi). Byte không phải UTF-8 → ValueError."""
    if isinstance(du_lieu, (bytes, bytearray)):
        du_lieu = bytes(du_lieu).decode("utf-8")   # UnicodeDecodeError là ValueError
    if du_lieu.startswith("﻿"):
        du_lieu = du_lieu[1:]
    return du_lieu.replace("\r\n", "\n").replace("\r", "\n")


def doc_dau_tep(chu: str) -> dict:
    """Khối đầu tệp = các dòng giữa dòng `---` đầu tiên (dòng 1) và dòng `---` kế tiếp (Đính chính QĐ630: `kieu` ở vị
    trí bất kỳ trong khối). Trả {co_khoi, truong: {tên: (giá trị, số dòng)}, than, dong_than}. Chỉ giữ `TRUONG_DOC`;
    trường lặp lấy dòng đầu. `than` = phần sau dòng `---` đóng khối (đã cắt khối đầu – QĐ630 luật 6)."""
    dong = chu.split("\n")
    if not dong or dong[0].strip() != "---":
        return {"co_khoi": False, "truong": {}, "than": chu, "dong_than": 1}
    dong_dong = next((i for i in range(1, len(dong)) if dong[i].strip() == "---"), None)
    if dong_dong is None:
        return {"co_khoi": False, "truong": {}, "than": chu, "dong_than": 1}
    truong = {}
    for i in range(1, dong_dong):
        ten, hai_cham, gt = dong[i].partition(":")
        ten = ten.strip()
        if hai_cham and ten in TRUONG_DOC and ten not in truong:
            truong[ten] = (gt.strip(), i + 1)
    return {"co_khoi": True, "truong": truong, "than": "\n".join(dong[dong_dong + 1:]), "dong_than": dong_dong + 2}


def tach_mota_khinao(gt: str | None) -> tuple[str, str]:
    """G13 `mota_khinao` (phiếu 18 dòng 319: `mota` + `khinao` → `mota_khinao`) lưu JSON {mota, khinao}."""
    import json
    try:
        d = json.loads(gt or "{}")
        return str(d.get("mota") or ""), str(d.get("khinao") or "")
    except (TypeError, ValueError):
        return gt or "", ""


def gop_mota_khinao(mota: str, khinao: str) -> str:
    import json
    return json.dumps({"mota": mota, "khinao": khinao}, ensure_ascii=False)


def cat_phan_gui(chu: str) -> str:
    """PD25 (QĐ631 "A + tiêu đề"): dòng `# ` tiêu đề + từ `## Phần 1.` tới trước mục `## ` đầu tiên không phải
    "Phần …" (bỏ khối `---`, "Cách dùng", "Điểm CPO đề xuất thêm", "Lịch sử"). Thiếu tiêu đề hoặc mốc → chuỗi rỗng."""
    than = doc_dau_tep(chuan_chu(chu))["than"]
    dong = than.split("\n")
    tieude = next((x for x in dong if x.startswith("# ")), None)
    dau = next((i for i, x in enumerate(dong) if x.startswith("## Phần 1.")), None)
    if tieude is None or dau is None:
        return ""
    cuoi = next((i for i in range(dau + 1, len(dong)) if dong[i].startswith("## ") and not dong[i].startswith("## Phần ")),
                len(dong))
    return tieude.rstrip() + "\n\n" + "\n".join(dong[dau:cuoi]).strip()


def do_dai_gui(chu: str) -> int:
    """Số ký tự lõi gửi AI – 01 cách đếm cho màn 27 và chuông (08) (G09)."""
    return len(cat_phan_gui(chu))


# ---------------- Kiểm khuôn ----------------
DAU_TEP, THAN, CA_TEP = "Đầu tệp", "Thân", "Cả tệp"   # nhãn vị trí khi lỗi không ở 01 dòng (QĐ639 (10), (11), (12), (15))


def _loi(ma_loi: str, chu: str, dong: int | str = DAU_TEP) -> dict:
    """`dong` = số dòng trong tệp, hoặc nhãn "Đầu tệp" / "Thân"; `chu` = câu đủ (mở đầu bằng "Dòng n · " / nhãn)."""
    return {"dong": dong, "ma_loi": ma_loi, "chu": chu}


def _vt(dong: int | None) -> str:
    return f"Dòng {dong}" if dong else DAU_TEP


def kiem_khuon(chu: str, ma_da_dung: dict | None = None, muc_chan: int | None = None) -> list[dict]:
    """PD26: kiểm khuôn tệp tải lên (đã `chuan_chu`). `ma_da_dung` = {ma: kieu} đang có trên máy chủ (04 loại).
    Trả [] khi đạt; mỗi dòng lỗi {dong, ma_loi, chu} – `dong` = số dòng trong tệp, hoặc "Đầu tệp" / "Thân"."""
    d = doc_dau_tep(chu)
    if not d["co_khoi"]:
        return [_loi("khong_khoi_dau", CHU_KHUON["khong_khoi_dau"])]
    t = d["truong"]
    if "kieu" not in t or not t["kieu"][0]:
        return [_loi("thieu_kieu", CHU_KHUON["thieu_kieu"])]
    kieu, dong_kieu = t["kieu"]
    if kieu not in KIEU:
        return [_loi("kieu_la", CHU_KHUON["kieu_la"].format(n=dong_kieu, gt=kieu), dong_kieu)]
    loi = []
    ma, dong_ma = t.get("ma", ("", None))
    if not ma:
        loi.append(_loi("thieu_ma", CHU_KHUON_TAM["thieu_ma"].format(vt=_vt(dong_ma)), dong_ma or DAU_TEP))
    elif kieu == "kynang" and not _MA_KYNANG.fullmatch(ma):
        loi.append(_loi("ma_sai", CHU_KHUON_TAM["ma_kynang_sai"].format(n=dong_ma, ma=ma), dong_ma))
    elif "@" in ma:   # PD26: mọi loại cấm `@` (F04 tách `ma` theo `@` – PD33)
        loi.append(_loi("ma_sai", CHU_KHUON_TAM["ma_co_a_cong"].format(n=dong_ma, ma=ma), dong_ma))
    elif kieu == "phuluc" and not _MA_PHULUC.fullmatch(ma):
        loi.append(_loi("ma_sai", CHU_KHUON_TAM["ma_phuluc_sai"].format(n=dong_ma, ma=ma), dong_ma))
    elif ma_da_dung and ma in ma_da_dung and ma_da_dung[ma] != kieu:   # QĐ630 luật 4: `ma` duy nhất trên 04 loại
        loi.append(_loi("ma_trung", CHU_KHUON["ma_trung"].format(n=dong_ma, ma=ma, loai=TEN_LOAI[ma_da_dung[ma]]),
                        dong_ma))
    ten, dong_ten = t.get("ten", ("", None))
    if not ten:
        mau = CHU_KHUON["thieu_ten_kynang"] if kieu == "kynang" else CHU_KHUON_TAM["thieu_ten"]
        loi.append(_loi("thieu_ten", mau.format(vt=_vt(dong_ten)), dong_ten or DAU_TEP))
    can_mota = kieu in ("kynang", "phuluc")   # lõi, quy tắc học không có mô tả / khi nào dùng (tệp mẫu QĐ630)
    mota, dong_mota = t.get("mota", ("", None))
    if mota and len(mota) > MOTA_TOIDA:
        loi.append(_loi("mota_dai", CHU_KHUON["mota_dai"].format(n=dong_mota, so=_so(len(mota)), toida=_so(MOTA_TOIDA)),
                        dong_mota))
    elif can_mota and not mota:
        loi.append(_loi("thieu_mota", CHU_KHUON_TAM["thieu_mota"].format(vt=_vt(dong_mota)), dong_mota or DAU_TEP))
    if can_mota:
        khinao, dong_kn = t.get("khinao", ("", None))
        if not khinao:
            loi.append(_loi("thieu_khinao", CHU_KHUON_TAM["thieu_khinao"].format(vt=_vt(dong_kn)), dong_kn or DAU_TEP))
        else:
            for phan in KHINAO_PHAN:
                if not re.search(rf"(^|·)\s*{re.escape(phan)}\b[^·]*?[–-]", khinao):
                    loi.append(_loi("khinao_thieu", CHU_KHUON["khinao_thieu"].format(n=dong_kn, phan=phan), dong_kn))
    if kieu in CO_TRAN_THAN and len(d["than"]) > THAN_TOIDA:
        loi.append(_loi("than_dai", CHU_KHUON["than_dai"].format(so=_so(len(d["than"])), toida=_so(THAN_TOIDA)), THAN))
    if kieu == "phuluc":   # T2-02 (PD37): Phần 2, Phần 6 luôn ở lõi (QĐ617) – báo đúng số dòng trong tệp
        for i, x in enumerate(d["than"].split("\n")):
            if _RE_PHAN_LOI.match(x):
                loi.append(_loi("phuluc_phan_loi", CHU_KHUON_TAM["phuluc_phan_loi"].format(
                    n=d["dong_than"] + i, muc=x.strip()), d["dong_than"] + i))
    if kieu == "quytac_chung":
        gui = cat_phan_gui(chu)
        if not gui:   # QĐ631: thiếu "# " hoặc "## Phần 1." → từ chối
            loi.append(_loi("quytac_thieu_moc", CHU_KHUON["quytac_thieu_moc"], THAN))
        elif muc_chan is not None and len(gui) > muc_chan:   # QĐ717 (a) – Q24
            loi.append(loi_vuot_chan(_so(len(gui)), muc_chan))
        if muc_chan is not None and len(chu) > HE_SO_TRAN_TEP * muc_chan:   # QĐ717 (b) – Q25, trần cả tệp
            loi.append(loi_vuot_tran(_so(len(chu)), HE_SO_TRAN_TEP * muc_chan, chu))
    return loi


def _chu717(k: str) -> str:
    from maychu.hethong.caidat import thongso
    return thongso.CHU_QUYTAC_TAM[k]


def loi_vuot_chan(so: str | None, muc: int) -> dict:
    """Q24 (cột A TẠM): dòng lỗi + cách sửa; nút "Tách ra phụ lục" (QĐ645 (15)) giao diện gắn theo `ma_loi` (P12).
    `so` None = dừng đọc sớm (chưa có số thật) → câu Q24-SOM "dài quá {toida}" (không lặp số); cách sửa giữ như Q24."""
    chu = _chu717("Q24_som").format(toida=_so(muc)) if so is None else _chu717("Q24").format(so=so, toida=_so(muc))
    d = _loi("loi_vuot_chan", chu, THAN)
    d["cach_sua"] = _chu717("Q24_sua")
    return d


def loi_vuot_tran(so: str | None, tran: int, chu: str | None = None) -> dict:
    """Q25 (cột A TẠM): "Cả tệp · Dài {so}…"; cách sửa (khuôn QĐ645 (07)) chỉ khi có cả tệp để tính mục dài nhất.
    `so` None = dừng đọc sớm → câu Q25-SOM "Dài quá {toida}" + cách sửa Q25-SOM (rút các mục không gửi AI)."""
    if so is None:
        d = _loi("tep_vuot_tran", _chu717("Q25_som").format(toida=_so(tran)), CA_TEP)
        d["cach_sua"] = _chu717("Q25_som_sua")
        return d
    d = _loi("tep_vuot_tran", _chu717("Q25").format(so=so, toida=_so(tran)), CA_TEP)
    d["cach_sua"] = None
    if chu is not None:
        than = doc_dau_tep(chu)["than"].split("\n")
        muc, dau = [], None
        for i, x in enumerate(than + ["## "]):
            if x.startswith("## "):
                if dau is not None:
                    muc.append((len("\n".join(than[dau:i])), than[dau][3:].strip()))
                dau = i
        if muc:
            so_muc, ten = max(muc)
            d["cach_sua"] = (_chu717("Q25_sua").replace("{n}", _so(len(chu) - tran)).replace("{mục}", ten)
                             .replace("{số}", _so(so_muc)))
    return d


def _so(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ---------------- Đọc tệp tải lên theo khối (A13; CDA DOC-KHOI-TIEUCHI K-a, K-b) ----------------
class DocTaiLen:
    """Nhận thân yêu cầu A13 theo từng khối byte, không giữ cả tệp khi chưa cần (CDA DOC-KHOI-TIEUCHI; QĐ717; CPO
    QD717-KC-CHOT).
    K-a: giải mã UTF-8 tăng dần (`codecs.getincrementaldecoder` – ký tự nhiều byte cắt ở biên khối vẫn đúng), bỏ BOM,
    đổi CRLF / CR → LF như `chuan_chu`; số ký tự thân đếm sau dòng `---` đóng khối đầu tệp, đúng như `kiem_khuon`.
    K-b: kỹ năng / phụ lục / quy tắc học – thân vừa quá 12.000 ký tự thì DỪNG: trả lỗi khuôn, bỏ phần đã đọc, không ghi
    đĩa / git.
    K-c1: lõi – đếm DẦN phần gửi AI đúng luật `cat_phan_gui` (dòng `# ` đầu tiên + từ `## Phần 1.` tới trước mục `## `
    đầu tiên không phải "Phần …"); hết tệp thì `dem_gui()` = đúng `len(cat_phan_gui(...))`. Trong lúc đọc dùng cận dưới
    (đếm tới ký tự không trắng cuối cùng – `strip()` không làm số nhỏ đi; dòng chưa trọn mở đầu "#" chưa tính vì có thể
    là mục kết thúc). K-c2: cận dưới > mức chặn → DỪNG. K-c3: cả tệp (ký tự, gồm khối đầu tệp) > 02 × mức chặn → DỪNG,
    câu báo riêng; trần này cũng áp khi khối đầu tệp chưa đóng (chưa biết loại). Khối đầu tệp đóng mà loại thiếu / lạ →
    dừng ngay (10), (13); không mở đầu bằng khối → dừng ngay (11).
    `them(khoi)` → None (đọc tiếp) hoặc {loi: [...]} (dừng); `xong()` → {chu} hoặc {loi}."""

    def __init__(self, muc_chan: int | None = None):
        self.muc_chan = muc_chan if isinstance(muc_chan, int) and muc_chan > 0 else int(MUC_CHAN_MAC_DINH)
        self.tran_tep = HE_SO_TRAN_TEP * self.muc_chan
        self._giai = codecs.getincrementaldecoder("utf-8")("strict")
        self._dau = True        # chưa bỏ BOM
        self._cr = False        # khối trước kết thúc bằng "\r" (chờ xem có "\n" không)
        self._phan: list[str] = []
        self._tong = 0          # số ký tự cả tệp đã đọc (sau chuẩn hóa)
        self._kieu = None       # loại tệp khi khối đầu đã đóng ("" = chắc chắn không có khối đầu)
        self._dau_tep = None    # chữ khối đầu tệp (tới hết dòng `---` đóng) khi đã đóng
        self._than = 0          # số ký tự thân đã đọc
        self._cho = ""          # lõi: dòng thân chưa trọn (chờ "\n")
        self._td = None         # lõi: độ dài dòng tiêu đề `# ` đầu tiên (đã rstrip)
        self._pg = None         # lõi: None chưa gặp "## Phần 1." · "dang" đang đếm · "xong" đã hết Phần
        self._dem = 0           # lõi: số ký tự đoạn "## Phần 1." … đã đếm (gồm "\n" nối dòng)
        self._dem_nd = 0        # lõi: như `_dem` nhưng tới ký tự không trắng cuối cùng
        self.dung: dict | None = None

    def _chuan(self, s: str) -> str:
        if self._dau and s:
            self._dau = False
            if s.startswith("\ufeff"):
                s = s[1:]
        if self._cr:
            s = "\r" + s
            self._cr = False
        if s.endswith("\r"):
            s, self._cr = s[:-1], True
        return s.replace("\r\n", "\n").replace("\r", "\n")

    def _xet_dau(self) -> str:
        """Khối đầu tệp đã đóng chưa; đóng rồi thì biết loại, trả phần thân đã đọc (còn mở thì "")."""
        chu = "".join(self._phan)
        dong = chu.split("\n")
        dau = dong[0].strip()
        if len(dong) < 2:   # dòng đầu chưa trọn
            if dau and not "---".startswith(dau):
                self._kieu = ""   # chắc chắn không mở đầu bằng khối `---` → lỗi (11)
            return ""
        if dau != "---":
            self._kieu = ""
            return ""
        for i in range(1, len(dong) - 1):   # dòng cuối chưa chắc đã trọn
            if dong[i].strip() == "---":
                dau = "\n".join(dong[:i + 1]) + "\n"
                self._kieu = (doc_dau_tep(dau)["truong"].get("kieu") or ("",))[0] or "thieu"
                self._dau_tep = dau
                self._phan = [dau]
                return chu[len(dau):]
        return ""

    def _dong_loi(self, dong: str) -> None:
        """Lõi: 01 dòng thân trọn → cập nhật đếm phần gửi theo luật `cat_phan_gui`."""
        if self._td is None and dong.startswith("# "):
            self._td = len(dong.rstrip())
        if self._pg is None:
            if not dong.startswith("## Phần 1."):
                return
            self._pg = "dang"
            self._dem = len(dong)
        elif self._pg == "dang":
            if dong.startswith("## ") and not dong.startswith("## Phần "):
                self._pg = "xong"
                return
            self._dem += 1 + len(dong)
        else:
            return
        if dong.strip():
            self._dem_nd = self._dem - (len(dong) - len(dong.rstrip()))

    def _can_duoi_gui(self) -> int:
        """Cận dưới độ dài `cat_phan_gui` của phần đã đọc (tiêu đề chưa gặp tính 0)."""
        if self._pg is None:
            return 0
        nd = self._dem_nd
        if self._pg == "dang" and self._cho.strip() and not self._cho.startswith("#"):
            nd = self._dem + 1 + len(self._cho.rstrip())
        return (self._td + 2 if self._td is not None else 0) + nd

    def dem_gui(self) -> int:
        """Sau khi hết tệp: đúng `len(cat_phan_gui(chu))` (K-c1). Chưa có tiêu đề / mốc → 0."""
        if self._cho:
            self._dong_loi(self._cho)
            self._cho = ""
        if self._pg is None or self._td is None:
            return 0
        return self._td + 2 + self._dem_nd

    def _them_than(self, s: str) -> None:
        self._phan.append(s)
        self._than += len(s)
        if self._kieu == "quytac_chung":
            dong = (self._cho + s).split("\n")
            self._cho = dong.pop()
            for x in dong:
                self._dong_loi(x)

    def them(self, khoi: bytes) -> dict | None:
        if self.dung is not None:
            return self.dung
        try:
            s = self._chuan(self._giai.decode(khoi, final=False))
        except UnicodeDecodeError:
            return self._dung({"loi": [_loi("khong_doc_duoc", CHU_KHUON_TAM["khong_doc_duoc"])]})
        self._tong += len(s)
        if self._dau_tep is None:
            self._phan.append(s)
            than = self._xet_dau()
            if self._kieu == "":   # (11): không có khối đầu tệp – loại nào cũng từ chối, dừng ngay
                return self._dung({"loi": [_loi("khong_khoi_dau", CHU_KHUON["khong_khoi_dau"])]})
            if self._dau_tep is not None:
                if self._kieu not in KIEU:   # (10), (13): biết ngay từ khối đầu tệp
                    return self._dung({"loi": kiem_khuon(self._dau_tep)})
                self._them_than(than)
        else:
            self._them_than(s)
        if self._kieu in CO_TRAN_THAN:
            return self._dung(self._loi_dai()) if self._than > THAN_TOIDA else None
        if self._kieu == "quytac_chung" and self._can_duoi_gui() > self.muc_chan:   # K-c2
            # dừng sớm: chưa đọc hết phần gửi → câu Q24-SOM "dài quá {toida}" (CPO CHU-DUNGSOM-NHAN, không lặp số)
            return self._dung({"loi": [loi_vuot_chan(None, self.muc_chan)], "dung_som": True})
        if self._tong > self.tran_tep:   # K-c3: lõi, hoặc khối đầu tệp chưa đóng
            return self._dung({"loi": [loi_vuot_tran(None, self.tran_tep)], "dung_som": True})   # Q25-SOM
        return None

    def _loi_dai(self) -> dict:
        """Lỗi khuôn khi dừng sớm: kiểm khối đầu tệp + 12.001 ký tự thân đầu (các dòng lỗi khác của khối đầu vẫn báo),
        dòng thân dài thay bằng câu "dài hơn 12.000" (chưa đọc hết nên không có số đúng)."""
        than = "".join(self._phan[1:])[:THAN_TOIDA + 1]
        loi = [x if x["ma_loi"] != "than_dai" else
               _loi("than_dai", CHU_KHUON_TAM["than_dai_som"].format(toida=_so(THAN_TOIDA)), THAN)
               for x in kiem_khuon(self._dau_tep + than)]
        return {"loi": loi, "dung_som": True}

    def _dung(self, kq: dict) -> dict:
        self._phan, self._cho = [], ""   # K-b, K-c2, K-c3: bỏ phần đã đọc
        self.dung = kq
        return kq

    def xong(self) -> dict:
        if self.dung is not None:
            return self.dung
        try:
            cuoi = self._giai.decode(b"", final=True)
        except UnicodeDecodeError:
            return self._dung({"loi": [_loi("khong_doc_duoc", CHU_KHUON_TAM["khong_doc_duoc"])]})
        s = self._chuan(cuoi) + ("\n" if self._cr else "")
        self._cr = False
        if self._dau_tep is None:
            self._phan.append(s)
        else:
            self._them_than(s)
        chu = "".join(self._phan)
        self._phan = []
        return {"chu": chu}


# ---------------- Mức cảnh báo (QĐ695), mức chặn (QĐ717) của lõi – đọc MỖI lần dùng ----------------
def _doc_so(ten: str, mac_dinh: str, thumuc: Path | None, sap: bool = False) -> int:
    """Thông số số nguyên dương; trống / lạ / ≤ 0 → mặc định (K-c4). `sap` = giá trị sắp áp dụng (`thongso.doc_sap`)."""
    from maychu.hethong.caidat import thongso
    doc = thongso.doc_sap if sap else thongso.doc_mot
    try:
        n = int(float(doc(ten, mac_dinh, thumuc) or mac_dinh))
    except (TypeError, ValueError, OverflowError):
        return int(mac_dinh)
    return n if n > 0 else int(mac_dinh)


def muc_chan(thumuc: Path | None = None) -> int:
    """QĐ717: mức chặn phần gửi AI của lõi (mặc định 50.000)."""
    return _doc_so(TEN_MUC_CHAN, MUC_CHAN_MAC_DINH, thumuc)


def muc_canh_bao(thumuc: Path | None = None) -> int:
    """QĐ695: mức cảnh báo lõi (mặc định 8.000)."""
    return _doc_so(TEN_MUC, MUC_MAC_DINH, thumuc)


def nhac_muc(thumuc: Path | None = None) -> str | None:
    """QĐ717 – Q26 (cột A TẠM): dòng nhắc ở Thông số khi mức báo > mức không nhận; không chặn lưu. Bình thường → None.
    L-P8-2 (CPO SUALOI-P8-HOI-TL chọn A, 29/11): xét cặp SẮP áp dụng trước (hộp Sửa mặc định ngày mai – báo ngay lúc đặt,
    số trong câu là số sắp áp dụng), rồi cặp đang áp dụng hôm nay."""
    for sap in (True, False):
        canh = _doc_so(TEN_MUC, MUC_MAC_DINH, thumuc, sap)
        chan = _doc_so(TEN_MUC_CHAN, MUC_CHAN_MAC_DINH, thumuc, sap)
        if canh > chan:
            return _chu717("Q26").format(canh=_so(canh), chan=_so(chan))
    return None


# ---------------- Tệp quy tắc trong `bonao/` (PD28) ----------------
def goc(thumuc: Path | None = None) -> Path:
    return bonao.thumuc_bonao(thumuc)


def khoa_tep(kieu: str, ma: str) -> str:
    """Đường tương đối cố định của 01 tệp quy tắc trong kho cha (khóa bản: lịch sử commit đọc theo khóa này)."""
    if kieu == "quytac_chung":
        return bonao.TEP_LOI
    if kieu == "quytac_hoc":
        return bonao.TEP_HOC
    if kieu == "phuluc" and _MA_PHULUC.fullmatch(ma or ""):
        return f"{bonao.THUMUC_PHULUC}/{ma}.md"
    raise ValueError("không phải tệp quy tắc")


def _duong_ngung(ma: str) -> str:
    return f"{bonao.THUMUC_PHULUC}/{THUMUC_NGUNG}/{ma}.md"


def duong_hien(kieu: str, ma: str, thumuc: Path | None = None) -> Path | None:
    """Tệp đang có của 01 quy tắc (phụ lục đã ngừng nằm trong `.ngung/`); chưa có → None."""
    g = goc(thumuc)
    p = g / khoa_tep(kieu, ma)
    if p.is_file():
        return p
    if kieu == "phuluc" and (g / _duong_ngung(ma)).is_file():
        return g / _duong_ngung(ma)
    return None


def ds_tep(thumuc: Path | None = None) -> list[dict]:
    """Mọi tệp quy tắc đang có: [{kieu, ma, ten, khoa, duong, ngung}] – `ma`, `ten` đọc ở khối đầu tệp."""
    g = goc(thumuc)
    ra = []
    for kieu, p, ngung in ([("quytac_chung", g / bonao.TEP_LOI, False)]
                           + [("phuluc", x, False) for x in sorted((g / bonao.THUMUC_PHULUC).glob("*.md"))]
                           + [("phuluc", x, True) for x in sorted((g / bonao.THUMUC_PHULUC / THUMUC_NGUNG).glob("*.md"))]
                           + [("quytac_hoc", g / bonao.TEP_HOC, False)]):
        if not p.is_file() or p.is_symlink():
            continue
        if kieu == "phuluc" and not _MA_PHULUC.fullmatch(p.stem):
            continue   # tệp không do máy chủ đặt tên: bỏ qua
        try:
            t = doc_dau_tep(chuan_chu(p.read_bytes()))["truong"]
        except (OSError, ValueError):
            t = {}
        ma = p.stem if kieu == "phuluc" else (t.get("ma") or ("",))[0]
        ra.append({"kieu": kieu, "ma": ma, "ten": (t.get("ten") or ("",))[0], "khoa": khoa_tep(kieu, ma),
                   "duong": p, "ngung": ngung})
    return ra


def ds_phuluc_dung(thumuc: Path | None = None) -> list[tuple[str, Path]]:
    """T2-02 (PD37): phụ lục ĐANG DÙNG [(stem, đường)] – cùng luật lọc của `ds_tep` (bỏ `.ngung/`, liên kết mềm, tên tệp không
    do máy chủ đặt), xếp theo tên tệp. Chỉ liệt kê thư mục, KHÔNG mở tệp (bảng tra của công cụ đọc kỹ năng dựng mỗi lần gọi)."""
    thu = goc(thumuc) / bonao.THUMUC_PHULUC
    return [(p.stem, p) for p in sorted(thu.glob("*.md"))
            if p.is_file() and not p.is_symlink() and _MA_PHULUC.fullmatch(p.stem)]


def doc_phuluc(p: Path) -> dict:
    """Khối đầu tệp + thân (đã cắt khối đầu) của 01 tệp phụ lục: {ten, mota, khinao, than}. Lỗi đọc → OSError / ValueError."""
    d = doc_dau_tep(chuan_chu(p.read_bytes()))
    t = d["truong"]
    return {"ten": (t.get("ten") or ("",))[0], "mota": (t.get("mota") or ("",))[0],
            "khinao": (t.get("khinao") or ("",))[0], "than": d["than"]}


def doc_loi(thumuc: Path | None = None) -> str | None:
    """Chữ tệp lõi bộ quy tắc chung đang dùng; chưa có → None."""
    p = goc(thumuc) / bonao.TEP_LOI
    try:
        return chuan_chu(p.read_bytes())
    except (OSError, ValueError):
        return None


def _git(thumuc: Path | None, *doi_so: str):
    return bonao.chay_git(goc(thumuc), *doi_so)


def _lich_su(thumuc: Path | None) -> list[tuple[str, str, str]]:
    """[(commit, lúc, thông điệp)] của kho cha, cũ → mới. Chưa có git / kho / commit → []."""
    if not bonao._git() or not bonao.la_kho_git(goc(thumuc)):
        return []
    r = _git(thumuc, "log", "--reverse", "--format=%H%x1f%cI%x1f%s")
    if r.returncode != 0:
        return []
    ra = []
    for dong in r.stdout.splitlines():
        h, _, phan = dong.partition("\x1f")
        luc, _, td = phan.partition("\x1f")
        ra.append((h, luc, td))
    return ra


def cac_ban(khoa: str, thumuc: Path | None = None) -> list[dict]:
    """Các bản của 01 tệp quy tắc theo lịch sử commit `quytac: tai_len|tra_ve <khoa> ban <n>` (cũ → mới).
    [{ban, luc, commit}]. Commit Ngừng / Bật lại không phải bản mới."""
    mau = re.compile(rf"quytac: (?:tai_len|tra_ve) {re.escape(khoa)} ban (\d+)(?: |$)")
    ra = []
    for h, luc, td in _lich_su(thumuc):
        m = mau.match(td)
        if m:
            ra.append({"ban": int(m.group(1)), "luc": luc, "commit": h})
    return ra


def ngung_tu(khoa: str, thumuc: Path | None = None) -> str | None:
    """Lúc ngừng gần nhất của phụ lục (commit `quytac: ngung <khoa>`) – dòng QĐ640 (21) "đã ngừng từ {ngày giờ}"."""
    luc = [x[1] for x in _lich_su(thumuc) if x[2] == f"quytac: ngung {khoa}"]
    return luc[-1] if luc else None


def noi_dung_ban(kieu: str, ma: str, ban: int, thumuc: Path | None = None) -> str | None:
    khoa = khoa_tep(kieu, ma)
    c = next((x for x in cac_ban(khoa, thumuc) if x["ban"] == ban), None)
    if not c:
        return None
    for duong in (khoa, _duong_ngung(ma)) if kieu == "phuluc" else (khoa,):
        r = _git(thumuc, "show", f"{c['commit']}:{duong}")
        if r.returncode == 0:
            return r.stdout
    return None


class LoiGit(RuntimeError):
    """Máy chưa có git / kho cha lỗi / commit lỗi – không ghi nửa chừng (PD28)."""


def _ghi_tep(p: Path, chu: str) -> None:
    """Ghi nguyên tử (tệp tạm cùng thư mục rồi đổi tên 01 lần); tệp 600, thư mục 700 (như `hoso`, `bonao.khoi_tao`).
    Tệp tạm `.<tên>.<pid>.tam` bị `.gitignore` danh sách cho phép bỏ ở gốc; trong `Quytac_Chung_AI/` thì `git add`
    chỉ gọi đúng đường tệp quy tắc nên không vào kho."""
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(p.parent, 0o700)
    except OSError:
        pass
    tam = p.with_name(f".{p.name}.{os.getpid()}.tam")
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(chu)
    os.replace(tam, p)
    os.chmod(p, 0o600)


def _commit(thumuc: Path | None, duong: list[str], thongdiep: str) -> None:
    """`git add -A -- <đường>` + commit (đang giữ `bonao.KHOA_GIT`). Lỗi → LoiGit (người gọi trả tệp về như cũ)."""
    r = _git(thumuc, "add", "-A", "--", *duong)
    if r.returncode != 0:
        raise LoiGit("git add lỗi")
    r = _git(thumuc, "commit", "-q", "-m", thongdiep)
    if r.returncode != 0:
        raise LoiGit("git commit lỗi")


def ghi(kieu: str, ma: str, chu: str, thumuc: Path | None = None) -> dict:
    """PD28: ghi 01 tệp quy tắc + 01 commit `quytac:`. Giống bản đang dùng → không ghi, không commit (QĐ641 (17)).
    Phụ lục đang ngừng: bản mới ghi vào `.ngung/` (giữ trạng thái ngừng). Trả {ban, khong_doi}."""
    with bonao.KHOA_GIT:
        if not bonao.kho_cha_san_sang(thumuc):
            raise LoiGit("chưa có git hoặc kho cha lỗi")
        khoa = khoa_tep(kieu, ma)
        cu_p = duong_hien(kieu, ma, thumuc)
        ban_cu = cac_ban(khoa, thumuc)
        so_cu = ban_cu[-1]["ban"] if ban_cu else 0
        cu = None
        if cu_p:
            try:
                cu = chuan_chu(cu_p.read_bytes())
            except (OSError, ValueError):
                cu = None
        if cu == chu and so_cu:
            return {"ban": so_cu, "khong_doi": True}
        p = cu_p or (goc(thumuc) / khoa)
        _ghi_va_commit(thumuc, p, chu, cu, f"quytac: tai_len {khoa} ban {so_cu + 1}")
        return {"ban": so_cu + 1, "khong_doi": False}


def _ghi_va_commit(thumuc, p: Path, chu: str, cu: str | None, thongdiep: str) -> None:
    rel = p.relative_to(goc(thumuc)).as_posix()
    _ghi_tep(p, chu)
    try:
        _commit(thumuc, [rel], thongdiep)
    except Exception:
        try:   # trả tệp về như cũ, bỏ khỏi chỉ mục – không để nửa chừng
            if cu is None:
                p.unlink(missing_ok=True)
            else:
                _ghi_tep(p, cu)
            _git(thumuc, "reset", "-q", "--", rel)
        except Exception:  # noqa: BLE001
            log.exception("trả tệp quy tắc về như cũ lỗi")
        raise


def tra_ve(kieu: str, ma: str, ban: int, thumuc: Path | None = None) -> dict:
    """Trả về bản N = 01 commit mới chép nội dung bản N (phiếu 16 mục 9.10: không xóa lịch sử). Trả {ban_moi} ·
    {khong_co} (bản không có) · {trung} (giống bản đang dùng)."""
    with bonao.KHOA_GIT:
        if not bonao.kho_cha_san_sang(thumuc):
            raise LoiGit("chưa có git hoặc kho cha lỗi")
        khoa = khoa_tep(kieu, ma)
        p = duong_hien(kieu, ma, thumuc)
        chu = noi_dung_ban(kieu, ma, ban, thumuc)
        if chu is None or p is None:
            return {"khong_co": True}
        cu = chuan_chu(p.read_bytes())
        if cu == chu:
            return {"trung": True}
        so = cac_ban(khoa, thumuc)[-1]["ban"]
        _ghi_va_commit(thumuc, p, chu, cu, f"quytac: tra_ve {khoa} ban {so + 1} tu ban {ban}")
        return {"ban_moi": so + 1}


def doi_ngung_phuluc(ma: str, ngung: bool, thumuc: Path | None = None) -> dict:
    """QĐ697: Ngừng = chuyển `Quytac_Chung_AI/<ma>.md` → `Quytac_Chung_AI/.ngung/<ma>.md`; Bật lại = chuyển về; 01 commit
    `quytac:`. Trả {trangthai} · {khong_co}. Đã ở đúng trạng thái → không commit."""
    with bonao.KHOA_GIT:
        if not bonao.kho_cha_san_sang(thumuc):
            raise LoiGit("chưa có git hoặc kho cha lỗi")
        g = goc(thumuc)
        khoa = khoa_tep("phuluc", ma)
        dung, ngung_p = g / khoa, g / _duong_ngung(ma)
        tu, den = (dung, ngung_p) if ngung else (ngung_p, dung)
        if not tu.is_file():
            return {"trangthai": "ngung" if ngung else "dung"} if den.is_file() else {"khong_co": True}
        den.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(den.parent, 0o700)
        except OSError:
            pass
        os.replace(tu, den)
        try:
            _commit(thumuc, [tu.relative_to(g).as_posix(), den.relative_to(g).as_posix()],
                    f"quytac: {'ngung' if ngung else 'bat_lai'} {khoa}")
        except Exception:
            os.replace(den, tu)
            _git(thumuc, "reset", "-q", "--", tu.relative_to(g).as_posix(), den.relative_to(g).as_posix())
            raise
        return {"trangthai": "ngung" if ngung else "dung"}


# ---------------- Trạng thái lõi cho màn 27 và chuông (07), (08) ----------------
def trang_thai_loi(thumuc: Path | None = None) -> dict:
    """{co, do_dai, muc, vuot, ban}: `do_dai` = len(cat_phan_gui(lõi)) (G09); `ban` = số bản của lõi (lịch sử commit)."""
    chu = doc_loi(thumuc)
    muc = muc_canh_bao(thumuc)
    if chu is None:
        return {"co": False, "do_dai": 0, "muc": muc, "vuot": False, "ban": None}
    n = do_dai_gui(chu)
    ds = cac_ban(bonao.TEP_LOI, thumuc)
    return {"co": True, "do_dai": n, "muc": muc, "vuot": n > muc, "ban": ds[-1]["ban"] if ds else 1}
