package com.akash.roadmaptracker;

import android.app.Activity;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.os.Build;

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
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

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
        if (result.getData() == null) {
            call.reject("Google sign-in closed before Drive was connected.", "CANCELLED");
            return;
        }
        // Google sometimes reports a setup problem (for example an unregistered signing key) as a
        // cancelled result that still carries the real status, so read it before calling it a cancel.
        try {
            AuthorizationResult auth = Identity.getAuthorizationClient(getActivity()).getAuthorizationResultFromIntent(result.getData());
            resolveToken(call, auth);
        } catch (ApiException e) {
            call.reject(describe(e), codeOf(e));
        }
    }

    /**
     * Returns { packageName, sha1: ["AA:BB:..."] }: the certificate fingerprints this install is signed with.
     * Google matches the app to its Android OAuth client by these, so Settings shows them for the setup steps.
     */
    @PluginMethod
    public void signingInfo(PluginCall call) {
        JSObject out = new JSObject();
        out.put("packageName", getContext().getPackageName());
        com.getcapacitor.JSArray list = new com.getcapacitor.JSArray();
        for (String fp : sha1Fingerprints()) list.put(fp);
        out.put("sha1", list);
        out.put("debugKey", debugSigned);
        call.resolve(out);
    }

    private boolean debugSigned = false;

    @SuppressWarnings("deprecation")
    private List<String> sha1Fingerprints() {
        List<String> out = new ArrayList<>();
        try {
            PackageManager pm = getContext().getPackageManager();
            String pkg = getContext().getPackageName();
            Signature[] sigs;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                PackageInfo info = pm.getPackageInfo(pkg, PackageManager.GET_SIGNING_CERTIFICATES);
                sigs = info.signingInfo == null ? new Signature[0]
                    : info.signingInfo.hasMultipleSigners() ? info.signingInfo.getApkContentsSigners() : info.signingInfo.getSigningCertificateHistory();
            } else {
                sigs = pm.getPackageInfo(pkg, PackageManager.GET_SIGNATURES).signatures;
            }
            MessageDigest md = MessageDigest.getInstance("SHA-1");
            for (Signature sig : sigs) {
                byte[] d = md.digest(sig.toByteArray());
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < d.length; i++) {
                    if (i > 0) sb.append(':');
                    sb.append(String.format("%02X", d[i]));
                }
                if (!out.contains(sb.toString())) out.add(sb.toString());
                try {
                    java.security.cert.X509Certificate cert = (java.security.cert.X509Certificate) java.security.cert.CertificateFactory
                        .getInstance("X.509").generateCertificate(new java.io.ByteArrayInputStream(sig.toByteArray()));
                    if (cert.getSubjectX500Principal().getName().contains("CN=Android Debug")) debugSigned = true;
                } catch (Exception ignored) {
                    // Not fatal: only used to explain why sign-in can't work yet.
                }
            }
        } catch (Exception ignored) {
            // Leave the list empty; the setup help still shows the package name.
        }
        return out;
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
                return "Google doesn't recognise this build of the app yet: its signing key (SHA-1) isn't registered in your Google Cloud project.";
            }
            if (status == CommonStatusCodes.NETWORK_ERROR) return "No connection to Google. Check your internet.";
            if (status == CommonStatusCodes.CANCELED) return "Google sign-in was cancelled.";
            return "Google sign-in failed (code " + status + ").";
        }
        return "Google sign-in failed.";
    }
}
