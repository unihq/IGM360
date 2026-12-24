"""Bố cục tệp đã xác nhận: lưu ở B04 `khuon`, tệp sau cùng bố cục thì máy tự tách, 0 lượt AI (0.12.9 T129-H5; QĐ903, QĐ905, QĐ35, QĐ50, QĐ55).

05 dấu hiệu của 01 bố cục: (a) tiêu đề và thứ tự cột, (b) kiểu ô từng cột ở `bo_tieude_json`; (c) dấu số, (d) loại tiền và đơn vị, (e) thứ tự ngày,
tháng ở `anhxa_json.dau_hieu`. Khác a, b, có chữ lạ hay số lạ ngoài bảng: AI đọc lại cả tệp. Khác c, d, e: giữ cách ghép cột, chỉ hỏi lại đúng chỗ
đổi; người nạp xác nhận xong thì thành bố cục mới (dòng mới, mã mới), bố cục cũ giữ nguyên.

Câu trả lời được nhớ: nghĩa cột, dấu số, thứ tự ngày tháng, ngày là ngày thường hay tên của cả tuần, cả tháng, ô trống lấy như hàng trên, đơn vị khi tệp có ghi. Tệp không ghi loại tiền,
đơn vị thì câu trả lời nhớ riêng từng mã shop (`_nho_shop`, QĐ935), `xemso` chỉ dùng lại cho đúng shop đó. Không nhớ: năm, tên shop, từng hàng, từng số.
Bảng ngang mỗi ngày 01 cột: mọi chữ cột ở đây là cột của bản lưu (01 nhóm ngày, xem `neo.Ngang`), đổi sang cột của từng tệp khi dùng (`_mo_nho`).
Không lưu số hàng, chữ của hàng dữ liệu, bí danh; chữ ngoài bảng chỉ lưu mã băm. Dòng B04 hỏng hoặc có khóa lạ thì coi như chưa nhớ."""
from __future__ import annotations

import json
import logging
from collections import defaultdict
from decimal import Decimal

from maychu.dulieu import ketnoi, muigio
from maychu.hethong.mohinh import apcach, cachtach, neo
from maychu.hethong.mohinh.docchu import chu_cot

log = logging.getLogger(__name__)
NHO = frozenset(("CH1", "CH2", "CH14", "CH4", "CH5", "CH6"))
CHU_LA_TOIDA = 500     # CTO đặt: số chữ ngoài bảng được nhớ; nhiều hơn thì không dùng lại
THU_TOIDA = 8          # CTO đặt: số bố cục trùng tiêu đề được thử cho 01 tệp
_KHOA_ANHXA = {"dung_lai", "mau", "nho", "dau_hieu", "chu_la", "ngoai"}
_THAP_PHAN = {",": "cham", ".": "phay"}      # dấu thập phân đọc được → câu trả lời CH4: dấu ngăn nghìn


def _json(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _phan(ct: dict) -> list[int]:
    """Số thứ tự các phần có khuôn đích, đúng thứ tự trong bản lưu."""
    return [i for i, k in enumerate(ct.get("khoi") or (), 1) if k["khuon_dich"] != "bo_qua"]


def _cum(mau: dict, ct: dict) -> dict[int, neo.Ngang]:
    """{số thứ tự phần: cụm cột ngày của tệp này}, chỉ các phần bản lưu giữ 01 nhóm mẫu."""
    return {j: neo.ngang(ct["khoi"][j - 1]) for j, k in enumerate(mau["khoi"], 1) if "ngang" in k}


def _doi_qc(m: dict, cum: dict, doi: str) -> dict | None:
    """Câu chọn cột quảng cáo ("phần:cột"), đổi chữ cột: `doi` = "mo_chu" từ bản lưu sang tệp, "gon_chu" ngược lại; không đổi được thì None, tệp sau hỏi lại."""
    f = lambda c: c if not (x := c.partition(":"))[0].isdigit() or int(x[0]) not in cum else f"{x[0]}:{getattr(cum[int(x[0])], doi)(x[2])}"
    try:
        return m | {"lua": [f(c) for c in m["lua"]], "chon": f"cot:{f(m['chon'][4:])}" if m["chon"].startswith("cot:") else m["chon"]}
    except neo._KhongLuu:
        return None


def _mo_nho(nho: list[dict], cum: dict) -> list[dict]:
    """Điều đã nhớ, theo chữ cột của tệp này; điều nhớ ở nhóm ngày mẫu áp cho cột cùng vị trí ở mọi nhóm ngày."""
    ra = []
    for m in nho:
        if m["phan"] == 0 and m["ma"] == "CH2":
            ra.append(_doi_qc(m, cum, "mo_chu"))
        elif m["phan"] in cum and m["ly"] != "ky":
            g = cum[m["phan"]]
            m = m | ({"lua": [g.mo_chu(c) for c in m["lua"]], "chon": g.mo_chu(m["chon"])} if m["ma"] == "CH2" else {})
            ra += [m | {"khoa": k} for k in g.moi_nhom(m["khoa"])]
        else:
            ra.append(m)
    return ra


class _GopNgay:
    """Đơn vị người nạp trả lời ở từng cột ngày → 01 điều nhớ cho nhóm mẫu. Các ngày có số mà trả lời khác nhau thì không nhớ; có ngày phải nhân thì tệp sau phải
    hỏi (`hoi`), không tự áp."""

    def __init__(self, kq: dict, cum: dict):
        self.cum, self.hoi, self.dau = cum, {}, kq["dau"]

    def gop(self, j: int, ds: dict) -> dict:
        """{cột: đơn vị} của phần `j` → {cột của bản lưu: đơn vị}."""
        g, ra, nhom = self.cum.get(j), {}, defaultdict(dict)
        if not g:
            return dict(ds)
        for c, n in ds.items():
            if (i := g.nhom(c)) is None:
                ra[g.gon_chu(c)] = n
            else:
                nhom[g.dau_nhom(c)][i] = n
        for c, x in nhom.items():
            gt = {x.get(i, 1) for i, k in enumerate(g.moi_nhom(c)) if i in x or (self.dau.get(str(j)) or {"cot": {}})["cot"].get(k, {}).get("kieu")}
            if len(gt) == 1:
                ra[c] = gt.pop()
            elif (n := max((y for y in gt if isinstance(y, int)), default=1)) != 1:
                self.hoi[j, c] = max(n, self.hoi.get((j, c), 1))
        return ra


def _doi_ax(ax: dict, j: int, g: neo.Ngang | None) -> dict:
    """Bản ghi với phần `j` đổi sang cột của tệp này."""
    if not g or "ngang" not in ax["mau"]["khoi"][j - 1]:
        return ax
    khoi = [neo._mo_cot(k["ct"], g) if i == j else k["ct"] for i, k in enumerate(ax["mau"]["khoi"], 1)]
    dau = {i: x | {"cot": {k: y for c, y in x["cot"].items() for k in g.moi_nhom(c)}} if i == str(j) else x for i, x in ax["dau_hieu"].items()}
    return ax | {"mau": ax["mau"] | {"khoi": [k | {"ct": c} for k, c in zip(ax["mau"]["khoi"], khoi)]}, "dau_hieu": dau, "nho": _mo_nho(ax["nho"], {j: g})}


def _tach_ma(q: dict) -> tuple[int, str] | None:
    """Mã câu của `apcach` → (số thứ tự phần, khóa); câu không thuộc 01 phần → None."""
    i, co, khoa = q["id"][len(f"{q['ma']}:{q['trang']}:"):].partition(":")
    return (int(i), khoa) if co and i.isdigit() else None


def _nho_duoc(q: dict, chon) -> bool:
    if q["ma"] not in NHO or chon == "de_cho" or q.get("ly") == "doi" or "quan_he" in q or not (x := _tach_ma(q)):
        return False
    return {"CH5": x[1].endswith(":dao"), "CH6": chon == "nhu_hang_tren"}.get(q["ma"], True)


def _muc(q: dict, i: int, khoa: str, chon) -> dict:
    return {"phan": i, "ma": q["ma"], "khoa": khoa, "chon": chon, "lua": list(q["chon"]), "ly": q.get("ly"), "dv_chu": q.get("dv_chu")}


def _tu_ap(m: dict) -> bool:
    """Câu đơn vị chỉ tự trả lời khi tệp có ghi đơn vị: ở tiêu đề, ghi chú (`dv_chu`) hoặc ngay trong ô (khóa "o:…")."""
    return m["ma"] != "CH14" or bool(m["dv_chu"]) or m["khoa"].startswith("o:")


def _khop(m: dict, q: dict) -> bool:
    """Câu hỏi lần này có đúng là câu đã trả lời: cùng lựa chọn, cùng lý do, cùng chữ ghi đơn vị."""
    return (m["lua"], m["ly"], m["dv_chu"]) == (list(q["chon"]), q.get("ly"), q.get("dv_chu"))


def _gon_cau(q: dict, g: neo.Ngang) -> dict:
    """Câu hỏi của bảng ngang với chữ cột của bản lưu; `id_tep` = mã câu trong tệp."""
    i, khoa = _tach_ma(q)
    return q | {"id_tep": q["id"], "id": f"{q['ma']}:{q['trang']}:{i}:{g.dau_nhom(khoa)}"} | ({"chon": [g.gon_chu(c) for c in q["chon"]]} if q["ma"] == "CH2" else {})


def _lech_o(kq: dict, o_cua: dict[str, set]) -> set[str]:
    """Câu đã nhớ về từng ô (dấu số, ô có chữ nghìn) mà số đọc ra lệch từ 30 lần so với các ô đọc rõ cùng cột, cùng shop (không có thì cả cột) → các câu không áp (QĐ990)."""
    cot, tat, ra = defaultdict(list), {o for x in o_cua.values() for o in x}, set()
    for k in kq["khoi"]:
        for d in k.get("dong") or ():
            for f, v in d["gt"].items():
                if isinstance(v[0], Decimal) and v[0] and v[2]:
                    cot[k["i"], f].append(((k["trang"], *v[2]), abs(v[0]), str((d["gt"].get("shop") or ("",))[0])))
    for ds in cot.values():
        ro = [(n, s) for o, n, s in ds if o not in tat]
        for i, o_cau in o_cua.items():
            for o, n, s in ds:
                if o in o_cau and (so := sorted(m for m, t in ro if t == s) or sorted(m for m, _ in ro)) and not Decimal(1) / 30 < n / so[len(so) // 2] < 30:
                    ra.add(i)
    return ra


def _hien(tra: dict) -> dict:
    """Câu đã nhớ về cách đọc chữ trong ô để `_Xem.tu_biet` trả lời: màn hiện cách đang đọc, đổi được, trái căn cứ thì hỏi (QĐ935)."""
    return {f"nho:{i}" if apcach.doc_o(i) else i: x if apcach.doc_o(i) else {"chon": x["chon"]} for i, x in tra.items()}


def _ap_nho(bang: dict, ct: dict, bi_danh, nho: list[dict], shop, da_xem=None, phai: dict | None = None) -> tuple[dict, dict]:
    """Áp cách tách, trả lời dần các câu đã nhớ khi câu đó hiện ra → (kết quả, {id câu: câu trả lời}). Câu đơn vị, loại tiền phải xét lại mỗi tệp đứng trước nhiều câu
    khác: trả lời tạm để các câu đã nhớ xếp sau hiện ra, xong thì bỏ câu tạm và tính lại."""
    muc = {(m["phan"], m["ma"], m["khoa"]): m for m in nho if _tu_ap(m)}
    tra, tam, o_cua, khong = {}, {}, {}, set()
    while True:
        kq = apcach.ap(bang, ct, bi_danh, tam | tra, shop, da_xem, phai)
        moi, moi_tam = {}, {q["id"]: {"chon": q["chon"][0] if q["ma"] == "CH14" else "USD"} for q in kq["cau"] if muc and q["id"] not in tam and (q["ma"] == "CH14" and q["chon"] or q["ma"] == "CH3" and "::" not in q["id"])}
        for q in kq["cau"]:
            if q["id"] not in tra and q["id"] not in khong and (x := _tach_ma(q)) and (m := muc.get((x[0], q["ma"], x[1]))) and _khop(m, q):
                moi[q["id"]] = {"chon": m["chon"], "lua": list(q["chon"])}
                if q["ma"] == "CH4" or m["khoa"].startswith("o:"):
                    o_cua[q["id"]] = {(q["trang"], r, cachtach._so_cot(c)) for r in q["hang"] for c in q["cot"]}
        if not moi and not moi_tam:
            kq = apcach.ap(bang, ct, bi_danh, tra, shop, da_xem, phai) if tam else kq
            if not (lech := _lech_o(kq, o_cua)):
                return kq, tra
            for i in lech:                  # mỗi câu chỉ bị bỏ 01 lần, không nhận lại
                khong.add(i)
                del tra[i], o_cua[i]
            tam = {}
            continue
        tra |= moi
        tam |= moi_tam


# ---- câu chọn cột quảng cáo: 01 câu cho cả tệp, nhớ ở phần số 0; cột ghi là "phần:cột", không ghi tên trang tính
def _nho_qc(kq: dict, tra_loi: dict, nho: dict) -> None:
    so = {f"{k['trang']}!{q[0]}": f"{k['i']}:{q[0]}" for k in reversed(kq["khoi"]) for f, q in (k.get("qc") or {}).items()
          if any(d["gt"].get(f, (None,))[0] for x in ("dong", "hoi_dong", "cho_dong") for d in k.get(x) or ())}
    for i, x in tra_loi.items():
        if i.startswith("CH2::quangcao"):
            khoa, chon = i[5:], x.get("chon")
            nho.pop((0, "CH2", khoa), None)
            if str(chon).startswith("cot:"):
                chon = (c := so.get(chon[4:])) and f"cot:{c}"
            if chon and chon != "de_cho" and all(c.partition(":")[0].isdigit() for c in so.values()):      # có hàng ngoài bảng thì không nhớ
                nho[0, "CH2", khoa] = {"phan": 0, "ma": "CH2", "khoa": khoa, "chon": chon, "lua": sorted(so.values()), "ly": "quangcao", "dv_chu": None}


# ---- ngày là ngày thường hay tên của cả tuần, cả tháng: riêng từng kiểu câu; câu của cả tệp, của 01 shop nhớ ở phần số 0
def _nho_ky(tra_loi: dict, nho: dict, phan: list[int], mau: dict) -> None:
    """`mau` = {id câu: dấu của các ngày trong tệp}: tệp sau có các ngày khác dấu (thứ khác, chỗ khác trong tháng) thì câu "cả tuần", "cả tháng" không áp."""
    for i, x in tra_loi.items():
        dau, _, ly = i.removeprefix("CH5::").partition(":")
        if not i.startswith("CH5::") or dau.isdigit() and int(dau) not in phan:
            continue
        j, khoa = (phan.index(int(dau)) + 1, ly) if dau.isdigit() else (0, i[5:])
        nho.pop((j, "CH5", khoa), None)
        if x.get("chon") not in (None, "de_cho"):
            nho[j, "CH5", khoa] = {"phan": j, "ma": "CH5", "khoa": khoa, "chon": x["chon"], "lua": [mau.get(i, x.get("mau", ""))], "ly": "ky", "dv_chu": None}


def _lay_ky(nho: list[dict], phan: dict[int, int]) -> dict:
    """Ngược lại: `phan` = {số thứ tự phần lúc nhớ: số thứ tự phần của tệp này}. Mọi câu đã nhớ về kỳ được áp ở đây."""
    return {f"CH5::{phan[m['phan']]}:{m['khoa']}" if m["phan"] else f"CH5::{m['khoa']}": {"chon": m["chon"], "mau": next(iter(m["lua"]), "")}
            for m in nho if m["ma"] == "CH5" and m["ly"] == "ky" and (not m["phan"] or m["phan"] in phan)}


# ---- loại tiền, đơn vị tệp không ghi: theo từng mã shop; khóa "<khóa câu>@<mã shop>", `ly` = "shop"
def _muc_shop(phan: int, ma: str, khoa: str, shop: str, chon, lua=(), dv_chu: str | None = None) -> tuple[tuple, dict]:
    k = f"{khoa}@{shop}"
    return (phan, ma, k), {"phan": phan, "ma": ma, "khoa": k, "chon": chon, "lua": list(lua), "ly": "shop", "dv_chu": dv_chu or None}


def _nho_shop(nho: dict, phan: list[int], tra_loi: dict, dv: dict, dau: dict, theo: dict) -> None:
    """`theo` = {"tien": {phần: {mã shop: loại tiền theo câu trả lời}}, "shop": {phần: các mã shop có số tiền}, "khai": {"mã shop:loại tiền tệp ghi": (loại tiền đã chọn khi tệp ghi
    khác phần khai, các lựa chọn)}, "don_vi": {phần: {khóa cột: {mã shop: đơn vị người nạp gõ}}} khi các shop khác nhau, "ai": câu AI trả lời theo chữ của riêng tệp này, không nhớ}; `dv` = {(phần, khóa): đơn vị vừa trả lời mà tệp không ghi}."""
    for j, i in enumerate(phan, 1):
        for ma, tien in (theo["tien"].get(i) or {}).items():
            k, m = _muc_shop(j, "CH3", "", ma, tien)
            nho[k] = m
        co = {khoa: n for (x, khoa), n in dv.items() if x == j}
        tien_1 = [x for x, y in dau.get(str(j), {}).get("cot", {}).items() if y.get("dv") and y["dv"][0] == 1]          # cột tiền mà tệp không ghi đơn vị
        ghi = any((x.get("dv") or [1])[0] != 1 for x in dau.get(str(j), {}).get("cot", {}).values())
        go = (theo.get("don_vi") or {}).get(i) or {}
        chu = {khoa: (x.get("dv") or [1, ""])[1] for khoa, x in dau.get(str(j), {}).get("cot", {}).items()}          # chữ ghi đơn vị trong tệp: điều nhớ chỉ dùng khi tệp sau ghi y như vậy
        for khoa, x in dau.get(str(j), {}).get("cot", {}).items():
            for ma, n in go.get(khoa, {}).items() if (x.get("dv") or [1])[0] != 1 else ():
                k, m = _muc_shop(j, "CH14", khoa, ma, n, dv_chu=chu.get(khoa))
                nho[k] = m
        for ma in sorted({*theo["shop"].get(i, ())}):          # cột không được gõ cho shop đó thì theo câu đã trả lời cho phần còn lại
            lan = (tra_loi.get(f"CH14::{ma}:lai") or {}).get("chon")
            lan = lan if lan in (1, 1000, 1_000_000) else None            # người nạp thấy lệch cỡ rồi chọn lại đơn vị: thay cho câu đã trả lời
            cot = (theo.get("lai_cot") or {}).get(ma)          # chỉ vài cột được chọn lại đơn vị: các cột khác của shop giữ như câu đã trả lời
            muc = co or (dict.fromkeys(tien_1, 1) if lan not in (None, 1) and not ghi else {})
            if cot is not None:
                muc = co | {x: 1 for x in tien_1 if x in cot.get(i, ()) and x not in co}
            if lan is not None:          # đơn vị máy tự áp theo điều đã nhớ của cả cột: shop này nay theo đơn vị vừa chọn lại
                muc = {x: m["chon"] for x in chu if (m := nho.get((j, "CH14", x))) and type(m["chon"]) is int and (cot is None or x in cot.get(i, ()))} | muc
            for khoa, n in muc.items():
                if ma in go.get(khoa, {}):
                    continue
                n = lan if lan and (cot is None or khoa in cot.get(i, ())) else (theo["giu"].get((i, khoa)) or {}).get(ma, n)          # câu vừa trả lời là của shop khác, shop này theo điều đã nhớ
                k, m = _muc_shop(j, "CH14", khoa, ma, n, dv_chu=chu.get(khoa))
                nho[k] = m
                if n != 1:          # tệp sau phải hỏi đơn vị thì câu đã nhớ mới dùng tới
                    nho[j, "CH14", khoa] = nho.get((j, "CH14", khoa), {"phan": j, "ma": "CH14", "khoa": khoa, "lua": [1, n], "ly": "mot_don_nho", "dv_chu": None}) | {"chon": n}
        for (x, khoa), ds in theo["giu"].items():
            for ma, n in ds.items() if x == i else ():
                k, m = _muc_shop(j, "CH14", khoa, ma, n, dv_chu=chu.get(khoa))
                nho.setdefault(k, m)
        for khoa, c in chu.items():          # tệp ghi "nghìn" mà các shop khác nhau: nhớ riêng từng shop, bỏ câu trả lời chung của cột để tệp sau không tự nhân cho mọi shop
            cu = {k: m for k, m in nho.items() if k[:2] == (j, "CH14") and m["ly"] == "shop" and k[2].rpartition("@")[0] == khoa}
            for k in [k for k, m in cu.items() if (m["dv_chu"] or "") != c]:
                del nho[k], cu[k]
            if c and cu and (m := nho.pop((j, "CH14", khoa), None)):
                for ma in theo["shop"].get(i, ()):
                    k, y = _muc_shop(j, "CH14", khoa, ma, m["chon"], dv_chu=c)
                    nho.setdefault(k, y)
    for m in nho.values():
        if m["ly"] == "shop" and m["phan"] and m["khoa"].rpartition("@")[2] in theo["cho_ct"]:
            m["cho_ct"] = True             # số còn chờ khai công ty: shop chưa có trong sổ vẫn dùng điều đã nhớ
    for ma, (chon, lua) in theo["khai"].items():
        k, m = _muc_shop(0, "CH3", ":", ma, chon, lua)
        nho[k] = m


def _lay_shop(nho: list[dict], phan: dict[int, int]) -> dict:
    """Ngược lại → {"nho:CH3:<phần>", "nho:CH14:<phần>:<khóa>": {shop: {mã shop: câu trả lời}}, "nho:CH3::<mã shop>:<loại tiền tệp ghi>": {chon, lua}}, `phan` như `_lay_ky`."""
    ra: dict = {}
    for m in nho:
        if m["ly"] != "shop" or m["phan"] and m["phan"] not in phan:
            continue
        khoa, _, ma = m["khoa"].rpartition("@")
        if not m["phan"]:
            ra[f"nho:CH3::{ma}"] = {"chon": m["chon"], "lua": m["lua"]}
        else:
            x = ra.setdefault(f"nho:{m['ma']}:{phan[m['phan']]}" + (f":{khoa}" if khoa else ""), {"chon": "nho", "shop": {}, "cho_ct": [], "dv_chu": m["dv_chu"]})
            x["shop"][ma] = m["chon"]
            x["cho_ct"] += [ma] if m.get("cho_ct") else []
    return ra


def _lay_qc(nho: list[dict], trang: dict[int, str]) -> dict:
    """Ngược lại: `trang` = {số thứ tự phần lúc nhớ: tên trang tính của tệp này}; thiếu phần nào thì hỏi lại."""
    ra = {}
    for m in nho:
        if m["ma"] == "CH2" and m["phan"] == 0 and all(int(c.partition(":")[0]) in trang for c in m["lua"]):
            cot = lambda c: f"{trang[int(c.partition(':')[0])]}!{c.partition(':')[2]}"
            ra[f"nho:CH2::{m['khoa']}"] = {"chon": f"cot:{cot(m['chon'][4:])}" if m["chon"].startswith("cot:") else m["chon"], "cot": [cot(c) for c in m["lua"]]}
    return ra


# ------------------------------------------------------------------ lập bản ghi
def _dau(kq: dict, phan: list[int], cum: dict) -> dict:
    ra = {str(j): json.loads(_json(kq["dau"].get(str(i)) or {"cot": {}, "tien": []})) for j, i in enumerate(phan, 1)}
    for j, g in cum.items():          # các nhóm ngày là một: lấy ở nhóm đầu tiên có điều đó; đơn vị thì nhóm phải nhân đứng trước
        cot: dict = {}
        for c, x in sorted(ra[str(j)]["cot"].items(), key=lambda y: (g.nhom(y[0]) or 0, len(y[0]), y[0])):
            y = cot.setdefault(g.dau_nhom(c), {})
            for f, v in x.items():
                if y.get(f) is None or f == "dv" and y[f][0] == 1:
                    y[f] = v
        ra[str(j)]["cot"] = cot
    return ra


def _tieu_de(mau: dict, dau: dict) -> list:
    """Dấu hiệu a, b: [[tên trang, tiêu đề, {cột: kiểu ô}]]."""
    return [[neo._mau(k["sheet"]), k["tieu_de"], {c: x["kieu"] for c, x in sorted(dau[str(j)]["cot"].items()) if "kieu" in x}] for j, k in enumerate(mau["khoi"], 1)]


def _chu_la(bang: dict, kq: dict, vung_bo: list, trang: dict | None = None) -> set[str]:
    trang = trang or neo.cac_trang(bang)
    return {neo.bam(s) for t, r, c in kq["chu_ngoai"] if (s := neo._bo_tien(trang[t].o[r][c][0]))} | {b["chu"] for b in vung_bo if "chu" in b}


def _ngoai(kq: dict) -> set[str]:
    return {neo._mau(q["trang"]) for q in kq["cau"] if q["ma"] == "CH7" and q.get("ly") == "ngoai"}


def _gop_dau(moi: dict, cu: dict) -> dict:
    """Tệp lần này không cho biết (cột trống, cột không có số lẻ) thì giữ điều đã biết."""
    for j, k in moi.items():
        for c, x in k["cot"].items():
            for f, y in (cu.get(j, {}).get("cot", {}).get(c) or {}).items():
                if x.get(f) is None:
                    x[f] = y
        for c, x in cu.get(j, {}).get("cot", {}).items():
            k["cot"].setdefault(c, x)
    return moi


def lap(bang: dict, ct: dict, bi_danh: dict | None, tra_loi: dict | None, shop, da_xem: dict | None = None, phai_hoi: dict | None = None,
        cu: dict | None = None, ky_mau: dict | None = None, theo_shop: dict | None = None) -> dict:
    """Bản ghi B04 của tệp vừa được người nạp xác nhận → {tieu_de, anhxa}. `tra_loi` = mọi câu đã trả lời; `cu` = bản ghi đã dùng để tách tệp này
    (từ `lay`), khi đó `ct` là cách tách `tim` đưa ra; `theo_shop` xem `_nho_shop`. Bố cục không dùng lại được vẫn có bản ghi, `dung_lai` = false kèm lý do."""
    tra_loi, phan = tra_loi or {}, _phan(ct)
    if cu:
        mau, lai, ly = cu["anhxa"]["mau"], ct, ""
    else:
        mau, ly = neo.luu(bang, ct, bi_danh, shop, da_xem)
        lai = neo.dung(mau, bang)[0] if mau else None
    if lai is None:
        try:
            td = [[t, x, {}] for _, t, x, _ in neo.tieu_de(bang, ct, bi_danh)]
        except Exception as e:  # noqa: BLE001 - chỉ để tra cứu, không có cũng được
            log.warning("bố cục không lấy được tiêu đề: %s", type(e).__name__)
            td = []
        return {"tieu_de": td, "anhxa": {"dung_lai": False, "ly_do": ly}}

    def doi(d: dict) -> dict:       # số thứ tự phần: bản lưu bỏ các phần "bo_qua"
        ra = {}
        for i, x in d.items():
            ma, _, con = i.partition(":")
            for j, (cu_i, k) in enumerate(zip(phan, lai["khoi"]), 1):
                dau = f"{ma}:{k['sheet']}:{cu_i}"
                if i == dau or i.startswith(dau + ":"):
                    i = f"{ma}:{k['sheet']}:{j}{i[len(dau):]}"
                    break
            ra[i] = x
        return ra
    cum = _cum(mau, lai)
    tra_het, phai = doi(tra_loi), doi(phai_hoi or {})
    dv: dict = {}
    ngay: dict = defaultdict(dict)          # {(phần, cột của nhóm mẫu): {cột ngày: (câu đơn vị, câu trả lời)}}
    ai = set(doi({i: {} for i in (theo_shop or {}).get("ai", ())}))
    tra, nho, ngoai = {}, {(m["phan"], m["ma"], m["khoa"]): m for m in (cu["anhxa"]["nho"] if cu else ())}, set(cu["anhxa"]["ngoai"] if cu else ())
    while True:
        kq = apcach.ap(bang, lai, None, tra, shop, None, phai)
        ngoai |= _ngoai(kq)
        moi = [q for q in kq["cau"] if q["id"] in tra_het and q["id"] not in tra]
        if not moi:
            break
        for q in moi:
            chon = tra_het[q["id"]].get("chon")
            tra[q["id"]] = tra_het[q["id"]]
            if (x := _tach_ma(q)) and x[0] in cum:
                nhom, g = cum[x[0]].nhom(x[1]), cum[x[0]]
                if q["ma"] == "CH14" and nhom is not None:          # mỗi ngày 01 câu: gộp sau khi có đủ
                    ngay[x[0], g.dau_nhom(x[1])][x[1]] = q, chon
                    continue
                try:
                    q = _gon_cau(q, g)
                    chon = g.gon_chu(chon) if q["ma"] == "CH2" else chon
                except neo._KhongLuu:          # câu ghép nhiều cột của riêng tệp này: không nhớ
                    continue
            if q["ma"] == "CH14" and chon != "de_cho" and (x := _tach_ma(q)) and not _tu_ap(_muc(q, *x, chon)) and q.get("id_tep", q["id"]) not in ai:
                dv[x] = chon
            if _nho_duoc(q, chon) and not (q.get("id_tep", q["id"]) in ai and not _tu_ap(_muc(q, *_tach_ma(q), chon))):
                i, khoa = _tach_ma(q)
                nho[i, q["ma"], khoa] = _muc(q, i, khoa, chon)
            elif x := _tach_ma(q):
                nho.pop((x[0], q["ma"], x[1]), None)
    gop = _GopNgay(kq, cum)
    for (j, khoa), ds in ngay.items():
        nho.pop((j, "CH14", khoa), None)
        co = {c: y for c, (_, y) in ds.items() if y != "de_cho"}
        q, _ = next(iter(ds.values()))
        for c, n in gop.gop(j, co).items():
            if _tu_ap(_muc(q, j, khoa, n)):
                nho[j, "CH14", c] = _muc(q, j, c, n)
            elif not any(q["id"] in ai for q, _ in ds.values()):
                dv[j, c] = n
    if theo_shop and cum:
        so = {i: j for j, i in enumerate(phan, 1)}

        def moi_shop(i, ds: dict) -> dict:          # {cột: {mã shop: đơn vị}}
            ra: dict = defaultdict(dict)
            for ma in {ma for y in ds.values() for ma in y}:
                for c, n in gop.gop(so.get(i), {c: y[ma] for c, y in ds.items() if ma in y}).items():
                    ra[c][ma] = n
            return dict(ra)
        giu = {i: moi_shop(i, {c: y for (a, c), y in theo_shop["giu"].items() if a == i}) for i in {i for i, _ in theo_shop["giu"]}}
        theo_shop = theo_shop | {"don_vi": {i: moi_shop(i, y) for i, y in (theo_shop.get("don_vi") or {}).items()}, "giu": {(i, c): y for i, z in giu.items() for c, y in z.items()},
                                 "lai_cot": {ma: {i: [c for c, n in gop.gop(so.get(i), dict.fromkeys(y, 1000)).items() if n != 1] for i, y in x.items()} for ma, x in (theo_shop.get("lai_cot") or {}).items()}}
    qc: dict = {}
    _nho_qc(kq, tra_loi, qc)
    nho = {k: m for k, m in nho.items() if k[:2] != (0, "CH2") or k[2] not in {i[5:] for i in tra_loi if i.startswith("CH2::quangcao")}} | {(0, "CH2", m["khoa"]): m for x in qc.values() if (m := _doi_qc(x, cum, "gon_chu"))}
    _nho_ky(tra_loi, nho, phan, ky_mau or {})
    dau = _gop_dau(_dau(kq, list(range(1, len(lai["khoi"]) + 1)), cum), cu["anhxa"]["dau_hieu"] if cu else {})
    if theo_shop:
        _nho_shop(nho, phan, tra_loi, dv, dau, theo_shop)
        for m in [m for m in nho.values() if m["ly"] == "shop" and m["phan"]]:          # bảng tiêu đề giống hệt ở cùng trang: tệp sau đổi chỗ 02 bảng thì shop vẫn có điều đã nhớ
            k = mau["khoi"][m["phan"] - 1]
            for j, y in enumerate(mau["khoi"], 1):
                if j != m["phan"] and y["sheet"] == k["sheet"] and neo.cung(y["tieu_de"], k["tieu_de"]):
                    nho.setdefault((j, m["ma"], m["khoa"]), m | {"phan": j})
    for (j, c), n in gop.hoi.items():          # vài ngày phải nhân, vài ngày không: tệp sau hỏi
        nho = {k: m for k, m in nho.items() if k[:2] != (j, "CH14") or k[2].partition("@")[0] != c}
        nho[j, "CH14", c] = {"phan": j, "ma": "CH14", "khoa": c, "chon": n, "lua": [1, n], "ly": "mot_don_nho", "dv_chu": None}
    chu = _chu_la(bang, kq, mau["vung_bo"]) | set(cu["anhxa"]["chu_la"] if cu else ())
    if len(chu) > CHU_LA_TOIDA:
        return {"tieu_de": _tieu_de(mau, dau), "anhxa": {"dung_lai": False, "ly_do": "nhieu_chu"}}
    return {"tieu_de": _tieu_de(mau, dau),
            "anhxa": {"dung_lai": True, "mau": mau, "nho": sorted(nho.values(), key=_json), "dau_hieu": dau, "chu_la": sorted(chu), "ngoai": sorted(ngoai)}}


def them_ten(ban: dict, thumuc) -> None:
    """Tên chỉ số lấy từ bố cục đã xác nhận (`_nghia_cu`) mà tệp này không có dòng nào: điều đã nhớ về tên đó đi theo, để tệp sau dùng lại tên cũ thì không hỏi lại
    (QĐ931). Sửa thẳng trên `ban` của `lap`."""
    ax = ban["anhxa"]
    for j, k in enumerate(ax["mau"]["khoi"], 1) if ax["dung_lai"] else ():
        dau = ax["dau_hieu"][str(j)]["cot"]
        for ten in {f"nhãn {q['nhan']}" for q in (k["ct"].get("truong_theo_nhan") or {}).get("nhan") or ()} - {*dau}:
            for _, _, cu in _doc(thumuc):
                i = next((i for i, y in enumerate(cu["mau"]["khoi"], 1) if y["ct"]["khuon_dich"] == k["ct"]["khuon_dich"] and neo.cung(y["tieu_de"], k["tieu_de"])
                          and ten in cu["dau_hieu"].get(str(i), {}).get("cot", {})), None)
                if i:
                    dau[ten] = cu["dau_hieu"][str(i)]["cot"][ten]
                    ax["nho"] += [m | {"phan": j} for m in cu["nho"] if m["phan"] == i and (m["khoa"] == ten or m["khoa"].startswith(f"{ten}@"))]
                    break
    if ax["dung_lai"]:
        ax["nho"].sort(key=_json)


# ------------------------------------------------------------------ tìm bố cục cho tệp mới
def _dung_ban(d) -> bool:
    """Bản ghi đúng khuôn của bản phần mềm này; hỏng, có khóa lạ, kiểu khác thì không dùng."""
    return isinstance(d, dict) and set(d) == _KHOA_ANHXA and d["dung_lai"] is True and isinstance(d["mau"], dict) and d["mau"].get("ban") == neo.BAN


def _khac(cu: dict, moi: dict, ct: dict, nho: list[dict], cum: dict) -> tuple[int, dict, bool]:
    """So dấu hiệu b, c, d, e → (số chỗ khác, câu phải hỏi lại, kiểu ô có khác không)."""
    n, phai = 0, {}
    nho_ma = defaultdict(set)          # đơn vị đã nhớ của từng shop: có shop phải nhân thì câu đơn vị phải hiện, dù câu trả lời mới nhất là của shop khác
    for m in nho:
        if m["ma"] == "CH14" and m["ly"] == "shop":
            nho_ma[str(m["phan"]), m["khoa"].rpartition("@")[0]].add(m["chon"])
    nho_dv = {(str(m["phan"]), m["khoa"]): m for m in nho if m["ma"] == "CH14" and m["ly"] != "shop"}
    for j, k in cu.items():
        t = ct["khoi"][int(j) - 1]["sheet"]
        cua = cum[int(j)].moi_nhom if int(j) in cum else lambda c: [c]
        if k["tien"] and moi[j]["tien"] and k["tien"] != moi[j]["tien"]:
            n += 1
            if len(k["tien"]) == len(moi[j]["tien"]) == 1 and not {"", "?"} & {*k["tien"], *moi[j]["tien"]}:          # chỉ để câu loại tiền nêu tệp trước ghi gì (QĐ1036)
                phai[f"CH3:{t}:{j}"] = [*k["tien"], *moi[j]["tien"]]
        for c, x in k["cot"].items():
            y = moi[j]["cot"].get(c) or {}
            if x.get("kieu") and y.get("kieu") and x["kieu"] != y["kieu"]:
                return 0, {}, True
            if x.get("so") and y.get("so") and x["so"] != y["so"]:
                n, phai = n + 1, phai | {f"CH4:{t}:{j}:{z}": [_THAP_PHAN[y["so"]]] for z in cua(c)}
            if x.get("ngay") and y.get("ngay") and x["ngay"] != y["ngay"]:
                n, phai = n + 1, phai | {f"CH5:{t}:{j}:{z}:dao": [y["ngay"]] for z in cua(c)}
            if "dv" not in x or "dv" not in y:
                continue
            m, lua = nho_dv.get((j, c)), None
            n += x["dv"] != y["dv"]
            if y["dv"][0] != 1:            # tệp có ghi đơn vị: máy tự hỏi khi khác lần trước
                continue
            if m and not _tu_ap(m) and m["chon"] != 1:      # lần trước không ghi đơn vị mà phải nhân
                lua = m["lua"]
            elif max(nho_ma[j, c], default=1) != 1:
                lua = [1, max(nho_ma[j, c])]
            elif x["dv"][0] != 1 and not (m and m["chon"] == 1):    # tệp trước có ghi "nghìn", "triệu", tệp này không
                lua = [1, x["dv"][0]]
            phai |= {f"CH14:{t}:{j}:{z}": lua for z in cua(c)} if lua else {}
        if (m := nho_dv.get((j, "aov"))) and m["chon"] != 1:
            n, phai[f"CH14:{t}:{j}:aov"] = n + 1, m["lua"]
    return n, phai, False


def _co_bang_moi(trang: dict, k: dict) -> bool:
    """Trong các hàng số liệu của phần `k` có hàng tiêu đề của bảng khác: từ 02 ô, mọi ô là chữ, có ô nằm ở cột số. Bản lưu không có bảng đó, phải đọc lại cả tệp (KT-0129-178)."""
    t, (c1, c2) = trang[k["sheet"]], neo._cot_khoi(k)
    so = {cachtach._so_cot(q["cot"]) for q in k.get("cot") or () if q["kieu"] in ("tien", "so")}
    for r in t.trong_khoang(k["hang_dau"], k.get("hang_cuoi") or t.hang[-1]) if so else ():
        o = {c: x for c, x in t.o[r].items() if c1 <= c <= c2}
        if len(o) > 1 and so & {*o} and all(x[1] == "chu" and not apcach.la_so(x) and not apcach._co_ngay(x) for x in o.values()):
            return True
    return False


def _shop_ban_khac(ds: list, n: int) -> list[dict]:
    """Loại tiền đã trả lời cho các shop mà bố cục thứ `n` chưa có, ở các bố cục khác cùng tiêu đề, mới nhất trước: điều nhớ là của shop, không mất khi tệp sau khớp
    với bố cục khác (KT-0129-173)."""
    ax = ds[n][2]
    chu, ra = {}, {(m["phan"], m["ma"], m["khoa"]): None for m in ax["nho"] if m["ly"] == "shop"}
    cot = lambda j, m: (j, m["ma"], m["khoa"].rpartition("@")[0])
    for m in ax["nho"]:
        if m["ly"] == "shop":
            chu.setdefault(cot(m["phan"], m), m["dv_chu"])
    for _, _, cu in (x for i, x in enumerate(ds) if i != n):
        for j, k in enumerate(ax["mau"]["khoi"], 1):
            co = [i for i, y in enumerate(cu["mau"]["khoi"], 1) if y["ct"]["khuon_dich"] == k["ct"]["khuon_dich"] and ("ngang" in y) == ("ngang" in k) and neo.cung(y["tieu_de"], k["tieu_de"])]
            i = min(co, key=lambda i: (cu["mau"]["khoi"][i - 1]["sheet"] != k["sheet"], i != j), default=None)
            for m in cu["nho"] if i else ():
                if m["ly"] == "shop" and m["ma"] == "CH3" and m["phan"] == i and chu.setdefault(cot(j, m), m["dv_chu"]) == m["dv_chu"]:
                    ra.setdefault((j, m["ma"], m["khoa"]), m | {"phan": j})
    return [m for m in ra.values() if m]


def _thu(bang: dict, trang: dict, td: list, ax: dict, shop) -> dict | None:
    ct, _ = neo.dung(ax["mau"], bang, trang)
    if ct is None or any(_co_bang_moi(trang, k) for k in ct["khoi"]):
        return None
    cum = _cum(ax["mau"], ct)
    nho = _mo_nho(ax["nho"], cum)
    kq, tra = _ap_nho(bang, ct, None, nho, shop)
    moi = _dau(kq, list(range(1, len(ct["khoi"]) + 1)), cum)
    if _ngoai(kq) - set(ax["ngoai"]) or _chu_la(bang, kq, [], trang) - set(ax["chu_la"]):
        return None
    n, phai, khac_kieu = _khac(ax["dau_hieu"], moi, ct, ax["nho"], cum)
    if khac_kieu:
        return None
    tra = _hien(tra) | _lay_qc(nho, {j: k["sheet"] for j, k in enumerate(ct["khoi"], 1)}) | _lay_ky(nho, {j: j for j in range(1, len(ct["khoi"]) + 1)}) | _lay_shop(nho, {j: j for j in range(1, len(ct["khoi"]) + 1)})
    return {"ct": ct, "tra_loi": tra, "phai_hoi": phai, "khac": n}


def _doc(thumuc) -> list[tuple[str, dict, dict]]:
    """Bố cục đang dùng, mới nhất trước."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        ds = cn.execute("SELECT id, bo_tieude_json, anhxa_json FROM khuon WHERE trangthai = 'daduyet' ORDER BY duyet_luc DESC, rowid DESC").fetchall()
    finally:
        cn.close()
    ra = []
    for i, td, ax in ds:
        try:
            td, ax = json.loads(td or ""), json.loads(ax or "")
        except (ValueError, RecursionError):
            continue
        if _dung_ban(ax) and isinstance(td, list):
            ra.append((i, td, ax))
    return ra


def co(thumuc) -> bool:
    return bool(_doc(thumuc))


def tim(bang: dict, shop, thumuc) -> dict | None:
    """Bố cục đã xác nhận khớp với tệp (`bang` đọc đủ mọi hàng, `moi_hang=True`) → {khuon_id, ct, tra_loi: câu đã nhớ, phai_hoi: câu hỏi lại vì có
    chỗ đổi, khac: số chỗ đổi}. None = AI phải đọc. Nhiều bố cục cùng tiêu đề thì lấy bố cục ít chỗ khác nhất, rồi mới nhất."""
    tot, trang, da, ds, thu = None, None, 0, _doc(thumuc), 0
    for n, (i, td, ax) in enumerate(ds):
        trang = trang or neo.cac_trang(bang)
        try:
            x = _thu(bang, trang, td, ax, shop)
        except Exception as e:  # noqa: BLE001 - dòng B04 hỏng: coi như chưa nhớ
            log.warning("bố cục %s không dùng được: %s", i, type(e).__name__)
            continue
        if x and (tot is None or x["khac"] < tot["khac"]):
            tot, thu = {"khuon_id": i, **x}, n
        da += x is not None
        if tot and not tot["khac"] or da >= THU_TOIDA:
            break
    if tot and (nho := _shop_ban_khac(ds, thu)):
        i, td, ax = ds[thu]
        tot |= _thu(bang, trang, td, ax | {"nho": [*ax["nho"], *nho]}, shop) or {}
    return tot


def _don_vi_cu(ax: dict, j: int) -> dict:
    """Đơn vị khác 1 của phần `j` ở bố cục đã xác nhận, do tệp ghi hay do người nạp trả lời → {khóa câu CH14: các lựa chọn}."""
    nho = {m["khoa"]: m for m in ax["nho"] if m["phan"] == j and m["ma"] == "CH14" and m["ly"] != "shop"}
    ra = {c: [1, x["dv"][0]] for c, x in ax["dau_hieu"].get(str(j), {}).get("cot", {}).items() if (x.get("dv") or [1])[0] != 1 and not (c in nho and nho[c]["chon"] == 1)}
    return ra | {c: m["lua"] for c, m in nho.items() if m["chon"] != 1 and not _tu_ap(m)}


def _nghia_cu(ax: dict, j: int, k: dict) -> None:
    """Phần `k` AI vừa đọc lại có tiêu đề đúng như phần `j` của bố cục đã xác nhận: mỗi cột giữ nghĩa đã xác nhận, cột lần trước không dùng thì vẫn không dùng
    (màn nêu ở "Cột không dùng"). Sửa thẳng trên `k`."""
    cu = ax["mau"]["khoi"][j - 1]["ct"]
    chon = {m["khoa"]: m["chon"] for m in ax["nho"] if m["phan"] == j and m["ma"] == "CH2"}
    for ds, ds_cu, vi_tri in ((k.get("cot"), cu.get("cot"), "cot"), ((k.get("nhom_lap") or {}).get("cot"), (cu.get("nhom_lap") or {}).get("cot"), "lech")):
        nghia = {q.get(vi_tri): (q["truong"], q["kieu"]) for q in ds_cu or ()}
        for q in ds or ():
            f, kieu = nghia.get(q.get(vi_tri), ("khong_dung", "so"))
            if vi_tri == "cot" and (moi := chon.get(q["cot"])):
                f, kieu = moi, "tien" if moi in apcach.TIEN else "so"
            if f != q["truong"]:
                q |= {"truong": f, "kieu": kieu}
                for x in ("kieu_ngay",) if kieu != "ngay" else ():
                    q.pop(x, None)
    if (nhan := k.get("truong_theo_nhan")) and (cu_n := cu.get("truong_theo_nhan")):          # tên chỉ số ghi theo hàng: tên đã xác nhận giữ nghĩa cũ, tên mới theo AI vừa đọc
        ten = {apcach.bo_dau(q["nhan"]) for q in cu_n["nhan"]}
        nhan["nhan"] = [q for q in nhan["nhan"] if apcach.bo_dau(q["nhan"]) not in ten] + [{x: y for x, y in q.items() if x != "he_so_o"} for q in cu_n["nhan"]]


def _don_vi_shop(ax: dict, j: int) -> dict:
    """Đơn vị khác 1 nhớ theo từng shop ở phần `j` → {khóa câu CH14: các lựa chọn}."""
    ra: dict = {}
    for m in ax["nho"]:
        if m["ly"] == "shop" and m["ma"] == "CH14" and m["phan"] == j and m["chon"] in (1000, 1_000_000):
            c = m["khoa"].rpartition("@")[0]
            ra[c] = [1, 1000, 1_000_000] if c == "aov" else [1, max(m["chon"], ra.get(c, [1])[-1])]
    return ra


def _don_vi_cung_ten(ds: list, k: dict, td: list, g: neo.Ngang | None) -> dict:
    """Phần không khớp bố cục nào (tệp thêm, bớt cột): cột tiền cùng tên ở bố cục mới nhất từng phải nhân đơn vị thì tệp này phải hỏi, không tự áp → {khóa câu
    CH14: các lựa chọn}."""
    def ten(td, c):
        return next((x.split(neo._THU)[0].split("\x1e")[0] for _, o in reversed(td) if (x := o.get(c))), None)
    tien = lambda k: [q["cot"] for q in k.get("cot") or () if q["kieu"] == "tien"]
    phai = {}
    for c in tien(k):
        c0 = g.gon_chu(c) if g else c
        for _, _, ax in ds if ten(td, c0) else ():
            co = [(j, x) for j, y in enumerate(ax["mau"]["khoi"], 1) if y["ct"]["khuon_dich"] == k["khuon_dich"] for x in tien(y["ct"]) if ten(y["tieu_de"], x) == ten(td, c0)]
            for j, x in co:
                dv = _don_vi_shop(ax, j) | _don_vi_cu(ax, j)
                phai |= {c: dv[x]} if x in dv else {"aov": dv["aov"]} if "aov" in dv else {}
            if co:
                break
    return phai


def nho_lai(bang: dict, ct: dict, bi_danh: dict | None, shop, da_xem: dict | None, thumuc) -> tuple[dict, dict]:
    """AI vừa đọc lại cả tệp: phần nào có tiêu đề đúng như 01 bố cục đã xác nhận thì không hỏi lại câu đã trả lời → ({id câu: câu trả lời}, {id câu: lựa
    chọn} các câu đơn vị vẫn phải hiện khi tệp này không ghi đơn vị, để không lặng lẽ ghi số chưa nhân)."""
    ds = _doc(thumuc)
    if not ds:
        return {}, {}
    nho, trang, so, phai, da_khop = [], [{} for _ in ds], [{} for _ in ds], {}, set()
    them, ten = [[] for _ in ds], {k["sheet"] for k in ct["khoi"]}

    def khop(n: int, i: int, td) -> int | None:
        """Phần của bố cục thứ `n` có tiêu đề đúng như phần `i`. Nhiều trang tính tiêu đề giống hệt nhau: trang cùng tên trước, rồi phần chưa ghép với trang nào."""
        k, cu = ct["khoi"][i - 1], ds[n][2]["mau"]["khoi"]
        co = [j for j, y in enumerate(cu, 1) if neo.cung(y["tieu_de"], td) and y["ct"]["khuon_dich"] == k["khuon_dich"]]
        return min(co, key=lambda j: (cu[j - 1]["sheet"] != k["sheet"], j in so[n], cu[j - 1]["sheet"] in ten), default=None)
    cum: dict = {}          # {phần của tệp này: cụm cột ngày}
    mo = lambda ax, j, i: _doi_ax(ax, j, cum.get(i))
    try:
        for i, _, td, g in neo.tieu_de(bang, ct, bi_danh):
            cum[i] = g
            for n, (_, _, ax) in enumerate(ds):
                j = khop(n, i, json.loads(_json(td)))
                if j:
                    trang[n].setdefault(j, ct["khoi"][i - 1]["sheet"])
                    if so[n].setdefault(j, i) != i:          # tệp này nhiều trang hơn lần nhớ: trang thêm cũng theo điều đã nhớ
                        them[n].append({j: i})
                    if i not in da_khop:          # bố cục mới nhất thắng
                        da_khop.add(i)
                        _nghia_cu(mo(ax, j, i), j, ct["khoi"][i - 1])
                if j and (co := [m | {"phan": i} for m in mo(ax, j, i)["nho"] if m["phan"] == j]):
                    nho += co
                    break
            if i not in da_khop:
                phai |= {f"CH14:{ct['khoi'][i - 1]['sheet']}:{i}:{c}": x for c, x in _don_vi_cung_ten(ds, ct["khoi"][i - 1], json.loads(_json(td)), g).items()}
        mo_het = lambda ax, t: _mo_nho(ax["nho"], {j: g for j, i in t.items() if "ngang" in ax["mau"]["khoi"][j - 1] and (g := cum.get(i))})
        qc = next((x for (_, _, ax), t, a in zip(ds, trang, so) if (x := _lay_qc(mo_het(ax, a), t))), {})
        ky = next((x for (_, _, ax), t in zip(ds, so) if t and (x := _lay_ky(ax["nho"], t))), {})
        tien = {}
        cac = [(ax, t) for (_, _, ax), a, b in zip(reversed(ds), reversed(so), reversed(them)) for t in (a, *b)]
        for ax, t in cac:       # bố cục mới nhất thắng
            for i, y in _lay_shop(mo_het(ax, t), t).items() if t else ():
                tien[i] = y | ({"shop": (z.get("shop", {}) if (z := tien.get(i) or {}).get("dv_chu") == y["dv_chu"] else {}) | y["shop"]} if "shop" in y else {})
        for ax, t in cac:
            for j, i in t.items():
                dau = f"CH14:{ct['khoi'][i - 1]['sheet']}:{i}:"
                phai = {k: v for k, v in phai.items() if not k.startswith(dau)} | {dau + c: v for c, v in _don_vi_cu(mo(ax, j, i), j).items()}
        for i, y in tien.items():        # đơn vị nhớ theo từng shop, có thể ở bố cục cũ hơn
            if i.startswith("nho:CH14:") and (n := max((v for v in y["shop"].values() if isinstance(v, int)), default=1)) != 1:
                p, _, khoa = i[9:].partition(":")
                phai.setdefault(f"CH14:{ct['khoi'][int(p) - 1]['sheet']}:{p}:{khoa}", [1, 1000, 1_000_000] if khoa == "aov" else [1, n])
        tra = _ap_nho(bang, ct, bi_danh, nho, shop, da_xem, phai)[1] if nho else {}
        for i in [i for i, y in tien.items() if i.startswith("nho:CH14:") and y.get("dv_chu")]:          # các shop khác nhau: theo từng shop, không theo câu trả lời chung
            p, _, khoa = i[9:].partition(":")
            tra.pop(f"CH14:{ct['khoi'][int(p) - 1]['sheet']}:{p}:{khoa}", None)
        return _hien(tra) | qc | ky | tien, phai
    except Exception as e:  # noqa: BLE001 - không nhớ được thì hỏi lại
        log.warning("không áp lại được câu đã nhớ: %s", type(e).__name__)
        return {}, {}


# ------------------------------------------------------------------ đọc, ghi B04
def lay(khuon_id: str, thumuc) -> dict | None:
    """Bản ghi theo mã, kể cả bố cục đã tắt: lô cũ vẫn đọc lại được. Hỏng hoặc không dùng lại được → None."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT bo_tieude_json, anhxa_json, trangthai FROM khuon WHERE id = ?", (khuon_id,)).fetchone()
    finally:
        cn.close()
    try:
        td, ax = (json.loads(x or "") for x in r[:2]) if r else (None, None)
    except (ValueError, RecursionError):
        return None
    return {"tieu_de": td, "anhxa": ax, "dang_dung": r[2] == "daduyet"} if _dung_ban(ax) else None


def _bam_tieu_de(ban: dict) -> str:
    return neo.bam(_json(ban["tieu_de"]))


def giong(ban: dict, thumuc) -> str | None:
    """Bố cục đang dùng y hệt `ban` → mã; để không thêm dòng trùng."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT id FROM khuon WHERE mabam_tieude = ? AND anhxa_json = ? AND trangthai = 'daduyet' ORDER BY rowid DESC LIMIT 1",
                       (_bam_tieu_de(ban), _json(ban["anhxa"]))).fetchone()
    finally:
        cn.close()
    return r[0] if r else None


def luu(ban: dict, khuon_id: str, loai: str | None, nguon: str | None, nguoi: str | None, thumuc) -> None:
    """Thêm 01 dòng B04 đang dùng, chạy sau khi số đã vào Kho sạch. Mã đã có thì thôi. `ma` mới cho mỗi bố cục: mở phiên bản mới của mã cũ sẽ đóng
    bố cục cũ."""
    from maychu.dulieu import phienban
    from maychu.hethong import congnap
    dong = {"id": khuon_id, "ma": khuon_id, "loai_dulieu": loai, "nguon": nguon, "bo_tieude_json": _json(ban["tieu_de"]), "mabam_tieude": _bam_tieu_de(ban),
            "cach_tim_dong_tieude": "chu_tieu_de", "anhxa_json": _json(ban["anhxa"]), "trangthai": "daduyet", "nguoi_duyet": nguoi, "duyet_luc": muigio.gio_luu(),
            "hieuluc_tu": str(muigio.hom_nay(thumuc))}
    congnap._giao_dich("Hotho", thumuc, lambda c: c.execute("SELECT 1 FROM khuon WHERE id = ?", (khuon_id,)).fetchone() or phienban.them(c, "khuon", dong))


def bo(khuon_id: str, thumuc) -> bool:
    """Tắt 01 bố cục: tệp sau coi như mới; lô đã dùng bố cục đó vẫn đọc lại được. Đã tắt rồi → False."""
    from maychu.hethong import congnap
    return congnap._giao_dich("Hotho", thumuc, lambda c: c.execute(
        "UPDATE khuon SET trangthai = 'ngung', hieuluc_den = ? WHERE id = ? AND trangthai = 'daduyet'", (muigio.hom_nay(thumuc), khuon_id)).rowcount) == 1
