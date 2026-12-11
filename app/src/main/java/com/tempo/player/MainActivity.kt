package com.tempo.player

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {
    private lateinit var web: WebView
    private val pool = Executors.newFixedThreadPool(3)

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        pool.execute { Python.getInstance().getModule("bridge").callAttr("setup", filesDir.absolutePath) }
        web = WebView(this)
        setContentView(web)
        web.setBackgroundColor(0xFF141218.toInt())
        web.settings.javaScriptEnabled = true
        web.settings.domStorageEnabled = true
        web.settings.mediaPlaybackRequiresUserGesture = false
        web.addJavascriptInterface(Bridge(), "Android")
        web.loadUrl("file:///android_asset/index.html")
        if (Build.VERSION.SDK_INT >= 33) requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
    }

    inner class Bridge {
        @JavascriptInterface
        fun call(id: Int, fn: String, args: String) {
            pool.execute {
                var ok = true
                val out = try {
                    val a = JSONArray(args)
                    val params = Array<Any?>(a.length()) { if (a.isNull(it)) null else a.get(it) }
                    Python.getInstance().getModule("bridge").callAttr(fn, *params).toString()
                } catch (e: Exception) { ok = false; (e.message ?: "error").lines().last() }
                runOnUiThread { web.evaluateJavascript("window.__cb($id,$ok,${JSONObject.quote(out)})", null) }
            }
        }

        @JavascriptInterface
        fun output() {
            runOnUiThread { try { if (Build.VERSION.SDK_INT >= 29) startActivity(Intent(Settings.Panel.ACTION_VOLUME)) } catch (e: Exception) {} }
        }

        @JavascriptInterface
        fun start() {
            runOnUiThread { ContextCompat.startForegroundService(this@MainActivity, Intent(this@MainActivity, PlayService::class.java)) }
        }
    }

    @Deprecated("back button keeps music playing in background")
    override fun onBackPressed() { moveTaskToBack(true) }

    override fun onDestroy() { stopService(Intent(this, PlayService::class.java)); super.onDestroy() }
}
