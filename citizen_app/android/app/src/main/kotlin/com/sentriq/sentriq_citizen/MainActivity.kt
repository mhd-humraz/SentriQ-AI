package com.sentriq.sentriq_citizen

import android.Manifest.permission.*
import android.content.pm.PackageManager.PERMISSION_GRANTED
import android.location.LocationManager
import android.os.Build
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private var pending: MethodChannel.Result? = null
    private var cancellation: CancellationSignal? = null
    private val handler = Handler(Looper.getMainLooper())
    private val timeout = Runnable { finishLocation(null) }

    private var permissionCallback: (() -> Unit)? = null

    private fun configurePush(engine: FlutterEngine) {
        val prefs = getSharedPreferences("drills", MODE_PRIVATE)
        MethodChannel(engine.dartExecutor.binaryMessenger, "sentriq/push")
            .setMethodCallHandler { call, result ->
                if (call.method == "status") {
                    result.success(prefs.getBoolean("enabled", false))
                    return@setMethodCallHandler
                }
                val topic = call.argument<String>("topic") ?: ""
                val enabled = call.argument<Boolean>("enabled") == true
                if (!enabled) {
                    prefs.edit().putBoolean("enabled", false).apply()
                    getSystemService(android.app.NotificationManager::class.java).cancel(71)
                }
                if (!topic.matches(Regex("[a-zA-Z0-9_-]{8,80}")) ||
                    com.google.firebase.FirebaseApp.getApps(this).isEmpty()) {
                    result.success(false)
                    return@setMethodCallHandler
                }
                val update: () -> Unit = {
                    if (enabled && Build.VERSION.SDK_INT >= 33 &&
                        checkSelfPermission(POST_NOTIFICATIONS) != PERMISSION_GRANTED) {
                        result.success(false)
                    } else {
                        val client = com.google.firebase.messaging.FirebaseMessaging.getInstance()
                        client.isAutoInitEnabled = enabled
                        val task = if (enabled) client.subscribeToTopic(topic)
                                   else client.unsubscribeFromTopic(topic)
                        task.addOnCompleteListener {
                            val active = enabled && it.isSuccessful
                            prefs.edit().putBoolean("enabled", active)
                                .putString("language", call.argument<String>("language")).apply()
                            result.success(active)
                        }
                    }
                }
                if (enabled && Build.VERSION.SDK_INT >= 33 &&
                    checkSelfPermission(POST_NOTIFICATIONS) != PERMISSION_GRANTED) {
                    permissionCallback = update
                    requestPermissions(arrayOf(POST_NOTIFICATIONS), 72)
                } else update()
            }
    }

    override fun configureFlutterEngine(engine: FlutterEngine) {
        super.configureFlutterEngine(engine)
        configurePush(engine)
        MethodChannel(engine.dartExecutor.binaryMessenger, "sentriq/location")
            .setMethodCallHandler { call, result ->
                when {
                    call.method != "once" -> result.notImplemented()
                    pending != null || Build.VERSION.SDK_INT < 30 -> result.success(null)
                    else -> {
                        pending = result
                        handler.postDelayed(timeout, 20000)
                        if (checkSelfPermission(ACCESS_COARSE_LOCATION) == PERMISSION_GRANTED) {
                            locate()
                        } else {
                            requestPermissions(arrayOf(ACCESS_COARSE_LOCATION, ACCESS_FINE_LOCATION), 71)
                        }
                    }
                }
            }
    }

    override fun onRequestPermissionsResult(code: Int, permissions: Array<out String>, results: IntArray) {
        super.onRequestPermissionsResult(code, permissions, results)
        if (code == 72) { permissionCallback?.invoke(); permissionCallback = null }
        if (code == 71 && pending != null) locate()
    }

    private fun locate() {
        if (Build.VERSION.SDK_INT < 30 ||
            checkSelfPermission(ACCESS_COARSE_LOCATION) != PERMISSION_GRANTED) {
            finishLocation(null)
            return
        }
        val manager = getSystemService(LocationManager::class.java)
        val token = CancellationSignal()
        cancellation = token
        try {
            val provider = if (checkSelfPermission(ACCESS_FINE_LOCATION) == PERMISSION_GRANTED &&
                manager.isProviderEnabled(LocationManager.GPS_PROVIDER)) LocationManager.GPS_PROVIDER
                else LocationManager.NETWORK_PROVIDER
            manager.getCurrentLocation(provider, token, mainExecutor) { location ->
                if (token === cancellation) {
                    finishLocation(location?.let { listOf(it.latitude, it.longitude) })
                }
            }
        } catch (_: RuntimeException) {
            finishLocation(null)
        }
    }

    private fun finishLocation(point: List<Double>?) {
        handler.removeCallbacks(timeout)
        val token = cancellation
        cancellation = null
        token?.cancel()
        pending?.success(point)
        pending = null
    }

    override fun onDestroy() {
        finishLocation(null)
        super.onDestroy()
    }
}
