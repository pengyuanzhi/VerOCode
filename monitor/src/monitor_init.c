/**
 * @file monitor_init.c
 * @brief VerOCode Monitor - Initialization and core functions
 *
 * Implementation of monitor initialization, cleanup, and core operations.
 */

#include "verocode_monitor.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

/* ============================================================================
 * Internal State
 * ============================================================================ */

/**
 * @brief Internal monitor state
 *
 * Maintains the current state of the monitor including configuration,
 * buffer pool, and statistics.
 */
typedef struct {
    int initialized;                    /**< Initialization flag */
    monitor_config_t config;            /**< Current configuration */
    void* buffer_pool;                  /**< Memory buffer pool */
    uint32_t entry_count;               /**< Current number of entries */
    cov_statistics_t stats;             /**< Coverage statistics */

    /* MC/DC tracking */
    cov_decision_t* decisions;          /**< Decisions array */
    uint32_t decision_count;            /**< Number of decisions */
    uint32_t decision_capacity;         /**< Capacity of decisions array */

    /* Export state */
    uint32_t export_count;              /**< Number of exports performed */
} monitor_state_t;

/** Global monitor state instance */
static monitor_state_t g_monitor = {0};

/* ============================================================================
 * Internal Helper Functions
 * ============================================================================ */

/**
 * @brief Initialize buffer pool
 *
 * Allocates and initializes the memory buffer pool based on configuration.
 */
static int init_buffer_pool(const monitor_config_t* config)
{
    if (config->buffer.base_address != NULL) {
        /* User-provided buffer */
        g_monitor.buffer_pool = config->buffer.base_address;
    } else {
        /* Allocate buffer from heap */
        g_monitor.buffer_pool = malloc(config->buffer.pool_size);
        if (g_monitor.buffer_pool == NULL) {
            return MONITOR_ERR_NOMEM;
        }
    }

    /* Initialize buffer to zero */
    memset(g_monitor.buffer_pool, 0, config->buffer.pool_size);
    return MONITOR_OK;
}

/**
 * @brief Initialize MC/DC tracking
 *
 * Allocates memory for MC/DC decision tracking if enabled.
 */
static int init_mcdc_tracking(const monitor_config_t* config)
{
    if (!config->enable_mcdc) {
        return MONITOR_OK;
    }

    /* Allocate decisions array */
    uint32_t capacity = 256;  /* Default capacity */
    g_monitor.decisions = (cov_decision_t*)calloc(capacity, sizeof(cov_decision_t));
    if (g_monitor.decisions == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    g_monitor.decision_capacity = capacity;
    g_monitor.decision_count = 0;

    return MONITOR_OK;
}

/**
 * @brief Update coverage statistics
 *
 * Recalculates statistics based on current coverage data.
 */
static void update_statistics(void)
{
    cov_entry_t* entries = (cov_entry_t*)g_monitor.buffer_pool;

    g_monitor.stats.total_entries = g_monitor.entry_count;
    g_monitor.stats.covered_entries = 0;

    /* Count covered entries */
    for (uint32_t i = 0; i < g_monitor.entry_count; i++) {
        if (entries[i].hit_count > 0) {
            g_monitor.stats.covered_entries++;
        }
    }

    /* MC/DC statistics */
    g_monitor.stats.total_decisions = g_monitor.decision_count;
    g_monitor.stats.covered_decisions = 0;
    g_monitor.stats.total_conditions = 0;
    g_monitor.stats.covered_conditions = 0;

    for (uint32_t i = 0; i < g_monitor.decision_count; i++) {
        cov_decision_t* decision = &g_monitor.decisions[i];

        /* Check if decision has both outcomes */
        if (decision->true_count > 0 && decision->false_count > 0) {
            g_monitor.stats.covered_decisions++;
        }

        /* Count condition coverage */
        g_monitor.stats.total_conditions += decision->num_conditions;
        for (uint8_t j = 0; j < decision->num_conditions; j++) {
            cov_condition_t* cond = &decision->conditions[j];
            if (cond->true_count > 0 && cond->false_count > 0) {
                g_monitor.stats.covered_conditions++;
            }
        }
    }

    /* Calculate overall coverage percentage */
    uint32_t total = g_monitor.stats.total_entries;
    if (total > 0) {
        g_monitor.stats.coverage_percentage =
            (float)g_monitor.stats.covered_entries * 100.0f / (float)total;
    } else {
        g_monitor.stats.coverage_percentage = 0.0f;
    }
}

/* ============================================================================
 * Public API Implementation
 * ============================================================================ */

/**
 * @brief Initialize VerOCode Monitor
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_init(const monitor_config_t* config)
{
    /* Check if already initialized */
    if (g_monitor.initialized) {
        return MONITOR_OK;
    }

    /* Use default config if none provided */
    monitor_config_t default_config = {0};
    if (config == NULL) {
        default_config = monitor_get_default_config();
        config = &default_config;
    }

    /* Store configuration */
    g_monitor.config = *config;

    /* Initialize buffer pool */
    int ret = init_buffer_pool(config);
    if (ret != MONITOR_OK) {
        if (config->on_error) {
            config->on_error(ret, "Failed to initialize buffer pool");
        }
        return ret;
    }

    /* Initialize MC/DC tracking if enabled */
    ret = init_mcdc_tracking(config);
    if (ret != MONITOR_OK) {
        if (config->on_error) {
            config->on_error(ret, "Failed to initialize MC/DC tracking");
        }
        free(g_monitor.buffer_pool);
        return ret;
    }

    /* Initialize statistics */
    memset(&g_monitor.stats, 0, sizeof(g_monitor.stats));

    /* Mark as initialized */
    g_monitor.initialized = 1;
    g_monitor.entry_count = 0;
    g_monitor.export_count = 0;

    return MONITOR_OK;
}

/**
 * @brief Shutdown VerOCode Monitor
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_shutdown(void)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    /* Final statistics update */
    update_statistics();

    /* Perform final export if configured */
    if (g_monitor.config.flags & MONITOR_FLAG_AUTOFLUSH) {
        monitor_export(NULL);
    }

    /* Free resources */
    if (g_monitor.buffer_pool != NULL &&
        g_monitor.config.buffer.base_address == NULL) {
        /* Only free if we allocated it */
        free(g_monitor.buffer_pool);
    }

    if (g_monitor.decisions != NULL) {
        free(g_monitor.decisions);
    }

    /* Clear state */
    memset(&g_monitor, 0, sizeof(g_monitor));

    return MONITOR_OK;
}

/**
 * @brief Check if monitor is initialized
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_is_initialized(void)
{
    return g_monitor.initialized;
}

/**
 * @brief Get coverage statistics
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_get_statistics(cov_statistics_t* stats)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (stats == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Update statistics before returning */
    update_statistics();

    *stats = g_monitor.stats;
    return MONITOR_OK;
}

/**
 * @brief Get number of coverage entries
 *
 * See verocode_monitor.h for documentation.
 */
uint32_t monitor_get_entry_count(void)
{
    if (!g_monitor.initialized) {
        return 0;
    }
    return g_monitor.entry_count;
}

/**
 * @brief Check if specific address is covered
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_is_covered(uint64_t address)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    cov_entry_t* entries = (cov_entry_t*)g_monitor.buffer_pool;

    /* Linear search for address */
    for (uint32_t i = 0; i < g_monitor.entry_count; i++) {
        if (entries[i].address == address) {
            return entries[i].hit_count > 0 ? 1 : 0;
        }
    }

    /* Address not found */
    return 0;
}
