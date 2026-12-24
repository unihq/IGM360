"""Bài kiểm 0.11.0 T2-07 [DL] – sửa sau lượt A cụm ② (QA KQ-LUOTA-CUM2 (2)–(5); CPO T2-07, T2-07-HOI-TL).

- (b) `tailieu/Giayphep_Benthuba.md` dòng mã gốc khớp `tailieu/Songuongoc.md` + dòng ghi nguồn trong mã: mọi commit mà `maychu/`
  ghi "Phần lấy từ mã nguồn bên thứ ba" có ở dòng giấy phép; có toàn văn MIT của mã gốc (QĐ471).
- (c) A44–A47: mã đề xuất QUÁ HẠN do người khác mở → 404 như mã không có (Q2-18e), KHÔNG xóa tệp; người tạo mở → 410 + xóa.
- (d) Màn 27: tải tệp lần sau thì gỡ khung thông báo tạm của lần trước (QĐ678 – 0 đè dòng danh sách).
- (e) Dòng (14) `ma_trung` khi trùng SAU chuẩn hóa: {ma} = mã đang dùng (không phải mã vừa gõ); trùng đúng ký tự giữ như cũ;
  mã đề xuất (08) chưa dùng sau chuẩn hóa. Khuôn chữ (14), (08) giữ nguyên.
0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm (không /dulieu).
"""
import json
import re
import time
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p7 import CO_GIT
from kiemthu.ban0110.khung_p12 import CO_NODE, H, MONG_SUA, NenP12, bo_kieu, chay_kn, tep_kynang
from kiemthu.ban0110.test_pd35_congcu_la import CAU, NenPD35, dong_cong_cu
from kiemthu.ban0110.test_pd37_phuluc import tep_pl
from maychu.hethong.mohinh import congai
from maychu.hethong.mohinh import kynang, quytac

GOC = Path(__file__).resolve().parents[2]
TEN = "JA" + "VIS"   # ghép từ mảnh: tên mã gốc chỉ được ghi trong tailieu/ (như test_p1_nguon)


GHI_NGUON = "Phần lấy từ mã nguồn bên thứ ba"


def soat_nguon(ma: dict, gp: str, so: str, doc) -> list[str]:
    """Các chỗ thiếu nguồn của mọi đoạn ghi `GHI_NGUON` trong `ma` {tệp: nội dung}. Đoạn không nêu tên là của mã gốc chính (tên đó chỉ được ghi trong tailieu/);
    nguồn khác phải nêu "tên (chủ/kho". `doc` = hàm đọc tệp toàn văn giấy phép, None khi không có tệp."""
    thieu = []
    hang_gp, hang_so = [d for d in gp.splitlines() if d.startswith("| ")], so.splitlines()
    for tep, chu in ma.items():
        for x in chu.split(GHI_NGUON)[1:]:
            ten = re.match(r":? ([\w.²-]+) \(([\w.-]+/[\w.-]+)", x)
            dau, kho = (f"| {ten[1]} ({ten[2]}) |", ten[2]) if ten else ("| " + TEN + " ", TEN)
            bao = lambda y: thieu.append(f"{tep}: {dau.strip('| ')}: {y}")
            dong = [d for d in hang_gp if d.startswith(dau)]
            if len(dong) != 1:
                bao(f"{len(dong)} dòng giấy phép")
                continue
            commit = re.findall(r"commit ([0-9a-f]{7,40})", x[:1500])[:1]
            if not commit:
                bao("đoạn không ghi commit")
                continue
            if commit[0] not in dong[0]:
                bao(f"dòng giấy phép không có commit {commit[0]}")
            hang = [d for d in hang_so if commit[0][:7] in d and kho in d]
            if not hang:
                bao(f"Sổ nguồn gốc không có commit {commit[0]}")
            goc = re.findall(r"(?<![\w/])" + re.escape(ten[1]) + r"/[\w/.-]+\.\w+", x[:1500])[:1] if ten else [t for d in hang[:1] for t in re.findall(r"`(server/[\w/.-]+\.py)`", d)]
            if ten and not goc:
                bao("đoạn không ghi tệp gốc")
            for t in goc:
                if t not in dong[0] or not any(t in d for d in hang):
                    bao(f"giấy phép, Sổ nguồn gốc không cùng tệp gốc {t}")
            tv = re.search(r"`(tailieu/[\w.-]+\.txt)`", dong[0])
            van = doc(tv[1]) if tv else None
            chu_quyen = re.search(r"Copyright \(c\) [^|]+", dong[0])
            if not van or not chu_quyen or chu_quyen[0].strip() not in van or "Permission is hereby granted" not in van:
                bao("thiếu toàn văn giấy phép có tên chủ bản quyền")
    return thieu


def ma_may_chu() -> dict:
    return {p.relative_to(GOC).as_posix(): p.read_text(encoding="utf-8") for d in ("*.py", "*.js", "*.html") for p in sorted((GOC / "maychu").rglob(d))}


class KiemB_GiayPhep(unittest.TestCase):
    def setUp(self):
        self.gp, self.so = ((GOC / f"tailieu/{t}.md").read_text(encoding="utf-8") for t in ("Giayphep_Benthuba", "Songuongoc"))

    def soat(self, them=None, gp=None, so=None):
        return soat_nguon(ma_may_chu() | (them or {}), gp or self.gp, so or self.so, lambda t: (GOC / t).read_text(encoding="utf-8") if (GOC / t).is_file() else None)

    def test_b_dong_giayphep_khop_ma_da_lay(self):
        """Mọi đoạn mã đã lấy: đúng dòng giấy phép của nguồn đó, cùng commit, cùng tệp gốc; có dòng Sổ nguồn gốc; có toàn văn giấy phép kèm tên chủ bản quyền."""
        self.assertGreater(sum(x.count(GHI_NGUON) for x in ma_may_chu().values()), 40)
        self.assertEqual(self.soat(), [])
        self.assertNotIn("Chưa lấy đoạn nào", next(d for d in self.gp.splitlines() if d.startswith("| " + TEN)))

    def test_b_thieu_nguon_phai_bao(self):
        """Mất dòng giấy phép, mất dòng sổ, đổi commit, nguồn lạ, không ghi commit: đều phải báo."""
        bo = lambda chu, dau: "\n".join(d for d in chu.splitlines() if dau not in d)
        ma = "maychu/hethong/mohinh/cachtach.py"
        goc = (GOC / ma).read_text(encoding="utf-8")
        self.assertIn("commit b01fff4", goc)
        for ten, k in (("mất dòng giấy phép", {"gp": bo(self.gp, "| instructor (")}), ("mất dòng sổ nguồn gốc", {"so": bo(self.so, "567-labs/instructor")}),
                       ("đổi commit", {"them": {ma: goc.replace("commit b01fff4", "commit b01fff5")}}),
                       ("đổi tệp gốc", {"them": {ma: goc.replace("instructor/v2/core/json.py", "instructor/v2/core/khac.py")}}),
                       ("mất toàn văn", {"gp": self.gp.replace("Giayphep_Instructor_MIT.txt", "Giayphep_Khong_Co.txt")}),
                       ("nguồn lạ có tên", {"them": {"maychu/la.py": f"# {GHI_NGUON} thuvien_la (ai_do/thuvien_la, MIT), commit abcdef1, thuvien_la/a.py"}}),
                       ("nguồn lạ không tên", {"them": {"maychu/la.py": f"# {GHI_NGUON} (commit abcdef1; MIT): server/a.py"}}),
                       ("không ghi commit", {"them": {"maychu/la.py": f"# {GHI_NGUON} (MIT): server/a.py"}})):
            with self.subTest(ten):
                self.assertTrue(self.soat(**k))

    def test_b_toan_van_mit(self):
        gp = (GOC / "tailieu/Giayphep_Benthuba.md").read_text(encoding="utf-8")
        dong = next(d for d in gp.split("\n") if d.startswith("| " + TEN))
        m = re.search(r"`(tailieu/[\w.-]+\.txt)`", dong)
        self.assertIsNotNone(m, "dòng mã gốc phải chỉ tệp toàn văn giấy phép")
        t = (GOC / m.group(1)).read_text(encoding="utf-8")
        self.assertTrue(t.startswith("MIT License"))
        self.assertIn("Copyright (c) 2026 Nguyễn Minh Quý (blogminhquy)", t)
        self.assertIn("Permission is hereby granted, free of charge", t)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', t)


class KiemC_QuaHanNguoiKhac(NenP12):
    def setUp(self):
        super().setUp()
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu").encode(), self.ng, self.dl))
        kq = kynang.tao_de_xuat(bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả bản sửa.")).encode(), self.ng,
                                thumuc=self.dl, bay=time.time() - 31 * 60)
        self.assertIn("ma_dx", kq, kq)
        self.ma = kq["ma_dx"]
        self.p = self.thu_muc_dx() / f"{self.ma}.json"
        self.assertTrue(self.p.is_file())

    def test_c_nguoi_khac_404_khong_xoa(self):
        for ham in (lambda: kynang.xem_de_xuat(self.ma, "nguoi-khac", self.dl), lambda: kynang.bo_de_xuat(self.ma, "nguoi-khac", self.dl),
                    lambda: kynang._doc_cua(self.ma, "nguoi-khac", self.dl, None)):   # A45 / A47 cùng đi qua _doc_cua
            self.assertEqual(ham(), {"khong_co": True})
            self.assertTrue(self.p.is_file())                                         # không xóa tệp của người khác
        self.assertEqual(kynang.xem_de_xuat(self.ma, self.ng, self.dl), {"qua_han": True})   # người tạo: 410 + xóa
        self.assertFalse(self.p.exists())

    def test_c_doc_de_xuat_nguoi_khac_khong_xoa(self):
        self.assertIsNone(quytac.doc_de_xuat(self.ma, self.dl, nguoi_id="nguoi-khac"))
        self.assertTrue(self.p.is_file())
        self.assertEqual(quytac.doc_de_xuat(self.ma, self.dl, nguoi_id=self.ng), {"qua_han": True})
        self.assertFalse(self.p.exists())


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemD_GoThongBaoCu(unittest.TestCase):
    def test_d_tai_lan_sau_go_thong_bao_cu(self):
        """Lần tải trước để lại khung (17) "giống bản đang dùng" (không tự tắt); lần tải sau 422 / 200 → khung cũ được gỡ."""
        for tra in ("{status: 422, du: {detail: {loi: [{dong: 3, ma_loi: 'thieu_mota', chu: 'Dòng 3 · x', cach_sua: 'y'}]}}}",
                    "{status: 200, du: {kieu: 'kynang', ma: 'phan-tich-thu', ban: 2, chu: 'Đã tải lên X – bản 2. AI dùng từ lượt sau.'}}"):
            with self.subTest(tra=tra[:20]):
                h = chay_kn("(async () => { KN.bao = {loai: 'tin', chu: 'Phân tích thử: nội dung giống bản 3 đang dùng, không tạo bản mới.'};"
                            " KN.ds = {quytac: [], kynang: [], muc_canhbao: 8000};"
                            " TRA = [" + tra + "]; await taiTepKn({name: 'b.md'});"
                            " console.log(JSON.stringify({bao: KN.bao}));"
                            " process.exit(0); })();")
                self.assertNotEqual((h["bao"] or {}).get("chu"), "Phân tích thử: nội dung giống bản 3 đang dùng, không tạo bản mới.")


class KiemE_MaTrung(unittest.TestCase):
    MC = {"kynang": {"phan-tich"}, "phuluc": {"quy-dinh-ban-2": "Quy_Dinh.Ban-2"}}
    MD = {"Quy_Dinh.Ban-2": "phuluc", "phan-tich": "kynang"}

    def dong(self, ma: str, kieu="phuluc") -> dict:
        chu = tep_pl(ma) if kieu == "phuluc" else tep_kynang(ma=ma)
        gy = quytac.goi_y_sua(chu, quytac.kiem_khuon(chu, self.MD, None, self.MC), self.MD, self.MC)
        return next(x for x in gy["loi"] if x["ma_loi"] == "ma_trung")

    def test_e_14_hien_ma_dang_dung_khi_trung_sau_chuan_hoa(self):
        for ma, dang, loai, kieu in (("QUY-DINH_BAN.2", "Quy_Dinh.Ban-2", "Phụ lục", "phuluc"),
                                     ("Phan.Tich", "phan-tich", "Kỹ năng", "phuluc"),
                                     ("quy-dinh-ban-2", "Quy_Dinh.Ban-2", "Phụ lục", "kynang")):
            with self.subTest(ma=ma):
                x = self.dong(ma, kieu)
                self.assertEqual(x["chu"], quytac.CHU_KHUON["ma_trung"].format(n=3, ma=dang, loai=loai))   # khuôn (14) giữ nguyên
                self.assertNotIn(f'"{ma}"', x["chu"]) if ma != dang else None

    def test_e_14_trung_dung_ky_tu_giu_nhu_cu(self):
        x = self.dong("phan-tich")   # phụ lục mã "phan-tich" trùng đúng ký tự mã kỹ năng (QĐ630 luật 4)
        self.assertEqual(x["chu"], quytac.CHU_KHUON["ma_trung"].format(n=3, ma="phan-tich", loai="Kỹ năng"))

    def test_e_08_ma_de_xuat_chua_dung_sau_chuan_hoa(self):
        for ma, kieu in (("QUY-DINH_BAN.2", "phuluc"), ("Phan.Tich", "phuluc"), ("quy-dinh-ban-2", "kynang")):
            with self.subTest(ma=ma):
                x = self.dong(ma, kieu)
                de = x["ma_de_xuat"]
                self.assertEqual(x["cach_sua"], MONG_SUA["08"].replace("{mã}", de))   # khuôn (08) giữ nguyên
                c = kynang.ma_chuan_hoa(de)
                self.assertNotIn(de, self.MD)
                self.assertNotIn(c, self.MC["kynang"])
                self.assertNotIn(c, self.MC["phuluc"])
                self.assertIsNone(quytac.trung_chuan(kieu, de, self.MC))



class KiemF_ChanCongCuThoatNhanh(NenPD35):
    """Lỗi đã gặp khi chạy lại T2-01 trên e75ef86 (P19d 01 / 02 lần CHƯA ĐẠT): CLI tự từ chối Bash rồi thoát TRONG 0,2 giây
    (chu kỳ luồng canh của `_chay_dan`) → `_chay_dan` trả về bình thường, máy chủ không dừng lượt, 0 F04, 0 chuông. Lượt có
    người nghe đã thấy `tool_use` công cụ lạ (nghe.chan) thì PHẢI đi đường chặn PD35 dù tiến trình đã thoát."""

    def test_f_tool_use_la_roi_thoat_ngay_van_chan(self):
        for lan in range(5):   # thoát ngay (ngu=0): trước sửa đỏ gần như mọi lần
            with self.subTest(lan=lan):
                truoc = len(self.f04_chan())
                kq, nghe, _ = self.goi_nghe([dong_cong_cu("Bash")], ngu=0, hoithoai_id="HT01")
                self.assertIsInstance(kq, congai.ChanCongCu)
                self.assertEqual(str(kq), CAU.format(ten="Bash"))
                self.assertEqual(nghe.chan, "Bash")
                self.assertEqual(len(self.f04_chan()), truoc + 1)
        self.assertEqual(len(self.chuong()), 1)                                   # 01 dòng chuông / công cụ (dòng cũ đóng)



def dong_chu(chu: str) -> str:
    """Dòng `stream_event` mẩu chữ câu chính (`text_delta`)."""
    return json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "index": 1,
                                                         "delta": {"type": "text_delta", "text": chu}}})


class KiemG_ChuSauChan(NenPD35):
    """T2-07 (g) (CDA N4 phiếu 18 mục 15.14, CPO T2-07-N4): lượt đã chặn công cụ lạ → mẩu chữ AI SAU tool_use không lên trang
    (`phat('chu')`), không vào "phần chữ đã có" (`nghe.chu`); lượt thường không đổi."""
    LOT = "CHU-LOT-SAU-CHAN-4N"

    def test_g_chu_sau_tool_use_la_khong_len_trang(self):
        for ngu in (0, 20):   # CLI thoát ngay (đường (f)) / CLI còn chạy (đường Dừng)
            with self.subTest(ngu=ngu):
                kq, nghe, _ = self.goi_nghe([dong_chu("Trước. "), dong_cong_cu("Bash"), dong_chu(self.LOT)], ngu=ngu)
                self.assertIsInstance(kq, congai.ChanCongCu)
                self.assertNotIn(self.LOT, nghe.chu_da_co())
                self.assertEqual(nghe.chu_da_co(), "Trước. ")                          # chữ TRƯỚC tool_use giữ như cũ

    def test_g_luot_thuong_khong_doi(self):
        kq, nghe, _ = self.goi_nghe([dong_chu("Một. "), dong_cong_cu("Read"), dong_chu(self.LOT)], ngu=0)
        self.assertEqual(kq["chu"], "chữ trả lời")
        self.assertIn(self.LOT, nghe.chu_da_co())



@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemH_HopThongTin(unittest.TestCase):
    """T2-07 (h) (QĐ667, Quychuan 5.10; CPO T2-07-D-TL): hộp loại thông tin màn 27 – icon badge-info màu Thông tin, nút ✕ nhãn
    "Đóng", giữ tới khi bấm (không tự tắt); hộp "xong" giữ circle-check, tự tắt 3,2 giây, không ✕. (d) bản CDO: hộp nằm trong
    dòng chảy ngay TRƯỚC dải chân (máy tính; điện thoại giữ khuôn .mb)."""

    def test_h_hop_thong_tin_co_dong(self):
        # ICON['badge-info'] được gán ở mã đầu trang (app.js, ngoài khối KYNANG) – bài node gán giả cùng tên lớp lucide
        h = chay_kn("ICON['badge-info'] = ICON['badge-info'] || '<svg class=\"lucide lucide-badge-info\"></svg>';"
                    " console.log(JSON.stringify({t: knTinBao({loai: 'tin', chu: 'A giống bản 3.'}), x: knTinBao({loai: 'xong', chu: 'Đã tải.'})}));")
        self.assertIn("lucide-badge-info", h["t"])
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertIn("knIc(xong ? 'circle-check' : 'badge-info', xong ? 'var(--dat)' : 'var(--tin)', 20)", js)   # màu Thông tin QĐ562
        self.assertRegex(h["t"], r'<button[^>]*data-kn-dongbao[^>]*aria-label="Đóng"|<button[^>]*aria-label="Đóng"[^>]*data-kn-dongbao')
        self.assertIn("lucide-circle-check", h["x"])
        self.assertNotIn("data-kn-dongbao", h["x"])
        self.assertNotIn("lucide-info\"", h["t"])

    def test_h_bam_dong_tat_hop(self):
        h = chay_kn("(async () => { KN.bao = {loai: 'tin', chu: 'A'}; const xu = await nutKynang({}, {knDongbao: ''});"
                    " console.log(JSON.stringify({xu, bao: KN.bao})); process.exit(0); })();")
        self.assertEqual(h, {"xu": True, "bao": None})                                   # bấm ✕ → tắt hộp, nút thuộc màn 27

    def test_h_thong_tin_khong_tu_tat_xong_tu_tat(self):
        ra = {}
        for ten, du in (("tin", "{kieu: 'kynang', ma: 'a', ban: 3, khong_doi: true, chu: 'A: giống bản 3.'}"),
                        ("xong", "{kieu: 'kynang', ma: 'a', ban: 4, chu: 'Đã tải lên A – bản 4.'}")):
            ra[ten] = chay_kn("(async () => { globalThis.setTimeout = f => { f(); return 0; }; KN.ds = {quytac: [], kynang: [], muc_canhbao: 8000};"
                              " TRA = [{status: 200, du: " + du + "}, {status: 200, du: {quytac: [], kynang: [], muc_canhbao: 8000}}];"
                              " await taiTepKn({name: 'a.md'}); console.log(JSON.stringify({bao: KN.bao})); process.exit(0); })();")
        self.assertEqual((ra["tin"]["bao"] or {}).get("loai"), "tin")                     # giữ tới khi bấm ✕
        self.assertIsNone(ra["xong"]["bao"])                                              # xong tự tắt

    def test_d_hop_truoc_dai_chan_trong_dong_chay(self):
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        goc = "function veKn() { const k = $('#kn-khoi');"
        self.assertIn(goc, js)
        h = chay_kn("globalThis.KHOI_GIA = {set innerHTML(x) { globalThis.RA = x; }}; KN.bao = {loai: 'tin', chu: 'A'}; KN.ma = null;"
                    " KN.ds = {quytac: [], kynang: [], muc_canhbao: 8000}; veKn(); console.log(JSON.stringify({h: globalThis.RA}));",
                    js=js.replace(goc, "function veKn() { const k = globalThis.KHOI_GIA;"))["h"]
        self.assertLess(h.index('class="kn-bao"'), h.index('class="kn-chan"'))          # hộp ngay trước dải chân
        self.assertNotIn('class="kn-bao"', h[h.index('class="kn-chan"'):])
        html = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        self.assertIn("#app:not(.mb) #p27 .kn-bao{position:static;flex:none;align-self:flex-end;margin:8px 16px 16px", html)
        self.assertIn(".mb #p27 .kn-bao{position:static;flex:none;margin:8px 12px 12px;max-width:none}", html)   # CDO T2-07-D-390-KQ
        self.assertIn("knTinBao", js)


if __name__ == "__main__":
    unittest.main()
