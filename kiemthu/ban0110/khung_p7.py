"""Khung dùng chung của bài kiểm 0.11.0 P7 phần máy chủ (PD22, PD25–PD30; A10–A15).

Thư mục dữ liệu tạm (`IGM360_THUMUC_DULIEU`), lịch tắt, 0 CLI AI, 0 mạng. Tệp mẫu là chữ giả viết riêng cho bài kiểm
(không chép tài liệu thiết kế nội bộ). Git thật của máy được dùng cho kho `bonao/` trong thư mục tạm; máy không có git
thì bài cần git tự bỏ qua.
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import khoitao, maso
from maychu.hethong.caidat import thongso

CO_GIT = bool(shutil.which("git"))


def tep_kynang(ma="phan-tich-thu", ten="Phân tích thử", mota="Mô tả ngắn của kỹ năng thử.", than="# Phân tích thử\n\nBước 1.\n",
               khinao="Hành động – phân tích, soát · Đối tượng – đơn hàng, kho · Cách làm – từng bước, chỉ số",
               them_dong=None, kieu="kynang") -> str:
    dau = ["---", f"kieu: {kieu}", f"ma: {ma}", f"ten: {ten}", f"mota: {mota}", f"khinao: {khinao}"]
    if them_dong:
        dau += them_dong
    return "\n".join(dau + ["---", ""]) + than


def tep_loi(ma="QT-THU-01", ten="Bộ quy tắc thử", than_phan=None, cach_dung=True, lich_su=True) -> str:
    """Tệp quy tắc chung giả: khối đầu + `# ` + Cách dùng + Phần 1..8 + Điểm đề xuất + Lịch sử."""
    phan = than_phan if than_phan is not None else [f"## Phần {i}. Mục {i}\n\nLuật {i} của bộ thử.\n" for i in range(1, 9)]
    dong = ["---", "kieu: quytac_chung", f"ma: {ma}", f"ten: {ten}", "trang_thai: Đã duyệt", "---", "",
            f"# {ten.upper()}", ""]
    if cach_dung:
        dong += ["## Cách dùng", "", "Hướng dẫn đọc tệp – không gửi AI.", ""]
    body = "\n".join(dong) + "\n".join(phan)
    if lich_su:
        body += "\n## Điểm CPO đề xuất thêm\n\nĐề xuất – không gửi AI.\n\n## Lịch sử\n\n| Ngày | Việc |\n"
    return body


def tep_phuluc(ma="PL-THU-01", ten="Phụ lục thử", than="Nội dung phụ lục.\n") -> str:
    return "\n".join(["---", "kieu: phuluc", f"ma: {ma}", f"ten: {ten}", "mota: Phụ lục thử cho bài kiểm.",
                      "khinao: Hành động – tra · Đối tượng – quảng cáo · Cách làm – đọc bảng", "---", ""]) + than


def tep_hoc(ma="QT-HOC-THU", ten="Quy tắc học thử", than="# Quy tắc học thử\n\nLuật học.\n") -> str:
    return "\n".join(["---", "kieu: quytac_hoc", f"ma: {ma}", f"ten: {ten}", "---", ""]) + than


class NenP7(unittest.TestCase):
    """Dữ liệu tạm đủ 07 tệp + thông số; `self.ng` = mã tài khoản Chủ giả (ULID, đúng luật `aibam`)."""

    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        thongso.khoi_tao(self.dl)
        self.ng = maso.tao()

    def can_git(self):
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")

    def git(self, *doi_so: str) -> str:
        """01 lệnh git trong `bonao/` của thư mục tạm: không đọc cấu hình máy, KHÔNG đi lên thư mục cha tìm kho khác
        (`GIT_CEILING_DIRECTORIES`) – `bonao/` chưa là kho thì lệnh báo lỗi, không chạm kho nào ngoài thư mục tạm."""
        import subprocess
        bien = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                    GIT_CEILING_DIRECTORIES=str(self.dl))
        r = subprocess.run([shutil.which("git"), "-C", str(self.dl / "bonao"), "-c", "user.name=thu", "-c", "user.email=thu",
                            "-c", "core.autocrlf=false", *doi_so], capture_output=True, text=True, encoding="utf-8",
                           env=bien, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def f04(self, congcu: str | None = None) -> list[tuple]:
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            sql = "SELECT congcu, lenhcon, thamso_tomtat, nguoi_id FROM nhatky_thaotac"
            if congcu:
                return cn.execute(sql + " WHERE congcu = ? ORDER BY rowid", (congcu,)).fetchall()
            return cn.execute(sql + " WHERE congcu IN ('kynang', 'quytac') ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def g13(self, ma: str) -> list[dict]:
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cot = ("id", "phienban", "hieuluc_tu", "hieuluc_den", "trangthai", "ten", "mota_khinao", "noidung", "nguoi_khai", "nguon")
            return [dict(zip(cot, r)) for r in cn.execute(f"SELECT {', '.join(cot)} FROM kynang WHERE ma = ? ORDER BY phienban",
                                                          (ma,))]
        finally:
            cn.close()

    def khach(self, vaitro: str = "chu"):
        """TestClient đường gọi thật; phiên giả qua `dependency_overrides` (không cần đăng nhập 02 lớp)."""
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
            "nguoidung_id": self.ng, "phien_id": "p1", "vaitro": vaitro, "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)
