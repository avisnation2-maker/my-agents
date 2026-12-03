package com.personalai.app.core.ai

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put

@Serializable
data class ToolSpec(
    val name: String,
    val description: String,
    val parametersSchema: String,
)

@Serializable
data class ToolCallRequest(val id: String, val name: String, val arguments: String)

@Serializable
data class ChatMessage(
    val role: String,
    val content: String,
    val toolCallId: String? = null,
    val toolCallsJson: String? = null,
) {
    companion object {
        fun system(text: String) = ChatMessage("system", text)
        fun user(text: String) = ChatMessage("user", text)
        fun assistant(text: String) = ChatMessage("assistant", text)
        fun toolResult(callId: String, text: String) = ChatMessage("tool", text, toolCallId = callId)
    }
}

sealed interface StreamEvent {
    data class Delta(val text: String) : StreamEvent
    data class ToolCall(val call: ToolCallRequest) : StreamEvent
    data class Done(val finishReason: String?) : StreamEvent
    data class Failed(val message: String) : StreamEvent
}

object ToolSchema {
    fun encodeCalls(calls: List<ToolCallRequest>): String {
        val arr = JsonArray(calls.map {
            buildJsonObject {
                put("id", it.id)
                put("name", it.name)
                put("arguments", it.arguments)
            }
        })
        return arr.toString()
    }

    fun decodeCalls(json: String?): List<ToolCallRequest> {
        if (json.isNullOrBlank()) return emptyList()
        return runCatching {
            kotlinx.serialization.json.Json.parseToJsonElement(json).jsonArray.map { el ->
                val o = el.jsonObject
                ToolCallRequest(
                    id = o["id"]?.jsonPrimitive?.content ?: "",
                    name = o["name"]?.jsonPrimitive?.content ?: "",
                    arguments = o["arguments"]?.jsonPrimitive?.content ?: "{}",
                )
            }
        }.getOrDefault(emptyList())
    }
}
