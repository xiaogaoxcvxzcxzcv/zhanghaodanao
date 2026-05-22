use serde::{Deserialize, Serialize};
use std::sync::Mutex;
/// updater.rs - 灰度更新模块
///
/// 使用 tauri-plugin-updater 实现应用自动更新
/// 灰度策略由服务端 /api/check-update 控制
/// - 服务端返回 204 = 无更新/不在灰度范围
/// - 服务端返回 200 + JSON = 有更新
use tauri::{AppHandle, Manager};
use tauri_plugin_updater::UpdaterExt;

/// 待安装的更新
pub struct PendingUpdate(pub Mutex<Option<tauri_plugin_updater::Update>>);

/// 更新元数据（返回给前端）
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UpdateMetadata {
    pub version: String,
    pub current_version: String,
    pub notes: Option<String>,
    pub pub_date: Option<String>,
}

#[allow(dead_code)]
/// 下载事件（通过 Channel 推送给前端）
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "event", content = "data")]
pub enum DownloadEvent {
    Started { content_length: Option<u64> },
    Progress { chunk_length: u64 },
    Finished,
}

/// 检查更新
/// 返回 None 表示无更新，Some 表示有更新
#[tauri::command]
pub async fn check_update(app: AppHandle) -> Result<Option<UpdateMetadata>, String> {
    log::info!("开始检查更新...");

    let update = app
        .updater()
        .map_err(|e| format!("更新器初始化失败: {}", e))?
        .check()
        .await
        .map_err(|e| format!("检查更新失败: {}", e))?;

    match update {
        Some(update) => {
            let metadata = UpdateMetadata {
                version: update.version.clone(),
                current_version: update.current_version.clone(),
                notes: update.body.clone(),
                pub_date: update.date.map(|d| d.to_string()),
            };
            log::info!(
                "发现新版本: {} (当前: {})",
                metadata.version,
                metadata.current_version
            );

            // 缓存待安装的更新
            let pending = app.state::<PendingUpdate>();
            let mut p = pending.0.lock().map_err(|e| e.to_string())?;
            *p = Some(update);

            Ok(Some(metadata))
        }
        None => {
            log::info!("当前已是最新版本");
            Ok(None)
        }
    }
}

/// 安装更新
/// 下载并安装已检查到的更新，然后重启应用
#[tauri::command]
pub async fn install_update(app: AppHandle) -> Result<(), String> {
    let pending = app.state::<PendingUpdate>();
    let update = {
        let mut p = pending.0.lock().map_err(|e| e.to_string())?;
        p.take()
    };

    let update = update.ok_or("没有待安装的更新，请先检查更新")?;

    log::info!("开始下载更新 {}...", update.version);

    update
        .download_and_install(
            |chunk_length, content_length| {
                log::info!("下载中: {} / {:?}", chunk_length, content_length);
            },
            || {
                log::info!("下载完成，开始安装...");
            },
        )
        .await
        .map_err(|e| format!("更新安装失败: {}", e))?;

    log::info!("更新安装成功，即将重启...");
    app.restart();
    // unreachable after restart
    #[allow(unreachable_code)]
    Ok(())
}
