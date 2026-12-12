"""Bài kiểm 0.11.0 P15 cụm ⑥a [DL] – T6-01, T6-02 (QĐ439; PD51, PD52; A19–A22; F09; CDA phiếu 23 mục 19.2 N-C6-1…N-C6-5;
CPO CUM6-SOAT-TL: HC-04 TẠM – cuộc ở mục Đã xóa → `/s/` 404, không tự thu hồi, Lưu trữ vẫn xem; CPO C6-QR: mã QR TẠM BỎ – HC-05).

- T6-01 (`test_pd51_chiase`): tạo 02 lần cùng cuộc → cùng mã, mốc dời tới tin cuối; 01 cuộc 01 link (cả khi gọi song song –
  N-C6-2); thu hồi → 404, tạo lại → mã mới; đổi tên + địa chỉ tự đặt chuẩn hóa kiểu slug 3–64 (dưới 03 ký tự → 400; trùng mã /
  địa chỉ của link KHÁC đang sống → 409; tra không phân biệt hoa thường; đổi địa chỉ trả lại địa chỉ cũ – N-C6-3 đính chính CDA
  phiếu 23 mục 21; QĐ733: địa chỉ + mã của link ĐÃ THU HỒI giữ chỗ → 409); cuộc người khác / `daxoa` → 404; 401 chưa đăng nhập; POST thiếu đầu báo → 403.
- T6-02 (`test_pd52_trang_cong_khai`): `/s/{mã}` ngoài `/api`, miễn đăng nhập; CSP `sandbox` riêng không bị lớp chung đè
  (N-C6-1), `noindex`, 0 `<script`, 0 tin hệ thống / thẻ / bước công cụ / khối ẩn / tin lỗi, tin sau mốc không có (so số giây +
  rowid – N-C6-5); máy tìm kiếm / máy AI → 403; thu hồi → 404; chế độ an toàn chặn (503); đếm 02 lần / 30 phút = 01, 0 IP gốc,
  `luotxem_json` 05 khóa `{tong, khach, cuoi, ngay, gan_day}`, `gan_day` có trần (N-C6-4 đính chính); "7 ngày" ở A20; AGENTS.md
  mục 3 có `/s/{mã}` (F09); `/s/` + 404 + 403 `Cache-Control: no-store` (CPO C6-DINHCHINH).
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import re
import threading
from contextlib import closing
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p14_maychu import NenP14
from kiemthu.ban0110.test_pd106_luu_kynang import H
from maychu.dulieu import ketnoi, maso
from maychu.hethong import antoan
from maychu.hethong.mohinh import chiase, trochuyen

GOC = Path(__file__).resolve().parents[2]
UA = {"user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edge/131.0"}


class NenP15(NenP14):
    def cong(self):
        """Người lạ mở trang công khai (không cookie phiên; giữ nguyên phiên giả của `khach()` cho đường /api)."""
        from fastapi.testclient import TestClient
        from maychu import khoidong
        return TestClient(khoidong.app)

    def post(self, c, duong, body=None, ma=200):
        r = c.post("/api" + duong, json=body or {}, headers=H)
        self.assertEqual(r.status_code, ma, (duong, r.text))
        return r.json()

    def h18(self, ma, *cot):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            r = cn.execute(f"SELECT {', '.join(cot)} FROM chiase_lienket WHERE ma_lienket = ?", (ma,)).fetchone()
        finally:
            cn.close()
        return r if r is None or len(cot) > 1 else r[0]

    def so_dong(self, ht) -> tuple[int, int]:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT COUNT(*), SUM(thuhoi_luc IS NULL) FROM chiase_lienket WHERE hoithoai_id = ?", (ht,)).fetchone()
        finally:
            cn.close()


class KiemT601(NenP15):
    def test_pd51_chiase(self):
        c, ht = self.khach(), self.cuoc("Tỷ giá MYR")
        self.tin(ht, "Hỏi 1")
        t2 = self.tin(ht, "Đáp 1", vai="ai")
        a = self.post(c, f"/trochuyen/{ht}/chiase")
        ma = a["ma_lienket"]
        self.assertEqual((len(ma), a["duongdan"], a["moc_tin_id"]), (24, "/s/" + ma, t2))   # token_urlsafe(18) = 24 ký tự
        t3 = self.tin(ht, "Hỏi 2")
        b = self.post(c, f"/trochuyen/{ht}/chiase")                                            # tạo lần 02: giữ mã, dời mốc
        self.assertEqual((b["ma_lienket"], b["moc_tin_id"]), (ma, t3))
        self.assertEqual(self.so_dong(ht), (1, 1))
        ds = c.get("/api/chiase").json()["ds"]
        self.assertEqual([(x["ma_lienket"], x["nhan"], x["duongdan"], x["luotxem"]) for x in ds], [(ma, "Tỷ giá MYR", "/s/" + ma, 0)])
        # đổi tên + địa chỉ tự đặt (A22)
        d = self.post(c, f"/chiase/{ma}/doi", {"nhan": "  Tỷ   giá  tuần ", "duongdan": " Tỷ giá_MYR! "})
        self.assertEqual((d["nhan"], d["duongdan"]), ("Tỷ giá tuần", "/s/ty-gia-myr"))           # bỏ dấu, chữ thường, ký tự khác → "-"
        for sai in ("ab", "!!", "đ", " -- "):                                                    # dưới 03 ký tự sau chuẩn hóa → 400
            self.post(c, f"/chiase/{ma}/doi", {"duongdan": sai}, 400)
        self.post(c, f"/chiase/{ma}/doi", {"nhan": "a" * 121}, 400)
        self.assertEqual(self.h18(ma, "duongdan_tuchon"), "ty-gia-myr")                       # lỗi không đổi gì
        self.assertEqual(self.post(c, f"/chiase/{ma}/doi", {"duongdan": "a" * 70})["duongdan"], "/s/" + "a" * 64)   # cắt 64
        self.post(c, f"/chiase/{ma}/doi", {"duongdan": "ty-gia-myr"})
        ht2 = self.cuoc("Cuộc 2")
        self.tin(ht2, "Hỏi")
        ma2 = self.post(c, f"/trochuyen/{ht2}/chiase")["ma_lienket"]
        self.post(c, f"/chiase/{ma2}/doi", {"duongdan": "TY GIA MYR"}, 409)                     # trùng địa chỉ link khác đang sống
        k = self.cong()
        for duong in ("/s/ty-gia-myr", "/s/TY-GIA-MYR", "/s/" + ma):                             # mã vẫn mở; địa chỉ không phân biệt hoa thường
            self.assertEqual(k.get(duong, headers=UA).status_code, 200, duong)
        self.post(c, f"/chiase/{ma}/doi", {"duongdan": "ty-gia-moi"})                           # đổi X → Y: X giữ chỗ cho chính link (QĐ734)
        self.assertEqual(k.get("/s/ty-gia-myr", headers=UA).status_code, 404)
        self.post(c, f"/chiase/{ma2}/doi", {"duongdan": "ty-gia-myr"}, 409)                     # QĐ734: link khác không lấy được X
        # thu hồi (A21): mọi đường đọc → 404, dòng còn
        self.assertTrue(self.post(c, f"/chiase/{ma}/thuhoi")["thuhoi_luc"])
        for duong in ("/s/" + ma, "/s/ty-gia-moi"):
            self.assertEqual(k.get(duong, headers=UA).status_code, 404, duong)
        self.post(c, f"/chiase/{ma}/thuhoi", None, 404)
        self.post(c, f"/chiase/{ma}/doi", {"nhan": "x"}, 404)
        self.assertEqual([x["ma_lienket"] for x in c.get("/api/chiase").json()["ds"]], [ma2])
        moi = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]                            # N-C6-2: tạo lại → mã mới
        self.assertNotEqual(moi, ma)
        self.assertEqual(self.so_dong(ht), (4, 1))                                                # 02 link + 02 dòng giữ chỗ (a×64, ty-gia-myr – QĐ734)
        # QĐ733 (anh "Chọn B" 01/12 08:29; đính chính N-C6-3): địa chỉ + mã của link ĐÃ THU HỒI giữ chỗ → 409, câu TẠM
        r = c.post(f"/api/chiase/{moi}/doi", json={"duongdan": "ty-gia-moi"}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, "Địa chỉ này đã có link khác dùng. Chọn địa chỉ khác."))   # chữ đổi theo gom chữ 0.11.0 (P15-07 cột A)
        with closing(ketnoi.mo("Bot", self.dl)) as cn:                                       # mã link đã thu hồi đúng dạng địa chỉ
            cn.execute("UPDATE chiase_lienket SET ma_lienket = 'ma-cu-thu-hoi-0123456789' WHERE ma_lienket = ?", (ma,))
            cn.commit()
        self.post(c, f"/chiase/{moi}/doi", {"duongdan": "MA CU THU HOI 0123456789"}, 409)
        self.assertIsNone(self.h18(moi, "duongdan_tuchon"))                                    # lỗi không đổi gì
        self.assertEqual(k.get("/s/ty-gia-moi", headers=UA).status_code, 404)                  # địa chỉ giữ chỗ vẫn không mở
        self.assertEqual(self.post(c, f"/chiase/{moi}/doi", {"duongdan": "ty-gia-moi-2"})["duongdan"], "/s/ty-gia-moi-2")
        self.assertEqual(k.get("/s/ty-gia-moi-2", headers=UA).status_code, 200)
        # người khác / daxoa → 404
        khac = maso.tao()
        ht_khac = self.cuoc("Lạ", ng=khac)
        self.tin(ht_khac, "Hỏi")
        self.post(c, f"/trochuyen/{ht_khac}/chiase", None, 404)
        ma_khac = chiase.tao(ht_khac, khac, self.dl)["ma_lienket"]
        self.post(c, f"/chiase/{ma_khac}/thuhoi", None, 404)
        self.post(c, f"/chiase/{ma_khac}/doi", {"nhan": "x"}, 404)
        self.assertNotIn(ma_khac, [x["ma_lienket"] for x in c.get("/api/chiase").json()["ds"]])
        self.dat(ht2, trangthai="daxoa")
        self.post(c, f"/trochuyen/{ht2}/chiase", None, 404)
        self.post(c, f"/trochuyen/{maso.tao()}/chiase", None, 404)
        # 401 chưa đăng nhập; POST thiếu `x-igm360` → 403
        k = self.khach(dang_nhap=False)
        for duong in (f"/api/trochuyen/{ht}/chiase", f"/api/chiase/{moi}/thuhoi", f"/api/chiase/{moi}/doi"):
            self.assertEqual(k.post(duong, json={}, headers=H).status_code, 401, duong)
        self.assertEqual(k.get("/api/chiase").status_code, 401)
        r = k.post(f"/api/trochuyen/{ht}/chiase", json={})
        self.assertEqual((r.status_code, r.json()["detail"]), (403, "Thiếu dấu của trang IGM360"))

    def test_qd733_giu_cho_toi_khi_xoa_han(self):   # CDA phiếu 23 mục 28: giải phóng chỉ khi cuộc gốc xóa hẳn (xoa_han xóa H18)
        c, k = self.khach(), self.cong()
        hta, htb = self.cuoc("Cuộc A"), self.cuoc("Cuộc B")
        for ht in (hta, htb):
            self.tin(ht, "Hỏi")
        ma_a, ma_b = (self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"] for ht in (hta, htb))
        self.post(c, f"/chiase/{ma_a}/doi", {"duongdan": "dia-chi-x"})
        self.post(c, f"/chiase/{ma_a}/thuhoi")
        self.post(c, f"/chiase/{ma_b}/doi", {"duongdan": "dia-chi-x"}, 409)                     # link khác đặt lại x
        ma_a2 = self.post(c, f"/trochuyen/{hta}/chiase")["ma_lienket"]
        self.post(c, f"/chiase/{ma_a2}/doi", {"duongdan": "dia-chi-x"}, 409)                    # link mới CÙNG cuộc cũng không lấy lại
        for duong in ("/s/dia-chi-x", "/s/" + ma_a):
            self.assertEqual(k.get(duong, headers=UA).status_code, 404, duong)
        self.post(c, f"/chiase/{ma_a2}/thuhoi")
        self.dat(hta, trangthai="daxoa")
        trochuyen.xoa_han(hta, self.dl)                                                          # xóa hẳn cuộc A → H18 của A mất
        self.assertEqual(self.post(c, f"/chiase/{ma_b}/doi", {"duongdan": "dia-chi-x"})["duongdan"], "/s/dia-chi-x")
        self.assertEqual(k.get("/s/dia-chi-x", headers=UA).status_code, 200)

    def test_n_c6_2_song_song(self):   # hoithoai_id không UNIQUE → tạo trong BEGIN IMMEDIATE: 08 lần gọi cùng lúc → 01 dòng
        ht = self.cuoc("Song song")
        self.tin(ht, "Hỏi")
        ra, loi = [], []

        def lam():
            try:
                ra.append(chiase.tao(ht, self.ng, self.dl)["ma_lienket"])
            except Exception as e:   # noqa: BLE001 – ghi để bài báo rõ
                loi.append(repr(e))
        ds = [threading.Thread(target=lam) for _ in range(8)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(30)
        self.assertEqual(loi, [])
        self.assertEqual(len(set(ra)), 1)
        self.assertEqual(self.so_dong(ht), (1, 1))

    def test_hc04_daxoa_luutru(self):   # CPO CUM6-SOAT-TL (HC-04 TẠM): 01 chỗ đổi được – chiase.TRANGTHAI_XEM
        ht = self.cuoc("Đã xóa thì sao")
        self.tin(ht, "Hỏi")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        k = self.cong()
        self.dat(ht, trangthai="luutru")
        self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 200)
        self.dat(ht, trangthai="daxoa")
        self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 404)
        self.assertIsNone(self.h18(ma, "thuhoi_luc"))                                            # không tự thu hồi
        self.dat(ht, trangthai="dung")
        self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 200)                       # lấy lại → xem lại được
        self.assertEqual(chiase.TRANGTHAI_XEM, ("dung", "luutru"))


class KiemT602(NenP15):
    def du_cuoc(self):
        ht = self.cuoc("Tỷ giá MYR tuần này")
        self.tin(ht, "Hỏi **đậm** <b>x</b> & <script>alert(1)</script>")
        self.tin(ht, "Trả lời<!--IGM360_XUNGHO {\"goi\": \"anh\", \"xung\": \"em\"}-->\n\n- mục 1\n- mục 2\n\n"
                     "[trang](https://vi.example/wiki/A) [xấu](javascript:alert(1)) ![ảnh](https://ngoai.example/p.png)\n\n"
                     "| Sàn | Lãi |\n|---|---|\n| TikTok | 12 |\n\n```\nmã <x>\n```", vai="ai",
                 phu={"buoc": [{"ten": "Bước công cụ kín"}]})
        self.tin(ht, "Tin hệ thống kín", vai="hethong")
        self.tin(ht, "Thẻ đề xuất kín", vai="ai", phu={"loai": "de_xuat_kynang"})
        self.tin(ht, "Tin lỗi kín", vai="ai", trangthai="loi")
        moc = self.tin(ht, "Câu cuối trước mốc")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        self.tin(ht, "Tin sau mốc kín")
        return ht, ma, moc

    def test_pd52_trang_cong_khai(self):
        ht, ma, _ = self.du_cuoc()
        k = self.cong()
        r = k.get("/s/" + ma, headers=UA)
        self.assertEqual(r.status_code, 200)
        h, b = r.headers, r.text
        self.assertTrue(h["content-type"].startswith("text/html"))
        csp = h["content-security-policy"]
        for m in ("sandbox", "default-src 'none'", "frame-ancestors 'none'"):                     # N-C6-1: CSP riêng không bị đè
            self.assertIn(m, csp)
        self.assertNotIn("script-src 'self'", csp)
        self.assertIn("noindex", h["x-robots-tag"])
        self.assertEqual((h["x-content-type-options"], h["referrer-policy"], h["x-frame-options"]), ("nosniff", "no-referrer", "DENY"))
        self.assertIn("no-store", h["cache-control"])
        self.assertIn('<meta name="robots" content="noindex', b)
        self.assertIsNone(re.search(r"<script", b, re.I))
        self.assertNotIn("<img", b)                                                               # 0 ảnh ngoài (điểm ảnh theo dõi)
        self.assertNotIn("javascript:", b)
        for kin in ("kín", "IGM360_XUNGHO", "alert(1)</script>"):
            self.assertNotIn(kin, b)
        for co in ("Hỏi <strong>đậm</strong> &lt;b&gt;x&lt;/b&gt; &amp; &lt;script&gt;", "<li>mục 1</li>", "<li>mục 2</li>",
                   'href="https://vi.example/wiki/A"', "<td>TikTok</td>", "mã &lt;x&gt;", "Câu cuối trước mốc",
                   "Tỷ giá MYR tuần này", "Cuộc trò chuyện được chia sẻ", "chỉ đọc", "Các tin tới lúc chia sẻ: "):
            self.assertIn(co, b)
        # máy tìm kiếm / máy AI → 403; lạ / thu hồi → 404 (chữ TẠM P15-14), CSP sandbox cả trang lỗi
        for ua in ("Mozilla/5.0 (compatible; Googlebot/2.1)", "Mozilla/5.0 AppleWebKit (compatible; GPTBot/1.2)", "ClaudeBot/1.0",
                   "CCBot/2.0", "Mozilla/5.0 (compatible; bingbot/2.0)"):
            r = k.get("/s/" + ma, headers={"user-agent": ua})
            self.assertEqual(r.status_code, 403, ua)
            self.assertIn("noindex", r.headers["x-robots-tag"])
        r = k.get("/s/khong-co-link-nay", headers=UA)
        self.assertEqual(r.status_code, 404)
        self.assertIn("Link không tồn tại", r.text)
        self.assertIn("sandbox", r.headers["content-security-policy"])
        self.assertIsNone(re.search(r"<script", r.text, re.I))
        # chế độ an toàn: `/s/` không nằm trong đường mở → 503 (N-C6-5)
        with mock.patch.dict(antoan.CHE_DO, {"an_toan": True}):
            self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 503)
        self.assertNotIn("/s", antoan.DUONG_MO)
        chiase.thuhoi(ma, self.ng, self.dl)
        self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 404)

    def test_n_c6_5_moc_so_giay(self):   # mốc so bằng số giây + rowid: tin cùng giây viết múi khác vẫn đúng phía mốc
        ht = self.cuoc("Mốc")
        self.tin(ht, "Trước mốc múi khác", luc="2026-12-01T03:00:00+00:00")                          # = 10:00 +07:00
        moc = self.tin(ht, "Mốc", luc="2026-12-01T10:00:00+07:00")
        self.tin(ht, "Sau mốc cùng giây kín", luc="2026-12-01T03:00:00+00:00")                      # cùng giây, rowid lớn hơn
        self.tin(ht, "Sau mốc 01 giây kín", luc="2026-12-01T10:00:01+07:00")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE chiase_lienket SET moc_tin_id = ? WHERE ma_lienket = ?", (moc, ma))
        finally:
            cn.close()
        b = self.cong().get("/s/" + ma, headers=UA).text
        self.assertIn("Trước mốc múi khác", b)
        self.assertNotIn("kín", b)

    def test_pd52_dem_luot_xem(self):   # N-C6-4: HMAC muối HKDF nhãn riêng, 30 phút 01 lượt, bỏ máy, 0 IP gốc, có trần
        ht, ma, _ = self.du_cuoc()
        k = self.cong()
        for _ in range(2):
            k.get("/s/" + ma, headers=UA)
        self.assertEqual(json.loads(self.h18(ma, "luotxem_json"))["tong"], 1)
        k.get("/s/" + ma, headers={"user-agent": UA["user-agent"] + " khac"})
        for ua in ("curl/8.4.0", "python-requests/2.32", "", "Mozilla/5.0 (compatible; facebookexternalhit/1.1)"):
            k.get("/s/" + ma, headers={"user-agent": ua})                                         # bỏ máy, xem trước liên kết
        thuc = chiase._bay() + 31 * 60
        with mock.patch.object(chiase, "_bay", return_value=thuc):
            k.get("/s/" + ma, headers=UA)                                                         # quá 30 phút → tính lại
        lx_tho = self.h18(ma, "luotxem_json")
        lx = json.loads(lx_tho)
        self.assertEqual(set(lx), {"tong", "khach", "cuoi", "ngay", "gan_day"})
        self.assertEqual((lx["tong"], lx["khach"], sum(lx["ngay"].values())), (3, 2, 3))              # 02 người xem, 03 lượt
        self.assertTrue(lx["cuoi"])
        self.assertTrue(all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) for x in lx["ngay"]))
        self.assertEqual([(x["luotxem"], x["khach"]) for x in chiase.danh_sach(self.ng, self.dl)], [(3, 2)])
        self.assertGreaterEqual(chiase.danh_sach(self.ng, self.dl)[0]["luotxem_7ngay"], 1)
        for tho in ("testclient", "127.0.0.1", "Edge/131", "Mozilla"):                            # 0 IP gốc, 0 chuỗi trình duyệt
            self.assertNotIn(tho, lx_tho)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{16}", x) for x in lx["gan_day"]))
        with mock.patch.object(chiase, "GAN_DAY_TOI_DA", 3):
            for i in range(6):
                k.get("/s/" + ma, headers={"user-agent": f"Mozilla/5.0 may {i}"})
        self.assertLessEqual(len(json.loads(self.h18(ma, "luotxem_json"))["gan_day"]), 3)
        # người tạo xem link của mình: không tính
        tr = json.loads(self.h18(ma, "luotxem_json"))["tong"]
        with mock.patch.object(chiase, "_la_nguoi_tao", return_value=True):
            k.get("/s/" + ma, headers={"user-agent": "Mozilla/5.0 chu"})
        self.assertEqual(json.loads(self.h18(ma, "luotxem_json"))["tong"], tr)
        # muối: HKDF từ khóa chủ, nhãn riêng (không trùng nhãn sao lưu)
        nguon = (GOC / "maychu" / "hethong" / "mohinh" / "chiase.py").read_text(encoding="utf-8")
        self.assertIn('b"igm360-chiase-luotxem-v1"', nguon)
        self.assertIn("hmac.new(", nguon)
        self.assertIn("BEGIN IMMEDIATE", nguon)

    def test_n_c6_1_f09(self):
        from maychu import khoidong
        self.assertTrue(any(m.fullmatch("/s/abc_-1") for m in khoidong.DUONG_DAU_RIENG))
        self.assertFalse(any(m.fullmatch("/s/abc/x") for m in khoidong.DUONG_DAU_RIENG))
        ag = (GOC / "maychu" / "web" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("/s/{mã}", ag)
        self.assertIn("ghi bằng GET", ag)


class KiemSoatC6a(NenP15):   # CDA SOAT-C6a-KQ (phiếu 23 mục 22)
    def test_n_c6a_1_dem_loi_khong_hong_trang(self):   # bộ đếm lỗi (khóa chủ lỗi / Bot bận) → trang vẫn 200, không đổi số
        ht = self.cuoc("Đếm lỗi")
        self.tin(ht, "Hỏi")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        truoc = self.h18(ma, "luotxem_json")
        with mock.patch.object(chiase, "_muoi", side_effect=OSError("khóa chủ lỗi")):
            r = self.cong().get("/s/" + ma, headers=UA)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Đếm lỗi", r.text)
        self.assertEqual(self.h18(ma, "luotxem_json"), truoc)

    def test_n_c6a_2_du_may_chan(self):   # đủ 04 nhóm như mã tham khảo + tiêu đề signature-agent → 403
        ht = self.cuoc("Máy chặn")
        self.tin(ht, "Hỏi")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        k = self.cong()
        for ua in ("Mozilla/5.0 (compatible; NovaAct)", "img2dataset/1.0", "PhindBot/1.0",                    # máy AI / bộ dữ liệu
                   "Mozilla/5.0 (compatible; Google-InspectionTool/1.0)", "BingPreview/1.0", "msnbot/2.1", "archive.org_bot",
                   "Mozilla/5.0 (compatible; BLEXBot/1.0)", "Screaming Frog SEO Spider/19",                    # công cụ SEO
                   "Mozilla/5.0 zgrab/0.x", "CensysInspect/1.1", "Shodan/1.0"):                                # máy quét
            self.assertEqual(k.get("/s/" + ma, headers={"user-agent": ua}).status_code, 403, ua)
        r = k.get("/s/" + ma, headers={**UA, "signature-agent": '"https://chatgpt.com"'})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(k.get("/s/" + ma, headers=UA).status_code, 200)
        for nhom in (chiase.MAY_AI, chiase.MAY_TIM, chiase.MAY_SEO, chiase.MAY_QUET):
            self.assertTrue(nhom)


class KiemLuotAC6a(NenP15):   # QA LUOTA-C6A (30fafc7) KT-0110-C6A-01, -02; CPO LUOTA-C6A-SUA
    def test_kt_c6a_01_trong_la_xoa(self):   # tên trống = theo tên cuộc; địa chỉ trống = chỉ còn mã (đúng mô tả hàm + mã tham khảo)
        ht = self.cuoc("Tên cuộc gốc")
        self.tin(ht, "Hỏi")
        c = self.khach()
        ma = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
        self.post(c, f"/chiase/{ma}/doi", {"nhan": "Tên riêng", "duongdan": "dia-chi-rieng"})
        d = self.post(c, f"/chiase/{ma}/doi", {"nhan": "   ", "duongdan": ""})
        self.assertEqual((d["nhan"], d["duongdan"]), ("Tên cuộc gốc", "/s/" + ma))
        self.assertEqual(self.h18(ma, "duongdan_tuchon", "nhan"), (None, None))                    # CDA mục 24 NÊN: lưu TRỐNG, không chép tên cuộc
        self.assertEqual(self.cong().get("/s/dia-chi-rieng", headers=UA).status_code, 404)        # địa chỉ cũ trả lại
        self.assertEqual(self.post(c, f"/chiase/{ma}/doi", {})["duongdan"], "/s/" + ma)               # không gửi gì = không đổi
        self.post(c, f"/trochuyen/{ht}/ten", {"tieude": "Tên cuộc mới"})                               # đổi tên cuộc sau khi xóa tên link
        self.assertEqual([x["nhan"] for x in c.get("/api/chiase").json()["ds"]], ["Tên cuộc mới"])      # → link hiện tên mới (như mã tham khảo)
        self.assertIn("<h1>Tên cuộc mới</h1>", self.cong().get("/s/" + ma, headers=UA).text)

    def test_kt_c6a_02_ve_tuyen_tinh(self):   # trang công khai: 60.000 ký tự mẫu xấu < 0,5 giây (không tăng theo bình phương)
        import time as _t
        for mau in ("_a ", "[a](", "**a ", "*a ", "![a](", "~~a ", "`a ", "|a\n" + "-" * 60000 + "x", "|a\n" + "|-" * 30000 + "x"):
            chu = mau * (60000 // len(mau)) if len(mau) < 10 else mau   # 02 mẫu cuối: dòng kẻ bảng dài (CDA mục 24 N-C6b-1)
            bd = _t.perf_counter()
            chiase.md_html(chu)
            self.assertLess(_t.perf_counter() - bd, 0.5, mau)
        self.assertIn("<strong>đậm</strong>", chiase.md_html("**đậm**"))                            # vẫn vẽ đúng mẫu thường
        self.assertIn('href="https://vi.example/a_b"', chiase.md_html("[x](https://vi.example/a_b)"))
        self.assertIn("<em>nghiêng</em>", chiase.md_html("_nghiêng_ và *x*"))


class KiemSuaC6b(NenP15):
    """QA LUOTA-C6B (CPO SUA-C6B): KT-0110-C6A-03 trích dẫn lồng sâu + đầu báo mọi phản hồi /s/; KT-0110-C6B-01 tên trống giữ NULL."""

    def test_kt_c6a_03_trich_sau(self):   # 1.000 và 10.000 tầng ">" → 200, < 1 giây, lồng tối đa TRICH_TOI_DA tầng
        import time
        from fastapi.testclient import TestClient
        from maychu import khoidong
        for sau in (1000, 10000):
            ht = self.cuoc(f"Trích {sau}")
            self.tin(ht, "Hỏi")
            self.tin(ht, ">" * sau + " a", vai="ai")
            ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
            t = time.perf_counter()
            r = TestClient(khoidong.app, raise_server_exceptions=False).get("/s/" + ma, headers=UA)
            self.assertLess(time.perf_counter() - t, 1.0, sau)
            self.assertEqual(r.status_code, 200, sau)
            self.assertEqual(r.text.count("<blockquote>"), chiase.TRICH_TOI_DA, sau)
            self.assertIn("<p>a</p></blockquote>", r.text)

    def test_kt_c6a_03_loi_du_dau_bao(self):   # dựng trang lỗi → 500 vẫn đủ no-store / CSP sandbox / noindex
        from fastapi.testclient import TestClient
        from maychu import khoidong
        ht = self.cuoc("Lỗi dựng")
        self.tin(ht, "Hỏi")
        ma = chiase.tao(ht, self.ng, self.dl)["ma_lienket"]
        k = TestClient(khoidong.app, raise_server_exceptions=False)
        for ham in ("trang", "tim_cong_khai"):
            with mock.patch.object(chiase, ham, side_effect=RuntimeError("hỏng")), self.assertLogs("maychu.khoidong", "ERROR"):
                r = k.get("/s/" + ma, headers=UA)
            self.assertEqual(r.status_code, 500, ham)
            self.assertEqual((r.headers.get("cache-control"), r.headers.get("content-security-policy"), r.headers.get("x-robots-tag")),
                             ("no-store", chiase.CSP, chiase.ROBOTS), ham)

    def test_kt_c6b_01_chi_sua_dia_chi_giu_ten_theo_cuoc(self):   # chỉ gửi địa chỉ → nhan vẫn NULL → đổi tên cuộc, link hiện tên mới
        c, ht = self.khach(), self.cuoc("Tên cũ")
        self.tin(ht, "Hỏi")
        ma = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
        self.post(c, f"/chiase/{ma}/doi", {"duongdan": "dia-chi-y"})
        self.assertIsNone(self.h18(ma, "nhan"))
        self.dat(ht, tieude="Tên mới")
        self.assertEqual([x["nhan"] for x in c.get("/api/chiase").json()["ds"]], ["Tên mới"])


class KiemQD734(NenP15):
    """QĐ734 (anh "Chọn B" HC-12): link đang dùng đổi địa chỉ X → Y thì X giữ chỗ cho chính link đó. CDA phiếu 23 mục 29 cách A:
    dòng H18 giữ chỗ (`ma_lienket` = "~" + id link + "~" + X, `thuhoi_luc` = lúc đổi, 0 bảng 0 cột); chỉ trả lại khi xóa hẳn cuộc."""

    def giu(self, ht):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT ma_lienket, duongdan_tuchon, thuhoi_luc IS NOT NULL, nhan, moc_tin_id, luotxem_json FROM chiase_lienket"
                              " WHERE hoithoai_id = ? AND ma_lienket LIKE '~%' ORDER BY duongdan_tuchon", (ht,)).fetchall()
        finally:
            cn.close()

    def test_qd734_giu_cho(self):
        c, k = self.khach(), self.cong()
        ht, ht2 = self.cuoc("Link L"), self.cuoc("Link M")
        for x in (ht, ht2):
            self.tin(x, "Hỏi")
        ml, mm = (self.post(c, f"/trochuyen/{x}/chiase")["ma_lienket"] for x in (ht, ht2))
        il = self.h18(ml, "id")
        self.post(c, f"/chiase/{ml}/doi", {"duongdan": "dia-chi-x"})
        self.post(c, f"/chiase/{ml}/doi", {"duongdan": "dia-chi-x"})                             # đặt lại đúng địa chỉ đang dùng: 0 dòng giữ chỗ
        self.assertEqual(self.giu(ht), [])
        self.post(c, f"/chiase/{ml}/doi", {"duongdan": "dia-chi-y"})                             # (1) X → Y
        self.assertEqual(self.giu(ht), [(f"~{il}~dia-chi-x", "dia-chi-x", 1, None, None, None)])
        self.assertEqual((k.get("/s/dia-chi-x", headers=UA).status_code, k.get("/s/dia-chi-y", headers=UA).status_code), (404, 200))
        r = c.post(f"/api/chiase/{mm}/doi", json={"duongdan": "dia-chi-x"}, headers=H)           # link khác đặt X → 409
        self.assertEqual((r.status_code, r.json()["detail"]), (409, chiase.CHU["trung"]))
        cn = ketnoi.mo("Bot", self.dl)
        try:
            self.assertTrue(chiase._ma_trung(cn, "dia-chi-x"))                                   # mã mới không bao giờ trùng X
        finally:
            cn.close()
        self.assertEqual(self.post(c, f"/chiase/{ml}/doi", {"duongdan": "dia-chi-x"})["duongdan"], "/s/dia-chi-x")   # (2) L về X
        self.assertEqual(self.giu(ht), [(f"~{il}~dia-chi-y", "dia-chi-y", 1, None, None, None)])                    # X hết giữ chỗ, Y giữ chỗ
        self.assertEqual((k.get("/s/dia-chi-x", headers=UA).status_code, k.get("/s/dia-chi-y", headers=UA).status_code), (200, 404))
        self.assertEqual(self.post(c, f"/chiase/{ml}/doi", {"duongdan": ""})["duongdan"], "/s/" + ml)                # (3) bỏ địa chỉ
        self.assertEqual([x[1] for x in self.giu(ht)], ["dia-chi-x", "dia-chi-y"])
        for dc in ("dia-chi-x", "dia-chi-y"):
            self.post(c, f"/chiase/{mm}/doi", {"duongdan": dc}, 409)
        self.assertEqual({x["ma_lienket"] for x in c.get("/api/chiase").json()["ds"]}, {ml, mm})                   # A20: không hiện dòng giữ chỗ
        self.post(c, f"/chiase/~{il}~dia-chi-x/doi", {"nhan": "x"}, 404)                                           # dòng giữ chỗ không sửa / thu hồi được
        self.post(c, f"/chiase/~{il}~dia-chi-x/thuhoi", None, 404)
        self.post(c, f"/chiase/{ml}/thuhoi")                                                                      # (4) thu hồi: vẫn giữ chỗ
        self.assertEqual(len(self.giu(ht)), 2)
        self.post(c, f"/chiase/{mm}/doi", {"duongdan": "dia-chi-y"}, 409)
        ml2 = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]                                                # link mới CÙNG cuộc cũng không lấy lại
        self.post(c, f"/chiase/{ml2}/doi", {"duongdan": "dia-chi-y"}, 409)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            self.assertEqual(cn.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            cn.close()
        self.post(c, f"/chiase/{ml2}/thuhoi")
        self.dat(ht, trangthai="daxoa")
        trochuyen.xoa_han(ht, self.dl)                                                                              # (5) xóa hẳn → trả lại
        self.assertEqual(self.so_dong(ht), (0, None))
        self.assertEqual(self.post(c, f"/chiase/{mm}/doi", {"duongdan": "dia-chi-x"})["duongdan"], "/s/dia-chi-x")
        self.assertEqual(k.get("/s/dia-chi-x", headers=UA).status_code, 200)

    def test_qd734_ma_khong_la_dia_chi(self):   # "~" không thuộc bảng chữ token_urlsafe, không qua chuan_dia_chi → không trùng mã / địa chỉ thật
        self.assertNotIn("~", "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")
        self.assertEqual(chiase.chuan_dia_chi("~abc~dia-chi-x"), "abc-dia-chi-x")


class KiemQD732(NenP15):
    def test_qd732_trangthai_cuoc_a20(self):   # QĐ732 (anh "Chọn B" HC-07): A20 trả trạng thái cuộc để ghi nhãn; đọc H07 có sẵn, 0 cột
        c = self.khach()
        ma = {}
        for tt in ("dung", "luutru", "daxoa"):
            ht = self.cuoc(f"Cuộc {tt}")
            self.tin(ht, "Hỏi")
            ma[tt] = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
            self.dat(ht, trangthai=tt)
        ds = {x["ma_lienket"]: x["trangthai_cuoc"] for x in c.get("/api/chiase").json()["ds"]}
        self.assertEqual(ds, {ma[t]: t for t in ma})
