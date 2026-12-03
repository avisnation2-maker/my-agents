package com.personalai.app.di

import android.content.Context
import com.personalai.app.core.ai.AgentCoordinator
import com.personalai.app.core.automation.PhoneAutomation
import com.personalai.app.core.files.FileIntelligence
import com.personalai.app.core.memory.AppDatabase
import com.personalai.app.core.scheduling.TaskScheduler
import com.personalai.app.core.settings.SettingsRepository
import com.personalai.app.core.tools.CalendarEventTool
import com.personalai.app.core.tools.CancelTaskTool
import com.personalai.app.core.tools.DialTool
import com.personalai.app.core.tools.DraftSmsTool
import com.personalai.app.core.tools.EnterTextTool
import com.personalai.app.core.tools.ListTasksTool
import com.personalai.app.core.tools.OpenAppTool
import com.personalai.app.core.tools.OpenSettingsTool
import com.personalai.app.core.tools.OpenUrlTool
import com.personalai.app.core.tools.PickAndReadFileTool
import com.personalai.app.core.tools.ReadScreenTool
import com.personalai.app.core.tools.ReadPageTool
import com.personalai.app.core.tools.RecallMemoriesTool
import com.personalai.app.core.tools.RememberFactTool
import com.personalai.app.core.tools.ScrollScreenTool
import com.personalai.app.core.tools.SetAlarmTool
import com.personalai.app.core.tools.ScheduleTaskTool
import com.personalai.app.core.tools.SetTimerTool
import com.personalai.app.core.tools.ShareTextTool
import com.personalai.app.core.tools.TapScreenTool
import com.personalai.app.core.tools.WebSearchTool
import com.personalai.app.core.tools.ToolRegistry
import com.personalai.app.core.voice.OrbState
import com.personalai.app.core.voice.VoiceEngine
import com.personalai.app.core.web.WebResearch
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.first

object ServiceLocator {
    lateinit var appContext: Context
        private set

    val orbState = MutableStateFlow(OrbState.IDLE)
    val streamingText = MutableStateFlow("")
    val statusText = MutableStateFlow("")

    lateinit var settings: SettingsRepository
        private set
    lateinit var database: AppDatabase
        private set
    lateinit var phone: PhoneAutomation
        private set
    lateinit var web: WebResearch
        private set
    lateinit var files: FileIntelligence
        private set
    lateinit var voice: VoiceEngine
        private set
    lateinit var scheduler: TaskScheduler
        private set
    lateinit var tools: ToolRegistry
        private set
    lateinit var coordinator: AgentCoordinator
        private set

    private var pickFileCallback: (suspend () -> android.net.Uri?)? = null

    fun init(context: Context) {
        if (::coordinator.isInitialized) return
        appContext = context.applicationContext
        settings = SettingsRepository(appContext)
        database = AppDatabase.get(appContext)
        phone = PhoneAutomation(appContext)
        web = WebResearch()
        files = FileIntelligence(appContext)
        voice = VoiceEngine(appContext)
        scheduler = TaskScheduler(appContext)
        tools = ToolRegistry().apply {
            register(OpenAppTool(phone))
            register(OpenUrlTool(phone))
            register(DialTool(phone))
            register(DraftSmsTool(phone))
            register(SetAlarmTool(phone))
            register(SetTimerTool(phone))
            register(OpenSettingsTool(phone))
            register(ShareTextTool(phone))
            register(CalendarEventTool(phone))
            register(ReadScreenTool())
            register(TapScreenTool())
            register(ScrollScreenTool())
            register(EnterTextTool())
            register(WebSearchTool(web) { settings.searchProvider.first() })
            register(ReadPageTool(web))
            register(RememberFactTool(database))
            register(RecallMemoriesTool(database))
            register(ScheduleTaskTool(scheduler, database))
            register(ListTasksTool(database))
            register(CancelTaskTool(scheduler, database))
            register(PickAndReadFileTool(files) { pickFileCallback?.invoke() })
        }
        coordinator = AgentCoordinator(settings, tools, database, orbState)
        coordinator.ui = defaultCoordinatorUi()
    }

    fun setFilePicker(callback: (suspend () -> android.net.Uri?)?) { pickFileCallback = callback }

    private fun defaultCoordinatorUi() = object : com.personalai.app.core.ai.CoordinatorUi {
        override suspend fun requestApproval(toolName: String, arguments: String): Boolean {
            val deferred = CompletableDeferred<Boolean>()
            approvalDeferred = deferred
            approvalRequest.value = toolName to arguments
            val approved = kotlinx.coroutines.withTimeoutOrNull(120_000) { deferred.await() } ?: false
            approvalRequest.value = null
            return approved
        }
        override fun onDelta(text: String) {
            streamingText.value += text
        }
        override fun onStatus(text: String) { statusText.value = text }
        override fun onTurnComplete(conversationId: String) {
            streamingText.value = ""
            statusText.value = ""
        }
    }

    val approvalRequest = MutableStateFlow<Pair<String, String>?>(null)
    private var approvalDeferred: CompletableDeferred<Boolean>? = null

    fun respondApproval(approved: Boolean) {
        approvalDeferred?.complete(approved)
        approvalDeferred = null
    }
}
