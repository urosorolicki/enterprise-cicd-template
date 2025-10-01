const express = require('express');
const router = express.Router();

// =============================================================================
// Health Check Endpoints
// =============================================================================

/**
 * Basic health check endpoint
 * Returns simple OK status for load balancers
 */
router.get('/', (req, res) => {
  res.status(200).json({
    status: 'OK',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    requestId: req.id
  });
});

/**
 * Detailed health check endpoint
 * Returns comprehensive application health information
 */
router.get('/detailed', async (req, res) => {
  const healthCheck = {
    status: 'OK',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    requestId: req.id,
    version: process.env.npm_package_version || '1.0.0',
    environment: process.env.NODE_ENV || 'development',
    system: {
      platform: process.platform,
      arch: process.arch,
      nodeVersion: process.version,
      memory: {
        used: Math.round(process.memoryUsage().heapUsed / 1024 / 1024 * 100) / 100,
        total: Math.round(process.memoryUsage().heapTotal / 1024 / 1024 * 100) / 100,
        external: Math.round(process.memoryUsage().external / 1024 / 1024 * 100) / 100
      },
      cpu: process.cpuUsage(),
      pid: process.pid
    },
    dependencies: {}
  };

  // Check database connection (if configured)
  if (process.env.DATABASE_URL) {
    try {
      // Add database health check here
      healthCheck.dependencies.database = { status: 'OK', responseTime: 0 };
    } catch (error) {
      healthCheck.status = 'DEGRADED';
      healthCheck.dependencies.database = { 
        status: 'ERROR', 
        error: error.message 
      };
    }
  }

  // Check Redis connection (if configured)
  if (process.env.REDIS_URL) {
    try {
      // Add Redis health check here
      healthCheck.dependencies.redis = { status: 'OK', responseTime: 0 };
    } catch (error) {
      healthCheck.status = 'DEGRADED';
      healthCheck.dependencies.redis = { 
        status: 'ERROR', 
        error: error.message 
      };
    }
  }

  // Determine overall status
  const hasErrors = Object.values(healthCheck.dependencies)
    .some(dep => dep.status === 'ERROR');
  
  if (hasErrors) {
    healthCheck.status = 'ERROR';
    return res.status(503).json(healthCheck);
  }

  res.status(200).json(healthCheck);
});

/**
 * Liveness probe endpoint
 * Used by Kubernetes to determine if the container should be restarted
 */
router.get('/live', (req, res) => {
  res.status(200).json({
    status: 'ALIVE',
    timestamp: new Date().toISOString(),
    requestId: req.id
  });
});

/**
 * Readiness probe endpoint
 * Used by Kubernetes to determine if the container is ready to receive traffic
 */
router.get('/ready', async (req, res) => {
  // Check if all critical dependencies are available
  let isReady = true;
  const checks = {};

  // Add readiness checks here (database, cache, external services, etc.)
  try {
    // Example: Check if application is fully initialized
    checks.application = { status: 'READY' };
    
    // Example: Check database connectivity
    if (process.env.DATABASE_URL) {
      checks.database = { status: 'READY' };
    }
    
    // Example: Check cache connectivity
    if (process.env.REDIS_URL) {
      checks.cache = { status: 'READY' };
    }
  } catch (error) {
    isReady = false;
    checks.error = error.message;
  }

  const response = {
    status: isReady ? 'READY' : 'NOT_READY',
    timestamp: new Date().toISOString(),
    checks,
    requestId: req.id
  };

  res.status(isReady ? 200 : 503).json(response);
});

/**
 * Startup probe endpoint
 * Used by Kubernetes during container startup
 */
router.get('/startup', (req, res) => {
  // Check if application has completed initialization
  const startupTime = process.uptime();
  const isStarted = startupTime > 5; // Application considered started after 5 seconds

  const response = {
    status: isStarted ? 'STARTED' : 'STARTING',
    uptime: startupTime,
    timestamp: new Date().toISOString(),
    requestId: req.id
  };

  res.status(isStarted ? 200 : 503).json(response);
});

module.exports = router;
