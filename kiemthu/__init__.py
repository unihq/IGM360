"""Khung dùng chung của bộ bài kiểm (CDA KT-Y46-4a, việc 10 Y46).

Móc kiểm (sys.addaudithook) ghi lại mọi lần ghi vào THƯ MỤC DỮ LIỆU MẶC ĐỊNH (`/dulieu`, nơi phần mềm ghi khi không đặt
IGM360_THUMUC_DULIEU): mở tệp để ghi, mở SQLite, tạo, đổi tên, xóa, chép. Bài kiểm phải dùng thư mục tạm; có lần ghi nào
thì bài cuối `kiemthu/test_zz_khong_ghi_dulieu.py` báo hỏng kèm tên bài và đường tệp. Lần ghi bị lỗi rồi bị try/except
nuốt (máy GitHub không ghi được /dulieu) vẫn được ghi lại, vì sự kiện có trước lúc hệ điều hành báo lỗi.
Móc chỉ ghi lại, không chặn, không đổi cách mã chạy.
"""
import os
import sys

DULIEU_MACDINH = os.path.normcase(os.path.abspath("/dulieu"))   # cùng giá trị mặc định của ketnoi.thumuc_dulieu()
GHI_DULIEU_THAT: list[tuple[str, str, str]] = []                  # (bài kiểm, sự kiện, đường tệp)
_TRONG = [False]
_GHI_CO = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_SU_KIEN = {   # sự kiện → vị trí các đối số là đường tệp
    "os.mkdir": (0,), "os.remove": (0,), "os.rmdir": (0,), "os.rename": (0, 1), "os.truncate": (0,), "os.chmod": (0,),
    "os.link": (0, 1), "os.symlink": (0, 1), "os.utime": (0,), "shutil.rmtree": (0,), "shutil.copyfile": (1,),
    "shutil.copytree": (1,), "shutil.move": (0, 1), "sqlite3.connect": (0,),
}


def _trong_dulieu(p) -> str | None:
    if isinstance(p, int) or p is None:
        return None
    try:
        s = os.fsdecode(os.fspath(p))
    except TypeError:
        return None
    if s.startswith("file:"):   # sqlite mở theo dạng địa chỉ tệp
        s = s[5:].split("?", 1)[0]
    if not s or s == ":memory:":
        return None
    a = os.path.normcase(os.path.abspath(s))
    return s if a == DULIEU_MACDINH or a.startswith(DULIEU_MACDINH + os.sep) else None


def _bai_dang_chay() -> str:
    import unittest
    f = sys._getframe(2)
    while f is not None:
        o = f.f_locals.get("self")
        if isinstance(o, unittest.TestCase):
            return o.id()
        f = f.f_back
    return f"{_DANG[0] or '(ngoài bài kiểm: lúc nạp tệp)'} (luồng nền)"


_DANG = [""]   # bài đang chạy, cho lần ghi từ luồng nền (không thấy bài trên ngăn xếp)


def _boc_run():
    import unittest
    goc = unittest.TestCase.run
    if getattr(goc, "_igm360", False):
        return

    def run(self, result=None):
        _DANG[0] = self.id()
        return goc(self, result)
    run._igm360 = True
    unittest.TestCase.run = run


GOI_NPM_THAT: list[tuple[str, str]] = []   # (bài kiểm, lệnh): bài kiểm không được chạy npm thật (Y46, QĐ263)


def _dau_lenh(lenh) -> str | None:
    """Tệp chạy của 01 lần Popen: phần tử đầu danh sách (giữ nguyên, kể cả đường có dấu cách), hoặc chữ đầu của dòng lệnh
    Windows đã ghép (đối số gốc là chuỗi)."""
    tu_ds = isinstance(lenh, (list, tuple))
    if tu_ds and lenh:
        lenh = lenh[0]
    if not isinstance(lenh, (str, bytes, os.PathLike)):
        return None
    s = os.fsdecode(os.fspath(lenh)).strip()
    # CDA SOAT-MOC-AI N-MOC-1: chỉ cắt khi đối số gốc là chuỗi (Windows đã ghép thành 01 dòng lệnh); phần tử lấy từ danh sách
    # là đường nguyên vẹn – cắt ở dấu cách làm lọt CLI thật nằm trong thư mục có dấu cách (C:/Users/<tên có dấu cách>/…)
    if not tu_ds and isinstance(lenh, (str, bytes)) and (" " in s or s.startswith('"')):
        s = s[1:].split('"', 1)[0] if s.startswith('"') else s.split(" ", 1)[0]
    return s


def _la_npm(lenh) -> str | None:
    s = _dau_lenh(lenh)
    ten = os.path.basename(s).lower() if s else ""
    return ten if ten.split(".")[0] in ("npm", "npx") else None


# SUA-MOC-AI (CDA SOAT-T803 điểm 1, CPO 05/12/2026): bài kiểm không được chạy CLI AI thật (luật AGENTS.md kiemthu mục 3).
GOI_AI_THAT: list[tuple[str, str]] = []   # (bài kiểm, tên tệp chạy)
TEN_AI_THAT = ("claude", "codex")         # tên CLI AI thật, bỏ đuôi (.exe, .cmd…)


def _la_ai(lenh) -> str | None:
    """Tên CLI AI thật nếu lần chạy gọi tên trong TEN_AI_THAT: tên trần (tìm theo PATH) luôn tính, kể cả máy không cài;
    đường tệp thì tính khi tệp có thật và nằm ngoài thư mục tạm, ngoài `kiemthu` (CLI giả của bài kiểm nằm ở 02 chỗ đó).
    Đường không có trên máy thì không chạy được gì: không tính."""
    s = _dau_lenh(lenh)
    ten = os.path.basename(s).lower() if s else ""
    if ten.split(".")[0] not in TEN_AI_THAT:
        return None
    if not os.path.dirname(s):
        return ten
    import tempfile
    a = os.path.normcase(os.path.abspath(s))
    for g in (tempfile.gettempdir(), os.path.dirname(os.path.abspath(__file__))):
        g = os.path.normcase(os.path.abspath(g))
        if a.startswith(g + os.sep):
            return None
    return ten if os.path.exists(s) else None


def _moc(su_kien: str, doi_so: tuple) -> None:
    if _TRONG[0]:
        return
    if su_kien == "subprocess.Popen":   # (executable, args, cwd, env): ghi lại trước khi hệ điều hành chạy
        _TRONG[0] = True
        try:
            ten = _la_npm(doi_so[1] if len(doi_so) > 1 else None) or _la_npm(doi_so[0] if doi_so else None)
            if ten:
                GOI_NPM_THAT.append((_bai_dang_chay(), ten))
            ai = _la_ai(doi_so[1] if len(doi_so) > 1 else None) or _la_ai(doi_so[0] if doi_so else None)
            if ai:
                GOI_AI_THAT.append((_bai_dang_chay(), ai))
        except Exception:  # noqa: BLE001
            pass
        finally:
            _TRONG[0] = False
        return
    if su_kien == "open":
        duong, che_do, co = (tuple(doi_so) + (None, None, None))[:3]
        ghi = (isinstance(che_do, str) and any(c in che_do for c in "wax+")) or (isinstance(co, int) and co & _GHI_CO)
        vi_tri = (0,) if ghi else ()
    else:
        vi_tri = _SU_KIEN.get(su_kien, ())
    if not vi_tri:
        return
    _TRONG[0] = True
    try:
        for i in vi_tri:
            if i < len(doi_so):
                s = _trong_dulieu(doi_so[i])
                if s:
                    GHI_DULIEU_THAT.append((_bai_dang_chay(), su_kien, s))
    except Exception:  # noqa: BLE001 - móc kiểm không được làm hỏng bài
        pass
    finally:
        _TRONG[0] = False


if not getattr(sys, "_igm360_moc_dulieu", False):
    sys.addaudithook(_moc)
    sys._igm360_moc_dulieu = True
    _boc_run()

# G14 dò chung (L01-0110, L02-0110 – QA lượt A 0.11.0; QĐ681 (4)): ảnh sản phẩm đặt CLAUDE_CONFIG_DIR, CODEX_HOME (Dockerfile
# 92, QĐ173). Bài nào không bỏ biến thì CLI giả (tiến trình con – móc kiểm ở trên không thấy) ghi vào thư mục đăng nhập thật.
# Chụp danh sách tệp 02 thư mục "canh" lúc nạp bộ bài; bài cuối test_zz so lại → phải 0 tệp mới.
# CLAUDE_CONFIG_DIR chưa đặt (máy GitHub, máy anh) → trỏ vào 01 thư mục tạm để máy GitHub cũng bắt được (mã sản phẩm không
# đọc biến này); CODEX_HOME chỉ canh khi đã đặt sẵn (mã sản phẩm đọc biến này – congai.py – nên không tự đặt).
def _chup_tep(goc: str) -> set[str]:
    try:
        return {os.path.relpath(os.path.join(d, t), goc) for d, _c, ds in os.walk(goc) for t in ds}
    except OSError:
        return set()


THUMUC_CANH: dict[str, tuple[str, set[str]]] = {}   # tên biến → (thư mục, tệp có lúc nạp)
# RAC-TAM (CPO 29/11): thư mục igm360_* có trong thư mục tạm lúc nạp – bài test_zz so lại, phải 0 thư mục mới còn sót
import tempfile as _tf
TAM_IGM_LUC_NAP: set[str] = {t for t in os.listdir(_tf.gettempdir()) if t.startswith("igm360_")}
THUMUC_CANH_TU_TAO: str | None = None   # thư mục canh do chính bộ bài tạo → tự xóa khi tiến trình thoát (atexit)
if not getattr(sys, "_igm360_canh", False):
    sys._igm360_canh = True
    if not os.environ.get("CLAUDE_CONFIG_DIR"):
        import atexit
        import shutil as _sh
        os.environ["CLAUDE_CONFIG_DIR"] = THUMUC_CANH_TU_TAO = _tf.mkdtemp(prefix="igm360_canh_claude_")
        atexit.register(_sh.rmtree, THUMUC_CANH_TU_TAO, True)   # RAC-TAM: trước đây mỗi lần nạp bỏ lại 01 thư mục rỗng
    for _b in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"):
        if os.environ.get(_b):
            THUMUC_CANH[_b] = (os.environ[_b], _chup_tep(os.environ[_b]))
