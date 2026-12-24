"""Khung dùng chung cho bài kiểm báo cáo điều hành (T129-R1, T129-R2): thêm thẳng dòng vào Kho sạch đúng dạng phần ghi số để lại, tên giả, số giả."""
import json
from datetime import date, timedelta
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import ketnoi, maso, muigio
from maychu.hethong import congnap, ghiso

TIEN = ghiso.TIEN
QC = ghiso.QC


def ngay(tu, den):
    a, b = date.fromisoformat(tu), date.fromisoformat(den)
    return [(a + timedelta(days=i)).isoformat() for i in range((b - a).days + 1)]


class NenBaoCao(NenP7):
    HOM_NAY = "2026-12-22"

    def setUp(self):
        super().setUp()
        self.dat_ngay(self.HOM_NAY)
        self.chay(lambda c: (c.execute("INSERT INTO congty (id, ma, ten) VALUES ('ct1', 'CT1', 'Công ty Hoa Mai')"),
                             c.executemany("INSERT INTO kenh (id, ma, ten, loai) VALUES (?, ?, ?, ?)", [("k1", "K1", "TikTok Shop", "tiktokshop"), ("k2", "K2", "Shopee", "shopee")])))
        self.shop("S1", "Shop A")
        self.lo("L1", "2026-12-22")

    def dat_ngay(self, hn):
        if getattr(self, "_vaNgay", None):
            self._vaNgay.stop()
        self._vaNgay = mock.patch.object(muigio, "hom_nay", return_value=hn)
        self._vaNgay.start()
        self.addCleanup(mock.patch.stopall)

    def chay(self, ham):
        return congnap._giao_dich("Dulieu_Chinh", self.dl, ham)

    def shop(self, ma, ten, tien="MYR", kenh="k1", tu="2026-01-01", **k):
        d = {"id": ma.lower(), "ma": ma, "ten": ten, "tien_ma": tien, "congty_id": "ct1", "kenh_id": kenh, "hieuluc_tu": tu, "phienban": 1} | k
        self.chay(lambda c: c.execute(f"INSERT INTO shop ({', '.join(d)}) VALUES ({', '.join('?' * len(d))})", list(d.values())))

    def lo(self, ma, nhan, xong=None, tt="xong"):
        """Lô nạp: `nhan` = ngày nhận tệp, `xong` = ngày ghi số."""
        self.chay(lambda c: c.execute("INSERT INTO lonap (id, nguon, trangthai, tao_luc, xong_luc) VALUES (?, 'file', ?, ?, ?)", (ma, tt, f"{nhan}T09:00:00+07:00", f"{xong or nhan}T09:05:00+07:00")))

    def them(self, shop, ky, lo="L1", tien="MYR", shop_id=None, **so):
        """`ky` = ngày, tháng (2026-11) hoặc tuần (2026-W49). Tiền theo đơn vị nhỏ nhất, số đếm theo số lượng → mã các dòng."""
        self.nhieu([(shop, ky, so)], lo, tien, shop_id)

    def nhieu(self, ds, lo="L1", tien="MYR", shop_id=None):
        c14, c12 = [], []
        for shop, ky, so in ds:
            la_ngay = len(ky) == 10
            chung = (shop_id or shop.lower(), ky if la_ngay else None, ky[:7] if la_ngay else ky, lo)
            for f, v in so.items():
                if f in QC:
                    c12.append((maso.tao(), *chung, f, tien, v))
                elif f in TIEN:
                    c14.append((maso.tao(), *chung, f, tien, v, None))
                else:
                    c14.append((maso.tao(), *chung, f, None, None, v * 100))
        self.chay(lambda c: (
            c.executemany("INSERT INTO chiso_shop (id, shop_id, ngay, ky, lonap_id, ma_chiso, tien_ma, sotien_nguyente, giatri, nguon, nhan_du) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'file', 'du')", c14),
            c.executemany("INSERT INTO quangcao_tieu (id, shop_id, ngay, ky, lonap_id, ma_chiendich, tien_ma, sotien_nguyente, nguon, nhan_du) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'file', 'du')", c12)))

    def moi_ngay(self, shop, tu, den, bo=(), **k):
        so = {f: v for f, v in k.items() if f not in ("lo", "tien", "shop_id")}
        self.nhieu([(shop, n, so) for n in ngay(tu, den) if n not in bo], **{f: v for f, v in k.items() if f in ("lo", "tien", "shop_id")})

    def xoa(self, dk, bang="chiso_shop"):
        """Dòng rời báo cáo: thêm C20 `xoa` như phần ghi số."""
        self.chay(lambda c: [c.execute("INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_moi, con_hieuluc) VALUES (?, ?, ?, 'xoa', ?, 1)", (maso.tao(), bang, i, json.dumps({"lonap": "L1"})))
                             for (i,) in c.execute(f"SELECT id FROM {bang} WHERE {dk}").fetchall()])

    def tygia(self, thang, gia, cap="MYR/VND"):
        self.chay(lambda c: c.execute("INSERT INTO tygia_quantri (id, cap_tien, thang, tygia, nguon, da_khoa) VALUES (?, ?, ?, ?, 'nhaptay', 0)", (maso.tao(), cap, thang, int(gia * 1_000_000))))

    def cn(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        self.addCleanup(cn.close)
        return cn
