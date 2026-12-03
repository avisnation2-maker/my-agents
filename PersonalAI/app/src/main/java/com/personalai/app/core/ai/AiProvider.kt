package com.personalai.app.core.ai

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.flowOn
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.add
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

interface AiProvider {
    fun stream(messages: List<ChatMessage>, tools: List<ToolSpec>): Flow<StreamEvent>
}

class OpenAiCompatibleProvider(
    private val baseUrl: String,
    private val apiKey: String,
    private val model: String,
    private val client: OkHttpClient = defaultClient(),
) : AiProvider {

    companion object {
        fun defaultClient() = OkHttpClient.Builder()
            .connectTimeout(20, TimeUnit.SECONDS)
            .readTimeout(180, TimeUnit.SECONDS)
            .writeTimeout(30, TimeUnit.SECONDS)
            .build()

        private val json = Json { ignoreUnknownKeys = true }

        fun normalizeBaseUrl(raw: String): String = raw.trim().trimEnd('/').let {
            if (it.endsWith("/chat/completions")) it.substringBeforeLast("/chat/completions") else it
        }
    }

    private fun requestBody(messages: List<ChatMessage>, tools: List<ToolSpec>): String {
        val msgs = buildJsonArray {
            messages.forEach { m ->
                add(buildJsonObject {
                    put("role", m.role)
                    put("content", m.content)
                    if (m.role == "assistant" && m.toolCallsJson != null) {
                        val calls = ToolSchema.decodeCalls(m.toolCallsJson)
                        if (calls.isNotEmpty()) {
                            put("tool_calls", buildJsonArray {
                                calls.forEach { c ->
                                    add(buildJsonObject {
                                        put("id", c.id)
                                        put("type", "function")
                                        putJsonObject("function") {
                                            put("name", c.name)
                                            put("arguments", c.arguments)
                                        }
                                    })
                                }
                            })
                        }
                    }
                    if (m.role == "tool") put("tool_call_id", m.toolCallId ?: "")
                })
            }
        }
        val root = buildJsonObject {
            put("model", model)
            put("stream", true)
            put("messages", msgs)
            if (tools.isNotEmpty()) {
                put("tools", buildJsonArray {
                    tools.forEach { t ->
                        add(buildJsonObject {
                            put("type", "function")
                            putJsonObject("function") {
                                put("name", t.name)
                                put("description", t.description)
                                put("parameters", Json.parseToJsonElement(t.parametersSchema))
                            }
                        })
                    }
                })
            }
        }
        return root.toString()
    }

    override fun stream(messages: List<ChatMessage>, tools: List<ToolSpec>): Flow<StreamEvent> = callbackFlow {
        val url = normalizeBaseUrl(baseUrl) + "/chat/completions"
        val body = requestBody(messages, tools).toRequestBody("application/json".toMediaType())
        val request = Request.Builder()
            .url(url)
            .header("Authorization", "Bearer $apiKey")
            .header("Accept", "text/event-stream")
            .post(body)
            .build()

        val call = client.newCall(request)
        val thread = Thread {
            try {
                call.execute().use { response ->
                    if (!response.isSuccessful) {
                        val err = response.body?.string().orEmpty().take(400)
                        trySend(StreamEvent.Failed("HTTP ${response.code}: $err"))
                        return@use
                    }
                    val source = response.body?.source() ?: run {
                        trySend(StreamEvent.Failed("Empty response body"))
                        return@use
                    }
                    val toolCalls = mutableListOf<ToolCallRequest>()
                    var finish: String? = null
                    while (!source.exhausted() && !isClosedForSend) {
                        val line = source.readUtf8LineStrict()
                        if (!line.startsWith("data:")) continue
                        val payload = line.removePrefix("data:").trim()
                        if (payload == "[DONE]") break
                        val chunk = runCatching { json.parseToJsonElement(payload).jsonObject }.getOrNull() ?: continue
                        finish = chunk["choices"]?.jsonArray?.firstOrNull()?.jsonObject?.get("finish_reason")
                            ?.let { if (it is JsonNull) null else it.jsonPrimitive.content } ?: finish
                        val delta = chunk["choices"]?.jsonArray?.firstOrNull()?.jsonObject?.get("delta")?.jsonObject ?: continue
                        delta["content"]?.jsonPrimitive?.content?.let { text ->
                            if (text.isNotEmpty()) trySend(StreamEvent.Delta(text))
                        }
                        delta["tool_calls"]?.jsonArray?.forEach { el ->
                            val tc = el.jsonObject
                            val idx = tc["index"]?.jsonPrimitive?.content?.toIntOrNull() ?: 0
                            val fn = tc["function"]?.jsonObject
                            val existing = toolCalls.getOrNull(idx)
                            val newCall = ToolCallRequest(
                                id = tc["id"]?.jsonPrimitive?.content ?: existing?.id ?: "",
                                name = (fn?.get("name")?.jsonPrimitive?.content ?: "").ifEmpty { existing?.name ?: "" },
                                arguments = (existing?.arguments ?: "") + (fn?.get("arguments")?.jsonPrimitive?.content ?: ""),
                            )
                            if (idx >= toolCalls.size) toolCalls.add(newCall) else toolCalls[idx] = newCall
                        }
                    }
                    toolCalls.filter { it.name.isNotBlank() }.forEach { trySend(StreamEvent.ToolCall(it)) }
                    trySend(StreamEvent.Done(finish))
                }
            } catch (e: Exception) {
                if (!isClosedForSend) trySend(StreamEvent.Failed(e.message ?: "Network error"))
            } finally {
                close()
            }
        }
        thread.isDaemon = true
        thread.start()
        awaitClose { call.cancel() }
    }.flowOn(Dispatchers.IO)
}
