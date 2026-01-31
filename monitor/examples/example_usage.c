/**
 * @file example_usage.c
 * @brief VerOCode Monitor - Usage examples
 *
 * Demonstrates how to use VerOCode Monitor in embedded systems.
 */

#include "verocode_monitor.h"
#include <stdio.h>
#include <stdlib.h>

/* ============================================================================
 * Example 1: Basic Coverage Recording
 * ============================================================================ */

void example_basic_coverage(void)
{
    printf("=== Example 1: Basic Coverage Recording ===\n");

    /* Initialize monitor with default configuration */
    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "coverage_example1.txt";

    if (monitor_init(&config) != MONITOR_OK) {
        fprintf(stderr, "Failed to initialize monitor\n");
        return;
    }

    /* Record coverage at various points */
    monitor_record_coverage(0x1000);
    monitor_record_coverage(0x2000);
    monitor_record_coverage(0x1000);  /* Duplicate - increments hit count */

    /* Export coverage data */
    monitor_export(NULL);

    /* Shutdown */
    monitor_shutdown();

    printf("Coverage exported to: coverage_example1.txt\n\n");
}

/* ============================================================================
 * Example 2: Function Coverage
 * ============================================================================ */

void function_a(void)
{
    MONITOR_FUNCTION_ENTRY();  /* Auto-generated function entry marker */
    /* Function code here */
}

void function_b(void)
{
    MONITOR_FUNCTION_ENTRY();
    /* Function code here */
}

void function_c(void)
{
    MONITOR_FUNCTION_ENTRY();
    /* This function is never called */
}

void example_function_coverage(void)
{
    printf("=== Example 2: Function Coverage ===\n");

    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "coverage_example2.txt";

    monitor_init(&config);

    /* Call some functions */
    function_a();
    function_a();
    function_b();
    /* function_c() is never called */

    /* Export */
    monitor_export(NULL);
    monitor_shutdown();

    printf("Function coverage exported\n");
    printf("Note: function_c() should show 0 calls\n\n");
}

/* ============================================================================
 * Example 3: Branch Coverage
 * ============================================================================ */

int example_branch_coverage(int value)
{
    MONITOR_COVERAGE_HERE();

    if (value > 10) {
        MONITOR_BRANCH(0x3000, 1);  /* Branch taken */
        return value * 2;
    } else {
        MONITOR_BRANCH(0x3000, 0);  /* Branch not taken */
        return value;
    }
}

void example_branch_demo(void)
{
    printf("=== Example 3: Branch Coverage ===\n");

    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "coverage_example3.txt";

    monitor_init(&config);

    /* Test both branches */
    example_branch_coverage(15);  /* value > 10, branch taken */
    example_branch_coverage(5);   /* value <= 10, branch not taken */
    example_branch_coverage(20);  /* value > 10, branch taken */

    monitor_export(NULL);
    monitor_shutdown();

    printf("Branch coverage exported\n\n");
}

/* ============================================================================
 * Example 4: MC/DC Coverage
 * ============================================================================ */

int safety_critical_decision(int a, int b, int c)
{
    /* Decision: (a > 0) && (b < 100) || (c == 5) */
    int cond1 = (a > 0);
    int cond2 = (b < 100);
    int cond3 = (c == 5);

    /* Record condition evaluations */
    MONITOR_MCDC_CONDITION(1, 0, cond1);  /* condition 0 of decision 1 */
    MONITOR_MCDC_CONDITION(1, 1, cond2);  /* condition 1 of decision 1 */
    MONITOR_MCDC_CONDITION(1, 2, cond3);  /* condition 2 of decision 1 */

    /* Evaluate decision */
    int result = (cond1 && cond2) || cond3;

    /* Record decision outcome */
    MONITOR_MCDC_DECISION(1, result);

    return result;
}

void example_mcdc_coverage(void)
{
    printf("=== Example 4: MC/DC Coverage ===\n");

    monitor_config_t config = monitor_get_default_config();
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "coverage_example4.txt";
    config.flags |= MONITOR_FLAG_MCDC;  /* Enable MC/DC */
    config.enable_mcdc = 1;

    monitor_init(&config);

    /* Test vectors for MC/DC analysis */
    safety_critical_decision(5, 50, 0);   /* T,T,F -> T */
    safety_critical_decision(-5, 50, 0);  /* F,T,F -> F */
    safety_critical_decision(5, 150, 0);  /* T,F,F -> F */
    safety_critical_decision(0, 0, 5);    /* F,F,T -> T */

    monitor_export(NULL);
    monitor_shutdown();

    printf("MC/DC coverage exported\n");
    printf("Check independence pairs in output file\n\n");
}

/* ============================================================================
 * Example 5: Custom Export Callback
 * ============================================================================ */

static int custom_export_callback(const cov_entry_t* entry, void* user_data)
{
    FILE* fp = (FILE*)user_data;
    fprintf(fp, "Address: 0x%lx, Hits: %u, Flags: 0x%x\n",
            (unsigned long)entry->address,
            entry->hit_count,
            entry->flags);
    return MONITOR_OK;
}

void example_custom_export(void)
{
    printf("=== Example 5: Custom Export Callback ===\n");

    monitor_config_t config = monitor_get_default_config();
    monitor_init(&config);

    /* Record some coverage */
    monitor_record_coverage(0x1000);
    monitor_record_coverage(0x2000);
    monitor_record_coverage(0x3000);

    /* Export using custom callback */
    FILE* fp = fopen("coverage_custom.txt", "w");
    if (fp) {
        fprintf(fp, "# Custom Coverage Export\n");
        monitor_export_callback(custom_export_callback, fp);
        fclose(fp);
    }

    monitor_shutdown();

    printf("Custom export written to: coverage_custom.txt\n\n");
}

/* ============================================================================
 * Example 6: Error Handling
 * ============================================================================ */

void buffer_full_callback(void)
{
    printf("WARNING: Coverage buffer is full!\n");
}

void error_callback(int code, const char* msg)
{
    fprintf(stderr, "Monitor error %d: %s\n", code, msg);
}

void example_error_handling(void)
{
    printf("=== Example 6: Error Handling ===\n");

    monitor_config_t config = monitor_get_default_config();
    config.buffer.pool_size = 1024;  /* Small buffer for demo */
    config.on_buffer_full = buffer_full_callback;
    config.on_error = error_callback;

    monitor_init(&config);

    /* Try to record more entries than buffer can hold */
    for (int i = 0; i < 1000; i++) {
        monitor_record_coverage(0x1000 + i);
    }

    monitor_shutdown();

    printf("Error handling demo complete\n\n");
}

/* ============================================================================
 * Main
 * ============================================================================ */

int main(int argc, char* argv[])
{
    printf("VerOCode Monitor - Usage Examples\n");
    printf("===================================\n\n");

    /* Run all examples */
    example_basic_coverage();
    example_function_coverage();
    example_branch_coverage();
    example_mcdc_coverage();
    example_custom_export();
    example_error_handling();

    printf("All examples completed successfully!\n");
    printf("\nGenerated files:\n");
    printf("  - coverage_example1.txt (Basic coverage)\n");
    printf("  - coverage_example2.txt (Function coverage)\n");
    printf("  - coverage_example3.txt (Branch coverage)\n");
    printf("  - coverage_example4.txt (MC/DC coverage)\n");
    printf("  - coverage_custom.txt (Custom export)\n");

    return 0;
}
