"""Điểm vào máy chủ IGM360.

Màn hình dựng đúng bản vẽ đã duyệt (QĐ79, QĐ88): ngày 04 có màn 01, 02, 09.
Khi khởi động: tạo hoặc nâng 07 file dữ liệu, tạo tài khoản chủ từ .env (lần đầu), ghi thông số
mặc định, ghi lịch sử bản đang chạy, rồi bật lịch chạy nền (đo máy, sao lưu).
Đặt IGM360_LICH=tat để tắt lịch (dùng khi chạy bài kiểm).
Trang tài liệu tự sinh của FastAPI (/docs, /redoc, /openapi.json) tắt hẳn.
"""
import asyncio
import contextlib
import logging
import os
import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from maychu.dulieu import khoitao
from maychu.hethong import antoan, capnhat
from maychu.hethong.caidat import thongso
from maychu.hethong.taikhoan import nguoidung
from maychu.web import api

THUMUC_GOC = Path(__file__).resolve().parent.parent


def doc_phienban() -> str:
    """Đọc số phiên bản từ tệp VERSION ở gốc mã."""
    try:
        return (THUMUC_GOC / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "chưa rõ"


PHIENBAN = doc_phienban()


@contextlib.asynccontextmanager
async def vongdoi(_app: FastAPI):
    viec = None
    from maychu.hethong import tiendo
    cua_luot = tiendo.vao_ban_moi(PHIENBAN)   # QĐ251: lượt cập nhật lên đúng bản này → bước 7 nâng lược đồ
    try:
        khoitao.tao_het(bao=(lambda i, n: tiendo.chi_tiet("nang", None, da=i, tong=n, xong=i == n)) if cua_luot else None)
    except Exception as e:  # noqa: BLE001 - 0.7.9 lớp 2: nâng dữ liệu không thành → chế độ an toàn, không khởi động lại mãi
        antoan.vao_an_toan(e)
        if cua_luot:
            tiendo.loi("an_toan")
    if not antoan.CHE_DO["an_toan"]:
        nguoidung.tao_quantri_tu_env()
        thongso.khoi_tao()
        capnhat.ghi_khoi_dong()
        try:   # QĐ264 (Y46): lên bản mới hơn bản đã quay về thì công cụ AI tự nâng lại
            from maychu.hethong.mohinh import nangcli
            nangcli.mo_lai_neu_len_ban_moi(capnhat.ban_dang_chay())
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("mở lại tự nâng công cụ AI lỗi")
        try:   # 0.11.1 T10-11b: cuộc gọi giọng còn 'dang_goi' do máy chủ tắt giữa cuộc → 'loi' (không chặn tua lại mãi)
            from maychu.hethong.giong import goi as giong_goi
            giong_goi.don_cuoc_treo()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("dọn cuộc gọi giọng treo lỗi")
        try:   # QĐ279 (PTD-15 6.2 điểm 3): dọn 01 lần tệp sao lưu đã dồn, dòng chờ mất tệp; chạy lại không đổi gì
            from maychu.dulieu import saoluu
            saoluu.don_khi_khoidong()
        except Exception:  # noqa: BLE001 - dọn lỗi không chặn khởi động
            import logging
            logging.getLogger(__name__).exception("dọn tệp sao lưu lúc khởi động lỗi")
        try:   # 0.12.1a T121a-03 (K8, K10): chỉ mục bộ não khớp thư mục `sources/`; dấu chỉ mục cũ (khôi phục) → dựng hết
            from maychu.dulieu import chimuc, kho
            kho.don_khoi_dong()   # T121a-06 S2: H16 kho `cho` / `dang` → `loi`, xóa tệp tạm kho
            from maychu.hethong import congnap
            congnap.don_khoi_dong()   # 0.12.8 T128-02: lô `dangdoc` → `moi`, tệp đẩy Drive dở → `loi`
            kho.go_bu()           # 0.12.4 T124-09 (QĐ835 (d)): tài liệu kho còn lại của thư mục đã xóa → gỡ bù
            chimuc.dung_lai_het()
        except Exception:  # noqa: BLE001 - dựng chỉ mục lỗi không chặn khởi động (dựng lại ở lần nạp kế)
            import logging
            logging.getLogger(__name__).exception("dựng chỉ mục bộ não lúc khởi động lỗi")
        try:   # Y50 (QĐ301): đổi 02 chữ dấu kiểu cũ đã lưu (05 điều kiện CDA); lỗi không chặn khởi động
            from maychu.dulieu import doidau
            doidau.doi_khi_khoidong()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("đổi chữ dấu kiểu mới lúc khởi động lỗi")
        try:   # N0 (QĐ344): lượt trò chuyện bị cắt do khởi động lại → đối chiếu, 01 tin báo (QĐ352), đóng G02
            from maychu.hethong.mohinh import luot
            luot.don_khi_khoidong()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("đóng lượt trò chuyện dở lúc khởi động lỗi")
        try:   # 0.11.0 PD89 (QĐ705-DL (b)): bỏ mặc định riêng của Trò chuyện AI 01 lần; lỗi không chặn khởi động
            from maychu.hethong.mohinh import danhmuc_mohinh
            danhmuc_mohinh.bo_macdinh_trochuyen()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("bỏ mặc định Trò chuyện AI lúc khởi động lỗi")
        try:   # 0.11.0 P19 PD99 (C5b): bản Claude Code trong gói chưa có kết quả bộ thử E1–E8 → chạy 01 lần trong NỀN
            # (chỉ khi lịch bật – `nangcli.thu_defer_duoc`); lỗi không chặn khởi động
            from maychu.hethong.mohinh import nangcli
            nangcli.chay_defer_khi_khoidong()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("bộ thử ghi tệp lúc khởi động lỗi")
        if os.environ.get("IGM360_LICH", "bat") != "tat":
            from maychu.hethong.giamsat import lich
            viec = asyncio.create_task(lich.chay_mai())
        antoan.bao_quay_ve_loi()   # Y38c R1, R3: lệnh chạy không trả được dữ liệu / bản trước hỏng → ghi F04
        from maychu.hethong.giamsat import thongbao
        thongbao.quet_quayve_loi()   # Y38d: tin chuông đỏ khi quay về hỏng
        if viec is not None and antoan.can_kiem():   # 0.7.9 lớp 4: bản mới lần đầu chạy → kiểm 06 điểm (chạy nền, không chặn
            # khởi động). Chỉ khi lịch chạy nền bật (máy chủ thật): bài kiểm tắt lịch nên không bao giờ chạm CLI của máy kiểm.
            # Y38c R6: chờ 30 giây rồi chấm điểm lịch theo việc lịch còn chạy thật
            if cua_luot:
                tiendo.sang("kiem", None, da=0, tong=6)   # QĐ251 bước 8: điểm k/06
            asyncio.get_running_loop().run_in_executor(None, antoan.kiem_sau_khi_chay, viec)
        elif cua_luot:
            tiendo.xong(PHIENBAN)   # không chạy kiểm (lịch tắt): lượt kết thúc sau bước 7
    try:
        yield
    finally:
        if viec:
            viec.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await viec
        try:   # 0.11.0 T10-11a: dừng mọi app-server gọi giọng (cả nhóm tiến trình); lỗi không chặn tắt máy chủ
            from maychu.hethong.giong import goi as giong_goi
            giong_goi.dung_het()
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("dừng app-server gọi giọng lỗi")


app = FastAPI(title="IGM360", version=PHIENBAN, docs_url=None, redoc_url=None, openapi_url=None, lifespan=vongdoi)


@app.exception_handler(RequestValidationError)
async def _loi_khuon(_, e: RequestValidationError) -> JSONResponse:
    """422: như mặc định của FastAPI nhưng bỏ `input`, `ctx` – không gửi trả lại phần người dùng vừa gửi (có thể có mật khẩu)."""
    return JSONResponse({"detail": [{k: x[k] for k in ("type", "loc", "msg") if k in x} for x in e.errors()]}, status_code=422)


@app.get("/suckhoe")
def suckhoe() -> dict:
    """Máy chủ còn chạy. Không trả số đo máy ra ngoài mạng."""
    return {"trangthai": "chay", "phienban": PHIENBAN, **({"an_toan": True} if antoan.CHE_DO["an_toan"] else {})}


GIAODIEN = Path(__file__).resolve().parent / "web" / "giaodien"
app.include_router(api.router)
app.mount("/tainguyen", StaticFiles(directory=GIAODIEN), name="tainguyen")


@app.middleware("http")
async def kiem_ten_mien(request, call_next):
    """QĐ656: lời qua cổng HTTPS mang tên lạ (không phải tên gốc, tên riêng đang lưu) → 421 + 01 dòng chữ QĐ657 (6)."""
    from maychu.hethong.caidat import tenmien
    # scope["path"] (đường Starlette dùng để tìm trang), không dùng đường của request.url – url dựng lại từ tiêu đề Host nên
    # Host lạ có thể làm đường lệch (bài học CDA phiếu 16 mục 9.43, PYSEC-2026-161)
    if tenmien.can_chan(request.scope["path"], request.headers):
        return HTMLResponse(tenmien.trang_421(), status_code=421)
    return await call_next(request)


@app.middleware("http")
async def che_do_an_toan(request, call_next):
    """0.7.9 lớp 2: ở chế độ an toàn chỉ mở đăng nhập và Cài đặt › Cập nhật; đường khác trả câu báo."""
    if antoan.CHE_DO["an_toan"] and not antoan.duoc_mo(request.scope["path"]):   # scope, không theo Host (CDA 9.43)
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": antoan.CHU["an_toan_chan"], "an_toan": True}, status_code=503)
    return await call_next(request)


# 0.11.0 P19 PD83, PD84 (QĐ709 (3), QĐ710 cách A; PTD-22 4.7b T4, 5.3, K3): 01 danh sách đường tự đặt CSP / X-Frame-Options
# riêng (A36 tải tệp AI tạo: CSP `sandbox`; A37 xem trang trong khung cách ly: CSP 5.3 + SAMEORIGIN) – lớp giữa không đè.
DUONG_DAU_RIENG = (re.compile(r"/api/trochuyen/tin/[^/]+/(?:tep|xem)/[^/]+"),
                   re.compile(r"/api/congnap/lo/[^/]+/tai"),   # 0.12.8 T128-02: tải bản gốc Cổng nạp – CSP `sandbox`
                   re.compile(r"/s/[^/]+"),   # 0.11.0 P15 PD52 (CDA N-C6-1): trang công khai link chia sẻ – CSP `sandbox` riêng
                   re.compile(r"/s/[^/]+/(?:tep|xem)/[^/]+"))   # T6-04 (CDA phiếu 23 mục 26): tải / xem tệp trên trang công khai


@app.middleware("http")
async def dau_bao_ve(request, call_next):
    """Không cho trang khác nhúng IGM360, không đoán kiểu tệp, không gửi địa chỉ trang đi nơi khác."""
    res: Response = await call_next(request)
    rieng = any(m.fullmatch(request.scope["path"]) for m in DUONG_DAU_RIENG)
    if not (rieng and "x-frame-options" in res.headers):
        res.headers["X-Frame-Options"] = "DENY"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Referrer-Policy"] = "no-referrer"
    if request.scope["path"].startswith("/tainguyen/"):
        # Y17 (b): trình duyệt luôn hỏi lại máy chủ (không đổi thì trả 304), không tự giữ app.js cũ sau khi cập nhật
        res.headers["Cache-Control"] = "no-cache"
    if not (rieng and "content-security-policy" in res.headers):
        res.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                  "img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'")
    return res


# Y17 (b): đường tệp mã giao diện gắn số bản (`?v=`), cập nhật xong trình duyệt buộc tải tệp mới ngay lần mở đầu.
TRANG_CHINH = (GIAODIEN / "index.html").read_text(encoding="utf-8").replace(
    'src="/tainguyen/icon.js"', f'src="/tainguyen/icon.js?v={PHIENBAN}"').replace(
    'src="/tainguyen/app.js"', f'src="/tainguyen/app.js?v={PHIENBAN}"').replace(
    'src="/tainguyen/chedo.js"', f'src="/tainguyen/chedo.js?v={PHIENBAN}"')   # QĐ562: chế độ màu


@app.get("/tls-check")
def tls_check(request: Request, domain: str = "") -> JSONResponse:
    """QĐ634: cổng gác Caddy On-Demand TLS. 200 chỉ khi tên = tên miền riêng đã lưu VÀ lời hỏi đi thẳng từ Caddy
    (không có tiêu đề chuyển tiếp); còn lại 403. Đừng đổi đường này (Caddy `ask` gọi đúng đường) và đừng thêm đường
    "bắt tất cả" trả 200: bản quay về không có đường này thì Caddy nhận 404, không cấp chứng chỉ (CDA PTD-20 mục 4 điểm 3)."""
    from maychu.hethong.caidat import tenmien
    if tenmien.cho_cap(domain, request.headers):
        return JSONResponse({"ok": True})
    return JSONResponse({"ok": False}, status_code=403)


@app.get("/")
def trang_chinh() -> HTMLResponse:
    return HTMLResponse(TRANG_CHINH, headers={"Cache-Control": "no-store"})


@app.get("/s/{khoa}", include_in_schema=False)
def trang_chiase(khoa: str, request: Request) -> Response:
    """0.11.0 P15 PD52 (QĐ439, F09 – `maychu/web/AGENTS.md` mục 3): trang công khai link chia sẻ, miễn đăng nhập, chỉ đọc; máy chủ
    dựng HTML 0 script; CSP `sandbox` riêng (N-C6-1), `noindex`; máy tìm kiếm / máy AI → 403; link lạ / thu hồi / cuộc ở mục
    Đã xóa → 404; chế độ an toàn chặn ở lớp `che_do_an_toan` (`/s/` không nằm trong đường mở)."""
    from maychu.hethong.mohinh import chiase
    dau = {"Content-Security-Policy": chiase.CSP, "X-Robots-Tag": chiase.ROBOTS, "X-Frame-Options": "DENY",
           "Cache-Control": "no-store"}
    ua = request.headers.get("user-agent", "")
    if chiase.la_may_chan(ua, request.headers.get("signature-agent")):
        return Response("403", status_code=403, media_type="text/plain", headers=dau)
    try:   # QA KT-0110-C6A-03: lỗi dựng trang → 500 vẫn đủ no-store / CSP / noindex (không để lớp lỗi chung trả thiếu đầu báo)
        hang = chiase.tim_cong_khai(khoa)
        if not hang:
            return HTMLResponse(chiase.trang_khong_co(), status_code=404, headers=dau)
        html = chiase.trang(hang)   # dựng trang TRƯỚC, đếm SAU: bộ đếm lỗi không bao giờ làm hỏng trang (CDA mục 22 N-C6a-1)
    except Exception:   # noqa: BLE001
        logging.getLogger(__name__).exception("dựng trang link chia sẻ lỗi")
        return Response("500", status_code=500, media_type="text/plain", headers=dau)
    if "prefetch" not in (request.headers.get("sec-purpose", "") + request.headers.get("purpose", "")).lower():
        try:
            chiase.dem_xem(hang, api._ip(request), ua, request.cookies.get(api.COOKIE))
        except Exception:   # noqa: BLE001 – khóa chủ lỗi, Bot bận… chỉ mất 01 lượt đếm
            logging.getLogger(__name__).warning("đếm lượt xem link chia sẻ lỗi", exc_info=True)
    return HTMLResponse(html, headers=dau)


def _tep_chiase(khoa: str, k: str, request: Request, xem: bool) -> Response:
    """T6-04 (QĐ731; CDA phiếu 23 mục 26): tải / xem tệp số `k` của trang công khai – miễn đăng nhập, chỉ đọc; 0 F04, 0 đếm lượt
    tải (CPO QD731-PT-TL). Tải như A36; xem như A37 (CSP_XEM_TRANG / CSP_XEM_SVG, no-referrer). Mọi phản hồi có no-store, noindex."""
    from maychu.hethong.mohinh import chiase, trochuyen
    dau = {"X-Robots-Tag": chiase.ROBOTS, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY"}
    loi = {**dau, "Content-Security-Policy": chiase.CSP}
    if chiase.la_may_chan(request.headers.get("user-agent", ""), request.headers.get("signature-agent")):
        return Response("403", status_code=403, media_type="text/plain", headers=loi)
    try:
        t = chiase.tep_cong_khai(khoa, k, xem)
    except trochuyen.LoiDuyet as e:
        chu = trochuyen.CHU_TEP_DA_DON if e.ma == "da_don" else trochuyen.CHU_TEP_QUA_LON.replace("{n}", api._so_mb(e.co or 0)) \
            if e.ma == "qua_lon" else chiase.CHU["khong_ton_tai"]
        return Response(chu, status_code=413 if e.ma == "qua_lon" else 404, media_type="text/plain; charset=utf-8", headers=loi)
    except Exception:   # noqa: BLE001
        logging.getLogger(__name__).exception("tệp link chia sẻ lỗi")
        return Response("500", status_code=500, media_type="text/plain", headers=loi)
    if not xem:
        from fastapi.responses import FileResponse
        return FileResponse(t["duong"], media_type="application/octet-stream", headers={
            **dau, "Content-Disposition": api.ten_tai_ve(t["ten"]), "Content-Security-Policy": "sandbox"})
    than = t["duong"].read_bytes()
    if t["loai"] == "anh":
        return Response(than, media_type="image/svg+xml", headers={**dau, "Content-Security-Policy": api.CSP_XEM_SVG})
    return Response(than, media_type="text/html; charset=utf-8", headers={
        **dau, "Content-Security-Policy": api.CSP_XEM_TRANG, "Referrer-Policy": "no-referrer"})


@app.get("/s/{khoa}/tep/{k}", include_in_schema=False)
def tai_tep_chiase(khoa: str, k: str, request: Request) -> Response:
    return _tep_chiase(khoa, k, request, False)


@app.get("/s/{khoa}/xem/{k}", include_in_schema=False)
def xem_tep_chiase(khoa: str, k: str, request: Request) -> Response:
    return _tep_chiase(khoa, k, request, True)

