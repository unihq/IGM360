"""Đọc tệp Excel đời cũ (.xls) bằng thư viện xlrd (0.12.10 T1210-02; QĐ892, QĐ1015).

Chạy như chương trình riêng, không nhập vào máy chủ: `python -I -B docxls.py <tệp>`. Tệp hỏng hay quá lớn chỉ dừng chương trình này.
Chỉ đọc và chép: không tính lại công thức, không chạy macro. Mọi cách hiểu (ngày, loại tiền, số chia 1.000, trần) nằm ở `docchu.py`,
dùng chung với .xlsx. Mỗi dòng ra là 01 khối JSON:
- {goc1904, khuon: {mã khuôn: khuôn số ghi trong tệp}, xf: [mã khuôn của từng kiểu ô], trang: [[tên, ẩn]]} – 01 dòng đầu tiên;
- {chu: [chuỗi mới]} – chuỗi đánh số nối tiếp từ 0, mỗi chuỗi gửi 01 lần;
- {i: thứ tự trang, cot_an: [[đầu, cuối]]} – mở đầu mỗi trang tính; {h: số hàng thật, an, o: [[cột, loại ô, giá trị, kiểu ô]]} – hàng có nội dung;
  {gop: [[hàng đầu, cột đầu, hàng cuối, cột cuối]]} – cuối mỗi trang tính;
- {het: 1} – đã đọc đủ; {loi: mat_khau | qua_lon | loi_doc} – không đọc được.
Loại ô: s = chuỗi (số thứ tự), n = số, b = đúng / sai, e = ô lỗi. Hàng đếm từ 1, cột từ 0.
"""
import io
import json
import os
import sys

BO_NHO_TOIDA = 1 << 30   # CTO đặt: 01 GB cho riêng chương trình này (chỉ chặn được trên Linux)


class _BoGhi(io.TextIOBase):
    """Chỗ xlrd ghi lời nhắc: bỏ hết, để đầu ra chỉ có khối JSON."""

    def write(self, s):
        return len(s)


def _doan(ds) -> list[list[int]]:
    """[1, 2, 3, 7] → [[1, 3], [7, 7]]."""
    ra = []
    for x in sorted(ds):
        if ra and ra[-1][1] == x - 1:
            ra[-1][1] = x
        else:
            ra.append([x, x])
    return ra


def doc(duong: str, ghi) -> None:
    import xlrd
    try:
        bk = xlrd.open_workbook(duong, logfile=_BoGhi(), formatting_info=True, on_demand=True, ragged_rows=True)
    except xlrd.XLRDError as e:
        ghi({"loi": "mat_khau" if "encrypted" in str(e) else "loi_doc"})
        return
    ten = bk.sheet_names()
    ghi({"goc1904": bk.datemode == 1, "khuon": {f.format_key: f.format_str for f in bk.format_list}, "xf": [x.format_key for x in bk.xf_list],
         "trang": [[t, an != 0] for t, an in zip(ten, bk._sheet_visibility)]})
    chuoi: dict[str, int] = {}
    for i in range(len(ten)):
        s = bk.sheet_by_index(i)
        ghi({"i": i, "cot_an": _doan(c for c, x in s.colinfo_map.items() if x.hidden)})
        for r in range(s.nrows):
            o, moi = [], []
            for c, (loai, v) in enumerate(zip(s.row_types(r), s.row_values(r))):
                if loai == xlrd.XL_CELL_TEXT:
                    if not v:
                        continue
                    k = chuoi.get(v)
                    if k is None:
                        k = chuoi[v] = len(chuoi)
                        moi.append(v)
                    o.append([c, "s", k, 0])
                elif loai in (xlrd.XL_CELL_NUMBER, xlrd.XL_CELL_DATE):
                    o.append([c, "n", v, s.cell_xf_index(r, c)])
                elif loai == xlrd.XL_CELL_BOOLEAN:
                    o.append([c, "b", int(bool(v)), 0])
                elif loai == xlrd.XL_CELL_ERROR:
                    o.append([c, "e", xlrd.error_text_from_code.get(v, "#N/A"), 0])
            if moi:
                ghi({"chu": moi})
            if o:
                x = s.rowinfo_map.get(r)
                ghi({"h": r + 1, "an": bool(x and x.hidden), "o": o})
        ghi({"gop": [[r1 + 1, c1, r2, c2 - 1] for r1, r2, c1, c2 in s.merged_cells]})
        bk.unload_sheet(i)
    ghi({"het": 1})


def main(duong: str) -> None:
    ra = open(sys.stdout.fileno(), "w", encoding="ascii", newline="\n", buffering=1 << 16, closefd=False)

    def ghi(x):
        ra.write(json.dumps(x, separators=(",", ":")) + "\n")

    try:
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_AS, (BO_NHO_TOIDA, BO_NHO_TOIDA))
        except ImportError:   # Windows
            pass
        doc(duong, ghi)
    except MemoryError:
        ghi({"loi": "qua_lon"})
    except BrokenPipeError:   # nơi gọi đã đủ phần cần
        os._exit(0)
    except Exception:  # noqa: BLE001 - tệp hỏng: báo mã lỗi, tệp vẫn lưu được
        ghi({"loi": "loi_doc"})
    try:
        ra.flush()
    except BrokenPipeError:
        os._exit(0)


if __name__ == "__main__":
    main(sys.argv[1])
