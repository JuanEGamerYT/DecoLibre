# SD-based Android 9 TV product. Development verity keys only.
$(call inherit-product, $(SRC_TARGET_DIR)/product/verity.mk)
PRODUCT_SYSTEM_VERITY_PARTITION := /dev/block/by-name/system
PRODUCT_COPY_FILES += device/decolibre/pie/init.rk30board.rc:root/init.rk30board.rc
PRODUCT_PROPERTY_OVERRIDES += \
    ro.hardware.egl=swiftshader \
    ro.opengles.version=131072 \
    ro.sf.lcd_density=213
PRODUCT_PACKAGES += \
    libEGL_swiftshader libGLESv1_CM_swiftshader libGLESv2_swiftshader \
    gralloc.default \
    android.hardware.graphics.allocator@2.0-impl \
    android.hardware.graphics.allocator@2.0-service \
    android.hardware.graphics.mapper@2.0-impl \
    android.hardware.graphics.composer@2.1-impl \
    android.hardware.graphics.composer@2.1-service \
    android.hardware.audio@2.0-impl \
    android.hardware.audio@2.0-service \
    android.hardware.audio.effect@2.0-impl \
    android.hardware.power@1.0-impl \
    android.hardware.power@1.0-service \
    power.default \
    android.hardware.keymaster@4.0-service \
    audio.r_submix.default
# Avoid the JIT boot animation on software-only graphics.
PRODUCT_PROPERTY_OVERRIDES += debug.sf.nobootanimation=1
PRODUCT_COPY_FILES += \
    frameworks/av/services/audiopolicy/config/audio_policy_configuration_generic.xml:system/vendor/etc/audio_policy_configuration.xml \
    device/decolibre/pie/primary_audio_policy_configuration.xml:system/vendor/etc/primary_audio_policy_configuration.xml \
    frameworks/av/services/audiopolicy/config/r_submix_audio_policy_configuration.xml:system/vendor/etc/r_submix_audio_policy_configuration.xml \
    frameworks/av/services/audiopolicy/config/audio_policy_volumes.xml:system/vendor/etc/audio_policy_volumes.xml \
    frameworks/av/services/audiopolicy/config/default_volume_tables.xml:system/vendor/etc/default_volume_tables.xml

# Use Pie's single-interface fallback with the mac80211 driver.
PRODUCT_PACKAGES += toybox_vendor wificond wpa_supplicant
PRODUCT_PROPERTY_OVERRIDES += wifi.interface=wlan0
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.wifi.xml:system/vendor/etc/permissions/android.hardware.wifi.xml \
    frameworks/native/data/etc/android.hardware.ethernet.xml:system/vendor/etc/permissions/android.hardware.ethernet.xml \
    device/decolibre/pie/wpa_supplicant.conf:system/vendor/etc/wifi/wpa_supplicant.conf \
    device/decolibre/pie/110b0030_pwm.kl:system/vendor/usr/keylayout/110b0030_pwm.kl

# Advertise the AOSP software codecs shipped with this product.
PRODUCT_COPY_FILES += \
    device/decolibre/pie/media_codecs.xml:system/vendor/etc/media_codecs.xml \
    frameworks/av/media/libstagefright/data/media_codecs_google_audio.xml:system/vendor/etc/media_codecs_google_audio.xml \
    frameworks/av/media/libstagefright/data/media_codecs_google_video.xml:system/vendor/etc/media_codecs_google_video.xml
