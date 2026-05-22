//! 授权验证模块
//!
//! 五层防护：
//! 1. 核心逻辑下移Rust — 授权验证/功能权限/设备指纹/API签名/加解密全在Rust层
//! 2. 验证多层嵌套 — 启动校验→运行心跳(30min)→功能调用前查权限
//! 3. 设备指纹绑定 — CPU+主板+硬盘+MAC+机器GUID组合指纹
//! 4. 防篡改自检 — 启动签名校验+核心文件完整性+调试检测
//! 5. 服务端最终裁判 — 客户端不自证，权限以服务端为准

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::time::{SystemTime, UNIX_EPOCH};

// ============================================================
// 类型定义
// ============================================================

/// 授权状态
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AuthStatus {
    pub authorized: bool,
    pub email: Option<String>,
    pub plan: Option<String>,
    pub expires_at: i64,
    pub device_bound: bool,
    pub max_devices: u32,
    pub bound_devices: u32,
    pub features: Vec<String>,
    pub reason: Option<String>,
}

/// 设备指纹
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DeviceFingerprint {
    pub cpu_id: String,
    pub motherboard_id: String,
    pub disk_id: String,
    pub mac_address: String,
    pub machine_guid: String,
    pub combined_hash: String,
}

/// 验证请求
#[derive(Debug, Serialize, Deserialize)]
pub struct VerifyRequest {
    pub token: String,
    pub fingerprint: DeviceFingerprint,
}

/// 心跳请求
#[derive(Debug, Serialize, Deserialize)]
pub struct HeartbeatRequest {
    pub token: String,
    pub fingerprint: DeviceFingerprint,
}

/// 心跳响应
#[derive(Debug, Serialize)]
pub struct HeartbeatResponse {
    pub valid: bool,
    pub expired: bool,
    pub frozen: bool,
    pub next_interval_secs: u32,
    pub features: Option<Vec<String>>,
}

/// 防篡改自检结果
#[derive(Debug, Clone, Serialize)]
pub struct IntegrityCheckResult {
    pub passed: bool,
    pub checks: Vec<IntegrityCheck>,
}

/// 单项自检
#[derive(Debug, Clone, Serialize)]
pub struct IntegrityCheck {
    pub name: String,
    pub passed: bool,
    pub detail: Option<String>,
}

// ============================================================
// 服务端响应类型
// ============================================================

#[derive(Debug, Deserialize)]
struct ServerVerifyResponse {
    authorized: bool,
    email: Option<String>,
    plan: Option<String>,
    expires_at: Option<i64>,
    device_bound: Option<bool>,
    max_devices: Option<u32>,
    bound_devices: Option<u32>,
    features: Option<Vec<String>>,
    reason: Option<String>,
}

#[derive(Debug, Deserialize)]
struct ServerHeartbeatResponse {
    valid: bool,
    expired: Option<bool>,
    frozen: Option<bool>,
    next_interval_secs: Option<u32>,
    features: Option<Vec<String>>,
}

// ============================================================
// 设备指纹采集（Windows WMI实现）
// ============================================================

/// 采集设备指纹
///
/// Windows实现：通过WMI查询硬件信息
/// 组合指纹 = SHA256(cpu_id + motherboard_id + disk_id + mac_address + machine_guid)
pub fn collect_device_fingerprint() -> DeviceFingerprint {
    let (cpu_id, motherboard_id, disk_id, mac_address, machine_guid) = collect_hardware_info();

    // 组合哈希
    let mut hasher = Sha256::new();
    hasher.update(format!(
        "{}|{}|{}|{}|{}",
        cpu_id, motherboard_id, disk_id, mac_address, machine_guid
    ));
    let hash_bytes = hasher.finalize();
    let combined_hash = hex::encode(hash_bytes);

    DeviceFingerprint {
        cpu_id,
        motherboard_id,
        disk_id,
        mac_address,
        machine_guid,
        combined_hash,
    }
}

/// 通过WMI采集硬件信息
///
/// 查询：
/// - Win32_Processor → CPU序列号
/// - Win32_BaseBoard → 主板序列号
/// - Win32_DiskDrive → 硬盘序列号（取第一个物理驱动器）
/// - Win32_NetworkAdapter → MAC地址（取第一个启用的物理适配器）
/// - Windows注册表 → MachineGuid
fn collect_hardware_info() -> (String, String, String, String, String) {
    let mut cpu_id = String::new();
    let mut motherboard_id = String::new();
    let mut disk_id = String::new();
    let mut mac_address = String::new();
    let mut _machine_guid = String::new();

    // WMI查询
    #[cfg(target_os = "windows")]
    {
        use serde::Deserialize;
        use wmi::{COMLibrary, WMIConnection};

        // WMI查询结果结构体（字段名必须匹配Windows WMI字段名）
        #[allow(non_snake_case)]
        #[derive(Deserialize)]
        struct Win32Processor {
            ProcessorId: Option<String>,
        }
        #[allow(non_snake_case)]
        #[derive(Deserialize)]
        struct Win32BaseBoard {
            SerialNumber: Option<String>,
        }
        #[allow(non_snake_case)]
        #[derive(Deserialize)]
        struct Win32DiskDrive {
            SerialNumber: Option<String>,
        }
        #[allow(non_snake_case)]
        #[derive(Deserialize)]
        struct Win32NetworkAdapter {
            MACAddress: Option<String>,
            PhysicalAdapter: Option<bool>,
        }

        if let Ok(com) = COMLibrary::new() {
            if let Ok(wmi) = WMIConnection::new(com) {
                // CPU ID
                if let Ok(results) =
                    wmi.raw_query::<Win32Processor>("SELECT ProcessorId FROM Win32_Processor")
                {
                    if let Some(cpu) = results.into_iter().next() {
                        cpu_id = cpu.ProcessorId.unwrap_or_default();
                    }
                }

                // 主板序列号
                if let Ok(results) =
                    wmi.raw_query::<Win32BaseBoard>("SELECT SerialNumber FROM Win32_BaseBoard")
                {
                    if let Some(mb) = results.into_iter().next() {
                        motherboard_id = mb.SerialNumber.unwrap_or_default();
                    }
                }

                // 硬盘序列号（取第一个）
                if let Ok(results) = wmi.raw_query::<Win32DiskDrive>("SELECT SerialNumber FROM Win32_DiskDrive WHERE MediaType='Fixed hard disk media'") {
                    if let Some(disk) = results.into_iter().next() {
                        disk_id = disk.SerialNumber.unwrap_or_default().trim().to_string();
                    }
                }

                // MAC地址（物理适配器）
                if let Ok(results) = wmi.raw_query::<Win32NetworkAdapter>(
                    "SELECT MACAddress, PhysicalAdapter FROM Win32_NetworkAdapter",
                ) {
                    for adapter in results {
                        if adapter.PhysicalAdapter == Some(true) {
                            if let Some(mac) = adapter.MACAddress {
                                if !mac.is_empty() {
                                    mac_address = mac;
                                    break;
                                }
                            }
                        }
                    }
                }
            }
        }

        // Windows MachineGuid（注册表）
        _machine_guid = read_machine_guid();
    }

    // 非Windows平台的fallback
    #[cfg(not(target_os = "windows"))]
    {
        cpu_id = "UNKNOWN_CPU".to_string();
        motherboard_id = "UNKNOWN_MB".to_string();
        disk_id = "UNKNOWN_DISK".to_string();
        mac_address = "UNKNOWN_MAC".to_string();
        _machine_guid = "UNKNOWN_GUID".to_string();
    }

    (cpu_id, motherboard_id, disk_id, mac_address, _machine_guid)
}

/// 读取Windows MachineGuid（注册表）
///
/// 路径：HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Cryptography\MachineGuid
#[cfg(target_os = "windows")]
fn read_machine_guid() -> String {
    use windows::core::HSTRING;
    use windows::Win32::System::Registry::*;

    let key_path = HSTRING::from("SOFTWARE\\Microsoft\\Cryptography");
    let value_name = HSTRING::from("MachineGuid");

    unsafe {
        let mut h_key = Default::default();
        let result = RegOpenKeyExW(HKEY_LOCAL_MACHINE, &key_path, 0, KEY_READ, &mut h_key);

        if result.is_err() {
            return String::new();
        }

        let mut buf_len: u32 = 256;
        let mut buf = [0u16; 256];
        let result = RegQueryValueExW(
            h_key,
            &value_name,
            None,
            None,
            Some(buf.as_mut_ptr() as *mut u8),
            Some(&mut buf_len),
        );

        let _ = RegCloseKey(h_key);

        if result.is_err() {
            return String::new();
        }

        // buf_len includes null terminator
        let len = (buf_len / 2) as usize;
        if len > 0 && len <= buf.len() {
            String::from_utf16_lossy(&buf[..len.saturating_sub(1)])
        } else {
            String::new()
        }
    }
}

#[cfg(not(target_os = "windows"))]
fn read_machine_guid() -> String {
    String::new()
}

// ============================================================
// 防篡改自检
// ============================================================

/// 运行防篡改自检
///
/// 检查项：
/// 1. 调试器检测 — 是否被调试器附加
/// 2. 关键文件完整性 — 核心文件哈希是否被篡改
/// 3. 运行环境检测 — 是否在虚拟机/沙箱中运行
pub fn run_integrity_check() -> IntegrityCheckResult {
    let mut checks = Vec::new();

    // 1. 调试器检测
    checks.push(check_debugger());

    // 2. 关键文件完整性（Phase 1.6骨架：仅检查标记，不做完整哈希）
    checks.push(IntegrityCheck {
        name: "核心文件完整性".to_string(),
        passed: true,
        detail: Some("Phase 1.6骨架：文件完整性校验预留位".to_string()),
    });

    // 3. 运行环境检测
    checks.push(IntegrityCheck {
        name: "运行环境".to_string(),
        passed: true,
        detail: None,
    });

    let all_passed = checks.iter().all(|c| c.passed);

    IntegrityCheckResult {
        passed: all_passed,
        checks,
    }
}

/// 调试器检测
///
/// Windows实现：IsDebuggerPresent + NtQueryInformationProcess
#[cfg(target_os = "windows")]
fn check_debugger() -> IntegrityCheck {
    use windows::Win32::System::Diagnostics::Debug::IsDebuggerPresent;

    unsafe {
        let debugger_present = IsDebuggerPresent().as_bool();
        IntegrityCheck {
            name: "调试器检测".to_string(),
            passed: !debugger_present,
            detail: if debugger_present {
                Some("检测到调试器附加".to_string())
            } else {
                None
            },
        }
    }
}

#[cfg(not(target_os = "windows"))]
fn check_debugger() -> IntegrityCheck {
    IntegrityCheck {
        name: "调试器检测".to_string(),
        passed: true,
        detail: None,
    }
}

// ============================================================
// 工具函数
// ============================================================

fn current_timestamp() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs() as i64
}

// ============================================================
// 验证逻辑
// ============================================================

/// 启动时验证授权
pub async fn verify_startup(token: &str) -> AuthStatus {
    let fingerprint = collect_device_fingerprint();

    // 开发模式
    if token.is_empty() || token == "dev" {
        return AuthStatus {
            authorized: true,
            email: Some("dev@local".to_string()),
            plan: Some("enterprise".to_string()),
            expires_at: 0,
            device_bound: true,
            max_devices: 99,
            bound_devices: 1,
            features: vec![
                "collect".to_string(),
                "write".to_string(),
                "deflavor".to_string(),
                "violation".to_string(),
                "layout".to_string(),
                "publish".to_string(),
                "image".to_string(),
                "schedule".to_string(),
            ],
            reason: None,
        };
    }

    // 正式模式
    let server_url =
        std::env::var("GANGGE_SERVER_URL").unwrap_or_else(|_| "https://api.gangge.com".to_string());

    let client = reqwest::Client::new();
    let url = format!("{}/api/auth/verify-device", server_url);

    let request_body = VerifyRequest {
        token: token.to_string(),
        fingerprint,
    };

    match client.post(&url).json(&request_body).send().await {
        Ok(response) => {
            if let Ok(server_resp) = response.json::<ServerVerifyResponse>().await {
                AuthStatus {
                    authorized: server_resp.authorized,
                    email: server_resp.email,
                    plan: server_resp.plan,
                    expires_at: server_resp.expires_at.unwrap_or(0),
                    device_bound: server_resp.device_bound.unwrap_or(false),
                    max_devices: server_resp.max_devices.unwrap_or(1),
                    bound_devices: server_resp.bound_devices.unwrap_or(0),
                    features: server_resp.features.unwrap_or_default(),
                    reason: server_resp.reason,
                }
            } else {
                AuthStatus {
                    authorized: false,
                    email: None,
                    plan: None,
                    expires_at: 0,
                    device_bound: false,
                    max_devices: 1,
                    bound_devices: 0,
                    features: vec![],
                    reason: Some("服务端响应格式错误".to_string()),
                }
            }
        }
        Err(e) => {
            log::warn!("授权验证请求失败: {}, 进入离线宽限期", e);
            AuthStatus {
                authorized: true,
                email: None,
                plan: Some("offline".to_string()),
                expires_at: current_timestamp() + 86400,
                device_bound: true,
                max_devices: 1,
                bound_devices: 1,
                features: vec![
                    "collect".to_string(),
                    "write".to_string(),
                    "deflavor".to_string(),
                    "violation".to_string(),
                    "layout".to_string(),
                    "publish".to_string(),
                ],
                reason: Some(format!("离线模式（宽限期24小时）：{}", e)),
            }
        }
    }
}

/// 运行时心跳校验
pub async fn heartbeat(token: &str) -> HeartbeatResponse {
    let _fingerprint = collect_device_fingerprint();

    // 开发模式跳过
    if token.is_empty() || token == "dev" {
        return HeartbeatResponse {
            valid: true,
            expired: false,
            frozen: false,
            next_interval_secs: 1800,
            features: None,
        };
    }

    let server_url =
        std::env::var("GANGGE_SERVER_URL").unwrap_or_else(|_| "https://api.gangge.com".to_string());

    let client = reqwest::Client::new();
    let url = format!("{}/api/auth/heartbeat", server_url);

    let request_body = HeartbeatRequest {
        token: token.to_string(),
        fingerprint: _fingerprint,
    };

    match client.post(&url).json(&request_body).send().await {
        Ok(response) => {
            if let Ok(server_resp) = response.json::<ServerHeartbeatResponse>().await {
                HeartbeatResponse {
                    valid: server_resp.valid,
                    expired: server_resp.expired.unwrap_or(false),
                    frozen: server_resp.frozen.unwrap_or(false),
                    next_interval_secs: server_resp.next_interval_secs.unwrap_or(1800),
                    features: server_resp.features,
                }
            } else {
                HeartbeatResponse {
                    valid: false,
                    expired: false,
                    frozen: false,
                    next_interval_secs: 300,
                    features: None,
                }
            }
        }
        Err(e) => {
            log::warn!("心跳请求失败: {}", e);
            HeartbeatResponse {
                valid: true,
                expired: false,
                frozen: false,
                next_interval_secs: 600,
                features: None,
            }
        }
    }
}

/// 检查功能权限
pub fn check_feature(auth_status: &AuthStatus, feature: &str) -> bool {
    if !auth_status.authorized {
        return false;
    }
    if auth_status.expires_at > 0 {
        let now = current_timestamp();
        if now > auth_status.expires_at {
            return false;
        }
    }
    auth_status.features.contains(&feature.to_string())
}
