"""Bài kiểm 0.11.2 T11-06 – gọi giọng: ghi chữ lỗi của bên cung cấp AI ra nhật ký máy chủ an toàn + 401 thì mở lại app-server
thử lại 01 lần (QĐ799; CDA KT-QD799; CPO SOAT-0112-CDA-T11-06: che JWT đứng riêng, 401 còn cuộc khác cùng tiến trình
thì không đóng, bài 401 có hạn giờ; CPO LIVE-401: "realtime/error có 401 → đóng MayAS nguồn đó, mở mới, thử lại 01 lần
(không vòng); Gỡ tài khoản / đăng nhập lại ChatGPT → đóng MayAS Live của nguồn đó").

Hợp đồng 02 đầu: KHÔNG đổi (POST /api/giong/goi vẫn 200 {cuoc_id, sdp} · 503 dung_co_ban · 429 het_han_muc …; 0 chữ giao diện).
- Nhật ký: `goi_giong loi_realtime buoc=<bat_tay|cuoc> nguon=chatgpt_<tk> chu=<params.message đã che mã dài hạn, khóa sk-…,
  Bearer …; ký tự điều khiển thành dấu cách; ≤ 300 ký tự>`.
- realtime/error có 401 lúc bắt tay → đóng app-server của nguồn, mở tiến trình mới, luồng mới, gửi lại realtime/start cùng
  SDP; H12 giữ 01 dòng. 401 cả 02 lần → 503 dung_co_ban như cũ (không vòng).
app-server giả `kiemthu/ban0111/as_live_gia.py` (kịch bản 401_mot, 401_hai) – 0 CLI thật, 0 mạng; dữ liệu thư mục tạm.
"""
import json
import threading
import unittest
from pathlib import Path
from unittest import mock

from maychu.hethong.giong import goi
from maychu.hethong.kekhoa import che as chemod
from maychu.hethong.mohinh import dangnhap_goi as dg
from kiemthu.ban0111.test_t1011b_goi_batay import NenLive

GOC = Path(__file__).resolve().parents[2]
DAI = "B" * 30
HAN_GIAY = 20   # bài 401: mã lặp vô hạn thì báo đỏ sau 20 giây, không treo bộ bài


def chay_han(tc, ham, *a, **k):
    """Chạy `ham` ở luồng riêng, chờ tối đa HAN_GIAY giây; quá hạn → bài đỏ. Lỗi của `ham` ném lại nguyên kiểu."""
    kq = {}

    def chay():
        try:
            kq["tra"] = ham(*a, **k)
        except BaseException as e:  # noqa: BLE001 – ném lại ở luồng bài
            kq["loi"] = e
    t = threading.Thread(target=chay, daemon=True, name="igm360-bai-han")
    t.start()
    t.join(HAN_GIAY)
    if t.is_alive():
        tc.fail(f"quá {HAN_GIAY} giây – bắt tay 401 lặp / treo")
    if "loi" in kq:
        raise kq["loi"]
    return kq.get("tra")


class KiemCheLoi(unittest.TestCase):
    def test_che_khoa_va_cat(self):
        khoa = "sk-" + "proj-" + "A" * 40   # ghép lúc chạy
        ma = "sk-ant-oat01-" + DAI
        jwt = "eyJ" + "h" * 20 + "." + "eyJ" + "p" * 30 + "." + "s" * 25   # JWT đứng riêng, không có Bearer (ghép lúc chạy)
        tho = ("401 Unauthorized\nAuthorization: Bearer " + "eyJ" + "x" * 30 + "\r\n\t\x00\x07\x1b[31m key " + khoa + " ma " + ma
               + " " + " token " + jwt + " " + "z" * 500)
        kq = chemod.che_loi(tho)
        self.assertLessEqual(len(kq), 300)
        for lo in ("A" * 40, DAI, "eyJ" + "x" * 30, "proj-", "h" * 20, "p" * 30, "s" * 25):
            self.assertNotIn(lo, kq)
        self.assertTrue(all(ord(c) >= 32 and not 0x7f <= ord(c) <= 0x9f and c not in "  " for c in kq), repr(kq))
        self.assertIn("Bearer ••••", kq)
        self.assertIn("sk-••••", kq)
        self.assertIn("sk-ant-oat01-••••", kq)   # che mã dài hạn giữ dấu cũ
        self.assertIn("token eyJ•••• ", kq)
        mot = "eyJ" + "a" * 10 + "." + "b" * 10 + "."   # JWT không chữ ký (alg none)
        self.assertEqual(chemod.che_loi("x " + mot + " y"), "x eyJ•••• y")
        self.assertTrue(kq.startswith("401 Unauthorized Authorization: Bearer ••••"))

    def test_kieu_khac_va_che_cu_khong_doi(self):
        self.assertEqual(chemod.che_loi(None), "")
        self.assertEqual(chemod.che_loi(5), "5")
        self.assertEqual(chemod.che_loi("webrtc failed"), "webrtc failed")
        self.assertEqual(chemod.che_loi("eyJ đọc tệp a.b.c"), "eyJ đọc tệp a.b.c")   # không đủ 03 phần → giữ
        khac = "sk-" + "ant-" + "api03-" + "khong-phai-ma-daihan"
        self.assertEqual(chemod.che(khac), khac)   # `che` giữ như cũ (bài LOI-NANGCLI-3)
        self.assertEqual(chemod.che_loi(khac), "sk-••••")


class KiemLaLoi401(unittest.TestCase):
    def test_nhan_401(self):
        co = ("Realtime call failed: 401 Unauthorized", "HTTP 401", "unauthorized: token expired", "status=401")
        khong = ("webrtc failed", "You've hit your usage limit.", "status 4010", "id 14012", "", None)
        for m in co:
            self.assertTrue(goi._la_401({"params": {"message": m}}), m)
        for m in khong:
            self.assertFalse(goi._la_401({"params": {"message": m}}), m)
        self.assertFalse(goi._la_401({}))


class KiemThuLai401(NenLive):
    def tien_trinh(self) -> int:
        return len([f for f in self.ghi.glob("*.jsonl") if f.name != "phat.jsonl"])

    def test_401_lan_dau_mo_lai_tra_sdp(self):
        self.kb = "401_mot"
        with self.assertLogs("maychu.hethong.giong.goi", "WARNING") as nk:
            kq = chay_han(self, self.goi_, self.cuoc_tc())
        self.assertEqual(kq["sdp"], "v=0 tra-loi-lan-2")
        self.assertEqual(self.tien_trinh(), 2)                       # tiến trình cũ đóng, mở 01 tiến trình mới
        self.assertEqual(len([m for m in goi._MAY.values() if m.song]), 1)
        ds = self.nhan()
        self.assertEqual(sum(1 for x in ds if x.get("method") == "thread/realtime/start"), 2)
        bd = [x["params"] for x in ds if x.get("method") == "thread/realtime/start"]
        self.assertEqual(bd[0]["transport"], bd[1]["transport"])     # gửi lại đúng SDP của trình duyệt
        self.assertNotEqual(bd[0]["threadId"], bd[1]["threadId"])   # luồng mới trên tiến trình mới
        self.assertEqual(self.sql("SELECT COUNT(*) FROM cuoc_goi")[0][0], 1)   # H12 01 dòng
        self.assertEqual(self.h12(kq["cuoc_id"])["tt"], "dang_goi")
        dong = [r for r in nk.output if "loi_realtime" in r]
        self.assertEqual(len(dong), 1)
        self.assertIn("buoc=bat_tay nguon=chatgpt_02 chu=Realtime call failed: 401 Unauthorized Authorization: Bearer ••••", dong[0])
        chu = dong[0].split(" chu=", 1)[1]
        self.assertLessEqual(len(chu), 300)
        self.assertNotIn("A" * 40, dong[0])
        self.assertNotIn("\n", dong[0])
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual(self.h12(kq["cuoc_id"])["tt"], "xong")

    def test_401_ca_hai_lan_503_khong_vong(self):
        self.kb = "401_hai"
        with self.assertLogs("maychu.hethong.giong.goi", "WARNING") as nk:
            self.assertEqual(self.loi("dung_co_ban", chay_han, self, self.goi_).http, 503)
        self.assertEqual(self.tien_trinh(), 2)                       # đúng 01 lần mở lại
        self.assertEqual(sum(1 for x in self.nhan() if x.get("method") == "thread/realtime/start"), 2)
        self.assertEqual(len([r for r in nk.output if "loi_realtime" in r]), 2)
        self.assertEqual([r[0] for r in self.sql("SELECT trangthai FROM cuoc_goi")], ["loi"])
        self.assertNotIn(self.ng, goi._THEO_NGUOI)                  # nhả chỗ người gọi

    def test_401_con_cuoc_khac_khong_dong(self):   # CPO SOAT-0112-CDA-T11-06 (2): 02 người, cùng nguồn chatgpt_02
        self.kb = "401_sau"
        kq = chay_han(self, self.goi_)                               # người 01 đang gọi trên tiến trình nguồn 02
        m = goi._MAY[2]
        with self.assertLogs("maychu.hethong.giong.goi", "WARNING") as nk:
            self.assertEqual(self.loi("dung_co_ban", chay_han, self, self.goi_, None, self.ng2).http, 503)   # như cũ: về Cơ bản
        self.assertEqual(self.tien_trinh(), 1)                       # không đóng, không mở tiến trình mới
        self.assertIs(goi._MAY[2], m)
        self.assertTrue(m.song)
        self.assertEqual(sum(1 for x in self.nhan() if x.get("method") == "thread/realtime/start"), 2)   # không gửi lại
        self.assertEqual(self.h12(kq["cuoc_id"])["tt"], "dang_goi")   # cuộc của người 01 không bị cắt
        self.assertIsNotNone(goi.lay_cuoc(kq["cuoc_id"], self.ng))
        self.assertTrue(any("khong_mo_lai_401 con_cuoc=1" in r for r in nk.output), nk.output)
        self.assertEqual(sorted(r[0] for r in self.sql("SELECT trangthai FROM cuoc_goi")), ["dang_goi", "loi"])
        self.assertNotIn(self.ng2, goi._THEO_NGUOI)
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertEqual(self.h12(kq["cuoc_id"])["tt"], "xong")

    def test_401_cuoc_khac_da_xong_thi_mo_lai(self):   # cuộc cũ đã gác (còn giữ trong sổ ≤ 120 giây) không tính là đang dùng
        self.kb = "401_sau"
        kq = chay_han(self, self.goi_)
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        kq2 = chay_han(self, self.goi_, None, self.ng2)                # 401 → mở tiến trình mới, lần đầu trả SDP
        self.assertEqual(kq2["sdp"], "v=0 tra-loi-lan-2")
        self.assertEqual(self.tien_trinh(), 2)
        goi.ket_thuc(kq2["cuoc_id"], self.ng2, self.dl)

    def test_han_gio_bat_duoc_treo(self):   # bài tự chứng minh: hàm không về trong hạn → bài đỏ (không treo bộ bài)
        su = threading.Event()
        self.addCleanup(su.set)
        with mock.patch(__name__ + ".HAN_GIAY", 0.3), self.assertRaises(AssertionError):
            chay_han(self, su.wait)

    def test_loi_khong_phai_401_khong_mo_lai(self):
        self.kb = "loi_sdp"
        with self.assertLogs("maychu.hethong.giong.goi", "WARNING") as nk:
            self.assertEqual(self.loi("dung_co_ban", self.goi_).http, 503)
        self.assertEqual(self.tien_trinh(), 1)
        self.assertTrue(any("buoc=bat_tay nguon=chatgpt_02 chu=webrtc failed" in r for r in nk.output))

    def test_loi_trong_cuoc_ghi_nhat_ky(self):   # realtime/error giữa cuộc (≈ goi.py _xu_ly): ghi chữ đã che, kết thúc 'loi'
        kq = self.goi_()
        khoa = "sk-" + "proj-" + "C" * 40
        with self.assertLogs("maychu.hethong.giong.goi", "WARNING") as nk:
            self.phat({"method": "thread/realtime/error", "params": {"threadId": "$T", "message": "mat ket noi\n" + khoa}})
            self.assertTrue(self.cho(lambda: self.h12(kq["cuoc_id"])["tt"] == "loi"))
        dong = [r for r in nk.output if "loi_realtime" in r]
        self.assertEqual(len(dong), 1)
        self.assertIn("buoc=cuoc nguon=chatgpt_02 chu=mat ket noi sk-••••", dong[0])
        self.assertNotIn("C" * 40, dong[0])

    def test_go_va_dang_nhap_lai_dong_live(self):
        kq = self.goi_()
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        self.assertIn(2, goi._MAY)
        m = goi._MAY[2]
        with mock.patch.object(dg, "_dang_xuat", return_value=True):
            dg.go("chatgpt", 2, self.dl)
        self.assertNotIn(2, goi._MAY)
        self.assertFalse(m.song)
        dg.ghi_nguon("chatgpt", 2, self.dl)                            # nối lại sau khi gỡ (G06 ngung)
        kq2 = self.goi_()                                             # lần gọi sau mở tiến trình mới
        goi.ket_thuc(kq2["cuoc_id"], self.ng, self.dl)
        m2 = goi._MAY[2]
        with mock.patch.object(dg, "tim_trung", return_value=None), mock.patch.object(dg, "ghi_nguon"):
            kq3 = dg._ket_thuc("chatgpt", 2)                           # đăng nhập lại xong
        self.assertTrue(kq3.get("xong"), kq3)
        self.assertNotIn(2, goi._MAY)
        self.assertFalse(m2.song)

    def test_go_claude_khong_dong_live(self):
        kq = self.goi_()
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        dg._dong_live("claude", 2)
        self.assertIn(2, goi._MAY)

    def test_dong_may_chi_dong_dung_tien_trinh(self):
        kq = self.goi_()
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)
        m = goi._MAY[2]
        self.assertFalse(goi.dong_may(2, object()))   # tiến trình khác (luồng khác đã mở lại) → không đóng
        self.assertIs(goi._MAY[2], m)
        self.assertTrue(goi.dong_may(2, m))
        self.assertFalse(goi.dong_may(2))


class KiemMa(unittest.TestCase):
    def test_chi_ghi_chu_qua_che_loi(self):
        m = (GOC / "maychu/hethong/giong/goi.py").read_text(encoding="utf-8")
        self.assertEqual(m.count("che_loi("), 1)
        self.assertEqual(m.count('.get("message")'), 4)   # _ghi_loi_realtime (qua che_loi) + _la_401, _loi_bat_tay (chỉ so chữ)
        # + _ngat_neu_khoa (0.12.0 T120-05, QĐ807: so chữ khóa; chữ ghi F04 qua che_loi trong khoa_tk.ngat)
        self.assertIn('che_loi((tin.get("params") or {}).get("message"))', m)
        self.assertNotIn("print(", m)


if __name__ == "__main__":
    unittest.main()
