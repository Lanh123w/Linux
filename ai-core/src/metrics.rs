use serde_json::{json, Value};
use std::{fs, io};
pub fn snapshot() -> io::Result<Value> {
    let mem = fs::read_to_string("/proc/meminfo")?;
    let field = |key: &str| {
        mem.lines()
            .find_map(|l| l.strip_prefix(key))?
            .split_whitespace()
            .next()?
            .parse::<u64>()
            .ok()
    };
    let mut gpu = vec![];
    for dev in fs::read_dir("/sys/class/drm")
        .into_iter()
        .flatten()
        .flatten()
    {
        let name = dev.file_name().to_string_lossy().into_owned();
        if name
            .strip_prefix("card")
            .and_then(|s| s.parse::<u32>().ok())
            .is_none()
        {
            continue;
        }
        let read = |key: &str| {
            fs::read_to_string(dev.path().join("device").join(key))
                .ok()
                .map(|s| s.trim().to_owned())
        };
        gpu.push(json!({"card":name,"vendor":read("vendor"),"device":read("device"),"vram_bytes":read("mem_info_vram_total"),"busy_percent":read("gpu_busy_percent")}));
    }
    let mut procs = vec![];
    for p in fs::read_dir("/proc")?.flatten() {
        let Ok(pid) = p.file_name().to_string_lossy().parse::<u32>() else {
            continue;
        };
        let Ok(data) = fs::read_to_string(p.path().join("status")) else {
            continue;
        };
        if let Some(kb) = data
            .lines()
            .find_map(|l| l.strip_prefix("VmRSS:"))
            .and_then(|s| s.split_whitespace().next()?.parse::<u64>().ok())
        {
            procs.push((
                kb,
                pid,
                data.lines()
                    .next()
                    .unwrap_or("")
                    .trim_start_matches("Name:")
                    .trim()
                    .to_owned(),
            ));
        }
    }
    procs.sort_unstable_by(|a, b| b.0.cmp(&a.0));
    procs.truncate(5);
    Ok(
        json!({"total_kib":field("MemTotal:"),"available_kib":field("MemAvailable:"),"swap_free_kib":field("SwapFree:"),"gpu":gpu,"top_rss_kib_pid_name":procs}),
    )
}
