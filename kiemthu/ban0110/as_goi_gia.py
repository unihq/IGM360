"""app-server giả cho bài T10-11a (gọi giọng): nói JSON từng dòng qua stdin / stdout như `codex app-server`, không gọi mạng.

Đối số: <kịch bản> <thư mục ghi>. Mỗi tiến trình ghi 01 tệp `<pid>.jsonl` trong thư mục ghi: dòng đầu là lệnh, thư mục làm
việc, TÊN biến môi trường (không ghi giá trị, trừ CODEX_HOME); sau đó mỗi tin nhận được 01 dòng.
Kịch bản: thuong · im (không trả initialize) · chet (thoát ngay sau initialized) · duyet (gửi 01 yêu cầu duyệt sau
initialized) · thongbao (yêu cầu "phat" → trả lời rồi phát 01 thông báo theo threadId) · bam (như thuong nhưng không tự
thoát khi stdin đóng) · loi (initialize trả lỗi). Mọi kịch bản in 01 dòng dấu vết ra stderr (bài A12: stderr phải bị bỏ).
"""
import json
import os
import sys

kb, ghi = sys.argv[1], sys.argv[2]
tep = os.path.join(ghi, f"{os.getpid()}.jsonl")


def luu(d):
    with open(tep, "a", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")


def gui(d):
    sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
    sys.stdout.flush()


luu({"lenh": sys.argv[3:], "cwd": os.getcwd(), "bien": sorted(os.environ), "codex_home": os.environ.get("CODEX_HOME")})
sys.stderr.write("DAU-VET-STDERR-AS-GIA\n")
sys.stderr.flush()
for dong in sys.stdin:
    try:
        tin = json.loads(dong)
    except ValueError:
        continue
    luu({"nhan": tin})
    pt = tin.get("method")
    if pt == "initialize":
        if kb == "loi":
            gui({"id": tin["id"], "error": {"code": -32600, "message": "khong khoi dong"}})
        elif kb != "im":
            gui({"id": tin["id"], "result": {"userAgent": "gia/0.172.0"}})
    elif pt == "initialized":
        if kb == "chet":
            sys.exit(0)
        if kb == "duyet":
            gui({"id": 99, "method": "item/commandExecution/requestApproval", "params": {"threadId": "t1"}})
    elif pt == "phat":
        gui({"id": tin["id"], "result": {}})
        gui({"method": "thread/realtime/sdp", "params": {"threadId": (tin.get("params") or {}).get("threadId"), "sdp": "v=0"}})
        gui({"method": "thread/realtime/sdp", "params": {"threadId": "khac", "sdp": "v=0"}})
    elif "id" in tin and pt:
        gui({"id": tin["id"], "result": {}})
if kb == "bam":   # không tự thoát khi stdin đóng: chỉ dừng được khi bị giết (bài dung_het)
    import time
    time.sleep(60)
