package com.personalai.app.core.web

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

data class WebResult(val title: String, val url: String, val snippet: String)

class WebResearch(private val client: OkHttpClient = defaultClient()) {

    companion object {
        fun defaultClient() = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .followRedirects(true)
            .build()

        private val RESULTS_REGEX = Regex(
            pattern = """<a[^>]+class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>""",
            setOf(RegexOption.DOT_MATCHES_ALL),
        )
        private val SNIPPET_REGEX = Regex(
            pattern = """class="result__snippet"[^>]*>(.*?)</a>""",
            setOf(RegexOption.DOT_MATCHES_ALL),
        )

        fun stripTags(html: String): String = html
            .replace(Regex("<script.*?</script>", RegexOption.DOT_MATCHES_ALL), " ")
            .replace(Regex("<style.*?</style>", RegexOption.DOT_MATCHES_ALL), " ")
            .replace(Regex("<[^>]+>"), " ")
            .replace("&nbsp;", " ")
            .replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&quot;", "\"")
            .replace("&#x27;", "'")
            .replace(Regex("\\s+"), " ")
            .trim()
    }

    suspend fun search(query: String, endpoint: String, limit: Int = 6): List<WebResult> = withContext(Dispatchers.IO) {
        val url = endpoint + URLEncoder.encode(query, "UTF-8")
        val html = fetch(url) ?: return@withContext emptyList()
        val titles = RESULTS_REGEX.findAll(html).toList()
        val snippets = SNIPPET_REGEX.findAll(html).toList()
        titles.take(limit).mapIndexed { index, match ->
            WebResult(
                title = stripTags(match.groupValues[2]).take(140),
                url = decodeUrl(match.groupValues[1]),
                snippet = snippets.getOrNull(index)?.let { stripTags(it.groupValues[1]).take(300) } ?: "",
            )
        }.filter { it.url.startsWith("http") }
    }

    private fun decodeUrl(href: String): String {
        if (!href.contains("uddg=")) return href
        val encoded = href.substringAfter("uddg=").substringBefore("&")
        return runCatching { java.net.URLDecoder.decode(encoded, "UTF-8") }.getOrDefault(href)
    }

    suspend fun fetchPageText(url: String, maxChars: Int = 6000): String? = withContext(Dispatchers.IO) {
        val html = fetch(url) ?: return@withContext null
        stripTags(html).take(maxChars)
    }

    private fun fetch(url: String): String? = runCatching {
        val request = Request.Builder()
            .url(url)
            .header("User-Agent", "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 PersonalAI/1.0")
            .get()
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) null else response.body?.string()
        }
    }.getOrNull()
}
