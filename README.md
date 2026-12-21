# NOVA OS 2 • Cyberpunk
[**NOVA AI Control Center** • Cài Core, model offline và xem giới hạn](ai-core/README.md)

NOVA dùng phiên Cinnamon X11 và Muffin của Mint 22.3. Chỉ màn hình chính NOVA hiện thanh trên, widget, Dock và Quick Settings. Màn phụ hiển thị hình nền động và mở menu vòng cung khi rê chuột sát mép trái. Màu neon, giao diện kính, tốc độ và thứ tự dock được lưu chung. Các cửa sổ ứng dụng tiếp tục hoạt động theo bố cục màn hình mở rộng của Linux.

![Giao diện NOVA OS](preview.png)

## Cài tự động trên Linux Mint 22.3 Cinnamon X11

Sau khi clone và mở Terminal trong thư mục Linux, chạy một lệnh bằng tài khoản desktop bình thường.

```bash
bash install.sh
```

Nếu chưa clone, có thể dùng một dòng sau khi đã cài Git.

```bash
git clone https://github.com/Lanh123w/Linux.git && cd Linux && bash install.sh
```

- Nhập mật khẩu sudo trong Terminal khi được hỏi. Cần Internet nếu thiếu gói. Đợi thông báo hoàn tất trước khi tắt máy.
- Bộ cài kiểm tra thư viện, cài desktop, thiết lập phiên NOVA, phím tắt, nút Cinnamon, nền đăng nhập và hoạt ảnh Plymouth. Mặc định cho tài khoản mới là Sakura, tốc độ 180% và hiệu ứng nền động. Dock dùng các ứng dụng đã có trên máy. Bộ cài giữ tệp tùy chỉnh cũ nếu có.
- Khởi động lại khi thuận tiện để xem logo. Máy vẫn yêu cầu đăng nhập bình thường. Chọn Cinnamon trên màn hình đăng nhập nếu muốn quay lại.
- Riêng Chrome cần bạn nạp tiện ích một lần. Vào `chrome://extensions`, bật Developer mode và chọn Load unpacked. Chọn `~/.local/share/nova-chrome` (Ctrl+H để hiện thư mục ẩn). Nếu đã nạp tiện ích từ thư mục khác trước đó, giữ thư mục đó và không nạp thêm bản trùng.
- Dùng `bash install.sh --check` để kiểm tra trước khi cài. Trên máy đã cài, cập nhật bằng `git pull --ff-only && bash install.sh`.
- Bộ cài không phân vùng ổ, cài driver, thay đổi swap, thay đổi UEFI hoặc tải ứng dụng bên thứ ba như Chrome và VS Code.

### Hoạt ảnh lúc khởi động

![Vòng sáng và nét vẽ logo NOVA](boot-preview.webp)

Bản xem trước mô phỏng 90 khung hình. Plymouth điều khiển tốc độ và thời lượng thực tế. Máy khởi động nhanh có thể chỉ hiện một phần. Cần chế độ khởi động đồ họa với tùy chọn `splash`.

## Chọn màn hình chính và cài Cốc Cốc

Bấm logo NOVA → Cá nhân hóa → Màn hình chính NOVA. Chọn màn laptop, màn rời hoặc theo Linux Mint rồi lưu. Cũng có thể bấm chuột phải trên nền màn phụ rồi chọn **Cá nhân hóa**. NOVA tự nạp lại giao diện và lưu tên cổng màn hình trong `~/.config/nova-os/settings.json`. Khi thiếu màn đã chọn, NOVA dùng màn chính của Mint. Khi cắm lại đúng cổng, NOVA ưu tiên màn đã chọn trước đó.

Cài tùy chọn [Cốc Cốc cho Linux](https://coccoc.com/download/linux) trên Mint amd64 bằng `bash install-coccoc.sh`. Trình duyệt xuất hiện trong menu ứng dụng với tên Coc Coc Browser.

## Trên máy đã cài

- Từ Cinnamon, bấm biểu tượng **N** trên panel, hoặc mở **NOVA OS ↔ Cinnamon** ở Desktop hay menu.
- Từ NOVA, bấm **⇄ Về Cinnamon** dưới ô nhạc trong **Quick Settings** trên màn chính để chuyển cả hai. Khi đăng nhập, chọn **NOVA OS** hoặc **Cinnamon**.
- Khi Cinnamon báo thay đổi màn hình, NOVA tự tạo lại giao diện theo bố cục mới.
- Khôi phục từ Terminal nếu có sự cố bằng `/usr/local/share/nova/start.sh --restore`. Tệp phục hồi nằm tại ~/.local/state/nova-os/restore.json. Nhật ký là nova.log trong cùng thư mục. Không xóa các tệp này khi chạy.
- Lối tắt của bộ cài tự động dùng bản tại /usr/local/share/nova. Giữ thư mục Git để cập nhật hoặc khôi phục giao diện về sau.

## Tính năng phiên NOVA 2

- Mặt đường ướt trượt theo tốc độ bánh xe, vạch phản quang gần camera lướt nhanh hơn. Lớp nhà phía xa di chuyển ở 7,3% tốc độ mặt đường. Dãy nhà ven sông và ánh phản chiếu trôi cùng nhịp bánh xe, ở tốc độ 23% so với mặt đường để tạo chiều sâu. Cánh đào rơi và xoay theo gió. Xe trên nền thành phố có vành quay, ánh sáng trượt trên thân xe, tia nước và phản chiếu. Hiệu ứng dùng chung tùy chọn ánh sáng theo giờ trong Cá nhân hóa. Khi dùng pin, NOVA giảm tần suất vẽ và bỏ phần phản chiếu bánh xe động. Khi khóa màn hình, chạy game hoặc có cửa sổ phóng to che màn chính, bộ hẹn giờ ngừng yêu cầu vẽ xe.
- Sau 45 giây màn chính bị cửa sổ phóng to hoặc toàn màn hình che, hoặc khi khóa máy đủ lâu, NOVA dọn bộ nhớ đệm biểu tượng và yêu cầu Linux chuyển các trang ảnh nền và dãy nhà chưa dùng sang swap. Mỗi lần nghỉ chỉ thực hiện một lần, cách nhau ít nhất 10 phút và chỉ yêu cầu swap khi còn trống hơn 64 MiB. Linux quyết định lượng thực chuyển. NOVA giữ nguyên swappiness của hệ thống.
- Một tiến trình GTK quản lý các màn hình, mỗi màn có trạng thái giao diện riêng và dùng chung dữ liệu ảnh nền. NOVA vẽ xe trực tiếp bằng Cairo, không nạp video hoặc lưu chuỗi khung hình.

- Hình nền không có logo N nổi. Logo trên thanh trên cùng vẫn mở Cá nhân hóa. Khi chạy pin, NOVA giảm tần suất vẽ cảnh xa. Trong Cá nhân hóa, bỏ chọn hình nền động để tạm dừng chuyển động.
- VI/EN hoặc Super+Space đổi giữa UniKey và bàn phím Mỹ trong NOVA. Phiên mới mặc định tiếng Việt. Nếu IBus mất bộ gõ, NOVA áp dụng lại lựa chọn ở lần kiểm tra tiếp theo. Tùy chọn này ưu tiên hai bộ gõ trên trong phiên NOVA. Cinnamon giữ cơ chế chuyển bàn phím riêng.
- Chuột trái trên Wi-Fi hoặc Bluetooth quét và hiển thị danh sách ngay trong bảng. Cuộn hoặc dùng mũi tên để chuyển trang. Chuột phải bật/tắt. Wi-Fi bảo mật dùng hộp mật khẩu của NOVA, gửi qua stdin đến NetworkManager. Bluetooth dùng trình xác nhận ghép đôi của hệ thống. Chọn Cài đặt nâng cao cho Wi-Fi doanh nghiệp, mạng ẩn hoặc thiết bị cần tùy chọn khác.
- Kính mờ dùng nền thành phố đã làm mờ hoặc ảnh chụp vùng phía sau lúc mở bảng trên ứng dụng phóng to. Ảnh thu nhỏ nằm trong RAM. Dock xem trước cửa sổ X11 nếu có hình, dùng biểu tượng khi cửa sổ đã thu nhỏ. Hiệu ứng thu nhỏ dùng vị trí đích trên Dock và hoạt ảnh truyền thống của Cinnamon. Khối lập phương dùng ảnh cửa sổ có sẵn và biểu tượng dự phòng.
- Gaming Mode phát hiện cửa sổ có mã Steam, Lutris hoặc Heroic và một số game Linux. Trong Cá nhân hóa có thể thêm tên tiến trình từ /proc/PID/comm, cách nhau bằng dấu phẩy. Thông báo Cinnamon tạm ẩn cho đến khi đóng game cuối cùng. Bật G MAX tự động và bảng thông số riêng nếu cần. FPS ước tính từ cập nhật XDamage trên X11, có thể khác FPS do game báo và không hiện trong một số chế độ toàn màn hình.
- Màn hình nhập mật khẩu Slick Greeter dùng ảnh tĩnh thành phố với hoa đào và vùng tối bên trái. Màn hình khóa dùng Cinnamon, đồng hồ hai màu, ảnh nền chuyển dần qua bảy khung vẽ N và cổng sáng sau mở khóa. Âm nhạc và pin phụ thuộc MPRIS và thiết bị do Cinnamon nhận. NOVA giữ nguyên cơ chế xác thực, thời gian khóa và tùy chọn khóa máy của hệ thống.
- Mục tiêu hỗ trợ là Linux Mint 22.3 Cinnamon X11. Plymouth căn giữa ảnh trong suốt 496 × 304. Độ phân giải, trình điều khiển đồ họa, chế độ splash và tốc độ khởi động ảnh hưởng đến hiển thị.

## Điều khiển

| Vị trí | Thao tác |
|---|---|
| Mép trái | Rê vào, cuộn chọn ứng dụng, gõ để lọc, Enter để mở và Esc để đóng. Tab hoặc biểu tượng trên cung trong để đổi nhóm. |
| Launcher | Chuột phải ghim hoặc bỏ ghim ứng dụng đang sáng. Kéo biểu tượng xuống vị trí mong muốn trên Dock để ghim hoặc sắp xếp. |
| Dock | Ghim tối đa 11 ứng dụng. Khi thu nhỏ ứng dụng chưa ghim, Dock thêm biểu tượng tạm cho từng cửa sổ. Bấm biểu tượng để khôi phục cửa sổ trên workspace cũ. Với ứng dụng đã ghim, ưu tiên cửa sổ vừa thu nhỏ. Khi cửa sổ che desktop, rê sát mép dưới để gọi dock. |
| Quick Settings | Ghim bên phải nền. Khi dùng ứng dụng, bấm cụm trạng thái để mở bảng nổi. Bấm lại để đóng. Bấm chuông để xem thông báo. |
| Quạt tản nhiệt | Êm, Cân bằng, Hiệu năng dùng power-profiles-daemon. Trên Dell G15 đã thử, các chế độ tương ứng quiet, balanced và performance. Êm đồng thời bật tiết kiệm pin. Firmware điều chỉnh RPM theo nhiệt độ. |
| G MAX | Trên Dell G15 hỗ trợ Game Shift qua alienware-wmi, nút đỏ báo Hiệu năng đang bật. Bấm để chuyển giữa Hiệu năng và mức Êm hoặc Cân bằng gần nhất. Khi chưa có lịch sử, tắt G MAX trở về Cân bằng. Dùng quyền sẵn có của power-profiles-daemon, không cài quy tắc sudo. |
| Kính sáng / Kính tối | Đổi bảng màu NOVA trên cả hai màn hình. Tùy chọn được lưu sau khi thoát. |
| NOVA hoặc bánh răng | Bốn bảng màu, tốc độ bung launcher và ánh sáng theo giờ kèm sao băng. Lưu chung cả hai màn hình. |
| Im lặng | Bật/tắt hiển thị thông báo Cinnamon. Lịch sử tối đa 50 mục trên mỗi màn hình trong RAM, đọc qua D-Bus Notify. Đánh dấu và xóa riêng từng màn hình. |
| Tệp | Trình duyệt thư mục, lưới/danh sách, lọc tên trong thư mục hiện tại, xem trước ảnh và thumbnail video đã có. Mở Nemo để quản lý tệp đầy đủ. |
| Tìm nhanh | Tìm ứng dụng, gõ “mở Chrome”, “tệp”, “quạt”, “xem RAM”, “GPU”. Đây là công cụ tìm kiếm cục bộ theo từ khóa. |
| Cửa sổ | Giữ Super (phím Windows) và nhấn Tab để chuyển cửa sổ, thêm Shift để quay lại, thả Super để chọn. Alt+Tab dùng chung hiệu ứng Coverflow. Cuộn trên thanh trên, bấm số hoặc kéo ngang bằng chuột phải trên nền để đổi workspace. |
| Ngày giờ và Khóa | Mở GNOME Calendar hoặc khóa bằng trình khóa bảo mật của Cinnamon. |

Máy bay có hộp xác nhận trước khi tắt Wi-Fi và Bluetooth. Thanh Laptop dùng Cinnamon. NOVA thử DDC/CI trên màn rời đầu tiên. Nhãn “mềm” chỉ chế độ giảm sáng qua XRandR, tối thiểu 25%, có thể ảnh hưởng hiệu chỉnh màu. Nhạc cần trình phát MPRIS. Thời tiết lấy từ wttr.in cho TP.HCM mỗi 30 phút.

## GPU và swap

Sau khi cài driver, lưu công việc và tự khởi động lại. Trong Terminal có thể kiểm tra bằng

    nvidia-smi --query-gpu=name,utilization.gpu,temperature.gpu --format=csv
    swapon --show
    free -h

NOVA lọc chính xác dòng RTX 3050 trong kết quả nvidia-smi. Nếu thiếu thông tin, dùng gpu_busy_percent của thiết bị NVIDIA khi có. Không dùng tải Intel làm tải RTX. “Ngủ” là trạng thái suspend, dấu — là thiếu số liệu. Việc lấy mẫu nvidia-smi có thể đánh thức GPU. Cảm biến nhiệt CPU và tốc độ quạt phụ thuộc phần cứng.

Bộ cài giao diện không thay đổi swap hoặc driver trên máy khác.

## Khôi phục và gỡ cài đặt

Về Cinnamon trước. Nếu muốn gỡ, chạy từng bước sau từ thư mục dự án.

```bash
bash install-visuals.sh --restore
/usr/bin/python3 shortcuts.py --remove
/usr/bin/python3 panel-button.py --remove
sudo bash install-login.sh --remove
```

Chọn Cinnamon ở lần đăng nhập kế tiếp. Các lối tắt Desktop và menu tạo bởi NOVA có tên `nova-os-switch.desktop`. Có thể xóa thủ công sau khi gỡ.

## Kiểm tra

Chạy từ Cinnamon khi NOVA đã thoát. Bài thử phát thông báo thử và mô phỏng các lệnh thay đổi phần cứng. Chỉ số màn hình bắt đầu từ 0. Cần có Chrome, notify-send và dịch vụ âm thanh, độ sáng tương thích.

    /usr/bin/python3 -B check-v2.py
    NOVA_MONITOR=0 /usr/bin/python3 -B check.py
    NOVA_MONITOR=1 /usr/bin/python3 -B check.py
    bash start.sh --preview

Ảnh preview.png là hình dựng với launcher mở. Không phải ảnh chụp cả hai màn hình.

Ô nhạc lấy ảnh bìa từ mpris:artUrl của trình phát đang hoạt động, hỗ trợ tệp cục bộ và HTTPS. Ảnh được căn giữa, bo góc và chỉ lưu tạm trong RAM. Khi trình phát không cung cấp ảnh, NOVA dùng biểu tượng nhạc.

Thanh tiến trình nằm dưới cụm điều khiển nhạc. Nhấn vào thanh hoặc kéo và thả để tua. Khi kéo, đồng hồ bên trái xem trước thời điểm chọn. Video dài hơn một giờ dùng định dạng giờ:phút:giây. Nếu nguồn không báo thời lượng hoặc không hỗ trợ tua qua MPRIS, không có nút kéo.

## Sóng nhạc, mở tab và ghi hình

Sóng 32 cột phản ánh mức âm thanh khi có trình phát MPRIS đang phát. NOVA đọc qua parec từ luồng Chrome khi chỉ có một luồng Chrome phù hợp, nếu không sẽ dùng đầu ra mặc định. Không dùng micro, không lưu âm thanh. Yêu cầu pulseaudio-utils và đầu ra có nguồn monitor.

### Mở tab nhạc Chrome và Cốc Cốc

Khi đã cài Cốc Cốc, bộ cài NOVA ghim trình duyệt cạnh Chrome nếu Dock còn chỗ và tạo lối tắt cá nhân để nạp tiện ích khi mở từ Dock. Nếu trình duyệt chạy sẵn trước khi cài, thoát hẳn rồi mở lại từ Dock. Lần đầu cần tự xem điều khoản của trình duyệt. NOVA chuyển yêu cầu đến đúng tiến trình trình duyệt đang cung cấp ảnh bìa qua MPRIS. Nếu hồ sơ chưa nạp tiện ích, làm theo bước dưới đây trong trình duyệt tương ứng.

Vào chrome://extensions trong hồ sơ đang phát nhạc. Bật Developer mode (Chế độ dành cho nhà phát triển), chọn Load unpacked (Tải tiện ích đã giải nén), chọn thư mục ~/.local/share/nova-chrome. Giữ thư mục đó sau khi nạp. Bấm ảnh bìa trong Quick Settings. Tiện ích ưu tiên tab phát âm thanh khớp tiêu đề; nếu không phân biệt được nhiều tab, có thể không chọn được. Không hỗ trợ cửa sổ ẩn danh.

Nếu chỉ cài tiện ích riêng, chạy `/usr/bin/python3 register-chrome.py` trong thư mục dự án rồi nạp thư mục nova-chrome. Quyền tabs và nativeMessaging phục vụ nhận diện tiêu đề, trạng thái âm thanh và chuyển cửa sổ cục bộ. Để ngừng sử dụng, gỡ NOVA • Mở tab nhạc trên trang tiện ích.

### Phím tắt

- Super + Shift + S chọn vùng, lưu ảnh PNG trong thư mục Ảnh/NOVA. Nếu trùng phím mở bảng âm thanh Cinnamon, bộ cài chuyển phím mở bảng âm thanh sang Super + Shift + F12.
- Super + Shift + R bắt đầu quay màn hình có con trỏ. Bấm lại để kết thúc và ghi WebM trong thư mục Video/NOVA. Chỉ ghi hình, không ghi âm. Đèn REC hiện trên thanh trên khi quay.
- Print chụp toàn màn hình, Alt + Print chụp cửa sổ theo cấu hình Cinnamon hiện có.
- Super là phím logo Windows. Hai tổ hợp Super mới hoạt động cả trong Cinnamon. Để cài lại, chạy `/usr/bin/python3 shortcuts.py`. Gỡ bằng `/usr/bin/python3 shortcuts.py --remove`.
- Yêu cầu gnome-screenshot, GStreamer, ximagesrc, vp8enc, webmmux và python3-gi. Dừng quay trước khi đăng xuất.

## Nguồn và khởi động

Trong Quick Settings, dưới trình phát nhạc có Ngủ, Khởi động lại và Tắt máy. Chọn Hủy để giữ phiên hiện tại. Các thao tác dùng dịch vụ logind của Linux. Nút Về Cinnamon vẫn ở cuối bảng. Khi NOVA hoạt động, nền Cinnamon dùng chung hình thành phố để đồng bộ màn hình khóa. Khi thoát, NOVA phục hồi nền trước đó nếu người dùng chưa đổi nền.

Trên Mint 22.3 có Slick Greeter và Plymouth mint-logo, chạy `bash install-visuals.sh` để cài phiên đăng nhập cùng giao diện khởi động. Bản sao cấu hình lưu tại /var/backups/nova-visuals. Trước khi gỡ NOVA, dùng `bash install-visuals.sh --restore` để khôi phục giao diện đăng nhập và khởi động cũ. Không tắt máy trong khi cập nhật initramfs.

![Quick Settings](quick-settings.png)
n![Quick Settings sáng](quick-light.png)

![Logo khởi động](boot-preview.png)

### NOVA Prism

Trên Linux Mint Cinnamon X11, chạy `bash install.sh` bằng tài khoản desktop. Bộ cài dùng Pillow và xcursorgen (gói x11-apps) tạo theme, con trỏ, biểu tượng và ba âm thanh ngay trên máy. Dùng `bash install.sh --check` để dựng thử hoặc `/usr/bin/python3 -B check-design.py` để kiểm tra tài nguyên riêng.

- Mở **Tệp** trên thanh trên cùng để dùng NOVA Files. Chọn thư mục bên trái, xem trước ở bên phải, dùng nút quay lại hoặc bấm chuột phải vào tệp để mở và sao chép đường dẫn. Nemo vẫn là trình quản lý tệp mặc định.
- Chuột phải desktop hoặc mục trong NOVA Files mở menu làm mờ một vùng nhỏ tại thời điểm mở. Nemo và ứng dụng GTK 3 dùng menu màu kính. Thanh tiêu đề và icon phụ thuộc khả năng hỗ trợ theme của ứng dụng. Ứng dụng tự vẽ, sandbox hoặc libadwaita có thể giữ giao diện riêng.
- Bộ icon NOVA-Prism kế thừa Mint-Y, con trỏ NOVA-Neon kế thừa Bibata và Adwaita. Âm đăng nhập áp dụng khi chọn phiên NOVA. Thông báo dùng âm của Cinnamon. Nút tắt máy và khởi động lại trong NOVA phát âm kết thúc sau xác nhận. Các tùy chọn tắt âm của Cinnamon được giữ nguyên.
- Nút **Về Cinnamon** phục hồi theme, con trỏ, icon và đường dẫn âm thanh trước đó nếu người dùng chưa đổi chúng trong phiên.

### NOVA Motion

Trên Cinnamon X11, `bash install.sh` cài tiện ích `nova-motion@nova`. Phiên NOVA kích hoạt tiện ích và khôi phục cấu hình khi chuyển về Cinnamon. Tiện ích không cần dịch vụ riêng.

- Cửa sổ thường mở bằng zoom và tăng độ rõ. Hiệu ứng mờ 85 ms được bỏ qua với cửa sổ toàn màn hình hoặc lớn hơn 4,2 triệu điểm ảnh.
- Thu nhỏ theo đường cong đến icon Dock. Khi kéo thanh tiêu đề, cửa sổ dịch nhẹ theo quán tính và trở về đúng vị trí thả. Kéo sát cạnh hoặc góc rồi thả trong khung gợi ý của Cinnamon để chia màn hình. Một số ứng dụng có kích thước tối thiểu quá lớn để chia đôi.
- Chuyển workspace bằng bộ chọn trên desktop hoặc phím tắt Cinnamon. Khối lập phương dùng tối đa hai ảnh cửa sổ trên mỗi mặt và giới hạn số điểm ảnh đọc. Màn phụ và chế độ pin dùng biểu tượng thay ảnh cửa sổ. Nếu bật tùy chọn chỉ chuyển workspace trên màn chính, màn phụ giữ nguyên.
- Gaming Mode tạm dừng hiệu ứng và khôi phục thiết lập khi thoát game. Khi không có thao tác, tiện ích không chạy vòng vẽ hay hẹn giờ riêng.

### Hình nền động trên laptop và màn rời

Nhấp chuột phải vào vùng trống trên desktop → **Đổi hình nền động…** rồi bấm vào ảnh để áp dụng cho cả hai màn hình. Dấu ✓ chỉ cảnh hiện tại. Chọn **Đóng** để giữ nguyên. Có bốn cảnh gồm Thành phố neon, Hồ cực quang, Chiều hoa anh đào và Vành đai vũ trụ. Lựa chọn được lưu tại `~/.config/nova-os/settings.json` và tự nạp khi vào NOVA. Màn đăng nhập và màn khóa giữ hình nền riêng.

Bấm logo NOVA → Cá nhân hóa → **Hình nền động và ánh sáng theo giờ**. Khi cài mới, tùy chọn này mặc định bật. NOVA giữ lựa chọn đã lưu khi nâng cấp.

Hai màn hình dùng chung ảnh nền, lớp thành phố và bộ hẹn giờ. Bầu trời, quầng sáng hành tinh, đèn trên cầu, cánh hoa, bánh xe và mặt đường chuyển động theo các nhịp riêng. Màn phụ chỉ hiện nền và menu mép trái. Khi chạy pin, NOVA ưu tiên vùng bánh xe, giảm tần suất đọc GPU và vẽ cảnh xa. Màn bị cửa sổ toàn màn hình hoặc phóng to che sẽ tạm dừng vẽ nền. Khi khóa máy hoặc chơi game, cả hai màn dừng hiệu ứng nền.

Chạy `bash install.sh --check` để so sánh các tệp đã đóng gói với mã nguồn và thử chuyển động ở cả hai chế độ nguồn. Chạy `bash install.sh` để cài.

Ba cảnh Hồ cực quang, Chiều hoa anh đào và Vành đai vũ trụ dùng ảnh JPEG 3840×2160 trong `wallpapers/`, nâng từ ảnh nguồn 1672×941 bằng Lanczos. Hiệu ứng thời gian thực gồm ánh cực quang, tuyết, gợn sáng trên hồ, cánh hoa, đèn lồng, sao băng và bụi vành đai. NOVA chỉ giữ nền đang chọn, giải mã theo chiều rộng màn hình lớn nhất (tối đa 3840 px) và dùng chung giữa các màn hình. Thành phố neon giữ nguyên ảnh và hoạt cảnh xe ban đầu.

### Chuyển cửa sổ bằng Super + Tab

NOVA Motion dùng trực tiếp bản xem trước của Cinnamon. Cửa sổ đang chọn có viền xanh, tên ứng dụng, số thứ tự và thanh vị trí trượt. Các cửa sổ bên cạnh nghiêng và tối dần theo khoảng cách. Khi đóng bộ chuyển, các lớp trang trí cũng đóng. Chuyển về Cinnamon sẽ gỡ tùy biến của NOVA khỏi bộ chuyển. Đã kiểm tra với Cinnamon 6.6.4 trên X11.

### Theo dõi sạc pin

Thanh trên hiện trạng thái theo thông tin nguồn và pin do Linux báo. Tia sét xanh và vệt sáng chạy liên tục khi pin đang nạp. Công suất W là số đo tại pin, lấy từ cảm biến công suất hoặc từ điện áp nhân dòng điện. Nếu máy thiếu cảm biến thì NOVA chỉ hiện trạng thái. “Cắm điện · Không sạc” cho biết nguồn đã kết nối nhưng pin đang tạm ngừng nạp. “Cắm điện · Pin giảm” cho biết pin đang xả dù có nguồn ngoài. Khi rút sạc, NOVA báo dùng pin và đổi sang cảnh báo đỏ từ 20% trở xuống.

NOVA dùng lần kiểm tra nguồn mỗi giây và bộ hẹn giờ thanh trên có sẵn. Khi chơi game, hiệu ứng chạy dừng lại, biểu tượng pin bên phải vẫn cho biết trạng thái.

Bấm biểu tượng pin, phần trăm pin hoặc ô trạng thái giữa thanh trên để mở **Pin và nguồn**. NOVA hiện ước tính thời gian đến khi đầy hoặc thời gian còn dùng được. Nếu pin không báo thời gian trực tiếp, NOVA lấy lượng còn thiếu hoặc còn lại chia cho tốc độ sạc hoặc xả trung bình của tối đa 20 mẫu gần nhất. Khi đổi trạng thái, NOVA bỏ mẫu cũ. Thời gian có thể thay đổi khi máy tăng tải hoặc sạc chậm dần gần đầy.

Độ chai ước tính bằng 100% trừ tỷ lệ dung lượng sạc đầy hiện tại trên dung lượng thiết kế. Bảng cũng hiển thị sức khỏe pin và số chu kỳ nếu phần cứng cung cấp. Dấu gạch ngang cho biết không có số liệu. Không cần cài thêm dịch vụ.
