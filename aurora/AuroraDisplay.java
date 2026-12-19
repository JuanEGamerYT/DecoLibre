package com.android.tv.settings;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.net.LocalSocket;
import android.net.LocalSocketAddress;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.provider.Settings;
import android.view.View;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Built into TvSettings. No external intents or network listener. */
public final class AuroraDisplay extends Activity {
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler();
    private volatile LocalSocket peer;
    private volatile int generation;
    private LinearLayout rows;
    private TextView status;
    private AlertDialog dialog;

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private TextView title(String text, int size) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(size);
        t.setTextColor(Color.WHITE);
        t.setPadding(0, dp(10), 0, dp(8));
        rows.addView(t);
        return t;
    }

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xff101012);
        rows = new LinearLayout(this);
        rows.setOrientation(LinearLayout.VERTICAL);
        rows.setPadding(dp(64), dp(24), dp(64), dp(32));
        scroll.addView(rows);
        setContentView(scroll);
    }

    @Override protected void onResume() {
        super.onResume();
        load();
    }

    private void toggle(String name, String key, int initial) {
        Switch s = new Switch(this);
        s.setText(name);
        s.setTextColor(Color.WHITE);
        s.setMinHeight(dp(48));
        s.setChecked(Settings.Global.getInt(getContentResolver(), key, initial) == 1);
        s.setOnClickListener(v -> {
            if (!Settings.Global.putInt(getContentResolver(), key, s.isChecked() ? 1 : 0)) {
                s.toggle();
                toast("No se pudo guardar el cambio");
            }
        });
        rows.addView(s, -1, -2);
    }

    private void toast(String text) { Toast.makeText(this, text, Toast.LENGTH_SHORT).show(); }

    private void load() {
        rows.removeAllViews();
        title("Pantalla y HDMI · Aurora", 26);
        if (getPackageManager().hasSystemFeature("android.hardware.hdmi.cec")
                && getSystemService("hdmi_control") != null) {
            toggle("Control del televisor por HDMI-CEC", "hdmi_control_enabled", 1);
            toggle("Encender el televisor y elegir esta entrada al iniciar", "decolibre_one_touch", 0);
            toggle("Apagar el televisor al suspender el deco", "hdmi_control_auto_device_off_enabled", 0);
        } else title("HDMI-CEC no disponible en este dispositivo", 16);
        title("Resolución de salida", 21);
        status = title("Detectando modos del televisor…", 16);
        Button refresh = new Button(this);
        refresh.setText("Volver a detectar");
        refresh.setOnClickListener(v -> load());
        rows.addView(refresh, -1, -2);
        request("LIST");
    }

    private static String names(int bits, String... values) {
        if (bits < 0) return "sin datos";
        StringBuilder list = new StringBuilder();
        for (int i = 0; i < values.length; i++) {
            if ((bits & (1 << i)) == 0 || values[i].isEmpty()) continue;
            if (list.length() > 0) list.append(" · ");
            list.append(values[i]);
        }
        return list.length() == 0 ? "sin indicación" : list.toString();
    }

    private String colorInfo(String caps) {
        StringBuilder info = new StringBuilder();
        if (caps != null) {
            String[] a = caps.split(" ");
            int formats = Integer.parseInt(a[0]), depth = Integer.parseInt(a[1]);
            int hdr = Integer.parseInt(a[2]);
            info.append("Formatos HDMI según el controlador\n")
                .append(names(formats, "RGB", "YCbCr 4:4:4", "YCbCr 4:2:2", "YCbCr 4:2:0"))
                .append("\nProfundidad anunciada · ").append(names(depth, "8 bits", "10 bits",
                    "12 bits", "16 bits", "10 bits 4:2:0", "12 bits 4:2:0", "16 bits 4:2:0"))
                .append("\nTelevisor (EDID) · ").append(names(hdr, "PQ", "HLG", "Metadatos tipo 1", "BT.2020"))
                .append("\n");
        }
        android.view.Display.HdrCapabilities androidHdr =
            getWindowManager().getDefaultDisplay().getHdrCapabilities();
        info.append("HDR que Android ofrece a las apps · ");
        if (androidHdr == null) return info.append("sin datos").toString();
        int[] types = androidHdr.getSupportedHdrTypes();
        if (types.length == 0) info.append("ninguno");
        for (int type : types) {
            switch (type) {
                case android.view.Display.HdrCapabilities.HDR_TYPE_HDR10: info.append("HDR10 "); break;
                case android.view.Display.HdrCapabilities.HDR_TYPE_HLG: info.append("HLG "); break;
                case android.view.Display.HdrCapabilities.HDR_TYPE_DOLBY_VISION: info.append("Dolby Vision "); break;
                default: info.append("tipo ").append(type).append(" ");
            }
        }
        return info.toString();
    }

    private String label(String key) {
        String[] a = key.split(" ");
        return String.format(Locale.getDefault(), "%s × %s   ·   %.2f Hz%s", a[0], a[1],
            Integer.parseInt(a[2]) / 1000.0, Integer.parseInt(a[0]) > 1920 ||
            Integer.parseInt(a[1]) > 1080 ? "   ·   Experimental" : "");
    }

    private void option(String key, String name) {
        Button b = new Button(this);
        b.setText(name);
        b.setAllCaps(false);
        b.setOnClickListener(v -> {
            for (int i = 0; i < rows.getChildCount(); ++i) rows.getChildAt(i).setEnabled(false);
            request(key);
        });
        rows.addView(b, -1, -2);
    }

    private void request(String cmd) {
        final int id = ++generation;
        io.execute(() -> {
            try (LocalSocket socket = new LocalSocket()) {
                peer = socket;
                if (id != generation) return;
                socket.connect(new LocalSocketAddress("dlhdmi", LocalSocketAddress.Namespace.RESERVED));
                socket.setSoTimeout(22000);
                OutputStream out = socket.getOutputStream();
                out.write((cmd + "\n").getBytes(StandardCharsets.US_ASCII));
                BufferedReader in = new BufferedReader(new InputStreamReader(
                    socket.getInputStream(), StandardCharsets.US_ASCII));
                String line = in.readLine();
                if (line == null) throw new EOFException();
                if (cmd.equals("LIST") && line.startsWith("CURRENT ")) {
                    String active = label(line.substring(8));
                    LinkedHashSet<String> modes = new LinkedHashSet<>();
                    String auto = null, caps = null;
                    while (!"END".equals(line = in.readLine())) {
                        if (line == null) throw new EOFException();
                        if (line.startsWith("CAPS ")) caps = line.substring(5);
                        if (line.startsWith("MODE ")) modes.add(line.substring(5));
                        if (line.startsWith("AUTO ")) auto = line.substring(5);
                    }
                    final String preferred = auto, capabilities = caps;
                    ui.post(() -> {
                        if (generation != id) return;
                        status.setText("Actual · " + active + (modes.isEmpty()
                            ? "\nSin modos validados" : "\nLos cambios duran hasta reiniciar."));
                        title("Color y HDR · Compatibilidad", 19);
                        title(colorInfo(capabilities), 15);
                        title("Depende de la resolución y la frecuencia. La señal activa puede variar.", 14);
                        if (preferred != null) option("AUTO", "Automática · " + label(preferred));
                        for (String mode : modes) option(mode, label(mode));
                    });
                    return;
                }
                if (!line.startsWith("PREVIEW ")) throw new IOException();
                long deadline = Long.parseLong(line.substring(8));
                ui.post(() -> { if (generation == id) ask(id, deadline, out); });
                String result = in.readLine();
                if (!"KEPT".equals(result) && !"RESTORED".equals(result)) throw new IOException();
                finishRequest(id, true, "KEPT".equals(result) ? "Modo confirmado" : "Modo anterior restaurado");
            } catch (IOException | RuntimeException e) {
                finishRequest(id, !cmd.equals("LIST"), "No se pudo verificar la salida HDMI");
            } finally { peer = null; }
        });
    }

    private void finishRequest(int id, boolean refresh, String text) {
        ui.post(() -> {
            if (generation != id) return;
            if (dialog != null) dialog.dismiss();
            dialog = null;
            if (refresh) { toast(text); load(); }
            else status.setText(text);
        });
    }

    private void answer(OutputStream stream, boolean keep) {
        new Thread(() -> {
            try { stream.write(keep ? 'Y' : 'N'); }
            catch (IOException ignored) { /* The service independently restores on timeout. */ }
        }).start();
    }

    private void ask(int id, long deadline, OutputStream out) {
        if (deadline <= SystemClock.elapsedRealtime()) return;
        dialog = new AlertDialog.Builder(this).setTitle("¿Se ve bien la imagen?")
            .setMessage("Probando la salida HDMI…")
            .setNegativeButton("Volver", (d, w) -> answer(out, false))
            .setPositiveButton("Conservar", (d, w) -> answer(out, true))
            .setOnCancelListener(d -> answer(out, false)).show();
        dialog.getButton(AlertDialog.BUTTON_NEGATIVE).requestFocus();
        ui.post(new Runnable() {
            @Override public void run() {
                if (generation != id || dialog == null || !dialog.isShowing()) return;
                long left = deadline - SystemClock.elapsedRealtime();
                if (left <= 0) { dialog.dismiss(); return; }
                dialog.setMessage("Se volverá al modo anterior en " + ((left + 999) / 1000) + " s.");
                ui.postDelayed(this, 200);
            }
        });
    }

    @Override protected void onPause() {
        ++generation;
        if (dialog != null) dialog.dismiss();
        dialog = null;
        LocalSocket socket = peer;
        if (socket != null) {
            try { socket.shutdownOutput(); } catch (IOException ignored) { }
        }
        super.onPause();
    }

    @Override protected void onDestroy() {
        io.shutdownNow();
        super.onDestroy();
    }
}
