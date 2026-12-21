import json, os, signal, subprocess, time, sqlite3, threading, re, unicodedata
from pathlib import Path

STATE = (
    Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "nova-ai"
)
CLI = Path.home() / ".local/bin/nova-ai"
READ = {
    "resources": ["/usr/bin/free", "-h"],
    "gpu": [
        "/usr/bin/nvidia-smi",
        "--query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu",
        "--format=csv",
    ],
    "disk": ["/usr/bin/df", "-h", "/"],
    "network": ["/usr/bin/nmcli", "general"],
    "bluetooth": ["/usr/bin/bluetoothctl", "show"],
    "audio": ["/usr/bin/pactl", "get-sink-volume", "@DEFAULT_SINK@"],
    "display": ["/usr/bin/xrandr", "--listmonitors"],
    "services": ["/usr/bin/systemctl", "--user", "--failed"],
    "windows": ["/usr/bin/wmctrl", "-l"],
    "power": ["/usr/bin/powerprofilesctl", "get"],
}
POWER = {"eco": "power-saver", "balanced": "balanced", "fast": "performance"}
TOOLS = list(READ) + list(POWER) + ["monitor", "files", "python"]


def rpc(op, **args):
    return json.loads(
        subprocess.check_output([CLI, json.dumps(dict(op=op, **args))], timeout=6)
    )


def plan(text):
    q = unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode()
    rules = [
        ("monitor", "ram|tien trinh|bo nho"),
        ("gpu", "gpu|vram|nhiet"),
        ("disk", "o cung|ssd|dung luong"),
        ("network", "wi-fi|wifi|mang"),
        ("bluetooth", "bluetooth"),
        ("audio", "am luong"),
        ("display", "man hinh"),
        ("services", "dich vu"),
        ("windows", "cua so"),
        ("eco", "tiet kiem pin"),
        ("balanced", "can bang"),
        ("fast", "hieu nang cao"),
        ("power", "pin"),
        ("files", "tep|thu muc"),
    ]
    return [a for a, r in rules if re.search(r, q)]


def parse(text):
    actions = json.loads(text)
    if (
        type(actions) != list
        or not 1 <= len(actions) <= 8
        or any(type(a) != str or a not in TOOLS for a in actions)
    ):
        raise ValueError("Kế hoạch ngoài phạm vi")
    return actions


def db():
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    conn = sqlite3.connect(STATE / "center.db")
    conn.execute(
        "create table if not exists events(ts default current_timestamp,kind text,value text)"
    )
    return conn


def log(kind, value):
    with db() as conn:
        conn.execute("insert into events(kind,value) values(?,?)", (kind, value[:4096]))


def history(kind):
    with db() as conn:
        return "\n".join(
            "   ".join(r)
            for r in conn.execute(
                "select ts,value from events where kind=? order by rowid desc limit 60",
                (kind,),
            )
        )


class Broker:
    def __init__(self):
        self.lock = threading.Lock()
        self.cancel = threading.Event()
        self.proc = None

    def check(self):
        if self.cancel.is_set() or rpc("status")["halted"]:
            raise RuntimeError("Đang dừng")

    def stop(self):
        self.cancel.set()
        with self.lock:
            if self.proc and self.proc.poll() is None:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        rpc("stop")

    def run(self, argv, timeout=10, stdin=None):
        with self.lock:
            self.check()
            p = self.proc = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
                env={
                    **(
                        {"LD_LIBRARY_PATH": str(Path(argv[0]).parent)}
                        if argv[0].endswith("/llama-cli")
                        else {}
                    ),
                    "PATH": "/usr/bin:/bin",
                    "HOME": str(Path.home()),
                    **{
                        k: v
                        for k, v in os.environ.items()
                        if k
                        in (
                            "DISPLAY",
                            "XAUTHORITY",
                            "XDG_RUNTIME_DIR",
                            "DBUS_SESSION_BUS_ADDRESS",
                            "LANG",
                        )
                    },
                },
            )
        try:
            if stdin is None:
                out, err = p.communicate(timeout=timeout)
            else:
                import selectors

                deadline = time.monotonic() + timeout
                p.stdin.write(stdin)
                p.stdin.close()
                with selectors.DefaultSelector() as sel:
                    buffers = {p.stdout: bytearray(), p.stderr: bytearray()}
                    for f in buffers:
                        sel.register(f, selectors.EVENT_READ)
                    while sel.get_map():
                        left = deadline - time.monotonic()
                        if left <= 0:
                            raise subprocess.TimeoutExpired(argv, timeout)
                        for key, _ in sel.select(left):
                            chunk = os.read(key.fd, 4096)
                            if not chunk:
                                sel.unregister(key.fileobj)
                                continue
                            buffers[key.fileobj].extend(chunk)
                            if len(buffers[key.fileobj]) > 32768:
                                raise subprocess.TimeoutExpired(argv, timeout)
                    out, err = buffers.values()
                p.wait(timeout=max(0.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            raise
        finally:
            for pipe in (p.stdin, p.stdout, p.stderr):
                pipe.close()
        if p.returncode:
            raise RuntimeError(err[-500:].decode(errors="replace") or "Đã hủy")
        return out[:32768].decode(errors="replace")

    def execute(self, tool, mode, approve, folder=None, code=""):
        self.check()
        if mode not in ("Observe", "Assist", "Controlled Auto") or tool not in TOOLS:
            raise PermissionError(tool)
        log("audit", tool + " • " + mode)
        try:
            if mode == "Assist":
                return "Đề xuất " + tool
            if tool in POWER or tool == "python":
                if mode == "Observe" or not approve(
                    tool + "\n" + (code if tool == "python" else POWER[tool])
                ):
                    raise PermissionError("Chưa cấp quyền")
            self.check()
            result = self.action(tool, folder, code)
            log("audit", tool + " ✓")
            return result
        except Exception as e:
            log("audit", tool + " • " + type(e).__name__)
            raise

    def save_new(self, folder, code, approve):
        self.check()
        if not folder or not approve(
            "Tạo mới " + str(Path(folder) / "nova_app.py") + "\n" + code
        ):
            return
        self.check()
        log("audit", "create nova_app.py")
        fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        try:
            with os.fdopen(
                os.open(
                    "nova_app.py",
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=fd,
                ),
                "w",
            ) as f:
                f.write(code)
        finally:
            os.close(fd)
        log("audit", "created nova_app.py")
        return True

    def action(self, tool, folder, code):
        if tool in READ:
            return self.run(READ[tool])
        if tool in POWER:
            self.run(["/usr/bin/powerprofilesctl", "set", POWER[tool]])
            if self.run(READ["power"]).strip() != POWER[tool]:
                raise RuntimeError("Chưa áp dụng")
            return POWER[tool]
        if tool == "files":
            if not folder:
                raise ValueError("Chọn thư mục trước")
            import itertools

            return "\n".join(
                p.name for p in itertools.islice(Path(folder).iterdir(), 200)
            )
        if tool == "monitor":
            task = rpc("monitor", samples=1)
            if "error" in task:
                raise RuntimeError(task["error"])
            for _ in range(40):
                self.check()
                v = rpc("task", id=task["id"])
                if v["state"] == "complete":
                    m = v["latest"]
                    total = m["total_kib"]
                    free = m["available_kib"]
                    rows = [
                        f"RAM    {(total - free) / 1048576:.1f} / {total / 1048576:.1f} GiB     •     Khả dụng {free / 1048576:.1f} GiB",
                        "━" * round(30 * (1 - free / total))
                        + "┄" * round(30 * free / total),
                        "",
                        "Tiến trình dùng nhiều RAM nhất     •     RSS",
                    ]
                    rows.extend(
                        f"{name:20}   PID {pid:<8} {rss / 1024:8.1f} MiB"
                        for rss, pid, name in m["top_rss_kib_pid_name"]
                    )
                    return "\n".join(rows)
                if v["state"] in ("failed", "cancelled"):
                    break
                time.sleep(0.25)
            raise RuntimeError("Chưa thu được mẫu")
        if tool == "python":
            if not code or len(code) > 8000:
                raise ValueError("Cần 1–8000 ký tự")
            return self.run(
                [
                    "/usr/bin/prlimit",
                    "--cpu=4",
                    "--as=268435456",
                    "--fsize=0",
                    "--",
                    "/usr/bin/bwrap",
                    "--unshare-all",
                    "--die-with-parent",
                    "--clearenv",
                    "--ro-bind",
                    "/usr",
                    "/usr",
                    "--symlink",
                    "usr/lib",
                    "/lib",
                    "--symlink",
                    "usr/lib64",
                    "/lib64",
                    "--dev",
                    "/dev",
                    "--proc",
                    "/proc",
                    "--remount-ro",
                    "/",
                    "--",
                    "/usr/bin/prlimit",
                    "--nproc=1",
                    "--",
                    "/usr/bin/python3",
                    "-I",
                    "-B",
                    "-",
                ],
                6,
                code.encode(),
            )
        raise PermissionError(tool)
