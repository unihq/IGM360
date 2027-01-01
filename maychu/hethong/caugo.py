"""Câu trả lời gõ tự do ở Cổng nạp: nhận câu gõ → AI dịch ra thao tác, máy tính thử ở nền → người nạp bấm "Đúng, áp dụng" mới nhận (0.12.9 TD-d; QĐ915, QĐ917).

Câu vừa gõ nằm ở `tudo_dang` của kết quả đọc (G02), mỗi lô 01 câu; gõ sang câu hỏi khác thì chuỗi hỏi – đáp dở cất ở `tudo_cho`, theo từng câu hỏi (QĐ998). Câu đã nhận chuyển sang `tudo` để ghi cùng số. Chưa bấm áp dụng thì câu trả lời, số
sẽ ghi, nút ghi không đổi gì. Nhật ký chỉ có mã lô, mã câu gõ, tên loại lỗi; không có chữ người nạp gõ, kể cả khi lỗi."""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from pathlib import Path

from maychu.dulieu import bomachung, ketnoi, maso, muigio
from maychu.hethong import capnhat, congnap, doctep, tinhthu, xemso
from maychu.hethong.congnap import LoiNap
from maychu.hethong.mohinh import congai, dichcau, luot, tudo, tudogop
from maychu.hethong.taikhoan import quyen

log = logging.getLogger(__name__)
DUNG_HOI = 2             # số lượt liền nhau câu trả lời không làm rõ thêm thì dừng hỏi (QĐ1000)
_VAO = {"giu": "chiso_shop", "ghi": "chiso_shop", "thay": "chiso_shop"}


# ------------------------------------------------------------------ lô, câu đang hỏi
def _mo(lo: str, p: dict, thumuc) -> tuple:
    """(mã việc, kết quả đọc, tên tệp, đuôi tệp) của lô trả lời được. Lỗi như `doctep.tra_loi`."""
    tt, bam, ten, dinhdang = doctep._lo(lo, p, thumuc)
    if tt == "loaibo":
        raise LoiNap(409, "da_xong")
    r = doctep._doc_viec(lo, thumuc)
    kq = json.loads(r[1] or "{}") if r else {}
    if tt == "dangdoc" or doctep._tinh_trang("cho_xuly", bam, doctep._tom(kq, r[0]) if r else None, p)[0] not in ("hoi", "xem", "cho_xacnhan"):
        raise LoiNap(409, "cau_da_doi")
    return r[2], kq, ten, dinhdang


def _cau(lo: str, kq: dict, cau: str | None, phan: str | None, shop: list, ten: str, dinhdang: str, thumuc) -> tuple | None:
    """(câu như màn thấy, None khi sửa cách hiểu; câu của bước tự kiểm; `xemso._Xem` đang hiện câu đó); None = câu, phần đó nay không còn."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        x = doctep.dung_xem(cn, kq, shop, ten, dinhdang, lo, thumuc).x
    finally:
        cn.close()
    if phan is not None:
        ds = doctep.cac_phan(phan)
        return (None, tinhthu.cau_phan(*ds), x) if ds and {*ds} <= {k["i"] for k in x.goc["khoi"] if k["vung"]} else None
    if q := next((q for q in x.cau_gop() if q["id"] == cau), None):
        return x.cau(q), q, x
    c = next((q for q in doctep._xem(kq, shop, ten, dinhdang, lo, thumuc)["cau"] if q["id"] == cau), None)
    return (c, None, x) if c else None


def _pham_vi(c: dict | None, q: dict | None, x, bi_danh: dict) -> dict:
    if q:
        return tinhthu.pham_vi(x, q, bi_danh)
    return {"chon": [y["ma"] for y in c["chon"]], "phan": [], "dong": [], "trang": {}, "shop": [{"ma": s["ma"], "ten": s["ten"]} for s in x.shop.values()], "bi_danh": bi_danh}


def _duoc_ten(p: dict) -> bool:
    """Tên lạ, tên trùng chỉ người sửa được Bộ mã chung mới được nói là shop nào."""
    return quyen.duoc_phep(p, "man", "06", "sua")


def _cat(kq: dict) -> dict:
    """{câu hỏi, phần: chuỗi hỏi – đáp dở} của lô, gồm cả câu vừa gõ. AI đang đọc câu vừa gõ thì chưa đổi được."""
    cu = doctep.cau_go(kq)
    if cu and cu["trangthai"] == "dang_hieu":
        raise LoiNap(409, "dang_hieu")
    return (kq.get("tudo_cho") or {}) | ({doctep.khoa_go(cu): cu} if cu else {})


def _lay_ra(viec: str, kq: dict, id_: str, thumuc) -> None:
    """Câu gõ `id_` đang cất: đưa ra làm câu vừa gõ, cất câu kia."""
    if not any(d["id"] == id_ for d in (kq.get("tudo_cho") or {}).values()):
        return
    cho = _cat(kq)
    d = cho.pop(next(k for k, d in cho.items() if d["id"] == id_))
    if not doctep._luu_lai(viec, {"tudo_dang": d, "tudo_cho": cho}, None, thumuc, ((kq.get("tudo_dang") or {}).get("id"),)):
        raise LoiNap(409, "cau_da_doi")
    kq |= {"tudo_dang": d, "tudo_cho": cho}


# ------------------------------------------------------------------ nhận câu gõ
def gui(lo: str, y: dict, p: dict, thumuc: Path | None = None) -> dict:
    """Nhận câu gõ `y` = {goc, cau | phan, tiep}, chạy nền → {id}. `tiep` = mã câu trước của chính câu hỏi đó: đáp câu AI vừa hỏi; gõ tiếp sau khi chưa hiểu,
    sau khi AI lỗi; hoặc sửa lại câu trả lời cuối lúc đang xem cách hiểu. Lỗi: 404 khong_co · 403 khong_quyen (câu tên shop khi không
    được sửa Bộ mã chung) · 409 da_xong, cau_da_doi, dang_hieu, dang_capnhat · 422 goc_sai · lỗi Google Drive."""
    goc, cau, phan, tiep = y["goc"].strip(), y.get("cau"), y.get("phan"), y.get("tiep")
    if not 1 <= len(goc) <= tudo.GOC_TOIDA or (cau is None) == (phan is None):
        raise LoiNap(422, "goc_sai")
    viec, kq, ten, dinhdang = _mo(lo, p, thumuc)
    cho, chuoi = _cat(kq), {"chuoi": [], "hoi": None, "dem": 0}
    cu = cho.pop(doctep.khoa_go({"cau": cau, "phan": phan}), None)
    if tiep is not None:
        if not cu or cu["id"] != tiep:
            raise LoiNap(409, "cau_da_doi")
        chuoi = {f: cu[f] for f in chuoi}          # AI lỗi thì câu chưa đọc được không nằm trong `chuoi`: câu vừa gõ thay câu đó
        if cu["trangthai"] == "cho_ap":            # sửa lại: thay câu trả lời cuối, các câu trước giữ nguyên
            *truoc, cuoi = cu["chuoi"]
            chuoi = {"chuoi": truoc, "hoi": {"cau": cuoi["hoi"], "goi_y": cuoi["goi_y"]} if cuoi["hoi"] else None, "dem": 0}
    if capnhat.dang_cho():
        raise LoiNap(409, "dang_capnhat")
    m = _cau(lo, kq, cau, phan, doctep._shop(thumuc), ten, dinhdang, thumuc)
    if not m:
        raise LoiNap(409, "cau_da_doi")
    if m[0] and m[0]["ma"] in ("CH8", "CH9") and not _duoc_ten(p):
        raise LoiNap(403, "khong_quyen")
    congnap.kiem_truoc(p, ten, thumuc)
    nguoi = bomachung.nguoi_tu_phien(p)
    d = {"id": maso.tao(), "cau": cau, "phan": phan, "goc": goc, "trangthai": "dang_hieu", **chuoi, "boot": luot.BOOT_ID, "luc": muigio.gio_luu(), "nguoi": [nguoi["loai"], nguoi["id"]]}
    if not doctep._luu_lai(viec, {"tudo_dang": d, "tudo_cho": cho}, kq.get("lan", 0), thumuc, ((kq.get("tudo_dang") or {}).get("id"),)):
        raise LoiNap(409, "cau_da_doi")
    t = threading.Thread(target=_chay, args=(lo, viec, d, p, thumuc), name=f"caugo-{lo}", daemon=True)
    try:
        with doctep._KHOA:
            t.start()
            doctep._LUONG.add(t)
    except BaseException:
        doctep._luu_lai(viec, {"tudo_dang": d | {"trangthai": "loi", "loi_ma": "ai_loi"}}, None, thumuc, (d["id"],))
        raise
    return {"id": d["id"]}


def _chay(lo: str, viec: str, d: dict, p: dict, thumuc) -> None:
    try:
        try:
            moi = _hieu(lo, viec, d, p, thumuc)
        except Exception as e:  # noqa: BLE001 - câu gõ còn nguyên, các nút có sẵn vẫn bấm được
            log.warning("câu gõ %s của lô %s lỗi: %s", d["id"], lo, type(e).__name__)
            moi = {"trangthai": "loi", "loi_ma": "ai_loi"}
        doctep._luu_lai(viec, {"tudo_dang": moi and d | moi}, None, thumuc, (d["id"],))        # người nạp đã bỏ, đã gõ câu khác: kết quả về muộn, không dùng
        congnap._f04("caugo", f"lô {lo}: câu gõ {d['id']} {(moi or {}).get('loi_ma') or (moi or {}).get('trangthai') or 'không còn câu hỏi'}", p,
                     ketqua="loi" if moi and moi["trangthai"] == "loi" else "dat", thumuc=thumuc)
    except Exception as e:  # noqa: BLE001 - lần gửi sau thấy câu cũ vẫn đang chạy cho tới khi khởi động lại
        log.error("câu gõ %s của lô %s chưa lưu được: %s", d["id"], lo, type(e).__name__)
    finally:
        with doctep._KHOA:
            doctep._LUONG.discard(threading.current_thread())


def _hoi_ai(viec: str, thumuc, them: dict):
    """Hàm gọi AI cho `dichcau.dich`: đường chỉ chữ, không công cụ. Hết hạn mức mà hãng có báo giờ thì ghi `dung_lai_luc` vào `them`."""
    def hoi(de: str) -> tuple[str | None, str | None]:
        r = congai.goi(de, loai_viec=doctep.LOAI_VIEC, bo_kynang=True, giay=doctep.GIAY_AI, chi_chu=True, tra_toida=doctep.TRA_TOIDA, viecnen_id=viec, thumuc=thumuc)
        if isinstance(r.get("chu"), str) and not r.get("loi"):
            return r["chu"], None
        try:
            doctep._loi_ai(r, thumuc, them)
        except doctep._Giu as e:
            return None, "het_hanmuc" if e.ly_do == "het_hanmuc" else "ai_loi"
        return None, "ai_loi"
    return hoi


def _hieu(lo: str, viec: str, d: dict, p: dict, thumuc) -> dict | None:
    """AI dịch câu gõ rồi máy tính thử → các trường mới của câu gõ; None = trong lúc đó câu hỏi không còn."""
    _, kq, ten, dinhdang = _mo(lo, p, thumuc)
    shop = doctep._shop(thumuc)
    with doctep.TepGoc(lo, kq, shop, p, thumuc) as tep:
        if not (m := _cau(lo, kq, d["cau"], d["phan"], shop, ten, dinhdang, thumuc)):
            return None
        (c, q, x), them = m, {}
        nhin = tep.cho_ai()
        pv = _pham_vi(c, q, x, nhin["bi_danh"])
        vua = {"hoi": d["hoi"] and d["hoi"]["cau"], "goi_y": d["hoi"]["goi_y"] if d["hoi"] else [], "goc": d["goc"]}

        def thu(thaotac: list[dict], goc: str, cum: list[dict]) -> dict | None:
            nay, tep.kq, *_ = _mo(lo, p, thumuc)          # lúc AI chạy người nạp có thể đã trả lời câu khác
            return _thu(lo, tep, d | {"chuoi": [*d["chuoi"], vua], "goc_du": goc, "cum": cum, "thaotac": thaotac}, ten, dinhdang, thumuc)[0] if nay == viec else None
        r = dichcau.dich([*d["chuoi"], vua], c, q, pv, nhin, ten, _hoi_ai(viec, thumuc, them), thu, lambda cho: tep.cho_ai(pv["phan"], cho))
        if r["loi_ma"] in ("ai_loi", "het_hanmuc"):          # câu vừa gõ còn nguyên, chưa vào `chuoi`; câu AI đang hỏi giữ nguyên
            return {"trangthai": "loi", "loi_ma": r["loi_ma"], "dung_lai_luc": them.get("dung_lai_luc")}
        moi = {"chuoi": [*d["chuoi"], vua], "hoi": None, "dem": 0}
        if h := r["hoi"]:
            moi["dem"] = d["dem"] + 1 if h.pop("chua_ro_them") else 0
            if moi["dem"] < DUNG_HOI:
                return moi | {"trangthai": "hoi_lai", "hoi": h}
        if h or r["loi_ma"]:
            return moi | {"trangthai": "loi", "loi_ma": "chua_hieu", "dem": 0}
        return r["kq"] and moi | {"goc_du": r["goc"], "cum": r["cum"], "thaotac": r["thaotac"]} | r["kq"]


# ------------------------------------------------------------------ tính thử
def _thu(lo: str, tep, d: dict, ten: str, dinhdang: str, thumuc) -> tuple[dict | None, dict | None]:
    """Tính thử các thao tác đã dịch trên câu trả lời đang có của lô, không gọi AI → (phần màn thấy, kết quả tính nếu nhận). (None, None) = câu hỏi không còn; phần đầu có `hoi`
    = {ma, ly} là thao tác không khớp tệp."""
    kq, shop = tep.kq, tep.shop
    if not (m := _cau(lo, kq, d["cau"], d["phan"], shop, ten, dinhdang, thumuc)):
        return None, None
    c, q, x = m
    if not q:
        ra = _chon_san(d["thaotac"], c, kq)
    else:
        def xem(r: dict):
            cn = ketnoi.mo("Dulieu_Chinh", thumuc)
            try:
                return doctep.dung_xem(cn, kq | {"goi": r["goi"], "traloi": r["traloi"]}, shop, ten, dinhdang, lo, thumuc).x
            finally:
                cn.close()
        ra = tinhthu.thu(tep.tinh, xem, q, x, kq["traloi"], tep.cho_ai()["bi_danh"], d["goc_du"], d["thaotac"], d["cum"], d["id"], kq["cach_tach"], tuple(y["hoi"] for y in d["chuoi"] if y["hoi"]))
    if ra["hoi"]:
        return ra, None
    r = ra.pop("kq", None)
    ra.pop("traloi", None)
    return ra | {"trangthai": "cho_ap", "loi_ma": None}, r


def _chon_san(thaotac: list[dict], c: dict, kq: dict) -> dict:
    """Câu về số đã có ở báo cáo (CH13, CH15), không về dòng nào của tệp: đúng 01 thao tác chọn cách trả lời có sẵn; khác thì không khớp."""
    h = thaotac[0]
    ma = "de_cho" if h["ma"] == "de_cho" else h.get("chon")
    if len(thaotac) > 1 or h["ma"] not in ("chon", "de_cho") or ma not in [y["ma"] for y in c["chon"]]:
        return {"hieu": [], "hoi": {"ma": "dong", "ly": ["câu này chỉ nhận đúng 01 thao tác: chon 01 cách trả lời có sẵn, hoặc de_cho"]}}
    return {"hieu": [{"ma": "chon", "chon": ma, "so_dong": c["so_dong"]}], "hoi": None, "con_lai": 0, "so_doi": [], "doi_ten": False,
            "thu": [{"ghi_vao": _VAO.get(ma, "bo"), "shop": None, "ten": None, "tu": None, "den": None, "so_dong": c["so_dong"], "tien": []}], "tong": {"so_dong": c["so_dong"], "tien": []},
            "dau_thu": hashlib.sha256(json.dumps([c["id"], c["dau"], ma, kq.get("lan", 0)]).encode()).hexdigest()[:32]}


# ------------------------------------------------------------------ áp dụng, bỏ
def ap_dung(lo: str, id_: str, dau_thu: str, p: dict, thumuc: Path | None = None) -> dict:
    """Nhận câu gõ đang tính thử → như `doctep.ket_qua`. Máy tính lại từ tệp gốc; bộ số khác bộ người nạp vừa xem thì chưa nhận, trả bộ số mới. Bấm 02 lần: lần sau trả
    như lần đầu. Lỗi: 404 khong_co · 403 khong_quyen · 409 da_xong, cau_da_doi, da_doi (kèm `xem`) · lỗi Google Drive."""
    viec, kq, ten, dinhdang = _mo(lo, p, thumuc)
    _lay_ra(viec, kq, id_, thumuc)
    d = kq.get("tudo_dang")
    if not d or d["id"] != id_:
        if id_ in (kq.get("tudo") or {}):
            return doctep.ket_qua(lo, p, thumuc)
        raise LoiNap(404, "khong_co")
    if d["trangthai"] != "cho_ap":
        raise LoiNap(409, "da_doi", {"xem": doctep.ket_qua(lo, p, thumuc)})
    lan, shop = kq.get("lan", 0), doctep._shop(thumuc)
    with doctep.TepGoc(lo, kq, shop, p, thumuc) as tep:
        moi, so = _thu(lo, tep, d, ten, dinhdang, thumuc)
    if not moi:
        raise LoiNap(409, "cau_da_doi")
    if moi["hoi"] or moi["dau_thu"] != dau_thu:
        doctep._luu_lai(viec, {"tudo_dang": d | ({"trangthai": "loi", "loi_ma": "chua_hieu"} if moi["hoi"] else moi)}, lan, thumuc, (id_,))
        raise LoiNap(409, "da_doi", {"xem": doctep.ket_qua(lo, p, thumuc)})
    if moi["doi_ten"] and not _duoc_ten(p):
        raise LoiNap(403, "khong_quyen")
    luu = {"tudo": (kq.get("tudo") or {}) | {id_: {"cau": d["cau"], "phan": d["phan"], "goc": d["goc_du"], "chuoi": d["chuoi"], "thaotac": moi["hieu"], "nguoi": d["nguoi"], "luc": d["luc"]} | ({"so": moi["so_doi"]} if moi["so_doi"] else {})}, "tudo_dang": None}
    if so is None:           # câu về số đã có: như bấm nút
        return doctep.tra_loi(lo, d["cau"], moi["hieu"][0]["chon"], None, p, thumuc, (luu, id_))
    ra = doctep.luu_xem(lo, viec, luu | {"goi": so["goi"], "goi_thu": so["goi_thu"]} | doctep._phan_luu(so, kq, shop), lan, p, thumuc, (id_,))
    congnap._f04("caugo", f"lô {lo}: áp dụng câu gõ {id_}", p, thumuc=thumuc)
    return ra


def bo(lo: str, id_: str, p: dict, thumuc: Path | None = None) -> dict:
    """Bỏ câu gõ đang làm dở (kể cả khi AI đang dịch), hoặc bỏ 01 câu "Sửa cách hiểu" đã áp → như `doctep.ket_qua`. Câu đã áp cho câu hỏi thì bỏ bằng "Đổi" ở câu hỏi đó.
    Lỗi: 404 khong_co · 409 da_xong, cau_da_doi · lỗi Google Drive."""
    viec, kq, *_ = _mo(lo, p, thumuc)
    _lay_ra(viec, kq, id_, thumuc)
    if (kq.get("tudo_dang") or {}).get("id") == id_:
        doctep._luu_lai(viec, {"tudo_dang": None}, None, thumuc, (id_,))
        cau = kq["tudo_dang"]["cau"]
        if (kq["traloi"].get(cau) or {}).get("giu_trang"):          # cả trang nằm lại chỉ vì câu này: câu đã bỏ thì hàng đã rõ của trang ghi được (QĐ1134)
            return doctep.tra_loi(lo, cau, "de_cho", None, p, thumuc)
        return doctep.ket_qua(lo, p, thumuc)
    tra, hoi = dict(kq["traloi"]), {y["id"] for i, t in kq["traloi"].items() if i != tudogop.SUA for y in t.get("td") or ()}
    ds = (tra.pop(tudogop.SUA, None) or {}).get("td") or []
    con = [y | {"ap": []} if y["id"] == id_ else y for y in ds if y["id"] != id_ or id_ in hoi and y["ct"]]        # còn là câu trả lời của 01 câu hỏi: chỉ bỏ loại tiền, đơn vị
    if con == ds:
        raise LoiNap(404, "khong_co")
    if con:
        tra[tudogop.SUA] = kq["traloi"][tudogop.SUA] | {"td": con}
    shop = doctep._shop(thumuc)
    so = doctep.tinh_tu_tep(lo, kq, tra, shop, p, thumuc)
    if mat := [i for i, t in xemso.dang_dung(tra).items() if i != tudogop.SUA and any(y["ap"] for y in t.get("td") or ()) and i not in xemso.dang_dung(so["traloi"])]:          # câu hỏi hết hiện theo câu vừa bỏ: số đã gõ, hàng để chờ ở đó còn nguyên
        for i in mat:
            tra = tudogop.giu_so(tra, i, xemso.phan_cua(kq["goi"]), kq["cach_tach"]["khoi"], xemso.tra_loi_may(None, kq["traloi"]))
        so = doctep.tinh_tu_tep(lo, kq, tra, shop, p, thumuc)
    ra = doctep.luu_xem(lo, viec, {"goi": so["goi"], "goi_thu": so["goi_thu"]} | doctep._phan_luu(so, kq, shop), kq.get("lan", 0), p, thumuc)
    congnap._f04("caugo", f"lô {lo}: bỏ câu gõ {id_}", p, thumuc=thumuc)
    return ra
