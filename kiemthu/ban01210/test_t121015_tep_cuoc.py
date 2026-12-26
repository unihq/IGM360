"""KT-01210-10, T1210-15 (QĐ1106, QĐ440 bổ sung 26/12, QĐ1111): tệp trong cuộc trò chuyện giữ tới khi cuộc bị xóa hẳn, lượt nào AI
cũng đọc lại được; cuộc khác không đọc được.

Đường gửi thật của máy chủ (tải tệp → gửi tin → lượt chạy), chỉ giả bước gọi AI; tệp giả, 0 mạng, 0 CLI."""
import json
import os
import re
import time
from contextlib import closing
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p19_duyet_ghitep import NenP19
from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from kiemthu.ban0128.test_t12809_giainen import MK, O, zip_
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import chungcat, congai, docchu, giainen, loidan, moc_duyet, tepcuoc, teptruoc, trochuyen

C = docchu.CHU_DINHKEM
A, B = b"ngay,so\n2026-12-01,5\n", b"ma,ton\nA1,33\n"


class Nen(NenNap):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(giainen.shutil, "disk_usage", return_value=O(0, 0, 50 * 1024 ** 3)))
        self.kq = {"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"}

    def tai(self, ten, than):
        r = self.c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": ten})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["ma_tep"]

    def gui(self, noidung, tep=(), ht=None, **k):
        """Gửi 01 tin, chờ xong → (trả lời của máy chủ, phần tệp AI nhận, thư mục lượt)."""
        goi = mock.Mock(side_effect=lambda *a, **kw: dict(self.kq))
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"noidung": noidung, "tep": list(tep), "hoithoai_id": ht, **k}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        kw = goi.call_args.kwargs
        return r.json(), kw["tep"], self.dl / "tam_luot" / kw["ma_luot"]

    def sql(self, ten, cau, ts=()):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def het_g02(self):
        """Dòng việc nền chỉ giữ 24 giờ (QĐ348)."""
        with closing(ketnoi.mo("Viecnen", self.dl)) as cn:
            cn.execute("DELETE FROM viecnen")

    def don(self, ngay=400):
        """Vòng mỗi giờ chạy lại sau `ngay` ngày."""
        self.het_g02()
        kq = tepcuoc.dong_bo(self.dl)
        loidan.don_tam_luot(self.dl, time.time() + ngay * 86_400)
        return kq

    def giu_cua(self, ht):
        return sorted(p for p in (self.dl / "tep_cuoc" / ht).rglob("*") if p.is_file()) if (self.dl / "tep_cuoc" / ht).is_dir() else []

    def ng_id(self):
        return self.sql("Bot", "SELECT nguoidung_id FROM hoithoai")[0][0]

    def doc(self, tep, luot_dir, ten):
        """AI gọi công cụ đọc tệp của ChatGPT theo đúng tên lưu ghi trong câu."""
        x = next(y for y in tep["cc"] if y["ten"] == ten)
        self.assertIn("tep = " + x["tep"], tep["chen_cc"])
        return docchu.doc_tep(tep["cc"], luot_dir, {"tep": x["tep"], "doan": 1})

    def xoa(self, ht):
        ng = self.ng_id()
        trochuyen.doi_trangthai(ht, ng, "xoa", self.dl)
        return trochuyen.xoa_vinh_vien(ht, ng, self.dl)


class KiemDocLai(Nen):
    def test_k1_moi_duong_goi_ai(self):
        """Chỉ gửi tệp, AI hỏi, bấm "Tóm tắt": lượt 2, lượt 3 AI đều có nội dung."""
        kq, _, _ = self.gui("", [self.tai("So_Thu.csv", A)])
        for cau in ("Tóm tắt", "Tính tổng"):
            _, tep, d = self.gui(cau, ht=kq["hoithoai_id"])
            duong = re.search(r"So_Thu\.csv \(người dùng gửi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\): (\S+)", tep["ds"]).group(1)      # Claude tự mở
            self.assertEqual((d / duong).read_bytes(), A)
            self.assertNotIn("2026-12-01,5", tep["ds"] + tep["chen_cc"])
            self.assertIn("2026-12-01,5", tep["chen"])                                      # ChatGPT không công cụ, khóa API
            kq2 = self.doc(tep, d, "So_Thu.csv")                                            # ChatGPT có công cụ
            self.assertTrue(kq2["ok"] and "2026-12-01,5" in kq2["chu"], kq2)

    def test_tep_moi_kem_tep_cu(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        _, tep, d = self.gui("So sánh 02 tệp", [self.tai("Kho_Thu.csv", B)], kq["hoithoai_id"])
        self.assertIn("A1,33", tep["chen"])
        self.assertIn("2026-12-01,5", tep["chen"])
        self.assertEqual(sorted(x.name[64:] for x in (d / "_truoc").iterdir() if x.suffix == ".csv"), [".csv"])
        _, tep, _ = self.gui("Tiếp", ht=kq["hoithoai_id"])
        self.assertEqual({x["ten"] for x in tep["cc"]}, {"So_Thu.csv", "Kho_Thu.csv"})

    def test_k2_sau_400_ngay(self):
        kq, _, d1 = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        self.don()
        self.assertFalse(d1.exists(), "thư mục lượt vẫn dọn sau 03 ngày")
        _, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertIn("2026-12-01,5", tep["chen"])
        xem = self.c.get("/api/trochuyen/" + kq["hoithoai_id"], headers=H).json()["tinnhan"][0]
        self.assertEqual(xem["tep"], [{"ten": "So_Thu.csv", "co": len(A), "con": True}])

    def test_tep_khong_con(self):
        """Tệp đã bị dọn trước bản này: AI biết là không còn, không đoán số; thẻ tệp báo không còn."""
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        for p in self.giu_cua(kq["hoithoai_id"]):
            p.unlink()
        _, tep, d = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        for k in ("ds", "chen", "chen_cc"):
            self.assertRegex(tep[k], r"So_Thu\.csv \(người dùng gửi lúc .{16,22}\): " + re.escape(C["truoc_mat"]))
            self.assertNotIn("2026-12-01,5", tep[k])
        self.assertEqual((tep["cc"], (d / "_truoc").exists()), ([], False))
        self.assertFalse(self.c.get("/api/trochuyen/" + kq["hoithoai_id"], headers=H).json()["tinnhan"][0]["tep"][0]["con"])

    def test_k3_tua_lai(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        ht = kq["hoithoai_id"]
        kb, _, _ = self.gui("Thêm", [self.tai("Kho_Thu.csv", B)], ht)
        self.het_g02()
        trochuyen.tua_lai(kb["hoi"]["id"], self.ng_id(), self.dl)
        self.assertFalse(tepcuoc.cho(ht, kb["hoi"]["id"], self.dl).exists())
        _, tep, _ = self.gui("Tóm tắt", ht=ht)
        self.assertIn("So_Thu.csv", tep["ds"])
        self.assertNotIn("Kho_Thu", json.dumps(tep, ensure_ascii=False))

    def test_k13_tua_lai_loi(self):
        """Tua lại mà xóa tệp lỗi: vòng mỗi giờ dọn nốt, tệp của tin còn lại không mất."""
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        ht = kq["hoithoai_id"]
        kb, _, _ = self.gui("Thêm", [self.tai("Kho_Thu.csv", B)], ht)
        with mock.patch.object(tepcuoc, "_xoa", side_effect=PermissionError("thử")):
            trochuyen.tua_lai(kb["hoi"]["id"], self.ng_id(), self.dl)
        self.assertTrue(tepcuoc.cho(ht, kb["hoi"]["id"], self.dl).exists())
        self.assertEqual(self.don()["xoa"], 1)
        self.assertFalse(tepcuoc.cho(ht, kb["hoi"]["id"], self.dl).exists())
        self.assertIn("2026-12-01,5", self.gui("Tóm tắt", ht=ht)[1]["chen"])

    def test_k4_cuoc_khac(self):
        self.gui("Xem", [self.tai("So_Thu.csv", A)])
        kq, tep, _ = self.gui("Tóm tắt")
        self.assertIsNone(tep)
        self.assertIsNone(self.gui("Tóm tắt tệp So_Thu.csv", ht=kq["hoithoai_id"])[1])

    def test_k5_muc_cong_lai(self):
        """Nguồn không có công cụ: tệp gửi sau trước, hỏi tên tệp nào thì tệp đó trước; tệp không vừa có dòng báo, không gửi dở."""
        x, y = b"X" * 80_000, b"Y" * 80_000
        kq, _, _ = self.gui("Xem", [self.tai("Mot_Thu.txt", x)])
        self.gui("Xem", [self.tai("Hai_Thu.txt", y)], kq["hoithoai_id"])
        for cau, co, thieu, ten in (("Tóm tắt", "Y", "X", "Mot_Thu.txt"), ("Tóm tắt mot_thu", "X", "Y", "Hai_Thu.txt")):
            _, tep, d = self.gui(cau, ht=kq["hoithoai_id"])
            self.assertIn(co * 80_000, tep["chen"])
            self.assertNotIn(thieu * 10, tep["chen"])
            self.assertRegex(tep["chen"], re.escape(ten) + r" \(người dùng gửi lúc .{16,22}\): " + re.escape(C["truoc_bo"]))
            self.assertEqual(len(tep["cc"]), 2, "nguồn có công cụ vẫn đọc được cả 02 tệp")

    def test_tep_lon_mot_minh(self):
        """Tệp dài hơn mức: lượt sau nhận đúng phần đã nhận ở lượt gửi, kèm câu báo."""
        kq, dau, _ = self.gui("Xem", [self.tai("Lon_Thu.txt", b"Z" * 150_000)])
        _, tep, d = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        for t in (dau, tep):
            self.assertEqual(t["chen"].count("Z"), 100_000)
            self.assertIn(C["cat_codex"].format(ten="Lon_Thu.txt"), t["chen"])
        self.assertIn("8 đoạn", tep["chen_cc"])

    def test_k6_tep_nen_co_mat_khau(self):
        ma = self.tai("k.zip", zip_({"luong.txt": "Số giả 5.000", "khac.txt": "hai"}, mk=MK))
        kq, _, _ = self.gui("Xem", [ma], mk_nen={ma: MK})
        _, tep, d = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertIn("Số giả 5.000", tep["chen"])
        self.assertIn("Số giả 5.000", self.doc(tep, d, "k.zip › luong.txt")["chu"])
        self.assertNotIn(C["nen_mat_khau"], json.dumps(tep, ensure_ascii=False))
        for p in self.dl.rglob("*"):
            if p.is_file():
                self.assertNotIn(MK.encode(), p.read_bytes(), p.name)

    def test_k7_chi_doc(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        _, _, d = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        tep = next((d / "_truoc").glob("*.csv"))
        self.assertTrue(moc_duyet.vung_cam(str(tep), str(d), str(d)))
        self.assertIsNone(trochuyen._tep_trong(d, "_truoc/" + tep.name))
        luat = json.loads(Path(congai._caidat_claude(d, ghi_tep=True)).read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertTrue([x for x in luat if x.startswith("Edit(") and d.name + "/_truoc" in x], luat[-4:])
        self.assertTrue([x for x in luat if x.startswith("Read(") and "/tep_cuoc/" in x], "chỗ giữ tệp của mọi cuộc: AI không đọc được")
        self.assertTrue(moc_duyet.vung_cam(str(self.giu_cua(kq["hoithoai_id"])[0]), str(d), str(d)))

    def test_k8_gui_lai_dung_tep_cu(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        _, tep, d = self.gui("Xem lại", [self.tai("So_Thu.csv", A)], kq["hoithoai_id"])
        self.assertEqual((tep["chen"].count("2026-12-01,5"), "lượt trước" in tep["ds"]), (1, False))
        _, tep, d = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertEqual((tep["chen"].count("2026-12-01,5"), len(tep["cc"])), (1, 1))

    def test_k9_cau_bao_luc_doc(self):
        hang = "".join(f'<row r="{i}"><c r="A{i}"><v>{i}</v></c></row>' for i in range(1, 5_012))
        kq, dau, _ = self.gui("Xem", [self.tai("Dai_Thu.xlsx", self.xlsx(hang))])
        bao = C["cat_hang"].format(ten="Dai_Thu.xlsx")
        self.assertIn(bao, dau["ds"])
        _, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        for k in ("ds", "chen", "chen_cc"):
            self.assertIn(bao, tep[k])

    def test_anh_cu(self):
        """Ảnh cũ: Claude mở được; nguồn khác biết là ảnh không xem được, câu trả lời không lặp câu báo."""
        self.kq["loai_nguon"] = "goi_chatgpt"
        ma = self.tai("Anh_Thu.png", b"\x89PNG\r\n\x1a\n" + b"\0" * 40)
        kq, _, _ = self.gui("Xem", [ma])
        self.assertIn("Chưa xem được ảnh Anh_Thu.png", kq["tra_loi"]["noidung"])
        kq2, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertEqual((kq2["tra_loi"]["noidung"], tep["anh"]), ("Đã đọc", []))
        self.assertIn(f"_truoc/{ma}.png", tep["ds"])
        self.assertIn(C["chen_anh"], tep["chen"])
        self.assertIn(C["truoc_anh"], tep["chen_cc"])

    def test_nguoi_dung_khong_thay_ma_luot(self):
        kq, _, d = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        xem = self.c.get("/api/trochuyen/" + kq["hoithoai_id"], headers=H).text
        self.assertNotIn(d.name, xem + json.dumps(kq))
        self.assertNotIn("_truoc", xem)

    def test_ket_qua_doc_bi_sua(self):
        """Tên lưu trong kết quả đọc chỉ nhận tệp của chính mã đó, không nhận đường khác."""
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        p = next(x for x in self.giu_cua(kq["hoithoai_id"]) if x.name.startswith("_nho."))
        x = json.loads(p.read_text(encoding="utf-8"))
        p.write_text(json.dumps(x | {"nguon": "../../maychu.txt", "ban_chu": "../x"}), encoding="utf-8")
        _, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertEqual(tep["cc"], [])
        self.assertNotIn("..", tep["ds"] + tep["chen_cc"])

    def test_loi_dat_tep_khong_hong_luot(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        with mock.patch.object(teptruoc, "_tim", side_effect=OSError("thử")):
            kq2, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertEqual((kq2["tra_loi"]["noidung"], tep), ("Đã đọc", None))

    def test_k17_khong_co_lien_ket_cung(self):
        with mock.patch.object(tepcuoc.os, "link", side_effect=OSError("ổ không có liên kết cứng")):
            kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
            self.don()
            self.assertIn("2026-12-01,5", self.gui("Tóm tắt", ht=kq["hoithoai_id"])[1]["chen"])
            self.xoa(kq["hoithoai_id"])
        self.assertEqual(self.giu_cua(kq["hoithoai_id"]), [])

    def test_giu_loi_khi_gui_thi_giu_bu(self):
        """Lúc gửi giữ tệp lỗi: tin vẫn gửi được; vòng mỗi giờ giữ bù trước khi dọn."""
        with mock.patch.object(tepcuoc, "dat", side_effect=OSError("thử")):
            kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
            self.assertEqual(kq["tra_loi"]["noidung"], "Đã đọc")
            self.assertGreater(tepcuoc.dong_bo(self.dl)["loi"], 0, "còn lỗi thì lịch chưa dọn thư mục lượt")
        self.assertEqual(self.don()["giu"], 1)
        self.assertIn("2026-12-01,5", self.gui("Tóm tắt", ht=kq["hoithoai_id"])[1]["chen"])


class KiemXoaHan(Nen):
    def test_k10_xoa_vinh_vien(self):
        a, _, da = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        _, _, da2 = self.gui("Tóm tắt", ht=a["hoithoai_id"])
        b, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        self.het_g02()
        self.assertEqual(self.xoa(a["hoithoai_id"]), {"xoa_vinh_vien": True})
        self.assertEqual((self.giu_cua(a["hoithoai_id"]), da.exists(), da2.exists()), ([], False, False))
        self.assertIn("2026-12-01,5", self.gui("Tóm tắt", ht=b["hoithoai_id"])[1]["chen"], "cuộc khác gửi cùng tệp vẫn còn")

    def test_k11_da_xoa_roi_lay_lai(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        ht, ng = kq["hoithoai_id"], self.ng_id()
        trochuyen.doi_trangthai(ht, ng, "xoa", self.dl)
        self.don(29)
        trochuyen.doi_trangthai(ht, ng, "khoi_phuc", self.dl)
        self.assertIn("2026-12-01,5", self.gui("Tóm tắt", ht=ht)[1]["chen"])

    def test_qua_30_ngay(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        trochuyen.doi_trangthai(kq["hoithoai_id"], self.ng_id(), "xoa", self.dl)
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            cn.execute("UPDATE hoithoai SET xoa_luc = '2020-01-01T00:00:00+07:00'")
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)
        self.assertEqual(self.giu_cua(kq["hoithoai_id"]), [])

    def test_k12_tep_dang_bi_giu(self):
        kq, _, d = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        ht = kq["hoithoai_id"]
        with mock.patch.object(tepcuoc.shutil, "rmtree", side_effect=PermissionError("tệp đang mở")):
            self.assertEqual(self.xoa(ht), {"xoa_vinh_vien": True, "cho_don": True})
        self.assertEqual(len(self.sql("Bot", "SELECT id FROM hoithoai WHERE id = ?", (ht,))), 1, "cuộc chưa mất dòng")
        self.assertEqual(trochuyen.don_cuoc_da_xoa(self.dl), 1)
        self.assertEqual((self.giu_cua(ht), d.exists()), ([], False))

    def test_k16_khong_xoa_khi_chua_chac(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        ht = kq["hoithoai_id"]
        n = len(self.giu_cua(ht))
        la = self.dl / "tep_cuoc" / ("K" * 20) / ("T" * 20)
        la.mkdir(parents=True)
        (la / "x.txt").write_text("sót", encoding="utf-8")
        with mock.patch("maychu.hethong.antoan.dang_cho_kiem", return_value=True):
            self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 0)
        that = ketnoi.mo
        class Trong:
            def execute(self, *a): return self
            def fetchall(self): return []
            def __iter__(self): return iter(())
            def close(self): pass
        with mock.patch.object(tepcuoc.ketnoi, "mo", side_effect=lambda t, *a: Trong() if t == "Bot" else that(t, *a)):
            self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 0, "bảng cuộc trống: không xóa")
        self.assertTrue(la.exists())
        self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 1)
        self.assertEqual((la.exists(), len(self.giu_cua(ht))), (False, n))

    def test_tin_gui_giua_vong_don(self):
        """Tin gửi đúng lúc vòng mỗi giờ đang chạy: thư mục vừa tạo không bị coi là sót."""
        self.gui("Xem", [self.tai("So_Thu.csv", A)])
        goc, moi = tepcuoc._giu_bu, []
        def chen(*a):
            moi.append(self.gui("Xem", [self.tai("Kho_Thu.csv", B)])[0]["hoithoai_id"])
            return goc(*a)
        with mock.patch.object(tepcuoc, "_giu_bu", side_effect=chen):
            self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 0)
        self.assertIn("A1,33", self.gui("Tóm tắt", ht=moi[0])[1]["chen"])

    def test_lich_giu_truoc_khi_don(self):
        lich = (Path(__file__).resolve().parents[2] / "maychu/hethong/giamsat/lich.py").read_text(encoding="utf-8")
        i, j = lich.index("tepcuoc.dong_bo"), lich.index("loidan.don_tam_luot")
        self.assertLess(i, j)
        self.assertRegex(lich[i:j], r"if du:")


class KiemNangCap(Nen):
    """Nâng từ bản trước: chưa có chỗ giữ, chưa có kết quả đọc; thư mục lượt còn trong 03 ngày."""
    def cu(self, ds):
        kq, _, d = self.gui("Xem", ds)
        tepcuoc.shutil.rmtree(self.dl / "tep_cuoc")
        return kq["hoithoai_id"], d

    def test_k15_gui_60_gio_truoc(self):
        xl = self.xlsx('<row r="1"><c r="A1"><v>4321</v></c></row>')
        ht, _ = self.cu([self.tai("So_Thu.csv", A), self.tai("Bang_Thu.xlsx", xl), self.tai("n.zip", zip_({"m.txt": "Mục giả"}))])
        self.assertEqual(self.don()["giu"], 3)
        for _ in (1, 2):   # lần đầu đọc lại từ tệp gốc, lần sau dùng kết quả đã ghi
            _, tep, d = self.gui("Tóm tắt", ht=ht)
            for x in ("2026-12-01,5", "4321", "Mục giả"):
                self.assertIn(x, tep["chen"])
            self.assertIn("4321", self.doc(tep, d, "Bang_Thu.xlsx")["chu"])
        self.assertTrue(all(t["con"] for t in self.c.get("/api/trochuyen/" + ht, headers=H).json()["tinnhan"][0]["tep"]))

    def test_nen_co_mat_khau_khong_ro_luot(self):
        """Không rõ lượt gửi thì chỉ giữ tệp gốc, không lấy mục đã mở bằng mật khẩu của lượt khác."""
        ma = self.tai("k.zip", zip_({"luong.txt": "Số giả 5.000"}, mk=MK))
        kq, _, _ = self.gui("Xem", [ma], mk_nen={ma: MK})
        tepcuoc.shutil.rmtree(self.dl / "tep_cuoc")
        self.don()
        _, tep, _ = self.gui("Tóm tắt", ht=kq["hoithoai_id"])
        self.assertNotIn("Số giả 5.000", json.dumps(tep, ensure_ascii=False))
        self.assertIn(C["nen_mat_khau"], json.dumps(tep, ensure_ascii=False))

    def test_trong_24_gio_giu_ca_ban_chu(self):
        ma = self.tai("k.zip", zip_({"luong.txt": "Số giả 5.000"}, mk=MK))
        kq, _, _ = self.gui("Xem", [ma], mk_nen={ma: MK})
        tepcuoc.shutil.rmtree(self.dl / "tep_cuoc")
        tepcuoc.dong_bo(self.dl)
        self.assertTrue([p for p in self.giu_cua(kq["hoithoai_id"]) if ".n0" in p.name])

    def test_da_bi_don_truoc_khi_nang(self):
        ht, d = self.cu([self.tai("So_Thu.csv", A)])
        tepcuoc.shutil.rmtree(d)
        self.don()
        self.assertIn(C["truoc_mat"], self.gui("Tóm tắt", ht=ht)[1]["ds"])


class KiemTepAi(NenP19):
    """Tệp AI tạo, qua đúng đường xin duyệt – cho phép – chạy tiếp (CLI giả)."""
    def tao(self, than, ht=None, ten="bao_cao.csv", cho_phep=True):
        self.kich.append(self.hoan(ten))
        kq, _ = self.mo_luot(ht=ht)
        tin = [t for t in self.tin(kq["hoithoai_id"]) if t["vai"] == "hethong"][-1]["id"]
        self.kich.append(self.xong(ghi=lambda tm: (tm / ten).write_bytes(than)))
        self.duyet(tin, cho_phep)
        return kq["hoithoai_id"], [t for t in self.tin(kq["hoithoai_id"]) if t["vai"] == "ai"][-1]["id"]

    def don(self):
        with closing(ketnoi.mo("Viecnen", self.dl)) as cn:
            cn.execute("DELETE FROM viecnen")
        kq = tepcuoc.dong_bo(self.dl)
        loidan.don_tam_luot(self.dl, time.time() + 400 * 86_400)
        return kq

    def hoi(self, ht):
        """Lượt hỏi tiếp → (phần tệp AI nhận, thư mục lượt)."""
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            kq, _ = self.mo_luot("Sửa lại báo cáo", ht)
        return goi.call_args.kwargs["tep"], loidan.thumuc_luot(kq["luot_id"], self.dl)

    def test_k14_xem_tai_sau_400_ngay(self):
        ht, tin = self.tao(A)
        self.don()
        self.assertEqual(Path(trochuyen.tep_ai(tin, 0, self.ng, self.dl)["duong"]).read_bytes(), A)
        self.assertTrue([t for t in self.tin(ht) if t["id"] == tin][0]["tep"][0]["con"])

    def test_k18_ai_doc_lai_tep_ai_tao(self):
        ht, tin = self.tao(A)
        self.don()
        for _ in (1, 2):
            tep, d = self.hoi(ht)
            duong = re.search(r"bao_cao\.csv \(AI tạo lúc .{16,22}\): (\S+)", tep["ds"]).group(1)
            self.assertEqual((d / duong).read_bytes(), A)
            self.assertIn("2026-12-01,5", tep["chen"])
            self.assertIn("2026-12-01,5", docchu.doc_tep(tep["cc"], d, {"tep": duong, "doan": 1})["chu"])
        ht2, _ = self.mo_luot("Cuộc khác")
        self.assertIsNone(self.hoi(ht2["hoithoai_id"])[0])
        hoi = [t for t in self.tin(ht) if t["vai"] == "nguoi"]
        trochuyen.tua_lai(hoi[0]["id"], self.ng, self.dl)
        self.assertFalse(tepcuoc.cho(ht, tin, self.dl).exists())

    def test_ma_luot_hong_khong_chan_don(self):
        """01 tin có mã lượt hỏng: tệp tạm quá 03 ngày của cuộc khác vẫn được dọn (QĐ1111 điểm 3)."""
        ht, tin = self.tao(A)
        tepcuoc.shutil.rmtree(self.dl / "tep_cuoc" / ht)
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            cn.execute("UPDATE tinnhan SET phu_json = json_set(phu_json, '$.luot_goc', '../hong') WHERE id = ?", (tin,))
        for _ in (1, 2):
            self.assertEqual(tepcuoc.dong_bo(self.dl)["loi"], 0)

    def test_hai_ban_cung_ten(self):
        """AI tạo lại tệp cùng tên ở lượt sau: mỗi tin giữ đúng bản của mình, AI thấy cả 02 bản, mới trước."""
        ht, t1 = self.tao(A)
        _, t2 = self.tao(B, ht)
        self.don()
        self.assertEqual([Path(trochuyen.tep_ai(t, 0, self.ng, self.dl)["duong"]).read_bytes() for t in (t1, t2)], [A, B])
        tep, _ = self.hoi(ht)
        self.assertLess(tep["chen"].index("A1,33"), tep["chen"].index("2026-12-01,5"))

    def test_sua_trong_cung_luot_khong_doi_ban_giu(self):
        """Tệp đang giữ mà AI được phép sửa đúng tệp đó trong thư mục lượt: bản giữ không đổi theo."""
        d = loidan.tao_thumuc(self.dl / "tam_luot" / ("L" * 20))
        (d / "a.csv").write_bytes(A)
        giu = tepcuoc.cho("C" * 20, "T" * 20, self.dl) / "a.csv"
        tepcuoc.dat(d / "a.csv", giu)
        self.assertTrue(os.path.samefile(d / "a.csv", giu))
        tepcuoc.tach(d / "a.csv")
        (d / "a.csv").write_bytes(B)
        self.assertEqual((giu.read_bytes(), sorted(p.name for p in d.iterdir())), (A, ["a.csv"]))

    def test_cho_phep_thi_tach(self):
        with mock.patch.object(tepcuoc, "tach", wraps=tepcuoc.tach) as t:
            self.kich.append(self.hoan("bao_cao.csv", ghi=lambda tm: (tm / "bao_cao.csv").write_bytes(A), ten="Edit"))
            kq, _ = self.mo_luot()
            self.duyet([x for x in self.tin(kq["hoithoai_id"]) if x["vai"] == "hethong"][-1]["id"])
        self.assertEqual([c.args[0].name for c in t.call_args_list], ["bao_cao.csv"])


class KiemCungGoc(Nen):
    def test_dua_vao_kho_sau_24_gio(self):
        kq, _, _ = self.gui("Xem", [self.tai("So_Thu.csv", A)])
        self.don()
        ht, tin, ng = kq["hoithoai_id"], kq["hoi"]["id"], self.ng_id()
        ds = chungcat._tep_luot(chungcat._tin(ht, tin, ng, self.dl), tin, self.dl)
        self.assertEqual([(x["ten"], x["duong"].read_bytes()) for x in ds], [("So_Thu.csv", A)])

    def test_chu_khong_con_mot_kieu(self):
        """QĐ1112: màn và máy chủ cùng 01 câu."""
        js = (Path(__file__).resolve().parents[2] / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertEqual(trochuyen.CHU_TEP_DA_DON, "Tệp không còn trên máy chủ")
        self.assertIn(f"da_don: '{trochuyen.CHU_TEP_DA_DON}'", js)
