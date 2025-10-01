package com.enterprise.app.service;

import com.enterprise.app.dto.HealthCheckResponse;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;

import javax.sql.DataSource;
import java.sql.Connection;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;

/**
 * Health Service
 * Provides comprehensive health checking functionality
 */
@Service
public class HealthService {

    @Autowired(required = false)
    private DataSource dataSource;

    @Autowired(required = false)
    private RedisTemplate<String, Object> redisTemplate;

    public HealthCheckResponse getDetailedHealth(String requestId) {
        HealthCheckResponse response = new HealthCheckResponse();
        response.setRequestId(requestId);
        response.setTimestamp(Instant.now());
        response.setUptime(System.currentTimeMillis() - getApplicationStartTime());
        response.setVersion("1.0.0");
        response.setEnvironment(getEnvironment());
        
        // System information
        Map<String, Object> systemInfo = new HashMap<>();
        Runtime runtime = Runtime.getRuntime();
        systemInfo.put("processors", runtime.availableProcessors());
        systemInfo.put("memory", Map.of(
            "max", runtime.maxMemory() / 1024 / 1024,
            "total", runtime.totalMemory() / 1024 / 1024,
            "free", runtime.freeMemory() / 1024 / 1024,
            "used", (runtime.totalMemory() - runtime.freeMemory()) / 1024 / 1024
        ));
        systemInfo.put("javaVersion", System.getProperty("java.version"));
        systemInfo.put("osName", System.getProperty("os.name"));
        systemInfo.put("osArch", System.getProperty("os.arch"));
        
        response.setSystem(systemInfo);
        
        // Dependencies health
        Map<String, Map<String, Object>> dependencies = new HashMap<>();
        String overallStatus = "OK";
        
        // Database health
        Map<String, Object> dbHealth = checkDatabaseHealth();
        dependencies.put("database", dbHealth);
        if (!"healthy".equals(dbHealth.get("status")) && !"disabled".equals(dbHealth.get("status"))) {
            overallStatus = "DEGRADED";
        }
        
        // Redis health
        Map<String, Object> redisHealth = checkRedisHealth();
        dependencies.put("redis", redisHealth);
        if (!"healthy".equals(redisHealth.get("status")) && !"disabled".equals(redisHealth.get("status"))) {
            overallStatus = "DEGRADED";
        }
        
        // Check for critical errors
        boolean hasCriticalErrors = dependencies.values().stream()
            .anyMatch(dep -> "error".equals(dep.get("status")) || "unhealthy".equals(dep.get("status")));
        
        if (hasCriticalErrors) {
            overallStatus = "ERROR";
        }
        
        response.setStatus(overallStatus);
        response.setDependencies(dependencies);
        
        return response;
    }

    public Map<String, Object> getReadinessStatus(String requestId) {
        Map<String, Object> response = new HashMap<>();
        response.put("requestId", requestId);
        response.put("timestamp", Instant.now());
        
        boolean isReady = true;
        Map<String, Object> checks = new HashMap<>();
        
        // Check database connectivity
        Map<String, Object> dbHealth = checkDatabaseHealth();
        checks.put("database", dbHealth);
        if (!"healthy".equals(dbHealth.get("status")) && !"disabled".equals(dbHealth.get("status"))) {
            isReady = false;
        }
        
        // Check Redis connectivity
        Map<String, Object> redisHealth = checkRedisHealth();
        checks.put("redis", redisHealth);
        if (!"healthy".equals(redisHealth.get("status")) && !"disabled".equals(redisHealth.get("status"))) {
            isReady = false;
        }
        
        // Application-specific readiness checks
        checks.put("application", Map.of("status", "ready"));
        
        response.put("status", isReady ? "READY" : "NOT_READY");
        response.put("checks", checks);
        
        return response;
    }

    public Map<String, Object> getStartupStatus(String requestId) {
        Map<String, Object> response = new HashMap<>();
        response.put("requestId", requestId);
        response.put("timestamp", Instant.now());
        
        long uptime = System.currentTimeMillis() - getApplicationStartTime();
        boolean isStarted = uptime > 10000; // Consider started after 10 seconds
        
        response.put("status", isStarted ? "STARTED" : "STARTING");
        response.put("uptime", uptime);
        
        return response;
    }

    public Map<String, Object> getVersionInfo() {
        Map<String, Object> version = new HashMap<>();
        version.put("version", "1.0.0");
        version.put("environment", getEnvironment());
        version.put("buildTime", "2024-01-01T00:00:00Z"); // Would be set during build
        version.put("gitCommit", "abc123"); // Would be set during build
        version.put("timestamp", Instant.now());
        
        return version;
    }

    private Map<String, Object> checkDatabaseHealth() {
        if (dataSource == null) {
            return Map.of("status", "disabled", "message", "Database not configured");
        }
        
        try (Connection connection = dataSource.getConnection()) {
            if (connection.isValid(5)) {
                return Map.of("status", "healthy", "message", "Database connection OK");
            } else {
                return Map.of("status", "unhealthy", "message", "Database connection invalid");
            }
        } catch (Exception e) {
            return Map.of("status", "unhealthy", "message", "Database error: " + e.getMessage());
        }
    }

    private Map<String, Object> checkRedisHealth() {
        if (redisTemplate == null) {
            return Map.of("status", "disabled", "message", "Redis not configured");
        }
        
        try {
            String result = redisTemplate.getConnectionFactory().getConnection().ping();
            if ("PONG".equals(result)) {
                return Map.of("status", "healthy", "message", "Redis connection OK");
            } else {
                return Map.of("status", "unhealthy", "message", "Redis ping failed");
            }
        } catch (Exception e) {
            return Map.of("status", "unhealthy", "message", "Redis error: " + e.getMessage());
        }
    }

    private String getEnvironment() {
        return System.getProperty("spring.profiles.active", "development");
    }

    private long getApplicationStartTime() {
        // In a real application, this would be stored when the application starts
        return System.currentTimeMillis() - 60000; // Simplified for demo
    }
}
