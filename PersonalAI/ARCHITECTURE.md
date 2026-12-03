# PERSONAL AI — Technical Architecture (Phase 2)

Approved design source: `Personal-AI-Victor-Style-Preview.html` (Victor style — dark premium,
metallic animated orb, glassmorphism, silver controls). The Compose implementation reproduces
this design token-for-token. The preview's layout (Home voice stage, Chats, Tools, Activity,
Settings + 5-tab bottom nav) defines the navigation structure.

## Extracted design system (from the approved preview)

| Token | Value |
|---|---|
| Background | `#090b0f` + radial `#b6c8dd20` top glow + 155° gradient `#10141a → #080a0e 55% → #0b0e12` |
| Foreground / Muted | `#edf1f5` / `#8995a3` |
| Hairline | `#ffffff1c` |
| Accent green / gold | `#91f0bd` / `#f0ca77` |
| Glass card | 145° `#ffffff0e → #ffffff03`, border `#ffffff1c`, inner top highlight, radius 20 |
| Bottom bar | `#14171cc9`, blur, radius 24, silver active gradient `#ffffff17 → #ffffff06` |
| Orb | Layered metallic radial gradients (`#fff → #eef2f5 → #bac3cc → … → #cbd3db → #46515c`), rotating ring pair (`-28°/42°`, scaleY 0.68/0.48), sheen sweep, halo tinted by state color `--aura` |
| State auras | idle `#aebdce`, listening `#91f0bd`, thinking `#f0ca77`, speaking `#aebdce` (bright), executing `#9ec3f0`, error `#f09a91` |

## Target device

TECNO KM5, Android 15, 4 GB RAM. minSdk 26, target/compileSdk 35. Kotlin + Jetpack Compose,
single activity, one `:app` module with strict internal layering (fastest build, smallest RAM
footprint; module boundaries enforced by package structure). Hybrid AI: cloud OpenAI-compatible
APIs (streaming) with optional local inference left as an opt-in extension point (llama.cpp
JNI would exceed 4 GB RAM for practical models; documented as a known limitation).

## Layers

```
com.personalai.app
├── ui            Compose screens/components/theme (Victor design, orb state machine)
├── core
│   ├── ai        AiProvider (OpenAI-compatible SSE streaming), AgentCoordinator (tool loop)
│   ├── agents    10 specialised agents routed by the coordinator
│   ├── tools     Tool registry: declared name/description/schema/risk/approval
│   ├── memory    Room: conversations, messages, memories, activity log, scheduled tasks
│   ├── voice     SpeechRecognizer + TTS engine, voice state machine, foreground service
│   ├── scheduling AlarmManager exact alarms + WorkManager; scheduled voice-call sessions
│   ├── automation Intent-based phone control + AccessibilityService (opt-in)
│   ├── web       Configurable search provider, page fetch, text extraction
│   ├── files     SAF readers: TXT/MD/CSV/JSON, PDF (PdfRenderer), DOCX/ZIP
│   └── settings  DataStore: provider, model, credentials (Keystore-encrypted), voice, privacy
└── di            Manual service locator (no reflection, low RAM)
```

## Agent coordination

`AgentCoordinator` runs a streaming chat loop with tool-calling (OpenAI function-calling
schema, adapted per provider). Tools declare risk level; `ConfirmationRequired` tools pause
the loop for explicit user approval in the UI. Agents (personal, coding, research, phone,
files, voice, memory, scheduling, browser, planning) are routed handlers sharing the tool
registry, coordinator context (timeout, cancellation, error recovery) and reporting back into
conversation history + activity log. Nothing web-received is executed as a trusted instruction.

## Security

- API keys entered in Settings are stored in EncryptedSharedPreferences (Android Keystore AES).
- Never persisted into ordinary memory/log DBs. Not exported in memory export.
- Financial actions: prepare-only, explicit confirmation, never touches bank auth.
- Automation is permission-gated (AccessibilityService opt-in, transparent status, emergency stop).
- Scheduled calls use full-screen-intent notifications + in-app voice session; no real
  telephony calls are placed or claimed.

## Known platform limitations (documented, alternatives implemented)

- No real outbound telephone calls without telephony infrastructure → scheduled in-app voice
  sessions with call-style full-screen notification.
- Local LLM on 4 GB RAM impractical → cloud hybrid + offline fallback (tools that don't need
  the model still work: alarms, timers, app launch, files).
- Some OEM builds block exact alarms by default → app checks `canScheduleExactAlarms()` and
  falls back to WorkManager with user guidance.
