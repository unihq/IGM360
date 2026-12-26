"""Bóc chữ tệp đính kèm của lượt trò chuyện (QĐ459, QĐ460; phiếu dựng 0.11.0 PD20, P6 – T04).

Word, Excel: 0 thư viện (`zipfile` + `xml.etree`); PDF: `pypdf` (bản ghim 7.4.2 – QĐ459, QĐ1058, QĐ1103; tệp DUY NHẤT trong `maychu` được
nhập `pypdf` – bài `test_pd04_ghim_thuvien`). Mức bảo vệ đúng QĐ460:
- Word: phần `word/document.xml` ≤ 20 MB khi giải nén (vượt → báo, không bóc);
- Excel đời cũ (.xls): `docxls.py` đọc bằng `xlrd`, chạy như chương trình riêng (QĐ892); cách hiểu ô dùng chung với .xlsx ở tệp này;
- Excel: mỗi phần XML ≤ 40 MB; ≤ 5.000 hàng mỗi trang tính; tổng ≤ 400.000 ký tự (vượt → giữ phần đầu, báo cắt);
- PDF: ≤ 300 trang đầu (báo); trang dưới 15 ký tự coi là ảnh quét (báo trang nào); có mật khẩu → báo chưa đọc được;
- XML có `<!DOCTYPE` trong 4.096 byte đầu hoặc `<!ENTITY` ở bất cứ đâu → từ chối (không đọc).
Không đặt giới hạn thời gian đọc, không chặn tệp khi ổ gần đầy (QĐ460). Lỗi luôn trả câu người đọc hiểu, không làm hỏng
lượt. Bản chữ do nơi gọi (`trochuyen`) đặt cạnh tệp gốc trong thư mục lượt.
Phần bóc chữ viết mới theo mô tả bảng viết lại mục 16 (tài liệu thiết kế nội bộ, hỏi người giữ); phần đọc thành bảng
(0.12.8, cuối tệp) có dòng ghi nguồn riêng.
"""
import bisect
import contextlib
import csv
import itertools
import json
import logging
import os
import re
import subprocess
import sys
import threading
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from maychu.hethong import loaitep

log = logging.getLogger("igm360.docchu")

MB = 1024 * 1024
WORD_XML_TOIDA = 20 * MB        # QĐ460
EXCEL_PHAN_TOIDA = 40 * MB      # QĐ460
EXCEL_TONG_TOIDA = 300 * MB     # 0.12.8 (QĐ813, QĐ888): tổng byte giải nén thật / tệp Excel, cộng mọi lần mở phần – vượt thì báo cắt
PPT_TONG_TOIDA = 40 * MB         # CTO đặt (QĐ723): tổng byte giải nén mọi trang của 01 tệp PowerPoint (trang chỉ chứa chữ, ảnh nằm riêng)
EXCEL_HANG_TOIDA = 5_000        # QĐ460 – mỗi trang tính
EXCEL_HANG_HET = 1_048_576      # số hàng nhiều nhất 01 trang tính Excel có được: lượt chép số đọc đủ mọi hàng
EXCEL_KYTU_TOIDA = 400_000      # QĐ460 – tổng
EXCEL_COT_TOIDA = 16_384        # cột XFD – mức tối đa của Excel; địa chỉ lớn hơn là khai sai, bỏ ô và báo (S2)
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
    "loi_doc": "{ten}: không mở được nội dung.",                                # QĐ900
    "cat_giainen": "{ten}: chỉ đọc {n} MB đầu sau khi giải nén.",               # TẠM – 0.12.8 T128-02, chờ CDO
    "o_sai": "{ten}: có ô nằm ngoài bảng tính, đã bỏ qua ô đó.",                # QĐ900
    # Câu báo cắt khi chèn chữ tệp cho Codex (PD19, ghép vào câu gửi AI)
    "cat_codex": "[Tệp {ten} dài hơn 100.000 ký tự, chỉ gửi 100.000 ký tự đầu.]",   # F05-5 – QĐ699
    # Chữ gửi AI (không hiện trên màn) – TẠM, chưa có ở F05, chờ CDO
    "ds_dau": "Tệp đính kèm của lượt này nằm trong thư mục làm việc; mở bằng công cụ Read khi cần:",
    "ds_dong": "- {ten}: {tep}",
    "ds_ban_chu": " (bản chữ: {tep})",
    "chen_dau": "Tệp đính kèm {ten}:",
    "chen_khong_chu": "(Tệp này không có chữ để gửi.)",
    # 0.12.8 T128-10: nguồn trả lời không mở được ảnh – `chen_anh` gửi AI; `anh_bo`, `anh_con` ghi cuối câu trả lời (QĐ901)
    "chen_anh": "(Đây là ảnh, mô hình này không xem được. Không đoán nội dung ảnh.)",
    "anh_bo": "Chưa xem được ảnh {ten}. Chọn mô hình ở nhóm Claude\u00a0·\u00a0Code rồi đính kèm lại tệp.",
    "anh_con": "và {n} ảnh khác",
    # 0.12.8 T128-07 (QĐ888): thông tin tệp, loại máy chủ chưa có bộ đọc – chữ gửi AI, TẠM
    "tt_dau": "Thông tin các tệp trên (máy chủ đo, không lấy từ nội dung tệp):",
    "tt_dong": "- {ten}: {loai}, {co} byte, mã băm SHA-256 {bam}",
    "tt_nap": ", nạp vào Cổng nạp lúc {luc}, người nạp: {nguoi}",
    "tt_chuaro": "chưa rõ",
    "chuoi_dau": ("Máy chủ chưa có bộ đọc cho loại tệp này. Dưới đây là các đoạn chữ dò được trong tệp, có thể thiếu hoặc lẫn ký tự"
                  " thừa; không coi là toàn bộ nội dung:"),
    "chuoi_khong": "Máy chủ chưa có bộ đọc cho loại tệp này và không dò được đoạn chữ nào trong tệp.",
    "chuoi_cat": "[Còn đoạn chữ khác, chỉ gửi phần đầu.]",
    "byte_dau": "{n} byte đầu của tệp (hệ 16):",
    # 0.12.8 T128-09 (QĐ888): tệp nén – danh sách mục, lý do chưa mở. TẠM, chờ CDO
    "nen_dau": "Tệp nén {ten} có {n} mục, máy chủ đã mở {k} mục vào thư mục làm việc của lượt (tên lưu ở cuối dòng):",
    "nen_dau_0": "Tệp nén {ten}, chưa mở mục nào. Danh sách mục đọc được ({n}):",
    "nen_dong": "- {ten} ({loai}, {co} byte): {tep}",
    "nen_dong_0": "- {ten} ({co} byte): {ghi}",
    "nen_con": "Còn {n} mục của {ten} chưa chèn chữ ở đây; tên lưu của từng mục nằm trong danh sách mục.",
    "nen_mat_khau": "cần mật khẩu",
    "nen_mk_sai": "mật khẩu không đúng",
    "nen_mk_khac": "có mật khẩu kiểu chưa mở được",
    "nen_nen_long": "là tệp nén nằm bên trong, chưa mở",
    "nen_kieu_nen": "kiểu nén chưa đọc được",
    "nen_hong": "hỏng, chưa mở được",
    "nen_het_gio": "chưa mở vì hết thời gian",
    "nen_bao_mat_khau": "{ten} có {n} tệp bên trong cần mật khẩu, chưa mở được.",
    "nen_bao_mk_sai": "{ten}: mật khẩu không đúng.",
    "nen_bao_mk_khac": "{ten} có {n} tệp bên trong đặt mật khẩu kiểu chưa mở được.",
    "nen_bao_het_gio": "{ten}: mở quá lâu, còn {n} tệp bên trong chưa mở.",
    "nen_loi_nhieu_muc": "{ten} có hơn 1.000 tệp bên trong, không mở.",
    "nen_loi_qua_lon": "{ten} lớn hơn 300 MB sau khi giải nén, không mở.",
    "nen_loi_het_gio": "{ten}: mở quá lâu, chưa mở xong.",
    "nen_loi_het_cho": "{ten}: máy chủ không đủ chỗ trống để giải nén.",
    "nen_loi_duong_sai": "{ten} có tệp bên trong không an toàn, không mở.",
    "nen_loi_hong": "{ten}: tệp nén hỏng, chưa mở được.",
    # KT-01210-10 (QĐ1106, QĐ1111): tệp ở các lượt trước của cùng cuộc – chữ gửi AI, không hiện trên màn
    "truoc_dau": ("Tệp ở các lượt trước của cuộc trò chuyện này, chỉ đọc (cần sửa thì ghi thành tệp mới); mở bằng công cụ Read khi câu"
                  " hỏi cần tới:"),
    "truoc_dau_cc": "Tệp ở các lượt trước của cuộc trò chuyện này; đọc bằng công cụ igm360_doc_tep khi câu hỏi cần tới:",
    "truoc_dau_chen": "Nội dung tệp ở các lượt trước của cuộc trò chuyện này:",
    "truoc_dau_mat": "Tệp ở các lượt trước, nay không đọc được nữa:",
    "truoc_dong": "- {ten} (người dùng gửi lúc {luc}): ",
    "truoc_dong_ai": "- {ten} (AI tạo lúc {luc}): ",
    "truoc_muc": "  - {ten}: ",
    "truoc_nen": "Tên lưu ghi trong danh sách mục của tệp nén này nằm ở thư mục _truoc:",
    "truoc_cc": "{n} ký tự, {tong} đoạn, tep = {tep}",
    "truoc_khong_chu": "không có chữ để đọc.",
    "truoc_anh": "là ảnh, mô hình này không xem được. Không đoán nội dung ảnh.",
    "truoc_bo": ("lượt này không gửi nội dung. Câu hỏi cần tới tệp này thì nhờ người dùng nêu tên tệp trong câu hỏi hoặc gửi lại tệp;"
                 " không đoán số."),
    "truoc_mat": "không còn trên máy chủ. Câu hỏi cần tới tệp này thì nhờ người dùng gửi lại; không đoán số.",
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
_A = "{" + _OOXML + "drawingml/2006/main}"
_P = "{" + _OOXML + "presentationml/2006/main}"
_NGHIEM = "{http://purl." + "oclc" + ".org/ooxml/"   # Office lưu kiểu "Strict Open XML": cùng thẻ, khác tên khai
_ODF = "{urn:oasis:names:tc:opendocument:xmlns:"
_OT, _OB, _OO = _ODF + "text:1.0}", _ODF + "table:1.0}", _ODF + "office:1.0}"
_COT = re.compile(r"([A-Z]+)")
LOAI = {".docx": "word", ".docm": "word", ".xlsx": "excel", ".xlsm": "excel", ".pdf": "pdf"}
LOAI_HOI = {**LOAI, ".pptx": "ppt", ".odt": "odt", ".ods": "ods", ".xls": "xls"}   # 0.12.8 T128-08: hỏi AI đọc thêm; kho tài liệu giữ `LOAI`


# 0.12.8 T128-07: dò chữ trong tệp chưa có bộ đọc. Số CTO đặt; cộng phần byte đầu vẫn dưới NGUONG_CONGCU nên chèn thẳng.
CHUOI_QUET = 20 * MB
CHUOI_KHOI = 128 * 1024   # mỗi lần dò giữ khóa luồng của Python tới khi xong: chia khối để người khác không phải chờ
CHUOI_MEP = 16 * 1024     # dài hơn 01 lần khớp dài nhất (4.096 ký tự × 03 byte)
_KHOA_DO = threading.Lock()
CHUOI_KYTU_TOIDA = 18_000
BYTE_DAU = 256
# Mỗi lần khớp có trần độ dài: nhóm lặp không trần trên đoạn chữ hàng MB làm bộ khớp mẫu chiếm hàng GB bộ nhớ
_CHUOI_8 = re.compile(rb"(?:[\x20-\x7e\t]|[\xc3-\xc6\xcc\xcd][\x80-\xbf]|\xe1[\xba\xbb][\x80-\xbf]){6,4096}")
_CHUOI_16 = re.compile(rb"(?:[\x20-\x7e\xa0-\xff]\x00|[\x00-\xff][\x01\x03\x1e]){6,4096}")


class _QuaLon(Exception):
    def __init__(self, co: int):
        super().__init__(co)
        self.co = co


class _HetTran(Exception):
    """Đã giải nén tới trần cả tệp: nơi gọi giữ phần đã đọc, báo cắt."""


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


def _ten_chuan(x: str) -> str:
    """{…/ooxml/spreadsheetml/main}c → {…/spreadsheetml/2006/main}c."""
    khai, _, the = x[len(_NGHIEM):].partition("}")
    dau, _, cuoi = khai.partition("/")
    return "{" + _OOXML + dau + "/2006/" + cuoi + "}" + the


def _doi_strict(e) -> None:
    e.tag = _ten_chuan(e.tag)
    for k in [k for k in e.keys() if k.startswith(_NGHIEM)]:
        e.set(_ten_chuan(k), e.attrib.pop(k))


def _su_kien(zf: zipfile.ZipFile, ten_phan: str, tran: int, bo: tuple[str, ...] = (), dem: list[int] | None = None, mo: tuple[str, ...] = ()):
    """Đọc dần 01 phần XML trong tệp nén, trả các sự kiện `end`. Vượt `tran` byte (theo đầu tệp nén hoặc theo số byte
    đọc thật – đề phòng đầu tệp khai sai) → `_QuaLon`; `<!DOCTYPE` trong 4.096 byte đầu hoặc `<!ENTITY` → `_KhongAnToan`.
    `bo`: thẻ dùng xong thì gỡ khỏi thẻ cha (hàng triệu hàng / ô rỗng không nằm lại trong bộ nhớ). `dem`: [số byte đã giải nén
    của cả tệp], quá `EXCEL_TONG_TOIDA` → `_HetTran`. `mo`: thẻ cần báo cả lúc mở (sự kiện `start`, chỉ có thuộc tính). Tên khai
    kiểu Strict của Office đổi về tên thường ngay tại đây, nơi gọi không phải phân biệt."""
    info = zf.getinfo(ten_phan)
    if info.file_size > tran:
        raise _QuaLon(info.file_size)
    p = ET.XMLPullParser(events=("start", "end") if bo or mo else ("end",))
    cha: list = []

    def doc():
        for sk, e in p.read_events():
            if e.tag.startswith(_NGHIEM):
                _doi_strict(e)
            if sk == "start":
                if bo:
                    cha.append(e)
                if e.tag in mo:
                    yield sk, e
                continue
            yield sk, e
            if bo:
                cha.pop()
                if e.tag in bo and cha:
                    del cha[-1][:]   # chỉ gỡ thẻ con, giữ thuộc tính của thẻ cha
    da, dau, duoi = 0, b"", b""
    with loaitep.mo_phan(zf, info) as f:
        while True:
            k = f.read(KHOI_DOC)
            if not k:
                break
            da += len(k)
            if da > tran:
                raise _QuaLon(da)
            if dem is not None:
                dem[0] += len(k)
                if dem[0] > EXCEL_TONG_TOIDA:
                    raise _HetTran()
            if len(dau) < DAU_XML:
                dau = (dau + k)[:DAU_XML]
                if b"<!DOCTYPE" in dau.replace(b"\0", b"").upper():   # XML viết bằng UTF-16: bỏ byte 0 rồi mới dò
                    raise _KhongAnToan()
            if b"<!ENTITY" in (duoi + k).replace(b"\0", b"").upper():
                raise _KhongAnToan()
            duoi = k[-32:]
            p.feed(k)
            yield from doc()
    p.close()
    yield from doc()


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
    """Cột từ 0 theo địa chỉ ô; không ghi địa chỉ → None; ngoài XFD → `EXCEL_COT_TOIDA` (nơi gọi bỏ ô)."""
    m = _COT.match(r or "")
    if not m:
        return None
    if len(m.group(1)) > 3:
        return EXCEL_COT_TOIDA
    n = 0
    for c in m.group(1):
        n = n * 26 + ord(c) - 64
    return min(n - 1, EXCEL_COT_TOIDA)


def _boc_excel(duong: Path, ten: str) -> dict:
    bao: list[str] = []
    ra: list[str] = []
    tong, nen = 0, [0]
    with zipfile.ZipFile(duong) as zf:
        chung: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for _, e in _su_kien(zf, "xl/sharedStrings.xml", EXCEL_PHAN_TOIDA, dem=nen):
                if e.tag == _S + "si":
                    chung.append(_chu_trong(e))
                    e.clear()
        ngay, goc1904 = _ngay_cua_tep(zf)
        het = False
        for ten_tt, phan in _ds_trang_tinh(zf):
            if het:
                break
            dong = [f"[{ten_tt}]"]
            with contextlib.suppress(_HetTran), contextlib.closing(_su_kien(zf, phan, EXCEL_PHAN_TOIDA, (_S + "c", _S + "row"), nen)) as sk:
                _doc_trang_tinh(sk, chung, dong, bao, ten, EXCEL_KYTU_TOIDA - tong, ngay, goc1904)
            khoi = "\n".join(dong)
            if tong + len(khoi) + 2 > EXCEL_KYTU_TOIDA:
                khoi = khoi[:max(0, EXCEL_KYTU_TOIDA - tong)]
                bao.append(_bao("cat_kytu", ten))
                het = True
            elif nen[0] > EXCEL_TONG_TOIDA:
                bao.append(_bao("cat_giainen", ten, n=_so_mb(EXCEL_TONG_TOIDA)))
                het = True
            ra.append(khoi)
            tong += len(khoi) + 2
    return {"chu": "\n\n".join(x for x in ra if x).strip(), "bao": bao}


def _ghep_hang(o: dict[int, str], con: int) -> str:
    """Chữ 01 hàng, ô cách nhau bằng dấu tab, bỏ ô trống cuối hàng; thôi ghép khi đã quá `con` ký tự."""
    ra, dai = [], 0
    for i in range(max((i for i, x in o.items() if x), default=-1) + 1):
        x = o.get(i, "")[:con + 1]
        ra.append(x)
        dai += len(x) + 1
        if dai > con + 1:
            return "\t".join(ra)   # quá trần: giữ cả dấu tab cuối để nơi gọi đếm đủ và dừng
    return "\t".join(ra).rstrip("\t")


def _doc_trang_tinh(sk, chung: list[str], dong: list[str], bao: list[str], ten: str, con: int, ngay: dict[int, bool], goc1904: bool) -> None:
    """01 trang tính: mỗi hàng 01 dòng (ô cách nhau bằng dấu tab, giữ đúng cột theo địa chỉ ô); dừng sau 5.000 hàng hoặc
    khi đã quá `con` ký tự (đếm trong lúc đọc – tệp vài KB lặp 01 chuỗi dài không làm đầy bộ nhớ; nơi gọi cắt và báo)."""
    hang, o, dai = 0, {}, len(dong[0])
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
                if gt and t in (None, "n") and (s := _so_nguyen(e.get("s"))) in ngay:
                    gt = _so_ra_ngay(gt, goc1904, ngay[s]) or gt   # QĐ888: ô ngày hiện ngày, không hiện số thứ tự ngày của Excel
            c = _so_cot(e.get("r"))
            c = len(o) if c is None else c
            if c < EXCEL_COT_TOIDA:
                o[c] = gt
            elif _bao("o_sai", ten) not in bao:
                bao.append(_bao("o_sai", ten))
            e.clear()
        elif e.tag == _S + "row":
            e.clear()
            hang += 1
            if hang > EXCEL_HANG_TOIDA:
                if _bao("cat_hang", ten) not in bao:
                    bao.append(_bao("cat_hang", ten))
                return
            s = _ghep_hang(o, con - dai)
            if s:
                dong.append(s)
                dai += len(s) + 1
                if dai > con:
                    return
            o = {}


def _dich_phan(zf: zipfile.ZipFile, phan: str, goc: str) -> dict[str, str]:
    """{mã nối: đường phần trong tệp nén} của 01 tệp `.rels`; đường tính từ thư mục `goc`."""
    ra = {}
    for _, e in _su_kien(zf, phan, EXCEL_PHAN_TOIDA):
        if e.tag == _REL + "Relationship":
            d = e.get("Target") or ""
            ra[e.get("Id")] = d.lstrip("/") if d.startswith("/") else goc + d
    return ra


def _boc_ppt(duong: Path, ten: str) -> dict:
    """PowerPoint: chữ từng trang theo đúng thứ tự trình chiếu (không gồm ghi chú diễn giả). Mỗi trang ≤ 20 MB, tổng ≤ 400.000 ký tự."""
    bao, ra, tong, nen = [], [], 0, [EXCEL_TONG_TOIDA - PPT_TONG_TOIDA]   # `_su_kien` dừng khi bộ đếm tới EXCEL_TONG_TOIDA
    with zipfile.ZipFile(duong) as zf:
        dich = _dich_phan(zf, "ppt/_rels/presentation.xml.rels", "ppt/")
        ds = [dich.get(e.get(_R + "id")) for _, e in _su_kien(zf, "ppt/presentation.xml", WORD_XML_TOIDA, dem=nen) if e.tag == _P + "sldId"]
        for i, phan in enumerate(ds, 1):
            chu: list[str] = [f"[Trang {i}]\n"]
            dai, o = 0, []
            with contextlib.suppress(_HetTran, KeyError), contextlib.closing(
                    _su_kien(zf, phan or "", WORD_XML_TOIDA, dem=nen, mo=(_A + "tc",))) as ds_sk:
                for sk, e in ds_sk:
                    if e.tag == _A + "tc":
                        _ket_o(chu, o, sk)
                    elif e.tag == _A + "t":
                        chu.append(e.text or "")
                        dai += len(chu[-1])
                        if tong + dai > EXCEL_KYTU_TOIDA:
                            break
                    elif e.tag in (_A + "br", _A + "p"):
                        chu.append("\n")
                    elif e.tag == _A + "tr":
                        _ket_hang(chu)
                    if e.tag in (_A + "p", _A + "tr"):
                        e.clear()
            khoi = "".join(chu).strip()
            ra.append(khoi)
            tong += len(khoi) + 2
            if tong > EXCEL_KYTU_TOIDA:
                bao.append(_bao("cat_kytu", ten))
                break
            if nen[0] > EXCEL_TONG_TOIDA:
                bao.append(_bao("cat_giainen", ten, n=_so_mb(PPT_TONG_TOIDA)))
                break
    return {"chu": "\n\n".join(ra)[:EXCEL_KYTU_TOIDA], "bao": bao}


def _ket_o(chu: list[str], o: list[int], sk: str) -> None:
    """Bảng trong Word / PowerPoint đời mở: mở ô thì nhớ chỗ bắt đầu, hết ô thì gộp các đoạn trong ô thành 01 dòng + dấu tab."""
    if sk == "start":
        o.append(len(chu))
        return
    dau = o.pop()
    chu[dau:] = ["".join(chu[dau:]).strip("\n").replace("\n", " "), "\t"]


def _ket_hang(chu: list[str]) -> None:
    if chu and chu[-1] == "\t":
        chu.pop()
    chu.append("\n")


def _odf_khoa(zf: zipfile.ZipFile) -> bool:
    """OpenDocument đặt mật khẩu: bảng kê của gói có mục `encryption-data`."""
    if "META-INF/manifest.xml" not in zf.namelist():
        return False
    with loaitep.mo_phan(zf, "META-INF/manifest.xml") as f:
        return b"encryption-data" in f.read(4 * MB)


_ODF_BO = frozenset((_OT + "p", _OT + "h", _OO + "annotation", _OT + "tracked-changes"))
_TRANG_DAI = re.compile(r"[ \t\r\n]+")


def _chu_odf(e, sau: int = 0) -> str:
    """Chữ 01 đoạn OpenDocument: khoảng trắng trong XML gộp làm 01 (chuẩn ODF), `s` là các dấu cách, `tab`, `line-break`. Đoạn
    lồng bên trong đã lấy riêng; ghi chú soát bài bỏ. Lồng quá 200 tầng (không có ở tệp thường) → lấy chữ liền."""
    if sau > 200:
        return "".join(e.itertext())
    ra = [_TRANG_DAI.sub(" ", e.text or "")]
    for x in e:
        if x.tag == _OT + "s":
            ra.append(" " * min(max(_so_nguyen(x.get(_OT + "c")), 1), 100))
        elif x.tag == _OT + "tab":
            ra.append("\t")
        elif x.tag == _OT + "line-break":
            ra.append("\n")
        elif x.tag not in _ODF_BO:
            ra.append(_chu_odf(x, sau + 1))
        ra.append(_TRANG_DAI.sub(" ", x.tail or ""))
    return "".join(ra)


def _boc_odt(duong: Path, ten: str) -> dict:
    """Văn bản OpenDocument: cùng mức với Word (phần `content.xml` ≤ 20 MB). Bỏ chữ đã xóa (theo dõi thay đổi), ghi chú soát bài."""
    chu: list[str] = []
    tong, bo, o = 0, 0, []
    boqua = (_OT + "tracked-changes", _OO + "annotation")
    with zipfile.ZipFile(duong) as zf:
        if _odf_khoa(zf):
            return {"chu": None, "bao": [_bao("mat_khau", ten)]}
        for sk, e in _su_kien(zf, "content.xml", WORD_XML_TOIDA, mo=(*boqua, _OB + "table-cell")):
            if e.tag in boqua:
                bo += 1 if sk == "start" else -1
            elif bo:
                continue
            elif e.tag in (_OT + "p", _OT + "h"):
                chu += (_chu_odf(e), "\n")
                tong += len(chu[-2])
                if tong > WORD_XML_TOIDA:
                    raise _QuaLon(tong)
                tail = e.tail
                e.clear()
                e.tail = tail
            elif e.tag == _OB + "table-cell":
                _ket_o(chu, o, sk)
            elif e.tag == _OB + "table-row":
                _ket_hang(chu)
    return {"chu": "".join(chu).strip(), "bao": []}


def _gia_tri_ods(e) -> str:
    """Số, ngày lấy giá trị gốc (như Excel); còn lại lấy chữ hiện trong ô."""
    for k in ("value", "date-value", "time-value"):
        v = e.get(_OO + k)
        if v is not None:
            return v
    return "\n".join(_chu_odf(x) for x in e.findall(_OT + "p")) or e.get(_OO + "string-value") or ""


def _boc_ods(duong: Path, ten: str) -> dict:
    """Bảng tính OpenDocument: cùng mức với Excel (phần ≤ 40 MB, 5.000 hàng có chữ / trang tính, 400.000 ký tự). Ô lặp, hàng lặp
    ghi bằng số lần nên luôn chặn theo trần trước khi nhân ra."""
    bao: list[str] = []
    ra: list[str] = []
    dong: list[str] = []
    o: dict[int, str] = {}
    tong, dai, hang, cot = 0, 0, 0, 0

    def bao_mot(khoa: str) -> None:
        if _bao(khoa, ten) not in bao:
            bao.append(_bao(khoa, ten))

    O_O = (_OB + "table-cell", _OB + "covered-table-cell")
    with zipfile.ZipFile(duong) as zf:
        if _odf_khoa(zf):
            return {"chu": None, "bao": [_bao("mat_khau", ten)]}
        with contextlib.closing(_su_kien(zf, "content.xml", EXCEL_PHAN_TOIDA, (*O_O, _OB + "table-row"), mo=(_OB + "table",))) as sk_ds:
            for sk, e in sk_ds:
                if e.tag == _OB + "table":
                    if sk == "start":
                        dong = [f"[{(e.get(_OB + 'name') or '')[:300]}]"]
                        dai, hang, o, cot = len(dong[0]), 0, {}, 0
                    else:
                        ra.append("\n".join(dong))
                        tong += dai + 2
                        dong = []
                        if tong > EXCEL_KYTU_TOIDA:   # trang tính trống vẫn có tên
                            bao_mot("cat_kytu")
                            break
                elif e.tag in O_O:
                    lap = _so_nguyen(e.get(_OB + "number-columns-repeated"))
                    lap = EXCEL_COT_TOIDA + 1 if lap < 0 else max(lap, 1)
                    gt = _gia_tri_ods(e)
                    if gt:
                        if cot + lap > EXCEL_COT_TOIDA:
                            bao_mot("o_sai")
                        for c in range(cot, min(cot + lap, EXCEL_COT_TOIDA)):
                            o[c] = gt
                    cot = min(cot + lap, EXCEL_COT_TOIDA)
                elif e.tag == _OB + "table-row":
                    s = _ghep_hang(o, EXCEL_KYTU_TOIDA - tong - dai) if o else ""
                    lap = _so_nguyen(e.get(_OB + "number-rows-repeated"))
                    lap = EXCEL_HANG_TOIDA + 1 if lap < 0 else max(lap, 1)
                    o, cot = {}, 0
                    if not s:
                        continue
                    for _ in range(min(lap, EXCEL_HANG_TOIDA + 1)):
                        if hang >= EXCEL_HANG_TOIDA:
                            bao_mot("cat_hang")
                            break
                        hang += 1
                        dong.append(s)
                        dai += len(s) + 1
                        if tong + dai > EXCEL_KYTU_TOIDA:
                            bao_mot("cat_kytu")
                            return {"chu": "\n\n".join([*ra, "\n".join(dong)])[:EXCEL_KYTU_TOIDA].strip(), "bao": bao}
    return {"chu": "\n\n".join(ra)[:EXCEL_KYTU_TOIDA].strip(), "bao": bao}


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


def pdf_co_khoa(duong: Path) -> bool:
    """0.12.8 T128-02: PDF phải có mật khẩu mới mở được. Dấu `/Encrypt` nằm ở phần khai cuối tệp, luôn là chữ thường không nén –
    không có dấu này thì không mở tệp. Mở lỗi vì lý do khác → coi là không khóa."""
    with open(duong, "rb") as f:
        duoi = b""
        while k := f.read(MB):
            if b"/Encrypt" in duoi + k:
                break
            duoi = k[-8:]
        else:
            return False
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
        try:
            doc = PdfReader(f, strict=False)   # đưa tệp đang mở: nhận đường dẫn thì pypdf chép cả tệp vào bộ nhớ
            return bool(doc.is_encrypted and not doc.decrypt(""))
        except PyPdfError as e:
            return "password" in str(e).lower() or "decrypt" in str(e).lower()
        except Exception:  # noqa: BLE001 - PDF hỏng
            log.info("Chưa xem được cờ mật khẩu của PDF", exc_info=True)
            return False


def pdf_so_trang(duong: Path) -> int | None:
    """Số trang PDF; tệp hỏng → None."""
    from pypdf import PdfReader
    try:
        with open(duong, "rb") as f:
            return len(PdfReader(f, strict=False).pages)
    except Exception:  # noqa: BLE001 - PDF hỏng
        return None


_O_SO = re.compile(r"\D{0,4}\d[\d.,\s]*\D{0,4}")   # ô của bảng Word là số, kèm được dấu âm, mã tiền, %


def trong_tep_co(duong: Path, loai: str) -> dict:
    """0.12.9 (QĐ971): {chi_hinh, co_so} của tệp PDF, Word để màn 04 báo đúng câu. PDF: trang ít chữ coi như ảnh quét, `chi_hinh` = mọi
    trang đều vậy, `co_so` = có trang chữ mang số. Word: `co_so` = có ô bảng là số. Gặp số đầu tiên thì thôi đọc; không đọc được → None."""
    try:
        if loai == "pdf":
            from pypdf import PdfReader
            with open(duong, "rb") as f:
                trang, co_chu = PdfReader(f, strict=False).pages, False
                for i in range(min(len(trang), PDF_TRANG_TOIDA)):
                    s = (trang[i].extract_text() or "").strip()
                    if len(s) >= PDF_TRANG_IT_CHU:
                        co_chu = True
                        if re.search(r"\d", s):
                            return {"chi_hinh": False, "co_so": True}
                return {"chi_hinh": 0 < len(trang) <= PDF_TRANG_TOIDA and not co_chu, "co_so": False}
        with zipfile.ZipFile(duong) as zf:
            co = any(e.tag == _W + "tc" and _O_SO.fullmatch("".join(x.text or "" for x in e.iter(_W + "t")).strip())
                     for _, e in _su_kien(zf, "word/document.xml", WORD_XML_TOIDA))
        return {"chi_hinh": False, "co_so": co}
    except Exception:  # noqa: BLE001 - tệp hỏng, quá trần: chưa biết trong tệp có gì
        return {"chi_hinh": None, "co_so": None}


def boc(duong: Path, ten: str | None = None, tran_kytu: int | None = None, duoi: str | None = None) -> dict | None:
    """Bóc chữ 01 tệp Word / Excel / PDF → {chu, bao}: `chu` = chữ đã bóc (None khi không đọc được), `bao` = các câu báo
    người đọc hiểu (F05 TẠM). Tệp loại khác → None (nơi gọi tự xử lý). Không bao giờ ném lỗi ra ngoài.
    `duoi`: loại thật theo nội dung khi hỏi AI (T128-07), gồm cả các loại chỉ đường hỏi AI đọc (`LOAI_HOI`)."""
    duong = Path(duong)
    ten = ten or duong.name
    loai = LOAI_HOI.get(duoi) if duoi else LOAI.get(duong.suffix.lower())
    if loai is None:
        return None
    try:
        if tran_kytu is None:
            return {"word": _boc_word, "excel": _boc_excel, "pdf": _boc_pdf, "ppt": _boc_ppt, "odt": _boc_odt, "ods": _boc_ods, "xls": _boc_xls}[loai](duong, ten)
        # 0.12.1a T121a-06 (kho): trần ký tự / tệp – PDF, Word dừng đọc khi đủ trần; chữ dài hơn trần cắt, đánh dấu `cat_tran`
        kq = (_boc_pdf if loai == "pdf" else _boc_word)(duong, ten, tran_kytu) if loai != "excel" else _boc_excel(duong, ten)   # Excel ≤ 400.000 (QĐ460)
        if kq.get("chu") is not None and len(kq["chu"]) > tran_kytu:
            kq["chu"], kq["cat_tran"] = kq["chu"][:tran_kytu], True
        return kq
    except _QuaLon as e:
        return {"chu": None, "bao": [_bao("qua_lon", ten, n=_so_mb(e.co))]}
    except _KhongAnToan:
        return {"chu": None, "bao": [_bao("khong_an_toan", ten)]}
    except _CoMatKhau:
        return {"chu": None, "bao": [_bao("mat_khau", ten)]}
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


def chep_utf8(duong: Path, ma: str, dich: Path, loi: str = "strict") -> None:
    """T128-08: chép cả tệp chữ bảng mã `ma` thành tệp UTF-8 `dich` theo từng khối. Dấu rời của bảng mã Windows ghép vào chữ; chữ cuối khối
    giữ lại để không tách chữ khỏi dấu của nó. `loi` = "replace": byte hỏng thành dấu thay thế."""
    with open(duong, encoding=ma, errors=loi, newline="") as f, open(dich, "w", encoding="utf-8", newline="") as g:
        giu = ""
        while k := f.read(KHOI_DOC):
            k = giu + k
            i = len(k) - 1
            while i > 0 and unicodedata.combining(k[i]):
                i -= 1
            if len(k) - i > 1_000:   # chuỗi dấu rời bất thường: ghi luôn, không giữ lại
                i = len(k)
            g.write(unicodedata.normalize("NFC", k[:i]))
            giu = k[i:]
        g.write(unicodedata.normalize("NFC", giu))


def _khop_tung_khoi(mau, b: bytes):
    """Như `mau.finditer(b)` nhưng dò từng khối nhỏ. Lần khớp bắt đầu sau mép khối để khối sau dò lại, nên kết quả giống dò cả tệp."""
    tu = 0
    while tu < len(b):
        mep = tu + CHUOI_KHOI
        for m in mau.finditer(b, tu, min(len(b), mep + CHUOI_MEP)):
            if m.start() >= mep:
                break
            yield m
            tu = m.end()
        tu = max(tu, mep)


def _gom_chuoi(b: bytes, mau, ma: str, toi_da: int) -> tuple[list[str], bool]:
    """Các đoạn chữ khớp `mau`, tổng ≤ `toi_da` ký tự kể cả xuống dòng → (đoạn, còn nữa). Đoạn dài hơn 01 lần khớp được nối lại."""
    ra, co, dai, cuoi = [], set(), 0, -1
    for m in _khop_tung_khoi(mau, b):
        noi, cuoi = m.start() == cuoi, -1
        s = m[0].decode(ma, "ignore")
        if not noi:
            s = s.lstrip()
            if len(s.strip()) < 6 or s in co or (ma == "utf-16-le" and sum(c.isascii() for c in s) * 2 < len(s)):
                continue
            co.add(s)
            dai += bool(ra)
        s2 = s[:max(0, toi_da - dai)]
        if noi:
            ra[-1] += s2
        elif s2:
            ra.append(s2)
        dai += len(s2)
        if len(s2) < len(s):
            return [x.rstrip() for x in ra], True
        cuoi = m.end()
    return [x.rstrip() for x in ra], False


def chuoi_trong_tep(duong: Path, toi_da: int) -> tuple[str, bool]:
    """T128-07: các đoạn chữ từ 06 ký tự trong tệp nhị phân (ASCII, UTF-8 và UTF-16 tiếng Việt), mỗi đoạn 01 dòng, bỏ đoạn
    trùng → (chữ, còn nữa). Chỉ đọc byte, không chạy tệp."""
    try:
        with open(duong, "rb") as f:
            b = f.read(CHUOI_QUET)
            con = bool(f.read(1))
    except OSError:
        return "", False
    # Chữ UTF-16 (Office đời cũ) có phần riêng, không bị rác 8 bit của ảnh, phông lấy hết chỗ
    with _KHOA_DO:   # nhiều tệp dò cùng lúc chỉ tranh nhau 01 luồng tính: dò lần lượt, màn khác không phải chờ
        r16, con16 = _gom_chuoi(b, _CHUOI_16, "utf-16-le", toi_da // 2)
        r8, con8 = _gom_chuoi(b, _CHUOI_8, "utf-8", toi_da - sum(len(x) + 1 for x in r16))
        if con16:
            r16, con16 = _gom_chuoi(b, _CHUOI_16, "utf-16-le", max(toi_da // 2, toi_da - sum(len(x) + 1 for x in r8)))
    return "\n".join([*r8, *r16])[:toi_da], con or con8 or con16


def chu_tep_la(duong: Path) -> str:
    """T128-07 (QĐ888, QĐ889): chữ gửi AI cho tệp chưa có bộ đọc – đoạn chữ dò được + 256 byte đầu dạng số."""
    C = CHU_DINHKEM
    chu, con = chuoi_trong_tep(duong, CHUOI_KYTU_TOIDA)
    ra = [C["chuoi_dau"], chu] if chu else [C["chuoi_khong"]]
    if chu and con:
        ra.append(C["chuoi_cat"])
    with open(duong, "rb") as f:
        dau = f.read(BYTE_DAU)
    if dau:
        ra.append(C["byte_dau"].format(n=len(dau)))
        ra += [dau[i:i + 16].hex(" ") for i in range(0, len(dau), 16)]
    return "\n".join(ra)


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


# ================= 0.12.8 T128-01 – đọc Excel / CSV thành BẢNG có kiểu ô (Cổng nạp; QĐ460, QĐ471, QĐ802, QĐ887) =================
# Phần lấy từ mã nguồn bên thứ ba: server/doc_text.py, commit 838ea70 (MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md):
# `_date_styles` 141, `_serial_to_date` 173, `_cell_value` 212; sửa thành mã IGM360: đọc dần theo `_su_kien` (giữ chốt QĐ460),
# giữ số gốc, làm tròn tới giây, ngày đầu 1900, khuôn khoảng giờ / khuôn tiền không tính là ngày, trả bảng thay vì chữ.
# Khác `boc` (bóc chữ cho AI): hàm này trả ô có kiểu cho xem trước và bộ khuôn. Không câu chữ người dùng – chỉ mã, màn tự đổi ra chữ.
BANG_O_TOIDA = 1_000_000      # CTO đặt (QĐ723): tổng số ô có chữ giữ trong bộ nhớ mỗi lần đọc
BANG_KYTU_TOIDA = 20_000_000   # CTO đặt: tổng ký tự mỗi lần đọc, không tính chuỗi dùng chung (nhiều ô trỏ 01 bản, đã có trần 40 MB)
BANG_THE_TOIDA = 4_000_000    # CTO đặt: tổng thẻ XML duyệt qua mọi trang tính, kể cả hàng / ô rỗng (trang thật tối đa 1.048.576 hàng)
BANG_O_LOI_TOIDA = 100        # số ô lỗi liệt kê mỗi trang tính (tổng số ở `so_o_loi`)
MAU_MA = 4 * MB               # CTO đặt: phần đầu tệp chữ dùng để phân biệt UTF-8 có byte hỏng với bảng mã Windows
CSV_DONG_TOIDA = 4 * MB       # 01 dòng dài hơn → coi là tệp hỏng, không nạp hết vào bộ nhớ
KHUON_SO_TOIDA = 1_000        # CTO đặt: khuôn số dài hơn (Excel cho tối đa 255 ký tự) là khai sai, coi là khuôn số thường
GOP_TOIDA = 2_000             # CTO đặt: số vùng ô gộp giữ mỗi trang tính (tổng số ở `so_gop`)
DEM_SAU_TOIDA = 4_000_000     # CTO đặt: số thẻ XML duyệt thêm ở phần sau trần hàng, mỗi tệp – chỉ để đếm hàng chưa đọc và lấy vùng gộp
LOAI_BANG = (".xlsx", ".xlsm", ".xls", ".csv")
DOC_XLS = Path(__file__).with_name("docxls.py")   # bộ đọc .xls, chạy như chương trình riêng
DAU_OLE = bytes.fromhex("d0cf11e0a1b11ae1")   # tệp Office đời cũ, hoặc Office có mật khẩu (gói mã hóa nằm trong vỏ OLE)
_NGAY_SAN = frozenset(range(14, 23)) | {27, 30, 36, 45, 47, 50, 57}   # khuôn ngày giờ có sẵn (ECMA-376 18.8.30); 46 = [h]:mm:ss
_O_LOI = frozenset(("#DIV/0!", "#N/A", "#NAME?", "#NULL!", "#NUM!", "#REF!", "#VALUE!"))
_TIEN_SAN = {5, 6, 7, 8, 42, 44}   # khuôn tiền có sẵn: ký hiệu theo máy người mở, tệp không ghi loại nào
_TIEN = (("MYR", re.compile(r"(?<![^\W\d_])(?:RM|MYR)(?![^\W\d_])", re.I)), ("VND", re.compile(r"₫|(?<![^\W\d_])(?:VN[DĐ]|đồng|đ)(?![^\W\d_])", re.I)),
         ("SGD", re.compile(r"(?<!U)S\$|\bSGD\b", re.I)), ("USD", re.compile(r"(?<![A-Z])US\$|\bUSD\b", re.I)), ("THB", re.compile(r"฿|\bTHB\b", re.I)),
         ("IDR", re.compile(r"\b(?:Rp|IDR)\b", re.I)), ("PHP", re.compile(r"₱|\bPHP\b", re.I)), ("CNY", re.compile(r"\b(?:CNY|RMB)\b|元", re.I)),
         ("EUR", re.compile(r"€|\bEUR\b", re.I)))
_TIEN_VUNG = {("$", "409"): "USD", ("$", "en-us"): "USD", ("¥", "804"): "CNY", ("¥", "zh-cn"): "CNY"}   # ký hiệu nhiều nước dùng chung
_VUNG_GOP = re.compile(r"\$?([A-Z]{1,3})\$?(\d{1,7}):\$?([A-Z]{1,3})\$?(\d{1,7})")
_SO_MU = re.compile(r"[+-]?\d(?:[.,]\d+)?E\+(?:1[5-9]|[2-9]\d|\d{3,})", re.I)


class _TepHong(Exception):
    pass


class _CoMatKhau(Exception):
    pass


def chu_cot(i: int) -> str:
    """0 → A, 26 → AA."""
    s, i = "", i + 1
    while i:
        i, d = divmod(i - 1, 26)
        s = chr(65 + d) + s
    return s


def _so_nguyen(x: str | None) -> int:
    """Số nguyên không âm ghi trong thuộc tính XML; thiếu → 0; sai hoặc dài quá 07 chữ số → -1."""
    x = x or "0"
    return int(x) if x.isascii() and x.isdigit() and len(x) <= 7 else -1


def _la_khuon_ngay(ma: str) -> bool:
    """Khuôn số `ma` có hiện ngày / giờ không. Bỏ chữ trong ngoặc kép, trong ngoặc vuông, ký tự thoát; có `#` là khuôn số;
    có [h], [m], [s] là khoảng thời gian (không phải ngày)."""
    if len(ma or "") > KHUON_SO_TOIDA:
        return False
    ma = (ma or "").split(";")[0]
    if re.search(r"\[[hms]+\]", ma, re.I):
        return False
    tran = re.sub(r'"[^"]*"|\[[^\[\]]*\]|\\.|_.|\*.', "", ma).lower()
    return "#" not in tran and "general" not in tran and bool(re.search(r"[dmyhs]", tran))


def _la_khuon_thang(ma: str) -> bool:
    """Khuôn ngày chỉ hiện tháng, năm ("mmm-yy", "mm/yyyy"): không có ngày, không có giờ."""
    tran = re.sub(r'"[^"]*"|\[[^\[\]]*\]|\\.|_.|\*.', "", (ma or "").split(";")[0]).lower()
    return "y" in tran and not re.search(r"[dhs]", tran)


def _tien_cua_khuon(ma: str) -> str | None:
    """Loại tiền ghi trong khuôn số `ma`: mã tiền (MYR, VND…); "?" = có ký hiệu tiền nhưng không chắc loại nào, hoặc các phần
    dương / âm / không của khuôn ghi khác nhau; None = không ghi. Không đoán."""
    ra = set()
    for i, phan in enumerate(re.findall(r'(?:"[^"]*"|\\.|\[[^\[\]]*\]|[^;])+', (ma or "")[:KHUON_SO_TOIDA])):
        if i == 3:   # phần thứ 04 của khuôn dành cho chữ
            break
        chu, co = [], None
        for ngoac, thoat, vuong, le in re.findall(r'"([^"]*)"|\\(.)|\[([^\[\]]*)\]|([^\s#0?.,_*])', phan):
            if vuong:
                kh, _, vung = vuong[1:].strip().partition("-") if vuong[0] == "$" else ("", "", "")
                kh = kh.strip()
                m = _TIEN_VUNG.get((kh, vung.lower())) or next((m for m, x in _TIEN if x.search(kh)), None)
                co = m or co or ("?" if kh else None)
            else:
                chu.append(ngoac or thoat or le)
        s = "".join(chu)
        co = co or next((m for m, x in _TIEN if x.search(s)), None) or ("?" if any(unicodedata.category(x) == "Sc" for x in s) else None)
        if co:
            ra.add(co)
    return None if not ra else ra.pop() if len(ra) == 1 else "?"


def _chia_cua_khuon(ma: str) -> int:
    """Số lần chia 1.000 khi Excel hiện số theo khuôn `ma` (dấu phẩy đứng ngay sau chữ số cuối: "#,##0," = 1). Số lưu trong ô vẫn đủ,
    nên người nhìn Excel thấy nhỏ hơn số thật. Xét phần đầu của khuôn (số dương); khuôn chia theo số lớn hay nhỏ ("[<1000]0;0,"K"")
    thì xét mọi phần, các phần khác nhau → -1."""
    ma = (ma or "")[:KHUON_SO_TOIDA]
    phan = re.findall(r'(?:"[^"]*"|\\.|\[[^\[\]]*\]|[^;])+', ma)
    if not re.search(r"\[\s*[<>=]", re.sub(r'"[^"]*"|\\.', "", ma)):
        phan = phan[:1] if not ma.startswith(";") else []
    ra = set()
    for x in phan:
        so = re.sub(r"[^#0?.,]", "", re.sub(r'"[^"]*"|\[[^\[\]]*\]|\\.|_.|\*.', "", x))
        if re.search(r"[#0?]", so):
            ra.add(sum(len(y) for y in re.findall(r"(?<=[#0?.]),+(?=\.|$)", so)))
    return -1 if len(ra) > 1 else ra.pop() if ra else 0


def _le_cua_khuon(ma: str) -> int:
    """1 + số chữ số lẻ khuôn `ma` hiện ra ("#,##0," = 1, "#,##0.0," = 2), chỉ khi khuôn có chia 1.000; không thì 0."""
    ma = (ma or "")[:KHUON_SO_TOIDA]
    if _chia_cua_khuon(ma) < 1:
        return 0
    so = re.sub(r"[^#0?.]", "", re.sub(r'"[^"]*"|\[[^\[\]]*\]|\\.|_.|\*.', "", re.match(r'(?:"[^"]*"|\\.|\[[^\[\]]*\]|[^;])*', ma)[0]))
    return 1 + len(so.partition(".")[2])


def _o_doan(ds, hang: int):
    i = bisect.bisect_right(ds, hang, key=lambda d: d[0]) - 1
    return ds[i][2] if i >= 0 and hang <= ds[i][1] else None


def tien_o(t: dict, hang: int, cot: int) -> str | None:
    """Loại tiền ở định dạng của ô số (hàng thật, cột từ 0) trong trang tính `t` đọc với `day_du`."""
    return _o_doan(t["tien"].get(cot, ()), hang)


def chia_o(t: dict, hang: int, cot: int) -> int:
    """Số lần Excel chia 1.000 khi hiện ô số này (0 = hiện đúng số trong ô, -1 = tùy số lớn hay nhỏ). Khác 0 thì số trong ô đã đủ, không
    nhân thêm."""
    return _o_doan(t["chia"].get(cot, ()), hang) or 0


def le_o(t: dict, hang: int, cot: int) -> int | None:
    """Số chữ số lẻ Excel hiện ở ô có chia 1.000; None = không rõ."""
    n = _o_doan(t.get("chia_le", {}).get(cot, ()), hang)
    return n - 1 if n else None


def _la_1904(e) -> bool:
    return (e.get("date1904") or "").lower() in ("1", "true")


def _ngay_cua_tep(zf: zipfile.ZipFile) -> tuple[dict[int, bool], bool]:
    """(kiểu ô ngày, gốc ngày 1904) cho đường bóc chữ; phần kiểu hỏng → không đổi ngày, chữ trong tệp vẫn đọc đủ."""
    try:
        ngay = _kieu_ngay(zf)
        return ngay, bool(ngay) and any(_la_1904(e) for _, e in _su_kien(zf, "xl/workbook.xml", EXCEL_PHAN_TOIDA) if e.tag == _S + "workbookPr")
    except Exception:  # noqa: BLE001 - chỉ mất phần đổi ngày
        log.warning("Chưa đọc được kiểu ô của tệp Excel", exc_info=True)
        return {}, False


def _kieu_ngay(zf: zipfile.ZipFile, tien: dict[int, tuple] | None = None) -> dict[int, bool]:
    """`_theo_khuon` của tệp .xlsx."""
    if "xl/styles.xml" not in zf.namelist():
        return {}
    khuon = {}
    for _, e in _su_kien(zf, "xl/styles.xml", EXCEL_PHAN_TOIDA):
        if e.tag == _S + "numFmt":
            khuon[_so_nguyen(e.get("numFmtId"))] = (e.get("formatCode") or "")[:KHUON_SO_TOIDA + 1]
        elif e.tag == _S + "cellXfs":
            # dừng ở đây: numFmt phía sau thuộc định dạng có điều kiện (dxfs), có thể trùng mã với khuôn của ô
            return _theo_khuon(khuon, [_so_nguyen(x.get("numFmtId")) for x in e.findall(_S + "xf")], tien)
    return {}


def _theo_khuon(khuon: dict[int, str], kieu: list[int], tien: dict[int, tuple] | None = None) -> dict[int, bool]:
    """`khuon` = {mã khuôn: khuôn số ghi trong tệp}, `kieu` = mã khuôn của từng kiểu ô → {số thứ tự kiểu ô hiện ngày / giờ: chỉ hiện tháng, năm}. Có `tien`
    thì ghi thêm vào đó {kiểu ô: (loại tiền, số lần chia 1.000, `_le_cua_khuon`)}."""
    rieng = {n: (_la_khuon_ngay(ma), _la_khuon_thang(ma), None if tien is None else (_tien_cua_khuon(ma), _chia_cua_khuon(ma), _le_cua_khuon(ma))) for n, ma in khuon.items()}
    ra = {}
    for i, n in enumerate(kieu):
        la_ngay, thang, m = rieng.get(n) or (n in _NGAY_SAN, n == 17, ("?" if n in _TIEN_SAN else None, 0))   # 17 = mmm-yy
        if n >= 0 and la_ngay:
            ra[i] = thang
        elif tien is not None and n >= 0 and any(m):
            tien[i] = m
    return ra


def _so_ra_ngay(v: str, goc1904: bool, chi_thang: bool = False) -> str | None:
    """Số ngày của Excel → "YYYY-MM-DD[ HH:MM:SS]", nhỏ hơn 1 → "HH:MM:SS"; không đổi được → None. Ô chỉ hiện tháng mà lưu ngày 01 (Excel tự thêm khi
    gõ "11/2026") hoặc ngày cuối tháng → "YYYY-MM": số của cả tháng, không phải của 01 ngày."""
    try:
        giay = round(float(v) * 86_400)
        if giay < 0:
            return None
        if giay < 86_400:
            return (datetime(1900, 1, 1) + timedelta(seconds=giay)).strftime("%H:%M:%S")
        # Excel coi 1900 là năm nhuận: từ số 60 (29/02/1900 không có thật) lệch 01 ngày
        goc = datetime(1904, 1, 1) if goc1904 else datetime(1899, 12, 31 if giay < 60 * 86_400 else 30)
        d = goc + timedelta(seconds=giay)
    except (ValueError, OverflowError):
        return None
    if chi_thang and 1 in (d.day, (d + timedelta(1)).day) and giay % 86_400 == 0:
        return f"{d.year:04d}-{d:%m}"
    return f"{d.year:04d}-{d:%m-%d}" + (f" {d:%H:%M:%S}" if giay % 86_400 else "")


def _chu_o(e) -> str:
    """Chữ của 01 chuỗi (si / is), bỏ phần phiên âm `rPh`."""
    ra = []
    for x in e:
        if x.tag == _S + "t":
            ra.append(x.text or "")
        elif x.tag != _S + "rPh":
            ra.append(_chu_o(x))
    return "".join(ra)


def _loi_so(v: str) -> str | None:
    """Lý do báo của ô SỐ: `so_sai` (không phải số), `so_dai` (từ 16 chữ số: Excel chỉ giữ 15, phần sau đã mất – mã đơn 19
    chữ số lưu dạng số; chỉ báo, không sửa), None."""
    try:
        d = Decimal(v)
    except ArithmeticError:
        return "so_sai"
    if not d.is_finite() or d and d.adjusted() > 308:   # lớn hơn số lớn nhất Excel giữ được: khai sai
        return "so_sai"
    return "so_dai" if d and d.adjusted() >= 15 else None


def _gia_tri_o(e, chung: list[str], ngay: dict[int, bool], goc1904: bool) -> tuple[str, str, str, str | None]:
    """01 ô `<c>` → (chữ hiện, kiểu chu / so / ngay / loi, chữ gốc, lý do báo | None)."""
    t, ve = e.get("t") or "n", e.find(_S + "v")
    v = (ve.text or "") if ve is not None else ""
    if e.find(_S + "f") is not None and not v and t != "str":
        return "", "loi", "", "chua_tinh"   # tệp do phần mềm không tính ghi ra, hoặc chưa mở bằng Excel
    if t == "s":
        try:
            i = int(v)
            x = chung[i] if i >= 0 else ""
        except (ValueError, IndexError):
            x = ""
        return x, "chu", x, None
    if t == "inlineStr":
        oi = e.find(_S + "is")
        x = _chu_o(oi) if oi is not None else ""
        return x, "chu", x, None
    if t == "e":
        return v, "loi", v, "loi_congthuc"
    if t == "b":
        return {"1": "TRUE", "0": "FALSE"}.get(v, v), "chu", v, None
    if t in ("str", "d"):
        return v, "ngay" if t == "d" else "chu", v, None
    if not v:
        return "", "so", "", None
    return _o_so(v, _so_nguyen(e.get("s")), ngay, goc1904)


def _o_so(v: str, s: int, ngay: dict[int, bool], goc1904: bool) -> tuple[str, str, str, str | None]:
    """Ô số `v` mang kiểu ô `s`; kiểu ô ngày thì đổi ra ngày."""
    loi = _loi_so(v)
    if loi != "so_sai" and s in ngay:
        d = _so_ra_ngay(v, goc1904, ngay[s])
        return (d, "ngay", v, None) if d else (v, "loi", v, "ngay_sai")   # ngoài khoảng ngày Excel hiện được
    return v, "loi" if loi == "so_sai" else "so", v, loi


class _Trang:
    """Gom 01 trang tính: bỏ hàng rỗng, dừng khi đủ hàng (`cat` = "hang") hoặc chạm trần cả tệp (`cat` = "o": số ô, số ký
    tự, số thẻ XML, số byte giải nén). `dem` = [ô, ký tự, thẻ], chung cho mọi trang tính."""

    def __init__(self, ten: str, an: bool, hang_toida: int, dem: list[int], dem_sau: list[int] | None = None):
        """`dem_sau` = [số thẻ còn được duyệt sau trần hàng], chung cho cả tệp; None = đường xem trước, thôi đọc ngay ở trần hàng."""
        self.kq = {"ten": ten, "an": an, "hang": [], "so_cot": 0, "cat": None, "loi": None, "o_loi": [], "so_o_loi": 0}
        self.hang_toida, self.dem, self.dem_sau = hang_toida, dem, dem_sau
        if dem_sau is not None:
            self.kq |= {"hang_chua_doc": 0, "gop": [], "so_gop": 0, "tien": {}, "chia": {}, "hang_an": [], "cot_an": []}

    def the(self) -> bool:
        """Đếm 01 thẻ XML; False khi đã quá trần."""
        self.dem[2] += 1
        if self.dem[2] <= BANG_THE_TOIDA:
            return True
        self.kq["cat"] = "o"
        return False

    def them(self, so: int, o: dict, kytu: int = 0) -> bool:
        """o: {cột: (chữ, kiểu, gốc, lý do)}; `kytu`: số ký tự hàng này giữ thêm; trả False khi thôi đọc."""
        k = self.kq
        co = {c: x[:3] for c, x in o.items() if x[0] or x[3]}
        if not co:
            return True
        if len(k["hang"]) >= self.hang_toida:
            k["cat"] = "hang"
        elif self.dem[0] + len(co) > BANG_O_TOIDA or self.dem[1] + kytu > BANG_KYTU_TOIDA:
            k["cat"] = "o"
        if k["cat"]:
            return False
        self.dem[0] += len(co)
        self.dem[1] += kytu
        k["hang"].append((so, co))
        k["so_cot"] = max(k["so_cot"], max(co) + 1)
        for c in sorted(c for c, x in o.items() if x[3]):
            self.bao_o(so, chu_cot(c), o[c][3])
        return True

    def dem_tiep(self) -> bool:
        """Đã đủ hàng: còn đọc tiếp để đếm hàng chưa đọc, lấy vùng gộp không. Hết lượt duyệt → số hàng, số vùng thành None (không rõ)."""
        k = self.kq
        if self.dem_sau is None or k["cat"] != "hang":
            return False
        self.dem_sau[0] -= 1
        if self.dem_sau[0] < 0:
            k["hang_chua_doc"] = k["so_gop"] = None
            return False
        return True

    def ghi_them(self, so: int, tien: dict[int, tuple], an: bool) -> None:
        """Hàng vừa nhận: loại tiền, số lần chia 1.000 của từng ô số, gom thành đoạn [hàng đầu, hàng cuối, giá trị]; hàng ẩn."""
        k = self.kq
        if not k["hang"] or k["hang"][-1][0] != so:
            return
        if an:
            ds = k["hang_an"]
            if ds and ds[-1][1] == so - 1:
                ds[-1][1] = so
            else:
                ds.append([so, so])
        for c, x in tien.items():
            for khoa, m in zip(("tien", "chia"), x):
                ds = k[khoa].setdefault(c, [])
                if ds and ds[-1][2] == m:
                    ds[-1][1] = so
                else:
                    ds.append([so, so, m])
            if len(x) > 2 and x[2]:          # chỉ tra ở ô có chia, nên không cần đoạn ngắt
                ds = k.setdefault("chia_le", {}).setdefault(c, [])
                if ds and ds[-1][2] == x[2]:
                    ds[-1][1] = so
                else:
                    ds.append([so, so, x[2]])

    def xong(self) -> None:
        """Bỏ các đoạn trống (chỉ dùng để ngắt đoạn); chạm trần cả tệp thì số hàng chưa đọc là không rõ."""
        k = self.kq
        if self.dem_sau is not None:
            for khoa in ("tien", "chia"):
                k[khoa] = {c: x for c, ds in k[khoa].items() if (x := [d for d in ds if d[2]])}
            if k["cat"] == "o" or k["loi"]:
                k["hang_chua_doc"] = k["so_gop"] = None

    def them_gop(self, ref: str | None) -> None:
        m = _VUNG_GOP.fullmatch((ref or "").upper())
        if not m:
            return
        self.gop(int(m[2]), _so_cot(m[1] + "1"), int(m[4]), _so_cot(m[3] + "1"))

    def gop(self, r1: int, c1: int, r2: int, c2: int) -> None:
        if 0 < r1 <= r2 and c1 <= c2 < EXCEL_COT_TOIDA:
            self.kq["so_gop"] += 1
            if len(self.kq["gop"]) < GOP_TOIDA:
                self.kq["gop"].append((r1, c1, r2, c2))

    def bao_o(self, so: int, cot: str, lydo: str) -> None:
        self.kq["so_o_loi"] += 1
        if len(self.kq["o_loi"]) < BANG_O_LOI_TOIDA:
            self.kq["o_loi"].append({"hang": so, "cot": cot, "lydo": lydo})


def _bang_excel(duong: Path, hang_toida: int, day_du: bool = False) -> dict:
    with open(duong, "rb") as f:
        if f.read(8) == DAU_OLE:
            f.seek(0)
            dau, khoa = b"", "EncryptedPackage".encode("utf-16-le")
            while k := f.read(MB):
                if khoa in dau + k:
                    return {"loi": "mat_khau", "mahoa": None, "sheet": []}
                dau = k[-len(khoa):]
            raise _TepHong()
    ra, dem, nen, dem_sau, tien = [], [0, 0, 0], [0], [DEM_SAU_TOIDA] if day_du else None, {} if day_du else None
    with zipfile.ZipFile(duong) as zf:
        co = set(zf.namelist())
        if "xl/workbook.xml" not in co:
            raise _TepHong()
        an, goc1904 = set(), False
        for _, e in _su_kien(zf, "xl/workbook.xml", EXCEL_PHAN_TOIDA):
            if e.tag == _S + "workbookPr":
                goc1904 = _la_1904(e)
            elif e.tag == _S + "sheet" and (e.get("state") or "visible") != "visible":
                an.add(e.get("name") or "")
        chung: list[str] = []
        if "xl/sharedStrings.xml" in co:
            for _, e in _su_kien(zf, "xl/sharedStrings.xml", EXCEL_PHAN_TOIDA, dem=nen):
                if e.tag == _S + "si":
                    chung.append(_chu_o(e))
                    e.clear()
        ngay = _kieu_ngay(zf, tien)
        for ten, phan in _ds_trang_tinh(zf):
            t = _Trang(ten, ten in an, hang_toida, dem, dem_sau)
            ra.append(t.kq)
            if len(ra) > 1 and ra[-2]["cat"] == "o":   # đã chạm trần cả tệp: không mở các trang sau
                t.kq["cat"] = "o"
                t.xong()
                continue
            try:
                with contextlib.closing(_su_kien(zf, phan, EXCEL_PHAN_TOIDA, (_S + "c", _S + "row", _S + "mergeCell"), nen)) as sk:
                    _bang_trang_tinh(sk, t, chung, ngay, goc1904, tien)
            except _QuaLon:
                t.kq["loi"] = "qua_lon"   # trang khác vẫn đọc
            except _HetTran:
                t.kq["cat"] = "o"
            t.xong()
    if not ra:
        raise _TepHong()
    return {"loi": None, "mahoa": None, "sheet": ra}


def _bang_trang_tinh(sk, t: _Trang, chung: list[str], ngay: dict[int, bool], goc1904: bool, kieu_tien: dict[int, tuple] | None = None) -> None:
    """`kieu_tien` khác None = đọc đầy đủ: thêm loại tiền ở định dạng ô, phần ẩn, ô gộp, và đếm số hàng sau trần hàng."""
    so, o, ke, sai, kytu, tien, co = 0, {}, 0, 0, 0, {}, False   # ke: cột của ô không ghi địa chỉ; sai: số ô khai cột ngoài XFD
    for _, e in sk:
        if t.kq["cat"] == "hang":
            if not t.dem_tiep():
                return
            if e.tag == _S + "c":
                co = co or bool(e.findtext(_S + "v") or any(x.text for x in e.iter(_S + "t"))) or e.find(_S + "f") is not None
                e.clear()
            elif e.tag == _S + "row":
                t.kq["hang_chua_doc"] += co
                co = False
                e.clear()
            elif e.tag == _S + "mergeCell":
                t.them_gop(e.get("ref"))
            continue
        if not t.the():
            return
        if e.tag == _S + "c":
            c = _so_cot(e.get("r"))
            c = ke if c is None else c
            if c < EXCEL_COT_TOIDA:
                o[c], ke = _gia_tri_o(e, chung, ngay, goc1904), c + 1
                kytu += 0 if e.get("t") == "s" else len(o[c][0])
                if kieu_tien is not None and o[c][1] == "so" and o[c][0]:
                    tien[c] = kieu_tien.get(_so_nguyen(e.get("s")), (None, 0))
            else:
                sai += 1
            e.clear()
        elif e.tag == _S + "row":
            r = _so_nguyen(e.get("r"))
            so, an = r if r > 0 else so + 1, (e.get("hidden") or "").lower() in ("1", "true")
            e.clear()
            if not t.them(so, o, kytu):
                if kieu_tien is None or t.kq["cat"] != "hang":
                    return
                t.kq["hang_chua_doc"] += 1
            else:
                if kieu_tien is not None:
                    t.ghi_them(so, tien, an)
                for _ in range(sai):
                    t.bao_o(so, "", "cot_sai")
            o, ke, sai, kytu, tien = {}, 0, 0, 0, {}
        elif kieu_tien is not None and e.tag == _S + "mergeCell":
            t.them_gop(e.get("ref"))
        elif kieu_tien is not None and e.tag == _S + "col" and (e.get("hidden") or "").lower() in ("1", "true"):
            c1, c2 = _so_nguyen(e.get("min")), min(_so_nguyen(e.get("max")), EXCEL_COT_TOIDA)
            if 0 < c1 <= c2 and len(t.kq["cot_an"]) < GOP_TOIDA:
                t.kq["cot_an"].append([c1 - 1, c2 - 1])


def _doc_xls(duong: Path):
    """Các khối `docxls.py` đọc ra (xem đầu tệp đó). Chương trình riêng, môi trường không có khóa nào của máy chủ; thôi đọc giữa chừng thì tắt nó."""
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG") if k in os.environ}
    pr = subprocess.Popen([sys.executable, "-I", "-B", str(DOC_XLS), str(Path(duong).resolve())], env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for d in pr.stdout:
            x = json.loads(d)
            if x.get("loi") == "mat_khau":
                raise _CoMatKhau()
            if x.get("loi") == "qua_lon":
                raise _QuaLon(Path(duong).stat().st_size)
            if "loi" in x:
                raise _TepHong()
            if "het" in x:
                pr.wait()   # đọc đủ: để chương trình tự đóng tệp rồi mới trả tệp cho nơi gọi xóa
                return
            yield x
        raise _TepHong()   # dừng giữa chừng: không coi phần đã đọc là cả tệp
    finally:
        pr.kill()
        pr.stdout.close()
        pr.wait()


def _chu_so(v: float) -> str:
    """Số trong .xls → chữ như Excel ghi vào .xlsx, để 02 kiểu tệp làm tròn như nhau: số gõ có tối đa 02 chữ số lẻ thì ghi gọn, còn lại đủ 17 chữ số."""
    if abs(v) < 1e16 and v == int(v):
        return str(int(v))
    gon = f"{v:.15g}"
    if abs(v) < 1e7 and v * 100 == int(v * 100) and float(gon) == v:
        return gon
    if 0.1 <= abs(v) < 1e16:
        return f"{v:.17g}"
    so, _, mu = f"{v:.16e}".partition("e")
    return so.rstrip("0").rstrip(".") + f"E{int(mu):+d}" if mu else so   # so: vô cực, không phải số


def _bang_xls(duong: Path, hang_toida: int, day_du: bool = False) -> dict:
    """Cùng dạng với `_bang_excel`. Tệp không ghi công thức nào chưa tính, nên không có lý do `chua_tinh`."""
    dem, dem_sau, tien, chung, ra = [0, 0, 0], [DEM_SAU_TOIDA] if day_du else None, {}, [], []
    ngay, goc1904, trang, t = {}, False, [], None
    with contextlib.closing(_doc_xls(duong)) as ds:
        for x in ds:
            if "khuon" in x:
                goc1904, trang = x["goc1904"], x["trang"]
                ngay = _theo_khuon({int(n): ma[:KHUON_SO_TOIDA + 1] for n, ma in x["khuon"].items()}, x["xf"], tien)
            elif "chu" in x:
                chung += x["chu"]
            elif "i" in x:
                t = _Trang(*trang[x["i"]], hang_toida, dem, dem_sau)
                ra.append(t.kq)
                if day_du:
                    t.kq["cot_an"] = x["cot_an"][:GOP_TOIDA]
            elif "gop" in x:
                if day_du and t.kq["so_gop"] is not None:
                    for g in x["gop"]:
                        t.gop(*g)
                t.xong()
            else:
                _hang_xls(x, t, chung, ngay, goc1904, tien if day_du else None)
                if t.kq["cat"] == "o":   # đã chạm trần cả tệp: không đọc tiếp, vẫn nêu tên các trang sau
                    t.xong()
                    break
    for ten, an in trang[len(ra):]:
        t = _Trang(ten, an, hang_toida, dem, dem_sau)
        t.kq["cat"] = "o"
        t.xong()
        ra.append(t.kq)
    if not ra:
        raise _TepHong()
    return {"loi": None, "mahoa": None, "sheet": ra}


def _hang_xls(x: dict, t: _Trang, chung: list[str], ngay: dict[int, bool], goc1904: bool, kieu_tien: dict[int, tuple] | None) -> None:
    if t.kq["cat"] == "hang":
        if t.dem_tiep():
            t.kq["hang_chua_doc"] += 1
        return
    t.dem[2] += len(x["o"])
    if not t.the():
        return
    o, tien, kytu = {}, {}, 0
    for c, loai, v, s in x["o"]:
        if loai == "s":
            o[c] = (chung[v], "chu", chung[v], None)
        elif loai == "e":
            o[c] = (v, "loi", v, "loi_congthuc")
        elif loai == "b":
            o[c] = ("TRUE" if v else "FALSE", "chu", str(v), None)
        else:
            o[c] = _o_so(_chu_so(v), s, ngay, goc1904)
            kytu += len(o[c][0])
            if kieu_tien is not None and o[c][1] == "so":
                tien[c] = kieu_tien.get(s, (None, 0))
    if t.them(x["h"], o, kytu):
        if kieu_tien is not None:
            t.ghi_them(x["h"], tien, x["an"])
    elif kieu_tien is not None and t.kq["cat"] == "hang":
        t.kq["hang_chua_doc"] += 1


def _boc_xls(duong: Path, ten: str) -> dict:
    """Bóc chữ .xls cho lượt hỏi AI: cùng dạng, cùng trần với `_boc_excel`."""
    bao, ra, tong = [], [], 0
    for t in _bang_xls(duong, EXCEL_HANG_TOIDA)["sheet"]:
        if t["cat"] == "hang" and _bao("cat_hang", ten) not in bao:
            bao.append(_bao("cat_hang", ten))
        dong, dai = [f"[{t['ten']}]"], len(t["ten"]) + 2
        for _, o in t["hang"]:
            s = _ghep_hang({c: v[2] if v[1] == "chu" else v[0] for c, v in o.items()}, EXCEL_KYTU_TOIDA - tong - dai)
            dong.append(s)
            dai += len(s) + 1
            if tong + dai > EXCEL_KYTU_TOIDA:
                break
        khoi = "\n".join(dong)
        if tong + len(khoi) + 2 > EXCEL_KYTU_TOIDA:
            ra.append(khoi[:max(0, EXCEL_KYTU_TOIDA - tong)])
            bao.append(_bao("cat_kytu", ten))
            break
        ra.append(khoi)
        tong += len(khoi) + 2
    return {"chu": "\n\n".join(x for x in ra if x).strip(), "bao": bao}


def _dong_csv(f):
    """Từng dòng của tệp CSV; dòng dài bất thường hoặc có ký tự \\x00 → tệp hỏng."""
    while d := f.readline(CSV_DONG_TOIDA + 1):
        if len(d) > CSV_DONG_TOIDA or "\x00" in d:
            raise _TepHong()
        yield unicodedata.normalize("NFC", d)


def _dau_ngan(mau: list[str]) -> str:
    """Dấu ngăn cột cho ra nhiều hàng cùng số cột nhất (Excel tiếng Việt dùng `;`)."""
    diem = {}
    for d in (",", ";", "\t", "|"):
        try:
            rong = [len(h) for h in csv.reader(mau, delimiter=d) if len(h) > 1]
        except csv.Error:   # ngăn bằng dấu này thì 01 ô dài quá mức: không phải dấu ngăn của tệp
            rong = []
        hay = max(set(rong), key=lambda n: (rong.count(n), n), default=0)
        diem[d] = (rong.count(hay), hay)
    return max(diem, key=lambda d: diem[d])


def _bang_csv(duong: Path, hang_toida: int, day_du: bool = False) -> dict:
    with open(duong, "rb") as f:
        dau = f.read(4)
        if dau[:2] in (b"\xff\xfe", b"\xfe\xff"):
            ds_ma = [("utf-16", "strict")]
        else:   # chữ UTF-8 có vài byte hỏng vẫn là UTF-8; còn lại cp1258: CSV Excel Windows tiếng Việt
            ds_ma = [("utf-8-sig", "strict"), ("utf-8-sig" if loaitep.utf8_hong(dau + f.read(MAU_MA)) else "cp1258", "replace")]
    for ma, loi in ds_ma:
        t = _Trang("", False, hang_toida, [0, 0, 0], [DEM_SAU_TOIDA] if day_du else None)
        try:
            with open(duong, encoding=ma, errors=loi, newline="") as f:
                mau = list(itertools.islice(_dong_csv(f), 30))
                if m := re.fullmatch(r"sep=(.)\r?\n?", mau[0] if mau else "", re.I):
                    ngan, bo = m.group(1), 1
                else:
                    ngan, bo = _dau_ngan(mau), 0
                f.seek(0)
                for so, h in enumerate(csv.reader(itertools.islice(_dong_csv(f), bo, None), delimiter=ngan), 1):
                    if t.kq["cat"]:   # đã đủ hàng: chỉ đếm phần còn lại
                        if not t.dem_tiep():
                            break
                        t.kq["hang_chua_doc"] += any(h)
                        continue
                    o = {}
                    for c, x in enumerate(h[:EXCEL_COT_TOIDA]):
                        if x in _O_LOI:
                            o[c] = (x, "loi", x, "loi_congthuc")
                        elif x:
                            o[c] = (x, "chu", x, "so_dai" if _SO_MU.fullmatch(x.strip()) else None)
                    if not t.them(so, o, sum(len(x) for x in h)):
                        if not day_du or t.kq["cat"] != "hang":
                            break
                        t.kq["hang_chua_doc"] += 1
                        continue
                    if len(h) > EXCEL_COT_TOIDA:
                        t.bao_o(so, "", "cot_sai")
        except UnicodeDecodeError:
            continue
        t.xong()
        return {"loi": None, "mahoa": ma.removesuffix("-sig"), "sheet": [t.kq]}
    raise _TepHong()


def doc_bang(duong: Path, duoi: str | None = None, hang_toida: int = EXCEL_HANG_TOIDA, day_du: bool = False, moi_hang: bool = False) -> dict | None:
    """Đọc .xlsx / .xlsm / .xls / .csv thành bảng → {loi, mahoa, sheet}: `loi` = None | mat_khau | qua_lon | khong_an_toan | loi_doc;
    `sheet` = [{ten, an, hang: [(số hàng thật, {cột từ 0: (chữ, kiểu, gốc)})], so_cot, cat, loi, o_loi, so_o_loi}].
    Kiểu: chu, so, ngay, loi. Không chuẩn hóa tiền / ngày / phần trăm. Tệp loại khác → None. Không ném lỗi ra ngoài.
    `day_du` (0.12.9, đọc hiểu tệp; QĐ905) – mỗi trang tính thêm: `hang_chua_doc` số hàng có chữ sau trần hàng (None = không rõ);
    `gop` [(hàng đầu, cột đầu, hàng cuối, cột cuối)], `so_gop`; `tien` {cột: [[hàng đầu, hàng cuối, loại tiền ở định dạng ô]]}, xem
    `tien_o`; `chia` cùng dạng: số lần Excel chia 1.000 khi hiện, xem `chia_o`, tệp có ô như vậy thì kèm `chia_le`, xem `le_o`; `hang_an`, `cot_an` [[đầu, cuối]] phần đang ẩn (vẫn đọc). Ô gộp chỉ báo vùng, không tự điền (QĐ35).
    `moi_hang` – lượt chép số: không cắt ở `EXCEL_HANG_TOIDA`, chỉ còn các trần bộ nhớ của cả tệp (`cat` = "o")."""
    duong = Path(duong)
    duoi = (duoi or duong.suffix).lower()
    if duoi not in LOAI_BANG:
        return None
    try:
        return {".csv": _bang_csv, ".xls": _bang_xls}.get(duoi, _bang_excel)(duong, EXCEL_HANG_HET if moi_hang else min(hang_toida, EXCEL_HANG_TOIDA), day_du)
    except _QuaLon as e:
        return {"loi": "qua_lon", "mahoa": None, "sheet": [], "co": e.co}
    except _KhongAnToan:
        ma = "khong_an_toan"
    except _CoMatKhau:
        ma = "mat_khau"
    except _TepHong:
        ma = "loi_doc"
    except Exception:  # noqa: BLE001 - tệp hỏng, sai khuôn: trả mã lỗi, tệp vẫn lưu được
        log.warning("Chưa đọc được tệp thành bảng", exc_info=True)
        ma = "loi_doc"
    return {"loi": ma, "mahoa": None, "sheet": []}


def cau_loi_bang(kq: dict, ten: str) -> str | None:
    """Câu báo cho `loi` của `doc_bang` – dùng lại câu có sẵn của phần bóc chữ."""
    if not kq["loi"]:
        return None
    return _bao(kq["loi"], ten, **({"n": _so_mb(kq["co"])} if kq["loi"] == "qua_lon" else {}))
