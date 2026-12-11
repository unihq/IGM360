"""Bài kiểm 0.12.3 T123-03 – T01 `bn_suviec`: 01 hàm ghi + 01 hàm đổi trạng thái + 03 nguồn có sẵn (QĐ632, QĐ492, QĐ98,
QĐ584, QĐ828; Thiết kế mục 1.4; CDA phiếu 24 mục 6.31 điểm 03-1 … 03-9; ghép cảm xúc TẠM – CPO HOI-0123-02).
0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import re
import sqlite3
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p14_maychu import H
from kiemthu.ban0110.test_pd58_maychu import NenCX
from maychu.dulieu import dsmorong, ketnoi, khoitao, maso, suviec
from maychu.hethong.mohinh import luot, trochuyen

GOC = Path(__file__).resolve().parents[2]


class NenT01(NenCX):
    def t01(self, *cot):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute(f"SELECT {', '.join(cot or ('loai',))} FROM bn_suviec ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def dc(self, sql, *ts):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return cn.execute(sql, ts).fetchall()
        finally:
            cn.close()

    def g02(self, hoithoai_id):
        luot_id = maso.tao()
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("INSERT INTO viecnen (id, loai, goi_ai, trangthai, ketqua_json, tao_luc) VALUES (?, 'trochuyen', 1,"
                       " 'dangchay', ?, '2026-12-11T10:00:00+07:00')", (luot_id, json.dumps({"hoithoai_id": hoithoai_id})))
            cn.commit()
        finally:
            cn.close()
        return luot_id


class KiemT12303Ghi(NenT01):
    # 03-5, 03-9: 02 danh sách 20 loại (QĐ830 +anh_haihuoc) / 05 nguồn; khởi tạo lại không trùng
    def test_danh_sach(self):
        for _ in range(2):
            khoitao.tao_het(self.dl)
        d = dict(self.dc("SELECT ten, giatri FROM thongso WHERE ten IN ('ds_loai_suviec', 'ds_nguon_suviec')"))
        self.assertEqual(len(json.loads(d["ds_loai_suviec"])), 20)
        self.assertEqual(json.loads(d["ds_nguon_suviec"]), ["cuacho", "trochuyen", "viecnen", "nhiemvu", "crm", "sotrithuc"])   # 0.12.4 T124-05 (CDA 6.37.35)
        self.assertEqual(self.dc("SELECT count(*) FROM thongso WHERE ten LIKE 'ds\\_%suviec' ESCAPE '\\'"), [(2,)])
        self.assertEqual(len(dsmorong.KHOITAO), 23)

    # 03-1: ON CONFLICT DO NOTHING – ghi lại cùng khóa → 0 dòng, dòng cũ giữ nguyên
    def test_ghi_khong_trung(self):
        a = suviec.ghi("anh_thich", "trochuyen", "tinnhan", "T1", thumuc=self.dl)
        self.assertIsNotNone(a)
        cu = self.t01("id", "luc", "khoa_chongtrung", "bonao", "trangthai_xuly")
        self.assertIsNone(suviec.ghi("anh_thich", "trochuyen", "tinnhan", "T1", bonao="kh01", thumuc=self.dl))
        self.assertEqual(self.t01("id", "luc", "khoa_chongtrung", "bonao", "trangthai_xuly"), cu)
        self.assertEqual(cu, [(a, cu[0][1], "anh_thich:tinnhan:T1", None, "moi")])   # chung → NULL (Thiết kế 1.4 cột 8)
        suviec.ghi("anh_thich", "trochuyen", "tinnhan", "T2", bonao="kh01", thumuc=self.dl)
        self.assertEqual(self.t01("bonao")[-1], ("kh01",))

    # 03-5: loại / nguồn ngoài danh sách, khóa khác tệp không có → từ chối
    def test_tu_choi(self):
        for kw in ({"loai": "la"}, {"nguon_loai": "la"}, {"bang_nguon": ""}, {"dong_nguon_id": None}):
            d = {"loai": "anh_thich", "nguon_loai": "trochuyen", "bang_nguon": "tinnhan", "dong_nguon_id": "T1", **kw}
            with self.assertRaises(ValueError):
                suviec.ghi(d["loai"], d["nguon_loai"], d["bang_nguon"], d["dong_nguon_id"], thumuc=self.dl)
        for cot in ("nguoi_id", "shop_id", "kenh_id", "nhatky_ai_id"):
            with self.assertRaises(ValueError):
                suviec.ghi("anh_thich", "trochuyen", "tinnhan", "T1", thumuc=self.dl, **{cot: "khong_co"})
        with self.assertRaises(ValueError):
            suviec.ghi("anh_thich", "trochuyen", "tinnhan", "T1", bonao="../x", thumuc=self.dl)
        self.assertEqual(self.t01(), [])

    # 03-2: xong chỉ moi → dahoc / boqua, có xuly_luc; trigger còn sau khởi tạo lại
    def test_xong_mot_chieu(self):
        a = suviec.ghi("viec_dat", "viecnen", "viecnen", "G1", thumuc=self.dl)
        with self.assertRaises(ValueError):
            suviec.xong(a, "moi", self.dl)
        self.assertTrue(suviec.xong(a, "dahoc", self.dl))
        self.assertFalse(suviec.xong(a, "boqua", self.dl))
        tt, luc = self.t01("trangthai_xuly", "xuly_luc")[0]
        self.assertEqual(tt, "dahoc")
        self.assertTrue(luc)
        khoitao.tao_het(self.dl)
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            for sql in ("UPDATE bn_suviec SET trangthai_xuly = 'boqua', xuly_luc = 'x'", "UPDATE bn_suviec SET loai = 'anh_ghim'"):
                with self.assertRaises(sqlite3.IntegrityError):
                    cn.execute(sql)
        finally:
            cn.close()

    # 03-1, 03-3: 0 `OR REPLACE`; ngoài suviec.py chỉ đọc bn_suviec
    def test_ma_nguon(self):
        for p in (GOC / "maychu").rglob("*.py"):
            chu = p.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"INSERT\s+OR\s+REPLACE|REPLACE\s+INTO", chu, re.I), p.name)
            if p.name != "suviec.py":
                self.assertIsNone(re.search(r"(INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+bn_suviec", chu, re.I), p.name)


class KiemT12303Nguon(NenT01):
    # 03-7, 03-4: 06 cảm xúc → 03 loại (QĐ829, QĐ830; bảng ghép đọc từ hằng) – 01 dòng / loại / tin; 0 chữ tin trong mọi cột
    def test_cam_xuc(self):
        ht, _t, a = self.cuoc_ai()
        thich = [k for k, v in suviec.CAMXUC_LOAI.items() if v == "anh_thich"]
        ghet = [k for k, v in suviec.CAMXUC_LOAI.items() if v == "anh_khongthich"]
        hai = [k for k, v in suviec.CAMXUC_LOAI.items() if v == "anh_haihuoc"]
        khac = [k for k in trochuyen.CAM_XUC if k not in suviec.CAMXUC_LOAI]
        self.assertEqual((sorted(thich), sorted(ghet), hai, khac), (["like", "love", "wow"], ["angry", "sad"], ["haha"], []))
        self.assertTrue(set(suviec.CAMXUC_LOAI.values()) <= set(suviec.DS_LOAI))   # QĐ829, QĐ830
        trochuyen.cam_xuc(a, self.ng, thich[0], maso.tao(), self.dl)
        self.assertEqual(self.t01("loai", "nguon_loai", "bang_nguon", "dong_nguon_id"), [("anh_thich", "trochuyen", "tinnhan", a)])
        trochuyen.cam_xuc(a, self.ng, thich[-1], maso.tao(), self.dl)      # bấm lại / đổi trong nhóm → 0 dòng thêm
        trochuyen.cam_xuc(a, self.ng, None, maso.tao(), self.dl)           # bỏ → 0 dòng
        self.assertEqual(len(self.t01()), 1)
        trochuyen.cam_xuc(a, self.ng, ghet[0], maso.tao(), self.dl)
        trochuyen.cam_xuc(a, self.ng, hai[0], maso.tao(), self.dl)
        self.assertEqual(self.t01(), [("anh_thich",), ("anh_khongthich",), ("anh_haihuoc",)])
        chu_tin = {x[0] for x in self.bot("SELECT noidung FROM tinnhan WHERE hoithoai_id = ?", ht)}
        for dong in self.t01("*"):
            for gt in dong:
                self.assertNotIn(gt, chu_tin)
        self.assertEqual(self.t01("lydo_chu", "co_dlcn", "moc_json", "nguoi_id"), [(None, 0, None, None)] * 3)

    def test_ghim(self):
        _ht, _t, a = self.cuoc_ai()
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        trochuyen.ghim_tin(a, self.ng, False, False, self.dl)
        trochuyen.ghim_tin(a, self.ng, True, False, self.dl)
        trochuyen.ghim_tin(a, self.ng, None, True, self.dl)
        self.assertEqual(self.t01("loai", "dong_nguon_id"), [("anh_ghim", a)])

    def test_g02(self):
        ht = self.cuoc("Cuộc G02")
        l1, l2, l3 = self.g02(ht), self.g02(ht), self.g02(ht)
        self.assertTrue(luot.dong_g02(l1, "hong", "lỗi chữ bí mật", self.dl))
        self.assertTrue(luot.dong_g02(l2, "xong", None, self.dl))
        self.assertTrue(luot.dong_g02(l3, "huy", None, self.dl))
        self.assertFalse(luot.dong_g02(l1, "xong", None, self.dl))          # đã đóng → 0 dòng thêm
        self.assertEqual(self.t01("loai", "nguon_loai", "bang_nguon", "dong_nguon_id"),
                         [("viec_hong", "viecnen", "viecnen", l1), ("viec_dat", "viecnen", "viecnen", l2)])
        self.assertNotIn("bí mật", repr(self.t01("*")))

    # 03-6: bộ não theo project; cuộc chatbot / không rõ → 0 dòng
    def test_bo_nao_theo_cuoc(self):
        nhom = maso.tao()
        self.bot_ghi("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, bonao) VALUES (?, 'Dự án', ?, 'kh01')", (nhom, self.ng))
        ht = self.cuoc("Cuộc dự án", nhom_id=nhom)
        luot.dong_g02(self.g02(ht), "xong", None, self.dl)
        ht_bot = self.cuoc("Cuộc khách")
        self.bot_ghi("UPDATE hoithoai SET loai = 'chatbot' WHERE id = ?", (ht_bot,))
        luot.dong_g02(self.g02(ht_bot), "xong", None, self.dl)
        luot.dong_g02(self.g02(None), "hong", None, self.dl)
        self.assertEqual(self.t01("bonao"), [("kh01",)])

    # 03-8: chỉ chủ tin tạo sự việc
    def test_chi_chu_tin(self):
        _ht, _t, a = self.cuoc_ai()
        with self.assertRaises(LookupError):
            trochuyen.cam_xuc(a, maso.tao(), "like", maso.tao(), self.dl)
        with self.assertRaises(LookupError):
            trochuyen.ghim_tin(a, maso.tao(), True, False, self.dl)
        self.assertEqual(self.t01(), [])

    # 03-7: lỗi ghi T01 không làm hỏng thao tác gốc
    def test_loi_t01_khong_chan(self):
        _ht, _t, a = self.cuoc_ai()
        with mock.patch.object(suviec, "ghi", side_effect=sqlite3.OperationalError("hỏng")):
            self.assertEqual(trochuyen.cam_xuc(a, self.ng, "like", maso.tao(), self.dl), {"bieutuong": "like"})
            self.assertEqual(trochuyen.ghim_tin(a, self.ng, True, False, self.dl), {"ghim": True})
            self.assertTrue(luot.dong_g02(self.g02(_ht), "hong", None, self.dl))
        self.assertEqual(self.t01(), [])
        self.assertEqual(self.bot("SELECT bieutuong FROM tinnhan_camxuc"), [("like",)])

    # hợp đồng 02 đầu: POST /api/trochuyen/tin/{id}/camxuc thật → có dòng T01
    def test_duong_that(self):
        _ht, _t, a = self.cuoc_ai()
        c = self.khach()
        r = c.post(f"/api/trochuyen/tin/{a}/camxuc", json={"bieutuong": "like", "ma_gui": maso.tao()}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"bieutuong": "like"}))
        self.assertEqual(self.t01("loai", "dong_nguon_id"), [("anh_thich", a)])
