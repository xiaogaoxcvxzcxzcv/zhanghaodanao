//! FastAPI child process management.
//!
//! The desktop shell owns the local Python API process in normal use. In
//! development, if the API is already running on port 18082, the shell reuses it.

use std::{
    path::{Path, PathBuf},
    sync::{Mutex, OnceLock},
    time::Duration,
};
use tokio::process::{Child, Command};

static FASTAPI_PROCESS: OnceLock<Mutex<Option<Child>>> = OnceLock::new();

fn process_slot() -> &'static Mutex<Option<Child>> {
    FASTAPI_PROCESS.get_or_init(|| Mutex::new(None))
}

fn find_project_root_from(start: &Path) -> Option<PathBuf> {
    let mut cursor = if start.is_file() {
        start.parent()?.to_path_buf()
    } else {
        start.to_path_buf()
    };

    loop {
        if cursor.join("backend").join("main.py").exists() {
            return Some(cursor);
        }

        if !cursor.pop() {
            return None;
        }
    }
}

fn resolve_project_root() -> Result<PathBuf, String> {
    if let Ok(explicit_root) = std::env::var("ZHANGHAODANAO_PROJECT_ROOT") {
        let root = PathBuf::from(explicit_root);
        if root.join("backend").join("main.py").exists() {
            return Ok(root);
        }
    }

    let cwd = std::env::current_dir().map_err(|e| format!("读取当前目录失败: {e}"))?;
    if let Some(root) = find_project_root_from(&cwd) {
        return Ok(root);
    }

    let exe = std::env::current_exe().map_err(|e| format!("读取程序路径失败: {e}"))?;
    if let Some(root) = find_project_root_from(&exe) {
        return Ok(root);
    }

    Err(format!(
        "找不到后端入口 backend/main.py。cwd: {}, exe: {}",
        cwd.display(),
        exe.display()
    ))
}

fn python_command() -> &'static str {
    if cfg!(windows) {
        "python"
    } else {
        "python3"
    }
}

async fn fastapi_health_ok() -> bool {
    match reqwest::get("http://127.0.0.1:18082/api/v1/health").await {
        Ok(response) => response.status().is_success(),
        Err(_) => false,
    }
}

pub async fn start_fastapi() -> Result<(), String> {
    {
        let slot = process_slot().lock().map_err(|e| e.to_string())?;
        if slot.is_some() {
            log::info!("FastAPI already running, skipping start");
            return Ok(());
        }
    }

    if fastapi_health_ok().await {
        log::info!("FastAPI health check passed, reusing existing backend on 18082");
        return Ok(());
    }

    let project_root = resolve_project_root()?;
    let script = project_root.join("backend").join("main.py");

    if !script.exists() {
        return Err(format!("FastAPI 入口不存在: {}", script.display()));
    }

    log::info!(
        "Starting FastAPI: {} {} (cwd: {})",
        python_command(),
        script.display(),
        project_root.display()
    );

    let mut cmd = Command::new(python_command());
    cmd.arg(&script)
        .current_dir(&project_root)
        .env("PYTHONIOENCODING", "utf-8")
        .env("PYTHONUTF8", "1");

    #[cfg(target_os = "windows")]
    {
        cmd.creation_flags(0x08000000); // CREATE_NO_WINDOW
    }

    let child = cmd
        .spawn()
        .map_err(|e| format!("启动 FastAPI 失败: {e}"))?;

    let pid = child.id();
    log::info!("FastAPI process started with PID: {:?}", pid);

    {
        let mut slot = process_slot().lock().map_err(|e| e.to_string())?;
        *slot = Some(child);
    }

    for _ in 0..20 {
        tokio::time::sleep(Duration::from_millis(500)).await;

        if fastapi_health_ok().await {
            log::info!("FastAPI health check passed after startup");
            return Ok(());
        }

        let mut slot = process_slot().lock().map_err(|e| e.to_string())?;
        if let Some(ref mut child) = *slot {
            match child.try_wait() {
                Ok(Some(status)) => {
                    log::error!("FastAPI process exited prematurely: {}", status);
                    *slot = None;
                    return Err(format!("FastAPI 启动后立即退出: {}", status));
                }
                Ok(None) => {}
                Err(e) => {
                    log::warn!("Cannot check FastAPI process status: {}", e);
                }
            }
        }
    }

    Err("FastAPI 启动超时，健康检查没有通过".to_string())
}

pub async fn stop_fastapi() -> Result<(), String> {
    let child_result = {
        let mut slot = process_slot().lock().map_err(|e| e.to_string())?;
        slot.take()
    };

    let mut child = match child_result {
        Some(c) => c,
        None => {
            log::info!("No FastAPI process to stop");
            return Ok(());
        }
    };

    let pid = child.id();
    log::info!("Stopping FastAPI process (PID: {:?})...", pid);

    #[cfg(target_os = "windows")]
    {
        if let Some(pid_val) = pid {
            let kill_result = std::process::Command::new("taskkill")
                .args(["/F", "/T", "/PID", &pid_val.to_string()])
                .output();

            match kill_result {
                Ok(output) => {
                    if output.status.success() {
                        log::info!("FastAPI process tree killed via taskkill");
                        return Ok(());
                    } else {
                        log::warn!(
                            "taskkill failed: {}",
                            String::from_utf8_lossy(&output.stderr)
                        );
                    }
                }
                Err(e) => {
                    log::warn!("taskkill command failed: {}", e);
                }
            }
        }
    }

    child
        .kill()
        .await
        .map_err(|e| format!("停止 FastAPI 失败: {e}"))?;

    log::info!("FastAPI process stopped");
    Ok(())
}
