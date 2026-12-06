"""Bài kiểm 0.11.0 P12 – T2-06 [DL] (PD41; QĐ644 (3); QĐ645 (03), (09), (10); F08 CDA `viecnen_chung`; CDA phiếu 18 mục 15.7
(3); QĐ721 khuôn so băm vùng khóa của mã tham khảo MIT – ghi nguồn).

Nút "AI viết lại mô tả": 01 lượt `congai.goi(loai_viec="viecnen_chung")`, AI chỉ viết `ten`, `mota`, `khinao`; máy băm VÙNG
KHÓA (khối đầu tệp trừ 03 trường đó + cả thân) trước / sau – khác thì bỏ kết quả AI, giữ bản đề xuất cũ. Cờ của lượt: không chọn
/ không chèn thân kỹ năng (`_chon_kn`), không khai công cụ đọc kỹ năng (`_co_kn_cc`), không chép `_kynang/`; phần cố định (lõi +
danh sách + hồ sơ) giữ nguyên từng byte. CLI giả – 0 lượt AI thật (lượt thật dời lượt B, Q2-19).
"""
import json
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p12 import CO_NODE, H, MONG_SUA, chay_kn, doc, js_json, tep_kynang
from kiemthu.ban0110.khung_p8 import MAU, than
from kiemthu.ban0110.test_pd33_dem_dung import NenP8Goi
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, kynang, loidan, quytac
from maychu.hethong.mohinh import danhmuc_mohinh as dm

GOC = Path(__file__).resolve().parents[2]
THAN = "# Phân tích dữ liệu nghiệp vụ\n\n## Cách làm\n\nBước 1: lấy số kỳ này.\nBước 2: so kỳ trước.\n"
# Tệp đề xuất: mota quá 150 ký tự, khinao thiếu phần – AI viết lại 03 trường
SAI = tep_kynang(ma="phan-tich-moi", ten="Phân tích mới", mota="m" * 176, khinao="Hành động – phân tích", than=THAN)
DUNG3 = {"ten": "Phân tích dữ liệu nghiệp vụ", "mota": "Phân tích số liệu bán hàng, chi phí; tách nguyên nhân chênh lệch.",
         "khinao": "Hành động – phân tích, so sánh · Đối tượng – doanh thu, chi phí · Cách làm – số kỳ này so kỳ trước"}


def dong_claude(chu: str) -> str:
    return json.dumps({"type": "result", "subtype": "success", "result": chu, "usage": {"input_tokens": 1, "output_tokens": 1}})


class NenPD41(NenP8Goi):
    def setUp(self):
        super().setUp()
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        self.tra = dong_claude(json.dumps(DUNG3, ensure_ascii=False))
        self.ld = []

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        self.vao.append(vao)
        if congai.CO_LOIDAN_CLAUDE in lenh:
            p = Path(lenh[lenh.index(congai.CO_LOIDAN_CLAUDE) + 1])
            self.ld.append(p.read_text(encoding="utf-8") if p.exists() else None)
        import subprocess
        return subprocess.CompletedProcess(lenh, 0, self.tra, "")

    def tao(self):
        kq = kynang.tao_de_xuat(SAI.encode("utf-8"), self.nguoi, thumuc=self.dl)
        self.assertNotIn("loi", kq, kq)
        return kq["ma_dx"]

    def viet(self, ma):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            return kynang.ai_viet_lai(ma, self.nguoi, thumuc=self.dl)


class KiemPD41(NenPD41):
    def test_pd41_dung_03_truong_qua_kiem_khuon(self):
        ma = self.tao()
        kq = self.viet(ma)
        self.assertIsNone(kq.get("loi_ai"), kq)
        moi = quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"]
        self.assertEqual(quytac.kiem_khuon(moi, kynang.ma_dang_co(self.dl), 50000), [])
        t = quytac.doc_dau_tep(moi)
        self.assertEqual({k: t["truong"][k][0] for k in ("ten", "mota", "khinao")}, DUNG3)
        self.assertEqual(t["than"], quytac.doc_dau_tep(quytac.chuan_chu(SAI))["than"])          # thân giữ từng ký tự
        self.assertEqual(quytac.bam_vung_khoa(moi), quytac.bam_vung_khoa(quytac.chuan_chu(SAI)))
        self.assertEqual(len(self.lenh), 1)                                                        # đúng 01 lượt AI
        self.assertIn("phan-tich-moi", self.vao[-1])                                               # tệp đi trong câu là dữ liệu

    def test_pd41_ai_sua_than_bi_tu_choi(self):
        ma = self.tao()
        cu = quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"]
        sua_than = quytac.chuan_chu(SAI).replace("Bước 2: so kỳ trước.", "Bước 2: AI tự đổi thân.").replace("m" * 176, "Mô tả ngắn.")
        for tra in (sua_than, "```\n" + sua_than + "\n```"):
            with self.subTest(tra=tra[:12]):
                self.tra = dong_claude(tra)
                kq = self.viet(ma)
                self.assertTrue(kq["loi_ai"].startswith("AI chưa viết được: "), kq)
                self.assertTrue(kq["loi_ai"].endswith(". Thử lại hoặc tự sửa tệp rồi tải lại."), kq)
                self.assertEqual(quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"], cu)               # giữ bản đề xuất cũ
        # trả thêm trường lạ / thiếu trường / chữ có xuống dòng → từ chối
        for tra in ({**DUNG3, "kieu": "phuluc"}, {"ten": "x", "mota": "y"}, {**DUNG3, "mota": "a\nb"}, "không phải JSON"):
            self.tra = dong_claude(tra if isinstance(tra, str) else json.dumps(tra, ensure_ascii=False))
            self.assertTrue(self.viet(ma)["loi_ai"])
            self.assertEqual(quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"], cu)
        # 03 trường đúng khóa nhưng vẫn sai khuôn (mota > 150) → không nhận
        self.tra = dong_claude(json.dumps({**DUNG3, "mota": "z" * 151}, ensure_ascii=False))
        self.assertTrue(self.viet(ma)["loi_ai"])
        self.assertEqual(quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"], cu)

    def test_pd41_ai_tra_ca_tep_chi_doi_03_truong_van_nhan(self):
        ma = self.tao()
        s = quytac.chuan_chu(SAI)
        tep = s.replace("m" * 176, DUNG3["mota"]).replace("khinao: Hành động – phân tích", "khinao: " + DUNG3["khinao"])
        self.tra = dong_claude(tep.replace("ten: Phân tích mới", "ten: " + DUNG3["ten"]))
        self.assertIsNone(self.viet(ma).get("loi_ai"))
        self.assertEqual(quytac.doc_dau_tep(quytac.doc_de_xuat(ma, self.dl)["tep"][0]["moi"])["than"], quytac.doc_dau_tep(s)["than"])

    def test_pd41_loi_ai_thu_lai(self):
        ma = self.tao()
        with mock.patch.object(congai, "goi", return_value={"loi": "hết hạn mức phiên 05 giờ của gói", "bo_qua": []}):
            kq = kynang.ai_viet_lai(ma, self.nguoi, thumuc=self.dl)
        self.assertEqual(kq["loi_ai"], MONG_SUA["10"].replace("{lý do}", "hết hạn mức phiên 05 giờ của gói"))

    def test_pd41_co_luot_khong_chen_kynang_giu_phan_codinh(self):
        """Thân tệp đang sửa khớp 01 kỹ năng đang dùng (MAU[0]) – lượt thường chèn thân kỹ năng; lượt viết lại: 0 chèn, 0 gọi chọn,
        0 khai công cụ; phần cố định (tệp lời dặn Claude) giống từng byte lượt `viecnen_chung` thường."""
        ma_kn, ten_kn, mota_kn, kn_kn = MAU[0]
        chu = tep_kynang(ma="phan-tich-du-lieu-nghiep-vu", ten=ten_kn, mota="m" * 160, khinao=kn_kn, than=than(ma_kn))
        kq = kynang.tao_de_xuat(chu.encode(), self.nguoi, thumuc=self.dl)
        self.assertNotIn("loi", kq, kq)
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Phân tích dữ liệu nghiệp vụ: " + mota_kn, loai_viec="viecnen_chung", nguoi_id=self.nguoi, thumuc=self.dl)
        self.assertIn("Thân kỹ năng:", self.vao[-1])                                             # lượt thường: có chèn (đối chứng)
        ld_thuong = self.ld[-1]
        with mock.patch.object(congai, "_chon_kn", wraps=congai._chon_kn) as chon, \
                mock.patch.object(congai, "_co_kn_cc", wraps=congai._co_kn_cc) as cc, \
                mock.patch.object(kynang, "chep_vao_luot", wraps=kynang.chep_vao_luot) as chep, \
                mock.patch.object(congai, "goi", wraps=congai.goi) as goi:
            self.viet(kq["ma_dx"])
        self.assertEqual(goi.call_count, 1)
        self.assertEqual(goi.call_args.kwargs.get("loai_viec"), "viecnen_chung")                 # F08 CDA
        self.assertTrue(goi.call_args.kwargs.get("bo_kynang"))
        chon.assert_not_called()
        cc.assert_not_called()
        chep.assert_not_called()
        self.assertNotIn("Thân kỹ năng:", self.vao[-1])
        self.assertNotIn(congai.CO_LOIDAN_CLAUDE + "x", " ".join(self.lenh[-1]))
        self.assertEqual(self.ld[-1], ld_thuong)                                                 # phần cố định giữ từng byte
        # G04: 01 dòng của lượt, không có nội dung tệp
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            dong = cn.execute("SELECT * FROM nhatky_ai").fetchall()
        finally:
            cn.close()
        self.assertFalse([x for x in dong if any(isinstance(v, str) and ("m" * 40 in v or "Bước 1 của" in v) for v in x)])

    def test_pd41_duong_api(self):
        ma = self.tao()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.nguoi, "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            r = TestClient(khoidong.app).post(f"/api/kynang/de_xuat/{ma}/ai_viet_lai", json={"so": 0}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIsNone(r.json()["loi_ai"])
        self.assertTrue(r.json()["dx"]["duyet_duoc"])

    def test_pd41_mit_va_nguon(self):
        q = (GOC / "maychu/hethong/mohinh/quytac.py").read_text(encoding="utf-8")
        dong = next(x for x in q.splitlines() if "Phần lấy từ mã nguồn bên thứ ba" in x)
        self.assertIn("40774792", dong)
        self.assertIn("MIT", dong)
        so = (GOC / "tailieu/Songuongoc.md").read_text(encoding="utf-8")
        hang = [x for x in so.splitlines() if "40774792" in x and "quytac.py" in x]   # SUA-M13-UT thêm 01 dòng 40774792 khác (khối M13_TK app.js)
        self.assertEqual(len(hang), 1)
        self.assertIn("`maychu/hethong/mohinh/quytac.py`", hang[0])
        self.assertIn("improvement_skill_patch.py", hang[0])
        gp = (GOC / "tailieu/Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertTrue([x for x in gp.splitlines() if x.startswith("| " + "JA" + "VIS") and "| MIT |" in x and "Copyright (c)" in x])

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd41_giaodien_cho_va_loi(self):
        loi = [{"dong": 5, "ma_loi": "mota_dai", "chu": "Dòng 5 · Mô tả (mota) dài 176 ký tự, tối đa 150", "sua": "ai",
                "cach_sua": 'Rút 26 ký tự; đưa ví dụ xuống mục "Khi nào dùng".'}]
        h = chay_kn("KN.aiViet = {dang: true}; const a = knKhoiLoi(" + js_json(loi) + "); KN.aiViet = {loi: 'AI chưa viết được: x. Thử lại hoặc"
                    " tự sửa tệp rồi tải lại.'}; const b = knKhoiLoi(" + js_json(loi) + "); console.log(JSON.stringify({a, b}));")
        self.assertIn(MONG_SUA["09"], h["a"])
        self.assertNotIn("data-kn-ai", h["a"])                                                    # đang chạy: không bấm lần 02
        self.assertIn("AI chưa viết được: x.", h["b"])
        self.assertIn(">" + MONG_SUA["10b"] + "<", h["b"])
        self.assertIn("data-kn-ai", h["b"])


if __name__ == "__main__":
    unittest.main()
