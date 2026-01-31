/**
 * @file verocode_monitor.h
 * @brief VerOCode Monitor - Public API
 *
 * Main API header for VerOCode Monitor runtime coverage collection.
 *
 * @copyright Copyright (c) 2025 VerOCode Project
 * @license MIT
 */

#ifndef VEROCODE_MONITOR_H
#define VEROCODE_MONITOR_H

#include "coverage_types.h"
#include "monitor_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Version Information
 * ============================================================================ */

#define VEROCODE_MONITOR_VERSION_MAJOR   0
#define VEROCODE_MONITOR_VERSION_MINOR   1
#define VEROCODE_MONITOR_VERSION_PATCH   0
#define VEROCODE_MONITOR_VERSION_STRING  "0.1.0"

/* ============================================================================
 * Error Codes
 * ============================================================================ */

#define MONITOR_OK                  0   /**< Success */
#define MONITOR_ERR_INIT           -1   /**< Initialization failed */
#define MONITOR_ERR_NOMEM          -2   /**< Out of memory */
#define MONITOR_ERR_INVALID_ARG    -3   /**< Invalid argument */
#define MONITOR_ERR_NOT_INIT       -4   /**< Monitor not initialized */
#define MONITOR_ERR_BUFFER_FULL    -5   /**< Buffer is full */
#define MONITOR_ERR_EXPORT         -6   /**< Export failed */
#define MONITOR_ERR_IO             -7   /**< I/O error */

/* ============================================================================
 * Initialization and Cleanup
 * ============================================================================ */

/**
 * @brief Initialize VerOCode Monitor
 *
 * Initializes the monitor with the given configuration. Must be called
 * before any other monitor functions.
 *
 * @param config Pointer to configuration structure (NULL for defaults)
 * @return MONITOR_OK on success, error code on failure
 *
 * @note This function is not thread-safe. Call once during startup.
 *
 * Example:
 * @code
 * monitor_config_t config = monitor_get_default_config();
 * int ret = monitor_init(&config);
 * if (ret != MONITOR_OK) {
 *     // Handle error
 * }
 * @endcode
 */
int monitor_init(const monitor_config_t* config);

/**
 * @brief Shutdown VerOCode Monitor
 *
 * Flushes all pending coverage data and releases resources.
 * Call before program exit.
 *
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_shutdown(void);

/**
 * @brief Check if monitor is initialized
 *
 * @return 1 if initialized, 0 otherwise
 */
int monitor_is_initialized(void);

/* ============================================================================
 * Coverage Recording APIs
 * ============================================================================ */

/**
 * @brief Record coverage at address
 *
 * Records that the code at @p address was executed.
 * This is the simplest coverage recording API.
 *
 * @param address Code address (typically from __builtin_return_address)
 * @return MONITOR_OK on success, error code on failure
 *
 * Example:
 * @code
 * void my_function(void) {
 *     monitor_record_coverage((uint64_t)__builtin_return_address(0));
 *     // ... function code ...
 * }
 * @endcode
 */
int monitor_record_coverage(uint64_t address);

/**
 * @brief Record branch coverage
 *
 * Records that a branch was taken. The @p taken parameter indicates
 * the branch direction (0=not taken, 1=taken).
 *
 * @param address Branch address
 * @param taken Non-zero if branch was taken
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_record_branch(uint64_t address, int taken);

/**
 * @brief Record function call
 *
 * Records that a function was called.
 *
 * @param address Function entry address
 * @param function_id Function identifier (optional, can be 0)
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_record_function(uint64_t address, uint32_t function_id);

/**
 * @brief Record MC/DC condition
 *
 * Records evaluation of a condition for MC/DC analysis.
 *
 * @param decision_id Decision identifier
 * @param condition_id Condition identifier within decision
 * @param value Condition value (0=false, 1=true)
 * @return MONITOR_OK on success, error code on failure
 *
 * @note This function should be called for each condition evaluation
 *       within a decision, followed by monitor_record_mcdc_decision().
 */
int monitor_record_mcdc_condition(uint32_t decision_id,
                                   uint32_t condition_id,
                                   uint8_t value);

/**
 * @brief Record MC/DC decision outcome
 *
 * Records the final outcome of a decision after all conditions
 * have been evaluated.
 *
 * @param decision_id Decision identifier
 * @param outcome Decision outcome (0=false, 1=true)
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_record_mcdc_decision(uint32_t decision_id, uint8_t outcome);

/* ============================================================================
 * Data Export APIs
 * ============================================================================ */

/**
 * @brief Export coverage data to file
 *
 * Exports all collected coverage data to the specified file.
 * The format depends on the current export_format setting.
 *
 * @param filepath Path to output file (NULL for default)
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_export(const char* filepath);

/**
 * @brief Export coverage data to custom callback
 *
 * Exports coverage data by calling @p callback for each entry.
 * Useful for custom export formats or streaming.
 *
 * @param callback Function to call for each entry
 * @param user_data User data passed to callback
 * @return MONITOR_OK on success, error code on failure
 */
typedef int (*monitor_export_callback_t)(const cov_entry_t* entry,
                                         void* user_data);
int monitor_export_callback(monitor_export_callback_t callback,
                             void* user_data);

/**
 * @brief Flush coverage data buffer
 *
 * Forces an immediate flush of the coverage data buffer.
 * Useful when auto-flush is disabled or before critical operations.
 *
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_flush(void);

/* ============================================================================
 * Statistics and Query APIs
 * ============================================================================ */

/**
 * @brief Get coverage statistics
 *
 * Fills in the provided statistics structure with current coverage data.
 *
 * @param stats Pointer to statistics structure to fill
 * @return MONITOR_OK on success, error code on failure
 */
int monitor_get_statistics(cov_statistics_t* stats);

/**
 * @brief Get number of coverage entries
 *
 * @return Number of coverage entries currently stored
 */
uint32_t monitor_get_entry_count(void);

/**
 * @brief Check if specific address is covered
 *
 * @param address Code address to check
 * @return 1 if covered, 0 if not covered, negative on error
 */
int monitor_is_covered(uint64_t address);

/* ============================================================================
 * Utility Macros for Common Use Cases
 * ============================================================================ */

/**
 * @brief Auto-generated coverage marker
 *
 * Use this macro to automatically insert coverage tracking
 * at the current location.
 */
#define MONITOR_COVERAGE_HERE() \
    monitor_record_coverage((uint64_t)__builtin_return_address(0))

/**
 * @brief Function entry coverage marker
 *
 * Use at function entry to track function calls.
 */
#define MONITOR_FUNCTION_ENTRY() \
    monitor_record_function((uint64_t)__builtin_return_address(0), 0)

/**
 * @brief MC/DC condition evaluation macro
 *
 * Use to track condition evaluation for MC/DC analysis.
 */
#define MONITOR_MCDC_CONDITION(dec_id, cond_id, expr) \
    monitor_record_mcdc_condition((dec_id), (cond_id), (uint8_t)(expr))

/**
 * @brief MC/DC decision outcome macro
 *
 * Use to track the final decision outcome.
 */
#define MONITOR_MCDC_DECISION(dec_id, expr) \
    monitor_record_mcdc_decision((dec_id), (uint8_t)(expr))

/* ============================================================================
 * Convenience Macros for Conditional Compilation
 * ============================================================================ */

#if defined(VEROCODE_ENABLE_MONITOR)
    #define VEROCODE_RECORD(addr) monitor_record_coverage(addr)
    #define VEROCODE_BRANCH(addr, taken) monitor_record_branch(addr, taken)
    #define VEROCODE_FUNCTION(addr) monitor_record_function(addr, 0)
#else
    #define VEROCODE_RECORD(addr) ((void)0)
    #define VEROCODE_BRANCH(addr, taken) ((void)0)
    #define VEROCODE_FUNCTION(addr) ((void)0)
#endif

#ifdef __cplusplus
}
#endif

#endif /* VEROCODE_MONITOR_H */
