"""Câu gõ tự do đã nhận: lưu gọn theo khoảng hàng, gộp lại thành việc của từng dòng (0.12.9 TD-c; QĐ915, QĐ917).

01 câu gõ đã nhận = {id, stt, ap: [{dong, viec}], tl, ct}: `dong` = các dòng, dạng `gon`; `viec` = việc phải làm với các dòng đó:
  shop       [mã, tên], hoặc "tren" = như hàng trên
  ngay       "2026-12-05", hoặc "tren"
  lay        True = là số liệu, False = bỏ hàng
  cho        mã câu hỏi: để chờ
  so:<chỉ số> [giá, loại tiền đã gõ, số trong tệp, cột, True nếu gõ không kèm đơn vị và loại tiền, chữ trong ô không đọc được]; None = lấy lại số của tệp; "so:*" = mọi chỉ số
  go:<chỉ số> True = gỡ số gõ trước đó ở chỉ số này: như chưa gõ, không phải "lấy số trong tệp"
  qc         lay_tong_loai | lay_cot_tong
  ky         ngay | tuan_dau | tuan_cuoi | thang
  tien       loại tiền của số trong dòng, đứng trên chữ ghi trong tệp
  he_so      1 | 1000 | 1000000 | 1000000000: đơn vị của mọi cột tiền trong dòng
  he_so:cot:<cột> [đơn vị, cách]: đơn vị của riêng 01 cột, đứng trên `he_so` (QĐ958); `cách` = "rieng" | "bang" | "" như 02 dấu dưới đây; <cột> = chữ cột, hoặc
             "nhãn <tên chỉ số>" ở bảng ghi tên chỉ số theo hàng: đúng khóa của câu đơn vị (CH14)
  he_so:bang True = câu gõ không nêu shop, ngày, hàng: đơn vị của cả bảng, gồm hàng nằm dưới bảng (QĐ958)
  tien:rieng, he_so:rieng   True = câu gõ nêu đúng ngày, đúng hàng: chỉ dùng cho các dòng đó, không nhớ sang tệp sau
`tl`, `ct` = cách đọc cả cột, cả phần: chỉ có ở `SUA`, kèm `dau` = [[thứ tự phần, dấu của phần]] để đọc lại tệp vẫn sửa đúng phần đó.
`tien`, `he_so` cũng chỉ để ở `SUA`: bước chép số phải biết trước khi các câu hỏi hiện ra.

01 dòng có 02 câu cùng nói thì câu gõ sau thắng, riêng từng việc. Bỏ hàng, để chờ chỉ là dấu thêm vào dòng, các việc khác còn nguyên để lấy lại dòng là đủ; trong
01 câu gõ, dấu đó luôn thắng ở đúng dòng, không theo thứ tự gõ."""
from __future__ import annotations

from collections import defaultdict

from maychu.hethong.mohinh import cachtach
from maychu.hethong.mohinh.docchu import chu_cot
from maychu.hethong.mohinh.docgia import bo_dau

DONG = "TD::dong"      # câu trả lời dạng của máy: mọi câu gõ đã nhận {ds, cua}
SUA = "TD:sua"         # câu trả lời dạng của màn: phần câu gõ đổi cách đọc cột, cách đọc phần, không thuộc riêng câu hỏi nào
_CHUNG = {"tien", "he_so", "ky", "cho_so"}      # ý nói chung cách đọc (kể cả khóa phụ sau dấu ":"): không lấy lại dòng đã bỏ, đã để chờ
_COT = "he_so:cot:"


def gon(khoa) -> list:
    """{(trang, hàng, nhóm)} → [[trang, nhóm, [[hàng đầu, hàng cuối], …]]]; chỉ gộp các hàng liền số nhau."""
    ra: dict[tuple, list] = {}
    for t, r, g in sorted(set(khoa), key=lambda x: (x[0], x[2] is not None, x[2] or 0, x[1])):
        ds = ra.setdefault((t, g), [])
        if ds and ds[-1][1] == r - 1:
            ds[-1][1] = r
        else:
            ds.append([r, r])
    return [[t, g, ds] for (t, g), ds in ra.items()]


def mo(ds) -> list[tuple]:
    """Ngược lại `gon`."""
    return [(t, r, g) for t, g, khoang in ds for a, b in khoang for r in range(a, b + 1)]


def gop(ds) -> dict[tuple, dict]:
    """Các câu gõ → {(trang, hàng, nhóm): việc}."""
    ra: dict[tuple, dict] = {}
    for _, bo, m, dong in sorted(((y["stt"], bo_qua(a["viec"]), a["viec"], a["dong"]) for y in ds for a in y["ap"]), key=lambda x: x[:2]):
        for k in mo(dong):
            v = ra.setdefault(k, {})
            if bo or bo_qua(v) and {x.partition(":")[0] for x in m} - _CHUNG:        # câu gõ sau nói rõ dòng đó là gì thì lấy lại dòng
                v.pop("cho", None)
                v.pop("lay", None)
            for x in {"tien", "he_so"} & set(m):
                v.pop(f"{x}:rieng", None)
                v.pop(f"{x}:bang", None)
            for x in [x for x in v if x.startswith(_COT)] if "he_so" in m else ():          # đơn vị gõ sau cho mọi cột tiền
                del v[x]
            for x, gt in m.items():
                if x.startswith("go:"):
                    v.pop(f"so:{x[3:]}", None)
                elif x == "so:*":
                    for f in [f for f in v if f.startswith("so:")]:
                        del v[f]
                    v["tep"] = ["*"]
                elif gt is None:
                    v.pop(x, None)
                    if x.startswith("so:"):
                        v["tep"] = sorted({*v.get("tep", ()), x[3:]})
                else:
                    v[x] = gt
    return {k: v for k, v in ra.items() if v}


# ------------------------------------------------------------------ đơn vị theo cột: 01 luật phạm vi cho mọi chỗ nhân số, hỏi đơn vị, nhớ đơn vị
def viec_don_vi(cot, n: int, cach: str) -> dict:
    """Việc "đơn vị là `n`" cho các cột `cot`; None = mọi cột tiền của dòng."""
    return {"he_so": n} | ({f"he_so:{cach}": True} if cach else {}) if cot is None else {_COT + y: [n, cach] for y in cot}


def ds_don_vi(v: dict | None) -> dict[str, list]:
    """Đơn vị người nạp gõ cho 01 dòng → {khóa cột, hoặc "*" = mọi cột tiền còn lại: [đơn vị, cách]}; để ở `he_so_go` của dòng số liệu."""
    v = v or {}
    chung = {"*": [v["he_so"], "rieng" if v.get("he_so:rieng") else "bang" if v.get("he_so:bang") else ""]} if v.get("he_so") else {}
    return chung | {x[len(_COT):]: gt for x, gt in v.items() if x.startswith(_COT)}


def don_vi(ds: dict | None, khoa: str | None) -> list | None:
    """[đơn vị, cách] người nạp gõ cho cột `khoa` của dòng có `ds` = `ds_don_vi`; chưa nói tới cột đó thì None."""
    return ds and (ds.get(khoa) or ds.get("*")) or None


def khoa_dv(k: dict, d: dict, f: str) -> str | None:
    """Khóa câu đơn vị của số `f` ở dòng `d` thuộc phần `k`: "nhãn <tên>" ở bảng ghi tên chỉ số theo hàng, không thì chữ cột."""
    if x := (k.get("nhan_dv") or {}).get(f):
        return x
    o = d["gt"].get(f)
    return chu_cot(o[2][1]) if o and o[2] else None


def giu_don_vi(tl: dict) -> dict:
    """Đơn vị đã nhớ của riêng từng shop, tra 01 lần cho mọi dòng: {(trang, khóa cột): {(hàng, nhóm): đơn vị}}."""
    ra: dict = {}
    for i, x in tl.items():
        if i.startswith("giu:CH14:") and "ds" in x:
            ra[i] = {tuple(z): n for n, ds in reversed(list(x["ds"])) for z in ds}
    return ra


def don_vi_o(k: dict, d: dict, f: str, tl: dict, san: dict | None = None) -> int:
    """Đơn vị đang dùng cho số `f` của 01 dòng: người nạp gõ cho dòng đó → đơn vị đã nhớ của riêng shop đó → đơn vị của cả cột. `san` = `giu_don_vi(tl)` khi tra nhiều dòng."""
    khoa, f0 = khoa_dv(k, d, f), f.partition("@")[0]
    if khoa and (y := don_vi(d.get("he_so_go"), khoa)):
        return y[0]
    for i, x in (giu_don_vi(tl) if san is None else san).items():
        if khoa and i.startswith(f"giu:CH14:{k['trang']}:") and i.endswith(f":{khoa}") and (d["hang"], d["nhom"]) in x:
            return x[d["hang"], d["nhom"]]
    return next((c.get("he_so") or 1 for c in k.get("cot") or () if c["truong"].partition("@")[0] == f0), 1)


def cot_nhom(k: dict | None, khoa: str, g, moi: bool) -> str | None:
    """Khóa cột ở nhóm cột `g` của bảng ngang: cột nằm trong nhóm khác thì None, hoặc cột cùng vị trí ở nhóm này khi câu nói về `moi` nhóm. Bảng thường: chính cột đó."""
    lap = (k or {}).get("lap")
    if not lap or g is None or khoa.startswith("nhãn "):
        return khoa
    c, (dau, buoc, cuoi) = cachtach._so_cot(khoa), lap
    if not dau <= c < cuoi + buoc:
        return khoa
    y = chu_cot(g + (c - dau) % buoc)
    return y if moi or y == khoa else None


# loại ý → các câu hỏi mà ý đó là câu trả lời. Mọi loại câu dùng chung bảng này: ý gõ ở câu không có tên thì áp như thường, và còn nguyên khi câu đó đổi câu trả lời
VE_SO = frozenset(("CH10", "CH11", "CH12", "CH16"))      # câu hỏi về từng số
CUA_CAU = {"loai": {"CH1"}, "cot": {"CH2"}, "tien": {"CH3"}, "ngay": {"CH5", "CH6"}, "ky": {"CH5"}, "shop": {"CH6", "CH8", "CH9"}, "he_so": {"CH14"},
           "lay": {"CH7", *VE_SO}, "cho": VE_SO, "so": VE_SO, "go": VE_SO, "qc": {"CH2", *VE_SO}}


def bang_cua(khoi: list) -> dict:
    """{số thứ tự phần: số thứ tự bảng}: hàng nằm ngoài bảng (phần có mã chữ) đi cùng bảng ngay trên nó ở cùng trang tính, không có thì bảng đầu của trang."""
    ra = {k["i"]: k["i"] if isinstance(k["i"], int) else bang_tren(khoi, k["trang"], (k["vung"] or [0])[0], k.get("canh")) for k in khoi}
    return {i: b for i, b in ra.items() if b}


def bang_tren(khoi: list, trang: str, hang: int, canh: int | None = None) -> int | None:
    bang = [b for b in khoi if isinstance(b["i"], int) and b["trang"] == trang]
    bang = [b for b in bang if canh is not None and b.get("canh") == canh] or bang          # hàng dưới 01 trong các bảng cạnh nhau
    tren = [b for b in bang if b["vung"] and b["vung"][0] <= hang]
    return (max(tren, key=lambda b: b["vung"][0]) if tren else bang[0])["i"] if bang else None


def la_y_cua(cau: str, y: str, gt=None, cot=()) -> bool:
    """Ý `y` (khóa của việc) có phải câu trả lời của câu `cau` không; số gõ thay chỉ khi ô đó ở 01 trong các cột `cot` câu đang hỏi, nghĩa cột chỉ khi là đúng cột
    câu đang hỏi (`gt` = tên cột)."""
    loai = y.partition(":")[0]
    if loai == "cho_so":
        return y == f"cho_so:{cau}"
    if loai == "cot" and gt:
        cot = {duoi} if (duoi := cau.rpartition(":")[2]) in cot else cot
        return cau.startswith("CH2:") and (not cot or gt in cot)
    if loai in ("shop", "ngay") and cau.startswith("CH6:"):          # câu về ô shop trống, hoặc câu về ô ngày trống
        return cau.endswith(f":{loai}")
    if y.startswith(_COT) and cau.startswith("CH14:"):               # đơn vị của 01 cột chỉ là câu trả lời của câu hỏi đúng cột đó
        khoa = cau.split(":", 3)[3].removeprefix("o:")
        return khoa in (y[len(_COT):], "aov", "lai")
    return cau.partition(":")[0] in CUA_CAU[loai] and not (loai == "so" and cot and gt and gt[3] and gt[3] not in cot)


def _y_rieng(y: dict, ap: list, ct: list, phan: dict, khoi: list) -> dict:
    """Các ý `ap`, `ct` còn lại của câu gõ `y`, không thuộc riêng câu hỏi nào: 01 mục ở `SUA`."""
    p = y.get("phan") or sorted({c["phan"] for c in ct} or {phan[k] for a in ap for k in mo(a["dong"]) if k in phan})
    ds = sorted({c["phan"] for c in ct} | set(p))
    return {"id": y["id"], "stt": y["stt"], "ap": ap, "ct": ct, "cau": None, "dau": [[i, dau_phan(khoi[i - 1])] for i in ds]} | ({"phan": p} if p else {})


def _cho_cot(y: dict, dong: list, phan: dict, khoi: list) -> dict | None:
    """Ý để chờ vài số `y` của 01 câu đã hết hiện, nêu lại theo cột của tệp: nghĩa cột có thể vừa đổi, cột thì không. `khoi` = cách đọc lúc câu còn hiện.
    None khi không rõ số đó ở cột nào."""
    if y["cot"]:
        return y
    cua = {phan.get(z) for z in mo(dong)}
    if len(cua) != 1 or None in cua:
        return None
    ds = khoi[cua.pop() - 1].get("cot") or ()
    cot = [y["cot_go"]] if "cot_go" in y else [[q["cot"] for q in ds if q["truong"] == f] for f in y["so"]]
    return {"ma": y["ma"], "so": [], "cot": sorted(c for c, in cot), "ca": True} if cot and all(len(c) == 1 for c in cot) else None


def giu_so(tra: dict, cau: str, phan: dict, khoi: list, tl: dict | None) -> dict:
    """Câu hỏi `cau` hết hiện vì người nạp bỏ câu gõ khác: số đã gõ, hàng đã bỏ, đã để chờ ở câu trả lời của nó là của hàng, chuyển sang `SUA`. Số do nút lập từ câu gõ vừa bỏ thì đi theo câu đó.
    `khoi` = cách tách gốc; `tl` = câu trả lời dạng của máy lúc câu còn hiện, để biết khi đó số ở cột nào."""
    ra, sua = {i: x for i, x in tra.items() if i != cau}, tra.get(SUA) or {"chon": "tudo", "them": None}
    td = {y["id"]: y for y in sua.get("td") or ()}
    khoa, nay = f"cho_so:{cau}", sua_ct({"khoi": khoi}, tl)["khoi"]
    cho = lambda a: {} if khoa not in a["viec"] else {khoa: c} if (c := _cho_cot(a["viec"][khoa], a["dong"], phan, nay)) else {"cho": cau.partition(":")[0]}
    for y in tra[cau].get("td") or ():
        ap = [a | {"viec": v} for a in y["ap"] if (v := {k: gt for k, gt in a["viec"].items() if k.startswith(("so:", "go:")) or k in ("cho", "lay")} | cho(a))]
        if ap and not y.get("may"):          # 01 câu gõ 01 mục: đã có ý khác ở `SUA` thì gộp vào
            td[y["id"]] = cu | {"ap": [*cu["ap"], *ap], "cau": None} if (cu := td.get(y["id"])) else _y_rieng(y, ap, [], phan, khoi)
    return ra | {SUA: sua | {"td": [*td.values()]}} if td else ra


def doi_y(tra: dict, cau: str, cu: dict | None, phan: dict, khoi: list, cot=()) -> dict:
    """Câu trả lời `cu` của câu hỏi `cau` không còn dùng (bấm Đổi, chọn nút khác, câu bị hỏi lại): chỉ bỏ ý mà câu đó hỏi; ý khác gõ cùng câu chuyển sang `SUA`, bỏ
    riêng ở "Sửa cách hiểu". Hàng mà câu gõ chỉ nói để chờ, bỏ thì đó chính là câu trả lời của hàng: bỏ dấu để câu hỏi hiện lại đủ hàng. `phan` = {dòng: thứ tự phần}; `cot` = các cột câu đang hỏi → các câu trả lời mới."""
    la = lambda k, gt=None: la_y_cua(cau, k, gt, cot)
    la_ct = lambda c: la("loai" if "loai" in c else _COT + c["cot"] if {"he_so", "cot"} <= set(c) else "he_so" if "he_so" in c else "cot" if "cot" in c else "tien", c.get("cot"))
    sua, go, td = tra.get(SUA), {y["id"]: y for y in (cu or {}).get("td") or ()}, []
    da = {y["id"] for y in (sua or {}).get("td") or ()}
    for y in [*((sua or {}).get("td") or ()), *(y for i, y in go.items() if i not in da)]:
        z = go.get(y["id"])
        if z and z.get("may"):          # nút ở câu hỏi lại số đã gõ: cả mục chỉ là câu trả lời của câu này, không có ý nào khác để giữ
            continue
        if not z and y.get("cau") != cau:
            td.append(y)
            continue
        ap, ct = [*y["ap"], *(z["ap"] if z and z is not y else ())], y.get("ct") or []
        ca = bool(z and (z.get("tl") or z.get("nut"))) or any(la_ct(c) for c in ct)          # có câu trả lời cho mọi hàng; không thì chỉ ở các hàng `co`
        co = {r for a in ap if any(la(k, gt) and k != "cho" and not k.startswith("cho_so:") for k, gt in a["viec"].items()) for r in mo(a["dong"])}
        dau, moi = lambda k, gt: k in ("cho", f"cho_so:{cau}") or (k, gt) == ("lay", False), []
        for a in ap:
            con = a["dong"] if ca else gon(co & set(mo(a["dong"])))          # hàng vừa có câu trả lời vừa có dấu bỏ, để chờ: dấu là ý riêng, giữ
            moi += [a | {"dong": d, "viec": v} for d, v in ((a["dong"], {k: gt for k, gt in a["viec"].items() if not dau(k, gt) and not la(k, gt)}),
                                                            (con, {k: gt for k, gt in a["viec"].items() if dau(k, gt) and (k.startswith("cho_so:") or not la(k, gt))})) if d and v]
        ap = moi
        ct = [c for c in ct if not la_ct(c)]
        if not ap and not ct:
            continue
        td.append(_y_rieng(y, ap, ct, phan, khoi))
    ra = {i: x for i, x in tra.items() if i != SUA}
    return ra | {SUA: (sua or {"chon": "tudo", "them": None}) | {"td": td}} if td else ra


_Y = {"chon": "nut", "shop": "shop", "de_cho": "cho", "hang": "lay", "nghia_cot": "cot", "phan_la": "loai", "lay_tong_loai": "qc", "lay_cot_tong": "qc"}


def y_con(thaotac: list[dict], y: dict) -> list[dict]:
    """Trong các thao tác của 01 câu gõ, chỉ giữ ý còn hiệu lực ở `y` (câu gõ sau khi `doi_y` bỏ bớt)."""
    con = {k.partition(":")[0] for a in y["ap"] for k in a["viec"]} | {k for c in y.get("ct") or () for k in ("loai", "he_so", "tien", "cot") if k in c and (k != "cot" or "he_so" not in c)}
    con |= {"cho"} if "cho_so" in con else set()
    ra = []
    for h in thaotac:
        if h["ma"] == "cach_doc":
            h = {k: v for k, v in h.items() if k not in ("tien", "he_so", "kieu_so", "thu_tu", "nam", "ky_dai") or ("ky" if k == "ky_dai" else k) in con}
            if not set(h) & {"tien", "he_so", "ky_dai"}:
                continue
        elif _Y.get(h["ma"], h.get("truong") if h["ma"] == "dien_trong" else "so") not in con:
            continue
        ra.append(h)
    return ra


def nho_don_vi(ct: dict, khoi: list, tl: dict | None) -> dict:
    """Cách tách để nhớ cho tệp sau: cột nào có dòng được gõ theo nghìn, triệu (kể cả chỉ 01 shop) thì ghi vào cách tách, tệp sau máy hỏi lại đơn vị của đúng cột đó
    thay vì lặng lẽ ghi số chưa nhân."""
    td, het, bang = {z: y for z, v in cua_may(tl).items() if (y := ds_don_vi(v))}, defaultdict(dict), bang_cua(khoi)
    for k in khoi if td else ():
        for d in (d for x in ("dong", "hoi_dong", "cho_dong") for d in k.get(x) or ()) if k["i"] in bang else ():
            for khoa, (n, cach) in (td.get((k["trang"], d["hang"], d["nhom"])) or {}).items():
                y = het[bang[k["i"]]]
                y[khoa] = max(y.get(khoa, 1), 1 if cach == "rieng" else n)
    for i, y in het.items():                 # đơn vị chung cũng là của các cột có câu riêng, khi còn dòng chỉ theo đơn vị chung
        if i <= len(ct.get("khoi") or ()):
            y |= {khoa: max(n, y["*"]) for khoa, n in y.items() if khoa != "*" and "*" in y and any("*" in v and khoa not in v for z, v in td.items() if z[0] == khoi_trang(khoi, i))}
    hs = {(i, khoa): n for i, y in het.items() for khoa, n in y.items()}
    td_, chung = {k["i"]: (k["trang"], str(k.get("tieu_de"))) for k in khoi if k.get("tieu_de") and isinstance(k["i"], int)}, {}          # các bảng tiêu đề giống hệt ở 01 trang: tệp sau có thể đổi chỗ, phải cùng cách đọc
    for (i, khoa), n in hs.items():
        if i in td_:
            chung[td_[i], khoa] = max(chung.get((td_[i], khoa), 1), n)
    hs |= {(i, khoa): n for i, t in td_.items() if i in bang for (t2, khoa), n in chung.items() if t2 == t}
    moi = [{"phan": i, "he_so": n} | ({} if khoa == "*" else {"cot": khoa}) for (i, khoa), n in sorted(hs.items(), key=lambda x: (x[0][0], x[0][1] != "*", x[1])) if n != 1 or khoa != "*" and hs.get((i, "*"), 1) != 1]
    return sua_ct(ct, {DONG: {"ct": moi}}) if moi else ct


def khoi_trang(khoi: list, i: int) -> str | None:
    return next((k["trang"] for k in khoi if k["i"] == i), None)


def cua_may(tl: dict | None) -> dict[tuple, dict]:
    return gop((((tl or {}).get(DONG)) or {}).get("ds") or ())


def _trong_lap(k: dict, cot: str) -> int | None:
    """Cột nằm trong các nhóm cột lặp lại của bảng ngang → vị trí trong nhóm; ngoài ra None."""
    lap = k.get("nhom_lap")
    if not lap or k.get("truong_theo_nhan"):
        return None
    c, dau, cuoi = (cachtach._so_cot(x) for x in (cot, lap["cot_dau"], lap["cot_cuoi"]))
    return (c - dau) % lap["buoc"] if dau <= c < dau + ((cuoi - dau) // lap["buoc"] + 1) * lap["buoc"] else None


def khoa_tien(k: dict) -> list[str]:
    """Khóa câu đơn vị (CH14) của mọi cột tiền ở 01 phần: bảng thường, bảng ngang (mọi nhóm cột), bảng theo nhãn."""
    ra, lap, nhan = [c["cot"] for c in k.get("cot") or () if c.get("kieu") == "tien"], k.get("nhom_lap"), k.get("truong_theo_nhan")
    if nhan:
        return ra + [f"nhãn {q['nhan']}" for q in nhan["nhan"] if q.get("kieu") == "tien"]
    if lap:
        dau, cuoi = cachtach._so_cot(lap["cot_dau"]), cachtach._so_cot(lap["cot_cuoi"])
        ra += [chu_cot(g + c.get("lech", 0)) for g in range(dau, cuoi + 1, lap["buoc"]) for c in lap.get("cot") or () if c.get("kieu") == "tien"]
    return ra


def gop_nhan(ct: dict, tl: dict | None) -> dict:
    """Bảng ghi tên chỉ số theo hàng: tên người nạp đã trả lời là số gì (câu "CH2:<trang>:<phần>:nhãn <tên>") thì ghi luôn vào cách tách để nhớ. Không có tên nào thì trả lại
    đúng `ct`."""
    khoi = None
    for i, k in enumerate(ct.get("khoi") or (), 1):
        dau = f"CH2:{k['sheet']}:{i}:nhãn "
        moi = {j[len(dau):]: x["chon"] for j, x in (tl or {}).items() if j.startswith(dau) and x.get("chon") not in (None, "de_cho")} if k.get("truong_theo_nhan") else None
        if moi:
            khoi = khoi or list(ct["khoi"])
            nhan, bo = k["truong_theo_nhan"], {bo_dau(t) for t in moi}
            khoi[i - 1] = k | {"truong_theo_nhan": nhan | {"nhan": [q for q in nhan["nhan"] if bo_dau(q["nhan"]) not in bo] + [
                {"nhan": t, "truong": f, "kieu": "tien" if f in ("gmv", "giatri_huy", "giatri_hoan") or f.startswith("qc_") else "so"} for t, f in moi.items()]}}
    return ct | {"khoi": khoi} if khoi else ct


def sua_ct(ct: dict, tl: dict | None) -> dict:
    """Cách tách của AI sau khi áp các câu gõ đổi cách đọc: {phan: thứ tự phần, loai} | {phan, cot, truong, kieu} | {phan, he_so} (kèm cot = chỉ cột đó, hoặc "nhãn <tên chỉ số>") | {phan, tien}. Bản gốc giữ nguyên."""
    ds = (((tl or {}).get(DONG)) or {}).get("ct")
    if not ds:
        return ct
    khoi = [dict(k) for k in ct.get("khoi") or ()]
    for x in ds:
        k = khoi[x["phan"] - 1]
        if "loai" in x:
            k["khuon_dich"] = x["loai"]
            k.pop("con_hop", None)
        elif "he_so" in x and x.get("cot", "").startswith("nhãn "):
            nhan = k.get("truong_theo_nhan") or {"nhan": []}
            k["truong_theo_nhan"] = nhan | {"nhan": [{y: v for y, v in q.items() if y != "he_so_o"} | {"he_so": x["he_so"]} if f"nhãn {q['nhan']}" == x["cot"] else q for q in nhan["nhan"]]}
        elif "he_so" in x:
            o = _trong_lap(k, x["cot"]) if "cot" in x else None
            dat = lambda q: {y: v for y, v in q.items() if y != "he_so_o"} | {"he_so": x["he_so"]}
            for ten, ds_ten in (("nhom_lap", "cot"), ("truong_theo_nhan", "nhan")):          # bảng ngang, bảng theo nhãn: cột tiền khai ở đây, không ở `cot`
                if k.get(ten) and (o is not None if "cot" in x and ten == "nhom_lap" else "cot" not in x):
                    k[ten] = k[ten] | {ds_ten: [dat(q) if q["kieu"] == "tien" and (o is None or q.get("lech", 0) == o) else q for q in k[ten].get(ds_ten) or ()]}
            if o is not None:
                continue
            if "cot" in x and all(q["cot"] != x["cot"] for q in k.get("cot") or ()):          # cột AI chưa khai: loại số lấy ở câu trả lời về cột
                k["cot"] = [*(k.get("cot") or ()), {"cot": x["cot"], "truong": cachtach.CHUA_RO, "kieu": "so"}]
            k["cot"] = [{y: v for y, v in q.items() if y != "he_so_o"} | {"he_so": x["he_so"]} if (q["cot"] == x["cot"] if "cot" in x else q["kieu"] == "tien") else q for q in k.get("cot") or ()]
        elif "tien" in x:
            k["tien_ma"] = {"ma": x["tien"]}
        else:
            con = [q for q in k.get("cot") or () if q["cot"] != x["cot"]]
            cu = next((q for q in k.get("cot") or () if q["cot"] == x["cot"]), {"cot": x["cot"]})
            if x["truong"] in cachtach.KHUON[cachtach.LOAI_SO][2] or x["truong"] == "qc_chung":         # đã rõ 01 cột là số bán, quảng cáo thì rõ luôn loại của phần
                k.pop("con_hop", None)
            k["cot"] = [*con, {"kieu": "so"} | cu | {"truong": x["truong"]} | ({} if x["truong"] == "khong_dung" else {"kieu": x["kieu"]})]
    return ct | {"khoi": khoi}


def dau_phan(k: dict) -> list:
    """Dấu nhận ra 01 phần của tệp khi AI tách lại: trang, hàng đầu, các cột."""
    return [k.get("sheet"), k.get("hang_dau"), sorted({c["cot"] for c in k.get("cot") or ()})]


def bo_cau(tl: dict, bo: set) -> dict:
    """Bỏ các câu gõ có mã trong `bo` ở mọi câu trả lời; câu trả lời không còn câu gõ nào thì bỏ luôn, để hỏi lại."""
    ra = {}
    for i, x in tl.items():
        td = x.get("td") or ()
        con = [y for y in td if y["id"] not in bo]
        if len(con) == len(td):
            ra[i] = x
        elif con:
            ra[i] = x | {"td": con}
    return ra


def theo_phan(tl: dict, ct: dict) -> dict:
    """Cách tách vừa làm lại có thể đổi thứ tự phần: câu gõ đi theo đúng phần đã sửa; phần đó không còn thì bỏ cả câu gõ."""
    if not any(y.get("dau") for y in (tl.get(SUA) or {}).get("td") or ()):
        return tl
    dau, bo, td = [dau_phan(k) for k in ct.get("khoi") or ()], set(), []
    for y in tl[SUA]["td"]:
        moi = {}
        for p, d in y.get("dau") or ():
            co = [i for i, k in enumerate(dau, 1) if k == d]
            if p in co or len(co) == 1:
                moi[p] = p if p in co else co[0]
            else:
                bo.add(y["id"])
        if y["id"] not in bo and y.get("dau"):
            y = y | {"dau": [[moi[p], d] for p, d in y["dau"]], "ct": [c | {"phan": moi[c["phan"]]} for c in y["ct"]]} | ({"phan": [moi[p] for p in y["phan"]]} if y.get("phan") else {})
        td.append(y)
    return bo_cau(tl | {SUA: tl[SUA] | {"td": td}}, bo)


def nghi(q: dict) -> dict | None:
    """Các số câu `q` đang nghi → {ma, so, cot}, kèm `cot_go` = cột của số đã gõ khi câu nêu chỉ số theo nghĩa cũ của cột, `ca` = chờ cả số đọc được (câu hỏi lại số đã gõ); None khi câu nghi shop, ngày, cả hàng, cả bảng: để chờ là chờ cả dòng."""
    if q.get("ma") not in ("CH2", "CH3", "CH4", "CH11", "CH12", "CH14") or {"shop", "ngay", "tien_ma"} & set(q.get("nghi") or ()):
        return None
    lai = {"ca": True} if q.get("ly") in ("cot_khac", "don_vi_khac", "tien_khac") else {}
    return {"ma": q["ma"], "so": sorted(q.get("nghi") or ()), "cot": [] if q.get("nghi") or q.get("nhan") else sorted(q["cot"])} | lai | ({"cot_go": q["cot_go"]} if q.get("ly") == "cot_khac" else {})          # tên chỉ số ghi theo hàng: cột giá trị là của mọi chỉ số


def ds_cho_so(v: dict | None) -> dict[str, dict]:
    """{id câu: {ma, so, cot}}: các số của dòng người nạp gõ để chờ ở câu đó."""
    return {k.partition(":")[2]: x for k, x in (v or {}).items() if k.startswith("cho_so:")}


def cho_so(d: dict, y: dict) -> list[str]:
    """Các chỉ số của dòng `d` thuộc ý để chờ `y`. Câu về ô lỗi, số âm: chỉ các ô đó."""
    from maychu.hethong.mohinh.docchu import chu_cot
    ra = [f for f, x in d["gt"].items() if f not in ("shop", "ngay", "tien_ma") and (f.partition("@")[0] in y["so"] or x[2] and x[2][1] >= 0 and chu_cot(x[2][1]) in y["cot"])]
    return [f for f in ra if (v := d["gt"][f][0]) is None or not hasattr(v, "is_signed") or v < 0] if y["ma"] == "CH12" and not y.get("ca") else ra


def cot_cho(t: dict, cau: str) -> set[str]:
    """Các cột người nạp gõ để chờ riêng ở câu `cau`; rỗng = để chờ mọi số câu đó đang nghi, hoặc không để chờ."""
    ds = [v for y in t.get("td") or () for a in y["ap"] for k, v in a["viec"].items() if k == f"cho_so:{cau}"]
    return set() if any(v["so"] for v in ds) else {c for v in ds for c in v["cot"]}


def bo_qua(v: dict | None) -> bool:
    """Dòng đã rõ là bỏ, hoặc để chờ: không hỏi gì nữa."""
    return bool(v) and (bool(v.get("cho")) or v.get("lay") is False)


def lay_tep(v: dict | None, f: str) -> bool:
    """Người nạp gõ "lấy số trong tệp" cho chỉ số `f` ở dòng này: số sửa tay của lô trước không giữ nữa (QĐ1003)."""
    return bool({f, "*"} & set((v or {}).get("tep") or ()))


def so_thay(ds) -> dict[str, tuple[set, set]]:
    """{mã câu gõ: (các ô câu đó gõ số thay, các ô nay câu gõ sau đã gõ lại, gỡ hoặc lấy lại số trong tệp)}; ô = (trang, hàng, nhóm, chỉ số)."""
    ra, cuoi = defaultdict(lambda: (set(), set())), {}
    for y in sorted(ds, key=lambda y: y["stt"]):
        for a in y["ap"]:
            for z in mo(a["dong"]) if any(k.startswith(("so:", "go:")) for k in a["viec"]) else ():
                for k, gt in a["viec"].items():
                    loai, _, f = k.partition(":")
                    for o in [o for o in cuoi if o[:3] == z] if k == "so:*" else [(*z, f)] if loai in ("so", "go") else ():
                        if (cu := cuoi.pop(o, y["id"])) != y["id"]:
                            ra[cu][1].add(o)
                        if loai == "so" and gt is not None:
                            cuoi[o] = y["id"]
                            ra[y["id"]][0].add(o)
                            ra[y["id"]][1].discard(o)
    return ra


def so_go(v: dict | None) -> dict[str, list]:
    return {x[3:]: gt for x, gt in (v or {}).items() if x.startswith("so:")}
