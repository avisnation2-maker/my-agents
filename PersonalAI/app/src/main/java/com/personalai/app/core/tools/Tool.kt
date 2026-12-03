package com.personalai.app.core.tools

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonPrimitive

enum class RiskLevel { SAFE, SENSITIVE, DESTRUCTIVE }

data class ToolResult(val success: Boolean, val message: String) {
    companion object {
        fun ok(message: String) = ToolResult(true, message)
        fun fail(message: String) = ToolResult(false, message)
    }
}

interface ToolContext {
    fun reportStatus(text: String)
}

interface Tool {
    val name: String
    val description: String
    val parametersSchema: String
    val riskLevel: RiskLevel
    val requiresConfirmation: Boolean
        get() = riskLevel == RiskLevel.DESTRUCTIVE
    suspend fun execute(args: JsonObject, context: ToolContext): ToolResult
}

object Args {
    private val json = Json { ignoreUnknownKeys = true }
    fun str(args: JsonObject, key: String, default: String = ""): String =
        runCatching { args[key]?.jsonPrimitive?.content }.getOrNull() ?: default

    fun int(args: JsonObject, key: String, default: Int): Int =
        runCatching { args[key]?.jsonPrimitive?.content?.toIntOrNull() ?: default }.getOrDefault(default)

    fun long(args: JsonObject, key: String, default: Long): Long =
        runCatching { args[key]?.jsonPrimitive?.content?.toLongOrNull() ?: default }.getOrDefault(default)

    fun bool(args: JsonObject, key: String, default: Boolean): Boolean =
        runCatching { args[key]?.jsonPrimitive?.content?.toBooleanStrictOrNull() ?: default }.getOrDefault(default)
}

class ToolRegistry {
    private val tools = linkedMapOf<String, Tool>()

    fun register(tool: Tool) { tools[tool.name] = tool }
    fun unregister(name: String) { tools.remove(name) }
    fun all(): List<Tool> = tools.values.toList()
    fun get(name: String): Tool? = tools[name]

    fun specs(): List<com.personalai.app.core.ai.ToolSpec> = tools.values.map {
        com.personalai.app.core.ai.ToolSpec(it.name, it.description, it.parametersSchema)
    }

    suspend fun execute(name: String, argumentsJson: String, context: ToolContext): ToolResult {
        val tool = tools[name] ?: return ToolResult.fail("Unknown tool: $name")
        val args = runCatching { Json.parseToJsonElement(argumentsJson.ifBlank { "{}" }) as JsonObject }
            .getOrElse { return ToolResult.fail("Invalid arguments JSON: ${it.message}") }
        return runCatching { tool.execute(args, context) }
            .getOrElse { ToolResult.fail("Tool '${tool.name}' failed: ${it.message}") }
    }
}
