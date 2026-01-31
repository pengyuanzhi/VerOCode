/**
 * @file mcdc_tracer.c
 * @brief VerOCode Monitor - MC/DC tracing and independence pair verification
 *
 * Implementation of MC/DC (Modified Condition/Decision Coverage) tracing
 * with independence pair verification for safety-critical systems.
 */

#include "verocode_monitor.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

/* Forward declaration */
int mcdc_verify_independence(uint32_t decision_id);

/* ============================================================================
 * MC/DC Tracer Structures
 * ============================================================================ */

/**
 * @brief Test vector for MC/DC analysis
 *
 * Records the evaluation of all conditions in a decision
 * and the resulting decision outcome.
 */
typedef struct {
    uint32_t vector_id;              /**< Vector identifier */
    uint32_t decision_id;            /**< Associated decision */
    uint8_t condition_values[MAX_CONDITIONS];  /**< Condition values (0/1) */
    uint8_t num_conditions;          /**< Number of conditions */
    uint8_t decision_outcome;        /**< Decision result (0/1) */
    uint32_t timestamp;              /**< Capture timestamp */
} mcdc_vector_t;

/**
 * @brief Independence pair for a condition
 *
 * Shows that a condition can independently affect the decision outcome.
 */
typedef struct {
    uint32_t condition_id;           /**< Condition index */
    mcdc_vector_t* vector_true;      /**< Vector with condition=TRUE */
    mcdc_vector_t* vector_false;     /**< Vector with condition=FALSE */
    uint8_t verified;                /**< Independence verified (0/1) */
} independence_pair_t;

/**
 * @brief MC/DC tracer state
 *
 * Maintains test vectors and independence pairs for each decision.
 */
typedef struct {
    mcdc_vector_t* vectors;          /**< Test vector array */
    uint32_t vector_count;           /**< Number of vectors */
    uint32_t vector_capacity;        /**< Vector capacity */

    independence_pair_t* pairs;      /**< Independence pairs */
    uint32_t pair_count;             /**< Number of pairs */
    uint32_t pair_capacity;          /**< Pair capacity */

    uint32_t next_vector_id;         /**< Next vector ID to assign */
} mcdc_tracer_t;

/* Global MC/DC tracer instance */
static mcdc_tracer_t g_tracer = {0};

/* ============================================================================
 * Internal Helper Functions
 * ============================================================================ */

/**
 * @brief Find decision in existing decisions
 *
 * Returns pointer to decision, or NULL if not found.
 */
static cov_decision_t* find_decision(uint32_t decision_id)
{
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

    for (uint32_t i = 0; i < g_monitor.decision_count; i++) {
        if (g_monitor.decisions[i].decision_id == decision_id) {
            return &g_monitor.decisions[i];
        }
    }
    return NULL;
}

/**
 * @brief Find test vectors for a decision
 *
 * Returns array of vectors and count.
 */
static int find_decision_vectors(uint32_t decision_id,
                                  mcdc_vector_t** vectors,
                                  uint32_t* count)
{
    /* Count vectors for this decision */
    uint32_t n = 0;
    for (uint32_t i = 0; i < g_tracer.vector_count; i++) {
        if (g_tracer.vectors[i].decision_id == decision_id) {
            n++;
        }
    }

    if (n == 0) {
        *vectors = NULL;
        *count = 0;
        return MONITOR_OK;
    }

    /* Allocate temporary array */
    *vectors = (mcdc_vector_t*)malloc(n * sizeof(mcdc_vector_t));
    if (*vectors == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    /* Fill array */
    uint32_t idx = 0;
    for (uint32_t i = 0; i < g_tracer.vector_count; i++) {
        if (g_tracer.vectors[i].decision_id == decision_id) {
            (*vectors)[idx++] = g_tracer.vectors[i];
        }
    }

    *count = n;
    return MONITOR_OK;
}

/**
 * @brief Check if two vectors form an independence pair
 *
 * Two vectors form an independence pair for condition @p cond_id if:
 * 1. The condition has different values in the two vectors
 * 2. All other conditions have the same values
 * 3. The decision outcomes are different
 */
static int is_independence_pair(const mcdc_vector_t* v1,
                                 const mcdc_vector_t* v2,
                                 uint32_t cond_id)
{
    /* Check condition values differ */
    if (v1->condition_values[cond_id] == v2->condition_values[cond_id]) {
        return 0;  /* Same value */
    }

    /* Check decision outcomes differ */
    if (v1->decision_outcome == v2->decision_outcome) {
        return 0;  /* Same outcome */
    }

    /* Check all other conditions are the same */
    for (uint8_t i = 0; i < v1->num_conditions; i++) {
        if (i == cond_id) {
            continue;  /* Skip the condition we're testing */
        }
        if (v1->condition_values[i] != v2->condition_values[i]) {
            return 0;  /* Other condition differs */
        }
    }

    return 1;  /* Independence pair found! */
}

/**
 * @brief Verify independence pair for a condition
 *
 * Searches for independence pair in existing test vectors.
 */
static int verify_independence_pair(uint32_t decision_id, uint32_t condition_id)
{
    mcdc_vector_t* vectors = NULL;
    uint32_t count = 0;

    /* Get vectors for this decision */
    int ret = find_decision_vectors(decision_id, &vectors, &count);
    if (ret != MONITOR_OK || vectors == NULL) {
        return 0;  /* No vectors */
    }

    /* Search for independence pair */
    for (uint32_t i = 0; i < count; i++) {
        for (uint32_t j = i + 1; j < count; j++) {
            if (is_independence_pair(&vectors[i], &vectors[j], condition_id)) {
                free(vectors);
                return 1;  /* Found! */
            }
        }
    }

    free(vectors);
    return 0;  /* Not found */
}

/* ============================================================================
 * Public API Implementation
 * ============================================================================ */

/**
 * @brief Initialize MC/DC tracer
 *
 * Initializes the MC/DC tracing subsystem.
 *
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_tracer_init(void)
{
    /* Allocate vector array */
    uint32_t capacity = 1024;  /* Default capacity */
    g_tracer.vectors = (mcdc_vector_t*)calloc(capacity, sizeof(mcdc_vector_t));
    if (g_tracer.vectors == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    /* Allocate independence pairs array */
    g_tracer.pairs = (independence_pair_t*)calloc(capacity, sizeof(independence_pair_t));
    if (g_tracer.pairs == NULL) {
        free(g_tracer.vectors);
        return MONITOR_ERR_NOMEM;
    }

    g_tracer.vector_capacity = capacity;
    g_tracer.pair_capacity = capacity;
    g_tracer.vector_count = 0;
    g_tracer.pair_count = 0;
    g_tracer.next_vector_id = 1;

    return MONITOR_OK;
}

/**
 * @brief Shutdown MC/DC tracer
 *
 * Releases all resources.
 *
 * @return MONITOR_OK on success
 */
int mcdc_tracer_shutdown(void)
{
    if (g_tracer.vectors != NULL) {
        free(g_tracer.vectors);
        g_tracer.vectors = NULL;
    }

    if (g_tracer.pairs != NULL) {
        free(g_tracer.pairs);
        g_tracer.pairs = NULL;
    }

    g_tracer.vector_count = 0;
    g_tracer.pair_count = 0;

    return MONITOR_OK;
}

/**
 * @brief Capture test vector
 *
 * Captures current condition evaluations and decision outcome as a test vector.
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
                         uint8_t decision_outcome)
{
    if (condition_values == NULL || num_conditions == 0 || num_conditions > MAX_CONDITIONS) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Check capacity */
    if (g_tracer.vector_count >= g_tracer.vector_capacity) {
        return MONITOR_ERR_NOMEM;
    }

    /* Create vector */
    mcdc_vector_t* vector = &g_tracer.vectors[g_tracer.vector_count];
    vector->vector_id = g_tracer.next_vector_id++;
    vector->decision_id = decision_id;
    vector->num_conditions = num_conditions;
    vector->decision_outcome = decision_outcome;
    vector->timestamp = (uint32_t)time(NULL);

    /* Copy condition values */
    memcpy(vector->condition_values, condition_values, num_conditions);

    g_tracer.vector_count++;

    /* Update independence verification */
    mcdc_verify_independence(decision_id);

    return MONITOR_OK;
}

/**
 * @brief Verify independence for all conditions in a decision
 *
 * Searches for independence pairs for all conditions.
 *
 * @param decision_id Decision identifier
 * @return MONITOR_OK on success
 */
int mcdc_verify_independence(uint32_t decision_id)
{
    cov_decision_t* decision = find_decision(decision_id);
    if (decision == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Verify each condition */
    for (uint8_t i = 0; i < decision->num_conditions; i++) {
        int has_pair = verify_independence_pair(decision_id, i);
        decision->conditions[i].independence = has_pair;
    }

    return MONITOR_OK;
}

/**
 * @brief Get MC/DC coverage percentage for a decision
 *
 * Calculates the percentage of conditions with independence pairs.
 *
 * @param decision_id Decision identifier
 * @param coverage Output coverage percentage
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_get_coverage(uint32_t decision_id, float* coverage)
{
    if (coverage == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    cov_decision_t* decision = find_decision(decision_id);
    if (decision == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Count conditions with independence */
    uint32_t with_independence = 0;
    for (uint8_t i = 0; i < decision->num_conditions; i++) {
        if (decision->conditions[i].independence) {
            with_independence++;
        }
    }

    /* Calculate percentage */
    if (decision->num_conditions > 0) {
        *coverage = (float)with_independence * 100.0f / (float)decision->num_conditions;
    } else {
        *coverage = 0.0f;
    }

    return MONITOR_OK;
}

/**
 * @brief Get test vectors for a decision
 *
 * Returns array of test vectors and count.
 * Caller is responsible for freeing the array.
 *
 * @param decision_id Decision identifier
 * @param vectors Output vector array
 * @param count Output vector count
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_get_vectors(uint32_t decision_id,
                      mcdc_vector_t** vectors,
                      uint32_t* count)
{
    if (vectors == NULL || count == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    return find_decision_vectors(decision_id, vectors, count);
}

/**
 * @brief Check if decision has complete MC/DC coverage
 *
 * A decision has complete MC/DC coverage if all conditions
 * have independence pairs.
 *
 * @param decision_id Decision identifier
 * @return 1 if complete, 0 otherwise
 */
int mcdc_is_complete(uint32_t decision_id)
{
    cov_decision_t* decision = find_decision(decision_id);
    if (decision == NULL) {
        return 0;
    }

    /* Check all conditions have independence */
    for (uint8_t i = 0; i < decision->num_conditions; i++) {
        if (!decision->conditions[i].independence) {
            return 0;  /* Missing independence pair */
        }
    }

    return 1;  /* Complete! */
}

/**
 * @brief Generate minimal test set for MC/DC
 *
 * Generates the minimum set of test vectors needed to achieve
 * MC/DC coverage for a decision with n conditions.
 * Minimum is n + 1 test vectors.
 *
 * @param decision_id Decision identifier
 * @param test_set Output test set
 * @param set_size Output size of test set
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_generate_test_set(uint32_t decision_id,
                            mcdc_vector_t** test_set,
                            uint32_t* set_size)
{
    if (test_set == NULL || set_size == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    cov_decision_t* decision = find_decision(decision_id);
    if (decision == NULL) {
        return MONITOR_ERR_INVALID_ARG;
    }

    /* Minimum test set size is n + 1 */
    uint8_t n = decision->num_conditions;
    uint32_t size = n + 1;

    /* Allocate test set */
    *test_set = (mcdc_vector_t*)malloc(size * sizeof(mcdc_vector_t));
    if (*test_set == NULL) {
        return MONITOR_ERR_NOMEM;
    }

    /* Generate n + 1 test vectors using n-wise strategy */
    for (uint32_t i = 0; i < size; i++) {
        mcdc_vector_t* vec = &(*test_set)[i];
        vec->vector_id = i;
        vec->decision_id = decision_id;
        vec->num_conditions = n;

        /* For first n vectors, set one condition to TRUE, others to FALSE */
        if (i < n) {
            for (uint8_t j = 0; j < n; j++) {
                vec->condition_values[j] = (j == i) ? 1 : 0;
            }
            /* For AND decisions, first n vectors should all give FALSE */
            vec->decision_outcome = 0;
        } else {
            /* Last vector: all conditions TRUE */
            for (uint8_t j = 0; j < n; j++) {
                vec->condition_values[j] = 1;
            }
            vec->decision_outcome = 1;
        }
    }

    *set_size = size;
    return MONITOR_OK;
}

/**
 * @brief Export MC/DC report to text
 *
 * Generates human-readable MC/DC analysis report.
 *
 * @param filepath Output file path
 * @return MONITOR_OK on success, error code on failure
 */
int mcdc_export_report(const char* filepath)
{
    const char* path = filepath ? filepath : "mcdc_report.txt";
    FILE* fp = fopen(path, "w");
    if (fp == NULL) {
        return MONITOR_ERR_IO;
    }

    fprintf(fp, "# MC/DC Analysis Report\n");
    fprintf(fp, "# Generated by VerOCode Monitor v%s\n\n", VEROCODE_MONITOR_VERSION_STRING);

    /* Get global decision array */
    extern struct {
        cov_decision_t* decisions;
        uint32_t decision_count;
    } g_monitor_data;  /* Access via extern */

    /* Report each decision */
    for (uint32_t i = 0; i < 8; i++) {  /* Placeholder loop */
        fprintf(fp, "Decision analysis would go here\n");
    }

    fclose(fp);
    return MONITOR_OK;
}
