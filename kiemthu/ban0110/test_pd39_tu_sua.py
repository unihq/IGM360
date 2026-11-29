"""Bài kiểm 0.11.0 P12 – T2-04 (PD39; QĐ644 (1), (2); QĐ645 (01)–(08); bản vẽ Kynang_20_SuaGiup_1, 2, 8; CDA phiếu 18 mục 15.7 (2),
15.8 D1; CPO T2-04-D1).

(1) Mỗi dòng lỗi QĐ639 kèm "Cách sửa:". (2) Máy tự sửa 06 loại chắc chắn: thiếu `kieu` khi `ma` đã có, `kieu` gõ gần đúng, thiếu
`ma` (sinh từ `ten`), thiếu `ten` khi thân có "# ", quy tắc chung thiếu "# ", CRLF / BOM → bản đề xuất qua lại `kiem_khuon` = 0 lỗi.
Chủ chọn 02 loại (loại tệp khi `ma` mới; mục tách phụ lục) – máy KHÔNG tự sửa. Trùng `ma` → đề xuất mã chưa dùng + nút "Dùng mã
này"; D1: trùng mã sau chuẩn hóa (phụ lục ↔ kỹ năng, phụ lục ↔ phụ lục) chặn ngay lúc tải. Lõi vượt 50.000 (QĐ717): 0 nút tách,
chỉ cách sửa Q24 / Q25; nút "Tách ra phụ lục" chỉ cho tệp đã đọc trọn trong trần; không tách Phần 2, Phần 6 (QĐ617).
"""
import os
import re
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p12 import (CO_NODE, H, MONG_SUA, NenP12, bo_kieu, chay_kn, doc, js_json, tep_kynang, tep_loi,
                                       tep_loi_dai, tep_phuluc)
from maychu.hethong.mohinh import kynang, quytac

TEN_KIEU = {"kynang": "Kỹ năng", "quytac_chung": "Bộ quy tắc chung", "phuluc": "Phụ lục", "quytac_hoc": "Bản nền quy tắc học"}


def sach(chu: str) -> str:
    return quytac.chuan_chu(chu)


class KiemPD39TuSua(NenP12):
    def setUp(self):
        super().setUp()
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu").encode(), self.ng, self.dl))

    def _dat(self, kq):
        self.assertNotIn("loi", kq, kq)
        dx = quytac.doc_de_xuat(kq["ma_dx"], self.dl)
        for t in dx["tep"]:
            self.assertEqual(quytac.kiem_khuon(t["moi"], kynang.ma_dang_co(self.dl), quytac.muc_chan(self.dl)), [], t["moi"])
        return dx

    def test_pd39_sau_loai_tu_sua(self):
        mau = {
            # (1) thiếu kieu khi ma đã có (G13 có "phan-tich-thu")
            "thieu_kieu": bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả đổi.")),
            # (2) kieu gõ gần đúng
            "kieu_la": tep_kynang(ma="phan-tich-hai", kieu="Ky_Nang"),
            # (3) thiếu ma – sinh từ ten
            "thieu_ma": "\n".join(x for x in tep_kynang(ten="Báo cáo đơn hàng hoàn").split("\n") if not x.startswith("ma:")),
            # (4) thiếu ten khi thân có "# "
            "thieu_ten": "\n".join(x for x in tep_kynang(ma="ten-tu-than", than="# Tên lấy từ thân\n\nBước 1.\n").split("\n")
                                   if not x.startswith("ten:")),
            # (5) quy tắc chung thiếu "# "
            "quytac_thieu_moc": "\n".join(x for x in tep_loi().split("\n") if not x.startswith("# ")),
        }
        for ten, chu in mau.items():
            with self.subTest(ten):
                loi = quytac.kiem_khuon(sach(chu), kynang.ma_dang_co(self.dl), quytac.muc_chan(self.dl))
                self.assertIn(ten, {x["ma_loi"] for x in loi})
                dx = self._dat(kynang.tao_de_xuat(chu.encode("utf-8"), self.ng, thumuc=self.dl))
                self.assertIn(ten, dx["da_sua"])
        # (6) CRLF / BOM (+ thiếu kieu khi ma đã có): chuẩn hóa im lặng rồi tự sửa
        chu = "﻿" + bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả khác.")).replace("\n", "\r\n")
        dx = self._dat(kynang.tao_de_xuat(chu.encode("utf-8"), self.ng, thumuc=self.dl))
        self.assertNotIn("\r", dx["tep"][0]["moi"])
        self.assertFalse(dx["tep"][0]["moi"].startswith("﻿"))
        # ma sinh từ ten: chữ thường không dấu, nối bằng "-", chưa dùng
        dx = quytac.doc_de_xuat(kynang.tao_de_xuat(mau["thieu_ma"].encode(), self.ng, thumuc=self.dl)["ma_dx"], self.dl)
        self.assertIn("\nma: bao-cao-don-hang-hoan\n", dx["tep"][0]["moi"])
        # tự sửa không đổi thân (trừ loại (5) thêm "# ")
        self.assertEqual(quytac.doc_dau_tep(dx["tep"][0]["moi"])["than"], quytac.doc_dau_tep(sach(mau["thieu_ma"]))["than"])

    def test_pd39_hai_loai_chu_chon(self):
        # (a) loại tệp khi ma mới: không tự sửa; Chủ chọn loại → máy thêm dòng kieu
        chu = bo_kieu(tep_kynang(ma="ke-hoach-moi"))
        gy = quytac.goi_y_sua(sach(chu), quytac.kiem_khuon(sach(chu), kynang.ma_dang_co(self.dl)), kynang.ma_dang_co(self.dl))
        self.assertIn("thieu_kieu", gy["can_chon"])
        self.assertNotIn("thieu_kieu", gy["sua"])
        self.assertEqual(gy["ban_de_xuat"], sach(chu))                                   # máy không tự đặt loại
        dong = next(x for x in gy["loi"] if x["ma_loi"] == "thieu_kieu")
        self.assertEqual(dong["sua"], "chon_kieu")
        self.assertEqual([x["kieu"] for x in dong["chon"]], list(quytac.KIEU))
        self.assertEqual(dong["cach_sua"], MONG_SUA["05"].replace("{ma}", "ke-hoach-moi"))
        self.assertIn("loi", kynang.tao_de_xuat(chu.encode(), self.ng, thumuc=self.dl))   # không chọn → không có bản đề xuất
        dx = self._dat(kynang.tao_de_xuat(chu.encode(), self.ng, kieu="kynang", thumuc=self.dl))
        self.assertTrue(dx["tep"][0]["moi"].startswith("---\nkieu: kynang\n"))       # (05) "thêm dòng kieu vào đầu tệp"
        # (b) tách phụ lục: lõi trong trần (9.000) → danh sách mục, trừ Phần 1 (mốc), Phần 2, Phần 6 (QĐ617)
        loi9 = tep_loi_dai(9000)
        ds = quytac.muc_tach(sach(loi9))
        self.assertEqual([x["so"] for x in ds], [3, 4, 5, 7, 8])
        self.assertEqual(ds[0]["ten"], "Phần 3. Số liệu thử")
        gy = quytac.goi_y_sua(sach(loi9), [], kynang.ma_dang_co(self.dl), muc_canh=8000, muc_chan=50000)
        self.assertEqual([x["so"] for x in gy["tach"]], [3, 4, 5, 7, 8])
        self.assertEqual(gy["ban_de_xuat"], sach(loi9))                                  # máy không tự tách
        for so in (1, 2, 6):
            with self.subTest(khong_tach=so):
                self.assertIn("loi", kynang.tao_de_xuat(loi9.encode(), self.ng, tach=[so], thumuc=self.dl))
        kq = kynang.tao_de_xuat(loi9.encode(), self.ng, tach=[3], thumuc=self.dl)
        self.assertNotIn("loi", kq, kq)
        dx = quytac.doc_de_xuat(kq["ma_dx"], self.dl)
        loi_moi, pl = dx["tep"][0], dx["tep"][1]
        self.assertEqual((loi_moi["kieu"], pl["kieu"]), ("quytac_chung", "phuluc"))
        self.assertNotIn("## Phần 3.", loi_moi["moi"])
        muc = sach(loi9).split("## Phần 3.")[1].split("## Phần 4.")[0]
        self.assertIn(("## Phần 3." + muc).rstrip(chr(10)), pl["moi"])                   # chuyển nguyên chữ, không sửa
        self.assertEqual(quytac.kiem_khuon(loi_moi["moi"], kynang.ma_dang_co(self.dl), 50000), [])

    def test_pd39_ma_trung_de_xuat(self):
        chu = tep_phuluc(ma="phan-tich-thu")   # trùng mã kỹ năng đang có (QĐ630 luật 4)
        loi = quytac.kiem_khuon(sach(chu), kynang.ma_dang_co(self.dl))
        gy = quytac.goi_y_sua(sach(chu), loi, kynang.ma_dang_co(self.dl), kynang.ma_chuan_dang_co(self.dl))
        dong = next(x for x in gy["loi"] if x["ma_loi"] == "ma_trung")
        self.assertEqual(dong["sua"], "dung_ma")
        ma = dong["ma_de_xuat"]
        self.assertNotIn(ma, kynang.ma_dang_co(self.dl))
        self.assertEqual(dong["cach_sua"], MONG_SUA["08"].replace("{mã}", ma))
        dx = self._dat(kynang.tao_de_xuat(chu.encode(), self.ng, ma=ma, thumuc=self.dl))
        self.assertIn(f"\nma: {ma}\n", dx["tep"][0]["moi"])

    def test_pd39_d1_trung_chuan_hoa_hai_chieu(self):
        self.can_git()
        c = self.khach()
        self.assertEqual(self.tai(c, tep_phuluc(ma="Quy_Dinh.Ban-2")).status_code, 200)
        # (a) kỹ năng có mã = mã chuẩn hóa của 01 phụ lục → không nhận + đề xuất mã chưa trùng
        r = self.tai(c, tep_kynang(ma="quy-dinh-ban-2"))
        self.assertEqual(r.status_code, 422, r.text)
        d = next(x for x in r.json()["detail"]["loi"] if x["ma_loi"] == "ma_trung")
        self.assertEqual(d["chu"], 'Dòng 3 · Mã (ma) "Quy_Dinh.Ban-2" đã dùng cho Phụ lục')   # T2-07 (e): {ma} = mã đang dùng
        self.assertEqual(d["sua"], "dung_ma")
        self.assertNotEqual(kynang.ma_chuan_hoa(d["ma_de_xuat"]), "quy-dinh-ban-2")
        self.assertEqual(self.tai(c, tep_kynang(ma=d["ma_de_xuat"])).status_code, 200)
        # (b) phụ lục có mã chuẩn hóa = mã kỹ năng (G13, mọi trạng thái)
        r = self.tai(c, tep_phuluc(ma="Phan_Tich.Thu"))
        self.assertEqual(r.status_code, 422, r.text)
        d = next(x for x in r.json()["detail"]["loi"] if x["ma_loi"] == "ma_trung")
        self.assertIn("Kỹ năng", d["chu"])
        self.assertTrue(d["ma_de_xuat"] and kynang.ma_chuan_hoa(d["ma_de_xuat"]) not in {"phan-tich-thu", "quy-dinh-ban-2"})
        # (c) phụ lục có mã chuẩn hóa = mã chuẩn hóa của 01 phụ lục khác
        r = self.tai(c, tep_phuluc(ma="quy.dinh_ban.2"))
        self.assertEqual(r.status_code, 422, r.text)
        self.assertIn("Phụ lục", next(x for x in r.json()["detail"]["loi"] if x["ma_loi"] == "ma_trung")["chu"])
        # (d) tải lại chính phụ lục đó (cùng tên tệp) và mã không trùng → nhận
        self.assertEqual(self.tai(c, tep_phuluc(ma="Quy_Dinh.Ban-2", than="Nội dung mới.\n")).status_code, 200)
        self.assertEqual(self.tai(c, tep_phuluc(ma="PL-KHAC-01")).status_code, 200)

    def test_pd39_moi_dong_co_cach_sua(self):
        ma_co = kynang.ma_dang_co(self.dl)
        mau = [
            "Không có khối đầu tệp\n",
            bo_kieu(tep_kynang(ma="ke-hoach-moi")),
            tep_kynang(kieu="ten_la_qua"),
            "\n".join(x for x in tep_kynang().split("\n") if not x.startswith("ma:")),
            tep_kynang(ma="Phan_Tich"),
            tep_phuluc(ma="phan-tich-thu"),
            "\n".join(x for x in tep_kynang(ma="khong-ten", than="Không có tiêu đề.\n").split("\n") if not x.startswith("ten:")),
            tep_kynang(ma="mota-dai", mota="x" * 176),
            "\n".join(x for x in tep_kynang(ma="thieu-mota").split("\n") if not x.startswith("mota:")),
            "\n".join(x for x in tep_kynang(ma="thieu-khinao").split("\n") if not x.startswith("khinao:")),
            tep_kynang(ma="khinao-thieu", khinao="Hành động – phân tích"),
            tep_kynang(ma="than-dai", than="# T\n\n## Cách làm\n\n" + "a" * 9000 + "\n\n## Ví dụ\n\n" + "b" * 4000 + "\n"),
            tep_phuluc(ma="PL-LOI", than="## Phần 2. Không bịa\n\nchữ\n"),
            "\n".join(x for x in tep_loi().split("\n") if not x.startswith("## Phần 1.")),
            tep_loi_dai(60000),
        ]
        gap = set()
        for chu in mau:
            s = sach(chu)
            loi = quytac.kiem_khuon(s, ma_co, 50000)
            self.assertTrue(loi, chu[:80])
            for x in quytac.goi_y_sua(s, loi, ma_co, kynang.ma_chuan_dang_co(self.dl), 8000, 50000)["loi"]:
                gap.add(x["ma_loi"])
                with self.subTest(ma_loi=x["ma_loi"]):
                    self.assertTrue(isinstance(x.get("cach_sua"), str) and x["cach_sua"].strip(), x)
        # dừng đọc sớm (không có cả tệp): câu Q24-SOM, Q25-SOM, thân kỹ năng quá 12.000, không đọc được chữ
        som = [quytac.loi_vuot_chan(None, 50000), quytac.loi_vuot_tran(None, 100000),
               {"dong": "Thân", "ma_loi": "than_dai", "chu": "Thân · Dài quá 12.000 ký tự"},
               {"dong": "Đầu tệp", "ma_loi": "khong_doc_duoc", "chu": "x"}]
        for x in quytac.cach_sua_som(som):
            gap.add(x["ma_loi"])
            self.assertTrue(x["cach_sua"].strip(), x)
            self.assertIsNone(x.get("sua"), x)                                            # không có cả tệp → không nút sửa
        self.assertTrue({"khong_khoi_dau", "thieu_kieu", "kieu_la", "thieu_ma", "ma_sai", "ma_trung", "thieu_ten", "mota_dai",
                         "thieu_mota", "thieu_khinao", "khinao_thieu", "than_dai", "phuluc_phan_loi", "quytac_thieu_moc",
                         "loi_vuot_chan", "tep_vuot_tran", "khong_doc_duoc"} <= gap, gap)

    def test_pd39_chu_cach_sua_dung_khuon(self):
        ma_co = kynang.ma_dang_co(self.dl)
        s = sach(tep_kynang(ma="mota-dai", mota="x" * 176))
        d = next(x for x in quytac.goi_y_sua(s, quytac.kiem_khuon(s, ma_co), ma_co)["loi"] if x["ma_loi"] == "mota_dai")
        self.assertEqual((d["cach_sua"], d["sua"]), (MONG_SUA["06"].replace("{n}", "26"), "ai"))
        s = sach(bo_kieu(tep_kynang(ma="phan-tich-thu")))
        d = quytac.goi_y_sua(s, quytac.kiem_khuon(s, ma_co), ma_co)["loi"][0]
        self.assertEqual(d["cach_sua"], 'Mã "phan-tich-thu" đã có ở Kỹ năng → máy thêm dòng "kieu: kynang" vào đầu tệp.')   # (04)
        self.assertEqual(d["sua"], "tu_dong")
        s = sach(tep_kynang(ma="than-dai", than="# T\n\n## Cách làm\n\n" + "a" * 9000 + "\n\n## Ví dụ\n\n" + "b" * 4000 + "\n"))
        d = next(x for x in quytac.goi_y_sua(s, quytac.kiem_khuon(s, ma_co), ma_co)["loi"] if x["ma_loi"] == "than_dai")
        n = len(quytac.doc_dau_tep(s)["than"]) - quytac.THAN_TOIDA
        self.assertTrue(d["cach_sua"].startswith(f"Rút {quytac._so(n)} ký tự ở mục dài nhất: \"## Cách làm\" "), d["cach_sua"])
        self.assertTrue(d["cach_sua"].endswith(" ký tự. Thân là cách làm của Chủ – người sửa, AI không rút."), d["cach_sua"])
        self.assertIsNone(d.get("sua"))                                                   # thân: Chủ sửa, AI không rút (QĐ644 (3))

    def test_pd39_vuot_50000_khong_nut_tach(self):
        c = self.khach()
        r = self.tai(c, tep_loi_dai(50001))
        self.assertEqual(r.status_code, 422, r.text)
        ct = r.json()["detail"]
        self.assertEqual([x["ma_loi"] for x in ct["loi"]], ["loi_vuot_chan"])
        self.assertTrue(ct["loi"][0]["cach_sua"])
        self.assertFalse(ct.get("tach"))                                                  # 0 nút "Tách ra phụ lục"
        r = c.post("/api/kynang/de_xuat?tach=3", content=tep_loi_dai(50001).encode(), headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertFalse(self.thu_muc_dx().exists() and list(self.thu_muc_dx().iterdir()))
        # trần cả tệp (02 × mức chặn): không đọc trọn, không tách
        lon = tep_loi(than_phan=[f"## Phần {i}. Mục {i}\n\nLuật {i}.\n" for i in range(1, 9)]) + "\n## Lịch sử\n\n" + "y" * 100500
        with mock.patch.object(quytac, "goi_y_sua", wraps=quytac.goi_y_sua) as gy:
            r = self.tai(c, lon)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual([x["ma_loi"] for x in r.json()["detail"]["loi"]], ["tep_vuot_tran"])
        self.assertFalse(r.json()["detail"].get("tach"))
        gy.assert_not_called()                                                            # QĐ717: không có cả tệp để gợi ý / tách

    def test_pd39_trong_tran_co_nut_tach(self):
        self.can_git()
        c = self.khach()
        r = self.tai(c, tep_loi_dai(9000))                                                # khoảng cảnh báo 8.000–50.000: nhận + có mục tách
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([x["so"] for x in r.json()["tach"]], [3, 4, 5, 7, 8])
        r = self.tai(c, tep_loi(than_phan=[f"## Phần {i}. Mục {i}\n\nLuật {i}.\n" for i in range(1, 9)]))   # lõi ngắn → 0 mục tách
        self.assertEqual(r.status_code, 200, r.text)
        self.assertFalse(r.json().get("tach"))
        r = self.tai(c, "\n".join(x for x in tep_loi_dai(9000).split("\n") if not x.startswith("ten:")))   # có lỗi khuôn khác
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual([x["so"] for x in r.json()["detail"]["tach"]], [3, 4, 5, 7, 8])

    def test_pd39_chu_qd645(self):
        self.assertEqual(quytac.CHU_SUA, MONG_SUA)
        js = doc("app.js")
        i = js.index("const CHU_SUA = {")
        khoi = js[i:js.index("};", i)]
        ui = dict(re.findall(r"'(\w+)': \"([^\"]*(?:\\\"[^\"]*)*)\"", khoi.replace("\\'", "'")))
        ui = {k: v.replace('\\"', '"') for k, v in ui.items()}
        self.assertTrue(ui)
        for k, v in ui.items():   # khóa giao diện = "d" + số dòng bảng chữ (bài PD69 cấm chuỗi '15' trong khối KYNANG)
            with self.subTest(k):
                self.assertEqual(v, MONG_SUA[k[1:]])

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd39_giaodien_khoi_loi(self):
        loi = [{"dong": "Đầu tệp", "ma_loi": "thieu_kieu", "chu": "Đầu tệp · Thiếu loại tệp (kieu)", "sua": "tu_dong",
                "cach_sua": 'Mã "phan-tich" đã có ở Kỹ năng → máy thêm dòng "kieu: kynang" vào đầu tệp.'},
               {"dong": 4, "ma_loi": "mota_dai", "chu": "Dòng 4 · Mô tả (mota) dài 176 ký tự, tối đa 150", "sua": "ai",
                "cach_sua": 'Rút 26 ký tự; đưa ví dụ xuống mục "Khi nào dùng".'},
               {"dong": 3, "ma_loi": "ma_trung", "chu": 'Dòng 3 · Mã (ma) "pt" đã dùng cho Kỹ năng', "sua": "dung_ma",
                "ma_de_xuat": "pt-2", "cach_sua": 'Đề xuất mã chưa dùng: "pt-2".'},
               {"dong": "Đầu tệp", "ma_loi": "thieu_kieu", "chu": "Đầu tệp · Thiếu loại tệp (kieu)", "sua": "chon_kieu",
                "chon": [{"kieu": k, "ten": v} for k, v in TEN_KIEU.items()], "cach_sua": "x"}]
        vuot = [{"dong": "Thân", "ma_loi": "loi_vuot_chan", "chu": "Thân · Phần gửi AI dài quá 50.000 ký tự",
                 "cach_sua": "tách các mục dài sang phụ lục (AI đọc phụ lục khi cần), giữ lõi gọn rồi tải lại."}]
        h = chay_kn("KN.tudong = 1; const a = knKhoiLoi(" + js_json(loi) + "); KN.tudong = 2; const b = knKhoiLoi(" + js_json(loi)
                    + "); KN.tach = null; const v = knKhoiLoi(" + js_json(vuot) + "); console.log(JSON.stringify({a, b, v}));")
        a = h["a"]
        self.assertEqual(a.count("Cách sửa:"), 4)
        self.assertEqual(a.count("data-kn-sua"), 1)
        self.assertIn(">Sửa tự động<", a)
        self.assertIn('data-kn-dungma="pt-2"', a)
        self.assertIn(">Dùng mã này<", a)
        self.assertIn("data-kn-ai", a)
        self.assertIn(">AI viết lại mô tả<", a)
        self.assertIn("lucide-brain-circuit", a)
        self.assertEqual(len(re.findall(r'data-kn-kieu="(\w+)"', a)), 4)
        self.assertIn("Sửa tự động 02 lỗi", h["b"])                                        # (02) vế 2: n ≥ 02 → 01 nút chung
        self.assertNotIn(">Sửa tự động<", h["b"])
        self.assertIn("Cách sửa:", h["v"])
        self.assertNotIn("data-kn-tach", h["v"])                                           # lõi vượt 50.000: 0 nút tách
        self.assertNotIn("Tách ra phụ lục", h["v"])


if __name__ == "__main__":
    unittest.main()
