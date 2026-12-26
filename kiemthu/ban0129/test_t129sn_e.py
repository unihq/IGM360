"""KT-0129-S12 (QĐ1036): không khai 02 shop trùng cả tên, kênh, tiền tệ; khác 01 trong 03 thì vẫn khai được, shop trùng đã có từ trước vẫn dùng, vẫn sửa phần khác được."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0126.test_t12601_bomachung import NenBMC
from maychu.dulieu import ketnoi

WEB = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js"


class KiemShopTrung(NenBMC):
    def setUp(self):
        super().setUp()
        self.sp, self.tt = (self.post("/kenh", {"ten": t, "loai": l})["id"] for t, l in (("Shopee", "shopee"), ("TikTok Shop", "tiktokshop")))

    def them(self, ten="Shop A", kenh=None, tien="MYR"):
        than = {"ten": ten, "kenh_id": kenh or self.sp, "tien_ma": tien}
        r = self.c.post("/api/bomachung/shop", json=than, headers={"X-IGM360": "1"})
        if r.status_code == 409 and r.json()["detail"]["loi"] == "ten_gan_giong":          # QĐ874, QĐ1095: tên gần giống thì hỏi, người thêm bấm "Vẫn thêm"
            return self.post("/shop", than | {"da_hoi": [x["ma"] for x in r.json()["detail"]["ds"]]})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def sua(self, x, ma=200, kieu="loigo", pb=1, **doi):
        them = {"tu_ngay": "2030-01-01"} if kieu == "tungay" else {}
        r = self.c.post(f"/api/bomachung/shop/{x['id']}/sua", json={"kieu": kieu, "thaydoi": doi, "phienban": pb} | them, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, ma, r.text)
        return r.json()

    def chan(self, r, ten="Shop A"):
        self.assertEqual(r, {"loi": "shop_trung", "ten": ten})

    def dem(self):
        return self.sql("SELECT count(*) FROM shop")[0][0]

    def test_them_trung_ca_ba_thi_khong_luu(self):
        self.them()
        for ten in ("Shop A", "  Shop   A "):
            self.chan(self.loi("/shop", {"ten": ten, "kenh_id": self.sp, "tien_ma": "MYR"}, 409, "shop_trung"))
        self.assertEqual((self.dem(), len(self.c20("shop"))), (1, 1))

    def test_khac_mot_trong_ba_thi_luu(self):
        self.them()
        self.them(kenh=self.tt)
        self.them(tien="USD")
        self.them(ten="Shop B")
        self.them(ten="shop a")
        self.assertEqual(self.dem(), 5)

    def test_sua_thanh_trung_thi_khong_luu(self):
        self.them()
        b, c, d = self.them("Shop B"), self.them(kenh=self.tt), self.them(tien="USD")
        self.chan(self.sua(b, 409, ten="Shop A")["detail"])
        self.chan(self.sua(c, 409, "tungay", kenh_id=self.sp)["detail"])
        self.chan(self.sua(d, 409, "tungay", tien_ma="MYR")["detail"])
        self.assertEqual(self.dem(), 4)
        self.sua(b, ten="Shop C")

    def test_shop_trung_co_tu_truoc_van_sua_phan_khac(self):
        a, b = self.them(), self.them("Shop B")
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            cn.execute("UPDATE shop SET ten = 'Shop A' WHERE id = ?", (b["id"],))
            cn.commit()
        finally:
            cn.close()
        self.sua(b, ma_trensan="SP99", ten="Shop A")
        pb = self.sql("SELECT phienban FROM shop WHERE id = ?", b["id"])[0][0]
        self.sua(b, kieu="tungay", pb=pb, thitruong=self.sql("SELECT thitruong FROM shop WHERE id = ?", a["id"])[0][0] or "MY", tien_ma="MYR")

    def test_ngung_dung_van_giu_ten(self):
        a = self.them()
        self.post(f"/shop/{a['id']}/ngung")
        self.chan(self.loi("/shop", {"ten": "Shop A", "kenh_id": self.sp, "tien_ma": "MYR"}, 409, "shop_trung"))

    def test_ten_cu_da_doi_thi_khai_lai_duoc(self):
        a = self.them()
        self.sua(a, ten="Shop A cũ")
        self.them()

    @unittest.skipUnless(shutil.which("node"), "cần node")
    def test_cau_bao_dung_chu(self):
        js = WEB.read_text(encoding="utf-8")
        ham = re.search(r"^function bmcLoiChu\(e\) \{.*?(?=^async function napBmc)", js, re.S | re.M).group(0)
        loi = re.search(r"shop_trung: ('[^']*')", js).group(1)
        ma = "const CHU_BMC = {loi: {shop_trung: " + loi + "}}, BMC = {dm: 'shop'}, BMC_COT = {}; " + ham + "\nconst bmcChu = (s, o) => s.replace(/\\{(\\w+)\\}/g, (m, k) => o[k] ?? m);\nconsole.log(JSON.stringify(bmcLoiChu({ct: {loi: 'shop_trung', ten: 'Shop A'}})));"
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "a.js"
            f.write_text(ma, encoding="utf-8")
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        self.assertEqual(json.loads(r.stdout).replace("\u00a0", " "), "Đã có shop “Shop A” cùng kênh, cùng tiền tệ. Đặt tên khác.")


if __name__ == "__main__":
    unittest.main()
