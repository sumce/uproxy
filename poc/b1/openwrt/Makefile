include $(TOPDIR)/rules.mk

PKG_NAME:=uproxy-b1-probe
PKG_VERSION:=0.0.1
PKG_RELEASE:=1
PKG_LICENSE:=MIT

include $(INCLUDE_DIR)/package.mk

define Package/uproxy-b1-probe
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=UProxy B1 package-format probe (not the product)
endef

define Build/Compile
endef

define Package/uproxy-b1-probe/install
	$(INSTALL_DIR) $(1)/usr/share/uproxy-b1-probe
	echo 'UProxy B1 package-format marker only v$(PKG_VERSION)' > $(1)/usr/share/uproxy-b1-probe/marker.txt
endef

$(eval $(call BuildPackage,uproxy-b1-probe))
