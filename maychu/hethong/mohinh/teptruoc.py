"""KT-01210-10 (QĐ1106, QĐ440, QĐ1111): tệp ở các lượt trước của CHÍNH cuộc trò chuyện – người dùng gửi, AI tạo – để AI đọc tiếp.

- Danh sách lấy từ `tep_json` của các tin còn trong cuộc, không lấy tên hay đường do AI, trình duyệt đưa; không nới quyền đọc.
- Tệp gốc, bản chữ, mục đã giải nén lấy từ chỗ giữ của cuộc (`tepcuoc`), đặt vào `<thư mục lượt>/_truoc/` bằng liên kết cứng:
  không tốn thêm chỗ. AI chỉ đọc (`moc_duyet.TRUOC`).
- Kết quả đọc (câu báo, bản chữ, các mục) ghi ở chỗ giữ, AI không đọc, không ghi được; không có mật khẩu tệp nén (QĐ888).
"""
import json
import logging
import re
from pathlib import Path

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import docchu, loidan, moc_duyet, tepcuoc

log = logging.getLogger("igm360")
THUMUC = moc_duyet.TRUOC
_MA = re.compile(r"[0-9a-f]{64}")
CHEN_TOIDA = 100_000   # nguồn không có công cụ đọc tệp: chữ mọi tệp cũ chèn vào 01 câu cộng lại


def _dai(p: Path) -> int | None:
    try:
        return len(docchu.doc_het(p))
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def _muc(t: dict, loai, d: dict, thu_muc: Path) -> dict:
    return {"ten": t["ten"], "tep": t["tep"], "loai": loai, "bao": d["bao"], "ban_chu": d["ban_chu"], "nguon": d["nguon"],
            "n": _dai(thu_muc / d["nguon"]) if d["nguon"] else None}


def ghi_nho(cuoc: str, tin: str, thu_muc: Path, t: dict, loai, d: dict, muc: list, thumuc: Path | None = None) -> None:
    """Đọc xong 01 tệp → ghi kết quả đọc cho các lượt sau. `thu_muc`: nơi có tệp vừa đọc; `muc`: [(mục, loại, kết quả đọc hoặc None)]
    của tệp nén. Lỗi ghi không làm hỏng lượt (lượt sau tự nhận lại từ tệp trên đĩa)."""
    try:
        chua = {"bao": [], "ban_chu": None, "nguon": None}
        x = _muc(t, loai, d, thu_muc) | {"muc": [_muc(m, lm, dm or chua, thu_muc) for m, lm, dm in muc]}
        p = tepcuoc.cho(cuoc, tin, thumuc) / f"_nho.{t['ma_tep']}.json"
        loidan.tao_thumuc(p.parent)
        p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError):
        log.warning("Chưa ghi được kết quả đọc tệp của cuộc trò chuyện", exc_info=True)


def _tim(cuoc: str, tin_hoi: str, da_co: set, thumuc) -> tuple[dict, dict]:
    """→ ({mã tệp: {ten, luc, vai, tin, tep}} còn trên máy chủ, {mã tệp: {ten, luc, vai}} không còn), tin mới nhất trước, trùng nội
    dung lấy 01 lần. Mã tệp AI tạo = băm nội dung ghi ở `tep_json`."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = cn.execute("SELECT id, luc, vai, tep_json FROM tinnhan WHERE hoithoai_id = ? AND vai IN ('nguoi', 'ai') AND id <> ?"
                          " AND tep_json IS NOT NULL ORDER BY luc DESC, rowid DESC", (cuoc, tin_hoi)).fetchall()
    finally:
        cn.close()
    con, mat = {}, {}
    for tin, luc, vai, tj in hang:
        for t in tepcuoc.doc_json(tj):
            ma = t.get("bam" if vai == "ai" else "ma_tep")
            if not isinstance(ma, str) or not _MA.fullmatch(ma) or ma in da_co or ma in con:
                continue
            x = {"ten": re.split(r"[\\/]", str(t.get("ten") or ma))[-1], "luc": str(luc), "vai": vai}
            p = (tepcuoc.tep_ai if vai == "ai" else tepcuoc.tep_nguoi)(cuoc, tin, t, thumuc)
            if p is None:
                mat.setdefault(ma, x)
            else:
                con[ma] = x | {"tin": tin, "tep": p}
    return con, {ma: x for ma, x in mat.items() if ma not in con}


def _nho(p: Path, ten: str, co: set) -> dict | None:
    """Kết quả đọc đã ghi; chưa có hoặc hỏng → None. Tên lưu chỉ nhận tệp vừa đặt, không nhận đường khác."""
    try:
        x = json.loads(p.read_text(encoding="utf-8"))
        ds = [x, *x["muc"]]
        for m in ds:
            if m["tep"] not in co and m is x:
                return None
            m["nguon"] = m["nguon"] if m["nguon"] in co and isinstance(m["n"], int) else None
            m["ban_chu"] = m["ban_chu"] if m["ban_chu"] in co else None
            m["bao"] = [str(b) for b in m["bao"]]
        return x | {"ten": ten, "muc": [m for m in x["muc"] if m["tep"] in co]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _doc(cuoc: str, ma: str, x: dict, dich: Path, co: set, thumuc) -> dict:
    """Tệp chưa có kết quả đọc (AI tạo, hoặc gửi trước bản này): đọc như lúc gửi, 01 lần, rồi giữ kết quả cho các lượt sau."""
    from maychu.hethong.mohinh import trochuyen as tc
    t = {"ma_tep": ma, "ten": x["ten"], "tep": tepcuoc.ten_luu(ma, x["ten"]), "co": x["tep"].stat().st_size}
    t, loai, d, muc = tc._chuan_bi_tep([t], dich)["nho"][0]
    g = tepcuoc.cho(cuoc, x["tin"], thumuc)
    for p in dich.glob(ma + ".*"):
        if p.name != t["tep"]:   # bản chữ, mục vừa giải nén
            tepcuoc.dat(p, g / p.name)
            co.add(p.name)
    ghi_nho(cuoc, x["tin"], dich, t, loai, d, muc, thumuc)
    return _nho(g / f"_nho.{ma}.json", x["ten"], co) or _muc(t, loai, d, dich) | {"muc": []}


def _dat_tep(cuoc: str, con: dict, dich: Path, thumuc) -> list[dict]:
    """Đặt tệp còn trên máy chủ vào `dich` → kết quả đọc của từng tệp; tệp đặt không được thì rời khỏi `con`."""
    ra = []
    for ma, x in list(con.items()):
        g, co = tepcuoc.cho(cuoc, x["tin"], thumuc), set()
        for p, ten in ((x["tep"], tepcuoc.ten_luu(ma, x["ten"])), *((p, p.name) for p in g.glob(ma + "*") if p.is_file() and not p.is_symlink())):
            try:
                tepcuoc.dat(p, dich / ten)
                co.add(ten)
            except OSError:
                log.warning("Chưa đặt được tệp của lượt trước", exc_info=True)
        if tepcuoc.ten_luu(ma, x["ten"]) not in co:
            con.pop(ma)
            continue
        ra.append((_nho(g / f"_nho.{ma}.json", x["ten"], co) or _doc(cuoc, ma, x, dich, co, thumuc)) | {"luc": x["luc"], "vai": x["vai"]})
    return ra


def _dau(x: dict) -> str:
    luc = x["luc"]
    return docchu.CHU_DINHKEM["truoc_dong_ai" if x["vai"] == "ai" else "truoc_dong"].format(
        ten=x["ten"], luc=f"{luc[11:16]} ngày {luc[8:10]}/{luc[5:7]}/{luc[:4]}")


def _nhac(ten: str, cau: str) -> bool:
    """Câu hỏi có nêu tên tệp (đủ đuôi hoặc bỏ đuôi)."""
    ten = ten.rsplit("› ", 1)[-1].rsplit("/", 1)[-1].lower()
    goc = Path(ten).stem
    return ten in cau or len(goc) > 2 and goc in cau


def dat(hoithoai_id: str, hoi: dict, thu_muc_luot: Path, da_co: set, thumuc: Path | None = None) -> dict | None:
    """Đặt tệp của các lượt trước vào lượt đang chạy → {ds (Claude), chen (nguồn không có công cụ), chen_cc + cc (ChatGPT có công cụ
    `igm360_doc_tep`), doc (có tệp đọc được)}; cuộc chưa có tệp cũ → None. `da_co`: mã các tệp gửi kèm chính câu này."""
    from maychu.hethong.mohinh import trochuyen as tc
    C, V = docchu.CHU_DINHKEM, THUMUC + "/"
    cau = (hoi.get("noidung") or "").lower()
    con, mat = _tim(hoithoai_id, hoi["id"], da_co, thumuc)
    if not con and not mat:
        return None
    ds, truoc = [], dict(con)
    if con:
        dich = loidan.tao_thumuc(thu_muc_luot / THUMUC)
        ds = sorted(_dat_tep(hoithoai_id, con, dich, thumuc), key=lambda t: not any(_nhac(x["ten"], cau) for x in (t, *t["muc"])))
        mat |= {ma: x for ma, x in truoc.items() if ma not in con}
    dong, chen, chen_cc, cc, het = [C["truoc_dau"]], [], [C["truoc_dau_cc"]], [], CHEN_TOIDA

    def them_cc(m: dict, dau: str) -> None:
        if m["nguon"]:
            cc.append({"tep": V + m["tep"], "ten": m["ten"], "nguon": V + m["nguon"], "n": m["n"]})
            chen_cc.append(dau + C["truoc_cc"].format(n=docchu._so(m["n"]), tong=docchu.so_doan(m["n"]), tep=V + m["tep"]))
        else:
            chen_cc.append(dau + C["truoc_anh" if m["loai"] in tc.ANH_XEM else "truoc_khong_chu"])
        chen_cc.extend("  " + b for b in m["bao"])

    def khoi(m: dict) -> tuple[str, int]:
        chu = docchu.doc_chu_thuong(dich / m["nguon"], tc.CAT_CODEX + 1) if m["nguon"] else None
        return tc._khoi_chen(m, {"chu": chu, "bao": m["bao"]}, m["loai"] in tc.ANH_XEM), min(len(chu or ""), tc.CAT_CODEX)

    for t in ds:
        dau = _dau(t)
        muc = sorted(t["muc"], key=lambda m: not _nhac(m["ten"], cau))
        for m in muc[:tc.NEN_DOC_TOIDA]:   # mục chưa đọc ở lượt gửi mà nay được hỏi tên thì đọc
            if not m["nguon"] and m["loai"] not in tc.ANH_XEM and _nhac(m["ten"], cau):
                d = tc._doc_mot(m | {"ma_tep": ".".join(m["tep"].split(".")[:2])}, m["loai"], dich)
                m |= _muc(m, m["loai"], d, dich)
        dong.append(dau + V + t["tep"] + (C["ds_ban_chu"].format(tep=V + t["ban_chu"]) if t["ban_chu"] else ""))
        dong.extend("  " + b for b in t["bao"])
        them_cc(t, dau)
        if muc:
            dong.append("  " + C["truoc_nen"])
        for m in muc:
            if len(dong) < tc.NEN_DONG_TOIDA:
                dong.append("  " + C["ds_dong"].format(ten=m["ten"], tep=V + m["tep"]) + (C["ds_ban_chu"].format(tep=V + m["ban_chu"]) if m["ban_chu"] else ""))
            if m["nguon"] and len(chen_cc) < tc.NEN_DONG_TOIDA:
                them_cc(m, C["truoc_muc"].format(ten=m["ten"]))
            elif m["nguon"]:
                cc.append({"tep": V + m["tep"], "ten": m["ten"], "nguon": V + m["nguon"], "n": m["n"]})
        chu, n = khoi(t)
        if n > het:
            chen.append(dau + C["truoc_bo"])   # không gửi dở 01 phần tệp: AI tưởng đủ rồi cộng thiếu
            continue
        het -= n
        chen.append(chu)
        bo = 0
        for m in muc:
            chu, n = khoi(m) if m["nguon"] else ("", 0)
            if m["loai"] in tc.ANH_XEM:
                continue
            if not chu or n > het:
                bo += 1
                continue
            het -= n
            chen.append(chu)
        if bo:
            chen.append(C["nen_con"].format(ten=t["ten"], n=docchu._so(bo)))
    khoi_mat = [C["truoc_dau_mat"], *(_dau(x) + C["truoc_mat"] for x in mat.values())] if mat else []

    def ghep(than: list, noi: str) -> str:
        return noi.join([*(than if ds else []), *(["\n".join(khoi_mat)] if khoi_mat else [])])
    return {"ds": ghep(dong, "\n"), "chen": ghep([C["truoc_dau_chen"], *chen], "\n\n"), "chen_cc": ghep(chen_cc, "\n"), "cc": cc, "doc": bool(ds)}


def gop(nay: dict | None, truoc: dict | None) -> dict | None:
    """Ghép phần tệp của lượt này với tệp của các lượt trước. Ảnh cũ không vào `anh`, để câu "Chưa xem được ảnh" không lặp ở mọi câu trả lời."""
    if not truoc or not nay:
        return nay or (truoc and truoc | {"anh": []})
    return nay | {k: nay[k] + "\n\n" + truoc[k] for k in ("ds", "chen", "chen_cc")} | {"cc": nay["cc"] + truoc["cc"]}
