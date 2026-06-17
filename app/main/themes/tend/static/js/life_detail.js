(function () {
    var root = document.querySelector('.bp-life-detail[data-life-id]');
    if (!root) return;
    var lifeId = root.getAttribute('data-life-id');

    function csrfToken() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    var likeBtn = document.getElementById('life-like-btn');
    if (likeBtn && !likeBtn.disabled) {
        likeBtn.addEventListener('click', function () {
            fetch('/life/' + lifeId + '/like/', {
                method: 'POST',
                headers: { 'X-CSRFToken': csrfToken() }
            }).then(function (r) { return r.json(); }).then(function (res) {
                if (res.code !== 0) return;
                var liked = res.data.liked;
                likeBtn.classList.toggle('is-liked', liked);
                likeBtn.setAttribute('data-liked', liked ? '1' : '0');
                var icon = likeBtn.querySelector('i');
                if (icon) icon.className = 'fa ' + (liked ? 'fa-heart' : 'fa-heart-o');
                var countEl = document.getElementById('life-like-count');
                if (countEl) countEl.textContent = res.data.count;
            });
        });
    }

    var commentBtn = document.getElementById('life-comment-submit');
    if (commentBtn) {
        commentBtn.addEventListener('click', function () {
            var input = document.getElementById('life-comment-input');
            var content = input ? input.value.trim() : '';
            if (!content) return;
            commentBtn.disabled = true;
            fetch('/life/' + lifeId + '/comment/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken()
                },
                body: JSON.stringify({ content: content })
            }).then(function (r) { return r.json(); }).then(function (res) {
                commentBtn.disabled = false;
                if (res.code !== 0) {
                    showToast(res.msg || '评论失败', 'error');
                    return;
                }
                if (input) input.value = '';
                var empty = document.getElementById('life-comment-empty');
                if (empty) empty.remove();
                var list = document.getElementById('life-comment-list');
                var d = res.data;
                var html = '<div class="bp-life-comment-item" id="life-comment-' + d.id + '">' +
                    '<img class="bp-life-comment-avatar" src="/cstatics/img/avatar.png" alt="">' +
                    '<div class="bp-life-comment-body"><div class="bp-life-comment-meta">' +
                    '<strong>' + (d.username || '用户') + '</strong><span>' + (d.ctime || '') + '</span></div>' +
                    '<p>' + d.content.replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</p></div></div>';
                if (list) list.insertAdjacentHTML('beforeend', html);
                var countEl = document.getElementById('life-comment-count');
                if (countEl) countEl.textContent = d.count;
            }).catch(function () {
                commentBtn.disabled = false;
            });
        });
    }
})();
