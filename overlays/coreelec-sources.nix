{
  lib,
  fetchurl,
  coreelecSource,
}:

let
  # Hashes for archives that CoreELEC publishes with an empty PKG_SHA256.
  fallbackHashes = {
    "libamcodec-3bf31e619d05ff7cd15d33b7828c9cd320c712c9" =
      "sha256-5Se/ul9Y7cYiUJotpw5ManO66p7TMlYaN5aNi2MSlcs=";
  };

  fetchPackage =
    relativePath:
    let
      path = "${coreelecSource}/projects/Amlogic-ce/packages/${relativePath}/package.mk";
      package = lib.readPackageMk path;
      github = builtins.match "https://github.com/([^/]+)/([^/]+)/archive/([0-9a-f]{40})\\.tar\\.gz" package.PKG_URL;
      hash =
        if builtins.match "[0-9a-f]{64}" package.PKG_SHA256 != null then
          builtins.convertHash {
            hash = package.PKG_SHA256;
            hashAlgo = "sha256";
            toHashFormat = "sri";
          }
        else
          fallbackHashes."${package.PKG_NAME}-${package.PKG_VERSION}" or null;
    in
    if github != null then
      if builtins.elemAt github 2 != package.PKG_VERSION then
        throw "${path}: PKG_URL does not match PKG_VERSION"
      else
        builtins.fetchTree {
          type = "github";
          owner = builtins.elemAt github 0;
          repo = builtins.elemAt github 1;
          rev = package.PKG_VERSION;
        }
    else if hash == null then
      throw "${path}: expected a GitHub commit archive or an archive with PKG_SHA256 or a fallback hash"
    else
      (fetchurl {
        url = package.PKG_URL;
        inherit hash;
      })
      // {
        rev = package.PKG_VERSION;
      };
in
lib.mapAttrs (_: fetchPackage) {
  linux-amlogic = "linux";
  common-drivers = "linux-drivers/amlogic/common_drivers";
  amremote = "sysutils/amremote";
  brcm-firmware = "linux-firmware/brcmfmac_sdio-firmware-aml";
  libmali = "opengl-meson";
  gpu-aml = "linux-drivers/gpu-aml";
  media-modules-aml = "linux-drivers/amlogic/media_modules-aml";
  kodi = "mediacenter/kodi";
  libamcodec = "multimedia/libamcodec";
}
