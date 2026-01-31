/**
 * @file unit_tests.c
 * @brief VerOCode Monitor - Unit tests
 *
 * Basic unit tests for VerOCode Monitor.
 */

#include "verocode_monitor.h"
#include <stdio.h>
#include <assert.h>

/* Test counters */
static int tests_passed = 0;
static int tests_failed = 0;

/* Test macros */
#define TEST_START(name) \
    printf("Testing: %s...", name); \
    fflush(stdout);

#define TEST_ASSERT(condition, message) \
    if (!(condition)) { \
        printf(" FAIL\n  Assertion failed: %s\n", message); \
        tests_failed++; \
        return; \
    }

#define TEST_PASS() \
    printf(" PASS\n"); \
    tests_passed++;

/* ============================================================================
 * Test: Initialization
 * ============================================================================ */

static void test_init_default(void)
{
    TEST_START("Init with default config");

    monitor_config_t config = monitor_get_default_config();
    int ret = monitor_init(&config);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to initialize");
    TEST_ASSERT(monitor_is_initialized() == 1, "Not marked as initialized");

    monitor_shutdown();
    TEST_PASS();
}

static void test_init_null_config(void)
{
    TEST_START("Init with NULL config");

    int ret = monitor_init(NULL);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to initialize with NULL");
    TEST_ASSERT(monitor_is_initialized() == 1, "Not marked as initialized");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Coverage Recording
 * ============================================================================ */

static void test_record_coverage(void)
{
    TEST_START("Record basic coverage");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    int ret = monitor_record_coverage(0x1000);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to record coverage");
    TEST_ASSERT(monitor_get_entry_count() == 1, "Entry count mismatch");

    monitor_shutdown();
    TEST_PASS();
}

static void test_record_multiple_coverage(void)
{
    TEST_START("Record multiple coverage points");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    monitor_record_coverage(0x1000);
    monitor_record_coverage(0x2000);
    monitor_record_coverage(0x3000);

    TEST_ASSERT(monitor_get_entry_count() == 3, "Entry count mismatch");

    monitor_shutdown();
    TEST_PASS();
}

static void test_record_duplicate_address(void)
{
    TEST_START("Record duplicate address");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    monitor_record_coverage(0x1000);
    monitor_record_coverage(0x1000);  /* Same address */

    TEST_ASSERT(monitor_get_entry_count() == 1, "Should not create duplicate entry");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Branch Coverage
 * ============================================================================ */

static void test_record_branch(void)
{
    TEST_START("Record branch coverage");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    int ret = monitor_record_branch(0x2000, 1);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to record branch");
    TEST_ASSERT(monitor_get_entry_count() == 1, "Entry count mismatch");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Function Coverage
 * ============================================================================ */

static void test_record_function(void)
{
    TEST_START("Record function coverage");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    int ret = monitor_record_function(0x3000, 42);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to record function");
    TEST_ASSERT(monitor_get_entry_count() == 1, "Entry count mismatch");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Statistics
 * ============================================================================ */

static void test_statistics(void)
{
    TEST_START("Get coverage statistics");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    /* Record some coverage */
    monitor_record_coverage(0x1000);
    monitor_record_coverage(0x1000);  /* Hit twice */
    monitor_record_coverage(0x2000);  /* Hit once */

    cov_statistics_t stats;
    int ret = monitor_get_statistics(&stats);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to get statistics");
    TEST_ASSERT(stats.total_entries == 2, "Total entries mismatch");
    TEST_ASSERT(stats.covered_entries == 2, "Covered entries mismatch");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Is Covered
 * ============================================================================ */

static void test_is_covered(void)
{
    TEST_START("Check if address is covered");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    monitor_record_coverage(0x1000);

    int covered = monitor_is_covered(0x1000);

    TEST_ASSERT(covered == 1, "Address should be covered");

    int not_covered = monitor_is_covered(0x9999);

    TEST_ASSERT(not_covered == 0, "Address should not be covered");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Export
 * ============================================================================ */

static void test_export_text(void)
{
    TEST_START("Export to text format");

    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "/tmp/test_coverage.txt";

    monitor_init(&config);
    monitor_record_coverage(0x1000);

    int ret = monitor_export(NULL);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to export");

    monitor_shutdown();
    TEST_PASS();
}

static void test_export_binary(void)
{
    TEST_START("Export to binary format");

    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_BINARY;
    config.export_path = "/tmp/test_coverage.cov";

    monitor_init(&config);
    monitor_record_coverage(0x1000);

    int ret = monitor_export(NULL);

    TEST_ASSERT(ret == MONITOR_OK, "Failed to export");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: MC/DC
 * ============================================================================ */

static void test_mcdc_coverage(void)
{
    TEST_START("MC/DC coverage recording");

    monitor_config_t config = monitor_get_default_config();
    config.flags |= MONITOR_FLAG_MCDC;
    config.enable_mcdc = 1;

    monitor_init(&config);

    /* Record MC/DC data */
    monitor_record_mcdc_condition(1, 0, 1);  /* Decision 1, Condition 0 = TRUE */
    monitor_record_mcdc_condition(1, 1, 0);  /* Decision 1, Condition 1 = FALSE */
    monitor_record_mcdc_decision(1, 1);      /* Decision 1 outcome = TRUE */

    cov_statistics_t stats;
    monitor_get_statistics(&stats);

    TEST_ASSERT(stats.total_decisions == 1, "Decision count mismatch");
    TEST_ASSERT(stats.total_conditions == 2, "Condition count mismatch");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Test: Error Handling
 * ============================================================================ */

static void test_not_initialized(void)
{
    TEST_START("Operations without initialization");

    /* Make sure we're not initialized */
    monitor_shutdown();

    int ret = monitor_record_coverage(0x1000);

    TEST_ASSERT(ret == MONITOR_ERR_NOT_INIT, "Should return NOT_INIT error");

    TEST_PASS();
}

static void test_invalid_arguments(void)
{
    TEST_START("Invalid arguments");

    monitor_init(NULL);

    int ret = monitor_record_coverage(0);  /* Invalid address */

    TEST_ASSERT(ret == MONITOR_ERR_INVALID_ARG, "Should return INVALID_ARG error");

    monitor_shutdown();
    TEST_PASS();
}

/* ============================================================================
 * Main Test Runner
 * ============================================================================ */

int main(int argc, char* argv[])
{
    (void)argc;
    (void)argv;

    printf("========================================\n");
    printf("VerOCode Monitor - Unit Tests\n");
    printf("========================================\n\n");

    /* Run all tests */
    test_init_default();
    test_init_null_config();

    test_record_coverage();
    test_record_multiple_coverage();
    test_record_duplicate_address();

    test_record_branch();
    test_record_function();

    test_statistics();
    test_is_covered();

    test_export_text();
    test_export_binary();

    test_mcdc_coverage();

    test_not_initialized();
    test_invalid_arguments();

    /* Print summary */
    printf("\n========================================\n");
    printf("Test Summary:\n");
    printf("  Passed: %d\n", tests_passed);
    printf("  Failed: %d\n", tests_failed);
    printf("========================================\n");

    return (tests_failed > 0) ? 1 : 0;
}
