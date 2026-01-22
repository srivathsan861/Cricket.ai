import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import './Header.css';

const Header: React.FC = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getDashboardLink = () => {
    if (!user) return '/';
    switch (user.role) {
      case 'player': return '/player/dashboard';
      case 'manager': return '/manager/dashboard';
      case 'admin': return '/admin/models';
      default: return '/';
    }
  };

  const getRoleName = (role: string) => {
    return role.charAt(0).toUpperCase() + role.slice(1);
  };

  return (
    <header className="header">
      <div className="header-container">
        <div className="header-left">
          <Link to="/" className="logo">
            <span className="logo-icon">🏏</span>
            <span className="logo-text">Cricket.ai</span>
          </Link>
        </div>

        <div className="header-right">
          {isAuthenticated ? (
            <>
              <nav className="desktop-nav">
                <Link to={getDashboardLink()} className="nav-link">
                  Dashboard
                </Link>
                {user?.role === 'player' && (
                  <Link to="/player/analysis" className="nav-link">
                    Analysis
                  </Link>
                )}
                {user?.role === 'manager' && (
                  <>
                    <Link to="/manager/team-selection" className="nav-link">
                      Team Selection
                    </Link>
                    <Link to="/manager/transfers" className="nav-link">
                      Transfers
                    </Link>
                  </>
                )}
                {user?.role === 'admin' && (
                  <Link to="/admin/models" className="nav-link">
                    Models
                  </Link>
                )}
              </nav>

              <div className="user-actions">
                <div className="user-info">
                  <span className="user-name">{user?.name}</span>
                  <span className="user-role">{getRoleName(user?.role || '')}</span>
                </div>
                
                <div className="theme-toggle">
                  <button onClick={toggleTheme} className="theme-button">
                    {theme === 'light' ? '🌙' : '☀️'}
                  </button>
                </div>

                <button onClick={handleLogout} className="logout-button">
                  Logout
                </button>

                <button 
                  className="menu-toggle"
                  onClick={() => setIsMenuOpen(!isMenuOpen)}
                >
                  {isMenuOpen ? '✕' : '☰'}
                </button>
              </div>
            </>
          ) : (
            <div className="auth-links">
              <Link to="/login" className="login-button">
                Login
              </Link>
              <Link to="/register" className="register-button">
                Register
              </Link>
            </div>
          )}
        </div>

        {/* Mobile Menu */}
        {isAuthenticated && isMenuOpen && (
          <div className="mobile-menu">
            <nav className="mobile-nav">
              <Link 
                to={getDashboardLink()} 
                className="mobile-nav-link"
                onClick={() => setIsMenuOpen(false)}
              >
                Dashboard
              </Link>
              {user?.role === 'player' && (
                <Link 
                  to="/player/analysis" 
                  className="mobile-nav-link"
                  onClick={() => setIsMenuOpen(false)}
                >
                  Analysis
                </Link>
              )}
              {user?.role === 'manager' && (
                <>
                  <Link 
                    to="/manager/team-selection" 
                    className="mobile-nav-link"
                    onClick={() => setIsMenuOpen(false)}
                  >
                    Team Selection
                  </Link>
                  <Link 
                    to="/manager/transfers" 
                    className="mobile-nav-link"
                    onClick={() => setIsMenuOpen(false)}
                  >
                    Transfers
                  </Link>
                </>
              )}
              {user?.role === 'admin' && (
                <Link 
                  to="/admin/models" 
                  className="mobile-nav-link"
                  onClick={() => setIsMenuOpen(false)}
                >
                  Models
                </Link>
              )}
              <button 
                onClick={() => {
                  setIsMenuOpen(false);
                  handleLogout();
                }}
                className="mobile-logout-button"
              >
                Logout
              </button>
            </nav>
          </div>
        )}
      </div>
    </header>
  );
};

export default Header;