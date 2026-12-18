package org.decolibre.info;

import android.app.Activity;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaDrm;
import android.os.Build;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class Info extends Activity {
    private float scale;
    private LinearLayout panel;

    private int px(int n) { return Math.round(n * scale); }

    private TextView label(String value, int size, int color, boolean bold) {
        TextView v = new TextView(this);
        v.setText(value);
        v.setTextColor(color);
        v.setTextSize(TypedValue.COMPLEX_UNIT_PX, px(size));
        v.setTypeface(Typeface.DEFAULT, bold ? Typeface.BOLD : Typeface.NORMAL);
        v.setGravity(Gravity.CENTER_VERTICAL);
        return v;
    }

    private TextView row(String key, String value) {
        LinearLayout line = new LinearLayout(this);
        line.addView(label(key, 22, 0xffb5c6dc, false), px(355), -1);
        TextView result = label(value, 23, 0xfff8fbff, true);
        line.addView(result, -1, -1);
        panel.addView(line, -1, px(48));
        View rule = new View(this);
        rule.setBackgroundColor(0x334fbbaa);
        panel.addView(rule, -1, Math.max(1, px(1)));
        return result;
    }

    private static String decoders() {
        java.util.Set<String> types = new java.util.TreeSet<>();
        try {
            for (MediaCodecInfo info : new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos()) {
                if (!info.isEncoder()) java.util.Collections.addAll(types, info.getSupportedTypes());
            }
        } catch (RuntimeException e) {
            return "Consulta fallida";
        }
        java.util.List<String> names = new java.util.ArrayList<>();
        if (types.contains("video/avc")) names.add("H.264");
        if (types.contains("video/hevc")) names.add("HEVC");
        if (types.contains("video/x-vnd.on2.vp9")) names.add("VP9");
        if (types.contains("video/av01")) names.add("AV1");
        if (types.contains("audio/mp4a-latm")) names.add("AAC");
        if (types.contains("audio/opus")) names.add("Opus");
        return names.isEmpty() ? "Ninguno de los formatos consultados" :
            android.text.TextUtils.join("  ·  ", names);
    }

    private static String widevine() {
        java.util.UUID id = java.util.UUID.fromString("edef8ba9-79d6-4ace-a3c8-27dcd51d21ed");
        try {
            if (!MediaDrm.isCryptoSchemeSupported(id)) return "No disponible";
            MediaDrm drm = new MediaDrm(id);
            try {
                return "Disponible  ·  " + drm.getPropertyString("securityLevel");
            } finally {
                drm.release();
            }
        } catch (android.media.UnsupportedSchemeException e) {
            return "No disponible";
        } catch (RuntimeException e) {
            return "Consulta fallida";
        }
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        android.util.DisplayMetrics dm = getResources().getDisplayMetrics();
        scale = Math.min(dm.widthPixels / 1280f, dm.heightPixels / 720f);
        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER_VERTICAL);
        panel.setPadding(px(105), 0, px(105), 0);
        panel.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,
            new int[]{0xff102e40,0xff101627,0xff201d38}));
        panel.addView(label("DecoLibre    /    Información del deco", 25, 0xff74ead3, true), -1, px(65));
        int api = Build.VERSION.SDK_INT;
        boolean nougat = api == 25 && Build.FINGERPRINT.contains(":7.1.2/" + Build.ID + "/");
        String title = nougat ? "Android 7.1.2" : "Android  ·  API " + api;
        panel.addView(label(title, 58, 0xffffffff, true), -1, px(94));
        panel.addView(label(nougat ? "Versión identificada por la compilación y el nivel de API"
            : "Información declarada por el sistema", 21, 0xffb5c6dc, false), -1, px(58));
        row("Modelo", Build.MODEL);
        row("Nivel de API", Integer.toString(api));
        row("Compilación", Build.ID);
        row("Kernel Linux", System.getProperty("os.version", "Sin datos"));
        row("Parche de seguridad", Build.VERSION.SECURITY_PATCH);
        row("Versión declarada por el menú", Build.VERSION.RELEASE);
        TextView codecs = row("Decodificadores", "Consultando…");
        TextView drm = row("Widevine", "Consultando…");
        new Thread(() -> {
            String formats = decoders();
            String status = widevine();
            runOnUiThread(() -> {
                if (isFinishing() || isDestroyed()) return;
                codecs.setText(formats);
                drm.setText(status);
            });
        }, "MediaInfo").start();
        panel.addView(label("Atrás  ·  Volver a tus aplicaciones", 19, 0xff74ead3, false), -1, px(72));
        setContentView(panel);
    }
}
