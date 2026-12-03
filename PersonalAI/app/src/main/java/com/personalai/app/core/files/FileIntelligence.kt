package com.personalai.app.core.files

import android.content.Context
import android.graphics.BitmapFactory
import android.graphics.pdf.PdfRenderer
import android.net.Uri
import android.provider.OpenableColumns
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.text.PDFTextStripper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.InputStream
import java.util.zip.ZipInputStream

data class FileInfo(val name: String, val size: Long, val mime: String, val kind: DocKind)

enum class DocKind { TEXT, PDF, DOCX, CSV, JSON, ZIP, IMAGE, OTHER }

class FileIntelligence(private val context: Context) {

    companion object {
        private var pdfBoxReady = false
        fun initPdfBox(context: Context) {
            if (!pdfBoxReady) {
                PDFBoxResourceLoader.init(context.applicationContext)
                pdfBoxReady = true
            }
        }

        fun kindOf(name: String, mime: String): DocKind {
            val lower = name.lowercase()
            return when {
                mime == "application/pdf" || lower.endsWith(".pdf") -> DocKind.PDF
                lower.endsWith(".docx") -> DocKind.DOCX
                lower.endsWith(".csv") || lower.endsWith(".tsv") -> DocKind.CSV
                lower.endsWith(".json") || mime.contains("json") -> DocKind.JSON
                lower.endsWith(".zip") || mime.contains("zip") -> DocKind.ZIP
                mime.startsWith("image/") -> DocKind.IMAGE
                lower.endsWith(".md") || lower.endsWith(".txt") || lower.endsWith(".log") ||
                    mime.startsWith("text/") -> DocKind.TEXT
                else -> DocKind.OTHER
            }
        }
    }

    suspend fun info(uri: Uri): FileInfo = withContext(Dispatchers.IO) {
        var name = "file"
        var size = 0L
        context.contentResolver.query(uri, null, null, null, null)?.use { cursor ->
            val nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            val sizeIdx = cursor.getColumnIndex(OpenableColumns.SIZE)
            if (cursor.moveToFirst()) {
                if (nameIdx >= 0) name = cursor.getString(nameIdx) ?: name
                if (sizeIdx >= 0) size = cursor.getLong(sizeIdx)
            }
        }
        val mime = context.contentResolver.getType(uri) ?: "application/octet-stream"
        FileInfo(name, size, mime, kindOf(name, mime))
    }

    suspend fun readText(uri: Uri, maxChars: Int = 20000): String = withContext(Dispatchers.IO) {
        val info = info(uri)
        when (info.kind) {
            DocKind.PDF -> extractPdfText(uri, maxChars)
            DocKind.DOCX -> extractDocxText(uri, maxChars)
            DocKind.ZIP -> listZip(uri)
            DocKind.IMAGE -> describeImage(uri, info)
            else -> {
                val raw = context.contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: return@withContext ""
                if (raw.size > 4_000_000) return@withContext "File too large for direct reading (${raw.size} bytes)."
                val text = raw.toString(Charsets.UTF_8)
                if (info.kind == DocKind.CSV) summarizeCsv(text).take(maxChars) else text.take(maxChars)
            }
        }
    }

    private fun extractPdfText(uri: Uri, maxChars: Int): String = runCatching {
        initPdfBox(context)
        context.contentResolver.openInputStream(uri)?.use { input ->
            PDDocument.load(input).use { doc ->
                PDFTextStripper().getText(doc).take(maxChars)
            }
        } ?: "Cannot open PDF."
    }.getOrElse {
        it.message ?: "PDF extraction failed"
    }

    private fun extractDocxText(uri: Uri, maxChars: Int): String = runCatching {
        context.contentResolver.openInputStream(uri)?.use { input ->
            extractDocxFromStream(input).take(maxChars)
        } ?: "Cannot open DOCX."
    }.getOrElse { it.message ?: "DOCX extraction failed" }

    private fun extractDocxFromStream(input: InputStream): String {
        val zis = ZipInputStream(input.buffered())
        var entry = zis.nextEntry
        while (entry != null) {
            if (entry.name == "word/document.xml") {
                val xml = zis.readBytes().toString(Charsets.UTF_8)
                zis.closeEntry()
                return xml
                    .replace("</w:p>", "\n")
                    .replace(Regex("<[^>]+>"), "")
                    .replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
            }
            zis.closeEntry()
            entry = zis.nextEntry
        }
        return "No document body found in DOCX."
    }

    private fun listZip(uri: Uri): String = runCatching {
        val entries = mutableListOf<String>()
        context.contentResolver.openInputStream(uri)?.use { input ->
            ZipInputStream(input.buffered()).use { zis ->
                var entry = zis.nextEntry
                while (entry != null && entries.size < 200) {
                    entries.add("${entry.name} (${entry.size} bytes)")
                    entry = zis.nextEntry
                }
            }
        }
        "ZIP contents:\n" + entries.joinToString("\n")
    }.getOrElse { it.message ?: "ZIP listing failed" }

    private fun describeImage(uri: Uri, info: FileInfo): String = runCatching {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        "Image: ${info.name}, ${info.size} bytes, ${bounds.outWidth}x${bounds.outHeight}px, format ${bounds.outMimeType ?: "unknown"}"
    }.getOrElse { it.message ?: "Image inspection failed" }

    private fun summarizeCsv(text: String): String {
        val lines = text.lines().filter { it.isNotBlank() }
        if (lines.isEmpty()) return ""
        val header = lines.first()
        val rows = lines.size - 1
        val cols = header.split(",").mapIndexed { i, h -> "${i + 1}. ${h.trim()}" }
        return "CSV with $rows rows. Columns:\n" + cols.joinToString("\n") +
            "\n\nFirst rows:\n" + lines.drop(1).take(5).joinToString("\n")
    }
}
