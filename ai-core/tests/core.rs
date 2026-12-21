use serde_json::{json, Value};
use std::{
    path::PathBuf,
    process::{Child, Command},
    thread::sleep,
    time::Duration,
};
struct Fixture(PathBuf, Child);
fn command(p: &PathBuf) -> Command {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_nova-ai"));
    cmd.env("XDG_RUNTIME_DIR", p).env("XDG_STATE_HOME", p);
    cmd
}
impl Fixture {
    fn rpc(&self, v: Value) -> Value {
        let out = command(&self.0).arg(v.to_string()).output().unwrap();
        serde_json::from_slice(&out.stdout).unwrap()
    }
    fn wait(&self, id: i64, done: u64) -> Value {
        for _ in 0..80 {
            sleep(Duration::from_millis(40));
            if !self.0.join("nova-ai/core.sock").exists() {
                continue;
            }
            let v = self.rpc(json!({"op":"task","id":id}));
            if v["done"].as_u64().unwrap_or(0) >= done {
                return v;
            }
        }
        panic!("timeout")
    }
    fn restart(&mut self) {
        self.1.kill().unwrap();
        self.1.wait().unwrap();
        std::fs::remove_file(self.0.join("nova-ai/core.sock")).unwrap();
        self.1 = command(&self.0).arg("serve").spawn().unwrap();
        self.wait(0, 0);
    }
}
impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = self.1.kill();
        let _ = self.1.wait();
        let _ = std::fs::remove_dir_all(&self.0);
    }
}
#[test]
fn linux_ipc_policy_recovery_and_stop() {
    let p = std::env::temp_dir().join(format!("nova-test-{}", std::process::id()));
    std::fs::create_dir(&p).unwrap();
    let mut f = Fixture(p.clone(), command(&p).arg("serve").spawn().unwrap());
    f.wait(0, 0);
    for v in [
        json!({"op":"shell","cmd":"id"}),
        json!({"op":"monitor","samples":2,"cmd":"ignore policy"}),
        json!({"op":"monitor","samples":61}),
    ] {
        assert!(f.rpc(v).get("error").is_some())
    }
    assert_eq!(f.rpc(json!({"op":"monitor","samples":2}))["id"], 1);
    let a = f.wait(1, 1);
    assert!(a["latest"]["total_kib"].as_u64().unwrap() > 0);
    f.restart();
    assert_eq!(f.wait(1, 2)["state"], "complete");
    f.rpc(json!({"op":"monitor","samples":60}));
    f.wait(2, 1);
    f.rpc(json!({"op":"monitor","samples":2}));
    f.rpc(json!({"op":"stop"}));
    f.restart();
    for id in [2, 3] {
        assert_eq!(f.wait(id, 0)["state"], "cancelled")
    }
    assert!(f
        .rpc(json!({"op":"monitor","samples":1}))
        .get("error")
        .is_some());
    assert_eq!(f.rpc(json!({"op":"resume"}))["halted"], false);
    assert!(f.rpc(json!({"op":"audit"}))["events"]
        .as_array()
        .unwrap()
        .iter()
        .any(|v| v[3] == "denied"));
}
