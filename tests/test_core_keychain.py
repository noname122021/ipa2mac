#!/usr/bin/env python3
"""Exercise keychain lookups, RSA references and EC session signing without an IPA."""

from itertools import product
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import patch_app  # noqa: E402

MODULE = ROOT / "engine/modules/core_keychain.c"

PROGRAM = r"""
#include <Security/Security.h>
#include <assert.h>
#include <stdint.h>

static CFDictionaryRef dictionary(const void **keys, const void **values, CFIndex count) {
    return CFDictionaryCreate(NULL, keys, values, count,
                              &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
}

int main(void) {
#if CORE_KEYCHAIN_SESSION_EC_KEYS
    {
        int bits = 256;
        CFNumberRef length = CFNumberCreate(NULL, kCFNumberIntType, &bits);
        CFDataRef tag = CFDataCreate(NULL, (const UInt8 *)"test-session", 12);
        const void *fields[] = {kSecAttrKeyType, kSecAttrKeySizeInBits, kSecAttrIsPermanent, kSecAttrApplicationTag, kSecUseDataProtectionKeychain};
        const void *settings[] = {kSecAttrKeyTypeECSECPrimeRandom, length, kCFBooleanTrue, tag, kCFBooleanTrue};
        CFDictionaryRef params = dictionary(fields, settings, 5);
        SecKeyRef pub = NULL, priv = NULL;
        assert(SecKeyGeneratePair(params, &pub, &priv) == errSecSuccess);
        assert(CFDictionaryGetValue(params, kSecAttrIsPermanent) == kCFBooleanTrue);
        SecKeyAlgorithm algorithm = kSecKeyAlgorithmECDSASignatureMessageX962SHA256;
        CFDataRef signature = SecKeyCreateSignature(priv, algorithm, tag, NULL);
        assert(signature && SecKeyVerifySignature(pub, algorithm, tag, signature, NULL));
        CFRelease(signature);
        CFRelease(pub);
        CFRelease(priv);
        CFRelease(params);
        CFRelease(tag);
        CFRelease(length);
    }
#endif
    // Xal deletes in a loop until the keychain reports no matching item.
    const void *passwordKeys[] = {kSecClass, kSecAttrAccount};
    const void *passwordValues[] = {kSecClassGenericPassword, CFSTR("test-account")};
    CFDictionaryRef password = dictionary(passwordKeys, passwordValues, 2);
    assert(SecItemAdd(password, NULL) == errSecSuccess);
    const void *field = kSecValueData, *value = CFSTR("updated");
    CFDictionaryRef update = dictionary(&field, &value, 1);
    assert(SecItemUpdate(password, update) == errSecSuccess);
    CFTypeRef updated = NULL;
    assert(SecItemCopyMatching(password, &updated) == errSecSuccess && CFEqual(updated, value));
    CFRelease(updated);
    CFRelease(update);
    assert(SecItemDelete(password) == errSecSuccess);
#if CORE_KEYCHAIN_REPORT_MISSING_DELETE
    const OSStatus missing = errSecItemNotFound;
#else
    const OSStatus missing = errSecSuccess;
#endif
    assert(SecItemDelete(password) == missing);
    CFRelease(password);

    const int bits = 2048;
    CFNumberRef size = CFNumberCreate(NULL, kCFNumberIntType, &bits);
    const void *makeKeys[] = {kSecAttrKeyType, kSecAttrKeySizeInBits};
    const void *makeValues[] = {kSecAttrKeyTypeRSA, size};
    CFDictionaryRef attributes = dictionary(makeKeys, makeValues, 2);
    SecKeyRef privateKey = SecKeyCreateRandomKey(attributes, NULL);
    assert(privateKey);
    SecKeyRef publicKey = SecKeyCopyPublicKey(privateKey);
    CFDataRef bytes = SecKeyCopyExternalRepresentation(publicKey, NULL);

    // Coherent imports a temporary RSA public key without an explicit key class.
    const uint8_t tagBytes[] = {1, 2, 3};
    CFDataRef tag = CFDataCreate(NULL, tagBytes, sizeof(tagBytes));
    const void *addKeys[] = {kSecClass, kSecAttrKeyType, kSecAttrApplicationTag,
                             kSecValueData, kSecReturnPersistentRef};
    const void *addValues[] = {kSecClassKey, kSecAttrKeyTypeRSA, tag, bytes, kCFBooleanTrue};
    CFDictionaryRef add = dictionary(addKeys, addValues, 5);
    // Legacy RSA data stored without a persistent reference must remain deletable.
    CFDictionaryRef legacy = dictionary(addKeys, addValues, 4);
    CFDictionaryRef deletion = dictionary(addKeys, addValues, 3);
    assert(SecItemAdd(legacy, NULL) == errSecSuccess);
    assert(SecItemDelete(deletion) == errSecSuccess);
    assert(SecItemCopyMatching(deletion, NULL) == errSecItemNotFound);
    CFRelease(legacy);

    CFTypeRef persistent = NULL;
    assert(SecItemAdd(add, &persistent) == errSecSuccess);
#if !CORE_KEYCHAIN_PUBLIC_KEY_REFS
    assert(persistent && CFEqual(persistent, bytes));
    assert(SecItemDelete(deletion) == errSecSuccess);
#else
    // A private key with the same tag must not replace or delete the public key.
    CFMutableDictionaryRef privateAdd = CFDictionaryCreateMutableCopy(NULL, 0, add);
    CFDictionarySetValue(privateAdd, kSecAttrKeyClass, kSecAttrKeyClassPrivate);
    CFDictionarySetValue(privateAdd, kSecValueRef, privateKey);
    CFDictionaryRemoveValue(privateAdd, kSecValueData);
    CFTypeRef privateResult = NULL;
    assert(SecItemAdd(privateAdd, &privateResult) == errSecSuccess);
    assert(privateResult && CFEqual(privateResult, privateKey));
    CFRelease(privateResult);
    CFDictionaryRemoveValue(privateAdd, kSecValueRef);
    CFDictionaryRemoveValue(privateAdd, kSecReturnPersistentRef);
    assert(SecItemDelete(privateAdd) == errSecSuccess);
    assert(SecItemCopyMatching(privateAdd, NULL) == errSecItemNotFound);
    CFRelease(privateAdd);

    assert(persistent && CFGetTypeID(persistent) == CFDataGetTypeID() && !CFEqual(persistent, bytes));
    assert(SecItemAdd(add, NULL) == errSecDuplicateItem);

    const void *queryKeys[] = {kSecValuePersistentRef, kSecReturnRef};
    const void *queryValues[] = {persistent, kCFBooleanTrue};
    CFDictionaryRef lookup = dictionary(queryKeys, queryValues, 2);
    CFTypeRef item = NULL;
    assert(SecItemCopyMatching(lookup, &item) == errSecSuccess);
    assert(item && CFGetTypeID(item) == SecKeyGetTypeID());

    const uint8_t contents[] = {1, 2, 3, 4};
    CFDataRef message = CFDataCreate(NULL, contents, sizeof(contents));
    CFDataRef wrongMessage = CFDataCreate(NULL, contents, sizeof(contents) - 1);
    SecKeyAlgorithm algorithm = kSecKeyAlgorithmRSASignatureMessagePKCS1v15SHA256;
    CFDataRef signature = SecKeyCreateSignature(privateKey, algorithm, message, NULL);
    assert(signature);
    assert(SecKeyVerifySignature((SecKeyRef)item, algorithm, message, signature, NULL));
    assert(!SecKeyVerifySignature((SecKeyRef)item, algorithm, wrongMessage, signature, NULL));

    assert(SecItemDelete(deletion) == errSecSuccess);
    CFRelease(item);
    assert(SecItemCopyMatching(lookup, NULL) == errSecItemNotFound);

    CFTypeRef next = NULL;
    assert(SecItemAdd(add, &next) == errSecSuccess && !CFEqual(next, persistent));
    assert(SecItemCopyMatching(lookup, NULL) == errSecItemNotFound);
    assert(SecItemDelete(deletion) == errSecSuccess);
    assert(SecItemDelete(deletion) == missing);

    CFRelease(next);
    CFRelease(signature);
    CFRelease(wrongMessage);
    CFRelease(message);
    CFRelease(lookup);
#endif
    CFRelease(deletion);
    CFRelease(persistent);
    CFRelease(add);
    CFRelease(tag);
    CFRelease(bytes);
    CFRelease(publicKey);
    CFRelease(privateKey);
    CFRelease(attributes);
    CFRelease(size);
    return 0;
}
"""


def main():
    keys = ("public_key_refs", "report_missing_delete", "session_ec_keys")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        shim = root / "libshim.dylib"
        source = root / "main.c"
        binary = root / "keychain-test"
        source.write_text(PROGRAM, encoding="utf-8")
        frameworks = ["-framework", "CoreFoundation", "-framework", "Security"]
        for enabled in product(("false", "true"), repeat=len(keys)):
            options = {f"core_keychain.{key}": value for key, value in zip(keys, enabled)}
            flags = patch_app.build_compile_flags(options)
            subprocess.run(
                ["clang", "-dynamiclib", *flags, *frameworks, MODULE, "-o", shim], check=True
            )
            subprocess.run(["clang", *flags, *frameworks, source, "-o", binary], check=True)
            subprocess.run([binary], env={**os.environ, "DYLD_INSERT_LIBRARIES": str(shim)}, check=True)
    print("All eight keychain option combinations passed.")


if __name__ == "__main__":
    main()
