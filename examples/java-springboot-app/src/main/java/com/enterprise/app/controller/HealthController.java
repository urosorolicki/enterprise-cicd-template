package com.enterprise.app.controller;

import com.enterprise.app.dto.HealthCheckResponse;
import com.enterprise.app.service.HealthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import jakarta.servlet.http.HttpServletRequest;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;

/**
 * Health Check Controller
 * Provides health check endpoints for monitoring and load balancer probes
 */
@RestController
@RequestMapping("/health")
@Tag(name = "Health", description = "Health check endpoints")
public class HealthController {

    private final HealthService healthService;

    @Autowired
    public HealthController(HealthService healthService) {
        this.healthService = healthService;
    }

    @GetMapping
    @Operation(summary = "Basic health check", description = "Returns simple OK status for load balancers")
    public ResponseEntity<Map<String, Object>> healthCheck(HttpServletRequest request) {
        Map<String, Object> response = new HashMap<>();
        response.put("status", "OK");
        response.put("timestamp", Instant.now());
        response.put("uptime", System.currentTimeMillis() - getStartTime());
        response.put("requestId", getRequestId(request));
        
        return ResponseEntity.ok(response);
    }

    @GetMapping("/detailed")
    @Operation(summary = "Detailed health check", description = "Returns comprehensive application health information")
    public ResponseEntity<HealthCheckResponse> detailedHealthCheck(HttpServletRequest request) {
        HealthCheckResponse healthResponse = healthService.getDetailedHealth(getRequestId(request));
        
        if ("ERROR".equals(healthResponse.getStatus())) {
            return ResponseEntity.status(503).body(healthResponse);
        }
        
        return ResponseEntity.ok(healthResponse);
    }

    @GetMapping("/live")
    @Operation(summary = "Liveness probe", description = "Used by Kubernetes to determine if the container should be restarted")
    public ResponseEntity<Map<String, Object>> livenessProbe(HttpServletRequest request) {
        Map<String, Object> response = new HashMap<>();
        response.put("status", "ALIVE");
        response.put("timestamp", Instant.now());
        response.put("requestId", getRequestId(request));
        
        return ResponseEntity.ok(response);
    }

    @GetMapping("/ready")
    @Operation(summary = "Readiness probe", description = "Used by Kubernetes to determine if the container is ready to receive traffic")
    public ResponseEntity<Map<String, Object>> readinessProbe(HttpServletRequest request) {
        Map<String, Object> response = healthService.getReadinessStatus(getRequestId(request));
        
        boolean isReady = "READY".equals(response.get("status"));
        
        if (!isReady) {
            return ResponseEntity.status(503).body(response);
        }
        
        return ResponseEntity.ok(response);
    }

    @GetMapping("/startup")
    @Operation(summary = "Startup probe", description = "Used by Kubernetes during container startup")
    public ResponseEntity<Map<String, Object>> startupProbe(HttpServletRequest request) {
        Map<String, Object> response = healthService.getStartupStatus(getRequestId(request));
        
        boolean isStarted = "STARTED".equals(response.get("status"));
        
        if (!isStarted) {
            return ResponseEntity.status(503).body(response);
        }
        
        return ResponseEntity.ok(response);
    }

    @GetMapping("/ping")
    @Operation(summary = "Simple ping", description = "Simple ping endpoint for basic connectivity testing")
    public ResponseEntity<Map<String, Object>> ping() {
        Map<String, Object> response = new HashMap<>();
        response.put("message", "pong");
        response.put("timestamp", Instant.now());
        
        return ResponseEntity.ok(response);
    }

    @GetMapping("/version")
    @Operation(summary = "Version information", description = "Application version information")
    public ResponseEntity<Map<String, Object>> version() {
        return ResponseEntity.ok(healthService.getVersionInfo());
    }

    private String getRequestId(HttpServletRequest request) {
        String requestId = request.getHeader("X-Request-ID");
        return requestId != null ? requestId : "unknown";
    }

    private long getStartTime() {
        // In a real application, this would be stored when the application starts
        return System.currentTimeMillis() - 60000; // Simplified for demo
    }
}
