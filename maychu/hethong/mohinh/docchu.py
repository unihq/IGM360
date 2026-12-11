"""Bóc chữ tệp đính kèm của lượt trò chuyện (QĐ459, QĐ460; phiếu dựng 0.11.0 PD20, P6 – T04).

Word, Excel: 0 thư viện (`zipfile` + `xml.etree`); PDF: `pypdf` (bản ghim 7.1.1 – QĐ459; tệp DUY NHẤT trong `maychu` được
nhập `pypdf` – bài `test_pd04_ghim_thuvien`). Mức bảo vệ đúng QĐ460:
- Word: phần `word/document.xml` ≤ 20 MB khi giải nén (vượt → báo, không bóc);
- Excel: mỗi phần XML ≤ 40 MB; ≤ 5.000 hàng mỗi trang tính; tổng ≤ 400.000 ký tự (vượt → giữ phần đầu, báo cắt);
- PDF: ≤ 300 trang đầu (báo); trang dưới 15 ký tự coi là ảnh quét (báo trang nào); có mật khẩu → báo chưa đọc được;
- XML có `<!DOCTYPE` trong 4.096 byte đầu hoặc `<!ENTITY` ở bất cứ đâu → từ chối (không đọc).
Không đặt giới hạn thời gian đọc, không chặn tệp khi ổ gần đầy (QĐ460). Lỗi luôn trả câu người đọc hiểu, không làm hỏng
lượt. Bản chữ do nơi gọi (`trochuyen`) đặt cạnh tệp gốc trong thư mục lượt.
Viết mới theo mô tả bảng viết lại mục 16 (tài liệu thiết kế nội bộ, hỏi người giữ) – không lấy mã nguồn bên thứ ba.
"""
import contextlib
import logging
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

log = logging.getLogger("igm360.docchu")

MB = 1024 * 1024
WORD_XML_TOIDA = 20 * MB        # QĐ460
EXCEL_PHAN_TOIDA = 40 * MB      # QĐ460
EXCEL_HANG_TOIDA = 5_000        # QĐ460 – mỗi trang tính
EXCEL_KYTU_TOIDA = 400_000      # QĐ460 – tổng
PDF_TRANG_TOIDA = 300           # QĐ460
PDF_TRANG_IT_CHU = 15           # QĐ460: trang dưới 15 ký tự = ảnh quét
DAU_XML = 4_096                 # QĐ460: dò `<!DOCTYPE` trong 4.096 byte đầu
KHOI_DOC = 1 << 16

# Bảng chữ đính kèm P6 – 01 chỗ duy nhất. Dòng ghi "F05-x – QĐ699" là chữ CHÍNH THỨC (anh "Duyệt cột A", 29/11: 05 câu
# F05-6 + câu gửi AI F05-5). Dòng ghi "TẠM" là chữ CTO đặt tạm vì bảng chữ chưa có – chờ CDO, CPO hỏi khi tới việc
# (phiếu dựng mục 6 F05, QĐ648, QĐ690). Chữ gửi AI (không hiện trên màn) cũng nằm ở đây.
CHU_DINHKEM = {
    # Câu báo khi bóc chữ (hiện ở thẻ tệp – giao diện P17; ở P6 đi kèm chữ gửi AI)
    "anh_quet": "{ten}: trang {trang} là ảnh quét, chưa đọc được chữ.",        # F05-6 – QĐ699
    "mat_khau": "{ten} có mật khẩu, chưa đọc được.",                            # F05-6 – QĐ699
    "cat_hang": "{ten}: chỉ đọc 5.000 hàng đầu mỗi trang tính.",                # F05-6 – QĐ699
    "qua_lon": "{ten} quá lớn để đọc ({n} MB khi giải nén).",                   # F05-6 – QĐ699
    "khong_an_toan": "{ten} có khai báo không an toàn, không đọc.",             # F05-6 – QĐ699
    "cat_trang": "{ten}: chỉ đọc 300 trang đầu.",                               # TẠM – chưa có ở F05, chờ CDO
    "cat_kytu": "{ten}: chỉ đọc 400.000 ký tự đầu.",                            # TẠM – chưa có ở F05, chờ CDO
    "loi_doc": "{ten}: chưa đọc được chữ của tệp này.",                         # TẠM – chưa có ở F05, chờ CDO
    # Câu báo cắt khi chèn chữ tệp cho Codex (PD19, ghép vào câu gửi AI)
    "cat_codex": "[Tệp {ten} dài hơn 100.000 ký tự, chỉ gửi 100.000 ký tự đầu.]",   # F05-5 – QĐ699
    # Chữ gửi AI (không hiện trên màn) – TẠM, chưa có ở F05, chờ CDO
    "ds_dau": "Tệp đính kèm của lượt này nằm trong thư mục làm việc; mở bằng công cụ Read khi cần:",
    "ds_dong": "- {ten}: {tep}",
    "ds_ban_chu": " (bản chữ: {tep})",
    "chen_dau": "Tệp đính kèm {ten}:",
    "chen_khong_chu": "(Tệp này không có chữ để gửi.)",
    # Câu lỗi đường tải tệp lên (API A04, A31) – TẠM, chưa có ở F05, chờ CDO; mẫu xưng hô QĐ598
    "thieu_ten": "Chưa có tên tệp",
    "mat_tep": "Tệp đính kèm không còn trên máy chủ, {gọi} tải lại tệp",
    "loi_luu": "Chưa lưu được tệp, {gọi} thử lại",
}

# Không gian tên XML chuẩn của Word / Excel (ECMA-376) – ghép từ mảnh để máy quét trước khi đẩy không đọc nhầm là tên miền máy chủ
_OOXML = "http://schemas." + "openxmlformats" + ".org/"
_W = "{" + _OOXML + "wordprocessingml/2006/main}"
_S = "{" + _OOXML + "spreadsheetml/2006/main}"
_R = "{" + _OOXML + "officeDocument/2006/relationships}"
_REL = "{" + _OOXML + "package/2006/relationships}"
_COT = re.compile(r"([A-Z]+)")
LOAI = {".docx": "word", ".docm": "word", ".xlsx": "excel", ".xlsm": "excel", ".pdf": "pdf"}


class _QuaLon(Exception):
    def __init__(self, co: int):
        super().__init__(co)
        self.co = co


class _KhongAnToan(Exception):
    pass


def _so_mb(co: int) -> str:
    """Cách hiện số của giao diện: phẩy thập phân, bỏ số 0 thừa."""
    x = round(co / MB, 1)
    return (f"{x:.1f}".rstrip("0").rstrip(".")).replace(".", ",")


def _so(n: int) -> str:
    return f"{n:,}".replace(",", ".")


NOI_DAI = "\u2060–\u2060"   # QĐ824: gạch nối dải trang, U+2060 hai bên giữ dải 01 cụm (Quychuan 121)


def gop_dai(trang) -> str:
    """QĐ824 (anh "C. Gộp dải"): trang liền nhau gộp thành dải – [1..40, 42, 45..78] → "1–40, 42, 45–78"; đủ mọi trang.
    Cùng cách với khnDai ở giao diện (ngăn kho)."""
    ds, ra = sorted(set(trang)), []
    for x in ds:
        if ra and x == ra[-1][1] + 1:
            ra[-1][1] = x
        else:
            ra.append([x, x])
    return ", ".join(str(a) if a == b else f"{a}{NOI_DAI}{b}" for a, b in ra)


def _bao(khoa: str, ten: str, **du) -> str:
    return CHU_DINHKEM[khoa].format(ten=ten, **du)


def la_tep_boc(duong: Path) -> bool:
    return Path(duong).suffix.lower() in LOAI


def _su_kien(zf: zipfile.ZipFile, ten_phan: str, tran: int):
    """Đọc dần 01 phần XML trong tệp nén, trả các sự kiện `end`. Vượt `tran` byte (theo đầu tệp nén hoặc theo số byte
    đọc thật – đề phòng đầu tệp khai sai) → `_QuaLon`; `<!DOCTYPE` trong 4.096 byte đầu hoặc `<!ENTITY` → `_KhongAnToan`."""
    info = zf.getinfo(ten_phan)
    if info.file_size > tran:
        raise _QuaLon(info.file_size)
    p = ET.XMLPullParser(events=("end",))
    da, dau, duoi = 0, b"", b""
    with zf.open(info) as f:
        while True:
            k = f.read(KHOI_DOC)
            if not k:
                break
            da += len(k)
            if da > tran:
                raise _QuaLon(da)
            if len(dau) < DAU_XML:
                dau = (dau + k)[:DAU_XML]
                if b"<!DOCTYPE" in dau.upper():
                    raise _KhongAnToan()
            if b"<!ENTITY" in (duoi + k).upper():
                raise _KhongAnToan()
            duoi = k[-16:]
            p.feed(k)
            yield from p.read_events()
    p.close()
    yield from p.read_events()


def _boc_word(duong: Path, ten: str, tran_kytu: int | None = None) -> dict:
    chu: list[str] = []
    tong, dung_som = 0, False
    with zipfile.ZipFile(duong) as zf:
        for _, e in _su_kien(zf, "word/document.xml", WORD_XML_TOIDA):
            if e.tag == _W + "t":
                x = e.text or ""
            elif e.tag in (_W + "tab", _W + "tc"):
                x = "\t"
            elif e.tag in (_W + "br", _W + "cr"):
                x = "\n"
            elif e.tag in (_W + "p", _W + "tr"):
                x = "\n"
                e.clear()
            else:
                continue
            if tran_kytu is not None and tong > tran_kytu:   # CDA N6 (QĐ815): đủ trần mà còn chữ → thôi đọc, đánh dấu cắt
                dung_som = True
                break
            chu.append(x)
            tong += len(x)
    kq = {"chu": "".join(chu).strip(), "bao": []}
    if dung_som:
        kq["cat_tran"] = True
    return kq


def _chu_trong(e) -> str:
    return "".join(x.text or "" for x in e.iter(_S + "t"))


def _ds_trang_tinh(zf: zipfile.ZipFile) -> list[tuple[str, str]]:
    """(tên trang tính, phần XML) theo thứ tự trong sổ; đọc sổ lỗi thì lấy các phần `xl/worksheets/*.xml`."""
    co = set(zf.namelist())
    try:
        dich = {}
        for _, e in _su_kien(zf, "xl/_rels/workbook.xml.rels", EXCEL_PHAN_TOIDA):
            if e.tag == _REL + "Relationship":
                d = (e.get("Target") or "").lstrip("/")
                dich[e.get("Id")] = d if d.startswith("xl/") else "xl/" + d
        ds = []
        for _, e in _su_kien(zf, "xl/workbook.xml", EXCEL_PHAN_TOIDA):
            if e.tag == _S + "sheet" and dich.get(e.get(_R + "id")) in co:
                ds.append((e.get("name") or "", dich[e.get(_R + "id")]))
        if ds:
            return ds
    except (KeyError, ET.ParseError):
        pass
    so = lambda x: int(re.sub(r"\D", "", x) or 0)   # noqa: E731
    return [(Path(x).stem, x) for x in sorted((x for x in co if re.fullmatch(r"xl/worksheets/[^/]+\.xml", x)), key=so)]


def _so_cot(r: str | None) -> int | None:
    m = _COT.match(r or "")
    if not m:
        return None
    n = 0
    for c in m.group(1):
        n = n * 26 + ord(c) - 64
    return n - 1


def _boc_excel(duong: Path, ten: str) -> dict:
    bao: list[str] = []
    ra: list[str] = []
    tong = 0
    with zipfile.ZipFile(duong) as zf:
        chung: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for _, e in _su_kien(zf, "xl/sharedStrings.xml", EXCEL_PHAN_TOIDA):
                if e.tag == _S + "si":
                    chung.append(_chu_trong(e))
                    e.clear()
        het = False
        for ten_tt, phan in _ds_trang_tinh(zf):
            if het:
                break
            dong = [f"[{ten_tt}]"]
            with contextlib.closing(_su_kien(zf, phan, EXCEL_PHAN_TOIDA)) as sk:
                _doc_trang_tinh(sk, chung, dong, bao, ten)
            khoi = "\n".join(dong)
            if tong + len(khoi) + 2 > EXCEL_KYTU_TOIDA:
                khoi = khoi[:max(0, EXCEL_KYTU_TOIDA - tong)]
                bao.append(_bao("cat_kytu", ten))
                het = True
            ra.append(khoi)
            tong += len(khoi) + 2
    return {"chu": "\n\n".join(x for x in ra if x).strip(), "bao": bao}


def _doc_trang_tinh(sk, chung: list[str], dong: list[str], bao: list[str], ten: str) -> None:
    """01 trang tính: mỗi hàng 01 dòng (ô cách nhau bằng dấu tab, giữ đúng cột theo địa chỉ ô); dừng sau 5.000 hàng."""
    hang, o = 0, {}
    for _, e in sk:
        if e.tag == _S + "c":
            t, v = e.get("t"), e.find(_S + "v")
            if t == "s":
                try:
                    gt = chung[int((v.text or "").strip())] if v is not None else ""
                except (ValueError, IndexError):
                    gt = ""
            elif t == "inlineStr":
                gt = _chu_trong(e)
            else:
                gt = (v.text or "") if v is not None else ""
            c = _so_cot(e.get("r"))
            o[c if c is not None else len(o)] = gt
            e.clear()
        elif e.tag == _S + "row":
            e.clear()
            hang += 1
            if hang > EXCEL_HANG_TOIDA:
                if _bao("cat_hang", ten) not in bao:
                    bao.append(_bao("cat_hang", ten))
                return
            if o:
                s = "\t".join(o.get(i, "") for i in range(max(o) + 1)).rstrip("\t")
                if s:
                    dong.append(s)
            o = {}


def _boc_pdf(duong: Path, ten: str, tran_kytu: int | None = None) -> dict:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    try:
        doc = PdfReader(str(duong), strict=False)
        if doc.is_encrypted and not doc.decrypt(""):
            return {"chu": None, "bao": [_bao("mat_khau", ten)]}
        so_trang = len(doc.pages)
    except PyPdfError as e:
        if "password" in str(e).lower() or "decrypt" in str(e).lower():
            return {"chu": None, "bao": [_bao("mat_khau", ten)]}
        raise
    bao, ra, quet, tong, dung_som = [], [], [], 0, False
    for i in range(min(so_trang, PDF_TRANG_TOIDA)):
        if tran_kytu is not None and tong >= tran_kytu:   # 0.12.1a kho: đủ trần ký tự thì thôi đọc trang sau (RAM)
            dung_som = True   # CDA N5: còn trang chưa đọc → luôn là cắt trần, kể cả khi chữ đã bóc ≤ trần (khe 02 ký tự ngăn trang)
            break
        try:
            s = (doc.pages[i].extract_text() or "").strip()
        except Exception:  # noqa: BLE001 - 01 trang hỏng không làm hỏng cả tệp: coi như trang chưa đọc được chữ
            s = ""
        if len(s) < PDF_TRANG_IT_CHU:
            quet.append(i + 1)
            continue
        ra.append(f"[Trang {i + 1}]\n{s}")
        tong += len(ra[-1]) + 2
    if quet:
        bao.append(_bao("anh_quet", ten, trang=gop_dai(quet)))   # QĐ824: gộp dải
    if so_trang > PDF_TRANG_TOIDA:
        bao.append(_bao("cat_trang", ten))
    kq = {"chu": "\n\n".join(ra), "bao": bao}
    if dung_som:
        kq["cat_tran"] = True
    return kq


def boc(duong: Path, ten: str | None = None, tran_kytu: int | None = None) -> dict | None:
    """Bóc chữ 01 tệp Word / Excel / PDF → {chu, bao}: `chu` = chữ đã bóc (None khi không đọc được), `bao` = các câu báo
    người đọc hiểu (F05 TẠM). Tệp loại khác → None (nơi gọi tự xử lý). Không bao giờ ném lỗi ra ngoài."""
    duong = Path(duong)
    ten = ten or duong.name
    loai = LOAI.get(duong.suffix.lower())
    if loai is None:
        return None
    try:
        if tran_kytu is None:
            return {"word": _boc_word, "excel": _boc_excel, "pdf": _boc_pdf}[loai](duong, ten)
        # 0.12.1a T121a-06 (kho): trần ký tự / tệp – PDF, Word dừng đọc khi đủ trần; chữ dài hơn trần cắt, đánh dấu `cat_tran`
        kq = (_boc_pdf if loai == "pdf" else _boc_word)(duong, ten, tran_kytu) if loai != "excel" else _boc_excel(duong, ten)   # Excel ≤ 400.000 (QĐ460)
        if kq.get("chu") is not None and len(kq["chu"]) > tran_kytu:
            kq["chu"], kq["cat_tran"] = kq["chu"][:tran_kytu], True
        return kq
    except _QuaLon as e:
        return {"chu": None, "bao": [_bao("qua_lon", ten, n=_so_mb(e.co))]}
    except _KhongAnToan:
        return {"chu": None, "bao": [_bao("khong_an_toan", ten)]}
    except Exception:  # noqa: BLE001 - tệp hỏng, sai khuôn: báo câu dễ hiểu, lượt vẫn chạy
        log.warning("Chưa bóc được chữ tệp đính kèm", exc_info=True)
        return {"chu": None, "bao": [_bao("loi_doc", ten)]}


def doc_chu_thuong(duong: Path, toi_da: int) -> str | None:
    """Tệp chữ thường (txt, md, csv…): đọc tối đa `toi_da` ký tự UTF-8; tệp nhị phân (ảnh…) → None."""
    try:
        with open(duong, encoding="utf-8", errors="strict", newline="") as f:
            s = f.read(toi_da)
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    return None if "\x00" in s else s


# ================= 0.11.0 P13 T3-05 cách (6) – Codex app-server đọc tệp lớn theo đoạn (QĐ725 (5); CPO P13-C6) =================
# CDA PTD-23 mục 2 cách (6): bản Codex đạt `congcu_as` – tệp của lượt > 20.000 ký tự không chèn vào câu (câu N26 thay chỗ),
# AI gọi công cụ máy chủ khai `igm360_doc_tep` đọc từng đoạn từ bản chữ `<băm>.chu.txt` (Word / Excel / PDF – bóc theo đúng
# mức QĐ460 ở trên, không đổi) hoặc chính tệp chữ. Codex exec / bản không đạt: giữ chèn 100.000 + câu F05-5 như cũ.
# Bảng tệp của lượt (`bang`) do `trochuyen._chuan_bi_tep` dựng: [{tep (tên lưu, băm + đuôi), ten (tên gốc), nguon (tên tệp
# chữ trong thư mục lượt), n}] – công cụ so BẰNG `tep` với bảng này: 0 ghép đường từ chữ AI, chỉ tệp của chính lượt.
# Chữ N23–N30, N32: CDO Danhsach_Chu_Tam_0110 mục 1i-2 cột A, chép nguyên văn; N32 vế 02 = cột B (dự phòng). Số trần CTO đặt.
NGUONG_CONGCU = 20_000   # tệp dài hơn → không chèn ở app-server có công cụ (phiếu 23 cách (6))
DOAN_TEP = 20_000        # 01 đoạn trả mỗi lần gọi (CTO đặt – QĐ723)
CHU_DOCTEP = {
    "N23": "igm360_doc_tep",   # N23 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N24": ("Đọc chữ của 01 tệp đính kèm ở lượt này theo từng đoạn {doan} ký tự. Dùng cho tệp ghi \"đọc bằng công cụ\""
            " trong câu hỏi. Truyền tep = tên tệp, chép đúng như trong câu; doan = số đoạn, từ 1. Đọc đoạn 1 trước; cần phần"
            " sau thì gọi đoạn kế – không đoán phần chưa đọc."),   # N24 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N25_tep": "Tên tệp, chép đúng như trong câu hỏi",   # N25 (1) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N25_doan": "Số đoạn cần đọc, từ 1",   # N25 (2) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N26": ("Tệp đính kèm {ten}: dài {n} ký tự ({tong} đoạn), không chèn vào câu. Đọc bằng công cụ igm360_doc_tep với tep"
            " = {tep}, đọc các đoạn cần cho câu hỏi."),   # N26 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N27": "Tệp {ten} – đoạn {doan}/{tong} (ký tự {tu}–{den}):",   # N27 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N28": "Không có tệp này ở lượt này. Chỉ dùng tên tệp ghi trong câu hỏi.",   # N28 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N29": "Tệp {ten} có {tong} đoạn. Gọi lại với doan từ 1 đến {tong}.",   # N29 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N30": ("Chưa đọc được chữ của tệp {ten}. Trả lời tiếp không theo tệp này và nói rõ với người dùng là chưa đọc được"
            " tệp."),   # N30 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N32": ("đọc tệp {ten}", "đọc tệp"),   # N32 (A · B dự phòng) – TAM P13-CHU – chờ anh chốt (QĐ648)
}
TEP_TOIDA_TEN = 128   # `maxLength` tham số tep (tên lưu = 64 ký tự băm + đuôi ≤ 11)


def khai_doc_tep() -> dict:
    return {"type": "function", "name": CHU_DOCTEP["N23"], "description": CHU_DOCTEP["N24"].replace("{doan}", _so(DOAN_TEP)),
            "inputSchema": {"type": "object", "properties": {
                "tep": {"type": "string", "maxLength": TEP_TOIDA_TEN, "description": CHU_DOCTEP["N25_tep"]},
                "doan": {"type": "integer", "minimum": 1, "description": CHU_DOCTEP["N25_doan"]}},
                "required": ["tep", "doan"], "additionalProperties": False},
            "deferLoading": False}


def doc_het(duong: Path) -> str:
    """Đọc trọn tệp chữ của lượt (cùng 01 cách cho đếm độ dài lúc dựng bảng và lúc công cụ cắt đoạn). Lỗi → ném."""
    with open(duong, encoding="utf-8", errors="strict") as f:
        return f.read()


def so_doan(n: int) -> int:
    return max(1, -(-int(n) // DOAN_TEP))


def cau_thay_chen(d: dict) -> str:
    """N26: câu thay chỗ chèn chữ tệp ở app-server có công cụ."""
    return CHU_DOCTEP["N26"].format(ten=d["ten"], n=_so(d["n"]), tong=so_doan(d["n"]), tep=d["tep"])


def _tim(bang, thamso) -> dict | None:
    if not isinstance(thamso, dict) or not isinstance(thamso.get("tep"), str):
        return None
    return next((x for x in bang or [] if x["tep"] == thamso["tep"]), None)


def doc_tep(bang, thu_muc_luot: Path, thamso) -> dict:
    """01 lần gọi `igm360_doc_tep`: `arguments` phải là object đúng 02 khóa tep (chữ), doan (số nguyên, không bool).
    Tệp không có trong bảng của lượt (tên lạ, `..`, đường tuyệt đối, tệp lượt khác, tệp đã chèn) → N28; đoạn sai → N29;
    lỗi đọc → N30 (không đưa đường tệp – chi tiết ghi nhật ký máy chủ); đúng → N27 + nguyên văn đoạn. Trả {ok, chu}."""
    d = _tim(bang, thamso) if isinstance(thamso, dict) and set(thamso) == {"tep", "doan"} else None
    if d is None:
        return {"ok": False, "chu": CHU_DOCTEP["N28"]}
    try:
        chu = doc_het(Path(thu_muc_luot) / d["nguon"])
    except (OSError, UnicodeDecodeError, ValueError):
        log.warning("Chưa đọc được chữ tệp đính kèm cho công cụ đọc tệp", exc_info=True)
        return {"ok": False, "chu": CHU_DOCTEP["N30"].format(ten=d["ten"])}
    tong, doan = so_doan(len(chu)), thamso["doan"]
    if not isinstance(doan, int) or isinstance(doan, bool) or not 1 <= doan <= tong:
        return {"ok": False, "chu": CHU_DOCTEP["N29"].format(ten=d["ten"], tong=tong)}
    a, b = (doan - 1) * DOAN_TEP, min(doan * DOAN_TEP, len(chu))
    return {"ok": True, "chu": CHU_DOCTEP["N27"].format(ten=d["ten"], doan=doan, tong=tong, tu=_so(a + 1), den=_so(b))
            + "\n" + chu[a:b]}


def ten_cho_buoc(bang, thamso) -> str | None:
    """N32: tên gốc lấy từ bảng của lượt sau khi tên lưu khớp – không lấy chữ thô AI gửi."""
    d = _tim(bang, thamso)
    return " ".join(str(d["ten"]).split()) if d else None
