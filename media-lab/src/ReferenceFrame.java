package org.decolibre.medialab;

import android.graphics.Bitmap;
import android.graphics.Rect;
import android.media.Image;
import android.widget.FrameLayout;
import android.widget.ImageView;
import java.nio.ByteBuffer;

/** Independent SDR control using the first decoded frame of each local BT.601 clip. */
final class ReferenceFrame {
    private static int channel(int scaled) {
        return Math.max(0, Math.min(255, (scaled + 128) >> 8));
    }

    static boolean show(Image frame, FrameLayout panel) {
        if (frame == null || frame.getFormat() != android.graphics.ImageFormat.YUV_420_888)
            return false;
        Image.Plane[] planes = frame.getPlanes();
        ByteBuffer[] bytes = new ByteBuffer[3];
        int[] stride = new int[3], step = new int[3], value = new int[3];
        for (int i = 0; i < 3; i++) {
            bytes[i] = planes[i].getBuffer().slice();
            stride[i] = planes[i].getRowStride();
            step[i] = planes[i].getPixelStride();
        }
        Rect crop = frame.getCropRect();
        int w = 160, h = 90, red = 0, blue = 0;
        int[] rgb = new int[w * h];
        for (int y = 0; y < h; ++y) {
            int sy = crop.top + y * crop.height() / h;
            for (int x = 0; x < w; ++x) {
                int sx = crop.left + x * crop.width() / w;
                for (int i = 0; i < 3; i++) {
                    int shift = i == 0 ? 0 : 1;
                    value[i] = bytes[i].get((sy >> shift) * stride[i] + (sx >> shift) * step[i]) & 255;
                }
                int l = 298 * (value[0] - 16), u = value[1] - 128, v = value[2] - 128;
                int r = channel(l + 409 * v), g = channel(l - 100 * u - 208 * v);
                int b = channel(l + 516 * u);
                if (r - b > 60) red++;
                if (b - r > 60) blue++;
                rgb[y * w + x] = android.graphics.Color.rgb(r, g, b);
            }
        }
        Bitmap reference = Bitmap.createBitmap(rgb, w, h, Bitmap.Config.RGB_565);
        panel.post(() -> {
            ImageView view = new ImageView(panel.getContext());
            view.setImageBitmap(reference);
            panel.removeAllViews();
            panel.addView(view, 320, 180);
        });
        return red > 800 && blue > 800;
    }
}
