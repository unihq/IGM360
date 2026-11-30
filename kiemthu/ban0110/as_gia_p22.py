"""`codex app-server` giả cho bài kiểm 0.11.0 P22 (QĐ720; PD119–PD124): công cụ máy chủ khai (`dynamicTools`).
Không gọi hãng, không đọc mạng, không nhập gì từ `kiemthu` / `maychu`. Chạy: python as_gia_p22.py <kịch bản .json> <tệp ghi>.

Khuôn JSON theo bản ghim Codex rust-v0.172.0 (bản sao chỉ đọc ngoài kho, CDA PT-QD720 15.1) – mỗi mẫu ghi nguồn:
- `initialize.capabilities.experimentalApi` – codex-rs/app-server/README.md dòng 119.
- `thread/start.dynamicTools` – app-server-protocol/src/protocol/v2/thread.rs dòng 154–160 (trường thử nghiệm
  "thread/start.dynamicTools"); phần tử: schema/typescript/v2/DynamicToolSpec.ts + DynamicToolFunctionSpec.ts
  ({type: "function", name, description, inputSchema, deferLoading?}).
- Yêu cầu máy chủ gửi `item/tool/call` – app-server-protocol/src/protocol/common.rs dòng 1964–1968; params
  schema/json/DynamicToolCallParams.json (threadId, turnId, callId, tool, namespace, arguments); vòng gọi
  app-server/tests/suite/v2/dynamic_tools.rs dòng 584–692 (item/started → item/tool/call → trả → item/completed).
- Item `dynamicToolCall` lúc bắt đầu: tests/suite/v2/dynamic_tools.rs dòng 451–471 (id, namespace, tool, arguments,
  status InProgress, contentItems / success / durationMs rỗng); lúc xong: cùng tệp dòng 504–531 (status Completed,
  contentItems, success, durationMs).
- Câu trả của bên gọi `{contentItems: [{type: "inputText", text}], success}` – tests/suite/v2/dynamic_tools.rs dòng
  494–501; app-server/src/dynamic_tools.rs `decode_response` / `fallback_response`.
- initialize / thread/start / turn/start / agentMessage / turn/completed: như `kiemthu/ban087/as_gia.py` (N0 mốc 3).

Kịch bản (JSON): {"tu_choi_truong": bool, "truoc_luot": [bước], "buoc": [bước], "sau_het": [bước]}.
Bước: {"loai": "goi", "id", "arguments", "tool"?, "namespace"?, "luong"?, "luot"?, "call"?, "cho"? (giây, mặc định 10)}
  – thay "arguments" bằng "ma_tu_cau": "<chữ dấu hiệu>" (T2-02, bài hợp đồng đường thật L-C1-1): lấy mã từ dòng danh sách
  "- <mã> (…" đầu tiên chứa dấu hiệu trong câu turn/start máy chủ gửi (lời dặn thật) → arguments {"ma": mã}; không thấy
  → arguments null. Mã đã lấy ghi vào "ma_tu_cau" của tệp ghi. "tu_cau": {khóa: [mẫu, số cộng | null]} (P13 T3-05): mỗi
  khóa lấy nhóm 01 của mẫu tìm trong câu turn/start (số cộng thêm → số nguyên; null → giữ chữ), gộp vào "arguments";
  tham số đã lấy ghi vào "tu_cau" của tệp ghi.
· {"loai": "goi_doi", "ds": [bước goi, bước goi]} (gửi 02 yêu cầu rồi mới chờ cả 02 – Q5) · {"loai": "duyet", "id"}
· {"loai": "chu", "text"} · {"loai": "nghi", "giay"} · {"loai": "het"} (turn/completed).
Tệp ghi: {initialize, thread_start, cau, tra: {"<id>": câu trả hoặc null}, so_lan_goi}.
"""
import json
import os
import re
import sys
import threading
import time

KB_TEP, GHI = sys.argv[1], sys.argv[2]
with open(KB_TEP, encoding="utf-8") as _f:
    KB = json.load(_f)
LUONG, LUOT = "luong-p22", "luot-p22"
DA_GHI = {"tra": {}, "so_lan_goi": 0}
_KHOA_GHI = threading.Lock()
_DEN: dict = {}            # câu trả theo id (khóa json.dumps(id) – phân biệt 1 với "1")
_DIEU = threading.Condition()
_YEU_CAU: list = []        # dòng bên gọi gửi tới (initialize, thread/start…) theo thứ tự


def ra(o):
    sys.stdout.write(json.dumps(o, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def luu():
    """Ghi nguyên tử (tệp tạm rồi đổi tên): bên gọi dừng tiến trình giữa lúc ghi thì tệp ghi vẫn đủ bản trước."""
    with _KHOA_GHI:
        tam = GHI + ".tam"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(DA_GHI, f, ensure_ascii=False)
        for _ in range(50):
            try:
                os.replace(tam, GHI)
                return
            except PermissionError:   # Windows: bên kiểm đang đọc tệp ghi
                time.sleep(0.02)


def doc_vao():
    for dong in sys.stdin:
        try:
            m = json.loads(dong)
        except ValueError:
            continue
        with _DIEU:
            if "method" in m:
                _YEU_CAU.append(m)
            else:
                _DEN[json.dumps(m.get("id"))] = m
            _DIEU.notify_all()
    with _DIEU:
        _YEU_CAU.append(None)
        _DIEU.notify_all()


def cho_yeu_cau():
    with _DIEU:
        while not _YEU_CAU:
            _DIEU.wait()
        m = _YEU_CAU.pop(0)
    if m is None:
        sys.exit(0)
    return m


def cho_tra(id_, giay):
    het = time.monotonic() + giay
    k = json.dumps(id_)
    with _DIEU:
        while k not in _DEN:
            con = het - time.monotonic()
            if con <= 0:
                return None
            _DIEU.wait(con)
        return _DEN.pop(k)


def tb(pt, p):
    ra({"method": pt, "params": {"threadId": LUONG, "turnId": LUOT, **p}})


def gui_goi(b):
    """item/started (dynamicToolCall, đang chạy) + yêu cầu item/tool/call – dynamic_tools.rs 451–471, 674–682."""
    call = b.get("call") or f"call-{b['id']}"
    tool = b.get("tool", (DA_GHI.get("ten_cong_cu") or "igm360_doc_kynang"))
    if "ma_tu_cau" in b:   # mã lấy từ lời dặn thật, bài không tự đặt mã
        dong = next((x for x in (DA_GHI.get("cau") or "").split("\n") if x.startswith("- ") and b["ma_tu_cau"] in x), None)
        ma = dong[2:].split(" (", 1)[0] if dong else None
        DA_GHI.setdefault("ma_tu_cau", []).append(ma)
        b["arguments"] = {"ma": ma} if ma else None
    if "tu_cau" in b:   # P13 T3-05: tham số lấy từ câu thật – {khóa: [mẫu có 01 nhóm, số cộng thêm | null (giữ chữ)]}
        thamso = dict(b.get("arguments") or {})
        for khoa, (mau, cong) in b["tu_cau"].items():
            m = re.search(mau, DA_GHI.get("cau") or "")
            thamso[khoa] = (int(m.group(1)) + cong if cong is not None else m.group(1)) if m else None
        DA_GHI.setdefault("tu_cau", []).append(thamso)
        b["arguments"] = thamso
    tb("item/started", {"item": {"type": "dynamicToolCall", "id": call, "namespace": b.get("namespace"), "tool": tool,
                                 "arguments": b.get("arguments"), "status": "inProgress", "contentItems": None,
                                 "success": None, "durationMs": None}})
    p = {"threadId": b.get("luong", LUONG), "turnId": b.get("luot", LUOT), "callId": call, "tool": tool,
         "arguments": b.get("arguments")}
    if "namespace" in b:
        p["namespace"] = b["namespace"]
    ra({"id": b["id"], "method": "item/tool/call", "params": p})
    DA_GHI["so_lan_goi"] += 1
    return call, tool


def nhan_goi(b, call, tool):
    """Chờ câu trả rồi gửi item/completed (dynamic_tools.rs 504–531)."""
    m = cho_tra(b["id"], b.get("cho", 10))
    DA_GHI["tra"][json.dumps(b["id"])] = m
    luu()
    kq = (m or {}).get("result") or {}
    tb("item/completed", {"item": {"type": "dynamicToolCall", "id": call, "namespace": b.get("namespace"), "tool": tool,
                                   "arguments": b.get("arguments"), "status": "completed" if m and "result" in m else "failed",
                                   "contentItems": kq.get("contentItems"), "success": kq.get("success"), "durationMs": 1}})


def chay_buoc(ds):
    for b in ds:
        loai = b["loai"]
        if loai == "goi":
            nhan_goi(b, *gui_goi(b))
        elif loai == "goi_doi":
            da = [(x, *gui_goi(x)) for x in b["ds"]]
            for x, call, tool in da:
                nhan_goi(x, call, tool)
        elif loai == "duyet":
            ra({"id": b["id"], "method": "item/commandExecution/requestApproval", "params": {"threadId": LUONG}})
            DA_GHI["tra"][json.dumps(b["id"])] = cho_tra(b["id"], 10)
            luu()
        elif loai == "chu":
            tb("item/completed", {"item": {"type": "agentMessage", "id": f"m{time.monotonic_ns()}", "text": b["text"]}})
        elif loai == "nghi":
            time.sleep(b["giay"])
        elif loai == "het":
            tb("turn/completed", {"turn": {"id": LUOT, "status": "completed"}})


def main():
    threading.Thread(target=doc_vao, daemon=True).start()
    while True:
        m = cho_yeu_cau()
        pt = m.get("method")
        if pt == "initialize":
            DA_GHI["initialize"] = m.get("params")
            luu()
            ra({"id": m["id"], "result": {"userAgent": "gia"}})
        elif pt == "thread/start":
            DA_GHI["thread_start"] = m.get("params")
            ds = (m.get("params") or {}).get("dynamicTools") or []
            DA_GHI["ten_cong_cu"] = ds[0].get("name") if ds else None
            luu()
            if KB.get("tu_choi_truong") and "dynamicTools" in (m.get("params") or {}):
                ra({"id": m["id"], "error": {"code": -32600, "message": "thread/start.dynamicTools requires experimentalApi"}})
                continue
            ra({"id": m["id"], "result": {"thread": {"id": LUONG}, "model": "gpt-gia"}})
        elif pt == "turn/start":
            DA_GHI["cau"] = m["params"]["input"][0]["text"]
            luu()
            da = [(b, *gui_goi(b)) for b in KB.get("truoc_luot") or []]   # C2: yêu cầu tới TRƯỚC trả lời turn/start
            ra({"id": m["id"], "result": {"turn": {"id": LUOT}}})
            for b, call, tool in da:
                nhan_goi(b, call, tool)
            break
    chay_buoc(KB.get("buoc") or [])
    chay_buoc(KB.get("sau_het") or [])
    luu()
    time.sleep(KB.get("nghi_cuoi", 120))   # app-server thật vẫn chạy sau lượt: bên gọi phải tự dừng (K2)


if __name__ == "__main__":
    main()
