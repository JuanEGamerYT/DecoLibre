# For the non-Treble Pie lab only.
PRODUCT_PACKAGES += TvSettings dlhdmi hdmi_cec.rk30board \
    android.hardware.tv.cec@1.0-service android.hardware.tv.cec@1.0-impl
PRODUCT_PROPERTY_OVERRIDES += ro.hdmi.device_type=4
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.hdmi.cec.xml:system/vendor/etc/permissions/android.hardware.hdmi.cec.xml \
    device/decolibre/pie/aurora/ueventd.rk30board.rc:root/ueventd.rk30board.rc
PRODUCT_MODEL := DecoLibre 0.3 Aurora
