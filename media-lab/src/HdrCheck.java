package org.decolibre.medialab;

import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import android.view.Display;
import java.nio.ByteBuffer;

/** Report the decoder and display independently. Neither proves HDR signalling on the wire. */
final class HdrCheck {
    static String display(Display screen) {
        Display.HdrCapabilities caps = screen.getHdrCapabilities();
        if (caps == null) return "sin datos";
        for (int t : caps.getSupportedHdrTypes())
            if (t == Display.HdrCapabilities.HDR_TYPE_HDR10) return "HDR10 anunciado";
        return "HDR10 no anunciado";
    }

    static String profiles(MediaCodecInfo info) {
        boolean main10 = false, hdr10 = false;
        for (MediaCodecInfo.CodecProfileLevel p : info.getCapabilitiesForType("video/hevc").profileLevels) {
            main10 |= p.profile == MediaCodecInfo.CodecProfileLevel.HEVCProfileMain10;
            hdr10 |= p.profile == MediaCodecInfo.CodecProfileLevel.HEVCProfileMain10HDR10;
        }
        return "Main10 " + yes(main10) + " · HDR10 " + yes(hdr10);
    }

    private static String yes(boolean present) { return present ? "sí" : "no"; }

    static String tags(MediaFormat f) {
        ByteBuffer data = f.getByteBuffer(MediaFormat.KEY_HDR_STATIC_INFO);
        boolean metadata = data != null && data.remaining() == 25 && data.get(data.position()) == 0;
        return "PQ " + yes(f.containsKey(MediaFormat.KEY_COLOR_TRANSFER) &&
                f.getInteger(MediaFormat.KEY_COLOR_TRANSFER) == MediaFormat.COLOR_TRANSFER_ST2084)
            + " · BT.2020 " + yes(f.containsKey(MediaFormat.KEY_COLOR_STANDARD) &&
                f.getInteger(MediaFormat.KEY_COLOR_STANDARD) == MediaFormat.COLOR_STANDARD_BT2020)
            + " · bloque estático " + yes(metadata);
    }
}
