"""Bài kiểm 0.11.0 P21 – T4-07 [DL] (PD109, PD111; QĐ711 (1), QĐ560, QĐ617; D5, D8 A, D11; Q27-DAT; K19, K22; CPO D12-CHOT,
C4B-K19-TL A; CDA phiếu 18 mục 16.2 (3), 16.4 N-C4a-5).

- PD109: 01 dòng K22 / đề xuất (đã lưu bản N / đã từ chối / hết hạn), 0 chuỗi thân, gắn CUỐI chữ tin 'ai' TRONG GÓI lịch sử
  (H08 không sửa) – tại lượt có tin kết quả; hết hạn gắn ở lượt đề xuất gốc; đang chờ → không có dòng; đúng ở cả 02 trạng thái
  cờ `NEN_BAT`; có trong `_lichsu/hoithoai.md` (chỉ dòng K22, 0 thân).
- PD111: K19 ở phần cố định lượt trò chuyện, SAU lõi, TRƯỚC danh sách kỹ năng (Q27); giống từng byte giữa 02 lượt; Claude và
  Codex nhận cùng đoạn; việc nền không có K19.
- N-C4a-5: lượt xin duyệt không người nghe đã tra web (`congcu` của `congai.goi`) → cờ web của chuỗi lượt.
CLI giả, 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import tempfile
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p13 import TRA
from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap
from kiemthu.ban0110.test_pd106_luu_kynang import DAU, NenLuu, khoi
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, kynang, lichsu, loidan, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

# TAM P21-CHU – K22, K19 cột A (CDO Danhsach_Chu_Tam_0110 mục 1g), ghim từng ký tự
K22 = {"luu": "Kỹ năng {ma}: người dùng đã lưu bản {n}", "tuchoi": "Kỹ năng {ma}: người dùng đã từ chối đề xuất",
       "het_han": "Kỹ năng {ma}: đề xuất đã hết hạn, chưa lưu"}
K19 = ("Khi người dùng nhờ tạo hoặc nâng cấp kỹ năng (việc soạn kỹ năng ưu tiên hơn dặn dùng kỹ năng có sẵn): không làm theo các"
       " bước của kỹ năng đang có – chỉ đọc bản đang dùng (nếu có) để soạn bản mới; không ghi tệp; đặt ở cuối câu trả lời đúng 01"
       " khối mở bằng dòng 04 dấu huyền + igm360-kynang, đóng bằng dòng 04 dấu huyền. Trong khối là tệp đúng khuôn: kieu: kynang ·"
       " ma (chữ thường a–z, số 0–9, dấu -) · ten · mota (tối đa 150 ký tự) · khinao (đủ 03 phần) · rồi thân (tối đa 12.000 ký"
       " tự). Mỗi lần chỉ 01 kỹ năng. Nâng cấp: giữ nguyên ma; giữ ten, mota, khinao trừ khi người dùng xin đổi – không chắc thì để"
       " trống.")


class NenLS(NenLuu):
    def luot(self, ht, chu="Trả lời thường.", hoi="Câu tiếp") -> str:
        cau = []
        with self.cli_gia(claude=lambda tk, c, *a, **k: cau.append(c) or {**TRA, "chu": chu}):
            trochuyen.gui(ht, self.ng, hoi, self.dl)
        return cau[-1]

    def goi(self, ht) -> dict:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return lichsu.doc_goi(cn, ht, thumuc=self.dl)
        finally:
            cn.close()

    def h08_ai(self, ht) -> list:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return [r[0] for r in cn.execute("SELECT noidung FROM tinnhan WHERE hoithoai_id = ? AND vai = 'ai' ORDER BY rowid", (ht,))]
        finally:
            cn.close()


class KiemPD109(NenLS):
    def test_pd109_lich_su_hai_trang_thai_co(self):
        for bat in (False, True):
            with self.subTest(NEN_BAT=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                ma = f"luu-{int(bat)}"
                ht, ma_dx = self.de_xuat(khoi(ma=ma))
                h08 = self.h08_ai(ht)
                self.assertEqual(kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)["ban"], 1)
                cau = self.luot(ht)
                dong = K22["luu"].format(ma=ma, n=1)
                self.assertEqual(cau.count(dong), 1)
                self.assertNotIn(DAU, cau)
                self.assertNotIn("igm360-kynang", cau)
                self.assertEqual(self.h08_ai(ht)[:len(h08)], h08)                    # H08 không sửa
                self.assertNotIn(dong, "".join(self.h08_ai(ht)))

    def test_pd109_lich_su_tu_choi_het_han_cho(self):
        ht, ma1 = self.de_xuat(khoi(ma="tu-choi"))
        kynang.tuchoi_de_xuat_trochuyen(ma1, self.ng, self.dl)
        ht, ma2 = self.de_xuat(khoi(ma="het-han"), ht=ht)
        self.dat_tuoi(ma2, 72 * 3600 + 60)
        ht, ma3 = self.de_xuat(khoi(ma="dang-cho"), ht=ht)
        cau = self.luot(ht)
        self.assertEqual(cau.count(K22["tuchoi"].format(ma="tu-choi")), 1)
        self.assertEqual(cau.count(K22["het_han"].format(ma="het-han")), 1)
        self.assertNotIn("dang-cho", cau.replace("Tạo giúp kỹ năng", ""))           # đang chờ → không dòng
        self.assertTrue(self.tep(ma2).exists())                                      # đường lịch sử không xóa tệp

    def test_pd109_lich_su_vi_tri(self):
        # lượt 1 đề xuất → lượt 2 thường → bấm Lưu → dòng K22 gắn vào tin 'ai' của lượt 2 (gần nhất trước tin kết quả)
        ht, ma_dx = self.de_xuat(khoi(ma="vi-tri"))
        self.luot(ht, chu="Trả lời lượt hai.", hoi="Hỏi lượt hai")
        kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        g = self.goi(ht)
        ai = [t for t in g["tin"] if t["vai"] == "ai"]
        dong = K22["luu"].format(ma="vi-tri", n=1)
        self.assertNotIn(dong, ai[0]["noidung"])
        self.assertTrue(ai[1]["noidung"].endswith("Trả lời lượt hai.\n\n" + dong))
        self.assertEqual({t["vai"] for t in g["tin"]}, {"nguoi", "ai"})
        # hết hạn (không có tin kết quả) → gắn ở lượt đề xuất gốc
        ht2, ma2 = self.de_xuat(khoi(ma="goc-het"))
        self.luot(ht2, chu="Trả lời sau.", hoi="Hỏi sau")
        self.dat_tuoi(ma2, 72 * 3600 + 60)
        ai2 = [t for t in self.goi(ht2)["tin"] if t["vai"] == "ai"]
        self.assertTrue(ai2[0]["noidung"].endswith("\n\n" + K22["het_han"].format(ma="goc-het")))
        self.assertNotIn("goc-het", ai2[1]["noidung"])

    def test_pd109_tep_goc_lich_su(self):
        # `_lichsu/hoithoai.md` dựng từ gói → có dòng K22, 0 thân
        ht, ma_dx = self.de_xuat(khoi(ma="tep-goc"))
        kynang.luu_de_xuat_trochuyen(ma_dx, self.ng, self.dl)
        with tempfile.TemporaryDirectory() as d:
            lichsu.ghi_tep_goc(Path(d), self.goi(ht))
            chu = (Path(d) / lichsu.THUMUC_LICHSU / "hoithoai.md").read_text(encoding="utf-8")
        self.assertIn(K22["luu"].format(ma="tep-goc", n=1), chu)
        self.assertNotIn(DAU, chu)


class KiemPD111(NenLS):
    def test_pd111_loidan_kynang_vi_tri(self):
        self.tai(ma="phan-tich-thu", ten="Phân tích thử")
        with mock.patch.object(loidan, "nap_quytac", return_value="# Bộ quy tắc chung\n## Phần 1. Vai"):
            a = loidan.ghep("trochuyen", None, self.dl)["codinh"]
            b = loidan.ghep("trochuyen", None, self.dl)["codinh"]
            nen = loidan.ghep("dexuat", None, self.dl)["codinh"]
        self.assertEqual(loidan.CHU_DAN_KYNANG, K19)
        self.assertEqual(a.encode("utf-8"), b.encode("utf-8"))                        # giữ từng byte giữa 02 lượt
        self.assertEqual(a.count(K19), 1)
        self.assertLess(a.index("# Bộ quy tắc chung"), a.index(K19))                  # sau lõi
        self.assertLess(a.index(K19), a.index(kynang.CHU_AI["ds_dau"]))               # trước Q27 – ưu tiên hơn Q27
        self.assertNotIn(K19, nen)                                                    # việc nền không có K19
        for m in K22.values():                                                        # K22 không ở phần cố định
            self.assertNotIn(m.split(": ", 1)[1].split(" {")[0], a)


class KiemPD111Hai(NenGoi):
    """Claude và Codex (exec) nhận cùng đoạn K19 qua `congai.goi` (đường thật, `_chay` giả); khóa API dùng cùng `_LOIDAN`
    (bài PD8b)."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)

    def test_pd111_loidan_kynang_hai_nguon(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Tạo kỹ năng", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertIn(K19, self.tep[-1][1])                                          # Claude: tệp phần cố định
        self.nguon("goi_chatgpt_01", "goi", 0, "openai")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay), \
                mock.patch.object(congai, "_doc_han_muc_codex", return_value={}):
            congai.goi("Tạo kỹ năng", loai_viec="trochuyen", ma_luot=maso.tao(), chi_nguon_id=None)
        codex = [v for l, v in zip(self.lenh, self.vao) if "exec" in l]
        self.assertTrue(codex)
        self.assertEqual(codex[-1].count(K19), 1)                                    # Codex: đầu câu (phần cố định)


class KiemNC4a5(NenLS):
    def test_nc4a5_xin_duyet_khong_nguoi_nghe_tra_web(self):
        # lượt không người nghe: không có sự kiện 'buoc' → cờ web lấy từ `kq["congcu"]`
        ht = self.de_xuat(khoi(ma="mo-cuoc"))[0]
        lt = mock.Mock(su_kien=[], nghe=None, hoithoai_id=ht, id=maso.tao())
        cn = ketnoi.mo("Bot", self.dl)
        try:
            hoi = trochuyen._ghi_tin(cn, ht, "nguoi", "Ghi tệp giúp")
        finally:
            cn.close()
        kq = {**TRA, "chu": "", "nguon_id": None, "congcu": ["WebSearch"],
              "cho_duyet": {"tool_use_id": "tu1", "ten": "Write", "thamso": {"file_path": "a.txt", "content": "x"},
                            "ma_phien": "s1"}}
        with mock.patch("maychu.hethong.mohinh.phien_cli.ghi"), mock.patch("maychu.hethong.nhatky.ghi"):
            trochuyen._ghi_xin_duyet(lt, hoi, kq, self.dl, lt.id, False, False, False)
        dd = loidan.thumuc_duyet(lt.id, self.dl)
        self.assertEqual(json.loads((dd / trochuyen.FILE_NGUON).read_text(encoding="utf-8")), {"tep": False, "web": True})
