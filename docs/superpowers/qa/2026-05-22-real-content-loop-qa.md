# Real Content Loop QA

Date: 2026-05-22

## Automated Checks

- [x] `python -m compileall backend`
  - Result: exit code 0.
  - Note: Python printed `Can't list 'backend\\.pytest_cache'`, but the command still completed successfully.
- [x] `python -m pytest backend/tests -q`
  - Result: `22 passed in 0.91s`.
- [x] `npm run build`
  - Result: `tsc --noEmit && vite build` completed successfully.
  - Latest frontend build after the AccountPage routing fix transformed 1717 modules and exited successfully.
- [ ] `npm run tauri -- info`
  - Result: not cleanly completed in this terminal session.
  - First run failed because PowerShell execution policy blocked `npm.ps1`.
  - `npm.cmd run tauri -- info`, `node node_modules\\@tauri-apps\\cli\\tauri.js info`, and direct Tauri CLI calls printed environment/package information but timed out before a clean exit.
  - With `%USERPROFILE%\\.cargo\\bin` added to PATH, Tauri detected WebView2, MSVC, `rustc 1.95.0`, `cargo 1.95.0`, `rustup 1.29.0`, and `@tauri-apps/cli 2.11.2`.
  - The root package-level info output also reported `@tauri-apps/api` as not installed, while it is installed under `desktop-ui/package.json`.

## Manual Real Collection Acceptance

- [x] Backend started on `http://localhost:18082`.
  - Result: `GET /api/v1/health` returned `{ status: "ok", service: "zhanghaodanao-api" }`.
- [x] Frontend started on `http://localhost:5173`.
  - Result: built SPA loaded in the in-app browser.
- [x] Real collection UI entry is wired to the new flow.
  - Result: `AccountPage` now renders `BloggerPage` for the AI employee view.
  - Verified UI shows `真实采集博主` and the dialog fields `抖音主页链接`, `最大作品数`, and `采集后自动生成默认技能包`.
  - Screenshot: `docs/superpowers/qa/real-collect-dialog.png`.
- [x] ASR and comment settings UI is visible.
  - Result: Settings shows ASR API Key, Base URL, model, language, max file MB, `测试 ASR`, and comment collection limits.
  - Screenshot: `docs/superpowers/qa/asr-settings.png`.
- [ ] ASR API key saved in Settings.
- [ ] ASR test succeeded.
- [ ] Input Douyin creator homepage URL.
- [ ] Collection run created and persisted.
- [ ] Creator profile collected.
- [ ] Video list collected.
- [ ] At least one real video downloaded.
- [ ] ffmpeg extracted audio.
- [ ] Cloud ASR produced a transcript.
- [ ] `Article.content` equals transcript text, not title or description.
- [ ] Comments collected for at least one video.
- [ ] Comment terms generated.
- [ ] Fragments generated from transcript.
- [ ] Skill pack generated from transcript-success videos.
- [ ] Creation page generated content with the skill pack.
- [ ] Failed items, if any, show retry actions.
- [ ] Restarted backend still shows the collection run history.

## Implementation Notes

- The real collection API entrypoint is `POST /api/v1/accounts/{account_id}/bloggers/collect-real`.
- Persistent run status and retry endpoints are under `/api/v1/accounts/{account_id}/collection-runs/{run_id}`.
- ASR settings and connection test are exposed in Settings and `POST /api/v1/settings/test-asr`.
- Comment term insights are stored in `comment_terms` and rendered in the blogger detail page.
