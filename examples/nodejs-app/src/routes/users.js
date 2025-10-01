const express = require('express');
const jwt = require('jsonwebtoken');
const { body, validationResult } = require('express-validator');
const router = express.Router();

// =============================================================================
// Authentication Middleware
// =============================================================================

const authenticateToken = (req, res, next) => {
  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1];

  if (!token) {
    return res.status(401).json({
      error: 'Unauthorized',
      message: 'Access token required',
      requestId: req.id
    });
  }

  jwt.verify(token, process.env.JWT_SECRET || 'your-secret-key', (err, user) => {
    if (err) {
      return res.status(403).json({
        error: 'Forbidden',
        message: 'Invalid or expired token',
        requestId: req.id
      });
    }
    req.user = user;
    next();
  });
};

// =============================================================================
// User Management Routes
// =============================================================================

/**
 * Get current user profile
 */
router.get('/profile', authenticateToken, async (req, res) => {
  try {
    // In a real application, fetch user data from database
    const user = {
      id: req.user.userId,
      email: req.user.email,
      name: 'Demo User',
      role: req.user.role,
      createdAt: '2024-01-01T00:00:00.000Z',
      lastLogin: new Date().toISOString()
    };

    res.json({
      user,
      requestId: req.id
    });

  } catch (error) {
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to fetch user profile',
      requestId: req.id
    });
  }
});

/**
 * Update user profile
 */
router.put('/profile', 
  authenticateToken,
  [
    body('name').optional().trim().isLength({ min: 2, max: 50 }),
    body('email').optional().isEmail().normalizeEmail()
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

      const { name, email } = req.body;

      // In a real application, update user in database
      const updatedUser = {
        id: req.user.userId,
        email: email || req.user.email,
        name: name || 'Demo User',
        role: req.user.role,
        updatedAt: new Date().toISOString()
      };

      res.json({
        message: 'Profile updated successfully',
        user: updatedUser,
        requestId: req.id
      });

    } catch (error) {
      res.status(500).json({
        error: 'Internal Server Error',
        message: 'Failed to update profile',
        requestId: req.id
      });
    }
  }
);

/**
 * Get list of users (admin only)
 */
router.get('/', authenticateToken, async (req, res) => {
  try {
    // Check if user has admin role
    if (req.user.role !== 'admin') {
      return res.status(403).json({
        error: 'Forbidden',
        message: 'Admin access required',
        requestId: req.id
      });
    }

    // Pagination parameters
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 10;
    const offset = (page - 1) * limit;

    // In a real application, fetch users from database with pagination
    const users = [
      {
        id: '1',
        email: 'user1@example.com',
        name: 'User One',
        role: 'user',
        createdAt: '2024-01-01T00:00:00.000Z'
      },
      {
        id: '2',
        email: 'user2@example.com',
        name: 'User Two',
        role: 'user',
        createdAt: '2024-01-02T00:00:00.000Z'
      }
    ];

    const totalUsers = users.length;
    const paginatedUsers = users.slice(offset, offset + limit);

    res.json({
      users: paginatedUsers,
      pagination: {
        page,
        limit,
        total: totalUsers,
        pages: Math.ceil(totalUsers / limit)
      },
      requestId: req.id
    });

  } catch (error) {
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to fetch users',
      requestId: req.id
    });
  }
});

/**
 * Get specific user by ID (admin only)
 */
router.get('/:userId', authenticateToken, async (req, res) => {
  try {
    const { userId } = req.params;

    // Check if user is accessing their own profile or is admin
    if (req.user.userId !== userId && req.user.role !== 'admin') {
      return res.status(403).json({
        error: 'Forbidden',
        message: 'Access denied',
        requestId: req.id
      });
    }

    // In a real application, fetch user from database
    const user = {
      id: userId,
      email: 'user@example.com',
      name: 'Demo User',
      role: 'user',
      createdAt: '2024-01-01T00:00:00.000Z',
      lastLogin: '2024-01-15T10:30:00.000Z'
    };

    if (!user) {
      return res.status(404).json({
        error: 'Not Found',
        message: 'User not found',
        requestId: req.id
      });
    }

    res.json({
      user,
      requestId: req.id
    });

  } catch (error) {
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to fetch user',
      requestId: req.id
    });
  }
});

/**
 * Update user role (admin only)
 */
router.patch('/:userId/role',
  authenticateToken,
  [
    body('role').isIn(['user', 'admin', 'moderator'])
  ],
  async (req, res) => {
    try {
      // Check if user has admin role
      if (req.user.role !== 'admin') {
        return res.status(403).json({
          error: 'Forbidden',
          message: 'Admin access required',
          requestId: req.id
        });
      }

      const errors = validationResult(req);
      if (!errors.isEmpty()) {
        return res.status(400).json({
          error: 'Validation Error',
          details: errors.array(),
          requestId: req.id
        });
      }

      const { userId } = req.params;
      const { role } = req.body;

      // Prevent admin from changing their own role
      if (req.user.userId === userId) {
        return res.status(400).json({
          error: 'Bad Request',
          message: 'Cannot change your own role',
          requestId: req.id
        });
      }

      // In a real application, update user role in database
      const updatedUser = {
        id: userId,
        email: 'user@example.com',
        name: 'Demo User',
        role: role,
        updatedAt: new Date().toISOString()
      };

      res.json({
        message: 'User role updated successfully',
        user: updatedUser,
        requestId: req.id
      });

    } catch (error) {
      res.status(500).json({
        error: 'Internal Server Error',
        message: 'Failed to update user role',
        requestId: req.id
      });
    }
  }
);

/**
 * Delete user (admin only)
 */
router.delete('/:userId', authenticateToken, async (req, res) => {
  try {
    // Check if user has admin role
    if (req.user.role !== 'admin') {
      return res.status(403).json({
        error: 'Forbidden',
        message: 'Admin access required',
        requestId: req.id
      });
    }

    const { userId } = req.params;

    // Prevent admin from deleting their own account
    if (req.user.userId === userId) {
      return res.status(400).json({
        error: 'Bad Request',
        message: 'Cannot delete your own account',
        requestId: req.id
      });
    }

    // In a real application, delete user from database
    // Also handle cleanup of user-related data

    res.json({
      message: 'User deleted successfully',
      requestId: req.id
    });

  } catch (error) {
    res.status(500).json({
      error: 'Internal Server Error',
      message: 'Failed to delete user',
      requestId: req.id
    });
  }
});

module.exports = router;
