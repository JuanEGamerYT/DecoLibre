package org.decolibre.home;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Xml;
import org.xmlpull.v1.XmlPullParser;
import java.io.*;
import java.net.*;
import java.util.*;

final class ChannelFeed {
    static final class Item {
        final String channel, title, id;
        final Bitmap image;
        Item(String channel, String title, String id, Bitmap image) {
            this.channel=channel;
            this.title=title;
            this.id=id;
            this.image=image;
        }
    }

    private static byte[] get(String url, int limit) throws IOException {
        HttpURLConnection conn=(HttpURLConnection)new URL(url).openConnection();
        conn.setConnectTimeout(5500);
        conn.setReadTimeout(6500);
        conn.setInstanceFollowRedirects(false);
        conn.setRequestProperty("User-Agent","DecoLibre/0.2 (Android TV launcher)");
        try {
            if (conn.getResponseCode()!=200) throw new IOException("HTTP " + conn.getResponseCode());
            try (InputStream in=conn.getInputStream();
                 ByteArrayOutputStream out=new ByteArrayOutputStream()) {
                byte[] buf=new byte[8192];
                int n;
                while ((n=in.read(buf))!=-1) {
                    if (out.size()+n>limit) throw new IOException("Respuesta demasiado grande");
                    out.write(buf,0,n);
                }
                return out.toByteArray();
            }
        } finally { conn.disconnect(); }
    }

    static Item latest(String channelId) throws Exception {
        if (!channelId.matches("UC[A-Za-z0-9_-]{22}")) throw new IOException("Canal inválido");
        byte[] xml=get("https://www.youtube.com/feeds/videos.xml?channel_id="+channelId,1048576);
        XmlPullParser p=Xml.newPullParser();
        p.setFeature(XmlPullParser.FEATURE_PROCESS_DOCDECL,false);
        p.setInput(new ByteArrayInputStream(xml),"UTF-8");
        String channel="",title="",id="";
        boolean entry=false;
        for (int event=p.next();event!=XmlPullParser.END_DOCUMENT;event=p.next()) {
            if (event==XmlPullParser.START_TAG) {
                String name=p.getName();
                if (name.equals("entry")) entry=true;
                if (name.equals("title")) {
                    if (!entry) channel=p.nextText();
                    else if (title.isEmpty()) title=p.nextText();
                }
                if (entry && name.equals("videoId")) id=p.nextText();
            } else if (event==XmlPullParser.END_TAG && p.getName().equals("entry")) break;
        }
        if (!id.matches("[A-Za-z0-9_-]{11}") || title.isEmpty() || channel.isEmpty())
            throw new IOException("Sin videos");
        byte[] img=get("https://i.ytimg.com/vi/"+id+"/mqdefault.jpg",524288);
        BitmapFactory.Options o=new BitmapFactory.Options();
        o.inJustDecodeBounds=true;
        BitmapFactory.decodeByteArray(img,0,img.length,o);
        if (o.outWidth<1 || o.outHeight<1 || o.outWidth>640 || o.outHeight>480)
            throw new IOException("Miniatura inválida");
        Bitmap bitmap=BitmapFactory.decodeByteArray(img,0,img.length);
        if (bitmap==null) throw new IOException("Imagen ilegible");
        return new Item(channel,title,id,bitmap);
    }
}
