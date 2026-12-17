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
    private boolean intro;
    private LinearLayout page;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        intro = state == null;
        prefs = getSharedPreferences("ui", MODE_PRIVATE);
        try {
            for (String file : getAssets().list("profiles"))
                presets.add(read(getAssets().open("profiles/" + file)));
            JSONObject selected = read(getAssets().open("profiles/decolibre.json"));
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

    private int unit(int n) {
        return Math.round(n * getResources().getDisplayMetrics().widthPixels / 1280f);
    }

    private void message(String value) {
        Toast.makeText(this, value, Toast.LENGTH_LONG).show();
    }

    private LinearLayout row() {
        LinearLayout line = new LinearLayout(this);
        line.setGravity(Gravity.CENTER_VERTICAL);
        page.addView(line, -1, -2);
        return line;
    }

    private void paint(TextView b, boolean focused, int base) {
        GradientDrawable tile = new GradientDrawable();
        tile.setCornerRadius(unit(21));
        tile.setColor(base);
        tile.setStroke(unit(focused ? 5 : 1), focused ? accent : 0x35ffffff);
        b.setBackground(tile);
        b.setTextColor(focused ? accent : Color.WHITE);
        b.setScaleX(focused ? 1.035f : 1);
        b.setScaleY(focused ? 1.035f : 1);
    }

    private TextView add(LinearLayout row, String text, int height, int base, Runnable action) {
        TextView b = new TextView(this);
        b.setFocusable(true);
        b.setClickable(true);
        b.setGravity(Gravity.CENTER);
        b.setTextSize(0, unit(height > 110 ? 26 : 22));
        b.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        b.setMaxLines(2);
        b.setEllipsize(android.text.TextUtils.TruncateAt.END);
        b.setText(text);
        b.setPadding(unit(12),0,unit(12),0);
        paint(b, false, base);
        b.setOnFocusChangeListener((view, focus) -> paint(b, focus, base));
        b.setOnClickListener(view -> action.run());
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0,unit(height),1);
        int gap = unit(12);
        params.setMargins(gap,gap,gap,gap);
        row.addView(b,params);
        return b;
    }

    private void icon(TextView view, String pkg) {
        try {
            android.graphics.drawable.Drawable icon = getPackageManager().getApplicationIcon(pkg);
            icon.setBounds(0,0,unit(74),unit(74));
            view.setCompoundDrawablePadding(unit(10));
            view.setCompoundDrawables(null,icon,null,null);
        } catch (PackageManager.NameNotFoundException missing) {
            view.append("\n· Sin instalar ·");
        }
    }

    private void action(LinearLayout menu, String name, int symbol, Runnable run) {
        TextView button = add(menu,name,86,0xff14273b,run);
        button.setCompoundDrawablePadding(unit(8));
        android.graphics.drawable.Drawable icon = getDrawable(symbol).mutate();
        icon.setTint(0xffb9d7e6);
        icon.setBounds(0,0,unit(29),unit(29));
        button.setCompoundDrawables(icon,null,null,null);
        button.setPadding(unit(34),0,unit(30),0);
    }

    private void show(JSONObject p) throws JSONException {
        background = Color.parseColor(p.getString("background"));
        accent = Color.parseColor(p.getString("accent"));
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(background);
        ImageView sky = new ImageView(this);
        sky.setImageResource(R.drawable.horizon);
        sky.setScaleType(ImageView.ScaleType.FIT_XY);
        root.addView(sky,-1,unit(720));
        if (background != 0xff071321)
            sky.setColorFilter((background & 0xffffff) | 0x88000000,PorterDuff.Mode.SRC_ATOP);
        ScrollView scroll = new ScrollView(this);
        root.addView(scroll,-1,-1);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(unit(60),unit(58),unit(60),unit(46));
        scroll.addView(page);
        LinearLayout header = row();
        header.setPadding(unit(10),0,unit(12),0);
        ImageView title = new ImageView(this);
        title.setImageResource(R.drawable.wordmark);
        title.setContentDescription("DecoLibre");
        header.addView(title,unit(345),unit(72));
        header.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        TextClock clock = new TextClock(this);
        clock.setFormat12Hour("HH:mm");
        clock.setFormat24Hour("HH:mm");
        clock.setTextSize(0, unit(32));
        clock.setTextColor(Color.WHITE);
        header.addView(clock);
        TextView caption = new TextView(this);
        caption.setText(p.getString("title"));
        caption.setTextSize(0,unit(34));
        caption.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        caption.setTextColor(Color.WHITE);
        caption.setPadding(unit(12),unit(102),unit(12),unit(10));
        page.addView(caption);
        JSONArray tiles = p.getJSONArray("tiles");
        int cols = p.getInt("columns");
        LinearLayout line = null;
        TextView first = null;
        for (int i = 0; i < tiles.length(); i++) {
            if (i % cols == 0) line = row();
            JSONObject t = tiles.getJSONObject(i);
            String pkg = t.getString("package");
            int base = 0xff192f46;
            if (pkg.contains("youtube")) base = 0xff41212e;
            if (pkg.equals("com.netflix.mediaclient")) base = 0xff1e1823;
            if (pkg.equals("org.xbmc.kodi")) base = 0xff10395b;
            TextView tile = add(line,t.getString("label"),185,base,() -> launch(pkg));
            icon(tile,pkg);
            if (i == 0) first = tile;
        }
        LinearLayout menu = row();
        menu.setPadding(0,unit(12),0,0);
        action(menu,"Aplicaciones",R.drawable.apps,this::apps);
        action(menu,"Interfaz",R.drawable.palette,this::choose);
        action(menu,"Ajustes",R.drawable.settings,() -> open(new Intent(Settings.ACTION_SETTINGS)));
        setContentView(root);
        first.requestFocus();
        if (intro) {
            intro = false;
            FrameLayout cover = new FrameLayout(this);
            cover.setBackgroundColor(Color.BLACK);
            ImageView logo = new ImageView(this);
            logo.setImageResource(R.drawable.wordmark);
            cover.addView(logo,new FrameLayout.LayoutParams(unit(520),unit(108),Gravity.CENTER));
            root.addView(cover,-1,-1);
            cover.setClickable(true);
            logo.setAlpha(0f);
            logo.animate().alpha(1f).setDuration(350);
            cover.animate().alpha(0f).setStartDelay(1350).setDuration(350)
                .withEndAction(() -> root.removeView(cover));
        }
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
