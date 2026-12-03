package com.personalai.app

import com.personalai.app.core.ai.OpenAiCompatibleProvider
import org.junit.Assert.assertEquals
import org.junit.Test

class ProviderUrlTest {
    @Test
    fun `normalizes base urls`() {
        assertEquals("https://api.openai.com/v1", OpenAiCompatibleProvider.normalizeBaseUrl("https://api.openai.com/v1"))
        assertEquals("https://api.openai.com/v1", OpenAiCompatibleProvider.normalizeBaseUrl("https://api.openai.com/v1/"))
        assertEquals("https://api.openai.com/v1", OpenAiCompatibleProvider.normalizeBaseUrl("https://api.openai.com/v1/chat/completions"))
        assertEquals("http://localhost:11434/v1", OpenAiCompatibleProvider.normalizeBaseUrl("http://localhost:11434/v1/ "))
    }
}
