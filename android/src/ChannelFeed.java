package org.decolibre.home;

import android.content.ContentResolver;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import java.io.*;
import java.net.*;
import java.util.*;

/** Read only recommendations actually published to Android TV by each app. */
final class ChannelFeed {
    static final class Item {
        final String title, art;
        final Intent intent;
        Item(String title,String art,Intent intent){
            this.title=title; this.art=art; this.intent=intent;
        }
    }
    static Map<String,List<Item>> load(ContentResolver resolver,String history){
        Map<String,List<Item>> rows=new LinkedHashMap<>();
        Set<String> supported=new LinkedHashSet<>(Arrays.asList("com.google.android.youtube.tv","com.netflix.ninja"));
        Set<String> order=new LinkedHashSet<>(Arrays.asList(history.split(",")));
        order.addAll(supported);
        if(android.os.Build.VERSION.SDK_INT<26)return rows;
        for(String pkg:order)if(supported.contains(pkg))rows.put(pkg,new ArrayList<>());
        rows.put("com.android.vending",new ArrayList<>());
        String[] fields={"package_name","title","intent_uri","poster_art_uri"};
        try(Cursor c=resolver.query(Uri.parse("content://android.media.tv/preview_program"),fields,null,null,null)){
            if(c!=null)while(c.moveToNext()){
                String pkg=c.getString(0);
                List<Item> items=rows.get(pkg);
                if(items==null || items.size()>=8 || c.isNull(1) || c.isNull(2))continue;
                try {
                    Uri data=Intent.parseUri(c.getString(2),Intent.URI_INTENT_SCHEME).getData();
                    if(data==null || data.getScheme()==null)continue;
                    if(pkg.equals("com.android.vending")){
                        boolean market="market".equals(data.getScheme()) && "details".equals(data.getHost());
                        boolean play="https".equals(data.getScheme()) && "play.google.com".equals(data.getHost())
                            && "/store/apps/details".equals(data.getPath());
                        if((!market && !play) || data.getQueryParameter("id")==null)continue;
                    } else if(!Arrays.asList("https","http","vnd.youtube","youtube","nflx","netflix").contains(data.getScheme()))continue;
                    items.add(new Item(c.getString(1),c.getString(3),
                         new Intent(Intent.ACTION_VIEW,data).setPackage(pkg)));
                } catch(URISyntaxException ignored){}
            }
        } catch(RuntimeException unavailable){
            android.util.Log.i("DecoLibre","TV provider unavailable: "+unavailable.getClass().getSimpleName());
        }
        Iterator<List<Item>> it=rows.values().iterator();
        while(it.hasNext())if(it.next().isEmpty())it.remove();
        return rows;
    }
    static Bitmap image(String url){
        HttpURLConnection conn=null;
        try{
            URL u=new URL(url);
            if(!"https".equals(u.getProtocol()))return null;
            conn=(HttpURLConnection)u.openConnection();
            conn.setConnectTimeout(2000);
            conn.setReadTimeout(3000);
            conn.setInstanceFollowRedirects(false);
            if(conn.getResponseCode()!=200)return null;
            try(InputStream in=conn.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
                byte[] buffer=new byte[8192];
                for(int n;(n=in.read(buffer))!=-1;){
                    if(out.size()+n>1048576)return null;
                    out.write(buffer,0,n);
                }
                byte[] data=out.toByteArray();
                BitmapFactory.Options opts=new BitmapFactory.Options();
                opts.inJustDecodeBounds=true;
                BitmapFactory.decodeByteArray(data,0,data.length,opts);
                if(opts.outWidth<1 || opts.outHeight<1 || opts.outWidth>4096 || opts.outHeight>4096)return null;
                opts.inJustDecodeBounds=false;
                opts.inSampleSize=1;
                while(Math.max(opts.outWidth,opts.outHeight)/opts.inSampleSize>520)opts.inSampleSize*=2;
                return BitmapFactory.decodeByteArray(data,0,data.length,opts);
            }
        }catch(IOException|RuntimeException error){return null;}
        finally{if(conn!=null)conn.disconnect();}
    }
}
