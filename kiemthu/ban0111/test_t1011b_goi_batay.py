"""Bài kiểm 0.11.1 cụm ⑩ T10-11b – gọi giọng phía máy chủ: bắt tay SDP, H12, lời nói → H08, bộ đệm đoạn cuối, luồng sự kiện
(QĐ446, QĐ449, QĐ693 (2), QĐ703 (a), QĐ786; CDA phiếu 23 mục 84 (3), 84.3, 133.5 B10, B11; CPO TRA-HOI-T1011b chọn A, mã lỗi
khuôn {"detail", "ma"}, H07 tạo ở câu nói đầu).

Hợp đồng 02 đầu (QĐ738 (1)):
- POST /api/giong/goi {"sdp": "<offer>", "hoithoai_id": "<mã>" | null} → 200 {"cuoc_id", "sdp"}.
  Lỗi {"detail": ma, "ma": ma}: 400 sdp_sai · 404 khong_co (cuộc không của người gọi) · 409 dang_goi · 503 chua_duoc_bat ·
  503 dung_co_ban · 429 het_han_muc · 504 het_gio (25 giây).
  Ví dụ: api('/api/giong/goi', {method: 'POST', body: {sdp: pc.localDescription.sdp, hoithoai_id: D.htId}}).
- POST /api/giong/goi/{cuoc_id}/ketthuc {} → 200 {"thoiluong_giay": n}; không phải cuộc của người gọi → 404 khong_co.
- GET /api/giong/goi/{cuoc_id}/sukien (SSE, `id:` + Last-Event-ID như lượt): chu {vai: nguoi | ai, chu, xong, tin_id?} ·
  hoithoai {hoithoai_id} · ket_thuc {ly_do: gac | ngat | loi}. Cuộc người khác / không có → 404 cùng câu.
app-server giả `as_live_gia.py` chạy bằng trình Python của bài kiểm – 0 CLI thật, 0 mạng.
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso, phienban
from maychu.hethong.giong import goi
from maychu.hethong.mohinh import dangnhap_goi as dg, nangcli, trochuyen

DAY = Path(__file__).resolve().parent
GOC = DAY.parents[1]
PY = [sys.executable, "-X", "utf8"]
H = {"X-IGM360": "1"}
OFFER = "v=0\r\no=- 1 2 IN IP4 0.0.0.0\r\ns=-\r\n"


class NenLive(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        self.ghi = Path(self.tam.name) / "ghi"
        self.ghi.mkdir()
        bien = {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat", "IGM360_CODEX_CLI": "cli-khong-co",
                "IGM360_THUMUC_CHATGPT": str(Path(self.tam.name) / "codex")}
        self.enterContext(mock.patch.dict(os.environ, bien))
        khoitao.tao_het(self.dl)
        self.ng, self.ng2 = maso.tao(), maso.tao()
        self.addCleanup(goi.xoa_so)
        self.addCleanup(goi.dung_het)
        self.kb = "thuong"
        goc = goi._lenh
        self.enterContext(mock.patch.object(goi, "_lenh", side_effect=lambda cli: [*PY, str(DAY / "as_live_gia.py"), self.kb,
                                                                                    str(self.ghi), *goc(cli)]))
        dg.ghi_nguon("chatgpt", 2, self.dl)
        self.enterContext(mock.patch.object(dg, "trang_thai", side_effect=lambda g, tk, bo_nho=False: {
            "da_noi": tk == 2, "goi_dang_dung": None}))
        self.enterContext(mock.patch.object(nangcli, "ban_cli", side_effect=lambda g, thumuc=None: ("codex-cli 0.172.0", None)))

    # ---- công cụ ----
    def p(self, ng=None):
        return {"nguoidung_id": ng or self.ng, "vaitro": "chu"}

    def nhan(self) -> list:
        ra = []
        for f in sorted(self.ghi.glob("*.jsonl")):
            if f.name == "phat.jsonl":
                continue
            ra += [json.loads(x)["nhan"] for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        return ra

    def phat(self, *ds):
        with open(self.ghi / "phat.jsonl", "a", encoding="utf-8") as f:
            for d in ds:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")

    def noi(self, vai, chu=None, delta=None):
        p = {"threadId": "$T", "role": vai}
        if delta is not None:
            return {"method": "thread/realtime/transcript/delta", "params": {**p, "delta": delta}}
        return {"method": "thread/realtime/transcript/done", "params": {**p, "text": chu}}

    def cho(self, dk, giay=10):
        het = time.monotonic() + giay
        while time.monotonic() < het:
            if dk():
                return True
            time.sleep(0.05)
        return False

    def sql(self, cau, ts=(), tep="Bot"):
        cn = ketnoi.mo(tep, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def h12(self, cuoc_id):
        r = self.sql("SELECT nguoidung_id, nhacungcap, hoithoai_id, batdau_luc, ketthuc_luc, thoiluong_giay, trangthai"
                     " FROM cuoc_goi WHERE id = ?", (cuoc_id,))
        return dict(zip(("nguoi", "ncc", "ht", "bd", "kt", "tl", "tt"), r[0])) if r else None

    def tin(self, ht):
        return self.sql("SELECT vai, noidung, kenh_nguon, nhatky_ai_id, giongnoi_id FROM tinnhan WHERE hoithoai_id = ?"
                        " ORDER BY rowid", (ht,))

    def cuoc_tc(self, ng=None):
        ht = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, 'Cũ', 'dung', '2026-12-01 08:00:00', '2026-12-01 08:00:00')", (ht, ng or self.ng))
            cn.commit()
        finally:
            cn.close()
        return ht

    def goi_(self, ht=None, ng=None):
        return goi.bat_dau(self.p(ng), {"sdp": OFFER, "hoithoai_id": ht}, self.dl)

    def loi(self, ma, ham, *a, **k):
        with self.assertRaises(goi.LoiGoi) as e:
            ham(*a, **k)
        self.assertEqual(e.exception.ma, ma)
        return e.exception


class KiemBatTay(NenLive):
    def test_bat_tay_tra_sdp(self):   # 2.3: thread mỗi cuộc (ephemeral, read-only, never) → realtime v3 webrtc → SDP đúng luồng
        ht = self.cuoc_tc()
        kq = self.goi_(ht)
        self.assertEqual(set(kq), {"cuoc_id", "sdp"})
        self.assertEqual(kq["sdp"], "v=0 tra-loi")                                # bỏ SDP của luồng khác
        ds = self.nhan()
        ls = next(x for x in ds if x.get("method") == "thread/start")["params"]
        self.assertEqual((ls["ephemeral"], ls["sandbox"], ls["approvalPolicy"]), (True, "read-only", "never"))
        self.assertNotEqual(Path(ls["cwd"]).resolve(), GOC.resolve())
        bd = next(x for x in ds if x.get("method") == "thread/realtime/start")["params"]
        self.assertEqual((bd["version"], bd["outputModality"], bd["transport"]), ("v3", "audio", {"type": "webrtc", "sdp": OFFER}))
        self.assertIs(bd["includeStartupContext"], False)
        self.assertNotIn("dynamicTools", json.dumps(ds))
        h = self.h12(kq["cuoc_id"])
        self.assertEqual((h["nguoi"], h["ncc"], h["ht"], h["tt"]), (self.ng, "chatgpt_02", ht, "dang_goi"))
        self.assertTrue(h["bd"])
        f04 = self.sql("SELECT congcu, lenhcon, thamso_tomtat, nguoi_id FROM nhatky_thaotac WHERE congcu = 'giong'", tep="Nhatky")
        self.assertEqual(len(f04), 1)
        self.assertEqual(f04[0][1:2], ("goi",))
        self.assertIn("chatgpt_02", f04[0][2])                                     # F04 có mã nguồn (QĐ703 (a))
        self.assertNotIn("v=0", f04[0][2])                                         # không ghi SDP
        self.assertEqual(f04[0][3], self.ng)

    def test_lich_su_cuoc_vao_initialitems(self):   # như mã gốc restore_history: ≤ 12 tin gần nhất, vai user / assistant
        ht = self.cuoc_tc()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for i in range(15):
                trochuyen._ghi_tin(cn, ht, "nguoi" if i % 2 == 0 else "ai", f"câu {i:02d}")
            trochuyen._ghi_tin(cn, ht, "hethong", "tin hệ thống")
        finally:
            cn.close()
        self.goi_(ht)
        bd = next(x for x in self.nhan() if x.get("method") == "thread/realtime/start")["params"]
        it = bd["initialItems"]
        self.assertEqual(len(it), 12)
        self.assertEqual(it[-1], {"role": "user", "text": "câu 14"})
        self.assertEqual(it[0], {"role": "assistant", "text": "câu 03"})
        self.assertNotIn("tin hệ thống", json.dumps(it, ensure_ascii=False))

    def test_sdp_sai(self):   # 400 trước mọi việc: 0 app-server, 0 H12
        for than in (None, [], "v=0", {}, {"sdp": ""}, {"sdp": 5}, {"sdp": "khong phai sdp"},
                     {"sdp": "v=0" + "x" * goi.TRAN_SDP}, {"sdp": OFFER, "hoithoai_id": 7}):
            with self.subTest(than=str(than)[:40]):
                e = self.loi("sdp_sai", goi.bat_dau, self.p(), than, self.dl)
                self.assertEqual(e.http, 400)
        self.assertEqual(self.nhan(), [])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM cuoc_goi")[0][0], 0)

    def test_cuoc_nguoi_khac_404(self):   # hoithoai_id không của người gọi / đã xóa → 404 khong_co, 0 H12
        ht = self.cuoc_tc(self.ng2)
        self.assertEqual(self.loi("khong_co", self.goi_, ht).http, 404)
        self.assertEqual(self.loi("khong_co", self.goi_, "khong-co-ma").http, 404)
        ht2 = self.cuoc_tc()
        self.sql("SELECT 1")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE hoithoai SET trangthai = 'daxoa' WHERE id = ?", (ht2,))
            cn.commit()
        finally:
            cn.close()
        self.loi("khong_co", self.goi_, ht2)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM cuoc_goi")[0][0], 0)

    def test_mot_nguoi_mot_cuoc_409(self):
        kq = self.goi_()
        self.assertEqual(self.loi("dang_goi", self.goi_).http, 409)
        self.assertTrue(self.goi_(ng=self.ng2)["cuoc_id"])                       # người khác gọi được
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertTrue(self.goi_()["cuoc_id"])                                    # gác xong gọi lại được

    def test_chua_duoc_bat_va_het_luot(self):   # trạng thái T10-11a: không bật được → 503; hết lượt → 429
        with mock.patch.object(goi, "trang_thai", return_value={"duoc_bat": False, "nguon": None, "ly_do": "chu_tat"}):
            self.assertEqual(self.loi("chua_duoc_bat", self.goi_).http, 503)
        with mock.patch.object(goi, "trang_thai", return_value={"duoc_bat": False, "nguon": None, "ly_do": "het_luot"}):
            self.assertEqual(self.loi("het_han_muc", self.goi_).http, 429)
        self.assertEqual(self.nhan(), [])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM cuoc_goi")[0][0], 0)
        self.assertTrue(self.goi_()["cuoc_id"])                                    # lỗi không giữ chỗ "đang gọi"

    def test_het_gio_504(self):   # app-server im 25 giây → 504, H12 'loi' có giờ kết thúc, không giữ chỗ
        self.kb = "im_sdp"
        with mock.patch.object(goi, "GIAY_SDP", 1):
            self.assertEqual(self.loi("het_gio", self.goi_).http, 504)
        (tt, kt), = self.sql("SELECT trangthai, ketthuc_luc FROM cuoc_goi")
        self.assertEqual(tt, "loi")
        self.assertTrue(kt)
        self.assertTrue(any(x.get("method") == "thread/realtime/stop" for x in self.nhan()))
        self.kb = "thuong"
        goi.dung_het()
        self.assertTrue(self.goi_()["cuoc_id"])

    def test_loi_bat_tay(self):   # lỗi WebRTC → 503 dung_co_ban (giao diện lùi Cơ bản); hết hạn mức → 429; H12 'loi'
        for kb, ma, http in (("loi_sdp", "dung_co_ban", 503), ("het", "het_han_muc", 429), ("loi_luong", "dung_co_ban", 503),
                             ("loi_batdau", "dung_co_ban", 503)):
            with self.subTest(kb=kb):
                goi.dung_het()
                self.kb = kb
                self.assertEqual(self.loi(ma, self.goi_).http, http)
        self.assertEqual([r[0] for r in self.sql("SELECT trangthai FROM cuoc_goi")], ["loi", "loi", "loi"])   # loi_luong: chưa có H12

    def test_app_server_khong_chay(self):
        with mock.patch.object(goi, "lay_may", side_effect=goi.LoiMay("khong_chay")):
            self.assertEqual(self.loi("dung_co_ban", self.goi_).http, 503)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM cuoc_goi")[0][0], 0)


class KiemKetThuc(NenLive):
    def test_ket_thuc(self):   # gác máy: realtime/stop, H12 'xong' + thời lượng, F04 kết thúc; người khác 404; gác lại trả số cũ
        kq = self.goi_()
        ma = kq["cuoc_id"]
        with self.assertRaises(LookupError):
            goi.ket_thuc(ma, self.ng2, self.dl)
        with self.assertRaises(LookupError):
            goi.ket_thuc("khong-co", self.ng, self.dl)
        r = goi.ket_thuc(ma, self.ng, self.dl)
        self.assertEqual(set(r), {"thoiluong_giay"})
        self.assertIsInstance(r["thoiluong_giay"], int)
        h = self.h12(ma)
        self.assertEqual((h["tt"], h["tl"]), ("xong", r["thoiluong_giay"]))
        self.assertTrue(h["kt"])
        self.assertTrue(any(x.get("method") == "thread/realtime/stop" for x in self.nhan()))
        self.assertEqual(goi.ket_thuc(ma, self.ng, self.dl), r)                  # gác lại (trang bấm 02 lần) → 200 số cũ
        with self.assertRaises(LookupError):
            goi.ket_thuc(ma, self.ng2, self.dl)
        f04 = [x[0] for x in self.sql("SELECT thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'giong' ORDER BY rowid",
                                      tep="Nhatky")]
        self.assertEqual(len(f04), 2)
        self.assertIn("kết thúc", f04[1])

    def test_dau_kia_ngat(self):   # closed từ app-server → cuộc xong, sự kiện ket_thuc ngat; app-server chết → 'loi'
        kq = self.goi_()
        c = goi.lay_cuoc(kq["cuoc_id"], self.ng)
        self.phat({"method": "thread/realtime/closed", "params": {"threadId": "$T", "reason": "x"}})
        self.assertTrue(self.cho(lambda: self.h12(kq["cuoc_id"])["tt"] == "xong"))
        self.assertEqual(c.doi(0, 1)[-1]["loai"], "ket_thuc")
        self.assertEqual(c.doi(0, 1)[-1]["ly_do"], "ngat")
        kq2 = self.goi_()
        goi.dung_het()
        self.assertTrue(self.cho(lambda: self.h12(kq2["cuoc_id"])["tt"] == "loi"))

    def test_don_cuoc_treo(self):   # máy chủ tắt đột ngột: H12 'dang_goi' còn lại → khởi động đánh 'loi' (không chặn tua mãi)
        kq = self.goi_()
        goi.xoa_so()                                                               # như máy chủ chết: sổ trong bộ nhớ mất
        self.assertEqual(self.h12(kq["cuoc_id"])["tt"], "dang_goi")
        self.assertEqual(goi.don_cuoc_treo(self.dl), 1)
        h = self.h12(kq["cuoc_id"])
        self.assertEqual(h["tt"], "loi")
        self.assertTrue(h["kt"])
        self.assertEqual(goi.don_cuoc_treo(self.dl), 0)

    def test_khoidong_goi_don_cuoc_treo(self):
        k = (GOC / "maychu/khoidong.py").read_text(encoding="utf-8")
        self.assertIn("giong_goi.don_cuoc_treo()", k)


class KiemLoiNoi(NenLive):
    def test_done_ghi_h08(self):   # 84 (3): done user / assistant → 02 tin H08 kenh_nguon goi_giong, 0 H11, tìm chữ thấy
        ht = self.cuoc_tc()
        self.goi_(ht)
        self.phat(self.noi("user", "Doanh thu tuần này thế nào"), self.noi("assistant", "Dạ em chưa tra được trong cuộc gọi"))
        self.assertTrue(self.cho(lambda: len(self.tin(ht)) == 2))
        self.assertEqual(self.tin(ht), [("nguoi", "Doanh thu tuần này thế nào", "goi_giong", None, None),
                                        ("ai", "Dạ em chưa tra được trong cuộc gọi", "goi_giong", None, None)])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM giongnoi_luot")[0][0], 0)
        phu = [json.loads(x[0]) if x[0] else None for x in self.sql("SELECT phu_json FROM tinnhan ORDER BY rowid")]
        self.assertEqual(phu, [None, {"nguon_id": self.sql("SELECT id FROM nguon_ai", tep="Viecnen")[0][0]}])   # nhãn nguồn tin AI
        self.assertEqual([x["tin_id"] for x in trochuyen.tim(self.ng, "doanh thu", thumuc=self.dl)["ketqua"]],
                         [self.sql("SELECT id FROM tinnhan WHERE vai = 'nguoi'")[0][0]])
        f04 = " ".join(x[0] for x in self.sql("SELECT thamso_tomtat FROM nhatky_thaotac", tep="Nhatky"))
        self.assertNotIn("Doanh thu", f04)                                         # F04 không chứa lời nói

    def test_bo_dem_doan_cuoi(self):   # 84.3: delta AI không có done rồi gác → 01 tin từ bộ đệm; delta người không done → 0 tin
        ht = self.cuoc_tc()
        kq = self.goi_(ht)
        self.phat(self.noi("user", delta="Alo em"), self.noi("assistant", delta="Dạ em "), self.noi("assistant", delta="nghe"))
        c = goi.lay_cuoc(kq["cuoc_id"], self.ng)
        self.assertTrue(self.cho(lambda: any(e.get("chu") == "Dạ em nghe" for e in c.doi(0, 0.1))))
        self.assertEqual(self.tin(ht), [])
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual(self.tin(ht), [("ai", "Dạ em nghe", "goi_giong", None, None)])

    def test_done_sau_delta_khong_trung(self):   # done sau delta → 01 tin bằng text của done; gác sau đó không ghi thêm
        ht = self.cuoc_tc()
        kq = self.goi_(ht)
        self.phat(self.noi("assistant", delta="Dạ "), self.noi("assistant", delta="vâng"), self.noi("assistant", "Dạ vâng ạ"))
        self.assertTrue(self.cho(lambda: len(self.tin(ht)) == 1))
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual(self.tin(ht), [("ai", "Dạ vâng ạ", "goi_giong", None, None)])

    def test_done_rong(self):   # done chữ rỗng: người → lấy chữ đã nghe; AI → lấy bộ đệm; cả 02 rỗng → 0 tin
        ht = self.cuoc_tc()
        kq = self.goi_(ht)
        self.phat(self.noi("user", delta="Chào"), self.noi("user", ""), self.noi("assistant", "   "))
        self.assertTrue(self.cho(lambda: len(self.tin(ht)) == 1))
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual([t[:2] for t in self.tin(ht)], [("nguoi", "Chào")])


class KiemTaoCuoc(NenLive):
    def test_tao_h07_o_cau_dau(self):   # B11: H07 + H08 + H12.hoithoai_id cùng 01 giao dịch; câu sau vào cùng H07
        kq = self.goi_()
        c = goi.lay_cuoc(kq["cuoc_id"], self.ng)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM hoithoai")[0][0], 0)
        self.phat(self.noi("user", "Nhắc anh lịch họp chiều nay với nhà cung cấp trái cây miền Tây nhé"),
                  self.noi("assistant", "Dạ em ghi nhận"), self.noi("user", "Cảm ơn em"))
        self.assertTrue(self.cho(lambda: self.sql("SELECT COUNT(*) FROM tinnhan")[0][0] == 3))
        (ht, nguoi, loai, ten, tt), = self.sql("SELECT id, nguoidung_id, loai, tieude, trangthai FROM hoithoai")
        self.assertEqual((nguoi, loai, tt), (self.ng, "troly", "dung"))
        self.assertEqual(ten, trochuyen._ten_tu_dat("Nhắc anh lịch họp chiều nay với nhà cung cấp trái cây miền Tây nhé"))
        self.assertEqual(self.h12(kq["cuoc_id"])["ht"], ht)
        self.assertEqual(len(self.tin(ht)), 3)
        ev = [e for e in c.doi(0, 0.1) if e["loai"] == "hoithoai"]
        self.assertEqual([e["hoithoai_id"] for e in ev], [ht])                      # báo trang 01 lần
        self.assertIsNotNone(trochuyen.xem(ht, self.ng, self.dl))                  # người gọi mở được cuộc

    def test_tao_h07_mot_giao_dich(self):   # B11: ghi H08 lỗi → không còn H07, H12.hoithoai_id vẫn trống
        kq = self.goi_()
        goc = trochuyen._ghi_tin

        def hong(cn, *a, **k):
            if k.get("kenh_nguon") == "goi_giong" and not getattr(hong, "da", False):
                hong.da = True
                raise RuntimeError("hong")
            return goc(cn, *a, **k)
        with mock.patch.object(trochuyen, "_ghi_tin", side_effect=hong):
            self.phat(self.noi("user", "Câu đầu"))
            self.assertTrue(self.cho(lambda: getattr(hong, "da", False)))
            time.sleep(0.3)
            self.assertEqual(self.sql("SELECT COUNT(*) FROM hoithoai")[0][0], 0)
            self.assertIsNone(self.h12(kq["cuoc_id"])["ht"])
            self.phat(self.noi("user", "Câu sau"))
            self.assertTrue(self.cho(lambda: self.sql("SELECT COUNT(*) FROM hoithoai")[0][0] == 1))
        (ht,), = self.sql("SELECT id FROM hoithoai")
        self.assertEqual(self.h12(kq["cuoc_id"])["ht"], ht)
        self.assertEqual([t[1] for t in self.tin(ht)], ["Câu sau"])

    def test_khong_noi_khong_tao(self):   # B11: gọi không nói gì → 0 H07
        kq = self.goi_()
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM hoithoai")[0][0], 0)
        self.assertIsNone(self.h12(kq["cuoc_id"])["ht"])


class KiemSuKien(NenLive):
    def test_su_kien_khong_lan_cuoc(self):   # B10: sự kiện chia theo cuộc; không có SDP; chữ nháp người + AI
        a = self.goi_()
        b = self.goi_(ng=self.ng2)
        ca, cb = goi.lay_cuoc(a["cuoc_id"], self.ng), goi.lay_cuoc(b["cuoc_id"], self.ng2)
        self.assertIsNone(goi.lay_cuoc(a["cuoc_id"], self.ng2))                   # cuộc người khác như không có
        self.assertIsNone(goi.lay_cuoc("khong-co", self.ng))
        luong_a = next(x["params"]["threadId"] for x in self.nhan() if x.get("method") == "thread/realtime/start")
        self.phat({"method": "thread/realtime/transcript/delta", "params": {"threadId": luong_a, "role": "user", "delta": "Xin"}},
                  {"method": "thread/realtime/transcript/done", "params": {"threadId": luong_a, "role": "user", "text": "Xin chào"}})
        self.assertTrue(self.cho(lambda: any(e.get("xong") for e in ca.doi(0, 0.1))))
        ev = ca.doi(0, 0.1)
        chu = [(e["vai"], e["chu"], e["xong"]) for e in ev if e["loai"] == "chu"]
        self.assertEqual(chu, [("nguoi", "Xin", False), ("nguoi", "Xin chào", True)])
        self.assertTrue(next(e for e in ev if e["loai"] == "chu" and e["xong"])["tin_id"])
        self.assertEqual([e["so"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertNotIn("v=0", json.dumps(ev))
        self.assertEqual([e for e in cb.doi(0, 0.3) if e["loai"] == "chu"], [])

    def test_ket_thuc_gac(self):
        a = self.goi_()
        c = goi.lay_cuoc(a["cuoc_id"], self.ng)
        goi.ket_thuc(a["cuoc_id"], self.ng, self.dl)
        ev = c.doi(0, 1)
        self.assertEqual((ev[-1]["loai"], ev[-1]["ly_do"]), ("ket_thuc", "gac"))
        self.assertTrue(c.ket_thuc)
        self.assertIs(goi.lay_cuoc(a["cuoc_id"], self.ng), c)                    # giữ một lúc để trang nối lại


class KiemApi(NenLive):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.api = api
        self.app = khoidong.app
        self.c = TestClient(khoidong.app)
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        self.vao(self.ng)

    def vao(self, ng):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": ng, "vaitro": "nhanvien"}

    def test_chua_dang_nhap_401(self):
        self.app.dependency_overrides.pop(self.api.can_dang_nhap, None)
        self.assertEqual(self.c.post("/api/giong/goi", json={"sdp": OFFER}, headers=H).status_code, 401)
        self.assertEqual(self.c.post("/api/giong/goi/x/ketthuc", json={}, headers=H).status_code, 401)
        self.assertEqual(self.c.get("/api/giong/goi/x/sukien").status_code, 401)

    def test_duong_goi(self):
        r = self.c.post("/api/giong/goi", json={"sdp": OFFER, "hoithoai_id": None}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["sdp"], "v=0 tra-loi")
        ma = r.json()["cuoc_id"]
        r2 = self.c.post("/api/giong/goi", json={"sdp": OFFER}, headers=H)
        self.assertEqual((r2.status_code, r2.json()), (409, {"detail": "dang_goi", "ma": "dang_goi"}))
        r3 = self.c.post("/api/giong/goi", content=b"{khong phai json", headers=H)
        self.assertEqual((r3.status_code, r3.json()), (400, {"detail": "sdp_sai", "ma": "sdp_sai"}))
        r4 = self.c.post("/api/giong/goi", content=b"{" + b" " * (goi.TRAN_THAN + 1), headers=H)
        self.assertEqual((r4.status_code, r4.json()["ma"]), (400, "sdp_sai"))
        self.vao(self.ng2)
        k = self.c.post(f"/api/giong/goi/{ma}/ketthuc", json={}, headers=H)
        self.assertEqual((k.status_code, k.json()), (404, {"detail": "khong_co", "ma": "khong_co"}))
        s = self.c.get(f"/api/giong/goi/{ma}/sukien")
        s2 = self.c.get("/api/giong/goi/khong-co/sukien")
        self.assertEqual((s.status_code, s.json()), (s2.status_code, s2.json()))   # B10: cùng 404, cùng câu
        self.assertEqual(s.status_code, 404)
        self.vao(self.ng)
        k = self.c.post(f"/api/giong/goi/{ma}/ketthuc", json={}, headers=H)
        self.assertEqual(k.status_code, 200)
        self.assertEqual(set(k.json()), {"thoiluong_giay"})

    def test_sukien_sse(self):   # SSE như lượt: id + data, kết thúc ở ket_thuc, phát lại từ Last-Event-ID
        ht = self.cuoc_tc()
        r = self.c.post("/api/giong/goi", json={"sdp": OFFER, "hoithoai_id": ht}, headers=H)
        ma = r.json()["cuoc_id"]
        self.phat(self.noi("user", "Chào em"))
        self.assertTrue(self.cho(lambda: len(self.tin(ht)) == 1))
        goi.ket_thuc(ma, self.ng, self.dl)
        s = self.c.get(f"/api/giong/goi/{ma}/sukien")
        self.assertEqual(s.status_code, 200)
        self.assertTrue(s.headers["content-type"].startswith("text/event-stream"))
        ds = [json.loads(x[6:]) for x in s.text.splitlines() if x.startswith("data: ")]
        self.assertEqual([d["loai"] for d in ds], ["chu", "ket_thuc"])
        self.assertIn("id: 1", s.text)
        s2 = self.c.get(f"/api/giong/goi/{ma}/sukien", headers={"Last-Event-ID": "1"})
        self.assertEqual([json.loads(x[6:])["loai"] for x in s2.text.splitlines() if x.startswith("data: ")], ["ket_thuc"])


class KiemMa(unittest.TestCase):
    def test_khong_ghi_loi_noi_ra_nhat_ky(self):   # A12: nhật ký chỉ tên lỗi; không lưu tiếng (QĐ449)
        m = (GOC / "maychu/hethong/giong/goi.py").read_text(encoding="utf-8")
        for cam in ("auth.json", "dynamicTools", "os.environ.copy", "appendAudio", ".wav", "clientManagedHandoffs"):
            self.assertNotIn(cam, m)


if __name__ == "__main__":
    unittest.main()
