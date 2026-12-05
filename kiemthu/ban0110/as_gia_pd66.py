"""`codex app-server` giả cho bài kiểm 0.11.0 P18 T9-01 (PD66 J03 lượt rỗng hỏi lại). Không gọi hãng, không đọc mạng, không
nhập gì từ `kiemthu` / `maychu`. Chạy: python as_gia_pd66.py <kịch bản .json> <tệp ghi>.

Khuôn như `as_gia_pd64.py` (bản ghim rust-v0.172.0): initialize → thread/start → turn/start → (agentMessage) → turn/completed,
nhưng nhận NHIỀU `turn/start` trên cùng 01 luồng (lượt hỏi lại cùng luồng – J03).
Kịch bản (JSON): {"rong": n, "loi": true|false} – n lượt đầu kết thúc sạch mà không có agentMessage; lượt sau trả "ok".
"loi": lượt đầu `turn/completed` status "failed" (lỗi khác rỗng).
Tệp ghi: {thread_start, turn_start: [tham số từng lần]}.
"""
import json
import sys
import time

KB_TEP, GHI = sys.argv[1], sys.argv[2]
with open(KB_TEP, encoding="utf-8") as _f:
    KB = json.load(_f)
DA_GHI = {"turn_start": []}
LUONG = "luong-pd66"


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


def luot(so: int):
    ma = f"luot-{so}"

    def tb(pt, p):
        ra({"method": pt, "params": {"threadId": LUONG, "turnId": ma, **p}})
    if KB.get("loi") and so == 1:
        tb("turn/completed", {"turn": {"id": ma, "status": "failed", "error": {"message": "lỗi giả"}}})
        return
    if so > int(KB.get("rong", 0)):
        tb("item/completed", {"item": {"type": "agentMessage", "id": f"m{so}", "text": "ok"}})
    tb("thread/tokenUsage/updated", {"tokenUsage": {"total": {"inputTokens": 10 * so, "outputTokens": so}, "last": {}}})
    tb("turn/completed", {"turn": {"id": ma, "status": "completed"}})


def main():
    so = 0
    while True:
        m = doc()
        pt = m.get("method")
        if pt == "initialize":
            ra({"id": m["id"], "result": {"userAgent": "gia"}})
        elif pt == "thread/start":
            DA_GHI["thread_start"] = m.get("params")
            luu()
            ra({"id": m["id"], "result": {"thread": {"id": LUONG}, "model": "gpt-gia", "modelProvider": "openai"}})
        elif pt == "turn/start":
            so += 1
            DA_GHI["turn_start"].append(m.get("params"))
            luu()
            ra({"id": m["id"], "result": {"turn": {"id": f"luot-{so}"}}})
            luot(so)
        if so >= 3:
            break
    time.sleep(60)   # app-server thật vẫn chạy sau lượt: bên gọi phải tự dừng (K2)


if __name__ == "__main__":
    main()
