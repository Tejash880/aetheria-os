#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{tray::TrayIconBuilder, Emitter, Manager};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};

/// Updates the system tray tooltip with live fuel & rest-timer telemetry from Next.js.
#[tauri::command]
fn update_tray_telemetry(app: tauri::AppHandle, fuel_summary: String, rest_timer_sec: u32) {
    let status = if rest_timer_sec > 0 {
        format!("Aetheria OS · {} · Rest {}s", fuel_summary, rest_timer_sec)
    } else {
        format!("Aetheria OS · {}", fuel_summary)
    };
    if let Some(tray) = app.tray_by_id("aetheria-tray") {
        let _ = tray.set_tooltip(Some(status));
    }
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .invoke_handler(tauri::generate_handler![update_tray_telemetry])
        .setup(|app| {
            // Initialize system tray with ID "aetheria-tray"
            let _ = TrayIconBuilder::with_id("aetheria-tray")
                .tooltip("Aetheria OS · Bio-Fuel Telemetry")
                .build(app);

            // Register global quick-log hotkey: Cmd+Shift+L (macOS) / Ctrl+Shift+L (Windows & Linux)
            #[cfg(target_os = "macos")]
            let primary_mod = Modifiers::SUPER;
            #[cfg(not(target_os = "macos"))]
            let primary_mod = Modifiers::CONTROL;

            let shortcut = Shortcut::new(Some(primary_mod | Modifiers::SHIFT), Code::KeyL);
            let handle = app.handle().clone();
            let _ = app.global_shortcut().on_shortcut(shortcut, move |_app, _sc, event| {
                if event.state() != ShortcutState::Pressed {
                    return;
                }
                if let Some(win) = handle.get_webview_window("main") {
                    let _ = win.show();
                    let _ = win.set_focus();
                    let _ = win.emit("aetheria://open-quick-log", ());
                }
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Aetheria OS desktop shell");
}
