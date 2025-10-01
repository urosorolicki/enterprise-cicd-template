package com.enterprise.app.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;

import java.time.Instant;
import java.util.Map;

/**
 * Health Check Response DTO
 * Data transfer object for health check responses
 */
@Schema(description = "Health check response")
public class HealthCheckResponse {

    @Schema(description = "Overall health status", example = "OK")
    private String status;

    @Schema(description = "Response timestamp")
    private Instant timestamp;

    @Schema(description = "Application uptime in milliseconds")
    private long uptime;

    @Schema(description = "Request ID for tracing")
    @JsonProperty("request_id")
    private String requestId;

    @Schema(description = "Application version")
    private String version;

    @Schema(description = "Environment name")
    private String environment;

    @Schema(description = "System information")
    private Map<String, Object> system;

    @Schema(description = "Dependencies health status")
    private Map<String, Map<String, Object>> dependencies;

    // Constructors
    public HealthCheckResponse() {}

    public HealthCheckResponse(String status, Instant timestamp, long uptime, String requestId) {
        this.status = status;
        this.timestamp = timestamp;
        this.uptime = uptime;
        this.requestId = requestId;
    }

    // Getters and Setters
    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public Instant getTimestamp() {
        return timestamp;
    }

    public void setTimestamp(Instant timestamp) {
        this.timestamp = timestamp;
    }

    public long getUptime() {
        return uptime;
    }

    public void setUptime(long uptime) {
        this.uptime = uptime;
    }

    public String getRequestId() {
        return requestId;
    }

    public void setRequestId(String requestId) {
        this.requestId = requestId;
    }

    public String getVersion() {
        return version;
    }

    public void setVersion(String version) {
        this.version = version;
    }

    public String getEnvironment() {
        return environment;
    }

    public void setEnvironment(String environment) {
        this.environment = environment;
    }

    public Map<String, Object> getSystem() {
        return system;
    }

    public void setSystem(Map<String, Object> system) {
        this.system = system;
    }

    public Map<String, Map<String, Object>> getDependencies() {
        return dependencies;
    }

    public void setDependencies(Map<String, Map<String, Object>> dependencies) {
        this.dependencies = dependencies;
    }

    @Override
    public String toString() {
        return "HealthCheckResponse{" +
                "status='" + status + '\'' +
                ", timestamp=" + timestamp +
                ", uptime=" + uptime +
                ", requestId='" + requestId + '\'' +
                ", version='" + version + '\'' +
                ", environment='" + environment + '\'' +
                '}';
    }
}
