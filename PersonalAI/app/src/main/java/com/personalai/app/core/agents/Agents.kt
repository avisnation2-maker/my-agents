package com.personalai.app.core.agents

enum class AgentId {
    PERSONAL, CODING, RESEARCH, PHONE, FILES, VOICE, MEMORY, SCHEDULING, BROWSER, PLANNING;

    companion object {
        fun route(userText: String): AgentId {
            val t = userText.lowercase()
            return when {
                listOf("code", "function", "bug", "compile", "gradle", "kotlin", "python", "refactor", "git ", "debug").any { it in t } -> CODING
                listOf("search", "research", "look up", "find information", "latest news", "compare").any { it in t } -> RESEARCH
                listOf("open app", "launch", "tap", "scroll", "settings app", "turn on wifi", "draft a message", "sms", "text message").any { it in t } -> PHONE
                listOf("file", "document", "pdf", "docx", "csv", "spreadsheet").any { it in t } -> FILES
                listOf("remember", "memory", "forget").any { it in t } -> MEMORY
                listOf("remind", "schedule", "call me", "tomorrow", "every morning", "alarm").any { it in t } -> SCHEDULING
                else -> PERSONAL
            }
        }
    }
}

data class AgentInfo(
    val id: AgentId,
    val title: String,
    val systemPromptFragment: String,
    val toolNames: List<String>,
)
