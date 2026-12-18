# NOVA OS • Cyberpunk

NOVA dùng phiên Cinnamon X11 và Muffin của Mint 22.3. Mỗi màn hình có một desktop, thanh trạng thái, launcher, dock và bảng Quick Settings riêng. Màu neon, giao diện kính, tốc độ và thứ tự dock được lưu chung. Các cửa sổ ứng dụng tiếp tục hoạt động theo bố cục màn hình mở rộng của Linux.

![Giao diện NOVA OS](preview.png)

## Chạy thử trên Linux Mint Cinnamon X11

Sau khi cài các thư viện liệt kê bên dưới, mở Terminal và chạy

    git clone https://github.com/Lanh123w/Linux.git
    cd Linux
    bash start.sh

## Trên máy đã cài

- Từ Cinnamon, bấm biểu tượng **N** trên panel, hoặc mở **NOVA OS ↔ Cinnamon** ở Desktop hay menu.
- Từ NOVA, bấm **⇄ Về Cinnamon** dưới ô nhạc trong **Quick Settings** trên một trong hai màn hình để chuyển cả hai. Khi đăng nhập, chọn **NOVA OS** hoặc **Cinnamon**.
- Nếu thay đổi cấu hình màn hình khi NOVA đang chạy, NOVA quay lại Cinnamon. Bấm N để mở lại theo bố cục mới.
- Khôi phục từ Terminal nếu có sự cố bằng `/usr/local/share/nova/start.sh --restore`. Tệp phục hồi nằm tại ~/.local/state/nova-os/restore.json. Nhật ký là nova.log trong cùng thư mục. Không xóa các tệp này khi chạy.
- Giữ thư mục dự án ở vị trí hiện tại để lối tắt trong Cinnamon hoạt động. Sau khi di chuyển, chạy lại `bash start.sh --install`.

## Điều khiển

| Vị trí | Thao tác |
|---|---|
| Mép trái | Rê vào, cuộn chọn ứng dụng, gõ để lọc, Enter để mở và Esc để đóng. Tab hoặc nút tên nhóm để đổi nhóm. |
| Launcher | Chuột phải ghim hoặc bỏ ghim ứng dụng đang sáng. Kéo mục đang sáng xuống vùng dock cũng đổi trạng thái ghim. |
| Dock | Kéo thả sắp xếp, tối đa 11 ứng dụng. Khi cửa sổ che desktop, rê sát mép dưới để gọi dock. |
| Quick Settings | Ghim bên phải nền. Khi dùng ứng dụng, bấm cụm trạng thái để mở bảng nổi. Bấm lại để đóng. Bấm chuông để xem thông báo. |
| NOVA hoặc bánh răng | Bốn bảng màu, tốc độ bung launcher và ánh sáng theo giờ kèm sao băng. Lưu chung cả hai màn hình. |
| Im lặng | Bật/tắt hiển thị thông báo Cinnamon. Lịch sử tối đa 50 mục trên mỗi màn hình trong RAM, đọc qua D-Bus Notify. Đánh dấu và xóa riêng từng màn hình. |
| Tệp | Trình duyệt thư mục, lưới/danh sách, lọc tên trong thư mục hiện tại, xem trước ảnh và thumbnail video đã có. Mở Nemo để quản lý tệp đầy đủ. |
| Tìm nhanh | Tìm ứng dụng, gõ “mở Chrome”, “tệp”, “quạt”, “xem RAM”, “GPU”. Đây là công cụ tìm kiếm cục bộ theo từ khóa. |
| Cửa sổ | Chọn cửa sổ trong danh sách hoặc giữ Alt+Tab dùng Coverflow. Cuộn trên thanh trên, bấm số hoặc kéo ngang bằng chuột phải trên nền để đổi workspace. |
| Ngày giờ và Khóa | Mở GNOME Calendar hoặc khóa bằng trình khóa bảo mật của Cinnamon. |

Máy bay có hộp xác nhận trước khi tắt Wi-Fi và Bluetooth. Điều chỉnh sáng điều khiển màn hình laptop qua Cinnamon, không điều khiển đèn nền màn hình ngoài. Nhạc cần trình phát MPRIS. Thời tiết lấy từ wttr.in cho TP.HCM mỗi 30 phút. Bản này chưa có nhận lệnh giọng nói, mô hình AI hay giao diện khóa riêng.

## GPU và swap

Sau khi cài driver, lưu công việc và tự khởi động lại. Trong Terminal có thể kiểm tra bằng

    nvidia-smi --query-gpu=name,utilization.gpu,temperature.gpu --format=csv
    swapon --show
    free -h

NOVA lọc chính xác dòng RTX 3050 trong kết quả nvidia-smi. Nếu thiếu thông tin, dùng gpu_busy_percent của thiết bị NVIDIA khi có. Không dùng tải Intel làm tải RTX. “Ngủ” là trạng thái suspend, dấu — là thiếu số liệu. Việc lấy mẫu nvidia-smi có thể đánh thức GPU. Cảm biến nhiệt CPU và tốc độ quạt phụ thuộc phần cứng.

Bộ cài giao diện không thay đổi swap hoặc driver trên máy khác.

## Cài lại khi chuyển thư mục hoặc cập nhật

Mở Terminal trong thư mục dự án. Các thư viện cần có gồm python3-gi, python3-gi-cairo, python3-cairo, python3-xlib, python3-dbus, gir1.2-gtk-3.0, gir1.2-wnck-3.0 và xdg-user-dirs.

    bash start.sh --install
    /usr/bin/python3 panel-button.py
    sudo bash install-login.sh

Phiên đăng nhập dùng /usr/share/xsessions/nova.desktop, /usr/local/bin/nova-login và /usr/local/share/nova. Chỉ phiên NOVA thêm thư mục tự khởi động dành riêng cho giao diện này. Để gỡ mục đăng nhập và nút panel, trở về Cinnamon trước rồi chạy

    /usr/bin/python3 panel-button.py --remove
    sudo bash install-login.sh --remove

## Kiểm tra

Chạy từ Cinnamon khi NOVA đã thoát. Bài thử phát thông báo thử và mô phỏng các lệnh thay đổi phần cứng. Chỉ số màn hình bắt đầu từ 0. Cần có Chrome, notify-send và dịch vụ âm thanh, độ sáng tương thích.

    NOVA_MONITOR=0 /usr/bin/python3 -B check.py
    NOVA_MONITOR=1 /usr/bin/python3 -B check.py
    bash start.sh --preview

Ảnh preview.png là hình dựng với launcher mở. Không phải ảnh chụp cả hai màn hình.

Ô nhạc lấy ảnh bìa từ mpris:artUrl của trình phát đang hoạt động, hỗ trợ tệp cục bộ và HTTPS. Ảnh được căn giữa, bo góc và chỉ lưu tạm trong RAM. Khi trình phát không cung cấp ảnh, NOVA dùng biểu tượng nhạc.

Thanh tiến trình nằm dưới cụm điều khiển nhạc. Nhấn vào thanh hoặc kéo và thả để tua. Khi kéo, đồng hồ bên trái xem trước thời điểm chọn. Video dài hơn một giờ dùng định dạng giờ:phút:giây. Nếu nguồn không báo thời lượng hoặc không hỗ trợ tua qua MPRIS, không có nút kéo.

## Sóng nhạc, mở tab và ghi hình

Sóng 32 cột phản ánh mức âm thanh khi có trình phát MPRIS đang phát. NOVA đọc qua parec từ luồng Chrome khi chỉ có một luồng Chrome phù hợp, nếu không sẽ dùng đầu ra mặc định. Không dùng micro, không lưu âm thanh. Yêu cầu pulseaudio-utils và đầu ra có nguồn monitor.

### Mở tab nhạc Chrome

Vào chrome://extensions trong hồ sơ đang phát nhạc. Bật Developer mode (Chế độ dành cho nhà phát triển), chọn Load unpacked (Tải tiện ích đã giải nén), chọn cả thư mục Downloads/NOVA-Music-Tab. Giữ thư mục đó sau khi nạp. Bấm ảnh bìa trong Quick Settings. Tiện ích ưu tiên tab phát âm thanh khớp tiêu đề; nếu không phân biệt được nhiều tab, có thể không chọn được. Không hỗ trợ cửa sổ ẩn danh.

Trên máy khác, chạy `/usr/bin/python3 register-chrome.py` trong thư mục dự án rồi nạp thư mục nova-chrome. Quyền tabs và nativeMessaging phục vụ nhận diện tiêu đề, trạng thái âm thanh và chuyển cửa sổ cục bộ. Để ngừng sử dụng, gỡ NOVA • Mở tab nhạc trên trang tiện ích.

### Phím tắt

- Super + Shift + S chọn vùng, lưu ảnh PNG trong thư mục Ảnh/NOVA.
- Super + Shift + R bắt đầu quay màn hình có con trỏ. Bấm lại để kết thúc và ghi WebM trong thư mục Video/NOVA. Chỉ ghi hình, không ghi âm. Đèn REC hiện trên thanh trên khi quay.
- Print chụp toàn màn hình, Alt + Print chụp cửa sổ theo cấu hình Cinnamon hiện có.
- Super là phím logo Windows. Hai tổ hợp Super mới hoạt động cả trong Cinnamon. Để cài lại, chạy `/usr/bin/python3 shortcuts.py`. Gỡ bằng `/usr/bin/python3 shortcuts.py --remove`.
- Yêu cầu gnome-screenshot, GStreamer, ximagesrc, vp8enc, webmmux và python3-gi. Dừng quay trước khi đăng xuất.

## Nguồn và khởi động

Trong Quick Settings, dưới trình phát nhạc có Ngủ, Khởi động lại và Tắt máy. Chọn Hủy để giữ phiên hiện tại. Các thao tác dùng dịch vụ logind của Linux. Nút Về Cinnamon vẫn ở cuối bảng. Khi NOVA hoạt động, nền Cinnamon dùng chung hình thành phố để đồng bộ màn hình khóa. Khi thoát, NOVA phục hồi nền trước đó nếu người dùng chưa đổi nền.

Trên Mint 22.3 có Slick Greeter và Plymouth mint-logo, chạy `bash install-visuals.sh` để cài phiên đăng nhập cùng giao diện khởi động. Bản sao cấu hình lưu tại /var/backups/nova-visuals. Trước khi gỡ NOVA, dùng `bash install-visuals.sh --restore` để khôi phục giao diện đăng nhập và khởi động cũ. Không tắt máy trong khi cập nhật initramfs.

![Quick Settings](quick-settings.png)

![Logo khởi động](boot-preview.png)
