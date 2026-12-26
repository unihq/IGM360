"""0.11.0 P13 cụm ③a – lịch sử trò chuyện gửi AI, tóm phần cũ, kiểm số (T3-01, T3-02, T3-03; QĐ724, QĐ725 phương án A).

- `doc_goi` đọc H07 / H08 thành 01 gói dữ liệu thuần {tin[{id, vai, noidung, luot}], tomtat, den_tin_id, nen}; `trochuyen`
  thêm `hoi` (câu hỏi mới), `n_ts` (Thông số N). `congai` KHÔNG đọc H07 / H08 – chỉ gọi `dung_lichsu` ngay trước MỖI lần
  thử 01 nguồn (CDA PTD-23 mục 10 (4)): N, trần an toàn, có công cụ hay không chỉ biết sau khi chọn nguồn.
- `dung_lichsu` (hàm thuần): đường nén = cờ toàn hệ thống BẬT + cuộc bật nén + nguồn có công cụ mở lại gốc + phần chưa nén
  ≤ 2N + vừa trần → N14 + bản tóm + N15 + nguyên văn sau mốc (06 lượt gần nhất luôn nguyên văn). Còn lại → trần an toàn
  40% cửa sổ: bỏ TRỌN lượt cũ nhất, câu N18 đầu khối; không bỏ tin nào thì chữ giống hệt khuôn cũ. Không cắt giữa tin.
- `tom` (việc nền sau lượt khi phần chưa nén > N; đồng bộ trước lượt khi > 2N): gộp bản tóm cũ + ĐỦ đoạn mới, khuôn 06
  mục ≤ 6.000 ký tự (vượt → gộp lại 01 lần, vẫn vượt → bỏ), `kiem_ban_tom` rồi ghi H07 `tomtat` + `tomtat_den_tin_id`
  01 giao dịch kèm điều kiện mốc cũ chưa đổi; hết hạn mức → hoãn; 01 việc tóm / cuộc.
- ③b T3-04: tệp gốc `<thư mục lượt>/_lichsu/hoithoai.md` (`ghi_tep_goc`) + câu dặn N16 / N17 đầu khối bản tóm. T3-05:
  công cụ Codex app-server `igm360_doc_lichsu` (`khai_doc_lichsu`, `doc_lichsu` – đọc gói lượt của chính cuộc); L-C3a-1:
  trần (lịch sử + câu hỏi) trừ phần nguồn đang thử chèn thật (`tran_cau`, sàn 24.000).
- `NEN_BAT = False`: cờ toàn hệ thống, không hiện ở Cài đặt, TẮT tới khi Đ6 đạt (QĐ725 (4); CPO CUM3-BOSUNG). TẮT → 0 lượt
  tóm, lịch sử theo trần an toàn + N18 khi bỏ lượt.
"""
# Phần lấy từ mã nguồn bên thứ ba (khung mồi lịch sử giữ phần gần nhất + không cắt bản tóm, luồng tóm gộp bản tóm cũ + đoạn mới, tóm nền sau lượt / đồng bộ khi phần chưa nén quá dài – viết lại, không chép nguyên văn; giấy phép MIT, ghi ở tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/compaction.py commit ac82eeb
import json
import logging
import re
import threading

from maychu.dulieu import ketnoi

log = logging.getLogger("igm360.lichsu")

NEN_BAT = False        # cờ toàn hệ thống (QĐ725 (4)): TẮT tới khi Đ6 đạt + anh duyệt lúc đóng bản
GIU_TIN = 12           # 06 lượt gần nhất nguyên văn (chốt chặn (1), PTD-23 mục 3)
TOM_TOIDA = 6000       # trần bản tóm (ký tự)
CHITIET_TOIDA = 2000   # trần mục "Chi tiết giữ nguyên văn" máy chủ nối (CDA PTD-23 mục 3 (2))
N_MACDINH = 50_000     # Thông số `trochuyen_ngansach_lichsu` (ẩn khỏi màn – CPO C3a-TL (3))
TEN_THONGSO = "trochuyen_ngansach_lichsu"
CUA_SO_THIEU = 258_400   # = danhmuc_mohinh.CUA_SO_THIEU: mức thận trọng khi chưa biết nguồn (Codex 272K × 95%)
VIEC_TOM = "viecnen_chung"
DOC_LICHSU_TOIDA = 20_000   # T3-05: chữ trả 01 lần gọi `igm360_doc_lichsu` (CTO đặt – QĐ723; cùng mức 20.000 cách (5), (6))
SAN_TRAN = 24_000           # L-C3a-1 (CPO L-C3a-1-TL; CDA PTD-23 mục 12 (5)): sàn trần lịch sử + câu hỏi = mức 0.10.1

DAU_LICHSU = "Các lượt trước của cuộc trò chuyện:"   # đầu khối cũ (e6fd38d `trochuyen.py` 308) – cuộc chưa tóm giữ nguyên
# Chữ gửi AI: CDO Danhsach_Chu_Tam_0110.md mục 1i-2 cột A, chép nguyên văn ("<br>" = xuống dòng). N12, N13 (tệp gốc), N16,
# N17 (câu dặn mở gốc) thuộc T3-04; N13 là nhãn lượt của tệp gốc và của đoạn gửi tóm (N35 ghi chú). `{số}` trong N34 là
# chữ cho AI, không phải chỗ máy chủ điền – máy chủ chỉ thay `{toida}` (`replace`, không `format`).
CHU = {
    "N12": "Nguyên văn cuộc trò chuyện – lượt 1–{cuoi}. Tệp chỉ để đọc.",   # N12 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N13": "Lượt {so}",   # N13 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N14": "Bản tóm lượt 1–{n} của cuộc này:",   # N14 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N15": "Nguyên văn lượt {m}–{cuoi}:",   # N15 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N16": ("Lượt 1–{n} đã tóm ở bản tóm bên dưới. Nguyên văn đủ mọi lượt ở tệp {tep} trong thư mục làm việc. Câu hỏi cần"
            " chi tiết không có trong bản tóm (số liệu, câu chữ đã thống nhất, tên tệp, mã) thì mở tệp bằng công cụ Read,"
            " đọc đúng lượt cần – không đoán."),   # N16 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N17": ("Lượt 1–{n} đã tóm ở bản tóm bên dưới. Câu hỏi cần chi tiết không có trong bản tóm (số liệu, câu chữ đã thống"
            " nhất, tên tệp, mã) thì gọi công cụ igm360_doc_lichsu để đọc nguyên văn đúng lượt cần – không"
            " đoán."),   # N17 – TAM P13-CHU – chờ anh chốt (QĐ648)
    # T3-05 công cụ Codex app-server `igm360_doc_lichsu` (N19–N22, N31, N33); N31 vế 02 = cột B (chữ dự phòng khi không
    # lấy được số lượt – ghi chú CDO)
    "N19": "igm360_doc_lichsu",   # N19 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N20": ("Đọc nguyên văn các lượt cũ của chính cuộc trò chuyện này. Chỉ gọi khi câu hỏi cần chi tiết không có trong bản"
            " tóm hay các lượt gần nhất (số liệu, câu chữ đã thống nhất, tên tệp, mã). Truyền tu_luot, den_luot = số lượt"
            " ghi trong bản tóm. Mỗi lần đọc tối đa {toida} ký tự; khoảng dài hơn thì chia ra gọi tiếp. 01 lượt dài hơn"
            " mức đó trả theo đoạn: truyền thêm doan = số đoạn, từ 1."),   # N20 (sửa CHU-C3b1) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N21_tu": "Số lượt bắt đầu, từ 1",   # N21 (1) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N21_den": "Số lượt kết thúc, không nhỏ hơn tu_luot",   # N21 (2) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N21_doan": "Số đoạn cần đọc, từ 1",   # N21 (3) doan (thêm CHU-C3b1, như N25) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N22_dau": "Nguyên văn lượt {tu}–{den} của cuộc này:",   # N22 đầu – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N22_sai": ("Khoảng lượt không hợp lệ. Cuộc này đọc được lượt 1–{cuoi}; tu_luot không lớn hơn"
                " den_luot."),   # N22 sai – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N22_dai": ("Lượt {tu}–{den} dài hơn {toida} ký tự. Gọi lại với khoảng ngắn hơn, ví dụ lượt"
                " {tu}–{goiy}."),   # N22 quá dài – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N22_loi": ("Chưa đọc được nguyên văn các lượt cũ. Trả lời tiếp bằng bản tóm và nói rõ với người dùng là chưa mở được"
                " nguyên văn."),   # N22 lỗi – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N31": ("đọc lại lượt {tu}–{den}", "đọc lại lượt cũ"),   # N31 (A · B dự phòng) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N33": ("Đã đạt giới hạn đọc của lượt này ({n} lần gọi). Trả lời tiếp bằng nội dung đã"
            " có."),   # N33 (chung 02 công cụ) – TAM P13-CHU – chờ anh chốt (QĐ648)
    # CDA SOAT-C3b1 N-C3b1-1, N-C3b1-2 – chữ CDO CHU-C3b1-KQ (mục 1i-2 N40–N43 cột A); {n} N43 có dấu chấm ngăn nghìn
    "N40": "Nguyên văn lượt {tu} của cuộc này – đoạn {doan}/{tong} (ký tự {a}–{b}):",   # N40 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N41": ("Lượt {tu} còn phần sau. Cần thì gọi lại với tu_luot = {tu}, den_luot = {tu}, doan ="
            " {ke}."),   # N41 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N42": "Lượt {tu} có {tong} đoạn. Gọi lại với doan từ 1 đến {tong}.",   # N42 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N43": ("Đã đạt giới hạn đọc của lượt này ({n} ký tự). Trả lời tiếp bằng nội dung đã có; phần chưa đọc được thì nói rõ"
            " với người dùng, không đoán."),   # N43 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N18": ("Lượt 1–{n} không gửi kèm vì cuộc quá dài. Câu hỏi cần nội dung các lượt đó thì nói rõ với người dùng là chưa"
            " đọc được phần đó – không đoán."),   # N18 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N34": ("Bạn đang tóm phần đầu một cuộc trò chuyện giữa người dùng và trợ lý. AI sẽ đọc bản tóm này thay cho nguyên văn"
            " các lượt đó, nên bản tóm phải đủ và đúng.\n"
            "Gộp bản tóm hiện có (nếu có) với đoạn hội thoại mới thành 01 bản tóm mới, đúng 06 mục theo thứ tự, mỗi mục mở"
            " đầu bằng đúng 01 dòng tiêu đề:\n"
            "## Chủ đề, mục tiêu\n## Quyết định đã chốt\n## Số liệu\n## Tệp, mã, tên riêng\n## Việc dở, câu hỏi mở\n"
            "## Yêu cầu của người dùng\n"
            "Dưới mỗi tiêu đề, mỗi ý 01 dòng, mở đầu bằng \"- \" và kết thúc bằng \"(lượt {số})\" – số lượt có ý đó; nhiều"
            " lượt thì ghi \"(lượt 3, 7)\". Mục không có gì thì ghi đúng 01 dòng \"- Chưa có\".\n"
            "Chép nguyên văn, không làm tròn, không đổi đơn vị: con số kèm đơn vị, ngày, giờ, tên tệp, mã, đường dẫn, tên"
            " riêng, câu chữ hai bên đã thống nhất. Quyết định ghi đúng lời đã chốt. Mục yêu cầu ghi cả cách xưng hô, sở"
            " thích và điều người dùng dặn tránh.\n"
            "Ý nào đã bị thay ở lượt sau thì chỉ ghi bản mới nhất, kèm \"(thay ở lượt {số})\". Bỏ chào hỏi, cảm ơn. Không"
            " thêm ý không có trong hội thoại, không đánh giá, không khuyên.\n"
            "Cả bản tóm tối đa {toida} ký tự. Chỉ in bản tóm, không mở bài, không kết bài."),   # N34 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N35_co": "Bản tóm hiện có (lượt 1–{n}):",   # N35 (1) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N35_chua": "Bản tóm hiện có: chưa có.",   # N35 (2) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N35_doan": "Đoạn hội thoại cần gộp thêm (lượt {tu}–{den}):",   # N35 (3) – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N36": ("Bản tóm vừa viết dài {n} ký tự, vượt mức {toida} ký tự. Viết lại ngắn hơn, vẫn đủ 06 mục và đúng khuôn trên:"
            " gộp ý trùng, bỏ ý đã bị thay ở lượt sau, rút gọn lời diễn giải. Giữ nguyên văn mọi con số, đơn vị, ngày, giờ,"
            " tên tệp, mã và quyết định đã chốt – không bỏ, không làm tròn. Chỉ in bản tóm."),   # N36 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N37": "Bản tóm cần viết lại:",   # N37 – TAM P13-CHU – chờ anh chốt (QĐ648)
    "N38": "Chi tiết giữ nguyên văn",   # N38 – TAM P13-CHU – chờ anh chốt (QĐ648)
}
# 06 tiêu đề cố định của khuôn N34 (mốc tách mục cho hộp bản tóm T3-06); bản tóm thiếu / sai thứ tự → không dùng
# T3-04 (CDA PTD-23 mục 10 (6)): tệp gốc lịch sử trong thư mục lượt – máy chủ ghi, AI chỉ đọc (chặn ghi: `moc_duyet.LICHSU`,
# luật `deny` Edit ở `congai._caidat_claude`; `trochuyen._tep_trong` bỏ); dọn cùng thư mục lượt (`loidan.don_tam_luot`)
# T3-06 (QĐ725 (3); CDA PTD-23 mục 3 (5)): tin hệ thống H08 khi tóm ghi H07 thành công – `phu_json` {loai, den_luot, giu_luot}
PHU_DA_TOM = "da_tom"
THUMUC_LICHSU = "_lichsu"
TEP_LICHSU = THUMUC_LICHSU + "/hoithoai.md"
TIEU_DE = ("Chủ đề, mục tiêu", "Quyết định đã chốt", "Số liệu", "Tệp, mã, tên riêng", "Việc dở, câu hỏi mở",
           "Yêu cầu của người dùng")

# ---------------- Kiểm số (CDA PTD-23 mục 10 (8); CPO C3a-TL (6)) ----------------
# Đơn vị liền sau số (01 hằng – thêm bớt = sửa hằng này); dài trước ngắn để "đồng" không bị bắt thành "đ"
DON_VI = ("triệu", "nghìn", "ngàn", "đồng", "chiếc", "VNĐ", "VND", "USD", "tấn", "cái", "hộp", "tỷ", "kg", "₫", "đ", "%")
# Đuôi tệp: 14 đuôi cảnh báo QĐ709 (`trochuyen.DUOI_CANH_BAO`) + đuôi tài liệu bóc chữ (`docchu.LOAI`, PD18) + tệp chữ
DUOI_TEP = ("html", "htm", "svg", "xhtml", "js", "mjs", "py", "sh", "bash", "bat", "cmd", "ps1", "vbs", "php",
            "docx", "docm", "xlsx", "xlsm", "pdf", "xls", "doc", "pptx", "csv", "txt", "md", "json", "xml", "yaml", "yml",
            "sql", "png", "jpg", "jpeg", "zip")
_DV = "|".join(re.escape(x) for x in DON_VI)
MAU_KIEM = (
    re.compile(r"(?<!\d)\d{1,2}/\d{1,2}/\d{4}(?!\d)"),                                    # ngày dd/mm/yyyy
    re.compile(r"(?<![\d:])\d{1,2}:\d{2}(?![\d:])"),                                       # giờ HH:MM
    re.compile(r"[\w.-]+\.(?:" + "|".join(DUOI_TEP) + r")(?![\w])", re.I),                # tên tệp <chữ>.<đuôi>
    re.compile(r"(?<![A-Za-zĐđ\d])[A-ZĐ]{1,6}[-_]?\d+(?!\d)"),                            # mã chữ hoa + số (bắt QĐ725)
    re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*(?:\s?(?:" + _DV + r"))?(?![\w])"),            # số + đơn vị
)
CAU_TOIDA = 300   # câu chứa chi tiết dài hơn → chỉ ghi chi tiết (không cắt câu ở giữa)

_KHOA_CHUNG = threading.Lock()
_KHOA_CUOC: dict[str, threading.Lock] = {}
_LUONG: dict[str, threading.Thread] = {}   # việc tóm nền đang / vừa chạy theo cuộc (bài kiểm chờ được)
# E-C3a-1 (CDA SOAT-C3a, phiếu 23 mục 11): dấu tóm lỗi theo cuộc, trong bộ nhớ (0 cột) {moc, dai, lan}: cùng mốc chỉ thử
# lại khi phần chưa nén dài thêm ≥ N so với lần lỗi trước, tối đa LOI_TOIDA lần lỗi / mốc; tóm đồng bộ không chạy lại khi
# lần trước cùng mốc lỗi. Hết hạn mức (hoãn), mốc đổi giữa chừng không tính là lỗi; tóm được → bỏ dấu.
_LOI: dict[str, dict] = {}
LOI_TOIDA = 2
KQ_LOI = ("thieu", "sai_khuon", "qua_dai", "rong", "loi")


def so_cham(x: int) -> str:
    """Số ≥ 1.000 có dấu chấm ngăn nghìn (quy ước mục 1i-2)."""
    return f"{int(x):,}".replace(",", ".")


def ngan_sach(cua_so: int, n_ts: int | None = None) -> int:
    """N = min(Thông số N; 15% × cua_so × 0,79 ký tự / token mức xấu nhất), làm tròn xuống (CPO CUM3-BOSUNG2)."""
    n = int(n_ts) if n_ts and int(n_ts) > 0 else N_MACDINH
    return min(n, int(cua_so) * 15 * 79 // 10000)


def tran_antoan(cua_so: int) -> int:
    """Trần an toàn 40% cửa sổ dùng được ở mức xấu nhất 0,79 (PTD-23 mục 3 (5))."""
    return int(cua_so) * 40 * 79 // 10000


def tran_cau(cua_so: int, tru: int = 0) -> int:
    """L-C3a-1 (CPO L-C3a-1-TL 30/11; CDA PTD-23 mục 12 (5)): trần (lịch sử + câu hỏi), ký tự = max(24.000; min(trần an toàn
    40%; cửa sổ × 0,79 − `tru`)). `tru` = phần nguồn đang thử chèn thật vào câu (cố định + ngày giờ + chữ tệp + thân kỹ
    năng – `congai._tru_cho`). Làm tròn: cửa sổ × 79 // 100 (xuống, như `tran_antoan`); không âm nhờ sàn."""
    cs = int(cua_so)
    return max(SAN_TRAN, min(tran_antoan(cs), cs * 79 // 100 - max(0, int(tru or 0))))


def n_thongso(thumuc=None) -> int:
    from maychu.hethong.caidat import thongso
    try:
        n = int(thongso.doc_mot(TEN_THONGSO, str(N_MACDINH), thumuc))
    except (TypeError, ValueError):
        return N_MACDINH
    return n if n > 0 else N_MACDINH


def _nhan() -> tuple[dict, str]:
    """Nhãn vai (QĐ598 lần 2 – B) + câu nối: 01 chỗ đặt ở `trochuyen.VAI_CHU`, `NOI_HOI_TIEP` (bài PD06, PD09)."""
    from maychu.hethong.mohinh import trochuyen
    return trochuyen.VAI_CHU, trochuyen.NOI_HOI_TIEP


def dong(t: dict) -> str:
    return f"{_nhan()[0][t['vai']]}: {t['noidung']}"


def khoi(ds: list) -> str:
    return "\n\n".join(dong(t) for t in ds)


# ---------------- Gói dữ liệu ----------------
CHU_CHI_TEP = "(Chỉ gửi tệp: {ten})"   # chữ gửi AI, không hiện trên màn


def doc_goi(cn, hoithoai_id: str, bo_tin_id: str | None = None, thumuc=None) -> dict:
    """H07 + H08 của 01 cuộc → gói thuần. `luot` = số lượt (mỗi tin người dùng mở 01 lượt); `nen` = H07
    `tuychon_ghim_json` khóa `nen` khác false (PTD-23 mục 3 (5); công tắc từng cuộc ở T3-06). `bo_tin_id`: tin hỏi đang chạy.
    P21 T4-07: tin 'ai' có thể mang thêm dòng K22 ở cuối (`_gan_k22`; `thumuc` để xét đề xuất hết hạn)."""
    r = cn.execute("SELECT tomtat, tomtat_den_tin_id, tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
    tomtat, den, tc = r if r else (None, None, None)
    try:
        tc = json.loads(tc) if tc else {}
    except ValueError:
        tc = {}
    tin, so, dx, ai = [], 0, [], -1
    for i, v, n, phu, tep in cn.execute(
            "SELECT id, vai, noidung, phu_json, tep_json FROM tinnhan WHERE hoithoai_id = ? AND (vai IN ('nguoi', 'ai')"
            " OR (vai = 'hethong' AND (phu_json LIKE ? OR phu_json LIKE ?))) ORDER BY luc, rowid",
            (hoithoai_id, '%"loai": "' + PHU_DXK + '"%', '%"loai": "' + PHU_KET_DXK + '"%')):
        if i == bo_tin_id:
            continue
        if v == "hethong":   # P21 T4-07: tin đề xuất / kết quả KHÔNG vào gói – chỉ ghi vị trí để gắn dòng K22
            try:
                p = json.loads(phu) if phu else None
            except ValueError:
                p = None
            if isinstance(p, dict):
                dx.append((p, ai))
            continue
        if v == "nguoi" or so == 0:
            so += 1
        if v == "nguoi" and not n and tep:   # QĐ1106: tin chỉ có tệp – AI đọc lại cuộc vẫn biết lượt đó gửi tệp nào
            n = CHU_CHI_TEP.format(ten=", ".join(t["ten"] for t in json.loads(tep)))
        tin.append({"id": i, "vai": v, "noidung": n or "", "luot": so})
        if v == "ai":
            ai = len(tin) - 1
    if dx:
        _gan_k22(tin, dx, thumuc)
    return {"tin": tin, "tomtat": tomtat, "den_tin_id": den,
            "nen": not (isinstance(tc, dict) and tc.get("nen") is False)}


# ---- 0.11.0 P21 T4-07 PD109 (D11; CPO D12-CHOT; CDA phiếu 18 mục 16.2 (3)) ----
PHU_DXK, PHU_KET_DXK = "de_xuat_kynang", "ket_dexuat_kynang"   # = trochuyen.PHU_DXK, PHU_KET_DXK (lichsu không nhập trochuyen)
# TAM P21-CHU – K22 cột A (CDO Danhsach_Chu_Tam_0110 mục 1g), chờ anh chốt (QĐ648). Chữ gửi AI, phần LỊCH SỬ (không ở phần cố định)
CHU_K22 = {"luu": "Kỹ năng {ma}: người dùng đã lưu bản {n}",
           "tuchoi": "Kỹ năng {ma}: người dùng đã từ chối đề xuất",
           "het_han": "Kỹ năng {ma}: đề xuất đã hết hạn, chưa lưu"}


def _gan_k22(tin: list, dx: list, thumuc) -> None:
    """01 dòng K22 / đề xuất, 0 chuỗi thân, gắn vào CUỐI chữ tin 'ai' TRONG GÓI (H08 không sửa): đã lưu / đã từ chối → tin 'ai'
    gần nhất trước tin kết quả (lượt có kết quả – AI thấy cả khi lượt đề xuất đã nằm trong bản tóm); hết hạn (không có tin kết
    quả, tệp không còn hạn) → tin 'ai' của lượt đề xuất gốc; đang chờ, khối hỏng, khối không phải kỹ năng → không có dòng.
    Dòng đi theo tin nên tính trong N, qua bản tóm như tin thường, có trong `_lichsu/hoithoai.md`."""
    ket = {p.get("ma_dx"): (p, vt) for p, vt in dx if p.get("loai") == PHU_KET_DXK and p.get("ma_dx")}
    gan: dict[int, list] = {}
    for p, vt in dx:
        if p.get("loai") != PHU_DXK or not p.get("ma_dx") or not p.get("ma"):
            continue
        k = ket.get(p["ma_dx"])
        dau = None
        if k is None:   # N-C4b-5 (CDA 16.8 (3)): tin kết quả chưa ghi được mà còn tệp dấu → dùng {ket, phienban} của tệp dấu;
            try:        # đường lịch sử chỉ đọc: KHÔNG ghi bù, không xóa tệp
                from maychu.hethong.mohinh import kynang
                dau = kynang.doc_dau_ket(p["ma_dx"], thumuc)
            except Exception:  # noqa: BLE001
                dau = None
        if k is not None or dau is not None:
            kp, kvt = k if k is not None else (dau, vt)   # tệp dấu: gắn ở lượt đề xuất gốc (chưa có tin kết quả để định vị)
            dong = (CHU_K22["luu"].format(ma=p["ma"], n=kp.get("phienban")) if kp.get("ket") == "luu"
                    else CHU_K22["tuchoi"].format(ma=p["ma"]))
            vt = kvt
        else:
            try:
                from maychu.hethong.mohinh import kynang
                con = kynang.dx_con_han(p["ma_dx"], thumuc)
            except Exception:  # noqa: BLE001 - đọc tệp lỗi: không gắn dòng (không đoán là hết hạn)
                con = True
            if con:
                continue
            dong = CHU_K22["het_han"].format(ma=p["ma"])
        if 0 <= vt < len(tin) and tin[vt]["vai"] == "ai":
            gan.setdefault(vt, []).append(dong)
    for vt, ds in gan.items():
        tin[vt] = {**tin[vt], "noidung": tin[vt]["noidung"] + "\n\n" + "\n".join(ds)}


def _doc(hoithoai_id: str, thumuc=None, bo_tin_id: str | None = None) -> dict:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return doc_goi(cn, hoithoai_id, bo_tin_id, thumuc)
    finally:
        cn.close()


def _vi_tri_moc(goi: dict) -> int:
    """Chỉ số tin đầu tiên SAU mốc đã tóm (0 = chưa có bản tóm dùng được)."""
    den, tt = goi.get("den_tin_id"), (goi.get("tomtat") or "").strip()
    if not den or not tt:
        return 0
    for i, t in enumerate(goi["tin"]):
        if t["id"] == den:
            return i + 1
    return 0


def _dau_giu(tin: list) -> int:
    """Chỉ số tin đầu của 06 lượt gần nhất (12 tin cuối, nới về đầu lượt – không tách 01 lượt)."""
    if len(tin) <= GIU_TIN:
        return 0
    i = len(tin) - GIU_TIN
    while i > 0 and tin[i - 1]["luot"] == tin[i]["luot"]:
        i -= 1
    return i


def phan_chua_nen(goi: dict) -> list:
    """Tin sau mốc đã tóm, ngoài 06 lượt gần nhất."""
    moc, g = _vi_tri_moc(goi), _dau_giu(goi["tin"])
    return goi["tin"][moc:g] if g > moc else []


def _cau(lich_su: str, hoi: str) -> str:
    return f"{DAU_LICHSU}\n{lich_su}\n\n{_nhan()[1]}\n{hoi}" if lich_su else hoi


def dung_lichsu(goi: dict, loai_nguon: str | None, mohinh: dict | None, co_congcu: bool, tru: int = 0) -> dict:
    """Dựng câu gửi AI cho 01 lần thử 01 nguồn. `mohinh` = {cua_so (token dùng được)}; `co_congcu` = nguồn mở lại được gốc
    (Claude; Codex có người nghe + `congcu_as` đạt); `tru` = phần nguồn đó chèn thêm vào câu (L-C3a-1, `tran_cau`). Trả
    {chu, nen, N, tran, tru, bo_den_luot, tom_den_luot, cua_so, co_congcu, cuoc_nen}."""
    cs = int((mohinh or {}).get("cua_so") or CUA_SO_THIEU)
    n, tran = ngan_sach(cs, goi.get("n_ts")), tran_cau(cs, tru)
    tin, hoi = goi.get("tin") or [], goi.get("hoi") or ""
    kq = {"N": n, "tran": tran, "tru": int(tru or 0), "cua_so": cs, "co_congcu": bool(co_congcu),
          "cuoc_nen": bool(goi.get("nen")),
          "nen": False, "bo_den_luot": 0, "tom_den_luot": 0, "loai": loai_nguon}
    if not tin:
        return {**kq, "chu": hoi}
    # N-C3a-2 (CDA SOAT-C3a): trần tính cả câu gửi – lịch sử + câu hỏi + câu N18 + nhãn khối ≤ trần
    if NEN_BAT and goi.get("nen") and co_congcu:
        moc = _vi_tri_moc(goi)
        if len(khoi(phan_chua_nen(goi))) <= 2 * n:
            if not moc:
                chu = _cau(khoi(tin), hoi)
                if len(chu) <= tran:
                    return {**kq, "nen": True, "chu": chu}
            else:
                sau, nt = tin[moc:], tin[moc - 1]["luot"]
                # T3-04: câu dặn mở gốc ĐẦU khối, trước N14 – Claude đọc tệp gốc bằng Read (N16), Codex app-server gọi công
                # cụ đọc lịch sử (N17, T3-05); `co_congcu` đã bảo đảm nguồn mở lại được gốc
                dan = CHU["N16"].format(n=nt, tep=TEP_LICHSU) if loai_nguon == "goi_claude" else CHU["N17"].format(n=nt)
                k = dan + "\n\n" + CHU["N14"].format(n=nt) + "\n" + goi["tomtat"].strip()
                if sau:
                    k += "\n\n" + CHU["N15"].format(m=sau[0]["luot"], cuoi=sau[-1]["luot"]) + "\n" + khoi(sau)
                chu = f"{k}\n\n{_nhan()[1]}\n{hoi}"
                if len(chu) <= tran:
                    return {**kq, "nen": True, "chu": chu, "tom_den_luot": nt}
    # Trần an toàn (T3-03): từ lượt mới nhất ngược lên tới trần, bỏ TRỌN lượt cũ – không cắt giữa tin, không cắt câm
    chu = _cau(khoi(tin), hoi)
    if len(chu) <= tran:
        return {**kq, "chu": chu}
    # chỗ cho lịch sử = trần − câu N18 (số lượt lớn nhất có thể) − nhãn khối − câu hỏi
    con = tran - len(CHU["N18"].format(n=tin[-1]["luot"])) - len(_cau("x", hoi)) + 1 - 2
    giu, tong, i = [], 0, len(tin)
    while i > 0:
        j = i - 1
        while j > 0 and tin[j - 1]["luot"] == tin[i - 1]["luot"]:
            j -= 1
        them = len(khoi(tin[j:i])) + (2 if giu else 0)
        if tong + them > con:
            break
        giu, tong, i = tin[j:i] + giu, tong + them, j
    bo = tin[i - 1]["luot"]
    dau = CHU["N18"].format(n=bo)
    chu = dau + ("\n\n" + _cau(khoi(giu), hoi) if giu else f"\n\n{_nhan()[1]}\n{hoi}")
    return {**kq, "bo_den_luot": bo, "chu": chu}


# ---------------- Tệp gốc lịch sử (T3-04) ----------------
def noi_dung_tep(goi: dict) -> str:
    """N12 + mỗi lượt N13 rồi các tin nguyên văn ("Người dùng: …" / "Trợ lý: …", cách 01 dòng trống) – CHỈ tin của gói (01
    cuộc, trước câu hỏi đang chạy)."""
    tin = goi.get("tin") or []
    return CHU["N12"].format(cuoi=tin[-1]["luot"] if tin else 0) + "\n\n" + "\n\n".join(_khoi_luot(tin)) + "\n"


def _khoi_luot(tin: list) -> list[str]:
    """Mỗi lượt 01 khối: N13 rồi các tin nguyên văn (dùng chung tệp gốc T3-04 và công cụ đọc lịch sử T3-05)."""
    nhom: dict = {}
    for t in tin:
        nhom.setdefault(t["luot"], []).append(dong(t))
    return [CHU["N13"].format(so=so) + "\n" + "\n\n".join(d) for so, d in nhom.items()]


# ---------------- Công cụ Codex app-server `igm360_doc_lichsu` (T3-05) ----------------
def khai_doc_lichsu() -> dict:
    """Khuôn `DynamicToolFunctionSpec` (như K23 `kynang.khai_congcu`): tham số tu_luot, den_luot – số nguyên ≥ 1."""
    return {"type": "function", "name": CHU["N19"], "description": CHU["N20"].replace("{toida}", so_cham(DOC_LICHSU_TOIDA)),
            "inputSchema": {"type": "object", "properties": {
                "tu_luot": {"type": "integer", "minimum": 1, "description": CHU["N21_tu"]},
                "den_luot": {"type": "integer", "minimum": 1, "description": CHU["N21_den"]},
                # N-C3b1-1: đoạn của 01 lượt dài hơn trần – không bắt buộc (N21 doan, CHU-C3b1)
                "doan": {"type": "integer", "minimum": 1, "description": CHU["N21_doan"]}},
                "required": ["tu_luot", "den_luot"], "additionalProperties": False},
            "deferLoading": False}


def khoang_luot(thamso) -> tuple[int, int] | None:
    """`arguments` AI gửi (app-server không kiểm theo `inputSchema`): object có ĐÚNG 02 khóa tu_luot, den_luot (+ khóa `doan`
    không bắt buộc – N-C3b1-1) kiểu số nguyên (không bool, không chữ, không số thực), 1 ≤ tu ≤ den. Lệch → None."""
    if not isinstance(thamso, dict) or set(thamso) - {"doan"} != {"tu_luot", "den_luot"}:
        return None
    tu, den = thamso["tu_luot"], thamso["den_luot"]
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (tu, den)) or not 1 <= tu <= den:
        return None
    return tu, den


def doc_lichsu(goi: dict, thamso) -> dict:
    """Nguyên văn lượt tu–den của CHÍNH cuộc (gói lượt trong bộ nhớ – `lichsu.doc_goi` theo `hoithoai_id` của lượt; 0 đọc
    H08 thêm, 0 đường tệp). Khoảng sai → N22 sai; dài hơn `DOC_LICHSU_TOIDA` → N22 quá dài + gợi ý lượt cuối vừa trần.
    N-C3b1-1 (CDA SOAT-C3b1): 01 lượt dài hơn trần → trả THEO ĐOẠN `DOC_LICHSU_TOIDA` ký tự (tham số `doan`, mặc định 1):
    đầu đoạn ghi ký tự từ–đến, cuối đoạn câu chỉ cách gọi đoạn kế – không cắt câm; đoạn sai → câu báo số đoạn.
    Trả {ok, chu[, tu, den]}."""
    tin = goi.get("tin") or []
    cuoi = tin[-1]["luot"] if tin else 0
    k = khoang_luot(thamso)
    if k is None or k[1] > cuoi:
        return {"ok": False, "chu": CHU["N22_sai"].format(cuoi=cuoi)}
    tu, den = k
    doan = thamso.get("doan", 1)
    doan_dung = isinstance(doan, int) and not isinstance(doan, bool) and doan >= 1
    khoi_ds = _khoi_luot([t for t in tin if tu <= t["luot"] <= den])
    if tu == den and len(khoi_ds[0]) > DOC_LICHSU_TOIDA:
        kh = khoi_ds[0]
        tong = -(-len(kh) // DOC_LICHSU_TOIDA)
        if not doan_dung or doan > tong:
            return {"ok": False, "chu": CHU["N42"].format(tu=tu, tong=tong)}
        a, b = (doan - 1) * DOC_LICHSU_TOIDA, min(doan * DOC_LICHSU_TOIDA, len(kh))
        chu = (CHU["N40"].format(tu=tu, doan=doan, tong=tong, a=so_cham(a + 1), b=so_cham(b)) + "\n" + kh[a:b]
               + ("\n\n" + CHU["N41"].format(tu=tu, ke=doan + 1) if doan < tong else ""))
        return {"ok": True, "chu": chu, "tu": tu, "den": den}
    dau = CHU["N22_dau"].format(tu=tu, den=den) + "\n"
    chu = dau + "\n\n".join(khoi_ds)
    if len(chu) > DOC_LICHSU_TOIDA and den > tu:
        goiy, tong = tu, 0   # lượt cuối lớn nhất mà cả chữ trả (đầu N22 + các khối) vẫn ≤ trần; lượt liền nhau từ tu
        for i, kh in enumerate(khoi_ds):
            tong += len(kh) + (2 if i else 0)
            if len(CHU["N22_dau"].format(tu=tu, den=tu + i)) + 1 + tong > DOC_LICHSU_TOIDA:
                break
            goiy = tu + i
        return {"ok": False, "chu": CHU["N22_dai"].format(tu=tu, den=den, toida=so_cham(DOC_LICHSU_TOIDA), goiy=goiy)}
    if not doan_dung or doan != 1:   # khoảng vừa trần = 01 đoạn
        return {"ok": False, "chu": CHU["N42"].format(tu=tu, tong=1)}
    return {"ok": True, "chu": chu, "tu": tu, "den": den}


def ghi_tep_goc(thu_muc_luot, goi: dict):
    """Ghi `<thư mục lượt>/_lichsu/hoithoai.md` (tệp 600, thư mục 700) – ghi đè mỗi lượt. Lỗi ghi → ném lỗi (nơi gọi bỏ
    nén lượt đó: không có gốc thì không gửi bản tóm – chốt chặn (3))."""
    from pathlib import Path
    from maychu.hethong.mohinh import loidan
    return loidan._ghi_600(Path(thu_muc_luot) / TEP_LICHSU, noi_dung_tep(goi))



# ---------------- Xem bản tóm, công tắc tự tóm (T3-06) ----------------
_Y_LUOT = re.compile(r"^(.*?)\s*\(lượt ([0-9][0-9 ,–-]*)\)\s*$")


def tach_ban_tom(ban: str | None) -> tuple[list, list]:
    """Bản tóm (khuôn N34) → (06 danh sách ý theo 06 tiêu đề `TIEU_DE`, ý mục N38 máy chủ nối); mỗi ý {chu, luot} – `luot` =
    chữ trong "(lượt …)" cuối dòng ("12", "3, 7"; không có → ""). "- Chưa có" → mục trống. Dòng ngoài 07 tiêu đề bỏ qua."""
    muc, ct, dang = [[] for _ in TIEU_DE], [], None
    for d in (ban or "").splitlines():
        x = d.strip()
        if x.startswith("## "):
            t = x[3:].strip()
            dang = ct if t == CHU["N38"] else (muc[TIEU_DE.index(t)] if t in TIEU_DE else None)
            continue
        if dang is None or not x.startswith("- "):
            continue
        y = x[2:].strip()
        if not y or y == "Chưa có":
            continue
        m = _Y_LUOT.match(y)
        dang.append({"chu": m.group(1), "luot": m.group(2).strip()} if m else {"chu": y, "luot": ""})
    return muc, ct


def ban_tom(cn, hoithoai_id: str) -> dict:
    """Bản tóm đang dùng của 01 cuộc (H07 `tomtat` + mốc) cho hộp "Xem bản tóm": {hoithoai_id, tom_den_luot (0 = chưa có),
    luc (giờ tin `da_tom` mới nhất), muc (06), chi_tiet}. Quyền người trong cuộc xét ở `trochuyen`."""
    g = doc_goi(cn, hoithoai_id)
    moc = _vi_tri_moc(g)
    muc, ct = tach_ban_tom(g["tomtat"] if moc else None)
    r = cn.execute("SELECT luc FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json LIKE ? ORDER BY luc DESC,"
                   " rowid DESC LIMIT 1", (hoithoai_id, '%"loai": "' + PHU_DA_TOM + '"%')).fetchone()
    return {"hoithoai_id": hoithoai_id, "tom_den_luot": g["tin"][moc - 1]["luot"] if moc else 0,
            "luc": r[0] if r and moc else None, "muc": muc, "chi_tiet": ct}


def dat_nen(cn, hoithoai_id: str, bat: bool) -> bool:
    """Công tắc "Tự tóm hội thoại dài" của 01 cuộc: H07 `tuychon_ghim_json` khóa `nen` (giữ khóa khác; 0 cột) – 01 giao
    dịch đọc – sửa – ghi. Cờ toàn hệ thống TẮT vẫn lưu được (giao diện ẩn công tắc). Trả giá trị đã ghi."""
    cn.execute("BEGIN IMMEDIATE")
    try:
        r = cn.execute("SELECT tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
        try:
            tc = json.loads(r[0]) if r and r[0] else {}
        except ValueError:
            tc = {}
        tc = tc if isinstance(tc, dict) else {}
        tc["nen"] = bool(bat)
        cn.execute("UPDATE hoithoai SET tuychon_ghim_json = ? WHERE id = ?", (json.dumps(tc, ensure_ascii=False), hoithoai_id))
        cn.execute("COMMIT")
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        raise
    return bool(bat)


# ---------------- Kiểm số bản tóm ----------------
def _chuan(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "")
    s = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", s)                       # 1.234,5 = 1234,5
    s = re.sub(r"(?<=\d) (?=(?:" + _DV + r")(?![\w]))", "", s)          # 1.234,5 kg = 1234,5kg
    return s.casefold()


def chi_tiet(doan: list) -> list[dict]:
    """Chi tiết cần giữ trong đoạn gốc: [{chu (nguyên văn), chuan, luot, cau (câu chứa)}] theo thứ tự xuất hiện."""
    ra, da = [], set()
    for t in doan:
        noi = t["noidung"]
        cho = list(noi)
        for mau in MAU_KIEM:
            for m in mau.finditer("".join(cho)):
                x = m.group(0)
                cho[m.start():m.end()] = ["\x00"] * (m.end() - m.start())   # 01 chỗ chỉ thuộc 01 loại
                c = _chuan(x)
                if c in da:
                    continue
                da.add(c)
                ra.append({"chu": x, "chuan": c, "luot": t["luot"], "cau": _cau_chua(noi, m.start(), m.end())})
    return ra


def _cau_chua(noi: str, a: int, b: int) -> str:
    dau = max(noi.rfind("\n", 0, a), max((m.end() - 1 for m in re.finditer(r"[.!?;]\s", noi[:a])), default=-1))
    m = re.search(r"[.!?;](?=\s|$)|\n", noi[b:])
    cuoi = b + m.end() if m else len(noi)
    return noi[dau + 1:cuoi].strip()


def _co_trong(c: str, ban: str) -> bool:
    return re.search(r"(?<![\w.,])" + re.escape(c) + r"(?![\w])", ban) is not None if c[:1].isdigit() else \
        re.search(r"(?<![\w])" + re.escape(c) + r"(?![\w])", ban) is not None


def dung_khuon(ban: str) -> bool:
    dong_tieu_de = [x.strip()[3:].strip() for x in (ban or "").splitlines() if x.strip().startswith("## ")]
    vt = [dong_tieu_de.index(t) if t in dong_tieu_de else -1 for t in TIEU_DE]
    return all(v >= 0 for v in vt) and vt == sorted(vt)


def kiem_ban_tom(ban: str, doan: list) -> str | None:
    """Kiểm ở máy chủ, 0 lượt AI: khuôn 06 mục; mọi số (kèm đơn vị), ngày, giờ, tên tệp, mã chữ hoa + số của đoạn gốc phải
    còn trong bản tóm (so sau khi chuẩn chữ). Thiếu → nối mục "## Chi tiết giữ nguyên văn" (≤ 2.000 ký tự, mỗi dòng
    "- {chi tiết} (lượt {số})" như khuôn N34); vẫn không đủ chỗ → None (không dùng bản tóm này, lượt sau thử lại)."""
    if not ban or not dung_khuon(ban):
        return None
    cb = _chuan(ban)
    thieu = [x for x in chi_tiet(doan) if not _co_trong(x["chuan"], cb)]
    if not thieu:
        return ban
    for kieu in ("cau", "chu"):
        dong_ct, da = [], set()
        for x in thieu:
            v = x["cau"] if kieu == "cau" and len(x["cau"]) <= CAU_TOIDA else x["chu"]
            d = f"- {v} (lượt {x['luot']})"
            if d not in da:
                da.add(d)
                dong_ct.append(d)
        muc = "## " + CHU["N38"] + "\n" + "\n".join(dong_ct)
        if len(muc) <= CHITIET_TOIDA:
            return ban.rstrip() + "\n" + muc
    return None


# ---------------- Tóm (T3-02) ----------------
def cau_tom(tomtat_cu: str | None, n_cu: int, doan: list) -> str:
    """N34 + N35: bản tóm cũ (nếu có) + ĐỦ đoạn cần gộp (không cắt từng tin), nhãn lượt N13."""
    phan = [CHU["N34"].replace("{toida}", so_cham(TOM_TOIDA))]
    phan.append(CHU["N35_co"].format(n=n_cu) + "\n" + tomtat_cu.strip() if tomtat_cu and n_cu else CHU["N35_chua"])
    nhom, cu = [], None
    for t in doan:
        if t["luot"] != cu:
            nhom.append(CHU["N13"].format(so=t["luot"]))
            cu = t["luot"]
        nhom.append(dong(t))
    phan.append(CHU["N35_doan"].format(tu=doan[0]["luot"], den=doan[-1]["luot"]) + "\n" + "\n".join(nhom))
    return "\n\n".join(phan)


def cau_gop(ban: str) -> str:
    """N36 + N37 đi kèm N34 (khuôn) để AI giữ đúng 06 mục."""
    return "\n\n".join((CHU["N34"].replace("{toida}", so_cham(TOM_TOIDA)),
                        CHU["N36"].replace("{n}", so_cham(len(ban))).replace("{toida}", so_cham(TOM_TOIDA)),
                        CHU["N37"] + "\n" + ban))


def _hoi_ai(cau: str, thumuc=None) -> tuple[str, str | None]:
    """01 lượt việc nền chung (`viecnen_chung`, không kỹ năng, không người nghe). Trả ('xong', chữ) | ('hoan' | 'loi' |
    'rong', None). Hết hạn mức → 'hoan' (lượt sau thử lại; lượt trò chuyện không hỏng)."""
    from maychu.hethong.mohinh import congai
    tok = congai._NGHE.set(None)
    try:
        kq = congai.goi(cau, loai_viec=VIEC_TOM, bo_kynang=True, thumuc=thumuc)
    finally:
        congai._NGHE.reset(tok)
    if "loi" in kq:
        het = any(str(b.get("lydo") or "").startswith("hết hạn mức") for b in kq.get("bo_qua") or [])
        return ("hoan" if het else "loi"), None
    chu = (kq.get("chu") or "").strip()
    return ("xong", chu) if chu else ("rong", None)


def _khoa(hoithoai_id: str) -> threading.Lock:
    with _KHOA_CHUNG:
        return _KHOA_CUOC.setdefault(hoithoai_id, threading.Lock())


def _chan_loi(hoithoai_id: str, moc_goc, dai: int, n: int, dong_bo: bool) -> bool:
    """E-C3a-1: True = lần trước ở cùng mốc đã lỗi và chưa đủ điều kiện thử lại."""
    with _KHOA_CHUNG:
        v = _LOI.get(hoithoai_id)
    if not v or v["moc"] != moc_goc:
        return False
    return dong_bo or v["lan"] >= LOI_TOIDA or dai < v["dai"] + n


def _ghi_loi(hoithoai_id: str, moc_goc, dai: int, kq: str) -> str:
    with _KHOA_CHUNG:
        if kq == "da_tom":
            _LOI.pop(hoithoai_id, None)
        elif kq in KQ_LOI:
            v = _LOI.get(hoithoai_id)
            lan = v["lan"] + 1 if v and v["moc"] == moc_goc else 1
            _LOI[hoithoai_id] = {"moc": moc_goc, "dai": dai, "lan": lan}
    return kq


def tom(hoithoai_id: str, n: int, thumuc=None, nguong: int | None = None, cho: bool = True,
        bo_tin_id: str | None = None, dong_bo: bool = False) -> str:
    """Tóm phần chưa nén (ngoài 06 lượt) khi dài hơn `nguong` (mặc định N). `cho`: chờ việc đang chạy; nền không chờ
    (01 việc / cuộc). `dong_bo`: lượt tóm trước lượt (`truoc_luot`) – không chạy lại khi lần trước cùng mốc lỗi. Trả 'da_tom' | 'chua_can' | 'dang_tom' | 'hoan' | 'loi' | 'rong' | 'qua_dai' | 'sai_khuon' | 'thieu' |
    'doi_moc' | 'khong_co' | 'cho_dai_them' (E-C3a-1: lỗi ở cùng mốc, chưa đủ điều kiện thử lại – 0 lượt AI)."""
    k = _khoa(hoithoai_id)
    if not k.acquire(blocking=cho):
        return "dang_tom"
    try:
        g = _doc(hoithoai_id, thumuc, bo_tin_id)
        if not g["tin"]:
            return "khong_co"
        moc = _vi_tri_moc(g)
        doan = phan_chua_nen(g)
        dai = len(khoi(doan))
        if not doan or dai <= (n if nguong is None else nguong):
            return "chua_can"
        if _chan_loi(hoithoai_id, g["den_tin_id"], dai, n, dong_bo):
            return "cho_dai_them"
        try:
            kq = _tom_ghi(hoithoai_id, g, moc, doan, thumuc)
        except Exception:  # noqa: BLE001 - CDA SOAT-C3a-LAI ghi nhận (ii): ngoại lệ (vd. lỗi ghi H07 sau khi đã gọi AI) tính
            # như kết quả 'loi' – ghi dấu E-C3a-1 để lượt sau không gọi lại AI tóm ngay
            log.warning("Tóm phần đầu cuộc trò chuyện lỗi", exc_info=True)
            kq = "loi"
        return _ghi_loi(hoithoai_id, g["den_tin_id"], dai, kq)
    finally:
        k.release()


def _tom_ghi(hoithoai_id: str, g: dict, moc: int, doan: list, thumuc=None) -> str:
    """Phần gọi AI + kiểm + ghi H07 của `tom` (đang giữ khóa cuộc)."""
    tt, ban = _hoi_ai(cau_tom(g["tomtat"] if moc else None, g["tin"][moc - 1]["luot"] if moc else 0, doan), thumuc)
    if tt != "xong":
        return tt
    if len(ban) > TOM_TOIDA:   # gộp lại 01 lần, không cắt câm
        tt, ban = _hoi_ai(cau_gop(ban), thumuc)
        if tt != "xong":
            return tt
        if len(ban) > TOM_TOIDA:
            return "qua_dai"
    if not dung_khuon(ban):   # rỗng / sai khuôn 06 mục → không dùng (chốt chặn (4))
        return "sai_khuon"
    ban = kiem_ban_tom(ban, doan)
    if ban is None:
        return "thieu"
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        r = cn.execute("UPDATE hoithoai SET tomtat = ?, tomtat_den_tin_id = ? WHERE id = ? AND tomtat_den_tin_id IS ?",
                       (ban, doan[-1]["id"], hoithoai_id, g["den_tin_id"]))
        if r.rowcount == 1:   # T3-06: 01 tin `da_tom` / lần tóm, CÙNG giao dịch với H07 (không có bản tóm mà thiếu dòng báo)
            from maychu.hethong.mohinh import trochuyen
            trochuyen._ghi_tin(cn, hoithoai_id, "hethong", "", trangthai="xong",
                               phu={"loai": PHU_DA_TOM, "den_luot": doan[-1]["luot"], "giu_luot": GIU_TIN // 2})
        cn.execute("COMMIT")
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return "da_tom" if r.rowcount == 1 else "doi_moc"


def _tom_nen(hoithoai_id: str, n: int, thumuc=None) -> None:
    try:
        tom(hoithoai_id, n, thumuc, cho=False)
    except Exception:  # noqa: BLE001 - việc nền lỗi không làm hỏng lượt; lượt sau theo trần an toàn / thử lại
        log.warning("Chưa tóm được phần đầu cuộc trò chuyện", exc_info=True)


def sau_luot(hoithoai_id: str, ls: dict | None, thumuc=None) -> threading.Thread | None:
    """Sau lượt được: cờ BẬT + cuộc bật nén + nguồn vừa trả lời có công cụ → 01 việc tóm nền (khi phần chưa nén > N)."""
    if not NEN_BAT or not ls or not ls.get("co_congcu") or not ls.get("cuoc_nen"):
        return None
    with _KHOA_CHUNG:
        t = _LUONG.get(hoithoai_id)
        if t is not None and t.is_alive():
            return None
        t = threading.Thread(target=_tom_nen, args=(hoithoai_id, int(ls["N"]), thumuc), daemon=True,
                             name="igm360-tom-" + hoithoai_id)
        _LUONG[hoithoai_id] = t
    t.start()
    return t


def truoc_luot(goi: dict, hoithoai_id: str, du_kien: dict | None, thumuc=None, bo_tin_id: str | None = None) -> dict:
    """Trước lượt: phần chưa nén > 2N theo nguồn dự kiến (`congai.lichsu_du_kien`) → tóm đồng bộ rồi đọc lại gói.
    N-C3a-1 (CDA SOAT-C3a): kết quả `da_tom` / `chua_can` (việc khác vừa tóm xong trong lúc chờ khóa) / `doi_moc` đều đọc
    lại gói. Tóm lỗi / hết hạn mức / lần trước cùng mốc lỗi (E-C3a-1) → giữ gói cũ (`dung_lichsu` về trần an toàn)."""
    if not NEN_BAT or not goi.get("nen") or not du_kien or not du_kien.get("co_congcu"):
        return goi
    n = ngan_sach(du_kien.get("cua_so") or CUA_SO_THIEU, goi.get("n_ts"))
    if len(khoi(phan_chua_nen(goi))) <= 2 * n:
        return goi
    try:
        if tom(hoithoai_id, n, thumuc, nguong=2 * n, cho=True, bo_tin_id=bo_tin_id, dong_bo=True) not in (
                "da_tom", "chua_can", "doi_moc"):
            return goi
        moi = _doc(hoithoai_id, thumuc, bo_tin_id)
    except Exception:  # noqa: BLE001
        log.warning("Chưa tóm được trước lượt", exc_info=True)
        return goi
    return {**moi, "hoi": goi.get("hoi"), "n_ts": goi.get("n_ts")}
