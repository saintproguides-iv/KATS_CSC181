// Add this to your base.html
document.addEventListener('DOMContentLoaded', function() {
    // Load notifications when page loads
    loadNotifications('all');
    
    // Setup tab switching
    document.querySelectorAll('.notification-tabs button').forEach(button => {
        button.addEventListener('click', function() {
            const filter = this.getAttribute('data-filter');
            loadNotifications(filter);
            
            // Update active tab styling
            document.querySelectorAll('.notification-tabs button').forEach(btn => {
                btn.classList.remove('active');
            });
            this.classList.add('active');
        });
    });
    
    // Auto-refresh notifications every 30 seconds
    setInterval(() => {
        if (document.getElementById('notificationList')) {
            loadNotifications('all');
        }
    }, 30000);
});

function loadNotifications(filter = 'all') {
    fetch(`/notifications/get-notifications?filter=${filter}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayNotifications(data.notifications);
                updateBadgeCount(data.unread_count);
            } else {
                console.error('Failed to load notifications:', data.error);
            }
        })
        .catch(error => console.error('Error loading notifications:', error));
}

function displayNotifications(notifications) {
    const container = document.getElementById('notificationList');
    if (!container) return;
    
    // Clear existing content except templates
    container.innerHTML = '';
    
    if (!notifications || notifications.length === 0) {
        container.innerHTML = `
            <div class="text-center text-muted py-4 empty-state">
                <i class="bi bi-bell-slash fs-1 mb-2"></i>
                <p>No notifications yet</p>
            </div>
        `;
        return;
    }
    
    notifications.forEach(notif => {
        const notificationItem = document.createElement('div');
        notificationItem.className = `notification-item ${notif.read ? 'read' : 'unread'} d-flex align-items-start p-2 rounded custom-notification-margin`;
        notificationItem.style.cursor = 'pointer';
        notificationItem.dataset.id = notif.id;
        
        // Handle click to mark as read and potentially redirect
        notificationItem.addEventListener('click', function() {
            if (!notif.read) {
                markNotificationAsRead(notif.id);
            }
            // Optional: Redirect to relevant page based on notification type
            handleNotificationClick(notif);
        });
        
        // Determine avatar URL - handle both relative paths and full URLs
        let avatarUrl = notif.avatar_url;
        if (!avatarUrl && notif.sender_avatar) {
            if (notif.sender_avatar.startsWith('http')) {
                avatarUrl = notif.sender_avatar;
            } else {
                avatarUrl = `/static/images/${notif.sender_avatar}`;
            }
        }
        avatarUrl = avatarUrl || '/static/images/default-avatar.png';
        
        // Format timestamp
        const timestamp = notif.timestamp ? new Date(notif.timestamp) : new Date();
        const timeAgo = getTimeAgo(timestamp);
        
        notificationItem.innerHTML = `
            <img src="${avatarUrl}" 
                 onerror="this.src='/static/images/default-avatar.png'"
                 class="notif-avatar me-1 mt-1" 
                 alt="${notif.sender_name}"
                 style="width: 40px; height: 40px; border-radius: 50%; object-fit: cover;">
            <div class="flex-grow-1">
                <div class="fw-bold mb-1">${notif.sender_name}</div>
                <small class="text-muted">${notif.message}</small>
                <div class="text-muted" style="font-size: 0.7rem;">${timeAgo}</div>
            </div>
            ${!notif.read ? '<span class="badge bg-danger rounded-circle ms-2" style="width: 8px; height: 8px;"></span>' : ''}
        `;
        
        container.appendChild(notificationItem);
    });
}

function updateBadgeCount(count) {
    // Find or create badge element
    let badge = document.querySelector('.notification-badge');
    const bellIcon = document.querySelector('.bi-bell').parentElement;
    
    if (!badge && bellIcon) {
        // Create badge if it doesn't exist
        badge = document.createElement('span');
        badge.className = 'notification-badge position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger';
        badge.style.fontSize = '0.6rem';
        badge.style.display = 'none';
        bellIcon.style.position = 'relative';
        bellIcon.appendChild(badge);
    }
    
    if (badge) {
        if (count > 0) {
            badge.textContent = count > 9 ? '9+' : count;
            badge.style.display = 'block';
        } else {
            badge.style.display = 'none';
        }
    }
}

function markNotificationAsRead(notificationId) {
    fetch(`/notifications/mark-notification-read/${notificationId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(response => response.json())
      .then(data => {
          if (data.success) {
              // Update the UI immediately
              const item = document.querySelector(`.notification-item[data-id="${notificationId}"]`);
              if (item) {
                  item.classList.remove('unread');
                  item.classList.add('read');
                  const unreadDot = item.querySelector('.badge.bg-danger');
                  if (unreadDot) {
                      unreadDot.remove();
                  }
              }
              // Refresh badge count
              fetch('/notifications/notification-count')
                  .then(res => res.json())
                  .then(countData => {
                      if (countData.success) {
                          updateBadgeCount(countData.unread_count);
                      }
                  });
          }
      })
      .catch(error => console.error('Error marking notification as read:', error));
}


function handleNotificationClick(notification) {
    // Handle navigation based on notification type
    switch(notification.type) {
        case 'swap_request':
            // Redirect to swap requests page or specific post
            if (notification.post_id) {
                window.location.href = `/myswap/incoming-request`;
            }
            break;
        case 'swap_request_sent':
            window.location.href = `/myswap/sent-request`;
            break;

        case 'swap_accepted':
            // Redirect to active swaps
            window.location.href = `/myswap/active`;
            break;
        case 'swap_declined':
            window.location.href = `/myswap/sent-request`;
            break;

        case 'swap_cancelled':
            window.location.href = '/myswap/cancelled';
            break;

        case 'swap_completed':
            // Redirect to completed swaps
            window.location.href = `/myswap/completed`;
            break;
        case 'swap_pending_completion':
            window.location.href = `/myswap/active`;
            break;
        
        default:
            // Do nothing or refresh current page
            break;
    }
}

function getTimeAgo(date) {
    const seconds = Math.floor((new Date() - date) / 1000);
    
    let interval = seconds / 31536000;
    if (interval > 1) return Math.floor(interval) + " years ago";
    
    interval = seconds / 2592000;
    if (interval > 1) return Math.floor(interval) + " months ago";
    
    interval = seconds / 86400;
    if (interval > 1) return Math.floor(interval) + " days ago";
    
    interval = seconds / 3600;
    if (interval > 1) return Math.floor(interval) + " hours ago";
    
    interval = seconds / 60;
    if (interval > 1) return Math.floor(interval) + " minutes ago";
    
    return Math.floor(seconds) + " seconds ago";
}

// Make functions available globally (optional)
window.loadNotifications = loadNotifications;
