package com.personalai.app.core.ai

import com.personalai.app.core.agents.AgentId
import com.personalai.app.core.agents.AgentInfo
import com.personalai.app.core.memory.AppDatabase
import com.personalai.app.core.memory.MessageEntity
import com.personalai.app.core.settings.SettingsRepository
import com.personalai.app.di.ServiceLocator
import com.personalai.app.core.tools.ToolContext
import com.personalai.app.core.tools.ToolRegistry
import com.personalai.app.core.tools.ToolResult
import com.personalai.app.core.voice.OrbState
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withTimeout
import java.util.UUID

data class ConversationTurn(
    val conversationId: String,
    val status: String,
    val error: String? = null,
)

interface CoordinatorUi {
    suspend fun requestApproval(toolName: String, arguments: String): Boolean
    fun onDelta(text: String)
    fun onStatus(text: String)
    fun onTurnComplete(conversationId: String)
}

class AgentCoordinator(
    private val settings: SettingsRepository,
    private val toolRegistry: ToolRegistry,
    private val database: AppDatabase,
    private val orbState: MutableStateFlow<OrbState>,
) : ToolContext {

    @Volatile var lastError: String = ""

    var ui: CoordinatorUi? = null
    var runJob: Job? = null
    val activeAgent = MutableStateFlow(AgentId.PERSONAL)

    override fun reportStatus(text: String) {
        ui?.onStatus(text)
    }

    fun cancel() {
        runJob?.cancel()
        runJob = null
        orbState.value = OrbState.IDLE
    }

    private fun agentFor(id: AgentId): AgentInfo = when (id) {
        AgentId.CODING -> AgentInfo(id, "Coding Agent", "You help write, explain, debug and review code. Provide correct, complete code. You cannot compile or run code on this device; say so when relevant.", emptyList())
        AgentId.RESEARCH -> AgentInfo(id, "Research Agent", "You research topics using the web_search and read_page tools. Always cite sources as URLs and distinguish verified facts from inference.", listOf("web_search", "read_page"))
        AgentId.PHONE -> AgentInfo(id, "Phone Automation Agent", "You control the phone through declared tools. Never bypass Android security. Ask for confirmation before sensitive actions.", listOf("open_app", "open_url", "dial", "draft_sms", "set_alarm", "set_timer", "open_settings", "share_text", "read_screen", "tap_screen", "enter_text", "scroll_screen"))
        AgentId.FILES -> AgentInfo(id, "File Management Agent", "You read and analyse user-selected files through the file tools. Summarise and extract information faithfully.", listOf("pick_and_read_file"))
        AgentId.VOICE -> AgentInfo(id, "Voice Agent", "You handle voice interaction preferences and spoken delivery.", emptyList())
        AgentId.MEMORY -> AgentInfo(id, "Memory Agent", "You store and recall user-approved facts using memory tools.", listOf("remember_fact", "recall_memories"))
        AgentId.SCHEDULING -> AgentInfo(id, "Scheduling Agent", "You schedule reminders and voice sessions using scheduling tools. Parse relative times correctly (e.g. 'tomorrow at 8 AM').", listOf("schedule_task", "list_tasks", "cancel_task", "set_alarm", "set_timer", "add_calendar_event"))
        AgentId.BROWSER -> AgentInfo(id, "Browser Agent", "You open pages and extract information using browser tools.", listOf("open_url", "read_page"))
        AgentId.PLANNING -> AgentInfo(id, "Task Planning Agent", "You break complex requests into concrete steps and use tools step by step, reporting progress.", toolRegistry.specs().map { it.name })
        AgentId.PERSONAL -> AgentInfo(id, "Personal Assistant", "You are Personal AI, a warm, intelligent personal companion. Be concise, honest and helpful. Admit failures plainly; never claim an action succeeded unless a tool reported success.", emptyList())
    }

    private fun systemPrompt(agent: AgentInfo, memories: String, dateTime: String): String {
        val personality = runCatching { kotlinx.coroutines.runBlocking { settings.personality.first() } }.getOrDefault("")
        return buildString {
            appendLine("You are PERSONAL AI, the user's personal companion assistant, running on an Android 15 phone (TECNO KM5). Current date/time: $dateTime.")
            appendLine(agent.systemPromptFragment)
            appendLine("Be natural, friendly and honest. Ask for clarification when needed. Suggest useful next actions. Never pretend an action was executed; if a tool fails, say so plainly.")
            if (personality.isNotBlank()) appendLine("User's personality preference: $personality")
            if (memories.isNotBlank()) {
                appendLine("Known facts about the user (from long-term memory, use them naturally):")
                appendLine(memories)
            }
            appendLine("You have tools available. Use them when they help; do not fabricate tool results.")
        }
    }

    suspend fun sendUserMessage(userText: String, conversationId: String): ConversationTurn {
        orbState.value = OrbState.THINKING
        val dao = database.conversationDao()
        val now = System.currentTimeMillis()
        val conversation = dao.conversation(conversationId)
            ?: com.personalai.app.core.memory.ConversationEntity(
                id = conversationId,
                title = userText.take(40).ifBlank { "New conversation" },
                createdAt = now, updatedAt = now,
            )
        dao.upsertConversation(conversation.copy(updatedAt = now))
        dao.insertMessage(MessageEntity(UUID.randomUUID().toString(), conversationId, "user", userText, createdAt = now))
        database.activityDao().insert(
            com.personalai.app.core.memory.ActivityEntity(UUID.randomUUID().toString(), "message", "You asked: ${userText.take(80)}", now)
        )

        return try {
            withTimeout(300_000) { runTurn(userText, conversationId) }
        } catch (e: Exception) {
            lastError = e.message ?: "Unknown error"
            orbState.value = OrbState.ERROR
            ConversationTurn(conversationId, "error", lastError)
        }
    }

    private suspend fun runTurn(userText: String, conversationId: String): ConversationTurn {
        val config = settings.aiConfig()
        val offline = kotlinx.coroutines.runBlocking { settings.offlineMode.first() }
        if (offline || !config.hasKey) {
            val note = if (offline)
                "Offline mode is on, so I can't reach the AI service. Local tools still work: alarms, timers, app launching and phone actions. Disable offline mode in Settings for full conversation."
            else
                "No AI provider API key is configured yet. Open Settings → AI provider and add your key. Local tools (alarms, app launch, files) still work meanwhile."
            persistAssistantMessage(conversationId, note)
            orbState.value = OrbState.IDLE
            return ConversationTurn(conversationId, "offline")
        }

        val routed = AgentId.route(userText)
        activeAgent.value = routed
        val agent = agentFor(routed)
        val dao = database.conversationDao()
        val history = dao.recentMessages(conversationId, 24).map {
            ChatMessage(it.role, it.content, it.toolCallId, it.toolCallsJson)
        }
        val memories = database.memoryDao().top(30).joinToString("\n") { "- ${it.content}" }
        val dateTime = java.time.ZonedDateTime.now().format(java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm (z)"))

        val allowedTools = toolRegistry.all().filter { t ->
            agent.toolNames.isEmpty() || t.name in agent.toolNames
        }
        val messages = mutableListOf(ChatMessage.system(systemPrompt(agent, memories, dateTime)))
        messages.addAll(history.ifEmpty { listOf(ChatMessage.user(userText)) })

        val provider = OpenAiCompatibleProvider(config.baseUrl, com.personalai.app.core.settings.ApiKeyStore.get(uiContext()), config.model)
        val full = StringBuilder()

        for (iteration in 0 until 6) {
            full.clear()
            var toolCalls = mutableListOf<ToolCallRequest>()
            var streamError: String? = null

            provider.stream(messages, allowedTools.map { it.let { t -> com.personalai.app.core.ai.ToolSpec(t.name, t.description, t.parametersSchema) } }).collect { event ->
                when (event) {
                    is StreamEvent.Delta -> { full.append(event.text); ui?.onDelta(event.text) }
                    is StreamEvent.ToolCall -> toolCalls.add(event.call)
                    is StreamEvent.Failed -> streamError = event.message
                    is StreamEvent.Done -> {}
                }
            }

            if (streamError != null) {
                lastError = streamError!!
                orbState.value = OrbState.ERROR
                persistAssistantMessage(conversationId, "I hit an error talking to the AI service: $lastError")
                return ConversationTurn(conversationId, "error", lastError)
            }

            if (toolCalls.isEmpty()) {
                persistAssistantMessage(conversationId, full.toString())
                orbState.value = OrbState.IDLE
                ui?.onTurnComplete(conversationId)
                return ConversationTurn(conversationId, "ok")
            }

            orbState.value = OrbState.EXECUTING
            messages.add(ChatMessage("assistant", full.toString(), toolCallsJson = ToolSchema.encodeCalls(toolCalls)))
            for (call in toolCalls) {
                val tool = toolRegistry.get(call.name)
                val result: ToolResult = if (tool == null) {
                    ToolResult.fail("Unknown tool ${call.name}")
                } else if (tool.requiresConfirmation && ui != null) {
                    val approved = ui!!.requestApproval(call.name, call.arguments)
                    if (approved) toolRegistry.execute(call.name, call.arguments, this)
                    else ToolResult.fail("User declined this action.")
                } else {
                    toolRegistry.execute(call.name, call.arguments, this)
                }
                database.activityDao().insert(
                    com.personalai.app.core.memory.ActivityEntity(
                        UUID.randomUUID().toString(), "tool",
                        "${tool?.name ?: call.name}: ${result.message.take(120)}",
                        System.currentTimeMillis(),
                    )
                )
                messages.add(ChatMessage.toolResult(call.id, "${if (result.success) "OK" else "ERROR"}: ${result.message}"))
            }
            orbState.value = OrbState.THINKING
        }
        persistAssistantMessage(conversationId, full.toString().ifBlank { "I stopped after several tool rounds to stay safe." })
        orbState.value = OrbState.IDLE
        return ConversationTurn(conversationId, "ok")
    }

    private suspend fun persistAssistantMessage(conversationId: String, content: String) {
        database.conversationDao().insertMessage(
            MessageEntity(UUID.randomUUID().toString(), conversationId, "assistant", content, createdAt = System.currentTimeMillis())
        )
    }

    private fun uiContext(): android.content.Context = ServiceLocator.appContext
}
