package com.personalai.app.core.tools

import com.personalai.app.core.memory.AppDatabase
import com.personalai.app.core.memory.MemoryEntity
import com.personalai.app.core.memory.ScheduledTaskEntity
import com.personalai.app.core.scheduling.ScheduleParser
import com.personalai.app.core.scheduling.TaskScheduler
import com.personalai.app.core.web.WebResearch
import kotlinx.serialization.json.JsonObject
import java.util.UUID

class WebSearchTool(private val web: WebResearch, private val endpoint: suspend () -> String) : Tool {
    override val name = "web_search"
    override val description = "Search the web. Returns a list of results with title, URL and snippet."
    override val parametersSchema = """{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val query = Args.str(args, "query")
        if (query.isBlank()) return ToolResult.fail("Empty query.")
        context.reportStatus("Searching the web for \"$query\"…")
        val results = web.search(query, endpoint())
        if (results.isEmpty()) return ToolResult.fail("No results (or the search provider is unreachable).")
        return ToolResult.ok(results.mapIndexed { i, r -> "${i + 1}. ${r.title}\n   ${r.url}\n   ${r.snippet}" }.joinToString("\n"))
    }
}

class ReadPageTool(private val web: WebResearch) : Tool {
    override val name = "read_page"
    override val description = "Fetch a web page and return its readable text content."
    override val parametersSchema = """{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val url = Args.str(args, "url")
        if (!url.startsWith("http")) return ToolResult.fail("Invalid URL.")
        context.reportStatus("Reading $url…")
        val text = web.fetchPageText(url) ?: return ToolResult.fail("Could not fetch the page.")
        return ToolResult.ok(text)
    }
}

class RememberFactTool(private val db: AppDatabase) : Tool {
    override val name = "remember_fact"
    override val description = "Store an important, user-approved fact in long-term memory (never secrets, PINs or passwords)."
    override val parametersSchema = """{"type":"object","properties":{"content":{"type":"string"},"category":{"type":"string"}},"required":["content"]}"""
    override val riskLevel = RiskLevel.SENSITIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val content = Args.str(args, "content")
        if (content.isBlank()) return ToolResult.fail("Empty memory.")
        val forbidden = listOf("password", "pin", "otp", "cvv", "credit card", "banking")
        if (forbidden.any { content.lowercase().contains(it) }) {
            return ToolResult.fail("Refusing to store secret-like information in memory.")
        }
        db.memoryDao().upsert(MemoryEntity(UUID.randomUUID().toString(), content, Args.str(args, "category", "fact"), createdAt = System.currentTimeMillis()))
        return ToolResult.ok("Stored in memory: $content")
    }
}

class RecallMemoriesTool(private val db: AppDatabase) : Tool {
    override val name = "recall_memories"
    override val description = "Search long-term memory for facts matching a query."
    override val parametersSchema = """{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val query = Args.str(args, "query")
        val results = if (query.isBlank()) db.memoryDao().top(10) else db.memoryDao().search(query)
        if (results.isEmpty()) return ToolResult.ok("No memories found.")
        return ToolResult.ok(results.joinToString("\n") { "- ${it.content}" })
    }
}

class ScheduleTaskTool(private val scheduler: TaskScheduler, private val db: AppDatabase) : Tool {
    override val name = "schedule_task"
    override val description = "Schedule a reminder or a voice-call session. Pass the full user phrase in 'text' (e.g. 'Call me tomorrow at 8 AM to discuss the project'). kind: 'call' for a voice session, 'reminder' otherwise."
    override val parametersSchema = """{"type":"object","properties":{"text":{"type":"string"},"kind":{"type":"string","enum":["reminder","call"]}},"required":["text"]}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val text = Args.str(args, "text")
        val kind = Args.str(args, "kind", "reminder")
        val parsed = ScheduleParser.parse(text) ?: return ToolResult.fail("Could not understand the time in '$text'. Ask the user for a clear time.")
        val task = ScheduledTaskEntity(
            id = UUID.randomUUID().toString(),
            title = parsed.title,
            kind = kind,
            triggerAt = parsed.triggerAt,
            repeatMinutes = parsed.repeatMinutes,
            createdAt = System.currentTimeMillis(),
        )
        val ok = scheduler.schedule(task)
        val when_ = java.time.Instant.ofEpochMilli(parsed.triggerAt).toString()
        return if (ok) ToolResult.ok("Scheduled '${task.title}' ${if (kind == "call") "voice session" else "reminder"} at $when_${if (parsed.repeatMinutes > 0) ", repeating" else ""}.")
        else ToolResult.fail("Saved the task but the system denied an exact alarm. Ask the user to allow 'Alarms & reminders' for Personal AI.")
    }
}

class ListTasksTool(private val db: AppDatabase) : Tool {
    override val name = "list_tasks"
    override val description = "List active scheduled tasks."
    override val parametersSchema = """{"type":"object","properties":{}}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val tasks = db.scheduledTaskDao().activeOnce()
        if (tasks.isEmpty()) return ToolResult.ok("No scheduled tasks.")
        return ToolResult.ok(tasks.joinToString("\n") { "- ${it.title} [${it.kind}] at ${java.time.Instant.ofEpochMilli(it.triggerAt)}" })
    }
}

class CancelTaskTool(private val scheduler: TaskScheduler, private val db: AppDatabase) : Tool {
    override val name = "cancel_task"
    override val description = "Cancel a scheduled task by title match or id."
    override val parametersSchema = """{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}"""
    override val riskLevel = RiskLevel.DESTRUCTIVE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        val query = Args.str(args, "query").lowercase()
        val tasks = db.scheduledTaskDao().activeOnce().filter { it.title.lowercase().contains(query) || it.id == query }
        if (tasks.isEmpty()) return ToolResult.fail("No matching scheduled task.")
        tasks.forEach { scheduler.cancel(it.id) }
        return ToolResult.ok("Cancelled ${tasks.size} task(s).")
    }
}
