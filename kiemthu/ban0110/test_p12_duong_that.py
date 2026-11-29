"""Bài kiểm 0.11.0 P12 – đường thật (bài học L-C1-1; QĐ681 (4)): mỗi đường gọi mới của P12 đi ĐÚNG ĐƯỜNG THẬT.

(1) lấy dữ liệu từ máy chủ thật (TestClient: A13 tải lên → 422 có gợi ý sửa / 200 có mục tách; đề xuất thật);
(2) chạy hàm giao diện THẬT của khối `// <KYNANG>` (app.js, node) trên dữ liệu đó – ghi lại lời gọi `fetch` / `api` mà giao diện gửi;
(3) gửi NGUYÊN lời gọi đó (đường, chuỗi hỏi, thân) lên đường thật → mã trả về + dữ liệu đúng.
Hợp đồng ghi bằng tên trường cụ thể:
- A13 422 `detail`: `loi[].{dong, ma_loi, chu, cach_sua, sua, chon[].{kieu, ten}, ma_de_xuat}`, `tach[].{so, ten, so_kytu}`, `tu_dong`;
  A13 200 lõi trong khoảng cảnh báo: `tach`.
- A43 POST /api/kynang/de_xuat?kieu=&ma=&tach= (thân = byte tệp) → `{ma_dx, het_han, than_giu, duyet_duoc, da_sua,
  tep[].{so, kieu, ma, ten, moi_tao, hang[].{truong, truoc, sau}, loi}}`.
- A44 GET /api/kynang/de_xuat/{ma_dx} → như A43 · A45 POST …/duyet → `{ma, chu, nhac, tep[].{kieu, ma, ban, chu}}` ·
  A46 POST …/bo → `{bo}` · A47 POST …/ai_viet_lai `{so}` → `{dx, loi_ai}`.
"""
import json
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p12 import CO_NODE, NenP12, bo_kieu, chay_kn, js_json, tep_kynang, tep_loi_dai, tep_phuluc
from kiemthu.ban0110.test_pd41_ai_khoa_than import DUNG3, SAI as SAI_AI
from maychu.hethong.mohinh import congai, kynang, quytac

SAI = bo_kieu(tep_kynang(ma="phan-tich-thu", mota="Mô tả bản sửa."))


def bam(du_lieu: dict, nut: dict, tra: list) -> list:
    """Chạy `nutKynang({}, nut)` của app.js với KN = `du_lieu` (dữ liệu máy chủ thật); trả các lời gọi giao diện đã gửi."""
    dat = "".join(f"KN.{k} = {js_json(v)}; " for k, v in du_lieu.items())
    return chay_kn("KN.tep = {name: 'tep.md'}; " + dat + "TRA = " + js_json(tra) + ";\n(async () => { await nutKynang({}, "
                   + js_json(nut) + "); console.log(JSON.stringify(GOI)); })();")


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemP12DuongThat(NenP12):
    def setUp(self):
        super().setUp()
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu").encode(), self.ng, self.dl))
        self.c = self.khach()

    def gui_fetch(self, g, chu: str):
        self.assertEqual((g["cach"], g["phuongthuc"], g["than_la_tep"]), ("fetch", "POST", True), g)
        self.assertEqual(g["dau"].get("X-IGM360"), "1")
        return self.c.post(g["u"], content=chu.encode("utf-8"), headers=g["dau"])

    def gui_api(self, g):
        self.assertEqual(g["cach"], "api", g)
        return self.c.post("/api" + g["u"], json=g["b"] or {}, headers={"X-IGM360": "1"})

    def test_duong_that_sua_tu_dong_roi_duyet(self):
        r = self.tai(self.c, SAI)                                                        # (1) A13 thật → 422
        self.assertEqual(r.status_code, 422, r.text)
        ct = r.json()["detail"]
        self.assertEqual(ct["loi"][0]["sua"], "tu_dong")
        g = bam({"loi": ct["loi"], "tudong": ct["tu_dong"]}, {"knSua": ""}, [{"status": 200, "du": {}}])   # (2) nút Sửa tự động
        r = self.gui_fetch(g[0], SAI)                                                     # (3) A43 thật
        self.assertEqual(r.status_code, 200, r.text)
        dx = r.json()
        self.assertTrue(dx["duyet_duoc"])
        self.assertEqual(dx["tep"][0]["hang"][0]["truong"], "kieu")
        html = chay_kn("console.log(JSON.stringify(knKhoiTruocSau(" + js_json(dx) + ")));")     # vẽ trước / sau từ dữ liệu thật
        self.assertIn("<ins>", html)
        self.assertEqual(self.c.get("/api/kynang/de_xuat/" + dx["ma_dx"], headers={"X-IGM360": "1"}).json()["ma_dx"], dx["ma_dx"])
        g = bam({"dx": dx}, {"knDuyet": ""}, [{"status": 200, "du": {"ma": "phan-tich-thu", "chu": "x", "nhac": "y"}}])
        self.assertEqual(g[0]["u"], "/kynang/de_xuat/" + dx["ma_dx"] + "/duyet")
        r = self.gui_api(g[0])                                                            # A45 thật
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(set(r.json()) >= {"ma", "chu", "nhac", "tep"}, True)
        self.assertEqual([x["phienban"] for x in self.g13("phan-tich-thu")], [1, 2])

    def test_duong_that_chon_loai(self):
        chu = bo_kieu(tep_kynang(ma="ke-hoach-moi"))
        ct = self.tai(self.c, chu).json()["detail"]
        dong = next(x for x in ct["loi"] if x["sua"] == "chon_kieu")
        g = bam({"loi": ct["loi"]}, {"knKieu": dong["chon"][0]["kieu"]}, [{"status": 200, "du": {}}])
        self.assertIn("kieu=kynang", g[0]["u"])
        r = self.gui_fetch(g[0], chu)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(quytac.doc_de_xuat(r.json()["ma_dx"], self.dl)["tep"][0]["moi"].startswith("---\nkieu: kynang\n"))

    def test_duong_that_dung_ma_nay(self):
        chu = tep_phuluc(ma="phan-tich-thu")
        ct = self.tai(self.c, chu).json()["detail"]
        dong = next(x for x in ct["loi"] if x["sua"] == "dung_ma")
        g = bam({"loi": ct["loi"]}, {"knDungma": dong["ma_de_xuat"]}, [{"status": 200, "du": {}}])
        r = self.gui_fetch(g[0], chu)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn("\nma: " + dong["ma_de_xuat"] + "\n", quytac.doc_de_xuat(r.json()["ma_dx"], self.dl)["tep"][0]["moi"])

    def test_duong_that_tach_phu_luc(self):
        self.can_git()
        chu = tep_loi_dai(9000)
        r = self.tai(self.c, chu)
        self.assertEqual(r.status_code, 200, r.text)
        tach = r.json()["tach"]
        g = chay_kn("KN.tep = {name: 'tep.md'}; KN.tach = " + js_json(tach) + "; CHON = [{checked: true, dataset: {knMuc: '"
                    + str(tach[0]["so"]) + "'}}, {checked: false, dataset: {knMuc: '" + str(tach[1]["so"]) + "'}}];"
                    " TRA = [{status: 200, du: {}}]; (async () => { await nutKynang({}, {knTach: ''}); console.log(JSON.stringify(GOI)); })();")
        self.assertIn("tach=3", g[0]["u"])
        r = self.gui_fetch(g[0], chu)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([x["kieu"] for x in r.json()["tep"]], ["quytac_chung", "phuluc"])

    def test_duong_that_ai_viet_lai_va_bo(self):
        ct = self.tai(self.c, SAI_AI).json()["detail"]
        self.assertTrue([x for x in ct["loi"] if x["sua"] == "ai"])
        g = bam({"loi": ct["loi"]}, {"knAi": ""}, [{"status": 200, "du": {"ma_dx": "X"}}, {"status": 200, "du": {"dx": None}}])
        r = self.gui_fetch(g[0], SAI_AI)                                                   # bước 1: tạo bản đề xuất (A43)
        self.assertEqual(r.status_code, 200, r.text)
        dx = r.json()
        g = bam({"dxCho": dx, "loi": ct["loi"]}, {"knAi": ""}, [{"status": 200, "du": {"dx": dx, "loi_ai": None}}])
        self.assertEqual(g[0]["u"], "/kynang/de_xuat/" + dx["ma_dx"] + "/ai_viet_lai")
        self.assertEqual(set(g[0]["b"]), {"so"})
        with mock.patch.object(congai, "goi", return_value={"chu": json.dumps(DUNG3, ensure_ascii=False), "bo_qua": []}):   # AI giả
            r = self.gui_api(g[0])                                                        # bước 2: A47 thật (CLI giả)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIsNone(r.json()["loi_ai"])
        self.assertTrue(r.json()["dx"]["duyet_duoc"])
        g = bam({"dx": r.json()["dx"]}, {"knBo": ""}, [{"status": 200, "du": {"bo": True}}])
        self.assertEqual(g[0]["u"], "/kynang/de_xuat/" + dx["ma_dx"] + "/bo")
        self.assertEqual(self.gui_api(g[0]).status_code, 200)                             # A46 thật
        self.assertFalse((self.thu_muc_dx() / (dx["ma_dx"] + ".json")).exists())


if __name__ == "__main__":
    unittest.main()
