# Testing Report

## Automated (JVM unit tests — 12/12 passing)
- `ScheduleParserTest` (5): "Call me tomorrow at 8 AM", "every morning at 7:30" (recurring),
  "in 2 hours", "every Friday at 9 AM", roll-forward of past times, rejection of unparseable text.
- `ToolSchemaTest` (2): tool-call JSON encode/decode round trip; garbage input handling.
- `ProviderUrlTest` (1): base URL normalisation (OpenAI/OpenRouter/Ollama forms, trailing slashes,
  full-endpoint URLs).
- `ToolRegistryTest` (4): argument parsing, unknown-tool failure, exception containment,
  destructive tools require confirmation.

## Build verification
- `assembleDebug` — SUCCESS (app-debug.apk, 20 MB, signed with debug key → installable).
- `assembleRelease` — SUCCESS (app-release-unsigned.apk, 7.6 MB, R8 + resource shrinking).
- `testDebugUnitTest` — SUCCESS (12 tests, 0 failures).

## Manual / on-device checklist (requires the TECNO KM5 — listed for your test pass)
1. Startup: dark Victor UI renders, orb floats, bottom nav switches 5 pages.
2. Chat: stream a reply with a configured provider; streaming text appears live; orb = THINKING→SPEAKING.
3. Voice: mic tap → RECORD_AUDIO prompt → speech → recognised text sent → TTS speaks answer.
4. Memory: "Remember that my project deadline is Friday" → memory stored; later recall works.
5. Scheduling: "Call me tomorrow at 8 AM" → task listed in Tools; full-screen notification fires (test with a 2-minute task).
6. Phone: "Open WhatsApp" launches the app; "Set an alarm for 6:30" opens clock pre-filled.
7. Research: "Search for X" returns cited results.
8. Files: "Summarise this PDF" → file picker → summary.
9. Emergency stop: Tools → Emergency stop blocks intent automation.
10. Approval: destructive tool requests show Approve/Decline dialog.
