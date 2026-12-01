"""Bài kiểm 0.11.0 P15 – T6-04 [DL] (QĐ731: trang link công khai hiện tệp AI tạo, xem + tải, KHÔNG sửa; CDA phiếu 23 mục 26; CPO
QD731-PT-TL: `allow-downloads`, không đếm lượt tải, câu "Tệp đã được dọn sau 03 ngày" 01 chỗ; CPO T604-HOI-TL: "Xem" mở ở thẻ hiện
tại, KHÔNG nới `allow-popups`) và T6-05 [DL] (QĐ737: tệp AI tạo của tin trong link giữ cùng link; CDA phiếu 23 mục 30 cách A; CPO
QD737-CHOT: KHÔNG làm nhánh chủ cuộc đọc bản giữ cùng link – HC-13, sao lưu – HC-14).

- `/s/{khoa}/tep/{k}`, `/s/{khoa}/xem/{k}`: `k` = số thứ tự 1..N của tệp trong các tin AI trang đang vẽ (cùng `_tin_toi_moc`);
  tin sau mốc / tin lỗi / thẻ / k sai / `..` / liên kết mềm → 404; thu hồi, cuộc Đã xóa → 404 (lấy lại → 200); xem > 5 MB → 413;
  máy chặn → 403; chế độ an toàn → 503; đầu phản hồi đọc qua `TestClient(app)`.
- T6-05: thư mục `<dữ liệu>/chiase_tep/<id link>/` chép tệp của tin ≤ mốc (`<mã tin>_<số>`); +04 ngày + `don_tam_luot` → vẫn tải
  được; cuộc không chia sẻ → đã dọn; dời mốc thêm tệp; thu hồi / xóa hẳn → thư mục mất; Đã xóa giữ; chép lỗi → vòng giờ bù.
"""
import os
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p15_chiase import NenP15, UA
from maychu.dulieu import ketnoi, maso
from maychu.hethong import antoan
from maychu.hethong.mohinh import chiase, loidan, trochuyen

GOC = Path(__file__).resolve().parents[2]
HTML = b"<!doctype html><title>Bao cao</title><p>so mau</p>"
XLSX = b"PK\x03\x04 so mau xlsx"


class NenT604(NenP15):
    def tin_tep(self, ht, tep: dict, vai="ai", **k) -> tuple[str, Path]:
        """01 tin AI có `tep_json` (tên tương đối trong thư mục lượt gốc) – như `test_p19_duyet_ghitep.tin_ai`."""
        goc = maso.tao()
        d = loidan.tao_thumuc(loidan.thumuc_luot(goc, self.dl))
        for ten, than in tep.items():
            (d / ten).parent.mkdir(parents=True, exist_ok=True)
            (d / ten).write_bytes(than)
        phu = {"luot_goc": goc, **k.pop("phu", {})}
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            t = trochuyen._ghi_tin(cn, ht, vai, k.pop("chu", "Đã tạo tệp."), trangthai=k.pop("trangthai", "xong"), phu=phu,
                                   tep=[{"ten": x, "co": len(v), "bam": "0" * 64} for x, v in tep.items()])
        return t["id"], d

    def lam_link(self, dat_dc=None):
        c, ht = self.khach(), self.cuoc("Đối soát tuần 48")
        self.tin(ht, "Lập bảng đối soát.")
        t1, d1 = self.tin_tep(ht, {"bao_cao.html": HTML, "so_lieu.xlsx": XLSX})
        ma = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
        if dat_dc:
            self.post(c, f"/chiase/{ma}/doi", {"duongdan": dat_dc})
        return c, ht, ma, t1, d1

    def id_link(self, ma):
        return self.h18(ma, "id")


class KiemT604(NenT604):
    def test_t604_tai_xem(self):
        c, ht, ma, t1, _ = self.lam_link()
        self.tin_tep(ht, {"sau_moc.txt": b"x"})                                                  # tin sau mốc: không công khai
        k = self.cong()
        r = k.get(f"/s/{ma}/tep/1", headers=UA)
        self.assertEqual((r.status_code, r.content), (200, HTML))
        h = r.headers
        self.assertEqual((h["content-type"], h["content-disposition"], h["content-security-policy"], h["cache-control"],
                          h["x-content-type-options"], h["x-robots-tag"]),
                         ("application/octet-stream", "attachment; filename*=UTF-8''bao_cao.html", "sandbox", "no-store", "nosniff",
                          chiase.ROBOTS))
        self.assertEqual(k.get(f"/s/{ma}/tep/2", headers=UA).content, XLSX)
        for sai in ("3", "0", "-1", "abc", "1.0", "01x", "²", "٢", "01", "1" * 20, "１"):   # QA KT-0110-C56-01: chỉ chữ số ASCII
            self.assertEqual(k.get(f"/s/{ma}/tep/{sai}", headers=UA).status_code, 404, sai)
        r = k.get(f"/s/{ma}/xem/1", headers=UA)
        self.assertEqual((r.status_code, r.content, r.headers["content-type"]), (200, HTML, "text/html; charset=utf-8"))
        from maychu.web import api
        self.assertEqual((r.headers["content-security-policy"], r.headers["referrer-policy"], r.headers["x-robots-tag"],
                          r.headers["cache-control"]), (api.CSP_XEM_TRANG, "no-referrer", chiase.ROBOTS, "no-store"))
        self.assertEqual(k.get(f"/s/{ma}/xem/2", headers=UA).status_code, 404)                 # .xlsx chỉ tải
        for sai in ("²", "٢", "0", "01"):                                                        # QA KT-0110-C56-01: /xem cũng 404, không 500
            self.assertEqual(k.get(f"/s/{ma}/xem/{sai}", headers=UA).status_code, 404, sai)
        self.post(c, f"/chiase/{ma}/doi", {"duongdan": "doi-soat-48"})                          # địa chỉ tự đặt cũng mở được
        self.assertEqual(k.get("/s/doi-soat-48/tep/1", headers=UA).content, HTML)

    def test_t604_404_403_503_413(self):
        c, ht, ma, t1, d1 = self.lam_link()
        k = self.cong()
        self.assertEqual(k.get(f"/s/{ma}/tep/1", headers={"user-agent": "Mozilla/5.0 GPTBot/1.2"}).status_code, 403)
        with mock.patch.dict(antoan.CHE_DO, {"an_toan": True}):
            self.assertEqual(k.get(f"/s/{ma}/tep/1", headers=UA).status_code, 503)
        self.dat(ht, trangthai="daxoa")                                                          # QĐ729: Đã xóa → 404, lấy lại → 200
        self.assertEqual(k.get(f"/s/{ma}/tep/1", headers=UA).status_code, 404)
        self.dat(ht, trangthai="dung")
        self.assertEqual(k.get(f"/s/{ma}/tep/1", headers=UA).status_code, 200)
        # tin lỗi, tin thẻ, .., liên kết mềm: không thành số thứ tự / 404
        ht2 = self.cuoc("Cuộc 2")
        self.tin(ht2, "Hỏi")
        self.tin_tep(ht2, {"loi.txt": b"l"}, trangthai="loi")
        self.tin_tep(ht2, {"the.txt": b"t"}, phu={"loai": "xin_duyet"})
        tl, dl2 = self.tin_tep(ht2, {"ngoai.txt": b"n"})
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            cn.execute("UPDATE tinnhan SET tep_json = ? WHERE id = ?", ('[{"ten": "../ngoai.txt", "co": 1}, {"ten": "lk.txt", "co": 1}]', tl))
            cn.commit()
        try:
            (dl2 / "lk.txt").symlink_to(dl2 / "ngoai.txt")
        except (OSError, NotImplementedError):
            pass
        lon, _ = self.tin_tep(ht2, {"lon.html": b"<p>" + b"x" * (5 * 1024 * 1024)})
        ma2 = self.post(c, f"/trochuyen/{ht2}/chiase")["ma_lienket"]
        self.assertEqual([k.get(f"/s/{ma2}/tep/{i}", headers=UA).status_code for i in (1, 2)], [404, 404])   # ../ và liên kết mềm
        self.assertEqual(k.get(f"/s/{ma2}/tep/3", headers=UA).status_code, 200)                    # lon.html: tải được
        self.assertEqual(k.get(f"/s/{ma2}/xem/3", headers=UA).status_code, 413)                    # xem > 5 MB
        self.assertEqual(k.get(f"/s/{ma2}/tep/4", headers=UA).status_code, 404)                    # tin lỗi, thẻ không tính
        self.post(c, f"/chiase/{ma}/thuhoi")
        self.assertEqual(k.get(f"/s/{ma}/tep/1", headers=UA).status_code, 404)
        r = k.get("/s/khong-co/tep/1", headers=UA)
        self.assertEqual((r.status_code, r.headers["cache-control"], r.headers["content-security-policy"]), (404, "no-store", chiase.CSP))

    def test_t604_csp_va_dau_rieng(self):   # CPO QD731-PT-TL + T604-HOI-TL: chỉ thêm allow-downloads, không chạy mã, không mở tab mới
        self.assertTrue(chiase.CSP.startswith("sandbox allow-downloads;"))
        for cam in ("allow-scripts", "allow-popups", "allow-same-origin", "allow-forms"):
            self.assertNotIn(cam, chiase.CSP)
        from maychu import khoidong
        for duong in ("/s/abc/tep/1", "/s/abc/xem/12"):
            self.assertTrue(any(m.fullmatch(duong) for m in khoidong.DUONG_DAU_RIENG), duong)

    def test_t604_trang_co_the_tep(self):   # thẻ tệp trên trang: liên kết theo đường link + số thứ tự, 0 target _blank, đã dọn → câu R10
        c, ht, ma, t1, d1 = self.lam_link(dat_dc="doi-soat-48")
        html = self.cong().get("/s/doi-soat-48", headers=UA).text
        for v in ('href="/s/doi-soat-48/xem/1"', 'href="/s/doi-soat-48/tep/1" download', 'href="/s/doi-soat-48/tep/2" download',
                  "bao_cao.html", "so_lieu.xlsx"):
            self.assertIn(v, html)
        self.assertNotIn('href="/s/doi-soat-48/xem/2"', html)                                    # .xlsx không có nút Xem
        self.assertNotIn("_blank", html)
        self.assertNotIn("<script", html.lower())
        import shutil
        shutil.rmtree(chiase.thumuc_tep(self.id_link(ma), self.dl), ignore_errors=True)
        shutil.rmtree(d1, ignore_errors=True)                                                    # cả bản link và thư mục lượt đã mất
        html = self.cong().get("/s/doi-soat-48", headers=UA).text
        self.assertIn(trochuyen.CHU_TEP_DA_DON, html)
        self.assertNotIn('href="/s/doi-soat-48/tep/1"', html)


class KiemT605(NenT604):
    def test_t605_giu_tep_qua_03_ngay(self):
        c, ht, ma, t1, d1 = self.lam_link()
        thu = chiase.thumuc_tep(self.id_link(ma), self.dl)
        self.assertEqual(sorted(p.name for p in thu.iterdir()), [f"{t1}_0", f"{t1}_1"])
        self.assertEqual((thu / f"{t1}_0").read_bytes(), HTML)
        ht3 = self.cuoc("Không chia sẻ")                                                          # cuộc không chia sẻ: vẫn dọn 03 ngày
        t3, _ = self.tin_tep(ht3, {"rieng.txt": b"r"})
        loidan.don_tam_luot(self.dl, bay=time.time() + 4 * 86400)
        self.assertFalse(d1.exists())
        r = self.cong().get(f"/s/{ma}/tep/1", headers=UA)
        self.assertEqual((r.status_code, r.content), (200, HTML))
        with self.assertRaises(trochuyen.LoiDuyet) as e:
            trochuyen.tep_ai(t3, 0, self.ng, self.dl)
        self.assertEqual(e.exception.ma, "da_don")
        t = trochuyen.tep_ai(t1, 0, self.ng, self.dl)                                            # QĐ740 (HC-13): chủ cuộc đọc bản giữ cùng link
        self.assertEqual(Path(t["duong"]).read_bytes(), HTML)
        self.assertEqual(c.get(f"/api/trochuyen/tin/{t1}/tep/0").content, HTML)                   # A36
        self.assertEqual(c.get(f"/api/trochuyen/tin/{t1}/xem/0").content, HTML)                   # A37
        with self.assertRaises(trochuyen.LoiDuyet) as e:                                          # tin của link không có bản giữ (tệp 2 chưa chép) → vẫn đã dọn
            trochuyen.tep_ai(t1, 5, self.ng, self.dl)
        con = lambda: [x["con"] for x in next(t for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if t["id"] == t1)["tep"]]
        self.assertEqual(con(), [True, True])                                                     # thẻ tệp phần mềm: còn (bản giữ cùng link)
        with mock.patch.object(trochuyen, "_ban_giu_link", side_effect=AssertionError("mở Bot mỗi tệp")):   # CDA mục 35 NÊN:
            self.assertEqual(con(), [True, True])                                                 # xem đọc id link sống 01 lần
        self.post(c, f"/chiase/{ma}/thuhoi")                                                      # link thu hồi → thư mục mất → đã dọn
        self.assertEqual(con(), [False, False])
        with self.assertRaises(trochuyen.LoiDuyet) as e:
            trochuyen.tep_ai(t1, 0, self.ng, self.dl)
        self.assertEqual(e.exception.ma, "da_don")
        r = c.get(f"/api/trochuyen/tin/{t1}/tep/0")
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (404, "da_don"))

    def test_t605_doi_moc_thu_hoi_xoa(self):
        c, ht, ma, t1, d1 = self.lam_link()
        idl = self.id_link(ma)
        thu = chiase.thumuc_tep(idl, self.dl)
        t2, _ = self.tin_tep(ht, {"moi.txt": b"m"})
        self.assertNotIn(f"{t2}_0", {p.name for p in thu.iterdir()})                             # tin sau mốc chưa chép
        self.post(c, f"/trochuyen/{ht}/chiase")                                                   # "Cập nhật tới tin mới nhất"
        self.assertIn(f"{t2}_0", {p.name for p in thu.iterdir()})
        self.dat(ht, trangthai="daxoa")                                                           # Đã xóa: giữ thư mục
        self.assertTrue(thu.is_dir())
        self.dat(ht, trangthai="dung")
        self.post(c, f"/chiase/{ma}/thuhoi")                                                      # thu hồi: thư mục mất, 404
        self.assertFalse(thu.exists())
        self.assertEqual(self.cong().get(f"/s/{ma}/tep/1", headers=UA).status_code, 404)
        ma2 = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
        thu2 = chiase.thumuc_tep(self.id_link(ma2), self.dl)
        self.assertTrue(thu2.is_dir())
        self.dat(ht, trangthai="daxoa")
        trochuyen.xoa_han(ht, self.dl)                                                            # xóa hẳn: thư mục mất, 0 dòng H18
        self.assertFalse(thu2.exists())
        self.assertEqual(self.so_dong(ht), (0, None))

    def test_t605_chep_loi_vong_gio_bu(self):
        with mock.patch.object(chiase, "_chep_mot", side_effect=OSError("đĩa bận")), self.assertLogs("maychu.web.api", "WARNING"):
            c, ht, ma, t1, d1 = self.lam_link()
        thu = chiase.thumuc_tep(self.id_link(ma), self.dl)
        self.assertFalse(any(thu.glob("*")) if thu.exists() else False)
        rac = chiase.thumuc_tep(maso.tao(), self.dl)                                               # thư mục của link không còn dòng H18
        rac.mkdir(parents=True)
        chiase.dong_bo_tep(self.dl)
        self.assertEqual(sorted(p.name for p in thu.iterdir()), [f"{t1}_0", f"{t1}_1"])
        self.assertFalse(rac.exists())
        lich = (GOC / "maychu" / "hethong" / "giamsat" / "lich.py").read_text(encoding="utf-8")
        self.assertLess(lich.index("chiase.dong_bo_tep"), lich.index("loidan.don_tam_luot"))     # chép bù TRƯỚC khi dọn 03 ngày

    def test_n_t605_1_link_moi_giua_chung(self):   # CDA phiếu 23 mục 33: A19 tạo link + thư mục SAU khi vòng giờ đã đọc danh sách
        c, ht, ma, t1, d1 = self.lam_link()
        moi = {}
        goc = chiase.chep_tep

        def chep_va_chen(ma_lk, thumuc=None):
            if not moi:   # như 01 lượt A19 khác commit + chép xong giữa chừng vòng giờ
                ht2 = self.cuoc("Mới giữa chừng")
                self.tin(ht2, "Hỏi")
                moi["ma"] = chiase.tao(ht2, self.ng, self.dl)["ma_lienket"]
                moi["thu"] = chiase.thumuc_tep(self.id_link(moi["ma"]), self.dl)
                moi["thu"].mkdir(parents=True)
                (moi["thu"] / "x_0").write_bytes(b"x")
            return goc(ma_lk, thumuc)
        with mock.patch.object(chiase, "chep_tep", side_effect=chep_va_chen):
            chiase.dong_bo_tep(self.dl)
        self.assertTrue((moi["thu"] / "x_0").is_file())                                           # thư mục link mới còn nguyên

    def test_t605_khong_chep_ngoai_thu_muc(self):
        c, ht = self.khach(), self.cuoc("Lạ")
        self.tin(ht, "Hỏi")
        tl, d = self.tin_tep(ht, {"that.txt": b"t"})
        (d.parent / "ngoai.txt").write_bytes(b"bi mat")
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            cn.execute("UPDATE tinnhan SET tep_json = ? WHERE id = ?", ('[{"ten": "../ngoai.txt", "co": 6}, {"ten": "that.txt", "co": 1}]', tl))
            cn.commit()
        ma = self.post(c, f"/trochuyen/{ht}/chiase")["ma_lienket"]
        thu = chiase.thumuc_tep(self.id_link(ma), self.dl)
        self.assertEqual(sorted(p.name for p in thu.iterdir()), [f"{tl}_1"])
        if os.name != "nt":
            self.assertEqual(thu.stat().st_mode & 0o777, 0o700)
            self.assertEqual((thu / f"{tl}_1").stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
