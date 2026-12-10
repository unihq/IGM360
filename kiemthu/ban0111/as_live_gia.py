"""app-server giả cho bài T10-11b (gọi giọng – bắt tay SDP, lời nói): nói JSON từng dòng qua stdin / stdout như
`codex app-server` phần `thread/realtime/*`, không gọi mạng.

Đối số: <kịch bản> <thư mục ghi>. Mỗi tiến trình ghi `<pid>.jsonl` (mỗi tin nhận được 01 dòng). Thông báo phát thêm theo
lệnh của bài: bài ghi từng dòng JSON vào `<thư mục ghi>/phat.jsonl`; app-server giả đọc dòng mới mỗi 50 ms và phát ra
stdout, chữ "$T" trong `threadId` thay bằng mã luồng mới nhất.
Kịch bản: thuong (trả SDP) · im_sdp (không trả SDP) · loi_sdp (báo lỗi thay SDP) · het (báo hết hạn mức thay SDP) ·
loi_luong (`thread/start` trả lỗi) · loi_batdau (`thread/realtime/start` trả lỗi) · loi_giong (`thread/realtime/listVoices` trả
lỗi) · giong_la (listVoices trả mã lạ – T10-12b) · 401_mot (0.11.2 T11-06: tiến trình đầu báo lỗi 401 thay SDP, tiến trình
sau trả SDP – đếm bằng tệp `dem_401` trong thư mục ghi) · 401_hai (mọi tiến trình đều báo 401) · 401_sau (CPO
SOAT-0112-CDA-T11-06 (2): trong 01 tiến trình, realtime/start lần đầu trả SDP, các lần sau báo 401) · khoa (0.12.0 T120-05: báo lỗi 401 kèm câu hãng khóa tài khoản
thay SDP).
"""
import json
import os
import sys
import threading
import time

kb, ghi = sys.argv[1], sys.argv[2]
tep = os.path.join(ghi, f"{os.getpid()}.jsonl")
khoa = threading.Lock()
luong = {"moi": ""}


def luu(d):
    with open(tep, "a", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")


def gui(d):
    with khoa:
        sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
        sys.stdout.flush()


def phat_theo_lenh():
    duong, da = os.path.join(ghi, "phat.jsonl"), 0
    while True:
        time.sleep(0.05)
        try:
            with open(duong, encoding="utf-8") as f:
                ds = f.read().splitlines()
        except OSError:
            continue
        for dong in ds[da:]:
            d = json.loads(dong)
            p = d.get("params") or {}
            if p.get("threadId") == "$T":
                p["threadId"] = luong["moi"]
            gui(d)
        da = len(ds)


threading.Thread(target=phat_theo_lenh, daemon=True).start()
so = 0
so_bd = 0   # số lần realtime/start của tiến trình này (401_sau)
for dong in sys.stdin:
    try:
        tin = json.loads(dong)
    except ValueError:
        continue
    luu({"nhan": tin})
    pt, ma = tin.get("method"), tin.get("id")
    if pt == "initialize":
        gui({"id": ma, "result": {"userAgent": "gia/0.172.0"}})
    elif pt == "thread/start":
        if kb == "loi_luong":
            gui({"id": ma, "error": {"code": -32600, "message": "khong mo luong"}})
            continue
        so += 1
        luong["moi"] = f"th-{os.getpid()}-{so}"
        gui({"id": ma, "result": {"thread": {"id": luong["moi"]}}})
    elif pt == "thread/realtime/start":
        t = (tin.get("params") or {}).get("threadId")
        if kb == "loi_batdau":
            gui({"id": ma, "error": {"code": -32600, "message": "khong bat dau"}})
            continue
        gui({"id": ma, "result": {}})
        if kb == "thuong":
            gui({"method": "thread/realtime/sdp", "params": {"threadId": "khac", "sdp": "v=0 cua-luong-khac"}})
            gui({"method": "thread/realtime/sdp", "params": {"threadId": t, "sdp": "v=0 tra-loi"}})
        elif kb == "loi_sdp":
            gui({"method": "thread/realtime/error", "params": {"threadId": t, "message": "webrtc failed"}})
        elif kb in ("401_mot", "401_hai", "401_sau"):
            dem = os.path.join(ghi, "dem_401")
            so_bd += 1
            if kb == "401_hai" or (kb == "401_mot" and not os.path.exists(dem)) or (kb == "401_sau" and so_bd > 1):
                open(dem, "a", encoding="utf-8").close()
                khoa_gia = "sk-" + "proj-" + "A" * 40   # ghép lúc chạy (không để chuỗi giống khóa trong kho)
                gui({"method": "thread/realtime/error", "params": {"threadId": t, "message": (
                    "Realtime call failed: 401 Unauthorized\nAuthorization: Bearer " + "eyJ" + "x" * 30 + "\u0007 key " + khoa_gia
                    + " " + "z" * 500)}})
            else:
                gui({"method": "thread/realtime/sdp", "params": {"threadId": t, "sdp": "v=0 tra-loi-lan-2"}})
        elif kb == "het":
            gui({"method": "thread/realtime/error", "params": {"threadId": t, "message": "You've hit your usage limit."}})
        elif kb == "khoa":
            gui({"method": "thread/realtime/error", "params": {"threadId": t, "message": (
                "Realtime call failed: 401 Unauthorized: Your account has been deactivated")}})
    elif pt == "thread/realtime/listVoices":   # T10-12b: danh sách giọng (khuôn RealtimeVoicesList, camelCase)
        if kb == "loi_giong":
            gui({"id": ma, "error": {"code": -32600, "message": "khong co"}})
            continue
        v3 = ["MARIN", "a b", 5, "<x>", "marin"] if kb == "giong_la" else ["juniper", "maple", "cove", "marin", "aube"]
        gui({"id": ma, "result": {"voices": {"v1": ["juniper", "cove"], "v2": ["alloy", "marin"], "v3": v3,
                                             "defaultV1": "cove", "defaultV2": "marin"}}})
    elif pt == "thread/realtime/stop":
        t = (tin.get("params") or {}).get("threadId")
        gui({"id": ma, "result": {}})
        gui({"method": "thread/realtime/closed", "params": {"threadId": t, "reason": "stopped"}})
    elif ma is not None and pt:
        gui({"id": ma, "result": {}})
