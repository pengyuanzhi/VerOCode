/**
 * @file monitor_config.h
 * @brief VerOCode Monitor - Configuration structures
 *
 * This file defines configuration structures for the VerOCode Monitor.
 */

#ifndef VEROCODE_MONITOR_CONFIG_H
#define VEROCODE_MONITOR_CONFIG_H

#include "coverage_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Monitor Configuration
 * ============================================================================ */

/**
 * @brief Monitor initialization flags
 */
#define MONITOR_FLAG_NONE          0x00000000U
#define MONITOR_FLAG_AUTOFLUSH     0x00000001U  /**< Auto-flush on buffer full */
#define MONITOR_FLAG_TIMESTAMP     0x00000002U  /**< Include timestamps */
#define MONITOR_FLAG_MCDC          0x00000004U  /**< Enable MC/DC tracking */
#define MONITOR_FLAG_COMPRESS      0x00000008U  /**< Enable compression (future) */
#define MONITOR_FLAG_THREAD_SAFE   0x00000010U  /**< Thread-safe operations */

/**
 * @brief Export format types
 */
typedef enum {
    EXPORT_FORMAT_BINARY,     /**< Binary format (.cov) */
    EXPORT_FORMAT_TEXT,       /**< Text format */
    EXPORT_FORMAT_XML,        /**< XML format */
    EXPORT_FORMAT_JSON,       /**< JSON format (future) */
} export_format_t;

/**
 * @brief Monitor configuration structure
 *
 * Main configuration structure for VerOCode Monitor initialization.
 */
typedef struct {
    /* Buffer configuration */
    cov_buffer_config_t buffer;      /**< Memory buffer configuration */

    /* Feature flags */
    uint32_t flags;                  /**< Monitor flags (MONITOR_FLAG_*) */

    /* Export configuration */
    export_format_t export_format;   /**< Default export format */
    const char* export_path;         /**< Default export file path */

    /* MC/DC configuration */
    uint8_t enable_mcdc;             /**< Enable MC/DC tracking */
    uint8_t max_conditions;          /**< Max conditions per decision */

    /* Callbacks */
    void (*on_buffer_full)(void);    /**< Callback when buffer is full */
    void (*on_error)(int code, const char* msg); /**< Error callback */

    /* Reserved for future use */
    void* reserved[8];
} monitor_config_t;

/**
 * @brief Default monitor configuration
 *
 * Provides sensible defaults for embedded systems:
 * - 64KB buffer pool
 * - Auto-flush enabled
 * - Binary export format
 * - No MC/DC by default (can be enabled)
 */
#define MONITOR_CONFIG_DEFAULT {                     \
    .buffer = {                                      \
        .base_address = NULL,                         \
        .pool_size = 64 * 1024,                       \
        .entry_size = sizeof(cov_entry_t),            \
        .max_entries = 0,  /* Calculated from pool_size */ \
    },                                                \
    .flags = MONITOR_FLAG_AUTOFLUSH,                  \
    .export_format = EXPORT_FORMAT_BINARY,            \
    .export_path = "coverage.cov",                    \
    .enable_mcdc = 0,                                 \
    .max_conditions = MAX_CONDITIONS,                 \
    .on_buffer_full = NULL,                           \
    .on_error = NULL,                                 \
    .reserved = {0},                                  \
}

/**
 * @brief Get default monitor configuration
 *
 * @return Default configuration structure
 */
static inline monitor_config_t monitor_get_default_config(void)
{
    monitor_config_t config = MONITOR_CONFIG_DEFAULT;
    config.buffer.max_entries = (uint32_t)(config.buffer.pool_size /
                                            config.buffer.entry_size);
    return config;
}

#ifdef __cplusplus
}
#endif

#endif /* VEROCODE_MONITOR_CONFIG_H */
