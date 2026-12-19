package org.decolibre.medialab;

import android.graphics.Bitmap;
import android.graphics.SurfaceTexture;
import android.view.Surface;
import android.view.SurfaceView;
import android.view.SurfaceHolder;
import android.view.PixelCopy;
import android.os.Handler;
import android.os.Looper;
import android.view.TextureView;
import android.widget.FrameLayout;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** A new texture per decoder prevents a previous clip from satisfying this test. */
final class VideoTarget implements TextureView.SurfaceTextureListener, AutoCloseable {
    private final FrameLayout box;
    private final CountDownLatch ready = new CountDownLatch(1);
    private final CountDownLatch image = new CountDownLatch(1);
    private TextureView view;
    private SurfaceView layer;
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile String copy = "sin datos";
    volatile int rendered;
    private volatile Surface surface;
    private volatile boolean closed;
    private boolean pending;
    private volatile int updates, reads, varied;

    String failure() {
        if (layer != null && reads == 0) return "PixelCopy " + copy;
        if (updates == 0) return "sin actualización de textura";
        if (reads == 0) return "sin lectura de píxeles";
        return varied == 0 ? "imagen uniforme" : "sin patrón esperado";
    }

    VideoTarget(FrameLayout box, boolean separate) {
        this.box = box;
        box.post(() -> {
            if (closed) return;
            if (separate) {
                layer = new SurfaceView(box.getContext());
                SurfaceHolder holder = layer.getHolder();
                holder.setFixedSize(1280, 720);
                holder.addCallback(new SurfaceHolder.Callback() {
                    public void surfaceCreated(SurfaceHolder h) {
                        surface = h.getSurface();
                        ready.countDown();
                    }
                    public void surfaceChanged(SurfaceHolder h, int f, int w, int height) {}
                    public void surfaceDestroyed(SurfaceHolder h) { surface = null; }
                });
                box.addView(layer, 320, 180);
                return;
            }
            view = new TextureView(box.getContext());
            view.setSurfaceTextureListener(this);
            box.addView(view, 320, 180);
        });
    }

    Surface open() throws Exception {
        if (!ready.await(20, TimeUnit.SECONDS) || surface == null || !surface.isValid())
            throw new IllegalStateException("Surface");
        return surface;
    }

    @Override public void onSurfaceTextureAvailable(SurfaceTexture texture, int w, int h) {
        if (closed) return;
        texture.setDefaultBufferSize(1280, 720);
        surface = new Surface(texture);
        ready.countDown();
    }

    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture texture, int w, int h) {}
    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture texture) { return true; }

    @Override public void onSurfaceTextureUpdated(SurfaceTexture texture) {
        if (closed || image.getCount() == 0) return;
        updates++;
        // Read after the drawing pass. Coalesce fast consecutive callbacks.
        if (!pending) {
            pending = true;
            view.post(this::sample);
        }
    }

    private void sample() {
        pending = false;
        if (closed || image.getCount() == 0) return;
        Bitmap bitmap;
        try { bitmap = view.getBitmap(32, 18); }
        catch (RuntimeException unavailable) { return; }
        if (bitmap == null) return;
        inspect(bitmap);
    }

    private void snapshot() {
        if (closed || image.getCount() == 0) return;
        Bitmap b = Bitmap.createBitmap(32, 18, Bitmap.Config.ARGB_8888);
        try {
            PixelCopy.request(layer, b, result -> {
                copy = String.valueOf(result);
                if (result == PixelCopy.SUCCESS) {
                    updates++;
                    inspect(b);
                } else b.recycle();
                if (!closed && image.getCount() != 0) main.postDelayed(this::snapshot, 500);
            }, main);
        } catch (IllegalArgumentException e) {
            copy = "superficie inválida";
            b.recycle();
        }
    }

    private void inspect(Bitmap bitmap) {
        try {
            // testsrc2 contains large colored bars. A black or uniform texture must fail.
            int red = 0, blue = 0;
            int first = bitmap.getPixel(0, 0);
            boolean uniform = true;
            for (int y = 0; y < 18; y++) {
                for (int x = 0; x < 32; x++) {
                    int c = bitmap.getPixel(x, y);
                    if (c != first) uniform = false;
                    int diff = ((c >> 16) & 255) - (c & 255);
                    if (diff > 60) red++;
                    if (diff < -60) blue++;
                }
            }
            if (!uniform) varied++;
            reads++;
            if (red > 32 && blue > 32) image.countDown();
        } finally { bitmap.recycle(); }
    }

    boolean visible() throws InterruptedException {
        if (layer != null) main.post(this::snapshot);
        return image.await(12, TimeUnit.SECONDS);
    }

    @Override public void close() {
        closed = true;
        box.post(() -> {
            if (layer != null) box.removeView(layer);
            else if (surface != null) surface.release();
            if (view != null) box.removeView(view);
        });
    }
}
