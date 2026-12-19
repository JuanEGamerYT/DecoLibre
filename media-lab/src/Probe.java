package org.decolibre.medialab;

import android.app.Activity;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.media.*;
import android.opengl.*;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.view.WindowManager;
import android.widget.ScrollView;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.nio.ByteBuffer;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Offline, API 28. Never requests credentials, device IDs, licenses or provisioning. */
public final class Probe extends Activity {
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private TextView output;
    private FrameLayout box, reference;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        ScrollView scroll = new ScrollView(this);
        output = new TextView(this);
        output.setPadding(48, 32, 48, 32);
        output.setTextSize(14);
        output.setTextColor(Color.WHITE);
        scroll.setBackgroundColor(Color.rgb(16, 16, 18));
        scroll.addView(output);
        LinearLayout root = new LinearLayout(this);
        root.setBackgroundColor(Color.rgb(16, 16, 18));
        root.addView(scroll, new LinearLayout.LayoutParams(0, -1, 1));
        box = new FrameLayout(this);
        LinearLayout panels = new LinearLayout(this);
        panels.setOrientation(LinearLayout.VERTICAL);
        reference = new FrameLayout(this);
        panels.addView(box, 320, 180);
        panels.addView(reference, 320, 180);
        root.addView(panels, 320, -2);
        setContentView(root);
        worker.execute(() -> {
            report("DecoLibre 0.3 Aurora · Diagnóstico local de multimedia");
            test("EGL", Probe::graphics);
            test("ClearKey", () -> drm("e2719d58-a985-b3c9-781a-b030af78d30e", false));
            test("Widevine", () -> drm("edef8ba9-79d6-4ace-a3c8-27dcd51d21ed", true));
            test("Pantalla", () -> HdrCheck.display(getWindowManager().getDefaultDisplay()));
            test("HEVC 10 bits", () -> decoders("hdr10.mp4"));
            for (String clip : new String[]{"avc.mp4", "hevc.mp4", "vp9.webm"}) {
                test(clip, () -> decoders(clip));
            }
            report("Fin · Las muestras son locales y sin protección.");
        });
    }

    @Override public void onDestroy() {
        worker.shutdownNow();
        super.onDestroy();
    }

    private void report(String line) {
        Log.i("DLMedia", line);
        runOnUiThread(() -> { if (!isDestroyed()) output.append(line + "\n"); });
    }

    private interface Check { String run() throws Exception; }

    private void test(String label, Check check) {
        if (worker.isShutdown()) return;
        try {
            report(label + " · " + check.run());
        } catch (MediaCodec.CodecException e) {
            report(label + " · " + e.getDiagnosticInfo());
        } catch (Exception | LinkageError e) {
            report(label + " · " + e.getClass().getSimpleName());
        }
    }

    private static String drm(String id, boolean widevine) throws Exception {
        UUID uuid = UUID.fromString(id);
        if (!MediaDrm.isCryptoSchemeSupported(uuid)) return "sin proveedor disponible";
        try (MediaDrm drm = new MediaDrm(uuid)) {
            byte[] session = drm.openSession();
            try {
                String result = "sesión abierta";
                if (widevine) {
                    try {
                        String level = drm.getPropertyString("securityLevel");
                        if (level != null && level.matches("L[123]")) result += " · " + level;
                    } catch (IllegalArgumentException ignored) { }
                }
                if (widevine) {
                    try {
                        MediaCrypto crypto = new MediaCrypto(uuid, session);
                        try {
                            result += " · decodificador seguro requerido";
                            for (String mime : new String[]{"video/avc", "video/hevc", "video/x-vnd.on2.vp9"})
                                result += " " + mime.substring(6) + "=" +
                                    (crypto.requiresSecureDecoderComponent(mime) ? "sí" : "no");
                        } finally { crypto.release(); }
                    } catch (MediaCryptoException e) { result += " · MediaCrypto no disponible"; }
                }
                return result;
            } finally {
                drm.closeSession(session);
            }
        } catch (NotProvisionedException e) {
            return "requiere aprovisionamiento del proveedor";
        }
    }

    private static String graphics() {
        EGLDisplay d = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
        int[] n = new int[1];
        if (d == EGL14.EGL_NO_DISPLAY || !EGL14.eglInitialize(d, null, 0, null, 0))
            return "falló la inicialización";
        EGLContext ctx = EGL14.EGL_NO_CONTEXT;
        EGLSurface surface = EGL14.EGL_NO_SURFACE;
        try {
            EGLConfig[] configs = new EGLConfig[1];
            int[] attrs = {EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT,
                EGL14.EGL_SURFACE_TYPE, EGL14.EGL_PBUFFER_BIT, EGL14.EGL_RED_SIZE, 5,
                EGL14.EGL_GREEN_SIZE, 6, EGL14.EGL_BLUE_SIZE, 5, EGL14.EGL_NONE};
            if (!EGL14.eglChooseConfig(d, attrs, 0, configs, 0, 1, n, 0) || n[0] == 0)
                return "sin configuración GLES2";
            ctx = EGL14.eglCreateContext(d, configs[0], EGL14.EGL_NO_CONTEXT,
                new int[]{EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE}, 0);
            surface = EGL14.eglCreatePbufferSurface(d, configs[0],
                new int[]{EGL14.EGL_WIDTH, 4, EGL14.EGL_HEIGHT, 4, EGL14.EGL_NONE}, 0);
            if (ctx == EGL14.EGL_NO_CONTEXT || surface == EGL14.EGL_NO_SURFACE ||
                !EGL14.eglMakeCurrent(d, surface, surface, ctx)) return "falló el contexto";
            ByteBuffer pixel = ByteBuffer.allocateDirect(4);
            GLES20.glClearColor(0, 1, 0, 1);
            GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
            GLES20.glReadPixels(0, 0, 1, 1, GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, pixel);
            boolean green = GLES20.glGetError() == GLES20.GL_NO_ERROR &&
                pixel.get(0) == 0 && (pixel.get(1) & 255) == 255 && pixel.get(2) == 0;
            return GLES20.glGetString(GLES20.GL_RENDERER) +
                (green ? " · píxel verificado" : " · error de lectura");
        } finally {
            EGL14.eglMakeCurrent(d, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
            if (surface != EGL14.EGL_NO_SURFACE) EGL14.eglDestroySurface(d, surface);
            if (ctx != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(d, ctx);
            EGL14.eglTerminate(d);
            EGL14.eglReleaseThread();
        }
    }

    private String decoders(String clip) throws Exception {
        boolean hdr = clip.equals("hdr10.mp4");
        String mime;
        try (AssetFileDescriptor fd = getAssets().openFd(clip)) {
            MediaExtractor extractor = new MediaExtractor();
            try {
                extractor.setDataSource(fd);
                if (hdr) report("Entrada · " + HdrCheck.tags(extractor.getTrackFormat(0)));
                mime = extractor.getTrackFormat(0).getString(MediaFormat.KEY_MIME);
            } finally { extractor.release(); }
        }
        int found = 0;
        for (MediaCodecInfo info : new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos()) {
            if (info.isEncoder()) continue;
            for (String type : info.getSupportedTypes()) {
                if (!type.equalsIgnoreCase(mime)) continue;
                found++;
                if (hdr) {
                    test(info.getName(), () -> HdrCheck.profiles(info));
                    test("Salida HEVC Main10", () -> decode(clip, info.getName(), null));
                    break;
                }
                test(info.getName() + " · RAM", () -> decode(clip, info.getName(), null));
                for (boolean separate : new boolean[]{true, false}) {
                    test(separate ? "SurfaceView" : "TextureView", () -> {
                        try (VideoTarget target = new VideoTarget(box, separate)) {
                            return decode(clip, info.getName(), target);
                        }
                    });
                }
                break;
            }
        }
        return found == 0 ? "sin decodificador" : "decodificadores probados " + found;
    }

    private String decode(String clip, String name, VideoTarget target) throws Exception {
        try (AssetFileDescriptor fd = getAssets().openFd(clip)) {
            MediaExtractor source = new MediaExtractor();
            try {
                source.setDataSource(fd);
                source.selectTrack(0);
                MediaCodec codec = MediaCodec.createByCodecName(name);
                try {
                    codec.configure(source.getTrackFormat(0), target == null ? null : target.open(), null, 0);
                    if (target != null) codec.setOnFrameRenderedListener(
                        (c, pts, ns) -> target.rendered++, new android.os.Handler(getMainLooper()));
                    codec.start();
                    long start = SystemClock.elapsedRealtime();
                    int frames = 0;
                    boolean hdr = clip.equals("hdr10.mp4");
                    String control = "sin muestra";
                    boolean sentEnd = false;
                    MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
                    while (!worker.isShutdown() && SystemClock.elapsedRealtime() - start < 60000) {
                        int in = sentEnd ? -1 : codec.dequeueInputBuffer(10000);
                        if (in >= 0) {
                            int size = source.readSampleData(codec.getInputBuffer(in), 0);
                            if (size < 0) {
                                codec.queueInputBuffer(in, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                                sentEnd = true;
                            } else {
                                codec.queueInputBuffer(in, 0, size, source.getSampleTime(), 0);
                                source.advance();
                            }
                        }
                        int out = codec.dequeueOutputBuffer(info, 10000);
                        if (out < 0) continue;
                        boolean frame = info.size > 0 && (info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) == 0;
                        if (frame) frames++;
                        if (frame && frames == 1 && hdr) {
                            control = HdrCheck.tags(codec.getOutputFormat(out));
                        } else if (frame && frames == 1 && target == null) {
                            try (Image sample = codec.getOutputImage(out)) {
                                control = ReferenceFrame.show(sample, reference)
                                    ? "RGB565 con color" : "sin patrón RGB565";
                            } catch (RuntimeException unavailable) {
                                control = "sin acceso YUV";
                            }
                        }
                        codec.releaseOutputBuffer(out, frame && target != null);
                        if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) {
                            long time = SystemClock.elapsedRealtime() - start;
                            boolean image = target == null || target.visible();
                            return (frames == 12 && image ? "OK " : "incompleto ") + frames + "/12 · " +
                                time + " ms" + (target == null ? " · " + control : " · avisos " + target.rendered +
                                (image ? " · color verificado" : " · " + target.failure()));
                        }
                    }
                    return "interrumpido · " + frames + "/12";
                } finally { codec.release(); }
            } finally { source.release(); }
        }
    }
}
