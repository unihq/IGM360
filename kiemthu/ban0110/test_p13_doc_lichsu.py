"""Bài kiểm 0.11.0 P13 T3-05 [DL] phần `doc_lichsu` + CPO C3a-TL (2) (QĐ725 (3), (5); CDA PTD-23 mục 3 chốt chặn (3),
mục 5 nhánh A / B, mục 10 (4); CTO A5).

- Khung nhiều công cụ cho Codex app-server: khai danh sách (K23 khi có kỹ năng · igm360_doc_lichsu khi câu đã dùng bản tóm),
  tra theo tên; tên lạ / sai luồng → -32601; `doc_kynang` vẫn chạy cùng lượt.
- `doc_lichsu(tu_luot, den_luot)`: đúng đoạn → nguyên văn (N22 đầu); khoảng sai → N22 sai; quá trần → N22 quá dài kèm gợi ý;
  vượt số lần gọi của lượt → N33; chữ bước N31. Chỉ tin của chính cuộc (gói lượt trong bộ nhớ, 0 đọc H08 cuộc khác).
- Codex exec / bản không đạt `congcu_as` → không khai, không bản tóm (nhánh B). C3a-TL (2): app-server lỗi → `exec` DỰNG LẠI
  lịch sử theo nhánh exec (không gửi câu đã dựng cho app-server); kết quả lượt mang `co_congcu` False (không tóm nền).
- 01 bài đường thật: `trochuyen.bat_luot` (có người nghe) → `congai` thật → app-server giả gọi công cụ với tham số lấy từ câu
  thật (số lượt trong câu dặn N17) → nguyên văn lượt lấy từ H08.
Chữ N19–N22, N31, N33: CDO Danhsach_Chu_Tam_0110 mục 1i-2 cột A (N31 vế B là chữ dự phòng) – TẠM P13-CHU (QĐ648).
Cả 02 trạng thái cờ `lichsu.NEN_BAT`. 0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm.
"""
import json
import os
import subprocess
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p8 import MAU, than
from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, goi_mau, hai_trang_thai
from kiemthu.ban0110.test_p22_congcu_kynang import AS, BAN, K23, PY, XONG, NenP22, NgheGhi, goi, than_tra
from maychu.hethong.mohinh import congai, dangnhap_goi, kynang, lichsu, luot, nangcli, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

N19 = "igm360_doc_lichsu"
N20 = ("Đọc nguyên văn các lượt cũ của chính cuộc trò chuyện này. Chỉ gọi khi câu hỏi cần chi tiết không có trong bản tóm hay"
       " các lượt gần nhất (số liệu, câu chữ đã thống nhất, tên tệp, mã). Truyền tu_luot, den_luot = số lượt ghi trong bản tóm."
       " Mỗi lần đọc tối đa {toida} ký tự; khoảng dài hơn thì chia ra gọi tiếp. 01 lượt dài hơn mức đó trả theo đoạn: truyền"
       " thêm doan = số đoạn, từ 1.")   # CHU-C3b1 sửa N20
N21 = ("Số lượt bắt đầu, từ 1", "Số lượt kết thúc, không nhỏ hơn tu_luot", "Số đoạn cần đọc, từ 1")   # CHU-C3b1 thêm doan
N22_DAU = "Nguyên văn lượt {tu}–{den} của cuộc này:"
N22_SAI = "Khoảng lượt không hợp lệ. Cuộc này đọc được lượt 1–{cuoi}; tu_luot không lớn hơn den_luot."
N22_DAI = "Lượt {tu}–{den} dài hơn {toida} ký tự. Gọi lại với khoảng ngắn hơn, ví dụ lượt {tu}–{goiy}."
N22_LOI = ("Chưa đọc được nguyên văn các lượt cũ. Trả lời tiếp bằng bản tóm và nói rõ với người dùng là chưa mở được nguyên"
           " văn.")
N31 = ("đọc lại lượt {tu}–{den}", "đọc lại lượt cũ")
N33 = "Đã đạt giới hạn đọc của lượt này ({n} lần gọi). Trả lời tiếp bằng nội dung đã có."
N17_DAU = "Lượt 1–{n} đã tóm ở bản tóm bên dưới."
TOIDA = 20_000
SO_LAN = 30
MAU_DEN = r"Lượt 1–(\d+) đã tóm ở bản tóm"


def khoi_luot(tin: list, tu: int, den: int) -> str:
    nhom: dict[int, list] = {}
    for t in tin:
        if tu <= t["luot"] <= den:
            nhom.setdefault(t["luot"], []).append(f"{trochuyen.VAI_CHU[t['vai']]}: {t['noidung']}")
    return "\n\n".join(f"Lượt {so}\n" + "\n\n".join(d) for so, d in nhom.items())


def mong(tin: list, tu: int, den: int) -> str:
    return N22_DAU.format(tu=tu, den=den) + "\n" + khoi_luot(tin, tu, den)


def goi_ls(id_, tu=None, den=None, **k):
    """Bước app-server giả gọi `igm360_doc_lichsu`; không truyền số → lấy số lượt đã tóm từ câu thật (N17)."""
    b = {"loai": "goi", "id": id_, "tool": N19, **k}
    if tu is None and "arguments" not in k:
        b["tu_cau"] = {"tu_luot": [MAU_DEN, -1], "den_luot": [MAU_DEN, 0]}
    elif "arguments" not in k:
        b["arguments"] = {"tu_luot": tu, "den_luot": den}
    return b


def tra_chu(g, id_) -> tuple:
    m = g["tra"].get(json.dumps(id_)) or {}
    r = m.get("result") or {}
    return ((r.get("contentItems") or [{}])[0].get("text"), r.get("success"))


class KiemChu(unittest.TestCase):
    def test_chu_tam_va_khai(self):
        C = lichsu.CHU
        self.assertEqual((C["N19"], C["N20"], C["N21_tu"], C["N21_den"], C["N21_doan"]), (N19, N20, *N21))
        self.assertEqual((C["N22_dau"], C["N22_sai"], C["N22_dai"], C["N22_loi"], C["N31"], C["N33"]),
                         (N22_DAU, N22_SAI, N22_DAI, N22_LOI, N31, N33))
        self.assertEqual((lichsu.DOC_LICHSU_TOIDA, congai.DOC_TOIDA_LAN), (TOIDA, SO_LAN))
        self.assertEqual(lichsu.khai_doc_lichsu(), {
            "type": "function", "name": N19, "description": N20.replace("{toida}", "20.000"),
            "inputSchema": {"type": "object", "properties": {
                "tu_luot": {"type": "integer", "minimum": 1, "description": N21[0]},
                "den_luot": {"type": "integer", "minimum": 1, "description": N21[1]},
                # N-C3b1-1 (CDA SOAT-C3b1, CPO C3b1-TL): thêm `doan` không bắt buộc (mô tả = N25 của igm360_doc_tep)
                "doan": {"type": "integer", "minimum": 1, "description": N21[2]}},
                "required": ["tu_luot", "den_luot"], "additionalProperties": False},
            "deferLoading": False})


class KiemDocThuan(unittest.TestCase):
    def test_dung_doan_nguyen_van(self):
        g = goi_mau(10, dai=200)
        for tu, den in ((3, 4), (1, 1), (10, 10), (1, 10)):
            self.assertEqual(lichsu.doc_lichsu(g, {"tu_luot": tu, "den_luot": den}),
                             {"ok": True, "chu": mong(g["tin"], tu, den), "tu": tu, "den": den})

    def test_khoang_sai(self):
        g = goi_mau(10, dai=200)
        sai = [{"tu_luot": 0, "den_luot": 1}, {"tu_luot": 3, "den_luot": 2}, {"tu_luot": 1, "den_luot": 11},
               {"tu_luot": "1", "den_luot": 2}, {"tu_luot": True, "den_luot": 2}, {"tu_luot": 1.0, "den_luot": 2},
               {"tu_luot": 1}, {"tu_luot": 1, "den_luot": 2, "them": 1}, "tu_luot=1", None, [1, 2]]
        for a in sai:
            self.assertEqual(lichsu.doc_lichsu(g, a), {"ok": False, "chu": N22_SAI.format(cuoi=10)}, a)

    def test_qua_tran_goi_y(self):
        g = goi_mau(10, dai=3000)                                     # mỗi lượt ≈ 6.000 ký tự
        kq = lichsu.doc_lichsu(g, {"tu_luot": 2, "den_luot": 9})
        self.assertFalse(kq["ok"])
        goiy = next(d for d in range(2, 10) if len(mong(g["tin"], 2, d + 1)) > TOIDA)
        self.assertEqual(kq["chu"], N22_DAI.format(tu=2, den=9, toida="20.000", goiy=goiy))
        r = lichsu.doc_lichsu(g, {"tu_luot": 2, "den_luot": goiy})   # gọi lại theo gợi ý → được, ≤ trần
        self.assertTrue(r["ok"])
        self.assertLessEqual(len(r["chu"]), TOIDA)
        mot = lichsu.doc_lichsu(goi_mau(3, dai=25_000), {"tu_luot": 2, "den_luot": 2})   # 01 lượt dài hơn trần
        self.assertTrue(mot["ok"])
        # N-C3b1-1 (CDA SOAT-C3b1, CPO C3b1-TL): trả THEO ĐOẠN, ghép đủ đoạn = nguyên văn – kiểm ở test_p13_c3b1
        self.assertIn(goi_mau(3, dai=25_000)["tin"][2]["noidung"][:15_000], mot["chu"])   # đoạn 01, không cắt câm
        self.assertLessEqual(len(mot["chu"]), TOIDA + 200)


class NenDocLs(NenP22):
    def luot_ls(self, g, *kich_ban, nghe=True, chay_dan=None):
        n = NgheGhi() if nghe else None
        tok = congai._NGHE.set(n)
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=self.doi_as(*kich_ban)) as cs:
                if chay_dan is not None:
                    with mock.patch.object(congai, "_chay_dan", side_effect=chay_dan):
                        kq = congai.goi(g["hoi"], loai_viec="trochuyen", lichsu=g, thumuc=self.dl)
                else:
                    kq = congai.goi(g["hoi"], loai_viec="trochuyen", lichsu=g, thumuc=self.dl)
        finally:
            congai._NGHE.reset(tok)
        return kq, n, cs

    def bo_kynang(self):
        for ma, *_ in MAU:
            self.assertEqual(kynang.ngung(ma, self.nguoi, self.dl), {"trangthai": "ngung"})

    def ten_khai(self, g) -> list:
        return [k["name"] for k in g["thread_start"].get("dynamicTools") or []]


class KiemKhai(NenDocLs):
    def test_khai_khi_cau_co_ban_tom(self):
        """Cờ BẬT + có bản tóm: khai igm360_doc_lichsu (0 kỹ năng → chỉ 01 công cụ), câu có N17 + bản tóm. Cờ TẮT: 0 khai."""
        self.bo_kynang()
        g = goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40)
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                kq, _, _ = self.luot_ls(g, {"buoc": XONG})
                self.assertEqual(kq["chu"], "ok")
                d = self.da_ghi()
                if bat:
                    self.assertEqual(self.ten_khai(d), [N19])
                    self.assertEqual(d["thread_start"]["dynamicTools"], [lichsu.khai_doc_lichsu()])
                    self.assertIn(N17_DAU.format(n=40), d["cau"])
                    self.assertIn(ban_tom(), d["cau"])
                    self.assertIs(kq["lichsu"]["co_congcu"], True)
                else:
                    self.assertNotIn("dynamicTools", d["thread_start"])
                    self.assertNotIn(ban_tom(), d["cau"])
        with mock.patch.object(lichsu, "NEN_BAT", True):             # chưa có bản tóm: không cần công cụ đọc lịch sử
            self.luot_ls(goi_mau(8, dai=300), {"buoc": XONG})
            self.assertNotIn("dynamicTools", self.da_ghi()["thread_start"])

    def test_co_kynang_hai_cong_cu_cung_luot(self):
        """Có kỹ năng + bản tóm: khai [K23, igm360_doc_lichsu]; gọi cả 02 trong 01 lượt đều trả đúng; F04 kỹ năng 01 dòng."""
        g = goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40)
        with mock.patch.object(lichsu, "NEN_BAT", True):
            kq, _, _ = self.luot_ls(g, {"buoc": [goi(11, MAU[0][0], tool=K23), goi_ls(12, 39, 40), *XONG]})
        d = self.da_ghi()
        self.assertEqual(self.ten_khai(d), [K23, N19])
        self.assertEqual(tra_chu(d, 11), (than_tra(0), True))
        self.assertEqual(tra_chu(d, 12), (mong(g["tin"], 39, 40), True))
        self.assertEqual(self.f04_dung(), [(f"{MAU[0][0]}@1", None, None)])
        self.assertEqual(kq["kynang_dung"], [{"ma": MAU[0][0], "phienban": 1, "kieu": "kynang", "goc": None}])


class KiemGoi(NenDocLs):
    def setUp(self):
        super().setUp()
        self.gm = goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40)
        self.enterContext(mock.patch.object(lichsu, "NEN_BAT", True))

    def test_dung_doan_tham_so_tu_cau(self):
        _, n, _ = self.luot_ls(self.gm, {"buoc": [goi_ls(21), *XONG]})
        d = self.da_ghi()
        self.assertEqual(d["tu_cau"], [{"tu_luot": 39, "den_luot": 40}])          # lấy từ câu dặn N17 thật
        self.assertEqual(tra_chu(d, 21), (mong(self.gm["tin"], 39, 40), True))
        self.assertIn(("buoc", {"ten": N31[0].format(tu=39, den=40)}), n.su_kien)

    def test_doan_sai_qua_tran(self):
        _, n, _ = self.luot_ls(self.gm, {"buoc": [goi_ls(31, 0, 2), goi_ls(32, 5, 3), goi_ls(33, 1, 61),
                                                 goi_ls(34, arguments={"tu_luot": "1", "den_luot": "2"}),
                                                 goi_ls(35, 1, 60), *XONG]})
        d = self.da_ghi()
        for i in (31, 32, 33, 34):
            self.assertEqual(tra_chu(d, i), (N22_SAI.format(cuoi=60), False), i)
        chu, ok = tra_chu(d, 35)
        self.assertFalse(ok)
        self.assertTrue(chu.startswith("Lượt 1–60 dài hơn 20.000 ký tự. Gọi lại với khoảng ngắn hơn, ví dụ lượt 1–"), chu)
        buoc = [du["ten"] for l, du in n.su_kien if l == "buoc"]
        self.assertEqual(buoc, [N31[1], N31[1], N31[0].format(tu=1, den=61), N31[1], N31[0].format(tu=1, den=60)])

    def test_ten_la_sai_luong(self):
        """Tên chưa khai (kể cả K23 khi 0 kỹ năng) / sai luồng / sai lượt / có namespace → -32601."""
        self.bo_kynang()
        self.luot_ls(self.gm, {"buoc": [goi_ls(41, 1, 2, tool="igm360_doc_khac"), goi(42, MAU[0][0], tool=K23),
                                       goi_ls(43, 1, 2, luong="luong-khac"), goi_ls(44, 1, 2, luot="luot-khac"),
                                       goi_ls(45, 1, 2, namespace="ns"), goi_ls(46, 1, 2), *XONG]})
        d = self.da_ghi()
        for i in (41, 42, 43, 44, 45):
            m = d["tra"][json.dumps(i)]
            self.assertNotIn("result", m, i)
            self.assertEqual(m["error"]["code"], -32601, i)
        self.assertEqual(tra_chu(d, 46), (mong(self.gm["tin"], 1, 2), True))

    def test_gioi_han_so_lan(self):
        self.luot_ls(self.gm, {"buoc": [goi_ls(100 + i, 1, 1) for i in range(SO_LAN + 1)] + XONG})
        d = self.da_ghi()
        self.assertEqual([tra_chu(d, 100 + i)[1] for i in range(SO_LAN)], [True] * SO_LAN)
        self.assertEqual(tra_chu(d, 100 + SO_LAN), (N33.format(n=SO_LAN), False))

    def test_loi_doc(self):
        with mock.patch.object(lichsu, "doc_lichsu", side_effect=RuntimeError("hỏng")):
            self.luot_ls(self.gm, {"buoc": [goi_ls(51, 1, 2), *XONG]})
        self.assertEqual(tra_chu(self.da_ghi(), 51), (N22_LOI, False))


class KiemNhanhB(NenDocLs):
    """Codex exec / không đạt `congcu_as` → không khai, không bản tóm; C3a-TL (2) app-server lỗi → exec dựng lại."""

    def setUp(self):
        super().setUp()
        self.gm = goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40)

    def test_exec_khong_nguoi_nghe(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), \
                    mock.patch.object(congai, "_chay", side_effect=self.chay):
                kq, _, cs = self.luot_ls(self.gm, nghe=False)
                cs.assert_not_called()
                vao = self.vao[-1]
                self.assertNotIn(ban_tom(), vao)
                self.assertNotIn("igm360_doc_lichsu", vao)
                self.assertIs(kq["lichsu"]["co_congcu"], False)

    def test_khong_dat_congcu_as(self):
        self.dat_kq(False)
        with mock.patch.object(lichsu, "NEN_BAT", True):
            kq, _, _ = self.luot_ls(self.gm, {"buoc": XONG})
        d = self.da_ghi()
        self.assertNotIn("dynamicTools", d["thread_start"])
        self.assertNotIn(ban_tom(), d["cau"])
        self.assertNotIn("igm360_doc_lichsu", d["cau"])
        self.assertIs(kq["lichsu"]["co_congcu"], False)

    def test_can_exec_dung_lai_lich_su(self):
        """C3a-TL (2): app-server từ chối trường → `_CanExec` → `exec`: câu exec KHÔNG có N17 / bản tóm (dựng lại nhánh exec,
        trần an toàn); câu app-server đã có N17; kết quả lượt `co_congcu` False, `nen` False (không tóm nền sau lượt)."""
        ra = '{"type": "item.completed", "item": {"type": "agent_message", "text": "Từ exec"}}\n'
        vao = []

        def dan(lenh, env, cau, *a, **k):
            vao.append((lenh, cau))
            return subprocess.CompletedProcess(lenh, 0, ra, "")
        with mock.patch.object(lichsu, "NEN_BAT", True):
            kq, _, cs = self.luot_ls(self.gm, {"tu_choi_truong": True, "buoc": XONG}, chay_dan=dan)
        self.assertEqual(kq["chu"], "Từ exec")
        self.assertIn(N17_DAU.format(n=40), cs.call_args[0][2])                    # câu đã dựng cho app-server
        lenh, cau = vao[-1]
        self.assertEqual(lenh[1], "exec")
        self.assertNotIn(ban_tom(), cau)
        self.assertNotIn("igm360_doc_lichsu", cau)
        self.assertNotIn("đã tóm ở bản tóm", cau)
        mong_exec = lichsu.dung_lichsu(self.gm, "goi_chatgpt", {"cua_so": kq["lichsu"]["cua_so"]}, False)["chu"]
        self.assertIn(mong_exec, cau)                                              # đúng câu nhánh exec
        self.assertEqual((kq["lichsu"]["co_congcu"], kq["lichsu"]["nen"]), (False, False))


class KiemDuongThat(NenP13):
    """`trochuyen.bat_luot` (có người nghe) → `_chay_luot` → tóm đồng bộ → `congai.goi` → `_thu` → `_goi_chatgpt` →
    `_chay_as` (thật) với app-server giả `as_gia_p22.py`; tham số công cụ lấy từ câu thật."""

    def setUp(self):
        super().setUp()
        self.nguon_codex(1, cua_so=272_000)
        dm.danh_sach()
        self.enterContext(mock.patch.object(congai, "_ban_codex", return_value=BAN))
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.enterContext(mock.patch.object(lichsu, "_hoi_ai", side_effect=lambda cau, thumuc=None: (
            self.cau_tom.append(cau) or ("xong", ban_tom()))))
        nangcli.ghi_ket_qua_congcu(BAN, {"dat": True, "luc": "2026-11-30T10:00:00+07:00", "lydo": "thu"}, self.dl)

    def test_duong_that_doc_lichsu(self):
        goc, ghi, tep = congai._chay_as, self.g / "ghi_dt.json", self.g / "kb_dt.json"
        tep.write_text(json.dumps({"buoc": [goi_ls(61), *XONG]}, ensure_ascii=False), encoding="utf-8")

        def chay(lenh, env, cau, mohinh, nghe, giay=congai.GIAY_TOIDA, giay_khoi_dau=congai.GIAY_KHOI_DAU_AS, congcu=None):
            return goc([*PY, str(AS), str(tep), str(ghi)], env, cau, mohinh, nghe, giay, giay_khoi_dau, congcu=congcu)
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), \
                    mock.patch.object(congai, "_chay_as", side_effect=chay):
                self.cau_tom.clear()
                ht, tin = self.cuoc(60)
                kq = trochuyen.bat_luot(ht, self.ng, "Câu hỏi mới", self.dl, nghe=True)
                lt = luot.lay(kq["luot_id"], self.ng)
                lt.luong.join(60)
                self.assertEqual(lt.ket_qua["tra_loi"]["noidung"], "ok")
                d = json.loads(ghi.read_text(encoding="utf-8"))
                names = [k["name"] for k in d["thread_start"].get("dynamicTools") or []]
                if bat:   # 1–54 ≈ 135.000 > 2N 61.240 → tóm đồng bộ; câu N17 lượt 1–54; công cụ đọc lượt 53–54 từ H08
                    self.assertEqual(len(self.cau_tom), 1)
                    self.assertIn(N19, names)
                    self.assertEqual(d["tu_cau"], [{"tu_luot": 53, "den_luot": 54}])
                    self.assertEqual(tra_chu(d, 61), (mong(tin, 53, 54), True))
                else:
                    self.assertEqual(self.cau_tom, [])
                    self.assertNotIn(N19, names)
                    self.assertEqual(tra_chu(d, 61)[0], None)                         # không khai → -32601, 0 chữ
                    self.assertEqual(d["tra"][json.dumps(61)]["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
