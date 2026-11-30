"""`codex app-server` giả cho bài kiểm 0.11.0 P13 cụm ③c (T3-07: 03 số token, mức suy nghĩ ở `turn/start`).
Không gọi hãng, không đọc mạng, không nhập gì từ `kiemthu` / `maychu`. Chạy: python as_gia_p13.py <kịch bản .json> <tệp ghi>.

Khuôn như `kiemthu/ban087/as_gia.py` (bản ghim rust-v0.172.0): initialize → thread/start → turn/start → agentMessage →
`thread/tokenUsage/updated` (tokenUsage.total: inputTokens, cachedInputTokens, outputTokens, reasoningOutputTokens) →
turn/completed. Kịch bản (JSON): {"total": {...}} – số token trả trong `tokenUsage.total`.
Tệp ghi: {thread_start, turn_start} – tham số 02 yêu cầu bên gọi gửi (bài kiểm đối chiếu trường `effort`).
"""
import json
import sys
import time

KB_TEP, GHI = sys.argv[1], sys.argv[2]
with open(KB_TEP, encoding="utf-8") as _f:
    KB = json.load(_f)
DA_GHI = {}


def ra(o):
    sys.stdout.write(json.dumps(o, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def luu():
    with open(GHI, "w", encoding="utf-8") as f:
        json.dump(DA_GHI, f, ensure_ascii=False)


def doc():
    dong = sys.stdin.readline()
    if not dong:
        sys.exit(0)
    return json.loads(dong)


def main():
    while True:
        m = doc()
        pt = m.get("method")
        if pt == "initialize":
            ra({"id": m["id"], "result": {"userAgent": "gia"}})
        elif pt == "thread/start":
            DA_GHI["thread_start"] = m.get("params")
            luu()
            ra({"id": m["id"], "result": {"thread": {"id": "luong-p13"}, "model": "gpt-gia"}})
        elif pt == "turn/start":
            DA_GHI["turn_start"] = m.get("params")
            luu()
            ra({"id": m["id"], "result": {"turn": {"id": "luot-p13"}}})
            break

    def tb(pt, p):
        ra({"method": pt, "params": {"threadId": "luong-p13", "turnId": "luot-p13", **p}})
    tb("item/completed", {"item": {"type": "agentMessage", "id": "m1", "text": "ok"}})
    tb("thread/tokenUsage/updated", {"tokenUsage": {"total": KB.get("total") or {}, "last": {}}})
    tb("turn/completed", {"turn": {"id": "luot-p13", "status": "completed"}})
    time.sleep(60)   # app-server thật vẫn chạy sau lượt: bên gọi phải tự dừng (K2)


if __name__ == "__main__":
    main()
