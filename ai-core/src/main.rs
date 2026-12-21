mod metrics;
use serde::Deserialize;
use serde_json::{json, Value};
use sqlx::{
    sqlite::{SqliteConnectOptions, SqlitePoolOptions},
    SqlitePool,
};
use std::{
    env, fs,
    os::unix::fs::{MetadataExt, PermissionsExt},
    path::PathBuf,
    sync::Arc,
    time::Duration,
};
use tokio::{
    io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader},
    net::{UnixListener, UnixStream},
    sync::{Notify, Semaphore},
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Request {
    Status {},
    Monitor { samples: u8 },
    Task { id: i64 },
    Audit {},
    Stop {},
    Resume {},
}
struct Core {
    db: SqlitePool,
    wake: Notify,
}
impl Core {
    async fn handle(&self, raw: &str) -> Result<Value> {
        let db = &self.db;
        let Ok(op) = serde_json::from_str::<Request>(raw) else {
            sqlx::query("INSERT INTO audit(event) VALUES('denied')")
                .execute(db)
                .await?;
            return Ok(json!({"error":"denied"}));
        };
        Ok(match op {
            Request::Status {} => {
                json!({"version":1,"halted":sqlx::query_scalar::<_,bool>("SELECT halted FROM policy").fetch_one(db).await?,"tool":"monitor","permission":"diagnostics.read","risk":"read-only","targets":["/proc","/sys/class/drm"]})
            }
            Request::Monitor { samples } => {
                let id=sqlx::query_scalar::<_,i64>("INSERT INTO tasks(samples,state) SELECT ?,'queued' FROM policy WHERE halted=0 AND ? BETWEEN 1 AND 60 AND (SELECT count(*) FROM tasks WHERE state IN ('queued','running'))<8 RETURNING id").bind(samples).bind(samples).fetch_optional(db).await?;
                if let Some(id) = id {
                    self.wake.notify_one();
                    json!({"id":id})
                } else {
                    sqlx::query("INSERT INTO audit(event) VALUES('rejected')")
                        .execute(db)
                        .await?;
                    json!({"error":"halted, queue full or invalid samples"})
                }
            }
            Request::Task { id } => match sqlx::query_as::<_, (String, i64, i64, Option<String>)>(
                "SELECT state,done,samples,result FROM tasks WHERE id=?",
            )
            .bind(id)
            .fetch_optional(db)
            .await?
            {
                Some((state, done, samples, result)) => {
                    json!({"id":id,"state":state,"done":done,"samples":samples,"latest":result.and_then(|r|serde_json::from_str::<Value>(&r).ok())})
                }
                None => json!({"error":"unknown task"}),
            },
            Request::Audit {} => {
                json!({"events":sqlx::query_as::<_,(i64,i64,Option<i64>,String)>("SELECT seq,ts,task,event FROM audit ORDER BY seq DESC LIMIT 50").fetch_all(db).await?})
            }
            Request::Stop {} | Request::Resume {} => {
                let stop = matches!(op, Request::Stop {});
                let mut tx = db.begin().await?;
                sqlx::query("UPDATE policy SET halted=?")
                    .bind(stop)
                    .execute(&mut *tx)
                    .await?;
                if stop {
                    sqlx::query(
                        "UPDATE tasks SET state='cancelled' WHERE state IN ('queued','running')",
                    )
                    .execute(&mut *tx)
                    .await?;
                }
                tx.commit().await?;
                json!({"halted":stop})
            }
        })
    }
    async fn worker(&self) -> Result<()> {
        loop {
            let Some(id)=sqlx::query_scalar::<_,i64>("UPDATE tasks SET state='running' WHERE id=(SELECT id FROM tasks WHERE state IN ('queued','running') ORDER BY id LIMIT 1) AND (SELECT halted FROM policy)=0 RETURNING id").fetch_optional(&self.db).await? else{self.wake.notified().await;continue};
            let result = tokio::task::spawn_blocking(metrics::snapshot)
                .await?
                .ok()
                .map(|v| v.to_string());
            let state=sqlx::query_scalar::<_,String>("UPDATE tasks SET result=?1,done=done+1,state=CASE WHEN ?1 IS NULL THEN 'failed' WHEN done+1>=samples THEN 'complete' ELSE 'running' END WHERE id=?2 AND state='running' RETURNING state").bind(result).bind(id).fetch_optional(&self.db).await?;
            if state.as_deref() == Some("running") {
                tokio::time::sleep(Duration::from_secs(1)).await;
            }
        }
    }
}
fn private(path: PathBuf) -> Result<PathBuf> {
    fs::create_dir_all(&path)?;
    let m = fs::symlink_metadata(&path)?;
    if !m.is_dir() || m.uid() != unsafe { libc::geteuid() } {
        return Err("unsafe directory".into());
    }
    fs::set_permissions(&path, fs::Permissions::from_mode(0o700))?;
    Ok(path)
}
async fn serve(stream: UnixStream, core: Arc<Core>) -> Result<()> {
    if stream.peer_cred()?.uid() != unsafe { libc::geteuid() } {
        return Ok(());
    }
    let (r, mut w) = stream.into_split();
    let mut line = String::new();
    BufReader::new(r.take(4097)).read_line(&mut line).await?;
    if line.len() > 4096 || !line.ends_with('\n') {
        return Ok(());
    }
    let response = core.handle(&line).await?;
    w.write_all(format!("{response}\n").as_bytes()).await?;
    Ok(())
}
#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    if unsafe { libc::geteuid() } == 0 {
        return Err("refusing root".into());
    }
    unsafe {
        libc::umask(0o077);
    }
    let socket =
        private(PathBuf::from(env::var("XDG_RUNTIME_DIR")?).join("nova-ai"))?.join("core.sock");
    let arg = env::args().nth(1).ok_or("serve or JSON request required")?;
    if arg != "serve" {
        let mut stream = UnixStream::connect(socket).await?;
        stream.write_all(format!("{arg}\n").as_bytes()).await?;
        let mut response = String::new();
        stream.read_to_string(&mut response).await?;
        if response.is_empty() {
            return Err("empty reply".into());
        }
        print!("{response}");
        return Ok(());
    }
    let base = env::var_os("XDG_STATE_HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env::var_os("HOME").unwrap()).join(".local/state"));
    let dir = private(base.join("nova-ai"))?;
    let _lock = fs::File::create(dir.join("lock"))?;
    _lock.try_lock()?;
    let db = SqlitePoolOptions::new()
        .max_connections(1)
        .connect_with(
            SqliteConnectOptions::new()
                .filename(dir.join("core.db"))
                .create_if_missing(true),
        )
        .await?;
    sqlx::raw_sql(include_str!("../schema.sql"))
        .execute(&db)
        .await?;
    if socket.exists() {
        fs::remove_file(&socket)?
    }
    let listener = UnixListener::bind(socket)?;
    let core = Arc::new(Core {
        db,
        wake: Notify::new(),
    });
    let slots = Arc::new(Semaphore::new(16));
    let server = async {
        loop {
            let permit = slots.clone().acquire_owned().await?;
            let (s, _) = listener.accept().await?;
            let c = core.clone();
            tokio::spawn(async move {
                let _permit = permit;
                let _ = tokio::time::timeout(Duration::from_secs(5), serve(s, c)).await;
            });
        }
    };
    tokio::select! {r=server=>r,r=core.worker()=>r}
}
