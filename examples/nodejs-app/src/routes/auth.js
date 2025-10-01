const express = require('express');
const jwt = require('jsonwebtoken');
const bcrypt = require('bcryptjs');
const { body, validationResult } = require('express-validator');
const router = express.Router();

// =============================================================================
// Authentication Routes
// =============================================================================

/**
 * User registration endpoint
 */
router.post('/register',
  [
    body('email').isEmail().normalizeEmail(),
    body('password').isLength({ min: 8 }).matches(/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]/),
    body('name').trim().isLength({ min: 2, max: 50 })
  ],
  async (req, res) => {
    try {
      // Validate input
      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res.status(400).json({
          error: 'Validation Error',
          details: errors.array(),
          requestId: req.id
        });
      }

      const { email, password, name } = req.body;

      // Check if user already exists (in real app, check database)
      // For demo purposes, we'll simulate this
      const userExists = false; // Replace with actual database check

      if (userExists) {
        return res.status(409).json({
          error: 'Conflict',
          message: 'User already exists',
          requestId: req.id
        });
      }

      // Hash password
      const saltRounds = 12;
      const hashedPassword = await bcrypt.hash(password, saltRounds);

      // Create user (in real app, save to database)
      const user = {
        id: Math.random().toString(36).substr(2, 9),
        email,
        name,
        password: hashedPassword,
        createdAt: new Date().toISOString(),
        role: 'user'
      };

      // Generate JWT token
      const token = jwt.sign(
        { userId: user.id, email: user.email, role: user.role },
        process.env.JWT_SECRET || 'your-secret-key',
        { expiresIn: '24h' }
      );

      res.status(201).json({
        message: 'User registered successfully',
        user: {
          id: user.id,
          email: user.email,
          name: user.name,
          role: user.role
        },
        token,
        requestId: req.id
      });

    } catch (error) {
      res.status(500).json({
        error: 'Internal Server Error',
        message: 'Registration failed',
        requestId: req.id
      });
    }
  }
);

/**
 * User login endpoint
 */
router.post('/login',
  [
    body('email').isEmail().normalizeEmail(),
    body('password').notEmpty()
  ],
  async (req, res) => {
    try {
      // Validate input
      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res.status(400).json({
          error: 'Validation Error',
          details: errors.array(),
          requestId: req.id
        });
      }

      const { email, password } = req.body;

      // Find user by email (in real app, query database)
      // For demo purposes, we'll simulate a user
      const user = {
        id: 'demo-user-id',
        email: email,
        name: 'Demo User',
        password: await bcrypt.hash('Demo123!', 12), // Demo password
        role: 'user'
      };

      // Check if user exists
      if (!user) {
        return res.status(401).json({
          error: 'Unauthorized',
          message: 'Invalid credentials',
          requestId: req.id
        });
      }

      // Verify password
      const isValidPassword = await bcrypt.compare(password, user.password);
      if (!isValidPassword) {
        return res.status(401).json({
          error: 'Unauthorized',
          message: 'Invalid credentials',
          requestId: req.id
        });
      }

      // Generate JWT token
      const token = jwt.sign(
        { userId: user.id, email: user.email, role: user.role },
        process.env.JWT_SECRET || 'your-secret-key',
        { expiresIn: '24h' }
      );

      res.json({
        message: 'Login successful',
        user: {
          id: user.id,
          email: user.email,
          name: user.name,
          role: user.role
        },
        token,
        requestId: req.id
      });

    } catch (error) {
      res.status(500).json({
        error: 'Internal Server Error',
        message: 'Login failed',
        requestId: req.id
      });
    }
  }
);

/**
 * Token refresh endpoint
 */
router.post('/refresh', async (req, res) => {
  try {
    const { token } = req.body;

    if (!token) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'Token is required',
        requestId: req.id
      });
    }

    // Verify existing token
    const decoded = jwt.verify(token, process.env.JWT_SECRET || 'your-secret-key');

    // Generate new token
    const newToken = jwt.sign(
      { userId: decoded.userId, email: decoded.email, role: decoded.role },
      process.env.JWT_SECRET || 'your-secret-key',
      { expiresIn: '24h' }
    );

    res.json({
      message: 'Token refreshed successfully',
      token: newToken,
      requestId: req.id
    });

  } catch (error) {
    if (error.name === 'JsonWebTokenError' || error.name === 'TokenExpiredError') {
      return res.status(401).json({
        error: 'Unauthorized',
        message: 'Invalid or expired token',
        requestId: req.id
      });
    }

    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Token refresh failed',
      requestId: req.id
    });
  }
});

/**
 * Logout endpoint
 */
router.post('/logout', (req, res) => {
  // In a real application, you might want to:
  // - Add token to a blacklist
  // - Clear HTTP-only cookies
  // - Invalidate refresh tokens

  res.json({
    message: 'Logout successful',
    requestId: req.id
  });
});

/**
 * Password reset request endpoint
 */
router.post('/forgot-password',
  [
    body('email').isEmail().normalizeEmail()
  ],
  async (req, res) => {
    try {
      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res.status(400).json({
          error: 'Validation Error',
          details: errors.array(),
          requestId: req.id
        });
      }

      const { email } = req.body;

      // In a real application:
      // - Check if user exists
      // - Generate reset token
      // - Send email with reset link
      // - Store reset token with expiration

      res.json({
        message: 'Password reset instructions sent to your email',
        requestId: req.id
      });

    } catch (error) {
      res.status(500).json({
        error: 'Internal Server Error',
        message: 'Password reset request failed',
        requestId: req.id
      });
    }
  }
);

module.exports = router;
