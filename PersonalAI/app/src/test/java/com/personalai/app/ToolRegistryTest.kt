package com.personalai.app

import com.personalai.app.core.tools.Args
import com.personalai.app.core.tools.RiskLevel
import com.personalai.app.core.tools.Tool
import com.personalai.app.core.tools.ToolContext
import com.personalai.app.core.tools.ToolRegistry
import com.personalai.app.core.tools.ToolResult
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ToolRegistryTest {

    private class EchoTool : Tool {
        override val name = "echo"
        override val description = "Echoes input"
        override val parametersSchema = """{"type":"object","properties":{"text":{"type":"string"}}}"""
        override val riskLevel = RiskLevel.SAFE
        override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult =
            ToolResult.ok(Args.str(args, "text"))
    }

    private class ExplodingTool : Tool {
        override val name = "explode"
        override val description = "Always throws"
        override val parametersSchema = """{"type":"object"}"""
        override val riskLevel = RiskLevel.SAFE
        override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult =
            error("boom")
    }

    private val context = object : ToolContext {
        override fun reportStatus(text: String) {}
    }

    @Test
    fun `executes tool with parsed args`() = kotlinx.coroutines.test.runTest {
        val registry = ToolRegistry().apply { register(EchoTool()) }
        val args: JsonObject = buildJsonObject { put("text", "hello") }
        val result = registry.execute("echo", args.toString(), context)
        assertTrue(result.success)
        assertEquals("hello", result.message)
    }

    @Test
    fun `unknown tool fails gracefully`() = kotlinx.coroutines.test.runTest {
        val registry = ToolRegistry()
        val result = registry.execute("nope", "{}", context)
        assertFalse(result.success)
    }

    @Test
    fun `tool exceptions become failures`() = kotlinx.coroutines.test.runTest {
        val registry = ToolRegistry().apply { register(ExplodingTool()) }
        val result = registry.execute("explode", "{}", context)
        assertFalse(result.success)
        assertTrue(result.message.contains("boom"))
    }

    @Test
    fun `destructive tools require confirmation`() {
        val tool = object : Tool {
            override val name = "wipe"
            override val description = ""
            override val parametersSchema = "{}"
            override val riskLevel = RiskLevel.DESTRUCTIVE
            override suspend fun execute(args: JsonObject, context: ToolContext) = ToolResult.ok("")
        }
        assertTrue(tool.requiresConfirmation)
    }
}
