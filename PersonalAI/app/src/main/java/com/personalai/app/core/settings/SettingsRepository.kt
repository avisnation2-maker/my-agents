package com.personalai.app.core.settings

import android.content.Context
import android.content.SharedPreferences
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.floatPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64

private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "settings")

data class AiConfig(val baseUrl: String, val model: String, val hasKey: Boolean)

class SettingsRepository(private val context: Context) {
    private object Keys {
        val providerUrl = stringPreferencesKey("provider_url")
        val model = stringPreferencesKey("model")
        val ttsEnabled = booleanPreferencesKey("tts_enabled")
        val ttsRate = floatPreferencesKey("tts_rate")
        val continuousVoice = booleanPreferencesKey("continuous_voice")
        val searchProvider = stringPreferencesKey("search_provider")
        val offlineMode = booleanPreferencesKey("offline_mode")
        val personality = stringPreferencesKey("personality")
        val dataSaver = booleanPreferencesKey("data_saver")
    }

    companion object {
        const val DEFAULT_PROVIDER = "https://api.openai.com/v1"
        const val DEFAULT_MODEL = "gpt-4o-mini"
        const val DEFAULT_SEARCH = "https://html.duckduckgo.com/html/?q="
    }

    val providerUrl: Flow<String> = context.dataStore.data.map { it[Keys.providerUrl] ?: DEFAULT_PROVIDER }
    val model: Flow<String> = context.dataStore.data.map { it[Keys.model] ?: DEFAULT_MODEL }
    val ttsEnabled: Flow<Boolean> = context.dataStore.data.map { it[Keys.ttsEnabled] ?: true }
    val ttsRate: Flow<Float> = context.dataStore.data.map { it[Keys.ttsRate] ?: 1.0f }
    val continuousVoice: Flow<Boolean> = context.dataStore.data.map { it[Keys.continuousVoice] ?: false }
    val searchProvider: Flow<String> = context.dataStore.data.map { it[Keys.searchProvider] ?: DEFAULT_SEARCH }
    val offlineMode: Flow<Boolean> = context.dataStore.data.map { it[Keys.offlineMode] ?: false }
    val personality: Flow<String> = context.dataStore.data.map { it[Keys.personality] ?: "" }
    val dataSaver: Flow<Boolean> = context.dataStore.data.map { it[Keys.dataSaver] ?: false }

    suspend fun setProviderUrl(url: String) = context.dataStore.edit { it[Keys.providerUrl] = url }
    suspend fun setModel(model: String) = context.dataStore.edit { it[Keys.model] = model }
    suspend fun setTtsEnabled(value: Boolean) = context.dataStore.edit { it[Keys.ttsEnabled] = value }
    suspend fun setTtsRate(value: Float) = context.dataStore.edit { it[Keys.ttsRate] = value }
    suspend fun setContinuousVoice(value: Boolean) = context.dataStore.edit { it[Keys.continuousVoice] = value }
    suspend fun setSearchProvider(value: String) = context.dataStore.edit { it[Keys.searchProvider] = value }
    suspend fun setOfflineMode(value: Boolean) = context.dataStore.edit { it[Keys.offlineMode] = value }
    suspend fun setPersonality(value: String) = context.dataStore.edit { it[Keys.personality] = value }
    suspend fun setDataSaver(value: Boolean) = context.dataStore.edit { it[Keys.dataSaver] = value }

    suspend fun aiConfig(): AiConfig = AiConfig(
        baseUrl = providerUrl.first(),
        model = model.first(),
        hasKey = ApiKeyStore.get(context).isNotBlank(),
    )
}

object ApiKeyStore {
    private const val FILE = "personal_ai_secure"
    private const val KEY = "provider_api_key"
    private const val ANDROID_KEYSTORE = "AndroidKeyStore"
    private const val KEY_ALIAS = "personal_ai_master"
    private const val TRANSFORM = "AES/GCM/NoPadding"

    private fun masterKey(): SecretKey {
        val ks = java.security.KeyStore.getInstance(ANDROID_KEYSTORE).apply { load(null) }
        (ks.getKey(KEY_ALIAS, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE)
        generator.init(
            KeyGenParameterSpec.Builder(KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        return generator.generateKey()
    }

    private fun prefs(context: Context): SharedPreferences =
        context.getSharedPreferences(FILE, Context.MODE_PRIVATE)

    fun get(context: Context): String {
        val stored = prefs(context).getString(KEY, null) ?: return ""
        return runCatching {
            val parts = stored.split(":")
            val iv = Base64.decode(parts[0], Base64.NO_WRAP)
            val data = Base64.decode(parts[1], Base64.NO_WRAP)
            val cipher = Cipher.getInstance(TRANSFORM)
            cipher.init(Cipher.DECRYPT_MODE, masterKey(), GCMParameterSpec(128, iv))
            String(cipher.doFinal(data), Charsets.UTF_8)
        }.getOrDefault("")
    }

    fun set(context: Context, value: String) {
        val editor = prefs(context).edit()
        if (value.isBlank()) {
            editor.remove(KEY).apply()
            return
        }
        runCatching {
            val cipher = Cipher.getInstance(TRANSFORM)
            cipher.init(Cipher.ENCRYPT_MODE, masterKey())
            val iv = Base64.encodeToString(cipher.iv, Base64.NO_WRAP)
            val data = Base64.encodeToString(cipher.doFinal(value.toByteArray(Charsets.UTF_8)), Base64.NO_WRAP)
            editor.putString(KEY, "$iv:$data").apply()
        }
    }
}
