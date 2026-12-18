# Disposable Android 9 TV product. Development verity keys only.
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
    android.hardware.memtrack@1.0-impl \
    android.hardware.memtrack@1.0-service
