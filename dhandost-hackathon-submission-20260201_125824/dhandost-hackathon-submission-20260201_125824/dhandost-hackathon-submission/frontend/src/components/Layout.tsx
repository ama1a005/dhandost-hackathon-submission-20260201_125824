import { Outlet, NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  ArrowRightLeft,
  PiggyBank,
  Lightbulb,
  TrendingUp,
  Users,
  MessageCircle,
  Settings,
  Bell,
  Search,
  Menu,
  X,
  LogOut
} from 'lucide-react';
import { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import styles from './Layout.module.css';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Chat with DhanDost', href: '/chat', icon: MessageCircle },
  { name: 'Transactions', href: '/transactions', icon: ArrowRightLeft },
  { name: 'Budgets', href: '/budgets', icon: PiggyBank },
  { name: 'Insights', href: '/insights', icon: Lightbulb },
  { name: 'Forecast', href: '/forecast', icon: TrendingUp },
  { name: 'Split Pay', href: '/splits', icon: Users },
];

export function Layout() {
  const location = useLocation();
  const { user, signOut, getAuthHeader } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  // Fetch notifications
  useEffect(() => {
    const fetchNotifications = async () => {
      try {
        const headers = await getAuthHeader();
        const response = await fetch(`${import.meta.env.VITE_API_URL}/notifications`, {
          headers,
        });
        if (response.ok) {
          const data = await response.json();
          if (data.success) {
            setNotifications(data.data.notifications || []);
            setUnreadCount(data.data.unread_count || 0);
          }
        }
      } catch (error) {
        console.error('Error fetching notifications:', error);
      }
    };

    if (user) {
      fetchNotifications();
      // Refresh notifications every 5 minutes
      const interval = setInterval(fetchNotifications, 5 * 60 * 1000);
      return () => clearInterval(interval);
    }
  }, [user, getAuthHeader]);

  const currentPage = navigation.find(item => item.href === location.pathname)?.name || 'Dashboard';

  // Get user initials
  const userInitials = user?.name
    ? user.name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
    : user?.email?.[0]?.toUpperCase() || 'U';

  // Format timestamp to relative time
  const formatTimeAgo = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} minute${diffMins > 1 ? 's' : ''} ago`;
    if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
    if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
    return date.toLocaleDateString();
  };

  // Get icon for notification type
  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'warning':
      case 'alert':
        return '⚠️';
      case 'success':
        return '✓';
      case 'info':
      default:
        return 'ℹ️';
    }
  };

  return (
    <div className={styles.layout}>
      {/* Sidebar */}
      <aside className={`${styles.sidebar} ${mobileMenuOpen ? styles.sidebarOpen : ''}`}>
        <div className={styles.sidebarHeader}>
          <div className={styles.logo}>
            <div className={styles.logoIcon}>
              <img src="/logo.png" alt="DhanDost" />
            </div>
            <span className={styles.logoText}>DhanDost</span>
          </div>
          <button
            className={styles.mobileClose}
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <nav className={styles.nav}>
          <ul className={styles.navList}>
            {navigation.map((item, index) => (
              <li key={item.name} style={{ '--index': index } as React.CSSProperties}>
                <NavLink
                  to={item.href}
                  className={({ isActive }) =>
                    `${styles.navLink} ${isActive ? styles.navLinkActive : ''}`
                  }
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <item.icon className={styles.navIcon} size={20} />
                  <span>{item.name}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className={styles.sidebarFooter}>
          <NavLink
            to="/settings"
            className={({ isActive }) =>
              `${styles.settingsButton} ${isActive ? styles.navLinkActive : ''}`
            }
          >
            <Settings size={20} />
            <span>Settings</span>
          </NavLink>
        </div>
      </aside>

      {/* Mobile Overlay */}
      {mobileMenuOpen && (
        <div
          className={styles.overlay}
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Main Content */}
      <main className={styles.main}>
        <header className={styles.header}>
          <div className={styles.headerLeft}>
            <button
              className={styles.menuButton}
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={20} />
            </button>
            <div className={styles.pageInfo}>
              <h1 className={styles.pageTitle}>{currentPage}</h1>
              <p className={styles.pageDate}>
                {new Date().toLocaleDateString('en-US', {
                  weekday: 'long',
                  year: 'numeric',
                  month: 'long',
                  day: 'numeric'
                })}
              </p>
            </div>
          </div>

          <div className={styles.headerRight}>
            <div className={styles.searchWrapper}>
              <Search size={18} className={styles.searchIcon} />
              <input
                type="text"
                placeholder="Search transactions..."
                className={styles.searchInput}
              />
            </div>
            <div className={styles.notificationWrapper}>
              <button 
                className={styles.iconButton} 
                aria-label="Notifications"
                onClick={() => setShowNotifications(!showNotifications)}
              >
                <Bell size={20} />
                {unreadCount > 0 && (
                  <span className={styles.notificationBadge}>{unreadCount}</span>
                )}
              </button>
              {showNotifications && (
                <div className={styles.notificationDropdown}>
                  <div className={styles.notificationHeader}>
                    <h4>Notifications</h4>
                    {notifications.length > 0 && (
                      <button className={styles.markAllRead}>Mark all read</button>
                    )}
                  </div>
                  <div className={styles.notificationList}>
                    {notifications.length === 0 ? (
                      <div className={styles.emptyNotifications}>
                        <Bell size={32} style={{ opacity: 0.3 }} />
                        <p>No notifications</p>
                      </div>
                    ) : (
                      notifications.map((notification) => (
                        <div key={notification.id} className={styles.notificationItem}>
                          <div className={styles.notificationIcon} data-type={notification.type}>
                            {getNotificationIcon(notification.type)}
                          </div>
                          <div className={styles.notificationContent}>
                            <p className={styles.notificationTitle}>{notification.title}</p>
                            <p className={styles.notificationMessage}>{notification.message}</p>
                            <span className={styles.notificationTime}>
                              {formatTimeAgo(notification.timestamp)}
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                  <div className={styles.notificationFooter}>
                    <a href="/insights">View all insights</a>
                  </div>
                </div>
              )}
            </div>
            <div className={styles.userMenuWrapper}>
              <button
                className={styles.avatar}
                onClick={() => setShowUserMenu(!showUserMenu)}
                aria-label="User menu"
              >
                <span>{userInitials}</span>
              </button>
              {showUserMenu && (
                <div className={styles.userMenu}>
                  <div className={styles.userInfo}>
                    <span className={styles.userName}>{user?.name || 'User'}</span>
                    <span className={styles.userEmail}>{user?.email}</span>
                  </div>
                  <div className={styles.menuDivider} />
                  <button className={styles.menuItem} onClick={signOut}>
                    <LogOut size={16} />
                    <span>Sign out</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <div className={styles.content}>
          <Outlet />
        </div>
      </main>
    </div>
  );
}
