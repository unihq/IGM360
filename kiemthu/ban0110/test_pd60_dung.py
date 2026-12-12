"""Bài kiểm 0.11.0 P16 T7-01 – PD60 nút dừng, phía máy chủ (BV #22, QĐ409; Tasklist_0110 cụm ⑦ T7-01).

- `luot.dung(luot_id, nguoidung_id)`: lượt của người khác / không có → LookupError (404); lượt đã xong hoặc không có
  người nghe → ValueError (409); lượt đang chạy → đặt cờ `Nghe.dung`, trả {"trangthai": "dung"}.
- Đường A23 `POST /api/trochuyen/luot/{luot_id}/dung` → 200 {"trangthai": "dung"} · 404 · 409; luồng phát sự kiện `dung`;
  tin AI `trangthai='dung'` giữ phần chữ đã có; F04 01 dòng `dung_luot` (nhánh `DaDung` có sẵn – không đổi).
- Cả cây tiến trình: CLI giả sinh 01 tiến trình con; bấm dừng → sau `GIAY_CHO_DUNG` + 01 giây 0 tiến trình còn sống
  (Linux – `os.killpg`; nhánh Windows `dung_nhom` chỉ ngắt tiến trình cha, máy GitHub là chuẩn).
0 CLI thật, 0 mạng.
"""
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_pd35_congcu_la import NenPD35
from kiemthu.ban087.test_n0_luot import TL, Nen
from maychu.dulieu import maso
from maychu.hethong.mohinh import congai, luot, trochuyen

CHU_404 = "Câu trả lời này đã xong hoặc không còn chạy. Bạn mở lại cuộc trò chuyện để xem"   # QĐ358 (câu 404 A13 có sẵn)
HDR = {"X-IGM360": "1"}


class NenDung(Nen):
    def chay_luot(self):
        """Mở 01 lượt có người nghe: `congai.goi` giả đẩy chữ "Phần đầu" rồi chờ cờ dừng tối đa 10 giây."""
        vao = threading.Event()

        def goi(cau, **k):
            n = congai._NGHE.get()
            n.them_chu("Phần đầu")
            vao.set()
            if n.dung.wait(10):
                raise congai.DaDung()
            return dict(TL)
        self.enterContext(mock.patch.object(congai, "goi", side_effect=goi))
        kq = trochuyen.bat_luot(None, self.ng, "Câu 01", self.dl)
        self.assertTrue(vao.wait(5))
        return kq["luot_id"]

    def api(self, ng=None):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": ng or self.ng, "phien_id": "p1",
                                                                        "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)


class KiemPD60(NenDung):
    def test_pd60_dung(self):
        ma = self.chay_luot()
        with self.assertRaises(LookupError):
            luot.dung(ma, maso.tao())                                   # lượt của người khác
        with self.assertRaises(LookupError):
            luot.dung("khong-co", self.ng)
        self.assertEqual(luot.dung(ma, self.ng), {"trangthai": "dung"})
        lt = self.cho_xong(ma)
        self.assertEqual([e["loai"] for e in lt.su_kien if e["loai"] in luot.KET_THUC], ["dung"])
        ai = [t for t in self.tin() if t[1] == "ai"]
        self.assertEqual([(t[2], t[3]) for t in ai], [("Phần đầu", "dung")])   # phần chữ đã có, trangthai 'dung'
        self.assertEqual(len(self.f04("dung_luot")), 1)
        self.assertEqual([x[3] for x in self.g02()], ["huy"])
        with self.assertRaises(ValueError):
            luot.dung(ma, self.ng)                                      # lượt đã xong → 409

    def test_pd60_khong_nguoi_nghe(self):
        """Lượt đồng bộ (không người nghe) không dừng được → ValueError (409), cờ không đặt."""
        lt = luot.Luot(maso.tao(), maso.tao(), self.ng)
        luot.vao_so(lt)
        self.addCleanup(luot.roi_so, lt, False)
        with self.assertRaises(ValueError):
            luot.dung(lt.id, self.ng)

    def test_pd60_a23_duong_that(self):
        """Hợp đồng 02 đầu A23: 200 {"trangthai": "dung"} · 404 (câu QĐ358) · 409; 0 trường khác."""
        ma = self.chay_luot()
        r = self.api(maso.tao()).post(f"/api/trochuyen/luot/{ma}/dung", headers=HDR)
        self.assertEqual((r.status_code, r.json()["detail"]), (404, CHU_404))
        c = self.api()
        r = c.post("/api/trochuyen/luot/khong-co/dung", headers=HDR)
        self.assertEqual(r.status_code, 404)
        r = c.post(f"/api/trochuyen/luot/{ma}/dung", headers=HDR)
        self.assertEqual((r.status_code, r.json()), (200, {"trangthai": "dung"}))
        self.cho_xong(ma)
        r = c.post(f"/api/trochuyen/luot/{ma}/dung", headers=HDR)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, CHU_404))
        r = c.get(f"/api/trochuyen/luot/{ma}/sukien")                  # luồng phát lại có sự kiện `dung`
        self.assertIn('"loai": "dung"', r.text)

    def test_pd60_qua_can_dang_nhap(self):
        """A23 là POST qua `can_dang_nhap` – nơi kiểm đầu báo `X-IGM360` (api.py dòng 40) và phiên đăng nhập."""
        from maychu.web import api
        r = next(x for x in api.router.routes if getattr(x, "path", "").endswith("/trochuyen/luot/{luot_id}/dung"))
        self.assertEqual(r.methods, {"POST"})
        self.assertIn(api.can_dang_nhap, [d.call for d in r.dependant.dependencies])


def con_song(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:   # tiến trình đã chết chờ thu dọn (zombie) coi như đã dừng
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return True


@unittest.skipUnless(os.name == "posix", "nhánh Windows `dung_nhom` chỉ ngắt tiến trình cha – máy GitHub (Linux) là chuẩn")
class KiemPD60CaCay(NenPD35):
    def test_pd60_dung_ca_cay(self):
        with tempfile.TemporaryDirectory() as t:
            pid_tep = Path(t) / "pid.txt"
            tep = Path(t) / "cli_gia.py"
            tep.write_text("import os, subprocess, sys, time\n"
                           "c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                           f"open({str(pid_tep)!r}, 'w').write(f'{{os.getpid()}} {{c.pid}}')\n"
                           "time.sleep(60)\n", encoding="utf-8")
            that = congai.subprocess.Popen
            nghe = congai.Nghe()
            lt = luot.Luot(maso.tao(), maso.tao(), maso.tao())
            lt.nghe = nghe
            luot.vao_so(lt)
            self.addCleanup(luot.roi_so, lt, False)
            pid = []

            def bam():
                for _ in range(200):
                    if pid_tep.exists() and len(pid_tep.read_text().split()) == 2:
                        pid.extend(int(x) for x in pid_tep.read_text().split())
                        break
                    time.sleep(0.05)
                self.assertEqual(luot.dung(lt.id, lt.nguoidung_id), {"trangthai": "dung"})   # đường người bấm
                bam_luc.append(time.monotonic())
            bam_luc = []
            tok = congai._NGHE.set(nghe)
            try:
                with mock.patch.object(congai.subprocess, "Popen",
                                       side_effect=lambda l, *a, **k: that([sys.executable, str(tep)], *a, **k)):
                    b = threading.Thread(target=bam)
                    b.start()
                    with self.assertRaises(congai.DaDung):
                        congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=lt.id)
                    xong_luc = time.monotonic()
                    b.join(15)
            finally:
                congai._NGHE.reset(tok)
            self.assertEqual((len(pid), len(bam_luc)), (2, 1))
            # tiến trình con giữ ống ra của CLI giả: chỉ ngắt tiến trình cha thì lượt treo tới khi con tự hết (60 giây)
            self.assertLess(xong_luc - bam_luc[0], congai.GIAY_CHO_DUNG + 3)
            time.sleep(congai.GIAY_CHO_DUNG + 1)
            self.assertEqual([con_song(p) for p in pid], [False, False])   # CLI giả + tiến trình con


if __name__ == "__main__":
    unittest.main()
