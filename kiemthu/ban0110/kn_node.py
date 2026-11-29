"""Khung dùng chung cho bài kiểm giao diện màn 27 "Kỹ năng, quy tắc" (0.11.0 P7 – PD23, PD24, PD69, G12, T01-0110).

Chạy hàm vẽ thuần của khối `// <KYNANG>` trong app.js bằng node với dữ liệu giả (SỐ MẪU theo bản vẽ Kynang_03, 04), không cần
máy chủ, không cần trình duyệt. Đoạn mã nạp: icon.js + phần định dạng đầu app.js (hai, soVN, ngày giờ, esc, xh, cum) + icoMau +
khối KYNANG; `document` là bản giả (khối KYNANG chỉ gắn 01 bộ nghe sự kiện lúc nạp).
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"
NODE = shutil.which("node") or (r"C:\Program Files\nodejs\node.exe" if os.name == "nt" else None)
CO_NODE = bool(NODE and Path(NODE).exists())


def doc(ten):
    return (GD / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


def khoi_kn(js=None):
    js = js if js is not None else doc("app.js")
    i = js.index("// <KYNANG> ")
    return js[i:js.index("// </KYNANG>", i) + len("// </KYNANG>")]


def dau_app(js):
    """Phần định dạng thuần đầu app.js (từ "// ---- Định dạng" tới trước "// ---- Gọi máy chủ") + dòng icoMau."""
    a = js[js.index("// ---- Định dạng"):js.index("// ---- Gọi máy chủ")]
    m = next(l for l in js.split("\n") if l.startswith("const icoMau = "))
    return a + "\n" + m + "\n"


# SỐ MẪU (bản vẽ Kynang_03, 04 – không phải dữ liệu thật). Khuôn theo Bảng ĐƯỜNG API A10, A11 (Phieudung_0110), tên khóa theo
# maychu/hethong/mohinh/kynang.py danh_sach / chi_tiet (ngay, do_dai, ngung_tu, khinao chuỗi 03 phần).
DS = {
    "quytac": [
        {"ma": "UNI-QT-AI-10", "kieu": "quytac_chung", "ten": "Quy tắc chung AI", "ban": 2, "ngay": "2026-11-27T10:52:00+07:00",
         "do_dai": 7226, "trangthai": "dung"},
        {"ma": "UNI-QT-PL-QC", "kieu": "phuluc", "ten": "Quảng cáo trên sàn", "chu_de": "Quảng cáo trên sàn", "ban": 1,
         "ngay": "2026-11-27T10:17:00+07:00", "so_lan_dung": 4, "trangthai": "dung"},
        {"ma": "UNI-QT-HOC-10", "kieu": "quytac_hoc", "ten": "Quy tắc tự học", "ban": 1, "ngay": "2026-11-27T09:00:00+07:00",
         "so_lan_dung": 0, "trangthai": "dung"},
    ],
    "kynang": [
        {"ma": "phan-tich-du-lieu-nghiep-vu", "ten": "Phân tích dữ liệu nghiệp vụ", "ban": 2, "ngay": "2026-11-27T10:52:00+07:00",
         "so_lan_dung": 12, "trangthai": "dung"},
        {"ma": "viet-quy-trinh-cong-viec", "ten": "Viết quy trình thực hiện công việc", "ban": 1, "ngay": "2026-11-27T10:17:00+07:00",
         "so_lan_dung": 5, "trangthai": "dung"},
        {"ma": "bao-cao-tu-duy-ceo", "ten": "Báo cáo theo tư duy CEO", "ban": 1, "ngay": "2026-11-27T10:17:00+07:00",
         "so_lan_dung": 3, "trangthai": "ngung"},
    ],
    "muc_canhbao": 8000,
    "quytac_chung": {"co": True, "do_dai": 7226, "vuot": False},
}
MOTA = "Phân tích số liệu bán hàng, chi phí, dòng tiền của công ty bán trên sàn; tách nguyên nhân chênh lệch, nêu việc cần làm có người, có hạn."
CT = {"ten": "Phân tích dữ liệu nghiệp vụ", "mota": MOTA,
      "khinao": "Hành động – Phân tích, so sánh, tìm nguyên nhân · Đối tượng – Doanh thu, lãi góp, chi phí, dòng tiền, quảng cáo"
                 " · Cách làm – Số kỳ này so kỳ trước và kế hoạch; tách lượng – giá – cơ cấu",
      "so_lan_dung": 12, "lan_gannhat": "2026-11-27T14:05:00+07:00", "trangthai": "dung",
      "cac_ban": [{"ban": 1, "ngay": "2026-11-27T10:17:00+07:00", "dang_dung": False}, {"ban": 2, "ngay": "2026-11-27T10:52:00+07:00", "dang_dung": True}]}
CT_NGUNG = {**CT, "ten": "Báo cáo theo tư duy CEO", "so_lan_dung": 3, "trangthai": "ngung", "ngung_tu": "2026-11-27T15:20:00+07:00",
            "cac_ban": [{"ban": 1, "ngay": "2026-11-27T10:52:00+07:00", "dang_dung": True}]}
LOI = [{"dong": "Đầu tệp", "ma_loi": "thieu_kieu", "chu": "Thiếu loại tệp (kieu)"},
       {"dong": 4, "ma_loi": "mota_dai", "chu": "Mô tả (mota) dài 176 ký tự, tối đa 150"},
       {"dong": "Thân", "ma_loi": "than_dai", "chu": "Thân · Dài 12.480 ký tự, tối đa 12.000"}]


def chay(ma_sau: str, js=None):
    """Chạy đoạn nạp + `ma_sau` (phải console.log 01 chuỗi JSON) → giá trị đã đọc."""
    js = js if js is not None else doc("app.js")
    ma = ("const document = {addEventListener() {}, createElement() { return {}; }, body: {}};\n" + doc("icon.js") + "\n"
          + dau_app(js) + khoi_kn(js) + "\nconst DS = " + json.dumps(DS, ensure_ascii=False) + ", CT = " + json.dumps(CT, ensure_ascii=False)
          + ", CT_NGUNG = " + json.dumps(CT_NGUNG, ensure_ascii=False) + ", LOI = " + json.dumps(LOI, ensure_ascii=False) + ";\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


# Mọi trạng thái hàm vẽ màn 27 (Kynang_03, 04, 06–10, 12; Kynang_11 dời GĐ 2): tên → biểu thức JS trả HTML
TRANG_THAI = {
    "03_danhsach": "veDsKynang(DS, null)",
    "06_loi_khuon": "veDsKynang(DS, LOI)",
    "09_chua_co": "veDsKynang({...DS, quytac: DS.quytac.filter(x => x.kieu !== 'quytac_chung'), quytac_chung: {co: false, do_dai: 0, vuot: false}}, null)",
    "09_chua_co_co_false": "veDsKynang({...DS, quytac_chung: {co: false, do_dai: 0, vuot: false}}, null)",
    "10_vuot_muc": "veDsKynang({...DS, quytac: DS.quytac.map(x => x.kieu === 'quytac_chung' ? {...x, do_dai: 8412} : x)}, null)",
    "danh_sach_rong": "veDsKynang({quytac: [], kynang: [], muc_canhbao: 8000}, null)",
    "04_chitiet": "(KN.ds = DS, veCtKynang('phan-tich-du-lieu-nghiep-vu', CT))",
    "12_da_ngung": "(KN.ds = DS, veCtKynang('bao-cao-tu-duy-ceo', CT_NGUNG))",
    "phuluc": "(KN.ds = DS, veCtKynang('UNI-QT-PL-QC', {ten: 'Quảng cáo trên sàn', so_lan_dung: 4, trangthai: 'dung', cac_ban: [{ban: 1, ngay: '2026-11-27T10:17:00+07:00', dang_dung: true}]}))",
    "phuluc_ngung": "(KN.ds = DS, veCtKynang('UNI-QT-PL-QC', {ten: 'Quảng cáo trên sàn', so_lan_dung: 4, trangthai: 'ngung', cac_ban: [{ban: 1, ngay: '2026-11-27T10:17:00+07:00', dang_dung: true}]}))",
    "quytac_chung": "(KN.ds = DS, veCtKynang('UNI-QT-AI-10', {ten: 'Quy tắc chung AI', trangthai: 'dung', cac_ban: [{ban: 2, ngay: '2026-11-27T10:52:00+07:00', dang_dung: true}, {ban: 1, ngay: '2026-11-26T10:52:00+07:00'}]}))",
}


def ve_tat_ca(js=None) -> dict:
    return chay("console.log(JSON.stringify({" + ", ".join(f"'{k}': {v}" for k, v in TRANG_THAI.items()) + "}));", js)
