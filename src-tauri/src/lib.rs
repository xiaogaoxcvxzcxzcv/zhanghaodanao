//! Tauri desktop entry for 账号智慧大脑.
//!
//! Rust owns shell concerns only: authorization commands, the local FastAPI
//! process, desktop notifications, update commands, and a reliable main window.

mod auth;
mod local_api;
mod updater;

use auth::heartbeat as auth_heartbeat;
use auth::{check_feature, verify_startup, AuthStatus};
use std::sync::Mutex;
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

struct AppState {
    auth_status: Mutex<Option<AuthStatus>>,
    user_token: Mutex<Option<String>>,
}

#[tauri::command]
async fn auth_verify(token: String, state: tauri::State<'_, AppState>) -> Result<AuthStatus, String> {
    let status = verify_startup(&token).await;

    {
        let mut auth = state.auth_status.lock().map_err(|e| e.to_string())?;
        *auth = Some(status.clone());
    }
    {
        let mut tk = state.user_token.lock().map_err(|e| e.to_string())?;
        *tk = Some(token);
    }

    Ok(status)
}

#[tauri::command]
async fn heartbeat_cmd(
    state: tauri::State<'_, AppState>,
) -> Result<auth::HeartbeatResponse, String> {
    let token = {
        let tk = state.user_token.lock().map_err(|e| e.to_string())?;
        tk.clone().unwrap_or_default()
    };

    let response = auth_heartbeat(&token).await;

    if !response.valid {
        let mut auth = state.auth_status.lock().map_err(|e| e.to_string())?;
        if let Some(ref mut status) = *auth {
            status.authorized = false;
            status.reason = Some(if response.frozen {
                "账号已被冻结".to_string()
            } else if response.expired {
                "套餐已到期".to_string()
            } else {
                "授权已失效".to_string()
            });
        }
    }

    Ok(response)
}

#[tauri::command]
fn check_membership(feature: String, state: tauri::State<'_, AppState>) -> Result<bool, String> {
    let auth = state.auth_status.lock().map_err(|e| e.to_string())?;
    Ok(auth
        .as_ref()
        .map(|status| check_feature(status, &feature))
        .unwrap_or(false))
}

#[tauri::command]
fn get_membership_status(state: tauri::State<'_, AppState>) -> Result<Option<AuthStatus>, String> {
    let auth = state.auth_status.lock().map_err(|e| e.to_string())?;
    Ok(auth.clone())
}

#[tauri::command]
async fn send_notification(app: tauri::AppHandle, title: String, body: String) -> Result<(), String> {
    use tauri_plugin_notification::NotificationExt;

    app.notification()
        .builder()
        .title(title)
        .body(body)
        .show()
        .map_err(|e| format!("通知发送失败: {e}"))?;

    Ok(())
}

#[tauri::command]
async fn open_external_url(url: String) -> Result<(), String> {
    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("cmd")
            .args(["/C", "start", "", &url])
            .spawn()
            .map_err(|e| format!("打开外部链接失败: {e}"))?;
    }

    #[cfg(not(target_os = "windows"))]
    {
        std::process::Command::new("open")
            .arg(&url)
            .spawn()
            .map_err(|e| format!("打开外部链接失败: {e}"))?;
    }

    Ok(())
}

fn show_window(window: &tauri::WebviewWindow) {
    let _ = window.show();
    let _ = window.unminimize();
    let _ = window.center();
    let _ = window.set_focus();
}

fn ensure_main_window(app: &mut tauri::App) -> tauri::Result<()> {
    if let Some(window) = app.get_webview_window("main") {
        log::info!("Main window already exists, showing it");
        show_window(&window);
        return Ok(());
    }

    log::info!("Main window missing, creating it manually");
    let url = if cfg!(debug_assertions) {
        WebviewUrl::External("http://127.0.0.1:5173".parse().expect("valid dev url"))
    } else {
        WebviewUrl::App("index.html".into())
    };

    let window = WebviewWindowBuilder::new(app, "main", url)
        .title("账号智慧大脑")
        .inner_size(1280.0, 800.0)
        .min_inner_size(1024.0, 680.0)
        .resizable(true)
        .visible(true)
        .always_on_top(true)
        .center()
        .build()?;

    show_window(&window);

    let handle = app.handle().clone();
    tauri::async_runtime::spawn(async move {
        for delay_ms in [500_u64, 1500, 3000] {
            tokio::time::sleep(std::time::Duration::from_millis(delay_ms)).await;
            if let Some(window) = handle.get_webview_window("main") {
                show_window(&window);
                let _ = window.set_always_on_top(false);
            }
        }
    });

    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            app.handle()
                .plugin(tauri_plugin_updater::Builder::new().build())?;

            tauri::async_runtime::spawn(async {
                if let Err(e) = local_api::start_fastapi().await {
                    log::error!("FastAPI 启动失败: {e}");
                }
            });

            ensure_main_window(app)?;

            Ok(())
        })
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_dialog::init())
        .manage(AppState {
            auth_status: Mutex::new(None),
            user_token: Mutex::new(None),
        })
        .manage(updater::PendingUpdate(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![
            auth_verify,
            heartbeat_cmd,
            check_membership,
            get_membership_status,
            send_notification,
            open_external_url,
            updater::check_update,
            updater::install_update,
        ])
        .on_window_event(|_, event| {
            if matches!(
                event,
                tauri::WindowEvent::CloseRequested { .. } | tauri::WindowEvent::Destroyed
            ) {
                tauri::async_runtime::spawn(async {
                    let _ = local_api::stop_fastapi().await;
                });
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
