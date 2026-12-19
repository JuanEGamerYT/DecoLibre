package com.android.tv.settings;

import android.app.Activity;
import android.app.ActivityManager;
import android.graphics.Color;
import android.os.Bundle;
import android.os.SystemProperties;
import android.widget.*;

/** The setting takes effect at the next early-boot. Never swapoff under load. */
public final class AuroraMemory extends Activity {
    private static final String KEY = "persist.sys.dl.zram";
    private static final String[] VALUES = {"256", "512", "1024", "2048", "0"};

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xff101012);
        LinearLayout rows = new LinearLayout(this);
        rows.setOrientation(LinearLayout.VERTICAL);
        int inset = Math.round(40 * getResources().getDisplayMetrics().density);
        rows.setPadding(inset, inset, inset, inset);
        scroll.addView(rows);
        setContentView(scroll);
        ActivityManager.MemoryInfo mem = new ActivityManager.MemoryInfo();
        getSystemService(ActivityManager.class).getMemoryInfo(mem);
        TextView text = new TextView(this);
        text.setTextColor(Color.WHITE);
        text.setTextSize(19);
        text.setText("Memoria · Aurora\nRAM disponible al abrir este menú · " +
                (mem.availMem >> 20) + " MiB\n\nzRAM comprime datos en la RAM. " +
                "No reserva almacenamiento interno. Los límites altos pueden reducir la fluidez. "
                + "Se aplica al reiniciar.\n");
        rows.addView(text);
        RadioGroup group = new RadioGroup(this);
        rows.addView(group);
        String current = SystemProperties.get(KEY, "256");
        String[] labels = {"256 MiB · recomendado", "512 MiB",
                "1 GiB · experimental", "2 GiB · experimental", "Desactivada"};
        for (int i = 0; i < VALUES.length; i++) {
            RadioButton button = new RadioButton(this);
            button.setId(i + 1);
            button.setText(labels[i]);
            button.setTextColor(Color.WHITE);
            button.setMinHeight(inset * 3 / 2);
            group.addView(button);
            if (VALUES[i].equals(current)) {
                group.check(i + 1);
                button.requestFocus();
            }
        }
        group.setOnCheckedChangeListener((g, id) -> {
            if (id < 1 || id > VALUES.length) return;
            try {
                SystemProperties.set(KEY, VALUES[id - 1]);
                Toast.makeText(this, "Guardado para el próximo inicio", Toast.LENGTH_LONG).show();
            } catch (RuntimeException error) {
                Toast.makeText(this, "No se pudo guardar el cambio", Toast.LENGTH_LONG).show();
                finish();
            }
        });
    }
}
