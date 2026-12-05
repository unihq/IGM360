"""`codex app-server` giả cho bài kiểm 0.11.0 P17 T8-06 (PD64 Trả lời nhanh). Không gọi hãng, không đọc mạng, không nhập gì từ
`kiemthu` / `maychu`. Chạy: python as_gia_pd64.py <kịch bản .json> <tệp ghi>.

Khuôn như `as_gia_p13.py` (bản ghim rust-v0.172.0): initialize → thread/start → turn/start → agentMessage → turn/completed.
Kịch bản (JSON): {"tra": "theo" | "rong" | <chuỗi>} – `serviceTier` trả trong kết quả `thread/start`:
- "theo": theo yêu cầu – "fast" → "priority" (config_types.rs `ServiceTier::Fast.request_value`), "default" → null;
- "rong": null (luồng không áp tốc độ nào);
- chuỗi khác: trả đúng chuỗi đó.
Tệp ghi: {thread_start, turn_start} – tham số 02 yêu cầu bên gọi gửi.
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


def tra_tier(gui):
    k = KB.get("tra", "theo")
    if k == "theo":
        return "priority" if gui == "fast" else None
    if k == "rong":
        return None
    return k


def main():
    while True:
        m = doc()
        pt = m.get("method")
        if pt == "initialize":
            ra({"id": m["id"], "result": {"userAgent": "gia"}})
        elif pt == "thread/start":
            p = m.get("params") or {}
            DA_GHI["thread_start"] = p
            luu()
            ra({"id": m["id"], "result": {"thread": {"id": "luong-pd64"}, "model": "gpt-gia", "modelProvider": "openai",
                                          "serviceTier": tra_tier(p.get("serviceTier"))}})
        elif pt == "turn/start":
            DA_GHI["turn_start"] = m.get("params")
            luu()
            ra({"id": m["id"], "result": {"turn": {"id": "luot-pd64"}}})
            break

    def tb(pt, p):
        ra({"method": pt, "params": {"threadId": "luong-pd64", "turnId": "luot-pd64", **p}})
    tb("item/completed", {"item": {"type": "agentMessage", "id": "m1", "text": "ok"}})
    tb("thread/tokenUsage/updated", {"tokenUsage": {"total": {"inputTokens": 1, "outputTokens": 1}, "last": {}}})
    tb("turn/completed", {"turn": {"id": "luot-pd64", "status": "completed"}})
    time.sleep(60)   # app-server thật vẫn chạy sau lượt: bên gọi phải tự dừng (K2)


if __name__ == "__main__":
    main()
