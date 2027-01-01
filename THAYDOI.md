# Thay đổi của IGM360

Mỗi bản 01 mục, viết bằng lời thường. Phần mềm đọc tệp này để hiện "Có bản mới" ở Cài đặt, ngăn Cập nhật.
Dòng "Tóm tắt:" ngắn (dưới 50 ký tự) hiện ở bảng lịch sử cập nhật; các dòng "- " hiện ở khối có gì mới.

## 0.12.11
Tóm tắt: Sửa lỗi ghi số khi bấm “Ghi nhận phần đã rõ”
Nâng dữ liệu: không
- Sửa lỗi bấm “Ghi nhận phần đã rõ” khi câu trả lời còn trong ô hoặc chưa áp dụng thì số vẫn được ghi theo cách hiểu cũ, ví dụ số ghi theo nghìn chưa nhân nghìn.
- Sửa lỗi câu trả lời đã gõ bị mất khi bấm nút này.

## 0.12.10
Tóm tắt: Đọc tệp .xls, tìm mã viết kiểu nào cũng ra
Nâng dữ liệu: không
- Đọc được tệp Excel cũ (.xls) như .xlsx: ghi số, hỏi AI.
- Số trong Word, PDF, ảnh, bản quét: ghi được ở bản sau. Các tệp này vẫn lưu và hỏi AI được. Hỏi về ảnh thì chọn mô hình ở nhóm Claude · Code; PDF quét thì AI chưa đọc đủ nội dung.
- Bộ mã chung: gõ mã viết kiểu nào cũng ra, ví dụ AO99 ra cả AO-99 và AO.99; tên gõ không dấu cũng ra. Không có mã nào khớp thì màn báo rõ.
- Thêm mã ngoài: có thêm ô Loại mã, Ghép với. Mã chỉ khác cách viết với mã cùng shop đang ghép hàng khác thì hỏi trước khi lưu. Thêm mã mới ở Bộ mã chung mà tên gần giống mã đã có cũng hỏi trước.
- Shop, SKU đã "Thay đổi từ ngày": thêm lại mã ngoài, thành phần combo không còn bị ghi trùng; nhập giá vốn tạm tính mới thì giá cũ tự kết thúc.
- Bảng điều hành: bấm %Ads ở từng shop để xem chi phí quảng cáo, doanh thu và tệp gốc của shop đó.
- Khung "Dòng gốc": số cộng từ nhiều hàng trong tệp thì hiện đủ từng hàng và dòng Tổng. Số đã sửa tay ghi cả số trong tệp.
- Khi phần mềm hỏi về tệp ghi nhiều hàng cho 01 ngày: bảng ví dụ hiện đủ các hàng của từng ngày; ngày nào chưa hiện thì nêu rõ.
- Câu báo ngày sẽ hết số nêu rõ 03 ngày đầu và còn bao nhiêu ngày khác. Ngày đã có số thì không báo nữa.
- Danh sách tệp và trang đọc tệp ghi cùng 01 tên: "Chờ xác nhận" là còn chờ trả lời, "Chưa ghi" là phần mềm chưa có chỗ ghi.
- Kết nối Google Drive chưa được: lý do nằm lại trên thẻ tới khi kết nối được. Đang mở bằng địa chỉ dạng số hoặc chưa có https thì báo trước khi bấm Kết nối.
- Trò chuyện AI: chưa gõ chữ và chưa có tệp kèm thì nút Gửi mờ, chưa bấm được.
- Trò chuyện AI: gửi được tệp mà không cần gõ chữ. AI nói ngắn tệp có gì, rồi hỏi muốn làm gì. Cuộc mới lấy tên tệp đầu tiên làm tên.
- Bấm "Cập nhật ngay" mà lệnh chưa gửi được hoặc bị từ chối: dùng tiếp được ngay, không phải khởi động lại. Chưa rõ kết quả thì "Tua lại", "Xóa vĩnh viễn" chờ tối đa 75 phút.
- Cổng nạp, trang đọc tệp, Bảng điều hành: số dài, giờ, trạng thái Google Drive, nhãn biểu đồ hiện đủ chữ; ngày tháng không bị tách làm 02 dòng. Bấm nút ở trang đọc tệp thì nội dung giữ nguyên vị trí.
- Viết lại 22 câu cho dễ hiểu: màn Kỹ năng, tệp kèm ở Trò chuyện AI, giọng đọc. Sửa chữ câu hỏi lại tên shop ở Cổng nạp.
- Nâng thư viện đọc tệp PDF lên bản mới.
- Trò chuyện AI: tệp gửi vào cuộc và tệp AI tạo được giữ tới khi cuộc bị xóa hẳn. Tệp đã bị dọn trước đó thì đính kèm lại.
- Cổng nạp: hàng đang "Chờ xác nhận" không tự ghi vào báo cáo khi đổi loại tiền hoặc trả lời câu khác. Gõ "hàng … để chờ" thì số đã rõ vẫn ghi, chỉ phần chưa rõ chờ.
- Thông báo: tệp trong cuộc trò chuyện không mở được thì chuông báo, nêu rõ tệp nào, cuộc nào và cách xử lý.
- Bộ mã chung: thêm nhân viên có chọn Tình trạng, Ngày nghỉ việc thì lưu được, đúng như đã nhập.
- Cổng nạp trên máy tính xếp lại: khung Nạp tệp nằm cùng hàng với 04 ô số, danh sách rộng trọn khung, tên tệp hiện đủ.
- Trò chuyện AI: tìm cuộc cũ theo tên cuộc cũng ra. Bấm Gửi khi tệp chưa tải xong thì đoạn trích dẫn vẫn còn. Trên điện thoại, câu trả lời của AI luôn nằm sát trái.
- Trang đọc tệp: bảng "AI hiểu là", "Đối chiếu tổng tháng" không đủ chỗ thì xếp thành từng khối, không phải kéo ngang. Bảng điều hành: tên trang tính dài hiện đủ.
- Cập nhật mà bản mới không lên: sau 75 phút bấm lại được nút "Quay về bản trước".

## 0.12.9
Tóm tắt: AI đọc sổ bán hàng, ra báo cáo
Nâng dữ liệu: có
- Nạp sổ bán hàng Excel, CSV ở Cổng nạp: AI tách doanh số, số đơn, quảng cáo, hủy, hoàn theo từng shop, từng ngày. Xem lại rồi bấm "Ghi và xem báo cáo".
- Chỗ chưa rõ thì phần mềm hỏi, kèm số lấy từ tệp: bấm nút có sẵn, hoặc gõ bằng lời. Gõ chưa đủ rõ thì AI hỏi tiếp; rõ rồi AI nhắc lại cách hiểu, đúng thì bấm "Đúng, áp dụng".
- "AI hiểu là" nêu cách hiểu kèm căn cứ: trong tệp, ở lần nạp trước, hoặc theo thông tin shop đã khai. Chưa đúng thì bấm "Đổi", hoặc bấm "Sửa cách hiểu" để gõ lại bằng lời. Câu đã trả lời cũng bấm "Đổi" để trả lời lại.
- Còn chỗ chưa trả lời được: bấm "Ghi nhận phần đã rõ", rồi "Ghi và xem báo cáo" để số đã rõ vào báo cáo trước. Phần còn lại ghi "Chờ xác nhận" để trả lời sau. Khoản phần mềm chưa có chỗ ghi thì mở tệp sẽ thấy "Chưa ghi", các số khác vẫn ghi.
- Tệp cùng bố cục từ lần sau: phần mềm nhớ câu đã trả lời, chỉ dùng lượt AI khi còn chỗ chưa rõ. Số lệch bất thường so với số thường ngày của shop thì hỏi lại.
- Nạp lại tệp đã sửa: xem số cũ, số mới, chênh lệch trước khi ghi. Tệp sau đã thay số của tệp cũ mà cần dùng lại số cũ thì mở tệp cũ, bấm "Ghi lại số này". Loại bỏ 01 lần nạp thì số của lần đó ra khỏi báo cáo, bản gốc vẫn giữ; có lần nạp khác ghi cùng dòng thì phần mềm chỉ cách loại bỏ.
- Tệp chỉ có tổng tuần, tổng tháng vẫn ghi được, xem ở kỳ Tuần, kỳ Tháng.
- Số trong Word, PDF, ảnh, bản quét, tệp .xls: ghi được ở bản sau. Các tệp này vẫn lưu và hỏi AI được. Hỏi về ảnh thì chọn mô hình ở nhóm Claude · Code; PDF quét và tệp .xls thì AI chưa đọc đủ nội dung.
- Màn Bảng điều hành mới (máy tính và điện thoại): doanh thu, quảng cáo, hủy, hoàn theo kỳ, sàn, shop; so cùng kỳ; biểu đồ doanh thu ngày; xếp hạng shop. Bấm vào số để xem số đó lấy từ đâu trong tệp.
- Thiếu tỷ giá quản trị của tháng thì dùng tỷ giá tháng gần nhất trước đó và ghi rõ trên màn. Trước đó chưa tháng nào có tỷ giá thì hiện riêng từng loại tiền.
- Bộ mã chung trên điện thoại: xem được hết danh sách trên 100 dòng. Không khai được 02 shop trùng cả tên, kênh, tiền tệ.

## 0.12.8
Tóm tắt: Cổng nạp mọi loại tệp, hỏi AI về tệp
Nâng dữ liệu: có
- Màn Cổng nạp (máy tính và điện thoại): kéo thả hoặc chọn mọi loại tệp, mỗi tệp tối đa 300 MB. Bản gốc lưu trên Google Drive; tệp đã nạp rồi thì báo, không nạp lại. Cần kết nối Google Drive trước khi nạp.
- Danh sách lô nạp chia 03 nhóm Bảng số liệu · Văn bản, ảnh · Tệp khác. Xem trước 20 hàng đầu mỗi trang tính của Excel (.xlsx, .xlsm), CSV kèm danh sách ô lỗi. Tệp đã lưu trên Drive thì tải được bản gốc.
- Nút "Hỏi AI về tệp này" mở cuộc trò chuyện mới có sẵn tệp; gõ câu hỏi rồi gửi.
- Khi hỏi, AI đọc thêm PowerPoint (.pptx), tệp .odt, .ods và tệp nén .zip, .tar, .gz, .bz2, .xz. Với .xls, .rar và loại khác, bản này AI nhận thông tin tệp và các đoạn chữ dò được, có thể thiếu; các bản sau đọc đủ dần.
- Tệp .zip có mật khẩu: bấm "Tệp có mật khẩu" ở ô nhập Trò chuyện AI rồi gõ mật khẩu. Mật khẩu chỉ dùng trong lượt đó, không lưu, không gửi cho AI. Tệp .zip mã hóa kiểu AES chưa mở được nên không hiện nút này.
- Ô ngày trong Excel hiện đúng ngày khi hỏi AI, trước đây hiện thành số.
- Nguồn AI chưa xem được ảnh thì cuối câu trả lời ghi rõ tên ảnh chưa xem.
- Khi đăng xuất hoặc đăng nhập tài khoản khác, tin nhắn, nội dung đang soạn và tệp đính kèm của người trước không còn trên màn.

## 0.12.7
Tóm tắt: Bộ mã chung gọn nhóm danh mục
Nâng dữ liệu: không
- Màn Bộ mã chung (máy tính và điện thoại): bấm tên nhóm danh mục để mở hoặc thu; mở 01 nhóm thì nhóm khác thu, nhóm chứa danh mục đang chọn tự mở.
- Bỏ nhóm Tỷ giá khỏi Bộ mã chung (vào Tỷ giá từ thanh trái); các nhóm đánh số lại 01–07.

## 0.12.6
Tóm tắt: Bộ mã chung, tỷ giá Vietcombank
Nâng dữ liệu: có
- Màn Bộ mã chung (máy tính và điện thoại): danh mục Kho, SKU, Barcode, Combo, Ghép mã ngoài, Tài khoản, Nhà cung cấp, Khoản chi, Giá vốn tạm tính… Thêm, sửa (Sửa lỗi gõ hoặc Thay đổi từ ngày), ngừng, dùng lại, xóa, bỏ ghép, xem lịch sử 01 mã; mọi thao tác hoàn tác được. Mã hiện bằng số tăng dần, không cấp lại số đã xóa.
- Màn Tỷ giá (máy tính và điện thoại): biểu đồ 14 ngày, bảng tỷ giá ngày, tỷ giá quản trị tháng nhập tay, khóa tháng. Tài khoản chỉ xem không thấy nút ghi. Sửa giá đã có phải ghi lý do.
- Tự lấy tỷ giá Vietcombank lúc 09:00 (giờ đặt ở lịch chạy), cặp MYR/VND và USD/VND. Tới 09:30 chưa lấy được thì dùng giá gần nhất, ghi nhãn tỷ giá cũ. Có nút Lấy lại từ Vietcombank.
- Giá nhập lệch nhiều so với giá gần nhất: hộp "Giá lệch …% so với ngày …" hỏi lại – Sửa lại, hoặc ghi lý do rồi Vẫn lưu. Giá Vietcombank lệch hoặc lạ thì không ghi ô đó.
- Cài đặt › Thông số có "Ngưỡng lệch tỷ giá", mặc định 20%, nhận số lẻ từ 0,01 đến 100.
- Tiền AI ở màn Giám sát AI và Mô hình AI có thêm số đồng Việt tham khảo, quy đổi theo giá USD/VND gần nhất.
- Thanh trái: nhóm TRÒ CHUYỆN có icon, khối logo có đường kẻ chân.
- Số phần trăm viết liền ký hiệu: "70 %" thành "70%", "80 %" thành "80%".

## 0.12.5
Tóm tắt: Lệnh /memory, lưu tài liệu vào bộ não
Nâng dữ liệu: không
- Trò chuyện AI có lệnh /memory: xem mục lục điều AI đã nhớ trong bộ não của cuộc đang mở, nhóm theo 04 loại sổ, mỗi loại tối đa 20 mục, mục Ưu tiên đứng trước. Chỉ tài khoản Chủ thấy lệnh; lệnh chỉ đọc, không gửi AI.
- Gõ "lưu vào bộ não" trong tin nhắn: tệp đính kèm được nạp vào kho của thư mục rồi AI chưng cất thành tri thức. Không đính kèm thì dùng tài liệu kho mà câu trả lời liền trước đã đọc. Chỉ tài khoản Chủ; cuộc trò chuyện phải nằm trong 01 thư mục.
- Tài liệu dài cần nhiều mẻ thì phần mềm hỏi trước khi chạy. Xong có bong bóng báo số mục đã ghi, nút Xem (mở Bộ não › Tự học) và Hoàn tác.
- Gõ "lưu vào bộ não" lúc AI đang trả lời: câu vào hàng chờ, tới lượt câu đó thì tự chạy.
- Menu chọn thư mục: tên thư mục dài cắt gọn bằng "…" trong khung, di chuột vào thấy tên đầy đủ.

## 0.12.4
Tóm tắt: Bộ não: cây tệp, thư mục, AI tự học
Nâng dữ liệu: có
- Mục "Bộ não" mới trên thanh trái, ngay sau Trò chuyện AI, có 02 thẻ Tệp tin và Tự học.
- Tệp tin: cây tệp của bộ não – tạo tệp, tạo thư mục con, ghim, luôn mở sẵn, tải thư mục, đổi tên, xóa (hoàn tác được); tìm theo Tên hoặc Nội dung.
- Sổ tri thức: xem từng mục AI đã học; sửa, gỡ (ghi lý do nếu muốn), Ưu tiên tối đa 03 mục để AI luôn đọc trước, Khóa / Mở khóa; mọi thao tác hoàn tác được.
- AI tự học từ trò chuyện: khi nhắn lại sau lúc nghỉ, khi trò chuyện liền thì 02 giờ 01 lần, khi nhờ ghi nhớ thì học ngay. Không gửi tin vào khung trò chuyện.
- Trang Tự học: 04 số, các lần ghi sổ gần đây, nhật ký học, nút Hoàn tác lần học gần nhất (chỉ Chủ). Sự việc học hỏng 03 lần thì có chuông và khối báo với nút Nhờ AI xử lý, Học lại.
- Thư mục trò chuyện: menu ⋯ thêm Đổi icon (28 icon) và Xóa thư mục – các cuộc trò chuyện ra ngoài thư mục, tài liệu kho của thư mục được gỡ.
- Khung thư mục 03 thẻ Hướng dẫn · Đã học · Tài liệu: hướng dẫn riêng ghép vào mọi lượt; ghim tài liệu để AI đọc trước; thêm tài liệu từ máy, từ Bộ não hoặc dán link.
- Khi trả lời, AI tự mở tệp trong bộ não khi cần. Thay tài liệu bằng bản mới thì mục tri thức dựa vào bản cũ được học lại: giữ, sửa hoặc hết hiệu lực.

## 0.12.3
Tóm tắt: Nền bộ não: sổ tri thức, sổ sự việc
Nâng dữ liệu: không
- Khi trò chuyện, AI nhận kèm tối đa 06 mục tri thức khớp câu hỏi, khung riêng với 06 đoạn tài liệu kho, có 02 chỗ cho rủi ro và cơ hội. Sổ tri thức còn trống – AI bắt đầu tự học từ bản 0.12.4.
- Cảm xúc anh thả và câu trả lời anh ghim được ghi lại làm nguyên liệu cho bộ não tự học.
- Gỡ 01 tài liệu khỏi kho thì mục tri thức chỉ dựa vào tài liệu đó tự hết hiệu lực.

## 0.12.2
Tóm tắt: Ngăn Tài liệu, AI đọc kho khi trả lời
Nâng dữ liệu: không
- Cuộc trò chuyện trong thư mục có nút "Tài liệu · số" ở đầu cuộc hoặc mục "Tài liệu" trong menu ⋯ của thư mục: mở ngăn để xem, tìm và nạp tài liệu của thư mục.
- Nạp PDF, Word, Excel (mỗi tệp tối đa 300 MB); mỗi dòng hiện đang đẩy lên Drive, đang đọc, đã đọc bao nhiêu trang hoặc đọc lỗi.
- Khi trả lời, AI tự tìm trong kho của thư mục và dùng đoạn phù hợp; cả ChatGPT và Claude đều đọc được kho.
- Menu ⋯ của mỗi tài liệu: Xem bản chữ AI đọc, Thay bằng bản mới (AI dùng bản cũ tới khi đọc xong bản mới), Gỡ khỏi kho.
- Bản cũ: khôi phục bản đã gỡ hoặc đã bị thay – phần mềm tải lại tệp gốc từ Google Drive rồi đọc lại (cần Google Drive đang nối).
- Khối Nguồn dưới câu trả lời liệt kê tài liệu AI đã đọc trong kho (tên · trang) trước các trang web; bấm vào để xem bản chữ AI đọc.
- PDF có trang là ảnh quét hiện biểu tượng vàng, số trang đọc được trên tổng số trang và câu báo trang nào là ảnh quét, chưa đọc được chữ.

## 0.12.1
Tóm tắt: Kết nối Google Drive, nền kho tài liệu
Nâng dữ liệu: có
- Nguồn dữ liệu: thẻ Google Drive mới. Tài khoản Chủ dán Mã ứng dụng Google và Mã bí mật ứng dụng, sao chép Địa chỉ chuyển về dán vào trang Google rồi bấm Kết nối; bấm Ngừng để thôi nối. Tài khoản khác chỉ xem trạng thái.
- Kho tài liệu chỉ nhận tệp khi đã kết nối Google Drive; chưa nối thì máy chủ không giữ gì.
- Tệp gốc lưu trên Google Drive của bạn; máy chủ chỉ giữ bản chữ để AI tìm.
- Mỗi tệp tối đa 300 MB; tài liệu dài hơn 2.000.000 ký tự thì kho chỉ đọc phần đầu và báo.
- Màn nạp tài liệu có ở bản sau (0.12.2).

## 0.12.0
Tóm tắt: Tự ngắt tài khoản AI bị hãng khóa
Nâng dữ liệu: không
- Hãng báo khóa 01 tài khoản AI thì phần mềm tự ngắt riêng tài khoản đó, các tài khoản khác vẫn chạy; chuông báo 01 lần.
- Thẻ tài khoản ở Mô hình AI hiện nhãn vàng "Hãng khóa" và giờ ngắt; nhờ hãng mở khóa rồi bấm "Bật lại" (chỉ Chủ).
- Gọi bằng giọng cũng không dùng tài khoản đang bị ngắt.

## 0.11.2
Tóm tắt: Đã đọc từng tin chuông, linh vật đổi mép, nhớ chỗ
Nâng dữ liệu: không
- Chuông thông báo: bấm vào 01 tin thì tin đó thành đã đọc, số trên chuông giảm theo; nút Đọc hết giữ như cũ.
- Cài đặt › Giọng nói: bấm Thử loa thì nút đổi thành Dừng thử, bấm lại để dừng; đọc xong tự về Thử loa.
- Đọc câu trả lời: đoạn nào đọc lỗi thì tự đọc lại 01 lần bằng đúng giọng đã chọn, không đổi giọng giữa chừng; vẫn lỗi thì dừng và báo.
- Linh vật: kéo được sang mép trái hoặc mép phải; thả sát mép thì nép vào, thả xa mép thì đứng ngoài.
- Linh vật nhớ chỗ theo từng người: đăng nhập ở máy hoặc trình duyệt khác vẫn hiện đúng mép, đúng chiều cao đã đặt.
- Gọi bằng giọng: đăng nhập ChatGPT vừa hết hạn thì phần mềm tự kết nối lại và thử thêm 01 lần, vẫn lỗi thì chuyển sang Cơ bản như cũ; gỡ hoặc đăng nhập lại tài khoản ChatGPT thì lần gọi sau dùng ngay đăng nhập mới.

## 0.11.1
Tóm tắt: Gọi AI bằng giọng, mức suy nghĩ theo loại việc
Nâng dữ liệu: không
- Gọi bằng giọng: bấm nút ở hàng dưới ô nhập hoặc ở menu linh vật để nói chuyện thẳng với AI qua ChatGPT Live; lời hai bên ghi thành tin thường trong cuộc trò chuyện.
- Thanh gọi hiện Đang kết nối, Đang nghe, AI đang nói, Đang làm: {việc}, Mic đang tắt, Đang nối lại; có nút tắt mic và kết thúc cuộc gọi; màn hẹp chỉ còn icon, không cắt chữ.
- Trước khi gọi có câu báo: tiếng nói và các tin gần nhất của cuộc trò chuyện được gửi tới OpenAI, kể cả khi cuộc đang dùng AI hãng khác; phần mềm không lưu tiếng.
- ChatGPT Live chưa mở được thì cuộc gọi tự chuyển sang đường Cơ bản: nói vào micro, AI trả lời bằng giọng đọc.
- Cài đặt › Giọng nói: chọn Cách gọi (ChatGPT Live · Cơ bản, chỉ Chủ đổi), chọn Giọng khi gọi; khi chưa dùng được ChatGPT Live thì ghi lý do và cách mở.
- Cuộc đang gọi thì chưa tua lại được; Xóa vĩnh viễn cuộc trò chuyện xóa luôn dữ liệu giọng nói của cuộc.
- Màn Mô hình AI: đặt Mức suy nghĩ riêng cho từng loại việc; chỉ tài khoản Chủ đổi, tài khoản khác chỉ xem.
- Cài đặt › Mức dùng: bảng so token mỗi lượt 07 ngày trước và sau bản 0.11.0 (Trò chuyện AI, Việc nền, Cộng); đủ 07 ngày có tin chuông.

## 0.11.0
Tóm tắt: Linh vật nổi, nghe đọc, ô nhập mới
Nâng dữ liệu: không
- Trò chuyện AI: ô nhập nhiều dòng (Enter gửi, Shift + Enter xuống dòng); nút +, kéo thả, dán ảnh để gửi kèm tệp; AI đọc được chữ trong tệp Word, Excel, PDF.
- Hàng dưới ô nhập: chọn mô hình và mức suy nghĩ, vòng hạn mức, micro ghi âm thành chữ; mỗi cuộc nhớ riêng mô hình và mức suy nghĩ.
- Gõ thêm khi AI đang trả lời: câu xếp hàng chờ (tối đa 10 câu); nút Dừng và phím Esc; Tua lại từ 01 câu để hỏi lại từ đó.
- Tin AI: vẽ bảng, danh sách, khối lệnh có nút sao chép; hiệu ứng đang nghĩ, "Đã chạy n bước", nguồn tham khảo.
- Dưới mỗi tin: thả cảm xúc, trích tin để hỏi tiếp, sao chép, nghe đọc; nút chọn nhanh khi AI hỏi lại; gợi ý câu tiếp theo (bật ở nút +); gõ "/" để mở danh sách lệnh.
- Ghim tin: thanh ghim ở đầu cuộc, danh sách ghim, "Đưa lên đầu"; thanh mốc câu hỏi để nhảy nhanh tới câu đã hỏi.
- Vùng tin tự theo tin mới; nút tròn về tin mới nhất.
- Danh sách hội thoại: menu ⋯ đổi tên, lưu trữ, xóa; tải thêm khi cuộn.
- Cuộc đã xóa: xem lại (chỉ đọc), Lấy lại, Xóa vĩnh viễn.
- Cuộc dài: AI tự tóm các lượt cũ để đọc tiếp; xem bản tóm, bật hoặc tắt ở Thông số.
- Chia sẻ link: trang link xem và tải được tệp AI tạo; mã QR, "Tải ảnh QR" ra tệp ảnh nền trắng; Quản lý link ghi trạng thái cuộc.
- Nghe đọc câu trả lời: chọn giọng ở Cài đặt › Giọng nói, bấm Nghe đọc ở từng tin.
- Linh vật nổi ở mọi màn, đổi vẻ mặt theo lượt AI, hợp chế độ Tối; chỉnh cỡ, thay ảnh riêng (chỉ Chủ); bấm linh vật mở menu nhanh, tự thêm, bỏ, sắp mục ở Cài đặt › Linh vật.
- Màn "Kỹ năng, quy tắc": xem, sửa kỹ năng và quy tắc của AI; duyệt đề xuất kỹ năng; AI ghi tệp phải qua bước duyệt.
- AI xưng hô theo từng người dùng; hồ sơ gửi AI tối đa 4.000 ký tự, có báo khi rút gọn.
- Thứ tự dùng nguồn AI; tự chuyển tài khoản khi hết hạn mức; dọn tệp phiên Codex quá 30 ngày.
- Sao lưu hằng ngày thêm bộ não, hồ sơ và tệp giữ cùng link.
- AI gọi công cụ lạ: dừng cả lượt, báo chuông.

## 0.10.1
Tóm tắt: Đầu màn đứng yên, thanh trái mới
Nâng dữ liệu: không
- Mọi màn trên máy tính: đầu màn (tên màn, mô tả, nút chính) đứng yên, chỉ phần nội dung cuộn; chuông, âm thanh, chế độ màu nằm cuối hàng đầu màn, không còn che nút.
- Trên điện thoại: thanh trên và thanh dưới đứng yên khi cuộn.
- Thanh trái: "Trò chuyện AI" ghim trên cùng; tên 04 nhóm có biểu tượng; nhóm HỆ THỐNG luôn ở đáy; các nhóm giữa cuộn riêng khi màn thấp.
- Chân thanh trái ghi số bản và "by UNI TECH"; nút thu gọn chỉ còn biểu tượng; khi thu gọn vẫn thấy số bản.
- Trò chuyện AI: hàng đầu, danh sách cuộc trò chuyện và vùng tin cuộn riêng; ô nhập và chọn mô hình luôn ở đáy, không phải cuộn tới cuối mới thấy.
- Kéo mép cột danh sách để đổi độ rộng, bấm đúp để về mặc định; nút "Thu gọn cột" thu danh sách thành dải hẹp có 03 nút: "Mở lại cột", "Trò chuyện mới", "Tìm hội thoại cũ"; phần mềm nhớ lựa chọn.
- Mô hình AI: 03 thẻ Claude, ChatGPT, Khóa API luôn cùng 01 hàng, cao bằng nhau, không vỡ chữ ở màn hẹp; thẻ ChatGPT dùng chung chữ "Kết nối" như Claude.
- Chế độ Tối: logo ChatGPT màu trắng cho rõ (chế độ Sáng giữ màu đen).
- Cài đặt: các khối cùng đáy với thanh trái; dòng ghi chú cuối ngăn nằm ở dải chân riêng.
- Sửa lỗi: ô "Tìm hội thoại cũ" không còn tràn ra ngoài cột; chế độ Tối ô gõ tin không còn nền xám; câu báo lỗi không còn 02 dấu chấm; thanh trái thu gọn không lộ chữ; trên điện thoại ô nhập sát thanh dưới.

## 0.10.0
Tóm tắt: Cài đặt mới, tên miền riêng, chế độ tối
Nâng dữ liệu: có
- Cài đặt bố trí lại thành 07 ngăn: Chung, Thông số, Thông báo, Mức dùng, Tài khoản và 02 lớp, Cập nhật, Két khóa; khối thông số chưa đặt ở trên; trên điện thoại chọn ngăn rồi mới mở nội dung.
- Ngăn Chung: chọn màu Sáng, Tối hoặc Theo hệ thống; đổi múi giờ; giữ dấu ảnh AI; đổi tên miền riêng (máy chủ cần chạy 01 lệnh nâng cấu hình, tên gốc luôn dùng được).
- Ngăn Thông báo: bật, tắt từng loại thông báo; 08 loại nghiêm trọng luôn báo; có loại mới "Cập nhật xong".
- Ngăn Mức dùng: hạn mức gói AI, lượng token cửa sổ 05 giờ so với đỉnh 60 ngày, biểu đồ token theo giờ, giờ bận trong 07 ngày, chi phí AI tháng; đặt mức trần 05 giờ.
- Ngăn Két khóa: xem các khóa, hạn dùng, khóa sắp hết hạn; đổi hoặc xóa khóa.
- Ngăn Tài khoản và Cập nhật bố trí lại cho dễ đọc; Công cụ AI hiện dạng danh sách trên màn hẹp.
- Chuông, âm thanh, chế độ màu nằm ở góc phải khung; chuông chia 02 thẻ Thông báo và Cần xử lý; Tạm tắt thông báo, tin nghiêm trọng vẫn báo; có tiếng báo khi có tin mới.
- Tài khoản chuyển vào nhóm HỆ THỐNG, bấm mở menu tài khoản: vai trò, Tài khoản và 02 lớp, Có gì mới, Trợ giúp, Đăng xuất.
- Chuông báo khi đổi tên miền, đổi múi giờ (ghi rõ cũ → mới) và khi cập nhật xong.
- Hộp báo nhanh có biểu tượng theo loại: lỗi, xong, thông tin; báo lỗi và thông tin giữ tới khi bấm Đóng.
- Giờ trên màn, ngày số liệu theo múi giờ đã chọn.
- Quay về bản trước bị khóa khi phần mềm vừa cài mới, chưa có dữ liệu của bản trước (ghi rõ lý do).
- Bỏ vạch màu bên trái ở mục đang chọn, dải cảnh báo, hộp báo.
- Nâng dữ liệu lên bản 5: thêm sổ sự việc để bộ não học; chỉ số và quy tắc kiểm đủ nhận thêm kỳ quý, năm.
- Tạo thư mục bộ não chung, lưu lịch sử thay đổi.
- Sửa lỗi: chuông không còn hỏng cả bảng khi có 01 tin lỗi; tin đến cùng giây lúc bấm Đọc hết không bị tính là đã đọc; giờ kiểm công cụ AI kế tiếp ghi đúng ngày; nút trên điện thoại không còn bị cắt chữ.

## 0.9.4
Tóm tắt: Sửa lỗi nâng công cụ AI không cài được
Nâng dữ liệu: không
- Sửa lỗi nâng công cụ AI luôn dừng ở bước cài đặt do 02 tệp cấu hình npm trùng nhau; Claude · Code 2.1.332 được thử lại 01 lần.

## 0.9.3
Tóm tắt: Sửa lỗi nâng công cụ AI khi mạng chập chờn
Nâng dữ liệu: không
- Sửa lỗi nâng công cụ AI bị ghi hỏng vì lỗi mạng hoặc quá giờ: nay hoãn và tự thử lại, tối đa 03 lần; Claude · Code 2.1.332 được thử lại 01 lần.

## 0.9.2
Tóm tắt: Sửa lỗi nhật ký nâng công cụ AI
Nâng dữ liệu: không
- Sửa lỗi nâng công cụ AI chưa đạt mà nhật ký không ghi bước nào chưa đạt: nay ghi bước và đoạn cuối câu lỗi (đã che mã).

## 0.9.1
Tóm tắt: Sửa ô mật khẩu, màn Thông số
Nâng dữ liệu: không
- Ô mật khẩu: hình con mắt cho biết mật khẩu đang ẩn (mắt gạch chéo) hay đang hiện (mắt mở).
- Cài đặt › Thông số trên cửa sổ hẹp: tên thông số không còn bị chữ đè; giá trị và nút Sửa luôn nằm bên phải, không bị tràn hay cắt.

## 0.9.0
Tóm tắt: Giao diện mới
Nâng dữ liệu: không
- Các màn trong phần mềm có phông nền xanh nhạt cùng kiểu trang đăng nhập; bảng, số liệu, biểu đồ vẫn nằm trên khối trắng để dễ đọc.
- Trên máy tính: menu bên trái nằm trên phông, mục đang chọn là ô trắng; vùng làm việc thành khung nổi viền mảnh; Trò chuyện AI chia 02 khung: danh sách và hội thoại.
- Chuông và tài khoản chuyển lên ngay dưới logo; bỏ thanh trên cùng, thu gọn menu bằng nút "Thu gọn menu" ở cuối menu.
- Cài đặt › Tài khoản và 02 lớp có công tắc tắt, bật đăng nhập 02 lớp: tắt phải nhập mật khẩu và mã 06 số; khi đang tắt, chuông luôn nhắc; bật lại thì mọi máy khác tự đăng xuất.
- Trên điện thoại cũng có phông nền mới.

## 0.8.10
Tóm tắt: Sửa màn Cập nhật
Nâng dữ liệu: không
- Máy lên bản mới hơn bản bạn bấm thì "Kiểm sau cập nhật" không còn báo nhầm "chưa lên đúng bản", phần tiến độ không còn đứng yên.
- Màn Cập nhật không còn tự tải lại liên tục.
- Sau lần cập nhật như vậy, tự nâng công cụ AI chạy lại bình thường.

## 0.8.9
Tóm tắt: Đăng nhập mới
Nâng dữ liệu: không
- Logo IGM360 mới ở menu bên trái và trang đăng nhập; thẻ trình duyệt và màn hình chính iPhone có biểu tượng IGM360.
- Trang đăng nhập làm mới: nền nhiều lớp có chiều sâu, linh vật chào mừng khi mở trang và đổi động tác khi đang đăng nhập, khi báo lỗi, khi nhập mã 02 lớp.
- Nút Đăng nhập hiện "Đang xử lý…" trong lúc chờ, không bấm lại được; nút xem mật khẩu đổi hình theo lúc hiện hoặc ẩn mật khẩu.
- Máy đặt giảm chuyển động thì linh vật và nền đứng yên.

## 0.8.8
Tóm tắt: Tăng bảo mật AI
Nâng dữ liệu: không
- Tăng bảo mật cho công cụ AI: mỗi nơi dùng AI chỉ được dùng đúng công cụ cần cho việc đó.
- AI không nhận mật khẩu và mã quản trị.
- Trò chuyện AI, Gọi thử, việc chạy nền dùng bộ công cụ đã giới hạn.

## 0.8.7
Tóm tắt: Trả lời chạy nền
Nâng dữ liệu: không
- Claude và ChatGPT hiện chữ chạy dần trong lúc trả lời.
- Câu trả lời của AI chạy trên máy chủ: bạn tải lại hoặc đóng trang giữa chừng, câu trả lời vẫn chạy tiếp và tự lưu; mở lại hội thoại, câu trả lời hiện khi xong.
- Khi phần mềm đang chờ cập nhật, câu hỏi mới chưa được nhận: khung chat báo ngay dưới câu hỏi, câu hỏi vẫn ở ô nhập để bạn gửi lại sau khi cập nhật xong.
- Phần mềm khởi động lại giữa lúc AI đang trả lời thì hội thoại có tin báo câu trả lời bị ngắt để bạn gửi lại câu hỏi; tin này không có nút "Mở Mô hình AI".

## 0.8.6
Tóm tắt: Thu gọn nhóm menu
Nâng dữ liệu: không
- Menu bên trái thu gọn theo nhóm: mỗi lúc mở 01 nhóm, bấm tên nhóm để mở hoặc gập; mở trang nào thì nhóm của trang đó tự mở. "Trò chuyện AI" đứng riêng, luôn hiện.
- Nhóm đang gập vẫn hiện số Chờ duyệt và số Giám sát AI ngay ở tên nhóm, giữ màu như cũ. Nút "Thu gọn menu" và màn hình điện thoại giữ như cũ.

## 0.8.5
Tóm tắt: Đặt dấu kiểu mới: xóa, khóa
Nâng dữ liệu: không
- Chữ trên màn hình đặt dấu kiểu mới: xóa, khóa, hóa, hủy, gồm cả nút Hủy, Két khóa và các mục cũ của Có gì mới. Chỉ đổi cách đặt dấu, không đổi nội dung.
- Tên lịch "Nhắc khóa tỷ giá tháng" và câu báo "Khóa đã bị xóa ở Két khóa" đã lưu trên máy chủ cũng đổi theo; tên lịch bạn đã tự đổi thì giữ nguyên.

## 0.8.4
Tóm tắt: Công cụ AI tự nâng mỗi ngày
Nâng dữ liệu: không
- Cài đặt › Cập nhật có khối "Công cụ AI": bản Claude · Code, ChatGPT · Codex đang dùng, bản mới của hãng và lần nâng gần nhất.
- Mỗi ngày lúc 03:00, phần mềm tự kiểm bản mới của hãng; chỉ nhận bản đã ra từ 24 giờ, kiểm thử đạt mới dùng. Công tắc "Tự nâng mỗi ngày" mặc định bật.
- Kiểm thử chưa đạt thì tự về bản trước và không thử lại bản đó; gói AI đang hết hạn mức thì hoãn, lượt kiểm sau thử lại.
- Nút "Nâng công cụ AI" nâng ngay, không chờ đủ 24 giờ; nút "Về bản trước" ở từng công cụ.
- Mô hình mới cần công cụ bản cao hơn hiện xám "Cần nâng công cụ AI" ở ô chọn mô hình; nâng xong thì tự chọn được.
- Quay về bản trước của IGM360 thì công cụ AI dùng bản trong gói của bản đó và tạm dừng tự nâng.
- Chuông báo khi nâng xong, khi kiểm thử chưa đạt, khi ổ máy chủ không đủ chỗ trống hoặc không kết nối được máy chủ của hãng.

## 0.8.3
Tóm tắt: Công tắc sao lưu Drive, giữ bản sao 30 ngày
Nâng dữ liệu: không
- Cài đặt › Thông số có công tắc "Sao lưu Google Drive", mặc định tắt. Khi tắt, cập nhật không chờ Drive; bản sao chỉ lưu trên máy chủ.
- Khi tắt: thẻ Có bản mới ghi "Sao lưu Google Drive đang tắt", bản có nâng dữ liệu thì thêm dòng "Bản này có nâng dữ liệu."; bước 3 ghi "tắt"; thẻ bản đang dùng ghi "Bản sao Drive: tắt".
- Sửa lỗi tệp sao lưu dồn trên ổ máy chủ: khi Drive tắt hoặc chưa nối, máy chủ chỉ giữ bản sao của 03 ngày gần nhất và 02 lần trước cập nhật gần nhất.
- Bật công tắc mà chưa nối Drive: bản sao vẫn chờ đẩy; nối Drive trong 03 ngày thì bản còn trên máy vẫn lên Drive.
- Bản sao dữ liệu trước khi nâng giữ 30 ngày sau lần nâng gần nhất, rồi tự xóa khi lần nâng mới đã kiểm đạt.
- Bản sao trước khi nâng đã xóa thì nút Quay về bản trước của bản có nâng dữ liệu bị khóa, kèm dòng báo không còn dữ liệu để quay về. Bản không nâng dữ liệu vẫn quay về như cũ.

## 0.8.2
Tóm tắt: Cập nhật nhanh hơn
Nâng dữ liệu: không
- Từ bản sau, lần cập nhật chỉ đổi phần mềm tải khoảng 01–02 MB thay vì hàng trăm MB.
- Bản không nâng dữ liệu: bản sao Drive được đẩy ngay sau khi lên bản mới; bản sao trên máy chủ vẫn chụp trước như cũ.
- Lên bản mới là trang tải lại ngay; kiểm sau cập nhật chạy nền, kết quả hiện ở lịch sử cập nhật.

## 0.8.1
Tóm tắt: Tiến độ cập nhật theo 08 bước
- Thẻ Đang cập nhật hiện % và 08 bước, đã chạy bao lâu, còn khoảng bao lâu.
- Bước 5–7 ghi rõ "ước tính", tính theo các lần cập nhật trước.
- Lỗi trước khi gửi lệnh cập nhật: thẻ ghi dừng ở bước nào, bản đang dùng và dữ liệu giữ nguyên, có nút Thử lại.
- Cập nhật xong, thẻ hiện kết quả kiểm sau cập nhật rồi trang tự tải lại sau 03 giây.
- Sửa lỗi thẻ Đang cập nhật quay mãi dù đã lên bản mới; nay trang tự tải lại khi bản mới chạy.
- Chờ tải gói cài tối đa 30 phút (trước 10 phút), mạng chậm vẫn cập nhật được.

## 0.8.0
Tóm tắt: Nền dữ liệu bản 4
- Dữ liệu nâng lên bản 4 trong 01 lần: dựng sẵn chỗ lưu cho trò chuyện AI (ghim, lưu trữ, mục Đã xóa, Project, chia sẻ), gia hạn gói AI, đã đọc thông báo theo người. Các tính năng này bật dần ở các bản sau.
- Chuẩn bị tìm tin nhắn không dấu: phần mềm chỉ lưu các từ để tìm, không chép thêm nội dung tin nhắn.
- Bản sao ngay trước khi cập nhật được ghi riêng, không lẫn với sao lưu hằng ngày; chuông sao lưu chỉ báo theo lần sao lưu hằng ngày.
- Kiểm sau cập nhật kiểm thêm: số dòng dữ liệu không bị hụt sau khi nâng, chỉ mục tìm tin nhắn đủ.
- Quay về 0.7.9 sau khi lên 0.8.0 thì dữ liệu trả về lúc trước khi cập nhật; việc nhập sau lúc đó không giữ được.

## 0.7.9
Tóm tắt: 05 lớp an toàn khi cập nhật, tên gói Claude
- Trước khi cập nhật, phần mềm kiểm ổ trống; ổ không đủ thì khóa nút Cập nhật và ghi rõ còn bao nhiêu, cần bao nhiêu.
- Trước khi gửi lệnh cập nhật, phần mềm chụp bản sao 07 tệp dữ liệu, đẩy lên Drive (chờ tối đa 10 phút) rồi mới cập nhật.
- Bản mới nâng dữ liệu không thành thì dữ liệu trả về như trước và phần mềm chạy chế độ an toàn, chỉ mở Cài đặt › Cập nhật.
- Có nút Quay về bản trước: chạy lại bản liền trước để sẵn trong gói cài, không cần mạng.
- Sau khi lên bản mới, phần mềm tự kiểm 06 điểm và ghi kết quả ở lịch sử cập nhật; có điểm chưa đạt thì báo ở chuông.
- Quay về bản trước chưa được thì lịch sử cập nhật và chuông ghi rõ lý do; phần mềm chạy lại bản mới, vào được giao diện.
- Thẻ Claude hiện lại tên, gói khi dùng mã dài hạn; nút Lấy tên, gói lấy lại tên, gói khi cần; dòng Kiểm mã cho biết lần gọi thử đạt hay chưa.
- Chặn 02 tài khoản trùng nhau ở mọi ô, kể cả Tài khoản 1. Đăng nhập nhầm tài khoản của ô khác thì mã dài hạn giữ nguyên, phần mềm không ghi tên, gói sai và hiện nút Lấy tên, gói để làm lại.
- Dán mã dài hạn chép từ PowerShell không còn bị từ chối vì xuống dòng, dấu cách; dán nhầm ô mã xác nhận cũng nhận đúng; dán khóa API hoặc chuỗi khác thì báo rõ không phải mã dài hạn.
- Dán mã mới khi mã cũ còn hạn: gọi thử lỗi thì giữ mã cũ; gọi thử gặp hết hạn mức của gói thì vẫn lưu mã mới và báo rõ.
- Câu chữ trên màn hình, chuông và Trò chuyện AI xưng "bạn"; chữ không còn ngắt dòng giữa một cụm từ.
- Nhật ký thao tác ghi đúng trạng thái đăng nhập kiểu cũ sau khi đăng xuất.

## 0.7.8
Tóm tắt: Mã dài hạn 365 ngày cho gói Claude
- Gói Claude kết nối bằng mã dài hạn dùng 365 ngày, không còn hết phiên giữa chừng như kiểu đăng nhập cũ.
- Thẻ Claude ở mục Mô hình AI: chưa kết nối có nút Kết nối Claude và Dán mã; đã có mã thì có Lấy mã mới, Dán mã; tài khoản đăng nhập kiểu cũ có nút Chuyển sang mã dài hạn.
- Thẻ hiện 04 ký tự cuối của mã, ngày hết hạn, số ngày còn lại; 14 ngày cuối đổi màu cảnh báo. Mã hết hạn thì thẻ ghi rõ và phần mềm dùng tài khoản khác rồi tới nguồn kế tiếp.
- Chuông nhắc mỗi ngày từ 07 ngày trước khi mã hết hạn; lấy mã mới hoặc gỡ tài khoản thì tin nhắc tự đóng.
- Gỡ tài khoản xóa luôn mã dài hạn khỏi Két khóa. Mã cất đã mã hóa, không hiện lại trên màn, không ghi vào nhật ký.
- Rê chuột nút chọn mô hình ghi tên ngắn như dòng chữ vàng (ví dụ "Opus"); trên điện thoại, hộp hỏi lại nằm giữa màn.
- Sửa 01 bài kiểm tự động hỏng khi sang ngày mới.

## 0.7.7
Tóm tắt: Tự cập nhật hạn mức, mô hình việc nền
- Mục Mô hình AI tự cập nhật số hạn mức mỗi phút, không cần mở lại màn hay bấm Gọi thử.
- Qua giờ đặt lại, hạn mức hiện 0% ngay.
- Gói ChatGPT: phần mềm tự đọc số hạn mức mỗi 10 phút, không tốn lượt hỏi AI.
- Mô hình hoặc tài khoản bị hãng báo hết hạn mức thì phần mềm tạm không gọi tới giờ đặt lại; hãng không báo giờ thì nghỉ 01 giờ. Các mô hình khác vẫn dùng.
- Bảng mô hình mặc định có thêm dòng "Việc nền chung": việc chạy nền chưa đặt riêng thì dùng mô hình của dòng này.
- Trên điện thoại, ô báo rộng hết màn và nằm trên thanh dưới.
- Trò chuyện AI qua Claude được tra web và dùng nhiều bước trong 01 câu trả lời, không còn bị cắt ở bước đầu; vẫn không chạy lệnh máy, không ghi, sửa tệp. Dòng chữ vàng ghi rõ loại lỗi.

## 0.7.6
Tóm tắt: Chọn theo mô hình, tự xoay tài khoản
- Sửa lỗi bản 0.7.5: bấm chọn mô hình ở khung trò chuyện không đổi được khi chưa đặt mô hình mặc định.
- Chọn mô hình ở khung trò chuyện: dùng ngay cho cuộc đang mở và làm mặc định cho các cuộc trò chuyện mới.
- Bảng chọn mô hình gộp theo hãng và công cụ (Claude · Code, ChatGPT · Codex…), không chia theo tài khoản.
- Có nhiều tài khoản cùng loại: phần mềm dùng tài khoản đang chạy, hết hạn mức mới sang tài khoản dự phòng, dùng hết tài khoản cùng loại rồi mới sang loại khác.
- Mô hình đã chọn hết hạn mức: phần mềm thử các tài khoản cùng loại còn lại, hết thì dùng mô hình mặc định; cả gói hết hạn mức thì tự chuyển sang hãng khác theo thứ tự nguồn (ví dụ Claude hết thì sang ChatGPT) và ghi rõ dưới câu trả lời.
- Dòng dưới câu trả lời ghi hãng, công cụ và tên mô hình ngắn, không ghi tài khoản; rê chuột thấy bản cụ thể và tài khoản thực chạy.
- Thêm tài khoản thứ 02 cho cùng 01 gói: phần mềm nhắc hãng có thể khóa tài khoản khi dùng nhiều tài khoản.

## 0.7.5
Tóm tắt: Chọn mô hình AI ngay dưới khung trò chuyện
- Nút chọn mô hình dưới khung trò chuyện: tìm theo tên, xem theo từng nguồn đã kết nối; chọn khác mặc định thì chỉ áp cho cuộc trò chuyện đó.
- Tên mô hình ghi ngắn: Haiku, Sonnet, Opus; rê chuột thấy bản cụ thể.
- Mô hình đã chọn đang hết hạn mức thì phần mềm tự dùng mô hình mặc định và ghi 01 dòng dưới câu trả lời.
- Mục Mô hình AI: nút "Đổi" chọn mô hình mặc định cho từng loại việc.
- Máy khác hoặc trình duyệt khác chưa nhớ mô hình đã chọn của cuộc trò chuyện (bản sau lưu trên máy chủ).

## 0.7.4
Tóm tắt: Giữ tên tài khoản Claude sau mỗi lần cập nhật
- Tên tài khoản và tên gói Claude được lưu trong ổ lưu của máy chủ, không mất khi bấm "Cập nhật ngay".
- Tên nguồn AI ghi theo hãng và công cụ: "Claude · Code", "ChatGPT · Codex" ở thẻ, hộp Thêm nguồn AI, cột Nguồn, câu báo kết nối, gỡ; thẻ khóa đổi tên "Khóa API", từng khóa ghi "Claude · API", "OpenAI · API"…
- Phần mềm tự dò bản mới mỗi 05 phút; có bản mới thì báo ở chuông, không phải bấm "Kiểm tra lại".
- Sau lần cập nhật này: anh gỡ rồi đăng nhập lại tài khoản Claude 1 một lần để thẻ ghi đúng tên và tên gói; làm tương tự với tài khoản ChatGPT 1 nếu thẻ ghi sai gói.

## 0.7.3
Tóm tắt: Thẻ gói AI ghi tên và tên gói
- Ô tài khoản gói Claude, gói ChatGPT ghi tên tài khoản và tên gói theo hãng (ví dụ "Tên · Ultra") thay cho "Tài khoản 1". Phần mềm đọc mỗi lần mở màn, không lưu lại.
- Hãng chưa trả tên thì vẫn ghi "Tài khoản 1" như trước.
- Thẻ gói ChatGPT và hộp Thêm nguồn AI dùng logo gốc của OpenAI.

## 0.7.2
Tóm tắt: Chuông báo tin mới, tự cập nhật
- Chuông ở thanh trên báo thêm: gói AI hết phiên đăng nhập hoặc dùng gần hết hạn mức tuần, khóa kết nối sắp hết hạn hoặc đã hết hạn, sao lưu không xong, ổ cứng máy chủ đầy, có bản phần mềm mới.
- Mỗi dòng ghi rõ việc gì, có số; bấm vào thì mở đúng màn cần xử lý. Số trên chuông tự cập nhật mỗi phút.
- Nút "Đọc hết" đưa số về 0; việc chưa xử lý xong vẫn nằm ở nhóm "Đã xem, còn mở" để không bị sót.
- Ngưỡng báo hạn mức tuần của gói AI đặt ở Cài đặt › Thông số, mặc định 80%.

## 0.7.1
Tóm tắt: Sửa lỗi trùng tài khoản gói AI
- Đăng nhập lại đúng tài khoản gói AI đã kết nối thì phần mềm báo "Tài khoản Claude này đã kết nối ở Tài khoản 1", không thêm ô mới.
- Mỗi tài khoản gói Claude, gói ChatGPT có nút Gỡ tài khoản, hỏi lại 01 lần trước khi gỡ; lịch sử dùng AI vẫn giữ.
- Ô tài khoản thứ 02 chỉ hiện sau khi đăng nhập xong; nút thêm đổi thành "Thêm tài khoản Claude khác".

## 0.7.0
Tóm tắt: Nền dữ liệu mới, tên gọi chuẩn, sửa lỗi nhỏ
- Dữ liệu chuyển sang cấu trúc mới: sổ người chung, mã cố định cho danh mục, sẵn chỗ cho phân quyền tài khoản và thêm nguồn AI. Dữ liệu đang có được giữ nguyên, tự chuyển khi cập nhật.
- Tên màn và nhãn đổi theo từ điển thuật ngữ: Chờ duyệt, Mô hình AI, Phí theo lượt, Phí cố định tháng, Hạn mức chi tháng.
- Gói AI (phí cố định tháng) luôn được dùng trước Khóa API (phí theo lượt); số ưu tiên hiện đúng thứ tự dùng.
- Cập nhật xong, trình duyệt tự tải giao diện mới, không cần xóa dữ liệu trang; nút Kiểm tra lại báo rõ khi có lỗi.
- Chữ không còn bị tách cụm khi xuống dòng ở màn Mô hình AI, Trò chuyện AI; đầu khung trò chuyện ghi gói và mô hình đang dùng.

## 0.6.0
Tóm tắt: Giao diện mới, tiền AI ra đồng Việt
- Màn Đăng nhập, menu, Cài đặt, Model và Trò chuyện AI dựng lại đúng bản vẽ đã duyệt.
- Thẻ Khóa API tính tiền theo tháng, kèm số tiền quy ra đồng Việt để tham khảo; chưa có tỷ giá thì ghi rõ "chưa có tỷ giá".
- Bảng lịch sử cập nhật có dòng tóm tắt ngắn cho mỗi bản; chữ không bị ngắt giữa cụm từ khi xuống dòng.
- Mỗi lần sửa mã đều được kiểm tự động trên máy chủ Linux trước khi đóng bản; các thư viện phần mềm dùng đã ghim đúng bản đã kiểm.

## 0.5.0
Tóm tắt: Đăng nhập gói AI, gọi AI qua 03 nguồn
- Đăng nhập gói Claude, gói ChatGPT ngay trên phần mềm, thêm được tài khoản thứ 02.
- Phần mềm gọi được AI qua gói Claude, gói ChatGPT, khóa API; ghi lại mỗi lần dùng AI và mức đã dùng của gói.
- Có sẵn phần trò chuyện với trợ lý AI (màn hình có ở bản sau).
- Ngưỡng tiền để AI tự áp dụng chuyển sang giai đoạn 2; giai đoạn 1 mọi đề xuất chờ anh bấm.

## 0.4.0
Tóm tắt: Sao lưu mã hóa, Két khóa, sẵn Google Drive
- Bản sao lưu hằng ngày được mã hóa, chờ đẩy lên Google Drive khi anh kết nối Drive.
- Két khóa cất được khóa kết nối, báo trước khi khóa sắp hết hạn.
- Có sẵn phần kết nối Google Drive (màn kết nối có ở bản sau).

## 0.3.0
Tóm tắt: Đăng nhập 02 lớp, menu, Cài đặt
- Có màn Đăng nhập, bật đăng nhập 02 lớp.
- Có menu, ngăn Thông số, ngăn Tài khoản và 02 lớp, ngăn Cập nhật ở Cài đặt.
- Dữ liệu tự nâng lên bản mới khi cập nhật, có chụp bản sao trước khi nâng.
- Báo khi máy chủ dùng tệp hoán đổi quá 100 MB.

## 0.2.0
Tóm tắt: Dữ liệu 104 bảng, sao lưu, đo máy
- Tạo 07 file dữ liệu, sao lưu hằng ngày trên máy chủ, đo máy mỗi giờ.

## 0.1.0
Tóm tắt: Bản đầu tiên của GĐ 1
- Bản đầu tiên: phần mềm chạy trên máy chủ, kiểm được qua HTTPS.
