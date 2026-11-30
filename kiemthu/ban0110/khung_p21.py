"""Khung dùng chung của bài kiểm 0.11.0 P21 cụm ④c phần giao diện (T4-08: PD112–PD114; QĐ711 (1), QĐ712; bản vẽ CDO VE704_04,
Q704_kn_*; chữ TẠM K01–K22 + K32) – không phải tệp bài kiểm.

`chay_dxk(ma_sau)`: chạy bằng node mã THẬT của app.js – icon.js + phần định dạng đầu app.js + `svgLucide` + khối `// <XD>` (chữ
D05 dùng lại) + khối `// <DXK>` (thẻ đề xuất kỹ năng) + chữ / `knSeg` của khối `// <KYNANG>` (so trước / sau PD40) + `tinHtml` +
`boKhoiAn` – rồi `ma_sau` (phải console.log 01 chuỗi JSON). `api` / `fetch` giả GHI LẠI lời gọi (không gửi đi đâu).
Dữ liệu mẫu là chữ giả viết riêng cho bài kiểm.
"""
import json
import subprocess
import tempfile
from pathlib import Path

from kiemthu.ban0110.kn_node import CO_NODE, NODE, dau_app, doc

STUB = """const D = {}; const S = {xem: 'mt', tc: 'co'}; const BAO = []; const bao = (t, k) => BAO.push([t, k]);
const document = {addEventListener() {}, querySelector() { return null; }, querySelectorAll() { return []; }, body: {appendChild() {}}};
const $ = q => null; const $$ = q => [];
const GOI = []; let TRA = []; const MOHT = [];
async function api(u, b) { GOI.push({u, b: b === undefined ? null : b}); const r = TRA.shift() || {status: 200, du: {}};
  if (r.status >= 300) { const e = new Error(typeof r.du === 'string' ? r.du : 'Có lỗi'); e.status = r.status; e.du = r.du; throw e; } return r.du; }
async function moHt(id) { MOHT.push(id); }
const nhanTraLoi = () => ''; const tieuTraLoi = () => ''; const chuGhimHong = () => '';
const requestAnimationFrame = f => 0; const queueMicrotask = f => {};
"""


def cat(js: str, dau: str, cuoi: str) -> str:
    i = js.index(dau)
    return js[i:js.index(cuoi, i)]


def khoi(js: str, ten: str) -> str:
    i = js.index(f"// <{ten}> ")
    return js[i:js.index(f"// </{ten}>", i) + len(f"// </{ten}>")]


def ma_dxk(js: str | None = None) -> str:
    js = js if js is not None else doc("app.js")
    dong_canh = next(x for x in js.split("\n") if x.startswith("ICON['triangle-alert'] = "))
    return (STUB + doc("icon.js") + "\n" + dau_app(js) + cat(js, "const svgLucide = ", "ICON['cloud-check']") + "\n" + dong_canh + "\n"
            + khoi(js, "XD") + "\n" + cat(js, "const CHU_KN_NUT = {", "const KN = {") + "\n"
            + cat(js, "function knSeg(", "function knKhoiTruocSau(") + "\n" + khoi(js, "DXK") + "\n"
            + cat(js, "function tinHtml(x)", "function veTin(") + "\n"
            + next(x for x in js.split("\n") if x.startswith("const boKhoiAn = ")) + "\n")


def chay_dxk(ma_sau: str, js: str | None = None):
    ma = ma_dxk(js) + ma_sau
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


def js(x) -> str:
    return json.dumps(x, ensure_ascii=False)


MA_DX = "01J0000000000000000000000A"


def tin_dxk(trangthai="cho", **phu) -> dict:
    """Tin 'hethong' đề xuất kỹ năng như `trochuyen.xem` trả (phu + dxk)."""
    p = {"loai": "de_xuat_kynang", "ma_dx": MA_DX, "ma": "soan-thu", "kieu_dx": "moi", "ten": "Soạn thử", "so_loi": 0,
         "canh_bao": [], **phu}
    d = {"trangthai": trangthai}
    if trangthai == "cho":
        d["het_han"] = "2026-12-03T14:30:00+07:00"
    if trangthai == "da_luu":
        d["phienban"] = 3
    return {"id": "h1", "vai": "hethong", "noidung": "", "trangthai": "xong", "luc": "2026-11-30T14:30:00+07:00", "phu": p, "dxk": d}


def dx_a40(**k) -> dict:
    """Dữ liệu A40 (GET /api/trochuyen/de_xuat/{ma_dx}) – khóa như `kynang.xem_de_xuat_trochuyen`."""
    d = {"ma_dx": MA_DX, "ma": "soan-thu", "ten": "Soạn thử", "mota": "Mô tả ngắn.", "khinao": "Hành động – soát · Đối tượng – kho ·"
         " Cách làm – từng bước", "kieu_dx": "moi", "het_han": "2026-12-03T14:30:00+07:00", "trangthai": "cho", "phienban_goc": None,
         "da_sua": [], "dien_tu_ban_dang": [], "canh_bao": [], "loi": [], "duyet_duoc": True, "than": "# Soạn thử\n\nBước 1.\n"}
    d.update(k)
    return d


__all__ = ["CO_NODE", "MA_DX", "chay_dxk", "doc", "dx_a40", "js", "ma_dxk", "tin_dxk"]
