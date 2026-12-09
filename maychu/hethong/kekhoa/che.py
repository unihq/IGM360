"""Che mã bí mật trong chữ sắp ghi ra nhật ký, câu lỗi, câu trả lời (PTD-09 Đ3). Không phụ thuộc phần nào khác,
để mọi lớp ghi (F04, câu lỗi cổng AI, câu trả lời API) gọi được mà không vòng nhập."""
import re

# Mã dài hạn gói Claude (`claude setup-token`): tiền tố cố định, phần sau gồm chữ, số, "-", "_"
# LOI-NANGCLI-3: CHANGELOG Claude Code 2.1.332 (self-hosted runner) – mã CLAUDE_CODE_OAUTH_TOKEN có thể là oat02-; che cả
# oat0<số>- (che thêm là an toàn). Chỗ NHẬN mã (madaihan.py) vẫn chỉ oat01- khi chưa có tài liệu chính thức.
MA_DAIHAN_RE = re.compile(r"sk-ant-oat0\d-[A-Za-z0-9_\-]*")
CHE = "sk-ant-oat01-••••"


def che(s):
    """Thay mọi chuỗi giống mã dài hạn bằng dấu che; giữ nguyên kiểu khác chuỗi (None, số)."""
    if not isinstance(s, str) or "sk-ant-oat0" not in s:
        return s
    return MA_DAIHAN_RE.sub(CHE, s)


# 0.11.2 T11-06 (CDA KT-QD799): câu lỗi của bên cung cấp AI ghi ra nhật ký máy chủ. Che thêm khóa kiểu "sk-…",
# "Bearer …" và JWT đứng riêng "eyJ….….…" (CPO SOAT-0112-CDA-T11-06 (1); che thêm là an toàn); bỏ xuống dòng, ký tự điều khiển; cắt ≤ 300 ký tự. `che` giữ nguyên cách che cũ (chỗ khác
# dùng, bài LOI-NANGCLI-3 ghim).
KHOA_SK_RE = re.compile(r"sk-(?!ant-oat01-•)[A-Za-z0-9_\-]{6,}")
BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=\-]+")
JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_\-]{6,}\.[A-Za-z0-9_\-]{6,}\.[A-Za-z0-9_\-]*")   # JWT đứng riêng (02 dấu chấm; chữ ký có thể rỗng)
DIEU_KHIEN_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]+")
TOI_DA_LOI = 300


def che_loi(s) -> str:
    """Chữ lỗi an toàn để ghi nhật ký: che mã dài hạn + khóa sk-… + Bearer … + JWT, ký tự điều khiển thành 01 dấu cách, ≤ 300 ký tự."""
    s = che(s if isinstance(s, str) else ("" if s is None else str(s)))
    s = KHOA_SK_RE.sub("sk-••••", s)
    s = BEARER_RE.sub("Bearer ••••", s)
    s = JWT_RE.sub("eyJ••••", s)
    s = DIEU_KHIEN_RE.sub(" ", s).strip()
    return s[:TOI_DA_LOI]
