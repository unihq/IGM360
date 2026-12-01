"""Bài kiểm 0.11.0 P15 – mã QR link chia sẻ (QĐ730 – anh "Chọn B" 01/12/2026 08:12; CPO QD730-HOI-TL hướng A; CDA QD730-SOAT-KQ).

- `GET /api/chiase/{mã}/qr` → chỉ `{qr_svg}`; nội dung = `base_url` + đường link (mã hoặc địa chỉ tự đặt) – trùng link nút
  "Chép link" (`location.origin` + `duongdan`); dựng bằng segno có sẵn (`make_qr` – luôn QR thường, không ra Micro QR).
- Giải ngược từng ô của SVG trả về, so với ma trận segno dựng lại từ đúng chuỗi link.
- Chỉ chủ link; link thu hồi / mã sai / link người khác / cuộc ngoài `chiase.TRANGTHAI_XEM` (Đã xóa, QĐ729) → 404; Lưu trữ vẫn
  có QR; chưa đăng nhập → 401; `Cache-Control: no-store`; 0 ghi (H18 không đổi, 0 F04).
"""
import re
import struct
import unittest
import zlib

import segno

from kiemthu.ban0110.test_p15_chiase import H, NenP15
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import chiase

VIEN = 2   # border segno (như totp.qr_svg)


def o_svg(svg: str) -> set[tuple[int, int]]:
    """Ô tối của SVG segno: đường `M x y.5 h n m dx dy …` (mỗi `h n` = n ô liền trên hàng y)."""
    d = re.search(r' d="([^"]+)"', svg).group(1)
    x = y = 0.0
    o = set()
    for lenh, a, b in re.findall(r"([MmHhVv])\s*(-?\d+(?:\.\d+)?)(?:[ ,](-?\d+(?:\.\d+)?))?", d):
        if lenh == "M":
            x, y = float(a), float(b)
        elif lenh == "m":
            x, y = x + float(a), y + float(b)
        elif lenh == "h":
            n = int(float(a))
            o.update((int(y), int(x) + i) for i in range(n))
            x += n
        else:
            raise AssertionError(f"lệnh đường lạ {lenh}")
    return o


def o_ma_tran(noi_dung: str) -> tuple[set[tuple[int, int]], object]:
    q = segno.make_qr(noi_dung, error="m")
    return {(r + VIEN, c + VIEN) for r, hang in enumerate(q.matrix) for c, v in enumerate(hang) if v}, q


class KiemPD52QR(NenP15):
    def link(self, tieude="Báo cáo QR"):
        c, ht = self.khach(), self.cuoc(tieude)
        self.tin(ht, "Hỏi")
        return c, ht, self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]

    def qr(self, c, ma, ma_tt=200, **k):
        r = c.get(f"/api/chiase/{ma}/qr", **k)
        self.assertEqual(r.status_code, ma_tt, r.text)
        if ma_tt == 200:
            self.assertIn("no-store", r.headers.get("cache-control", ""))                       # CDA QD730-SOAT-KQ (3)
        return r.json()

    def dong_h18(self, ma):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT * FROM chiase_lienket WHERE ma_lienket = ?", (ma,)).fetchone()
        finally:
            cn.close()

    def test_pd52_qr(self):
        c, ht, ma = self.link()
        truoc = self.dong_h18(ma)
        kq = self.qr(c, ma)
        self.assertEqual(set(kq), {"qr_svg"})                                                    # không lộ mã, địa chỉ, số xem
        svg = kq["qr_svg"]
        self.assertTrue(svg.startswith("<svg") and "<script" not in svg.lower() and "xml" not in svg[:5])
        mong, q = o_ma_tran("http://testserver/s/" + ma)
        self.assertFalse(q.is_micro)
        self.assertEqual(o_svg(svg), mong)                                                       # từng ô khớp ma trận segno
        self.assertEqual(self.dong_h18(ma), truoc)                                                    # 0 ghi
        # địa chỉ tự đặt → QR theo địa chỉ tự đặt (trùng link chép)
        self.post(c, f"/chiase/{ma}/doi", {"duongdan": "Báo cáo QR"})
        self.assertEqual(o_svg(self.qr(c, ma)["qr_svg"]), o_ma_tran("http://testserver/s/bao-cao-qr")[0])
        # tên miền anh đang mở (Host do Caddy giữ nguyên) → QR theo đúng tên đó
        self.assertEqual(o_svg(self.qr(c, ma, headers={"host": "igm.example"})["qr_svg"]),
                         o_ma_tran("http://igm.example/s/bao-cao-qr")[0])

    def test_pd52_qr_404(self):
        c, ht, ma = self.link()
        self.qr(c, "khong-co-ma-nay", 404)
        luu = self.cuoc("Lưu trữ")
        self.tin(luu, "Hỏi")
        ma_luu = self.post(c, f"/trochuyen/{luu}/chiase")["ma_lienket"]
        self.dat(luu, trangthai="luutru")
        self.qr(c, ma_luu)                                                                       # Lưu trữ vẫn có QR (TRANGTHAI_XEM)
        self.dat(ht, trangthai="daxoa")
        r = c.get(f"/api/chiase/{ma}/qr")
        self.assertEqual((r.status_code, r.json()["detail"]), (404, chiase.CHU["khong_ton_tai"]))   # QĐ729: cuộc Đã xóa
        self.dat(ht, trangthai="dung")
        self.qr(c, ma)
        self.post(c, f"/chiase/{ma}/thuhoi")
        self.qr(c, ma, 404)                                                                      # link thu hồi không trả QR
        khac = maso.tao()
        ht_khac = self.cuoc("Lạ", ng=khac)
        self.tin(ht_khac, "Hỏi")
        self.qr(c, chiase.tao(ht_khac, khac, self.dl)["ma_lienket"], 404)                       # link người khác
        k = self.khach(dang_nhap=False)
        self.assertEqual(k.get(f"/api/chiase/{ma_luu}/qr").status_code, 401)

    def test_pd52_qr_cung_cach_totp(self):   # 0 thư viện mới: segno có sẵn; make_qr (không Micro QR); mã nguồn 01 chỗ dựng
        from pathlib import Path
        goc = Path(__file__).resolve().parents[2]
        nguon = (goc / "maychu" / "hethong" / "mohinh" / "chiase.py").read_text(encoding="utf-8")
        self.assertIn("segno.make_qr(", nguon)
        self.assertIn("segno==", (goc / "requirements.txt").read_text(encoding="utf-8"))
        self.assertNotIn("segno.make(", nguon)


if __name__ == "__main__":
    unittest.main()


def o_png(du: bytes):
    """Giải PNG segno (bảng màu 1 bit, lọc 0 / 2): đọc tâm từng ô → tập ô tối (màu #1F2329), cỡ ảnh, cỡ ô."""
    assert du.startswith(b"\x89PNG\r\n\x1a\n")
    i, nen, bang, idat = 8, None, [], b""
    while i < len(du):
        n, loai = struct.unpack(">I4s", du[i:i + 8])
        than = du[i + 8:i + 8 + n]
        if loai == b"IHDR":
            nen = struct.unpack(">IIBBBBB", than)
        elif loai == b"PLTE":
            bang = [than[j:j + 3] for j in range(0, n, 3)]
        elif loai == b"IDAT":
            idat += than
        i += 12 + n
    rong, cao, sau_bit, kieu_mau = nen[:4]
    assert (sau_bit, kieu_mau) == (1, 3), nen
    toi = bang.index(bytes.fromhex("1F2329"))
    tho, dong = zlib.decompress(idat), (rong + 7) // 8
    hang, truoc = [], bytes(dong)
    for r in range(cao):
        loc, du_hang = tho[r * (dong + 1)], tho[r * (dong + 1) + 1:(r + 1) * (dong + 1)]
        assert loc in (0, 2), loc                                                              # segno: lọc 0 (thường) / 2 (chép hàng trên)
        du_hang = du_hang if loc == 0 else bytes((x + y) & 255 for x, y in zip(du_hang, truoc))
        hang.append(du_hang)
        truoc = du_hang
    px = lambda x, y: (hang[y][x // 8] >> (7 - x % 8)) & 1
    return hang, rong, cao, toi, px


class KiemQD739Png(KiemPD52QR):
    """QĐ739: GET /api/chiase/{mã}/qr?kieu=png → image/png nền trắng, scale ≥ 10, tên ma-qr-<địa chỉ hoặc mã>.png (TẠM P15-18)."""

    def test_qd739_png(self):
        c, ht, ma = self.link()
        for duong, ten, url in ((ma, ma, ma), ("bao-cao-qr", "bao-cao-qr", "bao-cao-qr")):
            if duong != ma:
                self.post(c, f"/chiase/{ma}/doi", {"duongdan": duong})
            r = c.get(f"/api/chiase/{ma}/qr?kieu=png")
            self.assertEqual((r.status_code, r.headers["content-type"]), (200, "image/png"))
            self.assertIn("no-store", r.headers["cache-control"])
            self.assertEqual(r.headers["content-disposition"], f"attachment; filename*=UTF-8''ma-qr-{ten}.png")   # CDA NÊN: như A36
            hang, rong, cao, toi, px = o_png(r.content)
            q = segno.make_qr("http://testserver/s/" + url, error="m")
            self.assertGreaterEqual(chiase.QR_IN, 10)
            self.assertEqual((rong, cao), q.symbol_size(scale=chiase.QR_IN, border=VIEN))
            k = chiase.QR_IN
            o = {(y // k, x // k) for y in range(k // 2, cao, k) for x in range(k // 2, rong, k) if px(x, y) == toi}
            self.assertEqual(o, o_ma_tran("http://testserver/s/" + url)[0])                     # từng ô khớp ma trận segno
            self.assertNotEqual(px(1, 1), toi)                                                    # viền ngoài nền trắng

    def test_qd739_png_404(self):
        c, ht, ma = self.link()
        self.post(c, f"/chiase/{ma}/thuhoi")
        r = c.get(f"/api/chiase/{ma}/qr?kieu=png")
        self.assertEqual(r.status_code, 404)
        r = c.get(f"/api/chiase/{ma}/qr?kieu=gif")
        self.assertIn(r.status_code, (404, 422))
