package org.decolibre.info;

import android.app.Activity;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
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

    private void row(String key, String value) {
        LinearLayout line = new LinearLayout(this);
        line.addView(label(key, 22, 0xffb5c6dc, false), px(355), -1);
        line.addView(label(value, 23, 0xfff8fbff, true), -1, -1);
        panel.addView(line, -1, px(57));
        View rule = new View(this);
        rule.setBackgroundColor(0x334fbbaa);
        panel.addView(rule, -1, Math.max(1, px(1)));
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
        panel.addView(label("Atrás  ·  Volver a tus aplicaciones", 19, 0xff74ead3, false), -1, px(72));
        setContentView(panel);
    }
}
