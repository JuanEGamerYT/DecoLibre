package org.decolibre.home;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.provider.Settings;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.util.*;

public class Home extends Activity {
    private final List<JSONObject> presets = new ArrayList<>();
    private SharedPreferences prefs;
    private int accent, background;
    private LinearLayout page;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("ui", MODE_PRIVATE);
        try {
            for (String file : getAssets().list("profiles"))
                presets.add(read(getAssets().open("profiles/" + file)));
            JSONObject selected = presets.get(0);
            try {
                selected = parse(prefs.getString("profile", selected.toString()));
            } catch (Exception invalid) {
                message("Se restauró el perfil original");
            }
            show(selected);
        } catch (Exception error) {
            message("No se pudo abrir la interfaz");
            finish();
        }
    }

    private JSONObject read(InputStream source) throws Exception {
        try (InputStream in = source; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] data = new byte[1024];
            int n;
            while ((n = in.read(data)) != -1) {
                if (out.size() + n > 16384) throw new IOException();
                out.write(data, 0, n);
            }
            return parse(out.toString("UTF-8"));
        }
    }

    private static void require(boolean ok) throws JSONException {
        if (!ok) throw new JSONException("Perfil inválido");
    }

    private static String label(JSONObject item, String key) throws JSONException {
        Object raw = item.get(key);
        require(raw instanceof String);
        String s = (String) raw;
        require(!s.trim().isEmpty() && s.length() <= 32 && !s.matches("(?s).*\\p{Cc}.*"));
        return s;
    }

    static JSONObject parse(String data) throws JSONException {
        JSONObject p = new JSONObject(data);
        require(p.length() == 7 && Integer.valueOf(1).equals(p.get("version")));
        label(p, "name");
        label(p, "title");
        require(p.get("columns") instanceof Integer && p.getInt("columns") >= 2 && p.getInt("columns") <= 4);
        for (String key : new String[]{"accent","background"})
            require(p.getString(key).matches("#[a-fA-F0-9]{6}"));
        JSONArray tiles = p.getJSONArray("tiles");
        require(tiles.length() >= 1 && tiles.length() <= 12);
        for (int i = 0; i < tiles.length(); i++) {
            JSONObject t = tiles.getJSONObject(i);
            label(t, "label");
            String pkg = t.getString("package");
            require(t.length() == 2 && pkg.length() <= 160 &&
                pkg.matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+") &&
                !pkg.equals("org.decolibre.home"));
        }
        return p;
    }

    private int dp(int value) {
        return Math.round(getResources().getDisplayMetrics().density * value);
    }

    private void message(String value) {
        Toast.makeText(this, value, Toast.LENGTH_LONG).show();
    }

    private LinearLayout row() {
        LinearLayout line = new LinearLayout(this);
        page.addView(line, -1, -2);
        return line;
    }

    private void paint(Button b, boolean focused) {
        GradientDrawable tile = new GradientDrawable();
        tile.setCornerRadius(dp(12));
        tile.setColor(focused ? accent : 0xff293448);
        tile.setStroke(dp(2), focused ? Color.WHITE : 0x44ffffff);
        b.setBackground(tile);
        b.setTextColor(focused && (299*Color.red(accent) + 587*Color.green(accent) + 114*Color.blue(accent)) > 135000 ? Color.BLACK : Color.WHITE);
    }

    private Button add(LinearLayout row, String text, int height, Runnable action) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setTextSize(height > 70 ? 19 : 15);
        b.setMaxLines(2);
        b.setText(text);
        b.setPadding(dp(4),0,dp(4),0);
        paint(b, false);
        b.setOnFocusChangeListener((view, focus) -> paint(b, focus));
        b.setOnClickListener(view -> action.run());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0,dp(height),1);
        int gap = dp(5);
        params.setMargins(gap,gap,gap,gap);
        row.addView(b,params);
        return b;
    }

    private void show(JSONObject p) throws JSONException {
        background = Color.parseColor(p.getString("background"));
        accent = Color.parseColor(p.getString("accent"));
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(background);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(32),dp(18),dp(32),dp(24));
        scroll.addView(page);
        LinearLayout header = row();
        TextView title = new TextView(this);
        title.setText(p.getString("title"));
        title.setTextSize(28);
        title.setTextColor(Color.WHITE);
        header.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        TextClock clock = new TextClock(this);
        clock.setTextSize(22);
        clock.setTextColor(Color.WHITE);
        header.addView(clock);
        LinearLayout menu = row();
        add(menu,"Aplicaciones",54,this::apps);
        add(menu,"Interfaz",54,this::choose);
        add(menu,"Ajustes",54,() -> open(new Intent(Settings.ACTION_SETTINGS)));
        JSONArray tiles = p.getJSONArray("tiles");
        int cols = p.getInt("columns");
        LinearLayout line = null;
        Button first = null;
        for (int i = 0; i < tiles.length(); i++) {
            if (i % cols == 0) line = row();
            JSONObject t = tiles.getJSONObject(i);
            String pkg = t.getString("package");
            Button tile = add(line,t.getString("label"),92,() -> launch(pkg));
            if (i == 0) first = tile;
        }
        setContentView(scroll);
        first.requestFocus();
    }

    private void open(Intent intent) {
        try {
            if (intent == null) throw new ActivityNotFoundException();
            startActivity(intent);
        } catch (RuntimeException error) {
            message("Aplicación no disponible en este equipo");
        }
    }

    private void launch(String pkg) {
        PackageManager pm = getPackageManager();
        Intent intent = pm.getLeanbackLaunchIntentForPackage(pkg);
        open(intent != null ? intent : pm.getLaunchIntentForPackage(pkg));
    }

    private void apps() {
        PackageManager pm = getPackageManager();
        Map<String,String> entries = new TreeMap<>();
        for (String cat : new String[]{Intent.CATEGORY_LAUNCHER,Intent.CATEGORY_LEANBACK_LAUNCHER})
            for (ResolveInfo r : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(cat),0)) {
                String pkg = r.activityInfo.packageName;
                if (!getPackageName().equals(pkg)) entries.put(pkg, r.loadLabel(pm).toString());
            }
        List<String> ids = new ArrayList<>(entries.keySet());
        Collections.sort(ids,(a,b) -> entries.get(a).compareToIgnoreCase(entries.get(b)));
        String[] labels = new String[ids.size()];
        for (int i=0; i<labels.length; i++) labels[i] = entries.get(ids.get(i));
        new AlertDialog.Builder(this).setTitle("Aplicaciones")
            .setItems(labels,(d,i) -> launch(ids.get(i))).show();
    }

    private void apply(JSONObject profile) {
        try {
            show(profile);
            prefs.edit().putString("profile", profile.toString()).apply();
        } catch (JSONException e) { message("Perfil inválido"); }
    }

    private void choose() {
        String[] items = new String[presets.size()+1];
        for (int i=0; i<presets.size(); i++) items[i] = presets.get(i).optString("name");
        items[presets.size()] = "Importar JSON desde archivo";
        new AlertDialog.Builder(this).setTitle("Interfaz").setItems(items,(d,i) -> {
            if (i < presets.size()) apply(presets.get(i));
            else try {
                startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),1);
            } catch (ActivityNotFoundException e) { message("Falta el selector de archivos de Android"); }
        }).show();
    }

    @Override protected void onActivityResult(int request,int result,Intent intent) {
        super.onActivityResult(request,result,intent);
        if (request!=1 || result!=RESULT_OK || intent==null) return;
        try {
            JSONObject p = read(getContentResolver().openInputStream(intent.getData()));
            new AlertDialog.Builder(this).setTitle(p.getString("name"))
                .setMessage("¿Usar este perfil para el inicio?")
                .setPositiveButton("Aplicar",(d,i) -> apply(p)).setNegativeButton("Cancelar",null).show();
        } catch (Exception e) { message("Archivo inválido. Se conserva la interfaz actual."); }
    }
}
