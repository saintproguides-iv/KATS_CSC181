// static/js/messaging.js

// ========== GLOBAL VARIABLES ==========
let socket = null;
let currentUser = null;  // Will be set via init function
let activeConversation = null;
let currentTypingTimeout = null;
let typingUsers = new Set();
let conversations = [];

// ========== DOM ELEMENTS ==========
let elements = {};

// ========== TEMPLATES ==========
let templates = {};

// ========== INITIALIZATION ==========
function initMessaging(userId) {
    currentUser = userId;
    initDomElements();
    initTemplates();
    initMessagingApp();
}

function initDomElements() {
    elements = {
        // Containers
        noConversationSelected: document.getElementById('noConversationSelected'),
        activeConversation: document.getElementById('activeConversation'),
        conversationsList: document.getElementById('conversationsList'),
        messagesContainer: document.getElementById('messagesContainer'),
        
        // Buttons
        newMessageBtn: document.getElementById('newMessageBtn'),
        sendMessageBtn: document.getElementById('sendMessageBtn'),
        startNewConversationBtn: document.getElementById('startNewConversationBtn'),
        backToConversations: document.getElementById('backToConversations'),
        
        // Inputs
        messageInput: document.getElementById('messageInput'),
        conversationSearch: document.getElementById('conversationSearch'),
        
        // Modals
        userSearchModal: new bootstrap.Modal(document.getElementById('userSearchModal')),
        userSearchInput: document.getElementById('userSearchInput'),
        userSearchResults: document.getElementById('userSearchResults'),
        userSearchLoading: document.getElementById('userSearchLoading'),
        userSearchNoResults: document.getElementById('userSearchNoResults'),
        
        // Chat header
        activeChatUserName: document.getElementById('activeChatUserName'),
        activeChatStatus: document.getElementById('activeChatStatus')
    };
}

function initTemplates() {
    templates = {
        conversation: document.getElementById('conversationTemplate'),
        message: document.getElementById('messageTemplate'),
        userResult: document.getElementById('userResultTemplate'),
        loadingSpinner: document.getElementById('loadingSpinner')
    };
}

function initMessagingApp() {
    initSocketIO();
    initEventListeners();
    
    // Auto-adjust textarea height
    elements.messageInput.addEventListener('focus', resetTextareaHeight);
    
    // Initialize textarea height
    resetTextareaHeight();
    
    // Fetch conversations on page load
    fetchConversations();
}

// ========== FLASK-SOCKET.IO FUNCTIONS ==========
function initSocketIO() {
    // Connect to Flask-SocketIO server
    socket = io();
    
    socket.on('connect', function() {
        console.log('Flask-Socket.IO connected');
        fetchConversations();
    });
    
    socket.on('connected', function(data) {
        console.log('Socket authenticated:', data);
        // Update current user ID from server if needed
        if (data.user_id) {
            currentUser = data.user_id;
        }
    });
    
    // Handle new message
    socket.on('new_message', function(message) {
        console.log('New message received:', message);
        handleNewMessage(message);
    });
    
    // Handle message notification (for when not in conversation)
    socket.on('new_message_notification', function(message) {
        console.log('New message notification:', message);
        if (!activeConversation || message.sender_id !== activeConversation.userId) {
            showNotification(message);
        }
    });
    
    socket.on('user_typing', function(data) {
        handleUserTyping(data);
    });
    
    socket.on('user_stopped_typing', function(data) {
        handleUserStoppedTyping(data);
    });
    
    socket.on('joined_conversation', function(data) {
        console.log('Joined conversation room:', data);
    });
    
    socket.on('error', function(data) {
        console.error('Socket error:', data);
        showToast('Error: ' + data.message, 'danger');
    });
    
    // Handle disconnect
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        showToast('Disconnected from server. Reconnecting...', 'warning');
    });
    
    socket.on('reconnect', function() {
        console.log('Reconnected to server');
        showToast('Reconnected to server', 'success');
        fetchConversations();
    });
}

// ========== CONVERSATION MANAGEMENT ==========
async function fetchConversations() {
    try {
        showLoading(elements.conversationsList);
        
        const response = await fetch('/messages/api/conversations');
        if (!response.ok) throw new Error('Failed to fetch conversations');
        
        conversations = await response.json();
        renderConversations(conversations);
        
    } catch (error) {
        console.error('Error fetching conversations:', error);
        showToast('Failed to load conversations', 'danger');
        elements.conversationsList.innerHTML = `
            <div class="text-center text-muted p-4">
                <i class="bi bi-exclamation-triangle fa-2x mb-3"></i>
                <p>Failed to load conversations</p>
                <button class="btn btn-sm btn-outline-primary" onclick="fetchConversations()">Retry</button>
            </div>
        `;
    }
}

function renderConversations(conversationsList) {
    elements.conversationsList.innerHTML = '';
    
    if (conversationsList.length === 0) {
        elements.conversationsList.innerHTML = `
            <div class="text-center text-muted p-4">
                <i class="bi bi-chat fa-2x mb-3"></i>
                <p>No conversations yet</p>
            </div>
        `;
        return;
    }
    
    conversationsList.forEach(conversation => {
        const template = templates.conversation.content.cloneNode(true);
        const convElement = template.querySelector('.conversation-item');
        
        convElement.dataset.userId = conversation.other_user.id;
        convElement.dataset.conversationId = conversation.conversation_id;
        
        // Set avatar
        const img = convElement.querySelector('img');
        img.src = conversation.other_user.profile_picture;
        img.alt = conversation.other_user.name;
        
        // Set username
        convElement.querySelector('.conversation-username').textContent = 
            conversation.other_user.name;
        
        // Set message preview
        const preview = convElement.querySelector('.conversation-preview');
        preview.textContent = conversation.last_message.text || 'Start a conversation';
        
        // Set time
        const time = convElement.querySelector('.conversation-time');
        if (conversation.last_message.created_at) {
            time.textContent = formatTime(conversation.last_message.created_at);
        } else {
            time.textContent = '';
        }
        
        // Set unread count
        const unreadBadge = convElement.querySelector('.unread-count');
        if (conversation.unread_count > 0) {
            unreadBadge.classList.remove('d-none');
            unreadBadge.textContent = conversation.unread_count;
        }
        
        // Click handler
        convElement.addEventListener('click', () => {
            selectConversation(conversation);
        });
        
        elements.conversationsList.appendChild(convElement);
    });
    
    // Highlight active conversation
    if (activeConversation) {
        highlightActiveConversation(activeConversation.userId);
    }
}

async function selectConversation(conversation) {
    try {
        // Update UI state
        elements.noConversationSelected.classList.add('d-none');
        elements.activeConversation.classList.remove('d-none');
        
        // Set active conversation
        activeConversation = {
            userId: conversation.other_user.id,
            userName: conversation.other_user.name,
            userAvatar: conversation.other_user.profile_picture,
            conversationId: conversation.conversation_id
        };
        
        // Update chat header
        elements.activeChatUserName.textContent = conversation.other_user.name;
        elements.activeChatStatus.textContent = 'Online';
        
        // Highlight in sidebar
        highlightActiveConversation(conversation.other_user.id);
        
        // Mark as read via API
        await markMessagesAsRead(conversation.other_user.id);
        
        // Join socket room
        socket.emit('join_conversation', {
            other_user_id: conversation.other_user.id
        });
        
        // Load messages
        await loadMessages(conversation.other_user.id);
        
        // Scroll to bottom
        scrollMessagesToBottom();
        
    } catch (error) {
        console.error('Error selecting conversation:', error);
        showToast('Failed to load conversation', 'danger');
    }
}

function highlightActiveConversation(userId) {
    // Remove active class from all
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Add active class to selected
    const activeItem = document.querySelector(`.conversation-item[data-user-id="${userId}"]`);
    if (activeItem) {
        activeItem.classList.add('active');
    }
}

// ========== MESSAGE FUNCTIONS ==========
async function loadMessages(otherUserId, limit = 50, offset = 0) {
    try {
        showLoading(elements.messagesContainer);

        //stores userid in container for retry
        elements.messagesContainer.dataset.currentUserId = otherUserId;

        const response = await fetch(`/messages/api/messages/${otherUserId}?limit=${limit}&offset=${offset}`);
        if (!response.ok) throw new Error('Failed to fetch messages');
        
        const messages = await response.json();
        renderMessages(messages);
        
    } catch (error) {
        console.error('Error loading messages:', error);
        elements.messagesContainer.innerHTML = `
            <div class="text-center text-danger p-4">
                <i class="bi bi-exclamation-triangle fa-2x mb-3"></i>
                <p>Failed to load messages</p>
                <button class="btn btn-sm btn-outline-primary" id="retryMessagesBtn">Retry</button>
            </div>
        `;
    
    //event listener for retry button
    const retryBtn = document.getElementById('retryMessagesBtn');
    if (retryBtn) {
        retryBtn.addEventListener('click', function() {
            const userId = elements.messagesContainer.dataset.currentUserId;
            if (userId){
                loadMessages(userId, limit, offset);
            }
        });
    }
  }
}

function renderMessages(messages) {
    elements.messagesContainer.innerHTML = '';
    
    if (messages.length === 0) {
        elements.messagesContainer.innerHTML = `
            <div class="text-center text-muted p-5">
                <i class="bi bi-chat-dots fa-3x mb-3"></i>
                <h5>No messages yet</h5>
                <p>Say hello to start the conversation!</p>
            </div>
        `;
        return;
    }
    
    // Sort messages by date
    messages.sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
    
    // Group messages by date for better UX
    let currentDate = null;
    
    messages.forEach(message => {
        const messageDate = new Date(message.created_at).toDateString();
        
        if (currentDate !== messageDate) {
            currentDate = messageDate;
            const dateHeader = document.createElement('div');
            dateHeader.className = 'text-center text-muted small my-3';
            dateHeader.textContent = formatDateHeader(message.created_at);
            elements.messagesContainer.appendChild(dateHeader);
        }
        
        renderSingleMessage(message);
    });
}

function renderSingleMessage(message) {
    const template = templates.message.content.cloneNode(true);
    const messageElement = template.querySelector('.message');
    const messageBubble = messageElement.querySelector('.message-bubble');
    
    // Set message ID
    messageElement.dataset.messageId = message.id;
    
    // Determine message alignment
    if (message.sender_id === currentUser || message.is_own_message) {
        messageElement.classList.add('own-message');
        messageElement.classList.remove('other-message');
    } else {
        messageElement.classList.add('other-message');
        messageElement.classList.remove('own-message');
    }
    
    // Set message text
    messageBubble.querySelector('.message-text').textContent = message.message_text;
    
    // Set message time
    const timeElement = messageBubble.querySelector('.message-time span');
    timeElement.textContent = formatMessageTime(message.created_at);
    
    // Set read status with double checkmarks
    const readIcon = messageBubble.querySelector('.bi-check2-all');
    if (message.is_read) {
        readIcon.classList.add('text-info');
    } else if (message.sender_id === currentUser) {
        readIcon.classList.remove('text-info');
    }
    
    elements.messagesContainer.appendChild(messageElement);
}

async function sendMessage() {
    const messageText = elements.messageInput.value.trim();
    
    if (!messageText || !activeConversation) {
        return;
    }
    
    try {
        // Create a temporary message for immediate UI feedback
        const tempMessage = {
            id: 'temp_' + Date.now(),
            sender_id: currentUser,
            receiver_id: activeConversation.userId,
            message_text: messageText,
            created_at: new Date().toISOString(),
            is_read: false,
            is_own_message: true,
            sender_name: 'You'
        };
        
        // Render temporary message immediately
        renderSingleMessage(tempMessage);
        scrollMessagesToBottom();
        
        // Clear input
        elements.messageInput.value = '';
        resetTextareaHeight();
        
        // Send via API
        const response = await fetch('/messages/api/send', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                receiver_id: activeConversation.userId,
                message: messageText
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to send message');
        }
        
        const result = await response.json();
        
        // Remove temporary message
        const tempElement = document.querySelector(`[data-message-id="${tempMessage.id}"]`);
        if (tempElement) {
            tempElement.remove();
        }
        
        // The socket event will handle the real message from server
        socket.emit('send_message', {
            receiver_id: activeConversation.userId,
            message: messageText
        });
        
        // Stop typing indicator
        stopTyping();
        
    } catch (error) {
        console.error('Error sending message:', error);
        showToast('Failed to send message: ' + error.message, 'danger');
        // Restore message if failed
        elements.messageInput.value = messageText;
    }
}

function handleNewMessage(message) {
    // If this message is for the current conversation
    if (activeConversation && 
        (message.sender_id === activeConversation.userId || 
         message.receiver_id === activeConversation.userId)) {
        
        renderSingleMessage(message);
        scrollMessagesToBottom();
        
        // Mark as read via API
        if (message.sender_id !== currentUser) {
            markMessagesAsRead(message.sender_id);
        }
        
        // Update conversation preview
        updateConversationPreview(message);
    } else if (message.sender_id !== currentUser) {
        // Update conversation preview for other conversations
        updateConversationPreview(message);
    }
}

function showNotification(message) {
    // You can implement browser notifications here
    if (Notification.permission === "granted") {
        new Notification("New message from " + (message.sender_name || "User"), {
            body: message.message_text,
            icon: '/static/images/default-avatar.png'
        });
    }
    
    // Also update unread count in conversation list
    updateUnreadCount(message.sender_id, 'increment');
}

// ========== USER SEARCH ==========
function openUserSearchModal() {
    elements.userSearchResults.innerHTML = templates.loadingSpinner.innerHTML;
    elements.userSearchModal.show();
    
    // Focus search input
    setTimeout(() => {
        elements.userSearchInput.focus();
    }, 500);
    
    // Clear previous results
    elements.userSearchResults.innerHTML = `
        <div class="text-center text-muted p-4">
            <i class="bi bi-people fa-2x mb-3"></i>
            <p>Search for users to start a conversation</p>
        </div>
    `;
}

async function searchUsers(query) {
    if (!query || query.length < 2) {
        elements.userSearchResults.innerHTML = `
            <div class="text-center text-muted p-4">
                <i class="bi bi-people fa-2x mb-3"></i>
                <p>Type at least 2 characters to search</p>
            </div>
        `;
        return;
    }
    
    try {
        elements.userSearchLoading.classList.remove('d-none');
        elements.userSearchNoResults.classList.add('d-none');
        
        //implemented on backend for search
        const response = await fetch(`/messages/api/users/search?q=${encodeURIComponent(query)}`);
        
        if (!response.ok) {
            throw new Error('Search failed');
        }
        
        const users = await response.json();
        displaySearchResults(users);
        
    } catch (error) {
        console.error('Error searching users:', error);
        elements.userSearchResults.innerHTML = `
            <div class="text-center text-danger p-4">
                <i class="bi bi-exclamation-triangle fa-2x mb-3"></i>
                <p>Error searching users</p>
                <small>${error.message}</small>
            </div>
        `;           
    } finally {
        elements.userSearchLoading.classList.add('d-none');
    }
}

function displaySearchResults(users) {
    elements.userSearchResults.innerHTML = '';
    
    if (users.length === 0) {
        showNoSearchResults();
        return;
    }
    
    users.forEach(user => {
        const template = templates.userResult.content.cloneNode(true);
        const userElement = template.querySelector('.user-result-item');
        
        userElement.dataset.userId = user.id;
        
        // Set avatar
        const img = userElement.querySelector('img');
        img.src = user.profile_picture || '/static/images/default-avatar.png';
        img.alt = user.name;
        
        // Set name
        userElement.querySelector('.user-result-name').textContent = user.name;
        
        // Set email
        userElement.querySelector('.user-result-email').textContent = user.email || '';
        
        // Click handler
        userElement.addEventListener('click', (e) => {
            e.preventDefault();
            startNewConversation(user);
        });
        
        elements.userSearchResults.appendChild(userElement);
    });
}

function showNoSearchResults() {
    elements.userSearchNoResults.classList.remove('d-none');
    elements.userSearchResults.innerHTML = '';
}

async function startNewConversation(user) {
    try {
        elements.userSearchModal.hide();
        
        // Create a conversation object
        const conversation = {
            other_user: {
                id: user.id,
                name: user.name,
                profile_picture: user.profile_picture || '/static/images/default-avatar.png'
            },
            last_message: {
                text: ''
            },
            unread_count: 0
        };
        
        // Add to conversations list if not already there
        const existingConv = conversations.find(c => c.other_user.id === user.id);
        if (!existingConv) {
            conversations.unshift(conversation);
            renderConversations(conversations);
        }
        
        // Select the conversation
        await selectConversation(conversation);
        
    } catch (error) {
        console.error('Error starting conversation:', error);
        showToast('Failed to start conversation', 'danger');
    }
}

// ========== UTILITY FUNCTIONS ==========
async function markMessagesAsRead(senderId) {
    try {
        const response = await fetch(`/messages/api/mark_read/${senderId}`, {
            method: 'POST'
        });
        
        if (!response.ok) {
            console.error('Failed to mark messages as read');
        }
        
        // Update unread count in UI
        updateUnreadCount(senderId, 0);
        
    } catch (error) {
        console.error('Error marking messages as read:', error);
    }
}

function updateUnreadCount(userId, count) {
    const convItem = document.querySelector(`.conversation-item[data-user-id="${userId}"]`);
    if (convItem) {
        const badge = convItem.querySelector('.unread-count');
        if (count === 'increment') {
            const currentCount = parseInt(badge.textContent) || 0;
            badge.classList.remove('d-none');
            badge.textContent = currentCount + 1;
        } else if (count > 0) {
            badge.classList.remove('d-none');
            badge.textContent = count;
        } else {
            badge.classList.add('d-none');
        }
    }
}

function updateConversationPreview(message) {
    // Find conversation in list
    const otherUserId = message.sender_id === currentUser ? message.receiver_id : message.sender_id;
    const convItem = document.querySelector(`.conversation-item[data-user-id="${otherUserId}"]`);
    
    if (convItem) {
        // Update preview
        const preview = convItem.querySelector('.conversation-preview');
        preview.textContent = message.message_text;
        
        // Update time
        const time = convItem.querySelector('.conversation-time');
        time.textContent = formatTime(message.created_at);
        
        // Move to top
        const parent = convItem.parentNode;
        parent.insertBefore(convItem, parent.firstChild);
        
        // Update unread count if message is from other user
        if (message.sender_id !== currentUser) {
            updateUnreadCount(otherUserId, 'increment');
        }
    }
}

function handleUserTyping(data) {
    if (!activeConversation || data.user_id !== activeConversation.userId) return;
    
    typingUsers.add(data.user_id);
    updateTypingIndicator();
}

function handleUserStoppedTyping(data) {
    typingUsers.delete(data.user_id);
    updateTypingIndicator();
}

function updateTypingIndicator() {
    let typingIndicator = document.getElementById('typingIndicator');
    
    if (typingUsers.size > 0) {
        if (!typingIndicator) {
            typingIndicator = document.createElement('div');
            typingIndicator.id = 'typingIndicator';
            typingIndicator.className = 'text-muted small mb-2 text-start';
            typingIndicator.innerHTML = `
                <div class="typing-dots d-inline-block bg-light p-2 rounded">
                    <span class="dot"></span>
                    <span class="dot"></span>
                    <span class="dot"></span>
                    <span class="ms-2">typing...</span>
                </div>
            `;
            elements.messagesContainer.appendChild(typingIndicator);
        }
    } else if (typingIndicator) {
        typingIndicator.remove();
    }
}

function startTyping() {
    if (!activeConversation || currentTypingTimeout) return;
    
    socket.emit('typing_start', {
        receiver_id: activeConversation.userId
    });
    
    currentTypingTimeout = setTimeout(() => {
        stopTyping();
    }, 3000);
}

function stopTyping() {
    if (!activeConversation || !currentTypingTimeout) return;
    
    clearTimeout(currentTypingTimeout);
    currentTypingTimeout = null;
    
    socket.emit('typing_stop', {
        receiver_id: activeConversation.userId
    });
}

function scrollMessagesToBottom() {
    setTimeout(() => {
        elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    }, 100);
}

function resetTextareaHeight() {
    elements.messageInput.style.height = 'auto';
    const newHeight = Math.min(elements.messageInput.scrollHeight, 120);
    elements.messageInput.style.height = newHeight + 'px';
}

function showToast(message, type = 'info') {
    // Create toast if not exists
    let toastContainer = document.getElementById('toastContainer');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.id = 'toastContainer';
        toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
        toastContainer.style.zIndex = '9999';
        document.body.appendChild(toastContainer);
    }
    
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.id = toastId;
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast, {
        delay: 3000
    });
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', function () {
        toast.remove();
    });
}

function showLoading(container) {
    container.innerHTML = templates.loadingSpinner.innerHTML;
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now - date;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) {
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } else if (diffDays === 1) {
        return 'Yesterday';
    } else if (diffDays < 7) {
        return date.toLocaleDateString([], { weekday: 'short' });
    } else {
        return date.toLocaleDateString();
    }
}

function formatMessageTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDateHeader(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    
    if (date.toDateString() === now.toDateString()) {
        return 'Today';
    }
    
    const yesterday = new Date(now);
    yesterday.setDate(yesterday.getDate() - 1);
    if (date.toDateString() === yesterday.toDateString()) {
        return 'Yesterday';
    }
    
    return date.toLocaleDateString([], { weekday: 'long', month: 'short', day: 'numeric' });
}

// ========== EVENT LISTENERS ==========
function initEventListeners() {
    // New message button
    elements.newMessageBtn.addEventListener('click', openUserSearchModal);
    elements.startNewConversationBtn.addEventListener('click', openUserSearchModal);
    
    
    // Send message
    elements.sendMessageBtn.addEventListener('click', sendMessage);
    
    // Message input
    elements.messageInput.addEventListener('input', function() {
        resetTextareaHeight();
        startTyping();
    });
    
    elements.messageInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    elements.messageInput.addEventListener('keyup', function() {
        if (this.value === '') {
            stopTyping();
        }
    });
    
    elements.messageInput.addEventListener('blur', function() {
        stopTyping();
    });
    
    // Back to conversations (mobile)
    elements.backToConversations.addEventListener('click', function() {
        elements.activeConversation.classList.add('d-none');
        elements.noConversationSelected.classList.remove('d-none');
        activeConversation = null;
        // Leave any conversation room
        socket.emit('leave_conversation');
    });
    
    // User search
    let searchTimeout;
    elements.userSearchInput.addEventListener('input', function(e) {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            searchUsers(e.target.value);
        }, 300);
    });
    
    // Conversation search
    elements.conversationSearch.addEventListener('input', function(e) {
        const query = e.target.value.toLowerCase();
        const items = elements.conversationsList.querySelectorAll('.conversation-item');
        
        items.forEach(item => {
            const username = item.querySelector('.conversation-username').textContent.toLowerCase();
            const preview = item.querySelector('.conversation-preview').textContent.toLowerCase();
            
            if (username.includes(query) || preview.includes(query)) {
                item.style.display = '';
            } else {
                item.style.display = 'none';
            }
        });
    });
    
    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

// ========== EXPORT FUNCTIONS FOR GLOBAL ACCESS ==========
window.fetchConversations = fetchConversations;
window.openUserSearchModal = openUserSearchModal;
window.loadMessages = loadMessages;