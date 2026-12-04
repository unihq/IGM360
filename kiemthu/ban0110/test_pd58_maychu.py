"""Bài kiểm 0.11.0 P16 T7-03 – PD58 phía máy chủ [DL]: cảm xúc (A25), nút chọn nhanh (khối ẩn), giờ trong câu gửi AI
(QĐ434, QĐ636; BV #17, #20, #21; CDA phiếu 23 mục 38.2 L-P16-8, L-P16-9, 38.4 điểm 1–2; CPO H-P16-1-TL; Tasklist cụm ⑦ T7-03).

- A25 `trochuyen.cam_xuc(tin_id, nguoidung_id, bieutuong, ma_gui)`: 06 cảm xúc như mã gốc `dashboard/reactions.js` 35–42 (like,
  love, haha, wow, sad, angry) hoặc None (bỏ); H21 01 dòng / người / tin, bỏ = `bieutuong` trống (giữ dòng); `id` dòng = mã gửi
  gần nhất. Trong `BEGIN IMMEDIATE`: mã là `id` của dòng khác (khác tin / khác người) → TrungMaGui (409); chưa có dòng → INSERT;
  `id` == mã → gửi lại: trả trạng thái hiện tại, 0 ghi; mã khác → UPDATE. Chỉ tin `ai` của cuộc mình (cuộc Đã xóa / tin người dùng /
  người khác → 404); giá trị ngoài 06, mã sai dạng `[0-9A-Za-z_-]{16,40}` → 400. `ghichu` trống. `xem` trả `camxuc` của người xem.
- Khối `<!--IGM360_CHONNHANH [json]-->` (F04 CDA) bỏ khỏi chữ lưu – cả khối hở khi dừng (L-P16-9), cả `-->` giả trong lựa chọn;
  lựa chọn lưu ở H08 `phu.chon_nhanh` (≤ 04 chuỗi, gộp khoảng trắng, ≤ 40 ký tự; JSON hỏng → không có khóa).
- Dòng giờ đầu câu gửi AI theo múi người dùng chọn (QĐ636), định dạng như mã gốc `server/main.py` 37093, 37107–37108:
  "{Thứ}, dd/mm/YYYY HH:MM ({tên múi}, UTC±hh:mm)".
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import re
import threading
from datetime import datetime
from unittest import mock

from kiemthu.ban0110.test_p14_maychu import H, NenP14, gio
from kiemthu.ban087.test_n0_luot import TL, Nen
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, loidan, luot, trochuyen

SAU = ("like", "love", "haha", "wow", "sad", "angry")
THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")


class NenCX(NenP14):
    def bot(self, sql, *ts):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute(sql, ts).fetchall()
        finally:
            cn.close()

    def cuoc_ai(self, ng=None):
        ht = self.cuoc("Cuộc cảm xúc", ng=ng)
        t = self.tin(ht, "Câu hỏi")
        return ht, t, self.tin(ht, "Trả lời", "ai", tra_loi_cho=t)

    def bot_ghi(self, sql, ts=()):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute(sql, ts)
            cn.commit()
        finally:
            cn.close()

    def h21(self):
        return self.bot("SELECT id, tinnhan_id, nguoidung_id, bieutuong, ghichu FROM tinnhan_camxuc ORDER BY rowid")


class KiemPD58CamXuc(NenCX):
    def test_pd58_camxuc(self):
        ht, _t, a = self.cuoc_ai()
        m1, m2, m3, m4 = (maso.tao() for _ in range(4))
        self.assertEqual(trochuyen.cam_xuc(a, self.ng, "like", m1, self.dl), {"bieutuong": "like"})
        self.assertEqual(self.h21(), [(m1, a, self.ng, "like", None)])
        self.assertEqual(trochuyen.cam_xuc(a, self.ng, "love", m1, self.dl), {"bieutuong": "like"})   # gửi lại cùng mã: 0 ghi
        self.assertEqual(self.h21(), [(m1, a, self.ng, "like", None)])
        tao = self.bot("SELECT tao_luc FROM tinnhan_camxuc")[0][0]
        self.bot_ghi("UPDATE tinnhan_camxuc SET ghichu = 'ly do', trangthai_xuly = 'moi' WHERE id = ?", (m1,))   # cột 0.14.0 (giả)
        self.assertEqual(trochuyen.cam_xuc(a, self.ng, "love", m2, self.dl), {"bieutuong": "love"})   # đổi: chép sang id mới
        self.assertEqual(self.h21(), [(m2, a, self.ng, "love", "ly do")])                               # giữ ghichu, 01 dòng
        self.assertEqual(self.bot("SELECT tao_luc, trangthai_xuly FROM tinnhan_camxuc"), [(tao, "moi")])   # giữ tao_luc + cột khác
        self.bot_ghi("UPDATE tinnhan_camxuc SET ghichu = NULL, trangthai_xuly = NULL WHERE id = ?", (m2,))
        self.assertEqual(trochuyen.cam_xuc(a, self.ng, None, m3, self.dl), {"bieutuong": None})       # bỏ = trống, giữ dòng
        self.assertEqual(self.h21(), [(m3, a, self.ng, None, None)])
        self.assertIsNone(next(t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if t["id"] == a).get("camxuc"))
        trochuyen.cam_xuc(a, self.ng, "wow", m4, self.dl)
        tin = {t["id"]: t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"]}
        self.assertEqual((tin[a].get("camxuc"), tin[_t].get("camxuc")), ("wow", None))                # tải lại vẫn thấy
        for v in SAU:
            self.assertEqual(trochuyen.cam_xuc(a, self.ng, v, maso.tao(), self.dl), {"bieutuong": v})
        self.assertEqual(len(self.h21()), 1)

    def test_pd58_camxuc_tu_choi(self):
        """400 (giá trị ngoài 06, mã sai dạng) · 404 (tin người dùng, người khác, không có, cuộc Đã xóa) · 409 (L-P16-8)."""
        ht, t, a = self.cuoc_ai()
        a2 = self.tin(ht, "Trả lời 02", "ai", tra_loi_cho=t)
        m1 = maso.tao()
        trochuyen.cam_xuc(a, self.ng, "like", m1, self.dl)
        truoc = self.h21()
        for v, m in (("ok", maso.tao()), ("👍", maso.tao()), ("like", "ngan"), ("like", "a" * 41), ("like", "co dau cach 1234567"),
                     ("like", None)):
            with self.assertRaises(ValueError):
                trochuyen.cam_xuc(a, self.ng, v, m, self.dl)
        for tin, ng in ((t, self.ng), (a, maso.tao()), ("khong-co", self.ng)):
            with self.assertRaises(LookupError):
                trochuyen.cam_xuc(tin, ng, "like", maso.tao(), self.dl)
        with self.assertRaises(trochuyen.TrungMaGui):
            trochuyen.cam_xuc(a2, self.ng, "like", m1, self.dl)                                         # cùng mã, khác tin
        ng2 = maso.tao()
        _h, _t2, b = self.cuoc_ai(ng2)
        with self.assertRaises(trochuyen.TrungMaGui):
            trochuyen.cam_xuc(b, ng2, "like", m1, self.dl)                                              # cùng mã, khác người
        self.assertEqual(self.h21(), truoc)
        self.dat(ht, trangthai="daxoa", xoa_luc=gio(60))
        with self.assertRaises(LookupError):
            trochuyen.cam_xuc(a, self.ng, "love", maso.tao(), self.dl)
        self.assertEqual(self.h21(), truoc)

    def test_pd58_camxuc_dong_thoi(self):
        """06 lần bấm cùng lúc, mỗi lần 01 mã + 01 cảm xúc khác nhau → đúng 01 dòng H21, giá trị thuộc 06."""
        _h, _t, a = self.cuoc_ai()
        loi = []

        def bam(v):
            try:
                trochuyen.cam_xuc(a, self.ng, v, maso.tao(), self.dl)
            except Exception as e:  # noqa: BLE001
                loi.append(e)
        ds = [threading.Thread(target=bam, args=(v,)) for v in SAU]
        for x in ds:
            x.start()
        for x in ds:
            x.join(20)
        self.assertEqual(loi, [])
        h = self.h21()
        self.assertEqual(len(h), 1)
        self.assertIn(h[0][3], SAU)

    def test_pd58_a25_duong_that(self):
        """Hợp đồng 02 đầu A25: body {bieutuong, ma_gui} → 200 {"bieutuong": …} · 400 · 404 · 409; POST qua `can_dang_nhap`."""
        ht, t, a = self.cuoc_ai()
        a2 = self.tin(ht, "Trả lời 02", "ai", tra_loi_cho=t)
        c, m = self.khach(), maso.tao()
        r = c.post(f"/api/trochuyen/tin/{a}/camxuc", json={"bieutuong": "haha", "ma_gui": m}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"bieutuong": "haha"}))
        m = maso.tao()   # mã gần nhất = id dòng H21 của tin a
        r = c.post(f"/api/trochuyen/tin/{a}/camxuc", json={"bieutuong": None, "ma_gui": m}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"bieutuong": None}))
        self.assertEqual(c.post(f"/api/trochuyen/tin/{a}/camxuc", json={"bieutuong": "x", "ma_gui": maso.tao()},
                                headers=H).status_code, 400)
        self.assertEqual(c.post(f"/api/trochuyen/tin/{t}/camxuc", json={"bieutuong": "like", "ma_gui": maso.tao()},
                                headers=H).status_code, 404)
        self.assertEqual(self.khach(maso.tao()).post(f"/api/trochuyen/tin/{a}/camxuc", json={"bieutuong": "like",
                         "ma_gui": maso.tao()}, headers=H).status_code, 404)
        c = self.khach()
        self.assertEqual(c.post(f"/api/trochuyen/tin/{a2}/camxuc", json={"bieutuong": "like", "ma_gui": m},
                                headers=H).status_code, 409)
        self.assertEqual([x[3] for x in self.h21()], [None])
        from maychu.web import api
        rt = next(x for x in api.router.routes if getattr(x, "path", "").endswith("/trochuyen/tin/{tin_id}/camxuc"))
        self.assertEqual(rt.methods, {"POST"})
        self.assertIn(api.can_dang_nhap, [x.call for x in rt.dependant.dependencies])


def M(ds, nhan="", cau_hoi=""):
    """Khung `phu.chon_nhanh` (CDA phiếu 23 mục 45, CPO chốt B): {nhãn, câu hỏi, lựa chọn}; khối mảng kiểu cũ → nhãn, câu hỏi rỗng."""
    return {"nhan": nhan, "cau_hoi": cau_hoi, "lua_chon": ds}


class KiemPD58ChonNhanh(NenCX):
    def test_pd58_chonnhanh_tach(self):
        k = "<!--IGM360_CHONNHANH "
        ca = [
            ("Trả lời", ("Trả lời", None)),                                                      # không có khối
            (f'Trả lời\n\n{k}["Có", "Không"]-->', ("Trả lời", M(["Có", "Không"]))),
            (f'Trả lời\n{k}["1", "2", "3", "4", "5"]-->\n', ("Trả lời", M(["1", "2", "3", "4"]))),   # > 04 → 04
            (f'Trả lời {k}["  a   b  ", "", 7, "' + "x" * 45 + '"]-->', ("Trả lời", M(["a b", "x" * 40]))),
            (f'Trả lời\n{k}["a-->b", "c"]-->', ("Trả lời", M(["a-->b", "c"]))),                     # "-->" giả trong lựa chọn
            (f'Trả lời\n{k}["a", -->', ("Trả lời", None)),                                         # JSON hỏng
            (f'Trả lời\n{k}["a", "b"', ("Trả lời", None)),                                         # khối hở (dừng giữa khối)
            (f'Trả lời\n{k}', ("Trả lời", None)),
            (f'Trả lời\n{k}{{"a": 1}}-->', ("Trả lời", None)),                                     # đối tượng thiếu lua_chon
            (f'Trả lời\n{k}[]-->', ("Trả lời", None)),
            # SUA-C7A-1 (QA LUOTA-C7A, CPO chốt; CDA 38.4 (2) "bỏ khối khỏi noidung"): JSON hỏng mà có "-->" → chỉ bỏ đúng khối,
            # giữ chữ phía sau; khối hỏng 0 lựa chọn, khối hợp lệ khác vẫn lấy
            (f'Trước\n{k}["a", --> Sau khối', ("Trước\n Sau khối", None)),
            (f'Trước {k}["a"] rác --> Sau', ("Trước  Sau", None)),                                # JSON đúng nhưng rác trước "-->"
            (f'A {k}["x", --> B {k}["Có"]--> C', ("A  B  C", M(["Có"]))),
            (f'A {k}["x", --> B {k}["y"', ("A  B", None)),                                        # khối sau hở → bỏ tới hết chữ
            (f'A {k}["a-->b"] rác -->Sau', ("A Sau", None)),                                      # CDA mục 44 NÊN 1: "-->" trong lựa chọn + rác
        ]
        for vao, ra in ca:
            self.assertEqual(trochuyen._tach_chon_nhanh(vao), ra, vao)

    def test_pd58_chonnhanh_mau_xau(self):
        """CDA mục 44 NÊN 2 (CPO NEN-44, cùng mức "mẫu xấu < 1 giây" của T7-04): 20.000 khối hỏng + 400.000 ký tự; 20.000 khối đúng."""
        import time
        k = "<!--IGM360_CHONNHANH "
        for vao in ((k + '["a", -->x\n') * 20000 + "y\n" * 200000, (k + '["Có"]-->x\n') * 20000 + "y\n" * 200000):
            t = time.perf_counter()
            chu, ds = trochuyen._tach_chon_nhanh(vao)
            self.assertLess(time.perf_counter() - t, 1.0)
            self.assertEqual(chu.count("x"), 20000)


class KiemPD58ChonNhanhKhung(NenCX):
    """T7-07 cụm d – CDA phiếu 23 mục 45 (CPO chốt B; chữ duyệt '10' "{NHÃN} {câu hỏi}"): khối {nhan, cau_hoi, lua_chon}. Bài (a)–(g);
    lưu H08 ở KiemPD58ChonNhanhLuot; (h) ở test_pd58_giaodien; (i) = test_pd58_chonnhanh_tach + _mau_xau giữ xanh."""
    K = "<!--IGM360_CHONNHANH "

    def tach(self, khoi, sau="-->"):
        return trochuyen._tach_chon_nhanh("Trả lời\n\n" + self.K + khoi + sau)

    def test_pd58_cn_a_du_ba_khoa(self):
        self.assertEqual(self.tach('{"nhan": "ĐỊA ĐIỂM", "cau_hoi": "Bạn muốn xem nơi nào?", "lua_chon": ["Hà Nội", "Đà Nẵng"]}'),
                         ("Trả lời", M(["Hà Nội", "Đà Nẵng"], "ĐỊA ĐIỂM", "Bạn muốn xem nơi nào?")))

    def test_pd58_cn_b_cat_tran(self):
        _, o = self.tach(json.dumps({"nhan": "N" * 30, "cau_hoi": "C" * 300, "lua_chon": ["L" * 50]}, ensure_ascii=False))
        self.assertEqual((o["nhan"], o["cau_hoi"], o["lua_chon"]), ("N" * 20, "C" * 200, ["L" * 40]))
        self.assertEqual((trochuyen.CN_NHAN, trochuyen.CN_CAU, trochuyen.CN_DAI, trochuyen.CN_SO), (20, 200, 40, 4))
        _, o = self.tach(r'{"nhan": "  ĐỊA \n  ĐIỂM ", "cau_hoi": "a\t\tb", "lua_chon": ["x"]}')   # gộp khoảng trắng
        self.assertEqual((o["nhan"], o["cau_hoi"]), ("ĐỊA ĐIỂM", "a b"))

    def test_pd58_cn_c_mang_kieu_cu(self):
        self.assertEqual(self.tach('["Có", "Không"]'), ("Trả lời", M(["Có", "Không"])))

    def test_pd58_cn_d_thieu_lua_chon(self):
        for khoi in ('{"nhan": "A", "cau_hoi": "B"}', '{"nhan": "A", "lua_chon": []}', '{"lua_chon": [1, 2, null]}',
                     '{"lua_chon": ["", "   "]}', '{"lua_chon": "Có"}', '"chuỗi"', "12", "null"):
            self.assertEqual(self.tach(khoi), ("Trả lời", None), khoi)                           # chữ vẫn bỏ khối, 0 khóa
        self.assertEqual(self.tach('{"nhan": "A"', sau=""), ("Trả lời", None))                  # khối hở

    def test_pd58_cn_e_sai_kieu(self):
        _, o = self.tach('{"nhan": 5, "cau_hoi": ["x"], "lua_chon": ["Có"], "la": "bỏ", "desc": 1}')
        self.assertEqual(o, M(["Có"]))                                                           # khóa lạ bỏ, không lưu

    def test_pd58_cn_f_dau_dong_trong_cau_hoi(self):
        self.assertEqual(trochuyen._tach_chon_nhanh(
            'Đầu ' + self.K + '{"nhan": "A-->", "cau_hoi": "x --> y", "lua_chon": ["a-->b"]}--> Sau'),
            ("Đầu  Sau", M(["a-->b"], "A-->", "x --> y")))

    def test_pd58_cn_g_ky_tu_dao_chieu(self):
        _, o = self.tach(json.dumps({"nhan": "AB‮C‏D", "cau_hoi": "x\u0007y⁦z", "lua_chon": ["m‮n"]}))
        self.assertEqual(o, M(["m n"], "AB C D", "x y z"))

    def test_pd58_cn_khoi_hop_le_cuoi(self):
        chu, o = trochuyen._tach_chon_nhanh('A ' + self.K + '{"nhan": "1", "lua_chon": ["x"]}--> B ' + self.K
                                            + '["y"]--> C ' + self.K + '{"nhan": "3"}-->')
        self.assertEqual((chu, o), ("A  B  C", M(["y"])))   # khối cuối 0 lựa chọn → giữ khối hợp lệ cuối


class KiemPD58CauDan(NenCX):
    def test_pd58_cau_dan_chonnhanh(self):
        """CPO T703-HOI-TL (QĐ434, BV #21; mã gốc `server/background_prompt.py` 75–80): câu dặn AI xuất khối chọn nhanh nằm ở
        phần cố định của lượt TRÒ CHUYỆN, ngay sau K19 (giữ từng byte giữa các lượt); việc khác không có."""
        dan = loidan.CHU_DAN_CHONNHANH
        self.assertIn('<!--IGM360_CHONNHANH {"nhan": ', dan)
        # CPO T707-D-DAN (QĐ723; CDA 45.1 ghi chú): ví dụ nhãn trung tính – không còn "ĐỊA ĐIỂM" (AI dễ lặp); dài thêm ≤ 150 ký tự so với
        # câu dặn T7-03 (356 ký tự); vẫn nói trần nhãn 20, câu hỏi 200, lựa chọn 40
        self.assertNotIn("ĐỊA ĐIỂM", dan)
        self.assertIn('"nhan": "<nhãn 02–04 tiếng theo nội dung câu hỏi>"', dan)
        self.assertLessEqual(len(dan) - 356, 150)
        for tran in ("tối đa 20 ký tự", "tối đa 200 ký tự", "tối đa 40 ký tự"):
            self.assertIn(tran, dan)
        self.assertEqual(loidan.CHU_DAN_TC, loidan.CHU_DAN_KYNANG + "\n\n" + dan)
        cd = loidan.ghep("trochuyen", None, self.dl)["codinh"]
        self.assertEqual(cd.count(dan), 1)
        self.assertEqual(cd.index(dan), cd.index(loidan.CHU_DAN_KYNANG) + len(loidan.CHU_DAN_KYNANG) + 2)
        self.assertEqual(cd, loidan.ghep("trochuyen", None, self.dl)["codinh"])
        for viec in (None, "bot", "viecnen"):
            self.assertNotIn("IGM360_CHONNHANH", loidan.ghep(viec, None, self.dl)["codinh"])


class KiemPD58ChonNhanhLuot(Nen):
    def chay(self, chu=None, dung_chu=None):
        vao = threading.Event()

        def goi(cau, **k):
            if dung_chu is None:
                return dict(TL, chu=chu)
            n = congai._NGHE.get()
            n.them_chu(dung_chu)
            vao.set()
            n.dung.wait(10)
            raise congai.DaDung()
        self.enterContext(mock.patch.object(congai, "goi", side_effect=goi))
        kq = trochuyen.bat_luot(None, self.ng, "Câu 01", self.dl)
        if dung_chu is not None:
            self.assertTrue(vao.wait(5))
            luot.dung(kq["luot_id"], self.ng)
        self.cho_xong(kq["luot_id"])
        return kq["hoithoai_id"]

    def test_pd58_chonnhanh(self):
        ht = self.chay('Chọn một hướng.\n\n<!--IGM360_CHONNHANH ["Làm tiếp", "Dừng lại khoảnhkhắcđộcnhất"]-->')
        ai = [t for t in self.tin() if t[1] == "ai"]
        self.assertEqual([t[2] for t in ai], ["Chọn một hướng."])                                # chữ lưu 0 khối ẩn
        tin = [t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if t["vai"] == "ai"]
        self.assertEqual(tin[0]["phu"]["chon_nhanh"], M(["Làm tiếp", "Dừng lại khoảnhkhắcđộcnhất"]))  # tải lại vẫn có
        self.assertEqual(self.sql("Bot", "SELECT COUNT(*) FROM tinnhan_tim WHERE tinnhan_tim MATCH 'khoảnhkhắcđộcnhất'"), [(0,)])
        self.assertEqual(self.sql("Bot", "SELECT COUNT(*) FROM tinnhan WHERE noidung LIKE '%IGM360_%'"), [(0,)])

    def test_pd58_chonnhanh_khung_moi(self):
        """T7-07 cụm d (CDA mục 45): đường thật bat_luot → H08 `phu_json` lưu đúng 03 khóa (khóa lạ bỏ); chữ lưu, chỉ mục tìm chữ 0 khối."""
        ht = self.chay('Chọn hướng.\n\n<!--IGM360_CHONNHANH {"nhan": "HƯỚNG LÀM", "cau_hoi": "Làm gì tiếp nhỉ?",'
                       ' "lua_chon": ["Tiếp tục", "Dừng"], "khac": 1}-->')
        tin = [t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if t["vai"] == "ai"]
        self.assertEqual((tin[0]["noidung"], tin[0]["phu"]["chon_nhanh"]), ("Chọn hướng.", M(["Tiếp tục", "Dừng"], "HƯỚNG LÀM", "Làm gì tiếp nhỉ?")))
        self.assertEqual(self.sql("Bot", "SELECT COUNT(*) FROM tinnhan WHERE noidung LIKE '%IGM360_%' OR noidung LIKE '%nhỉ%'"), [(0,)])

    def test_pd58_chonnhanh_dung_giua_khoi(self):
        """L-P16-9: bấm Dừng khi khối đang hở → phần chữ đã có lưu sạch, không có khóa `chon_nhanh`."""
        self.chay(dung_chu='Phần đầu\n\n<!--IGM360_CHONNHANH ["Làm tiếp", "Dừ')
        ai = [t for t in self.tin() if t[1] == "ai"]
        self.assertEqual([(t[2], t[3]) for t in ai], [("Phần đầu", "dung")])
        self.assertNotIn("chon_nhanh", ai[0][5] or "")


class KiemPD58Gio(Nen):
    def test_pd58_gio_muigio(self):
        """QĐ636 + định dạng mã gốc: thứ, ngày, giờ theo múi chọn ở Cài đặt; nhãn có tên múi + độ lệch; đổi múi → đổi theo."""
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        from maychu.dulieu import muigio
        from maychu.hethong.caidat import thongso
        khuon = re.compile(r"Ngày giờ hiện tại: (Thứ (?:Hai|Ba|Tư|Năm|Sáu|Bảy)|Chủ Nhật), (\d\d/\d\d/\d{4} \d\d:\d\d)"
                           r" \(([A-Za-z_]+/[A-Za-z_/+-]+), (UTC[+-]\d\d:\d\d)\)")
        muigio.xoa_dem()
        self.addCleanup(muigio.xoa_dem)
        try:
            tokyo = ZoneInfo("Asia/Tokyo")
            ZoneInfo("Asia/Ho_Chi_Minh")
        except ZoneInfoNotFoundError:   # Windows chưa cài cơ sở múi giờ – máy GitHub (Linux) chạy thật
            self.skipTest("không có cơ sở múi giờ")
        m = khuon.fullmatch(loidan.dong_ngay_gio(self.dl))
        self.assertEqual(m.group(3, 4), ("Asia/Ho_Chi_Minh", "UTC+07:00"))
        self.assertNotIn("loi", thongso.doi_muigio(muigio.TEN, "Asia/Tokyo", "hethong", self.dl))
        truoc = datetime.now(tokyo)
        m = khuon.fullmatch(loidan.dong_ngay_gio(self.dl))
        sau = datetime.now(tokyo)
        self.assertEqual(m.group(3, 4), ("Asia/Tokyo", "UTC+09:00"))
        self.assertIn((m.group(1), m.group(2)), {(THU[x.weekday()], x.strftime("%d/%m/%Y %H:%M")) for x in (truoc, sau)})
        # đường gửi thật (dòng đi riêng ở đầu tin, cả Claude / Codex / khóa API) – test_p3_xungho_loidan.test_pd11_ba_duong


if __name__ == "__main__":
    import unittest
    unittest.main()
