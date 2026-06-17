(function () {
    'use strict';

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function toast(msg, type) {
        if (typeof window.showToast === 'function') {
            window.showToast(msg, type || 'info');
        }
    }

    function scrollToWrite() {
        var el = document.getElementById('debate-write') || document.getElementById('debate-editor');
        if (!el) return;
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
        var ta = document.getElementById('debate-reply-form');
        if (ta) {
            setTimeout(function () { ta.focus(); }, 400);
        }
    }

    var hash = window.location.hash;
    if (hash === '#debate-write' || hash === '#debate-comment' || hash === '#debate-editor') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', scrollToWrite);
        } else {
            scrollToWrite();
        }
    }

    function clearFieldErrors() {
        document.querySelectorAll('.bp-field-error').forEach(function (n) {
            n.textContent = '';
            n.style.display = 'none';
        });
    }

    function fieldError(id, msg) {
        var err = document.getElementById(id + '-error');
        if (err) {
            err.textContent = msg;
            err.style.display = 'block';
        }
    }

    function updateAnswerCounts(n) {
        var countEl = document.getElementById('debate-reply-count');
        if (countEl && n != null) countEl.textContent = n;
        document.querySelectorAll('.bp-zh-answers-count').forEach(function (el) {
            el.textContent = n + ' 个回答';
        });
    }

    /* 提论点 */
    var submitBtn = document.getElementById('debate-submit');
    if (submitBtn) {
        var submitting = false;
        submitBtn.addEventListener('click', function () {
            if (submitting) return;
            clearFieldErrors();
            var title = (document.getElementById('debate-title') || {}).value || '';
            var content = (document.getElementById('debate-content') || {}).value || '';
            title = title.trim();
            content = content.trim();
            if (!title) {
                fieldError('debate-title', '请填写论点标题');
                return;
            }
            submitting = true;
            submitBtn.disabled = true;
            submitBtn.textContent = '发布中…';
            fetch('/debate/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrf(),
                },
                body: JSON.stringify({ title: title, content: content }),
            })
                .then(function (r) { return r.json(); })
                .then(function (res) {
                    if (res.code === 0 && res.data && res.data.url) {
                        window.location.href = res.data.url;
                        return;
                    }
                    var result = document.getElementById('debate-result');
                    if (result) {
                        result.style.display = 'block';
                        result.className = 'bp-submit-result is-error';
                        result.textContent = res.msg || '发布失败';
                    } else {
                        toast(res.msg || '发布失败', 'error');
                    }
                })
                .catch(function () {
                    toast('网络错误，请稍后重试', 'error');
                })
                .finally(function () {
                    submitting = false;
                    submitBtn.disabled = false;
                    submitBtn.textContent = '发布论点';
                });
        });
    }

    /* 发布回答 */
    var pushReply = document.getElementById('debate-push-reply');
    if (!pushReply) return;

    var replyEl = document.getElementById('debate-reply-form');
    var repTo = document.getElementById('debate-rep-to');
    var noRep = document.getElementById('debate-no-rep');
    var topicId = pushReply.getAttribute('data-topic-id') || window.DEBATE_TOPIC_ID;
    var moderate = window.DEBATE_REPLY_MODERATE === true || window.DEBATE_REPLY_MODERATE === 'true';
    var repId = null;
    var replyLock = false;

    function bindRepButtons() {
        document.querySelectorAll('.debate-rep-btn').forEach(function (btn) {
            if (btn._debateBound) return;
            btn._debateBound = true;
            btn.addEventListener('click', function (e) {
                e.preventDefault();
                repId = btn.getAttribute('data-repid');
                var user = btn.getAttribute('data-repuser') || '';
                if (repTo) {
                    repTo.textContent = '回复 @' + user;
                    repTo.classList.remove('hidden');
                }
                if (noRep) noRep.classList.remove('hidden');
                scrollToWrite();
            });
        });
    }

    if (noRep) {
        noRep.addEventListener('click', function () {
            repId = null;
            if (replyEl) replyEl.value = '';
            if (repTo) {
                repTo.textContent = '';
                repTo.classList.add('hidden');
            }
            noRep.classList.add('hidden');
        });
    }

    bindRepButtons();

    function bindVoteButtons() {
        document.querySelectorAll('.bp-debate-vote-btn[data-reply-id]').forEach(function (btn) {
            if (btn._voteBound) return;
            btn._voteBound = true;
            btn.addEventListener('click', function (e) {
                e.preventDefault();
                var replyId = btn.getAttribute('data-reply-id');
                if (!replyId) return;
                fetch('/debate/reply/' + replyId + '/vote/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrf(),
                    },
                    body: '{}',
                })
                    .then(function (r) { return r.json(); })
                    .then(function (res) {
                        if (res.code !== 1) {
                            toast(res.msg || '操作失败', 'error');
                            return;
                        }
                        btn.classList.toggle('is-active', !!res.voted);
                        var countEl = btn.querySelector('.bp-debate-vote-count');
                        if (countEl && res.count != null) countEl.textContent = res.count;
                    })
                    .catch(function () { toast('网络错误', 'error'); });
            });
        });
    }

    bindVoteButtons();

    pushReply.addEventListener('click', function () {
        if (replyLock) return;
        var content = replyEl ? replyEl.value.trim() : '';
        if (!content) {
            toast('评论内容不能为空', 'error');
            return;
        }
        if (content.length > 2048) {
            toast('内容过长，请精简后再提交', 'error');
            return;
        }
        replyLock = true;
        pushReply.disabled = true;
        var btnHtml = pushReply.innerHTML;
        pushReply.textContent = '发布中…';
        fetch('/debate/' + topicId + '/reply/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrf(),
            },
            body: JSON.stringify({ content: content, reply_id: repId }),
        })
            .then(function (r) { return r.json(); })
            .then(function (res) {
                if (res.code !== 0) {
                    toast(res.msg || '提交失败', 'error');
                    return;
                }
                if (moderate) {
                    toast(res.msg || '已提交，审核通过后将展示', 'success');
                } else if (res.data && res.data.html) {
                    var list = document.getElementById('debate-reply-list');
                    var emptyTip = document.getElementById('debate-no-reply-tip');
                    if (emptyTip) emptyTip.remove();
                    if (list) {
                        var wrap = document.createElement('div');
                        wrap.innerHTML = res.data.html;
                        var node = wrap.firstElementChild;
                        if (node) {
                            if (repId) {
                                var parent = document.getElementById('debate-reply-' + repId);
                                if (parent) {
                                    var children = parent.querySelector('.bp-comment-children');
                                    if (!children) {
                                        children = document.createElement('div');
                                        children.className = 'bp-comment-children';
                                        parent.appendChild(children);
                                    }
                                    children.appendChild(node);
                                } else {
                                    list.insertBefore(node, list.firstChild);
                                }
                            } else {
                                list.insertBefore(node, list.firstChild);
                            }
                            bindRepButtons();
                            bindVoteButtons();
                        }
                    }
                    if (res.data.reply_count != null) {
                        var countEl = document.getElementById('debate-reply-count');
                        if (countEl) countEl.textContent = res.data.reply_count;
                    }
                    toast('评论已发表', 'success');
                }
                if (replyEl) replyEl.value = '';
                repId = null;
                if (repTo) {
                    repTo.textContent = '';
                    repTo.classList.add('hidden');
                }
                if (noRep) noRep.classList.add('hidden');
            })
            .catch(function () {
                toast('网络错误，请稍后重试', 'error');
            })
            .finally(function () {
                replyLock = false;
                pushReply.disabled = false;
                pushReply.innerHTML = btnHtml || '<i class="fa fa-paper-plane"></i> 发表评论';
            });
    });
})();
