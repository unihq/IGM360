"""0.11.0 P13 T3-07 – lọc câu hỏi bằng quy tắc ở máy chủ, 0 lượt AI (QĐ560 (2), (3); QĐ563; PD43, PD44).

- `can_tra_web(cau)` (PD43, QĐ563 phương án A′): câu cần tra web → GỬI 02 công cụ web (WebSearch, WebFetch). Thứ tự xét:
  gõ "tra web" → gửi (QĐ563, QĐ568); khớp mẫu CHẶN (`CHAN`: đường dẫn, dữ liệu sống, nguồn ngoài, tệp, việc làm hộ, câu
  nối…) → gửi; khớp mẫu CHO (`CHO`: chào, giải thích, viết, dịch / tóm tắt, tính toán) → không gửi; còn lại (không chắc,
  câu trống) → GỬI. Chỉ sai theo hướng tốn thêm token, không bao giờ trả lời thiếu tra cứu.
- `cau_don_gian(cau)` (PD44): CẢ câu chỉ là lời chào / cảm ơn (kèm từ xưng hô, từ đệm), ≤ 60 ký tự → mức suy nghĩ thấp.
  Luật chặt có chủ ý: "chào em, doanh thu hôm nay?", "ok làm đi" không phải câu đơn giản.
Mẫu chạy trên chữ đã bỏ dấu, chữ thường (`bo_dau`). Nơi gọi: `congai.goi` (cờ công cụ web, mức suy nghĩ của lượt trò chuyện),
xét CÂU HỎI MỚI (`cau_kn`), không xét lịch sử ghép trong câu.
"""
# Phần lấy từ mã nguồn bên thứ ba (bộ mẫu tiếng Việt CHẶN / CHO, cách bỏ dấu có đổi "đ", luật câu chào / cảm ơn – chép mẫu rồi sửa thành mã IGM360: tên tiếng Việt, bỏ các mẫu không dùng cho tra web; giấy phép MIT, ghi ở tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/lexicon/vi.py (DENY, ALLOW), server/fast_path_runtime.py (_norm, is_small_talk, FastIntentClassifier.classify) commit ac82eeb
import re
import unicodedata

CAU_CHAO_TOIDA = 60
LENH_TRA_WEB = "tra web"   # QĐ568: lệnh bắt buộc người dùng gõ

# Từ xưng hô viết "an[h]" (cùng nghĩa trong mẫu dò) để chuỗi trong mã không có chữ xưng hô trần (bài ban079
# test_y38 KiemXungHo, QĐ221).
# Mẫu CHẶN: câu cần nguồn ngoài chính câu (dữ liệu sống, đường dẫn, tệp, việc làm hộ, câu nối lượt trước) → gửi công cụ web.
CHAN = (
    ("tep", re.compile(
        r"\b(tep|file|attachment|attached|dinh kem|hinh an[h]|an[h] nay|tai lieu|"
        r"uploaded|the document i|i uploaded)\b")),
    ("duong_dan", re.compile(r"(https?://|www\.)")),
    ("du_lieu_song", re.compile(
        r"\b(hom nay|hom qua|bay gio|hien tai|moi nhat|thoi tiet|tin tuc|ty gia|gia vang|"
        r"gia co phieu|lich hom|thang nay|tuan nay|quy nay|thang truoc|tuan truoc|"
        r"doanh thu|don hang|email moi|email cua|hop thu|check email|"
        r"current|latest|today|yesterday|now|this week|this month|last week|last month|"
        r"weather|news|stock price|exchange rate|revenue|my email|my inbox)\b")),
    ("nguon_ngoai", re.compile(
        r"\b(web|internet|google|drive|gmail|calendar|github|repository|repo|database|"
        r"api|mcp|tool|vault|obsidian|slack|notion|airtable|facebook|tiktok|zalo|telegram)\b")),
    ("du_lieu_rieng", re.compile(
        r"\b(workflows?|quy trinh|skills?|agent|plugin|kanban|"
        r"bo nao|second brain|brain|wiki|"
        r"du an|du lieu|so lieu|co so du lieu)\b"
        r"|\b(trong|tu|cua)\s+ghi chu\b|\bghi chu\s+(cua|trong)\b")),
    ("lam_ho", re.compile(
        r"\b(gui email|gui tin|xoa|delete|remove|tao lich|dat lich|nhac toi|upload|"
        r"publish|dang bai|dang len|cap nhat file|sua file|luu vao|write to|send email|"
        r"create event|post to|schedule)\b")),
    ("luot_truoc", re.compile(
        r"\b(truoc day|lan truoc|vua roi|luc nay|an[h] da|chung ta da|nho khong|memory|"
        r"cuoc tro chuyen|tin nhan truoc|doan chat|(nhung gi|cai) (an[h]|em|ban) (noi|viet)|"
        r"(em|an[h]|ban) vua (noi|viet)|viet tiep|previously|earlier|last time|we discussed|"
        r"do you remember|my last message|this conversation|cai nay|do nay|no)\b")),
    ("tim_ho", re.compile(
        r"\b(hay lam giup|thuc hien|kiem tra giup|tim giup|doc giup|mo giup|"
        r"execute|run|check my|look up|search for|fetch|open my)\b")),
    ("cau_noi", re.compile(
        r"^(u|uh|um|uhm|ukm|uk|ok|oke|okie|okay|vang|vay|the|roi|tiep)\s*[,.!:;]"
        r"|^(u|uh|ok|oke|okay|vay|the|roi)\s+(thi\s+)?"
        r"(viet|lam|tao|dich|tom tat|chay|sua|tiep|di)\b"
        r"|\b(tiep tuc|lam tiep|viet tiep|lam luon|tiep di|lam di|viet di)\b"
        r"|\b(viet|lam|tao|chay|dich|tom tat|sua|tiep)\b[^.!?]{0,20}\bdi\s*$")),
)

# Mẫu CHO: câu tự đủ ý (không khớp mẫu CHẶN nào) → không gửi công cụ web.
CHO = (
    ("chao", re.compile(r"^(xin chao|chao|hello|hi|cam on|thank you)\b")),
    ("giai_thich", re.compile(
        r"\b(la gi|giai thich|tai sao|vi sao|khai niem|phan biet|what is|explain|why|difference)\b")),
    ("viet", re.compile(
        r"\b(viet|viet lai|dat ten|tieu de|y tuong|brainstorm|rewrite|draft|headline|ideas|outline)\b")),
    ("doi_chu", re.compile(r"\b(dich|tom tat|rut gon|translate|summarize|shorten)\b")),
    ("tinh", re.compile(
        r"\b(tinh|giai bai|phan tich logic|compare|calculate|solve|pros and cons|uu nhuoc diem)\b")),
)

_CHAO = r"xin chao|chao|hello|helo|hi|hey|alo|good morning|good afternoon|good evening"
_CAMON = r"cam on|thanks|thank you|thank u|thank|thx|tks|many thanks"
_DEM = (r"em|an[h]|chi|ban|minh|a|nhe|nha|nhieu|lam|oi|ha|ca nha|rat|very much|so much|"
        r"buoi sang|buoi chieu|buoi toi")
_CHAO_CA_CAU = re.compile(rf"^(?:(?:{_CHAO}|{_CAMON}|{_DEM})\b\s*)+$")
_CHAO_LOI = re.compile(rf"\b(?:{_CHAO}|{_CAMON})\b")


def bo_dau(chu: str | None) -> str:
    """Chữ thường, bỏ dấu, gộp khoảng trắng. "đ" / "Đ" đổi tay thành "d" (phân rã NFKD không tách được chữ này)."""
    c = str(chu or "").replace("đ", "d").replace("Đ", "D")
    c = unicodedata.normalize("NFKD", c.casefold())
    return " ".join("".join(x for x in c if not unicodedata.combining(x)).split())


def phan_loai(cau: str | None) -> tuple[bool, str]:
    """(gửi công cụ web, nhóm khớp): 'lenh' | tên mẫu CHẶN → True; tên mẫu CHO → False; 'khong_chac' / 'trong' → True."""
    c = bo_dau(cau)
    if not c:
        return True, "trong"
    if LENH_TRA_WEB in c:
        return True, "lenh"
    for ten, mau in CHAN:
        if mau.search(c):
            return True, ten
    for ten, mau in CHO:
        if mau.search(c):
            return False, ten
    return True, "khong_chac"


def can_tra_web(cau: str | None) -> bool:
    return phan_loai(cau)[0]


def cau_don_gian(cau: str | None) -> bool:
    goc = str(cau or "").strip()
    if not goc or len(goc) > CAU_CHAO_TOIDA:
        return False
    tu = " ".join(re.sub(r"[^a-z0-9\s]", " ", bo_dau(goc)).split())
    return bool(tu) and bool(_CHAO_CA_CAU.match(tu)) and bool(_CHAO_LOI.search(tu))
