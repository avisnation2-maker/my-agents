# PERSONAL AI — Installation & Configuration

## Install the APK
1. Copy `app/build/outputs/apk/debug/app-debug.apk` to the TECNO KM5.
2. Open it and allow "Install from unknown sources" when prompted.
3. Launch **Personal AI**.

## Permissions to grant (all optional, requested transparently)
| Permission | When | Needed for |
|---|---|---|
| Microphone | first mic tap | Voice input |
| Notifications (Android 13+) | first schedule | Reminders, scheduled calls |
| Alarms & reminders | when scheduling | Exact-time scheduled tasks (Settings → Apps → Personal AI → Alarms & reminders) |
| Accessibility | Tools screen, opt-in | Read screen / tap / scroll / type automation |

Nothing is required to start: the app opens usable in offline/tool mode.

## AI provider configuration (Settings → AI provider)
- **API base URL**: any OpenAI-compatible endpoint, e.g.
  - OpenAI: `https://api.openai.com/v1`
  - OpenRouter: `https://openrouter.ai/api/v1`
  - Groq: `https://api.groq.com/openai/v1`
  - Local Ollama: `http://localhost:11434/v1`
- **Model**: e.g. `gpt-4o-mini`, `llama-3.1-8b-instant`, or any model your endpoint serves.
- **API key**: stored encrypted with the Android Keystore (AES/GCM); never written to logs or memory DB, never included in memory export.

Without a key the assistant stays fully honest about the limitation and all local tools (alarms, timers, app launch, files, phone actions) still work.
