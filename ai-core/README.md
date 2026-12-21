# NOVA AI Core • Core + Control Center

## Hiện trạng tại 1cddfb0
NOVA là desktop GTK/Python chạy trên Cinnamon X11. nova.py có assistant() tìm nhanh theo từ khóa. system_info.py lấy số liệu phần cứng trong tiến trình giao diện. session.py và start.sh quản lý phiên. connections.py và input_mode.py chứa thao tác đặc thù desktop. Chưa có gateway, hàng đợi AI hay broker cho model. Không import nova.py vào daemon vì nó tạo cửa sổ và phụ thuộc X11.

## Kế hoạch tích hợp
1. Core độc lập, IPC theo người dùng, lưu tác vụ và nhật ký, chẩn đoán chỉ đọc.
2. Phase 2–4 thêm adapter cloud/local, Secret Service, Model Center và router. Chỉ chọn model sau khi đo phần cứng, xác minh khả năng và quyền gửi dữ liệu.
3. Phase 5–7 thêm planner, System Bridge tái sử dụng các module Python qua adapter desktop, broker riêng với Polkit và xác nhận theo hành động. Tách X11 và Wayland phía adapter.
4. Phase 8–10 triển khai tự động hóa có giới hạn, phối hợp model và bộ nhớ theo quyền.
5. Phase 11–13 tích hợp Control Center vào Tìm nhanh, kiểm thử Mint, đo tài nguyên và đóng gói. Không thay trình đăng nhập.

## Chạy và kiểm thử
Linux, Rust 1.90, GCC, user session có XDG_RUNTIME_DIR. Không chạy bằng sudo.
```sh
cd ai-core
cargo test --locked -j 2
cargo run --locked -- serve
```
Từ terminal khác trong cùng thư mục chạy
```sh
target/debug/nova-ai '{"op":"status"}'
target/debug/nova-ai '{"op":"monitor","samples":3}'
target/debug/nova-ai '{"op":"task","id":1}'
target/debug/nova-ai '{"op":"audit"}'
target/debug/nova-ai '{"op":"stop"}'
target/debug/nova-ai '{"op":"resume"}'
```
Thay 1 bằng id nhận được. Ctrl+C dừng daemon. Nếu muốn cài riêng cho tài khoản, chạy ./install-user.sh rồi systemctl --user daemon-reload và systemctl --user enable --now nova-ai.service. Dùng ~/.local/bin/nova-ai thay cho target/debug/nova-ai.

## API v1 và giới hạn
CLI → Unix socket $XDG_RUNTIME_DIR/nova-ai/core.sock → kiểm tra UID và schema Serde → hàng đợi SQLx → một worker chỉ đọc. Một dòng JSON UTF-8 tối đa 4096 byte gồm LF mỗi kết nối. Phản hồi một dòng JSON hoặc đóng kết nối nếu sai framing. Chỉ nhận sáu dạng trên. Daemon Rust không có shell, quyền root, tải model hay gửi dữ liệu ra ngoài. Mọi tiến trình cùng UID có thể truy cập, chưa có cách ly từng ứng dụng. Không chuyển dữ liệu model vào socket.

status trả phiên bản, công cụ, quyền và trạng thái khóa. monitor nhận số nguyên 1–60, tối đa 8 tác vụ chưa xong. task trả state, done, samples và latest. Mỗi giây đọc RAM, swap, top 5 RSS theo KiB, PID, tên tiến trình và GPU DRM. null là thiếu số liệu, RSS có thể đếm trùng trang chia sẻ. audit trả tối đa 50 sự kiện mới nhất [seq, giây Unix, id hoặc null, sự kiện]. Lỗi nghiệp vụ có trường error. stop hủy hàng chờ và khóa nhận việc. Một lần đọc đang diễn ra có thể kết thúc nhưng kết quả bị bỏ. resume chỉ mở khóa.

## Lưu trữ và phục hồi
schema.sql định nghĩa policy, tasks và audit. SQLite tại $XDG_STATE_HOME/nova-ai/core.db (mặc định ~/.local/state/nova-ai), lưu mẫu cuối từng tác vụ và sự kiện chuyển trạng thái, chưa tự xoá. Dữ liệu cục bộ không mã hóa. Khi chạy lại, tác vụ đang chạy được xếp lại từ số mẫu đã lưu. Nếu DB lỗi, dừng dịch vụ, sao lưu và đổi tên cả thư mục trạng thái trước khi chạy lại. DB mới không giữ khóa dừng cũ.

Gỡ bằng systemctl --user disable --now nova-ai.service, xóa ~/.local/bin/nova-ai và file nova-ai.service trong thư mục systemd/user của XDG_CONFIG_HOME (mặc định ~/.config), rồi systemctl --user daemon-reload. Giữ dữ liệu cho đến khi chủ tài khoản quyết định xóa.

## Control Center trên Mint

Chạy trong ai-core bằng tài khoản thường với Rust 1.90, gcc/g++, cmake, curl, python3-gi, GTK3, libsecret, bubblewrap, prlimit và systemd user. Không dùng sudo. Cài Core và menu ứng dụng bằng `./install-user.sh`. Lệnh này bật và khởi động lại dịch vụ người dùng. Cài thêm backend offline bằng `./install-offline.sh` (biên dịch llama.cpp b5046 và tải Qwen2.5-0.5B-Instruct Q4_K_M, kiểm SHA256). Model và runtime không nằm trong Git. Không cần thay phiên desktop. Mở **NOVA AI Control Center** qua Tìm nhanh.

- Gửi dùng model đã chọn. Offline gọi llama-cli CPU 3 luồng, 2048 context, tối đa 256 token sinh, không giữ model sau lượt. Model nhỏ có thể trả lời sai. Không dùng cho quyết định nhạy cảm.
- Model Center cho nhập tên profile riêng, URL API và khóa trong Linux Secret Service. Kết nối gọi GET /models. Có thể nhập model ID nếu không có discovery. OpenAI-compatible dùng chat/completions, Claude dùng messages. Preset chỉ là điểm kết nối. Khóa gắn theo URL, tránh thêm khóa vào URL. Khi đổi URL, xóa khóa cũ trong Passwords and Keys. Không sao chép khóa vào ghi chú.
- Manual dùng một profile. Local First và Cloud First ưu tiên nhóm theo endpoint. Auto ưu tiên cloud trên 600 ký tự. Khi lỗi thử lần lượt profile khác. So sánh hỏi hai profile tuần tự. Cần xác nhận văn bản trước mỗi lần gửi ra ngoài loopback. Server loopback vẫn có thể tự chuyển tiếp. Chỉ dùng server đáng tin cậy.
- Tác vụ thử “Kiểm tra RAM và GPU”. Agent nhận dạng từ khóa trước, nếu không khớp sẽ hỏi model đề xuất danh sách JSON, kiểm tra tên công cụ rồi xin xác nhận. Không thực thi shell do model trả về.
- Observe chỉ đọc. Assist xem đề xuất. Controlled Auto có thể yêu cầu chuyển sang tiết kiệm pin, cân bằng hoặc hiệu năng cao bằng powerprofilesctl. Phải duyệt trước, kiểm tra lại sau đổi. Không có quyền root. Liệt kê chỉ xem tên tối đa 200 mục trong thư mục đã chọn.
- Python chạy nội dung ô nhập sau khi duyệt. Tạo ứng dụng sinh mã console Python, thử trong bubblewrap cách ly mạng và thư mục cá nhân, giới hạn CPU, RAM và đầu ra. Thử sửa một lần nếu lỗi runtime. Xác nhận lần nữa để lưu nova_app.py, không ghi đè. Kết thúc thành công không chứng minh logic đúng. Không chạy mã lạ ngoài sandbox.
- Ghi nhớ lưu nội dung ô nhập rõ trong center.db. Nhật ký hiển thị hoạt động giao diện và daemon. Không tự đưa ghi chú vào prompt. Dừng khẩn cấp hủy worker cục bộ của cửa sổ và khóa hàng đợi Rust. Không thu hồi yêu cầu HTTP đã gửi, không dừng worker của cửa sổ khác. Chờ HTTP kết thúc trước khi tiếp tục.
- Thử sau cài với `/usr/bin/python3 tests/test_center.py` và `/usr/bin/python3 tests/test_desktop.py`. Test GTK cần display, model và Core đang hoạt động. Test gateway dùng HTTP giả lập cục bộ. Không yêu cầu khóa cloud.
- Gỡ thêm launcher ~/.local/share/applications/nova-ai.desktop và thư mục ~/.local/share/nova-ai sau khi đóng ứng dụng. Xóa khóa trong Secret Service nếu cần. Gỡ daemon như trên.

## Giới hạn theo phase

Phase 2–4 chưa tự đo capability, chi phí, quota hoặc chọn theo VRAM. Phase 5–7 chỉ khôi phục monitor, không lưu kế hoạch dài. Broker Python là lớp kiểm soát tác vụ trong GUI, không phải biên đặc quyền hay broker Polkit. Phase 8 chưa cấp Full Auto/Admin, không cài gói, tự chỉnh dự án hiện có hay quản trị từ xa. Phase 9–10 có so sánh và ghi chú, chưa có hội đồng tự phản biện hoặc truy hồi ngữ nghĩa. Phase 11–13 chưa có nhận dạng giọng nói, streaming token, kéo thả hay Spatial 3D. Chưa thử mọi provider và thiết bị.
