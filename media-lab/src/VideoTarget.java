package org.decolibre.medialab;

import android.graphics.Bitmap;
import android.graphics.SurfaceTexture;
import android.view.Surface;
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
    private volatile Surface surface;
    private volatile boolean closed;
    private boolean pending;
    private volatile int updates, reads, varied;

    String failure() {
        if (updates == 0) return "sin actualización de textura";
        if (reads == 0) return "sin lectura de píxeles";
        return varied == 0 ? "imagen uniforme" : "sin patrón esperado";
    }

    VideoTarget(FrameLayout box) {
        this.box = box;
        box.post(() -> {
            if (closed) return;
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

    boolean visible() throws InterruptedException { return image.await(15, TimeUnit.SECONDS); }

    @Override public void close() {
        closed = true;
        box.post(() -> {
            if (surface != null) surface.release();
            if (view != null) box.removeView(view);
        });
    }
}
