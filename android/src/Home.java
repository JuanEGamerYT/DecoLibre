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
    private boolean resumedOnce;
    private LinearLayout page;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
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
            if(prefs.getBoolean("setupDone",false))show(selected);
            else {
                pendingProfile=selected;
                setup(prefs.getInt("setupStep",0));
            }
        } catch (Exception error) {
            message("No se pudo abrir la interfaz");
            finish();
        }
    }

    private JSONObject pendingProfile;

    private void setup(int step) {
        prefs.edit().putInt("setupStep",step).apply();
        LinearLayout panel=new LinearLayout(this);
        panel.setBackgroundColor(Color.parseColor(pendingProfile.optString("background","#101012")));
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER);
        ImageView logo=new ImageView(this);
        logo.setImageResource(R.drawable.deco_icon);
        panel.addView(logo,unit(82),unit(82));
        panel.addView(label("DecoLibre 0.2 Candy    ·    "+(step+1)+" de 3",20),-1,unit(56));
        String[] titles={"Conectá tu televisor","Tu perfil en DecoLibre","Cuenta de Google"};
        String[] hints={"Elegí Wi-Fi o continuá con Ethernet. También podés hacerlo después.",
            "Este nombre solo se guarda en el inicio de este dispositivo.",
            "Usá una cuenta de prueba. El acceso depende de Google y de este equipo."};
        panel.addView(label(titles[step],38),-1,unit(74));
        panel.addView(label(hints[step],21),-1,unit(60));
        if(step==1){
            EditText name=new EditText(this);
            name.setText(prefs.getString("localName",""));
            name.setHint("Nombre opcional");
            name.setTextColor(Color.WHITE);
            name.setHintTextColor(Color.LTGRAY);
            name.setSingleLine();
            name.setGravity(Gravity.CENTER);
            name.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(16)});
            panel.addView(name,unit(410),unit(66));
            nav(panel,"Continuar",410,0,()->{
                prefs.edit().putString("localName",name.getText().toString().trim()).apply();
                setup(2);
            });
        } else if(step==0){
            nav(panel,"Configurar Wi-Fi",410,0,()->open(new Intent(Settings.ACTION_WIFI_SETTINGS)));
            nav(panel,"Continuar",410,0,()->setup(1));
        } else {
            nav(panel,"Agregar cuenta de Google",410,0,()->open(new Intent(Settings.ACTION_ADD_ACCOUNT)
                .putExtra(Settings.EXTRA_ACCOUNT_TYPES,new String[]{"com.google"})));
            nav(panel,"Ir al inicio",410,0,this::finishSetup);
        }
        if(step>0)nav(panel,"Atrás",410,0,()->setup(step-1));
        nav(panel,"Omitir configuración",410,0,this::finishSetup);
        setContentView(panel);
        panel.getChildAt(4).requestFocus();
    }

    @Override public void onBackPressed(){
        if(pendingProfile==null){super.onBackPressed();return;}
        int step=prefs.getInt("setupStep",0);
        if(step>0)setup(step-1);
    }

    private void finishSetup(){
        try {
            show(pendingProfile);
            pendingProfile=null;
            prefs.edit().putBoolean("setupDone",true).remove("setupStep").apply();
        } catch(JSONException e){message("No se pudo abrir el inicio");}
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
        g.setBackgroundColor(Color.TRANSPARENT);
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

    private void web(String query) {
        Intent i=new Intent(Intent.ACTION_SEARCH).setPackage("com.google.android.youtube.tv");
        i.putExtra("query",query);
        if (i.resolveActivity(getPackageManager())!=null) open(i);
        else open(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse("https://www.youtube.com/results")
            .buildUpon().appendQueryParameter("search_query",query).build()));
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

    private FrameLayout feature;
    private ImageView backdrop;
    private TextView headline, source, detail;
    private volatile Object featured;
    private void buildFeature(){
        feature=new FrameLayout(this);
        backdrop=new ImageView(this);
        backdrop.setScaleType(ImageView.ScaleType.CENTER_CROP);
        feature.addView(backdrop,new FrameLayout.LayoutParams(unit(728),-1,Gravity.END));
        View shade=new View(this);
        shade.setBackground(new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,
            new int[]{background,background,background,background & 0x00ffffff}));
        feature.addView(shade,-1,-1);
        View edges=new View(this);
        edges.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{background,background & 0x00ffffff,background & 0x00ffffff,background}));
        feature.addView(edges,-1,-1);
        LinearLayout caption=new LinearLayout(this);
        caption.setOrientation(LinearLayout.VERTICAL);
        caption.setGravity(Gravity.CENTER_VERTICAL);
        caption.setPadding(unit(84),0,0,0);
        source=label("",19);
        headline=label("",42);
        detail=label("",20);
        for(TextView text:new TextView[]{source,headline,detail}){
            text.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
            text.setTextColor(text==headline?Color.WHITE:0xffcac9cf);
            caption.addView(text,-1,unit(text==headline?68:34));
        }
        feature.addView(caption,unit(694),-1);
        page.addView(feature,-1,unit(224));
        feature.setVisibility(View.GONE);
    }

    private void preview(Object id,String category,String title,String hint,android.graphics.drawable.Drawable art){
        featured=id;
        source.setText(category);
        headline.setText(title);
        detail.setText(hint);
        backdrop.setScaleType(ImageView.ScaleType.CENTER_CROP);
        backdrop.setImageDrawable(art);
        feature.setVisibility(View.VISIBLE);
    }

    private void previewApp(String pkg,String title){
        preview(pkg,"DecoLibre",title,"OK para abrir   ·   Mantené OK para mover",null);
        appWorker.execute(()->{
            if(!pkg.equals(featured))return;
            try{
                PackageManager pm=getPackageManager();
                Intent launch=pm.getLeanbackLaunchIntentForPackage(pkg);
                android.graphics.drawable.Drawable banner=launch==null?null:pm.getActivityBanner(launch);
                if(banner==null)banner=pm.getApplicationBanner(pkg);
                boolean compact=banner==null;
                android.graphics.drawable.Drawable art=compact?pm.getApplicationIcon(pkg):banner;
                runOnUiThread(()->{
                    if(pkg.equals(featured) && !isDestroyed()){
                        backdrop.setScaleType(compact?ImageView.ScaleType.CENTER_INSIDE:ImageView.ScaleType.CENTER_CROP);
                        backdrop.setImageDrawable(art);
                    }
                });
            }catch(PackageManager.NameNotFoundException ignored){}
        });
    }

    private void appCircle(LinearLayout line,String pkg,String name,android.graphics.drawable.Drawable d) {
        FrameLayout b=card(line,104,104,name,background,()->launch(pkg));
        b.setTag(pkg);
        View.OnFocusChangeListener focus=b.getOnFocusChangeListener();
        b.setOnFocusChangeListener((v,on)->{
            focus.onFocusChange(v,on);
            if(on)previewApp(pkg,name);
        });
        ImageView iv=new ImageView(this);
        iv.setImageDrawable(d);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        b.addView(iv,new FrameLayout.LayoutParams(-1,-1));
        b.setOnLongClickListener(v->{
            moving=pkg;
            appsTitle.setText("Mover "+name+"   ·   ←  →   ·   OK para guardar");
            return true;
        });
    }

    private void accountButton(LinearLayout header) {
        ImageView account=new ImageView(this);
        account.setContentDescription("Cuenta de Google");
        account.setFocusable(true);
        account.setImageResource(R.drawable.profile);
        account.setPadding(unit(11),unit(11),unit(11),unit(11));
        account.setBackground(shape(0xff242427,32,0));
        account.setOnFocusChangeListener((v,on)->{
            v.setBackground(shape(0xff242427,32,on ? Color.WHITE : 0));
            v.setScaleX(on ? 1.1f : 1f);
            v.setScaleY(on ? 1.1f : 1f);
        });
        account.setOnClickListener(v->new AlertDialog.Builder(this)
            .setTitle("Cuenta de Google")
            .setItems(new String[]{"Agregar cuenta","Ajustes del dispositivo"},(dialog,index)->{
                if(index==0)open(new Intent(Settings.ACTION_ADD_ACCOUNT)
                    .putExtra(Settings.EXTRA_ACCOUNT_TYPES,new String[]{"com.google"}));
                else open(new Intent(Settings.ACTION_SETTINGS));
            }).show());
        LinearLayout.LayoutParams params=new LinearLayout.LayoutParams(unit(52),unit(52));
        params.rightMargin=unit(28);
        header.addView(account,params);
        pendingAccount=account;
    }

    private ImageView pendingAccount;
    private void loadAccount(ImageView account) {
        appWorker.execute(()->{
            try {
                for(android.accounts.AuthenticatorDescription auth:
                        android.accounts.AccountManager.get(this).getAuthenticatorTypes()){
                    if(!"com.google".equals(auth.type) || !"com.google.android.gms".equals(auth.packageName))continue;
                    android.graphics.drawable.Drawable icon=getPackageManager().getDrawable(auth.packageName,auth.iconId,null);
                    if(icon!=null)runOnUiThread(()->{
                        if(!isDestroyed() && account.isAttachedToWindow())account.setImageDrawable(icon);
                    });
                    break;
                }
            } catch(RuntimeException ignored) { /* Keep the local profile icon. */ }
        });
    }

    private void show(JSONObject p) throws JSONException {
        background = Color.parseColor(p.getString("background"));
        accent = Color.parseColor(p.getString("accent"));
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(background);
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
        badge.rightMargin = unit(12);
        header.addView(avatar,badge);
        accountButton(header);
        LinearLayout tabs = group(header);
        nav(tabs,"Buscar",56,R.drawable.search,this::search);
        TextView first = nav(tabs,"Inicio",108,0,() -> scroll.smoothScrollTo(0,0));
        nav(tabs,"Apps",92,0,this::apps);
        nav(tabs,"Interfaz",112,0,this::choose);
        header.addView(new Space(this),new LinearLayout.LayoutParams(0,1,1));
        LinearLayout controls = group(header);
        nav(controls,"Red",56,R.drawable.network,() -> open(new Intent(Settings.ACTION_WIFI_SETTINGS)));
        nav(controls,"Ajustes",56,R.drawable.settings,() -> open(new Intent(Settings.ACTION_SETTINGS)));
        TextClock clock = new TextClock(this);
        clock.setFormat12Hour("HH:mm");
        clock.setFormat24Hour("HH:mm");
        clock.setTextSize(0,unit(24));
        clock.setTextColor(Color.WHITE);
        header.addView(clock);
        String localName=prefs.getString("localName","");
        if(!localName.isEmpty())header.addView(label("  "+localName,21),unit(150),-2);
        currentProfile = p;
        featured=null;
        buildFeature();
        shortcuts=rail("Tus apps");
        appsTitle=(TextView)page.getChildAt(page.getChildCount()-2);
        suggestions=new LinearLayout(this);
        suggestions.setOrientation(LinearLayout.VERTICAL);
        page.addView(suggestions,-1,-2);
        setContentView(root);
        first.requestFocus();
        refreshApps();
    }
    private JSONObject currentProfile;
    private TextView appsTitle;
    private LinearLayout shortcuts,suggestions;
    private String moving;
    private volatile int generation;
    private final java.util.concurrent.ExecutorService worker=java.util.concurrent.Executors.newSingleThreadExecutor();

    private final java.util.concurrent.ExecutorService appWorker=java.util.concurrent.Executors.newSingleThreadExecutor();
    private volatile int appGeneration;

    private final android.os.Handler deferred = new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable loadExtras = () -> {
        if(isDestroyed() || isFinishing() || shortcuts==null)return;
        if(pendingAccount!=null){
            loadAccount(pendingAccount);
            pendingAccount=null;
        }
        refreshFeed();
    };

    private void cancelExtras(){
        deferred.removeCallbacks(loadExtras);
        generation++;
    }

    private void refreshApps() {
        cancelExtras();
        final int token=++appGeneration;
        final JSONArray tiles=currentProfile.optJSONArray("tiles");
        appWorker.execute(()->loadApps(token,tiles));
    }

    private void loadApps(int token,JSONArray tiles) {
        if(token!=appGeneration)return;
        PackageManager pm=getPackageManager();
        Map<String,String> labels=new LinkedHashMap<>();

        for(int i=0;i<tiles.length();i++){
            JSONObject tile=tiles.optJSONObject(i);
            String pkg=tile.optString("package");
            if(pm.getLeanbackLaunchIntentForPackage(pkg)!=null || pm.getLaunchIntentForPackage(pkg)!=null)
                labels.put(pkg,tile.optString("label"));
        }
        for(String category:new String[]{Intent.CATEGORY_LEANBACK_LAUNCHER,Intent.CATEGORY_LAUNCHER})
            for(ResolveInfo r:pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(category),0)){
                String pkg=r.activityInfo.packageName;
                if(!pkg.equals(getPackageName()) && !pkg.equals("com.android.tv.settings") &&
                    !pkg.equals("com.android.inputmethod.latin") && !labels.containsKey(pkg))
                    labels.put(pkg,r.loadLabel(pm).toString());
            }
        Map<String,android.graphics.drawable.Drawable> icons=new LinkedHashMap<>();
        for(String pkg:labels.keySet()){
            if(token!=appGeneration)return;
            try { icons.put(pkg,pm.getApplicationIcon(pkg)); }
            catch(PackageManager.NameNotFoundException ignored) {}
        }
        runOnUiThread(()->{
            if(token!=appGeneration || isDestroyed() || isFinishing())return;
            if(moving==null)renderApps(labels,icons);
            deferred.postDelayed(loadExtras,1500);
        });
    }

    private void renderApps(Map<String,String> labels,Map<String,android.graphics.drawable.Drawable> icons){
        java.util.LinkedHashSet<String> order=new java.util.LinkedHashSet<>(
            Arrays.asList(prefs.getString("order","").split(",")));
        order.addAll(labels.keySet());
        View prev=shortcuts.getFocusedChild();
        shortcuts.removeAllViews();
        for(String pkg:order) if(icons.containsKey(pkg)) appCircle(shortcuts,pkg,labels.get(pkg),icons.get(pkg));
        if(featured==null && shortcuts.getChildCount()>0){
            String pkg=(String)shortcuts.getChildAt(0).getTag();
            previewApp(pkg,labels.get(pkg));
        }
        if(prev!=null && shortcuts.findViewWithTag(prev.getTag())!=null)
            shortcuts.findViewWithTag(prev.getTag()).requestFocus();
    }

    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        if(moving==null) return super.dispatchKeyEvent(e);
        int k=e.getKeyCode();
        if(e.getAction()!=KeyEvent.ACTION_DOWN) return true;
        View v=shortcuts.findViewWithTag(moving);
        int i=shortcuts.indexOfChild(v);
        if(k==KeyEvent.KEYCODE_DPAD_LEFT || k==KeyEvent.KEYCODE_DPAD_RIGHT) {
            int j=i+(k==KeyEvent.KEYCODE_DPAD_LEFT?-1:1);
            if(i>=0 && j>=0 && j<shortcuts.getChildCount()){
                shortcuts.removeView(v);
                shortcuts.addView(v,j);
                v.requestFocus();
                appsTitle.setText("Mover   ·   ←  →   ·   OK para guardar");
            }
        } else if(k==KeyEvent.KEYCODE_ENTER || k==KeyEvent.KEYCODE_DPAD_CENTER ||
                  k==KeyEvent.KEYCODE_BACK || k==KeyEvent.KEYCODE_ESCAPE){
            moving=null;
            if(k==KeyEvent.KEYCODE_BACK || k==KeyEvent.KEYCODE_ESCAPE) refreshApps();
            else {
                List<String> ids=new ArrayList<>();
                for(int a=0;a<shortcuts.getChildCount();a++) ids.add((String)shortcuts.getChildAt(a).getTag());
                prefs.edit().putString("order",android.text.TextUtils.join(",",ids)).apply();
            }
            appsTitle.setText("Tus apps");
        }
        return true;
    }

    private void refreshFeed(){
        final int token=++generation;
        final String history=prefs.getString("last","");
        worker.execute(()->{
            if(token!=generation)return;
            android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_BACKGROUND);
            Map<String,List<ChannelFeed.Item>> rows=ChannelFeed.load(getContentResolver(),history);
            runOnUiThread(()->{
                if(token!=generation || isDestroyed())return;
                suggestions.removeAllViews();
                LinearLayout saved=page;
                page=suggestions;
                for(Map.Entry<String,List<ChannelFeed.Item>> entry:rows.entrySet()){
                    String pkg=entry.getKey();
                    String channel=pkg.equals("com.android.vending")?"Apps de Google Play":
                        pkg.equals("com.netflix.ninja")?"Explorar en Netflix":"Explorar en YouTube";
                    LinearLayout row=rail(channel);
                    for(ChannelFeed.Item item:entry.getValue()){
                        FrameLayout tile=card(row,264,148,item.title,0xff202124,()->{
                            if(open(item.intent)) remember(pkg);
                        });
                        ImageView picture=new ImageView(this);
                        picture.setScaleType(ImageView.ScaleType.CENTER_CROP);
                        tile.addView(picture,-1,-1);
                        View.OnFocusChangeListener focus=tile.getOnFocusChangeListener();
                        tile.setOnFocusChangeListener((v,on)->{
                            focus.onFocusChange(v,on);
                            if(on)preview(item,channel,item.title,"OK para abrir en la aplicación",picture.getDrawable());
                        });
                        TextView title=label(item.title,17);
                        title.setBackgroundColor(0xbb000000);
                        tile.addView(title,new FrameLayout.LayoutParams(-1,unit(42),Gravity.BOTTOM));
                        if(item.art!=null)worker.execute(()->{
                            if(token!=generation)return;
                            Bitmap bitmap=ChannelFeed.image(item.art);
                            if(bitmap!=null)runOnUiThread(()->{if(token==generation){
                                picture.setImageBitmap(bitmap);
                                if(featured==item)backdrop.setImageBitmap(bitmap);
                            }});
                        });
                    }
                }
                if(!rows.containsKey("com.android.vending") &&
                    (getPackageManager().getLeanbackLaunchIntentForPackage("com.android.vending")!=null ||
                    getPackageManager().getLaunchIntentForPackage("com.android.vending")!=null))
                    storeTile(rail("Google Play"),"Explorar la tienda",()->launch("com.android.vending"));
                page=saved;
            });
        });
    }

    private void storeTile(LinearLayout row,String text,Runnable action){
        FrameLayout tile=card(row,252,76,text,0xff242427,action);
        tile.addView(label(text,20),-1,-1);
    }
    @Override protected void onResume(){
        super.onResume();
        if(resumedOnce && shortcuts!=null)refreshApps();
        resumedOnce=true;
    }
    @Override protected void onPause(){
        cancelExtras();
        appGeneration++;
        super.onPause();
    }
    @Override protected void onDestroy(){
        cancelExtras();
        appGeneration++;
        appWorker.shutdownNow();
        worker.shutdownNow();
        super.onDestroy();
    }
    private void remember(String pkg){
        List<String> ids=new ArrayList<>();
        ids.add(pkg);
        for(String id:prefs.getString("last","").split(","))
            if(!id.isEmpty() && !id.equals(pkg) && ids.size()<12)ids.add(id);
        prefs.edit().putString("last",android.text.TextUtils.join(",",ids)).apply();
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
                if (!id.isEmpty() && !id.equals(pkg) && ids.size()<12) ids.add(id);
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
        String[] items = new String[presets.size()+2];
        for (int i=0;i<presets.size();i++) items[i]=presets.get(i).optString("name");
        items[presets.size()]="Importar JSON desde archivo";
        items[presets.size()+1]="Restablecer orden de apps";
        new AlertDialog.Builder(this).setTitle("Interfaz").setItems(items,(d,i) -> {
            if (i < presets.size()) apply(presets.get(i));
            else if (i==presets.size()+1) {
                prefs.edit().remove("order").apply();
                refreshApps();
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
