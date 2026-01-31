/**
 * @file coverage_types.h
 * @brief VerOCode Monitor - Coverage data type definitions
 *
 * This file defines the core data structures for coverage data collection
 * in embedded systems.
 */

#ifndef VEROCODE_COVERAGE_TYPES_H
#define VEROCODE_COVERAGE_TYPES_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Constants and Magic Numbers
 * ============================================================================ */

/** Magic number for coverage data file ("VCOV" in little-endian) */
#define COV_MAGIC           0x56434F56U

/** Current version of coverage data format */
#define COV_VERSION         1

/** Maximum number of conditions per decision (for MC/DC) */
#define MAX_CONDITIONS      16

/** Coverage entry flags */
#define COV_FLAG_NONE      0x00000000U  /**< No special flags */
#define COV_FLAG_MCDC      0x00000001U  /**< MC/DC entry */
#define COV_FLAG_DECISION  0x00000002U  /**< Decision coverage */
#define COV_FLAG_CONDITION 0x00000004U  /**< Condition coverage */
#define COV_FLAG_FUNCTION  0x00000008U  /**< Function coverage */
#define COV_FLAG_BRANCH    0x00000010U  /**< Branch coverage */

/* ============================================================================
 * Core Data Types
 * ============================================================================ */

/**
 * @brief Coverage entry type
 *
 * Represents a single coverage data point with address, hit count,
 * and optional MC/DC information.
 */
typedef struct {
    uint64_t    address;        /**< Code address */
    uint32_t    hit_count;      /**< Number of times executed */
    uint32_t    flags;          /**< Coverage flags (see COV_FLAG_*) */
    uint32_t    data;           /**< Additional data (MC/DC condition ID, etc.) */
    uint32_t    reserved;       /**< Reserved for future use */
} cov_entry_t;

/**
 * @brief MC/DC test vector
 *
 * Represents a single test vector for MC/DC analysis.
 * Tracks condition values and decision outcome.
 */
typedef struct {
    uint32_t    vector_id;      /**< Vector identifier */
    uint8_t     condition_values[MAX_CONDITIONS];  /**< Condition values (0/1) */
    uint8_t     num_conditions; /**< Number of conditions */
    uint8_t     decision_outcome; /**< Decision outcome (0=false, 1=true) */
    uint8_t     reserved;       /**< Reserved for alignment */
} cov_mcdc_vector_t;

/**
 * @brief MC/DC condition coverage
 *
 * Tracks coverage for a single condition within a decision.
 */
typedef struct {
    uint32_t    condition_id;   /**< Condition identifier */
    uint32_t    true_count;     /**< Times evaluated to TRUE */
    uint32_t    false_count;    /**< Times evaluated to FALSE */
    uint8_t     independence;   /**< Has independence pair (0/1) */
    uint8_t     reserved[3];    /**< Reserved for alignment */
} cov_condition_t;

/**
 * @brief MC/DC decision coverage
 *
 * Tracks MC/DC coverage for a complete decision.
 */
typedef struct {
    uint64_t    address;        /**< Decision address */
    uint32_t    decision_id;    /**< Decision identifier */
    uint32_t    true_count;     /**< Times evaluated to TRUE */
    uint32_t    false_count;    /**< Times evaluated to FALSE */
    uint8_t     num_conditions; /**< Number of conditions */
    cov_condition_t conditions[MAX_CONDITIONS]; /**< Condition coverage */
} cov_decision_t;

/**
 * @brief Function coverage entry
 *
 * Tracks whether a function has been called.
 */
typedef struct {
    uint64_t    address;        /**< Function entry address */
    uint32_t    function_id;    /**< Function identifier */
    uint32_t    call_count;     /**< Number of calls */
    uint8_t     covered;        /**< Function called (0/1) */
    uint8_t     reserved[3];    /**< Reserved for alignment */
} cov_function_t;

/**
 * @brief Coverage data header
 *
 * File header for exported coverage data.
 */
typedef struct {
    uint32_t    magic;          /**< Magic number (COV_MAGIC) */
    uint32_t    version;        /**< Format version */
    uint64_t    timestamp;      /**< Collection timestamp */
    uint32_t    entry_count;    /**< Number of entries */
    uint32_t    flags;          /**< Global flags */
    uint32_t    reserved[2];    /**< Reserved for future use */
} cov_header_t;

/**
 * @brief Coverage statistics
 *
 * Summary statistics for collected coverage data.
 */
typedef struct {
    uint32_t    total_entries;      /**< Total coverage entries */
    uint32_t    covered_entries;    /**< Entries with hit_count > 0 */
    uint32_t    total_decisions;    /**< Total decisions */
    uint32_t    covered_decisions;  /**< Decisions with both TRUE/FALSE */
    uint32_t    total_conditions;   /**< Total conditions */
    uint32_t    covered_conditions; /**< Conditions with both TRUE/FALSE */
    uint32_t    total_functions;    /**< Total functions */
    uint32_t    covered_functions;  /**< Functions called at least once */
    float       coverage_percentage; /**< Overall coverage % */
} cov_statistics_t;

/* ============================================================================
 * Buffer Pool Configuration
 * ============================================================================ */

/**
 * @brief Buffer pool configuration
 *
 * Configuration for memory buffer pool used in coverage collection.
 */
typedef struct {
    void*       base_address;   /**< Base address of buffer pool */
    size_t      pool_size;      /**< Total size of buffer pool */
    size_t      entry_size;     /**< Size of each entry */
    uint32_t    max_entries;    /**< Maximum number of entries */
} cov_buffer_config_t;

/* ============================================================================
 * Utility Macros
 * ============================================================================ */

/** Get coverage percentage from covered/total */
#define COV_PERCENTAGE(covered, total) \
    ((total) > 0 ? (float)(covered) * 100.0f / (float)(total) : 0.0f)

/** Check if address is covered */
#define IS_COVERED(entry) ((entry).hit_count > 0)

/** Mark entry as covered */
#define MARK_COVERED(entry) do { if ((entry).hit_count == 0) (entry).hit_count = 1; } while(0)

/** Increment hit count */
#define INC_HIT_COUNT(entry) ((entry).hit_count++)

#ifdef __cplusplus
}
#endif

#endif /* VEROCODE_COVERAGE_TYPES_H */
