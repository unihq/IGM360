"""Bài kiểm 0.11.0 P12 – T2-05 [DL] (PD40; QĐ644 (4), (5); QĐ646 mẫu trước / sau; QĐ712 + CDA QD712-DL (PD102); CPO N-C2-3;
bản vẽ Kynang_20_SuaGiup_4, 6, 7).

Bản đề xuất là TỆP TẠM hạn 30 phút ở 01 thư mục riêng của màn 27 (`tam_luot/_dexuat_sua/`), tệp ghi `nguon_dx`, `het_han`;
hạn xét theo `het_han` trong tệp (qua khởi động lại vẫn đúng); hết hạn → 410 + câu QĐ645 (11). Thư mục này nằm trong danh sách
chừa của `loidan.don_tam_luot` (vòng 03 ngày không xóa) và có vòng dọn 30 phút riêng (không đụng thư mục đề xuất kỹ năng 03 ngày
của P21 – chỉ chừa sẵn tên `_dexuat_kynang`). Xem trước / sau bằng `<ins>` / `<del>` + nhãn ẩn; duyệt mới lưu (G13 bản mới), F04
01 dòng không có thân; sau duyệt nhắc "Tải bản đang dùng" (14). G02 / G04 không ghi gì. CSS: 0 nền đỏ, ≤ 04 màu nền, ≥ 4,5:1.
"""
import importlib
import json
import os
import re
import time
import unittest

from kiemthu.ban0110.khung_p12 import CO_NODE, H, MONG_SUA, NenP12, bo_kieu, chay_kn, doc, js_json, tep_kynang
from maychu.dulieu import ketnoi, muigio
from maychu.hethong.mohinh import kynang, loidan, quytac

SAI = bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả bản sửa."))   # thiếu kieu khi ma đã có → máy tự sửa


def dem(dl, tep, bang):
    cn = ketnoi.mo(tep, dl)
    try:
        return cn.execute(f"SELECT count(*) FROM {bang}").fetchone()[0]
    finally:
        cn.close()


def tuong_phan(a: str, b: str) -> float:
    def sang(h):
        r, g, bl = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4   # noqa: E731
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)
    x, y = sang(a), sang(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


class KiemPD40(NenP12):
    def setUp(self):
        super().setUp()
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu").encode(), self.ng, self.dl))

    def tao(self, bay=None, chu=SAI):
        kq = kynang.tao_de_xuat(chu.encode("utf-8"), self.ng, thumuc=self.dl, bay=bay)
        self.assertNotIn("loi", kq, kq)
        return kq["ma_dx"]

    def test_pd40_tep_tam_30_phut(self):
        t = time.time()
        ma = self.tao(bay=t)
        p = self.thu_muc_dx() / f"{ma}.json"
        self.assertTrue(p.is_file())
        self.assertEqual(loidan.DEXUAT_SUA, "_dexuat_sua")
        self.assertEqual(loidan.DEXUAT_KYNANG, "_dexuat_kynang")                      # P21 – chỉ chừa sẵn tên
        d = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(d["nguon_dx"], "man27")
        self.assertEqual(d["het_han"], muigio.tu_so_giay(t + 30 * 60))
        if os.name != "nt":
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(quytac.HAN_DE_XUAT, 30 * 60)

    def test_pd40_het_han_410(self):
        ma = self.tao(bay=time.time() - 31 * 60)
        c = self.khach()
        r = c.post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H)
        self.assertEqual(r.status_code, 410, r.text)
        self.assertEqual(r.json()["detail"], MONG_SUA["11"])
        self.assertFalse((self.thu_muc_dx() / f"{ma}.json").exists())                   # hết hạn → đã xóa (QĐ645 (11))
        self.assertEqual(len(self.g13("phan-tich-thu")), 1)
        ma = self.tao(bay=time.time() - 31 * 60)
        self.assertEqual(c.get(f"/api/kynang/de_xuat/{ma}", headers=H).status_code, 410)

    def test_pd40_qua_khoi_dong_lai(self):
        ma = self.tao(bay=time.time() - 10 * 60)
        importlib.reload(quytac)                                                          # mở lại module: hạn đọc lại từ tệp
        self.addCleanup(importlib.reload, quytac)
        r = self.khach().post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        # tệp sửa tay giờ hết hạn về quá khứ → 410 (máy chủ xét `het_han` trong tệp, không theo bộ nhớ)
        ma = self.tao()
        p = self.thu_muc_dx() / f"{ma}.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["het_han"] = muigio.tu_so_giay(time.time() - 1)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.khach().post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H).status_code, 410)

    def test_pd40_duyet_luu_f04_mot_dong(self):
        ma = self.tao()
        truoc = self.f04()
        g02, g04 = dem(self.dl, "Viecnen", "viecnen"), dem(self.dl, "Nhatky", "nhatky_ai")
        r = self.khach().post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual(d["chu"], "Đã tải lên Phân tích thử – bản 2. AI dùng từ lượt sau.")   # QĐ641 (18)
        self.assertEqual(d["nhac"], MONG_SUA["14"])
        self.assertEqual(d["ma"], "phan-tich-thu")
        g = self.g13("phan-tich-thu")
        self.assertEqual([x["phienban"] for x in g], [1, 2])
        self.assertIn("Mô tả bản sửa.", g[1]["mota_khinao"])
        moi = self.f04()[len(truoc):]
        self.assertEqual(moi, [("kynang", "tai_len", "phan-tich-thu@2", self.ng)])     # 01 dòng, không có thân
        self.assertFalse((self.thu_muc_dx() / f"{ma}.json").exists())
        self.assertEqual((dem(self.dl, "Viecnen", "viecnen"), dem(self.dl, "Nhatky", "nhatky_ai")), (g02, g04))   # G02 / G04: 0 dòng

    def test_pd40_bo_va_bam_hai_lan(self):
        c = self.khach()
        ma = self.tao()
        self.assertEqual(c.post(f"/api/kynang/de_xuat/{ma}/bo", headers=H).status_code, 200)
        self.assertFalse((self.thu_muc_dx() / f"{ma}.json").exists())
        self.assertEqual(c.post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H).status_code, 404)
        ma = self.tao()
        self.assertEqual(c.post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H).status_code, 200)
        self.assertEqual(c.post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H).status_code, 404)
        self.assertEqual(len(self.g13("phan-tich-thu")), 2)                                # đúng 01 bản mới
        self.assertEqual(c.post("/api/kynang/de_xuat/..%2F..%2Fx/duyet", headers=H).status_code, 404)

    def test_pd40_ban_dang_dung_doi_409(self):
        ma = self.tao()
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu", mota="Đổi ở chỗ khác.").encode(), self.ng, self.dl))
        r = self.khach().post(f"/api/kynang/de_xuat/{ma}/duyet", headers=H)
        self.assertEqual(r.status_code, 409, r.text)
        self.assertEqual(r.json()["detail"], MONG_SUA["14"])
        self.assertEqual(len(self.g13("phan-tich-thu")), 2)

    def test_pd40_don_hai_chieu(self):
        t = time.time()
        ma_cu = self.tao(bay=t - 31 * 60)
        ma_moi = self.tao(bay=t)
        kn = self.dl / "tam_luot" / loidan.DEXUAT_KYNANG
        loidan.tao_thumuc(kn)
        (kn / "dx1.json").write_text("{}", encoding="utf-8")
        cu4 = t - 4 * 86400
        # P21 T4-02 (QĐ712, PD103): vòng 03 ngày nay dọn TỪNG TỆP `_dexuat_kynang/` quá hạn – tệp mẫu đặt 01 giờ tuổi (còn hạn)
        os.utime(kn / "dx1.json", (t - 3600, t - 3600))
        os.utime(kn, (cu4, cu4))
        # vòng 30 phút: chỉ xóa đề xuất màn 27 đã hết hạn; không đụng thư mục đề xuất kỹ năng 03 ngày
        self.assertEqual(quytac.don_de_xuat(self.dl, bay=t), 1)
        self.assertFalse((self.thu_muc_dx() / f"{ma_cu}.json").exists())
        self.assertTrue((self.thu_muc_dx() / f"{ma_moi}.json").exists())
        self.assertTrue((kn / "dx1.json").exists())
        # vòng 03 ngày: thư mục đề xuất màn 27 (giờ sửa thư mục cũ 04 ngày) và thư mục 03 ngày (P21) không bị xóa
        os.utime(self.thu_muc_dx(), (cu4, cu4))
        luot = loidan.tao_thumuc(self.dl / "tam_luot" / "LUOTCU01")
        os.utime(luot, (cu4, cu4))
        loidan.don_tam_luot(self.dl, bay=t)
        self.assertTrue((self.thu_muc_dx() / f"{ma_moi}.json").exists())
        self.assertTrue((kn / "dx1.json").exists())
        self.assertFalse(luot.exists())                                                    # thư mục lượt cũ vẫn dọn như cũ
        # tệp hỏng / tệp tạm sót trong thư mục màn 27 cũ hơn 30 phút cũng được dọn
        (self.thu_muc_dx() / "hong.json").write_text("{", encoding="utf-8")
        os.utime(self.thu_muc_dx() / "hong.json", (t - 3600, t - 3600))
        quytac.don_de_xuat(self.dl, bay=t)
        self.assertFalse((self.thu_muc_dx() / "hong.json").exists())

    def test_pd40_css_mau_qd646(self):
        html = doc("index.html")
        i = html.index("/* 0.11.0 P12")
        css = html[i:html.index("\n/* ", i + 10)]
        luat = dict((s.strip(), b) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))
        ins = next(b for s, b in luat.items() if s.endswith(".so-truoc-sau ins"))
        dele = next(b for s, b in luat.items() if s.endswith(".so-truoc-sau del"))
        self.assertIn("text-decoration-line:underline", ins.replace(" ", ""))
        self.assertIn("text-decoration-thickness:2px", ins.replace(" ", ""))
        self.assertIn("text-decoration-color:var(--dat)", ins.replace(" ", ""))
        self.assertIn("color:var(--chu)", ins.replace(" ", ""))
        self.assertIn("text-decoration-line:line-through", dele.replace(" ", ""))
        self.assertIn("color:var(--phu)", dele.replace(" ", ""))
        an = next(b for s, b in luat.items() if s.strip() == ".chu-an")
        for k in ("position:absolute", "width:1px", "height:1px", "overflow:hidden"):
            self.assertIn(k, an.replace(" ", ""))
        nen = set(re.findall(r"background(?:-color)?\s*:\s*([^;}]+)", css))
        self.assertTrue(nen <= {"var(--khoi)", "var(--xam)", "none", "transparent", "var(--h-chinh)"}, nen)
        self.assertFalse(re.search(r"border-left\s*:", css))                                # QĐ575
        self.assertNotRegex(css.lower(), r"#e22e28|#ff6b66|red|pink")
        # tương phản theo mã màu đang khai (Quychuan 5.21): chữ thêm --chu, gạch --dat; chữ bỏ --phu – Sáng trên #FFFFFF, Tối trên #1F2125
        for mau, nen_ in (("#258832", "#FFFFFF"), ("#646A73", "#FFFFFF"), ("#4CB860", "#1F2125"), ("#A3A8B0", "#1F2125")):
            self.assertIn(mau, html)
            self.assertGreaterEqual(tuong_phan(mau, nen_), 4.5, mau)

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd40_giaodien_truoc_sau(self):
        dx = {"ma_dx": "01KAAAAAAAAAAAAAAAAAAAAAAA", "het_han": "2026-11-30T15:52:00+07:00", "than_giu": True, "duyet_duoc": True,
              "tep": [{"so": 0, "kieu": "kynang", "ma": "phan-tich", "ten": "Phân tích dữ liệu nghiệp vụ", "moi_tao": False, "loi": [],
                       "hang": [{"truong": "kieu", "truoc": [], "sau": [["+", "kynang"]]},
                                {"truong": "mota", "truoc": [["=", "Phân tích "], ["-", "<b>cũ</b>"]],
                                 "sau": [["=", "Phân tích "], ["+", "<script>x</script>"]]}]}]}
        h = chay_kn("KN.dx = " + js_json(dx) + "; const a = knKhoiTruocSau(KN.dx);"
                    " KN.dx = null; KN.het = true; const b = veDsKynang({quytac: [], kynang: [], muc_canhbao: 8000}, null);"
                    " KN.het = false; KN.duyet = {chu: 'Đã tải lên X – bản 3. AI dùng từ lượt sau.', nhac: " + js_json(MONG_SUA["14"])
                    + ", ma: 'phan-tich'}; const c = veDsKynang({quytac: [], kynang: [], muc_canhbao: 8000}, null);"
                    " console.log(JSON.stringify({a, b, c}));")
        a = h["a"]
        self.assertIn("so-truoc-sau", a)
        self.assertEqual(a.count("<ins>"), 2)
        self.assertEqual(a.count("<del>"), 1)
        self.assertEqual(a.count('<span class="chu-an">đã thêm </span>'), 2)                # nhãn ẩn (PD40, WCAG 1.4.1)
        self.assertEqual(a.count('<span class="chu-an">đã bỏ </span>'), 1)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", a)                                  # chữ thoát TRƯỚC khi bọc <ins>
        self.assertNotIn("<script>", a)
        self.assertNotIn("<b>cũ</b>", a)
        self.assertIn("&lt;b&gt;cũ&lt;/b&gt;", a)
        for k in ("12", "12b", "12c", "12d", "13", "13b"):
            self.assertIn(MONG_SUA[k], a)
        self.assertIn(MONG_SUA["12e"].replace("{giờ}", "15:52"), a)
        self.assertIn('class="kn-ts-nhan"', a)                                             # điện thoại: nhãn Trước / Sau trong ô
        self.assertIn("data-kn-duyet", a)
        self.assertIn("data-kn-bo", a)
        self.assertIn(MONG_SUA["11"], h["b"])                                              # Kynang_20_6
        self.assertIn("data-kn-tai", h["b"])
        self.assertNotIn("data-kn-duyet", h["b"])
        self.assertIn(MONG_SUA["14"], h["c"])                                              # Kynang_20_7
        self.assertIn('data-kn-tepma="phan-tich"', h["c"])
        self.assertIn("Tải bản đang dùng", h["c"])
        # còn lỗi khuôn → nút Duyệt tắt
        dx["duyet_duoc"] = False
        dx["tep"][0]["loi"] = [{"dong": 5, "ma_loi": "mota_dai", "chu": "Dòng 5 · Mô tả (mota) dài 176 ký tự, tối đa 150",
                                "cach_sua": "x", "sua": "ai"}]
        a = chay_kn("console.log(JSON.stringify(knKhoiTruocSau(" + js_json(dx) + ")));")
        self.assertRegex(a, r"data-kn-duyet[^>]*disabled")
        self.assertIn("data-kn-ai", a)

    def test_pd40_chu_11_15_trong_giaodien(self):
        js = doc("app.js")
        i = js.index("const CHU_SUA = {")
        khoi = js[i:js.index("};", i)]
        for k in ("09", "10", "10b", "11", "12", "12b", "12c", "12d", "12e", "13", "13b", "14", "15", "15b", "15c"):
            with self.subTest(k):
                self.assertIn(f"'d{k}': " + json.dumps(MONG_SUA[k], ensure_ascii=False), khoi)


if __name__ == "__main__":
    unittest.main()
