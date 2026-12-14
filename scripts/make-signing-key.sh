#!/usr/bin/env bash
# Creates a permanent signing key for Roadmap Tracker and prints what to paste into
# GitHub (Settings -> Secrets and variables -> Actions) and Google Cloud (Android OAuth client).
# Run it once on your own computer (needs a JDK for keytool). Keep release.jks and the password safe:
# every future update must be signed with this same key.
set -euo pipefail

KEYSTORE="release.jks"
ALIAS="roadmap"

if [ -e "$KEYSTORE" ]; then
  echo "$KEYSTORE already exists; not overwriting it." >&2
else
  read -rsp "Choose a keystore password (at least 6 characters): " PASS; echo
  keytool -genkeypair -keystore "$KEYSTORE" -alias "$ALIAS" -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$PASS" -keypass "$PASS" -dname "CN=Roadmap Tracker"
fi

echo
echo "GitHub Actions secrets to add:"
echo "  KEYSTORE_BASE64  = the contents of release.jks.b64 (written next to this script's working folder)"
echo "  KEYSTORE_PASSWORD = the password you chose"
echo "  KEY_ALIAS        = $ALIAS"
echo "  KEY_PASSWORD     = the same password"
base64 < "$KEYSTORE" | tr -d '\n' > release.jks.b64
echo
echo "SHA-1 for the Google Cloud Android OAuth client:"
keytool -list -v -keystore "$KEYSTORE" -alias "$ALIAS" | grep -m1 'SHA1:' | awk '{print "  " $2}'
