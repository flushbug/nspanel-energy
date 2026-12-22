#pragma once
struct mbedtls_sha256_context {};
inline void mbedtls_sha256_init(void *) {} inline void mbedtls_sha256_free(void *) {}
inline void mbedtls_sha256_starts_ret(void *, int) {} inline void mbedtls_sha256_update_ret(void *, const void *, size_t) {}
inline void mbedtls_sha256_finish_ret(void *, unsigned char *o) { memset(o, 0, 32); }
