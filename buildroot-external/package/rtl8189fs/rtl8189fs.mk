RTL8189FS_VERSION = 13bbdbc750bfaa37ff47dff063edcc857fad0584
RTL8189FS_SITE = $(call github,jwrdegoede,rtl8189ES_linux,$(RTL8189FS_VERSION))
RTL8189FS_LICENSE = GPL-2.0

# Keep CONFIG_PLATFORM_AML_S905=n (it references Android vendor symbols absent in mainline Linux)
RTL8189FS_MODULE_MAKE_OPTS = \
	CONFIG_RTL8189FS=m \
	KVER=$(LINUX_VERSION_PROBED) \
	KSRC=$(LINUX_DIR) \
	CROSS_COMPILE=$(TARGET_CROSS) \
	USER_EXTRA_CFLAGS="-fno-pic"

$(eval $(kernel-module))
$(eval $(generic-package))
