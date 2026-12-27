"""Tính thử 01 câu gõ tự do trên câu hỏi đang mở (0.12.9 TD-c; QĐ915, QĐ917): các thao tác đã kiểm → câu trả lời mới, số sẽ đổi. Không lưu gì, không gọi AI.

Máy áp thao tác vào từng dòng rồi chạy lại đúng các bước như khi bấm nút. Dòng nào câu gõ chưa nói tới, hoặc nói rồi mà vẫn chưa rõ, thì câu còn hỏi dòng đó:
`con_lai`. Người nạp bấm "Đúng, áp dụng" thì mới lưu `traloi`."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from decimal import Decimal

from maychu.hethong import xemso
from maychu.hethong.mohinh import cachtach, docgia, tudo, tudogop, tukiem
from maychu.hethong.mohinh.apcach import QC

_GO_LAI = {"tien_khac", "don_vi_khac", "cot_khac"}          # số gõ thay không còn đúng 01 cách hiểu
PHAN = "PHAN"            # câu gõ ở "Sửa cách hiểu": nói về cả 01 phần trong tệp, không trả lời câu hỏi nào


class _KhongRo(Exception):
    """Thao tác không áp được cho câu này → mã hỏi lại."""


def cau_phan(*phan: int) -> dict:
    """"Sửa cách hiểu" các phần `phan` của tệp (01 hàng trên màn gộp nhiều trang tính giống nhau): dùng như 01 câu hỏi về mọi dòng của các phần đó."""
    return {"ma": PHAN, "id": f"{PHAN}::{','.join(map(str, phan))}", "chon": [], "phan": [*phan]}


def _khoa_cua(x, q: dict) -> tuple[set, set]:
    """(các dòng câu gõ được nói tới, các dòng chỉ đổi khi câu gõ nêu đúng ngày, đúng hàng: câu gõ trước đã nói tới, đã bỏ, đã để chờ, hàng tổng, hàng đang chờ)."""
    (hoi, da), may = _dong_cua(x, q), tudogop.cua_may(x.tl)
    bo = {z for z in hoi if tudogop.bo_qua(may.get(z))}
    return hoi - bo, da | bo


def _dong_cua(x, q: dict) -> tuple[set, set]:
    """Như `_khoa_cua`, dòng đã bỏ, đã để chờ còn nằm chung với các dòng được nói tới."""
    if q["ma"] == PHAN and len(q["phan"]) > 1:
        moi = [_dong_cua(x, cau_phan(i)) for i in q["phan"]]
        hoi = set().union(*(a for a, _ in moi))
        return hoi, set().union(*(b for _, b in moi)) - hoi
    if q["ma"] == PHAN:
        k = next(k for k in x.goc["khoi"] if k["i"] == q["phan"][0])
        canh = k.get("canh")
        trong = lambda r, g: (canh is None or g == canh) and (bool(k["vung"]) and k["vung"][0] <= r <= k["vung"][1] or sum(y["trang"] == k["trang"] for y in x.goc["khoi"]) == 1)
        hoi = {(k["trang"], d["hang"], d["nhom"]) for y, d in x.het if y["i"] == k["i"]} or {(k["trang"], r, canh) for r in range(k["vung"][0], k["vung"][1] + 1)}
        go = {y for a in ((x.tl.get(tudogop.DONG) or {}).get("ds") or ()) for z in a["ap"] for y in tudogop.mo(z["dong"]) if y[0] == k["trang"] and trong(*y[1:])}
        return hoi, ({(k["trang"], r, canh) for r in k["hang_tong"] or ()} | {(k["trang"], d["hang"], d["nhom"]) for d in k["cho_dong"]} | go) - hoi
    hoi = x.khoa_cua(q)
    if xemso.cau_ten(q):
        hoi = hoi | xemso.cung_ten(x, hoi)
    return hoi, set(tudogop.mo(((x.tl.get(tudogop.DONG) or {}).get("cua") or {}).get(q["id"]) or ())) - hoi


def _dong_them(x, q: dict, hoi: set) -> dict[tuple, dict]:
    """Hàng câu gõ trước đã bỏ, đã để chờ ở chính câu `q` nên câu không giữ: bấm "Đổi" rồi gõ lại, nêu đúng hàng thì vẫn nhận (QĐ915) → {dòng: số liệu dòng}."""
    khoa, bang, viec = lambda k, d: (k["trang"], d["hang"], d["nhom"]), tudogop.bang_cua(x.goc["khoi"]), tudogop.cua_may(x.tl)
    ten = lambda k, d: xemso.cau_ten(q) and (d.get("shop_tep") or x.ten_shop(d)) or (k["trang"], bang.get(k["i"]))
    cung, cua = {ten(k, d) for k, d in x.het if khoa(k, d) in hoi}, {f"cho_so:{c['id']}" for c in _cung(q)}
    cho = lambda v: bool(cua & set(v)) or tudogop.bo_qua(v) and v.get("cho") in (None, q["ma"])
    return {z: d for k in x.goc["khoi"] for y in xemso.PHAN_DONG for d in k.get(y) or () for z in [khoa(k, d)] if z not in hoi and cho(viec.get(z) or {}) and ten(k, d) in cung}


def _bi_go(x, ap: list) -> list[dict]:
    """Các câu về số gõ thay mà chính câu đang gõ có nói số ở đó: gõ sai thì hỏi lại ngay. Câu gõ khác làm số cũ hết rõ thì để câu hiện ở màn, chỉ ô đó chờ."""
    cua = {(z, f) for z, v in tudogop.gop([{"stt": 1, "ap": ap}]).items() for f in tudogop.so_go(v)}
    return [q for q in x.kq["cau"] if q["ma"] == "CH12" and q.get("ly") in _GO_LAI and any((z, f) in cua for z in x.khoa_cua(q) for f in q["nghi"])]


def _chua_ro_dv(x) -> dict[tuple, dict]:
    """{dòng: {số tiền: -1}}: số có câu đơn vị chưa trả lời, hoặc đang để chờ. Số gõ không kèm đơn vị vào đó hiểu được 02 cách nên AI hỏi lại (QĐ915)."""
    ra: dict[tuple, dict] = {}
    cho = {i for i, y in x.tl.items() if i.startswith("CH14:") and isinstance(y, dict) and y.get("chon") == "de_cho"}
    hoi = [(x.khoa_cua(q), _cot_hoi(q)) for q in x.kq["cau"] if q["ma"] == "CH14"]
    for k, d in x.het:
        z = (k["trang"], d["hang"], d["nhom"])
        cua = [_cot_hoi({"ma": "CH14", "id": i}) for i in cho if i.split(":")[1] in ("", k["trang"])]
        for f in tukiem.TIEN if cua or hoi else ():
            khoa = tudogop.khoa_dv(k, d, f) or next((c["cot"] for c in k["cot"] or () if c["truong"].partition("@")[0] == f), None)
            if khoa and any(ham is None or khoa in ham(k, d["nhom"]) for ham in [*cua, *(h for ds, h in hoi if z in ds)]):
                ra.setdefault(z, {})[f] = -1
    return ra


def _cot_bang(cac: list[dict]) -> dict:
    """Tiêu đề các cột, cột nào là số gì, đơn vị, tên chỉ số theo hàng của các bảng `cac`."""
    cot = [c for k in cac for c in k["cot"]]
    return {"cot": {c: s for k in cac for c, s in (k["tieu_de"] or {}).items()} | {c["cot"]: c["tieu_de"] for c in cot}, "truong": {c["cot"]: c["truong"].partition("@")[0] for c in cot}, "he_so": {c["truong"].partition("@")[0]: c["he_so"] for c in cot if c.get("he_so")},
            "nhan": {x[5:]: f for k in cac for f, x in (k.get("nhan_dv") or {}).items() if "@" not in f and f in tukiem.TIEN}, "chiso_hang": sorted({f.partition("@")[0] for k in cac for f in k.get("nhan_dv") or ()})}


def pham_vi(x, q: dict, bi_danh: dict | None) -> dict:
    """Phần tệp mà câu gõ cho câu hỏi `q` được nói tới: đầu vào `pv` của `tudo`. `x` = `xemso._Xem` đang hiện câu đó."""
    (hoi, cu), dong, da = _khoa_cua(x, q), [], set()
    bo = _dong_cua(x, q)[0] & cu
    them = {} if q["ma"] == PHAN else {z: d for z, d in _dong_them(x, q, hoi).items() if z not in cu}
    nhom = {(k["trang"], r, g): cac for k in x.goc["khoi"] for r, g, cac in k.get("nhan_hang") or ()}
    chua = _chua_ro_dv(x)
    for k, d in x.het:
        khoa = (k["trang"], d["hang"], d["nhom"])
        da.add(khoa)
        dong.append({"trang": khoa[0], "hang": khoa[1], "nhom": khoa[2], "ten": x.ten_shop(d), "ngay": tukiem._Kiem.ngay(d), "tien": d.get("tien_ma"), "hoi": khoa in hoi or khoa in cu, "da": khoa in cu, "bo": khoa in bo, "nam": khoa in bo,
                     "sua_tay": sorted(d.get("so_go") or ()), "he_so": {f.partition("@")[0]: n for f in d["gt"] if f in tukiem.TIEN or f.partition("@")[0] in tukiem.TIEN for n in [tudogop.don_vi_o(k, d, f, x.tl)] if n != 1} | chua.get(khoa, {})} | ({"hang_nhom": nhom[khoa]} if khoa in nhom else {}) | ({"them": True} if khoa in them else {}))
    may = tudogop.cua_may(x.tl)          # hàng câu gõ trước đã để chờ: vẫn nêu được theo ngày, theo tên shop
    cho = {z: d for k in x.goc["khoi"] for d in k["cho_dong"] if tudogop.bo_qua(may.get(z := (k["trang"], d["hang"], d["nhom"])))}
    dong += [{"trang": t, "hang": r, "nhom": g, "ten": d and x.ten_shop(d), "ngay": d and tukiem._Kiem.ngay(d), "tien": d and d.get("tien_ma"), "hoi": True, "da": (t, r, g) in cu, "bo": (t, r, g) in bo, "nam": (t, r, g) in bo or bool(d), "sua_tay": []}
             for t, r, g in sorted((hoi | cu) - da, key=str) for d in [cho.get((t, r, g))]]      # hàng đang bị bỏ
    dong += [{"trang": z[0], "hang": z[1], "nhom": z[2], "ten": x.ten_shop(d), "ngay": tukiem._Kiem.ngay(d), "tien": d.get("tien_ma"), "hoi": False, "da": False, "them": True, "sua_tay": []} for z, d in them.items() if z not in da]
    bang, co = tudogop.bang_cua(x.goc["khoi"]), [k for k in x.goc["khoi"] if k["cot"]]
    cua = {(k["trang"], d["hang"], d["nhom"]): bang.get(k["i"]) for k in x.goc["khoi"] for y in xemso.PHAN_DONG for d in k.get(y) or ()}
    for d in dong:
        t, r, g = d["trang"], d["hang"], d["nhom"]
        d["bang"] = cua.get((t, r, g)) or tudogop.bang_tren(x.goc["khoi"], t, r, g)
    trang = {}
    for t in dict.fromkeys(d["trang"] for d in dong):
        cac = [k for k in co if k["trang"] == t]
        trang[t] = {"khuon": next((k["khuon"] for k in cac if k["khuon"] not in cachtach.KHUON_KHAC), "chiso_shop_ngay"), "hang": sorted({d["hang"] for d in dong if d["trang"] == t}),
                    **_cot_bang(cac)}
    khoa = _cot_hoi(q)
    cot_hoi = {f for k in x.goc["khoi"] for f in tukiem.TIEN if (y := (k.get("nhan_dv") or {}).get(f) or next((c["cot"] for c in k["cot"] or () if c["truong"].partition("@")[0] == f), None)) and khoa and y in khoa(k, None)}
    return {"chon": None if q["ma"] == PHAN else [c["ma"] for c in x.cau(q)["chon"]], "cot_hoi": sorted(cot_hoi) if khoa else None, "cung": len({c.get("trang") for c in _cung(q)}) > 1, "phan": sorted({t for t, *_ in hoi | cu}), "dong": dong, "trang": trang, "bang": {k["i"]: {"trang": k["trang"], "khuon": k["khuon"], **_cot_bang([k])} for k in co},
            "shop": [{"ma": s["ma"], "ten": s["ten"]} for s in x.shop.values()], "bi_danh": bi_danh or {}}


# ------------------------------------------------------------------ thao tác → việc của từng dòng, cách đọc của cả cột
def _cung(q: dict) -> list[dict]:
    """Câu trùng ở nhiều trang tính là nhiều câu, mỗi trang 01 câu; câu của bảng ngang là mỗi ngày 01 câu; câu khác thì chính nó."""
    return q.get("cung") or [q]


def _phan_hoi(q: dict) -> int:
    """Câu về 01 cột → thứ tự phần của tệp mà câu đó hỏi."""
    return int(q["id"][len(f"{q['ma']}:{q['trang']}:"):].partition(":")[0])


def _cua_cau(q: dict, ma: str) -> bool:
    """Mã câu trả lời `ma` có phải của đúng phần mà câu `q` hỏi không."""
    return ma == q["id"] if q["ma"] != "CH2" else ma.partition(":")[2].startswith(f"{q['trang']}:{_phan_hoi(q)}:")


def _cua_dong(x, q: dict, c: dict):
    """Dòng nào thuộc riêng câu `c` trong câu gộp `q`: hàm (dòng) → có, không. Bảng ngang chia theo ngày của từng câu, dòng không ở ngày nào thì theo câu đầu."""
    if "cung" not in q:
        return lambda z: True
    if q["ma"] == "CH2":
        return lambda z: z[0] == c["trang"]
    cua, het = x.khoa_cua(c), x.khoa_cua(q) if c is q["cung"][0] else None
    return lambda z: z in cua or het is not None and z not in het


def _phan_cua(x, q: dict, trang: str) -> list[int]:
    if q["ma"] == PHAN:
        return [k["i"] for k in x.goc["khoi"] if k["i"] in q["phan"] and k["trang"] == trang]
    if "cung" in q:
        return [*dict.fromkeys(_phan_hoi(c) for c in q["cung"] if c["trang"] == trang)]
    hoi, bang = x.khoa_cua(q), tudogop.bang_cua(x.goc["khoi"])
    ra = sorted({bang.get(k["i"], k["i"]) for k in x.goc["khoi"] if k["trang"] == trang and (any((trang, d["hang"], d["nhom"]) in hoi for y in ("dong", "hoi_dong", "cho_dong") for d in k[y])
                                                                               or k["vung"] and any(k["vung"][0] <= r <= k["vung"][1] and k.get("canh") in (None, g) for t, r, g in hoi if t == trang))}, key=str)
    ngoai = [(r, g) for t, r, g in hoi if t == trang]
    return ra or [b for b in [tudogop.bang_tren(x.goc["khoi"], trang, *min(ngoai, key=lambda y: y[0])) if ngoai else None] if b]           # câu về hàng nằm ngoài bảng


def _cot_hoi(q: dict, h: dict | None = None, a: dict | None = None, bo_cot: bool = False):
    """Đơn vị gõ ở câu hỏi `q` là của cột nào (QĐ958): None = mọi cột tiền; không thì hàm (phần, nhóm cột) → các khóa cột. Mọi chỗ dùng đơn vị đã gõ đều đi qua đây.
    Câu gõ nêu rõ cột thì là cột đó; câu về đơn vị, về nghĩa của 01 cột thì chỉ cột đang hỏi; `bo_cot` = cột đang hỏi không lấy số, đơn vị gõ kèm là của các cột khác."""
    if a and a.get("cot") and h["ma"] == "cach_doc":
        return lambda k, g: [y for t, c in a["cot"].items() if k is None or k["trang"] == t for y in [tudogop.cot_nhom(k, c, g, True)] if y]
    if q["ma"] == "CH14":
        if "cung" in q:             # bảng ngang: cột đó ở mọi ngày đang hỏi
            cua = [_cot_hoi(c) for c in q["cung"]]
            return lambda k, g: [y for f in cua for y in f(k, g)]
        khoa = q["id"].split(":", 3)[3].removeprefix("o:")
        if khoa == "lai":
            return lambda k, g: [y for c in (q.get("khoa_dv") or {}).get(k and k["i"], ()) if (y := tudogop.cot_nhom(k, c, g, False))]
        return None if khoa == "aov" else lambda k, g: [y] if (y := tudogop.cot_nhom(k, khoa, g, False)) else []
    if q["ma"] == "CH2" and q.get("hoi_cot") and not bo_cot:
        khoa = f"nhãn {q['nhan']}" if q.get("nhan") else q["hoi_cot"]
        return lambda k, g: [tudogop.cot_nhom(k, khoa, g, True)]
    return None


def _bo_cot_hoi(q: dict, thaotac: list[dict]) -> list[dict]:
    """Đơn vị gõ cho đúng cột câu này đang hỏi, cột vừa được nói là số tiền gì: cùng nghĩa với không nêu cột. Cách đọc cũ chưa coi cột đó là tiền nên nêu tên cột thì chưa đối chiếu được."""
    ten = {c["trang"]: c.get("nhan") or c.get("hoi_cot") for c in _cung(q)} if q["ma"] == "CH2" else {}
    if not any(y.get("chon") in tukiem.TIEN or y["ma"] == "nghia_cot" and y["truong"] in tukiem.TIEN and y["cot"] in ten.values() for y in thaotac):
        return thaotac
    dung = lambda c: "cot" in c and all(ten.get(t) == c["cot"] for t in ([c["trang"]] if "trang" in c else ten))
    return [y | {"cho": {k: v for k, v in y["cho"].items() if k != "cot"}} if y["ma"] == "cach_doc" and dung(y["cho"]) else y for y in thaotac]


def _cach_doc(x, q: dict, h: dict, a: dict, tl: dict, ct: list, ct_nay: list, cot_hoi: str | None = None) -> dict:
    """`ct_nay` = các phần trong cách tách đang dùng; `cot_hoi` = cột đang hỏi, đơn vị gõ kèm mà không nêu shop, ngày, hàng thì sửa cách đọc của riêng cột đó. Cách đọc cả cột, cả phần: đúng điều câu đang hỏi thì là câu trả lời của câu đó; còn lại sửa cách tách của phần chứa câu.
    → loại tiền, đơn vị của từng dòng câu gõ nói tới."""
    ra: dict = {}
    ma, i, chon, phan = q["ma"], q["id"], q["chon"], [p for t in a["trang"] for p in _phan_cua(x, q, t)]
    ch1 = {"chiso_shop_ngay": "chiso_shop", "doi_chieu": "doichieu", "bo_qua": "giu_goc"}
    if ma == "CH1" and h["ma"] == "phan_la" and (y := ch1.get(h["loai"], h["loai"])) in chon:
        tl[i] = {"chon": y}
        return ra
    if ma == "CH1" and h["ma"] == "nghia_cot" and h["truong"] in {*xemso.BAN_HANG, *QC} and len(phan) == 1 and len(a["cot"]) == 1:      # nói rõ 01 cột là số gì thì phần đó là số bán
        tl |= {i: {"chon": "chiso_shop"}, f"CH2:{q['trang']}:{phan[0]}:{h['cot']}": {"chon": h["truong"]}}
        return ra
    if h["ma"] == "phan_la":
        dang = {k["i"]: k for k in x.goc["khoi"] if k["i"] in phan}
        if not phan or any(k["khuon"] == h["loai"] for k in dang.values()):
            raise _KhongRo("cot")
        if h["loai"] == xemso.LOAI_SO:         # AI chưa khai cột ngày, cột số, hoặc khai cột của loại số khác: phải nói rõ từng cột trước
            _, *co = cachtach.KHUON[xemso.LOAI_SO]
            for f in ({c["truong"].partition("@")[0] for c in ct_nay[p - 1].get("cot") or ()} for p in phan):
                if not {"ngay", *cachtach.TRUONG_KY} & f or not f & {*xemso.BAN_HANG, *QC} or f - {*co[0], *co[1], *cachtach.TRUONG_KY}:
                    raise _KhongRo("cot")
        ct += [{"phan": p, "loai": h["loai"]} for p in phan]
        return ra
    if h["ma"] == "nghia_cot":
        if ma == "CH2" and "quan_he" in q and i.rpartition(":")[2].startswith("qh") and x.cau(q)["dulieu"]["cot"] == h["cot"]:
            for c in (c for c in _cung(q) if c["trang"] in a["trang"]):
                tl |= {f"{c['id'].rpartition(':qh')[0]}:{h['cot']}": {"chon": h["truong"]}, c["id"]: {"chon": "dung"}}
        elif ma == "CH2" and q.get("hoi_cot") == h["cot"] and h["truong"] in chon:
            tl |= {c["id"]: {"chon": h["truong"]} for c in _cung(q) if c["trang"] in a["trang"]}
        elif (co := _phan_cot(x, q, phan, a["cot"])) and h["truong"] != "tien_ma":
            f = h["truong"]
            ct += [{"phan": p, "cot": c, "truong": f, "kieu": _kieu(f)} for p, c in co]
        else:
            raise _KhongRo("cot")
        return ra
    for f in ("tien", "he_so", "kieu_so", "thu_tu", "nam"):
        if (v := h.get(f)) is None:
            continue
        v = {"my": "phay", "chau_au": "cham"}.get(v, v) if f == "kieu_so" else v
        if not set(h["cho"]) - {"trang"} - ({"cot"} if ma == "CH14" and {c["id"].split(":", 3)[3].removeprefix("o:") for c in _cung(q)} & {*(a.get("cot") or {}).values()} else set()) and ma == {"tien": "CH3", "he_so": "CH14", "kieu_so": "CH4"}.get(f, "CH5") and (v in chon or f == "tien" and v in {c["ma"] for c in x.cau(q)["chon"]} or f == "nam" and i.endswith(":nam")):
            tl |= {c["id"]: {"chon": v} for c in _cung(q)}
        elif f == "he_so" and cot_hoi and (len(phan) == 1 or "cung" in q) and not set(h["cho"]) - {"trang"}:
            for c, p in [(c, _phan_hoi(c)) for c in q["cung"] if c["trang"] in a["trang"]] if "cung" in q else [(q, phan[0])]:
                ct.append({"phan": p, "cot": cot_hoi, "he_so": v})
                if v != 1:
                    tl[f"CH14:{c['trang']}:{p}:{cot_hoi}"] = {"chon": v}
        elif f in ("tien", "he_so") and a["dong"]:
            ra[f] = v
        elif f in ("tien", "he_so") and "ten" in h["cho"]:          # shop nêu tên không thuộc câu này, mà điều gõ khác điều đang dùng
            raise _KhongRo("dong")
        else:
            raise _KhongRo("cot")
    return ra


def _kieu(f: str) -> str:
    return "chu" if f == "shop" else "ngay" if f in ("ngay", *cachtach.TRUONG_KY) else "tien" if f in tukiem.TIEN else "so"


def _phan_cot(x, q: dict, phan: list, cot: dict) -> list:
    """[(phần, cột)] mà câu gõ đổi nghĩa; `cot` = {trang: cột}. Ở câu hỏi: chỉ khi câu đó nằm gọn trong 01 phần."""
    if len(phan) == 1:
        return [(phan[0], next(iter(cot.values())))]
    if "cung" in q:
        return [(_phan_hoi(c), cot[c["trang"]]) for c in q["cung"] if c["trang"] in cot]
    return [(k["i"], c) for k in x.goc["khoi"] if q["ma"] == PHAN and k["i"] in phan and (c := cot.get(k["trang"])) in {y["cot"] for y in k["cot"] or ()} | {*(k["tieu_de"] or ())}]


def _bo_nghia_cu(x, q: dict, dong: list, f: str, da_go: dict) -> list[dict]:
    """Việc bỏ số đã gõ ở câu "cột nay là chỉ số khác", tính riêng từng dòng: chỉ khi `f` là nghĩa mới của đúng cột số đó."""
    ra = []
    for k, d in x.het:
        z = (k["trang"], d["hang"], d["nhom"])
        if z not in dong or z not in x.khoa_cua(q):
            continue
        nghia = {c["cot"]: c["truong"].partition("@")[0] for c in k.get("cot") or () if c["truong"]}
        if cu := [y for y, v in tudogop.so_go(da_go.get(z)).items() if y != f and nghia.get(v[3]) == f]:
            ra.append({"dong": tudogop.gon([z]), "viec": {f"go:{y}": True for y in cu}})
    return ra


def _cho_chua_ro(x, kq: dict, dong: list) -> list[tuple[dict, list]]:
    """Gõ để chờ ở "Sửa cách hiểu": số đã rõ của hàng vẫn ghi, chỉ phần chưa rõ nằm lại (QĐ956, QĐ1134, QĐ1138) → [(việc, các dòng)].
    Câu gõ nói nghĩa cột, đơn vị của cột: cột đó; nói loại tiền, đơn vị, dấu số: các số tiền; không nói: các số câu còn hỏi đang nghi.
    Chưa rõ shop, ngày, hoặc không còn gì chưa rõ: cả hàng."""
    khoa = lambda k, d: (k["trang"], d["hang"], d["nhom"])
    phan = {khoa(k, d): k["i"] for k, d in x.het}
    ca = {khoa(k, d) for k, d in x.het if not x._shop_cua(d) or not tukiem._Kiem.ngay(d)}
    nghi = [(x.khoa_cua(c), c["id"], tudogop.nghi(c)) for c in x.kq["cau"]]
    ca = ca.union(*(ds for ds, _, y in nghi if y is None))
    y_cot = [(t, c, h) for h, a in zip(kq["hieu"], kq["ap"]) if h["ma"] == "nghia_cot" or h["ma"] == "cach_doc" and a.get("cot") for t, c in a["cot"].items()]
    y_tien = {z for h, a in zip(kq["hieu"], kq["ap"]) if h["ma"] == "cach_doc" and not a.get("cot") and {"tien", "he_so", "kieu_so"} & set(h) for z in a["dong"]}
    bo = {(t, c) for t, c, h in y_cot if h.get("truong") == "khong_dung"}
    ra: dict[str, tuple[dict, list]] = {}
    for z in dong:
        v, i = {}, f"{z[0]}:{phan.get(z)}"
        if z in phan and z not in ca:
            v = {f"cho_so:CH2:{i}:{c}": {"ma": "CH2", "so": [], "cot": [c]} for t, c, _ in y_cot if t == z[0] and (t, c) not in bo}
            if z in y_tien:
                v[f"cho_so:CH3:{i}"] = {"ma": "CH3", "so": sorted(tukiem.TIEN), "cot": []}
            v = v or {f"cho_so:{j}": y for ds, j, y in nghi if z in ds and not (y["cot"] and {(z[0], c) for c in y["cot"]} <= bo)}
        v = v or {"cho": PHAN}
        ra.setdefault(repr(v), (v, []))[1].append(z)
    return [*ra.values()]


def _cho_ca_hang(truoc, x, ap: list) -> list | None:
    """Áp xong mà hàng gõ để chờ không có số nào nằm lại (ô của cột vừa gõ để trống): hàng đó đã rõ hết, chờ cả hàng → việc theo dòng mới; không có hàng nào thế: None."""
    hoi, cua, ra, het = {c["id"]: truoc.khoa_cua(c) for c in truoc.kq["cau"]}, {i: {*v} for i, v in x.kq["cho_cua"].items()}, [], set()
    for a in ap:
        ds, y = set(tudogop.mo(a["dong"])), [*tudogop.ds_cho_so(a["viec"])]
        trong = {z for z in ds if not any(z in hoi.get(i, ()) or z in cua.get(i, ()) for i in y)} if y else set()
        het |= trong
        ra += [a | {"dong": tudogop.gon(ds - trong)}] if ds - trong or not trong else []
    return [*ra, {"dong": tudogop.gon(het), "viec": {"cho": PHAN}}] if het else None


def _ap(x, q: dict, pv: dict, kq: dict, ct_nay: list) -> tuple[list, list, dict, list, object]:
    """Các thao tác đã kiểm → (việc theo dòng, loại tiền và đơn vị theo dòng, câu trả lời của máy, chỗ sửa cách tách, nút cho phần còn lại)."""
    ra, doc, tl, ct, nut, ten = [], [], {}, [], None, {}
    tien = {y: h["tien"] for h, a in zip(kq["hieu"], kq["ap"]) if h["ma"] == "cach_doc" and h.get("tien") for y in a["dong"]}
    o_loi, da_go = _chu_loi(x), tudogop.cua_may(x.tl)
    o, da = {(k["trang"], d["hang"], d["nhom"]): d for k, d in x.het}, {(d["trang"], d["hang"], d["nhom"]) for d in pv["dong"] if d["da"]}
    bo_cot = any(h["ma"] == "de_cho" or h.get("truong") == "khong_dung" for h in kq["hieu"])          # cột đang hỏi không lấy số: đơn vị gõ kèm là của các cột khác
    cot_hoi = q.get("hoi_cot") if q["ma"] == "CH2" and not bo_cot and not q.get("nhan") else None
    if "cung" in q and bo_cot and any("he_so" in h for h in kq["hieu"]) and any(h.get("truong") in q["chon"] and h["truong"] != "khong_dung" or h["ma"] == "chon" for h in kq["hieu"]):
        raise _KhongRo("cot")               # trang này lấy số cột đang hỏi, trang kia không: đơn vị gõ kèm là của cột nào thì phải nói rõ
    cho, ro = set(), {t for h, a in zip(kq["hieu"], kq["ap"]) if h["ma"] == "nghia_cot" and "trang" in h["cho"] for t in a["trang"]}         # các trang để chờ; các trang câu gõ nêu tên cho nghĩa cột
    for h, a in zip(kq["hieu"], kq["ap"]):
        ma, viec, cach = h["ma"], {}, {}
        if ma == "chon":
            nut = h["chon"]
            if nut == "nhu_hang_tren" and q["id"].endswith(":shop"):         # nút "giống hàng trên": ô shop trống lấy shop hàng trên, như khi AI trả từng ô
                ten = _shop_tren(x, x.khoa_cua(q)) | ten
        elif ma == "shop" or ma == "dien_trong" and h["truong"] == "shop":
            viec = {"shop": [a["shop"]["ma"], a["shop"]["ten"]] if "shop" in a else "tren"}
            ten |= {y: a["shop"]["ma"] for y in a["dong"] if "shop" in a} if "shop" in a else _shop_tren(x, a["dong"])
        elif ma == "dien_trong":
            viec = {"ngay": h.get("ngay", "tren")}
        elif ma == "hang":
            viec = {"lay": h["lay"]}
        elif ma in ("lay_tong_loai", "lay_cot_tong"):
            viec = {"qc": ma}
        elif ma == "so":
            d, f, (t, _, g) = o.get(a["dong"][0]) or {}, h["truong"], a["dong"][0]
            cu, co = xemso._gt(d, f) if d else None, d and d["gt"].get(f)
            cot = xemso.chu_cot(co[2][1]) if co and co[2] else next((c for c, y in tudo.bang_dong(pv, {(z["trang"], z["hang"], z["nhom"]): z for z in pv["dong"]}[a["dong"][0]])["truong"].items() if y == f), None) if g is None else None
            cu, chu = None if cu is None else str(cu), o_loi.get((t, *co[2])) if co and co[2] else None
            if truoc := tudogop.so_go(da_go.get(a["dong"][0])).get(f):          # gõ lại số đã gõ: số trong tệp vẫn là số, chữ của ô trong tệp
                _, _, cu, cot, _, chu = truoc
            viec = {f"so:{f}": [str(a["gia"]), a.get("tien"), cu, cot, bool(a.get("tran")), chu]}
            if q.get("ly") == "cot_khac":          # câu hỏi giữ hay bỏ số đã gõ theo nghĩa cũ của cột, trả lời bằng số cho nghĩa mới: số cũ của đúng dòng đó thôi dùng
                ra += _bo_nghia_cu(x, q, a["dong"], f, da_go)
        elif ma == "lay_so_tep":
            viec = {f"so:{h.get('truong', '*')}": None}
        elif ma == "de_cho" and "cot" in h["cho"] and (q["ma"] != "CH11" or h["cho"]["cot"] not in (next((y for y in x.kq["cau"] if y["id"] == q["id"]), {}).get("cot") or ())):          # chỉ cột câu đó đang nghi
            raise _KhongRo("cot")
        elif ma == "de_cho" and (q["ma"] in ("CH1", "CH2", "CH3", "CH4", "CH11", "CH12", "CH14", "CH16") or q.get("ly") == "qc_tong") and not set(h["cho"]) - {"trang", "con_lai"}:           # chỉ cột, chỉ phần đang hỏi chờ, số khác cùng dòng vẫn ghi
            if "cung" in q:
                cho |= {t for t, *_ in a["dong"]} - (set() if "trang" in h["cho"] else ro)
            else:
                tl[q["id"]] = {"chon": "de_cho"}
        elif ma == "de_cho" and (cac := [(c, y) for c in _cung(q) if (y := tudogop.nghi(next((y for y in x.kq["cau"] if y["id"] == c["id"]), {})))]):          # câu chỉ nghi vài số: chỉ các số đó của dòng nêu tên nằm lại (QĐ956)
            for c, nghi in cac:
                ds = [*filter(_cua_dong(x, q, c), a["dong"])]
                if h["cho"].get("cot"):          # mỗi dòng chờ đúng các cột nói cho dòng đó; dòng còn được nói để chờ cả câu thì theo ý đó
                    cot = {z: {y["cho"].get("cot") for y, b in zip(kq["hieu"], kq["ap"]) if y["ma"] == "de_cho" and z in b["dong"]} for z in ds}
                    for bo in {frozenset(v) for v in cot.values() if None not in v}:
                        ra.append({"dong": tudogop.gon([z for z in ds if cot[z] == bo]), "viec": {f"cho_so:{c['id']}": nghi | {"so": [], "cot": sorted(bo)}}})
                elif ds and x.khoa_cua(c) <= set(ds):
                    tl[c["id"]] = {"chon": "de_cho"}
                elif ds:
                    ra.append({"dong": tudogop.gon(ds), "viec": {f"cho_so:{c['id']}": nghi}})
        elif ma == "de_cho" and q["ma"] == PHAN:
            ra += [{"dong": tudogop.gon(ds), "viec": v} for v, ds in _cho_chua_ro(x, kq, a["dong"])]
        elif ma == "de_cho":
            viec = {"cho": q["ma"]}
        elif ma == "cach_doc" and "ky_dai" in h:
            viec = {"ky": h["ky_dai"]}
            if set(h) & {"tien", "he_so", "kieu_so", "thu_tu", "nam"}:
                cach = _cach_doc(x, q, h, a, tl, ct, ct_nay, cot_hoi)
        else:
            cach = _cach_doc(x, q, h, a, tl, ct, ct_nay, cot_hoi)
        if viec and a["dong"]:
            ra.append({"dong": tudogop.gon(a["dong"]), "viec": viec})
        if cach:             # dòng câu gõ trước đã nói tới thì giữ như cũ
            hep = len(set(h["cho"]) & {"tu", "den", "hang"}) + ("ten" in h["cho"]) / 2          # nêu ngày, hàng, shop: điều nói hẹp hơn thắng điều nói chung
            doc.append((hep, [y for y in a["dong"] if y not in da] or a["dong"], cach, h, _cot_hoi(q, h, a, bo_cot)))
    tl |= {c["id"]: {"chon": "de_cho"} for c in _cung(q) if c.get("trang") in cho}
    for h in (h for h in kq["hieu"] if h["ma"] == "chon" and "cung" in q):          # nút là của các trang câu gõ chưa nói tới
        h["so_dong"] = len(x.dong_cua({"cung": [c for c in q["cung"] if c["id"] not in tl]}))
    neu = any("shop" in a and a["dong"] for a in kq["ap"]) or any("ten" in h.get("cho", ()) for h in kq["hieu"])            # câu gõ có nêu tên shop
    return ra, [(*y, da) for y in sorted(doc, key=lambda y: ("cot" in y[3]["cho"], y[0]))], tl, ct, (nut, ten, neu)


def _ca_shop(x, q: dict, doc: list, ten: dict, neu: bool) -> list:
    """Câu chỉ hỏi vài dòng: loại tiền là của mọi dòng cùng shop trong bảng đó, kể cả shop vừa gõ cho ô trống; đơn vị là của cả bảng, câu gõ có nêu tên shop (`neu`)
    thì của shop đó (QĐ958). Nêu ngày, nêu hàng thì chỉ các dòng đó. Trừ dòng câu gõ trước đã nói tới."""
    ra, cua = [], {(k["trang"], d["hang"], d["nhom"]): k for k, d in x.het}
    for hep, dong, cach, h, cot, da in doc:
        co = set(dong)
        for f, v in cach.items():
            them = set() if q["ma"] == PHAN or hep >= 1 else _cung_shop(x, set(dong), ten, f == "he_so" and not neu)
            het = [*dong, *(them - da - set(dong))]
            if f != "he_so":
                ra.append({"dong": tudogop.gon(het), "viec": {f: v} | ({f"{f}:rieng": True} if hep >= 1 else {})})
            else:
                theo_cot = defaultdict(list)            # bảng ngang: mỗi nhóm cột 01 chữ cột khác nhau
                for z in het:
                    theo_cot[tuple(cot(cua.get(z), z[2])) if cot else None].append(z)
                het = [z for y, ds in theo_cot.items() for z in ds if y is None or y]
                ra += [{"dong": tudogop.gon(ds), "viec": tudogop.viec_don_vi(y, v, "rieng" if hep >= 1 else "" if neu else "bang")} for y, ds in theo_cot.items() if y is None or y]
            co |= set(het)
        if len(co) > len(dong):
            h["_dong"] = co
    return ra


def _ca_ten(x, q: dict, kq: dict, ap: list) -> list:
    """Câu hỏi về tên shop, gõ 01 shop cho cả câu, không nêu hàng, ngày: ý đó nói về cái tên, như nút chọn shop → đánh dấu `ca`: hàng cùng tên vào số liệu sau lúc gõ cũng
    theo câu gõ (`xemso._mo_ten`)."""
    if not xemso.cau_ten(q) or any(set(h["cho"]) & {"hang", "tu", "den"} for h in kq["hieu"] if h["ma"] == "shop" or h["ma"] == "dien_trong" and h["truong"] == "shop"):
        return ap
    if len({str(a["viec"]["shop"]) for a in ap if "shop" in a["viec"]}) != 1 or not _khoa_cua(x, q)[0] <= {z for a in ap for z in tudogop.mo(a["dong"])}:
        return ap
    return [a | {"ca": True} if "shop" in a["viec"] else a for a in ap]


def _shop_tren(x, dong) -> dict:
    """Ô shop được gõ "như hàng trên" → {dòng: mã shop của dòng gần nhất phía trên đã rõ shop}."""
    co, ra = defaultdict(dict), {}
    for k, d in x.het:
        if d.get("shop_ma"):
            co[k["trang"], d["nhom"]][d["hang"]] = d["shop_ma"]
    for t, r, g in dong:
        if tren := [y for y in co[t, g] if y < r]:
            ra[t, r, g] = co[t, g][max(tren)]
    return ra


def _khoa_shop(x, ten: dict) -> dict:
    """{dòng: {(bảng,), (bảng, "ten" | "ma", tên ghi trong tệp | mã shop)}}; `ten` = {dòng: mã shop vừa gõ}."""
    ra, bang = {}, tudogop.bang_cua(x.goc["khoi"])
    for k, d in x.het:
        z, i = (k["trang"], d["hang"], d["nhom"]), bang.get(k["i"])
        ra[z] = {(i,), *((i, *y) for y in (("ten", x.ten_shop(d)), ("ma", ten.get(z) or d.get("shop_ma"))) if y[1])}
    return ra


def _cung_shop(x, dong: set, ten: dict, ca_bang: bool) -> set:
    """Mọi dòng cùng bảng, cùng shop với `dong`; `ca_bang` thì mọi dòng của bảng. Hàng tổng, hàng chưa đọc được: các dòng nằm giữa nó và hàng tổng trước.
    Dòng chưa rõ shop trong bảng chỉ có 01 shop: cũng là cả bảng."""
    khoa, co = _khoa_shop(x, ten), set()
    for z in dong:
        t, r, g = z
        if z in khoa:
            i, cua = next(y[0] for y in khoa[z] if len(y) == 1), [z]
        elif i := tudogop.bang_tren(x.goc["khoi"], t, r, g):
            tong = max((y for k in x.goc["khoi"] if k["trang"] == t and k.get("canh") in (None, g) for y in k.get("hang_tong") or () if y < r), default=0)
            cua = [z2 for z2, y in khoa.items() if z2[0] == t and tong < z2[1] < r and (i,) in y]
        else:
            continue
        cung = {y for z2 in cua for y in khoa[z2] if len(y) > 1}
        cua_bang = {y for ds in khoa.values() for y in ds if len(y) > 1 and y[0] == i and y[1] == "ma"}
        co |= {(i,)} if ca_bang or not cung and len(cua_bang) < 2 else cung
    return {z for z, y in khoa.items() if y & co}


def _ca_hang(x, doc: list) -> list:
    """Bảng mỗi chỉ số 01 hàng: 01 dòng số liệu lấy tiền ở nhiều hàng, đơn vị gõ phải tới đủ các hàng đó."""
    hang = {(k["trang"], d["hang"], d["nhom"]): {(k["trang"], y[2][0], d["nhom"]) for f, y in d["gt"].items() if f in tukiem.TIEN and y[2]} for k, d in x.het}
    return [a | {"dong": tudogop.gon({z for y in tudogop.mo(a["dong"]) for z in (y, *hang.get(y, ()))})} for a in doc]


def _chua_vao(x, viec: list, ct: list) -> str | None:
    """So từng ý đã gõ với kết quả của đúng các dòng sẽ ghi; ý nào chưa vào → mã hỏi lại, không lặng lẽ ghi theo cách cũ."""
    khoa_ = lambda ds: {(k["trang"], d["hang"], d["nhom"]): d for k, d in ds}
    co, cho, khoi = khoa_(x.co), set(map(tuple, x.kq["cho"])), {k["i"]: k for k in x.goc["khoi"]}
    ky = {"ngay": "ngay", "tuan_dau": "tuan", "tuan_cuoi": "tuan", "thang": "thang"}
    doc, hoi = {(k["trang"], d["hang"], d["nhom"]) for k, d in x.het}, set().union(*(x.khoa_cua(y) for y in x.kq["cau"] if y["ma"] != "CH5" or y["id"].endswith((":dao", ":nam"))))        # câu hỏi kỳ còn đó thì kỳ đã gõ chưa vào
    hoi_shop = set().union(*(x.khoa_cua(y) for y in x.kq["cau"] if y["ma"] in ("CH6", "CH8", "CH9")))
    co_dv = lambda a: {f for f in a["viec"] if f.partition(":")[0] in ("tien", "he_so")}
    if any(co_dv(a) and not doc & set(tudogop.mo(a["dong"])) for a in viec):          # loại tiền, đơn vị không gắn được vào dòng nào sẽ ghi
        return "dong"
    go = {khoa for k, d in x.het for khoa in (d.get("he_so_go") or ()) if khoa != "*" and any(tudogop.khoa_dv(k, d, f) == khoa for f in d["gt"] if f in tukiem.TIEN or f.partition("@")[0] in tukiem.TIEN)}
    if any(y.partition(":")[2].startswith("cot:") and y[10:] not in go for a in viec for y in co_dv(a)):          # đơn vị của cột không có số tiền nào
        return "cot"
    for khoa, v in tudogop.gop([{"stt": 1, "ap": viec}]).items():
        if v.get("cho") and khoa not in cho or khoa in co and v.get("lay") is False:
            return "dong"
        d = co.get(khoa)
        if d and any(tudogop.cho_so(d, y) for y in tudogop.ds_cho_so(v).values()):
            return "dong"
        if not d or tudogop.bo_qua(v):           # đã cộng vào dòng khác, hoặc bỏ, để chờ: ý khác của dòng chưa dùng tới
            continue
        n = tukiem._Kiem.ngay(d) or ""
        if isinstance(v.get("shop"), list) and d.get("shop_ma") != v["shop"][0] and (d.get("shop_ma") or khoa not in hoi or khoa in hoi_shop):          # dòng chỉ còn câu hỏi khác (đơn vị…) thì chưa gắn mã shop
            return "shop"
        if v.get("ngay") not in (None, "tren") and len(n) == 10 and n != v["ngay"]:
            return "ngay"
        if v.get("tien") and d.get("tien_ma") not in (None, v["tien"]) or v.get("ky") and khoa not in hoi and ("tuan" if "/" in n else docgia.loai_ky(n)) != ky[v["ky"]] \
                or any((tudogop.don_vi(d.get("he_so_go"), y) or [None])[0] != n for y, (n, _) in tudogop.ds_don_vi(v).items()):
            return "dong"
        gt = _so_dau(x, d)["gt"]
        if len(xemso._hang_nguon(d)) == 1 and any(so and f != "*" and (f not in gt or gt[f][0] != Decimal(so[0])) for f, so in tudogop.so_go(v).items()):
            return "so"
    for c in ct:
        co = {y["cot"]: y["truong"] for y in (khoi.get(c["phan"]) or {}).get("cot") or ()}
        if "he_so" in c:
            if next((y["he_so"] for y in (khoi.get(c["phan"]) or {}).get("cot") or () if y["cot"] == c.get("cot")), None) != c["he_so"]:
                return "cot"
            continue
        if "cot" in c and co and (co.get(c["cot"], "khong_dung") != c["truong"]) or "loai" in c and khoi[c["phan"]]["khuon"] != c["loai"]:
            return "cot"
    return None


# ------------------------------------------------------------------ số sẽ đổi
def _so_dau(x, d: dict) -> dict:
    """Dòng còn hỏi trùng, dòng bị bỏ: bước kiểm đã lấy số ra, bảng thử vẫn nêu số trong tệp."""
    return d | {"gt": x.gt_dau.get(id(d), {}) | d["gt"]}


def _nhom_dong(x, cua: set, con: set) -> dict:
    """Mỗi dòng câu đang giữ (trừ dòng còn hỏi) nay đi đâu → {(ghi_vao, shop): {dong, ds}}; dòng cộng vào dòng khác thì đi theo dòng đó."""
    khoi = {k["i"]: k for k in x.goc["khoi"]}
    co, cho = {}, set(map(tuple, x.kq["cho"]))
    nhan, hoi = {id(d) for _, d in x.nhan}, {id(d) for d in x.kq["dang_hoi"]} | {id(d) for k in x.goc["khoi"] for d in k["hoi_dong"]}
    for k, d in x.het:
        if id(d) in nhan or id(d) in hoi:
            for r in xemso._hang_nguon(d):
                co[k["trang"], r, d["nhom"]] = d
    goc = {(k["trang"], d["hang"], d["nhom"]): d for k in x.goc["khoi"] for y in ("dong", "hoi_dong", "cho_dong") for d in k[y]} | {(k["trang"], d["hang"], d["nhom"]): d for k, d in x.het}
    ra: dict = {}
    day = lambda d: _so_dau(x, d) if id(d) in hoi else d
    for khoa in sorted(cua - con, key=str):
        t, r, g = khoa
        d, vao, shop = co.get(khoa), None, None
        khac = next((k["khuon"] for k in khoi.values() if k["trang"] == t and k.get("canh") in (None, g) and k["khuon"] != xemso.LOAI_SO and k["vung"] and k["vung"][0] <= r <= k["vung"][1]), None)
        if khoa in cho and id(d) not in nhan:          # dòng chỉ có vài số để chờ thì số còn lại vẫn ghi
            vao, d = "de_cho", goc.get(khoa)
        elif d is not None:
            shop = d.get("shop_ma")
            vao = "chiso_shop" if any(xemso._gt(day(d), f) is not None for f in xemso.BAN_HANG) else "quangcao_tieu"
        elif khac:
            vao = "doichieu" if khac == "doi_chieu" else "giu_goc"
        else:
            vao, d = "bo", goc.get(khoa)
        g = ra.setdefault((vao, shop), {"dong": set(), "ds": {}})
        g["dong"].add(khoa)
        if d is not None:
            g["ds"][id(d)] = _so_dau(x, d) if vao == "bo" else day(d)
    return ra


def _dong_doi(truoc, x) -> set:
    """Các dòng có số, loại tiền, shop hay ngày khác đi sau câu trả lời, kể cả dòng câu hỏi không nêu: thẻ tính thử phải nêu đủ (QĐ935, QĐ958)."""
    def nay(y) -> dict:
        hoi = {id(d) for d in y.kq["dang_hoi"]} | {id(d) for k in y.goc["khoi"] for d in k["hoi_dong"]}
        return {(k["trang"], d["hang"], d["nhom"]): (d.get("shop_ma"), tukiem._Kiem.ngay(d), d.get("tien_ma"), {f: v for f in (*xemso.BAN_HANG, *QC) if (v := xemso._gt(_so_dau(y, d) if id(d) in hoi else d, f)) is not None}) for k, d in y.co}
    a, b = nay(truoc), nay(x)
    return {i for i in a.keys() | b.keys() if a.get(i) != b.get(i)}


def _tien_nhom(ds) -> list:
    tong: dict = defaultdict(Decimal)
    for d in ds:
        for f in (*xemso.BAN_HANG, *QC):
            if (v := xemso._gt(d, f)) is not None:
                tong[f, d.get("tien_ma") if f in tukiem.TIEN else None] += v
    return [{"truong": f, **(xemso.tien(v, t) if f in tukiem.TIEN else {"tien": None, "so": int(v) if v == v.to_integral_value() else float(v)})} for (f, t), v in tong.items()]


def _chu_loi(x) -> dict[tuple, str]:
    """{(trang, hàng, cột): chữ trong ô} của các ô chưa đọc được."""
    return {(c["trang"], r, k): s for c in x.kq["cau"] if c["ma"] == "CH12" for r, k, s in c.get("mau_o") or ()}


_TEN_SO = {"gmv": "GMV", "so_don": "Số đơn", "don_huy": "Đơn hủy", "giatri_huy": "Giá trị hủy", "don_hoan": "Đơn hoàn", "giatri_hoan": "Giá trị hoàn", "diem_shop": "Điểm shop",
           "so_koc": "Số KOC", "so_video": "Số video", "qc_gmvmax": "GMV Max", "qc_cads": "C Ads", "qc_chung": "Quảng cáo"}


def _tien_da_noi(traloi: dict, cau_go: dict, z: tuple, f: str) -> str | None:
    """Loại tiền màn đã nêu lúc người nạp áp số `f` của dòng `z`: dòng nay không còn cột tiền nào thì số giữ lại vẫn theo loại tiền đó."""
    ds = sorted((y["stt"], y["id"]) for t in traloi.values() for y in t.get("td") or () for a in y["ap"] if (a["viec"] or {}).get(f"so:{f}") and z in tudogop.mo(a["dong"]))
    tien = {h["gia"].get("tien") for h in (cau_go.get(ds[-1][1]) or {}).get("thaotac") or () if h["ma"] == "so" and h.get("truong") == f and isinstance(h.get("gia"), dict)} if ds else set()
    return next(iter(tien)) if len(tien) == 1 else None


def nut_so_go(x, q: dict, chon: str, traloi: dict, ma: str, o_tep, cau_go: dict) -> tuple[dict, dict]:
    """Nút ở câu hỏi lại số đã gõ (`xemso._hoi_so_go`) = 01 câu gõ do máy lập, mã `ma`, không gọi AI → (mục `td`, phần nhớ của câu gõ {goc, thaotac}).
    `o_tep`() = {(trang, hàng, nhóm, chỉ số): số đọc được trong tệp}, chỉ gọi khi chỉ số đã nói nay nằm ở cột khác; `cau_go` = {mã: câu gõ đã lưu}."""
    f, viec, cua = q["nghi"][0], tudogop.cua_may(x.tl), {(k["trang"], d["hang"], d["nhom"]): (k, d) for k, d in x.het}
    ap, hieu, goc, nhieu = [], [], [], len({k["trang"] for k in x.goc["khoi"]}) > 1
    for z in map(tuple, q["o_go"]):
        (_, d), (gia, tien, cu, cot, tran, chu) = cua[z], tudogop.so_go(viec[z])[f]
        moi, so = f, Decimal(gia)
        if chon in (xemso.GO_DU, xemso.GO_THEO) and f in tukiem.TIEN:          # 02 nút này ghi rõ loại tiền: bấm là đã nói loại tiền
            tien = tien or d.get("tien_ma")
        if chon == xemso.GO_THEO:
            so *= q["lai"]
        if chon == xemso.GO_DOI:
            moi, cu = q["lai"], None if (v := xemso._gt(d, q["lai"])) is None else str(v)
            tien = tien if moi in tukiem.TIEN else None
        elif chon == xemso.GO_GIU:                # ô đang xét nay là chỉ số khác: số trong tệp là của cột nay mang chỉ số đã nói, nếu có
            o = d["gt"][f][2]
            cot, chu = o and xemso.chu_cot(o[1]), None
            cu = None if not o or (v := o_tep().get((*z, f))) is None else str(v)
            if f in tukiem.TIEN and not d.get("tien_ma"):
                tien = tien or _tien_da_noi(traloi, cau_go, z, f)
        ap.append({"dong": tudogop.gon([z]), "viec": ({f"go:{f}": True} if moi != f else {}) | {f"so:{moi}": [format(so, "f"), tien, cu, cot, chon in (xemso.GO_DOI, xemso.GO_GIU) and tran, chu]}})
        n = docgia.dau_cuoi(k) if (k := tukiem._Kiem.ngay(d)) else None
        gia_moi = xemso.tien(so, d.get("tien_ma") or tien) if moi in tukiem.TIEN else {"tien": None, "so": x._dem(str(so))}
        hieu.append({"ma": "so", "cho": {"hang": [[z[1], z[1]]]} | ({"trang": z[0]} if nhieu else {}), "truong": moi, "so_dong": 1, "gia": gia_moi} | ({"khoang": {"tu": n[0], "den": n[1]}} if n else {}))
        goc.append(" ".join(filter(None, (_TEN_SO.get(moi) if chon in (xemso.GO_DOI, xemso.GO_GIU) else None, gia, {1000: "nghìn", 1000000: "triệu"}.get(q["lai"]) if chon == xemso.GO_THEO else None, tien))))
    stt = max((y["stt"] for t in traloi.values() for y in t.get("td") or ()), default=0) + 1
    return {"id": ma, "stt": stt, "ap": ap, "tl": {}, "may": True}, {"goc": ", ".join(goc)[:tudo.GOC_TOIDA], "thaotac": hieu}


def so_doi(x, traloi: dict, ma: str, truoc) -> list:
    """Các số câu gõ `ma` thay cho số trong tệp: số cũ → số mới; ô lỗi thì kèm `chu` = chữ trong ô."""
    loi = {(t, r, xemso.chu_cot(k)): s for (t, r, k), s in _chu_loi(truoc).items()}
    ra = []
    cua = {(k["trang"], d["hang"], d["nhom"]): d for k, d in x.het}
    nhan = {k["trang"] for k in x.goc["khoi"] if k.get("nhan_dv")}
    ds = [y for t in traloi.values() for y in t.get("td") or () if y["id"] == ma]
    for (t, r, g), v in sorted(tudogop.gop(ds).items(), key=str):
        if tudogop.bo_qua(v):
            continue
        d = cua.get((t, r, g)) or {}
        for f, (moi, tien, cu, cot, _, chu) in tudogop.so_go(v).items():
            tien = (d.get("tien_ma") or tien) if f in tukiem.TIEN else None
            hang = r
            if t in nhan and (o := (d.get("gt") or {}).get(f)) and o[2]:          # mỗi chỉ số 01 hàng: nêu đúng ô của chỉ số đó
                hang, cot = o[2][0], xemso.chu_cot(o[2][1])
            so = lambda s: None if s is None else xemso.tien(Decimal(s), tien) if f in tukiem.TIEN else {"tien": None, "so": float(s) if "." in s else int(s)}
            ra.append({"trang": t, "hang": hang, "cot": cot, "shop": d.get("shop_ma"), "ten": x.ten_shop(d) if d else None, "ngay": tukiem._Kiem.ngay(d) if d else None, "truong": f, "cu": so(cu), "moi": so(moi)} | ({"chu": s} if (s := chu or loi.get((t, hang, cot))) else {}))
    return xemso.so_trong_tep(x.goi, ra, x.o_lai())


def _bo_y_da_dung(x, q: dict, pv: dict, kq: dict) -> None:
    """Câu gõ nêu cả shop không còn trong câu hỏi ("Shop A theo nghìn, Shop B số đã đủ" khi Shop A đã nhớ theo nghìn): ý đúng như đang dùng thì không phải làm gì, bỏ khỏi `kq`."""
    def dung(h, a) -> bool:
        if h["ma"] != "cach_doc" or a["dong"] or set(h["cho"]) - {"ten", "trang"} or "ten" not in h["cho"] or not set(h) & {"tien", "he_so"} or set(h) & {"kieu_so", "thu_tu", "nam", "ky_dai"}:
            return False
        ds = [d for k, d in x.het if k["trang"] in a["trang"] and x.ten_shop(d) == h["cho"]["ten"]]
        nho = x._nho_dv(q).get("shop") or {}
        return bool(ds) and all(h.get("tien") in (None, d.get("tien_ma")) and ("he_so" not in h or (s := x._shop_cua(d)) and nho.get(s["ma"]) == h["he_so"]) for d in ds)
    giu = [i for i, (h, a) in enumerate(zip(kq["hieu"], kq["ap"])) if not dung(h, a)]
    if giu:
        kq["hieu"], kq["ap"] = [kq["hieu"][i] for i in giu], [kq["ap"][i] for i in giu]


def _hoi_lai(ma: str) -> dict:
    """Áp thử rồi mà ý đã gõ chưa vào hết: lý do để AI sửa thao tác, hoặc hỏi người nạp."""
    return {"hieu": [], "hoi": {"ma": ma, "ly": [f"áp thử vào tệp chưa ra đúng ý: {tudo.LY[ma]}"]}}


AI = "ai"                # mã của phần AI đã trả lời trong `td`, không phải câu gõ


def ca_shop(td: list, i: str, c: dict, y: dict) -> dict:
    """Câu loại tiền đã biết vài shop (`td` có phần AI trả lời): câu trả lời `y` chỉ áp cho các shop `c` còn hỏi, các shop đã biết giữ nguyên."""
    biet = next((x["tl"][i] for x in td if x["id"] == AI and i in (x.get("tl") or {})), None)
    if not biet:
        return y
    return {"chon": "theo_shop", "them": biet["them"] | (y.get("them") or {s["ten_tep"]: y["chon"] for s in c["dulieu"]["shop"]})} | ({"nho": biet["nho"]} if biet.get("nho") else {})


def _doi_ten(kq: dict, pv: dict) -> bool:
    """Câu gõ có nói 01 tên shop ghi trong tệp là shop nào không: việc của người được sửa Bộ mã chung."""
    ten = {(d["trang"], d["hang"], d["nhom"]) for d in pv["dong"] if d["ten"]}
    return any(h["ma"] == "shop" and ten & set(a["dong"]) for h, a in zip(kq["hieu"], kq["ap"]))


def _phan_rieng(x, q: dict, c: dict, ap: list, tl: dict) -> dict:
    """Phần của câu gõ thuộc riêng câu `c` trong câu trùng ở nhiều trang, nhiều ngày `q`."""
    if "cung" not in q:
        return {"ap": ap, "tl": tl}
    cua = _cua_dong(x, q, c)
    rieng = [a | {"dong": ds} for a in ap if (ds := tudogop.gon(filter(cua, tudogop.mo(a["dong"]))))]
    return {"ap": rieng, "tl": {j: t for j, t in tl.items() if _cua_cau(c, j)}}


def _ap_cung(truoc, q: dict, traloi: dict, tinh, xem, cach, id_: dict, ap: list, doc: list, tl: dict, ct: list, nut) -> tuple[dict, list, list, list, list]:
    """Câu gõ ở câu trùng nhiều trang: trang nào câu gõ nói tới thì câu của trang đó nhận, trang còn lại vẫn là câu chờ → (câu trả lời mới của lô, mã các câu nhận, mã các câu
    nhận theo nút, việc theo dòng không nằm ở câu nào, `ct`)."""
    moi, y, js, nut_cua, roi = dict(traloi), truoc, [], [], []
    if ct or doc:
        y = xem(tinh({i: t for i, t in traloi.items() if i not in {c["id"] for c in q["cung"]}} | {tudogop.SUA: cach(ap=_ca_hang(truoc, doc), ct=ct, cau=None)}))
    hien = {z["id"]: z for z in y.kq["cau"]}
    for c in q["cung"]:
        i, r = c["id"], _phan_rieng(truoc, q, c, ap, tl)
        if c["ma"] != "CH2":            # bảng ngang: câu của ngày đó đã trả lời một phần thì giữ phần đó, như câu không gộp
            cu = traloi.get(i) or {}
            if i not in hien:
                roi, r = [*roi, *r["ap"]], r | {"ap": []}
            if r["tl"] or r["ap"] or nut is not None and i in hien:
                js.append(i)
                nut_cua += [] if i in r["tl"] else [i]
                moi[i] = {"chon": xemso.TU_DO, "them": None, "dau0": cu.get("dau0") if cu.get("td") else (y.cau(hien[i]) if i in hien else truoc.cau(c))["dau"],
                          "td": [*(cu.get("td") or ()), id_ | r | ({} if i in r["tl"] or nut is None else {"nut": True})]} | xemso.cua_go(cu)
        elif i not in hien:               # ý gõ kèm làm câu của trang này không còn hiện: nghĩa vừa gõ sửa thẳng cách đọc cột đó
            if i in r["tl"] and c.get("hoi_cot") and not c.get("nhan"):
                f = r["tl"][i]["chon"]
                ct = [*ct, {"phan": _phan_hoi(c), "cot": c["hoi_cot"], "truong": f, "kieu": _kieu(f)}]
            roi += r["ap"]
        elif r["tl"] or r["ap"] or nut is not None:
            js.append(i)
            nut_cua += [] if i in r["tl"] else [i]
            moi[i] = {"chon": xemso.TU_DO, "them": None, "dau0": y.cau(hien[i])["dau"], "td": [id_ | r | ({} if i in r["tl"] or nut is None else {"nut": True})]}
    for i in js:
        moi[i]["cung"] = js
    if ct or doc or roi:
        moi[tudogop.SUA] = cach(ap=[*_ca_hang(truoc, doc), *roi], ct=ct, cau=js[0] if js else None)
    return moi, js, nut_cua, roi, ct


def thu(tinh, xem, q: dict, truoc, traloi: dict, bi_danh: dict | None, goc: str, thaotac: list[dict], cum: list[dict], ma: str, cach_tach: dict | None = None, ai_hoi: tuple = ()) -> dict:
    """Áp câu gõ `goc` (thao tác `thaotac` đã qua `tudo.doc`) vào câu hỏi `q` của `truoc` (`xemso._Xem`).
    `tinh(traloi)` = `xemso.tinh` của lô; `xem(kết quả)` = `xemso._Xem` của kết quả đó; `ma` = mã câu gõ; `cach_tach` = cách tách
    của AI, cần khi câu gõ đổi 01 phần thành số bán hàng; `ai_hoi` = các câu AI đã hỏi mà người nạp đã đáp.
    → {hieu: [], hoi: {ma, ly}} khi chưa khớp tệp, không áp gì; hoặc {hieu, hoi: None, thu, tong, con_lai, doi_ten, so_doi, dau_thu, traloi, kq}: `traloi` = câu trả lời mới của cả lô nếu người nạp nhận."""
    pv, i = pham_vi(truoc, q, bi_danh) | {"ai_hoi": ai_hoi}, q["id"]
    kq = tudo.kiem(_bo_cot_hoi(q, thaotac), goc, cum, pv)
    if kq["hoi"]:
        return {"hieu": [], "hoi": kq["hoi"]}
    _bo_y_da_dung(truoc, q, pv, kq)
    try:
        goc_ct = (cach_tach or {}).get("khoi") or [{} for _ in truoc.goc["khoi"]]
        ap, doc, tl, ct, (nut, ten, neu) = _ap(truoc, q, pv, kq, tudogop.sua_ct({"khoi": goc_ct}, truoc.tl)["khoi"])
    except _KhongRo as e:
        return _hoi_lai(str(e))
    ap = _ca_ten(truoc, q, kq, ap)
    stt = max((y["stt"] for t in traloi.values() for y in t.get("td") or ()), default=0) + 1
    dau = {"dau": [[p, tudogop.dau_phan(goc_ct[p - 1])] for p in sorted({c["phan"] for c in ct} | (set(q["phan"]) if q["ma"] == PHAN else set()))]} if cach_tach else {}
    x0 = truoc
    if doc and q["ma"] != PHAN and any(len(khoa.get(z, ())) < 2 for khoa in [_khoa_shop(truoc, ten)] for _, dong, *_ in doc for z in dong):               # hàng ngoài bảng, ô shop "như hàng trên": áp rồi mới biết dòng đó của shop nào
        x0 = xem(tinh(traloi | {c["id"]: {"chon": xemso.TU_DO, "them": None, "dau0": truoc.cau(c)["dau"], "td": [{"id": ma, "stt": stt} | _phan_rieng(truoc, q, c, ap, tl)]} for c in _cung(q)}))
    doc = _ca_shop(x0, q, doc, ten, neu)
    if any(a.get("ca") for a in ap):            # loại tiền, đơn vị gõ cùng câu với tên shop: cùng danh sách hàng với tên shop
        doc = [a if any(f.endswith(":rieng") or f.startswith("he_so:cot:") and v[1] == "rieng" for f, v in a["viec"].items()) else a | {"ca": True} for a in doc]
    cach = lambda **k: {"chon": xemso.TU_DO, "them": None, "td": [*((traloi.get(tudogop.SUA) or {}).get("td") or ()), {"id": ma, "stt": stt} | k | dau]}
    if la_phan := q["ma"] == PHAN:
        sua = lambda: traloi | {tudogop.SUA: cach(ap=[*ap, *_ca_hang(truoc, doc)], ct=ct, cau=None, phan=q["phan"])}
        moi = sua()
    elif "cung" in q:
        moi, js, nut_cua, roi, ct = _ap_cung(truoc, q, traloi, tinh, xem, cach, {"id": ma, "stt": stt}, ap, doc, tl, ct, nut)
        doc = [*doc, *roi]
    else:
        if q["ma"] in tudogop.VE_SO:             # câu về số thuộc 01 shop: đổi shop là cách đọc các dòng đó, phải có trước khi câu hiện ra
            doc, ap = [*doc, *(a for a in ap if "shop" in a["viec"])], [a for a in ap if "shop" not in a["viec"]]
        cu = traloi.get(i) or {}
        td, dau0 = cu.get("td") or [], cu.get("dau0")
        if not td:
            dau0 = truoc.cau(q)["dau"]
            if cu.get("chon") == "theo_shop":           # câu loại tiền AI đã trả lời cho vài shop: giữ phần đó, câu gõ chỉ nói các shop còn hỏi
                td, dau0 = [{"id": AI, "stt": 0, "ap": [], "tl": {i: {k: cu[k] for k in ("chon", "them", "nho") if cu.get(k)}}}], cu["dau"]
        if i in tl:
            tl[i] = ca_shop(td, i, truoc.cau(q), tl[i])
        ro, roi = False, []
        if ct or doc:          # ý gõ kèm đổi số, đổi cột của câu đang hỏi: câu trả lời đi với câu hỏi sau khi áp các ý đó
            y = xem(tinh({j: t for j, t in traloi.items() if j != i} | {tudogop.SUA: cach(ap=_ca_hang(truoc, doc), ct=ct, cau=None)}))
            giong = lambda z: z["ma"] == q["ma"] and z["id"].rpartition(":")[2] == i.rpartition(":")[2] and y.khoa_cua(z) == truoc.khoa_cua(q)
            if z := next((z for z in y.kq["cau"] if z["id"] == i), None) or next((z for z in y.kq["cau"] if not td and giong(z)), None):
                i, dau0 = z["id"], y.cau(z)["dau"]             # đổi shop thì mã câu đổi theo
            elif i in tl and q.get("hoi_cot"):                 # ý gõ kèm làm câu về nghĩa cột không còn hiện: nghĩa vừa gõ sửa thẳng cách đọc cột đó
                f, t = tl.pop(i)["chon"], q["trang"]
                ct = [*ct, *({"phan": p, "cot": q["hoi_cot"], "truong": f, "kieu": _kieu(f)} for p in _phan_cua(truoc, q, t))]
                ro = True
            if not z:              # câu không còn hiện: việc theo dòng đi cùng các ý kèm, không nằm lại ở câu đã mất
                ap, roi = [], ap
                if i in traloi:    # số đã gõ, hàng đã bỏ, đã để chờ ở câu đó là của hàng, không mất theo câu
                    traloi = tudogop.giu_so(traloi, i, xemso.phan_cua(truoc.goi), goc_ct, truoc.tl)
        dap = bool(ap or tl or ct and not ro) or nut is not None or not doc and not ct            # chỉ nói loại tiền, đơn vị thì câu này còn nguyên, chưa ai trả lời
        moi = dict(traloi)
        if dap:
            moi[i] = {"chon": xemso.TU_DO, "them": None, "dau0": dau0, "td": [*td, {"id": ma, "stt": stt, "ap": ap, "tl": tl} | ({"nut": True} if nut is not None else {})]} | (xemso.cua_go(cu) if i == q["id"] else {})
        if ct or doc:
            moi[tudogop.SUA] = cach(ap=[*_ca_hang(truoc, doc), *roi], ct=ct, cau=i if dap else None)
            doc = [*doc, *roi]
        js, nut_cua = [i], [i]
    r = tinh(moi)
    x = xem(r)
    if la_phan and (ap_ca := _cho_ca_hang(truoc, x, ap)):
        ap = ap_ca
        moi = sua()
        r = tinh(moi)
        x = xem(r)
    if nut is not None and (cac := [y for y in x.kq["cau"] if y["id"] in nut_cua and y["id"] in r["traloi"]]):                 # phần chưa thao tác nào nói tới: như bấm nút trên câu còn lại
        for con in cac:
            c = x.cau(con)
            if not (y := xemso.kiem_chon(c, nut, None)):
                return _hoi_lai("dong")
            moi[con["id"]] |= ca_shop(moi[con["id"]]["td"], con["id"], c, y) | {"dau": c["dau"]}
        r = tinh(moi)
        x = xem(r)
    if {y["id"] for y in _bi_go(x, ap)} - {y["id"] for y in truoc.kq["cau"]}:       # số gõ kèm loại tiền khác loại tiền của dòng
        return _hoi_lai("so")
    nay = xemso.dang_dung(r["traloi"])
    if not la_phan and not (js and {*js} <= {*nay}) and not ct and not doc:
        return _hoi_lai("dong")
    dong_cua = lambda ds: {y for a in ds for y in tudogop.mo(a["dong"])}
    (hoi, da), noi, doi = _khoa_cua(truoc, q), dong_cua([*ap, *doc]), dong_cua(doc)
    if la_phan:                 # phần còn lại giữ như cũ, không phải hỏi
        cua, con, giu = hoi | noi if ct else noi, set(), 0 if ct else len(hoi - noi)
    else:
        cua, con = set(tudogop.mo(nay[i]["cua"])) if "cua" in nay.get(i, {}) and "cung" not in q else hoi, set()          # phần còn lại máy tự trả lời theo điều đã nhớ thì không có `cua`
        for y in _cung(q):
            con |= xemso.con_hoi(x, q["ma"], cua if len(_cung(q)) == 1 else cua & truoc.khoa_cua(y), {*nay[i]["cua_cot"]} if "cua_cot" in nay.get(i, {}) and "cung" not in q else xemso.cot_cau(y))
        if con >= hoi and not noi & da:                # câu hỏi còn nguyên: vẫn nhận khi câu gõ đổi số, loại tiền, đơn vị, kỳ, nghĩa cột; bảng thử nêu các dòng đó
            if not ct and not doc and not any(k == "ky" or k.startswith(("so:", "cho_so:")) for a in ap for k in a["viec"]):          # chưa giải được dòng nào
                return _hoi_lai("dong")
            doi = hoi if ct or any("ky" in a["viec"] for a in ap) else doi
        giu, con = len(con), con - doi
    if ma_hoi := _chua_vao(x, [*ap, *doc], ct):
        return _hoi_lai(ma_hoi)
    nhom = _nhom_dong(x, cua | doi | _dong_doi(truoc, x), con)
    se_ghi = {(k["trang"], d["hang"], d["nhom"]) for k, d in x.co}
    for h in kq["hieu"]:             # loại tiền, đơn vị áp rộng hơn các dòng của câu: nêu đúng số dòng được áp
        if "_dong" in h:
            h["so_dong"] = len(h.pop("_dong") & se_ghi)
    ten = lambda s: (x.shop.get(s) or {}).get("ten")
    ds = []
    for (vao, shop), g in nhom.items():
        ngay = sorted(k for d in g["ds"].values() if (n := tukiem._Kiem.ngay(d)) and (k := docgia.dau_cuoi(n)))
        ds.append({"ghi_vao": vao, "shop": shop, "ten": ten(shop), "tu": ngay[0][0] if ngay else None, "den": max(b for _, b in ngay) if ngay else None, "so_dong": len(g["dong"]), "tien": _tien_nhom(g["ds"].values())})
    thu_tu = {v: n for n, v in enumerate(("chiso_shop", "quangcao_tieu", "doichieu", "giu_goc", "de_cho", "bo"))}
    ds.sort(key=lambda y: (thu_tu[y["ghi_vao"]], y["tu"] or "", y["ten"] or ""))
    con_cau = sorted([y["id"], x.cau(y)["dau"], y["so_dong"]] for y in x.kq["cau"])
    dau = hashlib.sha256(json.dumps([x.dau(), con_cau, ds], ensure_ascii=False).encode()).hexdigest()[:32]
    tien = {a["viec"]["tien"] for a in doc if "tien" in a["viec"]}
    return {"hieu": kq["hieu"], "hoi": None, "thu": ds, "tong": {"so_dong": sum(y["so_dong"] for y in ds), "tien": _tien_nhom({k: d for g in nhom.values() for k, d in g["ds"].items()}.values())},
            "con_lai": giu, "doi_ten": _doi_ten(kq, pv), "so_doi": so_doi(x, nay, ma, truoc), "khac_tep": [{"tien": y["them"]["tien"], "tep": y["them"]["tep"], "ten": y["them"]["ten"], "so_dong": y["so"]} for y in x.bao(0) if y["ma"] == "tien_khac_tep" and y["them"]["tien"] in tien], "dau_thu": dau, "traloi": r["traloi"], "kq": r}
