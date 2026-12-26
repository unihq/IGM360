"""Đường gọi cho màn 01 Đăng nhập, 02 Khung và menu, 09 Cài đặt (ngày 04), két khóa và màn 11 Nguồn dữ liệu (ngày 05).

Bảo vệ: mã phiên ở cookie HttpOnly, SameSite=Strict, Secure; mọi lệnh ghi phải có header X-IGM360
(trang web khác không gửi được header này). Chặn đoán mật khẩu theo địa chỉ IP thật, phiên 30 ngày (QĐ90).
"""
import asyncio
import functools
import json
import logging
import os
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool, StrictInt, StrictStr, model_validator

from maychu.dulieu import muigio
from maychu.dulieu import bomachung, hoso, ketnoi
from maychu.hethong import baocao, capnhat, caugo, congnap, doctep, donggoc, napghi, tygia
from maychu.hethong.caidat import linhvat, menu_linhvat, tenmien, thongso
from maychu.hethong.giong import doc as giongdoc
from maychu.hethong.kekhoa import kho
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import congai, dangnhap_goi, danhmuc_mohinh, docchu, goiy, kynang, luot, madaihan, quytac, trochuyen
from maychu.hethong.nhatky import ghi as ghi_f04
from maychu.hethong.taikhoan import nguoidung, phien, quyen
from maychu.ketnoi import drive

COOKIE = "igm360_phien"


def _hs(p: dict | None) -> dict:
    """QĐ598 (PD09): hồ sơ xưng hô của người đang gọi – chỉ dùng để ghép CHỮ CỐ ĐỊNH có mẫu tại đúng chỗ sinh câu;
    nội dung tin, tên cuộc, thân tệp quy tắc / kỹ năng không qua `hoso.ghep_xungho`."""
    return hoso.cua_nguoidung(p["nguoidung_id"]) if p else dict(hoso.MAC_DINH)


router = APIRouter(prefix="/api")


def _an_toan(request: Request) -> None:
    if request.method != "GET" and request.headers.get("x-igm360") != "1":
        raise HTTPException(403, "Thiếu dấu của trang IGM360")


def can_dang_nhap(request: Request) -> dict:
    _an_toan(request)
    p = phien.tim(request.cookies.get(COOKIE))
    if not p:
        raise HTTPException(401, "Chưa đăng nhập")
    _dung_nguoi(request, p)
    return p


KIEM_NGUOI = "/api/congnap/"   # 0.12.9 (QĐ905): đường này và mọi đường dưới nó, kể cả đường thêm sau


def _dung_nguoi(request: Request, p: dict) -> None:
    """0.12.9 T129-A2 (QĐ905): trang đang mở cho người A mà phiên của trình duyệt đã là người B → 409, trước khi đọc thân.
    Đầu báo `X-IGM360-Nguoi` chỉ để so; người thực hiện luôn lấy từ phiên. GET thiếu đầu báo vẫn cho đọc (thẻ tải tệp)."""
    if not (request.scope["path"] + "/").startswith(KIEM_NGUOI):
        return
    ten = unquote(request.headers.get("x-igm360-nguoi") or "")
    if ten == p["ten_dangnhap"] or (request.method == "GET" and not ten):
        return
    ghi_f04(congnap.LOAI, "khac_nguoi", f"{request.method} {getattr(request.scope.get('route'), 'path', KIEM_NGUOI)}",
            ketqua="bichan", nguoi_id=p["nguoidung_id"])
    raise HTTPException(409, {"loi": "khac_nguoi"})


def _dat_cookie(res: Response, ma: str) -> None:
    res.set_cookie(COOKIE, ma, httponly=True, samesite="strict", path="/", max_age=phien.NGAY_TOIDA * 86400,
                   secure=os.environ.get("IGM360_COOKIE_SECURE", "1") != "0")


def _ip(request: Request) -> str:
    """Địa chỉ thật: uvicorn chỉ tin X-Forwarded-For từ cổng HTTPS (biến FORWARDED_ALLOW_IPS)."""
    return request.client.host if request.client else "khong_ro"


def _loi_dangnhap(kq: dict):
    if kq["loi"] == "khoa":
        raise HTTPException(429, {"loi": "khoa", **kq["khoa"]})
    raise HTTPException(400, {"loi": kq["loi"], "con_lai": kq.get("con_lai")})


class DangNhap(BaseModel):
    ten: str
    matkhau: str


class Ma2Lop(BaseModel):
    ma_tam: str
    ma: str


class SuaThongSo(BaseModel):
    giatri: str = ""
    hieuluc_tu: str
    ghichu: str = ""


class DoiMatKhau(BaseModel):
    cu: str
    moi: str
    nhap_lai: str


class MaCu(BaseModel):
    ma: str


class CheDoCapNhat(BaseModel):
    che_do: str = "cho"
    van_capnhat: bool = False   # QĐ218 dòng 34: anh bấm "Vẫn cập nhật" khi Drive chưa kết nối


class TiepTuc(BaseModel):
    van: bool = False


@router.post("/dangnhap")
def dang_nhap(body: DangNhap, request: Request, response: Response):
    _an_toan(request)
    kq = nguoidung.buoc_matkhau(body.ten.strip(), body.matkhau, _ip(request),
                                thietbi=phien.thietbi_tu(request.headers.get("user-agent")))
    if "loi" in kq:
        _loi_dangnhap(kq)
    if kq.get("buoc") == "vao":   # QĐ390: 02 lớp đang tắt → tạo phiên, đặt cookie ngay; không trả mã phiên
        _dat_cookie(response, kq.pop("ma_phien"))
    return kq


@router.post("/dangnhap/ma2lop")
def dang_nhap_ma(body: Ma2Lop, request: Request, response: Response):
    _an_toan(request)
    kq = nguoidung.buoc_ma2lop(body.ma_tam, body.ma, phien.thietbi_tu(request.headers.get("user-agent")), _ip(request))
    if "loi" in kq:
        _loi_dangnhap(kq)
    _dat_cookie(response, kq["ma_phien"])
    return {"ok": True}


@router.post("/dangxuat")
def dang_xuat(response: Response, p: dict = Depends(can_dang_nhap)):
    phien.thu_hoi(p["nguoidung_id"], phien_id=p["phien_id"])
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/toi")
def toi(p: dict = Depends(can_dang_nhap)):
    h = _hs(p)   # PD09 (QĐ598): giao diện thay mẫu xưng hô bằng `xh()`
    return {**nguoidung.thong_tin(p["nguoidung_id"]), "phien_id": p["phien_id"], "het_luc": p["het_luc"],
            "muigio": thongso.doc_mot(muigio.TEN, muigio.MAC_DINH),   # QĐ636: giao diện hiện giờ theo múi đã chọn
            "goi": h["goi"], "xung": h["xung"]}


@router.post("/phien/giahan")
def gia_han(p: dict = Depends(can_dang_nhap)):
    """Nút "Ở lại": mỗi lần gọi đã tính là có thao tác; hạn tối đa 30 ngày không đổi."""
    return {"het_luc": p["het_luc"]}


@router.post("/phien/thuhoi_khac")
def thu_hoi_khac(p: dict = Depends(can_dang_nhap)):
    return {"so": phien.thu_hoi(p["nguoidung_id"], tru_id=p["phien_id"])}


@router.get("/demso")
def dem_so(p: dict = Depends(can_dang_nhap), mo: int = 0):
    """Số trên menu và chuông (màn 02). Chuông bước 1 (QĐ165, Z7b): dòng D03 còn mở qua 01 hàm lọc quyền,
    số = dòng tạo sau mốc đọc. Giao diện hỏi lại mỗi 60 giây (không hỏi kho). `mo=1` (anh mở chuông, QĐ174):
    dò bản mới trước, kết quả còn mới (dưới 05 phút) thì không hỏi kho."""
    if mo:
        try:
            thongbao.quet_banmoi()
        except Exception:   # lỗi dò bản mới không được làm hỏng chuông
            pass
    cn = ketnoi.mo("Dulieu_Chinh")
    try:
        cuacho = cn.execute("SELECT count(*) FROM cuacho WHERE trangthai IN ('moi', 'choduyet')").fetchone()[0]
    finally:
        cn.close()
    tb = thongbao.danh_sach(p["nguoidung_id"])
    try:
        tamtat = thongso.cong_tac_bat("chuong_tamtat")   # QĐ551
    except Exception:   # noqa: BLE001 - đọc cờ lỗi thì coi như chưa tạm tắt (vẫn báo – an toàn hơn im)
        tamtat = False
    return {"cuacho": cuacho, "thongbao": tb["ds"], "so_moi": tb["so_moi"], "ket_ai": 0,
            "tamtat": tamtat, "ban": capnhat.ban_dang_chay()}   # QĐ553 (3): chân bảng có số bản


@router.post("/thongbao/dochet")
def doc_het_thongbao(p: dict = Depends(can_dang_nhap)):
    """Nút "Đọc hết": đặt mốc đọc = lúc bấm (QĐ165); không đổi trạng thái cảnh báo, kể cả tin sự kiện (CPO TIN-TM-MG-SUA)."""
    return {"moc_doc": thongso.dat_moc_doc(nguoi=p["nguoidung_id"])}


# Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/main.py
# `/inbox/read` 20873–20886 – viết lại (0.11.2 T11-01; QĐ794).
@router.post("/thongbao/doc")
async def doc_mot_thongbao(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.2 T11-01 (QĐ794; như `/inbox/read` 01 tin của mã nguồn bên thứ ba – tailieu/Songuongoc.md): bấm 01 tin ở chuông →
    ghi đã đọc tin đó vào D05 cho người bấm. Thân {id: mã tin 26 ký tự} (> 1 KB / không phải JSON / id sai → 400 sai_than);
    tin người đó không thấy → 404 khong_co (không lộ tin có tồn tại); 200 {ok, so_moi}. Mọi người đã đăng nhập; "Đọc hết" giữ."""
    than = await _than_nho(request)
    ma = than.get("id") if isinstance(than, dict) else None
    if not isinstance(ma, str) or len(ma) != 26:
        return _loi_goi("sai_than", 400)
    kq = await asyncio.to_thread(thongbao.doc_1, ma, p["nguoidung_id"])
    return kq if kq is not None else _loi_goi("khong_co", 404)


@router.get("/thongso")
def doc_thongso(p: dict = Depends(can_dang_nhap)):
    from maychu.ketnoi import drive
    try:
        noi = drive.dang_noi()
    except Exception:  # noqa: BLE001
        noi = False
    kq = {**thongso.doc_het(xungho=_hs(p)), "drive_noi": noi}   # QĐ278 Z21 dòng 2: bật mà chưa nối thì hiện dòng nhắc
    nhac = quytac.nhac_muc()   # QĐ717 – Q26: mức báo > mức không nhận → dòng nhắc dưới 02 dòng (không chặn lưu)
    if nhac:
        kq["nhac_quytac"] = nhac
    return kq


@router.get("/thongso/{ten}/lichsu")
def lichsu_thongso(ten: str, p: dict = Depends(can_dang_nhap)):
    return thongso.lich_su(ten)


class GatCongTac(BaseModel):
    bat: bool


class LoaiThongBao(BaseModel):
    loai: str
    bat: bool


class Tran5Gio(BaseModel):
    tran: str | None = None


@router.get("/thongbao/loai")
def loai_thong_bao(p: dict = Depends(can_dang_nhap)):
    """Ngăn Thông báo (QĐ553 (5), QĐ664, QĐ665): mọi loại trong bảng LOAI – mức, icon, đang tắt; 08 loại đỏ luôn báo."""
    tat = thongso.doc_loai_tat()
    return {"ds": [{"loai": k, "muc": v[0], "icon": v[1], "tat": k in tat and v[0] != "do", "luon": v[0] == "do"}
                   for k, v in thongbao.LOAI.items()],
            "tamtat": thongso.cong_tac_bat("chuong_tamtat")}


@router.post("/thongbao/loai")
def dat_loai_thong_bao(body: LoaiThongBao, p: dict = Depends(can_dang_nhap)):
    kq = thongso.dat_loai_tat(body.loai, body.bat, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    if kq.get("doi"):
        ghi_f04("thongso", "loai_thongbao", f"{body.loai} → {'bật' if body.bat else 'tắt'}", nguoi_id=p["nguoidung_id"])
    return kq


@router.get("/mucdung")
def muc_dung(nguon: str | None = None, p: dict = Depends(can_dang_nhap)):
    """Ngăn Mức dùng (QĐ564 B): hạn mức gói, cửa sổ 05 giờ, đỉnh 60 ngày, token theo giờ (múi ③), giờ bận 07 ngày, tiền tháng (②)."""
    from maychu.hethong.mohinh import mucdung
    return {**mucdung.tong_hop(nguon=nguon or None), "ty_gia_usd": tygia.gia_usd_chinh()}   # H11 (QĐ122): đồng Việt tham khảo lúc hiện


@router.get("/mucdung/truoc_sau")
def muc_dung_truoc_sau(p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-14 (QĐ785, QĐ564; CDA E1–E9): token vào 07 ngày trước / sau mốc cập nhật 0.11.0 – chỉ đọc, chỉ Chủ (E7;
    vai trò khác 403 {ma: chi_chu}). Đường riêng, không đổi hợp đồng `GET /mucdung`. Chưa đủ 07 ngày: chỉ mốc + N/07."""
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})
    from maychu.hethong.mohinh import truocsau
    return truocsau.tinh()


@router.post("/mucdung/tran")
def dat_tran_5gio(body: Tran5Gio, p: dict = Depends(can_dang_nhap)):
    """QĐ564: mức trần cửa sổ 05 giờ (token) ở ngăn Mức dùng; trống = so với đỉnh 60 ngày. Ghi F04."""
    cu = thongso.doc_tran_5gio()
    kq = thongso.dat_tran_5gio(body.tran, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    if kq.get("doi"):
        ghi_f04("thongso", "tran_5gio", f"mucdung_tran_5gio: {cu or '(trống)'} → {kq['tran'] or '(trống)'}",
                nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/thongso/{ten}/gat")
def gat_cong_tac(ten: str, body: GatCongTac, p: dict = Depends(can_dang_nhap)):
    """QĐ278 (Z21): gạt công tắc có hiệu lực ngay; ghi F04 01 dòng (ai, lúc, bật hay tắt) – PTD-15 mục 3."""
    kq = thongso.gat(ten, body.bat, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq)
    if kq.get("doi"):
        ghi_f04("thongso", "gat", f"{ten} → {'bật' if body.bat else 'tắt'}", nguoi_id=p["nguoidung_id"])
    if ten == "tunang_congcu_ai" and body.bat:   # QĐ264 (Z20 dòng 13): gạt bật lại thì bỏ tạm dừng sau quay về
        from maychu.hethong.mohinh import nangcli
        nangcli.mo_lai(ly_do=hoso.ghep_xungho("{gọi} bật lại công tắc", _hs(p)))   # QĐ598 (c): F04 thay lúc ghi
    return kq


@router.post("/thongso/{ten}")
def sua_thongso(ten: str, body: SuaThongSo, p: dict = Depends(can_dang_nhap)):
    kq = thongso.dat(ten, body.giatri, body.hieuluc_tu, body.ghichu, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq)
    if ten in (quytac.TEN_MUC, quytac.TEN_MUC_CHAN):   # QĐ717 – Q26: lưu vẫn được, kèm dòng nhắc nếu mức báo > mức chặn
        nhac = quytac.nhac_muc()
        if nhac:
            kq = {**kq, "nhac_quytac": nhac}
    return kq


@router.get("/taikhoan")
def tai_khoan(p: dict = Depends(can_dang_nhap)):
    return {**nguoidung.thong_tin(p["nguoidung_id"]), "phien_id": p["phien_id"], "phien": phien.danh_sach(p["nguoidung_id"])}


@router.post("/phien/{ma}/thuhoi")
def thu_hoi(ma: str, p: dict = Depends(can_dang_nhap)):
    if ma == p["phien_id"]:
        raise HTTPException(400, "Phiên đang dùng thì bấm Đăng xuất")
    return {"so": phien.thu_hoi(p["nguoidung_id"], phien_id=ma)}


@router.post("/matkhau")
def doi_mat_khau(body: DoiMatKhau, p: dict = Depends(can_dang_nhap)):
    kq = nguoidung.doi_matkhau(p["nguoidung_id"], body.cu, body.moi, body.nhap_lai, p["phien_id"])
    if "loi" in kq:
        raise HTTPException(400, kq)
    return kq


def _loi_2lop(kq: dict):
    """Lỗi đường đổi máy nhận mã: đang khóa (QĐ393 (4)) trả 429 như đăng nhập; còn lại 400 với câu báo."""
    if kq["loi"] == "khoa":
        _loi_dangnhap(kq)
    raise HTTPException(400, kq["loi"])


@router.post("/2lop/doimay/batdau")
def doi_may_batdau(body: MaCu, request: Request, p: dict = Depends(can_dang_nhap)):
    """Bước 1: nhập mã trên máy cũ; đúng thì trả QR của khóa mới. QĐ398: 02 lớp đang tắt thì từ chối."""
    kq = nguoidung.kiem_ma_hien_tai(p["nguoidung_id"], body.ma, ip=_ip(request))
    if "loi" in kq:
        _loi_2lop(kq)
    kq = nguoidung.bat_doi_may(p["nguoidung_id"])
    if "loi" in kq:
        _loi_2lop(kq)
    return kq


@router.post("/2lop/doimay/xacnhan")
def doi_may_xacnhan(body: Ma2Lop, request: Request, p: dict = Depends(can_dang_nhap)):
    kq = nguoidung.xac_nhan_doi_may(p["nguoidung_id"], body.ma_tam, body.ma, ip=_ip(request))
    if "loi" in kq:
        _loi_2lop(kq)
    return kq


class DoiMuiGio(BaseModel):
    ten: str = muigio.TEN
    giatri: str = ""
    matkhau: str = ""
    ma: str = ""


@router.get("/muigio")
def xem_muigio(p: dict = Depends(can_dang_nhap)):
    """QĐ636: múi đang dùng (② ngày số liệu, ③ giờ hiện) + múi đối soát + danh sách chọn cho thẻ Chung."""
    return {"muigio": thongso.doc_mot(muigio.TEN, muigio.MAC_DINH), "muigio_doisoat": thongso.doc_mot(muigio.TEN_DOISOAT, muigio.MAC_DINH),
            "danh_sach": muigio.danh_sach(), "quoc_gia": muigio.quoc_gia(), "hom_nay": muigio.hom_nay(), "ban": muigio.ly_do_ban(),
            "la_chu": p.get("vaitro") == "chu"}


@router.get("/caidat/chung")
def xem_chung(p: dict = Depends(can_dang_nhap)):
    """QĐ627 (3), QĐ649: công tắc "Giữ dấu ảnh AI" của ngăn Chung (gạt qua đường gạt chung /thongso/{ten}/gat)."""
    return {"c2pa": thongso.cong_tac_bat("anh_ai_giu_dau_c2pa")}


@router.post("/muigio")
def doi_muigio(body: DoiMuiGio, request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ636: chỉ Chủ, nhập lại mật khẩu + mã 02 lớp; đang nạp / chốt kỳ thì từ chối; ghi P01 + F04 (thongso.doi_muigio)."""
    ban = muigio.ly_do_ban()
    if ban:
        raise HTTPException(409, ban)
    kq = nguoidung.xac_minh_lai(p["nguoidung_id"], body.matkhau, body.ma, "muigio", _ip(request))
    if "loi" in kq:
        _loi_dangnhap(kq)
    kq = thongso.doi_muigio(body.ten, body.giatri, p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return {**kq, "hom_nay": muigio.hom_nay()}


class DoiTenMien(BaseModel):
    ten: str = ""     # trống = bỏ tên riêng
    matkhau: str = ""
    ma: str = ""


def _host(request: Request) -> str:
    return (request.headers.get("host") or "").split(":")[0]


@router.get("/tenmien")
def xem_tenmien(request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ634: tên gốc, tên riêng đã lưu, đã bật đổi tên miền chưa (nhanh, không dò mạng)."""
    return {"bat": tenmien.da_bat(), "goc": tenmien.ten_goc(_host(request)), "rieng": tenmien.ten_rieng() or None,
            "la_chu": p.get("vaitro") == "chu"}


@router.get("/tenmien/kiem")
def kiem_tenmien(request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ634, QĐ650: bảng "Địa chỉ · DNS · HTTPS" – dò DNS (chỉ cảnh báo) và đọc hạn chứng chỉ của 02 tên."""
    return tenmien.kiem(_host(request))


@router.post("/tenmien")
def doi_tenmien(body: DoiTenMien, request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ634: chỉ Chủ, nhập lại mật khẩu + mã 02 lớp; chưa nâng cấu hình thì từ chối (409); ghi P01 + F04; lưu xong
    kiểm luôn ("Lưu và kiểm tra", QĐ651)."""
    if not tenmien.da_bat():
        raise HTTPException(409, tenmien.CHU_TENMIEN["chua_bat"])
    kq = nguoidung.xac_minh_lai(p["nguoidung_id"], body.matkhau, body.ma, "tenmien", _ip(request))
    if "loi" in kq:
        _loi_dangnhap(kq)
    kq = thongso.doi_tenmien(body.ten, p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return {**kq, "kiem": tenmien.kiem(_host(request))}


class Tat2Lop(BaseModel):
    matkhau: str = ""
    ma: str = ""


@router.post("/2lop/tat")
def tat_2lop(body: Tat2Lop, request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ390: tắt 02 lớp – chỉ phiên đăng nhập, hỏi mật khẩu + mã hiện tại. Chế độ an toàn: không cho tắt (CDA 16g (4))."""
    from maychu.hethong import antoan
    if antoan.CHE_DO["an_toan"]:
        raise HTTPException(403, nguoidung.CHU_2LOP["an_toan"])
    kq = nguoidung.tat_2lop(p["nguoidung_id"], body.matkhau, body.ma, _ip(request))
    if "loi" in kq:
        _loi_dangnhap(kq)
    return kq


@router.post("/2lop/bat")
def bat_2lop(body: MaCu, request: Request, p: dict = Depends(can_dang_nhap)):
    """QĐ390, QĐ393 (1): bật lại bằng 01 mã của khóa cũ; mọi máy khác tự đăng xuất. Chế độ an toàn vẫn cho bật."""
    kq = nguoidung.bat_lai_2lop(p["nguoidung_id"], body.ma, p["phien_id"], _ip(request))
    if "loi" in kq:
        _loi_dangnhap(kq)
    return kq


def _them_antoan() -> dict:
    """0.7.9: ổ trống (lớp 1), Drive đã nối (lớp 5), bước bản sao đang chạy, chế độ an toàn (lớp 2), quay về (lớp 3)."""
    from maychu.hethong import antoan
    from maychu.ketnoi import drive
    o = antoan.o_trong()
    try:
        noi = drive.dang_noi()
    except Exception:  # noqa: BLE001 - ở chế độ an toàn bảng kết nối có thể chưa đọc được
        noi = False
    return {"o_trong": {"du": o["du"], "chu": o["chu"], "lam": None if o["du"] else antoan.CHU["o_thieu_lam"]}, "drive_noi": noi, "drive_bat": thongso.drive_bat(), "chu_drive": None if noi else antoan.CHU["drive_chua_noi"], "chu_qua_gio": antoan.CHU["drive_qua_gio"],
            **capnhat.trang_thai_sao(), "an_toan": antoan.chu_an_toan(), "quay_ve": antoan.thong_tin_quayve(),
            "quayve_loi": antoan.quay_ve_loi_gan(), "kiem_hien": next((x.get("kiem") for x in capnhat.lich_su() if x["ban"] == capnhat.ban_dang_chay()), None),
            "tien_do": _tien_do()}


def _tien_do() -> dict | None:
    """QĐ251: tiến độ 08 bước của lượt cập nhật (bước 5–7 là ước tính). Đọc lỗi thì không trả, không chặn màn."""
    try:
        from maychu.hethong import tiendo
        return tiendo.hien()
    except Exception:  # noqa: BLE001
        return None


@router.get("/capnhat")
def xem_capnhat(p: dict = Depends(can_dang_nhap)):
    return {**capnhat.kiem_tra(xungho=_hs(p)), "lichsu": capnhat.lich_su(), "so_viec_ai": capnhat.so_viec_ai_dangchay(), **_them_antoan()}


@router.post("/capnhat/kiemtra")
def kiem_lai(p: dict = Depends(can_dang_nhap)):
    return {**capnhat.kiem_tra(bat_buoc=True, xungho=_hs(p)), "lichsu": capnhat.lich_su(), "so_viec_ai": capnhat.so_viec_ai_dangchay(),
            **_them_antoan()}


class GoiCli(BaseModel):
    goi: str


@router.get("/capnhat/congcu_ai")
def xem_congcu_ai(p: dict = Depends(can_dang_nhap)):
    """Y46 (Z20): khối Công cụ AI ở màn Cập nhật."""
    from maychu.hethong.mohinh import nangcli
    return nangcli.xem()


@router.post("/capnhat/congcu_ai/nang")
def nang_congcu_ai(body: GoiCli, p: dict = Depends(can_dang_nhap)):
    """Nút "Nâng công cụ AI" (Z20 dòng 7): chạy nền, F04 ghi trong bộ nâng (người bấm)."""
    from maychu.hethong.mohinh import nangcli
    if body.goi not in nangcli.GOI_CLI:
        raise HTTPException(400, "Không có công cụ này")
    kq = nangcli.nang_nen(body.goi, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(409, {"loi": kq["loi"]})
    return kq


@router.post("/capnhat/congcu_ai/ve")
def ve_congcu_ai(body: GoiCli, p: dict = Depends(can_dang_nhap)):
    """Nút "Về bản trước" (Z20 dòng 11)."""
    from maychu.hethong.mohinh import nangcli
    if body.goi not in nangcli.GOI_CLI:
        raise HTTPException(400, "Không có công cụ này")
    kq = nangcli.ve_ban_truoc(body.goi, nguoi=p["nguoidung_id"])
    if kq["kq"] != "ve":
        raise HTTPException(409, {"loi": kq.get("ly_do") or kq["kq"]})
    return kq


class QuayVe(BaseModel):
    dong_y_mat: bool = False


@router.post("/capnhat/quayve")
def quay_ve(body: QuayVe, p: dict = Depends(can_dang_nhap)):
    """0.7.9 lớp 3 (QĐ215): quay về bản liền trước để sẵn trong ảnh."""
    from maychu.hethong import antoan
    kq = antoan.quay_ve(p["nguoidung_id"], body.dong_y_mat)
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return kq


@router.post("/capnhat")
def cap_nhat(body: CheDoCapNhat, p: dict = Depends(can_dang_nhap)):
    kq = capnhat.yeu_cau(p["nguoidung_id"], body.che_do, van_capnhat=body.van_capnhat)
    if kq.get("can_chon"):
        return kq   # giao diện mở hộp "Cập nhật khi chưa có bản sao Drive?"
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return kq


@router.post("/capnhat/tieptuc")
def tiep_tuc_capnhat(body: TiepTuc, p: dict = Depends(can_dang_nhap)):
    kq = capnhat.tiep_tuc(p["nguoidung_id"], body.van)
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return kq


# ---- Két khóa (màn 09, ngày 05) ----
class KhoaMoi(BaseModel):
    dichvu: str
    giatri: str
    han: str | None = None


class DoiKhoa(BaseModel):
    giatri: str
    han: str | None = None


def _songay() -> int:
    try:
        return int(thongso.doc_mot("songay_baotruoc_khoa_hethan", "5"))
    except ValueError:
        return 5


def _kiem_han(han: str | None) -> str | None:
    if not han:
        return None
    from datetime import date
    try:
        return date.fromisoformat(muigio.ngay_cua(han)).isoformat()   # ③ QĐ636: ngày hết hạn theo múi đã chọn
    except ValueError:
        raise HTTPException(400, "Hạn khóa phải là ngày (năm-tháng-ngày)")


@router.get("/kekhoa")
def xem_kekhoa(p: dict = Depends(can_dang_nhap)):
    n = _songay()
    ds = kho.danh_sach(songay_baotruoc=n)
    dem = {k: sum(1 for x in ds if x["tinhtrang"] == k) for k in ("dung", "khong_han", "saphet", "hethan")}
    return {"ds": ds, "dem": dem, "tong": len(ds), "songay_baotruoc": n}


# QĐ287, QĐ608 (CDA phiếu 06 mục 14.2, CPO PT-LUOT04-AP): "Thêm khóa" chung chặn ở máy chủ tới bản có kết nối dùng két
# (0.12.0). Khi mở lại: kho.NOIBO phải gồm mọi tên dịch vụ của đường riêng (Drive google_oauth_ungdung + mã làm mới,
# tiền tố madaihan, khóa nguồn AI) – kho.tim lấy khóa mới nhất theo tên nên Thêm trùng tên sẽ thay khóa đường riêng.
THEM_KHOA_MO = False
CHU_THEM_KHOA_CHAN = "Chưa thêm khóa được ở bản này"   # TẠM (QĐ648)


@router.post("/kekhoa")
def them_khoa(body: KhoaMoi, p: dict = Depends(can_dang_nhap)):
    if not THEM_KHOA_MO:
        raise HTTPException(400, CHU_THEM_KHOA_CHAN)
    if not body.giatri.strip() or not body.dichvu.strip() or body.dichvu in kho.NOIBO:
        raise HTTPException(400, "Thiếu tên dịch vụ hoặc giá trị khóa")
    ma = kho.cat(body.dichvu.strip(), body.giatri.strip(), han=_kiem_han(body.han), nguoi_nhap=p["nguoidung_id"])
    ghi_f04("kekhoa", "them", f"dịch vụ {body.dichvu.strip()}", nguoi_id=p["nguoidung_id"])
    return {"id": ma}


@router.post("/kekhoa/{ma}/doi")
def doi_khoa(ma: str, body: DoiKhoa, p: dict = Depends(can_dang_nhap)):
    if not body.giatri.strip() or ma not in {x["id"] for x in kho.danh_sach()}:
        raise HTTPException(400, "Không đổi được khóa này")
    kho.doi(ma, body.giatri.strip(), han=_kiem_han(body.han))
    ghi_f04("kekhoa", "doi", f"khóa {ma}", nguoi_id=p["nguoidung_id"])
    return {"id": ma}


@router.post("/kekhoa/{ma}/xoa")
def xoa_khoa(ma: str, p: dict = Depends(can_dang_nhap)):
    """Xóa hẳn (không lấy lại được); nguồn dùng khóa này ngừng lấy số."""
    if ma not in {x["id"] for x in kho.danh_sach()}:
        raise HTTPException(400, "Không xóa được khóa này")
    kho.xoa(ma)
    cn = ketnoi.mo("Ketnoi")
    try:
        so = cn.execute("UPDATE ketnoi SET trangthai_phien = 'mat_khoa', loi_cuoi = 'Khóa đã bị xóa ở Két khóa'"
                        " WHERE khoa_id = ?", (ma,)).rowcount
    finally:
        cn.close()
    ghi_f04("kekhoa", "xoa", f"khóa {ma}; {so:02d} nguồn ngừng lấy số", nguoi_id=p["nguoidung_id"])
    return {"id": ma, "so_nguon_ngung": so}


# ---- Nguồn dữ liệu (màn 11, ngày 05): GĐ 1 chỉ có Google Drive ----
class UngDungGoogle(BaseModel):
    client_id: str
    client_secret: str


def _duong_ve(request: Request) -> str:
    return str(request.base_url).rstrip("/") + "/api/ketnoi/drive/vetrang"


def _chi_chu_drive(p: dict) -> None:
    """0.12.1a T121a-05 – QĐ811 (anh "Chọn A" ảnh 499): chỉ Chủ dùng 04 đường Drive (ungdung, batdau, daythu, ngung)."""
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})


@router.get("/nguon")
def xem_nguon(request: Request, p: dict = Depends(can_dang_nhap)):
    """Màn 11. 0.12.1a T121a-05 (QĐ809, QĐ811, QĐ288): thêm `drive_bat` (công tắc sao lưu Drive), `la_chu`; Chủ thấy địa chỉ
    chuyển về và 04 ký tự cuối mã ứng dụng Google; mã bí mật không bao giờ trả ra (CDA K7-0121a)."""
    chu = p.get("vaitro") == "chu"
    kq = {"drive": drive.tinh_hinh(xungho=_hs(p)), "drive_bat": thongso.drive_bat(), "la_chu": chu}
    if chu:
        kq["duong_ve"] = _duong_ve(request)
        kq["drive"]["ma_ud_cuoi"] = drive.ma_ung_dung_cuoi()
    return kq


@router.post("/ketnoi/drive/ungdung")
def luu_ung_dung(body: UngDungGoogle, p: dict = Depends(can_dang_nhap)):
    _chi_chu_drive(p)
    try:
        drive.luu_ungdung(body.client_id, body.client_secret)
    except ValueError as e:
        raise HTTPException(400, str(e))
    ghi_f04("ketnoi", "drive_ungdung", "lưu mã ứng dụng Google", nguoi_id=p["nguoidung_id"])
    return {"ok": True}


@router.post("/ketnoi/drive/batdau")
def bat_dau_drive(request: Request, p: dict = Depends(can_dang_nhap)):
    _chi_chu_drive(p)
    try:
        return {"url": drive.bat_dau(_duong_ve(request), p["nguoidung_id"])}
    except LookupError as e:
        raise HTTPException(400, str(e))


@router.get("/ketnoi/drive/vetrang", response_class=HTMLResponse)
def ve_trang_drive(code: str = "", state: str = "", error: str = ""):
    """Google chuyển về đây (không mang cookie vì SameSite=Strict); kiểm bằng mã chống giả dùng 01 lần."""
    kq, ok, dung_phien = "Đã kết nối Google Drive.", False, drive.con_phien(state)
    if error == "access_denied":
        kq = "{Gọi} chưa cấp quyền cho IGM360 trên Google." " Bấm Kết nối lại."
    elif error:
        kq = drive.LOI_KHAC
    else:
        try:
            drive.ve_trang(code, state)
            ok = True
            ghi_f04("ketnoi", "drive_noi", "kết nối Google Drive (quyền drive.file)")
        except Exception as e:  # noqa: BLE001 - QĐ1090: lý do nào cũng ra 01 câu đã duyệt, câu gốc của máy không ra màn
            kq = str(e) if str(e) in drive.LOI_NOI else drive.LOI_KHAC
            if kq == drive.LOI_KHAC:
                ghi_f04("ketnoi", "drive_noi_loi", type(e).__name__)
    if not ok:
        drive.ghi_loi_noi(kq, dung_phien)
    kq = hoso.ghep_xungho(kq)   # QĐ598: trang không mang cookie → mặc định; thẻ Drive ghép lại theo người đang xem
    import html
    dich = "/#nguon" if ok else "/#nguon-loi"   # trang mới mở từ trang này (cùng trang web) thì trình duyệt gửi cookie
    return HTMLResponse(f'<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="1;url={dich}">'
                        f'<title>IGM360</title><p>{html.escape(kq)}</p><p><a href="{dich}">Về IGM360</a></p>',
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.post("/ketnoi/drive/daythu")
def day_ngay(p: dict = Depends(can_dang_nhap)):
    _chi_chu_drive(p)
    return drive.day_hang_cho()


@router.post("/ketnoi/drive/ngung")
def ngung_drive(p: dict = Depends(can_dang_nhap)):
    _chi_chu_drive(p)
    drive.ngung()
    ghi_f04("ketnoi", "drive_ngung", "ngừng Google Drive", nguoi_id=p["nguoidung_id"])
    return {"ok": True}


# ---- Màn 13 Model (ngày 06): đăng nhập gói trên giao diện ----
class TaiKhoanGoi(BaseModel):
    taikhoan: int = 1


class MaGoi(BaseModel):
    taikhoan: int = 1
    ma: str


def _goi(goi: str, taikhoan: int):
    try:
        dangnhap_goi._kiem(goi, taikhoan)
    except ValueError as e:
        raise HTTPException(400, str(e))


def _ds_nguon() -> list[dict]:
    """01 chỗ ghép khóa `nguon` cho `GET /mohinh` và A38 (CDA P20-MAYCHU-HOI-KQ (2)): thiếu nhãn hết hạn mức / tạm nghỉ
    thì thẻ vẽ lại trông như dùng được."""
    nguon = dangnhap_goi.danh_sach()
    for n in nguon:
        n["het_mh"] = congai.ds_het_mo_hinh(n["id"])   # Y36b: "Opus của tài khoản 1 hết hạn mức đến …"
        n["tk_nghi_den"] = congai.tk_nghi_den(n)       # N5: "Tài khoản 1 đang tạm nghỉ đến …"
    return nguon


@router.get("/mohinh")
def xem_mohinh(p: dict = Depends(can_dang_nhap)):
    goi = dangnhap_goi.tinh_hinh_goi()
    nguon = _ds_nguon()
    return {"goi": goi, "nguon": nguon, "so_viec_ai_songsong": thongso.doc_mot("so_viec_ai_songsong"),
            "tuan": congai.tom_tat_tuan(), "thang": congai.tom_tat_thang(),
            "ty_gia_usd": tygia.gia_usd_chinh()}   # QĐ122, H11 (0.12.6 T126-03): giá USD/VND gần nhất; chưa có → None, giao diện ghi "chưa có tỷ giá"


class MaNguon(BaseModel):
    ma: str


@router.post("/mohinh/batlai")
def nguon_bat_lai(body: MaNguon, p: dict = Depends(can_dang_nhap)):
    """0.12.0 T120-03 (QĐ803, QĐ807): Chủ bật lại tài khoản AI đang "Hãng khóa" → {ok, ma, taikhoan}; 403 chi_chu;
    409 khong_khoa (không đang bị khóa / đã gỡ). F04 `mohinh` / `batlai` ghi trong `khoa_tk.bat_lai`."""
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})
    from maychu.hethong.mohinh import khoa_tk
    kq = khoa_tk.bat_lai(body.ma, p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(409, {"ma": kq["loi"]})
    return kq


@router.post("/mohinh/goi/{goi}/batdau")
def goi_bat_dau(goi: str, body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    _goi(goi, body.taikhoan)
    kq = dangnhap_goi.bat_dau(goi, body.taikhoan)
    # QĐ164 ý 3: ghi F04 cả lúc bắt đầu đăng nhập (không ghi đường link, mã)
    ghi_f04("mohinh", "batdau_goi", dangnhap_goi.nhan_dangnhap(goi, body.taikhoan), ketqua="loi" if "loi" in kq else "dat",
            nguoi_id=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return kq


def _loi_dn(goi: str, taikhoan: int, kq: dict, p: dict) -> HTTPException:
    """QĐ164 ý 1: lượt bị chặn vì trùng ghi F04 kết quả `bichan`, chỉ ghi số ô bị trùng, không ghi định danh."""
    if kq.get("trung_voi"):
        ghi_f04("mohinh", "dangnhap_goi", dangnhap_goi.nhan_dangnhap(goi, taikhoan), ketqua="bichan",
                lydo=f"trùng tài khoản {kq['trung_voi']:02d}", nguoi_id=p["nguoidung_id"])
        return HTTPException(409, {"loi": kq["loi"], "trung_voi": kq["trung_voi"],
                                   **({"chu_rieng": True} if kq.get("chu_rieng") else {}),
                                   **({"lay_lai": True} if kq.get("lay_lai") else {})})   # dải báo trùng; Y38d N41 câu riêng; Y38f L3
    return HTTPException(400, kq["loi"])


@router.post("/mohinh/goi/claude/ma")
def goi_dan_ma(body: MaGoi, p: dict = Depends(can_dang_nhap)):
    _goi("claude", body.taikhoan)
    kq = dangnhap_goi.dan_ma("claude", body.taikhoan, body.ma, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise _loi_dn("claude", body.taikhoan, kq, p)
    ghi_f04("mohinh", "dangnhap_goi", dangnhap_goi.nhan_dangnhap("claude", body.taikhoan), nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/mohinh/goi/chatgpt/hoi")
def goi_hoi(body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    _goi("chatgpt", body.taikhoan)
    kq = dangnhap_goi.hoi("chatgpt", body.taikhoan, nguoi=p["nguoidung_id"])
    if "loi" in kq:
        raise _loi_dn("chatgpt", body.taikhoan, kq, p)
    if kq.get("xong"):
        ghi_f04("mohinh", "dangnhap_goi", dangnhap_goi.nhan_dangnhap("chatgpt", body.taikhoan), nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/mohinh/goi/{goi}/huy")
def goi_huy(goi: str, body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    _goi(goi, body.taikhoan)
    dangnhap_goi.huy(goi, body.taikhoan)
    return {"ok": True}


@router.post("/mohinh/goi/{goi}/go")
def goi_go(goi: str, body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    """QĐ164 ý 2: gỡ tài khoản gói (giao diện đã hỏi lại 01 lần)."""
    _goi(goi, body.taikhoan)
    kq = dangnhap_goi.go(goi, body.taikhoan, xungho=_hs(p))
    if goi == "claude" and "loi" not in kq:
        thongbao.quet_madaihan()   # N24: mã đã xóa thì đóng ngay tin "hết hạn", không chờ lần quét kế tiếp
    ghi_f04("mohinh", "go_goi", dangnhap_goi.nhan_dangnhap(goi, body.taikhoan), ketqua="loi" if "loi" in kq else "dat",
            nguoi_id=p["nguoidung_id"])
    if "loi" in kq:
        raise HTTPException(400, kq["loi"])
    return kq


# ---- 0.7.8 (QĐ198, PTD-09): mã dài hạn gói Claude. Không đường nào trả mã ra; F04 chỉ ghi "mã dài hạn" ----
def _md_nhan(tk: int) -> str:
    return f"{dangnhap_goi.nhan_dangnhap('claude', tk)} · mã dài hạn"


def _md_xong(tk: int, ma: str, p: dict) -> dict:
    try:
        kq = madaihan.ket_noi(tk, ma, nguoi=p["nguoidung_id"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        madaihan.huy_lay(tk)   # Đ3: quên đầu ra của lệnh lấy mã
    if "loi" in kq:   # QĐ216 N4: trùng tài khoản thì không lưu mã
        raise HTTPException(400, kq["loi"])
    ghi_f04("mohinh", "luu_madaihan", _md_nhan(tk), nguoi_id=p["nguoidung_id"])
    thongbao.quet_madaihan()   # mã mới: đóng ngay tin "hết hạn", "sắp hết hạn" cũ
    if kq.get("goi_thu"):
        ghi_f04("mohinh", "dangnhap_goi", dangnhap_goi.nhan_dangnhap("claude", tk), nguoi_id=p["nguoidung_id"])   # "Đăng nhập lúc"
    return kq


@router.post("/mohinh/goi/claude/madaihan/batdau")
def md_bat_dau(body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    _goi("claude", body.taikhoan)
    kq = madaihan.bat_dau_lay(body.taikhoan, dangnhap_goi._env("claude", body.taikhoan, ma_daihan=False))
    ghi_f04("mohinh", "batdau_madaihan", _md_nhan(body.taikhoan), ketqua="loi" if "loi" in kq else "dat",
            nguoi_id=p["nguoidung_id"])
    if kq.get("khong_ho_tro"):
        return {"khong_ho_tro": True, "loi": kq["loi"]}
    if "loi" in kq:
        raise HTTPException(400, {"loi": kq["loi"], "chi_tiet": kq.get("chi_tiet") or ""})   # N17: câu gốc để rê chuột
    if kq.get("xong"):   # lệnh in mã ngay, không cần mã trang đăng nhập
        r = madaihan.gui_ma(body.taikhoan, "", xungho=_hs(p))
        if "ma" in r:
            return _md_xong(body.taikhoan, r["ma"], p)
    return {"url": kq["url"]}


@router.post("/mohinh/goi/claude/madaihan/ma")
def md_gui_ma(body: MaGoi, p: dict = Depends(can_dang_nhap)):
    """Mã trang đăng nhập hiện → lệnh in mã dài hạn → lưu Két khóa, gọi thử."""
    _goi("claude", body.taikhoan)
    r = madaihan.gui_ma(body.taikhoan, body.ma, xungho=_hs(p))
    if "loi" in r:
        raise HTTPException(400, {"loi": r["loi"], "chi_tiet": r.get("chi_tiet") or ""})
    return _md_xong(body.taikhoan, r["ma"], p)


@router.post("/mohinh/goi/claude/madaihan/dan")
def md_dan(body: MaGoi, p: dict = Depends(can_dang_nhap)):
    """Dán mã dài hạn làm ở nơi khác (`claude setup-token` trên máy anh)."""
    _goi("claude", body.taikhoan)
    if not madaihan.hop_le(body.ma):
        raise HTTPException(400, madaihan.chu_loi_dan(body.ma, _hs(p)))   # N28 (c)
    return _md_xong(body.taikhoan, madaihan.lam_sach(body.ma), p)


@router.post("/mohinh/goi/claude/madaihan/huy")
def md_huy(body: TaiKhoanGoi, p: dict = Depends(can_dang_nhap)):
    _goi("claude", body.taikhoan)
    madaihan.huy_lay(body.taikhoan)
    return {"ok": True}


@router.get("/mohinh/danhsach")
def ds_mohinh(moi: str | None = None, p: dict = Depends(can_dang_nhap)):
    """Ô chọn mô hình màn 08 và hộp "Đổi" màn 13 dùng chung 01 danh sách (QĐ178, Z10).
    `moi=1` (0.11.0 T9-01 PD66, J10): mở bộ chọn → gói ChatGPT đọc lại tệp danh mục trên đĩa; thiếu / khác "1" = cách cũ."""
    return danhmuc_mohinh.danh_sach(moi=moi == "1")


class MacDinh(BaseModel):
    loai_viec: str
    mohinh_id: str | None = None
    nguon_id: str | None = None   # Z10c: mohinh_id trống + nguon_id = "mặc định của nguồn" đó
    khoa: str | None = None       # 0.7.6 (QĐ187): "loại nguồn|mã mô hình"; "loại|" = mặc định của loại nguồn


# TAM P20-CHU – R17, R18, R19 cột A (CDO Danhsach_Chu_Tam_0110.md mục 1f), chờ anh (QĐ648)
CHU_TTD = {
    "R17": "Thứ tự vừa đổi ở nơi khác. Đã tải lại thứ tự mới, {gọi} đổi lại nếu cần.",   # 409 danh sách cũ
    "R18": "Chưa lưu được: gói luôn dùng trước khóa API.",                                  # 400 gói sau khóa API (C8)
    "R19": "Trò chuyện AI chạy theo Thứ tự dùng, không đặt mô hình mặc định riêng.",          # 400 A39 `trochuyen` (C7)
}
# R22, R23 cột A – CDO Danhsach_Chu_Tam_0110 mục 1f (nhật ký CDO 5.438, CPO CHU-P20-NHAN 29/11), TẠM P20-CHU – chép nguyên văn
CHU_TTD_TAM = {"tap_sai": "Chưa lưu được: danh sách gửi lên không khớp các nguồn đang dùng. Đã tải lại thứ tự hiện có.",   # R22
               "tach_loai": "Chưa lưu được: các tài khoản cùng loại phải đứng liền nhau (vd Tài khoản 1, Tài khoản 2 của"
                            " Claude)."}   # R23


class ThuTu(BaseModel):
    thutu: list[str]


@router.post("/mohinh/thutu")
def dat_thutu(body: ThuTu, p: dict = Depends(can_dang_nhap)):
    """A38 (PD93; QĐ706): {thutu: [mã dòng G06 'dung' theo thứ tự mới]} → {nguon} (cùng `_ds_nguon` với `GET /mohinh`).
    Chỉ Chủ (S6 – kiểm tại đường tới F08). 400 tập sai / tách loại / gói sau khóa API (C8); 409 danh sách cũ."""
    if p.get("vaitro") != "chu":
        raise HTTPException(403, "Chỉ tài khoản Chủ đổi thứ tự dùng")
    try:
        kq = dangnhap_goi.dat_thu_tu(body.thutu, p["nguoidung_id"])
    except dangnhap_goi.LoiThuTu as e:
        if e.ma_loi == "cu":
            raise HTTPException(409, {"loi": "cu", "chu": hoso.ghep_xungho(CHU_TTD["R17"], _hs(p))}) from None
        chu = CHU_TTD["R18"] if e.ma_loi == "goi_sau_khoa" else CHU_TTD_TAM[e.ma_loi]
        raise HTTPException(400, {"loi": e.ma_loi, "chu": chu}) from None
    ghi_f04("mohinh", "doi_thutu", f"{', '.join(kq['cu'])} → {', '.join(kq['moi'])}", nguoi_id=p["nguoidung_id"])
    return {"nguon": _ds_nguon()}


@router.post("/mohinh/macdinh")
def dat_macdinh(body: MacDinh, p: dict = Depends(can_dang_nhap)):
    if body.loai_viec == "trochuyen":   # A39 (C7, QĐ705 (2)): 01 nguồn sự thật – Trò chuyện AI theo Thứ tự dùng
        raise HTTPException(400, CHU_TTD["R19"])
    try:
        kq = danhmuc_mohinh.dat_macdinh(body.loai_viec, body.mohinh_id, nguon_id=body.nguon_id, khoa=body.khoa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    ghi_f04("mohinh", "doi_macdinh", f"{body.loai_viec}: {body.khoa or body.mohinh_id or ('mặc định của nguồn ' + body.nguon_id if body.nguon_id else 'theo ưu tiên')}",
            nguoi_id=p["nguoidung_id"])
    return {"macdinh": kq}


@router.post("/mohinh/{nguon_id}/goithu")
def goi_thu(nguon_id: str, p: dict = Depends(can_dang_nhap)):
    kq = congai.goi("Trả lời đúng 01 câu ngắn bằng tiếng Việt: IGM360 gọi thử nguồn AI.", chi_nguon_id=nguon_id)
    if "loi" in kq:
        raise HTTPException(400, "; ".join(b["lydo"] for b in kq["bo_qua"]) or kq["loi"])
    return {"chu": kq["chu"], "nguon": kq["nguon"]}


# ---- F35 Trò chuyện (ngày 06) ----
class TinMoi(BaseModel):
    hoithoai_id: str | None = None
    noidung: str
    mohinh_id: str | None = None   # QĐ180: mô hình ghim cho cuộc này (trình duyệt nhớ)
    nen: bool = False   # N0: giao diện gửi true → lượt chạy nền, trả ngay luot_id; không gửi → trả lời đồng bộ như trước
    tep: list[str] = []   # 0.11.0 PD17 (A31): mã tệp đã tải lên qua A04, chuyển vào thư mục lượt
    muc: str | None = None   # 0.11.0 T8-03: mức suy nghĩ chọn trước tin đầu – chỉ cuộc mới (cuộc đã có đổi qua A27)
    nhanh: StrictBool = False   # 0.11.0 T8-06: Trả lời nhanh chọn trước tin đầu – chỉ cuộc mới; chỉ nhận true / false
    mk_nen: dict[str, SecretStr] | None = None   # 0.12.8 T128-09: {mã tệp: mật khẩu tệp nén} – chỉ dùng trong lượt, không ghi đâu
    hoc_boqua: dict | None = None   # 0.12.4 T124-13: {bonao, tep: [tên tệp mẻ]} – nút Nhờ AI xử lý, chỉ Chủ, chỉ `nen`


@router.post("/trochuyen/tep")
async def tai_tep_tc(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 PD17 (A04; QĐ440, QĐ458, QĐ429): thân yêu cầu = byte tệp (0 multipart, 0 thư viện), đầu báo `x-ten-tep` =
    tên tệp (mã hóa kiểu địa chỉ web). Không mức tối đa dung lượng, số tệp, loại tệp; đọc từng khối ghi thẳng ra đĩa; tên
    lưu = băm. Trả {ma_tep, ten, co}; F04 01 dòng (không ghi tên, nội dung tệp)."""
    ten = trochuyen.ten_tep(request.headers.get("x-ten-tep"))
    if not ten:
        raise HTTPException(400, docchu.CHU_DINHKEM["thieu_ten"])
    try:
        w = await asyncio.to_thread(trochuyen.TepCho, p["nguoidung_id"])   # đọc sổ người A18: không chặn vòng sự kiện
    except (OSError, ValueError):
        raise HTTPException(400, hoso.ghep_xungho(docchu.CHU_DINHKEM["loi_luu"], _hs(p))) from None
    xong = False
    try:
        async for khoi in request.stream():
            w.ghi(khoi)
        kq = w.xong(ten)
        xong = True
    except OSError:
        raise HTTPException(400, hoso.ghep_xungho(docchu.CHU_DINHKEM["loi_luu"], _hs(p))) from None
    finally:
        if not xong:
            w.huy()
    co = f"{kq['co']:,}".replace(",", ".")
    ghi_f04(luot.LOAI, "tai_tep", f"tải lên 01 tệp đính kèm ({co} byte)", nguoi_id=p["nguoidung_id"])
    return kq


@router.get("/trochuyen")
def ds_trochuyen(gioihan: int = trochuyen.TRANG_MAC_DINH, trangthai: str = "dung", nhom: str | None = None,
                 p: dict = Depends(can_dang_nhap)):
    """0.11.0 P14 T5-01 (PD45, PD46; QA BDK-C5 (c), (d)): 01 trang {hoithoai, con_nua, so_luutru, so_daxoa}; `gioihan` ≥ 21, không
    trần trên (giao diện gửi `số đang hiện + 1` – Bổ sung QĐ685; QA KT-0110-C5B-01, CDA phiếu 23 mục 20 K1); `trangthai` dung |
    luutru | daxoa; `nhom` = mã thư mục. P13 T3-06: `nen_bat` = cờ toàn hệ thống (giao diện biết trước khi mở cuộc – nút ⋯)."""
    gioihan = max(trochuyen.TRANG_TOI_THIEU, min(gioihan, 2 ** 62))   # CDA mục 20.1 NÊN (1): số khổng lồ → không vượt INTEGER SQLite (không phải trần dữ liệu)
    try:
        kq = trochuyen.trang_danh_sach(p["nguoidung_id"], gioihan, trangthai, nhom)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {**kq, "nen_bat": bool(trochuyen.lichsu.NEN_BAT)}


@router.get("/trochuyen/tim")
def tim_trochuyen(q: str = "", gioihan: int = trochuyen.TIM_TOI_DA, p: dict = Depends(can_dang_nhap)):
    """A03 (T5-03, PD49): {ketqua: [{hoithoai_id, tieude, luutru, tin_id, doan}], con_nua} · 400 (chữ rỗng) · 401. Khai TRƯỚC
    `GET /trochuyen/{ma}` (CDA-S2 – khớp đường theo thứ tự khai)."""
    try:
        return trochuyen.tim(p["nguoidung_id"], q, gioihan)
    except ValueError as e:
        raise HTTPException(400, str(e))


class GhimCuoc(BaseModel):
    ghim: bool


class DsMa(BaseModel):
    ma: list[str]


class TenCuoc(BaseModel):
    tieude: str


class ViecCuoc(BaseModel):
    viec: str


class DocCuoc(BaseModel):
    doc: bool


class NhomCuoc(BaseModel):
    nhom_id: str | None = None


class NhomMoi(BaseModel):
    ten: str
    icon: str | None = None


class DoiNhom(BaseModel):   # 0.12.4 T124-09 (QĐ851, CPO 12/12): Đổi icon chỉ gửi icon – thiếu tên thì giữ tên hiện có
    ten: str | None = None
    icon: str | None = None


def _menu(lam):
    """T5-04 (PD50; A05–A09, A34): cuộc / thư mục không có hoặc của người khác 404 (không lộ có tồn tại) · dữ liệu sai 400 ·
    khôi phục quá 30 ngày 410 (CDA 16.1 (e))."""
    try:
        return lam()
    except LookupError:
        raise HTTPException(404, CHU_KHONG_CO_TC) from None
    except trochuyen.HetHanKhoiPhuc:
        raise HTTPException(410, "Cuộc trò chuyện đã quá 30 ngày và đã xóa hẳn, không lấy lại được.") from None   # TAM P14-05 (CDO CHU-410-KQ, Danhsach mục 1k) – chờ anh chốt (QĐ648)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/trochuyen/ghim_thutu")
def ghim_thutu_trochuyen(body: DsMa, p: dict = Depends(can_dang_nhap)):
    """A06: {so} · 400 (> 500 mã, trùng) · 404 (01 mã không phải cuộc của mình)."""
    return _menu(lambda: trochuyen.ghim_thutu(p["nguoidung_id"], body.ma))


@router.post("/trochuyen/{ma}/ghim")
def ghim_trochuyen(ma: str, body: GhimCuoc, p: dict = Depends(can_dang_nhap)):
    """A05: {ghim_luc} · 404."""
    return _menu(lambda: trochuyen.ghim(ma, p["nguoidung_id"], body.ghim))


@router.post("/trochuyen/{ma}/ten")
def ten_trochuyen(ma: str, body: TenCuoc, p: dict = Depends(can_dang_nhap)):
    """A07: {tieude} · 400 (rỗng / > 120) · 404."""
    return _menu(lambda: trochuyen.doi_ten(ma, p["nguoidung_id"], body.tieude))


@router.post("/trochuyen/{ma}/trangthai")
def trangthai_trochuyen(ma: str, body: ViecCuoc, p: dict = Depends(can_dang_nhap)):
    """A08: {trangthai, luutru_luc | xoa_luc} · 400 · 404 · 410. QĐ727 T5-07: việc `xoa_vinh_vien` (cuộc ở mục Đã xóa) →
    {xoa_vinh_vien: true[, cho_don]} · 404 · 409 (lượt AI đang chạy) – rẽ nhánh TRƯỚC doi_trangthai (CDA phiếu 23 mục 25)."""
    if body.viec == "xoa_vinh_vien":
        try:
            kq = _menu(lambda: trochuyen.xoa_vinh_vien(ma, p["nguoidung_id"]))
        except trochuyen.DangChayXoa:
            raise HTTPException(409, CHU_XVV_DANG_CHAY) from None
        except trochuyen.BiChan as e:   # T7-02: chờ kiểm sau cập nhật (NÊN CDA phiếu 23 mục 38.4)
            raise HTTPException(409, hoso.ghep_xungho(CHU_BI_CHAN[e.ma], _hs(p))) from None
        ghi_f04("trochuyen", "xoa_vinh_vien", f"cuộc {ma}", nguoi_id=p["nguoidung_id"])   # không tên, không nội dung
        return kq
    return _menu(lambda: trochuyen.doi_trangthai(ma, p["nguoidung_id"], body.viec))


CHU_XVV_DANG_CHAY = "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi xóa vĩnh viễn."   # TAM T507-6 – chờ anh chốt (QĐ648)
CHU_BI_CHAN = {   # QĐ750 (anh duyệt 04/12/2026 23:24, CPO QD750); {gọi} ghép theo QĐ598 tại chỗ báo (hoso.ghep_xungho, mặc định "bạn")
    "dang_chay": "AI đang trả lời trong cuộc này. Chờ trả lời xong rồi tua lại.",
    "cho_duyet": "Cuộc đang có yêu cầu chờ {gọi} duyệt. Cho phép hoặc từ chối yêu cầu đó rồi tua lại.",
    "cho_kiem": "Phần mềm đang cập nhật hoặc đang tự kiểm sau cập nhật. Thử lại khi xong.",   # dùng chung Tua lại + Xóa vĩnh viễn
    "tacdong": "Từ câu này, AI đã thay đổi dữ liệu nên không tua lại được. Hỏi tiếp bên dưới hoặc mở Trò chuyện mới.",
}


class CamXuc(BaseModel):
    bieutuong: str | None = None
    ma_gui: str | None = None


CHU_CX_409 = "Chưa ghi được cảm xúc. Tải lại trang rồi bấm lại."   # QĐ752


@router.post("/trochuyen/tin/{tin_id}/camxuc")
def cam_xuc(tin_id: str, body: CamXuc, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P16 T7-03 – A25 (PD58, BV #17): body {bieutuong: 01 trong 06 | null, ma_gui} → 200 {"bieutuong": …} · 400 (giá trị
    ngoài 06, mã sai dạng) · 404 (không phải tin AI của cuộc mình, cuộc Đã xóa) · 409 (mã đã dùng cho tin / người khác)."""
    try:
        return _menu(lambda: trochuyen.cam_xuc(tin_id, p["nguoidung_id"], body.bieutuong, body.ma_gui))
    except trochuyen.TrungMaGui:
        raise HTTPException(409, CHU_CX_409) from None


class GhimTin(BaseModel):
    """A29 (CDA phiếu 23 mục 62.4 (3)): đúng 01 trong 02 dạng `{"ghim": bool}` · `{"len_dau": true}`; khóa lạ, cả 02 khóa,
    `len_dau: false`, `null`, sai kiểu (chuỗi, số) → 422."""
    model_config = ConfigDict(extra="forbid")
    ghim: StrictBool | None = None
    len_dau: StrictBool | None = None

    @model_validator(mode="after")
    def _mot_dang(self):
        co = self.model_fields_set
        if (co == {"ghim"} and self.ghim is not None) or (co == {"len_dau"} and self.len_dau is True):
            return self
        raise ValueError("than_ghim_sai")


@router.post("/trochuyen/tin/{tin_id}/ghim")
def ghim_tin_nhan(tin_id: str, body: GhimTin, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P18 T9-02 – A29 (PD67, QĐ557 J04): 200 {"ghim": bool} · 404 (tin không có / người khác / cuộc Đã xóa – câu
    `CHU_KHONG_CO_TC`) · 409 {"detail", "ma"} `chi_tra_loi` | `ghim_day` (M7 = A, như `hangcho_day`) · 422 thân sai. 0 dòng F04."""
    try:
        return _menu(lambda: trochuyen.ghim_tin(tin_id, p["nguoidung_id"], body.ghim, bool(body.len_dau)))
    except trochuyen.GhimLoi as e:
        return JSONResponse({"detail": e.ma, "ma": e.ma}, status_code=409)


@router.get("/trochuyen/{ma}/ghim")
def ds_ghim_tin(ma: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P18 T9-02 – A30: 200 {"ds": [{"tin_id", "chu", "dat_luc"}]} (≤ 100, mới nhất trước; cuộc Đã xóa vẫn xem) · 404."""
    return _menu(lambda: trochuyen.ds_ghim(ma, p["nguoidung_id"]))


@router.post("/trochuyen/tin/{tin_id}/tualai")
def tua_lai(tin_id: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P16 T7-02 – A24 (PD59, BV #19): xóa hẳn câu hỏi `tin_id` + mọi tin sau. 200 {"da_xoa": n} · 400 (không phải câu
    hỏi) · 404 (không có / người khác / cuộc Đã xóa) · 409 (đang trả lời, chờ duyệt, chờ kiểm sau cập nhật, đã thay đổi dữ liệu).
    F04 01 dòng do `trochuyen.tua_lai` ghi."""
    try:
        return _menu(lambda: trochuyen.tua_lai(tin_id, p["nguoidung_id"]))
    except trochuyen.BiChan as e:
        raise HTTPException(409, hoso.ghep_xungho(CHU_BI_CHAN[e.ma], _hs(p))) from None


@router.post("/trochuyen/{ma}/doc")
def doc_trochuyen(ma: str, body: DocCuoc, p: dict = Depends(can_dang_nhap)):
    """A34: {doc_luc} · 404 (không đổi `trangthai`)."""
    return _menu(lambda: trochuyen.danh_dau_doc(ma, p["nguoidung_id"], body.doc))


@router.post("/trochuyen/{ma}/nhom")
def nhom_trochuyen(ma: str, body: NhomCuoc, p: dict = Depends(can_dang_nhap)):
    """A09: {nhom_id} · 404 (cuộc / thư mục không phải của mình)."""
    return _menu(lambda: trochuyen.chuyen_nhom(ma, p["nguoidung_id"], body.nhom_id))


@router.get("/nhomtc")
def ds_nhomtc(p: dict = Depends(can_dang_nhap)):
    """A09: {nhom: [{id, ten, icon, thutu, so}]}."""
    return trochuyen.ds_nhom(p["nguoidung_id"])


@router.post("/nhomtc")
def tao_nhomtc(body: NhomMoi, p: dict = Depends(can_dang_nhap)):
    """A09: {nhom} · 400 (tên rỗng / > 80, icon sai)."""
    return _menu(lambda: trochuyen.tao_nhom(p["nguoidung_id"], body.ten, body.icon))


@router.post("/nhomtc/thutu")
def thutu_nhomtc(body: DsMa, p: dict = Depends(can_dang_nhap)):
    """A09: {so} · 400 · 404."""
    return _menu(lambda: trochuyen.thutu_nhom(p["nguoidung_id"], body.ma))


@router.post("/nhomtc/{ma}/ten")
def ten_nhomtc(ma: str, body: DoiNhom, p: dict = Depends(can_dang_nhap)):
    """A09: {nhom} · 400 · 404. {icon} không kèm ten → chỉ đổi icon, giữ tên (không ghi đè tên vừa đổi ở thẻ khác)."""
    return _menu(lambda: trochuyen.doi_ten_nhom(ma, p["nguoidung_id"], body.ten, body.icon))


@router.post("/nhomtc/{ma}/ghim")
def ghim_nhomtc(ma: str, body: GhimCuoc, p: dict = Depends(can_dang_nhap)):
    """0.12.4 T124-09 (QĐ834): {nhom: {id, ten, icon, thutu, ghim_luc}} · 404."""
    return _menu(lambda: trochuyen.ghim_nhom(ma, p["nguoidung_id"], body.ghim))


@router.get("/nhomtc/{ma}/xoa")
def dem_xoa_nhomtc(ma: str, p: dict = Depends(can_dang_nhap)):
    """0.12.4 T124-09 M6 (QĐ835): số cho hộp xóa – {so_cuoc, so_tailieu, so_trithuc}, chỉ đọc · 404."""
    from maychu.dulieu import kho as khotl
    try:
        return khotl.dem_xoa_thumuc(ma, p)
    except khotl.LoiKho as e:
        if e.ma == "khong_co":
            raise HTTPException(404, CHU_KHONG_CO_TC) from None
        raise HTTPException(e.ma_http, {"ma": e.ma, **({"chu": e.chu} if e.chu else {})}) from None


@router.post("/nhomtc/{ma}/xoa")
def xoa_nhomtc(ma: str, p: dict = Depends(can_dang_nhap)):
    """A09: {so_cuoc} (cuộc trong thư mục ra ngoài, giữ nguyên) · 404. 0.12.4 T124-09 (QĐ835): gỡ cả kho của thư mục
    rồi xóa – thêm {so_tailieu, chua_go} · 409 `dang_boc` (còn tài liệu đang đọc / đang thay)."""
    from maychu.dulieu import kho as khotl
    try:
        return khotl.xoa_thumuc(ma, p)
    except khotl.LoiKho as e:
        if e.ma == "khong_co":
            raise HTTPException(404, CHU_KHONG_CO_TC) from None
        raise HTTPException(e.ma_http, {"ma": e.ma, **({"chu": e.chu} if e.chu else {})}) from None


@router.post("/nhomtc/{ma}/kho")
async def nap_kho(ma: str, request: Request, p: dict = Depends(can_dang_nhap)):
    """0.12.1a T121a-06 (QĐ812, QĐ813, QĐ506; CDA phiếu 24 K7, K8, S1–S8): nạp 01 tệp vào kho của project `ma`. Thân yêu
    cầu = byte tệp, đầu báo `x-ten-tep` (như A04). Kiểm TRƯỚC khi đọc thân: project của mình (404) → loại tệp (415
    `sai_loai`) → Google Drive (409 `can_drive`) → ổ trống (507 `o_day`); nhận > 300 MB → 413 `qua_lon`. Trả
    {ketqua: dang_nap, tailieu_id} (phần đẩy Drive, bóc, ghi bộ não chạy nền) hoặc {ketqua: giong_het, tailieu_id, chu}."""
    from maychu.dulieu import kho as khotl
    ten = trochuyen.ten_tep(request.headers.get("x-ten-tep"))
    if not ten:
        raise HTTPException(400, docchu.CHU_DINHKEM["thieu_ten"])

    def _loi(e: "khotl.LoiKho"):
        if e.ma == "khong_co":
            return HTTPException(404, CHU_KHONG_CO_TC)
        chu = e.chu or khotl.chu_loi(e.ma, ten)
        return HTTPException(e.ma_http, {"ma": e.ma, **({"chu": chu} if chu else {})})
    try:
        truoc = await asyncio.to_thread(khotl.kiem_truoc, ma, p, ten)
        w = await asyncio.to_thread(khotl.TepNhan, os.path.splitext(ten)[1].lower())
    except khotl.LoiKho as e:
        ghi_f04(khotl.LOAI, "nap", f"từ chối nạp kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _loi(e) from None
    xong = False
    try:
        async for khoi in request.stream():
            w.ghi(khoi)
        tep, mabam, co = w.xong()
        xong = True
    except khotl.LoiKho as e:
        ghi_f04(khotl.LOAI, "nap", f"từ chối nạp kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _loi(e) from None
    except OSError:
        raise HTTPException(400, hoso.ghep_xungho(docchu.CHU_DINHKEM["loi_luu"], _hs(p))) from None
    finally:
        if not xong:
            w.huy()
    return await asyncio.to_thread(khotl.bat_dau, truoc, p, ten, tep, mabam, co)


@router.post("/nhomtc/{ma}/kho/{h16}/thay")
async def thay_kho(ma: str, h16: str, request: Request, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-04 (QĐ506; CDA 6.12 P5): thay 01 tài liệu bằng bản mới. Thân + đầu báo `x-ten-tep` như nạp. Kiểm như
    nạp (404 / 415 / 409 `can_drive` / 507 / 413) + bản cũ (409 `da_go` / `dang_boc` / `dang_thay`). Trả {ketqua: dang_nap,
    tailieu_id (bản mới)} hoặc {ketqua: giong_het, …}. Bản cũ gỡ khi bản mới ghi xong (chạy nền)."""
    from maychu.dulieu import kho as khotl
    ten = trochuyen.ten_tep(request.headers.get("x-ten-tep"))
    if not ten:
        raise HTTPException(400, docchu.CHU_DINHKEM["thieu_ten"])

    def _loi(e: "khotl.LoiKho"):
        if e.ma == "khong_co":
            return HTTPException(404, CHU_KHONG_CO_TC)
        chu = e.chu or khotl.chu_loi(e.ma, ten)
        return HTTPException(e.ma_http, {"ma": e.ma, **({"chu": chu} if chu else {})})
    try:
        truoc = await asyncio.to_thread(khotl.kiem_truoc, ma, p, ten)
        await asyncio.to_thread(khotl.kiem_ban_cu, ma, h16, p)
        w = await asyncio.to_thread(khotl.TepNhan, os.path.splitext(ten)[1].lower())
    except khotl.LoiKho as e:
        ghi_f04(khotl.LOAI, "thay", f"từ chối thay kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _loi(e) from None
    xong = False
    try:
        async for khoi in request.stream():
            w.ghi(khoi)
        tep, mabam, co = w.xong()
        xong = True
    except khotl.LoiKho as e:
        ghi_f04(khotl.LOAI, "thay", f"từ chối thay kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _loi(e) from None
    except OSError:
        raise HTTPException(400, hoso.ghep_xungho(docchu.CHU_DINHKEM["loi_luu"], _hs(p))) from None
    finally:
        if not xong:
            w.huy()
    try:
        return await asyncio.to_thread(khotl.bat_dau, truoc, p, ten, tep, mabam, co, None, True, h16)
    except khotl.LoiKho as e:   # bản cũ đổi trạng thái trong lúc nhận thân (xét lại trong khóa H16)
        ghi_f04(khotl.LOAI, "thay", f"từ chối thay kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _loi(e) from None


@router.post("/nhomtc/{ma}/kho/{h16}/khoiphuc")
async def khoiphuc_kho(ma: str, h16: str, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-05 (QĐ506; CDA 6.12 P6): khôi phục 01 bản cũ từ tệp gốc trên Drive. Trả như nạp ({ketqua: dang_nap,
    tailieu_id} | giong_het). 404 · 409 `dang_dung` / `mat_tep_drive` / `can_drive` / `dang_boc` / `dang_thay` · 413 · 502 `loi_drive` · 507."""
    from maychu.dulieu import kho as khotl
    try:
        return await asyncio.to_thread(khotl.khoi_phuc, ma, h16, p)
    except khotl.LoiKho as e:
        if e.ma == "khong_co":
            raise HTTPException(404, CHU_KHONG_CO_TC) from None
        ghi_f04(khotl.LOAI, "khoiphuc", f"từ chối khôi phục kho: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise HTTPException(e.ma_http, {"ma": e.ma, **({"chu": e.chu} if e.chu else {})}) from None


@router.delete("/nhomtc/{ma}/kho/{h16}")
def go_kho(ma: str, h16: str, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-03 (QĐ504, QĐ810; CDA 6.12 P5): gỡ 01 tài liệu khỏi kho của project `ma`. 200 {ketqua: da_go,
    tailieu_id, chu} · 404 (project / tài liệu không phải của mình) · 409 `dang_boc` / `duong_sai` · 500 `loi_go`."""
    from maychu.dulieu import kho as khotl
    try:
        return khotl.go(ma, h16, p)
    except khotl.LoiKho as e:
        if e.ma == "khong_co":
            raise HTTPException(404, CHU_KHONG_CO_TC) from None
        raise HTTPException(e.ma_http, {"ma": e.ma, **({"chu": e.chu} if e.chu else {})}) from None


# ---- 0.12.4 T124-09 phần 2 (QĐ834 "B. Cả cây tệp"; CDA phiếu 24 mục 6.37.6): cây tệp bộ não. Chỉ Chủ (QĐ483) – vai khác
# 403 {ma: chi_chu}, kiểm trước khi đọc thân. Lỗi: {ma} – ten_sai 400 · vung_cam 403 · khong_co 404 · da_co / khong_phai_tep 409
# · qua_lon 413 · khong_doc_duoc 415 · loi_ghi 500. Chữ báo lỗi: CDO soạn (giao diện T124-09).
class CayTao(BaseModel):
    duong: str = ""
    ten: str
    loai: Literal["tep", "thumuc"]


class CayGhi(BaseModel):
    duong: str
    chu: str


class CayDoiTen(BaseModel):
    duong: str
    ten: str


class CayDuong(BaseModel):
    duong: str


class CayCommit(BaseModel):
    commit: str


class CayGhim(BaseModel):
    ghim: list[str] = []
    mo: list[str] = []


def _cay(p: dict, lam):
    from maychu.dulieu import caytep
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})
    try:
        return lam(caytep)
    except caytep.LoiCay as e:
        raise HTTPException(e.ma_http, {"ma": e.ma}) from None


@router.get("/bonao/{ma}/tep")
def cay_ds(ma: str, duong: str = "", p: dict = Depends(can_dang_nhap)):
    """{duong, chi_doc, muc: [{ten, loai: thumuc|tep, co, luc, chi_doc}]} – thư mục trước, ẩn tên bắt đầu "."."""
    return _cay(p, lambda c: c.danh_sach(ma, duong))


@router.get("/bonao/{ma}/tep/tim")
def cay_tim(ma: str, q: str = "", kieu: str = "ten", gan: int = 0, p: dict = Depends(can_dang_nhap)):
    """{muc: [{duong, ten, khop: ten|noidung, dong, trich}], con} – tìm theo Tên / Nội dung, ≤ 50 kết quả. gan=1: chỉ mục gắn
    được vào thư mục trò chuyện (tệp .md / .txt + thư mục `thumuc`, `so_tep`; ô Tìm trong Bộ não M9)."""
    return _cay(p, lambda c: c.tim(ma, q, kieu, gan=bool(gan)))


@router.get("/bonao/{ma}/tep/doc")
def cay_doc(ma: str, duong: str, p: dict = Depends(can_dang_nhap)):
    """{duong, ten, chu, chi_doc, sua_duoc} · 413 > 2 MB · 415 không phải chữ UTF-8."""
    return _cay(p, lambda c: c.doc(ma, duong))


@router.post("/bonao/{ma}/tep/tao")
def cay_tao(ma: str, body: CayTao, p: dict = Depends(can_dang_nhap)):
    """{duong, commit} – tệp mới (.md / .txt) = 01 commit `tep:`; thư mục rỗng 0 commit."""
    return _cay(p, lambda c: c.tao(ma, body.duong, body.ten, body.loai, p["nguoidung_id"]))


@router.post("/bonao/{ma}/tep/ghi")
def cay_ghi(ma: str, body: CayGhi, p: dict = Depends(can_dang_nhap)):
    """{duong, commit} – 01 commit `tep:`; chữ không đổi → commit null."""
    return _cay(p, lambda c: c.ghi(ma, body.duong, body.chu, p["nguoidung_id"]))


@router.post("/bonao/{ma}/tep/doiten")
def cay_doi_ten(ma: str, body: CayDoiTen, p: dict = Depends(can_dang_nhap)):
    """{duong (mới), commit} – 01 commit `tep:`."""
    return _cay(p, lambda c: c.doi_ten(ma, body.duong, body.ten, p["nguoidung_id"]))


@router.post("/bonao/{ma}/tep/xoa")
def cay_xoa(ma: str, body: CayDuong, p: dict = Depends(can_dang_nhap)):
    """{duong, commit} – 01 commit `tep:` hoàn tác được qua /tep/hoantac."""
    return _cay(p, lambda c: c.xoa(ma, body.duong, p["nguoidung_id"]))


@router.post("/bonao/{ma}/tep/hoantac")
def cay_hoan_tac(ma: str, body: CayCommit, p: dict = Depends(can_dang_nhap)):
    """{commit} – chỉ đảo commit `tep:`; commit khác 409 khong_phai_tep."""
    return _cay(p, lambda c: c.hoan_tac(ma, body.commit, p["nguoidung_id"]))


@router.get("/bonao/{ma}/tep/ghim")
def cay_ghim(ma: str, p: dict = Depends(can_dang_nhap)):
    """{ghim, mo}: thư mục ghim lên đầu / mở sẵn (P12, `_caytep.json`); thư mục không còn → không trả."""
    return _cay(p, lambda c: c.doc_ghim(ma))


@router.post("/bonao/{ma}/tep/ghim")
def cay_luu_ghim(ma: str, body: CayGhim, p: dict = Depends(can_dang_nhap)):
    """Lưu đè cả 02 danh sách (≤ 50 mục mỗi danh sách); trả bản đã lọc. 0 commit."""
    return _cay(p, lambda c: c.luu_ghim(ma, {"ghim": body.ghim, "mo": body.mo}))


class _TepTam(FileResponse):
    """Gửi 01 tệp tạm rồi xóa, kể cả khi đầu Range sai (thư viện trả 400 / 416 sớm, bỏ qua `background`) hoặc người dùng ngắt."""

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            Path(self.path).unlink(missing_ok=True)


@router.get("/bonao/{ma}/tep/nen")
def cay_nen(ma: str, duong: str = "", do: int = 0, p: dict = Depends(can_dang_nhap)):
    """do=1: {so_tep, co, ten} đo trước; không: tệp .zip (bỏ tên bắt đầu "."), tệp tạm xóa sau khi gửi · 413 quá trần."""
    kq = _cay(p, lambda c: c.nen(ma, duong, do=bool(do)))
    if do:
        return kq
    return _TepTam(kq["tep"], media_type="application/zip", filename=kq["ten"])


# ---- 0.12.4 T124-05 (QĐ469, QĐ473, QĐ476, QĐ483, QĐ839): màn sổ tri thức – chỉ Chủ. Lỗi {ma}: chi_chu 403 · khong_co 404 ·
# rong / khoa_bimat / chen_lenh / sai 400 · qua_dai 413 · da_khoa / khong_con / da_du / da_doi 409 · loi_ghi 500
class SuaMuc(BaseModel):
    ma: str
    noidung: str
    lydo: str | None = None


class GoMuc(BaseModel):
    ma: str
    lydo: str | None = None


class LuonGuiMuc(BaseModel):
    ma: str
    bat: StrictBool


def _so(lam):
    from maychu.hethong.mohinh import sotrithuc
    try:
        return lam(sotrithuc)
    except sotrithuc.LoiSo as e:
        raise HTTPException(e.http, {"ma": e.ma}) from None


@router.get("/bonao/mucluc")
def so_mucluc(hoithoai_id: str | None = None, p: dict = Depends(can_dang_nhap)):
    """0.12.5 T125-01 – lệnh `/memory`: {ten_bonao, so, loai: [{loai, so, muc, cat}]} của bộ não đang chọn (bộ não của cuộc
    `hoithoai_id`, không có → chung). Chỉ đọc. 403 chi_chu (QĐ483) · 404 khong_co_cuoc."""
    return _so(lambda s: s.muc_luc(hoithoai_id, p))


@router.get("/bonao/{ma}/trithuc")
def so_doc(ma: str, loai: str = "trithuc", p: dict = Depends(can_dang_nhap)):
    """{loai, tep, muc, het, so_hieuluc, so_chora, so_luongui, luongui_toida} – 01 tệp sổ (suthat | trithuc | quyetdinh | cauhoi)."""
    return _so(lambda s: s.doc(ma, loai, p))


@router.post("/bonao/{ma}/trithuc/sua")
def so_sua(ma: str, body: SuaMuc, p: dict = Depends(can_dang_nhap)):
    """{ma_moi, commit} – ô lý do để trống được (QĐ839)."""
    return _so(lambda s: s.sua(ma, body.ma, body.noidung, body.lydo, p))


@router.post("/bonao/{ma}/trithuc/go")
def so_go(ma: str, body: GoMuc, p: dict = Depends(can_dang_nhap)):
    """{commit} – hoàn tác qua /trithuc/hoantac."""
    return _so(lambda s: s.go(ma, body.ma, body.lydo, p))


@router.post("/bonao/{ma}/trithuc/luongui")
def so_luongui(ma: str, body: LuonGuiMuc, p: dict = Depends(can_dang_nhap)):
    """{commit} · 409 da_du (đủ 03 mục luôn gửi)."""
    return _so(lambda s: s.luon_gui(ma, body.ma, body.bat, p))


@router.post("/bonao/{ma}/trithuc/khoa")
def so_khoa(ma: str, body: LuonGuiMuc, p: dict = Depends(can_dang_nhap)):
    """{commit} – QĐ848 Khóa / Mở khóa (ghi / bỏ dấu @khoa đúng dòng)."""
    return _so(lambda s: s.khoa(ma, body.ma, body.bat, p))


@router.post("/bonao/{ma}/trithuc/hoantac")
def so_hoantac(ma: str, body: CayCommit, p: dict = Depends(can_dang_nhap)):
    """{commit} – chỉ commit sửa / gỡ / luôn gửi của màn này, khi sau nó sổ chưa đổi (409 da_doi)."""
    return _so(lambda s: s.hoan_tac(ma, body.commit, p))


class HocLai(BaseModel):
    tep: list[str] | None = None


class HoanTacHoc(BaseModel):
    tep: str


def _hoc(p: dict, lam):
    """T124-13: nhóm bị bỏ qua sau 03 lần học hỏng – chỉ Chủ (QĐ483, CDA 6.37.29). Lỗi `{ma}`: chi_chu 403 · khong_co 404 ·
    khong_con 409 (nhóm đã học lại / không có) · dang_hoc 409 (mẻ đang chạy, bấm lại sau)."""
    from maychu.dulieu import bonao
    from maychu.hethong.mohinh import hoc
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})
    try:
        return lam(hoc, bonao)
    except hoc.LoiHoc as e:
        raise HTTPException(e.http, {"ma": e.ma}) from None


@router.get("/bonao/{ma}/hoc/boqua")
def hoc_boqua(ma: str, p: dict = Depends(can_dang_nhap)):
    """{nhom: [{tep, me (hoc | ra), ngay, ly_do (loi | json_hong | loi_ghi), so, lan}], so_nhom, so} – cũ trước."""
    def lam(hoc, bonao):
        if ma != bonao.CHUNG and not bonao.ma_hop_le(ma):
            raise hoc.LoiHoc(404, "khong_co")
        ds = [{k: v for k, v in g.items() if k != "ma"} for g in hoc.ds_boqua(ma)]
        return {"nhom": ds, "so_nhom": len(ds), "so": sum(g["so"] for g in ds)}
    return _hoc(p, lam)


@router.post("/bonao/{ma}/hoc/hoclai")
def hoc_hoclai(ma: str, body: HocLai, p: dict = Depends(can_dang_nhap)):
    """{n (số sự việc / dòng vào mẻ sau), nhom} – thân {tep: [tên tệp mẻ]} hoặc trống = mọi nhóm."""
    return _hoc(p, lambda hoc, _bn: hoc.hoc_lai(ma, body.tep, p.get("vaitro")))


# 0.12.4 T124-11 (QĐ837, QĐ838, QĐ474, QĐ499 (4), QĐ483; CDA 6.37.9, 6.37.51): trang Tự học – chỉ Chủ (403 chi_chu). Hoàn
# tác lỗi {ma}: sai 400 · khong_co 404 · khong_con / da_doi / dang_hoc 409 · loi_ghi 500. Chữ báo: CDO (T8-29, T8-30).
@router.get("/bonao/{ma}/hoc")
def hoc_tongquan(ma: str, p: dict = Depends(can_dang_nhap)):
    """{so: {muc, me_hom_nay, lan_ghi, luot_ai}, lan_ghi: [≤ 12], nhat_ky: [≤ 12, mới trước], hoan_tac: {tep, dang}}."""
    return _hoc(p, lambda hoc, _bn: hoc.tong_quan(ma, p.get("vaitro")))


@router.post("/bonao/{ma}/hoc/hoantac")
def hoc_hoantac(ma: str, body: HoanTacHoc, p: dict = Depends(can_dang_nhap)):
    """{commit, luc (giờ của lần học đã hoàn tác)} – thân {tep: tên tệp nhật ký mẻ trang đang hiện}."""
    return _hoc(p, lambda hoc, _bn: hoc.hoan_tac_me(ma, body.tep, p.get("vaitro")))


# 0.12.5 T125-02 (QĐ477, QĐ859, QĐ497, QĐ509 S5; CDA phiếu 24 mục 6.38.1 L1–L4, 6.39 S1–S12): "lưu vào bộ não" – chỉ Chủ.
# Lỗi {ma, chu?}: chi_chu 403 · khong_co 404 · khong_lenh 400 · ngoai_thumuc / khong_tailieu / dang_hoc 409 · da_don 410 ·
# lỗi nạp kho giữ mã + câu của kho (sai_loai 415, can_drive 409, o_day 507).
class LuuBoNao(BaseModel):
    tin_id: str
    dong_y: bool = False


def _luubonao(lam):
    from maychu.hethong.mohinh import chungcat
    try:
        return lam(chungcat)
    except chungcat.LoiCC as e:
        raise HTTPException(e.http, {"ma": e.ma, **({"chu": e.chu} if e.chu else {})}) from None


@router.post("/trochuyen/{ma}/luubonao")
def luubonao(ma: str, body: LuuBoNao, p: dict = Depends(can_dang_nhap)):
    """{kq: hoi, so_me, so_tailieu} (> 01 mẻ, chưa đồng ý) | {kq: dang, so_me}."""
    return _luubonao(lambda cc: cc.bat_dau(ma, body.tin_id, body.dong_y, p))


@router.get("/trochuyen/{ma}/luubonao/{tin_id}")
def luubonao_xem(ma: str, tin_id: str, p: dict = Depends(can_dang_nhap)):
    """{kq: dang, me, so_me} | {kq: xong, so, so_me, tep, bonao} | {kq: trong | hoan | loi | json_hong | loi_ghi | dang_hoc}."""
    return _luubonao(lambda cc: cc.xem(ma, tin_id, p))

def _kho_doc(lam):
    """T121b-06: 03 đường chỉ đọc của ngăn kho – project / tài liệu không phải của mình → 404 (K7)."""
    from maychu.dulieu import kho as khotl
    try:
        return lam(khotl)
    except khotl.LoiKho as e:
        raise HTTPException(404 if e.ma == "khong_co" else e.ma_http, CHU_KHONG_CO_TC if e.ma == "khong_co" else {"ma": e.ma}) from None


# ---- 0.12.4 T124-12 (QĐ841, QĐ196, QĐ469; CDA phiếu 24 mục 6.37.12, 6.37.13, 6.37.15): khung thư mục 03 thẻ. Chủ thư
# mục; tệp bộ não và Đã học chỉ Chủ (QĐ483). Lỗi {ma}: khong_co 404 · chi_chu 403 · qua_dai 413 · rong / sai_loai / duong_sai
# / link_sai / link_noibo / khoa_bimat / chen_lenh 400 · da_du 409. Chữ báo lỗi: CDO soạn (giao diện T124-12).
class HuongDan(BaseModel):
    huongdan: str


class GanTaiLieu(BaseModel):
    loai: Literal["bonao", "link"]
    duongdan: str
    mota: str | None = None


class GhiChuThuMuc(BaseModel):
    loai: Literal["suthat", "trithuc", "quyetdinh", "cauhoi"]
    noidung: str


def _khung(lam):
    from maychu.hethong.mohinh import khungthumuc
    try:
        return lam(khungthumuc)
    except khungthumuc.LoiKhung as e:
        if e.ma == "khong_co":
            raise HTTPException(404, CHU_KHONG_CO_TC) from None
        raise HTTPException(e.ma_http, {"ma": e.ma}) from None


@router.get("/nhomtc/{ma}/huongdan")
def doc_huongdan_tm(ma: str, p: dict = Depends(can_dang_nhap)):
    """{thumuc, huongdan, toida, bonao} – bonao: mã bộ não của thư mục (ô Tìm trong Bộ não, M9)."""
    return _khung(lambda k: k.doc_huongdan(ma, p))


@router.post("/nhomtc/{ma}/huongdan")
def ghi_huongdan_tm(ma: str, body: HuongDan, p: dict = Depends(can_dang_nhap)):
    """Ghi đè (rỗng = xóa) · 413 qua_dai (> 4.000) · 400 khoa_bimat."""
    return _khung(lambda k: k.ghi_huongdan(ma, p, body.huongdan))


@router.get("/nhomtc/{ma}/tailieu")
def ds_tailieu_tm(ma: str, p: dict = Depends(can_dang_nhap)):
    """{tailieu: [{id, loai, duongdan, mota, ghim, con}]} – tệp bộ não + link đang gắn."""
    return _khung(lambda k: k.danh_sach_gan(ma, p))


@router.post("/nhomtc/{ma}/tailieu")
def gan_tailieu_tm(ma: str, body: GanTaiLieu, p: dict = Depends(can_dang_nhap)):
    """{tailieu, moi} · 400 duong_sai / link_sai / link_noibo · 403 chi_chu (tệp bộ não) · 409 da_du."""
    return _khung(lambda k: k.gan(ma, p, body.loai, body.duongdan, body.mota))


@router.delete("/nhomtc/{ma}/tailieu/{h16}")
def go_tailieu_tm(ma: str, h16: str, p: dict = Depends(can_dang_nhap)):
    """{tailieu_id, ketqua: da_go} – tệp trong bộ não giữ nguyên."""
    return _khung(lambda k: k.go_gan(ma, p, h16))


@router.post("/nhomtc/{ma}/tailieu/{h16}/ghim")
def ghim_tailieu_tm(ma: str, h16: str, body: GhimCuoc, p: dict = Depends(can_dang_nhap)):
    """{tailieu_id, ghim} – tài liệu kho, tệp bộ não, link."""
    return _khung(lambda k: k.ghim(ma, p, h16, body.ghim))


@router.get("/nhomtc/{ma}/dahoc")
def ds_dahoc_tm(ma: str, p: dict = Depends(can_dang_nhap)):
    """{muc: [{ma, loai, noidung, nguon, anh_ghi, tu}]} – mục sổ tri thức mang nhãn thư mục, còn hiệu lực."""
    return _khung(lambda k: k.ds_dahoc(ma, p))


@router.post("/nhomtc/{ma}/dahoc")
def them_dahoc_tm(ma: str, body: GhiChuThuMuc, p: dict = Depends(can_dang_nhap)):
    """{ma, commit} · 403 chi_chu · 413 qua_dai (> 300) · 400 khoa_bimat / chen_lenh / rong."""
    return _khung(lambda k: k.them_ghichu(ma, p, body.loai, body.noidung))


@router.get("/nhomtc/{ma}/kho")
def ds_kho(ma: str, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-06 (QĐ818, QĐ819): danh sách tài liệu kho của project `ma` + trạng thái Drive. 404."""
    return _kho_doc(lambda k: k.danh_sach(ma, p))


@router.get("/nhomtc/{ma}/kho/cu")
def ds_kho_cu(ma: str, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-06 (QĐ817 Khôi phục; M12): bản cũ (đã gỡ / đã bị thay) của kho project `ma`, ≤ 200 dòng. 404."""
    return _kho_doc(lambda k: k.ban_cu(ma, p))


@router.get("/nhomtc/{ma}/kho/tim")
def tim_kho(ma: str, q: str = "", p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-06 (M6): tìm trong kho của project `ma` (≤ 06 đoạn, theo điểm). 404."""
    return _kho_doc(lambda k: k.tim_kho(ma, q, p))


@router.get("/nhomtc/{ma}/kho/{h16}/chu")
def chu_kho(ma: str, h16: str, p: dict = Depends(can_dang_nhap)):
    """0.12.1b T121b-06 (M7): bản chữ AI đọc của 01 tài liệu. 404."""
    return _kho_doc(lambda k: k.ban_chu(ma, h16, p))


# ---- 0.11.0 P15 T6-01 (PD51; A19–A22; QĐ439): link chia sẻ hội thoại – không hạn dùng, 01 cuộc 01 link, thu hồi được
class DoiLienKet(BaseModel):
    nhan: str | None = None
    duongdan: str | None = None


def _lienket(lam):
    """A21, A22: link không có / đã thu hồi / của người khác → 404 (không lộ có tồn tại) · dữ liệu sai 400 · địa chỉ trùng 409."""
    from maychu.hethong.mohinh import chiase
    try:
        return lam()
    except LookupError:
        raise HTTPException(404, chiase.CHU["khong_ton_tai"]) from None
    except chiase.TrungDuongDan as e:
        raise HTTPException(409, str(e)) from None
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/trochuyen/{ma}/chiase")
def tao_chiase(ma: str, p: dict = Depends(can_dang_nhap)):
    """A19: {ma_lienket, duongdan, moc_tin_id, …} – đã có link thì dời mốc tới tin cuối, giữ mã · cuộc người khác / Đã xóa 404."""
    from maychu.hethong.mohinh import chiase
    kq = _menu(lambda: chiase.tao(ma, p["nguoidung_id"]))
    ghi_f04("chiase", "tao", f"link chia sẻ của cuộc {ma}", nguoi_id=p["nguoidung_id"])
    try:   # T6-05 (CDA phiếu 23 mục 30): chép tệp của tin ≤ mốc SAU COMMIT, ngoài khóa; lỗi → vòng mỗi giờ chép bù
        chiase.chep_tep(kq["ma_lienket"])
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).warning("chép tệp vào thư mục link chia sẻ lỗi", exc_info=True)
    return kq


@router.get("/chiase")
def ds_chiase(p: dict = Depends(can_dang_nhap)):
    """A20: {ds: [{ma_lienket, nhan, duongdan, luotxem, …}]} – link đang sống của người dùng."""
    from maychu.hethong.mohinh import chiase
    return {"ds": chiase.danh_sach(p["nguoidung_id"])}


@router.get("/chiase/{ma}/qr")
def qr_chiase(ma: str, request: Request, kieu: Literal["svg", "png"] = "svg", p: dict = Depends(can_dang_nhap)):
    """QĐ730: {qr_svg} – mã QR của link = base_url + đường link (trùng "Chép link"); chỉ chủ, link sống, cuộc không ở Đã xóa;
    0 ghi, 0 F04; `no-store` (CDA QD730-SOAT-KQ). QĐ739: `?kieu=png` → tệp .png nền trắng tải về `ma-qr-<địa chỉ hoặc mã>.png`."""
    from maychu.hethong.mohinh import chiase
    kq = _lienket(lambda: chiase.qr(ma, p["nguoidung_id"], str(request.base_url), kieu=kieu))
    if kieu == "png":
        return Response(kq["png"], media_type="image/png", headers={"Cache-Control": "no-store",
                        "Content-Disposition": ten_tai_ve(kq["ten"])})   # CDA SOAT-QD734-QD739 NÊN: cùng cách A36
    return JSONResponse(kq, headers={"Cache-Control": "no-store"})


@router.post("/chiase/{ma}/thuhoi")
def thuhoi_chiase(ma: str, p: dict = Depends(can_dang_nhap)):
    """A21: {thuhoi_luc} · 404."""
    from maychu.hethong.mohinh import chiase
    kq = _lienket(lambda: chiase.thuhoi(ma, p["nguoidung_id"]))
    ghi_f04("chiase", "thuhoi", f"thu hồi link chia sẻ {ma[:6]}…", nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/chiase/{ma}/doi")
def doi_chiase(ma: str, body: DoiLienKet, p: dict = Depends(can_dang_nhap)):
    """A22: {nhan, duongdan} · 400 (tên > 120, địa chỉ ngoài 3–64 / ký tự lạ) · 404 · 409 (địa chỉ trùng)."""
    from maychu.hethong.mohinh import chiase
    kq = _lienket(lambda: chiase.doi(ma, p["nguoidung_id"], body.nhan, body.duongdan))
    ghi_f04("chiase", "doi", f"đổi tên / địa chỉ link chia sẻ {ma[:6]}…", nguoi_id=p["nguoidung_id"])
    return kq


CHU_KHONG_CO_TC ="Không có cuộc trò chuyện này"   # câu 404 đã có của F35 (dùng lại cho T3-06, không đặt chữ mới)


# ---- 0.11.0 P21 T4-06 – A40–A42 đề xuất kỹ năng từ Trò chuyện (PD110; QĐ711, QĐ712, QĐ637; chữ K12, K13, K17, K18 TẠM) ----
def _dxk_ket_qua(kq: dict, xem: bool = False) -> dict:
    """404 K18 (mã sai, đã lưu, đã từ chối, đã xóa, cuộc người khác – không lộ có tồn tại) · 410 K12 · 409 K13 · 422 như A13.
    `xem` (A40): khóa `loi` là danh sách lỗi khuôn để thẻ hiện (nút Lưu tắt) – không phải 422."""
    if kq.get("khong_co"):
        raise HTTPException(404, kynang.CHU_P21["K18"])
    if kq.get("qua_han"):
        raise HTTPException(410, kynang.CHU_P21["K12"])
    if kq.get("xung_dot"):
        raise HTTPException(409, kq["chu"])
    if not xem:
        _loi_khuon(kq)
    return kq


def _dxk_quyen(p: dict) -> None:
    """A41, A42: chỉ Chủ (PD22 `duoc_phep` màn 27 `sua` – QĐ637); xét TRƯỚC khi đọc đề xuất (403 không lộ có tồn tại)."""
    if not quyen.duoc_phep(p, "man", "27", "sua"):
        raise HTTPException(403, kynang.CHU_P21["K17"])


@router.get("/trochuyen/de_xuat/{ma_dx}")
def xem_dexuat_trochuyen(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A40: người của cuộc – toàn văn (tạo mới) / trước – sau (nâng cấp) · 401 · 404 · 410."""
    return _dxk_ket_qua(kynang.xem_de_xuat_trochuyen(ma_dx, p["nguoidung_id"]), xem=True)


@router.post("/trochuyen/de_xuat/{ma_dx}/luu")
def luu_dexuat_trochuyen(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A41 "Lưu kỹ năng": 200 {ma, ban, chu, nhac, tin} · 401 · 403 · 404 · 409 · 410 · 422."""
    _dxk_quyen(p)
    return _dxk_ket_qua(kynang.luu_de_xuat_trochuyen(ma_dx, p["nguoidung_id"]))


@router.post("/trochuyen/de_xuat/{ma_dx}/tuchoi")
def tuchoi_dexuat_trochuyen(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A42 "Từ chối": 200 {tin} · 401 · 403 · 404 · 410."""
    _dxk_quyen(p)
    return _dxk_ket_qua(kynang.tuchoi_de_xuat_trochuyen(ma_dx, p["nguoidung_id"]))


@router.get("/trochuyen/{ma}")
def xem_trochuyen(ma: str, truoc: str | None = None, gioihan: int = trochuyen.TIN_MAC_DINH, p: dict = Depends(can_dang_nhap)):
    """T5-02 (PD48): 30 tin cuối + `con_cu`; `truoc` = mã tin mốc (tin cũ hơn mốc) · 400 (mốc không thuộc cuộc) · 404."""
    try:
        kq = trochuyen.xem(ma, p["nguoidung_id"], truoc=truoc, gioihan=gioihan)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    if kq is None:
        raise HTTPException(404, CHU_KHONG_CO_TC)
    return kq


class CongTacNen(BaseModel):
    bat: bool


@router.get("/trochuyen/{ma}/bantom")
def ban_tom_trochuyen(ma: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P13 T3-06 (QĐ725 (3)): "Xem bản tóm" → {hoithoai_id, tom_den_luot (0 = chưa có), luc, muc (06 mục [{chu, luot}]),
    chi_tiet}. Người không trong cuộc hoặc cuộc không có: 404 (câu lỗi F35 dùng lại – CPO N-T306-1)."""
    try:
        return trochuyen.ban_tom(ma, p["nguoidung_id"])
    except LookupError:   # CPO N-T306-1: người ngoài cuộc cũng 404 (trochuyen._cuoc_cua)
        raise HTTPException(404, CHU_KHONG_CO_TC) from None


@router.post("/trochuyen/{ma}/nen")
def nen_trochuyen(ma: str, body: CongTacNen, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P13 T3-06: công tắc "Tự tóm cuộc trò chuyện dài" của cuộc {bat} → {hoithoai_id, nen}; H07 `tuychon_ghim_json` khóa
    `nen` (0 cột). Cờ toàn hệ thống TẮT vẫn lưu (giao diện ẩn công tắc). F04 `trochuyen` / `tu_tom` 01 dòng / lần."""
    try:
        kq = trochuyen.dat_nen(ma, p["nguoidung_id"], body.bat)
    except LookupError:   # CPO N-T306-1: người ngoài cuộc cũng 404 (trochuyen._cuoc_cua)
        raise HTTPException(404, CHU_KHONG_CO_TC) from None
    ghi_f04(luot.LOAI, "tu_tom", f"{'bật' if kq['nen'] else 'tắt'} tự tóm hội thoại dài@{ma}", nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/trochuyen/{ma}/tuychon")
async def tuychon_trochuyen(ma: str, request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P17 T8-02 – A27 (PD62; CDA PTD-23 mục 46.2): {mohinh_id?, muc?, nhanh?} → 200 {tuychon: {mohinh_id, muc,
    nhanh}}; khóa vắng = giữ nguyên, null = bỏ chọn. 400 {detail, ma: mohinh_khong_hop_le | muc_khong_hop_le |
    khoa_khong_hop_le}; người ngoài cuộc / cuộc không có: 404 (CPO N-T306-1). F04 `trochuyen` / `tra_loi_nhanh` 01 dòng
    khi Trả lời nhanh đổi (bảng 12); đổi mô hình / mức: 0 dòng."""
    try:
        than = await request.json()
    except ValueError:
        than = None
    try:
        kq = await asyncio.to_thread(trochuyen.dat_tuychon, ma, p["nguoidung_id"], than)
    except LookupError:
        raise HTTPException(404, CHU_KHONG_CO_TC) from None
    except trochuyen.TuyChonSai as e:
        return JSONResponse({"detail": str(e), "ma": e.ma}, status_code=400)
    if kq["nhanh_doi"]:
        ghi_f04(luot.LOAI, "tra_loi_nhanh", f"{'bật' if kq['tuychon']['nhanh'] else 'tắt'} trả lời nhanh@{ma}",
                nguoi_id=p["nguoidung_id"])
    return {"tuychon": kq["tuychon"]}


@router.post("/trochuyen/goiy")
async def goiy_trochuyen(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P17 T8-07 – A28 (PD63; QĐ443; CDA PTD-23 mục 46.5 + M6 A): {hoithoai_id, dang_go? ≤ 500} → 200 {goiy: [≤ 05]}
    (rỗng khi không đoán được / hết hạn mức). Máy chủ tự đọc 06 tin cuối H08 sau kiểm chủ. 401 chưa đăng nhập; 404 cuộc không
    của người gọi; 409 {ma: goiy_tat} công tắc tắt (0 lượt AI); 409 {ma: dang_chay} cuộc đã có 01 lượt gợi ý đang chạy.
    0 dòng F04, không ghi chữ người dùng / chữ gợi ý (G04 chỉ số do `congai` ghi)."""
    try:
        than = await request.json()
    except ValueError:
        than = None
    than = than if isinstance(than, dict) else {}
    try:
        return await asyncio.to_thread(goiy.goi_y, than.get("hoithoai_id"), p["nguoidung_id"], than.get("dang_go"))
    except LookupError:
        raise HTTPException(404, CHU_KHONG_CO_TC) from None
    except goiy.Tat:
        return JSONResponse({"detail": "goiy_tat", "ma": "goiy_tat"}, status_code=409)
    except goiy.DangChay:
        return JSONResponse({"detail": "dang_chay", "ma": "dang_chay"}, status_code=409)
    except goiy.SaiDangGo:   # RA-T807-2: `dang_go` sai kiểu / > 500 ký tự
        return JSONResponse({"detail": "dang_go_sai", "ma": "dang_go_sai"}, status_code=400)


class CongTacGoiY(BaseModel):   # T8-07: chỉ nhận true / false (như `TinMoi.nhanh`)
    bat: StrictBool


def _chi_chu_linhvat(p: dict) -> None:
    """0.11.0 T10-05 (Bando 16q điều 8 "Chỉ Chủ đổi được ảnh của mình"; mẫu /mohinh/thutu): 02 đường đổi ảnh. 403 chỉ mang mã –
    chữ cho người dùng do giao diện đặt theo bảng chữ (chưa có chữ duyệt cho trường hợp này)."""
    if p.get("vaitro") != "chu":
        raise HTTPException(403, {"ma": "chi_chu"})


@router.post("/linhvat/anh_rieng")
async def linhvat_tai_anh(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-05 (QĐ429; Bando 16q; hợp đồng Dauvao_Cum10_CTO mục 2.1): thân = byte ảnh (0 multipart, 0 thư viện); đọc
    tới quá 2 MB thì dừng. Trả {anh, url}; lỗi 400 {loi: chữ G3 mục 7, ma}. F04 01 dòng khi ảnh đang dùng đổi.
    Chỉ Chủ (Bando 16q điều 8; CPO SUA-T1005-QUYEN): vai trò khác → 403 {ma: chi_chu}, kiểm trước khi đọc thân, 0 tệp ghi."""
    _chi_chu_linhvat(p)
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > linhvat.TOIDA_BYTE:
            break
    try:
        kq = await asyncio.to_thread(linhvat.luu, bytes(b), p["nguoidung_id"])
    except linhvat.LoiAnh as e:
        raise HTTPException(400, {"loi": linhvat.CHU_LOI, "ma": e.ma}) from None
    if kq.get("doi"):
        ghi_f04("linhvat", "anh_rieng", "tải ảnh linh vật riêng", nguoi_id=p["nguoidung_id"])
    return {"anh": kq["anh"], "url": "/api/linhvat/anh_rieng/" + kq["anh"]}


@router.get("/linhvat/anh_rieng")
def linhvat_anh_dang_dung(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-05: tên ảnh riêng đang dùng; chưa đặt hoặc mất tệp → null (linh vật gốc, 16q)."""
    return {"anh": linhvat.dang_dung()}


@router.get("/linhvat/anh_rieng/{ten}")
def linhvat_lay_anh(ten: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-05 (16q): chỉ phiên đăng nhập; tên đúng mẫu băm + có tệp, không thì 404 (không phân biệt); `nosniff`."""
    from fastapi.responses import FileResponse
    d = linhvat.duong(ten)
    if not d:
        raise HTTPException(404)
    return FileResponse(d, media_type=linhvat.KIEU[d.suffix[1:]], headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=31536000, immutable"})


@router.post("/linhvat/anh_rieng/goc")
def linhvat_ve_goc(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-05 (QĐ429): về linh vật gốc – P01 rỗng, xóa đúng tệp ảnh cũ; F04 01 dòng khi đổi. Chỉ Chủ (16q điều 8)."""
    _chi_chu_linhvat(p)
    kq = linhvat.ve_goc(p["nguoidung_id"])
    if kq.get("doi"):
        ghi_f04("linhvat", "anh_rieng", "về linh vật gốc", nguoi_id=p["nguoidung_id"])
    return {"anh": None}


@router.get("/linhvat/vitri")
def linhvat_vitri(p: dict = Depends(can_dang_nhap)):
    """0.11.2 T11-05 (QĐ799): chỗ linh vật nổi đã lưu của người đăng nhập {vitri: {ben, y} | null}; người theo phiên (F01 →
    A18), không theo thân. Chưa nối A18 / chưa lưu → null (giao diện giữ bản trình duyệt)."""
    ma = hoso.ma_a18(p["nguoidung_id"])
    return {"vitri": hoso.vitri_lv(ma) if ma else None}


@router.post("/linhvat/vitri")
async def linhvat_ghi_vitri(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.2 T11-05 (QĐ799; CDA KT-QD799): giao diện gọi khi thả linh vật. Thân {ben: trai | phai, y: số 0,06–0,94}
    (> 1 KB / không phải JSON / sai khuôn → 400 sai_than, 0 ghi); chưa nối A18 → 404 khong_co; 200 {ok, vitri}.
    Ghi đầu tệp hoso/<mã A18>.md (0 bảng, 0 cột), không gửi AI. Mọi người đã đăng nhập."""
    than = await _than_nho(request)
    if not isinstance(than, dict) or hoso.kiem_vitri_lv(than.get("ben"), than.get("y")) is None:
        return _loi_goi("sai_than", 400)
    ma = hoso.ma_a18(p["nguoidung_id"])
    if not ma:
        return _loi_goi("khong_co", 404)
    v = await asyncio.to_thread(hoso.ghi_vitri_lv, ma, than["ben"], than["y"])
    return {"ok": True, "vitri": v}


@router.get("/linhvat/menu")
def linhvat_menu(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-07 (QĐ428, QĐ454, QĐ692; hợp đồng Dauvao_Cum10_CTO mục 2.2): menu linh vật đang dùng
    {menu: {trangthai: macdinh | rieng | hong, rev, muc}} – mọi vai trò đã đăng nhập đều đọc được."""
    return {"menu": menu_linhvat.doc_menu()}


@router.post("/linhvat/menu")
async def linhvat_luu_menu(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-07: lưu menu {muc, rev_goc}. Chỉ Chủ (CPO HC-C10-12 A, mẫu đường lưu hình T10-05) – 403 {ma: chi_chu}
    trước khi đọc thân. Thân thô đọc tới quá trần thì dừng → 400 {ma: qua_lon}, chưa phân tích (CDA M11, H5). Lỗi
    {ma, o?, menu?}: 409 lech_rev (kèm menu đang lưu) · 400 sai_loai, thieu_truong, qua_nhieu, qua_lon, trung (CDA M15).
    F04 01 dòng khi đổi, không ghi nội dung câu hỏi / bộ lọc (CDA M14)."""
    _chi_chu_linhvat(p)
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > menu_linhvat.TOIDA_THAN:
            raise HTTPException(400, {"ma": "qua_lon"})
    try:
        kq = await asyncio.to_thread(menu_linhvat.luu_tho, bytes(b), p["nguoidung_id"])
    except menu_linhvat.LoiMenu as e:
        raise HTTPException(e.http, e.chi_tiet()) from None
    if kq["doi"]:
        ghi_f04("linhvat", "luu_menu", f"lưu menu linh vật ({len(kq['menu']['muc'])} mục)", nguoi_id=p["nguoidung_id"])
    return {"menu": kq["menu"], "doi": kq["doi"]}


@router.post("/giong/doc")
async def giong_doc(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-10a (QĐ447, QĐ451; Bando 16s bảng 8; hợp đồng Dauvao_Cum10_CTO dòng T10-10a, CPO 07/12 POST): thân JSON
    {chu ≤ 600 ký tự sau làm sạch, giong? hoaimy | namminh} → 200 audio/mpeg (`Cache-Control: no-store`). Lỗi {ma}: 400
    thieu_chu | qua_dai | sai_giong | qua_lon (thân > 8 KB, dừng đọc) · 429 qua_nhieu (> 60 lần / phút / người) · 502 edge_loi
    (máy chủ đã thử lại cùng giọng; giao diện thử lại 01 lần rồi dừng + báo – 0.11.2 T11-03). Mọi người đã đăng nhập; 0 dòng F04, không ghi chữ (điều 6), không lưu âm thanh (điều 8).
    """
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > giongdoc.TOIDA_THAN:
            raise HTTPException(400, {"ma": "qua_lon"})
    try:
        chu, giong = giongdoc.kiem_than(bytes(b))
        if not giongdoc.cho_doc(p["nguoidung_id"]):
            raise giongdoc.LoiDoc("qua_nhieu", 429)
        am = await giongdoc.tong_hop(chu, giong or await asyncio.to_thread(giongdoc.dang_dung))
    except giongdoc.LoiDoc as e:
        raise HTTPException(e.http, {"ma": e.ma}) from None
    return Response(content=am, media_type="audio/mpeg", headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@router.get("/giong/goi/trangthai")
def giong_goi_trangthai(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-11a (QĐ446, QĐ693 (2), QĐ703 (a); hợp đồng 02 đầu QĐ738 (1); CPO T1011a-LYDO, T1011a-CHUTAT-2): gọi giọng
    đã bật được chưa → {duoc_bat, nguon, ly_do}; ly_do ∈ chua_dang_nhap | nguon_khong_ho_tro | chu_tat | codex_cu |
    het_luot, null khi bật được.
    Máy chủ tính từ phiên + nguồn AI + bản Codex; không mở app-server, không ghi F04."""
    from maychu.hethong.giong import goi as giong_goi
    return giong_goi.trang_thai(p)


def _loi_goi(ma: str, http: int) -> JSONResponse:
    return JSONResponse({"detail": ma, "ma": ma}, status_code=http)   # CPO TRA-HOI-T1011b (1): khuôn {"detail", "ma"}


async def _than_nho(request: Request, tran: int = 1024):
    """Thân JSON ≤ `tran` byte của 02 đường cài đặt gọi giọng; quá cỡ / không phải JSON → None (đường gọi trả 400 sai_than)."""
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > tran:
            return None
    try:
        return json.loads(bytes(b).decode("utf-8")) if b else None
    except (UnicodeDecodeError, ValueError):
        return None


@router.get("/mohinh/mucsuynghi")
def muc_loaiviec(p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-13 (QĐ777; CDA phiếu 23 mục 133.3 D2): mức suy nghĩ theo loại việc {muc: {loại việc: mức}} – loại việc chưa
    đặt không có khóa (trang hiện mức mặc định của mô hình). Mọi vai trò đã đăng nhập đọc được."""
    return {"muc": danhmuc_mohinh.doc_muc_lv()}


@router.post("/mohinh/mucsuynghi")
async def dat_muc_loaiviec(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-13 (QĐ546 (5), QĐ777; CDA D2, D3, D5): đặt mức 01 loại việc {loai_viec, muc | null} → {muc: cả bảng}; null =
    về mặc định của mô hình. Thân > 1 KB dừng đọc / không phải JSON → 400 sai_than; 400 sai_loai_viec, sai_muc. F04 khi đổi.
    QĐ789 (anh 07/12/2026 16:38 "Đồng ý"): chỉ Chủ đổi – vai trò khác 403 chi_chu, kiểm trước khi đọc thân (khuôn /giong/goi/congtac)."""
    if p.get("vaitro") != "chu":
        return _loi_goi("chi_chu", 403)
    than = await _than_nho(request)
    if not isinstance(than, dict):
        return _loi_goi("sai_than", 400)
    lv, m = than.get("loai_viec"), than.get("muc")
    try:
        kq = await asyncio.to_thread(danhmuc_mohinh.dat_muc_lv, lv, m, p["nguoidung_id"])
    except danhmuc_mohinh.LoiMucLv as e:
        return _loi_goi(e.ma, 400)
    if kq["doi"]:
        ghi_f04("mohinh", "doi_muc_loaiviec", f"{lv}: {m or 'mặc định của mô hình'}", nguoi_id=p["nguoidung_id"])
    return {"muc": kq["muc"]}


@router.get("/giong/goi/congtac")
def giong_goi_congtac(p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-12b (QĐ693 (2), QĐ776; CPO TRA-HOI-T1012b (1) A): ô "Cách gọi" ChatGPT Live / Cơ bản = công tắc P01
    `goi_giong_live` → {bat}. Mọi vai trò đã đăng nhập đọc được."""
    from maychu.hethong.giong import goi as giong_goi
    return giong_goi.doc_congtac()


@router.post("/giong/goi/congtac")
async def giong_goi_dat_congtac(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-12b: đổi công tắc {bat} → {bat}; có hiệu lực ở cuộc gọi kế tiếp. Chỉ Chủ – 403 chi_chu, kiểm trước khi đọc
    thân; thân sai → 400 sai_than. F04 `giong` / `goi_live` 01 dòng khi đổi. Lỗi khuôn {detail, ma} như hợp đồng 2.3."""
    from maychu.hethong.giong import goi as giong_goi
    if p.get("vaitro") != "chu":
        return _loi_goi("chi_chu", 403)
    than = await _than_nho(request)
    try:
        kq = await asyncio.to_thread(giong_goi.dat_congtac, than.get("bat") if isinstance(than, dict) else None,
                                     p["nguoidung_id"])
    except giong_goi.LoiGoi as e:
        return _loi_goi(e.ma, e.http)
    if kq["doi"]:
        ghi_f04("giong", "goi_live", "ChatGPT Live khi gọi: " + ("bật" if kq["bat"] else "tắt"), nguoi_id=p["nguoidung_id"])
    return {"bat": kq["bat"]}


@router.get("/giong/goi/giong")
async def giong_goi_giong(p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-12b (QĐ694 (1) G03; CPO TRA-KQ-GIONG-T1012b): giọng khi gọi {giong: mã | null, ds: [mã]} – ds lấy từ
    app-server `thread/realtime/listVoices` (v3); chưa có nguồn / lỗi → []. Mọi vai trò đã đăng nhập đọc được."""
    from maychu.hethong.giong import goi as giong_goi
    return await asyncio.to_thread(giong_goi.doc_giong)


@router.post("/giong/goi/giong")
async def giong_goi_dat_giong(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-12b: đổi giọng khi gọi {giong: mã | "" | null} → {giong}; "" / null = Mặc định (QĐ186). Chỉ Chủ – 403
    chi_chu trước khi đọc thân; mã không có trong danh sách app-server → 400 sai_giong; thân sai → 400 sai_than. F04 khi đổi."""
    from maychu.hethong.giong import goi as giong_goi
    if p.get("vaitro") != "chu":
        return _loi_goi("chi_chu", 403)
    than = await _than_nho(request)
    if not isinstance(than, dict):
        return _loi_goi("sai_than", 400)
    try:
        kq = await asyncio.to_thread(giong_goi.dat_giong, than.get("giong"), p["nguoidung_id"])
    except giong_goi.LoiGoi as e:
        return _loi_goi(e.ma, e.http)
    if kq["doi"]:
        ghi_f04("giong", "doi_giong_goi", "đổi giọng khi gọi: " + (kq["giong"] or "mặc định"), nguoi_id=p["nguoidung_id"])
    return {"giong": kq["giong"]}


@router.post("/giong/goi")
async def giong_goi_bat(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-11b (QĐ446, QĐ449, QĐ703 (a); hợp đồng 02 đầu Dauvao_Cum10_CTO mục 2.3): bắt tay SDP {sdp, hoithoai_id?} →
    {cuoc_id, sdp}. Lỗi {detail, ma}: 400 sdp_sai (thân > 65 KB dừng đọc) · 404 khong_co · 409 dang_goi · 429 het_han_muc ·
    503 chua_duoc_bat | dung_co_ban · 504 het_gio. Mọi người đã đăng nhập (máy chủ tự xét bật được chưa – T10-11a)."""
    from maychu.hethong.giong import goi as giong_goi
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > giong_goi.TRAN_THAN:
            return _loi_goi("sdp_sai", 400)
    try:
        than = json.loads(bytes(b) or b"null")
    except ValueError:
        return _loi_goi("sdp_sai", 400)
    try:
        return await asyncio.to_thread(giong_goi.bat_dau, p, than)
    except giong_goi.LoiGoi as e:
        return _loi_goi(e.ma, e.http)


@router.post("/giong/goi/{cuoc_id}/ketthuc")
def giong_goi_ket(cuoc_id: str, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-11b: gác máy → {thoiluong_giay}; đã gác → trả số đã ghi; không phải cuộc của người gọi → 404 khong_co."""
    from maychu.hethong.giong import goi as giong_goi
    try:
        return giong_goi.ket_thuc(cuoc_id, p["nguoidung_id"])
    except LookupError:
        return _loi_goi("khong_co", 404)


@router.get("/giong/goi/{cuoc_id}/sukien")
async def giong_goi_sukien(cuoc_id: str, request: Request, tu: int = 0, p: dict = Depends(can_dang_nhap)):
    """0.11.1 T10-11b (CPO TRA-HOI-T1011b chọn A; CDA 133.5 B10): luồng sự kiện (SSE) của 01 cuộc gọi, khuôn như lượt
    trò chuyện: chu {vai, chu, xong, tin_id?} · hoithoai {hoithoai_id} · ket_thuc {ly_do}. Có `id:`, phát lại từ `tu` hoặc
    Last-Event-ID, 15 giây không có gì thì gửi dòng giữ kết nối. Cuộc người khác / không có → cùng 404 khong_co.
    Không gửi SDP."""
    from maychu.hethong.giong import goi as giong_goi
    c = giong_goi.lay_cuoc(cuoc_id, p["nguoidung_id"])
    if c is None:
        return _loi_goi("khong_co", 404)
    try:
        tu = max(tu, int(request.headers.get("last-event-id") or 0))
    except ValueError:
        pass

    async def phat():
        da = tu
        while True:
            ds = await asyncio.to_thread(c.doi, da, 15)
            if not ds:
                if c.ket_thuc:
                    return
                yield ": giu\n\n"
                continue
            for ev in ds:
                da = ev["so"]
                yield f"id: {ev['so']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                if ev["loai"] == "ket_thuc":
                    return

    return StreamingResponse(phat(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/giong")
def giong_dang_dung(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-10a: giọng đọc đang dùng {giong, ds: [mã]} – mọi vai trò đã đăng nhập đọc được."""
    return {"giong": giongdoc.dang_dung(), "ds": list(giongdoc.GIONG)}


@router.post("/giong")
async def giong_doi(request: Request, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T10-10a: đổi giọng đọc {giong} → {giong, doi}; có hiệu lực ngay. Chỉ Chủ (CPO HOI-T1010a-QUYEN (b)) – 403
    {ma: chi_chu}, kiểm trước khi đọc thân (mẫu _chi_chu_linhvat; CDA T10-10a); thân lỗi / mã lạ → 400 {ma: sai_giong};
    thân > 1 KB → 400 {ma: qua_lon}. F04 01 dòng khi đổi (chỉ mã giọng).
    """
    _chi_chu_linhvat(p)
    b = bytearray()
    async for khoi in request.stream():
        b += khoi
        if len(b) > 1024:
            raise HTTPException(400, {"ma": "qua_lon"})
    try:
        than = json.loads(bytes(b).decode("utf-8")) if b else None
    except (UnicodeDecodeError, ValueError):
        than = None
    try:
        kq = await asyncio.to_thread(giongdoc.dat, than.get("giong") if isinstance(than, dict) else None, p["nguoidung_id"])
    except giongdoc.LoiDoc as e:
        raise HTTPException(e.http, {"ma": e.ma}) from None
    if kq["doi"]:
        ghi_f04("giong", "doi_giong_doc", "đổi giọng đọc: " + kq["giong"], nguoi_id=p["nguoidung_id"])
    return kq


@router.get("/trochuyen/goiy/congtac")
def goiy_congtac(p: dict = Depends(can_dang_nhap)):
    """0.11.0 T8-07 PD63: công tắc "Gợi ý câu tiếp theo" (P01 `goiy_cautiep`, chưa có dòng = tắt) → {bat}."""
    return {"bat": goiy.bat()}


@router.post("/trochuyen/goiy/congtac")
def goiy_dat_congtac(body: CongTacGoiY, p: dict = Depends(can_dang_nhap)):
    """0.11.0 T8-07 PD63 (CDA 46.5): đường riêng bật / tắt gợi ý câu tiếp {bat} → {bat}; có hiệu lực ngay. F04 `trochuyen` /
    `goi_y_cau_tiep` 01 dòng khi giá trị đổi (bảng 6)."""
    from maychu.hethong.caidat import thongso
    kq = thongso.dat_goiy(body.bat, p["nguoidung_id"])
    if kq.get("loi"):
        raise HTTPException(400, kq["loi"])
    if kq.get("doi"):
        ghi_f04(luot.LOAI, "goi_y_cau_tiep", "bật gợi ý câu tiếp theo" if body.bat else "tắt gợi ý câu tiếp theo",
                nguoi_id=p["nguoidung_id"])
    return {"bat": body.bat}


@router.post("/trochuyen")
def gui_tin(body: TinMoi, p: dict = Depends(can_dang_nhap)):
    """N0: `nen` = true → mở 01 lượt chạy nền, trả ngay {hoithoai_id, hoi, luot_id}, trang theo dõi qua luồng sự kiện.
    Không có `nen` → đường đồng bộ cũ, trả {hoithoai_id, hoi, tra_loi} như trước N0 (giữ người gọi cũ)."""
    from maychu.hethong.mohinh import hoc
    mk_nen = {k: v.get_secret_value() for k, v in (body.mk_nen or {}).items() if k in body.tep} or None
    try:
        if body.hoc_boqua is not None and not body.nen:
            raise HTTPException(400, {"ma": "hoc_boqua_sai"})
        if body.nen:
            kq = trochuyen.bat_luot(body.hoithoai_id, p["nguoidung_id"], body.noidung, mohinh_id=body.mohinh_id,
                                    tep=body.tep, muc=body.muc, nhanh=body.nhanh, hoc_boqua=body.hoc_boqua,
                                    vaitro=p.get("vaitro"), mk_nen=mk_nen)
        else:
            kq = trochuyen.gui(body.hoithoai_id, p["nguoidung_id"], body.noidung, mohinh_id=body.mohinh_id, tep=body.tep,
                               muc=body.muc, nhanh=body.nhanh, mk_nen=mk_nen)
        if body.nhanh and body.hoithoai_id is None and not kq.get("trung"):   # T8-06: bảng 12 – như A27 bật Trả lời nhanh
            ghi_f04(luot.LOAI, "tra_loi_nhanh", f"bật trả lời nhanh@{kq['hoithoai_id']}", nguoi_id=p["nguoidung_id"])
        return kq
    except trochuyen.ChoCapNhat as e:   # QĐ347 H1, QĐ352: giao diện hiện câu báo trong khung chat, giữ câu hỏi ở ô nhập
        return JSONResponse({"detail": str(e), "ma": "cho_capnhat"}, status_code=409)
    except trochuyen.DangTraLoi as e:   # N2: gửi trùng lượt là 409, không phải 404
        raise HTTPException(409, str(e))
    except hoc.LoiHoc as e:   # T124-13: 403 chi_chu · 400 hoc_boqua_sai · 409 khong_con
        raise HTTPException(e.http, {"ma": e.ma}) from None
    except trochuyen.TuyChonSai as e:   # T8-03: mức cuộc mới sai → 400 có mã (trước ValueError – lớp con)
        return JSONResponse({"detail": str(e), "ma": e.ma}, status_code=400)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except PermissionError as e:
        raise HTTPException(404, str(e))


class CauCho(BaseModel):   # T8-04 A26 (CDA PTD-23 mục 46.4): câu gõ chen khi AI đang trả lời
    noidung: str | None = None
    tep_ids: list[str] = []


@router.post("/trochuyen/{ma}/cho")
def cho_trochuyen(ma: str, body: CauCho, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P17 T8-04 – A26: xếp câu cuối hàng chờ của cuộc → 200 {cho_id, vitri}. 404 cuộc không của người gọi; 400
    {"ma": "noidung_rong"}; 400 tệp không còn ở chỗ chờ (câu PD17); 409 {"ma": "hangcho_day"} (đủ 10). 0 dòng F04."""
    try:
        return trochuyen.xep_cho(ma, p["nguoidung_id"], body.noidung, body.tep_ids)
    except trochuyen.hangcho.NoiDungRong:
        return JSONResponse({"detail": "noidung_rong", "ma": "noidung_rong"}, status_code=400)
    except trochuyen.hangcho.HangChoDay:
        return JSONResponse({"detail": "hangcho_day", "ma": "hangcho_day"}, status_code=409)   # trang hiện chữ của mình
    except trochuyen.ChoCapNhat as e:   # hàng trống + máy rảnh → chạy ngay như gửi thẳng (QĐ347 H1)
        return JSONResponse({"detail": str(e), "ma": "cho_capnhat"}, status_code=409)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except PermissionError:
        raise HTTPException(404, CHU_KHONG_CO_TC) from None


@router.post("/trochuyen/cho/{cho_id}/huy")
def huy_cho_trochuyen(cho_id: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P17 T8-04 – A26: bỏ 01 câu chờ → 200 {ok: true}; 404 không có / không của người gọi; 409 {"ma": "da_chay"}."""
    try:
        return trochuyen.hangcho.huy(cho_id, p["nguoidung_id"])
    except trochuyen.hangcho.DaChay:
        return JSONResponse({"detail": "da_chay", "ma": "da_chay"}, status_code=409)
    except LookupError:
        raise HTTPException(404, CHU_KHONG_CO_TC) from None


CHU_LUOT_HET = "Câu trả lời này đã xong hoặc không còn chạy. {Gọi} mở lại cuộc trò chuyện để xem"   # QĐ358 (N2 câu 2), không dấu chấm cuối


@router.post("/trochuyen/luot/{luot_id}/dung")
def dung_luot(luot_id: str, p: dict = Depends(can_dang_nhap)):
    """0.11.0 P16 T7-01 – A23 (PD60, BV #22): người bấm Dừng lượt đang trả lời. 200 {"trangthai": "dung"}; lượt của người
    khác / không có → 404; lượt đã xong → 409 (cùng câu QĐ358 – 0 chữ mới). Kết quả dừng đi qua luồng sự kiện (`dung`);
    F04 01 dòng do nhánh `DaDung` ghi (không ghi thêm ở đây)."""
    try:
        return luot.dung(luot_id, p["nguoidung_id"])
    except LookupError:
        raise HTTPException(404, hoso.ghep_xungho(CHU_LUOT_HET, _hs(p))) from None
    except ValueError:
        raise HTTPException(409, hoso.ghep_xungho(CHU_LUOT_HET, _hs(p))) from None


@router.get("/trochuyen/luot/{luot_id}/sukien")
async def su_kien_luot(luot_id: str, request: Request, tu: int = 0, p: dict = Depends(can_dang_nhap)):
    """Luồng sự kiện (SSE) của 01 lượt: bat_dau, cho, chu, buoc, lam_lai, xong, dung, loi. Có số thứ tự (`id:`), phát
    lại từ `tu` hoặc `Last-Event-ID`; 15 giây không có gì thì gửi 01 dòng giữ kết nối. Lượt của người khác: 404."""
    lt = luot.lay(luot_id, p["nguoidung_id"])
    if lt is None:
        raise HTTPException(404, hoso.ghep_xungho(CHU_LUOT_HET, _hs(p)))
    try:
        tu = max(tu, int(request.headers.get("last-event-id") or 0))
    except ValueError:
        pass

    async def phat():
        da = tu
        while True:
            ds = await asyncio.to_thread(lt.doi, da, 15)
            if not ds:
                if lt.ket_thuc:
                    return
                yield ": giu\n\n"
                continue
            for ev in ds:
                da = ev["so"]
                yield f"id: {ev['so']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                if ev["loai"] in luot.KET_THUC:
                    return

    return StreamingResponse(phat(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------------- 0.11.0 P19 – cổng duyệt AI ghi tệp (A35–A37; QĐ707, QĐ709 (3), QĐ710 cách A; PTD-22 4.7b, 5.3) ----------------
# TAM P19-CHU – R13 cột A, chờ anh chốt (QĐ648): câu lỗi 409 A35 (tin đã xử lý / cuộc đang trả lời)
CHU_DUYET_409 = "Yêu cầu này đã được xử lý hoặc cuộc đang trả lời. Tải lại cuộc để xem trạng thái mới."
# R10 (QĐ1112): tệp AI tạo không còn trên máy chủ (T7)
CHU_TEP_DA_DON = trochuyen.CHU_TEP_DA_DON   # 01 chỗ (trochuyen) – dùng chung trang /s/
# TAM P19-CHU – R12 cột A, chờ anh chốt (QĐ648): trang web lớn hơn 5 MB chỉ tải về (`{n}` = số MB)
CHU_TEP_QUA_LON = trochuyen.CHU_TEP_QUA_LON
CHU_KHONG_CO = "Không có cuộc trò chuyện này"   # câu 404 đã có của F35 (dùng lại, không đặt chữ mới)
# PTD-22 5.3 (nguyên văn) – trang .html / .htm trong khung cách ly; K3 (CDA) – .svg (không `allow-scripts`)
CSP_XEM_TRANG = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                 "img-src data: blob:; font-src data:; media-src data: blob:; connect-src 'none'; form-action 'none'; "
                 "frame-src 'none'; worker-src 'none'; base-uri 'none'; frame-ancestors 'self'")
CSP_XEM_SVG = "sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'"


class DuyetTin(BaseModel):
    cho_phep: bool


@router.post("/trochuyen/tin/{tin_id}/duyet")
def duyet_tin(tin_id: str, body: DuyetTin, p: dict = Depends(can_dang_nhap)):
    """A35 (PD82): người của lượt (= chủ cuộc; GĐ 1 = Chủ) bấm Cho phép / Từ chối 01 tin xin duyệt. Chỉ đường này duyệt được
    (POST cần đầu báo `x-igm360` – chữ trong chat không duyệt được). Trả {luot_id, hoithoai_id, kq, tin} – lượt chạy tiếp
    nền, nghe `/trochuyen/luot/{luot_id}/sukien`; `kq` 'het_han' thì `luot_id` null. 0 khóa `ma_phien` / `session_id`."""
    try:
        return trochuyen.duyet(tin_id, p["nguoidung_id"], body.cho_phep)
    except trochuyen.LoiDuyet as e:
        if e.http == 404:
            raise HTTPException(404, CHU_KHONG_CO) from None
        if e.ma == "cho_hanmuc":   # R3: tin giữ "chờ", giao diện hiện R02 + giờ dùng lại
            raise HTTPException(409, {"ma": "cho_hanmuc", "den": e.den}) from None
        raise HTTPException(409, {"ma": e.ma, "chu": CHU_DUYET_409}) from None


def _so_mb(co: int) -> str:
    s = f"{co / (1024 * 1024):.1f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def _tep_ai(tin_id: str, so: int, p: dict, xem: bool) -> dict:
    try:
        return trochuyen.tep_ai(tin_id, so, p["nguoidung_id"], xem=xem)
    except trochuyen.LoiDuyet as e:
        if e.ma == "da_don":
            raise HTTPException(404, {"ma": "da_don", "chu": CHU_TEP_DA_DON}) from None
        if e.ma == "qua_lon":
            raise HTTPException(413, {"ma": "qua_lon", "chu": CHU_TEP_QUA_LON.replace("{n}", _so_mb(e.co or 0))}) from None
        raise HTTPException(404, CHU_KHONG_CO) from None


def ten_tai_ve(ten: str) -> str:
    """T1: `attachment; filename*=UTF-8''<tên mã hóa>` – bỏ ký tự điều khiển, `"`, `\\`, xuống dòng (RFC 6266 / 5987)."""
    from urllib.parse import quote
    sach = "".join(c for c in str(ten or "") if c >= " " and c not in ('"', "\\", "\x7f")).strip() or "tep"
    return "attachment; filename*=UTF-8''" + quote(sach, safe="")


@router.get("/trochuyen/tin/{tin_id}/tep/{so}")
def tai_tep_ai(tin_id: str, so: int, p: dict = Depends(can_dang_nhap)):
    """A36 (PD83; QĐ709 (3), PTD-22 4.7b T1–T9): tải tệp số `so` AI tạo – luôn `application/octet-stream`, `attachment`,
    `nosniff`, CSP `sandbox`, `no-store`. F04 `trochuyen` / `tai_ve` '<tên tệp qua `che`>@<mã cuộc>' (Đ3 CDA SOAT-P19-MAYCHU)."""
    from fastapi.responses import FileResponse
    from maychu.hethong.kekhoa.che import che
    t = _tep_ai(tin_id, so, p, False)
    ghi_f04(luot.LOAI, trochuyen.F04_DUYET["tai"], f"{che(t['ten'])}@{t['hoithoai_id']}", nguoi_id=p["nguoidung_id"])
    return FileResponse(t["duong"], media_type="application/octet-stream", headers={
        "Content-Disposition": ten_tai_ve(t["ten"]), "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox", "Cache-Control": "no-store"})


@router.get("/trochuyen/tin/{tin_id}/xem/{so}")
def xem_tep_ai(tin_id: str, so: int, p: dict = Depends(can_dang_nhap)):
    """A37 (PD84; QĐ710 cách A): xem `.html` / `.htm` (khung cách ly) và `.svg` (thẻ `<img>`) ≤ 5 MB; tệp khác → 404 (chỉ
    tải qua A36), > 5 MB → 413. Đầu phản hồi theo PTD-22 5.3 / K3; `khoidong.dau_bao_ve` không đè CSP, `X-Frame-Options` của
    đường này. F04 `trochuyen` / `xem_tep` 01 dòng / lần mở."""
    t = _tep_ai(tin_id, so, p, True)
    than = t["duong"].read_bytes()
    ghi_f04(luot.LOAI, trochuyen.F04_DUYET["xem"], f"{t['ten']}@{t['hoithoai_id']}", nguoi_id=p["nguoidung_id"])
    dau = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}
    if t["loai"] == "anh":
        return Response(than, media_type="image/svg+xml", headers={**dau, "Content-Security-Policy": CSP_XEM_SVG})
    return Response(than, media_type="text/html; charset=utf-8", headers={
        **dau, "Content-Security-Policy": CSP_XEM_TRANG, "X-Frame-Options": "SAMEORIGIN", "Referrer-Policy": "no-referrer"})


# ---------------- 0.11.0 P7 – màn 27 "Kỹ năng, quy tắc" (A10–A15; PD22: mọi đường kiểm `quyen.duoc_phep`) ----------------
# QĐ641 (19) (chữ đã duyệt, dùng từ GĐ 2 khi có tài khoản không phải Chủ): câu từ chối thao tác `sua`
CHU_KN_SUA = "Chỉ tài khoản Chủ tải tệp lên, đổi bản"
# TẠM – chưa có ở QĐ (P7): từ chối `xem` / `xuat` (GĐ 1 chỉ có tài khoản Chủ nên chưa ai gặp)
CHU_KN_XEM = "Tài khoản này chưa được mở màn Kỹ năng, quy tắc"


def _kn_quyen(p: dict, thaotac: str) -> None:
    if not quyen.duoc_phep(p, "man", "27", thaotac):
        raise HTTPException(403, CHU_KN_SUA if thaotac == "sua" else CHU_KN_XEM)


class TraVeBan(BaseModel):
    ban: int


class NgungKyNang(BaseModel):
    ngung: bool = True   # QĐ697 "Ngừng / Bật lại": false = Bật lại (cùng đường A14; khớp giao diện `app.js`)


@router.get("/kynang")
def ds_kynang(p: dict = Depends(can_dang_nhap)):
    """A10: {quytac, kynang, muc_canhbao} – quyền `xem`. Không có dòng lõi trong `quytac` = chưa có bộ quy tắc chung
    (giao diện tự hiện "Chưa có" – QĐ641 (06))."""
    _kn_quyen(p, "xem")
    return kynang.danh_sach()


@router.post("/kynang/tai_len")
async def tai_len_kynang(request: Request, p: dict = Depends(can_dang_nhap)):
    """A13 (PD26–PD28): thân yêu cầu = byte tệp `.md`. Sai khuôn → 422, `detail` = {loi: [{dong, ma_loi, chu,
    cach_sua}]} (`cach_sua` là phần P12 – để trống ở P7). Đạt → {kieu, ma, ban, chu} · {khong_doi: true, ban, chu}.
    Quyền `sua` (chỉ Chủ – QĐ637)."""
    _kn_quyen(p, "sua")
    # CDA DOC-KHOI-TIEUCHI, QĐ717: đọc theo khối; kỹ năng / phụ lục / quy tắc học dừng ở 12.000 ký tự; lõi dừng khi phần gửi
    # vượt mức chặn hoặc cả tệp vượt 02 × mức chặn (mức đọc ở thông số MỖI lần tải)
    kq = await _doc_tai_len(request)
    if "chu" in kq:
        kq = await asyncio.to_thread(kynang.tai_len, kq["chu"], p["nguoidung_id"])
    _loi_khuon(kq)
    if "loi_git" in kq:
        raise HTTPException(503, kq["loi_git"])
    return kq


async def _doc_tai_len(request: Request) -> dict:
    """Thân yêu cầu A13 / A43 đọc theo khối (CDA DOC-KHOI-TIEUCHI, QĐ717): kỹ năng / phụ lục / quy tắc học dừng ở 12.000 ký tự;
    lõi dừng khi phần gửi vượt mức chặn hoặc cả tệp vượt 02 × mức chặn (mức đọc ở thông số MỖI lần tải). Dừng sớm → {loi,
    dung_som} – P12: chỉ thêm chữ "Cách sửa:", 0 nút sửa / tách (không có cả tệp – `quytac.cach_sua_som`)."""
    doc = quytac.DocTaiLen(await asyncio.to_thread(quytac.muc_chan))
    kq = None
    async for khoi in request.stream():
        kq = doc.them(khoi)
        if kq is not None:
            break
    kq = kq or doc.xong()
    if "loi" in kq:
        kq = {**kq, "loi": quytac.cach_sua_som(kq["loi"])}
    return kq


def _loi_khuon(kq: dict) -> None:
    """422 `detail` = {loi: [{dong, ma_loi, chu, cach_sua, sua?, chon?, ma_de_xuat?}], tach?, tu_dong?} (P12 PD39)."""
    if "loi" in kq:
        raise HTTPException(422, {"loi": [{**x, "cach_sua": x.get("cach_sua")} for x in kq["loi"]],
                                  **{k: kq[k] for k in ("tach", "tu_dong", "da_luu") if kq.get(k)}})   # E3: da_luu (A45)


# ---- 0.11.0 P12 – bản đề xuất "AI sửa giúp" màn 27 (A43–A47; PD39–PD41; QĐ644 B, QĐ645, QĐ646; quyền `sua` – QĐ637) ----
class AiVietLai(BaseModel):
    so: int = 0   # tệp thứ mấy trong bản đề xuất (tách phụ lục có nhiều tệp)


def _dx_ket_qua(kq: dict) -> dict:
    if kq.get("khong_co"):
        raise HTTPException(404, kynang.CHU_TAM["khong_co"])
    if kq.get("qua_han"):
        raise HTTPException(410, quytac.CHU_SUA["11"])   # QĐ645 (11), bản vẽ Kynang_20_SuaGiup_6
    if kq.get("xung_dot"):
        raise HTTPException(409, quytac.CHU_SUA["14"])   # QĐ645 (14)
    _loi_khuon(kq)
    if "loi_git" in kq:
        raise HTTPException(503, kq["loi_git"])
    return kq


@router.post("/kynang/de_xuat")
async def tao_de_xuat_kynang(request: Request, kieu: str | None = None, ma: str | None = None, tach: str | None = None,
                             p: dict = Depends(can_dang_nhap)):
    """A43: thân = byte tệp (như A13, đọc theo khối – không đọc trọn tệp vượt trần, QĐ717); `kieu` = loại Chủ chọn khi `ma` mới
    (QĐ645 (05)); `ma` = "Dùng mã này" (QĐ645 (08)); `tach` = số Phần tách ra phụ lục, phẩy ngăn (QĐ645 (15)). Đạt → dữ liệu xem
    trước {ma_dx, het_han, than_giu, duyet_duoc, da_sua, tep}; không sửa được → 422 như A13."""
    _kn_quyen(p, "sua")
    kq = await _doc_tai_len(request)
    if "chu" in kq:
        ds = [x for x in (tach or "").split(",") if x.strip()] or None
        kq = await asyncio.to_thread(kynang.tao_de_xuat, kq["chu"], p["nguoidung_id"], kieu, ma, ds)
    return _dx_ket_qua(kq)


@router.get("/kynang/de_xuat/{ma_dx}")
def xem_de_xuat_kynang(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A44: xem lại bản đề xuất (404 không có, 410 hết hạn)."""
    _kn_quyen(p, "sua")
    return _dx_ket_qua(kynang.xem_de_xuat(ma_dx, p["nguoidung_id"]))


@router.post("/kynang/de_xuat/{ma_dx}/duyet")
def duyet_de_xuat_kynang(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A45 "Duyệt và tải lên": 200 {ma, chu (QĐ641 (18)), nhac (QĐ645 (14)), tep} · 404 · 409 (bản đang dùng đã đổi) · 410 · 422."""
    _kn_quyen(p, "sua")
    return _dx_ket_qua(kynang.duyet_de_xuat(ma_dx, p["nguoidung_id"]))


@router.post("/kynang/de_xuat/{ma_dx}/bo")
def bo_de_xuat_kynang(ma_dx: str, p: dict = Depends(can_dang_nhap)):
    """A46 "Bỏ bản sửa": xóa tệp đề xuất – {bo: true} · 404."""
    _kn_quyen(p, "sua")
    return _dx_ket_qua(kynang.bo_de_xuat(ma_dx, p["nguoidung_id"]))


@router.post("/kynang/de_xuat/{ma_dx}/ai_viet_lai")
async def ai_viet_lai_kynang(ma_dx: str, body: AiVietLai | None = None, p: dict = Depends(can_dang_nhap)):
    """A47 "AI viết lại mô tả" (PD41): 01 lượt AI, chỉ 03 trường ten / mota / khinao, thân khóa → {dx, loi_ai} · 404 · 410."""
    _kn_quyen(p, "sua")
    return _dx_ket_qua(await asyncio.to_thread(kynang.ai_viet_lai, ma_dx, p["nguoidung_id"], (body.so if body else 0)))


@router.get("/kynang/{ma}")
def xem_kynang(ma: str, p: dict = Depends(can_dang_nhap)):
    """A11: chi tiết 01 kỹ năng / quy tắc – quyền `xem`."""
    _kn_quyen(p, "xem")
    kq = kynang.chi_tiet(ma)
    if kq is None:
        raise HTTPException(404, kynang.CHU_TAM["khong_co"])
    return kq


@router.get("/kynang/{ma}/tep")
def tep_kynang(ma: str, p: dict = Depends(can_dang_nhap)):
    """A12 "Tải bản đang dùng": tệp `.md` – quyền `xuat` (thân kỹ năng là bí quyết – QĐ618, QĐ637)."""
    _kn_quyen(p, "xuat")
    kq = kynang.tep_dang_dung(ma)
    if kq is None:
        raise HTTPException(404, kynang.CHU_TAM["khong_co"])
    ten, du_lieu = kq
    return Response(du_lieu, media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{ten}"'})


@router.post("/kynang/{ma}/ngung")
def ngung_kynang(ma: str, body: NgungKyNang | None = None, p: dict = Depends(can_dang_nhap)):
    """A14: Ngừng (`{ngung: true}`, mặc định) / Bật lại (`{ngung: false}`) kỹ năng, phụ lục (QĐ697) – quyền `sua`."""
    _kn_quyen(p, "sua")
    kq = kynang.ngung(ma, p["nguoidung_id"], bat_lai=bool(body and not body.ngung))
    if kq.get("khong_co"):
        raise HTTPException(404, kynang.CHU_TAM["khong_co"])
    if kq.get("khong_ngung"):
        raise HTTPException(409, kynang.CHU_TAM["khong_ngung"])
    if "loi_git" in kq:
        raise HTTPException(503, kq["loi_git"])
    return kq


@router.post("/kynang/{ma}/tra_ve")
def tra_ve_kynang(ma: str, body: TraVeBan, p: dict = Depends(can_dang_nhap)):
    """A15: Trả về bản N = bản mới chép nội dung bản N – quyền `sua`. 404 mã / bản không có; 409 bản đang dùng."""
    _kn_quyen(p, "sua")
    kq = kynang.tra_ve(ma, body.ban, p["nguoidung_id"])
    if kq.get("khong_co"):
        raise HTTPException(404, kynang.CHU_TAM["khong_co_ban"])
    if kq.get("trung"):
        raise HTTPException(409, kynang.CHU_TAM["ban_dang_dung"])
    if "loi_git" in kq:
        raise HTTPException(503, kq["loi_git"])
    return kq


# ---------- 0.12.8 T128-02: Cổng nạp – màn 04 (QĐ887, QĐ897; `maychu/hethong/congnap.py`) ----------
# Hợp đồng 02 đầu: lỗi trả {"loi": <khóa>}; giao diện đổi khóa thành chữ.

def _nap_loi(e: "congnap.LoiNap") -> HTTPException:
    return HTTPException(e.http, {**e.them, "loi": e.ma})


def _nap_chay(ham, *doi):
    try:
        return ham(*doi)
    except congnap.LoiNap as e:
        raise _nap_loi(e) from None


@router.post("/congnap/tep")
async def nap_tep(request: Request, p: dict = Depends(can_dang_nhap)):
    """Nhận 01 tệp bất kỳ loại nào: thân = byte tệp, đầu báo `x-ten-tep` (như A04). Kiểm TRƯỚC khi đọc thân: quyền (403) →
    Google Drive (409 `chua_noi_drive`) → ổ trống (507 `het_cho`); nhận > 300 MB → 413 `qua_lon`. Trả {lonap_id, trung,
    trangthai, nhom, trangthai_day[, tao_luc]}; `trangthai_day`: cho_day (đang lưu lên Drive) | da_day | loi; `tao_luc`: khi
    trùng và người nạp được xem lô cũ."""
    ten = trochuyen.ten_tep(request.headers.get("x-ten-tep"))
    try:
        congnap.kiem_quyen(p, "sua")
        if not ten:
            raise congnap.LoiNap(400, "thieu_ten")
        await asyncio.to_thread(congnap.kiem_truoc, p, ten)
        w = await asyncio.to_thread(congnap.tep_nhan)
    except congnap.LoiNap as e:
        ghi_f04(congnap.LOAI, "nap", f"từ chối: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _nap_loi(e) from None
    xong = False
    try:
        async for khoi in request.stream():
            w.ghi(khoi)
        tep, bam, co = w.xong()
        xong = True
    except congnap.kho.LoiKho as e:
        ghi_f04(congnap.LOAI, "nap", f"từ chối: {e.ma}", ketqua="bichan", nguoi_id=p["nguoidung_id"])
        raise _nap_loi(congnap.doi_loi(e)) from None
    except OSError:
        raise HTTPException(400, {"loi": "loi_luu"}) from None
    finally:
        if not xong:
            w.huy()
    return await asyncio.to_thread(congnap.bat_dau, p, ten, tep, bam, co)


@router.get("/congnap/lo")
def nap_ds_lo(trang: int = 1, nhom: Literal["a", "b", "c"] | None = None, p: dict = Depends(can_dang_nhap)):
    """{ds: [{lonap_id, ten_hienthi, co_byte, trangthai, nhom, dinhdang, loai_byte, tao_luc, nguoi, trangthai_day}], tong,
    dem: {a, b, c}} – 20 lô / trang; `nhom` lọc `ds` và `tong`, không đổi `dem`."""
    _nap_chay(congnap.kiem_quyen, p, "xem")
    return congnap.ds_lo(p, trang, nhom)


@router.get("/congnap/lo/{lo}/xemtruoc")
def nap_xem_truoc(lo: str, p: dict = Depends(can_dang_nhap)):
    """(a) {nhom, sheet: [{ten, hang, so_hang, loi, …}], loi_tep?} · (b), (c) {nhom, loai_byte, co_byte, so_trang}; PDF, Word thêm
    {chi_hinh, co_so} (0.12.9, QĐ971)."""
    _nap_chay(congnap.kiem_quyen, p, "xem")
    return _nap_chay(congnap.xem_truoc, lo, p)


@router.get("/congnap/lo/{lo}/tai")
def nap_tai(lo: str, p: dict = Depends(can_dang_nhap)):
    """Tải bản gốc từ Google Drive, đúng mã băm đã nạp. Luôn tải xuống, không mở trong trình duyệt."""
    _nap_chay(congnap.kiem_quyen, p, "xuat")
    tep, ten = _nap_chay(congnap.lay_tep, lo, p)
    ghi_f04(congnap.LOAI, "tai", f"lô {lo}", nguoi_id=p["nguoidung_id"])
    return _TepTam(tep, media_type="application/octet-stream", headers={
        "Content-Disposition": ten_tai_ve(ten), "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox", "Cache-Control": "no-store"})


@router.post("/congnap/lo/{lo}/hoi_ai")
def nap_hoi_ai(lo: str, p: dict = Depends(can_dang_nhap)):
    """0.12.8 T128-06: {ma_tep, ten, co} – tệp của lô đã nằm ở chỗ chờ, giao diện gửi tin với `tep: [ma_tep]` như tệp tải lên.
    400 loi_luu · 403 khong_quyen · 404 khong_co · 409 chua_noi_drive, chua_co_bangoc, mat_tep_drive, lech_bam · 502 drive_loi · 507 het_cho."""
    _nap_chay(congnap.kiem_quyen, p, "xem")
    return _nap_chay(congnap.hoi_ai, lo, p)


@router.post("/congnap/lo/{lo}/doc")
def nap_doc(lo: str, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-H2 (QĐ905): cho AI đọc hiểu tệp của lô, chạy nền → {trangthai: "dangdoc"}; đang đọc thì không chạy thêm. Chưa ghi
    số liệu nào. 403 khong_quyen · 404 khong_co · 409 chua_co_bangoc, khong_phai_bang, da_xong, dang_capnhat, chua_noi_drive · 507 het_cho."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(doctep.bat_dau, lo, p)


@router.get("/congnap/lo/{lo}/doc")
def nap_doc_ketqua(lo: str, p: dict = Depends(can_dang_nhap)):
    """Lần đọc mới nhất: {trangthai: chua_doc | dangdoc | hoi | xem | cho_xacnhan | giu | bo, doc_lai, ly_do, loi_ma, luot, chua_doc: [{sheet, lydo,
    hang}], dung_lai_luc, …}; hoi, xem, cho_xacnhan kèm số sẽ ghi và câu hỏi (0.12.9 T129-B2)."""
    _nap_chay(congnap.kiem_quyen, p, "xem")
    return _nap_chay(doctep.ket_qua, lo, p)


@router.get("/congnap/lo/{lo}/sosanh")
def nap_so_sanh(lo: str, trang: int = Query(1, ge=1, le=10_000), p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-C1: các dòng đổi số so với số đang ghi, trang sau của `sosanh.dong` → {dong, con}. 403 khong_quyen · 404 khong_co."""
    _nap_chay(congnap.kiem_quyen, p, "xem")
    return _nap_chay(doctep.so_sanh, lo, trang, p)


class _TraLoiCau(BaseModel):
    cau: StrictStr
    chon: StrictStr | StrictInt | None = None
    them: dict | None = None
    ca: StrictBool = False


@router.post("/congnap/lo/{lo}/traloi")
def nap_traloi(lo: str, y: _TraLoiCau, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-B2: trả lời 01 câu máy hỏi, `chon` = null là đổi lại lần trả lời cuối của câu, `ca` = đổi lại cả câu → đúng khuôn của GET, đã tính lại. 403 khong_quyen · 404 khong_co · 409 cau_da_doi,
    da_xong · 422 chon_la · lỗi Google Drive khi phải đọc lại tệp."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(functools.partial(doctep.tra_loi, ca=y.ca), lo, y.cau, y.chon, y.them, p)


@router.post("/congnap/lo/{lo}/bo_bocuc")
def nap_bo_bocuc(lo: str, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-B2: tắt bố cục đã nhớ của lô, AI đọc lại → {trangthai: "dangdoc"}. 403 khong_quyen (chỉ Chủ) · 404 khong_co · 409 bocuc_moi, da_xong."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(doctep.bo_bocuc, lo, p)


@router.post("/congnap/lo/{lo}/bo_nhap")
def nap_bo_nhap(lo: str, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-B8: lô đã ghi, bỏ các câu trả lời lại chưa ghi → đúng khuôn của GET …/doc. 403 khong_quyen · 404 khong_co · 409 cau_da_doi, da_xong · lỗi Google
    Drive khi phải đọc lại tệp."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(doctep.bo_nhap, lo, p)


class _CauGo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goc: StrictStr
    cau: StrictStr | None = None
    phan: StrictStr | None = None
    tiep: StrictStr | None = None


class _ApCauGo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dau_thu: StrictStr = Field(max_length=64)


@router.post("/congnap/lo/{lo}/tudo", status_code=202)
def nap_cau_go(lo: str, y: _CauGo, p: dict = Depends(can_dang_nhap)):
    """0.12.9 (QĐ915, QĐ917): câu trả lời gõ tự do cho 01 câu hỏi (`cau`) hoặc 01 phần (`phan`), `tiep` = câu trước mà máy hỏi lại → 202 {id}; AI dịch, máy tính thử ở nền,
    xem ở `tudo` của GET …/doc. Chưa đổi số nào. 403 khong_quyen · 404 khong_co · 409 da_xong, dang_hieu, cau_da_doi, dang_capnhat · 422 goc_sai · lỗi Google Drive."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(caugo.gui, lo, y.model_dump(), p)


@router.post("/congnap/lo/{lo}/tudo/{id}/apdung")
def nap_cau_go_ap(lo: str, id: str, y: _ApCauGo, p: dict = Depends(can_dang_nhap)):
    """Người nạp bấm "Đúng, áp dụng" cho đúng bộ số đang hiện (`dau_thu`) → đúng khuôn của GET …/doc. 403 khong_quyen · 404 khong_co · 409 da_xong, cau_da_doi,
    da_doi (kèm `xem`: bộ số tính lại) · lỗi Google Drive."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(caugo.ap_dung, lo, id, y.dau_thu, p)


@router.post("/congnap/lo/{lo}/tudo/{id}/bo")
def nap_cau_go_bo(lo: str, id: str, p: dict = Depends(can_dang_nhap)):
    """Bỏ câu gõ đang làm dở, hoặc bỏ 01 câu "Sửa cách hiểu" đã áp → đúng khuôn của GET …/doc. 403 khong_quyen · 404 khong_co · 409 da_xong, cau_da_doi · lỗi Google Drive."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(caugo.bo, lo, id, p)


class _GhiLo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dau_xem: StrictStr | None = Field(max_length=64)
    ghi_lai: StrictBool = False


@router.post("/congnap/lo/{lo}/ghi")
def nap_ghi(lo: str, y: _GhiLo, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-C1: ghi số của lô vào Kho sạch đúng như màn vừa hiện (`dau_xem`) → {trangthai: "da_ghi", da_ghi, trung, bao_cao}. 403 khong_quyen, cho_xacnhan ·
    404 khong_co · 409 con_cau_hoi, so_da_doi (kèm `xem`), phai_doc_lai, khong_ghi_duoc, da_xong · 502 drive_loi · 503 ghi_loi."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(napghi.ghi, lo, y.dau_xem, y.ghi_lai, p)


class _LoaiBoLo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sua_tay: StrictInt = Field(0, ge=0)


@router.post("/congnap/lo/{lo}/loaibo")
def nap_loai_bo(lo: str, y: _LoaiBoLo, p: dict = Depends(can_dang_nhap)):
    """0.12.9 T129-B8b: số của lô rời báo cáo → {trangthai: "bo"}. `sua_tay` = `da_ghi.sua_tay` hộp hỏi vừa nêu. 403 khong_quyen · 404 khong_co ·
    409 con_lo_khac, chua_xong, so_da_doi (kèm `sua_tay` mới)."""
    _nap_chay(congnap.kiem_quyen, p, "sua")
    return _nap_chay(napghi.loai_bo, lo, p, y.sua_tay)


# ---------- 0.12.6 T126-01: Bộ mã chung – màn 06 (QĐ863, QĐ864; lớp ghi `maychu/dulieu/bomachung.py`) ----------
# Hợp đồng 02 đầu: lỗi trả {"loi": <khóa>, ...}; giao diện đổi khóa thành chữ. Mọi thao tác ghi: 01 dòng C20 + 01 dòng F04.

def _bmc_quyen(p: dict, thaotac: str) -> None:
    if not quyen.duoc_phep(p, "man", "06", thaotac):
        raise HTTPException(403, {"loi": "khong_quyen"})


def _bmc_chay(p: dict, viec: str, ham, khoa_gui=None):
    """Chạy 01 thao tác ghi: lỗi hợp đồng → HTTPException; đạt → ghi F04 (khác lần gửi trùng)."""
    try:
        kq = bomachung.chong_gui(khoa_gui, f"{p['nguoidung_id']}:{viec}", ham)
    except bomachung.LoiBMC as e:
        raise HTTPException(e.http, {"loi": e.ma, **e.them}) from None
    if not kq.get("trung"):
        ghi_f04("bomachung", viec, json.dumps({k: kq[k] for k in ("id", "ma", "kq", "dieuchinh_id") if k in kq},
                                               ensure_ascii=False), nguoi_id=p["nguoidung_id"])
    return kq


def _bmc_doc(ham):
    try:
        return ham()
    except bomachung.LoiBMC as e:
        raise HTTPException(e.http, {"loi": e.ma, **e.them}) from None


@router.get("/bomachung")
def bmc_tonghop(p: dict = Depends(can_dang_nhap)):
    """0.12.6 T126-02: số dòng cột trái + 03 ô số màn 06; `duoc_sua` để giao diện ẩn nút khi tài khoản chỉ xem."""
    _bmc_quyen(p, "xem")
    return {**bomachung.tong_hop(), "duoc_sua": quyen.duoc_phep(p, "man", "06", "sua")}


@router.get("/bomachung/{danhmuc}")
def bmc_danhsach(danhmuc: str, tim: str | None = None, trangthai: str | None = None, p: dict = Depends(can_dang_nhap)):
    _bmc_quyen(p, "xem")
    return _bmc_doc(lambda: bomachung.danh_sach(danhmuc, tim, trangthai))


@router.post("/bomachung/{danhmuc}")
def bmc_them(danhmuc: str, body: dict = Body({}), p: dict = Depends(can_dang_nhap)):
    _bmc_quyen(p, "sua")
    nguoi = bomachung.nguoi_tu_phien(p)
    dl = {k: v for k, v in body.items() if k != "khoa_gui"}
    return _bmc_chay(p, f"{danhmuc}:them", lambda: bomachung.them(danhmuc, dl, nguoi), body.get("khoa_gui"))


@router.post("/bomachung/{danhmuc}/hoantac")
def bmc_hoantac(danhmuc: str, body: dict = Body({}), p: dict = Depends(can_dang_nhap)):
    _bmc_quyen(p, "sua")
    nguoi = bomachung.nguoi_tu_phien(p)
    return _bmc_chay(p, f"{danhmuc}:hoantac", lambda: bomachung.hoan_tac(danhmuc, str(body.get("dieuchinh_id") or ""), nguoi),
                     body.get("khoa_gui"))


@router.get("/bomachung/{danhmuc}/{dong_id}/lichsu")
def bmc_lichsu(danhmuc: str, dong_id: str, p: dict = Depends(can_dang_nhap)):
    _bmc_quyen(p, "xem")
    return _bmc_doc(lambda: bomachung.lich_su(danhmuc, dong_id))


@router.post("/bomachung/{danhmuc}/{dong_id}/{thaotac}")
def bmc_thaotac(danhmuc: str, dong_id: str, thaotac: str, body: dict = Body({}), p: dict = Depends(can_dang_nhap)):
    """thaotac ∈ sua / xoa / ngung / dunglai / boghep; khác → 404 `thaotac_la`."""
    _bmc_quyen(p, "sua")
    nguoi = bomachung.nguoi_tu_phien(p)
    ham = {
        "sua": lambda: bomachung.sua(danhmuc, dong_id, body, nguoi),
        "xoa": lambda: bomachung.xoa(danhmuc, dong_id, nguoi),
        "ngung": lambda: bomachung.doi_trangthai(danhmuc, dong_id, "ngung", nguoi),
        "dunglai": lambda: bomachung.doi_trangthai(danhmuc, dong_id, "dung", nguoi),
        "boghep": lambda: bomachung.bo_ghep(danhmuc, dong_id, body.get("den_ngay"), nguoi),
    }.get(thaotac)
    if ham is None:
        raise HTTPException(404, {"loi": "thaotac_la"})
    return _bmc_chay(p, f"{danhmuc}:{thaotac}", ham, body.get("khoa_gui"))


# ---------- 0.12.6 T126-03: Tỷ giá – màn 07 (QĐ50, QĐ93, QĐ122, QĐ868 C; lớp ghi `maychu/hethong/tygia.py`) ----------

def _tg_quyen(p: dict, thaotac: str) -> None:
    if not quyen.duoc_phep(p, "man", "07", thaotac):
        raise HTTPException(403, {"loi": "khong_quyen"})


def _tg(ham):
    try:
        return ham()
    except tygia.LoiTyGia as e:
        raise HTTPException(e.http, {"loi": e.ma, **e.them}) from None


@router.get("/tygia")
def tg_thang(thang: str | None = None, p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "xem")
    return {**_tg(lambda: tygia.doc_thang(thang or muigio.hom_nay()[:7])), "hom_nay": muigio.hom_nay(),
            "duoc_sua": quyen.duoc_phep(p, "man", "07", "sua")}


@router.get("/tygia/ngay")
def tg_ngay(tu: str | None = None, den: str | None = None, truoc: str | None = None, gioi: str | None = None,
            p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "xem")
    return _tg(lambda: tygia.doc_ngay(tu, den, truoc, gioi))


@router.get("/tygia/thang")
def tg_ds_thang(p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "xem")
    return tygia.ds_thang()


@router.get("/tygia/moinhat")
def tg_moinhat(p: dict = Depends(can_dang_nhap)):
    """H11: giá gần nhất để giao diện quy đổi tiền AI sang đồng Việt lúc hiện (không lưu số quy đổi)."""
    _tg_quyen(p, "xem")
    return tygia.moi_nhat()


@router.post("/tygia/ngay")
def tg_nhap_ngay(body: dict = Body({}), p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "sua")
    kq = _tg(lambda: tygia.nhap_ngay(body, bomachung.nguoi_tu_phien(p)))
    if not kq.get("trung"):
        ghi_f04("tygia", "nhap_ngay", f"{body.get('cap')} {body.get('loai')} {body.get('ngay')}", nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/tygia/quantri/{thang}")
def tg_nhap_quantri(thang: str, body: dict = Body({}), p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "sua")
    kq = _tg(lambda: tygia.nhap_quantri(thang, body, bomachung.nguoi_tu_phien(p)))
    if not kq.get("trung"):
        ghi_f04("tygia", "nhap_quantri", f"{body.get('cap')} {thang}", nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/tygia/quantri/{thang}/khoa")
def tg_khoa_thang(thang: str, p: dict = Depends(can_dang_nhap)):
    _tg_quyen(p, "sua")
    kq = _tg(lambda: tygia.khoa_thang(thang, bomachung.nguoi_tu_phien(p)))
    ghi_f04("tygia", "khoa_thang", thang, nguoi_id=p["nguoidung_id"])
    return kq


@router.post("/tygia/laylai")
def tg_lay_lai(p: dict = Depends(can_dang_nhap)):
    """Nút "Lấy lại từ Vietcombank": đang lấy → 409 `dang_lay`; chưa đủ 05 phút → {kq: cho, con_giay}; lỗi nguồn → {kq: loi}."""
    _tg_quyen(p, "sua")
    kq = tygia.lay_tygia_vcb(ep=True)
    if kq["kq"] == "dang_lay":
        raise HTTPException(409, {"loi": "dang_lay"})
    ghi_f04("tygia", "lay_lai", kq["kq"], ketqua="dat" if kq["kq"] == "dat" else "loi", nguoi_id=p["nguoidung_id"])
    return kq


# ---------- Báo cáo điều hành (màn 03): 0.12.9 T129-R1 ----------

def _dh_quyen(p: dict) -> None:
    if not quyen.duoc_phep(p, "man", "03", "xem"):
        raise HTTPException(403, {"loi": "khong_quyen"})


def _dh_doc(p: dict, ham):
    _dh_quyen(p)
    cn = ketnoi.mo("Dulieu_Chinh")
    try:
        cn.execute("BEGIN")     # mọi câu đọc thấy cùng 01 trạng thái dữ liệu, kể cả khi có lô đang ghi
        return ham(cn)
    except baocao.LoiBaoCao as e:
        raise HTTPException(e.http, {"loi": e.ma, **e.them}) from None
    finally:
        cn.close()


@router.get("/dieuhanh/solieu")
def dh_solieu(ky: str | None = None, san: str | None = None, shop: str | None = None, p: dict = Depends(can_dang_nhap)):
    """Mọi số của màn trong 01 lần đọc: 04 thẻ, biểu đồ, 10 câu hỏi, xếp hạng, độ phủ. `ky` = 2026-12, 2026-W51, 2026-12-21; trống = tháng này."""
    return _dh_doc(p, lambda cn: baocao.so_lieu(cn, ky, san, shop, muigio.hom_nay()))


@router.get("/dieuhanh/dong")
def dh_dong(so: str, ky: str | None = None, san: str | None = None, shop: str | None = None, ngay: str | None = None, trang: int = Query(1, ge=1, le=10_000), p: dict = Depends(can_dang_nhap)):
    """Bấm 01 số: cách tính và các dòng tạo ra số, 100 dòng mỗi lần. `ngay` = 01 cột của biểu đồ."""
    return _dh_doc(p, lambda cn: donggoc.danh_sach(cn, so, ky, san, shop, ngay, trang, muigio.hom_nay()))


@router.get("/dieuhanh/dong/{dong}")
def dh_mot_dong(dong: str, so: str | None = None, tien: str | None = None, p: dict = Depends(can_dang_nhap)):
    """01 dòng gốc: tệp, trang tính, hàng, chữ trong từng ô. `so`, `tien` = số đang xem, để số cộng nhiều hàng kèm đủ số từng hàng."""
    return _dh_doc(p, lambda cn: donggoc.mot_dong(cn, dong, p, None, so, tien))


@router.get("/dieuhanh/vanhanh")
def dh_vanhanh(p: dict = Depends(can_dang_nhap)):
    """Dải vận hành, không theo bộ lọc: ổ cứng, sao lưu, việc chờ duyệt, tỷ giá, việc AI. Tách riêng để hỏng đường này thì số liệu vẫn hiện."""
    _dh_quyen(p)
    return baocao.van_hanh()
