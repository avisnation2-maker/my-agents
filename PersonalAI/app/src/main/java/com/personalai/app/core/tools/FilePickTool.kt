package com.personalai.app.core.tools

import com.personalai.app.core.files.FileIntelligence
import kotlinx.serialization.json.JsonObject

class PickAndReadFileTool(private val files: FileIntelligence, private val pickFile: suspend () -> android.net.Uri?) : Tool {
    override val name = "pick_and_read_file"
    override val description = "Ask the user to pick a document, then read its content. Supports PDF, DOCX, TXT, Markdown, CSV, JSON, ZIP and images."
    override val parametersSchema = """{"type":"object","properties":{"question":{"type":"string"}}}"""
    override val riskLevel = RiskLevel.SAFE

    override suspend fun execute(args: JsonObject, context: ToolContext): ToolResult {
        context.reportStatus("Waiting for the user to pick a file…")
        val uri = pickFile() ?: return ToolResult.fail("The user did not pick a file.")
        context.reportStatus("Reading the document…")
        val text = files.readText(uri)
        if (text.isBlank()) return ToolResult.fail("The file appears to be empty or unreadable.")
        return ToolResult.ok("File content:\n$text")
    }
}
