// QUICK MESSAGING MODULE
let quickMessage = {
    // Variables
    socket: null,
    currentUser: null,
    selectedUsers: new Set(),
    typingTimeout: null,
    
    // DOM Elements
    elements: {},
    
    // Templates
    templates: {},
    
    // Initialize
    init: function(userId) {
        this.currentUser = parseInt(userId);
        this.initElements();
        this.initTemplates();
        this.initSocket();
        this.initEventListeners();
        this.preloadUsers();
    },
    
    // Initialize DOM elements
    initElements: function() {
        this.elements = {
            // Modal
            modal: document.getElementById('quickMessageModal'),
            modalInstance: null,
            
            // Search elements
            searchInput: document.getElementById('quickUserSearchInput'),
            searchResults: document.getElementById('quickUserSearchResults'),
            searchLoading: document.getElementById('quickUserSearchLoading'),
            searchNoResults: document.getElementById('quickUserSearchNoResults'),
            
            // Selected users
            selectedUsersContainer: document.getElementById('quickSelectedUsers'),
            selectAllBtn: document.getElementById('quickSelectAllBtn'),
            
            // Message input
            messageInput: document.getElementById('quickMessageInput'),
            charCount: document.getElementById('quickCharCount'),
            sendBtn: document.getElementById('quickSendMessageBtn'),
            
            // Buttons
            closeBtn: document.querySelector('#quickMessageModal .btn-close'),
            modalDismissBtns: document.querySelectorAll('[data-bs-dismiss="modal"]')
        };
        
        // Initialize Bootstrap modal
        if (this.elements.modal) {
            this.elements.modalInstance = new bootstrap.Modal(this.elements.modal);
        }
    },
    
    // Initialize templates (reuse existing ones or create new)
    initTemplates: function() {
        // Check if templates exist, otherwise create them
        const userResultTemplate = document.getElementById('userResultTemplate');
        if (userResultTemplate) {
            this.templates.userResult = userResultTemplate;
        } else {
            // Create fallback template
            this.templates.userResult = document.createElement('template');
            this.templates.userResult.innerHTML = `
                <a href="#" class="list-group-item list-group-item-action user-result-item">
                    <div class="d-flex align-items-center">
                        <img src="/assets/images/image.png" 
                             class="rounded-circle me-3" 
                             width="40" height="40"
                             onerror="this.src='/assets/images/image.png'">
                        <div class="flex-grow-1">
                            <h6 class="mb-0 user-result-name">User Name</h6>
                            <small class="text-muted user-result-email">user@example.com</small>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input user-checkbox" type="checkbox">
                        </div>
                    </div>
                </a>
            `;
        }
        
        // Selected user badge template
        this.templates.selectedUser = document.createElement('template');
        this.templates.selectedUser.innerHTML = `
            <div class="selected-user-badge d-flex align-items-center bg-light rounded-pill px-3 py-1">
                <img src="/assets/images/image.png" 
                     class="rounded-circle me-2" 
                     width="20" height="20"
                     onerror="this.src='/assets/images/image.png'">
                <span class="me-2 user-name">User Name</span>
                <button type="button" class="btn-close btn-close-sm" data-user-id=""></button>
            </div>
        `;
    },
    
    // Initialize Socket.IO (reuse existing socket if available)
    initSocket: function() {
        // Try to reuse existing socket from messaging.js
        if (window.socket && typeof window.socket === 'object') {
            this.socket = window.socket;
            console.log('QuickMessage: Reusing existing socket connection');
        } else {
            // Create new socket if needed
            this.socket = io({
                reconnection: true,
                reconnectionAttempts: 3,
                reconnectionDelay: 1000,
                transports: ['websocket', 'polling']
            });
            
            this.socket.on('connect', () => {
                console.log('QuickMessage: Socket connected');
            });
            
            this.socket.on('error', (error) => {
                console.error('QuickMessage socket error:', error);
            });
        }
    },
    
    // Initialize event listeners
    initEventListeners: function() {
        // Search input
        if (this.elements.searchInput) {
            let searchTimeout;
            this.elements.searchInput.addEventListener('input', (e) => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.searchUsers(e.target.value);
                }, 300);
            });
        }
        
        // Message input
        if (this.elements.messageInput) {
            // Character count
            this.elements.messageInput.addEventListener('input', (e) => {
                this.updateCharCount(e.target.value.length);
                this.autoResizeTextarea(e.target);
                this.updateSendButtonState();
            });
            
            // Send on Enter (without Shift)
            this.elements.messageInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendMessage();
                }
    
            });
        }
        
        // Send button
        if (this.elements.sendBtn) {
            this.elements.sendBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.sendMessage();
            });
        }
        
        // Select All button
        if (this.elements.selectAllBtn) {
            this.elements.selectAllBtn.addEventListener('click', () => {
                this.toggleSelectAll();
            });
        }
        
        // Modal close events
        if (this.elements.closeBtn) {
            this.elements.closeBtn.addEventListener('click', () => {
                this.resetModal();
            });
        }
        
        // Close modal on outside click
        if (this.elements.modal) {
            this.elements.modal.addEventListener('hidden.bs.modal', () => {
                this.resetModal();
            });
        }
    },
    
    // Preload users (optional - could load recent conversations)
    preloadUsers: function() {
        // Load recent conversations or top contacts
        this.searchUsers('');
    },
    
    // Search users
    searchUsers: async function(query) {
        try {
            this.showLoading(true);
            
            // Build URL with query
            let url = '/messages/api/users/all';
            if (query && query.trim().length >= 2) {
                url += `?q=${encodeURIComponent(query.trim())}`;
            } else {
                // If no query, get recent contacts
                url += '?recent=true';
            }
            
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`Search failed: ${response.status}`);
            }
            
            const users = await response.json();
            this.displaySearchResults(users);
            
        } catch (error) {
            console.error('Error searching users:', error);
            this.showError('Failed to search users');
            this.showLoading(false);
        }
    },
    
    // Display search results
    displaySearchResults: function(users) {
        this.showLoading(false);
        
        if (!users || users.length === 0) {
            this.showNoResults(true);
            this.elements.searchResults.innerHTML = '';
            return;
        }
        
        this.showNoResults(false);
        this.elements.searchResults.innerHTML = '';
        
        users.forEach(user => {
            this.createUserResultItem(user);
        });
        
        // Show/hide select all button
        this.elements.selectAllBtn.style.display = users.length > 1 ? 'block' : 'none';
    },
    
    // Create user result item
    createUserResultItem: function(user) {
        const template = this.templates.userResult.content.cloneNode(true);
        const item = template.querySelector('.user-result-item');
        
        // Set user data
        item.dataset.userId = user.id;
        item.dataset.userName = user.name;
        item.dataset.userEmail = user.email || '';
        item.dataset.profilePic = user.profile_pic || '/assets/images/image.png';
        
        // Set avatar
        const img = item.querySelector('img');
        img.src = user.profile_pic || '/assets/images/image.png';
        img.alt = user.name;
        
        // Set name
        item.querySelector('.user-result-name').textContent = user.name;
        
        // Set email
        const emailElement = item.querySelector('.user-result-email');
        if (user.email) {
            emailElement.textContent = user.email;
        } else {
            emailElement.style.display = 'none';
        }
        
        // Check if user is already selected
        const checkbox = item.querySelector('.user-checkbox');
        if (this.selectedUsers.has(parseInt(user.id))) {
            checkbox.checked = true;
        }
        
        // Add click handlers
        checkbox.addEventListener('change', (e) => {
            e.stopPropagation();
            this.toggleUserSelection(user);
        });
        
        item.addEventListener('click', (e) => {
            if (e.target !== checkbox && !checkbox.contains(e.target)) {
                checkbox.checked = !checkbox.checked;
                this.toggleUserSelection(user);
            }
        });
        
        this.elements.searchResults.appendChild(item);
    },
    
    // Toggle user selection
    toggleUserSelection: function(user) {
        const userId = parseInt(user.id);
        
        if (this.selectedUsers.has(userId)) {
            this.selectedUsers.delete(userId);
            this.removeSelectedUserBadge(userId);
        } else {
            this.selectedUsers.add(userId);
            this.addSelectedUserBadge(user);
        }
        
        this.updateSendButtonState();
    },
    
    // Add selected user badge
    addSelectedUserBadge: function(user) {
        const template = this.templates.selectedUser.content.cloneNode(true);
        const badge = template.querySelector('.selected-user-badge');
        
        // Set user data
        badge.dataset.userId = user.id;
        
        // Set avatar
        const img = badge.querySelector('img');
        img.src = user.profile_pic || '/assets/images/image.png';
        img.alt = user.name;
        
        // Set name
        badge.querySelector('.user-name').textContent = user.name;
        
        // Set close button
        const closeBtn = badge.querySelector('.btn-close');
        closeBtn.dataset.userId = user.id;
        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.removeUserSelection(parseInt(user.id));
        });
        
        this.elements.selectedUsersContainer.appendChild(badge);
    },
    
    // Remove selected user badge
    removeSelectedUserBadge: function(userId) {
        const badge = this.elements.selectedUsersContainer.querySelector(
            `.selected-user-badge[data-user-id="${userId}"]`
        );
        if (badge) {
            badge.remove();
        }
        
        // Also uncheck in search results
        const checkbox = this.elements.searchResults.querySelector(
            `.user-result-item[data-user-id="${userId}"] .user-checkbox`
        );
        if (checkbox) {
            checkbox.checked = false;
        }
    },
    
    // Remove user selection
    removeUserSelection: function(userId) {
        this.selectedUsers.delete(userId);
        this.removeSelectedUserBadge(userId);
        this.updateSendButtonState();
    },
    
    // Toggle select all
    toggleSelectAll: function() {
        const checkboxes = this.elements.searchResults.querySelectorAll('.user-checkbox');
        const userItems = this.elements.searchResults.querySelectorAll('.user-result-item');
        
        // Determine if we should select all or deselect all
        const allSelected = Array.from(checkboxes).every(cb => cb.checked);
        
        checkboxes.forEach((checkbox, index) => {
            const shouldSelect = !allSelected;
            checkbox.checked = shouldSelect;
            
            if (shouldSelect && !allSelected) {
                const userId = parseInt(userItems[index].dataset.userId);
                const userName = userItems[index].dataset.userName;
                const profilePic = userItems[index].dataset.profilePic;
                
                if (!this.selectedUsers.has(userId)) {
                    this.selectedUsers.add(userId);
                    this.addSelectedUserBadge({
                        id: userId,
                        name: userName,
                        profile_pic: profilePic
                    });
                }
            } else if (!shouldSelect && allSelected) {
                const userId = parseInt(userItems[index].dataset.userId);
                this.removeUserSelection(userId);
            }
        });
        
        this.updateSendButtonState();
    },
    
    // Send message
    sendMessage: async function() {
        const message = this.elements.messageInput.value.trim();
        
        // Validation
        if (this.selectedUsers.size === 0) {
            this.showError('Please select at least one recipient');
            return;
        }
        
        if (!message) {
            this.showError('Please enter a message');
            this.elements.messageInput.focus();
            return;
        }
        
        if (message.length > 1000) {
            this.showError('Message too long (max 1000 characters)');
            return;
        }
        
        // Disable send button during sending
        this.elements.sendBtn.disabled = true;
        this.elements.sendBtn.innerHTML = '<i class="bi bi-hourglass me-1"></i> Sending...';
        
        try {
            // Send to each selected user
            const sendPromises = Array.from(this.selectedUsers).map(async (userId) => {
                if (this.socket && this.socket.connected) {
                    // Send via socket
                    return new Promise((resolve, reject) => {
                        this.socket.emit('send_message', {
                            receiver_id: userId,
                            message: message
                        }, (response) => {
                            if (response && response.error) {
                                reject(new Error(response.error));
                            } else {
                                resolve(response);
                            }
                        });
                    });
                } else {
                    // Fallback to HTTP if socket not available
                    const response = await fetch('/messages/api/send', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            receiver_id: userId,
                            message: message
                        })
                    });
                    
                    if (!response.ok) {
                        throw new Error(`Failed to send to user ${userId}`);
                    }
                    
                    return response.json();
                }
            });
            
            // Wait for all messages to be sent
            await Promise.all(sendPromises);
            
            /*// Success
            this.showSuccess('Message sent successfully!');
            this.resetMessageInput();
            */

            //clear input after sent
            this.resetMessageInput();

            // Close modal after delay
            setTimeout(() => {
                if (this.elements.modalInstance) {
                    this.elements.modalInstance.hide();
                }
            }, 500);
            
        } catch (error) {
            console.error('Error sending message:', error);
            this.showError('Failed to send message to some recipients');
        } finally {
            // Re-enable send button
            this.elements.sendBtn.disabled = false;
            this.elements.sendBtn.innerHTML = '<i class="bi bi-send me-1"></i> Send Message';
        }
    },
    
    // Update character count
    updateCharCount: function(count) {
        if (this.elements.charCount) {
            this.elements.charCount.textContent = count;
            
            // Change color if approaching limit
            if (count > 900) {
                this.elements.charCount.style.color = '#dc3545';
            } else if (count > 750) {
                this.elements.charCount.style.color = '#ffc107';
            } else {
                this.elements.charCount.style.color = '';
            }
        }
    },
    
    // Auto-resize textarea
    autoResizeTextarea: function(textarea) {
        textarea.style.height = 'auto';
        const newHeight = Math.min(textarea.scrollHeight, 150); // Max 150px
        textarea.style.height = newHeight + 'px';
    },
    
    // Update send button state
    updateSendButtonState: function() {
        const hasRecipients = this.selectedUsers.size > 0;
        const hasMessage = this.elements.messageInput.value.trim().length > 0;
        
        this.elements.sendBtn.disabled = !(hasRecipients && hasMessage);
    },
    
    // Reset message input
    resetMessageInput: function() {
        this.elements.messageInput.value = '';
        this.updateCharCount(0);
        this.autoResizeTextarea(this.elements.messageInput);
        this.updateSendButtonState();
    },
    
    // Reset entire modal
    resetModal: function() {
        // Clear selected users
        this.selectedUsers.clear();
        this.elements.selectedUsersContainer.innerHTML = '';
        
        // Reset search
        if (this.elements.searchInput) {
            this.elements.searchInput.value = '';
        }
        
        // Reset message input
        this.resetMessageInput();
        
        // Clear search results
        this.elements.searchResults.innerHTML = `
            <div class="text-center text-muted p-4">
                <i class="bi bi-people fa-2x mb-3"></i>
                <p>Search for users to message</p>
            </div>
        `;
        
        // Hide loading and no results
        this.showLoading(false);
        this.showNoResults(false);
    },
    
    // Show loading state
    showLoading: function(show) {
        if (show) {
            this.elements.searchLoading.classList.remove('d-none');
            this.elements.searchResults.classList.add('d-none');
        } else {
            this.elements.searchLoading.classList.add('d-none');
            this.elements.searchResults.classList.remove('d-none');
        }
    },
    
    // Show no results
    showNoResults: function(show) {
        if (show) {
            this.elements.searchNoResults.classList.remove('d-none');
        } else {
            this.elements.searchNoResults.classList.add('d-none');
        }
    },
    
    // Show error message
    showError: function(message) {
        this.showToast(message, 'danger');
    },
    
    // Show success message
    showSuccess: function(message) {
        this.showToast(message, 'success');
    },
    
    // Show toast notification (reuse existing function if available)
    showToast: function(message, type = 'info') {
        if (typeof window.showToast === 'function') {
            window.showToast(message, type);
        } else {
            // Fallback toast
            alert(message);
        }
    },
    
    // Open modal with preselected user (for messaging from feed)
    openWithUser: function(userId, userName, profilePic = null) {
        // Reset modal first
        this.resetModal();
        
        // Pre-select the user
        const user = {
            id: parseInt(userId),
            name: userName || `User ${userId}`,
            profile_pic: profilePic || '/assets/images/image.png'
        };
        
        this.selectedUsers.add(user.id);
        this.addSelectedUserBadge(user);
        
        // Update search results to show user as selected
        this.searchUsers(userName || '');
        
        // Focus message input
        setTimeout(() => {
            if (this.elements.messageInput) {
                this.elements.messageInput.focus();
            }
        }, 500);
        
        // Show modal
        if (this.elements.modalInstance) {
            this.elements.modalInstance.show();
        }
    },
    
    // Open modal (public method)
    open: function() {
        // Reset modal
        this.resetModal();
        
        // Preload users
        this.preloadUsers();
        
        // Show modal
        if (this.elements.modalInstance) {
            this.elements.modalInstance.show();
        }
        
        // Focus search input
        setTimeout(() => {
            if (this.elements.searchInput) {
                this.elements.searchInput.focus();
            }
        }, 500);
    },
    
    // Close modal (public method)
    close: function() {
        if (this.elements.modalInstance) {
            this.elements.modalInstance.hide();
        }
    }
};

// Global function to open quick message modal from feed
function openQuickMessage(userId = null, userName = null, profilePic = null) {
    if (!quickMessage.currentUser) {
        console.error('QuickMessage not initialized. Call quickMessage.init(userId) first.');
        return;
    }
    
    if (userId) {
        quickMessage.openWithUser(userId, userName, profilePic);
    } else {
        quickMessage.open();
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Get current user ID from global variable or data attribute
    const currentUserId = window.currentUserId || 
                        document.body.dataset.userId ||
                        (document.getElementById('currentUserId') && 
                         document.getElementById('currentUserId').value);
    
    if (currentUserId) {
        quickMessage.init(currentUserId);
        console.log('QuickMessage initialized for user:', currentUserId);
    }
});

// Export for global access
window.quickMessage = quickMessage;
window.openQuickMessage = openQuickMessage;