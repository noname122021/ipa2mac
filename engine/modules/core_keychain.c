#include <CoreFoundation/CoreFoundation.h>
#include <Security/Security.h>
#include <pthread.h>
#include <uuid/uuid.h>

#define DYLD_INTERPOSE(_replacement, _replacee) \
   __attribute__((used)) static struct { const void* replacement; const void* replacee; } _interpose_##_replacee \
   __attribute__((section("__DATA,__interpose"))) = { (const void*)(unsigned long)&_replacement, (const void*)(unsigned long)&_replacee };

static CFMutableDictionaryRef s_keychain_dict = NULL;
static pthread_mutex_t s_keychain_lock = PTHREAD_RECURSIVE_MUTEX_INITIALIZER;

static CFMutableDictionaryRef new_dictionary(void) {
    return CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
}

static SecKeyRef create_rsa_public_key(CFDataRef data) {
    CFMutableDictionaryRef attrs = new_dictionary();
    CFDictionarySetValue(attrs, kSecAttrKeyType, kSecAttrKeyTypeRSA);
    CFDictionarySetValue(attrs, kSecAttrKeyClass, kSecAttrKeyClassPublic);
    SecKeyRef key = SecKeyCreateWithData(data, attrs, NULL);
    CFRelease(attrs);
    return key;
}

#if CORE_KEYCHAIN_PUBLIC_KEY_REFS
// Ad-hoc builds can import their own public keys without writing to the OS keychain.
// The references are opaque and process-local, like the other items in this shim.
static CFMutableDictionaryRef s_public_key_refs;
static CFMutableDictionaryRef s_public_keys;

static bool has_attribute(CFDictionaryRef query, CFStringRef name, CFTypeRef expected) {
    CFTypeRef value = CFDictionaryGetValue(query, name);
    return value && CFEqual(value, expected);
}

static bool is_public_rsa_query(CFDictionaryRef query) {
    if (!query) return false;
    CFTypeRef key_class = CFDictionaryGetValue(query, kSecAttrKeyClass);
    return (!key_class || CFEqual(key_class, kSecAttrKeyClassPublic))
        && has_attribute(query, kSecClass, kSecClassKey)
        && has_attribute(query, kSecAttrKeyType, kSecAttrKeyTypeRSA);
}

static OSStatus add_public_key(CFDictionaryRef attributes, CFTypeRef *result) {
    CFTypeRef tag = CFDictionaryGetValue(attributes, kSecAttrApplicationTag);
    CFTypeRef data = CFDictionaryGetValue(attributes, kSecValueData);
    if (!tag || !data || CFGetTypeID(data) != CFDataGetTypeID()) {
        return errSecParam;
    }

    SecKeyRef key = create_rsa_public_key(data);
    if (!key) return errSecParam;

    pthread_mutex_lock(&s_keychain_lock);
    if (!s_public_key_refs) {
        s_public_key_refs = new_dictionary();
        s_public_keys = new_dictionary();
    }
    OSStatus status = errSecDuplicateItem;
    if (!CFDictionaryContainsKey(s_public_key_refs, tag)) {
        uuid_t bytes;
        uuid_generate_random(bytes);
        CFDataRef ref = CFDataCreate(NULL, bytes, sizeof(bytes));
        CFDictionarySetValue(s_public_key_refs, tag, ref);
        CFDictionarySetValue(s_public_keys, ref, key);
        if (result) *result = CFRetain(ref);
        CFRelease(ref);
        status = errSecSuccess;
    }
    pthread_mutex_unlock(&s_keychain_lock);
    CFRelease(key);
    return status;
}

#endif

static const void *get_key(CFDictionaryRef dict) {
    if (!dict) return CFSTR("default");
    const void *val = CFDictionaryGetValue(dict, kSecAttrAccount);
    if (!val) val = CFDictionaryGetValue(dict, kSecAttrService);
    if (!val) val = CFDictionaryGetValue(dict, kSecAttrApplicationTag);
    return val ? val : CFSTR("default");
}

static const void *get_val(CFDictionaryRef dict) {
    if (!dict) return CFSTR("");
    const void *val = CFDictionaryGetValue(dict, kSecValueData);
    if (!val) val = CFDictionaryGetValue(dict, kSecValueRef);
    return val ? val : CFSTR("");
}

static CFTypeRef format_keychain_item(CFDictionaryRef query, const void *k, const void *v) {
    const void *retAttrs = query ? CFDictionaryGetValue(query, kSecReturnAttributes) : NULL;
    if (retAttrs && CFEqual(retAttrs, kCFBooleanTrue)) {
        CFMutableDictionaryRef dict = new_dictionary();
        CFDictionarySetValue(dict, kSecAttrAccount, k);
        CFDictionarySetValue(dict, kSecValueData, v);
        return dict;
    }

    const void *retRef = query ? CFDictionaryGetValue(query, kSecReturnRef) : NULL;
    if (retRef && CFEqual(retRef, kCFBooleanTrue) && v && CFGetTypeID(v) == CFDataGetTypeID()) {
        SecKeyRef keyRef = create_rsa_public_key(v);
        if (keyRef) return keyRef;
    }

    return CFRetain(v);
}

static OSStatus store_item(CFDictionaryRef query, CFDictionaryRef attributes, CFTypeRef *result) {
    pthread_mutex_lock(&s_keychain_lock);
    if (!s_keychain_dict) s_keychain_dict = new_dictionary();
    const void *k = get_key(query);
    const void *v = get_val(attributes);
    CFDictionarySetValue(s_keychain_dict, k, v);
    if (result) *result = CFRetain(v);
    pthread_mutex_unlock(&s_keychain_lock);
    return errSecSuccess;
}

static OSStatus shim_SecItemAdd(CFDictionaryRef attributes, CFTypeRef *result) {
#if CORE_KEYCHAIN_PUBLIC_KEY_REFS
    if (is_public_rsa_query(attributes) && has_attribute(attributes, kSecReturnPersistentRef, kCFBooleanTrue)) {
        return add_public_key(attributes, result);
    }
#endif
    return store_item(attributes, attributes, result);
}

static OSStatus shim_SecItemCopyMatching(CFDictionaryRef query, CFTypeRef *result) {
    pthread_mutex_lock(&s_keychain_lock);
#if CORE_KEYCHAIN_PUBLIC_KEY_REFS
    CFTypeRef ref = query ? CFDictionaryGetValue(query, kSecValuePersistentRef) : NULL;
    if (ref && has_attribute(query, kSecReturnRef, kCFBooleanTrue)) {
        CFTypeRef key = s_public_keys ? CFDictionaryGetValue(s_public_keys, ref) : NULL;
        if (key && result) *result = CFRetain(key);
        pthread_mutex_unlock(&s_keychain_lock);
        return key ? errSecSuccess : errSecItemNotFound;
    }
#endif
    const void *k = get_key(query);
    const void *v = s_keychain_dict ? CFDictionaryGetValue(s_keychain_dict, k) : NULL;
    if (!v) {
        pthread_mutex_unlock(&s_keychain_lock);
        return errSecItemNotFound;
    }
    CFTypeRef item = format_keychain_item(query, k, v);
    const void *limit = query ? CFDictionaryGetValue(query, kSecMatchLimit) : NULL;
    if (limit && CFEqual(limit, kSecMatchLimitAll)) {
        CFArrayRef arr = CFArrayCreate(kCFAllocatorDefault, &item, 1, &kCFTypeArrayCallBacks);
        CFRelease(item);
        item = arr;
    }
    if (result) *result = item;
    pthread_mutex_unlock(&s_keychain_lock);
    return errSecSuccess;
}

static OSStatus shim_SecItemDelete(CFDictionaryRef query) {
    const void *key = get_key(query);
    pthread_mutex_lock(&s_keychain_lock);
#if CORE_KEYCHAIN_PUBLIC_KEY_REFS
    if (s_public_key_refs && is_public_rsa_query(query)) {
        CFTypeRef tag = CFDictionaryGetValue(query, kSecAttrApplicationTag);
        CFTypeRef ref = tag ? CFDictionaryGetValue(s_public_key_refs, tag) : NULL;
        if (ref) {
            CFDictionaryRemoveValue(s_public_keys, ref);
            CFDictionaryRemoveValue(s_public_key_refs, tag);
            pthread_mutex_unlock(&s_keychain_lock);
            return errSecSuccess;
        }
    }
#endif
    bool found = s_keychain_dict && CFDictionaryContainsKey(s_keychain_dict, key);
    if (found) CFDictionaryRemoveValue(s_keychain_dict, key);
    pthread_mutex_unlock(&s_keychain_lock);
#if CORE_KEYCHAIN_REPORT_MISSING_DELETE
    if (!found) return errSecItemNotFound;
#endif
    return errSecSuccess;
}

static OSStatus shim_SecItemUpdate(CFDictionaryRef query, CFDictionaryRef attributesToUpdate) {
    return store_item(query, attributesToUpdate, NULL);
}

DYLD_INTERPOSE(shim_SecItemAdd, SecItemAdd);
DYLD_INTERPOSE(shim_SecItemCopyMatching, SecItemCopyMatching);
DYLD_INTERPOSE(shim_SecItemDelete, SecItemDelete);
DYLD_INTERPOSE(shim_SecItemUpdate, SecItemUpdate);

#if CORE_KEYCHAIN_SESSION_EC_KEYS
// Use session keys only for tagged EC pairs requesting top-level persistence.
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
static OSStatus shim_SecKeyGeneratePair(CFDictionaryRef params, SecKeyRef *pub, SecKeyRef *priv) {
    CFTypeRef type = params ? CFDictionaryGetValue(params, kSecAttrKeyType) : NULL;
    if (!type || !CFEqual(type, kSecAttrKeyTypeECSECPrimeRandom) ||
        CFDictionaryGetValue(params, kSecAttrIsPermanent) != kCFBooleanTrue ||
        !CFDictionaryContainsKey(params, kSecAttrApplicationTag) ||
        CFDictionaryContainsKey(params, kSecAttrTokenID) ||
        CFDictionaryContainsKey(params, kSecAttrAccessControl))
        return SecKeyGeneratePair(params, pub, priv);

    CFMutableDictionaryRef session = CFDictionaryCreateMutableCopy(NULL, 0, params);
    CFDictionarySetValue(session, kSecAttrIsPermanent, kCFBooleanFalse);
    CFErrorRef error = NULL;
    SecKeyRef privateKey = SecKeyCreateRandomKey(session, &error);
    CFRelease(session);
    if (!privateKey) {
        OSStatus status = error ? (OSStatus)CFErrorGetCode(error) : errSecInternalComponent;
        if (error) CFRelease(error);
        return status;
    }
    if (pub) {
        *pub = SecKeyCopyPublicKey(privateKey);
        if (!*pub) {
            CFRelease(privateKey);
            return errSecInternalComponent;
        }
    }
    if (priv) *priv = privateKey;
    else CFRelease(privateKey);
    return errSecSuccess;
}
DYLD_INTERPOSE(shim_SecKeyGeneratePair, SecKeyGeneratePair);
#pragma clang diagnostic pop
#endif
