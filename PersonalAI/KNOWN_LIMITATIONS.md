# Known Limitations (honest list)

1. **No real telephone calls.** Scheduled "calls" are in-app voice sessions with an incoming-call-style
   full-screen notification. Placing real PSTN calls requires telephony infrastructure Android does not
   expose to third-party apps. Dialer drafts are supported instead.
2. **No local LLM on this device.** 4 GB RAM cannot run practical local models. Hybrid cloud architecture
   with an optional Ollama endpoint (local network) is implemented; llama.cpp on-device is a future
   extension point (JNI + small quantised models), documented in ARCHITECTURE.md.
3. **Offline mode** covers device tools only (alarms, timers, apps, files, settings, share). Full
   conversation requires a configured provider; the app says so plainly rather than faking it.
4. **On-screen automation** needs Accessibility (user opt-in) and is best-effort across apps; some apps
   block automation deliberately. Everything runs through Android's Accessibility APIs — no security bypasses.
5. **Coding agent cannot compile/run code on the phone.** It reads, writes (with confirmation), explains
   and reviews code, and states honestly when execution isn't possible.
6. **Exact alarms** may need "Alarms & reminders" permission on some Android 15 builds; the app detects
   denial and tells the user, with WorkManager fallback.
7. **Voice recognition** uses Google's on-device recognition service; availability of continuous
  always-on dictation varies by OEM build (TECNO/HiOS).
8. **Search** uses a configurable HTML endpoint (DuckDuckGo by default); aggressive rate limiting can
   affect results — swap in any search API endpoint in Settings.
9. **Financial actions** are prepare-only (drafts, dialer, confirmations). The app never handles bank
   authentication and never stores PINs/OTPs/passwords (enforced in the memory tool).
10. **Release APK is unsigned.** Provide a keystore (or ask me to generate one you control) to produce a signed release build.
