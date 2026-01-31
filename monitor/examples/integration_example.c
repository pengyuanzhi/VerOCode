/**
 * @file integration_example.c
 * @brief VerOCode Monitor - Embedded system integration example
 *
 * Demonstrates how to integrate VerOCode Monitor into a real embedded
 * application, such as a flight control system.
 */

#include "verocode_monitor.h"
#include <stdio.h>
#include <stdint.h>

/* ============================================================================
 * System Configuration
 * ============================================================================ */

/* Sensor thresholds */
#define ALTITUDE_MAX_KM       10.0f
#define SPEED_MAX_KNOTS       250.0f
#define TEMP_MAX_CELSIUS      85.0f

/* System states */
typedef enum {
    SYSTEM_STATE_NORMAL = 0,
    SYSTEM_STATE_WARNING,
    SYSTEM_STATE_CRITICAL,
    SYSTEM_STATE_EMERGENCY,
} system_state_t;

/* Sensor data */
typedef struct {
    float altitude_km;      /* Altitude in km */
    float speed_knots;      /* Speed in knots */
    float temp_celsius;     /* Temperature in Celsius */
    uint8_t sensor_status;  /* Sensor status flags */
    uint8_t override_sw;    /* Pilot override switch */
} sensor_data_t;

/* ============================================================================
 * Safety-Critical Decisions (DO-178C DAL A)
 * ============================================================================ */

/**
 * @brief Altitude alert decision
 *
 * Decision: (altitude > max) && sensors_ok || pilot_override
 *
 * MC/DC Requirements:
 * - Condition 1: altitude > max_altitude
 * - Condition 2: sensors_ok
 * - Condition 3: pilot_override
 *
 * DO-178C DAL A: All conditions must have independence pairs
 */
static uint8_t check_altitude_alert(const sensor_data_t* sensors)
{
    /* Extract conditions */
    int cond_altitude_high = (sensors->altitude_km > ALTITUDE_MAX_KM);
    int cond_sensors_ok = (sensors->sensor_status & 0x01);
    int cond_override = (sensors->override_sw != 0);

    /* Record MC/DC condition evaluations */
    MONITOR_MCDC_CONDITION(1, 0, cond_altitude_high);
    MONITOR_MCDC_CONDITION(1, 1, cond_sensors_ok);
    MONITOR_MCDC_CONDITION(1, 2, cond_override);

    /* Evaluate decision */
    int result = (cond_altitude_high && cond_sensors_ok) || cond_override;

    /* Record MC/DC decision outcome */
    MONITOR_MCDC_DECISION(1, result);

    return (uint8_t)result;
}

/**
 * @brief Overheat protection decision
 *
 * Decision: temperature > max && !emergency_mode
 *
 * MC/DC Requirements:
 * - Condition 1: temperature > max
 * - Condition 2: !emergency_mode
 */
static uint8_t check_overheat_protection(const sensor_data_t* sensors,
                                         system_state_t state)
{
    int cond_overheating = (sensors->temp_celsius > TEMP_MAX_CELSIUS);
    int cond_no_emergency = (state != SYSTEM_STATE_EMERGENCY);

    /* Record MC/DC */
    MONITOR_MCDC_CONDITION(2, 0, cond_overheating);
    MONITOR_MCDC_CONDITION(2, 1, cond_no_emergency);

    int result = cond_overheating && cond_no_emergency;

    MONITOR_MCDC_DECISION(2, result);

    return (uint8_t)result;
}

/**
 * @brief Landing gear deployment decision
 *
 * Decision: airspeed_safe && altitude_safe && !override
 *
 * MC/DC Requirements: 3 conditions
 */
static uint8_t check_landing_gear_safe(float airspeed, float altitude, int override)
{
    int cond_airspeed = (airspeed < 150.0f);
    int cond_altitude = (altitude < 1.0f);
    int cond_no_override = !override;

    /* Record MC/DC */
    MONITOR_MCDC_CONDITION(3, 0, cond_airspeed);
    MONITOR_MCDC_CONDITION(3, 1, cond_altitude);
    MONITOR_MCDC_CONDITION(3, 2, cond_no_override);

    int result = cond_airspeed && cond_altitude && cond_no_override;

    MONITOR_MCDC_DECISION(3, result);

    return (uint8_t)result;
}

/* ============================================================================
 * System Functions with Coverage Tracking
 * ============================================================================ */

void initialize_system(void)
{
    MONITOR_FUNCTION_ENTRY();

    /* System initialization code */
    printf("System initializing...\n");
}

void read_sensors(sensor_data_t* sensors)
{
    MONITOR_FUNCTION_ENTRY();

    /* Simulate sensor readings */
    static float altitude = 5.0f;
    static float speed = 180.0f;
    static float temp = 45.0f;

    sensors->altitude_km = altitude;
    sensors->speed_knots = speed;
    sensors->temp_celsius = temp;
    sensors->sensor_status = 0x03;  /* All sensors OK */
    sensors->override_sw = 0;
}

void process_normal_mode(const sensor_data_t* sensors)
{
    MONITOR_FUNCTION_ENTRY();

    /* Check altitude alert */
    uint8_t alert = check_altitude_alert(sensors);
    if (alert) {
        printf("WARNING: Altitude alert!\n");
        MONITOR_BRANCH(0x1000, 1);
    } else {
        MONITOR_BRANCH(0x1000, 0);
    }

    /* Check overheat protection */
    uint8_t overheat = check_overheat_protection(sensors, SYSTEM_STATE_NORMAL);
    if (overheat) {
        printf("WARNING: Overheat protection active!\n");
        MONITOR_BRANCH(0x2000, 1);
    } else {
        MONITOR_BRANCH(0x2000, 0);
    }
}

void process_emergency_mode(const sensor_data_t* sensors)
{
    MONITOR_FUNCTION_ENTRY();

    /* Emergency mode has different logic */
    printf("EMERGENCY mode active\n");

    uint8_t gear_safe = check_landing_gear_safe(sensors->speed_knots,
                                                sensors->altitude_km,
                                                sensors->override_sw);
    if (gear_safe) {
        printf("Landing gear can be deployed\n");
        MONITOR_BRANCH(0x3000, 1);
    } else {
        printf("WARNING: Landing gear unsafe!\n");
        MONITOR_BRANCH(0x3000, 0);
    }
}

/* ============================================================================
 * Test Vectors for MC/DC Verification
 * ============================================================================ */

/**
 * @brief Generate test vectors for altitude alert
 *
 * Creates 4 test vectors to achieve MC/DC coverage:
 * - n conditions = 3
 * - minimum vectors = n + 1 = 4
 */
static void test_altitude_alert_mcdc(void)
{
    printf("\n=== Testing Altitude Alert MC/DC ===\n");

    sensor_data_t test_cases[] = {
        /* Vector 1: altitude HIGH, sensors OK, no override -> TRUE */
        { .altitude_km = 12.0f, .sensor_status = 0x01, .override_sw = 0 },

        /* Vector 2: altitude LOW, sensors OK, no override -> FALSE */
        { .altitude_km = 5.0f, .sensor_status = 0x01, .override_sw = 0 },

        /* Vector 3: altitude HIGH, sensors BAD, no override -> FALSE */
        { .altitude_km = 12.0f, .sensor_status = 0x00, .override_sw = 0 },

        /* Vector 4: altitude LOW, sensors OK, override ON -> TRUE */
        { .altitude_km = 5.0f, .sensor_status = 0x01, .override_sw = 1 },
    };

    for (size_t i = 0; i < 4; i++) {
        printf("Vector %zu: ", i + 1);
        uint8_t result = check_altitude_alert(&test_cases[i]);
        printf("Result: %d\n", result);
    }
}

/**
 * @brief Generate test vectors for overheat protection
 *
 * Creates 3 test vectors for 2 conditions:
 * - n + 1 = 3 vectors
 */
static void test_overheat_protection_mcdc(void)
{
    printf("\n=== Testing Overheat Protection MC/DC ===\n");

    sensor_data_t test_cases[] = {
        /* Vector 1: overheating, no emergency -> TRUE */
        { .temp_celsius = 90.0f },
        /* Vector 2: normal temp, no emergency -> FALSE */
        { .temp_celsius = 50.0f },
        /* Vector 3: overheating, emergency mode -> FALSE */
        { .temp_celsius = 90.0f },
    };

    system_state_t states[] = {
        SYSTEM_STATE_NORMAL,
        SYSTEM_STATE_NORMAL,
        SYSTEM_STATE_EMERGENCY,
    };

    for (size_t i = 0; i < 3; i++) {
        printf("Vector %zu: ", i + 1);
        uint8_t result = check_overheat_protection(&test_cases[i], states[i]);
        printf("Result: %d\n", result);
    }
}

/* ============================================================================
 * Main Application
 * ============================================================================ */

int main(int argc, char* argv[])
{
    (void)argc;
    (void)argv;

    printf("========================================\n");
    printf("VerOCode Monitor - Integration Example\n");
    printf("Flight Control System Simulation\n");
    printf("========================================\n\n");

    /* -------------------------------------------------------------------------
     * Step 1: Initialize Monitor with MC/DC enabled
     * ------------------------------------------------------------------------- */
    printf("Step 1: Initializing Monitor\n");
    printf("------------------------------\n");

    monitor_config_t config = monitor_get_default_config();
    config.flags |= MONITOR_FLAG_MCDC;  /* Enable MC/DC */
    config.enable_mcdc = 1;
    config.export_format = EXPORT_FORMAT_TEXT;
    config.export_path = "flight_control_coverage.txt";

    if (monitor_init(&config) != MONITOR_OK) {
        fprintf(stderr, "Failed to initialize monitor!\n");
        return 1;
    }

    printf("Monitor initialized with MC/DC support\n\n");

    /* -------------------------------------------------------------------------
     * Step 2: Run MC/DC test vectors to achieve independence pairs
     * ------------------------------------------------------------------------- */
    printf("Step 2: Running MC/DC Test Vectors\n");
    printf("------------------------------------\n");

    test_altitude_alert_mcdc();
    test_overheat_protection_mcdc();

    printf("\n");

    /* -------------------------------------------------------------------------
     * Step 3: Simulate normal operation
     * ------------------------------------------------------------------------- */
    printf("Step 3: Simulating Normal Operation\n");
    printf("------------------------------------\n");

    sensor_data_t sensors;
    system_state_t state = SYSTEM_STATE_NORMAL;

    initialize_system();
    read_sensors(&sensors);

    printf("Altitude: %.1f km, Speed: %.0f knots, Temp: %.0f C\n",
           sensors.altitude_km, sensors.speed_knots, sensors.temp_celsius);

    process_normal_mode(&sensors);

    printf("\n");

    /* -------------------------------------------------------------------------
     * Step 4: Simulate emergency scenario
     * ------------------------------------------------------------------------- */
    printf("Step 4: Simulating Emergency Scenario\n");
    printf("--------------------------------------\n");

    state = SYSTEM_STATE_EMERGENCY;
    sensors.override_sw = 1;  /* Pilot engages override */

    process_emergency_mode(&sensors);

    printf("\n");

    /* -------------------------------------------------------------------------
     * Step 5: Generate MC/DC report
     * ------------------------------------------------------------------------- */
    printf("Step 5: Generating MC/DC Report\n");
    printf("-------------------------------\n");

    /* Get coverage statistics */
    cov_statistics_t stats;
    monitor_get_statistics(&stats);

    printf("Coverage Statistics:\n");
    printf("  Total Entries:    %u\n", stats.total_entries);
    printf("  Covered Entries:  %u\n", stats.covered_entries);
    printf("  Coverage:         %.1f%%\n", stats.coverage_percentage);
    printf("  Total Decisions:  %u\n", stats.total_decisions);
    printf("  Covered Decisions: %u\n", stats.covered_decisions);
    printf("  Total Conditions: %u\n", stats.total_conditions);
    printf("  Covered Conditions: %u\n", stats.covered_conditions);

    /* -------------------------------------------------------------------------
     * Step 6: Export coverage data
     * ------------------------------------------------------------------------- */
    printf("\nStep 6: Exporting Coverage Data\n");
    printf("-------------------------------\n");

    int ret = monitor_export(NULL);
    if (ret == MONITOR_OK) {
        printf("Coverage data exported to: %s\n", config.export_path);
    } else {
        printf("Failed to export coverage data\n");
    }

    /* -------------------------------------------------------------------------
     * Step 7: Cleanup
     * ------------------------------------------------------------------------- */
    printf("\nStep 7: Shutting Down\n");
    printf("---------------------\n");

    monitor_shutdown();

    printf("Integration example complete!\n");
    printf("\nGenerated files:\n");
    printf("  - flight_control_coverage.txt (Coverage data)\n");
    printf("\nTo analyze with VerOCode Analyzer:\n");
    printf("  verocode-analyzer --mcdc --compliance-report DO-178C-DAL-A \\\n");
    printf("    listing.txt flight_control_coverage.txt -o report/\n");

    return 0;
}
