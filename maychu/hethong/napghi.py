"""Bấm ghi, loại bỏ 01 lô ở Cổng nạp (0.12.9 T129-C1, B8, B8b; QĐ903, QĐ54, QĐ35).

Thứ tự 01 lần ghi: xem lại đúng bộ số người nạp vừa thấy → tải tệp gốc, tính lại → dòng gốc B03 → vị trí từng số ở G02 → 01 giao dịch Kho sạch (tính lại
lần nữa, khác thì 0 dòng) → nhớ bố cục, tên shop. Hỏng ở bước nào trước giao dịch thì Kho sạch chưa đổi, bấm ghi lại là đủ, không ghi đôi; hỏng ở bước nhớ
thì số vẫn đủ, lần sau hỏi lại."""
from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import threading
import time
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from maychu.dulieu import bomachung, ketnoi, maso, muigio
from maychu.hethong import bocuc, congnap, doctep, ghiso, xemso
from maychu.hethong.congnap import LoiNap
from maychu.hethong.mohinh import cachtach, docgia, neo, tudogop, tukiem

log = logging.getLogger(__name__)
GIU_LAN = 2                                                    # số lần ghi gần nhất còn giữ vị trí ở G02
_NGUON_A10 = {"tiktok": "tiktokshop", "shopee": "shopee"}      # nguồn tệp → nguồn mã ngoài ở A10
_KHOA: dict[str, threading.Lock] = defaultdict(threading.Lock)      # mỗi lô 01 người ghi tại 01 lúc


def _g02(lo: str, thumuc) -> tuple[str, dict] | None:
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = doctep._viec_moi(cn, lo, "id, ketqua_json")
    finally:
        cn.close()
    return (r[0], json.loads(r[1] or "{}")) if r else None


def _lo(lo: str, thumuc) -> tuple:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return cn.execute("SELECT trangthai, xong_luc FROM lonap WHERE id = ?", (lo,)).fetchone()
    finally:
        cn.close()


def _bao_cao(man: dict) -> dict:
    """Báo cáo mở ra sau khi ghi: tháng của ngày cuối trong tệp, kèm sàn, shop khi tệp chỉ có 01. Tệp chỉ có tổng tuần thì mở kỳ Tuần, vì số đó không có ở kỳ Tháng."""
    ds, den = man.get("theo_shop") or (), man.get("den") or ""
    shop = {x["shop"] for x in ds}
    tuan = den and any(x.get("tuan") for x in ds) and not any(x.get("ngay") or x.get("thang") for x in ds)
    return {"ky": (docgia.tuan_cua(den) if tuan else den[:7]) or None, "shop": next(iter(shop)) if len(shop) == 1 else None}


def ghi(lo: str, dau_xem: str | None, ghi_lai: bool, p: dict, thumuc: Path | None = None) -> dict:
    """Ghi số của lô vào Kho sạch → {trangthai: "da_ghi", da_ghi, trung, bao_cao}. Bấm lại cùng `dau_xem` thì trả kết quả cũ, `trung` = đúng. Lỗi: 404 khong_co ·
    409 con_cau_hoi, so_da_doi (kèm bộ số mới ở `xem`), phai_doc_lai, da_xong, khong_ghi_duoc · 403 cho_xacnhan · 409, 502 khi không lấy được tệp gốc · 503 ghi_loi."""
    doctep._lo(lo, p, thumuc)
    with _KHOA[lo]:
        ra = _ghi(lo, dau_xem, ghi_lai, p, thumuc)
    doctep.chuong_trung(thumuc)
    return ra


def _nhu_man(man: dict) -> dict:
    """Số người nạp đọc trên màn trước khi bấm Ghi: số sẽ ghi theo shop, số của từng phần, số cũ đổi, các dòng báo."""
    return {k: man.get(k) for k in ("theo_shop", "theo_shop_tong", "sosanh", "bao", "khop")} | {"phan": [{k: v for k, v in x.items() if k != "tinhtrang"} for x in man.get("phan") or ()]}


def _ghi(lo: str, dau_xem: str | None, ghi_lai: bool, p: dict, thumuc) -> dict:
    tt, luc_cu = _lo(lo, thumuc)
    if tt == "loaibo":
        raise LoiNap(409, "da_xong")
    g = _g02(lo, thumuc)
    man = doctep.ket_qua(lo, p, thumuc)
    if tt == "xong":
        lan = next((x for x in (g[1].get("ghi") or ()) if x["luc"] == luc_cu), None) if g else None
        # cùng bộ số với lần ghi trước và số đó vẫn đang ở Kho sạch: là bấm lại. Lô khác đã ghi đè thì phải ghi thật.
        # Lần chỉ ghi phần vừa trả lời (`mot_phan`) thì tệp ghi sau vẫn giữ số của nó, nên lúc nào cũng còn chỗ ghi lại: cùng dấu là yêu cầu gửi lại.
        if lan and dau_xem and lan["dau"] == dau_xem and (not ghi_lai if man.get("nhap") else lan.get("mot_phan") or not man.get("con_ghi")):
            return {"trangthai": "da_ghi", "da_ghi": man["da_ghi"], "trung": True, "bao_cao": _them_san(_bao_cao(man), thumuc)}
        if not ghi_lai:
            raise LoiNap(409, "so_da_doi", {"xem": man})
    if not g or "dau_xem" not in man:
        raise LoiNap(409, "phai_doc_lai")
    if any(q["traloi"] is None for q in man["cau"]) or any(d["phan"] for d in doctep.cau_do(g[1])):          # kể cả "Sửa cách hiểu" gõ ở máy khác mà chưa áp dụng
        raise LoiNap(409, "con_cau_hoi")
    if "cho_xacnhan" in (man["trangthai"], man["nhap"]):
        raise LoiNap(403, "cho_xacnhan")
    if not man["duoc_ghi"]:
        raise LoiNap(409, "khong_ghi_duoc")
    if man["dau_xem"] != dau_xem:
        raise LoiNap(409, "so_da_doi", {"xem": man})
    viec, kq = g
    shop = doctep._shop(thumuc)
    so = doctep.tinh_tu_tep(lo, kq, kq["traloi"], shop, p, thumuc)
    if so["goi"] != kq["goi"] or so["traloi"] != kq["traloi"]:      # bản lưu không còn đúng với tệp gốc
        moi = doctep.luu_xem(lo, viec, {k: so[k] for k in ("goi", "goi_thu", "traloi", "xong")} | {"con": so["con"], "lan": kq.get("lan", 0) + 1}, kq.get("lan", 0), p, thumuc)
        if so["goi"] == kq["goi"] and moi.get("dau_xem") and _nhu_man(moi) == _nhu_man(man):          # chỉ bỏ câu trả lời không còn câu hỏi (đã khai công ty cho shop từng để chờ): màn không đổi thì ghi luôn
            return _ghi(lo, moi["dau_xem"], ghi_lai, p, thumuc)
        raise LoiNap(409, "so_da_doi", {"xem": moi})
    o_tep = _o_tep(doctep.tinh_tu_tep(lo, _khong_nho(kq), bo_go, shop, p, thumuc)["goi"]) if (bo_go := _bo_so_go(kq["traloi"])) else {}
    _, _, ten, dinhdang = doctep._lo(lo, p, thumuc)
    nguon = (kq["cach_tach"] or {}).get("nguon_tep") or "khac"
    dung = lambda cn, ds_shop: doctep.dung_xem(cn, kq, ds_shop, ten, dinhdang, lo, thumuc)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        trung = dung(cn, shop)
        mot_phan = doctep.lan_truoc(cn, kq, lo, trung) is not None
    finally:
        cn.close()
    x = trung.x
    goc_het = _dong_goc(trung.x_du or x, so["bang"], lo, nguon, thumuc)
    hang_tep = _hang_tep(x)
    goc = {k: ma for k, ma in goc_het.items() if k in hang_tep}
    luc = muigio.gio_luu()
    vt, so_ngay = defaultdict(dict), defaultdict(dict)
    for (s, n), o in ghiso.so_tep(x).items():
        if o["gt"]:
            vt[s][n] = o["vt"]
            so_ngay[s][n] = {f: list(v) for f, v in o["gt"].items()}
    du_vt, o_du = defaultdict(dict), ghiso.so_tep(trung.x_du) if trung.x_du else {}
    for s, d in trung.du.items():           # ngày đã bỏ vì trùng số: đủ phần để tự về khi tệp giữ số đó bị loại bỏ (QĐ937)
        for n in d:
            vi = o_du[s, n]["vt"]
            du_vt[s][n] = {"vt": vi, "goc": [goc_het.get(tuple(y[0])) if y else None for y in vi]}
    cu = kq.get("ghi") or []
    _luu_ghi(viec, [{"luc": luc, "dau": dau_xem, "mot_phan": mot_phan, "ten": ten, "nguon": nguon, "vt": vt, "khoang": ghiso.khoang_tep(x), "tl": doctep.tl_nay(kq), "ten_shop": _ten_shop(x, kq), "trung": trung.nho, "so": so_ngay, "du": trung.du, "goc": trung.goc, "du_vt": du_vt, "cho": xemso.gop_cho(x.hang_cho(), man["cau"], man["bao"]), "thu": time.time_ns()}, *[y for y in cu if y["luc"] == luc_cu]][:GIU_LAN], thumuc)
    ban, khuon = _bo_cuc(so, kq, shop, thumuc, x)
    nguoi = bomachung.nguoi_tu_phien(p)

    def viet(cn) -> int:
        if tuple(cn.execute("SELECT trangthai, xong_luc FROM lonap WHERE id = ?", (lo,)).fetchone()) != (tt, luc_cu):
            raise ghiso.DaDoi
        tr = dung(cn, doctep._shop(thumuc))
        y = tr.x
        if tr.hoi or y.kq["cau"]:
            raise ghiso.DaDoi
        ss = ghiso.SoSanh(cn, y, lo, ten, nguon, kq.get("tl_cu"), thumuc, tr, doctep.lan_truoc(cn, kq, lo, tr))
        if ss.con_hoi or ss.dau(y.dau()) != dau_xem:
            raise ghiso.DaDoi
        return ghiso.ghi_kho(cn, ss, goc, _cho(y, kq), lo, khuon, (nguoi["loai"], nguoi["id"]), luc, _dv_lai(o_tep, y), _cau_go(kq, y))
    try:
        so_dong = congnap._giao_dich("Dulieu_Chinh", thumuc, viet)
    except Exception as e:
        _luu_ghi(viec, cu, thumuc)
        if isinstance(e, ghiso.DaDoi):
            raise LoiNap(409, "so_da_doi", {"xem": doctep.ket_qua(lo, p, thumuc)}) from None
        if isinstance(e, sqlite3.Error):
            log.error("ghi số lô %s lỗi: %s", lo, type(e).__name__)
            congnap._f04("ghi", f"lô {lo}: chưa ghi được ({type(e).__name__})", p, ketqua="loi", thumuc=thumuc)
            raise LoiNap(503, "ghi_loi") from None
        raise
    congnap._f04("ghi", f"lô {lo}: {'ghi lại ' if ghi_lai and tt == 'xong' else ''}{so_dong} hàng", p, thumuc=thumuc)
    truoc = next((y for y in cu if y["luc"] == luc_cu), {})
    _nho(ban, khuon, nguon, x, nguoi, thumuc, {t: ma for t, ma in (truoc.get("ten_shop") or {}).items() if {f"CH8::{t}"} & {*x.tl, *kq["traloi"]}}
         | {i.partition("::")[2]: y["chon"] for i, y in ((truoc.get("tl") or {}).get("traloi") or {}).items() if i.startswith("CH8::")}, _ten_chon(x, kq))
    return {"trangthai": "da_ghi", "da_ghi": doctep._da_ghi(lo, thumuc), "trung": False, "bao_cao": _them_san(_bao_cao(man), thumuc)}


def _khong_nho(kq: dict) -> dict:
    """Kết quả đọc khi máy không tự dùng số người nạp đã gõ ở tệp trước: số trong tệp là số, ô lỗi của chính tệp này."""
    nho = kq.get("tra_loi") or {}
    return kq | {"tra_loi": nho | xemso.mo_lai(nho, [xemso.KHO])}


def _bo_so_go(tl: dict) -> dict | None:
    """Các câu trả lời khi chưa có số nào gõ thay số trong tệp; không gõ số nào thì None."""
    la_so = lambda k: k.startswith("so:")
    if not any(la_so(k) for x in xemso.dang_dung(tl).values() for y in x.get("td") or () for a in y["ap"] for k in a["viec"]):
        return None
    bo = lambda ap: [a | {"viec": v} for a in ap if (v := {k: z for k, z in a["viec"].items() if not la_so(k)})]
    return {i: x | ({"td": [y | {"ap": bo(y["ap"])} for y in x["td"]]} if x.get("td") else {}) for i, x in tl.items()}


def _o_tep(goi: dict) -> dict[tuple, Decimal]:
    """{(trang, hàng, nhóm, chỉ số): số đọc được trong tệp}, đã nhân đơn vị; ô trống, ô lỗi không có mặt."""
    return {(k["trang"], d["hang"], d["nhom"], f): v[0] for k in xemso.mo_goi(goi)["khoi"] for ten in xemso.PHAN_DONG for d in k[ten] for f, v in d["gt"].items() if isinstance(v[0], Decimal)}


def _dv_lai(o_tep: dict, x) -> dict:
    """`o_tep` theo đơn vị người nạp chọn lại ở câu số lệch cỡ, sau bước tách."""
    dv = {(k["trang"], d["hang"], d["nhom"], f): n for k, d in x.het if o_tep for f, n in (d.get("dv_lai") or {}).items()}
    return {z: v * dv.get(z, 1) for z, v in o_tep.items()}


def _cau_go(kq: dict, x) -> list[dict]:
    """Các câu gõ đang tính vào số: câu gốc, cách hiểu đã nhận, số gõ thay (shop, ngày như lúc ghi), người và giờ gõ."""
    o = {(k["trang"], *v[2], f): {"shop": d["shop_ma"], "ngay": tukiem._Kiem.ngay(d)} for k, d in x.het if d.get("shop_ma") for f, v in d["gt"].items() if v[2]}
    lai = x.o_lai()
    so = lambda t: [y | o.get((y["trang"], y["hang"], y["cot"] and cachtach._so_cot(y["cot"]), y["truong"]), {}) for y in xemso.so_trong_tep(kq["goi"], t.get("so") or (), lai)]
    td = {y["id"]: i for i, x in xemso.dang_dung(kq["traloi"]).items() for y in x.get("td") or ()}
    return [{"id": i, **{k: t.get(k) for k in ("cau", "phan", "goc", "thaotac", "nguoi", "luc")}} | ({"so": y} if (y := so(t)) else {}) for i, t in (kq.get("tudo") or {}).items() if i in td]


def _them_san(bc: dict, thumuc) -> dict:
    return bc | {"san": next((s["san"] for s in doctep._shop(thumuc) if s["ma"] == bc["shop"]), None) if bc["shop"] else None}


def _luu_ghi(viec: str, ds: list, thumuc) -> None:
    congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute("UPDATE viecnen SET ketqua_json = json_set(ketqua_json, '$.ghi', json(?)) WHERE id = ?", (json.dumps(ds, ensure_ascii=False), viec)))


# ------------------------------------------------------------------ dòng gốc B03, hàng chờ
def _hang_tep(x) -> set[tuple]:
    """Mọi hàng số liệu của các bảng ghi vào Kho sạch, kể cả hàng trùng, hàng chờ."""
    return {(k["trang"], d["hang"]) for k in x.goc["khoi"] if k["khuon"] == ghiso.LOAI_DICH for d in k.get("cho_dong") or ()} \
        | {(k["trang"], d["hang"]) for k, d in x.het if k["khuon"] == ghiso.LOAI_DICH and d["so"]}


def _dong_goc(x, bang: dict, lo: str, nguon: str, thumuc) -> dict[tuple, str]:
    """Mỗi hàng số liệu 01 dòng B03, giữ chữ gốc → {(trang, hàng): mã dòng}. Hàng không có mã riêng nên khóa là nội dung + lần xuất hiện thứ mấy trong tệp:
    nạp lại không thêm dòng, 02 hàng giống hệt vẫn đủ 02 dòng."""
    hang, ds, dem = _hang_tep(x), [], defaultdict(int)
    for ten, t in neo.cac_trang(bang).items():
        for r in sorted(r for n, r in hang if n == ten):
            chu = json.dumps([[c, t.o[r][c][0]] for c in sorted(t.o.get(r, ()))], ensure_ascii=False)
            bam = hashlib.sha256(chu.encode()).hexdigest()
            dem[bam] += 1
            ds.append((ten, r, chu, bam, f"{bam}#{dem[bam]}"))
    fg = congnap._b02_lo(lo, thumuc)

    def viet(cn) -> dict:
        ra, luc = {}, muigio.gio_luu()
        for ten, r, chu, bam, ma in ds:
            cn.execute("INSERT OR IGNORE INTO banghigoc (id, lonap_id, filegoc_id, nguon, loai_dulieu, ma_doituong, dong_trongfile, lay_luc, noidung_json, mabam, vitri_luu)"
                       " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'vps')", (maso.tao(), lo, fg, nguon, ghiso.LOAI_DICH, ma, json.dumps([ten, r], ensure_ascii=False), luc, chu, bam))
            ra[ten, r] = cn.execute("SELECT id FROM banghigoc WHERE nguon = ? AND loai_dulieu = ? AND ma_doituong = ? AND mabam = ?", (nguon, ghiso.LOAI_DICH, ma, bam)).fetchone()[0]
        return ra
    return congnap._giao_dich("Hotho", thumuc, viet)


def _cho(x, kq: dict) -> list[dict]:
    """Các hàng của tệp chưa ghi: hàng người nạp để chờ."""
    ly = x.kq.get("ly_cho") or {}
    de_cho = {i.partition(":")[0] for i, y in kq["traloi"].items() if y["chon"] == "de_cho" and "::" not in i}
    chung = next(iter(de_cho)) if len(de_cho) == 1 else "khac"
    ra = {z: ly.get(z, chung) for z in x.kq["cho"]}
    chu = {z: kq["tudo"][y["id"]]["goc"] for v in xemso.dang_dung(kq["traloi"]).values() for y in v.get("td") or () if y["id"] in (kq.get("tudo") or {})
           for a in y["ap"] if any(k == "cho" or k.startswith("cho_so:") for k in a["viec"]) for z in tudogop.mo(a["dong"])}          # gõ để chờ: câu gõ là ghi chú của việc chờ
    ca = [(i, kq["tudo"][y["id"]]["goc"]) for v in xemso.dang_dung(kq["traloi"]).values() for y in v.get("td") or () if y["id"] in (kq.get("tudo") or {})
          for i, t in (y.get("tl") or {}).items() if t["chon"] == "de_cho"]          # gõ để chờ cả câu
    ghi = lambda z, ma: chu.get(z) or next((s for i, s in ca if i.startswith(f"{ma}:{z[0]}:")), None)
    return [{"trang": z[0], "hang": z[1], "ma": ma, "ghichu": ghi(z, ma)} for z, ma in sorted(ra.items(), key=lambda y: (*y[0][:2], str(y[0][2])))]


# ------------------------------------------------------------------ nhớ cho tệp sau
def _theo_shop(x, kq: dict, giu: dict | None = None, khoi: list | None = None) -> dict:
    """Loại tiền, đơn vị tệp không ghi mà người nạp vừa xác nhận, theo từng mã shop: `theo_shop` của `bocuc.lap`; `giu` = `giu_dv` của `xemso.tinh`; `khoi` = các phần
    của cách tách. Đơn vị nhớ riêng từng cột: `du_dv` = các (bảng, cột) mà mọi dòng đều được gõ đơn vị."""
    ai = {i for i, y in kq["traloi"].items() if i[:4] in ("CH3:", "CH14") and y.get("can") in ("so", "chu")}      # AI đọc ở chữ của riêng tệp này: tệp sau AI đọc lại, không nhớ
    ra, khac = {"don_vi": defaultdict(dict), "tien": defaultdict(dict), "shop": defaultdict(set), "khai": {}, "ai": sorted(ai)}, {q["trang"] for q in x.kq["bao"] if q["ma"] == "tien-go"}       # gõ khác chữ trong tệp: chỉ dùng cho tệp này
    bang = tudogop.bang_cua(x.goc["khoi"])
    td = tudogop.cua_may(x.tl)
    rieng = lambda k, d, f: (td.get((k["trang"], d["hang"], d["nhom"])) or {}).get(f"{f}:rieng")          # gõ riêng cho vài ngày, vài hàng: không nhớ
    go = {bang.get(k["i"]) for k, d in x.nhan if d.get("he_so_go")} - {None}          # bảng có dòng được gõ đơn vị
    cua = {k["i"]: k for k in x.goc["khoi"]}
    tien = {i: tudogop.khoa_tien(khoi[i - 1]) if khoi and i <= len(khoi) else [] for i in go}

    def don_vi(k, d) -> dict:          # {cột tiền của dòng: [đơn vị, cách] | None}
        i = bang[k["i"]]
        co = {tudogop.khoa_dv(k, d, f) for f, v in d["gt"].items() if f.partition("@")[0] in tukiem.TIEN and v[0] is not None} - {None}
        het = co | {y for y in tien[i] if not (cua[i].get("lap") and d["nhom"] is None) and tudogop.cot_nhom(cua[i], y, d["nhom"], False)}
        return {y: tudogop.don_vi(d.get("he_so_go"), y) for y in het}
    cho_ct = {i[5:] for i, y in x.tl.items() if i.startswith("CH9::") and y.get("chon") == "de_cho"}          # shop chưa khai công ty: số còn chờ nhưng loại tiền, đơn vị đã trả lời thì vẫn nhớ
    da_co = {id(d) for _, d in x.nhan}

    def tien_tl(k, d) -> str | None:
        """Loại tiền người nạp trả lời cho dòng, để nhớ. Dòng mà ô tiền đang để chờ thì chưa mang loại tiền: lấy ở chính câu trả lời của bảng (KT-0129-173)."""
        i = f"CH3:{k['trang']}:{k['i']}"
        if rieng(k, d, "tien") or k["trang"] in khac or i in ai:
            return None
        if d.get("tien_ma") or (k["trang"], d["hang"], d["nhom"]) not in x.kq["cho"]:
            return d.get("tien_tl") and d.get("tien_ma")
        y = kq["traloi"].get(i) or {}
        n = str((y.get("them") or {}).get(x.ten_moi(d)) if y.get("chon") == "theo_shop" else y.get("chon"))
        return n if len(n) == 3 and n.isupper() else None
    for k, d in x.het:          # cả hàng còn để chờ: loại tiền đã trả lời vẫn là của shop đó
        if (ma := d.get("shop_ma")) and (n := tien_tl(k, d)):
            ra["tien"][k["i"]][ma] = n
            if d.get("tien_ma"):
                ra["shop"][k["i"]].add(ma)
    for k, d in [*x.nhan, *((k, d) for k, d in x.het if d.get("shop_ma") in cho_ct and id(d) not in da_co)]:
        if (ma := d.get("shop_ma")) and d.get("tien_ma"):
            ra["shop"][k["i"]].add(ma)
            for y, dv in don_vi(k, d).items() if (i := bang.get(k["i"])) in go and d.get("he_so_go") else ():          # shop, cột không được gõ đơn vị thì không nhớ: tệp sau hỏi riêng
                if dv and dv[1] != "rieng":
                    co = ra["don_vi"][i].setdefault(y, {})
                    co[ma] = max(co.get(ma, 1), dv[0])
    du, thieu = set(), set()                # mọi dòng còn lại của bảng đều được gõ đơn vị ở cột đó mà không nêu shop: đủ căn cứ để nhớ như câu của cả cột (QĐ958)
    for k, d in x.nhan if go else ():
        if bang.get(k["i"]) in go and d.get("tien_ma"):
            for y, dv in don_vi(k, d).items():
                (du if dv and dv[1] == "bang" else thieu).add((bang[k["i"]], y))
    ra["du_dv"] = du - thieu
    ra["cho_ct"], ra["lai_cot"] = cho_ct, x.kq.get("lai_cot") or {}
    ra["giu"] = {}          # đơn vị đã nhớ ở tệp trước của từng shop: giữ cho tệp sau, câu trả lời của tệp này chỉ thay ở shop được hỏi hoặc được gõ
    for i, y in (giu or {}).items():
        _, _, p, khoa = i.split(":", 3)
        if p.isdigit():
            ra["giu"][int(p), khoa] = {s: n for s, n in y.items() if s not in ra["don_vi"].get(int(p), {}).get(khoa, {})}
    for i, y in kq["traloi"].items():
        if i.startswith("CH3::") and i[5:].partition(":")[0] in x.shop and y["chon"] != "de_cho" and not y.get("td") and i in kq["xong"] and (ghi := (kq["xong"][i].get("dulieu") or {}).get("ghi")):
            ra["khai"][f"{i[5:].partition(':')[0]}:{ghi}"] = y["chon"], [c["ma"] for c in kq["xong"][i]["chon"] if c["ma"] != "de_cho"]
    return ra


def _nho_tren(tl: dict, khoi: list, phan: dict) -> dict:
    """Ô shop, ô ngày trống được gõ "như hàng trên" ở mọi dòng của câu: nhớ như bấm nút đó."""
    ds = defaultdict(set)
    for khoa, v in tudogop.cua_may(tl).items():
        for f in ("shop", "ngay"):
            if f in v and khoa in phan:
                ds[phan[khoa], f].add(v[f] == "tren")
    return {f"CH6:{khoi[i - 1]['sheet']}:{i}:{f}": {"chon": "nhu_hang_tren"} for (i, f), y in ds.items() if y == {True}}


def _bo_cuc(so: dict, kq: dict, shop: list[dict], thumuc, x) -> tuple[dict | None, str | None]:
    """(bản ghi bố cục, mã). Trùng bố cục đang dùng thì lấy mã cũ, bản ghi là None."""
    try:
        tl = xemso.tra_loi_may(kq.get("tra_loi"), kq["traloi"]) | x.kq["ky_go"]
        goc = tudogop.gop_nhan(kq["cach_tach"], tl)
        theo = _theo_shop(x, kq, so.get("giu_dv"), tudogop.sua_ct(goc, tl)["khoi"])
        for i, khoa, y in [(i, khoa, y) for i, co in theo["don_vi"].items() for khoa, y in co.items()]:          # mọi dòng được gõ cùng 01 đơn vị ở cột đó: nhớ như bấm nút câu đơn vị
            if len(n := set(y.values())) == 1 and (i, khoa) in theo["du_dv"]:
                tl = {f"CH14:{goc['khoi'][i - 1]['sheet']}:{i}:{khoa}": {"chon": min(n)}} | tl
                del theo["don_vi"][i][khoa]
        tl = _nho_tren(tl, kq["cach_tach"]["khoi"], xemso.phan_cua(kq["goi"])) | tl
        ct = tudogop.nho_don_vi(tudogop.sua_ct(goc, tl), x.goc["khoi"], tl)          # nhớ cả cách đọc cột người nạp vừa sửa; đã sửa thì lập bản mới, không dùng tiếp bản cũ
        cu = bocuc.lay(kq["khuon_id"], thumuc) if kq.get("khuon_id") and ct is kq["cach_tach"] else None
        ban = bocuc.lap(so["bang"], ct, so["bi_danh"], tl, [s["ten"] for s in shop], so["da_xem"], kq.get("phai_hoi"), cu, x.kq["ky_mau"], theo)
        if cu is None:
            bocuc.them_ten(ban, thumuc)
        ma = bocuc.giong(ban, thumuc)
        return (None, ma) if ma else (ban, maso.tao())
    except Exception as e:  # noqa: BLE001 - không nhớ được bố cục thì vẫn ghi số, tệp sau AI đọc lại
        log.warning("chưa lập được bố cục: %s", type(e).__name__)
        return None, None


def _ten_shop(x, kq: dict) -> dict[str, str]:
    """Tên shop trong tệp → mã shop, những tên không phải hỏi: mở lại lô vẫn đúng shop này dù sau đó tên được nhớ cho shop khác. Dòng được gõ shop riêng
    thì mang tên shop mới, không nói tên trong tệp là shop nào (QĐ935)."""
    return {t: d["shop_ma"] for _, d in x.nhan if d.get("shop_ma") and (t := x.ten_moi(d)) and not {f"CH8::{t}"} & {*x.tl, *kq["traloi"]}}


def _ten_chon(x, kq: dict) -> dict[str, str]:
    """Tên shop trong tệp → mã shop người nạp đã chọn cho mọi dòng của tên đó, bằng nút hoặc bằng câu gõ. Chia theo ngày, theo hàng thì không có."""
    ra = {i.partition("::")[2]: y["chon"] for i, y in x.tl.items() if i.startswith("CH8::") and "td" not in (kq["traloi"].get(i) or {})}
    for i, y in kq["traloi"].items():
        ds = [h for a in y.get("td") or () for h in ((kq.get("tudo") or {}).get(a["id"]) or {}).get("thaotac") or ()] if i.startswith("CH8::") and y["chon"] == xemso.TU_DO else ()
        gan = [h for h in ds if h["ma"] == "shop" or h["ma"] == "dien_trong" and h["truong"] == "shop"]
        if len(gan) == 1 and gan[0]["ma"] == "shop" and "nut" not in {k for a in y["td"] for k in a} and set(gan[0]["cho"]) <= {"ten"}:
            ra[i.partition("::")[2]] = gan[0]["shop"]
    return ra


def _ten_nho(ten: str, thumuc) -> list[tuple]:
    """Các dòng A10 đang dùng của 01 tên shop → [(mã dòng, mã shop, từ ngày)]."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return [x[1:] for x in cn.execute("SELECT ma_ngoai, id, doituong_id, hieuluc_tu FROM ghep_mangoai WHERE doituong_loai = 'shop' AND hieuluc_den IS NULL AND ma_ngoai IS NOT NULL")
                if tukiem.ten_gon(x[0]) == ten]
    finally:
        cn.close()


def _nho(ban: dict | None, khuon: str | None, nguon: str, x, nguoi: dict, thumuc, ten_truoc: dict[str, str], chon: dict[str, str]) -> None:
    """Sau khi số đã vào Kho sạch: nhớ bố cục (B04), tên shop trong tệp (A10). Hỏng ở đây thì số vẫn đủ, tệp sau hỏi lại. `chon` = `_ten_chon`; `ten_truoc` = tên shop
    → mã shop của lần ghi trước: nay chọn khác thì đóng dòng đã nhớ theo lần đó."""
    try:
        if ban:
            bocuc.luu(ban, khuon, ghiso.LOAI_DICH, nguon, nguoi["id"], thumuc)
    except Exception as e:  # noqa: BLE001
        log.warning("chưa nhớ được bố cục: %s", type(e).__name__)
    ten = defaultdict(list)
    for _, d in x.nhan:
        t = x.ten_shop(d)
        s = x.shop.get(d.get("shop_ma"))
        if t and s and chon.get(t) == s["ma"]:
            ten[t, s["ma"]].append(tukiem._Kiem.dau_cuoi(d)[0])
    tu = {}
    for t, truoc in ten_truoc.items():
        if chon.get(t) == truoc:
            continue
        try:
            for id_, shop, bd in _ten_nho(t, thumuc):
                if shop == truoc:
                    tu[t] = max(muigio.hom_nay(thumuc), (date.fromisoformat(muigio.ngay_cua(bd, thumuc)) + timedelta(days=1)).isoformat())
                    bomachung.bo_ghep("mangoai", id_, tu[t], nguoi)
        except Exception as e:  # noqa: BLE001
            log.warning("chưa bỏ được tên shop đã nhớ: %s", type(e).__name__)
    for (t, ma), ngay in ten.items():
        try:
            if not _ten_nho(t, thumuc):
                bomachung.them_ghep("mangoai", {"nguon": _NGUON_A10.get(nguon, "file_so"), "ma_ngoai": t, "doituong_loai": "shop", "doituong_id": ma, "hieuluc_tu": tu.get(t) or min(ngay)}, nguoi)
        except Exception as e:  # noqa: BLE001
            log.warning("chưa nhớ được tên shop: %s", type(e).__name__)


# ------------------------------------------------------------------ loại bỏ lô, về dòng gốc
def loai_bo(lo: str, p: dict, sua_tay: int = 0, thumuc: Path | None = None) -> dict:
    """Lô rời báo cáo → {trangthai: "bo"}; đã loại bỏ rồi thì trả như vậy. `sua_tay` = số ô sửa tay sẽ mất mà người bấm đã thấy. 404 khong_co · 409 con_lo_khac
    (đang giữ số mà lô khác cũng có: ghi lại lô kia trước; kèm `tep_chung` = tên các tệp đó) · 409 chua_xong (đang đọc) · 409 so_da_doi (số ô sửa tay nay là `sua_tay`: hỏi lại)."""
    doctep._lo(lo, p, thumuc)
    with _KHOA[lo]:
        def viet(cn) -> bool:
            tt = cn.execute("SELECT trangthai FROM lonap WHERE id = ?", (lo,)).fetchone()[0]
            if tt == "loaibo":
                return False
            if tt == "dangdoc":
                raise LoiNap(409, "chua_xong")
            if tt == "xong" and (chung := ghiso.tep_chung(cn, lo, thumuc)):
                raise LoiNap(409, "con_lo_khac", {"tep_chung": chung})
            if (n := ghiso.sua_tay(cn, lo)) != sua_tay:
                raise LoiNap(409, "so_da_doi", {"sua_tay": n})
            ghiso.loai_bo(cn, lo, muigio.gio_luu(), thumuc)
            return True
        if congnap._giao_dich("Dulieu_Chinh", thumuc, viet):
            congnap._f04("loaibo", f"lô {lo}", p, thumuc=thumuc)
            doctep._chuong(lo, False, thumuc)
            doctep.chuong_trung(thumuc)
    return {"trangthai": "bo"}


def dong_goc(shop: str, ngay: str, truong: str, thumuc: Path | None = None) -> dict | None:
    """Số ở báo cáo lấy từ đâu: lô, tệp, trang tính, các hàng → {lo, ten, vi_tri: [[trang, hàng]], khoang?}. `ngay` = ngày, tuần hoặc tháng của dòng;
    `khoang` = [ngày đầu, ngày cuối] thật trong tệp khi tuần của tệp lệch tuần trên màn."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        c = next((c for c in ghiso.doc_kho(cn, [shop]) if c.con and (c.ngay, c.truong) == (ngay, truong)), None)
        x = c and c.lo and ghiso._dung_lan(cn, ghiso.vi_tri([c.lo], thumuc), c.lo)
    finally:
        cn.close()
    if not c:
        return None
    vt = ((x or {}).get("vt", {}).get(shop, {}).get(ngay) or [[], []])[truong in xemso.QC]
    k = ((x or {}).get("khoang") or {}).get(shop, {}).get(ngay)
    return {"lo": c.lo, "ten": x and x["ten"], "vi_tri": vt} | ({"khoang": k} if k else {})

