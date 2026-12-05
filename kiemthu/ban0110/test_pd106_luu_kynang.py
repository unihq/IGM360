"""Bài kiểm 0.11.0 P21 – T4-04 [DL] (PD106, PD108, PD115; QĐ711 (1), QĐ712, QĐ637, QĐ641 (17), QĐ645 (14); D1, D6; CPO
N-C4a-4, BDK-C4 (e)) + T4-06 [DL] (PD110; A40–A42; QA F5; K12, K13, K17, K18).

- Lưu: kiểm hạn `het_han` TRƯỚC mọi bước (410); kiểm khuôn lại (422); nâng cấp so `phienban` + băm thân gốc với bản đang dùng
  → khác thì 409 + K13, 0 dòng G13; G13 `nguon` 'vietmoi' (tạo mới) / 'caitien' (nâng cấp), bản cũ đóng `hieuluc_den`, "Trả về
  bản N" chạy được; trùng bản đang dùng → 0 bản mới + chữ QĐ641 (17); bấm 02 lần song song → đúng 01 bản; F04
  `luu_tu_trochuyen` '<ma>@<bản>' 0 chuỗi thân; tin kết quả ghi THÊM + nhắc QĐ645 (14).
- Từ chối: xóa tệp, tin 'tuchoi', F04 `tuchoi_tu_trochuyen` '<ma>', 0 đổi G13; Lưu sau Từ chối → 404.
- PD115 (CDA QD712-DL): 31 phút vẫn lưu; 72 giờ + 01 phút → dọn + 410; 'man27' 31 phút → 410 (PD40 giữ); bản đang dùng đổi → 409.
- A40–A42: 401 / 403 / 404 / 409 / 410 / 422 đúng bảng; cuộc người khác → 404 (không lộ có tồn tại); 404 = K18.
CLI giả, 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import hashlib
import json
import threading
import time
from unittest import mock

from kiemthu.ban0110.khung_p13 import TRA, NenP13
from kiemthu.ban0110.khung_p7 import tep_kynang
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import kynang, loidan, quytac, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from maychu.hethong.mohinh import nangcli

DAU = "Bước riêng-thân-zq7"
H = {"X-IGM360": "1"}
# Chữ TẠM P21-CHU – CDO Danhsach_Chu_Tam_0110 mục 1g cột A (bỏ dấu đậm của bản vẽ), chờ anh chốt (QĐ648)
K12 = "Đề xuất đã hết hạn (quá 03 ngày) và đã xóa · nhờ AI soạn lại nếu vẫn cần."
K13 = "Chưa lưu: kỹ năng {tên} đã có bản {n} mới hơn từ lúc AI soạn · nhờ AI soạn lại trên bản đang dùng."
K17 = "Chỉ tài khoản Chủ lưu kỹ năng."
K18 = "Đề xuất này không còn (đã lưu, đã từ chối hoặc đã xóa) · tải lại cuộc trò chuyện để xem trạng thái mới."
K10 = "Đã lưu kỹ năng {tên} – bản {n}. AI dùng từ lượt sau."
QD645_14 = "Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc."


def khoi(ma="soan-thu", ten="Soạn thử", than=None, **kw):
    return "````igm360-kynang\n" + tep_kynang(ma=ma, ten=ten, than=than or f"# Soạn thử\n\n{DAU}.\n", **kw) + "````"


class NenLuu(NenP13):
    def setUp(self):
        self.enterContext(mock.patch.object(nangcli, "ban_trong_goi", return_value=None))   # SUA-MOC-AI (CPO cách A): móc GOI_AI_THAT – không chạy `claude --version` thật (nangcli.ban_trong_goi gọi tên trần); đặt trước mọi lần dm.danh_sach
        super().setUp()
        self.nguon_claude()
        dm.danh_sach()

    def de_xuat(self, chu, ht=None) -> tuple[str, str]:
        with self.cli_gia(claude=lambda *a, **k: {**TRA, "chu": chu}):
            kq = trochuyen.gui(ht, self.ng, "Tạo giúp kỹ năng", self.dl)
        return kq["hoithoai_id"], kq["tra_loi"]["tin_them"]["phu"]["ma_dx"]

    def g13(self, ma) -> list:
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return [dict(zip(("phienban", "hieuluc_den", "nguon", "noidung"), r)) for r in cn.execute(
                "SELECT phienban, hieuluc_den, nguon, noidung FROM kynang WHERE ma = ? ORDER BY phienban", (ma,))]
        finally:
            cn.close()

    def f04(self) -> list:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'kynang' ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def tai(self, **kw):
        kq = kynang.tai_len(tep_kynang(**kw).encode("utf-8"), self.ng, self.dl)
        self.assertNotIn("loi", kq, kq)
        return kq

    def tep(self, ma_dx):
        return kynang.thumuc_dx_kynang(self.dl) / f"{ma_dx}.json"

    def dat_tuoi(self, ma_dx, giay):
        """Đổi giờ tạo / hết hạn của tệp đề xuất như thể đã tạo `giay` giây trước (giờ giả, 0 chờ thật)."""
        from maychu.dulieu import muigio
        p = self.tep(ma_dx)
        d = json.loads(p.read_text(encoding="utf-8"))
        t = time.time() - giay
        d["tao_luc"], d["het_han"] = muigio.tu_so_giay(t), muigio.tu_so_giay(t + kynang.HAN_DX_KN)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def ket(self, ht) -> list:
        return [t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if (t.get("phu") or {}).get("loai") == "ket_dexuat_kynang"]

    def trang(self, ht) -> list:
        return [t["dxk"]["trangthai"] for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if "dxk" in t]

    def khach(self, nguoi=None, vaitro="chu", dang_nhap=True):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        if dang_nhap:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
                "nguoidung_id": nguoi or self.ng, "phien_id": "p1", "vaitro": vaitro, "het_luc": "2026-12-29T10:00:00+07:00"}
        else:
            khoidong.app.dependency_overrides.pop(api.can_dang_nhap, None)
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)


class KiemPD106(NenLuu):
    def test_pd106_luu_kynang_a_tao_moi(self):
        ht, ma_dx = self.de_xuat(khoi())
        kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual((kq["ma"], kq["ban"]), ("soan-thu", 1))
        self.assertEqual(kq["chu"], K10.format(tên="Soạn thử", n=1))
        self.assertEqual(kq["nhac"], QD645_14)
        g = self.g13("soan-thu")
        self.assertEqual([(x["phienban"], x["nguon"]) for x in g], [(1, "vietmoi")])
        self.assertIn(DAU, g[0]["noidung"])
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertEqual(self.trang(ht), ["da_luu"])
        k = self.ket(ht)
        self.assertEqual((k[0]["phu"]["ket"], k[0]["phu"]["phienban"], k[0]["phu"]["ma_dx"]), ("luu", 1, ma_dx))
        self.assertEqual(kq["tin"]["id"], k[0]["id"])

    def test_pd106_luu_kynang_b_nang_cap_tra_ve(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nBước hai.\n")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước ba {DAU}.\n"))
        self.assertEqual(kynang.doc_dx_kynang(ma_dx, self.dl)["kieu_dx"], "nangcap")
        kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual(kq["ban"], 3)
        g = self.g13("soan-thu")
        self.assertEqual([(x["phienban"], x["nguon"]) for x in g], [(1, "chuyen"), (2, "chuyen"), (3, "caitien")])
        self.assertIsNotNone(g[1]["hieuluc_den"])
        self.assertIsNone(g[2]["hieuluc_den"])
        tv = kynang.tra_ve("soan-thu", 2, self.ng, self.dl)                          # "Trả về bản N" sau khi lưu
        self.assertNotIn("loi", tv)
        self.assertEqual(kynang.ban_dang_dung("soan-thu", self.dl)["noidung"], g[1]["noidung"])

    def test_pd106_luu_kynang_c_xung_dot(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nBản tải lên sau.\n")   # bản đang dùng đổi trong lúc chờ
        truoc = len(self.g13("soan-thu"))
        kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertTrue(kq["xung_dot"])
        self.assertEqual(kq["chu"], K13.format(tên="Soạn thử", n=2))
        self.assertEqual(len(self.g13("soan-thu")), truoc)
        self.assertTrue(self.tep(ma_dx).exists())                                    # chưa lưu: đề xuất còn
        # tạo mới mà trong lúc chờ mã đã có kỹ năng → cũng 409
        ht2, ma2 = self.de_xuat(khoi(ma="ma-moi", ten="Mã mới"))
        self.tai(ma="ma-moi", ten="Mã mới khác")
        self.assertTrue(kynang.luu_de_xuat_trochuyen(ma2, self.ng, self.dl)["xung_dot"])

    def test_pd106_luu_kynang_d_trung_ban_dang_dung(self):
        self.tai(ma="soan-thu", ten="Soạn thử", than=f"# Soạn thử\n\n{DAU}.\n")
        ht, ma_dx = self.de_xuat(khoi())
        kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertTrue(kq["khong_doi"])
        self.assertEqual(kq["chu"], "Soạn thử: nội dung giống bản 1 đang dùng, không tạo bản mới.")   # QĐ641 (17)
        self.assertEqual(len(self.g13("soan-thu")), 1)

    def test_pd106_luu_kynang_e_bam_hai_lan(self):
        # BDK-C4 (e): 02 lần bấm Lưu song song → đúng 01 bản G13 (đổi tên tệp `os.replace` trước khi ghi G13)
        for lan in range(5):
            ma = f"song-song-{lan}"
            ht, ma_dx = self.de_xuat(khoi(ma=ma, ten=f"Song song {lan}"))
            ra, bat = [], threading.Barrier(2)

            def bam():
                bat.wait()
                ra.append(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl))
            ls = [threading.Thread(target=bam) for _ in range(2)]
            for t in ls:
                t.start()
            for t in ls:
                t.join(10)
            self.assertEqual(len(self.g13(ma)), 1, lan)
            self.assertEqual(sorted("ban" in x for x in ra), [False, True], ra)
            self.assertTrue(any(x.get("khong_co") for x in ra), ra)
            self.assertEqual(len(self.ket(ht)), 1)

    def test_pd106_luu_kynang_e_bam_hai_lan_tat_dinh(self):
        # Lỗi GitHub run 46412788656 (CPO đọc log): lần bấm 02 đã đọc đề xuất, lần bấm 01 chạy xong TRỌN, rồi lần bấm 02 chạy
        # tiếp → phải là "không còn" (404 K18), KHÔNG phải xung đột 409 (tạo mới: kỹ năng vừa tạo bởi lần 01) – tạo mới + nâng
        # cấp; tất định, 0 chờ. Kèm khe "đã ghi G13, chưa ghi tin kết quả": lần bấm 02 không được ra 410.
        for nang_cap in (False, True):
            with self.subTest(nang_cap=nang_cap):
                ma = "tat-dinh-nc" if nang_cap else "tat-dinh-moi"
                if nang_cap:
                    self.tai(ma=ma, ten="Tất định")
                ht, ma_dx = self.de_xuat(khoi(ma=ma, ten="Tất định", than=f"# Tất định\n\nBước mới {DAU}.\n"))
                goc, lan = kynang._doc_dx_cuoc, []

                def doc(*a, **k):
                    d = goc(*a, **k)
                    if not lan:   # lần bấm 02: vừa đọc xong đề xuất thì lần bấm 01 chạy trọn (cờ đặt trước – không gọi lồng)
                        lan.append(None)
                        lan[0] = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
                    return d
                with mock.patch.object(kynang, "_doc_dx_cuoc", side_effect=doc):
                    sau = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
                self.assertIn("ban", lan[0])
                self.assertEqual(sau, {"khong_co": True})
                self.assertEqual(len([x for x in self.g13(ma) if x["hieuluc_den"] is None]), 1)
                self.assertEqual(len(self.ket(ht)), 1)
        # khe giữa ghi G13 và ghi tin kết quả: tệp vẫn đang giữ (.dang_luu) → lần bấm khác ra 404, không 410
        ht, ma_dx = self.de_xuat(khoi(ma="khe-ket"))
        ra = []
        goc_ket = trochuyen.ghi_ket_dxk

        def ket(*a, **k):
            if not ra:
                ra.append(None)
                ra[0] = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
            return goc_ket(*a, **k)
        with mock.patch.object(trochuyen, "ghi_ket_dxk", side_effect=ket):
            self.assertIn("ban", kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl))
        self.assertEqual(ra, [{"khong_co": True}])
        self.assertFalse(self.tep(ma_dx).with_name(self.tep(ma_dx).name + kynang.DUOI_GIU).exists())   # giữ xong thì dọn

    def test_pd106_luu_kynang_xung_dot_trong_khoa(self):
        # CDA N-C4b-1 (phiếu 18 mục 16.5): "Tải tệp lên" chen vào khe giữa lúc xét xung đột và lúc ghi G13 → xét lại TRONG khóa
        # → 409, 0 bản mới, tệp đề xuất còn (trả về tên cũ)
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        goc = kynang._giu_dx

        def chen(m, d):
            giu = goc(m, d)
            self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nTải lên chen giữa.\n")
            return giu
        with mock.patch.object(kynang, "_giu_dx", side_effect=chen):
            kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertTrue(kq.get("xung_dot"), kq)
        self.assertEqual(kq["chu"], K13.format(tên="Soạn thử", n=2))
        self.assertEqual([x["phienban"] for x in self.g13("soan-thu")], [1, 2])      # 0 bản mới
        self.assertTrue(self.tep(ma_dx).exists())                                    # tệp đề xuất còn
        self.assertEqual(self.ket(ht), [])
        self.assertEqual(self.trang(ht), ["cho"])

    def test_pd106_luu_kynang_loi_ghi_tra_tep(self):
        # CDA N-C4b-1 (kèm): ghi G13 lỗi → trả tệp đề xuất về (không mất đề xuất), lỗi vẫn báo lên
        ht, ma_dx = self.de_xuat(khoi())
        with mock.patch.object(kynang, "_tai_kynang", side_effect=RuntimeError("giả lỗi ghi")):
            with self.assertRaises(RuntimeError):
                kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertTrue(self.tep(ma_dx).exists())
        self.assertEqual(self.g13("soan-thu"), [])
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)["ban"], 1)   # bấm lại được

    def test_pd106_luu_kynang_f_f04(self):
        ht, ma_dx = self.de_xuat(khoi())
        kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        f = self.f04()
        self.assertEqual(f, [("luu_tu_trochuyen", "soan-thu@1")])
        self.assertNotIn("zq7", json.dumps(f, ensure_ascii=False))

    def test_pd106_luu_kynang_loi_khuon_422(self):
        ht, ma_dx = self.de_xuat(khoi(ma="mota-dai", mota="m" * 151))
        kq = kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertIn("mota_dai", [x["ma_loi"] for x in kq["loi"]])
        self.assertTrue(all("cach_sua" in x for x in kq["loi"]))
        self.assertEqual(self.g13("mota-dai"), [])
        self.assertTrue(self.tep(ma_dx).exists())

    def test_pd106_luu_kynang_het_han_truoc_moi_buoc(self):
        # N-C4a-4: quá hạn → 410 TRƯỚC khi kiểm khuôn / so xung đột / ghi G13 (đề xuất lỗi khuôn quá hạn vẫn 410, không 422)
        ht, ma_dx = self.de_xuat(khoi(ma="mota-dai", mota="m" * 151))
        self.dat_tuoi(ma_dx, 72 * 3600 + 60)
        with mock.patch.object(quytac, "kiem_khuon", side_effect=AssertionError("kiểm khuôn trước khi xét hạn")):
            self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl), {"qua_han": True})
        self.assertFalse(self.tep(ma_dx).exists())

    def test_pd106_luu_kynang_g_nguoi_khac(self):
        ht, ma_dx = self.de_xuat(khoi())
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, maso.tao(), self.dl), {"khong_co": True})   # cuộc người khác
        self.assertTrue(self.tep(ma_dx).exists())                                    # không xóa tệp của người tạo
        self.assertEqual(kynang.luu_de_xuat_trochuyen("../../x", self.ng, self.dl), {"khong_co": True})


class KiemPD108(NenLuu):
    def test_pd108_tu_choi(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        truoc = self.g13("soan-thu")
        kq = kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual(kq["tin"]["phu"]["ket"], "tuchoi")
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertEqual(self.g13("soan-thu"), truoc)
        self.assertEqual(self.f04()[-1], ("tuchoi_tu_trochuyen", "soan-thu"))
        self.assertEqual(self.trang(ht), ["tu_choi"])
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl), {"khong_co": True})   # Lưu sau Từ chối → 404
        self.assertEqual(kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl), {"khong_co": True})

    def test_pd108_tu_choi_giu_ban_sau_tai_lai(self):
        # CPO KT-C4C-01 (QA 23:05; D7): Từ chối đề xuất NÂNG CẤP khi bản đang dùng là 2 → tin kết quả ghi bản đang dùng; đọc lại
        # cuộc (tải lại trang – không còn bộ nhớ trang) vẫn ra "giữ bản 2"; tạo mới → không có số bản (K11b)
        self.tai(ma="soan-thu", ten="Soạn thử")
        self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nBước hai.\n")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước ba {DAU}.\n"))
        kq = kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual((kq["tin"]["phu"]["ket"], kq["tin"]["phu"]["phienban"]), ("tuchoi", 2))
        the = [t["dxk"] for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if "dxk" in t]
        self.assertEqual(the, [{"trangthai": "tu_choi", "phienban": 2}])
        ht2, ma_dx2 = self.de_xuat(khoi(ma="moi-tinh", ten="Mới tinh"))
        kq = kynang.tuchoi_de_xuat_trochuyen(ma_dx2, self.ng, self.dl)
        self.assertNotIn("phienban", kq["tin"]["phu"])
        self.assertEqual([t["dxk"] for t in trochuyen.xem(ht2, self.ng, self.dl)["tinnhan"] if "dxk" in t], [{"trangthai": "tu_choi"}])

    def test_pd108_tu_choi_doc_g13_loi(self):
        # CDA N-KT1 (phiếu 18 mục 16.12): đọc bản đang dùng (G13) lỗi lúc Từ chối → KHÔNG trả lỗi, vẫn có tin kết quả 'tuchoi'
        # (không số bản), tệp đề xuất hết, thẻ ra 'tu_choi' – không ra "hết hạn" (cùng loại lỗi N-C4b-5)
        import sqlite3
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        with mock.patch.object(kynang, "ban_dang_dung", side_effect=sqlite3.OperationalError("database is locked")):
            kq = kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        self.assertEqual(kq["tin"]["phu"]["ket"], "tuchoi")
        self.assertNotIn("phienban", kq["tin"]["phu"])
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertEqual(self.trang(ht), ["tu_choi"])


class KiemPD115(NenLuu):
    def test_pd115_qd712_dl_1_qua_31_phut(self):
        ht, ma_dx = self.de_xuat(khoi())
        self.dat_tuoi(ma_dx, 31 * 60)
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)["ban"], 1)

    def test_pd115_qd712_dl_2_qua_72_gio(self):
        ht, ma_dx = self.de_xuat(khoi())
        self.dat_tuoi(ma_dx, 72 * 3600 + 60)
        loidan.don_tam_luot(self.dl)                                                 # PD21 dọn tệp quá hạn
        self.assertFalse(self.tep(ma_dx).exists())
        self.assertEqual(self.trang(ht), ["het_han"])
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl), {"qua_han": True})   # tệp đã dọn → vẫn 410
        self.assertEqual(kynang.tuchoi_de_xuat_trochuyen(ma_dx, self.ng, self.dl), {"qua_han": True})
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, maso.tao(), self.dl), {"khong_co": True})   # người khác → 404

    def test_pd115_tim_theo_loai(self):
        # CPO SOAT-C4b-CHOT (N-C4b-4): đường 404 / 410 khi tệp đã dọn tìm tin theo khóa `loai` rồi so `ma_dx` đúng từng ký tự
        ht, ma1 = self.de_xuat(khoi(ma="mot"))
        ht, ma2 = self.de_xuat(khoi(ma="hai"), ht=ht)
        kynang.luu_de_xuat_trochuyen(ma2, self.ng, self.dl)                          # tin kết quả của mã KHÁC
        self.dat_tuoi(ma1, 72 * 3600 + 60)
        loidan.don_tam_luot(self.dl)
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma1, self.ng, self.dl), {"qua_han": True})
        self.assertEqual(kynang.luu_de_xuat_trochuyen(ma2, self.ng, self.dl), {"khong_co": True})   # đã lưu → 404
        sai = ma1[:-1] + ("Y" if ma1.endswith("Z") else "Z")   # ULID: ký tự cuối ngẫu nhiên (có "Z") – 1/32 lượt mã "sai" trùng mã thật (đủ bộ 01/12 17:55)
        self.assertNotEqual(sai, ma1)
        self.assertEqual(kynang.luu_de_xuat_trochuyen(sai, self.ng, self.dl), {"khong_co": True})
        src = open(kynang.__file__, encoding="utf-8").read()
        than = src[src.index("def _dx_da_het"):src.index("def _doc_dx_cuoc")]
        self.assertNotIn("'%\"ma_dx\": \"' + ma_dx", than)
        self.assertIn("'%\"loai\": \"' + trochuyen.PHU_DXK", than)

    def test_pd115_qd712_dl_3_man27_31_phut(self):
        from kiemthu.ban0110.khung_p12 import bo_kieu
        self.tai(ma="phan-tich-thu")
        t = time.time()
        dx = kynang.tao_de_xuat(bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả bản sửa.")).encode("utf-8"), self.ng,
                                thumuc=self.dl, bay=t - 31 * 60)
        self.assertEqual(kynang.duyet_de_xuat(dx["ma_dx"], self.ng, self.dl), {"qua_han": True})

    def test_pd115_qd712_dl_4_ban_dang_dung_doi(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nKhác.\n")
        self.assertTrue(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)["xung_dot"])
        self.assertEqual(len(self.g13("soan-thu")), 2)


class KiemPD110(NenLuu):
    def test_pd110_api_dexuat_a40(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        c = self.khach()
        r = c.get(f"/api/trochuyen/de_xuat/{ma_dx}")
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual((d["ma"], d["kieu_dx"], d["trangthai"], d["ten"]), ("soan-thu", "nangcap", "cho", "Soạn thử"))
        self.assertTrue(d["het_han"])
        self.assertTrue(d["so"])                                                     # nâng cấp: khối trước / sau
        self.assertNotIn("than", d)
        r = self.khach(nguoi=maso.tao()).get(f"/api/trochuyen/de_xuat/{ma_dx}")      # cuộc người khác → 404
        self.assertEqual((r.status_code, r.json()["detail"]), (404, K18))
        self.dat_tuoi(ma_dx, 72 * 3600 + 60)
        r = self.khach().get(f"/api/trochuyen/de_xuat/{ma_dx}")
        self.assertEqual((r.status_code, r.json()["detail"]), (410, K12))

    def test_pd110_api_dexuat_a40_tao_moi_than(self):
        ht, ma_dx = self.de_xuat(khoi(ma="ma-moi"))
        d = self.khach().get(f"/api/trochuyen/de_xuat/{ma_dx}").json()
        self.assertEqual(d["kieu_dx"], "moi")
        self.assertIn(DAU, d["than"])

    def test_pd110_api_dexuat_a41(self):
        self.tai(ma="soan-thu", ten="Soạn thử")
        ht, ma_dx = self.de_xuat(khoi(than=f"# Soạn thử\n\nBước mới {DAU}.\n"))
        r = self.khach(vaitro="nhanvien").post(f"/api/trochuyen/de_xuat/{ma_dx}/luu", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (403, K17))
        # thiếu đầu báo `x-igm360` → 403 (bước kiểm đầu báo nằm trong `can_dang_nhap` thật – không dùng phiên giả ở ca này)
        r = self.khach(dang_nhap=False).post(f"/api/trochuyen/de_xuat/{ma_dx}/luu")
        self.assertEqual((r.status_code, r.json()["detail"]), (403, "Thiếu dấu của trang IGM360"))
        r = self.khach(dang_nhap=False).post(f"/api/trochuyen/de_xuat/{ma_dx}/tuchoi")
        self.assertEqual(r.status_code, 403)
        self.tai(ma="soan-thu", ten="Soạn thử", than="# Soạn thử\n\nKhác.\n")
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma_dx}/luu", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, K13.format(tên="Soạn thử", n=2)))
        ht, ma2 = self.de_xuat(khoi(ma="mota-dai", mota="m" * 151))
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma2}/luu", headers=H)
        self.assertEqual(r.status_code, 422)
        self.assertIn("mota_dai", [x["ma_loi"] for x in r.json()["detail"]["loi"]])
        ht, ma3 = self.de_xuat(khoi(ma="ma-ba"))
        self.dat_tuoi(ma3, 72 * 3600 + 60)
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma3}/luu", headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (410, K12))
        ht, ma4 = self.de_xuat(khoi(ma="ma-bon"))
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma4}/luu", headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((r.json()["ma"], r.json()["ban"]), ("ma-bon", 1))
        self.assertEqual(r.json()["tin"]["phu"]["ket"], "luu")
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma4}/luu", headers=H)       # đã lưu → 404
        self.assertEqual((r.status_code, r.json()["detail"]), (404, K18))

    def test_pd110_api_dexuat_a42(self):
        ht, ma_dx = self.de_xuat(khoi())
        r = self.khach(nguoi=maso.tao()).post(f"/api/trochuyen/de_xuat/{ma_dx}/tuchoi", headers=H)
        self.assertEqual(r.status_code, 404)
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma_dx}/tuchoi", headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["tin"]["phu"]["ket"], "tuchoi")
        r = self.khach().post(f"/api/trochuyen/de_xuat/{ma_dx}/luu", headers=H)     # A42 rồi A41 → 404
        self.assertEqual(r.status_code, 404)

    def test_pd110_api_dexuat_f5_chua_dang_nhap(self):
        ht, ma_dx = self.de_xuat(khoi())
        c = self.khach(dang_nhap=False)
        self.assertEqual(c.get(f"/api/trochuyen/de_xuat/{ma_dx}").status_code, 401)
        self.assertEqual(c.post(f"/api/trochuyen/de_xuat/{ma_dx}/luu", headers=H).status_code, 401)
        self.assertEqual(c.post(f"/api/trochuyen/de_xuat/{ma_dx}/tuchoi", headers=H).status_code, 401)
        self.assertTrue(self.tep(ma_dx).exists())
