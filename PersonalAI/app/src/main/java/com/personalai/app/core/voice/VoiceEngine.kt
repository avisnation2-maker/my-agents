package com.personalai.app.core.voice

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.Locale

class VoiceEngine(private val context: Context) {

    private val _state = MutableStateFlow(OrbState.IDLE)
    val state: StateFlow<OrbState> = _state

    private val _lastHeard = MutableStateFlow("")
    val lastHeard: StateFlow<String> = _lastHeard

    private val _error = MutableStateFlow("")
    val error: StateFlow<String> = _error

    var onFinalSpeech: ((String) -> Unit)? = null
    var continuous: Boolean = false

    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private var ttsRate = 1.0f

    fun setTtsRate(rate: Float) { ttsRate = rate.coerceIn(0.5f, 2.0f) }

    fun isRecognitionAvailable(): Boolean = SpeechRecognizer.isRecognitionAvailable(context)

    fun initTts(onReady: (Boolean) -> Unit = {}) {
        if (tts != null) { onReady(ttsReady); return }
        tts = TextToSpeech(context) { status ->
            ttsReady = status == TextToSpeech.SUCCESS
            if (ttsReady) {
                tts?.language = Locale.getDefault()
                tts?.setSpeechRate(ttsRate)
                tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) { _state.value = OrbState.SPEAKING }
                    override fun onDone(utteranceId: String?) {
                        _state.value = if (continuous) OrbState.LISTENING else OrbState.IDLE
                    }
                    @Deprecated("Deprecated in Java")
                    override fun onError(utteranceId: String?) {
                        _state.value = OrbState.IDLE
                    }
                })
            }
            onReady(ttsReady)
        }
    }

    fun speak(text: String, interrupt: Boolean = true) {
        if (!ttsReady) { initTts { ready -> if (ready) speak(text, interrupt) }; return }
        if (interrupt) tts?.stop()
        val queue = if (interrupt) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD
        tts?.setSpeechRate(ttsRate)
        tts?.speak(text, queue, Bundle.EMPTY, "victor-${System.currentTimeMillis()}")
    }

    fun stopSpeaking() {
        tts?.stop()
        _state.value = if (continuous) OrbState.LISTENING else OrbState.IDLE
    }

    fun startListening() {
        if (!SpeechRecognizer.isRecognitionAvailable(context)) {
            _error.value = "Speech recognition is not available on this device."
            _state.value = OrbState.ERROR
            return
        }
        stopListeningInternal()
        val sr = SpeechRecognizer.createSpeechRecognizer(context)
        recognizer = sr
        sr.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {
                _state.value = OrbState.LISTENING
                _error.value = ""
            }
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() { _state.value = OrbState.THINKING }
            override fun onError(error: Int) {
                _error.value = when (error) {
                    SpeechRecognizer.ERROR_NO_MATCH -> "I didn't catch that. Try again."
                    SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "No speech detected."
                    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Microphone permission is required."
                    else -> "Speech recognition error $error."
                }
                _state.value = if (_error.value.isNotBlank() && error != SpeechRecognizer.ERROR_NO_MATCH && error != SpeechRecognizer.ERROR_SPEECH_TIMEOUT) OrbState.ERROR else OrbState.IDLE
            }
            override fun onResults(results: Bundle?) {
                val text = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull().orEmpty()
                if (text.isNotBlank()) {
                    _lastHeard.value = text
                    onFinalSpeech?.invoke(text)
                } else {
                    _state.value = OrbState.IDLE
                }
            }
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
        }
        _state.value = OrbState.LISTENING
        sr.startListening(intent)
    }

    private fun stopListeningInternal() {
        recognizer?.destroy()
        recognizer = null
    }

    fun stopListening() {
        stopListeningInternal()
        if (_state.value == OrbState.LISTENING) _state.value = OrbState.IDLE
    }

    fun reset() {
        if (_state.value == OrbState.ERROR) _state.value = OrbState.IDLE
    }

    fun shutdown() {
        stopListeningInternal()
        tts?.shutdown()
        tts = null
        ttsReady = false
    }
}
