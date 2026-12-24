"""T129-M4: chữ màn 04 đã duyệt (QĐ955, QĐ970–QĐ973, QĐ978–QĐ993): câu báo tệp chưa đọc được số theo loại thật, tên loại phần, kết luận của thẻ "AI hiểu là".

AI giả, số bịa, tên giả, 0 mạng.
"""
import json
import re

from kiemthu.ban0129.test_t129m4_man04 import APP, chu, ve
from kiemthu.ban0129.test_t129m4_ogo import CHO, DS, NenOgo, cau

GIUA = "console.log(JSON.stringify(cnaThan({lonap_id: 'L1', nhom: 'c', trangthai_day: 'da_day', doc: {}, ...VAO.v.r}, null, {...cnaV(), gon: VAO.gon}, 0)))"
KL = "console.log(JSON.stringify(VAO.v.ds.map(q => cnaKl(VAO.d, q, cnaTra(VAO.d, q)).map(cnaNb))))"


class KiemTepKhac(NenOgo):
    def giua(self, ten, loai, nhom="c", **k):
        ra = None
        for gon in (False, True):
            t = "\n".join(chu(ve({}, gon, viec=GIUA, r={"ten_hienthi": ten, "dinhdang": loai, "nhom": nhom} | k)))
            self.assertNotRegex(t, r"undefined|null|\{")
            self.assertIn(ra or t, t)
            ra = t
        return ra

    def test_theo_loai_that(self):
        """Nêu đúng loại máy chủ nhận ra, không theo đuôi trong tên tệp (QĐ971)."""
        anh = [("anh.png", x) for x in ("png", "jpg", "webp", "gif", "heic", "avif", "bmp", "tiff", "ico", "psd", "svg")]
        for ten, loai, mong in (*((t, x, "ảnh") for t, x in anh), *(("phim.dat", x, "video") for x in ("mp4", "mov", "mkv", "avi")), ("so.xlsx", "xls", "tệp .xls"), ("a.doc", "doc", "tệp .doc"),
                                ("a.zip", "zip", "tệp .zip"), ("a.rar", "rar", "tệp .rar"), ("a.pptx", "pptx", "tệp .pptx"), ("anh.png", "zip", "tệp .zip"), ("ghi.txt", "txt", "tệp .txt"),
                                ("la.DWG", None, "tệp .dwg"), ("la.pub", "ole", "tệp .pub")):
            with self.subTest(loai=loai, ten=ten):
                t = self.giua(ten, loai)
                self.assertIn(f"Chưa đọc được số trong {mong}. Bản gốc đã lưu. Hỏi AI về tệp này", " ".join(t.split("\n")))

    def test_ban_quet(self):
        """PDF, Word theo điều máy chủ thấy trong tệp: chỉ có hình, có số liệu, còn lại chỉ nêu loại tệp (QĐ971)."""
        for ten, loai, k, mong in (("a.pdf", "pdf", {"chi_hinh": True, "co_so": False}, "Chưa đọc được số trong bản quét."), ("a.pdf", "pdf", {"chi_hinh": False, "co_so": True}, "Tệp PDF có số liệu, bản này chưa ghi."),
                                   ("a.docx", "docx", {"chi_hinh": False, "co_so": True}, "Tệp Word có số liệu, bản này chưa ghi."), ("a.docm", "docm", {"co_so": True}, "Tệp Word có số liệu, bản này chưa ghi."),
                                   ("a.pdf", "pdf", {}, "Chưa đọc được số trong tệp PDF."), ("a.pdf", "pdf", {"chi_hinh": None, "co_so": None}, "Chưa đọc được số trong tệp PDF."), ("a.pdf", "pdf", {"chi_hinh": False, "co_so": False}, "Chưa đọc được số trong tệp PDF."),
                                   ("a.docx", "docx", {}, "Chưa đọc được số trong tệp Word."), ("khongduoi", None, {}, "Chưa đọc được số trong tệp này.")):
            with self.subTest(ten=ten, k=k):
                self.assertIn(mong + " Bản gốc đã lưu. Hỏi AI về tệp này", " ".join(self.giua(ten, loai, "b", **k).split("\n")))

    def test_mo_tep_thi_hoi_trong_tep_co_gi(self):
        """Mở tệp PDF, Word: màn hỏi máy chủ trong tệp có gì, chờ thì ghi "Đang tải", hỏi không được thì chỉ nêu loại tệp; loại khác không hỏi."""
        viec = """const goi = [], hinh = [], bao = () => { hinh.push('BAO'); }; let kq; const api = async d => { goi.push(d); if (kq === null) throw Object.assign(new Error('x'), {status: 502}); return kq; };
cnaVe = () => hinh.push(cnaThan(CNA.r, CNA.d, {...CNA.v}, 0)); cnaHen = () => {};
(async () => { const ra = []; for (const [r, k] of VAO.v.ds) { kq = k; goi.length = hinh.length = 0; Object.assign(CNA, {lo: 'L1', r: {lonap_id: 'L1', nhom: 'b', trangthai_day: 'da_day', doc: {}, ...r}, d: null, v: cnaV()}); await cnaNap(); ra.push([goi.length, hinh.map(cnaNb)]); } console.log(JSON.stringify(ra)); })();"""
        pdf, word = {"ten_hienthi": "a.pdf", "dinhdang": "pdf"}, {"ten_hienthi": "a.docx", "dinhdang": "docx"}
        co = {"nhom": "b", "chi_hinh": False, "co_so": True}
        ra = ve({}, viec=viec, ds=[[pdf, co], [word, co], [pdf, None], [{"ten_hienthi": "a.png", "dinhdang": "png"}, co], [pdf | {"trangthai_day": "cho_day"}, co]])
        sach = [[n, [" ".join(chu(x)) for x in h]] for n, h in ra]
        for (n, h), mong in zip(sach, ("Tệp PDF có số liệu, bản này chưa ghi.", "Tệp Word có số liệu, bản này chưa ghi.", "Chưa đọc được số trong tệp PDF.")):
            with self.subTest(mong):
                self.assertEqual((n, len(h)), (1, 2))
                self.assertIn("Đang tải", h[0])
                self.assertNotIn("có số liệu", h[0])
                self.assertIn(mong, h[1])
        self.assertEqual([n for n, _ in sach[3:]], [0, 0])

    def test_co_mat_khau(self):
        """Tệp có mật khẩu xét trước, không rơi vào câu chung (QĐ971)."""
        for loai in ("pdfkhoa", "ofkhoa"):
            with self.subTest(loai):
                t = self.giua("a.xlsx", loai)
                self.assertIn("Tệp có mật khẩu nên chưa đọc được. Bỏ mật khẩu trong tệp rồi nạp lại.", " ".join(t.split("\n")))
                self.assertNotIn("Hỏi AI", t)
                self.assertNotIn("trong tệp này", t)

    def test_hop_bao_khi_bam_doc(self):
        """Máy chủ trả `khong_phai_bang`: hộp báo cùng câu với khung giữa trang (QĐ971)."""
        viec = "const NHAT = [], bao = t => NHAT.push(t); for (const r of VAO.v.ds) { CNA.r = r; cnaBaoLoi({status: 409, message: 'x', ct: {loi: 'khong_phai_bang'}}); } console.log(JSON.stringify(NHAT))"
        ds = ve({}, viec=viec, ds=[{"ten_hienthi": "a.png", "nhom": "b", "dinhdang": "png"}, {"ten_hienthi": "a.xls", "nhom": "c", "dinhdang": "xls"}, {"ten_hienthi": "a.pdf", "nhom": "c", "dinhdang": "pdfkhoa"}, None])
        self.assertEqual([x.replace("\u00a0", " ") for x in ds], ["Chưa đọc được số trong ảnh.", "Chưa đọc được số trong tệp .xls.", "Tệp có mật khẩu nên chưa đọc được. Bỏ mật khẩu trong tệp rồi nạp lại.", "Chưa đọc được số trong tệp này."])

    def test_chua_doc_xong(self):
        """AI đọc lỗi, tệp còn hàng chưa đọc (QĐ982)."""
        for d, mong in (({"trangthai": "giu", "ly_do": "ai_loi"}, "Chưa đọc xong tệp Bản gốc đã lưu, chưa ghi số liệu nào."), ({"trangthai": "giu", "chua_doc": [{"hang": 1000}, {"hang": 200}]}, "Còn 1.200 hàng chưa đọc Chưa ghi số liệu nào."),
                        ({"trangthai": "giu", "chua_doc": [{"hang": None}]}, "Còn hàng chưa đọc Chưa ghi số liệu nào.")):
            with self.subTest(mong):
                viec = "console.log(JSON.stringify(cnaGiua({lonap_id: 'L1', nhom: 'a', ten_hienthi: 'a.xlsx', trangthai_day: 'da_day'}, VAO.d, 0)))"
                self.assertIn(mong, " ".join(chu(ve(d, viec=viec))))

    def test_ten_tep_la(self):
        self.assertNotIn("<b>", self.giua("x.<b>", None))


class KiemNhan(NenOgo):
    def test_danh_sach(self):
        """Tình trạng ở danh sách đúng ảnh 604 (QĐ921, QĐ982)."""
        for doc, mong in (({"trangthai": "hoi", "so_cau": 1}, "Cần trả lời"), ({"trangthai": "giu", "ly_do": "ai_loi"}, "Chưa đọc xong")):
            with self.subTest(mong):
                self.assertEqual(chu(ve({}, viec=DS, r={"lonap_id": "L1", "nhom": "a", "ten_hienthi": "a.xlsx", "doc": doc})), [mong])

    def test_xuong_dong_sau_dau_phay(self):
        """Số đứng trước dấu phẩy hoặc cuối câu không dính với chữ sau: câu tên shop trả lời bằng 02 câu gõ xuống dòng được (phiếu dựng mục 21)."""
        for vao, ra in (("Shop A 01/12, Shop B 02/12–03/12", "Shop A 01/12, Shop B 02/12–03/12"), ("Tới 15/12. Xem lại 03 cột", "Tới 15/12. Xem\u00a0lại 03\u00a0cột")):
            self.assertEqual(ve({}, viec="console.log(JSON.stringify(cnaNb(VAO.v.s)))", s=vao), ra)

    def test_ten_loai_phan(self):
        """Tên loại phần (QĐ972) và phần chưa ghi được ở bản này (QĐ970: không nêu số bản)."""
        d = self.xem(self.hai_cot())
        ten = {"rut_tien": "Tiền rút từ sàn", "don_mua": "Đơn mua hàng", "chi_phi_mua": "Chi phí mua hàng", "chi_phi_chung": "Chi phí chung", "don_hang": "Đơn hàng", "luong": "Lương", "so_quy": "Sổ quỹ", "van_don": "Vận đơn",
               "danh_muc": "Danh mục"}
        p = [d["phan"][0] | {"ma": f"p{i + 5}", "loai": k, "ghi_vao": "giu_goc", "tinhtrang": "khong_ghi", "tu_ban": "0.12.12", "cot": [], "mau": [], "trang": ["Tr"], "so_dong": 3} for i, k in enumerate(ten)]
        for gon in (False, True):
            t = "\n".join(chu(ve(d | {"phan": [*d["phan"], *p]}, gon)))
            for y in ten.values():
                self.assertRegex(t, f"{y} 03 hàng (03 hàng → )?Giữ bản gốc Ghi được ở bản sau")      # QĐ991
            self.assertNotIn("0.12.12", t)
            self.assertRegex("\n".join(chu(ve(d | {"phan": [p[0] | {"loai": "doi_chieu", "ma": "p1x", "trang": [], "tu_ban": None}]}, gon))), "Bảng tổng hợp 03 hàng (03 hàng → )?Giữ bản gốc Không ghi")      # QĐ991

    def test_noi_ghi_giu_goc(self):
        """Chỉ lưu tệp: 01 chữ "Giữ bản gốc" ở mọi chỗ (QĐ982)."""
        self.assertNotIn("Giữ ở bản gốc", APP)

    def test_dong_bao_khi_co_dong_cho(self):
        d = self.xem(self.hai_cot())
        self.man_(d | {"bao": [{"ma": "cho", "so": 3, "them": {"so_ngay": 2}}]}, co=("Chờ xác nhận 03 hàng, số của 02 ngày có thể thiếu",), khong=("dòng để chờ",))      # QĐ991


class KiemKetLuan(NenOgo):
    def kl(self, *ds, d=None):
        return [[y.replace("\u00a0", " ").replace("\u2060", "") for y in x] for x in ve({"cau": [], "phan": [], "tien_le": {"MYR": 2, "VND": 0}, "so_shop": 2} | (d or {}), viec=KL, ds=list(ds))]

    def ai_tra(self, q, chon, them=None):
        return q | {"con_lai": 0, "chon": [{"ma": chon, "ketqua": None}, *q["chon"]], "traloi": {"chon": chon, "them": them, "boi": "ai"}}

    def test_cac_cau(self):
        """Kết luận của thẻ "AI hiểu là" đúng từng chữ đã duyệt (QĐ978, QĐ979)."""
        ai, SO = self.ai_tra, {"tien": "MYR", "so": 123450}
        shop = [{"ten": "Shop B", "ten_tep": "Shop B", "so_dong": 20, "tien": "MYR"}, {"ten": "Shop C", "ten_tep": "Shop C", "so_dong": 19, "tien": "VND"}]
        for q, a, b in (
            (ai(cau("CH1", 21, trang="Chi QC"), "quangcao_tieu"), "Trang tính “Chi QC” là:", "chi phí quảng cáo"),
            (ai(cau("CH2", 21, trang="Bán", cot="E", tieu_de="DT2"), "giatri_hoan"), "Cột “DT2” là:", "giá trị hoàn"),
            (ai(cau("CH3", 39, dong=[], khai=None, shop=shop), "theo_shop", {"Shop B": "MYR", "Shop C": "VND"}), "39 hàng không ghi loại tiền:", "Shop B MYR · Shop C VND"),      # QĐ991
            (ai(cau("CH3", 39, dong=[{"ghi": None, "so": 39}, {"ghi": "MYR", "so": 5}], khai=None, shop=shop), "theo_shop", {"Shop B": "MYR", "Shop C": "VND"}), "39 hàng không ghi loại tiền:", "Shop B MYR · Shop C VND"),      # QĐ991
            (ai(cau("CH3", 19, ly="khac_khai", dong=[{"ghi": "USD", "so": 19}], khai={"ten": "Shop B", "tien": "MYR"}, shop=shop[:1]), "USD"), "19 hàng của Shop B ghi USD, shop khai MYR:", "lấy USD"),      # QĐ991
            (ai(cau("CH5", 9, kieu="dao", mau=[{"chu": "03/04/2026"}]), "dm"), "“03/04/2026” là:", "ngày 03 tháng 4"),
            (ai(cau("CH6", 6, thieu="shop", cot="B", hang_tren="Shop B"), "nhu_hang_tren"), "06 hàng trống tên shop:", "Shop B, như hàng trên"),      # QĐ991
            (ai(cau("CH7", 4, hang=[40, 41], tong=SO), "bo"), "04 hàng nằm ngoài bảng, GMV 1.234,50:", "không ghi"),      # QĐ991
            (ai(cau("CH10", 4, ten="Shop B", hieuluc_tu="2026-12-05", som_nhat="2026-12-01"), "dung"), "04 hàng của Shop B trước ngày hiệu lực:", "ghi theo lần khai đầu tiên"),      # QĐ991
            (ai(cau("CH14", 9, tieu_de="GMV"), 1000), "Cột GMV ghi:", "theo nghìn, đã nhân 1.000"),
        ):
            with self.subTest(a):
                self.assertEqual(self.kl(q), [[a, b]])

    def test_nam(self):
        q = self.ai_tra(cau("CH5", 9, kieu="thieu_nam"), 2025)
        q["chon"][0]["ketqua"] = {"tu": "2025-12-20", "den": "2026-01-05"}
        self.assertEqual(self.kl(q), [["Ngày không ghi năm thuộc năm:", "2025–2026"]])

    def test_dau_so(self):
        q = self.ai_tra(cau("CH4", 9, tieu_de="GMV", cot="C", mau=[{"o": "C2", "chu": "1.250"}]), "cham")
        q["chon"][0]["ketqua"] = {"mau": [{"o": "C2", "chu": "1250", "tien": "MYR"}]}
        self.assertEqual(self.kl(q), [["“1.250” ở cột GMV là:", "1.250,00"]])

    def test_hai_trang_trung_het(self):
        bang = [{"ma": "b1", "trang": ["Tháng 12"]}, {"ma": "b2", "trang": ["Tổng hợp"]}]
        q = self.ai_tra(cau("CH16", 58, ly="bang", bang=bang, dong_mau=[{"shop": "S1", "ten": "Shop A", "ngay": "2026-12-01", "tien": "MYR", "hang": []}], so_ngay=58, so_shop=1, ngay_lech=0, nhom="ban"), "b1")
        self.assertEqual(self.kl(q), [["02 trang tính trùng hết số liệu:", "lấy “Tháng 12”"]])

    def test_can_cu_lan_nap_truoc(self):
        """Dòng "Căn cứ" khi nhớ theo lần nạp trước: nêu cả việc tệp không ghi (QĐ939, bảng chữ mục 6g)."""
        cc = "console.log(JSON.stringify(cnaCanCu(VAO.d, VAO.v.q, cnaTra(VAO.d, VAO.v.q))))"
        shop, d = [{"ten": "Shop B", "ten_tep": "Shop B", "so_dong": 19, "tien": "MYR"}], {"cau": [], "phan": [], "tien_le": {"MYR": 2}}
        nho = lambda q, chon: self.ai_tra(q, chon) | {"ai": {"can": "nho"}}
        for q, mong in ((nho(cau("CH14", 9, tieu_de="GMV"), 1000), "lần nạp trước chọn theo nghìn, tệp không ghi đơn vị"),
                        (nho(cau("CH14", 9, ("theo_o",), tieu_de="GMV"), 1000), "lần nạp trước chọn theo nghìn"),
                        (nho(cau("CH3", 19, dong=[{"ghi": None, "so": 19}], khai=None, shop=shop), "MYR"), "lần nạp trước chọn MYR, tệp không ghi loại tiền"),
                        (nho(cau("CH3", 19, ly="khac_khai", dong=[{"ghi": "USD", "so": 19}], khai={"ten": "Shop B", "tien": "MYR"}, shop=shop), "USD"), "lần nạp trước chọn USD")):
            with self.subTest(mong):
                self.assertEqual(ve(d, viec=cc, q=q).replace("\u00a0", " "), mong)

    def test_can_cu_ngay_khong_lien(self):
        """Ngày không liền nhau: nêu số ngày có số trên tổng số ngày của khoảng (QĐ980)."""
        d = self.xem(self.nap_doc(*((n, "Shop A", 10, 1) for n in range(1, 22) if n not in (8, 9))))
        self.man_(d, co=("Căn cứ: cột “Ngày” có số 19/21 ngày, 01/12–21/12",), khong=("trong khoảng",))

    def test_cau_hoi(self):
        """Câu hỏi theo 05 kiểu đã duyệt (QĐ986)."""
        hoi = "console.log(JSON.stringify(VAO.v.ds.map(q => cnaTra(VAO.d, q).hoi)))"
        shop = [{"shop": "S3", "ten": "Shop C", "san": "shopee", "tien": "MYR", "ngung": "2026-12-15"}]
        ds = [cau("CH5", 9, ("2025",), kieu="thieu_nam"), cau("CH8", 4, ly="da_ngung", ten_tep="Shop C", tu="2026-12-16", den="2026-12-18", gmv=None, shop=shop), cau("CH14", 9, (1, "theo_o"), tieu_de="GMV")]
        self.assertEqual(ve({"cau": [], "phan": [], "tien_le": {"MYR": 2}}, viec=hoi, ds=ds), ["Ngày trong tệp không ghi năm. Thuộc năm nào?", "Shop C ngừng từ 15/12, tệp có số tới 18/12. Thuộc shop nào?", "Vài ô ở cột GMV có chữ nghìn, triệu. Ghi thế nào?"])

    def test_hang_va_dong(self):
        """02 hàng của Shop A ngày 05/12: tệp có 03 hàng, báo cáo nhận 02 dòng; số trước và sau khi ghi bằng nhau (QĐ983, QĐ991)."""
        lo = self.nap_doc((5, "Shop A", 100, None), (5, "Shop A", None, 2), (6, "Shop A", 70, 1))
        for gon in (False, True):
            t = "\n".join(chu(ve(self.xem(lo), gon)))
            self.assertIn("05/12–06/12 · 03 hàng", t)
            self.assertIn("02 dòng mới", t)
            self.assertNotRegex(t, r"\d dòng(?! mới)|03 dòng")
        self.ghi(lo)
        self.assertIn("Đã ghi 02 dòng lúc", "\n".join(chu(ve(self.xem(lo)))))

    def test_cot_ngoai_bang_hien_dung_cot_dang_hoi(self):
        """CH7 hỏi các cột bên phải bảng: bảng mẫu luôn có cột đang hỏi, kể cả điện thoại chỉ hiện 03 cột; ngày không ngắt dòng (QĐ991 điểm 5)."""
        ds = [cau("CH7", 2, ly="cot", hang=[2, 3], cac_cot=[{"cot": "E", "tieu_de": None}], hang_mau=[{"hang": h, "o_cot": list("ABCDE"), "o": [f"2026-12-1{h}", "Shop A", "100", "5", "77"]} for h in (2, 3)])]
        for gon in (True, False):
            with self.subTest(gon):
                bang, = ve({"cau": [], "phan": []}, gon, viec="console.log(JSON.stringify(VAO.v.ds.map(q => cnaTra(VAO.d, q).bang)))", ds=ds)
                self.assertEqual((bang.count(">77<"), bang.count("white-space:nowrap")), (2, 2), bang)

    def test_bo_hay_giu(self):
        """CH7: 04 câu cùng cách hỏi, nút nêu đúng cái sẽ bỏ hoặc giữ (QĐ991 điểm 5)."""
        viec = "console.log(JSON.stringify(VAO.v.ds.map(q => { const c = cnaTra(VAO.d, q); return [c.hoi, ...['bo', 'ghi'].map(m => c.nut(m)[0])]; })))"
        ds = [cau("CH7", 4, ly=ly, hang=[26, 27], **k) for ly, k in (("ngoai", {}), ("loc", {}), ("cot", {}), ("tong", {"cong": []}))]
        ds[3]["dulieu"]["hang"] = [23]
        self.assertEqual(ve({"cau": [], "phan": []}, viec=viec, ds=ds), [
            ["04 hàng nằm ngoài bảng. Bỏ hay giữ?", "Bỏ 04 hàng", "Giữ 04 hàng"], ["04 hàng có số bị bỏ khi đọc. Bỏ hay giữ?", "Bỏ 04 hàng", "Giữ 04 hàng"],
            ["04 hàng có số ở các cột bên phải bảng. Bỏ hay giữ?", "Bỏ các cột này", "Giữ các cột này"], ["Hàng 23 giống hàng tổng nhưng cộng không khớp. Bỏ hay giữ?", "Bỏ hàng 23", "Giữ hàng 23"]])

    def test_cung_nghia(self):
        """"trùng hết", "trước ngày hiệu lực", "lần khai đầu tiên", "Thuộc ngày nào?" (QĐ991); câu đếm theo shop, ngày vẫn gọi là dòng."""
        viec = "console.log(JSON.stringify(VAO.v.ds.map(q => { const c = cnaTra(VAO.d, q); return [c.hoi, c.phu, c.a, CHU_CNAH.ten[c.ten]]; })))"
        b = [{"ma": "p1", "trang": "T", "vung": [1, 4]}, {"ma": "p2", "trang": "T", "vung": [6, 9]}]
        ds = [cau("CH15", 21, ly="tep", tep_cu=["a.csv"], bang=[], doan=[], dong=[]), cau("CH15", 3, ly="bang", tep_cu=[], bang=b, doan=[], dong=[]), cau("CH10", 4, ten="Shop B", hieuluc_tu="2026-12-05", som_nhat="2026-12-01"), cau("CH6", 6, thieu="ngay")]
        kq = [[y.replace("\u00a0", " ") for y in x] for x in ve({"cau": [], "phan": []}, viec=viec, ds=ds)]
        self.assertEqual([x[0] for x in kq], ["Số liệu trùng hết với tệp đã nạp, chỉ khác ngày. Giữ tệp nào?", "02 bảng trong tệp trùng hết số liệu, chỉ khác ngày. Lấy bảng nào?", "04 hàng của Shop B trước ngày hiệu lực. Ghi theo lần khai đầu tiên?", "06 hàng trống ngày. Thuộc ngày nào?"])
        self.assertEqual([x[1:3] for x in kq[:2]], [["a.csv · 21 dòng giống nhau", "Số liệu trùng hết với tệp đã nạp:"], ["03 dòng", "02 bảng trùng hết số liệu:"]])
        self.assertEqual(kq[2][3], "Trước ngày hiệu lực")

    def test_tien_chua_ghi_duoc(self):
        """Tệp ghi THB: đầu trang, dòng báo, tình trạng phần, chân trang cùng nói "chưa ghi", không nói "chờ" (QĐ985, QĐ991 điểm 4)."""
        d = self.xem(self.nap_doc((1, "Shop A", 10, 1)))
        thb = {"ma": "tien_chua_ghi", "so": 19, "them": {"cac_trang": [], "dong": [{"tien": "THB", "shop": "S2", "ten": "Shop B", "so_dong": 19}]}}
        self.man_(d | {"bao": [thb], "phan": [d["phan"][0] | {"tinhtrang": "khong_ghi"}], "duoc_ghi": False, "so_dong": 0, "so_dong_ghi": 0},
                  co=("Chưa ghi: 19 hàng tiền THB", "19 hàng của Shop B ghi THB. Phần mềm chưa ghi được loại tiền này nên chưa đưa vào báo cáo.", "Chỉ số shop Chưa ghi", "Chưa có dòng nào ghi được", "Chưa ghi: 19 hàng của Shop B, tiền THB"), khong=("Chờ xác nhận", "Để chờ"))

    def test_ten_shop_dai(self):
        """Tên shop ngắn đứng liền 01 dòng, tên dài được xuống dòng trong bảng, nút (QĐ678: không tràn khung)."""
        dai = "Shop A Thời trang Minh Khai Chính hãng"
        self.assertEqual(ve({}, viec="console.log(JSON.stringify(VAO.v.ds.map(cnaTen)))", ds=["Shop A", dai, "", None]), ["Shop\u00a0A", dai, "", ""])
        thang = {"thang": [], "doi": 1, "moi": 0, "giu": 0, "khong_con": 0, "tong": [], "con": 0, "dong": [{"shop": "S1", "ten": dai, "ngay": "2026-12-15", "cot": "gmv", "tien": "MYR", "truoc": 1, "sau": 2}]}
        for gon in (False, True):
            h = ve({"sosanh": thang, "bao": [], "cau": []}, gon, viec="console.log(JSON.stringify(cnaSoSanh(VAO.d, {...cnaV(), gon: VAO.gon})))")
            self.assertIn(f'<tr class="dten"><td colspan="3">{dai} · 15/12' if gon else f"<td>{dai} · 15/12", h)          # điện thoại: tên shop nằm hàng riêng

    def test_lech_o_khung_hep(self):
        """Khung hẹp không có cột Chênh lệch: số chênh là dòng "Lệch" dưới số Sau (QĐ983), ở cả từng dòng lẫn hàng tổng; dòng đang chờ, dòng đổi loại tiền thì không có."""
        dong = lambda ngay, truoc, sau, **k: {"shop": "S1", "ten": "Shop A", "ngay": ngay, "cot": "gmv", "tien": "MYR", "truoc": truoc, "sau": sau} | k
        s = {"thang": [], "doi": 2, "moi": 0, "giu": 0, "khong_con": 0, "tong": [{"cot": "gmv", "tien": "MYR", "truoc": 30000, "sau": 27500}], "con": 0,
             "dong": [dong("2026-12-15", 10000, 7500), dong("2026-12-16", 20000, 20000, tien_sau="VND"), dong("2026-12-17", 500, None, cho=True)]}
        for gon in (False, True):
            h = ve({"sosanh": s, "bao": [], "cau": []}, gon, viec="console.log(JSON.stringify(cnaSoSanh(VAO.d, {...cnaV(), gon: VAO.gon})))").replace("\u00a0", " ")
            self.assertEqual((h.count("Lệch <i>−25,00</i>"), h.count("Lệch <i>"), h.count("<td>−25,00</td>"), "Chênh lệch" in h), (2, 2, 0, False) if gon else (0, 0, 2, True), h)

    def test_giu_so_cu_chi_noi_ve_so_o_lai(self):
        """Tệp cũ hơn: "giữ số cũ" chỉ đi với ngày còn ở báo cáo (`ngoai_khoang`); ngày rời báo cáo (`khong_con`) chỉ ghi "Không còn trong tệp" (QĐ925, QĐ926, QĐ937)."""
        s = {"thang": [], "doi": 0, "moi": 0, "giu": 0, "tong": [], "con": 0, "dong": []}
        cu = {"den_tep": "2026-12-16", "den_truoc": "2026-12-20"}
        for mat, ngoai, cu_hon, co in ((8, 0, cu, ["08 Không còn trong tệp"]), (0, 4, cu, ["04 Không còn trong tệp · giữ số cũ"]), (0, 0, cu, ["0 Không còn trong tệp"]),
                                       (3, 4, cu, ["03 Không còn trong tệp", "04 Không còn trong tệp · giữ số cũ"]), (3, 4, None, ["03 Không còn trong tệp"])):
            with self.subTest(mat=mat, ngoai=ngoai, cu_hon=bool(cu_hon)):
                h = ve({"sosanh": s | {"khong_con": mat, "ngoai_khoang": ngoai, "cu_hon": cu_hon}, "bao": [], "cau": []}, viec="console.log(JSON.stringify(cnaSoSanh(VAO.d, cnaV())))")
                self.assertEqual([re.sub("<[^>]+>", "", re.sub("</b>", " ", y)).replace("\u00a0", " ") for y in re.findall(r"<span><b>.*?</span>", h)][3:], co)

    def test_chu_con_lai(self):
        """14 nhóm chữ cuối của màn 04 (QĐ993)."""
        lay = "console.log(JSON.stringify([cnaC('gTrung', {n: '03'}), cnaC('gCho', {n: '10', m: '05'}), CHU_CNAH.tuanTruoc, CHU_CNAH.tuanSau, CHU_CNA.boP, cnaC('suaT', {n: '03'}), CHU_CNA.suaP, CHU_CNA.doiBc, CHU_CNA.luot, cnaC('hetLuc', {g: '14:00'}), CHU_CNA.choChuP, CHU_CNA.dungNam, cnaC('namDau', {d: '28/12'}), CHU_CNA.tdOp, cnaC('tdCon', {n: '11'}), cnaC('conSua', {n: '01'})]))"
        self.assertEqual(ve({}, viec=lay), ["02 tuần trong tệp trùng 01 tuần trên màn, không ghi 03 hàng", "Chờ xác nhận 10 hàng, số của 05 ngày có thể thiếu", "Lùi 01 tuần", "Tiến 01 tuần", "Số của tệp này không tính vào báo cáo. Bản gốc vẫn giữ.",
            "03 số sửa tay khác số trong tệp", "Đang giữ số sửa tay.", "Bố cục tệp đã đổi, AI đang đọc lại", "Đang chờ tới lượt đọc", "Gói AI dùng lại được lúc 14:00.", "Bố cục này gặp lần đầu. Bản gốc đã lưu, chưa ghi số liệu nào.",
            "Dùng năm này", "Năm của ngày đầu tiên, 28/12", "Phần này cần hiểu thế nào?", "Còn 11 hàng chưa rõ, vẫn chờ xác nhận.", "Còn 01 chỗ sửa chưa áp dụng"])

    def test_so_cac_ngay_lon_hon_tong(self):   # QĐ1009
        self.assertEqual(ve({}, viec="console.log(JSON.stringify(cnaC('dcHon', {s: 'Shop C', a: '20', b: '30', t: CHU_CNA.nThang})))"), "Shop C mới có số 20/30 ngày, cộng lại đã lớn hơn tổng tháng. Báo cáo dùng tổng các ngày.")

    def test_so_sua_tay_khac_tep(self):
        """Tệp nạp lại khác số đã sửa tay: dưới bảng 02 số có nút "Sửa cách hiểu", mở đúng ô gõ của phần ghi vào Chỉ số shop (QĐ1003)."""
        d = self.xem(self.hai_cot())
        bao = {"ma": "sua_tay_khac", "so": 1, "them": {"dong": [{"shop": "S1", "ten": "Shop A", "ngay": "2026-12-04", "cot": "so_don", "tien": None, "sua_tay": 25, "tep": 27}]}}
        ss = {"doi": 0, "moi": 0, "giu": 1, "khong_con": 0, "tong": [], "con": 0, "dong": []}
        k, = {cau_ for cau_ in ve(d, viec="console.log(JSON.stringify(cnaGopPhan(VAO.d.phan.filter(p => p.ghi_vao === 'chiso_shop')).map(cnaKhPhan)))")}
        for gon in (False, True):
            h = ve(d | {"bao": [bao], "sosanh": ss}, gon, viec="console.log(JSON.stringify(cnaSoSanh(VAO.d, {...cnaV(), gon: VAO.gon})))")
            the = h.split('<div class="the cna-b">')[0]
            self.assertIn("01 số sửa tay khác số trong tệp", " ".join(chu(the)))
            self.assertRegex(the, rf'</table><button type="button" class="btn-chu cna-ssh" data-cna-suaden="{k}">.*Sửa.cách.hiểu</button>')
            self.assertEqual(h.count("data-cna-suaden"), 1)
        h = ve(d | {"bao": [], "sosanh": ss}, viec="console.log(JSON.stringify(cnaSoSanh(VAO.d, cnaV())))")
        self.assertNotIn("data-cna-suaden", h)

    def test_cho_chu_xac_nhan(self):
        """Tài khoản không có quyền khai shop, công ty: chân trang nói rõ đang vướng gì; bố cục mới giữ câu cũ (QĐ1006)."""
        viec = "console.log(JSON.stringify(VAO.v.ds.map(cau => cnaChan({}, {trangthai: 'cho_xacnhan', cau, phan: [], bao: []}, cnaV()))))"
        la = cau("CH8", 3, ("shop",), "ten_la", ten_tep="Shop Mới", shop=[{"ma": "S1", "ten": "Shop A"}])
        ct = cau("CH9", 3, ("de_cho",), shop=[{"ma": "S3", "ten": "Shop C"}], ten_tep="C cua tep")
        t = [" ".join(chu(h.replace("<em>", " "))) for h in ve({}, viec=viec, ds=[[], [la], [ct], [la | {"con_lai": 0, "traloi": {"chon": "S1", "them": None}}, ct]])]
        self.assertEqual(t, ["Chờ tài khoản Chủ xác nhận " + x + " Bản gốc đã lưu, chưa ghi số liệu nào." for x in ("Bố cục này gặp lần đầu.", "Tài khoản này chưa có quyền chọn shop cho “Shop Mới”.", *["Tài khoản này chưa có quyền khai công ty cho Shop C."] * 2)])

    def test_hop_khong_loai_bo_duoc(self):
        """Hộp "Không loại bỏ được": 02 nút viền thường; các hộp xác nhận khác vẫn có nút xanh (QĐ1006)."""
        ham = re.search(r"^function xacnhan\(.*?^  \$\('#xn-nut'\).*?\}\n", APP, re.S | re.M).group(0)
        viec = """const goi = [], xacnhan = (...a) => goi.push(a), o = {'#h-xacnhan .hop-dau svg': null}, lay = k => k in o ? o[k] : o[k] = {}, lop = [], that = new Function('$', 'ICON', 'icoMau', 'D', 'mo', VAO.v.ham + ' return xacnhan;')(lay, {}, () => '', {}, () => {});
CNA.v = cnaV(); CNA.d = {da_ghi: {loaibo_duoc: false}, theo_shop: []}; cnaHoiBo(); CNA.d = {da_ghi: {loaibo_duoc: true, so_dong: 1}, theo_shop: []}; cnaHoiBo();
for (const a of goi) { that(...a); lop.push([lay('#xn-nut').textContent, lay('#xn-nut').className]); } console.log(JSON.stringify(lop))"""
        self.assertEqual(ve({}, viec=viec, ham=ham), [["Ghi lại số này", "btn btn-phu"], ["Loại bỏ", "btn btn-chinh"]])

    def test_dong_bao(self):
        """Dòng báo dưới "Các phần trong tệp" (QĐ988)."""
        d = self.xem(self.hai_cot())
        self.man_(d | {"bao": [{"ma": "khong_cong", "so": 3, "them": {}}, {"ma": "cau_go_bo", "so": 3, "them": {}}, {"ma": "ngay_trong", "so": 3, "them": {"dong": [{"ten": "Shop A", "shop": "S1", "ngay": f"2026-12-{n:02d}", "tep": "So_Thang12.xlsx"} for n in (8, 9, 10)]}}]},
                  co=("Ngày có nhiều hàng: 03 dòng để trống điểm shop, số KOC vì các hàng khác nhau", "03 câu trả lời không còn dùng được vì tệp đọc lại khác trước", "03 ngày sẽ hết số:", ". Ghi lại tệp So_Thang12.xlsx để có số."))

    def test_huy_lon_hon_gmv(self):
        a, b = self.kl(self.ai_tra(cau("CH11", 3, ly="huy_qua_gmv", ten="Shop B"), "dung"))[0]
        self.assertEqual((a, b), ("03 hàng có hủy, hoàn lớn hơn GMV:", "ghi đúng số trong tệp"))      # QĐ991
