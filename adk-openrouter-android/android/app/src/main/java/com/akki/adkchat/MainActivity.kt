package com.akki.adkchat

import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class MainActivity : AppCompatActivity() {

    // Emulator -> host machine is 10.0.2.2. On a real phone, use your
    // laptop's LAN IP, e.g. "http://192.168.1.5:8000"
    private val baseUrl = "http://192.168.0.108:8000"

    private val userId = "akki"
    private var sessionId: String? = null   // returned by the ADK backend

    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(120, TimeUnit.SECONDS)
        .build()

    private lateinit var chatLog: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var input: EditText

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        chatLog = findViewById(R.id.chatLog)
        scroll = findViewById(R.id.scroll)
        input = findViewById(R.id.input)
        val send: Button = findViewById(R.id.send)
        val newSession: Button = findViewById(R.id.newSession)

        send.setOnClickListener {
            val text = input.text.toString().trim()
            if (text.isNotEmpty()) {
                input.setText("")
                addBubble(text, isUser = true)
                sendMessage(text)
            }
        }

        // Demonstrates InMemorySessionService: dropping the session_id makes
        // the backend create a fresh session — the agent forgets everything.
        newSession.setOnClickListener {
            sessionId = null
            addBubble("— new session started (memory cleared) —", isUser = false, system = true)
        }
    }

    private fun sendMessage(text: String) {
        CoroutineScope(Dispatchers.IO).launch {
            try {
                val payload = JSONObject().apply {
                    put("user_id", userId)
                    put("message", text)
                    if (sessionId != null) put("session_id", sessionId)
                }
                val body = payload.toString()
                    .toRequestBody("application/json".toMediaType())
                val request = Request.Builder()
                    .url("$baseUrl/chat")
                    .post(body)
                    .build()

                client.newCall(request).execute().use { resp ->
                    val json = JSONObject(resp.body?.string() ?: "{}")
                    sessionId = json.optString("session_id", sessionId ?: "")
                    val reply = json.optString("reply", "(empty reply)")
                    withContext(Dispatchers.Main) { addBubble(reply, isUser = false) }
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    addBubble("Error: ${e.message}", isUser = false, system = true)
                }
            }
        }
    }

    private fun addBubble(text: String, isUser: Boolean, system: Boolean = false) {
        val tv = TextView(this).apply {
            this.text = text
            textSize = 15f
            setPadding(28, 18, 28, 18)
            setBackgroundResource(
                when {
                    system -> R.drawable.bubble_system
                    isUser -> R.drawable.bubble_user
                    else -> R.drawable.bubble_agent
                }
            )
        }
        val params = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.WRAP_CONTENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply {
            topMargin = 12
            gravity = if (isUser) Gravity.END else Gravity.START
        }
        chatLog.addView(tv, params)
        scroll.post { scroll.fullScroll(ScrollView.FOCUS_DOWN) }
    }
}
