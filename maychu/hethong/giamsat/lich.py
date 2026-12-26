"""Lịch chạy nền tối thiểu (trước khi có lõi bot F23 ở ngày 07):
- đo máy mỗi giờ, ghi N02;
- sao lưu hằng ngày từ 02:00 giờ Việt Nam, ghi N01;
- cập nhật đang chờ việc AI chạy xong (tối đa 30 phút);
- đẩy bản sao lưu đã mã hóa lên Google Drive theo hàng chờ M01 (ngày 05), mỗi 05 phút;
- quét nguồn thông báo ở chuông mỗi 10 phút (QĐ165); đo máy, sao lưu xong thì quét ngay phần của mình; chuông bộ quy
  tắc chung (07), (08) quét cùng nhịp 10 phút và ngay sau khi tải lên (bản 0.11.0 PD30);
- tin "có bản mới" quét riêng theo nhịp dò bản mới (QĐ174: 05 phút, `capnhat.nhip_kiem_giay`);
- đọc tệp phiên Codex mới nhất mỗi 10 phút để cập nhật % hạn mức gói ChatGPT, không gọi AI (QĐ192, bản 0.7.7);
- mỗi giờ dọn thư mục lượt trò chuyện, tệp đính kèm chờ gắn, tệp lời dặn quá 03 ngày (QĐ458, bản 0.11.0 PD21).
- mỗi giờ xóa dấu "đã đọc" tin chuông (D05) quá 30 ngày (QĐ794, PTD-06; bản 0.11.2 T11-01).
- mỗi vòng (60 giây) xét lịch lấy tỷ giá Vietcombank (giờ đọc ở lịch màn 12; QĐ93, bản 0.12.6 T126-03) – việc nền riêng;
- mỗi vòng (60 giây) dọn bản đề xuất "AI sửa giúp" màn 27 quá hạn 30 phút – vòng riêng, chỉ thư mục `_dexuat_sua/` (0.11.0 PD40).
Việc nặng chạy ở luồng phụ để không chặn máy chủ web.
"""
import asyncio
import logging

from maychu.dulieu import muigio
from maychu.dulieu import saoluu
from maychu.hethong import capnhat, tygia
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import domay, thongbao
from maychu.hethong.mohinh import nangcli
from maychu.hethong.mohinh import chiase, congai, loidan, luot, quytac, tepcuoc, trochuyen
from maychu.ketnoi import drive

GIO_SAOLUU = 2
NHIP_THONGBAO_GIAY = 600   # ước lượng, chưa đo: gói AI hỏi CLI mỗi lần quét
log = logging.getLogger("igm360.lich")


_VIEC_CLI = {"viec": None}   # giữ tham chiếu việc nền kiểm công cụ AI (không bị dọn giữa chừng, không chạy chồng)
_VIEC_TYGIA = {"viec": None}   # 0.12.6 T126-03: lấy tỷ giá (gọi mạng ≤ 20 giây) chạy nền, không chạy chồng


def dang_kiem_cli() -> bool:
    v = _VIEC_CLI["viec"]
    return v is not None and not v.done()


async def _kiem_cli_nen() -> None:
    try:
        kq = await asyncio.to_thread(nangcli.luot_hang_ngay)
        log.info("công cụ AI: %s", kq)
    except Exception:  # noqa: BLE001 - lỗi 01 lượt không làm dừng lịch
        log.exception("kiểm công cụ AI lỗi")


async def _tygia_nen() -> None:
    try:
        kq = await asyncio.to_thread(tygia.chay_lich)
        if kq:
            log.info("tỷ giá: %s", kq)
    except Exception:  # noqa: BLE001 - lỗi 01 lượt không làm dừng lịch
        log.exception("lấy tỷ giá lỗi")


async def chay_mai() -> None:
    gio_do_cuoi = None
    lan_day_cuoi = 0.0
    lan_tb_cuoi = None
    lan_bm_cuoi = None
    while True:
        bay_gio = muigio.bay_chon()   # ③ QĐ636: giờ chạy lịch theo múi đã chọn
        try:
            moc = bay_gio.strftime("%Y-%m-%d %H")
            if moc != gio_do_cuoi:
                await asyncio.to_thread(domay.ghi_n02)
                await asyncio.to_thread(thongbao.quet_maychu)
                try:   # QĐ348 (X1–X4): dòng G02 trò chuyện đã đóng quá 24 giờ; lỗi không làm bỏ các việc khác của vòng
                    await asyncio.to_thread(luot.xoa_dong_cu)
                except Exception:  # noqa: BLE001
                    log.exception("xóa dòng lượt trò chuyện cũ lỗi")
                try:   # 0.11.0 P15 T6-05 (QĐ737; CDA phiếu 23 mục 30): chép bù tệp link chia sẻ TRƯỚC khi dọn 03 ngày; xóa thư mục link thu hồi
                    await asyncio.to_thread(chiase.dong_bo_tep)
                except Exception:  # noqa: BLE001
                    log.exception("đồng bộ tệp link chia sẻ lỗi")
                du = False
                try:   # T1210-15 (QĐ1111): giữ bù tệp của cuộc trò chuyện TRƯỚC khi dọn 03 ngày; xóa phần sót của cuộc, tin đã xóa
                    du = not (await asyncio.to_thread(tepcuoc.dong_bo))["loi"]
                except Exception:  # noqa: BLE001
                    log.exception("giữ tệp của cuộc trò chuyện lỗi")
                try:   # 0.11.0 PD21 (QĐ458): dọn thư mục lượt, tệp chờ, tệp lời dặn quá 03 ngày; tệp bị giữ thì lượt sau dọn
                    if du:   # còn tệp chưa giữ được thì chưa dọn, giờ sau làm lại
                        await asyncio.to_thread(loidan.don_tam_luot)
                except Exception:  # noqa: BLE001
                    log.exception("dọn thư mục lượt trò chuyện lỗi")
                try:   # 0.11.0 P14 T5-08 (QĐ728): tệp phiên Codex quá 30 ngày, giữ 01 tệp mới nhất; mặc định TẮT (DON_PHIEN_CODEX_BAT)
                    await asyncio.to_thread(congai.don_phien_codex)
                except Exception:  # noqa: BLE001
                    log.exception("dọn tệp phiên Codex quá 30 ngày lỗi")
                try:   # 0.11.0 P14 T5-04 (QĐ201, QĐ438; CDA phiếu 23 mục 16.2): cuộc ở mục "Đã xóa" quá 30 ngày → xóa hẳn
                    await asyncio.to_thread(trochuyen.don_cuoc_da_xoa)
                except Exception:  # noqa: BLE001
                    log.exception("xóa hẳn cuộc trò chuyện quá 30 ngày lỗi")
                try:   # 0.11.2 T11-01 (QĐ794, PTD-06): dấu "đã đọc" tin chuông D05 quá 30 ngày → xóa; lỗi không làm bỏ việc khác
                    await asyncio.to_thread(thongbao.don_doc)
                except Exception:  # noqa: BLE001
                    log.exception("xóa dấu đã đọc tin chuông quá 30 ngày lỗi")
                gio_do_cuoi = moc
            try:   # 0.11.0 PD40 (QĐ644 (4), CPO N-C2-3): vòng dọn 30 phút riêng của bản đề xuất màn 27; lỗi không làm bỏ việc khác
                await asyncio.to_thread(quytac.don_de_xuat)
            except Exception:  # noqa: BLE001
                log.exception("dọn bản đề xuất màn Kỹ năng lỗi")
            capnhat.xu_ly_cho()
            v = _VIEC_TYGIA["viec"]
            if v is None or v.done():   # QĐ93: lấy tỷ giá 09:00 (giờ ở lịch màn 12); tới giờ báo chưa có → giá cũ
                _VIEC_TYGIA["viec"] = asyncio.create_task(_tygia_nen())
            try:   # N0 H2 (SOAT-H2 S1–S4): lượt kẹt, hàm riêng, không chặn vòng lịch; lỗi không làm bỏ các việc khác
                await asyncio.to_thread(luot.dong_luot_ket)
            except Exception:  # noqa: BLE001
                log.exception("đóng lượt trò chuyện kẹt lỗi")
            if bay_gio.hour >= GIO_SAOLUU and not saoluu.da_co_hom_nay(bay_gio=bay_gio):
                kq = await asyncio.to_thread(saoluu.chay)
                log.info("sao lưu: %s", kq["ketqua"])
                await asyncio.to_thread(saoluu.don_truoc_nangcap)   # D1 (QĐ281): mốc 30 ngày tự đến
                await asyncio.to_thread(thongbao.quet_saoluu)
            # Y46 (QĐ271): công cụ AI tự kiểm bản mới từ 03:00 mỗi ngày; máy tắt lúc đó thì kiểm khi bật lại.
            # CDA L2: chạy thành việc nền riêng (npm tải lâu), vòng lịch không chờ.
            if bay_gio.hour >= nangcli.GIO_KIEM and not nangcli.da_kiem_hom_nay(bay_gio) and not dang_kiem_cli():
                _VIEC_CLI["viec"] = asyncio.create_task(_kiem_cli_nen())
            if lan_tb_cuoi is None or asyncio.get_running_loop().time() - lan_tb_cuoi >= NHIP_THONGBAO_GIAY:
                lan_tb_cuoi = asyncio.get_running_loop().time()
                await asyncio.to_thread(congai.quet_codex)   # 0.7.7: đọc tệp phiên Codex, không gọi AI
                kq = await asyncio.to_thread(thongbao.quet)
                if any(v != "dat" for v in kq.values()):
                    log.info("quét thông báo: %s", kq)
                try:   # 0.11.0 PD30: chuông (07), (08) bộ quy tắc chung mỗi 10 phút; lỗi không làm bỏ các việc khác
                    await asyncio.to_thread(thongbao.quet_quytac)
                except Exception:  # noqa: BLE001
                    log.exception("quét chuông bộ quy tắc chung lỗi")
            if lan_bm_cuoi is None or asyncio.get_running_loop().time() - lan_bm_cuoi >= capnhat.nhip_kiem_giay():
                lan_bm_cuoi = asyncio.get_running_loop().time()
                await asyncio.to_thread(thongbao.quet_banmoi, None, True)
            if asyncio.get_running_loop().time() - lan_day_cuoi >= 300:
                lan_day_cuoi = asyncio.get_running_loop().time()
                # QĐ277: công tắc "Sao lưu Google Drive" tắt thì lịch không đẩy
                kq = await asyncio.to_thread(drive.day_hang_cho) if thongso.drive_bat() else {}
                if kq.get("day") or kq.get("loi"):
                    log.info("đẩy Drive: %s", kq)
        except Exception:  # lỗi 01 lượt không được làm dừng lịch
            log.exception("lịch chạy nền gặp lỗi")
        await asyncio.sleep(60)
