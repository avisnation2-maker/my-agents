package com.personalai.app

import com.personalai.app.core.ai.ToolCallRequest
import com.personalai.app.core.ai.ToolSchema
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ToolSchemaTest {
    @Test
    fun `encode and decode tool calls round trip`() {
        val calls = listOf(ToolCallRequest("call_1", "open_app", """{"app":"WhatsApp"}"""))
        val encoded = ToolSchema.encodeCalls(calls)
        val decoded = ToolSchema.decodeCalls(encoded)
        assertEquals(1, decoded.size)
        assertEquals("open_app", decoded[0].name)
        assertEquals("""{"app":"WhatsApp"}""", decoded[0].arguments)
    }

    @Test
    fun `decode handles garbage`() {
        assertTrue(ToolSchema.decodeCalls(null).isEmpty())
        assertTrue(ToolSchema.decodeCalls("").isEmpty())
        assertTrue(ToolSchema.decodeCalls("not json").isEmpty())
    }
}
