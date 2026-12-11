package com.akash.roadmaptracker;

import android.app.Activity;

import androidx.activity.result.ActivityResult;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.IntentSenderRequest;
import androidx.activity.result.contract.ActivityResultContracts;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.common.api.CommonStatusCodes;
import com.google.android.gms.common.api.Scope;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Collections;

/**
 * Google sign-in for Drive sync, using Google Identity Services' Authorization API.
 *
 * Only the drive.file scope is requested, so the app can see and change only the files it creates itself
 * (its "Roadmap Tracker" folder), never the rest of the user's Drive. Google matches this app to its OAuth
 * client by package name and signing certificate (SHA-1), so no client ID or secret lives in the app.
 * Access tokens are short-lived, are handed to the web layer in memory only, and are never logged or stored.
 */
@CapacitorPlugin(name = "GoogleDrive")
public class GoogleDrivePlugin extends Plugin {
    private static final String DRIVE_FILE = "https://www.googleapis.com/auth/drive.file";

    private ActivityResultLauncher<IntentSenderRequest> consentLauncher;
    private PluginCall pendingCall;

    @Override
    public void load() {
        consentLauncher = bridge.registerForActivityResult(
            new ActivityResultContracts.StartIntentSenderForResult(),
            this::onConsentResult
        );
    }

    private AuthorizationRequest request() {
        return AuthorizationRequest.builder()
            .setRequestedScopes(Collections.singletonList(new Scope(DRIVE_FILE)))
            .build();
    }

    /**
     * Returns { accessToken }. With interactive=false it never shows a screen and rejects with
     * code NEEDS_SIGN_IN when the user has to choose an account or agree first.
     */
    @PluginMethod
    public void authorize(PluginCall call) {
        boolean interactive = Boolean.TRUE.equals(call.getBoolean("interactive", true));
        Activity activity = getActivity();
        if (activity == null) {
            call.reject("The app isn't ready yet. Try again.", "NOT_READY");
            return;
        }
        Identity.getAuthorizationClient(activity)
            .authorize(request())
            .addOnSuccessListener(result -> {
                if (result.hasResolution()) {
                    if (!interactive || result.getPendingIntent() == null) {
                        call.reject("Sign in to Google Drive again in Settings.", "NEEDS_SIGN_IN");
                        return;
                    }
                    if (pendingCall != null) pendingCall.reject("Replaced by a newer sign-in.", "CANCELLED");
                    pendingCall = call;
                    try {
                        consentLauncher.launch(new IntentSenderRequest.Builder(result.getPendingIntent().getIntentSender()).build());
                    } catch (Exception e) {
                        pendingCall = null;
                        call.reject("Couldn't open Google sign-in.", "SIGN_IN_FAILED");
                    }
                } else {
                    resolveToken(call, result);
                }
            })
            .addOnFailureListener(e -> call.reject(describe(e), codeOf(e)));
    }

    private void onConsentResult(ActivityResult result) {
        PluginCall call = pendingCall;
        pendingCall = null;
        if (call == null) return;
        if (result.getResultCode() != Activity.RESULT_OK || result.getData() == null) {
            call.reject("Google sign-in was cancelled.", "CANCELLED");
            return;
        }
        try {
            AuthorizationResult auth = Identity.getAuthorizationClient(getActivity()).getAuthorizationResultFromIntent(result.getData());
            resolveToken(call, auth);
        } catch (ApiException e) {
            call.reject(describe(e), codeOf(e));
        }
    }

    private void resolveToken(PluginCall call, AuthorizationResult result) {
        String token = result.getAccessToken();
        if (token == null || token.isEmpty()) {
            call.reject("Google didn't return access to Drive.", "NO_TOKEN");
            return;
        }
        JSObject out = new JSObject();
        out.put("accessToken", token);
        call.resolve(out);
    }

    /** Revokes the app's access to Drive, so disconnecting really disconnects. Runs off the main thread. */
    @PluginMethod
    public void revoke(PluginCall call) {
        String token = call.getString("token");
        if (token == null || token.isEmpty()) {
            call.resolve();
            return;
        }
        new Thread(() -> {
            HttpURLConnection conn = null;
            try {
                conn = (HttpURLConnection) new URL("https://oauth2.googleapis.com/revoke").openConnection();
                conn.setRequestMethod("POST");
                conn.setDoOutput(true);
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(15000);
                conn.setRequestProperty("Content-Type", "application/x-www-form-urlencoded");
                byte[] body = ("token=" + URLEncoder.encode(token, "UTF-8")).getBytes(StandardCharsets.UTF_8);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body);
                }
                int code = conn.getResponseCode();
                JSObject out = new JSObject();
                out.put("revoked", code == 200);
                call.resolve(out);
            } catch (Exception e) {
                call.reject("Couldn't reach Google to revoke access.", "NETWORK");
            } finally {
                if (conn != null) conn.disconnect();
            }
        }).start();
    }

    private static String codeOf(Exception e) {
        if (e instanceof ApiException) {
            int status = ((ApiException) e).getStatusCode();
            if (status == CommonStatusCodes.DEVELOPER_ERROR) return "SETUP_NEEDED";
            if (status == CommonStatusCodes.NETWORK_ERROR) return "NETWORK";
            if (status == CommonStatusCodes.CANCELED) return "CANCELLED";
            return "API_" + status;
        }
        return "SIGN_IN_FAILED";
    }

    private static String describe(Exception e) {
        if (e instanceof ApiException) {
            int status = ((ApiException) e).getStatusCode();
            if (status == CommonStatusCodes.DEVELOPER_ERROR) {
                return "Google Drive isn't set up for this build of the app yet (the app's signing key isn't registered with Google).";
            }
            if (status == CommonStatusCodes.NETWORK_ERROR) return "No connection to Google. Check your internet.";
            if (status == CommonStatusCodes.CANCELED) return "Google sign-in was cancelled.";
            return "Google sign-in failed (code " + status + ").";
        }
        return "Google sign-in failed.";
    }
}
