// ========== GLOBAL VARIABLES ==========
let socket = null;
let currentUser = null;
let activeConversation = null;
let currentTypingTimeout = null;
let typingUsers = new Set();
let conversations = [];
let processedMessageIds = new Set();
let lastMessageTime = 0;
let messageStore = new Map();

// ========== DOM ELEMENTS ==========
let elements = {};

// ========== TEMPLATES ==========
let templates = {};

// ========== INITIALIZATION ==========
function initMessaging(userId) {
    currentUser = parseInt(userId); // Ensure it's a number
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

// FLASK-SOCKET.IO FUNCTIONS 
function initSocketIO() {
    // Disconnect existing socket if any
    if (socket) {
        socket.removeAllListeners();
        socket.disconnect();
        socket = null;
    }
    
    // Clear message tracking
    processedMessageIds.clear();
    lastMessageTime = 0;

    // Connect to Flask-SocketIO server
    socket = io({
        reconnection: true,
        reconnectionAttempts: 5,
        reconnectionDelay: 1000,
        transports: ['websocket', 'polling'],
        // Add query parameter for user ID if needed by your backend
        query: {
            user_id: currentUser
        }
    });
    
    console.log('Connecting to Flask-Socket.IO server with user ID:', currentUser);

    socket.on('connect', function() {
        console.log('Flask-Socket.IO connected - SID:', socket.id);
        fetchConversations();
    });
    
    socket.on('connected', function(data) {
        console.log('Socket authenticated:', data);
        // Update current user ID from server if needed
        if (data.user_id) {
            currentUser = parseInt(data.user_id);
        }
    });
    
    // Handle new message
    socket.on('new_message', function(message) {
        console.log('New message received via socket:', {
            id: message.id,
            text: message.message_text,
            sender: message.sender_id,
            receiver: message.receiver_id
        });
        handleNewMessage(message);
    });

    // Handle message notification (for when not in conversation)
    socket.on('new_message_notification', function(message) {
        console.log('New message notification:', message);
        if (!activeConversation || message.sender_id !== activeConversation.userId) {
            showNotification(message);
            // Refresh conversations list to update unread count
            fetchConversations();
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
    
    socket.on('left_conversation', function(data) {
        console.log('Left conversation room:', data);
    });
    
    socket.on('error', function(data) {
        console.error('Socket error:', data);
        showToast('Error: ' + (data.message || 'Unknown error'), 'danger');
    });
    
    // Handle disconnect
    socket.on('disconnect', function(reason) {
        console.log('Disconnected from server. Reason:', reason);
        showToast('Disconnected from server. Reconnecting...', 'warning');
    });
    
    socket.on('reconnect', function(attemptNumber) {
        console.log('Reconnected to server after', attemptNumber, 'attempts');
        showToast('Reconnected to server', 'success');
        fetchConversations();
        // Rejoin active conversation if exists
        if (activeConversation) {
            socket.emit('join_conversation', {
                other_user_id: activeConversation.userId
            });
        }
    });
    
    socket.on('reconnect_error', function(error) {
        console.log('Socket reconnect error:', error);
    });
    
    socket.on('reconnect_failed', function() {
        console.log('Socket reconnect failed');
        showToast('Failed to reconnect. Please refresh the page.', 'danger');
    });
}

// CONVERSATION MANAGEMENT
async function fetchConversations() {
    try {
        showLoading(elements.conversationsList);
        
        const response = await fetch('/messages/api/conversations');
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`Failed to fetch conversations: ${response.status} ${errorText}`);
        }
        
        conversations = await response.json();
        console.log('Fetched conversations:', conversations);
        renderConversations(conversations);
        
    } catch (error) {
        console.error('Error fetching conversations:', error);
        showToast('Failed to load conversations', 'danger');
        elements.conversationsList.innerHTML = `
            <div class="text-center text-muted p-4">
                <i class="bi bi-exclamation-triangle fa-2x mb-3"></i>
                <p>Failed to load conversations</p>
                <p class="small">${error.message}</p>
                <button class="btn btn-sm btn-outline-primary" onclick="fetchConversations()">Retry</button>
            </div>
        `;
    }
}

function renderConversations(conversationsList) {
    elements.conversationsList.innerHTML = '';
    
    if (!conversationsList || conversationsList.length === 0) {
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
        img.src = conversation.other_user.profile_pic || '/assets/images/image.png';
        img.alt = conversation.other_user.name;
        img.onerror = function() {
            this.src = '/assets/images/image.png';
        }
        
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
            unreadBadge.textContent = conversation.unread_count > 99 ? '99+' : conversation.unread_count;
        } else {
            unreadBadge.classList.add('d-none');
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
        //Clear message tracking for new conversation
        processedMessageIds.clear();
        messageStore.clear();
        lastMessageTime = 0;

        // Update UI state
        elements.noConversationSelected.classList.add('d-none');
        elements.activeConversation.classList.remove('d-none');
        
        // Set active conversation
        activeConversation = {
            userId: parseInt(conversation.other_user.id),
            userName: conversation.other_user.name,
            userAvatar: conversation.other_user.profile_pic || '/assets/images/image.png',
            conversationId: conversation.conversation_id
        };
        
        // Update chat header
        elements.activeChatUserName.textContent = conversation.other_user.name;
        elements.activeChatStatus.textContent = 'Online';
        
        // Highlight in sidebar
        highlightActiveConversation(conversation.other_user.id);
        
        // Join socket room
        socket.emit('join_conversation', {
            other_user_id: conversation.other_user.id
        });
        
        // Load messages
        await loadMessages(conversation.other_user.id);
        
        // Scroll to bottom
        scrollMessagesToBottom();
        
        // Mark as read via API (after loading messages)
        await markMessagesAsRead(conversation.other_user.id);
        
    } catch (error) {
        console.error('Error selecting conversation:', error);
        showToast('Failed to load conversation: ' + error.message, 'danger');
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

// MESSAGE FUNCTIONS
// load messages
async function loadMessages(otherUserId, limit = 1000, offset = 0) {
    try {
        elements.messagesContainer.innerHTML = '';
        showLoading(elements.messagesContainer);

        // Clear tracking only on initial load (offset = 0)
        if (offset === 0) {
            processedMessageIds.clear();
            messageStore.clear();
        }

        // Store userid in container for retry
        elements.messagesContainer.dataset.currentUserId = otherUserId;

        const response = await fetch(`/messages/api/messages/${otherUserId}?limit=${limit}&offset=${offset}`);
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`Failed to fetch messages: ${response.status} ${errorText}`);
        }
        
        const messages = await response.json();
        console.log('Loaded messages:', messages.length, 'messages');
        
        // Mark messages as processed using just the ID (to match renderSingleMessage logic)
        messages.forEach(message => {
            processedMessageIds.add(message.id);
            messageStore.set(message.id, message);
        });
        
        renderMessages(messages);
        
    } catch (error) {
        console.error('Error loading messages:', error);
        elements.messagesContainer.innerHTML = `
            <div class="text-center text-danger p-4">
                <i class="bi bi-exclamation-triangle fa-2x mb-3"></i>
                <p>Failed to load messages</p>
                <p class="small">${error.message}</p>
                <button class="btn btn-sm btn-outline-primary" id="retryMessagesBtn">Retry</button>
            </div>
        `;
        
        const retryBtn = document.getElementById('retryMessagesBtn');
        if (retryBtn) {
            retryBtn.addEventListener('click', function() {
                const userId = elements.messagesContainer.dataset.currentUserId;
                if (userId) {
                    loadMessages(userId, limit, offset);
                }
            });
        }
    }
}

function renderMessages(messages) {

    
    if (!messages || messages.length === 0) {
        elements.messagesContainer.innerHTML = `
            <div class="text-center text-muted p-5">
                <i class="bi bi-chat-dots fa-3x mb-3"></i>
                <h5>No messages yet</h5>
                <p>Say hello to start the conversation!</p>
            </div>
        `;
        return;
    }
    
    // Sort messages by date (oldest to newest)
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
    scrollMessagesToBottom();
}

function renderSingleMessage(message) {
    // Check if message already exists in DOM
    if (document.querySelector(`[data-message-id="${message.id}"]`)) {
        console.log("UI already has message:", message.id);
        return;
    }

    const template = templates.message.content.cloneNode(true);
    const messageElement = template.querySelector('.message');
    const messageBubble = messageElement.querySelector('.message-bubble');
    
    // Set message ID
    messageElement.dataset.messageId = message.id;

    // Determine message alignment
    const isOwnMessage = message.sender_id === currentUser || message.is_own_message;
    if (isOwnMessage) {
        messageElement.classList.add('own-message');
        messageElement.classList.remove('other-message');
    } else {
        messageElement.classList.add('other-message');
        messageElement.classList.remove('own-message');
    }
    
    // Set message text with XSS protection
    const messageText = messageBubble.querySelector('.message-text');
    messageText.textContent = message.message_text;
    
    // Set message time
    const timeElement = messageBubble.querySelector('.message-time span');
    timeElement.textContent = formatMessageTime(message.created_at);
    
    // Set read status with double checkmarks (only for own messages)
    const readIcon = messageBubble.querySelector('.bi-check2-all');
    if (isOwnMessage) {
        if (message.is_read) {
            readIcon.classList.add('text-info');
        } else {
            readIcon.classList.remove('text-info');
        }
    } else {
        // Hide read icon for messages from others
        readIcon.style.display = 'none';
    }
    
    elements.messagesContainer.appendChild(messageElement);
}

function sendMessage() {
    const messageText = elements.messageInput.value.trim();
    
    if (!messageText || !activeConversation) {
        return;
    }
    
    // Prevent rapid successive sends
    const now = Date.now();
    if (now - lastMessageTime < 500) { // 500ms cooldown
        console.log('Message sending too fast, please wait');
        return;
    }
    lastMessageTime = now;
    
    // Clear input immediately
    elements.messageInput.value = '';
    resetTextareaHeight();
    
    // Send via socket
    console.log('Sending message via socket to user', activeConversation.userId, ':', messageText);
    socket.emit('send_message', {
        receiver_id: activeConversation.userId,
        message: messageText
    });
    
    // Stop typing indicator
    stopTyping();
    
    // Note: We don't show the message immediately here
    // The server will echo it back via socket
}
// new message handler
function handleNewMessage(message) {
    // Convert IDs to numbers for consistency
    message.sender_id = parseInt(message.sender_id);
    message.receiver_id = parseInt(message.receiver_id);
    
    // Construct a unique ID for deduplication
    const uniqueKey = `${message.id}_${message.created_at}`;

    // Skip duplicates
    if (processedMessageIds.has(uniqueKey)) {
        console.log("Duplicate message skipped:", uniqueKey);
        return;
    }

    // store in message for reference
    messageStore.set(message.id, message);

    // Mark as processed ids
    processedMessageIds.add(uniqueKey);

    // Trim history to prevent memory issues
    if (processedMessageIds.size > 500) {
        // Keep only the last 250 message IDs
        const array = Array.from(processedMessageIds);
        processedMessageIds = new Set(array.slice(-250));
    }

    // Check if this message belongs to the active chat
    const belongsToActive = activeConversation &&
        (message.sender_id === activeConversation.userId ||
         message.receiver_id === activeConversation.userId);

    if (belongsToActive) {
        console.log("Appending NEW message to active conversation:", message);
        renderSingleMessage(message);
        scrollMessagesToBottom();

        // Mark as read if message is from other user
        if (message.sender_id !== currentUser) {
            markMessagesAsRead(message.sender_id);
        }

        updateConversationPreview(message);
    } else {
        updateConversationPreview(message);
        // Refresh conversations list to update unread count
        fetchConversations();
    }
}

function showNotification(message) {
    // Check if browser notifications are supported and granted
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(`New message from ${message.sender_name || 'User'}`, {
            body: message.message_text,
            icon: '/assets/images/image.png'
        });
    } else if ('Notification' in window && Notification.permission === 'default') {
        // Request permission if not yet asked
        Notification.requestPermission();
    }
    
    // Update unread count in conversation list
    updateUnreadCount(message.sender_id, 'increment');
}

// USER SEARCH
function openUserSearchModal() {
    elements.userSearchModal.show();
    
    // Clear previous results
    elements.userSearchResults.innerHTML = `
        <div class="text-center text-muted p-4">
            <i class="bi bi-people fa-2x mb-3"></i>
            <p>Search for users to start a conversation</p>
        </div>
    `;
    
    // Clear search input
    elements.userSearchInput.value = '';
    
    // Focus search input
    setTimeout(() => {
        elements.userSearchInput.focus();
    }, 500);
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
        
        const response = await fetch(`/messages/api/users/search?q=${encodeURIComponent(query)}`);
        
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`Search failed: ${response.status} ${errorText}`);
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
    
    if (!users || users.length === 0) {
        showNoSearchResults();
        return;
    }
    
    users.forEach(user => {
        const template = templates.userResult.content.cloneNode(true);
        const userElement = template.querySelector('.user-result-item');
        
        userElement.dataset.userId = user.id;
        
        // Set avatar
        const img = userElement.querySelector('img');
        img.src = user.profile_pic || '/assets/images/image.png';
        img.alt = user.name;
        img.onerror = function() {
            this.src = '/assets/images/image.png';
        }
        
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
                id: parseInt(user.id),
                name: user.name,
                profile_pic: user.profile_pic || '/assets/images/image.png'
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
        showToast('Failed to start conversation: ' + error.message, 'danger');
    }
}

// ========== UTILITY FUNCTIONS ==========
async function markMessagesAsRead(senderId) {
    try {
        const response = await fetch(`/messages/api/mark_read/${senderId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            console.log('Marked messages as read:', data.marked_read, 'messages');
            
            // Update unread count in UI
            updateUnreadCount(senderId, 0);
            // Refresh conversations to update counts
            fetchConversations();
        } else {
            const errorText = await response.text();
            console.error('Failed to mark messages as read:', errorText);
        }
        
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
            badge.textContent = currentCount + 1 > 99 ? '99+' : currentCount + 1;
        } else if (count > 0) {
            badge.classList.remove('d-none');
            badge.textContent = count > 99 ? '99+' : count;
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
    if (!activeConversation) return;
    
    // Clear existing timeout
    if (currentTypingTimeout) {
        clearTimeout(currentTypingTimeout);
    }
    
    // Send typing start event
    socket.emit('typing_start', {
        receiver_id: activeConversation.userId
    });
    
    // Set timeout to automatically stop typing after 3 seconds
    currentTypingTimeout = setTimeout(() => {
        stopTyping();
    }, 3000);
}

function stopTyping() {
    if (!activeConversation) return;
    
    // Clear timeout
    if (currentTypingTimeout) {
        clearTimeout(currentTypingTimeout);
        currentTypingTimeout = null;
    }
    
    // Send typing stop event
    socket.emit('typing_stop', {
        receiver_id: activeConversation.userId
    });
}

function scrollMessagesToBottom() {
    requestAnimationFrame(() => {
        elements.messagesContainer.scrollTop = elements.messagesContainer.scrollHeight;
    });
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
    if (templates.loadingSpinner) {
        container.innerHTML = templates.loadingSpinner.innerHTML;
    } else {
        container.innerHTML = `
            <div class="text-center p-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
            </div>
        `;
    }
}

function formatTime(timestamp) {
    if (!timestamp) return '';
    
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return '';
    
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
    if (!timestamp) return '';
    
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return '';
    
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDateHeader(timestamp) {
    if (!timestamp) return '';
    
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return '';
    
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
    if (elements.newMessageBtn) {
        elements.newMessageBtn.addEventListener('click', openUserSearchModal);
    }
    if (elements.startNewConversationBtn) {
        elements.startNewConversationBtn.addEventListener('click', openUserSearchModal);
    }
    
    // Send message
    if (elements.sendMessageBtn) {
        elements.sendMessageBtn.addEventListener('click', function(e) {
            e.preventDefault();
            sendMessage();
        });
    }
    
    // Message input
    if (elements.messageInput) {
        let typingTimer;
        
        elements.messageInput.addEventListener('input', function() {
            resetTextareaHeight();
            
            // Clear existing typing timer
            if (typingTimer) {
                clearTimeout(typingTimer);
            }
            
            // Start typing indicator if there's content
            if (this.value.trim() && activeConversation) {
                startTyping();
            }
        });
        
        elements.messageInput.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
        
        elements.messageInput.addEventListener('keyup', function() {
            // Stop typing after 1 second of no input
            if (typingTimer) {
                clearTimeout(typingTimer);
            }
            typingTimer = setTimeout(() => {
                if (this.value === '') {
                    stopTyping();
                }
            }, 1000);
        });
        
        elements.messageInput.addEventListener('blur', function() {
            stopTyping();
        });
    }
    
    // Back to conversations (mobile)
    if (elements.backToConversations) {
        elements.backToConversations.addEventListener('click', function() {
            elements.activeConversation.classList.add('d-none');
            elements.noConversationSelected.classList.remove('d-none');
            activeConversation = null;
            // Leave any conversation room
            socket.emit('leave_conversation');
        });
    }
    
    // User search
    if (elements.userSearchInput) {
        let searchTimeout;
        elements.userSearchInput.addEventListener('input', function(e) {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                searchUsers(e.target.value);
            }, 300);
        });
    }
    
    // Conversation search
    if (elements.conversationSearch) {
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
    }
    
    // Request notification permission on page load
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
}

// ========== EXPORT FUNCTIONS FOR GLOBAL ACCESS ==========
window.fetchConversations = fetchConversations;
window.openUserSearchModal = openUserSearchModal;
window.loadMessages = loadMessages;