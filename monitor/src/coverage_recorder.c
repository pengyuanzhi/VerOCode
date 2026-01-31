/**
 * @file coverage_recorder.c
 * @brief VerOCode Monitor - Coverage recording implementation
 *
 * Implementation of coverage recording functions.
 */

#include "verocode_monitor.h"
#include <string.h>

/* External reference to global monitor state */
extern struct {
    int initialized;
    monitor_config_t config;
    void* buffer_pool;
    uint32_t entry_count;
    cov_statistics_t stats;
    cov_decision_t* decisions;
    uint32_t decision_count;
    uint32_t decision_capacity;
    uint32_t export_count;
} g_monitor;

/* ============================================================================
 * Internal Helper Functions
 * ============================================================================ */

/**
 * @brief Find existing entry by address
 *
 * Searches for an entry with the given address.
 * Returns index if found, or -1 if not found.
 */
static int find_entry(uint64_t address)
{
    cov_entry_t* entries = (cov_entry_t*)g_monitor.buffer_pool;

    for (uint32_t i = 0; i < g_monitor.entry_count; i++) {
        if (entries[i].address == address) {
            return (int)i;
        }
    }

    return -1;
}

/**
 * @brief Find or create entry for address
 *
 * Searches for an existing entry, or creates a new one if not found.
 * Returns pointer to entry, or NULL on error.
 */
static cov_entry_t* find_or_create_entry(uint64_t address, uint32_t flags)
{
    cov_entry_t* entries = (cov_entry_t*)g_monitor.buffer_pool;

    /* Try to find existing entry */
    int idx = find_entry(address);
    if (idx >= 0) {
        return &entries[idx];
    }

    /* Check if we have space for new entry */
    uint32_t max_entries = g_monitor.config.buffer.max_entries;
    if (g_monitor.entry_count >= max_entries) {
        /* Buffer full */
        if (g_monitor.config.on_buffer_full) {
            g_monitor.config.on_buffer_full();
        }

        if (g_monitor.config.flags & MONITOR_FLAG_AUTOFLUSH) {
            /* Auto-flush and try again */
            monitor_flush();
            if (g_monitor.entry_count >= max_entries) {
                return NULL;  /* Still full after flush */
            }
        } else {
            return NULL;
        }
    }

    /* Create new entry */
    cov_entry_t* entry = &entries[g_monitor.entry_count];
    entry->address = address;
    entry->hit_count = 0;
    entry->flags = flags;
    entry->data = 0;
    entry->reserved = 0;

    g_monitor.entry_count++;
    return entry;
}

/**
 * @brief Find decision by ID
 *
 * Returns pointer to decision, or NULL if not found.
 */
static cov_decision_t* find_decision(uint32_t decision_id)
{
    for (uint32_t i = 0; i < g_monitor.decision_count; i++) {
        if (g_monitor.decisions[i].decision_id == decision_id) {
            return &g_monitor.decisions[i];
        }
    }
    return NULL;
}

/**
 * @brief Find or create decision
 *
 * Returns pointer to decision, creating if necessary.
 * Returns NULL on error.
 */
static cov_decision_t* find_or_create_decision(uint32_t decision_id)
{
    /* Try to find existing */
    cov_decision_t* decision = find_decision(decision_id);
    if (decision != NULL) {
        return decision;
    }

    /* Check capacity */
    if (g_monitor.decision_count >= g_monitor.decision_capacity) {
        return NULL;
    }

    /* Create new decision */
    decision = &g_monitor.decisions[g_monitor.decision_count];
    decision->decision_id = decision_id;
    decision->address = 0;
    decision->true_count = 0;
    decision->false_count = 0;
    decision->num_conditions = 0;
    memset(decision->conditions, 0, sizeof(decision->conditions));

    g_monitor.decision_count++;
    return decision;
}

/* ============================================================================
 * Public API Implementation
 * ============================================================================ */

/**
 * @brief Record coverage at address
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_record_coverage(uint64_t address)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (address == 0) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Find or create entry */
    cov_entry_t* entry = find_or_create_entry(address, COV_FLAG_NONE);
    if (entry == NULL) {
        return MONITOR_ERR_BUFFER_FULL;
    }

    /* Increment hit count */
    entry->hit_count++;

    return MONITOR_OK;
}

/**
 * @brief Record branch coverage
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_record_branch(uint64_t address, int taken)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (address == 0) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Find or create entry with branch flag */
    cov_entry_t* entry = find_or_create_entry(address, COV_FLAG_BRANCH);
    if (entry == NULL) {
        return MONITOR_ERR_BUFFER_FULL;
    }

    /* Increment hit count */
    entry->hit_count++;

    /* Store branch direction in data field */
    entry->data = taken ? 1 : 0;

    return MONITOR_OK;
}

/**
 * @brief Record function call
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_record_function(uint64_t address, uint32_t function_id)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (address == 0) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Find or create entry with function flag */
    cov_entry_t* entry = find_or_create_entry(address, COV_FLAG_FUNCTION);
    if (entry == NULL) {
        return MONITOR_ERR_BUFFER_FULL;
    }

    /* Increment call count */
    entry->hit_count++;

    /* Store function ID in data field */
    entry->data = function_id;

    return MONITOR_OK;
}

/**
 * @brief Record MC/DC condition
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_record_mcdc_condition(uint32_t decision_id,
                                   uint32_t condition_id,
                                   uint8_t value)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (!(g_monitor.config.flags & MONITOR_FLAG_MCDC)) {
        return MONITOR_OK;  /* Silently ignore if MC/DC disabled */
    }

    /* Find or create decision */
    cov_decision_t* decision = find_or_create_decision(decision_id);
    if (decision == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    /* Check if condition_id is valid */
    if (condition_id >= MAX_CONDITIONS) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Update condition count */
    cov_condition_t* condition = &decision->conditions[condition_id];
    condition->condition_id = condition_id;

    /* Update true/false counts */
    if (value) {
        condition->true_count++;
    } else {
        condition->false_count++;
    }

    /* Update num_conditions if needed */
    if (condition_id >= decision->num_conditions) {
        decision->num_conditions = condition_id + 1;
    }

    return MONITOR_OK;
}

/**
 * @brief Record MC/DC decision outcome
 *
 * See verocode_monitor.h for documentation.
 */
int monitor_record_mcdc_decision(uint32_t decision_id, uint8_t outcome)
{
    if (!g_monitor.initialized) {
        return MONITOR_ERR_NOT_INIT;
    }

    if (!(g_monitor.config.flags & MONITOR_FLAG_MCDC)) {
        return MONITOR_OK;  /* Silently ignore if MC/DC disabled */
    }

    /* Find decision */
    cov_decision_t* decision = find_decision(decision_id);
    if (decision == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Update outcome counts */
    if (outcome) {
        decision->true_count++;
    } else {
        decision->false_count++;
    }

    return MONITOR_OK;
}
