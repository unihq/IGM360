"""0.11.0 P15 cụm ⑥a [DL] – link chia sẻ hội thoại (QĐ439; PD51, PD52; A19–A22; CDA phiếu 23 mục 19.2 N-C6-1…N-C6-5).

Học cách làm của mã tham khảo QĐ721 (nguồn ghi ở `tailieu/Songuongoc.md`): link hội thoại là ẢNH CHỤP tới mốc – tin gõ sau không
tự lọt ra ngoài; chia sẻ lại cùng cuộc thì dời mốc tới tin cuối và GIỮ mã; trang công khai dựng sẵn ở máy chủ, 0 script, CSP
`sandbox`; đếm lượt xem bằng băm có muối, 30 phút 01 lượt, bỏ máy. Viết lại theo IGM360: lưu bảng H18 `chiase_lienket` (0 tệp
JSON, 0 cột mới), không hạn dùng (QĐ439), thu hồi ghi `thuhoi_luc` (không xóa dòng), muối suy từ khóa chủ bằng HKDF nhãn riêng.
Mã QR: TẠM BỎ tới khi anh chốt (CPO C6-QR, HC-05).
"""
# Phần lấy từ mã nguồn bên thứ ba (commit 2ef49ede; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/share_store.py,
# server/share_render.py, server/share_stats.py, server/bot_shield.py – cách làm link hội thoại ảnh chụp
# tới mốc + dời mốc giữ mã, trang dựng ở máy chủ 0 script CSP sandbox, băm người xem có muối 30 phút 01 lượt, danh sách máy chặn;
# viết lại, không chép nguyên văn.
import base64
import hashlib
import hmac
import html
import json
import logging
import re
import os
import secrets
import shutil
import time
import unicodedata
from pathlib import Path

from maychu.dulieu import ketnoi, maso, muigio
from maychu.hethong.mohinh import trochuyen

TRANGTHAI_XEM = ("dung", "luutru")   # HC-04 TẠM (CPO CUM6-SOAT-TL): cuộc ở mục Đã xóa → trang công khai 404, KHÔNG tự thu hồi;
#                                      lấy lại → xem lại được. Anh chốt khác thì sửa đúng 01 chỗ này.
DIA_CHI_NGAN, DIA_CHI_DAI = 3, 64   # N-C6-3 đính chính (CDA phiếu 23 mục 21, CPO C6-DINHCHINH): địa chỉ tự đặt chuẩn hóa kiểu slug
DIA_CHI = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")   # chữ thường, số, gạch nối ở giữa
NHAN_TOI_DA = 120
KHUNG_XEM = 30 * 60   # cùng người xem trong 30 phút = cùng 01 lượt
GAN_DAY_TOI_DA = 500   # N-C6-4: số băm người xem giữ lại, bỏ băm cũ nhất (số khách sau mức này là ước tính)
GIU_NGAY = 60   # số lượt theo ngày giữ 60 ngày ("7 ngày: {nn}" QĐ455 3c = tổng 07 ngày cuối)
_GIAY = "CAST(strftime('%s', {}) AS INTEGER)"   # so giờ bằng SỐ GIÂY (chuỗi có độ lệch múi), không so chuỗi – N-C6-5
_COT = ("id", "hoithoai_id", "ma_lienket", "duongdan_tuchon", "nhan", "moc_tin_id", "luotxem_json", "nguoi_tao", "tao_luc",
        "cap_nhat_luc", "thuhoi_luc")

CHU = {
    "dai": "Địa chỉ link cần từ 03 đến 64 ký tự.",   # TAM P15-06 – chờ anh chốt (QĐ648)
    "trung": "Địa chỉ này đã có link khác dùng. Chọn địa chỉ khác.",   # P15-07 cột A gom chữ 0.11.0 (QĐ733, QĐ781)
    "nhan": "Tên quá dài",   # QĐ208 #18 (cùng câu đổi tên cuộc)
    "khong_ton_tai": "Link không tồn tại",   # TAM P15-14 – chờ anh chốt (QĐ648)
    "khong_ton_tai_2": "Link đã bị thu hồi hoặc không đúng. Hỏi lại người gửi link.",   # TAM P15-14
    "chiase": "Cuộc trò chuyện được chia sẻ", "chidoc": "chỉ đọc", "moc": "Các tin tới lúc chia sẻ: {giờ · ngày}",   # QĐ455 dòng 3c
}


class TrungDuongDan(ValueError):
    """A22: địa chỉ tự đặt trùng mã / địa chỉ của 01 dòng H18 KHÁC, kể cả link đã thu hồi → 409 (QĐ733)."""


def chuan_dia_chi(chu: str | None) -> str:
    """'Tỷ giá MYR_tuần!' → 'ty-gia-myr-tuan': bỏ dấu (đ → d), chữ thường, ký tự khác → '-', gộp '-', cắt 64."""
    t = unicodedata.normalize("NFD", str(chu or "")).replace("đ", "d").replace("Đ", "D")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return re.sub(r"-{2,}", "-", t)[:DIA_CHI_DAI].strip("-")


def _bay() -> float:
    return time.time()


def _duongdan(hang: dict) -> str:
    return "/s/" + (hang["duongdan_tuchon"] or hang["ma_lienket"])


def _doc_lx(luotxem_json) -> dict:
    try:
        lx = json.loads(luotxem_json or "{}")
    except (ValueError, TypeError):
        lx = {}
    return lx if isinstance(lx, dict) else {}


def _ngay(giay: float, thumuc=None) -> str:
    return muigio.ngay_cua(muigio.tu_so_giay(giay), thumuc)   # ngày theo múi đã chọn (②)


def _bay_ngay(lx: dict, thumuc=None) -> int:
    """"7 ngày: {nn}" (QĐ455 3c): tổng lượt của 07 ngày cuối tính tới hôm nay (theo múi đã chọn)."""
    ngay, bay = lx.get("ngay") if isinstance(lx.get("ngay"), dict) else {}, _bay()
    return sum(int(ngay.get(_ngay(bay - i * 86400, thumuc)) or 0) for i in range(7))


def _ten_cuoc(cn, hoithoai_id: str) -> str | None:
    r = cn.execute("SELECT tieude FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
    return " ".join(str((r[0] if r else "") or "").split())[:NHAN_TOI_DA] or None


def _ra(hang: dict, thumuc=None, tieude: str | None = None) -> dict:
    """`nhan` trống trong H18 = lấy tên cuộc HIỆN TẠI mỗi lần hiện (CDA phiếu 23 mục 24 NÊN, CPO SOAT-C6b-2-TL – như mã tham khảo)."""
    lx = _doc_lx(hang["luotxem_json"])
    return {"ma_lienket": hang["ma_lienket"], "nhan": hang["nhan"] or tieude, "duongdan": _duongdan(hang), "moc_tin_id": hang["moc_tin_id"],
            "hoithoai_id": hang["hoithoai_id"], "luotxem": int(lx.get("tong") or 0), "luotxem_7ngay": _bay_ngay(lx, thumuc),
            "khach": int(lx.get("khach") or 0), "tao_luc": hang["tao_luc"], "cap_nhat_luc": hang["cap_nhat_luc"]}


def _doc(cn, dk: str, ts: tuple) -> dict | None:
    r = cn.execute(f"SELECT {', '.join(_COT)} FROM chiase_lienket WHERE {dk}", ts).fetchone()
    return dict(zip(_COT, r)) if r else None


def _dia_chi_trung(cn, dia_chi: str, tru_id: str | None = None) -> bool:
    """QĐ733 (đính chính lại N-C6-3, CDA phiếu 23 mục 28): địa chỉ (chữ thường) trùng mã (so chữ thường) hoặc địa chỉ của MỌI dòng
    H18 KHÁC, kể cả link đã thu hồi (giữ chỗ – link mới cùng cuộc cũng không lấy lại); chỉ trả lại khi cuộc gốc xóa hẳn (xoa_han)."""
    return bool(cn.execute("SELECT 1 FROM chiase_lienket WHERE id IS NOT ? AND (lower(ma_lienket) = ? OR duongdan_tuchon = ?)"
                           " AND (? IS NULL OR substr(ma_lienket, 1, length(?) + 2) != '~' || ? || '~')",   # QĐ734: bỏ qua dòng giữ chỗ của chính link
                           (tru_id, dia_chi, dia_chi, tru_id, tru_id, tru_id)).fetchone())


def _ma_giu(id_link: str, dia_chi: str) -> str:
    """QĐ734 (CDA phiếu 23 mục 29 cách A): mã dòng giữ chỗ = "~" + id link + "~" + địa chỉ – "~" không thuộc bảng chữ
    `token_urlsafe` và không qua `chuan_dia_chi` → không trùng mã / địa chỉ thật, không mở được ở `/s/`."""
    return "~" + id_link + "~" + dia_chi


def _ma_trung(cn, ma: str) -> bool:
    """Mã mới không trùng mã (UNIQUE) và không trùng địa chỉ của MỌI dòng, kể cả link đã thu hồi (QĐ733)."""
    return bool(cn.execute("SELECT 1 FROM chiase_lienket WHERE ma_lienket = ? OR duongdan_tuchon = ?", (ma, ma.lower())).fetchone())


def tao(hoithoai_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """A19 (PD51): 01 cuộc 01 link đang sống. Đã có → dời mốc tới tin cuối, GIỮ mã; chưa có (hoặc link cũ đã thu hồi) → mã mới
    `secrets.token_urlsafe(18)`. Cả việc trong 01 giao dịch `BEGIN IMMEDIATE` của `_sua_cuoc` (N-C6-2: `hoithoai_id` không
    UNIQUE); cuộc người khác / ở mục Đã xóa → LookupError (404)."""
    def lam(cn, _h):
        r = cn.execute(f"SELECT id FROM tinnhan WHERE hoithoai_id = ? ORDER BY {_GIAY.format('luc')} DESC, rowid DESC LIMIT 1",
                       (hoithoai_id,)).fetchone()
        moc, luc = (r[0] if r else None), muigio.gio_luu()
        hang = _doc(cn, "hoithoai_id = ? AND thuhoi_luc IS NULL", (hoithoai_id,))
        if hang:
            cn.execute("UPDATE chiase_lienket SET moc_tin_id = ?, cap_nhat_luc = ? WHERE id = ?", (moc, luc, hang["id"]))
            return _ra({**hang, "moc_tin_id": moc, "cap_nhat_luc": luc}, thumuc, _ten_cuoc(cn, hoithoai_id))
        ma = secrets.token_urlsafe(18)
        while _ma_trung(cn, ma):
            ma = secrets.token_urlsafe(18)
        hang = dict(zip(_COT, (maso.tao(), hoithoai_id, ma, None, None, moc, None, nguoidung_id, luc, luc, None)))   # nhan trống = theo tên cuộc
        cn.execute(f"INSERT INTO chiase_lienket ({', '.join(_COT)}) VALUES ({', '.join('?' * len(_COT))})", tuple(hang.values()))
        return _ra(hang, thumuc, _ten_cuoc(cn, hoithoai_id))
    return trochuyen._sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc)


def danh_sach(nguoidung_id: str, thumuc=None) -> list[dict]:
    """A20: link đang sống của người dùng, mới nhất trước (link của cuộc ở mục Đã xóa vẫn liệt kê – chưa thu hồi, HC-04).
    QĐ732: thêm `trangthai_cuoc` ('dung' | 'luutru' | 'daxoa' – H07 có sẵn, 0 cột) để giao diện ghi nhãn cạnh tên link."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = [(dict(zip(_COT, r[:-2])), r[-2], r[-1]) for r in cn.execute(
            f"SELECT {', '.join('c.' + x for x in _COT)}, h.tieude, h.trangthai FROM chiase_lienket c LEFT JOIN hoithoai h ON h.id = c.hoithoai_id"
            f" WHERE c.nguoi_tao = ? AND c.thuhoi_luc IS NULL ORDER BY {_GIAY.format('c.tao_luc')} DESC, c.rowid DESC", (nguoidung_id,))]
    finally:
        cn.close()
    return [{**_ra(x, thumuc, " ".join(str(t or "").split())[:NHAN_TOI_DA] or None), "trangthai_cuoc": tt or "dung"} for x, t, tt in ds]


QR_IN = 10   # QĐ739: ảnh .png tải về – mỗi ô 10 px (đủ nét khi in)


def qr(ma: str, nguoidung_id: str, goc: str, thumuc=None, kieu: str = "svg") -> dict:
    """QĐ730 (CPO QD730-HOI-TL hướng A; CDA QD730-SOAT-KQ): mã QR của 01 link đang sống của chính người dùng, cuộc trong
    `TRANGTHAI_XEM` (Đã xóa → 404, QĐ729; Lưu trữ vẫn có). Nội dung = `goc` (`request.base_url`: https + tên miền đang mở, như
    `api._duong_ve`) + đường link = đúng link nút "Chép link". Chỉ đọc, chỉ trả `qr_svg`; không có → LookupError (404)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = _doc(cn, "ma_lienket = ? AND nguoi_tao = ? AND thuhoi_luc IS NULL", (ma, nguoidung_id))
        tt = hang and cn.execute("SELECT trangthai FROM hoithoai WHERE id = ?", (hang["hoithoai_id"],)).fetchone()
    finally:
        cn.close()
    if not tt or tt[0] not in TRANGTHAI_XEM:
        raise LookupError("khong_co")
    if kieu == "png":   # QĐ739: tệp .png tải về, tên ma-qr-<địa chỉ hoặc mã>.png (TẠM P15-18)
        return {"png": _png_qr(goc.rstrip("/") + _duongdan(hang)), "ten": "ma-qr-" + (hang["duongdan_tuchon"] or hang["ma_lienket"]) + ".png"}
    return {"qr_svg": _svg_qr(goc.rstrip("/") + _duongdan(hang))}


def _svg_qr(noi_dung: str) -> str:
    """segno có sẵn (requirements.txt), cùng thông số `totp.qr_svg`; `make_qr` – luôn QR thường, không ra Micro QR (CDA NÊN)."""
    import io
    import segno
    ra = io.BytesIO()
    segno.make_qr(noi_dung, error="m").save(ra, kind="svg", scale=5, border=2, dark="#1F2329", xmldecl=False)
    return ra.getvalue().decode()


def _png_qr(noi_dung: str) -> bytes:
    """QĐ739 (anh "Chọn B" HC-15): ảnh .png nền trắng, mỗi ô `QR_IN` px, cùng mã / màu như `_svg_qr`; segno có sẵn, 0 thư viện."""
    import io
    import segno
    ra = io.BytesIO()
    segno.make_qr(noi_dung, error="m").save(ra, kind="png", scale=QR_IN, border=2, dark="#1F2329", light="white")
    return ra.getvalue()


def _sua(ma: str, nguoidung_id: str, lam, thumuc=None):
    """01 giao dịch `BEGIN IMMEDIATE`: link đang sống của chính người dùng, không có → LookupError (404)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            hang = _doc(cn, "ma_lienket = ? AND nguoi_tao = ? AND thuhoi_luc IS NULL", (ma, nguoidung_id))
            if not hang:
                raise LookupError("khong_co")
            kq = lam(cn, hang)
            cn.execute("COMMIT")
            return kq
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def thuhoi(ma: str, nguoidung_id: str, thumuc=None) -> dict:
    """A21: ghi `thuhoi_luc` (không xóa dòng) → mọi đường đọc 404; tạo lại cùng cuộc sẽ ra mã mới. T6-05: sau COMMIT xóa thư mục
    tệp giữ cùng link (lỗi → vòng mỗi giờ `dong_bo_tep` xóa)."""
    id_link = []

    def lam(cn, hang):
        luc = muigio.gio_luu()
        cn.execute("UPDATE chiase_lienket SET thuhoi_luc = ?, cap_nhat_luc = ? WHERE id = ?", (luc, luc, hang["id"]))
        id_link.append(hang["id"])
        return {"thuhoi_luc": luc}
    kq = _sua(ma, nguoidung_id, lam, thumuc)
    xoa_tep_link(id_link[0], thumuc)
    return kq


def doi(ma: str, nguoidung_id: str, nhan: str | None = None, duongdan: str | None = None, thumuc=None) -> dict:
    """A22: tên link (gộp khoảng trắng, ≤ 120; trống = theo tên cuộc) + địa chỉ tự đặt chuẩn hóa `chuan_dia_chi` (chữ thường, số,
    gạch nối), 3–64 sau chuẩn hóa (trống = bỏ, chỉ còn mã). Trùng mã / địa chỉ của 01 dòng KHÁC, kể cả đã thu hồi → TrungDuongDan (409, QĐ733); đổi X → Y thì X giữ chỗ
    cho chính link (dòng H18 `_ma_giu`, QĐ734);
    địa chỉ cũ không mở được ở /s/ (404) nhưng vẫn giữ chỗ (QĐ734). Lỗi thì không đổi gì (N-C6-3 đính chính – CDA phiếu 23 mục 21)."""
    doi_nhan, doi_dc = nhan is not None, duongdan is not None   # QA KT-0110-C6A-01: gửi chuỗi TRỐNG = xóa (không bị bỏ qua như None)
    if doi_nhan:
        nhan = " ".join(nhan.split()) or None
        if nhan and len(nhan) > NHAN_TOI_DA:
            raise ValueError(CHU["nhan"])
    if doi_dc:
        tho, duongdan = duongdan.strip(), chuan_dia_chi(duongdan) or None
        if tho and not (duongdan and len(duongdan) >= DIA_CHI_NGAN and DIA_CHI.fullmatch(duongdan)):
            raise ValueError(CHU["dai"])

    def lam(cn, hang):
        if duongdan and _dia_chi_trung(cn, duongdan, hang["id"]):
            raise TrungDuongDan(CHU["trung"])
        moi = dict(hang)
        if doi_nhan:   # trống → lưu TRỐNG, lúc hiện lấy tên cuộc hiện tại (CDA mục 24 NÊN)
            moi["nhan"] = nhan
        if doi_dc:   # trống → bỏ địa chỉ, chỉ còn mã
            moi["duongdan_tuchon"] = duongdan
        moi["cap_nhat_luc"] = muigio.gio_luu()
        cu = hang["duongdan_tuchon"]
        if doi_dc and cu != moi["duongdan_tuchon"]:   # QĐ734: X → Y thì X giữ chỗ cho chính link; về lại X thì bỏ dòng giữ chỗ X
            if moi["duongdan_tuchon"]:
                cn.execute("DELETE FROM chiase_lienket WHERE ma_lienket = ?", (_ma_giu(hang["id"], moi["duongdan_tuchon"]),))
            if cu:
                cn.execute(f"INSERT OR IGNORE INTO chiase_lienket ({', '.join(_COT)}) VALUES ({', '.join('?' * len(_COT))})",
                           (maso.tao(), hang["hoithoai_id"], _ma_giu(hang["id"], cu), cu, None, None, None, hang["nguoi_tao"],
                            moi["cap_nhat_luc"], moi["cap_nhat_luc"], moi["cap_nhat_luc"]))
        cn.execute("UPDATE chiase_lienket SET nhan = ?, duongdan_tuchon = ?, cap_nhat_luc = ? WHERE id = ?",
                   (moi["nhan"], moi["duongdan_tuchon"], moi["cap_nhat_luc"], hang["id"]))
        return {"nhan": moi["nhan"] or _ten_cuoc(cn, hang["hoithoai_id"]), "duongdan": _duongdan(moi)}
    return _sua(ma, nguoidung_id, lam, thumuc)


# ---------------------------------------------------------------- trang công khai /s/{mã} (T6-02, PD52)
# 04 danh sách máy chặn → 403 (CDA phiếu 23 mục 21 (5), mục 22 N-C6a-2; CPO SOAT-C6a-TL "lấy ĐỦ" – QĐ439): so chuỗi con, chữ thường.
MAY_AI = ("gptbot", "chatgpt-user", "oai-searchbot", "claudebot", "claude-web", "claude-user", "claude-searchbot", "anthropic-ai",
          "google-extended", "googleother", "google-cloudvertexbot", "applebot-extended", "amazonbot", "novaact",
          "meta-externalagent", "meta-externalfetcher", "facebookbot", "bytespider", "tiktokspider", "perplexitybot",
          "perplexity-user", "mistralai-user", "cohere-ai", "cohere-training-data-crawler", "youbot", "duckassistbot", "ai2bot",
          "phindbot", "ccbot", "diffbot", "omgili", "webzio-extended", "timpibot", "imagesiftbot", "img2dataset", "pangubot",
          "kangaroo bot", "iaskspider", "icc-crawler", "velenpublicwebcrawler", "friendlycrawler", "brightbot", "scrapy",
          "firecrawlagent")   # máy AI, trợ lý AI đọc hộ, máy gom dữ liệu bán cho AI
MAY_TIM = ("googlebot", "google-inspectiontool", "storebot-google", "adsbot-google", "mediapartners-google", "bingbot",
           "bingpreview", "adidxbot", "msnbot", "slurp", "duckduckbot", "duckduckgo-favicons-bot", "yandexbot", "yandex.com/bots",
           "baiduspider", "applebot", "coccocbot", "seznambot", "sogou web spider", "360spider", "yeti/", "daumoa", "petalbot",
           "qwantbot", "mojeekbot", "exabot", "ia_archiver", "archive.org_bot")   # máy tìm kiếm, kho lưu trang
MAY_SEO = ("ahrefsbot", "ahrefssiteaudit", "semrushbot", "siteauditbot", "mj12bot", "dotbot", "blexbot", "dataforseobot",
           "serpstatbot", "barkrowler", "megaindex", "screaming frog", "rogerbot", "seokicks", "linkpadbot", "zoominfobot",
           "awariobot")   # công cụ SEO (lập kho liên kết công khai)
MAY_QUET = ("censysinspect", "zgrab", "expanse, a palo alto", "internetmeasurement", "netcraftsurveyagent", "l9explore",
            "l9tcpid", "shodan", "modatscanner")   # máy quét toàn mạng (ghi tiêu đề trang của mọi máy chủ)
MAY_CHAN = MAY_AI + MAY_TIM + MAY_SEO + MAY_QUET
_KHONG_DEM = re.compile(r"bot\b|bot/|crawl|spider|slurp|preview|facebookexternalhit|facebot|whatsapp|embedly|vkshare|pinterest|"
                        r"headless|lighthouse|pagespeed|curl/|wget|python-|httpx|go-http|okhttp|java/|libwww|scrapy|uptime|monitor",
                        re.I)   # không chặn, chỉ không đếm (xem trước liên kết, công cụ dòng lệnh); chuỗi trống cũng không đếm
CSP = ("sandbox allow-downloads; default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; "
       "frame-ancestors 'none'")   # 0 script, 0 tải gì từ ngoài (ảnh ngoài = điểm theo dõi người xem); T6-04 (CDA mục 26, CPO
#   QD731-PT-TL): + `allow-downloads` để nút "Tải về" chạy; KHÔNG allow-scripts / allow-popups (CPO T604-HOI-TL: "Xem" mở thẻ hiện tại)
ROBOTS = "noindex, nofollow, noarchive, nosnippet, noimageindex, noai, noimageai"


def la_may_chan(ua: str | None, signature_agent: str | None = None) -> bool:
    """Máy trong 04 danh sách, hoặc có tiêu đề `signature-agent` (trợ lý AI tự khai) → chặn."""
    if (signature_agent or "").strip():
        return True
    u = (ua or "").lower()
    return any(m in u for m in MAY_CHAN)


def tim_cong_khai(khoa: str, thumuc=None) -> dict | None:
    """Mã (đúng từng chữ) rồi tới địa chỉ tự đặt (không phân biệt hoa thường) → link ĐANG SỐNG của cuộc đang xem được
    (TRANGTHAI_XEM); không có → None (404)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = (_doc(cn, "ma_lienket = ? AND thuhoi_luc IS NULL", (khoa,))
                or _doc(cn, "duongdan_tuchon = ? AND thuhoi_luc IS NULL", (khoa.lower(),)))
        if not hang:
            return None
        h = cn.execute("SELECT tieude, trangthai FROM hoithoai WHERE id = ?", (hang["hoithoai_id"],)).fetchone()
        if not h or (h[1] or "dung") not in TRANGTHAI_XEM:
            return None
        return {**hang, "tieude": h[0]}
    finally:
        cn.close()


def _tin_toi_moc(hang: dict, thumuc=None) -> tuple[list[dict], str | None]:
    """N-C6-5: tin có (số giây của `luc`, rowid) ≤ của tin mốc; mốc mất (vd. tua lại) → 0 tin (không mở rộng ra cả cuộc).
    Chỉ tin hỏi / trả lời: bỏ tin hệ thống, thẻ (`phu.loai`), tin lỗi, phần `phu` (bước công cụ, nguồn) không vẽ."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        moc = cn.execute(f"SELECT {_GIAY.format('luc')}, rowid, luc FROM tinnhan WHERE id = ? AND hoithoai_id = ?",
                         (hang["moc_tin_id"], hang["hoithoai_id"])).fetchone() if hang["moc_tin_id"] else None
        if not moc:
            return [], None
        ds = cn.execute(f"SELECT vai, noidung, trangthai, phu_json, id, tep_json FROM tinnhan WHERE hoithoai_id = ? AND ({_GIAY.format('luc')} < ?"
                        f" OR ({_GIAY.format('luc')} = ? AND rowid <= ?)) ORDER BY {_GIAY.format('luc')}, rowid",
                        (hang["hoithoai_id"], moc[0], moc[0], moc[1])).fetchall()
    finally:
        cn.close()
    ra = []
    for vai, noidung, trangthai, phu_json, tin_id, tep_json in ds:
        if vai not in ("nguoi", "ai") or trangthai == "loi":
            continue
        try:
            phu = json.loads(phu_json) if phu_json else {}
        except ValueError:
            phu = {}
        if isinstance(phu, dict) and phu.get("loai"):
            continue
        chu = re.sub(r"<!--.*?(?:-->|\Z)", "", noidung or "", flags=re.S).strip()   # khối ẩn IGM360_… (và mọi chú thích HTML)
        try:   # T6-04: tệp AI tạo của tin (danh sách theo `tep_json` – số thứ tự 1..N trên trang = `_ds_tep`)
            tep = json.loads(tep_json) if vai == "ai" and tep_json else []
        except ValueError:
            tep = []
        tep = tep if isinstance(tep, list) else []
        if chu or tep:
            ra.append({"vai": vai, "chu": chu, "id": tin_id, "tep": tep})
    return ra, moc[2]


# ---- vẽ markdown gọn (0 HTML thô: thoát hết rồi mới tạo thẻ; liên kết chỉ http(s) / mailto; ảnh → liên kết chữ)
_AN_TOAN = re.compile(r"(?:https?:|mailto:)", re.I)


def _lien_ket(chu: str, url: str) -> str:
    url = html.unescape(url).strip()
    if not _AN_TOAN.match(url) or any(c in url for c in '"<>\x00') or re.search(r"\s", url):
        return chu
    return f'<a href="{html.escape(url, quote=True)}" rel="noopener noreferrer nofollow">{chu}</a>'


def _dong(s: str) -> str:
    phan = re.split(r"(`[^`\n]+`)", s.replace("\x00", ""))
    ra = []
    for i, p in enumerate(phan):
        if i % 2:
            ra.append("<code>" + html.escape(p[1:-1]) + "</code>")
            continue
        # QA KT-0110-C6A-02: mọi mẫu nội dòng có độ dài giới hạn VÀ không chứa ký tự mở của chính nó → mỗi điểm bắt đầu chỉ dò tới
        # dấu đóng gần nhất (≤ 300 / 2.048 ký tự) – thời gian tuyến tính theo độ dài, không tăng theo bình phương ("_a " lặp, "[a](" lặp)
        p = html.escape(p, quote=True)
        p = re.sub(r"!\[([^\[\]\n]{0,300})\]\(([^\[\]\s]{1,2048}?)\)", lambda m: _lien_ket(m.group(1) or m.group(2), m.group(2)), p)
        p = re.sub(r"\[([^\[\]\n]{1,300})\]\(([^\[\]\s]{1,2048}?)\)", lambda m: _lien_ket(m.group(1), m.group(2)), p)
        p = re.sub(r"\*\*([^*\n]{1,300})\*\*|__([^_\n]{1,300})__", lambda m: "<strong>" + (m.group(1) or m.group(2)) + "</strong>", p)
        p = re.sub(r"(?<![\w*])\*(?![\s*])([^*\n]{1,300})(?<!\s)\*(?![\w*])|(?<!\w)_(?![\s_])([^_\n]{1,300})(?<!\s)_(?!\w)",
                   lambda m: "<em>" + (m.group(1) or m.group(2)) + "</em>", p)
        p = re.sub(r"~~([^~\n]{1,300})~~", r"<del>\1</del>", p)
        ra.append(p)
    return "".join(ra)


def _la_dong_ke(dong: str) -> bool:
    """Dòng kẻ bảng (`|---|:--:|`): kiểm bằng tập ký tự – tuyến tính (CDA phiếu 23 mục 24 N-C6b-1: mẫu biểu thức cũ bậc 2)."""
    s = dong.strip()
    return bool(s) and "-" in s and set(s) <= set("|:- \t")


def _o_bang(dong: str) -> list[str]:
    return [o.strip() for o in dong.strip().strip("|").split("|")]


TRICH_TOI_DA = 8   # QA KT-0110-C6A-03: trích dẫn ">" lồng tối đa 08 tầng; sâu hơn gộp phẳng – không đệ quy theo độ sâu
_DAU_TRICH = re.compile(r"(?:\s*>)+\s?")


def md_html(chu: str, _tang: int = 0) -> str:
    dong, ra, i = chu.replace("\r\n", "\n").split("\n"), [], 0
    doan: list[str] = []

    def xong_doan():
        if doan:
            ra.append("<p>" + "<br>".join(_dong(x) for x in doan) + "</p>")
            doan.clear()
    while i < len(dong):
        d = dong[i]
        if d.strip().startswith("```"):
            xong_doan()
            j, ma = i + 1, []
            while j < len(dong) and not dong[j].strip().startswith("```"):
                ma.append(dong[j])
                j += 1
            ra.append("<pre><code>" + html.escape("\n".join(ma)) + "</code></pre>")
            i = j + 1
            continue
        if d.strip().startswith("|") and i + 1 < len(dong) and _la_dong_ke(dong[i + 1]):
            xong_doan()
            dau, than, j = _o_bang(d), [], i + 2
            while j < len(dong) and dong[j].strip().startswith("|"):
                than.append(_o_bang(dong[j]))
                j += 1
            ra.append("<table><thead><tr>" + "".join(f"<th>{_dong(o)}</th>" for o in dau) + "</tr></thead><tbody>"
                      + "".join("<tr>" + "".join(f"<td>{_dong(o)}</td>" for o in h) + "</tr>" for h in than) + "</tbody></table>")
            i = j
            continue
        m = re.match(r"(#{1,6})\s+(.*)", d)
        if m:
            xong_doan()
            cap = min(6, len(m.group(1)) + 2)
            ra.append(f"<h{cap}>{_dong(m.group(2).strip())}</h{cap}>")
            i += 1
            continue
        if re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", d):
            xong_doan()
            ra.append("<hr>")
            i += 1
            continue
        kieu = "ul" if re.match(r"\s*[-*+]\s+", d) else "ol" if re.match(r"\s*\d+[.)]\s+", d) else None
        if kieu:
            xong_doan()
            mau = r"\s*[-*+]\s+(.*)" if kieu == "ul" else r"\s*\d+[.)]\s+(.*)"
            muc = []
            while i < len(dong) and re.match(mau, dong[i]):
                muc.append("<li>" + _dong(re.match(mau, dong[i]).group(1)) + "</li>")
                i += 1
            ra.append(f"<{kieu}>" + "".join(muc) + f"</{kieu}>")
            continue
        if d.startswith(">"):
            xong_doan()
            trich = []
            while i < len(dong) and dong[i].startswith(">"):
                trich.append(dong[i][1:].lstrip())
                i += 1
            if _tang + 1 >= TRICH_TOI_DA:   # tầng cuối: bỏ mọi dấu ">" còn lại, hiện chữ phẳng (tuyến tính)
                phang = [_DAU_TRICH.sub("", x, count=1) if x.lstrip().startswith(">") else x for x in trich]
                ra.append("<blockquote><p>" + "<br>".join(_dong(x) for x in phang if x.strip()) + "</p></blockquote>")
            else:
                ra.append("<blockquote>" + md_html("\n".join(trich), _tang + 1) + "</blockquote>")
            continue
        if not d.strip():
            xong_doan()
        else:
            doan.append(d)
        i += 1
    xong_doan()
    return "".join(ra)


_LOGO = None


def _logo() -> str:
    global _LOGO
    if _LOGO is None:
        p = Path(__file__).resolve().parents[2] / "web" / "giaodien" / "logo" / "igm360_ngang.svg"
        try:
            s = p.read_text(encoding="utf-8")
            s = re.sub(r"<\?xml.*?\?>", "", s, flags=re.S)
            _LOGO = "" if re.search(r"<script|on\w+\s*=", s, re.I) else s.strip()
        except OSError:
            _LOGO = ""
    return _LOGO


_KIEU = """
:root{--nen:#f5f7fb;--the:#fff;--ke:#e3e6eb;--chu:#1f2329;--phu:#646a73;--hoi:#f2f3f5}
@media (prefers-color-scheme:dark){:root{--nen:#0b1020;--the:#1f2023;--ke:#34363b;--chu:#e8eaed;--phu:#a5a9b0;--hoi:#16171a}}
*{box-sizing:border-box}html,body{margin:0}body{background:var(--nen);color:var(--chu);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:24px 16px}
.the{max-width:760px;margin:0 auto;background:var(--the);border:1px solid var(--ke);border-radius:16px;overflow:hidden}
.dau{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 24px;border-bottom:1px solid var(--ke)}
.dau svg{height:24px;width:136px;flex:none}@media (prefers-color-scheme:dark){.dau svg [fill="#1F2329"]{fill:#e8eaed}}.dau span{font-size:13px;color:var(--phu);text-align:right}.dau b{font-weight:400;white-space:nowrap}
.than{padding:20px 24px 24px}h1{font-size:20px;line-height:1.35;margin:0}.moc{font-size:13px;color:var(--phu);margin:4px 0 20px}
.tin{margin:0 0 18px;overflow-wrap:anywhere}.tin p{margin:0 0 8px}.tin p:last-child{margin-bottom:0}
.hoi{display:flex;justify-content:flex-end}.hoi div{background:var(--hoi);border-radius:12px;padding:10px 14px;max-width:80%}
table{border-collapse:collapse;margin:8px 0;display:block;overflow-x:auto}th,td{border:1px solid var(--ke);padding:6px 10px;text-align:left}
pre{background:var(--hoi);border-radius:8px;padding:10px 12px;overflow-x:auto}code{font:13px/1.5 ui-monospace,Consolas,monospace}
blockquote{margin:8px 0;padding:0 0 0 12px;color:var(--phu)}a{color:#1456f0}@media (prefers-color-scheme:dark){a{color:#7ea2ff}}
h3,h4,h5,h6{margin:12px 0 6px;line-height:1.35}
:root{--vien:#858b94;--xanh:#1456f0;--dat:#258832}@media (prefers-color-scheme:dark){:root{--vien:#787e87;--xanh:#7ea2ff;--dat:#4cb860}}
.tep{display:flex;flex-direction:column;gap:8px;align-items:flex-start;margin:10px 0 0;max-width:100%}
.tep-chip{display:inline-flex;flex-wrap:wrap;align-items:center;gap:10px;border:1px solid var(--ke);border-radius:10px;padding:8px 10px 8px 12px;background:var(--the);font-size:13px;line-height:1.45;max-width:100%}
.tep-i{display:inline-flex;flex:none}.tep-i svg{display:block}
.tep-ten{min-width:0;display:flex;flex-direction:column;overflow-wrap:anywhere}.tep-ten b{color:var(--chu)}.tep-ten span{font-size:12px;color:var(--phu)}
.tep-nut{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border:1px solid var(--vien);border-radius:8px;background:var(--the);color:var(--chu)!important;font-size:13px;font-weight:600;text-decoration:none;white-space:nowrap}
@media (max-width:600px){.tep{align-items:stretch}.tep-chip{display:flex}.tep-ten{flex:1 1 calc(100% - 28px)}.tep-nut{height:44px;margin-left:28px}.tep-nut+.tep-nut{margin-left:0}}
"""   # thẻ tệp T6-04: KIEU_TEP bản vẽ 78 (CDO) nguyên văn


def _khung(tieu: str, than: str) -> str:
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><meta name="referrer" content="no-referrer">'
            f"<title>{html.escape(tieu)}</title><style>{_KIEU}</style></head><body><main class=\"the\">"
            f'<div class="dau">{_logo()}<span><b>{html.escape(CHU["chiase"])} ·</b> <b>{html.escape(CHU["chidoc"])}</b></span></div>'
            f'<div class="than">{than}</div></main></body></html>')


# ---- T6-04 (QĐ731): tệp AI tạo trên trang công khai – xem + tải, KHÔNG sửa · T6-05 (QĐ737): bản giữ cùng link
THU_MUC_TEP = "chiase_tep"   # <dữ liệu>/chiase_tep/<id link>/<mã tin>_<số> (700 / 600) – NGOÀI tam_luot (CDA phiếu 23 mục 30)
CHU_TEP = {"xem": "Xem", "tai": "Tải về", "loai_web": "Trang web", "phu": "{loại} · {dung lượng}",   # X01, R09 – TAM P19-CHU (QĐ648)
           "nhan_xem": "Xem {tên}"}   # TAM P15-15 – chờ anh chốt (QĐ648); "Xem" mở thẻ hiện tại (CPO T604-HOI-TL)
DUOI_WEB = (".html", ".htm", ".svg")   # như XT_DUOI giao diện: có nút "Xem"


def thumuc_tep(id_link: str, thumuc=None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / THU_MUC_TEP / id_link


def _ds_tep(ds: list[dict]) -> list[tuple[str, int, dict]]:
    """Số thứ tự 1..N (k − 1 = chỉ số) = các tệp `tep_json` của ĐÚNG những tin AI `_tin_toi_moc` vẽ (01 nguồn, CDA mục 26)."""
    return [(x["id"], i, t) for x in ds if x["vai"] == "ai" for i, t in enumerate(x.get("tep") or [])]


def tep_cong_khai(khoa: str, k: str, xem: bool = False, thumuc=None) -> dict:
    """`/s/{khoa}/tep|xem/{k}`: link đang sống + cuộc trong TRANGTHAI_XEM (`tim_cong_khai`) → tệp số `k` (chỉ chữ số, 1..N);
    không có → `trochuyen.LoiDuyet(404)`. Đọc bản giữ cùng link trước, rồi thư mục lượt (T6-05)."""
    hang = tim_cong_khai(khoa, thumuc)
    ds = _ds_tep(_tin_toi_moc(hang, thumuc)[0]) if hang else []
    if not ds or not re.fullmatch(r"[1-9][0-9]{0,8}", k) or int(k) > len(ds):   # QA KT-0110-C56-01: chỉ chữ số ASCII ("²" → 404, không 500)
        raise trochuyen.LoiDuyet(404, "khong_co")
    tin, so, _ = ds[int(k) - 1]
    return trochuyen.tep_tin(tin, so, thumuc, xem, ban_giu=thumuc_tep(hang["id"], thumuc) / f"{tin}_{so}")


def _chep_mot(nguon: Path, dich: Path) -> None:
    """Ghi tệp tạm cạnh đích rồi `os.replace` (02 lần chép cùng lúc vẫn đúng); quyền 600."""
    tam = dich.with_name("." + dich.name + "." + secrets.token_hex(4) + ".tam")   # N-Q741-1: "." đầu → sao lưu bỏ tệp chép dở
    try:
        shutil.copyfile(nguon, tam)
        os.chmod(tam, 0o600)
        os.replace(tam, dich)
    finally:
        if tam.exists():
            tam.unlink()


def chep_tep(ma_lienket: str, thumuc=None) -> int:
    """T6-05 (CDA mục 30): chép tệp của tin ≤ mốc còn trong thư mục lượt vào `chiase_tep/<id link>/` (chỉ tệp chưa có). Gọi sau
    COMMIT của A19 (ngoài khóa) và ở vòng mỗi giờ. Nguồn qua `trochuyen.tep_tin` (`_tep_trong`: chặn `..`, liên kết mềm). Lỗi
    chép → ném (A19 ghi nhật ký, vòng giờ chép bù). Trả số tệp đã chép."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = _doc(cn, "ma_lienket = ? AND thuhoi_luc IS NULL", (ma_lienket,))
    finally:
        cn.close()
    if not hang:
        return 0
    d, so = thumuc_tep(hang["id"], thumuc), 0
    for tin, i, _ in _ds_tep(_tin_toi_moc(hang, thumuc)[0]):
        dich = d / f"{tin}_{i}"
        if dich.exists():
            continue
        try:
            nguon = trochuyen.tep_tin(tin, i, thumuc)["duong"]
        except trochuyen.LoiDuyet:
            continue   # tên sai / liên kết mềm / đã dọn: không chép
        d.mkdir(mode=0o700, parents=True, exist_ok=True)
        _chep_mot(nguon, dich)
        so += 1
    return so


def xoa_tep_link(id_link: str, thumuc=None, nem: bool = False) -> None:
    d = thumuc_tep(id_link, thumuc)
    if d.is_dir():
        shutil.rmtree(d, ignore_errors=not nem)


def _link_song(id_link: str, thumuc=None) -> bool:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return cn.execute("SELECT 1 FROM chiase_lienket WHERE id = ? AND thuhoi_luc IS NULL", (id_link,)).fetchone() is not None
    finally:
        cn.close()


def dong_bo_tep(thumuc=None) -> dict:
    """Vòng mỗi giờ (TRƯỚC `don_tam_luot`): chép bù cho mọi link đang sống; xóa thư mục của link đã thu hồi / không còn dòng."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        song = {r[0]: r[1] for r in cn.execute("SELECT id, ma_lienket FROM chiase_lienket WHERE thuhoi_luc IS NULL")}
    finally:
        cn.close()
    kq = {"chep": 0, "xoa": 0, "loi": 0}
    for ma in song.values():
        try:
            kq["chep"] += chep_tep(ma, thumuc)
        except Exception:  # noqa: BLE001 – 01 link lỗi không làm bỏ link khác
            kq["loi"] += 1
            logging.getLogger(__name__).warning("chép bù tệp link chia sẻ lỗi", exc_info=True)
    goc = (thumuc or ketnoi.thumuc_dulieu()) / THU_MUC_TEP
    for d in (goc.iterdir() if goc.is_dir() else []):
        if d.is_dir() and not d.is_symlink() and d.name not in song and not _link_song(d.name, thumuc):
            shutil.rmtree(d, ignore_errors=True)   # CDA N-T605-1: đọc lại dòng H18 ngay trước khi xóa (link tạo giữa chừng vòng)
            kq["xoa"] += 1
    return kq


_ICON: dict = {}


def _ico(ten: str, mau: str, co: int) -> str:
    """Icon Lucide có sẵn trong giao diện (`icon.js`, ISC) – đọc 01 lần, đặt màu / cỡ (bản vẽ 78, CDO)."""
    if not _ICON:
        js = (Path(__file__).resolve().parents[2] / "web" / "giaodien" / "icon.js").read_text(encoding="utf-8")
        for t in ("globe", "file-spreadsheet", "file-text", "eye", "download"):
            m = re.search(r'"' + re.escape(t) + r'": ("(?:[^"\\]|\\.)*")', js)
            _ICON[t] = json.loads(m.group(1)) if m else ""
    s = re.sub(r' (?:style|class)="[^"]*"', "", _ICON.get(ten, ""))
    s = re.sub(r'width="\d+"', f'width="{co}"', s, count=1)
    s = re.sub(r'height="\d+"', f'height="{co}"', s, count=1)
    return f'<span class="tep-i" style="color:{mau}">{s}</span>'


def _co_chu(n: int) -> str:   # như xdCo giao diện: KB làm tròn (≥ 1), MB 01 số lẻ, dấu phẩy, bỏ số 0 thừa (QĐ312)
    if n < 1048576:
        return f"{max(1, round(n / 1024)):,}".replace(",", ".") + " KB"
    mb = round(n / 104857.6) / 10
    return (str(int(mb)) if mb == int(mb) else str(mb).replace(".", ",")) + " MB"


def _the_tep(duong: str, ds: list[tuple[str, int, dict]], so_dau: int, giu: Path, thumuc=None) -> str:
    """Thẻ tệp bản vẽ 78 (CDO, TẠM): icon theo loại · tên · "{loại} · {dung lượng}" · Xem (trang web ≤ 5 MB) · Tải về; đã dọn →
    câu R10, 0 nút; 0 nút sửa (QĐ731). Liên kết = đường link + số thứ tự, mở ở thẻ hiện tại (không target)."""
    ra = []
    for j, (tin, so, t) in enumerate(ds):
        k = so_dau + j
        ten = re.split(r"[\\/]", str(t.get("ten") or ""))[-1]
        duoi = Path(ten).suffix.lower()
        try:
            tt = trochuyen.tep_tin(tin, so, thumuc, ban_giu=giu / f"{tin}_{so}")
            don, co = False, tt["co"]
        except trochuyen.LoiDuyet as e:
            if e.ma != "da_don":
                continue
            don, co = True, 0
        web, bang = duoi in DUOI_WEB, duoi in (".csv", ".tsv", ".xls", ".xlsx")
        ic = _ico("globe", "var(--xanh)", 18) if web else _ico("file-spreadsheet", "var(--dat)", 18) if bang else _ico("file-text", "var(--phu)", 18)
        lon = web and co > trochuyen.TRAN_XEM
        loai = CHU_TEP["loai_web"] if web else duoi[1:].upper()
        phu = (trochuyen.CHU_TEP_DA_DON if don else trochuyen.CHU_TEP_QUA_LON.replace("{n}", f"{co / 1048576:.1f}".rstrip("0").rstrip(".").replace(".", ","))
               if lon else CHU_TEP["phu"].replace("{loại}", loai).replace("{dung lượng}", _co_chu(co)) if loai else _co_chu(co))
        nut = ""
        if not don:
            if web and not lon:
                nhan = html.escape(CHU_TEP["nhan_xem"].replace("{tên}", ten))
                nut += (f'<a class="tep-nut" href="{html.escape(duong)}/xem/{k}" aria-label="{nhan}" title="{nhan}">'
                        f'{_ico("eye", "var(--chu)", 16)}{html.escape(CHU_TEP["xem"])}</a>')
            nut += f'<a class="tep-nut" href="{html.escape(duong)}/tep/{k}" download>{_ico("download", "var(--chu)", 16)}{html.escape(CHU_TEP["tai"])}</a>'
        ra.append(f'<div class="tep-chip">{ic}<span class="tep-ten"><b>{html.escape(ten)}</b><span>{html.escape(phu)}</span></span>{nut}</div>')
    return '<div class="tep">' + "".join(ra) + "</div>" if ra else ""


def trang(hang: dict, thumuc=None) -> str:
    ds, luc = _tin_toi_moc(hang, thumuc)
    tieu = hang.get("nhan") or hang.get("tieude") or ""
    moc = ""
    if luc:
        try:
            t = muigio.gio_hien(luc, thumuc)   # ③ giờ hiện theo múi đã chọn
            moc = CHU["moc"].replace("{giờ · ngày}", t.strftime("%H:%M · %d/%m/%Y"))
        except (ValueError, TypeError):
            moc = ""
    duong, giu, k, tin = _duongdan(hang), thumuc_tep(hang["id"], thumuc), 1, ""
    for x in ds:
        if x["vai"] == "nguoi":
            tin += f'<div class="tin hoi"><div>{md_html(x["chu"])}</div></div>'
            continue
        tep = _ds_tep([x])
        tin += f'<div class="tin">{md_html(x["chu"]) if x["chu"] else ""}{_the_tep(duong, tep, k, giu, thumuc) if tep else ""}</div>'
        k += len(tep)
    return _khung(tieu, f"<h1>{html.escape(tieu)}</h1>" + (f'<div class="moc">{html.escape(moc)}</div>' if moc else "") + tin)


def trang_khong_co() -> str:
    return _khung(CHU["khong_ton_tai"], f"<h1>{html.escape(CHU['khong_ton_tai'])}</h1>"
                                        f'<div class="moc">{html.escape(CHU["khong_ton_tai_2"])}</div>')


# ---- đếm lượt xem (N-C6-4): HMAC(muối, IP | trình duyệt) – muối = HKDF khóa chủ nhãn riêng; 0 IP gốc trong H18
_MUOI: dict = {}   # CDA mục 22 NÊN: giữ muối trong bộ nhớ (01 lần suy / thư mục dữ liệu), không đọc khóa chủ mỗi lượt xem


def _muoi(thumuc=None) -> bytes:
    from maychu.hethong.kekhoa import khoachu
    duong = str(khoachu.duong(thumuc))
    if duong not in _MUOI:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        goc = base64.urlsafe_b64decode(khoachu.lay(thumuc))
        _MUOI[duong] = HKDF(hashes.SHA256(), 32, None, b"igm360-chiase-luotxem-v1").derive(goc)
    return _MUOI[duong]


def _la_nguoi_tao(hang: dict, ma_phien: str | None) -> bool:
    """Người tạo mở link của mình (phiên đăng nhập hợp lệ) → không tính lượt xem."""
    if not ma_phien:
        return False
    from maychu.hethong.taikhoan import phien
    p = phien.tim(ma_phien)
    return bool(p and p.get("nguoidung_id") == hang["nguoi_tao"])


def dem_xem(hang: dict, ip: str, ua: str | None, ma_phien: str | None = None, thumuc=None) -> None:
    """Ghi bằng GET (ngoại lệ ghi ở `maychu/web/AGENTS.md` mục 3 – F09); bỏ máy, người tạo đang đăng nhập (tải trước bỏ ở đường gọi).
    N-C6-4 đính chính (CDA phiếu 23 mục 21): `luotxem_json` = {tong, khach, cuoi, ngay: {YYYY-MM-DD: n} ≤ 60 ngày, gan_day: {băm 16
    ký tự: giây} ≤ 500 mục}. Cùng băm trong 30 phút = cùng 01 lượt (mốc băm dời theo lần xem mới nhất); băm mới → +01 khách; quá 500
    băm thì bỏ băm cũ nhất. 0 IP gốc, 0 chuỗi trình duyệt."""
    if not ua or _KHONG_DEM.search(ua) or _la_nguoi_tao(hang, ma_phien):
        return
    khoa = hmac.new(_muoi(thumuc), f"{ip}|{ua}".encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    bay = _bay()
    hom_nay, cat = _ngay(bay, thumuc), _ngay(bay - GIU_NGAY * 86400, thumuc)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            r = cn.execute("SELECT luotxem_json FROM chiase_lienket WHERE id = ? AND thuhoi_luc IS NULL", (hang["id"],)).fetchone()
            if not r:
                cn.execute("ROLLBACK")
                return
            lx = _doc_lx(r[0])
            gan = {k: v for k, v in (lx.get("gan_day") or {}).items() if isinstance(v, (int, float))} if isinstance(lx.get("gan_day"), dict) else {}
            ngay = {k: int(v) for k, v in (lx.get("ngay") or {}).items() if isinstance(v, int) and k >= cat} if isinstance(lx.get("ngay"), dict) else {}
            moi = {"tong": int(lx.get("tong") or 0), "khach": int(lx.get("khach") or 0), "cuoi": lx.get("cuoi"), "ngay": ngay, "gan_day": gan}
            truoc = gan.get(khoa)
            gan[khoa] = int(bay)
            if truoc is None or bay - truoc >= KHUNG_XEM:
                if truoc is None:
                    moi["khach"] += 1
                moi["tong"] += 1
                moi["cuoi"] = muigio.tu_so_giay(bay)
                ngay[hom_nay] = ngay.get(hom_nay, 0) + 1
            if len(gan) > GAN_DAY_TOI_DA:
                moi["gan_day"] = dict(sorted(gan.items(), key=lambda x: x[1])[-GAN_DAY_TOI_DA:])
            cn.execute("UPDATE chiase_lienket SET luotxem_json = ? WHERE id = ?",
                       (json.dumps(moi, separators=(",", ":"), ensure_ascii=False), hang["id"]))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
