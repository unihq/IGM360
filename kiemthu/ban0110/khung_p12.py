"""Khung dùng chung của bài kiểm 0.11.0 P12 (T2-04 PD39, T2-05 PD40, T2-06 PD41; QĐ644 phương án B, QĐ645, QĐ646, QĐ712;
CDA phiếu 18 mục 15.7 (2), (3), 15.8 D1; CPO N-C2-3, T2-04-D1).

- `MONG_SUA`: chữ QĐ645 (01)–(15) chép nguyên văn bảng chữ đã duyệt (tài liệu thiết kế nội bộ, hỏi người giữ) – ghim từng ký tự.
- `NenP12`: dữ liệu tạm + đường gọi thật (TestClient) của khung P7.
- `chay_kn`: chạy hàm giao diện THẬT của khối `// <KYNANG>` (app.js) bằng node, với `api` / `fetch` giả GHI LẠI lời gọi (không
  gửi đi đâu) – bài đường thật gửi nguyên lời gọi đó lên máy chủ thật (bài học L-C1-1).
Tệp mẫu là chữ giả viết riêng cho bài kiểm (không chép tài liệu thiết kế nội bộ).
"""
import json
import subprocess
import tempfile
from pathlib import Path

from kiemthu.ban0110.khung_p7 import NenP7, tep_kynang, tep_loi, tep_phuluc
from kiemthu.ban0110.kn_node import CO_NODE, NODE, dau_app, doc, khoi_kn

H = {"X-IGM360": "1"}
HM = {"X-IGM360": "1", "Content-Type": "text/markdown; charset=utf-8"}

# QĐ645 (anh "Duyệt cột A", ảnh 307) – nguyên văn; khóa = số dòng (NN) của bảng chữ, chữ cái sau = vế thứ mấy của dòng
MONG_SUA = {
    "01": "Cách sửa:",
    "02": "Sửa tự động",
    "02b": "Sửa tự động {n} lỗi",
    "03": "AI viết lại mô tả",
    "04": 'Mã "{ma}" đã có ở {loại} → máy thêm dòng "kieu: {k}" vào đầu tệp.',
    "05": 'Mã "{ma}" chưa có ở loại nào – chọn loại để máy thêm dòng kieu vào đầu tệp:',
    "06": 'Rút {n} ký tự; đưa ví dụ xuống mục "Khi nào dùng".',
    "07": "Rút {n} ký tự ở mục dài nhất: {mục} {số} ký tự · … Thân là cách làm của Chủ – người sửa, AI không rút.",
    "08": 'Đề xuất mã chưa dùng: "{mã}".',
    "08b": "Dùng mã này",
    "09": "AI đang viết lại mô tả… (01 lượt AI)",
    "10": "AI chưa viết được: {lý do}. Thử lại hoặc tự sửa tệp rồi tải lại.",
    "10b": "Thử lại",
    "11": "Bản đề xuất đã hết hạn (quá 30 phút) và đã xóa. Tải tệp lên lại để sửa.",
    "12": "Xem trước bản sửa",
    "12b": "Trước",
    "12c": "Sau",
    "12d": "Thân và các trường khác giữ nguyên từng ký tự (máy đã so).",
    "12e": "Bản đề xuất giữ đến {giờ} (30 phút).",
    "13": "Bỏ bản sửa",
    "13b": "Duyệt và tải lên",
    "14": "Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc.",
    "15": "Chọn mục tách ra phụ lục (máy chuyển nguyên chữ, không sửa):",
    "15b": "Phần 2, Phần 6 luôn ở lõi – không tách",
    "15c": "Tách ra phụ lục",
}


def bo_kieu(chu: str) -> str:
    return "\n".join(x for x in chu.split("\n") if not x.startswith("kieu:"))


def tep_loi_dai(so_kytu_phan3: int) -> str:
    """Tệp lõi giả có Phần 3 dài `so_kytu_phan3` ký tự (các phần khác ngắn) – để đo khoảng 8.000–50.000 / vượt 50.000."""
    phan = [f"## Phần {i}. Mục {i}\n\nLuật {i} của bộ thử.\n" for i in range(1, 9)]
    phan[2] = "## Phần 3. Số liệu thử\n\n" + ("Dòng số liệu thử dài. " * (so_kytu_phan3 // 22 + 1))[:so_kytu_phan3] + "\n"
    return tep_loi(than_phan=phan)


class NenP12(NenP7):
    def tai(self, c, chu: str):
        return c.post("/api/kynang/tai_len", content=chu.encode("utf-8"), headers=HM)

    def thu_muc_dx(self) -> Path:
        return self.dl / "tam_luot" / "_dexuat_sua"


STUB = """const document = {addEventListener() {}, createElement() { return {click() {}, remove() {}}; }, body: {appendChild() {}}};
const S = {k: 'binhthuong', trang: '27'}; const ve = () => {}; const bao = () => {};
const $ = q => null; let CHON = []; const $$ = q => CHON;
const GOI = []; let TRA = [];
async function api(u, b) { GOI.push({cach: 'api', u, b: b === undefined ? null : b}); const r = TRA.shift() || {status: 200, du: {}};
  if (r.status >= 300) { const e = new Error(typeof r.du === 'string' ? r.du : 'Có lỗi'); e.status = r.status; e.du = r.du; throw e; } return r.du; }
globalThis.fetch = async (u, o) => { GOI.push({cach: 'fetch', u, phuongthuc: o && o.method, dau: o && o.headers, than_la_tep: !!(o && o.body && o.body === KN.tep)});
  const r = TRA.shift() || {status: 200, du: {}}; return {status: r.status, ok: r.status < 300, json: async () => r.du}; };
"""


def chay_kn(ma_sau: str, js=None):
    """Chạy khối KYNANG thật + đoạn `ma_sau` (phải console.log 01 chuỗi JSON) → giá trị đã đọc."""
    js = js if js is not None else doc("app.js")
    ma = STUB + doc("icon.js") + "\n" + dau_app(js) + khoi_kn(js) + "\n" + ma_sau
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


def js_json(x) -> str:
    return json.dumps(x, ensure_ascii=False)


__all__ = ["CO_NODE", "H", "HM", "MONG_SUA", "NenP12", "bo_kieu", "chay_kn", "js_json", "tep_kynang", "tep_loi", "tep_loi_dai",
           "tep_phuluc"]
