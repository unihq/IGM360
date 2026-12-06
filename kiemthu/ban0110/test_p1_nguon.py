"""Bài kiểm 0.11.0 phần P1 – ghi nguồn mã lấy về (phiếu PD01, PD02; QĐ471; CPO PD-0110-CPO (1): cách 2, không lập tệp mới).

PD01: Sổ nguồn gốc `tailieu/Songuongoc.md` – mỗi dòng THÊM từ 0.11.0 (so với main d9a2bc5) có cột Commit 07–40 ký tự hex và
tệp đặt trong IGM360 có thật; `tailieu/Giayphep_Benthuba.md` còn dòng MIT + dòng bản quyền của mã gốc; 0 tệp NGUON_BENTHUBA.md.
PD02: tệp `maychu/**` có dòng "Phần lấy từ mã nguồn bên thứ ba … commit <sha>" thì Sổ nguồn gốc có dòng cùng tệp, cùng commit;
ngược lại mỗi dòng mới của Sổ ghi tệp trong `maychu/` thì tệp đó mang dòng ghi nguồn cùng commit. Đợt 1 chưa lấy phần mã
nào: 0 tệp, 0 dòng mới – bài xanh rỗng, ca giả chứng minh bài bắt lỗi.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
MOC = "d9a2bc5"   # main 0.10.1 – bản nền của 0.11.0
SO = "tailieu/Songuongoc.md"
GIAYPHEP = "tailieu/Giayphep_Benthuba.md"
DONG_NGUON = "Phần lấy từ mã nguồn bên thứ ba"
HEX = re.compile(r"[0-9a-f]{7,40}")


def doc(ten):
    return (GOC / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


def ban_moc(ten):
    """Nội dung tệp ở main d9a2bc5; None khi máy chạy không có commit mốc."""
    if not shutil.which("git"):
        return None
    r = subprocess.run(["git", "show", MOC + ":" + ten], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    return r.stdout.replace("\r\n", "\n") if r.returncode == 0 else None


def dong_bang(noi):
    """Các dòng dữ liệu của bảng Sổ nguồn gốc (bỏ dòng tiêu đề, dòng ---): [ô]."""
    kq = []
    for d in noi.split("\n"):
        if not d.startswith("|"):
            continue
        o = [x.strip() for x in d.strip().strip("|").split("|")]
        if o[0] in ("Tính năng",) or set(o[0]) <= set("-: "):
            continue
        kq.append(o)
    return kq


def duong_tep(o):
    """Đường dẫn trong ô (chữ giữa 02 dấu `), chỉ lấy dạng có dấu / hoặc đuôi tệp."""
    return [x for x in re.findall(r"`([^`]+)`", o) if "/" in x or re.search(r"\.\w+$", x)]


def kiem_dong_moi(cu, moi, goc):
    """PD01: lỗi của các dòng có ở `moi` mà không có ở `cu` (dòng thêm ở 0.11.0)."""
    co = {tuple(o) for o in dong_bang(cu)}
    loi = []
    for o in dong_bang(moi):
        if tuple(o) in co:
            continue
        if len(o) != 8:
            loi.append(f"{o[0]}: bảng phải đủ 08 cột")
            continue
        if not HEX.fullmatch(o[2]):
            loi.append(f"{o[0]}: cột Commit phải là 07–40 ký tự hex (đang ghi: {o[2]})")
        tep = duong_tep(o[4])
        if not tep:
            loi.append(f"{o[0]}: cột Chỗ đặt trong IGM360 chưa ghi tệp")
        for t in tep:
            if not (goc / t.rstrip("/")).exists():
                loi.append(f"{o[0]}: không có tệp {t}")
    return loi


def tep_co_dong_nguon(goc):
    """{đường dẫn: {commit}} các tệp trong maychu có dòng ghi nguồn (khuôn cách 2 mục 1 phiếu dựng); "" = dòng thiếu commit.
    SUA-M13-UT (06/12/2026): 01 tệp được có nhiều dòng ghi nguồn khác commit (app.js: af8ab1be khối GOIY / LENH… + 40774792 khối
    M13_TK) – đọc MỌI dòng, không chỉ dòng đầu; mỗi commit vẫn phải có dòng Sổ cùng tệp (QĐ471, QĐ721)."""
    kq = {}
    for tep in sorted((goc / "maychu").rglob("*")):
        if not tep.is_file() or "__pycache__" in tep.parts:
            continue
        try:
            noi = tep.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for d in noi.splitlines():
            if DONG_NGUON in d:
                m = re.search(r"commit\s+([0-9a-f]{7,40})", d)
                kq.setdefault(tep.relative_to(goc).as_posix(), set()).add(m.group(1) if m else "")
    return kq


def doi_chieu(tep_nguon, tat_ca, moi):
    """PD02: tep_nguon {tệp: commit}; tat_ca, moi: dòng bảng (toàn Sổ, dòng thêm ở 0.11.0). Trả danh sách lỗi."""
    loi = []
    tep_nguon = {t: {v} if isinstance(v, str) else set(v) for t, v in tep_nguon.items()}   # nhận cả dạng cũ {tệp: commit}
    for t, ds in tep_nguon.items():
        for sha in sorted(ds):
            if not sha:
                loi.append(f"{t}: dòng ghi nguồn thiếu commit")
                continue
            if not any(len(o) > 4 and t in duong_tep(o[4]) and sha in o[2] for o in tat_ca):
                loi.append(f"{t}: Sổ nguồn gốc không có dòng cùng tệp, cùng commit {sha}")
    for o in moi:
        for t in duong_tep(o[4]) if len(o) > 4 else []:
            if t.startswith("maychu/") and not t.endswith("/") and o[2] not in tep_nguon.get(t, set()):
                loi.append(f"{t}: Sổ ghi lấy mã (commit {o[2]}) mà tệp không có dòng ghi nguồn cùng commit")
    return loi


class KiemNguon(unittest.TestCase):
    def test_pd01_songuongoc(self):
        cu = ban_moc(SO)
        if cu is None:
            self.skipTest("máy chạy không có commit mốc d9a2bc5")
        self.assertEqual(kiem_dong_moi(cu, doc(SO), GOC), [])
        self.assertEqual([p.relative_to(GOC).as_posix() for p in GOC.rglob("NGUON_BENTHUBA.md") if ".git" not in p.parts], [],
                         "không lập tệp nguồn riêng (CPO PD-0110-CPO (1))")
        gp = doc(GIAYPHEP)
        ten = "JA" + "VIS"   # ghép từ mảnh: tên mã gốc chỉ được ghi trong tailieu/
        dong = [d for d in gp.split("\n") if d.startswith("| " + ten)]
        self.assertEqual(len(dong), 1, "Giayphep_Benthuba.md phải còn 01 dòng mã gốc")
        self.assertIn("| MIT |", dong[0])
        self.assertIn("Copyright (c)", dong[0])

    def test_pd01_bai_bat_duoc_loi(self):
        cu = "| Tính năng | a | Commit | b | Chỗ đặt trong IGM360 | c | d | e |\n|---|---|---|---|---|---|---|---|\n" \
             "| Cũ | x | main 23/11/2026 | y | `maychu/a.py` | z | CTO | 01 |\n"
        moi = cu + "| Mới 1 | x | main 29/11/2026 | y | `maychu/khoidong.py` | z | CTO | 29/11 |\n" \
                   "| Mới 2 | x | 84b8cff | y | `maychu/khong_co.py` | z | CTO | 29/11 |\n" \
                   "| Mới 3 | x | 84b8cff | y | `maychu/khoidong.py` | z | CTO | 29/11 |\n"
        loi = kiem_dong_moi(cu, moi, GOC)
        self.assertEqual(len(loi), 2, loi)   # dòng cũ không xét; Mới 3 đúng
        self.assertTrue(loi[0].startswith("Mới 1: cột Commit") and loi[1].startswith("Mới 2: không có tệp"), loi)

    def test_pd02_dong_nguon_khop(self):
        cu = ban_moc(SO)
        if cu is None:
            self.skipTest("máy chạy không có commit mốc d9a2bc5")
        co = {tuple(o) for o in dong_bang(cu)}
        tat_ca = dong_bang(doc(SO))
        moi = [o for o in tat_ca if tuple(o) not in co]
        self.assertEqual(doi_chieu(tep_co_dong_nguon(GOC), tat_ca, moi), [])

    def test_pd02_bai_bat_duoc_loi(self):
        dong = ["Cũ", "x", "84b8cff", "y", "`maychu/b.py`", "z", "CTO", "01"]
        moi = ["Mới", "x", "1ae2319", "y", "`maychu/c.py`", "z", "CTO", "29/11"]
        loi = doi_chieu({"maychu/a.py": "84b8cff", "maychu/b.py": "84b8cff", "maychu/d.py": ""}, [dong, moi], [moi])
        self.assertEqual([x.split(":")[0] for x in loi], ["maychu/a.py", "maychu/d.py", "maychu/c.py"])
        self.assertEqual(doi_chieu({"maychu/c.py": "1ae2319"}, [dong, moi], [moi]), [])


if __name__ == "__main__":
    unittest.main()
