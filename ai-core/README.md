# NOVA AI Core • Phase 1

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
CLI → Unix socket $XDG_RUNTIME_DIR/nova-ai/core.sock → kiểm tra UID và schema Serde → hàng đợi SQLx → một worker chỉ đọc. Một dòng JSON UTF-8 tối đa 4096 byte gồm LF mỗi kết nối. Phản hồi một dòng JSON hoặc đóng kết nối nếu sai framing. Chỉ nhận sáu dạng trên. Không có shell, quyền root, tải model hay gửi dữ liệu ra ngoài. Mọi tiến trình cùng UID có thể truy cập, chưa có cách ly từng ứng dụng. Không chuyển dữ liệu model vào socket.

status trả phiên bản, công cụ, quyền và trạng thái khóa. monitor nhận số nguyên 1–60, tối đa 8 tác vụ chưa xong. task trả state, done, samples và latest. Mỗi giây đọc RAM, swap, top 5 RSS theo KiB, PID, tên tiến trình và GPU DRM. null là thiếu số liệu, RSS có thể đếm trùng trang chia sẻ. audit trả tối đa 50 sự kiện mới nhất [seq, giây Unix, id hoặc null, sự kiện]. Lỗi nghiệp vụ có trường error. stop hủy hàng chờ và khóa nhận việc. Một lần đọc đang diễn ra có thể kết thúc nhưng kết quả bị bỏ. resume chỉ mở khóa.

## Lưu trữ và phục hồi
schema.sql định nghĩa policy, tasks và audit. SQLite tại $XDG_STATE_HOME/nova-ai/core.db (mặc định ~/.local/state/nova-ai), lưu mẫu cuối từng tác vụ và sự kiện chuyển trạng thái, chưa tự xoá. Dữ liệu cục bộ không mã hóa. Khi chạy lại, tác vụ đang chạy được xếp lại từ số mẫu đã lưu. Nếu DB lỗi, dừng dịch vụ, sao lưu và đổi tên cả thư mục trạng thái trước khi chạy lại. DB mới không giữ khóa dừng cũ.

Gỡ bằng systemctl --user disable --now nova-ai.service, xóa ~/.local/bin/nova-ai và file nova-ai.service trong thư mục systemd/user của XDG_CONFIG_HOME (mặc định ~/.config), rồi systemctl --user daemon-reload. Giữ dữ liệu cho đến khi chủ tài khoản quyết định xóa.
