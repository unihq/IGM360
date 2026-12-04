"""Bài kiểm 0.11.0 P16 T7-05 – PD56 phía máy chủ [DL]: bước công cụ, chi tiết bước lúc đang chạy, nguồn web
(QĐ472 HU2, QĐ461, QĐ462; CDA phiếu 23 mục 38.4 điểm 3; CPO T705-CHU-KQ 04/12/2026; Tasklist cụm ⑦ T7-05).

- Luồng `stream-json` của Claude: khối `tool_use` → sự kiện `buoc` {ten} lúc mở khối (như cũ) + `buoc_ct` {ten, ct} lúc đóng
  khối, `ct` lấy từ tham số đã nhận đủ: câu tìm, tên miền trang, TÊN tệp (không đường dẫn), mẫu tìm, lệnh; gộp khoảng trắng,
  bỏ ký tự điều khiển, ≤ 80 ký tự. `buoc_ct` chỉ để hiện lúc đang chạy – KHÔNG lưu (CPO T705-CHU-KQ (2)).
- Nguồn web: địa chỉ trong kết quả `WebSearch` (dòng `user` → `tool_result` của đúng khối WebSearch; định dạng "Links: [...]"
  của CLI 2.1.332) + địa chỉ `WebFetch`; chỉ http(s), ≤ 500 ký tự, không trùng, ≤ 20.
- Codex: `command_execution` (lệnh), `web_search` (câu tìm) → `buoc_ct` khi có chữ; thiếu thì không phát.
- Tin AI lưu H08 `phu.buoc` = {so, ten: ≤ 20 tên ≤ 40 ký tự} (bước của nguồn đã trả lời – sau lần `lam_lai` cuối), `phu.nguon_web`
  (≤ 20 url); lượt 0 bước → không có khóa; tin dừng giữa chừng cũng lưu số bước. 0 tham số trong H08.
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import threading
import unittest
from unittest import mock

from kiemthu.ban087.test_n0_luot import TL, Nen
from maychu.hethong.mohinh import congai, luot, trochuyen


def dong_su_kien(i, loai, **k):
    return json.dumps({"type": "stream_event", "event": {"type": loai, "index": i, **k}}, ensure_ascii=False)


def khoi_cong_cu(i, ma, ten, thamso):
    s = json.dumps(thamso, ensure_ascii=False)
    return [dong_su_kien(i, "content_block_start", content_block={"type": "tool_use", "id": ma, "name": ten, "input": {}}),
            dong_su_kien(i, "content_block_delta", delta={"type": "input_json_delta", "partial_json": s[:7]}),
            dong_su_kien(i, "content_block_delta", delta={"type": "input_json_delta", "partial_json": s[7:]}),
            dong_su_kien(i, "content_block_stop")]


def ket_qua(ma, noidung, cha=None):
    return json.dumps({"type": "user", "parent_tool_use_id": cha,
                       "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": ma, "content": noidung}]}},
                      ensure_ascii=False)


def links(*url):
    return 'Web search results for query: "q"\n\nLinks: ' + json.dumps([{"title": "T", "url": u} for u in url]) + "\n\nREMINDER: x"


class Ghi:
    def __init__(self):
        self.ds = []

    def __call__(self, loai, **du):
        self.ds.append((loai, du))


class KiemPD56DocDan(unittest.TestCase):
    def nghe(self):
        g = Ghi()
        return congai.Nghe(g), g

    def test_pd56_claude_buoc_ct_nguon(self):
        n, g = self.nghe()
        doc = congai._doc_dan_claude(n)
        dai = "dự báo   thời tiết\nHà Nội\t" + "x" * 200
        dong = [*khoi_cong_cu(1, "tu_1", "WebSearch", {"query": "dự báo thời tiết Hà Nội tuần này"}),
                ket_qua("tu_1", links("https://a.test/x", "https://b.test/y?z=1", "javascript:alert(1)", "ftp://c.test",
                                      "https://a.test/x", "https://d.test/" + "p" * 600)),
                *khoi_cong_cu(2, "tu_2", "WebFetch", {"url": "https://c.test/trang/dai?a=1", "prompt": "tóm tắt"}),
                *khoi_cong_cu(3, "tu_3", "Read", {"file_path": "/dulieu/bimat/bao_cao.xlsx"}),
                ket_qua("tu_3", "nội dung có https://khong-lay.test"),
                ket_qua("tu_1", links("https://con.test"), cha="tu_9"),
                *khoi_cong_cu(4, "tu_4", "Grep", {"pattern": dai}),
                *khoi_cong_cu(5, "tu_5", "Glob", {}),
                dong_su_kien(6, "content_block_start", content_block={"type": "text", "text": ""}),
                dong_su_kien(6, "content_block_delta", delta={"type": "text_delta", "text": "Trả lời"})]
        for d in dong:
            doc(d)
        buoc = [(l, d) for l, d in g.ds if l in ("buoc", "buoc_ct")]
        self.assertEqual(buoc[:6], [("buoc", {"ten": "WebSearch"}), ("buoc_ct", {"ten": "WebSearch", "ct": "dự báo thời tiết Hà Nội tuần này"}),
                                    ("buoc", {"ten": "WebFetch"}), ("buoc_ct", {"ten": "WebFetch", "ct": "c.test"}),
                                    ("buoc", {"ten": "Read"}), ("buoc_ct", {"ten": "Read", "ct": "bao_cao.xlsx"})])   # tên tệp, 0 đường dẫn
        ct = buoc[7][1]["ct"]
        self.assertEqual(buoc[6], ("buoc", {"ten": "Grep"}))
        self.assertTrue(ct.startswith("dự báo thời tiết Hà Nội x"), ct)                    # gộp khoảng trắng, xuống dòng, tab
        self.assertEqual(len(ct), 80)
        self.assertTrue(ct.endswith("…"))
        self.assertEqual(buoc[8], ("buoc", {"ten": "Glob"}))                                # tham số trống → 0 buoc_ct
        self.assertEqual(len(buoc), 9)
        self.assertEqual(n.nguon, ["https://a.test/x", "https://b.test/y?z=1", "https://c.test/trang/dai?a=1"])
        self.assertEqual(n.chu_da_co(), "Trả lời")

    def test_pd56_nguon_tran_20(self):
        n, _g = self.nghe()
        doc = congai._doc_dan_claude(n)
        for d in [*khoi_cong_cu(1, "tu_1", "WebSearch", {"query": "q"}),
                  ket_qua("tu_1", [{"type": "text", "text": links(*(f"https://s{i}.vn" for i in range(30)))}])]:
            doc(d)
        self.assertEqual(n.nguon, [f"https://s{i}.vn" for i in range(20)])                   # nội dung dạng mảng khối chữ; ≤ 20

    def test_pd56_lam_lai_bo_nguon(self):
        n, _g = self.nghe()
        n.them_nguon("https://a.test")
        n.them_chu("x")
        n.lam_lai()
        self.assertEqual(n.nguon, [])                                                       # nguồn trước đã bỏ – theo nguồn trả lời

    def test_pd56_lam_lai_khi_chi_co_buoc(self):
        """CDA N-T705-1: nguồn trước chỉ mới chạy bước / gom link (0 chữ) rồi hỏng → vẫn bỏ + phát `lam_lai`; chưa có gì → 0 sự kiện."""
        n, g = self.nghe()
        n.lam_lai()
        self.assertEqual(g.ds, [])                                                          # lần thử nguồn đầu: không phát
        n.buoc("WebSearch")
        n.lam_lai()
        self.assertEqual([l for l, _ in g.ds], ["buoc", "lam_lai"])
        n.lam_lai()
        self.assertEqual([l for l, _ in g.ds], ["buoc", "lam_lai"])                         # đã bỏ rồi: không phát lặp
        n.them_nguon("https://a.test")
        n.lam_lai()
        self.assertEqual((g.ds[-1][0], n.nguon), ("lam_lai", []))

    def test_pd56_url_dau_cau_multiedit(self):
        """CDA NÊN mục 43: link trong chữ bỏ dấu câu cuối, ")" thừa; giữ ")" cân; MultiEdit hiện tên tệp."""
        self.assertEqual(congai._url_ket_qua("xem https://c.test/3). và https://vi.example.org/wiki/A_(b), https://d.test/x?y=1!"),
                         ["https://c.test/3", "https://vi.example.org/wiki/A_(b)", "https://d.test/x?y=1"])
        self.assertEqual(congai.chi_tiet_buoc("MultiEdit", {"file_path": "D:\\kho\\bi_mat\\ke_hoach.md"}), "ke_hoach.md")

    def test_pd56_codex(self):
        n, g = self.nghe()
        doc = congai._doc_dan_codex(n)
        for o in ({"type": "item.started", "item": {"type": "command_execution", "command": "ls   -la\n/dulieu"}},
                  {"type": "item.started", "item": {"type": "web_search", "query": "giá vàng hôm nay"}},
                  {"type": "item.started", "item": {"type": "mcp_tool_call"}}):
            doc(json.dumps(o, ensure_ascii=False))
        self.assertEqual(g.ds, [("buoc", {"ten": "command_execution"}), ("buoc_ct", {"ten": "command_execution", "ct": "ls -la /dulieu"}),
                                ("buoc", {"ten": "web_search"}), ("buoc_ct", {"ten": "web_search", "ct": "giá vàng hôm nay"}),
                                ("buoc", {"ten": "mcp_tool_call"})])


class KiemPD56Luu(Nen):
    def chay(self, lam, dung=False):
        vao = threading.Event()

        def goi(cau, **k):
            n = congai._NGHE.get()
            lam(n)
            if not dung:
                return dict(TL)
            vao.set()
            n.dung.wait(10)
            raise congai.DaDung()
        self.enterContext(mock.patch.object(congai, "goi", side_effect=goi))
        kq = trochuyen.bat_luot(None, self.ng, "Câu 01", self.dl)
        if dung:
            self.assertTrue(vao.wait(5))
            luot.dung(kq["luot_id"], self.ng)
        self.cho_xong(kq["luot_id"])
        return [t for t in trochuyen.xem(kq["hoithoai_id"], self.ng, self.dl)["tinnhan"] if t["vai"] == "ai"]

    def test_pd56_buoc(self):
        def lam(n):
            n.buoc("Read")
            n.them_chu("dở")
            n.lam_lai()                                                                     # nguồn trước bỏ: bước trước không tính
            for i in range(25):
                n.buoc("WebSearch" if i % 2 else "X" * 60)
                n.phat("buoc_ct", ten="WebSearch", ct="câu tìm bí mật")
            n.them_nguon("https://a.test/1")
            n.them_nguon("https://b.test/2")
        ai = self.chay(lam)
        p = ai[0]["phu"]
        self.assertEqual(p["buoc"]["so"], 25)
        self.assertEqual(len(p["buoc"]["ten"]), 20)
        self.assertEqual(p["buoc"]["ten"][:2], ["X" * 40, "WebSearch"])                     # ≤ 40 ký tự
        self.assertEqual(set(p["buoc"]), {"so", "ten"})
        self.assertEqual(p["nguon_web"], ["https://a.test/1", "https://b.test/2"])
        tho = self.sql("Bot", "SELECT phu_json FROM tinnhan WHERE vai = 'ai'")[0][0]
        self.assertNotIn("câu tìm bí mật", tho)                                            # CPO T705-CHU-KQ (2): 0 tham số trong H08
        self.assertEqual(ai[0]["noidung"], "Trả lời đủ")

    def test_pd56_nguon_hong_truoc_chu_dau(self):
        """CDA N-T705-1 (phiếu 23 mục 43): nguồn 1 chạy 02 bước + 02 link rồi hỏng TRƯỚC chữ đầu → tin của nguồn 2 chỉ 01 bước, 0 link."""
        def lam(n):
            n.lam_lai()                                                                     # lần thử nguồn 1 (congai._thu)
            n.buoc("WebSearch")
            n.buoc("WebFetch")
            n.them_nguon("https://a.test/1")
            n.them_nguon("https://b.test/2")
            n.lam_lai()                                                                     # nguồn 1 hỏng, 0 chữ → sang nguồn 2
            n.buoc("Read")
        p = self.chay(lam)[0]["phu"]
        self.assertEqual(p["buoc"], {"so": 1, "ten": ["Read"]})
        self.assertNotIn("nguon_web", p)

    def test_pd56_noi_lai_giay(self):
        """CDA N-T705-2, CPO chốt B: sự kiện mang `ms` từ lúc bắt đầu lượt; màn xem trả `luot_dang_ms` (chỉ bộ nhớ) – tải lại ở
        giây 20 → trang tính 20 ± 1 giây; lượt xong → None."""
        vao, ra = threading.Event(), threading.Event()

        def goi(cau, **k):
            n = congai._NGHE.get()
            n.buoc("Read")
            vao.set()
            ra.wait(10)
            n.them_chu("Trả lời")
            return dict(TL)
        self.enterContext(mock.patch.object(congai, "goi", side_effect=goi))
        kq = trochuyen.bat_luot(None, self.ng, "Câu 01", self.dl)
        self.assertTrue(vao.wait(5))
        lt = luot.lay(kq["luot_id"], self.ng)
        lt.bat_mono -= 20                                                                   # lượt đã chạy 20 giây
        x = trochuyen.xem(kq["hoithoai_id"], self.ng, self.dl)
        self.assertEqual(x["luot_dang"], kq["luot_id"])
        self.assertTrue(20000 <= x["luot_dang_ms"] < 21000, x["luot_dang_ms"])
        ra.set()
        self.cho_xong(kq["luot_id"])
        ev = lt.doi(0, 0)
        self.assertTrue(all(isinstance(e["ms"], int) for e in ev))
        self.assertEqual([e["ms"] for e in ev], sorted(e["ms"] for e in ev))                 # tăng dần theo thứ tự phát
        self.assertGreaterEqual(next(e for e in ev if e["loai"] == "chu")["ms"], 20000)
        self.assertIsNone(trochuyen.xem(kq["hoithoai_id"], self.ng, self.dl)["luot_dang_ms"])

    def test_pd56_khong_buoc(self):
        ai = self.chay(lambda n: None)
        self.assertNotIn("buoc", ai[0].get("phu") or {})
        self.assertNotIn("nguon_web", ai[0].get("phu") or {})

    def test_pd56_dung_giua_chung(self):
        def lam(n):
            n.buoc("WebSearch")
            n.them_nguon("https://a.test/1")
            n.them_chu("Phần đầu")
        ai = self.chay(lam, dung=True)
        self.assertEqual(ai[0]["trangthai"], "dung")
        self.assertEqual(ai[0]["phu"]["buoc"], {"so": 1, "ten": ["WebSearch"]})
        self.assertEqual(ai[0]["phu"]["nguon_web"], ["https://a.test/1"])


if __name__ == "__main__":
    unittest.main()
