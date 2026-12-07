"""Bài kiểm 0.11.1 cụm 10 T10-13 – mức suy nghĩ theo loại việc, phía máy chủ (T08; QĐ435, QĐ441, QĐ546 (5), QĐ777;
CDA phiếu 23 mục 133.3 D1–D6).

Hợp đồng 02 đầu (QĐ738 (1)):
- GET /api/mohinh/mucsuynghi → 200 {"muc": {"<loại việc>": "<mức>"}} – chỉ loại việc đã đặt; loại việc chưa đặt không có khóa
  (trang hiện mức mặc định của mô hình). Mọi vai trò đã đăng nhập.
- POST /api/mohinh/mucsuynghi {"loai_viec": "baocaosang", "muc": "high" | null} → 200 {"muc": {...}} (cả bảng sau khi ghi);
  null = về mặc định của mô hình. Lỗi {"detail", "ma"}: 400 sai_than (thân > 1 KB dừng đọc / không phải JSON) · 400 sai_loai_viec
  (không có trong LOAI_VIEC) · 400 sai_muc (ngoài danh sách cố định MUC_CLAUDE ∪ MUC_CODEX – không có "none" / "Tắt").
  F04 `mohinh` / `doi_muc_loaiviec` 01 dòng khi giá trị đổi. Ví dụ: api('/mohinh/mucsuynghi', {loai_viec: 'dexuat', muc: 'low'}).
- Lúc chạy lượt (D4): mức cuộc (H07) > mức loại việc > mặc định (câu đơn giản → Thấp, mức mặc định của mô hình); Gọi thử
  (`chi_nguon_id`) và lượt chạy tiếp sau duyệt (`ma_phien`) không áp.
P01 01 thông số JSON `mucsuynghi_loaiviec` (D1; 0 đổi lược đồ). CLI giả (`_chay`), 0 gọi AI thật.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso
from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import congai
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap

H = {"X-IGM360": "1"}
KHO = "phân tích giúp vì sao biên lợi nhuận tháng này giảm"


def muc(lenh):
    return lenh[lenh.index("--effort") + 1] if "--effort" in lenh else None


class NenMuc(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.ng = maso.tao()

    def f04(self):
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT thamso_tomtat, nguoi_id FROM nhatky_thaotac WHERE congcu = 'mohinh'"
                              " AND lenhcon = 'doi_muc_loaiviec' ORDER BY rowid").fetchall()
        finally:
            cn.close()


class KiemThongSo(NenMuc):
    def test_d1_p01_noi_bo(self):   # D1: 01 thông số, nhãn nội bộ, chỉ đổi qua đường riêng, không khởi tạo dòng
        self.assertIn("mucsuynghi_loaiviec", thongso.AN_O_THONGSO)
        self.assertIn("mucsuynghi_loaiviec", thongso.CHI_DUONG_RIENG)
        self.assertIsNone(thongso.THEO_TEN["mucsuynghi_loaiviec"][5])
        self.assertIsNone(thongso.doc_mot("mucsuynghi_loaiviec", None, self.dl))
        kq = thongso.dat("mucsuynghi_loaiviec", '{"dexuat": "high"}', "2099-01-01", nguoi=self.ng, thumuc=self.dl)
        self.assertTrue(kq.get("loi"))                                          # đường sửa chung không đổi được

    def test_chua_dat_rong(self):
        self.assertEqual(dm.doc_muc_lv(self.dl), {})
        self.assertIsNone(dm.muc_lv("dexuat", self.dl))

    def test_dat_doc_ve_mac_dinh(self):
        kq = dm.dat_muc_lv("baocaosang", "high", self.ng, self.dl)
        self.assertEqual(kq, {"doi": True, "muc": {"baocaosang": "high"}})
        self.assertEqual(dm.dat_muc_lv("dexuat", "minimal", self.ng, self.dl)["muc"], {"baocaosang": "high", "dexuat": "minimal"})
        self.assertFalse(dm.dat_muc_lv("dexuat", "minimal", self.ng, self.dl)["doi"])   # giữ nguyên → không ghi
        self.assertEqual(dm.dat_muc_lv("baocaosang", None, self.ng, self.dl), {"doi": True, "muc": {"dexuat": "minimal"}})
        self.assertEqual(dm.muc_lv("dexuat", self.dl), "minimal")
        self.assertEqual(json.loads(thongso.doc_mot("mucsuynghi_loaiviec", None, self.dl)), {"dexuat": "minimal"})

    def test_d3_kiem_khoa_va_muc(self):   # D3: khóa trong LOAI_VIEC; mức trong danh sách cố định, không "none"
        for lv, m, ma in (("khac", "high", "sai_loai_viec"), (None, "high", "sai_loai_viec"), (1, "high", "sai_loai_viec"),
                          ("dexuat", "none", "sai_muc"), ("dexuat", "Cao", "sai_muc"), ("dexuat", 3, "sai_muc"),
                          ("dexuat", "", "sai_muc"), ("dexuat", ["high"], "sai_muc")):
            with self.subTest(lv=lv, m=m):
                with self.assertRaises(dm.LoiMucLv) as e:
                    dm.dat_muc_lv(lv, m, self.ng, self.dl)
                self.assertEqual(e.exception.ma, ma)
        self.assertIsNone(thongso.doc_mot("mucsuynghi_loaiviec", None, self.dl))

    def test_d3_doc_bo_gia_tri_la(self):   # D3: giá trị lạ trong P01 (ghi tay, bản cũ) bị bỏ khi đọc
        for gt, mong in (('{"dexuat": "high", "khac": "low", "baocaosang": "none", "trochuyen": 5}', {"dexuat": "high"}),
                         ("[1, 2]", {}), ("khong-phai-json", {}), ('"high"', {}),
                         ('{"dexuat": "high", "x": "' + "a" * dm.TRAN_MUC_LV + '"}', {})):   # D5: quá trần → bỏ cả
            with self.subTest(gt=gt[:40]):
                self.assertEqual(dm._loc_muc_lv(gt), mong)
        thongso.ghi_doc_sua("mucsuynghi_loaiviec", lambda cu: '{"dexuat": "max", "bao": "low"}', self.ng, "ghi tay", self.dl)
        self.assertEqual(dm.doc_muc_lv(self.dl), {"dexuat": "max"})
        self.assertEqual(dm.dat_muc_lv("trochuyen", "low", self.ng, self.dl)["muc"], {"dexuat": "max", "trochuyen": "low"})


class KiemApi(NenMuc):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.app, self.api = khoidong.app, api
        self.vao(self.ng, "chu")   # QĐ789 (07/12/2026 16:38): chỉ Chủ đổi mức theo loại việc – vai khác ở test_sua1013_chi_chu
        self.addCleanup(self.app.dependency_overrides.clear)
        self.c = TestClient(self.app)

    def vao(self, ng, vt):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": ng, "vaitro": vt}

    def test_chua_dang_nhap_401(self):   # D2
        self.app.dependency_overrides.pop(self.api.can_dang_nhap, None)
        self.assertEqual(self.c.get("/api/mohinh/mucsuynghi").status_code, 401)
        self.assertEqual(self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "dexuat", "muc": "low"}, headers=H).status_code, 401)

    def test_doc_ghi_f04(self):   # D2: ghi qua đường riêng, F04 01 dòng / lần đổi
        self.assertEqual(self.c.get("/api/mohinh/mucsuynghi").json(), {"muc": {}})
        r = self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "baocaosang", "muc": "high"}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"muc": {"baocaosang": "high"}}))
        self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "baocaosang", "muc": "high"}, headers=H)   # giữ nguyên
        r = self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "baocaosang", "muc": None}, headers=H)
        self.assertEqual(r.json(), {"muc": {}})
        self.assertEqual(self.f04(), [("baocaosang: high", self.ng), ("baocaosang: mặc định của mô hình", self.ng)])
        self.assertEqual(self.c.get("/api/mohinh/mucsuynghi").json(), {"muc": {}})

    def test_loi(self):   # D3, D5
        for than, ma in ((b'{"loai_viec": "khac", "muc": "low"}', "sai_loai_viec"), (b'{"loai_viec": "dexuat", "muc": "none"}', "sai_muc"),
                         (b"[1]", "sai_than"), (b"khong-json", "sai_than"), (b"", "sai_than"),
                         (b'{"loai_viec": "dexuat", "muc": "low", "x": "' + b"a" * 2048 + b'"}', "sai_than")):
            with self.subTest(than=than[:30]):
                r = self.c.post("/api/mohinh/mucsuynghi", content=than, headers=H)
                self.assertEqual((r.status_code, r.json()["ma"]), (400, ma))
        self.assertEqual(self.f04(), [])

    def test_can_x_igm360(self):   # D2: lệnh ghi phải có header X-IGM360 (kiểm trong can_dang_nhap, trước phiên)
        self.app.dependency_overrides.pop(self.api.can_dang_nhap, None)
        r = self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "dexuat", "muc": "low"})
        self.assertEqual(r.status_code, 403)
        self.assertIsNone(thongso.doc_mot("mucsuynghi_loaiviec", None, self.dl))


class KiemChayLuot(NenGoi):   # D4: mức cuộc (H07) > mức loại việc > mặc định
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        self.ng = maso.tao()

    def goi(self, cau, loai_viec="trochuyen", **k):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi(cau, loai_viec=loai_viec, ma_luot=maso.tao() if loai_viec == "trochuyen" else None, **k)
        return self.lenh[-1]

    def dat(self, lv, m):
        dm.dat_muc_lv(lv, m, self.ng)

    def test_viec_nen_theo_loai_viec(self):
        self.assertIsNone(muc(self.goi(KHO, loai_viec="dexuat")))              # chưa đặt → như cũ
        self.dat("dexuat", "high")
        self.assertEqual(muc(self.goi(KHO, loai_viec="dexuat")), "high")
        self.assertEqual(muc(self.goi("chào bạn", loai_viec="dexuat")), "high")
        self.assertIsNone(muc(self.goi(KHO, loai_viec="baocaosang")))          # loại việc khác không đổi (không lấy dòng khác)

    def test_tro_chuyen_thu_tu(self):
        self.dat("trochuyen", "xhigh")
        self.assertEqual(muc(self.goi(KHO)), "xhigh")                           # chưa chọn mức cuộc → mức loại việc
        self.assertEqual(muc(self.goi("chào bạn")), "xhigh")                    # mức loại việc thay cho "câu đơn giản → Thấp"
        self.assertEqual(muc(self.goi(KHO, muc_cuoc="low")), "low")             # H07 trước
        self.assertEqual(muc(self.goi(KHO, muc_cuoc="la-lung")), "xhigh")       # H07 lạ → bỏ, theo loại việc

    def test_muc_khong_hop_nguon(self):   # mức chỉ Codex có (minimal) ở nguồn Claude → mặc định như chưa đặt
        self.dat("dexuat", "minimal")
        self.assertIsNone(muc(self.goi(KHO, loai_viec="dexuat")))

    def test_goi_thu_va_chay_tiep_khong_ap(self):
        self.dat("trochuyen", "max")
        self.dat("dexuat", "max")
        self.assertEqual(congai._muc_goi(KHO, None, None, "dexuat", None, False, None), {"chon": "max", "thap": False})
        self.assertIsNone(congai._muc_goi(KHO, None, None, "dexuat", "nguon-x", False, None))   # Gọi thử
        self.assertIsNone(congai._muc_goi(KHO, None, None, "trochuyen", None, False, "phien-1"))   # chạy tiếp sau duyệt
        self.assertEqual(congai._muc_goi(KHO, None, None, "dexuat", None, True, None), {"chon": None, "thap": True})   # PD63 giữ

    def test_doc_loi_giu_cach_cu(self):
        with mock.patch.object(dm, "doc_muc_lv", side_effect=OSError("hong")):
            self.assertIsNone(muc(self.goi(KHO, loai_viec="dexuat")))


if __name__ == "__main__":
    unittest.main()
