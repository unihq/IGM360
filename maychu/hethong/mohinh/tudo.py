"""Câu người nạp gõ tự do ở Cổng nạp: danh sách đóng các thao tác và phần máy kiểm (0.12.9 TD-a; QĐ915, QĐ917, QĐ35).

AI chỉ dịch câu gõ ra thao tác trong `THAOTAC`; máy đối chiếu từng thao tác với tệp, với shop đang khai, với chính câu gõ. Số người gõ: máy tách thành cụm `s1`, `s2`…
trước khi gửi AI, AI chỉ trả mã cụm, máy đọc bằng đúng hàm đọc số của tệp. Chưa đủ rõ thì AI tự viết câu hỏi tiếp (`hoi_them`, QĐ1000); thao tác không khớp tệp thì máy
nêu lý do bằng chữ (`HOI`, `LY`) để AI sửa hoặc hỏi, không đoán.

Chỉ gồm hàm thuần, không gọi AI, không ghi gì: `tach_cum` → (gửi AI) → `doc` → `kiem`. `pv` = phạm vi của câu gõ:
  chon    mã lựa chọn của câu hỏi đang trả lời; None = đang "Sửa cách hiểu"
  phan    các trang tính của câu hỏi, của phần đang sửa
  dong    mọi dòng máy chép từ tệp: {trang, hang, nhom, ten (tên shop trong tệp), ngay (kỳ), tien, hoi (thuộc câu hỏi, phần đang sửa), sua_tay: [chỉ số]}; bảng mỗi chỉ số
          01 hàng thêm hang_nhom = các hàng khác của dòng đó
  trang   {tên: {khuon, hang: [số hàng có chữ], cot: {"E": tiêu đề}, truong: {"E": tên trường}, he_so: {tên trường: đơn vị đang nhân},
          nhan: {tên chỉ số ghi theo hàng: tên trường tiền}, chiso_hang: [tên trường ghi theo hàng]}}
  cot_hoi các trường tiền mà đơn vị gõ ở câu này áp vào; None = mọi trường
  shop    [{ma, ten}] đang khai; không gửi cho AI
  bi_danh bí danh trong đề đã gửi AI → chữ thật; `kin` như `bannhin.ban_nhin`"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal

from maychu.hethong.mohinh import bannhin, cachtach, congai, docchu, docgia
from maychu.hethong.mohinh.apcach import NGUYEN, QC, TIEN

GOC_TOIDA = 500
THAOTAC_TOIDA = 40
HOI_DAI, GOI_Y_DAI, GOI_Y_SO = 200, 40, 4         # câu AI hỏi tiếp: ký tự câu hỏi, ký tự mỗi gợi ý, số gợi ý (QĐ1000)
SHOP_NEU = 12            # CTO đặt: số tên shop khớp nêu trong 01 lý do
HOI = ("shop", "ngay", "dong", "cot", "so")       # thứ tự nêu các lý do không khớp tệp
LY = {"shop": "chưa ra đúng 01 shop cho các dòng đó", "ngay": "không có dòng đang hỏi nào thuộc ngày đó, hoặc ngày không có thật", "dong": "không có dòng đang hỏi nào khớp, hoặc 02 ý trái nhau ở cùng dòng",
      "cot": "cột không có, không hợp với số đó, hoặc chưa rõ là cột nào", "so": "số đọc được 02 cách, hoặc không hợp với chỉ số, loại tiền, đơn vị của dòng; hỏi thì mỗi gợi ý phải viết đủ số kèm đơn vị"}
CHI_SO = ("gmv", "so_don", "don_huy", "giatri_huy", "don_hoan", "giatri_hoan", "diem_shop", "so_koc", "so_video", *QC)
KHONG_CHON = frozenset(("nam_khac", "theo_shop", "tudo"))       # lựa chọn phải kèm phần ghi thêm: dùng thao tác khác thay
_TIEN_MA = tuple(m for m, _ in docchu._TIEN)
_tu = lambda mau: re.compile(rf"(?<![^\W_])(?:{mau})(?![^\W_])", re.I)
# Loại tiền trong câu gõ: như trong tệp, thêm tên gọi. "?" = ký hiệu, tên nhiều nước dùng chung: không bao giờ tự nhận
_TIEN = (*docchu._TIEN, ("?", re.compile(r"[$¥£₩]")), ("?", _tu(r"đô(?:\s+la)?\s+(?:sing\w*|úc|canada|đài loan|hồng\s?kông)")), ("USD", _tu(r"đô(?:\s+la)?(?:\s+mỹ)?")), ("MYR", _tu("ringgit")),
         ("THB", _tu("baht")), ("IDR", _tu("rupiah")), ("PHP", _tu("peso")), ("CNY", _tu("nhân dân tệ|tệ")), ("JPY", _tu("yên|yen|JPY")), ("KRW", _tu("won|KRW")), ("EUR", _tu("euro")))
_CHO = ("trang", "ten", "tu", "den", "hang", "con_lai")
_CHO_DOC = (*_CHO[:-1], "cot")       # riêng đơn vị: nêu được 01 cột
_NGAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
# mã → (trường phải có, trường có thể có, các trường được dùng trong `cho`; None = không có `cho`)
THAOTAC = {
    "chon": (("chon",), (), None),
    "phan_la": (("loai",), (), ("trang",)),
    "nghia_cot": (("cot", "truong"), (), ("trang",)),
    "cach_doc": ((), ("tien", "he_so", "kieu_so", "thu_tu", "nam", "ky_dai"), _CHO_DOC),
    "shop": (("shop",), (), _CHO),
    "dien_trong": (("truong",), ("theo_tren", "shop", "ngay"), _CHO),
    "hang": (("lay",), (), _CHO),
    "lay_tong_loai": ((), (), _CHO),
    "lay_cot_tong": ((), (), _CHO),
    "so": (("truong", "cum"), (), _CHO),
    "lay_so_tep": ((), ("truong",), _CHO),
    "de_cho": ((), ("ly",), (*_CHO, "cot")),          # `cot`: câu có nhiều cột đang nghi, chỉ cột đó chờ
}


# ------------------------------------------------------------------ 1. cụm số trong câu gõ
_DV = r"(?:nghìn|nghin|ngàn|ngan|triệu|trieu|tr|tỷ|tỉ|ty|ti|k)"
_CUM = re.compile(r"(?P<ngay>[0-9]{4}([-/.])[0-9]{1,2}\2[0-9]{1,2}|[0-9]{1,2}([-/.])[0-9]{1,2}\3[0-9]{2,4}|[0-9]{1,2}/[0-9]{2,4}|[0-9]{1,2}/[0-9])(?![0-9])"
                  rf"|(?P<so>[0-9]{{1,3}}(?:[ '’][0-9]{{3}})+(?:[.,][0-9]+)?(?![0-9])|[0-9]+(?:[.,][0-9]+)*)(?:(?P<le>\s?{_DV}[0-9]+)|\s?(?P<dv>{_DV})(?![^\W_]))?(?P<pt>\s?%)?", re.I)
_SAU_LA = re.compile(rf"\s*(?:trăm|tram|chục|chuc|mươi|muoi|rưỡi|ruoi|vạn|van|phẩy|phay|chấm|cham|mil|million|bil|billion|thousand|m|{_DV})(?![^\W_])", re.I)
_TRUOC = re.compile(r"(?<![^\W_])(?:(ngày|ngay|mùng|mồng)|(tháng|thang|năm|nam|tuần|tuan)|(hàng|hang|dòng|dong)|(cột|cot))\s*(?:(?:số|so|thứ|thu|mùng|mồng)\s*)?[.:#]?\s*$", re.I)
_NOI = re.compile(r"\s*(?:[-–—−]|tới|toi|đến|den)\s*(?:(?:hết|het)\s+)?(?:(?:ngày|ngay|hàng|hang|dòng|dong)\s+)?", re.I)
_TINH = re.compile(r"\s*[+*x×/:^]\s*", re.I)


def _tim(chu: str, ten: str):
    """Các chỗ có `ten` trong `chu`, đủ từ, không phân biệt hoa thường → [(đầu, cuối)]."""
    a = " ".join(unicodedata.normalize("NFC", ten).split())
    return [m.span() for m in re.finditer(rf"(?<![^\W_]){re.escape(a)}(?![^\W_]|[.,][0-9])".replace(r"\ ", r"\s+"), chu, re.I)] if a else []


def _vung_ten(chu: str, ten) -> list[tuple]:
    """Chỗ có tên trong câu gõ, tên dài nhận trước: số nằm trong tên ("Shop 2") không phải cụm số."""
    ra: list[tuple] = []
    for x in sorted({t for t in ten if t}, key=len, reverse=True):
        ra += [(a, b, x) for a, b in _tim(chu, x) if not any(a < d and c < b for c, d, _ in ra)]
    return ra


def tach_cum(goc: str, ten=()) -> list[dict]:
    """Câu gõ → các cụm số theo thứ tự: {ma: "s1", chu: nguyên cụm, vai, so, dv, tien}. `vai`: ngay, ky (tháng, năm, tuần), hang, cot, la (đọc được từ 02 cách, hoặc không
    phải 01 số), None = có thể là giá trị. `ten` = tên shop, tên trang tính, để không lấy số trong tên."""
    s = unicodedata.normalize("NFC", goc)
    vung = [(a, b) for a, b, x in _vung_ten(s, ten) if any(c.isalpha() for c in x) and any(c.isdigit() for c in x)]
    ra, i = [], 0
    while m := _CUM.search(s, i):
        a, b = m.span()
        if v := next((v for v in vung if v[0] < b and a < v[1]), None):
            i = v[1]
            continue
        i, truoc = b, s[:a]
        tien = None
        for ma, mau in _TIEN:                # loại tiền viết liền trước hoặc liền sau
            if x := next((x for x in mau.finditer(s, b) if not s[b:x.start()].strip()), None):
                tien, i = ma, x.end()
            elif x := next((x for x in mau.finditer(truoc.rstrip()) if x.end() == len(truoc.rstrip())), None):
                tien, truoc = ma, truoc[:x.start()]
            if tien:
                break
        am = bool(re.search(r"(?:^|[\s(])[-−–]$", truoc))
        if m["ngay"]:
            vai = "ngay"
        elif (k := _TRUOC.search(truoc)) and not (k[3] and re.search(r"(?<![^\W_])(?:đơn|don)\s+$", truoc[:k.start()], re.I)):       # "đơn hàng 12" là 12 đơn
            vai = next(v for v, g in zip(("ngay", "ky", "hang", "cot"), k.groups()) if g)
        elif m["le"] or m["pt"] or not tien and re.search(r"[^\W_]$|[0-9][.,]$", truoc) or re.match(r"[^\W_]", s[i:]) or _SAU_LA.match(s, i):
            vai = "la"
        else:
            vai = None
        if ra and (t := ra[-1]):
            giua = s[t["_cuoi"]:a]
            if _NOI.fullmatch(giua):            # "20 tới 25", "20-25": 02 đầu của 01 khoảng
                am = False
                if t["vai"] in (None, "la"):
                    vai, t["vai"] = vai or "la", "la"
                else:
                    vai = t["vai"]
            elif t["vai"] is None and vai is None and (_TINH.fullmatch(giua) or t["dv"] != 1 and not giua.strip()):      # "12 x 5", "1 triệu 2"
                vai = t["vai"] = "la"
        ra.append({"ma": f"s{len(ra) + 1}", "chu": " ".join(s[a - am:i].split()), "vai": vai, "so": ("-" if am else "") + (m["so"] or ""),
                   "dv": docgia._DON_VI[docgia.bo_dau(m["dv"])] if m["dv"] else 1, "tien": tien, "_cuoi": i, "_ngay": m["ngay"]})
    return [{k: v for k, v in x.items() if k != "_cuoi"} for x in ra]


def cum_gui(cum: list[dict]) -> dict:
    """Phần `cum` của đề gửi AI."""
    return {x["ma"]: x["chu"] for x in cum}


def so_tran(x: dict) -> bool:
    """Số tiền gõ không kèm đơn vị, không kèm loại tiền ("90"): chỉ hiểu được 01 cách khi cột ghi đủ. "90 nghìn", "90 MYR" thì đã rõ."""
    return x["dv"] == 1 and not x["tien"]


def doc_gia(x: dict, truong: str, tien: str | None, he_so: int = 1) -> Decimal | None:
    """Giá trị đầy đủ của 01 cụm cho 01 chỉ số; None = có 02 cách đọc, hoặc không hợp với chỉ số đó."""
    la_tien, nguyen = truong in TIEN, truong in NGUYEN
    if x["vai"] or x["tien"] and (not la_tien or x["tien"] == "?" or tien and x["tien"] != tien) or la_tien and he_so != 1 and so_tran(x):
        return None
    tien = tien or x["tien"]
    o = (x["so"], "chu", None)
    v, ly, _ = docgia.CotSo([o], nguyen=x["dv"] == 1 and (nguyen or la_tien and docgia.SO_LE.get(tien, 2) == 0)).doc(o)
    if v is None or ly:
        return None
    v *= x["dv"]
    le = docgia.SO_LE.get(tien, 2) if la_tien else 0 if nguyen else 2
    return v if v.scaleb(le) == v.scaleb(le).to_integral_value() else None


# ------------------------------------------------------------------ 2. đọc câu trả lời của AI
class _Sai(Exception):
    pass


def _that(s, pv: dict, cho: str) -> str:
    """Chữ AI chép, bí danh đổi ra chữ thật."""
    if not isinstance(s, str) or not s.strip() or len(s) > GOC_TOIDA:
        raise _Sai(f"{cho}: phải là chữ")
    if bannhin.CHE in s or any(not pv["bi_danh"].get(m[0]) for m in bannhin.MAU_BI_DANH.finditer(s)):
        raise _Sai(f"{cho}: có phần đã che hoặc mã che lạ")
    return bannhin.MAU_BI_DANH.sub(lambda m: pv["bi_danh"][m[0]], s)


def _trong(x, ds, cho: str):
    if isinstance(x, bool) or not isinstance(x, (str, int)) or x not in ds:
        raise _Sai(f"{cho}: không nằm trong danh sách cho phép")
    return x


def _doc_cho(x, duoc, pv: dict, cho: str) -> dict:
    if not isinstance(x, dict) or not set(x) <= set(duoc):
        raise _Sai(f"{cho}: chỉ gồm các trường {', '.join(duoc)}")
    ra = {}
    if "trang" in x:
        ra["trang"] = _trong(pv["bi_danh"].get(x["trang"], x["trang"]) if isinstance(x["trang"], str) else None, pv["trang"], f"{cho}.trang")
    if "ten" in x:
        ra["ten"] = _trong(_that(x["ten"], pv, f"{cho}.ten"), {d["ten"] for d in pv["dong"] if d["ten"]}, f"{cho}.ten")
    for f in ("tu", "den"):
        if f in x:
            if not isinstance(x[f], str) or not _NGAY.fullmatch(x[f]):
                raise _Sai(f"{cho}.{f}: phải là ngày YYYY-MM-DD")
            ra[f] = x[f]
    if "hang" in x:
        if not isinstance(x["hang"], list) or not x["hang"] or any(not isinstance(y, list) or len(y) != 2 or any(type(z) is not int or z < 1 for z in y) for y in x["hang"]):
            raise _Sai(f"{cho}.hang: phải là danh sách [từ, đến]")
        ra["hang"] = [list(y) for y in x["hang"]]
    if "cot" in x:          # chữ cột, hoặc tên chỉ số ghi theo hàng
        cot = _that(x["cot"], pv, f"{cho}.cot")
        if not re.fullmatch(r"[A-Z]{1,3}", cot) and not any(cot in (t.get("nhan") or ()) for t in pv["trang"].values()):
            raise _Sai(f"{cho}.cot: phải là chữ cột, hoặc đúng tên chỉ số ghi trong tệp")
        ra["cot"] = cot
    if "con_lai" in x:
        if x["con_lai"] is not True or set(x) - {"con_lai", "trang"}:
            raise _Sai(f"{cho}.con_lai: phải là true, chỉ đi cùng trang")
        ra["con_lai"] = True
    return ra


def _doc_mot(x, cum: list[dict], pv: dict, cho: str) -> dict:
    if not isinstance(x, dict) or not isinstance(x.get("ma"), str) or x["ma"] not in THAOTAC:
        raise _Sai(f"{cho}: ma không có trong bảng")
    ma = x["ma"]
    can, khac, duoc = THAOTAC[ma]
    can = ("ma", *can, *(() if duoc is None else ("cho",)))
    if "cot" in x and "cot" in (duoc or ()) and isinstance(x.get("cho"), dict) and x["cho"].get("cot", x["cot"]) == x["cot"]:          # AI ghi `cot` cạnh `cho` thay vì trong `cho`: vẫn là 01 cột đó
        x = {k: v for k, v in x.items() if k != "cot"} | {"cho": x["cho"] | {"cot": x["cot"]}}
    if not set(can) <= set(x) or not set(x) <= {*can, *khac}:
        raise _Sai(f"{cho}: thừa hoặc thiếu trường")
    ra = {"ma": ma} | ({} if duoc is None else {"cho": _doc_cho(x["cho"], duoc, pv, f"{cho}.cho")})
    if ma == "chon":
        ra["chon"] = _trong(x["chon"], [y for y in pv["chon"] or () if y not in KHONG_CHON], f"{cho}.chon")
    elif ma == "phan_la":
        ra["loai"] = _trong(x["loai"], (*cachtach.KHUON, *cachtach.KHUON_KHAC), f"{cho}.loai")
    elif ma == "nghia_cot":
        if not isinstance(x["cot"], str) or not re.fullmatch(r"[A-Z]{1,3}", x["cot"]):
            raise _Sai(f"{cho}.cot: phải là chữ cột")
        trang = [ra["cho"]["trang"]] if "trang" in ra["cho"] else pv["phan"]
        khuon = {b["khuon"] for b in (pv.get("bang") or {}).values() if b["trang"] in trang and x["cot"] in b["cot"]} & {*cachtach.KHUON} or {pv["trang"][t]["khuon"] for t in trang}          # loại của bảng có cột đó
        truong = {f for m in khuon for k in cachtach.KHUON.get(m, ("", (), ()))[1:] for f in k}
        truong |= {*QC} if truong & {*QC} else set()
        ra |= {"cot": x["cot"], "truong": _trong(x["truong"], {*truong, "tien_ma", "khong_dung"}, f"{cho}.truong")}
    elif ma == "cach_doc":
        duoc = {"tien": _TIEN_MA, "he_so": cachtach.HE_SO, "kieu_so": ("my", "chau_au"), "thu_tu": ("dm", "md"), "nam": range(2000, 2101), "ky_dai": ("ngay", "tuan_dau", "tuan_cuoi", "thang")}
        co = [f for f in duoc if f in x]
        if not co or set(ra["cho"]) - {"trang"} and not set(co) <= {"tien", "he_so", "ky_dai"} or "cot" in ra["cho"] and co != ["he_so"]:
            raise _Sai(f"{cho}: phải có ít nhất 01 cách đọc; chỉ tien, he_so, ky_dai được áp riêng cho 01 shop, vài ngày, vài hàng; chỉ he_so được áp riêng cho 01 cột")
        ra |= {f: _trong(x[f], duoc[f], f"{cho}.{f}") for f in co}
    elif ma == "shop":
        ra["shop"] = _that(x["shop"], pv, f"{cho}.shop")
    elif ma == "dien_trong":
        f = _trong(x["truong"], ("shop", "ngay"), f"{cho}.truong")
        if len(co := [k for k in khac if k in x]) != 1 or co[0] not in ("theo_tren", f) or co[0] == "theo_tren" and x["theo_tren"] is not True:
            raise _Sai(f"{cho}: phải có đúng 01 trong theo_tren, {f}")
        if co[0] == "ngay" and (not isinstance(x["ngay"], str) or not _NGAY.fullmatch(x["ngay"])):
            raise _Sai(f"{cho}.ngay: phải là ngày YYYY-MM-DD")
        ra |= {"truong": f, co[0]: _that(x["shop"], pv, f"{cho}.shop") if co[0] == "shop" else x[co[0]]}
    elif ma == "hang":
        if not isinstance(x["lay"], bool):
            raise _Sai(f"{cho}.lay: phải là true hoặc false")
        ra["lay"] = x["lay"]
    elif ma in ("so", "lay_so_tep") and "truong" in x:
        ra["truong"] = _trong(x["truong"], CHI_SO, f"{cho}.truong")
    elif ma == "de_cho" and "ly" in x:         # khoản phần mềm chưa có chỗ ghi; không có `ly` là đang chờ xác nhận
        ra["ly"] = _trong(x["ly"], ("chua_co_cho",), f"{cho}.ly")
    if ma == "so":
        ra["cum"] = _trong(x["cum"], [y["ma"] for y in cum], f"{cho}.cum")
    return ra


_MA_LINK = re.compile(r"</?[a-z!]|https?:|www\.|\]\(", re.I)


def _chu_hoi(x, pv: dict, dai: int, cho: str) -> str:
    """Chữ AI viết cho người nạp đọc: 01 dòng chữ thuần, bí danh đổi ra chữ thật. Trống, quá dài, có thẻ, có đường dẫn, còn bí danh lạ là sai khuôn, không cắt bớt."""
    s = cachtach.hien(" ".join(congai._RE_DIEU_KHIEN.sub(" ", x).split()), pv["bi_danh"], pv.get("kin") or {}) if isinstance(x, str) else ""
    if not 1 <= len(s) <= dai:
        raise _Sai(f"{cho}: phải là chữ, từ 01 tới {dai} ký tự")
    if _MA_LINK.search(s):
        raise _Sai(f"{cho}: chữ thuần, không thẻ, không đường dẫn")
    if bannhin.CHE in s or any(m[0] not in pv["bi_danh"] for m in bannhin.MAU_BI_DANH.finditer(s)):
        raise _Sai(f"{cho}: có phần đã che hoặc mã che lạ")
    return s


def _doc_hoi(x, pv: dict) -> dict:
    """{"cau", "goi_y", "chua_ro_them"}: câu AI hỏi tiếp người nạp."""
    if not isinstance(x, dict) or "cau" not in x or not set(x) <= {"cau", "goi_y", "chua_ro_them"}:
        raise _Sai("hoi_them: phải có cau, goi_y, chua_ro_them, không trường nào khác")
    y = x.get("goi_y", [])
    if not isinstance(y, list) or len(y) > GOI_Y_SO or not isinstance(x.get("chua_ro_them", False), bool):
        raise _Sai(f"hoi_them: goi_y là danh sách tối đa {GOI_Y_SO:02d} chữ, chua_ro_them là true hoặc false")
    return {"cau": _chu_hoi(x["cau"], pv, HOI_DAI, "hoi_them.cau"), "goi_y": [*dict.fromkeys(_chu_hoi(s, pv, GOI_Y_DAI, f"hoi_them.goi_y[{i}]") for i, s in enumerate(y, 1))],
            "chua_ro_them": x.get("chua_ro_them", False)}


def doc(chu, cum: list[dict], pv: dict) -> tuple[list[dict] | dict | None, list[str]]:
    """Câu trả lời của AI → (các thao tác đúng khuôn, bí danh đã đổi ra chữ thật; []), (câu hỏi tiếp {cau, goi_y, chua_ro_them}; []) hoặc (None, danh sách lỗi để AI viết lại).
    Lỗi chỉ nêu vị trí, không chép chữ của AI."""
    try:
        tra = cachtach.doc_json(chu)
    except cachtach.TraLoiHong as e:
        return None, [str(e)]
    if set(tra) == {"hoi_them"}:
        try:
            return _doc_hoi(tra["hoi_them"], pv), []
        except _Sai as e:
            return None, [str(e)]
    ds = tra.get("thaotac")
    if set(tra) != {"thaotac"} or not isinstance(ds, list) or not 1 <= len(ds) <= THAOTAC_TOIDA:
        return None, [f'phải có đúng 01 danh sách "thaotac", từ 01 tới {THAOTAC_TOIDA} mục, hoặc đúng 01 "hoi_them"']
    ra, loi = [], []
    for i, x in enumerate(ds, 1):
        try:
            ra.append(_doc_mot(x, cum, pv, f"thaotac[{i}]"))
        except _Sai as e:
            loi.append(str(e))
    return (None, loi[:cachtach.LYDO_TOIDA]) if loi else (ra, [])


# ------------------------------------------------------------------ 3. đối chiếu với tệp, với câu gõ
class _Hoi(Exception):
    """01 ý không khớp tệp, hoặc chưa chắc: loại (`HOI`) và lý do bằng chữ cho AI."""
    def __init__(self, ma: str, ly: str | None = None, ten: list[str] | None = None, trong: int = 0):
        super().__init__(ma)
        self.ma, self.ly, self.ten, self.trong = ma, ly or LY[ma], ten, trong          # `ten`: các tên shop trong tệp, câu gõ chưa nói là shop nào; `trong`: số hàng trống tên shop


TRONG = "hàng trống tên shop"          # QĐ1053


_TAT_CA = re.compile(r"(?<![^\W_])(ca|tat ca|toan bo)(?![^\W_])", re.I)          # câu đáp "cả 2", "cả hai shop", "tất cả"


_THU_TU = re.compile(r"(?<![^\W_])((cai|shop|ten) (dau|cuoi)|dau tien|cuoi cung|thu (nhat|hai|ba|bon|tu|\d+)|so \d+)(?![^\W_])|^\W*\d+\W*$", re.I)          # "cái đầu", "thứ 2", "2"
_CHU_CHUNG = {"shop", "tiem", "cua", "hang", "store"}


def chi_ra(chu: str, x: str, ten: list[str]) -> bool:
    """Câu đáp có chỉ ra shop `x` không: nêu tên, chữ chỉ tên đó có ("B" của "Shop B"), theo thứ tự, hoặc "cả 2"."""
    tu = lambda y: set(re.findall(r"[^\W_]+", docgia.bo_dau(y).lower()))
    rieng = tu(x) - _CHU_CHUNG - set().union(*(tu(y) for y in ten if y != x))
    return bool(neu_ten(chu, [x]) or rieng & tu(chu) or any(y.search(docgia.bo_dau(chu)) for y in (_THU_TU, _TAT_CA)))


def ten_hoi(x: str) -> str:
    return x if x == TRONG else f"“{x}”"


def neu_ten(chu: str, ten: list[str]) -> list[str]:
    """Các tên trong `ten` có nêu trong `chu`, không kể dấu, hoa thường; "Tiệm X 2" không phải nêu "Tiệm X"."""
    co = {x for _, _, x in _vung_ten(docgia.bo_dau(chu), map(docgia.bo_dau, ten))}
    return [x for x in ten if docgia.bo_dau(x) in co]


def hoi_shop(ten: list[str], trong: int = 0) -> dict:
    """Câu máy tự hỏi khi câu gõ gán shop mà phần được nói tới có từ 02 tên shop (QĐ1053, KT-0129-200). `trong` = số hàng trống tên shop."""
    dau, du = [f"{trong:02d} {x}" if x == TRONG else ten_hoi(x) for x in ten[:GOI_Y_SO]], len(ten) - GOI_Y_SO
    dau += [f"{du:02d} shop khác"] if du > 0 else []
    return {"cau": f"Câu này nói về {', '.join(dau[:-1])} hay {dau[-1]}?", "goi_y": [x.capitalize() if x == TRONG else x for x in ten[:GOI_Y_SO]]}


def _ngay_that(s: str) -> str:
    try:
        return date.fromisoformat(s).isoformat()
    except ValueError:
        raise _Hoi("ngay") from None


def _khoa(d: dict) -> tuple:
    return d["trang"], d["hang"], d["nhom"]


def bang_dong(pv: dict, d: dict) -> dict:
    """Bảng chứa dòng `d`: cột nào là số gì, đơn vị, tên chỉ số theo hàng. 01 trang tính có thể có nhiều bảng, câu gõ về bảng nào thì đối chiếu với bảng đó (QĐ915)."""
    return (pv.get("bang") or {}).get(d.get("bang")) or pv["trang"][d["trang"]]


def _theo_dong(x: dict) -> bool:
    """Thao tác áp cho từng dòng, không phải cho cả cột, cả phần."""
    return set(THAOTAC[x["ma"]][2] or ()) >= {*_CHO}


class _Kiem:
    def __init__(self, goc: str, cum: list[dict], pv: dict):
        self.goc, self.cum, self.pv = unicodedata.normalize("NFC", goc), cum, pv
        self.nhieu_trang = pv["chon"] is None or bool(pv.get("cung"))            # 01 cột nói cho nhiều trang: "Sửa cách hiểu", hoặc câu trùng ở nhiều trang
        self.dong = [d for d in pv["dong"] if d["hoi"]]
        self.them = [d for d in pv["dong"] if d.get("them")]          # hàng câu hỏi không giữ vì câu gõ trước đã bỏ, để chờ ở đó: chỉ nhận khi nêu đúng hàng, đúng ngày
        self.cua: dict[tuple, dict] = {}       # dòng → {việc: (giá trị, có nêu ngày)}: mọi điều câu gõ nói về dòng đó
        self.nhan: dict[tuple, str] = {}       # số hàng, số ngày AI trả → cụm số đã nhận
        self.he_so: dict[tuple, int] = {}      # (dòng, trường tiền | None = mọi trường) → đơn vị câu gõ này nói

    # ---- dòng nào
    def lay(self, cho: dict, ca_da: bool = False, ca_nhom: bool = False, ca_bo: bool = False) -> list[dict]:
        """`da` = dòng câu gõ trước đã nói tới: chỉ đổi khi câu này nêu đúng ngày, đúng hàng; `ca_da` = tính cả các dòng đó; `ca_bo` = tính cả dòng đã bỏ, đã để chờ
        ("lấy lại các hàng đã bỏ"). `ca_nhom`: xem `_theo_hang`."""
        t = cho.get("trang")
        if t is not None and t not in self.pv["phan"]:
            raise _Hoi("dong")
        het = not any(t in (None, d["trang"]) and cho.get("ten") in (None, d["ten"]) and not d.get("da") for d in self.dong)          # phần được nói tới đang chờ, đã bỏ hết: câu này nói về chính phần đó
        ds = [d for d in (*self.dong, *(self.them if {"hang", "tu", "den"} & set(cho) else ())) if t in (None, d["trang"]) and (ca_da or not d.get("da") or ca_bo and d.get("bo") or het and d.get("nam") or {"hang", "tu", "den"} & set(cho))]
        if cho.get("con_lai"):
            ds = [d for d in ds if _khoa(d) not in self.cua]
        if "hang" in cho:
            ds = self._theo_hang(cho["hang"], ds, ca_nhom)
        if "ten" in cho:
            ds = [d for d in ds if d["ten"] == cho["ten"]]
        if not ds:
            raise _Hoi("dong")
        if "tu" in cho or "den" in cho:
            tu, den = _ngay_that(cho.get("tu", "0001-01-01")), _ngay_that(cho.get("den", "9999-12-31"))
            ds = [d for d in ds if tu <= den and d["ngay"] and (k := docgia.dau_cuoi(d["ngay"])) and tu <= k[0] and k[1] <= den]
            if not ds:
                raise _Hoi("ngay")
        return ds

    def _mot_shop(self, cho: dict, tru: dict, dich: str) -> list[dict] | None:
        """Câu gõ gán shop `dich` mà không nêu tên shop trong tệp (AI tự thêm `ten` cũng là không nêu): phần được nói tới có từ 02 tên shop thì hỏi lại, kể cả khi shop kia đang chờ,
        đã bỏ. Nêu đủ các tên, hoặc đáp câu hỏi đó bằng "cả 2" thì lấy lần lượt từng tên (→ các dòng), gồm cả shop đang chờ; đáp "cái đầu" thì theo tên AI hiểu."""
        ds = self.lay({k: v for k, v in cho.items() if k not in ("con_lai", "ten")}, True)
        ds.sort(key=lambda d: (d["trang"], d["hang"], str(d["nhom"] or "")))
        ten = [*dict.fromkeys(d["ten"] or TRONG for d in ds if _khoa(d) not in tru and (d["ten"] or d["ngay"]))]          # hàng tổng, hàng chưa đọc được: không có cả hai
        if len(ten) < 2:
            return None
        hoi = (self.pv.get("ai_hoi") or ("",))[-1]
        dap = sum(ten_hoi(x) in hoi for x in ten) >= min(len(ten), GOI_Y_SO)
        chu = self.goc.rsplit("\n", 1)[-1] if dap else self.goc
        neu, het = neu_ten(chu, ten), dap and bool(_TAT_CA.search(docgia.bo_dau(chu)))
        if "ten" in cho and (cho["ten"] in neu or dap and not neu and (het or not neu_ten(chu, [dich]) and chi_ra(chu, cho["ten"], ten))):
            return None
        if "ten" not in cho and (het and not neu or {*ten} - {dich} <= {*neu}):
            tung = lambda t: [d for d in ds if (d["ten"] or TRONG) == t and _khoa(d) not in tru]
            return [d for t in ten for d in ([d for d in tung(t) if not d.get("da")] or tung(t))]
        raise _Hoi("shop", f"{LY['shop']}: tệp có {', '.join(map(ten_hoi, ten))}; mỗi shop 01 thao tác, nêu cho.ten" + (f"; {TRONG} thì dùng dien_trong" if TRONG in ten else ""), ten,
                   len({(d["trang"], d["hang"]) for d in ds if not d["ten"] and d["ngay"] and _khoa(d) not in tru}))

    def _theo_hang(self, khoang: list, ds: list[dict], ca_nhom: bool) -> list[dict]:
        """`ca_nhom`: bảng mỗi chỉ số 01 hàng, nêu hàng nào của dòng cũng là dòng đó."""
        trong = lambda r: any(a <= r <= b for a, b in khoang)
        cac = lambda d: (d["hang"], *(d.get("hang_nhom") or () if ca_nhom else ()))
        co_ = lambda d: any(map(trong, cac(d)))
        trang = {d["trang"] for d in ds if co_(d)}
        if len(trang) != 1:                                            # không dòng nào, hoặc nhiều trang cùng có số hàng đó
            raise _Hoi("dong")
        co = sorted({*self.pv["trang"][trang := trang.pop()]["hang"], *(r for d in ds if d["trang"] == trang for r in cac(d))})
        if any(a > b or b > co[-1] or not any(a <= r <= b for r in co) for a, b in khoang):
            raise _Hoi("dong")
        bang = {d.get("bang") for d in ds if d["trang"] == trang and co_(d)}
        if any(d["trang"] == trang and d.get("bang") in bang and trong(d["hang"]) and not d["hoi"] and not d.get("them") for d in self.pv["dong"]):       # hàng của chính bảng đó mà thuộc câu hỏi khác
            raise _Hoi("dong")
        return [d for d in ds if d["trang"] == trang and co_(d)]

    def dat(self, ds: list[dict], viec, gt, cho: dict) -> None:
        """Ghi nhớ điều câu gõ nói về từng dòng; 02 điều trái nhau thì hỏi lại."""
        co_ngay = "tu" in cho or "den" in cho
        for d in ds:
            c = self.cua.setdefault(_khoa(d), {})
            if viec in c and c[viec][0] != gt:
                if viec == "shop" and co_ngay and c[viec][1]:
                    cu, ten = c[viec][0], {s["ma"]: s["ten"] for s in self.pv["shop"]}
                    k = self.khoang([y for y in ds if (self.cua.get(_khoa(y)) or {}).get(viec, (None,))[0] == cu])
                    raise _Hoi("ngay", f"ngày {k['tu']} tới {k['den']} được nói là của cả “{ten[cu]}” và “{ten[gt]}”")
                raise _Hoi("dong")
            c[viec] = (gt, co_ngay)
            # bỏ hàng, để chờ đi cùng shop thì xét ở `trai_nhau`; đi cùng số gõ thay thì trái nhau
            if len(c) > 1 and ("lay_so_tep" in c or ("de_cho" in c or c.get("hang", (True,))[0] is False) and ({"de_cho", "hang"} <= set(c) or any(isinstance(v, tuple) for v in c))):
                raise _Hoi("dong")

    @staticmethod
    def trai_nhau(ds: list[dict], ap: list[dict]) -> None:
        """Bỏ hàng, để chờ hẹp hơn ý kia thì thắng ở đúng các dòng đó ("đều là Shop A, ngày 16 thì bỏ"); phủ hết các dòng của ý kia thì 02 ý trái nhau, hỏi lại."""
        dong = [(x["ma"] == "de_cho" or x["ma"] == "hang" and not x["lay"], {_khoa(d) for d in a["dong"]}) for x, a in zip(ds, ap) if _theo_dong(x) and "cot" not in x["cho"] and a["dong"]]
        if any(bo and not khac and y <= b for bo, b in dong for khac, y in dong):
            raise _Hoi("dong")

    @staticmethod
    def khoang(ds: list[dict]) -> dict:
        """Ngày đầu, ngày cuối của các dòng."""
        k = [x for d in ds if d["ngay"] and (x := docgia.dau_cuoi(d["ngay"]))]
        return {"tu": min(a for a, _ in k), "den": max(b for _, b in k)} if k else {"tu": None, "den": None}

    # ---- shop
    def shop(self, chu: str) -> dict:
        """Chữ chỉ shop phải có trong câu gõ, hoặc trong câu AI hỏi mà người nạp vừa đáp ("Kho X là Shop B phải không?" – "đúng"), không phải phần đầu của 01 tên dài hơn;
        khớp cả tên, không thì đúng 01 shop có đủ các từ đó."""
        ten = [s["ten"] for s in self.pv["shop"]]
        noi = [(s, [(a, b) for a, b, x in _vung_ten(s, ten) if len(x) > len(chu)]) for s in (self.goc, *(unicodedata.normalize("NFC", y) for y in self.pv.get("ai_hoi") or ()))]
        gon, chuan = docgia.bo_dau(chu), lambda s: " ".join(unicodedata.normalize("NFC", s).split()).casefold()
        if not any(not any(a <= x and y <= b for a, b in dai) for s, dai in noi for x, y in _tim(s, chu)):
            raise _Hoi("shop", f"“{chu}” không phải đúng chữ chỉ shop trong câu gõ")
        for so in (chuan, docgia.bo_dau):
            if ra := [s for s in self.pv["shop"] if so(s["ten"]) == so(chu)]:
                break
        else:
            tu = set(re.findall(r"[^\W_]+", gon))
            ra = [s for s in self.pv["shop"] if tu and tu <= set(re.findall(r"[^\W_]+", docgia.bo_dau(s["ten"])))]
        if len(ra) != 1:
            raise _Hoi("shop", f"“{chu}” khớp nhiều shop: " + ", ".join(f"“{s['ten']}”" for s in ra[:SHOP_NEU]) + (" …" if len(ra) > SHOP_NEU else "") if ra else f"không shop đang khai nào khớp “{chu}”")
        return ra[0]

    # ---- trang tính, cột
    def trang(self, cho: dict) -> list[str]:
        if "trang" in cho and cho["trang"] not in self.pv["phan"]:
            raise _Hoi("dong")
        return [cho["trang"]] if "trang" in cho else list(self.pv["phan"])

    def _cot_trang(self, x: dict) -> dict[str, str]:
        """{trang: cột} mà câu gõ nói tới. "Sửa cách hiểu" 01 hàng gộp nhiều trang tính: mỗi trang lấy cột cùng tên đó, kể cả khi đứng ở vị trí khác."""
        cot = {t: self.pv["trang"][t]["cot"] for t in self.trang(x["cho"])}
        co = {t: x["cot"] for t in cot if x["cot"] in cot[t]}
        if self.pv["chon"] is not None or len(cot) == 1 or not co:
            return co
        ten = cot[next(iter(co))][x["cot"]]
        cung = {t: [c for c, s in y.items() if s == ten] for t, y in cot.items()}
        return {t: ds[0] for t, ds in cung.items()} if ten and all(len(ds) == 1 for ds in cung.values()) else {}

    def bang(self, t: str) -> list[dict]:
        """Các bảng ở trang `t` mà câu đang hỏi có dòng."""
        ds = [d for d in self.dong if d["trang"] == t] or [{"trang": t}]
        return list({id(b): b for b in (bang_dong(self.pv, d) for d in ds)}.values())

    def cot_dv(self, x: dict) -> dict[str, str]:
        """{trang: khóa cột} mà đơn vị gõ nói tới: đúng 01 cột tiền, hoặc đúng 01 tên chỉ số ở bảng ghi tên chỉ số theo hàng."""
        cot, ra = x["cho"]["cot"], {}
        for t in self.trang(x["cho"]):
            if any(cot in (b.get("nhan") or {}) for b in self.bang(t)):
                ra[t] = f"nhãn {cot}"
        if not ra:
            ra = {t: c for t, c in self._cot_trang({"cho": x["cho"], "cot": cot}).items() if any(b["truong"].get(c) in (*TIEN, "?") and not b.get("nhan") for b in self.bang(t))}
        if not ra or len(ra) > 1 and not self.nhieu_trang:
            raise _Hoi("cot")
        return ra

    def nghia_cot(self, ds: list[dict]) -> dict[int, dict[str, str]]:
        """Mỗi cột 01 nghĩa, 01 số không lấy từ 02 cột (kể cả cột đang lấy mà câu gõ không nói tới)."""
        ra, moi = {}, {}
        for i, x in enumerate(ds):
            if x["ma"] != "nghia_cot":
                continue
            cot = self._cot_trang(x)
            if not cot or len(cot) > 1 and not self.nhieu_trang or any(moi.setdefault(y, x["truong"]) != x["truong"] for y in cot.items()):
                raise _Hoi("cot")
            ra[i] = cot
        for t in {t for t, _ in moi}:
            doi = {c: f for (u, c), f in moi.items() if u == t}
            cac = self.bang(t)
            khac = {c for b in (self.pv.get("bang") or {}).values() if b["trang"] == t for c in b["cot"]} - {c for b in cac for c in b["cot"]}
            if khac & set(doi):          # cột của bảng khác, ngoài phần đang hỏi
                raise _Hoi("cot")
            for b in cac:
                truong = [f for f in (b["truong"] | {c: f for c, f in doi.items() if c in b["cot"] or len(cac) == 1}).values() if f not in ("khong_dung", "tuan")]
                if len(set(truong)) < len(truong):
                    raise _Hoi("cot")
        return ra

    # ---- cụm số đã là số hàng, số ngày
    def nhan_cum(self, loai: str, gt: str | int) -> None:
        so = lambda x: int(x["so"]) if x["so"].isdigit() else None
        if loai == "ngay":
            d = date.fromisoformat(gt)

            def khop(x):
                if x["_ngay"]:
                    n = [int(y) for y in re.split(r"[-/.]", x["_ngay"])]
                    return (n[2], n[1]) == (d.day, d.month) if n[0] > 31 and len(n) == 3 else (n[0], n[1]) == (d.day, d.month)
                return so(x) == d.day
        else:
            khop = lambda x: so(x) == gt
        ds, da = [x for x in self.cum if khop(x)], set(self.nhan.values())
        chon = [x for x in ds if x["vai"] == loai and x["ma"] not in da] or [x for x in ds if x["vai"] == loai or x["ma"] in da] or ds
        if chon and (loai, gt) not in self.nhan:
            self.nhan[loai, gt] = chon[0]["ma"]

    # ---- cả câu
    def chay(self, ds: list[dict]) -> dict:
        loi: dict[str, list] = {}
        ten: list = []

        def thu(f, *a, i=None):
            try:
                return f(*a)
            except _Hoi as e:
                ten.append(e.ten and {"ten": e.ten, "trong": e.trong})
                loi.setdefault(e.ma, []).append(e.ly if i is None else f"thaotac[{i + 1}] ({ds[i]['ma']}): {e.ly}")
        ap = [{"dong": [], "trang": []} for _ in ds]
        thu(self._ca_phan, ds, ap)
        for con_lai in (False, True):
            truoc = dict.fromkeys(self.cua)      # các thao tác "còn lại" cùng tính trên phần chưa thao tác nào nói tới
            for i, x in enumerate(ds):
                if _theo_dong(x) and x["cho"].get("con_lai", False) is con_lai:
                    if con_lai:
                        giu, self.cua = self.cua, truoc
                        dong = thu(self.lay, x["cho"], i=i)
                        self.cua = giu
                    else:
                        dong = thu(self.lay, x["cho"], x["ma"] == "lay_so_tep", x["ma"] in ("so", "lay_so_tep"), x["ma"] == "hang" and x["lay"], i=i)
                    if dong and x["ma"] == "shop":
                        dong = thu(self._mot_shop, x["cho"], truoc if con_lai else {}, x["shop"], i=i) or dong
                    if dong:
                        thu(self._mot, x, ap[i], dong, i=i)
        thu(self.trai_nhau, ds, ap)
        for i, x in enumerate(ds):
            for a, b in x.get("cho", {}).get("hang", ()):
                self.nhan_cum("hang", a)
                self.nhan_cum("hang", b)
            for f in (x.get("cho", {}).get("tu"), x.get("cho", {}).get("den"), x.get("ngay")):
                if f and thu(_ngay_that, f, i=i):
                    self.nhan_cum("ngay", f)
        for i, x in enumerate(ds):
            if x["ma"] == "so" and ap[i]["dong"]:
                thu(self._so, x, ap[i], i=i)
        if co := [m for m in HOI if m in loi]:
            return {"hieu": [], "hoi": {"ma": co[0], "ly": [*dict.fromkeys(y for m in co for y in loi[m])]} | (ten[0] if all(ten) else {}), "ap": []}
        for i, x in enumerate(ds):
            if x["ma"] == "chon":
                ap[i]["dong"] = [d for d in self.dong if _khoa(d) not in self.cua and not d.get("da")]
        hieu = [self._hieu(x, a) for x, a in zip(ds, ap)]
        for x, a in zip(ds, ap):              # "còn lại là Shop A, bỏ ngày 16": ngày 16 cũng là Shop A, sau này lấy lại thì không phải hỏi
            if x["ma"] == "shop" and x["cho"].get("con_lai"):
                a["dong"] = [*a["dong"], *(d for d in self.dong if d["trang"] in (x["cho"].get("trang"), d["trang"] if "trang" not in x["cho"] else None) and self._chi_bo(d))]
        return {"hieu": hieu, "hoi": None, "ap": [a | {"dong": [_khoa(d) for d in a["dong"]]} for a in ap]}

    def _chi_bo(self, d: dict) -> bool:
        c = self.cua.get(_khoa(d)) or {}
        return set(c) == {"de_cho"} or set(c) == {"hang"} and c["hang"][0] is False

    def _ca_phan(self, ds: list[dict], ap: list[dict]) -> None:
        """Thao tác cho cả trang tính, cả câu hỏi."""
        for i, cot in self.nghia_cot(ds).items():
            ap[i] |= {"trang": [*cot], "cot": cot}
        if len({x["chon"] for x in ds if x["ma"] == "chon"}) > 1:
            raise _Hoi("dong")
        da: dict[tuple, object] = {}
        for i, x in enumerate(ds):
            if x["ma"] in ("phan_la", "cach_doc"):
                ap[i]["trang"] = self.trang(x["cho"])
                for t in ap[i]["trang"]:
                    for f in set(x) - {"ma", "cho"}:
                        if da.setdefault((t, str({k: v for k, v in x["cho"].items() if k != "trang"}), f), x[f]) != x[f]:
                            raise _Hoi("dong")
            if x["ma"] in ("phan_la", "cach_doc", "nghia_cot"):
                hep = {"hang", "tu", "den"} & set(x["cho"])
                ap[i]["dong"] = self.lay(x["cho"]) if hep else [d for d in self.dong if d["trang"] in ap[i]["trang"] and x["cho"].get("ten") in (None, d["ten"])]
                nhan = lambda d: (bang_dong(self.pv, d).get("nhan") or {}).get(c[5:]) if (c := ap[i]["cot"][d["trang"]]).startswith("nhãn ") else bang_dong(self.pv, d)["truong"].get(c)
                if "cot" in x["cho"]:
                    ap[i]["cot"] = self.cot_dv(x)
                    ap[i]["dong"] = [d for d in ap[i]["dong"] if d["trang"] in ap[i]["cot"] and nhan(d) is not None]
                truong = lambda d: [nhan(d)] if "cot" in x["cho"] else [None] if self.pv.get("cot_hoi") is None else self.pv["cot_hoi"]
                self.he_so.update({(_khoa(d), f): x["he_so"] for d in ap[i]["dong"] for f in truong(d)} if "he_so" in x else {})

    def _mot(self, x: dict, ap: dict, ds: list[dict]) -> None:
        ma, cho = x["ma"], x["cho"]
        cot = lambda d: set(bang_dong(self.pv, d)["truong"].values())
        chiso = lambda d: set(bang_dong(self.pv, d).get("chiso_hang") or ())
        if ma == "shop" or ma == "dien_trong" and "shop" in x:
            ap["shop"] = self.shop(x["shop"])
        if ma == "dien_trong":
            if "ngay" in x:
                if not _ngay_that(x["ngay"]).startswith("20"):
                    raise _Hoi("ngay")
            ds = [d for d in ds if not d["ten" if x["truong"] == "shop" else "ngay"]]       # chỉ điền ô đang trống
            viec, gt = x["truong"], ap["shop"]["ma"] if "shop" in ap else x.get("ngay", "theo_tren")
        elif ma == "shop":
            viec, gt = "shop", ap["shop"]["ma"]
        elif ma == "hang":
            viec, gt = "hang", x["lay"]
        elif ma in ("lay_tong_loai", "lay_cot_tong"):
            if any(not cot(d) & set(QC[:2]) or ma == "lay_cot_tong" and QC[2] not in cot(d) for d in ds):
                raise _Hoi("cot")
            viec, gt = "quangcao", ma
        elif ma == "so":
            if len(ds) != 1:
                raise _Hoi("dong")
            if x["truong"] not in cot(ds[0]) | chiso(ds[0]):
                raise _Hoi("cot")
            viec, gt = ("so", x["truong"]), x["cum"]
        elif ma == "lay_so_tep":
            f = {x["truong"]} if "truong" in x else set(CHI_SO)          # không có số gõ ở tệp này: số sửa tay của lô trước nhường số trong tệp (QĐ1003)
            ds = [d for d in ds if f & set(d.get("sua_tay") or ())] or [d for d in ds if f & (cot(d) | chiso(d))]
            viec, gt = ("so", x["truong"]) if "truong" in x else "lay_so_tep", "tep"
        elif "cot" in cho:          # chỉ 01 cột chờ: số gõ ở cột khác cùng dòng vẫn nhận, ở chính cột đó thì trái nhau
            viec, gt = ("so", bang_dong(self.pv, ds[0])["truong"].get(cho["cot"], cho["cot"])), "cho"
        else:
            viec, gt = "de_cho", True
        if not ds:
            raise _Hoi("dong")
        self.dat(ds, viec, gt, cho)
        ap["dong"] = ds

    def _so(self, x: dict, ap: dict) -> None:
        d = ap["dong"][0]
        c = next(y for y in self.cum if y["ma"] == x["cum"])
        he_so = self.he_so.get((_khoa(d), x["truong"])) or self.he_so.get((_khoa(d), None)) or (d.get("he_so") or {}).get(x["truong"]) or bang_dong(self.pv, d).get("he_so", {}).get(x["truong"], 1)
        if c["ma"] in self.nhan.values() or (v := doc_gia(c, x["truong"], d["tien"], he_so)) is None:
            raise _Hoi("so", f"“{c['chu']}”: {LY['so']}")
        ap["gia"] = v
        if x["truong"] in TIEN and so_tran(c):
            ap["tran"] = True
        if c["tien"]:       # chỉ giữ loại tiền người nạp gõ kèm số; lúc áp mà dòng ra loại khác thì hỏi lại
            ap["tien"] = c["tien"]

    def _hieu(self, x: dict, ap: dict) -> dict:
        ra = {k: v for k, v in x.items() if k != "cum"} | {"so_dong": len(ap["dong"])}
        if _theo_dong(x):
            ra |= {"khoang": self.khoang(ap["dong"])}
        if "shop" in ap:
            ra |= {"shop": ap["shop"]["ma"], "ten_shop": ap["shop"]["ten"]}
        if "gia" in ap:
            tien, v = ap["dong"][0]["tien"] or ap.get("tien") if x["truong"] in TIEN else None, ap["gia"]
            v = v.scaleb(docgia.SO_LE.get(tien, 2)) if x["truong"] in TIEN else v
            ra["gia"] = {"tien": tien, "so": int(v) if v == v.to_integral_value() else float(v)}
        return ra


def kiem(thaotac: list[dict], goc: str, cum: list[dict], pv: dict) -> dict:
    """Các thao tác đúng khuôn → {hieu, hoi, ap}. Còn 01 chỗ chưa chắc thì `hoi` = {ma, ly: mọi lý do bằng chữ, gửi lại AI}, cả câu gõ chưa áp gì. `hieu` = phần màn đọc: cùng tên trường, `shop` là mã shop
    kèm `ten_shop`, `cum` thay bằng `gia` = {tien, so}, thêm `so_dong`, `khoang` = {tu, den} của các dòng. `ap` = phần bước tính thử dùng, cùng thứ tự: {dong: [(trang, hàng, nhóm)], trang, shop, gia, tien}."""
    return _Kiem(goc, cum, pv).chay(thaotac)
