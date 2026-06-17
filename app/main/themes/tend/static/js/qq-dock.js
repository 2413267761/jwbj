(function ($) {
    'use strict';
    var dock = document.getElementById('bp-qq-dock');
    if (!dock) return;

    var isLogin = dock.dataset.login === '1';
    var meId = parseInt(dock.dataset.meId, 10) || 0;
    var meUsername = dock.dataset.meUsername || '';
    var loginUrl = dock.dataset.loginUrl || '/login/';
    var panel = document.getElementById('bp-qq-panel');
    var chat = document.getElementById('bp-qq-chat');
    var modal = document.getElementById('bp-qq-modal');

    var friends = [];
    var conversations = [];
    var groups = [];
    var activeTab = 'chats';
    var chatType = null;
    var chatId = null;
    var chatInfo = null;
    var pollTimer = null;
    var addSearchTimer = null;
    var pendingRequestCount = 0;
    var pendingRequests = [];

    var TITLES = { chats: '消息', friends: '我的好友', groups: '群聊', add: '添加好友' };

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function escapeHtml(s) {
        var d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
    }

    function requireLogin() {
        if (!isLogin) {
            window.location.href = loginUrl;
            return false;
        }
        return true;
    }

    function openPanel(tab) {
        if (!requireLogin()) return;
        dock.classList.add('is-open');
        panel.hidden = false;
        chat.hidden = true;
        loadFriendRequests(function () {
            if (!tab && pendingRequestCount > 0) {
                tab = 'friends';
            }
            switchTab(tab || activeTab);
        });
    }

    function closeAll() {
        dock.classList.remove('is-open');
        panel.hidden = true;
        chat.hidden = true;
        modal.hidden = true;
        stopPoll();
    }

    function switchTab(tab) {
        activeTab = tab;
        document.getElementById('bp-qq-panel-title').textContent = TITLES[tab] || '消息';
        document.querySelectorAll('.bp-qq-tab').forEach(function (el) {
            el.classList.toggle('is-active', el.dataset.tab === tab);
        });
        document.querySelectorAll('.bp-qq-tab-pane').forEach(function (el) {
            var id = el.id.replace('bp-qq-pane-', '');
            el.hidden = id !== tab;
            el.classList.toggle('is-active', id === tab);
        });
        if (tab === 'chats') loadConversations();
        if (tab === 'friends') loadFriends();
        if (tab === 'groups') loadGroups();
        if (tab === 'add') {
            loadFriendRequests();
        }
    }

    function onTabClick(tab) {
        if (!requireLogin()) return;
        if (panel.hidden) {
            openPanel(tab);
            return;
        }
        switchTab(tab);
    }

    function friendSubline(m) {
        var uname = m.username ? ('@' + m.username) : '';
        var status = m.online ? '在线' : '离线';
        return uname ? (uname + ' · ' + status) : status;
    }

    function renderPersonRow(m, opts) {
        opts = opts || {};
        var html = '<button type="button" class="bp-qq-friend" data-id="' + m.id + '">' +
            '<div class="bp-qq-friend-avatar"><img src="' + m.avatar + '" alt="">' +
            '<span class="dot' + (m.online ? ' online' : '') + '"></span></div>' +
            '<div class="bp-qq-friend-info"><strong>' + escapeHtml(m.name) + '</strong>' +
            '<span>' + escapeHtml(opts.sub || friendSubline(m)) + '</span></div>';
        if (opts.badge) {
            html += '<span class="bp-qq-item-badge">' + opts.badge + '</span>';
        }
        html += '</button>';
        return html;
    }

    function loadFriends() {
        var box = document.getElementById('bp-qq-friend-list');
        box.innerHTML = '<div class="bp-qq-loading">加载中…</div>';
        $.ajax({
            url: '/api/social/friends/',
            cache: false,
            success: function (res) {
                if (res.code !== 1) return;
                if (res.me && res.me.id) {
                    meId = parseInt(res.me.id, 10) || meId;
                    meUsername = res.me.username || meUsername;
                }
                friends = (res.items || []).filter(function (m) {
                    return parseInt(m.id, 10) !== meId;
                });
                var online = res.online_count || 0;
                document.getElementById('bp-qq-online-text').textContent = '在线 ' + online + ' 人';
                var meLabel = document.getElementById('bp-qq-me-label');
                if (meLabel && meUsername) {
                    meLabel.textContent = '当前：' + meUsername;
                }
                renderFriendList(document.getElementById('bp-qq-search').value);
            }
        });
    }

    function renderFriendList(filter) {
        var box = document.getElementById('bp-qq-friend-list');
        var q = (filter || '').toLowerCase();
        var list = friends.filter(function (m) {
            return !q || m.name.toLowerCase().indexOf(q) >= 0 ||
                (m.username && m.username.toLowerCase().indexOf(q) >= 0);
        });
        if (!list.length) {
            box.innerHTML = '<div class="bp-qq-empty">' +
                (isLogin ? '暂无好友，去「添加」页搜索账号吧' : '登录后可查看好友') + '</div>';
            return;
        }
        var html = '';
        list.forEach(function (m) {
            html += renderPersonRow(m);
        });
        box.innerHTML = html;
        bindPersonClicks(box, 'private');
    }

    function loadConversations() {
        var box = document.getElementById('bp-qq-chat-list');
        box.innerHTML = '<div class="bp-qq-loading">加载中…</div>';
        if (!isLogin) {
            box.innerHTML = '<div class="bp-qq-empty">登录后查看消息</div>';
            return;
        }
        $.get('/api/social/conversations/', function (res) {
            if (res.code !== 1) return;
            conversations = res.items || [];
            if (!conversations.length) {
                box.innerHTML = '<div class="bp-qq-empty">暂无消息，添加好友开始聊天吧</div>';
                return;
            }
            var html = '';
            conversations.forEach(function (c) {
                html += '<button type="button" class="bp-qq-friend" data-type="' + c.type + '" data-id="' + c.id + '">' +
                    '<div class="bp-qq-friend-avatar"><img src="' + c.avatar + '" alt="">' +
                    (c.type === 'private' && c.online ? '<span class="dot online"></span>' : '') +
                    (c.type === 'group' ? '<span class="bp-qq-group-mark"><i class="fa fa-users"></i></span>' : '') +
                    '</div><div class="bp-qq-friend-info"><strong>' + escapeHtml(c.name) + '</strong>' +
                    '<span>' + escapeHtml((c.username ? '@' + c.username + ' · ' : '') + (c.preview || '')) + '</span></div>' +
                    (c.unread ? '<span class="bp-qq-item-badge">' + (c.unread > 99 ? '99+' : c.unread) + '</span>' : '') +
                    '</button>';
            });
            box.innerHTML = html;
            box.querySelectorAll('.bp-qq-friend').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    var type = btn.dataset.type;
                    var id = parseInt(btn.dataset.id, 10);
                    var info = conversations.find(function (x) { return x.type === type && x.id === id; });
                    if (info) openChat(type, id, info);
                });
            });
        });
    }

    function loadGroups() {
        var box = document.getElementById('bp-qq-group-list');
        box.innerHTML = '<div class="bp-qq-loading">加载中…</div>';
        $.get('/api/social/groups/', function (res) {
            if (res.code !== 1) return;
            groups = res.items || [];
            if (!groups.length) {
                box.innerHTML = '<div class="bp-qq-empty">暂无群聊，点击上方创建</div>';
                return;
            }
            var html = '';
            groups.forEach(function (g) {
                html += '<button type="button" class="bp-qq-friend" data-type="group" data-id="' + g.id + '">' +
                    '<div class="bp-qq-friend-avatar"><img src="' + g.avatar + '" alt="">' +
                    '<span class="bp-qq-group-mark"><i class="fa fa-users"></i></span></div>' +
                    '<div class="bp-qq-friend-info"><strong>' + escapeHtml(g.name) + '</strong>' +
                    '<span>' + g.member_count + ' 人 · ' + escapeHtml(g.preview || '群聊') + '</span></div>' +
                    (g.unread ? '<span class="bp-qq-item-badge">' + (g.unread > 99 ? '99+' : g.unread) + '</span>' : '') +
                    '</button>';
            });
            box.innerHTML = html;
            box.querySelectorAll('.bp-qq-friend').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    var id = parseInt(btn.dataset.id, 10);
                    var info = groups.find(function (x) { return x.id === id; });
                    if (info) openChat('group', id, info);
                });
            });
        });
    }

    function bindPersonClicks(box, type) {
        box.querySelectorAll('.bp-qq-friend').forEach(function (btn) {
            btn.addEventListener('click', function () {
                var id = parseInt(btn.dataset.id, 10);
                var info = friends.find(function (x) { return x.id === id; });
                if (info) openChat(type, id, info);
            });
        });
    }

    function updateReqBadge(n) {
        pendingRequestCount = n;
        var badge = document.getElementById('bp-qq-req-badge');
        var tabBadge = document.getElementById('bp-qq-add-tab-badge');
        var countEl = document.getElementById('bp-qq-req-count');
        var addCountEl = document.getElementById('bp-qq-add-req-count');
        var wrap = document.getElementById('bp-qq-friend-requests-wrap');
        var text = n > 0 ? (n > 99 ? '99+' : String(n)) : '';
        if (n > 0) {
            if (badge) {
                badge.textContent = text;
                badge.hidden = false;
            }
            if (tabBadge) {
                tabBadge.textContent = text;
                tabBadge.hidden = false;
            }
            if (countEl) countEl.textContent = '(' + text + ')';
            if (addCountEl) addCountEl.textContent = '(' + text + ')';
            if (wrap) wrap.hidden = false;
        } else {
            if (badge) badge.hidden = true;
            if (tabBadge) tabBadge.hidden = true;
            if (countEl) countEl.textContent = '';
            if (addCountEl) addCountEl.textContent = '';
            if (wrap) wrap.hidden = true;
        }
    }

    function buildRequestHtml(items) {
        if (!items.length) {
            return '<div class="bp-qq-empty">暂无好友申请</div>';
        }
        var html = '';
        items.forEach(function (r) {
            html += '<div class="bp-qq-request">' +
                '<img src="' + r.user.avatar + '" alt="">' +
                '<div class="bp-qq-request-info"><strong>' + escapeHtml(r.user.name) + '</strong>' +
                '<span>账号 ' + escapeHtml(r.user.username) + '</span>' +
                (r.message ? '<em>' + escapeHtml(r.message) + '</em>' : '') + '</div>' +
                '<div class="bp-qq-request-actions">' +
                '<button type="button" class="bp-btn bp-btn-primary bp-btn-xs" data-act="accept" data-id="' + r.id + '">同意</button>' +
                '<button type="button" class="bp-btn bp-btn-xs" data-act="reject" data-id="' + r.id + '">拒绝</button>' +
                '</div></div>';
        });
        return html;
    }

    function bindRequestActions(box) {
        if (!box) return;
        box.querySelectorAll('[data-act]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                respondRequest(parseInt(btn.dataset.id, 10), btn.dataset.act);
            });
        });
    }

    function loadFriendRequests(done) {
        if (!isLogin) {
            if (done) done();
            return;
        }
        $.get('/api/social/friend/requests/', function (res) {
            if (!res || res.code !== 1) {
                if (done) done();
                return;
            }
            pendingRequests = res.items || [];
            updateReqBadge(pendingRequests.length);
            var html = buildRequestHtml(pendingRequests);
            var addBox = document.getElementById('bp-qq-request-list');
            var friendBox = document.getElementById('bp-qq-friend-requests');
            if (addBox) addBox.innerHTML = html;
            if (friendBox) friendBox.innerHTML = html;
            bindRequestActions(addBox);
            bindRequestActions(friendBox);
            if (done) done();
        }).fail(function () {
            if (done) done();
        });
    }

    function respondRequest(id, action) {
        if (!id) {
            showToast('申请记录无效', 'warn');
            return;
        }
        $.ajax({
            url: '/api/social/friend/respond/',
            method: 'POST',
            contentType: 'application/json',
            headers: { 'X-CSRFToken': csrf() },
            data: JSON.stringify({ request_id: id, action: action }),
            success: function (res) {
                if (res.code === 1) {
                    loadFriendRequests();
                    loadFriends();
                    loadUnread();
                    var q = document.getElementById('bp-qq-add-search');
                    if (q && q.value.trim()) searchUsers(q.value.trim());
                } else {
                    showToast(res.msg || '操作失败', 'error');
                }
            },
            error: function () {
                showToast('操作失败，请刷新后重试', 'error');
            }
        });
    }

    function searchUsers(q) {
        var box = document.getElementById('bp-qq-add-results');
        if (!q || q.length < 2) {
            box.innerHTML = '<div class="bp-qq-empty">输入会员账号添加好友</div>';
            return;
        }
        box.innerHTML = '<div class="bp-qq-loading">搜索中…</div>';
        $.get('/api/social/search/', { username: q }, function (res) {
            if (res.code !== 1) {
                box.innerHTML = '<div class="bp-qq-empty">' + escapeHtml(res.msg || '未找到') + '</div>';
                return;
            }
            var items = res.items || [];
            if (!items.length) {
                box.innerHTML = '<div class="bp-qq-empty">未找到该账号</div>';
                return;
            }
            var html = '';
            items.forEach(function (u) {
                var btn = '';
                if (u.is_friend) {
                    btn = '<span class="bp-qq-tag">已是好友</span>';
                } else if (u.request_pending) {
                    btn = u.request_outgoing
                        ? '<span class="bp-qq-tag">已申请</span>'
                        : '<button type="button" class="bp-btn bp-btn-primary bp-btn-xs" data-act="accept-req" data-req-id="' +
                            (u.incoming_request_id || '') + '" data-uid="' + u.id + '">同意申请</button>';
                } else {
                    btn = '<button type="button" class="bp-btn bp-btn-primary bp-btn-xs" data-act="add" data-id="' + u.id + '">加好友</button>';
                }
                html += '<div class="bp-qq-search-item">' +
                    '<img src="' + u.avatar + '" alt="">' +
                    '<div><strong>' + escapeHtml(u.name) + '</strong><span>' + escapeHtml(u.username) + '</span></div>' +
                    btn + '</div>';
            });
            box.innerHTML = html;
            box.querySelectorAll('[data-act="add"]').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    sendFriendRequest(parseInt(btn.dataset.id, 10));
                });
            });
            box.querySelectorAll('[data-act="accept-req"]').forEach(function (btn) {
                btn.addEventListener('click', function () {
                    var reqId = parseInt(btn.dataset.reqId, 10);
                    if (!reqId) {
                        var uid = parseInt(btn.dataset.uid, 10);
                        var found = pendingRequests.find(function (r) {
                            return r.user && r.user.id === uid;
                        });
                        reqId = found ? found.id : 0;
                    }
                    respondRequest(reqId, 'accept');
                });
            });
        });
    }

    function sendFriendRequest(uid) {
        $.ajax({
            url: '/api/social/friend/request/',
            method: 'POST',
            contentType: 'application/json',
            headers: { 'X-CSRFToken': csrf() },
            data: JSON.stringify({ to_user_id: uid }),
            success: function (res) {
                if (res.code === 1) {
                    searchUsers(document.getElementById('bp-qq-add-search').value);
                } else {
                    showToast(res.msg || '发送失败', 'error');
                }
            }
        });
    }

    function openCreateGroupModal() {
        $.get('/api/social/friends/', function (res) {
            if (res.code !== 1) return;
            friends = res.items || [];
            if (!friends.length) {
                showToast('请先添加好友再创建群聊', 'warn');
                return;
            }
            var box = document.getElementById('bp-qq-group-members');
            var html = '';
            friends.forEach(function (f) {
                html += '<label class="bp-qq-check-item"><input type="checkbox" value="' + f.id + '">' +
                    '<img src="' + f.avatar + '" alt=""><span>' + escapeHtml(f.name) + '</span></label>';
            });
            box.innerHTML = html;
            document.getElementById('bp-qq-group-name').value = '';
            modal.hidden = false;
        });
    }

    function createGroup() {
        var name = (document.getElementById('bp-qq-group-name').value || '').trim();
        var ids = [];
        document.querySelectorAll('#bp-qq-group-members input:checked').forEach(function (el) {
            ids.push(parseInt(el.value, 10));
        });
        $.ajax({
            url: '/api/social/group/create/',
            method: 'POST',
            contentType: 'application/json',
            headers: { 'X-CSRFToken': csrf() },
            data: JSON.stringify({ name: name, member_ids: ids }),
            success: function (res) {
                if (res.code === 1) {
                    modal.hidden = true;
                    loadGroups();
                    switchTab('groups');
                    if (res.group_id) {
                        openChat('group', res.group_id, { id: res.group_id, name: name, avatar: '' });
                    }
                } else {
                    showToast(res.msg || '创建失败', 'error');
                }
            }
        });
    }

    function openChat(type, id, info) {
        if (!requireLogin()) return;
        chatType = type;
        chatId = id;
        chatInfo = info;
        panel.hidden = true;
        chat.hidden = false;
        document.getElementById('bp-qq-chat-avatar').src = info.avatar || '/cstatics/img/avatar.png';
        document.getElementById('bp-qq-chat-name').textContent = info.name;
        var status = type === 'group'
            ? (info.member_count ? info.member_count + ' 人群聊' : '群聊')
            : (info.online ? '在线' : '离线');
        document.getElementById('bp-qq-chat-status').textContent = status;
        document.getElementById('bp-qq-chat-text').disabled = false;
        document.getElementById('bp-qq-chat-send').disabled = false;
        loadMessages();
        startPoll();
    }

    function renderMessages(items, isGroup) {
        var box = document.getElementById('bp-qq-chat-msgs');
        if (!items.length) {
            box.innerHTML = '<div class="bp-qq-empty">打个招呼吧～</div>';
            return;
        }
        var html = '';
        items.forEach(function (m) {
            var isMe = m.from_me === true || m.from_me === 1;
            var sender = isGroup && !isMe
                ? '<div class="bp-qq-msg-sender">' + escapeHtml(m.sender_name || '') + '</div>' : '';
            html += '<div class="bp-qq-msg ' + (isMe ? 'is-me' : 'is-peer') + '">' +
                sender +
                '<div class="bp-qq-msg-bubble">' + escapeHtml(m.content) + '</div>' +
                (m.ctime ? '<time>' + m.ctime + '</time>' : '') + '</div>';
        });
        box.innerHTML = html;
        box.scrollTop = box.scrollHeight;
    }

    function updateChatPeerStatus(online) {
        if (chatType !== 'private') return;
        document.getElementById('bp-qq-chat-status').textContent = online ? '在线' : '离线';
        if (chatInfo) chatInfo.online = online;
    }

    function applyChatPeer(peer) {
        if (!peer || chatType !== 'private') return;
        document.getElementById('bp-qq-chat-avatar').src = peer.avatar || '/cstatics/img/avatar.png';
        document.getElementById('bp-qq-chat-name').textContent = peer.name || peer.username || '用户';
        var sub = peer.username ? ('@' + peer.username + ' · ') : '';
        document.getElementById('bp-qq-chat-status').textContent =
            sub + (peer.online ? '在线' : '离线');
        chatInfo = Object.assign(chatInfo || {}, peer);
    }

    function loadMessages() {
        if (!chatId) return;
        var url = chatType === 'group'
            ? '/api/social/group/' + chatId + '/messages/'
            : '/api/social/messages/' + chatId + '/';
        $.get(url, function (res) {
            if (res.code === 1) {
                renderMessages(res.items || [], chatType === 'group');
                if (chatType === 'group' && res.group) {
                    document.getElementById('bp-qq-chat-status').textContent =
                        (res.group.member_count || 0) + ' 人群聊';
                } else if (chatType === 'private') {
                    if (res.peer) applyChatPeer(res.peer);
                    else if (typeof res.peer_online === 'boolean') updateChatPeerStatus(res.peer_online);
                }
            } else if (res.msg) {
                document.getElementById('bp-qq-chat-msgs').innerHTML =
                    '<div class="bp-qq-empty">' + escapeHtml(res.msg) + '</div>';
            }
            loadUnread();
        });
    }

    function sendMessage() {
        var input = document.getElementById('bp-qq-chat-text');
        var text = (input.value || '').trim();
        if (!text || !chatId) return;
        var url = chatType === 'group'
            ? '/api/social/group/' + chatId + '/message/'
            : '/api/social/message/';
        var data = chatType === 'group'
            ? { content: text }
            : { to_user_id: chatId, content: text };
        $.ajax({
            url: url,
            method: 'POST',
            contentType: 'application/json',
            headers: { 'X-CSRFToken': csrf() },
            data: JSON.stringify(data),
            success: function (res) {
                if (res.code === 1) {
                    input.value = '';
                    loadMessages();
                } else {
                    showToast(res.msg || '发送失败', 'error');
                }
            }
        });
    }

    function loadUnread() {
        if (!isLogin) return;
        $.get('/api/social/unread/', function (res) {
            if (res.code !== 1) return;
            var badge = document.getElementById('bp-qq-msg-badge');
            var total = res.unread || 0;
            if (total > 0) {
                badge.textContent = total > 99 ? '99+' : total;
                badge.hidden = false;
            } else {
                badge.hidden = true;
            }
            var reqCount = res.friend_requests || 0;
            if (reqCount !== pendingRequestCount) {
                loadFriendRequests();
            } else {
                updateReqBadge(reqCount);
            }
        });
    }

    function ping() {
        if (!isLogin) return;
        $.ajax({
            url: '/api/social/ping/',
            method: 'POST',
            headers: { 'X-CSRFToken': csrf() },
            success: function () {
                var dot = document.querySelector('.bp-qq-rail-me .bp-qq-rail-dot');
                if (dot) dot.classList.add('is-online');
            }
        });
    }

    function startPoll() {
        stopPoll();
        pollTimer = setInterval(loadMessages, 4000);
    }

    function stopPoll() {
        if (pollTimer) clearInterval(pollTimer);
        pollTimer = null;
    }

    document.getElementById('bp-qq-rail-friends').addEventListener('click', function () {
        if (panel.hidden) openPanel('friends');
        else closeAll();
    });
    document.getElementById('bp-qq-rail-toggle').addEventListener('click', function () {
        if (dock.classList.contains('is-open')) closeAll();
        else openPanel('chats');
    });
    document.getElementById('bp-qq-panel-close').addEventListener('click', closeAll);
    document.getElementById('bp-qq-chat-close').addEventListener('click', closeAll);
    document.getElementById('bp-qq-chat-back').addEventListener('click', function () {
        chat.hidden = true;
        panel.hidden = false;
        stopPoll();
        switchTab(chatType === 'group' ? 'groups' : 'chats');
    });

    document.querySelectorAll('.bp-qq-tab').forEach(function (tab) {
        tab.addEventListener('click', function () {
            onTabClick(tab.dataset.tab);
        });
    });

    document.getElementById('bp-qq-search').addEventListener('input', function (e) {
        renderFriendList(e.target.value);
    });
    document.getElementById('bp-qq-add-search').addEventListener('input', function (e) {
        clearTimeout(addSearchTimer);
        var v = e.target.value.trim();
        addSearchTimer = setTimeout(function () { searchUsers(v); }, 350);
    });
    document.getElementById('bp-qq-chat-send').addEventListener('click', sendMessage);
    document.getElementById('bp-qq-chat-text').addEventListener('keydown', function (e) {
        if (e.key === 'Enter') sendMessage();
    });
    document.getElementById('bp-qq-create-group').addEventListener('click', openCreateGroupModal);
    document.getElementById('bp-qq-modal-close').addEventListener('click', function () { modal.hidden = true; });
    document.getElementById('bp-qq-modal-cancel').addEventListener('click', function () { modal.hidden = true; });
    document.getElementById('bp-qq-modal-confirm').addEventListener('click', createGroup);

    if (isLogin) {
        document.getElementById('bp-qq-rail-msg').addEventListener('click', function () {
            openPanel('chats');
        });
        ping();
        loadFriendRequests();
        loadUnread();
        setInterval(ping, 60000);
        setInterval(loadUnread, 30000);
    }
})(jQuery);
