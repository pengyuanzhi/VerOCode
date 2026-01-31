/**
 * @file buffer_pool.c
 * @brief VerOCode Monitor - Memory buffer pool management
 *
 * Implementation of efficient memory buffer pool for coverage data.
 * Provides fixed-size allocation with O(1) operations.
 */

#include "verocode_monitor.h"
#include <string.h>
#include <stddef.h>
#include <stdlib.h>

/* ============================================================================
 * Buffer Pool Structures
 * ============================================================================ */

/**
 * @brief Buffer pool header
 *
 * Placed at the start of the buffer pool memory region.
 * Tracks pool state and free list.
 */
typedef struct {
    void* base_address;         /**< Base address of pool */
    size_t pool_size;           /**< Total size in bytes */
    size_t entry_size;          /**< Size of each entry */
    uint32_t max_entries;       /**< Maximum number of entries */
    uint32_t allocated_count;   /**< Currently allocated entries */
    uint32_t free_count;        /**< Free entries available */
    uint32_t* free_list;        /**< Free list (array of indices) */
    uint32_t free_list_capacity; /**< Capacity of free list */
} buffer_pool_t;

/**
 * @brief Pool statistics
 */
typedef struct {
    uint32_t total_allocations;     /**< Total allocations performed */
    uint32_t total_deallocations;   /**< Total deallocations performed */
    uint32_t peak_usage;            /**< Peak simultaneous allocations */
    uint32_t cache_hits;            /**< Cache-friendly allocations */
    uint32_t fragmentation;         /**< Fragmentation count */
} pool_stats_t;

/* Global buffer pool instance */
static buffer_pool_t g_pool = {0};
static pool_stats_t g_stats = {0};

/* ============================================================================
 * Internal Helper Functions
 * ============================================================================ */

/**
 * @brief Initialize free list
 *
 * Sets up the free list with all available entries.
 */
static int init_free_list(void)
{
    /* Allocate free list array */
    size_t list_size = g_pool.max_entries * sizeof(uint32_t);
    g_pool.free_list = (uint32_t*)malloc(list_size);

    if (g_pool.free_list == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    /* Initialize with all indices */
    for (uint32_t i = 0; i < g_pool.max_entries; i++) {
        g_pool.free_list[i] = i;
    }

    g_pool.free_list_capacity = g_pool.max_entries;
    g_pool.free_count = g_pool.max_entries;

    return MONITOR_OK;
}

/**
 * @brief Calculate entry alignment
 *
 * Returns aligned entry size for optimal memory access.
 */
static size_t aligned_entry_size(size_t entry_size)
{
    /* Align to 8-byte boundary */
    size_t alignment = 8;
    return ((entry_size + alignment - 1) / alignment) * alignment;
}

/* ============================================================================
 * Public API Implementation
 * ============================================================================ */

/**
 * @brief Initialize buffer pool
 *
 * Initializes the buffer pool with the given configuration.
 * Must be called before any other pool operations.
 *
 * @param config Buffer configuration
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_init(const cov_buffer_config_t* config)
{
    if (config == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Clear existing state */
    memset(&g_pool, 0, sizeof(g_pool));
    memset(&g_stats, 0, sizeof(g_stats));

    /* Store configuration */
    g_pool.base_address = config->base_address;
    g_pool.pool_size = config->pool_size;
    g_pool.entry_size = aligned_entry_size(config->entry_size);

    /* Calculate max entries */
    g_pool.max_entries = (uint32_t)(g_pool.pool_size / g_pool.entry_size);

    if (g_pool.max_entries == 0) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Initialize free list */
    int ret = init_free_list();
    if (ret != MONITOR_OK) {
        return ret;
    }

    /* Clear memory pool */
    if (g_pool.base_address != NULL) {
        memset(g_pool.base_address, 0, g_pool.pool_size);
    }

    return MONITOR_OK;
}

/**
 * @brief Allocate entry from pool
 *
 * Allocates a single entry from the buffer pool.
 * O(1) time complexity.
 *
 * @param entry_ptr Output pointer to allocated entry
 * @return MONITOR_OK on success, MONITOR_ERR_NOMEM if pool is full
 */
int buffer_pool_alloc(void** entry_ptr)
{
    if (entry_ptr == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Check if pool is full */
    if (g_pool.free_count == 0) {
        return MONITOR_ERR_NOMEM;
    }

    /* Get index from free list */
    uint32_t index = g_pool.free_list[g_pool.free_count - 1];
    g_pool.free_count--;

    /* Calculate entry address */
    void* entry = (uint8_t*)g_pool.base_address + (index * g_pool.entry_size);

    /* Clear entry */
    memset(entry, 0, g_pool.entry_size);

    /* Update statistics */
    g_pool.allocated_count++;
    g_stats.total_allocations++;

    if (g_pool.allocated_count > g_stats.peak_usage) {
        g_stats.peak_usage = g_pool.allocated_count;
    }

    *entry_ptr = entry;
    return MONITOR_OK;
}

/**
 * @brief Free entry back to pool
 *
 * Returns an entry to the buffer pool.
 * O(1) time complexity.
 *
 * @param entry_ptr Entry to free
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_free(void* entry_ptr)
{
    if (entry_ptr == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Calculate entry index */
    uintptr_t addr = (uintptr_t)entry_ptr;
    uintptr_t base = (uintptr_t)g_pool.base_address;

    if (addr < base || addr >= base + g_pool.pool_size) {
        return MONITOR_ERR_INVALID_ARG;  /* Not in pool */
    }

    uint32_t index = (uint32_t)((addr - base) / g_pool.entry_size);

    if (index >= g_pool.max_entries) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Check if free list has capacity */
    if (g_pool.free_count >= g_pool.free_list_capacity) {
        return MONITOR_ERR_NOMEM;  /* Free list full */
    }

    /* Add to free list */
    g_pool.free_list[g_pool.free_count] = index;
    g_pool.free_count++;

    /* Update statistics */
    g_pool.allocated_count--;
    g_stats.total_deallocations++;

    return MONITOR_OK;
}

/**
 * @brief Get entry by index
 *
 * Returns pointer to entry at given index without allocating.
 *
 * @param index Entry index
 * @param entry_ptr Output pointer
 * @return MONITOR_OK on success, error code on failure
 */
int buffer_pool_get(uint32_t index, void** entry_ptr)
{
    if (entry_ptr == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    if (index >= g_pool.max_entries) {
        return MONITOR_ERR_INVALID_ARG;
    }

    void* entry = (uint8_t*)g_pool.base_address + (index * g_pool.entry_size);
    *entry_ptr = entry;

    return MONITOR_OK;
}

/**
 * @brief Get pool statistics
 *
 * Returns current pool statistics.
 *
 * @param stats Output statistics structure
 * @return MONITOR_OK on success
 */
int buffer_pool_get_stats(pool_stats_t* stats)
{
    if (stats == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    *stats = g_stats;
    return MONITOR_OK;
}

/**
 * @brief Get pool capacity
 *
 * Returns the maximum number of entries the pool can hold.
 *
 * @return Maximum entry count
 */
uint32_t buffer_pool_capacity(void)
{
    return g_pool.max_entries;
}

/**
 * @brief Get current usage
 *
 * Returns the current number of allocated entries.
 *
 * @return Allocated entry count
 */
uint32_t buffer_pool_usage(void)
{
    return g_pool.allocated_count;
}

/**
 * @brief Get available entries
 *
 * Returns the number of free entries available.
 *
 * @return Free entry count
 */
uint32_t buffer_pool_available(void)
{
    return g_pool.free_count;
}

/**
 * @brief Check if pool is empty
 *
 * @return 1 if empty, 0 otherwise
 */
int buffer_pool_is_empty(void)
{
    return g_pool.allocated_count == 0;
}

/**
 * @brief Check if pool is full
 *
 * @return 1 if full, 0 otherwise
 */
int buffer_pool_is_full(void)
{
    return g_pool.free_count == 0;
}

/**
 * @brief Reset buffer pool
 *
 * Resets all entries to free state without deallocating memory.
 *
 * @return MONITOR_OK on success
 */
int buffer_pool_reset(void)
{
    /* Clear all memory */
    if (g_pool.base_address != NULL) {
        memset(g_pool.base_address, 0, g_pool.pool_size);
    }

    /* Reinitialize free list */
    for (uint32_t i = 0; i < g_pool.max_entries; i++) {
        g_pool.free_list[i] = i;
    }

    g_pool.free_count = g_pool.max_entries;
    g_pool.allocated_count = 0;

    return MONITOR_OK;
}

/**
 * @brief Cleanup buffer pool
 *
 * Releases all resources used by the buffer pool.
 *
 * @return MONITOR_OK on success
 */
int buffer_pool_cleanup(void)
{
    /* Free free list */
    if (g_pool.free_list != NULL) {
        free(g_pool.free_list);
        g_pool.free_list = NULL;
    }

    /* Clear state */
    memset(&g_pool, 0, sizeof(g_pool));

    return MONITOR_OK;
}

/**
 * @brief Iterate over all allocated entries
 *
 * Calls the provided callback for each allocated entry.
 *
 * @param callback Callback function
 * @param user_data User data passed to callback
 * @return MONITOR_OK on success, error code on failure
 */
typedef int (*buffer_pool_iterator_t)(void* entry, uint32_t index, void* user_data);

int buffer_pool_foreach_allocated(buffer_pool_iterator_t callback, void* user_data)
{
    if (callback == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Iterate through all entries */
    for (uint32_t i = 0; i < g_pool.max_entries; i++) {
        /* Check if entry is allocated (not in free list) */
        int allocated = 1;
        for (uint32_t j = 0; j < g_pool.free_count; j++) {
            if (g_pool.free_list[j] == i) {
                allocated = 0;
                break;
            }
        }

        if (allocated) {
            void* entry = (uint8_t*)g_pool.base_address + (i * g_pool.entry_size);
            int ret = callback(entry, i, user_data);
            if (ret != MONITOR_OK) {
                return ret;  /* Stop iteration */
            }
        }
    }

    return MONITOR_OK;
}

/**
 * @defragment pool (optional operation)
 *
 * Compacts allocated entries to reduce fragmentation.
 * For simple linear pools, this is a no-op.
 *
 * @return MONITOR_OK
 */
int buffer_pool_defragment(void)
{
    /* Linear pool has no fragmentation */
    return MONITOR_OK;
}

/**
 * @brief Calculate pool efficiency
 *
 * Returns the percentage of pool currently in use.
 *
 * @return Usage percentage (0-100)
 */
float buffer_pool_efficiency(void)
{
    if (g_pool.max_entries == 0) {
        return 0.0f;
    }

    return (float)g_pool.allocated_count * 100.0f / (float)g_pool.max_entries;
}
