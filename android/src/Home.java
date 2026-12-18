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
    private boolean resumedOnce;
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

    private GradientDrawable shape(int fill,int radius,int stroke) {
        GradientDrawable d = new GradientDrawable();
        d.setCornerRadius(unit(radius));
        d.setColor(fill);
        if (stroke != 0) d.setStroke(unit(4),stroke);
        return d;
    }

    private TextView label(String text,int size) {
        TextView v = new TextView(this);
        v.setText(text);
        v.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        v.setTextSize(0,unit(size));
        v.setTextColor(Color.WHITE);
        v.setSingleLine();
        v.setEllipsize(android.text.TextUtils.TruncateAt.END);
        v.setGravity(Gravity.CENTER);
        return v;
    }

    private LinearLayout group(LinearLayout parent) {
        LinearLayout g = new LinearLayout(this);
        g.setBackground(shape(0x52b8bfd9,40,0));
        g.setPadding(unit(5),unit(5),unit(5),unit(5));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2,-2);
        lp.setMargins(0,0,unit(14),0);
        parent.addView(g,lp);
        return g;
    }

    private TextView nav(LinearLayout parent,String name,int w,int icon,Runnable action) {
        TextView v = label(icon == 0 ? name : "",21);
        v.setContentDescription(name);
        v.setFocusable(true);
        v.setOnClickListener(view -> action.run());
        if (icon != 0) {
            int m = (w-26)/2;
            v.setPadding(unit(m),0,unit(m),0);
            android.graphics.drawable.Drawable symbol = getDrawable(icon).mutate();
            symbol.setBounds(0,0,unit(26),unit(26));
            v.setCompoundDrawables(symbol,null,null,null);
        }
        v.setOnFocusChangeListener((view,focused) -> {
            v.setBackground(shape(focused ? 0xfff6f8ff : 0,35,0));
            v.setTextColor(focused ? 0xff192136 : Color.WHITE);
            if (icon != 0) v.getCompoundDrawables()[0].setTint(focused ? 0xff192136 : Color.WHITE);
        });
        parent.addView(v,unit(w),unit(52));
        return v;
    }

    private LinearLayout rail(String text) {
        TextView h = label(text,23);
        h.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        h.setPadding(unit(85),0,0,0);
        page.addView(h,-1,unit(40));
        HorizontalScrollView pane = new HorizontalScrollView(this);
        pane.setHorizontalScrollBarEnabled(false);
        pane.setFocusable(false);
        pane.setOverScrollMode(View.OVER_SCROLL_NEVER);
        pane.setHorizontalFadingEdgeEnabled(false);
        pane.setClipToPadding(false);
        pane.setPadding(unit(70),0,unit(70),0);
        LinearLayout line = new LinearLayout(this);
        pane.addView(line,-2,-2);
        page.addView(pane,-1,-2);
        return line;
    }

    private FrameLayout card(LinearLayout line,int width,int height,String name,int fill,Runnable run) {
        FrameLayout b = new FrameLayout(this);
        b.setContentDescription(name);
        b.setFocusable(true);
        b.setOnClickListener(v -> run.run());
        int radius = width==height ? width : 19;
        b.setBackground(shape(fill,radius,0));
        b.setClipToOutline(true);
        b.setOnFocusChangeListener((v,on) -> {
            if (width==height && appsTitle!=null)
                appsTitle.setText(on ? "Tus apps   ·   "+name : "Tus apps");
            if (on) b.post(() -> {
                if (b.isFocused()) b.requestRectangleOnScreen(new Rect(-unit(34),-unit(8),
                    b.getWidth()+unit(34),b.getHeight()+unit(10)),true);
            });
            if (on && width==height) {
                android.graphics.drawable.LayerDrawable ring = new android.graphics.drawable.LayerDrawable(
                    new android.graphics.drawable.Drawable[]{shape(0,radius,accent),shape(0,radius,0xff122034)});
                ring.setLayerInset(1,unit(4),unit(4),unit(4),unit(4));
                b.setForeground(ring);
            } else b.setForeground(on ? shape(0,radius,accent) : null);
            b.setScaleX(on ? 1.055f : 1f);
            b.setScaleY(on ? 1.055f : 1f);
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(unit(width),unit(height));
        int gap = unit(width==height ? 10 : 13);
        lp.setMargins(gap,unit(12),gap,unit(16));
        line.addView(b,lp);
        return b;
    }

    private void art(LinearLayout row,int width,int image,String name,Runnable action) {
        FrameLayout b = card(row,width,row==quick ? 94 : width*9/16,name,0xff1b2946,action);
        ImageView poster = new ImageView(this);
        poster.setImageResource(image);
        poster.setScaleType(ImageView.ScaleType.CENTER_CROP);
        b.addView(poster,-1,-1);
        TextView t = label(name,24);
        t.setGravity(row==quick ? Gravity.CENTER : Gravity.BOTTOM|Gravity.START);
        if (row!=quick) t.setPadding(unit(19),0,unit(12),unit(14));
        t.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                row==quick ? new int[]{0x6008172a,0xa5051123} : new int[]{0,0x05000000,0xcc020714}));
        b.addView(t,-1,-1);
    }

    private void web(String query) {
        android.net.Uri uri = android.net.Uri.parse("https://www.youtube.com/results")
            .buildUpon().appendQueryParameter("search_query",query).build();
        Intent i = new Intent(Intent.ACTION_VIEW,uri);
        if (getPackageManager().getLaunchIntentForPackage("com.phlox.tvwebbrowser.gecko")!=null)
            i.setPackage("com.phlox.tvwebbrowser.gecko");
        else if (getPackageManager().getLaunchIntentForPackage("com.android.chrome")!=null)
            i.setPackage("com.android.chrome");
        open(i);
    }

    private void search() {
        EditText input = new EditText(this);
        input.setSingleLine();
        input.setHint("Buscar en YouTube");
        new AlertDialog.Builder(this).setTitle("Buscar en YouTube").setView(input)
            .setNegativeButton("Cancelar",null).setPositiveButton("Buscar",(d,i) -> {
                String text = input.getText().toString().trim();
                if (!text.isEmpty()) web(text);
            }).show();
    }

    private void appCircle(LinearLayout line,String pkg,String name) {
        PackageManager pm = getPackageManager();
        try {
            android.graphics.drawable.Drawable d = pm.getApplicationIcon(pkg);
            int bg = pkg.equals("com.netflix.mediaclient") ? Color.BLACK :
                    pkg.equals("org.xbmc.kodi") ? 0xff193644 : 0xfff3f5fa;
            FrameLayout b = card(line,94,94,name,bg,() -> launch(pkg));
            ImageView iv = new ImageView(this);
            iv.setImageDrawable(d);
            int size = unit(68);
            b.addView(iv,new FrameLayout.LayoutParams(size,size,Gravity.CENTER));
            if (pkg.equals("com.google.android.youtube.tv"))
                b.setOnLongClickListener(v -> {web("videos populares"); return true;});
        } catch (PackageManager.NameNotFoundException ignored) {}
    }

    private void show(JSONObject p) throws JSONException {
        background = Color.parseColor(p.getString("background"));
        accent = Color.parseColor(p.getString("accent"));
        FrameLayout root = new FrameLayout(this);
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,
            new int[]{0xff374c61,background,0xff201f35}));
        View glow = new View(this);
        GradientDrawable mist = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{0x99825072,0x00342447});
        mist.setGradientType(GradientDrawable.RADIAL_GRADIENT);
        mist.setGradientCenter(.83f,.16f);
        mist.setGradientRadius(unit(810));
        glow.setBackground(mist);
        root.addView(glow,-1,-1);
        ScrollView scroll = new ScrollView(this);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setScrollBarStyle(View.SCROLLBARS_OUTSIDE_OVERLAY);
        root.addView(scroll,-1,-1);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(0,unit(43),0,unit(38));
        scroll.addView(page);
        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setPadding(unit(80),0,unit(80),unit(28));
        page.addView(header,-1,-2);
        ImageView avatar = new ImageView(this);
        avatar.setImageResource(R.drawable.deco_icon);
        avatar.setBackground(shape(0xff071321,60,0));
        avatar.setClipToOutline(true);
        LinearLayout.LayoutParams badge = new LinearLayout.LayoutParams(unit(56),unit(56));
        badge.rightMargin = unit(16);
        header.addView(avatar,badge);
        LinearLayout tabs = group(header);
        nav(tabs,"Buscar",56,R.drawable.search,this::search);
        TextView first = nav(tabs,"Página principal",207,0,() -> scroll.smoothScrollTo(0,0));
        nav(tabs,"Apps",92,0,this::apps);
        nav(tabs,"Interfaz",112,0,this::choose);
        LinearLayout controls = group(header);
        nav(controls,"Red",56,R.drawable.network,() -> open(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        nav(controls,"Ajustes",56,R.drawable.settings,() -> open(new Intent(Settings.ACTION_SETTINGS)));
        header.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        TextClock clock = new TextClock(this);
        clock.setFormat12Hour("HH:mm");
        clock.setFormat24Hour("HH:mm");
        clock.setTextSize(0,unit(24));
        clock.setTextColor(Color.WHITE);
        header.addView(clock);
        header.addView(label("   |   DecoLibre",24));
        currentProfile = p;
        cards.clear();
        LinearLayout topics = rail(p.getString("title"));
        int width = 1070 / p.getInt("columns");
        art(topics,width,R.drawable.andes,"Patagonia",() -> web("Patagonia argentina 4K"));
        art(topics,width,R.drawable.space,"Universo",() -> web("documentales del universo español"));
        art(topics,width,R.drawable.beats,"Música lo-fi",() -> web("lofi radio"));
        art(topics,width,R.drawable.sea,"Océanos",() -> web("océanos documentales español"));
        art(topics,width,R.drawable.city,"Ciudades",() -> web("ciudades del mundo 4k"));
        art(topics,width,R.drawable.wild,"Naturaleza",() -> web("naturaleza 4k relajante"));
        int pos=0;
        for (int i=0;i<CHANNELS.length;i++) {
            String key=CHANNELS[i];
            if (!prefs.getBoolean(key,i<4)) continue;
            FrameLayout tile=(FrameLayout)topics.getChildAt(pos++);
            cards.put(key,tile);
            if (cached.containsKey(key)) updateTile(tile,cached.get(key));
        }
        page.addView(new Space(this),-1,unit(14));
        shortcuts = rail("Tus apps");
        appsTitle=(TextView)page.getChildAt(page.getChildCount()-2);
        refreshApps();
        page.addView(new Space(this),-1,unit(15));
        quick = rail("Accesos rápidos");
        art(quick,267,R.drawable.city,"Aplicaciones",this::apps);
        art(quick,267,R.drawable.wild,"Personalizar",this::choose);
        art(quick,267,R.drawable.sea,"Wi-Fi",() -> open(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        art(quick,267,R.drawable.space,"Ajustes",() -> open(new Intent(Settings.ACTION_SETTINGS)));
        recent = new LinearLayout(this);
        recent.setOrientation(LinearLayout.VERTICAL);
        page.addView(recent,-1,-2);
        updateRecent();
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

    private static final String[] CHANNELS = {
        "UCQ1GpKa15ulyoQuxz7H4rng", "UCbdSYaPD-lr1kW27UJuk8Pw",
        "UC52hytXteCKmuOzMViTK8_w", "UCLA_DiR1FfKNvjuUpBHmylQ",
        "UCiaePeoCqpU8hBHiNrgkzrA"
    };
    private static final String[] NAMES = {"DW Documental","QuantumFracture","CdeCiencia","NASA","El Doce"};
    private final android.os.Handler timer = new android.os.Handler();
    private final java.util.concurrent.ExecutorService worker =
        java.util.concurrent.Executors.newFixedThreadPool(2);
    private final Map<String,ChannelFeed.Item> cached = new HashMap<>();
    private final Map<String,FrameLayout> cards = new LinkedHashMap<>();
    private final Runnable refresh = this::refreshFeed;
    private long lastSync;
    private JSONObject currentProfile;
    private TextView appsTitle;
    private LinearLayout shortcuts;
    private void refreshApps() {
        if (shortcuts == null) return;
        int index = shortcuts.indexOfChild(shortcuts.getFocusedChild());
        shortcuts.removeAllViews();
        Set<String> listed = new HashSet<>();
        JSONArray tiles=currentProfile.optJSONArray("tiles");
        for (int i=0;i<tiles.length();i++) {
            JSONObject t=tiles.optJSONObject(i);
            String pkg=t.optString("package");
            if (pkg.equals("com.netflix.mediaclient") &&
                    getPackageManager().getLeanbackLaunchIntentForPackage("com.netflix.ninja")!=null) {
                listed.add(pkg);
                continue;
            }
            if (listed.add(pkg)) appCircle(shortcuts,pkg,t.optString("label"));
        }
        for (ResolveInfo r : getPackageManager().queryIntentActivities(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),0)) {
            String pkg = r.activityInfo.packageName;
            if (shortcuts.getChildCount()>=18) break;
            if (pkg.equals("com.android.inputmethod.latin") || pkg.equals("com.android.tv.settings") || pkg.equals("com.gmailtv.launcher")) continue;
            if (!pkg.equals(getPackageName()) && listed.add(pkg))
                appCircle(shortcuts,pkg,r.loadLabel(getPackageManager()).toString());
        }
        if (index>=0 && index<shortcuts.getChildCount()) shortcuts.getChildAt(index).requestFocus();
    }

    private void channelOptions() {
        boolean[] selected=new boolean[CHANNELS.length];
        for (int i=0;i<selected.length;i++) selected[i]=prefs.getBoolean(CHANNELS[i],i<4);
        new AlertDialog.Builder(this).setTitle("Canales públicos de YouTube")
            .setMultiChoiceItems(NAMES,selected,(dlg,i,on) -> selected[i]=on)
            .setNegativeButton("Cancelar",null)
            .setPositiveButton("Guardar",(dlg,i) -> {
                SharedPreferences.Editor edit=prefs.edit();
                for(int j=0;j<selected.length;j++) edit.putBoolean(CHANNELS[j],selected[j]);
                edit.apply();
                lastSync=0;
                apply(currentProfile);
                refreshFeed();
            }).show();
    }

    private void refreshFeed() {
        timer.removeCallbacks(refresh);
        long now=android.os.SystemClock.elapsedRealtime();
        long delay=30*60*1000L;
        if (lastSync==0 || now-lastSync>=delay) {
            lastSync=now;
            for (String key:cards.keySet()) {
                worker.execute(() -> {
                    try {
                        ChannelFeed.Item item=ChannelFeed.latest(key);
                        runOnUiThread(() -> {
                            if (isDestroyed()) return;
                            cached.put(key,item);
                            FrameLayout b=cards.get(key);
                            if (b!=null) updateTile(b,item);
                        });
                    } catch (Exception e) {
                        android.util.Log.w("DecoLibre","Canal sin actualizar: "+e.getClass().getSimpleName());
                    }
                });
            }
        }
        timer.postDelayed(refresh,Math.max(1000,delay-(now-lastSync)));
    }

    private void updateTile(FrameLayout b,ChannelFeed.Item item) {
        b.removeAllViews();
        b.setContentDescription(item.channel+" · "+item.title);
        ImageView img=new ImageView(this);
        img.setImageBitmap(item.image);
        img.setScaleType(ImageView.ScaleType.CENTER_CROP);
        b.addView(img,-1,-1);
        TextView title=label(item.title,18);
        title.setSingleLine(false);
        title.setMaxLines(2);
        title.setPadding(unit(12),unit(28),unit(12),unit(10));
        title.setGravity(Gravity.START|Gravity.BOTTOM);
        title.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{0,0xd9050712,0xff050712}));
        b.addView(title,new FrameLayout.LayoutParams(-1,unit(88),Gravity.BOTTOM));
        TextView tag=label(item.channel,15);
        tag.setBackground(shape(0xe0101524,9,0));
        tag.setPadding(unit(9),unit(3),unit(9),unit(3));
        FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(-2,-2);
        lp.setMargins(unit(10),unit(10),unit(10),0);
        b.addView(tag,lp);
        b.setOnClickListener(v -> {
            Intent i=new Intent(Intent.ACTION_VIEW,android.net.Uri.parse("https://www.youtube.com/watch?v="+item.id));
            if (getPackageManager().getLaunchIntentForPackage("com.phlox.tvwebbrowser.gecko")!=null)
            i.setPackage("com.phlox.tvwebbrowser.gecko");
        else if (getPackageManager().getLaunchIntentForPackage("com.android.chrome")!=null)
                i.setPackage("com.android.chrome");
            open(i);
        });
    }

    @Override protected void onPause() {
        timer.removeCallbacks(refresh);
        super.onPause();
    }

    @Override protected void onDestroy() {
        timer.removeCallbacksAndMessages(null);
        worker.shutdownNow();
        super.onDestroy();
    }

    private LinearLayout quick, recent;
    private void updateRecent() {
        if (recent==null) return;
        recent.removeAllViews();
        String last=prefs.getString("last","");
        if (last.isEmpty()) return;
        LinearLayout saved=page;
        page=recent;
        LinearLayout line=rail("Volver a abrir");
        for (String pkg:last.split(",")) {
            try {
                PackageManager pm=getPackageManager();
                String name=pm.getApplicationLabel(pm.getApplicationInfo(pkg,0)).toString();
                FrameLayout item=card(line,250,88,name,0xff253750,() -> launch(pkg));
                item.addView(label(name,21),-1,-1);
            } catch (PackageManager.NameNotFoundException ignored) {}
        }
        page=saved;
    }

    @Override protected void onResume() {
        super.onResume();
        refreshFeed();
        if (resumedOnce && recent!=null) {
            refreshApps();
            updateRecent();
        }
        resumedOnce=true;
    }

    private boolean open(Intent intent) {
        try {
            if (intent == null) throw new ActivityNotFoundException();
            startActivity(intent);
            return true;
        } catch (RuntimeException error) {
            message("Aplicación no disponible en este equipo");
            return false;
        }
    }

    private void launch(String pkg) {
        PackageManager pm = getPackageManager();
        Intent intent = pm.getLeanbackLaunchIntentForPackage(pkg);
        if (open(intent != null ? intent : pm.getLaunchIntentForPackage(pkg))) {
            List<String> ids = new ArrayList<>();
            ids.add(pkg);
            for (String id:prefs.getString("last","").split(","))
                if (!id.isEmpty() && !id.equals(pkg) && ids.size()<6) ids.add(id);
            prefs.edit().putString("last",android.text.TextUtils.join(",",ids)).apply();
        }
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
        String[] items = new String[presets.size()+3];
        for (int i=0; i<presets.size(); i++) items[i] = presets.get(i).optString("name");
        items[presets.size()+1] = "Canales de YouTube";
        items[presets.size()+2] = "Borrar apps recientes";
        items[presets.size()] = "Importar JSON desde archivo";
        new AlertDialog.Builder(this).setTitle("Interfaz").setItems(items,(d,i) -> {
            if (i < presets.size()) apply(presets.get(i));
            else if (i==presets.size()+1) channelOptions();
            else if (i==presets.size()+2) {
                prefs.edit().remove("last").apply();
                updateRecent();
                message("Se borraron las apps recientes de DecoLibre");
            }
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
