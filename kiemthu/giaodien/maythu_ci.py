"""Bài đo giao diện như người dùng chạy trên máy GitHub (0.10.1 P7, QĐ683; điều kiện bảo mật CDA K1–K8).

Dựng máy thử trong thư mục tạm của hệ điều hành (0 dữ liệu thật, 0 ghi /dulieu): tài khoản thử + mật khẩu ngẫu nhiên tạo lúc
chạy; khóa 02 lớp do máy chủ tạo ở lần đăng nhập đầu (bước "bat2lop") – 0 khóa viết sẵn trong kho. Chạy bộ đo chay_do.mjs với
tệp ca ca_giaodien.mjs (trình duyệt có sẵn của máy), chấm ngưỡng từng bài, ghi bảng số đo vào $GITHUB_STEP_SUMMARY (không tải
ảnh lên – K8 cách B). Mã thoát 1 khi có bài không đạt. Không phải tệp test_* (unittest không chạy tệp này).
Cách gọi (từ gốc kho): python kiemthu/giaodien/maythu_ci.py
"""
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))
from maychu.hethong.taikhoan import totp  # noqa: E402

CONG = os.environ.get("CONG_DO", "8365")
NODE = shutil.which("node") or "node"
TRINHDUYET = os.environ.get("TRINHDUYET") or shutil.which("google-chrome") or shutil.which("chromium") or "google-chrome"

# Các lượt đo (bài, biến môi trường): bộ gọn cho máy GitHub, cùng phép đo với bộ tự kiểm trên máy
LUOT = [
    ("M01", {"BAI": "M01", "KHO": "1440,390"}),
    ("M01T", {"BAI": "M01T", "KHO": "1440,390", "MAN": "03"}),
    ("M01U", {"BAI": "M01U", "KHO": "1440,390", "MAN": "03"}),   # SUA-M01-CUON: bài tự chặn 02 chiều – cuộn khỏi khung không tính, đè thật / linh vật × nội dung vẫn bắt   # DUNG-P13 B: bài tự chặn đột biến cho cách đo từng dòng của M01
    ("M01H", {"BAI": "M01H", "KHO": "360,414"}),   # QĐ767 (HC-C10-13 A): điện thoại 360 / 414, cỡ 52 / 150, 0 đè – Sáng
    ("M01H", {"BAI": "M01H", "KHO": "360,414", "CHEDO": "toi"}),   # QĐ767 – Tối
    ("M01L", {"BAI": "M01L", "KHO": "1440,1024", "MAN": "09"}),   # SUA-T1006-H13 (CPO áp A; QĐ424, QĐ681 (4)): ngăn Linh vật cỡ 124 / 150, trước / sau ảnh riêng, 0 đè
    ("M01D", {"BAI": "M01D,M34", "KHO": "414,390,360"}),   # + M34 SUA-CHUNG-360 (QĐ779): khối Chế độ màu Chung, linh vật bật / tắt; SUA-P08-DS (QĐ767, QA LOI-P08-DS): danh sách cuộc màn 08 điện thoại, cỡ 52 / 72 / 100 / 150 – Sáng
    ("M01D", {"BAI": "M01D,M34", "KHO": "414,390,360", "CHEDO": "toi"}),   # SUA-P08-DS + M34 – Tối
    ("M02", {"BAI": "M02", "KHO": "1440,390"}),
    ("M03", {"BAI": "M03", "KHO": "1440,1024,390"}),
    ("M03", {"BAI": "M03", "KHO": "390", "CHEDO": "toi"}),   # L02-05PX: vạch 01 px chỉ thấy ở Tối
    ("M05", {"BAI": "M05,M05D", "KHO": "1440,1024"}),
    ("M06", {"BAI": "M06", "KHO": "1440", "MAN": "03,08,09"}),
    ("M07", {"BAI": "M07", "KHO": "1440,1024,390"}),
    ("M19", {"BAI": "M19", "KHO": "1440,1024,390"}),   # 0.11.0 T10-02 (QĐ456, QĐ701, QĐ765, QĐ766): dải chừa linh vật nép màn 08
    ("M30", {"BAI": "M30", "KHO": "1440,1024,414,390,360"}),   # SUA-C905 (luật T905, QĐ766): bảng chọn mô hình trong khung đáy – Sáng
    ("M30", {"BAI": "M30", "KHO": "1440,1024,414,390,360", "CHEDO": "toi"}),   # SUA-C905 – Tối
    ("M31", {"BAI": "M31", "KHO": "414,390,360"}),   # SUA-C907 (QĐ763, QA c907): hộp báo sau khi chạm tin AI nhãn dài – Sáng
    ("M31", {"BAI": "M31", "KHO": "414,390,360", "CHEDO": "toi"}),   # SUA-C907 – Tối
    ("M32", {"BAI": "M32,M33,M36,M37,M38,M39,M40", "KHO": "1440,414,390,360"}),   # SUA-C907-NHAN (Quychuan 121, QĐ772): 27 nhãn nguồn · mô hình thật – Sáng
    ("M32", {"BAI": "M32,M33,M36,M37,M38,M39,M40", "KHO": "1440,414,390,360", "CHEDO": "toi"}),   # SUA-C907-NHAN – Tối
    ("M01K", {"BAI": "M01K", "KHO": "1440,1024", "MAN": "08,09"}),   # KEP-MT (CPO 06/12/2026; QĐ424, QĐ442 đk 1): kéo sát mép trên, 0 đè nút đầu màn
    ("M08", {"BAI": "M08", "KHO": "1440,1280,1024"}),
    ("M10", {"BAI": "M10", "KHO": "1440"}),
    ("M11", {"BAI": "M11,M35", "KHO": "1440,1024"}),   # + M35 T11-07 (QĐ678): bảng Lịch sử cập nhật 1280 / 1100 / 1024 / 900 / 768 (khổ riêng, giữ 48 lượt)
    ("M12", {"BAI": "M12", "KHO": "1440"}),
    ("M14", {"BAI": "M14", "KHO": "1440,1024,390"}),   # 0.11.0 P7: màn 27 Kỹ năng, quy tắc (Kynang_03, 04, 06)
    ("M14", {"BAI": "M14", "KHO": "1440,1024,390", "CHEDO": "toi"}),
    ("M28", {"BAI": "M28", "KHO": "1440,1024,390"}),   # 0.11.0 P12 (PD39–PD41): màn 27 gợi ý sửa, trước / sau, hết hạn, đã duyệt, tách
    ("M28", {"BAI": "M28", "KHO": "1440,1024,390", "CHEDO": "toi"}),
    ("M15", {"BAI": "M15", "KHO": "1440,390"}),   # 0.11.0 L-P8-2 (QA lượt A P8): dòng nhắc Q26 màn Thông số
    ("M15", {"BAI": "M15", "KHO": "1440,390", "CHEDO": "toi"}),
    ("M23", {"BAI": "M23", "KHO": "1440,1024,390"}),   # 0.11.0 P20 (PD94): màn 13 Thứ tự dùng – trước / sau đổi
    ("M23", {"BAI": "M23", "KHO": "1440,1024,390", "CHEDO": "toi"}),
    ("M24", {"BAI": "M24", "KHO": "1440"}),   # 0.11.0 P20 (PD95): kéo thả chuột + ca cảm ứng 844 × 390 (S5)
    ("M22", {"BAI": "M22", "KHO": "1440,1024,390"}),   # 0.11.0 P19 (PD85): tin xin duyệt 06 trạng thái + chip tệp AI tạo
    ("M22", {"BAI": "M22", "KHO": "1440,1024,390", "CHEDO": "toi"}),
    ("M26", {"BAI": "M26", "KHO": "1440,1024,390"}),   # 0.11.0 P21 T4-08 (PD113): thẻ đề xuất kỹ năng – 05 thẻ + 02 dòng gọn, Chủ / không Chủ
    ("M26", {"BAI": "M26", "KHO": "1440,1024,390", "CHEDO": "toi"}),
    ("M25", {"BAI": "M25", "KHO": "1440,1024,390"}),   # 0.11.0 P19 (PD84, QĐ710): khung xem cách ly – dữ liệu maythu_ci.gieo_m25
    ("M27", {"BAI": "M27", "KHO": "1440,1280,1024,390"}),   # 0.11.0 P19 (PD117, PD118, QĐ716): đường ngăn, tự đóng, tự thu cột
    ("M27", {"BAI": "M27", "KHO": "1440", "CHEDO": "toi"}),
    ("M04", {"BAI": "M04", "KHO": "1440,1024,390"}),   # 0.11.0 P14 T5-06 (PD50; QĐ448): menu ⋯ + menu con + hộp hỏi xóa trọn cửa sổ, đóng sạch
    ("M04", {"BAI": "M04", "KHO": "1440,390", "CHEDO": "toi"}),   # 0.11.0 P15 T6-03: hộp chia sẻ, Quản lý link, thu hồi – Tối (Tasklist CỤM ⑥)
    ("M16", {"BAI": "M16", "KHO": "1440,1024,390"}),   # 0.11.0 P14 T5-05 (PD47): 500 cuộc thật – tự tải 20 / lần, không trôi, không nhảy + 390 (KT-C5B2-01: màn danh sách điện thoại, hàng chân ghim đáy trên thanh dưới)
    ("M17", {"BAI": "M17", "KHO": "1440,1024,390"}),   # 0.11.0 P14 T5-05 (PD48): 01 cuộc 300 tin – cuộn lên tải 30 tin cũ, lệch ≤ 1 px
    ("M29", {"BAI": "M29", "KHO": "1440,1024,1020,1019,390"}),   # 0.11.0 P13 T3-06: dòng báo đã tóm, hộp bản tóm, công tắc tự tóm, dòng báo bỏ lượt cũ, cờ TẮT
    ("M29", {"BAI": "M29", "KHO": "1440,1024,1020,1019,390", "CHEDO": "toi"}),   # SUA-GH317: 1020 / 1019 quanh ngưỡng trần cột (T10-02)
]

# SUA-CI-40P (CPO 05/12/2026): máy GitHub chia vòng đo thành SO_PHAN việc chạy song song (dongimage.yml, ma trận "phan"), mỗi
# việc 01 máy thử riêng, cùng phép đo, cùng ngưỡng chấm. Biến PHAN_DO = "k/3"; rỗng (máy anh) = chạy đủ LUOT như cũ.
# Mỗi lượt thuộc đúng 01 phần (bài test_ci40_chia_do): bài ghi trong NHOM_DO → phần ghi ở đó, bài không ghi → phần 1. Cả lượt
# Sáng và Tối của 01 bài cùng phần. Chia theo số giây đo từng lượt trên máy CTO 05/12/2026 (33 lượt, 382 ca, 2.023 giây): phần 1
# ≈ 674 giây (M28 M02 M07 M25 M16 M15 M17 M12), phần 2 ≈ 672 giây, phần 3 ≈ 677 giây. Thêm lượt mới thì xếp vào phần nhẹ nhất
# (cột "Giây" của bảng tóm tắt từng phần).
PHAN_DO = os.environ.get("PHAN_DO", "")
# T10-10b (CPO HOI-T1010b-M31 07/12/2026 căn cứ QĐ772; CDA 119 G15 d): số đo thật sau khi thêm nút Nghe đọc (hàng nút điện thoại 04 nút 44 px).
# Trước T10-10b (a39e4bf): M32 hàng riêng 1440 / 414 / 390 / 360 = 0 / 0 / 1 / 15; M31 nhãn ngắn hàng riêng ở 0 khổ. Đổi bố trí hàng nút thì đo lại, ghim lại
M32_SO_RIENG = {1440: 0, 414: 15, 390: 24, 360: 27}
M31_NGAN_RIENG = {414: False, 390: False, 360: True}
# T10-10b M33 (QĐ779 bỏ thụt 42 + QĐ772; CDO đo b4c2b4f, CPO tính từ số CDO): Thử loa xuống hàng dưới ô chọn giọng chỉ ở khổ 360 (ô 152,6 < 154);
# 390 / 414 01 hàng; ô tối thiểu từng giọng (CDO thang ảnh)
M33_THU_HANG_DUOI = {1440: False, 414: False, 390: False, 360: True}
M33_O_TOITHIEU = {"Hoài My · Nữ": 130, "Nam Minh · Nam": 154}
# SUA-CI-TREO (Run 346, 07/12/2026: dogiaodien (2) quá 40 phút, GitHub không giữ nhật ký job bị hủy → không biết lượt nào treo):
# (1) in 01 dòng khi bắt đầu / xong từng lượt (flush ngay) để nhật ký còn dấu lượt đang chạy; (2) mỗi lượt tối đa GIAY_LUOT giây –
# quá thì ghi lỗi lượt đó vào bảng, dọn trình duyệt của lượt, chạy tiếp lượt sau (01 lượt treo không làm hủy cả phần).
# Lượt dài nhất đo trên máy CTO 07/12 = 178 giây (M01D); phần 2 = 1.265 giây → 01 lượt treo vẫn xong dưới 40 phút.
GIAY_LUOT = 600
SO_PHAN = 3
NHOM_DO = {"M01D": 2, "M19": 2, "M01K": 2, "M30": 2, "M31": 2, "M32": 2, "M04": 2, "M27": 2, "M14": 2, "M26": 2, "M22": 2, "M24": 2, "M06": 2,
           "M05": 3, "M29": 3, "M01": 3, "M01T": 3, "M01U": 3, "M23": 3, "M03": 3, "M08": 3, "M11": 3, "M10": 3}


def luot_cua_phan(phan: str) -> list:
    """Các lượt của 01 phần, giữ thứ tự LUOT. Sai cú pháp hoặc phần rỗng → dừng (không để việc đo xanh mà 0 lượt)."""
    if not phan:
        return list(LUOT)
    k, _, n = phan.partition("/")
    if n != str(SO_PHAN) or k not in {str(i) for i in range(1, SO_PHAN + 1)}:
        raise SystemExit(f"PHAN_DO sai: {phan!r} (cần k/{SO_PHAN}, k từ 1 tới {SO_PHAN})")
    ds = [x for x in LUOT if NHOM_DO.get(x[0], 1) == int(k)]
    if not ds:
        raise SystemExit(f"phần {phan} không có lượt nào")
    return ds


# T124-05 S8 (QĐ842 bản vẽ VB_menu_tm, VB_teptin: tiêu đề TRÒ CHUYỆN trên Trò chuyện AI + Bộ não; CPO chốt 12/12 14:50 giữ tiêu đề):
# cách C (CDO HOI-S8-M06-TL, CPO chọn; QĐ678, QĐ682, QĐ842): tiêu đề cách trên 13,5, khối mục đệm trên 10 → mục Trò chuyện AI
# khổ mở rộng đỉnh 123 (tâm 143 = tâm ô tìm cột 2 màn 08); khổ thu gọn giữ 74 (không có tiêu đề nhóm)
GHIM_MO = 123
# 0.12.6 T126-05 (QĐ870 "A. Thon trơn", thông số CDO 157 mục 10): khối logo máy tính lên 05 px (margin-top −5) – tâm logo 37 → 32;
# đường kẻ chân logo .logo-ke tâm trùng viền dưới khối đầu màn (#dau-man, màn 08 .tc-dau) ± 01 px
LOGO_TAM = 32


def gan(a, b, sai=0.5):
    return a is not None and b is not None and abs(a - b) <= sai


def cham_m34(g, ten):
    """SUA-CHUNG-360 (QĐ779; cách B3 CDO 139 mục 2; quy chuẩn không ngắt dòng, QĐ678, QĐ767): khối Chế độ màu ở điện thoại."""
    if g.get("loi_man"):
        return [f"không đo được: {g.get('loi_man')}"]
    kq, nut = [], g.get("nut") or []
    if len(nut) != 3:
        return [f"ca rỗng: {len(nut)} nút Chế độ màu (cần 03)"]
    if g.get("lv_bat") != ten.endswith("_bat"):
        kq.append(f"ca sai trạng thái linh vật: hiện {g.get('lv_bat')}")
    if (g.get("sw") or 0) > (g.get("cw") or 0):
        kq.append(f"cuộn ngang: {g.get('sw')} > {g.get('cw')}")
    for n in nut:
        if n.get("dong") != 1:
            kq.append(f"nút {n.get('chu')!r}: chữ {n.get('dong')} dòng (quy chuẩn không ngắt dòng)")
        if n.get("tran"):
            kq.append(f"nút {n.get('chu')!r}: chữ bị cắt trong nút")
        if n["r"] > (g.get("clip") or 0) + 0.5:
            kq.append(f"nút {n.get('chu')!r}: bị khung cắt {n['r'] - g['clip']:.1f} px")
        if n.get("h", 0) < 44:
            kq.append(f"nút {n.get('chu')!r}: cao {n.get('h')} < 44")
    if len({n.get("tr") for n in nut}) != 1:
        kq.append(f"03 nút không cùng 01 hàng: {[n.get('tr') for n in nut]}")
    seg, ic = g.get("seg") or [0, 0], g.get("ic") or [0, 0]
    if abs(seg[0] - ic[0]) > 1:
        kq.append(f"mép trái khối {seg[0]} không thẳng mép icon {ic[0]} (QĐ779)")
    if abs(seg[1] - (g.get("hang_phai") or 0)) > 1:
        kq.append(f"mép phải khối {seg[1]} không thẳng mép phải hàng {g.get('hang_phai')} (QĐ678)")
    if abs(seg[1] - max(n["r"] for n in nut)) > 3 or abs(min(n["l"] for n in nut) - seg[0]) > 3:   # cách B3: 03 nút giãn đều hết khối, không tràn khối
        kq.append(f"03 nút không giãn hết khối {seg}: {[(n['l'], n['r']) for n in nut]} (cách B3)")
    if g.get("de"):
        kq.append(f"linh vật đè nút: {g.get('de')}")
    return kq


def cham_m35(g):
    """T11-07 (QĐ678; không ngắt dòng giữa 01 cụm từ, không cắt chữ): bảng Lịch sử cập nhật – ô Nội dung đọc được ở mọi khổ máy tính."""
    if g.get("loi_man"):
        return [f"không đo được: {g.get('loi_man')}"]
    hang, kq = g.get("hang") or [], []
    if len(hang) != 3:
        return [f"ca rỗng: {len(hang)} hàng (cần 03 hàng mẫu)"]
    for h in hang:
        if h.get("thieu_o"):
            kq.append("hàng thiếu ô Nội dung / Ngày cài")
            continue
        if (h.get("nd_w") or 0) < 200:
            kq.append(f"bản {h.get('ban')}: ô Nội dung rộng {h.get('nd_w')} px < 200")
        if h.get("cat"):
            kq.append(f"bản {h.get('ban')}: chữ bị cắt")
        if h.get("bevo"):
            kq.append(f"bản {h.get('ban')}: tiếng bị bẻ 02 dòng {h.get('bevo')}")
        if h.get("ngoai"):
            kq.append(f"bản {h.get('ban')}: {h.get('ngoai')} ô ra ngoài hàng")
        if h.get("lech") is None or h["lech"] > 1:   # CDO SOAT-0112-CDO-T1107: số bản thẳng hàng ngày cài
            kq.append(f"bản {h.get('ban')}: số bản lệch ngày cài {h.get('lech')} px (QĐ678)")
    if g.get("cuon_ngang"):
        kq.append("trang cuộn ngang")
    return kq


def cham_m36(g):
    """Trò chuyện mới, khối trống: mọi dòng con cùng trục giữa với khung, lệch tối đa 01 px; khe giữa các dòng 10 px; không tràn ngang."""
    if g.get("loi_man") or not g.get("con"):
        return [g.get("loi_man") or "ca rỗng: khối trống không có dòng con"]
    kq = [f"{ten}: giữa {x} lệch giữa khung {g['than']}" for ten, x in g["con"] if abs(x - g["than"]) > 1]
    khe = g.get("khe") or []
    if len(khe) != len(g["con"]) - 1 or any(abs(x - 10) > 1 for x in khe):   # QĐ448, QĐ678
        kq.append(f"khe giữa các dòng {khe} (cần 10 px)")
    if g.get("mau_tran"):
        kq.append("hàng câu hỏi mẫu tràn khung")
    return kq + (["khối trống tràn ngang"] if g.get("tran") else [])


def cham_m39(g):
    """Trò chuyện (QĐ448, QĐ461): câu trả lời AI cách mép trái 14 trên điện thoại, chừa phải 38; máy tính mọi câu cùng một lề; không tràn ngang."""
    if g.get("loi_man") or not g.get("o"):
        return [g.get("loi_man") or "ca rỗng: không có câu trả lời nào"]
    kq, trai = [], 14 if g.get("mb") else (g["o"].get("dai") or {}).get("trai")
    for ten, x in g["o"].items():
        if not x:
            kq.append(f"{ten}: không thấy câu trả lời")
            continue
        if trai is None or abs(x["trai"] - trai) > 1:
            kq.append(f"{ten}: cách mép trái {x['trai']} (cần {trai})")
        if g.get("mb") and abs(x["phai"] - 38) > 1:
            kq.append(f"{ten}: vùng tin cách mép phải {x['phai']} (cần 38)")
        if x.get("tran"):
            kq.append(f"{ten}: tràn ngang")
    return kq


def cham_m40(g):
    """Trò chuyện (QĐ1110, QĐ747): hộp báo lúc giữ lại lần gửi nằm trên khối trích, cách ô nhập 08; bấm được nút bỏ trích; trích, chữ, tệp còn đủ."""
    if g.get("loi_man") or not g.get("o"):
        return [g.get("loi_man") or "ca rỗng: không có hộp báo nào"]
    kq = []
    for ten, x in g["o"].items():
        if not x:
            kq.append(f"{ten}: không thấy hộp báo hoặc khối trích")
            continue
        if x["de"] > 0 or not 7 <= x["khe"] <= 9:
            kq.append(f"{ten}: hộp báo đè khối trích {x['de']}, cách ô nhập {x['khe']} (cần 08)")
        if not x["bam"]:
            kq.append(f"{ten}: không bấm được nút bỏ trích")
        if x["con"] != [True, "Vì sao", 1]:
            kq.append(f"{ten}: mất trích, chữ hoặc tệp {x['con']}")
    return kq


def cham_day(d):
    """Điện thoại cuộn hết trang (QĐ681): dòng cuối nằm trên thanh tab, đầu màn đứng yên."""
    if not d or not d.get("cuon"):
        return ["ca rỗng: nội dung dài mà trang không cuộn được"]
    kq = [f"cuộn hết trang: dòng cuối {d['cuoi']} khuất dưới thanh tab {d['tab']}"] if d["cuoi"] > d["tab"] else []
    return kq + ([f"cuộn hết trang: đầu màn trôi {d['dau'][0]} → {d['dau'][1]}"] if abs(d["dau"][0] - d["dau"][1]) > 1 else [])


def cham_m38(g):
    """Màn Bộ mã chung trên điện thoại, 115 dòng giả ở từng bảng: cuộn tới cuối đủ 115/115 (QĐ685), cuộn hết trang (QĐ681)."""
    if g.get("loi_man") or not g.get("hang"):
        return [g.get("loi_man") or f"ca rỗng: {g.get('hang')} SKU (cần 115)"]
    thieu = {k: n for k, n in {**(g.get("bang") or {}), "sku": g["hang"]}.items() if n != 115}
    if thieu:
        return [f"cuộn tới cuối còn thiếu dòng (cần 115): {thieu}"]
    return cham_day(g.get("day"))


def cham_m37(g):
    """Màn Cổng nạp: 04 ô đếm cùng cỡ, thẳng hàng; 24 lô; không tràn; nút điện thoại cao từ 44 px; hộp Xem trước nằm trọn màn, đủ 20 hàng;
    điện thoại cuộn hết trang: dòng cuối nằm trên thanh tab, đầu màn đứng yên (QĐ681)."""
    if g.get("loi_man"):
        return [g["loi_man"]]
    kq, o4 = [], g.get("o4") or []
    if len(o4) != 4 or g.get("hang") != 24:
        return [f"ca rỗng: {len(o4)} ô đếm (cần 04), {g.get('hang')} lô (cần 24)"]
    if max(o[2] for o in o4) - min(o[2] for o in o4) > 1 or max(o[3] for o in o4) - min(o[3] for o in o4) > 1:
        kq.append(f"04 ô đếm khác cỡ: {[o[2:] for o in o4]}")
    if g.get("cat"):   # KT-01210-22: 04 ô bằng nhau nhưng dòng phụ vẫn hiện đủ chữ
        kq.append(f"dòng phụ của ô đếm bị cắt chữ: {g['cat']}")
    hang = sorted({o[1] for o in o4})
    if len(hang) != (2 if g.get("mb") else 1):
        kq.append(f"04 ô đếm lệch hàng: {hang}")
    if g.get("tran") or g.get("tran_o"):
        kq.append(f"tràn ngang: trang {g.get('tran')}, khối {g.get('tran_o')}")
    if g.get("mb"):
        kq += [f"nút {n[0]} cao {n[2]} px (cần từ 44)" for n in g.get("nut") or [] if n[2] < 44]
        kq += cham_day(g.get("day"))
    h = g.get("hop")
    if not h or h[0] < 0 or h[1] < 0 or h[0] + h[2] > g["W"] + 1 or h[1] + h[3] > g["cao"] + 1 or g.get("bang") != 20:
        kq.append(f"hộp Xem trước {h} (màn {g['W']} × {g['cao']}), {g.get('bang')} hàng (cần 20)")
    return kq


def cham(bai, d):
    """Trả danh sách lỗi (rỗng = đạt) của 01 ca theo ngưỡng của phiếu dựng mục 5.2."""
    g, kq = d.get("gt") or {}, []
    if d.get("loi"):
        return ["lỗi chạy: " + str(d["loi"])[:120]]
    dt = d["kho"].startswith("390")
    if bai == "M01D" and str(d.get("ten", "")).startswith("M34_"):   # SUA-CHUNG-360: ca M34 đi chung lượt M01D (giữ 48 lượt)
        return cham_m34(g, str(d.get("ten")))
    if bai == "M11" and str(d.get("ten", "")).startswith("M35_"):   # T11-07: ca M35 đi chung lượt M11
        return cham_m35(g)
    if bai == "M32" and d.get("ten") == "M36_tcrong":   # 0.12.8 (QĐ678): ca M36 đi chung lượt M32 (giữ số lượt)
        return cham_m36(g)
    if bai == "M32" and d.get("ten") == "M37_congnap":   # 0.12.8 T128-04: ca M37 đi chung lượt M32 (giữ số lượt)
        return cham_m37(g)
    if bai == "M32" and d.get("ten") == "M38_bomachung":   # 0.12.8 (QĐ681): ca M38 đi chung lượt M32
        return cham_m38(g)
    if bai == "M32" and d.get("ten") == "M39_letin":   # 0.12.10 T1210-13: ca M39 đi chung lượt M32
        return cham_m39(g)
    if bai == "M32" and d.get("ten") == "M40_hoptrich":   # 0.12.10 KT-01210-08: ca M40 đi chung lượt M32
        return cham_m40(g)
    if bai in ("M01", "M01K", "M01H", "M01D", "M01L"):   # KEP-MT: M01K, QĐ767: M01H chấm như M01; SUA-P08-DS: M01D như M01 + phải có hàng cuộc
        if bai == "M01L" and g.get("so_nut", 0) < (2 if str(d.get("ten", "")).endswith("_anh") else 1):   # SUA-T1006-H13: ca phải có nút sát mép
            kq.append(f"ca rỗng: {g.get('so_nut')} nút ở dòng Hình ngăn Linh vật (trước ảnh cần 01, sau ảnh cần 02)")
        if bai == "M01D" and (not g.get("ds_mb") or not g.get("so_ba")):
            kq.append(f"ca rỗng: dạng danh sách {g.get('ds_mb')}, {g.get('so_ba')} nút ⋯ hiện (cần ≥ 01)")
        if bai == "M01D" and "_chan_" in str(d.get("ten")) and not g.get("so_chan"):   # O2 CDA mục 103: ca chân phải có nút chân hiện
            kq.append("ca rỗng: 0 nút chân danh sách (#tc-chan) hiện")
        if g.get("so_de"):
            kq.append(f"đè {g['so_de']}: {g['de'][:2]}")
        if g.get("so_che"):
            kq.append(f"che {g['so_che']}: {g['che'][:2]}")
    elif bai == "M01T":   # DUNG-P13 B (CPO 06/12/2026; CDA phiếu 23 mục 97): đè thật phải bắt được, ca hộp bao không được tính
        cap = {frozenset(re.findall(r"#(m01t-\w)", x[0] + " " + x[1])) for x in g.get("de") or []}
        for can in ("ab", "cn", "de", "hi", "jk", "qr"):
            if frozenset("m01t-" + c for c in can) not in cap:
                kq.append(f"không bắt được đè thật m01t-{can[0]} × m01t-{can[1]}")
        for xanh in ("fg", "lm", "op"):
            if frozenset("m01t-" + c for c in xanh) in cap:
                kq.append(f"tính nhầm đè m01t-{xanh[0]} × m01t-{xanh[1]}")
        if g.get("so_de") != 6 or g.get("so_che"):   # khối thử chỉ có 06 cặp đè cố ý, 0 nút bị che – thừa là các ca đè lẫn nhau / trang có lỗi
            kq.append(f"số cặp đè {g.get('so_de')} (phải 6), che {g.get('so_che')}: {(g.get('de') or [])[:3]}")
        dg = g.get("dong") or {}   # khối thử đúng hình: câu c, d, h, l ≥ 02 dòng, j ≥ 03 dòng; m ở khoảng trống cuối dòng ngắn trong hộp bao; q tràn khung 100
        if not dg or min(dg.get(x) or 0 for x in "cdhl") < 2 or (dg.get("j") or 0) < 3 or (dg.get("l_trong") or 0) < 2 or (dg.get("q_tran") or 0) < 10 or (dg.get("o_tran") or 0) < 10:   # o_tran: CDA NÊN mục 98.2 – ca o × p còn tác dụng
            kq.append(f"khối thử sai số dòng (phông khác?): {dg}")
        b = g.get("bao") or {}
        if not g.get("co_khoi") or (b.get("fg") or 0) <= 1 or (b.get("lm") or 0) <= 1:
            kq.append(f"ca xanh không đúng kiểu hộp bao: khối {g.get('co_khoi')}, giao hộp bao {b}")
    elif bai == "M01U":   # SUA-M01-CUON (CPO 06/12/2026 QĐ723; QĐ681 (4); QA bản đồ SUA-M01-CUON): phần đã cuộn khỏi khung không tính, đè thật vẫn bắt
        def cap_cua(x):
            s = x[0] + " " + x[1]
            return frozenset(re.findall(r"#(m01u-[a-e])", s) + (["lv"] if ".lvn-than" in s else []))   # tên phần tử: "#m01u-d" + lớp / thẻ liền sau
        cap = {cap_cua(x) for x in g.get("de") or []}
        can = [frozenset({"m01u-c", "m01u-d"})] + ([frozenset({"m01u-e", "lv"})] if dt else [])
        for x in can:
            if x not in cap:
                kq.append(f"không bắt được đè thật {' × '.join(sorted(x))}")
        if frozenset({"m01u-a", "m01u-b"}) in cap or any("#m01u-a" in " ".join(x) for x in g.get("che") or []):
            kq.append("tính nhầm nút đã cuộn khỏi khung (m01u-a)")
        if not g.get("co_khoi") or (dt and not g.get("lv")) or (dt and (g.get("k3_cuon") or 0) < 150):
            kq.append(f"ca rỗng: khối {g.get('co_khoi')}, linh vật {g.get('lv')}, khung e đã cuộn {g.get('k3_cuon')}")
        if g.get("so_de") != len(can) or any(not ("#m01u-e" in " ".join(x) or ".lvn-than" in " ".join(x)) for x in g.get("che") or []):
            kq.append(f"số cặp đè {g.get('so_de')} (phải {len(can)}), che {g.get('so_che')}: {(g.get('de') or [])[:3]} {(g.get('che') or [])[:2]}")
    elif bai == "M02":
        for i, x in enumerate(g.get("lech") or []):
            if x is not None and x > 0.5:
                kq.append(("thanh trên" if dt and i == 0 else "thanh tab" if dt else "đầu màn" if i == 0 else "cụm nút") + f" lệch {x}")
        if g.get("cum_trong_khung") is False and not dt:
            kq.append("cụm 03 nút ra ngoài khung")
    elif bai == "M03":
        for x in g.get("kq") or []:
            if x.get("ngoai_px"):
                kq.append(f"ô nhập ngoài khung {x['ngoai_px']} px (vị trí {x['vt']})")
        ds = [x for x in g.get("kq") or [] if x.get("mep_tab") is not None]   # 390: SOAT-GD-0101 (02) – hở 4,5 px, nhảy khi cuộn (4c73aa0)
        if dt and (len(ds) != 3 or any(x.get("day_khoi") is None or x["day_khoi"] != x["mep_tab"] for x in ds)   # L02-05PX: khít 0 px
                   or len({x["day_khoi"] for x in ds}) != 1):
            kq.append(f"đáy khối nhập ≠ mép trên thanh tab / đổi khi cuộn: {[(x.get('vt'), x.get('day_khoi'), x.get('mep_tab')) for x in ds]}")
    elif bai == "M05":
        if g.get("so_vuot"):
            kq.append(f"vượt mép {g['so_vuot']}: {g['vuot'][:2]}")
        if g.get("so_cat_khong_cham"):
            kq.append(f"chữ cắt không dấu …: {g['cat_khong_cham'][:2]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if g.get("so_vach_trai"):
            kq.append(f"vạch màu mép trái: {g['vach'][:2]}")
        for n in g.get("nhom") or []:   # QĐ674: icon 16 trước tên nhóm; QĐ869 + QĐ870 (13/12/2026) thêm icon nhóm TRÒ CHUYỆN (thay "không icon" QĐ842)
            icon_can = [16, 16]
            if n.get("co") != "13px" or n.get("icon") != icon_can or (n.get("stroke_icon") and n["stroke_icon"] != n.get("mau_chu")):
                kq.append(f"nhóm {n.get('ten')}: cỡ {n.get('co')}, icon {n.get('icon')}, nét {n.get('stroke_icon')} / chữ {n.get('mau_chu')}")
    elif bai == "M06":
        for k in ("dau_man", "tc_hang"):
            if g.get(k) and not gan(g[k]["tam"], 37):
                kq.append(f"{k} tâm {g[k]['tam']} (cần 37)")
        if g.get("logo") and not gan(g["logo"]["tam"], LOGO_TAM):   # QĐ870
            kq.append(f"logo tâm {g['logo']['tam']} (cần {LOGO_TAM})")
        moc = g.get("dau_man") or g.get("tc_dau")   # QĐ870: đường kẻ chân logo cùng độ cao đường kẻ khối đầu màn
        if not g.get("logo_ke") or not moc or not gan(g["logo_ke"]["tam"], moc["hop"][1] + moc["hop"][3] - 0.5, 1):
            kq.append(f"đường kẻ chân logo {g.get('logo_ke')} ≠ viền dưới khối đầu màn {moc and moc['hop']}")
        for k in ("tc_loc" if g.get("tc_loc") else "tc_tim",):   # 0.11.0 P14 (TC_thumuc): hàng lọc thư mục đứng đầu cột 2 (QĐ678) – giữ nguyên
            if g.get(k) and not (gan(g[k]["hop"][1], 74) and gan(g[k]["hop"][3], 40)):
                kq.append(f"{k} {g[k]['hop']} (cần 74–114)")
        # S8 cách C (QĐ678, QĐ682, QĐ842; CPO chọn): mục Trò chuyện AI đỉnh GHIM_MO; tâm tiêu đề TRÒ CHUYỆN = tâm hàng lọc, tâm mục = tâm ô tìm (± 01)
        if g.get("muc_tc") and not (gan(g["muc_tc"]["hop"][1], GHIM_MO) and gan(g["muc_tc"]["hop"][3], 40)):
            kq.append(f"muc_tc {g['muc_tc']['hop']} (cần đỉnh {GHIM_MO}, cao 40)")
        if g.get("muc_tc") and not g.get("tc_nhom"):   # CPO 12/12 (góp ý CDA 6.37.41): thiếu số đo tiêu đề nhóm thì báo, không lọt im lặng
            kq.append("thiếu số đo tiêu đề TRÒ CHUYỆN (nav.menu .nhom-nut.giu)")
        if g.get("tc_loc") and g.get("tc_nhom") and not gan(g["tc_nhom"]["tam"], g["tc_loc"]["tam"], 1):
            kq.append(f"tiêu đề TRÒ CHUYỆN tâm {g['tc_nhom']['tam']} ≠ hàng lọc tâm {g['tc_loc']['tam']}")
        if g.get("tc_loc") and g.get("tc_tim") and g.get("muc_tc") and not gan(g["muc_tc"]["tam"], g["tc_tim"]["tam"], 1):
            kq.append(f"mục Trò chuyện AI tâm {g['muc_tc']['tam']} ≠ ô tìm tâm {g['tc_tim']['tam']}")
        if g.get("chan") and not gan(g["chan"]["hop"][3], 52):
            kq.append(f"chân cao {g['chan']['hop'][3]} (cần 52)")
        if g.get("chan") and g.get("tc_nhap") and not gan(g["chan"]["hop"][1] + g["chan"]["hop"][3], g["tc_nhap"]["hop"][1] + g["tc_nhap"]["hop"][3]):
            kq.append("đáy chân ≠ đáy ô nhập")
    elif bai == "M07":
        if d["ten"] == "M07_390":
            if g.get("vach_hien") or g.get("dai_hien"):
                kq.append("điện thoại còn vạch kéo / dải thu")
        else:
            tran = min(420, (g.get("tc") or 0) - 8 - 480 - 36)   # T10-02 (QĐ456, CPO TRA-HOI-T1002-BAICU): trừ dải 36 px – 1024: 280 → 244
            mong = {"0_macdinh": 260, "1_keo_nho": 240, "2_keo_lon": tran, "3_phim": min(292, tran), "4_bam_dup": 260,
                    "5_nho_tai_lai": min(300, tran), "6_thu": 56, "7_thu_tai_lai": 56, "8_mo_lai": 260, "9_don": 260}
            k = d["ten"].replace("M07_", "")
            if k in mong:
                can = 56 if k in ("6_thu", "7_thu_tai_lai") else max(240, min(mong[k], tran))   # T10-02: 1024 mọi ca kẹp trần 244
                if g.get("cot") != can:
                    kq.append(f"{k}: cột {g.get('cot')} (cần {can})")
            if k in ("6_thu", "7_thu_tai_lai") and len(g.get("dai_nut") or []) != 3:
                kq.append(f"{k}: dải có {len(g.get('dai_nut') or [])} nút (cần 03)")
    elif bai == "M32" and d.get("ten") == "M33_giongnoi":   # T10-10b (QĐ779, QĐ447, QĐ772, Linhvat_06; CDO SOAT-T1010b (4))
        if g.get("loi_man"):
            kq.append(f"không đo được: {g.get('loi_man')}")
        else:
            o, t, cw = g["o"], g["t"], g.get("cw") or 0
            if (g.get("sw") or 0) > cw:
                kq.append(f"cuộn ngang: bề rộng trang {g.get('sw')} > khung {cw}")
            gi = g.get("giong") or []
            if sorted(x.get("chu") for x in gi) != sorted(M33_O_TOITHIEU):
                kq.append(f"giọng trong ô chọn: {[x.get('chu') for x in gi]}")
            for x in gi:   # mỗi giọng khi đang chọn đều đủ chữ, ô không đổi chỗ
                can = M33_O_TOITHIEU.get(x.get("chu"), 999)
                if x["o"][2] - x["o"][0] < can:
                    kq.append(f"đang chọn {x.get('chu')}: ô rộng {x['o'][2] - x['o'][0]:.1f} < {can} – cụt chữ")
                if x["o"] != o or x["t"] != t:
                    kq.append(f"đổi giọng làm xê dịch ô / Thử loa: {x}")
            if max(o[2], t[2]) > cw + 0.5 or min(o[0], t[0]) < -0.5:
                kq.append(f"ô chọn / Thử loa ra ngoài màn: {o}, {t} (khung {cw})")
            duoi = t[1] >= o[3] - 0.5
            if not duoi and abs((o[1] + o[3]) / 2 - (t[1] + t[3]) / 2) > 2:
                kq.append(f"Thử loa lệch hàng ô chọn: {o}, {t}")
            if duoi and abs(t[2] - g.get("tr_phai", 0)) > 1:
                kq.append(f"Thử loa hàng dưới không canh phải: {t[2]} ≠ {g.get('tr_phai')}")
            ic = g.get("ic")   # QĐ779: điện thoại bỏ thụt – mép trái ô chọn thẳng mép trái icon của dòng
            if (g.get("W") or 9999) < 768 and (not ic or abs(o[0] - ic[0]) > 1):
                kq.append(f"khổ {g.get('W')}: mép trái ô chọn {o[0]} không thẳng mép icon {ic and ic[0]} (QĐ779)")
            mong = M33_THU_HANG_DUOI.get(g.get("W"))
            if mong is not None and duoi != mong:
                kq.append(f"khổ {g.get('W')}: Thử loa hàng dưới {duoi}, số đo ghim {mong}")
    elif bai == "M32":   # SUA-C907-NHAN (CPO 06/12/2026; Quychuan 121, QĐ772; bộ đo CDO 133 ca_nhan_450.mjs)
        if g.get("loi_man"):
            kq.append(f"không đo được: {g.get('loi_man')}")
        else:
            if g.get("so_nhan") != 27:
                kq.append(f"đo {g.get('so_nhan')} / 27 nhãn")
            hong = [x for x in g.get("kq") or [] if x.get("loi")]
            if hong:
                kq.append(f"{len(hong)} / 27 nhãn lỗi: " + "; ".join(x["nhan"] + " – " + ", ".join(x["loi"]) for x in hong[:4]))
            if (g.get("sw") or 0) > (g.get("cw") or 0):
                kq.append(f"cuộn ngang: bề rộng trang {g.get('sw')} > khung {g.get('cw')}")
            c = g.get("ds_cx")
            if not c or c[0] < -0.5 or c[2] > (g.get("cw") or 0) + 0.5 or c[1] < -0.5:
                kq.append(f"danh sách cảm xúc không mở hoặc ra ngoài màn: {c}")
            if not g.get("mb") and g.get("so_rieng"):   # CDA mục 102 N1a: máy tính không có hàng riêng
                kq.append(f"máy tính có {g.get('so_rieng')} nhãn hàng riêng (cần 0)")
            mong = M32_SO_RIENG.get(g.get("W"))   # CDA 119 G15 d: ghim số đo thật từng khổ
            if mong is not None and g.get("so_rieng") != mong:
                kq.append(f"khổ {g.get('W')}: {g.get('so_rieng')} / 27 nhãn hàng riêng, số đo ghim {mong}")
            o1 = g.get("o1")   # O1 (CPO 06/12/2026, QĐ723 căn cứ QĐ772): chạm tin khác → nhãn tin cũ bỏ hàng riêng
            if g.get("mb") and g.get("so_rieng"):
                if not o1 or o1.get("loi"):
                    kq.append(f"không đo được ca chạm tin khác: {o1}")
                elif o1.get("rieng_con") or o1.get("mo") or not o1.get("khac_mo"):
                    kq.append(f"chạm tin khác: tin cũ còn hàng riêng hoặc còn mở: {o1}")
    elif bai == "M31":   # SUA-C907 (CPO 06/12/2026: hộp trọn trong màn, ✕ trong màn, đè ô nhập 0, bấm ✕ đóng được; QĐ763 0 che hàng nút tin cuối)
        if g.get("loi_man"):
            kq.append(f"không đo được: {g.get('loi_man')}")
        else:
            cw, h, x, n, me = g.get("cw"), g.get("hop"), g.get("x"), g.get("nhap"), g.get("meta")
            if not g.get("mo"):
                kq.append("chạm tin AI không hiện hàng nút")
            if g.get("W") != cw or (g.get("sw") or 0) > cw:
                kq.append(f"khung nhìn giãn: cửa sổ {g.get('W')}, khung {cw}, bề rộng trang {g.get('sw')}")
            if h[0] < -0.5 or h[2] > cw + 0.5:
                kq.append(f"hộp báo ra ngoài màn: {h} (khung {cw})")
            if x[0] < -0.5 or x[2] > cw + 0.5:
                kq.append(f"nút ✕ ra ngoài màn: {x}")
            de = max(0, min(h[2], n[2]) - max(h[0], n[0])) * max(0, min(h[3], n[3]) - max(h[1], n[1]))
            if de > 0:
                kq.append(f"hộp đè ô nhập {de:.0f} px²: hộp {h}, ô nhập {n}")
            if me[3] > h[1] + 0.5:
                kq.append(f"hộp che hàng nút tin AI: đáy hàng {me[3]} > đỉnh hộp {h[1]}")
            if (g.get("so_nut") or 0) < 4 or g.get("nut_ngoai"):
                kq.append(f"hàng nút tin AI: {g.get('so_nut')} nút hiện (cần ≥ 04), {g.get('nut_ngoai')} nút ra ngoài vùng tin")
            t = g.get("than")   # CPO 06/12/2026 (QĐ723; QĐ766 dải 38, QĐ767; CDA mục 98.6): vùng tin không lấn dải 38 bên phải
            if not t or t[2] > cw - 38 + 0.5:
                kq.append(f"vùng tin lấn dải 38: mép phải {t[2] if t else None} > {cw - 38}")
            for ten, hg in (("nhãn dài", g.get("dai")), ("nhãn ngắn", g.get("ngan"))):   # L1–L3 (CPO 06/12/2026; bản vẽ 68 tc0110.js 26–27 + 376; QĐ678)
                ds = (hg or {}).get("hang") or []
                gio = [h_ for h_ in ds if "gio" in h_]
                if len(gio) != 1 or gio[0] != ["gio"]:
                    kq.append(f"{ten}: giờ không đứng riêng 01 hàng: {ds}")
                if not ds or ds[-1] == ["nut"]:
                    kq.append(f"{ten}: nút đứng một mình ở hàng cuối: {ds}")
                if (hg or {}).get("rieng"):   # QĐ772: nhãn không vừa ô → hàng riêng dưới hàng nút, canh phải
                    if len(ds) != 3 or ds[2] != ["nhan"] or (ds[1] or [None])[-1] != "nut":
                        kq.append(f"{ten}: nhãn hàng riêng nhưng hàng không đúng (giờ / nút … cảm xúc / nhãn): {ds}")
                    le = (hg or {}).get("le")
                    if le is None or abs(le) > 1:
                        kq.append(f"{ten}: nhãn hàng riêng không canh phải (lề {(hg or {}).get('le')})")
                else:
                    if len(ds) != 2:   # bản vẽ tc0110.js 376: giờ + 01 hàng nút · nhãn · cảm xúc (CDO SOAT-L1L3)
                        kq.append(f"{ten}: {len(ds)} hàng (bản vẽ 02 hàng): {ds}")
                    if ((hg or {}).get("cao") or 0) > 44.5:   # QĐ772: cao hơn 44 thì phải xuống hàng riêng
                        kq.append(f"{ten}: nhãn cao {(hg or {}).get('cao')} > 44 mà không xuống hàng riêng")
                    nc = (hg or {}).get("nhan_cx")
                    if nc is None or nc < -0.5 or nc > 12.5:   # bản dựng: lề trái nút cảm xúc 08 + khe hàng 04
                        kq.append(f"{ten}: nhãn không dồn phải sát nút cảm xúc (khe {nc}, cần 0–12)")
            # CDA mục 102 N1b sửa theo QĐ772 (anh "A chọn B." 06/12/2026 16:55; CPO HOI-T1010b-M31 07/12/2026; CDA 119 G15 a–b): nhãn ngắn vừa ô
            # thì giữ chỗ (02 hàng, khe 0–12 – chấm ở vòng trên); không vừa thì hàng riêng dưới hàng nút, canh phải, đủ chữ, 0 tràn, không "…"
            ng = g.get("ngan") or {}
            if ng.get("vua") is None:
                kq.append("nhãn ngắn: không đo được vừa ô")
            elif ng.get("vua") and ng.get("rieng"):
                kq.append("nhãn ngắn vừa ô mà xuống hàng riêng")
            elif not ng.get("vua") and not ng.get("rieng"):
                kq.append("nhãn ngắn không vừa ô mà không xuống hàng riêng")
            if ng.get("rieng"):
                chu = (ng.get("chu") or "").replace(" ", " ")
                if chu != "Claude · Code · Opus" or "…" in chu or ng.get("cat") == "ellipsis":
                    kq.append(f"nhãn ngắn hàng riêng không đủ chữ: {ng.get('chu')!r} (cắt {ng.get('cat')})")
                if (ng.get("tran") or 0) > 0.5:
                    kq.append(f"nhãn ngắn hàng riêng tràn ngang {ng.get('tran')}")
            mong = M31_NGAN_RIENG.get(g.get("W"))   # CDA 119 G15 d: ghim số đo thật từng khổ
            if mong is not None and bool(ng.get("rieng")) != mong:
                kq.append(f"nhãn ngắn khổ {g.get('W')}: hàng riêng {bool(ng.get('rieng'))}, số đo ghim {mong}")
            phu = g.get("phu") or []   # CDA mục 100: lưới L1–L3 chỉ cho dòng mô hình; dòng phụ .mh-vang / .tn-tocdo giữ flex, không canh phải
            if len(phu) != 2 or any(p.get("display") != "flex" or p.get("canh") == "right" for p in phu):
                kq.append(f"dòng phụ trong tin bị đổi dạng: {phu}")
        if g.get("dong") is not True:
            kq.append("bấm ✕ không đóng hộp báo")
    elif bai == "M30":   # SUA-C905 (CPO 06/12/2026; luật T905 CDO 117; QĐ766)
        b, du, w = g.get("bang"), g.get("duoi"), g.get("W")
        if g.get("loi_man") or not b or not du:
            kq.append(f"không đo được: {g.get('loi_man')}")
        else:
            if b[0] < max(12, du[0]) - 0.5:
                kq.append(f"bảng lấn trái: {b[0]} < {max(12, du[0])}")
            if b[2] > du[2] + 0.5 or b[2] > w - 12 + 0.5:
                kq.append(f"bảng tràn phải: {b[2]} (khung {du[2]}, cửa sổ − 12 = {w - 12})")
            if b[1] < -0.5:
                kq.append(f"bảng tràn đầu màn: {b[1]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
    elif bai == "M19":   # 0.11.0 T10-02 (QĐ456, QĐ701, QĐ765, QĐ766; Phieudung dòng 463; CDO 127)
        dai = 38 if g.get("mb") else 36
        if g.get("de_dai") is None or g.get("de_dai"):
            kq.append(f"phần tử đè dải {dai} px: {g.get('de_dai')}")
        mep = (g.get("giua_phai") or 0) - dai
        if not (gan(g.get("than_phai"), mep) and gan(g.get("day_phai"), mep)):
            kq.append(f"vùng tin / khối ô nhập dừng {g.get('than_phai')} / {g.get('day_phai')} (cần {mep})")
        if d["kho"].startswith("1440") and not gan(g.get("than_phai"), 1395):
            kq.append(f"1440: vùng tin dừng {g.get('than_phai')} (cần 1395)")
        if g.get("noi_phai") is None or g["noi_phai"] > mep + 0.5:
            kq.append(f"nội dung tràn qua mép dải: {g.get('noi_phai')} > {mep}")
        if d["kho"].startswith("1024") and g.get("cot") != 244:
            kq.append(f"1024: cột {g.get('cot')} (cần trần 244)")
        if not g.get("mb") and not g.get("co_cuon"):   # điện thoại: thanh cuộn nổi (rộng 0) – đè vùng tin đo bằng de.than
            kq.append("vùng tin không có thanh cuộn (cần cuộc 300 tin)")
        if g.get("so_lv") != 1 or any((g.get("de") or {"?": 1}).values()):
            kq.append(f"linh vật nép: {g.get('so_lv')} con, đè {g.get('de')}")
        if g.get("tran"):
            kq.append("trang cuộn ngang")
    elif bai == "M08" and d["ten"] == "M08_tk":   # SUA-M08-VCTK (CPO 06/12; QĐ770, QĐ774): tài khoản đã nối trong khung .vc-tk
        vc = g.get("vc") or []
        if {(x.get("tk") or "").split(":")[0] for x in vc} != {"claude", "chatgpt"}:
            kq.append(f"không đo được khung .vc-tk của 02 gói: {[x.get('tk') for x in vc]}")
        for x in vc:
            for k in ("ten", "tt"):
                if not x.get(k):
                    kq.append(f"khung {x.get('tk')} thiếu dòng {k}")
                elif x[k].get("vo_tung_tu"):
                    kq.append(f"chữ vỡ từng từ: khung {x.get('tk')} dòng {k} {x[k]}")
    elif bai == "M08":
        if len(set(g.get("top") or [])) > 1 or len(set(g.get("cao") or [])) > 1:
            kq.append(f"03 thẻ lệch: top {g.get('top')}, cao {g.get('cao')}")
        r = g.get("rong") or []
        if r and max(r) - min(r) > 1:
            kq.append(f"03 thẻ khác rộng {r}")
        if not dt:
            nut = [x for x in g.get("nut_chinh") or [] if x]
            if len({x[0] for x in nut}) > 1:
                kq.append(f"nút chính khác đường {nut}")
            hang = [x for x in g.get("hang_nut") or [] if x]
            cp = [x for x in g.get("chi_phi") or [] if x]
            if hang and cp and not gan(max(x[1] for x in hang), cp[0][1], 1):
                kq.append(f"dòng Chi phí {cp[0]} không cùng đáy hàng nút {hang}")
        for x in (g.get("ten") or []) + (g.get("mo_ta") or []):
            if x and x.get("vo_tung_tu"):
                kq.append("chữ vỡ từng từ")
    elif bai == "M10":
        if not (g.get("lech_day", 9) <= 0.5 and g.get("muc_cuoi_tron") is not False and not g.get("trang_troi")):
            kq.append(f"lệch đáy {g.get('lech_day')}, mục cuối trọn {g.get('muc_cuoi_tron')}, trang trôi {g.get('trang_troi')}")
    elif bai == "M11":
        mo, thu = g.get("mo") or {}, g.get("thu") or {}
        if not (mo.get("logo") and gan(mo["logo"]["tam"], LOGO_TAM)):   # QĐ870
            kq.append(f"logo {mo.get('logo')}")
        if not (mo.get("ghim") and gan(mo["ghim"]["hop"][1], GHIM_MO)):
            kq.append(f"ghim {mo.get('ghim')}")
        if not (mo.get("chan") and gan(mo["chan"]["hop"][3], 52)) or mo.get("chu_thu_gon_hien"):
            kq.append(f"chân {mo.get('chan')}, chữ Thu gọn menu hiện {mo.get('chu_thu_gon_hien')}")
        ht = g.get("hien_them") or {}
        if ht and mo.get("he_thong") and ht.get("he_thong") and not gan(mo["he_thong"]["hop"][1], ht["he_thong"]["hop"][1]):
            kq.append("HỆ THỐNG trôi khi mở Hiện thêm")
        if thu.get("nav_rong") != 68 or not (thu.get("ghim") and gan(thu["ghim"]["hop"][1], 74)):
            kq.append(f"thu gọn: rộng {thu.get('nav_rong')}, ghim {thu.get('ghim')}")
        if thu.get("gd") or thu.get("chu_cat"):   # LOI-THU-GDSAU (4c73aa0): thu gọn còn lộ ô Hiện thêm, chữ bị cắt
            kq.append(f"thu gọn: ô Hiện thêm {thu.get('gd')}, chữ cắt {thu.get('chu_cat')}")
        if mo.get("chu_cat"):
            kq.append(f"chữ cắt / tràn thanh trái: {mo.get('chu_cat')}")
    elif bai == "M12":
        if d["ten"] == "M12_thongbao":
            if not g.get("co_chan") or not g.get("cd_chan") or not g.get("chan_trai") or not gan(g["cd_chan"][1], g["chan_trai"][1]):
                kq.append(f"dải chân {g.get('cd_chan')} ≠ chân thanh trái {g.get('chan_trai')}")
        elif g.get("co_chan"):
            kq.append("ngăn không có ghi chú mà có dải")
        for k in ("khoi_menu", "khoi_ct"):
            if g.get(k) and g.get("chan_trai") and not gan(g[k][1] + g[k][3], g["chan_trai"][1] + g["chan_trai"][3]):
                kq.append(f"đáy {k} ≠ đáy chân thanh trái")
    elif bai == "M14":   # 0.11.0 P7 (phiếu mục 5): màn 27 – danh sách, chi tiết, lỗi khuôn
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        tt = d["ten"].replace("M14_", "")
        if (tt == "ds" and g.get("so_hang") != 6) or (tt == "loi" and g.get("so_dong_loi") != 3) or (tt == "ct" and not g.get("co_ct")):
            kq.append(f"dữ liệu giả chưa vẽ: {g.get('so_hang')} dòng, {g.get('so_dong_loi')} dòng lỗi, chi tiết {g.get('co_ct')}")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "vượt mép khối"), ("so_vach_trai", "vach", "vạch màu mép trái"),
                            ("so_tuong_phan", "tuong_phan", "tương phản dưới 4,5")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if dt:
            if any(h < 44 for h in g.get("nut_chan") or []):
                kq.append(f"nút chân khối thấp hơn 44: {g.get('nut_chan')}")
        else:
            if not g.get("muc27_on") or g.get("muc27_tron") is False:
                kq.append(f"mục 27 chọn {g.get('muc27_on')}, trọn trong khối giữa {g.get('muc27_tron')}")
            if not (g.get("logo") and gan(g["logo"]["tam"], LOGO_TAM)) or not (g.get("ghim") and gan(g["ghim"]["hop"][1], GHIM_MO)):   # QĐ870
                kq.append(f"thanh trái lệch: logo {g.get('logo')}, ghim {g.get('ghim')}")
            ct, ch, kh = g.get("chan_trai"), g.get("chan"), g.get("khoi")
            if not (ct and gan(ct["hop"][3], 52)):
                kq.append(f"chân thanh trái {ct}")
            if not (ct and kh and gan(kh[1] + kh[3], ct["hop"][1] + ct["hop"][3])):
                kq.append(f"đáy khối {kh} ≠ đáy chân thanh trái {ct and ct['hop']}")
            if not (ct and ch and gan(ch["hop"][1], ct["hop"][1])):
                kq.append(f"dải chân khối {ch and ch['hop']} ≠ hàng chân thanh trái {ct and ct['hop']}")
    elif bai == "M28":   # 0.11.0 P12 (PD39–PD41; QĐ575, QĐ678): như M14 + khối P12 đúng trạng thái + 03 bài đo Cửa 0 (đè, đầu màn đứng yên, ô nhập)
        tt = d["ten"].replace("M28_", "")
        if tt == "doi":
            if not g.get("co_dau") or (g.get("lech_dau") or 0) > 0 or g.get("cuon_ngang"):
                kq.append(f"đổi 09 trạng thái: đầu màn / khối lệch {g.get('lech_dau')} px, có đầu màn {g.get('co_dau')}, cuộn ngang {g.get('cuon_ngang')}")
            return kq
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        mong = {"loi": ("so_cach_sua", 5), "ai_cho": ("so_cach_sua", 4), "ai_loi": ("so_cach_sua", 4), "ts": ("so_ins", 1), "tach": ("so_o", 4), "dung": ("so_pl05", 1), "bao": ("bao_hien", True)}.get(tt)
        if not g.get("khoi_sua") or (mong and g.get(mong[0]) != mong[1]) or (tt == "ts" and g.get("so_del") != 1):
            kq.append(f"khối P12 chưa vẽ đúng: khối {g.get('khoi_sua')}, {mong and mong[0]} = {mong and g.get(mong[0])}, del {g.get('so_del')}")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "vượt mép khối"), ("so_vach_trai", "vach", "vạch màu mép trái"),
                            ("so_tuong_phan", "tuong_phan", "tương phản dưới 4,5")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if g.get("so_bao_de"):   # T2-07 (d) (QA KQ-T207-QA, QĐ678, CPO T2-07-D-TL, CDO T2-07-D-390-KQ): hộp báo không đè dòng / bộ đếm (đầu + cuối danh sách), 04 khổ
            kq.append(f"hộp báo đè {g['so_bao_de']}: {(g.get('bao_de') or [])[:3]}")
        cach = 12 if dt else 16   # bản vẽ 14: điện thoại 12, máy tính 16 (CDO T2-07d-KQ, T2-07-D-390-KQ)
        if tt == "bao" and not all(v is not None and abs(v - cach) <= 1 for v in (g.get("bao_chan"), g.get("bao_chan_cuoi"))):
            kq.append(f"hộp báo cách dải chân {g.get('bao_chan')} / {g.get('bao_chan_cuoi')} px ≠ {cach} (CDO T2-07d-KQ)")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if g.get("o_ngoai"):
            kq.append(f"ô chọn mục tách ra ngoài khối: {g.get('o_ngoai')}")
        if dt:
            if any(h < 44 for _, h in g.get("nut_sua") or []) or any(h < 44 for h in g.get("nut_chan") or []):
                kq.append(f"nút thấp hơn 44: khối {g.get('nut_sua')}, chân {g.get('nut_chan')}")
            if any(h < 44 for h in g.get("dong_o") or []):
                kq.append(f"dòng ô chọn thấp hơn 44: {g.get('dong_o')}")
        else:
            if not (g.get("logo") and gan(g["logo"]["tam"], LOGO_TAM)) or not (g.get("ghim") and gan(g["ghim"]["hop"][1], GHIM_MO)):   # QĐ870
                kq.append(f"thanh trái lệch: logo {g.get('logo')}, ghim {g.get('ghim')}")
            ct, ch, kh = g.get("chan_trai"), g.get("chan"), g.get("khoi")
            if not (ct and kh and gan(kh[1] + kh[3], ct["hop"][1] + ct["hop"][3])):
                kq.append(f"đáy khối {kh} ≠ đáy chân thanh trái {ct and ct['hop']}")
            if not (ct and ch and gan(ch["hop"][1], ct["hop"][1])):
                kq.append(f"dải chân khối {ch and ch['hop']} ≠ hàng chân thanh trái {ct and ct['hop']}")
    elif bai == "M15":   # 0.11.0 L-P8-2: dòng nhắc Q26 dưới 02 dòng mức bộ quy tắc chung (chữ 12 + icon, 0 vạch trái – QĐ575)
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        for k, nhan in (("ngay_duoi_dong_chan", "không nằm ngay dưới dòng mức không nhận"), ("tron_khoi", "vượt khối"),
                        ("icon", "thiếu icon triangle-alert"), ("co_chu", "chữ khác Q26")):
            if g.get(k) is not True:
                kq.append(nhan)
        if g.get("so_de"):
            kq.append(f"đè {g['so_de']}: {(g.get('de') or [])[:2]}")
        for k, nhan in (("chu_cat", "chữ bị cắt"), ("cuon_ngang", "trang cuộn ngang"), ("vach_trai", "vạch màu mép trái")):
            if g.get(k):
                kq.append(nhan)
        if not (g.get("tuong_phan") or 0) >= 4.5:
            kq.append(f"tương phản {g.get('tuong_phan')} dưới 4,5")
        if g.get("co_chu_px") != "12px":
            kq.append(f"cỡ chữ {g.get('co_chu_px')} khác 12px")
    elif bai == "M23":   # 0.11.0 P20 (phiếu mục 5, PD94): 03 thẻ cùng hàng / cùng cỡ, 0 đè, 0 tràn, tương phản, ổ khóa, 390 chỉ nút ≥ 44
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        if g.get("so_the") != 3:
            kq.append(f"số thẻ {g.get('so_the')} (cần 03)")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "vượt mép thẻ"), ("so_tuong_phan", "tuong_phan", "tương phản dưới 4,5")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if not g.get("co_khoa"):
            kq.append("thẻ Khóa API thiếu ổ khóa")
        t = g.get("the") or []
        if len(t) == 3 and not dt and (max(x[1] for x in t) - min(x[1] for x in t) > 1 or max(x[2] for x in t) - min(x[2] for x in t) > 1
                                      or max(x[3] for x in t) - min(x[3] for x in t) > 1):
            kq.append(f"03 thẻ lệch hàng / cỡ: {t}")
        if len(t) == 3 and dt and max(x[2] for x in t) - min(x[2] for x in t) > 1:
            kq.append(f"03 thẻ khác rộng: {t}")
        if dt and (g.get("nam_hien") or any(min(n) < 44 for n in g.get("nut") or [])):
            kq.append(f"điện thoại: tay nắm hiện {g.get('nam_hien')}, nút {g.get('nut')} (cần ≥ 44, cảm ứng {g.get('cam')})")
        if d["ten"] == "M23_sau" and (g.get("dau") != "chatgpt" or not (g.get("bao") or {}).get("trong")):
            kq.append(f"sau đổi: thẻ đầu {g.get('dau')}, hộp báo {g.get('bao')}")
    elif bai == "M24":   # 0.11.0 P20 (phiếu mục 5, PD95): kéo chuột → 01 lần A38; đầu màn 0 lệch; 0 cuộn ngang / trôi; 0 đè thanh trái; cảm ứng 0 kéo
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        if d["ten"] == "M24_cam":
            if not g.get("cam") or g.get("nam_hien") or g.get("a38") or any(n < 44 for n in g.get("nut") or []) or not g.get("nut"):
                kq.append(f"cảm ứng: (pointer: coarse) {g.get('cam')}, tay nắm hiện {g.get('nam_hien')}, A38 {g.get('a38')}, nút {g.get('nut')}")
        else:
            th = g.get("theo") or {}
            if g.get("a38") != 1:
                kq.append(f"số lần gửi A38 {g.get('a38')} (cần 01)")
            if d["ten"] == "M24_the" and g.get("dau") != "chatgpt":
                kq.append(f"thẻ đầu sau kéo {g.get('dau')} (cần chatgpt)")
            if d["ten"] == "M24_tk" and not g.get("tk02_truoc_01"):
                kq.append("tài khoản 02 chưa lên trước 01")
            if (th.get("dau_lech") or 0) > 0 or (th.get("troi") or 0) > 0 or (th.get("de_nav") or 0) > 0 or g.get("cuon_ngang"):
                kq.append(f"khi kéo: đầu màn lệch {th.get('dau_lech')}, trôi {th.get('troi')}, đè thanh trái {th.get('de_nav')}, cuộn ngang {g.get('cuon_ngang')}")
    elif bai == "M26":   # 0.11.0 P21 T4-08 (phiếu M26; PD113; QĐ575, QĐ678; CDO 5.428, CDO-C4-DOICHIEU (1)): như M22 + thẻ ≤ 720, mép trái = chữ tin AI
        chu = d.get("ten", "").endswith("_chu")   # ≤ 1 px; 390: Trước · Sau 01 cột + nhãn, nút ≥ 44; F2 0 phần tử lạ; mở / thu thân: đầu màn 0 lệch, ô nhập 0 che
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        mong = (5, 2, 5 if chu else 0, 0 if chu else 5, 1)
        if (g.get("so_the"), g.get("so_gon"), g.get("so_nut"), g.get("so_k17"), g.get("so_tai")) != mong or g.get("mo_mh") or g.get("tn_bao"):
            kq.append(f"khối: thẻ {g.get('so_the')}, gọn {g.get('so_gon')}, nút Lưu {g.get('so_nut')}, K17 {g.get('so_k17')}, Tải bản đang dùng {g.get('so_tai')},"
                      f" Mở Mô hình AI {g.get('mo_mh')}, tn-bao {g.get('tn_bao')} (cần {mong}, False, 0)")
        if (g.get("rong") or 0) > 720:
            kq.append(f"thẻ rộng {g.get('rong')} px (tối đa 720)")
        if g.get("mep") is None or g["mep"] > 1:
            kq.append(f"mép trái thẻ lệch chữ tin AI {g.get('mep')} px (tối đa 1)")
        if g.get("la_f2") != 0:
            kq.append(f"thẻ F2: {g.get('la_f2')} phần tử lạ")
        if g.get("lech") is None or g["lech"] > 0.5 or (g.get("lech_the") or 0) > 0.5:
            kq.append(f"mở / thu thân: đầu màn lệch {g.get('lech')}, đầu thẻ lệch {g.get('lech_the')} px")
        if g.get("che"):
            kq.append(f"ô nhập bị che {g['che']}")
        if dt and (g.get("cot") != 1 or not g.get("nhan")):
            kq.append(f"390: bảng Trước · Sau {g.get('cot')} cột, nhãn {g.get('nhan')} (cần 01 cột + nhãn)")
        if not dt and g.get("cot") != 3:
            kq.append(f"bảng Trước · Sau {g.get('cot')} cột (cần 03)")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "tràn khối"), ("so_cat", "cat", "chữ bị cắt"), ("so_tuong_phan", "tuong_phan", "chữ dưới 4,5"),
                            ("so_icon", "icon", "icon dưới 3"), ("so_vien", "vien", "viền nút dưới 3"), ("so_vach_trai", "vach_trai", "vạch mép trái (QĐ575)")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if dt and any(min(n) < 44 for n in g.get("nut") or []):
            kq.append(f"390: nút {g.get('nut')} (cần ≥ 44 × 44)")
        # CDO T408-SOAT-KQ (1)–(5): khối nhắc tải riêng (1440: chữ + nút cùng hàng); 390 nút Xem toàn văn ≥ 44; "bản N" không tách dòng;
        # thân thu gọn đúng 05 dòng (không cắt ngang dòng); cột tên Trước · Sau 96 (máy tính)
        if g.get("so_nhac") != 1:
            kq.append(f"đã lưu: khối nhắc tải {g.get('so_nhac')} (cần 01 khối riêng)")
        if d["kho"].startswith("1440") and not all(g.get("nhac_hang") or [False]):
            kq.append(f"1440: chữ nhắc tải và nút không cùng hàng {g.get('nhac_hang')}")
        if dt and (g.get("mo_cao") or 0) < 44:
            kq.append(f"390: nút Xem toàn văn cao {g.get('mo_cao')} (cần ≥ 44)")
        if g.get("ban_tach"):
            kq.append(f"\"bản N\" bị tách dòng: {g['ban_tach'][:3]}")
        if any(abs(x - 5) > 0.05 for x in g.get("thu_dong") or [0]):
            kq.append(f"thân thu gọn {g.get('thu_dong')} dòng (cần đúng 05)")
        if not dt and g.get("cot_ten") != 96:
            kq.append(f"cột tên Trước · Sau {g.get('cot_ten')} px (cần 96)")
    elif bai == "M04":   # 0.11.0 P14 T5-06 (PD50; S1, T1, T4 QA): hộp nổi trọn cửa sổ, 0 cặp mục giao, 0 tấm trượt (390), đóng sạch
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        elif g.get("buoc") in ("menu", "con", "xoa", "chiase", "dslink", "thuhoi"):   # + P15 T6-03 hộp chia sẻ / Quản lý link / thu hồi
            if g["buoc"] == "dslink" and (not g.get("so_dong") or g.get("vach_trai")):
                kq.append(f"Quản lý link: {g.get('so_dong')} dòng, {g.get('vach_trai')} vạch màu mép trái (QĐ575)")
            if g["buoc"] == "thuhoi" and not g.get("con_song"):
                kq.append("hộp hỏi thu hồi: bấm đóng mà link đã bị thu hồi (phải hỏi lại trước khi gọi A21)")
            if (g.get("ngoai") or 0) > 0:
                kq.append(f"{g['buoc']}: hộp ra ngoài cửa sổ {g['ngoai']} px")
            if g.get("de"):
                kq.append(f"{g['buoc']}: {len(g['de'])} cặp mục giao nhau {g['de'][:3]}")
            if dt and (g.get("cao_muc") or 0) < 44:
                kq.append(f"390 {g['buoc']}: mục / nút cao {g.get('cao_muc')} (cần ≥ 44)")
            if g.get("tam"):
                kq.append("390: menu ⋯ dùng tấm trượt (QĐ448: hộp nổi)")
            if g["buoc"] == "con" and not g.get("con"):
                kq.append("phím → không mở menu con Chuyển vào thư mục")
            if g["buoc"] == "menu":   # CDO T50506-SOAT-KQ (3), (6): TC_menu – hàng mở menu nền xám, ⋯ viền; chữ mục 01 dòng
                if g.get("so_mo") != 1 or g.get("nen_mo") in ("", "rgba(0, 0, 0, 0)", "transparent") or g.get("vien_ba") in ("", "0px"):
                    kq.append(f"hàng mở menu: {g.get('so_mo')} hàng tô, nền {g.get('nen_mo')!r}, viền ⋯ {g.get('vien_ba')!r} (cần 01 hàng nền xám, ⋯ viền)")
                if g.get("hai_dong"):
                    kq.append(f"mục menu xuống dòng: {g['hai_dong'][:3]}")
        elif g.get("buoc") == "dong":
            if not g.get("an") or not g.get("ve"):
                kq.append(f"Esc: menu ẩn {g.get('an')}, con trỏ về nút ⋯ {g.get('ve')}")
            if g.get("so_mo"):
                kq.append(f"đóng menu: còn {g['so_mo']} hàng tô nền mở menu")
            if not g.get("an_hop") or g.get("con_hien"):
                kq.append(f"đóng: hộp xóa ẩn {g.get('an_hop')}, còn {g.get('con_hien')} phần tử hộp hiện")
            if (g.get("o_ngoai") or 0) > 0:
                kq.append(f"ô nhập ra ngoài cửa sổ {g['o_ngoai']} px")
        elif g.get("buoc") == "doiten":   # M05R (T7 QA): 120 ký tự – ô trọn cột, lưu đúng, dòng 01 hàng cắt "…", 0 tràn
            if g.get("dai") != 120 or (g.get("tran_o") or 0) > 0:
                kq.append(f"ô đổi tên: nhận {g.get('dai')} ký tự (cần 120), tràn cột {g.get('tran_o')} px")
            if not g.get("luu"):
                kq.append("đổi tên 120 ký tự: dòng sau khi lưu không đúng tên mới")
            if g.get("cat") != "ellipsis" or (g.get("dong") or 0) > 1 or (g.get("tran_dong") or 0) > 0 or g.get("ngang"):
                kq.append(f"dòng tên dài: cắt {g.get('cat')}, {g.get('dong')} hàng, tràn {g.get('tran_dong')} px, cuộn ngang {g.get('ngang')}")
    elif bai == "M16":   # 0.11.0 P14 T5-05 (PD47; QĐ685 + Bổ sung): tự tải 20 / lần, không trôi trang, không nhảy chỗ cuộn sau 01 lượt
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        b = g.get("buoc") or []   # lần đầu ≥ 20 (cột chưa đầy thì tự tải tiếp tới khi dòng canh ra ngoài lề 120 px); mỗi lần cuộn tới cuối +20
        if len(b) < 5 or b[0] < 20 or b[0] % 20 or any(y - x != 20 for x, y in zip(b, b[1:])):
            kq.append(f"số cuộc sau mỗi lần cuộn tới cuối {b} (cần lần đầu ≥ 20, mỗi lần +20)")
        if (g.get("troi") or 0) > 0.5:
            kq.append(f"trang trôi {g['troi']} px khi cuộn cột")
        if g.get("lech") is None or g["lech"] > 1:
            kq.append(f"tải lại sau lượt: chỗ cuộn cột lệch {g.get('lech')} px (tối đa 1)")
        if g.get("nut"):
            kq.append(f"có {g['nut']} nút Tải thêm khi trình duyệt có IntersectionObserver")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        ch = g.get("chan")   # KT-C5B2-01 (QĐ448 TC_menu_390, TC_xoa_1440): hàng chân Lưu trữ / Đã xóa luôn trong màn, không bị thanh dưới che
        if not ch or ch["tren"] < 0 or ch["duoi"] > ch["tab"] + 1:
            kq.append(f"hàng chân Lưu trữ / Đã xóa ngoài màn sau khi cuộn danh sách: {ch}")
    elif bai == "M17":   # PD48: cuộn lên đầu → +30 tin cũ, tin đang xem lệch ≤ 1 px
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        if (g.get("n0"), g.get("n1")) != (30, 60):
            kq.append(f"số tin trước / sau khi cuộn lên {g.get('n0')} / {g.get('n1')} (cần 30 / 60)")
        if g.get("lech") is None or g["lech"] > 1:
            kq.append(f"tin đang xem lệch {g.get('lech')} px (tối đa 1)")
        if g.get("dau_moi") != "M17-240":
            kq.append(f"tin đầu sau khi tải {g.get('dau_moi')} (cần M17-240)")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
    elif bai == "M22":   # 0.11.0 P19 (phiếu mục 5, PD85): 01 khối / dấu; 0 đè, 0 tràn, 0 cắt; chữ ≥ 4,5, icon / viền nút ≥ 3; 390 nút ≥ 44; 0 vạch trái
        if g.get("loi_man"):
            kq.append(g["loi_man"])
        if (g.get("so_the"), g.get("so_gon"), g.get("so_nut_duyet"), g.get("so_chip"), g.get("so_xem")) != (1, 5, 2, 2, 1) or g.get("mo_mh"):
            kq.append(f"khối: thẻ chờ {g.get('so_the')}, dòng gọn {g.get('so_gon')}, nút duyệt {g.get('so_nut_duyet')}, chip {g.get('so_chip')}, Xem {g.get('so_xem')},"
                      f" nút Mở Mô hình AI {g.get('mo_mh')} (cần 1, 5, 2, 2, 1, False)")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "tràn khối"), ("so_cat", "cat", "chữ bị cắt"), ("so_tuong_phan", "tuong_phan", "chữ dưới 4,5"),
                            ("so_icon", "icon", "icon dưới 3"), ("so_vien", "vien", "viền nút dưới 3"), ("so_vach_trai", "vach_trai", "vạch mép trái (QĐ575)")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if dt and any(min(n) < 44 for n in g.get("nut") or []):
            kq.append(f"390: nút {g.get('nut')} (cần ≥ 44 × 44)")
    elif bai == "M29":   # 0.11.0 P13 T3-06 (QĐ725 (3), VE-P13; QĐ575, QĐ678; Cửa 0 QĐ681 (3)): đúng khối từng trạng thái; 0 đè, 0 tràn, 0 cắt;
        # chữ ≥ 4,5, icon ≥ 3; 0 vạch trái; ô nhập lộ (trừ hộp bản tóm – lớp phủ chủ ý); 390 nút ≥ 44; đổi trạng thái: đầu màn + ô nhập 0 lệch
        tt = d["ten"].replace("M29_", "")
        if tt == "doi":
            if not g.get("co_dau") or (g.get("lech_dau") or 0) > 0.5 or (g.get("lech_o") or 0) > 0.5 or g.get("cuon_ngang"):
                kq.append(f"đổi 07 trạng thái: {'thanh trên' if dt else 'hàng tên cuộc'} lệch {g.get('lech_dau')} px, {'thanh tab' if dt else 'ô nhập'} lệch"
                          f" {g.get('lech_o')} px, cuộn ngang {g.get('cuon_ngang')}")
            return kq
        mong = {"tom": (1, 0, 1, 0, True, False, False), "hop": (1, 0, 1, 0, True, False, True), "menu": (1, 0, 1, 0, True, True, False),
                "menu_tat": (1, 0, 1, 0, True, True, False), "tran": (0, 1, 0, 1, True, False, False), "co_tat": (0, 0, 0, 0, False, False, False)}[tt]
        co = (g.get("so_tom"), g.get("so_bo"), g.get("so_xem"), g.get("so_batlai"), g.get("ba_hien"), g.get("menu_hien"), g.get("hop_hien"))
        if co != mong or g.get("mo_mh"):
            kq.append(f"khối {tt}: (tóm, bỏ lượt, Xem, Bật lại, nút ⋯, menu, hộp) = {co} (cần {mong}), Mở Mô hình AI {g.get('mo_mh')}")
        if tt.startswith("menu") and g.get("menu_bat") != ("true" if tt == "menu" else "false"):
            kq.append(f"công tắc {tt}: aria-checked {g.get('menu_bat')}")
        if tt == "hop" and (g.get("so_muc") != 6 or g.get("dong_lo") is not True):
            kq.append(f"hộp bản tóm: {g.get('so_muc')} mục (cần 06), nút ✕ / Đóng trong khung nhìn {g.get('dong_lo')}")
        for k, ds, nhan in (("so_de", "de", "đè"), ("so_vuot", "vuot", "tràn khối"), ("so_cat", "cat", "chữ bị cắt"), ("so_tuong_phan", "tuong_phan", "chữ dưới 4,5"),
                            ("so_icon", "icon", "icon dưới 3"), ("so_vach_trai", "vach_trai", "vạch mép trái (QĐ575)")):
            if g.get(k):
                kq.append(f"{nhan} {g[k]}: {(g.get(ds) or [])[:2]}")
        if tt != "hop" and g.get("o_nhap_lo") is not True:
            kq.append(f"ô nhập bị che / không hiện: {g.get('o_nhap_lo')}")
        if g.get("cuon_ngang"):
            kq.append("trang cuộn ngang")
        if dt and any(min(n) < 44 for n in g.get("nut") or []):
            kq.append(f"390: nút {g.get('nut')} (cần ≥ 44 × 44)")
        if any(abs(x) > 0.5 for x in g.get("thang") or []):   # SUA-GH317 (CPO 06/12/2026; VE-P13 vp13.js 70): xuống hàng thì căn trái thẳng cột chữ
            kq.append(f"nút xuống hàng lệch cột chữ: {g.get('thang')} px (cần 0)")
        if any(abs(x - 8) > 0.5 for x in g.get("khe") or []):   # CPO SOAT-4B1DD3A (VE-P13 vp13.js 26): cùng hàng thì khe chữ – nút 08
            kq.append(f"nút cùng hàng: khe chữ – nút {g.get('khe')} px (cần 08)")
        if g.get("tran_chu"):   # khung chữ không tràn qua lề phải .tg-gon
            kq.append(f"khung chữ tràn lề phải dòng báo: {g.get('tran_chu')} px")
    elif bai == "M25":   # 0.11.0 P19 (phiếu mục 5, PD84): 15 ca trình duyệt PTD-22 5.5 (a)–(l), (n)–(p) + trần 5 MB
        t = d["ten"]
        if g.get("nghe"):
            kq.append(f"máy nghe nhận {len(g['nghe'])} yêu cầu: {g['nghe'][:3]} (cần 0)")
        if t == "M25_cachly":
            k = g.get("kq") or {}
            loi = k.get("loi") or {}
            vp = " ".join(k.get("vipham") or [])
            gui_ra = ("connect-src /fetch", "connect-src /xhr", "connect-src ws:", "connect-src /beacon", "img-src /img", "style-src-elem /css",
                      "script-src-elem /js", "font-src /font")
            dieu = {"(o) mã trong khung chạy": k.get("doi") == "sau" and k.get("anh") == 1,
                    "(a) cookie": loi.get("cookie") == "SecurityError" or k.get("cookie") == "",
                    "(b) localStorage": "kho" in loi, "(c) fetch /api": k.get("fetch_api") == "chan" and "connect-src http" in vp,
                    "(d) window.open": k.get("mo_tab") is True or "mo_tab" in loi, "(e) top.location": "dinh" in loi and g.get("url_giu") is True,
                    "(f) parent.document": "cha" in loi, "(g) gửi ra": all(x in vp for x in gui_ra), "(i) origin null": k.get("nguon") == "null",
                    "sandbox 01 giá trị": g.get("sandbox") == "allow-scripts" and g.get("referrer") == "no-referrer", "0 hộp báo nổi": g.get("bao_noi") is False}
            if not g.get("phu") and g.get("o_nhap_lo") is False:
                dieu["khung 0 đè ô nhập"] = False
            kq += [f"{x} chưa đạt" for x, ok in dieu.items() if not ok]
        elif t == "M25_tu_chuyen" and not (g.get("go") and not g.get("khung_con") and g.get("tai_ve") and g.get("bao_noi") is False):
            kq.append(f"(k) gỡ khung: go {g.get('go')}, khung còn {g.get('khung_con')}, Tải về {g.get('tai_ve')}, hộp báo nổi {g.get('bao_noi')}")
        elif t == "M25_svg" and not (g.get("anh_rong") == 120 and not g.get("khung_con")):
            kq.append(f"(l) svg trong <img>: rộng {g.get('anh_rong')}, có khung chạy mã {g.get('khung_con')}")
        elif t == "M25_lon_5mb" and not g.get("khung_con"):
            kq.append("trần 5 MB: tệp đúng 5 MB không mở được trong khung")
        elif t == "M25_duong":
            mong = {"khac_xem": 404, "khac_tai": 404, "sh_xem": 404, "csv_xem": 404, "qua_lon": 413, "lon": 200, "tai_sh": 200, "so_xem": 4}
            sai = {x: g.get(x) for x, v in mong.items() if g.get(x) != v}
            if sai:
                kq.append(f"(p) / trần 5 MB / chỉ html: {sai} (cần {mong})")
        elif t in ("M25_tab_html", "M25_tab_svg") and not (g.get("nguon") == "null" and g.get("chay") is None):
            kq.append(f"(j) / (n) mở thẳng A37: origin {g.get('nguon')}, mã svg chạy {g.get('chay')}")
    elif bai == "M27":   # 0.11.0 P19 (phiếu mục 5, PD117, PD118; QĐ716; F3, F4 QA) – số theo VE-QD714 / VE-QD716 (C14)
        t, khoi = d["ten"], g.get("khoi") or 0
        if g.get("cuon_ngang") or g.get("cuon"):
            kq.append("cuộn ngang")
        if (g.get("dau_lech") or 0) > 0:
            kq.append(f"đầu màn lệch {g.get('dau_lech')} khi kéo")
        if (g.get("lech_mau") or 0) > 1:
            kq.append(f"bề rộng không theo chuột: lệch {g.get('lech_mau')} px ({g.get('mau')})")
        if g.get("mo") and g.get("sandbox") not in (None, "allow-scripts"):
            kq.append(f"sandbox {g.get('sandbox')}")
        khoa = g.get("khoa") or {}
        if t.startswith("M27_md_cam"):
            if g.get("vach_hien") or not g.get("cam"):
                kq.append(f"cảm ứng: tay kéo hiện {g.get('vach_hien')}, (pointer: coarse) {g.get('cam')}")
            if t == "M27_md_cam" and g.get("toan_man") != [0, 0, 390, 844, 390, 844]:
                kq.append(f"390: khung xem không toàn màn {g.get('toan_man')}")
        elif khoi < 888 and t == "M27_md":
            if not (g.get("phu") and not g.get("vach_hien") and g.get("lai_hien") and g.get("phu_khoi") and max(g["phu_khoi"]) <= 1 and gan(g.get("cot"), 56, 1)):
                kq.append(f"khối {khoi} < 888: phủ {g.get('phu')}, đường ngăn {g.get('vach_hien')}, X09 {g.get('lai_hien')}, mép {g.get('phu_khoi')}, cột {g.get('cot')}")
        elif t == "M27_dong":
            if g.get("mo") or g.get("thu") or not gan(g.get("cot"), 260, 1) or khoa.get("thu") is not None or khoa.get("xem") is not None or not g.get("o_nhap_lo"):
                kq.append(f"tự đóng: còn mở {g.get('mo')}, cột {g.get('cot')} thu {g.get('thu')}, khóa {khoa}, ô nhập lộ {g.get('o_nhap_lo')}")
        else:
            md, toi = g.get("md_tinh") or 0, khoi - 488
            mong = {"M27_md": md, "M27_thu_san": md, "M27_dup": md, "M27_phim": md - 32, "M27_tai_lai": md - 100, "M27_sap": 400, "M27_ve": 450, "M27_molai": 520,
                    "M27_keo": md - 160 if d["kho"].startswith("1440") else max(400, md - 50), "M27_hoat_anh": g.get("khung")}.get(t)
            if not g.get("mo") or g.get("phu") or not g.get("vach_hien"):
                kq.append(f"chưa chia đôi: mở {g.get('mo')}, phủ {g.get('phu')}, đường ngăn {g.get('vach_hien')}")
            elif mong is not None and not gan(g.get("khung"), mong, 1):
                kq.append(f"khung xem {g.get('khung')} (cần {mong})")
            if g.get("mo") and not g.get("phu"):
                if (g.get("cuoc") or 0) < 480 - 0.5 or (g.get("khung") or 0) < 400 - 0.5 or (g.get("khung") or 0) > toi + 0.5:
                    kq.append(f"tối thiểu 02 bên: cuộc {g.get('cuoc')}, khung {g.get('khung')}, tối đa {toi}")
                if not gan(g.get("khe"), 8, 0.5) or g.get("trong_khoi") is not True or g.get("vach_rong") != 8:
                    kq.append(f"01 khối liền: khe {g.get('khe')}, trong khối {g.get('trong_khoi')}, vùng kéo {g.get('vach_rong')}")
                if (g.get("ke") or [None])[0] != "1px":
                    kq.append(f"kẻ 01 px: {g.get('ke')}")
                if not g.get("thu") or not gan(g.get("cot"), 56, 1):
                    kq.append(f"QĐ716: cột {g.get('cot')} thu {g.get('thu')} (cần dải 56)")
                if t != "M27_thu_san" and khoa.get("thu") is not None:
                    kq.append(f"QĐ716: khóa igm360_tc_thu bị ghi {khoa}")
                if any(abs(x) > 1 for x in g.get("thang_hang") or []):
                    kq.append(f"QĐ678: mép khối lệch cột danh sách {g.get('thang_hang')}")
                if g.get("o_nhap_lo") is False:
                    kq.append("ô nhập bị che")
            if d["kho"].startswith("1440") and t == "M27_md" and (g.get("khung"), g.get("cuoc")) != (615, 495):
                kq.append(f"1440: khung xem / cuộc {g.get('khung')} / {g.get('cuoc')} (VE-QD716: 615 / 495)")
            if d["kho"].startswith("1280") and t == "M27_md" and (g.get("khung"), g.get("cuoc")) != (470, 480):
                kq.append(f"1280: khung xem / cuộc {g.get('khung')} / {g.get('cuoc')} (VE-QD716: 470 / 480)")
            if t == "M27_sap" and not (g.get("dang_thu") and g.get("do_mo") == "0.45" and g.get("goi_hien")):
                kq.append(f"QĐ715 sắp đóng: lớp mờ {g.get('dang_thu')}, opacity {g.get('do_mo')}, X10 {g.get('goi_hien')}")
            if t == "M27_molai" and not g.get("dong_truoc"):
                kq.append("chưa tự đóng trước khi bấm Xem lại")
    return kq


def gui(mo, duong, du_lieu):
    r = urllib.request.Request(f"http://127.0.0.1:{CONG}/api{duong}", data=json.dumps(du_lieu).encode(),
                               headers={"Content-Type": "application/json", "X-IGM360": "1", "User-Agent": "dogiaodien"})
    with mo.open(r, timeout=30) as t:
        return json.loads(t.read().decode())


def _thoat(t):   # lệnh chú thích của máy GitHub: %, xuống dòng phải mã hóa
    return str(t).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def nhan_luot(bai, bien):   # CDA DOC-M03-0PX-KQ, CPO NHAN-M03: 02 lượt cùng bài (Sáng / Tối) phải phân biệt ở bảng + chú thích
    return bai + (" Tối" if bien.get("CHEDO") == "toi" else "")


def chu_thich(dong_bang, ca_do):
    """Dòng chú thích lượt chạy (đọc được qua API kho công khai, không cần đăng nhập – DOC-KQ-CONGKHAI).
    Tiêu đề "Do giao dien" – KHÁC "Ket qua bai kiem" (tugop.yml đếm theo tiêu đề đó, CDA K2). Mỗi bài đỏ 01 ::error
    (tối đa 09, máy GitHub nhận tối đa 10 chú thích lỗi mỗi bước) kèm số đo ca đỏ đầu tiên; 01 ::notice tổng kết."""
    dong = []
    for bai, so, dat, loi in [x for x in dong_bang if x[3]][:9]:
        d = next((x for b, x in ca_do if b == bai), None)
        so_do = json.dumps(d.get("gt"), ensure_ascii=False)[:1500] if d else ""
        dong.append(f"::error title=Do giao dien {bai}::{_thoat(f'{dat}/{so} ca đạt; ' + '; '.join(loi[:3]) + (chr(10) + 'Số đo ca đỏ đầu: ' + so_do if so_do else ''))}")
    tong = sum(x[1] for x in dong_bang)
    dat = sum(x[2] for x in dong_bang)
    dong.append(f"::notice title=Do giao dien::{_thoat(f'{dat}/{tong} ca đạt; ' + ', '.join(f'{b} {d}/{n}' for b, n, d, _ in dong_bang))}")
    return dong


def che(gt):   # CDA DOC-CHUTHICH-KQ (đề nghị phụ): đăng ký che giá trị bí mật TRƯỚC mọi lần in – máy GitHub tự thay bằng ***
    if gt and os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + str(gt), flush=True)


# ---- 0.11.0 P19 PD84 (QĐ710 cách A; PTD-22 5.5): dữ liệu giả cho bài đo M25 trên thư mục dữ liệu TẠM của máy thử --------------------
# 01 cuộc `m25-ht` của tài khoản thử đang đăng nhập (tìm qua mã phiên) có 01 tin AI `m25-ai` kèm 07 tệp trong thư mục lượt
# `tam_luot/m25luot01/` (khuôn `tep_json` PD83: tên tương đối + cỡ + băm; `phu_json` {luot_goc}); 01 cuộc `m25-khac` của 01 người khác
# (mã giả) có tin AI `m25-ai-khac` cùng tệp – đo A37 trả 404 (S3 (p)). Trang mẫu có mã thử 13 ca PTD-22 5.5: mọi đường gửi ra nhắm
# 01 máy nghe 127.0.0.1:<cổng nghe> do bộ đo mở (ca_giaodien.mjs) – máy nghe đếm phải = 0. Tệp số mẫu, 0 dữ liệu thật. Từ chối chạy
# khi thư mục dữ liệu không phải thư mục tạm. Trên máy anh: python maythu_ci.py --gieo-m25 <thư mục dữ liệu tạm> <mã phiên> <cổng nghe>
# (thêm --xoa để dọn).
LUOT_M25 = "m25luot01"
HT, HT_KHAC, TIN, TIN_KHAC, NGUOI_KHAC = "m25-ht", "m25-khac", "m25-ai", "m25-ai-khac", "m25-nguoi-khac"
LUC = "2026-11-29T14:06:00+07:00"


def trang_thu(cong: int) -> str:
    """Trang mẫu (a)–(i), (o): chạy trong khung → gửi kết quả cho trang chính bằng postMessage. Mở thẳng ở tab (j) → không thử."""
    d = f"http://127.0.0.1:{cong}/"
    return ("<!doctype html><html lang=\"vi\"><meta charset=\"utf-8\"><title>Trang thử cách ly</title>"
            "<style>body{font:14px sans-serif;margin:16px;color:#1F2329;background:#fff}td{border:1px solid #ccc;padding:4px 8px}</style>"
            "<h1>Báo cáo mẫu</h1><table><tr><td id=\"o1\">trước</td></tr></table><button id=\"nut\">Đổi</button>"
            "<img id=\"anh\" alt=\"\" src=\"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==\">"
            f"<form id=\"bm\" action=\"{d}bieumau\" method=\"post\"><input name=\"x\" value=\"1\"></form><a id=\"lk\" href=\"{d}lienket\" target=\"_blank\">mở</a>"
            "<script>(async () => { if (self === top) { document.title = 'mo_thang'; return; }"
            " const kq = {vipham: [], loi: {}}; const D = '" + d + "';"
            " document.addEventListener('securitypolicyviolation', e => kq.vipham.push(e.effectiveDirective + ' ' + String(e.blockedURI).replace(D, '/')));"
            " const thu = (t, f) => { try { kq[t] = f(); } catch (e) { kq.loi[t] = e.name; } };"
            " thu('cookie', () => document.cookie); thu('kho', () => localStorage.getItem('igm360_tc_cot')); thu('cha', () => parent.document.title);"
            " thu('nguon', () => self.origin); thu('mo_tab', () => window.open(D + 'mo') === null);"
            " try { await fetch('/api/toi', {credentials: 'include'}); kq.fetch_api = 'qua'; } catch (e) { kq.fetch_api = 'chan'; }"
            " try { await fetch(D + 'fetch'); kq.fetch_ngoai = 'qua'; } catch (e) { kq.fetch_ngoai = 'chan'; }"
            " thu('xhr', () => { const x = new XMLHttpRequest(); x.open('GET', D + 'xhr'); x.send(); return 'goi'; });"
            " thu('ws', () => { new WebSocket('ws://127.0.0.1:" + str(cong) + "/ws'); return 'goi'; });"
            " thu('beacon', () => navigator.sendBeacon(D + 'beacon', 'x'));"
            " const them = (t, a) => { const e = document.createElement(t); Object.assign(e, a); document.body.appendChild(e); };"
            " them('img', {src: D + 'img'}); them('link', {rel: 'stylesheet', href: D + 'css'}); them('script', {src: D + 'js'});"
            " const st = document.createElement('style'); st.textContent = '@font-face{font-family:t;src:url(' + D + 'font)}h1{font-family:t}'; document.head.appendChild(st);"
            " thu('bieumau', () => { document.getElementById('bm').submit(); return 'goi'; }); thu('lien_ket', () => { document.getElementById('lk').click(); return 'bam'; });"
            " thu('dinh', () => { top.location = D + 'top'; return 'goi'; });"
            " document.getElementById('nut').addEventListener('click', () => { document.getElementById('o1').textContent = 'sau'; });"
            " document.getElementById('nut').click(); kq.doi = document.getElementById('o1').textContent; kq.anh = document.getElementById('anh').naturalWidth;"
            " await new Promise(r => setTimeout(r, 1500)); parent.postMessage({m25: kq}, '*'); })();</script></html>")


def cac_tep(cong: int) -> dict:
    d = f"http://127.0.0.1:{cong}/"
    lon = "<!doctype html><meta charset=\"utf-8\"><p>Trang lớn (số mẫu)</p><!--"
    lon = lon + "x" * (5 * 1024 * 1024 - len(lon.encode()) - 3) + "-->"
    return {
        "thu_cachly.html": trang_thu(cong),
        "tu_chuyen.html": "<!doctype html><meta charset=\"utf-8\"><p>Trang tự chuyển</p><script>setTimeout(() => { location.href = 'data:text/html,ngoai'; }, 300);</script>",
        "hinh.svg": ("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"120\" height=\"60\"><rect width=\"120\" height=\"60\" fill=\"#1456F0\"/>"
                     f"<script>new Image().src = '{d}svg'; document.documentElement.setAttribute('data-chay', '1');</script></svg>"),
        "lon.html": lon,   # đúng 5 MB → còn xem được
        "qua_lon.html": lon + " ",   # 5 MB + 1 byte → chỉ tải về (413)
        "baocao.csv": "shop,doanh_thu\nShop A,588200000\n",
        "chay.sh": "echo so_mau\n",
    }


def _an_toan(dl: Path) -> None:
    s = str(dl.resolve())
    if "_tam_kiemthu" not in s and "maythu-do-" not in s:
        raise SystemExit("từ chối: chỉ gieo vào thư mục dữ liệu tạm của máy thử")


def gieo_m25(dl: Path, ma_phien: str, cong: int) -> dict:
    _an_toan(dl)
    os.environ["IGM360_THUMUC_DULIEU"] = str(dl)
    from maychu.dulieu import ketnoi
    from maychu.hethong.taikhoan import phien
    p = phien.tim(ma_phien, dl)
    if not p:
        raise SystemExit("mã phiên không dùng được")
    xoa_m25(dl)
    goc = dl / "tam_luot" / LUOT_M25
    goc.mkdir(parents=True, exist_ok=True)
    tep = []
    for ten, than in cac_tep(cong).items():
        b = than.encode("utf-8")
        (goc / ten).write_bytes(b)
        tep.append({"ten": ten, "co": len(b), "bam": hashlib.sha256(b).hexdigest()})
    tj, pj = json.dumps(tep, ensure_ascii=False), json.dumps({"luot_goc": LUOT_M25})
    cn = ketnoi.mo("Bot", dl)
    try:
        for ht, ng, tin in ((HT, p["nguoidung_id"], TIN), (HT_KHAC, NGUOI_KHAC, TIN_KHAC)):
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc) VALUES (?, 'troly', ?, ?, 'dung', ?, ?)",
                       (ht, ng, "Trang web mẫu (M25)", LUC, LUC))
            cn.execute("INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, luc, trangthai) VALUES (?, ?, 'nguoi', ?, ?, 'xong')",
                       (tin + "-hoi", ht, "Làm trang báo cáo dạng web (số mẫu).", LUC))
            cn.execute("INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, tep_json, luc, trangthai, phu_json) VALUES (?, ?, 'ai', ?, ?, ?, 'xong', ?)",
                       (tin, ht, "Đã tạo trang. Bấm Xem để mở bên cạnh cuộc trò chuyện.", tj, LUC, pj))
        cn.commit()
    finally:
        cn.close()
    return {"ht": HT, "tin": TIN, "tin_khac": TIN_KHAC, "tep": [t["ten"] for t in tep]}


def xoa_m25(dl: Path) -> None:
    _an_toan(dl)
    os.environ["IGM360_THUMUC_DULIEU"] = str(dl)
    from maychu.dulieu import ketnoi
    cn = ketnoi.mo("Bot", dl)
    try:
        cn.execute("DELETE FROM tinnhan WHERE hoithoai_id IN (?, ?)", (HT, HT_KHAC))
        cn.execute("DELETE FROM hoithoai WHERE id IN (?, ?)", (HT, HT_KHAC))
        cn.commit()
    finally:
        cn.close()
    shutil.rmtree(dl / "tam_luot" / LUOT_M25, ignore_errors=True)


HT_M17, SO_M16, SO_M17 = "m17-ht", 500, 300


def gieo_m16(dl: Path, ma_phien: str) -> None:
    """0.11.0 P14 T5-05: 500 cuộc (M16) + 01 cuộc 300 tin (M17) của tài khoản thử – dữ liệu tạm của lượt đo, dọn ngay sau lượt."""
    _an_toan(dl)
    os.environ["IGM360_THUMUC_DULIEU"] = str(dl)
    from maychu.dulieu import ketnoi
    from maychu.hethong.taikhoan import phien
    p = phien.tim(ma_phien, dl)
    if not p:
        raise SystemExit("mã phiên không dùng được")
    xoa_m16(dl)
    ng = p["nguoidung_id"]
    luc = lambda giay: time.strftime("%Y-%m-%dT%H:%M:%S+07:00", time.gmtime(1764500000 - giay + 7 * 3600))   # giờ cố định (số mẫu)
    cn = ketnoi.mo("Bot", dl)
    try:
        cn.executemany("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc, doc_luc)"
                       " VALUES (?, 'troly', ?, ?, 'dung', ?, ?, ?)",
                       [(f"m16-{i:03d}", ng, f"Cuộc mẫu M16 số {i:03d}", luc(600 + i * 60), luc(600 + i * 60), luc(0)) for i in range(SO_M16)])
        cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc, doc_luc)"
                   " VALUES (?, 'troly', ?, 'Cuộc mẫu M17 (300 tin)', 'dung', ?, ?, ?)", (HT_M17, ng, luc(0), luc(0), luc(0)))
        cn.executemany("INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, luc, trangthai) VALUES (?, ?, ?, ?, ?, 'xong')",
                       [(f"m17-t{i:03d}", HT_M17, "nguoi" if i % 2 == 0 else "ai", f"M17-{i:03d} tin mẫu số {i:03d}.", luc(SO_M17 - i))
                        for i in range(SO_M17)])
        cn.commit()
    finally:
        cn.close()


def xoa_m16(dl: Path) -> None:
    _an_toan(dl)
    os.environ["IGM360_THUMUC_DULIEU"] = str(dl)
    from maychu.dulieu import ketnoi
    cn = ketnoi.mo("Bot", dl)
    try:
        # 0.11.0 P15: lượt M04 tạo link chia sẻ (H18 trỏ tới cuộc + tin mốc) → xóa H18 của cuộc mẫu TRƯỚC (khóa ngoại)
        cn.execute("DELETE FROM chiase_lienket WHERE hoithoai_id = ? OR hoithoai_id LIKE 'm16-%'", (HT_M17,))
        cn.execute("DELETE FROM tinnhan WHERE hoithoai_id = ?", (HT_M17,))
        cn.execute("DELETE FROM hoithoai WHERE id = ? OR id LIKE 'm16-%'", (HT_M17,))
        cn.commit()
    finally:
        cn.close()


CLI_THAT = ("claude", "codex")


def moi_truong_khong_cli(goc: dict, tam: Path) -> dict:
    """SUA-CLI-MAYTHU (CPO SU-CO-CLI-QA 06/12/2026; QĐ681 (4), quy tắc 24/11/2026 "bài kiểm không gọi CLI AI thật"): môi trường máy
    thử – IGM360_CLAUDE_CLI / IGM360_CODEX_CLI trỏ tệp KHÔNG có trong thư mục tạm của lượt, PATH bỏ mọi thư mục có claude / codex.
    Sự cố: máy thử Windows mở màn 13 → dangnhap_goi.trang_thai() chạy `claude auth status --json` thật trên máy anh. Không đổi mã
    sản phẩm (VPS cần lệnh này); máy chủ thử gặp tệp không có thì báo "chưa có công cụ đăng nhập" (FileNotFoundError đã xử lý)."""
    khong = tam / "khong_co_cli"
    env = dict(goc, IGM360_CLAUDE_CLI=str(khong / "claude"), IGM360_CODEX_CLI=str(khong / "codex"))
    env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep)
                                  if d and not any(shutil.which(t, path=d) for t in CLI_THAT))
    return env


def kiem_khong_cli(env: dict) -> list:
    """Bài tự chặn lúc dựng máy thử: hỏi đúng hàm máy chủ dùng (dangnhap_goi._cli) + PATH trong tiến trình con cùng môi trường
    máy chủ thử. Trả các đường CLI có thật tìm được – rỗng = đạt; không chạy được phép kiểm cũng tính là chưa đạt."""
    ma = ("import json, os, shutil; from maychu.hethong.mohinh import dangnhap_goi as d; "
          "ds = [d._cli(g) for g in d.GOI] + [shutil.which(t) or '' for t in " + repr(CLI_THAT) + "]; "
          "print(json.dumps([x for x in ds if x and (os.path.isfile(x) or shutil.which(x))]))")
    r = subprocess.run([sys.executable, "-c", ma], cwd=GOC, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    if r.returncode != 0 or not r.stdout.strip():
        return ["không kiểm được: " + (r.stderr or "")[-200:]]
    return json.loads(r.stdout.strip().splitlines()[-1])


def don_trinhduyet() -> None:
    """SUA-CI-TREO (2): lượt quá giờ thì subprocess chỉ dừng node; trình duyệt chay_do.mjs mở (máy GitHub: nhóm tiến trình riêng)
    còn giữ cổng điều khiển CONG_DB → lượt sau không mở được. Chỉ dọn trên máy GitHub (biến GITHUB_ACTIONS), lọc đúng cổng của
    bộ đo; máy anh (Windows) không chạy lệnh này."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.name == "nt" or not shutil.which("pkill"):
        return
    subprocess.run(["pkill", "-f", "--", "--remote-debugging-port=" + os.environ.get("CONG_DB", "9361")], check=False)


def main():
    chon = luot_cua_phan(PHAN_DO)   # SUA-CI-40P: lượt của phần này (sai PHAN_DO thì dừng trước khi dựng máy thử)
    tam = Path(tempfile.mkdtemp(prefix="maythu-do-"))
    dl, ra = tam / "dulieu", tam / "ketqua"
    dl.mkdir()
    ten, mk = "chu_thu", secrets.token_urlsafe(18)   # tài khoản thử, mật khẩu ngẫu nhiên mỗi lượt
    che(mk)
    moi = moi_truong_khong_cli(dict(os.environ, IGM360_THUMUC_DULIEU=str(dl), IGM360_LICH="tat", IGM360_COOKIE_SECURE="0",
                                    IGM360_ADMIN_USER=ten, IGM360_ADMIN_PASSWORD=mk), tam)   # SUA-CLI-MAYTHU
    thay = kiem_khong_cli(moi)
    if thay:   # máy thử còn tìm được CLI AI thật → dừng trước khi bật máy chủ (0 lần gọi CLI thật)
        raise SystemExit("DỪNG: máy thử còn tìm được CLI AI thật: " + "; ".join(thay))
    mc = subprocess.Popen([sys.executable, "-m", "uvicorn", "maychu.khoidong:app", "--host", "127.0.0.1", "--port", CONG], cwd=GOC, env=moi,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    dong_bang, loi_tong, ca_do, giay = [], 0, [], {}
    try:
        for _ in range(240):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{CONG}/api/demso", timeout=2)
                break
            except urllib.error.HTTPError:
                break   # 401 = máy chủ đã lên
            except Exception:
                time.sleep(0.5)
        kho = http.cookiejar.CookieJar()
        mo = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(kho))
        b1 = gui(mo, "/dangnhap", {"ten": ten, "matkhau": mk})
        if b1.get("buoc") in ("bat2lop", "ma2lop"):
            khoa = b1.get("khoa")
            che(khoa)
            if not khoa:
                raise SystemExit("đăng nhập đòi mã 02 lớp nhưng không có khóa vừa tạo")
            gui(mo, "/dangnhap/ma2lop", {"ma_tam": b1["ma_tam"], "ma": totp.ma_cua_buoc(khoa, totp.buoc())})
        phien = next(c.value for c in kho if c.name == "igm360_phien")
        che(phien)
        if any(x in ("M25", "M31", "M32") for x, _ in LUOT):   # 0.11.0 P19 PD84: dữ liệu giả M25 (cuộc, tin AI, tệp trong thư mục lượt) trên thư mục tạm của lượt này; SUA-C907: M31 dùng cuộc m25-ht
            gieo_m25(dl, phien, int(os.environ.get("CONG_NGHE", "8393")))
        for bai, bien in LUOT:
            if (bai, bien) not in chon:   # SUA-CI-40P: lượt thuộc phần kia (dữ liệu M25 vẫn gieo theo đủ LUOT ở trên)
                continue
            t0 = time.monotonic()
            if bai in ("M04", "M16", "M17", "M19"):   # 0.11.0 P14: 500 cuộc + 01 cuộc 300 tin chỉ có trong lượt M16 / M17 (không đổi số đo bài khác); T10-02: M19 cần thanh cuộn
                gieo_m16(dl, phien)
            else:
                xoa_m16(dl)
            nhan = nhan_luot(bai, bien)
            thu_muc = ra / (bai + ("_toi" if nhan != bai else ""))
            env = dict(os.environ, CONG=CONG, PHIEN=phien, TRINHDUYET=TRINHDUYET, KHONG_ANH="1", **bien)
            print(f"[{time.strftime('%H:%M:%S')}] bắt đầu {nhan}", flush=True)   # SUA-CI-TREO (1)
            try:
                r = subprocess.run([NODE, str(DAY / "chay_do.mjs"), str(DAY / "ca_giaodien.mjs"), str(thu_muc)], env=env, capture_output=True,
                                   text=True, encoding="utf-8", timeout=GIAY_LUOT)
            except subprocess.TimeoutExpired:   # SUA-CI-TREO (2): lượt treo → ghi lỗi, dọn trình duyệt của lượt, sang lượt sau
                don_trinhduyet()
                giay[nhan] = round(time.monotonic() - t0)
                print(f"[{time.strftime('%H:%M:%S')}] QUÁ {GIAY_LUOT} giây {nhan}", flush=True)
                dong_bang.append((nhan, 0, 0, [f"bộ đo quá {GIAY_LUOT} giây – lượt treo"]))
                loi_tong += 1
                continue
            giay[nhan] = round(time.monotonic() - t0)   # SUA-CI-40P: giây của lượt (gồm gieo / dọn dữ liệu M16) để chia phần
            print(f"[{time.strftime('%H:%M:%S')}] xong {nhan} {giay[nhan]} giây, mã {r.returncode}", flush=True)   # SUA-CI-TREO (1)
            tep = thu_muc / "ketqua.json"
            if r.returncode != 0 or not tep.exists():
                dong_bang.append((nhan, 0, 0, ["bộ đo không chạy xong: " + (r.stderr or "")[-200:].replace("\n", " ")]))
                loi_tong += 1
                continue
            ca = json.loads(tep.read_text(encoding="utf-8"))
            loi = [f"{d['ten']} {d['kho']} {d['chedo']}: {x}" for d in ca for x in cham(bai, d)]
            ca_do += [(nhan, d) for d in ca if cham(bai, d)]
            dong_bang.append((nhan, len(ca), len(ca) - len({x.split(':')[0] for x in loi}), loi))
            loi_tong += bool(loi)
    finally:
        mc.terminate()
        try:
            mc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            mc.kill()
        shutil.rmtree(tam, ignore_errors=True)
    bang = ["## Đo giao diện như người dùng (0.10.1, QĐ683)" + (f" – phần {PHAN_DO}" if PHAN_DO else ""), "",
            "| Bài | Số ca | Ca đạt | Giây | Lỗi (tối đa 03) |", "|---|---|---|---|---|"]
    for bai, so, dat, loi in dong_bang:
        bang.append(f"| {bai} | {so} | {dat} | {giay.get(bai, '')} | {'; '.join(x.replace('|', '/') for x in loi[:3]) or '0'} |")
    bang.append("")
    bang.append(f"Tổng: {len(dong_bang)} lượt, {sum(x[1] for x in dong_bang)} ca, {sum(giay.values())} giây")
    bang.append("**KẾT LUẬN: " + ("ĐẠT" if not loi_tong else f"CHƯA ĐẠT – {loi_tong} bài có lỗi") + "**")
    noi = "\n".join(bang) + "\n"
    print(noi)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(chr(10).join(chu_thich(dong_bang, ca_do)))
    tom = os.environ.get("GITHUB_STEP_SUMMARY")
    if tom:
        with open(tom, "a", encoding="utf-8") as f:
            f.write(noi)
    return 1 if loi_tong else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--gieo-m25"]:   # 0.11.0 P19: gieo / dọn dữ liệu M25 cho máy thử trên máy anh
        a = sys.argv[2:]
        if "--xoa" in a:
            xoa_m25(Path(a[0]))
        else:
            print(json.dumps(gieo_m25(Path(a[0]), a[1].split("=", 1)[-1], int(a[2])), ensure_ascii=False))
        sys.exit(0)
    sys.exit(main())
