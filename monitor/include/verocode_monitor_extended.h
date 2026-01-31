/**
 * @file verocode_monitor_extended.h
 * @brief VerOCode Monitor - Extended APIs
 *
 * Additional APIs for advanced features including buffer pool management
 * and MC/DC tracing.
 */

#ifndef VEROCODE_MONITOR_EXTENDED_H
#define VEROCODE_MONITOR_EXTENDED_H

#include "coverage_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Buffer Pool API
 * ============================================================================ */

/**
 * @brief Initialize buffer pool
 *
 * @param config Buffer configuration
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_init(const cov_buffer_config_t* config);

/**
 * @brief Allocate entry from pool
 *
 * @param entry_ptr Output pointer to allocated entry
 * @return MONITOR_OK on success, MONITOR_ERR_NOMEM if pool is full
 */
int buffer_pool_alloc(void** entry_ptr);

/**
 * @brief Free entry back to pool
 *
 * @param entry_ptr Entry to free
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_free(void* entry_ptr);

/**
 * @brief Get entry by index
 *
 * @param index Entry index
 * @param entry_ptr Output pointer
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_get(uint32_t index, void** entry_ptr);

/**
 * @brief Buffer pool statistics
 */
typedef struct {
    uint32_t total_allocations;     /**< Total allocations performed */
    uint32_t total_deallocations;   /**< Total deallocations performed */
    uint32_t peak_usage;            /**< Peak simultaneous allocations */
    uint32_t cache_hits;            /**< Cache-friendly allocations */
    uint32_t fragmentation;         /**< Fragmentation count */
} pool_stats_t;

/**
 * @brief Get pool statistics
 *
 * @param stats Output statistics structure
 * @return MONITOR_OK on success
 */
int buffer_pool_get_stats(pool_stats_t* stats);

/**
 * @brief Get pool capacity
 *
 * @return Maximum entry count
 */
uint32_t buffer_pool_capacity(void);

/**
 * @brief Get current usage
 *
 * @return Allocated entry count
 */
uint32_t buffer_pool_usage(void);

/**
 * @brief Get available entries
 *
 * @return Free entry count
 */
uint32_t buffer_pool_available(void);

/**
 * @brief Check if pool is empty
 *
 * @return 1 if empty, 0 otherwise
 */
int buffer_pool_is_empty(void);

/**
 * @brief Check if pool is full
 *
 * @return 1 if full, 0 otherwise
 */
int buffer_pool_is_full(void);

/**
 * @brief Reset buffer pool
 *
 * Resets all entries to free state without deallocating memory.
 *
 * @return MONITOR_OK on success
 */
int buffer_pool_reset(void);

/**
 * @brief Cleanup buffer pool
 *
 * Releases all resources used by the buffer pool.
 *
 * @return MONITOR_OK on success
 */
int buffer_pool_cleanup(void);

/**
 * @brief Iterator callback type
 */
typedef int (*buffer_pool_iterator_t)(void* entry, uint32_t index, void* user_data);

/**
 * @brief Iterate over all allocated entries
 *
 * @param callback Callback function
 * @param user_data User data passed to callback
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_foreach_allocated(buffer_pool_iterator_t callback, void* user_data);

/**
 * @brief Defragment pool
 *
 * @return MONITOR_OK
 */
int buffer_pool_defragment(void);

/**
 * @brief Calculate pool efficiency
 *
 * @return Usage percentage (0-100)
 */
float buffer_pool_efficiency(void);

/* ============================================================================
 * MC/DC Tracer API
 * ============================================================================ */

/**
 * @brief Initialize MC/DC tracer
 *
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_tracer_init(void);

/**
 * @brief Shutdown MC/DC tracer
 *
 * @return MONITOR_OK on success
 */
int mcdc_tracer_shutdown(void);

/**
 * @brief MC/DC test vector
 */
typedef struct {
    uint32_t vector_id;              /**< Vector identifier */
    uint32_t decision_id;            /**< Associated decision */
    uint8_t condition_values[16];    /**< Condition values (0/1) */
    uint8_t num_conditions;          /**< Number of conditions */
    uint8_t decision_outcome;        /**< Decision result (0/1) */
    uint32_t timestamp;              /**< Capture timestamp */
} mcdc_vector_t;

/**
 * @brief Capture test vector
 *
 * @param decision_id Decision identifier
 * @param condition_values Array of condition values
 * @param num_conditions Number of conditions
 * @param decision_outcome Decision outcome (0/1)
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_capture_vector(uint32_t decision_id,
                         const uint8_t* condition_values,
                         uint8_t num_conditions,
                         uint8_t decision_outcome);

/**
 * @brief Verify independence for a decision
 *
 * @param decision_id Decision identifier
 * @return MONITOR_OK on success
 */
int mcdc_verify_independence(uint32_t decision_id);

/**
 * @brief Get MC/DC coverage percentage
 *
 * @param decision_id Decision identifier
 * @param coverage Output coverage percentage
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_get_coverage(uint32_t decision_id, float* coverage);

/**
 * @brief Get test vectors for a decision
 *
 * @param decision_id Decision identifier
 * @param vectors Output vector array (caller frees)
 * @param count Output vector count
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_get_vectors(uint32_t decision_id,
                      mcdc_vector_t** vectors,
                      uint32_t* count);

/**
 * @brief Check if decision has complete MC/DC coverage
 *
 * @param decision_id Decision identifier
 * @return 1 if complete, 0 otherwise
 */
int mcdc_is_complete(uint32_t decision_id);

/**
 * @brief Generate minimal test set for MC/DC
 *
 * @param decision_id Decision identifier
 * @param test_set Output test set (caller frees)
 * @param set_size Output size of test set
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_generate_test_set(uint32_t decision_id,
                            mcdc_vector_t** test_set,
                            uint32_t* set_size);

/**
 * @brief Export MC/DC report
 *
 * @param filepath Output file path
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_export_report(const char* filepath);

#ifdef __cplusplus
}
#endif

#endif /* VEROCODE_MONITOR_EXTENDED_H */
