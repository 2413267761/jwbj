(function () {
    var messagesEl = document.getElementById('bp-ai-messages');
    var inputEl = document.getElementById('bp-ai-input');
    var sendBtn = document.getElementById('bp-ai-send');
    if (!messagesEl || !inputEl || !sendBtn) return;

    var history = [];
    var loading = false;

    function getCsrfToken() {
        var meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    }

    function escapeHtml(text) {
        var div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatText(text) {
        return escapeHtml(text)
            .replace(/\n/g, '<br>')
            .replace(/`([^`]+)`/g, '<code>$1</code>');
    }

    function scrollToBottom() {
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function appendMessage(role, content) {
        var isUser = role === 'user';
        var msg = document.createElement('div');
        msg.className = 'bp-ai-msg ' + (isUser ? 'bp-ai-msg-user' : 'bp-ai-msg-assistant');
        msg.innerHTML =
            '<div class="bp-ai-msg-avatar ' + (isUser ? 'bp-ai-msg-avatar-user' : 'bp-ai-msg-avatar-bot') + '">' +
            (isUser ? '<i class="fa fa-user"></i>' : '<i class="fa fa-android"></i>') +
            '</div>' +
            '<div class="bp-ai-msg-bubble">' + formatText(content) + '</div>';
        messagesEl.appendChild(msg);
        scrollToBottom();
    }

    function showTyping() {
        var el = document.createElement('div');
        el.className = 'bp-ai-msg bp-ai-msg-assistant bp-ai-typing';
        el.id = 'bp-ai-typing';
        el.innerHTML =
            '<div class="bp-ai-msg-avatar bp-ai-msg-avatar-bot"><i class="fa fa-android"></i></div>' +
            '<div class="bp-ai-msg-bubble"><span class="bp-ai-dots"><i></i><i></i><i></i></span></div>';
        messagesEl.appendChild(el);
        scrollToBottom();
    }

    function hideTyping() {
        var el = document.getElementById('bp-ai-typing');
        if (el) el.remove();
    }

    function setLoading(state) {
        loading = state;
        sendBtn.disabled = state;
        inputEl.disabled = state;
    }

    function sendMessage() {
        var text = inputEl.value.trim();
        if (!text || loading) return;

        appendMessage('user', text);
        history.push({ role: 'user', content: text });
        inputEl.value = '';
        setLoading(true);
        showTyping();

        fetch(window.BP_AI_CHAT_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken(),
            },
            body: JSON.stringify({ messages: history }),
        })
            .then(function (res) { return res.json(); })
            .then(function (data) {
                hideTyping();
                if (data.code === 0 && data.data && data.data.reply) {
                    appendMessage('assistant', data.data.reply);
                    history.push({ role: 'assistant', content: data.data.reply });
                } else {
                    appendMessage('assistant', data.msg || '抱歉，暂时无法回答，请稍后再试。');
                }
            })
            .catch(function () {
                hideTyping();
                appendMessage('assistant', '网络异常，请检查连接后重试。');
            })
            .finally(function () {
                setLoading(false);
                inputEl.focus();
            });
    }

    sendBtn.addEventListener('click', sendMessage);
    inputEl.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
})();
